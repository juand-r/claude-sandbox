"""Szell Kalman ter: metro hall with the folded fan roof (Istvan Czegledi and others 1972, rebuilt 2016), clock column, relief wall, planters, stop shelters, and the former
Post Palace (Gyula Sandy 1924) above the square.

    python landmarks/szell_kalman_ter.py            writes web/data/landmarks/szell_kalman_ter.bin and .json

Frame: -y = the open front of the fan (compass 234.9 degrees), z = 0 is the paving in front of the hall.

Sources. Outlines: OpenStreetMap w487173839 (hall 31.1 m in front, 7.5 m at the back, 35.7 m long), w532777789, w532777790, w595413636..39 (shelters), r2891166 and w532777781
(Post Palace and its round tower). Photograph 10 with a solved camera (vertical errors below 5 pixels): folds at the front edge 7.3 m (valley) and 10.0 m (crest), head of the glass
6.9 m, clock column 6.0 m high at (-6.1, -31.7), relief wall 3.2 to 3.9 m high. Photograph 07: ten crests and nine valleys, nine axes of glass, roof 3 to 4 m high at the back.
Photograph 06 with a solved camera: planter, trees, tower top 31 m, cornice 23.5 m above the terrace of the Post Palace.
Not real: the terrace of the Post Palace lies about 5 m above the square, in the terrain data it is level with it; the stairs and the shops in the slope are therefore left out.
Guessed: courtyard, sides away from the square and storey heights of the Post Palace.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
import shapely.ops
from shapely.geometry import Point, Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect  # noqa: E402
from shared_lipotvaros import panel, plate2, poly_face, quads, stamp, sweep  # noqa: E402
from shared_g13 import place, rail, write  # noqa: E402
from shared_ground import Ground  # noqa: E402

YF, YB, YG = -17.8, 17.8, -14.0                                       # roof front, roof back, glass front
SHELTERS = [[(-53.1, -6.5), (-46.5, -0.4), (-31.6, 17.6), (-37.3, 16.3), (-54.9, -4.9)], [(-33.1, 4.8), (-28.3, 5.9), (-10, 27.4), (-10.4, 28.3), (-11, 28.9), (-18, 23.4)],
            [(45.4, -26.4), (47.6, -22.7), (39.3, 5.3), (37.7, 5.3), (38.6, -4)], [(40.1, -43.8), (41.7, -43.8), (40.8, -34.5), (33.9, -11.7), (31.8, -16.6)],
            [(-17.6, -66.1), (-13.2, -68.2), (15.1, -59.8), (14.4, -58.2), (6.2, -59.5)], [(-21.5, -57.1), (-12.2, -56.2), (10.5, -49.4), (5.7, -47.4), (-21.7, -55.5)]]
PLACE = place("szell_kalman_ter")
G = Ground(PLACE["e"], PLACE["n"], PLACE["front"], PLACE["ground"])       # height of the bare ground of the city in this frame: the square is not level
CLOCK = (-6.1, -31.7)
P0 = G.level([(28, -91), (19, -93), (9, -96), (0, -98), (-9, -100)])  # ground before the Post Palace
BASE, STOREY, CORNICE = P0 + 3.7, 3.3, P0 + 23.6


def materials(k):
    m = k.material
    m("concrete", "#9a958a", 0.92, pattern="bands", size=(1.0, 0.16), color2="#8b867b", vary=0.12, line=0.012)
    m("smooth", "#a3a19a", 0.9, vary=0.15)
    m("glass", "#2b3a40", 0.08, pattern="panes", size=(1.72, 2.2), color2="#1c1f20", line=0.06, kind="window", lit=0.95)
    m("black", "#1d2021", 0.55, 0.4, vary=0.1)
    m("louver", "#24272a", 0.7, 0.2, pattern="bands", size=(1.0, 0.14), color2="#131516", line=0.03)
    m("sign", "#23407e", 0.4, vary=0.05)
    m("signlight", "#e8ecf2", 0.4, kind="light", lit=0.8)
    m("screen", "#f2d58a", 0.4, kind="light", lit=0.9)
    m("led", "#ffb646", 0.4, kind="light", lit=0.9)
    m("relief", "#8fa39c", 0.6, pattern="scales", size=(0.9, 0.7), color2="#c0c2b4", color3="#6d8f8c", vary=0.35, line=0.02)
    m("joint", "#a3a89c", 0.75, vary=0.1)
    m("glaze", "#768985", 0.5, vary=0.4)
    m("earth", "#857f72", 0.8, vary=0.3)
    m("blocks", "#a0a297", 0.8, pattern="ashlar", size=(0.24, 0.17), color2="#8b9187", vary=0.1, line=0.012)
    m("ring", "#aaa59b", 0.85, pattern="paving", size=(0.4, 0.8), color2="#7d7a73", vary=0.15, line=0.015)
    m("metal", "#8c9194", 0.4, 0.7, vary=0.1)
    m("white", "#c5c7c5", 0.5, 0.2, vary=0.08)
    m("soil", "#4d4030", 1.0, vary=0.4)
    m("green", "#4f6137", 1.0, vary=0.4)
    m("wood", "#8a5a38", 0.75, pattern="planks", size=(0.12, 2.0), color2="#5a3a25", vary=0.2, line=0.012)
    m("brick", "#98513a", 0.9, pattern="brick", size=(0.27, 0.08), color2="#77412f", color3="#a9614a", vary=0.18, line=0.01)
    m("pale", "#bdb5a6", 0.88, vary=0.12)
    m("grey", "#877d74", 0.9, vary=0.12)
    m("stone", "#a59b8a", 0.9, pattern="ashlar", size=(1.1, 0.5), color2="#80776a", vary=0.14, line=0.012)
    m("rough", "#98866f", 0.95, pattern="rustic", size=(0.9, 0.42), color2="#6f6251", vary=0.25, line=0.03)
    m("pane", "#27323a", 0.1, pattern="panes", size=(0.62, 0.72), color2="#4d5f69", line=0.07, kind="window", lit=0.35)
    m("gate", "#5b3524", 0.6, pattern="panes", size=(0.6, 0.6), color2="#3b2116", line=0.05)
    m("flat", "#77736c", 0.95, vary=0.25)
    m("red", "#a8322c", 0.8)
    m("flagwhite", "#d2d0c8", 0.8)
    m("flaggreen", "#2f6a45", 0.8)
    m("lamp", "#fff0cf", 0.4, kind="light", lit=0.9)


# ---- metro hall -----------------------------------------------------------------------------------------------------------------------------------

def half(y):
    """Half width of the roof."""
    return 15.55 + (y - YF) / (YB - YF) * (3.8 - 15.55)


def folds(y, lift=0.0):
    """Points (x, z) of the folded slab at y: crest, valley, ..., crest."""
    t = (y - YF) / (YB - YF)
    lo, hi, w, s = 7.3 + t * (2.95 - 7.3), 10.0 + t * (4.0 - 10.0), half(y), 1 - 0.7 * t
    step = 2 * w / 9
    out = []
    for i in range(10):
        c = -w + i * step
        f = 0.28 * s
        if i in (0, 9):
            out += [(c, hi)]
        else:
            out += [(c - f, hi), (c + f, hi)]
        if i < 9:
            v = 0.36 * s
            out += [(c + step / 2 - v, lo), (c + step / 2 + v, lo)]
    return [(x, z + lift) for x, z in out]


def roof(k):
    a, b = folds(YF), folds(YB)
    A, C = folds(YF, 0.42), folds(YB, 0.3)
    n = len(a)
    low, up, front, back = [], [], [], []
    for i in range(n - 1):
        p, q = i, i + 1
        up.append([(A[p][0], YF, A[p][1]), (A[q][0], YF, A[q][1]), (C[q][0], YB, C[q][1]), (C[p][0], YB, C[p][1])])
        low.append([(a[q][0], YF, a[q][1]), (a[p][0], YF, a[p][1]), (b[p][0], YB, b[p][1]), (b[q][0], YB, b[q][1])])
        front.append([(a[p][0], YF, a[p][1]), (a[q][0], YF, a[q][1]), (A[q][0], YF, A[q][1]), (A[p][0], YF, A[p][1])])
        back.append([(b[q][0], YB, b[q][1]), (b[p][0], YB, b[p][1]), (C[p][0], YB, C[p][1]), (C[q][0], YB, C[q][1])])
    side = [[(a[0][0], YF, a[0][1]), (A[0][0], YF, A[0][1]), (C[0][0], YB, C[0][1]), (b[0][0], YB, b[0][1])], [(A[-1][0], YF, A[-1][1]), (a[-1][0], YF, a[-1][1]), (b[-1][0], YB, b[-1][1]), (C[-1][0], YB, C[-1][1])]]
    with k.use("concrete"):
        for q in low + up:                                            # the planks of the formwork run along the folds
            k.face(q)
    with k.use("smooth"):
        quads(k, front + back + side)
        k.prism([(-3.9, YB - 0.7), (3.9, YB - 0.7), (3.9, YB), (-3.9, YB)], -0.6, 3.1)       # wall that carries the narrow end
    if k.lod == 0:                                                    # lines for the birds and hooks at the crests
        with k.use("black"), k.nocollide():
            for i in range(1, 9):
                x0, x1 = -half(YF) + i * 2 * half(YF) / 9, -half(YB) + i * 2 * half(YB) / 9
                k.tube([(x0, YF, 10.75), (x1, YB, 4.5)], 0.012, 3)


def glass_front(k):
    w = half(YG)
    step = 2 * w / 9
    xs = [-w + step * (i + 0.5) for i in range(9)]
    f = folds(YG)
    top = 6.75
    inside = [(x, z + 0.05) for x, z in f if xs[0] - 0.4 <= x <= xs[-1] + 0.4]
    with k.at(0, YG):
        with k.use("glass"):
            k.wall(xs[-1] - xs[0], top, x=xs[0])
        with k.use("louver"):
            k.wall(1, 1, outline=[(xs[0], top)] + [(xs[-1], top)] + [(min(max(x, xs[0]), xs[-1]), z) for x, z in inside[::-1]])
        with k.use("black"):
            if k.lod < 2:
                for x in xs:
                    k.box(0.2, 0.3, top + 0.1, x, -0.05, 0)
                for z, h in ((2.45, 0.12), (4.75, 0.12), (6.65, 0.2)):
                    k.box(xs[-1] - xs[0], 0.2, h, 0, -0.03, z, bottom=True)
        if k.lod < 2:
            for i in (0, 1, 7):
                with k.use("sign"):
                    k.box(step - 0.25, 0.12, 0.42, xs[i] + step / 2, -0.2, 2.5, bottom=True)
                with k.use("signlight"):
                    k.box(step * 0.42, 0.04, 0.16, xs[i] + step * 0.58, -0.28, 2.63)
                    k.box(0.26, 0.04, 0.26, xs[i] + step * 0.2, -0.28, 2.58)
                with k.use("black"):                                  # open leaves of the doors
                    for s in (0.12, 0.88):
                        k.box(0.08, 0.9, 2.4, xs[i] + step * s, -0.5, 0)
            with k.use("screen"):
                k.box(1.3, 0.1, 2.0, xs[2] + 1.9, -0.25, 0.35)
    # long sides, glass right under the outer fold
    for s in (-1, 1):
        p, q = (s * (half(YG) - step / 2), YG), (s * (half(YB) - 0.42), YB - 0.4)
        a, b = (q, p) if s < 0 else (p, q)
        with k.along(a, b) as L:
            za, zb = (3.0, 6.75) if s < 0 else (6.75, 3.0)
            z = lambda x: za + (zb - za) * x / L
            with k.use("glass"):
                k.wall(L, 7, outline=[(0, 0), (L, 0), (L, zb + 0.3), (0, za + 0.3)])
            if k.lod < 2:
                with k.use("black"):
                    n = 16
                    for i in range(n + 1):
                        x = L * i / n
                        k.box(0.14, 0.22, z(x) + 0.2, x, -0.03, 0, top=False)
                    k.box(L, 0.16, 0.12, L / 2, -0.02, 2.45, bottom=True)
                    if k.lod == 0:
                        for i in range(4, n):
                            x = L * (i if s < 0 else n - i) / n
                            k.box(L / n, 0.12, 0.1, x - L / n / 2 * (1 if s < 0 else -1), -0.02, 4.6 if z(x) > 5 else 3.4, bottom=True)
                for f in (0.62, 0.74, 0.86) if s < 0 else (0.14, 0.26):
                    with k.use("sign"):
                        k.box(2.0, 0.12, 0.36, L * f, -0.18, 2.5, bottom=True)
                    with k.use("signlight"):
                        k.box(1.1, 0.04, 0.14, L * f + 0.2, -0.26, 2.61)
                with k.use("screen"):
                    for f in (0.34, 0.5):
                        k.box(1.3, 0.12, 2.0, L * f, -0.5, 0.4, bottom=True)
                with k.use("black"):
                    for f in (0.34, 0.5):
                        k.box(1.6, 0.3, 2.6, L * f, -0.35, 0)
    with k.use("smooth"):
        P = Polygon([(-half(YG) - 0.2, YG - 0.6), (half(YG) + 0.2, YG - 0.6), (3.9, YB), (-3.9, YB)])
        k.prism(P, -0.7, 0.05)


def city_map(k, face, river):
    """Fields of the map between pale streets: glazed green hills, earth, blocks of houses. The pattern is made up; only colours, size of the fields and the river along the fold follow photographs 07 and 10."""
    x1, z1 = face.bounds[2:]
    water = shapely.box(x1 - 0.75, 0, x1, z1) if river else Polygon()
    fields = [face.difference(water)]
    while len(fields) < 46:                                           # long straight streets cut the largest field again and again
        c = fields.pop(max(range(len(fields)), key=lambda i: fields[i].area))
        u, a = c.representative_point(), math.radians((28, 118, 62, 0)[int(k.rng.integers(4))] + 24 * k.rng.random())
        d = (9 * math.cos(a), 9 * math.sin(a))
        fields += shapely.get_parts(shapely.ops.split(c, shapely.LineString([(u.x - d[0], u.y - d[1]), (u.x + d[0], u.y + d[1])]))).tolist()
    if river:
        fields.append(water.intersection(face))
    for i, c in enumerate(fields):
        c = c.buffer(-0.014, join_style="mitre")
        near = c.centroid.x / x1 if not c.is_empty else 0
        name = "glaze" if river and i == len(fields) - 1 else ("blocks", "glaze", "earth")[int(k.rng.choice(3, p=[0.55, 0.3, 0.15] if river and near > 0.35 else [0.25, 0.42, 0.33]))]
        with k.use(name), k.at(0, -0.02):
            for part in shapely.get_parts(c):
                if part.geom_type == "Polygon" and part.area > 0.01:
                    poly_face(k, part, 0.0)


def relief_wall(k):
    """Folded wall with the map of Buda in ceramics and stone in front of the glass."""
    L, M, R = (-4.6, -16.7), (-0.6, -17.6), (5.8, -17.6)
    for a, b, ha, hb in ((L, M, 3.15, 3.85), (M, R, 3.85, 3.6)):
        with k.along(a, b) as w:
            with k.use("relief" if k.lod else "joint"):
                k.wall(w, 4, outline=[(0, -0.5), (w, -0.5), (w, hb), (0, ha)])
            if k.lod == 0:
                city_map(k, Polygon([(0.05, 0.03), (w - 0.05, 0.03), (w - 0.05, hb - 0.05), (0.05, ha - 0.05)]), river=a == L)
    with k.use("smooth"):
        back = [(5.8, -16.9), (-0.45, -16.9), (-4.6, -16.0)]
        for a, b, ha, hb in ((back[0], back[1], 3.6, 3.85), (back[1], back[2], 3.85, 3.15)):
            with k.along(a, b) as w:
                k.wall(w, 4, outline=[(0, -0.5), (w, -0.5), (w, hb), (0, ha)])
        quads(k, [[(-4.6, -16.7, 3.15), (-0.6, -17.6, 3.85), (-0.45, -16.9, 3.85), (-4.6, -16.0, 3.15)], [(-0.6, -17.6, 3.85), (5.8, -17.6, 3.6), (5.8, -16.9, 3.6), (-0.45, -16.9, 3.85)],
                  [(5.8, -17.6, -0.5), (5.8, -16.9, -0.5), (5.8, -16.9, 3.6), (5.8, -17.6, 3.6)], [(-4.6, -16.0, -0.5), (-4.6, -16.7, -0.5), (-4.6, -16.7, 3.15), (-4.6, -16.0, 3.15)]])


def clock(k):
    """Clock column on its ring of stones."""
    if k.lod < 2:                                                     # lies on the paving, which slopes and is 0.12 m above the bare ground
        n = 40 if k.lod == 0 else 16
        rim = [[(R * math.cos(t), R * math.sin(t), G(CLOCK[0] + R * math.cos(t), CLOCK[1] + R * math.sin(t)) - G(*CLOCK) + 0.12 + 0.02) for t in np.linspace(0, 2 * math.pi, n + 1)] for R in (2.85, 3.5)]
        with k.use("ring"):
            quads(k, [[rim[0][i], rim[1][i], rim[1][i + 1], rim[0][i + 1]] for i in range(n)])
    with k.at(yaw=-14):
        with k.use("smooth"):
            k.prism([(-0.72, -0.32), (0.6, -0.32), (0.72, 0.0), (0.6, 0.32), (-0.72, 0.32)], -0.5, 4.95, top=False)
            k.prism([(-0.68, -0.29), (0.56, -0.29), (0.68, 0.0), (0.56, 0.29), (-0.68, 0.29)], 5.35, 5.95)
        with k.use("black"):
            k.prism([(-0.7, -0.31), (0.58, -0.31), (0.7, 0.0), (0.58, 0.31), (-0.7, 0.31)], 4.95, 5.35, top=False)
        with k.use("led"):
            for y, s in ((-0.32, 1), (0.32, -1)):
                for i, x in enumerate((-0.4, -0.2, 0.1, 0.3)):
                    q = [(x - 0.06, y - 0.004 * s, 5.05), (x + 0.06, y - 0.004 * s, 5.05), (x + 0.06, y - 0.004 * s, 5.25), (x - 0.06, y - 0.004 * s, 5.25)]
                    k.face(q if s > 0 else q[::-1])
        if k.lod == 0:
            with k.use("relief"):
                k.beam((0.12, -0.33, 0.1), (0.05, -0.33, 4.9), 0.2, 0.06)
                k.beam((-0.6, -0.33, 3.5), (0.3, -0.33, 3.2), 0.05, 0.05); k.beam((-0.6, -0.33, 3.3), (0.2, -0.33, 3.0), 0.05, 0.05)
                for i in range(5):
                    k.box(0.26, 0.1, 0.36, 0.1, -0.34, 0.6 + 0.62 * i, bottom=True)
            with k.use("pale"):
                k.box(0.5, 0.08, 0.5, -0.42, -0.34, 3.75, bottom=True)
            with k.use("black"):
                k.beam((-0.42, -0.39, 4.0), (-0.42, -0.39, 4.17), 0.02, 0.01); k.beam((-0.42, -0.39, 4.0), (-0.3, -0.39, 3.95), 0.02, 0.01)


def planter(k, pts, h=0.5):
    """Concrete edge to sit on around a bed of plants."""
    P = Polygon(pts)
    Q = P.buffer(-0.42, join_style="mitre")
    with k.use("smooth"):
        k.prism(P.difference(Q), -0.5, h)
    with k.use("soil"):
        k.flat(Q.buffer(0.05), h - 0.12)
    if k.lod == 0:
        with k.use("green"), k.nocollide():
            x0, y0, x1, y1 = Q.bounds
            for i in range(70):
                x, y = x0 + (x1 - x0) * k.rng.random(), y0 + (y1 - y0) * k.rng.random()
                if Q.buffer(-0.3).contains(Point(x, y)):
                    k.lathe([(0.02, 0), (0.28 + 0.2 * k.rng.random(), 0.2), (0, 0.5 + 0.3 * k.rng.random())], 5, x, y, h - 0.15, crease=80)


def bench(k):
    """Wedge of concrete with a wooden seat."""
    if k.lod == 2:
        return
    with k.use("smooth"):
        k.mesh([(-1.0, -0.35, 0), (0.7, -0.35, 0), (0.7, 0.35, 0), (-1.0, 0.35, 0), (-1.0, -0.35, 0.36), (1.05, -0.35, 0.36), (1.05, 0.35, 0.36), (-1.0, 0.35, 0.36)],
               [(0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)])
    with k.use("wood"):
        k.box(2.1, 0.76, 0.09, 0.02, 0, 0.36, bottom=True)
        if k.lod == 0:
            k.box(0.7, 0.08, 0.42, -0.65, 0.33, 0.45)


def shelter(k, pts):
    """Stop: thin pale roof on slender posts, glass at the back, a bench."""
    P = Polygon(pts)
    c = np.asarray(P.minimum_rotated_rectangle.exterior.coords)
    e = c[1:] - c[:-1]
    i = int(np.argmax(np.linalg.norm(e, axis=1)))
    d = e[i] / np.linalg.norm(e[i])
    m = np.array(P.centroid.coords[0])
    L = np.linalg.norm(e[i])
    with k.at(0, 0, G(*m)):
        _shelter(k, P, d, m, L)


def _shelter(k, P, d, m, L):
    """The parts of a stop above the ground in its middle; benches and glass stand on the ground at their own place."""
    lift = lambda q: G(*q) - G(*m)
    with k.use("white"):
        k.prism(P, 2.95, 3.2, bottom=True)
    if k.lod == 2:
        return
    nrm = np.array([-d[1], d[0]])
    with k.use("metal"):
        for t in np.linspace(-L * 0.36, L * 0.36, 5):
            q = m + d * t
            k.beam((*(q + nrm * 0.25), min(0.0, lift(q)) - 0.3), (*(q - nrm * 0.1), 3.0), 0.14, caps=False)
    yaw = math.degrees(math.atan2(d[1], d[0]))
    for t in (-L * 0.2, L * 0.17):
        with k.at(*(m + d * t + nrm * 0.35), lift(m + d * t), yaw=yaw):
            with k.use("glass"):
                k.box(3.4, 0.06, 1.7, 0, 0, 0.45, bottom=True)
            with k.use("metal"):
                for x in (-1.7, 1.7):
                    k.box(0.08, 0.1, 2.3, x, 0, 0)
            with k.use("wood"):
                k.box(2.4, 0.42, 0.07, 0, -0.55, 0.43, bottom=True)
            with k.use("smooth"):
                for x in (-0.9, 0.9):
                    k.box(0.12, 0.36, 0.43, x, -0.55, 0)
    with k.use("screen"):
        with k.at(*(m + d * L * 0.3), lift(m + d * L * 0.3), yaw=yaw):
            k.box(0.08, 1.2, 1.7, 0, 0.2, 0.5, bottom=True)
    for t in (-L * 0.25, L * 0.1):
        q = m + d * t
        k.lamp(q[0], q[1], 2.8, 12)
        with k.use("lamp"):
            with k.at(*q, yaw=yaw):
                k.box(1.4, 0.12, 0.05, 0, 0, 2.9, bottom=True, top=False)


# ---- Post Palace ----------------------------------------------------------------------------------------------------------------------------------

def merlon(k, w=0.9, h=1.0):
    """Pier of the parapet with a pale rounded head."""
    with k.use("brick"):
        k.box(w, 0.6, h, 0, 0.3, top=False)
    with k.use("pale"):
        if k.lod == 0:
            k.box(w + 0.2, 0.8, 0.35, 0, 0.3, h, bottom=True)
            k.box(w * 0.6, 0.6, 0.3, 0, 0.3, h + 0.35)
        else:
            k.box(w + 0.2, 0.8, 0.6, 0, 0.3, h)


def palace_bay(k, w, n, corner):
    """Field between two brick piers with n windows in each storey; corner: field of a corner block (brick right up, squares, bow window)."""
    top = CORNICE + (2.6 if corner else 1.1)
    step = (w - 1.2) / n
    xs = [0.6 + step * (i + 0.5) for i in range(n)]
    rows = [BASE + 0.75 + STOREY * i for i in range(5)]
    zt = BASE + 5 * STOREY
    ww = min(1.35, step - 0.55)
    ops = [rect(x, z, ww, 2.05) for z in rows for x in xs]
    if k.lod == 2:
        with k.use("pale"):
            k.box(w, 0.5, zt - P0 + 2, w / 2, 0.25, P0 - 2, top=False)
        with k.use("brick"):
            k.box(w, 0.6, top - zt, w / 2, 0.25, zt)
        with k.use("pane"):
            quads(k, [[(x - ww / 2, -0.12, rows[0]), (x + ww / 2, -0.12, rows[0]), (x + ww / 2, -0.12, zt - 0.6), (x - ww / 2, -0.12, zt - 0.6)] for x in xs[:2]])
        return
    with k.use("stone"):
        panel(k, w, 5.7, [rect(x, P0 + 1.3, ww, 1.6) for x in xs], 0.3, z=P0 - 2, glass="pane")
    with k.use("pale"):
        panel(k, w, 5 * STOREY, ops, 0.28, z=BASE, glass="pane")
    ar = [arched(x, zt + 0.55, ww, 1.95, n=6) for x in xs]
    with k.use("brick"):
        panel(k, w, top - zt, ar, 0.28, z=zt, glass="pane")
        quads(k, [[(w, 0.45, CORNICE - 0.6), (0, 0.45, CORNICE - 0.6), (0, 0.45, top), (w, 0.45, top)], [(0, 0, top), (w, 0, top), (w, 0.45, top), (0, 0.45, top)]])          # the parapet from behind
        if corner:
            quads(k, [[(0, 0.45, CORNICE - 0.6), (0, 0, CORNICE - 0.6), (0, 0, top), (0, 0.45, top)], [(w, 0, CORNICE - 0.6), (w, 0.45, CORNICE - 0.6), (w, 0.45, top), (w, 0, top)]])
        for x in (0, w):                                              # half piers left and right
            k.box(0.55, 0.26, CORNICE - BASE + 0.3, x + (0.27 if x == 0 else -0.27), -0.12, BASE - 0.3, top=False)
    y = -0.03 if k.lod == 0 else -0.1
    if k.lod == 0:
        with k.use("grey"):                                           # dark spandrels below the windows
            quads(k, [[(x - ww / 2 - 0.12, y, z - 1.15), (x + ww / 2 + 0.12, y, z - 1.15), (x + ww / 2 + 0.12, y, z - 0.12), (x - ww / 2 - 0.12, y, z - 0.12)] for z in rows[1:] for x in xs])
        with k.use("pale"):
            for x in xs:
                for z in rows + [zt + 0.55]:
                    k.box(ww + 0.3, 0.16, 0.12, x, -0.08, z - 0.12, bottom=True)
        if corner:                                                    # brick between the windows above the third storey
            with k.use("brick"):
                g = B(0.5, rows[3] - 0.9, w - 0.5, zt).difference(shapely.union_all([o[0].buffer(0.22, join_style="mitre") for o in ops]))
                poly_face(k, g, y)
    with k.use("pale"):
        o = shapely.union_all([a[0].buffer(0.52, quad_segs=4).difference(a[0].buffer(0.16, quad_segs=4)) for a in ar]).intersection(B(0.6, zt + 0.3, w - 0.6, CORNICE - 0.5))
        poly_face(k, o.simplify(0.03 if k.lod == 0 else 0.1), y)
        if k.lod == 0:
            sq = []
            for x in (0.18, w - 0.18):                                # squares along the piers
                for i in range(6 if corner else 3):
                    z = CORNICE - 0.75 - 0.62 * i
                    sq.append([(x - 0.14, -0.27, z - 0.2), (x + 0.14, -0.27, z - 0.2), (x + 0.14, -0.27, z + 0.2), (x - 0.14, -0.27, z + 0.2)])
            m = int((w - 1.2) / 0.8)
            for i in range(m):                                        # row of half circles on the parapet
                x = 0.6 + (w - 1.2) * (i + 0.5) / m
                poly_face(k, Point(x, CORNICE + 0.85).buffer(0.32, quad_segs=3).intersection(B(x - 1, CORNICE, x + 1, CORNICE + 0.85)), y)
                if corner:
                    poly_face(k, arched(x, CORNICE + 1.05, 0.42, 1.0, n=5)[0], y)
            quads(k, sq)
            k.box(w, 0.36, 0.14, w / 2, -0.1, BASE - 0.1, bottom=True)
    if corner and n == 2 and k.lod < 2:                               # bow window over four storeys
        z0, z1 = rows[0] - 0.9, rows[4] + 2.5
        c = w / 2
        P = [(c - 1.7, 0), (c - 1.25, -0.75), (c + 1.25, -0.75), (c + 1.7, 0)]
        for a, b in zip(P, P[1:]):
            with k.along(a, b) as L:
                o = [rect(x, z, min(L - 0.3, 1.0), 2.05) for z in rows for x in ((L / 2,) if L < 1.5 else (L * 0.27, L * 0.73))]
                with k.use("grey"):
                    panel(k, L, z1 - z0, o, 0.12, z=z0, glass="pane")
                if k.lod == 0 and L > 1.5:
                    with k.use("pale"):
                        for z in rows[1:]:
                            for x in (L * 0.27, L * 0.73):
                                g = B(x - 0.5, z - 1.0, x + 0.5, z - 0.25)
                                poly_face(k, g.difference(g.buffer(-0.09, join_style="mitre")).union(Polygon([(x - 0.42, z - 0.62), (x, z - 0.93), (x + 0.42, z - 0.62), (x, z - 0.32)]).difference(Polygon([(x - 0.28, z - 0.62), (x, z - 0.83), (x + 0.28, z - 0.62), (x, z - 0.42)]))), -0.02)
        with k.use("pale"):
            k.prism(Polygon([(c - 1.9, 0), (c - 1.35, -0.95), (c + 1.35, -0.95), (c + 1.9, 0)]), z1, z1 + 0.35, bottom=True)
            k.flat(Polygon(P), z0, up=False)
    for x in (0,) if not corner else (0, w / 2):
        with k.at(x, 0, top):
            stamp(k, merlon, 0.75 if x else 0.95, 0.8)


def palace_wall(k, p0, p1, skip=0.0, gates=0):
    with k.along(p0, p1) as L0:
        L = L0 - skip
        with k.at(skip):
            c = 10.4
            n = max(1, round((L - 2 * c) / 6.3))
            w = (L - 2 * c) / n
            x = 0.0
            for ww, q, corner in [(2.9, 1, 1), (4.6, 2, 1), (2.9, 1, 1)] + [(w, 3, 0)] * n + [(2.9, 1, 1), (4.6, 2, 1), (2.9, 1, 1)]:
                with k.at(x, 0.0 if not corner else -0.25):
                    stamp(k, palace_bay, round(ww, 3), q, bool(corner))
                x += ww
            path = [(0, -0.25), (c, -0.25), (c, 0), (L - c, 0), (L - c, -0.25), (L, -0.25)]
            with k.use("brick"):
                sweep(k, [(0, CORNICE - 0.45), (0.18, CORNICE - 0.4), (0.3, CORNICE - 0.15), (0.5, CORNICE - 0.1), (0.52, CORNICE + 0.12), (0, CORNICE + 0.2)], path)
            if k.lod < 2:
                with k.use("pale"):
                    sweep(k, [(0, BASE + 4 * STOREY - 0.28), (0.14, BASE + 4 * STOREY - 0.24), (0.14, BASE + 4 * STOREY - 0.08), (0, BASE + 4 * STOREY)], [(0, -0.25), (c, -0.25)])
                    sweep(k, [(0, BASE + 5 * STOREY - 0.1), (0.14, BASE + 5 * STOREY - 0.05), (0.14, BASE + 5 * STOREY + 0.1), (0, BASE + 5 * STOREY + 0.16)], [(c, 0), (L - c, 0)])
                for i in range(gates):
                    x = L / 2 + (i - (gates - 1) / 2) * 19.0
                    g = arched(x, P0, 3.4, 3.7 if gates == 1 else 5.0, n=10)[0]
                    with k.use("gate"):
                        poly_face(k, g, -0.12, uv0=(x - 1.7, P0))
                    with k.use("stone"):
                        o = g.buffer(0.55, quad_segs=5).intersection(B(-99, P0 - 0.5, 199, 99))
                        plate2(k, o.difference(g).simplify(0.02), -0.3, 0)
                if gates:                                             # balcony over the entrance
                    with k.use("stone"):
                        k.box(11.5, 1.3, 3.4, L / 2, -0.65, BASE + 0.35, bottom=True)
                        for x in (-5, -1.7, 1.7, 5):
                            k.box(0.5, 1.1, 0.7, L / 2 + x, -0.55, BASE - 0.35, bottom=True)
                    with k.use("pane"):
                        quads(k, [[(L / 2 + x - 0.6, -1.33, BASE + 1.0), (L / 2 + x + 0.6, -1.33, BASE + 1.0), (L / 2 + x + 0.6, -1.33, BASE + 3.0), (L / 2 + x - 0.6, -1.33, BASE + 3.0)] for x in (-4.2, -1.4, 1.4, 4.2)])
                    rail(k, [(L / 2 - 5.7, -1.2, BASE + 3.75), (L / 2 + 5.7, -1.2, BASE + 3.75)], 1.0, 0.03, 1.0, 2, "black")


def palace_tower(k):
    """Round tower at the corner with a crown of battlements."""
    r, n = 3.85, (24, 14, 8)[k.lod]
    z1, z2, z3 = CORNICE + 2.4, CORNICE + 5.2, CORNICE + 6.2
    with k.use("pale"):
        k.lathe([(r, P0 - 2), (r, BASE + 3 * STOREY)], n)
        k.lathe([(r, CORNICE + 0.3), (r, z1)], n)
    with k.use("brick"):
        k.lathe([(r, BASE + 3 * STOREY), (r, CORNICE + 0.3)], n)
        k.lathe([(r, z1), (r, z2)], n)
    with k.use("stone"):
        k.lathe([(r, z2), (r + 0.25, z2 + 0.1), (r + 0.7, z3 - 0.1), (r + 0.75, z3 + 0.9), (r + 0.35, z3 + 0.9), (r + 0.35, z3), (0, z3)], n, crease=30)
        if k.lod < 2:
            k.lathe([(r, z1 - 0.2), (r + 0.18, z1 - 0.1), (r + 0.18, z1 + 0.08), (r, z1 + 0.15)], n, crease=30)
    if k.lod == 2:
        with k.use("pane"):
            for a in k.ring(6, r * 0.99):
                k.face([(-0.7, -0.1, z1 + 0.5), (0.7, -0.1, z1 + 0.5), (0.7, -0.1, z1 + 2.3), (-0.7, -0.1, z1 + 2.3)])
        return
    for a in k.ring(12, r, start=15):
        ar = arched(0, z1 + 0.55, 1.0, 1.75, n=6)[0]
        with k.use("pane"):
            poly_face(k, ar, -0.08, uv0=(-0.5, z1 + 0.55), aux=0.4)
        if k.lod == 0:
            with k.use("pale"):
                poly_face(k, ar.buffer(0.3, quad_segs=3).difference(ar.buffer(0.06)).intersection(B(-0.9, z1 + 0.3, 0.9, z2)), -0.06)
                k.box(0.3, 0.55, 0.8, 0.95, -0.25, z2 - 0.15, bottom=True)
    for a in k.ring(10, r + 0.55):
        with k.use("stone"):
            k.box(1.35, 0.55, 1.0, 0, 0, z3 + 0.85, top=k.lod > 0)
            if k.lod == 0:
                k.lathe([(0.55, z3 + 1.85), (0.5, z3 + 2.1), (0.3, z3 + 2.35), (0, z3 + 2.4)], 6, crease=60)
    for a in (-60, -20, 20, 60, 100):                                 # windows down the shaft, seen from the square and the street
        b = math.radians(a + 60)
        with k.at(r * math.cos(b), r * math.sin(b), yaw=a + 150):
            with k.use("pane"):
                for i in range(6):
                    z = BASE + 0.75 + STOREY * i
                    k.face([(-0.5, -0.07, z), (0.5, -0.07, z), (0.5, -0.07, z + 1.9), (-0.5, -0.07, z + 1.9)])
            if k.lod == 0:
                with k.use("grey"):
                    for i in range(6):
                        k.box(1.5, 0.25, 0.14, 0, 0, BASE + 0.6 + STOREY * i, bottom=True)
    with k.use("metal"):
        k.tube([(0, 0, z3), (0, 0, z3 + 9.5)], 0.07, 5)
    with k.nocollide():                                               # flag
        for m, z in (("red", 8.6), ("flagwhite", 8.1), ("flaggreen", 7.6)):
            with k.use(m):
                p = [(0.05, 0, z3 + z), (0.8, 0.14, z3 + z - 0.05), (1.6, -0.08, z3 + z - 0.12), (2.3, 0.1, z3 + z - 0.18)]
                for a, b in zip(p, p[1:]):
                    q = [a, b, (b[0], b[1], b[2] + 0.5), (a[0], a[1], a[2] + 0.5)]
                    k.face(q); k.face(q[::-1])


def palace(k):
    T, A, W, S, E = (36.6, -90.9), (-19.9, -105.4), (-17.5, -150.9), (34.6, -154.3), (39.7, -94.0)
    palace_wall(k, T, A, skip=2.9, gates=1)
    palace_wall(k, A, W)
    palace_wall(k, W, S, gates=2)
    palace_wall(k, S, (39.45, -98.3))
    with k.at(35.8, -94.85):
        palace_tower(k)
    out = Polygon([T, A, W, S, E]).buffer(0.32, join_style="mitre")
    for x, y in (A, W, S):                                            # solid corners
        g = out.intersection(B(x - 1.3, y - 1.3, x + 1.3, y + 1.3))
        with k.use("stone"):
            k.prism(g, P0 - 2, BASE, top=False)
        with k.use("brick"):
            k.prism(g, BASE, CORNICE + 3.0, top=False)
        with k.use("pale"):
            k.prism(g.buffer(0.1, join_style="mitre"), CORNICE + 3.0, CORNICE + 3.7, bottom=k.lod == 0)
    court = Polygon([(-2.7, -139.2), (-4.0, -117.0), (23.0, -111.2), (21.2, -141.0)])
    P = Polygon([T, A, W, S, E])
    ring = list(shapely.geometry.polygon.orient(court, -1).exterior.coords)
    for a, b in zip(ring, ring[1:]):
        with k.along(a, b) as L:
            with k.use("pale"):
                k.wall(L, CORNICE + 0.2 - P0, z=P0)
            if k.lod < 2:
                with k.use("pane"):
                    n = int(L / 2.4)
                    quads(k, [[(L * (i + 0.25) / n, -0.05, z), (L * (i + 0.8) / n, -0.05, z), (L * (i + 0.8) / n, -0.05, z + 1.9), (L * (i + 0.25) / n, -0.05, z + 1.9)] for i in range(n) for z in np.arange(BASE + 0.8 + 6.6, CORNICE - 2, 3.3)])
    with k.use("flat"):
        k.flat(P.buffer(-0.1).difference(court), CORNICE + 0.1)
    # parapets seen from behind, and the glazed storey set back on the roof
    I = P.buffer(-0.6, join_style="mitre")
    ring = list(shapely.geometry.polygon.orient(I, -1).exterior.coords)
    with k.use("brick"):
        for a, b in zip(ring, ring[1:]):
            with k.along(a, b) as L:
                k.wall(L, 1.0, z=CORNICE)
                if L > 25:
                    for x in (0, L - 10.4):
                        k.wall(10.4, 2.6, z=CORNICE, x=x)
    with k.use("white"):
        k.prism(P.buffer(-4.2).difference(court.buffer(2.0)), CORNICE + 2.5, CORNICE + 2.75)
    with k.use("pane"):
        k.prism(P.buffer(-4.6).difference(court.buffer(2.4)), CORNICE, CORNICE + 2.5, top=False)


def build(k):
    materials(k)
    roof(k)
    glass_front(k)
    relief_wall(k)
    with k.at(*CLOCK, G(*CLOCK)):
        clock(k)
    if k.lod < 2:
        for bed in ([(12.0, -27.0), (9.0, -25.3), (7.2, -27.1), (7.9, -35.8), (13.4, -32.1)], [(2.4, -32.6), (4.6, -31.6), (6.3, -38.4), (4.6, -39.6)]):
            with k.at(0, 0, G.level(bed)):
                planter(k, bed)
    for x, y, a in ((0.6, -30.6, 20), (-0.4, -34.0, 100), (-10.4, -45.0, 10), (-7.0, -42.6, 70), (-10.0, -40.6, 150), (14.8, -25.5, 60), (3.6, -28.4, -30)):
        with k.at(x, y, G(x, y), yaw=a):
            stamp(k, bench)
    for s in SHELTERS:
        shelter(k, s)
    palace(k)
    # light: the hall glows through its glass, the folds are lit from below, the palace front from its terrace
    for x in (-9, -3, 3, 9):
        k.lamp(x, YG + 2.0, 5.6, 30); k.flood(x, YG - 1.2, 6.6, 26)
    k.lamp(0, 4, 4.0, 26)
    for f in (0.1, 0.35, 0.6, 0.85):
        k.flood(36.6 + (-19.9 - 36.6) * f, -90.9 + (-105.4 + 90.9) * f + 7, P0 + 0.3, 150)
    k.flood(43, -87, P0 + 0.3, 160)
    k.lamp(-6.1, -33.0, 4.6, 6)


if __name__ == "__main__":
    write("szell_kalman_ter", build, also=("r2891166", "w532777781"), pads=[([(-15.5, -19.0), (15.5, -19.0), (15.5, -13.5), (-15.5, -13.5)], -0.02)],                 # before the doors of the hall
          info={"name": "Szell Kalman ter", "year": 1972, "architect": "Istvan Czegledi; Post Palace: Gyula Sandy"})
