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
import shared_known_quarter_detail as d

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
    k.material("plaster", "#c9c7c6", vary=0.04, rough=0.68)
    k.material("grey", "#89857d", vary=0.07, rough=0.7)
    k.material("carved", "#928e86", vary=0.05, rough=0.7)
    k.material("lace", "#a09c94", pattern="lattice", size=(0.36, 0.36), color2="#55524c", line=0.12, rough=0.7)
    k.material("glass", "#2a333c", rough=0.1, kind="window", pattern="panes", size=(0.5, 1.5), color2="#6c261c", line=0.09, lit=0.35, sash="transom")
    k.material("inside", "#a9a59d", vary=0.05, rough=0.7)
    k.material("stone", "#b3a999", vary=0.06, rough=0.68)
    k.material("marble", "#a79f97", vary=0.2, rough=0.35, pattern="ashlar", size=(1.1, 0.7), color2="#857d75", line=0.008)
    d.glass(k, "foyer", "#241f1e", "#581a14", size=(0.94, 1.32), line=0.14, lit=0.9)
    k.material("red", "#581a14", rough=0.4, vary=0.05)
    k.material("wood", "#5f3b1b", pattern="planks", size=(0.38, 1.6), color2="#3c2410", vary=0.1, line=0.02, rough=0.5)
    k.material("gold", "#85703f", rough=0.45, metal=0.2)
    k.material("blue", "#50687a", rough=0.5, pattern="diamond", size=(0.07, 0.12), color2="#5d788b", color3="#3c5364", vary=0.05)
    k.material("case", "#262f49", rough=0.3, vary=0.05)
    k.material("lozenge", "#2c3f66", pattern="diamond", size=(0.17, 0.3), color2="#a58d60", color3="#a58d60", vary=0.05, rough=0.5)
    k.material("etched", "#232323", pattern="diamond", size=(0.16, 0.16), color2="#3a3937", color3="#57544f", vary=0.1, rough=0.3)
    k.material("paper", "#cfc8b4", rough=0.5, vary=0.25)
    k.material("print", "#8d5b41", rough=0.5, vary=0.4)
    k.material("night", "#1d2b3f", rough=0.5, vary=0.3)
    k.material("sheet", "#7f8a92", rough=0.5, metal=0.3)
    k.material("roof", "#96968f", vary=0.06)
    k.material("yard", "#b5ae9e", vary=0.08)
    k.material("floor", "#8b867d", pattern="paving", size=(0.6, 0.6), color2="#716c64", vary=0.06, line=0.008)
    k.material("lantern", "#ffdfa6", kind="light", lit=0.8)
    k.material("pearls", "#9b978e", rough=0.7, pattern="paving", size=(0.16, 1.0), color2="#5d5a54", vary=0.05, line=0.06)
    k.material("flag_red", "#9c2b2b", rough=0.8)
    k.material("flag_white", "#d8d6d0", rough=0.8)
    k.material("flag_green", "#3c6b46", rough=0.8)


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


def teeth(k, line, centre, step=0.19, deep=0.16):
    """Two rows of small points along an arch, one behind the other, one triangle each."""
    if k.lod:
        return
    ln = LineString(line)
    m = max(4, round(ln.length / step))
    c = np.array(centre, float)
    at = lambda i: np.array(ln.interpolate(i / (2 * m), normalized=True).coords[0])
    for i in range(m):
        a, b, e = at(2 * i), at(2 * i + 1), at(2 * i + 2)
        t = b + (c - b) / np.linalg.norm(c - b) * deep
        tri = [a, t, e]
        if (t[0] - a[0]) * (e[1] - a[1]) - (t[1] - a[1]) * (e[0] - a[0]) < 0:
            tri = tri[::-1]
        for y in (0.0, 0.3):
            k.face([(p[0], y, p[1]) for p in tri])


def arch_teeth(k, cx, crown, half):
    s = crown - half
    teeth(k, [(cx + half * math.cos(a), s + half * math.sin(a)) for a in np.linspace(0, math.pi, 13)], (cx, s))


def column(k, x, z0, z1, r=0.085, y=0.14):
    """Slim column: round base on a block, tapering shaft, ring, bell of leaves, block under the arch."""
    if k.lod:
        return k.lathe([(r, z0), (r, z1)], 4, x, y)
    k.box(r * 3.2, r * 3.2, 0.1, x, y, z0)
    k.lathe([(r * 1.45, z0 + 0.1), (r * 1.5, z0 + 0.16), (r, z0 + 0.22), (r * 0.9, z1 - 0.46), (r * 1.25, z1 - 0.43), (r * 0.95, z1 - 0.38), (r * 1.15, z1 - 0.25), (r * 1.85, z1 - 0.13)], 7, x, y)
    k.box(r * 3.9, r * 3.9, 0.13, x, y, z1 - 0.13, bottom=True)
    for s in (-1, 0, 1):
        d.beads(k, [(x + s * r * 0.95 - 0.02, z1 - 0.27), (x + s * r * 0.95 + 0.02, z1 - 0.27)], 0.1, r * 0.55, 0.06, y=y - r * (1.15 if s == 0 else 0.8), n=4, long=0.12)


def finial(k, x, z, s=1.0):
    """Leaf that stands on the top of an arch."""
    if k.lod:
        return
    d.shell(k, x, z - 0.3 * s, 0.24 * s, 0.2, n=4, a0=0, a1=180)
    d.boss(k, x, z - 0.06 * s, 0.1 * s, 0.2 * s, 0.2, n=6)
    d.boss(k, x, z - 0.34 * s, 0.09 * s, 0.1 * s, 0.26, n=6)


def hood(k, line, inner):
    """Round moulding with a row of eggs along the outer edge of a frame (line from the right foot over the top to the left foot), a flat rib along the line `inner` beside the opening."""
    if k.lod:
        return
    q.moulding(k, line, [(0.0, 0.1), (0.03, 0.19), (0.1, 0.19), (0.14, 0.1)])
    d.beads(k, d.offset(line, 0.21), 0.17, 0.06, 0.07, y=-0.1, n=4, long=0.055)
    if inner:
        q.moulding(k, inner, [(-0.1, 0.1), (-0.07, 0.15), (-0.01, 0.15), (0.0, 0.06)])


def parapet(k, x, half, foot=18.42):
    """Low stone railing with a net pattern before a group of windows, on a slab with brackets."""
    with q.keep(k), k.use("grey"):
        s8.block(k, x - half, x + half, foot, FLOOR["D"], 0.2)
        s8.block(k, x - half - 0.2, x + half + 0.2, foot - 0.17, foot, 0.38)
        if k.lod == 0:
            for o in np.linspace(-half + 0.1, half - 0.1, 2 if half < 1.5 else 4):
                s8.block(k, x + o - 0.12, x + o + 0.12, foot - 0.4, foot - 0.17, 0.3)
                d.acanthus(k, x + o, foot - 0.54, 0.24, 0.36, 0.2, y=-0.06)
            d.beads(k, [(x - half - 0.15, foot - 0.09), (x + half + 0.15, foot - 0.09)], 0.2, 0.07, 0.05, y=-0.38, n=4)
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
            if k.lod:
                continue
            for o in (-1.15, 1.15):
                column(k, o, 5.0, 7.0, 0.1, y=-0.13)
            for o, half, crown in ((0, 0.98, 7.9), (-1.7, 0.4, 7.45), (1.7, 0.4, 7.45)):                            # carved rings round the inner windows
                r = q.arc(o, crown - half, half + 0.05, half + 0.05, 0, 180, 9 if half > 0.5 else 6)
                q.moulding(k, r, [(-0.17, 0.0), (-0.14, 0.1), (-0.06, 0.07), (0.0, 0.0)])
                arch_teeth(k, o, crown, half)
            with k.use("carved"):
                for o in (-1.17, 1.17):
                    q.oval_ring(k, o, 7.86, 0.21, 0.21, 0.07, 0.07, 9)
                    d.boss(k, o, 7.86, 0.12, 0.12, 0.05, n=6)
                    d.vine(k, [(o - 0.24, 7.3), (o, 7.56), (o + 0.24, 7.3)], 0.07, 0.07)
                d.vine(k, [(-0.55, 8.12), (-0.2, 8.28), (0.0, 8.42)], 0.09, 0.08)
                d.vine(k, [(0.0, 8.42), (0.2, 8.28), (0.55, 8.12)], 0.09, 0.08)
    with k.use("grey"):
        for x, m in [*((c, 3) for c in GROUPS), (-SINGLE, 1), (SINGLE, 1)]:
            for t in "ACD":
                hole = sym(x, BIG) if (t, m) == ("A", 3) else trio(x, t, n) if m == 3 else arch(x, FLOOR[t], ONE[t][1], ONE[t][0], n)
                shape = sym(x, FRAME[t, m]).difference(hole)
                s8.relief(k, shape, 0.1) if k.lod == 0 else g7.plane(k, shape, -0.08)
                right = [(x + u, v) for u, v in FRAME[t, m]]
                line = right + [(2 * x - u, v) for u, v in (right if t == "C" else right[:-1])[::-1]]
                inner = [(x + u, v) for u, v in BIG] + [(x - u, v) for u, v in BIG[-2::-1]] if (t, m) == ("A", 3) else None
                hood(k, line, inner)
                if t != "C":
                    finial(k, x, right[-1][1] + 0.12, 1.25 if t == "A" and m == 3 else 0.9)
            if m == 3:
                for t in "BCD":
                    top = min(c - h for o, h, c in TRIO[t])
                    for o in ((-0.66, 0.66) if t != "B" else (-0.88, 0.88)):
                        column(k, x + o, FLOOR[t], top)
        band = band_shape(n)
        s8.relief(k, band, 0.1) if k.lod == 0 else g7.plane(k, band, -0.08)
        if k.lod == 0:
            for c in GROUPS:                                           # hoods over the arches of the second floor
                for o, r, top in ((-1.5, 0.72, 13.42), (1.5, 0.72, 13.42), (0.0, 1.0, 13.75)):
                    a0, a1 = (52, 180) if o < 0 else (0, 128) if o > 0 else (0, 180)
                    hood(k, q.arc(c + o, top - r, r, r, a0, a1, 7), None)
                finial(k, c, 14.16)
                for o in (-2.06, 2.06):
                    column(k, c + o, FLOOR["B"], 12.6, 0.075, y=-0.02)
            for s in (-1, 1):
                hood(k, q.arc(s * SINGLE, 12.75, 0.82, 0.82, 0, 180, 7), None)
                finial(k, s * SINGLE, 14.0, 0.9)
            for u, v in ((-HW, -12.0), (-10.2, -8.7), (-4.4, -2.15), (2.15, 4.4), (8.7, 10.2), (12.0, HW)):               # upper edge of the band between the arches
                s8.block(k, u, v, 12.44, 12.66, 0.2)
                d.beads(k, [(u, 12.36), (v, 12.36)], 0.17, 0.06, 0.06, y=-0.1, n=4)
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
                f = s8.box_poly(a, 10.72, b, 12.22)
                s8.relief(k, f.difference(f.buffer(-0.16, join_style="mitre")), 0.1, y=-0.1)
                r = list(f.buffer(-0.21, join_style="mitre").exterior.coords)[:-1]
                d.beads(k, r, 0.16, 0.055, 0.05, y=-0.1, n=4, closed=True)
                with k.use("carved"):                                  # scenes with two or three figures in the wide panels, one figure in the narrow ones; free work
                    m, sgn = (a + b) / 2, 1 if (a + b) > 0 else -1
                    if b - a > 1.5:
                        d.relief_figure(k, m - 0.52 * sgn, 10.98, 1.0, y=-0.1, turn=sgn)
                        d.relief_figure(k, m + 0.42 * sgn, 10.98, 1.12, y=-0.1, turn=-sgn, seated=True)
                        d.relief_figure(k, m - 0.06 * sgn, 11.0, 0.8, y=-0.1, turn=sgn, seated=True, lean=0.1)
                        d.vine(k, [(m - 0.72, 10.98), (m + 0.72, 10.98)], 0.08, 0.1, y=-0.1)
                    else:
                        d.relief_figure(k, m, 10.98, 1.08, y=-0.1, turn=sgn if abs(m) > 11 else -sgn, lean=0.08 * sgn)
                        d.boss(k, m + 0.26 * sgn, 11.1, 0.1, 0.2, 0.1, y=-0.1, n=6)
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
        if k.lod == 0:
            with k.use("carved"):
                for z in (FLOOR["C"] - 0.37, FLOOR["B"] - 0.37):       # running leaf scroll on the strings
                    m = 44
                    w = 2 * HW / m
                    for i in range(m):
                        sgn = 1 if i % 2 else -1
                        d.vine(k, [(-HW + w * (i + u), z + sgn * v) for u, v in ((0.0, 0.0), (0.3, 0.13), (0.7, 0.13), (1.0, 0.0))], 0.07, 0.05, y=-0.1)
                        d.beads(k, [(-HW + w * (i + 0.4), z - sgn * 0.03), (-HW + w * (i + 0.6), z - sgn * 0.03)], 0.2, 0.09, 0.07, y=-0.1, n=4, long=0.07)
                m = 80                                                 # two rows of loops with knobs under the cornice
                w = 2 * HW / m
                for i in range(m):
                    x = -HW + w * (i + 0.5)
                    d.vine(k, [(x - w * 0.62, 23.0), (x, 23.42), (x + w * 0.62, 23.0)], 0.08, 0.09, y=-0.1)
                    d.beads(k, [(x - 0.01, 23.04), (x + 0.01, 23.04)], 0.1, 0.09, 0.12, y=-0.1, n=4, long=0.1)
                    if i % 2:
                        d.beads(k, [(x - w - 0.01, 22.7), (x - w + 0.01, 22.7)], 0.1, 0.14, 0.08, y=-0.1, n=4, long=0.1)
            with k.use("pearls"):
                for z in (23.66, 24.06):
                    k.mesh([(-HW, -0.16, z), (HW, -0.16, z), (HW, -0.16, z + 0.14), (-HW, -0.16, z + 0.14)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0.1), (2 * HW, 0.1), (2 * HW, 0.24), (0, 0.24)])
        path = [(-HW, 1.4), (-HW, 0.0), (HW, 0.0), (HW, 1.4)]
        with k.use("grey"):
            k.sweep([(0.0, 24.2), (0.3, 24.3), (0.34, 24.62), (0.85, 24.72), (0.95, 24.95), (1.0, CORNICE)] if k.lod == 0 else [(0.0, 24.2), (0.35, 24.6), (0.85, 24.72), (1.0, CORNICE)], path, caps=True)
            if k.lod == 0:
                s8.block(k, -HW, HW, 23.55, 23.64, 0.2)
                s8.block(k, -HW, HW, 23.84, 24.02, 0.16)
                for i in range(44):                                    # consoles with a leaf
                    x = -HW + 2 * HW * (i + 0.5) / 44
                    s8.block(k, x - 0.13, x + 0.13, 24.42, 24.7, 0.72)
                    d.acanthus(k, x, 24.24, 0.24, 0.4, 0.34, y=-0.32)
        with k.use("sheet"):
            k.sweep([(1.0, CORNICE), (-0.4, CORNICE + 0.2)], path)
        with k.use("plaster"):
            k.box(2 * HW - 0.1, 0.5, ATTIC - CORNICE - 0.05, 0, 0.6, CORNICE + 0.05)
    if k.lod == 0:
        with k.use("sheet"), k.at(0, 0.4):
            leaf = Polygon([(-0.18, 0), (0.18, 0), (0.15, 0.12), (0.28, 0.26), (0.12, 0.4), (0.0, 0.56), (-0.12, 0.4), (-0.28, 0.26), (-0.15, 0.12)])
            for i in range(21):
                k.plate(shapely.affinity.translate(leaf, -12.9 + 1.29 * i, ATTIC), 0.05)


POSTS = (-12.35, -9.6, -8.4, -4.7, -1.9, 1.9, 4.7, 8.4, 9.6, 12.35)


def pierced(k, a, b, y, z0, z1):
    """Pierced stone between two posts: round knots of eight loops between crosses."""
    m = max(1, round((b - a) / 0.74))
    w, h = (b - a) / m, z1 - z0
    holes = []
    for i in range(m):
        x, z = a + w * (i + 0.5), (z0 + z1) / 2
        for j in range(4):                                             # four drops round a middle, four small ones towards the corners
            t = math.radians(90 * j)
            c, s = math.cos(t), math.sin(t)
            put = lambda pts: Polygon([(x + c * u - s * v, z + (s * u + c * v) * h / 0.77) for u, v in pts])
            holes.append(put([(0.07, 0.0), (0.16, -0.07), (0.27, -0.03), (0.27, 0.03), (0.16, 0.07)]))
            t += math.radians(45)
            c, s = math.cos(t), math.sin(t)
            holes.append(put([(0.13, 0.0), (0.24, -0.1), (0.38, -0.05), (0.38, 0.05), (0.24, 0.1)]))
        if i:
            holes += [Polygon([(x - w / 2, z + o), (x - w / 2 + 0.07, z + o + 0.07), (x - w / 2, z + o + 0.14), (x - w / 2 - 0.07, z + o + 0.07)]) for o in (-0.07,)]
    d.lattice(k, s8.box_poly(a, z0, b, z1), shapely.union_all(holes).intersection(s8.box_poly(a + 0.05, z0 + 0.03, b - 0.05, z1 - 0.03)), y + 0.11, 0.11, "stone")


def balcony(k):
    out = 1.15
    with q.keep(k), k.use("stone"):
        k.box(2 * HW - 0.5, out, 0.2, 0, -out / 2, SLAB, bottom=True)
        k.box(24.9, 0.2, 0.1, 0, -out + 0.1, 5.8, bottom=True)
        if k.lod == 0:
            k.box(2 * HW - 0.4, 0.12, 0.08, 0, -out, 4.97, bottom=True)
            for x in POSTS:
                k.box(0.3, 0.2, 0.78, x, -out + 0.1, 5.05)
                d.beads(k, [(x, 5.2), (x, 5.7)], 0.17, 0.08, 0.05, y=-out, n=4)
        for x in (-12.0, -10.1, -8.97, -4.05, -2.52, 2.52, 4.05, 8.97, 10.1, 12.0):
            if k.lod == 0:
                with k.use("grey"):
                    q.scroll_console(k, x, SLAB - 0.72, 0.36, 0.72, 0.95)
                    for o in (-0.11, 0.0, 0.11):
                        k.tube([(x + o, -0.9, SLAB - 0.1), (x + o, -0.97, SLAB - 0.2), (x + o, -0.86, SLAB - 0.34), (x + o, -0.5, SLAB - 0.46), (x + o, -0.28, SLAB - 0.66)], 0.05, 4, caps=False)
            else:
                k.box(0.3, 0.85, 0.3, x, -0.42, SLAB - 0.3, bottom=True)
    a, b, y, z0, z1 = POSTS[0], POSTS[-1], -out + 0.03, 5.05, 5.82
    if k.lod == 0:
        for u, v in zip(POSTS[:-1], POSTS[1:]):
            pierced(k, u + 0.15, v - 0.15, y, z0, z1 - 0.02)
    with k.use("lace"):
        if k.lod:
            k.face([(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)])
        k.face([(b, y + 0.14, z0), (a, y + 0.14, z0), (a, y + 0.14, z1), (b, y + 0.14, z1)])
        for s in (-1, 1):
            f = [(s * b, y, z0), (s * b, 0, z0), (s * b, 0, z1), (s * b, y, z1)]
            k.face(f)
            k.face(f[::-1])


HALLS = [(-6.5, 4.7), (0.03, 4.78), (6.55, 4.72)]
CASES = ((-13.0, -12.1), (-10.2, -9.3), (-3.75, -2.78), (2.8, 3.78), (9.3, 10.2), (12.1, 13.0))


def glass_wall(k, w, middle_):
    """Red front between two piers: leaves with an upper and a lower pane, panes of ornamental glass above, posters behind the glass."""
    m = 4 if middle_ else 5
    w -= 0.06
    sash = (w - 0.2) / m
    left = lambda i: -w / 2 + 0.1 + sash * i
    leaves = [s8.box_poly(left(i) + 0.12, a, left(i) + sash - 0.12, b) for i in range(m) for a, b in ((0.42, 1.28), (1.42, 2.46))]
    top = [s8.box_poly(-w / 2 + 0.16 + (w - 0.32) * i / 3 + 0.05, 2.84, -w / 2 + 0.16 + (w - 0.32) * (i + 1) / 3 - 0.05, LINTEL - 0.14) for i in range(3)]
    d.lattice(k, s8.box_poly(-w / 2, 0.08, w / 2, LINTEL), shapely.union_all(leaves + top), 0.0, 0.12, "red")
    with k.use("red"):
        s8.block(k, -w / 2, w / 2, 2.56, 2.72, 0.2)
        for i in range(1, m):
            s8.block(k, left(i) - 0.035, left(i) + 0.035, 0.1, 2.56, 0.155)
    if not middle_:
        with k.use("etched"):
            for g in top:
                g7.plane(k, g, -0.02)
    for i, g in enumerate(leaves):                                     # posters
        x0, z0, x1, z1 = g.bounds
        if middle_ and (i % 2 == 0 or i == 5):
            continue
        with k.use(("paper", "print", "night", "paper", "print")[(i * 3 + (1 if middle_ else 0)) % 5]):
            k.face([(x0 + 0.08, -0.03, z0 + 0.08), (x1 - 0.08, -0.03, z0 + 0.08), (x1 - 0.08, -0.03, z1 - 0.05), (x0 + 0.08, -0.03, z1 - 0.05)])
        with k.use(("night", "paper", "print")[i % 3]):
            for u, v in ((z0 + 0.36, z1 - 0.14), (z0 + 0.14, z0 + 0.2), (z0 + 0.25, z0 + 0.29)):                # picture and two lines of writing
                k.face([(x0 + 0.14, -0.036, u), (x1 - 0.14, -0.036, u), (x1 - 0.14, -0.036, v), (x0 + 0.14, -0.036, v)])
    with k.use("gold"):
        for i in range(m):
            k.tube([(left(i) + sash - 0.07, -0.13, 1.1), (left(i) + sash - 0.07, -0.19, 1.14), (left(i) + sash - 0.07, -0.19, 1.5), (left(i) + sash - 0.07, -0.13, 1.54)], 0.018, 4, caps=False)
        if middle_:
            s8.block(k, left(1) + 0.06, left(3) - 0.06, 0.12, 0.34, 0.01, y=-0.12)


def ground(k):
    """Ground floor: three deep glass walls in red frames, two wooden doors, show cases in gold frames between painted columns on marble feet."""
    with k.use("stone"):
        k.wall(1, 1, [rect(x, -1.6, w, LINTEL + 1.6, "open") for x, w in HALLS], 1.0, outline=s8.box_poly(-9.6, -1.5, 9.6, SLAB))
        for s in (-1, 1):
            a, b = sorted((s * 9.6, s * HW))
            k.wall(1, 1, [rect(s * 11.2, 0.06, 1.5, 3.02, "door")], 0.45, outline=s8.box_poly(a, -1.5, b, SLAB), door="wood")
        piers = ((-HW, -11.95), (-10.45, -8.85), (-4.15, -2.36), (2.42, 4.19), (8.91, 10.45), (11.95, HW))
        with q.keep(k):
            for a, b in ((-HW, -8.85), piers[2], piers[3], (8.91, HW)):
                s8.block(k, a, b, 3.44, 3.62, 0.2)
                if k.lod == 0:
                    s8.block(k, a, b, 3.62, 3.72, 0.1)
            with k.use("marble"):
                for a, b in piers:
                    s8.block(k, a, b, -1.5, 0.52, 0.16)
        if k.lod == 0:                                                 # small brackets in the upper corners of the glass walls
            for x, w in HALLS:
                for s in (-1, 1):
                    s8.relief(k, [(x + s * w / 2, LINTEL - 0.34), (x + s * w / 2, LINTEL), (x + s * (w / 2 - 0.34), LINTEL), (x + s * (w / 2 - 0.26), LINTEL - 0.12), (x + s * (w / 2 - 0.1), LINTEL - 0.2)], 0.14, y=0.14)
    for i, (x, w) in enumerate(HALLS):
        with k.at(x, 1.0):
            with k.use(d.pane(k, "foyer")):
                g7.plane(k, s8.box_poly(-w / 2, 0.08, w / 2, LINTEL), 0.0, aux=0.2 + 0.3 * i)
            if k.lod == 0:
                glass_wall(k, w, i == 1)
            else:
                with k.use("red"), q.keep(k):
                    s8.block(k, -w / 2, w / 2, 2.58, 2.76, 0.1)
        with k.use("floor"):
            k.flat([(x - w / 2, -0.05), (x + w / 2, -0.05), (x + w / 2, 1.0), (x - w / 2, 1.0)], 0.1)
    if k.lod == 0:
        for x, w in HALLS:
            k.lamp(x, 0.4, 3.6, 9)
        for s in (-1, 1):                                              # two leaves with panels
            with k.at(s * 11.2, 0.45):
                fields = [s8.box_poly(a, z0, b, z1) for a, b in ((-0.64, -0.1), (0.1, 0.64)) for z0, z1 in ((0.28, 0.9), (1.02, 1.9), (2.02, 2.34))] + [s8.box_poly(-0.64, 2.56, 0.64, 2.96)]
                d.lattice(k, s8.box_poly(-0.75, 0.06, 0.75, 3.08), shapely.union_all(fields), 0.0, 0.07, "wood")
                with k.use("wood"):
                    s8.block(k, -0.05, 0.05, 0.06, 2.48, 0.1)
                    for g in fields[:-1]:
                        x0, z0, x1, z1 = g.bounds
                        s8.block(k, x0 + 0.09, x1 - 0.09, z0 + 0.09, z1 - 0.09, 0.04)
    for i, (a, b) in enumerate(CASES):
        if k.lod == 0:
            with k.use("gold"):
                f = s8.box_poly(a - 0.04, 0.54, b + 0.04, 3.42)
                s8.relief(k, f.difference(shapely.union_all([s8.box_poly(a + 0.07, 0.66, b - 0.07, 2.46), s8.box_poly(a + 0.07, 2.58, b - 0.07, 3.32)])), 0.14)
        for mat, z0, z1 in (("case", 0.6, 2.5), ("lozenge", 2.5, 3.36)):
            with k.use(mat):
                k.face([(a, -0.06, z0), (b, -0.06, z0), (b, -0.06, z1), (a, -0.06, z1)])
        if k.lod < 2:
            with k.use("paper" if i % 2 else "print"):
                k.face([(a + 0.2, -0.08, 1.0 + 0.1 * (i % 3)), (b - 0.16, -0.08, 1.0 + 0.1 * (i % 3)), (b - 0.16, -0.08, 2.2), (a + 0.2, -0.08, 2.2)])
            with k.use("night"):
                k.face([(a + 0.3, -0.09, 1.3), (b - 0.28, -0.09, 1.3), (b - 0.28, -0.09, 1.95), (a + 0.3, -0.09, 1.95)])
    n = 9 if k.lod == 0 else 4
    for x in (-13.22, -8.97, -4.0, -2.52, 2.57, 4.05, 9.03, 13.22):
        with k.use("blue"), q.keep(k):
            k.lathe([(0.12, 0.78), (0.115, 2.98)], n, x, -0.14)
        with k.use("gold"):
            k.lathe([(0.19, 0.5), (0.19, 0.58), (0.14, 0.62), (0.17, 0.68), (0.125, 0.76), (0.15, 0.8), (0.12, 0.84)] if k.lod == 0 else [(0.17, 0.5), (0.12, 0.8)], n, x, -0.14)
            k.lathe([(0.12, 2.92), (0.155, 2.96), (0.12, 3.0), (0.13, 3.16), (0.17, 3.2), (0.15, 3.26), (0.23, 3.44)] if k.lod == 0 else [(0.12, 2.98), (0.2, 3.44)], n, x, -0.14)


def flag(k):
    """Flag of the country on a slanting pole before the third floor, as in 2025; water pipes at both ends of the front."""
    if k.lod:
        return
    with k.nocollide():
        with k.use("sheet"):
            k.tube([(-1.95, -0.1, 15.35), (-2.35, -1.6, 16.9)], 0.03, 5)
            for s in (-1, 1):
                k.tube([(s * 13.36, -0.62, 24.5), (s * 13.36, -0.18, 23.8), (s * 13.36, -0.14, 5.3), (s * 13.36, -0.14, 0.2)], 0.07, 6, caps=False)
        p0, p1 = np.array([-2.35, -1.6, 16.88]), np.array([-2.16, -0.88, 16.14])
        for i, mat in enumerate(("flag_red", "flag_white", "flag_green")):
            a, b = p0 + (p1 - p0) * i / 3, p0 + (p1 - p0) * (i + 1) / 3
            drop = [np.array(v) for v in ((0, 0, 0), (-0.25, 0.06, -0.5), (-0.34, 0.2, -1.0), (-0.52, 0.16, -1.5))]
            with k.use(mat):
                for u, v in zip(drop[:-1], drop[1:]):
                    f = [a + u, b + u, b + v, a + v]
                    k.face(f); k.face([w + [0.004, 0.0, 0.0] for w in f][::-1])


def far(k):
    """Front for the far level: plain shapes before one wall."""
    with k.use("plaster"):
        k.face([(-HW, 0, SLAB), (HW, 0, SLAB), (HW, 0, FRIEZE), (-HW, 0, FRIEZE)])
    with k.use("stone"):
        k.face([(-HW, 0, -1.5), (HW, 0, -1.5), (HW, 0, SLAB), (-HW, 0, SLAB)])
    q.panes(k, [(-6.5, 0.1, 4.7, 3.76), (0, 0.1, 4.7, 3.76), (6.5, 0.1, 4.7, 3.76)], -0.06, "foyer_far")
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
            flag(k)
        strings(k)
        balcony(k)
    behind(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("urania_theatre", build, e=E, n=N, front=FRONT, replaces=["w261802921"], rays=(48, 28, 20),
                  info={"name": "Uránia Nemzeti Filmszínház", "name_en": "Uránia National Film Theatre", "year": 1896, "architect": "Henrik Schmahl"})
