"""Windows of the apartment houses and palaces of 1860 to 1914: Andrassy ut, the Great Boulevard, Lipotvaros, Terezvaros.  17 pieces, sizes from docs/facades.json.

All these houses use the same few parts.  The parts are functions with sizes (first half of the file); the pieces only say what stands where (second half).
Two kinds of mouldings carry everything:
    ledge(...)    level, along the wall or around a pillar: sills, hoods, capitals.          Profile: (out, up)
    mould(...)    along a line in the plane of the wall: surrounds, arches, gables.          Profile: (across the line, out)
Every profile exists three times: for the relief picture, for the near mesh and for the mesh from 35 m on.  None means that the part is too flat for this level.

Sizes are metres in the frame of a piece (see base.py).  "out" is the distance in front of the wall, always positive.
"""
import math

import numpy as np
import shapely
from shapely.geometry import Polygon

from kit.kit import _earcut
from modules.base import module

RELIEF, NEAR, FAR = "relief", 0, 1                                 # the three levels of a piece
SIDES = (-1, 1)                                                    # left and right


def pick(k, versions):
    """The version for the level that is being made; versions: (relief, near, far)"""
    return versions[(RELIEF, NEAR, FAR).index(k.level)]


# ---- profiles, as shares of the size --------------------------------------------------------------------------------------------------------
LEDGES = {                                                         # (out, up) from the lower edge at the wall to the upper edge at the wall
    # bed moulding, flat underside, upright face, curved top moulding, sloping lid
    "hood": ([(0, 0), (.13, 0), (.13, .07), (.17, .10), (.22, .17), (.24, .24), (.27, .24), (.27, .31), (.78, .34), (.78, .56),
              (.82, .58), (.84, .64), (.90, .72), (.95, .82), (1, .86), (1, .97), (0, 1.10)],
             [(0, 0), (.22, .16), (.27, .31), (.78, .34), (.78, .57), (1, .86), (1, .97), (0, 1.10)], [(0, .15), (.8, .36), (1, .97), (0, 1.10)]),
    "sill": ([(0, 0), (.30, 0), (.34, .12), (.48, .26), (.52, .36), (.86, .42), (.86, .50), (1, .56), (1, .92), (.94, 1), (0, 1.06)], [(0, 0), (.32, .04), (.52, .36), (.97, .50), (1, .95), (0, 1.06)],
             [(0, .1), (1, .75), (0, 1.06)]),
    "impost": ([(0, 0), (.30, 0), (.34, .20), (.72, .48), (.76, .55), (1, .58), (1, 1), (0, 1)], [(0, 0), (.32, .10), (.76, .52), (1, .58), (1, 1), (0, 1)], None),
    # capital of a flat pilaster: ring, neck, swelling, plate
    "cap": ([(0, 0), (.35, .02), (.45, .07), (.35, .12), (.08, .13), (.08, .46), (.25, .47), (.35, .53), (.75, .72), (.80, .75), (1, .77), (1, .97), (.9, 1), (0, 1)],
            [(0, 0), (.42, .06), (.08, .14), (.08, .46), (.78, .74), (1, .78), (1, 1), (0, 1)], None),
    "base": ([(1, 0), (1, .36), (.85, .38), (.95, .49), (.85, .60), (.50, .64), (.42, .72), (.55, .82), (.45, .94), (.1, .98), (0, 1)], [(1, 0), (1, .38), (.55, .62), (.5, .92), (0, 1)], None),
}
FRAMES = {                                                         # (across, out) from the edge of the opening outwards
    # two flat steps and a raised moulding at the outer edge
    "moulded": ([(0, 0), (0, .36), (.04, .42), (.34, .42), (.34, .56), (.60, .56), (.60, .66), (.64, .72), (.70, .76), (.76, .88), (.80, 1), (1, 1), (1, 0)],
                [(0, 0), (0, .45), (.6, .55), (.78, 1), (1, 1), (1, 0)], None),
    "flat": ([(0, 0), (0, 1), (1, 1), (1, 0)], [(0, 0), (0, 1), (1, 1), (1, 0)], None),
    "edge": ([(0, 0), (0, .7), (.2, 1), (.7, 1), (1, .5), (1, 0)], [(0, 0), (0, 1), (1, .8), (1, 0)], None),
}
# sloping or curved cornice of a gable, from its inner edge (-1) to its outer edge (0); the first point lies on the field
RAKE = ([(-1, .30), (-.90, .30), (-.80, .36), (-.76, .42), (-.74, .78), (-.42, .78), (-.40, .83), (-.28, .88), (-.16, .97), (-.12, 1), (0, 1), (0, 0)],
        [(-1, .28), (-.78, .40), (-.74, .78), (-.42, .80), (-.12, 1), (0, 1), (0, 0)],
        [(-1, .3), (-.6, .85), (0, 1), (0, 0)])
BALUSTER = ([(.62, 0), (.62, .08), (.44, .11), (.50, .18), (.92, .33), (1, .41), (.86, .52), (.46, .72), (.40, .80), (.56, .85), (.62, .92), (.62, 1)],      # (radius, up)
            [(.62, 0), (.42, .13), (1, .41), (.42, .80), (.62, 1)], None)
# half column: base with two rolls, slightly swollen shaft between base and capital, bell; heights are shares of the base, the shaft and the capital
COLUMN = {"base": ([(1.36, 0), (1.36, .34), (1.26, .36), (1.34, .47), (1.26, .58), (1.08, .62), (1.05, .72), (1.18, .80), (1.16, .92), (1, 1)],
                   [(1.34, 0), (1.34, .5), (1.06, .7), (1.16, .86), (1, 1)]),
          "shaft": ([(1, 0), (1, .3), (.97, .65), (.88, 1)], [(1, 0), (1, .33), (.88, 1)]),
          "cap": ([(.86, 0), (.98, 0), (1, .05), (.88, .10), (.90, .3), (1.0, .55), (1.28, .80), (1.34, .84)],
                  [(.86, 0), (.98, 0), (.88, .1), (.96, .5), (1.32, .84)])}
SOFT = math.cos(math.radians(42))                                  # faces that meet at a smaller angle are shaded as one curve


# ---- shapes ---------------------------------------------------------------------------------------------------------------------------------
def outline(k, x, z, w, h, rise=0.0):
    """Line around an opening from the lower left corner over the top to the lower right one.  rise: height of the arch, w / 2 for a half circle"""
    if not rise:
        return [(x - w / 2, z), (x - w / 2, z + h), (x + w / 2, z + h), (x + w / 2, z)]
    r = (w * w / 4 + rise * rise) / (2 * rise)
    a = math.asin(min(1.0, w / 2 / r))
    return [(x - w / 2, z)] + [(x + r * math.sin(t), z + h - r + r * math.cos(t)) for t in np.linspace(-a, a, pick(k, (36, 12 if w > 0.8 else 8, 8)) + 1)] + [(x + w / 2, z)]


def facing(k, points, towards):
    """One flat polygon, turned so that it is seen from the direction `towards`"""
    p = [np.asarray(points[0], float)]
    for q in points[1:]:
        if np.abs(np.asarray(q) - p[-1]).max() > 1e-6:
            p.append(np.asarray(q, float))
    n = sum(np.cross(a, b) for a, b in zip(p, p[1:] + p[:1]))
    k.face(p if n @ np.asarray(towards, float) > 0 else p[::-1])


def mould(k, path, profile, cut=None, caps=False):
    """Moulding along a line [(x, z), ...] in the plane of the wall.  profile: [(across, out), ...] in metres; across grows to the left of the line.
    cut: direction (x, z) in which both ends are cut off, instead of square; caps: closes the ends."""
    P, pr = np.asarray(path, float), np.asarray(profile, float)
    d = np.diff(P, axis=0)
    d /= np.hypot(*d.T)[:, None]
    left = np.column_stack([-d[:, 1], d[:, 0]])
    m = len(left)
    turn = np.array([left[0], *(left[:-1] + left[1:]), left[-1]])
    if cut is not None:
        turn[0] = turn[-1] = cut
    turn /= np.hypot(*turn.T)[:, None]
    off = turn / np.maximum(0.3, (turn * left[np.minimum(np.arange(m + 1), m - 1)]).sum(1))[:, None]             # mitre: longer than 1 where the line bends
    soft = [False, *((left[:-1] * left[1:]).sum(1) > SOFT), False]
    v, n = [], []
    for i in range(m):
        na, nb = turn[i] if soft[i] else left[i], turn[i + 1] if soft[i + 1] else left[i]
        for (a0, o0), (a1, o1) in zip(pr[:-1], pr[1:]):
            l = math.hypot(a1 - a0, o1 - o0)
            if l < 1e-6:
                continue
            s, c = (o0 - o1) / l, (a1 - a0) / l                     # share of the normal across the line and towards the street
            for j, a, o, q in ((i, a0, o0, na), (i + 1, a0, o0, nb), (i + 1, a1, o1, nb), (i, a1, o1, na)):
                p = P[j] + off[j] * a
                v.append((p[0], -o, p[1])); n.append((q[0] * s, -c, q[1] * s))
    b = np.arange(0, len(v), 4)[:, None]
    k.mesh(v, np.concatenate([b + [0, 1, 2], b + [0, 2, 3]]), n=n)
    if caps:
        for i, t in ((0, -d[0]), (-1, d[-1])):
            q = [P[i] + off[i] * a for a, _ in pr]
            ends = [(q[0][0], 0, q[0][1])] + [(p[0], -o, p[1]) for p, (_, o) in zip(q, pr)] + [(q[-1][0], 0, q[-1][1])]
            facing(k, ends, (t[0], 0, t[1]))


def ledge(k, kind, z, w, h, out, x=0.0, body=0.0):
    """Level moulding whose ends return to the wall.  w: whole width, h: height, out: how far it stands out; body: depth of the pillar around which it runs"""
    pr = pick(k, LEDGES[kind])
    if pr:
        a, b = x - w / 2 + out, x + w / 2 - out
        k.sweep([(o * out, u * h) for o, u in pr], [(a, 0.01), (a, -body), (b, -body), (b, 0.01)], z=z, caps=False)     # 1 cm behind the wall: a line of length 0 has no direction


def course(k, kind, z, h, out, w):
    """Level moulding that runs on into the neighbours; w: width of the cell"""
    pr = pick(k, LEDGES[kind])
    if pr:
        k.sweep([(o * out, u * h) for o, u in pr], [(-w / 2, 0), (w / 2, 0)], z=z, caps=False)


def surround(k, path, b, out, kind="moulded", start=0.0):
    """Frame along the edge of an opening, b wide; start: distance from the edge"""
    pr = pick(k, FRAMES[kind])
    if pr:
        mould(k, path, [(start + a * b, o * out) for a, o in pr])


def raised(k, poly, out, back=0.0):
    """Flat shape that stands out of the wall: front and edges"""
    for p in shapely.get_parts(poly):
        p = shapely.geometry.polygon.orient(p)
        with k.at(0, -out, 0):
            front(k, p)
        for ring in (p.exterior, *p.interiors):
            c = np.asarray(ring.coords)
            for a, b in zip(c[:-1], c[1:]):
                k.face([[a[0], -out, a[1]], [a[0], -back, a[1]], [b[0], -back, b[1]], [b[0], -out, b[1]]])


def front(k, poly):
    """Flat shape in the plane y = 0 that looks at the street"""
    v, f = _earcut(poly)
    k.mesh(np.column_stack([v[:, 0], np.zeros(len(v)), v[:, 1]]), f, uv=v)


def slab(k, x, z, w, h, out, back=0.0):
    raised(k, shapely.box(x - w / 2, z, x + w / 2, z + h), out, back)


def eared(k, z, w, h, b, out, ear, x=0.0, drop=0.3, scoop=False):
    """Moulded frame of a rectangular opening that is wider at the top ("ears").  drop: height of the ears; scoop: they swing out in a curve"""
    if k.level == FAR:
        return
    flat = b * 0.58                                                 # the flat part follows the opening, the moulding the ears
    l, top, low = w / 2 + flat, z + h + flat, z + h - drop
    if scoop:
        r = ear * 1.6
        bend = [(l + ear * (1 - math.cos(t)), low - r + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, pick(k, (9, 4, 0)))]
    else:
        bend = [(l, low), (l + ear, low)]
    right = [(l, z), *bend, (l + ear, top)]
    line = [(x - a, c) for a, c in right] + [(x + a, c) for a, c in right[::-1]]
    raised(k, Polygon(line).difference(shapely.box(x - w / 2, z - 1, x + w / 2, z + h)), out * 0.55)
    if k.level == RELIEF:                                          # two flat steps, as in the plain surround
        mould(k, outline(k, x, z, w, h), [(flat * 0.48, out * 0.55), (flat * 0.48, out * 0.72), (flat * 0.98, out * 0.72), (flat, out * 0.55)])
    mould(k, line, [(0, out * 0.55), (b * 0.10, out * 0.7), (b * 0.22, out), (b * 0.42, out), (b * 0.42, 0)] if k.level == RELIEF else [(0, out * 0.55), (b * 0.2, out), (b * 0.42, out), (b * 0.42, 0)])


# ---- joinery --------------------------------------------------------------------------------------------------------------------------------
# Measured on old windows (docs/facades.md, "Windows of 1860-1914 in detail"): 7 cm from the edge of the opening to the glass, 12 cm between the leaves, 22 cm from glass to glass
# at the cross bar, whose moulding stands out.  Copies of our time are flat, thicker and often have one large pane above.
OLD = dict(side=0.07, post=0.12, rail=0.16, lip=0.03, bar=([(0, 0), (.012, 0), (.02, .22), (.018, .4), (.03, .52), (.046, .64), (.046, .8), (0, 1)], [(0, 0), (.02, .3), (.046, .64), (.046, .8), (0, 1)]))
NEW = dict(side=0.095, post=0.16, rail=0.13, lip=0.02, bar=([(0, 0), (.012, .04), (.012, .96), (0, 1)], [(0, 0), (.012, .04), (.012, .96), (0, 1)]))
GLASS = 0.05                                                       # the panes lie this far behind the front of the frame


def window(k, path, depth, transom=0.73, how=OLD, sashes=2, above=2, reveal="trim"):
    """Hole, joinery and glass.  transom: height of the cross bar as a share of the opening, 0: none; sashes: leaves below it; above: panes above it"""
    p = k.opening(Polygon(path), depth, reveal)
    if k.level == FAR:
        return p
    x0, z0, x1, z1 = p.bounds
    side, post, rail, lip = how["side"], how["post"], how["rail"], how["lip"]
    bar = z0 + (z1 - z0) * transom if transom else z1 + rail
    split = lambda n, lo, hi: [shapely.box(x0 + (x1 - x0) * i / n + (post / 2 if i else 0), lo, x0 + (x1 - x0) * (i + 1) / n - (post / 2 if i + 1 < n else 0), hi) for i in range(n)]
    panes = split(sashes, z0 + side + 0.02, bar - rail / 2 - lip) + (split(above, bar + rail / 2 + lip, z1) if transom else [])             # the lower rail of a leaf is 2 cm higher
    inner = p.buffer(-side, join_style="mitre")
    panes = shapely.union_all([q.intersection(inner) for q in panes])
    with k.use("frame"):
        if k.level == RELIEF:                                      # the frame of the box, the leaves 12 mm behind it, a small step at the glass
            raised(k, p.difference(p.buffer(-0.028, join_style="mitre")), -depth, -depth - GLASS)
            raised(k, p.difference(panes.buffer(0.012, join_style="mitre")), -depth - 0.012, -depth - GLASS)
            raised(k, p.difference(panes), -depth - 0.026, -depth - GLASS)
        else:
            board(k, p.difference(panes), depth, depth + GLASS)
        if sashes == 2:                                            # strip over the joint of the two leaves
            slab(k, (x0 + x1) / 2, z0 + side * 0.6, 0.036, bar - rail / 2 - z0 - side * 0.6, -depth + 0.014, -depth - 0.012)
        if transom:
            k.sweep([(o, u * rail) for o, u in how["bar"][0 if k.level == RELIEF else 1]], [(x0, depth), (x1, depth)], z=bar - rail / 2, caps=False)
    with k.use("glass"), k.at(0, depth + GLASS, 0):
        front(k, p)
    return p


def board(k, poly, y0, y1):
    """Front of a frame with the edges around its panes; the outer edge touches the wall and is left out"""
    for p in shapely.get_parts(poly):
        p = shapely.geometry.polygon.orient(p)
        with k.at(0, y0, 0):
            front(k, p)
        for ring in p.interiors:
            c = np.asarray(ring.coords)
            for a, b in zip(c[:-1], c[1:]):
                k.face([[a[0], y0, a[1]], [a[0], y1, a[1]], [b[0], y1, b[1]], [b[0], y0, b[1]]])


# ---- brackets, pillars, gables -------------------------------------------------------------------------------------------------------------
def bracket(k, x, z, w, h, out, foot, taper=1.0):
    """Console with a large scroll at the top and a small one at the foot, or a key stone (taper: width at the foot as a share of the width at the top)"""
    f = foot / out
    up = lambda s: f + (1 - f) * s
    line = pick(k, ([(0, 0), (f * .7, 0), (f, .03), (f * 1.15, .09), (f * 1.1, .17), (f * .9, .25), (f * .88, .34), (up(.15), .44), (up(.42), .53), (up(.72), .62), (.93, .70), (1, .79), (1, .88), (.95, .95), (.93, 1)],
                    [(0, 0), (f * .8, 0), (f * 1.15, .10), (f * .88, .30), (up(.42), .53), (.95, .71), (1, .86), (.93, 1)], [(0, 0), (1, .70), (1, 1)]))
    def strip(a, b, more=0.0):                                     # a, b: from -1 to 1 across the width; more: stands out more
        p = np.array([(o * out + more, u * h) for o, u in line])
        d = np.diff(p, axis=0)
        t = np.column_stack([d[:, 1], -d[:, 0]]) / np.hypot(*d.T)[:, None]                                       # normals (out, up) of the segments
        half = w / 2 * (taper + (1 - taper) * p[:, 1] / h)
        v, n = [], []
        for i in range(len(d)):
            lo = t[i] + t[i - 1] if i and t[i] @ t[i - 1] > SOFT else t[i]
            hi = t[i] + t[i + 1] if i + 1 < len(d) and t[i] @ t[i + 1] > SOFT else t[i]
            for j, s, q in ((i, a, lo), (i, b, lo), (i + 1, b, hi), (i + 1, a, hi)):
                v.append((x + s * half[j], -p[j, 0], z + p[j, 1])); n.append((0, -q[0], q[1]))
        c = np.arange(0, len(v), 4)[:, None]
        k.mesh(v, np.concatenate([c + [0, 1, 2], c + [0, 2, 3]]), n=n)
        return p, half
    p, half = strip(-1, 1)
    for s in SIDES:
        facing(k, [(x + s * half[0], 0, z)] + [(x + s * q, -o, z + u) for q, (o, u) in zip(half, p)] + [(x + s * half[-1], 0, z + h)], (s, 0, 0))
    if k.level == RELIEF:                                          # raised edges and a round rib in the middle
        strip(-1, -0.7, 0.012); strip(0.7, 1, 0.012); strip(-0.3, 0.3, 0.008); strip(-0.16, 0.16, 0.014)


def balusters(k, z, w, h, pitch, d, x=0.0):
    """Row of half round turned balusters on the wall"""
    pr = pick(k, BALUSTER)
    if pr:
        n = max(1, round(w / pitch))
        with k.at(x, 0, z):
            for _ in k.row(n, w / n):
                k.lathe([(r * d / 2, u * h) for r, u in pr], pick(k, (14, 4, 0)), a0=180, a1=360, crease=70)


def pilaster(k, x, z, w, h, out, cap, base=0.0, field=0.0):
    """Flat pillar.  cap, base: heights of capital and base; field: width of the raised border around a sunk field, 0: smooth"""
    if k.level == FAR:
        return
    slab(k, x, z + base, w, h - base - cap, out)
    more = min(0.04, w * 0.2)
    if field and k.level == RELIEF:
        a = shapely.box(x - w / 2, z + base + 0.02, x + w / 2, z + h - cap - 0.02)
        raised(k, a.difference(a.buffer(-field, join_style="mitre")), out + 0.018, out)
    if cap:
        ledge(k, "cap", z + h - cap, w + 2 * more, cap, more, x, out)
    if base:
        ledge(k, "base", z, w + 2 * more, base, more, x, out)


def column(k, x, z, w, h, out, cap, base, leaves=False):
    """Column that lies partly in the wall.  w: diameter, out: how far it stands out, leaves: capital with two rows of leaves"""
    r, n = w / 2, pick(k, (28, 7 if w > 0.2 else 5, 4))
    turn = math.degrees(math.asin(min(1.0, max(0.0, out - r) / (0.86 * r))))                                        # as far round as the wall, also where it is thinnest
    lathe = lambda pr, z0, high: k.lathe([(a * r, u * high) for a, u in pr], n, x, r - out, z0, 180 - turn, 360 + turn, crease=60)
    if k.level == FAR:
        return lathe([(1, 0), (.9, 1)], z, h) if out > 0.2 else None
    v = 0 if k.level == RELIEF else 1
    lathe(COLUMN["shaft"][v], z + base, h - base - cap); lathe(COLUMN["cap"][v], z + h - cap, cap); lathe(COLUMN["base"][v], z + base * 0.25, base * 0.75)
    slab(k, x, z, w * 1.42, base * 0.27, out + r * 0.42)
    slab(k, x, z + h - cap * 0.17, w * 1.44, cap * 0.17, out + r * 0.44)
    if leaves and (k.level == RELIEF or w > 0.3):                  # two rows of leaves and a scroll under each corner of the plate; thin columns have them only in the picture
        long, at = cap * 0.4, lambda a, q, u: (x + q * math.cos(a), r - out + q * math.sin(a), z + h - cap * u)                                   # angle, distance from the axis, share of the capital from above
        for row, m in ((0, 5), (1, 4)):
            for i in range(m):
                a, q, u = math.radians(180 + 180 * (i + 0.5) / m), r * (0.98 + 0.12 * row), 0.72 - 0.30 * row
                if k.level == RELIEF:
                    # a middle rib, two lobes on each side that lean outwards, and the tip that curls over
                    lobes = [(0, 0, 0.60, 0.11), (-0.17, 0.03, 0.46, 0.10), (0.17, 0.03, 0.46, 0.10), (-0.30, 0.09, 0.28, 0.09), (0.30, 0.09, 0.28, 0.09)]            # turn, lower by, half height, half width
                    p, tip = [at(a + t, q, u + low) for t, low, _, _ in lobes], at(a, q * 1.14, u - 0.18)
                    pods(k, [(c[0], -c[1], c[2], r * wide, r * 0.17, long * tall, -90 * t) for c, (t, _, tall, wide) in zip(p, lobes)] + [(tip[0], -tip[1], tip[2], r * 0.21, r * 0.15, long * 0.13, 0)])
                else:
                    half, up = 0.26, (0.0, 0.30, 0.42)              # half width in radians; heights of the leaf, its tip bends outwards
                    e = [[at(a + side * half * t, q * g, u + 0.13 - v) for side in SIDES] for v, g, t in zip(up, (0.93, 1.02, 1.24), (1, 1, 0.6))]
                    k.face([e[0][0], e[0][1], e[1][1], e[1][0]]); k.face([e[1][0], e[1][1], e[2][1], e[2][0]])
        pods(k, [(x + s * r * 1.18, out + r * 0.16, z + h - cap * 0.3, r * 0.26, r * 0.2, cap * 0.13, 0) for s in SIDES])


def gable(k, z, w, h, out, b, field=0.05, curved=False, x=0.0):
    """Triangular or curved pediment on top of a ledge.  h: whole height, b: width of its cornice, field: how far the inner field stands out of the wall.  Returns the line of the inner edge."""
    if curved:                                                     # the cornice is cut upright at the ends and is there b / cos(slope) high
        t = b
        for _ in range(6):
            rise = h - t
            r = (w * w / 4 + rise * rise) / (2 * rise)
            t = b / math.sqrt(1 - (w / 2 / r) ** 2)
        a = math.asin(w / 2 / r)
        path = [(x + r * math.sin(q), z + h - r + r * math.cos(q)) for q in np.linspace(-a, a, pick(k, (32, 10, 5)) + 1)]
    else:
        t = b
        for _ in range(6):
            t = b * math.hypot(1, (h - t) / (w / 2))
        path = [(x - w / 2, z + t), (x, z + h), (x + w / 2, z + t)]
    pr = [(-b, field)] + [(a * b, max(o * out, field)) for a, o in pick(k, RAKE)[:-1]] + [(0, 0)]
    mould(k, path, pr, cut=(0, 1), caps=True)
    if k.level != FAR:
        for s in SIDES:                                            # closes the ends from below where they reach beyond the ledge
            facing(k, [(x + s * (w / 2 - 0.15), 0, z), (x + s * w / 2, 0, z), (x + s * w / 2, -pr[1][1], z), (x + s * (w / 2 - 0.15), -pr[1][1], z)], (0, 0, -1))
    top = [(x + (r - b) * math.sin(q), z + h - r + (r - b) * math.cos(q)) for q in np.linspace(-a, a, len(path))[1:-1]] if curved else [(x, z + h - t)]
    inner = Polygon([(x - w / 2, z), *top, (x + w / 2, z)])
    with k.at(0, -field, 0):
        front(k, inner)
    return inner


def stones(k, x, z, w, h, b, size, low, high, bevel=None, row=None):
    """Ring of cut stones around an opening with a half round top (w, h: size of the inner edge of the ring).  b: length of a stone, size: its width, row: height of the stones
    beside the opening, low, high: how far edge and middle of a stone stand out, bevel: width of the sloping edge; None: a flat pyramid"""
    if k.level == FAR:
        return
    r, zc = w / 2, z + h - w / 2
    n = round(math.pi * r / size) // 2 * 2 + 1                     # an odd number, so that one is the key stone
    quads = []
    for i in range(n):
        a, c = math.pi * i / n, math.pi * (i + 1) / n
        m = pick(k, (4, 1, 1))
        e = np.linspace(a, c, m + 1)
        quads.append([(x + q * math.cos(t), zc + q * math.sin(t)) for q, ts in ((r, e[::-1]), (r + b, e)) for t in ts])
    m = round((zc - z) / (row or size))
    for i in range(m):
        a, c = z + (zc - z) * i / m, z + (zc - z) * (i + 1) / m
        quads += [[(x + s * r, a), (x + s * (r + b), a), (x + s * (r + b), c), (x + s * r, c)] for s in SIDES]
    for q in quads:
        p = Polygon(q).buffer(-0.006, join_style="mitre")           # half the joint
        c = np.asarray(shapely.geometry.polygon.orient(p).exterior.coords)[:-1]
        mid = np.array(p.centroid.coords[0])
        top = np.asarray(shapely.geometry.polygon.orient(p.buffer(-bevel, join_style="mitre")).exterior.coords)[:-1] if bevel else None
        if top is not None and len(top) != len(c):
            top = c + (mid - c) * np.minimum(1, bevel * 1.4 / np.hypot(*(mid - c).T))[:, None]
        if top is not None:                                        # start both rings at corners that belong together
            top = np.roll(top, -int(np.argmin(np.hypot(*(top - c[0]).T))), 0)
        for i in range(len(c)):
            j = (i + 1) % len(c)
            A, B = (c[i][0], -low, c[i][1]), (c[j][0], -low, c[j][1])
            if low > 0.005:
                k.face([(c[i][0], 0, c[i][1]), (c[j][0], 0, c[j][1]), B, A])
            k.face([A, B, (mid[0], -high, mid[1])] if top is None else [A, B, (top[j][0], -high, top[j][1]), (top[i][0], -high, top[i][1])])
        if top is not None:
            with k.at(0, -high, 0):
                front(k, Polygon(top))


# ---- ornament (only in the relief picture unless it stands out more than 4 cm) ---------------------------------------------------------------
def _ball(n=12, m=7):
    a, b = np.meshgrid(np.linspace(0, 2 * math.pi, n + 1), np.linspace(-math.pi / 2, math.pi / 2, m + 1), indexing="ij")
    v = np.column_stack([(np.cos(a) * np.cos(b)).ravel(), (np.sin(a) * np.cos(b)).ravel(), np.sin(b).ravel()])
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij")
    q = (i * (m + 1) + j).ravel()
    low, high = j.ravel() > 0, j.ravel() < m - 1                     # at the poles one of the two triangles has no area
    return v, np.concatenate([np.column_stack([q, q + m + 1, q + m + 2])[low], np.column_stack([q, q + m + 2, q + 1])[high]])


BALL, EGG = _ball(), _ball(6, 3)                                   # for the picture, for the near mesh


def pods(k, items):
    """Leaves, fruit, beads: egg shapes [(x, out, z, half width, half depth, half height, roll in degrees), ...]"""
    v, f = BALL if k.level == RELIEF else EGG
    V, N, F = [], [], []
    for i, (x, out, z, a, b, c, roll) in enumerate(items):
        s, co = math.sin(math.radians(roll)), math.cos(math.radians(roll))
        R = np.array([[co, 0, s], [0, 1, 0], [-s, 0, co]])
        V.append((v * [a, b, c]) @ R + [x, -out, z]); N.append((v / [a, b, c]) @ R); F.append(f + i * len(v))
    n = np.concatenate(N)
    k.mesh(np.concatenate(V), np.concatenate(F), n=n / np.linalg.norm(n, axis=1)[:, None])


def garland(k, x0, x1, z, sag, r, out=0.0):
    """Festoon of leaves and fruit between two rosettes with hanging ends.  r: half thickness in the middle"""
    if k.level != RELIEF:
        return
    items, n = [], max(7, int(abs(x1 - x0) / (r * 0.62)))
    for i in range(n + 1):
        t = i / n
        q, x, y = r * (0.42 + 0.58 * math.sin(math.pi * t)), x0 + (x1 - x0) * t, z - 4 * sag * t * (1 - t)
        slope = math.degrees(math.atan2(-4 * sag * (1 - 2 * t), abs(x1 - x0))) * (1 if x1 > x0 else -1)
        items += [(x, out + q * 0.75, y, q * 0.5, q * 0.55, q * 0.5, 0)] if i % 3 == 0 else []                  # fruit
        items += [(x, out + q * 0.4, y + s * q * 0.55, q * 0.27, q * 0.42, q * 0.72, -slope * 0.5 + s * (38 if i % 2 else 62)) for s in SIDES]
    for x in (x0, x1):
        items += [(x + r * 0.55 * math.cos(a), out + r * 0.25, z + r * 0.55 * math.sin(a), r * 0.34, r * 0.4, r * 0.34, 0) for a in np.linspace(0, 2 * math.pi, 6)[:-1]] + [(x, out + r * 0.4, z, r * 0.3, r * 0.4, r * 0.3, 0)]
        items += [(x + 0.18 * r * (-1) ** i, out + r * 0.15, z - r * (1.15 + 0.7 * i), r * (0.40 - 0.05 * i), r * 0.4, r * 0.5, 0) for i in range(3)]
    pods(k, items)


def scrolls(k, x, z, w, h, out=0.0):
    """Frieze of running scrolls with leaves, mirrored about its middle"""
    if k.level != RELIEF:
        return
    m = max(1, round(w / 2 / (h * 1.05)))
    step, R, items = w / 2 / m, h * 0.40, []
    for s in SIDES:
        for i in range(m):
            up, cx, cz = 1 if i % 2 else -1, x + s * step * (i + 0.5), z + h / 2
            t = np.linspace(0, 1, 26)
            a, rr = math.pi * (1 - 2.5 * t), R * (1 - 0.72 * t)
            k.tube([(cx + s * q * math.cos(b), -out - 0.004, cz + up * q * math.sin(b)) for q, b in zip(rr, a)], h * (0.06 + 0.04 * t), 8)
            items.append((cx + s * R * 0.05, out + 0.014, cz, h * 0.13, h * 0.12, h * 0.13, 0))
            for b, q, l in ((2.2, 1.18, 0.16), (1.1, 1.12, 0.14), (0.1, 1.1, 0.16), (-1.0, 0.9, 0.13), (3.6, 0.8, 0.12)):           # leaves on the outside of the stem
                items.append((cx + s * R * q * math.cos(b), out + 0.004, cz + up * R * q * math.sin(b), h * 0.075, h * 0.08, h * l, s * up * (90 - math.degrees(b)) * -1 + s * 55))
    items += [(x, out + 0.01, z + h * 0.5, h * 0.13, h * 0.12, h * 0.36, 0)] + [(x + q * h * 0.17, out + 0.006, z + h * 0.52, h * 0.09, h * 0.09, h * 0.27, q * 32) for q in SIDES]
    pods(k, items)


def shell(k, x, z, w, h, out, lobes=11, ground=0.0):
    """Fan of ribs around a point on the lower edge; w: whole width, ground: how far the field on which it lies stands out of the wall"""
    if k.level != RELIEF:
        return
    if ground:
        with k.at(0, -ground, 0):
            return shell(k, x, z, w, h, out, lobes)
    for i in range(lobes):
        a = math.pi * (i + 0.5) / lobes
        e, u = np.array([w / 2 * math.cos(a), h * math.sin(a)]), np.linspace(0.1, 1, 9)
        size = math.pi * (w / 4 + h / 2) / lobes * 0.52                                                         # half the space of a rib at the rim
        k.tube([(x + e[0] * t, -out * (0.15 + 0.4 * math.sin(math.pi * t * 0.8)), z + e[1] * t) for t in u], size * (0.18 + 0.82 * u), 10)
        pods(k, [(x + e[0], out * 0.25, z + e[1], size, size * 0.8, size, 0)])
    pods(k, [(x, out * 0.6, z + h * 0.06, h * 0.17, out * 0.5, h * 0.17, 0)])


def wreath(k, x, z, r, out=0.0):
    """Ring of leaves with a ribbon"""
    if k.level != RELIEF:
        return
    n, items = 18, []
    for i in range(n):
        a = 2 * math.pi * i / n
        for s in (-1, 0, 1):
            q = r + s * r * 0.15
            items.append((x + q * math.cos(a + 0.1 * s), out + r * 0.08 * (1 - 0.5 * abs(s)), z + q * math.sin(a + 0.1 * s), r * 0.09, r * 0.09, r * 0.2, -math.degrees(a) + s * 28 * (1 if math.cos(a) > 0 else -1)))
    for s in SIDES:
        items += [(x + s * r * (0.3 + 0.27 * i), out + 0.005, z + r * (1.12 + 0.09 * math.sin(2.4 * i)), r * 0.19, r * 0.06, r * 0.07, s * (-20 + 35 * (i % 2))) for i in range(4)]
    pods(k, items)


def dome(k, x, z, a, b, profile, n):
    """Oval boss that looks at the street.  a, b: half axes, profile: [(share of the radius, out), ...] from the middle outwards"""
    v, f, N = [], [], []
    t = np.linspace(0, 2 * math.pi, n + 1)
    for (q0, o0), (q1, o1) in zip(profile[:-1], profile[1:]):
        l = math.hypot(o0 - o1, (q1 - q0) * a)
        for c, d in zip(t[:-1], t[1:]):
            i = len(v)
            for q, o, g in ((q0, o0, c), (q1, o1, c), (q1, o1, d), (q0, o0, d)):
                v.append((x + a * q * math.cos(g), -o, z + b * q * math.sin(g))); N.append((math.cos(g) * (o0 - o1) / l, -(q1 - q0) * a / l, math.sin(g) * (o0 - o1) / l))
            f += [(i, i + 1, i + 2)] + ([(i, i + 2, i + 3)] if q0 else [])
    k.mesh(v, f, n=N)


def cartouche(k, z, w, h, out, x=0.0):
    """Oval shield between scrolls, with a shell on top and leaves below"""
    if k.level == FAR:
        return
    a = w / 2
    if k.level == NEAR:                                            # a plate with the outline of the ornament (the picture gives it its carving) and the round shield on it
        half = [(0, 0), (.30, .09), (.62, .13), (.76, .25), (.66, .38), (.74, .52), (.90, .66), (.92, .80), (.74, .90), (.46, .88), (.32, .99), (0, 1.03)]
        raised(k, Polygon([(x + u * a, z + v * h) for u, v in half] + [(x - u * a, z + v * h) for u, v in half[-2:0:-1]]), out * 0.5)
        return dome(k, x, z + h / 2, a * 0.60, h * 0.40, [(q, o * out) for q, o in ((0, .97), (.58, .82), (.72, .60), (.80, .72), (.94, .68), (1, .5))], 10)
    ball = lambda x_, o, u, r, flat=0.8: (x_ * a, -o * out, u * h, r, r * flat, r)                                  # x_ in half widths, o in shares of `out`, u in shares of the height
    rod = lambda p, q, r0, r1: ("cap", p[0] * a, -p[1] * out, p[2] * h, q[0] * a, -q[1] * out, q[2] * h, r0, r1)
    spec = [(0, 0, h * 0.5, a * 0.74, out * 0.42, h * 0.44), (0, -out * 0.35, h * 0.50, a * 0.40, out * 0.60, h * 0.29)]                         # ground and shield
    rim = [(0.50 * math.cos(t), 0.52, 0.50 + 0.36 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)]
    spec += [rod(p, q, 0.017, 0.017) for p, q in zip(rim[:-1], rim[1:])]
    for s in SIDES:                                                # rolled edges: a large scroll above, a small one below, leaves outside
        spec += [ball(s * 0.66, 0.55, 0.76, 0.050), ball(s * 0.60, 0.50, 0.25, 0.038), rod((s * 0.68, .45, .70), (s * 0.80, .35, .52), 0.030, 0.022), rod((s * 0.80, .35, .52), (s * 0.62, .42, .30), 0.022, 0.028)]
        spec += [rod((s * 0.74, .3, .62), (s * 0.98, .15, .50), 0.026, 0.010), rod((s * 0.70, .3, .40), (s * 0.94, .15, .30), 0.022, 0.010), rod((s * 0.10, .4, .16), (s * 0.34, .3, .04), 0.024, 0.012)]
    spec += [rod((0, .50, .80), (0.36 * math.cos(t), .62, .82 + .15 * math.sin(t)), 0.018, 0.032) for t in np.radians([5, 48, 90, 132, 175])]     # shell
    spec += [rod((0, .4, .18), (0, .3, .03), 0.028, 0.016)]
    with k.at(x, 0, z):
        k.blobs(spec, 0.010, smooth=0.25, tris=None)


def head(k, x, z, r, out=0.0):
    """Medallion: a round frame with a head"""
    if k.level != RELIEF:
        return
    ring = [(x + r * math.sin(t), z - r * math.cos(t)) for t in np.linspace(0, -2 * math.pi, 41)]
    mould(k, ring, [(-0.045, 0), (-0.04, out + 0.02), (-0.02, out + 0.035), (0, out + 0.02), (0, 0)])
    pods(k, [(x, out + 0.01, z + r * 0.12, r * 0.30, 0.04, r * 0.38, 0), (x - r * 0.12, out, z + r * 0.2, r * 0.36, 0.035, r * 0.36, 0),                  # face, hair, nose, shoulders
             (x + r * 0.27, out + 0.012, z + r * 0.06, r * 0.08, 0.02, r * 0.1, 0), (x, out, z - r * 0.48, r * 0.42, 0.03, r * 0.24, 0)])


# ---- groups that several pieces share -------------------------------------------------------------------------------------------------------
def frieze(k, z, w, h):
    """Smooth stucco between a surround and the hood above it, the ground of the ornament"""
    if k.level == RELIEF:
        slab(k, 0, z, w, h, 0.012)


def dentils(k, z, w, h, out, pitch=0.12):
    """Row of small blocks under a hood"""
    if k.level == RELIEF:
        n = max(1, round(w / pitch))
        for i in range(n):
            slab(k, (i - (n - 1) / 2) * w / n, z, w / n * 0.55, h, out)


def bent(k, path, kind, h, out):
    """Ledge that follows a line which is not level; its ends are cut square"""
    pr = pick(k, LEDGES[kind])
    if pr:
        mould(k, path, [(u * h, o * out) for o, u in pr], caps=True)


def balustrade(k, z, w, h, pitch, d, out, base=0.07, post=0.18):
    """Blind balustrade below a window: foot, end posts and half round balusters.  The rail on top is the sill."""
    if k.level != FAR:
        frieze(k, z, w, h)
        for s in SIDES:
            slab(k, s * (w / 2 + post / 2), z, post, h, out)
        slab(k, 0, z, w, base, out)
        balusters(k, z + base, w, h - base, pitch, d)


# ==== the pieces ============================================================================================================================
@module("ecl_hood", cell=(2.8, 4.4), role="upper", tags=("eclectic", "rendered", "main", "upper"))
def _(k):
    line = outline(k, 0, 0.9, 1.07, 2.25)
    window(k, line, 0.15)
    surround(k, line, 0.2, 0.06)
    if k.level == RELIEF:                                          # apron with a curved lower edge
        raised(k, Polygon([(-0.53, 0.72), *((q, 0.36 - 0.05 * math.cos(math.pi * q / 0.53) - 0.02 * math.cos(3 * math.pi * q / 0.53)) for q in np.linspace(-0.53, 0.53, 31)), (0.53, 0.72)]), 0.03)
    garland(k, -0.34, 0.34, 0.62, 0.13, 0.055, 0.03)
    ledge(k, "sill", 0.78, 1.67, 0.12, 0.14)
    for s in SIDES:
        if k.level != FAR:
            bracket(k, s * 0.62, 0.4, 0.16, 0.38, 0.10, 0.05)
        bracket(k, s * 0.8, 3.05, 0.18, 0.57, 0.22, 0.06)
        garland(k, s * 0.60, 0, 3.53, 0.09, 0.06, 0.012)
    frieze(k, 3.35, 1.6, 0.27)
    dentils(k, 3.625, 1.5, 0.05, 0.10)
    ledge(k, "hood", 3.62, 2.2, 0.28, 0.32)


@module("ecl_pediment", cell=(2.8, 4.4), role="upper", tags=("eclectic", "rendered", "main", "rich"))
def _(k):
    line = outline(k, 0, 0.75, 1.15, 2.45)
    window(k, line, 0.15)
    surround(k, line, 0.06, 0.03, "edge")
    balustrade(k, 0.06, 1.6, 0.56, 0.2, 0.14, 0.08)
    ledge(k, "sill", 0.62, 2.0, 0.13, 0.14)
    for s in SIDES:
        pilaster(k, s * 0.74, 0.75, 0.24, 2.27, 0.08, 0.16, 0.14, 0.045)
        if k.level != FAR:
            slab(k, s * 0.76, 3.02, 0.26, 0.44, 0.05)
        bracket(k, s * 0.76, 3.02, 0.2, 0.44, 0.24, 0.08)
    frieze(k, 3.2, 1.3, 0.27)
    scrolls(k, 0, 3.265, 1.2, 0.19, 0.012)
    ledge(k, "hood", 3.46, 2.3, 0.2, 0.26)
    gable(k, 3.66, 2.4, 0.56, 0.34, 0.13, 0.06)
    shell(k, 0, 3.665, 0.62, 0.22, 0.05, 9, ground=0.06)


@module("ecl_segment", cell=(2.8, 4.4), role="upper", tags=("eclectic", "rendered", "upper", "top"))
def _(k):
    line = outline(k, 0, 0.9, 1.05, 2.2)
    window(k, line, 0.15, how=NEW, above=1)
    surround(k, line, 0.17, 0.06)
    ledge(k, "sill", 0.78, 1.57, 0.12, 0.14)
    frieze(k, 3.26, 1.5, 0.25)
    scrolls(k, 0, 3.29, 1.1, 0.19, 0.012)
    for s in SIDES:
        bracket(k, s * 0.72, 3.06, 0.2, 0.44, 0.22, 0.06)
    ledge(k, "hood", 3.5, 2.0, 0.12, 0.26)
    gable(k, 3.61, 2.1, 0.46, 0.32, 0.13, 0.05, curved=True)


@module("ecl_arch_ring", cell=(2.9, 4.4), role="upper", tags=("eclectic", "rendered", "upper", "main", "ashlar"))
def _(k):
    line = outline(k, 0, 0.9, 1.14, 2.25, 0.57)
    window(k, line, 0.15, transom=0.7, above=1)
    surround(k, line, 0.09, 0.05, "edge")
    stones(k, 0, 0.9, 1.14 + 2 * 0.09, 2.25 + 0.09, 0.27, 0.21, pick(k, (0.012, 0, 0)), 0.08)
    course(k, "sill", 0.74, 0.16, 0.14, 2.9)
    if k.level != FAR:
        bracket(k, 0, 3.02, 0.32, 0.60, 0.18, 0.09, taper=0.72)
        ledge(k, "impost", 3.61, 0.42, 0.08, 0.05, body=0.16)


@module("ecl_arch_hood", cell=(2.8, 4.4), role="upper", tags=("eclectic", "rendered", "upper", "top"))
def _(k):
    line = outline(k, 0, 0.9, 1.0, 2.2, 0.5)
    window(k, line, 0.15, how=NEW)
    surround(k, line[1:-1], 0.17, 0.06)
    ledge(k, "sill", 0.76, 1.72, 0.14, 0.15)
    for s in SIDES:
        if k.level != FAR:
            slab(k, s * 0.61, 0.9, 0.22, 1.62, 0.025)
        column(k, s * 0.64, 0.9, 0.15, 1.62, 0.10, 0.16, 0.10)
        ledge(k, "impost", 2.52, 0.28, 0.12, 0.04, s * 0.64, 0.09)
    if k.level != FAR:
        bracket(k, 0, 2.98, 0.2, 0.31, 0.14, 0.08, taper=0.75)
    ledge(k, "hood", 3.44, 1.95, 0.22, 0.26)


@module("ecl_frame", cell=(2.8, 4.4), role="upper", tags=("eclectic", "rendered", "top", "plain"))
def _(k):
    window(k, outline(k, 0, 0.9, 1.03, 2.05), 0.15)
    eared(k, 0.9, 1.03, 2.05, 0.22, 0.05, 0.06)
    ledge(k, "sill", 0.79, 1.51, 0.11, 0.13)
    ledge(k, "hood", 3.17, 1.62, 0.13, 0.13)


@module("ecl_cartouche", cell=(2.5, 4.4), role="upper", tags=("eclectic", "rendered", "brick", "upper", "top", "1890s"))
def _(k):
    window(k, outline(k, 0, 0.9, 1.08, 2.15), 0.15, how=NEW, above=1)
    eared(k, 0.9, 1.08, 2.15, 0.2, 0.06, 0.08, drop=0.42, scoop=True)
    ledge(k, "sill", 0.79, 1.52, 0.11, 0.13)
    frieze(k, 3.24, 1.3, 0.24)
    cartouche(k, 3.04, 0.56, 0.52, 0.13)
    for s in SIDES:
        garland(k, s * 0.31, s * 0.60, 3.41, 0.07, 0.05, 0.012)
    t = np.linspace(-1, 1, pick(k, (21, 9, 3)))
    bent(k, [(-0.675, 3.46), *((0.36 * q, 3.46 + 0.075 * (1 + math.cos(math.pi * q))) for q in t), (0.675, 3.46)], "hood", 0.12, 0.18)


def paired(k):
    """Two windows in one frame: the part that both pieces with pairs share"""
    for s in SIDES:
        window(k, outline(k, s * 0.62, 0.9, 0.92, 2.25), 0.15, how=NEW, above=1)
    surround(k, outline(k, 0, 0.9, 2.16, 2.25), 0.2, 0.06)
    if k.level == RELIEF:
        slab(k, 0, 0.9, 0.32, 2.25, 0.02)
    pilaster(k, 0, 0.9, 0.24, 2.25, 0.06, 0.18, 0, 0.04)
    ledge(k, "sill", 0.78, 2.7, 0.12, 0.14)


@module("ecl_pair_hood", cell=(4.2, 4.4), role="upper", tags=("eclectic", "rendered", "pair", "main", "upper", "top"))
def _(k):
    paired(k)
    frieze(k, 3.34, 2.5, 0.32)
    scrolls(k, 0, 3.375, 2.25, 0.25, 0.012)
    for s in SIDES:
        bracket(k, s * 1.28, 3.05, 0.2, 0.6, 0.22, 0.06)
    dentils(k, 3.655, 2.4, 0.05, 0.10)
    ledge(k, "hood", 3.65, 3.3, 0.28, 0.32)


@module("ecl_pair_segment", cell=(4.2, 4.4), role="upper", tags=("eclectic", "rendered", "pair", "main", "rich"))
def _(k):
    paired(k)
    for s in SIDES:
        bracket(k, s * 1.26, 3.04, 0.22, 0.44, 0.24, 0.06)
    frieze(k, 3.34, 2.5, 0.13)
    ledge(k, "hood", 3.46, 2.95, 0.14, 0.26)
    gable(k, 3.6, 3.05, 0.60, 0.34, 0.14, 0.05, curved=True)
    shell(k, 0, 3.605, 2.1, 0.37, 0.05, 17, ground=0.03)


@module("ecl_pair_frame", cell=(4.6, 4.4), role="upper", tags=("eclectic", "rendered", "pair", "plain", "upper", "top"))
def _(k):
    """Two plain windows side by side, for houses whose ground floor has broad axes."""
    for s in SIDES:
        window(k, outline(k, s * 1.15, 0.9, 1.05, 2.15), 0.15)
        with k.at(s * 1.15, 0, 0):
            surround(k, outline(k, 0, 0.9, 1.05, 2.15), 0.18, 0.05)
            ledge(k, "sill", 0.79, 1.5, 0.11, 0.13)
            ledge(k, "hood", 3.23, 1.56, 0.12, 0.12)


@module("ecl_bifora", cell=(3.06, 5.0), role="upper", tags=("eclectic", "ashlar", "main", "upper", "rich"))
def _(k):
    lights = [outline(k, s * 0.41, 0.9, 0.6, 2.05, 0.3) for s in SIDES]
    for line in lights:
        window(k, line, 0.2, transom=0, sashes=1)
    if k.level == RELIEF:
        for line in lights:
            surround(k, line, 0.07, 0.03, "edge")
        raised(k, Polygon(outline(k, 0, 0.9, 1.95, 2.78, 0.975)).difference(shapely.union_all([Polygon(q) for q in lights])), 0.01)
    surround(k, outline(k, 0, 0.9, 1.95 - 0.2, 2.78 - 0.1, 0.875), 0.1, 0.05, pick(k, ("moulded", "edge", "edge")))
    stones(k, 0, 0.9, 1.95, 2.78, 0.36, 0.18, pick(k, (0.03, 0, 0)), 0.065, 0.03, row=0.36)
    for x, w in ((0, 0.15), (-0.79, 0.12), (0.79, 0.12)):
        column(k, x, 0.9, w, 1.74, 0.09, 0.2, 0.12)
    head(k, 0, 3.32, 0.2)
    ledge(k, "sill", 0.76, 2.2, 0.14, 0.14)


@module("ecl_arcade_blind", cell=(4.6, 4.2), role="upper", tags=("eclectic", "brick", "pair", "upper", "top"))
def _(k):
    for s in SIDES:
        line = outline(k, s * 1.3, 0.9, 1.05, 2.15, 0.525)
        window(k, line, 0.15, how=NEW, above=1)
        surround(k, line[1:-1], 0.18, 0.06)
        if k.level != FAR:
            slab(k, s * 0.625, 0.9, 0.3, 1.5, 0.05); slab(k, s * 1.915, 0.9, 0.18, 1.5, 0.05)
        ledge(k, "impost", 2.4, 0.38, 0.13, 0.04, s * 0.625, 0.06); ledge(k, "impost", 2.4, 0.26, 0.13, 0.04, s * 1.915, 0.06)
    niche = outline(k, 0, 0.9, 0.95, 2.05, 0.475)
    surround(k, niche[1:-1], 0.18, 0.06)
    if k.level == RELIEF:                                          # a hole of its own is not possible: the shader knows two for each piece
        raised(k, Polygon(niche).intersection(shapely.box(-1, 2.46, 1, 4)), 0.01)
        slab(k, 0, 2.4, 0.95, 0.1, 0.04)
    head(k, 0, 2.70, 0.17)
    ledge(k, "sill", 0.76, 4.0, 0.14, 0.14)


@module("ecl_bare", cell=(2.8, 4.4), role="upper", special="stone", tags=("eclectic", "rendered", "bare", "main", "upper", "top"))
def _(k):
    window(k, outline(k, 0, 0.9, 1.07, 2.15), 0.12, how=NEW, above=1, reveal="wall")
    if k.level != FAR:
        with k.use("frame"):                                       # box of a roller shutter, added after 1960
            slab(k, 0, 2.89, 1.07, 0.16, -0.035, -0.12)
        with k.use("stone"):
            slab(k, 0, 0.84, 1.23, 0.06, 0.06)


@module("ecl_attic", cell=(2.8, 1.9), role="attic", tags=("eclectic", "attic"))
def _(k):
    a, z, h = 0.95 / 2, 0.55, 0.8
    window(k, outline(k, 0, z, 2 * a, h), 0.15, transom=0)
    surround(k, [(0, z), (-a, z), (-a, z + h), (a, z + h), (a, z), (0, z)], 0.14, 0.04)
    for s in SIDES:
        wreath(k, s * 0.95, 0.88, 0.2)


@module("ecl_brick_window", cell=(2.6, 4.1), role="upper", tags=("eclectic", "brick", "main", "upper", "top"))
def _(k):
    z, w, h, rise, long, short = 0.95, 1.0, 1.95, 0.16, 0.30, 0.17
    line = outline(k, 0, z, w, h, rise)
    window(k, line, 0.15, how=NEW)
    if k.level != FAR:
        hole, spring, n = Polygon(line), z + h - rise, 6             # six blocks on each side, long and short in turn
        rows = [shapely.box(-w / 2 - b, z + (spring - z) * i / n, w / 2 + b, z + (spring - z) * (i + 1) / n) for i in range(n) for b in [short if i % 2 else long]]
        arch = Polygon([(-w / 2 - long, spring), *[(x * (1 + 2 * short / w), y + short) for x, y in line[1:-1]], (w / 2 + long, spring)]).union(shapely.box(-w / 2 - long, spring, w / 2 + long, spring + 0.2))
        if k.level == RELIEF:
            for q in (*rows, arch):
                raised(k, q.buffer(-0.006, join_style="mitre").difference(hole), 0.04)
        else:
            raised(k, shapely.union_all([*rows, arch]).difference(hole), 0.04)
        surround(k, line, 0.05, 0.055, "edge")
    ledge(k, "sill", 0.81, 1.6, 0.14, 0.13)
    if k.level != FAR:
        bracket(k, 0, 2.8, 0.24, 0.42, 0.12, 0.08, taper=0.8)
    ledge(k, "hood", 3.24, 1.45, 0.16, 0.20)


@module("ecl_plain", cell=(2.7, 3.9), role="upper", tags=("eclectic", "rendered", "plain", "main", "upper", "top"))
def _(k):
    line = outline(k, 0, 1.05, 1.1, 1.75)
    window(k, line, 0.15)
    surround(k, line, 0.15, 0.03, "flat")
    ledge(k, "sill", 0.95, 1.42, 0.1, 0.11)
    ledge(k, "hood", 2.95, 1.55, 0.12, 0.09)


@module("pal_order", cell=(3.8, 5.4), role="upper", tags=("palace", "upper", "main", "top"))
def _(k):
    line = outline(k, 0, 0.9, 1.4, 2.9, 0.7)
    window(k, line, 0.25, transom=0.68)
    surround(k, line, 0.24, 0.09)
    ledge(k, "sill", 0.74, 1.9, 0.16, 0.16)
    for s in SIDES:
        column(k, s * 1.53, 0, 0.5, 5.4, 0.26, 0.62, 0.35, leaves=True)               # 9 cm nearer than in the description, so that the capitals stay in the cell
    if k.level != FAR:
        bracket(k, 0, 3.72, 0.3, 0.45, 0.20, 0.10, taper=0.75)
    ledge(k, "hood", 4.35, 2.1, 0.2, 0.22)


@module("pal_pediment", cell=(3.4, 5.0), role="upper", tags=("palace", "main", "upper"))
def _(k):
    line = outline(k, 0, 0.95, 1.3, 2.5)
    window(k, line, 0.2)
    surround(k, line, 0.07, 0.04, "edge")
    balustrade(k, 0.12, 1.7, 0.66, 0.22, 0.16, 0.10)
    ledge(k, "sill", 0.78, 2.1, 0.17, 0.18)
    for s in SIDES:
        column(k, s * 0.86, 0.95, 0.26, 2.7, 0.16, 0.28, 0.18, leaves=True)
    ledge(k, "hood", 3.65, 2.55, 0.24, 0.30)
    gable(k, 3.89, 2.65, 0.62, 0.40, 0.15, 0.08)
    shell(k, 0, 3.90, 0.7, 0.25, 0.06, 9, ground=0.08)
