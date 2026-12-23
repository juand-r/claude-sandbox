"""Hotel Budapest, the round hotel (Gyorgy Szrogh 1967), Szilagyi Erzsebet fasor 47.

    python landmarks/korszallo.py            writes web/data/landmarks/korszallo.bin and .json

Frame: -y = the front to the fasor (compass 108.4 degrees), z = 0 is the forecourt before the entrance.

Sources. Outlines: OpenStreetMap w166221494 (tower, centre 8.6, 21.2, radius 14.2 m) and w415556517 (base). Height 64 m and diameter 30 m: Wikipedia. Photographs 01, 03, 04, 05:
17 white rings (counted in 04 and 05), a narrower drum below them, a wide base of two storeys with bands of boards and the lettering, glazed crown set back under an open frame.
The levels of the base are measured in 03 against the storeys of the tower. The ground falls from 3 m above the entrance on the right to 6 m below it on the left (terrain data).
Guessed: the back of the base, the terrace.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shared_lipotvaros import quads, sweep  # noqa: E402
from shared_5 import sign  # noqa: E402
from shared_g13 import rail, write  # noqa: E402

C, R = (8.6, 21.2), 14.2
BASE = [(-11.0, 36.2), (-10.2, 8.7), (-13.8, 8.7), (-13.8, 11.3), (-21.6, 11.3), (-21.6, 13.3), (-31.3, 13.3), (-31.3, -11.2), (-26.0, -11.2), (-26.0, -29.6), (-14.0, -29.6), (-14.0, -30.9), (-4.0, -30.9),
        (-4.0, -27.1), (16.8, -27.1), (16.8, -38.3), (28.8, -38.1), (26.7, 10.0), (26.7, 22.9), (29.8, 22.7), (30.0, 16.5), (34.3, 16.3), (34.3, 29.9), (17.6, 32.2), (15.0, 34.1), (10.8, 35.4), (6.5, 35.4), (2.5, 34.2)]
Z0, STOREY, RINGS = 14.6, 2.74, 17                                    # foot of the lowest ring
B1, G1, B2, TOP = 3.9, 5.7, 7.9, 10.0                                 # base: lower band, windows, upper band


def materials(k):
    m = k.material
    m("ring", "#b9bfbf", 0.7, pattern="ashlar", size=(1.86, 1.4), color2="#989f9f", vary=0.07, line=0.012)
    m("window", "#39434a", 0.12, pattern="panes", size=(0.93, 1.5), color2="#c3c8c8", line=0.09, vary=0.3, kind="window", lit=0.4)
    m("panel", "#2b2c2c", 0.8, vary=0.15)
    m("under", "#4a4844", 0.9, pattern="bands", size=(1.0, 0.5), color2="#3a3835", vary=0.15, line=0.02)
    m("boards", "#87806d", 0.9, pattern="planks", size=(0.18, 3.0), color2="#676153", vary=0.2, line=0.012)
    m("glass", "#252d31", 0.1, pattern="panes", size=(1.8, 2.2), color2="#6e6a60", line=0.05, kind="window", lit=0.8)
    m("shop", "#2b3032", 0.1, pattern="panes", size=(2.0, 3.0), color2="#5b2f24", line=0.08, kind="window", lit=0.95)
    m("steel", "#5b2e24", 0.6, 0.3, vary=0.1)
    m("roof", "#6f6c66", 0.95, vary=0.25)
    m("stone", "#857b6b", 0.95, pattern="rustic", size=(0.8, 0.4), color2="#5d564a", vary=0.35, line=0.03)
    m("paving", "#8f8b83", 0.85, pattern="paving", size=(0.6, 0.6), color2="#75716a", vary=0.12, line=0.012)
    m("letter", "#d2d2cc", 0.5, kind="light", lit=0.5)
    m("awning", "#355a86", 0.8, vary=0.08)
    m("metal", "#979c9d", 0.5, 0.5, vary=0.1)
    m("ivy", "#4b5f33", 1.0, vary=0.45)
    m("redlamp", "#ff3a22", 0.4, kind="light", lit=1.0)


def tower(k):
    n = 48                                                             # the kit halves the number of sides at each coarser level
    with k.at(*C):
        with k.use("boards"):
            k.lathe([(11.2, TOP - 0.2), (11.2, 12.4)], n)
        with k.use("glass"):
            k.lathe([(11.2, 12.4), (11.2, 13.4)], n)
        with k.use("under"):
            k.lathe([(11.2, 13.4), (13.7, Z0 - 0.3), (R, Z0 - 0.3)], n, crease=30)
        if k.lod == 0:                                                 # brackets below the lowest ring
            with k.use("under"):
                for a in k.ring(22, 0):
                    k.beam((0, -11.2, 12.9), (0, -13.3, Z0 - 0.62), 0.35, 0.4)
        for i in range(RINGS):
            z = Z0 + STOREY * i
            with k.use("ring"):
                if k.lod < 2:
                    k.lathe([(R - 0.5, z - 0.22), (R - 0.08, z - 0.3), (R + 0.06, z - 0.18), (R + 0.14, z + 0.98), (R - 0.5, z + 1.06)], n, crease=30)
                else:
                    k.lathe([(R, z - 0.3), (R + 0.1, z + 1.06)], n)
            if k.lod < 2:
                with k.use("window"):
                    k.lathe([(R - 0.42, z + 1.0), (R - 0.42, z + STOREY - 0.2)], n)
                if k.lod == 0:
                    with k.use("panel"):
                        for a in k.ring(n // 2, R - 0.42, start=180 / n + 3.75 * (i % 2)):
                            k.face([(-0.42, -0.07, z + 1.02), (0.42, -0.07, z + 1.02), (0.42, -0.07, z + STOREY - 0.24), (-0.42, -0.07, z + STOREY - 0.24)])
        if k.lod == 2:                                                 # far away: one dark core behind the rings
            with k.use("window"):
                k.lathe([(R - 0.35, Z0), (R - 0.35, Z0 + STOREY * RINGS)], n)
        zt = Z0 + STOREY * RINGS
        with k.use("ring"):
            k.lathe([(R - 0.5, zt - 0.22), (R - 0.08, zt - 0.3), (R + 0.1, zt), (R - 0.4, zt + 0.1), (0, zt + 0.1)], n, crease=30)
        with k.use("glass"):                                           # crown set back
            k.lathe([(R - 1.5, zt + 0.1), (R - 1.5, zt + 2.2)], n // 2)
        with k.use("metal"):
            k.lathe([(R - 1.7, zt + 2.2), (R - 0.7, zt + 2.2), (R - 0.7, zt + 2.55), (0, zt + 2.6)], n // 2, crease=30)
            if k.lod < 2:
                for a in k.ring(n // 2, R - 0.75):
                    k.box(0.14, 0.14, 2.2, 0, 0, zt + 0.05, top=False)
                k.lathe([(R - 0.8, zt + 1.0), (R - 0.7, zt + 1.0), (R - 0.7, zt + 1.1), (R - 0.8, zt + 1.1)], n // 2, crease=20)
        with k.use("roof"):
            k.box(9, 7, 1.6, 1, 1, zt + 2.5)
        if k.lod < 2:
            with k.use("metal"), k.nocollide():
                for x, y, h in ((-6, -4, 3.5), (5, -6, 4.2), (7, 4, 3.0), (-4, 6, 3.6)):
                    k.beam((x, y, zt + 2.5), (x, y, zt + 2.5 + h), 0.14)
                    k.box(0.9, 0.3, 1.6, x, y, zt + 2.2 + h - 1.0)
        with k.use("redlamp"):
            for x, y in ((-6, -4), (7, 4)):
                k.box(0.4, 0.4, 0.5, x, y, zt + 6.0, bottom=True)


def base(k):
    P = Polygon(BASE)
    porch = B(-26.05, -31.0, 16.75, -25.3)
    low = P.difference(porch)
    ring = BASE
    with k.use("stone"):                                               # plinth on the slope
        k.prism(low, -7.5, 0.0, top=False)
    with k.use("boards"):
        k.prism(low, 0.0, B1, top=False)
        k.prism(P, B1, G1, bottom=True, top=False)
    with k.use("boards"):
        sweep(k, [(0, B2), (0.25, B2), (0.25, TOP), (-0.4, TOP + 0.05)], ring, True)
        sweep(k, [(-0.3, B1), (0.2, B1), (0.2, G1), (-0.4, G1 + 0.05)], ring, True)
    G = P.buffer(-0.35, join_style="mitre")
    with k.use("glass"):
        k.prism(G, G1, B2 + 0.1, top=False)
    with k.use("roof"):
        k.flat(P, TOP)
        k.flat(P, B2 + 0.02, up=False) if k.lod < 2 else None
    # entrance storey behind pillars
    with k.along((-26.0, -25.3), (16.75, -25.3)) as L:
        with k.use("shop"):
            k.face([(0.1, -0.05, 0.15), (L, -0.05, 0.15), (L, -0.05, B1), (0.1, -0.05, B1)])
    front = [(-26.0, -29.6), (-14.0, -29.6), (-14.0, -30.9), (-4.0, -30.9), (-4.0, -27.1), (16.8, -27.1)]
    if k.lod < 2:
        with k.use("steel"):
            for x, y in [(-25.4, -29.0), (-20.0, -29.0), (-14.6, -29.0), (-12.8, -30.3), (-9.0, -30.3), (-5.2, -30.3), (0.5, -26.7), (5.5, -26.7), (10.5, -26.7), (15.8, -26.7)]:
                k.box(0.3, 0.3, B1, x, y, 0.1, top=False)
        with k.use("paving"):                                          # terrace with three steps along the front, 28 m of level edge
            k.prism(B(-26.0, -33.6, 16.8, -25.3), -5.5, 0.15)
            for i in range(4):
                k.prism(B(-10.0, -33.6 - 0.38 * (i + 1), 6.0, -33.6), -4.0, 0.15 - 0.16 * (i + 1))
        with k.use("stone"):
            k.prism(B(-26.4, -34.0, -10.0, -33.6), -5.5, 0.7); k.prism(B(6.0, -34.0, 16.8, -33.6), -4.0, 0.7); k.prism(B(-26.4, -33.6, -26.0, -25.3), -7.5, 0.7)
        with k.use("awning"):                                          # canvas over the door
            for a, b in zip(np.linspace(0, math.pi / 2, 5)[:-1], np.linspace(0, math.pi / 2, 5)[1:]):
                p, q = (-31.4 - 2.2 * math.cos(a), 2.4 + 1.2 * math.sin(a)), (-31.4 - 2.2 * math.cos(b), 2.4 + 1.2 * math.sin(b))
                f = [(-3.2, p[0], p[1]), (4.2, p[0], p[1]), (4.2, q[0], q[1]), (-3.2, q[0], q[1])]
                k.face(f); k.face(f[::-1])
        with k.at(0, -31.0):                                           # lettering on the upper band
            with k.use("letter"):
                sign(k, "HOTEL BUDAPEST", 1.25, 0.14, -9.0, B2 + 0.42, -0.28, 0.66)
    if k.lod == 0:
        with k.use("steel"):
            for a, b in zip(front, front[1:]):                         # mullions between the bands
                with k.along(a, b) as L:
                    for x in np.arange(0.9, L, 1.8):
                        k.box(0.1, 0.12, B2 - G1, x, 0.3, G1, top=False)
        rail(k, [(-10.0, -33.7, 0.15), (-10.0, -35.1, -0.5)], 0.9, 0.035, 2.0, 0, "metal"); rail(k, [(6.0, -33.7, 0.15), (6.0, -35.1, -0.5)], 0.9, 0.035, 2.0, 0, "metal")
    with k.use("stone"):                                               # higher block on the right stands on rock
        k.prism(B(16.6, -38.5, 28.9, -36.0), -3.0, 4.6)
    if k.lod < 2:                                                      # ivy over the rock wall on the right: a lumpy sheet with a ragged lower edge
        nx, nz = (22, 9) if k.lod == 0 else (8, 3)
        d = 0.08 + 0.5 * k.rng.random((nx + 1, nz + 1))
        low = 1.8 * k.rng.random(nx + 1)
        P = [[(16.55 + 12.4 * i / nx, -38.5 - (d[i, j] if 0 < j else 0.02), low[i] + (6.6 - low[i]) * j / nz) for j in range(nz + 1)] for i in range(nx + 1)]
        with k.use("ivy"), k.nocollide():
            quads(k, [[P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]] for i in range(nx) for j in range(nz)])
    with k.use("roof"):                                                # plant on the roof of the base
        k.box(8, 5, 1.6, 22.0, -16.0, TOP)


def build(k):
    materials(k)
    base(k)
    tower(k)
    k.lamp(0.5, -28.6, 3.4, 26); k.lamp(-9, -29.0, 3.4, 22); k.lamp(-20, -27.6, 3.4, 18); k.lamp(10, -26.4, 3.4, 18)
    for a in (200, 245, 290, 335):
        q = math.radians(a)
        k.flood(C[0] + 13.0 * math.cos(q), C[1] + 13.0 * math.sin(q), 10.4, 40)


if __name__ == "__main__":
    write("korszallo", build, info={"name": "Hotel Budapest", "year": 1967, "architect": "Gyorgy Szrogh"})
