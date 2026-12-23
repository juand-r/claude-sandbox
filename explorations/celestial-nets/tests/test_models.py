"""Model-level checks: causality of the language models, shapes, patchify round trip."""
import pytest
import torch

from orrery.transformer import CharLM, PatchClassifier, FlowNet, patchify, unpatchify

MIXERS = [
    ("softmax", {}),
    ("grav", {"mode": "nbody"}),
    ("grav", {"mode": "restricted"}),
    ("grav", {"mode": "restricted", "d_value": 5}),
    ("grav", {"mode": "nbody", "normalize": True}),
]


@pytest.mark.parametrize("mixer,kw", MIXERS)
@pytest.mark.parametrize("order", [1, 2])
def test_lm_is_causal(mixer, kw, order):
    torch.manual_seed(0)
    model = CharLM(vocab=11, d=32, n_layers=2, n_heads=4, ctx_len=16, mixer=mixer, mixer_kw=kw, order=order)
    idx = torch.randint(0, 11, (2, 16))
    out = model(idx)
    idx2 = idx.clone()
    idx2[:, 10:] = (idx2[:, 10:] + 1) % 11      # change only the future
    out2 = model(idx2)
    torch.testing.assert_close(out[:, :10], out2[:, :10], rtol=0, atol=1e-5)
    assert (out[:, 10:] - out2[:, 10:]).abs().max() > 1e-4


@pytest.mark.parametrize("mixer,kw", MIXERS)
def test_shapes_and_gradients(mixer, kw):
    torch.manual_seed(0)
    clf = PatchClassifier(img_size=28, patch=4, d=32, n_layers=2, n_heads=4, mixer=mixer, mixer_kw=kw)
    x = torch.randn(3, 1, 28, 28)
    logits = clf(x)
    assert logits.shape == (3, 10)
    logits.sum().backward()
    assert all(p.grad is not None for p in clf.parameters() if p.requires_grad)
    flow = FlowNet(img_size=28, patch=4, d=32, n_layers=2, n_heads=4, mixer=mixer, mixer_kw=kw)
    v = flow(x, torch.rand(3), torch.tensor([0, 5, 10]))
    assert v.shape == x.shape


def test_patchify_roundtrip():
    x = torch.randn(2, 3, 32, 32)
    torch.testing.assert_close(unpatchify(patchify(x, 4), 4, 3, 32, 32), x)


def test_hamiltonian_force_is_gradient_and_lm_causal():
    from orrery.hamiltonian import HamiltonianLM, HamiltonianLayer
    from orrery import gravity as gr
    torch.manual_seed(0)
    # (1) without a mask, the layer force is -grad of the potential (per unit mass)
    layer = HamiltonianLayer(8, n_heads=2, n_sheets=5).double()
    q = torch.randn(1, 6, 8, dtype=torch.float64, requires_grad=True)
    m = (torch.rand(1, 2, 6, dtype=torch.float64) + 0.5)          # same mass in both heads
    m = m[:, :1].expand(-1, 2, -1)
    mask = gr.pair_mask(6, dtype=torch.float64)
    f = layer(q, m, mask)
    # potential: gravity in head spaces + sheets
    P, G, eps = layer.grav.P, layer.grav.log_G.exp(), layer.grav.log_eps.exp()
    x = (q @ P.t()).view(1, 6, 2, 3).transpose(1, 2)
    inv_r = torch.rsqrt(gr.sqdist(x, x) + eps ** 2)
    mm = m.unsqueeze(-1) * m.unsqueeze(-2)
    U = -0.5 * (G * mm * inv_r * mask).sum()
    s = layer.sheets
    # external potential energy of body i is m_i * phi(q_i) (the sheet force is per unit mass)
    phi = (torch.nn.functional.softplus(s.raw_c) * torch.log(torch.cosh(q @ s.W.t() + s.b))).sum(-1)
    U = U + (m[:, 0] * phi).sum()
    (grad,) = torch.autograd.grad(U, q)
    torch.testing.assert_close(m[0, 0][:, None] * f[0], -grad[0])
    # (2) the language model is causal
    lm = HamiltonianLM(vocab=11, d=16, n_layers=2, n_heads=2, ctx_len=12)
    idx = torch.randint(0, 11, (2, 12))
    out = lm(idx)
    idx2 = idx.clone()
    idx2[:, 8:] = (idx2[:, 8:] + 1) % 11
    torch.testing.assert_close(out[:, :8], lm(idx2)[:, :8], rtol=0, atol=1e-5)


def test_newtonian_lm_is_causal():
    from orrery.newtonian_lm import NewtonianLM
    torch.manual_seed(0)
    lm = NewtonianLM(vocab=11, ctx_len=12, K=3, n_steps=4)
    idx = torch.randint(0, 11, (2, 12))
    out = lm(idx)
    idx2 = idx.clone()
    idx2[:, 7:] = (idx2[:, 7:] + 1) % 11
    out2 = lm(idx2)
    torch.testing.assert_close(out[:, :7], out2[:, :7], rtol=0, atol=1e-5)
    assert (out[:, 7:] - out2[:, 7:]).abs().max() > 1e-4
