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
    k.material("field", "#cfcac1", rough=v.PAINT, vary=0.08)
    k.material("stone", "#d2ccba", rough=v.PAINT, vary=0.1)
    k.material("rustic", "#cfc9b8", rough=v.PAINT, pattern="planks", size=(30.0, 0.52), line=0.035, color2="#8f8a7d", vary=0.08)
    k.material("flutes", "#d2ccba", rough=v.PAINT, pattern="planks", size=(0.16, 40.0), line=0.035, color2="#a29d90", vary=0.06)
    k.material("carved", "#c9c0aa", rough=v.PAINT, pattern="paving", size=(0.62, 0.62), line=0.13, color2="#b3aa97", vary=0.1)
    k.material("plinth", "#b7a88c", vary=0.16)
    k.material("plaster", "#d2c9b4", vary=0.12)
    k.material("strip", "#c6bba3", vary=0.1)
    k.material("glass", "#4e565c", rough=0.12, kind="window", pattern="panes", size=(0.5, 0.75), color2="#34363a", line=0.04, lit=0.3)
    k.material("lead", "#4b5054", rough=0.14, kind="window", pattern="panes", size=(0.42, 0.5), color2="#2d2b28", line=0.045, lit=0.35)
    k.material("louvre", "#5e3f38", pattern="planks", size=(5.0, 0.16), line=0.05, color2="#291c19", vary=0.12)
    k.material("door", "#4b3025", rough=0.5, pattern="paving", size=(0.62, 0.9), line=0.06, color2="#382219", vary=0.1)
    k.material("gold", "#a58a62", rough=0.6, vary=0.1)
    k.material("bronze", "#363d38", rough=0.45, metal=0.45, vary=0.16)
    k.material("names", "#2e302f", rough=0.4, metal=0.3, pattern="planks", size=(0.24, 30.0), line=0.04, color2="#6a675c", vary=0.1)
    k.material("statue", "#b1946d", vary=0.2)
    k.material("copper", "#5b806e", rough=0.62, metal=0.15, pattern="seams", size=(0.5, 0.9), line=0.02, color2="#46695a", vary=0.26)
    k.material("copper_dark", "#466a5b", rough=0.65, metal=0.15, vary=0.26)
    k.material("tiles", "#7e5545", pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#5c3c31", color3="#91654f", vary=0.26)
    k.material("tiles_new", "#a8583c", pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#7c3f2b", color3="#b86a4b", vary=0.2)
    k.material("sheet", "#7f7f78", rough=0.6, metal=0.2, vary=0.14)
    k.material("wood", "#5a4030", rough=0.7, vary=0.1)
    k.material("gutter", "#4a3d36", rough=0.6, metal=0.2, vary=0.1)
    k.material("figures", "#56625a", rough=0.5, metal=0.4, vary=0.14)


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
    with k.use("stone"):
        v.course(k, path(), STR - 0.3, 0.34, 0.16)
        if k.lod < 2:
            k.sweep([(0, 0), (0.1, 0), (0.1, 0.75), (0, 0.8)], path(), z=C1 - 1.15)
        k.cornice(path(), 0.42, 0.55, C1 - 0.5)
        if not k.lod:
            for x, y in [(x, 0.35) for x in (-7.8, -6.75, -5.75, -4.75, -3.85, 3.85, 4.75, 5.75, 6.75, 7.8)] + [(x, 0.0) for x in (-2.6, -1.55, -0.5, 0.5, 1.55, 2.6)]:
                with k.at(0, y - 0.1, 0):
                    s8.block(k, x - 0.13, x + 0.13, C1 - 1.02, C1 - 0.5, 0.08)
    # door
    with k.use("stone"):
        if k.lod < 2:
            for s in (-1, 1):
                s8.block(k, s * 1.72 - 0.22, s * 1.72 + 0.22, 0.2, 3.62, 0.24)
                if not k.lod:
                    s8.block(k, s * 1.72 - 0.3, s * 1.72 + 0.3, 3.3, 3.62, 0.32); s8.block(k, s * 1.72 - 0.3, s * 1.72 + 0.3, 0.2, 0.6, 0.32)
            s8.block(k, -2.0, 2.0, 3.62, 4.25, 0.28)
            s8.hood(k, 0, 4.25, 4.3, "triangle", 0.55, 0.22, 0.95)
    if not k.lod:
        a = v.arch(0, 0.1, 2.1, 3.4, n=9)[0]
        with k.use("gold"):
            s8.relief(k, a.buffer(0.26, join_style="mitre").difference(a).intersection(s8.box_poly(-3, 0.1, 3, 6)), 0.1)
    # relief over the door and the two slabs of bronze
    if k.lod < 2:
        with k.use("stone"):
            r = s8.box_poly(-1.75, 5.95, 1.75, 8.15)
            s8.relief(k, r.difference(s8.box_poly(-1.45, 6.2, 1.45, 7.9)), 0.16) if not k.lod else None
            if not k.lod:
                s8.block(k, -1.85, 1.85, 5.7, 5.92, 0.24)
        with k.use("carved"):
            v.plane(k, s8.box_poly(-1.45, 6.2, 1.45, 7.9), -0.03)
        if not k.lod:
            with k.use("stone"):                                    # the scene on the relief: figures around a table, an angel above them
                for x, z, w, h in ((-1.1, 6.3, 0.36, 0.85), (-0.62, 6.3, 0.34, 0.75), (-0.1, 6.35, 0.4, 0.55), (0.42, 6.3, 0.34, 0.75), (0.95, 6.3, 0.4, 0.9), (0.0, 7.2, 0.62, 0.5)):
                    s8.relief(k, v.rounded(x, z + h / 2, w, h, 7), 0.12)
    for s, m in ((-1, "names"), (1, "bronze")):
        with k.at(0, 0.35, 0):
            with k.use(m):
                v.plane(k, s8.box_poly(s * 5.77 - 1.22, 0.55, s * 5.77 + 1.22, 3.85), -0.03)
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
                    k.lathe([(0.06, STR - 0.5), (0.2, STR - 0.3), (0.52, STR + 0.02), (0.56, STR + 0.2)], 8, x, 0.05)
                    k.flat([(x + 0.56 * math.cos(t), 0.05 + 0.56 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)], STR + 0.2)
                with k.use("statue"):
                    k.statue(2.05, "robe", x, 0.05, STR + 0.2, tris=520)
    if not k.lod:
        for s in (-1, 1):
            k.lamp(s * 1.7, -1.3, 3.0, 5)


def memorial(k):
    """Memorial of the hussars, a free sketch in plain shapes: horse with lowered head to the left, a wounded man held in the saddle by two others, an arm stretched to the end of a cross."""
    horse = [(-0.95, 1.35), (-0.82, 1.3), (-0.72, 1.5), (-0.6, 1.75), (-0.5, 1.55), (-0.42, 1.42), (-0.36, 1.1), (-0.38, 0.75), (-0.24, 0.75), (-0.2, 1.15), (-0.12, 1.35), (0.45, 1.36), (0.68, 1.3), (0.78, 1.05),
             (0.86, 0.78), (1.0, 0.78), (0.96, 1.15), (0.92, 1.45), (1.02, 1.7), (0.92, 1.95), (0.6, 2.06), (0.0, 2.02), (-0.35, 2.1), (-0.62, 2.15), (-0.82, 2.0), (-0.92, 1.7)]
    leg = [(-0.04, 1.36), (0.04, 0.75), (0.17, 0.75), (0.16, 1.36)]
    wounded = [(0.12, 1.2), (0.3, 1.25), (0.34, 1.7), (0.42, 2.1), (0.5, 2.5), (0.42, 2.8), (0.28, 2.92), (0.14, 2.8), (0.08, 2.5), (0.1, 2.0)]
    left = [(-0.3, 2.06), (0.06, 2.06), (0.08, 2.5), (0.05, 2.8), (-0.1, 2.92), (-0.25, 2.86), (-0.55, 3.25), (-0.66, 3.18), (-0.38, 2.7), (-0.33, 2.3)]
    right = [(0.5, 2.08), (0.86, 2.08), (0.82, 2.5), (0.72, 2.76), (0.56, 2.86), (0.52, 2.5)]
    beam = [(-1.0, 3.32), (-0.98, 3.14), (-0.5, 3.24), (-0.52, 3.42)]
    heads = [v.rounded(x, z, 0.24, 0.28, 7) for x, z in ((0.3, 3.02), (-0.04, 3.04), (0.66, 2.96))]
    with k.at(5.77, 0, 0), k.use("figures"):
        for shape, d in ((horse, 0.12), (leg, 0.08), (beam, 0.07), (left, 0.14), (right, 0.12), (wounded, 0.2), *((h, 0.2) for h in heads)):
            s8.relief(k, Polygon(shape) if isinstance(shape, list) else shape, d)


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
                with k.at(0, y, 0), k.use("carved"):
                    s8.block(k, a, b, 15.1, 15.5, 0.08)
    if not k.lod:
        for s in (-1, 1):
            x = s * 5.7
            with k.at(0, 0.35, 0), k.use("stone"):
                lo = Polygon([(x - 1.2, UP + 0.3), (x + 1.2, UP + 0.3), (x + 1.2, 13.9), (x + 1.35, 13.9), (x + 1.35, 14.5), (x - 1.35, 14.5), (x - 1.35, 13.9), (x - 1.2, 13.9)])
                s8.relief(k, lo.difference(s8.box_poly(x - 0.98, UP + 0.52, x + 0.98, 14.25)), 0.1)
                # candlestick on the panel
                shape = [(0.42, 0), (0.42, 0.3), (0.3, 0.45), (0.34, 0.75), (0.16, 0.95), (0.13, 2.4), (0.26, 2.55), (0.3, 2.9), (0.14, 3.05), (0.24, 3.35), (0.05, 3.8)]
                s8.relief(k, [(x + w, UP + 0.6 + z) for w, z in shape] + [(x - w, UP + 0.6 + z) for w, z in shape[::-1]], 0.14)
                hi = s8.box_poly(x - 1.3, 15.65, x + 1.3, 18.25)
                s8.relief(k, hi.difference(hi.buffer(-0.2, join_style="mitre")), 0.09)
                ring = v.rounded(x, 16.95, 1.95, 1.95, 12)
                s8.relief(k, ring.difference(ring.buffer(-0.28)), 0.16)
                for q in (-0.34, 0.0, 0.34):                        # the letters of the wreath only as three upright strokes
                    s8.block(k, x + q - 0.07, x + q + 0.07, 16.65, 17.25, 0.08)
                v.swag(k, x, 19.0, 2.1, 0.32, 0.14, 0.24)
    # entablature
    with k.use("stone"):
        if k.lod < 2:
            k.sweep([(0, 0), (0.24, 0), (0.24, 0.5), (0.32, 0.6), (0, 0.7)], path(), z=CAP)
        with k.use("carved"):
            k.sweep([(0.2, 0), (0.2, 0.9)], path(), z=CAP + 0.65, caps=False)
        v.crown(k, path(), 20.7, C2 - 20.7, 1.15, 0.78 if not k.lod else 0.0, w=0.28)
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
                    k.lathe([(0.3, 0), (0.18, 0.25), (0.42, 0.7), (0.44, 1.0), (0.3, 1.45), (0.1, 1.85), (0, 1.95)], 8, s * 7.75, 0.55, C2 + 1.6, crease=60)
                k.box(1.4, 1.0, 1.7, s * 3.4, 0.75, C2)
    if k.lod < 2:
        with k.use("statue"):
            for s in (-1, 1):
                k.statue(2.85, "robe", s * 3.4, 0.72, C2 + 1.7, yaw=-12 * s, tris=620 if not k.lod else 160)
            if not k.lod:
                k.beam((-2.72, 0.5, C2 + 1.7), (-2.72, 0.5, C2 + 5.0), 0.07)
                k.lathe([(0.2, 2.6), (0.27, 2.8), (0.02, 3.3)], 6, -3.4, 0.72, C2 + 1.7)       # mitre of the bishop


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
                                s8.block(k, s * 2.3 - 0.6, s * 2.3 + 0.6, 29.0, 29.6, 0.26)
                        if not k.lod and near:
                            s8.relief(k, o[0].buffer(0.3, join_style="mitre").difference(o[0]).intersection(s8.box_poly(-2, 27.25, 2, 40)), 0.12)
                            for s in (-1, 1):
                                s8.block(k, s * 1.02 - 0.2, s * 1.02 + 0.2, 24.6, 27.0, 0.1); s8.block(k, s * 1.12 - 0.36, s * 1.12 + 0.36, 27.0, 27.3, 0.17)
                            s8.block(k, -1.3, 1.3, 24.4, 24.62, 0.2)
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
                                s8.block(k, s * 2.05 - 0.4, s * 2.05 + 0.4, 35.0, 35.9, 0.36)
                        if not k.lod and near:
                            s8.relief(k, o[0].buffer(0.26, join_style="mitre").difference(o[0]).intersection(s8.box_poly(-2, 34.2, 2, 40)), 0.12)
                            for s in (-1, 1):
                                s8.block(k, s * 0.84 - 0.18, s * 0.84 + 0.18, 32.0, 34.0, 0.1); s8.block(k, s * 1.05 - 0.45, s * 1.05 + 0.45, 34.0, 34.25, 0.17)
        q = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]
        with k.use("stone"):
            k.sweep([(0, 0), (0.2, 0), (0.2, 0.35), (0, 0.4)], q(T1), True, 29.6) if k.lod < 2 else None
            k.cornice(q(T1), 0.62, 0.75, 29.95, True)
            k.box(2 * T1, 2 * T1, 0.35, z=30.65)
            k.flat(q(T2), 37.2) if k.lod == 2 else None
            k.sweep([(0, 0), (0.3, 0), (0.3, 0.35), (0, 0.4)], q(T2), True, 35.9) if k.lod < 2 else None
            v.crown(k, q(T2), 36.25, 0.95, 0.75, 0.62 if not k.lod else 0.0, True, w=0.24)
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
        # helmet
        with k.use("copper"):
            v.square_turn(k, [(1.95, 37.2, 0.45), (1.95, 38.2, 0.45), (1.8, 38.5, 0.5), (1.76, 38.8, 0.6), (1.86, 39.3, 0.7), (1.92, 39.7, 0.72), (1.8, 40.2, 0.7), (1.5, 40.6, 0.6), (1.3, 40.85, 0.5), (1.25, 41.1, 0.45)][:: 1 if not k.lod else 3]
                          if k.lod < 2 else [(1.95, 37.2, 0.45), (1.92, 39.8, 0.7), (1.25, 41.0, 0.45)])
            v.square_turn(k, [(1.0, 40.9, 0.35), (1.0, 43.1, 0.35)])
            v.square_turn(k, [(1.0, 43.0, 0.35), (1.3, 43.15, 0.42), (1.32, 43.4, 0.42), (1.12, 43.6, 0.38), (1.12, 44.0, 0.38), (0.92, 44.5, 0.32), (0.62, 45.1, 0.22), (0.42, 45.9, 0.14), (0.28, 46.9, 0.1), (0.15, 48.0, 0.05), (0.08, 48.55, 0.03)][:: 1 if not k.lod else 2]
                          if k.lod < 2 else [(1.2, 43.1, 0.4), (1.0, 44.4, 0.35), (0.1, 48.5, 0.03)])
        with k.use("copper_dark"):
            if k.lod < 2:
                v.square_turn(k, [(1.36, 40.7, 0.5), (1.42, 40.85, 0.5), (1.36, 41.05, 0.5), (1.05, 41.2, 0.35)])
            if not k.lod:
                for i in range(4):
                    with k.at(0, 0, 0, yaw=90 * i):
                        with k.at(0, -1.0, 0):
                            o = v.arch(0, 41.45, 0.75, 1.35, n=5)[0]
                            s8.relief(k, o.buffer(0.14, join_style="mitre").difference(o), 0.08)
                        with k.at(0, -1.76, 0):
                            s8.relief(k, v.rounded(0, 38.75, 0.8, 0.9, 8), 0.3)
        with k.use("louvre"):
            if k.lod < 2:
                for i in range(4):
                    with k.at(0, 0, 0, yaw=90 * i), k.at(0, -1.0, 0):
                        v.plane(k, v.arch(0, 41.45, 0.75, 1.35, n=5)[0], -0.03)
        v.ball_cross(k, 0, 0, 48.45, 1.4, 0.2, "copper_dark")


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
