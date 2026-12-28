"""Ground floors: gates, front doors, shop fronts, windows above a basement window, garage doors.  Sizes come from docs/facades.json (author_file "ground").

The player passes these at arm's length, so doors have real panels, grilles real bars and shutters real slats at level 0.

Shop signs: the boards are left clean.  Text from map data goes on these fields (metres in the frame of the piece; y is the face of the board):

    piece          x from .. to     z from .. to     y
    shop_arch      -0.95 .. 0.95    2.53 .. 2.81     -0.04
    shop_rect      -1.30 .. 1.30    3.41 .. 3.86     -0.14
    shop_wood      -1.03 .. 1.03    2.95 .. 3.30     -0.15
    shop_wide      -1.74 .. 1.74    3.36 .. 3.84     -0.18
    shop_shutter   -1.15 .. 1.15    3.60 .. 3.95     -0.10

Differences from docs/facades.json, with the reason:
    basement windows are second openings, because a sunk field needs a hole in the wall;
    shop_wide has its opening down to the pavement (sill 0 instead of 0.35, same top): the stone base stands in it, and the shop gets a door;
    shop_wood has brackets at both ends of its board, so the board is 2.18 m wide instead of 2.5 m;
    shop_shutter keeps the fifth slot of the relief for its sign; the shutter has the colour of the window frames, since iron is nearly black in the game;
    grd_arch keeps the fifth slot for the iron of its basement window;
    the roof of door_house slopes, and the gates have the intercom of ground_floor_things (gate_panel has it in its letter boxes).
"""
import math

import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from kit import kit as K
from modules.base import module

SIGNS = {                                                          # clean field of the board: x from, x to, z from, z to, y of its face
    "shop_arch": (-0.95, 0.95, 2.53, 2.81, -0.04), "shop_rect": (-1.30, 1.30, 3.41, 3.86, -0.14), "shop_wood": (-1.03, 1.03, 2.95, 3.30, -0.15),
    "shop_wide": (-1.74, 1.74, 3.36, 3.84, -0.18), "shop_shutter": (-1.15, 1.15, 3.60, 3.95, -0.10)}
GAP = 0.012                                                        # smallest step in depth between two surfaces: corners are rounded to 4 mm in the game
SINK = 0.03                                                        # how deep the fields of a door lie behind its face


def fine(k, much, little):
    """Number of segments: much for the relief picture, little for the near mesh."""
    return much if k.level == "relief" else little


# ---- faces.  Everything looks to the street; backs that nobody sees are left out ----
def strip(k, a, b):
    """Band between two lines of points [(x, y, z), ...]; b lies to the left of somebody who walks along a and is seen from the street."""
    a, b, n = np.asarray(a, float), np.asarray(b, float), len(a)
    i = np.arange(n - 1)
    k.mesh(np.concatenate([a, b]), np.concatenate([np.column_stack([i, i + 1, n + i + 1]), np.column_stack([i, n + i + 1, n + i])]))


def at_y(line, y):
    line = np.asarray(line, float)
    return np.column_stack([line[:, 0], np.full(len(line), y), line[:, 1]])


def front(k, shape, y):
    """Flat shape in x, z."""
    for p in K._parts(shape):
        v, f = K._earcut(p)
        k.mesh(at_y(v, y), f)


def rim(k, shape, y0, y1, outside=True):
    """The sides of a shape between its face y0 and y1 behind it; outside=False: only those of its holes."""
    for p in K._parts(shape):
        p = orient(p)
        for ring in ([p.exterior] if outside else []) + list(p.interiors):
            c = np.asarray(ring.coords)
            strip(k, at_y(c, y1), at_y(c, y0))


def jambs(k, x0, x1, z0, z1, y0, y1):
    """Left, right and upper side of a door opening, between the face of its frame y0 and the leaf at y1."""
    line = [(x0, z0), (x0, z1), (x1, z1), (x1, z0)]
    strip(k, at_y(line, y1), at_y(line, y0))


def slab(k, shape, y0, y1):
    """Shape in x, z with its sides."""
    front(k, shape, y0)
    rim(k, shape, y0, y1)


def block(k, x0, x1, z0, z1, y0, y1=0.0, sides="lrtb", face=True):
    """Box from its face y0 back to y1 (the wall).  sides: which of left, right, top and bottom are seen; face=False: only these."""
    v = [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]]
    q = [(0, 1, 2, 3)] * face + [{"l": (4, 0, 3, 7), "r": (1, 5, 6, 2), "t": (3, 2, 6, 7), "b": (4, 5, 1, 0)}[s] for s in sides]
    k.mesh(v, [t for a, b, c, d in q for t in ((a, b, c), (a, c, d))])


def box_ring(x0, x1, z0, z1, off=0.0):
    """Closed line around a rectangle, `off` metres outside of it, clockwise seen from the street (so that a band further out lies to its left)."""
    a, b, c, d = x0 - off, x1 + off, z0 - off, z1 + off
    return [(a, c), (a, d), (b, d), (b, c), (a, c)]


def moulding(k, line, profile, y=0.0):
    """Moulding along the lines line(distance) of an edge.  profile: [(distance from the edge, out), ...] going away from the edge; y: plane that it stands on."""
    for (da, oa), (db, ob) in zip(profile[:-1], profile[1:]):
        strip(k, at_y(line(da), y - oa), at_y(line(db), y - ob))


class Hole:
    """Opening whose head is straight (rise 0) or half an ellipse (a round arch if rise = w / 2), the two curves that the wall shader can cut."""
    def __init__(self, w, h, rise=0.0, x=0.0, z=0.0, n=12):
        self.w, self.h, self.rise, self.x, self.z, self.n = w, h, rise, x, z, n
        self.spring, self.top = z + h - rise, z + h
        self.poly = Polygon(self.line())

    def line(self, off=0.0, foot=None):
        """Its edge, `off` metres further out, from the left foot over the head to the right foot."""
        a, z = self.w / 2 + off, self.z if foot is None else foot
        if not self.rise:
            head = [(self.x - a, self.top + off), (self.x + a, self.top + off)]
        else:
            head = [(self.x + a * math.cos(t), self.spring + (self.rise + off) * math.sin(t)) for t in np.linspace(math.pi, 0, self.n + 1)]
        return [(self.x - a, z), *head, (self.x + a, z)]


# ---- stucco and stone ----
CORNICE = [(0, 0), (0.12, 0.05), (0.16, 0.2), (0.32, 0.36), (0.36, 0.44), (0.8, 0.48), (0.82, 0.68), (0.9, 0.78), (1, 0.9), (1, 1), (0, 1.07)]      # out, up
CORNICE_NEAR = [(0, 0), (0.14, 0.06), (0.32, 0.4), (0.8, 0.48), (0.82, 0.7), (1, 0.9), (1, 1), (0, 1.07)]
CORNICE_FAR = [(0, 0.1), (0.8, 0.5), (1, 1), (0, 1.07)]


def hood(k, w, z, h, out, x=0.0):
    """Cornice whose ends return to the wall; w: width with the overhang."""
    p, e, y = CORNICE_FAR if k.level == 1 else fine(k, CORNICE, CORNICE_NEAR), w / 2 - out, 0.01
    k.sweep([(a * out, b * h) for a, b in p], [(x - e, 0), (x - e, -y), (x + e, -y), (x + e, 0)], z=z, caps=False)


def side_shape(k, x, w, points):
    """A profile [(out, up), ...] from its lower end at the wall to its upper end at the wall, made w metres wide."""
    p = np.asarray(points, float)
    for a, b in zip(p[:-1], p[1:]):
        k.face([[x - w / 2, -a[0], a[1]], [x + w / 2, -a[0], a[1]], [x + w / 2, -b[0], b[1]], [x - w / 2, -b[0], b[1]]])
    k.face([[x + w / 2, -o, u] for o, u in p[::-1]])
    k.face([[x - w / 2, -o, u] for o, u in p])


def console(k, x, z0, z1, w, out, foot, cap=0.07):
    """Bracket: a bent front from `foot` at the bottom to `out` at the top, with a plate on it."""
    if k.level == 1:
        return side_shape(k, x, w, [(0, z0), (foot, z0), (out, z1 - cap), (out, z1), (0, z1)])
    t = np.linspace(0, 1, fine(k, 13, 5))
    curve = [(foot + (out * 0.92 - foot) * (0.5 - 0.5 * math.cos(math.pi * s)) + 0.012 * math.sin(2 * math.pi * s), z0 + 0.05 + (z1 - cap - z0 - 0.05) * s) for s in t]
    side_shape(k, x, w, [(0, z0), (foot * 0.75, z0), *curve, (0, z1 - cap)])
    block(k, x - w * 0.58, x + w * 0.58, z1 - cap, z1, -out)
    if k.level == "relief":                                        # leaf on its front: five ribs that spread upwards
        for i in (-2, -1, 0, 1, 2):
            s = np.linspace(0.05, 0.85, 8)
            path = [[x + i * w * (0.07 + 0.1 * q), -np.interp(q, t, [c[0] for c in curve]) - 0.004, np.interp(q, t, [c[1] for c in curve])] for q in s]
            k.tube(path, [w * 0.05 * math.sin(math.pi * (0.15 + 0.8 * q)) for q in s], 6)


def mask(k, x, z, h, y):
    """Small bearded head on a key stone, only for the relief."""
    s = h / 0.4
    with k.at(x, y, z, scale=s):
        k.blobs([(0, 0, 0.23, 0.085, 0.07, 0.11), (0, -0.065, 0.215, 0.02, 0.03, 0.045), (0, 0, 0.1, 0.075, 0.06, 0.09), (0, -0.01, 0.03, 0.04, 0.04, 0.06), (-0.085, 0.01, 0.24, 0.035, 0.05, 0.09), (0.085, 0.01, 0.24, 0.035, 0.05, 0.09),
                 (0, 0.01, 0.34, 0.1, 0.06, 0.05), (-0.035, -0.055, 0.265, 0.03, 0.02, 0.012), (0.035, -0.055, 0.265, 0.03, 0.02, 0.012), (0, -0.055, 0.165, 0.05, 0.02, 0.014)], 0.012, 0.3)


def pilaster(k, x, w, h, out, cap, base, foot="stone", pedestal=0.0):
    """Flat pillar with a moulded capital of height cap and a foot of height base; pedestal: height up to which it is thicker, with a small cornice there."""
    if k.level == 1:
        return block(k, x - w / 2, x + w / 2, 0, h, -out, sides="lrt")
    a, b = x - w / 2, x + w / 2
    block(k, a, b, base, h - cap, -out, sides="lr")
    e, f = 0.02, 0.02 if pedestal else 0.0                         # the pedestal is thicker than the shaft by e, the foot under it by another f
    with k.use(foot):
        block(k, a - e - f, b + e + f, 0, base, -out - e - f, sides="lrt")
    c = h - cap
    if pedestal:
        block(k, a - e, b + e, base, pedestal - 0.07, -out - e, sides="lr")
        block(k, a - 0.05, b + 0.05, pedestal - 0.07, pedestal, -out - 0.05)
        if k.level == "relief":
            moulding(k, lambda d: box_ring(a + 0.05, b - 0.05, base + 0.08, pedestal - 0.15, d), [(0, -0.01), (0.008, 0.008), (0.022, 0.008), (0.03, 0)], -out - e)
            block(k, a - 0.03, b + 0.03, pedestal, pedestal + 0.04, -out - 0.03)
        base = pedestal
    if k.level == "relief":
        block(k, a - 0.012, b + 0.012, base, base + 0.05, -out - 0.012)
        block(k, a - 0.01, b + 0.01, c - 0.1, c - 0.075, -out - 0.01)
        moulding(k, lambda d: box_ring(a + 0.07, b - 0.07, base + 0.16, c - 0.2, d), [(0, -0.012), (0.008, 0.012), (0.03, 0.012), (0.036, 0)], -out)            # frame of a sunk field
    if k.level == "relief":
        block(k, a - 0.01, b + 0.01, c, c + cap * 0.4, -out - 0.01, sides="lrb")
    block(k, a - 0.03, b + 0.03, c + fine(k, cap * 0.4, 0), c + cap * 0.72, -out - 0.03, sides="lrb")
    block(k, a - 0.055, b + 0.055, c + cap * 0.72, h, -out - 0.055)


def guard(k, x, r, h):
    """Guard stone that keeps cart wheels off the wall: a blunt cone, half in the wall."""
    with k.use("stone"):
        p = [(r, 0), (r * 0.9, h * 0.5), (r * 0.62, h * 0.85), (r * 0.3, h * 0.97), (0, h)]
        k.lathe(p if k.level == "relief" else p[:3] + p[4:], fine(k, 20, 5) if k.level != 1 else 4, x, 0, 0, a0=180, a1=360, crease=60)


# ---- iron ----
def ribbon(k, points, w, y):
    """Flat iron bent along a line in x, z."""
    p = np.asarray(points, float)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    n = np.column_stack([-t[:, 1], t[:, 0]]) * w / 2
    strip(k, at_y(p - n, y), at_y(p + n, y))


def scroll(x, z, r, start, turn, n, shrink=0.72):
    """Points of a spiral: from angle `start` (degrees) on the radius r, turning by `turn`, while the radius shrinks."""
    t = np.linspace(0, 1, n + 1)
    a, q = np.radians(start + turn * t), r * (1 - shrink * t)
    return np.column_stack([x + q * np.cos(a), z + q * np.sin(a)])


def bars(k, x0, x1, z0, z1, y, pitch, d=0.016, upright=True, thick=None):
    """Straight iron bars that fill a rectangle."""
    a, b = (x0, x1) if upright else (z0, z1)
    n = max(1, round((b - a) / pitch))
    for i in range(1, n):
        c = a + (b - a) * i / n
        q = (c - d / 2, c + d / 2, z0, z1) if upright else (x0, x1, c - d / 2, c + d / 2)
        block(k, *q, y, y + (thick or d), sides="lr" if upright else "tb")


def grating(k, hole, y, pitch, rails, d=0.016):
    """Upright bars before a window, as high as its opening is above each of them; rails: heights of the cross bars above the sill."""
    n, high = max(1, round(hole.w / pitch)), lambda x: hole.top if not hole.rise else hole.spring + hole.rise * math.sqrt(max(0.0, 1 - (2 * (abs(x - hole.x) + d) / hole.w) ** 2))
    with k.use("iron"):
        for i in range(1, n):
            x = hole.x + hole.w * (i / n - 0.5)
            block(k, x - d / 2, x + d / 2, hole.z, high(x) - 0.02, y, y + d, sides="lr" if k.level == "relief" else "")
        for z in rails:
            block(k, hole.x - hole.w / 2, hole.x + hole.w / 2, hole.z + z - 0.014, hole.z + z + 0.014, y - 0.006, y + 0.01, sides="tb" if k.level == "relief" else "")


def ironwork(k, x0, x1, z0, z1, y, bar=0.014):
    """Wrought iron in the field of a gate: five upright bars and two cross bars, before them a ring with scrolls around it; tall fields have scrolls at both ends as well."""
    x, w, h, n = (x0 + x1) / 2, x1 - x0, z1 - z0, fine(k, 16, 5)
    c, r, yf = (z0 + z1) / 2, w * 0.2, y - GAP                     # middle and radius of the ring, plane of everything that is bent
    edge = r + w * 0.33                                            # the cross bars run just beyond the scrolls
    with k.use("iron"):
        for q in (-0.36, -0.18, 0, 0.18, 0.36):
            block(k, x + q * w - bar / 2, x + q * w + bar / 2, z0, z1, y, y + bar, sides="lr" if k.level == "relief" else "")
        ribbon(k, scroll(x, c, r, 90, -360, 2 * n, 0), bar, yf)
        for sx in (-1, 1):
            for sz in (-1, 1):
                ribbon(k, scroll(x + sx * w * 0.13, c + sz * (r + w * 0.2), w * 0.115, 90 - 90 * sx + sz * sx * 60, sz * sx * 330, n), bar, yf)
                ribbon(k, scroll(x + sx * w * 0.37, c + sz * (r + w * 0.12), w * 0.1, 90 + 90 * sx, -sz * sx * 300, n), bar, yf)
                if h > 1.6 * w:                                    # pairs of scrolls that stand on the lower and hang from the upper edge
                    ribbon(k, scroll(x + sx * w * 0.2, z0 + w * 0.2 if sz < 0 else z1 - w * 0.2, w * 0.16, sz * 90, sx * sz * 300, n), bar, yf)
        for sz in (-1, 1):
            block(k, x0, x1, c + sz * edge - bar / 2, c + sz * edge + bar / 2, y - 0.004, y + bar, sides="tb" if k.level == "relief" else "")


# ---- wood and glass ----
BEAD = [(-0.012, 0.0), (0.0, 0.014), (0.02, 0.014), (0.032, 0.0)]                      # moulding around a field of a door, only in the relief


def leaf(k, x0, x1, z0, z1, y, fields, mat="wood"):
    """Door leaf with its face at y.  fields: [(x0, x1, z0, z1, kind), ...], SINK deeper than the face.  kind: raised (field with sloping edges), diamond (flat pyramid),
    flat, glass (4 cm behind the face); the tip of a diamond stands 2.5 cm out."""
    body = shapely.box(x0, z0, x1, z1)
    for a, b, c, d, _ in fields:
        body = body.difference(shapely.box(a, c, b, d))
    with k.use(mat):
        front(k, body, y)
        for a, b, c, d, kind in fields:
            deep = SINK if kind != "glass" else (y + 0.04) - y
            strip(k, at_y(box_ring(a, b, c, d), y + deep), at_y(box_ring(a, b, c, d), y))
            if k.level == "relief":
                moulding(k, lambda q: box_ring(a, b, c, d, q), BEAD, y)
            if kind == "glass":
                with k.use("glass"):
                    front(k, shapely.box(a, c, b, d), y + deep)
                continue
            front(k, shapely.box(a, c, b, d), y + SINK)
            if kind != "flat":
                e, slope = 0.025, 0.045                            # groove around the field, width of its sloping edge
                if kind == "diamond":                              # slopes meet in the middle; a hair less, so that they do not cross
                    slope = (min(b - a, d - c) / 2 - e) * 0.999
                raised(k, a + e, b - e, c + e, d - e, y + SINK, y + (-0.025 if kind == "diamond" else 0.008), slope)


def raised(k, x0, x1, z0, z1, y0, y1, s):
    """Field that rises from the plane y0 to y1 with edges that slope over s metres."""
    strip(k, at_y(box_ring(x0, x1, z0, z1, -s), y1), at_y(box_ring(x0, x1, z0, z1), y0))
    if min(x1 - x0, z1 - z0) - 2 * s > 0.01:
        front(k, shapely.box(x0 + s, z0 + s, x1 - s, z1 - s), y1)


def frames(k, hole, panes, y, mat="frame", t=0.045, door=None):
    """Joinery in one plane: everything of the hole that is not one of the panes [(x0, x1, z0, z1), ...] is frame, with glass t behind it.
    door: rectangle (x0, x1, z0, z1) that is left out for a leaf 2 cm behind the frame."""
    glass = shapely.union_all([shapely.box(a, c, b, d) for a, b, c, d in panes]).intersection(hole)
    with k.use(mat):
        wood = hole.difference(glass)
        if door:
            wood = wood.difference(shapely.box(door[0], door[2] - 1, door[1], door[3]))
            jambs(k, *door, y, y + 0.02)
        front(k, wood, y)
        rim(k, wood, y, y + t, outside=False)
    with k.use("glass"):
        front(k, glass, y + t)


def casement(k, h, depth, transom, wings=2, frame=0.06, post=0.12, rail=0.16, lights=2, mat="frame"):
    """Old window: a box frame in the wall, below a fixed cross bar (transom: its height as a share of the opening, 0 = none) the wings, above it the top lights."""
    x0, x1, z0, z1 = h.x - h.w / 2, h.x + h.w / 2, h.z, h.top
    p, zt = h.poly, h.z + h.h * transom if transom else h.top
    leaf_w = 0.05                                                  # frame of a wing
    with k.use(mat):                                               # box frame, 2 cm in front of the wings
        ring = p.difference(p.buffer(-frame, join_style="mitre"))
        front(k, ring, depth)
        rim(k, ring, depth, depth + 0.02, outside=False)
        if transom:
            block(k, x0 + frame, x1 - frame, zt - rail / 2, zt + rail / 2, depth - 0.02, depth + 0.02, sides="tb")
            block(k, x0 + 0.01, x1 - 0.01, zt + rail * 0.12, zt + rail * 0.36, depth - 0.05, depth - 0.02, sides="tb" if k.level == 0 else "lrtb")      # drip moulding
    inner = p.buffer(-frame, join_style="mitre")
    panes, ix0, ix1 = [], x0 + frame, x1 - frame
    top = zt - rail / 2 if transom else z1 - frame
    for i in range(wings):
        a, b = ix0 + (ix1 - ix0) * i / wings, ix0 + (ix1 - ix0) * (i + 1) / wings
        panes.append((a + (leaf_w if i == 0 else post / 2), b - (leaf_w if i == wings - 1 else post / 2), z0 + frame + leaf_w, top - leaf_w))
    if transom:
        for i in range(lights):
            a, b = ix0 + (ix1 - ix0) * i / lights, ix0 + (ix1 - ix0) * (i + 1) / lights
            panes.append((a + (leaf_w if i == 0 else post * 0.35), b - (leaf_w if i == lights - 1 else post * 0.35), zt + rail / 2 + leaf_w * 0.6, z1 + 1))
    glass_in = p.buffer(-frame - leaf_w, join_style="mitre") if h.rise else inner
    y = depth + 0.02
    g = shapely.union_all([shapely.box(a, c, b, d) for a, b, c, d in panes]).intersection(glass_in if h.rise else shapely.box(ix0, z0, ix1, z1 - frame - leaf_w))
    with k.use(mat):
        wood = inner.difference(g)
        front(k, wood, y)
        rim(k, wood, y, y + 0.03, outside=False)
        for i in range(1, wings):                                  # cover strip where two wings meet
            x = ix0 + (ix1 - ix0) * i / wings
            block(k, x - 0.022, x + 0.022, z0 + frame, top, y - 0.02, y, sides="lr")
    with k.use("glass"):
        front(k, g, y + 0.03)


def curve(points, n):
    """Smooth line through the points, n steps between two of them."""
    p = np.asarray(points, float)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(q[:-3], q[1:-2], q[2:-1], q[3:])]
    return np.concatenate([*out, p[-1:]])


def ridged_boards(k, room, mid, side, step, y, high):
    """Boards at 45 degrees, falling away from the line x = mid to one side, each with a ridge along its middle; cut by the shape `room`."""
    c = math.sqrt(0.5)
    half, n = step * c / 2, np.array([side * c, c])                # half the width of a board, direction across it
    x0, z0, x1, z1 = room.bounds
    for i in range(math.ceil((z1 - z0 + abs(x1 - x0)) / step) + 1):
        along = np.array([side * c, -c])
        o = np.array([mid, z0 + i * step]) - along * step
        u = along * (step + 3 * (x1 - x0))
        for sgn in (-1, 1):
            q = Polygon([o, o + u, o + u + n * half * sgn, o + n * half * sgn]).intersection(room)
            for p in K._parts(q):
                v, f = K._earcut(p)
                k.mesh(np.column_stack([v[:, 0], y - high * (1 - np.abs((v - o) @ n) / half), v[:, 1]]), f)


def cladding(k, shape, y, xs=(), zs=(), joint=0.018):
    """Slabs of stone; the joints at xs and zs are only in the relief, a little wider than in reality, since a pixel of that picture is 14 mm."""
    front(k, shape, y + (0.014 if k.level == "relief" else 0))
    if k.level == "relief":
        x0, z0, x1, z1 = shape.bounds
        lines = [shapely.box(x - joint / 2, z0, x + joint / 2, z1) for x in xs] + [shapely.box(x0, z - joint / 2, x1, z + joint / 2) for z in zs]
        front(k, shape.difference(shapely.union_all(lines)), y)


def handle(k, x, z, y, h=0.26):
    """Lock plate with a lever, or a bar to pull."""
    with k.use("iron"):
        block(k, x - 0.022, x + 0.022, z - h / 2, z + h / 2, y - 0.012, y)
        block(k, x - 0.012, x + 0.09, z + 0.01, z + 0.035, y - 0.06, y - 0.035, sides="lrtb")


def pull(k, x, z0, z1, y, r=0.016):
    """Long upright bar on two holders, 5 cm before the plane y."""
    with k.use("iron"):
        block(k, x - r, x + r, z0, z1, y - 0.05, y - 0.02)
        for z in (z0 + 0.05, z1 - 0.08):
            block(k, x - r, x + r, z, z + 0.03, y - 0.02, y + 0.02, sides="tb")


def intercom(k, x, y=0.0, sides="lrt", w=0.16):
    """Plate with a loudspeaker and bells beside a gate, on the plane y; size and height from ground_floor_things in docs/facades.json, a little narrower.
    It has to end 9 cm before the edge of the cell: in a wider field the shader repeats the last columns of the relief, seen as a pale patch beside the plate."""
    a, bell = w / 2, w / 2 - 0.02                                  # the bells stand in two columns, 1 cm apart
    with k.use("stone"):                                           # grey, like the steel plate
        block(k, x - a, x + a, 1.4, 1.75, y - 0.03, y, sides=sides)
        if k.level == "relief":
            for i in range(4):
                block(k, x - bell, x + bell, 1.655 + 0.018 * i, 1.665 + 0.018 * i, y - 0.036, y - 0.03)
            for q in (x - bell, x + 0.005):
                for j in range(5):
                    block(k, q, q + bell - 0.005, 1.42 + 0.042 * j, 1.45 + 0.042 * j, y - 0.038, y - 0.03)


UNDER = 0.03                                                       # so far a floor goes on under a leaf, which stands 2 cm behind its frame: no light below the door


def threshold(k, x0, x1, y1, h=0.06, out=0.03):
    """Low stone step in an opening, from `out` before the wall to the plane y1 of the door frame."""
    with k.use("stone"):
        block(k, x0, x1, 0, h, -out, y1 + UNDER, sides="t")


def board(k, name, x0, x1, z0, z1, edge="iron", sides="lrtb", lip=0.012):
    """Board for the name of a shop with a thin edge around the clean field SIGNS[name].  Without the sides l and r it is a band that goes on in the next cell: the game moves
    everything on the edge of a cell to the edge of the real field, so an upright edge there would become as broad as the difference."""
    y = SIGNS[name][4]
    with k.use("sign"):
        block(k, x0, x1, z0, z1, y, sides=sides)
    if k.level != 1 and edge:
        a, b, c, d = SIGNS[name][:4]
        if "l" not in sides:
            a, b = x0, x1
        with k.use(edge):
            frame = shapely.box(x0, z0, x1, z1).difference(shapely.box(a, c, b, d))
            front(k, frame, y - lip)
            rim(k, frame, y - lip, y, outside=k.level == "relief" or "l" not in sides)


def vent(k, x, z, w, h, y=0.0, n=5):
    """Small grating of sloping plates in a frame, its middle at x, z on the plane y."""
    x0, x1, z0, z1, e, d = x - w / 2, x + w / 2, z - h / 2, z + h / 2, 0.018, (h - 0.036) / n
    front(k, shapely.box(x0, z0, x1, z1).difference(shapely.box(x0 + e, z0 + e, x1 - e, z1 - e)), y - 0.016)
    rim(k, shapely.box(x0, z0, x1, z1), y - 0.016, y)
    for i in range(n):
        a = z0 + e + d * i
        strip(k, [(x0 + e, y - 0.014, a), (x1 - e, y - 0.014, a)], [(x0 + e, y - 0.002, a + d), (x1 - e, y - 0.002, a + d)])


def basement(k, w, h, z, depth=0.2, style="bars", mat="trim", on=0.0):
    """Basement window in the plinth: a frame, bars, darkness.  on: thickness of the cladding around it."""
    b = Hole(w, h, z=z)
    k.opening(b.poly, depth)
    if k.level == 1:
        return
    with k.use(mat):
        moulding(k, lambda d: box_ring(-w / 2, w / 2, z, z + h, d), [(0, 0), (0, on + 0.02), (0.06, on + 0.02), (0.07, on)])
    with k.use("iron"):
        front(k, b.poly, depth)
        y, f = 0.025, 0.025
        ring = b.poly.difference(b.poly.buffer(-f, join_style="mitre"))
        front(k, ring, y); rim(k, ring, y, y + 0.02, outside=False)
        if style == "bars":
            bars(k, -w / 2 + f, w / 2 - f, z + f, z + h - f, y, 0.085, 0.014)
            c = fine(k, 24, 12)
            ribbon(k, scroll(0, z + h / 2, h * 0.2, 90, -360, c, 0), 0.016, y - 0.012)
            for s in (-1, 1):
                block(k, min(s * h * 0.2, s * (w / 2 - f)), max(s * h * 0.2, s * (w / 2 - f)), z + h / 2 - 0.008, z + h / 2 + 0.008, y - 0.012, y, sides="tb")
        elif style == "louvres":
            n = 6
            for i in range(n):
                a, d = z + f + (h - 2 * f) * i / n, (h - 2 * f) / n
                strip(k, [(-w / 2 + f, y - 0.004, a), (w / 2 - f, y - 0.004, a)], [(-w / 2 + f, y + 0.03, a + d), (w / 2 - f, y + 0.03, a + d)])
        else:
            bars(k, -w / 2 + f, w / 2 - f, z + f, z + h - f, y, 0.12, 0.016, upright=False)


# ==== gates ====
@module("blank", cell=(2.8, 4.4), role="blind", tags=("all",))
def _(k):
    """Plain wall."""


@module("gate_arch", cell=(3.2, 5.2), role="gate", special="wood", slots={"iron": "special"}, tags=("eclectic", "palace", "gate"))
def _(k):
    g, depth = Hole(2.05, 4.15, 1.025, n=fine(k, 40, 12)), 0.35
    k.opening(g.poly, depth)
    with k.use("trim"):
        hood(k, 3.1, 4.72, 0.3, 0.34)
        console(k, 0, 3.92, 4.54 if k.level == 1 else 4.72, 0.34, 0.24, 0.12)
        for s in k.mirrored("x"):
            pilaster(k, 1.36, 0.34, 3.15, 0.14, 0.24, 0.35, pedestal=1.0)
    for s in k.mirrored("x"):
        guard(k, 1.03, 0.17, 0.42)
    if k.level == 1:
        return
    with k.use("trim"):
        prof = fine(k, [(0, 0), (0, 0.045), (0.05, 0.05), (0.055, 0.065), (0.12, 0.07), (0.13, 0.085), (0.17, 0.09), (0.21, 0.075), (0.24, 0)], [(0, 0), (0, 0.05), (0.13, 0.085), (0.2, 0.085), (0.24, 0)])
        moulding(k, g.line, prof)
        if k.level == "relief":
            for i in range(17):                                    # dentils under the cornice
                block(k, -1.2 + 0.15 * i - 0.04, -1.2 + 0.15 * i + 0.04, 4.74, 4.81, -0.09)
            for s in k.mirrored("x"):                              # rosettes in the corners beside the arch
                with k.at(1.17, 0, 4.3):
                    disc(k, 0.17)
            mask(k, 0, 4.08, 0.5, -0.2)
    zt = 2.82                                                      # cross bar between the doors and the fanlight
    threshold(k, -1.025, 1.025, depth, 0.08)
    with k.use("wood"):
        block(k, -1.025, 1.025, zt - 0.14, zt + 0.1, depth - 0.04, depth + 0.02, sides="tb")
        block(k, -1.02, 1.02, zt + 0.02, zt + 0.12, depth - 0.1, depth - 0.02, sides="tb")
        if k.level == "relief":
            for i in range(19):
                block(k, -0.9 + 0.1 * i - 0.025, -0.9 + 0.1 * i + 0.025, zt - 0.03, zt + 0.02, depth - 0.075, depth)
    light = g.poly.intersection(shapely.box(-2, zt + 0.1, 2, 9))
    ring = light.buffer(-0.09, join_style="mitre")
    spokes = shapely.union_all([shapely.LineString([(0, zt), (3 * math.cos(a), zt + 3 * math.sin(a))]).buffer(0.022) for a in np.radians([36, 72, 108, 144])] + [shapely.Point(0, zt + 0.1).buffer(0.2, quad_segs=fine(k, 8, 3))])
    glass = ring.difference(spokes)
    with k.use("wood"):
        front(k, light.difference(glass), depth)
    with k.use("glass"):
        front(k, light, depth + 0.03)                              # one sheet behind all bars
    with k.use("iron"):
        for a in (54, 90, 126):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            ribbon(k, scroll(0.62 * c, zt + 0.1 + 0.62 * s, 0.13, a, 360, fine(k, 20, 6), 0.0), 0.014, depth - 0.01)
    # the two leaves: diamond below, glass behind iron in the middle, a small field on top
    for s in k.mirrored("x"):
        a, b = 0.11, 0.87
        leaf(k, 0.0, 1.025, 0.08, zt - 0.14, depth, [(a + 0.02, b, 0.32, 0.98, "diamond"), (a + 0.02, b, 1.18, 2.12, "glass"), (a + 0.02, b, 2.28, 2.56, "raised")])
        ironwork(k, a + 0.02, b, 1.18, 2.12, depth + 0.012)
        if k.level == "relief":
            with k.use("wood"):
                block(k, a - 0.02, b + 0.04, 2.16, 2.2, depth - 0.04, depth); block(k, a - 0.02, b + 0.04, 1.06, 1.12, depth - 0.03, depth); block(k, 0.0, 1.0, 0.08, 0.24, depth - 0.02, depth)
    with k.use("wood"):                                            # cover strip where the leaves meet, with a foot and a little capital
        block(k, -0.04, 0.04, 0.08, zt - 0.14, depth - 0.035, depth, sides="lr")
        block(k, -0.06, 0.06, zt - 0.26, zt - 0.14, depth - 0.06, depth, sides="lrb"); block(k, -0.055, 0.055, 1.05, 1.15, depth - 0.055, depth)
    handle(k, 0.1, 1.12, depth)
    intercom(k, 1.36, -0.14, sides="lr")


def disc(k, r):
    """Round frame with a flower, for the relief."""
    moulding(k, lambda d: [(p[0], p[1]) for p in scroll(0, 0, r * 0.7 + d, 90, -360, 28, 0)], [(0, 0), (0.01, 0.03), (0.035, 0.035), (0.05, 0)])
    for a in range(0, 360, 60):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.sphere(r * 0.2, c * r * 0.34, 0.0, s * r * 0.34, 10)
    k.sphere(r * 0.16, 0, -0.015, 0, 10)


@module("gate_rect", cell=(2.9, 5.0), role="gate", special="wood", slots={"iron": "special"}, tags=("eclectic", "secession", "socreal", "gate"))
def _(k):
    g, depth, zt = Hole(1.9, 4.0), 0.3, 3.0
    k.opening(g.poly, depth)
    with k.use("trim"):
        hood(k, 2.8, 4.46, 0.24, 0.3)
        for s in k.mirrored("x"):
            console(k, 1.12, 4.0, 4.46, 0.24, 0.24, 0.08)
    if k.level == 1:
        return
    with k.use("trim"):
        prof = fine(k, [(0, 0), (0, 0.04), (0.06, 0.045), (0.065, 0.06), (0.14, 0.065), (0.15, 0.08), (0.2, 0.08), (0.23, 0.065), (0.26, 0)], [(0, 0), (0, 0.04), (0.065, 0.055), (0.15, 0.08), (0.22, 0.07), (0.26, 0)])
        moulding(k, g.line, prof)
        if k.level == "relief":
            moulding(k, lambda d: box_ring(-0.85, 0.85, 4.31, 4.4, d), [(0, 0), (0.01, 0.015), (0.02, 0.015), (0.03, 0)])
            for i in range(13):
                block(k, -1.05 + 0.175 * i - 0.045, -1.05 + 0.175 * i + 0.045, 4.48, 4.54, -0.07)
    with k.use("stone"):                                           # foot of the frame
        for s in k.mirrored("x"):
            block(k, 0.94, 1.23, 0, 0.38, -0.1, sides="lrt")
    threshold(k, -0.95, 0.95, depth, 0.08)
    with k.use("wood"):
        block(k, -0.95, 0.95, zt - 0.1, zt + 0.08, depth - 0.03, depth + 0.02, sides="tb")
        block(k, -0.95, 0.95, zt + 0.02, zt + 0.1, depth - 0.08, depth - 0.02, sides="tb")
    top = shapely.box(-0.95, zt + 0.08, 0.95, 4.0)
    frames(k, top, [(-0.84, -0.05, zt + 0.17, 3.9), (0.05, 0.84, zt + 0.17, 3.9)], depth, "wood")
    with k.use("iron"):
        for s in k.mirrored("x"):
            x, z = 0.445, (zt + 0.17 + 3.9) / 2
            ribbon(k, scroll(x, z, 0.2, 90, -360, fine(k, 28, 12), 0), 0.014, depth - 0.005)
            for q in (-1, 1):
                ribbon(k, scroll(x + q * 0.29, z, 0.1, 90 - 90 * q, 360, fine(k, 18, 8), 0.0), 0.014, depth - 0.005)
    for s in k.mirrored("x"):
        leaf(k, 0.0, 0.95, 0.08, zt - 0.1, depth, [(0.11, 0.83, 0.3, 0.92, "raised"), (0.11, 0.83, 1.12, 2.74, "glass")])
        ironwork(k, 0.11, 0.83, 1.12, 2.74, depth + 0.012)
        if k.level == "relief":
            with k.use("wood"):
                block(k, 0.0, 0.93, 0.08, 0.22, depth - 0.02, depth); block(k, 0.06, 0.88, 0.99, 1.05, depth - 0.03, depth)
    with k.use("wood"):
        block(k, -0.035, 0.035, 0.08, zt - 0.1, depth - 0.03, depth, sides="lr"); block(k, -0.055, 0.055, zt - 0.22, zt - 0.1, depth - 0.05, depth, sides="lrb")
    handle(k, 0.085, 1.1, depth)
    intercom(k, 1.29, w=0.11)


@module("gate_baroque", cell=(3.4, 3.9), role="gate", special="wood", slots={"iron": "special"}, tags=("baroque", "gate"))
def _(k):
    g, depth = Hole(2.45, 3.1, 0.45, n=fine(k, 40, 14)), 0.2
    k.opening(g.poly, depth)
    for s in k.mirrored("x"):
        guard(k, 1.4, 0.23, 0.6)
    with k.use("stone"):
        console(k, 0, 2.98, 3.44, 0.34, 0.12, 0.08)
    if k.level == 1:
        return
    with k.use("stone"):
        moulding(k, g.line, fine(k, [(0, 0), (0.0, 0.045), (0.012, 0.06), (0.265, 0.06), (0.28, 0.045), (0.28, 0)], [(0, 0), (0, 0.06), (0.28, 0.06), (0.28, 0)]))
        for s in k.mirrored("x"):                                  # impost where the arch begins
            block(k, 1.215, 1.55, g.spring - 0.1, g.spring + 0.02, -0.1)
    threshold(k, -1.225, 1.225, depth, 0.05)
    leaves = g.poly.intersection(shapely.box(-2, 0.05, 2, 9))
    with k.use("wood"):                                            # frame of both leaves, between it boards in a pattern of arrows
        for s in k.mirrored("x"):
            frame = shapely.union_all([shapely.box(0, 0.05, 1.3, 0.36), shapely.box(0, 0.05, 0.1, 4), shapely.box(1.12, 0.05, 1.3, 4), shapely.box(0, 1.62, 1.3, 1.78), leaves.difference(leaves.buffer(-0.1))])
            frame = frame.intersection(leaves).intersection(shapely.box(0, 0, 2, 4))
            front(k, frame, depth - 0.02)
            rim(k, frame, depth - 0.02, depth + 0.012, outside=False)
            for lo, hi in ((0.36, 1.62), (1.78, 3.1)):
                room = shapely.box(0.1, lo, 1.12, hi).intersection(leaves.buffer(-0.1))
                for side in (-1, 1):
                    ridged_boards(k, room.intersection(shapely.box(0.1, lo, 0.61, hi) if side < 0 else shapely.box(0.61, lo, 1.12, hi)), 0.61, side, 0.19, depth + 0.012, 0.028)
    with k.use("wood"):                                            # small door in the right leaf: strips around it
        for a, b, c, d, sides in ((0.07, 0.115, 0.2, 1.72, "lr"), (1.105, 1.15, 0.2, 1.72, "lr"), (0.115, 1.105, 0.2, 0.245, "tb"), (0.115, 1.105, 1.675, 1.72, "tb")):
            block(k, a, b, c, d, depth - 0.035, depth - 0.02, sides=sides)
    with k.use("iron"):                                            # strip where the leaves meet, hinges
        block(k, -0.02, 0.02, 0.05, g.top - 0.02, depth - 0.045, depth - 0.02, sides="lr")
        for z in (0.5, 2.05):
            for s in k.mirrored("x"):
                block(k, 0.55, 1.2, z - 0.03, z + 0.03, depth - 0.045, depth - 0.02, sides="ltb")
    handle(k, 0.2, 1.15, depth - 0.02)
    intercom(k, 1.555, w=0.11)


WHIPLASH = [                                                        # lines of Art Nouveau ironwork in a field one wide and one high, each with its width
    ([(0.5, 0.0), (0.49, 0.22), (0.36, 0.45), (0.2, 0.64), (0.13, 0.82), (0.25, 0.95), (0.42, 0.9), (0.44, 0.77), (0.33, 0.73)], 1.3),
    ([(0.5, 0.0), (0.53, 0.25), (0.66, 0.46), (0.84, 0.62), (0.9, 0.78), (0.8, 0.88), (0.67, 0.82), (0.7, 0.7)], 1.3),
    ([(0.49, 0.18), (0.6, 0.38), (0.55, 0.6), (0.48, 0.74), (0.58, 0.95)], 1.0),
    ([(0.0, 0.3), (0.2, 0.3), (0.4, 0.17), (0.5, 0.05), (0.62, 0.17), (0.8, 0.3), (1.0, 0.3)], 1.0),
    ([(0.0, 0.12), (0.22, 0.16), (0.42, 0.05), (0.5, 0.02), (0.58, 0.05), (0.78, 0.16), (1.0, 0.12)], 1.0)]


def blossom(k, x, z, r, y=0.0, petals=7):
    """Open flower that looks to the street."""
    if k.level != "relief":
        return slab(k, shapely.Point(x, z).buffer(r, quad_segs=2), y - 0.04, 0)              # flat: the shader puts the petals of the relief on it
    for i in range(petals):
        a = math.radians(90 + 360 * i / petals)
        with k.at(x + 0.58 * r * math.cos(a), y, z + 0.58 * r * math.sin(a), roll=math.degrees(a)):
            k.lathe([(0, -r * 0.22), (r * 0.42 * 0.5, -r * 0.18), (r * 0.42, 0), (r * 0.42 * 0.5, r * 0.18), (0, r * 0.22)], 14, crease=80)
    k.sphere(r * 0.26, x, y - r * 0.18, z, 12)


@module("gate_secession", cell=(3.4, 4.8), role="gate", special="wood", slots={"iron": "special"}, tags=("secession", "gate"))
def _(k):
    g, depth, zt = Hole(2.0, 3.6, 1.0, n=fine(k, 40, 14)), 0.3, 2.45
    k.opening(g.poly, depth)
    if k.level == 1:                                               # nothing stands out more than 10 cm
        return
    with k.use("trim"):                                            # broad ring: a hollow band with a rounded edge on both sides
        moulding(k, g.line, fine(k, [(0, 0), (0, 0.05), (0.02, 0.08), (0.05, 0.09), (0.08, 0.075), (0.1, 0.045), (0.4, 0.045), (0.42, 0.075), (0.45, 0.1), (0.48, 0.09), (0.5, 0.05), (0.5, 0)],
                                [(0, 0), (0, 0.075), (0.1, 0.045), (0.4, 0.045), (0.45, 0.1), (0.5, 0)]))
        n = fine(k, 17, 9)
        for i in range(n):                                         # leaves or tiles in the band
            a = math.pi * (i + 0.5) / n
            c, s = math.cos(a), math.sin(a)
            with k.at(1.25 * c, -0.045, g.spring + 1.25 * s, roll=math.degrees(a) - 90):
                w, h = 1.25 * math.pi / n * 0.4, 0.1
                q = [(-w, 0), (0, -h), (w, 0), (0, h)] if k.level != "relief" else [(w * math.cos(t), h * math.sin(t)) for t in np.linspace(-math.pi, math.pi, 21)[:-1]]
                for u, v in zip(q, q[1:] + q[:1]):
                    k.face([[u[0], 0, u[1]], [v[0], 0, v[1]], [0, -0.035, 0]])
        for s in k.mirrored("x"):                                  # flowers with stems and leaves beside the head
            for x, z, r in ((1.36, 3.62, 0.15), (1.5, 3.32, 0.11), (1.2, 3.86, 0.11)):
                blossom(k, x, z, r, -0.05)
            for pts in ([(1.36, 3.5), (1.42, 3.2), (1.48, 2.9), (1.45, 2.5)], [(1.5, 3.24), (1.53, 3.0), (1.5, 2.75)]):
                p = curve(pts, fine(k, 8, 2))
                if k.level == "relief":
                    k.tube([(x, -0.05, z) for x, z in p], 0.016, 8)
                else:
                    ribbon(k, p, 0.035, -0.06)
            for x, z, a in ((1.5, 2.72, 70), (1.41, 2.95, 115), (1.53, 3.05, 65)):
                with k.at(x, -0.02, z, roll=a):
                    q = [(0, 0), (0.08, -0.045), (0.24, 0), (0.08, 0.045)]
                    for u, v in zip(q, q[1:] + q[:1]):
                        k.face([[u[0], 0, u[1]], [v[0], 0, v[1]], [0.1, -0.05, 0]])
    threshold(k, -1.0, 1.0, depth, 0.08)
    light = g.poly.intersection(shapely.box(-2, zt, 2, 9))         # fanlight with bent bars
    lines = [curve(q, fine(k, 6, 3)) for q in ([(0.0, zt), (0.12, 2.9), (0.4, 3.2), (0.62, 3.6)], [(0.0, zt), (0.35, 2.7), (0.75, 2.8), (1.1, 3.1)], [(0.0, 3.05), (0.0, 3.7)], [(0.0, 3.05), (0.2, 3.02), (0.33, 2.9), (0.42, 2.67), (0.45, zt)])]
    wood = shapely.union_all([light.difference(light.buffer(-0.075, join_style="mitre"))] + [shapely.LineString([(s * x, z) for x, z in q]).buffer(0.019, cap_style="flat", quad_segs=fine(k, 4, 1)) for q in lines for s in (-1, 1)]).intersection(light)
    with k.use("wood"):
        front(k, wood.simplify(0.0 if k.level == "relief" else 0.004), depth)
        block(k, -1.0, 1.0, zt - 0.1, zt + 0.06, depth - 0.05, depth + 0.02, sides="tb")
    with k.use("glass"):
        front(k, light, depth + 0.03)
    for s in k.mirrored("x"):                                      # leaves with a tall pane behind bent iron
        x0, x1, z0, z1 = 0.13, 0.87, 0.78, zt - 0.2
        leaf(k, 0.0, 1.0, 0.08, zt - 0.1, depth, [(x0, x1, z0, z1, "glass"), (x0, x1, 0.24, 0.66, "raised")])
        with k.use("iron"):
            for q, w in WHIPLASH:
                ribbon(k, [(x0 + (x1 - x0) * (1 - u), z0 + (z1 - z0) * v) for u, v in curve(q, fine(k, 6, 2 if w > 1 else 1))], 0.016 * w, depth + 0.01)
    with k.use("wood"):
        block(k, -0.035, 0.035, 0.08, zt - 0.1, depth - 0.03, depth, sides="lr")
    handle(k, 0.085, 1.1, depth, 0.32)
    intercom(k, 1.555, w=0.11)


@module("gate_modern", cell=(3.8, 4.5), role="gate", special="wood", slots={"iron": "special"}, tags=("modern30", "socreal", "slab60", "gate"))
def _(k):
    g, depth, zt = Hole(2.7, 3.3), 0.45, 2.57
    k.opening(g.poly, depth, "stone")
    r, n = 0.25, fine(k, 10, 4)                                    # round corners of the canopy
    edge = [(-1.7, 0.0), *[(-1.7 + r - r * math.cos(t), -0.7 + r - r * math.sin(t)) for t in np.linspace(0, math.pi / 2, n + 1)],
            *[(1.7 - r + r * math.sin(t), -0.7 + r - r * math.cos(t)) for t in np.linspace(0, math.pi / 2, n + 1)], (1.7, 0.0)]
    with k.use("trim"):
        if k.level == 1:
            return block(k, -1.7, 1.7, 3.45, 3.59, -0.7)
        flat = lambda z: [[x, y, z] for x, y in edge]
        strip(k, flat(3.45), flat(3.59)); k.face(flat(3.59)); k.face(flat(3.45)[::-1])
        if k.level == "relief":                                    # two grooves along its edge
            for z in (3.485, 3.54):
                block(k, -1.45, 1.45, z, z + 0.015, -0.712, -0.7)
        k.lathe([(0.11, 3.45), (0.11, 3.41), (0, 3.39)][::-1], fine(k, 20, 8), 0, -0.36, 0)                # lamp under it
    with k.use("stone"):                                           # slabs of limestone around
        outer = Polygon(g.line(0.3))
        cladding(k, outer.difference(g.poly), -0.04, (-0.45, 0.45), (0.9, 1.8, 2.7))
        rim(k, outer.difference(g.poly), -0.04, 0)
    threshold(k, -1.35, 1.35, depth, 0.05, 0.0)
    xs, m = [-1.35, -0.72, 0.0, 0.72, 1.35], 0.035
    panes = []
    for i, (a, b) in enumerate(zip(xs[:-1], xs[1:])):
        panes.append((a + (0.06 if i == 0 else m), b - (0.06 if i == 3 else m), zt + 0.06, 3.3 - 0.06))
    for i in (0, 3):
        a, b = xs[i], xs[i + 1]
        panes.append((a + (0.06 if i == 0 else m), b - (0.06 if i == 3 else m), 0.45, zt - 0.05))
    frames(k, shapely.box(-1.35, 0.05, 1.35, 3.3), panes, depth, "wood", door=(-0.72 + m, 0.72 - m, 0.05, zt - 0.05))
    for s in k.mirrored("x"):
        leaf(k, 0, 0.72 - m, 0.05, zt - 0.05, depth + 0.02, [(0.085, 0.6, 0.32, 2.44, "glass")])
        with k.use("wood"):                                        # kick plate
            block(k, 0.03, 0.655, 0.09, 0.28, depth + 0.012, depth + 0.02, sides="t")
        pull(k, 0.0475, 0.85, 1.65, depth, 0.0175)
        with k.use("iron"):                                        # thin bars before the glass
            bars(k, 0.085, 0.6, 0.32, 2.44, depth + 0.02, 0.074, 0.012)
            for z in (0.75, 2.01):
                block(k, 0.085, 0.6, z - 0.01, z + 0.01, depth + 0.008, depth + 0.02, sides="tb")
    intercom(k, 1.725, w=0.11)


@module("gate_panel", cell=(3.6, 2.9), role="gate", special="wood", slots={"iron": "frame"}, tags=("panel", "slab60", "gate"))
def _(k):
    g, depth = Hole(2.6, 2.3), 0.6
    k.opening(g.poly, depth)
    with k.use("stone"):
        block(k, -1.6, 1.6, 2.45, 2.63, -1.5)
    if k.level == 1:
        return
    with k.use("frame"):                                           # letter boxes and bells
        block(k, 1.375, 1.725, 1.1, 1.65, -0.05)
        if k.level == "relief":
            for i in range(3):
                for j in range(4):
                    block(k, 1.4 + 0.1 * i, 1.49 + 0.1 * i, 1.14 + 0.12 * j, 1.24 + 0.12 * j, -0.06, -0.05)
    with k.use("stone"):                                           # concrete frame
        moulding(k, g.line, [(0, 0), (0, 0.05), (0.07, 0.05), (0.07, 0)])
    with k.use("trim"):                                            # lamp under the canopy
        k.lathe([(0, 2.35), (0.12, 2.38), (0.13, 2.45)], fine(k, 20, 8), 0, -0.55, 0)
    threshold(k, -1.3, 1.3, depth, 0.04, 0.0)
    xs, m = [-1.3, -0.45, 0.5, 1.3], 0.04
    p = [(xs[0] + 0.07, xs[1] - m, 0.95, 2.23), (xs[0] + 0.07, xs[1] - m, 0.12, 0.88), (xs[2] + m, xs[3] - 0.07, 0.95, 2.23), (xs[2] + m, xs[3] - 0.07, 0.12, 0.88)]
    frames(k, shapely.box(-1.3, 0.04, 1.3, 2.3), p, depth, door=(xs[1] + m, xs[2] - m, 0.04, 2.23))
    leaf(k, xs[1] + m, xs[2] - m, 0.04, 2.23, depth + 0.02, [(xs[1] + m + 0.1, xs[2] - m - 0.1, 0.95, 2.12, "glass"), (xs[1] + m + 0.1, xs[2] - m - 0.1, 0.16, 0.85, "flat")], "frame")
    handle(k, xs[1] + m + 0.05, 1.05, depth + 0.02)
    with k.use("iron"):                                            # bars that keep people from the glass
        for a, b, y in ((xs[0] + 0.07, xs[1] - m, depth - 0.02), (xs[1] + m + 0.1, xs[2] - m - 0.1, depth), (xs[2] + m, xs[3] - 0.07, depth - 0.02)):
            for z in (1.1, 1.22):
                block(k, a, b, z - 0.012, z + 0.012, y, y + 0.024, sides="tb")


@module("door_house", cell=(3.4, 3.2), role="gate", special="wood", slots={"iron": "special"}, tags=("villa", "house", "new_res", "gate"))
def _(k):
    g, depth, zt = Hole(1.3, 2.45, z=0.15), 0.15, 2.21
    k.opening(g.poly, depth)
    with k.use("stone"):
        block(k, -0.9, 0.9, 0, 0.15, -0.6, sides="lrt")
    with k.use("wood"):                                            # sloping boards on two brackets
        side_shape(k, 0, 1.9, [(0, 2.75), (0.8, 2.75), (0.8, 2.79), (0, 2.91)])
        if k.level == 1:
            return
        for x in (-0.82, 0.82):
            side_shape(k, x, 0.07, [(0, 2.28), (0.05, 2.28), (0.1, 2.5), (0.28, 2.67), (0.6, 2.7), (0.6, 2.752), (0, 2.752)])
    with k.use("trim"):
        moulding(k, g.line, [(0, 0), (0, 0.04), (0.12, 0.04), (0.12, 0)])
    with k.use("stone"):
        block(k, -0.65, 0.65, 0.15, 0.17, 0.0, depth + UNDER, sides="t")
    split = -0.65 + 1.3 * 0.7
    frames(k, g.poly, [(-0.57, split - 0.04, zt + 0.04, 2.52), (split + 0.04, 0.57, zt + 0.04, 2.52), (split + 0.04, 0.57, 0.55, zt - 0.04)], depth, "wood", door=(-0.57, split - 0.04, 0.15, zt - 0.04))
    leaf(k, -0.57, split - 0.04, 0.15, zt - 0.04, depth + 0.02, [(-0.46, split - 0.15, 0.32, 0.92, "raised"), (-0.46, split - 0.15, 1.08, 1.45, "raised"), (-0.46, split - 0.15, 1.58, 2.06, "glass")])
    handle(k, split - 0.1, 1.15, depth + 0.02)
    intercom(k, 0.9)


@module("door_office", cell=(4.5, 4.0), role="gate", special="wood", slots={"iron": "frame"}, tags=("new_office", "new_res", "slab60", "gate"))
def _(k):
    g, depth, zt = Hole(3.6, 3.0), 0.8, 2.34
    k.opening(g.poly, depth)
    with k.use("iron"):
        block(k, -2.1, 2.1, 3.1, 3.22, -1.6, sides="lrt" + "b" * (k.level == 1))
    if k.level == 1:
        return
    with k.use("trim"):                                            # white ceiling in the steel edge of the canopy
        block(k, -2.03, 2.03, 3.1, 3.12, -1.53, 0, sides="b", face=False)
    with k.use("iron"):
        for a, b, c, d in ((-2.1, 2.1, -1.6, -1.53), (-2.1, -2.03, -1.53, 0), (2.03, 2.1, -1.53, 0)):
            block(k, a, b, 3.1, 3.12, c, d, sides="b", face=False)
        for x in (-1.5, 1.5):
            k.tube([(x, 0, 3.92), (x, -1.3, 3.21)], 0.014, 4, caps=False)
    xs, m = [-1.8, -0.95, 0.0, 0.95, 1.8], 0.03
    e = lambda i: 0.05 if i in (0, 4) else m
    panes = [(xs[i] + e(i), xs[i + 1] - e(i + 1), zt + 0.05, 2.95) for i in range(4)] + [(xs[i] + e(i), xs[i + 1] - e(i + 1), 0.1, zt - 0.05) for i in (0, 3)]
    threshold(k, -1.8, 1.8, depth, 0.02, 0.0)
    frames(k, g.poly, panes, depth, door=(-0.95 + m, 0.95 - m, 0.0, zt - 0.05))
    with k.use("frame"):                                           # caps on posts and cross bar
        for x in (-0.95, 0.95):
            block(k, x - 0.018, x + 0.018, 0, 2.97, depth - 0.045, depth, sides="lr")
        block(k, -0.012, 0.012, zt + 0.05, 2.97, depth - 0.045, depth, sides="lr")
        block(k, -1.78, 1.78, zt - 0.02, zt + 0.02, depth - 0.03, depth, sides="tb")
    for s in k.mirrored("x"):
        leaf(k, 0, 0.95 - m, 0.0, zt - 0.05, depth + 0.02, [(0.06, 0.95 - m - 0.05, 0.12, zt - 0.11, "glass")], "frame")
        with k.use("iron"):
            block(k, 0.09, 0.12, 0.8, 1.6, depth - 0.02, depth + 0.01)
    intercom(k, 2.02)


# ==== shops ====
def shop_door(k, x0, x1, z0, z1, y, back, mat, kick=0.3, slant=0.12):
    """Entrance of a shop, its leaf `back` metres behind the plane y of the window.  On the right is the wall, on the left the glazed end of the window, which leans to the
    door by `slant` metres.  z0: height of the floor (the threshold before it is separate), z1: ceiling of the recess, kick: height of the base of the window."""
    c, yb = x0 + slant, y + back
    with k.use("stone"):
        k.face([[x0, y, z0], [x1, y, z0], [x1, yb + UNDER, z0], [c, yb + UNDER, z0]])
    with k.use(mat):
        k.face([[c, yb, z1], [x1, yb, z1], [x1, y, z1], [x0, y, z1]])                                                       # ceiling
    with k.use("wall"):
        k.face([[x1, y, z1], [x1, yb, z1], [x1, yb, z0], [x1, y, z0]])
    for za, zb, m in ((z0, z0 + kick, mat), (z1 - 0.06, z1, mat), (z0 + kick, z1 - 0.06, "glass")):                          # end of the window
        with k.use(m):
            k.face([[x0, y, za], [c, yb, za], [c, yb, zb], [x0, y, zb]])
    zl = z1 - 0.42                                                 # top of the leaf, above it a light
    frames(k, shapely.box(c, zl, x1, z1), [(c + 0.06, x1 - 0.06, zl + 0.06, z1 - 0.05)], yb, mat)
    frames(k, shapely.box(c, z0, x1, zl), [], yb, mat, door=(c + 0.05, x1 - 0.05, z0, zl))
    leaf(k, c + 0.05, x1 - 0.05, z0, zl, yb + 0.02, [(c + 0.14, x1 - 0.14, z0 + 0.28, zl - 0.1, "glass")], mat)
    pull(k, c + 0.095, z0 + 0.85, z0 + 1.3, yb)


@module("shop_arch", cell=(3.0, 5.2), role="shop", special="sign", tags=("eclectic", "secession", "palace", "shop"))
def _(k):
    g, depth = Hole(2.05, 3.55, 1.025, n=fine(k, 40, 14)), 0.25
    k.opening(g.poly, depth)
    y = SIGNS["shop_arch"][4]
    if k.level == 1:
        with k.use("trim"):
            console(k, 0, 3.38, 3.82, 0.28, 0.16, 0.08)
        return
    with k.use("trim"):
        moulding(k, g.line, fine(k, [(0, 0), (0, 0.035), (0.05, 0.04), (0.055, 0.055), (0.13, 0.058), (0.14, 0.07), (0.2, 0.07), (0.225, 0.055), (0.24, 0)], [(0, 0), (0, 0.035), (0.055, 0.05), (0.14, 0.07), (0.21, 0.065), (0.24, 0)]))
        console(k, 0, 3.38, 3.82, 0.28, 0.16, 0.08)
        if k.level == "relief":
            for s in k.mirrored("x"):                              # impost of the arch
                block(k, 1.0, 1.29, 2.42, 2.52, -0.09); block(k, 1.0, 1.28, 0, 0.45, -0.085)
    board(k, "shop_arch", -1.0, 1.0, 2.5, 2.84, edge="iron")
    with k.use("sign"):                                            # the board is a box that goes back to the glass
        block(k, -1.0, 1.0, 2.5, 2.84, y + 0.001, depth, sides="tb")
    split, kick, mat = -1.025 + 2.05 * 0.62, 0.42, "frame"
    # window in the arch above the sign
    light = g.poly.intersection(shapely.box(-2, 2.7, 2, 9))
    pane_ = light.buffer(-0.07, join_style="mitre").intersection(shapely.box(-2, 2.84, 2, 9))
    pane_ = pane_.difference(shapely.box(-0.03, 0, 0.03, 9))
    with k.use(mat):
        front(k, light.difference(pane_), depth); rim(k, light.difference(pane_), depth, depth + 0.04, outside=False)
    with k.use("glass"):
        front(k, pane_, depth + 0.04)
    # shop window with its base, then the door
    leaf(k, -1.025, split, 0, kick, depth, [(-0.93, (split - 1.025) / 2 - 0.04, 0.09, kick - 0.07, "raised"), ((split - 1.025) / 2 + 0.04, split - 0.09, 0.09, kick - 0.07, "raised")], mat)
    frames(k, shapely.box(-1.025, kick, split, 2.7), [(-1.025 + 0.07, split - 0.07, kick + 0.06, 2.45)], depth, mat)
    with k.use(mat):
        block(k, -1.02, split, kick - 0.02, kick + 0.03, depth - 0.05, depth, sides="tb")
        front(k, shapely.box(split, 2.42, 1.025, 2.7), depth)
    threshold(k, -1.025, 1.025, depth, 0.02, 0.0)
    shop_door(k, split, 1.025, 0.02, 2.42, depth, 0.6, mat, kick)


@module("shop_rect", cell=(3.0, 5.0), role="shop", special="sign", tags=("eclectic", "secession", "modern30", "socreal", "shop"))
def _(k):
    g, depth = Hole(2.2, 3.3), 0.2
    k.opening(g.poly, depth)
    if k.level == 1:
        return board(k, "shop_rect", -1.35, 1.35, 3.36, 3.91)
    with k.use("stone"):
        moulding(k, g.line, [(0, 0), (0, 0.04), (0.16, 0.04), (0.16, 0)])
    board(k, "shop_rect", -1.35, 1.35, 3.36, 3.91)
    with k.use("iron"):                                            # lamps on arms that light the board
        for x in (-0.9, 0, 0.9):
            k.tube([(x, 0, 4.0), (x, -0.2, 4.08), (x, -0.42, 4.06)], 0.011, fine(k, 8, 4), caps=False)
            with k.at(x, -0.44, 4.05, pitch=35):
                k.lathe([(0.062, -0.1), (0.05, -0.02), (0.02, 0.03), (0, 0.035)], fine(k, 16, 7), crease=60)
    with k.use("frame"):                                           # box of the roller shutter, its rails, its lowest slats
        block(k, -1.1, 1.1, 3.02, 3.3, -0.02, depth, sides="b")
        for s in k.mirrored("x"):
            block(k, 1.05, 1.1, 0, 3.02, 0.05, 0.12, sides="l")
        slats(k, -1.05, 1.05, 2.87, 3.02, 0.07, 0.075)
        block(k, -1.05, 1.05, 2.83, 2.87, 0.05, 0.1, sides="tb")
    split, kick, mat, zt = -1.1 + 2.2 * 0.62, 0.36, "frame", 2.5
    with k.use("stone"):
        block(k, -1.1, split, 0, kick, depth - 0.03, depth + 0.1, sides="tr")
    with k.use("iron"):
        for x in (-0.75, -0.1):
            vent(k, x, 0.18, 0.36, 0.12, depth - 0.03)
    frames(k, shapely.box(-1.1, kick, split, 3.02), [(-1.03, split - 0.07, kick + 0.07, zt - 0.05), (-1.03, split - 0.07, zt + 0.05, 2.95)], depth, mat)
    frames(k, shapely.box(split, zt - 0.05, 1.1, 3.02), [(split + 0.04, 1.03, zt + 0.05, 2.95)], depth, mat)
    threshold(k, -1.1, 1.1, depth, 0.02, 0.0)
    shop_door(k, split, 1.1, 0.02, zt - 0.05, depth, 0.65, mat, kick)


def slats(k, x0, x1, z0, z1, y, pitch, bulge=0.014):
    """Roller shutter: curved steel slats between z0 and z1."""
    n = max(1, round((z1 - z0) / pitch))
    d = (z1 - z0) / n
    prof = fine(k, [(0, 0), (0.12, 0.6), (0.35, 0.95), (0.6, 1.0), (0.82, 0.75), (0.95, 0.3), (1, 0)], [(0, 0), (0.45, 1), (1, 0)])
    line = [(o * bulge, z0 + (i + u) * d) for i in range(n) for u, o in (prof if i == 0 else prof[1:])]
    for (oa, a), (ob, b) in zip(line[:-1], line[1:]):
        k.face([[x0, y - oa, a], [x1, y - oa, a], [x1, y - ob, b], [x0, y - ob, b]])


@module("shop_wood", cell=(3.2, 5.0), role="shop", special="wood", slots={"sign": "special"}, tags=("eclectic", "secession", "baroque", "shop"))
def _(k):
    g, depth = Hole(1.9, 2.7), 0.18
    k.opening(g.poly, depth, "wood")
    with k.use("wood"):
        hood(k, 2.85, 3.42, 0.2, 0.26)
    clad = shapely.box(-1.35, 0, 1.35, 3.6).difference(g.poly)
    if k.level == 1:
        with k.use("wood"):
            front(k, clad, -0.15)
            block(k, -1.35, 1.35, 0, 3.6, -0.15, sides="lr", face=False)
            jambs(k, -0.95, 0.95, 0, 2.7, -0.15, 0)
        with k.use("sign"):
            front(k, shapely.box(-1.03, 2.95, 1.03, 3.30), -0.165)
        return
    with k.use("wood"):
        front(k, clad, -0.12)
        jambs(k, -0.95, 0.95, 0, 2.7, -0.12, 0)
        block(k, -1.35, 1.35, 0, 3.6, -0.12, sides="lrt", face=False)
        for s in k.mirrored("x"):
            pilaster(k, 1.18, 0.26, 2.85, 0.17, 0.18, 0.45, "wood")
            console(k, 1.18, 2.85, 3.44, 0.2, 0.25, 0.18)
    board(k, "shop_wood", -1.09, 1.09, 2.9, 3.35, edge="wood")
    kick, mat = 0.55, "wood"
    split = -0.95 + 1.9 * 0.62
    leaf(k, -0.95, split, 0, kick, depth, [(-0.87, (split - 0.95) / 2 - 0.035, 0.12, kick - 0.09, "raised"), ((split - 0.95) / 2 + 0.035, split - 0.08, 0.12, kick - 0.09, "raised")], mat)
    zt = 2.16
    frames(k, shapely.box(-0.95, kick, split, 2.7), [(-0.88, split - 0.07, kick + 0.06, zt - 0.05), (-0.88, split - 0.07, zt + 0.05, 2.63)], depth, mat)
    frames(k, shapely.box(split, zt - 0.05, 0.95, 2.7), [(split + 0.04, 0.88, zt + 0.05, 2.63)], depth, mat)
    with k.use(mat):
        block(k, -0.95, split, kick - 0.02, kick + 0.035, depth - 0.06, depth, sides="tb")
    threshold(k, -0.95, 0.95, depth, 0.02, 0.12)                    # from the front of the cladding
    shop_door(k, split, 0.95, 0.02, zt - 0.05, depth, 0.6, mat, kick)


@module("shop_wide", cell=(3.6, 4.4), role="shop", special="sign", tags=("modern30", "socreal", "slab60", "panel", "new_res", "new_office", "eclectic", "shop"))
def _(k):
    g, depth = Hole(2.9, 3.2), 0.12
    k.opening(g.poly, depth)
    if k.level == 1:
        return board(k, "shop_wide", -1.8, 1.8, 3.3, 3.9, sides="tb")
    board(k, "shop_wide", -1.8, 1.8, 3.3, 3.9, sides="tb")
    split, kick, mat, zt = 0.5, 0.35, "frame", 2.5
    with k.use("stone"):
        block(k, -1.6, split, 0, kick, -0.03, depth + 0.1, sides="lrt")
        block(k, 1.45, 1.6, 0, kick, -0.03, 0, sides="lrt")
    frames(k, shapely.box(-1.45, kick, split, 3.2), [(-1.39, -0.5, kick + 0.06, 3.14), (-0.45, split - 0.05, kick + 0.06, 3.14)], depth, mat)
    with k.use(mat):                                               # sill of sheet metal, cap on the post beside the door
        block(k, -1.45, split, kick - 0.01, kick + 0.025, -0.05, depth, sides="tbr")
        block(k, split - 0.035, split + 0.02, kick, 3.17, depth - 0.03, depth, sides="lr")
    frames(k, shapely.box(split, zt - 0.05, 1.45, 3.2), [(split + 0.03, 1.39, zt + 0.05, 3.14)], depth, mat)
    threshold(k, split, 1.45, depth, 0.02, 0.0)
    shop_door(k, split, 1.45, 0.02, zt - 0.05, depth, 0.75, mat, kick)


@module("shop_shutter", cell=(3.0, 4.8), role="shop", special="sign", tags=("eclectic", "secession", "modern30", "socreal", "shop"))
def _(k):
    g, depth = Hole(2.2, 3.2), 0.14
    k.opening(g.poly, depth)
    board(k, "shop_shutter", -1.2, 1.2, 3.55, 4.0)
    if k.level == 1:
        return
    with k.use("frame"):                                           # painted or galvanised: iron is nearly black in the game
        block(k, -1.15, 1.15, 3.2, 3.5, -0.06)
        slats(k, -1.05, 1.05, 0.07, 3.2, 0.1, 0.075)
        block(k, -1.05, 1.05, 0.0, 0.07, 0.07, 0.12, sides="t")
        for s in k.mirrored("x"):
            block(k, 1.04, 1.1, 0, 3.2, 0.04, 0.12, sides="l")
    with k.use("iron"):                                            # lock and handles
        block(k, -0.09, 0.09, 0.17, 0.25, 0.06, 0.1)
        for s in k.mirrored("x"):
            block(k, 0.55, 0.7, 0.02, 0.05, 0.03, 0.07)


# ==== windows of the ground floor ====
def wedge_stones(k, g, b, out, height, joint=0.02, long=0.12):
    """Cut stones around an arched opening: on the sides every second one is longer, the head is made of wedges; b: how far they reach beyond the edge."""
    edge = 0.022                                                   # sloping edge of each stone
    stones = []
    n = max(1, round((g.spring - g.z) / height))
    for i in range(n):
        a, c = g.z + (g.spring - g.z) * i / n + joint / 2, g.z + (g.spring - g.z) * (i + 1) / n - joint / 2
        w = b - (0 if i % 2 else long)
        for s in (-1, 1):
            q = sorted((g.x + s * g.w / 2, g.x + s * (g.w / 2 + w)))
            stones.append(shapely.box(q[0], a, q[1], c))
    m, r = 9, g.w / 2
    for i in range(m):
        a0, a1 = math.pi * i / m + joint / 2 / (r + b / 2), math.pi * (i + 1) / m - joint / 2 / (r + b / 2)
        R = r + b - (0 if i % 2 == 0 else long) + (0.08 if i == m // 2 else 0)
        t = np.linspace(a0, a1, fine(k, 9, 3))
        stones.append(Polygon([(g.x + r * math.cos(q), g.spring + r * math.sin(q)) for q in t] + [(g.x + R * math.cos(q), g.spring + R * math.sin(q)) for q in (t[::-1] if k.level == "relief" else (a1, a0))]))
    front(k, shapely.union_all(stones).buffer(joint * 0.6, join_style="mitre").difference(g.poly), -out * 0.35 + 0.002)
    for p in stones:
        c = np.asarray(orient(p).exterior.coords)
        inner = np.asarray(orient(p.buffer(-edge, join_style="mitre")).exterior.coords)
        if len(inner) == len(c):                                   # the same corners again, so that sloping faces connect them
            j = np.argmin(np.hypot(*(inner[:-1] - c[0]).T))
            inner = np.concatenate([np.roll(inner[:-1], -j, 0), inner[j:j + 1]])
            strip(k, at_y(c, -out * 0.35), at_y(inner, -out)); front(k, Polygon(inner), -out)
        else:
            front(k, p, -out)
        rim(k, p, -out * 0.35, 0)


# The two fronts of one house, Klauzál tér 9 (pipeline/places_own.json; what is known of them and what is inferred: docs/FACADE_PIECES.md, "Pieces of single houses").  Their cells are as
# wide as its axes, so that everything keeps its place and size; other houses do not use them.
@module("shop_tall", cell=(4.6, 5.2), role="shop", special="iron", tags=("eclectic", "shop"))
def _(k):
    """One tall opening, flat on top with round corners.  White frame of two columns and three rows: at the bottom the door on the left and one broad window without a bar on the right; over them a clear light and
    a sash of its own for the letters; on top two lights behind the slats of a roller shutter, which hangs half down by day.  Where everything stands is also in outfits.js ("kadar")."""
    x, g, depth, r = 0.0, Hole(2.2, 4.0), 0.28, 0.34
    k.opening(g.poly, depth, reveal="trim")
    with k.use("trim"):
        hood(k, 2.86, 4.22, 0.17, 0.13, x)
    if k.level == 1:
        return
    a, b, top = g.x - g.w / 2, g.x + g.w / 2, g.top
    with k.use("trim"):
        moulding(k, g.line, fine(k, [(0, 0), (0, 0.03), (0.03, 0.045), (0.1, 0.045), (0.12, 0.03), (0.14, 0)], [(0, 0), (0, 0.045), (0.12, 0.04), (0.14, 0)]))
        block(k, a - 0.14, b + 0.14, top + 0.14, 4.22, -0.03, sides="lr")
        t = np.linspace(0, math.pi / 2, fine(k, 13, 6))            # the round corners: a plate in each, and its lower side
        for corner, sx in ((a, 1), (b, -1)):
            arc = [(corner + sx * r * (1 - math.sin(q)), top - r + r * math.cos(q)) for q in (t if sx < 0 else t[::-1])]
            front(k, Polygon([(corner, top), *arc] if sx < 0 else [*arc, (corner, top)]).buffer(0), 0.0)
            strip(k, at_y(arc, depth), at_y(arc, 0.0))
    # heights: step, head of the door, second row of lights, top row, lower edge of the shutter box; the post between the columns stands left of the middle
    step, head, second, third, box, post = 0.1, 2.08, (2.26, 3.0), (3.11, 3.62), 3.68, (x - 0.35, x - 0.15)
    left, right, y = (a + 0.1, post[0]), (post[1], b - 0.1), depth
    with k.use("stone"):
        block(k, a - 0.12, b + 0.12, 0, step, -0.16, depth + UNDER)
    with k.use("iron"):
        block(k, a, b, box, top, 0.1, depth, sides="b")
        for q in (a, b - 0.05):                                    # rails of the shutter
            block(k, q, q + 0.05, step, box, 0.1, 0.16, sides="r" if q == a else "l")
        pitch, n = 0.062, round((box - third[0] + 0.05) / 0.062)   # slats with gaps between them; in the picture for far away they are closed
        if k.level == "relief":
            slats(k, a + 0.05, b - 0.05, box - n * pitch, box, 0.14, pitch)
        else:
            for i in range(n):
                block(k, a + 0.05, b - 0.05, box - (i + 1) * pitch + 0.018, box - i * pitch, 0.13, 0.14, sides="b")
    sash = (right[0] + 0.08, right[1] - 0.08, second[0] + 0.06, second[1] - 0.05)                      # the pane with the letters
    door = (left[0] - 0.05, left[1] + 0.03, step, head)
    frames(k, shapely.box(a, step, b, box), [(*left, *second), sash, (*left, *third), (*right, *third), (*right, 0.95, 2.02)], y, "frame", 0.05, door=door)
    with k.use("frame"):
        for z0, z1 in ((head, second[0]), (second[1], third[0] - 0.01)):                               # cross bars stand out a little; their ends lie behind the rails
            block(k, a, b, z0, z1, y - 0.025, y, sides="tb")
        ring = shapely.box(right[0] + 0.02, second[0], right[1] - 0.02, second[1]).difference(shapely.box(sash[0], sash[2], sash[1], sash[3]))
        front(k, ring, y - 0.02), rim(k, ring, y - 0.02, y)
        block(k, right[0] + 0.03, right[1] - 0.03, 0.2, 0.84, y - 0.012, y, sides="lrtb" if k.level == "relief" else "t")
    leaf(k, *door, y + 0.02, [(left[0] + 0.05, left[1] - 0.07, 0.24, 0.84, "flat"), (left[0] + 0.05, left[1] - 0.07, 0.95, 1.98, "glass")], "frame")
    handle(k, left[1] - 0.02, 1.08, y + 0.02, 0.2)
    with k.use("trim"):                                            # door mat
        block(k, x - 0.75, x - 0.05, step, step + 0.015, -0.12, depth - 0.04, sides="t")
    with k.use("iron"):                                            # ashtray on a stand
        k.lathe([(0.12, 0), (0.12, 0.02), (0.014, 0.03), (0.014, 0.82), (0.07, 0.84), (0.07, 0.95), (0, 0.95)], fine(k, 16, 6), b - 0.16, 0.0, step, crease=40)


@module("shop_broad", cell=(4.6, 5.2), role="shop", special="iron", tags=("eclectic", "shop"))
def _(k):
    """Broad window under a plain round arch with stepped mouldings: below four lights in two rows, above them a rendered band and a second window that follows the arch; thin upright bars before both."""
    g, depth = Hole(3.0, 3.65, 1.5, z=0.95, n=fine(k, 40, 14)), 0.3
    k.opening(g.poly, depth)
    with k.use("trim"):
        block(k, -1.66, 1.66, 0.83, 0.95, -0.12)
        if k.level == 1:
            return
        moulding(k, g.line, fine(k, [(0, 0), (0, 0.035), (0.09, 0.035), (0.09, 0.065), (0.18, 0.065), (0.18, 0.1), (0.29, 0.1), (0.31, 0.08), (0.34, 0)], [(0, 0), (0, 0.035), (0.1, 0.035), (0.13, 0.1), (0.29, 0.1), (0.34, 0)]))
        for s in k.mirrored("x"):                                  # the plain blocks on which the arch stands
            block(k, 1.5, 1.88, g.spring - 0.16, g.spring, -0.125)
    band, y = (2.72, 3.2), depth                                   # the rendered band between the windows
    with k.use("trim"):
        block(k, -1.5, 1.5, *band, y - 0.06, y, sides="tb")
    posts = [-1.5 + 0.09 + (3.0 - 0.18) * i / 4 for i in range(5)]
    lights = lambda z0, z1: [(posts[i] + 0.045, posts[i + 1] - 0.045, z0, z1) for i in range(4)]
    frames(k, shapely.box(-1.5, 0.95, 1.5, band[0]), lights(1.05, 1.93) + lights(2.05, 2.64), y, "frame", 0.05)
    upper = g.poly.intersection(shapely.box(-2, band[1], 2, 9))
    frames(k, upper, [(p, q, max(z0, 0), z1) for p, q, z0, z1 in lights(band[1] + 0.08, 9)], y, "frame", 0.05)
    with k.use("frame"):
        front(k, upper.difference(upper.buffer(-0.08, join_style="mitre")), y - 0.015)
        block(k, -1.44, 1.44, 1.94, 2.04, y - 0.02, y, sides="tb")
    grating(k, g, 0.06, 0.165, (0.12, 1.1, 1.72, 2.4))


@module("grd_arch", cell=(2.8, 5.2), role="ground", special="iron", tags=("eclectic", "palace", "ground", "rich"))
def _(k):
    g, depth = Hole(1.3, 2.7, 0.65, z=1.3, n=fine(k, 36, 12)), 0.18
    k.opening(g.poly, depth)
    basement(k, 0.9, 0.5, 0.35)
    with k.use("trim"):
        block(k, -0.85, 0.85, 1.14, 1.3, -0.12)
        if k.level == 1:
            return
        wedge_stones(k, g, 0.42, 0.05, 0.36)
    casement(k, g, depth, 0.73)


@module("grd_rect", cell=(2.8, 5.0), role="ground", special="iron", tags=("eclectic", "secession", "ground"))
def _(k):
    g, depth = Hole(1.1, 2.2, z=1.45), 0.16
    k.opening(g.poly, depth)
    basement(k, 0.85, 0.5, 0.3, 0.18, "louvres")
    with k.use("trim"):
        block(k, -0.69, 0.69, 1.31, 1.45, -0.11)
        if k.level == 1:
            return
        moulding(k, g.line, fine(k, [(0, 0), (0, 0.02), (0.012, 0.03), (0.12, 0.03), (0.13, 0.042), (0.15, 0.042), (0.16, 0)], [(0, 0), (0, 0.03), (0.16, 0.03), (0.16, 0)]))
    casement(k, g, depth, 0.73)
    with k.use("iron"):
        bars(k, -0.53, 0.53, 1.48, 2.78, 0.02, 0.14, 0.016)
        for z in (1.5, 2.0, 2.62, 2.76):
            block(k, -0.55, 0.55, z - 0.012, z + 0.012, 0.012, 0.03, sides="tb")
        for i in range(8):                                         # rings between the two upper cross bars
            ribbon(k, scroll(-0.53 + 0.1325 * (i + 0.5), 2.69, 0.052, 90, -360, fine(k, 20, 8), 0), 0.012, 0.008)


@module("grd_arch_bars", cell=(2.8, 5.2), role="ground", special="iron", tags=("eclectic", "ground"))
def _(k):
    """grd_arch without a cellar window and with an iron grating: Klauzál tér 10 (docs/FACADE_PIECES.md, "Pieces of single houses")."""
    g, depth = Hole(1.3, 2.5, 0.65, z=1.45, n=fine(k, 36, 12)), 0.24
    k.opening(g.poly, depth)
    with k.use("trim"):
        block(k, -0.8, 0.8, 1.33, 1.45, -0.1)
        if k.level == 1:
            return
        wedge_stones(k, g, 0.42, 0.05, 0.36)
    casement(k, g, depth, 0.7)
    grating(k, g, 0.05, 0.13, (0.1, 1.3, 1.75))


@module("grd_modern", cell=(3.3, 4.3), role="ground", special="iron", tags=("modern30", "socreal", "slab60", "ground"))
def _(k):
    g, depth = Hole(1.6, 1.6, z=1.35), 0.16
    k.opening(g.poly, depth)
    basement(k, 1.1, 0.45, 0.4, 0.15, "level", "stone", 0.04)
    if k.level == 1:
        return
    with k.use("stone"):
        base = shapely.box(-1.65, 0, 1.65, 1.1).difference(shapely.box(-0.62, 0.33, 0.62, 0.92))
        cladding(k, base, -0.04, (-1.1, 0, 1.1), (0.55, 1.03))
        block(k, -1.65, 1.65, 1.0, 1.1, -0.04, sides="t", face=False)
    with k.use("trim"):
        block(k, -0.86, 0.86, 1.29, 1.35, -0.06)
    casement(k, g, depth, 0, wings=3)
    with k.use("iron"):
        bars(k, -0.8, 0.8, 1.35, 2.95, 0.01, 0.16, 0.016, upright=False)
        for x in (-0.78, 0.0, 0.78):
            block(k, x - 0.012, x + 0.012, 1.35, 2.95, 0.022, 0.034, sides="lr")


@module("grd_garage", cell=(3.0, 2.8), role="gate", special="wood", slots={"iron": "special"}, tags=("shed", "house", "villa", "new_res", "gate", "ground"))
def _(k):
    g, depth = Hole(2.45, 2.15), 0.15
    k.opening(g.poly, depth)
    if k.level == 1:
        return
    y = 0.12
    with k.use("wood"):
        front(k, g.poly, y + 0.02)
        n = 20
        for i in range(n):
            a = -1.225 + 0.05 + 2.35 * i / n
            block(k, a + 0.005, a + 2.35 / n - 0.005, 0.03, 2.1, y, y + 0.02, sides="lr")
    with k.use("iron"):
        block(k, -0.02, 0.02, 0.02, 2.12, y - 0.02, y + 0.02, sides="lr")
        for z in (0.32, 1.8):
            for s in k.mirrored("x"):
                block(k, 0.62, 1.175, z - 0.022, z + 0.022, y - 0.012, y, sides="ltb")
        for s in k.mirrored("x"):
            block(k, 1.175, 1.225, 0, 2.15, y - 0.05, y + 0.02, sides="l")
        block(k, -1.225, 1.225, 2.1, 2.15, y - 0.05, y + 0.02, sides="b")
    handle(k, 0.1, 1.05, y)


@module("grd_blank", cell=(2.8, 4.0), role="blind", special="iron", tags=("all", "ground", "blind"))
def _(k):
    if k.level == 1:
        return
    with k.use("trim"):                                            # meter box and gas pipe are painted, usually lighter than the wall
        block(k, 0.25, 0.85, 0.9, 1.75, -0.03)
        if k.level == "relief":
            moulding(k, lambda d: box_ring(0.29, 0.81, 0.94, 1.71, d), [(0, 0), (0.004, -0.008), (0.01, -0.008), (0.014, 0)], -0.03)
            for z in (1.02, 1.6):
                for i in range(5):
                    block(k, 0.4, 0.7, z + 0.018 * i, z + 0.018 * i + 0.008, -0.036, -0.03)
        n = fine(k, 10, 6)
        k.tube([(0.95, 0.02, 0.24), (0.95, -0.03, 0.27), (0.95, -0.045, 0.33), (0.95, -0.045, 3.42), (0.95, -0.03, 3.47), (0.95, 0.02, 3.5)], 0.026, n, caps=False)
        for z in (0.8, 1.9, 3.0):                                  # clips
            block(k, 0.91, 0.99, z, z + 0.03, -0.075, sides="lrtb")
    with k.use("iron"):
        block(k, 0.3, 0.325, 1.3, 1.36, -0.045, -0.03)
        vent(k, -0.6, 0.575, 0.4, 0.25, n=7)
