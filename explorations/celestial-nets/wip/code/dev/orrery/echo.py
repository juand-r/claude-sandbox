"""Echo backpropagation: the gradient of a gravitational computer, measured by running it again.

The system
----------
N bodies with fixed masses m_i move in their mutual softened gravity and in the field of
static sources (the pixels of an image, masses Upsilon * brightness_p). With momenta
p = m v the Hamiltonian is separable,
    H(q, p; Upsilon) = sum_i |p_i|^2 / (2 m_i) + V_mutual(q) + Upsilon * W(q),
where W(q) is the potential energy of the bodies in the field of the sources per unit
Upsilon. n steps of kick-drift-kick leapfrog map the initial state z0 = (q0, p0) to the
final state z_T = Phi(z0). The discrete map Phi itself (not only the exact flow) is
    symplectic:   J^T Omega J = Omega,    J = dPhi/dz (z0),  Omega = [[0, I], [-I, 0]]
    reversible:   R Phi R = Phi^{-1},     R(q, p) = (q, -p),
because each kick and each drift is the exact flow of V or of T (symplectic), and the
kick-drift-kick sequence is symmetric with T even in p (reversible).

The derivation
--------------
Symplecticity gives J^T = Omega J^{-1} Omega^{-1}. Differentiating Phi^{-1} = R Phi R at
z_T gives J(z0)^{-1} = R J(R z_T) R. Together, for a loss L(z_T) with g = dL/dz_T,
    dL/dz0 = J^T g = Omega R J(R z_T) R Omega^{-1} g.
Read from right to left this is an experiment. R Omega^{-1} g = (-g_p, -g_q) is a
displacement of the time-reversed final state R z_T = (q_T, -p_T); J(R z_T) applied to it
is how far a forward run of the same physics, started from the displaced state, lands
from where it would have landed without the displacement (unperturbed, the echo arrives
at R z0 = (q0, -p0)). A central difference measures it:
    echo start:  q_e = q_T - delta g_p,   p_e = -p_T - delta g_q     (for +delta and -delta)
    u = (arrival(+delta) - arrival(-delta)) / (2 delta) = J(R z_T) R Omega^{-1} g + O(delta^2)
    dL/dq0 = -u_p,   dL/dp0 = -u_q          (Omega R applied to u)
In velocities: g_p = (dL/dv_T) / m, the injected momentum -delta g_q is a velocity kick
-delta g_q / m, u_p = m (difference of arrival velocities) / (2 delta), dL/dv0 = m dL/dp0.
Check on a free particle (V = 0, q_T = q0 + T p0 / m, L = a.q_T + b.p_T): the recipe gives
dL/dq0 = a and dL/dp0 = b + a T / m, as it should.

Upsilon is one more coordinate with no kinetic energy (it never drifts) and a conjugate
momentum pi that starts at 0 and is kicked like any momentum, pi <- pi - (h/2) dV/dUpsilon,
with dV/dUpsilon = W(q) = V_sources(q) / Upsilon (V is linear in Upsilon). The augmented
Hamiltonian is still separable with an even kinetic energy, so the augmented leapfrog is
still symplectic and reversible, and the same recipe gives dL/dUpsilon = -u_pi. The loss
depends neither on Upsilon nor on pi at the end, so nothing is injected into them; pi is
flipped with the other momenta. (Any parameter that enters only the potential, e.g. the
source positions, eps or G, could be treated the same way; not implemented.)

The gradient therefore comes from three forward flights of the same physics: the forward
run and the two echoes (run together as one batch). No adjoint equations, no
vector-Jacobian products, no stored trajectory. Only the read-out, a function of the final
state, is differentiated directly. (orrery/reversible.py also runs time backwards, but it
back-propagates through every step with autograd; the echo does not.)

When it is exact (in exact arithmetic, apart from the O(delta^2) of the central difference)
  * interactions are symmetric (body j pulls on i exactly as i pulls on j), so all forces
    are minus the gradient of one potential;
  * the external field is static (a time-dependent field would have to be replayed in reverse);
  * H is separable, T(p) + V(q) with T even in p, integrated by kick-drift-kick with a fixed step;
  * the loss depends only on the final state;
  * the masses of the moving bodies are fixed. This is a limit of this module, not of the
    method: with each mass as one more coordinate, T(p, m) and V(q, m) still have exact
    flows, so kick-drift-kick on the augmented space stays symplectic and reversible. The
    mass momentum is then kicked by -dV/dm_i (minus the potential per unit mass at body i)
    and also changes in the drift, by +|v_i|^2 / 2 per unit time (not implemented here).
What breaks it
  * a non-symmetric interaction mask (causal mask, restricted problem): the leapfrog stays
    reversible but is no longer symplectic, so J^T != Omega J^{-1} Omega^{-1} and the echo
    measures something else (tests/test_echo.py checks that it then disagrees with autograd);
  * friction or any velocity-dependent force; adaptive time steps; non-symplectic
    integrators (Euler, RK4);
  * losses on the whole trajectory (they would need injections along the echo, not only at its start).
Numerics: the central difference has a truncation error O(delta^2) and a rounding error
O(machine eps / delta), both amplified by the sensitivity of the flight (chaos). Run the
echo in float64. The step delta is chosen per system so that the largest injected change
of a coordinate or momentum is `step`.
"""
from dataclasses import dataclass, replace

import torch
import torch.nn as nn
import torch.nn.functional as F

from . import gravity as gr

G = 1.0      # gravitational constant, as in orrery.newtonian


@dataclass(frozen=True)
class System:
    """Everything that stays fixed during a flight of B independent systems.

    m:       (N,) masses of the moving bodies (inertial = gravitational), the same in every system
    src:     (B, P, 3) positions of the static sources
    msrc:    (B, P) source masses, Upsilon * brightness
    upsilon: () mass-to-light ratio the source masses were built with
    mask:    optional (N, N) mutual-interaction mask (mask[i, j] = 1 if j acts on i); None = all pairs.
             The echo is exact only for a symmetric mask.
    """
    m: torch.Tensor
    src: torch.Tensor
    msrc: torch.Tensor
    upsilon: torch.Tensor
    eps: float
    dt: float
    n_steps: int
    mask: torch.Tensor | None = None


def source_field(q, m, src, msrc, eps):
    """Acceleration (B, N, 3) of bodies at q due to the sources, and the potential energy (B,)
    of the bodies (masses m) in the sources' field, from one evaluation of the kernel.

    Same formulas as gravity.cross_accel and gravity.cross_potential (tests/test_echo.py
    checks the equality); computing both from one 1/r costs about half as much as calling
    the two functions.
    """
    inv_r = torch.rsqrt(gr.sqdist(q, src) + eps * eps)                 # (B, N, P)
    w = inv_r * inv_r * inv_r * msrc.unsqueeze(-2)
    a = G * (w @ src - w.sum(-1, keepdim=True) * q)
    phi = -G * (inv_r @ msrc.unsqueeze(-1)).squeeze(-1)                 # (B, N) potential per unit mass
    return a, (m * phi).sum(-1)


def forces(q: torch.Tensor, s: System):
    """Accelerations (B, N, 3) of the bodies at positions q, and dV/dUpsilon (B,) there."""
    a_src, V_src = source_field(q, s.m, s.src, s.msrc, s.eps)
    a = a_src + gr.pair_accel(q, s.m, G, s.eps, s.mask)
    return a, V_src / s.upsilon


def flight(q, v, pi, s: System, force_fn=forces):
    """n_steps of kick-drift-kick leapfrog of the bodies and of pi, the momentum conjugate to
    Upsilon. q, v: (B, N, 3); pi: (B,). The (q, v) part is the same arithmetic as
    gravity.leapfrog with the accelerations of orrery.newtonian (plain kernel).
    force_fn: `forces`, or a compiled version of it (torch.compile(forces))."""
    half = 0.5 * s.dt
    a, f = force_fn(q, s)
    for _ in range(s.n_steps):
        v = v + half * a
        pi = pi - half * f
        q = q + s.dt * v
        a, f = force_fn(q, s)
        v = v + half * a
        pi = pi - half * f
    return q, v, pi


def default_step(dtype) -> float:
    """machine eps^(1/3): the step that balances the O(step^2) truncation error of a central
    difference against its O(machine eps / step) rounding error (6e-6 in float64)."""
    return torch.finfo(dtype).eps ** (1.0 / 3.0)


def _check_system(s: System, allow_non_hamiltonian: bool):
    if s.upsilon.dim() != 0:
        raise ValueError(f"upsilon must be a scalar tensor, got shape {tuple(s.upsilon.shape)}")
    if s.mask is None or allow_non_hamiltonian:
        return
    if not torch.equal(s.mask, s.mask.transpose(-1, -2)):
        raise ValueError("non-symmetric interaction mask: the system is not Hamiltonian and the echo "
                         "gradient would be wrong (pass allow_non_hamiltonian=True to run it anyway)")


def echo_gradient(qT, vT, piT, gq, gv, s: System, step=None, allow_non_hamiltonian=False, force_fn=forces):
    """Gradient of a loss L(q_T, v_T) with respect to the initial state, by two echo flights.

    qT, vT: (B, N, 3) final state of `flight`; piT: (B,) final momentum conjugate to Upsilon.
    gq, gv: (B, N, 3) dL/dq_T and dL/dv_T, from the read-out.
    step:   largest injected change of a coordinate or momentum (default: default_step).
    Returns dL/dq0, dL/dv0 (B, N, 3) and dL/dUpsilon (B,), one per system: sum over the
    batch for initial conditions or an Upsilon shared by all systems.
    """
    _check_system(s, allow_non_hamiltonian)
    step = default_step(qT.dtype) if step is None else step
    B = qT.shape[0]
    m = s.m.unsqueeze(-1)                                        # (N, 1), broadcasts over (B, N, 3)
    gp = gv / m                                                  # dL/dp_T
    # delta per system: the largest component of delta * (g_p, g_q) is `step` (a zero gradient
    # gives a zero injection, and then u = 0 for any delta)
    scale = torch.maximum(gp.abs().amax((-1, -2)), gq.abs().amax((-1, -2)))
    delta = step / torch.where(scale > 0, scale, torch.ones_like(scale))
    d = delta.view(B, 1, 1)
    # the two echo starts, +delta then -delta, as one batch of 2B systems
    q_e = torch.cat([qT - d * gp, qT + d * gp])
    v_e = torch.cat([-vT - d * gq / m, -vT + d * gq / m])
    pi_e = torch.cat([-piT, -piT])
    s2 = replace(s, src=torch.cat([s.src, s.src]), msrc=torch.cat([s.msrc, s.msrc]))
    q1, v1, pi1 = flight(q_e, v_e, pi_e, s2, force_fn)
    u_q = (q1[:B] - q1[B:]) / (2 * d)
    u_p = m * (v1[:B] - v1[B:]) / (2 * d)
    u_pi = (pi1[:B] - pi1[B:]) / (2 * delta)
    return -u_p, -m * u_q, -u_pi


# ---- orrery.newtonian.NewtonianComputer(readout="moons", interacting=True), fixed masses ----

def newtonian_system(model, img, dtype=torch.float64) -> System:
    """The fixed part of the classifier's physics for a batch of images, detached, in dtype."""
    if model.readout_kind != "moons" or not model.interacting:
        raise ValueError("the echo needs NewtonianComputer(readout='moons', interacting=True)")
    if model.log_mass.requires_grad:
        raise ValueError("this echo needs fixed masses (it gives no mass gradients): "
                         "call model.log_mass.requires_grad_(False)")
    if isinstance(model.sites, nn.Parameter):
        raise ValueError("the echo does not give gradients for learned pixel sites")
    with torch.no_grad():
        src, msrc = model.sources(img.to(dtype))
        return System(m=model.log_mass.exp().to(dtype), src=src.to(dtype), msrc=msrc.to(dtype),
                      upsilon=model.log_upsilon.exp().to(dtype), eps=model.eps, dt=model.dt,
                      n_steps=model.n_steps)


def newtonian_echo(model, img, labels, step=None, dtype=torch.float64, force_fn=forces):
    """Mean cross-entropy of the classifier on (img, labels) and its gradients by echo.

    One forward flight in dtype gives the final state and the loss; autograd is used only on
    the read-out (class scores = kappa * final moon heights) for dL/dq_T, dL/dv_T and
    dL/dlog_kappa; the echo gives the gradients for q0, v0 and log_upsilon.
    Returns (loss, logits, grads) with grads keyed by parameter name, in the parameters' dtype.
    """
    s = newtonian_system(model, img, dtype)
    B = img.shape[0]
    q0 = model.q0.detach().to(dtype).expand(B, -1, -1)
    v0 = model.v0.detach().to(dtype).expand(B, -1, -1)
    with torch.no_grad():
        qT, vT, piT = flight(q0, v0, torch.zeros(B, dtype=dtype), s, force_fn)
    # the read-out is the only thing differentiated directly (it is a function of the final state)
    qT_r, vT_r = qT.clone().requires_grad_(True), vT.clone().requires_grad_(True)
    logits = model.logits_from_state(qT_r, vT_r)
    loss = F.cross_entropy(logits, labels)
    gq, gv, g_kappa = torch.autograd.grad(loss, [qT_r, vT_r, model.log_kappa], materialize_grads=True)
    with torch.no_grad():
        dq0, dv0, dU = echo_gradient(qT, vT, piT, gq, gv, s, step, force_fn=force_fn)
    grads = {"q0": dq0.sum(0), "v0": dv0.sum(0),
             "log_upsilon": s.upsilon * dU.sum(),                  # dL/dlog U = U dL/dU
             "log_kappa": g_kappa}
    params = dict(model.named_parameters())
    return loss.detach(), logits.detach(), {n: g.to(params[n].dtype) for n, g in grads.items()}
