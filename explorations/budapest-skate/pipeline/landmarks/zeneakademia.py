"""Liszt Academy of Music (Zeneakademia), Budapest (Floris Korb and Kalman Giergl, 1907), with the seated Liszt by Alajos Strobl over the entrance.

Looked up: outline from OpenStreetMap, middle part 25.8 m wide. Measured on photograph 01, which looks straight at the front: 33.9 pixels to a metre from that width. Main cornice 23.5 m, wings 20.8 m, columns 11.6 to 19.8 m,
balcony over the door 10.9 m, crown of the canopy 7.6 m, crest of the gable 27.5 m; axes of all windows and columns. The side towards Kiraly utca from photographs 05 and 06.
Guessed: the side towards Dohnanyi Erno utca (like the other one), the back wall, the courts.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_g7 as s  # noqa: E402
import shared_g9 as S  # noqa: E402
import shared_hidden  # noqa: E402
from shared_figures import sitter  # noqa: E402
from shared_lights import lit_windows  # noqa: E402
from kit import rect  # noqa: E402

E, N, FRONT, GROUND = 1837.88, 599.23, 229.7, 104.0
YM, YW = -22.15, -20.4                                                    # planes of the middle part and of the wings
M0, M1, AX = -15.4, 10.4, -2.5                                            # middle part and its axis
CORN, WING = 23.5, 20.8                                                   # top of the main cornice, of the wings
COLS = (-11.2, -8.0, -3.8, 3.9, 8.1, 11.3)                                # columns, from the axis
YARDS = [[(-21.8, -1.0), (-15.4, -1.0), (-15.4, 12.9), (-21.8, 12.9)], [(10.3, -1.4), (20.0, -1.4), (20.0, 11.2), (10.3, 11.2)]]


def materials(k):
    k.material("stone", "#bdb29c", pattern="ashlar", size=(1.6, 0.62), line=0.02, vary=0.09)
    k.material("rough", "#b3a78f", pattern="ashlar", size=(2.2, 0.62), line=0.045, vary=0.11)
    k.material("trim", "#c4baa5", vary=0.09)
    k.material("grey", "#85857f", pattern="ashlar", size=(1.5, 0.75), line=0.01, vary=0.09)    # base and portal of grey limestone
    k.material("figure", "#bda37c", vary=0.1)                             # yellowish giants
    k.material("glass", "#2d383d", rough=0.1, kind="window", pattern="panes", size=(0.55, 0.62), color2="#a9b2ae", line=0.045, lit=0.5)
    k.material("door", "#76837f", rough=0.5, vary=0.05)                   # grey-green ironwork of the doors
    k.material("red", "#6d3222", rough=0.45, vary=0.1)
    k.material("bronze", "#38473f", rough=0.55, metal=0.45, vary=0.16)
    k.material("plaque", "#3b3533", rough=0.35, vary=0.08)
    k.material("gold", "#bd9a52", rough=0.4, metal=0.7)
    k.material("canopy", "#bcc8c6", rough=0.2, vary=0.05)                  # milky wired glass
    k.material("crest", "#8d9ba0", rough=0.55, metal=0.25, pattern="scales", size=(0.32, 0.36), vary=0.08)
    k.material("iron", "#3b4543", rough=0.55, metal=0.4)
    k.material("roof", "#6c7578", rough=0.6, metal=0.25, pattern="seams", size=(0.6, 2.4), vary=0.08)
    k.material("plaster", "#b9b09e", vary=0.07)
    k.material("steps", "#8d8b84", pattern="ashlar", size=(1.8, 4.0), line=0.008, vary=0.08)
    k.material("lamp", "#ffe6b4", kind="light", lit=1.0)
    k.material("lace", "#3b4543", pattern="lattice", size=(0.5, 0.5), line=0.06)


def mould(k, path, z, h, d, closed=False, teeth=0.0):
    prof = [(0, -h), (d * 0.14, -h * 0.94), (d * 0.14, -h * 0.72), (d * 0.36, -h * 0.6), (d * 0.38, -h * 0.42), (d * 0.9, -h * 0.4), (d * 0.9, -h * 0.18), (d, -h * 0.05), (d, 0), (0, 0.03)]
    k.sweep(prof if k.lod == 0 else [(0, -h), (d * 0.35, -h * 0.5), (d, -h * 0.4), (d, 0), (0, 0.03)], path, closed=closed, z=z)
    if teeth and k.lod == 0:
        for a, b in zip(path[:-1], path[1:]):
            with k.along(a, b, z) as L:
                m = round(L / teeth)
                for i in range(m):
                    x = L * (i + 0.5) / m
                    s.ledge(k, x - 0.17, x + 0.17, -h * 0.6, h * 0.2, d * 0.44, y=-d * 0.36)


def glazed(k, shapes, y):
    with k.use("glass"):
        for p in shapes:
            s.plane(k, p, y)


def masks(k, spots, r=0.32):
    """Dark green bronze heads (photograph 09)."""
    if k.lod == 0:
        with k.use("bronze"), k.nocollide():
            for x, y, z in spots:
                k.blobs([(x, y, z, r * 0.62, r * 0.6, r * 0.8), (x, y + 0.02, z + r * 0.75, r * 0.8, r * 0.5, r * 0.5), (x, y - 0.02, z - r * 0.9, r * 0.45, r * 0.4, r * 0.55)], 0.13, tris=70)


# ---- wings -------------------------------------------------------------------------------------------------------------------------------

def bay_wall(k, L, xs, arches=True, top=True, w=2.25):
    """Wing: arched windows on the ground floor, one storey of plain windows in banded stone, two tall storeys between pilasters under flat arches."""
    if k.lod == 2:
        with k.use("rough"):
            s.plane(k, s.box(0, 0, L, 10.3))
        with k.use("stone"):
            s.plane(k, s.box(0, 10.3, L, WING))
        glazed(k, [s.box(x - w / 2, a, x + w / 2, b) for x in xs for a, b in ((1.9, 4.6), (6.4, 8.8), (10.8, 13.3), (14.7, 17.2))], -0.06)
        return
    seg = 8 if k.lod == 0 else 4
    with k.use("rough"):
        ops = [(s.headed(x, 1.95, w, 1.7, w / 2, seg), "window") for x in xs] + [rect(x, 6.35, w * 0.8, 2.6) for x in xs]
        s.wall(k, L, 9.7, ops, depth=0.4)
    with k.use("stone"):
        ops = [rect(x, z, w, 2.6) for x in xs for z in (10.75, 14.7)]
        s.wall(k, L, WING - 9.7 - 0.7, ops, depth=0.38, z=9.7)
    with k.use("grey"):
        s.ledge(k, 0, L, -1.0, 2.0, 0.14)
        if k.lod == 0:
            for x in xs:                                                  # low arched windows of the basement
                s.relief(k, s.headed(x, 0.0, 1.9, 0.75, 0.5, 5).difference(s.headed(x, 0.12, 1.4, 0.6, 0.35, 5)), 0.12, y=-0.14)
                with k.use("glass"):
                    s.plane(k, s.headed(x, 0.12, 1.4, 0.6, 0.35, 5), -0.17)
    with k.use("trim"):
        s.ledge(k, 0, L, 9.55, 0.5, 0.24)
        s.ledge(k, 0, L, 5.75, 0.16, 0.1, ends=False)
        for x in xs:
            if k.lod == 0:
                s.relief(k, s.headed(x, 1.95, w + 0.75, 1.7, w / 2 + 0.375, seg).difference(s.headed(x, 1.9, w, 1.75, w / 2, seg)), 0.13)
                for q in (-1, 1):
                    s.relief(k, s.circle(x + q * (w / 2 + 0.19), 3.55, 0.27, 8), 0.2)
                s.ledge(k, x - w * 0.4 - 0.15, x + w * 0.4 + 0.15, 6.2, 0.15, 0.16)
                s.ledge(k, x - w / 2, x + w / 2, 13.95, 0.35, 0.1)
                s.g8.dentils(k, [(x - w / 2, -0.0), (x + w / 2, -0.0)], step=0.28, z=13.75)
            s.ledge(k, x - w / 2 - 0.1, x + w / 2 + 0.1, 1.78, 0.17, 0.2)
        if top:
            step = xs[1] - xs[0] if len(xs) > 1 else 4.8
            edge = [xs[0] - step / 2 + step * i for i in range(len(xs) + 1)]
            for x in xs:                                                  # flat arches that carry the cornice
                n = 9 if k.lod == 0 else 5
                r = step / 2 - 0.15
                a = s.headed(x, 18.0, 2 * r, 0.3, 1.5, n)
                s.relief(k, a.difference(s.headed(x, 17.9, 2 * r - 0.8, 0.4, 1.12, n)), 0.32)
                if k.lod == 0:
                    s.relief(k, s.headed(x, 18.3, 1.9, 0.35, 0.3, 4), 0.14)
            for x in edge:                                                # pilasters that end in a console
                if 0.3 < x < L - 0.3:
                    s.relief(k, s.box(x - 0.62, 9.9, x + 0.62, 16.4), 0.22)
                    if k.lod == 0:
                        k.lathe([(0.0, 16.0), (0.3, 16.35), (0.34, 16.6), (0.26, 17.3), (0.34, 17.9), (0.42, 18.3)], 8, x, -0.22)
                        s.relief(k, s.circle(x, 20.6, 0.42, 9), 0.42)


def wing_top(k, path):
    with k.use("trim"):
        mould(k, path, WING, 0.75, 0.75, teeth=0.0)


def side(k, L):
    """Side front (photograph 06): corner bay, narrow risalit with a door and a small gable, long part with pairs of windows, risalit at the far end. x runs from the corner."""
    g0, g1 = 7.6, 12.6
    bay_wall(k, g0, [3.6], w=2.4) if k.lod < 2 else None
    if k.lod == 2:
        with k.use("rough"):
            s.plane(k, s.box(0, 0, L, 9.7))
        with k.use("stone"):
            s.plane(k, s.box(0, 9.7, L, WING))
        glazed(k, [s.box(x - 0.8, a, x + 0.8, b) for x in np.arange(3.6, L - 2, 2.9) for a, b in ((1.9, 4.6), (6.4, 8.8), (10.8, 13.3), (14.7, 17.2))], -0.06)
        return
    # risalit with the stair windows
    with k.at(0, -0.45):
        x = (g0 + g1) / 2
        with k.use("rough"):
            s.wall(k, g1 - g0, 9.7, [rect(x, 0.12, 1.7, 3.6, "door"), rect(x, 5.0, 1.2, 0.9), rect(x, 6.6, 1.35, 2.2)], depth=0.4, x=g0, door="red")
        with k.use("stone"):
            s.wall(k, g1 - g0, WING + 0.2 - 9.7, [rect(x, 10.2, 1.7, 3.2), rect(x, 14.3, 1.7, 4.4)], depth=0.35, x=g0, z=9.7)
            gable = Polygon([(g0, WING + 0.2), (g1, WING + 0.2), (g1 - 0.7, WING + 1.6), (x + 0.75, WING + 3.6), (x, WING + 4.0), (x - 0.75, WING + 3.6), (g0 + 0.7, WING + 1.6)])
            s.relief(k, gable, 0.01); s.plane(k, gable, 0.8, back=True)
            xy = np.array(shapely.geometry.polygon.orient(gable).exterior.coords)
            for (a, b), (c, d) in zip(xy[:-1], xy[1:]):
                if max(b, d) > WING + 0.3:
                    k.face([[a, 0, b], [a, 0.8, b], [c, 0.8, d], [c, 0, d]])
            for q, a in ((-1, g0), (1, g1)):
                p = [[a, 0, 0], [a, 0.45, 0], [a, 0.45, WING + 0.2], [a, 0, WING + 0.2]]
                k.face(p if q > 0 else p[::-1])
        glazed(k, [s.box(x + q - 0.26, WING + 0.7, x + q + 0.26, WING + 1.9) for q in (-0.4, 0.4)], -0.05)
        with k.use("trim"):
            s.ledge(k, x - 1.35, x + 1.35, 4.35, 0.3, 0.4); s.ledge(k, g0, g1, 9.55, 0.5, 0.24)
            if k.lod == 0:
                s.relief(k, s.box(x - 1.2, 0.12, x + 1.2, 4.35).difference(s.box(x - 0.85, 0.12, x + 0.85, 3.72)), 0.14)
                k.statue(1.3, "robe", x, 0.3, WING + 3.9, tris=260)
    # long part
    end = L - 7.0
    n = max(2, round((end - g1) / 5.4)) * 2
    w = (end - g1) / n
    xs = [g1 + w * (i + 0.5) + (0.18 if i % 2 == 0 else -0.18) for i in range(n)]
    seg = 6 if k.lod == 0 else 3
    with k.use("rough"):
        s.wall(k, end - g1, 9.7, [(s.headed(x, 2.3, 1.45, 1.6, 0.72, seg), "window") for x in xs] + [rect(x, 0.35, 1.3, 1.1) for x in xs] + [rect(x, 6.4, 1.35, 2.5) for x in xs], depth=0.32, x=g1)
    with k.use("stone"):
        s.wall(k, end - g1, WING - 9.7 - 0.7, [rect(x, 10.6, 1.5, 3.1) for x in xs] + [rect(x, 15.6, 1.4, 2.6) for x in xs], depth=0.32, x=g1, z=9.7)
    with k.use("trim"):
        s.ledge(k, g1, end, 9.55, 0.4, 0.2, ends=False); s.ledge(k, g1, end, 14.5, 0.35, 0.35, ends=False); s.ledge(k, g1, end, 2.05, 0.16, 0.14, ends=False)
        if k.lod == 0:
            for i in range(0, n + 1, 2):
                x = min(max(g1 + w * i, g1 + 0.35), end - 0.35)
                s.relief(k, s.box(x - 0.32, 10.0, x + 0.32, 14.5), 0.18)
    # far risalit
    with k.at(end, -0.3):
        bay_wall(k, L - end, [2.2, 4.8], w=1.6, top=False)
        with k.use("stone"):
            g = Polygon([(0.0, WING - 0.7), (7.0, WING - 0.7), (6.6, WING + 1.6), (4.3, WING + 3.4), (3.5, WING + 3.7), (2.7, WING + 3.4), (0.4, WING + 1.6)])
            s.plane(k, g, 0); s.plane(k, g, 0.8, back=True)
            xy = np.array(shapely.geometry.polygon.orient(g).exterior.coords)
            for (a, b), (c, d) in zip(xy[:-1], xy[1:]):
                if max(b, d) > WING:
                    k.face([[a, 0, b], [a, 0.8, b], [c, 0.8, d], [c, 0, d]])
            for q, a in ((-1, 0.0), (1, L - end)):
                p = [[a, 0, 0], [a, 0.3, 0], [a, 0.3, WING], [a, 0, WING]]
                k.face(p if q > 0 else p[::-1])
        glazed(k, [s.box(3.5 + q - 0.28, WING + 0.3, 3.5 + q + 0.28, WING + 1.7) for q in (-0.85, 0, 0.85)], -0.05)


# ---- middle part -------------------------------------------------------------------------------------------------------------------------

def giant_column(k, x, y):
    """Thick banded column with a low capital of dark leaves, 11.4 to 19.8 m."""
    with k.use("trim"):
        if k.lod == 2:
            return k.lathe([(0.75, 11.0), (0.66, 19.8)], 5, x, y)
        k.box(2.0, 1.9, 0.75, x, y, 10.9, bottom=True)
        prof = [(0.86, 11.65), (0.86, 11.85), (0.76, 12.0), (0.75, 14.5), (0.69, 18.75)]
        k.lathe(prof, 16 if k.lod == 0 else 9, x, y, crease=40)
        k.box(1.9, 1.8, 0.35, x, y, 19.45, bottom=True)
        if k.lod == 0:
            for z in np.arange(12.6, 18.6, 0.75):                         # joints of the drums
                k.lathe([(0.755, z), (0.775, z + 0.04), (0.755, z + 0.08)], 12, x, y)
    with k.use("bronze" if k.lod == 0 else "trim"):
        k.lathe([(0.7, 18.75), (0.78, 18.95), (0.74, 19.1), (0.95, 19.45)], 12 if k.lod == 0 else 8, x, y)
    if k.lod == 0:
        with k.use("bronze"):
            for i in range(10):
                u = 2 * math.pi * i / 10
                k.lathe([(0.0, 18.8), (0.14, 19.0), (0.12, 19.3), (0.0, 19.42)], 4, x + 0.86 * math.cos(u), y + 0.86 * math.sin(u))


def middle(k):
    W = M1 - M0
    c = AX - M0                                                           # axis in the frame of the wall
    cx = [c + q for q in COLS]
    if k.lod == 2:
        with k.along((M0, YM), (M1, YM)):
            with k.use("rough"):
                s.plane(k, s.box(0, 0, W, 10.3).difference(s.headed(c, 0, 5.6, 2.6, 2.2, 5)))
            with k.use("stone"):
                s.plane(k, s.box(0, 10.3, W, CORN))
            with k.use("grey"):
                s.plane(k, s.headed(c, 0, 5.6, 2.6, 2.2, 5), 0.5)
            glazed(k, [s.box(c + x - w / 2, a, c + x + w / 2, b) for x, w in ((-9.6, 1.3), (-5.9, 1.8), (0, 5.2), (6.0, 1.8), (9.7, 1.3)) for a, b in ((6.6, 9.1), (11.3, 14.0), (16.1, 18.5))], -0.06)
            for x in cx:
                giant_column(k, x, -0.75)
            with k.use("trim"):
                k.sweep([(0, -1.6), (1.6, -0.4), (1.6, 0), (0, 0.1)], [(0, 1.7), (0, 0), (W, 0), (W, 1.7)], z=CORN)
                s.plane(k, Polygon([(c - 5.2, CORN), (c + 5.2, CORN), (c + 4.4, CORN + 2.2), (c, CORN + 4.0), (c - 4.4, CORN + 2.2)]), -0.5)
        return
    seg = 14 if k.lod == 0 else 7
    with k.along((M0, YM), (M1, YM)):
        # ground floor and first floor
        door = s.headed(c, 0, 5.75, 2.75, 2.15, seg)
        with k.use("rough"):
            ops = [(s.box(c - 4.0, 0, c + 4.0, 6.35), "open"), rect(c - 6.0, 1.45, 1.35, 1.6), rect(c + 6.0, 1.45, 1.35, 1.6)]
            ops += [rect(c + q * 9.75, 0.0, 1.8, 3.0, "door") for q in (-1, 1)] + [rect(c + q * 9.75 + e, 5.15, 0.45, 1.05) for q in (-1, 1) for e in (-0.35, 0.35)]
            s.wall(k, W, 6.35, ops, depth=0.4)
            s.wall(k, W, 10.4 - 6.35, [rect(c + q * x, 6.6, w, 2.6) for q in (-1, 1) for x, w in ((9.75, 1.35), (6.0, 1.45))] + [rect(c, 7.3, 1.9, 2.1), rect(c - 2.4, 7.3, 1.0, 2.1), rect(c + 2.4, 7.3, 1.0, 2.1)], depth=0.4, z=6.35)
        # grey stone portal with its deep splayed arch
        with k.use("grey"):
            body = s.box(c - 4.0, 0, c + 4.0, 6.35)
            s.relief(k, body.difference(s.headed(c, -0.1, 6.9, 2.85, 2.75, seg)), 0.3)
            r = [(3.45, 2.75, -0.3), (3.45, 2.75, 0.1), (3.2, 2.5, 0.1), (3.2, 2.5, 0.5), (2.88, 2.15, 0.5), (2.88, 2.15, 2.0)] if k.lod == 0 else [(3.45, 2.75, -0.3), (2.88, 2.15, 0.5), (2.88, 2.15, 2.0)]
            t = np.linspace(math.pi, 0, seg + 1)
            rings = [[(c - a, y, 0.0)] + [(c + a * math.cos(u), y, 2.75 + b * math.sin(u)) for u in t] + [(c + a, y, 0.0)] for a, b, y in r]
            for A, B_ in zip(rings[:-1], rings[1:]):
                for i in range(len(A) - 1):
                    k.face([A[i], A[i + 1], B_[i + 1], B_[i]][::-1])
            s.ledge(k, 0, c - 4.0, -1.0, 2.05, 0.18); s.ledge(k, c + 4.0, W, -1.0, 2.05, 0.18)
            for q in (-1, 1):                                             # grey side doors with short pillars over them
                x = c + q * 9.75
                s.relief(k, s.box(x - 1.65, 0, x + 1.65, 4.55).difference(s.box(x - 0.9, 0, x + 0.9, 3.0)), 0.26)
                s.ledge(k, x - 1.8, x + 1.8, 4.35, 0.2, 0.42)
                for e in (-1.25, 1.25):
                    s.relief(k, s.box(x + e - 0.42, 4.55, x + e + 0.42, 6.5), 0.45)
                    if k.lod == 0:
                        for i in range(3):
                            s.relief(k, s.box(x + e - 0.27 + 0.2 * i, 4.9, x + e - 0.13 + 0.2 * i, 6.2), 0.06, y=-0.45)
        # doors: steps, frame with fanlight, glazed leaves (photograph 01)
        with k.use("steps"):
            for i in range(3):
                k.box(5.76, 1.5 - 0.32 * i + 0.3, 0.15 * (i + 1), c, 1.1 + 0.16 * i, 0, top=True)
        with k.at(0, 2.0):
            fan = s.headed(c, 3.2, 5.76, 0.0, 1.72, seg).intersection(s.box(0, 3.3, W, 9))
            panes = [s.box(c + x - w / 2, 1.35, c + x + w / 2, 3.0) for x, w in ((-2.2, 0.8), (-1.15, 0.55), (-0.4, 0.6), (0.4, 0.6), (1.15, 0.55), (2.2, 0.8))]
            lights_ = [fan.buffer(-0.14).intersection(s.box(c + a, 0, c + b, 9)) for a, b in ((-3, -1.35), (-1.2, 1.2), (1.35, 3))]
            whole = s.box(c - 2.88, 0.45, c + 2.88, 3.3).union(fan)
            hole = shapely.unary_union(panes + lights_)
            with k.use("door"):
                s.relief(k, whole.difference(hole), 0.12)
            glazed(k, panes + lights_, 0.02)
            with k.use("lamp"):
                if k.lod == 0:
                    k.sphere(0.2, c, -0.7, 4.1, 8)
            k.lamp(c, -0.8, 3.7, 16)
        # frieze with children and dark garlands
        with k.use("trim"):
            for q in (-1, 1):
                x0, x1 = sorted((c + q * 4.15, c + q * 7.95))
                s.relief(k, s.box(x0, 4.25, x1, 5.85), 0.1)
                s.ledge(k, x0, x1, 5.95, 0.3, 0.3)
                if k.lod == 0:
                    relief_people(k, x0 + 0.2, x1 - 0.2, 4.36, 1.3, 9)
        if k.lod == 0:
            with k.use("bronze"), k.nocollide():
                for q in (-1, 1):
                    x0, x1 = sorted((c + q * 4.2, c + q * 7.9))
                    m = 6
                    for i in range(m):
                        a, b = x0 + (x1 - x0) * i / m, x0 + (x1 - x0) * (i + 1) / m
                        za, zb = (3.95 - 0.12 * (i % 3 > 0)), (3.95 - 0.12 * ((i + 1) % 3 > 0))
                        k.beam((a, -0.12, za), (b, -0.12, zb), 0.22, 0.26)
                masks(k, [(c + q * x, -0.15, 3.9) for q in (-1, 1) for x in (4.3, 6.05, 7.8)], 0.3)
        # upper floors
        with k.use("stone"):
            ops = [rect(c + q * 9.75, 11.3, 1.35, 2.7) for q in (-1, 1)] + [rect(c + q * 9.75, 16.1, 1.35, 2.3) for q in (-1, 1)] + [rect(c + q * 5.95, z, 2.1, h) for q in (-1, 1) for z, h in ((11.3, 2.9), (15.9, 2.65))]
            ops += [rect(c, 15.9, 5.7, 2.65), rect(c - 2.3, 11.3, 1.1, 2.6), rect(c + 2.3, 11.3, 1.1, 2.6)]
            s.wall(k, W, CORN - 10.4 - 1.0, ops, depth=0.42, z=10.4)
        for x in cx:
            giant_column(k, x, -0.75)
        with k.use("trim"):
            for x0, x1 in ((0, c - 7.6), (c + 7.6, W)):                   # balconies of the side bays
                s.ledge(k, x0 + 0.5, x1 - 0.5, 9.95, 0.6, 1.05); s.ledge(k, x0 + 1.0, x1 - 1.0, 9.35, 0.6, 0.6)
            s.ledge(k, 0, W, 10.0, 0.45, 0.4)
            s.ledge(k, c - 5.1, c + 5.1, 10.15, 0.75, 1.65); s.ledge(k, c - 4.6, c + 4.6, 9.55, 0.6, 1.2)
            for q in (-1, 1):
                k.lathe([(0.48, 7.42), (0.48, 7.55), (0.4, 7.62), (0.38, 9.1), (0.52, 9.35), (0.52, 9.6)], 12 if k.lod == 0 else 7, c + q * 1.45, -0.55)
                k.box(1.75, 1.1, 1.0, c + q * 4.05, -0.5, 6.0, bottom=True)
            k.box(6.4, 1.1, 0.2, c, -0.55, 7.22, bottom=True)             # floor of the loggia, over the canopy
            # portrait aedicules of the side bays
            if k.lod == 0:
                for q in (-1, 1):
                    x = c + q * 9.75
                    s.relief(k, s.box(x - 1.25, 10.6, x + 1.25, 15.1).union(s.circle(x, 15.0, 0.75, 14)).difference(s.box(x - 0.68, 11.3, x + 0.68, 14.0)), 0.35)
                # aedicule behind Liszt
                s.relief(k, s.box(c - 1.65, 10.9, c + 1.65, 15.4).union(Polygon([(c - 1.3, 15.4), (c + 1.3, 15.4), (c + 0.5, 16.2), (c - 0.5, 16.2)])), 0.42)
                s.relief(k, s.box(c - 1.1, 11.6, c + 1.1, 15.0), 0.08, y=-0.42)
            k.box(2.3, 1.5, 0.95, c, -0.85, 10.9)
            k.box(1.7, 1.1, 0.35, c, -0.8, 11.85)
        if k.lod == 0:
            with k.use("bronze"), k.nocollide():
                with k.at(c, -0.62, 12.2, scale=2.05):                    # Liszt in his armchair (photograph 09)
                    f = S.Fig()
                    sitter(f, seat=0.44, robe=False, coat=True, cloak=True, hair=1.0, knees=((-0.20, 0.03), (0.20, 0.0)), feet=((-0.17, -0.60), (0.18, -0.46)), right=((-0.34, -0.10, 0.20), (-0.36, -0.40, 0.18)), left=((0.34, -0.10, 0.20), (0.36, -0.42, 0.16)), nod=6, wide=1.1)
                    f.draw(k, tris=1500)
                    k.box(0.98, 0.62, 0.42, 0, 0.12, 0)
                    for e in (-0.44, 0.44):
                        k.box(0.13, 0.66, 0.68, e, -0.05, 0)
                    k.box(0.98, 0.12, 1.02, 0, 0.36, 0)
                for q in (-1, 1):
                    for z in (12.2, 13.0, 13.8, 14.6):
                        k.box(0.2, 0.14, 0.55, c + q * 1.42, -0.48, z); k.box(0.17, 0.12, 0.45, c + q * 9.75 - 1.02, -0.4, z - 0.4); k.box(0.17, 0.12, 0.45, c + q * 9.75 + 1.02, -0.4, z - 0.4)
                    with k.at(0, -0.36):
                        s.relief(k, s.circle(c + q * 9.75, 15.0, 0.6, 14), 0.09)
                    k.blobs([(c + q * 9.75, -0.5, 15.0, 0.22, 0.12, 0.3)], 0.11, tris=60)
                    k.blobs([("cap", c + q * 9.75 - 0.6, -0.42, 15.35, c + q * 9.75, -0.45, 15.72, 0.13, 0.16), ("cap", c + q * 9.75 + 0.6, -0.42, 15.35, c + q * 9.75, -0.45, 15.72, 0.13, 0.16)], 0.1, tris=110)
                k.blobs([("cap", c - 1.5, -0.5, 15.5, c, -0.5, 16.2, 0.16, 0.24), ("cap", c + 1.5, -0.5, 15.5, c, -0.5, 16.2, 0.16, 0.24)], 0.1, tris=200)
            masks(k, [(c + q * x, -1.72, 10.95) for q in (-1, 1) for x in (1.75, 4.05, 4.75)] + [(c + q * 9.75 + e, -1.1, 10.75) for q in (-1, 1) for e in (-1.45, 1.45)], 0.42)
            with k.use("plaque"):
                for shp in s.g8.letters("LISZT", 0.42):
                    s.plane(k, shapely.affinity.translate(shp, c, 11.1), -1.61)
            with k.use("figure"), k.nocollide():                          # pairs of giants beside the loggia
                for q in (-1, 1):
                    for e in (-0.42, 0.42):
                        with k.at(c + q * 4.05 + e, -0.62, 7.0, yaw=-40 * e, scale=1.36):
                            giant(k, e * q < 0, 1 if e > 0 else -1)
        else:
            with k.use("bronze"):
                k.lathe([(0.8, 11.9), (0.7, 13.2), (0.25, 14.4), (0, 14.8)], 6, c, -0.8)
        # entablature, breaking forward over the columns
        path = [(0, 1.75), (0, -1.5), (c - 7.1, -1.5), (c - 7.1, -0.6), (c - 4.75, -0.6), (c - 4.75, -1.5), (c - 3.4, -1.5), (c - 3.4, -0.6)]
        path = path + [(2 * c - x, y) for x, y in path[::-1]]
        path[-1], path[-2] = (W, 1.75), (W, -1.5)
        with k.use("trim"):
            body = [(0, 0), (0, 0.55), (0.07, 0.6), (0.07, 1.1), (0.18, 1.18), (0.18, 1.3), (0.02, 1.36), (0.02, 2.2)]
            k.sweep(body if k.lod == 0 else [(0, 0), (0, 2.2)], path, z=19.8)
            mould(k, path, CORN, 1.6, 1.15, teeth=0.85)
            low = Polygon([(x, max(y, -1.5)) for x, y in path])
            k.flat(low, 19.8, up=False)
            k.flat(low, CORN)
        attic(k, c, W)
        crest(k, c, W)
        canopy(k, c)


def giant(k, robe, side):
    """One of the four figures that carry the balcony, 1.8 m high before scaling: an arm over the head, the other on the hip. robe: long skirt, otherwise a cloth round the hips."""
    f = S.Fig()
    f.group(0.05, crease=0.012)
    S.leg(f, (-0.10, 0.0, 0.95), (-0.12, -0.05 - 0.10 * (side > 0), 0.52), (-0.13, -0.02, 0.09), boot=False); S.leg(f, (0.10, 0.0, 0.95), (0.12, -0.05 - 0.10 * (side < 0), 0.52), (0.13, -0.02, 0.09), boot=False)
    S.torso(f, 0.95, lean=6, muscles=not robe, group=False)
    S.arm(f, (side * 0.20, -0.04, 1.41), (side * 0.36, -0.10, 1.66), (side * 0.12, -0.08, 1.92))
    S.arm(f, (-side * 0.20, -0.04, 1.41), (-side * 0.40, -0.06, 1.20), (-side * 0.20, -0.16, 1.04))
    S.head(f, 0, -0.12, 1.66, nod=22, beard=0.0 if robe else 0.6, hair=0.6)
    f.group(0.03, crease=0.012)
    f.cloth((0, -0.01, 1.05), (0, -0.02, 0.02 if robe else 0.62), 0.155, 0.23 if robe else 0.20, n=9, amp=0.14)
    f.draw(k, tris=620)


def relief_people(k, x0, x1, z, h, n):
    """Row of n flat people in relief between x0 and x1: dancing and making music, as cut-out shapes 7 cm thick on the wall plane (photograph 08). h: height of a grown person."""
    rng = np.random.default_rng(4)
    line = lambda w, *p: shapely.LineString(p).buffer(w / 2, quad_segs=1)
    for i in range(n):
        u = 0.86 if i % 3 == 1 else 1.0                                   # every third one a child
        x, m = x0 + (x1 - x0) * (i + 0.5) / n, 1 if i % 2 else -1
        a, b = rng.uniform(0.05, 0.17, 2)
        up = rng.choice([0.62, 0.8, 0.98])
        body = [shapely.Point(0.02, 0.93).buffer(0.068, quad_segs=2), line(0.17, (0, 0.56), (0.01, 0.78)), line(0.1, (0, 0.5), (-a, 0.27), (-a - 0.05, 0.03)), line(0.1, (0, 0.5), (b, 0.28), (b * 0.6, 0.03)),
                line(0.06, (0.05, 0.78), (0.17, 0.72), (0.23, up)), line(0.06, (-0.04, 0.78), (-0.15, 0.62), (-0.08 if i % 4 else -0.24, 0.6))]
        if i % 2:                                                         # skirt
            body.append(Polygon([(-0.09, 0.58), (0.09, 0.58), (0.19, 0.12), (-0.17, 0.12)]))
        g = shapely.unary_union(body).simplify(0.012)
        g = g if g.geom_type == "Polygon" else max(g.geoms, key=lambda q: q.area)
        s.relief(k, shapely.affinity.translate(shapely.affinity.scale(Polygon(g.exterior), m * h * u, h * u, origin=(0, 0)), x, z), 0.07, y=-0.1)


def canopy(k, c):
    """Fan of glass and iron over the door: a flat vault that leans outwards."""
    n = 12 if k.lod == 0 else 6
    t = np.linspace(math.pi * 0.93, math.pi * 0.07, n + 1)
    back = [(c + 4.0 * math.cos(u), -0.1, 5.2 + 2.0 * math.sin(u)) for u in t]
    front = [(c + 4.25 * math.cos(u), -2.35, 5.15 + 2.55 * math.sin(u)) for u in t]
    with k.nocollide():
        with k.use("canopy"):
            for i in range(n):
                q = [front[i], front[i + 1], back[i + 1], back[i]]
                k.face(q); k.face([[a, b, z - 0.05] for a, b, z in q[::-1]])
        with k.use("iron"):
            for i in range(n + 1):
                k.beam(back[i], front[i], 0.07, 0.16, caps=False)
            for i in range(n):
                k.beam(front[i], front[i + 1], 0.1, 0.24, caps=False)
                if k.lod == 0:
                    m0 = [(a + b) / 2 for a, b in zip(front[i], back[i])]
                    m1 = [(a + b) / 2 for a, b in zip(front[i + 1], back[i + 1])]
                    k.beam(m0, m1, 0.05, 0.08, caps=False)
            for q in (-1, 1):                                             # hanging lamps
                k.beam((c + q * 4.3, -0.2, 5.6), (c + q * 4.3, -1.9, 5.7), 0.16, 0.3)
                if k.lod == 0:
                    k.lathe([(0.12, 4.75), (0.2, 4.95), (0.05, 5.1), (0.05, 5.6)], 8, c + q * 4.3, -1.6)
    for q in (-1, 1):
        if k.lod == 0:
            with k.use("lamp"):
                k.sphere(0.25, c + q * 4.3, -1.6, 4.52, 10)
        k.lamp(c + q * 4.3, -1.7, 4.4, 12)


def crest(k, c, W):
    """Glazed crest of the roof beside the gable, 2.5 m high with a scalloped edge (photograph 01)."""
    for a, b in ((c - 8.2, c - 4.3), (c + 4.3, c + 8.2)):
        m = 7 if k.lod == 0 else 1
        top = []
        for i in range(m, 0, -1):
            x1, x0 = a + (b - a) * i / m, a + (b - a) * (i - 1) / m
            top += [(x1, 2.15), ((x0 + x1) / 2, 2.55), (x0, 2.15)] if k.lod == 0 else [(x1, 2.35), (x0, 2.35)]
        with k.use("crest"):
            s.relief(k, shapely.affinity.translate(Polygon([(a, 0), (b, 0), *top]).buffer(0), 0, CORN), 0.1, y=0.9)
            s.plane(k, s.box(a, CORN, b, CORN + 2.15), 0.95, back=True)


def attic(k, c, W):
    """Name plaque under a flat gable, two bronze figures with rings, lyres at the ends (photographs 01, 02, 07)."""
    z = CORN
    with k.use("trim"):
        t = np.linspace(math.pi * 0.86, math.pi * 0.14, 11 if k.lod == 0 else 6)
        big = Polygon([(c - 4.4, z), (c + 4.4, z)] + [(c + 4.75 * math.cos(u), z + 1.5 + 2.6 * math.sin(u)) for u in t[::-1]])
        s.relief(k, big, 0.02, y=-0.2); s.plane(k, big, 0.9, back=True)
        xy = np.array(shapely.geometry.polygon.orient(big).exterior.coords)
        for (a, b), (d, e) in zip(xy[:-1], xy[1:]):
            if max(b, e) > z + 0.1:
                k.face([[a, -0.2, b], [a, 0.9, b], [d, 0.9, e], [d, -0.2, e]])
        rim = big.difference(big.buffer(-0.42)).intersection(s.box(0, z + 2.0, W, z + 9))
        s.relief(k, rim, 0.55, y=-0.2)
        s.relief(k, s.box(c - 2.5, z - 1.55, c + 2.5, z + 0.6).union(s.headed(c, z + 0.5, 3.6, 0.1, 0.55, 6)), 0.4, y=-1.45)
        if k.lod == 0:
            k.blobs([(c, -0.7, z + 2.9, 0.75, 0.3, 0.95), (c, -0.75, z + 4.15, 0.34, 0.32, 0.42), (c - 0.7, -0.6, z + 3.5, 0.5, 0.22, 0.3), (c + 0.7, -0.6, z + 3.5, 0.5, 0.22, 0.3)], 0.13, tris=420)
        for q in (-1, 1):                                                 # blocks with cats' heads and lyres at the ends
            x = W / 2 + q * (W / 2 - 2.5)
            k.box(4.4, 1.5, 0.7, x, 0.1, z)
            for e in (-1.75, 1.75):
                k.box(0.75, 0.9, 1.3, x + e, 0.1, z + 0.7)
                if k.lod == 0:
                    k.blobs([(x + e, 0.05, z + 2.25, 0.3, 0.32, 0.38)], 0.13, tris=70)
            s.relief(k, s.headed(x, z + 0.7, 2.6, 0.4, 0.9, 6), 0.7, y=0.4); s.plane(k, s.headed(x, z + 0.7, 2.6, 0.4, 0.9, 6), 0.4, back=True)
    with k.use("plaque"):
        s.plane(k, s.box(c - 2.25, z - 1.35, c + 2.25, z + 0.5).union(s.headed(c, z + 0.4, 3.3, 0.1, 0.45, 6)), -1.87)
    if k.lod == 0:
        with k.use("gold"), k.nocollide():
            for text, h, dz in (("ORSZÁGOS", 0.27, 0.32), ("MAGYAR KIRÁLYI", 0.29, -0.25), ("ZENEAKADÉMIA", 0.335, -1.0)):
                for shp in s.g8.letters(text, h):
                    s.plane(k, shapely.affinity.translate(shp, c, z + dz), -1.9)
        with k.use("bronze"), k.nocollide():
            for q in (-1, 1):
                x = c + q * 3.75
                k.blobs([(x, -1.0, z + 2.55, 0.15, 0.17, 0.2), (x, -1.0, z + 1.9, 0.27, 0.2, 0.42), (x, -0.98, z + 1.2, 0.24, 0.2, 0.35), ("cap", x - 0.1, -1.0, z + 1.1, x - 0.13, -1.0, z + 0.05, 0.16, 0.11), ("cap", x + 0.1, -1.0, z + 1.1, x + 0.13, -1.0, z + 0.05, 0.16, 0.11),
                         ("cap", x - 0.25, -1.0, z + 2.2, x - 0.5, -1.0, z + 2.75, 0.09, 0.07), ("cap", x - 0.5, -1.0, z + 2.75, x - 0.42, -1.0, z + 3.2, 0.07, 0.06), ("cap", x + 0.25, -1.0, z + 2.2, x + 0.5, -1.0, z + 2.75, 0.09, 0.07), ("cap", x + 0.5, -1.0, z + 2.75, x + 0.42, -1.0, z + 3.2, 0.07, 0.06)], 0.08, tris=700)
                for e in (-0.42, 0.42):
                    s.relief(k, s.circle(x + e, z + 3.45, 0.3, 10).difference(s.circle(x + e, z + 3.45, 0.2, 10)), 0.08, y=-0.96)
                    s.plane(k, s.circle(x + e, z + 3.45, 0.3, 10).difference(s.circle(x + e, z + 3.45, 0.2, 10)), -0.96, back=True)
                xl = W / 2 + q * (W / 2 - 2.5)                            # lyre
                k.blobs([("cap", xl - 0.55, -0.45, z + 0.95, xl - 0.65, -0.45, z + 1.9, 0.14, 0.1), ("cap", xl + 0.55, -0.45, z + 0.95, xl + 0.65, -0.45, z + 1.9, 0.14, 0.1), ("cap", xl - 0.6, -0.45, z + 0.95, xl + 0.6, -0.45, z + 0.95, 0.2, 0.2), ("cap", xl - 0.9, -0.5, z + 0.75, xl + 0.9, -0.5, z + 0.75, 0.13, 0.13)], 0.1, tris=240)
                # garlands under the gable
                k.blobs([("cap", c + q * 0.9, -0.85, z + 1.9, c + q * 1.9, -0.85, z + 1.45, 0.16, 0.22), ("cap", c + q * 1.9, -0.85, z + 1.45, c + q * 2.9, -0.85, z + 0.85, 0.22, 0.2)], 0.11, tris=160)


# ---- whole -------------------------------------------------------------------------------------------------------------------------------

def roofs(k):
    hull = Polygon([(-32.9, YW), (27.95, YW), (33.8, 22.6), (-34.2, 22.0)]).difference(shapely.unary_union([Polygon(y) for y in YARDS]))
    with k.use("roof"):
        k.flat(hull.buffer(-0.05), WING - 0.05)
        # low hipped roofs over the wings and a mansard over the middle part
        for x0, x1 in ((-32.4, -15.6), (10.6, 27.4)):
            s.g8.mansard(k, (x0, YW + 0.5, x1, -2.0), (x0 + 4.5, YW + 6.5, x1 - 4.5, -6.5), WING, WING + 3.2, bulge=0.0, top=True)
        s.g8.mansard(k, (M0 + 0.6, YM + 2.0, M1 - 0.6, 14.0), (M0 + 2.6, YM + 4.0, M1 - 2.6, 12.0), WING, 25.9, bulge=0.6, top=True, rows=4)
    if k.lod < 2:
        with k.use("iron"):
            s.shape_row(k, M1 - M0 - 5.2, 25.9, [(-0.05, 0), (0.05, 0), (0.2, 0.35), (0.06, 0.4), (0, 0.75), (-0.06, 0.4), (-0.2, 0.35)], 0.55, t=0.05, y=YM + 4.1, x=M0 + 2.6) if k.lod == 0 else None
        with k.use("plaster"):
            for x, y in ((-25, -11), (-11, 16), (5, 17), (19, -10)):
                k.box(1.6, 0.8, 4.6, x, y, WING)


def build(k):
    materials(k)
    middle(k)
    with k.use("grey"):
        k.prism([(-32.9, YW), (27.95, YW), (33.8, 22.6), (-34.2, 22.0)], -1.0, 0.36, top=False)
    with k.along((-32.9, YW), (M0, YW)) as L:
        bay_wall(k, L, [L - 1.75 - 4.8 * i for i in (2, 1, 0)])
    with k.along((M1, YW), (27.95, YW)) as L:
        bay_wall(k, L, [1.75 + 4.8 * i for i in range(3)])
    for x in (M0, M1):                                                    # sides of the middle part
        with k.along((x, YW), (x, YM)) if x == M0 else k.along((x, YM), (x, YW)) as L:
            with k.use("rough"):
                s.plane(k, s.box(0, 0, L, 10.4))
            with k.use("stone"):
                s.plane(k, s.box(0, 10.4, L, CORN))
    with k.use("stone"):
        with k.along((M0, YW + 1.7), (M0, YW)) as L:
            s.plane(k, s.box(0, WING - 0.8, L, CORN))
        with k.along((M1, YW), (M1, YW + 1.7)) as L:
            s.plane(k, s.box(0, WING - 0.8, L, CORN))
        with k.along((M1, YM + 3.2), (M0, YM + 3.2)) as L:
            s.plane(k, s.box(0, WING - 0.8, L, CORN))
    R0, R1 = (27.95, YW), (33.8, 22.6)
    with k.along(R0, R1) as L:
        side(k, L)
    Q0, Q1 = (-34.2, 22.0), (-32.9, YW)
    with k.along(Q0, Q1) as L:                                            # the same front mirrored, so that its corner bay is at the square
        with k.at(L, 0):
            side_mirrored(k, L)
    with k.along(R1, Q0) as L, k.use("plaster"):
        s.plane(k, s.box(0, -0.5, L, WING))
        if k.lod < 2:
            glazed(k, [s.box(x - 0.6, z, x + 0.6, z + 2.0) for x in np.arange(3, L - 2, 4.4) for z in (6.5, 11, 15.5)], -0.03)
    wing_top(k, [Q0, Q1, (M0, YW)]); wing_top(k, [(M1, YW), R0, R1])
    for y in YARDS:
        for a, b in zip(y, y[1:] + y[:1]):
            with k.along(b, a) as L, k.use("plaster"):
                s.plane(k, s.box(0, 0, L, WING), 0)
                if k.lod < 2:
                    glazed(k, [s.box(x - 0.6, z, x + 0.6, z + 2.0) for x in np.arange(1.8, L - 1, 3.0) for z in (2.5, 7, 11.5, 16)], -0.03)
    roofs(k)
    # night: floodlights from the balconies and from the pavement
    for x in (-13.0, -8.4, -2.5, 3.4, 8.0):
        k.flood(x, YM - 1.6, 10.9, 12)
        k.flood(x, YM - 5.5, 0.6, 24)
    for x in (-28, -21, 16, 23):
        k.flood(x, YW - 4.5, 0.6, 22)
    for q in (-1, 1):
        k.flood(AX + q * 6, YM - 2.6, CORN + 0.6, 9)


def side_mirrored(k, L):
    """side() seen in a mirror: x runs backwards from the corner."""
    for q in k.mirrored("x"):
        if q < 0:
            side(k, L)


if __name__ == "__main__":
    s.export("zeneakademia", shared_hidden.seen_only(lit_windows(build)), rays=(48, 32, 24), e=E, n=N, front=FRONT, ground=GROUND, replaces=["r156392"],
             info={"name": "Zeneakadémia", "name_en": "Liszt Academy of Music", "year": 1907, "architect": "Korb Flóris, Giergl Kálmán"})
