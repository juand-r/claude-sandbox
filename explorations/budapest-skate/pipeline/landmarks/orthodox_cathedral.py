"""Orthodox Cathedral of the Dormition, Petőfi tér 2 (1791-1801, József Jung; front and helmets of 1872-1873 by Miklós Ybl). The helmet of the southern tower, lost in 1945, stands again: the photographs
of 2021 and later show both, the old one green, the new one nearly black.

Sources: outline from the map (w248922965): front 27.6 m, towers 5.3 to 5.6 m deep, nave 20 m wide, choir with five sides. Heights and widths from a photograph taken from Elisabeth Bridge 400 m away
(Petefiter2, 19 December 2022, 04), solved together with one from the square (Yair Haklai, 28 September 2026, 05): string 5.7, main cornice 16.7, first cornice of the towers 21.8, second 29.7,
tip of the helmets 46.6, top of the crosses 50.5, ridge of the nave 21.8 m. The place of the camera on the bridge leaves about four per cent open in all heights.
Details of the attic: Brian Harrington Spier 2010 (02). Back: aerial photograph of the state (2016) for the shape of the roof; Globetrotter19 2016 (10: one window of the nave from the yard).
Guessed: number of windows of the nave and choir, the door, steps, everything of the walls towards the yards.

Frame: origin in the middle of the front; the fronts of the towers lie in y = 0 and look to -y (west, towards the Danube).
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

ID = "w248922965"
E, N, FRONT = 789.292, -505.552, 254.1
TX, TY, T = 11.4, 2.4, 2.4                                          # middle and half width of the towers
B = 2.18                                                            # half width of the belfry
MID, MY, RY, AY = 5.27, 0.5, 0.9, 1.3                               # half width and plane of the middle; plane of the recesses below and in the attic
STR, UP, CAP, C1, A1, A2 = 5.35, 5.73, 14.7, 16.7, 21.6, 22.9       # string, foot and top of the order, main cornice, attic, cornice under the gable
GABLE = 25.45
F1, F2, F3 = 21.84, 27.65, 29.75                                    # cornice of the first storey of the towers, top of the pilasters and cornice of the belfry
HALF, NAVE, EAVE, RIDGE = 10.05, 31.75, 14.7, 21.8
CHOIR = [(10.05, 31.75), (7.06, 36.1), (2.5, 38.75), (-2.5, 38.75), (-7.2, 36.3), (-10.05, 31.75)]


def materials(k):
    k.material("white", "#dbd8d1", rough=v.PAINT, vary=0.04)
    k.material("blocks", "#dfddd6", rough=v.PAINT, pattern="ashlar", size=(1.7, 0.62), line=0.018, color2="#b4b1a9", vary=0.04)
    k.material("rustic", "#d8d4cd", rough=v.PAINT, pattern="planks", size=(30.0, 0.5), line=0.045, color2="#9c9992", vary=0.04)
    k.material("glyph", "#d8d5ce", rough=v.PAINT, pattern="planks", size=(0.17, 40.0), line=0.04, color2="#9a978f", vary=0.04)
    k.material("ochre", "#c4b797", vary=0.12)                                         # unpainted limestone of the capitals
    k.material("shade", "#cbc8c0", rough=v.PAINT, vary=0.04)
    k.material("teeth", "#dad6cf", rough=v.PAINT, pattern="carved", motif="teeth", size=(1.2, 1.0), color2="#7b776f", vary=0.03)
    k.material("roses", "#dad6cf", rough=v.PAINT, pattern="carved", motif="rosettes", size=(1.2, 1.0), color2="#9a958b", vary=0.03)
    k.material("leafage", "#b9a478", pattern="carved", motif="leaves", size=(0.5, 1.0), color2="#6f5f40", vary=0.1)
    silver = dict(rough=0.5, metal=0.3, pattern="carved", color2="#2b2c2b", vary=0.1)
    k.material("silver", "#a3a59f", motif="scroll", size=(1.0, 1.0), **silver)
    k.material("beads", "#a3a59f", motif="eggs", size=(0.7, 1.0), **silver)
    k.material("glass", "#3d464c", rough=0.12, kind="window", pattern="panes", size=(0.54, 0.7), color2="#22262a", line=0.045, lit=0.3)
    k.material("louvre", "#40352f", pattern="planks", size=(5.0, 0.17), line=0.05, color2="#1f1613", vary=0.12)
    k.material("door", "#4b3226", rough=0.5, pattern="paving", size=(0.52, 0.9), line=0.06, color2="#33211a", vary=0.1)
    k.material("marble", "#7d564e", rough=0.45, vary=0.14)                             # two plaques beside the door
    k.material("rose", "#bda79b", rough=0.6, vary=0.14)                                # pale pink limestone of the portal
    k.material("green", "#50594a", rough=0.6, metal=0.15, vary=0.24)
    k.material("black", "#393536", rough=0.5, metal=0.3, vary=0.16)
    k.material("zinc", "#83857f", rough=0.5, metal=0.3, vary=0.14)
    k.material("gold", "#b8923f", rough=0.35, metal=0.7, vary=0.08)
    k.material("tiles", "#74483b", pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#54342b", color3="#855646", vary=0.26)
    k.material("sheet", "#5f6f62", rough=0.6, metal=0.2, vary=0.2)
    k.material("plaster", "#c3beb1", vary=0.14)
    k.material("plinth", "#a39d90", vary=0.14)


def front_path(d=0.0, y2=None, recess=RY, half=T):
    """Line around the front, d metres outside of the walls: outer side of a tower, tower, recess, middle and back again."""
    y2 = 2 * T + TY - T if y2 is None else y2
    r = [(MID + d, MY - d), (MID + d, recess - d), (TX - half - d, recess - d), (TX - half - d, -d), (TX + half + d, -d), (TX + half + d, y2)]
    return [(-x, y) for x, y in r[::-1]] + r


def pilaster(k, x, w, z0, z1, d=0.2, foot=0.9, cap=0.62, order="ionic", mat="blocks"):
    """Flat pilaster on a pedestal with a capital of bare stone: two scrolls with a garland below, leaves on the towers."""
    if k.lod == 2:
        with k.use("shade"):
            v.plane(k, s8.box_poly(x - w / 2, z0, x + w / 2, z1), -0.1)
        return
    a = w / 2
    with k.use("white"):
        s8.block(k, x - a * 1.18, x + a * 1.18, z0, z0 + foot, d + 0.12)
        if not k.lod:
            s8.block(k, x - a * 1.1, x + a * 1.1, z0 + foot, z0 + foot + 0.22, d + 0.07)
    with k.use(mat):
        s8.block(k, x - a, x + a, z0 + foot, z1 - cap, d)
    with k.use("ochre" if order != "plain" else "white"):
        if k.lod or order == "plain":
            s8.block(k, x - a * 1.12, x + a * 1.12, z1 - cap, z1, d + 0.08)
        elif order == "ionic":                                      # two scrolls with a garland between them
            s8.block(k, x - a, x + a, z1 - cap, z1 - cap * 0.5, d + 0.04); s8.block(k, x - a, x + a, z1 - cap * 0.5, z1 - cap * 0.16, d + 0.14)
            for s in (-1, 1):
                c, r = (x + s * a * 0.92, z1 - cap * 0.55), cap * 0.86
                s8.relief(k, v.rounded(*c, r, r, 10), d + 0.2); s8.relief(k, v.rounded(*c, r * 0.66, r * 0.66, 9).difference(v.rounded(*c, r * 0.34, r * 0.34, 7)), d + 0.27)
            v.festoon(k, x, z1 - cap * 0.5, a * 1.05, 0.2, d + 0.2, 0.15, n=5, ribbons=False)
            s8.block(k, x - a * 1.24, x + a * 1.24, z1 - cap * 0.16, z1, d + 0.24)
        else:                                                       # leaves
            with k.at(x, 0, z1 - cap):
                s8.capital(k, 0.3, cap, half=a * 0.86)


def window(k, o, w=0.22, d=0.12, impost=None, key=True):
    """Moulded frame of an arched opening, its imposts and keystone."""
    if k.lod:
        return
    p = o[0]
    x0, z0, x1, z1 = p.bounds
    m = (x0 + x1) / 2
    with k.use("white"):
        s8.relief(k, p.buffer(w, join_style="mitre").difference(p).intersection(s8.box_poly(x0 - 2, z0, x1 + 2, z1 + 2)).simplify(0.02), d)
        if impost:
            for s in (-1, 1):
                q = m + s * ((x1 - x0) / 2 + w * 0.6)
                s8.block(k, q - w * 0.85, q + w * 0.85, impost, impost + 0.18, d + 0.07)
        if key:
            s8.block(k, m - 0.13, m + 0.13, z1 - 0.05, z1 + w + 0.12, d + 0.1)


def lower(k):
    """Ground storey with joints, main storey, both in three planes; what stands on them."""
    end = STR if not k.lod else UP - 0.05                           # the string course between them is left out from level 1 on
    top = CAP + 0.05 if k.lod < 2 else C1
    # middle
    with k.at(0, MY, 0):
        door = v.seg(0, 0.35, 2.3, 3.0, 0.32, "door", 5)
        with k.use("rustic"):
            v.wall(k, 2 * MID, end - v.FOOT, [door], 0.5, -MID, v.FOOT, reveal="rose")
        big = v.arch(0, 8.0, 2.15, 4.95, "glass", 9)
        with k.use("white"):
            v.wall(k, 2 * MID, top - UP + 0.05, [big], 0.35, -MID, UP - 0.05)
        for x in (-4.65, -2.98, 2.98, 4.65):
            pilaster(k, x, 1.15, UP, CAP)
        if not k.lod:
            with k.use("white"):                                    # wide arch around the window, on two strips
                o = v.arch(0, 7.1, 3.3, 6.65, n=11)[0]
                s8.relief(k, o.buffer(0.3, join_style="mitre").difference(o).intersection(s8.box_poly(-3, 11.95, 3, 20)).simplify(0.02), 0.2)
                for s in (-1, 1):
                    s8.block(k, s * 1.86 - 0.3, s * 1.86 + 0.3, UP + 0.9, 11.75, 0.14); s8.block(k, s * 1.88 - 0.36, s * 1.88 + 0.36, 11.75, 12.05, 0.24)
                s8.relief(k, [(-0.2, 13.6), (0.2, 13.6), (0.3, 14.5), (-0.3, 14.5)], 0.32)
                s8.block(k, -1.35, 1.35, 7.75, 8.0, 0.2)
            window(k, big, 0.16, 0.1, None, False)
    # recesses
    for s in (-1, 1):
        a = MID if s > 0 else -(TX - T)
        w = TX - T - MID
        x = s * 6.95
        with k.at(0, RY, 0):
            o = v.seg(x, 1.7, 1.2, 2.45, 0.35, "glass", 5)
            with k.use("rustic"):
                v.wall(k, w, end - v.FOOT, [o], 0.35, a, v.FOOT)
            with k.use("white"):
                v.wall(k, w, top - UP + 0.05, (), x=a, z=UP - 0.05)
                if not k.lod:
                    m = a + w / 2 + s * 0.05
                    lo, hi = s8.box_poly(m - 1.45, 6.7, m + 1.45, 11.6), s8.box_poly(m - 1.45, 12.5, m + 1.45, 14.3)
                    for q in (lo, hi):
                        s8.relief(k, q.difference(q.buffer(-0.16, join_style="mitre")), 0.08)
                    s8.block(k, m - 1.65, m + 1.65, 11.75, 12.05, 0.2); s8.block(k, m - 1.65, m + 1.65, 12.05, 12.3, 0.1)
        with k.use("rustic"):                                       # sides between the planes
            for z0, z1, mat in ((v.FOOT, end, "rustic"), (UP - 0.05, top, "white")):
                with k.use(mat):
                    for xx, y0, y1 in ((s * MID, MY, RY), (s * (TX - T), 0.0, RY)):
                        p = [(xx, y0, z0), (xx, y1, z0), (xx, y1, z1), (xx, y0, z1)]
                        out = s if abs(xx) < 6 else -s
                        k.face(p if out > 0 else p[::-1])
    # towers
    for s in (-1, 1):
        c = s * TX
        blind = (s8.box_poly(c - 0.45, 3.1, c + 0.45, 4.5), "blind")
        o = v.seg(c, 7.95, 1.2, 3.55, 0.4, "glass", 5)
        with k.use("rustic"):
            v.wall(k, 2 * T, end - v.FOOT, [blind] if not k.lod else [], 0.12, c - T, v.FOOT)
        with k.use("white"):
            v.wall(k, 2 * T, top - UP + 0.05, [o], 0.35, c - T, UP - 0.05)
        for q in (-1, 1):
            pilaster(k, c + q * 1.78, 1.2, UP, CAP)
        window(k, o, 0.24, 0.12, None, False)
        if k.lod < 2:
            with k.use("white"):
                s8.hood(k, c, 12.25, 2.35, "triangle", 0.5, 0.2, 0.75)
                if not k.lod:
                    s8.block(k, c - 0.85, c + 0.85, 11.85, 12.25, 0.14)
                    s8.block(k, c - 1.1, c + 1.1, 7.65, 7.95, 0.3); s8.block(k, c - 0.85, c + 0.85, 7.2, 7.65, 0.1); s8.block(k, c - 0.3, c + 0.3, 6.85, 7.2, 0.1)
                    q = s8.box_poly(c - 0.45, 3.1, c + 0.45, 4.5)
                    s8.relief(k, q.buffer(0.16, join_style="mitre").difference(q), 0.08); s8.block(k, c - 0.7, c + 0.7, 4.66, 4.84, 0.16)
        # outer side and back of the tower
        for p, q in (((c + T, 0), (c + T, 2 * T)), ((c + T, 2 * T), (c - T, 2 * T)), ((c - T, 2 * T), (c - T, 0))):
            if (p[0] == q[0]) and abs(p[0]) < TX:
                continue
            with k.along(p, q) as L, k.use("blocks"):
                v.plane(k, s8.box_poly(0, v.FOOT, L, C1 + 0.05))
    # plinth, string course
    p = front_path(0.0)
    with k.use("plinth"):
        if k.lod < 2:
            for half in (p[:6] + [(-1.3, MY)], [(1.3, MY)] + p[6:]):       # not in front of the door
                v.course(k, half, v.FOOT, 0.8 - v.FOOT, 0.13)
    with k.use("white"):
        v.course(k, p, STR, UP - STR, 0.26)
        if not k.lod:
            k.sweep([(0, 0), (0.09, 0), (0.09, 0.2), (0, 0.24)], p, z=STR - 0.42)


def portal(k):
    """Portal of pale pink limestone, from the street photograph of 29 October 2026: two stout columns on high pedestals, pilasters behind and beside them,
    an entablature that runs round both, a low gable with a roof of green sheet metal, a door with a flat arched head, two dark plaques."""
    W, X, P, H, TOP, UPG = 4.3, 2.35, 3.8, 1.05, 5.3, 1.4          # half width; columns; outer pilasters; pedestals; top of the entablature; rise of the gable
    y0 = MY - 1.35                                                  # front of the entablature over the columns
    if k.lod == 2:
        with k.use("rose"):
            k.box(2 * W, 0.3, 5.3, 0, MY - 0.15, 0); k.box(5.9, 1.3, 1.2, 0, MY - 0.65, 4.1)
        return
    with k.use("plinth"):
        k.box(2 * X + 1.2, 1.5, 0.35 - v.FOOT, 0, MY - 0.75, v.FOOT); k.box(3.2, 0.5, 0.18 - v.FOOT, 0, MY - 1.7, v.FOOT)
    with k.use("rose"):
        with k.at(0, MY, 0):
            for s in (-1, 1):
                span = lambda a, b: sorted((s * a, s * b))
                s8.block(k, *span(1.4, W), v.FOOT, H - 0.14, 0.34); s8.block(k, *span(1.4, W), H - 0.14, H, 0.42)
                s8.block(k, *span(1.15, W), H, 4.1, 0.1)
                for x, w, d in ((P, 0.84, 0.26), (X, 0.84, 0.26), (1.33, 0.3, 0.2)):
                    s8.block(k, *span(x - w / 2, x + w / 2), H if x > 2 else 0.35, 3.72, d)
                    if x > 2:
                        s8.block(k, *span(x - w / 2 - 0.07, x + w / 2 + 0.07), 3.72, 3.84, d + 0.07); s8.block(k, *span(x - w / 2 - 0.12, x + w / 2 + 0.12), 3.94, 4.1, d + 0.12)
                s8.block(k, *span(X + 0.6, W), 4.1, 4.42, 0.3); s8.block(k, *span(X + 0.6, W), 4.42, 4.9, 0.26)
                s8.block(k, *span(X + 0.6, W + 0.08), 4.9, 5.08, 0.44); s8.block(k, *span(X + 0.6, W + 0.14), 5.08, TOP, 0.6)
            s8.block(k, -1.5, 1.5, 3.45, 3.62, 0.3); s8.block(k, -1.2, 1.2, 3.35, 4.1, 0.1)
            s8.relief(k, s8.box_poly(-1.2, 2.5, 1.2, 3.45).difference(v.seg(0, 0.35, 2.3, 3.0, 0.32, None, 5)[0]), 0.1)
        for s in (-1, 1):
            x, yc = s * X, MY - 0.88
            k.box(0.98, 0.98, H - 0.35, x, yc, 0.35); k.box(1.08, 1.08, 0.12, x, yc, H - 0.1, bottom=True)
            with k.at(x, yc, H):
                k.lathe([(0.46, 0), (0.46, 0.1), (0.4, 0.18), (0.4, 0.9), (0.34, 2.62), (0.39, 2.66), (0.39, 2.74), (0.35, 2.78), (0.47, 2.9)] if not k.lod else [(0.4, 0), (0.35, 2.9)], 14 if not k.lod else 6, crease=40)
                k.box(0.98, 0.98, 0.15, z=2.9, bottom=True)
        k.box(2 * X + 1.0, 1.35, 0.8, 0, MY - 0.675, 4.1, bottom=True)
        k.box(2 * X + 1.24, 1.47, 0.18, 0, MY - 0.735, 4.9, bottom=True); k.box(2 * X + 1.5, 1.6, 0.22, 0, MY - 0.8, 5.08, bottom=True)
        w, y0 = X + 0.75, MY - 1.6
        with k.at(0, y0 + 0.3, 0):
            v.field(k, [(-w + 0.3, TOP), (w - 0.3, TOP), (0, TOP + UPG - 0.14)], 0.0, 0.16)
        for s in (-1, 1):                                           # slanting mouldings, and their under sides
            for c, e in ((0.0, 0.0), (0.16, 0.12)):
                a = [(s * w, y0 + e, TOP - c), (0, y0 + e, TOP + UPG - c), (0, y0 + e, TOP + UPG - c - 0.17), (s * (w - 0.38), y0 + e, TOP - c)]
                k.face(a if s > 0 else a[::-1])
            a = [(s * (w - 0.38), y0, TOP), (0, y0, TOP + UPG - 0.17), (0, y0 + 0.3, TOP + UPG - 0.17), (s * (w - 0.38), y0 + 0.3, TOP)]
            k.face(a if s < 0 else a[::-1])
    with k.use("sheet"):
        for s in (-1, 1):
            a = [(s * w, y0, TOP), (s * w, MY, TOP), (0, MY, TOP + UPG), (0, y0, TOP + UPG)]
            k.face(a if s > 0 else a[::-1])
    if not k.lod:
        with k.use("marble"), k.at(0, MY, 0):
            for s in (-1, 1):
                s8.block(k, s * P - 0.3, s * P + 0.3, 1.7, 2.55, 0.3)


def entablature(k):
    """Architrave, frieze with triglyphs, main cornice with blocks."""
    p = front_path(0.0)
    with k.use("white"):
        if k.lod < 2:
            k.sweep([(0, 0), (0.2, 0), (0.2, 0.18), (0.24, 0.2), (0.24, 0.42), (0.3, 0.46), (0, 0.5)] if not k.lod else [(0, 0), (0.24, 0), (0.24, 0.5), (0, 0.5)], p, z=CAP)
            k.sweep([(0, 0), (0.16, 0), (0.16, 0.7), (0, 0.7)], p, z=CAP + 0.45)
            v.carved(k, p, 15.9, 0.2, "teeth", 0.34, body="white")
        v.crown(k, p, 15.85, C1 - 15.85, 0.95, 0.8 if not k.lod else 0.0, w=0.3)
    if not k.lod:
        for (ax, ay), (bx, by) in zip(p[:-1], p[1:]):
            if ax == bx:
                continue
            with k.along((ax, ay), (bx, by)) as L, k.use("glyph"):
                n = max(2, round(L / 1.05))
                for x in v.spread(0.05, L - 0.05, n):
                    s8.block(k, x - 0.25, x + 0.25, CAP + 0.5, 15.83, 0.25)
    with k.use("sheet"):
        k.flat([(-TX, 2 * T), (-TX, 0), (TX, 0), (TX, 2 * T)], C1 - 0.02) if k.lod < 2 else None


def attic(k):
    """Attic: middle with four pilasters, round relief in a frame, frieze of roses, gable with an urn; lower walls beside it."""
    back = 2.9
    with k.at(0, MY, 0):
        with k.use("blocks"):
            v.plane(k, s8.box_poly(-MID, C1 - 0.05, MID, A1 + (0.65 if k.lod < 2 else 1.3)))
        for x in (-4.65, -3.05, 3.05, 4.65):
            pilaster(k, x, 1.12, C1, A1 - 0.55, 0.16, 0.45, 0.28, "plain")
        with k.use("white"):
            if k.lod < 2:
                path = [(-MID, back - MY), (-MID, 0), (MID, 0), (MID, back - MY)]
                k.sweep([(0, 0), (0.18, 0), (0.18, 0.4), (0.26, 0.55), (0, 0.6)], path, z=A1 - 0.55)
            if not k.lod:
                v.carved(k, [(-MID, 0), (MID, 0)], A1 + 0.05, 0.57, "roses", 0.05)
                # frame with two small pilasters, consoles, round relief
                s8.block(k, -2.15, 2.15, 20.75, 21.05, 0.36); s8.block(k, -1.95, 1.95, 20.45, 20.75, 0.18)
                for s in (-1, 1):
                    s8.block(k, s * 1.62 - 0.22, s * 1.62 + 0.22, 18.35, 20.1, 0.16)
                    s8.block(k, s * 1.62 - 0.26, s * 1.62 + 0.26, 17.35, 17.95, 0.3)
                    with k.use("ochre"):
                        s8.block(k, s * 1.62 - 0.27, s * 1.62 + 0.27, 20.1, 20.42, 0.24)
                s8.block(k, -2.05, 2.05, 17.95, 18.3, 0.42)
                c = v.rounded(0, 19.35, 2.3, 2.3, 16)
                s8.relief(k, c.difference(c.buffer(-0.22)), 0.16); s8.relief(k, c.buffer(-0.42).difference(c.buffer(-0.55)), 0.1)
                s8.relief(k, v.rounded(0, 17.6, 1.7, 0.45, 8), 0.16)
                with k.use("louvre"):
                    v.plane(k, s8.box_poly(-0.21, 19.14, 0.21, 19.56), -0.03)
        # gable
        with k.use("white"):
            v.crown(k, [(-MID, back - MY), (-MID, 0), (MID, 0), (MID, back - MY)], A1 + 0.62, A2 - A1 - 0.62, 0.75, 0.62 if not k.lod else 0.0, w=0.24)
            w, z = MID + 0.75, A2 - 0.02
            v.field(k, [(-w + 0.3, z), (w - 0.3, z), (0, GABLE - 0.25)]) if k.lod < 2 else v.plane(k, [(-w, z + 0.3), (-MID, z + 0.3), (-MID, z - 0.1), (MID, z - 0.1), (MID, z + 0.3), (w, z + 0.3), (0, GABLE)])
            up = GABLE - z
            for s in (-1, 1):
                a = [(s * w, z), (s * w, z + 0.3), (0, GABLE), (0, GABLE - 0.36), (s * (w - 0.9), z)]
                if k.lod < 2:
                    s8.relief(k, Polygon(a).buffer(0), 0.72)
                if not k.lod:                                       # blocks under the slopes
                    for t in np.linspace(0.12, 0.92, 9):
                        x, zz = s * w * (1 - t), z + up * t - 0.42
                        s8.relief(k, [(x - 0.13, zz - s * 0.13 * up / w), (x + 0.13, zz + s * -0.13 * up / w + 0.0), (x + 0.13, zz + 0.2), (x - 0.13, zz + 0.2)], 0.45)
            if not k.lod:
                c = v.rounded(0, 23.85, 1.1, 1.5, 12)
                s8.relief(k, c.difference(c.buffer(-0.18)), 0.12)
        with k.use("sheet"):
            y0 = -0.74 if k.lod < 2 else 0.0
            for s in (-1, 1):
                a = [(s * w, y0, z + 0.3), (s * w, back - MY, z + 0.3), (0, back - MY, GABLE), (0, y0, GABLE)]
                k.face(a if s > 0 else a[::-1])
        with k.use("plaster"):                                      # back of the middle
            for s in (-1, 1):
                a = [(s * MID, 0, C1 - 0.1), (s * MID, back - MY, C1 - 0.1), (s * MID, back - MY, A2 + 0.3), (s * MID, 0, A2 + 0.3)]
                k.face(a if s > 0 else a[::-1])
            with k.at(0, back - MY, 0):
                v.plane(k, [(-w, z + 0.3), (-MID, z + 0.3), (-MID, 15.5), (MID, 15.5), (MID, z + 0.3), (w, z + 0.3), (0, GABLE)], back=True)
        if k.lod < 2:
            with k.at(0, 1.1, 0):
                with k.use("white"):
                    k.box(0.95, 0.95, 0.9, 0, 0, GABLE - 0.45)
                urn(k, 0, 0, GABLE + 0.45, 1.25)
    for s in (-1, 1):
        a, b = sorted((s * MID, s * (TX - T)))
        with k.at(0, AY, 0):
            with k.use("white"):
                v.plane(k, s8.box_poly(a, C1 - 0.1, b, A1 - 0.1))
                if not k.lod:
                    q = s8.box_poly(a + 0.45, C1 + 0.5, b - 0.45, 20.6)
                    s8.relief(k, q.difference(q.buffer(-0.16, join_style="mitre")), 0.07)
                if k.lod < 2:
                    k.box(b - a, 1.0, 0.18, (a + b) / 2, 0.4, A1 - 0.12, bottom=True)
        with k.at(0, AY + 0.8, 0), k.use("plaster"):
            v.plane(k, s8.box_poly(a, 15.5, b, A1 - 0.1), back=True)
            if k.lod == 2:
                k.flat([(a, -0.8), (b, -0.8), (b, 0), (a, 0)], A1 - 0.1)


def urn(k, x, y, z, s=1.0, flame=True):
    """Urn of zinc with a gilded flame."""
    if k.lod == 2:
        return
    with k.at(x, y, z):
        with k.use("zinc"):
            k.lathe([(0.2 * s, 0), (0.09 * s, 0.22 * s), (0.27 * s, 0.6 * s), (0.31 * s, 0.95 * s), (0.18 * s, 1.15 * s), (0.24 * s, 1.27 * s), (0.08 * s, 1.36 * s)] if not k.lod else [(0.18 * s, 0), (0.3 * s, 0.9 * s), (0.1 * s, 1.36 * s)],
                    8 if not k.lod else 5, crease=50)
            if not k.lod:
                for q in (-1, 1):
                    k.box(0.1 * s, 0.06 * s, 0.4 * s, q * 0.36 * s, 0, 0.75 * s)
        with k.use("gold"):
            k.lathe([(0.09 * s, 1.34 * s), (0.17 * s, 1.52 * s), (0.1 * s, 1.75 * s), (0, 1.95 * s)], 6 if not k.lod else 4, crease=30)


def tower(k, s, metal):
    """Upper storeys of a tower and its helmet."""
    with k.at(s * TX, TY, 0):
        for i in range(4):
            with k.at(0, 0, 0, yaw=90 * i):
                near = i != 2
                with k.at(0, -T, 0):
                    o = (s8.box_poly(-0.62, 17.45, 0.62, 20.35), "louvre")
                    with k.use("blocks"):
                        v.wall(k, 2 * T, (21.15 if k.lod < 2 else F1) - C1 + 0.05, [o] if near or k.lod == 2 else [], 0.3, -T, C1 - 0.05, reveal="white")
                    if near:
                        window(k, o, 0.26, 0.1, None, True)
                with k.at(0, -B, 0):
                    o = v.arch(0, 23.35, 1.2, 3.75, "louvre", 7)
                    with k.use("white"):
                        v.wall(k, 2 * B, (F2 + 0.35 if k.lod < 2 else F3) - F1 + 0.05, [o], 0.3, -B, F1 - 0.05)                       # up to the wall of the frieze: the moulding before the joint is left out at level 1
                        if k.lod < 2:
                            s8.block(k, -B, B, F1, 23.05, 0.1)
                    if near or k.lod:
                        for q in (-1, 1):
                            pilaster(k, q * (B - 0.5), 0.95, 23.2, F2, 0.14, 0.35, 0.5, "leaves", "white")
                    if near:
                        window(k, o, 0.24, 0.12, 25.85)
                        if not k.lod:
                            with k.use("white"):
                                q = s8.box_poly(-1.35, 28.15, 1.35, 28.95)
                                s8.relief(k, q.difference(q.buffer(-0.1, join_style="mitre")), 0.2)
                    # gable of each side
                    if k.lod < 2:
                        with k.use("white"):
                            w, z = B + 0.62, F3 - 0.03
                            v.field(k, [(-w + 0.3, z), (w - 0.3, z), (0, 30.75)], -0.1, 0.16)
                            for q in (-1, 1):
                                a = [(q * w, z), (q * w, z + 0.2), (0, 31.05), (0, 30.75), (q * (w - 0.75), z)]
                                s8.relief(k, Polygon(a).buffer(0), 0.6)
                                if not k.lod and near:
                                    for t in (0.2, 0.42, 0.64, 0.86):
                                        x, zz = q * w * (1 - t), z + 1.3 * t - 0.3
                                        s8.block(k, x - 0.09, x + 0.09, zz, zz + 0.2, 0.4)
        sq = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]
        with k.use("white"):
            v.crown(k, sq(T), 21.1, F1 - 21.1, 0.5, 0.62 if not k.lod else 0.0, True, w=0.2)
            k.flat(sq(T), F1 - 0.02)
            if k.lod < 2:
                k.sweep([(0, 0), (0.2, 0), (0.2, 0.2), (0, 0.24)], sq(B), True, 23.02)
                k.sweep([(0, 0), (0.16, 0), (0.16, 0.24), (0.24, 0.32), (0, 0.36)], sq(B), True, F2)
                k.sweep([(0.08, 0), (0.08, 1.2)], sq(B), True, F2 + 0.3)
            v.crown(k, sq(B), 29.1, F3 - 29.1, 0.62, 0.52 if not k.lod else 0.0, True, w=0.18)
        helmet(k, metal)


def helmet(k, metal):
    """Copper helmet: square base with urns, hollow shoulders, shaft with roses, cornice, spire, cross."""
    st = v.square_turn
    with k.use(metal):
        if k.lod == 2:
            st(k, [(2.2, F3 - 0.05, 0.1), (2.2, 31.6, 0.1), (1.3, 33.2, 0.25), (1.3, 38.6, 0.25), (1.55, 39.0, 0.3), (1.2, 40.1, 0.25), (0.05, 47.2, 0.02)])
        else:
            st(k, [(2.2, F3 - 0.05, 0.1), (2.2, 30.95, 0.1), (2.42, 31.05, 0.1), (2.42, 31.2, 0.1), (2.16, 31.3, 0.12), (2.16, 31.85, 0.14), (1.8, 32.1, 0.2), (1.5, 32.5, 0.26), (1.34, 33.0, 0.28), (1.28, 33.6, 0.28), (1.28, 34.15, 0.28),
                   (1.48, 34.3, 0.32), (1.48, 34.48, 0.32), (1.27, 34.75, 0.28), (1.27, 37.95, 0.28)][:: 1 if not k.lod else 2])
            st(k, [(1.27, 37.9, 0.28), (1.4, 38.5, 0.3), (1.6, 38.85, 0.34), (1.6, 39.05, 0.34), (1.29, 39.25, 0.28), (1.29, 39.95, 0.28), (1.36, 40.0, 0.3), (1.36, 40.12, 0.3), (1.17, 40.25, 0.28)] if not k.lod else
               [(1.27, 37.9, 0.28), (1.6, 38.9, 0.34), (1.29, 39.25, 0.28), (1.29, 40.2, 0.28), (1.15, 40.25, 0.28)])
            st(k, [(1.17, 40.2, 0.28), (0.24, 46.05, 0.08)])
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):       # pedestals of the urns
                k.box(0.5, 0.5, 1.3, x * 1.92, y * 1.92, 31.25)
            if not k.lod:                                           # ribs on the corners of shaft and spire
                for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k.beam((x * 1.03, y * 1.03, 40.2), (x * 0.2, y * 0.2, 46.0), 0.16, caps=False)
    if k.lod < 2:
        with k.use("zinc"):
            k.lathe([(0.3, 45.9), (0.22, 46.3), (0.12, 46.6), (0.12, 46.95), (0.24, 47.1), (0.44, 47.45), (0.24, 47.7), (0.12, 47.8), (0.12, 48.05)] if not k.lod else [(0.3, 45.9), (0.12, 46.6), (0.42, 47.4), (0.12, 48.05)], 8 if not k.lod else 5, crease=40)
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            urn(k, x * 1.92, y * 1.92, 32.5, 0.92)
    if not k.lod:
        for i in range(4):
            with k.at(0, 0, 0, yaw=90 * i):
                near = i != 2
                with k.at(0, -1.28, 0):
                    with k.use(metal):                              # corner strips, round-headed field
                        for q in (-1, 1):
                            s8.block(k, q * 0.88 - 0.12, q * 0.88 + 0.12, 34.75, 37.9, 0.1)
                        if near:
                            c = v.rounded(0, 36.2, 1.05, 1.15, 10)
                            s8.relief(k, c.buffer(0.14).simplify(0.03).difference(c), 0.16)
                    with k.use("zinc"):
                        v.carved(k, [(-0.98, 0), (0.98, 0)], 37.4, 0.5, "silver", 0.13); v.carved(k, [(-0.9, 0), (0.9, 0)], 34.82, 0.24, "beads", 0.06)
                        if near:
                            s8.relief(k, v.rounded(0, 36.2, 0.62, 0.7, 8), 0.12)
                            v.swag(k, 0, 35.45, 1.1, 0.16, 0.14, 0.16)
                            s8.relief(k, v.rounded(0, 33.15, 0.5, 0.5, 7), 0.12)
                            v.swag(k, 0, 33.3, 1.35, 0.55, 0.3, 0.2)
                with k.at(0, -1.29, 0), k.use("zinc"):
                    v.carved(k, [(-0.95, 0), (0.95, 0)], 39.36, 0.46, "beads", 0.05)
                if near:                                            # disc on the slope of the spire
                    with k.at(0, -0.84, 0), k.use("zinc"):
                        s8.relief(k, v.rounded(0, 42.3, 0.42, 0.42, 7), 0.14)
    with k.use("gold"):
        cross(k, 48.0)


def cross(k, z):
    """Ball and cross with clover ends, arms along the front."""
    with k.nocollide():
        if k.lod == 2:
            k.box(0.3, 0.26, 3.5, 0, 0, z - 0.9); k.box(1.55, 0.26, 0.3, 0, 0, z + 1.55, bottom=True)
            return
        k.sphere(0.2, 0, 0, z + 0.2, n=8 if not k.lod else 5)
        w = 0.2 if not k.lod else 0.28
        k.box(w, 0.16, 2.1, 0, 0, z + 0.35); k.box(1.4, 0.16, w, 0, 0, z + 1.675 - w / 2, bottom=True)
        if not k.lod:
            for x, q in ((-0.72, 1.675), (0.72, 1.675), (0, 2.42)):
                k.box(0.34, 0.18, 0.34, x, 0, z + q - 0.17, bottom=True)


def nave(k):
    """Nave and choir with one tiled roof."""
    y0 = 2 * T - 0.05
    ring = [(HALF, y0), *CHOIR, (-HALF, y0)]
    for i, (p, q) in enumerate(zip(ring[:-1], ring[1:])):
        with k.along(p, q) as L:
            n = 4 if L > 15 else 1
            ops = [v.seg(x, 9.0, 1.9 if n > 1 else 1.4, 3.7, 0.4, "glass", 5) for x in v.spread(0, L, n)]
            if i == len(CHOIR) // 2:
                ops = []                                            # no window behind the altar
            with k.use("plaster"):
                v.wall(k, L, EAVE - v.FOOT, ops, 0.35, 0, v.FOOT, reveal="white")
                if k.lod < 2:
                    v.course(k, [(0, 0), (L, 0)], v.FOOT, 0.8 - v.FOOT, 0.1, mat="plinth")
            if k.lod < 2:
                with k.use("white"):
                    for x in ([0.45, L - 0.45] if n == 1 else [0.6, *(L * j / n for j in range(1, n)), L - 0.6]):
                        s8.block(k, x - 0.45, x + 0.45, 0.8, EAVE - 0.9, 0.12)
                    for o in ops:
                        x0, z0, x1, _ = o[0].bounds
                        s8.block(k, x0 - 0.3, x1 + 0.3, z0 - 0.3, z0 - 0.02, 0.2)
                    v.course(k, [(0, 0), (L, 0)], 6.6, 0.35, 0.14)
    with k.use("white"):
        k.cornice(ring, 0.55, 0.7, EAVE - 0.65)
    front, end, e, o = AY + 0.85, 30.9, EAVE + 0.02, 0.6 if k.lod < 2 else 0.02
    rim = [(HALF + o, y0), *[(x * (1 + o / 10.05), 26 + (y - 26) * (1 + o / 11.5)) for x, y in CHOIR], (-HALF - o, y0)]
    with k.use("tiles"):
        a, b = (0, front, RIDGE), (0, end, RIDGE)
        k.face([(*rim[0], e), (*rim[1], e), b, (0, y0, RIDGE)]); k.face([(*rim[-2], e), (*rim[-1], e), (0, y0, RIDGE), b])
        for p, q in zip(rim[1:-2], rim[2:-1]):
            k.face([(*p, e), (*q, e), b])
        # between the towers
        x = TX - T
        zz = e + (RIDGE - e) * (1 - x / (HALF + o))
        k.face([(x, front, zz), (x, y0 + 0.02, zz), (0, y0 + 0.02, RIDGE), a]); k.face([(-x, y0 + 0.02, zz), (-x, front, zz), a, (0, y0 + 0.02, RIDGE)])


def build(k):
    materials(k)
    s8.coarse(k, 0.35)
    lower(k)
    portal(k)
    entablature(k)
    attic(k)
    tower(k, -1, "green")
    tower(k, 1, "black")
    nave(k)


if __name__ == "__main__":
    v.main("orthodox_cathedral", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Nagyboldogasszony ortodox székesegyház", "name_en": "Orthodox Cathedral of the Dormition", "year": 1801, "architect": "József Jung, Miklós Ybl"})
