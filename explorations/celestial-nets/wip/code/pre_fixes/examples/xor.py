"""The smallest complete example: one moon computes XOR, and learns it by flying backwards.

Two stars are pinned at x = -1 and x = +1. Input bit k switches star k on (mass = Upsilon) or
off (no mass). One moon flies past them for a fixed time, always launched the same way. The
answer is read off its final height: above the plane z = 0 means 1, below means 0. XOR needs
a nonlinear response: each star alone must lift the moon, both together must not.

Trained numbers: the moon's launch position and velocity, Upsilon, and the unit kappa in
which the height is measured for the loss. Every gradient of the flight comes from the echo:
two more flights from the time-reversed final state (orrery/flight.py).

  python examples/xor.py            # a few seconds on one core
"""
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from orrery.flight import fly

STARS = torch.tensor([[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
BITS = torch.tensor([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]])
XOR = torch.tensor([0.0, 1.0, 1.0, 0.0])
EPS, DT, N_STEPS = 0.3, 0.05, 80               # softening, time step, steps per flight
STEPS, LEARNING_RATE = 600, 0.03


def heights(launch_q, launch_v, log_upsilon):
    """Final height of the moon for each of the four inputs, in one batch of four flights."""
    n = len(BITS)
    q, _ = fly(launch_q.expand(n, 1, 3), launch_v.expand(n, 1, 3), torch.ones(1),      # the moon
               STARS, BITS * log_upsilon.exp(),                                        # the input
               eps=EPS, dt=DT, n_steps=N_STEPS, n_massive=0, grad="echo")
    return q[:, 0, 2]                                                                  # the answer


def train(seed):
    g = torch.Generator().manual_seed(seed)
    launch_q = torch.randn(1, 3, generator=g).requires_grad_()
    launch_v = (0.3 * torch.randn(1, 3, generator=g)).requires_grad_()
    log_upsilon = torch.zeros(()).requires_grad_()
    log_kappa = torch.zeros(()).requires_grad_()
    opt = torch.optim.Adam([launch_q, launch_v, log_upsilon, log_kappa], lr=LEARNING_RATE)
    for _ in range(STEPS):
        z = heights(launch_q, launch_v, log_upsilon)
        loss = F.binary_cross_entropy_with_logits(log_kappa.exp() * z, XOR)
        opt.zero_grad()
        loss.backward()
        opt.step()
    z = heights(launch_q, launch_v, log_upsilon).detach()
    return loss.item(), z, (launch_q, launch_v, log_upsilon.exp(), log_kappa.exp())


if __name__ == "__main__":
    solved = 0
    for seed in range(10):
        loss, z, _ = train(seed)
        right = ((z > 0) == (XOR > 0.5)).all().item()
        solved += right
        print(f"launch {seed}: heights for 00, 01, 10, 11 = " + ", ".join(f"{h:+.2f}" for h in z.tolist())
              + f"   loss {loss:.4f}   {'XOR' if right else 'not solved'}")
    print(f"{solved} of 10 random launches learned XOR")
