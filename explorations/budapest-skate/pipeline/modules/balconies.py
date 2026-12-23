"""Balconies of Budapest, and the closed bay window.  Sizes: docs/facades.json, author_file "balconies".

A balcony hangs below the floor of its storey: slab and brackets have z < 0 and lie in the field of the storey underneath.  The relief picture begins at z = 0, so
these parts exist only as mesh, at both levels.  Nothing of a balcony may be missing at level 1: it is the silhouette of the street up to 170 m.

The first part of the file holds tools that modules/secession.py uses too: joinery with exact widths, mouldings, modelled stucco.
"""
import math

import numpy as np
import shapely
from shapely.geometry.polygon import orient

from kit import kit as K
from kit import rect
from modules.base import RAILINGS, module

GLASS_BEHIND = 0.05                                                # the panes lie this far behind the front of the frame
BEAD = 0.014                                                       # width of the bead around a pane
SOFT = 0.75                                                        # cosine of the sharpest bend of a path that is still a curve and not a corner


# ---- lines ----
def around(w, out):
    """Path around a thing that stands out of the wall: from the wall along its left side, its front and its right side.  Its outside is on the right of the path."""
    return [(-w / 2, 0), (-w / 2, -out), (w / 2, -out), (w / 2, 0)]


def rounded(w, out, r, n=4, bow=0.0):
    """The same path with rounded corners (radius r, n steps each) and a front that bows out by `bow` in the middle."""
    a = np.linspace(0, math.pi / 2, n + 1)
    left = [(-w / 2 + r - r * math.cos(t), -out + r - r * math.sin(t)) for t in a]
    front = [(x, -out - bow * math.cos(math.pi * x / (w - 2 * r))) for x in np.linspace(-w / 2 + r, w / 2 - r, 7)[1:-1]] if bow else []
    return [(-w / 2, 0), *left, *front, *[(-x, y) for x, y in left[::-1]], (w / 2, 0)]


def bends(path):
    """For every stretch of a path its direction outwards; for every corner the way it moves when the path grows by 1, and whether it is a soft bend."""
    P = np.asarray(path, float)
    d = np.diff(P, axis=0)
    d /= np.hypot(*d.T)[:, None]
    side = np.column_stack([d[:, 1], -d[:, 0]])
    a, b = np.vstack([side[:1], side]), np.vstack([side, side[-1:]])
    m = (a + b) / np.linalg.norm(a + b, axis=1)[:, None]
    return P, side, m / np.maximum(0.35, (m * a).sum(1))[:, None], (a * b).sum(1) > SOFT


def grown(path, by):
    """The path moved outwards."""
    P, _, move, _ = bends(path)
    return (P + move * by).tolist()


def arc(cx, cz, r, a0, a1, n=10, r1=None):
    """Points on a circle, or on a spiral that ends with the radius r1.  Angles in degrees, 0 = right, 90 = up."""
    a, q = np.radians(np.linspace(a0, a1, n + 1)), np.linspace(r, r if r1 is None else r1, n + 1)
    return [(cx + s * math.cos(t), cz + s * math.sin(t)) for t, s in zip(a, q)]


# ---- surfaces ----
def skin(k, points):
    """Smooth surface through a grid of points [rows from bottom to top, columns from left to right (seen from outside), 3]."""
    p = np.asarray(points, float)
    n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    r, c = p.shape[:2]
    i = np.arange(r * c).reshape(r, c)
    a, b, d, e = i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]
    k.mesh(p.reshape(-1, 3), np.concatenate([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([a, d, e], -1).reshape(-1, 3)]), n=(n / np.linalg.norm(n, axis=-1, keepdims=True)).reshape(-1, 3))


def moulded(k, profile, path, z=0.0):
    """Like k.sweep: profile [(out, up), ...] from bottom to top along a level path; but the light runs smoothly around the bends of the path."""
    P, side, move, soft = bends(path)
    for i in range(len(P) - 1):
        n0, n1 = (move[j] / np.linalg.norm(move[j]) if soft[j] else side[i] for j in (i, i + 1))
        for (o0, u0), (o1, u1) in zip(profile[:-1], profile[1:]):
            l = math.hypot(o1 - o0, u1 - u0)
            if l < 1e-6:
                continue
            h, up = (u1 - u0) / l, (o0 - o1) / l
            v = [[*(P[i] + move[i] * o0), z + u0], [*(P[i + 1] + move[i + 1] * o0), z + u0], [*(P[i + 1] + move[i + 1] * o1), z + u1], [*(P[i] + move[i] * o1), z + u1]]
            k.mesh(v, [[0, 1, 2], [0, 2, 3]], n=[[*(n0 * h), up], [*(n1 * h), up], [*(n1 * h), up], [*(n0 * h), up]])


def moulding(k, opening, profile, closed=False):
    """Band around an opening: profile = [(distance from its edge, height in front of the wall), ...] from the inside to the outside.  Open at the foot unless `closed`."""
    c = np.asarray(orient(opening[0] if isinstance(opening, tuple) else opening).exterior.coords)[:-1]
    x0, z0 = c.min(0)
    first = np.flatnonzero((c[:, 1] < z0 + 1e-6) & (c[:, 0] > x0 + 1e-6))[0]     # right corner of the foot; from there anticlockwise
    c = np.roll(c, -first, axis=0)
    with k.at(pitch=90):                                           # x stays, y becomes the height on the wall, z the way out of it
        if closed:
            k.sweep(profile[::-1], c, closed=True)
        else:
            moulded(k, profile[::-1], c)


def ledge(k, w, out, h, z, profile, x=0.0):
    """Moulding on the wall whose ends return to it: a hood, a string.  w: whole width; profile = [(share of out, share of h), ...] from bottom to top."""
    base = w - 2 * out
    with k.at(x, 0, z):
        k.sweep([(o * out, u * h) for o, u in profile], [(-base / 2, 0), (-base / 2, -1e-3), (base / 2, -1e-3), (base / 2, 0)], caps=False)


# profiles of level 1 are not needed: what stands out less than 30 cm is left to the relief picture there
HOOD = {"relief": [(0, 0), (0.12, 0.06), (0.16, 0.24), (0.34, 0.36), (0.36, 0.46), (0.8, 0.5), (0.82, 0.72), (0.9, 0.78), (0.98, 0.92), (1, 1), (0, 1.12)],
        0: [(0, 0), (0.16, 0.24), (0.36, 0.44), (0.82, 0.5), (0.84, 0.74), (1, 1), (0, 1.12)]}
SILL = {"relief": [(0, 0), (0.45, 0.1), (0.55, 0.38), (0.94, 0.44), (1, 0.55), (1, 0.85), (0.94, 1), (0, 1.12)], 0: [(0, 0), (0.55, 0.38), (1, 0.45), (1, 0.95), (0, 1.12)]}
STRING = {"relief": [(0, 0), (0.5, 0.12), (0.6, 0.3), (1, 0.4), (1, 0.75), (0.8, 0.86), (0.7, 1), (0, 1.1)], 0: [(0, 0), (0.6, 0.3), (1, 0.4), (1, 0.8), (0, 1.1)], 1: [(0, 0), (1, 0.4), (1, 1)]}
# moulded architrave of the 19th century: (distance from the edge, height) for a width of 0.18 and a height of 6 cm
ARCHITRAVE = {"relief": [(0, 0), (0, 0.022), (0.05, 0.026), (0.052, 0.04), (0.10, 0.044), (0.115, 0.056), (0.14, 0.064), (0.165, 0.064), (0.18, 0.05), (0.18, 0)], 0: [(0, 0), (0, 0.03), (0.18, 0.06), (0.18, 0)]}


def architrave(k, p, w, d=0.06):
    if k.level != 1:
        with k.use("trim"):
            moulding(k, p, [(o * w / 0.18, z * d / 0.06) for o, z in ARCHITRAVE[k.level]])


class Stucco:
    """Modelled ornament for relief pictures: a height map on a fine grid.  Every call puts something on top of what is there; draw() makes the surface."""
    def __init__(self, x0, z0, x1, z1, step=0.008):
        self.x, self.z = np.meshgrid(np.arange(x0, x1 + step, step), np.arange(z0, z1 + step, step))
        self.h = np.zeros_like(self.x)

    def add(self, h):
        self.h = np.maximum(self.h, h)

    def board(self, x0, z0, x1, z1, high, bevel=0.012, hollow=None):
        """Flat field; hollow: width of a raised border around a field that lies 60% lower."""
        d = np.minimum(np.minimum(self.x - x0, x1 - self.x), np.minimum(self.z - z0, z1 - self.z))
        h = high * np.clip(d / bevel, 0, 1)
        self.add(h if hollow is None else h * (1 - 0.6 * np.clip((d - hollow) / bevel, 0, 1)))

    def leaf(self, x, z, angle, long, wide, high):
        """Leaf from (x, z) in the direction angle (degrees, 90 = up), with a groove along its middle."""
        a = math.radians(angle)
        u = ((self.x - x) * math.cos(a) + (self.z - z) * math.sin(a)) / long
        v = ((self.z - z) * math.cos(a) - (self.x - x) * math.sin(a)) / (wide / 2)
        inside = (u > 0) & (u < 1)
        w = np.where(inside, np.sin(math.pi * np.clip(u, 0, 1) ** 0.75), 1e-3)
        q = np.abs(v) / np.maximum(w, 1e-3)
        self.add(np.where(inside & (q < 1), high * np.sqrt(np.clip(1 - q ** 2, 0, 1)) * (0.55 + 0.45 * np.minimum(1, q / 0.25)) * (0.5 + 0.5 * np.sin(math.pi * np.clip(u, 0, 1)) ** 0.5), 0))

    def cord(self, points, r, high=None):
        """Half round moulding along a line."""
        p, d = np.asarray(points, float), np.full(self.x.shape, 1e9)
        for a, b in zip(p[:-1], p[1:]):
            t = np.clip(((self.x - a[0]) * (b[0] - a[0]) + (self.z - a[1]) * (b[1] - a[1])) / max((b - a) @ (b - a), 1e-9), 0, 1)
            d = np.minimum(d, np.hypot(self.x - a[0] - t * (b[0] - a[0]), self.z - a[1] - t * (b[1] - a[1])))
        self.add((high or r) * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)))

    def scroll(self, x, z, r, start, turns, thick):
        """Volute that winds inwards from the angle `start`; turns < 0: clockwise."""
        self.cord(arc(x, z, r, start, start + 360 * turns, int(16 * abs(turns)) + 4, r * 0.25), thick)
        self.knob(x, z, r * 0.3, thick * 1.3)

    def knob(self, x, z, r, high):
        self.add(high * np.sqrt(np.clip(1 - ((self.x - x) ** 2 + (self.z - z) ** 2) / r ** 2, 0, 1)))

    def flower(self, x, z, r, petals, high):
        far, c = np.hypot(self.x - x, self.z - z), np.abs(np.cos((np.arctan2(self.z - z, self.x - x) - math.pi / 2) * petals / 2)) ** 0.5      # c: 1 in the middle of a petal, 0 between two
        q = far / (r * (0.68 + 0.32 * c))
        self.add(high * (0.3 + 0.7 * c) * np.sqrt(np.clip(1 - q ** 4, 0, 1)) * (0.55 + 0.45 * np.minimum(1, q / 0.65)))
        self.knob(x, z, r * 0.27, high * 1.2)

    def draw(self, k, y=0.0):
        """The surface; y: plane that the ornament lies on."""
        r, c = self.h.shape
        i = np.arange(r * c).reshape(r, c)
        a, b, d, e = i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]
        up = self.h > 4e-4
        on = up[:-1, :-1] | up[:-1, 1:] | up[1:, 1:] | up[1:, :-1]
        step = self.x[0, 1] - self.x[0, 0]
        gz, gx = np.gradient(self.h, step)
        n = np.stack([-gx, -np.ones_like(gx), -gz], -1)
        k.mesh(np.stack([self.x, y - self.h, self.z], -1).reshape(-1, 3), np.concatenate([np.stack([a[on], b[on], d[on]], -1), np.stack([a[on], d[on], e[on]], -1)]),
               n=(n / np.linalg.norm(n, axis=-1, keepdims=True)).reshape(-1, 3))


class Coarse:
    """The same calls for level 0: a leaf is four triangles, a flower or a scroll a flat cone.  The relief picture puts the fine modelling on top; these give shadow and outline."""
    def __init__(self, k):
        self.k = k

    def fan(self, rim, x, z, high):
        n = len(rim)
        self.k.mesh([[a, 0, b] for a, b in rim] + [[x, -high, z]], [[i, (i + 1) % n, n] for i in range(n)])

    def leaf(self, x, z, angle, long, wide, high):
        c, s, w = math.cos(math.radians(angle)), math.sin(math.radians(angle)), wide / 2
        at = lambda u, v: (x + u * c - v * s, z + u * s + v * c)
        self.fan([at(0.04 * long, 0), at(0.42 * long, -w), at(0.94 * long, 0), at(0.42 * long, w)], *at(0.45 * long, 0), high)

    def flower(self, x, z, r, petals, high):
        self.fan(arc(x, z, r, 0, 300, 5), x, z, high)

    def scroll(self, x, z, r, start, turns, thick):
        self.fan(arc(x, z, r + thick * 0.7, 0, 315, 7), x, z, thick * 1.6)

    def cord(self, points, r, high=None):
        pass

    def knob(self, x, z, r, high):
        pass

    def board(self, x0, z0, x1, z1, high, bevel=0.012, hollow=None):
        low = high if hollow is None else high * 0.4
        self.k.box(x1 - x0, low, z1 - z0, (x0 + x1) / 2, -low / 2, z0, bottom=True)


def ornament(k, x0, z0, x1, z1, draw):
    """Modelled stucco in a rectangle of the plane y = 0: draw(m) puts leaves, flowers and scrolls on m."""
    if k.level == 1:
        return
    m = Stucco(x0, z0, x1, z1) if k.level == "relief" else Coarse(k)
    draw(m)
    if k.level == "relief":
        m.draw(k)


# ---- windows and doors ----
def joinery(k, p, depth, posts=(), rails=(), frame=0.06, panel=None, bars=(), mat="frame"):
    """Frame, posts [(x, width)], rails [(z, width)] and thin glazing bars (boxes x0, z0, x1, z1) of a window in the plane y = depth, glass behind.  panel: height up to which a
    balcony door is of wood.  Without the faces nobody sees (backs, edges against the wall), so it costs half as much as k.joinery."""
    x0, z0, x1, z1 = p.bounds
    wood = [p.difference(p.buffer(-frame, join_style="mitre"))] + [shapely.box(x - w / 2, z0, x + w / 2, z1) for x, w in posts] + [shapely.box(x0, z - w / 2, x1, z + w / 2) for z, w in rails]
    if panel:
        wood.append(shapely.box(x0, z0, x1, panel))
    wood = shapely.union_all(wood).intersection(p).buffer(0)
    with k.use(mat):
        for q in K._parts(wood):
            v, f = K._earcut(q)
            k.mesh(np.column_stack([v[:, 0], np.full(len(v), depth), v[:, 1]]), f, uv=v)
            for ring in orient(q).interiors:
                c = np.asarray(ring.coords)
                for a, b in zip(c[:-1], c[1:]):
                    k.face([[a[0], depth, a[1]], [b[0], depth, b[1]], [b[0], depth + GLASS_BEHIND, b[1]], [a[0], depth + GLASS_BEHIND, a[1]]][::-1])
        for a, b, c, d in bars:                                   # front and the two long sides
            y0, y1 = depth + 0.015, depth + GLASS_BEHIND
            k.face([[a, y0, b], [c, y0, b], [c, y0, d], [a, y0, d]])
            if d - b > c - a:
                k.face([[a, y1, b], [a, y0, b], [a, y0, d], [a, y1, d]]); k.face([[c, y0, b], [c, y1, b], [c, y1, d], [c, y0, d]])
            else:
                k.face([[a, y0, d], [c, y0, d], [c, y1, d], [a, y1, d]]); k.face([[a, y1, b], [c, y1, b], [c, y0, b], [a, y0, b]])
        if k.level == "relief":                                   # the widths include the leaves; what shows of them is the bead that holds the pane
            for q in K._parts(p.difference(wood)):
                for s in K._parts(q.difference(q.buffer(-BEAD, join_style="mitre"))):
                    k.plate(s, 0.03, depth + 0.018)
    with k.use("glass"):
        v, f = K._earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), depth + GLASS_BEHIND), v[:, 1]]), f, uv=v - [x0, z0], aux=0.5)


def door(k, w, h, sill=0.05, depth=0.15, posts=((0, 0.12),), transom=0.78, frame=0.06, rail_=0.16, panel=0.75, x=0.0, bars=()):
    """Balcony door: leaves between the posts [(x, width)], transom light, wooden feet.  Returns the outline of the hole."""
    p = k.opening(rect(x, sill, w, h), depth)
    if k.level == 1:
        return p
    t = sill + h * transom
    joinery(k, p, depth, [(x + a, b) for a, b in posts], [(t, rail_)] if transom else [], frame, panel=panel, bars=bars)
    if k.level == "relief" and panel:
        edge = [x - w / 2 + frame] + [x + a + s * b / 2 for a, b in posts for s in (-1, 1)] + [x + w / 2 - frame]
        with k.use("frame"):
            for a, b in zip(edge[::2], edge[1::2]):                # a sunk field with a raised middle in the foot of every leaf
                f = shapely.box(a + 0.05, sill + 0.13, b - 0.05, panel - 0.09)
                k.plate(f.difference(f.buffer(-0.025, join_style="mitre")), 0.02, depth - 0.012)
                k.plate(f.buffer(-0.06, join_style="mitre"), 0.02, depth - 0.010)
            if transom:
                k.box(w, 0.05, 0.035, x, depth - 0.02, t + rail_ / 2 - 0.05)                                           # drip moulding on the cross bar
    return p


# ---- parts of a balcony ----
# edge of a slab: (distance from its outline, height as a share of its thickness)
EDGE = {"stone": {0: [(-0.09, -1), (-0.085, -0.72), (-0.02, -0.55), (0, -0.5), (0, -0.1), (-0.015, 0)], 1: [(-0.08, -1), (0, -0.5), (0, 0)]}, "plain": {0: [(0, -1), (0, 0)], 1: [(0, -1), (0, 0)]}}
EDGE["round"] = {0: EDGE["stone"][0], 1: [(-0.06, -1), (0, 0)]}     # around curves there are triangles for one strip only at level 1


def slab(k, path, t, edge="stone", coffer=0.0):
    """Slab with its top at z = 0.  coffer: width of the frame around a sunk field of the underside."""
    prof = [(o, z * t) for o, z in EDGE[edge][1 if k.level == 1 else 0]]
    moulded(k, prof, path)
    if k.level != 1:
        top = np.asarray(grown(path, prof[-1][0]))
        top[[0, -1], 1] = 0                                        # to the wall
        k.flat(shapely.Polygon(top), 0)
    under = np.asarray(grown(path, prof[0][0]))
    under[[0, -1], 1] = 0                                          # to the wall
    under = shapely.Polygon(under)
    if not coffer or k.level == 1:
        return k.flat(under, -t, up=False)
    field = under.buffer(-coffer, join_style="mitre")
    k.flat(under.difference(field), -t, up=False)
    k.flat(field, -t + 0.03, up=False)
    c = np.asarray(orient(field).exterior.coords)
    for a, b in zip(c[:-1], c[1:]):
        k.face([[*a, -t], [*a, -t + 0.03], [*b, -t + 0.03], [*b, -t]])


# side view of a bracket: (share of its reach, share of its height); the first points are the scroll at its foot, the last ones the big scroll under the slab
S_CURVE = [(0.10, 0.0), (0.135, 0.05), (0.13, 0.14), (0.09, 0.23), (0.11, 0.34), (0.24, 0.47), (0.52, 0.56), (0.82, 0.62), (0.97, 0.71), (0.99, 0.81), (0.93, 0.89)]


def bracket(k, x, w, h, out, foot, top, small=False, eye=True):
    """S-shaped bracket under a slab whose underside is at z = top; w wide, h high, `out` deep at the top and `foot` at the wall.  eye: a boss in the scroll; without it, and with `small`, fewer triangles."""
    if k.level == 1:
        # hollow like the S of level 0, or it would look twice as heavy when the levels change; small: a plain wedge
        q = [(0, -h), (out, 0)] if small else [(0, -h), (0.21 * out, -0.62 * h), (0.97 * out, -0.28 * h), (0.97 * out, 0)]
        for (y0, z0), (y1, z1) in zip(q[:-1], q[1:]):
            k.face([[x - w / 2, -y0, top + z0], [x + w / 2, -y0, top + z0], [x + w / 2, -y1, top + z1], [x - w / 2, -y1, top + z1]])
        for s in (-1, 1):
            v, f = K._earcut(shapely.Polygon([(y, top + z) for y, z in [*q, (0, 0)]]))
            k.mesh(np.column_stack([np.full(len(v), x + s * w / 2), -v[:, 0], v[:, 1]]), f if s < 0 else f[:, ::-1])
        return
    grow = foot / out / 0.13                                       # the foot of the curve is drawn for a foot of 0.13 of the reach
    q = [((o * (grow if u < 0.3 else 1)) * out, top - h + u * h) for o, u in S_CURVE]
    if k.level == 0 and not eye:
        q = [q[i] for i in ((0, 2, 4, 6, 8, 10) if small else (0, 3, 4, 5, 7, 8, 10))]
    c = np.array([-1, -0.7, -0.4, 0, 0.4, 0.7, 1]) if k.level == "relief" else np.array([-1, 1]) if small else np.array([-1, 0, 1])
    lift = 0.016 * (1 - np.abs(c) ** 1.6)                          # the front is a leaf: rounded across, highest in the middle
    skin(k, [[[x + s * w / 2, -o - e, z] for s, e in zip(c, lift)] for o, z in q])
    v, f = K._earcut(shapely.Polygon([(0, top - h), *q, (q[-1][0], top), (0, top)]))
    for s in (-1, 1):
        k.mesh(np.column_stack([np.full(len(v), x + s * w / 2), -v[:, 0], v[:, 1]]), f if s < 0 else f[:, ::-1])
    k.face([[x + e * w / 2, -o, top - h] for e, o in ((-1, 0), (1, 0), (1, q[0][0]), (-1, q[0][0]))])                            # underside of the foot
    a = h * 0.11                                                   # its cover under the slab
    k.box(w + 0.03, out + 0.005, a, x, -out / 2 - 0.0025, top - a, bottom=True, top=False)
    if eye:
        for s in (-1, 1):                                          # eye of the big scroll on both sides
            r, t = h * 0.13, np.linspace(0, 2 * math.pi, 9)[:-1]
            rim = np.column_stack([np.full(8, x + s * w / 2), -out * 0.80 + s * r * np.cos(t), top - h * 0.25 + r * np.sin(t)])
            k.mesh(np.vstack([rim, [[x + s * (w / 2 + 0.03), -out * 0.80, top - h * 0.25]]]), [[i, (i + 1) % 8, 8] for i in range(8)])


# ---- railings ----
def ribbon(k, points, w, t=0.012):
    """Flat iron bar along a line [(x, z), ...] in the plane y = 0 of the local frame."""
    with k.at(0, -t / 2, 0):
        k.plate(shapely.LineString(points).buffer(w / 2, cap_style="flat", join_style="round", quad_segs=2), t)


def strips(k, pattern, a, b, h, z=0.0):
    """The pattern of a railing as real bars between a and b, for the relief picture and the contact sheet.  In the game web/src/world/facade/railings.js draws it."""
    with k.along(a, b, z) as L, k.use("iron"):
        bar = lambda x, z0, z1, w=0.016: ribbon(k, [(x, z0), (x, z1)], w)
        rail_ = lambda z_, w=0.02: ribbon(k, [(0, z_), (L, z_)], w)
        rail_(h - 0.022, 0.042); rail_(0.09, 0.022)
        if pattern == "tubes":
            for z_ in (0.31, 0.53, 0.75):
                rail_(z_ * h, 0.025)
        elif pattern == "glass":                                   # half of it is wire as thin as a pixel: from afar a tint
            n = max(1, round(L / 0.026))
            for i in range(n):
                bar(L * (i + 0.5) / n, 0.05, h - 0.04, 0.011)
        elif pattern in ("bars", "rings", "flats"):
            n = max(1, round(L / 0.12))
            for i in range(n + 1):
                bar(L * i / n, 0.09, h * (0.98 if pattern != "rings" else 0.815), 0.016 if pattern != "flats" else 0.012)
                if pattern == "rings" and i < n:
                    ribbon(k, arc(L * (i + 0.5) / n, h * 0.886, 0.055, 0, 360, 12), 0.013)
            if pattern == "rings":
                rail_(h * 0.815)
        elif pattern in ("scrolls", "whiplash"):                   # fields that are mirrored about their middle
            n = max(1, round(L / (0.44 if pattern == "scrolls" else 0.6)))
            s = L / n
            for i in range(n + 1):
                bar(s * i, 0, h, 0.018)
            if pattern == "scrolls":
                rail_(0.845 * h, 0.018); rail_(0.205 * h, 0.018)
                m = max(1, round(L / 0.11))
                for i in range(m):
                    for z_ in (0.90, 0.1475):
                        ribbon(k, arc(L * (i + 0.5) / m, z_ * h, 0.043, 0, 360, 10), 0.012)
            for i in range(n):
                for q in (-1, 1):
                    f = s / (0.44 if pattern == "scrolls" else 0.6)
                    line = lambda pts, w=0.013: ribbon(k, [(s * (i + 0.5) + q * u * f, v * h) for u, v in pts], w)
                    if pattern == "scrolls":
                        for u in (-1, 1):
                            line([(0, 0.525), (0.22, 0.525 + u * 0.32)], 0.012)
                            line([(x, 0.525 + u * (y - 0.525)) for x, y in arc(0.066, 0.747, 0.0713, -34, -34 + 576, 26, 0.013)])
                            line([(x, 0.525 + u * (y - 0.525)) for x, y in arc(0.146, 0.603, 0.0762, 146, 146 - 576, 26, 0.013)])
                    else:
                        t = np.linspace(0, 1, 12)
                        g = t * t * (3 - 2 * t)
                        line(np.column_stack([0.02 + 0.2 * g, 0.09 + 0.62 * t]), 0.018); line(np.column_stack([0.285 - 0.24 * g, 0.2 + 0.76 * t]), 0.014)
                        line(arc(0.135, 0.765, 0.095, -26, -26 + 612, 26, 0.02)); line(arc(0.2, 0.2, 0.085, 0, -540, 24, 0.02))
        else:
            raise ValueError(f"the pattern {pattern} has no picture in relief yet")


def rail(k, path, h, pattern, side=None, belly=0.0, post=True, top=0.045):
    """Iron railing along a path: flat panels that the shader cuts; at level 0 also the real handrail and corner posts.
    side: pattern of all stretches but the longest.  belly: how far it swells out above the slab, like a basket."""
    P, ln = np.asarray(path, float), [math.dist(a, b) for a, b in zip(path[:-1], path[1:])]
    swell = [(0, 0.0), (0.16, 0.62), (0.34, 1.0), (0.56, 0.72), (0.8, 0.18), (1, 0.0)] if belly else [(0, 0.0), (1, 0.0)]      # (share of the height, share of the belly)
    if k.level == 1 and belly:
        swell = [swell[i] for i in (0, 2, 5)]
    for i, l in enumerate(ln):
        name = pattern if side is None or l > max(ln) - 1e-6 else side
        if k.level == "relief":
            strips(k, name, grown(path, belly * 0.5)[i] if belly else path[i], grown(path, belly * 0.5)[i + 1] if belly else path[i + 1], h)
            continue
        n, (dx, dy) = RAILINGS.index(name), (P[i + 1] - P[i]) / l
        for (t0, o0), (t1, o1) in zip(swell[:-1], swell[1:]):
            A, B = np.asarray(grown(path, o0 * belly)), np.asarray(grown(path, o1 * belly))
            v = [[*A[i], t0 * h], [*A[i + 1], t0 * h], [*B[i + 1], t1 * h], [*B[i], t1 * h]]
            with k.use("bars"):                                    # level normals, also in the belly: the pattern is measured along them
                k.mesh(v, [[0, 1, 2], [0, 2, 3]], uv=[[n, t0], [n, t0], [n, t1], [n, t1]], n=[[dy, -dx, 0]] * 4)
                k.mesh(v, [[0, 2, 1], [0, 3, 2]], uv=[[n, t0], [n, t0], [n, t1], [n, t1]], n=[[-dy, dx, 0]] * 4)
    if k.level == 1:
        return
    t = top / 2
    with k.use("iron"):
        moulded(k, [(-t, h - 0.03), (t, h - 0.03), (t, h), (-t, h), (-t, h - 0.03)], path)
        if post:
            for x, y in path[1:-1]:                                # with a knob on top
                k.box(0.034, 0.034, h + 0.03, x, y)
                k.lathe([(0.014, h + 0.03), (0.03, h + 0.065), (0.004, h + 0.105)], 6, x, y, 0, crease=70)


# ---- the pieces ----
@module("bal_iron", cell=(2.8, 4.4), role="balcony", special="iron", tags=("eclectic", "secession", "villa", "balcony"))
def _(k):
    k.min = 0.0                                                    # at level 1 the kit would leave out a slab of 14 cm
    p = door(k, 1.1, 2.85)
    architrave(k, p, 0.16)
    with k.use("trim"):
        if k.level != 1:
            ledge(k, 1.95, 0.24, 0.2, 3.35, HOOD[k.level])
        for x in (-0.88, 0.88):
            bracket(k, x, 0.18, 0.38, 0.65, 0.08, -0.14)
    with k.use("stone"):
        slab(k, around(2.35, 0.85), 0.14)
    rail(k, around(2.25, 0.80), 0.98, "rings")                     # the plainest of the old patterns: this piece also stands on houses of the 1930s and 1950s


@module("bal_iron_pair", cell=(4.2, 4.4), role="balcony", special="iron", tags=("eclectic", "secession", "balcony", "pair"))
def _(k):
    k.min = 0.0
    for x in (-0.64, 0.64):
        door(k, 0.95, 2.95, transom=0.74, posts=((0, 0.13),), x=x)
    architrave(k, rect(0, 0.05, 2.23, 2.95), 0.18)
    with k.use("trim"):
        if k.level != 1:
            k.box(0.24, 0.06, 2.77, 0, -0.03, 0.05); k.box(0.30, 0.09, 0.18, 0, -0.045, 2.82, bottom=True)
            for x in (-1.26, 1.26):
                bracket(k, x, 0.2, 0.42, 0.22, 0.06, 3.47, small=True, eye=False)
            ledge(k, 2.95, 0.30, 0.24, 3.47, HOOD[k.level])
        for x in (-1.45, -0.5, 0.5, 1.45):
            bracket(k, x, 0.24, 0.48, 0.78, 0.08, -0.14)
    with k.use("stone"):
        slab(k, around(3.8, 0.95), 0.14)
    rail(k, around(3.7, 0.90), 0.98, "scrolls")


# baluster: (radius, height as a share of its length)
BALUSTER = {"relief": [(0.050, 0), (0.050, 0.06), (0.036, 0.09), (0.034, 0.14), (0.052, 0.24), (0.062, 0.34), (0.058, 0.44), (0.040, 0.60), (0.028, 0.74), (0.028, 0.80), (0.046, 0.83), (0.046, 0.87), (0.032, 0.90), (0.052, 0.95), (0.052, 1)],
            0: [(0.046, 0), (0.036, 0.12), (0.063, 0.33), (0.028, 0.77), (0.052, 0.96)]}


def balusters(k, path, z0, z1, pitch, d, post):
    """Turned balusters between plinth and rail, with corner posts of the width `post`.  Level 1: wedges, which look solid from every side of the street, on the sides flat boards."""
    for a, b in zip(path[:-1], path[1:]):
        front = abs(a[1] - b[1]) < 1e-6
        with k.along(a, b) as L:
            s0, s1 = post / 2 if front or a[1] < 0 else 0, L - (post / 2 if front or b[1] < 0 else 0)
            n = 2 if k.level == 1 and not front else round((s1 - s0) / pitch / (1 if front else 1.15) / (1.12 if k.level == 1 else 1))     # level 1 has triangles for 10 and 2
            for i in range(n):
                x = s0 + (s1 - s0) * (i + 0.5) / n
                if k.level == 1:
                    r = d * (0.46 if front else 0.4)
                    if not front:
                        k.face([[x - r, 0, z0], [x + r, 0, z0], [x + r, 0, z1], [x - r, 0, z1]])
                        continue
                    k.mesh([[x - r, 0.03, z0], [x, -r, z0], [x + r, 0.03, z0], [x - r, 0.03, z1], [x, -r, z1], [x + r, 0.03, z1]], [[0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4]])
                elif k.level == "relief":
                    k.lathe([(r * d / 0.13, z0 + u * (z1 - z0)) for r, u in BALUSTER["relief"]], 14, x, 0, 0, crease=50)
                else:                                              # those in front only on the side of the street: 216 of 360 degrees
                    k.lathe([(r * d / 0.13, z0 + u * (z1 - z0)) for r, u in BALUSTER[0]], 4, x, 0, 0, a0=162 if front else 45, a1=378 if front else 405, crease=60)


@module("bal_baluster", cell=(2.8, 4.4), role="balcony", tags=("eclectic", "rich", "balcony"))
def _(k):
    k.min = 0.0
    p = door(k, 1.1, 2.85)
    architrave(k, p, 0.18)
    line, half = around(2.36, 0.80), 0.11                          # middle of the balustrade, half its thickness
    with k.use("trim"):
        if k.level != 1:
            k.box(1.5, 0.04, 0.3, 0, -0.02, 3.1)
            ledge(k, 2.1, 0.28, 0.24, 3.45, HOOD[k.level])
        for x in (-0.95, 0.95):
            bracket(k, x, 0.26, 0.45, 0.75, 0.12, -0.17, small=k.level == 1, eye=k.level == "relief")
        slab(k, around(2.7, 0.95), 0.17, coffer=0.16)
        balusters(k, line, 0.08, 0.80, 0.19, 0.13, 0.24)
        if k.level == 1:
            moulded(k, [(half, 0.80), (half, 0.94)], line)
            k.face([[-1.2, -0.69, 0.80], [1.2, -0.69, 0.80], [1.2, -0.91, 0.80], [-1.2, -0.91, 0.80]])           # underside of the rail in front
            for x in (-1.18, 1.18):                                # front and both sides of the corner posts: one looks through between the balusters
                a, b = x - 0.12, x + 0.12
                k.face([[a, -0.92, 0], [b, -0.92, 0], [b, -0.92, 0.8], [a, -0.92, 0.8]]); k.face([[b, -0.92, 0], [b, -0.68, 0], [b, -0.68, 0.8], [b, -0.92, 0.8]]); k.face([[a, -0.68, 0], [a, -0.92, 0], [a, -0.92, 0.8], [a, -0.68, 0.8]])
        else:
            for x in (-1.18, 1.18):
                k.box(0.24, 0.24, 0.80, x, -0.80, 0, top=False)
            moulded(k, [(half, 0), (half - 0.01, 0.08), (-half, 0.08)], line)
            moulded(k, [(-half, 0.80), (half - 0.03, 0.80), (half, 0.83), (half, 0.91), (half - 0.02, 0.94), (-half, 0.94), (-half, 0.80)], line)


@module("bal_bowed", cell=(3.4, 4.0), role="balcony", special="iron", tags=("secession", "eclectic", "balcony", "1900s"))
def _(k):
    """Slab and railing are rounded in plan, and the railing swells like a basket.  Without the stone posts of the description: none of the rounded balconies in the photographs
    (Dembinszky utca 4, Bethlen ter 3, Kiraly utca 34) has them."""
    k.min = 0.0
    t = 0.05 + 2.7 * 0.78
    door(k, 1.5, 2.7, posts=((-0.3, 0.1), (0.3, 0.1)), frame=0.07, rail_=0.12, panel=0.7, bars=[(x - 0.013, t + 0.06, x + 0.013, 2.68) for x in (-0.52, -0.1, 0.1, 0.52)])
    with k.use("trim"):
        for x in (-1.0, 1.0):
            bracket(k, x, 0.28, 0.46, 0.78, 0.16, -0.16)
        slab(k, rounded(3.0, 1.0, 0.45, 2 if k.level == 1 else 4), 0.16, "round")
    rail(k, rounded(2.62, 0.82, 0.36, 1 if k.level == 1 else 4), 0.98, "whiplash", side="bars", belly=0.17, post=False)


@module("bal_concrete", cell=(3.4, 3.45), role="balcony", special="iron", tags=("modern30", "socreal", "slab60", "villa", "balcony"))
def _(k):
    """The parapet stands on small blocks: the dark slit above the slab, through which the water runs off, is what one sees of these balconies from below (Attila ut 69, Belgrad rakpart 2)."""
    k.min = 0.0
    slit, high, thick = 0.07, 0.86, 0.10
    door(k, 1.7, 2.45, depth=0.17, posts=((-0.283, 0.12), (0.283, 0.12)), transom=0, panel=0.5)
    path = rounded(3.05, 1.05, 0.35, 2 if k.level == 1 else 5)
    with k.use("wall"):
        slab(k, path, 0.16, "plain")
        front = grown(path, -0.025)
        moulded(k, [(0, slit), (0, high), (-thick, high), (-thick, slit)] + [(0, slit)] * (k.level != 1), front)
        if k.level != 1:
            for x in (-1.1, -0.37, 0.37, 1.1):
                k.box(0.14, thick, slit, x, -1.025 + thick / 2, 0, top=False)
    with k.use("iron"):                                            # tube on top; at level 1 only the side of the street
        moulded(k, [(0.022, 0.955), (0.022, 1.0)] if k.level == 1 else [(-0.022, 0.955), (0.022, 0.955), (0.022, 1.0), (-0.022, 1.0), (-0.022, 0.955)], grown(path, -0.05))
        if k.level != 1:
            for x in (-1.0, 0, 1.0):
                k.box(0.025, 0.025, 0.10, x, -1.0, high)


SHEET = 0.004                                                      # thickness; the two sides must not lie in the same plane


def corrugated(k, a, b, z0, z1, pitch=0.15, deep=0.035):
    """Trapezoid steel sheet from a to b, seen from both sides; its front ribs lie on the line."""
    with k.along(a, b) as L:
        n = max(1, round(L / pitch))
        wave = [((i + u) * L / n, y * deep) for i in range(n) for u, y in ((0, 0), (0.32, 0), (0.5, 1), (0.82, 1))] + [(L, 0)]
        for (x0, y0), (x1, y1) in zip(wave[:-1], wave[1:]):
            q = [[x0, y0, z0], [x1, y1, z0], [x1, y1, z1], [x0, y0, z1]]
            k.face(q); k.face([[x, y + SHEET, z] for x, y, z in q[::-1]])


@module("bal_steel60", cell=(3.3, 2.9), role="balcony", special="iron", tags=("slab60", "panel", "balcony"))
def _(k):
    k.min = 0.0
    door(k, 1.6, 2.2, depth=0.10, posts=((0, 0.14),), transom=0, frame=0.08, panel=0.6)
    path = around(2.95, 1.06)
    with k.use("wall"):
        slab(k, around(3.0, 1.10), 0.16, "plain")
    with k.use("trim"):
        if k.level == 1:
            moulded(k, [(0, 0.08), (0, 0.96)], path); moulded(k, [(-0.02, 0.96), (-0.02, 0.08)], path)
        else:
            for a, b in zip(path[:-1], path[1:]):
                corrugated(k, a, b, 0.10, 0.93)
    posts = (-1.46, -0.487, 0.487, 1.46)
    with k.use("iron"):                                            # steel frame that holds the sheets
        if k.level == 1:
            moulded(k, [(0.025, 0.96), (0.025, 1.03)], path)
            for x in posts:
                k.face([[x - 0.0175, -1.08, 0], [x + 0.0175, -1.08, 0], [x + 0.0175, -1.08, 0.98], [x - 0.0175, -1.08, 0.98]])
        else:
            moulded(k, [(-0.025, 0.98), (0.025, 0.98), (0.025, 1.03), (-0.025, 1.03), (-0.025, 0.98)], path)
            for z in (0.08, 0.92):
                moulded(k, [(0.012, z), (0.012, z + 0.03), (-0.045, z + 0.03)], path)
            for x in posts:
                k.box(0.035, 0.035, 0.98, x, -1.06, 0, top=False)


@module("bal_glass", cell=(3.4, 2.95), role="balcony", special="iron", tags=("new_res", "new_office", "balcony"))
def _(k):
    k.min = 0.0
    door(k, 2.2, 2.3, depth=0.14, posts=((0, 0.09),), transom=0, panel=None)
    with k.use("trim"):
        slab(k, around(3.2, 1.40), 0.24, "plain")
    rail(k, around(3.15, 1.36), 1.04, "glass", top=0.05, post=False)


# plan of the bay window: front 1.6 m wide, sides at an angle; stands 0.85 m out of the wall
BAY = [(-1.15, 0), (-0.8, -0.85), (0.8, -0.85), (1.15, 0)]


@module("ori_old", cell=(3.2, 4.2), role="balcony", tags=("secession", "eclectic", "balcony", "oriel"))
def _(k):
    """Bay window of one storey.  In a house it stands above others of its kind, so its corbel (below z = 0) and its little roof (above the storey) taper inwards: they are hidden in
    the bay above or below and seen only at the ends of the row.  The window lies in the bay and not in the wall of the house, so the piece has no opening."""
    k.min = 0.0
    h, sill, high, deep, cross = 4.2, 0.9, 1.9, 0.15, 0.9 + 1.9 * 0.73
    for a, b, w in zip(BAY[:-1], BAY[1:], (0.45, 1.3, 0.45)):
        with k.along(a, b) as L:
            o = rect(L / 2, sill, w, high)[0]
            if k.level == 1:                                       # flat: wall, frame and panes in front of each other
                k.mat = k.names["wall"]
                k.face([[0, 0, 0], [L, 0, 0], [L, 0, h], [0, 0, h]])
                with k.use("frame"):
                    k.face([[L / 2 - w / 2, -0.01, sill], [L / 2 + w / 2, -0.01, sill], [L / 2 + w / 2, -0.01, sill + high], [L / 2 - w / 2, -0.01, sill + high]])
                with k.use("glass"):
                    n = 2 if w > 1 else 1
                    for i in range(n):
                        for z0, z1 in ((sill + 0.08, cross - 0.08), (cross + 0.08, sill + high - 0.08)):
                            x0, x1 = L / 2 - w / 2 + i * w / n + 0.07, L / 2 - w / 2 + (i + 1) * w / n - 0.07
                            k.face([[x0, -0.02, z0], [x1, -0.02, z0], [x1, -0.02, z1], [x0, -0.02, z1]])
                continue
            with k.use("wall"):
                v, f = K._earcut(shapely.box(0, 0, L, h).difference(o))
                k.mesh(np.column_stack([v[:, 0], np.zeros(len(v)), v[:, 1]]), f, uv=v)
                c = np.asarray(orient(o).exterior.coords)
                for q, r in zip(c[:-1], c[1:]):
                    k.face([[q[0], 0, q[1]], [r[0], 0, r[1]], [r[0], deep, r[1]], [q[0], deep, q[1]]])
            joinery(k, o, deep, [(L / 2, 0.16)] if w > 1 else [], [(cross, 0.16)], 0.06)
            with k.use("trim"), k.at(L / 2):
                if w > 1:
                    moulding(k, rect(0, sill, w, high), [(o_ * 0.12 / 0.18, z) for o_, z in ARCHITRAVE[k.level]])
                k.box(w + (0.30 if w > 1 else 0.10), 0.10, 0.10, 0, -0.05, sill - 0.10, bottom=True)
                def field(m):                                      # below the window
                    if w > 1:
                        m.board(-0.75, 0.28, 0.75, 0.73, 0.022, hollow=0.035)
                        for s in (-1, 1):
                            m.cord([(s * x, z) for x, z in [(0.10, 0.42), (0.24, 0.40), (0.38, 0.41)] + arc(0.46, 0.505, 0.10, 250, 610, 16, 0.03)], 0.018, 0.034)
                            m.leaf(s * 0.18, 0.41, 90 - s * 50, 0.20, 0.09, 0.036); m.leaf(s * 0.60, 0.44, 90 - s * 45, 0.14, 0.07, 0.032)
                        m.flower(0, 0.51, 0.13, 6, 0.035)
                    else:
                        m.board(-0.22, 0.28, 0.22, 0.73, 0.022, hollow=0.035)
                ornament(k, -0.76 if w > 1 else -0.24, 0.27, 0.76 if w > 1 else 0.24, 0.74, field)
    with k.use("trim"):
        k.sweep([(o_ * 0.1, u * 0.18) for o_, u in STRING[k.level]], BAY, caps=False)
        ring = lambda by, z: [[x * (1 - by * 0.62), y * (1 - by), z] for x, y in BAY]
        t = np.linspace(0, math.pi / 2, 6)
        rows = [(0, 0), (0, -0.05), (0.07, -0.05), *zip(0.07 + 0.35 * (1 - np.cos(t)), -0.05 - 0.27 * np.sin(t)), (0.48, -0.32), *zip(0.48 + 0.44 * np.sin(t), -0.32 - 0.34 * (1 - np.cos(t)))] if k.level != 1 else [(0, 0), (0.92, -0.62)]
        for (b0, z0), (b1, z1) in zip(rows[1:], rows[:-1]):        # corbel
            lo, hi = ring(b0, z0), ring(b1, z1)
            for i in range(3):
                k.face([lo[i], lo[i + 1], hi[i + 1], hi[i]])
        lo, hi = [[*q, h] for q in BAY], ring(0.9, h + 0.42)       # roof
        for i in range(3):
            k.face([lo[i], lo[i + 1], hi[i + 1], hi[i]])
