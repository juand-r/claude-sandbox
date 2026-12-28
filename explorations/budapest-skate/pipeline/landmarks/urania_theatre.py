"""Urania National Film Theatre, Rakoczi ut 21 (Henrik Schmahl, 1896): grey and white front with Venetian and Moorish arches.

Origin: middle of the map piece; -y looks to Rakoczi ut (north-north-west); z = 0 is the terrain, the pavement is level (0.1 m).
Measured in one nearly frontal photograph (published 2020) with a fitted camera; the width of the map (27.0 m) gives the scale. Errors 1 to 3 pixels of 960, two points 5 and 6.
Guessed: everything behind the front. The aerial photograph shows flat pale roofs round a courtyard of about 7 x 7 m, which are made; walls and windows of the courtyard are free.
The two lines of letters on the front (names of the cinema and the university) are signs of today and are left out.

    python landmarks/urania_theatre.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from kit import rect
from kit.kit import preview
import shared_g7 as g7
import shared_group8 as s8
import shared_known_quarter as q

E, N, FRONT = 1876.1, -293.0, 341.0
AX, Y, HW = -0.1, -12.0, 13.5                  # axis, plane and half width of the front
GROUPS, SINGLE = (-6.55, 0.0, 6.55), 11.1      # axes of the groups of three arches and of the single windows
FLOOR = {"A": 5.05, "B": 10.53, "C": 15.17, "D": 19.1}                     # foot of the openings of the four upper storeys
TRIO = {"B": ((-1.5, 0.46, 13.13), (0, 0.72, 13.4), (1.5, 0.46, 13.13)),   # (distance from the axis, half width, crown) of the arches of a group
        "C": ((-1.32, 0.5, 17.35), (0, 0.5, 17.35), (1.32, 0.5, 17.35)),
        "D": ((-1.32, 0.52, 21.28), (0, 0.52, 21.28), (1.32, 0.52, 21.28))}
ONE = {"A": (0.52, 8.08), "B": (0.55, 13.18), "C": (0.52, 17.36), "D": (0.52, 21.2)}                                  # (half width, crown) of the single windows
BIG = [(2.3, 5.0), (2.3, 6.75), (2.12, 7.3), (1.7, 7.78), (1.2, 8.08), (0.7, 8.25), (0.3, 8.4), (0.0, 8.55)]          # right half of the large arch of the first floor
FRIEZE, CORNICE, ATTIC = 22.45, 25.05, 26.7
SLAB, LINTEL = 4.85, 3.86                      # balcony slab from here to 5.05; lintel of the three glass walls
YARD = s8.box_poly(-1.5, 0.0, 5.5, 7.0)


def materials(k):
    k.material("plaster", "#b5b5b9", vary=0.05)
    k.material("grey", "#79766f", vary=0.06)
    k.material("carved", "#827f78", pattern="diamond", size=(0.3, 0.3), color2="#6f6c65", color3="#5d5a54", vary=0.05)
    k.material("lace", "#aaa79f", pattern="lattice", size=(0.36, 0.36), color2="#55524c", line=0.12)
    k.material("glass", "#2a333c", rough=0.1, kind="window", pattern="panes", size=(0.5, 1.5), color2="#54201a", line=0.07, lit=0.35)
    k.material("inside", "#8d8a84", vary=0.05)
    k.material("stone", "#a79c8a", vary=0.06)
    k.material("foyer", "#2a2322", rough=0.12, kind="window", pattern="panes", size=(0.94, 1.32), color2="#54170f", line=0.14, lit=0.9)
    k.material("red", "#54170f", rough=0.5)
    k.material("wood", "#5d3b1b", pattern="planks", size=(0.38, 1.6), color2="#482c13", vary=0.08, line=0.02)
    k.material("gold", "#8a7238", rough=0.5, metal=0.2)
    k.material("blue", "#28475d", rough=0.6)
    k.material("case", "#262c2d", rough=0.1, kind="window", lit=0.7)
    k.material("grille", "#6e5527", pattern="lattice", size=(0.2, 0.2), color2="#2c241a", line=0.05)
    k.material("sheet", "#8b8e90", rough=0.5, metal=0.3)
    k.material("roof", "#96968f", vary=0.06)
    k.material("yard", "#b5ae9e", vary=0.08)
    k.material("floor", "#8b867d", pattern="paving", size=(0.6, 0.6), color2="#716c64", vary=0.06, line=0.008)
    k.material("lantern", "#ffdfa6", kind="light", lit=0.8)


def arch(cx, foot, crown, half, n):
    return Polygon(q.arch_line(cx, foot, crown - half, half, n))


def sym(cx, half):
    """Shape from its right half [(distance from the axis, height), ...] from below upward."""
    return Polygon([(cx + x, z) for x, z in half] + [(cx - x, z) for x, z in half[::-1]]).buffer(0)


def trio(cx, storey, n):
    """Opening of three arches on slim columns: one hole below the springing."""
    a = TRIO[storey]
    parts = [arch(cx + o, FLOOR[storey], c, h, n) for o, h, c in a]
    low = min(c - h for o, h, c in a) - 0.03
    return shapely.union_all(parts + [s8.box_poly(cx + a[0][0] - a[0][1], FLOOR[storey], cx + a[2][0] + a[2][1], low)])


def teeth(k, line, centre, step=0.2, d=0.13):
    """Row of small points along an arch, one triangle each."""
    if k.lod:
        return
    ln = LineString(line)
    m = max(4, round(ln.length / step))
    c = np.array(centre, float)
    at = lambda i: np.array(ln.interpolate(i / (2 * m), normalized=True).coords[0])
    for i in range(m):
        a, b, e = at(2 * i), at(2 * i + 1), at(2 * i + 2)
        t = b + (c - b) / np.linalg.norm(c - b) * d
        tri = [a, t, e]
        if (t[0] - a[0]) * (e[1] - a[1]) - (t[1] - a[1]) * (e[0] - a[0]) < 0:
            tri = tri[::-1]
        k.face([(p[0], 0.0, p[1]) for p in tri])


def arch_teeth(k, cx, crown, half):
    s = crown - half
    teeth(k, [(cx + half * math.cos(a), s + half * math.sin(a)) for a in np.linspace(0, math.pi, 13)], (cx, s))


def column(k, x, z0, z1, r=0.085):
    n = 7 if k.lod == 0 else 4
    k.lathe([(r * 1.5, z0), (r * 1.4, z0 + 0.12), (r, z0 + 0.18), (r * 0.9, z1 - 0.28), (r * 1.6, z1 - 0.1)] if k.lod == 0 else [(r, z0), (r, z1)], n, x, 0.14)
    if k.lod == 0:
        k.box(r * 3.4, r * 3.4, 0.12, x, 0.14, z1 - 0.1, bottom=True)


def parapet(k, x, half, foot=18.42):
    """Low stone railing with a net pattern before a group of windows, on a slab with brackets."""
    with q.keep(k), k.use("grey"):
        s8.block(k, x - half, x + half, foot, FLOOR["D"], 0.2)
        s8.block(k, x - half - 0.2, x + half + 0.2, foot - 0.17, foot, 0.38)
        if k.lod == 0:
            for o in np.linspace(-half + 0.1, half - 0.1, 2 if half < 1.5 else 4):
                s8.block(k, x + o - 0.12, x + o + 0.12, foot - 0.5, foot - 0.17, 0.26)
    with k.use("lace"):
        m = 1 if half < 1.5 else 3
        for i in range(m):
            w = 2 * half / m
            a = x - half + w * i
            k.face([(a + 0.12, -0.215, foot + 0.07), (a + w - 0.12, -0.215, foot + 0.07), (a + w - 0.12, -0.215, FLOOR["D"] - 0.08), (a + 0.12, -0.215, FLOOR["D"] - 0.08)])


FRAME = {("D", 3): [(2.07, 19.1), (2.07, 20.9), (1.93, 21.3), (1.6, 21.55), (1.1, 21.72), (0.6, 21.88), (0.28, 22.05), (0.12, 22.2), (0.0, 22.42)],
         ("D", 1): [(0.75, 19.1), (0.75, 20.95), (0.66, 21.3), (0.45, 21.58), (0.2, 21.75), (0.1, 21.85), (0.0, 22.05)],
         ("C", 3): [(2.1, 15.17), (2.1, 18.06)], ("C", 1): [(0.81, 15.17), (0.81, 18.06)],
         ("A", 3): [(2.67, 4.95), (2.67, 6.85), (2.5, 7.4), (2.2, 7.8), (1.75, 8.13), (1.2, 8.42), (0.8, 8.55), (0.5, 8.7), (0.2, 8.9), (0.1, 9.1), (0.0, 9.4)],
         ("A", 1): [(0.84, 4.95), (0.84, 7.5), (0.7, 7.95), (0.45, 8.25), (0.2, 8.4), (0.1, 8.5), (0.0, 8.75)]}


def band_shape(n, holes=True):
    """Grey band of the second floor with the arches that rise above it."""
    parts = [s8.box_poly(-HW, FLOOR["B"], HW, 12.6)]
    for c in GROUPS:
        parts += [arch(c, 12.4, 13.75, 1.0, n), arch(c - 1.5, 12.4, 13.42, 0.72, n), arch(c + 1.5, 12.4, 13.42, 0.72, n), Polygon([(c - 0.14, 13.6), (c + 0.14, 13.6), (c, 14.05)])]
    for s in (-1, 1):
        c = s * SINGLE
        parts += [arch(c, 12.4, 13.57, 0.82, n), Polygon([(c - 0.12, 13.5), (c + 0.12, 13.5), (c, 13.9)])]
    p = shapely.union_all(parts)
    if holes:
        p = p.difference(shapely.union_all([*(trio(c, "B", n) for c in GROUPS), *(arch(s * SINGLE, FLOOR["B"], ONE["B"][1], ONE["B"][0], n) for s in (-1, 1))]))
    return p


def upper(k):
    """The four upper storeys."""
    n = 8 if k.lod == 0 else 4
    big = [sym(c, BIG) for c in GROUPS]
    # The walls round the openings are grey pieces a little larger than the frames before them; the white wall lies between them (see q.plain_wall)
    band = band_shape(n, holes=False)
    raised, frames = [band], [q.around(band, 0.02)]
    with k.use("grey"):
        for x, m in [*((c, 3) for c in GROUPS), (-SINGLE, 1), (SINGLE, 1)]:
            for t in "ACD":
                raised.append(sym(x, FRAME[t, m]))
                frames.append(q.around(raised[-1], 0.02))
                hole = sym(x, BIG) if (t, m) == ("A", 3) else trio(x, t, n) if m == 3 else arch(x, FLOOR[t], ONE[t][1], ONE[t][0], n)
                k.wall(1, 1, [(hole, "open" if m == 3 else "window")], 0.3 if m == 1 else 0.5 if t == "A" else 0.95, outline=frames[-1], glass="glass", reveal="grey" if t == "A" else "inside")
        k.wall(1, 1, [(trio(c, "B", n), "open") for c in GROUPS], 0.95, outline=frames[0].intersection(s8.box_poly(-9.6, 9, 9.6, 15)), reveal="inside")
        for s in (-1, 1):
            a, b = sorted((s * 9.6, s * HW))
            k.wall(1, 1, [(arch(s * SINGLE, FLOOR["B"], ONE["B"][1], ONE["B"][0], n), "window")], 0.3, outline=frames[0].intersection(s8.box_poly(a, 9, b, 15)), glass="glass", reveal="inside")
    raised += [s8.box_poly(-HW, a, HW, b) for a, b in ((18.06, FLOOR["D"] - 0.04), (FLOOR["C"] - 0.6, FLOOR["C"]), (FLOOR["B"] - 0.6, FLOOR["B"]))]
    raised += [quoin(s) for s in (-1, 1)] if k.lod < 2 else []
    q.plain_wall(k, s8.box_poly(-HW, 5.05, HW, FRIEZE), raised, "plaster", frames, "grey")
    for c in GROUPS:                                                   # walls behind the arches
        with k.at(c, 0.95), k.use("inside"):
            for t in "BCD":
                w = TRIO[t][2][0] + TRIO[t][2][1]
                k.wall(1, 1, [(arch(o, FLOOR[t], crown - 0.42, h - 0.05, n - 3 if k.lod == 0 else 3), "window") for o, h, crown in TRIO[t]], 0.08, outline=s8.box_poly(-w, FLOOR[t], w, max(x[2] for x in TRIO[t])), glass="glass")
        with k.at(c, 0.5), k.use("grey"):
            ops = [(arch(0, 5.0, 7.9, 0.98, n), "window"), (arch(-1.7, 5.0, 7.45, 0.4, n - 2), "window"), (arch(1.7, 5.0, 7.45, 0.4, n - 2), "window")]
            k.wall(1, 1, ops, 0.14, outline=s8.box_poly(-2.3, 5.0, 2.3, 8.55), glass="glass")
            for o in (-1.15, 1.15):
                s8.block(k, o - 0.13, o + 0.13, 5.0, 6.9, 0.12)
    with k.use("grey"):
        for x, m in [*((c, 3) for c in GROUPS), (-SINGLE, 1), (SINGLE, 1)]:
            for t in "ACD":
                hole = sym(x, BIG) if (t, m) == ("A", 3) else trio(x, t, n) if m == 3 else arch(x, FLOOR[t], ONE[t][1], ONE[t][0], n)
                shape = sym(x, FRAME[t, m]).difference(hole)
                s8.relief(k, shape, 0.1) if k.lod == 0 else g7.plane(k, shape, -0.08)
            if m == 3:
                for t in "BCD":
                    top = min(c - h for o, h, c in TRIO[t])
                    for o in ((-0.66, 0.66) if t != "B" else (-0.88, 0.88)):
                        column(k, x + o, FLOOR[t], top)
        band = band_shape(n)
        s8.relief(k, band, 0.1) if k.lod == 0 else g7.plane(k, band, -0.08)
        if k.lod == 0:
            with k.at(0, -0.09):
                for c in GROUPS:
                    for t in "BCD":
                        for o, h, crown in TRIO[t]:
                            arch_teeth(k, c + o, crown, h)
                    right = BIG[1:]
                    teeth(k, [(c + x, z) for x, z in right] + [(c - x, z) for x, z in right[-2::-1]], (c, 6.0), 0.22, 0.14)
                for s in (-1, 1):
                    for t in "ABCD":
                        arch_teeth(k, s * SINGLE, ONE[t][1], ONE[t][0])
            for c in (-SINGLE, SINGLE):                                # columns beside the single windows of the second floor
                for o in (-0.7, 0.7):
                    s8.block(k, c + o - 0.08, c + o + 0.08, FLOOR["B"], 12.55, 0.18)
            for a, b in ((-4.25, -2.35), (2.35, 4.25), (-13.1, -12.1), (-10.2, -9.1), (9.1, 10.2), (12.1, 13.1)):       # panels with figures
                s8.block(k, a, b, 10.75, 12.15, 0.15)
                with k.use("carved"):
                    s8.block(k, a + 0.16, b - 0.16, 10.9, 12.0, 0.18)
    for x in GROUPS:
        parapet(k, x, 2.12)
    for s in (-1, 1):
        parapet(k, s * SINGLE, 0.9)


def quoin(s):
    """Outline of the corner stones on the side s"""
    line, z, i = [(s * HW, SLAB)], SLAB, 0
    while z < FRIEZE - 0.05:
        top = min(z + 0.46, FRIEZE)
        w = 0.95 if i % 2 else 0.55
        line += [(s * (HW - w), z), (s * (HW - w), top)]
        z, i = top, i + 1
    return Polygon([*line, (s * HW, FRIEZE)]).buffer(0)


def quoins(k):
    with k.use("grey"):
        for s in (-1, 1):
            g7.plane(k, quoin(s), -0.03)


def strings(k):
    with q.keep(k):
        with k.use("grey"):
            s8.block(k, -HW, HW, 18.06, FLOOR["D"] - 0.04, 0.05)
            for z in (FLOOR["C"], FLOOR["B"]):
                s8.block(k, -HW, HW, z - 0.13, z, 0.2)
        with k.use("carved"):
            for z in (FLOOR["C"], FLOOR["B"]):
                s8.block(k, -HW, HW, z - 0.6, z - 0.13, 0.1)
            s8.block(k, -HW, HW, FRIEZE, 24.25, 0.1)
        path = [(-HW, 1.4), (-HW, 0.0), (HW, 0.0), (HW, 1.4)]
        with k.use("grey"):
            k.sweep([(0.0, 24.2), (0.3, 24.3), (0.34, 24.62), (0.85, 24.72), (0.95, 24.95), (1.0, CORNICE)] if k.lod == 0 else [(0.0, 24.2), (0.35, 24.6), (0.85, 24.72), (1.0, CORNICE)], path, caps=True)
            if k.lod == 0:
                s8.dentils(k, [(-HW, 0.0), (HW, 0.0)], 0.62, 0.24, 0.42, 0.3, 24.36)
                s8.dentils(k, [(-HW, 0.0), (HW, 0.0)], 0.5, 0.24, 0.12, 0.3, 23.25)
        with k.use("sheet"):
            k.sweep([(1.0, CORNICE), (-0.4, CORNICE + 0.2)], path)
        with k.use("plaster"):
            k.box(2 * HW - 0.1, 0.5, ATTIC - CORNICE - 0.05, 0, 0.6, CORNICE + 0.05)
    if k.lod == 0:
        with k.use("sheet"), k.at(0, 0.4):
            leaf = Polygon([(-0.18, 0), (0.18, 0), (0.15, 0.12), (0.28, 0.26), (0.12, 0.4), (0.0, 0.56), (-0.12, 0.4), (-0.28, 0.26), (-0.15, 0.12)])
            for i in range(21):
                k.plate(shapely.affinity.translate(leaf, -12.9 + 1.29 * i, ATTIC), 0.05)


def balcony(k):
    d = 1.15
    with q.keep(k), k.use("stone"):
        k.box(2 * HW - 0.5, d, 0.2, 0, -d / 2, SLAB, bottom=True)
        k.box(24.7, 0.18, 0.1, 0, -d + 0.1, 5.8, bottom=True)
        if k.lod == 0:
            for x in (-12.25, -9.6, -8.4, -4.7, -1.9, 1.9, 4.7, 8.4, 9.6, 12.25):
                k.box(0.3, 0.2, 0.78, x, -d + 0.1, 5.05)
        for x in (-12.0, -10.1, -8.97, -4.05, -2.52, 2.52, 4.05, 8.97, 10.1, 12.0):
            k.box(0.26, 0.85, 0.3, x, -0.42, SLAB - 0.3, bottom=True)
            if k.lod == 0:
                k.box(0.22, 0.45, 0.32, x, -0.22, SLAB - 0.62, bottom=True)
    with k.use("lace"):
        a, b, y, z0, z1 = -12.35, 12.35, -d + 0.03, 5.05, 5.82
        k.face([(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)])
        k.face([(b, y + 0.12, z0), (a, y + 0.12, z0), (a, y + 0.12, z1), (b, y + 0.12, z1)])
        for s in (-1, 1):
            f = [(s * b, y, z0), (s * b, 0, z0), (s * b, 0, z1), (s * b, y, z1)]
            k.face(f)
            k.face(f[::-1])


def ground(k):
    """Ground floor: three deep glass walls, two wooden doors, show cases between painted columns."""
    halls = [(-6.5, 4.7), (0.03, 4.78), (6.55, 4.72)]
    with k.use("stone"):
        k.wall(1, 1, [rect(x, -1.6, w, LINTEL + 1.6, "open") for x, w in halls], 1.0, outline=s8.box_poly(-9.6, -1.5, 9.6, SLAB))
        for s in (-1, 1):
            a, b = sorted((s * 9.6, s * HW))
            k.wall(1, 1, [rect(s * 11.2, 0.06, 1.5, 3.02, "door")], 0.45, outline=s8.box_poly(a, -1.5, b, SLAB), door="wood")
        piers = ((-HW, -11.95), (-10.45, -8.85), (-4.15, -2.36), (2.42, 4.19), (8.91, 10.45), (11.95, HW))
        with q.keep(k):
            for a, b in piers:
                s8.block(k, a, b, -1.5, 0.5, 0.1)
        for a, b in ((-HW, -8.85), piers[2], piers[3], (8.91, HW)):
            s8.block(k, a, b, 3.44, 3.62, 0.18)
    for x, w in halls:
        with k.at(x, 1.0):
            with k.use("foyer"):
                k.face([(-w / 2, 0, 0.08), (w / 2, 0, 0.08), (w / 2, 0, LINTEL), (-w / 2, 0, LINTEL)])
            with k.use("red"), q.keep(k):
                s8.block(k, -w / 2, w / 2, 2.58, 2.76, 0.1)
        with k.use("floor"):
            k.flat([(x - w / 2, -0.05), (x + w / 2, -0.05), (x + w / 2, 1.0), (x - w / 2, 1.0)], 0.1)
    if k.lod == 0:
        for x, w in halls:
            k.lamp(x, 0.4, 3.6, 9)
    for a, b in ((-13.0, -12.1), (-10.2, -9.3), (-3.75, -2.78), (2.8, 3.78), (9.3, 10.2), (12.1, 13.0)):
        with k.use("gold"):
            s8.block(k, a - 0.05, b + 0.05, 0.5, 3.42, 0.12)
        for mat, z0, z1, y in (("case", 0.6, 2.46, -0.135), ("wood", 2.6, 3.34, -0.13), ("grille", 2.6, 3.34, -0.15)):
            with k.use(mat):
                k.face([(a + 0.03, y, z0), (b - 0.03, y, z0), (b - 0.03, y, z1), (a + 0.03, y, z1)])
    n = 8 if k.lod == 0 else 4
    for x in (-13.22, -8.97, -4.0, -2.52, 2.57, 4.05, 9.03, 13.22):
        with k.use("blue"), q.keep(k):
            k.lathe([(0.12, 0.75), (0.12, 3.0)], n, x, -0.1)
        with k.use("gold"):
            k.lathe([(0.17, 0.5), (0.17, 0.62), (0.12, 0.8)], n, x, -0.1)
            k.lathe([(0.12, 2.98), (0.14, 3.2), (0.2, 3.44)], n, x, -0.1)


def far(k):
    """Front for the far level: plain shapes before one wall."""
    with k.use("plaster"):
        k.face([(-HW, 0, SLAB), (HW, 0, SLAB), (HW, 0, FRIEZE), (-HW, 0, FRIEZE)])
    with k.use("stone"):
        k.face([(-HW, 0, -1.5), (HW, 0, -1.5), (HW, 0, SLAB), (-HW, 0, SLAB)])
    q.panes(k, [(-6.5, 0.1, 4.7, 3.76), (0, 0.1, 4.7, 3.76), (6.5, 0.1, 4.7, 3.76)], -0.06, "foyer")
    q.panes(k, [(-11.2, 0.1, 1.5, 3.0), (11.2, 0.1, 1.5, 3.0)], -0.06, "wood")
    with k.use("grey"):
        k.face([(-HW, -0.06, FLOOR["B"]), (HW, -0.06, FLOOR["B"]), (HW, -0.06, 12.6), (-HW, -0.06, 12.6)])
        for c in GROUPS:
            for w, z0, z1, top in ((2.67, 5.8, 7.0, 9.0), (2.2, 12.6, 12.9, 13.8), (2.1, 15.17, 18.06, None), (2.1, 18.06, 21.0, 22.1)):
                k.face([(c - w, -0.07, z0), (c + w, -0.07, z0), (c + w, -0.07, z1), *([(c, -0.07, top)] if top else []), (c - w, -0.07, z1)])
        for s in (-1, 1):
            for z0, z1 in ((5.8, 8.5), (12.6, 13.6), (15.17, 21.8)):
                k.face([(s * SINGLE - 0.8, -0.07, z0), (s * SINGLE + 0.8, -0.07, z0), (s * SINGLE + 0.8, -0.07, z1), (s * SINGLE - 0.8, -0.07, z1)])
    q.panes(k, [*((c, z, w, h) for c in GROUPS for z, w, h in ((5.8, 4.4, 2.0), (10.6, 3.9, 2.4), (15.2, 3.6, 1.9), (19.15, 3.6, 1.8))),
                *((s * SINGLE, z, 1.0, h) for s in (-1, 1) for z, h in ((5.8, 1.9), (10.6, 2.4), (15.2, 1.9), (19.15, 1.8)))], -0.13)


def behind(k):
    """Walls to the neighbours and the back, flat roofs, courtyard."""
    ring = [(AX + HW, -12.0), (13.58, 10.99), (5.27, 11.47), (4.78, 4.2), (-3.59, 4.49), (-3.2, 11.95), (-7.95, 12.21), (-10.28, 9.88), (AX - HW, -12.0)]
    house = Polygon(ring)
    yard = YARD.intersection(house.buffer(-0.6, join_style=2))
    top = CORNICE + 0.1
    with k.use("yard"):
        for a, b in zip(ring[:-1], ring[1:]):
            with k.along(a, b) as L:
                k.wall(L, top + 1.5, (), 0, 0, -1.5)
        pts = list(shapely.geometry.polygon.orient(yard).exterior.coords)[:-1][::-1]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            with k.along(a, b) as L:
                k.wall(L, top - 1.0, (), 0, 0, 1.0)
                if k.lod == 0:
                    m = max(1, round(L / 2.8))
                    q.panes(k, [(L * (i + 0.5) / m, z, 1.1, 2.0) for i in range(m) for z in (6.2, 11.0, 15.7, 20.2)], -0.05)
    with k.use("roof"):
        k.flat(house.difference(yard), top)
        k.flat(yard, 1.0)
    if k.lod < 2:
        with k.use("yard"):
            for x, y in ((-11.4, -10.6), (11.2, -10.6), (-8.5, 1.0), (9.0, 3.0)):
                k.box(1.8, 0.8, 2.3, x, y, top)


def build(k):
    materials(k)
    with k.at(AX, Y):
        if k.lod == 2:
            far(k)
        else:
            upper(k)
            quoins(k)
            ground(k)
        strings(k)
        balcony(k)
    behind(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("urania_theatre", build, e=E, n=N, front=FRONT, replaces=["w261802921"], rays=(48, 28, 20),
                  info={"name": "Uránia Nemzeti Filmszínház", "name_en": "Uránia National Film Theatre", "year": 1896, "architect": "Henrik Schmahl"})
