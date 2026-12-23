"""One gravitational flight, trainable by flying it again.

Every machine that follows the project's inference rule is three things:
  launch    the input and the trained numbers set the initial positions, velocities and masses
            (look-ups, additions, and scaling of the input)
  flight    all bodies move under gravity for a fixed time: fly() below
  read-out  the final state is observed (the mean height of a swarm, a photograph)
Everything that depends on how the input and the trained numbers interact happens in fly().
It is differentiable in two ways that give the same gradients (tests/test_flight.py):
  grad="autograd"  backpropagation through every leapfrog step
  grad="echo"      two more flights of the same system, started from the time-reversed final
                   state with a small error signal added (derivation below)
so a model is switched from one to the other by changing one argument.

The system
----------
N moving bodies with masses m, and optionally P pinned sources with masses msrc (the pixels
of an image). The first n_massive bodies attract, and are attracted by, every other body.
The remaining "light" bodies attract, and are attracted by, the massive ones only: moons and
stars do not see each other, which keeps the cost at n_massive * N pairs. All pulls are
mutual (Newton's third law), so the system is Hamiltonian:
    H = sum_i |p_i|^2 / (2 m_i) + V,
    V = - sum_{interacting pairs} m_i m_j / r_ij - sum_{i, s} m_i msrc_s / r_is,
    r^2 = |x_i - x_j|^2 + eps^2,   G = 1.
n_massive = N is an ordinary N-body system, n_massive = 0 is a swarm of independent test
particles in the field of the pinned sources.

Why the echo gives the gradient
-------------------------------
Let z = (q, p) be the state (momenta p = m v), Phi the map of the whole flight (all leapfrog
steps), z_T = Phi(z0), J = dPhi/dz at z0 and g = (g_q, g_p) = dL/dz_T. The discrete map itself
(not only the exact motion) is
    symplectic:  J^T Omega J = Omega,   Omega = [[0, I], [-I, 0]]
    reversible:  R Phi R = Phi^-1,      R(q, p) = (q, -p).
The first gives J^T = Omega J^-1 Omega^-1; differentiating the second at z_T gives
J^-1 = R J(R z_T) R. Together
    dL/dz0 = J^T g = Omega R J(R z_T) R Omega^-1 g.
Read from the right, this is an experiment: R Omega^-1 g = (-g_p, -g_q) displaces the
time-reversed final state R z_T = (q_T, -p_T), and J(R z_T) applied to it is how far a forward
flight from the displaced state arrives from R z0 = (q0, -p0), where it arrives undisturbed.
The two echoes start at (q_T - d g_p, -p_T - d g_q) with d = +delta and -delta; half the
difference of their arrivals, divided by delta, is u = J(R z_T) R Omega^-1 g + O(delta^2), and
dL/dq0 = -u_p, dL/dp0 = -u_q. One echo compares its arrival with R z0 instead (error O(delta)).

What the echo returns, and why masses are included
--------------------------------------------------
Every quantity V or the kinetic energy depends on can be made a coordinate that never moves;
its conjugate momentum pi then collects the gradient (dL/d(coordinate) = -(echo deviation of
pi)). For a moving body's mass, both halves of the leapfrog stay exact flows:
    kick:   p  -= h dV/dq,     pi_m -= h dV/dm_i = h phi_i     (phi_i = potential at body i)
    drift:  q  += h p / m,     pi_m += h |p|^2 / (2 m^2) = h |v|^2 / 2
so the extended step is still symplectic and reversible. pi_m adds up |v|^2/2 - phi along the
flight: the action of the body per unit mass. For a pinned source, pi_s -= h dV/dmsrc_s with
dV/dmsrc_s = - sum_i m_i / r_is; through these the echo also gives the gradient with respect
to an input image that is encoded as masses.

The pi's do not act back on the motion, so their values at the end of the forward flight
cancel in the difference of the two echoes and the forward flight need not track them.
The echo stores only the final state: its memory does not grow with the number of steps.

What the simulator must do
--------------------------
The echo never differentiates the simulator: it uses it as a black box that flies bodies
forwards. But the derivation holds only if the simulator's map is exactly symplectic and
time-reversible: all forces from one potential, every pull acting in both directions, a fixed
step and the kick-drift-kick leapfrog. For the gradients of the masses it must also return the
sums pi_m and pi_s. By default the simulator is orrery/nbody.c, plain compiled loops over pairs;
engine="torch" uses the reference implementation in this file instead (the tests compare the
two). orrery/echo.py is an independent implementation of the echo, used for cross-checks.

Limits
------
The gradient is a finite difference, and the sensitivity of the flight amplifies both its
truncation and its rounding errors: in sensitive (chaotic) flights the echo's gradient degrades
while the forward flight is still accurate. With two echoes every backward pass measures this
for free: see ECHO_CHECK_LIMIT and echo_check(). The error signal reaches a heavy body only
through the pull of the bodies the loss depends on: bodies whose masses are below about 1e-5 of
the heavy bodies' lose the heavy bodies' gradient to rounding.
"""
import math
from dataclasses import dataclass

import torch

from . import gravity as gr
from . import nbody

GRADS = ("autograd", "echo")
ENGINES = ("c", "torch")        # which simulator the echo flies
# The error signal changes the final positions and velocities by at most STEP_SCALE * e^(1/3) (two
# echoes) or e^(1/2) (one echo), e = machine epsilon: the usual balance between rounding and
# curvature. The factors were chosen on partly trained readers and writers (NOTES.md).
STEP_SCALE = {1: 10.0, 2: 1.0}
# Arrival check of the two echoes. They start from the reversed final state plus and minus the
# error signal, d w with d = +delta and -delta, so they arrive at (q0, -v0) + d J w + d^2/2 H(w, w)
# + O(d^3): half their difference is the first-order signal the gradient is read from, and their
# mean must be the reversed launch up to the second order. The ratio
#     |mean - (q0, -v0)| / |half difference|,
# per flight, over all its positions and velocities, measures how far the flight is from linear
# over the size of the signal; a large ratio warns that the gradient is unreliable (sensitive,
# chaotic flights). Above ECHO_CHECK_LIMIT the gradient is probably wrong by more than 1e-3.
# Calibration on 400 random 6-body systems (masses 0.01 to 6, eps 0.05 to 1, durations 1 to 25):
#   float64 echoes: all 78 flights with an error above 1e-3 had a ratio above the limit; the
#     largest error below it was 5.5e-4, and 17 flights above it had smaller errors.
#   float32 echoes: the ratio is about 810 times larger (the signal grows as e^(1/3)), so the
#     limit is exceeded by most flights, calm ones included (340 of 400); 385 of the 400 did have
#     errors above 1e-3 (calm flights: median 3.5e-3), and the largest error below it was 4e-2.
ECHO_CHECK_LIMIT = 3e-3
_echo_check = 0.0                # largest ratio since the last reset_echo_check()


def echo_check():
    """The largest arrival ratio of any flight since the last reset_echo_check(): above
    ECHO_CHECK_LIMIT the echo's gradient is probably wrong by more than 1e-3. NaN if a ratio was
    NaN. Only backward passes with echoes=2 contribute; 0 if there was none."""
    return _echo_check


def reset_echo_check():
    """Start a new running maximum for echo_check()."""
    global _echo_check
    _echo_check = 0.0


def _record_arrival(q, v, q0, v0, signal):
    """Add the arrival ratios of B flights to the running maximum. q, v: arrivals of the B
    echoes with d = +delta, then of the B with d = -delta; flights without an error signal
    (signal False) have no ratio."""
    global _echo_check
    B = len(q0)
    z, home = torch.cat([q, v], -1), torch.cat([q0, -v0], -1)
    bend = ((z[:B] + z[B:]) / 2 - home).flatten(1).norm(dim=1)
    half = ((z[:B] - z[B:]) / 2).flatten(1).norm(dim=1)
    ratio = (bend / half)[signal]
    if len(ratio):
        r = ratio.max().item()
        if math.isnan(r) or r > _echo_check:           # a NaN stays until the next reset
            _echo_check = r


@dataclass(frozen=True)
class FlightSpec:
    eps: float
    dt: float
    n_steps: int
    n_massive: int              # bodies 0 .. n_massive - 1 interact with everything
    engine: str = "c"
    echoes: int = 2             # flights per echo: 2 = central difference, 1 = one-sided
    precision: torch.dtype = torch.float64


def _pull(inv, y, m_y, x):
    """Acceleration at x (..., N, 3) by masses m_y (..., P) at y (..., P, 3), given
    inv = 1/r (..., N, P)."""
    w = inv * inv * inv * m_y.unsqueeze(-2)
    return w @ y - w.sum(-1, keepdim=True) * x


def _inverse_distances(q, src, spec):
    """1/r between massive bodies (self-pairs zero), massive and light bodies, bodies and
    pinned sources; None where there are no such pairs."""
    n, e2 = spec.n_massive, spec.eps ** 2
    big, light = q[:, :n], q[:, n:]
    inv_bb = inv_bl = inv_s = None
    if n > 0:
        inv_bb = torch.rsqrt(gr.sqdist(big, big) + e2) * (1 - torch.eye(n, dtype=q.dtype, device=q.device))
        if light.shape[1] > 0:
            inv_bl = torch.rsqrt(gr.sqdist(big, light) + e2)
    if src is not None:
        inv_s = torch.rsqrt(gr.sqdist(q, src) + e2)
    return inv_bb, inv_bl, inv_s


def _accelerations(q, m, src, msrc, spec, inv):
    n = spec.n_massive
    inv_bb, inv_bl, inv_s = inv
    big, light = q[:, :n], q[:, n:]
    m_big, m_light = m[:, :n], m[:, n:]
    a_big, a_light = torch.zeros_like(big), torch.zeros_like(light)
    if inv_bb is not None:
        a_big = a_big + _pull(inv_bb, big, m_big, big)
    if inv_bl is not None:
        a_big = a_big + _pull(inv_bl, light, m_light, big)
        a_light = a_light + _pull(inv_bl.transpose(-1, -2), big, m_big, light)
    a = torch.cat([a_big, a_light], 1)
    return a if inv_s is None else a + _pull(inv_s, src, msrc, q)


def acceleration(q, m, src, msrc, spec):
    """(B, N, 3) accelerations of the moving bodies."""
    return _accelerations(q, m, src, msrc, spec, _inverse_distances(q, src, spec))


def potential_slopes(q, m, msrc, spec, inv):
    """dV/dm (B, N), i.e. the potential at each body, and dV/dmsrc (B, P) (None without sources)."""
    n = spec.n_massive
    inv_bb, inv_bl, inv_s = inv
    m_big, m_light = m[:, :n], m[:, n:]
    at = lambda k, mass: -(k @ mass.unsqueeze(-1)).squeeze(-1)
    phi_big, phi_light = torch.zeros_like(m_big), torch.zeros_like(m_light)
    if inv_bb is not None:
        phi_big = phi_big + at(inv_bb, m_big)
    if inv_bl is not None:
        phi_big = phi_big + at(inv_bl, m_light)
        phi_light = phi_light + at(inv_bl.transpose(-1, -2), m_big)
    phi = torch.cat([phi_big, phi_light], 1)
    if inv_s is None:
        return phi, None
    return phi + at(inv_s, msrc), at(inv_s.transpose(-1, -2), m)


def _fly_plain(q, v, m, src, msrc, spec):
    return gr.leapfrog(q, v, lambda x: acceleration(x, m, src, msrc, spec), spec.dt, spec.n_steps)


def _fly_with_slopes(q, v, m, src, msrc, spec):
    """The same flight, also accumulating pi_m (B, N) and pi_s (B, P) from zero."""
    half = 0.5 * spec.dt

    def look(q):
        inv = _inverse_distances(q, src, spec)
        return _accelerations(q, m, src, msrc, spec, inv), *potential_slopes(q, m, msrc, spec, inv)

    a, phi, psi = look(q)
    pi_m = torch.zeros_like(m)
    pi_s = None if psi is None else torch.zeros_like(psi)
    for _ in range(spec.n_steps):
        v = v + half * a
        pi_m = pi_m - half * phi
        pi_s = None if psi is None else pi_s - half * psi
        q = q + spec.dt * v
        pi_m = pi_m + half * (v * v).sum(-1)                 # h |v|^2 / 2
        a, phi, psi = look(q)
        v = v + half * a
        pi_m = pi_m - half * phi
        pi_s = None if psi is None else pi_s - half * psi
    return q, v, pi_m, pi_s


def _simulate(q, v, m, src, msrc, spec, slopes=False):
    """The echo's black box: fly forwards, in the precision of the given tensors."""
    if spec.engine == "c":
        return nbody.fly(q, v, m, src, msrc, spec, slopes)
    return (_fly_with_slopes if slopes else _fly_plain)(q, v, m, src, msrc, spec)


class _EchoFlight(torch.autograd.Function):
    @staticmethod
    def forward(ctx, q0, v0, m, src, msrc, spec):
        launch = _cast(spec.precision, q0, v0, m, src, msrc)
        # one echo is compared with the forward flight itself, so that one tracks the pi's too
        qT, vT, *pi = _simulate(*launch, spec, slopes=spec.echoes == 1)
        ctx.spec, ctx.out_dtype = spec, q0.dtype
        ctx.save_for_backward(*launch, qT, vT, *(pi or (None, None)))
        return qT.to(q0.dtype), vT.to(v0.dtype)

    @staticmethod
    @torch.autograd.function.once_differentiable
    def backward(ctx, gq, gv):
        q0, v0, m, src, msrc, qT, vT, pi_m, pi_s = ctx.saved_tensors
        spec, B = ctx.spec, len(qT)
        gq, gv = _cast(spec.precision, gq, gv)
        mass = m.unsqueeze(-1)
        gp = gv / mass                                        # dL/dp_T at fixed masses
        # size of the error signal, per flight: the largest change of any position or velocity is
        # `step` (velocity, not momentum: a kick that is small for a planet throws a light moon far)
        step = STEP_SCALE[spec.echoes] * torch.finfo(spec.precision).eps ** (1 / (1 + spec.echoes))
        size = torch.maximum(gp.abs().amax((1, 2)), (gq / mass).abs().amax((1, 2)))
        delta = step / torch.where(size > 0, size, torch.ones_like(size))
        # the time-reversed final state plus the error signal (and minus it), flown as one batch
        signs = torch.tensor([1.0, -1.0][:spec.echoes], dtype=qT.dtype).repeat_interleave(B)
        d = (signs * delta.repeat(spec.echoes)).view(-1, 1, 1)
        copies = lambda t: None if t is None else t.repeat(spec.echoes, *[1] * (t.dim() - 1))
        qT2, vT2, gp2, dv2 = map(copies, (qT, vT, gp, gq / mass))
        echo = _simulate(qT2 - d * gp2, -vT2 - d * dv2, copies(m), copies(src), copies(msrc), spec, slopes=True)
        if spec.echoes == 2:
            _record_arrival(echo[0], echo[1], q0, v0, size > 0)
        # by how much each arrival misses: the opposite echo's arrival, or the reversed launch
        reference = (q0, -v0, pi_m, pi_s) if spec.echoes == 1 else [None if x is None else x[B:] for x in echo]
        miss_q, miss_v, miss_m, miss_s = [
            None if x is None else (x[:B] - r) / (spec.echoes * delta).view(-1, *[1] * (x.dim() - 1))
            for x, r in zip(echo, reference)]
        dq0, dp0 = -mass * miss_v, -miss_q
        # masses: the loss also depends on m at fixed p_T through v_T = p_T / m, and the launch
        # is given by v0, not p0
        dm = -(gv * vT).sum(-1) / m - miss_m + (v0 * dp0).sum(-1)
        dsrc = None if msrc is None else -miss_s
        dq0, dv0, dm, dsrc = _cast(ctx.out_dtype, dq0, mass * dp0, dm, dsrc)
        return dq0, dv0, dm, None, dsrc, None


def _cast(dtype, *tensors):
    return [None if t is None else t.to(dtype) for t in tensors]


def _expand(name, t, shape):
    """t expanded to shape (as torch.Tensor.expand does), or a ValueError that names t."""
    if t.dim() > len(shape) or any(a not in (1, b) for a, b in zip(t.shape[::-1], shape[::-1])):
        raise ValueError(f"{name} has shape {tuple(t.shape)}, which does not broadcast to {tuple(shape)}")
    return t.expand(shape)


def fly(q0, v0, m, src=None, msrc=None, *, eps, dt, n_steps, n_massive=None, grad="autograd", engine="c",
        echoes=2, precision=torch.float64):
    """Fly B independent systems for n_steps leapfrog steps of size dt.

    q0: (B, N, 3) launch positions; v0: (B, N, 3) or (N, 3) launch velocities; m: (B, N) or
    (N,) masses; src: (B, P, 3) or (P, 3) pinned positions, msrc: (B, P) or (P,) their masses,
    or None; n_massive: see the module docstring (default: all N bodies attract each other).
    eps must be positive.
    Returns the final positions and velocities, differentiable with respect to q0, v0, m and
    msrc. With grad="echo" the flights run on the simulator chosen by engine and in the given
    precision, the backward pass takes 1 or 2 echoes, every mass must be positive, and src must
    not require a gradient (the echo gives none for the source positions).
    """
    if grad not in GRADS:
        raise ValueError(f"grad must be one of {GRADS}, got {grad!r}")
    if engine not in ENGINES:
        raise ValueError(f"engine must be one of {ENGINES}, got {engine!r}")
    if echoes not in (1, 2):
        raise ValueError(f"echoes must be 1 or 2, got {echoes!r}")
    if (src is None) != (msrc is None):
        raise ValueError("give both src and msrc, or neither")
    if not eps > 0:
        raise ValueError(f"eps must be positive, got {eps!r} (without softening a body's pull on itself is 0/0)")
    if q0.dim() != 3 or q0.shape[-1] != 3:
        raise ValueError(f"q0 must have shape (B, N, 3), got {tuple(q0.shape)}")
    B, N, _ = q0.shape
    n_massive = N if n_massive is None else n_massive
    if not 0 <= n_massive <= N:
        raise ValueError(f"n_massive must be between 0 and N = {N}, got {n_massive}")
    spec = FlightSpec(eps, dt, n_steps, n_massive, engine, echoes, precision)
    v0, m = _expand("v0", v0, (B, N, 3)), _expand("m", m, (B, N))
    if src is not None:
        if src.dim() not in (2, 3) or src.shape[-1] != 3:
            raise ValueError(f"src must have shape (B, P, 3) or (P, 3), got {tuple(src.shape)}")
        P = src.shape[-2]
        src, msrc = _expand("src", src, (B, P, 3)), _expand("msrc", msrc, (B, P))
    if grad == "autograd":
        return _fly_plain(q0, v0, m, src, msrc, spec)
    if src is not None and src.requires_grad and torch.is_grad_enabled():
        raise ValueError("the echo gives no gradient for the source positions: detach src, or use grad='autograd'")
    if not bool((m > 0).all()):
        raise ValueError("the echo needs positive masses (a massless body returns no error signal)")
    return _EchoFlight.apply(q0, v0, m, src, msrc, spec)
