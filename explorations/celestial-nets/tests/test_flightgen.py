"""Single-flight generator (orrery/flight_gen.py), its training script
(experiments/train_flightgen.py) and the shared photograph (orrery/newtonian_flow.py)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

from orrery import gravity as gr
from orrery.flight_gen import FlightGenerator, photograph_separable
from orrery.newtonian_flow import NewtonianFlow, photograph

EXPERIMENTS = Path(__file__).resolve().parent.parent / "experiments"
F64 = torch.float64
N_STARS, N_BODIES = 16, 3

# NewtonianFlow outputs recorded with the code before the photograph refactor (git commit
# 0429fd6), for the network and inputs of perturbed_flow_and_inputs(), float64, 1 thread.
GOLD_INK = 108.25465664764732          # sum of (out + 1)
GOLD_WEIGHTED = 53.06037154526732      # sum of (out + 1) * k / n over the flattened outputs
GOLD_MAX, GOLD_ARGMAX = 1.2044327243056416, 292
GOLD_REL_TOL = 1e-10                   # room for BLAS/thread differences; a real change is >> this


@pytest.fixture(autouse=True)
def float32_default():
    """tests/test_physics.py makes float64 the global default dtype when pytest imports it.
    These tests build models as the training scripts do, under the float32 default (the
    golden numbers depend on it: torch.rand draws different numbers in float64)."""
    previous = torch.get_default_dtype()
    torch.set_default_dtype(torch.float32)
    yield
    torch.set_default_dtype(previous)


def small_model(n_steps=30, perturb_classes=True, seed=0):
    """A small float64 generator. With perturb_classes, every class gets its own launch state
    (at initialisation all classes are identical, which would hide label mix-ups)."""
    model = FlightGenerator(n_stars=N_STARS, n_bodies=N_BODIES, n_steps=n_steps, seed=seed).double()
    if perturb_classes:
        g = torch.Generator().manual_seed(seed + 1)
        with torch.no_grad():
            for p in (model.Q, model.A):
                p.add_(torch.randn(p.shape, generator=g, dtype=F64))
            for p in (model.V, model.W):
                p.add_(0.1 * torch.randn(p.shape, generator=g, dtype=F64))
    return model


def test_shapes_range_and_seeded_sampling():
    model = small_model()
    y = torch.tensor([0, 3, 9, 3, 5])
    xi = model.draw_noise(len(y))
    assert xi.shape == (5, 2, N_BODIES, 3) and xi.dtype == F64
    q, v = model.flight(y, xi)
    assert q.shape == v.shape == (5, N_STARS + N_BODIES, 3)
    img = model(y, xi)
    assert img.shape == (5, 1, 28, 28) and img.min() >= -1 and img.max() <= 1
    # sample(y, seed) is one flight per label with noise from a generator seeded with seed
    expected = model(y, model.draw_noise(len(y), torch.Generator().manual_seed(7)))
    assert torch.equal(model.sample(y, seed=7), expected)
    assert not torch.equal(model.sample(y, seed=8), expected)


def test_flight_is_heavy_bodies_plus_massless_stars():
    """Independent formulation: one pair_accel over all N_s + K bodies, with zero mass for the
    stars, must give the same flight (stars feel only the bodies; bodies feel each other)."""
    model = small_model()
    y = torch.tensor([2, 7])
    xi = model.draw_noise(2)
    q0, v0 = model.launch(y, xi)
    m_all = torch.cat([torch.zeros(N_STARS, dtype=F64), model.masses()])
    accel = lambda q: gr.pair_accel(q, m_all, 1.0, model.eps)
    q_ref, v_ref = gr.leapfrog(q0, v0, accel, model.dt, model.n_steps)
    q, v = model.flight(y, xi)
    torch.testing.assert_close(q, q_ref, rtol=0, atol=1e-10)
    torch.testing.assert_close(v, v_ref, rtol=0, atol=1e-10)
    # and the flight goes somewhere: stars move by more than a tenth of a pixel on average
    assert (q[:, :N_STARS] - q0[:, :N_STARS]).norm(dim=-1).mean() > 0.1


def test_zero_noise_scales_make_samples_of_a_class_identical():
    model = small_model()
    with torch.no_grad():
        model.log_sigma_q.fill_(-float("inf"))      # exp(-inf) = 0: the noise has no effect
        model.log_sigma_v.fill_(-float("inf"))
    y = torch.tensor([2, 2, 2, 7, 7])
    img = model(y, model.draw_noise(len(y)))
    for i in (1, 2):
        torch.testing.assert_close(img[i], img[0], rtol=0, atol=1e-12)
    torch.testing.assert_close(img[4], img[3], rtol=0, atol=1e-12)
    assert (img[3] - img[0]).abs().max() > 0.1      # different classes still differ


def test_samples_depend_on_noise_only_when_there_is_a_flight():
    flying, still = small_model(n_steps=30), small_model(n_steps=0)
    y = torch.tensor([4, 4, 4])
    xi = flying.draw_noise(len(y))
    img = flying(y, xi)
    assert (img[1] - img[0]).abs().max() > 0.05 and (img[2] - img[0]).abs().max() > 0.05
    img0 = still(y, xi)
    assert torch.equal(img0[1], img0[0]) and torch.equal(img0[2], img0[0])
    # without a flight the photograph is of the class's launch positions
    torch.testing.assert_close(img0[:1], still.photograph(still.Q[4][None]), rtol=0, atol=0)


def test_gradients_reach_every_trainable_parameter():
    model = small_model(n_steps=5)
    y = torch.tensor([1, 6, 6])
    target = torch.rand(3, 1, 28, 28, dtype=F64) * 2 - 1
    ((model(y, model.draw_noise(len(y))) - target) ** 2).mean().backward()
    for name, p in model.named_parameters():
        assert p.grad is not None and p.grad.abs().sum() > 0, name
    # class-specific launch states: only the classes in the batch receive gradient
    absent = [c for c in range(10) if c not in (1, 6)]
    for name in ("Q", "V", "A", "W"):
        g = getattr(model, name).grad
        assert g[absent].abs().max() == 0 and g[1].abs().sum() > 0 and g[6].abs().sum() > 0, name


def perturbed_flow_and_inputs():
    """The NewtonianFlow and inputs the golden numbers were recorded with."""
    net = NewtonianFlow(n_probes=8, n_steps=5, readout="stars", seed=0).double()
    g = torch.Generator().manual_seed(1)
    with torch.no_grad():
        for p in net.parameters():
            p.add_(0.1 * torch.randn(p.shape, generator=g, dtype=F64))
    x = torch.randn(4, 1, 28, 28, generator=g, dtype=F64)
    t = torch.rand(4, generator=g, dtype=F64)
    y = torch.tensor([0, 3, 10, 3])
    return net, x, t, y


def photograph_before_refactor(net, q):
    """NewtonianFlow.photograph as it was at commit 0429fd6 (verbatim, self -> net)."""
    d2 = gr.sqdist(net.sites[None, :, :2], q[..., :2])                  # (B, P, H)
    s2, sz2 = (2 * net.log_s).exp(), (2 * net.log_sz).exp()
    light = (-d2 / (2 * s2)).exp() * (-(q[..., 2] ** 2) / (2 * sz2)).exp()[:, None, :]
    ink = 1 - (-net.log_b.exp() * light.sum(-1)).exp()
    return (2 * ink - 1).view(-1, 1, net.side, net.side)


def test_photograph_refactor_leaves_newtonian_flow_unchanged():
    # (1) the full forward pass reproduces the numbers recorded before the refactor
    net, x, t, y = perturbed_flow_and_inputs()
    with torch.no_grad():
        out = net(x, t, y)
    ink = (out + 1).flatten()
    weights = torch.arange(ink.numel(), dtype=F64) / ink.numel()
    assert ink.sum().item() == pytest.approx(GOLD_INK, rel=GOLD_REL_TOL)
    assert (ink * weights).sum().item() == pytest.approx(GOLD_WEIGHTED, rel=GOLD_REL_TOL)
    assert ink.max().item() == pytest.approx(GOLD_MAX, rel=GOLD_REL_TOL) and int(ink.argmax()) == GOLD_ARGMAX
    # (2) bit-identical to the replaced code on other star fields, in float64 and float32
    for dtype in (torch.float64, torch.float32):
        net = perturbed_flow_and_inputs()[0].to(dtype)
        q = 6 * torch.randn(3, 8, 3, generator=torch.Generator().manual_seed(2), dtype=dtype)
        with torch.no_grad():
            assert torch.equal(net.photograph(q), photograph_before_refactor(net, q)), dtype


def test_separable_photograph_matches_photograph():
    model = small_model()
    side = model.side
    # the separable form assumes the pixel centres are all (column x, row y) pairs, row-major
    xs, ys = model.sites[:side, 0], model.sites[::side, 1]
    grid = torch.stack([xs.repeat(side), ys.repeat_interleave(side)], -1)
    assert torch.equal(model.sites[:, :2], grid) and (model.sites[:, 2] == 0).all()
    g = torch.Generator().manual_seed(3)
    q = 8 * torch.randn(5, 40, 3, generator=g, dtype=F64)      # includes stars off the image
    cam = [torch.tensor(v, dtype=F64) for v in (0.4, -0.2, 0.5)]
    torch.testing.assert_close(photograph_separable(q, model.sites, side, *cam),
                               photograph(q, model.sites, side, *cam), rtol=0, atol=1e-12)
    y, xi = torch.tensor([0, 5, 5]), model.draw_noise(3)
    torch.testing.assert_close(model.forward_fast(y, xi), model(y, xi), rtol=0, atol=1e-12)


def test_imle_selection_picks_the_nearest_candidate():
    """Each target image is exactly one of its own candidates; the selection must return that
    candidate's noise (catches mix-ups between images, labels and candidate rows)."""
    sys.path.insert(0, str(EXPERIMENTS))
    from train_flightgen import nearest_noise
    model = small_model()
    B, m = 4, 5
    y = torch.tensor([3, 1, 3, 8])
    pool = model.draw_noise(B * m).view(B, m, *model.noise_shape)
    planted = torch.tensor([2, 0, 4, 1])
    rows = torch.arange(B)
    with torch.no_grad():
        x = model(y, pool[rows, planted])
    xi, d_best, d_mean = nearest_noise(model, x, y, pool)
    assert torch.equal(xi, pool[rows, planted])
    assert d_best.max() < 1e-10 and d_mean.min() > 1e-2


@pytest.mark.parametrize("sim_steps", [3, 0])
def test_training_resumes_exactly(tmp_path, monkeypatch, sim_steps):
    """A run interrupted after its step-2 checkpoint and restarted ends with the same weights as
    an uninterrupted run (RNG, optimizer and schedule restored). Also runs the --sim_steps 0
    control end to end. Tiny settings; writes only under tmp_path."""
    sys.path.insert(0, str(EXPERIMENTS))
    import train_flightgen
    monkeypatch.setattr(train_flightgen, "RESULTS", tmp_path)
    argv = ["--name", "run", "--steps", "3", "--ckpt_every", "2", "--batch", "4", "--m", "3",
            "--stars", "8", "--bodies", "2", "--sim_steps", str(sim_steps), "--n_val", "6",
            "--val_every", "2", "--log_every", "1", "--n_eval", "20", "--warmup", "2"]
    train_flightgen.main(argv)                       # uninterrupted; ckpt.pt holds step 2
    run = tmp_path / "run"
    first = torch.load(run / "model.pt")
    first_log = (run / "log.jsonl").read_text()
    train_flightgen.main(argv)                       # resumes from step 2 and redoes step 3
    second = torch.load(run / "model.pt")
    assert first.keys() == second.keys()
    for k in first:
        assert torch.equal(first[k], second[k]), k
    final = json.loads((run / "final.json").read_text())
    assert final["sim_steps"] == sim_steps and 0 <= final["cond_class_acc"] <= 1
    grid = torch.from_numpy(np.load(run / "samples_grid.npy"))
    assert grid.shape == (100, 1, 28, 28)
    # the resumed log has the same records for steps 1-3 (times aside)
    strip = lambda text: [{k: v for k, v in json.loads(l).items() if "time" not in k}
                          for l in text.splitlines()]
    assert strip(first_log) == strip((run / "log.jsonl").read_text())
    if sim_steps == 0:      # no flight: every sample of a class is the same image
        for c in range(10):
            assert torch.equal(grid[c], grid[c + 10])
