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
