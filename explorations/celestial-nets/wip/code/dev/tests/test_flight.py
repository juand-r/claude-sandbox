"""orrery.flight: the block-structured forces against the plain formulas, and the echo gradient
against backpropagation for every input that can be trained."""
import pytest
import torch

from orrery import flight as fl
from orrery import gravity as gr

D = torch.float64
EPS, DT, STEPS = 0.7, 0.1, 25


def random_system(B=3, N=7, P=5, seed=0):
    g = torch.Generator().manual_seed(seed)
    q0 = 1.5 * torch.randn(B, N, 3, generator=g, dtype=D)
    v0 = 0.3 * torch.randn(B, N, 3, generator=g, dtype=D)
    m = 0.3 + torch.rand(B, N, generator=g, dtype=D)
    src = 2.0 * torch.randn(B, P, 3, generator=g, dtype=D)
    msrc = 0.1 + torch.rand(B, P, generator=g, dtype=D)
    return q0, v0, m, src, msrc


def random_loss(q, v, seed=1):
    """Smooth and nonlinear in both final positions and final velocities."""
    g = torch.Generator().manual_seed(seed)
    cq, cv = (torch.randn(q.shape, generator=g, dtype=D) for _ in range(2))
    return (torch.tanh(cq * q) + 0.5 * torch.sin(cv * v)).sum() + (q[:, 0] * v[:, 1]).sum()


def block_mask(N, n_massive):
    """1 where j acts on i: every pair except light-light and self."""
    light = torch.arange(N) >= n_massive
    return (~(light[:, None] & light[None, :])).to(D) * (1 - torch.eye(N, dtype=D))


@pytest.mark.parametrize("n_massive", [0, 3, 7])
def test_accelerations_match_plain_formulas(n_massive):
    q, _, m, src, msrc = random_system()
    spec = fl.FlightSpec(EPS, DT, STEPS, n_massive)
    expected = (gr.pair_accel(q, m, 1.0, EPS, block_mask(q.shape[1], n_massive))
                + gr.cross_accel(q, src, msrc, 1.0, EPS))
    assert torch.allclose(fl.acceleration(q, m, src, msrc, spec), expected, atol=1e-12)


@pytest.mark.parametrize("n_massive", [0, 3, 7])
def test_potential_slopes_are_derivatives_of_the_energy(n_massive):
    q, _, m, src, msrc = random_system()
    spec = fl.FlightSpec(EPS, DT, STEPS, n_massive)
    m, msrc = m.requires_grad_(), msrc.requires_grad_()
    mask = block_mask(q.shape[1], n_massive)
    inv = torch.rsqrt(gr.sqdist(q, q) + EPS ** 2) * mask
    V = -0.5 * torch.einsum("bi,bij,bj->", m, inv, m) + gr.cross_potential(q, m, src, msrc, 1.0, EPS).sum()
    dm, dsrc = torch.autograd.grad(V, (m, msrc))
    phi, psi = fl.potential_slopes(q, m, msrc, spec, fl._inverse_distances(q, src, spec))
    assert torch.allclose(phi, dm, atol=1e-12) and torch.allclose(psi, dsrc, atol=1e-12)


@pytest.mark.parametrize("n_massive", [0, 3, 7])
@pytest.mark.parametrize("sources", [True, False])
def test_echo_gradients_match_backpropagation(n_massive, sources):
    if n_massive == 0 and not sources:
        pytest.skip("no forces at all")
    leaves = random_system()
    grads = {}
    for how in fl.GRADS:
        q0, v0, m, src, msrc = (t.clone().requires_grad_() for t in leaves)
        ext = (src.detach(), msrc) if sources else (None, None)
        q, v = fl.fly(q0, v0, m, *ext, eps=EPS, dt=DT, n_steps=STEPS, n_massive=n_massive, grad=how)
        random_loss(q, v).backward()
        grads[how] = [t.grad for t in (q0, v0, m) + ((msrc,) if sources else ())]
        grads[how + "_out"] = (q.detach(), v.detach())
    for a, b in zip(grads["autograd_out"], grads["echo_out"]):
        assert torch.allclose(a, b, atol=1e-11)                    # the same forward flight
    for name, a, b in zip(("q0", "v0", "m", "msrc"), grads["autograd"], grads["echo"]):
        if name == "m" and n_massive == 0:
            # independent test particles: a body's own mass cannot change its path (equivalence
            # principle), so autograd finds no dependence and the echo must measure zero
            assert a is None and b.abs().max() < 1e-7 * grads["autograd"][0].norm()
            continue
        assert a.norm() > 1e-3, f"{name}: gradient too small to test"
        assert (a - b).norm() / a.norm() < 1e-7, name


@pytest.mark.parametrize("n_massive", [0, 3, 7])
@pytest.mark.parametrize("sources", [True, False])
def test_c_engine_matches_the_reference(n_massive, sources):
    """nbody.c against the PyTorch reference: final state and accumulated momenta."""
    q0, v0, m, src, msrc = random_system()
    msrc[0, -2:] = 0.0                                             # trailing massless sources
    if not sources:
        src = msrc = None
    spec = fl.FlightSpec(EPS, DT, STEPS, n_massive)
    expected = fl._fly_with_slopes(q0, v0, m, src, msrc, spec)
    for a, b in zip(expected, fl.nbody.fly(q0, v0, m, src, msrc, spec, slopes=True)):
        assert (a is None and b is None) or torch.allclose(a, b, atol=1e-11, rtol=1e-11)
    for a, b in zip(expected, fl.nbody.fly(q0, v0, m, src, msrc, spec)):
        assert torch.allclose(a, b, atol=1e-11, rtol=1e-11)


def test_echo_rejects_massless_bodies():
    q0, v0, m, src, msrc = random_system()
    m[0, 0] = 0.0
    with pytest.raises(ValueError, match="positive masses"):
        fl.fly(q0, v0, m, src, msrc, eps=EPS, dt=DT, n_steps=2, grad="echo")


def test_total_momentum_is_conserved_without_sources():
    """Newton's third law holds for the block structure (light bodies pull back on massive ones)."""
    q0, v0, m, _, _ = random_system()
    _, v = fl.fly(q0, v0, m, eps=EPS, dt=DT, n_steps=STEPS, n_massive=3)
    p0, p1 = ((m[..., None] * u).sum(1) for u in (v0, v))
    assert torch.allclose(p0, p1, atol=1e-12)


def test_float32_parameters_get_float32_gradients():
    q0, v0, m, src, msrc = (t.float().requires_grad_() for t in random_system())
    q, v = fl.fly(q0, v0, m, src.detach(), msrc, eps=EPS, dt=DT, n_steps=STEPS, grad="echo")
    assert q.dtype == torch.float32
    q.square().sum().backward()
    assert q0.grad.dtype == torch.float32 and torch.isfinite(m.grad).all()


# Worst relative error against float64 backpropagation, measured over 20 seeds of random_system()
# and the five configurations below (fixes_work/checks/t1_measure.py): one echo in float64 1.2e-6
# (the one-sided difference is only first order in delta); two echoes in float32 2.4e-3 (rounding
# in float32, divided by a signal of about e^(1/3) = 5e-3). The tolerances leave a margin of 4 to 8.
ECHO_VARIANTS = {(1, torch.float64): 1e-5, (2, torch.float32): 1e-2}


@pytest.mark.parametrize("echoes, precision", list(ECHO_VARIANTS))
@pytest.mark.parametrize("n_massive", [0, 3, 7])
@pytest.mark.parametrize("sources", [True, False])
def test_one_echo_and_single_precision_echoes_match_backpropagation(echoes, precision, n_massive, sources):
    if n_massive == 0 and not sources:
        pytest.skip("no forces at all")
    leaves = random_system()
    grads = {}
    for how in fl.GRADS:
        q0, v0, m, src, msrc = (t.clone().requires_grad_() for t in leaves)
        ext = (src.detach(), msrc) if sources else (None, None)
        q, v = fl.fly(q0, v0, m, *ext, eps=EPS, dt=DT, n_steps=STEPS, n_massive=n_massive, grad=how,
                      echoes=echoes, precision=precision)
        random_loss(q, v).backward()
        grads[how] = {"q0": q0.grad, "v0": v0.grad, "m": m.grad, "msrc": msrc.grad if sources else None}
    for name, a in grads["autograd"].items():
        if a is None:                   # m without massive bodies (see above), msrc without sources
            continue
        b = grads["echo"][name]
        assert b.dtype == D
        assert (a - b).norm() / a.norm() < ECHO_VARIANTS[echoes, precision], name


def test_fly_rejects_inputs_it_cannot_fly():
    q0, v0, m, src, msrc = random_system()
    kw = dict(eps=EPS, dt=DT, n_steps=2)
    cases = {"q0 must have shape": (q0[0], v0, m, src, msrc, kw),
             "v0 has shape": (q0, v0[:, :-1], m, src, msrc, kw),
             "m has shape": (q0, v0, m[:, :-1], src, msrc, kw),
             "src must have shape": (q0, v0, m, src[..., :2], msrc, kw),
             "msrc has shape": (q0, v0, m, src, msrc[:, :-1], kw),
             "n_massive must be between": (q0, v0, m, src, msrc, dict(kw, n_massive=8)),
             "n_massive must be between ": (q0, v0, m, src, msrc, dict(kw, n_massive=-1)),
             "eps must be positive": (q0, v0, m, src, msrc, dict(kw, eps=0.0)),
             "eps must be positive ": (q0, v0, m, src, msrc, dict(kw, eps=-0.5))}
    for message, (*tensors, options) in cases.items():
        for how in fl.GRADS:
            with pytest.raises(ValueError, match=message.strip()):
                fl.fly(*tensors, grad=how, **options)


def test_shared_launch_velocities_and_masses_broadcast_in_both_modes():
    """v0 (1, N, 3), m (N,) and msrc (P,) shared by all B flights: the echo must sum the
    gradient over the batch as backpropagation does."""
    q0, v0, m, src, msrc = random_system()
    shared = (q0, v0[:1], m[0], src, msrc[0])
    grads = {}
    for how in fl.GRADS:
        x = [t.clone().requires_grad_() for t in shared]
        q, v = fl.fly(x[0], x[1], x[2], x[3].detach(), x[4], eps=EPS, dt=DT, n_steps=STEPS, grad=how)
        grads[how] = torch.autograd.grad(random_loss(q, v), [x[0], x[1], x[2], x[4]])
    for a, b in zip(*grads.values()):
        assert a.shape == b.shape and (a - b).norm() / a.norm() < 1e-7


def test_echo_refuses_trainable_source_positions_and_second_derivatives():
    q0, v0, m, src, msrc = random_system()
    with pytest.raises(ValueError, match="no gradient for the source positions"):
        fl.fly(q0, v0, m, src.clone().requires_grad_(), msrc, eps=EPS, dt=DT, n_steps=2, grad="echo")
    x = q0.clone().requires_grad_()
    q, _ = fl.fly(x, v0, m, src, msrc, eps=EPS, dt=DT, n_steps=STEPS, grad="echo")
    first, = torch.autograd.grad(q.square().sum(), x, create_graph=True)
    # once_differentiable cuts the first derivative off from x and hangs an error on it
    with pytest.raises(RuntimeError, match="not have been used in the graph"):
        torch.autograd.grad(first.sum(), x)
    with pytest.raises(RuntimeError, match="differentiate twice"):
        first.sum().backward()


@pytest.mark.parametrize("engine", fl.ENGINES)
def test_echo_with_an_empty_set_of_sources(engine):
    """Sources given as tensors with P = 0 (an image without ink): the same gradients as
    backpropagation, including the empty one of msrc."""
    q0, v0, m, _, _ = random_system()
    src, msrc = torch.zeros(3, 0, 3, dtype=D), torch.zeros(3, 0, dtype=D)
    grads = {}
    for how in fl.GRADS:
        x = [t.clone().requires_grad_() for t in (q0, v0, m, msrc)]
        q, v = fl.fly(x[0], x[1], x[2], src, x[3], eps=EPS, dt=DT, n_steps=STEPS, grad=how, engine=engine)
        grads[how] = torch.autograd.grad(random_loss(q, v), x)
    for name, a, b in zip(("q0", "v0", "m", "msrc"), *grads.values()):
        assert a.shape == b.shape, name
        if a.numel():
            assert (a - b).norm() / a.norm() < 1e-7, name


def test_c_simulator_rejects_inputs_it_cannot_read():
    q0, v0, m, src, msrc = random_system()
    spec = fl.FlightSpec(EPS, DT, 2, 7)
    cases = {"q must have shape": (q0[0], v0, m, src, msrc, spec),
             "v must have shape": (q0, v0[:, :-1], m, src, msrc, spec),
             "m must have shape": (q0, v0, m[:, :-1], src, msrc, spec),
             "src must have shape": (q0, v0, m, src[0], msrc, spec),
             "msrc must have shape": (q0, v0, m, src, msrc[:, :-1], spec),
             "give both src and msrc": (q0, v0, m, src, None, spec),
             "n_massive must be between": (q0, v0, m, src, msrc, fl.FlightSpec(EPS, DT, 2, 8))}
    for message, args in cases.items():
        with pytest.raises(ValueError, match=message):
            fl.nbody.fly(*args)
    with pytest.raises(ValueError, match="not differentiable"):
        fl.nbody.fly(q0.clone().requires_grad_(), v0, m, src, msrc, spec)
    with torch.no_grad():
        fl.nbody.fly(q0.clone().requires_grad_(), v0, m, src, msrc, spec)


def test_nan_source_mass_gives_nan_on_the_c_simulator():
    """A NaN must not vanish: with -ffast-math alone the C flight treated it as zero."""
    q0, v0, m, src, msrc = random_system()
    spec = fl.FlightSpec(EPS, DT, STEPS, 3)
    for k in (-1, 0):
        bad = msrc.clone()
        bad[0, k] = float("nan")
        q, v = fl.nbody.fly(q0, v0, m, src, bad, spec)
        assert torch.isnan(q[0]).all() and torch.isfinite(q[1:]).all(), k


def chaos_system():
    """Six bodies (masses 0.01 to 6, eps 0.14) of verify_core/echo_math/repro_chaos.py: the echo is
    accurate for 50 steps (error 2e-9) and wrong by 2e-2 after 350 (fixes_work/checks/t3_measure.py)."""
    import numpy as np
    rng = np.random.default_rng(12058)
    q0, v0 = rng.standard_normal((6, 3)), 0.4 * rng.standard_normal((6, 3))
    m = np.exp(rng.uniform(np.log(0.01), np.log(6.0), 6))
    w = torch.tensor(np.random.default_rng(0).standard_normal((1, 6, 3)))
    return [torch.tensor(a)[None] for a in (q0, v0, m)], w


@pytest.mark.parametrize("n_steps, chaotic", [(50, False), (350, True)])
def test_arrival_check_flags_the_chaotic_flight(n_steps, chaotic):
    leaves, w = chaos_system()
    grads = {}
    for how in fl.GRADS:
        x = [t.clone().requires_grad_() for t in leaves]
        fl.reset_echo_check()
        q, _ = fl.fly(*x, eps=0.14, dt=0.02, n_steps=n_steps, grad=how)
        grads[how] = torch.autograd.grad(torch.sin(w * q).sum(), x)
    error = max(((a - b).norm() / a.norm()).item() for a, b in zip(*grads.values()))
    assert (fl.echo_check() > fl.ECHO_CHECK_LIMIT) == chaotic
    assert (error > 1e-3) == chaotic
    fl.reset_echo_check()
    assert fl.echo_check() == 0.0
