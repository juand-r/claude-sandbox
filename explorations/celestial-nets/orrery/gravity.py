"""Newtonian gravity with Plummer softening, and the leapfrog integrator.

Conventions
-----------
Positions have shape (..., N, d). Masses have shape (..., N). The leading dimensions
(batch, heads, ...) broadcast. G and eps may be Python floats or tensors that
broadcast against the (..., N, P) kernel matrix, e.g. shape (H, 1, 1) for one value
per head.

Softened gravity: the potential between masses m_i and m_j is
    U_ij = -G m_i m_j / sqrt(|x_i - x_j|^2 + eps^2),
the potential of a Plummer sphere of scale radius eps. The acceleration of body i is
    a_i = G sum_j m_j (x_j - x_i) / (|x_i - x_j|^2 + eps^2)^(3/2).
Accelerations do not depend on the mass of the body being accelerated (equivalence
principle), so massless test particles are handled by the same formulas.
"""
import torch


def sqdist(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    """Squared Euclidean distances, shape (..., N, P), via |a|^2 + |b|^2 - 2 a.b.

    Uses matrix products instead of an explicit (..., N, P, d) difference tensor.
    Clamped at zero because rounding can make tiny distances slightly negative.
    """
    a2 = (a * a).sum(-1, keepdim=True)                    # (..., N, 1)
    b2 = (b * b).sum(-1).unsqueeze(-2)                    # (..., 1, P)
    return (a2 + b2 - 2.0 * a @ b.transpose(-1, -2)).clamp_min(0.0)


def plummer_kernel(r2: torch.Tensor, eps) -> torch.Tensor:
    """(r^2 + eps^2)^(-3/2): the factor multiplying (x_j - x_i) in the acceleration."""
    s = torch.rsqrt(r2 + eps * eps)
    return s * s * s


def causal_mask(n: int, include_self: bool, device=None, dtype=None) -> torch.Tensor:
    """mask[i, j] = 1 if body j may act on body i (j < i, or j <= i with include_self)."""
    return torch.ones(n, n, device=device, dtype=dtype).tril(0 if include_self else -1)


def pair_accel(x, m, G=1.0, eps=1.0, mask=None):
    """Accelerations of N mutually gravitating bodies.

    x: (..., N, d) positions, m: (..., N) masses.
    mask: optional (N, N) array, mask[i, j] = 1 if j acts on i. With a non-symmetric
    mask (e.g. causal) Newton's third law no longer holds: this is a hierarchy of
    restricted problems, where body i feels bodies j < i but they do not feel it.
    """
    n = x.shape[-2]
    w = plummer_kernel(sqdist(x, x), eps) * m.unsqueeze(-2)      # w[..., i, j] = m_j K_ij
    offdiag = 1.0 - torch.eye(n, device=x.device, dtype=x.dtype)  # no self-force
    w = w * (offdiag if mask is None else offdiag * mask)
    return G * (w @ x - w.sum(-1, keepdim=True) * x)


def cross_accel(x, src, m_src, G=1.0, eps=1.0, mask=None):
    """Accelerations of bodies at x due to sources at src (sources are not accelerated).

    x: (..., N, d), src: (..., P, d), m_src: (..., P). This is the restricted problem:
    the bodies at x are test particles with respect to the sources.
    mask: optional (N, P) array, mask[i, p] = 1 if source p acts on body i.
    """
    w = plummer_kernel(sqdist(x, src), eps) * m_src.unsqueeze(-2)
    if mask is not None:
        w = w * mask
    return G * (w @ src - w.sum(-1, keepdim=True) * x)


def pair_potential(x, m, G=1.0, eps=1.0):
    """Total softened potential energy -G sum_{i<j} m_i m_j / sqrt(r_ij^2 + eps^2)."""
    n = x.shape[-2]
    inv_r = torch.rsqrt(sqdist(x, x) + eps * eps)
    offdiag = 1.0 - torch.eye(n, device=x.device, dtype=x.dtype)
    mm = m.unsqueeze(-1) * m.unsqueeze(-2)
    return -0.5 * (G * mm * inv_r * offdiag).sum((-1, -2))


def cross_potential(x, m, src, m_src, G=1.0, eps=1.0):
    """Potential energy of bodies (x, m) in the field of fixed sources (src, m_src)."""
    inv_r = torch.rsqrt(sqdist(x, src) + eps * eps)
    mm = m.unsqueeze(-1) * m_src.unsqueeze(-2)
    return -(G * mm * inv_r).sum((-1, -2))


def kinetic_energy(v, m):
    return 0.5 * (m * (v * v).sum(-1)).sum(-1)


def leapfrog(q, v, accel_fn, dt, n_steps: int, trajectory: bool = False):
    """Kick-drift-kick leapfrog. Symplectic, time-reversible, one force call per step.

    accel_fn(q) -> acceleration with the shape of q. Returns (q, v), plus a tensor of
    the n_steps + 1 position snapshots stacked along a new leading dim if trajectory.
    """
    a = accel_fn(q)
    snaps = [q] if trajectory else None
    for _ in range(n_steps):
        v = v + (0.5 * dt) * a
        q = q + dt * v
        a = accel_fn(q)
        v = v + (0.5 * dt) * a
        if trajectory:
            snaps.append(q)
    if trajectory:
        return q, v, torch.stack(snaps, 0)
    return q, v
