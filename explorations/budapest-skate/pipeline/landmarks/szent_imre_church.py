"""Cistercian church of St Emeric at Villanyi ut, 1938 by Gyula Walder: neo-baroque front with two towers, stepped copper helmets and gold crosses.

Outline and parts from the map: towers 6.4 x 6.4 m, nave 16.4 m wide, aisles to 14.6 m, porch 2.6 m deep and 8 m high, towers 54 m, length 52.5 m.
Heights from photograph 02, which was taken from far away across the lake (16.5 pixels a metre): balcony 7.1, main cornice 20.7, gable 24.2, tower cornice 31.7,
top of the cross 52 m above the doors, which lie 10 steps (1.5 m) above the pavement. Doors, porch and windows from photographs 02 and 05.
Guessed: the back of the church and the windows of its sides, which only photograph 01 shows from the air.

z = 0 is the floor at the doors, 111.8 m above the sea.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.kit import export, rect, round_  # noqa: E402
from shared_5 import arched, balustrade, calmer_light, frame, segmental, wall  # noqa: E402

E, N, FRONT, GROUND = 156.33, -2116.69, 198.7, 111.8
W, HALF = 14.6, 8.2                                     # half width of the church, of the nave and the middle of the front
Y0, Y1 = -22.2, -15.8                                   # front and back of the towers
MID = -23.0                                             # front of the middle part
PORCH = -26.3
BALCONY, CORNICE, GABLE, EAVES = 7.1, 20.7, 24.2, 31.7
FOOT = -3.2                                             # the walls go down into the ground


def materials(k):
    k.material("plaster", "#d9cba6", vary=0.16)
    k.material("trim", "#e0d8c4", vary=0.12)
    k.material("base", "#cdc2a6", pattern="ashlar", size=(9.0, 0.62), line=0.05, color2="#8f8568", vary=0.14)      # grooved ground floor
    k.material("quoin", "#d3c6a4", pattern="ashlar", size=(9.0, 0.48), line=0.045, color2="#93886a", vary=0.12)
    k.material("portal", "#a98560", vary=0.26)
    k.material("carved", "#b8946c", pattern="diamond", size=(0.34, 0.42), line=0.05, color2="#7d5e41", vary=0.2, strength=1.2)
    k.material("plinth", "#bcb19c", pattern="ashlar", size=(1.2, 0.5), line=0.012, color2="#857a66", vary=0.16)
    k.material("step", "#cfc6b8", pattern="ashlar", size=(1.6, 9.0), line=0.012, color2="#9b9080", vary=0.1)
    k.material("statue", "#e9e7e1", vary=0.06)
    k.material("copper", "#5f8a78", rough=0.7, metal=0.25, pattern="seams", size=(0.5, 2.0), line=0.02, color2="#456557", vary=0.28)
    k.material("darkcopper", "#3a4a45", rough=0.7, metal=0.25, pattern="seams", size=(0.5, 2.0), line=0.02, color2="#2a3733", vary=0.24)
    k.material("gold", "#d2a640", rough=0.3, metal=0.8)
    k.material("tiles", "#7d4a42", pattern="tiles", size=(0.24, 0.32), line=0.02, color2="#5b332d", vary=0.18)
    k.material("sheet", "#74777a", rough=0.6, metal=0.3, pattern="seams", size=(0.6, 4.0), line=0.02, color2="#5a5d60", vary=0.12)
    k.material("glass", "#5c5448", rough=0.2, kind="window", pattern="panes", size=(0.45, 0.62), line=0.05, color2="#b98a2e")      # yellow frames
    k.material("dark", "#22261f", rough=0.7, pattern="lattice", size=(0.2, 0.2), line=0.03)
    k.material("louvre", "#2f4034", pattern="planks", size=(4.0, 0.16), line=0.03, color2="#18211b", vary=0.1)
    k.material("door", "#2f5a66", rough=0.6, pattern="planks", size=(0.41, 4.0), line=0.02, color2="#1c3a43", vary=0.1)
    k.material("iron", "#2f4a3c", rough=0.5, metal=0.3)


def crest(k, x, z, w):
    """Curved baroque hood over a window."""
    if k.lod:
        if k.lod == 1:
            k.box(w * 1.35, 0.22, 0.3, x, -0.11, z + 0.45, bottom=True)
        return
    t = np.linspace(0, math.pi, 7)
    top = [(-w * 0.72, 0.42), (-w * 0.5, 0.45)] + [(-w * 0.5 * math.cos(a), 0.45 + 0.62 * w / 1.33 * math.sin(a)) for a in t] + [(w * 0.5, 0.45), (w * 0.72, 0.42)]
    k.sweep([(0, 0), (0.24, 0.06), (0.24, 0.16), (0, 0.2)], [(x + w * 0.72, 0), (x - w * 0.72, 0)][::-1], z=z + 0.24)
    with k.at(x, -0.2, z):
        k.plate(Polygon([(p[0], p[1] + 0.16) for p in top][::-1] + [(p[0], p[1]) for p in top]).buffer(0), 0.2)
    with k.at(x, -0.1, z):
        k.plate(Polygon([(-w * 0.45, 0.1)] + [(p[0] * 0.9, p[1]) for p in top[2:-2]] + [(w * 0.45, 0.1)]).buffer(0), 0.1)


def front(k):
    """Middle of the front: three tall windows, niches with statues, pilaster strips, cornice and gable."""
    X = (-4.56, 0, 4.56)
    op = [rect(x, 7.9, 1.36, 5.4) for x in X] + [arched(x, 15.7, 1.2, 2.1, "blind") for x in X]
    with k.at(0, MID, 0):
        with k.use("plaster"):
            wall(k, 2 * HALF, CORNICE - 1.4 - FOOT, op, 0.38, -HALF, FOOT, outline=shapely.box(-HALF, FOOT, HALF, CORNICE - 1.4), glass="glass", reveal="trim")
        with k.use("trim"):
            for o, x in zip(op, X):
                frame(k, o, 0.2, 0.09)
                crest(k, x, 13.5, 1.36)
            for o, x in zip(op[3:], X):
                frame(k, o, 0.22, 0.12)
                if k.lod == 0:
                    k.box(1.9, 0.34, 0.2, x, -0.17, 15.35, bottom=True)
                    k.prism([(x - 0.5, -0.12), (x + 0.5, -0.12), (x + 0.35, 0), (x - 0.35, 0)], 14.75, 15.35, bottom=True)
            for x in (-6.9, -2.28, 2.28, 6.9):                       # flat strips with hanging ornaments
                k.box(0.9, 0.12, CORNICE - 1.4 - 7.2, x, -0.06, 7.2)
                if k.lod == 0:
                    k.box(0.6, 0.12, 1.6, x, -0.16, CORNICE - 3.2, bottom=True)
        if k.lod < 2:
            with k.use("statue"):
                for i, x in enumerate(X):
                    k.statue(1.75, "robe", x, 0.18, 15.72, res=0.05, tris=260)
        with k.use("trim"):                                           # cornice, gable with relief
            k.box(2 * HALF, 0.16, 0.9, 0, -0.08, CORNICE - 1.7)
            k.sweep([(0, 0), (0.2, 0.08), (0.24, 0.3), (0.62, 0.4), (0.62, 0.62), (0.75, 0.86), (0, 0.95)], [(-HALF, 0), (HALF, 0)], z=CORNICE - 0.85)
        with k.use("plaster"):
            k.face([(-HALF - 0.3, 0.05, CORNICE), (HALF + 0.3, 0.05, CORNICE), (0, 0.05, GABLE - 0.35)])
        with k.use("trim"):
            for s in (-1, 1):
                k.beam((s * (HALF + 0.75), -0.3, CORNICE + 0.2), (0, -0.3, GABLE - 0.1), 0.7, 0.42)
                k.beam((s * (HALF + 0.2), -0.08, CORNICE + 0.05), (0, -0.08, GABLE - 0.5), 0.25, 0.3)
        with k.use("statue"):                                         # relief in the gable
            if k.lod == 0:
                for x, h in ((-4.6, 1.0), (-3.4, 1.3), (-2.2, 1.65), (-1.1, 2.0), (0, 2.35), (1.1, 2.0), (2.2, 1.65), (3.4, 1.3), (4.6, 1.0)):
                    k.statue(h, "robe" if x else "raised", x, 0.0, CORNICE + 0.1, res=0.06, tris=150)
        with k.use("iron"):
            k.beam((0, 0, GABLE), (0, 0, GABLE + 1.5), 0.07, 0.07); k.beam((-0.35, 0, GABLE + 1.1), (0.35, 0, GABLE + 1.1), 0.07, 0.07)
    with k.use("sheet"):                                              # roof behind the gable, between the towers
        k.face([(-HALF - 0.3, MID - 0.3, CORNICE + 0.1), (0, MID - 0.3, GABLE), (0, Y1, GABLE), (-HALF - 0.3, Y1, CORNICE + 0.1)])
        k.face([(HALF + 0.3, MID - 0.3, CORNICE + 0.1), (HALF + 0.3, Y1, CORNICE + 0.1), (0, Y1, GABLE), (0, MID - 0.3, GABLE)])


def porch(k):
    """Porch with four carved pillars, three doors below half-round grilles, balcony with four white statues, ten steps."""
    X = (-4.95, 0, 4.95)
    y = PORCH + 0.55
    op = [rect(x, 0, w, h, "door") for x, w, h in zip(X, (1.65, 2.1, 1.65), (2.95, 3.6, 2.95))] + [arched(x, 4.45, 2.65, 1.36, "open") for x in X]
    with k.at(0, y, 0):
        with k.use("trim"):
            wall(k, 1, 1, op, 0.45, outline=shapely.box(-HALF, -0.05, HALF, BALCONY - 0.9), reveal="portal")
        with k.use("dark"):
            for x in X:
                k.box(2.7, 0.05, 1.4, x, 0.3, 4.42)
        with k.use("portal"):
            for o, x in zip(op, X):
                frame(k, o, 0.3, 0.16, sill=False)
                w = o[0].bounds[2] - o[0].bounds[0]; t = o[0].bounds[3]
                k.box(w + 1.1, 0.42, 0.22, x, -0.21, t + 0.62, bottom=True)
                if k.lod == 0:
                    k.sphere(0.32, x, -0.12, t + 1.05, 8, 1.0)
            for x in X:
                with k.at(x, -0.14, 0):
                    k.arch(2.65, 1.36, 0.26, 0.3, 4.45, n=8)
                k.box(3.3, 0.24, 0.2, x, -0.12, 4.22, bottom=True)
        for x in (-7.45, -2.48, 2.48, 7.45):
            with k.use("portal"):
                k.box(1.5, 0.95, 1.0, x, -0.35, 0); k.box(1.45, 0.85, 0.5, x, -0.35, 5.35, bottom=True)
            with k.use("carved"):
                k.box(1.12, 0.7, 4.4, x, -0.3, 1.0)
            if k.lod == 0:
                with k.use("portal"):
                    for s in (-1, 1):
                        with k.at(x + s * 0.6, -0.7, 5.55, pitch=90):
                            k.lathe([(0.22, 0), (0.22, 0.25), (0.0, 0.25)], 10)
    with k.use("portal"):
        k.sweep([(0, 0), (0.12, 0.05), (0.12, 0.3), (0.2, 0.36), (0.5, 0.5), (0.5, 0.78), (0.62, 0.92), (0, 1.0)], [(-HALF, MID), (-HALF, PORCH), (HALF, PORCH), (HALF, MID)], z=BALCONY - 1.0)
        k.flat(shapely.box(-HALF - 0.1, PORCH - 0.1, HALF + 0.1, MID), BALCONY - 0.98, up=False)
    with k.use("step"):
        k.flat(shapely.box(-HALF - 0.5, PORCH - 0.5, HALF + 0.5, MID), BALCONY)
        k.flat(shapely.box(-HALF, PORCH, HALF, MID), 0.0)
    with k.use("base"):
        for s in (-1, 1):
            a, b = ((-HALF, MID), (-HALF, PORCH)) if s < 0 else ((HALF, PORCH), (HALF, MID))
            with k.along(a, b) as L:
                wall(k, L, BALCONY - 0.95 - FOOT, z=FOOT)
    with k.use("portal"):
        balustrade(k, [(-HALF - 0.1, MID), (-HALF - 0.1, PORCH - 0.1), (HALF + 0.1, PORCH - 0.1), (HALF + 0.1, MID)], 0.9, BALCONY, step=0.4, post=3.0)
    with k.use("statue"):
        for x, pose in ((-7.45, "robe"), (-2.48, "robe"), (2.48, "robe"), (7.45, "robe")):
            k.box(0.9, 0.7, 0.95, x, PORCH + 0.1, BALCONY)
            k.statue(2.9, pose, x, PORCH + 0.1, BALCONY + 0.95, yaw=8 if x < 0 else -8, res=0.07, tris=650)
            if k.lod == 0 and abs(x) > 3:
                k.tube([(x + math.copysign(0.75, x), PORCH, BALCONY + 0.95), (x + math.copysign(0.75, x), PORCH, BALCONY + 4.0), (x + math.copysign(0.95, x), PORCH, BALCONY + 4.25), (x + math.copysign(0.8, x), PORCH, BALCONY + 4.35)], 0.035, 5)
    with k.use("step"), k.at(0, PORCH - 0.8 - 10 * 0.36, 0):
        k.stairs(15.0, 10, 0.15, 0.36, z=-1.5)
    with k.use("step"):
        k.box(17.4, 0.9, 1.6, 0, PORCH - 0.4, -1.6)
    with k.use("plinth"):
        for s in (-1, 1):                                             # cheeks of the steps
            q = Polygon([(-0.8, 0.12), (0.2, 0.12), (4.4, -1.1), (4.9, -1.1), (4.9, -2.6), (-0.8, -2.6)])
            with k.at(s * 7.95, PORCH - 0.4, 0, yaw=-90):
                with k.at(0, -0.4, 0):
                    k.plate(q, 0.8)
    if k.lod < 2:
        with k.use("iron"):
            for x in (-4.2, 4.2):
                k.tube([(x, PORCH - 0.9, 0.0), (x, PORCH - 0.9, 0.95), (x, PORCH - 4.4, -0.55), (x, PORCH - 4.4, -1.5)], 0.03, 5)


def tower(k, s):
    """One tower: grooved ground floor, two storeys with quoins, belfry with corner pilasters and round gables, stepped copper helmet, ball and cross."""
    x0, x1 = (HALF, W) if s > 0 else (-W, -HALF)
    cx, cy, w = (x0 + x1) / 2, (Y0 + Y1) / 2, x1 - x0
    square = [(x0, Y0), (x1, Y0), (x1, Y1), (x0, Y1)]
    for i, (a, b) in enumerate(zip(square, square[1:] + square[:1])):
        seen = i == 0 or (i == 1) == (s > 0) and i in (1, 3)          # street side and outer side
        with k.along(a, b) as L:
            m = L / 2
            low = [rect(m, 2.0, 1.0, 1.25), rect(m, 4.35, 1.0, 1.2)] if seen else []
            up = [rect(m, 8.0, 1.25, 2.9), arched(m, 15.4, 1.15, 1.95)] if seen else []
            z0 = FOOT if seen else (BALCONY if i == 3 or i == 1 else FOOT)
            with k.use("base"):
                wall(k, L, BALCONY - 0.5 - z0, low, 0.3, z=z0, outline=shapely.box(0, z0, L, BALCONY - 0.5), reveal="base") if z0 < BALCONY else None
            with k.use("plaster"):
                wall(k, L, 1, up, 0.32, outline=shapely.box(0, BALCONY - 0.5, L, CORNICE - 1.2), reveal="trim")
            if seen:
                with k.use("trim"):
                    for o in up:
                        frame(k, o, 0.18, 0.08)
                    crest(k, m, 11.1, 1.25); crest(k, m, 17.2, 1.1)
                with k.use("quoin"):
                    for xx in (0.45, L - 0.45):
                        k.box(0.9, 0.1, CORNICE - 1.2 - BALCONY, xx, -0.05, BALCONY)
            with k.use("trim"):
                k.box(L, 0.1, 1.2, m, -0.05, CORNICE - 1.95)
        # the belfry stands a little behind the storeys below
        q = 0.25
        inner = [(x0 + q, Y0 + q), (x1 - q, Y0 + q), (x1 - q, Y1 - q), (x0 + q, Y1 - q)]
        a, b = inner[i], inner[(i + 1) % 4]
        with k.along(a, b) as L:
            m = L / 2
            o = arched(m, 24.0, 1.3, 4.8, "open")
            with k.use("plaster"):
                wall(k, L, 1, [o], 0.4, outline=shapely.box(0, CORNICE - 0.2, L, EAVES - 0.9), reveal="trim")
            with k.use("louvre"):
                k.box(1.4, 0.06, 4.9, m, 0.3, 23.95)
            with k.use("trim"):
                frame(k, o, 0.2, 0.09)
                k.box(L + 0.2, 0.2, 0.9, m, -0.08, CORNICE + 0.05); k.box(L + 0.1, 0.12, 0.25, m, -0.06, 23.2, bottom=True)
                for xx in (0.55, L - 0.55):
                    k.pilaster(0.85, 0.22, EAVES - 0.95 - 21.8, xx, 21.8)
                    if k.lod == 0:
                        k.box(1.1, 0.36, 0.75, xx, -0.18, EAVES - 1.95, bottom=True)
                if k.lod < 2:                                         # round shield and round gable over the window
                    with k.at(m, 0, 0):
                        k.plate(Polygon([(1.0 * math.cos(t), 30.45 + 1.0 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]]), 0.12, y=-0.12)
                        t = np.linspace(0, math.pi, 8)
                        ring = [(1.45 * math.cos(u), EAVES - 0.75 + 1.35 * math.sin(u)) for u in t]
                        out = [(1.85 * math.cos(u), EAVES - 0.75 + 1.8 * math.sin(u)) for u in t]
                        k.plate(Polygon(ring + out[::-1]).buffer(0), 0.75, y=-0.65)
                        k.plate(Polygon(ring).buffer(0), 0.5, y=-0.1)
                r = 1.6
                k.sweep([(0, 0), (0.18, 0.1), (0.22, 0.42), (0.62, 0.52), (0.62, 0.78), (0.72, 0.95), (0, 1.0)], [(0, 0), (m - r, 0)], z=EAVES - 0.95)
                k.sweep([(0, 0), (0.18, 0.1), (0.22, 0.42), (0.62, 0.52), (0.62, 0.78), (0.72, 0.95), (0, 1.0)], [(m + r, 0), (L, 0)], z=EAVES - 0.95)
    with k.use("trim"):
        k.cornice(square, 0.6, 0.95, z=CORNICE - 0.85, closed=True)
        k.sweep([(0, 0), (0.16, 0.08), (0.16, 0.4), (0, 0.5)], square, closed=True, z=BALCONY - 0.5)
    with k.use("sheet"):
        k.flat(Polygon(square), CORNICE + 0.08)
    with k.use("plinth"):
        for a, b in ((square[0], square[1]), (square[1], square[2]) if s > 0 else (square[3], square[0])):
            with k.along(a, b) as L:
                k.box(L + 0.3, 0.16, 0.9 - FOOT, L / 2, -0.06, FOOT)
    helmet(k, cx, cy)


def helmet(k, cx, cy):
    """Copper helmet of photograph 02: flared foot, big bulge, dark eight-sided lantern, four bulges that become smaller, gold ball and cross."""
    e = EAVES
    n = 8
    def oct(profile, mat, crease=35):
        with k.use(mat), k.at(cx, cy, 0, yaw=22.5):
            k.lathe(profile, n, crease=crease)
    c = 1 / math.cos(math.pi / 8)
    sq = 3.2
    with k.use("copper"):                                             # from the square cornice to the eight-sided foot
        ring = [(2.45 * c * math.cos(t), 2.45 * c * math.sin(t)) for t in np.radians(np.arange(22.5, 382, 45))]
        corner = [(sq * a, sq * b) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        with k.at(cx, cy, 0):
            for i, q in enumerate(corner):
                a, b, d = ring[2 * i], ring[(2 * i + 1) % 8], ring[(2 * i + 2) % 8]
                nxt = corner[(i + 1) % 4]
                k.face([(*q, e), (*b, e + 1.9), (*a, e + 1.9)])
                k.face([(*q, e), (*nxt, e), (*d, e + 1.9), (*b, e + 1.9)])
    oct([(2.45 * c, e + 1.9), (2.5 * c, e + 2.05), (3.25 * c, e + 2.75), (3.38 * c, e + 3.1), (3.2 * c, e + 3.55), (2.5 * c, e + 4.1), (2.0 * c, e + 4.7), (1.85 * c, e + 5.3)], "copper")
    oct([(1.62 * c, e + 5.25), (1.58 * c, e + 8.4), (2.0 * c, e + 8.65), (2.0 * c, e + 8.85)], "darkcopper", 20)
    if k.lod < 2:
        with k.use("copper"), k.at(cx, cy, 0):
            for a in range(4):
                with k.at(yaw=90 * a):
                    with k.at(0, -1.6, e + 5.4):
                        k.arch(0.9, 2.2, 0.2, 0.25, n=6)
                    k.box(0.28, 0.5, 2.6, 1.05, -1.5, e + 5.3)
    oct([(2.0 * c, e + 8.85), (1.3 * c, e + 9.1), (1.25 * c, e + 9.3), (1.75 * c, e + 9.75), (1.7 * c, e + 10.1), (1.05 * c, e + 10.6), (0.98 * c, e + 10.9), (1.32 * c, e + 11.3), (1.28 * c, e + 11.6), (0.78 * c, e + 12.1), (0.72 * c, e + 12.4),
         (1.0 * c, e + 12.8), (0.94 * c, e + 13.1), (0.55 * c, e + 13.6), (0.5 * c, e + 13.9), (0.7 * c, e + 14.25), (0.62 * c, e + 14.5), (0.36, e + 15.0), (0.24, e + 15.9)], "copper", 40)
    with k.use("gold"), k.at(cx, cy, 0):
        k.sphere(0.62, 0, 0, e + 16.4, (12, 8, 5)[k.lod])
        k.box(0.16, 0.16, 2.9, 0, 0, e + 16.9)
        k.box(1.7, 0.14, 0.17, 0, 0, e + 18.6, bottom=True)
        if k.lod == 0:
            for x, z in ((-0.85, 18.68), (0.85, 18.68), (0, 19.85)):
                k.sphere(0.17, x, 0, e + z, 6)


def body(k):
    """Nave with aisles, choir with hipped end."""
    aisle, eaves, ridge = 7.6, 17.6, 23.0
    bays = 5
    for s in (-1, 1):
        a, b = ((W, Y1), (W, 16.0)) if s > 0 else ((-W, 16.0), (-W, Y1))
        with k.along(a, b) as L:
            step = L / bays
            op = [arched(step * (i + 0.5), 1.9, 2.0, 3.8) for i in range(bays)]
            with k.use("plaster"):
                wall(k, L, aisle - FOOT, op, 0.3, z=FOOT, outline=shapely.box(0, FOOT, L, aisle), reveal="trim")
            with k.use("trim"):
                for i, o in enumerate(op):
                    frame(k, o, 0.22, 0.08)
                for i in range(bays + 1):
                    k.box(0.7, 0.14, aisle, min(max(step * i, 0.35), L - 0.35), -0.07, 0)
                k.sweep([(0, 0), (0.3, 0.2), (0.34, 0.5), (0, 0.55)], [(0, 0), (L, 0)], z=aisle - 0.45)
            with k.use("plinth"):
                k.box(L, 0.12, 0.7 - FOOT, L / 2, -0.06, FOOT)
        with k.use("sheet"):
            q = [(s * (W + 0.35), Y1, aisle), (s * (W + 0.35), 16.0, aisle), (s * HALF, 16.0, 9.6), (s * HALF, Y1, 9.6)]
            k.face(q if s > 0 else q[::-1])
            q = [(s * (13.2 + 0.3), 16.0, aisle), (s * (13.2 + 0.3), 24.3, aisle), (s * 6.0, 24.3, 9.6), (s * 6.0, 16.0, 9.6)]
            k.face(q if s > 0 else q[::-1])
        path = [(13.2, 16.0), (13.2, 24.1), (6.0, 24.1)] if s > 0 else [(-6.0, 24.1), (-13.2, 24.1), (-13.2, 16.0)]
        with k.use("plaster"):
            for p, q in zip(path[:-1], path[1:]):
                with k.along(p, q) as L:
                    n = max(1, round(L / 3.4))
                    wall(k, L, aisle - FOOT, [rect(L * (i + 0.5) / n, 2.4, 1.1, 2.2) for i in range(n)], 0.25, z=FOOT, outline=shapely.box(0, FOOT, L, aisle), reveal="trim")
            ends = [((W, 16.0), (13.2, 16.0))] if s > 0 else [((-13.2, 16.0), (-W, 16.0))]
            for p, q in ends:
                with k.along(p, q) as L:
                    wall(k, L, aisle - FOOT, z=FOOT)
            # gable ends of the lean-to roofs
            for y, x_out, sgn in ((24.1, 13.2, 1),):
                k.face([(s * x_out, y, aisle), (s * 6.0, y, aisle), (s * 6.0, y, 9.6)][::s])
            k.face([(s * W, 16.0, aisle), (s * 13.2, 16.0, aisle), (s * HALF, 16.0, 9.6)][::s])
        a, b = ((HALF, Y1), (HALF, 16.0)) if s > 0 else ((-HALF, 16.0), (-HALF, Y1))
        with k.along(a, b) as L:
            step = L / bays
            op = [segmental(step * (i + 0.5), 11.2, 1.8, 4.2, 0.4) for i in range(bays)]
            with k.use("plaster"):
                wall(k, L, 1, op, 0.32, outline=shapely.box(0, 9.0, L, eaves), reveal="trim")
            with k.use("trim"):
                for i in range(bays + 1):
                    k.box(0.8, 0.3, eaves - 9.2, min(max(step * i, 0.4), L - 0.4), -0.15, 9.2)
                k.cornice([(0, 0), (L, 0)], 0.5, 0.7, z=eaves - 0.6)
    choir = [(6.0, 16.0), (6.0, 26.3), (-6.0, 26.3), (-6.0, 16.0)]
    with k.use("plaster"):
        for i, (a, b) in enumerate(zip(choir[:-1], choir[1:])):
            with k.along(a, b) as L:
                op = [segmental(L / 2, 10.8, 1.8, 4.2, 0.4)] if i != 1 else [round_(L / 2, 13.0, 1.3)]
                wall(k, L, 1, op, 0.32, outline=shapely.box(0, FOOT, L, eaves), reveal="trim")
        for s in (-1, 1):
            a, b = ((HALF, 16.0), (6.0, 16.0)) if s > 0 else ((-6.0, 16.0), (-HALF, 16.0))
            with k.along(a, b) as L:
                wall(k, L, eaves - 9.0, z=9.0)
    with k.use("trim"):
        k.cornice(choir, 0.5, 0.7, z=eaves - 0.6)
    with k.use("tiles"):                                              # one ridge, hipped over the choir
        o, h = 0.45, eaves + 0.1
        kx = (ridge - h) / (HALF + o)
        for s in (-1, 1):
            q = [(s * (HALF + o), Y1, h), (s * (HALF + o), 16.0 + o, h), (s * (6.0 + o), 16.0 + o, h + kx * 2.2), (0, 16.0 + o, ridge), (0, Y1, ridge)]
            k.face(q if s > 0 else q[::-1])
            q = [(s * (6.0 + o), 16.0 + o, h), (s * (6.0 + o), 26.3 + o, h), (0, 21.0, ridge), (0, 16.0 + o, ridge)]
            k.face(q if s > 0 else q[::-1])
        k.face([(6.0 + o, 26.3 + o, h), (-6.0 - o, 26.3 + o, h), (0, 21.0, ridge)])
    with k.use("plaster"):                                            # wall over the towers' back side, closes the roof
        k.face([(-HALF, Y1 + 0.02, 9.0), (HALF, Y1 + 0.02, 9.0), (HALF, Y1 + 0.02, eaves), (0, Y1 + 0.02, ridge), (-HALF, Y1 + 0.02, eaves)])


def build(k):
    materials(k)
    front(k)
    porch(k)
    tower(k, -1)
    tower(k, 1)
    body(k)
    for x in (-11.4, 11.4):
        k.flood(x, -40, -1.0, 260, aim=(0, 1))
    k.flood(0, -42, -1.0, 230, aim=(0, 1))
    for x in (-11.4, 11.4):
        k.flood(x, -26.5, 21.8, 26, aim=(0, 1))
    k.lamp(0, PORCH - 0.6, 5.6, 14)


if __name__ == "__main__":
    calmer_light()
    export("szent_imre_church", build, E, N, FRONT, GROUND, replaces=["w53040448"],
           cut=[[(-14.6, -22.2), (-8.2, -22.2), (-8.2, -26.3), (8.2, -26.3), (8.2, -22.2), (14.6, -22.2), (14.6, 16.0), (13.2, 16.0), (13.2, 24.1), (6.0, 24.1), (6.0, 26.3), (-6.0, 26.3), (-6.0, 24.1), (-13.2, 24.1), (-13.2, 16.0), (-14.6, 16.0)]],
           pads=[([(-8.8, -34.5), (8.8, -34.5), (8.8, PORCH - 0.4), (-8.8, PORCH - 0.4)], -1.5)],
           info={"name": "Budai ciszterci Szent Imre-templom", "name_en": "Cistercian Church of St Emeric", "year": "1938", "architect": "Gyula Walder"})
