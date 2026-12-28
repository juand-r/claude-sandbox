"""Mai Mano house, Nagymezo utca 20 (Rezso Nay, 1894): narrow house of a photographer with coloured tiles, a glass bay and a daylight studio.

Origin: middle of the map piece; -y looks to Nagymezo utca (north-east); z = 0 is the terrain, the pavement is level.
Measured in one photograph of 2016 with a fitted camera; the width of the map (14.0 m) gives the scale. Errors mostly 1 to 4 pixels of 960, three points 8 to 12 (the front is not quite symmetrical, the model is).
The ground floor was seen in two other photographs (2016 and 2017), its heights are good to about 0.3 m.
Guessed: everything behind the front house (courtyard with a low glass roof, back house of 15 m). The painted walls of the third floor are plain mottled plaster: the paintings are not copied.

    python landmarks/mai_mano_house.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from kit import rect
from kit.kit import preview
import shared_g7 as g7
import shared_group8 as s8
import shared_known_quarter as q

E, N, FRONT = 1477.7, 623.5, 47.2
AX, Y, HW = -0.08, -12.9, 6.98                 # axis, plane and half width of the front
BACK = 1.6                                     # the third floor stands this far behind the front
SIDE = 4.95                                    # axes of the side bays
HT = 5.65                                      # half width of the third floor, which is narrower than the house
S1, S2, TERRACE, FRIEZE, EAVE = 5.5, 11.15, 15.3, 18.15, 19.12              # strings over the ground floor and the first floor, terraces, frieze and edge of the upper cornice


def materials(k):
    k.material("stone", "#7f736c", pattern="ashlar", size=(0.95, 0.4), color2="#574c45", vary=0.08, line=0.035)
    k.material("trim", "#7d756d", vary=0.07)
    k.material("tiles", "#a3936f", pattern="diamond", size=(0.36, 0.36), color2="#b0a182", color3="#7f7257", vary=0.08)
    k.material("green", "#1f2d2a", rough=0.25, pattern="ashlar", size=(0.52, 0.3), color2="#151f1d", vary=0.12, line=0.012)
    k.material("yellow", "#8b682f", rough=0.35, vary=0.08)
    k.material("cream", "#b39a75", rough=0.4, vary=0.06)
    k.material("red", "#643d38", rough=0.4)
    k.material("blue", "#2c4459", rough=0.4)
    k.material("iron", "#33433f", rough=0.5)
    k.material("lace", "#33433f", rough=0.5, pattern="diamond", size=(0.16, 0.16), color2="#40524d", color3="#222d2a")
    k.material("bay", "#51646b", rough=0.08, kind="window", lit=0.7)
    k.material("glass", "#28323a", rough=0.1, kind="window", pattern="panes", size=(0.68, 1.75), color2="#30423e", line=0.08, lit=0.4)
    k.material("shop", "#20272a", rough=0.1, kind="window", pattern="panes", size=(1.25, 2.6), color2="#46201a", line=0.09, lit=0.8)
    k.material("door", "#23292a", rough=0.4, pattern="lattice", size=(0.2, 0.2), color2="#101414", line=0.05)
    k.material("fresco", "#8c8271", vary=0.22)
    k.material("sheet", "#6d7c89", rough=0.45, metal=0.3, pattern="seams", size=(0.55, 2.5), vary=0.05, line=0.02)
    k.material("studio", "#3d505c", rough=0.1, kind="window", pattern="panes", size=(0.55, 0.75), color2="#6a7a83", line=0.06, lit=0.6)
    k.material("statue", "#4b4541", vary=0.05)
    k.material("dark", "#151515", rough=0.8)
    k.material("yard", "#a89c88", vary=0.08)
    k.material("roof", "#7d5a49", pattern="tiles", size=(0.3, 0.35), color2="#6b4b3c", vary=0.1)


def arch(cx, foot, crown, half, n):
    return Polygon(q.arch_line(cx, foot, crown - half, half, n))


def low_arch(cx, foot, spring, crown, half, n):
    """Opening with a flat curved head."""
    return Polygon(q.arch_line(cx, foot, spring, half, n, crown - spring))


def ring(k, outer, inner, d, y=0):
    s8.relief(k, outer.difference(inner), d, y) if k.lod == 0 else g7.plane(k, outer.difference(inner), -d - y)


def ground(k):
    n = 10 if k.lod == 0 else 5
    door = arch(0, -1.6, 3.65, 0.88, n)
    shops = [low_arch(s * SIDE, -1.6, 3.3, 4.2, 1.35, n) for s in (-1, 1)]
    with k.use("green"):
        k.wall(1, 1, [(p, "open") for p in (door, *shops)], 0.55, outline=s8.box_poly(-HW, -1.5, HW, 6.15), reveal="cream")
    with k.at(0, 0.55):
        with k.use("dark"):
            k.face([(-1, 0.02, 0.05), (1, 0.02, 0.05), (1, 0.02, 3.7), (-1, 0.02, 3.7)])
        with k.use("door"):
            g7.plane(k, arch(0, 0.05, 3.65, 0.88, n), 0.0)
        with k.use("shop"):
            for s in (-1, 1):
                g7.plane(k, low_arch(s * SIDE, 0.05, 3.3, 4.2, 1.35, n), 0.0)
        if k.lod == 0:
            with k.use("iron"):
                k.box(1.76, 0.12, 0.16, 0, -0.05, 2.62, bottom=True)
                k.box(0.12, 0.1, 2.6, 0, -0.04, 0.05)
    with k.use("trim"):                                                # step and stone foot
        for x, w in ((-SIDE, 1.35), (0, 0.88), (SIDE, 1.35)):
            k.flat([(x - w, 0.0), (x + w, 0.0), (x + w, 0.55), (x - w, 0.55)], 0.06)
            k.face([(x - w, 0.0, -1.5), (x + w, 0.0, -1.5), (x + w, 0.0, 0.06), (x - w, 0.0, 0.06)])
        with q.keep(k):
            for a, b in ((-HW, -SIDE - 1.4), (-SIDE + 1.4, -1.4), (1.4, SIDE - 1.4), (SIDE + 1.4, HW)):
                s8.block(k, a, b, -1.5, 0.85, 0.12)
    with k.use("cream"):
        ring(k, arch(0, 2.75, 4.05, 1.28, n), arch(0, 0, 3.65, 0.88, n), 0.12)
        for s in (-1, 1):
            k.lathe([(0.19, 0.85), (0.19, 1.0), (0.145, 1.05), (0.14, 2.35), (0.17, 2.4), (0.15, 2.5), (0.2, 2.75)] if k.lod == 0 else [(0.16, 0.85), (0.16, 2.75)], 10 if k.lod == 0 else 4, s * 1.1, -0.14)
            s8.block(k, s * 1.1 - 0.24, s * 1.1 + 0.24, 2.62, 2.8, 0.36)
        with q.keep(k):
            k.box(2 * HW, 0.3, 0.32, 0, -0.1, S1 - 0.32, bottom=True)
    with k.use("trim"), q.keep(k):
        for s in (-1, 1):
            k.box(0.4, 0.4, 0.85, s * 1.1, -0.14, 0.0)
    with k.use("yellow"):                                              # frames of glazed ceramic
        for s in (-1, 1):
            c = s * SIDE
            ring(k, low_arch(c, 0.9, 3.35, 4.45, 1.6, n), low_arch(c, 0.8, 3.3, 4.2, 1.35, n), 0.12)
            for x in (c - 1.95, c + 1.95):
                s8.block(k, x - 0.09, x + 0.09, 0.9, S1 - 0.34, 0.1)
            s8.block(k, c - 1.95, c + 1.95, S1 - 0.5, S1 - 0.34, 0.1)
            if k.lod == 0:
                s8.relief(k, Polygon([(c - 0.5, 4.4), (c + 0.5, 4.4), (c + 0.22, 4.62), (c + 0.12, 4.98), (c - 0.12, 4.98), (c - 0.22, 4.62)]), 0.2)
                q.swag(k, c - 1.7, c - 0.5, 4.95, 0.3, 0.12, 0.12)
                q.swag(k, c + 0.5, c + 1.7, 4.95, 0.3, 0.12, 0.12)
        for x in (-2.35, 2.35, -1.5, 1.5):
            s8.block(k, x - 0.07, x + 0.07, 0.9, S1 - 0.34, 0.09)
        if k.lod == 0:
            q.oval(k, 0, 4.45, 0.2, 0.3, 0.26, 8)
            for s in (-1, 1):
                a, b = sorted((s * 0.25, s * 1.35))
                q.swag(k, a, b, 4.9, 0.32, 0.13, 0.13)
    k.lamp(0, -0.5, 4.3, 5)


def first(k):
    """Rusticated first floor with three windows and the balcony."""
    side = [rect(s * SIDE + (0.03 if s < 0 else -0.03), 7.43, 1.38, 2.62) for s in (-1, 1)]
    with k.use("green"), q.keep(k):
        k.face([(-HW, -0.04, 10.42), (HW, -0.04, 10.42), (HW, -0.04, 10.86), (-HW, -0.04, 10.86)])
    with k.use("trim"), q.keep(k):
        s8.block(k, -HW, HW, 6.15, 6.5, 0.2)
        s8.block(k, -HW, HW, 10.86, S2, 0.22)
    with k.use("stone"):
        k.wall(1, 1, [*side, rect(0, 6.62, 1.64, 3.43)], 0.3, outline=s8.box_poly(-HW, 6.15, HW, S2), glass="glass", reveal="trim")
    with k.use("trim"):
        for c, h in ((-SIDE, 0.7), (0, 0.83), (SIDE, 0.7)):
            for s in (-1, 1):
                x = c + s * (h + 0.2)
                s8.block(k, x - 0.17, x + 0.17, 6.7, 10.12, 0.14)
                if k.lod == 0:
                    s8.block(k, x - 0.22, x + 0.22, 9.75, 10.12, 0.2)
                    q.oval(k, x, 9.2, 0.1, 0.35, 0.22, 6)
            s8.block(k, c - h - 0.45, c + h + 0.45, 10.12, 10.42, 0.22)
        for s in (-1, 1):
            c = s * SIDE
            s8.block(k, c - 0.72, c + 0.72, 7.3, 7.43, 0.16)
            s8.block(k, c - 0.72, c + 0.72, 6.66, 6.8, 0.14)
            if k.lod == 0:
                for i in range(6):
                    k.lathe([(0.05, 6.8), (0.085, 6.95), (0.045, 7.2), (0.07, 7.3)], 5, c - 0.55 + 0.22 * i, -0.05)
        # balcony
        with q.keep(k):
            k.box(6.2, 1.15, 0.24, 0, -0.57, 6.4, bottom=True)
            if k.lod:
                k.box(5.3, 0.14, 0.78, 0, -1.04, 6.64)
            else:
                k.box(5.3, 0.24, 0.12, 0, -1.02, 6.64)
                k.box(5.3, 0.28, 0.13, 0, -1.02, 7.31, bottom=True)
                for i in range(20):
                    k.box(0.12, 0.12, 0.55, -2.5 + 5.0 * i / 19, -1.02, 6.76)
            for x in (-2.85, 2.85):
                k.box(0.42, 0.42, 0.86, x, -0.92, 6.64)
            k.box(0.14, 0.75, 0.74, -2.95, -0.42, 6.64)
            k.box(0.14, 0.75, 0.74, 2.95, -0.42, 6.64)
            for x in (-2.35, -0.95, 0.95, 2.35):
                k.box(0.26, 0.85, 0.32, x, -0.42, 6.08, bottom=True)
                k.box(0.24, 0.45, 0.4, x, -0.22, 5.7, bottom=True)


def figure(k, x, y, z, h):
    """Standing figure of bronze colour on a plinth, without likeness."""
    with k.use("trim"):
        k.box(0.62, 0.4, 0.28, x, y, z)
    with k.use("statue"):
        z += 0.28
        n = 7 if k.lod == 0 else 4
        k.lathe([(0.24, z), (0.17, z + 0.3 * h), (0.2, z + 0.5 * h), (0.15, z + 0.6 * h), (0.22, z + 0.78 * h), (0.07, z + 0.85 * h)], n, x, y)
        k.lathe([(0.0, z + 0.83 * h), (0.1, z + 0.91 * h), (0.0, z + h)], n, x, y)
        if k.lod == 0:
            k.tube([(x - 0.2, y, z + 0.76 * h), (x - 0.34, y - 0.12, z + 0.62 * h), (x - 0.2, y - 0.2, z + 0.52 * h)], 0.05, 5)
            k.tube([(x + 0.2, y, z + 0.76 * h), (x + 0.33, y - 0.05, z + 0.88 * h), (x + 0.16, y - 0.1, z + 1.0 * h)], 0.05, 5)
            k.lathe([(0.16, z), (0.12, z + 0.3 * h), (0.0, z + 0.46 * h)], 6, x + 0.3, y - 0.04)


def side_bay(k, s):
    """Second floor beside the glass bay: niche with a figure in a small temple front of coloured ceramic."""
    n = 10 if k.lod == 0 else 5
    c = s * SIDE
    a, b = sorted((s * HW, s * 3.0))
    niche = arch(c, 11.3, 13.42, 0.68, n)
    with k.use("tiles"):
        k.wall(1, 1, [(niche, "open")], 0.42, outline=s8.box_poly(a, S2, b, TERRACE - 0.3), reveal="yellow")
    with k.at(0, 0.42), k.use("yellow"):
        g7.plane(k, niche, 0.0)
    if k.lod == 0:                                                     # shell of the niche
        with k.use("cream"), k.at(0, 0.38):
            for t in np.linspace(12, 168, 11):
                t = math.radians(t)
                u, v = (math.cos(t), math.sin(t)), (-math.sin(t) * 0.035, math.cos(t) * 0.035)
                o = (c, 12.74)
                k.face([(o[0] + 0.3 * u[0] - v[0], 0, o[1] + 0.3 * u[1] - v[1]), (o[0] + 0.64 * u[0] - 1.6 * v[0], 0, o[1] + 0.64 * u[1] - 1.6 * v[1]), (o[0] + 0.64 * u[0] + 1.6 * v[0], 0, o[1] + 0.64 * u[1] + 1.6 * v[1]), (o[0] + 0.3 * u[0] + v[0], 0, o[1] + 0.3 * u[1] + v[1])])
    figure(k, c, 0.1, 11.2, 1.75)
    with k.use("trim"):
        for x0, x1 in (sorted((s * HW, s * (HW - 0.62))), sorted((s * 3.0, s * 3.45))):                                  # corner stones
            m = 7
            for i in range(m) if k.lod == 0 else (0,):
                h = (TERRACE - 0.3 - S2) / (m if k.lod == 0 else 1)
                s8.block(k, x0, x1, S2 + h * i + (0.03 if k.lod == 0 else 0), S2 + h * (i + 1), 0.1)
        ring(k, arch(c, 11.3, 13.55, 0.8, n), niche, 0.08)
        with q.keep(k):
            s8.block(k, c - 1.25, c + 1.25, S2, 11.42, 0.36)
            s8.block(k, c - 1.12, c + 1.12, 13.42, 13.55, 0.3)
            s8.block(k, c - 1.3, c + 1.3, 13.92, 14.06, 0.42)
        for t in (-1, 1):                                              # broken gable
            p = Polygon([(c + t * 1.42, 14.06), (c + t * 1.42, 14.18), (c + t * 0.42, 14.72), (c + t * 0.42, 14.5), (c + t * 1.1, 14.06)])
            s8.relief(k, p, 0.4)
            s8.block(k, c + t * 0.92 - 0.2, c + t * 0.92 + 0.2, 13.55, 13.92, 0.32)
        if k.lod == 0:
            s8.dentils(k, [(c - 1.3, 0.0), (c + 1.3, 0.0)], 0.2, 0.1, 0.36, 0.1, 13.82)
    with k.use("blue"):
        s8.block(k, c - 0.72, c + 0.72, 13.55, 13.92, 0.2)
    with k.use("yellow"):
        s8.relief(k, Polygon([(c - 0.26, 14.08), (c + 0.26, 14.08), (c + 0.32, 14.5), (c + 0.16, 14.85), (c, 14.95), (c - 0.16, 14.85), (c - 0.32, 14.5)]), 0.46)
        for t in (-1, 1):
            x = c + t * 0.92
            if k.lod == 0:
                k.lathe([(0.2, 11.42), (0.2, 11.52), (0.15, 11.6), (0.16, 12.0)], 9, x, -0.18)
                k.lathe([(0.13, 13.02), (0.15, 13.1), (0.14, 13.2), (0.21, 13.4)], 9, x, -0.18)
            s8.block(k, x - 0.2, x + 0.2, 13.34, 13.42, 0.4)
    with k.use("red"):
        for t in (-1, 1):
            k.lathe([(0.145, 11.6 if k.lod else 12.0), (0.125, 13.05 if k.lod == 0 else 13.35)], 9 if k.lod == 0 else 5, c + t * 0.92, -0.18)
    # cornice and terrace with balustrade
    path = [(a, 0.0), (b, 0.0), (b, BACK)] if s < 0 else [(a, BACK), (a, 0.0), (b, 0.0)]
    with q.keep(k):
        with k.use("trim"):
            k.sweep([(0.0, TERRACE - 0.34), (0.12, TERRACE - 0.3), (0.16, TERRACE - 0.14), (0.36, TERRACE - 0.08), (0.38, TERRACE), (-0.3, TERRACE + 0.02)] if k.lod == 0 else [(0.0, TERRACE - 0.34), (0.36, TERRACE - 0.08), (0.38, TERRACE), (-0.3, TERRACE + 0.02)], path)
            k.flat([(a, 0), (b, 0), (b, BACK), (a, BACK)], TERRACE + 0.02)
            for x in (a + 0.3, b - 0.3):
                k.box(0.62, 0.56, 1.0, x, 0.02, TERRACE)
                if k.lod == 0:
                    k.lathe([(0.27, TERRACE + 1.0), (0.24, TERRACE + 1.12), (0.0, TERRACE + 1.22)], 8, x, 0.02)
            for z, h in ((TERRACE, 0.14), (TERRACE + 0.84, 0.14)):
                k.box(b - a - 1.2, 0.3, h, (a + b) / 2, -0.02, z, bottom=True)
                k.box(0.3, BACK - 0.3, h, (b - 0.2 if s < 0 else a + 0.2), BACK / 2 + 0.15, z, bottom=True)
            if k.lod == 0:
                for i in range(11):
                    x = a + 0.75 + (b - a - 1.5) * i / 10
                    k.lathe([(0.055, TERRACE + 0.14), (0.1, TERRACE + 0.32), (0.05, TERRACE + 0.6), (0.085, TERRACE + 0.84)], 5, x, -0.02)
                for i in range(4):
                    k.box(0.12, 0.12, 0.7, (b - 0.2 if s < 0 else a + 0.2), 0.5 + 0.3 * i, TERRACE + 0.14)


def glass_bay(k):
    """Bay of green cast iron with three large panes."""
    d, h = 0.85, 2.88
    z0, z1, z2, z3 = 10.86, 11.5, 13.55, 14.05
    ring_ = [(-h, 0.0), (-h, -d), (h, -d), (h, 0.0)]
    with k.use("trim"), q.keep(k):
        k.face([(-3.0, 0.02, S2), (3.0, 0.02, S2), (3.0, 0.02, z3), (-3.0, 0.02, z3)])                                   # wall behind the bay
        for p, o in (((-3.0, 0.0), (-3.0, BACK)), ((3.0, BACK), (3.0, 0.0))):                                            # inner sides of the terraces
            with k.along(p, o) as L:
                k.wall(L, TERRACE - 0.3 - S2, (), 0, 0, S2)
        k.box(2 * h + 0.3, d + 0.12, 0.2, 0, -d / 2 - 0.05, z0 - 0.2, bottom=True)
        for x in (-2.6, -0.95, 0.95, 2.6):
            k.box(0.26, 0.95, 0.4, x, -0.5, z0 - 0.6, bottom=True)
            k.box(0.24, 0.45, 0.35, x, -0.22, z0 - 0.95, bottom=True)
    for i, (p, o) in enumerate(zip(ring_[:-1], ring_[1:])):
        with k.along(p, o) as L:
            with k.use("lace"):
                k.face([(0, 0, z0), (L, 0, z0), (L, 0, z1), (0, 0, z1)])
            with k.use("bay"):
                y = 0.08 if k.lod == 0 else 0.0
                k.face([(0, y, z1), (L, y, z1), (L, y, z2), (0, y, z2)])
            m = 3 if i == 1 else 1
            with k.use("iron"):
                w = L / m
                if k.lod < 2:
                    r = 0.42 if m == 3 else 0.25
                    for j in range(m):
                        x0, x1 = w * j + 0.12, w * (j + 1) - 0.12
                        head = Polygon([(x0, z1 + 0.06), (x1, z1 + 0.06), *[(x1 - r + r * math.cos(t), z2 - 0.12 - r + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 4 if k.lod == 0 else 2)],
                                        *[(x0 + r + r * math.cos(t), z2 - 0.12 - r + r * math.sin(t)) for t in np.linspace(math.pi / 2, math.pi, 4 if k.lod == 0 else 2)]])
                        g7.plane(k, s8.box_poly(w * j, z1, w * (j + 1), z2).difference(head), -0.02)
                with q.keep(k):
                    s8.block(k, 0, L, z1 - 0.06, z1 + 0.06, 0.1)
                    s8.block(k, 0, L, z0, z0 + 0.1, 0.08)
    with k.use("iron"):
        for x in (-h, -h / 3, h / 3, h):                               # twisted columns
            k.lathe([(0.14, z0), (0.14, z1), (0.09, z1 + 0.05), (0.12, 12.1), (0.085, 12.25), (0.12, 12.8), (0.085, 12.95), (0.15, z2)] if k.lod == 0 else [(0.12, z0), (0.12, z2)], 7 if k.lod == 0 else 4, x, -d - 0.03)
        with q.keep(k):
            k.sweep([(0.0, z2), (0.12, z2 + 0.06), (0.12, z2 + 0.2), (0.24, z2 + 0.34), (0.26, z3)] if k.lod == 0 else [(0.0, z2), (0.26, z3)], ring_)
            k.flat([(-h - 0.26, -d - 0.26), (h + 0.26, -d - 0.26), (h + 0.26, BACK), (-h - 0.26, BACK)], z3)
        if k.lod == 0:
            for i in range(9):
                k.lathe([(0.07, z3), (0.05, z3 + 0.1), (0.09, z3 + 0.17), (0.0, z3 + 0.3)], 5, -h + 2 * h * i / 8, -d - 0.15)


def third(k):
    """Third floor behind the terraces: three arched windows between painted walls, coloured frieze, cornice."""
    n = 10 if k.lod == 0 else 5
    k_ops = [arch(x, 14.75, 16.8, 0.5, n) for x in (-1.38, 0.0, 1.38)]
    with k.use("fresco"):
        k.wall(1, 1, [(p, "window") for p in k_ops], 0.25, outline=s8.box_poly(-HT, S2, HT, EAVE - 0.1), glass="glass", reveal="iron")
    with k.use("cream"):
        for x, p in zip((-1.38, 0.0, 1.38), k_ops):
            ring(k, arch(x, 16.2, 17.0, 0.68, n), p, 0.08)
    with k.use("trim"):
        for s in (-1, 1):
            a, b = sorted((s * 2.62, s * 3.2))
            for i in range(6) if k.lod == 0 else (0,):
                h = (FRIEZE - TERRACE - 0.08) / (6 if k.lod == 0 else 1)
                s8.block(k, a, b, TERRACE + h * i + (0.03 if k.lod == 0 else 0), TERRACE + h * (i + 1), 0.12)
    w = HT
    path = [(-w, 1.5), (-w, 0.0), (w, 0.0), (w, 1.5)]
    with q.keep(k):
        with k.use("blue"):
            k.face([(-w, -0.06, FRIEZE + 0.1), (w, -0.06, FRIEZE + 0.1), (w, -0.06, 18.8), (-w, -0.06, 18.8)])
        with k.use("trim"):
            s8.block(k, -w, w, FRIEZE - 0.08, FRIEZE + 0.12, 0.14)
            k.sweep([(0.05, 18.72), (0.14, 18.77), (0.14, 18.88), (0.46, 18.93), (0.5, 19.0), (0.58, 19.03), (0.6, EAVE - 0.03)] if k.lod == 0 else [(0.05, 18.72), (0.14, 18.88), (0.52, 18.96), (0.6, EAVE - 0.03)], path, caps=True)
        with k.use("sheet"):
            k.sweep([(0.6, EAVE - 0.03), (0.64, EAVE), (-0.3, EAVE + 0.25)], path)
    if k.lod == 0:
        with k.use("trim"):
            for x in (-5.5, -5.05, -3.2, -2.7, -0.75, 0.75, 2.7, 3.2, 5.05, 5.5):
                s8.block(k, x - 0.1, x + 0.1, FRIEZE + 0.1, 18.8, 0.2)
            s8.dentils(k, [(-w, 0.0), (w, 0.0)], 0.2, 0.1, 0.24, 0.1, 18.8)
        with k.use("cream"):
            for a, b in ((-4.95, -4.15), (-4.1, -3.3), (-2.55, -1.75), (-1.7, -0.9), (-0.6, 0.6), (0.9, 1.7), (1.75, 2.55), (3.3, 4.1), (4.15, 4.95)):
                q.swag(k, a, b, 18.7, 0.22, 0.09, 0.1)


def roofs(k):
    """Two steep pavilion roofs with stone dormers, glass roof of the studio between them."""
    e = EAVE + 0.15
    for s in (-1, 1):
        a, b = sorted((s * 5.6, s * 2.3))
        c, d = sorted((s * 5.5, s * 3.15))
        lo = [(a, -0.05, e), (b, -0.05, e), (b, 4.2, e), (a, 4.2, e)]
        hi = [(c, 0.75, 22.6), (d, 0.75, 22.6), (d, 3.4, 22.6), (c, 3.4, 22.6)]
        with k.use("sheet"):
            for i in range(4):
                j = (i + 1) % 4
                k.face([lo[i], lo[j], hi[j], hi[i]])
            k.flat([p[:2] for p in hi], 22.6)
            with q.keep(k):
                k.box(d - c + 0.3, 2.95, 0.22, (c + d) / 2, 2.07, 22.6, bottom=True)
        x = s * 4.45
        n = 8 if k.lod == 0 else 4
        with k.use("trim"):
            if k.lod == 2:
                k.face([(x - 1.0, -0.1, e), (x + 1.0, -0.1, e), (x + 0.95, -0.1, 21.4), (x, -0.1, 22.1), (x - 0.95, -0.1, 21.4)])
            else:
                hole = arch(x, e + 0.05, 21.0, 0.37, n)
                body = shapely.union_all([s8.box_poly(x - 0.85, e, x + 0.85, 21.35), arch(x, 21.3, 22.05, 0.72, n)])
                with k.at(0, -0.1):
                    k.wall(1, 1, [(hole, "window")], 0.2, outline=body, glass="glass")
                    s8.block(k, x - 1.02, x + 1.02, 21.25, 21.42, 0.14)
                    ring(k, arch(x, 21.3, 22.12, 0.8, n), arch(x, 21.2, 21.95, 0.6, n), 0.12)
                    if k.lod == 0:
                        q.oval(k, x, 21.62, 0.2, 0.22, 0.2, 7)
                        for t in (-1, 1):
                            s8.block(k, x + t * 0.68 - 0.13, x + t * 0.68 + 0.13, e, 21.25, 0.12)
                            q.oval(k, x + t * 1.42, e + 0.22, 0.24, 0.2, 0.16, 8)
                            k.lathe([(0.1, e + 0.4), (0.06, e + 0.55), (0.1, e + 0.7), (0.0, e + 0.95)], 5, x + t * 1.5, 0.05)
                        for t in (-1, 1):
                            wing = Polygon([(x + t * 0.85, e), (x + t * 1.6, e), (x + t * 1.3, e + 0.3), (x + t * 1.02, e + 0.75), (x + t * 0.95, e + 1.2), (x + t * 0.85, e + 1.3)])
                            s8.relief(k, wing, 0.05)
                for t in (-1, 1):                                      # sides and roof of the dormer
                    f = [(x + t * 0.85, -0.1, e), (x + t * 0.85, 0.8, e), (x + t * 0.85, 0.8, 21.4), (x + t * 0.85, -0.1, 21.4)]
                    k.face(f if t > 0 else f[::-1])
        if k.lod < 2:
            with k.use("sheet"):
                k.face([(x - 0.85, -0.1, 21.4), (x + 0.85, -0.1, 21.4), (x + 0.85, 0.8, 21.4), (x - 0.85, 0.8, 21.4)])
    with k.use("studio"):
        k.face([(-2.25, 0.15, e + 0.1), (2.25, 0.15, e + 0.1), (2.25, 1.9, 21.1), (-2.25, 1.9, 21.1)])
    with k.use("sheet"):
        k.face([(-3.2, -0.05, e), (3.2, -0.05, e), (3.2, 2.0, 21.1), (-3.2, 2.0, 21.1)])
        k.flat([(-HT, 2.0), (HT, 2.0), (HT, 9.6), (-HT, 9.6)], 21.12)
        for x0, x1, y0, y1 in ((HT, HT, 2.0, 9.6), (HT, -HT, 9.6, 9.6), (-HT, -HT, 9.6, 2.0)):
            k.face([(x0, y0, EAVE - 0.1), (x1, y1, EAVE - 0.1), (x1, y1, 21.12), (x0, y0, 21.12)])


def far(k):
    """Front for the far level."""
    box = lambda x0, x1, z0, z1, y=0.0: k.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)])
    with k.use("green"):
        box(-HW, HW, -1.5, 6.15)
    with k.use("stone"):
        box(-HW, HW, 6.15, S2)
    with k.use("tiles"):
        box(-HW, -3.0, S2, TERRACE)
        box(3.0, HW, S2, TERRACE)
    with k.use("yellow"):
        for s in (-1, 1):
            box(s * SIDE - 1.65, s * SIDE + 1.65, 0.3, 4.5, -0.06)
            box(s * SIDE - 1.1, s * SIDE + 1.1, 11.4, 13.4, -0.06)
    q.panes(k, [(-SIDE, 0.1, 2.7, 4.0), (SIDE, 0.1, 2.7, 4.0)], -0.13, "shop")
    q.panes(k, [(0, 0.1, 1.76, 3.4)], -0.08, "dark")
    q.panes(k, [(-SIDE, 7.43, 1.38, 2.62), (0, 6.62, 1.64, 3.43), (SIDE, 7.43, 1.38, 2.62)], -0.08)
    with k.use("statue"):
        for s in (-1, 1):
            box(s * SIDE - 0.4, s * SIDE + 0.4, 11.4, 13.2, -0.13)
    with k.use("trim"), q.keep(k):
        for s in (-1, 1):
            s8.block(k, s * SIDE - 1.35, s * SIDE + 1.35, 13.5, 14.3, 0.4)
            a, b = sorted((s * HW, s * 3.0))
            box(a, b, TERRACE - 0.3, TERRACE + 0.98, -0.3)
            k.flat([(a, -0.3), (b, -0.3), (b, BACK), (a, BACK)], TERRACE)
        s8.block(k, -HW, HW, 6.15, 6.5, 0.2)
        k.box(6.2, 1.15, 1.0, 0, -0.57, 6.4, bottom=True)
        s8.block(k, -HW, HW, 10.86, S2, 0.22)


def behind(k):
    """Side walls, courtyard with a low glass roof, back house."""
    x0, x1 = AX - HW, AX + HW
    yf, y1, y2, yb = Y, -1.7, 3.0, 12.95
    with k.use("yard"):
        for (p, o, z) in (((x1, yf), (x1, y1), TERRACE), ((x1, y1), (x0, y1), TERRACE), ((x0, y1), (x0, yf), TERRACE), ((x1, y1), (x1, y2), 6.0), ((x0, y2), (x0, y1), 6.0),
                          ((x1, y2), (x1, yb), 15.0), ((x1, yb), (x0, yb), 15.0), ((x0, yb), (x0, y2), 15.0), ((x0, y2), (x1, y2), 15.0)):
            with k.along(p, o) as L:
                k.wall(L, z + 1.5, (), 0, 0, -1.5)
                if k.lod == 0 and abs(p[1] - o[1]) < 0.1:
                    q.panes(k, [(L * (i + 0.5) / 4, z0, 1.1, 2.0) for i in range(4) for z0 in (6.9, 11.0)], -0.05)
        w = HT - 0.02
        for p, o in (((AX + w, yf + BACK), (AX + w, y1)), ((AX + w, y1), (AX - w, y1)), ((AX - w, y1), (AX - w, yf + BACK))):
            with k.along(p, o) as L:
                k.wall(L, EAVE - TERRACE, (), 0, 0, TERRACE)
    with k.use("sheet"):
        for a, b in ((x0, AX - w), (AX + w, x1)):
            k.flat([(a, yf + BACK), (b, yf + BACK), (b, y1), (a, y1)], TERRACE)
    with k.use("studio"):
        k.flat([(x0, y1), (x1, y1), (x1, y2), (x0, y2)], 4.6)
    m = (y2 + yb) / 2
    with k.use("roof"):
        k.face([(x0, y2 - 0.3, 15.0), (x1, y2 - 0.3, 15.0), (x1, m, 17.6), (x0, m, 17.6)])
        k.face([(x1, yb + 0.3, 15.0), (x0, yb + 0.3, 15.0), (x0, m, 17.6), (x1, m, 17.6)])
    with k.use("yard"):
        k.face([(x1, y2, 15.0), (x1, yb, 15.0), (x1, m, 17.6)])
        k.face([(x0, yb, 15.0), (x0, y2, 15.0), (x0, m, 17.6)])
        if k.lod < 2:
            for x, y in ((-5.2, -4.5), (5.2, -4.5)):
                k.box(1.4, 0.8, 1.6, x, y, 21.1)


def build(k):
    materials(k)
    with k.at(AX, Y):
        if k.lod == 2:
            far(k)
        else:
            ground(k)
            first(k)
            for s in (-1, 1):
                side_bay(k, s)
        glass_bay(k)
        with k.at(0, BACK):
            third(k)
            roofs(k)
    behind(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("mai_mano_house", build, e=E, n=N, front=FRONT, replaces=["w25291053"], rays=(48, 28, 20),
                  info={"name": "Mai Manó Ház", "name_en": "Mai Manó House", "year": 1894, "architect": "Rezső Nay"})
