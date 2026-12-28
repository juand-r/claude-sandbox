"""Thonet house, Váci utca 11/a (Ödön Lechner and Gyula Pártos, 1888-1890): two storeys of iron and glass, an iron balcony over the whole width, above it blue glazed tiles between frames of terracotta.

Sources: outline from the map (r14637669: the neighbours in the photographs, the Lahner house at the left and the yellow house number 9 at the right, prove which outline it is), front 18.1 m wide.
Heights and axes from two photographs of Globetrotter19 of 2017 (06, upper storeys; 07, lower storeys) solved together with the width of the front; the lower heights were stretched by 4 %, because a woman
of ordinary size in the photograph of 26 October 2024 (Dguendel, 02) asks for a door of 2.35 m. Present state and colours: Yair Haklai, 25 September 2026 (09), Dguendel 2024 (02); ornament: Fred Romero, August 2017 (04, 05).
Roof tiles: state aerial photograph of 2016.
Guessed: the yard, the side to Aranykéz utca, height and slope of the roofs. Names and clock of the shops are left out.

Frame: origin in the middle of the front, which lies in y = 0 and looks to -y (north-east, Váci utca).
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect  # noqa: E402
from kit.kit import _earcut, _parts  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

ID = "r14637669"
E, N, FRONT = 884.563, -337.961, 63.8
HALF = 9.05
BAYS = [-5.77, 0.0, 5.77]
PIERS = [-2.9, 2.9]
ROPES = [-8.5, -3.69, -2.11, 2.11, 3.69, 8.5]
SIGN, FIRST, SLAB, STRING, LINE, ATTIC = (4.1, 4.95), (5.0, 7.55), 8.35, 16.95, 20.45, 23.8
WIN = [(8.5, 11.5, 2.4), (13.4, 15.3, 2.4), (17.1, 18.7, 2.05)]                                  # sill, head and width of the windows of the three upper storeys
RING = [(9.05, 0), (8.5, 12.9), (2.5, 12.8), (2.0, 32.2), (7.7, 32.3), (7.08, 46.4), (-9.17, 46.2), (-9.34, 29.1), (-6.55, 29.2), (-6.0, 14.6), (-8.55, 14.5), (-9.05, 0)]


def materials(k):
    k.material("pink", "#b48f7a", pattern="ashlar", size=(0.62, 0.3), line=0.008, color2="#8d6b5a", vary=0.16)
    k.material("terra", "#9d7c66", vary=0.2)
    k.material("carved", "#957560", pattern="scales", size=(0.24, 0.26), line=0.05, color2="#6b4f3e", color3="#ab8a72", vary=0.2)
    k.material("tile", "#7690ab", rough=0.42, pattern="paving", size=(0.27, 0.27), line=0.045, color2="#b9a27f", vary=0.14)
    k.material("rope", "#a07c66", pattern="bands", size=(0.5, 0.3), line=0.05, color2="#7d5a42", vary=0.12)
    k.material("medal", "#8fa9b5", rough=0.3, vary=0.12)
    k.material("cast", "#7b7260", rough=0.55, metal=0.3, vary=0.1)
    k.material("cast_low", "#686050", rough=0.55, metal=0.3, vary=0.1)
    k.material("cove", "#8b8068", rough=0.7, vary=0.06)
    k.material("wood", "#7c5236", rough=0.5, vary=0.1)
    k.material("glass", "#3f4b54", rough=0.1, kind="window", pattern="panes", size=(1.14, 2.3), color2="#4a362a", line=0.09, lit=0.45)
    k.material("glass_top", "#4d5963", rough=0.1, kind="window", pattern="panes", size=(0.72, 1.62), color2="#d3cfc4", line=0.08, lit=0.45)
    k.material("shop", "#2c2f30", rough=0.07, kind="window", pattern="panes", size=(8.0, 8.0), color2="#8a5630", line=0.01, lit=1.0)
    k.material("door", "#26292a", rough=0.12, kind="window", pattern="panes", size=(1.2, 3.0), color2="#8a5630", line=0.07, lit=1.0)
    k.material("iron", "#23262a", rough=0.5, metal=0.5)
    k.material("bars", "#23262a", rough=0.5, metal=0.5, pattern="lattice", size=(0.2, 0.31), line=0.045)
    k.material("scroll", "#6b6555", rough=0.55, metal=0.3, pattern="lattice", size=(0.16, 0.27), line=0.05)
    k.material("statue", "#5f6260", rough=0.6, metal=0.2, vary=0.14)
    k.material("sheet", "#4c5a52", rough=0.6, metal=0.3, vary=0.14)
    k.material("back", "#b9ad98", vary=0.12)
    k.material("yellow", "#c0b091", vary=0.12)
    k.material("tiles", "#a87c5e", pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#7c5842", color3="#b98d6d", vary=0.24)
    k.material("flat", "#8e9193", rough=0.8, vary=0.14)
    k.material("fire", "#9a7a66", pattern="brick", size=(0.29, 0.08), line=0.01, vary=0.16)


def tiled(k, poly, y):
    """Glazed tiles: the grid of the pattern stands on its corner, like the net of the real tiles."""
    c = math.sqrt(0.5)
    for p in _parts(poly):
        a, f = _earcut(p)
        k.mesh(np.column_stack([a[:, 0], np.full(len(a), y), a[:, 1]]), f, uv=np.column_stack([(a[:, 0] + a[:, 1]) * c, (a[:, 1] - a[:, 0]) * c]))


def gable(x, w, z0, z1, tip=0.0):
    """Outline of a gable with two waves on each side, from right to left; tip: height of the small point in its middle."""
    s = [(1.0, 0.0), (0.86, 0.09), (0.74, 0.3), (0.62, 0.4), (0.44, 0.5), (0.3, 0.7), (0.2, 0.84), (0.0, 1.0)]
    r = [(x + w * a, z0 + (z1 - z0) * b) for a, b in s]
    return r + [(2 * x - a, b) for a, b in r[-2::-1]]


def top_line(k):
    """Upper edge of the front from right to left: three wavy gables over the windows, two small ones over the piers."""
    if k.lod == 2:
        parts = [[(b + 1.5, LINE), (b, 22.7), (b - 1.5, LINE)] for b in BAYS[::-1]]
        return [(HALF, LINE), *[p for g in parts for p in g], (-HALF, LINE)]
    g = {b: gable(b, 1.5, LINE, 22.6) for b in BAYS}
    small = {p: [(p + 0.8, LINE), (p + 0.4, 20.95), (p, 21.6), (p - 0.4, 20.95), (p - 0.8, LINE)] for p in PIERS}
    line = [(HALF, LINE)]
    for x in sorted([*g, *small], reverse=True):
        line += (g.get(x) or small[x])
    out = [line[0]]
    for q in [*line[1:], (-HALF, LINE)]:
        if math.dist(q, out[-1]) > 0.02:
            out.append(q)
    return out


def upper(k):
    line = top_line(k)
    outline = Polygon([(-HALF, 7.4), (HALF, 7.4), *line])
    ops, holes = [], []
    for i, (z0, z1, w) in enumerate(WIN):
        for b in BAYS:
            ops.append((rect(b, z0, w, z1 - z0)[0], "glass_top" if i == 2 else "glass"))
            t = 0.28 if i < 2 else 0.2
            holes.append(s8.box_poly(b - w / 2 - t, z0 - 0.15, b + w / 2 + t, z1 + 0.32))
    nich = [v.arch(p, 17.25, 1.1, 2.15, "open" if not k.lod else "blind", 7) for p in PIERS]
    with k.use("pink"):
        v.wall(k, 0, 0, ops + (nich if k.lod < 2 else []), 0.28, outline=outline, reveal="terra")
        k.box(2 * HALF, 0.3, 0.05, 0, 0.15, LINE - 0.05) if k.lod < 2 else None
    # tiles: two storeys high between the ropes, small fields beside the windows of the top storey
    cut = unary_union(holes)
    with k.use("tile"):
        for b, a0, a1 in ((BAYS[0], -8.38, -3.82), (0.0, -1.98, 1.98), (BAYS[2], 3.82, 8.38)):
            for z0, z1 in ((SLAB, STRING - 0.1), (STRING + 0.3, 18.95)):
                tiled(k, s8.box_poly(a0, z0, a1, z1).difference(cut) if k.lod < 2 else s8.box_poly(a0, z0, a1, z1).difference(unary_union([o for o, _ in ops])), -0.02 if not k.lod else -0.03)
    if k.lod == 2:
        with k.use("carved"):
            for p in PIERS:
                v.plane(k, s8.box_poly(p - 0.3, SLAB, p + 0.3, STRING), -0.04)
        return
    # frames of terracotta, mullions, sills
    with k.use("carved"):
        for (o, _), h in zip(ops, holes):
            if k.lod:
                v.plane(k, h.difference(o), -0.045)
            else:
                s8.relief(k, h.difference(o), 0.12)
    if not k.lod:
        with k.use("terra"):
            for i, (z0, z1, w) in enumerate(WIN):
                for b in BAYS:
                    for q in ((0.0,) if i < 2 else (-0.36, 0.36)):
                        k.box(0.24 if i < 2 else 0.16, 0.2, z1 - z0, b + q, 0.12, z0, top=False)
                    if i:
                        s8.strip(k, w + 1.0, b, z0 - 0.38, 0.26, 0.28)
                    s8.strip(k, w + 0.75, b, z1 + 0.3, 0.12, 0.2)
    # ropes, piers with ornament, string over the tiles
    with k.use("rope"):
        for x in ROPES:
            k.lathe([(0.12, SLAB), (0.12, STRING - 0.2)], 6 if not k.lod else 4, x, -0.05, crease=70)
            k.lathe([(0.09, STRING + 0.4), (0.09, LINE - 0.2)], 5, x, -0.04, crease=70) if abs(x) > 8 and not k.lod else None
    with k.use("carved"):
        for p in PIERS:
            s8.block(k, p - 0.24, p + 0.24, SLAB, STRING - 0.6, 0.09)
            s8.strip(k, 1.75, p, STRING - 0.75, 0.95, 0.42, ((0.1, 0), (0.35, 0.35), (0.55, 0.6), (0.9, 0.85), (1, 1)))
        for s in (-1, 1):
            s8.strip(k, 0.6, s * 8.6, STRING - 0.6, 0.8, 0.3, ((0.1, 0), (0.5, 0.45), (1, 0.85), (1, 1)))
    with k.use("terra"):
        for a, b in ((-8.3, -3.75), (-2.05, 2.05), (3.75, 8.3)):
            s8.strip(k, b - a, (a + b) / 2, STRING - 0.1, 0.24, 0.16, ((0.3, 0), (1, 0.3), (1, 0.8), (0, 1)))
        # moulding along the upper edge
        edge = Polygon([*line, *[(x * 1.0, z - 0.24) for x, z in line[::-1]]]).buffer(0)
        s8.relief(k, edge, 0.26)
        if not k.lod:
            with k.at(0, 0.12, 0):                                   # the edge seen from behind and above
                v.plane(k, Polygon([(-HALF, LINE - 0.3), (HALF, LINE - 0.3), *line]), 0.0, back=True)
    niches(k)
    if not k.lod:
        for b in BAYS:
            with k.use("medal"):
                s8.relief(k, v.rounded(b, 21.05, 0.95, 0.42, 9), 0.14)
            with k.use("terra"):
                ring = v.rounded(b, 21.05, 1.35, 0.8, 9)
                s8.relief(k, ring.difference(v.rounded(b, 21.05, 0.95, 0.42, 9)), 0.09)
                for q in (-1, 1):
                    s8.relief(k, v.rounded(b + q * 0.98, 20.8, 0.62, 0.36, 6), 0.1)
                k.lathe([(0.12, 22.45), (0.24, 22.65), (0.12, 22.8), (0.22, 23.0), (0.05, 23.3), (0, 23.35)], 6, b, -0.08, crease=60)
        with k.use("terra"):
            for p in PIERS:
                k.lathe([(0.1, 21.5), (0.2, 21.65), (0.08, 21.8), (0.15, 21.95), (0, 22.2)], 6, p, -0.1, crease=60)


def niches(k):
    """Statues of metal in niches under little canopies at the head of the two piers."""
    for p in PIERS:
        if not k.lod:
            with k.use("pink"):
                s8.niche(k, p, 17.25, 1.1, 2.15, n=5)
            with k.use("terra"):
                for q in (-1, 1):
                    k.lathe([(0.1, 17.2), (0.1, 19.0), (0.16, 19.1), (0.16, 19.3)], 6, p + q * 0.68, -0.14, crease=60)
                k.lathe([(0.3, 16.95), (0.42, 17.15), (0.42, 17.28)], 8, p, -0.02, crease=60)
                k.flat([(p + 0.42 * math.cos(t), -0.02 + 0.42 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)], 17.28)
            with k.use("statue"):
                k.statue(1.7, "robe", p, -0.02, 17.28, tris=420)
        with k.use("carved"):
            k.lathe([(0.66, 19.4), (0.8, 19.55), (0.72, 19.8), (0.42, 20.15), (0.22, 20.35), (0.1, 20.8), (0, 21.0)], 8 if not k.lod else 5, p, -0.02, a0=-180 if not k.lod else 0, a1=0 if not k.lod else 360, crease=40)
            if not k.lod:
                k.flat([(p + 0.66 * math.cos(t), -0.02 - 0.66 * math.sin(t)) for t in np.linspace(math.pi, 0, 7)], 19.4, up=False)


BALC = [(-8.8, 0.0), (-8.8, -1.15), (-4.1, -1.15), (-3.8, -1.45), (-2.0, -1.45), (-1.7, -1.15), (1.7, -1.15), (2.0, -1.45), (3.8, -1.45), (4.1, -1.15), (8.8, -1.15), (8.8, 0.0)]


def balcony(k):
    path = BALC if k.lod < 2 else [BALC[0], BALC[1], BALC[-2], BALC[-1]]
    with k.use("cast"):
        k.flat(path, SLAB); k.flat(path, SLAB - 0.28, up=False)
        k.sweep([(0, 0), (0.05, 0.02), (0.05, 0.1), (0.12, 0.16), (0.12, 0.28), (0, 0.3)] if not k.lod else [(0, 0), (0.08, 0), (0.08, 0.28), (0, 0.29)], path, z=SLAB - 0.28)
        if k.lod == 2:
            k.face([(-8.8, -1.15, SLAB - 0.28), (8.8, -1.15, SLAB - 0.28), (8.8, -1.15, SLAB), (-8.8, -1.15, SLAB)])
    with k.use("cove"):                                             # the plain curved underside
        a, b = -HALF + 0.35, HALF - 0.35
        p = [(-0.02, 7.55), (-0.18, 7.75), (-0.5, 7.93), (-1.05, 8.07)] if not k.lod else [(-0.02, 7.55), (-1.05, 8.07)]
        for (y0, z0), (y1, z1) in zip(p[:-1], p[1:]):
            k.face([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)])
    v.rail(k, [(x * 0.993, y * 0.95) for x, y in BALC], 0.98, SLAB, "bars", "iron", 0.06)
    if k.lod:
        return
    with k.use("iron"), k.nocollide():
        for x, y in [(x * 0.993, y * 0.95) for x, y in BALC[1:-1]] + [(-6.45, -1.1), (6.45, -1.1), (0, -1.1)]:
            k.lathe([(0.05, 0), (0.08, 0.35), (0.05, 0.98), (0.1, 1.08), (0.04, 1.2), (0.09, 1.3), (0, 1.55)], 5, x, y, SLAB, crease=70)
    with k.use("cast"):                                             # scrolls under the balcony beside the piers and at the ends
        for x in (-8.55, -3.76, -2.04, 2.04, 3.76, 8.55):
            side = [(0.02, 7.0), (-0.3, 7.05), (-0.36, 7.4), (-0.7, 7.62), (-1.2, 7.75), (-1.28, 8.07), (0.02, 8.07)]
            a, b = x - 0.13, x + 0.13
            for (y0, z0), (y1, z1) in zip(side[:-2], side[1:-1]):
                k.face([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)])
            k.face([(b, y, z) for y, z in side]); k.face([(a, y, z) for y, z in side[::-1]])
        for p in PIERS:
            k.lathe([(0.2, 7.25), (0.7, 7.6), (0.95, 8.07)], 7, p, 0.0, a0=-180, a1=0, crease=60)


def lower(k):
    """Two storeys of iron and glass: slender columns, large panes in frames of light wood, two narrow piers with door, round window, window and a little three-cornered balcony."""
    y = 0.28 if not k.lod else -0.02
    with k.use("cast_low"):
        base = s8.box_poly(-HALF, v.FOOT, HALF, 7.6)
        if not k.lod:
            for b in BAYS:
                base = base.difference(s8.box_poly(b - 1.98, 0.05, b + 1.98, SIGN[0])).difference(s8.box_poly(b - 1.98, FIRST[0], b + 1.98, FIRST[1]))
        v.plane(k, base)
        if not k.lod:
            for b in BAYS:                                          # sides, head and sill of the large openings
                for z0, z1 in ((0.05, SIGN[0]), FIRST):
                    a, c = b - 1.98, b + 1.98
                    k.face([(a, 0, z0), (a, y, z0), (a, y, z1), (a, 0, z1)]); k.face([(c, y, z0), (c, 0, z0), (c, 0, z1), (c, y, z1)])
                    k.face([(a, 0, z1), (a, y, z1), (c, y, z1), (c, 0, z1)]); k.face([(a, 0, z0), (c, 0, z0), (c, y, z0), (a, y, z0)])
    for i, b in enumerate(BAYS):
        parts = [b - 1.98, b - 1.21, b + 1.21, b + 1.98]
        for j in range(3):
            a, c = parts[j], parts[j + 1]
            mid = j == 1
            with k.use("door" if mid else "shop"):
                v.plane(k, s8.box_poly(a, 0.05 if mid else 0.3, c, 2.75), y, (a, 0.05), k.rng.random())
            with k.use("shop"):
                v.plane(k, s8.box_poly(a, 2.75, c, SIGN[0]), y, (a, 2.75), k.rng.random())
                v.plane(k, s8.box_poly(a, FIRST[0], c, FIRST[1]), y, (a, FIRST[0]), k.rng.random())
        if not k.lod:
            with k.use("wood"):
                for x in (parts[0] + 0.05, parts[1], parts[2], parts[3] - 0.05):
                    k.box(0.1, 0.14, SIGN[0] - 0.05, x, y - 0.05, 0.05, top=False); k.box(0.1, 0.14, FIRST[1] - FIRST[0], x, y - 0.05, FIRST[0], top=False)
                for z in (2.7, SIGN[0] - 0.1, FIRST[1] - 0.1):
                    k.box(3.96, 0.12, 0.1, b, y - 0.05, z, bottom=True)
            with k.use("cast_low"):
                for x in ((parts[0] + parts[1]) / 2, (parts[2] + parts[3]) / 2):
                    k.box(0.7, 0.12, 0.28, x, y - 0.05, 0.05)
            with k.use("iron"), k.nocollide():                      # guard before the panes of the first floor
                k.box(3.96, 0.04, 0.04, b, 0.02, 5.75, bottom=True); k.box(3.96, 0.04, 0.04, b, 0.02, 5.3, bottom=True)
        with k.use("cast"):                                         # place of the name: left empty
            s8.block(k, b - 1.85, b + 1.85, SIGN[0] + 0.12, SIGN[1] - 0.1, 0.1) if k.lod < 2 else None
    # stone strips at both ends
    with k.use("pink"):
        for s in (-1, 1):
            a, b = sorted((s * 8.35, s * HALF))
            s8.block(k, a, b, v.FOOT, 7.5, 0.06) if k.lod < 2 else v.plane(k, s8.box_poly(a, v.FOOT, b, 7.5), -0.02)
    if k.lod == 2:
        return
    with k.use("cast"):
        k.sweep([(0, 0), (0.16, 0.03), (0.16, 0.12), (0, 0.16)], [(-8.35, 0), (8.35, 0)], z=SIGN[1] - 0.06)
        k.sweep([(0, 0), (0.1, 0.02), (0.1, 0.1), (0, 0.12)], [(-8.35, 0), (8.35, 0)], z=SIGN[0] - 0.04)
        k.sweep([(0, 0), (0.12, 0.02), (0.12, 0.14), (0, 0.16)], [(-8.35, 0), (8.35, 0)], z=7.5)
        for x in (-7.98, -3.76, -2.04, 2.04, 3.76, 7.98):
            n = 8 if not k.lod else 4
            k.box(0.42, 0.42, 0.42, x, -0.12, 0.0)
            if k.lod:
                k.lathe([(0.15, 0.42), (0.13, 7.5)], n, x, -0.12, crease=60)
                continue
            k.lathe([(0.19, 0.42), (0.13, 0.6), (0.13, 1.75), (0.22, 1.95), (0.15, 2.1), (0.15, 2.55), (0.23, 2.7), (0.23, 2.8), (0.12, 2.9), (0.12, 3.75), (0.23, 4.0), (0.23, 4.12)], n, x, -0.12, crease=50)
            k.lathe([(0.2, SIGN[1] - 0.05), (0.2, SIGN[1] + 0.15), (0.11, SIGN[1] + 0.3), (0.11, 6.9), (0.22, 7.2), (0.22, 7.5)], n, x, -0.12, crease=50)
    for p in PIERS:
        pier(k, p)


def pier(k, p):
    """Narrow axis between two columns: door with an ogee, round window, little balcony with three corners, tall window."""
    ogee = [(p - 0.52, 0.05), (p + 0.52, 0.05), (p + 0.52, 1.75), (p + 0.4, 2.02), (p + 0.12, 2.2), (p, 2.42), (p - 0.12, 2.2), (p - 0.4, 2.02), (p - 0.52, 1.75)]
    tall = v.seg(p, 5.05, 0.86, 2.2, 0.14, n=3)[0]
    round_ = v.rounded(p, 3.4, 0.86, 0.86, 10 if not k.lod else 6)
    for poly, m, z in ((Polygon(ogee), "door", 0.05), (tall, "shop", 5.05), (round_, "shop", 3.0)):
        with k.use(m):
            v.plane(k, poly, -0.03, (p - 0.52, z), k.rng.random())
        if not k.lod:
            with k.use("cast"):
                s8.relief(k, poly.buffer(0.13, join_style="mitre").difference(poly).intersection(s8.box_poly(-9, z, 9, 9)), 0.09)
    with k.use("cast"):
        s8.block(k, p - 0.75, p + 0.75, 2.62, 2.8, 0.2)
        # little balcony: slab, corbel, post with finial and pendant
        tri = [(p - 0.88, 0.0), (p, -1.2), (p + 0.88, 0.0)]
        k.flat(tri, 4.95)
        for (ax, ay), (bx, by) in zip(tri[:-1], tri[1:]):
            k.face([(ax, ay, 4.72), (bx, by, 4.72), (bx, by, 4.95), (ax, ay, 4.95)])
            k.face([(p, 0, 3.95), (bx, by, 4.72), (ax, ay, 4.72)])
        if not k.lod:
            k.lathe([(0.0, 4.05), (0.1, 4.2), (0.05, 4.4), (0.12, 4.6), (0.09, 4.95), (0.07, 5.9), (0.12, 5.98), (0.05, 6.1), (0.12, 6.25), (0.04, 6.45), (0.08, 6.55), (0, 6.75)], 6, p, -1.18, crease=60)
    v.rail(k, [(q[0], q[1] * 0.98) for q in tri], 0.92, 4.95, "scroll", "cast", 0.09)


def body(k):
    """Attic wall and roofs behind the gables, wings around the yard."""
    with k.use("back"):
        with k.at(0, 0.9, 0):
            v.plane(k, s8.box_poly(-HALF, LINE - 0.2, HALF, ATTIC + 0.14))
    with k.use("flat"):
        k.flat(s8.box_poly(-HALF, 0.0, HALF, 0.95), LINE - 0.02)
    with k.use("sheet"):
        k.box(2 * HALF, 0.4, 0.16, 0, 0.75, ATTIC, bottom=True)
    # front wing: ridge along the street
    a, b = 0.95, 13.0
    m = (a + b) / 2
    z1 = ATTIC + 1.9
    with k.use("tiles"):
        k.face([(-HALF, 0.6, ATTIC + 0.12), (HALF, 0.6, ATTIC + 0.12), (HALF - 0.25, m, z1), (-HALF + 0.25, m, z1)])
        k.face([(8.5, 13.2, 20.6), (-8.6, 14.8, 20.6), (-HALF + 0.25, m, z1), (HALF - 0.25, m, z1)])
    with k.use("flat"):                                             # wing beside the yard
        k.flat([(2.5, 12.6), (2.0, 32.3), (-6.55, 32.3), (-6.0, 12.6)], 20.0)
    with k.use("tiles"):
        k.face([(7.7, 32.1, 19.6), (7.4, 39.5, 23.0), (-9.25, 38.0, 23.0), (-9.34, 28.9, 19.6)]); k.face([(7.08, 46.7, 19.6), (-9.17, 46.5, 19.6), (-9.25, 38.0, 23.0), (7.4, 39.5, 23.0)])
    rows = (1.2, 5.0, 8.8, 12.6, 16.4)
    n = len(RING)
    for i in range(n - 1):
        p, q = RING[i], RING[i + 1]
        L = math.dist(p, q)
        street = i == 5
        side = i in (0, 4, 6, 10)
        with k.along(p, q) as L:
            up = 20.6 if i in (1, 9) else 19.6 if i in (3, 5, 7) else 20.0
            if side:                                                # fire walls that close the slopes of the roofs
                front = i in (0, 10)
                top = {0: [(L, 20.6), (6.9, z1), (0.9, ATTIC + 0.12), (0.9, LINE), (0, LINE)], 10: [(L, LINE), (L - 0.9, LINE), (L - 0.9, ATTIC + 0.12), (L - 6.9, z1), (0, 20.6)],
                       4: [(L, 19.6), (7.3, 23.0), (0, 19.6)], 6: [(L, 19.6), (8.2, 23.0), (0, 19.6)]}[i]
                with k.use("fire"):
                    v.plane(k, [(0, v.FOOT), (L, v.FOOT), *top])
            else:
                with k.use("yellow" if street else "back"):
                    v.plane(k, s8.box_poly(0, v.FOOT, L, up))
                    if k.lod < 2:
                        with k.use("glass"):
                            for z in rows:
                                for x in v.spread(0, L, max(1, round(L / 3.1))):
                                    v.plane(k, s8.box_poly(x - 0.6, z, x + 0.6, z + 2.1), -0.04, (x - 0.6, z), k.rng.random())
                        k.cornice([(0, 0), (L, 0)], 0.4, 0.4, up - 0.4) if street else None
    v.chimneys(k, [(-6.5, 9.5), (4.0, 9.8), (-3.0, 36.0), (4.5, 41.0)], 21.8, 2.4, 0.7, 1.7, "fire")


def build(k):
    materials(k)
    s8.coarse(k, 0.35)
    upper(k)
    balcony(k)
    lower(k)
    body(k)


if __name__ == "__main__":
    v.main("thonet_house", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Thonet-ház", "name_en": "Thonet house", "year": 1890, "architect": "Ödön Lechner, Gyula Pártos"})
