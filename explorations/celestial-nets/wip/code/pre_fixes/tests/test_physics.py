"""Physics checks for orrery.gravity and orrery.fields (float64 throughout)."""
import math

import pytest
import torch

from orrery import gravity as gr
from orrery import fields

torch.set_default_dtype(torch.float64)


def random_cluster(n=6, d=3, seed=0):
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, d, generator=g)
    m = torch.rand(n, generator=g) + 0.5
    return x, m


def test_pair_force_is_minus_gradient_of_potential():
    x, m = random_cluster()
    x.requires_grad_(True)
    U = gr.pair_potential(x, m, G=1.3, eps=0.4)
    (grad,) = torch.autograd.grad(U, x)
    a = gr.pair_accel(x.detach(), m, G=1.3, eps=0.4)
    # m_i a_i = -dU/dx_i
    torch.testing.assert_close(m[:, None] * a, -grad, rtol=1e-10, atol=1e-12)


def test_cross_force_is_minus_gradient_of_potential():
    x, m = random_cluster(n=4, seed=1)
    src, msrc = random_cluster(n=9, seed=2)
    x.requires_grad_(True)
    U = gr.cross_potential(x, m, src, msrc, G=0.7, eps=0.3)
    (grad,) = torch.autograd.grad(U, x)
    a = gr.cross_accel(x.detach(), src, msrc, G=0.7, eps=0.3)
    torch.testing.assert_close(m[:, None] * a, -grad, rtol=1e-10, atol=1e-12)


def test_momentum_conservation():
    x, m = random_cluster(n=10, seed=3)
    a = gr.pair_accel(x, m, eps=0.2)
    total_force = (m[:, None] * a).sum(0)
    assert total_force.abs().max() < 1e-12


def test_per_head_broadcasting_matches_loop():
    # (H, N, d) positions with one G and eps per head
    g = torch.Generator().manual_seed(4)
    x = torch.randn(3, 5, 3, generator=g)
    m = torch.rand(3, 5, generator=g)
    G = torch.tensor([0.5, 1.0, 2.0]).view(3, 1, 1)
    eps = torch.tensor([0.1, 0.5, 1.0]).view(3, 1, 1)
    a = gr.pair_accel(x, m, G=G, eps=eps)
    for h in range(3):
        ah = gr.pair_accel(x[h], m[h], G=G[h].item(), eps=eps[h].item())
        torch.testing.assert_close(a[h], ah)


def _energy(q, v, m, eps):
    return gr.kinetic_energy(v, m) + gr.pair_potential(q, m, eps=eps)


def test_leapfrog_energy_conservation():
    q, m = random_cluster(n=8, seed=5)
    v = 0.3 * torch.randn(8, 3, generator=torch.Generator().manual_seed(6))
    eps = 0.5
    E0 = _energy(q, v, m, eps)
    qT, vT = gr.leapfrog(q, v, lambda q: gr.pair_accel(q, m, eps=eps), dt=1e-3, n_steps=2000)
    rel = ((_energy(qT, vT, m, eps) - E0) / E0).abs()
    assert rel < 1e-6, rel


def test_leapfrog_time_reversibility():
    q, m = random_cluster(n=8, seed=7)
    v = 0.3 * torch.randn(8, 3, generator=torch.Generator().manual_seed(8))
    acc = lambda q: gr.pair_accel(q, m, eps=0.5)
    qT, vT = gr.leapfrog(q, v, acc, dt=0.01, n_steps=300)
    q0, v0 = gr.leapfrog(qT, -vT, acc, dt=0.01, n_steps=300)
    torch.testing.assert_close(q0, q, rtol=0, atol=1e-9)
    torch.testing.assert_close(-v0, v, rtol=0, atol=1e-9)


def test_kepler_third_law():
    # Two bodies on a circular orbit of separation a: period 2 pi sqrt(a^3 / (G (m1 + m2))).
    m1, m2, a, G = 1.0, 0.001, 2.0, 1.0
    M = m1 + m2
    w = math.sqrt(G * M / a**3)
    r1, r2 = a * m2 / M, a * m1 / M
    q = torch.tensor([[-r1, 0.0, 0.0], [r2, 0.0, 0.0]])
    v = torch.tensor([[0.0, -w * r1, 0.0], [0.0, w * r2, 0.0]])
    m = torch.tensor([m1, m2])
    period = 2 * math.pi / w
    n = 20000
    qT, _ = gr.leapfrog(q, v, lambda q: gr.pair_accel(q, m, G=G, eps=1e-9), dt=period / n, n_steps=n)
    torch.testing.assert_close(qT, q, rtol=0, atol=1e-6)


def test_causal_mask_blocks_future():
    x, m = random_cluster(n=7, seed=9)
    mask = gr.causal_mask(7, include_self=False)
    a = gr.pair_accel(x, m, mask=mask)
    x2 = x.clone()
    x2[5:] += 3.0  # move only the last two bodies
    a2 = gr.pair_accel(x2, m, mask=mask)
    torch.testing.assert_close(a[:5], a2[:5])
    assert (a[5:] - a2[5:]).abs().max() > 1e-3


def test_sheet_field_matches_numerical_integral():
    # Field of a sech^2 slab from direct integration of Poisson's equation in 1-D:
    # g(z) = -2 pi G (mass above minus mass below)   (Gauss's law for planar symmetry)
    S, z0, G = 1.7, 0.6, 1.0
    zs = torch.linspace(-20, 20, 400001)
    rho = (S / (2 * z0)) / torch.cosh(zs / z0) ** 2
    dz = zs[1] - zs[0]
    for z in (-1.3, -0.2, 0.0, 0.5, 2.0):
        below = rho[zs < z].sum() * dz
        above = rho[zs > z].sum() * dz
        g_numeric = -2 * math.pi * G * (below - above)
        x = torch.tensor([[0.0, 0.0, z]])
        n = torch.tensor([[0.0, 0.0, 1.0]])
        g = fields.sheet_accel(x, n, torch.zeros(1), torch.tensor([S]), torch.tensor([z0]), G)
        assert abs(g[0, 2].item() - g_numeric.item()) < 1e-3, (z, g, g_numeric)


def test_sheet_force_is_minus_gradient_of_potential():
    g = torch.Generator().manual_seed(10)
    x = torch.randn(5, 4, generator=g, requires_grad=True)
    n = torch.nn.functional.normalize(torch.randn(3, 4, generator=g), dim=-1)
    b, S, z0 = torch.randn(3, generator=g), torch.rand(3, generator=g), torch.rand(3, generator=g) + 0.2
    U = fields.sheet_potential(x, n, b, S, z0).sum()
    (grad,) = torch.autograd.grad(U, x)
    torch.testing.assert_close(fields.sheet_accel(x.detach(), n, b, S, z0), -grad)


def test_fused_plummer_matches_reference_and_gradcheck():
    g = torch.Generator().manual_seed(11)
    # batch of 2, 3 heads, 4 targets, 5 sources, 3-D; per-head G and eps
    x = torch.randn(2, 3, 4, 3, generator=g, requires_grad=True)
    y = torch.randn(2, 3, 5, 3, generator=g, requires_grad=True)
    m = (torch.rand(2, 3, 5, generator=g) + 0.1).requires_grad_(True)
    G = (torch.rand(3, 1, 1, generator=g) + 0.5).requires_grad_(True)
    eps = (torch.rand(3, 1, 1, generator=g) + 0.3).requires_grad_(True)
    mask = (torch.rand(4, 5, generator=g) > 0.3).double()
    ref = gr.cross_accel(x, y, m, G=G, eps=eps, mask=mask)
    out = gr.plummer_accel(x, y, m, G=G, eps=eps, mask=mask)
    torch.testing.assert_close(out, ref)
    assert torch.autograd.gradcheck(
        lambda x, y, m, G, eps: gr.plummer_accel(x, y, m, G, eps, mask), (x, y, m, G, eps))


def test_fused_pair_gravity_gradcheck():
    # same tensor as targets and sources (mutual gravity), causal mask
    g = torch.Generator().manual_seed(12)
    x = torch.randn(2, 6, 3, generator=g, requires_grad=True)
    m = (torch.rand(2, 6, generator=g) + 0.1).requires_grad_(True)
    mask = gr.pair_mask(6, causal=True, dtype=torch.float64)
    ref = gr.pair_accel(x, m, eps=0.4, mask=gr.causal_mask(6, include_self=False))
    out = gr.plummer_accel(x, x, m, eps=0.4, mask=mask)
    torch.testing.assert_close(out, ref)
    assert torch.autograd.gradcheck(lambda x, m: gr.plummer_accel(x, x, m, 1.0, 0.4, mask), (x, m))


def test_gauss_law_kernel_is_gravity_in_D_dimensions():
    """GravMix's "gauss" kernel (gravity.gauss_kernel): in D dimensions Gauss's law makes the
    field of a point mass fall as r^-(D-1), so the softened force r * kernel(r) must reduce to
    eps^D r^-(D-1) for r >> eps. In D = 3 the kernel must be eps^3 times the Plummer kernel."""
    D, eps = 7, 0.3
    r = torch.tensor([10.0, 20.0, 40.0], dtype=torch.float64)
    force = r * gr.gauss_kernel(r ** 2, eps, D / 2)
    assert torch.allclose(force * r ** (D - 1), torch.full_like(r, eps ** D), rtol=0.01)
    r2 = torch.linspace(0.0, 25.0, 51, dtype=torch.float64)
    assert torch.allclose(gr.gauss_kernel(r2, eps, 1.5), eps ** 3 * gr.plummer_kernel(r2, eps))
