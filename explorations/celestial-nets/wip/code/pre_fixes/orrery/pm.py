"""Particle-mesh (PM) gravity: the O(N + M log M) force method of cosmological simulations.

1. Cloud-in-cell (CIC) assignment: each particle spreads its mass over the 8 grid nodes
   around it with trilinear weights.
2. The grid of masses is convolved with the softened force kernel
       g(r) = -G r / (|r|^2 + eps^2)^(3/2)
   by FFT on a grid zero-padded to twice the size, so the convolution is not periodic
   (Hockney and Eastwood's method).
3. The force field is interpolated back to the particles with the same CIC weights.

The result approximates `gravity.cross_accel(x, x, m)` (mutual gravity, all pairs) at
scales above about two grid cells. Every step is differentiable (scatter_add, FFT, gather).
One cubic box covers the whole batch.
"""
import itertools

import torch


def _cic(x, lo, h, n):
    """Corner indices (8, B, N, 3) and trilinear weights (8, B, N) for grid coordinates."""
    u = (x - lo) / h
    i0 = u.floor().clamp(0, n - 2)
    f = u - i0
    idx, wts = [], []
    for corner in itertools.product((0, 1), repeat=3):
        c = torch.tensor(corner, dtype=x.dtype, device=x.device)
        idx.append((i0 + c).long())
        wts.append(torch.where(c.bool(), f, 1 - f).prod(-1))
    return torch.stack(idx), torch.stack(wts)


def force_kernel_fft(n, h, eps, G=1.0, dtype=torch.float32):
    """rfftn of the 3 components of g sampled on the padded (2n)^3 grid (wrapped offsets)."""
    P = 2 * n
    o = torch.arange(P, dtype=dtype)
    o = torch.where(o < n, o, o - P) * h
    rx, ry, rz = torch.meshgrid(o, o, o, indexing="ij")
    inv3 = (rx * rx + ry * ry + rz * rz + eps * eps) ** -1.5
    comps = torch.stack([-G * rx * inv3, -G * ry * inv3, -G * rz * inv3])   # (3, P, P, P)
    return torch.fft.rfftn(comps, dim=(-3, -2, -1))


def pm_accel(x, m, G=1.0, eps=1.0, n=32, box=None):
    """Mutual gravitational accelerations of bodies x: (B, N, 3) with masses m: (B, N).

    n: grid nodes per side covering the box. box: (lo, side) of the cubic box; by default the
    bounding cube of all particles in the batch (not differentiated through).
    """
    B, N, _ = x.shape
    if box is None:
        with torch.no_grad():
            lo = x.reshape(-1, 3).min(0).values
            side = (x.reshape(-1, 3).max(0).values - lo).max() * 1.001 + 1e-6
    else:
        lo, side = box
    h = side / (n - 1)
    P = 2 * n
    idx, w = _cic(x, lo, h, n)                                        # (8,B,N,3), (8,B,N)
    flat = (idx[..., 0] * P + idx[..., 1]) * P + idx[..., 2]          # (8, B, N)
    rho = x.new_zeros(B, P * P * P)
    rho = rho.scatter_add(1, flat.permute(1, 0, 2).reshape(B, -1),
                          (w * m.unsqueeze(0)).permute(1, 0, 2).reshape(B, -1))
    rho_k = torch.fft.rfftn(rho.view(B, P, P, P), dim=(-3, -2, -1))
    kern = force_kernel_fft(n, float(h), eps, G, x.dtype)
    field = torch.fft.irfftn(rho_k.unsqueeze(1) * kern.unsqueeze(0), s=(P, P, P), dim=(-3, -2, -1))
    field = field.reshape(B, 3, -1)                                   # (B, 3, P^3)
    gathered = torch.stack([field.gather(2, flat[c].unsqueeze(1).expand(-1, 3, -1)) for c in range(8)])
    # gathered: (8, B, 3, N); the field at a node is the acceleration a test mass there would feel
    return (gathered * w.unsqueeze(2)).sum(0).transpose(1, 2)        # (B, N, 3)
