"""Southern railway station (Deli palyaudvar, Gyorgy Kovari, 1970-1975): long low hall of dark glass between white bands.

    python landmarks/deli_station.py            writes web/data/landmarks/deli_station.bin and .json

Frame: -y = the front to Krisztina korut (compass 2 degrees), z = 0 is the street in front, the platforms lie 3.1 m higher behind the hall (terrain data 124.1 and 127.2 m).

Sources. Outline: OpenStreetMap w706621044 (91.7 x 140.6 m) with the saw-toothed back and the narrow office wing along Alkotas utca.
Heights from photograph 01 (scale 20.7 pixels a metre at the front, eye level from the cars): lower white band 2.3 to 3.7 m, glass to 8.5, roof edge to 9.9 m above the street; the open
ground floor lies lower than the street behind a white parapet, 1.2 m is estimated. Round glass drum on the roof: photograph 01. Control room, lettering and broad outside stairs:
photograph 02. Office wing: only a corner in photograph 05, its three storeys are estimated.
Railway offices beside the platforms: OpenStreetMap w478139471 (13.6 x 190 m, 4 storeys, 22 m); photograph 05 shows its bulging concrete bands, long rows of windows and a set-back top storey. The map lets
it reach under the front of the hall, but photograph 02 shows only sky there: it begins behind the hall here. It is part of this model because the city drew it with a tiled roof.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import rect  # noqa: E402
from shared_lipotvaros import panel, quads, stamp, sweep  # noqa: E402
from shared_5 import sign  # noqa: E402
from shared_g13 import place, rail, write  # noqa: E402
from shared_ground import Ground  # noqa: E402

FRONT = [(-36.3, -70.3), (-28.2, -67.9), (-17.6, -65.1), (-12.7, -63.9), (-9.8, -63.3), (-6.9, -63.0), (-1.1, -62.6), (31.3, -64.4), (46.7, -64.1)]
BACK = [(45.6, -7.4), (35.6, -7.5), (33.3, -8.3), (32.8, -5.8), (25.2, -8.4), (24.2, -5.7), (16.3, -8.4), (15.3, -5.8), (8.3, -8.2), (7.3, -5.3), (-1.3, -8.3), (-2.2, -5.6), (-9.0, -7.9), (-9.9, -5.4),
        (-18.6, -8.5), (-19.5, -5.9), (-26.6, -8.4), (-27.5, -5.7), (-37.2, -9.4), (-27.2, -37.9), (-45.0, -42.9)]
WING = [(35.6, -7.5), (45.6, -7.4), (44.5, 69.5), (37.9, 69.4), (36.2, 70.3), (37.1, 14.4), (34.9, 13.4)]
B0, B1, G1, TOP = 2.3, 3.7, 8.5, 9.9                                  # lower band, glass, roof edge
OFFICES = [(-27.6, -36.6), (-78.4, 120.5), (-91.3, 116.4), (-40.4, -40.8)]          # north end cut off behind the hall
FLOOR, PLATFORM = -1.2, 3.1                                           # open ground floor, platforms
YC, YS = -56.5, -77.0                                                 # shop fronts, edge of the forecourt to the street
PIT = B(-33.5, YS, 31.0, YC)                                           # sunken floor: forecourt and the open part under the hall


def materials(k):
    m = k.material
    m("band", "#b9bcb9", 0.6, pattern="ashlar", size=(1.65, 1.4), color2="#8d918f", vary=0.12, line=0.02)
    m("fascia", "#a5a7a2", 0.6, 0.2, pattern="seams", size=(1.1, 2.0), color2="#7e807b", vary=0.12, line=0.025)
    m("glass", "#161b1c", 0.07, pattern="panes", size=(1.65, 2.4), color2="#0d1011", line=0.03, kind="window", lit=0.55)
    m("shop", "#2b2f30", 0.1, pattern="panes", size=(1.5, 2.6), color2="#6c6f6c", line=0.06, kind="window", lit=0.95)
    m("concrete", "#8a8881", 0.92, pattern="bands", size=(1.0, 0.2), color2="#7a7870", vary=0.2, line=0.012)
    m("marble", "#b5b7b3", 0.6, pattern="ashlar", size=(1.0, 0.9), color2="#8b8e8b", vary=0.18, line=0.01)
    m("step", "#8f8b83", 0.8, pattern="paving", size=(1.5, 0.35), color2="#65625c", vary=0.15, line=0.012)
    m("floor", "#8b877f", 0.75, pattern="paving", size=(0.8, 0.8), color2="#706c65", vary=0.15, line=0.012)
    m("cast", "#96948d", 0.92, pattern="seams", size=(1.4, 4.0), color2="#7c7a74", vary=0.2, line=0.03)
    m("dark", "#26282a", 0.6, 0.3, vary=0.1)
    m("ceiling", "#3a3a39", 0.85, pattern="seams", size=(0.2, 3.0), color2="#2a2a2a", line=0.03)
    m("steel", "#9a9d9f", 0.35, 0.8, vary=0.08)
    m("roof", "#6b6963", 0.95, vary=0.3)
    m("white", "#c8c9c4", 0.6, vary=0.08)
    m("office", "#313b41", 0.1, pattern="panes", size=(1.5, 1.7), color2="#a9aba7", line=0.08, kind="window", lit=0.35)
    m("red", "#a8402f", 0.6, vary=0.15)
    m("yellow", "#b8963c", 0.6, vary=0.15)
    m("orange", "#b5652f", 0.6, vary=0.15)
    m("green", "#53663a", 1.0, vary=0.4)
    m("soil", "#4d4030", 1.0, vary=0.4)
    m("lamp", "#ffe6b8", 0.4, kind="light", lit=0.95)
    m("neon", "#dfe9ee", 0.4, kind="light", lit=0.9)


def hall(k):
    ring = FRONT + BACK
    P = Polygon(ring)
    lod = k.lod
    n = len(ring)
    # glass, set back behind the bands
    G = P.buffer(-0.42, join_style="mitre")
    with k.use("glass"):
        k.prism(G, B1 - 0.1, G1 + 0.1, top=False)
        for i in range(n):                                            # towards the platforms the glass reaches the ground
            a, b = ring[i], ring[(i + 1) % n]
            if a[1] > -10 and b[1] > -10 and a[0] < 36:
                with k.along(a, b) as L:
                    k.wall(L, B1 - PLATFORM + 0.3, z=PLATFORM - 0.3)
                    with k.use("concrete"):
                        k.wall(L, PLATFORM + 0.7, z=-1.0)
    shell = [(0.0, B0), (0.12, B0), (0.12, B1), (-0.5, B1)]
    edge = [(-0.5, G1), (0.18, G1), (0.42, TOP - 0.12), (0.42, TOP), (-0.8, TOP)]
    side = ring[:9] + [BACK[0]]                                       # front and Alkotas utca
    east = [BACK[-3], BACK[-2], BACK[-1], FRONT[0]]
    with k.use("band"):
        sweep(k, shell, side); sweep(k, shell, east)
    with k.use("fascia"):
        sweep(k, edge, ring, True)
    # walls below the band on both sides
    with k.use("marble"):
        for a, b in ((FRONT[-1], BACK[0]), (BACK[-3], BACK[-2]), (BACK[-2], BACK[-1]), (BACK[-1], FRONT[0])):
            with k.along(a, b) as L:
                k.wall(L, B0 + 2, z=-2)
    with k.use("roof"):
        k.flat(P, TOP - 0.05)
    if lod < 2:
        with k.use("white"):                                          # clamps of the glass and brackets of the roof edge
            for a, b in zip(side, side[1:]):
                with k.along(a, b) as L:
                    m = max(1, round(L / 3.3))
                    quads(k, [[(L * (i + 0.5) / m - 0.07, 0.39, z), (L * (i + 0.5) / m + 0.07, 0.39, z), (L * (i + 0.5) / m + 0.07, 0.39, z + 0.14), (L * (i + 0.5) / m - 0.07, 0.39, z + 0.14)] for i in range(m) for z in (6.1,)])
                    if lod == 0:
                        for i in range(m):
                            k.box(0.12, 0.3, 0.2, L * (i + 0.5) / m, -0.5, TOP - 0.35, bottom=True)
        with k.along((-24.6, -66.98), (-9.4, -63.2)) as L, k.use("dark"):
            sign(k, "DÉLI PÁLYAUDVAR", 0.82, 0.12, L / 2, B0 + 0.24, -0.16, 1.25)
        with k.along((-24.6, -66.98), (-9.4, -63.2)) as L, k.use("neon"):
            k.box(L * 0.92, 0.1, 0.06, L / 2, -0.3, B1 + 0.02)
    # drum of glass and control room on the roof
    seg = (24, 14, 8)[lod]
    with k.at(25, -35, TOP):
        with k.use("glass"):
            k.lathe([(5.0, -0.1), (5.0, 2.4)], seg)
        with k.use("dark"):
            k.lathe([(5.0, 2.4), (5.2, 2.45), (5.2, 2.65), (0, 2.75)], seg, crease=30)
    with k.along((-24.0, -58.5), (-9.0, -55.0)) as L, k.at(L / 2, 0, TOP):
        with k.use("concrete"):
            k.box(14.5, 5.0, 1.5, 0, 2.5, -0.1); k.box(15.2, 5.8, 1.2, 0, 2.5, 3.1, bottom=True)
        with k.use("office"):
            k.box(14.2, 4.7, 1.8, 0, 2.5, 1.4, top=False)
        if lod == 0:
            with k.use("white"):
                for x in np.linspace(-7.1, 7.1, 10):
                    k.box(0.12, 0.14, 1.75, x, 0.12, 1.4, top=False)
            with k.use("steel"), k.nocollide():
                for x in (-5, 6):
                    k.tube([(x, 2.5, 4.2), (x, 2.5, 7.5)], 0.03, 4)
    if lod == 0:
        with k.use("steel"):                                          # air plant on the roof
            for x, y, w in ((0, -30, 3.0), (6, -24, 2.2), (-14, -30, 2.6), (36, -50, 2.4)):
                k.box(w, 2.0, 1.4, x, y, TOP - 0.05)


def ground_floor(k):
    """Sunken open ground floor under the hall: floor, shop fronts, pillars, ceiling, stairs, ramp and parapet to the street."""
    stairs = [(-29.0, -15.0), (2.0, 16.0)]
    if k.lod < 2:
        with k.use("floor"):
            k.flat(PIT, FLOOR)
        with k.use("ceiling"):
            k.flat(Polygon(FRONT[:-1] + [(31.0, YC), (-36.0, YC)]), B0 + 0.05, up=False)
    with k.along((-36.0, YC), (31.0, YC)) as L:
        with k.use("shop"):
            k.wall(L, B0 - FLOOR + 0.1, z=FLOOR)
        if k.lod == 0:
            for i, (m, x, w) in enumerate((("red", 6, 7), ("yellow", 16, 8), ("orange", 27, 9), ("dark", 39, 8), ("red", 50, 7), ("yellow", 60, 6))):
                with k.use(m):
                    k.box(w, 0.25, 0.6, x, -0.12, B0 - 0.9, bottom=True)
                with k.use("neon"):
                    k.box(w * 0.6, 0.05, 0.22, x, -0.27, B0 - 0.7)
            with k.use("dark"):
                for x in np.arange(1.0, L, 6.6):
                    k.box(0.35, 0.3, B0 - FLOOR, x, -0.1, FLOOR, top=False)
    with k.use("marble"):
        for a, b in (((31.0, FRONT[-2][1]), (31.0, YC)), ((-33.5, YC), (-33.5, -69.5))):
            with k.along(b, a) as L:
                k.wall(L, B0 - FLOOR + 0.1, z=FLOOR)
        with k.along((31.0, -64.4), (46.7, -64.1)) as L:              # solid west end with openings to the passage
            panel(k, L, B0 + 2, [rect(4, 0.0, 3.4, 2.0), rect(10, 0.0, 3.4, 2.0)], 0.6, z=-2, glass="shop")
        with k.along((-36.3, -70.3), (-33.2, -69.4)) as L:
            k.wall(L, B0 + 2, z=-2)
    if k.lod < 2:
        with k.use("concrete"):                                       # pillars under the front
            for i in range(9):
                x = -29.0 + i * 7.3
                y = float(np.interp(x, [p[0] for p in FRONT], [p[1] for p in FRONT])) + 2.0
                k.box(0.75, 0.75, B0 - FLOOR + 0.1, x, y, FLOOR, top=False)
    if k.lod == 2:
        return
    # rim of the forecourt: parapet 0.95 m above the street, open at the two stairs and at the ramp
    r, t, w = 0.15, 0.36, 0.45
    walls = [((-33.5 - w, YS), (stairs[0][0], YS)), ((stairs[0][1], YS), (stairs[1][0], YS)), ((stairs[1][1], YS), (27.0, YS))]
    with k.use("marble"):
        for (a, _), (b, _) in walls:
            k.box(b - a, w, 0.95 + 1.8, (a + b) / 2, YS - w / 2, FLOOR - 0.6)
        k.box(w, 7.7, 0.95 + 1.8, -33.5 - w / 2, YS + 3.85, FLOOR - 0.6)
        k.box(w, 12.7, 0.95 + 1.8, 31.0 + w / 2, YS + 6.35, FLOOR - 0.6)
        for a, b in stairs:                                           # side walls of the stairs, level tops to grind
            for x in (a - 0.25, b + 0.25):
                k.box(0.5, 4.2, 0.95 + 1.8, x, YS + 1.9, FLOOR - 0.6)
    steps = round(-FLOOR / r)
    with k.use("step"):
        for a, b in stairs:
            for i in range(steps):
                z = -r * i
                k.box(b - a, t, z - FLOOR + 0.02 if i < steps - 1 else r, (a + b) / 2, YS + t * (i + 0.5), FLOOR)
    if k.lod == 0:
        for a, b in stairs:
            for x in ((2 * a + b) / 3, (a + 2 * b) / 3):
                rail(k, [(x, YS + 0.1, 0.0), (x, YS + t * steps + 0.2, FLOOR)], 0.9, 0.035, 3.0, 0, "steel")
    with k.use("concrete"):                                           # landing and ramp along the parapet, 10 m long
        a, b, y0, y1 = 27.2, 16.9, YS, YS + 2.4
        k.box(31.0 - a, y1 - y0, -FLOOR, (31.0 + a) / 2, (y0 + y1) / 2, FLOOR)
        k.face([(b, y0, FLOOR + 0.01), (a, y0, 0), (a, y1, 0), (b, y1, FLOOR + 0.01)])
        k.face([(b, y1, FLOOR), (b, y1, FLOOR + 0.01), (a, y1, 0), (a, y1, FLOOR)])
    with k.use("marble"):
        for x, y, w, d in ((-9.5, -72.0, 6.0, 2.2), (23.5, -69.5, 7.0, 1.8)):   # planters
            P = B(x - w / 2, y - d / 2, x + w / 2, y + d / 2)
            Q = P.buffer(-0.3, join_style="mitre")
            k.prism(P.difference(Q), FLOOR, FLOOR + 0.55)
            with k.use("soil"):
                k.flat(Q, FLOOR + 0.42)
            if k.lod == 0:
                with k.use("green"), k.nocollide():
                    for i in range(14):
                        k.lathe([(0.03, 0), (0.35 + 0.2 * k.rng.random(), 0.3), (0, 0.6 + 0.4 * k.rng.random())], 5, x + (k.rng.random() - 0.5) * (w - 1), y + (k.rng.random() - 0.5) * (d - 1), FLOOR + 0.4, crease=80)
    with k.use("lamp"):
        for i in range(8):
            x = -26 + i * 7.3
            for y in (-60.0,):
                k.lathe([(0, B0 - 0.02), (0.4, B0 - 0.02), (0.4, B0 + 0.06)], 8, x, y)
                if i % 2 == 0:
                    k.lamp(x, y, B0 - 0.3, 22)


def rooms(k, x0, x1, z0, z1, y):
    """Band of windows in pieces about 6 m wide (far away 18 m), each with a number of its own, which decides about its light at night."""
    n = max(1, round((x1 - x0) / (6.0 if k.lod < 2 else 18.0)))
    e = np.linspace(x0, x1, n + 1)
    for a, b in zip(e[:-1], e[1:]):
        k.mesh([[a, y, z0], [b, y, z0], [b, y, z1], [a, y, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[a, z0], [b, z0], [b, z1], [a, z1]], aux=k.rng.random())


def wing(k):
    """Office wing beside the tracks: three storeys with window bands above the platform level."""
    ring = WING
    P = Polygon(ring)
    H, f = 12.6, 3.1
    with k.use("concrete"):
        k.prism(P, -1.5, PLATFORM + 0.6, top=False)
    with k.use("band"):
        k.prism(P, PLATFORM + 0.6, H, top=False)
    with k.use("roof"):
        k.flat(P, H)
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        with k.along(a, b) as L:
            if L < 4 or i == 0:
                continue
            with k.use("office"):
                for j in range(3):
                    rooms(k, 0.5, L - 0.5, PLATFORM + 1.1 + f * j, PLATFORM + 2.85 + f * j, -0.06 if k.lod < 2 else -0.14)
            if k.lod < 2:
                with k.use("white"):
                    m = max(1, round(L / 6.0))
                    for q in range(m + 1):
                        k.box(0.35, 0.3, H - PLATFORM, L * q / m, -0.12, PLATFORM, top=False)
                    if k.lod == 0:
                        for j in range(3):
                            k.box(L, 0.28, 0.12, L / 2, -0.1, PLATFORM + 1.0 + f * j, bottom=True)
    with k.use("fascia"):
        sweep(k, [(0, H - 0.5), (0.3, H - 0.45), (0.3, H + 0.15), (-0.5, H + 0.15)], ring, True)


def offices(k):
    """Railway offices: four storeys with bulging concrete bands between rows of windows, a set-back storey with the machines on top."""
    P = Polygon(OFFICES).buffer(0)
    P = shapely.geometry.polygon.orient(P)
    ring = list(P.exterior.coords)[:-1]
    f, z0 = 3.55, PLATFORM + 0.6
    H = z0 + 4 * f
    with k.use("concrete"):
        k.prism(P, -1.5, z0 + 0.2, top=False)
    with k.use("office"):
        for a, b in zip(ring, ring[1:] + ring[:1]):
            with k.along(a, b) as L:
                for i in range(4):
                    rooms(k, 0, L, z0 + f * i, z0 + f * (i + 1), 0.0)
    out = [(0.0, 0.0), (0.42, 0.22), (0.5, 0.75), (0.42, 1.28), (0.0, 1.5)] if k.lod == 0 else [(0.0, 0.0), (0.45, 0.4), (0.45, 1.1), (0.0, 1.5)] if k.lod == 1 else [(0.3, 0.0), (0.3, 1.5)]
    with k.use("cast"):
        for i in range(5):
            sweep(k, [(d, z0 + f * i - 0.75 + h) for d, h in out], ring, True)
    with k.use("roof"):
        k.flat(P, H + 0.74 if k.lod < 2 else H + 0.5)
        k.flat(P.buffer(0.3, join_style="mitre"), H + 0.74) if k.lod == 2 else None
    top = shapely.affinity.scale(P, 0.62, 0.62, origin=P.centroid).buffer(-1.6, join_style="mitre").buffer(0)
    with k.use("white"):
        k.prism(top, H + 0.4, H + 3.4)
    if k.lod == 0:
        with k.use("steel"):
            c, d = np.array(P.centroid.coords[0]), np.array([-0.304, 0.953])
            for t in (-66, -58, 60, 69):
                k.box(3.0, 2.0, 1.5, *(c + d * t), H + 0.45)


def build(k):
    materials(k)
    offices(k)
    hall(k)
    ground_floor(k)
    wing(k)
    for x in (-24, -6, 12, 30):                                       # light behind the dark glass and on the lettering
        k.flood(x, -67.8, 0.4, 60)
    k.flood(-17, -72, 1.5, 70)


if __name__ == "__main__":
    # the terrain climbs by 1.3 m to the east along the forecourt: level pavement round the sunken floor, so that its ramp and parapet stand free
    at, z = place("deli_station"), -0.1
    pads = [([(3, YS - 3), (34, YS - 3), (34, YC), (31.2, YC), (31.2, YS), (3, YS)], z)] + Ground(at["e"], at["n"], at["front"], at["ground"]).apron([(3, YS - 3), (34, YS - 3), (34, YC)], z, 12)
    write("deli_station", build, also=("w478139471",), pads=pads, cut=[list(PIT.exterior.coords)[:-1]], info={"name": "Southern railway station", "year": 1975, "architect": "Gyorgy Kovari"})
