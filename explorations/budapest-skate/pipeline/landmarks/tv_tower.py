"""Transmitter on Szechenyi hill: guyed mast 192 m high and the concrete tower with dishes.

    python landmarks/tv_tower.py            writes web/data/landmarks/tv_tower.bin and .json

Frame: origin at the foot of the mast, -y = east (to the city), x to the north, z = 0 is 453.0 m.

Sources. Height of the mast 192 m with the aerial (175 m without): Wikipedia. Outline of the concrete tower: OpenStreetMap w135931007, 16.1 x 9.1 m. Photograph 07 (from far, level view)
gives the heights in proportion to the aerial of 17 m: step to the thin upper part 133 m, roof of the concrete tower 51 m. Photograph 04: red and white bands of 17.7 m, ropes at 55, 122 and
175 m, black cable between mast and tower. Photographs 05 and 06: thirteen storeys, long sides with three windows nearer to the end at the mast, south-east side with one, four storeys of
balconies with dishes at the top.
Estimated: width of the mast 3.4 and 2.0 m, anchors of the ropes. The block beside the tower: photograph 05. Photograph 01 shows wide aerial platforms half way up the mast that 02, 04 and 07 do not show; they are left out.
Far away (level 2) the mast is a closed box a little wider than the lattice, so that it stays one clean line.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import rect  # noqa: E402
from shared_lipotvaros import panel, quads  # noqa: E402
from shared_g13 import place, write  # noqa: E402
from shared_ground import Ground  # noqa: E402

AT = place("tv_tower")
GROUND = Ground(AT["e"], AT["n"], AT["front"], AT["ground"])           # height of the ground in the frame of the model
BANDS = [("red", 0, 16), ("white", 16, 34), ("red", 34, 52), ("white", 52, 69.7), ("red", 69.7, 87.4), ("white", 87.4, 105.2), ("red", 105.2, 123), ("white", 123, 133),
         ("red", 133, 150), ("white", 150, 162), ("red", 162, 175)]
STEP, TOP, TIP = 133.0, 175.0, 192.0                                  # end of the wide part, of the lattice, of the aerial
BLOCK = [(5.0, -10.5), (16.0, -16.7), (28.5, 5.4), (17.5, 11.6)]       # w135931194
LINK = [(1.9, -18.7), (4.7, -20.3), (9.5, -13.0), (6.6, -11.4)]          # w838582408
TOWER = [(1.9, -18.7), (-6.1, -32.7), (1.8, -37.2), (9.8, -23.2)]
H = 51.0


def materials(k):
    m = k.material
    m("red", "#a93227", 0.6, vary=0.08)
    m("white", "#c9c8c2", 0.6, vary=0.06)
    m("steel", "#83898b", 0.5, 0.5, vary=0.12)
    m("concrete", "#aea698", 0.92, pattern="ashlar", size=(4.0, 3.55), color2="#948c7f", vary=0.2, line=0.02)
    m("window", "#2b343a", 0.12, pattern="panes", size=(0.75, 1.7), color2="#8d8f8b", line=0.07, kind="window", lit=0.15)
    m("balcony", "#5f5a52", 0.9, vary=0.2)
    m("shade", "#26272a", 0.95)
    m("panel", "#7d4a3a", 0.85, vary=0.12)
    m("dish", "#b9bcba", 0.5, 0.1, vary=0.1)
    m("iron", "#33383a", 0.6, 0.5)
    m("roof", "#6b6963", 0.95, vary=0.25)
    m("redlamp", "#ff2a14", 0.3, kind="light", lit=1.0)


def mast(k):
    for m, z0, z1 in BANDS:
        s = 1.7 if z1 <= STEP else 1.0
        c = [(-s, -s), (s, -s), (s, s), (-s, s)]
        with k.use(m), k.nocollide() if z0 > 0 else k.use(m):
            if k.lod == 2:                                             # one clean closed line
                k.box(2 * s, 2 * s, z1 - z0, 0, 0, z0, top=z1 == TOP or z1 == STEP)
                continue
            n = max(1, round((z1 - z0) / (3.4 if s > 1.5 else 2.4) / (1 if k.lod == 0 else 2)))
            w = (0.36 if s > 1.5 else 0.28) * (1 if k.lod == 0 else 1.6)
            k.prism(B(-0.33 * s, -0.33 * s, 0.33 * s, 0.33 * s), z0, z1, top=False)   # cables, ladder and lift inside; keeps the mast one line from far away
            for x, y in c:
                k.beam((x, y, z0), (x, y, z1), w, caps=False)
            for i in range(n):
                a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
                for j in range(4):
                    p, q = c[j], c[(j + 1) % 4]
                    if i % 2:
                        p, q = q, p
                    k.beam((*p, a), (*q, b), w * 0.55, caps=False)
                    if k.lod == 0:
                        k.beam((*p, a), (*q, a), w * 0.45, caps=False)
    with k.nocollide():
        with k.use("red"):                                             # aerial on the top
            if k.lod < 2:
                k.lathe([(0.45, TOP), (0.45, TIP - 0.6), (0.2, TIP)], 12, crease=30)
            else:
                k.box(1.1, 1.1, TIP - TOP, 0, 0, TOP)
        if k.lod < 2:
            with k.use("steel"):
                for z, r in ((STEP, 2.9), (TOP, 1.7)):
                    k.box(2 * r, 2 * r, 0.25, 0, 0, z, bottom=True)
                    if k.lod == 0:
                        for a in range(4):
                            with k.at(yaw=90 * a):
                                k.box(2 * r, 0.06, 0.06, 0, -r, z + 1.1, bottom=True)
                                for x in np.linspace(-r, r, 5)[:-1]:
                                    k.box(0.06, 0.06, 1.1, x, -r, z + 0.2, top=False)
            if k.lod == 0:
                with k.use("dish"):
                    for z, a, r in ((34, 10, 0.9), (52, 200, 1.1), (88, 90, 0.9), (92, 300, 1.4), (121, 150, 0.8), (124, 150, 1.0), (127, 150, 1.0), (130, 20, 1.0)):
                        with k.at(yaw=a), k.at(0, -1.9, z):
                            k.box(1.1 * r, 0.5, 1.8 * r, 0, -0.2)
    if k.lod < 2:
        with k.use("iron"), k.nocollide():
            for a in (330, 90, 210):
                c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
                for z, r in ((55, 60), (STEP - 11, 60), (STEP - 11, 118), (TOP - 1, 118)):
                    k.cable((1.5 * c, 1.5 * d, z), (r * c, r * d, float(GROUND(r * c, r * d)) + 0.55), 0.015 * r, 0.035 if k.lod == 0 else 0.07, 10 if k.lod == 0 else 5, 3)
            for q in (0.0, 0.8):                                       # waveguides to the concrete tower
                k.cable((q, -1.7, 55.5), (2.2 + q, -19.4, H + 1.0), 3.0, 0.13, 12 if k.lod == 0 else 5, 4 if k.lod == 0 else 3)
        with k.use("concrete"):
            for a in (330, 90, 210):
                c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
                for r in (60, 118):
                    k.box(2.4, 2.4, 3.2, r * c, r * d, float(GROUND(r * c, r * d)) - 2.6)
            k.box(6, 6, 1.6, 0, 0, -1.2)


def lamps(k):
    """Red warning lamps: bigger in the coarse levels, because they must be seen from the whole city."""
    s = (0.9, 1.4, 1.7)[k.lod]
    with k.use("redlamp"), k.nocollide():
        k.box(s, s, s, 0, 0, TIP, bottom=True)
        for z, r in ((52, 1.95), (92, 1.95), (STEP + 0.4, 2.2), (TOP + 0.5, 1.4)):
            if k.lod == 2:                                             # a closed collar that does not break the outline of the mast
                k.box(2 * r, 2 * r, 1.8, 0, 0, z, bottom=True)
                continue
            for x, y in ((-r, -r), (r, r), (r, -r), (-r, r)):
                k.box(s, s, s, x, y, z, bottom=True)
        for x, y in TOWER:
            k.box(s, s, s, x, y, H + 1.4, bottom=True)


def dish(k, r, x, y, z, a):
    """Round dish that looks into the direction a (0 = -y)."""
    with k.at(x, y, z, yaw=a), k.nocollide(), k.use("dish"):
        n = 12 if k.lod == 0 else 6
        t = [2 * math.pi * i / n for i in range(n)]
        f = [(r * math.cos(q), -0.5 * r, r * math.sin(q)) for q in t]
        b = [(0.8 * r * math.cos(q), 0.1 * r, 0.8 * r * math.sin(q)) for q in t]
        k.face(f); k.face(b[::-1])
        for i in range(n):
            j = (i + 1) % n
            k.face([f[j], f[i], b[i], b[j]])


def tower(k):
    """Concrete tower with thirteen storeys."""
    fl, st = 13, H / 13.3
    for i in range(4):
        a, b = TOWER[i], TOWER[(i + 1) % 4]
        with k.along(a, b) as L:
            long = L > 12
            xs = [3.3, 7.05, 10.8] if i == 0 else [L - 10.8, L - 7.05, L - 3.3] if i == 2 else [L / 2]   # nearer to the end beside the mast
            wins = [] if i == 3 else [rect(x, 1.2 + st * j, 1.5, 1.8) for j in range(1, fl - 4) for x in xs]
            z4 = 1.2 + st * (fl - 4) - 0.6
            bays = [rect(x, z4, 3.1 if long else 3.6, 4 * st - 0.6) for x in xs]
            with k.use("concrete"):
                if k.lod == 2:
                    k.wall(L, H + 3, z=-3)
                    with k.use("window"):
                        for o in wins:
                            x0, z0, x1, z1 = o[0].bounds
                            k.face([(x0, -0.1, z0), (x1, -0.1, z0), (x1, -0.1, z1), (x0, -0.1, z1)])
                else:
                    panel(k, L, H + 3, wins + [(o[0], "cut") for o in bays] + ([rect(L / 2, 0.0, 2.6, 2.6)] if i == 2 else []), 0.25, z=-3, glass="window")
            for o in bays:
                x0, z0, x1, z1 = o[0].bounds
                if k.lod == 2:
                    with k.use("shade"):
                        k.face([(x0, -0.1, z0), (x1, -0.1, z0), (x1, -0.1, z1), (x0, -0.1, z1)])
                    continue
                if k.lod == 0:
                    with k.use("concrete"):                            # sides of the loggias
                        k.face([(x0, 0, z0), (x0, 1.6, z0), (x0, 1.6, z1), (x0, 0, z1)]); k.face([(x1, 1.6, z0), (x1, 0, z0), (x1, 0, z1), (x1, 1.6, z1)]); k.face([(x0, 1.6, z1), (x1, 1.6, z1), (x1, 0, z1), (x0, 0, z1)])
                    with k.use("shade"):
                        k.face([(x0, 1.6, z0), (x1, 1.6, z0), (x1, 1.6, z1), (x0, 1.6, z1)])
                else:
                    with k.use("shade"):
                        k.face([(x0, -0.05, z0), (x1, -0.05, z0), (x1, -0.05, z1), (x0, -0.05, z1)])
                for j in range(4):
                    z = z0 + st * j
                    with k.use("balcony"):
                        k.box(x1 - x0 + 0.1, 2.3, 0.3, (x0 + x1) / 2, 0.3, z - 0.1, bottom=True)
                        k.box(x1 - x0 + 0.1, 0.16, 1.2, (x0 + x1) / 2, -0.8, z, bottom=True)
                    if (j + int(x0)) % 2 == 0:
                        dish(k, 0.75 + 0.3 * ((j * 3 + i) % 3), (x0 + x1) / 2 + (0.5 if j % 2 else -0.6), -1.3, z + 1.9, 18 * ((j % 3) - 1))
            if i == 1 and k.lod < 2:
                with k.use("panel"):
                    quads(k, [[(L / 2 - 0.9, -0.03, 1.2 + st * j + 1.85), (L / 2 + 0.9, -0.03, 1.2 + st * j + 1.85), (L / 2 + 0.9, -0.03, 1.2 + st * (j + 1) - 0.05), (L / 2 - 0.9, -0.03, 1.2 + st * (j + 1) - 0.05)] for j in range(1, fl - 5)])
    P = Polygon(TOWER)
    with k.use("roof"):
        k.flat(P, H)
    with k.use("balcony"):
        k.prism(P.buffer(0.5, join_style="mitre").difference(P.buffer(-0.3, join_style="mitre")), H, H + 0.5, bottom=True)
    if k.lod == 2:
        return
    cx, cy = P.centroid.coords[0]
    with k.use("concrete"), k.at(cx, cy, yaw=60.3):
        k.box(5.5, 4.0, 2.6, 0, 0, H)
    with k.use("iron"), k.nocollide():
        ring = list(P.buffer(0.35, join_style="mitre").exterior.coords)
        for a, b in zip(ring, ring[1:]):
            for z in (1.1, 2.6):
                k.beam((*a, H + z), (*b, H + z), 0.12 if k.lod == 0 else 0.2, caps=False)
            m = round(math.dist(a, b) / 1.6)
            for i in range(m):
                p = (a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m)
                h = 2.6 + (1.8 if i % 3 == 0 else 0)
                k.beam((*p, H + 0.4), (*p, H + h), 0.09 if k.lod == 0 else 0.16)
                if k.lod == 0 and i % 2 == 0:
                    k.box(0.3, 0.3, 1.1, p[0], p[1], H + 2.6)
        k.beam((cx, cy, H + 2.6), (cx, cy, H + 9), 0.14); k.beam((cx + 2, cy + 1, H), (cx + 2, cy + 1, H + 6.5), 0.12)
    for r, x, y, z, a in ((1.7, 2.6, -18.6, 2.2, 150), (1.6, -0.6, -23.4, 2.4, 235), (1.4, -5.6, -33.4, 2.0, 300), (1.3, 2.0, -37.4, 2.2, 20), (1.5, 6.2, -30.0, 2.5, 60), (1.2, 9.6, -23.0, 2.2, 100)):
        dish(k, r, x, y, H + z, a)


def block(k):
    """Plain transmitter building between tower and mast and the narrow link to the tower; the map gives the block 10 storeys, photograph 05 shows 12 m."""
    for ring, h in ((BLOCK, 12.0), (LINK, 8.8)):
        P = Polygon(ring)
        with k.use("concrete"):
            for i in range(4):
                with k.along(ring[i], ring[(i + 1) % 4]) as L:
                    if ring is BLOCK and L > 15:
                        wins = [rect(x, 7.6, 1.5, 1.2) for x in np.arange(3.0, L - 1, 3.8)] + [rect(2.2, 0.0, 2.2, 3.0)]
                    elif ring is LINK and L > 6:
                        wins = [rect(L / 2, 6.0, 0.9, 1.3)]
                    else:
                        wins = []
                    panel(k, L, h + 3, wins if k.lod < 2 else [], 0.2, z=-3, glass="window")
            k.prism(P.difference(P.buffer(-0.3, join_style="mitre")), h - 0.05, h + 0.35)
            with k.use("balcony"):
                k.prism(P.buffer(0.12, join_style="mitre").difference(P.buffer(-0.05, join_style="mitre")), h - 0.9, h - 0.05, bottom=True)
        with k.use("roof"):
            k.flat(P, h)
    if k.lod == 0:                                                     # air plant on its racks along the side that looks to the lawn
        with k.along(BLOCK[1], BLOCK[2]) as L, k.use("iron"), k.nocollide():
            for z in (0.5, 2.1, 3.7):
                for x in np.arange(5.5, L - 0.5, 1.9):
                    k.box(1.6, 0.8, 1.2, x, -0.5, z, bottom=True)


def build(k):
    materials(k)
    mast(k)
    tower(k)
    block(k)
    lamps(k)


if __name__ == "__main__":
    write("tv_tower", build, also=("w135931194", "w838582408"), info={"name": "Transmitter on Szechenyi hill"})
