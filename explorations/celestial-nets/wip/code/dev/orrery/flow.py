"""Sampling from a flow-matching model (rectified flow) with classifier-free guidance.

Shared by the training script, the evaluation script and the export for the web page, so
every generator is sampled by the same code.
"""
import torch


def velocity(model, x, t, y):
    """Flow velocity. Models with predicts_x1 return the clean-image estimate x1_hat, and
    v = (x1_hat - x_t) / (1 - t); during sampling t <= 1 - 1/steps, so 1 - t > 0."""
    out = model(x, t, y)
    if getattr(model, "predicts_x1", False):
        return (out - x) / (1 - t)[:, None, None, None]
    return out


@torch.no_grad()
def sample(model, y, steps, cfg, null_class=10, seed=0):
    """Euler integration of the learned flow with classifier-free guidance."""
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(len(y), 1, 28, 28, generator=g)
    null = torch.full_like(y, null_class)
    for k in range(steps):
        t = torch.full((len(y),), k / steps)
        vel = lambda labels: velocity(model, x, t, labels)
        vc = vel(y)
        if cfg == 1.0:
            v = vc
        else:
            vu = vel(null)
            v = vu + cfg * (vc - vu)
        x = x + v / steps
    return x.clamp(-1, 1)
