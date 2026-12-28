"""Drechsler palace, Andrassy ut 25, opposite the Opera (Odon Lechner and Gyula Partos, 1886; restored and opened as a hotel in 2023).

Origin: middle of the map piece; -y looks to Andrassy ut (north-west) and the Opera; z = 0 is the terrain, the pavement is level all round (0.1 m).
Measured in one photograph of the whole front (2025, from the terrace of the Opera) with a fitted camera: the map gives the four corners of the two planes of the front, so scale and heights are absolute;
errors 1 to 4 pixels of 960. Checked against the street photograph of 2023.
Guessed: the fronts in Hajos utca, Dalszinhaz utca and Paulay Ede utca (same storeys, windows and strings as the front, order of the windows free), the yards, the depth of the roofs.

    python landmarks/drechsler_palace.py [preview picture.png]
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

E, N, FRONT = 1439.1, 453.0, 315.0
AX, YM, YW = -1.45, -23.7, -17.0               # axis of the front; planes of the middle part and of the wings
WM, WW = 17.0, 30.9                            # half widths of the middle part and of the whole front
A0, A1, B0, B1, C0, C1 = 10.45, 13.1, 15.35, 17.65, 19.95, 22.1            # sill and crown of the windows on the three brick storeys
BASE, S1, S3, FRIEZE, EAVE = 8.98, 10.3, 19.5, 22.9, 24.4                  # lower edge of the stone band, foot of the brick wall, upper string, frieze, edge of the cornice
ARCHES = ((-13.0, 2.12), (-6.1, 2.12), (0.05, 2.05), (6.2, 2.12), (12.95, 2.12))
SPRING = 5.2                                   # of the arches of the porch
RIDGE, INSET = 30.6, 5.2                       # slate roof of the ranges: height of the upper edge, its distance from the wall


def materials(k):
    k.material("brick", "#bca67e", pattern="brick", size=(0.26, 0.075), color2="#cfbf9d", vary=0.12)
    k.material("stone", "#bdb5a7", vary=0.06)
    k.material("ashlar", "#b9b1a3", pattern="ashlar", size=(1.1, 0.42), color2="#a29a8c", vary=0.05, line=0.006)
    k.material("rustic", "#b5ad9f", pattern="ashlar", size=(2.4, 0.42), color2="#7f776b", vary=0.05, line=0.03)
    k.material("carved", "#b8b0a2", pattern="diamond", size=(0.2, 0.2), color2="#b0a89a", color3="#a0988b", vary=0.05)
    k.material("glass", "#2a343f", rough=0.1, kind="window", pattern="panes", size=(0.6, 1.75), color2="#2b221e", line=0.07, lit=0.4)
    k.material("shop", "#1f2529", rough=0.1, kind="window", pattern="panes", size=(1.25, 2.9), color2="#2a211c", line=0.08, lit=0.8)
    k.material("slate", "#4b515b", pattern="scales", size=(0.36, 0.28), color2="#3e444e", vary=0.1)
    k.material("sheet", "#7d8186", rough=0.5, metal=0.3)
    k.material("metal", "#8f9396", rough=0.5, metal=0.2, pattern="seams", size=(0.6, 3.0), vary=0.05, line=0.02)
    k.material("zinc", "#a29b8a", rough=0.6, vary=0.06)
    k.material("lace", "#a29b8a", rough=0.6, pattern="lattice", size=(0.45, 0.45), line=0.12)
    k.material("inside", "#b1a896", vary=0.06)
    k.material("floor", "#7e6a5c", pattern="paving", size=(0.6, 0.6), color2="#5f4f45", vary=0.08, line=0.008)
    k.material("dark", "#1c1a19", rough=0.9)
    k.material("yard", "#bcb39c", vary=0.08)
    k.material("iron", "#26282a", rough=0.5, metal=0.3)
    k.material("lantern", "#ffdc9c", kind="light", lit=0.8)


# ---- one range of windows ---------------------------------------------------------------------------------------------------------------------

KINDS = {"single": [(0.0, 1.28)], "pair": [(-0.84, 1.18), (0.84, 1.18)], "twin": [(-0.57, 0.68), (0.57, 0.68)], "triple": [(-1.3, 0.68), (0.0, 1.1), (1.3, 0.68)], "one": [(0.0, 1.06)]}
TOP = {"single": "twin", "pair": "triple"}


def surround(k, x, kind, z0, z1, wide, d, rich=True, rope=True):
    """Wall of white stone with one or more arched windows, with a raised frame, small columns and a sill. Returns its outline for q.plain_wall."""
    n = 5 if k.lod == 0 and rich else 3
    parts, holes, panes = [], [], []
    for o, w in KINDS[kind]:
        r = w / 2
        parts.append(Polygon(q.arch_line(x + o, z0 - 0.02, z1 - r, r + wide, n)))
        holes.append(Polygon(q.arch_line(x + o, z0 - 1, z1 - r, r, n)))
        panes.append((Polygon(q.arch_line(x + o, z0, z1 - r, r, n)), "window"))
    outer = shapely.union_all(parts)
    half = max(abs(o) + w / 2 for o, w in KINDS[kind]) + wide
    raised = outer.union(s8.box_poly(x - half - 0.1, z0 - 0.2, x + half + 0.1, z0))
    with k.use("stone"):
        k.wall(1, 1, panes, 0.32, outline=q.around(raised, 0.02), glass="glass", reveal="stone")
        if k.lod == 0 and rich:
            s8.relief(k, outer.difference(shapely.union_all(holes)), d)
        if k.lod == 0 and rich:
            s8.strip(k, 2 * half + 0.2, x, z0 - 0.2, 0.2, 0.24)
        elif k.lod == 0:
            s8.block(k, x - half - 0.1, x + half + 0.1, z0 - 0.2, z0, 0.2)
        if k.lod == 0 and rich and rope:
            for o, w in KINDS[kind]:                                   # rope along the arch, columns at the jambs
                r = w / 2
                q.moulding(k, q.arch_line(x + o, z1 - r - 0.05, z1 - r, r + wide - 0.05, 6), [(-0.05, d), (-0.03, d + 0.07), (0.05, d)])
                for s in (-1, 1):
                    s8.block(k, x + o + s * (r + 0.1) - 0.07, x + o + s * (r + 0.1) + 0.07, z0, z1 - r - 0.05, d + 0.07)
                    if z0 < B0:
                        s8.block(k, x + o + s * (r + 0.1) - 0.11, x + o + s * (r + 0.1) + 0.11, z1 - r - 0.2, z1 - r, d + 0.1)
    return raised


def storeys(k, x0, x1, items, lesenes, skip=None, rich=True):
    """Brick wall with its three rows of windows from x0 to x1 between the stone band and the frieze, with white strips. skip: shape that stays open (the loggia). Wall frame."""
    n = 5 if k.lod == 0 and rich else 3
    items = [(i[0], i[1], i[2] if len(i) > 2 else TOP[i[1]]) for i in items]
    wall = s8.box_poly(x0, S1, x1, FRIEZE + 0.2)
    wall = wall.difference(skip) if skip is not None else wall
    if k.lod == 2 or k.lod == 1 and not rich:                          # plain faces before the wall
        with k.use("brick"):
            k.wall(1, 1, (), outline=wall)
        for x, kind, top in items:
            for what, z0, z1 in ((kind, A0, A1), (kind, B0, B1), (top, C0, C1)):
                if not what:
                    continue
                w = max(abs(o) + v / 2 for o, v in KINDS[what])
                if rich or k.lod == 1:
                    top_line = [(x + w + 0.3, -0.07, z1 - 0.2), (x + w * 0.6, -0.07, z1 + 0.3), (x - w * 0.6, -0.07, z1 + 0.3), (x - w - 0.3, -0.07, z1 - 0.2)]
                    with k.use("stone"):
                        k.face([(x - w - 0.3, -0.07, z0 - 0.2), (x + w + 0.3, -0.07, z0 - 0.2), *(top_line if k.lod == 1 else [(x + w + 0.2, -0.07, z1 + 0.2), (x - w - 0.2, -0.07, z1 + 0.2)])])
                q.panes(k, [(x, z0, 2 * w - 0.1, z1 - z0 - 0.15)] if k.lod == 2 else [(x + o, z0, v, z1 - z0 - 0.1) for o, v in KINDS[what]], -0.14)
    else:
        frames = []
        for x, kind, top in items:
            if kind:
                frames += [surround(k, x, kind, A0, A1, 0.3, 0.07, rich), surround(k, x, kind, B0, B1, 0.3, 0.07, rich)]
            frames.append(surround(k, x, top, C0, C1, 0.24, 0.07, rich, rope=False))
        bands = [s8.box_poly(x0, S3 - 0.08, x1, S3 + 0.28), s8.box_poly(x0, FRIEZE - 0.05, x1, FRIEZE + 0.2), *(s8.box_poly(a, S1, b, FRIEZE) for a, b in lesenes)]
        bands += [] if skip is None else [skip.buffer(0.3, join_style=2)]
        q.plain_wall(k, wall, frames + bands, "brick", [q.around(f, 0.02) for f in frames])
    with k.use("carved"):
        for a, b in lesenes:
            for z0, z1 in ((S1, S3 - 0.05), (S3 + 0.25, FRIEZE)):
                if k.lod == 2 and not rich:
                    continue
                if k.lod:
                    k.face([(a, -0.1, z0), (b, -0.1, z0), (b, -0.1, z1), (a, -0.1, z1)])
                else:
                    s8.block(k, a, b, z0, z1, 0.12)
            if k.lod == 0 and rich:                                    # studs and a hanging ornament
                m = (a + b) / 2
                q.oval(k, m, 21.3, 0.16, 0.85, 0.2, 6)


def strings(k, path, teeth=()):
    """Level mouldings along a line of walls: stone band under the brick storeys, upper string, frieze with brackets, cornice."""
    with q.keep(k):
        if k.lod == 2:
            with k.use("stone"):
                k.sweep([(0.05, BASE), (0.25, 9.3), (0.08, S1)], path)
                k.sweep([(0.03, FRIEZE - 0.3), (0.9, EAVE - 0.1)], path)
            with k.use("sheet"):
                k.sweep([(0.9, EAVE - 0.1), (0.95, EAVE), (-0.5, EAVE + 0.35)], path)
            return
        with k.use("stone"):
            k.sweep([(0.0, BASE), (0.1, BASE + 0.05), (0.22, BASE + 0.25), (0.22, BASE + 0.36), (0.09, BASE + 0.4), (0.09, 9.75), (0.22, 9.85), (0.26, 10.05), (0.1, 10.15), (0.0, S1)] if k.lod == 0 else
                    [(0.0, BASE), (0.2, BASE + 0.25), (0.09, BASE + 0.4), (0.09, 9.75), (0.24, 9.95), (0.0, S1)], path)
            k.sweep([(0.0, S3 - 0.08), (0.12, S3 - 0.02), (0.2, S3 + 0.12), (0.2, S3 + 0.2), (0.0, S3 + 0.28)] if k.lod == 0 else [(0.0, S3 - 0.05), (0.2, S3 + 0.15), (0.0, S3 + 0.28)], path)
            k.sweep([(0.0, FRIEZE - 0.05), (0.08, FRIEZE), (0.08, FRIEZE + 0.62), (0.2, FRIEZE + 0.7), (0.3, FRIEZE + 0.95), (0.62, FRIEZE + 1.02), (0.75, FRIEZE + 1.2), (0.8, FRIEZE + 1.32)] if k.lod == 0 else
                    [(0.0, FRIEZE - 0.05), (0.08, FRIEZE), (0.08, FRIEZE + 0.6), (0.3, FRIEZE + 0.95), (0.8, FRIEZE + 1.32)], path)
            if k.lod == 0:
                s8.dentils(k, teeth, 0.62, 0.24, 0.22, 0.34, FRIEZE + 0.36)
        with k.use("sheet"):
            k.sweep([(0.8, FRIEZE + 1.32), (0.88, EAVE - 0.08), (0.9, EAVE), (-0.5, EAVE + 0.35)], path)


# ---- front: middle part --------------------------------------------------------------------------------------------------------------------------

LOGGIA = Polygon(q.arch_line(0, S1, 16.75, 1.62, 12))


def middle(k):
    n = 12 if k.lod == 0 else 7 if k.lod == 1 else 4
    items = [(-13.1, "single"), (-6.02, "pair"), (0.05, None, "triple"), (6.02, "pair"), (13.1, "single")]
    lesenes = [(-WM, -15.75), (-10.55, -9.2), (-3.0, -1.9), (1.9, 3.0), (9.2, 10.55), (15.75, WM)]
    arch = lambda x, r, w=0.0, foot=-1.6: Polygon(q.arch_line(x, foot, SPRING, r + w, n))
    with k.at(AX, YM):
        storeys(k, -WM, WM, items, lesenes, LOGGIA if k.lod < 2 else None)
        holes = [arch(x, r) for x, r in ARCHES]
        front = s8.box_poly(-WM, -1.5, WM, S1)
        if k.lod < 2:
            rings = [arch(x, r, 0.36) for x, r in ARCHES]
            with k.use("stone"):
                for p, o in zip(holes, rings):
                    k.wall(1, 1, [(p, "open")], 1.1, outline=q.around(o, 0.02).intersection(front), reveal="stone")
            front = front.difference(q.around(shapely.union_all(rings)))
        with k.use("ashlar"):
            for p in getattr(front, "geoms", [front]):
                g7.plane(k, p, 0.0)
        if k.lod == 2:
            with k.use("dark"):
                for p in holes:
                    g7.plane(k, p, -0.06)
            for s in (-1, 1):
                q.panes(k, [(0, 10.45, 1.6, 3.0), (0, 14.9, 2.6, 3.0)], -0.08) if s > 0 else None
            with k.use("stone"):
                k.face([(-2.85, -1.0, 9.8), (2.85, -1.0, 9.8), (2.85, -1.0, 10.8), (-2.85, -1.0, 10.8)])
                k.face([(-2.85, 0, 8.6), (2.85, 0, 8.6), (2.85, -1.0, 9.8), (-2.85, -1.0, 9.8)])
            return
        with k.use("rustic"):                                          # piers with joints
            for a, b in ((-WM, -15.2), (-10.8, -8.3), (-3.9, -2.08), (2.18, 4.0), (8.4, 10.75), (15.15, WM)):
                s8.block(k, a - 0.02, b + 0.02, -1.5, SPRING - 0.25, 0.14)
        with k.use("stone"):
            for a, b in ((-WM, -15.2), (-10.8, -8.3), (-3.9, -2.08), (2.18, 4.0), (8.4, 10.75), (15.15, WM)):
                with q.keep(k):
                    s8.block(k, a - 0.1, b + 0.1, SPRING - 0.3, SPRING + 0.02, 0.26)
                    s8.block(k, a - 0.1, b + 0.1, -1.5, 0.55, 0.26)
            for x, r in ARCHES:
                s8.relief(k, arch(x, r, 0.36, SPRING).difference(arch(x, r)), 0.09)
                if k.lod == 0:
                    q.ribbed_arch(k, x, SPRING, r + 0.06, r + 0.24, 0.14, 13, 0, 180, 0.6)
                    q.moulding(k, q.arch_line(x, SPRING - 0.05, SPRING, r + 0.38, 12), [(-0.06, 0.0), (-0.05, 0.13), (0.05, 0.13), (0.06, 0.0)])
            if k.lod == 0:
                for x in (-9.55, 9.55, -16.1, 16.1):                   # figures under canopies on the wide piers
                    k.box(0.5, 0.45, 0.2, x, -0.3, 5.95, bottom=True)
                    k.lathe([(0.17, 6.15), (0.2, 6.6), (0.17, 6.95), (0.08, 7.08), (0.11, 7.2), (0.0, 7.34)], 7, x, -0.3)
                    k.box(0.52, 0.5, 0.16, x, -0.28, 7.5, bottom=True)
                    k.lathe([(0.26, 7.66), (0.0, 8.3)], 4, x, -0.28, crease=5)
                for x in (-13.0, 12.95):
                    q.cartouche(k, x, 8.25, 0.5, 0.42, 0.14)
        hall(k, n)
        loggia(k, n)
        for x, kind in ((i[0], i[1]) for i in items if i[1]):          # carved panels of the band under the windows
            with k.use("carved"):
                if k.lod == 0:
                    for o, w in KINDS[kind]:
                        s8.block(k, x + o - 0.58, x + o + 0.58, 9.46, 9.74, 0.16)


def hall(k, n):
    """Porch behind the arches: ceiling, floor, back wall with arched windows, lanterns."""
    y1, z1 = 6.6, 7.85
    with k.use("inside"):
        k.flat(s8.box_poly(-WM + 0.2, 1.05, WM - 0.2, y1), z1, up=False)
        with k.at(0, 1.1):                                             # inner side of the front wall
            p = s8.box_poly(-WM + 0.2, 0.1, WM - 0.2, z1).difference(shapely.union_all([Polygon(q.arch_line(x, -1.6, SPRING, r, n)) for x, r in ARCHES]))
            g7.plane(k, p, 0.0, back=True)
        with k.at(0, y1):
            ops = [(Polygon(q.arch_line(x, 0.1, 4.3, 1.5, n - 3)), "window") for x, r in ARCHES]
            k.wall(1, 1, ops, 0.3, outline=s8.box_poly(-WM + 0.2, 0.1, WM - 0.2, z1), glass="shop")
            if k.lod == 0:
                for x in (-9.55, -3.0, 3.1, 9.55):
                    s8.block(k, x - 0.3, x + 0.3, 0.1, 5.4, 0.2)
        for s in (-1, 1):                                              # side arches of the porch
            with k.along(*(((s * (WM - 0.2), 1.1), (s * (WM - 0.2), y1))[::-s])) as L:
                c = 3.7 if s > 0 else 1.8                              # open to the side street, see wings()
                k.wall(1, 1, [(Polygon(q.arch_line(c, 0.0, SPRING, 2.0, n - 2)), "open")], 0.0, outline=s8.box_poly(0, 0.14, L, z1))
    with k.use("floor"):
        k.flat(s8.box_poly(-WM + 0.2, -0.1, WM - 0.2, y1), 0.14)
        k.face([(-WM, -0.1, -1.5), (WM, -0.1, -1.5), (WM, -0.1, 0.14), (-WM, -0.1, 0.14)])
    for i, (x, r) in enumerate(ARCHES):
        s8.lantern_hanging(k, x, 1.9, 7.8, 1.6, 0.8, "iron", "lantern", 8.0 if i % 2 == 0 else 5.0)


def baluster_row(k, x0, x1, y, z, h, step=0.34):
    """Balustrade between two points of a level line: base, posts, rail."""
    w = x1 - x0
    with q.keep(k):
        if k.lod == 2:
            return k.face([(x0, y, z), (x1, y, z), (x1, y, z + h), (x0, y, z + h)])
        if k.lod:
            return k.box(w, 0.2, h, (x0 + x1) / 2, y, z)
        k.box(w, 0.3, 0.12, (x0 + x1) / 2, y, z, bottom=True)
        k.box(w, 0.34, 0.14, (x0 + x1) / 2, y, z + h - 0.14, bottom=True)
        n = max(1, round(w / step))
        for i in range(n):
            k.box(0.13, 0.13, h - 0.26, x0 + w * (i + 0.5) / n, y, z + 0.12)


def loggia(k, n):
    """Two loggias above each other under one arch, with the balcony on brackets."""
    deep = 1.5
    with k.use("stone"):
        k.wall(1, 1, [(LOGGIA, "open")], deep, outline=LOGGIA.buffer(0.01))
        with k.at(0, deep):
            ops = [(Polygon(q.arch_line(0, S1, 12.2, 0.66, n - 4)), "window"), *((Polygon(q.arch_line(s * 0.78, 14.9, 16.7, 0.55, n - 5)), "window") for s in (-1, 1))]
            k.wall(1, 1, ops, 0.12, outline=LOGGIA, glass="glass")
        p = s8.box_poly(-1.62, 12.4, 1.62, 14.6).difference(Polygon(q.arch_line(0, 10.0, 12.55, 1.38, n)))
        with k.at(0, 0.1):
            k.plate(p, 0.3)
        k.box(3.2, deep - 0.1, 0.4, 0, 0.1 + (deep - 0.1) / 2, 14.2, bottom=True)
        baluster_row(k, -1.6, 1.6, 0.16, 14.6, 0.72)
        s8.relief(k, Polygon(q.arch_line(0, 15.4, 16.75, 2.02, n)).difference(Polygon(q.arch_line(0, 15.0, 16.75, 1.62, n))), 0.12)
        if k.lod == 0:
            q.ribbed_arch(k, 0, 16.75, 1.68, 1.9, 0.18, 21, 0, 180, 0.6)
            for s in (-1, 1):
                k.lathe([(0.12, S1), (0.1, S1 + 0.3), (0.1, 15.1), (0.17, 15.35)], 7, s * 1.78, -0.12)
            k.lathe([(0.09, 14.6), (0.08, 16.4), (0.16, 16.65)], 6, 0, 0.2)
            q.oval(k, 0, 18.95, 0.18, 0.26, 0.24, 7)
        # balcony
        front = -1.25
        path = [(-2.9, 0.0), (-2.9, -0.7), (-2.35, front), (2.35, front), (2.9, -0.7), (2.9, 0.0)]
        k.flat(path, 9.98)
        for a, b in zip(path[:-1], path[1:]):
            c = lambda p: (p[0] * 0.86, p[1] * 0.62)
            k.face([(*c(a), 9.2), (*c(b), 9.2), (*b, 9.72), (*a, 9.72)])
            k.face([(*a, 9.72), (*b, 9.72), (*b, 9.98), (*a, 9.98)])
            with k.along(a, b) as L:
                baluster_row(k, 0, L, 0.17, 9.98, 0.78, 0.26)
        k.flat([(x * 0.86, y * 0.62) for x, y in path], 9.2, up=False)
        with q.keep(k):
            for x in (-1.95, -0.95, 0.95, 1.95):                       # brackets
                k.box(0.26, 0.8, 0.55, x, -0.4, 8.7, bottom=True)
                k.box(0.22, 0.4, 0.6, x, -0.2, 8.15, bottom=True)


def aedicule(k, x, top, w, h1):
    """Small gabled house with a window on the balustrade, with scrolls and a pointed top."""
    z = EAVE + 0.15
    with k.use("stone"), q.keep(k):
        if k.lod == 2:
            k.face([(x - w, 0.0, z), (x + w, 0.0, z), (x + w * 0.9, 0.0, h1), (x + w * 0.3, 0.0, top), (x - w * 0.3, 0.0, top), (x - w * 0.9, 0.0, h1)])
            return
        k.box(2 * w, 0.7, h1 - z, x, 0.35, z)
        k.box(2 * w + 0.3, 0.9, 0.18, x, 0.35, h1 - 0.1, bottom=True)
        k.lathe([(0.0, h1 + 0.08), (w * 1.0, h1 + 0.08), (w * 0.85, h1 + 0.45), (w * 0.4, h1 + 0.95), (w * 0.34, top - 0.9), (w * 0.42, top - 0.8), (0.05, top - 0.3), (0.0, top)], 8 if k.lod == 0 else 4, x, 0.35, crease=40)
        if k.lod == 0:
            for s in (-1, 1):
                s8.block(k, x + s * (w - 0.12) - 0.1, x + s * (w - 0.12) + 0.1, z + 1.4, h1 - 0.1, 0.14)
                k.lathe([(0.12, h1 + 0.08), (0.12, h1 + 0.5), (0.0, h1 + 1.0)], 4, x + s * w, 0.3, crease=5)
                with k.at(0, 0.45):
                    k.plate(Polygon([(x + s * w, 26.0), (x + s * (w + 0.75), 26.0), (x + s * (w + 0.6), 26.4), (x + s * (w + 0.2), 26.6), (x + s * w, 27.2)]).buffer(0), 0.25)
    with k.use("glass"):
        k.face([(x - 0.42, -0.03, 26.1), (x + 0.42, -0.03, 26.1), (x + 0.42, -0.03, 27.3), (x + 0.2, -0.03, 27.5), (x - 0.2, -0.03, 27.5), (x - 0.42, -0.03, 27.3)])


def pinnacle(k, x, y=0.3, top=27.5, w=0.85):
    """Post of the balustrade with small spikes."""
    z = EAVE + 0.1
    with k.use("stone"), q.keep(k):
        if k.lod == 2:
            if 0.5 < w < 1:
                k.lathe([(w * 0.9, z), (0.0, top)], 4, x, y, crease=5, a0=45, a1=405)
            return
        k.box(w, 0.7, top - 1.1 - z, x, y, z)
        if k.lod < 2:
            k.box(w + 0.16, 0.86, 0.14, x, y, top - 1.15, bottom=True)
        k.lathe([(0.0, top - 1.0), (w * 0.62, top - 1.0), (w * 0.4, top - 0.55), (0.0, top)], 4, x, y, crease=5, a0=45, a1=405)
        if k.lod == 0:
            for s in (-1, 1):
                k.lathe([(0.11, top - 1.0), (0.0, top - 0.35)], 4, x + s * (w / 2 - 0.02), y - 0.3, crease=5)
            q.oval(k, x, 25.4, 0.24, 0.3, 0.12, 7, y - 0.35)


def attic(k):
    """Balustrade, posts and small houses over the middle part."""
    z, h = EAVE + 0.12, 1.5
    with k.at(AX, YM + 0.1):
        posts = [-16.2, -9.8, -2.5, 2.5, 9.8, 16.2]
        for x in posts:
            pinnacle(k, x)
        aedicule(k, -13.1, 30.1, 0.85, 28.0)
        aedicule(k, 13.1, 30.0, 0.85, 28.0)
        aedicule(k, 0.0, 31.2, 0.95, 28.3)
        with k.use("stone"):
            for a, b in ((-15.8, -13.95), (-12.25, -10.2), (-9.4, -2.9), (-2.1, -0.95), (0.95, 2.1), (2.9, 9.4), (10.2, 12.25), (13.95, 15.8)):
                baluster_row(k, a, b, 0.3, z, h, 0.48)
    for s in (-1, 1):                                                  # along the sides of the middle part
        p, o = (AX + s * (WM - 0.1), YM + 0.4), (AX + s * (WM - 0.1), YW - 0.6)
        with k.along(*((p, o) if s > 0 else (o, p))) as L, k.use("stone"):
            baluster_row(k, 0.2, L, 0.3, z, h, 0.48)
    for s in (-1, 1):                                                  # small gables over the wings
        with k.at(AX + s * 26.9, YW + 0.1):
            pinnacle(k, 0, 0.3, 27.9, 1.1)
            for o in (-1.75, 1.75):
                pinnacle(k, o, 0.3, 26.7, 0.35)
            with k.use("stone"), k.at(0, 0.45):
                half = [(2.3, z - 0.1), (2.3, z + 0.9), (1.75, z + 1.0), (1.6, z + 1.5), (1.05, z + 1.6), (0.9, z + 2.2), (0.0, z + 2.3)]
                gable = Polygon(half + [(-x, y) for x, y in half[-2::-1]])
                holes = [s8.box_poly(s1 * 1.05 - 0.33, z + 0.3, s1 * 1.05 + 0.33, z + 1.0) for s1 in (-1, 1)]
                k.plate(gable.difference(shapely.union_all(holes)) if k.lod == 0 else gable, 0.25)


# ---- wings, sides, back -----------------------------------------------------------------------------------------------------------------------------

def ground(k, L, places, ovals=(), small=(), z1=S1, rich=True):
    """Stone ground floor with a mezzanine: wide arched shop windows, oval and small windows. Wall frame from 0 to L."""
    n = 9 if k.lod == 0 and rich else 5 if k.lod == 0 else 4
    if k.lod == 2:
        with k.use("ashlar"):
            k.face([(0, 0, -1.5), (L, 0, -1.5), (L, 0, z1), (0, 0, z1)])
        q.panes(k, [*((x, 0.2, 3.2, 4.2) for x in places), *((x, 6.6, 1.15, 1.5) for x in (*small, *ovals))], -0.07, "shop")
        return
    front = s8.box_poly(0, -1.5, L, z1)
    rings = [Polygon(q.arch_line(x, -1.6, 3.2, 2.02, n)) for x in places]
    with k.use("stone"):
        for x, o in zip(places, rings):
            k.wall(1, 1, [(Polygon(q.arch_line(x, -1.6, 3.2, 1.75, n)), "window")], 0.4, outline=q.around(o, 0.02).intersection(front), glass="shop", reveal="stone")
    front = front.difference(q.around(shapely.union_all(rings)))
    ops = [(Polygon([(x + 0.85 * math.cos(a), 7.45 + 0.66 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11 if k.lod == 0 else 7)[:-1]]), "window") for x in ovals]
    ops += [rect(x, 6.6, 1.15, 1.5) for x in small]
    with k.use("ashlar"):
        k.wall(1, 1, ops, 0.4, outline=max(getattr(front, "geoms", [front]), key=lambda p: p.area), glass="shop", reveal="stone")
    with k.use("stone"):
        for x in places:
            s8.relief(k, Polygon(q.arch_line(x, 0.6, 3.2, 2.02, n)).difference(Polygon(q.arch_line(x, -1.6, 3.2, 1.75, n))), 0.08 if k.lod == 0 else 0.11)
        if k.lod == 0 and rich:
            for x in small:
                s8.relief(k, s8.box_poly(x - 0.8, 6.35, x + 0.8, 8.35).difference(s8.box_poly(x - 0.575, 6.6, x + 0.575, 8.1)), 0.07)
            for x in ovals:
                q.oval_ring(k, x, 7.45, 0.85, 0.66, 0.2, 0.08, 10)
        with q.keep(k):
            edges = sorted([0.0, L, *(x - 2.02 for x in places), *(x + 2.02 for x in places)])
            for a, b in zip(edges[::2], edges[1::2]):
                if b - a > 0.2:
                    s8.block(k, a, b, -1.5, 0.6, 0.12)


def small_balcony(k, x, z, w, d):
    with k.use("stone"), q.keep(k):
        k.box(2 * w, d, 0.24, x, -d / 2, z - 0.24, bottom=True)
        for s in (-1, 1):
            k.box(0.24, d * 0.7, 0.5, x + s * w * 0.6, -d * 0.35, z - 0.74, bottom=True)
            with k.along((x + s * (w - 0.1), -d), (x + s * (w - 0.1), 0)) if s > 0 else k.along((x - w + 0.1, 0), (x - w + 0.1, -d)) as L:
                baluster_row(k, 0, L, 0.1, z, 0.85, 0.27)
        baluster_row(k, x - w, x + w, -d + 0.1, z, 0.85, 0.27)


def wings(k):
    for s in (-1, 1):
        with k.at(AX, YW):
            a, b = sorted((s * WM, s * WW))
            storeys(k, a, b, [(s * 27.2, "single", "one"), (s * 20.4, "pair")], [tuple(sorted((s * WW, s * 30.05))), tuple(sorted((s * 25.1, s * 24.3)))])
            with k.at(a):
                ground(k, b - a, [s * 27.2 - a, s * 20.6 - a], [s * 20.3 - a], [s * 27.2 - a])
            if k.lod < 2:
                small_balcony(k, s * 27.2, A0 - 0.35, 2.05, 1.0)
                small_balcony(k, s * 27.2, B0 - 0.1, 1.05, 0.7)
        # return between the wing and the middle part
        p, o = (AX + s * WM, YM), (AX + s * WM, YW)
        with k.along(*((p, o) if s > 0 else (o, p))) as L:
            storeys(k, 0, L, [(L / 2, "single")], [(0, 1.1), (L - 1.1, L)] if k.lod < 2 else [], rich=False)
            n = 10 if k.lod == 0 else 5
            arch = Polygon(q.arch_line(L / 2 + (0.45 if s < 0 else -0.45), -1.6, SPRING, 2.0, n))
            with k.use("ashlar"):
                k.wall(1, 1, [(arch, "open")] if k.lod < 2 else (), 0.25, outline=s8.box_poly(0, -1.5, L, S1), reveal="stone")
            if k.lod == 2:
                with k.use("dark"):
                    k.face([(L / 2 - 1.9, -0.06, 0), (L / 2 + 1.9, -0.06, 0), (L / 2 + 1.9, -0.06, 6.7), (L / 2 - 1.9, -0.06, 6.7)])
            else:
                with k.use("stone"):
                    c = arch.centroid.x
                    s8.relief(k, Polygon(q.arch_line(c, SPRING, SPRING, 2.36, n)).difference(Polygon(q.arch_line(c, SPRING - 1, SPRING, 2.0, n))), 0.1)


CORNERS = [(29.45, -17.0), (32.46, 23.57), (-29.67, 22.25), (-32.35, -17.0)]


def other_sides(k):
    """Hajos utca, Paulay Ede utca, Dalszinhaz utca: same storeys as the front, simpler."""
    for i, axes in ((0, 6), (1, 8), (2, 6)):
        a, b = CORNERS[i], CORNERS[i + 1]
        with k.along(a, b) as L:
            step = (L - 7.6) / (axes - 1)
            xs = [3.8 + step * j for j in range(axes)]
            items = [(x, "single" if j in (0, axes - 1) else "pair") for j, x in enumerate(xs)]
            storeys(k, 0, L, items, [(0, 0.95), (3.8 + step / 2 - 0.4, 3.8 + step / 2 + 0.4), (L - 3.8 - step / 2 - 0.4, L - 3.8 - step / 2 + 0.4), (L - 0.95, L)], rich=False)
            ground(k, L, xs, xs[1:-1:2], [xs[0], *xs[2:-1:2], xs[-1]], rich=False)
    path = [(AX - WM, YW), CORNERS[3], CORNERS[2], CORNERS[1], CORNERS[0], (AX + WM, YW), (AX + WM, YM), (AX - WM, YM), (AX - WM, YW)][::-1]
    strings(k, path, [CORNERS[3], (AX - WM, YW), (AX - WM, YM), (AX + WM, YM), (AX + WM, YW), CORNERS[0]])


# ---- roofs -------------------------------------------------------------------------------------------------------------------------------------------

def pyramid(k, x, y, a0, z0, a1, z1, mat="slate"):
    """Steep four-sided roof with a flat top."""
    c = lambda a, z: [(x - a, y - a, z), (x + a, y - a, z), (x + a, y + a, z), (x - a, y + a, z)]
    lo, hi = c(a0, z0), c(a1, z1)
    with k.use(mat):
        for i in range(4):
            j = (i + 1) % 4
            k.face([lo[i], lo[j], hi[j], hi[i]])


def turret(k, s):
    """Steep roof over a corner of the middle part with an open lantern of sheet metal."""
    x, y = AX + s * 13.35, -20.05
    pyramid(k, x, y, 3.55, EAVE + 0.2, 0.9, 32.4)
    with q.keep(k), k.at(x, y):
        with k.use("zinc"):
            if k.lod == 2:
                k.lathe([(1.25, 32.35), (1.0, 33.5), (1.1, 36.1), (0.0, 37.7)], 4, a0=45, a1=405, crease=5)
                return
            k.box(2.3, 2.3, 0.3, 0, 0, 32.35, bottom=True)
            for i in range(4):
                with k.at(0, 0, 0, yaw=90 * i):
                    if k.lod == 0:
                        for o in np.linspace(-1.0, 1.0, 7):
                            k.box(0.1, 0.1, 0.75, o, -1.03, 32.65)
                    else:
                        with k.use("lace"):
                            k.face([(-1.05, -1.05, 32.65), (1.05, -1.05, 32.65), (1.05, -1.05, 33.4), (-1.05, -1.05, 33.4)])
                    k.box(2.2, 0.14, 0.1, 0, -1.03, 33.4, bottom=True)
                    with k.at(-0.72, -0.72):
                        k.wall(1.44, 3.55, [(Polygon(q.arch_line(0.72, 33.3, 34.7, 0.42, 6 if k.lod == 0 else 3)), "door")], 0.22, 0, 32.65, door="dark")
                    k.lathe([(0.09, 36.2), (0.0, 36.9)], 4, -0.78, -0.78, crease=5)
            k.box(1.75, 1.75, 0.22, 0, 0, 36.05, bottom=True)
            k.lathe([(0.0, 36.27), (0.95, 36.27), (0.62, 36.75), (0.2, 37.15), (0.06, 37.3), (0.05, 37.9), (0.0, 38.0)], 8 if k.lod == 0 else 4, crease=35)


def finials(k, x, y, a, z, h):
    """Railing and spikes on the flat top of a steep roof."""
    with k.use("zinc"), q.keep(k):
        if k.lod < 2:
            k.box(2 * a + 0.2, 2 * a + 0.2, 0.25, x, y, z - 0.05, bottom=True)
            for u in (-1, 1):
                for v in (-1, 1):
                    k.lathe([(0.07, z + 0.2), (0.05, z + 0.6), (0.1, z + 0.75), (0.0, z + 1.2)], 4, x + u * a, y + v * a, crease=5)
        k.lathe([(0.12, z + 0.2), (0.06, z + h * 0.6), (0.0, z + h)] if k.lod < 2 else [(0.5, z), (0.0, z + h)], 4, x, y, crease=5)


def roof_window(k, x, z, y0, slope, round_=False):
    """Dormer of sheet metal on a steep roof that begins at y0 (height EAVE) and leans back by `slope` metres for each metre of height."""
    y = y0 + (z - EAVE) * slope
    with k.use("zinc"), q.keep(k):
        if round_:
            k.box(1.0, 0.5, 1.0, x, y + 0.2, z, bottom=True)
        else:
            k.box(1.1, 0.8, 1.7, x, y + 0.2, z, bottom=True)
            k.lathe([(0.0, z + 1.7), (0.72, z + 1.7), (0.0, z + 2.9)], 4, x, y + 0.2, a0=45, a1=405, crease=5)
    with k.use("dark"):
        h = 0.32
        k.face([(x + h * math.cos(a), y - (0.06 if round_ else 0.21), z + (0.5 if round_ else 0.95) + h * (1 if round_ else 1.5) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]])


def roofs(k):
    e, r = EAVE + 0.3, RIDGE
    (a, b, c, d) = CORNERS
    inner = Polygon([*CORNERS]).buffer(-INSET, join_style=2)
    ring = list(inner.exterior.coords)[:-1]
    near = lambda p: min(ring, key=lambda t: math.dist(p, t))
    ia, ib, ic, id_ = (near(p) for p in (a, b, c, d))
    with k.use("slate"):
        for p, o, u, v in ((a, b, ib, ia), (b, c, ic, ib), (c, d, id_, ic)):
            k.face([(*p, e), (*o, e), (*u, r), (*v, r)])
        for s, p, v in ((-1, d, id_), (1, a, ia)):                     # over the wings
            m = AX + s * (WM - 5.0)
            f = [(*p, e), (m, YW, e), (m, YW + INSET, r), (*v, r)]
            k.face(f if s < 0 else f[::-1])
    with k.use("sheet"):
        k.face([(AX - WM, YW + INSET, EAVE), (AX + WM, YW + INSET, EAVE), (AX + WM, YW + INSET, r), (AX - WM, YW + INSET, r)])
        for s in (-1, 1):
            m = AX + s * (WM - 5.0)
            f = [(m, YW + INSET, EAVE), (m, YW, EAVE), (m, YW, e), (m, YW + INSET, r)]
            k.face(f if s > 0 else f[::-1])
    yards = [Polygon([(-8.0, -7.7), (6.6, -7.7), (6.55, 9.3), (-8.05, 9.3)]), s8.box_poly(13.65, -2.7, 16.6, 2.25), s8.box_poly(-18.2, -2.7, -15.1, 2.8)]
    with k.use("metal"):
        k.flat(inner.difference(shapely.union_all(yards)), r)
        k.flat(yards[0], 4.5)
        for p in yards[1:]:
            k.flat(p, 1.0)
    with k.use("yard"):
        for p in yards:
            pts = list(shapely.geometry.polygon.orient(p).exterior.coords)[:-1][::-1]
            for u, v in zip(pts, pts[1:] + pts[:1]):
                with k.along(u, v) as L:
                    k.wall(L, r - 1.0, (), 0, 0, 1.0)
                    if k.lod == 0 and L > 2:
                        m = max(1, round(L / 3.2))
                        q.panes(k, [(L * (j + 0.5) / m, z, 1.15, 2.2) for j in range(m) for z in (6.0, 10.4, 15.3, 19.9, 24.5)], -0.05)
    # middle part: flat gutter behind the balustrade, steep roof with a crest
    with k.use("metal"):
        k.flat(s8.box_poly(AX - WM, YM, AX + WM, YW + INSET), EAVE + 0.15)
    y0, y1, y2, z1 = YM + 0.9, -16.5, -13.0, 33.3
    lo, hi = 13.0, 7.9
    slope = (y1 - y0) / (z1 - EAVE)
    with k.use("slate"):
        k.face([(AX - lo, y0, EAVE + 0.1), (AX + lo, y0, EAVE + 0.1), (AX + hi, y1, z1), (AX - hi, y1, z1)])
        yb = YW + INSET + 0.6
        for s in (-1, 1):
            f = [(AX + s * lo, y0, EAVE + 0.1), (AX + s * lo, yb, EAVE + 0.1), (AX + s * hi, y2, z1), (AX + s * hi, y1, z1)]
            k.face(f if s > 0 else f[::-1])
        k.face([(AX + lo, yb, EAVE + 0.1), (AX - lo, yb, EAVE + 0.1), (AX - hi, y2, z1), (AX + hi, y2, z1)])
    with k.use("metal"):
        k.flat(s8.box_poly(AX - hi, y1, AX + hi, y2), z1)
    with k.use("zinc"), q.keep(k):
        k.box(2 * hi + 0.3, 0.3, 0.6, AX, y1, z1 - 0.15, bottom=True)
        for s in (-1, 1) if k.lod < 2 else ():
            k.lathe([(0.12, z1 + 0.4), (0.06, z1 + 1.6), (0.16, z1 + 1.8), (0.0, z1 + 2.4)], 4, AX + s * hi, y1, crease=5)
        if k.lod == 0:
            for i in range(18):
                x = AX - hi + 2 * hi * (i + 0.5) / 18
                k.box(0.09, 0.06, 0.95, x, y1, z1 + 0.45)
                k.lathe([(0.0, z1 + 1.3), (0.13, z1 + 1.5), (0.0, z1 + 1.72)], 4, x, y1, crease=5)
            k.box(2 * hi, 0.08, 0.08, AX, y1, z1 + 1.3, bottom=True)
        else:
            with k.use("lace"):
                k.face([(AX - hi, y1, z1 + 0.4), (AX + hi, y1, z1 + 0.4), (AX + hi, y1, z1 + 1.5), (AX - hi, y1, z1 + 1.5)])
                k.face([(AX + hi, y1, z1 + 0.4), (AX - hi, y1, z1 + 0.4), (AX - hi, y1, z1 + 1.5), (AX + hi, y1, z1 + 1.5)])
    if k.lod < 2:
        for s in (-1, 1):
            roof_window(k, AX + s * 6.6, 27.3, y0, slope)
            roof_window(k, AX + s * 2.7, 30.3, y0, slope, True)
    for s in (-1, 1):
        turret(k, s)
        x, y = AX + s * 26.95, -13.55
        pyramid(k, x, y, 3.5, EAVE + 0.3, 0.65, 32.3)
        finials(k, x, y, 0.65, 32.3, 2.3)
        if k.lod < 2:
            roof_window(k, x, 28.6, YW + 0.1, 0.36, True)
            roof_window(k, AX + s * 20.6, 26.2, YW, INSET / (RIDGE - EAVE - 0.3))
    for (x, y) in ((b[0] - 4.0, b[1] - 3.7), (c[0] + 3.8, c[1] - 3.7)):    # steep roofs at the back corners
        pyramid(k, x, y, 3.5, EAVE + 0.3, 0.65, 32.0)
        if k.lod < 2:
            finials(k, x, y, 0.65, 32.0, 2.0)
    if k.lod < 2:
        rng = np.random.default_rng(25)                                # chimneys
        with k.use("yard"):
            for x, y in ((-20.0, -10.0), (18.0, -10.0), (-24.0, 8.0), (25.0, 9.0), (-12.0, 16.0), (4.0, 16.5), (16.0, 16.5)):
                k.box(rng.uniform(1.4, 2.6), 0.9, 1.7, x, y, r)


def build(k):
    materials(k)
    middle(k)
    wings(k)
    other_sides(k)
    attic(k)
    roofs(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("drechsler_palace", build, e=E, n=N, front=FRONT, replaces=["r18974"], rays=(48, 28, 20),
                  info={"name": "Drechsler-palota", "name_en": "Drechsler Palace", "year": 1886, "architect": "Ödön Lechner, Gyula Pártos"})
