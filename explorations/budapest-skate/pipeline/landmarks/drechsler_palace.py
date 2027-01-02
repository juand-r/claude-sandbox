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
import shared_known_quarter_detail as d

E, N, FRONT = 1439.1, 453.0, 315.0
AX, YM, YW = -1.45, -23.7, -17.0               # axis of the front; planes of the middle part and of the wings
WM, WW = 17.0, 30.9                            # half widths of the middle part and of the whole front
A0, A1, B0, B1, C0, C1 = 10.45, 13.1, 15.35, 17.65, 19.95, 22.1            # sill and crown of the windows on the three brick storeys
BASE, S1, S3, FRIEZE, EAVE = 8.98, 10.3, 19.5, 22.9, 24.4                  # lower edge of the stone band, foot of the brick wall, upper string, frieze, edge of the cornice
ARCHES = ((-13.0, 2.12), (-6.1, 2.12), (0.05, 2.05), (6.2, 2.12), (12.95, 2.12))
SPRING = 5.2                                   # of the arches of the porch
RIDGE, INSET = 30.6, 5.2                       # slate roof of the ranges: height of the upper edge, its distance from the wall


def materials(k):
    k.material("brick", "#c7ae7a", pattern="brick", size=(0.27, 0.08), color2="#ddd3bc", vary=0.16, rough=0.7)
    k.material("stone", "#d2cabd", vary=0.05, rough=0.68)
    k.material("ashlar", "#cec6b9", pattern="ashlar", size=(1.35, 0.5), color2="#9d9587", vary=0.05, line=0.014, rough=0.68)
    k.material("relief", "#c6bdae", vary=0.06, rough=0.7)
    k.material("glass", "#232a31", rough=0.1, kind="window", pattern="panes", size=(0.6, 1.75), color2="#40342e", line=0.1, lit=0.4, sash="transom")
    d.glass(k, "shop", "#1f2529", "#33271f", size=(1.0, 2.9), line=0.12, lit=0.85)
    k.material("wood", "#33271f", rough=0.45, vary=0.06)
    k.material("amber", "#c98a2e", rough=0.2, kind="window", pattern="panes", size=(0.17, 0.17), color2="#5a3c18", line=0.02, lit=0.95, inside="plain")
    k.material("slate", "#34343b", pattern="scales", size=(0.36, 0.28), color2="#232328", vary=0.16, rough=0.7)
    k.material("sheet", "#6f6a62", rough=0.5, metal=0.3)
    k.material("metal", "#7f7d79", rough=0.5, metal=0.2, pattern="seams", size=(0.6, 3.0), vary=0.05, line=0.02)
    k.material("zinc", "#a69a80", rough=0.55, vary=0.06)
    k.material("lace", "#a69a80", rough=0.6, pattern="lattice", size=(0.45, 0.45), line=0.12)
    k.material("rail", "#d2cabd", rough=0.68, pattern="lattice", size=(0.3, 2.4), line=0.16)
    k.material("cubes", "#d2cabd", rough=0.68, pattern="paving", size=(0.4, 1.0), color2="#7c7468", vary=0.03, line=0.16)
    k.material("inside", "#c9c0b1", vary=0.06, pattern="ashlar", size=(1.35, 0.52), color2="#9d9587", line=0.018, rough=0.68)
    k.material("floor", "#7e6a5c", pattern="paving", size=(0.6, 0.6), color2="#5f4f45", vary=0.08, line=0.008)
    k.material("dark", "#1c1a19", rough=0.9)
    k.material("yard", "#bcb39c", vary=0.08)
    k.material("iron", "#26282a", rough=0.5, metal=0.3)
    k.material("lantern", "#ffdc9c", kind="light", lit=0.8)


# ---- one range of windows ---------------------------------------------------------------------------------------------------------------------

KINDS = {"single": [(0.0, 1.28)], "pair": [(-0.88, 1.24), (0.88, 1.24)], "twin": [(-0.57, 0.68), (0.57, 0.68)], "triple": [(-1.3, 0.68), (0.0, 1.1), (1.3, 0.68)], "one": [(0.0, 1.06)]}
TOP = {"single": "twin", "pair": "triple"}


def teeth(k, x0, x1, z0, z1, h=0.36, deep=0.14):
    """Long stones at both edges of a white strip: every second course lies over the brick beside it. Wall frame."""
    if k.lod:
        return
    n = max(1, round((z1 - z0) / h))
    h = (z1 - z0) / n
    with k.use("stone"):
        for i in range(0, n, 2):
            for a, b in ((x0 - deep, x0), (x1, x1 + deep)):
                k.face([(a, -0.008, z0 + h * i), (b, -0.008, z0 + h * i), (b, -0.008, z0 + h * (i + 1)), (a, -0.008, z0 + h * (i + 1))])


def surround(k, x, kind, z0, z1, wide, rich=True, rope=True):
    """Wall of white stone flush with the brick, with one or more arched windows. rich: teeth in the brick, a sill; rope: carved pilasters at the jambs, band of leaves and hood round the arches,
    carved panel under the sill. Returns its outline, which the brick leaves free."""
    n = 5 if k.lod == 0 and rich else 3
    parts, panes = [], []
    for o, w in KINDS[kind]:
        r = w / 2
        parts.append(Polygon(q.arch_line(x + o, z0 - 0.2, z1 - r, r + wide, n)))
        panes.append((Polygon(q.arch_line(x + o, z0, z1 - r, r, n)), "window"))
    half = max(abs(o) + w / 2 for o, w in KINDS[kind]) + wide
    raised = shapely.union_all([*parts, s8.box_poly(x - half, z0 - 0.2, x + half, z1 - 0.9)])
    if rich:
        teeth(k, x - half, x + half, z0 - 0.2, z1 - 0.72)
    with k.use("stone"):
        k.wall(1, 1, panes, 0.34, outline=raised, glass="glass", reveal="stone")
        if k.lod:
            return raised
        s8.strip(k, 2 * half + 0.1, x, z0 - 0.16, 0.16, 0.24)
        if not rope:
            if rich:                                                   # small columns between the lights of the top storey
                for o in sorted({round(o + s * (w / 2 + 0.11), 2) for o, w in KINDS[kind] for s in (-1, 1)}):
                    s8.block(k, x + o - 0.08, x + o + 0.08, z0, z1 - 0.5, 0.07)
                    s8.block(k, x + o - 0.12, x + o + 0.12, z1 - 0.56, z1 - 0.36, 0.11)
                for o, w in KINDS[kind]:
                    q.moulding(k, q.arc(x + o, z1 - w / 2, w / 2 + wide - 0.02, w / 2 + wide - 0.02, 0, 180, 4), [(0.06, 0.0), (0.0, 0.1), (-0.05, 0.0)])
            return raised
    with k.use("relief"):
        spring = z1 - KINDS[kind][0][1] / 2
        edges = sorted({round(o + s * (w / 2 + 0.16), 2) for o, w in KINDS[kind] for s in (-1, 1)}) if kind == "single" else [-0.88 - 0.78, 0.0, 0.88 + 0.78]
        for o in edges:                                                # pilasters with candelabra and capitals
            s8.block(k, x + o - 0.13, x + o + 0.13, z0, spring - 0.05, 0.09)
            s8.block(k, x + o - 0.17, x + o + 0.17, spring - 0.3, spring, 0.17)
            d.beads(k, [(x + o, z0 + 0.1), (x + o, spring - 0.34)], 0.4, 0.12, 0.07, y=-0.085, n=4, long=0.09)
        for o, w in KINDS[kind]:
            r = w / 2
            d.beads(k, q.arc(x + o, spring, r + 0.15, r + 0.15, 2, 178, 8), 0.3, 0.12, 0.08, n=4, long=0.1)
            a = 180 if o == 0 or o < 0 else 148
            q.moulding(k, q.arc(x + o, spring, r + 0.33, r + 0.33, 0 if o >= 0 else 32, a, 5), [(0.05, 0.12), (-0.06, 0.12), (-0.08, 0.0)])                     # without its upper side, which nobody sees from below
    return raised


def panel(k, x, w, z0, z1, y=0.0, knobs=True):
    """Carved panel with two scrolls in a frame."""
    a, b = x - w / 2, x + w / 2
    with k.use("stone"):
        o, i = ([(u, y - e, v) for u, v in ((a + m, z0 + m), (b - m, z0 + m), (b - m, z1 - m), (a + m, z1 - m))] for m, e in ((0.0, 0.07), (0.07, 0.0)))
        for j in range(4):                                             # frame that slants inwards
            k.face([o[j], o[(j + 1) % 4], i[(j + 1) % 4], i[j]])
        for (u, v), z in (((b, a), z0),):                              # its lower edge; nobody sees the upper one
            k.face([(u, y - 0.07, z), (v, y - 0.07, z), (v, y, z), (u, y, z)])
    with k.use("relief"):
        m, r = (z0 + z1) / 2, (z1 - z0) * 0.34
        for s in (-1, 1):
            d.vine(k, [(x + s * u, v) for u, v in d.spiral(w * 0.25, m, r, 0.03, 180, -200, 4)][::s], 0.075, 0.06, y=y)
        d.beads(k, [(x - 0.05, m), (x + 0.05, m)], 0.1, 0.07, 0.07, y=y, n=5, long=r * 0.9)


def storeys(k, x0, x1, items, lesenes, skip=None, rich=True, flat=False):
    """Brick wall with its three rows of windows from x0 to x1 between the stone band and the frieze, with white strips. skip: shape that stays open (the loggia). flat: windows as plain faces (back street).
    Wall frame."""
    items = [(i[0], i[1], i[2] if len(i) > 2 else TOP[i[1]]) for i in items]
    wall = s8.box_poly(x0, S1, x1, FRIEZE + 0.2)
    wall = wall.difference(skip) if skip is not None else wall
    simple = flat or k.lod == 2 or k.lod == 1 and not rich                     # plain faces before the wall
    white = []
    if simple:
        for x, kind, top in items:
            for what, z0, z1 in ((kind, A0, A1), (kind, B0, B1), (top, C0, C1)):
                if not what:
                    continue
                w = max(abs(o) + v / 2 for o, v in KINDS[what])
                if rich or k.lod < 2:
                    top_line = [(x + w + 0.3, -0.07, z1 - 0.2), (x + w * 0.6, -0.07, z1 + 0.3), (x - w * 0.6, -0.07, z1 + 0.3), (x - w - 0.3, -0.07, z1 - 0.2)]
                    with k.use("stone"):
                        k.face([(x - w - 0.3, -0.07, z0 - 0.2), (x + w + 0.3, -0.07, z0 - 0.2), *(top_line if k.lod < 2 else [(x + w + 0.2, -0.07, z1 + 0.2), (x - w - 0.2, -0.07, z1 + 0.2)])])
                q.panes(k, [(x, z0, 2 * w - 0.1, z1 - z0 - 0.15)] if k.lod == 2 else [(x + o, z0, v, z1 - z0 - 0.1) for o, v in KINDS[what]], -0.14)
    else:
        for x, kind, top in items:
            if kind:
                white += [surround(k, x, kind, A0, A1, 0.42, rich, rich), surround(k, x, kind, B0, B1, 0.42, rich, rich)]
            if rich:
                white.append(surround(k, x, top, C0, C1, 0.26, rich, rope=False))
            else:                                                      # high in the narrow side streets: flat
                w = max(abs(o) + v / 2 for o, v in KINDS[top]) + 0.26
                with k.use("stone"):
                    k.face([(x - w, -0.05, C0 - 0.16), (x + w, -0.05, C0 - 0.16), (x + w, -0.05, C1 + 0.1), (x - w, -0.05, C1 + 0.1)])
                with k.use("glass"):
                    for o, v in KINDS[top]:
                        q.plane(k, Polygon(q.arch_line(x + o, C0, C1 - v / 2, v / 2, 3)), -0.06)
    strips = []
    for a, b in lesenes:
        for z0, z1 in ((S1, S3 + 0.1), (S3 + 0.1, FRIEZE + 0.2)):
            if rich:
                teeth(k, a, b, z0, z1, 0.5)
        cuts = [S1, S1 + 0.2, S3 - 0.15, S3 + 0.36, FRIEZE - 0.14, FRIEZE + 0.2] if k.lod == 0 else [S1, FRIEZE + 0.2]
        strips += [s8.box_poly(a, u, b, v) for u, v in zip(cuts[:-1], cuts[1:])]                                 # corners behind a ledge stay in pieces of their own, or the whole strip gets dark at dusk
    if skip is not None:
        strips.append(skip.buffer(0.42, join_style=2).intersection(wall))
    with k.use("ashlar"):
        for g in strips:
            q.plane(k, g)
    rest = wall.difference(shapely.union_all(white + strips))
    with k.use("brick"):
        cuts = [S1, S1 + 0.25, S3 - 0.6, S3 + 0.65, FRIEZE - 0.5, FRIEZE + 0.2] if k.lod == 0 else [S1, FRIEZE - 0.5, FRIEZE + 0.2] if k.lod == 1 else [S1, FRIEZE + 0.2]
        for a, b in zip(cuts[:-1], cuts[1:]):                          # the dark under a ledge stays in a strip of its own
            q.plane(k, rest.intersection(s8.box_poly(x0, a, x1, b)))
    if k.lod == 0 and rich:
        with k.use("relief"):
            for a, b in lesenes:
                m = (a + b) / 2
                d.beads(k, [(m, S1 + 0.2), (m, S3 - 0.5)], 1.0, 0.11, 0.1, n=4)                                  # cut diamonds
                d.beads(k, [(m, S3 + 0.75), (m, FRIEZE - 0.55)], 0.52, 0.2, 0.13, n=5, long=0.2)                # hanging ornament under a shell
                d.shell(k, m, FRIEZE - 0.5, 0.36, 0.14, n=4)
            for x, kind, top in items:                                 # carved panels under the sills: in the stone band below the first row, on brackets below the second
                for o, w in KINDS[kind] if kind else ():
                    panel(k, x + o, 1.42, 9.42, 10.02, y=-0.09)
                    panel(k, x + o, 1.36, B0 - 0.62, B0 - 0.18)
                if kind:
                    h = max(abs(o) + w / 2 for o, w in KINDS[kind]) + 0.16
                    for o in (-h, 0.0, h) if kind == "pair" else (-h, h):
                        s8.block(k, x + o - 0.12, x + o + 0.12, 9.36, 10.05, 0.2)
                        d.beads(k, [(x + o - 0.1, 9.28), (x + o + 0.1, 9.28)], 0.2, 0.1, 0.2, n=5, long=0.13)
                        s8.block(k, x + o - 0.1, x + o + 0.1, B0 - 0.66, B0 - 0.14, 0.2)
                        d.beads(k, [(x + o - 0.1, B0 - 0.72), (x + o + 0.1, B0 - 0.72)], 0.2, 0.09, 0.17, n=5, long=0.13)


def strings(k, path, teeth=()):
    """Level mouldings along a line of walls: stone band under the brick storeys, upper string, frieze of small arches, cornice. teeth: line of the front, which gets the small arches one by one."""
    with q.keep(k):
        if k.lod == 2:
            with k.use("stone"):
                k.sweep([(0.05, BASE), (0.25, 9.3), (0.08, S1)], path)
                k.sweep([(0.03, FRIEZE - 0.3), (0.9, EAVE - 0.1)], path)
            with k.use("sheet"):
                k.sweep([(0.9, EAVE - 0.1), (0.95, EAVE), (-0.5, EAVE + 0.35)], path)
            return
        with k.use("stone"):
            k.sweep([(0.0, BASE), (0.1, BASE + 0.05), (0.22, BASE + 0.25), (0.22, BASE + 0.36), (0.09, BASE + 0.4), (0.09, 10.05), (0.22, 10.1)] if k.lod == 0 else
                    [(0.0, BASE), (0.2, BASE + 0.25), (0.09, BASE + 0.4), (0.09, 10.05), (0.22, 10.1)], path)
            k.sweep([(0.0, S3 - 0.08), (0.12, S3 - 0.02), (0.2, S3 + 0.12), (0.2, S3 + 0.2), (0.0, S3 + 0.28)] if k.lod == 0 else [(0.0, S3 - 0.05), (0.2, S3 + 0.15), (0.0, S3 + 0.28)], path)
            k.sweep([(0.0, FRIEZE - 0.05), (0.08, FRIEZE), (0.08, FRIEZE + 0.72), (0.3, FRIEZE + 0.95), (0.62, FRIEZE + 1.02), (0.75, FRIEZE + 1.2), (0.8, FRIEZE + 1.32)] if k.lod == 0 else
                    [(0.0, FRIEZE - 0.05), (0.08, FRIEZE), (0.08, FRIEZE + 0.6), (0.3, FRIEZE + 0.95), (0.8, FRIEZE + 1.32)], path)
            if k.lod == 0:                                             # small arches on brackets, a row of cubes over them
                for p, o in zip(teeth[:-1], teeth[1:]):
                    with k.along(p, o) as L:
                        m = max(1, round(L / 0.68))
                        w = L / m
                        top, foot, r = FRIEZE + 0.72, FRIEZE + 0.28, w * 0.34
                        for i in range(m):
                            x = w * (i + 0.5)
                            c = [(x - r * math.cos(t), -0.3, foot + 0.02 + r * math.sin(t)) for t in np.linspace(0, math.pi, 4)]
                            k.face([(x - w / 2, -0.3, foot), c[0], c[1], (x - w / 2, -0.3, top)])
                            k.face([(x - w / 2, -0.3, top), c[1], c[2], (x + w / 2, -0.3, top)])
                            k.face([(x + w / 2, -0.3, top), c[2], c[3], (x + w / 2, -0.3, foot)])
                            b = (w * i - (w / 2 - r), w * i + (w / 2 - r))                                        # bracket: a drop that runs back to the wall
                            k.face([(b[0], -0.3, foot), (w * i, -0.1, foot - 0.3), (b[1], -0.3, foot)])
                            k.face([(b[0], -0.08, foot), (w * i, -0.1, foot - 0.3), (b[0], -0.3, foot)])
                            k.face([(b[1], -0.3, foot), (w * i, -0.1, foot - 0.3), (b[1], -0.08, foot)])
                with k.use("cubes"):
                    for p, o in zip(teeth[:-1], teeth[1:]):
                        with k.along(p, o) as L:
                            k.mesh([(0, -0.315, FRIEZE + 0.73), (L, -0.315, FRIEZE + 0.73), (L, -0.315, FRIEZE + 0.94), (0, -0.315, FRIEZE + 0.94)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0.1), (L, 0.1), (L, 0.31), (0, 0.31)])
        with k.use("sheet"):
            k.sweep([(0.22, 10.1), (0.28, 10.13), (0.0, S1 - 0.04)], path)                                       # metal on the ledge under the brick
            k.sweep([(0.8, FRIEZE + 1.32), (0.88, EAVE - 0.08), (0.9, EAVE), (-0.5, EAVE + 0.35)], path)


# ---- front: middle part --------------------------------------------------------------------------------------------------------------------------

LOGGIA = Polygon(q.arch_line(0, S1, 16.75, 1.62, 12))
PIERS = ((-WM, -15.2), (-10.8, -8.3), (-3.9, -2.08), (2.18, 4.0), (8.4, 10.75), (15.15, WM))


def pillow(k, x0, x1, z0, z1, out, b=0.045):
    """Block of stone with slanting edges, 10 triangles."""
    o = [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]
    i = [(x0 + b, -out, z0 + b), (x1 - b, -out, z0 + b), (x1 - b, -out, z1 - b), (x0 + b, -out, z1 - b)]
    k.face(i)
    for j in range(4):
        m = (j + 1) % 4
        k.face([o[j], o[m], i[m], i[j]])


HERALD = [*d.head(0.0, -0.01, 1.66, turn=0), *d.CHEST, *d.robe(0.0, 0.0, folds=5), *d.limb((0.18, 0.0, 1.42, 0.06), (0.28, -0.08, 1.14, 0.05), (0.08, -0.2, 1.0, 0.045)), *d.limb((-0.18, 0.0, 1.42, 0.06), (-0.28, -0.08, 1.14, 0.05), (-0.08, -0.2, 1.0, 0.045)),
          (0.0, -0.22, 0.86, 0.19, 0.06, 0.26)]                          # standing figure that holds a shield before it


def canopy_figure(k, x):
    """Figure on a bracket under a small pointed roof, on the wide piers between the arches."""
    with k.at(x, 0):
        with k.use("relief"):
            k.lathe([(0.05, 5.45), (0.14, 5.7), (0.36, 6.08), (0.36, 6.22)], 6, 0, -0.16)
            d.person(k, HERALD, 1.15, 0, -0.2, 6.22, tris=140, res=0.05)
            s8.block(k, -0.34, 0.34, 7.44, 7.56, 0.44)
            for s in (-1, 1):
                k.tube([(s * 0.27, -0.36, 6.22), (s * 0.27, -0.36, 7.44)], 0.035, 4, caps=False)
                k.lathe([(0.07, 7.56), (0.0, 8.12)], 4, s * 0.29, -0.36, crease=5)
            s8.relief(k, [(-0.3, 7.56), (0.3, 7.56), (0.0, 8.0)], 0.06, y=-0.38)
            k.lathe([(0.24, 7.56), (0.18, 7.98), (0.0, 8.72)], 4, 0, -0.2, crease=5)


def middle(k):
    n = 12 if k.lod == 0 else 7 if k.lod == 1 else 4
    items = [(-13.1, "single"), (-6.02, "pair"), (0.05, None, "triple"), (6.02, "pair"), (13.1, "single")]
    lesenes = [(-WM, -15.75), (-10.55, -9.2), (-3.0, -2.2), (2.2, 3.0), (9.2, 10.55), (15.75, WM)]
    arch = lambda x, r, w=0.0, foot=-1.6: Polygon(q.arch_line(x, foot, SPRING, r + w, n))
    with k.at(AX, YM):
        storeys(k, -WM, WM, items, lesenes, LOGGIA if k.lod < 2 else None)
        holes = [arch(x, r) for x, r in ARCHES]
        front = s8.box_poly(-WM, -1.5, WM, S1)
        if k.lod < 2:
            rings = [(arch(x, r, 0.5), [(p, "open")]) for (x, r), p in zip(ARCHES, holes)]
            hidden = [s8.box_poly(-WM, -1.5, WM, SPRING + 0.02), s8.box_poly(-WM, BASE, WM, S1)]        # piers with their heads, string
            q.pieced_wall(k, front, rings, hidden, "ashlar", 1.1, reveal="stone")
        else:
            with k.use("ashlar"):
                g7.plane(k, front, 0.0)
        if k.lod == 2:
            with k.use("dark"):
                for p in holes:
                    g7.plane(k, p, -0.06)
            q.panes(k, [(0, 10.45, 1.6, 3.0), (0, 14.9, 2.6, 3.0)], -0.08)
            with k.use("stone"):
                k.face([(-2.85, -1.0, 9.8), (2.85, -1.0, 9.8), (2.85, -1.0, 10.8), (-2.85, -1.0, 10.8)])
                k.face([(-2.85, 0, 8.6), (2.85, 0, 8.6), (2.85, -1.0, 9.8), (-2.85, -1.0, 9.8)])
            return
        for a, b in PIERS:                                             # piers: round-edged blocks between two slender columns
            if k.lod:
                with k.use("ashlar"):
                    s8.block(k, a - 0.02, b + 0.02, -1.5, SPRING - 0.25, 0.14)
            else:
                with k.use("stone"):
                    u, v = (a if a == -WM else a + 0.3), (b if b == WM else b - 0.3)
                    for j in range(9):
                        pillow(k, u, v, 0.55 + 0.44 * j, 0.55 + 0.44 * (j + 1), 0.15)
                    s8.block(k, a, b, 4.51, SPRING - 0.25, 0.1)
                    for x in ([a + 0.16] if a != -WM else []) + ([b - 0.16] if b != WM else []):
                        k.lathe([(0.2, 0.55), (0.2, 0.68), (0.145, 0.76), (0.135, 4.3), (0.17, 4.37), (0.14, 4.45), (0.24, SPRING - 0.28)], 7, x, -0.06)
                with k.use("relief"):
                    for x in ([a + 0.16] if a != -WM else []) + ([b - 0.16] if b != WM else []):
                        d.acanthus(k, x, 4.46, 0.24, 0.42, 0.12, y=-0.2)
                    if b - a > 2:
                        d.shell(k, (a + b) / 2, 4.6, 0.3, 0.1, y=-0.1, n=5)
        with k.use("stone"):
            for a, b in PIERS:
                with q.keep(k):
                    s8.block(k, a - 0.1, b + 0.1, SPRING - 0.28, SPRING + 0.02, 0.3)
                    s8.block(k, a - 0.1, b + 0.1, -1.5, 0.55, 0.3)
            for x, r in ARCHES:
                if k.lod == 0:
                    line = q.arc(x, SPRING, r, r, 0, 180, 14)
                    q.moulding(k, line, [(0.0, 0.0), (-0.05, 0.11), (-0.34, 0.1), (-0.39, 0.19), (-0.49, 0.18), (-0.51, 0.0)])
                else:
                    s8.relief(k, arch(x, r, 0.5, SPRING).difference(arch(x, r)), 0.11)
        if k.lod == 0:
            with k.use("relief"):
                for x, r in ARCHES:
                    d.beads(k, q.arc(x, SPRING, r + 0.22, r + 0.22, 1, 179, 16), 0.33, 0.13, 0.1, y=-0.085, n=4, long=0.12)
                for x in (-9.55, 9.55, -16.1, 16.1):
                    canopy_figure(k, x)
                for x in (-13.0, 12.95):                               # crown of leaves over the outer arches
                    q.cartouche(k, x, 8.25, 0.5, 0.42, 0.14)
                    for s in (-1, 1):
                        d.vine(k, [(x + s * (u - x), v) for u, v in d.spiral(x + 0.75, 8.1, 0.24, 0.04, 200, -230, 8)][::s], 0.1, 0.1)
        hall(k, n)
        loggia(k, n)


def shop_front(k, op, x, z_beam, posts):
    """Front of dark wood in an arched opening: posts, a beam with a carved crown, a fan over it."""
    x0, z0, x1, z1 = op.bounds
    wood = [s8.box_poly(x0 - 1, z_beam, x1 + 1, z_beam + 0.3), s8.box_poly(x0 - 1, z0 - 1, x1 + 1, z0 + 0.5)] + [s8.box_poly(x + p - 0.07, z0 - 1, x + p + 0.07, z_beam + 0.1) for p in posts] + [s8.box_poly(x + p - 0.05, z_beam, x + p + 0.05, z1 + 1) for p in (-0.55, 0.55)]
    d.lattice(k, op, op.buffer(-0.1, join_style="mitre").difference(shapely.union_all(wood)), 0.3, 0.1, "wood", sides=False)
    with k.use("wood"):
        for s in (-1, 1):
            d.vine(k, [(x + s * u, v) for u, v in d.spiral(0.34, z_beam + 0.5, 0.18, 0.03, 200, -230, 5)][::s], 0.06, 0.06, y=0.2)
        d.shell(k, x, z_beam + 0.34, 0.5, 0.06, y=0.2, n=5)


def hall(k, n):
    """Porch behind the arches: ceiling, floor, back wall with arched windows, lanterns, in the middle a bay with amber glass."""
    y1, z1 = 6.6, 7.85
    with k.use("inside"):
        k.flat(s8.box_poly(-WM + 0.2, 1.05, WM - 0.2, y1), z1, up=False)
        with k.at(0, 1.1):                                             # inner side of the front wall
            p = s8.box_poly(-WM + 0.2, 0.1, WM - 0.2, z1).difference(shapely.union_all([Polygon(q.arch_line(x, -1.6, SPRING, r, n)) for x, r in ARCHES]))
            g7.plane(k, p, 0.0, back=True)
        with k.at(0, y1):
            ops = [(Polygon(q.arch_line(x, 0.1, 4.3, 1.5, n - 3)), "window") for x, r in ARCHES if abs(x) > 1]
            k.wall(1, 1, ops, 0.3, outline=s8.box_poly(-WM + 0.2, 0.1, WM - 0.2, z1), glass=d.pane(k, "shop"))
            if k.lod == 0:
                for (o, _), (x, r) in zip(ops, [a for a in ARCHES if abs(a[0]) > 1]):
                    shop_front(k, o, x, 3.9, (-0.62, 0.0, 0.62))
                    q.moulding(k, q.arch_line(x, 0.1, 4.3, 1.5, 10), [(-0.1, 0.13), (-0.24, 0.0)])
                for x in (-9.55, -3.0, 3.1, 9.55):                     # wall pillars with capitals, ribs of the vault over them
                    s8.block(k, x - 0.34, x + 0.34, 0.1, 5.2, 0.24)
                    s8.block(k, x - 0.42, x + 0.42, 5.2, 5.5, 0.34)
                    k.tube([(x, -0.2, 5.5), (x, -0.6, 6.6), (x, -1.6, 7.4), (x, -2.7, 7.7), (x, -3.9, 7.4), (x, -4.9, 6.6), (x, -5.3, 5.5)], 0.13, 5, caps=False)
        bay = [(-2.1, y1), (-1.35, y1 - 1.35), (1.35, y1 - 1.35), (2.1, y1)]                                     # three-sided bay with doors below and amber windows above
        for a, b in zip(bay[:-1], bay[1:]):
            with k.along(a, b) as L:
                w = L / (3 if L > 2 else 2)
                up = [(Polygon(q.round_top(w * (i + 0.5), 4.75, w * 0.62, 1.7)), "window") for i in range(round(L / w))]
                k.wall(1, 1, up, 0.1, outline=s8.box_poly(0, 4.1, L, z1), glass="amber")
                door = Polygon(q.arch_line(L / 2, 0.1, 2.55, min(0.72, L / 2 - 0.3), 8 if k.lod == 0 else 4))
                k.wall(1, 1, [(door, "window")], 0.16, outline=s8.box_poly(0, 0.1, L, 4.1), glass=d.pane(k, "shop"))
                if k.lod == 0:
                    with q.keep(k):
                        s8.block(k, -0.06, L + 0.06, 4.02, 4.2, 0.12); s8.block(k, -0.06, L + 0.06, 6.75, 6.95, 0.16)
                    q.moulding(k, q.arch_line(L / 2, 0.1, 2.55, min(0.72, L / 2 - 0.3), 8), [(0.0, 0.0), (-0.03, 0.08), (-0.14, 0.08), (-0.16, 0.0)])
                    d.shell(k, L / 2, 3.55, 0.24, 0.08, n=7, a0=0, a1=360)
                    for x in (0.0, L):
                        k.lathe([(0.15, 0.1), (0.11, 0.3), (0.1, 3.8), (0.17, 4.02)], 6, x, -0.02)
                    for i in range(round(L / w)):
                        panel(k, w * (i + 0.5), w * 0.8, 4.24, 4.66)
        for s in (-1, 1):                                              # side arches of the porch
            with k.along(*(((s * (WM - 0.2), 1.1), (s * (WM - 0.2), y1))[::-s])) as L:
                c = 3.7 if s > 0 else 1.8                              # open to the side street, see wings()
                k.wall(1, 1, [(Polygon(q.arch_line(c, 0.0, SPRING, 2.0, n - 2)), "open")], 0.0, outline=s8.box_poly(0, 0.14, L, z1))
    with k.use("floor"):
        k.flat(s8.box_poly(-WM + 0.2, -0.1, WM - 0.2, y1), 0.14)
        k.face([(-WM, -0.1, -1.5), (WM, -0.1, -1.5), (WM, -0.1, 0.14), (-WM, -0.1, 0.14)])
    for i, (x, r) in enumerate(ARCHES):
        s8.lantern_hanging(k, x, 0.75, 7.25, 1.1, 1.05, "iron", "lantern", 8.0 if i % 2 == 0 else 5.0)


def baluster_row(k, x0, x1, y, z, h, step=0.3, strip=False):
    """Balustrade between two points of a level line: base, turned balusters, rail. strip and at the far levels: a face with slots."""
    w = x1 - x0
    with q.keep(k):
        if k.lod or strip:
            with k.use("rail"):
                f = [(x0, y, z), (x1, y, z), (x1, y, z + h), (x0, y, z + h)]
                uv = np.array([(0.15, 0.3), (0.15 + w, 0.3), (0.15 + w, 0.3 + h), (0.15, 0.3 + h)])
                k.mesh(f, [[0, 1, 2], [0, 2, 3]], uv=uv)
                k.mesh(f, [[0, 2, 1], [0, 3, 2]], uv=uv)
            return k.box(w, 0.28, 0.16, (x0 + x1) / 2, y, z + h - 0.16, bottom=True)
        k.box(w, 0.3, 0.12, (x0 + x1) / 2, y, z, bottom=True)
        k.box(w, 0.34, 0.14, (x0 + x1) / 2, y, z + h - 0.14, bottom=True)
        n = max(1, round(w / step))
        b = z + 0.12
        t = h - 0.26
        for i in range(n):
            k.lathe([(0.06, b), (0.105, b + 0.3 * t), (0.05, b + t)], 4, x0 + w * (i + 0.5) / n, y, a0=45, a1=405)


def loggia(k, n):
    """Two loggias above each other under one arch, with the bowed balcony on hanging brackets."""
    deep = 1.5
    with k.use("stone"):
        k.wall(1, 1, [(LOGGIA, "open")], deep, outline=LOGGIA.buffer(0.01))
        with k.at(0, deep):
            door = Polygon(q.arch_line(0, S1, 12.9, 0.62, n - 4))
            ops = [(door, "window"), *((Polygon(q.arch_line(s * 0.78, 14.9, 16.7, 0.55, n - 5)), "window") for s in (-1, 1))]
            k.wall(1, 1, ops, 0.2, outline=LOGGIA, glass="glass")
            if k.lod == 0:
                q.moulding(k, q.arc(0, 12.9, 0.62, 0.62, 0, 180, 9), [(0.0, 0.0), (-0.02, 0.12), (-0.22, 0.14), (-0.3, 0.2), (-0.34, 0.0)])
                for s in (-1, 1):
                    s8.block(k, s * 0.78 - 0.14, s * 0.78 + 0.14, S1, 12.65, 0.12)
                    s8.block(k, s * 0.78 - 0.2, s * 0.78 + 0.2, 12.62, 12.9, 0.2)
                    with k.use("relief"):
                        d.beads(k, [(s * 0.78, S1 + 0.15), (s * 0.78, 12.5)], 0.22, 0.09, 0.07, y=-0.12, n=4, long=0.07)
                with k.use("wood"):
                    s8.block(k, -0.56, 0.56, S1, S1 + 0.62, 0.08, y=0.2)
        p = s8.box_poly(-1.62, 12.4, 1.62, 14.6).difference(Polygon(q.arch_line(0, 10.0, 12.75, 1.3, n)))
        with k.at(0, 0.1):
            k.plate(p, 0.3)
        k.box(3.2, deep - 0.1, 0.4, 0, 0.1 + (deep - 0.1) / 2, 14.2, bottom=True)
        baluster_row(k, -1.6, 1.6, 0.16, 14.6, 0.72)
        s8.relief(k, Polygon(q.arch_line(0, 15.4, 16.75, 2.02, n)).difference(Polygon(q.arch_line(0, 15.0, 16.75, 1.62, n))), 0.12)
        if k.lod == 0:
            q.moulding(k, q.arc(0, 16.75, 2.02, 2.02, 0, 180, 14), [(0.0, 0.1), (-0.06, 0.2), (-0.14, 0.16), (-0.16, 0.0)])
            q.moulding(k, q.arc(0, 12.75, 1.3, 1.3, 0, 180, 10), [(0.0, -0.1), (-0.04, 0.0), (-0.2, 0.02), (-0.26, -0.1)])
            with k.use("relief"):
                d.beads(k, q.arc(0, 16.75, 1.82, 1.82, 0, 180, 14), 0.24, 0.1, 0.1, y=-0.12, n=4, long=0.12)
                for x in (-0.95, 0.95):
                    panel(k, x, 1.1, 13.75, 14.15, y=0.08)
                d.shell(k, 0, 14.05, 0.3, 0.12, y=0.08, n=7)
                d.mask(k, 0, 18.95, 0.36, 0.56, 0.3)
                for s in (-1, 1):
                    d.acanthus(k, s * 0.34, 18.72, 0.3, 0.42, 0.16)
            for s in (-1, 1):                                          # twin slender columns on both sides
                for x in (1.74, 2.02):
                    k.lathe([(0.14, S1), (0.14, S1 + 0.2), (0.08, S1 + 0.3), (0.085, 12.5), (0.13, 12.6), (0.08, 12.7), (0.075, 15.0), (0.16, 15.35)], 5, s * x, -0.14)
            k.lathe([(0.09, 15.3), (0.07, 16.4), (0.15, 16.65)], 6, 0, 0.2)
        # balcony
        path = [(-3.0, 0.0), (-3.0, -0.5), (-2.8, -0.92), (-2.35, -1.22), (-1.75, -1.34), (1.75, -1.34), (2.35, -1.22), (2.8, -0.92), (3.0, -0.5), (3.0, 0.0)] if k.lod == 0 else [(-3.0, 0.0), (-3.0, -0.6), (-2.3, -1.3), (2.3, -1.3), (3.0, -0.6), (3.0, 0.0)]
        k.flat(path, 9.98)
        with q.keep(k):
            k.sweep([(-0.75, 9.14), (-0.5, 9.2), (-0.42, 9.34), (-0.16, 9.44), (-0.1, 9.62), (0.06, 9.68), (0.08, 9.86), (0.0, 9.98)] if k.lod == 0 else [(-0.7, 9.14), (-0.1, 9.6), (0.08, 9.98)], path)
        k.flat([(x * 0.75, y * 0.45) for x, y in path], 9.14, up=False)
        for a, b in zip(path[:-1], path[1:]):
            with k.along(a, b) as L:
                if k.lod or L > 3:
                    for u, v in ((0, 0.9), (1.5, L - 1.5), (L - 0.9, L)) if k.lod == 0 else ((0, L),):
                        baluster_row(k, u, v, 0.17, 9.98, 0.88, 0.31)
                    if k.lod == 0:
                        for x in (1.2, L - 1.2):                       # posts with a carved panel and a knob
                            k.box(0.6, 0.3, 0.88, x, 0.17, 9.98)
                            k.box(0.68, 0.38, 0.1, x, 0.17, 10.8, bottom=True)
                            panel(k, x, 0.5, 10.12, 10.72, y=0.02)
                            for o in (-0.24, 0.24):
                                k.lathe([(0.05, 10.88), (0.1, 11.08), (0.0, 11.36)], 5, x + o, 0.17)
                else:
                    baluster_row(k, 0, L, 0.17, 9.98, 0.88, 0.31)
        for x in (-2.0, -1.12, 1.12, 2.0):
            if k.lod == 0:
                q.scroll_console(k, x, 8.02, 0.28, 1.14, 0.95)
                d.acanthus(k, x, 8.1, 0.24, 0.66, 0.3, y=-0.34)
                k.lathe([(0.0, 7.78), (0.09, 7.9), (0.12, 8.06)], 5, x, -0.2)
            else:
                with q.keep(k):
                    k.box(0.28, 0.8, 0.55, x, -0.4, 8.6, bottom=True)
                    k.box(0.24, 0.4, 0.6, x, -0.2, 8.05, bottom=True)
        if k.lod == 0:
            for o in (-0.42, 0.0, 0.42):
                k.lathe([(0.0, 8.84), (0.09, 8.98), (0.06, 9.16)], 5, o, -0.35)


def aedicule(k, x, top, w, h1):
    """Small gabled house with a window on the balustrade: pedestal, twin light between pilasters, scrolls, a lantern on top."""
    z = EAVE + 0.15
    with k.use("stone"), q.keep(k):
        if k.lod == 2:
            k.face([(x - w, 0.0, z), (x + w, 0.0, z), (x + w * 0.9, 0.0, h1), (x + w * 0.3, 0.0, top), (x - w * 0.3, 0.0, top), (x - w * 0.9, 0.0, h1)])
            return
        k.box(2 * w, 0.7, h1 - z, x, 0.35, z)
        k.box(2 * w + 0.3, 0.9, 0.18, x, 0.35, h1 - 0.1, bottom=True)
        if k.lod == 1:
            k.lathe([(0.0, h1 + 0.08), (w * 1.0, h1 + 0.08), (w * 0.85, h1 + 0.45), (w * 0.4, h1 + 0.95), (w * 0.34, top - 0.9), (w * 0.42, top - 0.8), (0.05, top - 0.3), (0.0, top)], 4, x, 0.35, crease=40)
        else:
            k.box(2 * w + 0.16, 0.8, 0.14, x, 0.35, z + 1.34, bottom=True)
            slope = [(x - w, h1 + 0.08), (x + w, h1 + 0.08), (x + w * 0.62, h1 + 0.28), (x + w * 0.42, h1 + 0.62), (x + w * 0.4, h1 + 0.72), (x - w * 0.4, h1 + 0.72), (x - w * 0.42, h1 + 0.62), (x - w * 0.62, h1 + 0.28)]
            with k.at(0, 0.1):
                k.plate(Polygon(slope), 0.5)
            b = h1 + 0.72                                              # lantern with an open arch
            r = w * 0.38
            with k.at(0, 0.12):
                hole = Polygon(q.arch_line(x, b + 0.08, b + 0.62, r * 0.5, 5))
                k.plate(s8.box_poly(x - r, b, x + r, b + 1.0).difference(hole), 0.44)
            k.box(2 * r + 0.18, 0.62, 0.1, x, 0.35, b + 0.98, bottom=True)
            k.lathe([(r * 0.95, b + 1.08), (r * 0.9, b + 1.25), (r * 0.45, b + 1.55), (0.07, b + 1.68), (0.1, b + 1.78), (0.03, b + 1.86), (0.0, top)], 8, x, 0.35)
            for s in (-1, 1):
                s8.block(k, x + s * (w - 0.14) - 0.13, x + s * (w - 0.14) + 0.13, z + 1.48, h1 - 0.1, 0.12)
                s8.block(k, x + s * (w - 0.14) - 0.17, x + s * (w - 0.14) + 0.17, h1 - 0.42, h1 - 0.14, 0.18)
                k.lathe([(0.13, h1 + 0.08), (0.12, h1 + 0.25), (0.05, h1 + 0.34), (0.0, h1 + 1.1)], 4, x + s * (w - 0.06), 0.2, crease=5)
                with k.use("relief"):
                    d.vine(k, [(x + s * u, v) for u, v in ((w * 0.86, h1 + 0.16), (w * 0.7, h1 + 0.4), (w * 0.52, h1 + 0.66), (w * 0.48, h1 + 0.9))][::s], 0.13, 0.12, y=0.1)
                    d.boss(k, x + s * (w + 0.12), z + 2.5, 0.15, 0.22, 0.26, y=0.25, n=7)     # head at the shoulder, garland from it to the next post
                    d.fruit(k, x + s * (w + 0.16), x + s * (w + 1.1), z + 2.3, 0.1, 0.12, y=0.3, n=4, z1=z + 1.56)
            with k.use("relief"):
                panel(k, x, 2 * w - 0.5, z + 0.3, z + 1.2)
                d.beads(k, q.arc(x, 27.35, 0.5, 0.5, 0, 180, 6), 0.16, 0.06, 0.07, n=4)
    with k.use("glass"):
        if k.lod == 0:
            for s in (-1, 1):
                k.face([(x + s * 0.2 - 0.17, -0.02, 26.1), (x + s * 0.2 + 0.17, -0.02, 26.1), (x + s * 0.2 + 0.17, -0.02, 27.35), (x + s * 0.2 + 0.09, -0.02, 27.5), (x + s * 0.2 - 0.09, -0.02, 27.5), (x + s * 0.2 - 0.17, -0.02, 27.35)])
        else:
            k.face([(x - 0.42, -0.03, 26.1), (x + 0.42, -0.03, 26.1), (x + 0.42, -0.03, 27.3), (x + 0.2, -0.03, 27.5), (x - 0.2, -0.03, 27.5), (x - 0.42, -0.03, 27.3)])


def pinnacle(k, x, y=0.3, top=27.5, w=0.85):
    """Post of the balustrade with a shell between three small obelisks."""
    z = EAVE + 0.1
    with k.use("stone"), q.keep(k):
        if k.lod == 2:
            if 0.5 < w < 1:
                k.lathe([(w * 0.9, z), (0.0, top)], 4, x, y, crease=5, a0=45, a1=405)
            return
        k.box(w, 0.7, top - 1.1 - z, x, y, z)
        if k.lod < 2:
            k.box(w + 0.16, 0.86, 0.14, x, y, top - 1.15, bottom=True)
        if k.lod == 1 or w < 0.5:
            k.lathe([(0.0, top - 1.0), (w * 0.62, top - 1.0), (w * 0.4, top - 0.55), (0.0, top)], 4, x, y, crease=5, a0=45, a1=405)
            return
        with k.at(0, y - 0.15):
            k.plate(Polygon([(x + w * 0.42 * math.cos(t), top - 1.0 + 0.52 * math.sin(t)) for t in np.linspace(0, math.pi, 6)]), 0.3)
        for o, h in ((-w / 2 + 0.02, 0.75), (0.0, 1.05), (w / 2 - 0.02, 0.75)):
            b = top - 1.0 + (0.5 if o == 0 else 0.0)
            k.lathe([(0.1, b), (0.08, b + 0.14), (0.0, b + h * 0.75)], 4, x + o, y - 0.18, crease=5)
        with k.use("relief"):
            d.shell(k, x, top - 0.98, w * 0.38, 0.1, y=y - 0.15, n=7)
            d.boss(k, x, z + 0.35, 0.17, 0.23, 0.26, y=y - 0.35, n=7)
            d.beads(k, [(x, z + 0.7), (x, top - 1.3)], 0.3, 0.11, 0.1, y=y - 0.35, n=5, long=0.15)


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
                baluster_row(k, a, b, 0.3, z, h, 0.44)
    for s in (-1, 1):                                                  # along the sides of the middle part
        p, o = (AX + s * (WM - 0.1), YM + 0.4), (AX + s * (WM - 0.1), YW - 0.6)
        with k.along(*((p, o) if s > 0 else (o, p))) as L, k.use("stone"):
            baluster_row(k, 0.2, L, 0.3, z, h, strip=True)
    for s in (-1, 1):                                                  # small gables over the wings
        with k.at(AX + s * 26.9, YW + 0.1):
            pinnacle(k, 0, 0.3, 27.9, 1.1)
            for o in (-1.75, 1.75):
                pinnacle(k, o, 0.3, 26.9, 0.45)
            with k.use("stone"), k.at(0, 0.45):
                half = [(2.3, z - 0.1), (2.3, z + 0.9), (1.75, z + 1.0), (1.6, z + 1.5), (1.05, z + 1.6), (0.9, z + 2.2), (0.0, z + 2.3)]
                gable = Polygon(half + [(-x, y) for x, y in half[-2::-1]])
                holes = [s8.box_poly(s1 * 1.05 - 0.33, z + 0.3, s1 * 1.05 + 0.33, z + 1.0) for s1 in (-1, 1)]
                k.plate(gable.difference(shapely.union_all(holes)) if k.lod == 0 else gable, 0.25)
                with k.use("relief"):
                    for s1 in (-1, 1):
                        d.vine(k, [(s1 * u, v) for u, v in d.spiral(2.0, z + 1.2, 0.26, 0.04, 260, -130, 8)][::s1], 0.1, 0.1)
                        d.vine(k, [(s1 * u, v) for u, v in d.spiral(1.2, z + 1.85, 0.26, 0.04, 260, -130, 8)][::s1], 0.1, 0.1)


# ---- wings, sides, back -----------------------------------------------------------------------------------------------------------------------------

def ground(k, L, places, ovals=(), small=(), z1=S1, rich=True, flat=False):
    """Stone ground floor with a mezzanine: wide arched shop windows, oval and small windows. Wall frame from 0 to L."""
    n = 9 if k.lod == 0 and rich else 5 if k.lod == 0 else 4
    if k.lod == 2 or flat and k.lod == 0:
        with k.use("ashlar"):
            k.face([(0, 0, -1.5), (L, 0, -1.5), (L, 0, z1), (0, 0, z1)])
        q.panes(k, [(x, 0.2, 3.2, 4.2) for x in places], -0.07, "shop_far")
        q.panes(k, [(x, 6.6, 1.15, 1.5) for x in (*small, *ovals)], -0.07)
        return
    front = s8.box_poly(0, -1.5, L, z1)
    rings = [Polygon(q.arch_line(x, -1.6, 3.2, 2.02, n)) for x in places]
    ellipse = lambda x, a, b: Polygon([(x + a * math.cos(t), 7.45 + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13 if k.lod == 0 else 7)[:-1]])
    shops = [Polygon(q.arch_line(x, -1.6, 3.2, 1.75, n)) for x in places]
    groups = [(o, [(p, "window")]) for p, o in zip(shops, rings)]
    upper = [(ellipse(x, 1.05, 0.86), [(ellipse(x, 0.85, 0.66), "window")]) for x in ovals] + [(s8.box_poly(x - 0.8, 6.35, x + 0.8, 8.35), [rect(x, 6.6, 1.15, 1.5)]) for x in small]
    holes = shapely.union_all([o for o, _ in upper]) if upper else Polygon()
    q.pieced_wall(k, front.difference(holes), groups, [s8.box_poly(0, -1.5, L, 0.6), s8.box_poly(0, BASE, L, z1)], "ashlar", 0.4, glass="shop" if k.lod == 0 and rich else "shop_far", reveal="stone")
    with k.use("stone"):
        for o, panes in upper:
            k.wall(1, 1, panes, 0.3, outline=o, glass="glass", reveal="stone")
        for x, p in zip(places, shops):
            ring = Polygon(q.arch_line(x, 0.6, 3.2, 2.02, n)).difference(p)
            if rich or k.lod:
                s8.relief(k, ring, 0.08 if k.lod == 0 else 0.11)
            else:
                with k.at(0, -0.08):
                    q.plane(k, ring)
            if k.lod == 0 and rich:
                with k.at(0, 0.1):
                    shop_front(k, p.intersection(s8.box_poly(x - 2, 0.05, x + 2, 9)), x, 3.0, (-0.62, 0.62))
                with k.use("relief"):
                    d.beads(k, q.arc(x, 3.2, 1.89, 1.89, 0, 180, 12), 0.24, 0.09, 0.08, y=-0.08, n=4, long=0.1)
                    d.mask(k, x, 5.1, 0.4, 0.56, 0.3)
        if k.lod == 0 and rich:
            for x in small:
                s8.relief(k, s8.box_poly(x - 0.8, 6.35, x + 0.8, 8.35).difference(s8.box_poly(x - 0.575, 6.6, x + 0.575, 8.1)), 0.07)
            for x in ovals:
                q.oval_ring(k, x, 7.45, 0.85, 0.66, 0.2, 0.08, 12)
                with k.use("relief"):
                    for s in (-1, 1):
                        d.vine(k, [(x + s * (u - x), v) for u, v in d.spiral(x + 1.2, 6.9, 0.22, 0.03, 120, 460, 8)][::s], 0.08, 0.08)
        with q.keep(k):
            edges = sorted([0.0, L, *(x - 2.02 for x in places), *(x + 2.02 for x in places)])
            for a, b in zip(edges[::2], edges[1::2]):
                if b - a > 0.2:
                    s8.block(k, a, b, -1.5, 0.6, 0.12)


def small_balcony(k, x, z, w, out):
    with k.use("stone"), q.keep(k):
        k.box(2 * w, out, 0.24, x, -out / 2, z - 0.24, bottom=True)
        if k.lod == 0:
            k.box(2 * w + 0.12, out + 0.06, 0.08, x, -out / 2 - 0.03, z - 0.1, bottom=True)
        for s in (-1, 1):
            if k.lod == 0:
                d.leafy_console(k, x + s * w * 0.6, z - 1.0, 0.24, 0.76, out * 0.8)
            else:
                k.box(0.24, out * 0.7, 0.5, x + s * w * 0.6, -out * 0.35, z - 0.74, bottom=True)
            with k.along((x + s * (w - 0.1), -out), (x + s * (w - 0.1), 0)) if s > 0 else k.along((x - w + 0.1, 0), (x - w + 0.1, -out)) as L:
                baluster_row(k, 0, L, 0.1, z, 0.85, strip=True)
        baluster_row(k, x - w, x + w, -out + 0.1, z, 0.85, 0.36)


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
            storeys(k, 0, L, items, [(0, 0.95), (3.8 + step / 2 - 0.4, 3.8 + step / 2 + 0.4), (L - 3.8 - step / 2 - 0.4, L - 3.8 - step / 2 + 0.4), (L - 0.95, L)], rich=False, flat=i == 1)
            ground(k, L, xs, xs[1:-1:2], [xs[0], *xs[2:-1:2], xs[-1]], rich=False, flat=i == 1)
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
    """Steep roof over a corner of the middle part with an open lantern of sheet metal in two stages."""
    x, y = AX + s * 13.35, -20.05
    pyramid(k, x, y, 3.55, EAVE + 0.2, 0.9, 32.4)
    with q.keep(k), k.at(x, y):
        with k.use("zinc"):
            if k.lod == 2:
                k.lathe([(1.25, 32.35), (1.0, 33.5), (1.1, 36.1), (0.5, 36.3), (0.45, 37.4), (0.0, 39.2)], 4, a0=45, a1=405, crease=5)
                return
            k.box(2.3, 2.3, 0.3, 0, 0, 32.35, bottom=True)
            k.box(2.5, 2.5, 0.1, 0, 0, 32.57, bottom=True)
            for i in range(4):
                with k.at(0, 0, 0, yaw=90 * i):
                    with k.use("lace"):
                        k.face([(-1.05, -1.05, 32.65), (1.05, -1.05, 32.65), (1.05, -1.05, 33.4), (-1.05, -1.05, 33.4)])
                    k.box(2.2, 0.14, 0.1, 0, -1.05, 33.4, bottom=True)
                    k.lathe([(0.1, 32.65), (0.1, 33.55), (0.0, 34.25)], 4, -1.05, -1.05, crease=5)
                    with k.at(-0.72, -0.72):
                        k.wall(1.44, 3.55, [(Polygon(q.arch_line(0.72, 33.3, 34.7, 0.42, 6 if k.lod == 0 else 3)), "door")], 0.22, 0, 32.65, door="dark")
                        if k.lod == 0:
                            q.moulding(k, q.arc(0.72, 34.7, 0.42, 0.42, 0, 180, 6), [(0.0, 0.0), (-0.07, 0.08), (-0.14, 0.0)])
                            d.shell(k, 0.72, 35.3, 0.3, 0.1, n=5)
                            s8.block(k, -0.06, 1.5, 35.25, 35.35, 0.08)
                    k.lathe([(0.11, 33.0), (0.08, 35.2), (0.13, 35.35), (0.12, 36.2), (0.0, 37.1)], 5, -0.76, -0.76)
                    if k.lod == 0:                                     # second stage: four small arches
                        with k.at(-0.42, -0.42):
                            k.wall(0.84, 1.1, [(Polygon(q.arch_line(0.42, 36.5, 36.95, 0.24, 5)), "door")], 0.14, 0, 36.3, door="dark")
                        k.lathe([(0.07, 36.3), (0.05, 37.4), (0.0, 37.95)], 4, -0.46, -0.46, crease=5)
            k.box(1.75, 1.75, 0.22, 0, 0, 36.05, bottom=True)
            k.lathe([(0.0, 36.27), (0.95, 36.27), (0.62, 36.45), (0.44, 36.5), (0.44, 37.35), (0.56, 37.42), (0.5, 37.6), (0.26, 37.95), (0.1, 38.2), (0.14, 38.35), (0.05, 38.45), (0.04, 39.2), (0.0, 39.9)] if k.lod else
                    [(0.58, 37.38), (0.5, 37.68), (0.1, 38.12), (0.14, 38.3), (0.04, 38.42), (0.0, 39.9)], 6 if k.lod == 0 else 4, crease=35)
            if k.lod == 0:
                k.box(1.1, 1.1, 0.12, 0, 0, 37.3, bottom=True)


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
            if k.lod == 0:
                with k.at(x, y - 0.3, z + 0.5, pitch=90):
                    k.lathe([(0.5, -0.6), (0.52, 0.0), (0.42, 0.06), (0.34, -0.06)], 9, crease=40)
                k.box(0.9, 0.5, 0.35, x, y + 0.1, z - 0.2, bottom=True)
                k.lathe([(0.06, z + 1.0), (0.04, z + 1.1), (0.08, z + 1.2), (0.0, z + 1.5)], 5, x, y - 0.1)
            else:
                k.box(1.0, 0.5, 1.0, x, y + 0.2, z, bottom=True)
        else:
            k.box(1.1, 0.8, 1.7, x, y + 0.2, z, bottom=True)
            k.lathe([(0.0, z + 1.7), (0.72, z + 1.7), (0.0, z + 2.9)] if k.lod else [(0.0, z + 1.82), (0.72, z + 1.82), (0.4, z + 2.25), (0.12, z + 2.75), (0.05, z + 2.9), (0.08, z + 3.0), (0.0, z + 3.4)], 4, x, y + 0.2, a0=45, a1=405, crease=5)
            if k.lod == 0:
                with k.at(x, y - 0.2):
                    k.box(1.34, 0.3, 0.12, 0, 0.0, z + 1.7, bottom=True)
                    k.box(1.3, 0.26, 0.12, 0, 0.0, z - 0.04, bottom=True)
                    for s in (-1, 1):
                        s8.block(k, s * 0.44 - 0.09, s * 0.44 + 0.09, z + 0.08, z + 1.7, 0.1)
                    d.shell(k, 0, z + 1.84, 0.42, 0.12, n=5)
                    q.moulding(k, q.arc(0, z + 1.1, 0.3, 0.3, 0, 180, 4), [(0.0, 0.0), (-0.05, 0.08), (-0.1, 0.0)])
    with k.use("dark"):
        if k.lod == 0 and not round_:
            with k.at(x, y - 0.21):
                g7.plane(k, Polygon(q.arch_line(0, z + 0.5, z + 1.1, 0.3, 5)), 0.0)
        else:
            h = 0.34
            k.face([(x + h * math.cos(a), y - (0.24 if k.lod == 0 else 0.06 if round_ else 0.21), z + (0.5 if round_ else 0.95) + h * (1 if round_ else 1.5) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)[:-1]])


def roofs(k):
    e, r = EAVE + 0.3, RIDGE
    (a, b, c, c4) = CORNERS
    inner = Polygon([*CORNERS]).buffer(-INSET, join_style=2)
    ring = list(inner.exterior.coords)[:-1]
    near = lambda p: min(ring, key=lambda t: math.dist(p, t))
    ia, ib, ic, id_ = (near(p) for p in (a, b, c, c4))
    with k.use("slate"):
        for p, o, u, v in ((a, b, ib, ia), (b, c, ic, ib), (c, c4, id_, ic)):
            k.face([(*p, e), (*o, e), (*u, r), (*v, r)])
        for s, p, v in ((-1, c4, id_), (1, a, ia)):                     # over the wings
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
            k.lathe([(0.2, z1 + 0.4), (0.2, z1 + 1.5), (0.1, z1 + 1.6), (0.18, z1 + 1.85), (0.05, z1 + 2.05), (0.04, z1 + 2.9), (0.0, z1 + 3.3)], 6, AX + s * hi, y1)
            if k.lod == 0:
                with k.at(AX + s * hi, y1):
                    for z in (2.3, 2.7):
                        for t_ in (-1, 1):
                            d.ribbon(k, [(t_ * u, z1 + z + v) for u, v in ((0.02, 0.0), (0.16, 0.04), (0.26, 0.16), (0.2, 0.26))], 0.06)
        if k.lod == 0:                                                 # crest: two scrolls back to back in every field, a lily on the upper rail
            with k.at(AX - hi, y1):
                m = 24
                w = 2 * hi / m
                for i in range(m):
                    x, sgn = w * (i + 0.5), 1 if i % 2 else -1
                    d.ribbon(k, [(x + sgn * (a - x), b) for a, b in d.spiral(x - 0.02, z1 + 0.95, 0.2, 0.06, 200, -110, 4)], 0.06)
                    d.ribbon(k, [(x - sgn * (a - x), b) for a, b in d.spiral(x - 0.02, z1 + 0.68, 0.18, 0.06, 20, -280, 4)], 0.06)
                    d.ribbon(k, [(x + w / 2, z1 + 0.45), (x + w / 2, z1 + 1.3)], 0.05)
                    d.ribbon(k, [(x + w / 2, z1 + 1.34), (x + w / 2, z1 + 1.78)], 0.1)
                    d.ribbon(k, [(x + w / 2 - 0.15, z1 + 1.58), (x + w / 2 - 0.08, z1 + 1.44), (x + w / 2 + 0.08, z1 + 1.44), (x + w / 2 + 0.15, z1 + 1.58)], 0.05)
            k.box(2 * hi, 0.08, 0.08, AX, y1, z1 + 0.45, bottom=True)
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
            with k.use("zinc"):
                k.box(1.5, 1.5, 0.25, x, y, 31.95, bottom=True)
                k.lathe([(0.12, 32.2), (0.0, 34.0)], 4, x, y, crease=5)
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
