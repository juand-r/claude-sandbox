"""Cars and the motor scooter, parked by the thousand (world/props.js) and driving in traffic (world/traffic.js).      python props/cars.py [name ...]

How a body is made.  A car is two smooth solids: the lower body up to the bonnet and the belt line, and the glass house with the roof.  Each is given by curves as in a blueprint
(profile of the bonnet, half width along the length, section of the side, nose, tail), blended with round corners: `Shell.f` is below 0 inside.  The surface is laid out flat in two charts,
the belt (a: way round the car from the middle of the front over the side to the middle of the rear, z: height) and the lid seen from above.  Windows, lamps, gaps of the doors and wheel
arches are drawn as flat shapes in these charts, which are cut along all lines and folded back onto the solid.  So every edge of a window lies on the body and the light runs smoothly over it.

Frame of the kit: nose to -y, z up; +x is the left side of the car for its driver.
Interior: the panes are opaque for the renderer; seats, steering wheel and the light from the windows on the other side are drawn into the pane in dark tones, the reflection lies over them.
Lamps are of kind "light" but with lit = 0, because parked cars are dark.  Traffic turns them on by setting `lit` in its own copy of the palette: LIT below has the values.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy.interpolate import PchipInterpolator
from shapely.geometry import LineString, Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import Kit, export  # noqa: E402
from kit.kit import _earcut  # noqa: E402

LIT = {"head": 1.6, "tail": 0.35, "brake": 1.0, "indicator_left": 1.0, "indicator_right": 1.0, "reverse": 0.8}                              # for cars that drive


# ---- curves and solids ---------------------------------------------------------------------------------------------------------------------

def smax(a, b, r):
    """The larger of two distances, with a round corner of size r."""
    h = np.maximum(r - np.abs(a - b), 0) / r
    return np.maximum(a, b) + h * h * r / 4


def curve(points):
    """Smooth line through points (t, value), level beyond its ends."""
    p = np.asarray(points, float)
    f, lo, hi = PchipInterpolator(p[:, 0], p[:, 1]), p[0, 0], p[-1, 0]
    return lambda t: f(np.clip(t, lo, hi))


def ridge(d, width):
    """Falls away on both sides of a crisp line: 0 on it, -1 far from it."""
    return np.exp(-np.abs(d) / width) - 1


def hump(d, width):
    return np.exp(-(d / width) ** 2)


class Shell:
    """A solid with its two charts.  f(x, y, z) < 0 inside.  front, rear: (x, y) of the centres of the round corners in plan; half: about half the width."""

    def __init__(self, f, front, rear, half, z0, z1, steep=0.66):
        self.f, self.front, self.rear, self.half, self.z0, self.z1, self.steep = f, front, rear, half, z0, z1, steep
        rf, rr = half - front[0], half - rear[0]
        self.l = np.cumsum([front[0], rf * math.pi / 2, rear[1] - front[1], rr * math.pi / 2, rear[0]])
        self.r = (rf, rr)

    def ray(self, a):
        a = np.asarray(a, float)
        l, (xf, yf), (xr, yr), (rf, rr) = self.l, self.front, self.rear, self.r
        t = (a - l[0]) / rf - math.pi / 2
        u = (a - l[2]) / rr
        s = np.clip((a - l[1]) / (l[2] - l[1]), 0, 1)
        which = [a <= l[0], a <= l[1], a <= l[2], a <= l[3]]
        one, zero = np.ones_like(a), np.zeros_like(a)
        ox = np.select(which, [np.maximum(a, 0), xf * one, xf + (xr - xf) * s, xr * one], np.maximum(l[4] - a, 0))
        oy = np.select(which, [yf * one, yf * one, yf + (a - l[1]), yr * one], yr)
        dx = np.select(which, [zero, np.cos(t), one, np.cos(u)], 0.0)
        dy = np.select(which, [-one, np.sin(t), zero, np.sin(u)], 1.0)
        return ox, oy, dx, dy

    def at(self, a, z):
        """Points of the belt."""
        a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
        ox, oy, dx, dy = self.ray(a)
        lo, hi = np.zeros(a.shape), np.full(a.shape, 2.2)
        for _ in range(34):
            m = (lo + hi) / 2
            inside = self.f(ox + m * dx, oy + m * dy, z) < 0
            lo, hi = np.where(inside, m, lo), np.where(inside, hi, m)
        return np.stack([ox + lo * dx, oy + lo * dy, z], -1)

    def over(self, x, y):
        """Points of the lid."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        lo, hi = np.full(x.shape, self.z0 + 0.1), np.full(x.shape, self.z1 + 0.5)
        for _ in range(34):
            m = (lo + hi) / 2
            inside = self.f(x, y, m) < 0
            lo, hi = np.where(inside, m, lo), np.where(inside, hi, m)
        return np.stack([x, y, lo], -1)

    def normal(self, p, e=0.003):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        g = np.stack([self.f(x + e, y, z) - self.f(x - e, y, z), self.f(x, y + e, z) - self.f(x, y - e, z), self.f(x, y, z + e) - self.f(x, y, z - e)], -1)
        return g / np.maximum(np.linalg.norm(g, axis=-1), 1e-12)[..., None]

    def seam(self, a):
        """Height at which the belt turns into the lid: where the surface leans back by about 40 degrees."""
        a = np.asarray(a, float)
        ox, oy, _, _ = self.ray(a)
        lo, hi = np.full(a.shape, self.z0), np.full(a.shape, self.z1)
        for _ in range(26):
            m = (lo + hi) / 2
            ok = (self.f(ox, oy, m) < -0.02) & (self.normal(self.at(a, m))[..., 2] < self.steep)
            lo, hi = np.where(ok, m, lo), np.where(ok, hi, m)
        return lo

    # places in the belt from the views of a blueprint
    def _find(self, value, z, first, last, axis, sign=1):
        a = np.linspace(first, last, 260)
        p = self.at(a, np.full(a.shape, z))[:, axis] * sign
        return float(np.interp(value * sign, np.maximum.accumulate(p), a))

    def side(self, y, z):
        return self._find(y, z, self.l[0] * 0.6, self.l[3] + self.rear[0] * 0.4, 1), z

    def nose(self, x, z):
        return (x, z) if x <= 0 else (self._find(x, z, 0, self.l[1], 0), z)

    def tail(self, x, z):
        return (self.l[4] - x, z) if x <= 0 else (self._find(x, z, self.l[2], self.l[4], 0, -1), z)


# ---- charts --------------------------------------------------------------------------------------------------------------------------------

def cut(domain, lines, regions):
    """Cuts a flat domain along lines.  regions: [(name, polygon)], the last one that covers a place counts.  -> nodes [n, 2], triangles [m, 3], index of the region of each triangle or -1"""
    parts = [domain.boundary] + [shapely.intersection(g, domain) for g in lines] + [shapely.intersection(p, domain).boundary for _, p in regions]
    net = shapely.unary_union([p for p in parts if not p.is_empty], grid_size=2e-5)
    faces = [f for f in shapely.get_parts(shapely.polygonize([net])) if f.area > 1e-8]
    faces = [f for f in faces if domain.contains(f.representative_point())]
    seen = shapely.points([f.representative_point().coords[0] for f in faces])
    label = np.full(len(faces), -1)
    for i, (_, p) in enumerate(regions):
        label[shapely.contains(p, seen)] = i
    nodes, index, tris, of = [], {}, [], []
    for f, l in zip(faces, label):
        v, t = _earcut(f)
        n = []
        for q in v:
            key = (round(q[0] * 2e4), round(q[1] * 2e4))
            if key not in index:
                index[key] = len(nodes)
                nodes.append(q)
            n.append(index[key])
        t = np.asarray(n)[t]
        tris.append(t)
        of.append(np.full(len(t), l))
    t, of = np.concatenate(tris), np.concatenate(of)
    good = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return np.array(nodes), t[good], of[good]


def ring(p):
    """Corners of a polygon, counter-clockwise, without the repeated last one."""
    return np.asarray(shapely.geometry.polygon.orient(p).exterior.coords)[:-1]


class Sheet:
    """The cut chart of a shell, folded back into space."""

    def __init__(self, shell, lid, domain, lines, regions, creases=(), fixed=None):
        self.shell, self.lid, self.names = shell, lid, [n for n, _ in regions]
        self.q, self.t, self.of = cut(domain, [*lines, *creases], regions)
        self.p = self.place(self.q)
        if fixed is not None:                                      # corners shared with the belt
            d = np.hypot(self.q[:, None, 0] - fixed[None, :, 0], self.q[:, None, 1] - fixed[None, :, 1])
            i, near = d.argmin(1), d.min(1) < 1e-4
            self.p[near] = fixed[i[near]]
        self.n = shell.normal(self.p)
        self.sharp = np.zeros(len(self.q), bool)
        if creases:
            self.sharp = shapely.distance(shapely.union_all(list(creases)), shapely.points(self.q)) < 1e-4

    def place(self, q):
        return self.shell.over(q[:, 0], q[:, 1]) if self.lid else self.shell.at(q[:, 0], q[:, 1])

    def draw(self, k, i, scale=0.12, lift=0.0):
        """Draws the triangles of region i with the current material."""
        t = self.t[self.of == i]
        if not len(t):
            return
        v, n, uv = self.p, self.n, self.q * scale
        c = self.sharp[t]
        if c.any():                                                # at a crisp line each triangle takes the direction of its own side
            m = self.q[t].mean(1)
            r, j = np.nonzero(c)
            s = self.q[t[r, j]] + (m[r] - self.q[t[r, j]]) * 0.3
            extra = self.shell.normal(self.place(s))
            t = t.copy()
            t[r, j] = len(v) + np.arange(len(r))
            v, n, uv = np.concatenate([v, self.p[self.t[self.of == i][r, j]]]), np.concatenate([n, extra]), np.concatenate([uv, s * scale])
        used, t = np.unique(t.reshape(-1), return_inverse=True)
        k.mesh(v[used] + n[used] * lift, t.reshape(-1, 3), uv[used], n[used])

    def outline(self, i):
        """Outer rings of region i with all corners of the net on them: [(chart, space, normal)]"""
        t = self.t[self.of == i]
        e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        have = {(a, b) for a, b in e}
        nxt = {a: b for a, b in e if (b, a) not in have}
        out = []
        while nxt:
            a, b = nxt.popitem()
            r = [a]
            while b != a:
                r.append(b)
                b = nxt.pop(b)
            out.append((self.q[r], self.p[r], self.n[r]))
        return out


def strip(k, a, b, na=None, closed=True):
    """Band between two lines of points of the same length (a below b, seen from outside a runs to the right)."""
    m = len(a)
    i = np.arange(m if closed else m - 1)
    j = (i + 1) % m
    f = np.concatenate([np.column_stack([i, j, j + m]), np.column_stack([i, j + m, i + m])])
    k.mesh(np.concatenate([a, b]), f, np.zeros((2 * m, 2)), None if na is None else np.concatenate([na, na]))


def turned(k, x, y, z, profile, n, mat=None, a0=0.0):
    """Body turned about the axle (along x): profile [(radius, x outwards)]; seen from outside the profile runs from the rim of the face to its middle, or round the tyre from inside to outside."""
    a = a0 + np.linspace(0, 2 * math.pi, n + 1)
    pr = np.asarray(profile, float)
    d = np.diff(pr, axis=0)
    nr = np.column_stack([d[:, 1], -d[:, 0]])                       # (radial, axial), outwards when x grows along the tread
    nr /= np.maximum(np.linalg.norm(nr, axis=1), 1e-9)[:, None]
    for i in range(len(d)):
        na = nb = nr[i]
        if i > 0 and nr[i] @ nr[i - 1] > 0.75:
            na = nr[i] + nr[i - 1]
        if i + 1 < len(d) and nr[i] @ nr[i + 1] > 0.75:
            nb = nr[i] + nr[i + 1]
        v, nn = [], []
        for (r, o), q in ((pr[i], na), (pr[i + 1], nb)):
            q = q / np.linalg.norm(q)
            v.append(np.column_stack([np.full(n + 1, x + o), y + r * np.cos(a), z + r * np.sin(a)]))
            nn.append(np.column_stack([np.full(n + 1, q[1]), q[0] * np.cos(a), q[0] * np.sin(a)]))
        j = np.arange(n)
        f = []
        if pr[i, 0] > 1e-6:
            f.append(np.column_stack([j, j + 1, j + n + 2]))
        if pr[i + 1, 0] > 1e-6:
            f.append(np.column_stack([j, j + n + 2, j + n + 1]))
        f = np.concatenate(f)
        v, nn = np.concatenate(v), np.concatenate(nn)
        p = v[f]
        if (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * nn[f].sum(1)).sum() < 0:
            f = f[:, ::-1]
        k.mesh(v, f, np.zeros((len(v), 2)), nn)
