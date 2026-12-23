"""Parts that the bridges of group 2 share: the line of the road, bodies that follow it, lattice bars, railings, piers, lanterns.

All bridges are modelled in the frame of docs/landmarks.md: x along the bridge, y across it, z = 0 at the water (WATER metres above the sea).
The ground step lays the road, the footways and the tracks on the line that `Road` describes; everything here goes beside or below it.
"""
import math
import pickle
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
import shapely.ops
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
import kit.kit as _kit  # noqa: E402
from kit.kit import _earcut  # noqa: E402

WATER = 96.5                                                       # altitude of z = 0
FOOTWAY = 0.12                                                     # footways lie this much above the line of the road (manual of the kit)
LIGHT_STEPS = 40
THIN = 0.36                                                        # bars up to this size share their corners between the faces: half the weight, and they look like rolled steel
BELOW = 0.07                                                       # the body of the deck ends this much under the line of the road


def coarse_light(shortest=8.0, always=20.0, tolerance=0.3, rounds=1):
    """Export splits every edge over 1 m where the light changes. A bridge has thousands of thin bars whose light changes all along: the Chain Bridge grew from 95 000 to
    381 000 triangles. This run splits only edges over `shortest` metres, in fewer rounds, and stores the light in LIGHT_STEPS steps: the noise of the baking is coarser than
    that, and it does not compress. (The kit has no parameter for either; report of group 2.)"""
    _kit.REFINE = [(shortest, always, tolerance, rounds), (12.0, 45.0, 0.3, 1), None]
    exact = _kit._coded
    _kit._coded = lambda light: np.round(exact(light) * LIGHT_STEPS) / LIGHT_STEPS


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
        gap, before = a - ground(x), a + s * step - ground(x - sign * step)
        if gap * before < 0:                                                             # crossed: the ramp ends where it meets the ground
            t = before / (before - gap)
            pts[-1] = (x - sign * step * (1 - t), a + s * step * (1 - t))
            return pts
        if abs(gap) < 0.12:
            return pts
    print(f"WARNING: the ramp from x = {x0:.0f} does not reach the terrain within {far} m; {a - ground(x):.1f} m are left")
    return pts


UNDER_ROAD = 2.8
PAD_SLOPE = 3.0                                                    # metres in which the ground beside a pad returns to the terrain (packlib.Terrain.SLOPE)


def fan(place, end, alt, out, slope=0.07, reach=80.0, cell=1.5, keep=None, skip=(), signs=(-1, 1), under=None, side=1.0):
    """Pads for export(pads=...) that lead the ground of the city to the end of a deck, up or down, so that streets, tracks and paths run on without a wall or a step.

    end: the edge of the deck [(x, y), (x, y)] in the frame of `place`, alt: its altitude, out: +1 or -1, the side of x on which the city lies. The ground changes only where it
    lies outside a cone of the given slope around that edge. A pad is level, but the 3 m beside it slope to the pad below: rings of 3 m, written from the widest to the
    narrowest, therefore give an even slope. The ways under the bridge (terrain_strips.pkl) keep their height, except straight behind the deck, where the abutment stands between
    them and the fan. keep: polygon to which the change is limited; skip: ids of ways that count as part of the approach;
    signs: -1 to fill up, 1 to cut down. Where the terrain reaches up into the deck, a last pad holds it down behind the edge: at the altitude `under`, else 1.2 m below the end.
    side: the slope to the left and right of the end is steeper by this factor, so that the fan does not reach the streets beside the bridge."""
    wide = lambda g, f: shapely.affinity.scale(g, 1, f, origin=(0, 0))
    seg = shapely.LineString(end)
    x0, y0, x1, y1 = seg.buffer(reach).bounds
    X, Y = np.meshgrid(np.arange(x0, x1, cell), np.arange(y0, y1, cell))
    X, Y = X.ravel(), Y.ravel()
    edge = np.interp(Y, *np.array(sorted(((y, x) for x, y in end))).T)                 # x of the edge at each y
    ys = [y for _, y in end]
    free = under_ways(place, skip).buffer(PAD_SLOPE + 0.3).difference(shapely.box(x0, min(ys), x1, max(ys)))
    use = (out * (X - edge) > 0) & ~shapely.contains_xy(free, X, Y) & (True if keep is None else shapely.contains_xy(keep, X, Y))
    X, Y = X[use], Y[use]
    seg = wide(seg, side)                                          # distances are measured in a plan stretched sideways
    d = shapely.distance(shapely.points(X, Y * side), seg)
    t = place.altitude() + _ground(place, X, Y)
    beyond = shapely.box(*((min(x for x, _ in end) - 0.6, y0, x1, y1) if out > 0 else (x0, y0, max(x for x, _ in end) + 0.6, y1)))
    pads = []
    for sign in signs:
        off = (d < reach) & (t < alt - slope * d - 0.04 if sign < 0 else t > alt + slope * d + 0.04)
        if off.sum() * cell * cell < 12:
            continue
        area = shapely.union_all(shapely.box(X[off] - cell / 2, Y[off] - cell / 2, X[off] + cell / 2, Y[off] + cell / 2)).buffer(1.2).buffer(-1.2).intersection(beyond).simplify(0.6)
        for n in range(int(np.ceil(d[off].max() / PAD_SLOPE)), -1, -1):
            ring = area.intersection(wide(seg.buffer(max(n * PAD_SLOPE, 0.8)), 1 / side)).difference(wide(seg.buffer(max((n - 1) * PAD_SLOPE - 0.4, 0.01)), 1 / side))
            for p in shapely.get_parts(ring):
                if p.geom_type == "Polygon" and p.area > 3.0:
                    pads.append((_solid(p.simplify(0.25)), n, alt + sign * slope * n * PAD_SLOPE - WATER))
    pads.sort(key=lambda q: -q[1])
    q, u = (v.ravel() for v in np.meshgrid(np.arange(0, 7.0), np.linspace(0, 1, 30)))
    near = np.add.outer(1 - u, [0, 0]) * end[0] + u[:, None] * end[1] - np.column_stack([out * q, 0 * q])                  # points of the deck up to 6 m from its end
    if place.altitude() + _ground(place, *near.T).max() > alt - 0.3:
        a, b = (np.array(p) - [out * 3.1, 0] for p in end)
        cuts = np.linspace(0, 1, 2 if under is not None else round(math.dist(a, b) / 3) + 1)[:, None]
        for p, r in zip((a + (b - a) * cuts)[:-1], (a + (b - a) * cuts)[1:]):                # slices of 3 m, for this pad must not lift what already lies lower
            low = shapely.Polygon([p, r, r - [out * 1.5, 0], p - [out * 1.5, 0]])
            floor = place.altitude() + _ground(place, *np.array(low.segmentize(0.7).exterior.coords).T).min()
            pads.append((low, -1, (min(alt - 1.2, floor) if under is None else under) - WATER))
    return [([tuple(map(float, _world(place, *c))) for c in p.exterior.coords[:-1]], float(z)) for p, _, z in pads]


def _solid(p):
    """A pad has no holes: their outlines are joined to the outer edge by a thin cut."""
    while p.interiors:
        h = shapely.Polygon(p.interiors[0])
        a, b = shapely.ops.nearest_points(p.exterior, h)
        p = max(shapely.get_parts(p.difference(shapely.LineString([a, b]).buffer(0.05))), key=lambda q: q.area)
    return p


def _world(place, x, y):
    """From the frame of `place` to the frame of the site."""
    return place.world(x, y) if isinstance(place, Turned) else (x, y)


def _ground(place, x, y):
    """Terrain at many points of the frame of `place`, against its altitude."""
    if isinstance(place, Turned):
        w = place.o + np.multiply.outer(np.asarray(x, float), place.u) + np.multiply.outer(np.asarray(y, float), place.v)
        return place.site.ground(w[..., 0], w[..., 1])
    return place.ground(x, y)


@lru_cache(maxsize=None)
def under_ways(place, skip=(), more=0.4):
    """Streets, tracks and paths that the terrain step has laid under bridges near the place, with their widths: one polygon in the frame of `place`. skip: ids to leave out.
    The strips end at the edge of the mapped deck; they are drawn 4 m longer, so that they also pass the walls beside it."""
    site = place.site if isinstance(place, Turned) else place
    out = []
    with open(common.BUILD / "terrain_strips.pkl", "rb") as f:
        for w in pickle.load(f):
            if w["what"] != "under" or w["id"] in skip or np.hypot(*(np.asarray(w["line"]) - site.o).T).min() > 480:
                continue
            p = np.column_stack(site.to_local(w["line"][:, 0], w["line"][:, 1]))
            if isinstance(place, Turned):
                p = np.column_stack([(p - place.o) @ place.u, (p - place.o) @ place.v])
            a, b = p[0] - p[1], p[-1] - p[-2]
            p = np.vstack([p[0] + 4 * a / np.hypot(*a), p, p[-1] + 4 * b / np.hypot(*b)])
            out.append(shapely.LineString(p).buffer(w["half"] + more, cap_style="flat"))
    return shapely.union_all(out)


def openings(k, body, gaps, road, place, mat, ceiling, lintel=0.9):
    """Passages through an abutment (plan `body`) for the ways under it (polygon `gaps`): ceiling and side walls. The openings in its outer walls come from wall_to_ground(gaps=...)."""
    for p in shapely.get_parts(shapely.make_valid(gaps.intersection(body))):
        if p.geom_type != "Polygon" or p.area < 2:
            continue
        p = shapely.geometry.polygon.orient(p.simplify(0.1), -1)     # clockwise: the walls look into the passage
        with k.use(ceiling):
            drape(k, p, road, FOOTWAY - lintel, up=False)
        with k.use(mat):
            for ring in (p.exterior, *p.interiors):
                c = np.asarray(ring.coords)
                for a, b in zip(c[:-1], c[1:]):
                    if body.exterior.distance(shapely.Point((a + b) / 2)) > 0.15:
                        path = [tuple(a), tuple(b)]
                        wall_to_ground(k, path, road.z(np.array([a[0], b[0]])) + FOOTWAY - lintel, place)


def halved(x):
    """Every second station and both ends: enough for level 1."""
    return np.unique(np.concatenate([x[::2], x[-1:]]))


def calm(k, step=0.25):
    """Last call of a build. Rounds the texture coordinates of materials without a pattern: they only place faint noise there, and at full precision they are a fifth of the file.
    Gives a normal to the few corners of reduced statues and birds that have none (their faces cancel each other)."""
    start = 0
    for i, (v, n, f, m) in enumerate(zip(k.v, k.n, k.f, k.m)):
        p = k.palette[m[0]]
        if p["pattern"] == _kit.PATTERNS.index("none") and _kit.KINDS[p["kind"]] != "window":
            k.uv[i] = np.round(np.asarray(k.uv[i], float) / step) * step
        for c in np.flatnonzero(np.linalg.norm(n, axis=1) < 0.5):
            fn = [np.cross(v[b] - v[a], v[d] - v[a]) for a, b, d in f[(f == c + start).any(1)] - start]
            n[c] = _unit(max(fn, key=np.linalg.norm)[None])[0]
        start += len(v)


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


def _plain(k, size):
    """Thin and without a pattern: may share its corners."""
    return size <= THIN and k.palette[k.mat]["pattern"] == _kit.PATTERNS.index("none")


def loft(k, rows, mats=None, caps=False, closed=True, across=()):
    """Body through sections: rows [n stations, m corners, 3], the corners counter-clockwise when one looks back from the last station to the first
    (for a body along x: counter-clockwise in the plane y, z). mats: material of each side or None; across: sides whose pattern runs across."""
    P = np.asarray(rows, float)
    n, m = P.shape[:2]
    if closed and mats is None and not across and _plain(k, np.linalg.norm(P[0] - P[0].mean(0), axis=1).max() * 1.4):
        mid = P.mean(1)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))])
        i, j = (q.reshape(-1) for q in np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij"))
        a, b = i * m + j, i * m + (j + 1) % m
        k.mesh(P.reshape(-1, 3), np.concatenate([np.column_stack([a, b, b + m]), np.column_stack([a, b + m, a + m])]), np.column_stack([np.repeat(run, m), np.zeros(n * m)]), _unit(P - mid[:, None]).reshape(-1, 3))
        if caps:
            k.face(P[0][::-1]); k.face(P[-1])
        return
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


def bars(k, A, B, w, h=None, up=(0, 0, 1), sides=(0, 1, 2, 3), caps=False, soft=False):
    """Many square bars at once: w across, h along `up`. sides: 0 below, 1 right, 2 top, 3 left (seen from A to B). soft: share the corners although the bar is thick."""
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
    if tuple(sides) == (0, 1, 2, 3) and _plain(k, 0 if soft else max(w, h)):
        near = np.stack(c, 1)
        nr = _unit(np.stack([s * a + t * b for a, b in SIDES], 1))
        uv = np.zeros((len(L), 8, 2))
        uv[:, 4:, 0] = L[:, None]
        q = np.arange(len(L))[:, None] * 8
        f = np.concatenate([q + tri for i in range(4) for tri in ([i, i + 4, (i + 1) % 4 + 4], [i, (i + 1) % 4 + 4, (i + 1) % 4])])
        k.mesh(np.concatenate([near, near + (d * L[:, None])[:, None]], 1).reshape(-1, 3), f, uv.reshape(-1, 2), np.concatenate([nr, nr], 1).reshape(-1, 3))
        sides = ()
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


def drape(k, poly, road, lift=0.0, up=True):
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


def wall_to_ground(k, path, top, site, depth=1.5, gaps=None, lintel=0.9, foot=1e9):
    """Upright wall along a plan line [(x, y), ...] (outside on the right) from the given heights `top` down to `depth` below the terrain, but at least UNDER_ROAD
    below the top, for the pads of fan() lower the ground behind the end of a deck, and at least to z = foot.
    gaps: polygon of the ways that pass through; only a lintel of the given height stays above them."""
    P = np.asarray(path, float)
    top = np.broadcast_to(np.asarray(top, float), len(P))
    if gaps is not None:
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        cut = shapely.LineString(P).intersection(gaps)
        at = shapely.line_locate_point(shapely.LineString(P), shapely.points(shapely.get_coordinates(cut)))
        s = np.unique(np.concatenate([run, at]))
        s = s[np.concatenate([[True], np.diff(s) > 0.02])]
        Q, h = np.column_stack([np.interp(s, run, P[:, 0]), np.interp(s, run, P[:, 1])]), np.interp(s, run, top)
        for a, b, ha, hb in zip(Q[:-1], Q[1:], h[:-1], h[1:]):
            if shapely.contains_xy(gaps, *((a + b) / 2)):
                v, u = [[*a, ha - lintel], [*b, hb - lintel], [*b, hb], [*a, ha]], math.dist(a, b)
                k.mesh(v, [[0, 1, 2], [0, 2, 3]], uv=[[0, v[0][2]], [u, v[1][2]], [u, v[2][2]], [0, v[3][2]]])
            else:
                wall_to_ground(k, [tuple(a), tuple(b)], [ha, hb], site, depth, foot=foot)
        return
    gz = np.array([site.altitude() + float(site.ground(x, y)) - WATER for x, y in P]) - depth
    gz = np.minimum(np.minimum(gz, top - UNDER_ROAD), foot)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    for i in range(len(P) - 1):
        v = [[*P[i], gz[i]], [*P[i + 1], gz[i + 1]], [*P[i + 1], top[i + 1]], [*P[i], top[i]]]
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
    Level 1 has a plain bar instead, level 2 nothing (use `veil` for the whole truss)."""
    if k.lod == 2:
        return
    A, B = np.asarray(A, float).reshape(-1, 3), np.asarray(B, float).reshape(-1, 3)
    e = _unit(B - A)
    y = np.asarray(across, float)
    y = _unit(y - e * (e @ y)[:, None])
    t = np.cross(e, y)
    ends = lambda sy, st, f=1.0: (A + y * (sy * w / 2 * f) + t * (st * d / 2 * f), B + y * (sy * w / 2 * f * taper) + t * (st * d / 2 * f * taper))
    if k.lod:
        bars(k, A, B, d, w * (1 + taper) / 2, up=tuple(across))
        return
    for sy, st in SIDES:
        p, q = ends(sy, st)
        bars(k, p - y * (sy * corner / 2) - t * (st * corner / 2), q - y * (sy * corner / 2) - t * (st * corner / 2), corner, up=tuple(across))
    for i in range(4):
        (s0, t0), (s1, t1) = SIDES[i], SIDES[(i + 1) % 4]
        a, b = ends(s0, t0, 0.985)
        h, c = ends(s1, t1, 0.985)
        sheets(k, a, b, c, h, period, mat)


def grille(k, A, B, bars_mat, pitch, height):
    """Panels of thin upright bars as sheets seen from both sides: from A to B [n, 3] along their feet; bars_mat: lattice of size (1, 1), a bar every `pitch` metres."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    m = np.linalg.norm(B - A, axis=1) / pitch
    up = np.array([0, 0, height])
    o = _unit(np.cross(B - A, up))[:, None] * 0.004
    v = np.stack([A, B, B + up, A + up], 1)
    uv = np.stack([np.column_stack([0 * m, 0 * m]), np.column_stack([m, 0 * m]), np.column_stack([m, 0 * m]), np.column_stack([0 * m, 0 * m])], 1).reshape(-1, 2)
    q = np.arange(len(A))[:, None] * 4
    f = np.concatenate([q + [0, 1, 2], q + [0, 2, 3]])
    with k.use(bars_mat), k.nocollide():
        k.mesh((v + o).reshape(-1, 3), f, uv); k.mesh((v - o).reshape(-1, 3), f[:, ::-1], uv)


def rings(k, C, r0, r1, n=8, mat=None, thick=0.03):
    """Flat rings in planes along the bridge (x, z) round the centres C [m, 3], seen from both sides."""
    C = np.asarray(C, float).reshape(-1, 3)
    if not len(C) or k.small(2 * r1, 2 * r1, thick):
        return
    t = np.linspace(0, 2 * math.pi, n + 1)
    p = np.column_stack([np.cos(t), 0 * t, np.sin(t)])
    q = np.concatenate([p[:-1] * r0, p[:-1] * r1, p[1:] * r1, p[1:] * r0])                # four corners of each piece
    i = np.arange(n)
    f = np.column_stack([i, i + n, i + 2 * n])
    if r0 > 0:
        f = np.concatenate([f, np.column_stack([i, i + 2 * n, i + 3 * n])])
    m = np.arange(len(C))[:, None, None] * 4 * n
    with k.use(mat or list(k.names)[k.mat]):
        for s in (-1, 1):
            v = (C[:, None] + q[None] + [0, s * thick / 2, 0]).reshape(-1, 3)
            k.mesh(v, (m + (f if s < 0 else f[:, ::-1])[None]).reshape(-1, 3), np.tile(q[:, [0, 2]], (len(C), 1)))


def pins(k, C, half, r=0.13, high=0.1):
    """Heads of the bolts that hold the hangers: low four-sided points on both sides of the middles C [n, 3], at the distance `half` across the bridge."""
    C = np.asarray(C, float).reshape(-1, 3)
    t = np.arange(4) * math.pi / 2
    for s in (-1, 1):
        p = np.concatenate([np.column_stack([r * np.cos(t), 0 * t + s * half, r * np.sin(t)]), [[0, s * (half + high), 0]]])
        n = _unit(np.concatenate([np.column_stack([np.cos(t), 0 * t + s, np.sin(t)]), [[0, s, 0]]]))
        f = np.array([[(i + 1) % 4, i, 4] for i in range(4)]) if s > 0 else np.array([[i, (i + 1) % 4, 4] for i in range(4)])
        k.mesh((C[:, None] + p[None]).reshape(-1, 3), (np.arange(len(C))[:, None, None] * 5 + f[None]).reshape(-1, 3), np.zeros((5 * len(C), 2)), np.tile(n, (len(C), 1)))


def eyes(k, C, a, b, half, n=6):
    """Rounded plates (n corners, half axes a along and b up) on both sides of the middles C [m, 3] with a rim between them, 2 * half thick: the eyes of the chain links."""
    C = np.asarray(C, float).reshape(-1, 3)
    if not len(C):
        return
    t = np.arange(n) * 2 * math.pi / n
    c, s = np.cos(t), np.sin(t)
    ring = lambda y: np.column_stack([a * c, 0 * t + y, b * s])
    out = _unit(np.column_stack([c / a, 0 * t, s / b]))
    i = np.arange(n)
    j = (i + 1) % n
    fan = np.column_stack([0 * i[1:-1], i[1:-1], i[1:-1] + 1])
    v = np.concatenate([ring(-half), ring(half), ring(-half), ring(half)])
    nr = np.concatenate([np.tile([0, -1.0, 0], (n, 1)), np.tile([0, 1.0, 0], (n, 1)), out, out])
    f = np.concatenate([fan, fan[:, ::-1] + n, np.column_stack([i, i + n, j + n]) + 2 * n, np.column_stack([i, j + n, j]) + 2 * n])
    m = len(v)
    k.mesh((C[:, None] + v[None]).reshape(-1, 3), (np.arange(len(C))[:, None, None] * m + f[None]).reshape(-1, 3), np.zeros((m * len(C), 2)), np.tile(nr, (len(C), 1)))


def crook(k, x, y, z, h, toward, steel, glass):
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
        prof = [(0.32, 0), (0.2, 0.3), (0.2, 0.75), (0.1, 0.95), (0.16, h * 0.44), (0.08, h * 0.48), (0.055, h - r)]
        k.lathe(prof if k.lod == 0 else [(0.3, 0), (0.12, 0.9), (0.06, h - r)], n, x, y, z, crease=100)
        a = np.linspace(math.pi, -0.35, 6 if k.lod == 0 else 4)
        path = [(x + d[0] * (r + r * math.cos(t)), y + d[1] * (r + r * math.cos(t)), z + h - r + r * math.sin(t)) for t in a]
        k.tube(path, 0.045, 4)
        if k.lod == 0:
            a = np.linspace(-0.35, -4.4, 5)
            k.tube([(x + d[0] * (r + (r * (0.95 + 0.12 * (t + 0.35))) * math.cos(t)), y + d[1] * (r + (r * (0.95 + 0.12 * (t + 0.35))) * math.cos(t)), z + h - r + r * (0.95 + 0.12 * (t + 0.35)) * math.sin(t)) for t in a], 0.03, 3)
        k.lathe([(0.0, 0.0), (0.05, -0.02), (0.07, -0.25), (0.15, -0.34), (0.3, -0.46)][::-1], n, *lamp_at, crease=100)


def lantern4(k, x, y, z, s, steel, glass):
    """Four-sided street lantern that widens upwards; (x, y, z) = its foot, s = height."""
    if k.lod:
        bulbs(k, [(x, y, z + s * 0.4)], s * 0.28, glass)
        return
    with k.at(x, y, z, scale=s):
        with k.use(glass):
            foot = [(-0.13, -0.13), (0.13, -0.13), (0.13, 0.13), (-0.13, 0.13)]
            k.frustum(foot, 0.55, 1.65, 0.06, top=False); k.face([(a, b, 0.06) for a, b in foot[::-1]])
        with k.use(steel):
            roof = [(-0.27, -0.27), (0.27, -0.27), (0.27, 0.27), (-0.27, 0.27)]
            k.pyramid(roof, 0.28, 0.58); k.face([(a, b, 0.58) for a, b in roof[::-1]])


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
