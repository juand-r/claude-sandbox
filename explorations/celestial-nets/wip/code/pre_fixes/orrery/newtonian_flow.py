"""Level 0 image generator: the denoiser of a flow-matching model is a Newtonian N-body system.

Rectified flow moves noise x0 to an image x1 along x_t = (1 - t) x0 + t x1. Its velocity can
be written with an estimate of the clean image, v = (x1_hat - x_t) / (1 - t) (no parameters
in this formula). Here x1_hat is computed by gravity:

  * The noisy image x_t is a fixed mass distribution on the z = 0 plane: pixel p has mass
    Upsilon(t) * softplus(beta * x_t[p]) (mass must be non-negative; softplus is the only
    non-physical step, an input encoding like "brightness").
  * H test particles ("stars") are launched from positions and velocities that depend on
    the class y (10 classes and one "unconditional" class) and slide linearly with t:
        q0 = Q[y] + t R[y],   v0 = V[y] + t S[y].
  * They move in the image's softened gravity for n_steps leapfrog steps.
  * Read-out, two options:
      "stars":  fully physical. x1_hat is a photograph of the final star field: each star
                is a Gaussian spot at its (x, y) position, dimmed by its distance from the
                plane (depth of field), and the exposure saturates:
                    ink = 1 - exp(-sum_h b exp(-|p - q_h,xy|^2 / 2 s^2) exp(-q_h,z^2 / 2 s_z^2))
                    x1_hat = 2 ink - 1        (images live in [-1, 1])
                Trainable: b, s, s_z (3 numbers).
      "linear": a linear map of the final positions and velocities (6H numbers) to the
                784 pixels, like the classifier's read-out.
      "field":  control without motion: linear map of the accelerations at the launch
                positions (linear in the masses).
"""
import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from . import gravity as gr
from .newtonian import pixel_sites


def photograph(q, sites, side, log_b, log_s, log_sz):
    """Photograph of a star field: star positions q (B, H, 3) -> image (B, 1, side, side) in [-1, 1].

    Each star is a Gaussian spot of width s at its (x, y) position, dimmed by its distance from
    the focal plane z = 0 (depth of field s_z), and the exposure saturates:
        ink = 1 - exp(-sum_h b exp(-|p - q_h,xy|^2 / 2 s^2) exp(-q_h,z^2 / 2 s_z^2)),  image = 2 ink - 1.
    sites: (side * side, 3) pixel centres (pixel_sites). log_b, log_s, log_sz: 0-dim tensors, the
    logs of b, s and s_z. Shared by NewtonianFlow and orrery/flight_gen.py.
    """
    d2 = gr.sqdist(sites[None, :, :2], q[..., :2])                       # (B, P, H)
    s2, sz2 = (2 * log_s).exp(), (2 * log_sz).exp()
    light = (-d2 / (2 * s2)).exp() * (-(q[..., 2] ** 2) / (2 * sz2)).exp()[:, None, :]
    ink = 1 - (-log_b.exp() * light.sum(-1)).exp()
    return (2 * ink - 1).view(-1, 1, side, side)


class NewtonianFlow(nn.Module):
    predicts_x1 = True      # forward returns the clean-image estimate, not the velocity

    def __init__(self, side=28, n_probes=64, n_steps=30, dt=0.1, eps=1.0, n_classes=10,
                 readout="stars", init_height=3.0, init_speed=0.1, upsilon=0.5, beta=2.0, seed=0):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        self.side, self.H, self.n_steps, self.dt, self.eps = side, n_probes, n_steps, dt, eps
        self.readout_kind, self.beta = readout, beta
        self.register_buffer("sites", pixel_sites(side))
        self.log_upsilon = nn.Parameter(torch.tensor([math.log(upsilon), 0.0]))   # a + b t
        C, H = n_classes + 1, n_probes
        half = side / 2
        q0 = torch.empty(H, 3)
        q0[:, :2] = (torch.rand(H, 2, generator=g) * 2 - 1) * half
        q0[:, 2] = (torch.rand(H, generator=g) * 2 - 1) * init_height
        v0 = init_speed * torch.randn(H, 3, generator=g)
        # every class starts from the same launch configuration; training separates them
        self.Q = nn.Parameter(q0.expand(C, -1, -1).clone())
        self.R = nn.Parameter(torch.zeros(C, H, 3))
        self.V = nn.Parameter(v0.expand(C, -1, -1).clone())
        self.Sv = nn.Parameter(torch.zeros(C, H, 3))
        if readout == "stars":
            self.log_b = nn.Parameter(torch.tensor(0.0))
            self.log_s = nn.Parameter(torch.tensor(0.0))      # spot size 1 pixel
            self.log_sz = nn.Parameter(torch.tensor(0.0))     # depth of field 1 unit
        elif readout == "linear":
            self.readout = nn.Linear(6 * H, side * side)
            nn.init.zeros_(self.readout.weight)
            nn.init.constant_(self.readout.bias, -1.0)
        elif readout == "field":
            self.readout = nn.Linear(3 * H, side * side)
            nn.init.zeros_(self.readout.weight)
            nn.init.constant_(self.readout.bias, -1.0)
        else:
            raise ValueError(readout)

    def masses(self, x, t):
        a, b = self.log_upsilon
        return F.softplus(self.beta * x.flatten(1)) * (a + b * t).exp()[:, None]

    def launch(self, t, y):
        tt = t[:, None, None]
        return self.Q[y] + tt * self.R[y], self.V[y] + tt * self.Sv[y]

    def simulate(self, x, t, y, trajectory=False, n_steps=None, dt=None):
        m = self.masses(x, t)
        src = self.sites.expand(x.shape[0], -1, -1)
        q, v = self.launch(t, y)
        accel = lambda q: gr.cross_accel(q, src, m, 1.0, self.eps)
        return gr.leapfrog(q, v, accel, dt or self.dt, n_steps or self.n_steps, trajectory=trajectory)

    def photograph(self, q):
        """Image of a star field q: (B, H, 3) -> (B, 1, side, side) in [-1, 1], taken with this
        model's camera (the module-level photograph())."""
        return photograph(q, self.sites, self.side, self.log_b, self.log_s, self.log_sz)

    def forward(self, x, t, y, n_steps=None, dt=None):
        if self.readout_kind == "field":
            m = self.masses(x, t)
            q, _ = self.launch(t, y)
            a = gr.cross_accel(q, self.sites.expand(x.shape[0], -1, -1), m, 1.0, self.eps)
            return self.readout(a.flatten(1)).view(-1, 1, self.side, self.side)
        q, v = self.simulate(x, t, y, n_steps=n_steps, dt=dt)
        if self.readout_kind == "stars":
            return self.photograph(q)
        return self.readout(torch.cat([q, v], -1).flatten(1)).view(-1, 1, self.side, self.side)
