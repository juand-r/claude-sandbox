"""orrery.machines: each machine is one flight plus an observation, and the echo trains it."""
import pytest
import torch
import torch.nn.functional as F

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
