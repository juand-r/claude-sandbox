"""Hotel Astoria, Kossuth Lajos utca 19-21 / Múzeum körút 1 (Rezső Hikisch and Emil Ágoston, 1912-1914): corner house of brown-grey stone, arcade of square pillars, balcony all around, giant pilasters,
top storey with round-headed windows, mansard roof of slate.

Sources: outline from the map (w241524013): 40.8 m to Kossuth Lajos utca, 19.9 m to Múzeum körút, 21.5 m to Magyar utca. Heights and axes from two photographs solved together with the length of the front:
12akd, 8 April 2023 (képek4, middle of the front) and Derbrauni, 16 July 2025 (01, from the crossing); error of the fit up to 20 pixels, that is about half a metre.
Details: 12akd 2023 (képek1, 3, 5: corner to Magyar utca, café), Globetrotter19 2016 (side to Múzeum körút), Cabeza2000, September 2024 (present state), Derbrauni 2025 (flowers on the balcony, letters).
Guessed: depth of the arcade (3.4 m), number of axes to Magyar utca (four are seen), the yard sides, form of the roof towards the yard, what the ornaments over the windows show in detail.
The names of today (letters on the frieze, on the roof, on the canopy and over the cafe) belong to the layer of signs: pipeline/places_own.json, "landmarks". Here are only the iron frame on the roof, the dark
band and the canopy that carry them.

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
    k.material("stone", "#776957", pattern="ashlar", size=(1.05, 0.46), line=0.012, color2="#4c4335", color3="#87755a", vary=0.22)
    k.material("banded", "#72675a", pattern="ashlar", size=(2.2, 0.55), line=0.03, color2="#453c31", color3="#82725a", vary=0.18)
    k.material("pillar", "#85796a", pattern="ashlar", size=(1.45, 0.72), line=0.014, color2="#544a3d", color3="#91826a", vary=0.16)
    k.material("flutes", "#776c5d", pattern="planks", size=(0.2, 40.0), line=0.05, color2="#4f4638", vary=0.16)
    k.material("trim", "#71675a", vary=0.2)
    k.material("carved", "#5f5648", vary=0.24)
    k.material("leaves", "#7b705f", pattern="scales", size=(0.24, 0.3), line=0.035, color2="#453d31", color3="#7b705f", vary=0.12)
    k.material("balus", "#7f7566", pattern="planks", size=(0.24, 3.0), line=0.075, color2="#2b251e", vary=0.1)
    k.material("glass", "#4a5258", rough=0.1, kind="window", pattern="panes", size=(0.73, 0.9), color2="#eceae5", color3="#4d443d", line=0.09, lit=0.5, sash="transom")
    k.material("shop", "#25282a", rough=0.07, kind="window", pattern="panes", size=(1.17, 2.2), color2="#4a3322", line=0.09, lit=1.0)
    k.material("inner", "#2e3132", rough=0.1, kind="window", pattern="panes", size=(0.75, 2.3), color2="#5a4a3c", line=0.08, lit=0.8)
    k.material("white", "#d6d3ca", rough=0.7, vary=0.06)
    k.material("tablet", "#a79e8b", rough=0.8, vary=0.08)
    k.material("wood", "#2a201a", rough=0.8, vary=0.08)
    k.material("gold", "#b8955a", rough=0.4, metal=0.6)
    k.material("canopy", "#241d19", rough=0.75, vary=0.06)
    k.material("awning", "#33251e", rough=0.95, vary=0.08)
    k.material("iron", "#2a2b2c", rough=0.55, metal=0.4)
    k.material("lampblack", "#1d1e1f", rough=0.5)
    k.material("bars", "#2a2b2c", rough=0.55, metal=0.4, pattern="lattice", size=(0.13, 1.0), line=0.028)
    k.material("scrolls", "#232425", rough=0.55, metal=0.4, pattern="lattice", size=(0.7, 0.95), line=0.034, scrolls=True)
    k.material("whitework", "#dfddd6", rough=0.5, pattern="lattice", size=(0.5, 0.85), line=0.03, scrolls=True)
    k.material("flowers", "#38682c", rough=0.95, pattern="ashlar", size=(0.11, 0.08), line=0.01, color2="#274420", color3="#b0362f", vary=0.4)
    k.material("floor", "#8f8a80", pattern="paving", size=(0.6, 0.6), line=0.01, vary=0.12)
    k.material("slate", "#4b4c4e", rough=0.6, pattern="diamond", size=(0.4, 0.46), line=0.03, color2="#3b3c3e", color3="#585a5c", vary=0.18)
    k.material("sheet", "#717b82", rough=0.5, metal=0.4, vary=0.12)
    k.material("seam", "#4d565c", rough=0.5, metal=0.4)
    k.material("zinc", "#8b9297", rough=0.45, metal=0.5, vary=0.1)
    k.material("rear", "#b0a58f", vary=0.14)
    k.material("flat", "#7e8184", rough=0.8, vary=0.12)
    k.material("chimney", "#8a6a57", pattern="brick", size=(0.29, 0.08), line=0.01, vary=0.16)
    k.material("lantern", "#ffd9a0", kind="light")
    for name, colour in (("red", "#b3262c"), ("green", "#2f6b45"), ("blue", "#20294a")):
        k.material(name, colour, rough=0.9, vary=0.06)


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
            if single and k.lod < 2:                                # a row of leaves under a slab carries the frieze
                with k.use("leaves"):
                    s8.strip(k, q - p + 0.16, (p + q) / 2, FRIEZE - 0.86, 0.72, 0.42, ((0.42, 0), (0.55, 0.5), (1, 0.95), (1, 1)))
            if not k.lod:
                with k.use("trim" if single else "carved"):
                    s8.block(k, p - 0.05 - 0.05 * single, q + 0.05 + 0.05 * single, FRIEZE - (0.14 if single else 0.42), FRIEZE - 0.02 if single else FRIEZE - 0.08, 0.46 if single else 0.24)
                with k.use("trim"):
                    s8.block(k, p - 0.05, q + 0.05, STR + 0.2, STR + 0.5, 0.22)


def details(k, xs, single):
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
            crest(k, x, 11.38, j % 2 == 0 and not single)
            wings(k, x, 15.42)
        v.rail(k, [(x - 0.92, 0), (x - 0.92, -0.7), (x + 0.92, -0.7), (x + 0.92, 0)], 0.92, W4[0], "bars", "iron", 0.05)
        if not k.lod and not single:                                # a vase of sheet iron in the middle of the railing
            with k.use("iron"):
                vase = Polygon([(x + s * q, W4[0] + 0.12 + u) for s, side in ((1, VASE), (-1, VASE[::-1])) for q, u in side])
                v.plane(k, vase, -0.74); v.plane(k, vase, -0.735, back=True)
        with k.use("white"):                                        # lower panels of the French doors to the long balcony
            v.plane(k, s8.box_poly(x - 0.66, W1[0] + 0.06, x + 0.66, W1[0] + 0.86), 0.24 if not k.lod else -0.07)
        v.ironwork(k, x - 0.7, x + 0.7, SLAB + 0.0, SLAB + 0.95, -0.9)
        if not k.lod:
            v.ironwork(k, x - 0.75, x + 0.75, W5[0], W5[0] + 0.85, 0.06, "whitework", both=False)


VASE = [(0.05, 0.0), (0.07, 0.07), (0.18, 0.2), (0.21, 0.36), (0.13, 0.46), (0.17, 0.54)]


def crest(k, x, z, big):
    """Carving over the windows of the second floor: a mask under a shell between two scrolls (every other axis of the left part), otherwise a basket of fruit."""
    with k.use("carved"):
        if big:
            half = [(0.26, 0.0), (0.42, 0.2), (0.34, 0.45), (0.56, 0.62), (0.5, 0.88), (0.3, 0.94), (0.2, 1.16)]
            s8.relief(k, [(x + q, z + u) for q, u in half] + [(x - q, z + u) for q, u in half[::-1]], 0.15)
            s8.relief(k, v.rounded(x, z + 0.48, 0.38, 0.56, 7), 0.32)
            s8.relief(k, v.rounded(x, z + 0.95, 0.56, 0.34, 7), 0.25)
            for s in (-1, 1):
                s8.relief(k, v.rounded(x + s * 0.42, z + 0.72, 0.24, 0.24, 6), 0.24)
            return
        s8.relief(k, [(x - 0.2, z + 0.22), (x + 0.2, z + 0.22), (x + 0.34, z + 0.5), (x - 0.34, z + 0.5)], 0.17)
        for dx, dz, r in ((-0.2, 0.58, 0.25), (0.0, 0.66, 0.3), (0.2, 0.58, 0.25)):
            s8.relief(k, v.rounded(x + dx, z + dz, r, r, 6), 0.23)


def wings(k, x, z):
    """Carving under the small balconies: a medallion between two wings."""
    half = [(0.0, -0.2), (0.24, -0.08), (0.5, 0.0), (0.63, 0.32), (0.32, 0.2), (0.12, 0.36)]
    with k.use("carved"):
        s8.relief(k, [(x + q, z + u) for q, u in half] + [(x - q, z + u) for q, u in half[:0:-1]], 0.12)
        s8.relief(k, v.rounded(x, z + 0.12, 0.3, 0.4, 7), 0.24)


def pillars(k, xs, a, b, wide=1.42):
    """Arcade: openings between square pillars, behind it a floor, a ceiling and a wall of glass. xs: the middles of the openings."""
    if k.lod == 2:
        with k.use("pillar"):
            v.plane(k, s8.box_poly(a, v.FOOT, b, HEAD))
        with k.use("inner"):
            for x in xs:
                v.plane(k, s8.box_poly(x - wide / 2, 0, x + wide / 2, HEAD - 0.2), -0.05, (x, 0), k.rng.random())
        return
    cuts = [a] + [q for x in xs for q in (x - wide / 2, x + wide / 2)] + [b]
    with k.use("pillar"):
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
    if not k.lod:
        with k.use("gold"):
            for z0, z1 in ((HEAD - 0.08, HEAD - 0.04), (SLAB - 0.46, SLAB - 0.42)):
                s8.block(k, a + 0.62, b - 0.62, z0, z1, 0.17)
            for q in (a + 0.62, b - 0.66):
                s8.block(k, q, q + 0.04, HEAD - 0.08, SLAB - 0.42, 0.17)
    for x in xs:
        v.awning(k, x, w + 0.1, HEAD - 0.16, 0.55, 0.3, 0.26, y=-0.06)


def street(k, L, parts):
    """One street front in the wall frame. parts: list of (axes, from, to, single pilasters, forward by)."""
    for xs, a, b, single, out in parts:
        with k.at(0, -out, 0):
            windows(k, xs, a, b)
            order(k, xs, a, b, single)
            details(k, xs, single)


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
    x = EAST[-1] - 20.0
    if k.lod == 2:
        return
    w, d, r = 2.7, 2.5, 0.7
    corner = [(w - r + r * math.sin(t), -d + r - r * math.cos(t)) for t in np.linspace(0, math.pi / 2, 5 if not k.lod else 2)]
    edge = [(x - p, q) for p, q in [(w, 0.0), *corner[::-1]]] + [(x + p, q) for p, q in [*corner, (w, 0.0)]]
    with k.use("canopy"):
        k.prism(edge, HEAD - 0.42, HEAD + 0.16, bottom=True)
        if not k.lod:
            for s in (-1, 1):
                k.beam((x + s * 2.3, -2.0, HEAD + 0.1), (x + s * 2.3, 0, HEAD + 0.85), 0.05)
    if not k.lod:
        with k.use("gold"), k.nocollide():
            for z in (HEAD - 0.34, HEAD + 0.06):
                k.sweep([(0.0, 0.0), (0.02, 0.0), (0.02, 0.04), (0.0, 0.04)], edge, z=z)
    with k.use("lantern"):
        for p in (-1.4, 0.0, 1.4):
            k.flat(rect(x + p, -1.3, 0.5, 0.5)[0], HEAD - 0.425, up=False)
    k.lamp(x, -1.4, HEAD - 0.7, 8)


def trimmings(k):
    """What was added to the house: rain pipe, floodlights on the ledge, flags, flowers on the balcony, memorial tablet, iron frame for the letters on the roof, mast."""
    if k.lod == 2:
        return
    x0 = -20.4
    v.pipe(k, x0 + SPLIT - 0.14, SLAB, TOP + 0.35)
    mids = lambda xs: [(p + q) / 2 for p, q in zip(xs[:-1], xs[1:])]
    v.spots(k, [x0 + x for x in (1.3, *mids(EAST), 24.0)], STR + 0.22)
    v.spots(k, [x0 + x for x in (*mids(WEST), 39.9)], STR + 0.22, -0.34 - OUT)
    v.flag(k, x0 + 17.0, SLAB + 0.3, ["blue"] * 3, 3.6, y=-0.9)
    v.flag(k, x0 + 24.9, SLAB + 0.3, ["red", "white", "green"], 3.6, y=-0.9 - OUT)
    with k.use("tablet"), k.at(0, -OUT, 0):                         # memorial tablet to Petőfi Sándor, 1923; its text is in the layer of signs
        s8.block(k, x0 + 34.0, x0 + 35.55, 5.6, 6.75, 0.06)
    with k.use("flowers"), k.nocollide():
        boxes = [(p, 0.0) for p in (x0 + 0.9, x0 + 3.1, x0 + 5.3)]
        for px, _ in boxes:
            k.box(1.9, 0.26, 0.34, px, -1.02, SLAB + 0.72, bottom=True)
        with k.along((-21.2, 19.92), (x0, 0.0)) as L:
            for px in v.spread(0.4, L - 0.2, 8):
                k.box(1.9, 0.26, 0.34, px, -1.02, SLAB + 0.72, bottom=True)
    with k.along((-21.2, 19.92), (x0, 0.0)):
        v.spots(k, [1.0, *mids(KORUT), 18.9], STR + 0.22)
        with k.use("iron"), k.nocollide():                          # stands on the gutter in front of the mansard
            posts = (12.3, 14.0, 15.8, 17.6, 19.3)
            for px in posts:
                k.beam((px, 0.62, EAVE), (px, 0.62, 29.75), 0.08)
                if not k.lod:
                    k.beam((px, 0.62, 28.9), (px, 2.3, 28.2), 0.06)
            for z in (26.95, 28.5, 28.84, 29.7):
                k.beam((posts[0], 0.62, z), (posts[-1], 0.62, z), 0.06)
    with k.use("iron"), k.nocollide():
        k.beam((-9.5, 8.8, 33.9), (-9.5, 8.8, 40.5), 0.07); k.beam((6.0, 8.8, 33.9), (6.0, 8.8, 38.0), 0.06)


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
                y, w, n = 0.36, 1.36, 8 if not k.lod else 2
                top = [(x + w / 2 * math.cos(u), z0 + 1.92 + 0.62 * math.sin(u)) for u in np.linspace(0, math.pi, n + 1)]
                foot = [(0.95, 0.35), (0.9, 0.6), (0.72, 0.95)] if not k.lod else [(0.95, 0.35)]                         # the sides swing out at the bottom
                ring = [*[(x + q, z0 + u) for q, u in foot], *top, *[(x - q, z0 + u) for q, u in foot[::-1]]]
                with k.use("sheet"):
                    v.plane(k, Polygon(ring), y)
                    for (xa, za), (xb, zb) in zip(ring[:-1], ring[1:]):
                        ya, yb = 0.25 + (za - z0) * 1.5 / 3.4 + 0.3, 0.25 + (zb - z0) * 1.5 / 3.4 + 0.3
                        k.face([(xa, y, za), (xa, ya, za), (xb, yb, zb), (xb, y, zb)])
                if not k.lod:
                    with k.use("seam"):                             # the sheets of the round head meet in rays
                        for u in np.linspace(0.3, math.pi - 0.3, 6):
                            c, s, e = math.cos(u), math.sin(u), 0.016
                            v.plane(k, [(x + 0.3 * c + e * s, z0 + 1.98 + 0.26 * s - e * c), (x + w / 2 * c + e * s, z0 + 1.93 + 0.6 * s - e * c), (x + w / 2 * c - e * s, z0 + 1.93 + 0.6 * s + e * c), (x + 0.3 * c - e * s, z0 + 1.98 + 0.26 * s + e * c)], y - 0.02)
                with k.use("glass"):
                    v.plane(k, s8.box_poly(x - 0.5, z0 + 0.5, x + 0.5, z0 + 1.95), y - 0.04, (x - 0.5, z0 + 0.5), k.rng.random())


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
    trimmings(k)
    roof(k)


if __name__ == "__main__":
    v.main("hotel_astoria", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Hotel Astoria", "name_en": "Hotel Astoria", "year": 1914, "architect": "Rezső Hikisch, Emil Ágoston"})
