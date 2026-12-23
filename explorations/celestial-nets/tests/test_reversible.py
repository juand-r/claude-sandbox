"""Reversible (time-reversal) backprop must give the same gradients as ordinary autograd."""
import torch

from orrery import gravity as gr
from orrery.hamiltonian import HamiltonianLayer
from orrery.reversible import reversible_kick_drift, kick_drift, reconstruction_error


def _setup(dtype, n_layers=6, seed=0):
    torch.manual_seed(seed)
    layers = torch.nn.ModuleList([HamiltonianLayer(12, n_heads=2, n_sheets=16) for _ in range(n_layers)]).to(dtype)
    q = torch.randn(2, 7, 12, dtype=dtype, requires_grad=True)
    v = (0.1 * torch.randn(2, 7, 12, dtype=dtype)).requires_grad_(True)
    m = (torch.rand(2, 1, 7, dtype=dtype) + 0.5).expand(-1, 2, -1).contiguous().requires_grad_(True)
    mask = gr.pair_mask(7, causal=True, dtype=dtype)
    return layers, q, v, (m, mask)


def _grads(fn, layers, q, v, aux):
    qT, vT = fn(layers, q, v, aux, dt=0.5)
    loss = (qT.sin() * 1.3).sum() + (vT ** 2).sum()
    params = list(layers.parameters())
    return torch.autograd.grad(loss, [q, v, aux[0]] + params)


def test_reversible_gradients_match_autograd_float64():
    layers, q, v, aux = _setup(torch.float64)
    g_ref = _grads(kick_drift, layers, q, v, aux)
    g_rev = _grads(reversible_kick_drift, layers, q, v, aux)
    for a, b in zip(g_ref, g_rev):
        torch.testing.assert_close(a, b, rtol=1e-9, atol=1e-11)


def test_reversible_gradients_match_autograd_float32():
    layers, q, v, aux = _setup(torch.float32)
    g_ref = _grads(kick_drift, layers, q, v, aux)
    g_rev = _grads(reversible_kick_drift, layers, q, v, aux)
    for a, b in zip(g_ref, g_rev):
        torch.testing.assert_close(a, b, rtol=1e-4, atol=1e-5)


def test_reconstruction_error_small():
    layers, q, v, aux = _setup(torch.float32)
    eq, ev = reconstruction_error(layers, q.detach(), v.detach(), aux, dt=0.5)
    assert eq < 1e-4 and ev < 1e-4, (eq, ev)
