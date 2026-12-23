"""Echo backpropagation (orrery/echo.py) against autograd, in float64.

The echo measures dL/d(initial state) with forward flights only. Each test compares it with
backpropagation through an independent implementation of the same flight: gravity.leapfrog,
or the classifier's own forward pass.
"""
import pytest
import torch
import torch.nn.functional as F

from orrery import echo
from orrery import gravity as gr
from orrery.newtonian import NewtonianComputer

F64 = torch.float64
GRAD_RTOL = 1e-6        # echo vs autograd: relative error of each gradient
REVERSAL_ATOL = 1e-10   # unperturbed echo vs the time-reversed initial state
MISMATCH_MIN = 0.1      # without Newton's third law the echo must miss autograd by at least this


def rel_err(a, b):
    return ((a - b).norm() / b.norm()).item()


def nbody_case(seed=0, B=3, N=5, P=8):
    """B systems, each with N bodies of unequal masses and P static sources, and a random
    linear loss L = sum(A * q_T) + sum(C * v_T)."""
    g = torch.Generator().manual_seed(seed)
    r = lambda *shape: torch.randn(*shape, generator=g, dtype=F64)
    u = lambda *shape: torch.rand(*shape, generator=g, dtype=F64)
    return dict(q0=1.5 * r(B, N, 3), v0=0.3 * r(B, N, 3), m=u(N) + 0.3, src=2.0 * r(B, P, 3),
                light=u(B, P) + 0.2, upsilon=torch.tensor(0.7, dtype=F64), eps=0.5, dt=0.05,
                n_steps=60, A=r(B, N, 3), C=r(B, N, 3))


def system(c, mask=None):
    return echo.System(m=c["m"], src=c["src"], msrc=c["upsilon"] * c["light"], upsilon=c["upsilon"],
                       eps=c["eps"], dt=c["dt"], n_steps=c["n_steps"], mask=mask)


def autograd_linear(c, mask=None):
    """(dL/dq0, dL/dv0, dL/dUpsilon) by backpropagation through gravity.leapfrog."""
    q0, v0, ups = (c[k].clone().requires_grad_(True) for k in ("q0", "v0", "upsilon"))
    msrc = ups * c["light"]
    acc = lambda q: (gr.cross_accel(q, c["src"], msrc, 1.0, c["eps"])
                     + gr.pair_accel(q, c["m"], 1.0, c["eps"], mask))
    qT, vT = gr.leapfrog(q0, v0, acc, c["dt"], c["n_steps"])
    L = (c["A"] * qT).sum() + (c["C"] * vT).sum()
    return torch.autograd.grad(L, [q0, v0, ups])


def echo_linear(c, mask=None, allow=False):
    """The same three gradients from one forward flight and two echo flights."""
    s = system(c, mask)
    qT, vT, piT = echo.flight(c["q0"], c["v0"], torch.zeros(c["q0"].shape[0], dtype=F64), s)
    dq0, dv0, dU = echo.echo_gradient(qT, vT, piT, c["A"], c["C"], s, allow_non_hamiltonian=allow)
    return dq0, dv0, dU.sum()


def reversal_error(q0, v0, s):
    """Fly forward, flip the momenta, fly forward again: distance from (q0, -v0, pi = 0)."""
    qT, vT, piT = echo.flight(q0, v0, torch.zeros(q0.shape[0], dtype=F64), s)
    q1, v1, pi1 = echo.flight(qT, -vT, -piT, s)
    moved = (qT - q0).abs().max().item()
    return (q1 - q0).abs().max().item(), (v1 + v0).abs().max().item(), pi1.abs().max().item(), moved


def moons_model(moons_per_class=1, seed=1):
    model = NewtonianComputer(side=10, n_probes=4, readout="moons", interacting=True,
                              moons_per_class=moons_per_class, seed=seed).double()
    model.log_mass.requires_grad_(False)
    return model


def sparse_images(n=4, side=10, seed=2):
    g = torch.Generator().manual_seed(seed)
    light = torch.rand(n, side, side, generator=g, dtype=F64)
    return light * (torch.rand(n, side, side, generator=g, dtype=F64) > 0.5)


def test_source_field_matches_gravity_module():
    c = nbody_case()
    msrc = c["upsilon"] * c["light"]
    a, V = echo.source_field(c["q0"], c["m"], c["src"], msrc, c["eps"])
    torch.testing.assert_close(a, gr.cross_accel(c["q0"], c["src"], msrc, 1.0, c["eps"]), rtol=1e-13, atol=0)
    torch.testing.assert_close(V, gr.cross_potential(c["q0"], c["m"], c["src"], msrc, 1.0, c["eps"]),
                               rtol=1e-13, atol=0)


def test_echo_matches_autograd_nbody_with_sources():
    c = nbody_case()
    ref = autograd_linear(c)
    # the flight is far from free motion (where dL/dq0 would be A), so the test is not trivial
    assert rel_err(ref[0], c["A"]) > 1.0
    for name, e, a in zip(["q0", "v0", "upsilon"], echo_linear(c), ref):
        assert rel_err(e, a) < GRAD_RTOL, (name, rel_err(e, a))


@pytest.mark.parametrize("moons_per_class", [1, 2])
def test_echo_matches_autograd_moons_classifier(moons_per_class):
    model = moons_model(moons_per_class)
    img, labels = sparse_images(), torch.tensor([3, 0, 7, 9])
    loss_e, logits_e, grads = echo.newtonian_echo(model, img, labels)
    trainable = [(n, p) for n, p in model.named_parameters() if p.requires_grad]
    logits = model(img)                                    # gravity.leapfrog inside the model
    loss = F.cross_entropy(logits, labels)
    ref = dict(zip([n for n, _ in trainable], torch.autograd.grad(loss, [p for _, p in trainable])))
    assert set(grads) == set(ref) == {"q0", "v0", "log_upsilon", "log_kappa"}
    torch.testing.assert_close(logits_e, logits.detach(), rtol=1e-12, atol=1e-12)
    torch.testing.assert_close(loss_e, loss.detach(), rtol=1e-12, atol=0)
    for name in ref:
        assert rel_err(grads[name], ref[name]) < GRAD_RTOL, (name, rel_err(grads[name], ref[name]))


def test_unperturbed_echo_returns_to_reversed_initial_state():
    model = moons_model()
    img = sparse_images()
    B = img.shape[0]
    s = echo.newtonian_system(model, img)
    q0, v0 = model.q0.detach().expand(B, -1, -1), model.v0.detach().expand(B, -1, -1)
    err_q, err_v, err_pi, moved = reversal_error(q0, v0, s)
    assert moved > 1.0, moved                              # the bodies did go somewhere
    assert err_q < REVERSAL_ATOL and err_v < REVERSAL_ATOL and err_pi < REVERSAL_ATOL, (err_q, err_v, err_pi)


@pytest.mark.parametrize("causal", [False, True])
def test_echo_needs_symmetric_interactions(causal):
    """A causal mask (body i feels only bodies j < i) keeps the leapfrog reversible but makes
    it non-symplectic: the echo then returns to the start and still misses the gradient."""
    c = nbody_case()
    mask = gr.pair_mask(c["m"].shape[0], causal=causal, dtype=F64)
    err_q, err_v, err_pi, _ = reversal_error(c["q0"], c["v0"], system(c, mask))
    assert err_q < REVERSAL_ATOL and err_v < REVERSAL_ATOL and err_pi < REVERSAL_ATOL, (err_q, err_v, err_pi)
    if causal:
        with pytest.raises(ValueError, match="non-symmetric"):
            echo_linear(c, mask)
    errs = [rel_err(e, a) for e, a in zip(echo_linear(c, mask, allow=causal), autograd_linear(c, mask))]
    if causal:
        assert min(errs) > MISMATCH_MIN, errs
    else:
        assert max(errs) < GRAD_RTOL, errs


def test_newtonian_echo_refuses_trainable_masses():
    model = NewtonianComputer(side=10, n_probes=2, readout="moons", interacting=True).double()
    with pytest.raises(ValueError, match="fixed masses"):
        echo.newtonian_echo(model, sparse_images(n=2), torch.tensor([0, 1]))
