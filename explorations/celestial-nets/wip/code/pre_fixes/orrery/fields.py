"""Gravitational fields of fixed mass distributions, used as per-body nonlinearities.

Two kinds of source:

1. Self-gravitating isothermal sheets (Spitzer 1942). A sheet with unit normal n,
   offset b, surface density S >= 0 and scale height z0 has density
       rho(z) = (S / (2 z0)) sech^2(z / z0),   z = n.x + b,
   potential 2 pi G S z0 log cosh(z / z0), and field
       g(z) = -2 pi G S tanh(z / z0) n.
   (Integrate Poisson's equation d^2 Phi/dz^2 = 4 pi G rho once.) A collection of K
   sheets therefore exerts the force  -W^T diag(2 pi G S) tanh((W x + b) / z0):
   a one-hidden-layer tanh network with tied weights. Positive S (attraction only)
   makes the potential convex.

2. Plummer stars at learned positions: see gravity.cross_accel.
"""
import math

import torch
import torch.nn as nn
import torch.nn.functional as F


def sheet_accel(x, normals, offsets, surface_density, z0, G=1.0):
    """Acceleration from K isothermal sheets. x: (..., d); normals: (K, d) unit vectors."""
    z = x @ normals.t() + offsets                        # (..., K) signed heights
    g = -2.0 * math.pi * G * surface_density * torch.tanh(z / z0)
    return g @ normals                                    # (..., d)


def sheet_potential(x, normals, offsets, surface_density, z0, G=1.0):
    z = x @ normals.t() + offsets
    # log cosh(u) computed stably as |u| + log1p(exp(-2|u|)) - log 2
    u = (z / z0).abs()
    logcosh = u + torch.log1p(torch.exp(-2.0 * u)) - math.log(2.0)
    return (2.0 * math.pi * G * surface_density * z0 * logcosh).sum(-1)


class SheetField(nn.Module):
    """K learnable isothermal sheets in d dimensions (an attraction-only tanh 'MLP')."""

    def __init__(self, dim: int, n_sheets: int, z0: float = 1.0, init_density: float = 0.05):
        super().__init__()
        self.raw_normals = nn.Parameter(torch.randn(n_sheets, dim) / math.sqrt(dim))
        self.offsets = nn.Parameter(torch.zeros(n_sheets))
        self.log_density = nn.Parameter(torch.full((n_sheets,), math.log(init_density)))
        self.log_z0 = nn.Parameter(torch.full((n_sheets,), math.log(z0)))

    def normals(self):
        return F.normalize(self.raw_normals, dim=-1)

    def forward(self, x):
        return sheet_accel(x, self.normals(), self.offsets, self.log_density.exp(), self.log_z0.exp())
