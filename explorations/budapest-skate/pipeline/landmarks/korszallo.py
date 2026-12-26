"""Hotel Budapest, the round hotel (Gyorgy Szrogh 1967), Szilagyi Erzsebet fasor 47.

    python landmarks/korszallo.py            writes web/data/landmarks/korszallo.bin and .json

Frame: -y = the front to the fasor (compass 198.4 degrees; docs/landmarks.json has the side to the neighbour, 108.4), z = 0 is the terrace before the entrance, 137.1 m.

Sources. Outlines: OpenStreetMap w166221494 (tower, radius 14.2 m) and w415556517 (base). Height 64 m and diameter 30 m: Wikipedia. Photographs 01, 03, 04, 05:
17 white rings (counted in 04 and 05), in each three windows with white frames between dark panels that stand one above the other, a narrower drum with boards below them, 5 m in front of it a base of
two storeys, 27.5 m wide, with bands of boards, the lettering, an open ground floor behind pillars and a canvas over the door; on the right a wing on a rock wall with ivy.
The levels of the base are measured in 03 against the storeys of the tower.
Guessed: the wing on the right behind the rock wall, the back of the base (it stands in the slope).
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shared_lipotvaros import quads, sweep  # noqa: E402
from shared_5 import sign  # noqa: E402
from shared_g13 import rail, write  # noqa: E402

GROUND, FRONT = 137.1, 198.4
C, R = (-21.2, 8.6), 14.2
BASE = [(-36.2, -11.0), (-8.7, -10.2), (-8.7, -13.8), (-11.3, -13.8), (-11.3, -21.6), (-13.3, -21.6), (-13.3, -31.3), (10.8, -31.3), (10.8, -26.0), (29.6, -26.0), (29.6, -14.0), (30.9, -14.0), (30.9, -4.0),
        (27.1, -4.0), (27.1, 16.8), (38.3, 16.8), (38.1, 28.8), (-10.0, 26.7), (-22.9, 26.7), (-22.7, 29.8), (-16.5, 30.0), (-16.3, 34.3), (-29.9, 34.3), (-32.2, 17.6), (-34.1, 15.0), (-35.4, 10.8), (-35.4, 6.5), (-34.2, 2.5)]
DECK = B(-13.31, -31.31, 11.21, -22.0)                                # open terrace on the rock wall, at the level of the first floor
YARD = -0.75                                                          # the forecourt below the terrace
Z0, STOREY, RINGS = 14.6, 2.74, 17                                    # foot of the lowest ring
B1, G1, B2, TOP = 3.9, 5.7, 7.9, 10.0                                 # base: lower band, windows, upper band


def materials(k):
    m = k.material
    m("ring", "#b9bfbf", 0.7, pattern="ashlar", size=(1.86, 1.4), color2="#989f9f", vary=0.07, line=0.012)
    m("window", "#39434a", 0.12, pattern="panes", size=(0.93, 1.5), color2="#c3c8c8", line=0.09, vary=0.3, kind="window", lit=0.4)
    m("frame", "#c6cac8", 0.7, vary=0.05)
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


def rooms(k, r, z0, z1, bays, pieces, start):
    """One storey of windows round the tower; every bay (one room) has a number of its own, which decides about its curtain and its light at night."""
    with k.use("window"):
        for _ in k.ring(bays, 0, start=start):
            q = np.linspace(0, 2 * math.pi / bays, pieces + 1)
            p = [(r * math.sin(a), -r * math.cos(a)) for a in q]
            v = [(*c, z) for z in (z0, z1) for c in p]
            uv = [(r * a, z) for z in (0, z1 - z0) for a in q]
            m = pieces + 1
            k.mesh(v, [t for i in range(pieces) for t in ((i, i + 1, i + 1 + m), (i, i + 1 + m, i + m))], uv=uv, aux=k.rng.random())


def tower(k):
    n = 48                                                             # the kit halves the number of sides at each coarser level
    with k.at(*C):
        with k.use("boards"):
            k.lathe([(10.8, TOP - 0.2), (10.8, 12.4)], n)
        with k.use("glass"):
            k.lathe([(10.8, 12.4), (10.8, 13.4)], n)
        with k.use("under"):
            k.lathe([(10.8, 13.4), (13.7, Z0 - 0.3), (R, Z0 - 0.3)], n, crease=30)
        if k.lod == 0:                                                 # brackets below the lowest ring
            with k.use("under"):
                for a in k.ring(22, 0):
                    k.beam((0, -10.8, 12.9), (0, -13.3, Z0 - 0.62), 0.35, 0.4)
        for i in range(RINGS):
            z = Z0 + STOREY * i
            with k.use("ring"):
                if k.lod < 2:
                    k.lathe([(R - 0.5, z - 0.22), (R - 0.08, z - 0.3), (R + 0.06, z - 0.18), (R + 0.14, z + 0.98), (R - 0.5, z + 1.06)], n, crease=30)
                else:
                    k.lathe([(R, z - 0.3), (R + 0.1, z + 1.06)], n)
            if k.lod < 2:
                rooms(k, R - 0.42, z + 1.0, z + STOREY - 0.2, n // 2, 2 if k.lod == 0 else 1, 180 / n)
                if k.lod == 0:
                    with k.use("panel"):
                        for a in k.ring(n // 2, R - 0.42, start=180 / n):
                            k.face([(-0.42, -0.07, z + 1.02), (0.42, -0.07, z + 1.02), (0.42, -0.07, z + STOREY - 0.24), (-0.42, -0.07, z + STOREY - 0.24)])
                    with k.use("frame"):                               # white posts between the windows
                        for a in k.ring(n // 2, R - 0.42, start=180 / n):
                            for t in (0.5, 1.42, 2.3, 3.22):
                                q = t / (R - 0.4)
                                x, y = (R - 0.36) * math.sin(q), (R - 0.42) - (R - 0.36) * math.cos(q)
                                w = 0.07 if t in (0.5, 3.22) else 0.11
                                k.face([(x - w * math.cos(q), y - w * math.sin(q), z + 1.02), (x + w * math.cos(q), y + w * math.sin(q), z + 1.02), (x + w * math.cos(q), y + w * math.sin(q), z + STOREY - 0.24), (x - w * math.cos(q), y - w * math.sin(q), z + STOREY - 0.24)])
        if k.lod == 2:                                                 # far away: one dark core behind the rings
            for i in range(RINGS):
                rooms(k, R - 0.35, Z0 + STOREY * i, Z0 + STOREY * (i + 1), n // 4, 1, 0)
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
    porch = Polygon([(-36.25, -11.1), (-8.7, -10.3), (-8.7, -6.2), (-36.25, -7.0)])        # open ground floor behind the pillars
    upper = P.difference(DECK)
    low = upper.difference(porch)
    with k.use("stone"):                                               # plinth in the slope
        k.prism(low, -4.0, 0.0, top=False)
    with k.use("boards"):
        k.prism(low, 0.0, B1, top=False)
    ring = [p for p in shapely.geometry.polygon.orient(upper).exterior.coords][:-1]
    with k.use("boards"):
        k.prism(upper, B1, G1, bottom=True, top=False)
        sweep(k, [(0, B2), (0.25, B2), (0.25, TOP), (-0.4, TOP + 0.05)], ring, True)
        sweep(k, [(-0.3, B1), (0.2, B1), (0.2, G1), (-0.4, G1 + 0.05)], ring, True)
    G = upper.buffer(-0.35, join_style="mitre")
    with k.use("glass"):
        k.prism(G, G1, B2 + 0.1, top=False)
    with k.use("roof"):
        k.flat(upper, TOP)
        k.flat(upper, B2 + 0.02, up=False) if k.lod < 2 else None
    with k.use("stone"):                                               # rock wall of the wing on the right, with its terrace
        k.prism(DECK, -4.5, B1, top=False)
        k.prism(DECK.difference(DECK.buffer(-0.45, join_style="mitre")).difference(B(-12.8, -23.0, 10.7, -21.0)), B1, B1 + 0.75)
    with k.use("paving"):
        k.flat(DECK, B1 + 0.02)
    a, b = np.array(BASE[0]), np.array(BASE[1])
    with k.along(a, b) as L:                                           # frame of the front: x along it, -y to the street
        with k.use("shop"):
            k.face([(0.1, 3.9, 0.0), (L, 3.9, 0.0), (L, 3.9, B1), (0.1, 3.9, B1)])
        if k.lod < 2:
            with k.use("steel"):
                for i in range(6):
                    k.box(0.32, 0.32, B1, 0.6 + (L - 1.2) * i / 5, 0.45, 0.0, top=False)
            with k.use("paving"):                                      # terrace, five steps up to the door
                k.prism(B(-0.4, -3.6, L, 3.95), YARD - 0.8, 0.0)
                for i in range(4):
                    k.prism(B(16.0, -3.6 - 0.38 * (i + 1), 24.6, -3.6), YARD - 0.8, -0.15 * (i + 1))
            with k.use("stone"):                                       # low walls at the edge of the terrace, 0.45 m high, to sit and to slide on
                for x0, x1 in ((-0.4, 16.0), (24.6, L)):
                    k.prism(B(x0, -4.0, x1, -3.6), YARD - 0.8, 0.45)
                k.prism(B(-0.8, -4.0, -0.4, -0.2), YARD - 0.8, 0.45)
            with k.use("awning"):                                      # canvas over the door
                t = np.linspace(0, math.pi / 2, 5)
                for p, q in zip(t[:-1], t[1:]):
                    p, q = (-0.2 - 2.6 * math.cos(p), 2.4 + 1.2 * math.sin(p)), (-0.2 - 2.6 * math.cos(q), 2.4 + 1.2 * math.sin(q))
                    f = [(16.6, *p), (24.0, *p), (24.0, *q), (16.6, *q)]
                    k.face(f); k.face([(x, y + 0.04, z - 0.03) for x, y, z in f[::-1]])       # canvas with an inner side of its own
            with k.use("letter"):                                      # lettering on the upper band
                sign(k, "HOTEL BUDAPEST", 1.15, 0.14, L / 2, B2 + 0.45, -0.28, 0.72)
    if k.lod == 0:
        with k.use("steel"):                                           # mullions between the bands, on the sides that one sees
            for a, b in zip(ring, ring[1:] + ring[:1]):
                if min(a[1], b[1]) < -3.9 or max(a[0], b[0]) < -34:
                    with k.along(a, b) as L:
                        for x in np.arange(0.9, L, 1.8):
                            k.box(0.1, 0.12, B2 - G1, x, 0.3, G1, top=False)
        a = np.array(BASE[0]); d = (np.array(BASE[1]) - a) / np.linalg.norm(np.array(BASE[1]) - a); n = np.array([d[1], -d[0]])
        for t in (16.0, 24.6):
            p, q = a + d * t + n * 3.7, a + d * t + n * 5.2
            rail(k, [(*p, 0.0), (*q, -0.6)], 0.9, 0.035, 2.0, 0, "metal")
        rail(k, [(-13.1, -22.4, B1 + 0.75), (-13.1, -31.1, B1 + 0.75), (11.0, -31.1, B1 + 0.75), (11.0, -26.4, B1 + 0.75)], 0.45, 0.03, 2.2, 0, "metal")
    if k.lod < 2:                                                      # ivy over the rock wall: lumpy sheets with a ragged lower edge
        for a, b in (((-13.3, -21.8), (-13.3, -31.3)), ((-13.3, -31.3), (4.0, -31.3))):
            with k.along(a, b) as L:
                nx, nz = (round(L / 0.6), 8) if k.lod == 0 else (round(L / 1.8), 3)
                d = 0.08 + 0.45 * k.rng.random((nx + 1, nz + 1))
                d[0] = d[-1] = d[:, 0] = d[:, -1] = 0.02                # the sheet closes on the wall all round
                low = -1.0 + 2.6 * k.rng.random(nx + 1)
                P = [[(L * i / nx, -d[i, j], low[i] + (B1 + 0.8 - low[i]) * j / nz) for j in range(nz + 1)] for i in range(nx + 1)]
                with k.use("ivy"), k.nocollide():
                    quads(k, [[P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]] for i in range(nx) for j in range(nz)])
    with k.use("roof"):                                                # plant on the roof of the base
        k.box(8, 5, 1.6, 12.0, -14.0, TOP)


def build(k):
    materials(k)
    base(k)
    tower(k)
    for x in (-33, -27, -21, -15):                                     # lamps under the ceiling of the open ground floor
        k.lamp(x, -9.0, 3.3, 20)
    for a in (200, 245, 290, 335):
        q = math.radians(a)
        k.flood(C[0] + 13.0 * math.cos(q), C[1] + 13.0 * math.sin(q), 10.4, 40)


if __name__ == "__main__":
    write("korszallo", build, front=FRONT, ground=GROUND, pads=[([(-38.0, -21.0), (-9.0, -20.2), (-9.0, -6.5), (-38.0, -7.5)], YARD - 0.12)],
          info={"name": "Hotel Budapest", "year": 1967, "architect": "Gyorgy Szrogh"})
