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


def gauss_kernel(r2: torch.Tensor, eps, power) -> torch.Tensor:
    """(1 + r^2/eps^2)^(-power): softened gravity in D = 2 * power dimensions, where Gauss's law
    makes the force of a point mass fall as r^-(D-1). The force r * kernel tends to
    eps^D r^-(D-1) for r >> eps; in D = 3 the kernel is eps^3 times plummer_kernel."""
    return torch.exp(-power * torch.log1p(r2 / eps ** 2))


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


class _PlummerAccel(torch.autograd.Function):
    """Memory-light softened gravity: a_i = G sum_j mask_ij m_j K_ij (y_j - x_i).

    Saves only (x, y, m, G, eps) and recomputes the (..., N, P) kernels in backward.
    Gradients (d_ij = y_j - x_i, K = (r^2+eps^2)^-3/2, L = (r^2+eps^2)^-5/2,
    g = dLoss/da, gd_ij = g_i . d_ij):
      dx_i  = G [ -(sum_j m_j K_ij) g_i + 3 sum_j m_j L_ij gd_ij d_ij ]
      dy_j  = G m_j [ sum_i K_ij g_i - 3 sum_i L_ij gd_ij d_ij ]
      dm_j  = G sum_i K_ij gd_ij
      dG    = sum_ij m_j K_ij gd_ij
      deps  = -3 eps G sum_ij m_j L_ij gd_ij
    """

    @staticmethod
    def forward(ctx, x, y, m, G, eps, mask):
        w = plummer_kernel(sqdist(x, y), eps) * m.unsqueeze(-2)
        if mask is not None:
            w = w * mask
        ctx.save_for_backward(x, y, m, G, eps)
        ctx.mask = mask
        return G * (w @ y - w.sum(-1, keepdim=True) * x)

    @staticmethod
    def backward(ctx, g):
        x, y, m, G, eps = ctx.saved_tensors
        mask = ctx.mask
        inv = 1.0 / (sqdist(x, y) + eps * eps)
        K = inv * inv.sqrt()
        L = K * inv
        if mask is not None:
            K = K * mask
            L = L * mask
        mrow = m.unsqueeze(-2)
        mK, mL = K * mrow, L * mrow
        gd = g @ y.transpose(-1, -2) - (g * x).sum(-1, keepdim=True)   # (..., N, P)
        C = 3.0 * mL * gd
        grad_x = G * (-mK.sum(-1, keepdim=True) * g + C @ y - C.sum(-1, keepdim=True) * x)
        D = L * gd
        grad_y = G * m.unsqueeze(-1) * (
            K.transpose(-1, -2) @ g
            - 3.0 * (D.sum(-2).unsqueeze(-1) * y - D.transpose(-1, -2) @ x)
        )
        Kgd = K * gd
        grad_m = (G * Kgd).sum(-2)
        grad_G = (mrow * Kgd).sum((-1, -2), keepdim=True)
        grad_eps = (-3.0 * eps * G * mL * gd).sum((-1, -2), keepdim=True)
        return (
            grad_x.sum_to_size(x.shape), grad_y.sum_to_size(y.shape), grad_m.sum_to_size(m.shape),
            grad_G.sum_to_size(G.shape), grad_eps.sum_to_size(eps.shape), None,
        )


def plummer_accel(x, y, m, G=1.0, eps=1.0, mask=None):
    """Accelerations at targets x from sources (y, m); fused, memory-light version.

    For mutual gravity of one set of bodies pass y = x and a mask that is zero on the
    diagonal (see pair_mask). G and eps may be floats or tensors broadcastable to the
    (..., N, P) kernel.
    """
    G = torch.as_tensor(G, dtype=x.dtype, device=x.device)
    eps = torch.as_tensor(eps, dtype=x.dtype, device=x.device)
    return _PlummerAccel.apply(x, y, m, G, eps, mask)


def pair_mask(n: int, causal: bool = False, device=None, dtype=None) -> torch.Tensor:
    """Mask for mutual gravity among n bodies: no self-force; optionally causal (j < i)."""
    if causal:
        return causal_mask(n, include_self=False, device=device, dtype=dtype)
    return 1.0 - torch.eye(n, device=device, dtype=dtype)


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
