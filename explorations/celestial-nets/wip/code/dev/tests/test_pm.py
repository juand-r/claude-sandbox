"""Particle-mesh gravity: accuracy against direct summation and correct gradients."""
import torch

from orrery import gravity as gr
from orrery.pm import pm_accel


def test_pm_matches_direct_sum_on_fine_grid():
    torch.manual_seed(0)
    x = torch.randn(2, 500, 3, dtype=torch.float64) * 3.0
    m = torch.rand(2, 500, dtype=torch.float64) / 500
    ref = gr.pair_accel(x, m, eps=0.8)
    a = pm_accel(x, m, eps=0.8, n=48)
    rel = (a - ref).norm(dim=-1) / ref.norm(dim=-1)
    assert rel.median() < 0.03, rel.median()


def test_pm_gradcheck():
    torch.manual_seed(1)
    x = (torch.randn(1, 6, 3, dtype=torch.float64) * 2).requires_grad_(True)
    m = (torch.rand(1, 6, dtype=torch.float64) + 0.5).requires_grad_(True)
    box = (torch.full((3,), -8.0, dtype=torch.float64), torch.tensor(16.0, dtype=torch.float64))
    assert torch.autograd.gradcheck(lambda x, m: pm_accel(x, m, eps=1.5, n=12, box=box), (x, m), atol=1e-6)
