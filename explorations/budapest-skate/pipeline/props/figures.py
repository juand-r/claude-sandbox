"""Statues, busts, memorials, crosses, plaques and fountains.      python props/figures.py [names]       python props/figures.py preview name out.png [level]

The figures are modelled in "clay": a field of distances on a grid (class Clay), to which soft bodies are added, from which others are cut, and whose surface is pushed in
and out for folds, hair and buttons. The surface of the field becomes a fine mesh once; the levels of detail are that mesh with fewer triangles, so all of them have the same
silhouette. The normals come from the field, which keeps folds and faces crisp with few triangles. Life size is 1.80 m; the kinds enlarge it to the size of the monument.
Sources of the shapes: docs/sources/street.md, "Figures and playgrounds".
"""
import functools
import hashlib
import inspect
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
from kit import export  # noqa: E402

RAYS = (64, 48, 32)
FACE = ((0, -0.085, -0.01), 0.8, 0.07)                           # part of the head that keeps more triangles
FAR = 9.0                                                          # distance where nothing is


# ---- clay --------------------------------------------------------------------------------------------------------------------------------

def turn(yaw=0, pitch=0, roll=0):
    """Rotation matrix with the angles of Kit.at."""
    a, b, c = np.radians([yaw, pitch, roll])
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    Ry = np.array([[math.cos(c), 0, -math.sin(c)], [0, 1, 0], [math.sin(c), 0, math.cos(c)]])
    return Rz @ Rx @ Ry


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ell(c, r, yaw=0, pitch=0, roll=0):
    """Ellipsoid: (corner of its box, other corner, distance function)."""
    c, r, R = np.asarray(c, float), np.asarray(r, float), turn(yaw, pitch, roll)
    half = np.sqrt(((R * r) ** 2).sum(1))

    def f(x, y, z):
        p = [x - c[0], y - c[1], z - c[2]]
        q = [(p[0] * R[0, i] + p[1] * R[1, i] + p[2] * R[2, i]) / r[i] for i in range(3)]
        k0 = np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2)
        k1 = np.sqrt((q[0] / r[0]) ** 2 + (q[1] / r[1]) ** 2 + (q[2] / r[2]) ** 2)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    return c - half, c + half, f


def path(points, radii):
    """Thick line through points with a radius at each."""
    P = np.asarray(points, float)
    r = np.broadcast_to(np.asarray(radii, float), len(P))

    def f(x, y, z):
        d = None
        for a, b, ra, rb in zip(P[:-1], P[1:], r[:-1], r[1:]):
            ab = b - a
            px, py, pz = x - a[0], y - a[1], z - a[2]
            t = np.clip((px * ab[0] + py * ab[1] + pz * ab[2]) / max(ab @ ab, 1e-12), 0, 1)
            q = np.sqrt((px - t * ab[0]) ** 2 + (py - t * ab[1]) ** 2 + (pz - t * ab[2]) ** 2) - (ra + (rb - ra) * t)
            d = q if d is None else np.minimum(d, q)
        return d
    return (P - r[:, None]).min(0), (P + r[:, None]).max(0), f


def slab(c, half, round_=0.01, yaw=0, pitch=0, roll=0):
    """Box with round edges."""
    c, h, R = np.asarray(c, float), np.asarray(half, float), turn(yaw, pitch, roll)
    box = (np.abs(R) * h).sum(1)

    def f(x, y, z):
        p = [x - c[0], y - c[1], z - c[2]]
        q = [np.abs(p[0] * R[0, i] + p[1] * R[1, i] + p[2] * R[2, i]) - (h[i] - round_) for i in range(3)]
        out = np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q))
        return out + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - round_
    return c - box, c + box, f


def cloth(rings, folds=None, power=2.0, thick=None, open_=None):
    """Hanging cloth: level outlines (z, centre x, centre y, radius x, radius y) from bottom to top. folds(angle, z) -> metres outwards (angle 0 = front, growing to +x).
    thick: a shell of this thickness instead of a full body. open_(x, y, z) -> distance to a gap, negative inside it."""
    S = np.array(sorted(rings), float)

    def f(x, y, z):
        cx, cy, rx, ry = (_curve(z, S[:, 0], S[:, i]) for i in range(1, 5))
        u, v = (x - cx) / rx, (y - cy) / ry
        rho = (np.abs(u) ** power + np.abs(v) ** power) ** (1 / power)
        flat = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) + 1e-6
        d = (rho - 1) / np.maximum(rho, 1e-3) * flat
        if folds is not None:
            d = d - folds(np.arctan2(x - cx, -(y - cy)), z)
        if thick:
            d = np.maximum(d, -(d + thick))
        d = np.maximum(d, np.maximum(S[0, 0] - z, z - S[-1, 0]))
        return np.maximum(d, -open_(x, y, z)) if open_ else d
    m = 0.05
    lo = [(S[:, 1] - S[:, 3]).min() - m, (S[:, 2] - S[:, 4]).min() - m, S[0, 0]]
    hi = [(S[:, 1] + S[:, 3]).max() + m, (S[:, 2] + S[:, 4]).max() + m, S[-1, 0]]
    return np.array(lo), np.array(hi), f


def _curve(z, zs, vs):
    """Smooth curve through the values at the heights zs."""
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(zs, vs)(np.clip(z, zs[0], zs[-1])).astype(np.float32)


def pleats(n, seed, amp, drift=0.0, sharp=0.8):
    """Folds of a heavy cloth: round ridges, narrow valleys, uneven widths. amp(z) -> depth in metres."""
    g = np.random.default_rng(seed)
    a, p = g.uniform(0.25, 0.7, 3), g.uniform(0, 6.28, 3)
    big = g.uniform(0, 6.28)

    def f(t, z):
        phi = n / 2 * t + sum(a[j] * np.sin((j + 1) * t + p[j]) for j in range(3)) + drift * z * np.sin(t + p[0])
        return amp(z) * (np.abs(np.cos(phi)) ** sharp * (0.75 + 0.35 * np.sin(2 * t + big)) - 0.45)
    return f


class Clay:
    def __init__(self, lo, hi, res):
        self.lo, self.res = np.asarray(lo, float), res
        n = np.ceil((np.asarray(hi, float) - self.lo) / res).astype(int) + 1
        if np.prod(n) > 1.6e7:
            raise ValueError(f"clay: {n} cells are too many")
        self.ax = [(self.lo[i] + res * np.arange(n[i])).astype(np.float32) for i in range(3)]
        self.d = np.full(n, FAR, np.float32)

    def _block(self, lo, hi, margin):
        s = []
        for i in range(3):
            a = max(0, int((lo[i] - margin - self.lo[i]) / self.res))
            b = min(self.d.shape[i], int((hi[i] + margin - self.lo[i]) / self.res) + 2)
            if b <= a:
                raise ValueError("clay: a body lies outside the grid")
            s.append(slice(a, b))
        return tuple(s), self.ax[0][s[0]][:, None, None], self.ax[1][s[1]][None, :, None], self.ax[2][s[2]][None, None, :]

    def add(self, body, k=0.012, relief=None):
        """Joins a body softly, k = width of the seam in metres. relief(x, y, z) -> metres by which its own surface comes out."""
        lo, hi, f = body
        s, x, y, z = self._block(lo, hi, k + 3 * self.res + 0.01)
        q = np.broadcast_to(f(x, y, z), self.d[s].shape)
        if relief is not None:
            q = q - relief(x, y, z)
        d = self.d[s]
        e = np.clip(0.5 + 0.5 * (d - q) / k, 0, 1)
        self.d[s] = d * (1 - e) + q * e - k * e * (1 - e)
        return self

    def cut(self, body, k=0.006):
        lo, hi, f = body
        s, x, y, z = self._block(lo, hi, k + 3 * self.res)
        q, d = -np.broadcast_to(f(x, y, z), self.d[s].shape), self.d[s]
        e = np.clip(0.5 - 0.5 * (d - q) / k, 0, 1)
        self.d[s] = d * (1 - e) + q * e + k * e * (1 - e)
        return self

    def push(self, lo, hi, f):
        """Moves the surface outwards by f(x, y, z) metres inside a box."""
        s, x, y, z = self._block(lo, hi, 0)
        self.d[s] -= f(x, y, z)
        return self

    def stamp(self, poly, h, y0=-9, y1=0.0, soft=0.004):
        """Relief on the front (y0 < y < y1): what lies inside the polygon [(x, z), ...] comes out by h (lapels, belts, buttons), or goes in when h < 0."""
        P = np.asarray(poly, float)
        lo, hi = P.min(0) - 3 * soft, P.max(0) + 3 * soft
        lo3, hi3 = np.array([lo[0], max(y0, self.lo[1]), lo[1]]), np.array([hi[0], min(y1, self.ax[1][-1]), hi[1]])
        s, x, _, z = self._block(lo3, hi3, 0)
        X, Z = x[:, 0, :], z[0]
        d, inside = np.full(np.broadcast_shapes(X.shape, Z.shape), FAR), np.zeros(np.broadcast_shapes(X.shape, Z.shape), bool)
        for a, b in zip(P, np.roll(P, -1, 0)):
            ab = b - a
            t = np.clip(((X - a[0]) * ab[0] + (Z - a[1]) * ab[1]) / max(ab @ ab, 1e-12), 0, 1)
            d = np.minimum(d, np.hypot(X - a[0] - t * ab[0], Z - a[1] - t * ab[1]))
            cross = (a[1] > Z) != (b[1] > Z)
            inside ^= cross & (X < (b[0] - a[0]) * (Z - a[1]) / (b[1] - a[1] if b[1] != a[1] else 1e-12) + a[0])
        w = smooth(-soft, soft, np.where(inside, d, -d))
        self.d[s] -= (h * w)[:, None, :].astype(np.float32)
        return self

    def dots(self, points, r, h, y1=0.0):
        """Round buttons on the front."""
        for px, pz in points:
            self.stamp([(px + r * math.cos(t), pz + r * math.sin(t)) for t in np.linspace(0, 6.283, 9)[:-1]], h, y1=y1, soft=r * 0.35)
        return self

    def mesh(self):
        for i in range(3):                                         # what is cut off by the edge of the grid gets a flat end
            for e in (0, -1):
                np.moveaxis(self.d, i, 0)[e] = np.maximum(np.moveaxis(self.d, i, 0)[e], self.res * 0.5)
        v, f = _surface(self.d, self.lo, self.res)
        return Fine(v, f, self.d, self.lo, self.res)


def _surface(d, lo, res):
    from skimage import measure
    v, f, _, _ = measure.marching_cubes(d, 0.0, spacing=(res,) * 3)
    v = v.astype(float) + lo
    p = v[f]
    if (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * p[:, 0]).sum() < 0:                                       # six times the volume: the outside must look out
        f = f[:, ::-1]
    return v, f.astype(int)


class Fine:
    """The finished surface; at(tris) gives it with fewer triangles."""
    def __init__(self, v, f, d, lo, res):
        self.v, self.f, self.d, self.lo, self.res, self.done, self.focus = v, f, d, lo, res, {}, []

    def look(self, *focus):
        """Places that keep more triangles: (point, strength, size). The mesh is blown up there while it is made coarser."""
        self.focus = [(np.asarray(p, float), g, s) for p, g, s in focus]
        return self

    def _blow(self, v):
        for p, g, s in self.focus:
            v = p + (v - p) * (1 + g * np.exp(-((v - p) ** 2).sum(1) / s ** 2))[:, None]
        return v

    def _shrink(self, v):
        for p, g, s in self.focus[::-1]:
            u = v
            for _ in range(30):
                u = p + (v - p) / (1 + g * np.exp(-((u - p) ** 2).sum(1) / s ** 2))[:, None]
            v = u
        return v

    def at(self, tris):
        if tris not in self.done:
            import fast_simplification
            from scipy import ndimage
            v, f = self.v, self.f
            if len(f) > tris:
                for step in (0, 0.03, 0.045, 0.06, 0.08):          # small numbers need a surface without gaps and thin folds: it is made anew on a coarser grid
                    if step:
                        n = max(2, round(step / self.res))
                        d = ndimage.gaussian_filter(self.d, n * 0.45)[::n, ::n, ::n]
                        v, f = _surface(np.pad(d, 1, constant_values=0.1), self.lo - n * self.res, n * self.res)
                    a, b = min((fast_simplification.simplify(self._blow(v).astype(np.float32), f.astype(np.int32), target_count=int(tris), agg=agg) for agg in (4, 5, 7)), key=lambda q: (len(q[1]) > tris * 1.05 + 4) * len(q[1]))
                    if len(b) <= tris * 1.05 + 4:
                        break
                else:
                    raise ValueError(f"clay: {len(b)} triangles are left, {tris} were wanted")
                v, f = self._shrink(np.asarray(a, float)), b
            v, f = np.asarray(v, float), np.asarray(f, int)
            p = v[f]
            f = f[np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > 1e-8]                       # no faces without area, no corners without a face
            used, f = np.unique(f, return_inverse=True)
            v, f = v[used], f.reshape(-1, 3)
            p = v[f]
            fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            flat = np.zeros_like(v)
            for i in range(3):
                np.add.at(flat, f[:, i], fn)
            flat /= np.maximum(np.linalg.norm(flat, axis=1), 1e-12)[:, None]
            g, e = np.zeros_like(v), self.res * 1.5
            for i in range(3):                                     # slope of the field
                o = np.zeros(3)
                o[i] = e
                at = lambda q: ndimage.map_coordinates(self.d, ((q - self.lo) / self.res).T, order=1, mode="nearest")
                g[:, i] = at(v + o) - at(v - o)
            g /= np.maximum(np.linalg.norm(g, axis=1), 1e-12)[:, None]
            back = (fn * g[f].sum(1)).sum(1) < -0.3 * np.linalg.norm(fn, axis=1)                                   # a few faces have been folded over
            f[back] = f[back][:, ::-1]
            same = np.clip(((g * flat).sum(1) - 0.2) / 0.5, 0, 1)[:, None]
            n = flat * (1 - 0.75 * same) + g * 0.75 * same
            thin = np.linalg.norm(n, axis=1) < 1e-3                # corners of a leaf without thickness, where the two sides cancel out
            for i in range(3):
                j = f[thin[f[:, i]]]
                n[j[:, i]] = np.cross(v[j[:, 1]] - v[j[:, 0]], v[j[:, 2]] - v[j[:, 0]])
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
            self.done[tris] = v, f, n
        return self.done[tris]

    def put(self, k, tris, uv=1.0):
        """Draws the surface with tris[level] triangles in the current frame of the kit; for no triangles nothing."""
        if not tris[k.lod]:
            return
        v, f, n = self.at(tris[k.lod])
        k.mesh(v, f, np.column_stack([v[:, 0] - 0.6 * v[:, 1], v[:, 2] + 0.35 * v[:, 1]]) * uv, n)


def sculpted(f):
    """Keeps the finished surface of a figure on disk as long as nothing in the code that makes it has changed: the grids take some seconds each."""
    @functools.cache
    def g(*a):
        parts = [Clay, _surface, ell, path, slab, cloth, pleats, _curve, head, leg, sleeve, torso, coat_front, collar, tie, frogs, f]
        key = hashlib.sha1(("".join(map(inspect.getsource, parts)) + repr((TORSO, BODY, a))).encode()).hexdigest()
        p = common.BUILD / "kit_cache" / f"clay_{f.__name__}_{key}.npz"
        if not p.exists():
            m = f(*a)
            p.parent.mkdir(exist_ok=True)
            new = p.with_name(f"{os.getpid()}_{p.name}")
            np.savez_compressed(new, v=m.v.astype(np.float32), f=m.f.astype(np.int32), d=np.clip(m.d, -0.2, 0.2).astype(np.float16), lo=m.lo, res=m.res)
            os.replace(new, p)
        with np.load(p) as z:
            return Fine(z["v"].astype(float), z["f"].astype(int), z["d"].astype(np.float32), z["lo"], float(z["res"]))
    return g


# ---- people ------------------------------------------------------------------------------------------------------------------------------

def head(c, at=(0, 0, 0), beard=0.0, moustache=1.0, hair="short", stern=0.0, neck=0.2):
    """Head of life size; `at` is the middle of the skull between the ears, chin 0.112 below, crown 0.125 above. It looks towards -y."""
    X, Y, Z = at
    m = lambda *p: (p[0] + X, p[1] + Y, p[2] + Z)
    line = lambda pts, r, s=1: path([m(s * p[0], p[1], p[2]) for p in pts], r)
    fine = c.res < 0.0045
    c.add(ell(m(0, 0.022, 0.038), (0.074, 0.094, 0.084)))
    c.add(ell(m(0, -0.016, -0.018), (0.063, 0.068, 0.080)), 0.02)
    c.add(ell(m(0, -0.034, -0.070), (0.053, 0.046, 0.034)), 0.02)
    c.add(ell(m(0, -0.072, -0.094), (0.025, 0.016, 0.017)), 0.016)     # chin
    c.add(ell(m(0, -0.060, 0.050), (0.054, 0.030, 0.034)), 0.02)       # forehead
    c.add(ell(m(0, -0.056, -0.050), (0.036, 0.036, 0.028)), 0.014)     # round the mouth
    c.add(ell(m(0, -0.084, -0.013), (0.0135, 0.022, 0.024)), 0.010)
    for s in (-1, 1):
        c.add(ell(m(s * 0.047, -0.004, -0.052), (0.015, 0.032, 0.030)), 0.018)                               # corner of the jaw
        c.add(ell(m(s * 0.045, -0.054, -0.020), (0.020, 0.024, 0.014)), 0.014)
        c.add(line([(0.005, -0.085, 0.023), (0.025, -0.086, 0.031), (0.049, -0.066, 0.020)], (0.006, 0.0085, 0.006), s), 0.010)
        c.cut(ell(m(s * 0.0315, -0.093, 0.007), (0.019, 0.0235, 0.012)), 0.007)
        c.add(ell(m(s * 0.0315, -0.0645, 0.004), (0.0145, 0.0135, 0.0125)), 0.003)
        if fine:
            c.add(line([(0.016, -0.0755, 0.004), (0.024, -0.0800, 0.0130), (0.036, -0.0790, 0.0130), (0.047, -0.0685, 0.003)], (0.002, 0.0032, 0.0032, 0.002), s), 0.002)
            c.add(line([(0.018, -0.0745, 0.001), (0.031, -0.0770, -0.0085), (0.046, -0.0685, 0.001)], (0.0015, 0.0025, 0.0015), s), 0.003)
            c.cut(ell(m(s * 0.031, -0.0795, 0.0045), (0.0045, 0.004, 0.0045)), 0.0015)
        c.add(ell(m(s * 0.0130, -0.0915, -0.027), (0.0075, 0.0110, 0.0075)), 0.006)
        if hair != "veil":
            c.add(ell(m(s * 0.075, 0.016, -0.002), (0.008, 0.018, 0.031), 0, 10), 0.006)
            c.cut(ell(m(s * 0.083, 0.010, 0.002), (0.005, 0.009, 0.016)), 0.004)
    c.add(line([(0, -0.081, 0.022), (0, -0.095, 0.002), (0, -0.1045, -0.020)], (0.0065, 0.0075, 0.0105)), 0.008)
    c.add(line([(-0.022, -0.083, -0.0595), (-0.006, -0.0920, -0.055), (0.006, -0.0920, -0.055), (0.022, -0.083, -0.0595)], (0.003, 0.0055, 0.0055, 0.003)), 0.005)
    c.add(line([(-0.018, -0.082, -0.066), (0, -0.0885, -0.069), (0.018, -0.082, -0.066)], (0.003, 0.0068, 0.003)), 0.005)
    c.cut(line([(-0.025, -0.088, -0.0615), (0, -0.0985, -0.0615), (0.025, -0.088, -0.0615)], 0.0018), 0.003)
    if stern:
        for s in (-1, 1):
            c.cut(line([(0.019, -0.096, -0.030), (0.032, -0.084, -0.056)], 0.003, s), 0.006)
    if moustache:
        for s in (-1, 1):
            c.add(line([(0.003, -0.0955, -0.042), (0.018, -0.0915, -0.049), (0.034, -0.078, -0.055), (0.047, -0.064, -0.050)], np.array([0.0080, 0.0105, 0.0080, 0.003]) * moustache, s), 0.004)
    if beard:
        strands = lambda x, y, z: 0.0035 * np.sin((x - X) * 260 + 5 * np.sin((z - Z) * 40)) * smooth(-0.03, -0.09, z - Z)
        c.add(ell(m(0, -0.056, -0.105 - 0.03 * beard), (0.052, 0.040, 0.030 + 0.045 * beard)), 0.012, strands)
        for s in (-1, 1):
            c.add(line([(0.069, -0.010, 0.0), (0.064, -0.024, -0.050), (0.042, -0.054, -0.095)], (0.010, 0.016, 0.020), s), 0.010, strands)
    if hair in ("short", "long", "swept", "veil", "bun"):
        big = {"short": 0.0, "long": 0.004, "swept": 0.006, "veil": 0.002, "bun": 0.003}[hair]
        face = ell(m(0, -0.135, -0.018), (0.080, 0.112, 0.106))
        lo, hi, f = ell(m(0, 0.030, 0.040), (0.082 + big, 0.099 + big, 0.090 + big))
        locks = lambda x, y, z: 0.0035 * np.abs(np.sin(19 * np.arctan2(x - X + 0.02, z - Z + 0.02) + 54 * (y - Y))) + 0.002 * np.sin((y - Y) * 150 + (x - X) * 60)
        under = ell(m(0, -0.02, -0.100), (0.12, 0.085, 0.085))
        c.add((lo, hi, lambda x, y, z: np.maximum(np.maximum(f(x, y, z), -face[2](x, y, z)), -under[2](x, y, z))), 0.004, locks)
        if hair == "swept":
            c.add(line([(-0.045, -0.050, 0.094), (0.0, -0.062, 0.108), (0.050, -0.038, 0.098), (0.076, 0.0, 0.06)], (0.014, 0.019, 0.019, 0.014)), 0.012, locks)
        if hair == "bun":
            c.add(ell(m(0, 0.125, 0.045), (0.038, 0.034, 0.038)), 0.008, locks)
        if hair == "long":
            for s in (-1, 1):
                c.add(line([(0.076, 0.0, 0.03), (0.086, 0.022, -0.04), (0.078, 0.045, -0.105)], (0.018, 0.027, 0.020), s), 0.012, locks)
            c.add(line([(-0.05, 0.085, -0.02), (0.0, 0.095, -0.06), (0.05, 0.085, -0.02)], (0.03, 0.04, 0.03)), 0.02, locks)
    c.add(line([(0, 0.018, -0.07), (0, 0.032, -neck)], (0.053, 0.060)), 0.012)
    return c


@sculpted
def head_clay(kind, res=0.005):
    """A head by itself, origin in the middle of the skull, for the statues; its neck goes into the collar."""
    beard, moustache, hair, stern = {"writer": (0.0, 1.1, "swept", 1), "bearded": (0.62, 1.0, "swept", 0), "young": (0.0, 0.8, "long", 0), "woman": (0.0, 0.0, "veil", 0), "hat": (0.0, 1.2, "short", 1), "hussar": (0.0, 1.2, "short", 1), "river": (0.95, 1.1, "swept", 1), "nymph": (0.0, 0.0, "bun", 0)}[kind]
    c = Clay((-0.135, -0.16, -0.21), (0.135, 0.175, 0.185), res)
    head(c, beard=beard, moustache=moustache, hair=hair, stern=stern, neck=0.18)
    if kind == "hat":                                              # soft hat with a brim
        c.add(ell((0, 0.018, 0.068), (0.128, 0.150, 0.010), 0, -6), 0.006)
        c.add(cloth([(0.060, 0, 0.020, 0.088, 0.106), (0.10, 0, 0.022, 0.086, 0.103), (0.150, 0, 0.026, 0.070, 0.090)]), 0.008)
        c.cut(ell((0, 0.02, 0.165), (0.022, 0.09, 0.016)), 0.012)
    if kind == "hussar":                                           # shako
        c.add(cloth([(0.058, 0, 0.018, 0.090, 0.106), (0.10, 0, 0.020, 0.090, 0.106), (0.168, 0, 0.024, 0.104, 0.118)]), 0.004)
        c.add(ell((0, -0.105, 0.060), (0.075, 0.050, 0.008), 0, 14), 0.005)
        c.add(path([(-0.092, -0.02, 0.150), (-0.05, -0.095, 0.120), (0.05, -0.095, 0.120), (0.092, -0.02, 0.150)], 0.008), 0.004)
    return c.mesh()


@sculpted
def hand_clay(curl):
    """Right hand: wrist at the origin, fingers to +z, the palm looks to -y, thumb to +x. curl: bend of the fingers in degrees at each joint."""
    c = Clay((-0.07, -0.13, -0.05), (0.08, 0.05, 0.20), 0.0045)
    c.add(path([(0, 0, -0.04), (0, 0, 0.0)], (0.026, 0.026)))
    c.add(path([(0, 0, 0), (0.012, 0, 0.045), (0.017, 0, 0.080)], (0.026, 0.020, 0.0135)), 0.012)
    c.add(path([(0, 0, 0), (-0.012, 0, 0.045), (-0.021, 0, 0.076)], (0.025, 0.019, 0.012)), 0.012)
    for i in range(4):
        x, a = 0.0275 - 0.0185 * i, 0.0
        q = np.array([x, 0, 0.088 - 0.004 * abs(i - 1)])
        pts = [q - (0, 0, 0.014), q]
        long = (0.92, 1.0, 0.95, 0.78)[i]
        for length in (0.040, 0.026, 0.020):
            a += math.radians(curl + 3 * i)
            pts.append(pts[-1] + np.array([0.004 * (1.5 - i), -math.sin(a), math.cos(a)]) * (length * long, length * long, length * long))
        c.add(path(pts, (0.0095, 0.0098, 0.0090, 0.0082, 0.0066)), 0.003)
    c.add(path([(0.016, 0, 0.016), (0.044, -0.012, 0.046), (0.050, -0.024, 0.074), (0.046, -0.032, 0.094)], (0.015, 0.012, 0.0095, 0.0075)), 0.008)
    return c.mesh()


def hand(k, wrist, to, palm, side=1, curl=20, tris=(170, 40, 0)):
    """Puts a hand at a wrist: `to` direction of the fingers, `palm` where the palm looks, side 1 right, -1 left. In the frame of the figure."""
    if not tris[k.lod]:
        return
    z, y = np.asarray(to, float), -np.asarray(palm, float)
    z = z / np.linalg.norm(z)
    y = y - z * (y @ z)
    y /= np.linalg.norm(y)
    T = np.eye(4)
    T[:3, :3] = np.column_stack([np.cross(y, z) * side, y, z])
    T[:3, 3] = wrist
    old, k.M = k.M, k.M @ T
    hand_clay(curl).put(k, tris)
    k.M = old


def leg(c, hip, knee, ankle, foot=0.0, boots=False):
    """Trousers and shoe; foot: degrees by which the toes turn towards +x."""
    a = np.asarray(ankle, float)
    f = math.radians(foot)
    d, q = np.array([math.sin(f), -math.cos(f), 0]), np.array([math.cos(f), math.sin(f), 0])
    c.add(path([hip, knee], (0.092, 0.064)), 0.02)
    if boots:
        c.add(path([knee, np.asarray(knee) * 0.62 + a * 0.38 + (0, 0.022, 0), a], (0.063, 0.061, 0.046)), 0.02)
        c.add(path([np.asarray(knee) * 0.86 + a * 0.14, np.asarray(knee) * 0.76 + a * 0.24], (0.067, 0.064)), 0.003)
    else:
        c.add(path([knee, np.asarray(knee) * 0.5 + a * 0.5 + (0, 0.012, 0), a + (0, 0.005, -0.01)], (0.063, 0.062, 0.060)), 0.012)
        lo, hi = np.minimum(knee, a) - 0.08, np.maximum(knee, a) + 0.08
        c.push(lo, hi, lambda x, y, z: 0.0045 * np.sin(75 * z + 40 * (y - a[1])) * (smooth(a[2] + 0.17, a[2] + 0.02, z) + 0.8 * smooth(0.09, 0.02, np.abs(z - knee[2]))))
    c.add(path([a + d * -0.035 + (0, 0, -0.035), a + d * 0.075 + (0, 0, -0.042), a + d * 0.155 + (0, 0, -0.052)], (0.040, 0.041, 0.027)), 0.012)
    s = a[2] - 0.08
    c.add(path([a + d * -0.045 + (0, 0, s - a[2] + 0.010), a + d * 0.06 + q * 0.004 + (0, 0, s - a[2] + 0.008), a + d * 0.165 + (0, 0, s - a[2] + 0.008)], (0.034, 0.040, 0.030)), 0.004)


def sleeve(c, shoulder, elbow, wrist, r=(0.068, 0.056, 0.045), cuff=True):
    S, E, W = (np.asarray(p, float) for p in (shoulder, elbow, wrist))
    m, u = (S + E) / 2, (W - E) / np.linalg.norm(W - E)
    wr = lambda x, y, z: 0.0055 * np.sin(70 * ((x - E[0]) * u[0] + (y - E[1]) * u[1] + (z - E[2]) * u[2]) + 26 * (x + y - z)) * np.clip(1.25 - np.sqrt((x - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2) / 0.20, 0, 1)
    c.add(path([S, m, E], (r[0], (r[0] + r[1]) / 2, r[1])), 0.02, wr)
    c.add(path([E, (E + W) / 2, W], (r[1], (r[1] + r[2]) / 2 + 0.002, r[2])), 0.008, wr)
    if cuff:
        c.add(path([W - u * 0.055, W + u * 0.002], (r[2] + 0.007, r[2] + 0.009)), 0.003)
        c.add(path([W, W + u * 0.018], (0.034, 0.033)), 0.002)


def frogs(c, rows, w=0.10):
    """Cords and knots of a Hungarian dress coat."""
    for z in rows:
        for s in (-1, 1):
            q = w * (0.75 + 0.8 * (z - 1.05))
            for dz in (-0.0075, 0.0075):
                c.stamp([(s * 0.006, z + dz - 0.0042), (s * q, z + dz + 0.010 - 0.0042), (s * q, z + dz + 0.010 + 0.0042), (s * 0.006, z + dz + 0.0042)], 0.009, soft=0.003)
            c.dots([(s * q, z + 0.010), (s * 0.014, z)], 0.011, 0.012)
    c.dots([(0, z) for z in rows], 0.007, 0.010)


BODY = ((-0.62, -0.62, -0.01), (0.62, 0.50, 1.60))                 # room for one figure
TORSO = [((0, 0.0, 1.30), (0.175, 0.118, 0.215)), ((0, -0.012, 1.09), (0.160, 0.122, 0.150)), ((0, 0.0, 0.95), (0.165, 0.125, 0.12))]


def torso(c, belly=0.0):
    for p, r in TORSO:
        c.add(ell(p, (r[0], r[1] + (belly if p[2] == 1.09 else belly * 0.4), r[2])), 0.03)
    c.add(path([(-0.160, 0.012, 1.432), (-0.07, 0.020, 1.472), (0.07, 0.020, 1.472), (0.160, 0.012, 1.432)], (0.066, 0.066, 0.066, 0.066)), 0.035)


def coat_front(c, top=1.44, w0=0.05):
    """Waistcoat with buttons and the edges and lapels of an open coat."""
    for s in (-1, 1):
        side = lambda pts: [(s * a, b) for a, b in pts]
        c.stamp(side([(w0, 0.90), (w0 * 0.8, 1.10), (w0 + 0.045, 1.30), (w0 + 0.03, top), (0.30, top), (0.30, 0.90)]), 0.018, y1=0.0)
        c.stamp(side([(w0 * 0.7, 1.07), (w0 + 0.045, 1.30), (0.062, top), (0.112, top - 0.005), (0.138, 1.375), (0.112, 1.362), (0.132, 1.335), (w0 + 0.030, 1.17)]), 0.019, y1=0.03, soft=0.005)
        c.stamp(side([(0.0, 1.31), (0.034, top - 0.01), (0.052, top), (0.062, top - 0.005), (0.030, 1.30), (0.0, 1.20)]), 0.006, y1=0.0)
    c.dots([(0.002, 1.24 - 0.055 * i) for i in range(6)], 0.009, 0.008)


def collar(c, r=0.080, z=1.495):
    c.add(cloth([(z - 0.02, 0, 0.022, r + 0.014, r + 0.004), (z + 0.055, 0, 0.026, r, r - 0.008)], thick=0.014, open_=lambda x, y, q: np.where(y < 0.02, np.abs(x) - 0.014 - 0.6 * (q - z + 0.02), 1.0)), 0.008)


def tie(c, z=1.455, y=-0.075):
    c.add(ell((0, y - 0.004, z), (0.014, 0.013, 0.014)), 0.003)
    for s in (-1, 1):
        c.add(ell((s * 0.034, y + 0.002, z), (0.028, 0.010, 0.017), 0, 0, s * 14), 0.004)


@sculpted
def standing_clay():
    """Statesman of the 19th century: open frock coat, waistcoat, a cloak that has slipped from the right shoulder; right hand at the lapel, left with a roll of paper."""
    c = Clay(*BODY, 0.011)
    leg(c, (-0.085, 0.0, 0.90), (-0.098, -0.020, 0.50), (-0.108, 0.030, 0.08), -14)
    leg(c, (0.085, 0.0, 0.90), (0.118, -0.085, 0.50), (0.150, -0.075, 0.08), 26)
    torso(c)
    skirt = pleats(13, 4, lambda z: 0.040 * smooth(1.02, 0.45, z), 1.5)
    gap = lambda x, y, z: np.where(y < 0.05, np.abs(x - 0.02) - 0.035 - 0.17 * smooth(1.05, 0.4, z), 1.0)
    c.add(cloth([(0.46, 0.01, 0.015, 0.250, 0.195), (0.70, 0.005, 0.010, 0.215, 0.165), (0.92, 0, 0.0, 0.185, 0.143), (1.08, 0, 0, 0.166, 0.128)], skirt, thick=0.026, open_=gap), 0.014)
    coat_front(c)
    sleeve(c, (-0.200, 0.012, 1.425), (-0.285, 0.030, 1.150), (-0.130, -0.165, 1.215))
    sleeve(c, (0.200, 0.012, 1.425), (0.262, 0.030, 1.135), (0.235, -0.100, 0.900))
    c.add(path([(0.205, -0.27, 0.835), (0.20, 0.03, 0.775)], 0.021), 0.003)
    # cloak: over the left shoulder, down the back to the calves, gathered under the right arm
    back = pleats(15, 9, lambda z: 0.020 + 0.034 * smooth(1.35, 0.5, z), 1.2)
    away = lambda x, y, z: np.minimum(y - 0.030 + 0.25 * x + 0.10 * smooth(0.9, 0.3, z), 1.0)
    c.add(cloth([(0.27, 0.02, 0.055, 0.330, 0.250), (0.70, 0.02, 0.045, 0.300, 0.215), (1.10, 0.02, 0.035, 0.268, 0.175), (1.36, 0.02, 0.03, 0.245, 0.150), (1.49, 0.02, 0.03, 0.150, 0.110)], back, thick=0.034, open_=away), 0.012)
    c.add(path([(0.05, -0.075, 1.475), (0.15, -0.075, 1.460), (0.245, -0.045, 1.33), (0.275, -0.030, 1.10), (0.290, -0.030, 0.80), (0.305, -0.02, 0.45)], (0.022, 0.036, 0.038, 0.034, 0.032, 0.030)), 0.02,
          lambda x, y, z: 0.007 * np.sin(120 * x + 90 * y + 6 * z))
    collar(c)
    tie(c)
    return c.mesh()


@sculpted
def robe_clay():
    """Our Lady of a baroque column: gown with deep folds, a wide mantle drawn across, veil, hands laid together, one foot on the moon."""
    c = Clay(BODY[0], (0.62, 0.50, 1.90), 0.0115)
    gown = pleats(17, 21, lambda z: 0.012 + 0.036 * smooth(1.15, 0.25, z), 2.5)
    c.add(cloth([(0.0, 0.02, 0.01, 0.285, 0.225), (0.10, 0.02, 0.01, 0.235, 0.190), (0.45, 0.025, 0.0, 0.195, 0.165), (0.85, 0.01, 0.0, 0.180, 0.142), (1.12, 0, 0, 0.145, 0.108), (1.25, 0, 0, 0.158, 0.118), (1.40, 0, 0.01, 0.150, 0.095), (1.47, 0, 0.015, 0.075, 0.066)], gown), 0.02)
    c.add(path([(0.10, -0.05, 0.92), (0.115, -0.135, 0.52)], (0.085, 0.066)), 0.05, lambda x, y, z: 0.008 * np.sin(55 * x + 12 * z))          # bent knee under the cloth
    for s in (-1, 1):
        c.add(ell((s * 0.068, -0.082, 1.275), (0.056, 0.050, 0.055)), 0.03)
    c.add(path([(-0.150, 0.012, 1.405), (0, 0.022, 1.43), (0.150, 0.012, 1.405)], (0.052, 0.058, 0.052)), 0.035)
    c.add(path([(-0.15, -0.055, 1.115), (0, -0.112, 1.11), (0.15, -0.055, 1.115)], 0.014), 0.006)                                          # girdle
    # mantle: from both shoulders, open in front, its left side drawn over to the right hip
    m = pleats(16, 33, lambda z: 0.014 + 0.040 * smooth(1.3, 0.4, z), 2.0)
    gap = lambda x, y, z: np.where(y < -0.065, np.abs(x + 0.10 * smooth(1.0, 0.75, z) * smooth(0.35, 0.6, z)) - 0.085 - 0.10 * smooth(0.95, 0.2, z) + 0.05 * smooth(1.25, 1.42, z), 1.0)
    c.add(cloth([(0.10, 0.0, 0.04, 0.345, 0.265), (0.45, 0.0, 0.03, 0.315, 0.235), (0.85, 0, 0.02, 0.292, 0.205), (1.15, 0, 0.01, 0.262, 0.172), (1.35, 0, 0.015, 0.218, 0.140), (1.47, 0, 0.02, 0.115, 0.095)], m, open_=gap), 0.012)
    drape = lambda x, y, z: 0.008 * np.sin(80 * (z + 0.42 * x) + 1.5 * np.sin(9 * x))
    c.add(path([(0.255, -0.09, 1.02), (0.12, -0.185, 0.93), (-0.03, -0.190, 0.87), (-0.19, -0.135, 0.86)], (0.050, 0.062, 0.062, 0.045)), 0.04, drape)
    c.add(path([(0, 0.0, 1.43), (0, -0.004, 1.565)], (0.105, 0.070)), 0.02)                                                                  # cloth round the neck
    sleeve(c, (-0.185, 0.0, 1.385), (-0.270, -0.055, 1.135), (-0.060, -0.205, 1.215), (0.066, 0.068, 0.056), False)
    sleeve(c, (0.185, 0.0, 1.385), (0.270, -0.055, 1.135), (0.060, -0.205, 1.215), (0.066, 0.068, 0.056), False)
    for s in (-1, 1):                                              # hands laid together
        c.add(path([(s * 0.040, -0.215, 1.225), (s * 0.014, -0.235, 1.285), (s * 0.010, -0.232, 1.345), (s * 0.007, -0.222, 1.395)], (0.026, 0.021, 0.017, 0.010)), 0.005)
    # veil: open round the face, falls on the shoulders
    v = pleats(9, 5, lambda z: 0.007 + 0.010 * smooth(1.6, 1.35, z), 1.0)
    face = lambda x, y, z: np.where(y < -0.03, np.sqrt((x / 0.073) ** 2 + ((z - 1.655) / 0.118) ** 2) - 1.0, 1.0) * 0.07
    c2 = [(1.33, 0, 0.035, 0.205, 0.150), (1.45, 0, 0.030, 0.150, 0.118), (1.56, 0, 0.020, 0.105, 0.105), (1.68, 0, 0.016, 0.100, 0.118), (1.77, 0, 0.020, 0.084, 0.100), (1.835, 0, 0.022, 0.030, 0.040)]
    c.add(cloth(c2, v, open_=lambda x, y, z: np.minimum(face(x, y, z), np.where((y < -0.045) & (z < 1.60), np.abs(x) - 0.045 - 0.3 * (1.60 - z), 1.0))), 0.010)
    c.add(ell((0.12, -0.225, 0.045), (0.045, 0.075, 0.032), 12), 0.01)
    return c.mesh()


@sculpted
def seated_clay():
    """Writer in an armchair, coat hanging over the seat, a book on his knee, one hand with a pen. The seat is 0.46 high."""
    c = Clay((-0.50, -0.78, -0.01), (0.50, 0.46, 1.18), 0.011)
    up = lambda p: (p[0], p[1], p[2] - 0.43)
    for p, r in TORSO:
        c.add(ell(up(p), r), 0.03)
    c.add(path([(-0.155, 0.012, 1.015), (0, 0.022, 1.045), (0.155, 0.012, 1.015)], (0.066, 0.068, 0.066)), 0.035)
    for s, ankle, foot in ((-1, (-0.135, -0.42, 0.08), -12), (1, (0.150, -0.56, 0.08), 16)):
        knee = (s * 0.125, -0.45, 0.545)
        c.add(path([(s * 0.095, -0.02, 0.54), knee], (0.098, 0.070)), 0.02, lambda x, y, z: 0.005 * np.sin(60 * y + 20 * x))
        leg(c, np.array(knee) + (0, 0.02, 0), knee, ankle, foot)
    skirt = pleats(12, 14, lambda z: 0.028 * smooth(0.55, 0.25, z), 1.0)
    c.add(cloth([(0.17, 0, -0.03, 0.270, 0.260), (0.40, 0, -0.02, 0.245, 0.235), (0.56, 0, -0.01, 0.200, 0.180), (0.68, 0, 0, 0.170, 0.130)], skirt, thick=0.030, open_=lambda x, y, z: np.where(y < -0.02, np.abs(x) - 0.205, 1.0)), 0.014)
    c.push((-0.4, -0.5, 0.45), (0.4, 0.4, 0.70), lambda x, y, z: 0.005 * np.sin(60 * z + 30 * x + 20 * y))
    shift = lambda poly: [(a, b - 0.43) for a, b in poly]
    for s in (-1, 1):
        side = lambda pts: shift([(s * a, b) for a, b in pts])
        c.stamp(side([(0.05, 0.98), (0.04, 1.10), (0.095, 1.30), (0.08, 1.44), (0.30, 1.44), (0.30, 0.98)]), 0.011, y1=0.0)
        c.stamp(side([(0.035, 1.07), (0.095, 1.30), (0.062, 1.44), (0.112, 1.435), (0.138, 1.375), (0.112, 1.362), (0.132, 1.335), (0.080, 1.17)]), 0.013, y1=0.03, soft=0.006)
    c.dots(shift([(0.002, 1.24 - 0.05 * i) for i in range(5)]), 0.009, 0.008)
    sleeve(c, (-0.200, 0.012, 0.995), (-0.290, -0.02, 0.720), (-0.165, -0.265, 0.665))
    sleeve(c, (0.200, 0.012, 0.995), (0.300, -0.02, 0.715), (0.255, -0.275, 0.690))
    c.add(slab((-0.075, -0.385, 0.640), (0.085, 0.115, 0.012), 0.004, 12, -8, 10), 0.003)
    c.add(slab((-0.075, -0.385, 0.652), (0.078, 0.108, 0.008), 0.004, 12, -8, 4), 0.002)
    collar(c, z=1.065)
    tie(c, 1.025)
    return c.mesh()


@sculpted
def heroic_clay():
    """Young man of 1848: Hungarian coat with cords, boots, right arm raised to an oath, a scroll in the left hand, the cloak thrown back."""
    c = Clay((-0.62, -0.55, -0.01), (0.50, 0.50, 1.95), 0.0112)
    leg(c, (-0.085, 0.0, 0.90), (-0.112, -0.060, 0.50), (-0.125, -0.030, 0.08), -20, True)
    leg(c, (0.085, 0.0, 0.90), (0.135, -0.040, 0.50), (0.175, 0.100, 0.08), 30, True)
    torso(c)
    skirt = pleats(14, 8, lambda z: 0.022 * smooth(1.02, 0.72, z), 1.0)
    c.add(cloth([(0.66, 0.0, 0.01, 0.232, 0.185), (0.86, 0, 0.0, 0.195, 0.152), (1.06, 0, 0, 0.158, 0.120)], skirt, thick=0.03, open_=lambda x, y, z: np.where(y < 0, np.abs(x) - 0.008 - 0.16 * (1.0 - z), 1.0)), 0.014)
    c.add(path([(-0.150, -0.045, 1.055), (-0.07, -0.118, 1.05), (0.07, -0.118, 1.05), (0.150, -0.045, 1.055), (0.12, 0.09, 1.06), (-0.12, 0.09, 1.06), (-0.150, -0.045, 1.055)], 0.020), 0.006, lambda x, y, z: 0.004 * np.sin(260 * z))   # sash
    frogs(c, [1.12 + 0.052 * i for i in range(7)])
    c.add(path([(-0.16, 0.012, 1.42), (-0.215, 0.0, 1.475)], (0.070, 0.066)), 0.03)
    sleeve(c, (-0.200, 0.005, 1.455), (-0.375, -0.055, 1.600), (-0.420, -0.150, 1.840), (0.068, 0.057, 0.046))
    sleeve(c, (0.200, 0.012, 1.425), (0.290, 0.050, 1.150), (0.245, -0.150, 1.060))
    c.add(path([(0.205, -0.255, 0.93), (0.205, -0.240, 1.21)], 0.024), 0.003)
    # cloak: fastened at the neck, blown to his left
    b = pleats(15, 12, lambda z: 0.018 + 0.045 * smooth(1.35, 0.5, z), 2.0)
    away = lambda x, y, z: y - 0.065 + 0.10 * smooth(1.2, 0.4, z) * np.where(x > 0, -1, 0.4)
    c.add(cloth([(0.20, 0.10, 0.17, 0.360, 0.250), (0.60, 0.07, 0.12, 0.320, 0.215), (1.05, 0.03, 0.06, 0.262, 0.165), (1.34, 0.0, 0.03, 0.225, 0.135), (1.49, 0, 0.03, 0.120, 0.095)], b, thick=0.036, open_=away), 0.012)
    c.add(path([(-0.09, -0.065, 1.475), (0.0, -0.100, 1.452), (0.09, -0.065, 1.475)], 0.011), 0.004)
    collar(c)
    return c.mesh()


@sculpted
def walker_clay():
    """Stout gentleman in an overcoat, hands behind his back, for a pavement."""
    c = Clay((-0.40, -0.45, -0.01), (0.40, 0.42, 1.60), 0.011)
    leg(c, (-0.085, 0.0, 0.90), (-0.095, -0.03, 0.50), (-0.105, -0.045, 0.08), -12)
    leg(c, (0.085, 0.0, 0.90), (0.098, 0.0, 0.50), (0.115, 0.07, 0.08), 14)
    torso(c, 0.045)
    skirt = pleats(10, 6, lambda z: 0.022 * smooth(1.0, 0.45, z), 1.0)
    c.add(cloth([(0.36, 0, 0.01, 0.238, 0.205), (0.70, 0, 0.0, 0.215, 0.188), (0.95, 0, -0.01, 0.198, 0.180), (1.10, 0, -0.01, 0.176, 0.168)], skirt, thick=0.03, open_=lambda x, y, z: np.where(y < 0, np.abs(x - 0.03) - 0.004 - 0.09 * smooth(0.75, 0.4, z), 1.0)), 0.014)
    for s in (-1, 1):
        side = lambda pts: [(s * a, b) for a, b in pts]
        c.stamp(side([(0.010, 1.20), (0.080, 1.36), (0.055, 1.44), (0.115, 1.435), (0.145, 1.375), (0.115, 1.36), (0.135, 1.33), (0.075, 1.17)]), 0.014, y1=0.03, soft=0.006)
        c.stamp(side([(0.115, 0.86), (0.19, 0.88), (0.19, 0.91), (0.115, 0.89)]), 0.010, y1=0.0)
    c.stamp([(0.026, 0.40), (0.030, 1.20), (0.036, 1.20), (0.034, 0.40)], -0.010, y1=0.0, soft=0.003)
    c.dots([(0.062, 1.10), (0.062, 0.96), (0.062, 0.82), (-0.045, 1.10), (-0.045, 0.96), (-0.045, 0.82)], 0.012, 0.009)
    for s in (-1, 1):
        sleeve(c, (s * 0.205, 0.020, 1.425), (s * 0.295, 0.120, 1.150), (s * 0.060, 0.235, 0.985))
    c.add(path([(-0.055, 0.235, 0.975), (0.045, 0.255, 0.955)], (0.034, 0.036)), 0.01)
    collar(c)
    tie(c, 1.452, -0.078)
    return c.mesh()


@sculpted
def bust_clay():
    """Man of about 1880 in a coat with wide lapels, waistcoat, collar and bow; cut off below the chest. Without the head. Origin: middle of the lower edge."""
    c = Clay((-0.29, -0.20, -0.02), (0.29, 0.21, 0.40), 0.0045)
    c.add(ell((0, 0.02, 0.13), (0.180, 0.112, 0.19)))
    c.add(path([(-0.175, 0.035, 0.248), (0, 0.045, 0.302), (0.175, 0.035, 0.248)], (0.066, 0.070, 0.066)), 0.04)
    for s in (-1, 1):
        c.add(path([(s * 0.190, 0.03, 0.240), (s * 0.230, 0.02, 0.06)], (0.068, 0.062)), 0.03)
        c.add(ell((s * 0.075, -0.045, 0.165), (0.085, 0.055, 0.085)), 0.03)
    folds = lambda x, y, z: 0.006 * np.sin(70 * (z + 0.9 * np.abs(x)) + 3 * np.sin(20 * x)) * smooth(0.12, 0.18, np.abs(x)) + 0.003 * np.sin(48 * (z - 0.5 * np.abs(x)) + 1) * smooth(0.05, 0.12, np.abs(x)) * smooth(0.02, -0.05, y)
    c.push((-0.29, -0.2, 0), (0.29, 0.21, 0.31), folds)
    for s in (-1, 1):
        side = lambda pts: [(s * a, b) for a, b in pts]
        c.stamp(side([(0.022, -0.02), (0.045, 0.10), (0.085, 0.215), (0.105, 0.31), (0.28, 0.31), (0.28, -0.02)]), 0.011, y1=0.0, soft=0.003)
        c.stamp(side([(0.030, 0.02), (0.050, 0.11), (0.082, 0.225), (0.074, 0.315), (0.120, 0.300), (0.144, 0.225), (0.114, 0.212), (0.134, 0.186), (0.085, 0.085)]), 0.014, y1=0.03, soft=0.003)
        c.stamp(side([(0.0, 0.03), (0.034, 0.12), (0.066, 0.225), (0.052, 0.232), (0.014, 0.140), (0.0, 0.115)]), 0.006, y1=0.0, soft=0.003)
    c.dots([(0.0, 0.10), (0.0, 0.055), (0.0, 0.012)], 0.010, 0.008)
    c.add(path([(0, 0.03, 0.25), (0, 0.035, 0.40)], (0.060, 0.058)), 0.012)
    c.add(cloth([(0.285, 0, 0.032, 0.086, 0.078), (0.325, 0, 0.034, 0.076, 0.070), (0.372, 0, 0.032, 0.070, 0.066)], thick=0.012, open_=lambda x, y, z: np.where(y < 0, np.abs(x) - 0.012 - 0.6 * np.maximum(z - 0.32, 0), 1.0)), 0.004)
    c.add(path([(-0.100, -0.01, 0.300), (-0.088, 0.035, 0.322), (-0.055, 0.090, 0.338), (0, 0.108, 0.345), (0.055, 0.090, 0.338), (0.088, 0.035, 0.322), (0.100, -0.01, 0.300)], (0.012, 0.018, 0.020, 0.020, 0.020, 0.018, 0.012)), 0.008)
    c.add(ell((0, -0.058, 0.296), (0.013, 0.013, 0.014)), 0.003)
    for s in (-1, 1):
        c.add(ell((s * 0.036, -0.056, 0.296), (0.030, 0.010, 0.019), 0, 0, s * 14), 0.003)
    lo, hi = c.lo, np.array([a[-1] for a in c.ax])                 # lower edge: a curve that rises to the cut arms
    c.cut((lo, hi, lambda x, y, z: z - 0.004 - 0.075 * smooth(0.08, 0.25, np.abs(x)) + 0 * y), 0.004)
    c.cut((lo, hi, lambda x, y, z: 0.238 + 0.12 * (z - 0.05) - np.abs(x) + 0 * y), 0.004)
    return c.mesh()


@sculpted
def corpus_clay():
    """Christ on the cross, 1.0 high from the feet to the head, arms 0.95 wide; the wood is at y = 0.06."""
    c = Clay((-0.62, -0.17, -0.02), (0.62, 0.12, 1.20), 0.010)
    c.add(ell((0, 0, 0.80), (0.098, 0.062, 0.13)))
    c.add(ell((0.01, 0.0, 0.63), (0.080, 0.056, 0.10)), 0.03)
    c.add(ell((0.02, 0.0, 0.52), (0.092, 0.066, 0.075)), 0.02, lambda x, y, z: 0.007 * np.sin(100 * z + 60 * x))                             # loincloth
    c.add(path([(0.09, -0.02, 0.53), (0.125, 0.0, 0.42)], (0.030, 0.018)), 0.01)
    for s in (-1, 1):
        c.add(path([(s * 0.10, 0.0, 0.905), (s * 0.30, 0.025, 1.00), (s * 0.52, 0.04, 1.085), (s * 0.585, 0.035, 1.105)], (0.040, 0.030, 0.021, 0.020)), 0.015)
        c.add(path([(0.02 + s * 0.045, 0, 0.48), (0.03 + s * 0.035, -0.060, 0.27), (0.01 + s * 0.012, 0.015, 0.055), (0.01 + s * 0.012, -0.045, 0.0)], (0.052, 0.037, 0.024, 0.021)), 0.012)
    c.add(path([(0, -0.01, 0.92), (-0.02, -0.045, 0.99)], 0.032), 0.012)
    c.add(ell((-0.03, -0.060, 1.045), (0.050, 0.060, 0.070), 0, 18, 14), 0.01)
    c.add(ell((-0.034, -0.088, 0.985), (0.030, 0.028, 0.040)), 0.01)
    c.add(path([(0.02, -0.02, 1.07), (0.03, -0.012, 0.98)], (0.036, 0.026)), 0.01)
    return c.mesh()


@sculpted
def nymph_clay():
    """River as a seated woman, a cloth round her hips and knees, one arm on a jar. The seat, 0.46 high, belongs to her."""
    c = Clay((-0.46, -0.72, -0.01), (0.56, 0.36, 1.14), 0.0115)
    c.add(slab((0, 0.06, 0.22), (0.27, 0.25, 0.23), 0.04))
    c.add(ell((0, 0.02, 0.57), (0.185, 0.150, 0.140)), 0.03)
    c.add(ell((0, 0.0, 0.74), (0.125, 0.090, 0.130)), 0.04)
    c.add(ell((0, 0.0, 0.89), (0.140, 0.095, 0.140)), 0.04)
    c.add(path([(-0.130, 0.012, 1.000), (0, 0.020, 1.020), (0.130, 0.012, 1.000)], (0.050, 0.052, 0.050)), 0.03)
    for s in (-1, 1):
        c.add(ell((s * 0.066, -0.072, 0.885), (0.055, 0.052, 0.055)), 0.02)
    folds = lambda x, y, z: 0.011 * np.abs(np.sin(24 * x + 6 * z + 3 * y)) * smooth(0.60, 0.40, z) + 0.006 * np.sin(38 * y + 16 * x) * smooth(-0.05, -0.2, y)
    c.add(path([(-0.09, 0.0, 0.56), (-0.115, -0.43, 0.545), (-0.105, -0.40, 0.09)], (0.125, 0.092, 0.105)), 0.03, folds)
    c.add(path([(0.09, 0.0, 0.56), (0.130, -0.45, 0.525), (0.170, -0.53, 0.09)], (0.125, 0.092, 0.095)), 0.03, folds)
    c.add(path([(0.02, -0.38, 0.47), (0.03, -0.42, 0.06)], (0.095, 0.125)), 0.05, folds)
    c.add(path([(-0.18, -0.02, 0.62), (0.0, -0.17, 0.655), (0.17, -0.10, 0.665), (0.24, 0.08, 0.64)], 0.045), 0.02, lambda x, y, z: 0.007 * np.sin(120 * z + 40 * x))
    for x, y in ((-0.10, -0.55), (0.18, -0.66)):
        c.add(path([(x, y + 0.10, 0.045), (x, y, 0.030)], (0.042, 0.030)), 0.02)
    c.add(path([(-0.165, 0.005, 0.985), (-0.255, -0.02, 0.765), (-0.155, -0.235, 0.655), (-0.115, -0.315, 0.650)], (0.047, 0.038, 0.029, 0.030)), 0.015)
    c.add(path([(0.165, 0.005, 0.985), (0.315, 0.02, 0.800), (0.390, -0.140, 0.800), (0.400, -0.205, 0.775)], (0.047, 0.038, 0.029, 0.030)), 0.015)
    c.add(cloth([(0.0, 0.40, -0.10, 0.080, 0.080), (0.20, 0.40, -0.10, 0.130, 0.130), (0.42, 0.40, -0.10, 0.140, 0.140), (0.60, 0.40, -0.10, 0.075, 0.075), (0.70, 0.40, -0.10, 0.070, 0.070), (0.75, 0.40, -0.10, 0.098, 0.098)]), 0.006)
    c.add(path([(0, 0.02, 1.02), (0, 0.012, 1.10)], 0.048), 0.02)
    return c.mesh()


@sculpted
def river_clay():
    """The Danube as an old man: bare, a cloth round the hips that falls behind him, a staff in his left hand."""
    c = Clay(BODY[0], (0.62, 0.50, 1.95), 0.0115)
    for s, hip, knee, ankle in ((-1, (-0.085, 0, 0.90), (-0.105, -0.015, 0.50), (-0.115, 0.035, 0.08)), (1, (0.085, 0, 0.90), (0.130, -0.105, 0.51), (0.160, -0.060, 0.08))):
        k, a = np.array(knee), np.array(ankle)
        c.add(path([hip, (np.array(hip) + k) / 2 + (s * 0.012, -0.012, 0), k], (0.095, 0.088, 0.058)), 0.02)
        c.add(path([k, k * 0.65 + a * 0.35 + (s * 0.006, 0.030, 0), a], (0.056, 0.062, 0.036)), 0.015)
        c.add(path([a + (0, 0.02, -0.04), a + (s * 0.03, -0.10, -0.045), a + (s * 0.05, -0.17, -0.055)], (0.036, 0.040, 0.026)), 0.012)
    c.add(ell((0, 0, 1.31), (0.185, 0.118, 0.190)))
    c.add(ell((0, 0, 1.08), (0.150, 0.105, 0.150)), 0.05)
    c.add(ell((0, 0, 0.95), (0.165, 0.120, 0.110)), 0.04)
    for s in (-1, 1):
        c.add(ell((s * 0.080, -0.075, 1.345), (0.085, 0.050, 0.062)), 0.015)
        c.add(ell((s * 0.185, 0.005, 1.425), (0.075, 0.070, 0.080)), 0.03)
        for z in (1.05, 1.13, 1.21):
            c.add(ell((s * 0.034, -0.092, z), (0.032, 0.018, 0.034)), 0.012)
    c.add(path([(-0.150, 0.015, 1.450), (0, 0.025, 1.485), (0.150, 0.015, 1.450)], (0.058, 0.066, 0.058)), 0.03)
    c.add(path([(-0.195, 0.0, 1.41), (-0.360, 0.055, 1.200), (-0.200, -0.030, 1.000)], (0.066, 0.052, 0.038)), 0.02)
    c.add(ell((-0.185, -0.045, 0.985), (0.045, 0.035, 0.050)), 0.02)
    c.add(path([(0.195, 0.0, 1.41), (0.330, -0.040, 1.210), (0.360, -0.230, 1.330)], (0.066, 0.052, 0.038)), 0.02)
    c.add(ell((0.362, -0.260, 1.350), (0.040, 0.045, 0.048)), 0.015)
    c.add(path([(0.270, -0.170, 0.02), (0.397, -0.295, 1.86)], (0.020, 0.018)), 0.004)
    c.add(ell((0.398, -0.297, 1.88), (0.045, 0.045, 0.055)), 0.01)
    tw = lambda x, y, z: 0.010 * np.sin(95 * (z + 0.5 * x) + 20 * y)
    c.add(path([(-0.175, -0.03, 1.00), (-0.06, -0.135, 0.93), (0.10, -0.130, 0.90), (0.19, -0.02, 0.96), (0.10, 0.12, 1.00), (-0.10, 0.12, 1.02), (-0.175, -0.03, 1.00)], 0.050), 0.02, tw)
    back = pleats(11, 3, lambda z: 0.036, 1.5)
    c.add(cloth([(0.05, 0.06, 0.10, 0.270, 0.170), (0.50, 0.05, 0.07, 0.235, 0.150), (0.96, 0.0, 0.03, 0.180, 0.120)], back, open_=lambda x, y, z: y - 0.015 + 0.20 * x), 0.02)
    c.add(ell((0, 0.05, 0.02), (0.36, 0.32, 0.07)), 0.03)
    return c.mesh()


@sculpted
def turul_clay():
    """The bird of the Hungarian legends with raised wings and a sword in its claws, 1.0 high."""
    c = Clay((-0.95, -0.32, -0.02), (0.95, 0.36, 1.02), 0.014)
    feather = lambda f, a: (lambda x, y, z: a * np.sin(f * z + 22 * np.abs(x)))
    c.add(ell((0, 0.02, 0.42), (0.125, 0.135, 0.22), 0, 12), 0.02, feather(60, 0.007))
    c.add(path([(0, -0.02, 0.58), (0, -0.09, 0.72)], (0.090, 0.060)), 0.04, feather(70, 0.005))
    c.add(ell((0, -0.115, 0.745), (0.052, 0.070, 0.050)), 0.01)
    c.add(path([(0, -0.165, 0.745), (0, -0.205, 0.735), (0, -0.215, 0.700)], (0.026, 0.017, 0.006)), 0.005)
    c.add(path([(0, 0.10, 0.28), (0, 0.24, 0.05)], (0.075, 0.105)), 0.03, feather(50, 0.006))
    for s in (-1, 1):
        c.add(path([(s * 0.06, -0.02, 0.28), (s * 0.075, -0.05, 0.12), (s * 0.075, -0.07, 0.03)], (0.062, 0.040, 0.024)), 0.02)
        for d in (-0.05, 0, 0.05):
            c.add(path([(s * 0.075, -0.07, 0.035), (s * 0.075 + d, -0.15, 0.02)], (0.018, 0.011)), 0.005)
        c.add(path([(s * 0.08, 0.02, 0.56), (s * 0.30, 0.06, 0.76), (s * 0.52, 0.08, 0.90)], (0.062, 0.058, 0.040)), 0.02)
        for i in range(8):
            t = i / 7
            a = np.array([s * (0.18 + 0.37 * t), 0.07 + 0.012 * (i % 2), 0.66 + 0.24 * t])
            b = np.array([s * (0.24 + 0.64 * t), 0.13 + 0.012 * (i % 2), 0.24 + 0.60 * t])
            c.add(path([a, (a + b) / 2 + (0, 0.01, 0), b], (0.050, 0.044, 0.020)), 0.006)
    c.add(path([(-0.40, -0.10, 0.035), (0.46, -0.10, 0.035)], (0.014, 0.018)), 0.003)
    return c.mesh()


@sculpted
def rider_clay():
    """Rider on a walking horse; hooves on z = 0, 2.75 high."""
    c = Clay((-0.62, -1.62, -0.02), (0.62, 1.36, 2.52), 0.021)
    c.add(ell((0, 0.12, 1.27), (0.27, 0.60, 0.285)))
    c.add(ell((0, -0.45, 1.33), (0.235, 0.30, 0.325)), 0.06)
    c.add(ell((0, 0.66, 1.34), (0.265, 0.34, 0.315)), 0.06)
    for s in (-1, 1):
        c.add(ell((s * 0.13, 0.70, 1.28), (0.145, 0.28, 0.29)), 0.05)
        c.add(ell((s * 0.10, -0.55, 1.22), (0.135, 0.20, 0.25)), 0.05)
    c.add(path([(0, -0.55, 1.42), (0, -0.82, 1.72), (0, -1.02, 1.98)], (0.225, 0.165, 0.115)), 0.05)
    c.add(path([(0, -1.03, 2.02), (0, -1.20, 1.88), (0, -1.38, 1.62), (0, -1.43, 1.55)], (0.112, 0.095, 0.066, 0.058)), 0.03)
    c.add(ell((0, -1.10, 1.86), (0.070, 0.12, 0.13), 0, 30), 0.03)
    for s in (-1, 1):
        c.add(path([(s * 0.055, -0.99, 2.10), (s * 0.065, -1.02, 2.23)], (0.034, 0.010)), 0.01)
        c.cut(ell((s * 0.052, -1.475, 1.585), (0.012, 0.016, 0.012)), 0.008)
        c.add(ell((s * 0.082, -1.155, 1.955), (0.022, 0.028, 0.022)), 0.012)
    mane = lambda x, y, z: 0.020 * np.sin(38 * (z + 0.6 * y) + 5 * np.sin(9 * z))
    c.add(path([(0.02, -0.98, 2.13), (0.055, -0.84, 1.98), (0.085, -0.66, 1.74), (0.08, -0.46, 1.56)], (0.045, 0.080, 0.095, 0.06)), 0.03, mane)
    c.add(path([(0, 0.95, 1.50), (0, 1.10, 1.44), (0, 1.17, 1.10), (0, 1.14, 0.62)], (0.055, 0.075, 0.105, 0.045)), 0.03, mane)
    # legs: near fore lifted, off fore standing, hind legs in step
    c.add(path([(-0.15, -0.55, 1.12), (-0.16, -0.86, 0.94), (-0.16, -0.80, 0.62), (-0.16, -0.70, 0.50)], (0.115, 0.075, 0.048, 0.055)), 0.04)
    c.add(path([(-0.16, -0.70, 0.50), (-0.16, -0.67, 0.42)], (0.055, 0.074)), 0.02)
    c.add(path([(0.15, -0.50, 1.12), (0.155, -0.50, 0.66), (0.155, -0.50, 0.60), (0.155, -0.50, 0.22), (0.155, -0.55, 0.10)], (0.115, 0.072, 0.068, 0.046, 0.055)), 0.04)
    c.add(path([(0.155, -0.56, 0.09), (0.155, -0.58, 0.02)], (0.062, 0.080)), 0.02)
    for s, ys, hoof in ((-1, (0.62, 0.92, 0.80), 0.70), (1, (0.74, 1.14, 1.10), 1.02)):
        c.add(path([(s * 0.16, ys[0], 1.14), (s * 0.165, ys[0] - 0.02, 0.92), (s * 0.165, ys[1], 0.62), (s * 0.165, ys[2], 0.22), (s * 0.165, hoof, 0.09)], (0.170, 0.115, 0.070, 0.048, 0.055)), 0.04)
        c.add(path([(s * 0.165, hoof, 0.09), (s * 0.165, hoof - 0.03, 0.02)], (0.062, 0.080)), 0.02)
    # saddle cloth and rider
    c.add(cloth([(1.02, 0, 0.20, 0.325, 0.36), (1.35, 0, 0.16, 0.310, 0.33), (1.60, 0, 0.12, 0.16, 0.28)], lambda t, z: 0.008 * np.sin(9 * t), thick=0.05, open_=lambda x, y, z: np.where(np.abs(y - 0.18) < 0.33, 1.0, -0.05)), 0.02)
    for p, r in TORSO:
        c.add(ell((p[0], p[1] + 0.10, p[2] + 0.72), (r[0] * 1.08, r[1] * 1.12, r[2] * 1.05)), 0.03)
    c.add(path([(-0.165, 0.11, 2.20), (0, 0.12, 2.24), (0.165, 0.11, 2.20)], 0.074), 0.035)
    for s in (-1, 1):
        c.add(path([(s * 0.12, 0.06, 1.62), (s * 0.31, -0.20, 1.34), (s * 0.335, -0.06, 0.88), (s * 0.335, -0.05, 0.82)], (0.115, 0.085, 0.060, 0.058)), 0.02)
        c.add(path([(s * 0.335, -0.02, 0.79), (s * 0.345, -0.20, 0.78)], (0.050, 0.038)), 0.01)
        c.add(path([(s * 0.322, -0.17, 1.25), (s * 0.326, -0.16, 1.19)], (0.092, 0.088)), 0.01)
    b = pleats(13, 17, lambda z: 0.020 + 0.040 * smooth(2.1, 1.5, z), 1.0)
    c.add(cloth([(1.30, 0, 0.42, 0.36, 0.34), (1.60, 0, 0.34, 0.33, 0.29), (1.90, 0, 0.20, 0.28, 0.21), (2.14, 0, 0.13, 0.235, 0.14), (2.25, 0, 0.12, 0.12, 0.10)], b, thick=0.05, open_=lambda x, y, z: y - 0.15 + 0 * x - 0.10 * smooth(1.9, 1.4, z)), 0.02)
    sleeve(c, (0.215, 0.10, 2.16), (0.330, 0.04, 1.90), (0.120, -0.22, 1.80), (0.076, 0.064, 0.054))
    c.add(ell((0.10, -0.27, 1.80), (0.045, 0.055, 0.045)), 0.01)
    sleeve(c, (-0.215, 0.10, 2.16), (-0.390, -0.04, 1.98), (-0.420, -0.32, 2.12), (0.076, 0.064, 0.054))
    c.add(ell((-0.422, -0.38, 2.15), (0.045, 0.060, 0.045)), 0.01)
    c.add(path([(-0.422, -0.36, 2.10), (-0.422, -0.42, 2.22), (-0.42, -0.52, 2.50)], (0.022, 0.022, 0.012)), 0.005)
    c.add(path([(0.10, -0.29, 1.80), (0.08, -0.80, 1.62), (0.07, -1.30, 1.60)], 0.014), 0.004)
    return c.mesh()


@sculpted
def lion_clay():
    """Lying lion, 1.7 long, 1.0 high, head turned a little to his right."""
    c = Clay((-0.50, -1.02, -0.01), (0.55, 0.98, 1.08), 0.016)
    c.add(ell((0, 0.22, 0.34), (0.225, 0.56, 0.25)))
    c.add(ell((0, -0.28, 0.46), (0.235, 0.28, 0.33)), 0.06)
    c.add(ell((0, 0.62, 0.30), (0.255, 0.27, 0.27)), 0.05)
    curls = lambda x, y, z: 0.020 * np.sin(26 * x + 6 * np.sin(8 * z)) * np.sin(24 * z + 12 * y)
    c.add(ell((-0.02, -0.38, 0.68), (0.250, 0.220, 0.290)), 0.04, curls)
    c.add(ell((-0.03, -0.50, 0.50), (0.18, 0.17, 0.20)), 0.04, curls)
    for s in (-1, 1):
        c.add(path([(s * 0.19, -0.26, 0.30), (s * 0.20, -0.44, 0.11), (s * 0.19, -0.80, 0.075)], (0.125, 0.082, 0.066)), 0.03)
        c.add(ell((s * 0.19, -0.86, 0.070), (0.082, 0.100, 0.068)), 0.02)
        for d in (-0.040, 0.0, 0.040):
            c.cut(path([(s * 0.19 + d + 0.018, -0.975, 0.03), (s * 0.19 + d + 0.014, -0.900, 0.125)], 0.006), 0.010)
        c.add(ell((s * 0.235, 0.56, 0.24), (0.110, 0.240, 0.215)), 0.04)
        c.add(path([(s * 0.29, 0.66, 0.09), (s * 0.31, 0.26, 0.065)], (0.085, 0.062)), 0.02)
    c.add(path([(0.05, 0.88, 0.22), (0.26, 0.90, 0.07), (0.44, 0.60, 0.045), (0.46, 0.30, 0.045)], (0.045, 0.034, 0.030, 0.030)), 0.02)
    c.add(ell((0.46, 0.22, 0.050), (0.050, 0.100, 0.046)), 0.01)
    return c.mesh()


@sculpted
def lion_head_clay():
    """Head with the mane, looks to -y; the origin is the middle of the skull."""
    c = Clay((-0.33, -0.36, -0.36), (0.33, 0.26, 0.36), 0.0105)
    rays = lambda x, y, z: 0.030 * np.abs(np.sin(6.5 * np.arctan2(x, z + 0.02) + 1.2 * np.sin(20 * y))) + 0.010 * np.sin(55 * y + 20 * z)
    c.add(ell((0, 0.07, -0.02), (0.235, 0.150, 0.265)), 0.02, rays)
    c.add(ell((0, -0.02, 0.02), (0.150, 0.150, 0.155)), 0.02)
    c.add(ell((0, -0.10, 0.075), (0.105, 0.080, 0.075)), 0.04)                                       # brow
    c.add(path([(0, -0.13, 0.055), (0, -0.245, -0.035)], (0.048, 0.050)), 0.03)                      # bridge of the nose
    c.add(ell((0, -0.280, -0.040), (0.046, 0.026, 0.026)), 0.012)
    c.add(ell((0, -0.17, -0.145), (0.062, 0.085, 0.045)), 0.02)                                      # lower jaw with its tuft
    c.add(ell((0, -0.205, -0.195), (0.035, 0.035, 0.050)), 0.02)
    for s in (-1, 1):
        c.add(ell((s * 0.046, -0.225, -0.085), (0.058, 0.066, 0.052)), 0.012)
        c.add(ell((s * 0.095, -0.10, -0.055), (0.060, 0.080, 0.075)), 0.03)
        c.add(path([(s * 0.020, -0.165, 0.090), (s * 0.060, -0.168, 0.098), (s * 0.105, -0.125, 0.070)], (0.020, 0.026, 0.016)), 0.015)
        c.cut(ell((s * 0.068, -0.195, 0.045), (0.034, 0.045, 0.024), 0, 0, s * -12), 0.010)
        c.add(ell((s * 0.066, -0.150, 0.044), 0.024 * np.ones(3)), 0.004)
        c.cut(ell((s * 0.022, -0.306, -0.046), (0.011, 0.014, 0.009)), 0.005)
        c.add(ell((s * 0.165, 0.0, 0.185), (0.055, 0.032, 0.055), s * 25), 0.012)
        c.cut(ell((s * 0.165, -0.040, 0.185), (0.030, 0.022, 0.030), s * 25), 0.010)
        c.cut(path([(0.0, -0.300, -0.112), (s * 0.050, -0.275, -0.128), (s * 0.105, -0.190, -0.108)], (0.007, 0.010, 0.006)), 0.008)
    c.cut(path([(0, -0.310, -0.062), (0, -0.300, -0.112)], 0.006), 0.006)
    return c.mesh()


@sculpted
def boulder_clay():
    c = Clay((-0.80, -0.50, -0.16), (0.80, 0.50, 1.26), 0.030)
    c.add(ell((0, 0.02, 0.45), (0.62, 0.36, 0.70)))
    c.add(ell((0.16, 0.0, 0.70), (0.40, 0.30, 0.48), 0, 0, 14), 0.10)
    c.add(ell((-0.30, 0.02, 0.18), (0.40, 0.34, 0.40)), 0.08)
    for i, (n, d) in enumerate((((-0.25, -1, 0.10), 0.27), ((0.7, -0.6, 0.35), 0.62), ((-0.9, -0.2, 0.5), 0.70), ((0.3, 0.2, 1.0), 1.12), ((0.8, 0.8, 0.1), 0.55), ((-0.5, 0.8, 0.4), 0.52))):
        u = np.array(n) / np.linalg.norm(n)
        c.cut((c.lo, np.array([a[-1] for a in c.ax]), lambda x, y, z, u=u, d=d: d - (x * u[0] + y * u[1] + z * u[2])), 0.03)
    c.push(c.lo, np.array([a[-1] for a in c.ax]), lambda x, y, z: 0.012 * np.sin(9 * x + 7 * z + 2 * np.sin(6 * y)) + 0.008 * np.sin(17 * z - 13 * x + 11 * y))
    return c.mesh()


# ---- figures from afar -------------------------------------------------------------------------------------------------------------------
# A surface with thin parts falls to pieces when it is simplified to fifty triangles, so the last level is drawn by hand.

def shell(k, rings, n=5, axis=2):
    """Closed skin over ellipses, each (x, y, z, radius across, radius deep): level ones for axis 2, upright ones for axis 1 (from front to back)."""
    a = 2 * math.pi * (np.arange(n) + 0.5) / n
    V, N = [], []
    for x, y, z, ru, rv in rings:
        c, s, o = np.cos(a), np.sin(a), np.zeros(n)
        m = np.column_stack([c / ru, s / rv])
        m /= np.linalg.norm(m, axis=1)[:, None]
        V.append(np.array([x, y, z]) + (np.column_stack([ru * c, rv * s, o]) if axis == 2 else np.column_stack([ru * c, o, rv * s])))
        N.append(np.column_stack([m, o]) if axis == 2 else np.column_stack([m[:, 0], o, m[:, 1]]))
    I, J = np.arange(n), (np.arange(n) + 1) % n
    F = [np.concatenate([np.column_stack([q + I, q + J, q + n + J]), np.column_stack([q + I, q + n + J, q + n + I])]) for q in range(0, n * (len(rings) - 1), n)]
    e = n * (len(rings) - 1)
    F += [np.array([(0, i + 1, i) for i in range(1, n - 1)]), np.array([(e, e + i, e + i + 1) for i in range(1, n - 1)])]
    V, F = np.concatenate(V), np.concatenate(F)
    p = V[F]
    if np.einsum("ij,ij->i", p[:, 0] - V.mean(0), np.cross(p[:, 1] - V.mean(0), p[:, 2] - V.mean(0))).sum() < 0:
        F = F[:, ::-1]
    k.mesh(V, F, np.column_stack([V[:, 0] + V[:, 1], V[:, 2]]), np.concatenate(N))


HEAD = lambda x, y, z: [(x, y, z - 0.11, 0.055, 0.060), (x, y - 0.01, z + 0.03, 0.080, 0.098), (x, y + 0.01, z + 0.17, 0.050, 0.062)]       # around the origin of head_clay


def far_standing(k):
    shell(k, [(0.02, 0, 0, 0.13, 0.11), (0.02, 0.02, 0.32, 0.20, 0.16)], 4)
    shell(k, [(0.02, 0.05, 0.27, 0.32, 0.24), (0.0, 0.01, 1.12, 0.27, 0.17), (0, 0.01, 1.40, 0.24, 0.13), (0, 0.01, 1.56, 0.07, 0.07)])
    shell(k, HEAD(0, 0, 1.655), 4)


def far_robe(k):
    shell(k, [(0, 0.03, 0, 0.30, 0.24), (0, 0.02, 0.50, 0.32, 0.23), (0, -0.02, 1.13, 0.28, 0.20), (0, 0.01, 1.38, 0.20, 0.13), (0, 0.02, 1.54, 0.10, 0.11), (0, 0.01, 1.70, 0.10, 0.12), (0, 0.02, 1.835, 0.04, 0.05)])


def far_heroic(k):
    far_standing(k)
    shell(k, [(-0.42, -0.15, 2.03, 0.030, 0.030), (-0.40, -0.11, 1.70, 0.055, 0.055), (-0.17, 0.0, 1.40, 0.085, 0.085)], 3)


def far_seated(k):
    k.box(0.58, 0.60, 0.40, 0, 0.06, 0.02)
    k.box(0.56, 0.08, 1.00, 0, 0.36, 0.02)
    k.box(0.40, 0.55, 0.20, 0, -0.24, 0.42, bottom=True)
    k.box(0.40, 0.16, 0.44, 0, -0.47, 0)
    shell(k, [(0, 0, 0.55, 0.24, 0.17), (0, 0, 0.90, 0.26, 0.14), (0, 0.01, 1.02, 0.18, 0.11), (0, 0.01, 1.13, 0.07, 0.07)])
    shell(k, HEAD(0, 0, 1.225), 4)


def far_small(k):
    shell(k, [(0, 0, 0, 0.14, 0.13), (0, 0, 0.36, 0.19, 0.17)], 4)
    shell(k, [(0, 0.01, 0.34, 0.24, 0.20), (0, 0.05, 1.05, 0.25, 0.22), (0, 0.01, 1.40, 0.23, 0.12), (0, 0.01, 1.52, 0.08, 0.08)])
    shell(k, [(0, 0, 1.55, 0.055, 0.060), (0, -0.01, 1.71, 0.11, 0.13), (0, 0, 1.82, 0.085, 0.095)], 5)


def far_bust(k):
    shell(k, [(0, 0.02, 0, 0.14, 0.08), (0, 0.02, 0.10, 0.24, 0.13), (0, 0.03, 0.25, 0.21, 0.10), (0, 0.03, 0.40, 0.065, 0.07)], 6)
    shell(k, HEAD(0, 0, 0.495), 6)


def far_rider(k):
    shell(k, [(0, -0.78, 1.30, 0.13, 0.20), (0, -0.45, 1.32, 0.24, 0.32), (0, 0.25, 1.27, 0.27, 0.28), (0, 0.72, 1.33, 0.27, 0.31), (0, 0.98, 1.32, 0.13, 0.17)], 6, 1)
    shell(k, [(0, -0.55, 1.35, 0.16, 0.28), (0, -0.84, 1.76, 0.12, 0.18), (0, -1.0, 2.14, 0.07, 0.12)], 4)
    shell(k, [(0, -1.41, 1.55, 0.055, 0.07), (0, -1.05, 2.02, 0.10, 0.12)], 4)
    shell(k, [(0, 1.15, 0.65, 0.05, 0.05), (0, 1.02, 1.45, 0.08, 0.10)], 3)
    for a, b in (((0.155, -0.54, 0), (0.15, -0.50, 1.2)), ((-0.16, -0.67, 0.40), (-0.16, -0.86, 0.92)), ((-0.16, -0.88, 0.86), (-0.15, -0.55, 1.2)), ((-0.165, 0.68, 0), (-0.165, 0.90, 0.62)), ((-0.165, 0.90, 0.58), (-0.16, 0.66, 1.2)),
                 ((0.165, 1.00, 0), (0.165, 1.12, 0.62)), ((0.165, 1.12, 0.58), (0.16, 0.74, 1.2))):
        shell(k, [(*a, 0.055, 0.060), (*b, 0.085 if b[2] < 1 else 0.13, 0.085 if b[2] < 1 else 0.15)], 3)
    shell(k, [(0, 0, 0.80, 0.37, 0.08), (0, 0.15, 1.45, 0.36, 0.30), (0, 0.13, 1.90, 0.28, 0.18), (0, 0.10, 2.15, 0.24, 0.13), (0, 0.10, 2.28, 0.07, 0.08)])
    shell(k, [(0, 0.085, 2.32, 0.06, 0.07), (0, 0.075, 2.46, 0.09, 0.10), (0, 0.095, 2.67, 0.11, 0.12)], 5)
    shell(k, [(-0.42, -0.36, 2.10, 0.05, 0.06), (-0.42, -0.52, 2.50, 0.02, 0.02)], 3)
    shell(k, [(-0.40, -0.20, 1.97, 0.06, 0.18), (-0.24, 0.08, 2.18, 0.08, 0.08)], 3)


def far_lion(k):
    shell(k, [(0, -0.58, 0.42, 0.15, 0.22), (0, -0.30, 0.46, 0.24, 0.33), (0, 0.22, 0.33, 0.22, 0.25), (0, 0.62, 0.30, 0.28, 0.28), (0, 0.90, 0.22, 0.12, 0.17)], 6, 1)
    shell(k, [(-0.02, -0.42, 0.48, 0.17, 0.17), (-0.02, -0.44, 0.78, 0.26, 0.20), (-0.02, -0.42, 1.06, 0.13, 0.12)], 6)
    shell(k, [(-0.08, -0.76, 0.75, 0.07, 0.08), (-0.05, -0.55, 0.80, 0.13, 0.15)], 4, 1)
    for s in (-1, 1):
        k.box(0.16, 0.86, 0.15, s * 0.19, -0.50, 0)


def far_turul(k):
    shell(k, [(0, 0.04, 0, 0.13, 0.09), (0, 0.0, 0.42, 0.14, 0.13), (0, -0.02, 0.68, 0.09, 0.09), (0, -0.08, 0.86, 0.04, 0.07)], 4)
    for s in (-1, 1):
        for side in (1, -1):
            w = [(s * 0.08, 0.04, 0.70), (s * 0.12, 0.12, 0.30), (s * 0.55, 0.13, 0.50), (s * 0.88, 0.13, 0.84), (s * 0.50, 0.07, 0.94)]
            k.face(w[::side])


# ---- letters -----------------------------------------------------------------------------------------------------------------------------

# Capitals as strokes on a field 4 wide and 6 high: "xy xy xy; xy xy" are two lines through these points
GLYPHS = {
    "A": "00 26 40; 12 32", "B": "00 06 26 35 34 23 32 31 20 00; 03 23", "C": "45 36 16 05 01 10 30 41", "D": "00 06 26 44 42 20 00", "E": "36 06 00 30; 03 23", "F": "36 06 00; 03 23", "G": "45 36 16 05 01 10 30 41 43 23",
    "H": "00 06; 40 46; 03 43", "I": "00 06", "J": "26 21 10 01", "K": "00 06; 36 03 40", "L": "06 00 30", "M": "00 06 22 46 40", "N": "00 06 40 46", "O": "10 01 05 16 36 45 41 30 10", "P": "00 06 26 35 34 23 03",
    "R": "00 06 26 35 34 23 03; 13 30", "S": "35 26 16 05 04 13 23 32 31 20 10 01", "T": "06 46; 26 20", "U": "06 01 10 30 41 46", "V": "06 20 46", "Z": "06 46 00 40",
    "0": "10 01 05 16 26 35 31 20 10", "1": "04 26 20", "2": "05 16 26 35 34 00 30", "3": "05 16 26 35 34 23 32 31 20 10 01", "4": "20 26 02 32", "5": "36 06 03 23 32 31 20 10 01", "6": "35 26 16 05 01 10 20 31 32 23 03",
    "7": "06 36 10", "8": "13 04 05 16 26 35 34 23 13 02 01 10 20 31 32 23", "9": "33 13 04 05 16 26 35 31 20 10 01", "-": "03 23", ".": "00 01", "*": "21 25; 03 43; 11 35; 15 31",
}
MARKS = {"Á": ("A", "'"), "É": ("E", "'"), "Í": ("I", "'"), "Ó": ("O", "'"), "Ö": ("O", ":"), "Ő": ("O", '"'), "Ú": ("U", "'"), "Ü": ("U", ":"), "Ű": ("U", '"')}


def strokes(k, S, x, z, y, u, bold=0.13):
    """Strokes [((x, z), (x, z)), ...] in sixths of a letter as thin flat bars on a face at y that looks to -y; u: size of a sixth."""
    a, b = (np.array([q[i] for q in S], float) for i in (0, 1))
    d = (b - a) / np.linalg.norm(b - a, axis=1)[:, None]
    n, e = np.column_stack([-d[:, 1], d[:, 0]]) * bold * 3, d * bold * 2
    v = np.stack([a - e - n, b + e - n, b + e + n, a - e + n], 1).reshape(-1, 2) * u
    q = np.arange(len(S))[:, None] * 4
    k.mesh(np.column_stack([v[:, 0] + x, np.full(len(v), y), v[:, 1] + z]), np.concatenate([q + (0, 1, 2), q + (0, 2, 3)]))


def write(k, text, h, x=0, z=0, y=0, bold=0.13):
    """A line of capitals h high, centred on x, foot at z, on a face at y that looks to -y."""
    S, cur = [], 0.0
    for ch in text:
        if ch == " ":
            cur += 3.2
            continue
        g, mark = MARKS.get(ch, (ch, ""))
        P = [[(int(p[0]) + cur, int(p[1])) for p in line.split()] for line in GLYPHS[g].split(";")]
        S += [(a, b) for line in P for a, b in zip(line[:-1], line[1:])]
        right = max(p[0] for line in P for p in line)
        m = (cur + right) / 2
        for dx in {"'": (0,), ":": (-0.9, 0.9), '"': (-0.8, 0.8), "": ()}[mark]:
            S.append(((m + dx - (0.0 if mark == ":" else 0.3), 7.1), (m + dx + (0.0 if mark == ":" else 0.5), 7.5 if mark == ":" else 8.1)))
        cur = right + 1.7
    strokes(k, S, x - (cur - 1.7) * h / 12, z, y, h / 6, bold)


SCRAPS = ("00 06", "00 06 26", "06 00 20", "00 16", "06 20 36", "00 06; 03 23", "10 16; 06 26", "00 06 20 26")


def lines(k, w, h, rows, x=0, z=0, y=0, seed=1, plain=False):
    """Text that nobody can read: rows of letter-like strokes in groups like words. h: height of a letter; plain: one stroke for each letter."""
    g = np.random.default_rng(seed)
    with k.nocollide():
        for i in range(rows):
            cur, wide, left, S = 0.0, w * g.uniform(0.7, 1.0) / h * 6, g.integers(3, 9), []
            while cur < wide:
                for line in SCRAPS[g.choice((0, 0, 3)) if plain else g.integers(len(SCRAPS))].split(";"):
                    P = [(int(p[0]) + cur, int(p[1])) for p in line.split()]
                    S += zip(P[:-1], P[1:])
                cur, left = cur + (2.6 if plain else 4.2), left - 1
                if not left:
                    cur, left = cur + 3, g.integers(3, 9)
            strokes(k, S, x - wide * h / 12, z - i * h * 2.1, y, h / 6, 0.15)


# ---- monuments ---------------------------------------------------------------------------------------------------------------------------

def bronze(k, color="#4b4a3d"):
    k.material("bronze", color, rough=0.48, metal=0.55, vary=0.17)


def block(k, w, d, h, z=0, top=0.03, x=0, y=0, bottom=False):
    """Block of stone with a chamfer along the upper edge."""
    if k.lod or top <= 0:
        return k.box(w, d, h, x, y, z, bottom)
    k.box(w, d, h - top, x, y, z, bottom, top=False)
    r = [(-w / 2 + x, -d / 2 + y), (w / 2 + x, -d / 2 + y), (w / 2 + x, d / 2 + y), (-w / 2 + x, d / 2 + y)]
    t = [(-w / 2 + top + x, -d / 2 + top + y), (w / 2 - top + x, -d / 2 + top + y), (w / 2 - top + x, d / 2 - top + y), (-w / 2 + top + x, d / 2 - top + y)]
    for i in range(4):
        j = (i + 1) % 4
        k.face([(*r[i], z + h - top), (*r[j], z + h - top), (*t[j], z + h), (*t[i], z + h)])
    k.flat(t, z + h)


def around(w, d, z, kind="ledge", x=0, y=0):
    """The four upper edges of a block, for skating."""
    c = [(-w / 2 + x, -d / 2 + y, z), (w / 2 + x, -d / 2 + y, z), (w / 2 + x, d / 2 + y, z), (-w / 2 + x, d / 2 + y, z)]
    return [[list(c[i]), list(c[(i + 1) % 4]), kind] for i in range(4)]


def circle(r, z, n=20, kind="ledge"):
    p = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    return [[[round(q, 3) for q in p[i]], [round(q, 3) for q in p[(i + 1) % n]], kind] for i in range(n)]


def plinth(k, h, w=0.92, d=0.92, step=1.7, kind="classic"):
    """Pedestal: a step to sit on, a foot, the die and a cornice; h is the height of the upper face. Material "stone", letters in "letters"."""
    if k.lod == 2:
        k.box(step, step, 0.36)
        k.box(w * 1.05, d * 1.05, h - 0.36, z=0.36)
        return
    block(k, step, step, 0.36, top=0.025)
    if kind == "classic":
        z0, z1, a, b = 0.36, h - 0.20, w / 2, d / 2
        k.sweep([(0.13, 0), (0.13, 0.10), (0.10, 0.13), (0.035, 0.18), (0.0, 0.22)] if k.lod == 0 else [(0.13, 0), (0.13, 0.12), (0, 0.22)], [(-a, -b), (a, -b), (a, b), (-a, b)], True, z0)
        k.frustum([(-a, -b), (a, -b), (a, b), (-a, b)], z1 - z0 - 0.22, 0.95, z0 + 0.22, top=False)
        a, b = a * 0.95, b * 0.95
        prof = [(0, 0), (0.02, 0.02), (0.03, 0.05), (0.085, 0.085), (0.095, 0.10), (0.095, 0.155), (0.07, 0.175), (-0.02, 0.20)] if k.lod == 0 else [(0, 0), (0.09, 0.09), (0.09, 0.16), (-0.02, 0.20)]
        k.sweep(prof, [(-a, -b), (a, -b), (a, b), (-a, b)], True, z1)
        k.flat([(-a + 0.02, -b + 0.02), (a - 0.02, -b + 0.02), (a - 0.02, b - 0.02), (-a + 0.02, b - 0.02)], h)
    else:                                                          # plain blocks of the 1950s and later
        block(k, w * 1.12, d * 1.12, 0.16, 0.36, 0.02)
        block(k, w, d, h - 0.52, 0.52, 0.015)


def inscription(k, y, z, text, h, rows=0, w=0.5, seed=1):
    """Words that fit any monument, and below them `rows` of small text that nobody can read. The names of the persons stand in the data of the city, not on the shared model."""
    if k.lod == 0:
        with k.use("letters"):
            write(k, text, h, 0, z, y - 0.003)
            if rows:
                lines(k, w, h * 0.55, rows, 0, z - h * 1.7, y - 0.003, seed, True)


def statue_standing(k):
    bronze(k)
    k.material("stone", "#b9b2a4", rough=0.82, vary=0.13)
    k.material("letters", "#5d5648", rough=0.6)
    with k.use("stone"):
        plinth(k, 2.0)
        if k.lod < 2:
            inscription(k, -0.447, 1.30, "EMLÉKÉRE", 0.060)
            inscription(k, -0.449, 1.12, "ÁLLÍTTATTA A FŐVÁROS", 0.030, 3)
    with k.use("bronze"):
        k.box(0.74, 0.70, 0.06, z=2.0)
        with k.at(0, 0, 2.055, scale=1.19):
            if k.lod == 2:
                far_standing(k)
            standing_clay().look(((0, -0.10, 1.30), 0.9, 0.24)).put(k, (2250, 480, 0))
            hand(k, (-0.115, -0.178, 1.221), (1.0, -0.05, 0.28), (0.1, 1, 0.1), 1, 26)
            hand(k, (0.233, -0.108, 0.885), (-0.03, -0.18, -1), (-1, 0.1, 0), -1, 48)
            with k.at(0.0, -0.004, 1.658, yaw=-14, pitch=-4):
                head_clay("writer").look(FACE).put(k, (900, 170, 0))


def statue_robe(k):
    k.material("limestone", "#c3bba9", rough=0.88, vary=0.17)
    k.material("stone", "#bab2a1", rough=0.86, vary=0.14)
    k.material("letters", "#7a705d", rough=0.7)
    with k.use("stone"):
        plinth(k, 2.0, 0.84, 0.84, 1.6)
        inscription(k, -0.409, 1.34, "IMÁDKOZZ ÉRETTÜNK", 0.032, 4, 0.46, 3)
    with k.use("limestone"):
        k.cylinder(0.40, 0.08, z=2.0, n=12)
        with k.at(0, 0, 2.075, scale=1.17):
            if k.lod == 2:
                far_robe(k)
            robe_clay().put(k, (2500, 520, 0))
            with k.at(0.0, -0.006, 1.668, yaw=8, pitch=-14, roll=5):
                head_clay("woman").look(FACE).put(k, (700, 120, 0))


def statue_seated(k):
    bronze(k, "#46463c")
    k.material("stone", "#a49c90", rough=0.62, vary=0.10)
    k.material("letters", "#cdb67a", rough=0.45, metal=0.5)
    with k.use("stone"):
        plinth(k, 1.5, 1.10, 1.30, 1.95, "plain")
        if k.lod < 2:
            inscription(k, -0.65, 0.96, "A HÁLÁS UTÓKOR", 0.062)
    with k.use("bronze"), k.at(0, 0.18, 1.5, scale=1.22):
        k.box(0.86, 1.00, 0.04, 0, -0.16)
        with k.at(0, 0, 0.035):
            if k.lod < 2:                                          # armchair
                k.box(0.60, 0.54, 0.07, 0, 0.04, 0.37, bottom=True)
                with k.at(0, 0.30, 0.40, pitch=8):
                    k.box(0.56, 0.05, 0.62, 0, 0, 0)
                    k.box(0.62, 0.07, 0.07, 0, 0, 0.60, bottom=True)
                for s in (-1, 1):
                    k.tube([(s * 0.30, -0.20, 0.0), (s * 0.29, -0.22, 0.20), (s * 0.30, -0.20, 0.44), (s * 0.31, -0.24, 0.62)], (0.030, 0.022, 0.030, 0.026), 6)
                    k.tube([(s * 0.29, 0.36, 0.0), (s * 0.28, 0.30, 0.40)], 0.028, 6)
                    k.tube([(s * 0.31, -0.30, 0.625), (s * 0.315, -0.10, 0.645), (s * 0.29, 0.32, 0.66)], (0.036, 0.026, 0.024), 6)
            if k.lod == 2:
                far_seated(k)
            seated_clay().look(((0, -0.10, 0.86), 0.9, 0.24)).put(k, (1950, 480, 0))
            hand(k, (-0.158, -0.280, 0.665), (0.35, -1, -0.12), (0.2, 0, -1), 1, 24)
            hand(k, (0.252, -0.290, 0.690), (-0.10, -1, -0.30), (0, 0.2, -1), -1, 38)
            with k.at(0.0, -0.012, 1.228, yaw=10, pitch=-9):
                head_clay("bearded").look(FACE).put(k, (900, 170, 0))


def statue_heroic(k):
    bronze(k, "#586a5f")
    k.material("stone", "#b5ab9d", rough=0.75, vary=0.12)
    k.material("letters", "#5b5447", rough=0.6)
    with k.use("stone"):
        plinth(k, 2.0, 0.96, 0.96, 1.8)
        inscription(k, -0.467, 1.28, "A HAZÁÉRT", 0.078)
    with k.use("bronze"):
        k.box(0.80, 0.80, 0.07, z=2.0)
        with k.at(0, 0, 2.065, scale=1.19):
            if k.lod == 2:
                far_heroic(k)
            heroic_clay().look(((0, -0.10, 1.25), 0.7, 0.24)).put(k, (2250, 500, 0))
            hand(k, (-0.422, -0.156, 1.855), (-0.05, -0.12, 1), (0.15, -1, 0), 1, 8)
            hand(k, (0.242, -0.162, 1.056), (-0.10, -1, -0.10), (-1, 0, 0.1), -1, 48)
            with k.at(0.0, -0.006, 1.660, yaw=-16, pitch=5):
                head_clay("young").look(FACE).put(k, (800, 160, 0))


def statue_small(k):
    bronze(k, "#54503f")
    with k.use("bronze"), k.at(scale=1.02):
        if k.lod == 2:
            far_small(k)
        walker_clay().put(k, (2300, 500, 0))
        with k.at(0.0, 0.0, 1.655, yaw=-10, pitch=4):
            head_clay("hat").look(FACE).put(k, (900, 180, 0))


def bust(k):
    bronze(k, "#4a493d")
    k.material("stone", "#c6bfae", rough=0.85, vary=0.13)
    k.material("letters", "#5b5344", rough=0.6, vary=0.05)
    with k.use("stone"):
        if k.lod == 2:
            k.box(0.52, 0.48, 1.42)
        else:
            block(k, 0.82, 0.74, 0.14, top=0.015)
            k.frustum([(-0.255, -0.235), (0.255, -0.235), (0.255, 0.235), (-0.255, 0.235)], 1.18, 0.92, 0.14, top=False)
            block(k, 0.56, 0.52, 0.10, 1.32, 0.012, bottom=True)
            inscription(k, -0.224, 1.09, "EMLÉKÉRE", 0.038, 2, 0.28, 2)
    with k.use("bronze"), k.at(0, 0, 1.415, scale=1.28):
        if k.lod == 2:
            far_bust(k)
        bust_clay().look(((0, -0.09, 0.24), 0.7, 0.13)).put(k, (1500, 300, 0))
        with k.at(0, 0.002, 0.492, yaw=-7, pitch=1):
            head_clay("writer", 0.0036).look(FACE).put(k, (1750, 340, 0))


def equestrian(k):
    bronze(k, "#55655a")
    k.material("stone", "#aaa396", rough=0.80, pattern="ashlar", size=(1.1, 0.62), line=0.012, vary=0.08)
    k.material("letters", "#cdb67a", rough=0.45, metal=0.5)
    with k.use("stone"):
        if k.lod == 2:
            k.box(2.9, 4.6, 0.36)
            k.box(1.75, 3.45, 2.2, z=0.36)
        else:
            block(k, 3.3, 5.0, 0.18, top=0.02)
            block(k, 2.8, 4.5, 0.18, 0.18, 0.02)
            a, b = 0.85, 1.70
            k.sweep([(0.16, 0), (0.16, 0.14), (0.05, 0.24), (0, 0.30)], [(-a, -b), (a, -b), (a, b), (-a, b)], True, 0.36)
            k.prism([(-a, -b), (a, -b), (a, b), (-a, b)], 0.66, 2.36, top=False)
            k.sweep([(0, 0), (0.04, 0.05), (0.13, 0.12), (0.13, 0.20), (-0.02, 0.24)], [(-a, -b), (a, -b), (a, b), (-a, b)], True, 2.36)
            k.flat([(-a + 0.02, -b + 0.02), (a - 0.02, -b + 0.02), (a - 0.02, b - 0.02), (-a + 0.02, b - 0.02)], 2.60)
            inscription(k, -1.70, 1.62, "A HÁLÁS NEMZET", 0.12)
    with k.use("bronze"):
        k.box(1.30, 3.10, 0.08, 0, 0.05, 2.60)
        with k.at(0, 0.10, 2.67, scale=1.20):
            if k.lod == 2:
                far_rider(k)
            rider_clay().put(k, (4200, 1000, 0))
            with k.at(0.0, 0.085, 2.435, yaw=-8, scale=1.06):
                head_clay("hussar").look(FACE).put(k, (700, 150, 0))


def animal(k):
    k.material("limestone", "#bfb6a4", rough=0.85, vary=0.16)
    k.material("stone", "#aaa294", rough=0.85, vary=0.12)
    with k.use("stone"):
        block(k, 0.86, 1.70, 0.42, top=0.02)
    with k.use("limestone"), k.at(0, 0.02, 0.41, scale=0.80):
        if k.lod == 2:
            far_lion(k)
        lion_clay().put(k, (1500, 340, 0))
        with k.at(-0.02, -0.47, 0.80, yaw=-14, pitch=-4, scale=1.02):
            lion_head_clay().look(((0, -0.20, 0), 0.7, 0.16)).put(k, (1500, 260, 0))


def memorial(k):
    bronze(k, "#4b4d40")
    k.material("stone", "#bdb4a2", rough=0.84, pattern="ashlar", size=(0.95, 0.42), line=0.010, vary=0.07)
    k.material("marble", "#69645d", rough=0.5, vary=0.08)
    k.material("letters", "#c9b06e", rough=0.42, metal=0.5)
    k.material("leaves", "#34452f", rough=0.7, vary=0.2)
    k.material("red", "#8f3a35", rough=0.7)
    k.material("white", "#dcd9d0", rough=0.7)
    k.material("green", "#3f6147", rough=0.7)
    with k.use("stone"):
        if k.lod == 2:
            k.box(3.6, 1.6, 0.16)
            k.box(2.5, 0.6, 1.85, 0, 0.2, 0.16)
        else:
            block(k, 3.8, 2.0, 0.16, top=0.02)
            block(k, 3.2, 1.35, 0.16, 0.16, 0.02, y=0.15)
            block(k, 1.40, 0.62, 1.70, 0.32, 0.04, y=0.2)
            for s in (-1, 1):
                block(k, 0.72, 0.50, 1.18, 0.32, 0.03, x=s * 1.06, y=0.2)
                block(k, 0.82, 0.60, 0.09, 1.50, 0.02, x=s * 1.06, y=0.2, bottom=True)
            block(k, 1.54, 0.76, 0.12, 2.02, 0.03, y=0.2, bottom=True)
    if k.lod < 2:
        with k.use("marble"), k.at(0, -0.11, 0.72):
            k.box(1.10, 0.03, 1.14, 0, -0.015, 0, bottom=True)
        with k.use("letters"), k.nocollide():
            write(k, "HŐSEINKNEK", 0.095, 0, 1.68, -0.142)
            if k.lod == 0:
                write(k, "A HÁLÁS UTÓKOR", 0.055, 0, 1.55, -0.142)
                for x, s in ((-0.26, 1), (0.26, 2)):
                    lines(k, 0.42, 0.027, 8, x, 1.31, -0.142, s, True)
        wreath(k, 0, -0.62, 0.62, 0.27, lean=20)
    with k.use("bronze"), k.at(0, 0.22, 2.14, scale=0.88):
        if k.lod == 2:
            far_turul(k)
        turul_clay().put(k, (2000, 460, 0))


def wreath(k, x, y, z, r, lean=8, ribbon=True):
    """Laurel wreath with a ribbon in the national colours, seen from -y, leaning back by `lean` degrees; needs the materials leaves, red, white, green."""
    if k.lod == 2:
        return
    g = np.random.default_rng(3)
    with k.at(x, y, z, pitch=lean), k.nocollide():
        with k.use("leaves"):
            n = 16 if k.lod == 0 else 9
            V, F = [], []
            for i in range(n):                                     # body: a flat ring
                for rr, yy in ((r * 0.72, 0.0), (r * 0.88, -0.055), (r * 1.04, 0.0)):
                    a = 2 * math.pi * i / n
                    V.append((rr * math.cos(a), yy, rr * math.sin(a)))
            for i in range(n):
                j = (i + 1) % n
                for q in (0, 1):
                    F += [(3 * i + q, 3 * j + q + 1, 3 * i + q + 1), (3 * i + q, 3 * j + q, 3 * j + q + 1)]
            F = [(a, c, b) for a, b, c in F]
            k.mesh(V, F)
            if k.lod == 0:
                V, F = [], []
                for i in range(84):
                    a, side = 2 * math.pi * i / 84 + g.uniform(-0.04, 0.04), i % 4
                    c = np.array([math.cos(a), 0, math.sin(a)])
                    t = np.array([-c[2], 0, c[0]])
                    p = c * r * (0.74, 0.84, 0.92, 1.01)[side] + np.array([0, -0.012 - r * (0.10, 0.23, 0.23, 0.10)[side], 0])
                    d = t + c * (-0.42, -0.14, 0.16, 0.42)[side] + np.array([0, g.uniform(-0.28, -0.02), 0])
                    d *= r * g.uniform(0.34, 0.42) / np.linalg.norm(d)
                    w = np.cross(d, (0, -1, 0))
                    w *= r * 0.075 / np.linalg.norm(w)
                    q = len(V)
                    V += [p, p + d * 0.5 - w, p + d, p + d * 0.5 + w]
                    F += [(q, q + 2, q + 1), (q, q + 3, q + 2)]
                k.mesh(V, F)
        if ribbon:
            for i, m in enumerate(("red", "white", "green")):
                with k.use(m):
                    o = (i - 1) * r * 0.07
                    for s, l in ((-1, 0.95), (1, 1.10)):
                        a, b, w = np.array([o, -0.065, -r * 0.80]), np.array([o * 1.3 + s * r * 0.36, -0.075, -r * (0.80 + l * 0.75)]), r * 0.035
                        k.face([a + (-w, 0, 0), b + (-w, 0, 0), b + (w, 0, 0), a + (w, 0, 0)])


def obelisk(k):
    k.material("stone", "#bcb5a6", rough=0.80, vary=0.12)
    k.material("letters", "#c4ab6b", rough=0.42, metal=0.5)
    k.material("bronze", "#55594a", rough=0.5, metal=0.5)
    with k.use("stone"):
        if k.lod == 2:
            k.box(1.5, 1.5, 0.36)
            k.box(0.72, 0.72, 0.8, z=0.36)
            k.frustum([(-0.26, -0.26), (0.26, -0.26), (0.26, 0.26), (-0.26, 0.26)], 2.5, 0.72, 1.16)
            k.pyramid([(-0.19, -0.19), (0.19, -0.19), (0.19, 0.19), (-0.19, 0.19)], 0.34, 3.66)
            return
        block(k, 1.8, 1.8, 0.18, top=0.02)
        block(k, 1.4, 1.4, 0.18, 0.18, 0.02)
        block(k, 0.86, 0.86, 0.12, 0.36, 0.03)
        block(k, 0.74, 0.74, 0.62, 0.48, 0)
        a = 0.37
        k.sweep([(0, 0), (0.06, 0.05), (0.06, 0.10), (-0.08, 0.14)], [(-a, -a), (a, -a), (a, a), (-a, a)], True, 1.10)
        k.flat([(-0.29, -0.29), (0.29, -0.29), (0.29, 0.29), (-0.29, 0.29)], 1.24)
        k.frustum([(-0.26, -0.26), (0.26, -0.26), (0.26, 0.26), (-0.26, 0.26)], 2.42, 0.73, 1.24, top=False)
        k.pyramid([(-0.19, -0.19), (0.19, -0.19), (0.19, 0.19), (-0.19, 0.19)], 0.34, 3.66)
    with k.use("letters"), k.nocollide():
        write(k, "HŐSEINKNEK", 0.070, 0, 0.80, -0.373)
        if k.lod == 0:
            lines(k, 0.52, 0.026, 3, 0, 0.70, -0.373, 4)
    with k.use("bronze"), k.at(0, -0.236, 2.0, pitch=-1.6), k.nocollide():       # palm branch
        k.tube([(0, -0.012, -0.42), (0.02, -0.02, 0.0), (-0.02, -0.012, 0.42)], 0.011, 5)
        for i in range(8 if k.lod == 0 else 4):
            z = -0.28 + 0.62 * i / (8 if k.lod == 0 else 4)
            for s in (-1, 1):
                k.face([(0, -0.012, z), (s * 0.085, -0.03, z + 0.055), (s * 0.115, -0.014, z + 0.150), (s * 0.030, -0.014, z + 0.075)][::s])


def memorial_stone(k):
    k.material("rock", "#918b80", rough=0.92, vary=0.22)
    k.material("plate", "#4f4a3b", rough=0.42, metal=0.55, vary=0.12)
    k.material("letters", "#b59a5c", rough=0.4, metal=0.55)
    k.material("leaves", "#34452f", rough=0.7, vary=0.2)
    k.material("red", "#8f3a35", rough=0.7)
    k.material("white", "#dcd9d0", rough=0.7)
    k.material("green", "#3f6147", rough=0.7)
    with k.use("rock"):
        boulder_clay().put(k, (420, 130, 30))
    if k.lod < 2:
        with k.at(0, -0.300, 0.62, pitch=-5.7), k.nocollide():
            with k.use("plate"):
                k.box(0.54, 0.03, 0.38, 0, 0.0, -0.19, bottom=True)
            with k.use("letters"):
                for x in (-0.245, 0.245):
                    for z in (-0.165, 0.165):
                        k.box(0.018, 0.012, 0.018, x, -0.018, z - 0.009)
                if k.lod == 0:
                    write(k, "EMLÉKÜL", 0.046, 0, 0.085, -0.018)
                    lines(k, 0.42, 0.018, 5, 0, 0.035, -0.018, 7, True)
        wreath(k, 0.20, -0.52, 0.16, 0.15, lean=28)


def cross(k):
    k.material("stone", "#b6ae9f", rough=0.86, vary=0.16)
    k.material("figure", "#d2cec4", rough=0.6, vary=0.10)
    k.material("letters", "#5a5245", rough=0.6)
    k.material("flowers", "#a8656a", rough=0.8, vary=0.3)
    k.material("stem", "#4c5f41", rough=0.8, vary=0.3)
    k.material("candle", "#8a2f2b", rough=0.25, kind="light", lit=0.12)
    with k.use("stone"):
        if k.lod == 2:
            k.box(0.78, 0.66, 1.05)
            k.box(0.17, 0.15, 2.15, z=1.05)
            k.box(1.05, 0.15, 0.17, z=2.52, bottom=True)
            with k.use("figure"):
                k.box(0.16, 0.10, 0.62, 0, -0.12, 1.98, bottom=True)
            return
        block(k, 1.10, 0.95, 0.20, top=0.02)
        block(k, 0.86, 0.74, 0.12, 0.20, 0.03)
        k.frustum([(-0.36, -0.30), (0.36, -0.30), (0.36, 0.30), (-0.36, 0.30)], 0.62, 0.90, 0.32, top=False)
        a, b = 0.324, 0.27
        k.sweep([(0, 0), (0.05, 0.04), (0.05, 0.08), (-0.10, 0.13)], [(-a, -b), (a, -b), (a, b), (-a, b)], True, 0.94)
        k.flat([(-a + 0.1, -b + 0.1), (a - 0.1, -b + 0.1), (a - 0.1, b - 0.1), (-a + 0.1, b - 0.1)], 1.07)
        from shapely.geometry import Point, box as B                 # cross with trefoil ends
        from shapely.ops import unary_union
        w, zc = 0.085, 2.58
        parts = [B(-w, 1.05, w, 3.10), B(-0.42, zc - w, 0.42, zc + w)]
        q = 6 if k.lod == 0 else 2
        for x, z, dx, dz in ((0, 3.08, 0, 1), (-0.42, zc, -1, 0), (0.42, zc, 1, 0)):
            parts += [Point(x + dx * 0.055, z + dz * 0.055).buffer(0.062, q)] + [Point(x + s * dz * 0.085, z + s * dx * 0.085).buffer(0.062, q) for s in (-1, 1)]
        k.plate(unary_union(parts).simplify(0.004), 0.15, -0.075)
        k.box(0.30, 0.24, 0.10, z=1.05)
    with k.use("figure"), k.nocollide():
        with k.at(0, -0.125, 1.86, scale=0.72):
            corpus_clay().put(k, (1100, 240, 20))
        k.box(0.20, 0.02, 0.09, 0, -0.085, 2.86, bottom=True)
    if k.lod == 0:
        with k.use("letters"), k.nocollide():
            write(k, "INRI", 0.05, 0, 2.88, -0.097)
            write(k, "DICSÉRTESSÉK", 0.040, 0, 0.83, -0.293)
            write(k, "A JÉZUS KRISZTUS", 0.040, 0, 0.765, -0.297)
            lines(k, 0.38, 0.018, 3, 0, 0.68, -0.301, 3, True)
    if k.lod == 0:
        g = np.random.default_rng(4)
        with k.nocollide():
            for x in (-0.22, 0.25):                                # flowers in jars, a candle
                with k.use("stem"):
                    k.lathe([(0.045, 0), (0.055, 0.12), (0.10, 0.20), (0.06, 0.26), (0, 0.27)], 7, x, -0.405, 0.20)
                with k.use("flowers"):
                    for i in range(8):
                        a, e = g.uniform(0, 6.28), g.uniform(0.3, 1.2)
                        k.sphere(0.024, x + 0.085 * math.cos(a) * math.cos(e), -0.405 + 0.085 * math.sin(a) * math.cos(e), 0.40 + 0.085 * math.sin(e), n=5)
            with k.use("candle"):
                k.lathe([(0.030, 0), (0.034, 0.09), (0.020, 0.11), (0, 0.115)], 8, -0.05, -0.42, 0.20)


def shrine(k):
    k.material("plaster", "#d3ccba", rough=0.9, vary=0.14)
    k.material("stone", "#a69d8d", rough=0.88, vary=0.14)
    k.material("tiles", "#8b4f3b", rough=0.85, pattern="tiles", size=(0.16, 0.2), vary=0.12)
    k.material("blue", "#5d7591", rough=0.8, vary=0.1)
    k.material("figure", "#ddd6c8", rough=0.7)
    k.material("gold", "#b4944f", rough=0.4, metal=0.6)
    k.material("iron", "#2c2d2c", rough=0.6)
    from kit import arched
    with k.use("stone"):
        block(k, 1.05, 0.95, 0.22, top=0.02)
    with k.use("plaster"):
        if k.lod == 2:
            k.box(0.72, 0.62, 1.98, z=0.22)
        else:
            k.box(0.78, 0.68, 0.14, z=0.22)
            for yaw, w, y in ((90, 0.60, 0.35), (180, 0.70, 0.30), (270, 0.60, 0.35)):
                with k.at(yaw=yaw):
                    k.face([(-w / 2, -y, 0.36), (w / 2, -y, 0.36), (w / 2, -y, 2.02), (-w / 2, -y, 2.02)])
            with k.at(-0.35, -0.30, 0.36):
                k.wall(0.70, 1.66, [arched(0.35, 0.66, 0.42, 0.78, "open")], back=0.24)
            k.sweep([(0, 0), (0.05, 0.03), (0.05, 0.07), (0, 0.10)], [(-0.35, -0.30), (0.35, -0.30), (0.35, 0.30), (-0.35, 0.30)], True, 0.94)
            k.sweep([(0, 0), (0.09, 0.06), (0.09, 0.11), (0, 0.13)], [(-0.35, -0.30), (0.35, -0.30), (0.35, 0.30), (-0.35, 0.30)], True, 1.93)
    with k.use("tiles"):
        k.gable_roof(0.74, 0.66, 0.36, 2.05, 0.09, end_mat="plaster")
        for s in (-1, 1):                                          # underside and edges
            a, b, e = np.array([s * 0.46, 0, 2.05 - 0.09 * 0.36 / 0.37]), np.array([0, 0, 2.41]), 0.42
            lo, hi, dn = a - (0, 0, 0.045), b - (0, 0, 0.045), np.array([0, e, 0])
            for q in ([lo - dn, lo + dn, hi + dn, hi - dn], [lo - dn, hi - dn, b - dn, a - dn], [hi + dn, lo + dn, a + dn, b + dn], [lo + dn, lo - dn, a - dn, a + dn]):
                k.face(q[::-s])
    if k.lod < 2:
        with k.use("blue"):
            k.face([(-0.21, -0.07, 1.02), (0.21, -0.07, 1.02), (0.21, -0.07, 1.80), (-0.21, -0.07, 1.80)])
        with k.use("figure"), k.at(0, -0.15, 1.02, scale=0.36), k.nocollide():
            robe_clay().put(k, (420, 110, 20))
            with k.at(0.0, -0.006, 1.668, pitch=-10):
                head_clay("woman").put(k, (90, 30, 10))
        with k.use("iron"), k.nocollide():
            for x in ((-0.14, -0.07, 0, 0.07, 0.14) if k.lod == 0 else ()):
                k.box(0.010, 0.010, 0.70, x, -0.285, 1.02)
            for z in ((1.22, 1.46) if k.lod == 0 else ()):
                k.box(0.42, 0.008, 0.014, 0, -0.285, z)
    with k.use("gold"), k.nocollide():
        k.box(0.03, 0.03, 0.30, z=2.38)
        k.box(0.18, 0.03, 0.03, z=2.55, bottom=True)


def nearest(poly, p):
    """The point on the edge of a polygon that is nearest to p."""
    from shapely.geometry import Point
    from shapely.ops import nearest_points
    q = nearest_points(poly.boundary, Point(p))[0]
    return q.x, q.y


def sculpture_block(k):
    """Limestone of the 1970s: three rough blocks set on each other, turned, with a hole through the middle one."""
    k.material("stone", "#b9ae9a", rough=0.90, vary=0.18)
    k.material("base", "#8d887f", rough=0.85, vary=0.10)
    from shapely.geometry import Point, Polygon
    with k.use("base"):
        block(k, 1.7, 1.3, 0.22, top=0.02)
    q = 6 if k.lod == 0 else 3

    def tooled(poly, depth):                                       # worn corners and chamfered edges
        if k.lod:
            return k.plate(poly, depth, -depth / 2)
        c = 0.028
        p = poly.buffer(-0.05).buffer(0.05, 3).simplify(0.003)
        inner = p.buffer(-c, join_style="mitre")
        k.plate(p, depth - 2 * c, c - depth / 2)
        for s in (-1, 1):
            y = s * depth / 2
            for hole, ring in enumerate([p.exterior, *p.interiors]):
                a = np.asarray(ring.coords)
                b = np.array([nearest(inner, u) for u in a])
                for m in range(len(a) - 1):
                    f = [(a[m][0], y - s * c, a[m][1]), (a[m + 1][0], y - s * c, a[m + 1][1]), (b[m + 1][0], y, b[m + 1][1]), (b[m][0], y, b[m][1])]
                    k.face(f if (s < 0) == (ring.is_ccw != (hole > 0)) else f[::-1])
            k.plate(inner, 0.002, y - (0.002 if s > 0 else 0))
    with k.use("stone"):
        with k.at(0, 0, 0.22, yaw=8):
            tooled(Polygon([(-0.52, 0), (0.50, 0), (0.44, 0.52), (0.60, 0.82), (-0.34, 0.86), (-0.60, 0.50)]), 0.66)
        body = Polygon([(-0.60, 0), (0.28, -0.02), (0.66, 0.30), (0.52, 0.80), (-0.10, 0.92), (-0.62, 0.62)])
        with k.at(0.02, 0, 1.06, yaw=-14):
            tooled(body if k.lod == 2 else body.difference(Point(0.04, 0.44).buffer(0.21, q)), 0.54)
        with k.at(-0.05, 0.02, 1.92, yaw=20):
            tooled(Polygon([(-0.30, 0), (0.36, 0), (0.52, 0.34), (0.10, 0.60), (-0.40, 0.44)]), 0.46)


def sculpture_steel(k):
    """Three curved blades of stainless steel that rise from one foot."""
    k.material("steel", "#a4a8a9", rough=0.24, metal=0.9, vary=0.05)
    k.material("base", "#77746d", rough=0.85, vary=0.10)
    with k.use("base"):
        block(k, 1.6, 1.6, 0.30, top=0.02)
    n = (18, 8, 4)[k.lod]
    with k.use("steel"):
        for i, (yaw, h, lean) in enumerate(((0, 3.2, 0.62), (128, 2.6, 0.52), (236, 2.05, 0.46))):
            with k.at(0, 0, 0.30, yaw=yaw):
                t = np.linspace(0, 1, n + 1)
                y, z = 0.16 + lean * np.sin(t * 2.9) * (0.6 + t), h * t
                a = t * 1.5 * (1 if i % 2 == 0 else -1)            # the blade turns while it rises
                w = 0.30 * (1 - t) ** 0.7 * (1 + 1.1 * np.sin(np.pi * t)) + 0.008
                d = 0.035 * (1 - 0.7 * t)
                side, out = np.column_stack([np.cos(a), np.sin(a), 0 * a]), np.column_stack([-np.sin(a), np.cos(a), 0 * a])
                m = np.column_stack([0.12 * np.sin(3 * t), -y, z])
                L, R, F, B = m - side * w[:, None], m + side * w[:, None], m - out * d[:, None], m + out * d[:, None]
                ring = [L, F, R, B]
                N = [-side, -out, side, out]
                for j in range(4):
                    p, q, np_, nq = ring[j], ring[(j + 1) % 4], N[j], N[(j + 1) % 4]
                    fn = (np_ * 0.12 + nq * 0.9) if j in (0, 2) else (np_ * 0.9 + nq * 0.12)
                    V = np.concatenate([p, q])
                    I = np.arange(n)
                    k.mesh(V, np.concatenate([np.column_stack([I, I + n + 1, I + n + 2]), np.column_stack([I, I + n + 2, I + 1])]), n=np.concatenate([fn, fn]))


def stolperstein(k):
    """Brass stone in memory of a victim of the Holocaust. The first line is real, the name is not legible on purpose."""
    k.material("brass", "#a58a4e", rough=0.34, metal=0.85, vary=0.12)
    k.material("letters", "#3d3423", rough=0.6)
    with k.nocollide():
        with k.use("brass"):
            k.box(0.096, 0.096, 0.03, z=-0.022) if k.lod < 2 else k.flat([(-0.048, -0.048), (0.048, -0.048), (0.048, 0.048), (-0.048, 0.048)], 0.008)
        if k.lod == 0:
            with k.use("letters"), k.at(0, 0, 0.0095, pitch=-90):
                write(k, "ITT LAKOTT", 0.0085, 0, 0.026, 0, 0.16)
                lines(k, 0.070, 0.0095, 1, 0, 0.010, 0, 2)
                lines(k, 0.072, 0.0055, 4, 0, -0.004, 0, 5, True)


def plaque(k):
    """Marble plate on a wall whose face is at y = 0; the middle is 2.2 above the pavement."""
    k.material("marble", "#cfcac0", rough=0.35, vary=0.14)
    k.material("letters", "#59492c", rough=0.5)
    k.material("bronze", "#6a5c3c", rough=0.4, metal=0.6)
    k.material("leaves", "#36472f", rough=0.75, vary=0.22)
    k.material("red", "#93403a", rough=0.75)
    k.material("white", "#d9d6cc", rough=0.75)
    k.material("green", "#44664b", rough=0.75)
    with k.nocollide():
        with k.use("marble"):
            if k.lod == 0:
                a, b, d, t = 0.35, 0.25, 0.030, 0.008
                o, i = [(-a, -b), (a, -b), (a, b), (-a, b)], [(-a + t, -b + t), (a - t, -b + t), (a - t, b - t), (-a + t, b - t)]
                for j in range(4):
                    m = (j + 1) % 4
                    k.face([(o[j][0], 0, 2.2 + o[j][1]), (o[m][0], 0, 2.2 + o[m][1]), (o[m][0], -d + t, 2.2 + o[m][1]), (o[j][0], -d + t, 2.2 + o[j][1])])
                    k.face([(o[j][0], -d + t, 2.2 + o[j][1]), (o[m][0], -d + t, 2.2 + o[m][1]), (i[m][0], -d, 2.2 + i[m][1]), (i[j][0], -d, 2.2 + i[j][1])])
                k.face([(p[0], -d, 2.2 + p[1]) for p in i])
            else:
                k.box(0.70, 0.03, 0.50, 0, -0.015, 1.95, bottom=True)
        if k.lod < 2:
            with k.use("letters"):
                write(k, "E HÁZBAN ÉLT", 0.038, 0, 2.36, -0.033, 0.15)
                if k.lod == 0:
                    write(k, "ÉS ALKOTOTT", 0.030, 0, 2.30, -0.033, 0.15)
                    write(k, "A MŰVÉSZ", 0.050, 0, 2.21, -0.033)
                    write(k, "1896-1944", 0.030, 0, 2.145, -0.033, 0.15)
                    lines(k, 0.50, 0.015, 3, 0, 2.090, -0.033, 4, True)
            with k.use("bronze"):
                for x in (-0.315, 0.315):
                    for z in (-0.215, 0.215):
                        k.box(0.022, 0.014, 0.022, x, -0.036, 2.2 + z - 0.011, bottom=True)
                k.box(0.02, 0.09, 0.012, 0.22, -0.045, 1.962, bottom=True)
        wreath(k, 0.22, -0.055, 1.875, 0.105, 4)


# ---- fountains ---------------------------------------------------------------------------------------------------------------------------

def strand(k, a, b, c, r0, r1, n=6, sides=3):
    """Water that flies from a over the point b to c: a thin tapering line along a parabola."""
    a, b, c = (np.asarray(p, float) for p in (a, b, c))
    t = np.linspace(0, 1, n + 1)[:, None]
    k.tube((1 - t) ** 2 * a + 2 * t * (1 - t) * (2 * b - (a + c) / 2) + t ** 2 * c, np.linspace(r0, r1, n + 1), sides, caps=False)


def water(k):
    k.material("water", "#38463f", rough=0.045, vary=0.10)
    k.material("spray", "#d3dbdc", rough=0.25, vary=0.15)


def basin(k, R, rim, wide, level, n, stone="stone"):
    """Round basin with a moulded rim; R outer radius of the rim, `level` of the water."""
    with k.use(stone):
        if k.lod == 2:
            k.lathe([(R, 0), (R, rim), (R - wide, rim), (R - wide, level - 0.05)], 30, crease=10)
        else:
            k.lathe([(R + 0.02, 0), (R + 0.02, 0.08), (R - 0.07, 0.13), (R - 0.07, rim - 0.15), (R - 0.01, rim - 0.11), (R, rim - 0.015), (R - 0.015, rim), (R - wide, rim), (R - wide, level - 0.10)], n, crease=30)
    with k.use("water"):
        k.lathe([(R - wide + 0.01, level), (0, level)], n if k.lod < 2 else 24)


def bowl(k, R, z, depth, stem, n, lip=0.06):
    """Shallow stone bowl whose rim lies at z, outer radius R."""
    k.lathe([(stem, z - depth), (R * 0.45, z - depth * 0.86), (R * 0.80, z - depth * 0.50), (R - 0.01, z - lip * 1.1), (R, z - lip * 0.8), (R, z), (R - 0.07, z), (R - 0.11, z - 0.04)] if k.lod < 2 else [(stem, z - depth), (R, z - 0.05), (R, z)], n, crease=30)


def ripples(k, x, y, r, z, n=10):
    """White water where a jet falls."""
    with k.use("spray"), k.nocollide():
        k.lathe([(r, z + 0.004), (r * 0.55, z + 0.022), (0, z + 0.03)], n, x, y)


def fountain_small(k):
    k.material("stone", "#bdb5a5", rough=0.80, vary=0.14)
    water(k)
    basin(k, 2.5, 0.50, 0.36, 0.40, 40)
    with k.use("stone"):
        if k.lod == 2:
            k.lathe([(0.42, 0), (0.16, 0.5), (0.14, 1.0), (0.78, 1.28), (0.78, 1.34)], 14)
        else:
            k.lathe([(0.52, 0), (0.52, 0.46), (0.42, 0.50), (0.30, 0.56), (0.17, 0.66), (0.15, 0.80), (0.20, 0.92), (0.23, 0.98), (0.16, 1.03)], 20)
            bowl(k, 0.80, 1.34, 0.34, 0.16, 28)
            k.lathe([(0.10, 1.26), (0.07, 1.42), (0.11, 1.47), (0.05, 1.54), (0.035, 1.60)], 10)
    with k.use("water"):
        k.lathe([(0.72, 1.315), (0, 1.315)], 20)
    with k.nocollide():
        with k.use("spray"):
            k.lathe([(0.020, 1.58), (0.030, 1.85), (0.045, 2.02), (0.022, 2.10), (0, 2.12)], 6)
            for i in range((16, 8, 0)[k.lod]):
                a = 2 * math.pi * (i + 0.5) / (16, 8, 1)[k.lod]
                c, s = math.cos(a), math.sin(a)
                strand(k, (0.80 * c, 0.80 * s, 1.335), (0.90 * c, 0.90 * s, 1.10), (0.97 * c, 0.97 * s, 0.40), 0.016, 0.010, (6, 3, 2)[k.lod])
                if k.lod == 0:
                    a2 = a + 0.2
                    strand(k, (0.035 * math.cos(a2), 0.035 * math.sin(a2), 2.02), (0.20 * math.cos(a2), 0.20 * math.sin(a2), 1.99), (0.38 * math.cos(a2), 0.38 * math.sin(a2), 1.32), 0.012, 0.007, 5)
        if k.lod < 2:
            with k.use("spray"):                                   # ring of white water below the bowl
                k.lathe([(1.12, 0.403), (0.99, 0.425), (0.85, 0.403)], 28)


def fountain_large(k):
    """After the Danubius fountain on Erzsebet ter: two bowls, three rivers at the foot, the Danube on top."""
    k.material("stone", "#c0b8a8", rough=0.80, vary=0.14)
    k.material("carved", "#c8c0b0", rough=0.84, vary=0.15)
    water(k)
    basin(k, 5.5, 0.62, 0.48, 0.48, 44)
    low, high = 3.15, 4.75                                         # rims of the two bowls
    if k.lod == 2:
        with k.use("stone"):
            k.lathe([(1.75, 0), (1.75, 0.9), (0.75, 1.0), (0.60, 2.5), (2.10, low - 0.08), (2.10, low)], 14)
            k.lathe([(0.45, low), (0.30, 4.2), (1.12, high - 0.08), (1.12, high), (0.3, high)], 9)
        with k.use("carved"):
            for a in k.ring(3, 1.25, 30):
                k.box(0.6, 0.6, 1.1, z=0.9)
            k.box(0.55, 0.40, 1.95, z=high)
        return
    with k.use("stone"):
        k.lathe([(1.90, 0), (1.90, 0.62), (1.80, 0.70), (1.72, 0.76), (1.72, 0.86), (1.78, 0.94), (0.70, 0.98)], 28)
        k.lathe([(0.78, 0.98), (0.78, 1.20), (0.62, 1.32), (0.55, 1.60), (0.55, 2.10), (0.66, 2.32), (0.74, 2.42), (0.60, 2.50)], 20)
        bowl(k, 2.10, low, 0.66, 0.58, 32, 0.13)
        k.lathe([(0.62, 2.96), (0.62, 3.20), (0.46, 3.30), (0.33, 3.44), (0.30, 3.85), (0.40, 4.08), (0.46, 4.16), (0.32, 4.24)], 16)
        bowl(k, 1.14, high, 0.52, 0.30, 22, 0.10)
        k.lathe([(0.46, 4.55), (0.46, 4.86), (0.40, 4.92), (0, 4.92)], 14)
    if k.lod == 0:
        with k.use("carved"):
            for a in k.ring(18, 0, 10):                            # flutes under the large bowl
                k.tube([(0, -0.74, 2.56), (0, -1.30, 2.65), (0, -2.00, 2.99)], (0.06, 0.12, 0.07), 4, caps=False)
    with k.use("carved"):
        for a in k.ring(3, 1.10, 30):
            with k.at(0, 0, 0.94, scale=1.16):
                nymph_clay().put(k, (680, 130, 20))
                with k.at(0, 0.005, 1.195, yaw=(14, -16, 6)[int(a - 30) // 120], pitch=-8, scale=0.96):
                    head_clay("nymph").look(FACE).put(k, (220, 34, 10))
        with k.at(0, 0, 4.90, scale=1.12):
            river_clay().put(k, (1050, 220, 40))
            with k.at(0.0, -0.004, 1.672, yaw=14, pitch=-6):
                head_clay("river").look(FACE).put(k, (320, 60, 14))
    with k.use("water"):
        k.lathe([(1.98, low - 0.035), (0, low - 0.035)], 28)
        k.lathe([(1.04, high - 0.035), (0, high - 0.035)], 20)
    n0, n1, seg = ((20, 11, 4), (9, 6, 2))[k.lod]
    with k.use("spray"), k.nocollide():
        for i in range(n1):
            a = 2 * math.pi * i / n1
            c, s = math.cos(a), math.sin(a)
            strand(k, (1.14 * c, 1.14 * s, high - 0.01), (1.30 * c, 1.30 * s, high - 0.45), (1.42 * c, 1.42 * s, low - 0.03), 0.022, 0.013, seg)
        for i in range(n0):
            a = 2 * math.pi * (i + 0.3) / n0
            c, s = math.cos(a), math.sin(a)
            strand(k, (2.10 * c, 2.10 * s, low - 0.01), (2.32 * c, 2.32 * s, 2.35), (2.50 * c, 2.50 * s, 0.48), 0.026, 0.015, seg)
        for i in range(8):                                         # jets from the edge towards the middle
            a = 2 * math.pi * (i + 0.5) / 8
            c, s = math.cos(a), math.sin(a)
            strand(k, (4.60 * c, 4.60 * s, 0.50), (3.95 * c, 3.95 * s, 1.60), (3.15 * c, 3.15 * s, 0.48), 0.018, 0.024, seg + 1)
            if k.lod == 0:
                ripples(k, 3.15 * c, 3.15 * s, 0.20, 0.48, 6)
        k.lathe([(2.70, 0.483), (2.50, 0.51), (2.30, 0.483)], 30)
    for i in range(4):                                             # lamps under water, at night
        a = math.radians(45 + 90 * i)
        k.flood(3.6 * math.cos(a), 3.6 * math.sin(a), 0.7, 3.0)


STEP = lambda w, z=0.36: around(w, w, z)
def drawn(build):
    """The kit leaves out what is small at the last level; here that level is drawn by hand and stays as it is."""
    @functools.wraps(build)
    def f(k):
        if k.lod == 2:
            k.min = 0
        build(k)
    return f


MODELS = {f.__name__: drawn(f) if f.__name__.startswith("statue") or f in (bust, equestrian, animal, memorial, cross) else f for f in (statue_standing, statue_robe, statue_seated, statue_heroic, statue_small, bust, sculpture_block, sculpture_steel, equestrian, animal, memorial, obelisk, memorial_stone, cross, shrine, fountain_small, fountain_large,
                                  stolperstein, plaque)}
EDGES = {"statue_standing": STEP(1.7), "statue_robe": STEP(1.6), "statue_seated": STEP(1.95), "statue_heroic": STEP(1.8), "bust": around(0.82, 0.74, 0.14), "sculpture_block": around(1.7, 1.3, 0.22), "sculpture_steel": STEP(1.6, 0.30),
         "equestrian": around(3.3, 5.0, 0.18) + around(2.8, 4.5, 0.36), "animal": around(0.86, 1.70, 0.42), "memorial": around(3.8, 2.0, 0.16) + around(3.2, 1.35, 0.32, y=0.15), "obelisk": around(1.8, 1.8, 0.18) + STEP(1.4), "cross": around(1.10, 0.95, 0.20),
         "shrine": around(1.05, 0.95, 0.22), "fountain_small": circle(2.5, 0.50, 24), "fountain_large": circle(5.5, 0.62, 40)}


def main():
    a = sys.argv[1:]
    if a[:1] == ["preview"]:                                       # preview name out.png [level] [eye x,y,z,target x,y,z,field of view / ...]
        from kit.kit import preview
        views = [((v[0], v[1], v[2]), (v[3], v[4], v[5]), v[6]) for v in ([float(q) for q in w.split(",")] for w in a[4].split("/"))] if len(a) > 4 else None
        return preview(MODELS[a[1]], a[2], views=views, lod=int(a[3]) if len(a) > 3 else 0, size=(480, 480))
    for name in a or MODELS:
        export(name, MODELS[name], group="props", rays=RAYS, info={"edges": EDGES.get(name, [])})


if __name__ == "__main__":
    main()
