"""Step 11 of the building model: the surfaces of the roofs.  python buildings_roofs.py   (after buildings.py)

Writes BUILD/roofs.pkl for the buildings of the core: id -> {"v": float32 [k, 3], "f": uint16 [m, 3], "kind": uint8 [m]}, v = (e, n, metres above
the ground of the building), corners counter-clockwise when seen from outside.
  kind 0 slope, 1 gable wall or fire wall above the eave, 2 flat roof, 3 parapet, and the underside of things that hover (looks down)

How a pitched roof is made
  Every side of the outline either lets the roof slope down to it (street and courtyard sides) or stays upright (party walls, gable ends).
  A point of the roof is as high as its distance to the nearest sloping side says. "Nearest" is taken among the sides whose slope reaches
  the point: straight in front of the side, and beyond its end up to the line on which an inner corner moves when the outline shrinks (its
  track, which ends at a wall or at the track of another corner). For a plain polygon this is the straight skeleton (Cheng and Vigneron 2007).
  Small steps of the outline are ignored for the slopes. Where two faces, or a face and the top of the wall, have different heights, an
  upright face closes the gap. So every roof is closed, whatever the outline.
"""
import collections
import hashlib
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mapbox_earcut
import numpy as np
import shapely
from shapely.geometry.polygon import orient

import buildings_shape
import buildings_walls
import common

OUT, KEYS = common.BUILD / "roofs.pkl", common.BUILD / "buildings_cache" / "roof_keys.pkl"
CODE = hashlib.blake2b(Path(__file__).read_bytes(), digest_size=16).digest()
SLOPE, GABLE, FLAT, PARAPET = range(4)
WORKERS, CHUNK = 2, 1000
STEPS = ((40.0, 0.12), (150.0, 0.35), (np.inf, 0.6))       # outlines up to this area: steps of the outline smaller than this many metres do not change the slopes
SAME = 0.004             # m, points closer than this are one point
GAP = 0.03               # m, smaller differences in height are not closed by an upright face
MIN_FACE = 0.02          # m2, smaller faces are dropped
BEHIND = 1.5             # m, a slope also covers small steps of the outline up to this far behind its side
PARTY_SHARE, PARTY_HEIGHT = 0.5, 0.62       # a side is a party wall if this share of it touches houses that reach at least this share of its height
GABLE_MAX, GABLE_TURN = 19.0, 0.35          # m, longest gable end; cosine of the corners beside it (0 is a right angle)
HALF_HIP = 0.55          # height at which the slope of a half-hipped gable starts / height of the roof
KNEE, KNEE_SLOPE, KNEE_SHARE = 2.7, 2.6, 0.72       # m, height of the steep part of a mansard roof, its slope, its largest share of the height
VAULT = (0.0, 0.10, 0.25, 0.45, 0.70, 1.0)          # places on the half width of a round roof where its facets meet
DEEPEST = 1.15           # slopes end at this multiple of the largest inscribed radius; a flat part follows
SAW_WIDTH = 7.0          # m, one tooth of a saw-tooth roof
RINGS = 6                # of a dome
ONION = ((1.0, 0.0), (0.98, 0.12), (0.90, 0.27), (0.70, 0.42), (0.42, 0.55), (0.20, 0.68), (0.08, 0.82), (0.0, 1.0))      # radius, height
PARAPETS = {"modern30": 0.5, "slab60": 0.35, "panel": 0.45, "new_res": 0.6, "new_office": 0.8, "box": 0.6, "socreal": 0.5, "eclectic": 0.5, "secession": 0.5, "palace": 0.7}
PARAPET_AREA, PARAPET_WIDTH, PARAPET_CORNERS = 130.0, 0.28, 80
UNDERSIDE = 1.9          # m, pieces that hover higher than this get a lower side


# ------------------------------------------------------------------------------------------------ small geometry

def clip(ring, a, b, c):
    """Part of a convex ring (list of points) with a x + b y <= c."""
    out = []
    d = [a * x + b * y - c for x, y in ring]
    for k in range(len(ring)):
        p, dp, q, dq = ring[k - 1], d[k - 1], ring[k], d[k]
        if (dp <= 0) != (dq <= 0):
            t = dp / (dp - dq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        if dq <= 0:
            out.append(q)
    return out


def polygons(rings):
    """Shapely polygons of rings (lists of points), None for those with less than three points."""
    out = np.full(len(rings), None, dtype=object)
    k = [i for i, r in enumerate(rings) if len(r) > 2]
    if k:
        xy = np.concatenate([np.asarray(rings[i] + rings[i][:1]) for i in k])
        out[k] = shapely.polygons(shapely.linearrings(xy, indices=np.repeat(np.arange(len(k)), [len(rings[i]) + 1 for i in k])))
    return out


def overlay(operation, a, b):
    """Intersection or difference without the lines and points that overlays leave behind."""
    out = np.atleast_1d(np.asarray(operation(a, b), dtype=object))
    kind = shapely.get_type_id(out)
    for k in np.flatnonzero((kind != -1) & (kind != 3) & (kind != 6)):
        out[k] = shapely.MultiPolygon([p for p in shapely.get_parts(out[k]) if p.geom_type == "Polygon"])
    return out


def pieces_of(g):
    """Polygons of a result of an overlay that are worth drawing, each as a list of rings with the inside on the left (overlays turn them round)."""
    if g is None or g.is_empty:
        return []
    return [[np.asarray(r.coords)[:-1] for r in (p.exterior, *p.interiors)] for p in map(orient, shapely.get_parts(g)) if p.area > MIN_FACE]


def plan(rings):
    return shapely.Polygon(rings[0], rings[1:])


class Side:
    """One side of the simplified outline: from p to q, inside on the left. start, end: Track of the corners, None where no slope goes beyond the end."""
    __slots__ = ("p", "q", "u", "n", "length", "before", "after", "sloping", "offset", "start", "end")

    def __init__(self, p, q):
        self.p, self.q = p, q
        self.length = float(np.hypot(q[0] - p[0], q[1] - p[1]))
        self.u = ((q[0] - p[0]) / self.length, (q[1] - p[1]) / self.length)
        self.n = (-self.u[1], self.u[0])
        self.sloping, self.offset, self.start, self.end = True, 0.0, None, None

    def distance(self, x, y):
        return (x - self.p[0]) * self.n[0] + (y - self.p[1]) * self.n[1] + self.offset


def sides_of(poly):
    out = []
    for ring in (poly.exterior, *poly.interiors):
        xy = [tuple(c) for c in ring.coords]
        s = [Side(p, q) for p, q in zip(xy[:-1], xy[1:]) if np.hypot(q[0] - p[0], q[1] - p[1]) > 1e-6]
        for k, x in enumerate(s):
            x.before, x.after = s[k - 1], s[(k + 1) % len(s)]
        out += s
    return out


def turn(a, b):
    """Sine and cosine of the turn from side a to side b; a positive sine is an outer corner."""
    return a.u[0] * b.u[1] - a.u[1] * b.u[0], a.u[0] * b.u[0] + a.u[1] * b.u[1]


# ------------------------------------------------------------------------------------------------ which sides slope

def mark_party_walls(sides, touching):
    """touching: stretches (p, q) of the outline that neighbours of at least PARTY_HEIGHT cover."""
    for s in sides:
        covered = 0.0
        for p, q in touching:
            a, b = [(x - s.p[0]) * s.u[0] + (y - s.p[1]) * s.u[1] for x, y in (p, q)]
            off = max(abs((x - s.p[0]) * s.n[0] + (y - s.p[1]) * s.n[1]) for x, y in (p, q))
            if off < 0.8:
                covered += max(min(b, s.length) - max(a, 0), 0)
        s.sloping = covered < PARTY_SHARE * s.length
    if not any(s.sloping for s in sides):
        for s in sides:
            s.sloping = True


def mark_gables(sides):
    """The narrow ends of wings: both corners are square and the sides beside them run back to back."""
    ends = []
    for s in sides:
        if not s.sloping or s.length > GABLE_MAX or not (s.before.sloping and s.after.sloping):
            continue
        (s1, c1), (s2, c2) = turn(s.before, s), turn(s, s.after)
        if s1 > 0 and s2 > 0 and abs(c1) < GABLE_TURN and abs(c2) < GABLE_TURN and s.length <= max(s.before.length, s.after.length) * 1.001:
            ends.append(s)
    chosen = []
    for s in sorted(ends, key=lambda s: s.length):
        if s.before not in chosen and s.after not in chosen:
            chosen.append(s)
    return chosen


# ------------------------------------------------------------------------------------------------ how far the slopes reach

class Track:
    """The way of an inner corner while the outline shrinks: from the point o with the velocity v (per metre of shrinking) for the time end."""

    def __init__(self, o, v, end):
        self.o, self.v, self.end = o, v, end


def set_tracks(sides):
    inner = []
    for s in sides:                                                  # the corner between s.before and s
        a, b = s.before, s
        if not (a.sloping or b.sloping):
            continue
        sine, _ = turn(a, b)
        det = a.n[0] * b.n[1] - a.n[1] * b.n[0]
        if abs(det) < 0.03 or sine > 0 and a.sloping and b.sloping:
            continue
        wa, wb = float(a.sloping), float(b.sloping)
        v = ((wa * b.n[1] - wb * a.n[1]) / det, (a.n[0] * wb - b.n[0] * wa) / det)
        if sine > 0:                                                 # along an upright side to its end
            t = Track(s.p, v, (b if a.sloping else a).length / max(np.hypot(*v), 1e-9))
        else:
            t = Track(s.p, v, np.inf)
            for w in sides:                                          # to the first wall
                if w is a or w is b:
                    continue
                d = v[0] * w.n[0] + v[1] * w.n[1]
                if abs(d) < 1e-9:
                    continue
                time = ((w.p[0] - s.p[0]) * w.n[0] + (w.p[1] - s.p[1]) * w.n[1]) / d
                along = (s.p[0] + time * v[0] - w.p[0]) * w.u[0] + (s.p[1] + time * v[1] - w.p[1]) * w.u[1]
                if 1e-6 < time < t.end and -1e-6 <= along <= w.length + 1e-6:
                    t.end = time
            inner.append(t)
        a.end = b.start = t
    events = []
    for k, a in enumerate(inner):
        for b in inner[:k]:
            det = a.v[0] * b.v[1] - a.v[1] * b.v[0]
            if abs(det) < 1e-9:
                continue
            dx, dy = b.o[0] - a.o[0], b.o[1] - a.o[1]
            ta, tb = (dx * b.v[1] - dy * b.v[0]) / det, (dx * a.v[1] - dy * a.v[0]) / det
            if ta > 1e-6 and tb > 1e-6:
                events.append((max(ta, tb), ta, tb, a, b))
    for _, ta, tb, a, b in sorted(events, key=lambda e: e[0]):
        if ta <= a.end + 1e-6 and tb <= b.end + 1e-6:
            same = abs(ta - tb) < 0.02 * max(ta, tb)
            if ta > tb or same:
                a.end = min(a.end, ta)
            if tb > ta or same:
                b.end = min(b.end, tb)


def reach(s, far, more=0.0):
    """Convex ring of the ground that the slope of a side can cover."""
    at = lambda along, deep: (s.p[0] + along * s.u[0] + deep * s.n[0], s.p[1] + along * s.u[1] + deep * s.n[1])
    lo, hi, ring = -more, s.length + more, []
    if s.end:
        x = min(s.end.end, far)
        out = s.length + x * (s.end.v[0] * s.u[0] + s.end.v[1] * s.u[1])
        if out > hi:
            ring.append(at(out, x))
            hi = out
    if s.start:
        x = min(s.start.end, far)
        out = x * (s.start.v[0] * s.u[0] + s.start.v[1] * s.u[1])
        first = [at(out, x)] if out < lo else []
        lo = min(lo, out)
    else:
        first = []
    base = [at(-more, -more), at(s.length + more, -more)] if more else [at(0, 0), at(s.length, 0)]
    return base + ring + [at(hi, far), at(lo, far)] + first


def nearer(o, s):
    """(a, b, c): side o is nearer than side s where a x + b y < c."""
    cs, co = (x.offset - x.p[0] * x.n[0] - x.p[1] * x.n[1] for x in (s, o))
    return o.n[0] - s.n[0], o.n[1] - s.n[1], cs - co


def covers(domain, ring):
    """Does a convex domain contain all points of a ring?"""
    for k in range(len(domain)):
        (x0, y0), (x1, y1) = domain[k - 1], domain[k]
        dx, dy = x1 - x0, y1 - y0
        if min(dx * (y - y0) - dy * (x - x0) for x, y in ring) < -1e-6 * (abs(dx) + abs(dy)):
            return False
    return True


def common_part(ring, domain):
    """Intersection of two convex rings."""
    for k in range(len(domain)):
        (x0, y0), (x1, y1) = domain[k - 1], domain[k]
        if len(ring) < 3:
            return []
        ring = clip(ring, y1 - y0, x0 - x1, (y1 - y0) * x0 - (x1 - x0) * y0)
    return ring


def lowest(sides, domains, where):
    """Split the polygon `where` into the parts in which each side is the nearest one of those whose domain covers the place -> [(rings, side)]"""
    x0, y0, x1, y1 = where.bounds
    box = [(x0 - 1, y0 - 1), (x1 + 1, y0 - 1), (x1 + 1, y1 + 1), (x0 - 1, y1 + 1)]
    domains = [common_part(d, box) for d in domains]
    shapes, cuts = [], []
    for i, s in enumerate(sides):
        ring, partly = domains[i], []
        for j, o in enumerate(sides):
            if i == j or len(ring) < 3 or len(domains[j]) < 3:
                continue
            a, b, c = nearer(o, s)
            if abs(a) + abs(b) < 1e-9:
                lost = ring if c > 1e-9 or abs(c) <= 1e-9 and j < i else []
            else:
                lost = clip(ring, a, b, c)
            if len(lost) < 3 or ring_area(lost) < 1e-4:
                continue
            if not covers(domains[j], lost):
                partly.append((j, a, b, c))                          # the slope of o reaches only a part of it
            else:
                ring = clip(ring, -a, -b, -c) if lost is not ring else []
        cut = []
        for j, a, b, c in partly if len(ring) > 2 else []:
            lost = common_part(ring if abs(a) + abs(b) < 1e-9 else clip(ring, a, b, c), domains[j])
            if len(lost) > 2 and ring_area(lost) > 1e-3:
                cut.append(lost)
        shapes.append(ring)
        cuts.append(cut)
    left = overlay(shapely.intersection, polygons(shapes), where)
    for k in range(max(len(c) for c in cuts)):
        i = [i for i, c in enumerate(cuts) if len(c) > k]
        left[i] = overlay(shapely.difference, left[i], polygons([cuts[x][k] for x in i]))
    return [(p, s) for g, s in zip(left, sides) for p in pieces_of(g)]


def cells(sides, ring):
    """The same for slopes that reach everywhere: the convex ring is cut by the lines on which two sides are equally near."""
    out = []
    for i, s in enumerate(sides):
        r = ring
        for j, o in enumerate(sides):
            a, b, c = nearer(o, s)
            if i == j or not r:
                continue
            if abs(a) + abs(b) < 1e-9:
                r = [] if c > 1e-9 or abs(c) <= 1e-9 and j < i else r
            else:
                r = clip(r, -a, -b, -c)
        if len(r) > 2:
            out.append((r, s))
    return out


def is_convex(poly):
    if poly.interiors:
        return False
    p = np.asarray(poly.exterior.coords)
    d = p[1:] - p[:-1]
    e = np.roll(d, -1, 0)
    return bool((d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]).min() >= 0)


def spread(poly, sides, far):
    """Faces of the roof in plan: [(rings, side that it slopes to)]"""
    active = [s for s in sides if s.sloping]
    x0, y0, x1, y1 = poly.bounds
    box = [(x0 - 9, y0 - 9), (x1 + 9, y0 - 9), (x1 + 9, y1 + 9), (x0 - 9, y1 + 9)]
    if all(turn(s.before, s)[0] > 0 for s in sides):                 # convex: every slope reaches everywhere
        if is_convex(poly):
            return [([np.array(r)], s) for r, s in cells(active, list(poly.exterior.coords)[:-1]) if ring_area(r) > MIN_FACE]
        parts = cells(active, box)
        cut = overlay(shapely.intersection, polygons([r for r, _ in parts]), poly)
        return [(p, s) for g, (_, s) in zip(cut, parts) for p in pieces_of(g)]
    set_tracks(sides)
    faces = lowest(active, [reach(s, far) for s in active], poly)
    behind = [clip(box, *(-s.n[0], -s.n[1]), BEHIND - s.p[0] * s.n[0] - s.p[1] * s.n[1]) for s in active]
    for more in (BEHIND, None):                                      # what no slope reached, mostly small steps of the outline
        if poly.area - sum(ring_area(f[0]) - sum(ring_area(r) for r in f[1:]) for f, _ in faces) < MIN_FACE:
            break
        rest = poly
        for f, _ in faces:
            rest = overlay(shapely.difference, rest, plan(f))[0]
        todo = pieces_of(rest)
        if not todo:
            break
        for r in todo:
            faces += lowest(active, behind if more is None else [reach(s, far, more) for s in active], plan(r))
    return faces


def ring_area(r):
    return abs(sum((p[0] - r[0][0]) * (q[1] - r[0][1]) - (p[1] - r[0][1]) * (q[0] - r[0][0]) for p, q in zip(r, r[1:]))) / 2


# ------------------------------------------------------------------------------------------------ mesh

class Mesh:
    """Collects faces. Heights are above the eave."""

    def __init__(self, poly):
        self.v, self.f, self.kind, self.up, self.count = [], [], [], [], 0
        self.poly = poly

    def flat(self, poly, z, kind, down=False):
        """A polygon of the plan at the height z."""
        self.face([np.asarray(r.coords)[:-1] for r in (poly.exterior, *poly.interiors)], (0.0, 0.0, z), kind, down)

    def face(self, rings, plane, kind, down=False):
        """A face with the height plane[0] x + plane[1] y + plane[2]."""
        xy = np.concatenate(rings) if len(rings) > 1 else rings[0]
        t = mapbox_earcut.triangulate_float64(xy, np.cumsum([len(r) for r in rings], dtype=np.uint32)).reshape(-1, 3)
        v = np.empty((len(xy), 3))
        v[:, :2], v[:, 2] = xy, xy[:, 0] * plane[0] + xy[:, 1] * plane[1] + plane[2]
        self.add(v, t, kind, -1 if down else 1)

    def add(self, v, f, kind, up=0):
        """up: 1 for faces that look up, -1 for those that look down, 0 if the order of the corners is right already."""
        self.up.append(np.full(len(f), up))
        self.f.append(np.asarray(f) + self.count)
        self.count += len(v)
        self.v.append(v)
        self.kind.append(np.full(len(f), kind))

    def upright(self, p, q, low, high, kind):
        """Upright face over p -> q that looks to the right. low and high: heights at p and at q."""
        v = np.array([(*p, low[0]), (*q, low[1]), (*q, high[1]), (*p, high[0])])
        f = [t for t, h in (((0, 1, 2), high[1] - low[1]), ((0, 2, 3), high[0] - low[0])) if h > 1e-3]
        if f:
            self.add(v, f, kind)

    def result(self, eave):
        v, f, kind, up = (np.concatenate(x) for x in (self.v, self.f, self.kind, self.up))
        a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        f = np.where((area * up < 0)[:, None], f[:, ::-1], f)
        order = np.lexsort((v[:, 2], v[:, 1], v[:, 0]))              # corners at the same place and nearly the same height become one
        w = v[order]
        new = np.r_[True, (np.abs(w[1:, :2] - w[:-1, :2]).max(1) > 1e-6) | (w[1:, 2] - w[:-1, 2] > GAP)]
        number = np.empty(len(v), int)
        number[order] = np.cumsum(new) - 1
        u, f = w[new] + (0, 0, eave), number[f]
        good = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]) & ((up == 0) | (np.abs(area) > 1e-6))
        if len(u) > 65535:
            raise ValueError("a roof with more than 65535 corners")
        return {"v": u.astype(np.float32), "f": f[good].astype(np.uint16), "kind": kind[good].astype(np.uint8)}


def joined(poly, faces):
    """Rings of all faces with the same points where they meet: corners of the outline first, then one point for all within SAME,
    and the corners of one face that lie on the edge of another one inserted there."""
    corners = shapely.get_coordinates(poly)
    size = [len(r) for face in faces for r in face]
    every = np.concatenate([corners] + [r for face in faces for r in face])
    first = (np.abs(every[:, None] - every[None]).max(2) < SAME).argmax(1)                   # the first point near each point
    every = every[first[first]]
    points, p = np.unique(every, axis=0), every[len(corners):]
    end = np.cumsum(size)
    after = np.arange(1, len(p) + 1)
    after[end - 1] = end - size
    w = p[after] - p
    length = np.maximum(np.hypot(w[:, 0], w[:, 1]), 1e-9)[:, None]
    rel = points[None] - p[:, None]
    along = (rel[:, :, 0] * w[:, None, 0] + rel[:, :, 1] * w[:, None, 1]) / length
    off = np.abs(rel[:, :, 0] * w[:, None, 1] - rel[:, :, 1] * w[:, None, 0]) / length
    on = (off < SAME) & (along > SAME) & (along < length - SAME)
    some, p, points = on.any(1).tolist(), list(map(tuple, p.tolist())), list(map(tuple, points.tolist()))
    out, k = [], 0
    for face in faces:
        new = []
        for r in face:
            ring = []
            for i in range(k, k + len(r)):
                ring.append(p[i])
                if some[i]:
                    j = np.flatnonzero(on[i])
                    ring += [points[x] for x in j[np.argsort(along[i, j])]]
            k += len(r)
            ring = without_spikes(ring)
            if len(ring) > 2:
                new.append(np.array(ring))
            elif not new:                                            # the outer ring is only a line, so there is no face
                k += sum(len(x) for x in face[1:])
                break
        out.append(new)
    return out


def without_spikes(ring):
    """Drops repeated points and the places where a ring goes to a point and straight back."""
    out = []
    for x in ring:
        if out and out[-1] == x:
            continue
        if len(out) > 1 and out[-2] == x:
            out.pop()
            continue
        out.append(x)
    while len(out) > 2 and (out[0] == out[-1] or out[-2] == out[0] or out[-1] == out[1]):
        if out[0] == out[-1] or out[-2] == out[0]:
            out.pop()
        else:
            out = out[1:]
    return out


def close(mesh, rings, planes, hidden):
    """Upright faces where neighbouring faces, or a face and the top of the wall, are not equally high.
    planes: height a x + b y + c of every face. hidden: stretches (p, q, height above the eave) of the outline behind a higher neighbour."""
    p = np.concatenate([r for face in rings for r in face])
    q = np.concatenate([np.roll(r, -1, 0) for face in rings for r in face])
    face = np.repeat(np.arange(len(rings)), [sum(len(r) for r in f) for f in rings])
    way = {(*a, *b): f for a, b, f in zip(p.tolist(), q.tolist(), face)}
    other = np.array([way.get((*b, *a), -1) for a, b in zip(p.tolist(), q.tolist())])
    planes = np.vstack([np.asarray(planes, float), np.zeros(3)])                     # the last one is the top of the wall
    height = lambda k, x: (planes[k, :2] * x).sum(1) + planes[k, 2]
    here, there = np.column_stack([height(face, p), height(face, q)]), np.column_stack([height(other, p), height(other, q)])
    for i in np.flatnonzero((here - there).max(1) > GAP):
        if other[i] >= 0 or not any(top >= here[i].max() - 0.05 and on_line(p[i], q[i], a, b) for a, b, top in hidden):
            mesh.upright(p[i], q[i], np.minimum(here[i], there[i]), here[i], GABLE)
    for i in np.flatnonzero((other < 0) & (here.min(1) < -GAP)):                      # the wall stands above the roof
        mesh.upright(q[i], p[i], np.minimum(here[i], 0)[::-1], np.zeros(2), PARAPET)


def on_line(p, q, a, b):
    """Does the stretch p-q lie on the stretch a-b?"""
    w = np.subtract(b, a)
    length = np.hypot(*w)
    for x in (p, q):
        r = np.subtract(x, a)
        if abs(r[0] * w[1] - r[1] * w[0]) / length > 0.25 or not -0.2 < (r @ w) / length < length + 0.2:
            return False
    return True


# ------------------------------------------------------------------------------------------------ the shapes

def profile(shape, roof_h, deep):
    """Corners (distance from the wall, height) of the section of a roof that rises over the distance deep."""
    if shape == "mansard":
        knee = min(KNEE, KNEE_SHARE * roof_h)
        x = knee / KNEE_SLOPE
        if x < 0.8 * deep:
            return [(0.0, 0.0), (x, knee), (deep, roof_h)]
    if shape == "round":
        return [(x * deep, roof_h * np.sqrt(1 - (1 - x) ** 2)) for x in VAULT]
    return [(0.0, 0.0), (deep, roof_h)]


def pitched(mesh, poly, b, radius, touching, hidden):
    step = next(t for area, t in STEPS if poly.area <= area)
    plain = poly.simplify(step)
    plain = orient(plain) if plain.geom_type == "Polygon" and plain.is_valid and plain.area > 0.8 * poly.area else poly
    sides = sides_of(plain)
    mark_party_walls(sides, touching)
    shape, roof_h = b["roof"], b["roof_h"]
    if shape in ("gabled", "half-hipped", "round"):
        for s in mark_gables(sides):
            if shape == "half-hipped":
                s.offset = HALF_HIP * min(radius, s.length / 2)
            else:
                s.sloping = False
    x0, y0, x1, y1 = poly.bounds
    faces = spread(poly, sides, far=3 * max(x1 - x0, y1 - y0) + 10)
    deepest = max(s.distance(f[0][:, 0], f[0][:, 1]).max() for f, s in faces)
    deep = max(min(deepest, DEEPEST * radius), 0.3)
    section = profile(shape, roof_h, deep)
    if deepest > deep + 0.02:
        section.append((deepest + 1, roof_h))
    plans, planes, kinds = [], [], []
    for f, s in faces:
        todo = [f]
        at_wall = s.offset - s.p[0] * s.n[0] - s.p[1] * s.n[1]
        for (d0, z0), (d1, z1) in zip(section, section[1:]):
            near, beyond = halves(todo, s, d1) if (d1, z1) != section[-1] else (todo, [])
            rise = (z1 - z0) / (d1 - d0)
            plans += near
            planes += [(rise * s.n[0], rise * s.n[1], z0 + rise * (at_wall - d0))] * len(near)
            kinds += [FLAT if rise == 0 else SLOPE] * len(near)
            todo = beyond
    finish(mesh, poly, plans, planes, kinds, hidden)


def halves(faces, s, deep):
    """The parts of faces that are nearer to and further from their side than deep."""
    near, beyond = [], []
    for f in faces:
        d = s.distance(f[0][:, 0], f[0][:, 1])
        if d.max() < deep + 0.005:
            near.append(f)
        elif d.min() > deep - 0.005:
            beyond.append(f)
        else:
            c = deep - s.offset + s.p[0] * s.n[0] + s.p[1] * s.n[1]
            x0, y0, x1, y1 = f[0][:, 0].min() - 1, f[0][:, 1].min() - 1, f[0][:, 0].max() + 1, f[0][:, 1].max() + 1
            low = polygons([clip([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], *s.n, c)])[0]
            near += pieces_of(overlay(shapely.intersection, plan(f), low)[0])
            beyond += pieces_of(overlay(shapely.difference, plan(f), low)[0])
    return near, beyond


def finish(mesh, poly, plans, planes, kinds, hidden):
    rings = [[np.round(r[0], 4)] for r in plans] if is_convex(poly) else joined(poly, plans)       # faces of a convex outline meet corner to corner
    keep = [k for k, r in enumerate(rings) if r]
    rings, planes = [rings[k] for k in keep], [planes[k] for k in keep]
    for k, r, plane in zip(keep, rings, planes):
        mesh.face(r, plane, kinds[k])
    close(mesh, rings, planes, hidden)


def skillion(mesh, poly, b, touching, hidden):
    """One slope. It rises to the party wall if there is one, else at a right angle to the longest side."""
    sides = sides_of(poly)
    mark_party_walls(sides, touching)
    upright = [s for s in sides if not s.sloping]
    s = max(upright or sides, key=lambda s: s.length)
    n = (-s.n[0], -s.n[1]) if upright else s.n
    xy = shapely.get_coordinates(poly)
    d = xy @ np.array(n)
    lo, rise = d.min(), b["roof_h"] / max(d.max() - d.min(), 0.5)
    finish(mesh, poly, pieces_of(poly), [(rise * n[0], rise * n[1], -rise * lo)], [SLOPE], hidden)


def saw(mesh, poly, b, touching, hidden):
    """Teeth across the long side, with the upright glass to the north."""
    box = np.asarray(shapely.oriented_envelope(poly).exterior.coords)
    a, c = box[1] - box[0], box[2] - box[1]
    u = (a if np.hypot(*a) > np.hypot(*c) else c)
    length = np.hypot(*u)
    u = u / length
    if u[1] < 0:
        u = -u
    w = np.array([-u[1], u[0]])
    xy = shapely.get_coordinates(poly)
    lo, hi, side = (xy @ u).min(), (xy @ u).max(), xy @ w
    n = max(round((hi - lo) / SAW_WIDTH), 1)
    plans, planes = [], []
    rise = b["roof_h"] * n / (hi - lo)
    for k in range(n):
        x0, x1 = lo + (hi - lo) * k / n, lo + (hi - lo) * (k + 1) / n
        strip = shapely.Polygon([x0 * u + (side.min() - 1) * w, x1 * u + (side.min() - 1) * w, x1 * u + (side.max() + 1) * w, x0 * u + (side.max() + 1) * w])
        for g in pieces_of(overlay(shapely.intersection, poly, strip)[0]):
            plans.append(g)
            planes.append((rise * u[0], rise * u[1], -rise * x0))
    finish(mesh, poly, plans, planes, [SLOPE] * len(plans), hidden)


def rings_up(mesh, poly, section):
    """Dome, onion or pyramid: the outline shrinks to its centre. section: (share of the radius, height)"""
    c = np.array(poly.representative_point().coords[0]) if not poly.contains(poly.centroid) else np.array(poly.centroid.coords[0])
    r = np.asarray(poly.exterior.coords)[:-1]
    n = len(r)
    v = [np.column_stack([c + (r - c) * s, np.full(n, z)]) for s, z in section if s > 0]
    f = []
    for k in range(len(v) - 1):
        for i in range(n):
            j = (i + 1) % n
            f += [(k * n + i, k * n + j, (k + 1) * n + j), (k * n + i, (k + 1) * n + j, (k + 1) * n + i)]
    top = (len(v) - 1) * n
    f += [(top + i, top + (i + 1) % n, len(v) * n) for i in range(n)]
    mesh.add(np.vstack(v + [np.array([[*c, section[-1][1]]])]), f, SLOPE)


def starlike(poly):
    """Can every corner be seen from the centre?"""
    if poly.interiors:
        return False
    c = np.array(poly.centroid.coords[0])
    r = np.asarray(poly.exterior.coords) - c
    return bool((r[:-1, 0] * r[1:, 1] - r[:-1, 1] * r[1:, 0]).min() > 0)


def flat(mesh, poly, b):
    """Flat roof, with a parapet on larger buildings. The roof then lies below the top of the wall."""
    high = PARAPETS.get(b["style"], 0)
    inner = None
    if high and poly.area > PARAPET_AREA and not b["min_h"] and len(shapely.get_coordinates(poly)) < PARAPET_CORNERS and b["eave"] > 3.5 * high:
        inner = poly.buffer(-PARAPET_WIDTH, join_style="mitre", mitre_limit=3)
        inner = orient(inner.simplify(0.02)) if inner.geom_type == "Polygon" and not inner.is_empty and len(inner.interiors) == len(poly.interiors) else None
    if inner is None:
        return mesh.flat(poly, 0.0, FLAT)
    mesh.flat(poly, -high, FLAT)
    for p in pieces_of(shapely.difference(poly, inner)):
        mesh.face(p, (0.0, 0.0, 0.0), PARAPET)
    for ring in (inner.exterior, *inner.interiors):
        xy = np.asarray(ring.coords)
        for p, q in zip(xy[:-1], xy[1:]):
            mesh.upright(q, p, (-high, -high), (0.0, 0.0), PARAPET)


def roof(b, radius, touching, hidden):
    """Mesh of one roof. radius: of the largest circle in the outline. touching, hidden: see mark_party_walls and close."""
    poly, shape = b["poly"], b["roof"]
    mesh = Mesh(poly)
    if shape in ("dome", "onion", "pyramidal") and starlike(poly):
        if shape == "dome":
            section = [(np.cos(a), b["roof_h"] * np.sin(a)) for a in np.linspace(0, np.pi / 2, RINGS + 1)[:-1]] + [(0.0, b["roof_h"])]
        else:
            section = [(s, z * b["roof_h"]) for s, z in ONION] if shape == "onion" else [(1.0, 0.0), (0.0, b["roof_h"])]
        rings_up(mesh, poly, section)
    elif shape == "flat" or b["roof_h"] <= 0:
        flat(mesh, poly, b)
    elif shape == "skillion":
        skillion(mesh, poly, b, touching, hidden)
    elif shape == "saw":
        saw(mesh, poly, b, touching, hidden)
    else:
        pitched(mesh, poly, b, radius, touching, hidden)
    if b["min_h"] > UNDERSIDE:
        mesh.flat(poly, b["min_h"] - b["eave"], PARAPET, down=True)
    return mesh.result(b["eave"])


# ------------------------------------------------------------------------------------------------ all of them

def neighbours(buildings):
    """For every building the stretches of its outline that other ones cover -> {index: [(p, q, height of the other above the own eave)]}"""
    polys = np.array([b["poly"] for b in buildings], dtype=object)
    core = np.array([b["zone"] == "core" for b in buildings])
    edges = buildings_walls.Edges(polys)
    out = collections.defaultdict(list)
    for e, a, z, o in buildings_walls.covers(polys, edges, core):
        e, o = int(e), int(o)
        i = edges.owner[e]
        if buildings[o]["min_h"] < 0.5:
            out[i].append((edges.p[e] + a * edges.u[e], edges.p[e] + z * edges.u[e], buildings[o]["eave"] - buildings[i]["eave"]))
    return out


def key_of(b, radius, near):
    """Changes with everything that the mesh of a roof depends on, this script included."""
    facts = b["poly"].wkb, b["roof"], b["roof_h"], b["eave"], b["min_h"], b["style"], float(radius), [(*p, *q, h) for p, q, h in near]
    return hashlib.blake2b(repr(facts).encode() + CODE, digest_size=12).digest()


def work(todo):
    """Meshes of the buildings with these indices, their keys, and those that do not cover the outline. Unchanged ones come from the last run."""
    out, keys, wrong = {}, {}, []
    for i in todo:
        b = MODEL[i]
        near = NEAR.get(i, [])
        keys[b["id"]] = key = key_of(b, RADIUS[i], near)
        if OLD_KEYS.get(b["id"]) == key:
            out[b["id"]] = OLD[b["id"]]
            continue
        touching = [(p, q) for p, q, h in near if h > (PARTY_HEIGHT - 1) * b["eave"]]
        try:
            out[b["id"]] = roof(b, max(RADIUS[i], 0.3), touching, near)
        except Exception as e:
            raise RuntimeError(f"roof of {b['id']} ({b['roof']})") from e
        m = out[b["id"]]
        q = m["v"][m["f"].astype(int)].astype(float)
        plan = ((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])) / 2
        cover = plan[((m["kind"] == SLOPE) | (m["kind"] == FLAT)) & (plan > 0)].sum() / b["poly"].area
        if abs(cover - 1) > 0.02:
            wrong.append((b["id"], b["roof"], round(cover, 3)))
    return out, keys, wrong


OLD, OLD_KEYS = {}, {}

if __name__ == "__main__":
    with open(common.BUILD / "buildings.pkl", "rb") as f:
        MODEL = pickle.load(f)
    if OUT.exists() and KEYS.exists():
        with open(OUT, "rb") as f, open(KEYS, "rb") as g:
            OLD, OLD_KEYS = pickle.load(f), pickle.load(g)
    NEAR, RADIUS = neighbours(MODEL), buildings_shape.load()["inradius"].astype(float)
    core = [i for i, b in enumerate(MODEL) if b["zone"] == "core"]
    result, keys, wrong = {}, {}, []
    with ProcessPoolExecutor(WORKERS) as pool:
        for k, (out, key, bad) in enumerate(pool.map(work, [core[k:k + CHUNK] for k in range(0, len(core), CHUNK)])):
            result.update(out)
            keys.update(key)
            wrong += bad
            if k % 10 == 9:
                print(f"{len(result)} of {len(core)}", flush=True)
    print(f"{len(result)} roofs, {sum(OLD_KEYS.get(i) == k for i, k in keys.items())} of them as in the last run,",
          f"{sum(len(m['v']) for m in result.values())} corners, {sum(len(m['f']) for m in result.values())} triangles")
    print(f"{len(wrong)} new roofs that miss the outline by more than 2 %:", wrong[:12])
    KEYS.unlink(missing_ok=True)                                     # never keys that belong to other meshes
    for path, what in ((OUT, result), (KEYS, keys)):
        part = path.with_suffix(".part")
        with open(part, "wb") as f:
            pickle.dump(what, f, protocol=5)
        part.rename(path)
