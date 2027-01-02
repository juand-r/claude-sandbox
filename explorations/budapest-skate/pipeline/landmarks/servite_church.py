"""Church of Saint Anne (Servite church), Szervita tér 6: nave of 1725-1732 (János Hölbling, János György Pauer), front of 1871 in the forms of the Renaissance, one tower with a copper helmet.

Sources: outline from the map (w25042160), front 18.4 m wide, nave 28.7 m and choir 15.7 m long. Heights from two photographs solved together with the width of the front
(Pasztilla, 20 July 2024, 04, from 36 m away; Yair Haklai, 28 September 2026, 07, from farther away): string 4.95, cornice of the ground storey 9.6, main cornice 21.9, cornices of the tower 30.7 and 37.2,
top of the cross 50.3 m; the two agree within about half a metre, the tower within about one.
Sides: KovacsDaniel 2010 (06, before the repair: only for the shape of the windows and strips), Globetrotter19 June 2024 (02: choir, annex with red tiles). Colour of the roof: state aerial photograph of 2016.
Guessed: length of the bays of the nave, height of the ridges, size of the annex, everything at the back of the choir.

Frame: origin in the middle of the front, which lies in y = 0 and looks to -y (north-west, towards the square).
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.affinity import scale, translate
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

ID = "w25042160"
E, N, FRONT = 994.227, -282.236, 304.0
MID, SIDE, CUT = 3.2, 8.35, 9.3                                                                 # half width of the projecting middle, of the flat front, of the whole body
BACK = 5.4                                                                                      # depth of the front body
STR, C1, UP, CAP, C2 = 4.95, 9.6, 9.75, 19.2, 21.9                                              # string, cornice of the ground storey, foot and top of the upper order, main cornice
TY, T1, T2 = 4.25, 2.85, 2.6                                                                    # middle of the tower, half widths of its two storeys
HALF, NAVE, EAVE, RIDGE = 9.15, 28.3, 14.8, 22.2
CHOIR, END, EAVE2, RIDGE2 = 6.75, 44.4, 13.1, 18.4
CX = -0.6                                                                                       # middle of the choir
PILASTERS = [(-7.7, 0.35), (-3.75, 0.35), (-2.45, 0.0), (2.45, 0.0), (3.75, 0.35), (7.7, 0.35)]


def materials(k):
    cream, beige = "#e9e0c9", "#baaa8f"                             # pilasters and frames; cornices, strings and ornament
    k.material("field", "#d5cdc6", rough=v.PAINT, vary=0.05)
    k.material("stone", cream, rough=v.PAINT, vary=0.05)
    k.material("trim", beige, rough=v.PAINT, vary=0.07)
    k.material("rustic", "#e6ddc6", rough=v.PAINT, pattern="planks", size=(30.0, 0.52), line=0.035, color2="#9d9480", vary=0.05)
    k.material("flutes", cream, rough=v.PAINT, pattern="planks", size=(0.16, 40.0), line=0.035, color2="#b9b09b", vary=0.04)
    k.material("glyph", beige, rough=v.PAINT, pattern="planks", size=(0.17, 40.0), line=0.04, color2="#84775f", vary=0.05)
    k.material("carved", "#c9bcae", rough=v.PAINT, vary=0.08)
    k.material("scrolls", "#cfc3b6", rough=v.PAINT, pattern="carved", motif="scroll", size=(1.0, 1.0), color2="#9c8f81", vary=0.05)
    k.material("leafage", "#c4b497", rough=v.PAINT, pattern="carved", motif="braid", size=(1.0, 1.0), color2="#85775f", vary=0.06)
    k.material("key", "#c8baa0", rough=v.PAINT, pattern="carved", motif="key", size=(1.1, 1.0), color2="#8f8068", vary=0.05)
    k.material("teeth", "#c0b095", rough=v.PAINT, pattern="carved", motif="teeth", size=(1.3, 1.0), color2="#655a48", vary=0.05)
    k.material("plinth", "#b7a88c", vary=0.16)
    k.material("plaster", "#e0d9cb", vary=0.08)
    k.material("strip", "#d6ccb8", vary=0.08)
    k.material("glass", "#4e565c", rough=0.12, kind="window", pattern="panes", size=(1.0, 1.35), color2="#26282b", line=0.05, lit=0.3, inside="plain")
    k.material("lead", "#4b5054", rough=0.14, kind="window", pattern="panes", size=(0.42, 0.5), color2="#2d2b28", line=0.045, lit=0.35)
    k.material("louvre", "#4a2a24", pattern="planks", size=(5.0, 0.16), line=0.05, color2="#1d100e", vary=0.1)
    k.material("sash", "#7b463b", rough=0.6, vary=0.08)
    k.material("door", "#4b3025", rough=0.5, pattern="paving", size=(0.62, 0.9), line=0.06, color2="#2c1a13", vary=0.1)
    k.material("gold", "#b0905f", rough=0.6, vary=0.1)
    k.material("bronze", "#27332d", rough=0.45, metal=0.4, vary=0.16)
    k.material("names", "#1f211f", rough=0.35, metal=0.2, vary=0.06)
    k.material("script", "#8d7c55", rough=0.5, metal=0.3, pattern="planks", size=(8.0, 0.062), line=0.026, color2="#1f211f", vary=0.3)
    k.material("statue", "#c2a277", vary=0.14)
    k.material("robe", "#bd9c70", vary=0.12, pattern="corrugated", size=(0.1, 1.0), strength=1.2)
    k.material("sandstone", "#ac9a89", vary=0.14)
    k.material("cloak", "#a89584", vary=0.12, pattern="corrugated", size=(0.1, 1.0), strength=1.2)
    k.material("copper", "#56876f", rough=0.62, metal=0.15, pattern="seams", size=(0.5, 0.9), line=0.02, color2="#3d6450", vary=0.2)
    k.material("lobes", "#5d9078", rough=0.62, metal=0.15, pattern="corrugated", size=(0.36, 1.0), strength=1.3, vary=0.16)
    k.material("copper_dark", "#3f6a55", rough=0.65, metal=0.15, vary=0.2)
    k.material("tiles", "#7e5545", pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#5c3c31", color3="#91654f", vary=0.26)
    k.material("tiles_new", "#a8583c", pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#7c3f2b", color3="#b86a4b", vary=0.2)
    k.material("sheet", "#7f7f78", rough=0.6, metal=0.2, vary=0.14)
    k.material("gutter", "#4a3d36", rough=0.6, metal=0.2, vary=0.1)
    k.material("iron", "#2c2b29", rough=0.5, metal=0.4, vary=0.1)
    k.material("figures", "#4a5f53", rough=0.45, metal=0.4, vary=0.14)


def path(d=0.0, back=BACK):
    """Line around the front body, d metres outside of the wall; the middle and the cut corners break it."""
    half = [(MID + d, -d), (MID + d, 0.35 - d), (SIDE + d * 0.41, 0.35 - d), (CUT + d, 1.3 - d * 0.41), (CUT + d, back)]
    return [(-x, y) for x, y in half[::-1]] + half


def walls(k):
    """The three planes of the front, cut corners, sides of the front body."""
    ys, side = 0.35, SIDE - MID
    low, high = (C1 - 0.9, CAP) if k.lod < 2 else (UP, C2)          # from afar the walls fill the place of the entablatures
    door = [v.arch(0, 0.1, 2.1, 3.4, "door", 9)]
    with k.use("rustic"):
        v.wall(k, 2 * MID, low - v.FOOT, door, 0.55, -MID, v.FOOT, reveal="stone")
    with k.use("field"):
        v.wall(k, 2 * MID, high - UP + 0.1, [v.arch(0, UP + 0.05, 2.05, 4.45, "glass", 9), v.oval(0, 17.3, 2.1, 2.1, "glass", 14 if not k.lod else 8)], 0.4, -MID, UP - 0.1, reveal="stone")
    for s in (-1, 1):
        a = -SIDE if s < 0 else MID
        with k.at(0, ys, 0):
            with k.use("rustic"):
                v.wall(k, side, low - v.FOOT, [v.arch(s * 5.75, STR + 0.15, 1.15, 2.75, "open", 7)] if not k.lod else [], 0.3, a, v.FOOT, reveal="stone")
            if not k.lod:
                v.s8.niche(k, s * 5.75, STR + 0.15, 1.15, 2.75, "field", n=6)
            with k.use("field"):
                v.wall(k, side, high - UP + 0.1, (), x=a, z=UP - 0.1)
        for z0, z1, m in ((v.FOOT, low, "rustic"), (UP - 0.1, high, "field")):
            with k.use(m):                                          # steps beside the middle, cut corners, sides
                p = [(s * MID, 0, z0), (s * MID, ys, z0), (s * MID, ys, z1), (s * MID, 0, z1)]
                k.face(p if s > 0 else p[::-1])
                for (ax, ay), (bx, by) in (((s * SIDE, ys), (s * CUT, 1.3)), ((s * CUT, 1.3), (s * CUT, BACK))):
                    a_, b_ = ((ax, ay), (bx, by)) if s > 0 else ((bx, by), (ax, ay))
                    with k.along(a_, b_) as L:
                        v.plane(k, s8.box_poly(0, z0, L, z1))
                        if m == "field" and L > 2 and k.lod < 2:    # blind panel on the side of the front body
                            with k.use("strip"):
                                v.plane(k, s8.box_poly(0.9, UP + 0.6, L - 0.9, 14.6), -0.03)
    # behind the front, above the roof of the nave
    with k.along((CUT, BACK), (-CUT, BACK)) as L, k.use("field"):
        v.plane(k, s8.box_poly(0, EAVE - 0.5, L, C2 + 0.05))
        v.plane(k, s8.box_poly(-0.23, CAP, L + 0.23, C2))
        for a in (0, L - 0.3):
            v.plane(k, s8.box_poly(a, v.FOOT, a + 0.3, EAVE))
    with k.use("sheet"):
        k.flat([(-CUT, BACK), (-CUT, 1.3), (-SIDE, 0.35), (SIDE, 0.35), (CUT, 1.3), (CUT, BACK)], C2 + 0.05)


def base(k):
    """Ground storey: plinth, string, frieze with discs, cornice, gabled door, reliefs of bronze, niches."""
    with k.use("plinth"):
        if k.lod < 2:
            v.course(k, path(), v.FOOT, 0.85 - v.FOOT, 0.14)
            k.box(4.6, 1.5, 0.16 - v.FOOT, 0, -0.55, v.FOOT)
    if not k.lod:                                                   # blocks with joints on the corners and beside the middle
        rows = [(z, z + 0.44) for z in np.arange(0.95, 4.4, 0.52)] + [(z, z + 0.44) for z in np.arange(5.05, 8.2, 0.52)]
        with k.use("rustic"):
            for a, b, y in ((-SIDE, -7.05, 0.35), (-4.45, -MID - 0.05, 0.35), (-3.15, -2.05, 0.0), (2.05, 3.15, 0.0), (MID + 0.05, 4.45, 0.35), (7.05, SIDE, 0.35)):
                with k.at(0, y, 0):
                    for z0, z1 in rows:
                        s8.block(k, a, b, z0, z1, 0.07)
            for s in (-1, 1):
                a, b = ((SIDE, 0.35), (CUT, 1.3)) if s > 0 else ((-CUT, 1.3), (-SIDE, 0.35))
                with k.along(a, b) as L:
                    for z0, z1 in rows:
                        s8.block(k, 0.03, L - 0.03, z0, z1, 0.07)
    with k.use("trim"):
        v.course(k, path(), STR - 0.3, 0.34, 0.16)
        v.carved(k, path(), STR - 0.27, 0.2, "key", 0.17)
        k.cornice(path(), 0.42, 0.55, C1 - 0.5)
        if k.lod < 2:
            with k.use("field"):
                k.sweep([(0, 0), (0.1, 0), (0.1, 0.75), (0, 0.8)], path(), z=C1 - 1.15)
        if not k.lod:                                               # frieze: grooved blocks over the strips of stone, discs in rings between them
            glyphs = [(x, 0.35) for x in (-7.95, -7.45, -6.45, -5.1, -4.15, -3.6, 3.6, 4.15, 5.1, 6.45, 7.45, 7.95)] + [(x, 0.0) for x in (-2.95, -2.3, -1.3, -0.45, 0.45, 1.3, 2.3, 2.95)]
            discs = [(x, 0.35) for x in (-6.95, -5.78, 5.78, 6.95)] + [(x, 0.0) for x in (-1.8, -0.88, 0.0, 0.88, 1.8)]
            for x, y in glyphs:
                with k.at(0, y - 0.1, 0), k.use("glyph"):
                    s8.block(k, x - 0.2, x + 0.2, C1 - 1.08, C1 - 0.48, 0.08)
            for x, y in discs:
                with k.at(0, y - 0.1, 0):
                    s8.relief(k, v.rounded(x, C1 - 0.78, 0.36, 0.36, 9).difference(v.rounded(x, C1 - 0.78, 0.2, 0.2, 7)), 0.06)
    # door
    with k.use("stone"):
        if k.lod < 2:
            for s in (-1, 1):
                if k.lod:
                    s8.block(k, s * 1.72 - 0.22, s * 1.72 + 0.22, 0.2, 3.62, 0.24)
                else:                                               # round columns with Ionic capitals
                    x = s * 1.72
                    s8.block(k, x - 0.3, x + 0.3, 0.16, 0.42, 0.34)
                    k.lathe([(0.26, 0.42), (0.27, 0.5), (0.22, 0.58), (0.22, 1.5), (0.19, 3.3)], 12, x, -0.04, a0=-200, a1=20, crease=50)
                    for q in (-1, 1):
                        s8.relief(k, v.rounded(x + q * 0.2, 3.38, 0.26, 0.26, 9), 0.34); s8.relief(k, v.rounded(x + q * 0.2, 3.38, 0.12, 0.12, 6), 0.38)
                    s8.block(k, x - 0.3, x + 0.3, 3.46, 3.62, 0.3)
            s8.block(k, -2.0, 2.0, 3.62, 3.84, 0.26); s8.block(k, -1.98, 1.98, 3.84, 4.25, 0.22)
            s8.hood(k, 0, 4.25, 4.3, "triangle", 0.55, 0.22, 0.95)
        v.carved(k, [(-2.0, 0), (2.0, 0)], 4.16, 0.1, "teeth", 0.3)
    if not k.lod:
        a = v.arch(0, 0.1, 2.1, 3.4, n=9)[0]
        with k.use("gold"):
            s8.relief(k, a.buffer(0.26, join_style="mitre").difference(a).intersection(s8.box_poly(-3, 0.1, 3, 6)), 0.1)
    # relief over the door and the two slabs of bronze
    if k.lod < 2:
        with k.use("stone"):
            r = s8.box_poly(-1.75, 5.95, 1.75, 8.15)
            if not k.lod:                                           # frame with ears on a sill with two consoles, a ring of ribbon between them
                s8.relief(k, r.union(s8.box_poly(-1.95, 7.8, 1.95, 8.25)).difference(s8.box_poly(-1.45, 6.2, 1.45, 7.95)), 0.16)
                s8.block(k, -1.95, 1.95, 5.96, 6.12, 0.26)
                for s in (-1, 1):
                    s8.block(k, s * 1.72 - 0.2, s * 1.72 + 0.2, 5.5, 5.96, 0.2); s8.relief(k, v.rounded(s * 1.72, 5.8, 0.34, 0.26, 8), 0.27)
                s8.relief(k, v.rounded(0, 5.68, 0.46, 0.46, 12).difference(v.rounded(0, 5.66, 0.26, 0.26, 8)), 0.12)
        with k.use("field"):
            v.plane(k, s8.box_poly(-1.45, 6.2, 1.45, 7.95), -0.03)
        # the Mother of God on a cloud, the founders of the order kneel before her
        v.scene(k, [(0, 7.28, 0.62, "rise", 1), (-1.16, 6.28, 0.95, "stand", 1), (-0.82, 6.26, 0.8, "kneel", 1), (-0.34, 6.26, 0.72, "kneel", 1), (0.3, 6.26, 0.72, "kneel", -1), (0.62, 6.28, 0.92, "stand", -1),
                    (0.9, 6.26, 0.74, "kneel", -1), (1.22, 6.28, 0.95, "stand", -1)], 0.045, 1100, "carved")
    for s, m in ((-1, "names"), (1, "bronze")):
        with k.at(0, 0.35, 0):
            with k.use(m):
                v.plane(k, s8.box_poly(s * 5.77 - 1.22, 0.55, s * 5.77 + 1.22, 3.85), -0.03)
            if s < 0 and not k.lod:                                 # names of the fallen: a heading and six columns of lines
                with k.use("script"):
                    v.plane(k, s8.box_poly(-6.75, 3.52, -4.8, 3.72), -0.035)
                    for i in range(6):
                        x = -6.9 + 0.385 * i
                        v.plane(k, s8.box_poly(x, 0.72, x + (0.27, 0.3, 0.24)[i % 3], 3.4 if i % 2 else 3.33), -0.035)
            if s > 0 and not k.lod:
                memorial(k)
            if not k.lod:
                x = s * 5.75
                with k.use("stone"):                                # frame, foot and statue of the niche
                    o = v.arch(x, STR + 0.15, 1.15, 2.75, n=7)[0]
                    s8.relief(k, o.buffer(0.2, join_style="mitre").difference(o).intersection(s8.box_poly(-9, STR + 1.95, 9, 20)), 0.12)
                    for q in (-1, 1):
                        s8.block(k, x + q * 0.82 - 0.14, x + q * 0.82 + 0.14, STR + 0.1, STR + 2.1, 0.12)
                        s8.block(k, x + q * 0.82 - 0.2, x + q * 0.82 + 0.2, STR + 1.95, STR + 2.15, 0.17)
                    s8.relief(k, [(x - 0.14, STR + 2.72), (x + 0.14, STR + 2.72), (x + 0.2, STR + 3.14), (x - 0.2, STR + 3.14)], 0.2)
                    k.lathe([(0.06, STR - 0.5), (0.2, STR - 0.3), (0.52, STR + 0.02), (0.56, STR + 0.2)], 8, x, 0.05)
                    k.flat([(x + 0.56 * math.cos(t), 0.05 + 0.56 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)], STR + 0.2)
                v.figure(k, x, 0.05, STR + 0.2, 2.0, "friar" if s < 0 else "nun", 0, s, "statue", "robe", tris=640)
    if not k.lod:
        for s in (-1, 1):
            k.lamp(s * 1.7, -1.3, 3.0, 5)


def memorial(k):
    """Memorial of the hussars, a free half-relief: a horse with lowered head, its wounded rider held by a comrade who points to a cross in the rays, clouds behind them, grass below."""
    cap = lambda *a: ("cap", *a)
    horse = [(0.3, 0, 1.62, 0.62, 0.17, 0.3), (0.72, 0, 1.68, 0.34, 0.19, 0.34), (-0.18, 0, 1.64, 0.3, 0.18, 0.33), cap(-0.3, -0.03, 1.72, -0.62, -0.05, 1.74, 0.21, 0.16), cap(-0.62, -0.05, 1.74, -0.84, -0.05, 1.4, 0.15, 0.1),
             cap(-0.82, -0.06, 1.44, -0.92, -0.06, 1.12, 0.1, 0.07), cap(-0.2, -0.03, 1.42, -0.16, -0.03, 1.0, 0.1, 0.06), cap(-0.16, -0.03, 1.0, -0.2, -0.03, 0.62, 0.055, 0.05), cap(-0.02, 0.02, 1.4, 0.06, 0.02, 0.98, 0.08, 0.05),
             cap(0.06, 0.02, 0.98, 0.02, 0.02, 0.62, 0.05, 0.05), cap(0.84, 0, 1.5, 0.98, 0, 1.06, 0.13, 0.06), cap(0.98, 0, 1.06, 0.94, 0, 0.66, 0.055, 0.05), cap(0.66, 0.02, 1.4, 0.76, 0.02, 1.02, 0.1, 0.05), cap(1.02, 0, 1.72, 1.12, 0, 1.2, 0.06, 0.05)]
    rider = [cap(0.32, -0.08, 2.0, 0.28, -0.1, 2.44, 0.13, 0.15), (0.26, -0.12, 2.68, 0.085, 0.09, 0.12), cap(0.3, -0.16, 1.98, 0.36, -0.2, 1.56, 0.1, 0.075), cap(0.36, -0.2, 1.56, 0.3, -0.2, 1.24, 0.07, 0.05), cap(0.4, -0.1, 2.5, 0.62, -0.12, 2.24, 0.06, 0.05),
             cap(-0.02, -0.06, 1.98, -0.06, -0.08, 2.5, 0.14, 0.14), (-0.08, -0.1, 2.76, 0.085, 0.09, 0.11), cap(-0.14, -0.1, 2.58, -0.42, -0.1, 2.84, 0.06, 0.05), cap(-0.42, -0.1, 2.84, -0.62, -0.08, 3.1, 0.05, 0.04), cap(0.02, -0.1, 2.52, 0.2, -0.16, 2.4, 0.06, 0.05)]
    clouds = [(x, 0.05, z, r, 0.1, r * 0.55) for x, z, r in ((0.3, 3.28, 0.34), (0.72, 3.42, 0.3), (0.92, 3.0, 0.24), (0.66, 2.74, 0.26), (-0.1, 3.5, 0.26), (1.0, 2.5, 0.16))]
    grass = [(x, 0.02, z, r, 0.12, r * 0.7) for x, z, r in ((-0.85, 0.68, 0.22), (-0.45, 0.62, 0.18), (0.35, 0.64, 0.24), (0.7, 0.6, 0.18), (1.02, 0.66, 0.16))]
    with k.at(5.77, -0.03, 0), k.use("figures"), k.nocollide():
        for i in range(6):                                          # rays from the cross
            a = math.radians(-20 - 13 * i)
            p, q = (-0.72, 3.2), (-0.72 + 1.75 * math.cos(a), 3.2 + 1.75 * math.sin(a))
            s8.relief(k, Polygon([p, (q[0] - 0.05 * math.sin(a), q[1] + 0.05 * math.cos(a)), (q[0] + 0.05 * math.sin(a), q[1] - 0.05 * math.cos(a))]).intersection(s8.box_poly(-1.2, 1.9, 1.2, 3.8)), 0.03)
        s8.relief(k, [(-1.0, 3.3), (-0.98, 3.12), (-0.42, 3.2), (-0.44, 3.38)], 0.09); s8.relief(k, [(-0.86, 3.62), (-0.68, 3.64), (-0.6, 2.9), (-0.78, 2.88)], 0.07)
        k.blobs(horse, 0.045, 0.35, tris=900); k.blobs(rider, 0.04, 0.35, tris=800); k.blobs(clouds + grass, 0.06, 0.4, tris=420)


def order(k):
    """Upper storey: fluted Corinthian pilasters, window and round window, panels with candlesticks and wreaths, garlands, entablature, segment gable."""
    if k.lod < 2:
        for x, y in PILASTERS:
            w = 1.25 if abs(x) != 3.75 else 1.05
            with k.at(0, y, 0):
                with k.use("flutes"):
                    s8.block(k, x - w / 2, x + w / 2, UP + 0.55, CAP - 1.2, 0.2)
                with k.use("stone"):
                    s8.block(k, x - w * 0.6, x + w * 0.6, UP, UP + 0.55, 0.28)
                    if k.lod:
                        s8.block(k, x - w * 0.6, x + w * 0.6, CAP - 1.2, CAP, 0.26)
                    else:
                        with k.at(x, 0, CAP - 1.25):
                            s8.capital(k, 0.2, 1.25, half=w / 2)
    else:
        with k.use("stone"):
            for x, y in PILASTERS:
                s8.block(k, x - 0.6, x + 0.6, UP, CAP, 0.2 - y)
    with k.use("stone"):
        if not k.lod:
            # frame of the window: two small pilasters and an arch; ring of the round window
            o = v.arch(0, UP + 0.05, 2.05, 4.45, n=9)[0]
            s8.relief(k, o.buffer(0.42, join_style="mitre").difference(o).intersection(s8.box_poly(-3, 13.15, 3, 16)), 0.14)
            for s in (-1, 1):
                s8.block(k, s * 1.42 - 0.34, s * 1.42 + 0.34, UP + 0.05, 12.75, 0.14); s8.block(k, s * 1.48 - 0.46, s * 1.48 + 0.46, 12.75, 13.15, 0.24)
            for s in (-1, 1):
                k.box(0.12, 0.12, 4.0 if s < 0 else 0.12, 0 if s < 0 else 0, 0.34, UP + 0.05) if s < 0 else k.box(2.05, 0.12, 0.12, 0, 0.34, 12.6, bottom=True)
            c = v.rounded(0, 17.3, 2.1, 2.1, 14)
            s8.relief(k, c.buffer(0.3).simplify(0.03).difference(c), 0.16)
            v.bands(k, [(s8.box_poly(-1.65, 15.75, 1.65, 18.85), None)], 0.14, 0.05, "stone")
        # band half way up
        if k.lod < 2:
            for a, b, y in ((-7.05, -4.3, 0.35), (-1.8, 1.8, 0.0), (4.3, 7.05, 0.35)):
                with k.at(0, y, 0):
                    with k.use("trim"):
                        s8.block(k, a, b, 15.12, 15.5, 0.08); s8.block(k, a, b, 15.5, 15.6, 0.13)
                    v.carved(k, [(a, 0), (b, 0)], 15.14, 0.34, "leafage", 0.085)
    if not k.lod:
        for s in (-1, 1):
            x = s * 5.7
            with k.at(0, 0.35, 0), k.use("stone"):
                lo = Polygon([(x - 1.2, UP + 0.3), (x + 1.2, UP + 0.3), (x + 1.2, 13.9), (x + 1.35, 13.9), (x + 1.35, 14.5), (x - 1.35, 14.5), (x - 1.35, 13.9), (x - 1.2, 13.9)])
                s8.relief(k, lo.difference(s8.box_poly(x - 0.98, UP + 0.52, x + 0.98, 14.25)), 0.1)
                # candlestick with a flame on the panel
                shape = [(0.46, 0), (0.46, 0.12), (0.34, 0.2), (0.34, 0.62), (0.4, 0.68), (0.2, 0.8), (0.26, 1.0), (0.24, 1.14), (0.13, 1.2), (0.12, 2.1), (0.2, 2.16), (0.22, 2.36), (0.1, 2.46), (0.14, 2.66), (0.36, 2.86), (0.36, 2.94), (0.16, 3.0), (0.19, 3.14), (0.0, 3.5)]
                with k.use("carved"):
                    s8.relief(k, [(x + w, UP + 0.6 + z) for w, z in shape] + [(x - w, UP + 0.6 + z) for w, z in shape[::-1]], 0.13)
                    s8.relief(k, v.rounded(x, UP + 1.0, 0.4, 0.36, 8), 0.2); s8.relief(k, v.rounded(x, UP + 1.68, 0.44, 0.2, 8), 0.19)
                hi = s8.box_poly(x - 1.3, 15.65, x + 1.3, 18.25)
                s8.relief(k, hi.difference(hi.buffer(-0.2, join_style="mitre")), 0.09)
                with k.use("carved"):
                    v.wreath(k, x, 16.95, 1.0, 0.14)
                    s8.relief(k, [(x - 0.3, 16.12), (x - 0.1, 16.0), (x, 16.1), (x + 0.1, 16.0), (x + 0.3, 16.12), (x + 0.12, 16.24), (x - 0.12, 16.24)], 0.22)
                    word = s8.letters("IHS" if s < 0 else "SMV", 0.56, "DejaVu Serif", "bold", 0.12)
                    slim = 1.06 / (max(g.bounds[2] for g in word) - min(g.bounds[0] for g in word))             # narrow letters, as wide as the wreath leaves room
                    for g in word:
                        s8.relief(k, translate(scale(g, slim, 1.0, origin=(0, 0)).simplify(0.015), x, 16.64), 0.09)
                    for w, h in ((0.07, 0.22), (0.2, 0.07)):        # small cross over the letters
                        s8.block(k, x - w / 2, x + w / 2, 17.42 - h / 2, 17.42 + h / 2, 0.08)
                    v.festoon(k, x, 18.98, 1.85, 0.3, 0.14, 0.2)
    # entablature
    with k.use("trim"):
        if k.lod < 2:
            k.sweep([(0, 0), (0.18, 0), (0.18, 0.2), (0.22, 0.22), (0.22, 0.44), (0.26, 0.46), (0.26, 0.56), (0.34, 0.66), (0, 0.72)] if not k.lod else [(0, 0), (0.24, 0), (0.24, 0.6), (0, 0.7)], path(), z=CAP)
        with k.use("field"):
            k.sweep([(0.2, 0), (0.2, 0.9)], path(), z=CAP + 0.65, caps=False)
        if k.lod < 2:
            for a, b, y in ((-7.95, -6.35, 0.35), (-5.05, -3.35, 0.35), (-3.05, -0.5, 0.0), (0.5, 3.05, 0.0), (3.35, 5.05, 0.35), (6.35, 7.95, 0.35)):
                with k.at(0, y, 0):
                    v.carved(k, [(a, 0), (b, 0)], CAP + 0.78, 0.5, "scrolls", 0.215)
        if not k.lod:
            for x, y in ((-5.7, 0.35), (0.0, 0.0), (5.7, 0.35)):    # heads in rings
                with k.at(0, y - 0.2, 0), k.use("carved"):
                    s8.relief(k, v.rounded(x, CAP + 1.03, 0.56, 0.56, 12).difference(v.rounded(x, CAP + 1.03, 0.4, 0.4, 9)), 0.1); s8.relief(k, v.rounded(x, CAP + 1.02, 0.26, 0.34, 7), 0.13)
            v.carved(k, path(), CAP + 1.38, 0.16, "teeth", 0.3, body="trim")
        v.crown(k, path(), 20.7, C2 - 20.7, 1.15, 0.78 if not k.lod else 0.0, w=0.28)
    with k.use("stone"):
        # segment gable over the middle
        if k.lod < 2:
            half, rise = 4.0, 1.05
            r = (half * half + rise * rise) / (2 * rise)
            arc = lambda q, n: [(q * math.sin(t), C2 - 0.1 + rise - r + q * math.cos(t)) for t in np.linspace(math.asin(half / r), -math.asin(half / r), n + 1)]
            n = 12 if not k.lod else 6
            s8.relief(k, [(-half, C2 - 0.1), (half, C2 - 0.1), *arc(r, n)], 0.35)
            s8.relief(k, Polygon([*arc(r + 0.42, n), *arc(r, n)[::-1]]).buffer(0), 1.1)
            k.box(2 * MID + 1.8, 1.6, 1.5, 0, 1.3, C2)


def attic(k):
    """Balustrade with urns, two statues beside the tower."""
    with k.use("stone"):
        if k.lod < 2:
            for s in (-1, 1):
                for x, w in ((7.75, 1.0), (4.3, 0.7)):
                    k.box(w, 0.8, 1.6, s * x, 0.55, C2)
                a, b = sorted((s * 4.6, s * 7.3))
                k.box(b - a, 0.5, 0.45, (a + b) / 2, 0.55, C2)
                if k.lod:
                    k.box(b - a, 0.35, 1.0, (a + b) / 2, 0.55, C2 + 0.45)
                else:
                    s8.balusters(k, [(a, 0.55), (b, 0.55)], 1.05, C2 + 0.45, 0.36, 9.0, 0.36, 0.12, 6, ends=False, simple=True)
                # low wall over the cut corners and the sides
                p = [(s * 8.2, 0.75), (s * (CUT - 0.1), 1.6), (s * (CUT - 0.1), BACK)]
                k.sweep([(-0.2, 0), (0.2, 0), (0.2, 0.7), (-0.2, 0.7), (-0.2, 0)], p if s > 0 else p[::-1], z=C2)
                if not k.lod:
                    with k.use("sandstone"):                        # slender vase with a pine cone
                        k.lathe([(0.3, 0), (0.3, 0.1), (0.14, 0.22), (0.13, 0.4), (0.24, 0.52), (0.38, 0.78), (0.4, 0.98), (0.27, 1.12), (0.33, 1.2), (0.31, 1.45), (0.2, 1.78), (0.07, 2.02), (0, 2.08)], 9, s * 7.75, 0.55, C2 + 1.6, crease=45)
                k.box(1.4, 1.0, 1.7, s * 3.4, 0.75, C2)
    if k.lod < 2:
        for s, kind in ((-1, "bishop"), (1, "friar")):
            v.figure(k, s * 3.4, 0.72, C2 + 1.7, 2.85, kind, -14 * s, -1, "sandstone", "cloak", "iron", tris=900)
        if not k.lod:                                               # a child at the feet of the bishop
            with k.use("sandstone"), k.nocollide():
                k.blobs([(-3.95, 0.6, C2 + 2.05, 0.2, 0.2, 0.34), (-3.98, 0.52, C2 + 2.52, 0.15, 0.15, 0.17), ("cap", -3.85, 0.5, C2 + 2.2, -3.7, 0.4, C2 + 2.5, 0.07, 0.06)], 0.07, 0.4, tris=160)


def tower(k):
    """Two storeys with louvred windows on all four sides, cornices, balustrade, copper helmet with lantern and spire."""
    f1, f2 = C2, 31.0
    with k.at(0, TY, 0):
        for i in range(4):
            with k.at(0, 0, 0, yaw=90 * i):
                near = i != 2
                with k.at(0, -T1, 0):
                    o = v.arch(0, 24.65, 1.5, 3.5, "louvre", 7)
                    with k.use("field"):
                        v.wall(k, 2 * T1, (29.6 if k.lod < 2 else f2) - f1, [o], 0.3, -T1, f1, reveal="stone")
                    with k.use("stone"):
                        if k.lod < 2:
                            for s in (-1, 1):
                                s8.block(k, s * 2.3 - 0.5, s * 2.3 + 0.5, f1 + 1.4, 29.0, 0.14)
                                s8.block(k, s * 2.3 - 0.6, s * 2.3 + 0.6, 29.0 if k.lod or not near else 29.38, 29.6, 0.26)
                                if not k.lod and near:              # Ionic capital with a small garland
                                    for q in (-1, 1):
                                        s8.relief(k, v.rounded(s * 2.3 + q * 0.48, 29.2, 0.44, 0.42, 10), 0.24); s8.relief(k, v.rounded(s * 2.3 + q * 0.48, 29.2, 0.2, 0.2, 7), 0.29)
                                    s8.block(k, s * 2.3 - 0.4, s * 2.3 + 0.4, 29.14, 29.38, 0.2)
                                    with k.use("carved"):
                                        v.festoon(k, s * 2.3, 29.12, 0.62, 0.16, 0.2, 0.1, n=5, ribbons=False)
                        if not k.lod and near:
                            s8.relief(k, o[0].buffer(0.3, join_style="mitre").difference(o[0]).intersection(s8.box_poly(-2, 27.25, 2, 40)), 0.12)
                            for s in (-1, 1):
                                s8.block(k, s * 1.02 - 0.2, s * 1.02 + 0.2, 24.6, 27.0, 0.1); s8.block(k, s * 1.12 - 0.36, s * 1.12 + 0.36, 27.0, 27.3, 0.17)
                            s8.block(k, -1.3, 1.3, 24.4, 24.62, 0.2)
                            s8.relief(k, [(-0.14, 27.9), (0.14, 27.9), (0.2, 28.5), (-0.2, 28.5)], 0.2)
                            with k.at(0, 0.28, 0), k.use("sash"):   # frame of the louvres
                                s8.block(k, -0.05, 0.05, 24.65, 28.1, 0.06)
                                for z in (25.75, 26.95):
                                    s8.block(k, -0.74, 0.74, z, z + 0.08, 0.06)
                with k.at(0, -T2, 0):
                    o = v.arch(0, 32.1, 1.2, 2.75, "louvre", 7)
                    with k.use("field"):
                        v.wall(k, 2 * T2, (36.0 if k.lod < 2 else 37.2) - f2, [o], 0.3, -T2, f2, reveal="stone")
                    with k.use("stone"):
                        if k.lod < 2:
                            for s in (-1, 1):
                                s8.block(k, s * 2.1 - 0.5, s * 2.1 + 0.5, f2, 32.05, 0.46)
                                if not k.lod and near:
                                    k.lathe([(0.3, 32.0), (0.26, 35.0)], 8, s * 2.05, -0.12, a0=-180, a1=0, crease=60)
                                else:
                                    s8.block(k, s * 2.05 - 0.3, s * 2.05 + 0.3, 32.0, 35.0, 0.14)
                                if k.lod or not near:
                                    s8.block(k, s * 2.05 - 0.4, s * 2.05 + 0.4, 35.0, 35.9, 0.36)
                                else:
                                    with k.at(s * 2.05, -0.12, 35.0):
                                        s8.capital(k, 0.26, 0.9)
                        if not k.lod and near:
                            s8.relief(k, o[0].buffer(0.26, join_style="mitre").difference(o[0]).intersection(s8.box_poly(-2, 34.2, 2, 40)), 0.12)
                            for s in (-1, 1):
                                s8.block(k, s * 0.84 - 0.18, s * 0.84 + 0.18, 32.0, 34.0, 0.1); s8.block(k, s * 1.05 - 0.45, s * 1.05 + 0.45, 34.0, 34.25, 0.17)
                            s8.relief(k, v.rounded(0, 35.1, 0.5, 0.36, 8), 0.16)
                            with k.at(0, 0.28, 0), k.use("sash"):
                                s8.block(k, -0.045, 0.045, 32.1, 34.8, 0.06)
                                for z in (33.0, 33.95):
                                    s8.block(k, -0.6, 0.6, z, z + 0.07, 0.06)
        q = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]
        with k.use("trim"):
            k.sweep([(0, 0), (0.2, 0), (0.2, 0.35), (0, 0.4)], q(T1), True, 29.6) if k.lod < 2 else None
            k.cornice(q(T1), 0.62, 0.75, 29.95, True)
            k.box(2 * T1, 2 * T1, 0.35, z=30.65)
            k.flat(q(T2), 37.2) if k.lod == 2 else None
            k.sweep([(0, 0), (0.3, 0), (0.3, 0.35), (0, 0.4)], q(T2), True, 35.9) if k.lod < 2 else None
            v.crown(k, q(T2), 36.25, 0.95, 0.75, 0.62 if not k.lod else 0.0, True, w=0.24, console="stone")
            r = T2 - 0.15
            if k.lod < 2:
                if k.lod:
                    k.sweep([(-0.15, 0), (0.15, 0), (0.15, 1.05), (-0.15, 1.05)], q(r), True, 37.2)
                else:
                    for i in range(3):                              # not at the back, where nobody comes near
                        a, b = [((-r, -r), (r, -r)), ((r, -r), (r, r)), ((-r, r), (-r, -r))][i]
                        s8.balusters(k, [a, b], 1.05, 37.2, 0.36, 9.0, 0.34, 0.11, 5, ends=False, simple=True)
                    k.box(2 * r, 0.3, 1.05, 0, r, 37.2)
                for x, y in q(r):
                    k.box(0.75, 0.75, 1.15, x, y, 37.2)
        with k.use("copper_dark"):
            if not k.lod:
                for x, y in q(r):
                    k.lathe([(0.2, 0), (0.12, 0.15), (0.34, 0.5), (0.3, 0.85), (0.12, 1.2), (0, 1.35)], 8, x, y, 38.35, crease=60)
        k.box(2 * T2 - 0.6, 2 * T2 - 0.6, 0.12, z=37.2) if k.lod < 2 else None
        helmet(k)
        v.ball_cross(k, 0, 0, 48.45, 1.4, 0.2, "copper_dark")


def helmet(k):
    """Helmet of copper in two stages: bell with dormers and a rim of round lobes, square lantern with arched louvres, a second small dome with volutes at its corners, hollow spire with oval medallions."""
    st = v.square_turn
    if k.lod == 2:
        with k.use("copper"):
            st(k, [(1.95, 37.2, 0.45), (1.92, 39.8, 0.7), (1.25, 41.0, 0.45)]); st(k, [(1.0, 40.9, 0.35), (1.0, 43.1, 0.35)]); st(k, [(1.2, 43.1, 0.4), (1.0, 44.4, 0.35), (0.1, 48.5, 0.03)])
        return
    with k.use("copper"):
        st(k, [(1.95, 37.2, 0.5), (1.95, 38.3, 0.55), (1.72, 39.0, 0.6), (1.66, 39.5, 0.62)][:: 1 if not k.lod else 3])
        st(k, [(1.0, 41.1, 0.3), (1.0, 43.2, 0.3)] if not k.lod else [(1.62, 40.7, 0.62), (1.0, 41.1, 0.3), (1.0, 43.2, 0.3), (1.32, 43.46, 0.42)])                # level 1 has none of the thin dark rims that cover the joints
        st(k, [(1.3, 43.45, 0.42), (1.34, 43.7, 0.44), (1.2, 44.0, 0.4), (0.86, 44.4, 0.3), (0.64, 44.95, 0.22), (0.48, 45.7, 0.16), (0.32, 46.7, 0.1), (0.2, 47.7, 0.06), (0.16, 48.0, 0.05)][:: 1 if not k.lod else 2])
    with k.use("lobes"):                                            # the rim of lobes
        st(k, [(1.68, 39.45, 0.64), (2.1, 39.62, 0.78), (2.16, 39.95, 0.8), (1.98, 40.4, 0.74), (1.62, 40.75, 0.62), (1.38, 40.95, 0.5)][:: 1 if not k.lod else 2])
    with k.use("copper_dark"):
        st(k, [(1.36, 40.9, 0.48), (1.42, 41.02, 0.48), (1.36, 41.16, 0.48), (1.0, 41.2, 0.3)])
        st(k, [(1.0, 43.1, 0.3), (1.3, 43.24, 0.4), (1.36, 43.46, 0.42), (1.2, 43.5, 0.4)])
        st(k, [(0.16, 47.95, 0.05), (0.3, 48.15, 0.1), (0.3, 48.35, 0.1), (0.14, 48.5, 0.04)])
    if k.lod:
        with k.use("louvre"):
            for i in range(4):
                with k.at(0, 0, 0, yaw=90 * i), k.at(0, -1.0, 0):
                    v.plane(k, v.arch(0, 41.45, 0.75, 1.35, n=5)[0], -0.03)
        return
    for i in range(4):
        with k.at(0, 0, 0, yaw=90 * i):
            with k.at(0, -1.0, 0):                                  # lantern: corner strips, arched opening under a curved moulding
                o = v.arch(0, 41.5, 0.72, 1.35, n=6)[0]
                with k.use("copper_dark"):
                    v.plane(k, o, -0.02)
                with k.use("lobes"):
                    s8.relief(k, o.buffer(0.12, join_style="mitre").difference(o), 0.1)
                    for q in (-1, 1):
                        s8.block(k, q * 0.72 - 0.12, q * 0.72 + 0.12, 41.3, 42.95, 0.12); s8.block(k, q * 0.72 - 0.17, q * 0.72 + 0.17, 42.85, 43.12, 0.18)
                    s8.relief(k, v.rounded(0, 43.02, 0.3, 0.26, 7), 0.2)
            with k.at(0, -1.86, 0):                                 # dormer with louvres between two volutes
                o = v.rounded(0, 38.62, 0.94, 1.14, 11)
                with k.use("lobes"):
                    s8.relief(k, v.rounded(0, 38.62, 1.3, 1.5, 12).difference(o), 0.34)
                    s8.relief(k, [(-0.85, 39.1), (-0.4, 39.42), (0.0, 39.56), (0.4, 39.42), (0.85, 39.1), (0.5, 39.22), (0.0, 39.34), (-0.5, 39.22)], 0.44)
                with k.use("copper_dark"):
                    v.plane(k, o, -0.1)
                with k.use("copper"):
                    for q in (-1, 1):
                        v.volute(k, q * 0.92, 38.15, 0.26, 0.3); v.volute(k, q * 0.8, 38.85, 0.18, 0.3)
            with k.at(0, -1.24, 0), k.use("lobes"):                 # small hood on the upper dome, medallion on the spire
                s8.relief(k, [(-0.3, 43.5), (0.3, 43.5), (0.24, 43.95), (0.0, 44.25), (-0.24, 43.95)], 0.16)
            with k.at(0, -0.5, 0), k.use("lobes"):
                s8.relief(k, v.rounded(0, 45.9, 0.34, 0.5, 9).difference(v.rounded(0, 45.9, 0.18, 0.3, 7)), 0.1)
        with k.at(0, 0, 0, yaw=90 * i + 45), k.use("copper"):       # volutes that stand out at the corners of the upper dome
            p = Polygon([(1.1, 43.5), (1.62, 43.5), (1.72, 43.72), (1.62, 43.98), (1.42, 44.06), (1.2, 44.5), (0.96, 44.95), (0.74, 45.3), (0.68, 45.1), (0.84, 44.4)])
            for y, back in ((-0.07, False), (0.07, True)):
                v.plane(k, p, y, back=back)
            c = list(p.exterior.coords)[:-1]
            for a, b in zip(c, c[1:] + c[:1]):
                k.face([(a[0], -0.07, a[1]), (a[0], 0.07, a[1]), (b[0], 0.07, b[1]), (b[0], -0.07, b[1])])


def ear_window(x, z, w=2.3, h=3.3):
    """Baroque window with ears: narrow in the middle of its sides, curved above and below."""
    s = [(0.5, 0.0), (0.56, 0.13), (0.42, 0.24), (0.42, 0.68), (0.56, 0.78), (0.5, 0.9), (0.24, 0.93), (0.12, 1.0)]
    lo = [(0.2, 0.0), (0.2, -0.06)]
    r = lo[::-1] + s
    return Polygon([(x + w * a, z + h * b) for a, b in r] + [(x - w * a, z + h * b) for a, b in r[::-1]]).buffer(0)


def nave(k):
    """Nave with three bays, choir, tiled roofs, low annex."""
    bays = v.spread(BACK, NAVE, 3)
    for s in (-1, 1):
        a, b = ((HALF, BACK), (HALF, NAVE)) if s > 0 else ((-HALF, NAVE), (-HALF, BACK))
        with k.along(a, b) as L:
            pos = [y - BACK if s > 0 else NAVE - y for y in bays]
            ops = [(ear_window(x, 7.5) if k.lod < 2 else rect(x, 7.5, 1.7, 3.3)[0], "lead") for x in pos]
            with k.use("plaster"):
                v.wall(k, L, EAVE - v.FOOT, ops, 0.4, 0, v.FOOT, reveal="strip")
                if k.lod < 2:
                    v.course(k, [(0, 0), (L, 0)], v.FOOT, 0.7 - v.FOOT, 0.12, mat="plinth")
            if k.lod < 2:
                with k.use("strip"):
                    for x in (0.4, L / 3, 2 * L / 3, L - 0.5):
                        s8.block(k, x - 0.42, x + 0.42, 0.7, EAVE - 1.0, 0.1)
                    s8.block(k, 0, L, EAVE - 1.0, EAVE - 0.4, 0.1)
                    if not k.lod:
                        for o, _ in ops:
                            s8.relief(k, o.buffer(0.26, join_style="mitre", mitre_limit=2).simplify(0.03).difference(o), 0.12)
            with k.use("gutter"):
                k.cornice([(0, 0), (L, 0)], 0.5, 0.42, EAVE - 0.42)
            for x in (1.15, L - 1.3):
                v.pipe(k, x, 0.0, EAVE - 0.7, mat="gutter")
    # roofs: the front gable leans on the front body, the back end slopes
    v.gable_roof(k, -HALF, HALF, BACK - 0.05, NAVE, EAVE, RIDGE - EAVE, 0.45, HALF * 0.95, "tiles")
    with k.along((HALF, NAVE), (-HALF, NAVE)) as L, k.use("plaster"):
        v.plane(k, s8.box_poly(0, v.FOOT, L, EAVE))
        with k.use("gutter"):
            k.cornice([(0, 0), (L, 0)], 0.5, 0.42, EAVE - 0.42) if k.lod < 2 else None
    x0, x1 = CX - CHOIR, CX + CHOIR
    c = [(x1, NAVE), (x1, END - 2.2), (x1 - 2.2, END), (x0 + 2.2, END), (x0, END - 2.2), (x0, NAVE)]
    for i, (p, q) in enumerate(zip(c[:-1], c[1:])):
        with k.along(p, q) as L:
            with k.use("plaster"):
                v.plane(k, s8.box_poly(0, v.FOOT, L, EAVE2))
            if L > 5 and k.lod < 2:
                with k.use("strip"):
                    m = 2
                    for j in range(m):
                        u = L * (j + 0.5) / m
                        o = s8.box_poly(u - L / m * 0.38, 7.0, u + L / m * 0.38, EAVE2 - 1.4)
                        v.plane(k, o.difference(o.buffer(-0.22, join_style="mitre")) if not k.lod else o, -0.03)
            with k.use("gutter"):
                k.cornice([(0, 0), (L, 0)], 0.45, 0.4, EAVE2 - 0.4) if k.lod < 2 else None
    rim = [(x1 + 0.45, NAVE - 0.3), (x1 + 0.45, END - 2.0), (x1 - 2.0, END + 0.45), (x0 + 2.0, END + 0.45), (x0 - 0.45, END - 2.0), (x0 - 0.45, NAVE - 0.3)]
    top = [(CX, NAVE - 4.0, RIDGE2), (CX, END - CHOIR, RIDGE2)]
    e = EAVE2 - 0.3
    with k.use("tiles"):
        k.face([(*rim[0], e), (*rim[1], e), top[1], top[0]]); k.face([(*rim[4], e), (*rim[5], e), top[0], top[1]])
        for a, b in ((1, 2), (2, 3), (3, 4)):
            k.face([(*rim[a], e), (*rim[b], e), top[1]])
    # annex beside the choir (sacristy, new tiles): x from the choir to 10.6
    p = [(x1, NAVE + 0.02), (10.4, NAVE + 0.02), (10.4, 37.2), (8.6, 40.0), (x1, 40.0)]
    for i, (a, b) in enumerate(zip(p[1:-1], p[2:])):
        with k.along(a, b) as L, k.use("plaster"):
            v.wall(k, L, 6.3 - v.FOOT, [rect(L / 2, z, 1.15, 1.75, "lead") for z in (0.9, 3.9)] if i == 1 else [], 0.2, 0, v.FOOT)
    with k.along((HALF, NAVE + 0.02), (10.4, NAVE + 0.02)) as L, k.use("plaster"):
        v.plane(k, s8.box_poly(0, v.FOOT, L, 6.3))
    with k.use("tiles_new"):
        up = 9.6
        k.face([(10.8, NAVE - 0.3, 6.1), (10.8, 37.4, 6.1), (x1, 35.0, up), (x1, NAVE - 0.3, up)])
        k.face([(10.8, 37.4, 6.1), (8.8, 40.4, 6.1), (x1, 35.0, up)])
        k.face([(8.8, 40.4, 6.1), (x1, 40.4, 6.1), (x1, 35.0, up)])


def build(k):
    materials(k)
    s8.coarse(k, 0.35)
    walls(k)
    base(k)
    order(k)
    attic(k)
    tower(k)
    nave(k)


if __name__ == "__main__":
    v.main("servite_church", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Belvárosi Szent Anna-templom (szerviták temploma)", "name_en": "Church of Saint Anne (Servite church)", "year": 1732, "architect": "János Hölbling, János György Pauer"})
