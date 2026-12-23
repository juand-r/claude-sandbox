"""Statues, busts, memorials, crosses, plaques and fountains.      python props/figures.py [names]       python props/figures.py preview name out.png [level]

The figures are modelled in "clay": a field of distances on a grid (class Clay), to which soft bodies are added, from which others are cut, and whose surface is pushed in
and out for folds, hair and buttons. The surface of the field becomes a fine mesh once; the levels of detail are that mesh with fewer triangles, so all of them have the same
silhouette. The normals come from the field, which keeps folds and faces crisp with few triangles. Life size is 1.80 m; the kinds enlarge it to the size of the monument.
Sources of the shapes: docs/sources/street.md, "Figures and playgrounds".
"""
import functools
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import export  # noqa: E402

RAYS = (64, 48, 32)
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
        from skimage import measure
        for i in range(3):                                         # what is cut off by the edge of the grid gets a flat end
            for e in (0, -1):
                np.moveaxis(self.d, i, 0)[e] = np.maximum(np.moveaxis(self.d, i, 0)[e], self.res * 0.5)
        v, f, _, _ = measure.marching_cubes(self.d, 0.0, spacing=(self.res,) * 3, gradient_direction="ascent")
        return Fine(v.astype(np.float64) + self.lo, f.astype(int), self)


class Fine:
    """The finished surface; at(tris) gives it with fewer triangles."""
    def __init__(self, v, f, clay):
        p = v[f]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        if (n * p.mean(1)).sum() < 0 and (n[:, 2] * p[:, :, 2].mean(1)).sum() < 0:
            f = f[:, ::-1]
        self.v, self.f, self.done, self.d, self.lo, self.res = v, f, {}, clay.d, clay.lo, clay.res

    def at(self, tris):
        if tris not in self.done:
            import fast_simplification
            from scipy import ndimage
            v, f = self.v, self.f
            if len(f) > tris:
                v, f = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_count=int(tris), agg=3)
            v, f = np.asarray(v, float), np.asarray(f, int)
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
            same = np.clip(((g * flat).sum(1) - 0.2) / 0.5, 0, 1)[:, None]
            n = flat * (1 - 0.75 * same) + g * 0.75 * same
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
            self.done[tris] = v, f, n
        return self.done[tris]

    def put(self, k, tris, uv=1.0):
        """Draws the surface with tris[level] triangles in the current frame of the kit."""
        v, f, n = self.at(tris[k.lod])
        k.mesh(v, f, np.column_stack([v[:, 0] - 0.6 * v[:, 1], v[:, 2] + 0.35 * v[:, 1]]) * uv, n)


# ---- people ------------------------------------------------------------------------------------------------------------------------------

def head(c, at=(0, 0, 0), beard=0.0, moustache=1.0, hair="short", stern=0.0):
    """Head of life size; `at` is the middle of the skull between the ears, chin 0.115 below, crown 0.125 above. It looks towards -y."""
    X, Y, Z = at
    m = lambda *p: (p[0] + X, p[1] + Y, p[2] + Z)
    line = lambda pts, r, s=1: path([m(s * p[0], p[1], p[2]) for p in pts], r)
    fine = c.res < 0.005
    c.add(ell(m(0, 0.022, 0.038), (0.073, 0.094, 0.084)))
    c.add(ell(m(0, -0.018, -0.02), (0.061, 0.070, 0.082)), 0.02)
    c.add(ell(m(0, -0.036, -0.074), (0.046, 0.047, 0.034)), 0.02)
    c.add(ell(m(0, -0.076, -0.098), (0.021, 0.014, 0.015)), 0.014)
    c.add(ell(m(0, -0.062, 0.048), (0.052, 0.032, 0.034)), 0.02)       # forehead
    for s in (-1, 1):
        c.add(ell(m(s * 0.043, -0.058, -0.022), (0.019, 0.022, 0.014)), 0.014)
        c.add(line([(0.005, -0.090, 0.021), (0.025, -0.091, 0.029), (0.047, -0.072, 0.019)], (0.006, 0.0085, 0.006), s), 0.010)
        c.cut(ell(m(s * 0.031, -0.099, 0.006), (0.020, 0.020, 0.0125)), 0.007)
        c.add(ell(m(s * 0.031, -0.0725, 0.004), (0.0145, 0.0135, 0.0125)), 0.003)
        if fine:
            c.add(line([(0.016, -0.084, 0.004), (0.024, -0.0885, 0.0125), (0.036, -0.0875, 0.0125), (0.047, -0.077, 0.003)], (0.002, 0.0032, 0.0032, 0.002), s), 0.002)
            c.add(line([(0.018, -0.083, 0.001), (0.031, -0.0855, -0.0085), (0.046, -0.077, 0.001)], (0.0015, 0.0025, 0.0015), s), 0.003)
            c.cut(ell(m(s * 0.0305, -0.0875, 0.0045), (0.0045, 0.004, 0.0045)), 0.0015)
        c.add(ell(m(s * 0.0125, -0.095, -0.027), (0.0075, 0.0105, 0.0075)), 0.005)
        if hair != "veil":
            c.add(ell(m(s * 0.074, 0.016, -0.002), (0.008, 0.018, 0.031), 0, 10), 0.006)
            c.cut(ell(m(s * 0.082, 0.010, 0.002), (0.005, 0.009, 0.016)), 0.004)
    c.add(line([(0, -0.086, 0.022), (0, -0.098, 0.002), (0, -0.111, -0.020)], (0.0065, 0.0075, 0.0105)), 0.007)
    c.add(line([(-0.021, -0.085, -0.0595), (-0.006, -0.0955, -0.055), (0.006, -0.0955, -0.055), (0.021, -0.085, -0.0595)], (0.003, 0.0055, 0.0055, 0.003)), 0.005)
    c.add(line([(-0.018, -0.084, -0.066), (0, -0.092, -0.069), (0.018, -0.084, -0.066)], (0.003, 0.0068, 0.003)), 0.005)
    c.cut(line([(-0.024, -0.090, -0.0615), (0, -0.101, -0.0615), (0.024, -0.090, -0.0615)], 0.0018), 0.003)
    if stern:
        for s in (-1, 1):
            c.cut(line([(0.018, -0.098, -0.030), (0.030, -0.088, -0.056)], 0.003, s), 0.006)
    wave = lambda f, a: (lambda x, y, z: a * np.sin((x - X) * f + 9 * np.sin((z - Z) * 23)) * np.sin((z - Z) * f * 0.5 + (y - Y) * f * 0.7))
    if moustache:
        for s in (-1, 1):
            c.add(line([(0.002, -0.103, -0.041), (0.018, -0.100, -0.048), (0.034, -0.088, -0.054), (0.046, -0.075, -0.049)], np.array([0.0085, 0.0105, 0.0075, 0.003]) * moustache, s), 0.004)
    if beard:
        strands = lambda x, y, z: 0.0035 * np.sin((x - X) * 260 + 5 * np.sin((z - Z) * 40)) * smooth(-0.03, -0.09, z - Z)
        c.add(ell(m(0, -0.062, -0.105 - 0.03 * beard), (0.049, 0.040, 0.030 + 0.045 * beard)), 0.012, strands)
        for s in (-1, 1):
            c.add(line([(0.068, -0.012, 0.0), (0.062, -0.030, -0.050), (0.040, -0.062, -0.095)], (0.010, 0.016, 0.020), s), 0.010, strands)
    if hair in ("short", "long", "swept"):
        big = {"short": 0.0, "long": 0.004, "swept": 0.010}[hair]
        face = ell(m(0, -0.135, -0.018), (0.082, 0.112, 0.104))
        lo, hi, f = ell(m(0, 0.032, 0.040), (0.082 + big, 0.099 + big, 0.090 + big))
        locks = lambda x, y, z: 0.0045 * np.abs(np.sin(38 * np.arctan2(x - X + 0.02, z - Z + 0.02) * 0.5 + 6 * (y - Y) * 9)) + 0.002 * np.sin((y - Y) * 150 + (x - X) * 60)
        under = ell(m(0, -0.02, -0.100), (0.12, 0.085, 0.085))
        c.add((lo, hi, lambda x, y, z: np.maximum(np.maximum(f(x, y, z), -face[2](x, y, z)), -under[2](x, y, z))), 0.004, locks)
        if hair == "swept":
            c.add(line([(-0.045, -0.052, 0.098), (0.0, -0.066, 0.118), (0.050, -0.040, 0.105), (0.078, 0.0, 0.06)], (0.016, 0.022, 0.022, 0.016)), 0.012, locks)
        if hair == "long":
            for s in (-1, 1):
                c.add(line([(0.076, 0.0, 0.03), (0.086, 0.022, -0.04), (0.078, 0.045, -0.105)], (0.018, 0.027, 0.020), s), 0.012, locks)
            c.add(line([(-0.05, 0.085, -0.02), (0.0, 0.095, -0.06), (0.05, 0.085, -0.02)], (0.03, 0.04, 0.03)), 0.02, locks)
    c.add(line([(0, 0.018, -0.07), (0, 0.032, -0.20)], (0.052, 0.060)), 0.012)
    return c


@functools.cache
def bust_clay():
    """Man of about 1880 in a coat with wide lapels, waistcoat, collar and bow; cut off below the chest. Origin: middle of the lower edge, 0.60 high."""
    c = Clay((-0.29, -0.20, -0.02), (0.29, 0.21, 0.62), 0.004)
    zh = 0.485                                                     # middle of the skull
    c.add(ell((0, 0.02, 0.13), (0.185, 0.118, 0.19)))
    c.add(path([(-0.185, 0.035, 0.235), (0, 0.045, 0.285), (0.185, 0.035, 0.235)], (0.070, 0.066, 0.070)), 0.04)
    for s in (-1, 1):
        c.add(path([(s * 0.195, 0.03, 0.235), (s * 0.235, 0.02, 0.06)], (0.068, 0.062)), 0.03)
        c.add(ell((s * 0.075, -0.055, 0.155), (0.085, 0.055, 0.085)), 0.03)
    folds = lambda x, y, z: 0.006 * np.sin(70 * (z + 0.9 * np.abs(x)) + 3 * np.sin(20 * x)) * smooth(0.10, 0.17, np.abs(x)) + 0.004 * np.sin(48 * (z - 0.5 * np.abs(x)) + 1) * smooth(0.05, 0.12, np.abs(x)) * smooth(0.02, -0.05, y)
    c.push((-0.29, -0.2, 0), (0.29, 0.21, 0.31), folds)
    for s in (-1, 1):                                              # waistcoat inside, coat outside with its lapels
        side = lambda pts: [(s * a, b) for a, b in pts]
        c.stamp(side([(0.022, -0.02), (0.045, 0.10), (0.085, 0.215), (0.105, 0.30), (0.28, 0.30), (0.28, -0.02)]), 0.009, y1=0.0)
        c.stamp(side([(0.030, 0.02), (0.050, 0.11), (0.082, 0.215), (0.078, 0.285), (0.118, 0.275), (0.137, 0.212), (0.112, 0.200), (0.128, 0.178), (0.085, 0.085)]), 0.011, y1=0.02)
        c.stamp(side([(0.0, 0.03), (0.034, 0.12), (0.066, 0.215), (0.052, 0.222), (0.014, 0.135), (0.0, 0.115)]), 0.005, y1=0.0)
    c.dots([(0.0, 0.10), (0.0, 0.055), (0.0, 0.012)], 0.0085, 0.006)
    head(c, (0, 0.005, zh), beard=0.0, moustache=1.15, hair="swept", stern=1)
    c.add(cloth([(0.262, 0, 0.03, 0.088, 0.078), (0.30, 0, 0.032, 0.076, 0.070), (0.345, 0, 0.030, 0.069, 0.064)], thick=0.012, open_=lambda x, y, z: np.where(y < 0, np.abs(x) - 0.012 - 0.5 * (z - 0.29), 1.0)), 0.006)
    c.add(path([(-0.082, 0.02, 0.29), (-0.055, 0.085, 0.315), (0, 0.105, 0.325), (0.055, 0.085, 0.315), (0.082, 0.02, 0.29)], 0.020), 0.012)       # collar of the coat
    c.add(ell((0, -0.058, 0.268), (0.013, 0.012, 0.014)), 0.004)
    for s in (-1, 1):
        c.add(ell((s * 0.034, -0.060, 0.268), (0.026, 0.010, 0.017), 0, 0, s * 12), 0.004)
    # lower edge: a curve that rises to the cut arms
    lo, hi = c.lo, np.array([a[-1] for a in c.ax])
    c.cut((lo, hi, lambda x, y, z: z - 0.004 - 0.075 * smooth(0.08, 0.25, np.abs(x)) + 0 * y), 0.004)
    c.cut((lo, hi, lambda x, y, z: 0.243 + 0.12 * (z - 0.05) - np.abs(x) + 0 * y), 0.004)
    return c.mesh()


# ---- letters -----------------------------------------------------------------------------------------------------------------------------

# Capitals as strokes on a field 4 wide and 6 high
GLYPHS = {
    "A": "0020 2026 2640 1232", "B": "0006 0626 3536 3403 3103 3000", "C": "4111 1115 1545", "D": "0006 0626 2645 4541 4120 2000", "E": "0006 0636 0333 0030", "F": "0006 0636 0333",
}


def bust(k):
    k.material("bronze", "#4d4c3e", rough=0.46, metal=0.55, vary=0.16)
    k.material("stone", "#cbc3b2", rough=0.85, vary=0.12)
    k.material("letters", "#4a443b", rough=0.6, vary=0.05)
    with k.use("stone"):
        k.box(0.8, 0.7, 0.14)
        k.frustum([(-0.235, -0.215), (0.235, -0.215), (0.235, 0.215), (-0.235, 0.215)], 1.28, 0.93, 0.14)
    with k.use("bronze"), k.at(0, 0, 1.42, scale=1.30):
        bust_clay().put(k, (2600, 520, 40))


MODELS = {"bust": bust}


def main():
    a = sys.argv[1:]
    if a[:1] == ["preview"]:
        from kit.kit import preview
        views = None
        if len(a) > 4:                                             # eye x,y,z  target x,y,z  field of view, several of them divided by /
            views = [((v[0], v[1], v[2]), (v[3], v[4], v[5]), v[6]) for v in ([float(q) for q in w.split(",")] for w in a[4].split("/"))]
        return preview(MODELS[a[1]], a[2], views=views, lod=int(a[3]) if len(a) > 3 else 0, size=(480, 480))
    for name in a or MODELS:
        export(name, MODELS[name], group="props", rays=RAYS, info={"edges": EDGES.get(name, [])})


EDGES = {}

if __name__ == "__main__":
    main()
