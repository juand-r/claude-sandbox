"""Soft shapes: signed distances (metres, negative inside), their surface as a mesh, coarser meshes, normals and hidden corners.

Frame of all figures: x to the right of the figure, y up, z to its back (it looks to -z); the origin lies on the ground between the feet.
A shape is a function of points [n, 3] that returns distances [n].
"""
import fast_simplification
import numpy as np
from skimage.measure import marching_cubes


def smin(a, b, k):
    """Union with a soft seam of width k."""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def union(p, k, *shapes):
    d = shapes[0](p)
    for s in shapes[1:]:
        d = smin(d, s(p), k)
    return d


def ball(c, r):
    """Ellipsoid (r: one number or three)."""
    c, r = np.array(c, float), np.broadcast_to(np.array(r, float), 3)

    def f(p):
        q = (p - c) / r
        a = np.linalg.norm(q, axis=1)
        return np.where(a < 1e-6, -r.min(), a * (a - 1) / np.maximum(np.linalg.norm(q / r, axis=1), 1e-9))
    return f


def tube(points, radii, deep=1.0):
    """Bent limb with a radius at each point; deep: its depth (z) as a share of its width."""
    P, R = np.array(points, float), np.array(radii, float)

    def f(p):
        best = np.full(len(p), 1e9)
        for a, b, ra, rb in zip(P[:-1], P[1:], R[:-1], R[1:]):
            d = b - a
            t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
            q = p - a - t[:, None] * d
            q[:, 2] /= deep
            best = np.minimum(best, (np.linalg.norm(q, axis=1) - (ra + (rb - ra) * t)) * min(1, deep))
        return best
    return f


def loft(rows, power=2.4):
    """Upright body from cross sections; rows of (height, half width, depth to the front, depth to the back, middle z)."""
    r = np.array(rows, float)
    r = r[np.argsort(r[:, 0])]

    def f(p):
        y = np.clip(p[:, 1], r[0, 0], r[-1, 0])
        i = np.clip(np.searchsorted(r[:, 0], y) - 1, 0, len(r) - 2)
        t = (y - r[i, 0]) / (r[i + 1, 0] - r[i, 0])
        prev, nxt = np.maximum(i - 1, 0), np.minimum(i + 2, len(r) - 1)
        t2, t3 = t * t, t * t * t                                  # Catmull-Rom between the sections
        w = (0.5 * (-t3 + 2 * t2 - t), 0.5 * (3 * t3 - 5 * t2 + 2), 0.5 * (-3 * t3 + 4 * t2 + t), 0.5 * (t3 - t2))
        a, bf, bb, cz = (w[0] * r[prev, k] + w[1] * r[i, k] + w[2] * r[i + 1, k] + w[3] * r[nxt, k] for k in (1, 2, 3, 4))
        z = p[:, 2] - cz
        b = np.where(z < 0, bf, bb)
        q = (np.abs(p[:, 0] / a) ** power + np.abs(z / b) ** power) ** (1 / power)
        side = (q - 1) * np.minimum(a, b)
        over = np.abs(p[:, 1] - y)
        return np.where(over > 0, np.hypot(np.maximum(side, 0), over) + np.minimum(side, 0) * 0.2, side)
    return f


def box(c, half, r=0.0, turn=None):
    c, half = np.array(c, float), np.array(half, float)

    def f(p):
        q = p - c
        if turn is not None:
            q = q @ turn
        q = np.abs(q) - (half - r)
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f


def grown(shape, by):
    return lambda p: shape(p) - by


def cut(shape, point, normal, k=0.004):
    """Leaves out everything on the side to which the normal points."""
    o, n = np.array(point, float), np.array(normal, float)
    n /= np.linalg.norm(n)
    return lambda p: smax(shape(p), (p - o) @ n, k)


def less(shape, other, k=0.004):
    return lambda p: smax(shape(p), -other(p), k)


def join(*shapes, k=0.0001):
    return lambda p: union(p, k, *shapes)


def both(shape):
    """The shape and its mirror image (left and right)."""
    return lambda p: np.minimum(shape(p), shape(p * np.array([-1.0, 1, 1])))


def rot(x=0, y=0, z=0):
    """Rotation matrix from degrees about x, then y, then z."""
    a, b, c = np.radians([x, y, z])
    rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return rz @ ry @ rx


def gradient(shape, p, e=0.004):
    g = np.column_stack([shape(p + d) - shape(p - d) for d in np.eye(3) * e])
    return g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]


def mesh(shape, lo, hi, step, block=8):
    """-> corners [n, 3], triangles [m, 3], seen from outside counterclockwise.  Blocks of the grid far from the surface are not computed point by point."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    nb = np.ceil((hi - lo) / (step * block)).astype(int)
    n = nb * block + 1
    mid = lo + (np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing="ij"), -1).reshape(-1, 3) + 0.5) * block * step
    at = shape(mid)
    d = np.repeat(np.repeat(np.repeat(at.reshape(nb), block, 0), block, 1), block, 2)
    d = np.pad(d, ((0, 1),) * 3, mode="edge")
    near = np.flatnonzero(np.abs(at) < 0.87 * block * step * 1.25 + 0.02)
    cell = np.stack(np.meshgrid(*[np.arange(block + 1)] * 3, indexing="ij"), -1).reshape(-1, 3)
    first = np.stack(np.unravel_index(near, nb), -1) * block
    for a in range(0, len(near), 250):
        i = (first[a:a + 250, None] + cell[None]).reshape(-1, 3)
        d[i[:, 0], i[:, 1], i[:, 2]] = shape(lo + i * step)
    if d.min() >= 0:
        raise ValueError("nothing inside the box")
    edge = np.concatenate([d[0].ravel(), d[-1].ravel(), d[:, 0].ravel(), d[:, -1].ravel(), d[:, :, 0].ravel(), d[:, :, -1].ravel()])
    if edge.min() < 0:
        raise ValueError(f"the box cuts the shape: {lo} .. {hi}")
    v, f, _, _ = marching_cubes(d, 0.0, spacing=(step,) * 3)
    v = v + lo
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]                    # outward?
    if ((np.cross(b - a, c - a) * a).sum()) < 0:
        f = f[:, ::-1]
    return v, f


def simplify(v, f, count, agg=3):
    """agg: how much error the simplification may make on its way to the number of triangles; 3 is gentle and stops early, 7 gets there."""
    if len(f) <= count:
        return v, f
    a, b = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_count=int(np.ceil(count)), agg=agg)
    return clean(a.astype(float), b.astype(np.int64))


def clean(v, f):
    """Without corners that nobody uses and without triangles of no size."""
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    f = f[ok]
    area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    f = f[area > 1e-9]
    used = np.unique(f)
    new = np.full(len(v), -1)
    new[used] = np.arange(len(used))
    return v[used], new[f]


def onto(shape, v, steps=2):
    """Moves corners back onto the surface after simplification."""
    for _ in range(steps):
        d = np.clip(shape(v), -0.02, 0.02)
        v = v - gradient(shape, v) * d[:, None]
    return v


def drop(v, f, covers, depth):
    """Without the triangles that lie deeper than `depth` inside one of the covering shapes."""
    if not covers:
        return v, f
    inside = np.min([c(v) for c in covers], axis=0) < -depth
    keep = ~inside[f].all(1)
    return clean(v, f[keep])


def shelter(scene, v, n, reach=(0.015, 0.04, 0.09, 0.18)):
    """Light that reaches each corner, 0..1, from distances to the scene along the normal."""
    out = np.ones(len(v))
    for r in reach:
        out *= 1 - 0.42 * np.clip(1 - scene(v + n * r) / r, 0, 1) ** 1.5
    return np.clip(out, 0.38, 1)


def union_of(k, *shapes):
    return lambda p: union(p, k, *shapes)
