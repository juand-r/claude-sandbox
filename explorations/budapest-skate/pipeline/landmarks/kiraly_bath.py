"""Kiraly Bath, Turkish part about 1570, house at the street 1796-1827 by Mathias Schmidt.              run: python landmarks/kiraly_bath.py

Frame of docs/landmarks.md: front looks east to Fo utca, x runs north, z = 0 at 103.5 m above the sea.
Looked up: outlines of the four parts from the map, main dome 10 m wide with its top at 10 m, stone walls 4 to 6 m, ridge of the house 14 m, eaves 8 m (docs/landmarks.md, rough values).
From photographs 01, 02, 04: green house with a gable to the north, balcony on brackets under a pointed gable; three smaller domes in a row on the north side, sheets of green copper with seams and
round glass eyes; three barred windows with stone frames in the north wall. From 08: yellow court with tall white windows and pillars.
Guessed: places of the domes inside the outline, number of windows of the house, the plain rear wings.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.kit import arched, rect, round_  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_14 import CLASSIC, STRING, facing, leaning, moulding, place, relief, scaled, sheet  # noqa: E402

FOOT = -0.6
BATH = (7.55, 26.75, -21.35, -5.0)                                     # x0, x1, y0, y1 of the Turkish part
HOUSE = (-26.85, 7.5, -29.7, -17.5)
DOMES = [(13.4, -13.0, 5.2, 6.9, 3.1), (23.3, -18.2, 2.55, 4.75, 1.75), (23.0, -12.6, 2.9, 4.75, 1.95), (23.3, -7.2, 1.75, 4.75, 1.25)]          # x, y, radius, foot, height


def materials(k):
    k.material("rubble", "#8d877b", pattern="rustic", size=(0.55, 0.3), line=0.025, color2="#5f594f", color3="#7f6657", vary=0.42, rough=0.96)
    k.material("stone", "#96918a", vary=0.14, rough=0.92)
    k.material("copper", "#6a7771", pattern="seams", size=(0.75, 1.6), line=0.04, color2="#57675f", vary=0.2, rough=0.6)
    k.material("green", "#889077", vary=0.08, rough=0.92)
    k.material("darkgreen", "#646c55", vary=0.12, rough=0.93)
    k.material("yellow", "#a5905f", vary=0.08, rough=0.92)
    k.material("white", "#bdbab2", vary=0.06, rough=0.88)
    k.material("tiles", "#5b5450", pattern="tiles", size=(0.2, 0.3), line=0.018, color2="#3c3735", vary=0.28, rough=0.92)
    k.material("redtiles", "#6f564c", pattern="tiles", size=(0.2, 0.3), line=0.018, color2="#553a31", vary=0.28, rough=0.92)
    k.material("glass", "#2a3137", rough=0.1, kind="window", pattern="panes", size=(0.5, 0.6), color2="#bdb9ae", line=0.05, lit=0.4)
    k.material("frame", "#c4c1b8", rough=0.7)
    k.material("iron", "#34363a", rough=0.5, metal=0.5)
    k.material("eye", "#a9bdc0", kind="window", rough=0.15, lit=0.7)
    k.material("door", "#5a4a3a", pattern="planks", size=(0.16, 3.0), line=0.012, color2="#392e24", vary=0.12, rough=0.75)
    k.material("gold", "#b0903f", rough=0.35, metal=0.8)
    k.material("paving", "#8b867c", pattern="paving", size=(0.5, 0.5), line=0.012, color2="#6a655c", vary=0.14, rough=0.95)


def dome(k, x, y, r, z, h, moon=False):
    """Low dome of copper sheets on a stone ring, with rows of glass eyes."""
    n = (28, 14, 8)[k.lod] if r > 3 else (20, 10, 6)[k.lod]
    m = (7, 4, 2)[k.lod]
    t = np.linspace(0, math.pi / 2, m + 1)
    prof = [(r * math.cos(a), h * math.sin(a)) for a in t]
    with k.use("copper"):
        k.lathe([(r + 0.32, -0.12), (r + 0.3, 0.0), *[(max(a, 0.0), b) for a, b in prof]], n, x, y, z, crease=50)
        if k.lod < 2:                                                # raised seams
            for i in range(16 if r > 3 else 10):
                a = 2 * math.pi * i / (16 if r > 3 else 10)
                p = [(x + (q + 0.02) * math.cos(a), y + (q + 0.02) * math.sin(a), z + b + 0.03) for q, b in prof[:-1]]
                if k.lod == 0:
                    k.tube(p, 0.045, 3, caps=False)
    if k.lod < 2:
        for row, share in enumerate((0.25, 0.5, 0.75)[:3 if r > 3 else 2]):
            a = math.pi / 2 * share
            q, b = r * math.cos(a), h * math.sin(a)
            slope = math.degrees(math.atan2(r * math.sin(a), h * math.cos(a)))
            count = (10, 8, 5)[row] if r > 3 else (6, 4)[row]
            for i in range(count):
                with k.at(x, y), facing(k, q, 360 * (i + 0.5 * (row % 2)) / count, z + b), leaning(k, slope):
                    with k.use("copper"):
                        relief(k, round_(0, 0, 0.24, n=8)[0].difference(round_(0, 0, 0.16, n=8)[0]), 0.14)
                    with k.use("eye"):
                        sheet(k, round_(0, 0, 0.17, n=8)[0], -0.09)
    if moon:
        with k.use("gold"), k.nocollide():
            k.lathe([(0.06, 0), (0.05, 0.5), (0.14, 0.6), (0.14, 0.72), (0.04, 0.85), (0.03, 1.0)], 6 if k.lod == 0 else 3, x, y, z + h)
            if k.lod < 2:
                p = [(0.27 * math.cos(a), 0.27 * math.sin(a)) for a in np.linspace(math.radians(130), math.radians(410), 13)]
                q = [(0.2 * math.cos(a), 0.09 + 0.2 * math.sin(a)) for a in np.linspace(math.radians(410), math.radians(130), 13)]
                with k.at(x, y - 0.02, z + h + 1.25):
                    k.plate(Polygon(p + q).buffer(0), 0.04)


def turkish(k):
    x0, x1, y0, y1 = BATH
    low, high = 4.3, 6.3
    xm = 19.4                                                         # the cube of the great dome ends here
    windows = {"n": [rect(q, 1.75, 1.05, 1.25) for q in (3.3, 8.2, 13.1)], "e": [rect(3.0, 1.75, 1.0, 1.2), rect(9.4, 1.75, 1.0, 1.2)]}
    walls = [((x0, y0), (x1, y0), windows["e"]), ((x1, y0), (x1, y1), windows["n"]), ((x1, y1), (x0, y1), [])]
    for a, b, holes in walls:
        with k.along(a, b) as L:
            with k.use("rubble"):
                k.wall(L, low - FOOT, holes, 0.45, z=FOOT, reveal="stone")
            with k.use("stone"):
                moulding(k, [(0, low - 0.05), (L, low - 0.05)], [(0, 0), (0.22, 0.05), (0.26, 0.16), (-0.35, 0.3)])
                if k.lod < 2:
                    for p, _ in holes:
                        c = p.centroid
                        relief(k, box(c.x - 0.85, c.y - 0.95, c.x + 0.85, c.y + 0.95).difference(p), 0.09)
            if k.lod == 0:
                with k.use("iron"):
                    for p, _ in holes:
                        c = p.centroid
                        for d in (-0.3, -0.1, 0.1, 0.3):
                            k.box(0.03, 0.03, 1.25, c.x + d, 0.12, c.y - 0.62)
                        for d in (-0.35, 0.0, 0.35):
                            k.box(1.05, 0.03, 0.03, c.x, 0.12, c.y + d)
                with k.use("rubble"):                                 # buttress-like patches
                    for q in (L * 0.38, L * 0.66):
                        k.box(0.8, 0.16, low - 0.2, q, -0.05, FOOT + 0.6)
    with k.use("paving"):
        k.flat(box(x0, y0, x1, y1), low + 0.2)
    # raised storey behind the edge, cut corners; then the octagon of the great dome
    with k.use("rubble"):
        k.prism([(x0 + 0.4, y0 + 1.6), (xm - 1.2, y0 + 1.6), (xm, y0 + 2.8), (xm, y1 - 2.0), (xm - 1.2, y1 - 0.8), (x0 + 0.4, y1 - 0.8)], low, high - 0.2)
        k.lathe([(5.95, high - 0.3), (5.95, 6.8)], 8, DOMES[0][0], DOMES[0][1], crease=10, a0=22.5, a1=382.5)
    with k.use("stone"):
        k.lathe([(5.95, 6.68), (6.2, 6.76), (6.2, 6.9), (5.3, 6.98)], 8, DOMES[0][0], DOMES[0][1], crease=10, a0=22.5, a1=382.5)
        for x, y, r, z, h in DOMES[1:]:
            k.lathe([(r + 0.55, low), (r + 0.55, z - 0.1), (r + 0.62, z - 0.08), (r + 0.62, z + 0.02), (r, z + 0.06)], 8, x, y, crease=10, a0=22.5, a1=382.5)
    for i, (x, y, r, z, h) in enumerate(DOMES):
        dome(k, x, y, r, z, h, i == 0)


def window(k, x, z, w, h, hood=True):
    if k.lod < 2:
        with k.use("white"):
            relief(k, box(x - w / 2 - 0.16, z - 0.05, x + w / 2 + 0.16, z + h + 0.2).difference(box(x - w / 2, z, x + w / 2, z + h)), 0.06)
            k.box(w + 0.5, 0.2, 0.1, x, -0.09, z - 0.12, bottom=True)
            if hood:
                k.box(w + 0.5, 0.22, 0.12, x, -0.1, z + h + 0.24, bottom=True)


def slab(k, q, t=0.1):
    """Slope of a roof with its edges and a white underside. q: corners counter-clockwise from above."""
    k.face(q)
    low = [(a, b, c - t) for a, b, c in q]
    with k.use("white"):
        k.face(low[::-1])
        for i in range(len(q)):
            j = (i + 1) % len(q)
            k.face([low[i], low[j], q[j], q[i]])


def house(k):
    """Two storeys along the street with a gable to the north, balcony in the middle under a small pointed gable."""
    x0, x1, y0, y1 = HOUSE
    eaves, ridge = 8.0, 14.0
    L, D = x1 - x0, y1 - y0
    with k.at(x0, y0):
        n = 11
        c = [(i + 0.5) * L / n for i in range(n)]
        up = [rect(q, 4.75, 1.1, 2.0) for q in c]
        down = [arched(q, 0.9 if i != n // 2 else 0.02, 1.2 if i != n // 2 else 2.4, 2.1 if i != n // 2 else 3.2, n=8, fill="window" if i != n // 2 else "door") for i, q in enumerate(c)]
        with k.use("darkgreen"):
            k.wall(L, 3.95 - FOOT, down, 0.3, z=FOOT, frame="frame", bars=(1, 2), reveal="white")
        with k.use("green"):
            k.wall(L, eaves - 3.95, up, 0.2, z=3.95, frame="frame", bars=(1, 2), reveal="white")
        for q in c:
            window(k, q, 4.75, 1.1, 2.0)
        with k.use("white"):
            moulding(k, [(0, 3.85), (L, 3.85)], scaled(STRING, 0.14, 0.26))
            moulding(k, [(0, 7.45), (L, 7.45)], scaled(CLASSIC, 0.55, 0.55))
            if k.lod < 2:
                for q in np.linspace(0, L, 5):
                    k.box(0.5, 0.12, 3.6, min(max(q, 0.25), L - 0.25), -0.05, 4.0, top=False)
        m = c[n // 2]
        with k.use("stone"):
            for a, b in ((0, m - 1.2), (m + 1.2, L)):                 # on both sides of the door
                k.box(b - a, 0.12, 0.7 - FOOT, (a + b) / 2, -0.06, FOOT)
        with k.at(m, 0):                                              # balcony, gable above it
            with k.use("stone"):
                k.box(8.6, 1.35, 0.2, 0, -0.67, 4.0, bottom=True)
                if k.lod < 2:
                    for q in (-3.9, -1.7, 1.7, 3.9):
                        with k.at(q - 0.14, 0), k.at(yaw=-90):
                            k.plate(Polygon([(0, 3.1), (0.25, 3.2), (0.6, 3.75), (1.2, 3.85), (1.2, 4.0), (0, 4.0)]), 0.28)
                    k.balustrade([(-4.25, 0), (-4.25, -1.28), (4.25, -1.28), (4.25, 0)], h=0.95, z=4.2)
            with k.use("green"):
                sheet(k, [(-4.4, 7.9), (4.4, 7.9), (0, 10.4)], -0.3)
            with k.use("white"):
                moulding(k, [(-4.9, 7.95), (0, 10.55), (4.9, 7.95)], scaled(CLASSIC, 0.45, 0.4), -0.3)
                if k.lod < 2:
                    for q in (-3.75, -1.55, 1.55, 3.75):
                        k.box(0.42, 0.3, 3.3, q, -0.15, 4.2)
            with k.use("tiles"):
                for s in (-1, 1):
                    q = [(0, -0.7, 10.95), (0, 3.4, 10.95), (s * 4.95, 0.3, 8.35), (s * 4.95, -0.7, 8.35)]
                    slab(k, q if s < 0 else q[::-1])
        # roof with its ridge along the street
        t = (ridge - eaves) / (D / 2)
        with k.use("tiles"):
            for y, s in ((-0.5, 1), (D + 0.5, -1)):
                z = eaves - 0.5 * t + 0.35
                q = [(-0.02, y, z), (L + 0.22, y, z), (L + 0.22, D / 2, ridge + 0.1), (-0.02, D / 2, ridge + 0.1)]
                slab(k, q if s > 0 else q[::-1])
        for x, a, b in ((L, 0, D), (0, D, 0)):
            with k.along((x, a), (x, b)) as W:
                hollow = [rect(q, 4.75, 1.1, 2.0) for q in (3.0, 8.6)] + [rect(W / 2 + d, 9.6, 0.6, 0.9) for d in (-1.2, 1.2)] if x else []
                with k.use("green"):
                    k.wall(W, ridge, hollow, 0.2, outline=[(0, 3.95), (W, 3.95), (W, eaves), (W / 2, ridge), (0, eaves)], frame="frame", bars=(1, 2), reveal="white")
                with k.use("darkgreen"):
                    k.wall(W, 3.95 - FOOT, z=FOOT)
                if x:
                    for q in (3.0, 8.6):
                        window(k, q, 4.75, 1.1, 2.0)
                    with k.use("white"):
                        moulding(k, [(-0.45, eaves - 0.32), (W / 2, ridge), (W + 0.45, eaves - 0.32)], scaled(STRING, 0.16, 0.34))
                        sheet(k, [(-0.45, eaves - 0.34), (W / 2, ridge - 0.02), (W + 0.45, eaves - 0.34), (W + 0.45, eaves), (W / 2, ridge + 0.32), (-0.45, eaves)], 0.02, back=True)
                        moulding(k, [(0, 3.85), (W, 3.85)], scaled(STRING, 0.14, 0.26))
        with k.along((L, D), (0, D)) as W:
            with k.use("green"):
                k.wall(W, eaves + 0.2 - FOOT, [rect((i + 0.5) * W / 9, z, 1.1, 1.7) for i in range(9) for z in (1.2, 4.8)], 0.2, z=FOOT, frame="frame", bars=(1, 2), reveal="white")
        if k.lod < 2:
            with k.use("white"):
                for q in (6.0, 19.0, 28.0):
                    k.box(0.75, 0.75, 2.6, q, D / 2 + 1.0, 12.6)
                    k.box(0.9, 0.9, 0.16, q, D / 2 + 1.0, 15.0, bottom=True)


def shed(k, ring, z, wall, h=2.0, tiles="redtiles", holes=True):
    """Low rear wing over a convex footprint with a hipped roof."""
    P = Polygon(ring)
    P = Polygon(list(P.exterior.coords)[:-1] if P.exterior.is_ccw else list(P.exterior.coords)[:-1][::-1])
    c = list(P.exterior.coords)
    for a, b in zip(c[:-1], c[1:]):
        with k.along(a, b) as L, k.use(wall):
            n = int(L // 3.2) if holes else 0
            k.wall(L, z - FOOT, [rect((i + 0.5) * L / n, 1.0, 1.1, 1.9) for i in range(n)], 0.18, z=FOOT, frame="frame", bars=(1, 2), reveal="white")
    with k.use(tiles):
        k.hip_roof(P, h, z, over=0.35)
    with k.use("white"):
        k.cornice(c[:-1], 0.35, 0.3, z - 0.3, closed=True, kind="simple")


def court(k):
    """Four low wings round the garden: yellow walls with tall windows between flat pillars, tiled roofs."""
    out = [(-4.6, -4.9), (26.8, -5.1), (26.9, 29.0), (-4.3, 29.3)]
    inn = [(-1.5, -2.1), (21.6, -2.3), (21.8, 26.0), (-1.3, 26.2)]
    z, top = 3.9, 6.1
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(out, inn)]
    for i in range(4):
        j = (i + 1) % 4
        with k.along(out[i], out[j]) as L, k.use("yellow" if i else "green"):
            n = int(L // 4) if i else 0
            k.wall(L, z - FOOT, [rect((q + 0.5) * L / n, 1.3, 1.1, 1.8) for q in range(n)], 0.2, z=FOOT, frame="frame", bars=(1, 2), reveal="white")
        with k.along(inn[j], inn[i]) as L:
            n = int(L // 2.3)
            w = L / n
            with k.use("yellow"):
                k.wall(L, z - FOOT, [rect((q + 0.5) * w, 0.75, 1.45, 2.25) for q in range(n)], 0.16, z=FOOT, frame="frame", bars=(2, 2), reveal="white")
                if k.lod < 2:
                    for q in range(n + 1):
                        k.box(0.36, 0.14, 3.0, q * w, -0.06, 0.0)
            with k.use("white"):
                moulding(k, [(0, 3.05), (L, 3.05)], scaled(STRING, 0.2, 0.3))
                moulding(k, [(0, 3.62), (L, 3.62)], scaled(STRING, 0.3, 0.3))
        with k.use("redtiles"):
            grow = lambda p, d: (p[0] + d * np.sign(p[0] - 11), p[1] + d * np.sign(p[1] - 12))
            a, b = grow(out[i], 0.3), grow(out[j], 0.3)
            k.face([(*a, z), (*b, z), (*mid[j], top), (*mid[i], top)])
            a, b = grow(inn[i], -0.35), grow(inn[j], -0.35)
            k.face([(*b, z), (*a, z), (*mid[i], top), (*mid[j], top)])
    with k.use("stone"):
        k.lathe([(1.7, -0.2), (1.7, 0.45), (1.4, 0.45), (1.4, 0.2), (0, 0.2)], 14, 8.0, 9.0, crease=20)            # tub in the garden


def build(k):
    materials(k)
    turkish(k)
    house(k)
    court(k)
    shed(k, [(-4.4, 29.3), (-27.3, 29.5), (-27.2, 21.6), (-4.4, 21.4)], 5.4, "yellow", 2.6)
    shed(k, [(-9.4, 21.4), (-9.5, 3.9), (-4.6, 3.9), (-4.4, 21.4)], 4.2, "yellow", 1.4, holes=False)
    shed(k, [(-26.9, -12.1), (7.5, -12.3), (7.6, -5.0), (-11.4, -3.5), (-26.9, -3.3)], 5.4, "green", 2.8)
    shed(k, [(-26.9, -17.6), (-16.4, -17.6), (-16.5, -12.1), (-26.9, -12.1)], 6.4, "green", 2.0, holes=False)
    for x, y in ((16.0, -22.6), (27.9, -13.0)):
        k.lamp(x, y, 3.0, 7)
    k.lamp(-9.6, -30.6, 3.3, 7)
    k.lamp(10.0, 12.0, 2.6, 12)


if __name__ == "__main__":
    light_weight()
    export("kiraly_bath", build, **place("kiraly_bath"), rays=(48, 24, 24), replaces=["r7094384", "w249666309", "w481583655", "w481583656"], info={"name": "Kiraly Bath", "local": "Király fürdő", "year": 1570})
