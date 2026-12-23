"""Parts that the bridges of group 2 share: the line of the road, bodies that follow it, lattice bars, railings, piers, lanterns.

All bridges are modelled in the frame of docs/landmarks.md: x along the bridge, y across it, z = 0 at the water (WATER metres above the sea).
The ground step lays the road, the footways and the tracks on the line that `Road` describes; everything here goes beside or below it.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kit.kit as _kit  # noqa: E402
from kit.kit import _earcut  # noqa: E402

WATER = 96.5                                                       # altitude of z = 0
FOOTWAY = 0.12                                                     # footways lie this much above the line of the road (manual of the kit)
BELOW = 0.07                                                       # the body of the deck ends this much under the line of the road


def coarse_light(shortest=7.0, always=18.0, tolerance=0.22, rounds=1):
    """Export splits every edge over 1 m where the light changes. A bridge has thousands of thin bars whose light changes all along: the Chain Bridge grew from 95 000 to
    381 000 triangles. This run splits only edges over `shortest` metres, in fewer rounds. (The kit has no parameter for it; report of group 2.)"""
    _kit.REFINE = [(shortest, always, tolerance, rounds), (12.0, 45.0, 0.3, 1), None]


class Road:
    """Line of the road surface along the middle of a bridge. points: [(x, altitude above the sea), ...]; mid(x): y of the middle."""

    def __init__(self, points, mid=lambda x: 0.0 * x):
        p = np.asarray(sorted(points), float)
        p = p[np.concatenate([[True], np.diff(p[:, 0]) > 0.05])]     # one point where two parts of the line meet
        self.x, self.alt, self.mid = p[:, 0], p[:, 1], mid
        slope = np.abs(np.diff(self.alt) / np.diff(self.x))
        if slope.max() > 0.0601:
            i = int(slope.argmax())
            raise ValueError(f"slope of {100 * slope[i]:.1f} percent between x = {self.x[i]:.0f} and {self.x[i + 1]:.0f}")

    def z(self, x):
        """Height of the road surface in the frame of the model."""
        return np.interp(x, self.x, self.alt) - WATER

    def deck(self):
        """The line for export(deck=...)."""
        return [(float(x), float(self.mid(x)), float(a)) for x, a in zip(self.x, self.alt)]


def land(site, x0, alt0, sign, slope=0.055, step=4.0, mid=lambda x: 0.0, first=None, far=90):
    """Points (x, altitude) of a ramp from x0 outwards (sign = +1 or -1) down (or up) to the terrain, no steeper than `slope`. first: slope of the bridge
    at x0 (positive = falling outwards), from which the ramp turns gently into its own slope. Says so loudly when the terrain does not fit the bridge."""
    base, pts, a, x, s = site.altitude(), [], alt0, x0, first or 0.0
    ground = lambda q: base + float(site.ground(q, mid(q)))
    if ground(x0 + sign * 20) - alt0 > 1.5:
        print(f"WARNING: at x = {x0 + sign * 20:.0f} the terrain ({ground(x0 + sign * 20):.1f} m) is higher than the end of the bridge ({alt0:.1f} m); the road ends level 8 m behind the bridge")
        return [(x0 + sign * 4, alt0 - 0.02), (x0 + sign * 8, alt0 - 0.03)]
    for _ in range(int(far / step)):
        x += sign * step
        want = np.clip((a - ground(x + sign * 6)) / 14.0, -slope, slope)              # aims at the ground 14 m ahead, so that it meets it softly
        s += np.clip(want - s, -0.014, 0.014)
        a -= s * step
        pts.append((x, a))
        gap = a - ground(x)
        if abs(gap) < 0.12 or gap * (a + s * step - ground(x - sign * step)) < 0:        # met or crossed
            return pts
    print(f"WARNING: the ramp from x = {x0:.0f} does not reach the terrain within {far} m; {a - ground(x):.1f} m are left")
    return pts


def beside(line, path, step=12.0):
    """A second deck line along `path` [(x, y), ...] at the altitude of the nearest point of the main line [(x, y, altitude), ...]. The map shows many footways, tracks and
    roadways of a bridge as decks of their own; pipeline/decks.py gives such a deck the height of a line only if the line runs inside its outline."""
    L = np.asarray(line, float)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(L[:, :2], axis=0).T))])
    P = pieces([(x, y, 0.0) for x, y in path], step)
    alt = np.interp(shapely.line_locate_point(shapely.linestrings(L[:, :2]), shapely.points(P[:, :2])), run, L[:, 2])
    return [(float(x), float(y), float(a)) for (x, y, _), a in zip(P, alt)]


def strips(site, r):
    """Union of all surfaces that the ground step lays on bridges near the site, in the local frame."""
    return shapely.union_all([shapely.make_valid(g) for _, _, g in site.decks(r)], grid_size=0.001)


# ---- bodies that follow a line ----------------------------------------------------------------------------------------------------------------

def _unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def loft(k, rows, mats=None, caps=False, closed=True, across=()):
    """Body through sections: rows [n stations, m corners, 3], the corners counter-clockwise when one looks back from the last station to the first
    (for a body along x: counter-clockwise in the plane y, z). mats: material of each side or None; across: sides whose pattern runs across."""
    P = np.asarray(rows, float)
    n, m = P.shape[:2]
    for j in range(m if closed else m - 1):
        a, b = P[:, j], P[:, (j + 1) % m]
        t = _unit(np.gradient((a + b) / 2, axis=0)) if n > 1 else None
        nr = _unit(np.cross(b - a, t))
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff((a + b) / 2, axis=0), axis=1))])
        w = np.linalg.norm(b - a, axis=1)
        w0 = float(np.abs(a[0] - b[0]) @ [0.0, 0.0, 1.0])
        lo, hi = (np.column_stack([run, a[:, 2]]), np.column_stack([run, b[:, 2]])) if w0 > 0.7 * w[0] else (np.column_stack([run, 0 * w]), np.column_stack([run, w]))
        if j in across:
            lo, hi = np.column_stack([0 * w, run]), np.column_stack([w, run])
        i = np.arange(n - 1)
        f = np.concatenate([np.column_stack([i, i + n, i + n + 1]), np.column_stack([i, i + n + 1, i + 1])])
        mat = mats[j] if mats else None
        old = k.mat
        if mat:
            k.mat = k.names[mat]
        k.mesh(np.concatenate([a, b]), f, np.concatenate([lo, hi]), np.concatenate([nr, nr]))
        k.mat = old
    if caps and closed:
        k.face(P[0][::-1]); k.face(P[-1])


def bar(k, x, y, z, w, h, mats=None, caps=True, across=()):
    """Body of rectangular section along the bridge: stations x, middle y (number or array), underside z (array), width w and height h (numbers or arrays).
    Sides: 0 underside, 1 +y, 2 top, 3 -y."""
    x, y, z, w, h = np.broadcast_arrays(*[np.asarray(q, float) for q in (x, y, z, w, h)])
    c = [np.column_stack([x, y + sy * w / 2, z + sz * h]) for sy, sz in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
    loft(k, np.stack(c, 1), mats, caps, across=across)


SIDES = ((-1, -1), (1, -1), (1, 1), (-1, 1))


def bars(k, A, B, w, h=None, up=(0, 0, 1), sides=(0, 1, 2, 3), caps=False):
    """Many square bars at once: w across, h along `up`. sides: 0 below, 1 right, 2 top, 3 left (seen from A to B)."""
    A, B = np.asarray(A, float).reshape(-1, 3), np.asarray(B, float).reshape(-1, 3)
    h = h or w
    d = B - A
    L = np.linalg.norm(d, axis=1)
    keep = L > 1e-6
    if not keep.any() or k.small(w, h, L.max()):
        return
    A, B, L, d = A[keep], B[keep], L[keep], d[keep] / L[keep][:, None]
    s = np.cross(d, up)
    bad = np.linalg.norm(s, axis=1) < 1e-6
    s[bad] = np.cross(d[bad], (1, 0, 0))
    s = _unit(s)
    t = np.cross(s, d)
    c = [A + s * (a * w / 2) + t * (b * h / 2) for a, b in SIDES]
    for i in sides:
        j = (i + 1) % 4
        e = d * L[:, None]
        v = np.stack([c[i], c[i] + e, c[j] + e, c[j]], 1).reshape(-1, 3)
        wd = w if i in (0, 2) else h
        uv = np.stack([np.zeros((len(L), 2)), np.column_stack([L, 0 * L]), np.column_stack([L, 0 * L + wd]), np.tile([0.0, wd], (len(L), 1))], 1).reshape(-1, 2)
        q = np.arange(len(L))[:, None] * 4
        k.mesh(v, np.concatenate([q + [0, 1, 2], q + [0, 2, 3]]), uv)
    if caps:
        q = np.arange(len(L))[:, None] * 4
        uv = np.tile([[0.0, 0.0], [w, 0.0], [w, h], [0.0, h]], (len(L), 1))
        for e, order in ((0.0, (3, 2, 1, 0)), (1.0, (0, 1, 2, 3))):
            v = np.stack([c[i] + d * (e * L)[:, None] for i in order], 1).reshape(-1, 3)
            k.mesh(v, np.concatenate([q + [0, 1, 2], q + [0, 2, 3]]), uv)


def veil(k, low, high, period, mat, cross=True, both=True):
    """Lattice seen from far away: a sheet between two lines [n, 3] with the "lattice" material `mat` (size 1 x 1, line = share of a panel that is bar).
    cross: two families of slanting bars that cross once in each panel of `period` metres; else upright bars."""
    low, high = np.asarray(low, float), np.asarray(high, float)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(low[:, :2], axis=0), axis=1))]) / period
    n = len(low)
    if cross:
        lo, hi = np.column_stack([run + 0.5, run + 0.5]), np.column_stack([run + 1.5, run - 0.5])
    else:
        lo, hi = np.column_stack([run + 0.5, 0 * run]), np.column_stack([run + 0.5, 0 * run])
    i = np.arange(n - 1)
    f = np.concatenate([np.column_stack([i, i + 1, i + n + 1]), np.column_stack([i, i + n + 1, i + n])])
    d = _unit(np.cross(np.gradient(low, axis=0), high - low)) * 0.012                # the two faces lie 2 cm apart
    with k.use(mat):
        k.mesh(np.concatenate([low + d, high + d]), f, np.concatenate([lo, hi]))
        if both:
            k.mesh(np.concatenate([low - d, high - d]), f[:, ::-1], np.concatenate([lo, hi]))


def pieces(path, step):
    """Points on a line in space, evenly spaced about `step` apart (its corners are kept)."""
    P = np.asarray(path, float)
    out = [P[:1]]
    for a, b in zip(P[:-1], P[1:]):
        m = max(1, int(round(np.linalg.norm(b - a) / step)))
        out.append(a + (b - a) * (np.arange(1, m + 1) / m)[:, None])
    return np.concatenate(out)


def drape(k, poly, road, lift=0.0, up=True, step=10.0, uv=None):
    """A polygon laid on the line of the road: cut where the slope changes, lift metres above the road surface."""
    if poly.is_empty:
        return
    x0, _, x1, _ = poly.bounds
    cuts = np.unique(np.concatenate([[x0 - 1, x1 + 1], road.x[(road.x > x0) & (road.x < x1)]]))
    for a, b in zip(cuts[:-1], cuts[1:]):
        part = shapely.intersection(poly, shapely.box(a, -500, b, 500))
        for p in shapely.get_parts(part):
            if p.geom_type != "Polygon" or p.area < 0.01:
                continue
            v, f = _earcut(p)
            w = np.column_stack([v, road.z(v[:, 0]) + lift])
            k.mesh(w, f if up else f[:, ::-1], uv=v)


def skirt(k, poly, road, top, bottom):
    """Upright walls around a polygon that hangs on the line of the road: from `bottom` to `top` metres above the road surface."""
    for p in shapely.get_parts(poly):
        if p.geom_type != "Polygon":
            continue
        p = shapely.geometry.polygon.orient(p)
        for ring in (p.exterior, *p.interiors):
            c = pieces(np.column_stack([np.asarray(ring.coords)[:, :2], np.zeros(len(ring.coords))]), 25)[:, :2]
            z = road.z(c[:, 0])
            run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
            for i in range(len(c) - 1):
                v = [[*c[i], z[i] + bottom], [*c[i + 1], z[i + 1] + bottom], [*c[i + 1], z[i + 1] + top], [*c[i], z[i] + top]]
                k.mesh(v, [[0, 1, 2], [0, 2, 3]], uv=[[run[i], bottom], [run[i + 1], bottom], [run[i + 1], top], [run[i], top]])


def wall_to_ground(k, path, top, site, depth=1.5, thick=0.0):
    """Upright wall along a plan line [(x, y), ...] (outside on the right) from the given heights `top` down to `depth` below the terrain."""
    P = np.asarray(path, float)
    top = np.broadcast_to(np.asarray(top, float), len(P))
    gz = np.array([site.altitude() + float(site.ground(x, y)) - WATER for x, y in P]) - depth
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    for i in range(len(P) - 1):
        v = [[*P[i], min(gz[i], top[i] - 0.1)], [*P[i + 1], min(gz[i + 1], top[i + 1] - 0.1)], [*P[i + 1], top[i + 1]], [*P[i], top[i]]]
        k.mesh(v, [[0, 1, 2], [0, 2, 3]], uv=[[run[i], v[0][2]], [run[i + 1], v[1][2]], [run[i + 1], v[2][2]], [run[i], v[3][2]]])


# ---- piers ------------------------------------------------------------------------------------------------------------------------------------

def nose(half_width, y0, y1, kind="round", n=8):
    """Plan of a pier: straight sides at x = +-half_width up to |y| = y0, then a point ("ogive") or a rounded end ("round") that reaches |y| = y1."""
    t = np.linspace(0, 1, n + 1)
    if kind == "round":
        end = [(half_width * math.cos(a), y0 + (y1 - y0) * math.sin(a)) for a in np.linspace(0, math.pi, 2 * n + 1)]
    else:                                                           # two arcs that meet in the point
        end = [(half_width * (1 - q ** 1.8), y0 + (y1 - y0) * q) for q in t] + [(-half_width * (1 - q ** 1.8), y0 + (y1 - y0) * q) for q in t[::-1][1:]]
    return Polygon(end + [(-x, -y) for x, y in end])


def scaled(poly, dx, dy):
    """Plan with its half widths changed by dx and dy metres (for battered walls: the same number of corners)."""
    c = np.asarray(poly.exterior.coords)[:-1]
    m = np.abs(c).max(0)
    return np.column_stack([c[:, 0] * (m[0] + dx) / m[0], c[:, 1] * (m[1] + dy) / m[1]])


def battered(k, rings, top=True):
    """Solid through level rings [(corners [n, 2], z), ...] from bottom to top."""
    for (a, za), (b, zb) in zip(rings[:-1], rings[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = len(a)
        i = np.arange(n)
        j = (i + 1) % n
        nr = _unit(np.cross(np.column_stack([a[j] - a[i], np.zeros(n)]), np.column_stack([(b[i] + b[j] - a[i] - a[j]) / 2, np.full(n, zb - za)])))
        run = np.concatenate([[0], np.cumsum(np.hypot(*(a[j] - a[i]).T))])
        v = np.stack([np.column_stack([a[i], np.full(n, za)]), np.column_stack([a[j], np.full(n, za)]), np.column_stack([b[j], np.full(n, zb)]), np.column_stack([b[i], np.full(n, zb)])], 1).reshape(-1, 3)
        uv = np.stack([np.column_stack([run[:-1], np.full(n, za)]), np.column_stack([run[1:], np.full(n, za)]), np.column_stack([run[1:], np.full(n, zb)]), np.column_stack([run[:-1], np.full(n, zb)])], 1).reshape(-1, 2)
        # round ends are shaded smoothly, corners sharper than 35 degrees stay sharp
        prev, nxt = np.roll(nr, 1, 0), np.roll(nr, -1, 0)
        left = np.where((nr * prev).sum(1)[:, None] > 0.82, _unit(nr + prev), nr)
        right = np.where((nr * nxt).sum(1)[:, None] > 0.82, _unit(nr + nxt), nr)
        q = np.arange(n)[:, None] * 4
        k.mesh(v, np.concatenate([q + [0, 1, 2], q + [0, 2, 3]]), uv, np.stack([left, right, right, left], 1).reshape(-1, 3))
    if top:
        k.flat(Polygon(rings[-1][0]).buffer(0), rings[-1][1])


# ---- small things ------------------------------------------------------------------------------------------------------------------------------

def post(k, x, y, z, profile, n=6):
    """Turned post, plinth or lamp foot: profile [(radius, height), ...] from its foot."""
    k.lathe(profile, n, x, y, z, crease=50)


def bulbs(k, points, r, mat):
    """Small lamps as eight-sided stones (octahedra), kept at all levels because they make the picture at night."""
    p = np.asarray(points, float).reshape(-1, 3)
    o = np.array([[r, 0, 0], [0, r, 0], [-r, 0, 0], [0, -r, 0], [0, 0, r], [0, 0, -r]])
    f = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]])
    v = (p[:, None] + o[None]).reshape(-1, 3)
    n = np.tile(_unit(o), (len(p), 1))
    with k.use(mat), k.nocollide():
        k.mesh(v, (np.arange(len(p))[:, None, None] * 6 + f[None]).reshape(-1, 3), np.zeros((len(v), 2)), n)


# ---- riveted members and ornaments --------------------------------------------------------------------------------------------------------------

def sheets(k, a, b, c, d, period, mat, both=True):
    """Crossed laces on many quads at once: a, b along one edge, d, c along the other [n, 3]; period = length of one cross."""
    a, b, c, d = (np.asarray(q, float).reshape(-1, 3) for q in (a, b, c, d))
    n = len(a)
    m = np.maximum(1, np.round(np.linalg.norm((b + c - a - d) / 2, axis=1) / period))
    o = np.zeros(n)
    uv = np.stack([np.column_stack([o + 0.5, o + 0.5]), np.column_stack([m + 0.5, m + 0.5]), np.column_stack([m + 1.5, m - 0.5]), np.column_stack([o + 1.5, o - 0.5])], 1).reshape(-1, 2)
    nr = _unit(np.cross(b - a, d - a))[:, None] * 0.008
    v = np.stack([a, b, c, d], 1)
    q = np.arange(n)[:, None] * 4
    f = np.concatenate([q + [0, 1, 2], q + [0, 2, 3]])
    with k.use(mat), k.nocollide():
        k.mesh((v + nr).reshape(-1, 3), f, uv)
        if both:
            k.mesh((v - nr).reshape(-1, 3), f[:, ::-1], uv)


def laced(k, A, B, w, d, corner, period, mat, across=(0.0, 1.0, 0.0), taper=1.0):
    """Riveted box members from A to B [n, 3]: four corner angles and crossed laces between them. w = width along `across`, d = depth, taper = size at B.
    Level 1 has two plates instead of the angles, level 2 nothing (use `veil` for the whole truss)."""
    if k.lod == 2:
        return
    A, B = np.asarray(A, float).reshape(-1, 3), np.asarray(B, float).reshape(-1, 3)
    e = _unit(B - A)
    y = np.asarray(across, float)
    y = _unit(y - e * (e @ y)[:, None])
    t = np.cross(e, y)
    ends = lambda sy, st, f=1.0: (A + y * (sy * w / 2 * f) + t * (st * d / 2 * f), B + y * (sy * w / 2 * f * taper) + t * (st * d / 2 * f * taper))
    if k.lod == 0:
        for sy, st in SIDES:
            p, q = ends(sy, st)
            bars(k, p - y * (sy * corner / 2) - t * (st * corner / 2), q - y * (sy * corner / 2) - t * (st * corner / 2), corner, up=tuple(across))
    else:
        for sy in (-1, 1):
            p, q = A + y * (sy * w / 2 * 0.92), B + y * (sy * w / 2 * taper * 0.92)
            L = np.linalg.norm(q - p, axis=1)
            bars(k, p, q, 0.1, d, up=tuple(np.asarray([1.0, 0, 0.02]) if abs(across[1]) > 0.5 else [0, 1.0, 0.02]))
    for i in range(4):
        (s0, t0), (s1, t1) = SIDES[i], SIDES[(i + 1) % 4]
        if k.lod and s0 == s1:
            continue
        a, b = ends(s0, t0, 0.985)
        h, c = ends(s1, t1, 0.985)
        sheets(k, a, b, c, h, period, mat)


def rings(k, C, r0, r1, n=8, mat=None, thick=0.03):
    """Flat rings in planes along the bridge (x, z) round the centres C [m, 3], seen from both sides."""
    C = np.asarray(C, float).reshape(-1, 3)
    if not len(C) or k.small(2 * r1, 2 * r1, thick):
        return
    t = np.linspace(0, 2 * math.pi, n + 1)
    p = np.column_stack([np.cos(t), 0 * t, np.sin(t)])
    q = np.concatenate([p[:-1] * r0, p[:-1] * r1, p[1:] * r1, p[1:] * r0])                # four corners of each piece
    i = np.arange(n)
    f = np.concatenate([np.column_stack([i, i + n, i + 2 * n]), np.column_stack([i, i + 2 * n, i + 3 * n])])
    m = np.arange(len(C))[:, None, None] * 4 * n
    with k.use(mat or list(k.names)[k.mat]):
        for s in (-1, 1):
            v = (C[:, None] + q[None] + [0, s * thick / 2, 0]).reshape(-1, 3)
            k.mesh(v, (m + (f if s < 0 else f[:, ::-1])[None]).reshape(-1, 3), np.tile(q[:, [0, 2]], (len(C), 1)))


def crook(k, x, y, z, h, toward, steel, glass, foot=True):
    """Lamp of the 1890s: tapering pole with rings, a crook at the top and a hanging bell lamp. toward = (dx, dy): side to which the crook bends."""
    d = np.asarray(toward, float) / math.hypot(*toward)
    r = 0.085 * h
    lamp_at = np.array([x + d[0] * 2 * r, y + d[1] * 2 * r, z + h - r * 1.9])
    bulbs(k, [lamp_at + [0, 0, -0.5]], (0.14, 0.2, 0.32)[k.lod], glass)
    k.lamp(*(lamp_at + [0, 0, -0.8]), 7)
    if k.lod == 2:
        return
    n = 5 if k.lod == 0 else 4
    with k.use(steel):
        prof = [(0.32, 0), (0.2, 0.3), (0.2, 0.75), (0.12, 0.95), (0.1, h * 0.42), (0.17, h * 0.44), (0.08, h * 0.48), (0.055, h - r)]
        k.lathe(prof if k.lod == 0 else [(0.3, 0), (0.12, 0.9), (0.06, h - r)], n, x, y, z, crease=60)
        a = np.linspace(math.pi, -0.35, 7 if k.lod == 0 else 5)
        path = [(x + d[0] * (r + r * math.cos(t)), y + d[1] * (r + r * math.cos(t)), z + h - r + r * math.sin(t)) for t in a]
        k.tube(path, 0.045, 4)
        if k.lod == 0:
            a = np.linspace(-0.35, -4.4, 6)
            k.tube([(x + d[0] * (r + (r * (0.95 + 0.12 * (t + 0.35))) * math.cos(t)), y + d[1] * (r + (r * (0.95 + 0.12 * (t + 0.35))) * math.cos(t)), z + h - r + r * (0.95 + 0.12 * (t + 0.35)) * math.sin(t)) for t in a], 0.03, 3)
        k.lathe([(0.0, 0.0), (0.05, -0.02), (0.07, -0.25), (0.15, -0.34), (0.3, -0.46)][::-1], n, *lamp_at, crease=60)


def lantern4(k, x, y, z, s, steel, glass):
    """Four-sided street lantern that widens upwards; (x, y, z) = its foot, s = height."""
    if k.lod == 2:
        bulbs(k, [(x, y, z + s * 0.4)], s * 0.28, glass)
        return
    with k.at(x, y, z, scale=s):
        with k.use(glass):
            k.frustum([(-0.13, -0.13), (0.13, -0.13), (0.13, 0.13), (-0.13, 0.13)], 0.55, 1.65, 0.06, top=False)
        with k.use(steel):
            k.pyramid([(-0.27, -0.27), (0.27, -0.27), (0.27, 0.27), (-0.27, 0.27)], 0.28, 0.6)
            k.box(0.2, 0.2, 0.07, bottom=True); k.box(0.5, 0.5, 0.04, z=0.58, bottom=True)
            if k.lod == 0:
                k.box(0.07, 0.07, 0.14, z=0.84)


def crossbeams(k, x, z, half, w, h, mat):
    """Girders across the bridge at the stations x: z = their top (array), half = half length."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    with k.use(mat):
        bars(k, np.column_stack([x, 0 * x - half, z - h / 2]), np.column_stack([x, 0 * x + half, z - h / 2]), w, h, sides=(0, 1, 3), caps=k.lod == 0)


# ---- frames and fences -------------------------------------------------------------------------------------------------------------------------------

class Turned:
    """The site seen from a frame of its own (origin in site metres, turned by yaw degrees): for bridges whose axis is not the x axis of the site."""

    def __init__(self, site, yaw, origin):
        a = math.radians(yaw)
        self.site, self.yaw, self.o, self.u, self.v = site, yaw, np.asarray(origin, float), np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])

    def world(self, x, y):
        return self.o + self.u * x + self.v * y

    def altitude(self):
        return self.site.altitude()

    def ground(self, x, y):
        return self.site.ground(*self.world(x, y))

    def line(self, road):
        """The line of a road in the frame of the site, for export(deck=...)."""
        return [(*map(float, self.world(x, 0.0)), float(a)) for x, a in zip(road.x, road.alt)]


def slab_fence(k, P, height, step, rail, bars_mat, pitch, width=0.1):
    """Plain steel railing on the points P [n, 3]: posts every `step` metres, handrail, thin upright bars (material `bars_mat`: lattice of size (1, 1000))."""
    P = np.asarray(P, float)
    up = np.array([0, 0, 1.0])
    d = np.gradient(P, axis=0)
    o = _unit(np.cross(d, up))
    with k.use(rail):
        q = P + up * (height - 0.06)
        w = width / 2
        loft(k, np.stack([q + o * w, q + o * w + up * 0.06, q - o * w + up * 0.06, q - o * w], 1)[:, ::-1], caps=True)
        if k.lod == 0:
            L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
            m = max(1, round(L[-1] / step))
            q = np.column_stack([np.interp(np.linspace(0, L[-1], m + 1), L, P[:, i]) for i in range(3)])
            bars(k, q, q + up * (height - 0.05), 0.07)
    veil(k, P + up * 0.08, P + up * (height - 0.05), pitch, bars_mat, cross=False)
