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
    t = np.linspace(p[0, 0], p[-1, 0], 4001)
    v = PchipInterpolator(p[:, 0], p[:, 1])(t)
    return lambda q: np.interp(q, t, v)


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
        self.r, self.table = (rf, rr), None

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
        for _ in range(23):
            m = (lo + hi) / 2
            inside = self.f(ox + m * dx, oy + m * dy, z) < 0
            lo, hi = np.where(inside, m, lo), np.where(inside, hi, m)
        return np.stack([ox + lo * dx, oy + lo * dy, z], -1)

    def over(self, x, y):
        """Points of the lid."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        lo, hi = np.full(x.shape, self.z0 + 0.1), np.full(x.shape, self.z1 + 0.5)
        for _ in range(23):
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
        if self.table is None:                                     # the belt on a grid, 1 cm in height
            self.ta, self.tz = np.linspace(0, self.l[4], 360), np.arange(0.04, self.z1 + 0.6, 0.01)
            self.table = self.at(self.ta[:, None], self.tz[None])
        j = np.clip((z - self.tz[0]) / 0.01, 0, len(self.tz) - 1.001)
        m = (self.ta >= first) & (self.ta <= last)
        g = self.table[m][:, int(j):int(j) + 2, axis]
        p = (g[:, 0] + (g[:, 1] - g[:, 0]) * (j - int(j))) * sign
        return float(np.interp(value * sign, np.maximum.accumulate(p), self.ta[m]))

    def side(self, y, z):
        return self._find(y, z, self.l[0] * 0.6, self.l[3] + self.rear[0] * 0.4, 1), z

    def nose(self, x, z):
        return (x, z) if x <= 0 else (self._find(x, z, 0, self.l[1], 0), z)

    def tail(self, x, z):
        return (self.l[4] - x, z) if x <= 0 else (self._find(x, z, self.l[2], self.l[4], 0, -1), z)


# ---- charts --------------------------------------------------------------------------------------------------------------------------------

def cut(domain, lines, regions):
    """Cuts a flat domain along lines.  regions: [(name, polygon)], the last one that covers a place counts.  -> nodes [n, 2], triangles [m, 3], index of the region of each triangle or -1"""
    for name, p in regions:
        if not p.is_valid:
            raise ValueError(f"the outline of a region of {name} crosses itself: {shapely.is_valid_reason(p)}")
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


def outside(net, regions):
    """The lines of the net without their parts inside panes, lamps and wheel arches: there the corners on the edge are enough to follow the body."""
    small = shapely.union_all([p for n, p in regions if n in ("glass", "hole") or n.startswith("h/")])
    return [g for g in (shapely.difference(line, small) for line in net) if not g.is_empty]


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
        have, nxt = {(a, b) for a, b in e}, {}
        for a, b in e:
            if (b, a) not in have:
                nxt.setdefault(a, []).append(b)                    # two loops may touch at a corner
        out = []
        while nxt:
            a = next(iter(nxt))
            r, b = [], a
            while b in nxt:
                r.append(b)
                c = nxt[b].pop()
                if not nxt[b]:
                    del nxt[b]
                b = c
            if b != a and len(r) < 3:
                raise ValueError("a region without a closed outline")
            out.append((self.q[r], self.p[r], self.n[r]))
        return out


def strip(k, a, b, na=None, closed=True):
    """Band between two lines of points of the same length (a below b, seen from outside a runs to the right)."""
    m = len(a)
    i = np.arange(m if closed else m - 1)
    j = (i + 1) % m
    f = np.concatenate([np.column_stack([i, j, j + m]), np.column_stack([i, j + m, i + m])])
    k.mesh(np.concatenate([a, b]), f, np.zeros((2 * m, 2)), None if na is None else np.concatenate([na, na]))


def skin(k, a, b, out, n=None):
    """Band between two lines of points; out: the side from which it is seen."""
    m = len(a)
    i = np.arange(m - 1)
    v = np.concatenate([a, b])
    f = np.concatenate([np.column_stack([i, i + 1, i + 1 + m]), np.column_stack([i, i + 1 + m, i + m])])
    p = v[f]
    if (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) @ np.asarray(out, float)).sum() < 0:
        f = f[:, ::-1]
    k.mesh(v, f, None if n is None else np.zeros((2 * m, 2)), n)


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


# ---- materials of all cars (the same order at every level) -----------------------------------------------------------------------------------

def materials(k, paint="#ffffff", rim="#a9acaf", metal=0.25, low="#f2f0ec", plate="#e9e9e4", roof=None, trim="#1b1c1e", tint=True):
    # The colour comes from the copy, which is multiplied with the base: white here, so that a red car is as red as its entry in prop_kinds.TINTS
    m = k.material
    m("paint", paint, rough=0.17, metal=metal, vary=0.02, tint=tint)
    m("paint_low", low, rough=0.34, metal=metal, vary=0.06, tint=tint)                                    # dust and dried spray above the sills
    m("roof", roof or paint, rough=0.17, metal=metal, vary=0.02, tint=tint and roof is None)
    m("trim", trim, rough=0.62, vary=0.05)                                                                      # unpainted plastic
    m("gap", "#060606", rough=0.9, vary=0.0)
    m("gloss", "#0c0d0e", rough=0.14, vary=0.0)
    m("chrome", "#c9ccce", rough=0.12, metal=1.0, vary=0.02)
    m("glass", "#0b0f11", rough=0.05, kind="glass", vary=0.0)
    m("glass_far", "#272d2f", rough=0.05, kind="glass", vary=0.02)                                              # daylight that comes through from the other side
    m("glass_seat", "#17191b", rough=0.05, kind="glass", vary=0.0)
    m("rubber", "#1a1a1b", rough=0.9, vary=0.08)
    m("rim", rim, rough=0.32, metal=0.7, vary=0.03)
    m("rim_dark", "#16171a", rough=0.6, vary=0.05)
    m("disc", "#77797b", rough=0.4, metal=0.8, vary=0.1)
    m("lamp", "#59606a", rough=0.05, kind="glass", vary=0.0)                                                    # clear cover over a reflector
    m("lamp_dark", "#101215", rough=0.05, kind="glass", vary=0.0)
    m("head", "#dfe6ec", rough=0.08, kind="light", lit=0.0, vary=0.0)
    m("tail_glass", "#4a0609", rough=0.06, kind="glass", vary=0.0)
    m("tail", "#a01014", rough=0.10, kind="light", lit=0.0, vary=0.0)
    m("brake", "#b0181a", rough=0.10, kind="light", lit=0.0, vary=0.0)
    m("indicator_left", "#d07a1c", rough=0.10, kind="light", lit=0.0, vary=0.0)
    m("indicator_right", "#d07a1c", rough=0.10, kind="light", lit=0.0, vary=0.0)
    m("reverse", "#cfd2d2", rough=0.10, kind="light", lit=0.0, vary=0.0)
    m("plate", plate, rough=0.45, vary=0.01)
    m("plate_blue", "#1c3f94", rough=0.45, vary=0.0)
    m("ink", "#0d0d0e", rough=0.6, vary=0.0)
    m("under", "#0e0e0f", rough=0.95, vary=0.0)


# ---- parts that all cars share ---------------------------------------------------------------------------------------------------------------

def wheel(k, x, y, r, width=0.205, rim=0.62, style="five", n=18):
    """Wheel whose outer side lies at x (axle along x, seen from +x).  rim: radius of the rim as a share of r."""
    q = r * rim
    z = r
    if k.lod == 1:
        with k.use("rubber"):
            turned(k, x, y, z, [(r, -width), (r, -0.02), (q, 0.0)], 8)
        with k.use("rim"):
            turned(k, x, y, z, [(q, 0.0), (0, -0.05)], 8)
        return
    with k.use("rubber"):
        turned(k, x, y, z, [(r, -width), (r, -0.030), (r - 0.022, -0.004), (q + 0.006, -0.010)], n)
    steel = style in ("steel", "cover")
    with k.use("rim"):
        turned(k, x, y, z, [(q + 0.006, -0.012), (q - 0.014, -0.012)] + ([] if steel else [(q - 0.024, -0.12)]), n)
    if steel:
        with k.use("rim"):
            turned(k, x, y, z, [(q - 0.014, -0.012), (q * 0.74, -0.042), (q * 0.36, -0.014)], n)
        with k.use("chrome" if style == "steel" else "rim"):
            turned(k, x, y, z, [(q * 0.37, -0.020), (q * 0.30, -0.002), (0, 0.004)], 8)
        with k.use("rim_dark"):                                    # openings in the disc, or the slits of a plastic cover
            m = 8 if style == "steel" else 12
            for i in range(m):
                blade(k, x, y, z, 2 * math.pi * i / m, q * 0.68, q * 0.84, 0.045 if style == "steel" else 0.02, 0.05 if style == "steel" else 0.03, -0.030, -0.040, sides=False)
        return
    with k.use("rim_dark"):
        turned(k, x, y, z, [(q - 0.024, -0.12), (0, -0.115)], n)
    with k.use("disc"):
        turned(k, x, y, z, [(q * 0.80, -0.085), (q * 0.36, -0.083)], 12)
    with k.use("rim"):
        if style == "five":
            for i in range(5):
                blade(k, x, y, z, 2 * math.pi * i / 5 + 0.3, 0.03, q - 0.016, 0.075, 0.052, -0.022, -0.012)
        elif style == "ten":
            for i in range(10):
                blade(k, x, y, z, 2 * math.pi * i / 10 + 0.1, 0.04, q - 0.016, 0.030, 0.024, -0.018, -0.012)
        else:                                                      # y: pairs of spokes that open towards the rim
            for i in range(5):
                for s in (-1, 1):
                    blade(k, x, y, z, 2 * math.pi * i / 5 + 0.3, 0.03, q - 0.016, 0.036, 0.026, -0.020, -0.012, turn=0.20 * s)
        turned(k, x, y, z, [(q * 0.27, -0.030), (q * 0.22, -0.010), (0, -0.008)], 8)


def blade(k, x, y, z, a, r0, r1, w0, w1, x0, x1, turn=0.0, sides=True):
    """One spoke: from radius r0 (width w0, height x0) to r1; turn: angle by which its outer end is ahead."""
    def p(r, w, o, t):
        c, s = math.cos(t), math.sin(t)
        return [x + o, y + r * c - w * s, z + r * s + w * c]
    b = a + turn
    v = [p(r0, w0 / 2, x0, a), p(r0, -w0 / 2, x0, a), p(r1, -w1 / 2, x1, b), p(r1, w1 / 2, x1, b)]
    f = [[1, 2, 3], [1, 3, 0]]
    if sides:
        v += [[q[0] - 0.035, q[1], q[2]] for q in v]
        f += [[1, 5, 6], [1, 6, 2], [3, 7, 4], [3, 4, 0]]
    v = np.array(v)
    f = np.array(f)
    if np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])[0] < 0:
        f = f[:, ::-1]
    k.mesh(v, f)


STROKES = {                                                        # letters of number plates as lines in a field of 1 x 1.6
    "K": [((0, 0), (0, 1.6)), ((0.05, 0.75), (0.95, 1.6)), ((0.3, 0.95), (1, 0))], "L": [((0, 0), (0, 1.6)), ((0, 0.07), (0.9, 0.07))], "T": [((0.5, 0), (0.5, 1.6)), ((0, 1.53), (1, 1.53))],
    "V": [((0, 1.6), (0.5, 0)), ((0.5, 0), (1, 1.6))], "H": [((0, 0), (0, 1.6)), ((1, 0), (1, 1.6)), ((0, 0.8), (1, 0.8))], "N": [((0, 0), (0, 1.6)), ((1, 0), (1, 1.6)), ((0, 1.6), (1, 0))],
    "I": [((0.5, 0), (0.5, 1.6))], "F": [((0, 0), (0, 1.6)), ((0, 1.53), (0.9, 1.53)), ((0, 0.85), (0.75, 0.85))], "E": [((0, 0), (0, 1.6)), ((0, 1.53), (0.9, 1.53)), ((0, 0.8), (0.75, 0.8)), ((0, 0.07), (0.9, 0.07))],
    "X": [((0, 0), (1, 1.6)), ((0, 1.6), (1, 0))], "Z": [((0, 1.53), (1, 1.53)), ((1, 1.6), (0, 0)), ((0, 0.07), (1, 0.07))], "M": [((0, 0), (0, 1.6)), ((1, 0), (1, 1.6)), ((0, 1.6), (0.5, 0.6)), ((0.5, 0.6), (1, 1.6))],
    "P": [((0, 0), (0, 1.6)), ((0, 1.53), (0.9, 1.53)), ((0.9, 1.6), (0.9, 0.7)), ((0, 0.75), (0.95, 0.75))], "R": [((0, 0), (0, 1.6)), ((0, 1.53), (0.9, 1.53)), ((0.9, 1.6), (0.9, 0.75)), ((0, 0.8), (0.95, 0.8)), ((0.35, 0.8), (1, 0))],
    "S": [((1, 1.53), (0.05, 1.53)), ((0.05, 1.6), (0.05, 0.75)), ((0, 0.82), (1, 0.82)), ((0.95, 0.85), (0.95, 0)), ((0, 0.07), (1, 0.07))], "U": [((0, 0), (0, 1.6)), ((1, 0), (1, 1.6)), ((0, 0.07), (1, 0.07))],
    "A": [((0, 0), (0.5, 1.6)), ((0.5, 1.6), (1, 0)), ((0.2, 0.55), (0.8, 0.55))], "-": [((0.25, 0.8), (0.75, 0.8))], " ": [],
    "1": [((0.6, 0), (0.6, 1.6)), ((0.2, 1.25), (0.6, 1.6))], "7": [((0, 1.53), (1, 1.53)), ((1, 1.6), (0.35, 0))], "4": [((0.75, 0), (0.75, 1.6)), ((0.75, 1.6), (0, 0.5)), ((0, 0.45), (1, 0.45))],
    "2": [((0, 1.53), (0.95, 1.53)), ((0.95, 1.53), (0.95, 0.85)), ((0.95, 0.85), (0.02, 0.1)), ((0, 0.07), (1, 0.07))], "3": [((0, 1.53), (0.95, 1.53)), ((0.95, 1.53), (0.95, 0.07)), ((0.2, 0.82), (0.95, 0.82)), ((0, 0.07), (0.95, 0.07))],
}


def number_plate(k, text, y, z, lean=0.0, back=False, w=0.52, h=0.11, lines=1):
    """Number plate in the plane y, middle at height z.  back: looks to +y.  lean: degrees by which its top leans back."""
    with k.at(0, y, z, yaw=180 if back else 0):
        with k.at(0, 0, 0, pitch=0):
            t = math.tan(math.radians(lean))
            q = lambda x0, z0, x1, z1, o: k.face([(x0, t * z0 - o, z0), (x1, t * z0 - o, z0), (x1, t * z1 - o, z1), (x0, t * z1 - o, z1)])
            with k.use("plate"):
                q(-w / 2, -h / 2, w / 2, h / 2, 0.0)
            if k.lod:
                return
            with k.use("trim"):
                q(-w / 2 - 0.008, -h / 2 - 0.012, w / 2 + 0.008, h / 2 + 0.008, -0.002)
            band = 0.042
            with k.use("plate_blue"):
                q(-w / 2 + 0.003, -h / 2 + 0.003, -w / 2 + band, h / 2 - 0.003, 0.0012)
            size, step = 0.046, 0.0625
            x0 = -w / 2 + band + (w - band - step * len(text)) / 2 + (step - size) / 2
            with k.use("ink"):
                for i, c in enumerate(text):
                    for (ax, az), (bx, bz) in STROKES[c]:
                        a = np.array([x0 + i * step + ax * size, (az - 0.8) * size])
                        b = np.array([x0 + i * step + bx * size, (bz - 0.8) * size])
                        d = (b - a) / np.linalg.norm(b - a) * 0.0055
                        s = np.array([d[1], -d[0]])
                        p = [a + s, b + s, b - s, a - s]
                        k.face([(u, t * v - 0.0014, v) for u, v in p])


def outline_loft(k, rings, cap=(True, True)):
    """Smooth skin over closed rings of points [m, n, 3]; the caps are flat."""
    r = np.asarray(rings, float)
    m, n, _ = r.shape
    v = r.reshape(-1, 3)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij")
    i, j = i.reshape(-1), j.reshape(-1)
    h = (j + 1) % n
    f = np.concatenate([np.column_stack([i * n + j, i * n + h, (i + 1) * n + h]), np.column_stack([i * n + j, (i + 1) * n + h, (i + 1) * n + j])])
    p = v[f]
    fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    if (fn * (p.mean(1) - v.mean(0))).sum() < 0:
        f, fn = f[:, ::-1], -fn
    nn = np.zeros_like(v)
    for c in range(3):
        np.add.at(nn, f[:, c], fn)
    nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
    k.mesh(v, f, np.zeros((len(v), 2)), nn)
    for e, on in ((0, cap[0]), (m - 1, cap[1])):
        if on:
            c = r[e].mean(0)
            t = np.column_stack([np.zeros(n, int), 1 + np.arange(n), 1 + (np.arange(n) + 1) % n])
            w = np.concatenate([[c], r[e]])
            if np.cross(w[t[0, 1]] - c, w[t[0, 2]] - c) @ (c - v.mean(0)) < 0:
                t = t[:, ::-1]
            k.mesh(w, t)


def squircle(n, w, h, power=3.0, turn=0.0):
    """Points of a rounded rectangle w x h."""
    t = np.linspace(0, 2 * math.pi, n, endpoint=False) + turn
    c, s = np.cos(t), np.sin(t)
    return np.column_stack([np.sign(c) * np.abs(c) ** (2 / power) * w / 2, np.sign(s) * np.abs(s) ** (2 / power) * h / 2])


def mirror(k, x, y, z, w=0.20, h=0.135, d=0.10, mat="paint", foot=0.10):
    """Wing mirror on the side of +x; x: a little inside the door."""
    if k.lod == 1:
        with k.use(mat):
            k.mesh([[x, y, z - h / 2], [x + w, y, z - h / 2], [x + w, y, z + h / 2], [x, y, z + h / 2], [x + w * 0.4, y - d, z]], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 3], [1, 3, 2]])
        return
    c = x + 0.03 + w / 2
    r = []
    for t, s in ((0.03, 0.97), (0.0, 1.0), (-0.55 * d, 0.86), (-d, 0.40)):
        q = squircle(9, w * s, h * s, 3.2, 0.2)
        r.append(np.column_stack([c + q[:, 0] - (1 - s) * w * 0.12, np.full(9, y + t) + q[:, 0] * 0.12, z + q[:, 1]]))
    with k.use(mat):
        outline_loft(k, r, (False, True))
    with k.use("trim"):
        outline_loft(k, [r[0], np.column_stack([c + (r[0][:, 0] - c) * 0.93, r[0][:, 1] - 0.006, z + (r[0][:, 2] - z) * 0.93])], (False, False))
        k.beam((x - 0.03, y - 0.01, z - h * 0.42), (x + 0.07, y - 0.02, z - h * 0.33), 0.07, 0.035)
    with k.use("glass_far"):
        q = np.column_stack([c + (r[0][:, 0] - c) * 0.93, r[0][:, 1] - 0.006, z + (r[0][:, 2] - z) * 0.93])
        k.mesh(np.concatenate([[q.mean(0)], q]), [[0, 1 + (i + 1) % 9, 1 + i] for i in range(9)])


# ---- a car -----------------------------------------------------------------------------------------------------------------------------------

class Car:
    """Numbers of one car (metres; y from the nose at -L/2 to the tail at L/2) and the drawing of what all have in common.  See the models below for what each number means."""
    # shape
    crown, bow_nose, bow_tail, bow_power = 0.09, 0.22, 0.12, 2.3
    r_nose, r_tail, r_shoulder = 0.26, 0.22, 0.08
    corner_nose, corner_tail = 0.42, 0.36                          # radius of the fan of rays round the corners (chart only)
    section = [(0.14, -0.075), (0.24, -0.030), (0.42, -0.008), (0.62, 0.0), (0.80, -0.012), (0.95, -0.05)]                                    # height, half width against the widest place
    plan = [(-1.0, -0.075), (-0.80, -0.025), (-0.55, 0.0), (0.45, 0.0), (0.75, -0.02), (1.0, -0.075)]                                         # place along the length (-1 nose .. 1 tail), half width
    crease = None                                                  # [(y, z)], how proud, how wide: line along the side
    scoop = (0.014, 0.33, 0.10)                                    # hollow above the sill: depth, height, width
    flare = 0.014
    hood_ridge = None                                              # [(y, x)], depth, width
    sill = 0.20
    low = 0.36
    # house
    r_pillar, r_rear, r_roof = 0.11, 0.11, 0.10
    house_bow, house_bow_rear, house_crown, house_belly = 0.16, 0.10, 0.06, 0.022
    house_plan = [(-1.0, -0.03), (-0.2, 0.0), (0.4, -0.01), (1.0, -0.07)]
    # equipment
    wheel_style, rim, tread, text = "five", 0.64, 0.205, "KLV-174"
    mirror_size, mirror_mat = (0.20, 0.135, 0.10), "paint"
    handle, wiper, antenna, rear_wiper = 0.80, True, True, False
    paint = {}
    split = 14                                                     # number of parts of the side

    def __init__(self):
        self.y0, self.y1 = -self.L / 2, self.L / 2
        self.arch = getattr(self, "arch", self.R + 0.05)
        half = self.W / 2
        top, sec, plan, nose, tail = curve(self.top), curve(self.section), curve([(q * self.L / 2, d) for q, d in self.plan]), curve(self.nose_line), curve(self.tail_line)
        cr = None if self.crease is None else (curve(self.crease[0]), self.crease[1], self.crease[2])
        hr = None if self.hood_ridge is None else (curve(self.hood_ridge[0]), self.hood_ridge[1], self.hood_ridge[2], self.hood_ridge[0][-1][0])
        k = {"bn": self.bow_nose, "bt": self.bow_tail}

        def body(x, y, z):
            x = np.abs(x)
            w = half + plan(y) + sec(z)
            if cr:
                w = w + cr[1] * ridge(z - cr[0](y), cr[2]) + cr[1]
            d, zc, zw = self.scoop
            mid = hump(y - (self.front + self.back) / 2, (self.back - self.front) * 0.36)
            w = w - d * hump(z - zc, zw) * mid
            for c in (self.front, self.back):
                w = w + self.flare * hump(np.hypot(y - c, z - self.R) - self.arch, 0.09) * (z > self.R - 0.15)
            t = top(y) - self.crown * x * x
            if hr:
                t = t + hr[1] * (ridge(x - hr[0](y), hr[2]) + 1) * np.clip((hr[3] - y) / 0.2, 0, 1)
            u = x ** self.bow_power
            plan_ = smax(smax(x - w, nose(z) + k["bn"] * u - y, self.r_nose), y - tail(z) + k["bt"] * u, self.r_tail)
            return smax(plan_, z - t, self.r_shoulder)

        self.body = Shell(body, (half - self.corner_nose, self.y0 + self.corner_nose), (half - self.corner_tail, self.y1 - self.corner_tail), half, self.sill - 0.02, max(z for _, z in self.top) + 0.02)
        (yb, zb), (yt, zt) = self.screen                           # windscreen: foot and head in the middle of the car
        (rt, rzt), (rb, rzb) = self.rear_glass                     # rear window: head and foot
        roof, hp = curve(self.roof), curve([(yb + (rb - yb) * (q + 1) / 2, d) for q, d in self.house_plan])
        (z_lo, w_lo), (z_hi, w_hi) = self.house
        cf, cr_ = math.hypot(yt - yb, zt - zb), math.hypot(rb - rt, rzt - rzb)

        def house(x, y, z):
            x = np.abs(x)
            s = (z - z_lo) / (z_hi - z_lo)
            w = w_lo + (w_hi - w_lo) * s + self.house_belly * 4 * s * (1 - s) + hp(y)
            u = x * x
            front = ((yb + (yt - yb) * (z - zb) / (zt - zb)) + self.house_bow * u - y) * (zt - zb) / cf
            rear = (y - (rb + (rt - rb) * (z - rzb) / (rzt - rzb)) + self.house_bow_rear * u) * (rzt - rzb) / cr_
            lean = math.cos(math.atan2(w_lo - w_hi, z_hi - z_lo))
            a = smax(smax((x - w) * lean, front, self.r_pillar), rear, self.r_rear)
            return smax(a, z - (roof(y) - self.house_crown * u), self.r_roof)

        fy, ry = (yb + yt) / 2 + 0.30, (rb + rt) / 2 - 0.22
        self.house_shell = Shell(house, (w_lo - 0.30, fy), (w_lo - 0.26, ry), w_lo, z_lo - 0.10, max(z for _, z in self.roof), steep=0.92)
        self.belt_at = top

    # ---- charts ----
    def belt(self, shell, a, bottom, z, regions, lines=(), creases=()):
        """Belt of a shell: a: places round the car at which it is divided, bottom: height of its lower edge, z: heights of the lines that run along it."""
        a = np.unique(np.round(a, 5))
        top = shell.seam(a)
        low = np.array([bottom(q) for q in a]) if callable(bottom) else np.full(len(a), bottom)
        dom = Polygon([*zip(a, low), *zip(a[::-1], top[::-1])])
        net = [LineString([(q, 0), (q, 3)]) for q in a] + [LineString([(a[0] - 1, h), (a[-1] + 1, h)]) for h in z]
        s = Sheet(shell, False, dom, outside(net, regions) + list(lines), regions, creases)
        on = np.abs(s.q[:, 1] - np.interp(s.q[:, 0], a, top)) < 1e-4
        o = np.argsort(s.q[on][:, 0])
        return s, s.p[on][o]

    def lid(self, shell, rim, x, regions, lines=(), creases=(), step=1):
        """Lid of a shell inside the upper edge of its belt."""
        r = rim[:, :2].copy()
        r[0, 0] = r[-1, 0] = 0
        dom = Polygon(r)
        across = [LineString([(-0.1, q[1]), (2, q[1])]) for q in r[1:-1:step] if q[0] > 0.80 * r[:, 0].max()]
        net = across + [LineString([(q, -9), (q, 9)]) for q in x]
        fixed = rim.copy()
        fixed[0, 0] = fixed[-1, 0] = 0
        return Sheet(shell, True, dom, outside(net, regions) + list(lines), regions, creases, fixed=fixed)

    def places(self, shell, corner, sides, middle=1):
        """Division of a belt: `corner` parts in each corner, `sides`: y of the lines on the side."""
        l = shell.l
        side = l[1] + np.asarray(sides) - shell.front[1]
        side = side[(side > l[1] + 0.05) & (side < l[2] - 0.05)]
        return np.concatenate([np.linspace(0, l[0], middle + 1), np.linspace(l[0], l[1], corner + 1), side, np.linspace(l[2], l[3], corner + 1), np.linspace(l[3], l[4], middle + 1)])

    # ---- drawing ----
    def __call__(self, k):
        materials(k, **self.paint)
        if k.lod == 2:
            return self.far(k)
        with k.nocollide():
            self.draw_body(k)
            self.draw_house(k)
            self.draw_parts(k)

    def gap(self, points, w=0.0035):
        return LineString(points).buffer(w, cap_style="flat", join_style="mitre")

    def arches(self):
        S = self.body.side
        n = 6
        out = []
        for c in (self.front, self.back):
            t = np.linspace(-0.62, math.pi + 0.62, n if self.lod else 11)
            p = [(c + self.arch * math.cos(u), self.R + self.arch * math.sin(u)) for u in t]
            out.append(Polygon([S(y, max(z, 0.05)) for y, z in p]))
        return out

    def draw_body(self, k):
        self.lod = k.lod
        b = self.body
        S, F, K = b.side, b.nose, b.tail
        full = k.lod == 0
        ys = np.linspace(b.front[1], b.rear[1], (self.split if full else 5) + 1)[1:-1]
        a = self.places(b, 4 if full else 2, ys, 2 if full else 1)
        reg = [("paint_low", box(-1, 0, 20, self.low))]
        lines, creases = [], []
        given = self.regions(S, F, K, full)
        reg += given
        if self.crease is not None and full:
            c = [(y, z) for y, z in self.crease[0]]
            creases.append(LineString([S(y, float(curve(self.crease[0])(y))) for y in np.linspace(c[0][0], c[-1][0], 11)]))
        if full:
            reg += [("gap", self.gap(g)) for g in self.gaps(S, F, K)]
        for way, h in ((F, self.plate_front), (K, self.plate_rear)):                                             # edges behind the number plates, so that the body does not come through them
            if h and full:
                lines += [LineString([way(-0.1, h + d), way(0.27, h + d)]) for d in (-0.055, 0.055)]
        reg += [("hole", p) for p in self.arches()]
        sheet, rim = self.belt(b, a, self.sill, self.levels if full else [self.low, 0.62], reg, lines, creases)
        self.sheet = sheet
        lid_reg = self.lid_regions(full)
        hs = self.house_shell
        m = 18 if full else 9
        foot = hs.at(np.linspace(0, hs.l[4], m), np.full(m, self.house[0][0]))[:, :2]
        inner = Polygon([*foot, (-0.2, foot[-1][1]), (-0.2, foot[0][1])]).buffer(-0.035)
        lid_reg.append(("hole", inner))
        lid_crease = []
        if self.hood_ridge is not None and full:
            lid_crease = [LineString([(x, y) for y, x in self.hood_ridge[0]])]
        lid = self.lid(b, rim, (0.25, 0.5) if full else (0.4,), lid_reg, creases=lid_crease, step=1 if full else 2)
        self.lid_sheet = lid
        for s in k.mirrored("x"):
            self.paint_sheet(k, sheet, s)
            self.paint_sheet(k, lid, s)
            self.wells(k, sheet)
        with k.use("under"):
            w, u = self.W / 2 - 0.12, self.sill + 0.01
            k.face([(-w, self.y1 - 0.40, u), (w, self.y1 - 0.40, u), (w, self.y0 + 0.45, u), (-w, self.y0 + 0.45, u)])

    def paint_sheet(self, k, sheet, s, base="paint"):
        sinks = {}
        for i, name in enumerate(["", *sheet.names]):
            i -= 1
            name = name or base
            if name == "hole":
                continue
            if "/" in name:                                        # "group/material": lies behind the surface, under a clear cover
                sinks.setdefault(name.split("/")[0], []).append((i, name.split("/")[1]))
                continue
            with k.use(self.sided(name, s)):
                sheet.draw(k, i)
        for group in sinks.values():
            for i, name in group:
                with k.use(self.sided(name, s)):
                    sheet.draw(k, i, lift=-0.028)
            joined = Sheet.__new__(Sheet)
            joined.q, joined.p, joined.n = sheet.q, sheet.p, sheet.n
            ids = [i for i, _ in group]
            joined.t, joined.of = sheet.t[np.isin(sheet.of, ids)], np.zeros(int(np.isin(sheet.of, ids).sum()), int)
            with k.use("gloss"):
                for _, p, n in joined.outline(0):
                    strip(k, p, p - n * 0.028)

    @staticmethod
    def sided(name, s):
        return name if name != "indicator" else "indicator_left" if s > 0 else "indicator_right"

    def wells(self, k, sheet):
        """Dark wheel houses behind the arches."""
        for c, poly in zip((self.front, self.back), self.arches()):
            on = shapely.distance(poly.boundary, shapely.points(sheet.q)) < 2e-4
            p = sheet.p[on]
            t = np.arctan2(p[:, 2] - self.R, p[:, 1] - c)
            t = np.where(t < -math.pi / 2, t + 2 * math.pi, t)
            p = p[np.argsort(t)]
            if k.lod:
                p = np.concatenate([p[:-1:2], p[-1:]])
            q = p.copy()
            q[:, 0] = self.W / 2 - 0.27
            with k.use("under"):
                strip(k, p, q, closed=False)
                m = len(q)
                mid = np.array([[q[0, 0], c, self.R - 0.1]])
                k.mesh(np.concatenate([mid, q]), [[0, i + 1, i + 2] for i in range(m - 1)])

    def draw_house(self, k):
        h = self.house_shell
        S, F, K = h.side, h.nose, h.tail
        full = k.lod == 0
        zb = self.house[0][0]
        ys = np.linspace(h.front[1], h.rear[1], (5 if full else 3) + 1)[1:-1]
        a = self.places(h, 3 if full else 2, ys, 2 if full else 1)
        reg = self.windows(S, F, K, full)
        foot = lambda q: float(self.belt_at(float(h.at(q, zb)[1]))) - 0.06
        z = (np.linspace(self.house[0][0], self.house[1][0], 4)[1:-1]) if full else []
        lines = []
        sheet, rim = self.belt(h, a, foot, z, reg, lines)
        lid = self.lid(h, rim, (0.3,) if full else (0.3,), self.roof_regions(full), step=1 if full else 2)
        for s in k.mirrored("x"):
            self.paint_sheet(k, sheet, s, base=self.house_paint)
            self.paint_sheet(k, lid, s, base="roof")
        self.house_sheet, self.house_lid = sheet, lid

    house_paint = "paint"

    def pane(self, poly, full, far=None, seats=(), frame=0.022, frame_mat="trim"):
        """Regions of a window: its frame, the dark pane, the light from the other side, seats in front of it."""
        poly = Polygon(poly) if not isinstance(poly, Polygon) else poly
        out = [(frame_mat, poly.buffer(frame, join_style="mitre"))] if frame and full else []
        out.append(("glass", poly))
        if full and far is not None:
            out.append(("glass_far", Polygon(far).buffer(0).intersection(poly.buffer(-0.012))))
            out += [("glass_seat", Polygon(q).buffer(0).intersection(poly.buffer(-0.004))) for q in seats]
        return [(m, p) for m, p in out if not p.is_empty]

    def seat(self, S, y, z):
        """Backrest and headrest seen from the side: y of the middle of the headrest, z of its top."""
        q = [(y - 0.24, z - 0.52), (y - 0.10, z - 0.20), (y - 0.055, z - 0.165), (y - 0.065, z - 0.01), (y + 0.055, z - 0.01), (y + 0.065, z - 0.165), (y + 0.10, z - 0.22), (y + 0.06, z - 0.52)]
        return [S(a, b) for a, b in q]

    # ---- windows, from a few numbers ----
    screen_half, rear_half, screen_foot = (0.655, 0.555), (0.60, 0.53), 0.03                                      # half widths of the panes below and above; height of the pane above its foot
    dlo = None                                                     # [(y, z)]: outline of all side windows together
    pillars = ()                                                   # [(y below, y above, half width)] of black pillars between the side windows
    seats = ()                                                     # [(y, z of the top)] of headrests seen through the side
    frame_mat = "trim"

    def windows(self, S, F, K, full):
        (yb, zb), (yt, zt) = self.screen
        (w0, w1), f = self.screen_half, self.screen_foot
        h = zt - zb
        ws = [F(-1, zb + f), F(0.62 * w0, zb + f + 0.005), F(w0, zb + f + 0.02), F(w1, zt - 0.032), F(0.63 * w1, zt - 0.010), F(-1, zt - 0.003)]
        out = self.pane(ws, full, far=[F(-1, zb + 0.44 * h), F(0.80 * w0, zb + 0.44 * h), F(0.85 * w1, zt - 0.15 * h), F(-1, zt - 0.09 * h)], frame=0.018, frame_mat="gloss",
                        seats=[[F(0.20, zb), F(0.21, zb + 0.50 * h), F(0.27, zb + 0.56 * h), F(0.285, zb + 0.77 * h), F(0.40, zb + 0.77 * h), F(0.42, zb + 0.56 * h), F(0.49, zb + 0.48 * h), F(0.52, zb)],
                               [F(-1, zb), F(w0, zb), F(w0, zb + 0.26 * h), F(0.2, zb + 0.29 * h), F(-1, zb + 0.25 * h)], [F(-1, zt - 0.19 * h), F(0.10, zt - 0.19 * h), F(0.10, zt - 0.07 * h), F(-1, zt - 0.07 * h)]])
        if self.dlo:
            side = Polygon([S(y, z) for y, z in self.dlo])
            z0, z1 = min(z for _, z in self.dlo), max(z for _, z in self.dlo)
            y0, y1 = min(y for y, _ in self.dlo), max(y for y, _ in self.dlo)
            zq = z0 + 0.26 * (z1 - z0)
            far = [S(y0, zq), S(y1, zq + 0.03), S(y1, z1 - 0.05), S(y0 + 0.3, z1 - 0.045)]
            out += self.pane(side, full, far=far, seats=[self.seat(S, y, z) for y, z in self.seats], frame_mat=self.frame_mat)
            for a, b, w in self.pillars:
                out.append(("gloss", Polygon([S(a - w, z0 - 0.05), S(a + w, z0 - 0.05), S(b + w * 0.9, z1 + 0.1), S(b - w * 0.9, z1 + 0.1)]).intersection(side.buffer(0.004))))
        if self.rear_half:
            (_, zt), (_, zb) = self.rear_glass
            (w0, w1), h = self.rear_half, zt - zb
            f = self.rear_foot
            out += self.pane([K(-1, zb + f), K(w0, zb + f + 0.01), K(w1, zt - 0.045), K(-1, zt - 0.025)], full, far=[K(-1, zb + 0.5 * h), K(0.85 * w0, zb + 0.5 * h), K(0.87 * w1, zt - 0.17 * h), K(-1, zt - 0.12 * h)], frame=0.018, frame_mat="gloss",
                             seats=[[K(0.18, zb), K(0.20, zb + 0.66 * h), K(0.40, zb + 0.66 * h), K(0.43, zb)]])
        return out

    rear_foot = 0.055

    # ---- lamps ----
    def head_lamp(self, shape, a, ra, b, rb, turn, full):
        """a, b: middles of the two reflectors, turn: of the indicator."""
        if not full:
            return [("lamp", shape)]
        out = [("h/lamp_dark", shape)]
        inner = shape.buffer(-0.008)
        for q, r in ((a, ra), (b, rb)):
            out += [("h/lamp", disc(q, r, 10).intersection(inner)), ("h/head", disc(q, r * 0.62, 8).intersection(inner))]
        low = shape.intersection(shapely.affinity.translate(shape, 0, 0.016)).symmetric_difference(shape).intersection(box(-9, 0, 20, a[1])).buffer(-0.0015)
        big = max(shapely.get_parts(low), key=lambda p: p.area)
        out.append(("h/head", big.simplify(0.002)))
        out.append(("h/indicator", disc(turn, 0.026, 6).intersection(inner)))
        return out

    def tail_lamp(self, shape, full):
        if not full:
            return [("tail_glass", shape)]
        x0, z0, x1, z1 = shape.bounds
        inner, h, w = shape.buffer(-0.010, join_style="mitre"), z1 - z0, x1 - x0
        band = lambda a, b: inner.intersection(box(x0, z0 + a * h, x1, z0 + b * h))
        out = [("tail_glass", shape), ("tail", band(0.62, 0.86)), ("brake", band(0.36, 0.56).intersection(box(x0, 0, x0 + 0.62 * w, 3)))]
        low = band(0.08, 0.30)
        m = x0 + 0.60 * w
        return out + [("indicator", low.intersection(box(x0, 0, m, 3))), ("reverse", low.intersection(box(m + 0.01, 0, x1, 3)))]


    def lid_regions(self, full):
        return []

    def roof_regions(self, full):
        return []

    def draw_parts(self, k):
        b, h, full = self.body, self.house_shell, k.lod == 0
        for s in k.mirrored("x"):
            for y in (self.front, self.back):
                wheel(k, self.W / 2 - 0.018, y, self.R, self.tread, self.rim, self.wheel_style)
            if self.mirror_at:
                y, z = self.mirror_at
                x = float(b.at(*map(np.array, b.side(y, min(z, float(self.belt_at(y)) - 0.05))))[0]) - 0.05
                mirror(k, x, y, z, *self.mirror_size, mat=self.mirror_mat)
            if full:
                for y, z in self.handles:
                    p = b.at(*map(np.array, b.side(y, z)))
                    x = float(p[0])
                    with k.use(self.handle_mat):
                        o, w, t = 0.030, 0.095, 0.015
                        v = [(x - 0.01, y - w, z - t), (x - 0.01, y + w, z - t), (x - 0.01, y + w, z + t), (x - 0.01, y - w, z + t), (x + o, y - w + 0.02, z - t * 0.8), (x + o, y + w - 0.02, z - t * 0.8), (x + o, y + w - 0.02, z + t), (x + o, y - w + 0.02, z + t)]
                        k.mesh(v, [[4, 5, 6], [4, 6, 7], [3, 7, 6], [3, 6, 2], [0, 4, 7], [0, 7, 3], [1, 2, 6], [1, 6, 5]])
        zp, zr = self.plate_front, self.plate_rear
        if zp:
            self.plate_on(k, 0.0, zp)
        self.plate_on(k, b.l[4], zr)
        if full and self.wiper:
            self.wipers(k)
        if full and self.antenna:
            y, z = self.fin
            with k.use("roof"):
                v = [(-0.03, y - 0.07, z - 0.01), (0.03, y - 0.07, z - 0.01), (0.03, y + 0.08, z - 0.01), (-0.03, y + 0.08, z - 0.01), (0, y + 0.075, z + 0.055)]
                k.mesh(v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
        self.extra(k)

    handle_mat = "paint"

    def plate_on(self, k, a, z, w=0.52, h=0.11):
        """Number plate that lies on the body at the place a of the belt, height z."""
        p = self.body.at(np.full(9, a), z + np.linspace(-0.55, 0.55, 9) * h)
        back = a > 1
        d = p[:, 1] if back else -p[:, 1]                           # how far each height stands out
        t = float(np.clip((d[0] - d[-1]) / (1.1 * h), -0.35, 0.6))           # leaning back
        o = float((d + t * (p[:, 2] - z)).max()) + 0.009
        number_plate(k, self.text, o if back else -o, z, lean=math.degrees(math.atan(t)), back=back, w=w, h=h)

    def extra(self, k):
        pass

    def spoiler(self, k, w, out=0.11, thick=0.032):
        """Lip at the end of the roof, above the rear window, with the third brake light."""
        y = self.rear_glass[0][0]
        x = np.linspace(-w, w, 6)
        a, b = self.house_shell.over(np.abs(x), np.full(6, y - 0.16)), self.house_shell.over(np.abs(x), np.full(6, y - 0.08))
        a[:, 0] = b[:, 0] = x
        c = b + (b - a) / 0.08 * (0.08 + out) + np.array([0, 0, 0.004])
        c[:, 0] = x * 0.97
        d = c + [0, -0.025, -thick]
        e = b + [0, 0.10, -0.10]
        n = self.house_shell.normal(b)
        n[:, 0] *= np.sign(x)
        with k.use("roof"):
            skin(k, a + [0, 0, 0.001], c, (0, 0, 1), np.concatenate([n, n]))
            skin(k, c, d, (0, 1, 0))
            skin(k, d, e, (0, 0.3, -1))
            for m, f in ((0, -1), (5, 1)):
                skin(k, np.array([a[m], c[m]]), np.array([e[m], d[m]]), (f, 0, 0))
        with k.use("brake"):
            k.mesh([c[2] + [0, 0.001, -0.008], c[3] + [0, 0.001, -0.008], (c[3] + d[3]) / 2 + [0, 0.002, -0.004], (c[2] + d[2]) / 2 + [0, 0.002, -0.004]], [[0, 1, 2], [0, 2, 3]])

    def on_screen(self, x, z, lift=0.012):
        h = self.house_shell
        p = h.at(*map(np.array, h.nose(abs(x), z)))
        n = h.normal(p)
        q = p + n * lift
        return np.array([math.copysign(q[0], x) if x else 0.0, q[1], q[2]])

    def wipers(self, k):
        z = self.screen[0][1]
        with k.use("trim"):
            for x0, x1, x2, up in ((0.10, 0.62, 0.02, 0.10), (-0.50, -0.02, -0.60, 0.10)):
                a, b, c = self.on_screen(x0, z + 0.015, 0.02), self.on_screen(x1, z + 0.045, 0.012), self.on_screen(x2, z + 0.060, 0.012)
                k.beam(c, b, 0.013, 0.022)
                k.beam(a, (b + c) / 2 + [0, 0, 0.008], 0.018, 0.014)

    # ---- far away, and what the skater stands on ----
    def far(self, k):
        self.lod = 2
        b, h = self.body, self.house_shell
        side = b.l[1] + np.array([self.screen[0][0], self.rear_glass[1][0] - 0.1]) - b.front[1]
        a = np.array([0, (b.l[0] + b.l[1]) / 2, b.l[1], *side, max(b.l[2], side[1] + 0.05), (b.l[2] + b.l[3]) / 2, b.l[4]])           # the sides stay flat up to the corners: else they mirror the sky
        a = np.unique(np.clip(a, 0, b.l[4]))
        sheet, rim = self.belt(b, a, self.sill + 0.03, [], [])
        hs = np.array([0, h.l[0] + 0.55 * (h.l[1] - h.l[0]), (h.l[1] + h.l[2]) / 2, h.l[2] + 0.45 * (h.l[3] - h.l[2]), h.l[4]])
        foot = lambda q: float(self.belt_at(float(h.at(q, self.house[0][0])[1]))) - 0.04
        glass, hrim = self.belt(h, hs, foot, [], [])
        lid = self.lid(b, rim, (), [], step=1)
        roof = self.lid(h, hrim, (0.33,), [], step=1)
        low, fields, spots = b.at(a, np.full(len(a), self.sill + 0.03)), [(n, p, 0.015) for n, p in self.regions(b.side, b.nose, b.tail, False) if n in ("lamp", "tail_glass")], []
        trim = [p for n, p in self.regions(b.side, b.nose, b.tail, False) if n == "trim"]
        for end in ([p for p in trim if p.centroid.x < b.l[1]], [p for p in trim if p.centroid.x > b.l[2]]):                       # bumpers and grille as one dark field, on it the plate
            if end:
                x0, z0, x1, z1 = shapely.total_bounds(end)
                fields.append(("trim", box(max(x0, 0), max(z0, self.sill), min(x1, b.l[4]), z1), 0.02))
        fields += [(n, p, 0.02) for n, p in self.regions(b.side, b.nose, b.tail, False) if n in ("gloss", "rim_dark") and p.centroid.x < b.l[1] and p.bounds[3] - p.bounds[1] > 0.09]
        fields += [("plate", box(max(at - 0.24, 0), z - 0.06, min(at + 0.24, b.l[4]), z + 0.06), 0.035) for at, z in ((0, self.plate_front), (b.l[4], self.plate_rear)) if z]
        if self.far_house != "glass":
            spots += [(h, n, p) for n, p in self.windows(h.side, h.nose, h.tail, False) if n == "glass"]
        for s in k.mirrored("x"):
            for q, m in ((sheet, "paint"), (lid, "paint"), (glass, self.far_house), (roof, "roof")):
                with k.use(m):
                    q.draw(k, -1)
            for name, p, out in fields:
                with k.nocollide(), k.use(name):
                    self.field(k, a, low, rim, p, out)
            for shell, name, p in spots:
                with k.nocollide(), k.use(name):
                    self.spot(k, shell, p)
            with k.nocollide(), k.use("rubber"):
                for y in (self.front, self.back):
                    t = np.linspace(0, 2 * math.pi, 6, endpoint=False) + 0.5
                    r = self.R + 0.01
                    x = self.W / 2 + 0.012
                    k.mesh([(x, y + r * math.cos(u), max(0.0, self.R + r * math.sin(u))) for u in t], [[0, i, i + 1] for i in range(1, 5)])
            with k.nocollide(), k.use("rim"):
                for y in (self.front, self.back):
                    k.face([(self.W / 2 + 0.020, y + u * 0.62 * self.R, self.R + v * 0.62 * self.R) for u, v in ((0, -1), (1, 0), (0, 1), (-1, 0))])

    @staticmethod
    def spot(k, shell, p):
        """Pane as one or two quads just above the shell."""
        x0, z0, x1, z1 = p.bounds
        x0 = max(x0, 0)
        a = np.linspace(x0, x1, 3 if x0 == 0 else 2)
        lo, hi = shell.at(a, np.full(len(a), z0 + 0.1 * (z1 - z0))), shell.at(a, np.full(len(a), z1 - 0.1 * (z1 - z0)))
        nl, nh = shell.normal(lo), shell.normal(hi)
        skin(k, lo + nl * 0.015, hi + nh * 0.015, nl.mean(0), np.concatenate([nl, nh]))

    @staticmethod
    def field(k, a, low, high, p, out):
        """Lamp, bumper or plate as one quad that lies `out` metres above the flat faces of the far body; a, low, high: its columns with their lower and upper ends."""
        x0, z0, x1, z1 = p.bounds
        i = int(np.clip(np.searchsorted(a, (max(x0, 0) + min(x1, a[-1])) / 2) - 1, 0, len(a) - 2))
        quad = []
        for x in np.clip([x0, x1], a[i], a[i + 1]):
            t = (x - a[i]) / (a[i + 1] - a[i])
            u, v = low[i] + (low[i + 1] - low[i]) * t, high[i] + (high[i + 1] - high[i]) * t
            quad.append([u + (v - u) * (z - u[2]) / (v[2] - u[2]) for z in (z0 + 0.1 * (z1 - z0), z1 - 0.1 * (z1 - z0))])
        q = np.array(quad)
        n = np.cross(q[1, 0] - q[0, 0], q[0, 1] - q[0, 0])
        n *= np.sign(n @ [q[0, 0, 0], q[0, 0, 1], 0]) / np.linalg.norm(n)
        q += n * out
        q[np.isin(np.clip([x0, x1], a[i], a[i + 1]), (a[0], a[-1])), :, 0] = 0                                                     # both halves meet in the middle of the car
        skin(k, q[:, 0], q[:, 1], n, np.tile(n, (4, 1)))

    far_house = "glass"

    def info(self):
        """Edges to slide along, wheels, lamps."""
        h = self.house_shell
        y0, y1 = self.screen[1][0] + 0.10, self.rear_glass[0][0] - 0.10
        a = np.linspace(h.l[1] + y0 - h.front[1], h.l[1] + y1 - h.front[1], 4)
        a = np.clip(a, h.l[0], h.l[3])
        p = h.at(a, h.seam(a) - 0.01)
        edges = []
        for s in (1, -1):
            for u, v in zip(p[:-1], p[1:]):
                edges.append([[round(float(s * u[0]), 3), round(float(u[1]), 3), round(float(u[2]), 3)], [round(float(s * v[0]), 3), round(float(v[1]), 3), round(float(v[2]), 3)], "ledge"])
        x = self.W / 2 - 0.018 - self.tread / 2
        return {"edges": edges, "wheels": [[round(s * x, 3), round(y, 3), round(self.R, 3), round(self.R, 3)] for y in (self.front, self.back) for s in (1, -1)], "lit": LIT, "length": self.L, "width": self.W}


# ---- the models --------------------------------------------------------------------------------------------------------------------------------

def disc(q, r, n=10):
    """Circle in a chart round the place q."""
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return Polygon([(q[0] + r * math.cos(u), q[1] + r * math.sin(u)) for u in t])


class Hatchback(Car):
    L, W, H = 4.10, 1.79, 1.48
    front, back, R = -1.21, 1.39, 0.316
    top = [(-2.05, 0.70), (-1.90, 0.775), (-1.60, 0.845), (-1.20, 0.90), (-0.95, 0.925), (-0.30, 0.935), (0.60, 0.965), (1.30, 1.00), (1.70, 1.01), (2.05, 0.98)]
    nose_line = [(0.14, -1.97), (0.28, -2.035), (0.44, -2.05), (0.58, -2.035), (0.70, -1.99), (0.85, -1.88)]
    tail_line = [(0.16, 1.95), (0.32, 2.035), (0.50, 2.05), (0.60, 2.03), (0.66, 2.00), (0.85, 1.985), (1.02, 1.93)]
    screen = ((-1.02, 0.915), (-0.26, 1.405))
    roof = [(-0.45, 1.41), (-0.10, 1.458), (0.35, 1.48), (0.90, 1.468), (1.40, 1.425), (1.70, 1.38)]
    rear_glass = ((1.62, 1.37), (1.93, 1.00))
    house = ((0.93, 0.805), (1.42, 0.605))
    crease = ([(-1.75, 0.70), (-1.1, 0.755), (0.2, 0.79), (1.3, 0.825), (1.95, 0.84)], 0.016, 0.07)
    hood_ridge = ([(-1.95, 0.42), (-1.5, 0.52), (-0.95, 0.60)], 0.012, 0.09)
    levels = [0.29, 0.50, 0.64]
    mirror_at, handles = (-0.60, 1.00), [(0.17, 0.83), (1.06, 0.855)]
    plate_front, plate_rear, fin = 0.36, 0.70, (1.35, 1.425)
    split = 11
    dlo = [(-0.70, 0.965), (-0.30, 1.245), (-0.12, 1.345), (0.25, 1.392), (0.75, 1.382), (1.08, 1.32), (1.36, 1.13), (1.34, 1.045), (0.6, 0.995)]
    pillars, seats = [(0.305, 0.305, 0.040), (1.107, 1.085, 0.017)], [(0.10, 1.31), (0.92, 1.25)]

    def regions(self, S, F, K, full):
        out = [("trim", Polygon([F(-1, 0.10), F(0.72, 0.10), F(0.72, 0.245), F(-1, 0.225)])), ("trim", Polygon([F(-1, 0.255), F(0.56, 0.255), F(0.66, 0.40), F(0.52, 0.445), F(-1, 0.455)]))]
        out.append(("gloss", Polygon([F(-1, 0.605), F(0.44, 0.61), F(0.44, 0.665), F(-1, 0.67)])))
        lamp = Polygon([F(0.44, 0.60), F(0.62, 0.575), F(0.78, 0.60), S(-1.62, 0.665), S(-1.50, 0.735), S(-1.66, 0.735), F(0.66, 0.705), F(0.44, 0.672)])
        out += self.head_lamp(lamp, F(0.555, 0.638), 0.042, F(0.68, 0.645), 0.040, S(-1.66, 0.69), full)
        tail = Polygon([K(0.42, 0.765), K(0.42, 0.90), K(0.60, 0.925), S(1.74, 0.935), S(1.62, 0.905), S(1.70, 0.80), K(0.70, 0.76)])
        out += self.tail_lamp(tail, full)
        out.append(("trim", Polygon([K(-1, 0.10), K(0.66, 0.10), K(0.64, 0.33), K(-1, 0.36)])))
        out.append(("trim", Polygon([S(-0.80, 0.1), S(0.98, 0.1), S(0.98, 0.232), S(-0.80, 0.232)])))
        if full:
            out.append(("chrome", LineString([F(-1, 0.612), F(0.44, 0.617)]).buffer(0.004)))
        return out

    def gaps(self, S, F, K):
        a = self.back - self.arch
        return [[S(-0.76, 0.97), S(-0.81, 0.72), S(-0.80, 0.45), S(-0.74, 0.245), S(a - 0.10, 0.245), S(a - 0.09, 0.45), S(a + 0.02, 0.64), S(1.16, 0.80), S(1.20, 1.02)], [S(0.33, 1.0), S(0.325, 0.245)],
                [S(self.front - 0.37, 0.50), S(-1.63, 0.62), S(-1.60, 0.67)], [K(0.62, 1.05), K(0.655, 0.88), K(0.63, 0.66), K(0.56, 0.595), K(-1, 0.59)], [K(0.64, 0.665), S(1.80, 0.67), S(self.back + 0.34, 0.60)]]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -1.075), (0.45, -1.03), (0.72, -0.90), (0.72, -0.5), (-0.1, -0.5)]))]
        if full:
            out.append(("gap", self.gap([(0.70, -1.72), (0.735, -1.3), (0.745, -0.90)])))
        return out

    lip = 0.46                                                     # half width of the lip above the rear window

    def extra(self, k):
        if k.lod == 0:
            self.spoiler(k, self.lip)


class Small(Hatchback):
    """City car: short bonnet, upright tail, tall windows, large lamps."""
    L, W, H = 3.60, 1.66, 1.52
    front, back, R = -1.11, 1.24, 0.288
    top = [(-1.80, 0.735), (-1.66, 0.825), (-1.42, 0.895), (-1.05, 0.950), (-0.80, 0.970), (0.0, 0.968), (0.8, 0.995), (1.40, 1.02), (1.80, 1.0)]
    nose_line = [(0.14, -1.73), (0.28, -1.785), (0.44, -1.80), (0.60, -1.785), (0.74, -1.735), (0.90, -1.62)]
    tail_line = [(0.16, 1.71), (0.32, 1.785), (0.48, 1.80), (0.60, 1.785), (0.80, 1.77), (1.05, 1.72)]
    section = [(0.14, -0.07), (0.24, -0.028), (0.42, -0.006), (0.64, 0.0), (0.82, -0.014), (0.98, -0.045)]
    screen, roof = ((-0.93, 0.955), (-0.34, 1.435)), [(-0.50, 1.440), (-0.15, 1.496), (0.30, 1.52), (0.90, 1.507), (1.35, 1.470), (1.60, 1.435)]
    rear_glass, house = ((1.50, 1.425), (1.715, 1.02)), ((0.96, 0.750), (1.45, 0.590))
    crease, hood_ridge = ([(-1.45, 0.74), (-0.6, 0.80), (0.6, 0.835), (1.65, 0.86)], 0.012, 0.06), ([(-1.7, 0.34), (-1.3, 0.42), (-0.9, 0.48)], 0.010, 0.08)
    levels, split, r_nose, r_tail, bow_nose, sill, low = [0.30, 0.52, 0.68], 10, 0.24, 0.20, 0.24, 0.205, 0.37
    dlo = [(-0.62, 1.000), (-0.32, 1.265), (-0.16, 1.375), (0.20, 1.430), (0.80, 1.420), (1.18, 1.365), (1.36, 1.20), (1.36, 1.08), (0.6, 1.020)]
    pillars, seats = [(0.265, 0.265, 0.042), (1.02, 1.02, 0.015)], [(0.06, 1.35), (0.82, 1.30)]
    screen_half, rear_half = (0.615, 0.535), (0.545, 0.50)
    mirror_at, handles, mirror_size = (-0.52, 1.045), [(0.12, 0.86), (0.90, 0.885)], (0.185, 0.14, 0.10)
    plate_front, plate_rear, fin, lip = 0.375, 0.63, (1.25, 1.475), 0.42
    wheel_style, rim, text, rear_wiper = "cover", 0.63, "HMT-341", True

    def regions(self, S, F, K, full):
        out = [("trim", Polygon([F(-1, 0.1), F(0.66, 0.1), F(0.66, 0.24), F(-1, 0.225)])), ("trim", Polygon([F(-1, 0.265), F(0.42, 0.265), F(0.50, 0.36), F(0.40, 0.45), F(-1, 0.455)]))]
        out.append(("gloss", Polygon([F(-1, 0.60), F(0.34, 0.61), F(0.36, 0.655), F(-1, 0.65)])))
        lamp = Polygon([F(0.42, 0.60), F(0.58, 0.565), F(0.71, 0.60), S(-1.42, 0.70), S(-1.34, 0.80), S(-1.44, 0.815), F(0.60, 0.755), F(0.44, 0.69)])
        out += self.head_lamp(lamp, F(0.52, 0.648), 0.050, F(0.635, 0.675), 0.046, S(-1.44, 0.755), full)
        if full:
            out += [("trim", disc(F(0.56, 0.36), 0.052, 8)), ("lamp", disc(F(0.56, 0.36), 0.036, 8))]
        tail = Polygon([K(0.60, 0.68), K(0.575, 0.78), K(0.545, 0.98), K(0.66, 1.0), S(1.56, 0.985), S(1.56, 0.86), S(1.63, 0.70)])
        out += self.tail_lamp(tail, full)
        out.append(("trim", Polygon([K(-1, 0.1), K(0.60, 0.1), K(0.58, 0.30), K(-1, 0.33)])))
        out.append(("trim", Polygon([S(-0.72, 0.1), S(0.88, 0.1), S(0.88, 0.238), S(-0.72, 0.238)])))
        return out

    def gaps(self, S, F, K):
        a = self.back - self.arch
        return [[S(-0.68, 1.02), S(-0.72, 0.72), S(-0.71, 0.45), S(-0.66, 0.25), S(a - 0.09, 0.25), S(a - 0.08, 0.45), S(a + 0.03, 0.62), S(1.13, 0.78), S(1.18, 1.05)], [S(0.29, 1.03), S(0.285, 0.25)],
                [K(0.54, 1.05), K(0.555, 0.86), K(0.575, 0.70), K(0.56, 0.52), K(-1, 0.515)], [S(self.front - 0.34, 0.46), F(0.70, 0.56), F(0.70, 0.60)], [K(0.60, 0.68), S(1.66, 0.66), S(self.back + 0.30, 0.52)]]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -0.985), (0.45, -0.945), (0.68, -0.80), (0.68, -0.4), (-0.1, -0.4)]))]
        return out + ([("gap", self.gap([(0.58, -1.62), (0.655, -1.25), (0.675, -0.80)]))] if full else [])


class HatchbackOld(Hatchback):
    """Hatchback of the 1990s: flat sheets, bumpers and rubbing strips of grey plastic, steel wheels, dull paint."""
    L, W, H = 3.90, 1.65, 1.40
    front, back, R = -1.17, 1.33, 0.288
    top = [(-1.95, 0.665), (-1.82, 0.725), (-1.40, 0.795), (-1.00, 0.850), (-0.30, 0.865), (0.6, 0.885), (1.40, 0.915), (1.95, 0.905)]
    nose_line = [(0.16, -1.86), (0.25, -1.935), (0.40, -1.95), (0.515, -1.945), (0.535, -1.875), (0.66, -1.86), (0.80, -1.78)]
    tail_line = [(0.18, 1.86), (0.28, 1.94), (0.42, 1.95), (0.525, 1.94), (0.545, 1.865), (0.72, 1.86), (0.95, 1.79)]
    section = [(0.14, -0.05), (0.24, -0.028), (0.40, -0.012), (0.58, 0.0), (0.74, -0.006), (0.90, -0.045)]
    plan = [(-1.0, -0.055), (-0.75, -0.015), (-0.5, 0.0), (0.5, 0.0), (0.75, -0.012), (1.0, -0.055)]
    crown, r_shoulder, r_nose, r_tail, bow_nose, bow_tail, flare = 0.06, 0.055, 0.14, 0.13, 0.13, 0.08, 0.010
    screen, roof = ((-0.95, 0.855), (-0.25, 1.330)), [(-0.42, 1.335), (0.0, 1.385), (0.40, 1.40), (0.90, 1.392), (1.30, 1.360), (1.55, 1.325)]
    rear_glass, house = ((1.40, 1.318), (1.76, 0.92)), ((0.88, 0.742), (1.35, 0.580))
    r_pillar, r_rear, r_roof, house_bow, house_crown = 0.075, 0.075, 0.075, 0.11, 0.05
    crease, hood_ridge, scoop = ([(-1.5, 0.695), (1.8, 0.725)], 0.010, 0.05), None, (0.006, 0.33, 0.10)
    levels, split, sill, low = [0.30, 0.42, 0.60], 9, 0.20, 0.33
    dlo = [(-0.64, 0.900), (-0.26, 1.170), (-0.08, 1.285), (0.25, 1.315), (0.80, 1.308), (1.12, 1.260), (1.37, 1.04), (1.36, 0.955), (0.6, 0.925)]
    pillars, seats = [(0.285, 0.285, 0.040), (1.075, 1.055, 0.016)], [(0.08, 1.235), (0.90, 1.18)]
    screen_half, rear_half = (0.625, 0.535), (0.58, 0.51)
    mirror_at, handles, mirror_size, mirror_mat, handle_mat = (-0.54, 0.935), [(0.12, 0.775), (0.98, 0.785)], (0.165, 0.115, 0.08), "trim", "trim"
    plate_front, plate_rear, fin, antenna = 0.40, 0.665, (1.25, 1.36), False
    wheel_style, rim, tread, text, rear_wiper = "steel", 0.62, 0.175, "FKE-274", True
    paint = {"metal": 0.10, "rim": "#8d9092", "trim": "#2b2d2f"}

    def regions(self, S, F, K, full):
        bumper = [("trim", Polygon([F(-1, 0.1), F(0.8, 0.1), S(self.front - 0.30, 0.1), S(self.front - 0.30, 0.525), F(0.7, 0.525), F(-1, 0.525)])),
                  ("trim", Polygon([K(-1, 0.1), K(-1, 0.535), K(0.7, 0.535), S(self.back + 0.30, 0.535), S(self.back + 0.30, 0.1)]))]
        out = bumper + [("trim", Polygon([S(-0.82, 0.455), S(0.98, 0.455), S(0.98, 0.505), S(-0.82, 0.505)]))]
        out.append(("trim", Polygon([F(-1, 0.565), F(0.33, 0.565), F(0.33, 0.645), F(-1, 0.645)])))
        lamp = Polygon([F(0.36, 0.560), F(0.64, 0.560), F(0.64, 0.655), F(0.36, 0.655)])
        if full:
            out += [("h/lamp", lamp), ("h/head", disc(F(0.50, 0.608), 0.036, 8)), ("gloss", Polygon([F(-1, 0.33), F(0.50, 0.33), F(0.50, 0.355), F(-1, 0.355)])), ("gloss", Polygon([F(-1, 0.27), F(0.50, 0.27), F(0.50, 0.30), F(-1, 0.30)]))]
        else:
            out += [("lamp", lamp)]
        out.append(("indicator", Polygon([F(0.655, 0.560), F(0.74, 0.560), S(-1.72, 0.565), S(-1.72, 0.650), F(0.655, 0.655)])))
        tail = Polygon([K(0.40, 0.575), K(0.74, 0.575), S(1.72, 0.580), S(1.70, 0.745), K(0.72, 0.755), K(0.40, 0.755)])
        return out + self.tail_lamp(tail, full)

    def gaps(self, S, F, K):
        a = self.back - self.arch
        return [[S(-0.74, 0.90), S(-0.77, 0.60), S(-0.74, 0.225), S(a - 0.10, 0.225), S(a - 0.08, 0.40), S(a + 0.02, 0.58), S(1.13, 0.72), S(1.18, 0.95)], [S(0.31, 0.93), S(0.31, 0.225)],
                [K(0.60, 0.95), K(0.61, 0.77), K(0.38, 0.765), K(0.38, 0.555), K(-1, 0.55)]]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -1.00), (0.40, -0.97), (0.67, -0.88), (0.67, -0.4), (-0.1, -0.4)]))]
        return out + ([("gap", self.gap([(-0.1, -1.815), (0.45, -1.785), (0.645, -1.74), (0.665, -1.3), (0.67, -0.86)]))] if full else [])

    def extra(self, k):
        if k.lod == 0:                                             # aerial above the windscreen
            with k.use("trim"):
                k.beam((0.0, -0.18, 1.355), (0.0, 0.22, 1.66), 0.006, 0.006)


class Saloon(Hatchback):
    """Saloon of the upper middle class."""
    L, W, H = 4.70, 1.82, 1.46
    front, back, R = -1.44, 1.32, 0.328
    top = [(-2.35, 0.690), (-2.18, 0.765), (-1.80, 0.840), (-1.40, 0.892), (-1.12, 0.918), (-0.40, 0.928), (0.60, 0.955), (1.40, 0.990), (1.80, 1.020), (2.15, 1.025), (2.35, 0.985)]
    nose_line = [(0.14, -2.27), (0.28, -2.335), (0.44, -2.35), (0.60, -2.335), (0.72, -2.29), (0.86, -2.18)]
    tail_line = [(0.16, 2.24), (0.34, 2.335), (0.50, 2.35), (0.60, 2.335), (0.80, 2.315), (1.02, 2.325)]
    screen, roof = ((-1.16, 0.910), (-0.30, 1.392)), [(-0.48, 1.395), (-0.10, 1.444), (0.35, 1.46), (0.80, 1.445), (1.15, 1.400), (1.45, 1.335)]
    rear_glass, house = ((1.13, 1.385), (1.84, 1.015)), ((0.93, 0.820), (1.40, 0.600))
    crease, hood_ridge = ([(-2.0, 0.725), (-1.3, 0.785), (0.3, 0.820), (1.5, 0.850), (2.25, 0.865)], 0.018, 0.07), ([(-2.2, 0.36), (-1.7, 0.48), (-1.1, 0.60)], 0.013, 0.09)
    levels, split = [0.29, 0.50, 0.65], 10
    dlo = [(-0.82, 0.965), (-0.36, 1.240), (-0.16, 1.332), (0.20, 1.375), (0.70, 1.358), (1.05, 1.285), (1.50, 1.075), (1.50, 1.045), (0.6, 0.990)]
    pillars, seats = [(0.285, 0.285, 0.042), (1.105, 1.075, 0.018)], [(0.06, 1.295), (0.95, 1.215)]
    screen_half, rear_half = (0.665, 0.555), (0.62, 0.53)
    mirror_at, handles = (-0.70, 1.0), [(0.13, 0.835), (1.06, 0.865)]
    plate_front, plate_rear, fin, wheel_style, rim, text = 0.37, 0.735, (0.98, 1.41), "ten", 0.67, "NZT-127"

    def regions(self, S, F, K, full):
        out = [("trim", Polygon([F(-1, 0.1), F(0.74, 0.1), F(0.74, 0.235), F(-1, 0.225)])), ("trim", Polygon([F(-1, 0.27), F(0.40, 0.27), F(0.46, 0.33), F(0.40, 0.405), F(-1, 0.405)]))]
        out += [("trim", Polygon([F(0.52, 0.275), F(0.72, 0.285), F(0.74, 0.40), F(0.62, 0.375)]))]
        grille = Polygon([F(-1, 0.475), F(0.34, 0.475), F(0.42, 0.575), F(0.40, 0.685), F(-1, 0.70)])
        out += [("chrome", grille)] if full else []
        out.append(("trim", grille.buffer(-0.013, join_style="mitre")))
        if full:
            out += [("gloss", box(-1, z, 5, z + 0.016).intersection(grille.buffer(-0.014))) for z in (0.525, 0.575, 0.625)]
        lamp = Polygon([F(0.445, 0.605), F(0.60, 0.580), F(0.76, 0.600), S(-1.98, 0.650), S(-1.82, 0.735), S(-1.95, 0.742), F(0.68, 0.722), F(0.445, 0.690)])
        out += self.head_lamp(lamp, F(0.555, 0.646), 0.042, F(0.675, 0.655), 0.040, S(-1.94, 0.700), full)
        tail = Polygon([K(0.40, 0.800), K(0.40, 0.905), K(0.66, 0.935), S(2.02, 0.945), S(1.90, 0.915), S(2.00, 0.830), K(0.72, 0.790)])
        out += self.tail_lamp(tail, full)
        out.append(("trim", Polygon([K(-1, 0.1), K(0.68, 0.1), K(0.66, 0.30), K(-1, 0.33)])))
        out.append(("trim", Polygon([S(-1.02, 0.1), S(0.90, 0.1), S(0.90, 0.232), S(-1.02, 0.232)])))
        if full:
            out += [("chrome", Polygon([K(0.42, 0.265), K(0.56, 0.265), K(0.56, 0.305), K(0.42, 0.305)]))]
        return out

    def gaps(self, S, F, K):
        a = self.back - self.arch
        return [[S(-0.90, 0.97), S(-0.96, 0.72), S(-0.95, 0.45), S(-0.88, 0.245), S(a - 0.10, 0.245), S(a - 0.09, 0.45), S(a + 0.02, 0.66), S(1.13, 0.84), S(1.17, 1.03)], [S(0.31, 0.99), S(0.305, 0.245)],
                [S(self.front - 0.385, 0.50), S(-1.90, 0.60), S(-1.90, 0.67)], [K(0.655, 1.00), K(0.60, 0.92), K(0.58, 0.65), K(-1, 0.64)], [K(0.70, 0.70), S(2.05, 0.68), S(self.back + 0.35, 0.60)]]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -1.215), (0.45, -1.165), (0.73, -1.03), (0.73, -0.5), (-0.1, -0.5)]))]
        return out + ([("gap", self.gap([(0.40, -2.22), (0.62, -2.10), (0.715, -1.85), (0.75, -1.4), (0.76, -1.02)])), ("gap", self.gap([(-0.1, 1.875), (0.50, 1.855), (0.68, 1.80)])), ("gap", self.gap([(0.68, 1.80), (0.70, 2.10), (0.68, 2.30)]))] if full else [])

    def extra(self, k):
        pass


class Estate(Saloon):
    """Estate: the same class with a long roof and rails on it."""
    L, W, H = 4.65, 1.82, 1.50
    front, back, R = -1.43, 1.27, 0.322
    top = [(-2.325, 0.695), (-2.16, 0.775), (-1.80, 0.850), (-1.40, 0.900), (-1.12, 0.925), (-0.40, 0.935), (0.60, 0.960), (1.40, 0.985), (2.0, 0.995), (2.325, 0.97)]
    nose_line = [(0.14, -2.25), (0.28, -2.31), (0.44, -2.325), (0.62, -2.315), (0.74, -2.27), (0.86, -2.16)]
    tail_line = [(0.16, 2.21), (0.34, 2.31), (0.48, 2.325), (0.58, 2.31), (0.64, 2.275), (0.85, 2.26), (1.02, 2.205)]
    screen, roof = ((-1.16, 0.915), (-0.33, 1.405)), [(-0.50, 1.410), (-0.10, 1.468), (0.35, 1.490), (0.90, 1.488), (1.50, 1.465), (2.10, 1.415)]
    rear_glass, house = ((1.94, 1.405), (2.205, 1.00)), ((0.93, 0.820), (1.42, 0.605))
    crease, hood_ridge = ([(-1.9, 0.755), (0.3, 0.800), (2.2, 0.835)], 0.016, 0.05), ([(-2.15, 0.40), (-1.7, 0.50), (-1.1, 0.58)], 0.014, 0.07)
    dlo = [(-0.82, 0.970), (-0.38, 1.250), (-0.18, 1.345), (0.20, 1.395), (0.90, 1.392), (1.50, 1.365), (1.93, 1.27), (1.98, 1.055), (0.6, 0.995)]
    pillars, seats = [(0.285, 0.285, 0.042), (1.125, 1.115, 0.040)], [(0.06, 1.31), (0.95, 1.255)]
    rear_half, lip = (0.62, 0.54), 0.47
    levels, split, frame_mat = [0.29, 0.50, 0.65], 9, "gloss"
    handles, plate_front, plate_rear, fin, wheel_style, text = [(0.13, 0.835), (1.02, 0.850)], 0.40, 0.73, (1.75, 1.455), "y", "PKL-432"
    rear_wiper = True

    def regions(self, S, F, K, full):
        out = [("trim", Polygon([F(-1, 0.1), F(0.74, 0.1), F(0.74, 0.235), F(-1, 0.225)])), ("trim", Polygon([F(-1, 0.255), F(0.66, 0.255), F(0.70, 0.335), F(0.56, 0.335), F(0.50, 0.300), F(-1, 0.300)]))]
        grille = Polygon([F(-1, 0.525), F(0.34, 0.525), F(0.44, 0.600), F(0.42, 0.700), F(0.10, 0.725), F(-1, 0.72)])
        out += [("gloss", grille)]
        if full:
            out += [("trim", box(x, 0, x + 0.012, 3).intersection(grille.buffer(-0.018))) for x in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35)]
        lamp = Polygon([F(0.455, 0.610), F(0.62, 0.600), F(0.76, 0.620), S(-1.98, 0.655), S(-1.86, 0.745), S(-1.98, 0.755), F(0.68, 0.745), F(0.445, 0.715)])
        out += self.head_lamp(lamp, F(0.555, 0.665), 0.044, F(0.675, 0.675), 0.042, S(-1.96, 0.708), full)
        tail = Polygon([K(0.46, 0.790), K(0.50, 0.93), K(0.64, 0.945), S(2.02, 0.955), S(1.93, 0.920), S(2.04, 0.790), K(0.72, 0.735), K(0.56, 0.745)])
        out += self.tail_lamp(tail, full)
        out.append(("trim", Polygon([K(-1, 0.1), K(0.68, 0.1), K(0.66, 0.33), K(-1, 0.36)])))
        out.append(("trim", Polygon([S(-1.02, 0.1), S(0.85, 0.1), S(0.85, 0.232), S(-1.02, 0.232)])))
        return out

    def gaps(self, S, F, K):
        a = self.back - self.arch
        return [[S(-0.90, 0.97), S(-0.96, 0.72), S(-0.95, 0.45), S(-0.88, 0.245), S(a - 0.10, 0.245), S(a - 0.09, 0.45), S(a + 0.02, 0.66), S(1.09, 0.82), S(1.13, 1.03)], [S(0.31, 0.99), S(0.305, 0.245)],
                [S(self.front - 0.38, 0.50), S(-1.88, 0.60), S(-1.88, 0.67)], [K(0.655, 1.05), K(0.62, 0.95), K(0.64, 0.68), K(0.56, 0.585), K(-1, 0.58)], [K(0.66, 0.66), S(2.05, 0.66), S(self.back + 0.35, 0.58)]]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -1.215), (0.45, -1.165), (0.73, -1.03), (0.73, -0.5), (-0.1, -0.5)]))]
        return out + ([("gap", self.gap([(0.42, -2.20), (0.62, -2.09), (0.72, -1.85), (0.755, -1.4), (0.76, -1.02)]))] if full else [])

    def extra(self, k):
        if k.lod == 0:
            self.spoiler(k, self.lip)
        self.rails(k, -0.05, 1.75)

    def rails(self, k, y0, y1, inset=0.055, up=0.045):
        """Rails for luggage along both sides of the roof."""
        h = self.house_shell
        ys = np.linspace(y0, y1, 5 if k.lod == 0 else 3)
        a = np.clip(h.l[1] + ys - h.front[1], h.l[0], h.l[3])
        p = h.at(a, h.seam(a))
        q = h.over(p[:, 0] - inset, p[:, 1]) + [0, 0, up]
        for s in k.mirrored("x"):
            with k.use("chrome" if self.rail_mat is None else self.rail_mat):
                for u, v in zip(q[:-1], q[1:]):
                    k.beam(u, v, 0.028, 0.020, caps=False)
                if k.lod == 0:
                    for u in (q[0], q[len(q) // 2], q[-1]):
                        k.beam(u + [0, 0, -up - 0.01], u, 0.028, 0.05, up=(0, 1, 0), caps=False)
        self.rail_line = q

    rail_mat = None
class Suv(Estate):
    """SUV: high body, grey plastic round the arches, long roof."""
    L, W, H = 4.50, 1.86, 1.66
    front, back, R = -1.36, 1.31, 0.358
    top = [(-2.25, 0.800), (-2.10, 0.895), (-1.75, 0.970), (-1.35, 1.015), (-1.08, 1.035), (-0.40, 1.040), (0.60, 1.070), (1.40, 1.110), (1.9, 1.125), (2.25, 1.09)]
    nose_line = [(0.18, -2.15), (0.32, -2.225), (0.50, -2.25), (0.70, -2.24), (0.84, -2.195), (0.98, -2.08)]
    tail_line = [(0.20, 2.13), (0.38, 2.235), (0.55, 2.25), (0.66, 2.235), (0.74, 2.205), (0.95, 2.195), (1.14, 2.14)]
    section = [(0.18, -0.07), (0.30, -0.025), (0.46, -0.006), (0.70, 0.0), (0.90, -0.014), (1.06, -0.05)]
    scoop = (0.016, 0.42, 0.11)
    screen, roof = ((-1.10, 1.030), (-0.32, 1.560)), [(-0.50, 1.565), (-0.10, 1.632), (0.35, 1.66), (0.90, 1.650), (1.45, 1.610), (1.95, 1.545)]
    rear_glass, house = ((1.80, 1.540), (2.12, 1.130)), ((1.04, 0.835), (1.57, 0.625))
    crease, hood_ridge = ([(-1.8, 0.830), (-0.8, 0.895), (0.5, 0.920), (1.5, 0.965), (2.1, 1.0)], 0.020, 0.06), ([(-2.1, 0.44), (-1.6, 0.54), (-1.05, 0.62)], 0.018, 0.07)
    levels, split, sill, low, flare = [0.36, 0.56, 0.74], 9, 0.255, 0.44, 0.022
    dlo = [(-0.76, 1.080), (-0.36, 1.360), (-0.16, 1.475), (0.20, 1.535), (0.85, 1.525), (1.30, 1.465), (1.70, 1.270), (1.66, 1.195), (0.6, 1.110)]
    pillars, seats = [(0.300, 0.300, 0.042), (1.155, 1.135, 0.030)], [(0.08, 1.455), (0.95, 1.385)]
    screen_half, rear_half, lip = (0.680, 0.575), (0.62, 0.545), 0.48
    mirror_at, handles, mirror_size = (-0.64, 1.125), [(0.15, 0.935), (1.02, 0.965)], (0.205, 0.150, 0.10)
    plate_front, plate_rear, fin, wheel_style, rim, tread, text = 0.42, 0.86, (1.45, 1.60), "five", 0.66, 0.225, "RVA-341"
    antenna = True

    def cladding(self, S, F, K, full, z=0.36, w=0.055):
        """Unpainted plastic along the lower edge and round the arches."""
        a, b = self.front - self.arch, self.back + self.arch
        out = [("trim", Polygon([F(-1, 0.1), F(0.8, 0.1), S(b, 0.1), S(b, z), S(a, z), F(0.74, z - 0.01), F(-1, z - 0.02)])), ("trim", Polygon([K(-1, 0.1), K(-1, z + 0.08), K(0.72, z + 0.08), S(b - 0.02, z + 0.02), S(b - 0.02, 0.1)]))]
        return out + [("trim", p.buffer(w, join_style="mitre")) for p in self.arches()]

    def regions(self, S, F, K, full):
        out = self.cladding(S, F, K, full)
        out.append(("chrome" if full else "trim", Polygon([F(-1, 0.265), F(0.42, 0.265), F(0.47, 0.305), F(-1, 0.305)])))
        out.append(("gloss", Polygon([F(-1, 0.385), F(0.56, 0.385), F(0.64, 0.470), F(-1, 0.475)])))
        grille = Polygon([F(-1, 0.580), F(0.30, 0.580), F(0.44, 0.690), F(0.44, 0.800), F(-1, 0.820)])
        out.append(("chrome" if full else "gloss", grille))
        if full:
            out.append(("gloss", grille.buffer(-0.014, join_style="mitre")))
            out += [("trim", box(-1, z, 5, z + 0.018).intersection(grille.buffer(-0.016))) for z in (0.625, 0.675, 0.725, 0.770)]
        lamp = Polygon([F(0.460, 0.725), F(0.64, 0.690), F(0.79, 0.705), S(-1.90, 0.750), S(-1.74, 0.835), S(-1.86, 0.850), F(0.70, 0.835), F(0.460, 0.812)])
        out += self.head_lamp(lamp, F(0.570, 0.760), 0.046, F(0.70, 0.770), 0.044, S(-1.86, 0.800), full)
        if full:
            out += [("gloss", disc(F(0.66, 0.560), 0.055, 8)), ("lamp", disc(F(0.66, 0.560), 0.038, 8))]
        tail = Polygon([K(0.40, 0.915), K(0.42, 1.010), K(0.64, 1.040), S(1.93, 1.050), S(1.80, 1.010), S(1.90, 0.920), K(0.72, 0.880)])
        return out + self.tail_lamp(tail, full)

    def gaps(self, S, F, K):
        a = self.back - self.arch
        return [[S(-0.84, 1.08), S(-0.89, 0.80), S(-0.88, 0.50), S(-0.83, 0.37), S(a - 0.10, 0.37), S(a - 0.08, 0.50), S(a + 0.02, 0.70), S(1.17, 0.92), S(1.22, 1.14)], [S(0.32, 1.11), S(0.315, 0.37)],
                [S(self.front - 0.44, 0.56), S(-1.80, 0.70), S(-1.79, 0.76)], [K(0.655, 1.17), K(0.62, 1.03), K(0.64, 0.84), K(0.58, 0.70), K(-1, 0.69)], [K(0.66, 0.80), S(1.93, 0.80), S(self.back + 0.40, 0.68)]]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -1.155), (0.45, -1.105), (0.74, -0.96), (0.74, -0.5), (-0.1, -0.5)]))]
        return out + ([("gap", self.gap([(0.44, -2.12), (0.64, -2.02), (0.735, -1.78), (0.77, -1.35), (0.775, -0.95)]))] if full else [])

    def extra(self, k):
        if k.lod == 0:
            self.spoiler(k, self.lip)
        self.rails(k, -0.02, 1.60, up=0.05)


class SuvSmall(Suv):
    """Small SUV: upright, blunt nose, black roof."""
    L, W, H = 4.20, 1.80, 1.62
    front, back, R = -1.26, 1.26, 0.345
    top = [(-2.10, 0.835), (-1.98, 0.920), (-1.65, 0.985), (-1.25, 1.015), (-0.98, 1.030), (-0.30, 1.035), (0.60, 1.045), (1.40, 1.060), (1.8, 1.065), (2.10, 1.04)]
    nose_line = [(0.18, -2.02), (0.32, -2.085), (0.50, -2.10), (0.74, -2.095), (0.86, -2.065), (1.00, -1.95)]
    tail_line = [(0.20, 2.00), (0.36, 2.085), (0.54, 2.10), (0.64, 2.085), (0.72, 2.06), (0.95, 2.05), (1.12, 2.005)]
    r_nose, r_shoulder, bow_nose, r_pillar, r_roof = 0.22, 0.07, 0.17, 0.09, 0.085
    screen, roof = ((-0.98, 1.025), (-0.34, 1.530)), [(-0.50, 1.540), (-0.10, 1.600), (0.35, 1.62), (0.90, 1.610), (1.40, 1.585), (1.85, 1.545)]
    rear_glass, house = ((1.74, 1.530), (1.995, 1.095)), ((1.03, 0.810), (1.54, 0.630))
    crease, hood_ridge = ([(-1.7, 0.880), (0.5, 0.900), (1.95, 0.925)], 0.016, 0.05), ([(-1.95, 0.46), (-0.95, 0.60)], 0.018, 0.05)
    dlo = [(-0.70, 1.075), (-0.38, 1.340), (-0.20, 1.450), (0.20, 1.500), (0.85, 1.495), (1.35, 1.460), (1.62, 1.270), (1.62, 1.130), (0.6, 1.095)]
    pillars, seats = [(0.290, 0.290, 0.042), (1.120, 1.105, 0.045)], [(0.08, 1.430), (0.92, 1.375)]
    screen_half, rear_half = (0.665, 0.580), (0.60, 0.545)
    mirror_at, handles = (-0.60, 1.115), [(0.14, 0.945), (0.98, 0.955)]
    plate_front, plate_rear, fin, wheel_style, text = 0.43, 0.82, (1.40, 1.572), "ten", "SXN-713"
    paint = {"roof": "#111214"}
    rail_mat = "trim"

    def regions(self, S, F, K, full):
        out = self.cladding(S, F, K, full, z=0.375, w=0.06)
        out.append(("gloss", Polygon([F(-1, 0.390), F(0.50, 0.390), F(0.56, 0.470), F(-1, 0.475)])))
        grille = Polygon([F(-1, 0.660), F(0.43, 0.660), F(0.45, 0.720), F(0.45, 0.830), F(-1, 0.835)])
        out.append(("gloss", grille))
        if full:
            out += [("chrome", box(x, 0, x + 0.022, 3).intersection(grille.buffer(-0.022))) for x in (0.05, 0.15, 0.25, 0.35)]
        lamp = Polygon([F(0.465, 0.690), F(0.70, 0.690), F(0.80, 0.710), S(-1.80, 0.760), S(-1.76, 0.840), F(0.72, 0.845), F(0.465, 0.835)])
        out += self.head_lamp(lamp, F(0.560, 0.765), 0.052, F(0.69, 0.770), 0.046, S(-1.84, 0.800), full)
        if full:
            out += [("trim", disc(F(0.68, 0.530), 0.060, 8)), ("lamp", disc(F(0.68, 0.530), 0.040, 8))]
        tail = Polygon([K(0.52, 0.800), K(0.50, 0.960), K(0.64, 0.985), S(1.88, 0.990), S(1.80, 0.950), S(1.84, 0.810), K(0.72, 0.785)])
        return out + self.tail_lamp(tail, full)

    def gaps(self, S, F, K):
        a = self.back - self.arch
        return [[S(-0.78, 1.08), S(-0.83, 0.80), S(-0.82, 0.50), S(-0.77, 0.385), S(a - 0.10, 0.385), S(a - 0.08, 0.50), S(a + 0.02, 0.70), S(1.16, 0.92), S(1.19, 1.10)], [S(0.31, 1.10), S(0.31, 0.385)],
                [S(self.front - 0.43, 0.56), S(-1.72, 0.76)], [K(0.64, 1.12), K(0.62, 1.03), K(0.49, 0.98), K(0.49, 0.78), K(0.56, 0.68), K(-1, 0.675)], [K(0.66, 0.77), S(1.80, 0.78), S(self.back + 0.39, 0.68)]]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -1.035), (0.45, -0.985), (0.72, -0.85), (0.72, -0.4), (-0.1, -0.4)]))]
        return out + ([("gap", self.gap([(-0.1, -2.02), (0.46, -1.985), (0.68, -1.88), (0.745, -1.6), (0.755, -0.85)]))] if full else [])

    def extra(self, k):
        if k.lod == 0:
            self.spoiler(k, self.lip)
        self.rails(k, 0.0, 1.50, up=0.045)


class Electric(Hatchback):
    """Electric car: one line from the short bonnet to the roof, closed nose, band of light, green plate."""
    L, W, H = 4.30, 1.80, 1.57
    front, back, R = -1.40, 1.36, 0.345
    top = [(-2.15, 0.720), (-2.02, 0.815), (-1.70, 0.905), (-1.40, 0.960), (-1.15, 0.985), (-0.40, 0.985), (0.60, 1.010), (1.40, 1.045), (1.8, 1.055), (2.15, 1.02)]
    nose_line = [(0.14, -2.07), (0.28, -2.135), (0.46, -2.15), (0.62, -2.135), (0.76, -2.07), (0.92, -1.93)]
    tail_line = [(0.16, 2.05), (0.34, 2.135), (0.50, 2.15), (0.62, 2.135), (0.70, 2.10), (0.90, 2.09), (1.08, 2.04)]
    r_nose, bow_nose, r_shoulder = 0.30, 0.26, 0.10
    screen, roof = ((-1.28, 0.975), (-0.36, 1.480)), [(-0.55, 1.485), (-0.10, 1.548), (0.35, 1.57), (0.90, 1.555), (1.40, 1.505), (1.80, 1.440)]
    rear_glass, house = ((1.66, 1.450), (2.00, 1.060)), ((0.98, 0.820), (1.49, 0.610))
    crease, hood_ridge, scoop = ([(-1.6, 0.800), (0.2, 0.840), (1.95, 0.900)], 0.014, 0.10), ([(-2.0, 0.42), (-1.2, 0.60)], 0.012, 0.10), (0.024, 0.36, 0.12)
    levels, split = [0.30, 0.52, 0.68], 11
    dlo = [(-0.95, 1.020), (-0.46, 1.290), (-0.22, 1.405), (0.20, 1.468), (0.85, 1.455), (1.25, 1.385), (1.56, 1.220), (1.52, 1.120), (0.6, 1.050)]
    pillars, seats = [(-0.58, -0.50, 0.018), (0.300, 0.300, 0.042), (1.18, 1.155, 0.018)], [(0.08, 1.385), (0.95, 1.330)]
    screen_half, rear_half, frame_mat = (0.665, 0.565), (0.60, 0.53), "gloss"
    mirror_at, handles, handle_mat, mirror_mat = (-0.66, 1.065), [], "paint", "gloss"
    plate_front, plate_rear, fin, wheel_style, rim, text = 0.36, 0.80, (1.35, 1.52), "ten", 0.70, "AEZ-317"
    paint = {"plate": "#7fc49a"}

    def regions(self, S, F, K, full):
        out = [("gloss", Polygon([F(-1, 0.1), F(0.80, 0.1), F(0.80, 0.245), F(0.60, 0.27), F(0.52, 0.345), F(-1, 0.355)])), ("gloss", Polygon([S(-0.98, 0.1), S(0.94, 0.1), S(0.94, 0.245), S(-0.98, 0.245)]))]
        out.append(("head", Polygon([F(-1, 0.705), F(0.45, 0.690), F(0.45, 0.702), F(-1, 0.717)])))
        lamp = Polygon([F(0.45, 0.655), F(0.62, 0.620), F(0.76, 0.650), S(-1.84, 0.715), S(-1.72, 0.800), S(-1.86, 0.795), F(0.64, 0.745), F(0.45, 0.715)])
        out += self.head_lamp(lamp, F(0.555, 0.680), 0.040, F(0.665, 0.692), 0.038, S(-1.84, 0.750), full)
        out.append(("gloss", Polygon([K(-1, 0.905), K(0.45, 0.905), K(0.45, 1.0), K(-1, 1.005)])))
        tail = Polygon([K(0.45, 0.900), K(0.45, 0.985), K(0.64, 0.995), S(1.86, 1.000), S(1.74, 0.970), S(1.84, 0.880), K(0.72, 0.850)])
        out += self.tail_lamp(tail, full)
        out.append(("tail", Polygon([K(-1, 0.950), K(0.45, 0.950), K(0.45, 0.965), K(-1, 0.965)])))
        out.append(("gloss", Polygon([K(-1, 0.1), K(0.70, 0.1), K(0.66, 0.36), K(-1, 0.39)])))
        if full:
            out += [("paint", Polygon([S(y - 0.10, z - 0.018), S(y + 0.10, z - 0.018), S(y + 0.10, z + 0.018), S(y - 0.10, z + 0.018)])) for y, z in ((0.14, 0.890), (1.04, 0.920))]
        return out

    def gaps(self, S, F, K):
        a = self.back - self.arch
        o = [[S(-0.86, 1.02), S(-0.93, 0.76), S(-0.92, 0.48), S(-0.86, 0.258), S(a - 0.11, 0.258), S(a - 0.09, 0.46), S(a + 0.02, 0.68), S(1.17, 0.86), S(1.22, 1.07)], [S(0.32, 1.05), S(0.315, 0.258)],
             [S(self.front - 0.41, 0.52), S(-1.82, 0.66)], [K(0.62, 1.10), K(0.655, 0.99), K(0.63, 0.70), K(0.56, 0.62), K(-1, 0.615)], [K(0.66, 0.76), S(1.86, 0.76), S(self.back + 0.38, 0.62)]]
        return o + [[S(y - 0.105, z - 0.020), S(y + 0.105, z - 0.020), S(y + 0.105, z + 0.020), S(y - 0.105, z + 0.020), S(y - 0.105, z - 0.020)] for y, z in ((0.14, 0.890), (1.04, 0.920))]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -1.325), (0.45, -1.285), (0.73, -1.13), (0.73, -0.5), (-0.1, -0.5)]))]
        return out + ([("gap", self.gap([(-0.1, -2.03), (0.45, -1.985), (0.66, -1.84), (0.735, -1.5), (0.755, -1.12)]))] if full else [])


class Van(Car):
    """Delivery van with closed sides, a sliding door on the right and two doors at the back."""
    L, W, H = 5.20, 1.98, 2.10
    front, back, R = -1.68, 1.50, 0.345
    top = [(-2.60, 0.870), (-2.45, 0.985), (-2.15, 1.075), (-1.80, 1.140), (-1.40, 1.190), (-0.80, 1.200), (2.60, 1.200)]
    nose_line = [(0.18, -2.50), (0.32, -2.58), (0.50, -2.60), (0.74, -2.585), (0.90, -2.525), (1.05, -2.40)]
    tail_line = [(0.24, 2.52), (0.32, 2.595), (0.52, 2.60), (0.56, 2.545), (1.30, 2.535)]
    section = [(0.18, -0.06), (0.30, -0.022), (0.46, -0.006), (0.80, 0.0), (1.20, -0.004)]
    plan = [(-1.0, -0.10), (-0.80, -0.035), (-0.55, 0.0), (0.90, 0.0), (1.0, -0.012)]
    crown, r_nose, r_tail, r_shoulder, bow_nose, bow_tail, corner_tail = 0.02, 0.28, 0.10, 0.04, 0.24, 0.02, 0.30
    crease, scoop, flare = ([(-2.0, 0.800), (-1.0, 0.850), (2.5, 0.860)], 0.010, 0.08), (0.012, 0.42, 0.12), 0.016
    screen, roof = ((-1.72, 1.140), (-0.88, 1.890)), [(-1.10, 1.900), (-0.60, 2.030), (0.0, 2.085), (0.9, 2.10), (1.9, 2.090), (2.55, 2.060)]
    rear_glass, house = ((2.46, 2.040), (2.535, 1.20)), ((1.18, 0.975), (1.95, 0.840))
    house_plan, house_belly, house_bow, house_bow_rear, house_crown, r_rear, r_roof, r_pillar = [(-1.0, -0.035), (-0.4, 0.0), (1.0, 0.0)], 0.018, 0.17, 0.015, 0.05, 0.10, 0.12, 0.13
    levels, split, sill, low = [0.32, 0.56, 0.78], 12, 0.25, 0.40
    screen_half, rear_half, screen_foot = (0.800, 0.690), None, 0.05
    dlo = [(-1.30, 1.215), (-1.20, 1.36), (-0.74, 1.745), (-0.62, 1.800), (-0.24, 1.815), (-0.20, 1.76), (-0.20, 1.215), (-0.90, 1.185)]
    pillars, seats = [(-1.02, -0.98, 0.022)], [(-0.36, 1.700)]
    mirror_at, mirror_size, mirror_mat, handles, handle_mat = (-1.02, 1.30), (0.22, 0.26, 0.12), "trim", [(-0.34, 1.02)], "trim"
    plate_front, plate_rear, wheel_style, rim, tread, antenna, text = 0.42, 0.72, "cover", 0.62, 0.215, False, "LXI-472"
    paint = {"metal": 0.10}
    far_house = "paint"

    def regions(self, S, F, K, full):
        out = [("trim", Polygon([F(-1, 0.1), F(0.86, 0.1), F(0.86, 0.32), F(0.62, 0.375), F(0.56, 0.47), F(-1, 0.475)])), ("trim", Polygon([K(-1, 0.1), K(-1, 0.535), K(0.86, 0.535), S(self.back + 0.45, 0.535), S(self.back + 0.42, 0.1)]))]
        out.append(("trim", Polygon([S(-1.24, 0.1), S(1.06, 0.1), S(1.06, 0.305), S(-1.24, 0.305)])))
        grille = Polygon([F(-1, 0.590), F(0.44, 0.590), F(0.56, 0.690), F(0.54, 0.790), F(-1, 0.805)])
        out.append(("trim", grille))
        if full:
            out += [("gloss", box(-1, z, 5, z + 0.022).intersection(grille.buffer(-0.018))) for z in (0.63, 0.69, 0.745)]
        lamp = Polygon([F(0.58, 0.665), F(0.74, 0.660), F(0.86, 0.700), S(-2.16, 0.815), S(-2.08, 0.935), S(-2.20, 0.930), F(0.76, 0.850), F(0.58, 0.785)])
        out += self.head_lamp(lamp, F(0.67, 0.735), 0.050, F(0.79, 0.775), 0.046, S(-2.20, 0.865), full)
        tail = Polygon([K(0.88, 0.600), K(0.80, 0.600), K(0.80, 1.120), K(0.88, 1.120), S(2.50, 1.12), S(2.50, 0.600)])
        return out + self.tail_lamp(tail, full)

    def tail_lamp(self, shape, full):
        if not full:
            return [("tail_glass", shape)]
        x0, z0, x1, z1 = shape.bounds
        inner = shape.buffer(-0.010, join_style="mitre")
        band = lambda a, b: inner.intersection(box(x0, z0 + a * (z1 - z0), x1, z0 + b * (z1 - z0)))
        return [("tail_glass", shape), ("tail", band(0.60, 0.98)), ("brake", band(0.42, 0.59)), ("indicator", band(0.21, 0.41)), ("reverse", band(0.02, 0.20))]

    def gaps(self, S, F, K):
        y = 1.02
        return [[S(-1.30, 1.21), S(-1.33, 0.90), S(-1.27, 0.32), S(-0.14, 0.32), S(-0.14, 1.23)], [S(y, 1.23), S(y, 0.70), S(y - 0.03, 0.32), S(-0.14, 0.32)], [S(self.front - 0.41, 0.54), S(-2.14, 0.70), S(-2.12, 0.80)],
                [K(-0.1, 0.545), K(0.0035, 0.545), K(0.0035, 1.22)], [K(0.78, 1.22), K(0.78, 0.548), K(-1, 0.548)], [S(1.10, 0.985), S(2.40, 0.985)]]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -1.80), (0.45, -1.74), (0.88, -1.50), (0.88, -0.9), (-0.1, -0.9)]))]
        return out + ([("gap", self.gap([(-0.1, -2.47), (0.50, -2.42), (0.74, -2.28), (0.86, -2.0), (0.89, -1.50)]))] if full else [])

    def windows(self, S, F, K, full):
        out = super().windows(S, F, K, full)
        if full:
            press = lambda a, b, z0, z1: Polygon([S(a, z0), S(b, z0), S(b, z1), S(a, z1)]).buffer(-0.05).buffer(0.05, quad_segs=2)
            out += [("gap", p.boundary.buffer(0.0025, cap_style="flat", join_style="mitre")) for p in self.panels(press)]
            out += [("gap", self.gap(g)) for g in self.house_gaps(S, F, K)]
        return out

    def panels(self, press):
        return [press(0.0, 0.92, 1.26, 1.78), press(1.12, 2.30, 1.26, 1.78)]

    def house_gaps(self, S, F, K):
        return [[S(-0.14, 1.12), S(-0.145, 1.86)], [S(1.02, 1.12), S(1.02, 1.88)], [K(-0.1, 1.12), K(0.0035, 1.12), K(0.0035, 1.95)], [K(0.80, 1.12), K(0.74, 1.93), K(-1, 1.955)]]

    def extra(self, k):
        if k.lod == 0:
            with k.use("trim"):                                    # handle of the back doors, wheel in front of the bumper step
                y = float(self.body.at(np.array(self.body.l[4]), np.array(1.0))[1])
                k.box(0.05, 0.05, 0.16, -0.05, y + 0.012, 0.98, bottom=True)


class Minibus(Van):
    """The same size with windows all round and a flatter, more upright nose."""
    L, W, H = 5.00, 1.95, 1.95
    front, back, R = -1.62, 1.42, 0.340
    top = [(-2.50, 0.880), (-2.38, 0.985), (-2.10, 1.060), (-1.75, 1.105), (-1.40, 1.140), (-0.80, 1.150), (2.50, 1.150)]
    nose_line = [(0.16, -2.42), (0.30, -2.485), (0.50, -2.50), (0.76, -2.49), (0.92, -2.445), (1.05, -2.33)]
    tail_line = [(0.20, 2.42), (0.32, 2.495), (0.50, 2.50), (0.58, 2.485), (0.64, 2.445), (1.30, 2.420)]
    section = [(0.16, -0.06), (0.27, -0.022), (0.42, -0.006), (0.76, 0.0), (1.15, -0.006)]
    r_nose, bow_nose, bow_tail, r_tail = 0.22, 0.20, 0.05, 0.16
    crease = ([(-2.0, 0.880), (2.4, 0.880)], 0.013, 0.05)
    screen, roof = ((-1.66, 1.095), (-0.92, 1.760)), [(-1.12, 1.765), (-0.60, 1.890), (0.0, 1.938), (0.8, 1.95), (1.7, 1.935), (2.42, 1.880)]
    rear_glass, house = ((2.24, 1.860), (2.42, 1.15)), ((1.13, 0.955), (1.82, 0.810))
    house_bow_rear, r_rear = 0.05, 0.12
    levels, sill, low = [0.30, 0.52, 0.74], 0.22, 0.38
    screen_half, rear_half, rear_foot = (0.795, 0.680), (0.76, 0.66), 0.05
    dlo = [(-1.26, 1.150), (-1.14, 1.32), (-0.76, 1.635), (-0.62, 1.690), (0.80, 1.715), (2.02, 1.690), (2.14, 1.60), (2.18, 1.170), (-0.60, 1.140)]
    pillars, seats, frame_mat = [(-1.00, -0.94, 0.022), (-0.16, -0.15, 0.050), (1.05, 1.045, 0.050)], [(-0.36, 1.600), (0.62, 1.565), (1.60, 1.540)], "gloss"
    mirror_at, mirror_size, mirror_mat, handles, handle_mat = (-1.00, 1.215), (0.20, 0.21, 0.12), "paint", [(-0.36, 0.965), (0.02, 0.965)], "paint"
    plate_front, plate_rear, wheel_style, rim, antenna, fin, text = 0.42, 0.82, "five", 0.64, True, (1.9, 1.912), "MHK-274"
    paint, far_house = {}, "glass"

    def regions(self, S, F, K, full):
        out = [("trim", Polygon([F(-1, 0.1), F(0.86, 0.1), F(0.86, 0.22), F(-1, 0.215)])), ("trim", Polygon([F(-1, 0.27), F(0.60, 0.27), F(0.70, 0.35), F(0.62, 0.475), F(-1, 0.475)])), ("trim", Polygon([S(-1.18, 0.1), S(1.0, 0.1), S(1.0, 0.262), S(-1.18, 0.262)]))]
        grille = Polygon([F(-1, 0.700), F(0.54, 0.700), F(0.54, 0.860), F(-1, 0.865)])
        out.append(("gloss", grille))
        if full:
            out += [("chrome", box(-1, z, 5, z + 0.012).intersection(grille)) for z in (0.735, 0.815)]
        lamp = Polygon([F(0.555, 0.690), F(0.84, 0.700), S(-2.24, 0.720), S(-2.12, 0.850), S(-2.20, 0.880), F(0.80, 0.870), F(0.555, 0.862)])
        out += self.head_lamp(lamp, F(0.650, 0.775), 0.056, F(0.79, 0.785), 0.050, S(-2.22, 0.800), full)
        tail = Polygon([K(0.77, 0.700), K(0.765, 1.070), K(0.86, 1.075), S(2.24, 1.075), S(2.27, 0.700)])
        out += self.tail_lamp(tail, full)
        out.append(("trim", Polygon([K(-1, 0.1), K(0.86, 0.1), K(0.84, 0.32), K(-1, 0.34)])))
        return out

    def gaps(self, S, F, K):
        return [[S(-1.26, 1.17), S(-1.29, 0.88), S(-1.23, 0.275), S(-0.155, 0.275), S(-0.155, 1.18)], [S(1.04, 1.18), S(1.04, 0.70), S(1.0, 0.275), S(-0.155, 0.275)], [S(self.front - 0.41, 0.52), S(-2.06, 0.70)],
                [K(0.755, 1.18), K(0.755, 0.64), K(0.70, 0.60), K(-1, 0.595)], [S(1.10, 0.945), S(2.26, 0.945)], [K(0.80, 0.64), S(2.20, 0.66), S(self.back + 0.41, 0.58)]]

    def panels(self, press):
        return []

    def house_gaps(self, S, F, K):
        return [[K(0.755, 1.08), K(0.80, 1.20), K(0.715, 1.82), K(-1, 1.850)]]

    def extra(self, k):
        if k.lod == 0:
            self.spoiler(k, 0.55, out=0.06)


class Oldtimer(HatchbackOld):
    """Box-shaped saloon of the 1970s with round lamps and chrome bumpers."""
    L, W, H = 4.05, 1.62, 1.42
    front, back, R = -1.36, 1.06, 0.295
    top = [(-1.99, 0.800), (-1.90, 0.830), (-1.40, 0.870), (-0.90, 0.905), (-0.30, 0.915), (0.6, 0.915), (1.30, 0.910), (1.70, 0.900), (1.98, 0.875)]
    nose_line = [(0.18, -1.90), (0.30, -1.945), (0.46, -1.950), (0.60, -1.945), (0.76, -1.955), (0.88, -1.92)]
    tail_line = [(0.20, 1.86), (0.34, 1.925), (0.60, 1.945), (0.80, 1.955), (0.95, 1.93)]
    section = [(0.16, -0.060), (0.28, -0.035), (0.46, -0.014), (0.66, 0.0), (0.76, -0.004), (0.92, -0.040)]
    plan = [(-1.0, -0.035), (-0.7, -0.010), (-0.4, 0.0), (0.4, 0.0), (0.7, -0.012), (1.0, -0.040)]
    crown, r_shoulder, r_nose, r_tail, bow_nose, bow_tail, flare, bow_power = 0.05, 0.045, 0.07, 0.07, 0.03, 0.03, 0.012, 2.0
    corner_nose, corner_tail = 0.26, 0.34
    screen, roof = ((-0.80, 0.905), (-0.38, 1.345)), [(-0.50, 1.355), (-0.10, 1.405), (0.30, 1.42), (0.65, 1.408), (0.92, 1.372)]
    rear_glass, house = ((0.86, 1.360), (1.16, 0.915)), ((0.91, 0.700), (1.36, 0.590))
    r_pillar, r_rear, r_roof, house_bow, house_bow_rear, house_crown, house_belly = 0.06, 0.06, 0.07, 0.07, 0.06, 0.05, 0.012
    crease, scoop, hood_ridge = ([(-1.9, 0.745), (1.9, 0.745)], 0.012, 0.03), (0.0, 0.33, 0.10), ([(-1.9, 0.30), (-0.9, 0.36)], 0.008, 0.05)
    levels, split, sill, low = [0.32, 0.55], 8, 0.225, 0.34
    dlo = [(-0.56, 0.945), (-0.30, 1.240), (-0.16, 1.315), (0.25, 1.335), (0.66, 1.318), (0.86, 1.170), (0.96, 0.970), (0.94, 0.945)]
    pillars, seats, frame_mat = [(0.215, 0.215, 0.040), (0.72, 0.72, 0.014)], [(0.02, 1.205), (0.72, 1.150)], "chrome"
    screen_half, rear_half, rear_foot = (0.600, 0.525), (0.560, 0.500), 0.045
    mirror_at, handles, mirror_size, mirror_mat, handle_mat = (-0.46, 0.985), [(0.10, 0.815), (0.80, 0.815)], (0.125, 0.085, 0.05), "chrome", "chrome"
    plate_front, plate_rear, antenna = None, 0.625, False
    wheel_style, rim, tread, text, rear_wiper = "steel", 0.60, 0.160, "IFZ-431", False
    paint = {"metal": 0.05, "rim": "#a6a8a8", "trim": "#1c1d1e"}

    def regions(self, S, F, K, full):
        out = []
        grille = Polygon([F(-1, 0.575), F(0.70, 0.575), F(0.70, 0.785), F(-1, 0.785)])
        if full:
            out.append(("chrome", grille.buffer(0.010, join_style="mitre")))
        out.append(("trim", grille))
        if full:
            out += [("rim", box(-1, z, 5, z + 0.007).intersection(grille)) for z in (0.605, 0.640, 0.675, 0.710, 0.745)]
            for x, r in ((0.590, 0.088), (0.400, 0.074)):
                out += [("chrome", disc(F(x, 0.680), r, 12)), ("h/lamp", disc(F(x, 0.680), r - 0.012, 12)), ("h/head", disc(F(x, 0.680), r * 0.45, 8))]
        else:
            out.append(("lamp", Polygon([F(0.33, 0.600), F(0.67, 0.600), F(0.67, 0.760), F(0.33, 0.760)])))
        out.append(("indicator", Polygon([F(0.52, 0.505), F(0.66, 0.505), F(0.66, 0.548), F(0.52, 0.548)])))
        tail = Polygon([K(0.42, 0.560), K(0.70, 0.560), K(0.70, 0.720), K(0.42, 0.720)])
        out += [("chrome", tail.buffer(0.010, join_style="mitre")), ("tail_glass", tail)]
        if full:
            x0, z0, x1, z1 = tail.bounds
            out += [("indicator", box(x0, z0, x0 + 0.09, z1)), ("tail", box(x0 + 0.095, z0, x0 + 0.19, z1)), ("reverse", box(x0 + 0.195, z0, x1, z0 + 0.07)), ("brake", box(x0 + 0.195, z0 + 0.075, x1, z1))]
            out += [("chrome", Polygon([S(-0.95, 0.700), S(0.66, 0.700), S(0.66, 0.712), S(-0.95, 0.712)]))]
        return out

    def gaps(self, S, F, K):
        a = self.back - self.arch
        return [[S(-0.62, 0.94), S(-0.64, 0.60), S(-0.60, 0.255), S(a - 0.06, 0.255), S(a - 0.04, 0.40), S(a + 0.06, 0.56), S(0.98, 0.66), S(1.0, 0.94)], [S(0.225, 0.94), S(0.225, 0.255)], [K(0.60, 0.93), K(0.60, 0.745), K(0.40, 0.735), K(0.40, 0.545), K(-1, 0.54)]]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -0.870), (0.40, -0.855), (0.60, -0.800), (0.60, -0.4), (-0.1, -0.4)]))]
        return out + ([("gap", self.gap([(-0.1, -1.900), (0.60, -1.890), (0.64, -1.4), (0.64, -0.82)])), ("gap", self.gap([(-0.1, 1.215), (0.60, 1.195), (0.62, 1.90)]))] if full else [])

    def bumper(self, k, y, z, w, h=0.105, side=0.34, back=False, mat="chrome", out=0.075):
        """Bent bumper bar."""
        s = 1 if back else -1
        x = w / 2
        path = [(-x, y - s * side), (-x, y - s * 0.05), (-x + 0.07, y + s * out * 0.75), (0, y + s * out), (x - 0.07, y + s * out * 0.75), (x, y - s * 0.05), (x, y - s * side)]
        if k.lod:
            path = [path[1], path[2], path[4], path[5]]
        prof = [(-0.012, 0.0), (0.012, 0.012), (0.026, h * 0.5), (0.012, h - 0.012), (-0.012, h)] if k.lod == 0 else [(0, 0), (0.02, h / 2), (0, h)]
        with k.use(mat):
            k.sweep(prof, path if not back else path[::-1], z=z, caps=False)

    def extra(self, k):
        self.bumper(k, self.y0 + 0.075, 0.385, self.W - 0.02)
        self.bumper(k, self.y1 - 0.075, 0.395, self.W - 0.02, back=True)
        number_plate(k, self.text, self.y0 - 0.030, 0.440)


class Trabant(Oldtimer):
    """Small two-stroke car of the GDR: round front wings, small fins at the back, band and roof in the second colour."""
    L, W, H = 3.55, 1.50, 1.44
    front, back, R = -1.10, 0.92, 0.268
    top = [(-1.74, 0.760), (-1.62, 0.835), (-1.35, 0.880), (-0.85, 0.915), (-0.30, 0.920), (0.6, 0.925), (1.20, 0.930), (1.55, 0.915), (1.74, 0.880)]
    nose_line = [(0.18, -1.64), (0.30, -1.690), (0.48, -1.715), (0.70, -1.705), (0.86, -1.63)]
    tail_line = [(0.20, 1.62), (0.34, 1.685), (0.60, 1.705), (0.80, 1.715), (0.95, 1.69)]
    section = [(0.16, -0.055), (0.28, -0.030), (0.46, -0.008), (0.62, 0.0), (0.78, -0.012), (0.94, -0.045)]
    plan = [(-1.0, -0.060), (-0.75, -0.020), (-0.45, 0.0), (0.4, 0.0), (0.7, -0.015), (1.0, -0.055)]
    r_shoulder, r_nose, r_tail, bow_nose, bow_tail, crown = 0.075, 0.13, 0.09, 0.10, 0.06, 0.10
    corner_nose, corner_tail = 0.28, 0.30
    screen, roof = ((-0.72, 0.905), (-0.36, 1.365)), [(-0.48, 1.375), (-0.10, 1.427), (0.25, 1.44), (0.60, 1.425), (0.90, 1.385)]
    rear_glass, house = ((0.84, 1.372), (1.17, 0.925)), ((0.92, 0.655), (1.38, 0.555))
    r_pillar, r_rear, r_roof = 0.07, 0.07, 0.09
    crease, hood_ridge = ([(-1.6, 0.800), (0.4, 0.795), (1.7, 0.830)], 0.014, 0.05), None
    levels, split, sill, low = [0.32, 0.46, 0.58], 8, 0.225, 0.32
    dlo = [(-0.50, 0.960), (-0.28, 1.250), (-0.14, 1.335), (0.25, 1.355), (0.66, 1.338), (0.88, 1.180), (0.96, 0.985), (0.94, 0.960)]
    pillars, seats = [(0.300, 0.300, 0.045)], [(0.06, 1.215)]
    screen_half, rear_half = (0.565, 0.495), (0.52, 0.465)
    mirror_at, handles = (-0.42, 1.0), [(0.20, 0.840)]
    plate_front, plate_rear, wheel_style, text = None, 0.560, "steel", "TNA-172"
    tread = 0.150
    paint = {"metal": 0.0, "roof": "#d9d4c4", "rim": "#cfccc2", "trim": "#1c1d1e"}

    def regions(self, S, F, K, full):
        band = Polygon([S(-1.32, 0.640), S(1.66, 0.655), S(1.66, 0.765), S(-1.32, 0.765)])
        out = [("roof", band)]
        grille = Polygon([F(-1, 0.520), F(0.36, 0.520), F(0.42, 0.600), F(0.36, 0.735), F(-1, 0.735)])
        if full:
            out.append(("chrome", grille.buffer(0.012, join_style="mitre")))
        out.append(("trim", grille))
        if full:
            out += [("chrome", box(-1, z, 5, z + 0.008).intersection(grille)) for z in (0.560, 0.600, 0.640, 0.680)]
            out += [("chrome", disc(F(0.555, 0.665), 0.092, 14)), ("h/lamp", disc(F(0.555, 0.665), 0.080, 12)), ("h/head", disc(F(0.555, 0.665), 0.034, 8))]
        else:
            out.append(("lamp", disc(F(0.555, 0.665), 0.09, 6)))
        out.append(("indicator", Polygon([F(0.50, 0.480), F(0.62, 0.480), F(0.62, 0.535), F(0.50, 0.535)])))
        tail = Polygon([K(0.60, 0.570), K(0.69, 0.570), K(0.68, 0.790), K(0.60, 0.790)])
        x0, z0, x1, z1 = tail.bounds
        out += [("tail_glass", tail)]
        if full:
            out += [("indicator", box(x0, z1 - 0.075, x1, z1).intersection(tail)), ("tail", box(x0, z0 + 0.075, x1, z1 - 0.08).intersection(tail)), ("brake", box(x0, z0, x1, z0 + 0.07).intersection(tail))]
            out += [("chrome", p.buffer(0.004)) for p in (LineString([S(-1.32, 0.640), S(1.66, 0.655)]), LineString([S(-1.32, 0.765), S(1.66, 0.765)]))]
        return out

    def gaps(self, S, F, K):
        a = self.back - self.arch
        return [[S(-0.56, 0.94), S(-0.60, 0.60), S(-0.56, 0.255), S(0.32, 0.255), S(0.36, 0.60), S(0.34, 0.95)], [K(0.52, 0.93), K(0.52, 0.50), K(-1, 0.495)]]

    def lid_regions(self, full):
        out = [("trim", Polygon([(-0.1, -0.780), (0.40, -0.765), (0.56, -0.710), (0.56, -0.4), (-0.1, -0.4)]))]
        return out + ([("gap", self.gap([(-0.1, -1.640), (0.38, -1.615), (0.50, -1.45), (0.56, -0.80)])), ("gap", self.gap([(-0.1, 1.225), (0.50, 1.205), (0.52, 1.66)]))] if full else [])

    def extra(self, k):
        self.bumper(k, self.y0 + 0.060, 0.350, self.W - 0.04, h=0.095, mat="chrome")
        self.bumper(k, self.y1 - 0.060, 0.360, self.W - 0.04, h=0.095, back=True)
        number_plate(k, self.text, self.y0 - 0.045, 0.400)


class Taxi(Saloon):
    """Yellow Budapest taxi: the saloon with a chequered band along the doors and a sign on the roof."""
    text = "TXI-342"
    wheel_style, split = "cover", 9
    paint = {"paint": "#e3a816", "low": "#c4962a", "tint": False, "metal": 0.05}

    def regions(self, S, F, K, full):
        out = super().regions(S, F, K, full)
        h, y0, n = 0.062, -0.70, 18
        z = lambda y: 0.690 + 0.022 * (y + 1.0) / 2.2
        band = lambda a, b, lo, hi: Polygon([S(a, z(a) + lo), S(b, z(b) + lo), S(b, z(b) + hi), S(a, z(a) + hi)])
        y1 = 0.92
        out.append(("plate", band(y0, y1, 0.0, h * 2)))
        if full:
            d = (y1 - y0) / n
            out += [("ink", band(y0 + i * d, y0 + (i + 1) * d, h * (i % 2), h * (i % 2 + 1))) for i in range(n)]
        else:
            out.append(("ink", band(y0, y1, h * 0.5, h * 1.5)))
        return out

    def draw_parts(self, k):
        super().draw_parts(k)
        k.material("sign", "#f2c838", rough=0.35, kind="light", lit=0.45, vary=0.0)
        y, z = 0.02, 1.452
        ring = lambda w, d, h: [(-w, y - d, z + h), (w, y - d, z + h), (w, y + d, z + h), (-w, y + d, z + h)]
        if k.lod == 1:
            with k.use("sign"):
                outline_loft(k, [ring(0.30, 0.07, 0.0), ring(0.25, 0.045, 0.14)], (False, True))
            return
        with k.use("sign"):
            r = [ring(0.30, 0.075, 0.02), ring(0.285, 0.065, 0.10), ring(0.24, 0.045, 0.145)]
            for a, b in zip(r[:-1], r[1:]):
                for i in range(4):
                    j = (i + 1) % 4
                    k.face([a[i], a[j], b[j], b[i]])
            k.face(r[-1])
        with k.use("trim"):
            k.box(0.56, 0.12, 0.05, 0, y, z - 0.025)
        with k.use("ink"):
            size, step = 0.050, 0.066
            for s in (0, 180):
                with k.at(0, y, 0, yaw=s):
                    for i, c in enumerate("TAXI"):
                        for (ax, az), (bx, bz) in STROKES[c]:
                            x0 = (i - 2) * step + (step - size) / 2
                            a, b = np.array([x0 + ax * size, z + 0.022 + az * size]), np.array([x0 + bx * size, z + 0.022 + bz * size])
                            d = (b - a) / np.linalg.norm(b - a) * 0.0065
                            t = np.array([d[1], -d[0]])
                            k.face([(u, -0.0775 + (v - z - 0.02) * 0.125, v) for u, v in (a + t, b + t, b - t, a - t)])

    def far(self, k):
        super().far(k)
        k.material("sign", "#f2c838", rough=0.35, kind="light", lit=0.45, vary=0.0)
        with k.nocollide(), k.use("sign"):
            k.mesh([(-0.28, -0.05, 1.45), (0.28, -0.05, 1.45), (0.28, 0.09, 1.45), (-0.28, 0.09, 1.45), (-0.24, 0.02, 1.60), (0.24, 0.02, 1.60)], [[0, 1, 5], [0, 5, 4], [2, 3, 4], [2, 4, 5], [1, 2, 5], [3, 0, 4]])


class Scooter:
    """Motor scooter on its centre stand, with a case behind the seat."""
    front, back, R = -0.665, 0.635, 0.240

    def rings(self, items, n, power=2.6):
        """Rings across the length: (y, width, z below, z above) each."""
        out = []
        for y, w, z0, z1 in items:
            q = squircle(n, w, z1 - z0, power, 0.3)
            out.append(np.column_stack([q[:, 0], np.full(n, y), (z0 + z1) / 2 + q[:, 1]]))
        return out

    def level_rings(self, items, n, power=2.8):
        """Rings at a height: (z, y of the middle, width, depth) each."""
        out = []
        for z, y, w, d in items:
            q = squircle(n, w, d, power, 0.3)
            out.append(np.column_stack([q[:, 0], y + q[:, 1], np.full(n, z)]))
        return out

    def __call__(self, k):
        materials(k, rim="#8f9294", plate="#e9e9e4")
        if k.lod == 2:
            return self.far(k)
        n = (12, 8)[k.lod]
        some = lambda x: x if k.lod == 0 else x[::2] if len(x) % 2 else [x[0], x[len(x) // 2], x[-1]]
        body = [(0.04, 0.20, 0.34, 0.62), (0.16, 0.30, 0.34, 0.70), (0.42, 0.37, 0.40, 0.745), (0.66, 0.34, 0.50, 0.765), (0.86, 0.22, 0.62, 0.775), (0.94, 0.12, 0.67, 0.765)]
        shield = [(0.27, -0.340, 0.30, 0.10), (0.42, -0.375, 0.41, 0.12), (0.64, -0.425, 0.42, 0.15), (0.82, -0.465, 0.36, 0.17), (0.94, -0.470, 0.26, 0.17)]
        seat = [(0.02, 0.18, 0.66, 0.765), (0.16, 0.27, 0.68, 0.800), (0.40, 0.30, 0.71, 0.805), (0.50, 0.30, 0.72, 0.835), (0.74, 0.24, 0.74, 0.845), (0.80, 0.16, 0.75, 0.815)]
        with k.use("paint"):
            outline_loft(k, self.rings(some(body), n))
            outline_loft(k, self.level_rings(some(shield), n))
        with k.use("trim"):
            outline_loft(k, self.rings(some(seat), n))
            k.box(0.34, 0.50, 0.075, 0, -0.12, 0.265, bottom=k.lod == 0)
            outline_loft(k, self.level_rings([(0.80, 0.815, 0.34, 0.30), (0.835, 0.835, 0.40, 0.36), (0.96, 0.835, 0.40, 0.36), (1.08, 0.825, 0.34, 0.30), (1.10, 0.825, 0.24, 0.20)][:: 1 if k.lod == 0 else 2], n, 3.5))
            outline_loft(k, self.rings([(0.20, 0.10, 0.24, 0.42), (0.46, 0.16, 0.22, 0.44), (0.72, 0.10, 0.19, 0.31)], min(n, 8)))
        with k.nocollide():
            for _ in k.mirrored("x"):
                for y in (self.front, self.back):
                    wheel(k, 0.052, y, self.R, 0.052, 0.62, "five", n=14)
            self.parts(k)

    def far(self, k):
        """Far away, and what stops the skater."""
        with k.use("paint"):
            k.box(0.34, 0.86, 0.32, 0, 0.48, 0.42)
            k.box(0.40, 0.13, 0.66, 0, -0.43, 0.27)
        with k.use("trim"):
            k.box(0.28, 0.72, 0.08, 0, 0.40, 0.74)
            k.box(0.34, 0.50, 0.08, 0, -0.12, 0.265)
            k.box(0.38, 0.34, 0.27, 0, 0.835, 0.82)
            with k.nocollide():
                k.box(0.68, 0.05, 0.05, 0, -0.40, 1.0)
        with k.nocollide(), k.use("rubber"):
            for y in (self.front, self.back):
                k.box(0.10, 0.44, 0.46, 0, y, 0.0)

    def parts(self, k):
        full, R = k.lod == 0, self.R
        t = np.radians(np.linspace(35, 178, 8 if full else 4))      # mudguard in front
        ring = [np.array([(x, self.front - (R + o) * math.cos(a), R + (R + o) * math.sin(a)) for x, o in ((-0.070, 0.004), (-0.055, 0.032), (0.0, 0.042), (0.055, 0.032), (0.070, 0.004))]) for a in t]
        with k.use("paint"):
            for a, b in zip(ring[:-1], ring[1:]):
                m = (a.mean(0) + b.mean(0)) / 2 - [0, self.front, R]
                for i in range(4):
                    q = np.array([a[i], a[i + 1], b[i + 1], b[i]])
                    f = [[0, 1, 2], [0, 2, 3]]
                    if np.cross(q[1] - q[0], q[2] - q[0]) @ (m * [0, 1, 1] + [(-0.1, 0, 0, 0.1)[i], 0, 0]) < 0:
                        f = [[0, 2, 1], [0, 3, 2]]
                    k.mesh(q, f)
            outline_loft(k, [r + [0, 0, 0] for r in self.level_rings([(0.94, -0.465, 0.20, 0.17), (0.985, -0.455, 0.27, 0.20), (1.05, -0.435, 0.24, 0.16), (1.075, -0.42, 0.14, 0.09)], 10 if full else 6)])
        with k.use("trim"):
            for x in (-0.075, 0.075):
                k.beam((x, self.front + 0.01, R), (x * 0.8, -0.50, 0.62), 0.032, 0.040)
                k.beam((x * 1.5, 0.30, 0.26), (x * 2.0, 0.36, 0.01), 0.020, 0.020)
            k.tube([(-0.345, -0.365, 1.015), (-0.12, -0.42, 1.045), (0.12, -0.42, 1.045), (0.345, -0.365, 1.015)], 0.016, n=6)
            k.beam((0, 0.88, 0.62), (0, 1.00, 0.44), 0.16, 0.012, up=(1, 0, 0))
        with k.use("rim_dark"):
            k.tube([(-0.150, 0.20, 0.25), (-0.175, 0.40, 0.27), (-0.180, 0.50, 0.30), (-0.185, 0.88, 0.36)], [0.018, 0.025, 0.055, 0.050], n=8)
        with k.use("disc"):
            k.beam((-0.232, 0.52, 0.315), (-0.236, 0.82, 0.362), 0.006, 0.07)
        if full:
            for s in k.mirrored("x"):
                with k.use("rubber"):
                    k.tube([(0.235, -0.395, 1.028), (0.355, -0.363, 1.014)], 0.020, n=6)
                with k.use("trim"):
                    k.beam((0.20, -0.40, 1.04), (0.300, -0.43, 1.235), 0.012, 0.012)
                    r = []
                    for y, e in ((-0.435, 1.0), (-0.465, 0.75)):
                        q = squircle(8, 0.135 * e, 0.085 * e, 2.4, 0.2)
                        r.append(np.column_stack([0.315 + q[:, 0], np.full(8, y), 1.265 + q[:, 1]]))
                    outline_loft(k, r, (False, True))
                with k.use("glass_far"):
                    k.mesh(np.concatenate([[r[0].mean(0)], r[0]]), [[0, 1 + (i + 1) % 8, 1 + i] for i in range(8)])
                with k.use(Car.sided("indicator", s)):
                    k.box(0.075, 0.035, 0.050, 0.120, -0.525, 0.760, bottom=True)
                    k.box(0.070, 0.030, 0.040, 0.095, 0.885, 0.700, bottom=True)
        with k.use("lamp"):
            k.mesh([(-0.085, -0.557, 0.965), (0.085, -0.557, 0.965), (0.100, -0.556, 1.005), (0.075, -0.535, 1.045), (-0.075, -0.535, 1.045), (-0.100, -0.556, 1.005)], [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5]])
        with k.use("head"):
            k.mesh([(-0.050, -0.561, 0.980), (0.050, -0.561, 0.980), (0.055, -0.559, 1.010), (0.0, -0.552, 1.030), (-0.055, -0.559, 1.010)], [[0, 1, 2], [0, 2, 3], [0, 3, 4]])
        with k.use("tail"):
            k.box(0.130, 0.030, 0.055, 0, 0.945, 0.690, bottom=True)
        with k.use("plate"):
            with k.at(0, 0.985, 0.500, yaw=180, pitch=-20):
                k.face([(-0.12, 0, -0.085), (0.12, 0, -0.085), (0.12, 0, 0.085), (-0.12, 0, 0.085)])
        if full:
            with k.at(0, 0.985, 0.500, yaw=180, pitch=-20), k.use("ink"):
                for row, word in ((0.012, "UKL"), (-0.068, "417")):
                    for i, c in enumerate(word):
                        for (ax, az), (bx, bz) in STROKES[c]:
                            a, b = np.array([(i - 1.5) * 0.062 + 0.012 + ax * 0.038, row + az * 0.036]), np.array([(i - 1.5) * 0.062 + 0.012 + bx * 0.038, row + bz * 0.036])
                            d = (b - a) / np.linalg.norm(b - a) * 0.005
                            t = np.array([d[1], -d[0]])
                            k.face([(u, -0.002, v) for u, v in (a + t, b + t, b - t, a - t)])

    def info(self):
        return {"edges": [], "wheels": [[0.0, self.front, self.R, self.R], [0.0, self.back, self.R, self.R]], "lit": LIT, "length": 1.9, "width": 0.7}


MODELS = {"car_small": Small, "car_hatchback": Hatchback, "car_hatchback_old": HatchbackOld, "car_saloon": Saloon, "car_estate": Estate, "car_suv": Suv, "car_suv_small": SuvSmall,
          "car_van": Van, "car_minibus": Minibus, "car_electric": Electric, "car_oldtimer": Oldtimer, "car_trabant": Trabant, "car_taxi": Taxi, "motorbike": Scooter}

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(MODELS)
    for name in names:
        m = MODELS[name]() if isinstance(MODELS[name], type) else MODELS[name]
        export(name, m, group="props", rays=(48, 32, 32), solid_level=2, info=m.info())
