"""Hotel Astoria, Kossuth Lajos utca 19-21 / Múzeum körút 1 (Rezső Hikisch and Emil Ágoston, 1912-1914): corner house of brown-grey stone, arcade of square pillars, balcony all around, giant pilasters,
top storey with round-headed windows, mansard roof of slate.

Sources: outline from the map (w241524013): 40.8 m to Kossuth Lajos utca, 19.9 m to Múzeum körút, 21.5 m to Magyar utca. Heights and axes from two photographs solved together with the length of the front:
12akd, 8 April 2023 (képek4, middle of the front) and Derbrauni, 16 July 2025 (01, from the crossing); error of the fit up to 20 pixels, that is about half a metre.
Details: 12akd 2023 (képek1, 3, 5: corner to Magyar utca, café), Globetrotter19 2016 (side to Múzeum körút), Cabeza2000, September 2024 (present state).
Guessed: depth of the arcade (3.4 m), number of axes to Magyar utca (four are seen), the yard sides, form of the roof towards the yard. The name in metal letters on the frieze and on the roof is left out.

Frame: origin in the middle of the front to Kossuth Lajos utca, which lies in y = 0 and looks to -y (north-north-west). Left (-x) lies Múzeum körút, right Magyar utca.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

ID = "w241524013"
FRONT = 341.5
E, N = 1457.520, -422.980
RING = [(20.4, 0.0), (19.0, 21.49), (7.0, 20.47), (7.5, 14.0), (4.5, 13.9), (4.1, 20.05), (-1.3, 20.0), (-1.5, 15.46), (-7.8, 15.75), (-7.7, 19.85), (-21.2, 19.92), (-20.4, 0.0)]
SPLIT, OUT = 24.35, 0.25                                                                        # the right part of the front begins here (from the left end) and stands forward
EAST = [3.65, 8.14, 12.63, 17.12, 21.61]
WEST = [27.5, 32.35, 37.2]
KORUT = [2.15, 6.75, 11.35, 15.95]
MAGYAR = [3.7, 8.4, 13.1, 17.8]
HEAD, SLAB, STR, FRIEZE, WALK, TOP, EAVE = 3.65, 4.55, 8.5, 19.0, 20.15, 23.65, 24.6
W1, W2, W3, W4, W5 = (4.6, 7.3), (8.75, 11.25), (13.2, 15.1), (16.35, 18.6), (20.25, 22.65)
DEEP = 3.4                                                                                      # depth of the arcade


def materials(k):
    k.material("stone", "#776d60", pattern="ashlar", size=(1.05, 0.46), line=0.008, color2="#5c5243", vary=0.26)
    k.material("banded", "#73695c", pattern="ashlar", size=(2.2, 0.55), line=0.03, color2="#4d4438", vary=0.22)
    k.material("flutes", "#776d60", pattern="planks", size=(0.2, 40.0), line=0.045, color2="#5e5445", vary=0.18)
    k.material("trim", "#71675a", vary=0.2)
    k.material("carved", "#665d50", vary=0.24)
    k.material("balus", "#73695b", pattern="planks", size=(0.24, 3.0), line=0.075, color2="#3b342b", vary=0.1)
    k.material("glass", "#4a5258", rough=0.1, kind="window", pattern="panes", size=(0.74, 0.92), color2="#d9d6ce", line=0.085, lit=0.5)
    k.material("shop", "#25282a", rough=0.07, kind="window", pattern="panes", size=(1.7, 2.2), color2="#5b3a24", line=0.07, lit=1.0)
    k.material("inner", "#2e3132", rough=0.1, kind="window", pattern="panes", size=(1.5, 2.5), color2="#4a4038", line=0.09, lit=0.8)
    k.material("wood", "#1f2823", rough=0.45, vary=0.08)
    k.material("canopy", "#2b2d2e", rough=0.4, metal=0.4, vary=0.06)
    k.material("iron", "#2a2b2c", rough=0.55, metal=0.4)
    k.material("bars", "#2a2b2c", rough=0.55, metal=0.4, pattern="lattice", size=(0.13, 1.0), line=0.028)
    k.material("floor", "#8f8a80", pattern="paving", size=(0.6, 0.6), line=0.01, vary=0.12)
    k.material("slate", "#494948", rough=0.69, pattern="diamond", size=(0.4, 0.46), line=0.03, color2="#444443", color3="#4e4e4d", vary=0.14)
    k.material("sheet", "#6b7175", rough=0.5, metal=0.4, vary=0.1)
    k.material("rear", "#b0a58f", vary=0.14)
    k.material("flat", "#7e8184", rough=0.8, vary=0.12)
    k.material("chimney", "#8a6a57", pattern="brick", size=(0.29, 0.08), line=0.01, vary=0.16)
    k.material("lantern", "#ffd9a0", kind="light")


def windows(k, xs, a, b, tall=True):
    """Wall from the first floor to the main cornice between a and b, with five windows on each axis."""
    ops = []
    for x in xs:
        for (z0, z1), w in ((W1, 1.45), (W2, 1.5), (W3, 1.45), (W4, 1.45)):
            ops.append((rect(x, z0, w, z1 - z0)[0], "glass"))
        ops.append((v.arch(x, W5[0], 1.5, W5[1] - W5[0], "glass", 5)[0] if k.lod < 2 else rect(x, W5[0], 1.5, 2.3)[0], "glass"))
    low = [o for o in ops if o[0].bounds[1] < STR]
    with k.use("banded"):
        v.wall(k, 0, 0, low, 0.28, outline=s8.box_poly(a, HEAD, b, STR), reveal="trim")
    with k.use("stone"):
        v.wall(k, 0, 0, [o for o in ops if o not in low], 0.28, outline=s8.box_poly(a, STR, b, EAVE + 0.06), reveal="trim")


def order(k, xs, a, b, single):
    """Giant pilasters over three storeys. single: one broad fluted pilaster between two axes, otherwise two plain strips with a dark groove between them."""
    edges = [a, *[(p + q) / 2 for p, q in zip(xs[:-1], xs[1:])], b]
    half = 1.17                                                     # half width of the field that holds the windows
    fields = []
    for i, m in enumerate(edges):
        lo = a if i == 0 else xs[i - 1] + half
        hi = b if i == len(edges) - 1 else xs[i] - half
        if hi - lo > 0.5:
            fields.append((lo, hi))
    top = FRIEZE if k.lod < 2 else FRIEZE
    for lo, hi in fields:
        parts = [(lo + 0.12, hi - 0.12)] if single else [(lo, (lo + hi) / 2 - 0.09), ((lo + hi) / 2 + 0.09, hi)] if hi - lo > 1.6 else [(lo, hi)]
        for p, q in parts:
            with k.use("flutes" if single else "stone"):
                s8.block(k, p, q, STR + 0.2, top, 0.16) if k.lod < 2 else v.plane(k, s8.box_poly(p, STR + 0.2, q, top), -0.12)
            if not k.lod:
                with k.use("carved"):
                    s8.block(k, p - 0.05, q + 0.05, FRIEZE - 0.42, FRIEZE - 0.08, 0.24)
                with k.use("trim"):
                    s8.block(k, p - 0.05, q + 0.05, STR + 0.2, STR + 0.5, 0.22)


def details(k, xs):
    """What belongs to each axis: balustrade, sills, reliefs, small balcony."""
    if k.lod == 2:
        return
    for j, x in enumerate(xs):
        with k.use("balus"):
            v.plane(k, s8.box_poly(x - 0.95, STR + 0.2, x + 0.95, STR + 0.86), -0.3, (x - 0.95, 0))
        with k.use("trim"):
            s8.block(k, x - 1.02, x + 1.02, STR + 0.84, STR + 0.98, 0.36)
            k.box(1.95, 0.75, 0.24, x, -0.37, W4[0] - 0.26, bottom=True)
            if not k.lod:
                for s in (-1, 1):
                    s8.block(k, x + s * 0.95 - 0.1, x + s * 0.95 + 0.1, STR + 0.2, STR + 0.84, 0.34)
                    s8.strip(k, 0.24, x + s * 0.8, W4[0] - 0.95, 0.7, 0.6, ((0.25, 0), (0.4, 0.45), (1, 0.85), (1, 1)))
                s8.sill(k, x, W3[0], 1.8, 0.18, 0.12)
        if not k.lod:
            with k.use("carved"):
                s8.relief(k, v.rounded(x, 11.95, 1.0, 0.85, 7), 0.12)
                s8.relief(k, v.rounded(x, 15.6, 1.15, 0.6, 7), 0.12)
                s8.relief(k, v.rounded(x, 12.15, 0.42, 0.6, 5), 0.22)
        v.rail(k, [(x - 0.92, 0), (x - 0.92, -0.7), (x + 0.92, -0.7), (x + 0.92, 0)], 0.92, W4[0], "bars", "iron", 0.05)


def pillars(k, xs, a, b, wide=1.42):
    """Arcade: openings between square pillars, behind it a floor, a ceiling and a wall of glass. xs: the middles of the openings."""
    if k.lod == 2:
        with k.use("stone"):
            v.plane(k, s8.box_poly(a, v.FOOT, b, HEAD))
        with k.use("inner"):
            for x in xs:
                v.plane(k, s8.box_poly(x - wide / 2, 0, x + wide / 2, HEAD - 0.2), -0.05, (x, 0), k.rng.random())
        return
    cuts = [a] + [q for x in xs for q in (x - wide / 2, x + wide / 2)] + [b]
    with k.use("stone"):
        for p, q in zip(cuts[::2], cuts[1::2]):
            if q - p > 0.05:
                w = q - p
                y1 = 0.85
                for face in ([(p, 0), (q, 0)], [(q, 0), (q, y1)], [(q, y1), (p, y1)], [(p, y1), (p, 0)]):
                    (x0, y0), (x1_, y1_) = face
                    k.face([(x0, y0, v.FOOT), (x1_, y1_, v.FOOT), (x1_, y1_, HEAD), (x0, y0, HEAD)])
        for x in xs:                                                # underside of the beams
            k.face([(x - wide / 2, 0, HEAD), (x - wide / 2, 0.85, HEAD), (x + wide / 2, 0.85, HEAD), (x + wide / 2, 0, HEAD)])


def arcade(k):
    """Floor, ceiling and inner walls of the arcade around the corner."""
    if k.lod == 2:
        return
    x0, x1 = -20.4, -20.4 + SPLIT
    lx = lambda y: -20.4 - 0.8 * y / 19.92                          # line of the front to Múzeum körút
    d = DEEP
    ring = [(lx(0) + 0.02, 0.02), (x1, 0.02), (x1, d), (lx(d) + d, d), (lx(19.9) + d, 19.9), (lx(19.9) + 0.02, 19.9)]
    with k.use("floor"):
        k.flat(ring, 0.03)
    with k.use("trim"):
        k.flat(ring, HEAD - 0.02, up=False)
    walls = [((lx(19.9) + d, 19.9), (lx(d) + d, d)), ((lx(d) + d, d), (x1, d))]
    for p, q in walls:
        with k.along(p, q) as L:
            with k.use("stone"):
                v.plane(k, s8.box_poly(0, v.FOOT, L, HEAD))
            n = round(L / 2.25)
            with k.use("inner"):
                for x in v.spread(0, L, n):
                    v.plane(k, s8.box_poly(x - 0.75, 0.1, x + 0.75, 2.9), -0.05, (x - 0.75, 0.1), k.rng.random())
    with k.use("stone"):
        k.face([(x1, d, v.FOOT), (x1, 0, v.FOOT), (x1, 0, HEAD), (x1, d, HEAD)])
        k.face([(lx(19.9), 19.9, v.FOOT), (lx(19.9) + d, 19.9, v.FOOT), (lx(19.9) + d, 19.9, HEAD), (lx(19.9), 19.9, HEAD)])
    for x in (-15.0, -7.0, 1.0):
        k.lamp(x, 1.8, 3.2, 5)


def cafe(k, xs, a, b, w=3.5):
    """Ground floor with large windows in frames of dark wood between stone pillars, a dark band above them for the name (left empty)."""
    ops = [(rect(x, 0.5, w, HEAD - 0.75)[0], "shop") for x in xs]
    with k.use("stone"):
        v.wall(k, 0, 0, ops, 0.25, outline=s8.box_poly(a, v.FOOT, b, HEAD), reveal="wood")
    if k.lod == 2:
        return
    with k.use("wood"):
        s8.block(k, a + 0.5, b - 0.5, HEAD - 0.15, SLAB - 0.35, 0.14)
        for x in xs:
            if not k.lod:
                for q in (x - w / 2 + 0.05, x - w / 6, x + w / 6, x + w / 2 - 0.05):
                    k.box(0.1, 0.1, HEAD - 0.75, q, 0.2, 0.5, top=False)
                k.box(w, 0.1, 0.1, x, 0.2, 2.45, bottom=True)
            s8.block(k, x - w / 2 - 0.1, x + w / 2 + 0.1, 0.05, 0.5, 0.06)


def street(k, L, parts):
    """One street front in the wall frame. parts: list of (axes, from, to, single pilasters, forward by)."""
    for xs, a, b, single, out in parts:
        with k.at(0, -out, 0):
            windows(k, xs, a, b)
            order(k, xs, a, b, single)
            details(k, xs)


def ring_path(d, y0=0.0):
    """Line around the three street fronts from Múzeum körút over Kossuth Lajos utca to Magyar utca, d metres outside of the wall."""
    s = -20.4 + SPLIT
    return [(-21.2 - d, 19.92), (-20.4 - d, -d), (s, -d), (s, -OUT - d), (20.4 + d, -OUT - d), (19.0 + d, 21.49)]


def bands(k):
    """Balcony around the house, string course, frieze, walk before the top storey, main cornice."""
    with k.use("trim"):
        for z, h, d in ((SLAB - 0.26, 0.26, 0.95), (WALK - 0.3, 0.3, 0.85)):
            if k.lod < 2:
                k.sweep([(-0.3, 0), (d - 0.12, 0), (d - 0.06, h * 0.35), (d, h * 0.45), (d, h), (-0.3, h)], ring_path(0), z=z)
            else:
                k.sweep([(0, 0), (d, 0), (d, h), (0, h)], ring_path(0), z=z)
        if k.lod < 2:
            v.course(k, ring_path(0), STR - 0.2, 0.42, 0.24)
            k.sweep([(0.17, 0), (0.17, 0.85), (0.3, 0.9)] if not k.lod else [(0.17, 0), (0.17, 0.9)], ring_path(0), z=FRIEZE, caps=False)
            if not k.lod:
                k.sweep([(0, 0), (0.12, 0.03), (0.12, 0.14), (0, 0.18)], ring_path(0), z=TOP - 0.15)
        v.crown(k, ring_path(0), TOP, EAVE - TOP, 0.95, 1.15 if not k.lod else 0.0, w=0.34)
    # iron railings
    v.rail(k, ring_path(0.88), 0.95, SLAB, "bars", "iron", 0.06)
    v.rail(k, ring_path(0.78), 0.98, WALK, "bars", "iron", 0.06)


def entrance(k):
    """Doors of the hotel on the last axis of the left part under a flat canopy."""
    x = EAST[-1] - 20.4
    if k.lod == 2:
        return
    with k.use("canopy"):
        k.box(5.4, 2.5, 0.42, x + 0.4, -1.25, HEAD - 0.35, bottom=True)
        if not k.lod:
            for s in (-1, 1):
                k.beam((x + 0.4 + s * 2.4, -2.2, HEAD), (x + 0.4 + s * 2.4, 0, HEAD + 0.85), 0.05)
    k.lamp(x + 0.4, -1.4, HEAD - 0.7, 8)


def roof(k):
    """Mansard of slate with dormers, above it a flatter roof with a ridge along each wing."""
    foot = [(19.0, 21.49), (-21.2, 19.92), (-20.4, 0.0), (20.4, -OUT)]
    z0, z1, zr = EAVE + 0.02, 28.1, 34.2                                                          # ridge: both its ends in the photograph of 2025 (Derbrauni) agree with 34.2, the height data say 32.8
    line = [(-21.2, 19.92), (-20.4, 0.0), (20.4, -OUT), (19.0, 21.49)]                          # the three street sides
    inn = lambda d: [(-21.2 + 0.0 + d, 19.92), (-20.4 + d, d), (20.4 - d - 0.02 * d, d - OUT), (19.0 - d, 21.49)]
    e0 = 0.25 if k.lod < 2 else 0.01
    a, b, c = inn(e0), inn(1.75), inn(7.6)
    with k.use("slate"):
        for low, high, za, zb in ((a, b, z0, z1), (b, c, z1, zr)):
            for i in range(3):
                k.face([(*low[i], za), (*low[i + 1], za), (*high[i + 1], zb), (*high[i], zb)])
    with k.use("sheet"):
        if k.lod < 2:
            p = [(x, y) for x, y in b]
            k.sweep([(0.12, -0.12), (0.16, 0.02), (0.0, 0.1), (-0.05, 0.0)], p, z=z1)
            k.sweep([(-0.3, 0), (0.05, 0), (0.05, 0.12), (-0.3, 0.14)], line, z=EAVE - 0.02)
    # slopes towards the yard
    e = [(-21.2 + 13.4, 19.92), (-20.4 + 13.4, 13.8), (20.4 - 13.2, 13.8), (19.0 - 12.0, 21.49)]
    ze = 25.0
    with k.use("flat"):
        for i in range(3):
            k.face([(*c[i], zr), (*c[i + 1], zr), (*e[i + 1], ze), (*e[i], ze)])
        k.flat([(-7.8, 13.7), (-1.4, 13.7), (-1.4, 15.6), (-7.8, 15.7)], ze - 0.03)
        k.flat([(-1.5, 13.7), (4.4, 13.7), (4.1, 20.05), (-1.3, 20.0)], 24.0)
    # fire walls at both ends, walls of the yard
    with k.use("rear"):
        def end(p, q, prof):
            with k.along(p, q):
                v.plane(k, prof)
        end((-21.2 + 13.4, 19.92), (-21.2, 19.92), [(0, v.FOOT), (13.4, v.FOOT), (13.4, z0), (13.4 - e0, z0), (11.65, z1), (5.8, zr), (0, ze)])
        end((19.0, 21.49), (7.0, 21.49), [(0, v.FOOT), (12.0, v.FOOT), (12.0, ze), (7.6, zr), (1.75, z1), (e0, z0), (0, z0)])
    inside = [((7.0, 21.49), (7.3, 13.8)), ((7.3, 13.8), (4.4, 13.8)), ((4.4, 13.8), (4.1, 20.05)), ((4.1, 20.05), (-1.3, 20.0)), ((-1.3, 20.0), (-1.5, 15.6)), ((-1.5, 15.6), (-7.8, 15.7)), ((-7.8, 15.7), (-7.8, 19.92))]
    for p, q in inside:
        up = 24.0 if q[1] > 19 and abs(q[0]) < 5 or p[1] > 19 and abs(p[0]) < 5 else ze      # the small wing is lower
        v.plain(k, p, q, up, max(1, round(math.dist(p, q) / 3.2)), (1.2, 4.9, 8.8, 12.6, 16.4, 20.2), 1.2, 2.0, mat="rear")
    with k.use("rear"), k.along((4.4, 13.8), (-1.5, 13.8)) as L:
        v.plane(k, s8.box_poly(0, 23.9, L, ze + 0.05))
    dormers(k, line, z0)
    v.chimneys(k, [(-9.0, 9.5), (2.0, 9.4), (12.0, 9.6), (-12.0, 15.0, 90), (11.0, 16.0, 90)], 28.4, 3.6, 0.8, 1.9)


def dormers(k, line, z0):
    fronts = [(line[0], line[1], KORUT), (line[1], line[2], [*EAST, *WEST]), (line[2], line[3], MAGYAR)]
    if k.lod == 2:
        for p, q, xs in fronts:
            with k.along(p, q), k.use("glass"):
                for x in xs:
                    v.plane(k, [(x - 0.55, z0 + 0.5), (x + 0.55, z0 + 0.5), (x + 0.55, z0 + 1.9), (x - 0.55, z0 + 1.9)], 0.35)
        return
    for p, q, xs in fronts:
        with k.along(p, q):
            for x in xs:
                y, w, h = 0.36, 1.3, 1.45
                n = 6 if not k.lod else 2
                t = np.linspace(0, math.pi, n + 1)
                top = [(x + w / 2 * math.cos(u), z0 + 0.45 + h + 0.5 * math.sin(u)) for u in t]
                face = Polygon([(x - w / 2, z0 + 0.45), (x + w / 2, z0 + 0.45), *top])
                hole = s8.box_poly(x - 0.46, z0 + 0.6, x + 0.46, z0 + 0.4 + h)
                with k.use("sheet"):
                    v.plane(k, face, y)
                    ring = [(x + w / 2, z0 + 0.45), *top, (x - w / 2, z0 + 0.45)]
                    for (xa, za), (xb, zb) in zip(ring[:-1], ring[1:]):
                        ya, yb = 0.25 + (za - z0) * 1.5 / 3.4 + 0.3, 0.25 + (zb - z0) * 1.5 / 3.4 + 0.3
                        k.face([(xa, y, za), (xa, ya, za), (xb, yb, zb), (xb, y, zb)])
                with k.use("glass"):
                    v.plane(k, hole, y - 0.04, (x - 0.46, z0 + 0.6), k.rng.random())


def far_lines(k, L, out=0.0):
    """Level 2: the balconies and the main cornice only as darker lines."""
    if k.lod == 2:
        with k.at(0, -out, 0), k.use("carved"):
            for z0, z1 in ((SLAB - 0.4, SLAB), (WALK - 0.45, WALK), (TOP + 0.3, EAVE + 0.02)):
                v.plane(k, s8.box_poly(0, z0, L, z1), -0.12)


def niches(k):
    """Two niches with vases between the round-headed windows of the right part."""
    if k.lod:
        return
    for x in ((WEST[0] + WEST[1]) / 2 - 20.4, (WEST[1] + WEST[2]) / 2 - 20.4):
        with k.at(0, -OUT, 0):
            o = v.arch(x, 20.6, 1.15, 2.1, n=7)[0]
            with k.use("carved"):
                v.plane(k, o, -0.02)
            with k.use("trim"):
                s8.relief(k, o.buffer(0.16, join_style="mitre").difference(o).intersection(s8.box_poly(-40, 20.6, 40, 30)), 0.14)
                k.lathe([(0.12, 20.6), (0.16, 20.75), (0.3, 21.1), (0.34, 21.5), (0.2, 21.75), (0.26, 21.95), (0, 22.0)], 8, x, -0.12, crease=60)


def build(k):
    materials(k)
    s8.coarse(k, 0.35)
    left = ((-21.2, 19.92), (-20.4, 0.0))
    front = ((-20.4, 0.0), (20.4, 0.0))
    right = ((20.4, -OUT), (19.0, 21.49))
    mid = lambda xs: sorted([*xs, *[(p + q) / 2 for p, q in zip(xs[:-1], xs[1:])]])
    with k.along(*left) as L:
        street(k, L, [(KORUT, 0.0, L, False, 0.0)])
        pillars(k, mid(KORUT) + [18.2], 0.0, L)
        far_lines(k, L)
    with k.along(*front) as L:
        street(k, L, [(EAST, 0.0, SPLIT, False, 0.0), (WEST, SPLIT, L, True, OUT)])
        pillars(k, [1.42, *mid(EAST)], 0.0, SPLIT)
        with k.at(0, -OUT, 0):
            cafe(k, WEST, SPLIT, L)
        far_lines(k, L, OUT)
        with k.use("stone"):                                        # side of the part that stands forward
            k.face([(SPLIT, 0, v.FOOT), (SPLIT, -OUT, v.FOOT), (SPLIT, -OUT, EAVE), (SPLIT, 0, EAVE)])
    with k.along(*right) as L:
        street(k, L, [(MAGYAR, 0.0, L, True, 0.0)])
        cafe(k, MAGYAR, 0.0, L, 3.3)
        far_lines(k, L)
    arcade(k)
    bands(k)
    niches(k)
    entrance(k)
    roof(k)


if __name__ == "__main__":
    v.main("hotel_astoria", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Hotel Astoria", "name_en": "Hotel Astoria", "year": 1914, "architect": "Rezső Hikisch, Emil Ágoston"})
