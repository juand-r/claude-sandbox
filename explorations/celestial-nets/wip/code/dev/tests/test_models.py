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
    ("grav", {"mode": "restricted", "d_value": 5, "law": "gauss"}),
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


def test_hamiltonian_flownet_force_is_gradient_and_shapes():
    """Every layer of the Hamiltonian flow net is conservative (non-causal, all pairs), and
    the network maps images to velocities of the same shape with gradients everywhere."""
    import torch.nn.functional as F
    from orrery import gravity as gr
    from orrery.hamiltonian import HamiltonianFlowNet
    torch.manual_seed(0)
    net = HamiltonianFlowNet(d=16, n_layers=2, n_heads=2, n_sheets=8).double()
    x = torch.randn(3, 1, 28, 28, dtype=torch.float64)
    t = torch.rand(3, dtype=torch.float64)
    y = torch.tensor([0, 5, 10])
    out = net(x, t, y)
    assert out.shape == x.shape
    out.square().sum().backward()
    # out is zero-initialized, so only the read-out gets gradient at step 0; nudge it and retry
    with torch.no_grad():
        net.out.weight.normal_(0, 0.1)
    net.zero_grad()
    net(x, t, y).square().sum().backward()
    assert all(p.grad is not None and p.grad.abs().sum() > 0 for n, p in net.named_parameters()), \
        [n for n, p in net.named_parameters() if p.grad is None or p.grad.abs().sum() == 0]
    # conservative: layer force (per unit mass) on body i = -dU/dq_i / m_i for the full system
    layer = net.layers[0]
    q = torch.randn(2, 7, 16, dtype=torch.float64, requires_grad=True)
    m = torch.rand(2, 7, dtype=torch.float64) + 0.5
    mh = m.unsqueeze(1).expand(-1, 2, -1)
    mask = gr.pair_mask(7, causal=False, dtype=torch.float64)
    f = layer(q, mh, mask)
    x_h = (q @ layer.grav.P.t()).view(2, 7, 2, 3).transpose(1, 2)
    r2 = gr.sqdist(x_h, x_h) + layer.grav.log_eps.exp() ** 2
    U_grav = -(layer.grav.log_G.exp() * mh.unsqueeze(-1) * mh.unsqueeze(-2) * mask / r2.sqrt()).sum((1, 2, 3)) / 2
    c = F.softplus(layer.sheets.raw_c)
    U_sheet = (m.unsqueeze(-1) * c * torch.log(torch.cosh(q @ layer.sheets.W.t() + layer.sheets.b))).sum((1, 2))
    grad, = torch.autograd.grad((U_grav + U_sheet).sum(), q)
    torch.testing.assert_close(m.unsqueeze(-1) * f, -grad)


def test_newtonian_flow_photograph_and_gradients():
    from orrery.newtonian_flow import NewtonianFlow
    torch.manual_seed(0)
    net = NewtonianFlow(n_probes=8, n_steps=5, readout="stars").double()
    # a single bright star at the origin, in the plane, lights the centre of the image
    q = torch.zeros(1, 1, 3, dtype=torch.float64)
    img = net.photograph(q)[0, 0]
    r, c = divmod(int(img.argmax()), 28)
    assert {r, c} <= {13, 14} and img.max() > 0 and img[0, 0] == -1
    # a star far from the plane is out of the depth of field: (almost) no light
    assert net.photograph(torch.tensor([[[0.0, 0.0, 8.0]]], dtype=torch.float64)).max() < -0.99
    # every parameter receives gradient through the leapfrog integration and the photograph
    x = torch.randn(4, 1, 28, 28, dtype=torch.float64)
    out = net(x, torch.rand(4, dtype=torch.float64), torch.tensor([0, 3, 10, 3]))
    assert out.shape == x.shape and out.min() >= -1 and out.max() <= 1
    out.sum().backward()
    for name, p in net.named_parameters():
        assert p.grad is not None and p.grad.abs().sum() > 0, name
