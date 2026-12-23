"""orrery.machines: each machine is one flight plus an observation, and the echo trains it."""
import math

import pytest
import torch
import torch.nn.functional as F

from orrery import flight
from orrery import gravity as gr
from orrery.machines import DigitPainter, DigitReader, TextWriter


@pytest.fixture(autouse=True)
def double_precision():
    """float64 throughout, restored afterwards (other test files change the global default)."""
    before = torch.get_default_dtype()
    torch.set_default_dtype(torch.float64)
    yield
    torch.set_default_dtype(before)


def reader_case():
    g = torch.Generator().manual_seed(0)
    img = torch.rand(4, 10, 10, generator=g) * (torch.rand(4, 10, 10, generator=g) > 0.5)
    y = torch.tensor([3, 1, 4, 1])
    machine = DigitReader(side=10, moons=3, n_steps=12).double()
    return machine, lambda: F.cross_entropy(machine(img), y)


def painter_case():
    machine = DigitPainter(side=12, n_classes=3, stars=20, heavy=3, n_steps=12, digit_half_width=4.0).double()
    y = torch.tensor([0, 2, 1])
    xi = machine.draw_noise(3, torch.Generator().manual_seed(1))
    target = 2 * torch.rand(3, 1, 12, 12, generator=torch.Generator().manual_seed(2)) - 1
    return machine, lambda: F.mse_loss(machine(y, xi), target)


def writer_case():
    machine = TextWriter(vocab=5, window=4, K=2, hidden=3, moons=2).double()
    idx = torch.tensor([[0, 1, 2, 3], [4, 4, 1, 0], [2, 3, 3, 1]])
    y = torch.tensor([4, 0, 2])
    return machine, lambda: F.cross_entropy(machine(idx), y)


@pytest.mark.parametrize("case", [reader_case, painter_case, writer_case])
def test_echo_trains_every_parameter_like_backpropagation(case):
    machine, loss_fn = case()
    grads = {}
    for how in ("autograd", "echo"):
        machine.grad = how
        machine.zero_grad()
        loss_fn().backward()
        grads[how] = {n: p.grad.clone() for n, p in machine.named_parameters()}
    for name, a in grads["autograd"].items():
        assert a.norm() > 0, f"{name} gets no gradient"
        assert (a - grads["echo"][name]).norm() < 1e-6 * a.norm(), name


def test_reader_scores_are_centre_of_mass_heights():
    machine, _ = reader_case()
    img = torch.rand(2, 10, 10)
    q, _ = gr.leapfrog(machine.q0.expand(2, -1, -1), machine.v0.expand(2, -1, -1),
                       lambda x: gr.cross_accel(x, machine.sites, img.flatten(1) * machine.log_upsilon.exp(),
                                                1.0, machine.eps), machine.dt, machine.n_steps)
    by_hand = torch.stack([q[:, 3 * c:3 * c + 3, 2].mean(1) for c in range(10)], 1)
    assert torch.allclose(machine(img), by_hand, atol=1e-10)


def test_writer_is_a_closed_system():
    """No external field and only mutual pulls: total momentum is conserved."""
    machine, _ = writer_case()
    q0, v0, m = machine.launch(torch.tensor([[0, 1, 2, 3]]))
    _, v = machine.final_state(torch.tensor([[0, 1, 2, 3]]))
    assert torch.allclose((m[..., None] * v0).sum(1), (m[..., None] * v).sum(1), atol=1e-12)


def test_writer_depends_on_every_character_and_its_place():
    machine, _ = writer_case()
    base = machine(torch.tensor([[0, 1, 2, 3]]))
    for changed in ([4, 1, 2, 3], [0, 4, 2, 3], [0, 1, 4, 3], [0, 1, 2, 4], [1, 0, 2, 3]):
        assert (machine(torch.tensor([changed])) - base).abs().max() > 1e-6


def test_without_a_flight_the_machines_ignore_their_input():
    reader, _ = reader_case()
    a, b = torch.rand(2, 1, 10, 10)
    assert torch.equal(reader(a, n_steps=0), reader(b, n_steps=0))
    writer, _ = writer_case()
    assert torch.allclose(writer(torch.tensor([[0, 1, 2, 3]]), n_steps=0),
                          writer(torch.tensor([[3, 3, 0, 1]]), n_steps=0), atol=1e-12)
    painter, _ = painter_case()
    y = torch.zeros(2, dtype=torch.long)
    img = painter(y, painter.draw_noise(2), n_steps=0)
    assert torch.equal(img[0], img[1])


def test_gumbel_heights_sample_from_the_softmax():
    machine, _ = writer_case()
    prompt = torch.tensor([[0, 1, 2, 3]])
    p = torch.softmax(machine(prompt)[0], -1)
    g = torch.Generator().manual_seed(0)
    n = 4000
    draws = torch.cat([machine.generate(prompt, 1, pad=0, generator=g)[0, -1:] for _ in range(n)])
    freq = torch.bincount(draws, minlength=5) / n
    assert ((freq - p).abs() < 4 * (p * (1 - p) / n).sqrt() + 1e-3).all()


def test_writer_moons_attract_each_other(monkeypatch):
    """Every body of the writer attracts every other, moons included. After one leapfrog step a
    body's position depends on another's launch only through their direct pull (a pull passed on
    by a third body takes two steps), so moving one moon must move another moon."""
    machine, _ = writer_case()
    idx = torch.tensor([[0, 1, 2, 3]])
    q0, v0, m = machine.launch(idx)
    moved = q0.clone()
    moved[0, machine.first_moon] += torch.tensor([0.3, -0.2, 0.1])
    other = machine.first_moon + 1
    base, _ = machine.final_state(idx, n_steps=1)
    monkeypatch.setattr(machine, "launch", lambda idx: (moved, v0, m))
    after, _ = machine.final_state(idx, n_steps=1)
    assert (after[0, other] - base[0, other]).abs().max() > 1e-6
    # control: if the moons were light bodies (not pulling on each other), nothing would change
    light = [machine.fly(q, v0, m, n_massive=machine.first_moon, n_steps=1)[0] for q in (q0, moved)]
    assert torch.equal(light[0][0, other], light[1][0, other])


@pytest.mark.parametrize("own_shapes, tables", [(0, [0, 0, 0, 0]), (2, [0, 1, 2, 2]), (4, [0, 1, 2, 3])])
def test_writer_own_shapes_give_the_newest_slots_their_own_tables(own_shapes, tables):
    """Slots below own_shapes (slot 0 = newest character) use their own table of constellations;
    the other slots share the last table."""
    machine = TextWriter(vocab=5, window=4, K=2, hidden=3, moons=2, own_shapes=own_shapes).double()
    assert len(machine.Q) == max(tables) + 1
    with torch.no_grad():                      # make the tables different from each other
        for k in range(len(machine.Q)):
            machine.Q[k] += 100.0 * k
            machine.V[k] += float(k)
            machine.log_M[k] += math.log(k + 1.0)
    idx = torch.tensor([[0, 1, 2, 3], [4, 4, 1, 0]])          # oldest character first
    q, v, m = machine.launch(idx)
    for slot, k in enumerate(tables):
        bodies, c = slice(slot * machine.K, (slot + 1) * machine.K), idx.flip(1)[:, slot]
        assert torch.equal(q[:, bodies], machine.Q[k, c] + machine.P[slot]), slot
        assert torch.equal(v[:, bodies], machine.V[k, c] + machine.U[slot]), slot
        assert torch.equal(m[:, bodies], machine.log_M[k, c].exp()), slot


def test_writer_answers_survive_a_four_times_finer_step():
    """A fresh full-size writer at dt = 0.125, the step it is trained with, gives the same top
    character at dt / 4 for every one of 64 random windows (seeds 0-4, fixes_work/checks/t5_c.py).
    (At its default dt = 0.25 only 3% to 70% do: that step is too coarse.)"""
    machine = TextWriter(vocab=65, dt=0.125, grad="echo")      # forward flights on the C simulator
    idx = torch.randint(65, (64, machine.window), generator=torch.Generator().manual_seed(0))
    with torch.no_grad():
        coarse = machine(idx).argmax(-1)
        fine = machine(idx, n_steps=4 * machine.n_steps, dt=machine.dt / 4).argmax(-1)
    assert (coarse == fine).float().mean() >= 0.95


def test_painter_launch_distribution_reproduces_the_examples():
    """After set_launch_distribution, draw_launch draws from the class means and covariances of
    the examples: checked to 5 standard errors of the mean and of every covariance entry."""
    machine, _ = painter_case()
    d, n_classes, n = math.prod(machine.noise_shape), len(machine.Q), 20000
    g = torch.Generator().manual_seed(3)
    y = torch.arange(n_classes).repeat_interleave(300)
    mean, mix = torch.randn(n_classes, d, generator=g), torch.randn(n_classes, d, d, generator=g) / math.sqrt(d)
    xi = (mean[y] + (mix[y] @ torch.randn(len(y), d, 1, generator=g)).squeeze(-1)).view(-1, *machine.noise_shape)
    machine.set_launch_distribution(y, xi)
    draws = machine.draw_launch(torch.arange(n_classes).repeat_interleave(n), torch.Generator().manual_seed(4))
    for c in range(n_classes):
        x, z = xi[y == c].flatten(1), draws[c * n:(c + 1) * n].flatten(1)
        S = torch.cov(x.T)
        assert ((z.mean(0) - x.mean(0)).abs() < 5 * (S.diagonal() / n).sqrt()).all(), c
        standard_error = ((S.diagonal()[:, None] * S.diagonal()[None] + S ** 2) / n).sqrt()
        assert ((torch.cov(z.T) - S).abs() < 5 * standard_error).all(), c


def test_double_precision_painter_draws_double_precision_launches():
    torch.set_default_dtype(torch.float32)     # as in training: noise is drawn in float32 (the fixture restores)
    machine = DigitPainter(side=12, n_classes=3, stars=20, heavy=3, n_steps=12, digit_half_width=4.0).double()
    y = torch.tensor([0, 2, 1])
    xi = machine.draw_launch(y, torch.Generator().manual_seed(0))
    img = machine(y, xi)
    assert xi.dtype == img.dtype == torch.float64 and torch.isfinite(img).all()


def test_reader_refuses_negative_pixels():
    machine, _ = reader_case()
    img = torch.rand(2, 10, 10)
    img[1, 3, 4] = -0.1
    with pytest.raises(ValueError, match="pixels must be >= 0"):
        machine(img)


def test_with_a_zero_time_step_nothing_moves():
    """dt = 0 with the usual number of steps: every body stays at its launch, so the answers do
    not depend on the input."""
    reader, _ = reader_case()
    a, b = torch.rand(2, 1, 10, 10)
    q, v = reader.final_state(a, dt=0.0)
    assert torch.equal(q[0], reader.q0) and torch.equal(v[0], reader.v0)
    assert torch.equal(reader(a, dt=0.0), reader(b, dt=0.0))
    writer, _ = writer_case()
    assert torch.equal(writer(torch.tensor([[0, 1, 2, 3]]), dt=0.0), writer(torch.tensor([[3, 3, 0, 1]]), dt=0.0))
    painter, _ = painter_case()
    y = torch.zeros(2, dtype=torch.long)
    img = painter(y, painter.draw_noise(2), dt=0.0)
    assert torch.equal(img[0], img[1])


def test_machine_engine_chooses_the_simulator(monkeypatch):
    """machine.engine = "torch" flies the echo on the PyTorch reference, never on nbody.c."""
    machine, loss_fn = writer_case()
    machine.grad, machine.engine = "echo", "torch"

    def refuse(*args, **kwargs):
        raise AssertionError("the C simulator was used")
    monkeypatch.setattr(flight.nbody, "fly", refuse)
    loss_fn().backward()
    assert all(p.grad is not None for p in machine.parameters())
