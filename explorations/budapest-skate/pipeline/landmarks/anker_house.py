"""Anker palace (Anker-ház), Deák Ferenc tér 6 (Ignác Alpár, 1910): the yellow insurance palace with six giant columns, a gable, a tower with a steep metal roof behind it and a round turret at each end.

Sources: outline from the map (r12944).  Heights, columns, gable, tower and turrets from one photograph: "Budapest Deák Ferenc tér (54175977554).jpg", Jorge Franganillo, 25 November 2024, CC BY 2.0,
Wikimedia Commons.  Its camera was fitted to the two turrets of the outline and to the dome and the towers of St Stephen's Basilica (errors of 2 pixels in 1280): it stands at (56.4, -56.4, 1.5) of the
frame below, so each thing on a known wall has a measured height, good to about 0.3 m on the front and 1 m on the tower.
Guessed: shops and the entrance behind the tram, the sides that the photograph does not show (windows as on the visible side), the yard, roofs from the aerial photograph of 2016 (grey, flat on top).
The lettering on the architrave is too weathered to be read in the photograph and is left out.

Frame: origin in the middle of the front, which lies in y = 0 between the turrets and looks to -y (south-west, towards the square).

run: python landmarks/anker_house.py [preview out.png | beside out.png photo eye at fov]
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import rect  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

E, N, FRONT = 1131.82, -6.325, 221.6
ID = "r12944"
STEP = 4.4                                                         # from column to column
MID = 0.27                                                         # middle between the turrets, and of the columns
COLUMNS = [MID + STEP * (i - 2.5) for i in range(6)]
WINDOWS = [MID + STEP * (i - 3) for i in range(7)]
S, W = (18.5, 3.8), (-17.95, 3.5)                                  # middles of the turrets; they stand 0.6 m farther out than in the map, because the photograph shows them stand forward of the wall
R = 4.3                                                            # their walls
PORTICO, WALL = 13.3, 0.3                                          # half width of the part with the columns; the wall lies so far behind the outline of the map, which goes round the foot of the pillars
LEFT, RIGHT = -15.55, 16.1                                         # where the wall meets the turrets
SHOPS, BAND, PARAPET, FOOT2, COURSE, ARCHITRAVE, CORNICE, EAVE = 8.2, 9.4, 13.3, 14.4, 18.4, 25.75, 27.1, 28.1
ROWS = [(10.0, 2.7), (14.55, 2.25), (18.95, 2.15), (22.95, 2.2)]   # sill and height of the windows of the four storeys above the shops
GABLE = 6.7
T_X, T_Y, T_MID = 6.6, 3.7, 3.55                                   # tower: half width, half depth, middle
TIP = 57.5                                                         # middle of the globe


def materials(k):
    k.material("plaster", "#c8944a", pattern="ashlar", size=(60.0, 0.56), line=0.022, color2="#9f7434", vary=0.1)
    k.material("trim", "#d3a75c", vary=0.1)
    k.material("pale", "#cdb98c", pattern="ashlar", size=(60.0, 0.5), line=0.02, color2="#a8976c", vary=0.08)
    k.material("stone", "#dccba0", vary=0.14)
    k.material("bare", "#b9a47c", vary=0.2)
    k.material("glass", "#3c4850", rough=0.1, kind="window", pattern="panes", size=(0.66, 1.2), color2="#e9e6dc", line=0.07, lit=0.35)
    k.material("shop", "#343c40", rough=0.08, kind="window", pattern="panes", size=(1.5, 2.3), color2="#6b4a34", line=0.07, lit=0.8)
    k.material("door", "#3a2a20", rough=0.5, kind="window", pattern="panes", size=(0.8, 2.6), color2="#5a3e2a", line=0.12, lit=0.6)
    k.material("dark", "#4a3c2a", vary=0.1)
    k.material("frame", "#5f4632", rough=0.55, vary=0.1)
    k.material("metal", "#a9adab", rough=0.62, pattern="seams", size=(0.62, 2.2), vary=0.12)
    k.material("edge", "#949b9c", rough=0.6, vary=0.1)
    k.material("roof", "#8c8c88", rough=0.72, pattern="seams", size=(0.7, 3.0), vary=0.12)
    k.material("yard", "#c9ae78", vary=0.12)
    k.material("iron", "#33322f", rough=0.5, metal=0.4)
    k.material("bars", "#33322f", rough=0.5, metal=0.4, pattern="lattice", size=(0.3, 0.3), line=0.03)
    k.material("chimney", "#a98a5c", vary=0.2)


site, OUT = v.place(ID, E, N, FRONT)
RING = [(round(x, 2), round(y, 2)) for x, y in Polygon(OUT.exterior if hasattr(OUT, "exterior") else OUT).exterior.coords[:-1]]
YARD = [(x, y) for x, y in list(OUT.interiors[0].coords)[:-1]]


def turn(x, y, r, a):
    """Frame on a turret: a degrees from the front (-y) towards +x, r metres from its middle."""
    return dict(x=x + r * math.sin(math.radians(a)), y=y - r * math.cos(math.radians(a)), yaw=a)


def corners():
    """Corners of the outline where the turrets end and the long walls begin: (left end, right end, far right, the rest of the ring round the back to the left end)."""
    near = lambda p: min(range(len(RING)), key=lambda i: math.dist(RING[i], p))
    local = lambda e, n: tuple(np.array([(e - E) * -math.cos(math.radians(FRONT)) + (n - N) * math.sin(math.radians(FRONT)), -((e - E) * math.sin(math.radians(FRONT)) + (n - N) * math.cos(math.radians(FRONT)))]))
    a, b = near(local(1152.08, -17.76)), near(local(1117.30, 9.92))
    return [RING[i % len(RING)] for i in range(a, b + 1 if b > a else b + 1 + len(RING))]


def windows(xs, rows=ROWS, w=1.15):
    return [rect(x, z, w, h) for x in xs for z, h in rows]


def front(k):
    """The wall between the turrets: shops, a row of slanting pillars that carry a parapet with garlands, the columns and the gable."""
    wide = RIGHT - LEFT
    with k.at(0, WALL, 0):
        with k.use("pale"):
            opens = [rect(x, 0.15, 3.1, 4.3, "open") for x in WINDOWS] + [rect(x, 5.25, 3.0, 2.75, "shop") for x in WINDOWS]
            v.wall(k, wide, SHOPS - v.FOOT, opens, 0.4, LEFT, v.FOOT)
        for i, x in enumerate(WINDOWS):
            v.shop(k, x - 1.55, x + 1.55, 0.15, 4.45, 3 if i == 3 else 2, 3.3, door=1 if i in (0, 3, 6) else None, frame="frame", depth=0.4)
        with k.use("plaster"):
            upper = windows(WINDOWS, ROWS[1:])
            v.wall(k, wide, EAVE - SHOPS, [rect(x, ROWS[0][0], 1.7, ROWS[0][1]) for x in WINDOWS] + upper, 0.28, LEFT, SHOPS)
        if k.lod < 2:
            v.bands(k, upper, 0.16, 0.05)
            v.course(k, [(LEFT, 0), (RIGHT, 0)], COURSE - 0.5, 0.45, 0.2, mat="trim"); v.course(k, [(LEFT, 0), (RIGHT, 0)], SHOPS, 0.3, 0.14, mat="trim")
            with k.use("trim"):                                    # fields below the windows
                for x in WINDOWS:
                    s8.block(k, x - 0.5, x + 0.5, 21.5, 22.5, 0.07)
    consoles(k)
    for x in COLUMNS:
        with k.use("stone"):
            column(k, ARCHITRAVE - FOOT2, 0.62, x, -0.4, FOOT2)
    portico(k)


def consoles(k):
    """Eight slanting pillars, each with a figure on its head, and between them the parapet with garlands."""
    spots = [MID - 15.2, *COLUMNS, MID + 15.2]
    a0, a1 = spots[0] - 0.5, spots[-1] + 0.5
    side = [(WALL, SHOPS - 0.3), (-0.2, SHOPS - 0.2), (-0.55, 11.0), (-1.3, PARAPET - 0.1), (-1.3, PARAPET + 0.25), (WALL, PARAPET + 0.25)]
    with k.use("trim"):
        for x in spots:
            if k.lod == 2:
                continue
            for a, b in zip(side[:-1], side[1:]):
                k.face([(x - 0.5, *a), (x + 0.5, *a), (x + 0.5, *b), (x - 0.5, *b)])
            k.face([(x + 0.5, y, z) for y, z in side][::-1]); k.face([(x - 0.5, y, z) for y, z in side])
        k.box(a1 - a0, 1.25 + WALL, 0.3, (a0 + a1) / 2, (WALL - 1.25) / 2, PARAPET, bottom=True)
        k.box(a1 - a0, 0.2, 0.95, (a0 + a1) / 2, -1.1, PARAPET + 0.3)
        if not k.lod:
            for a, b in zip(spots[:-1], spots[1:]):
                with k.at(0, -1.2, 0):
                    v.swag(k, (a + b) / 2, PARAPET + 1.1, b - a - 1.0, 0.42, 0.1, 0.24)
    with k.use("stone"):
        for x in spots:
            if k.lod == 0:
                with k.at(x, -1.15, PARAPET - 1.2):                # a herm: block, shoulders, head
                    k.box(0.72, 0.5, 1.9, 0, 0, 0); k.lathe([(0.3, 1.9), (0.42, 2.2), (0.2, 2.5), (0.24, 2.75), (0.2, 3.0), (0, 3.1)], 8, crease=60)
            elif k.lod == 1:
                k.box(0.7, 0.55, 3.0, x, -1.15, PARAPET - 1.2)


def column(k, h, r, x, y, z):
    """Column of drums with a fluted lower part and a capital of short, thick leaves."""
    with k.at(x, y, z):
        if k.lod == 2:
            return k.lathe([(r, 0), (r * 0.86, h)], 6)
        k.box(2.5 * r, 2.5 * r, 0.3, 0, 0, 0)
        k.lathe([(r * 1.2, 0.3), (r * 1.2, 0.5), (r * 1.04, 0.62), (r, 0.8), (r, h * 0.3), (r * 1.03, h * 0.3), (r * 1.03, h * 0.31), (r * 0.98, h * 0.315), (r * 0.86, h - 1.25)], 16, crease=40)
        k.lathe([(r * 0.86, h - 1.25), (r * 0.98, h - 1.2), (r * 0.98, h - 1.1), (r * 0.9, h - 1.05), (r * 1.12, h - 0.45), (r * 1.5, h - 0.28)], 8, crease=30)
        k.box(2.9 * r, 2.9 * r, 0.28, 0, 0, h - 0.28, bottom=True)


def portico(k):
    """Architrave, cornice and gable over the columns."""
    f, h = -1.1, PORTICO - 0.5
    with k.at(MID, 0, 0):
        with k.use("trim"):
            k.box(2 * h, WALL - f, CORNICE - ARCHITRAVE, 0, (WALL + f) / 2, ARCHITRAVE, bottom=True)
            v.crown(k, [(-h, WALL), (-h, f), (h, f), (h, WALL)], CORNICE, EAVE - CORNICE, 0.95, 0.62, w=0.24)
        z, w, top = EAVE + 0.1, h + 0.95, EAVE + 0.1 + GABLE
        outer, inner_ = [(-w, z), (w, z), (0, top)], [(-w + 2.3, z), (w - 2.3, z), (0, top - 1.05)]
        with k.use("plaster"):
            v.plane(k, Polygon(outer), f + 0.1)
        with k.use("trim"):                                        # sloping cornice: a band that stands forward, closed on all sides
            k.plate(Polygon(outer).difference(Polygon(inner_)), 1.0, f - 0.9)
            if not k.lod:
                for s in (-1, 1):                                  # blocks under it, upright bars that grow towards the middle, and the frame of the niche
                    for i in range(17):
                        x = s * (0.9 + i * 0.62)
                        under = z + (top - 1.05 - z) * (1 - abs(x) / (w - 2.3))
                        if under > z + 0.45:
                            k.box(0.24, 0.6, 0.3, x, f - 0.25, under - 0.42, bottom=True)
                    with k.at(0, f + 0.1, 0):
                        for i in range(9):
                            x = s * (3.1 + i * 0.72)
                            s8.block(k, x - 0.16, x + 0.16, z + 0.4, z + 0.4 + 4.3 * max(0.1, 1 - abs(x) / 10.4), 0.1)
                        s8.block(k, *sorted((s * 1.1, s * 1.75)), z + 0.3, z + 4.2, 0.22)
        with k.use("metal"):                                       # the roof behind the gable, up to the tower
            k.face([(w, f - 0.9, z), (w, 3.0, z), (0, 3.0, top), (0, f - 0.9, top)]); k.face([(0, f - 0.9, top), (0, 3.0, top), (-w, 3.0, z), (-w, f - 0.9, z)])
        if not k.lod:
            with k.use("dark"):
                v.plane(k, v.arch(0, z + 0.5, 1.7, 3.4)[0], f + 0.06)
            with k.use("stone"), k.nocollide():
                k.statue(2.3, "robe", 0, f - 0.15, z + 0.6, tris=300)


def turret(k, at, side):
    """Round corner: windows in pairs at the front and towards the side street, an iron balcony, a drum and a roof in two tiers.  side: 1 right, -1 left."""
    n, d = 18, 20.0
    wide = 2 * R * math.tan(math.radians(d / 2))
    pairs = {-10.0, 10.0, side * 70.0, side * 90.0}
    singles = {side * 30.0, side * 50.0}
    for i in range(n):
        a = -170.0 + i * d
        if abs((a - side * 40 + 180) % 360 - 180) > 131:           # the back of it lies in the house
            continue
        ops = [rect(0, z + 0.25, 0.98, h + 0.1) for z, h in ROWS[2:]] + [rect(0, *ROWS[0][:1], 1.0, ROWS[0][1])] if a in pairs else []
        if a in singles | {side * -10.0, side * 90.0}:
            ops = ops + [rect(0, ROWS[1][0], 1.05, 2.4)]
        with k.at(**turn(*at, R, a)):
            with k.use("pale"):
                v.wall(k, wide, SHOPS - v.FOOT, [rect(0, 0.5, 1.2, 3.9, "shop"), rect(0, 5.3, 1.25, 2.7, "shop")] if a in pairs | singles else [], 0.3, -wide / 2, v.FOOT)
            with k.use("plaster"):
                v.wall(k, wide, EAVE - SHOPS, ops, 0.25, -wide / 2, SHOPS)
            if not k.lod and a in singles:
                with k.use("trim"):                                # relief on the pier between the pairs
                    s8.block(k, -0.45, 0.45, 23.2, 26.0, 0.08)
    around = lambda r, a0=-175, a1=175, m=24: [(at[0] + r * math.sin(math.radians(q)), at[1] - r * math.cos(math.radians(q))) for q in np.linspace(a0 + side * 40, a1 + side * 40, m)]
    with k.at(at[0], at[1], 0):
        with k.use("trim"):
            k.lathe([(R, SHOPS), (R + 0.14, SHOPS + 0.05), (R + 0.14, SHOPS + 0.25), (R, SHOPS + 0.3)], 24)
            k.lathe([(R, COURSE - 0.5), (R + 0.3, COURSE), (R + 0.3, COURSE + 0.3), (R, COURSE + 0.5)], 24)
            k.lathe([(R, CORNICE - 0.35), (R + 0.2, CORNICE - 0.1), (R + 0.2, CORNICE), (R + 0.75, CORNICE + 0.25), (R + 0.75, CORNICE + 0.6), (R + 0.1, EAVE + 0.1)], 28)
        with k.use("pale"):                                        # drum
            k.lathe([(R + 0.1, EAVE), (R + 0.05, 32.0)], 28)
        with k.use("trim"):
            k.lathe([(R + 0.05, 31.7), (R + 0.28, 32.0), (R + 0.28, 32.3), (R + 0.05, 32.9), (R - 0.15, 33.2)], 28)
        with k.use("metal"):
            k.lathe([(R - 0.15, 33.2), (3.3, 34.9), (2.65, 36.4), (2.25, 37.7)], 20, crease=12)
            k.lathe([(2.1, 38.7), (1.5, 39.7), (0.95, 40.7), (0.35, 41.6)], 16, crease=12)
        with k.use("edge"):
            k.lathe([(2.25, 37.5), (2.55, 37.8), (2.55, 38.05), (2.4, 38.15), (2.4, 38.6), (2.5, 38.7), (2.1, 38.9)], 20)
            k.lathe([(0.35, 41.5), (0.22, 42.0), (0.55, 42.45), (0.6, 42.75), (0.3, 43.1), (0.12, 43.5), (0, 44.2)], 10, crease=60)
    if k.lod < 2:
        with k.use("trim"):                                        # balcony
            k.lathe([(R, PARAPET + 0.2), (R + 0.95, PARAPET + 0.75), (R + 0.95, PARAPET + 1.0), (R, PARAPET + 1.0)], 24, *at)
        v.rail(k, around(R + 0.88, -125, 125, 16), 1.0, PARAPET + 1.0)
        if not k.lod:
            with k.use("trim"), k.nocollide():
                for q in range(-110, 111, 11):
                    with k.at(**turn(*at, R, q + side * 40)):
                        k.box(0.22, 0.5, 0.3, 0, -0.3, CORNICE - 0.1, bottom=True)


def tower(k):
    """The tower behind the gable: walls that sweep out at their foot, an open gallery with four columns, a steep roof in two tiers and a globe carried by figures."""
    y0, y1, top = T_MID - T_Y, T_MID + T_Y, 39.2
    sweep = [(10.6, EAVE), (10.6, 31.6), (9.4, 32.3), (8.3, 33.5), (7.5, 35.2), (7.0, 37.0), (T_X, 38.4)]
    shape = Polygon([*[(x, z) for x, z in sweep], (T_X, top), (-T_X, top), *[(-x, z) for x, z in sweep[::-1]]])
    hole = s8.box_poly(-3.7, 34.5, 3.7, 38.0)
    with k.use("bare"):
        v.plane(k, shape.difference(hole) if k.lod < 2 else shape, y0)
        with k.at(0, y1, 0, yaw=180):
            v.plane(k, shape, 0)
    for s in (-1, 1):                                              # sides, with sheet metal on the sweep
        pts = [*sweep, (T_X, top)]
        for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
            with k.use("bare" if i == 0 or i >= 5 else "edge"):
                k.face([(s * a[0], y0, a[1]), (s * a[0], y1, a[1]), (s * b[0], y1, b[1]), (s * b[0], y0, b[1])][::s])
    if k.lod < 2:
        with k.use("dark"):
            with k.at(0, y0, 0):
                v.plane(k, hole, 1.3)
                k.face([(-3.7, 0, 34.5), (3.7, 0, 34.5), (3.7, 1.3, 34.5), (-3.7, 1.3, 34.5)]); k.face([(-3.7, 1.3, 38.0), (3.7, 1.3, 38.0), (3.7, 0, 38.0), (-3.7, 0, 38.0)])
                k.face([(-3.7, 0, 34.5), (-3.7, 1.3, 34.5), (-3.7, 1.3, 38.0), (-3.7, 0, 38.0)]); k.face([(3.7, 1.3, 34.5), (3.7, 0, 34.5), (3.7, 0, 38.0), (3.7, 1.3, 38.0)])
        with k.use("trim"):
            for x in (-2.2, -0.73, 0.73, 2.2):
                k.lathe([(0.34, 34.5), (0.28, 37.6), (0.45, 38.0)], 8, x, y0 + 0.4, crease=50)
            s8.block(k, -4.1, 4.1, 34.2, 34.5, 0.15, y0) if not k.lod else None
        with k.use("trim"):                                        # a round shield on the side walls
            for s in (-1, 1):
                with k.at(s * T_X, T_MID, 36.4, yaw=90 * s):
                    v.plane(k, v.oval(0, 0, 1.7, 2.2)[0], -0.3) if not k.lod else None
    box = lambda w, d: [(-w, T_MID - d), (w, T_MID - d), (w, T_MID + d), (-w, T_MID + d)]
    with k.use("trim"):
        v.crown(k, box(T_X, T_Y), top, 0.9, 0.75, 0.6, closed=True, w=0.22)
    with k.use("edge"):
        s8.skirt(k, box(T_X + 0.8, T_Y + 0.7), top + 0.95, box(6.5, 3.7), 41.9)
        if not k.lod:
            for p, q in zip(box(7.0, 4.15), box(7.0, 4.15)[1:] + box(7.0, 4.15)[:1]):       # upright ornaments along the edge
                m = round(math.dist(p, q) / 1.15)
                for i in range(m + 1):
                    t = i / m
                    k.box(0.22, 0.22, 0.75, p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, top + 1.2, bottom=True)
    with k.use("metal"):
        levels = [(6.5, 3.7, 41.9), (5.1, 3.25, 44.3), (3.8, 2.8, 46.9), (2.7, 2.45, 49.2)]
        for (a, b, z0), (c, d, z1) in zip(levels[:-1], levels[1:]):
            s8.skirt(k, box(a, b), z0, box(c, d), z1)
        levels = [(2.3, 2.1, 50.35), (1.45, 1.35, 52.4), (0.95, 0.9, 54.0)]
        for (a, b, z0), (c, d, z1) in zip(levels[:-1], levels[1:]):
            s8.skirt(k, box(a, b), z0, box(c, d), z1)
    with k.use("edge"):
        k.box(5.9, 5.3, 0.35, 0, T_MID, 49.0, bottom=True); k.box(5.5, 4.9, 0.8, 0, T_MID, 49.35)
        k.box(2.2, 2.1, 0.3, 0, T_MID, 53.9, bottom=True); k.box(1.5, 1.4, 1.1, 0, T_MID, 54.2)
        if not k.lod:                                              # dormer in the upper slope
            k.box(1.3, 0.8, 1.5, 0, T_MID - 1.75, 50.5)
    with k.use("stone"), k.nocollide():
        if k.lod == 0:
            for q in (0, 90, 180, 270):
                with k.at(0, T_MID, 55.3, yaw=q):
                    k.statue(1.65, "raised", 0, -0.45, 0, tris=250)
        else:
            k.box(0.9, 0.9, 1.7, 0, T_MID, 55.3)
        k.sphere(0.72, 0, T_MID, TIP, n=14)
        if k.lod < 2:                                              # the large figures at the feet of the sweep
            for s in (-1, 1):
                k.box(1.5, 1.5, 1.2, s * 10.6, 0.9, 31.4, bottom=True)
                k.statue(4.3, "robe", s * 10.6, 0.9, 32.6, tris=500)


def attic(k, path):
    """Parapet over the main cornice: a low wall with upright blocks."""
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b) as L, k.use("pale"):
            k.box(L, 0.45, 1.3, L / 2, 0.25, EAVE)
            n = max(2, round(L / 1.0))
            if k.lod < 2:
                for i in range(n):
                    k.box(0.5, 0.5, 0.9, (i + 0.5) * L / n, 0.25, EAVE + 1.3)
                for x in (0.5, L - 0.5):
                    k.box(1.0, 0.6, 1.5, x, 0.25, EAVE + 1.3)


def long_wall(k, a, b, block=0.0, first=2.2):
    """A wall on a side street: shops, windows every 2.65 m, main cornice; block: metres at its beginning that belong to the corner with the attic."""
    with k.along(a, b) as L:
        n = max(1, round((L - 1.6) / 2.65))
        xs = [L * (i + 0.5) / n for i in range(n)]
        low = [rect(x, 0.3, min(2.0, L / n - 0.6), 4.1, "shop" if i % 7 != 3 else "door") for i, x in enumerate(xs)] + [rect(x, 5.3, min(1.9, L / n - 0.6), 2.6, "shop") for x in xs]
        with k.use("pale"):
            v.wall(k, L, SHOPS - v.FOOT, low, 0.3, 0, v.FOOT)
        with k.use("plaster"):
            ops = [rect(x, z, 1.1, h) for x in xs for z, h in ROWS]
            v.wall(k, L, EAVE - SHOPS, ops, 0.25, 0, SHOPS)
        if k.lod < 2:
            v.bands(k, ops, 0.15, 0.05)
            v.course(k, [(0, 0), (L, 0)], SHOPS, 0.3, 0.14, mat="trim"); v.course(k, [(0, 0), (L, 0)], COURSE - 0.4, 0.4, 0.18, mat="trim")
            if L > 20 and not k.lod:                               # every third pier is a flat strip with a console under the cornice
                with k.use("trim"):
                    for i in range(0, n + 1, 3):
                        x = min(max(L * i / n, 0.45), L - 0.45)
                        s8.block(k, x - 0.4, x + 0.4, COURSE + 0.1, CORNICE, 0.14)
        v.crown(k, [(0, 0), (L, 0)], CORNICE, EAVE - CORNICE, 0.85, 0.62, mat="trim", w=0.22)
        if block:
            attic(k, [(0.3, 0), (block, 0)])
            if not k.lod:                                          # small gabled dormers along the edge of the roof
                with k.use("trim"):
                    for i in range(7):
                        x = block + 2.4 + i * 5.3
                        k.box(0.9, 0.9, 1.0, x, 1.0, EAVE + 0.3); k.plate([(x - 0.55, EAVE + 1.3), (x + 0.55, EAVE + 1.3), (x, EAVE + 2.0)], 0.95, 0.5)


def build(k):
    materials(k)
    s8.coarse(k, 0.35)
    path = corners()
    front(k)
    for i, (a, b) in enumerate(zip(path[:-1], path[1:])):
        long_wall(k, a, b, 9.3 if i == 0 else 0.0)
    turret(k, S, 1), turret(k, W, -1)
    for a, b in ((LEFT, MID - PORTICO + 0.5), (MID + PORTICO - 0.5, RIGHT)):
        v.crown(k, [(a, WALL), (b, WALL)], CORNICE, EAVE - CORNICE, 0.85, 0.62, mat="trim", w=0.22)
        attic(k, [(a, WALL), (b, WALL)])
    ring = [(LEFT, WALL + 0.1), (RIGHT, WALL + 0.1), *path]
    v.roof(k, ring, EAVE, 5.5, 33.2, [YARD], "roof", "roof")
    v.yard(k, YARD, 33.2, [1.5, 5.5, 10.0, 14.6, 19.0, 23.2], 3.2, "yard")
    with k.at(MID, 0, 0):
        tower(k)
    v.chimneys(k, [(8.0, 14.0), (20.0, 20.0), (-10.0, 18.0), (2.0, 30.0)], 33.2)
    for x in (-9, 0, 9):
        k.flood(x, -9.0, 1.0, 130, (0, 1))


if __name__ == "__main__":
    v.main("anker_house", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Anker-ház", "name_en": "Anker Palace", "year": 1910, "architect": "Ignác Alpár"})
