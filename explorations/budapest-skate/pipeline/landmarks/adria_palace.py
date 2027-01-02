"""Adria palace, Budapest (Artur Meinig, 1903), Szabadsag ter 16: hollow front between two round corner towers with domes, giant columns, a gable with the bow of a ship.

Looked up: outline from OpenStreetMap; year and architect there.
Measured in the newest frontal photograph (cleaned stone, new roof over the middle) with the outline as the scale: storeys, openings, columns, gable, drum and dome (about 4 percent).
Seen in photographs, sizes estimated: ornaments, the seated figures, the bow of a ship under the balconies of the corners, the side fronts (number of their windows counted for the right side).
Guessed: number of windows of the left side, everything towards the yard, the depth of the new roof.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_carved as cv  # noqa: E402
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FOOT, Row, g8, lv, pane  # noqa: E402

from kit import arched  # noqa: E402

FRONT = 104.0
E, N = 698.49, 758.5                                                      # on the axis of the main front, in the line of the towers
GROUND = 106.5 + 0.12
CX, CY, R = 13.9, 5.3, 5.0                                                # middle and radius of the towers
END = 66.8                                                                # degrees from the front to the side front
XS = (-10.4, -5.9, -1.96, 1.96, 5.9, 10.4)                                # joints of the hollow front
WX = (-7.87, -3.93, 0.0, 3.93, 7.87)                                      # its windows
COL = (-9.82, -5.9, -1.96, 1.96, 5.9, 9.82)                               # its columns
SIDE_R, SIDE_L = (31.59, 32.23), (-29.58, 29.3)                             # far ends of the side fronts
BACK = [(24.2, 35.3), (7.2, 43.5), (-0.65, 41.6), (-15.9, 35.1)]
COURT = [(6.2, 17.8), (11.0, 27.2), (2.9, 30.0), (-8.4, 27.0), (-11.0, 21.7), (-8.6, 16.8)]
BASE, RAIL, ARCH, UPPER, ENT, SILL, FRIEZE, TOP, ROOF = 10.0, 11.2, 11.4, 16.65, 20.0, 21.35, 23.3, 24.2, 25.1
GABLE = [(9.9, 25.1), (8.2, 25.15), (7.4, 25.5), (6.3, 26.5), (5.0, 27.5), (3.6, 28.25), (2.1, 28.7), (2.0, 29.3)]     # right half
STONE = "#a5a198"


def Y(x):
    """The hollow line of the front."""
    return 3.17 - x * x / 73


def mid(d=0.0):
    return [(x, Y(x) + d) for x in XS]


def on(t, r=R, c=(CX, CY)):
    """Point of the right tower; t: degrees from the front towards the side."""
    return c[0] + r * math.sin(math.radians(t)), c[1] - r * math.cos(math.radians(t))


CORNER = [on(t, 4.0, (14.8, 4.0)) for t in np.linspace(0, END, 5)]           # rounded corner of the two lower storeys
U_R, U_L = on(END), (-on(END)[0], on(END)[1])                              # where the upper side fronts begin, 0.35 m behind the lower storeys
END_R, END_L = (31.27, 32.37), (-29.26, 29.43)                             # and where they end


def materials(k):
    k.material("stone", STONE, pattern="ashlar", size=(1.15, 0.5), line=0.009, vary=0.06)
    k.material("base", s.shade(STONE, 0.95), pattern="rustic", size=(1.9, 0.72), line=0.017, strength=0.55, vary=0.08)
    k.material("socle", s.shade(STONE, 1.03), pattern="ashlar", size=(1.8, 1.4), line=0.01, vary=0.05)
    k.material("trim", s.shade(STONE, 1.05), vary=0.06)
    k.material("wedge", s.shade(STONE, 1.06), pattern="rustic", size=(30.0, 0.62), line=0.02, vary=0.06)
    k.material("flute", s.shade(STONE, 0.98), pattern="planks", size=(0.17, 40.0), line=0.05, vary=0.04)
    k.material("leaf", s.shade(STONE, 0.98), pattern="scales", size=(0.2, 0.26), vary=0.12)
    k.material("carved", s.shade(STONE, 0.97), pattern="scales", size=(0.45, 0.5), vary=0.14)
    k.material("field", s.shade(STONE, 1.02), pattern="carved", motif="scroll", size=(1.5, 1.3), color2=s.shade(STONE, 0.72), vary=0.05)
    s.balusters_material(k, s.shade(STONE, 1.04), step=0.34, bar=0.2)
    k.material("glass", "#2b3338", rough=0.1, kind="window", pattern="panes", size=(0.66, 1.3), color2="#5d4634", line=0.085, lit=0.4, sash="transom")
    k.material("light", "#2f373b", rough=0.1, kind="window", pattern="panes", size=(0.55, 1.1), color2="#d8d4c9", line=0.075, lit=0.45, sash="transom")
    k.material("door", "#2b3036", rough=0.6, pattern="planks", size=(0.62, 6.0), line=0.03, vary=0.08)
    k.material("iron", "#1f2223", rough=0.5, metal=0.4, pattern="lattice", size=(0.28, 0.5), line=0.06)
    k.material("zinc", "#67727c", rough=0.55, metal=0.25, pattern="seams", size=(0.6, 4.0), vary=0.06)
    k.material("metal", "#747f88", rough=0.5, metal=0.25, vary=0.05)
    k.material("copper", "#46554e", rough=0.6, vary=0.1)
    k.material("plain", "#b7b0a1", vary=0.06)
    k.material("lamp", "#ffdfae", kind="light", lit=0.9)
    k.material("dim", s.shade(STONE, 0.7), vary=0.06)
    k.material("black", "#23272b", rough=0.5, metal=0.3)
    k.material("gold", "#b08a3e", rough=0.4, metal=0.5, vary=0.1)
    k.material("plaque", "#4a4d50", rough=0.4, pattern="rustic", size=(40.0, 0.07), line=0.006, strength=0.5)
    s.rows_material(k, STONE)


# ---- ornaments (wall frames) ------------------------------------------------------------------------------------------------------------------------

def shape(*half, x=0.0, z=0.0, f=1.0):
    """Symmetric figure from its right half."""
    p = [(x + a * f, z + b * f) for a, b in half]
    return Polygon(p + [(2 * x - a, b) for a, b in p[::-1]]).buffer(0)


# Carvings, each about its own foot (x to the right, z up, metres); the three of the gate and those of the gable in the heights of the building.
MASK = [*cv.put(cv.head(), 0, 0.84, 0.52, -0.16), *cv.both([*cv.garland((0.28, 0.98), (1.05, 0.98), 0.22, 0.1, 6), *cv.put(cv.bunch(0.5, 0.075, 3), 1.1, 0.95)]), ("cap", -0.24, -0.16, 0.5, 0.24, -0.16, 0.5, 0.09, 0.09)]
FACE = [*cv.put(cv.head(), 0, 1.0, 0.5, -0.08), *cv.put(cv.leaves(0.5, 4, 150), 0, 0.66, turn=180), *cv.both([*cv.put(cv.scroll(0.17, 1.1, 0.055), 0.46, 0.6), *cv.rod([(0.4, 0.42), (0.72, 0.1), (0.84, -0.4), (0.74, -0.85)], 0.08, 0.045, -0.05), *cv.put(cv.scroll(0.13, 1.0, 0.045), 0.84, -0.9)])]
WAVES = [*cv.put(cv.shell(0.34, 5), 0, 0.2), *cv.both([*cv.rod([(0.3, 0.14), (0.52, 0.5), (0.8, 0.4), (0.95, 0.12)], 0.1, 0.05, -0.06), *cv.put(cv.scroll(0.15, 1.0, 0.05), 0.62, 0.2), ("cap", 0.78, -0.06, 0.42, 0.95, -0.06, 0.62, 0.07, 0.03)])]
CAP = [*cv.put(cv.leaves(0.5, 5, 130), 0, 0.02), *cv.both(cv.put(cv.scroll(0.17, 1.1, 0.06), 0.34, 0.72)), *cv.put(cv.shell(0.2, 3), 0, 0.58)]
SMALL = [*cv.put(cv.shell(0.2, 3), 0, 0.05), *cv.both([("cap", 0.1, -0.06, 0.1, 0.5, -0.06, 0.16, 0.08, 0.05)])]
anchor = lambda x, z, f: cv.put([("cap", 0, 0, 0.5, 0, 0, -0.35, 0.05, 0.05), ("cap", -0.25, 0, 0.36, 0.25, 0, 0.36, 0.045, 0.045), *cv.rod([(-0.36, -0.12), (-0.2, -0.36), (0, -0.44), (0.2, -0.36), (0.36, -0.12)], 0.05)], x, z, f)
hoop = lambda x, z, r, t: [("cap", *a, *b, t, t) for a, b in (((x + r * math.cos(u), -0.1, z + r * math.sin(u)), (x + r * math.cos(u + 0.9), -0.1, z + r * math.sin(u + 0.9))) for u in np.arange(0, 6.2, 0.9))]
GATE_HEAD = [*cv.put(cv.head(), 0, 5.95, 0.86, -0.2), *cv.put(cv.shell(0.62, 7, 200), 0, 6.15, 1.0, -0.02), ("cap", -0.3, -0.16, 5.45, 0.3, -0.16, 5.45, 0.14, 0.14), *cv.both([
    *cv.put(cv.scroll(0.24, 1.2, 0.07), 0.66, 6.05), *cv.rope([(1.42, 6.7), (1.25, 6.25), (0.98, 6.0), (0.68, 5.9), (0.42, 5.98)], 0.055), ("cap", 0.6, -0.14, 5.8, 0.6, -0.16, 5.35, 0.05, 0.14),
    *cv.put(cv.scroll(0.42, 1.5, 0.11), 1.56, 7.1), *cv.rod([(1.98, 7.0), (1.95, 6.6), (1.7, 6.25), (1.5, 6.1)], 0.13, 0.1, -0.06), ("cap", 1.5, -0.12, 6.5, 1.78, -0.1, 4.95, 0.07, 0.15),
    *cv.rod([(0.85, 5.3), (1.2, 5.35), (1.55, 5.65), (1.95, 5.95), (2.05, 5.65)], 0.09, 0.06, -0.08), *cv.put(cv.leaves(0.42, 4, 130), 1.05, 5.3, turn=-150), *cv.put(cv.leaves(0.3, 3, 110), 1.95, 5.4, turn=-120)])]
ROPES = cv.both([*hoop(1.9, 9.0, 0.2, 0.055), *cv.rope([(1.52, 9.85), (1.55, 9.3), (1.56, 8.75), (1.68, 8.5), (1.82, 8.62), (1.9, 8.86)], 0.05), *cv.rope([(1.82, 8.84), (1.74, 8.35), (1.8, 7.98), (1.95, 7.98), (2.02, 8.4), (1.96, 8.86)], 0.05)])
ARMS = [*cv.put(cv.shield(0.95, 1.2, 0.1), 0, 10.42, 1.0, -0.08), *[q if q[0] != "cap" else ("cap", q[1], -0.25, q[3], q[4], -0.25, q[6], q[7], q[8]) for q in anchor(0, 10.45, 0.72)], *cv.put(cv.shell(0.44, 7, 200), 0, 9.72, 1.0, -0.12), *cv.both([
    *cv.put(cv.leaves(0.95, 5, 90), 0.55, 10.2, turn=-42), *cv.rope([(0.52, 10.55), (0.95, 10.12), (1.5, 9.86)], 0.06), *cv.put(cv.scroll(0.2, 1.2, 0.06, -1), 0.6, 9.88)])]
HULL = [(0, -0.22, 1.35, 0.86, 0.5, 0.62), ("cap", 0, -0.75, 1.95, 0, -0.35, 0.45, 0.3, 0.12), ("cap", 0, -0.3, 1.9, 0, -0.2, 0.5, 0.72, 0.25), *cv.put(cv.head(), 0, 1.72, 0.44, -1.0),
        *cv.rod([(-1.02, -0.1, 1.78), (-0.62, -0.74, 1.98), (0, -1.12, 2.32), (0.62, -0.74, 1.98), (1.02, -0.1, 1.78)], 0.1), *cv.rod([(-1.0, -0.1, 1.48), (-0.62, -0.72, 1.6), (0, -1.0, 1.84), (0.62, -0.72, 1.6), (1.0, -0.1, 1.48)], 0.06),
        *cv.both([*cv.rod([(0.25, -1.0, 1.62), (0.4, -0.95, 1.0), (0.68, -0.8, 0.86), (0.9, -0.5, 1.4)], 0.06), *hoop(1.08, 1.4, 0.13, 0.05), *hoop(1.08, 1.05, 0.13, 0.05), *hoop(1.08, 0.7, 0.13, 0.05), *cv.put(cv.scroll(0.33, 1.2, 0.11), 0.42, 0.36, 1.0, -0.3)])]
HELMET = [*cv.put(cv.shield(0.86, 1.4, 0.1), 0, 3.6, 1.0, -0.3), *[("cap", q[1], -0.48, q[3], q[4], -0.48, q[6], q[7], q[8]) for q in anchor(0, 3.62, 0.75)], (0, -0.42, 4.46, 0.46, 0.36, 0.26), (0, -0.66, 4.34, 0.38, 0.2, 0.08), ("cap", 0, -0.42, 4.66, 0, -0.3, 4.95, 0.1, 0.05),
          *cv.both([*cv.rod([(0.45, 4.25), (0.78, 4.4), (1.02, 4.22), (1.28, 4.42)], 0.1, 0.05, -0.28), *cv.put(cv.scroll(0.48, 1.5, 0.12, -1), 0.84, 2.95, 1.0, -0.1)])]
OARS = cv.both([*cv.put(cv.scroll(0.62, 1.6, 0.15), 2.05, 2.15), *cv.rod([(2.66, 2.05), (2.75, 1.5), (2.48, 1.12)], 0.17, 0.13, -0.08), ("cap", 1.75, -0.2, 2.4, 0.95, -0.3, 2.5, 0.18, 0.13), *cv.put(cv.bunch(1.15, 0.14, 4), 2.05, 1.72, 1.0, -0.1), ("cap", 0.95, -0.4, 2.1, 2.3, -0.32, 0.78, 0.1, 0.1), ("cap", 2.3, -0.3, 0.78, 3.0, -0.22, 0.12, 0.13, 0.25),
               ("cap", 1.3, -0.3, 0.33, 2.35, -0.3, 0.33, 0.3, 0.3), *[("cap", u, -0.3, 0.33, u + 0.06, -0.3, 0.33, 0.35, 0.35) for u in (1.42, 1.78, 2.16)]])
SURF = cv.both([b for i in range(4) for b in (*cv.put(cv.scroll(0.34 - 0.04 * i, 1.2, 0.07), 3.55 + 0.72 * i, 0.42 - 0.03 * i), ("cap", 3.2 + 0.72 * i, -0.06, 0.12, 3.95 + 0.72 * i, -0.06, 0.12, 0.09, 0.09))])
BULLSEYE = cv.both([*cv.put(cv.scroll(0.17, 1.1, 0.055), 0.2, 0.68), *cv.put(cv.scroll(0.15, 1.1, 0.05, -1), 0.62, -0.5), *cv.rod([(0.2, -0.56), (0.5, -0.62), (0.68, -0.4)], 0.06, 0.05, -0.05), ("cap", 0.3, -0.06, 0.6, 0.72, -0.06, 0.35, 0.06, 0.05)])


def carve(k, poly, d, y=0.0, mat="trim"):
    if k.lod == 0:
        with k.use(mat):
            g8.relief(k, poly, d, y)


def key(k, x, z, h=0.65):
    if k.lod == 0:
        with k.use("trim"):
            lv.quads(k, [[(x - 0.17, -0.2, z), (x + 0.17, -0.2, z), (x + 0.26, -0.24, z + h), (x - 0.26, -0.24, z + h)],
                         [(x + 0.17, -0.2, z), (x + 0.17, 0, z), (x + 0.26, 0, z + h), (x + 0.26, -0.24, z + h)], [(x - 0.17, 0, z), (x - 0.17, -0.2, z), (x - 0.26, -0.24, z + h), (x - 0.26, 0, z + h)]])


def head(k, x, w, z0, z1, d, rich=False):
    """Leafy head of a flat pillar; rich: carved, otherwise only its outline."""
    if k.lod:
        return
    a, b, m = w / 2, w / 2 + 0.17, z1 - 0.16
    with k.use("leaf"):
        lv.quads(k, [[(x - a, -d, z0), (x + a, -d, z0), (x + b, -d - 0.2 * (not rich), m), (x - b, -d - 0.2 * (not rich), m)], [(x + a, -d, z0), (x + a, 0, z0), (x + b, 0, m), (x + b, -d - 0.2 * (not rich), m)], [(x - a, 0, z0), (x - a, -d, z0), (x - b, -d - 0.2 * (not rich), m), (x - b, 0, m)]])
    if rich:
        cv.carve(k, CAP, 76, "trim", x, z0 + 0.02, -d, w / 0.9)
    with k.use("trim"):
        s.slab(k, x - b - 0.04, x + b + 0.04, m, z1, d + 0.26, top=False)


def fluted(k, x, w, z0=RAIL, z1=ENT, d=0.13, rich=False):
    """Fluted flat pillar with a leafy head."""
    if k.lod == 2:
        return
    with k.use("flute"):
        s.slab(k, x - w / 2, x + w / 2, z0 + 0.35, z1 - 0.95, d, top=False, bottom=False)
    if k.lod == 0:
        with k.use("trim"):
            s.slab(k, x - w / 2 - 0.06, x + w / 2 + 0.06, z0, z0 + 0.35, d + 0.08, bottom=False)
        head(k, x, w, z1 - 0.95, z1, d, rich)


# ---- the two lower storeys -----------------------------------------------------------------------------------------------------------------------------

def base_wall(k, L, first=(), doors=(), niches=(), gate=None):
    """Rusticated wall with the windows of the first floor and arched doors."""
    w = 2.7 if gate is None else 2.8
    rows = [Row(tuple(first), 6.65, 2.0, 2.55, frame=0, sill=0.22, bars=(3, 0.32, 1)), Row(tuple(doors), 0.0, w, 4.45, "arch", frame=0, sill=0, fill="door"), Row(tuple(niches), 1.5, 0.95, 2.0, frame=0.16, sill=0.16, far=False)]
    with k.use("base"):
        s.front(k, L, FOOT, BASE, [r for r in rows if r.xs], depth=0.4)
    for x in doors:
        if gate is None:
            s.wedges(k, x, 3.1, w / 2, w / 2 + 0.75, 9, -0.05)
        else:
            s.wedges(k, x, 3.05, w / 2, w / 2 + 1.1, 11, -0.14)
            if k.lod < 2:
                with k.use("trim"):
                    for q in (-1, 1):
                        s.slab(k, *sorted((x + q * w / 2, x + q * (w / 2 + 1.1))), 0.0, 3.05, 0.14, top=False, bottom=False)
        if not k.lod:                                                      # glass in the head of the arch, panels on the two leaves
            s.glazed(k, arched(x, 0.0, w, 4.45, n=7)[0].intersection(sbox(x - 9, 3.0, x + 9, 9)), 0.34, "glass", 4, 0, 1)
            for a in (x - w / 2, x) if L < 12 else ():                         # only on the square
                s.leaf_of_door(k, a + 0.06, a + w / 2 - 0.06, 0.1, 2.9, d=0.03, y=0.38)
            with k.use("black"):
                s.slab(k, x - w / 2, x + w / 2, 2.9, 3.06, 0.1, y=0.36)
    if k.lod == 0:
        with k.use("socle"):
            e = [0, *[v for x in doors for v in (x - w / 2 - (1.1 if gate else 0), x + w / 2 + (1.1 if gate else 0))], L]
            for a, b in zip(e[::2], e[1::2]):
                if b - a > 0.05:
                    s.slab(k, a, b, FOOT, 1.15, 0.08, bottom=False, ends=False)
        for x in first:
            key(k, x, 9.2, 0.7)
        for x in niches:
            with k.use("trim"):
                s.hood(k, x, 3.75, 2.1, "triangle", 0.34, 0.2, 0.6)


def mask(k, x):
    """Head with garlands on a tapering block over a door."""
    if k.lod == 0:
        carve(k, shape((0, 0), (0.2, 0.02), (0.32, 0.75), (0, 0.75), x=x, z=4.95), 0.3)
    cv.carve(k, MASK, 130, "trim", x, 5.1, -0.1)


def iron_gate(k, x):
    """Black gate with gilded strips of leaves and gilded snakes in its round head."""
    if k.lod:
        return
    bent = lambda *p: LineString(p).buffer(0.035, cap_style="flat", quad_segs=1)
    with k.use("black"):
        lv.poly_face(k, unary_union([sbox(x - 1.35 + 0.3 * i - 0.025, 3.1, x - 1.35 + 0.3 * i + 0.025, 4.4) for i in range(10)]).intersection(arched(x, 0.0, 2.8, 4.45, n=7)[0]), 0.3)
    with k.use("gold"):
        for q in (-1, 1):
            snake = [bent(*[(x + q * (u + 0.1 * math.sin(6.5 * v / 0.9)), 3.2 + v) for v in np.linspace(0, 0.75, 7)]) for u in (1.02,)] + [bent(*[(x + q * (0.28 + 0.34 * v), 4.1 + 0.1 * math.sin(6.5 * v)) for v in np.linspace(0, 0.95, 6)])]
            lv.poly_face(k, unary_union(snake).simplify(0.01), 0.27)
            wave = bent(*[(x + q * (1.13 + 0.085 * math.sin(2 * math.pi * v / 0.3)), 0.62 + v) for v in np.linspace(0, 2.1, 43)])
            lv.poly_face(k, unary_union([wave, sbox(*sorted((x + q * 0.25, x + q * 1.0)), 2.52, 2.6), sbox(*sorted((x + q * 0.05, x + q * 1.3)), 0.28, 0.44), Point(x + q * 0.13, 1.35).buffer(0.1, quad_segs=2)]).simplify(0.008), 0.33)


def lower(k):
    P = mid()
    for i in range(5):
        with k.along(P[i], P[i + 1]) as L:
            x = (WX[i] - XS[i]) / (XS[i + 1] - XS[i]) * L
            base_wall(k, L, (x,), (x,) if i in (0, 2, 4) else (), (x,) if i in (1, 3) else (), True if i == 2 else None)
            if i != 2:
                mask(k, x)
                if i in (0, 4):
                    cv.carve(k, hoop(0, 0, 0.2, 0.055), 60, "trim", x + (1.7 if i == 0 else -1.7), 9.3)
            else:                                                           # crowned gate: woman's head with chains, anchors and oars, scrolls with ledges, ropes through rings, the shield of the company
                cv.carve(k, GATE_HEAD, 660, "trim", x, 0, -0.1, res=0.035, far=True)
                cv.carve(k, ROPES, 270, "trim", x, 0, 0, res=0.03)
                cv.carve(k, ARMS, 440, "trim", x, 0, -0.35, res=0.035, far=True)
                with k.use("trim"):
                    if k.lod == 0:
                        s.slab(k, x - 0.75, x + 0.75, BASE - 0.05, 11.1, 0.33)
                for q in (-1, 1):
                    carve(k, Polygon([(x + q * a, b) for a, b in ((1.18, 7.72), (1.95, 7.5), (2.2, 7.75), (2.12, 7.95), (1.18, 8.16))]).buffer(0), 0.42)
                    with k.use("trim"):                                       # balls of stone at its foot
                        if k.lod == 0:
                            k.lathe([(0.0, 0.0), (0.26, 0.08), (0.34, 0.34), (0.24, 0.6), (0.0, 0.68)], 8, x + q * 1.28, -0.3, crease=80)
                iron_gate(k, x)
                if k.lod == 0:                                                # smooth band round the wedge stones
                    with k.use("trim"):
                        g8.relief(k, s.arch(x, FOOT, 5.3, 5.65, 12).difference(s.arch(x, FOOT - 1, 4.5, 5.25, 12)).buffer(0), 0.16)
    for _ in k.mirrored():
        with k.along(P[5], (10.4, 0.0)) as L, k.use("base"):
            lv.poly_face(k, sbox(0, FOOT, L, BASE), 0)
        with k.along((10.4, 2.6), (10.4, 1.74)) as L, k.use("stone"):          # upper storeys: side of the hollow beside the tower
            lv.poly_face(k, sbox(0, BASE, L, ROOF), 0)
        with k.along((10.4, 0.0), CORNER[0]) as L:
            base_wall(k, L, (2.45,), (2.45,))
            mask(k, 2.45)
            cv.carve(k, hoop(0, 0, 0.2, 0.055), 60, "trim", 0.75, 9.3)
        C = CORNER if k.lod == 0 else [CORNER[0], CORNER[2], CORNER[4]]
        u = 0.0
        for a, b in zip(C[:-1], C[1:]):
            with k.along(a, b) as L:
                with k.use("base"):
                    lv.poly_face(k, sbox(0, FOOT, L, BASE), 0, uv0=(-u, 0))
                if k.lod == 0:
                    with k.use("socle"):
                        s.slab(k, 0, L, FOOT, 1.15, 0.08, bottom=False, ends=False)
                u += L
    for a, b, n in ((CORNER[-1], SIDE_R, 9), (SIDE_L, (-CORNER[-1][0], CORNER[-1][1]), 8)):
        with k.along(a, b) as L:
            xs = s.spread(L, n)
            base_wall(k, L, xs, xs)
    ring = [*[(-x, y) for x, y in CORNER[::-1]], (-10.4, 0.0), *P, (10.4, 0.0), *CORNER]
    with k.use("trim"):
        s.mould(k, [SIDE_L, *ring, SIDE_R], 0.45, 0.42, BASE - 0.1)
    inner = Polygon([SIDE_L, *ring, SIDE_R, *BACK])
    with k.use("trim"):
        k.flat(inner.difference(Polygon([(-27, 29), (-17, 5.5), (17, 5.5), (29, 32), (20, 34), (-14, 33)])), BASE + 0.3)


# ---- hollow front ------------------------------------------------------------------------------------------------------------------------------------------

def column(k):
    r = 0.5
    s.corinthian(k, ENT - RAIL, r, 12, leaves=False)
    cv.carve(k, cv.leaf_head(), 260, "trim", z=ENT - RAIL - 2.35 * r, f=r, res=0.05, smooth=0.25, wall=99)


def parapet(k, L, z, h, y=0.0):
    """Solid parapet with interlaced bands on a darker ground."""
    with k.use("trim"):
        if k.lod == 2:
            return lv.poly_face(k, sbox(0, z, L, z + h), y)
        k.box(L, 0.28, h, L / 2, y + 0.14, z); k.box(L, 0.4, 0.14, L / 2, y + 0.12, z + h, bottom=True)
    if k.lod == 0:
        with k.use("dim"):
            lv.poly_face(k, sbox(0.3, z + 0.1, L - 0.3, z + h - 0.06), y - 0.012)
        s.guilloche(k, 0.3, L - 0.3, z + 0.1, z + h - 0.06, y - 0.012)


def hollow(k):
    wall, col, ent = mid(0.8), 0.42, mid(-0.12)
    for i in range(5):
        with k.along(wall[i], wall[i + 1]) as L:
            x = (WX[i] - XS[i]) / (XS[i + 1] - XS[i]) * L
            rows = [Row((x,), ARCH - 0.1, 1.5, 2.95, "arch", frame=0.17, sill=0, bars=(2, 0.44, 1)), Row((x,), UPPER, 1.2, 2.2, "seg", frame=0.14, sill=0.36, glass="light", bars=(2, 0.38, 1))]
            with k.use("stone"):
                s.front(k, L, BASE, ENT + 0.1, rows, depth=0.35)
            key(k, x, ARCH + 2.9, 0.75)
            cv.carve(k, SMALL, 40, "trim", x, UPPER - 0.42, 0.0, 1.1)
        with k.along(*mid(0.55)[i:i + 2]) as L:
            x = (WX[i] - XS[i]) / (XS[i + 1] - XS[i]) * L
            trio = (x - 1.0, x, x + 1.0)
            with k.use("stone"):
                s.front(k, L, ENT + 0.1, ROOF, [Row(trio, SILL + 0.1, 0.74, 1.62, frame=0, sill=0, glass="light")], depth=0.3)
            if k.lod == 0:
                with k.use("trim"):
                    for u in (-0.5, 0.5):
                        k.lathe([(0.12, SILL + 0.1), (0.1, SILL + 1.72)], 6, x + u, -0.02, crease=60)
                    s.slab(k, x - 1.55, x + 1.55, SILL + 1.72, SILL + 1.95, 0.12)
                    s.slab(k, x - 1.55, x + 1.55, SILL - 0.1, SILL + 0.1, 0.12, bottom=False)
                if i != 2:
                    for u in (-1.2, -0.4, 0.4, 1.2):
                        carve(k, Point(x + u, 23.75).buffer(0.23, quad_segs=2), 0.05)
        with k.along(ent[i], ent[i + 1]) as L:                                # beam on the columns
            with k.use("trim"):
                lv.quads(k, [[(0, 0, ENT), (L, 0, ENT), (L, 0, SILL), (0, 0, SILL)], [(0, 0.95, ENT), (L, 0.95, ENT), (L, 0, ENT), (0, 0, ENT)], [(0, 0, SILL), (L, 0, SILL), (L, 0.7, SILL), (0, 0.7, SILL)]])
            if k.lod == 1:
                with k.use("carved"):
                    lv.poly_face(k, sbox(0.1, ENT + 0.5, L - 0.1, SILL - 0.4), -0.06)
            if k.lod == 0:
                with k.use("dim"):
                    lv.poly_face(k, sbox(0.5, ENT + 0.5, L - 0.5, SILL - 0.4), -0.012)
                for u in (-0.95, 0.95) if L > 3.95 else (-0.92, 0.92):
                    cv.carve(k, WAVES, 70, "trim", L / 2 + u, ENT + 0.5, -0.02, 0.84)
        with k.along((XS[i], Y(XS[i]) + 0.05), (XS[i + 1], Y(XS[i + 1]) + 0.05)) as L:
            parapet(k, L, BASE + 0.3, 0.82)
    with k.use("trim"):
        s.mould(k, ent, 0.16, 0.18, ENT + 0.3, kind="string")
        s.mould(k, ent, 0.42, 0.34, SILL - 0.34)
        s.mould(k, mid(0.55), 0.9, 0.85, TOP)
        for x in COL:
            y = Y(x) + col
            k.box(1.3, 1.1, RAIL - BASE + 0.05, x, y - 0.05, BASE, top=True)
            with k.at(x, y, RAIL):
                lv.stamp(k, column)
    modillions(k, mid(0.55))
    s.teeth(k, ent, SILL - 0.42, 0.14, 0.16, "balusters")
    for x in COL:
        with k.at(x, Y(x) + 0.12, SILL):
            if abs(x) > 3:                                                   # seated figures
                with k.use("trim"):
                    k.box(1.15, 0.75, 0.3, 0, 0.05, 0)
                    if k.lod < 2:
                        k.box(0.8, 0.5, 0.75, 0, 0.2, 0.3)
                        with k.nocollide():
                            k.statue(2.4, "seated", 0, 0.0, 0.42, tris=480 if k.lod == 0 else 90)
                    else:
                        k.box(0.8, 0.6, 1.9, 0, 0.1, 0.3)
            else:
                with k.use("trim"):
                    lv.slab_yz(k, 0, 1.0, [(0.5, 0), (-0.55, 0), (-0.75, 0.35), (-0.6, 0.75), (-0.2, 1.0), (0.05, 1.45), (0.5, 1.5)])
    gable(k)


def modillions(k, path, z=TOP, step=1.0):
    """Row of brackets under the main cornice."""
    if k.lod:
        return
    with k.use("trim"):
        for a, b in zip(path[:-1], path[1:]):
            with k.along(a, b) as L:
                with k.at(L / 2):
                    lv.corbels(k, L, z + 0.02, 0.34, 0.3, 0.7, step)


def gable(k):
    top = GABLE + [(-x, z) for x, z in GABLE[::-1]]
    if k.lod:
        top = [p for i, p in enumerate(GABLE) if i in (0, 2, 4, 6, 7)]; top += [(-x, z) for x, z in top[::-1]]
    face = Polygon(top + [(-9.9, ROOF - 0.3), (9.9, ROOF - 0.3)])
    with k.use("stone"):
        for a, b in zip(XS[:-1], XS[1:]):
            part = face.intersection(sbox(a, 0, b, 99))
            for sgn, d in ((1, 0.45), (-1, 1.3)):
                P = part.simplify(0.01)
                v, f = g8._earcut(P)
                w = np.array([(x, Y(x) + d, z) for x, z in v])
                n = np.cross(w[f[0][1]] - w[f[0][0]], w[f[0][2]] - w[f[0][0]])[1]
                f = [t if n * sgn < 0 else t[::-1] for t in f]
                k.mesh(w, f, uv=v)
    q = []
    for (x0, z0), (x1, z1) in zip(top[:-1], top[1:]):
        o, i = (0.65, 1.3) if k.lod == 0 else (0.5, 1.3)
        A, B = (x0, z0), (x1, z1)
        p = lambda P, dy, dz: (P[0], Y(P[0]) + 0.45 + dy, P[1] + dz)
        q += [[p(B, -o, 0), p(A, -o, 0), p(A, -o, 0.5), p(B, -o, 0.5)], [p(B, -o, 0.5), p(A, -o, 0.5), p(A, 0.85, 0.6), p(B, 0.85, 0.6)], [p(A, -o, 0), p(B, -o, 0), p(B, 0, -0.12), p(A, 0, -0.12)]]
    for (x, z), sgn in ((top[0], -1), (top[-1], 1)):                          # ends of its cornice
        q.append([(x, Y(x) - 0.2, z), (x, Y(x) + 1.3, z - 0.1), (x, Y(x) + 1.3, z + 0.6), (x, Y(x) - 0.2, z + 0.5)][::sgn])
    with k.use("trim"):
        lv.quads(k, q)
    with k.at(0, Y(0) + 0.45, ROOF + 0.05):                                   # bow of a ship between scrolls, oars and waves, over it the shield of the company with a helmet
        cv.carve(k, HULL, 560, "trim", res=0.03, smooth=0.22, far=True)
        cv.carve(k, HELMET, 340, "trim", res=0.03, smooth=0.22, far=True)
        cv.carve(k, OARS, 540, "trim", res=0.03, smooth=0.22, far=True)
    cv.carve(k, cv.put(SURF, 0, 0, 1.0), 340, "trim", 0, ROOF + 0.1, Y(4.6) + 0.42, res=0.04)
    for a, b in ((-XS[4], -2.9), (2.9, XS[4])):                               # scrolls beside it
        s.carved(k, [(a, Y(a) + 0.45), (b, Y(b) + 0.45)], ROOF + 0.3, 1.3, "field", out=0.03)


# ---- towers ---------------------------------------------------------------------------------------------------------------------------------------------------

WINDOWS = (-13.25, 14.25, 41.75)
PILLARS = (-27.0, 0.5, 28.0, 55.5)


def tower(k):
    """The right tower from the balcony to the finial."""
    if k.lod == 2:
        cut = [(-44.4, -27.0), (-27.0, 0.5), (0.5, 28.0), (28.0, END)]
        for i, (a, b) in enumerate(cut):
            with k.along(on(a), on(b)) as L:
                with k.use("stone"):
                    lv.poly_face(k, sbox(0, BASE, L, ROOF), 0)
                if i:
                    for z, h, w in ((ARCH, 2.7, 1.2), (UPPER, 2.1, 1.1), (SILL, 1.65, 1.5)):
                        pane(k, sbox(L / 2 - w / 2, z, L / 2 + w / 2, z + h), -0.06, "glass" if z == ARCH else "light")
        corners = [on(a) for a, _ in cut] + [on(END)]
    else:
        half = 5.1
        edges = sorted([-44.4, END, *[p + q * half for p in PILLARS for q in (-1, 1)]])
        corners = [on(a) for a in edges]
        for a, b in zip(edges[:-1], edges[1:]):
            m = (a + b) / 2
            with k.along(on(a), on(b)) as L:
                x = L / 2
                win = any(abs(m - w) < 1 for w in WINDOWS)
                rows = [Row((x,), ARCH - 0.1, 1.2, 2.7, "arch", frame=0.1, sill=0, bars=(2, 0.44, 1)), Row((x,), UPPER, 1.05, 2.1, "seg", frame=0.12, sill=0.36, glass="light", bars=(2, 0.38, 1)), Row((x - 0.43, x + 0.43), SILL + 0.05, 0.66, 1.65, frame=0, sill=0, glass="light", bars=(1, 0.3, 1))] if win else []
                with k.use("stone"):
                    s.front(k, L, BASE, ROOF, rows, depth=0.3)
                if win and k.lod == 0:
                    cv.carve(k, FACE, 180, "trim", x, 14.25, 0.0, 0.95)
                    with k.use("trim"):
                        s.curved_hood(k, x, 15.58, 0.66, 0.34, 0.14, 0.36, 5)
                        for q in (-1, 1):
                            s.slab(k, *sorted((x + q * 0.58, x + q * 0.94)), 15.45, 15.6, 0.37)
                    key(k, x, UPPER + 2.15, 0.6)
                    cv.carve(k, SMALL, 40, "trim", x, UPPER - 0.4, 0.0, 1.0)
                    with k.use("trim"):
                        k.lathe([(0.11, SILL + 0.05), (0.09, SILL + 1.7)], 5, x, 0.0, crease=60)
                        s.slab(k, x - 0.85, x + 0.85, SILL + 1.7, SILL + 1.95, 0.12)
                    for u in (-0.4, 0.4):
                        carve(k, Point(x + u, 23.75).buffer(0.23, quad_segs=2), 0.05)
                elif any(abs(m - p) < 1 for p in PILLARS):
                    fluted(k, x, L - 0.06, BASE + 0.9, rich=True)
    with k.use("trim"):
        s.mould(k, corners, 0.2, 0.2, ENT + 0.02, kind="string")
        s.mould(k, corners, 0.35, 0.3, SILL - 0.3)
        s.mould(k, corners, 1.15, 0.85, TOP)
    for a, b in zip(corners[:-1], corners[1:]) if k.lod < 2 else ():
        with k.along(a, b) as L, k.use("carved" if k.lod else "dim"):
            lv.poly_face(k, sbox(0, ENT + 0.24, L, SILL - 0.3), -0.05)
    if k.lod == 0:                                                         # shells and dolphins round the tower
        S = sum(math.dist(a, b) for a, b in zip(corners[:-1], corners[1:]))
        for i in range(5):
            cv.carve(k, cv.bend(cv.put(WAVES, 0, 0, 0.98), corners, S * (i + 0.5) / 5), 76, "trim", z=ENT + 0.27, y=0, res=0.03, wall=99)
    if k.lod == 0:
        with k.use("trim"):
            for t in np.arange(-40, 66, 11.0):
                with k.at(*on(t), yaw=t):
                    lv.corbels(k, 0.5, TOP + 0.02, 0.34, 0.3, 0.85, 0.5)
    dome(k)
    balcony(k)


def dome(k):
    n = {0: 24, 1: 12, 2: 8}[k.lod]
    r, z0, z1 = 3.55, ROOF - 0.1, 29.35
    with k.at(CX, CY):
        with k.use("trim"):
            k.lathe([(6.1, z0 + 0.05), (r, z0 + 0.2)], n, crease=30)
            if k.lod == 0:
                k.lathe([(r + 0.12, z0), (r + 0.12, z0 + 0.75), (r, z0 + 0.8)], n, crease=30)
        with k.use("stone"):
            k.lathe([(r, z0), (r, z1)], n, crease=60 if k.lod else 30)
        with k.use("trim"):
            if k.lod == 0:
                with k.use("balusters"):                                      # row of teeth under the cornice of the dome
                    k.lathe([(r + 0.12, z1 - 0.34), (r + 0.12, z1 - 0.16)], n, crease=60)
            k.lathe([(r, z1 - 0.15), (r + 0.42, z1 + 0.15), (r + 0.42, z1 + 0.4), (r - 0.1, z1 + 0.55)] if k.lod < 2 else [(r + 0.3, z1), (r + 0.3, z1 + 0.4), (r - 0.1, z1 + 0.5)], n, crease=40)
        with k.use("zinc"):
            k.lathe([(r + 0.02, z1 + 0.45), (r - 0.15, 30.9), (r - 0.75, 32.2), (r - 1.65, 33.2), (0.45, 34.05), (0.0, 34.15)] if k.lod < 2 else [(r, z1 + 0.45), (r - 0.6, 31.9), (0.6, 34.0), (0, 34.1)], n, crease=30)
        for i in range(8):
            with k.at(0, 0, 0, yaw=45 * i + 22.5 + 0.5):
                w = 1.35
                if k.lod < 2:                                                 # round windows
                    m = 10 if k.lod == 0 else 6
                    oval = Polygon([(0.62 * math.cos(q), 27.55 + 0.44 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, m + 1)[:-1]])
                    s.glazed(k, oval, -r - 0.04, "glass", 3, 0, 2)
                    if k.lod == 0:
                        carve(k, oval.buffer(0.18, quad_segs=1).difference(oval), 0.16, -r + 0.03)
                        cv.carve(k, BULLSEYE, 50, "trim", 0, 27.55, -r + 0.02)
            if k.lod < 2:                                                     # scrolls between them
                with k.at(0, 0, 0, yaw=45 * i + 0.5), k.use("trim"):
                    p = [(-r + 0.05, z0 + 0.2), (-r - 0.95, z0 + 0.2), (-r - 1.0, z0 + 0.9), (-r - 0.62, z0 + 1.35), (-r - 0.42, z0 + 2.6), (-r - 0.62, z0 + 3.5), (-r - 0.62, z0 + 4.3), (-r - 0.3, z0 + 4.75), (-r + 0.3, z0 + 4.8)]
                    lv.slab_yz(k, 0, 0.55, p if k.lod == 0 else [p[0], p[2], p[4], p[6], p[8]])
        if k.lod == 0:
            with k.use("metal"):                                              # ribs of the dome
                prof = [(r + 0.07, z1 + 0.5), (r - 0.1, 30.93), (r - 0.7, 32.26), (r - 1.6, 33.27), (0.5, 34.1)]
                for i in range(8):
                    with k.at(0, 0, 0, yaw=45 * i + 0.5):
                        lv.quads(k, [[(-0.12, -a, b), (0.12, -a, b), (0.12, -c, d), (-0.12, -c, d)] for (a, b), (c, d) in zip(prof[:-1], prof[1:])])
            with k.use("black"), k.nocollide():                                # thin railing with curls between the scrolls
                m = [on(t, 5.3, (0, 0)) for t in np.linspace(-52, 78, 11)]
                curl = lambda u, q: LineString([(u + q * 0.26 * (1 - 0.14 * j) * math.cos(1.0 * j), 0.42 + 0.26 * (1 - 0.14 * j) * math.sin(1.0 * j)) for j in range(5)]).buffer(0.022, cap_style="flat", quad_segs=1)
                for a, b in zip(m[:-1], m[1:]):
                    with k.along(a, b, z0 + 0.15) as L:
                        k.box(L, 0.05, 0.05, L / 2, 0, 0.82, bottom=True); k.box(L, 0.04, 0.04, L / 2, 0, 0.08)
                        lv.poly_face(k, unary_union([curl(L * 0.28, 1), curl(L * 0.72, -1), sbox(-0.02, 0, 0.02, 0.85)]), 0.0)
        with k.use("copper"):
            if k.lod < 2:
                k.lathe([(0.5, 34.0), (0.3, 34.2), (0.22, 34.4), (0.42, 34.75), (0.46, 35.1), (0.3, 35.2), (0.24, 35.5), (0.34, 35.62), (0.16, 35.85), (0.0, 36.45)], 8 if k.lod == 0 else 5, crease=50)
                cv.carve(k, [b for i in range(4) for b in cv.bend([(0, -0.08, 0.1, 0.16, 0.12, 0.16), ("cap", 0, -0.06, 0.1, 0.25, -0.06, -0.12, 0.09, 0.07), ("cap", 0, -0.06, 0.1, -0.25, -0.06, -0.12, 0.09, 0.07)], [(0.44 * math.sin(1.57 * i + u), -0.44 * math.cos(1.57 * i + u)) for u in (-0.6, 0.0, 0.6)], 0.26)], 70, "copper", z=35.15, wall=99)
            else:
                k.box(0.6, 0.6, 1.6, 0, 0, 34.0)


def balcony(k):
    """Pointed balcony at the corner on the bow of a ship."""
    d = 0.75
    a, b = on(END, 4.0 + d, (14.8, 4.0)), (math.cos(math.radians(END)), math.sin(math.radians(END)))
    tip = (a[0] + b[0] * (-d - a[1]) / b[1], -d)
    far = (a[0] + b[0] * 3.6, a[1] + b[1] * 3.6)
    P = [(10.0, -d), tip, far]
    z = BASE + 0.12
    with k.use("trim"):
        poly = [(10.0, 0.3), (10.0, -d), tip, far, on(END, 4.0, (14.8, 4.0)), (15, 1)]
        k.prism([(10.0, 0.35), (10.0, -d), tip, far, (far[0] - 1.0, far[1] + 0.45), (14.8, 0.35)], z, z + 0.3, bottom=True)
    for p, q in zip(P[:-1], P[1:]):
        with k.along(p, q) as L:
            parapet(k, L, z + 0.3, 0.74, 0.04)
            if k.lod == 0:
                with k.use("trim"):
                    for x in (0.25, L - 0.25):
                        k.box(0.42, 0.42, 0.95, x, 0.16, z + 0.3)
    if k.lod == 2:
        return
    for p, q, u in ((P[0], P[1], (0.7, 3.4)), (P[1], P[2], (3.0, 5.0))):         # brackets
        with k.along(p, q) as L, k.use("trim"):
            for x in u:
                if x < L:
                    lv.slab_yz(k, x, 0.5, [(0.75, 8.6), (0.55, 8.7), (0.4, 9.4), (0.0, 9.7), (0.0, z), (0.75, z)])
    t = END / 2                                                             # the bow
    c = (14.8, 4.0)
    L = math.dist(tip, c)
    rows = [(11.55, L + 0.35, 0.18), (10.9, L + 0.25, 0.5), (10.1, L - 0.35, 0.95), (9.1, L - 0.95, 1.15), (8.0, L - 1.6, 1.0), (6.9, 4.25, 0.6), (6.1, 4.0, 0.1)]
    direction = math.degrees(math.atan2(tip[0] - c[0], c[1] - tip[1]))
    with k.at(*c, 0, yaw=direction), k.use("carved"):
        q = []
        for (z0, o0, w0), (z1, o1, w1) in zip(rows[:-1], rows[1:]):
            for sgn in (1, -1):
                f = [(0, -o1, z1), (sgn * w1, -3.85, z1), (sgn * w0, -min(o0 - 0.4, 5.0 if z0 > 10 else 3.85), z0), (0, -o0, z0)]
                q.append(f[::sgn])
        lv.quads(k, q)
        cv.carve(k, BOW, 430, "trim", y=-L, res=0.03, smooth=0.22, far=True, wall=99)


# Dolphins, ropes and a head on the bow under the corner balconies; y runs from its tip into the house
BOW = [*cv.put(cv.head(), 0, 9.75, 0.8, 0.12), *cv.put(cv.shell(0.5, 7, 200), 0, 9.0, 1.0, 0.55, 180), ("cap", 0, 0.3, 8.9, 0, 1.0, 7.3, 0.2, 0.14), *cv.both([
    *cv.rod([(0.15, 0.05, 10.75), (0.6, 0.45, 10.55), (0.95, 0.95, 10.75)], 0.1), *cv.rod([(0.1, 0.1, 10.6), (0.5, 0.6, 9.6), (0.95, 1.15, 9.5), (1.15, 1.5, 10.5)], 0.08, 0.08), *cv.rod([(0.15, 0.4, 9.9), (0.55, 0.95, 8.9), (1.0, 1.4, 8.8), (1.2, 1.7, 9.7)], 0.08, 0.08),
    *cv.put(cv.scroll(0.46, 1.5, 0.12), 1.3, 8.35, 1.0, 1.25), *cv.put(cv.scroll(0.36, 1.4, 0.1, -1), 1.2, 7.3, 1.0, 1.3), *cv.rod([(0.9, 1.1, 7.9), (0.6, 0.95, 7.2), (0.3, 1.05, 6.6)], 0.16, 0.08)]), *cv.put(cv.shell(0.45, 5), 0, 6.3, 1.0, 1.25)]


# ---- side fronts, roofs, yard -------------------------------------------------------------------------------------------------------------------------------------

def side(k, a, b, n):
    with k.along(a, b) as L:
        xs = s.spread(L, n, 0.35)
        step = xs[1] - xs[0]
        rows = [Row(xs, ARCH - 0.1, 1.35, 2.85, "arch", frame=0.15, sill=0, bars=(2, 0.44, 1)), Row(xs, UPPER, 1.15, 2.2, "seg", frame=0.13, sill=0.3, glass="light", bars=(2, 0.38, 1)), Row(s.pairs(xs, 0.9), SILL + 0.05, 0.68, 1.65, frame=0, sill=0, glass="light", bars=(1, 0.3, 1))]
        with k.use("stone"):
            s.front(k, L, BASE, ROOF, rows, depth=0.3)
        for x in xs:
            key(k, x, ARCH + 2.75, 0.7)
        for i in range(n + 1):
            x = min(max(0.35 + step * i, 0.45), L - 0.45)
            fluted(k, x, 0.8)
        if k.lod < 2:
            with k.use("carved"):
                lv.poly_face(k, sbox(0, ENT + 0.24, L, SILL - 0.3), -0.05)
    P = [a, b]
    with k.use("trim"):
        s.mould(k, P, 0.24, 0.2, ENT + 0.02, kind="string")
        s.mould(k, P, 0.4, 0.3, SILL - 0.3)
        s.mould(k, P, 1.05, 0.85, TOP)
    modillions(k, P, step=1.15)
    with k.along(a, b) as L:
        s.railing(k, (0.1, 0.25), (L - 0.1, 0.25), BASE + 0.3, 0.9, posts=[min(max(0.35 + step * i, 0.45), L - 0.45) for i in range(n + 1)], post_w=0.95)


def new_roof(k):
    """The metal roof over the middle, rebuilt with the cleaning of the house: two eaves, windows between them, a railing with four vases."""
    ring = lambda x, y0, y1: [(-x, y0), (x, y0), (x, y1), (-x, y1)]
    with k.use("zinc"):                                                   # sloping foot, a gutter, a band of windows, two eaves
        g8.skirt(k, ring(8.9, 3.9, 16.6), 26.2, ring(7.7, 4.9, 15.5), 29.1)
        k.prism(ring(8.9, 3.9, 16.6), ROOF - 0.2, 26.2, top=False)
    with k.use("metal"):
        k.prism(ring(7.95, 4.65, 15.75), 29.05, 29.3, bottom=True)
        k.prism(ring(7.55, 5.05, 15.35), 29.3, 31.5, top=False)
    with k.use("glass"):
        for a, b in zip(ring(7.57, 5.03, 15.37), ring(7.57, 5.03, 15.37)[1:] + ring(7.57, 5.03, 15.37)[:1]):
            with k.along(a, b) as L:
                s.glazed(k, sbox(0.3, 29.5, L - 0.3, 31.2), -0.02, "glass", round(L / 1.5), 0, 1)
        for a, b in zip(ring(7.4, 5.2, 15.2), ring(7.4, 5.2, 15.2)[1:] + ring(7.4, 5.2, 15.2)[:1]):
            with k.along(a, b) as L:
                lv.poly_face(k, sbox(0, 31.7, L, 32.6), 0)
    with k.use("metal"):
        k.prism(ring(8.3, 4.3, 16.1), 31.45, 31.75, bottom=True)
        k.prism(ring(8.05, 4.55, 15.85), 32.55, 32.85, bottom=True, top=False)
    with k.use("zinc"):
        low, top = ring(8.05, 4.55, 15.85), ring(4.7, 7.2, 13.2)
        g8.skirt(k, low, 32.85, top, 34.9)
        k.flat(top, 34.9)
    with k.use("metal"):
        k.prism(ring(4.95, 6.95, 13.45), 34.85, 35.1, bottom=True)
        if k.lod < 2:
            for z, h in ((36.05, 0.28),):
                for a, b in zip(top, top[1:] + top[:1]):
                    with k.along(a, b) as L:
                        k.box(L + 0.2, 0.2, h, L / 2, 0, z, bottom=True)
                        for y in (-0.05,):                                      # open work of waves and rings
                            s.guilloche(k, 0, L, 35.12, 36.08, y, "metal", 1.3, 0.07)
                            if k.lod:
                                with k.use("balusters"):
                                    lv.poly_face(k, sbox(0, 35.05, L, 36.1), y)
        else:
            k.prism(top, 35.0, 36.3, top=False)
    for x, y in top:
        with k.use("metal"):
            k.box(0.45, 0.45, 1.3, x, y, 35.0)
            k.box(0.75, 0.75, 0.16, x, y, 36.3, bottom=True)
        with k.use("copper"):
            g8.urn(k, 1.9, x, y, 36.4)


def roofs(k):
    outer = [END_L, U_L, (-10.4, 2.6), *mid(0.7), (10.4, 2.6), U_R, END_R, *BACK]
    with k.use("zinc"):
        k.flat(Polygon(outer).difference(Polygon(COURT)), ROOF)
        for a, b, m in (((18.9, 6.0), (30.9, 32.4), 1), ((-28.9, 29.6), (-18.9, 6.0), 1)):         # low sloping roofs along the side fronts
            with k.along(a, b) as L:
                q = [(0, 0.3, ROOF + 0.05), (L, 0.3, ROOF + 0.05), (L - 0.0, 4.2, ROOF + 2.3), (0.0, 4.2, ROOF + 2.3)]
                lv.quads(k, [q, [(L, 7.2, ROOF), (0, 7.2, ROOF), (0, 4.2, ROOF + 2.3), (L, 4.2, ROOF + 2.3)]])
                lv.tris(k, [[(L, 0.3, ROOF), (L, 7.2, ROOF), (L, 4.2, ROOF + 2.3)], [(0, 7.2, ROOF), (0, 0.3, ROOF), (0, 4.2, ROOF + 2.3)]])
    with k.use("plain"):
        for P, z0, z1 in (([SIDE_R, *BACK, SIDE_L], FOOT, BASE + 0.1), ([END_R, *BACK, END_L], BASE, ROOF)):
            for a, b in zip(P[:-1], P[1:]):
                with k.along(a, b) as L:
                    lv.poly_face(k, sbox(0, z0, L, z1), 0)
        C = COURT[::-1]
        for a, b in zip(C, C[1:] + C[:1]):
            with k.along(a, b) as L:
                lv.poly_face(k, sbox(0, FOOT, L, ROOF), 0)
                for z in (1.5, 6.6, 11.4, 16.6, 21.4):
                    s.far_row(k, Row(s.spread(L, max(1, round(L / 3))), z, 1.4, 2.2), -0.04)
        if k.lod < 2:
            for x, y in ((14, 20), (-15, 21), (3, 34), (-4, 32)):
                k.box(1.6, 0.8, 1.6, x, y, ROOF)


def build(k):
    materials(k)
    lower(k)
    hollow(k)
    for _ in k.mirrored():
        tower(k)
    side(k, U_R, END_R, 9)
    side(k, END_L, U_L, 8)
    new_roof(k)
    roofs(k)
    with k.use("lamp"):
        if k.lod < 2:
            for x in (-1.95, 1.95):
                k.box(0.22, 0.2, 0.5, x, Y(x) - 0.25, 3.4, bottom=True)
    k.lamp(0, Y(0) - 1.0, 3.4, 10)


if __name__ == "__main__":
    s.write("adria_palace", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r3516896"], info={"name": "Adria-palota", "name_en": "Adria Palace", "year": 1903, "architect": "Meinig Artúr"})
