"""Pieces for houses that are not apartment blocks: Baroque houses of the Castle and Víziváros (bar_*), villas (vil_*), family houses (hou_*), factories, halls and
supermarkets (ind_*, box_*), churches (chu_*), glasshouses (gla_*) and the walls of courtyards (yard_*).

Sizes are those of docs/facades.json.  Where a piece differs from it, a comment says why.
Flat things that belong to the wall (apron fields, ribs of sheet, plinths, joints) are drawn in the relief only: the wall shader shows the relief at every distance,
so nothing changes when the near mesh appears.
"""
import math

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry.polygon import orient

from kit import arched, pointed, rect, segmental
from kit import kit as K
from modules.base import module

PANE = 0.045                                                       # how far the glass lies behind the front of its frame
FOOT = 0.015                                                       # frames reach so far into the sill, whose upper side slopes
# The relief has room for one material besides trim, frame and glass.  Where that is not iron, iron goes to the share of glass, which the wall shader draws just as black.
BLACK_IRON = {"iron": "glass"}


# ---- shapes on a wall ----------------------------------------------------------------------------------------------------------------------------------------------

def slab(k, w, out, h, x=0.0, z=0.0, y=0.0, ends=True, top=True, bottom=True):
    """Block that stands out by `out` from the plane y, without its hidden back.  z: its lower edge."""
    a, b, f, t = x - w / 2, x + w / 2, y - out, z + h
    k.face([[a, f, z], [b, f, z], [b, f, t], [a, f, t]])
    if ends:
        k.face([[a, y, z], [a, f, z], [a, f, t], [a, y, t]])
        k.face([[b, f, z], [b, y, z], [b, y, t], [b, f, t]])
    if top:
        k.face([[a, f, t], [b, f, t], [b, y, t], [a, y, t]])
    if bottom:
        k.face([[a, y, z], [b, y, z], [b, f, z], [a, f, z]])


def front(k, shape, y, back=0.0, outside=True):
    """A shape in x, z seen from the street, at the plane y; its edges reach back by `back` metres.  outside: also the outer edges, not only those of its holes."""
    for p in K._parts(shape):
        p = orient(p)
        v, f = K._earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, uv=v)
        if back:
            for ring in ([p.exterior] if outside else []) + list(p.interiors):
                c = np.asarray(ring.coords)
                for a, b in zip(c[:-1], c[1:]):
                    k.face([[a[0], y, a[1]], [a[0], y + back, a[1]], [b[0], y + back, b[1]], [b[0], y, b[1]]])


def around(p):
    """The edge of an opening without its sill: from the lower right corner over the head to the lower left corner, both a little lowered."""
    c = np.asarray(orient(p).exterior.coords)[:-1]
    first = np.lexsort((-c[:, 0], np.round(c[:, 1], 6)))[0]
    c = np.roll(c, -first, axis=0)
    c[[0, -1], 1] -= FOOT
    return c


def moulding(k, path, profile):
    """Moulding along a line on the wall with mitred corners.  path: [(x, z), ...]; profile: [(across, out), ...], distance from the path to its right and in front of the wall."""
    P = np.asarray(path, float)
    d = np.diff(P, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.column_stack([d[:, 1], -d[:, 0]])
    a, b = np.vstack([n[:1], n]), np.vstack([n, n[-1:]])
    m = a + b
    m /= np.linalg.norm(m, axis=1)[:, None]
    m /= np.maximum(0.35, (m * b).sum(1))[:, None]
    for i in range(len(P) - 1):
        for (a0, o0), (a1, o1) in zip(profile[:-1], profile[1:]):
            corners = [(P[j] + m[j] * a, o) for j, a, o in ((i, a0, o0), (i, a1, o1), (i + 1, a1, o1), (i + 1, a0, o0))]
            k.face([[x, -o, z] for (x, z), o in corners])


def ledge(k, w, out, h, profile, x=0.0, z=0.0, body=0.004):
    """Moulding along the wall that returns to it at both ends: sills, hoods, capitals.  w: whole width; out: how far it stands out of the body that it runs around,
    a block of the thickness `body`; profile: [(share of out, share of h), ...] upwards."""
    core = w / 2 - out
    with k.at(x, 0, z):
        k.sweep([(o * out, u * h) for o, u in profile], [(-core, 0), (-core, -body), (core, -body), (core, 0)], caps=False)


# Profiles of ledges, from the lower edge at the wall to the upper edge at the wall
SILL = [(0, 0), (0.5, 0.05), (0.6, 0.34), (1, 0.5), (1, 0.88), (0, 1)]
SHEET_SILL = [(0, 0), (1, 0.05), (1, 0.7), (0, 1)]                 # thin sill with a metal cover
HOOD = [(0, 0), (0.14, 0.03), (0.2, 0.2), (0.44, 0.36), (0.48, 0.46), (0.86, 0.5), (0.86, 0.72), (0.96, 0.84), (1, 1), (0, 1.12)]


def surround(k, p, w, out, moulded=True):
    """Frame around an opening down to its sill.  moulded: a flat band inside, a raised rim outside."""
    if not moulded:
        pr = [(0, 0), (0, 1), (1, 1), (1, 0)]
    elif k.level == "relief":
        pr = [(0, 0), (0, 0.5), (0.1, 0.62), (0.16, 0.46), (0.6, 0.46), (0.66, 0.78), (0.76, 0.86), (0.82, 1), (0.95, 1), (1, 0.8), (1, 0)]
    else:
        pr = [(0, 0), (0, 0.5), (0.6, 0.46), (0.76, 1), (1, 1), (1, 0)]
    moulding(k, around(p), [(a * w, o * out) for a, o in pr])


def boss(k, x, z, rx, rz, out, y=0.0, turn=0.0, n=None, rows=None):
    """Half an egg on the wall: heads, feathers, petals, balls.  rx, rz: half its width and height; turn: degrees counter-clockwise."""
    fine = k.level == "relief"
    n, rows = n or (16 if fine else 7), rows or (5 if fine else 2)
    a, t = np.linspace(0, 2 * math.pi, n, endpoint=False), np.linspace(0, math.pi / 2, rows + 1)
    v = [[rx * math.cos(q) * math.cos(b), -out * math.sin(q), rz * math.cos(q) * math.sin(b)] for q in t[:-1] for b in a] + [[0, -out, 0]]
    m = [[math.cos(q) * math.cos(b) / rx, -math.sin(q) / out, math.cos(q) * math.sin(b) / rz] for q in t[:-1] for b in a] + [[0, -1, 0]]
    f = []
    for r in range(rows):
        for j in range(n):
            i, l = r * n + j, r * n + (j + 1) % n
            f += [[i, l, len(v) - 1]] if r == rows - 1 else [[i, l, l + n], [i, l + n, i + n]]
    with k.at(x, y, z, roll=turn):
        k.mesh(v, f, n=m)


def curl(k, points, r, flat=0.7, y=0.0):
    """Round bar along a line [(x, z), ...] on the wall, half sunk into it: volutes and stems.  r: radius or one for each point; flat: how much it stands out."""
    with k.at(0, y, 0, scale=(1, flat, 1)):
        k.tube([(x, 0, z) for x, z in points], r, n=10 if k.level == "relief" else 4)


def spiral(x, z, r0, r1, a0, a1, n):
    """Points of a spiral around x, z; angles in degrees, counter-clockwise from the right."""
    t = np.linspace(0, 1, n)
    a, r = np.radians(a0 + (a1 - a0) * t), r0 + (r1 - r0) * t
    return list(zip(x + r * np.cos(a), z + r * np.sin(a)))


# ---- windows -------------------------------------------------------------------------------------------------------------------------------------------------------

def head(p, x):
    """Height of the upper edge of an opening at x."""
    x0, z0, x1, z1 = p.bounds
    return shapely.LineString([(x, z0 - 1), (x, z1 + 1)]).intersection(p).bounds[3]


def casement(k, shape, depth, leaves=(1, 1), transom=0.0, frame=0.07, post=0.1, rail=0.11, bar=0.03, bars=0, reveal="wall", mat="frame"):
    """Window of single leaves.  Every leaf has its own frame a little behind the fixed one, so the joinery lies in several planes as in reality.
    leaves: their widths in proportion; transom: height of the cross bar as a share of the opening (0: none); frame, post, rail: visible widths of fixed frame and leaves
    together at the edge, between two leaves, at the cross bar; bars: thin bars across each lower leaf."""
    p = k.opening(shape, depth, reveal)
    if k.level == 1:
        return p
    x0, z0, x1, z1 = p.bounds
    fixed, step = frame * 0.45, 0.012                               # width of the fixed frame; leaves lie one step behind it
    at = x0 + (x1 - x0) * np.cumsum([0, *leaves]) / sum(leaves)
    rows = [(z0, z0 + (z1 - z0) * transom - rail / 2), (z0 + (z1 - z0) * transom + rail / 2, z1)] if transom else [(z0, z1)]
    inside = p.buffer(-frame, join_style="mitre")
    panes = [shapely.box(a + (post / 2 if i else 0), lo, b - (post / 2 if i < len(leaves) - 1 else 0), hi).intersection(inside)
             for i, (a, b) in enumerate(zip(at[:-1], at[1:])) for lo, hi in rows]
    inner = p.buffer(-fixed, join_style="mitre")
    with k.use(mat):
        front(k, p.difference(inner), depth, step, outside=False)
        front(k, inner.difference(shapely.union_all(panes)), depth + step, PANE - step, outside=False)
        for x in at[1:-1]:                                          # strip that covers the joint between two leaves
            slab(k, post * 0.36, 0.016, head(p, x) - z0 - frame, x, z0 + frame * 0.6, depth + step, top=False, bottom=False)
        if transom:
            slab(k, x1 - x0 - 2 * fixed, 0.022, rail * 0.42, (x0 + x1) / 2, rows[1][0] - rail * 0.71, depth + step, ends=False)
        for q in panes[::len(rows)]:
            a, lo, b, hi = q.bounds
            for i in range(bars):
                slab(k, b - a, PANE - 0.022, bar, (a + b) / 2, lo + (hi - lo) * (i + 1) / (bars + 1) - bar / 2, depth + PANE, ends=False)
    glass(k, p, depth + PANE)
    return p


def glass(k, p, y):
    with k.use("glass"):
        front(k, p, y)


def steel_window(k, shape, depth, step, frame=0.05, bar=0.03, reveal="wall", mat="frame"):
    """Window of thin steel or lead bars with panes of about the size `step` (width, height)."""
    p = k.opening(shape, depth, reveal)
    if k.level == 1:
        return p
    x0, z0, x1, z1 = p.bounds
    nx, nz = max(1, round((x1 - x0) / step[0])), max(1, round((z1 - z0) / step[1]))
    with k.use(mat):
        front(k, p.difference(p.buffer(-frame, join_style="mitre")), depth, PANE, outside=False)
        for i in range(1, nx):
            x = x0 + (x1 - x0) * i / nx
            slab(k, bar, PANE - 0.008, head(p, x) - z0 - frame, x, z0 + frame / 2, depth + PANE, top=False, bottom=False)
        for i in range(1, nz):
            z = z0 + (z1 - z0) * i / nz
            a, _, b, _ = shapely.LineString([(x0 - 1, z), (x1 + 1, z)]).intersection(p).bounds
            slab(k, b - a - frame, PANE - 0.012, bar, (a + b) / 2, z - bar / 2, depth + PANE, ends=False)
    glass(k, p, depth + PANE)
    return p


def ashlar(k, p, w, out, left, right):
    """Flat frame of cut stone around a rectangular opening.  left, right: heights of the joints in the two jambs, on which the lintel lies.  The joints are in the relief only."""
    x0, z0, x1, z1 = p.bounds
    if k.level != "relief":
        return surround(k, p, w, out, moulded=False)
    frame, joint, deep = shapely.box(x0 - w, z0 - FOOT, x1 + w, z1 + w).difference(p), 0.009, 0.008
    cuts = [shapely.box(a, z - joint / 2, a + w, z + joint / 2) for a, heights in ((x0 - w, left), (x1, right)) for z in (*heights, z1)]
    front(k, frame, deep - out, out - deep)
    front(k, frame.difference(shapely.union_all(cuts)), -out, deep)


# ---- Baroque ------------------------------------------------------------------------------------------------------------------------------------------------------
# Two outer leaves almost flush with the wall, small panes, frames of grey limestone.
BAROQUE = dict(transom=0.64, frame=0.07, post=0.1, rail=0.11, bar=0.03, bars=1)


@module("bar_stone", cell=(3.05, 3.6), role="upper", special="stone", tags=("baroque", "upper"))
def _(k):
    o = casement(k, rect(0, 0.85, 1.07, 1.9), 0.05, reveal="stone", **BAROQUE)
    if k.level == 1:
        return
    with k.use("stone"):
        ashlar(k, o, 0.17, 0.03, left=(1.56, 2.2), right=(1.9,))
        ledge(k, 1.55, 0.08, 0.1, SILL, z=0.75)
    if k.level == "relief":
        with k.use("trim"):                                         # apron field with a sunk middle
            front(k, shapely.box(-0.7, 0.15, 0.7, 0.63).difference(shapely.box(-0.6, 0.24, 0.6, 0.54)), -0.02, 0.012)
            front(k, shapely.box(-0.6, 0.24, 0.6, 0.54), -0.008, 0.008)


@module("bar_crown", cell=(3.5, 3.6), role="upper", special="stone", tags=("baroque", "upper", "rich"))
def _(k):
    o = casement(k, rect(0, 0.85, 1.1, 1.9), 0.05, reveal="stone", **{**BAROQUE, "transom": 0.66})
    if k.level == 1:
        return
    ears = o.buffer(0.18, join_style="mitre").intersection(shapely.box(-2, 0.85 - FOOT, 2, 4)).union(shapely.box(-0.8, 2.5, 0.8, 2.93))
    with k.use("stone"):
        front(k, ears.difference(o), -0.025, 0.025)
        rim = ears.buffer(-0.035, join_style="mitre") if k.level == "relief" else ears
        front(k, rim.difference(o.buffer(0.09, join_style="mitre")).difference(shapely.box(-2, 0, 2, 0.85 - FOOT)), -0.04, 0.015)
        ledge(k, 1.54, 0.09, 0.12, SILL, z=0.73)
        crown(k, 2.75)


def crown(k, z):
    """Carved lintel as on Fortuna utca 7: a winged head over acanthus scrolls between two rosettes.  z: lower edge of the lintel.  1.4 m wide, 0.58 m high."""
    fine = k.level == "relief"
    half = [(0, 0), (0.7, 0), (0.7, 0.16), (0.5, 0.17), (0.4, 0.24), (0.33, 0.36), (0.31, 0.5), (0.25, 0.58), (0.16, 0.5), (0.09, 0.57), (0, 0.6)]
    mass = shapely.Polygon([(x, z + u) for x, u in half] + [(-x, z + u) for x, u in half[-2:0:-1]])
    front(k, mass, -0.055, 0.055)                                   # the ornament stands on this ground
    y = -0.05
    for s in k.mirrored("x"):
        n = 20 if fine else 10
        line = [(0.13, z + 0.12), (0.22, z + 0.1), (0.3, z + 0.15), (0.35, z + 0.25), *spiral(0.43, z + 0.2, 0.09, 0.03, 130, -270, n)]
        curl(k, line, np.r_[0.02, 0.03, 0.036, 0.036, np.linspace(0.034, 0.016, n)], 1.5, y)
        boss(k, 0.615, z + 0.085, 0.07, 0.065, 0.045, y, n=14 if fine else 8, rows=4 if fine else 2)                    # rosette
        for i in range(5):                                          # feathers of the wing, the inner ones upright
            t = i / 4
            a = math.radians(83 - 38 * t)
            boss(k, 0.115 + 0.035 * t + 0.13 * math.cos(a), z + 0.3 + 0.13 * math.sin(a), 0.14 - 0.02 * t, 0.036, 0.075 - 0.02 * t, y, turn=83 - 38 * t, n=12 if fine else 6, rows=4 if fine else 1)
        if fine:
            for j in range(6):                                      # petals of the rosette
                b = math.radians(60 * j + 30)
                boss(k, 0.615 + 0.045 * math.cos(b), z + 0.085 + 0.045 * math.sin(b), 0.026, 0.02, 0.055, y, turn=60 * j + 30)
        for x, u, turn, size in ((0.2, 0.06, 200, 1.0), (0.29, 0.07, 235, 1.1), (0.4, 0.07, 250, 1.1), (0.5, 0.06, 262, 0.9), (0.39, 0.32, 65, 0.8), (0.3, 0.26, 95, 0.8)):
            for d in (-22, 0, 22) if fine else (0,):                # acanthus leaves of three lobes along the scroll
                c = math.radians(turn + d)
                boss(k, x + 0.03 * math.cos(c), z + u + 0.03 * math.sin(c), 0.052 * size, 0.016 if fine else 0.03, 0.055, y, turn=turn + d, n=16 if fine else 5, rows=5 if fine else 1)
    for i in range(5):                                              # leaves that hang under the head
        t = i / 4 * 2 - 1
        boss(k, 0.075 * t, z + 0.1 + 0.02 * abs(t), 0.085, 0.026, 0.06, y, turn=-90 + 32 * t, n=10 if fine else 6, rows=4 if fine else 1)
    boss(k, 0, z + 0.37, 0.088, 0.115, 0.13, y)                     # head
    if fine:
        for s in k.mirrored("x"):                                   # cheeks, eyelids, hair
            boss(k, 0.034, z + 0.345, 0.034, 0.03, 0.03, y=y - 0.1)
            boss(k, 0.034, z + 0.39, 0.02, 0.009, 0.02, y=y - 0.105)
            for i in range(5):
                boss(k, 0.02 * i, z + 0.47 - 0.004 * i * i, 0.026, 0.024, 0.05, y=y - 0.06 + 0.008 * i)
        boss(k, 0, z + 0.36, 0.012, 0.032, 0.03, y=y - 0.115)
        boss(k, 0, z + 0.322, 0.024, 0.008, 0.018, y=y - 0.112)


@module("bar_pair", cell=(3.65, 3.6), role="upper", tags=("baroque", "upper"))
def _(k):
    if k.level == 1:
        k.opening(rect(-0.5, 0.95, 0.8, 1.55), 0.05)
        k.opening(rect(0.5, 0.95, 0.8, 1.55), 0.05)
        with k.use("trim"):
            slab(k, 2.35, 0.18, 0.2, z=2.92)
        return
    for x in (-0.5, 0.5):
        casement(k, rect(x, 0.95, 0.8, 1.55), 0.05, reveal="trim", **BAROQUE)
    with k.use("trim"):
        surround(k, shapely.box(-0.9, 0.95, 0.9, 2.5), 0.18, 0.05)
        front(k, shapely.box(-0.1, 0.95, 0.1, 2.5), -0.03, 0.03)
        ledge(k, 2.35, 0.18, 0.36, HOOD, z=2.75)
        ledge(k, 2.35, 0.11, 0.15, SILL, z=0.8)
        if k.level == "relief":
            front(k, shapely.box(-0.045, 1.05, 0.045, 2.4), -0.042, 0.012)
            for a, b in ((-1.05, -0.06), (0.06, 1.05)):             # apron in two fields
                front(k, shapely.box(a, 0.1, b, 0.8).difference(shapely.box(a + 0.1, 0.2, b - 0.1, 0.7)), -0.03, 0.02)
                front(k, shapely.box(a + 0.1, 0.2, b - 0.1, 0.7), -0.01, 0.01)


@module("bar_niche", cell=(3.05, 3.6), role="blind", tags=("baroque", "upper", "blind"))
def _(k):
    # The hole is needed: without it the wall would hide the niche.  Its first 12 cm are straight, behind them the back is half an ellipse: 28 cm together.
    straight, round_, r, z0, h = 0.12, 0.16, 0.35, 0.85, 1.65
    fine = k.level == "relief"
    n, m = (24, 12) if fine else (8, 4)                             # steps in plan and in the height of the vault, which must meet the corners of the arch
    p = k.opening(arched(0, z0, 2 * r, h, n=2 * m), straight, "trim")
    if k.level == 1:
        return
    top, plan, rise = z0 + h - r, np.linspace(0, math.pi, n + 1), np.linspace(0, math.pi / 2, m + 1)
    def at(t, u):                                                   # point of the back and its normal; t: from the right to the left, u: from the springing to the top
        c, s = math.cos(t) * math.cos(u), math.sin(t) * math.cos(u)
        return (r * c, straight + round_ * s, top + r * math.sin(u)), (-c / r, -s / round_, -math.sin(u) / r)
    with k.use("trim"):
        for lo, hi in zip(plan[:-1], plan[1:]):
            (a, na), (b, nb) = at(hi, 0), at(lo, 0)
            k.mesh([[*a[:2], z0], [*b[:2], z0], b, a], [[0, 1, 2], [0, 2, 3]], n=[na, nb, nb, na])
            for u0, u1 in zip(rise[:-1], rise[1:]):
                q = [at(hi, u0), at(lo, u0), at(lo, u1), at(hi, u1)]
                k.mesh([v for v, _ in q], [[0, 1, 2], [0, 2, 3]], n=[v for _, v in q])
        k.face([[*at(t, 0)[0][:2], z0] for t in plan])
        surround(k, p, 0.12, 0.04)
        ledge(k, 1.12, 0.09, 0.13, SILL, z=0.72)
        for s in k.mirrored("x"):                                   # imposts at the springing of the arch
            slab(k, 0.17, 0.055, 0.07, r + 0.065, top - 0.05)
        if fine:                                                    # closes hair cracks between the pieces of the vault
            front(k, p.buffer(0.01), straight + round_ + 0.01)


@module("bar_ground", cell=(3.05, 3.9), role="ground", special="stone", slots=BLACK_IRON, tags=("baroque", "ground"))
def _(k):
    # facades.json has iron as fifth material; with stone the frame keeps its colour at every distance and matches that of bar_stone above it
    o = casement(k, rect(0, 1.1, 1.08, 1.6), 0.05, reveal="stone", **BAROQUE)
    if k.level == 1:
        return
    with k.use("stone"):
        ashlar(k, o, 0.16, 0.03, left=(2.02,), right=(1.7, 2.3))
        ledge(k, 1.48, 0.08, 0.11, SILL, z=0.99)
    basket(k, 1.12, 1.06, 1.66)
    if k.level == "relief":                                         # cellar opening: stone ring, painted plate with slots.  The shader allows no second hole above another
        hole = shapely.box(-0.225, 0.12, 0.225, 0.52)
        slots = shapely.union_all([shapely.box(x - 0.013, z - 0.052, x + 0.013, z + 0.052) for x in np.linspace(-0.156, 0.156, 7) for z in (0.194, 0.32, 0.446)])
        with k.use("stone"):
            front(k, hole.buffer(0.07, join_style="mitre").difference(hole), -0.022, 0.022)
        with k.use("frame"):
            front(k, hole.difference(slots), -0.01, 0.008)
        glass(k, slots, -0.002)


def basket(k, w, z, h):
    """Wrought iron grille before a window, bulging at its foot.  Upright bars every 13 cm end in spikes above the last cross bar."""
    fine, out, belly = k.level == "relief", 0.12, 0.2              # distance from the wall above, and at the widest place
    side = [(out, h + 0.05), (out, h * 0.36), (out + (belly - out) * 0.75, h * 0.24), (belly, h * 0.13), (out + (belly - out) * 0.6, h * 0.04), (out * 0.8, 0)]
    n = round(w / 0.13)
    with k.use("iron"), k.at(0, 0, z):
        for i in range(n + 1):
            x = -w / 2 + w * i / n
            if fine:
                k.tube([(x, -y, u) for y, u in side], 0.009, n=6)
                k.cone(0.014, 0.07, x, -out, h + 0.04, n=6)
            else:
                for (y0, u0), (y1, u1) in zip(side[:-1], side[1:]):  # three sides of a square bar; nobody sees the fourth
                    a = 0.009
                    k.face([[x - a, -y1 - a, u1], [x + a, -y1 - a, u1], [x + a, -y0 - a, u0], [x - a, -y0 - a, u0]])
                    k.face([[x - a, -y1 + a, u1], [x - a, -y1 - a, u1], [x - a, -y0 - a, u0], [x - a, -y0 + a, u0]])
                    k.face([[x + a, -y1 - a, u1], [x + a, -y1 + a, u1], [x + a, -y0 + a, u0], [x + a, -y0 - a, u0]])
        for y, u in ((out, h * 0.93), (out, h * 0.62), (out + 0.01, h * 0.34), (out * 0.86, h * 0.012)):
            for s in k.mirrored("x"):
                k.beam((w / 2, 0.0, u), (w / 2, -y - 0.005, u), 0.012, 0.028, caps=False)
            k.beam((-w / 2 - 0.012, -y - 0.005, u), (w / 2 + 0.012, -y - 0.005, u), 0.012, 0.028)
        if fine:                                                     # rings in the upper field, scrolls at the foot
            for i in range(n):
                x = -w / 2 + w * (i + 0.5) / n
                k.tube([(x + 0.045 * math.cos(t), -out - 0.005, h * 0.86 + 0.045 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 15)], 0.006, n=5, caps=False)
                k.tube([(px, -belly * 0.97, pz) for px, pz in spiral(x, h * 0.13, 0.05, 0.014, 90, 90 + 420 * (-1) ** i, 18)], 0.006, n=5, caps=False)


# ---- villas --------------------------------------------------------------------------------------------------------------------------------------------------------

@module("vil_shutter", cell=(3.2, 3.6), role="upper", special="wood", tags=("villa", "house", "upper", "main", "top", "ground"))
def _(k):
    o = casement(k, rect(0, 0.85, 1.2, 1.95), 0.12, transom=0.73, frame=0.06, post=0.12, rail=0.16)
    if k.level == 1:
        return
    with k.use("trim"):
        surround(k, o, 0.13, 0.04)
        ledge(k, 1.44, 0.11, 0.1, SILL, z=0.75)
    for s in k.mirrored("x"):
        louvres(k, 0.96, 0.85, 0.58, 1.95)


def louvres(k, x, z, w, h):
    """Leaf of a shutter, folded back against the wall in front of the surround: frame, cross rail and sloping slats."""
    y, t, stile = -0.045, 0.034, 0.07                               # its back, its thickness, width of the frame
    a, b = x - w / 2, x + w / 2
    fields = [shapely.box(a + stile, z + stile * 1.3, b - stile, z + h * 0.47), shapely.box(a + stile, z + h * 0.47 + stile, b - stile, z + h - stile)]
    with k.use("wood"):
        front(k, shapely.box(a, z, b, z + h).difference(shapely.union_all(fields)), y - t, t)
        for f in fields:
            _, z0, _, z1 = f.bounds
            n = round((z1 - z0) / 0.06) if k.level == "relief" else 0
            for i in range(n):
                lo, d = z0 + (z1 - z0) * i / n, (z1 - z0) / n
                k.face([[a + stile, y - 0.03, lo], [b - stile, y - 0.03, lo], [b - stile, y - 0.006, lo + d], [a + stile, y - 0.006, lo + d]])
            if not n:                                               # the relief draws the slats on this plane
                front(k, f, y - 0.018)
        for u in (0.14, 0.86):                                      # hinges on the side of the window
            slab(k, 0.1, 0.012, 0.035, a + 0.03, z + h * u, y - t)


@module("vil_ornate", cell=(3.3, 4.2), role="upper", tags=("villa", "upper", "main", "top", "ground"))
def _(k):
    o = casement(k, segmental(0, 0.85, 1.35, 2.25, rise=0.22, n=12 if k.level == "relief" else 8), 0.14, transom=0.73, frame=0.06, post=0.16, rail=0.16)
    with k.use("trim"):
        if k.level == 1:
            return slab(k, 1.9, 0.15, 0.1, z=3.5)
        surround(k, o, 0.18, 0.06)
        ledge(k, 1.75, 0.13, 0.12, SILL, z=0.73)
        ledge(k, 1.9, 0.15, 0.14, HOOD, z=3.46)
        keystone(k, 2.98, 0.42, 0.44, 0.12)
        for s in k.mirrored("x"):                                   # ends of the surround stand on small blocks
            slab(k, 0.22, 0.075, 0.26 + FOOT, 0.675 + 0.09, 0.85 - FOOT, bottom=False)


def keystone(k, z, w, h, out):
    """Wedge stone with a scroll and leaves over the head of a window."""
    a, b = w * 0.26, w * 0.36                                       # half widths at the foot and at the top
    y0, y1 = -out * 0.55, -out * 0.85
    k.face([[-a, y0, z], [a, y0, z], [b, y1, z + h], [-b, y1, z + h]])
    for s in k.mirrored("x"):
        k.face([[a, y0, z], [a, 0, z], [b, 0, z + h], [b, y1, z + h]])
    k.face([[-a, 0, z], [a, 0, z], [a, y0, z], [-a, y0, z]])
    fine = k.level == "relief"
    for s in k.mirrored("x"):
        n = 14 if fine else 6
        curl(k, spiral(b * 0.62, z + h * 0.86, 0.055, 0.012, 90, -270, n), 0.018, 1.0, y=y1)
        for i in range(3 if fine else 1):                           # leaves that hang down at the sides
            boss(k, b + 0.035, z + h * (0.62 - 0.2 * i), 0.035, 0.085, 0.07, turn=-24)
    boss(k, 0, z + h * 0.42, 0.055, 0.12, 0.05, y=y0 - 0.005)
    if fine:
        for s in k.mirrored("x"):
            boss(k, 0.05, z + h * 0.36, 0.03, 0.09, 0.04, y=y0, turn=-20)


@module("vil_wide", cell=(3.6, 3.4), role="upper", special="stone", tags=("villa", "modern30", "upper", "main", "top", "ground"))
def _(k):
    casement(k, rect(0, 0.9, 1.7, 1.6), 0.14, leaves=(1, 1, 1), frame=0.06, post=0.12)
    if k.level != 1:
        with k.use("stone"):
            ledge(k, 1.82, 0.07, 0.06, SHEET_SILL, z=0.84)


# ---- family houses -------------------------------------------------------------------------------------------------------------------------------------------------

@module("hou_three", cell=(3.7, 3.0), role="ground", tags=("house", "villa", "ground", "upper"))
def _(k):
    x, sill, w, h, depth, down = 0, 0.9, 1.8, 1.45, 0.12, 0.34      # down: how far the roller shutter hangs; 0.6 in facades.json would give every house half closed eyes
    casement(k, rect(x, sill, w, h), depth, leaves=(1, 1.9, 1), frame=0.06, post=0.12)
    if k.level == 1:
        return
    with k.use("trim"):
        ledge(k, w + 0.1, 0.06, 0.04, SHEET_SILL, z=sill - 0.04)
        top, y, pitch = sill + h, 0.06, 0.05                        # the shutter runs in guides 6 cm behind the wall
        if k.level == "relief":
            for i in range(round((down - 0.05) / pitch)):
                z = top - (i + 1) * pitch
                bulge = [(0.0, 0.007), (0.22, -0.003), (0.78, -0.003), (1.0, 0.007)]          # every slat is a little round
                for (a, ya), (b, yb) in zip(bulge[:-1], bulge[1:]):
                    k.face([[-w / 2, y + ya, z + a * pitch], [w / 2, y + ya, z + a * pitch], [w / 2, y + yb, z + b * pitch], [-w / 2, y + yb, z + b * pitch]])
        else:
            front(k, shapely.box(-w / 2, top - down + 0.05, w / 2, top), y)
        slab(k, w, 0.014, 0.05, 0, top - down, y, ends=False)
        for s in k.mirrored("x"):                                   # guides
            slab(k, 0.045, 0.012, h, w / 2 - 0.0225, sill, y, top=False, bottom=False)


@module("hou_old", cell=(2.7, 3.2), role="ground", tags=("house", "baroque", "ground"))
def _(k):
    o = casement(k, rect(0, 0.95, 0.95, 1.35), 0.06, transom=0.66, frame=0.07, post=0.1, rail=0.11)
    if k.level == 1:
        return
    with k.use("trim"):
        surround(k, o, 0.13, 0.03, moulded=False)
        ledge(k, 1.11 + 0.1, 0.07, 0.07, SILL, z=0.88)


# ---- factories and halls -------------------------------------------------------------------------------------------------------------------------------------------

BRICK, JOINT = 0.075, 0.012


@module("ind_arch", cell=(3.6, 5.2), role="upper", special="stone", tags=("industrial_brick", "upper", "ground", "main", "top"))
def _(k):
    w, h, sill, rise = 1.9, 3.1, 1.3, 0.3
    o = steel_window(k, segmental(0, sill, w, h, rise=rise, n=16 if k.level == "relief" else 8), 0.22, (0.45, 0.45))
    with k.use("wall"):                                             # piers between the axes: half of one at each side of the cell
        for s in k.mirrored("x"):
            slab(k, 0.36, 0.12, 5.2, 1.62, top=False)               # with an underside: over a gate the pier ends in the air
    if k.level == 1:
        return
    spring = sill + h - rise
    ring = o.buffer(0.25, join_style="mitre").difference(o).intersection(shapely.box(-3, spring - 0.02, 3, 9))
    blocks = [shapely.box(w / 2, z, w / 2 + (0.13 if i % 2 else 0.25), min(z + 0.3, spring)) for i, z in enumerate(np.arange(sill, spring, 0.3))]
    teeth = shapely.union_all([ring, *blocks, *[shapely.affinity.scale(b, -1, 1, origin=(0, 0)) for b in blocks]])
    with k.use("trim"):
        if k.level == "relief":
            r = (w * w / 4 + rise * rise) / (2 * rise)
            c = np.array([0, sill + h - r])
            wedge = []                                              # joints: between the bricks on edge in the arch, level ones in the jambs
            for a in np.arange(-0.62, 0.62, (BRICK + JOINT) / r):
                d = np.array([math.sin(a), math.cos(a)])
                wedge.append(shapely.LineString([c + d * (r - 0.05), c + d * (r + 0.4)]).buffer(JOINT / 2, cap_style="flat").intersection(shapely.box(-3, spring, 3, 9)))
            level = [shapely.box(-3, z - JOINT / 2, 3, z + JOINT / 2) for z in np.arange(sill + 0.1, spring, 0.1)]
            front(k, teeth, -0.036, 0.036)
            front(k, teeth.difference(shapely.union_all(wedge + level)), -0.05, 0.014)
        else:
            front(k, teeth, -0.05, 0.05)
    with k.use("stone"):
        ledge(k, 2.14, 0.08, 0.12, SHEET_SILL, z=sill - 0.12)


def ribs(k, x0, x1, z0, z1, pitch, out, crest=0.45):
    """Trapezoidal sheet with upright ribs, for the relief."""
    n = round((x1 - x0) / pitch)
    p = (x1 - x0) / n
    for i in range(n):
        a = x0 + i * p
        flat, slope = p * (1 - crest) * 0.62, p * (1 - crest) * 0.19
        q = [(a, 0), (a + flat, 0), (a + flat + slope, out), (a + p - slope, out), (a + p, 0)]
        for (xa, oa), (xb, ob) in zip(q[1:-1], q[2:]):
            k.face([[xa, -oa, z0], [xb, -ob, z0], [xb, -ob, z1], [xa, -oa, z1]])


@module("ind_ribbon", cell=(5.0, 6.0), role="ground", tags=("industrial_shed", "ground", "upper"))
def _(k):
    steel_window(k, rect(0, 3.6, 4.4, 1.3), 0.1, (1.1, 0.65))
    if k.level == "relief":
        with k.use("wall"):
            for x0, x1, z0, z1 in ((-2.5, 2.5, 0.4, 3.55), (-2.5, 2.5, 4.95, 6.0), (-2.5, -2.3, 3.55, 4.95), (2.3, 2.5, 3.55, 4.95)):     # all around the window, above a plinth
                ribs(k, x0, x1, z0, z1, 0.2, 0.025)
    if k.level != 1:
        with k.use("frame"):                                        # sheet metal around the band
            ledge(k, 4.5, 0.05, 0.05, SHEET_SILL, z=3.55)
            slab(k, 4.5, 0.03, 0.05, 0, 4.9)


@module("ind_door", cell=(5.0, 6.0), role="gate", special="wood", slots=BLACK_IRON, tags=("industrial_shed", "industrial_brick", "box", "gate"))
def _(k):
    w, h, depth, panel = 3.6, 4.0, 0.15, 0.5
    p = k.opening(rect(0, 0, w, h), depth, "wall")
    if k.level != "relief":                                         # guard posts stand free, 40 cm in front of the wall; in the relief they would be painted on the wall behind them
        with k.use("iron"):
            for s in k.mirrored("x"):
                k.box(0.16, 0.16, 1.1, 2.0, -0.32) if k.level == 0 else slab(k, 0.16, 0.16, 1.1, 2.0, y=-0.24, bottom=False)
    if k.level == 1:
        return
    panes = [shapely.box(x - 0.3, z + 0.12, x + 0.3, z + 0.38).buffer(0.04).simplify(0.01) if k.level == "relief" else shapely.box(x - 0.34, z + 0.08, x + 0.34, z + 0.42)
             for x in (-1.32, -0.44, 0.44, 1.32) for z in (1.5,)]
    leaf = p.difference(shapely.union_all(panes))
    with k.use("wood"):
        if k.level == "relief":                                     # sections with rounded edges and fine lines
            for i in range(round(h / panel)):
                s = leaf.intersection(shapely.box(-w, i * panel + 0.012, w, (i + 1) * panel - 0.012))
                front(k, s, depth - 0.012, 0.02)
                for z in (0.17, 0.33):
                    if i != 3:
                        slab(k, w, 0.006, 0.05, 0, i * panel + z - 0.025, depth - 0.012, ends=False)
        front(k, leaf, depth)
    with k.use("iron"):
        for q in panes:                                             # rubber frames of the panes
            front(k, q.difference(q.buffer(-0.035, join_style="mitre")), depth - 0.02, 0.03)
        for s in k.mirrored("x"):
            slab(k, 0.06, 0.05, h, w / 2 - 0.03, 0, depth, top=False, bottom=False)
        slab(k, w, 0.05, 0.08, 0, h - 0.08, depth, ends=False)
        slab(k, 0.16, 0.05, 0.05, 0.9, 1.02, depth)                 # handle
    for q in panes:
        glass(k, q, depth + 0.005)
    with k.use("trim"):                                             # angle iron and render around the opening
        surround(k, p, 0.1, 0.02, moulded=False)


@module("box_clad", cell=(6.0, 6.0), role="ground", tags=("box", "industrial_shed", "ground", "upper", "blind"))
def _(k):
    # The strip has the frame colour of the house, not "sign" as in facades.json: the engine draws sign colours by lot for every axis, which made one hall green, red and blue
    strip, top = 5.0, 5.9
    with k.use("frame"):
        if k.level != 1:
            slab(k, 6.0, 0.05, top - strip, 0, strip)
    if k.level == "relief":
        with k.use("wall"):
            ribs(k, -3.0, 3.0, 0.5, strip, 0.25, 0.03)
            slab(k, 6.0, 0.06, 0.5, ends=False)                     # plinth: its colour is the plinth colour of the house, which the wall shader knows
            slab(k, 6.0, 0.045, 0.05, 0, 0.5, ends=False)
            slab(k, 6.0, 0.06, 0.1, 0, top, ends=False)
        with k.use("trim"):
            for z in (strip - 0.03, top - 0.02):                    # metal edges of the strip
                slab(k, 6.0, 0.065, 0.05, 0, z, ends=False)
        with k.use("frame"):
            for x in (-1.5, 1.5):                                   # joints of the panels
                slab(k, 2.98, 0.056, top - strip - 0.1, x, strip + 0.05)


@module("box_entrance", cell=(6.0, 6.0), role="gate", special="sign", tags=("box", "gate", "shop"))
def _(k):
    w, h, depth = 5.2, 3.0, 0.6
    with k.use("trim"):                                             # canopy
        slab(k, 6.0, 1.8, 0.3, 0, 3.1)
        if k.level != 1:
            slab(k, 6.0, 1.84, 0.06, 0, 3.36)
    with k.use("sign"):
        slab(k, 3.0, 0.2, 1.2, 0, 3.7)
        if k.level != 1:
            front(k, shapely.box(-1.5, 3.7, 1.5, 4.9).difference(shapely.box(-1.45, 3.75, 1.45, 4.85)), -0.215, 0.015)
    p = k.opening(rect(0, 0, w, h), depth, "wall")
    if k.level == 1:
        return
    x0, x1, zt = -w / 2, w / 2, h * 0.8
    with k.use("frame"):
        front(k, p.difference(p.buffer(-0.06, join_style="mitre")), depth, PANE, outside=False)
        slab(k, w, 0.03, 0.1, 0, zt - 0.05, depth + PANE, ends=False)
        slab(k, w, 0.09, 0.16, 0, zt + 0.05, depth + PANE, ends=False)    # case of the door motor
        for x in (-1.3, 0.0, 1.3):
            slab(k, 0.07, PANE, h - 0.06, x, 0, depth + PANE, top=False, bottom=False)
        for s in k.mirrored("x"):
            slab(k, 0.05, PANE + 0.02, zt - 0.05, 0.06, 0, depth + PANE, top=False, bottom=False)
            slab(k, 0.05, PANE + 0.02, zt - 0.05, 1.24, 0, depth + PANE, top=False, bottom=False)
            slab(k, 1.23, PANE + 0.02, 0.09, 0.65, 0.0, depth + PANE, ends=False)
            slab(k, 1.3, 0.03, 0.05, 1.95, 0.9, depth + PANE, ends=False)
    glass(k, p, depth + PANE)


# ---- churches and glasshouses --------------------------------------------------------------------------------------------------------------------------------------

@module("chu_arch", cell=(5.0, 10.0), role="upper", tags=("church", "ground", "upper"))
def _(k):
    n = 28 if k.level == "relief" else 12
    o = steel_window(k, arched(0, 3.2, 1.7, 5.2, n=n), 0.35, (0.42, 0.55))
    with k.use("trim"):
        for s in k.mirrored("x"):
            pilaster(k, 2.02, 2.5, 0.12, 10.0, 0.5, 0.6)              # half of one, 0.96 m wide together with the next axis
        if k.level == 1:
            return
        surround(k, o, 0.24, 0.06)
        ledge(k, 2.1 + 0.2, 0.12, 0.18, SILL, z=3.02)
        front(k, shapely.Polygon([(-0.13, 8.3), (0.13, 8.3), (0.19, 8.78), (-0.19, 8.78)]), -0.11, 0.11)       # key stone


def pilaster(k, a, b, out, h, base, cap):
    """Half of a flat pillar, from its edge a to the edge b of the cell, over the whole height of the piece, with a base and a Tuscan capital."""
    def ring(more, z, height, **how):
        slab(k, b - a + more, out + more, height, (a + b - more) / 2, z, **how)
    if k.level == 1:
        ring(0, 0, h, top=False, bottom=False)
        return ring(0.07, h - cap * 0.5, 0.2)
    ring(0, base, h - base - cap * 0.5, top=False, bottom=False)
    ring(0.055, 0, base * 0.66, bottom=False)
    ring(0.04, base * 0.66, base * 0.14, bottom=False)              # the round part of the base in two steps
    ring(0.018, base * 0.8, base * 0.2, bottom=False)
    ring(0.022, h - cap, 0.05)                                      # neck ring
    profile = [(0, 0), (0.03, 0.01), (0.036, 0.09), (0.075, 0.15), (0.078, 0.175), (0.1, 0.18), (0.1, 0.3), (0, 0.3)]
    k.sweep([(o, u * cap / 0.6) for o, u in profile], [(a, 0), (a, -out), (b, -out)], z=h - cap * 0.5, caps=False)


@module("chu_lancet", cell=(4.6, 10.0), role="upper", tags=("church", "ground", "upper"))
def _(k):
    n = 16 if k.level == "relief" else 7
    o = steel_window(k, pointed(0, 2.8, 1.3, 5.6, n=n), 0.4, (0.4, 0.55))
    # Buttresses with two sloping offsets of cut stone.  0.92 m wide where two halves meet; 1.2 m of facades.json is wider than any seen on the photographs.
    side = [(0.66, 0.0), (0.66, 1.0), (0.6, 1.12), (0.6, 4.0), (0.36, 4.75), (0.36, 7.0), (0.02, 7.6)] if k.level != 1 else [(0.6, 0.0), (0.6, 4.0), (0.36, 4.75), (0.36, 7.0), (0.02, 7.6)]
    for s in k.mirrored("x"):
        buttress(k, 1.84, 2.3, side)
    if k.level == 1:
        return
    with k.use("trim"):
        surround(k, o, 0.2, 0.05)
        ledge(k, 1.5 + 0.24, 0.1, 0.2, [(0, 0), (1, 0.1), (1, 0.3), (0, 1)], z=2.6)


def buttress(k, a, b, side):
    """Pillar against the wall between x = a and b.  side: [(out, z), ...] from the ground up; slopes are covered with slabs of cut stone that stand out a little, with a drip edge.
    Light is baked for each corner, so no corner of a long face may lie inside a slab: it would fade to black over metres."""
    e, drip, shade = 0.03, 0.09, 0.2                                # how far a slab stands out, height of its edge, height of the shadow below and above it
    far = k.level == 1
    if far:                                                         # its light is that of the near mesh, so it runs around the slabs
        a, side = a - e - 0.01, [(o + e + 0.01, z) for o, z in side]

    def wrap(x, o0, z0, o1, z1):                                    # front and both sides of one stretch
        k.face([[x, -o0, z0], [b, -o0, z0], [b, -o1, z1], [x, -o1, z1]])
        k.face([[x, 0, z0], [x, -o0, z0], [x, -o1, z1], [x, 0, z1]])
        k.face([[b, -o0, z0], [b, 0, z0], [b, 0, z1], [b, -o1, z1]])

    for (o0, z0), (o1, z1) in zip(side[:-1], side[1:]):
        if o0 == o1:
            lo, hi = z0 + (0.02 if z0 else 0), z1 - drip
            rows = (z0, z1) if far else (lo, lo + shade, hi - shade, hi)
            with k.use("wall"):
                for u0, u1 in zip(rows[:-1], rows[1:]):
                    wrap(a, o0, u0, o0, u1)
        else:
            with k.use("trim"):
                if far:
                    wrap(a, o0, z0, o1, z1)
                    continue
                wrap(a - e, o0 + e, z0 - drip, o0 + e, z0)
                wrap(a - e, o0 + e, z0, o1 + e, z1 + 0.02)
                k.face([[a - e, 0, z0 - drip], [b, 0, z0 - drip], [b, -o0 - e, z0 - drip], [a - e, -o0 - e, z0 - drip]])


@module("gla_bay", cell=(2.4, 4.4), role="ground", special="stone", tags=("glasshouse", "ground", "upper", "main", "top"))
def _(k):
    steel_window(k, rect(0, 0.6, 2.3, 3.8), 0.02, (0.58, 0.95))
    if k.level == 1:
        return
    with k.use("frame"):
        for s in k.mirrored("x"):                                   # main ribs between the bays
            slab(k, 0.05, 0.07, 3.8, 1.175, 0.6, top=False, bottom=False)
        slab(k, 2.4, 0.05, 0.07, 0, 2.47, ends=False)
    with k.use("stone"):
        if k.level == "relief":
            slab(k, 2.4, 0.04, 0.54, ends=False)
        slab(k, 2.4, 0.09, 0.07, 0, 0.53)


# ---- courtyards ----------------------------------------------------------------------------------------------------------------------------------------------------

@module("yard_gallery", cell=(3.0, 4.2), role="upper", special="iron", tags=("yard",))
def _(k):
    flat_door(k, -0.72, 0.05, 0.95, 2.45, 0.12)
    o = casement(k, rect(0.72, 0.95, 0.95, 1.55), 0.12, transom=0.72, frame=0.06, post=0.12, rail=0.16)
    if k.level == 1:
        return
    x0, z0, x1, z1 = o.bounds
    with k.use("iron"):                                             # bars before the kitchen window
        n = round(0.95 / 0.12)
        for i in range(1, n):
            x = x0 + 0.95 * i / n
            slab(k, 0.014, 0.014, z1 - z0 - 0.1, x, z0 + 0.05, -0.016, top=False, bottom=False)
        for z in (z0 + 0.12, z0 + 0.8, z1 - 0.14):
            slab(k, 1.02, 0.008, 0.03, 0.72, z, -0.008)
        slab(k, 0.3, 0.05, 0.45, 0.02, 1.35)                        # meters
        if k.level == "relief":
            slab(k, 0.24, 0.056, 0.38, 0.02, 1.385)
    with k.use("trim"):
        ledge(k, 1.07, 0.06, 0.06, SHEET_SILL, 0.72, 0.89)


def flat_door(k, x, z, w, h, depth):
    """Old flat door: two panels below, glass with a grille above, a light over the door."""
    p = k.opening(rect(x, z, w, h), depth)
    if k.level == 1:
        return
    frame, rail, zt = 0.07, 0.1, z + h * 0.82                       # zt: cross bar under the light
    a, b = x - w / 2, x + w / 2
    light = shapely.box(a + frame, zt + rail / 2, b - frame, z + h - frame)
    pane = shapely.box(a + 0.19, z + 1.02, b - 0.19, zt - rail / 2 - 0.13)
    leaf = shapely.box(a + frame * 0.6, z, b - frame * 0.6, zt - rail * 0.3)
    fields = [shapely.box(a + 0.19, z + 0.24, b - 0.19, z + 0.86)]
    with k.use("frame"):
        front(k, p.difference(leaf).difference(light), depth, PANE)
        front(k, leaf.difference(pane).difference(shapely.union_all(fields)), depth + 0.02, PANE - 0.02, outside=False)
        slab(k, w - 2 * frame * 0.6, 0.02, rail * 0.5, x, zt - rail * 0.2, depth, ends=False)
        for f in fields:
            front(k, f, depth + 0.042)
            fa, fz, fb, ft = f.bounds
            slab(k, fb - fa - 0.12, 0.016, ft - fz - 0.12, x, fz + 0.06, depth + 0.042)
        slab(k, 0.03, PANE, light.bounds[3] - light.bounds[1], x, light.bounds[1], depth + PANE, top=False, bottom=False)
    glass(k, shapely.union_all([light, pane]), depth + PANE)
    with k.use("iron"):
        qa, qz, qb, qt = pane.bounds
        for i in range(1, 4):                                       # grille in the door
            slab(k, 0.012, 0.012, qt - qz, qa + (qb - qa) * i / 4, qz, depth + 0.03, top=False, bottom=False)
        for zz in (qz + 0.12, qt - 0.12):
            slab(k, qb - qa, 0.012, 0.02, x, zz, depth + 0.03, ends=False)
        slab(k, 0.035, 0.012, 0.2, b - 0.125, z + 0.98, depth + 0.02)
        slab(k, 0.11, 0.05, 0.02, b - 0.16, z + 1.08, depth + 0.02)
    with k.use("trim"):
        slab(k, w + 0.1, 0.04, 0.05, x, 0.0, bottom=False)          # step


@module("yard_window", cell=(3.0, 4.2), role="upper", tags=("yard",))
def _(k):
    casement(k, rect(0, 0.95, 0.9, 1.6), 0.12, transom=0.73, frame=0.06, post=0.12, rail=0.16)
    if k.level != 1:
        with k.use("trim"):
            ledge(k, 1.0, 0.06, 0.06, SHEET_SILL, z=0.89)


@module("yard_shaft", cell=(2.0, 4.2), role="upper", tags=("yard",))
def _(k):
    casement(k, rect(0, 1.6, 0.6, 0.9), 0.1, leaves=(1,), frame=0.06)
