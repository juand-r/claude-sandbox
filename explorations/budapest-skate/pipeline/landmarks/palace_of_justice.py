"""Palace of Justice (Alajos Hauszmann, 1893-1896), later Ethnographic Museum, seat of the Curia; opposite the Parliament.

    python landmarks/palace_of_justice.py                writes web/data/landmarks/palace_of_justice.bin and .json

Frame: origin in the middle of the building, -y = Kossuth ter (compass 268.4 degrees), z = 0 is 106.55 m above the sea.

Sources. Outline: OpenStreetMap r11766, 129.4 x 67.4 m. All heights come from photograph 10 with a solved camera, scaled by the length of the front (129 m): cornice of the
wings 26.0, attic 28.2, pavilion blocks 33.0, balls on them 38.2, gable 32.3, foot of the chariot 37.2, torch 43.7, cornice of the towers 42.5, balls of the towers 48.8 m
(about 5 per cent uncertain). Laser points agree: middle 31.6, high parts 34.3, top 37.9 m. The estimates in docs/landmarks.md (cornice 31.7, towers 61.7 m) are too high.
From the same photograph: the end pavilions are 12.3 m wide and 13 m deep, the portico stands 3.6 m in front of the towers; OpenStreetMap draws both simpler.
Guessed: back front, courtyards, plan of the roofs behind the towers (photograph 04 shows the great white hall roof).
"""
import math
import sys
from pathlib import Path

import shapely
from shapely.geometry import Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect, round_  # noqa: E402
from shared_lipotvaros import balusters, colonnette, corbels, gate_rim, hood, panel, plate2, poly_face, stamp, sweep, write  # noqa: E402

E, N, FRONT, GROUND = 621.07, 1107.69, 268.4, 106.55

LEDGE, FOOT, CAP, CORNICE, ATTIC = 10.9, 12.9, 23.2, 26.0, 28.2      # ledge over the base, foot and top of the columns, cornice, top of the attic
TI, TO, TY = 17.2, 24.6, -33.4                                        # tower: inner and outer edge, front
PX, PY = 12.3, -37.0                                                  # portico: half width, front
LY = -29.8                                                            # wall that links portico and towers
WY = -25.8                                                            # wings: line of the columns
VX, VY, VD = 52.4, -27.2, -14.2                                       # end pavilion: inner edge, front, back
BACK = [(58.2, 27.2), (42.7, 27.2), (42.7, 26.4), (22.8, 26.4), (22.8, 33.5), (-22.8, 33.5), (-22.8, 27.2), (-64.6, 27.2)]
COURTS = [B(25.9, -7.8, 41.2, 8.6), B(-35.6, -7.6, -21.1, 9.0)]


def materials(k):
    m = k.material
    m("wall", "#bab3a3", 0.9, pattern="bands", size=(1.6, 0.62), color2="#928a79", vary=0.09, line=0.03)
    m("plain", "#bdb7a8", 0.9, pattern="ashlar", size=(1.5, 0.7), color2="#9d9686", vary=0.08, line=0.01)
    m("base", "#a9a191", 0.94, pattern="rustic", size=(1.7, 0.62), color2="#7f7869", vary=0.12, line=0.05)
    m("trim", "#c3bdae", 0.88, vary=0.07)
    m("shade", "#45413a", 0.95)
    m("column", "#bdb5a3", 0.85, vary=0.09)
    m("statue", "#c0bbb0", 0.85, vary=0.12)
    m("glass", "#252c32", 0.1, pattern="panes", size=(0.62, 0.9), color2="#4b3a2c", line=0.06, kind="window", lit=0.28)
    m("door", "#4a3324", 0.55, pattern="planks", size=(0.4, 1.2), color2="#2a1b10", vary=0.08, line=0.03)
    m("roof", "#8f9aa4", 0.5, 0.35, pattern="seams", size=(0.7, 3.0), color2="#77828c", vary=0.08, line=0.03)
    m("hall", "#c3c8cc", 0.5, 0.2, pattern="seams", size=(1.0, 4.0), color2="#aab1b6", vary=0.06, line=0.03)
    m("copper", "#4c5b4e", 0.6, 0.3, pattern="seams", size=(0.6, 3.0), color2="#3c4a40", vary=0.12, line=0.04)
    m("patina", "#5c9480", 0.6, 0.35, vary=0.16)
    m("gold", "#d6aa46", 0.3, 0.9)
    m("step", "#b5afa2", 0.9, pattern="ashlar", size=(1.6, 0.6), color2="#918b7e", vary=0.1, line=0.01)
    m("iron", "#22262a", 0.5, 0.5)
    m("grille", "#262a2e", 0.5, 0.5, pattern="lattice", size=(0.2, 0.6), line=0.03)
    m("paving", "#a19c91", 0.9, pattern="paving", size=(0.6, 0.6), color2="#837e74", vary=0.1, line=0.01)
    m("lamp", "#ffe2b0", 0.4, kind="light", lit=0.9)


# ---- one axis -----------------------------------------------------------------------------------------------------------------------------

def base_bay(k, W, w=1.5, door=False):
    """Rusticated ground floor: cellar window, ground floor window with wedge stones."""
    ops = [rect(0, 1.6, min(w, 1.3), 1.6), rect(0, 5.2, w, 3.0)] if not door else [arched(0, 0, 2.6, 5.2, "door", n=8)]
    with k.use("base"):
        panel(k, W, LEDGE - 0.6, ops, 0.4, x=-W / 2)
        if k.lod == 0 and not door:
            for i in (-1, 0, 1):
                k.box(0.4, 0.14, 0.75, i * 0.52, -0.07, 8.15 - abs(i) * 0.08, bottom=True)
    if k.lod == 0 and not door:
        with k.use("trim"):
            k.box(w + 0.5, 0.25, 0.22, 0, -0.12, 4.98, bottom=True)


def upper_bay(k, W, wall="plain", keystone=True, frame=True):
    """Main floor with a round-arched window, small window above; foot of the wall at LEDGE."""
    low, up = arched(0, FOOT, 1.75, 4.6, n=8), rect(0, 20.1, 1.45, 2.5)
    with k.use(wall):
        panel(k, W, CAP - LEDGE + 0.3, [low, up], 0.4, x=-W / 2, z=LEDGE)
    if frame:
        hood(k, low, 0.26, 0.1, "trim", foot=16.0)
        hood(k, up, 0.18, 0.08, "trim")
    if k.lod == 0:
        with k.use("trim"):
            k.box(2.3, 0.3, 0.2, 0, -0.15, FOOT - 0.22, bottom=True); k.box(2.0, 0.25, 0.18, 0, -0.12, 19.9, bottom=True)
            if keystone:
                k.box(0.34, 0.3, 0.7, 0, -0.15, 17.25, bottom=True)


def ionic(k, h, r=0.62, n=11):
    """Column of the wings: smooth shaft, rolled capital."""
    if k.lod == 2:
        return k.prism([(r * math.cos(a), r * math.sin(a)) for a in (i * math.pi / 2 for i in range(4))], 0, h, top=False)
    if k.lod == 1:
        k.lathe([(r, 0), (r * 0.86, h - 0.55)], 10); k.box(2.7 * r, 2.2 * r, 0.55, 0, 0, h - 0.55, bottom=True)
        return
    k.box(2.75 * r, 2.75 * r, 0.25, bottom=True)
    k.lathe([(1.36 * r, 0.25), (1.36 * r, 0.42), (1.15 * r, 0.55), (1.2 * r, 0.68), (r, 0.8), (0.97 * r, h * 0.45), (0.85 * r, h - 0.62), (1.05 * r, h - 0.45)], n, crease=40)
    k.box(2.5 * r, 2.2 * r, 0.42, 0, 0, h - 0.42, bottom=True)
    for s in (-1, 1):
        with k.at(s * 1.12 * r, 1.08 * r, h - 0.42, pitch=90):
            k.lathe([(0, 0), (0.42 * r, 0), (0.42 * r, 2.16 * r), (0, 2.16 * r)], 8, crease=30)


def corinthian(k, h, r=0.76, n=14):
    """Column of the portico with a leaf capital."""
    if k.lod == 2:
        return k.prism([(r * math.cos(a), r * math.sin(a)) for a in (i * math.pi / 2.5 for i in range(5))], 0, h, top=False)
    c = 1.75
    if k.lod == 1:
        k.lathe([(r, 0), (r * 0.86, h - c), (1.25 * r, h - 0.25)], 12); k.box(2.8 * r, 2.8 * r, 0.25, 0, 0, h - 0.25, bottom=True)
        return
    k.box(2.8 * r, 2.8 * r, 0.3, bottom=True)
    k.lathe([(1.38 * r, 0.3), (1.38 * r, 0.5), (1.16 * r, 0.66), (1.2 * r, 0.8), (r, 0.95), (0.98 * r, h * 0.45), (0.86 * r, h - c - 0.12), (0.97 * r, h - c - 0.06), (0.88 * r, h - c), (0.9 * r, h - 0.9), (1.12 * r, h - 0.25)], n, crease=40)
    for row, (z, a, hh) in enumerate(((h - c, 0.86, 0.7), (h - c + 0.45, 0.88, 0.8))):   # leaves
        for i in range(8):
            with k.at(yaw=45 * i + 22.5 * row), k.at(0, -a * r, z):
                k.mesh([(-0.24 * r, 0, 0), (0.24 * r, 0, 0), (0.26 * r, -0.12, hh * 0.75), (-0.26 * r, -0.12, hh * 0.75), (0, -0.38, hh)], [[0, 1, 2], [0, 2, 3], [3, 2, 4]])
                k.mesh([(-0.24 * r, 0, 0), (0.24 * r, 0, 0), (0.26 * r, -0.10, hh * 0.75), (-0.26 * r, -0.10, hh * 0.75), (0, -0.36, hh)], [[2, 1, 0], [3, 2, 0], [4, 2, 3]])
    for i in range(4):
        with k.at(yaw=90 * i + 45), k.at(0, -1.45 * r, h - 0.62):
            k.box(0.24, 0.3, 0.38, bottom=True)
    k.box(2.75 * r, 2.75 * r, 0.24, 0, 0, h - 0.24, bottom=True)


ENTAB = [(0, 0), (0, 0.75), (0.12, 0.8), (0.12, 0.95), (0, 1.0), (0, 1.75), (0.2, 1.95), (0.2, 2.1), (0.75, 2.3), (0.75, 2.5), (1.05, 2.8), (0, 2.95)]


def entablature(k, path, z=CAP, closed=False, mat="trim", s=1.0):
    p = ENTAB if k.lod == 0 else [(0, 0), (0, 1.8), (0.95, 2.3), (1.05, 2.8), (0, 2.95)]
    with k.use(mat):
        sweep(k, [(a * s, b * s) for a, b in p], path, closed, z)
        if k.lod == 0:
            P = list(path) + ([path[0]] if closed else [])
            for a, b in zip(P[:-1], P[1:]):
                with k.along(a, b) as L, k.at(L / 2):
                    corbels(k, L - 0.2, z + 1.98 * s, 0.3 * s, 0.34, 0.55 * s, 1.0)


def ledge(k, path, z=LEDGE, closed=False):
    with k.use("trim"):
        sweep(k, [(0, -0.6), (0.25, -0.42), (0.25, -0.3), (0.42, -0.2), (0.42, 0.0), (0, 0.08)], path, closed, z)


def figure(k, h=3.3, pose="robe", tris=220):
    """Statue on the attic with its block."""
    with k.use("statue"):
        k.box(1.05, 1.05, 0.75, bottom=True)
        if k.lod == 2:
            k.box(0.7, 0.6, h, 0, 0, 0.75)
        else:
            k.statue(h, pose, 0, 0, 0.75, tris=tris if k.lod == 0 else 60)


def globe(k, h=5.2):
    """Stone globe on a stepped post, corner of a pavilion."""
    with k.use("trim"):
        k.box(1.7, 1.7, h * 0.36); k.box(1.25, 1.25, h * 0.18, 0, 0, h * 0.36)
        k.lathe([(0.55, h * 0.54), (0.3, h * 0.66), (0.5, h * 0.72), (0.68, h * 0.84), (0.5, h * 0.95), (0, h)], 9 if k.lod == 0 else 6, crease=50)


# ---- parts of the front -------------------------------------------------------------------------------------------------------------------

def wing(k):
    """Seven axes with six columns between tower and pavilion, half x > 0."""
    x0, x1, n, d = TO, VX, 7, 1.35
    W = (x1 - x0) / n
    for i in range(n):
        with k.at(x0 + (i + 0.5) * W, WY):
            stamp(k, base_bay, round(W, 3))
            with k.at(0, d):
                stamp(k, upper_bay, round(W, 3))
    with k.use("column"):
        for i in range(1, n):
            with k.at(x0 + i * W, WY + 0.55, FOOT - 0.2):
                stamp(k, ionic, CAP - FOOT + 0.2)
    with k.use("trim"):
        for i in range(0, n):                                        # pedestals and pierced parapet
            with k.at(x0 + (i + 0.5) * W, WY + 0.25, LEDGE):
                k.box(W - 1.5, 0.3, 1.45)
                if k.lod == 0:
                    with k.use("shade"):
                        for j in range(5):
                            poly_face(k, rect((j - 2) * 0.42, 0.55, 0.24, 0.55)[0], -0.17)
            if i:
                k.box(1.75, 1.5, FOOT - 0.2 - LEDGE, x0 + i * W, WY + 0.55, LEDGE)
        for x in (x0 + 0.45, x1 - 0.45):
            k.box(0.9, 1.1, CAP - LEDGE, x, WY + 0.8, LEDGE)
        k.face([(x0, WY, LEDGE), (x1, WY, LEDGE), (x1, WY + d, LEDGE), (x0, WY + d, LEDGE)])
        k.face([(x0, WY + d, CAP), (x1, WY + d, CAP), (x1, WY, CAP), (x0, WY, CAP)])
    for i in range(1, n):
        with k.at(x0 + i * W, WY + 0.4, ATTIC):
            stamp(k, figure, 3.4, ("robe", "standing", "raised")[i % 3])
    for i in range(4):
        k.flood(x0 + 3.5 + i * 7, WY - 0.2, LEDGE + 0.5, 22, (0, 1))


def pavilion(k):
    """End block with two columns, a window axis with bulging posts, globes on its corners. Local frame: front at y = 0, x from -W/2 to W/2."""
    W, D = 64.7 - VX, VD - VY
    for side, L in ((0, W), (1, D)):
        with k.at(W / 2, D / 2 if side else 0) if side else k.at():
            with k.at(yaw=90 if side else 0):
                stamp(k, base_bay, round(L, 2), 1.9)
                low, up = arched(0, FOOT + 0.1, 2.3, 5.2, n=10), rect(0, 20.0, 2.6, 2.7)
                with k.use("wall"):
                    panel(k, L, CAP - LEDGE + 0.3, [low, up], 0.45, x=-L / 2, z=LEDGE)
                hood(k, low, 0.32, 0.14, "trim", foot=17.0); hood(k, up, 0.25, 0.12, "trim")
                if k.lod == 0:
                    with k.use("trim"):
                        for s in (-1, 1):
                            sweep(k, [(0, 0), (0.3, 0.25), (0.34, 0.9), (0.12, 1.5), (0.1, 2.1), (0.25, 2.5), (0, 2.7)], [(s * 0.45 - 0.2, 0.05), (s * 0.45 + 0.2, 0.05)], False, 20.0)
                            colonnette(k, s * 1.75, -0.25, LEDGE + 1.8, 5.6, 0.2, 7)
                        k.box(4.3, 0.55, 0.4, 0, -0.27, 18.35, bottom=True); k.box(4.6, 0.5, 1.7, 0, -0.25, LEDGE)
                        k.box(0.5, 0.4, 0.8, 0, -0.2, 17.6, bottom=True)
                    with k.use("plain"):
                        for s in (-1, 1):
                            k.box(1.25, 0.35, CAP - LEDGE - 0.4, s * (3.3 if not side else 4.0), -0.17, LEDGE)
                    with k.use("trim"):
                        for s in (-1, 1):
                            k.box(1.6, 0.5, 0.55, s * (3.3 if not side else 4.0), -0.25, CAP - 0.9, bottom=True)
    with k.use("column"):
        for x in (-3.4, 3.4):
            with k.at(x, -1.15, FOOT - 0.2):
                stamp(k, ionic, CAP - FOOT + 0.2, 0.7, 12)
    with k.use("trim"):
        for x in (-3.4, 3.4):
            if k.lod == 2:
                k.box(2.1, 2.1, FOOT - 0.2, x, -0.95)
            else:                                                     # photo 09: rough foot, smooth ashlar above it, a disc below the ledge
                with k.use("base"):
                    k.box(2.5, 2.4, 4.1, x, -0.95, -1.2)
                k.box(2.6, 2.5, 0.22, x, -0.95, 2.9, bottom=True)
                with k.use("plain"):
                    k.box(2.1, 2.1, LEDGE - 3.1, x, -0.95, 3.1)
                if k.lod == 0:
                    ring = shapely.Point(x, LEDGE - 1.35).buffer(0.62, quad_segs=5)
                    with k.at(0, -2.0):
                        plate2(k, ring.difference(shapely.Point(x, LEDGE - 1.35).buffer(0.46, quad_segs=5)), -0.12, 0); k.blobs([(x, -0.02, LEDGE - 1.35, 0.4, 0.14, 0.4)], 0.12, tris=40)
                k.box(1.95, 1.95, FOOT - 0.2 - LEDGE, x, -1.0, LEDGE); k.box(2.4, 2.3, 0.35, x, -1.0, LEDGE - 0.1, bottom=True)
            k.box(1.7, 1.7, 2.9, x, -0.9, CAP, bottom=True); k.box(2.5, 2.4, 0.4, x, -1.0, CORNICE - 0.35, bottom=True)
            k.box(1.6, 1.6, ATTIC - CORNICE, x, -0.9, CORNICE)
    for x in (-3.4, 3.4):
        with k.at(x, -0.9, ATTIC):
            stamp(k, figure, 3.6, "robe" if x < 0 else "standing", 300)
    # upper block
    b = B(-W / 2 + 0.7, 0.7, W / 2 - 0.7, D - 0.7)
    with k.use("trim"):
        k.prism(B(-W / 2 + 0.25, 0.25, W / 2 - 0.25, D - 0.2), CORNICE, 28.6)
    with k.use("plain"):
        k.prism(b, 28.6, 32.4, top=False)
    with k.use("trim"):
        sweep(k, [(0, 0), (0.12, 0.1), (0.2, 0.3), (0.75, 0.55), (0.75, 0.75), (0.9, 0.95), (0, 1.05)] if k.lod == 0 else [(0, 0), (0.9, 0.9), (0, 1.05)], list(b.exterior.coords)[:-1], True, 32.0)
        inner = b.buffer(-0.2, join_style="mitre")
        sweep(k, [(0, 0), (0, 1.35), (0.12, 1.4), (0.12, 1.6), (-0.6, 1.6), (-0.6, 0)], list(inner.exterior.coords)[:-1], True, 33.0)
        if k.lod == 0:
            for L in k.sides(b, 28.6):
                with k.at(L / 2):
                    for s in (-1, 1):
                        k.box(0.95, 0.3, 3.4, s * (L / 2 - 1.3), -0.15); k.box(1.2, 0.45, 0.4, s * (L / 2 - 1.3), -0.22, 3.1, bottom=True)
                    plate2(k, B(-2.4, 0.5, 2.4, 2.9).difference(B(-2.0, 0.85, 2.0, 2.55)), -0.14, 0)
                    k.blobs([(0, -0.15, 3.05, 0.5, 0.18, 0.35), (-0.8, -0.12, 2.95, 0.5, 0.12, 0.2), (0.8, -0.12, 2.95, 0.5, 0.12, 0.2)], 0.13, tris=44)
    with k.use("roof"):
        k.hip_roof(inner.buffer(-0.7), 1.5, 33.1)
    for sx in (-1, 1):
        for y in (1.5, D - 1.5):
            with k.at(sx * (W / 2 - 1.5), y, 33.4):
                stamp(k, globe)
    if k.lod < 2:
        with k.use("iron"):
            k.box(0.05, 0.05, 4, W / 2 - 1.5, 1.5, 38.5)


def tower(k):
    """One of the two towers, 7.4 m square; local frame: axis in the middle, front at y = -3.7."""
    a, b, c = 3.7, 3.25, 2.95
    for i in range(4):
        with k.at(yaw=90 * i), k.at(0, -a):
            if i != 2:
                stamp(k, base_bay, 2 * a, 1.6)
                low, up = arched(0, FOOT + 0.3, 1.7, 4.4, n=8), rect(0, 19.8, 1.6, 2.6)
                with k.use("wall"):
                    panel(k, 2 * a, 25.4 - LEDGE, [low, up], 0.4, x=-a, z=LEDGE)
                if k.lod == 0 and i in (0, 1, 3):
                    with k.use("trim"):
                        for j in (-3, -1.5, 0, 1.5, 3):              # rays of wedge stones over the arch
                            with k.at(0, 0, FOOT + 0.3 + 4.4 - 0.85), k.at(math.sin(j * 0.42) * 1.35, -0.06, math.cos(j * 0.42) * 1.35):
                                k.box(0.3, 0.14, 0.55, bottom=True)
                        for s in (-1, 1):
                            k.box(0.4, 0.3, 3.0, s * 1.2, -0.15, 19.6, bottom=True)
                        k.box(3.2, 0.55, 0.3, 0, -0.27, 22.65, bottom=True); k.box(2.8, 0.4, 0.25, 0, -0.2, 19.4, bottom=True)
                        plate2(k, round_(0, 24.15, 0.72, n=12)[0].difference(round_(0, 24.15, 0.45, n=12)[0]), -0.2, 0)
                        for s in (-1, 1):
                            k.blobs([(s * 2.55, -0.2, 24.6, 0.4, 0.3, 0.5), (s * 2.55, -0.15, 23.7, 0.3, 0.2, 0.6), (s * 1.6, -0.12, 25.0, 0.6, 0.18, 0.2)], 0.14, tris=44)
            if k.lod == 0:
                with k.use("trim"):
                    k.blobs([(x, -0.15, 26.05 + 0.1 * math.cos(3 * x), 0.3, 0.26, 0.24) for x in (-3.3, -2.5, -1.7, -0.9, -0.1, 0.7, 1.5, 2.3, 3.1)], 0.17, tris=90)
    P = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]
    with k.use("trim"):
        sweep(k, [(0, 0), (0.3, 0.2), (0.35, 0.8), (0.1, 1.05), (-0.45, 1.1)], P(a), True, 25.4)
    with k.use("plain"):
        k.prism(B(-b, -b, b, b), 26.4, 30.4, top=False)
    with k.use("trim"):
        sweep(k, [(0, 0), (0.55, 0.4), (0.7, 0.6), (0.7, 0.85), (-0.4, 0.95)], P(b), True, 30.0)
        if k.lod == 0:
            for i in range(4):
                with k.at(yaw=90 * i), k.at(0, -b):
                    plate2(k, B(-1.5, 27.0, 1.5, 29.3).difference(B(-1.2, 27.3, 1.2, 29.0)), -0.12, 0)
                    for s in (-1, 1):
                        k.box(0.4, 0.5, 1.4, s * 1.9, -0.25, 28.6, bottom=True)
    # open shaft
    win, moon = rect(0, 31.4, 1.7, 4.3), arched(0, 38.2, 2.7, 1.55, n=10)
    H0, H1 = 30.9, 41.2
    for i in range(4):
        with k.at(yaw=90 * i), k.at(0, -c):
            wallp = B(-c, H0, c, H1)
            with k.use("wall" if k.lod < 2 else "plain"):
                if k.lod < 2:
                    plate2(k, wallp.difference(win[0]).difference(moon[0]), 0, 0.7, back=True)
                else:
                    poly_face(k, wallp, 0)
            if k.lod == 2:
                with k.use("shade"):
                    poly_face(k, win[0], -0.1); poly_face(k, moon[0], -0.1)
            if k.lod == 0:
                with k.use("trim"):
                    for s in (-1, 1):
                        k.box(0.42, 0.45, 5.0, s * 1.3, -0.22, 31.0); k.box(0.6, 0.6, 0.3, s * 1.3, -0.3, 35.9, bottom=True)
                    k.box(3.6, 0.7, 0.35, 0, -0.35, 36.2, bottom=True)
                    plate2(k, Polygon([(-1.8, 36.55), (1.8, 36.55), (0, 37.75)]), -0.6, 0)
                    k.box(2 * c + 0.2, 0.12, 0.25, 0, -0.06, 38.0, bottom=True)
                    with k.at(-1.05, -0.45, 31.0):
                        stamp(k, balusters, 2.1, 1.0, 0.35, 0.22, 0.0, True)
                    k.box(0.34, 0.25, 0.6, 0, -0.12, 39.6, bottom=True)
    if k.lod < 2:
        with k.use("shade"):
            k.flat(B(-c, -c, c, c), 31.0); k.flat(B(-c, -c, c, c), 41.0, up=False)
    with k.use("trim"):
        sweep(k, [(0, 0), (0.15, 0.1), (0.25, 0.4), (0.95, 0.75), (0.95, 1.0), (1.2, 1.35), (-0.5, 1.5)], P(c), True, 41.1)
        if k.lod == 0:
            for i in range(4):
                with k.at(yaw=90 * i), k.at(0, -c):
                    corbels(k, 2 * c + 0.3, 41.45, 0.4, 0.3, 0.75, 0.62)
        k.prism(B(-2.7, -2.7, 2.7, 2.7), 42.5, 44.0)
        k.prism(B(-2.15, -2.15, 2.15, 2.15), 44.0, 45.9, top=False)
        sweep(k, [(0, 0), (0.35, 0.2), (0.35, 0.4), (-2.15, 0.45)], P(2.15), True, 45.8)
        for i in range(4):
            with k.at(yaw=90 * i), k.at(0, -2.0, 46.2):
                if k.lod < 2:
                    with k.at(-1.85):
                        stamp(k, balusters, 3.7, 1.15, 0.4, 0.24, 0.0, True)
                with k.at(-1.95, 0.05):
                    k.box(0.62, 0.62, 1.45); k.lathe([(0.2, 1.45), (0.42, 1.75), (0.42, 2.0), (0, 2.45)], 8 if k.lod == 0 else 5, crease=60)
        if k.lod < 2:
            for i in range(4):
                with k.at(yaw=90 * i):
                    k.blobs([(0, -2.75, 43.3, 0.75, 0.35, 0.95), (0, -2.85, 44.2, 0.4, 0.3, 0.35), (-0.95, -2.7, 43.0, 0.5, 0.25, 0.5), (0.95, -2.7, 43.0, 0.5, 0.25, 0.5)], 0.22, tris=64 if k.lod == 0 else 24)
                    with k.at(yaw=45):
                        k.blobs([("cap", 0, -3.4, 44.0, 0, -4.0, 45.0, 0.32, 0.2), ("cap", 0, -4.0, 45.0, 0, -4.3, 44.9, 0.2, 0.08), ("cap", 0, -3.2, 44.2, 0, -2.6, 45.0, 0.25, 0.1)], 0.18, tris=36 if k.lod == 0 else 16)
    if k.lod < 2:
        with k.use("iron"):
            k.box(0.06, 0.06, 4.5, 0, 0, 46.2)
    k.lamp(0, 0, 33.2, 40); k.lamp(0, 0, 38.6, 25)


GABLE = [(0, 0), (0, 0.8), (0.12, 0.85), (0.12, 1.0), (0, 1.1), (0, 1.9), (0.2, 2.1), (0.2, 2.25), (0.85, 2.5), (0.85, 2.7), (1.05, 3.0), (0, 3.1)]


def portico(k):
    """Six Corinthian columns on an arcade, triangular gable with reliefs, block with the chariot behind."""
    top = 24.0
    xs = [-10.9, -8.15, -2.75, 2.75, 8.15, 10.9]
    gates = [arched(x, 0, 3.3, 6.8, n=10) for x in (-5.45, 0, 5.45)]
    f, back = PY, -30.4                                               # front of the arcade, wall behind the columns
    with k.at(0, f):
        w = B(-PX, 0, PX, LEDGE - 0.6)
        with k.use("base"):
            if k.lod < 2:
                poly_face(k, w.difference(shapely.union_all([g[0] for g in gates])), 0)
                for g in gates:
                    gate_rim(k, g[0], 0, 1.3)
            else:
                poly_face(k, w, 0)
                with k.use("shade"):
                    for g in gates:
                        poly_face(k, g[0], -0.06)
        if k.lod == 0:
            for g in gates:
                hood(k, g, 0.4, 0.2, "trim", foot=0)
                with k.use("trim"):
                    x = g[0].centroid.x
                    k.box(0.75, 0.55, 1.5, x, -0.27, 6.5, bottom=True)
            with k.use("grille"), k.nocollide():
                for g in gates:
                    poly_face(k, g[0].intersection(B(-20, 0, 20, 5.1)), 1.1); poly_face(k, g[0].intersection(B(-20, 0, 20, 5.1)), 1.12, flip=True)
            with k.use("trim"):
                for s in (-1, 1):                                    # cartouches beside the arcade
                    c = s * 9.9                                       # photo 03: a sunk panel in a frame, over it a lion's head with a ring of hair under a curved cornice
                    plate2(k, B(c - 1.0, 2.3, c + 1.0, 6.2).difference(B(c - 0.78, 2.55, c + 0.78, 5.95)), -0.18, 0); plate2(k, B(c - 0.78, 2.55, c + 0.78, 5.95), -0.04, 0)
                    k.box(2.5, 0.35, 0.3, c, -0.15, 2.0, bottom=True); k.box(2.3, 0.3, 0.25, c, -0.13, 6.2, bottom=True)
                    bow = lambda r, h: Polygon([(c + r * math.cos(t), 6.6 + h * math.sin(t)) for t in (math.pi * j / 8 for j in range(9))])
                    plate2(k, bow(1.3, 1.35).difference(bow(1.02, 1.05)), -0.34, 0); plate2(k, bow(1.02, 1.05), -0.08, 0)
                    k.blobs([(c, -0.22, 7.05, 0.42, 0.2, 0.42), (c, -0.42, 7.0, 0.24, 0.18, 0.27), (c, -0.58, 6.9, 0.14, 0.1, 0.12), (c - 0.62, -0.2, 6.75, 0.2, 0.16, 0.2), (c + 0.62, -0.2, 6.75, 0.2, 0.16, 0.2)], 0.07, tris=170)
    if k.lod < 2:                                                     # hall behind the arches
        with k.use("plain"):
            k.face([(PX - 0.5, f + 1.3, 0), (PX - 0.5, back, 0), (PX - 0.5, back, 8), (PX - 0.5, f + 1.3, 8)][::-1])
            k.face([(-PX + 0.5, f + 1.3, 0), (-PX + 0.5, back, 0), (-PX + 0.5, back, 8), (-PX + 0.5, f + 1.3, 8)])
            k.face([(-PX, back, 8), (PX, back, 8), (PX, f + 1.3, 8), (-PX, f + 1.3, 8)])
        with k.at(0, back):
            doors = [arched(x, 1.5, 2.4, 4.9, "door", n=8) for x in (-5.45, 0, 5.45)]
            with k.use("plain"):
                panel(k, 2 * PX, 8, doors, 0.3, x=-PX)
        with k.use("step"):
            with k.at(0, back - 0.9 - 3.4):
                k.stairs(2 * PX - 1.2, 10, 0.15, 0.34)
            k.flat(B(-PX, back - 0.9, PX, back), 1.5); k.flat(B(-PX, f, PX, back - 0.9), 0.02)
        for x in (-5.45, 0, 5.45):
            k.lamp(x, f + 3.0, 6.8, 26)
    with k.use("step"):
        with k.at(0, f - 0.7):
            k.stairs(17.5, 2, 0.13, 0.35)
    for s in (-1, 1):                                                 # flanks
        with k.use("base"):
            q = [(s * PX, f, 0), (s * PX, back, 0), (s * PX, back, LEDGE - 0.6), (s * PX, f, LEDGE - 0.6)]
            k.face(q if s > 0 else q[::-1])
    with k.use("step"):
        k.flat(B(-PX, f, PX, back), LEDGE)
    with k.use("trim"):
        for i, x in enumerate(xs):
            k.box(1.95, 1.95, FOOT - LEDGE - 0.1, x, f + 1.05, LEDGE)
        for a, b in zip(xs[:-1], xs[1:]):
            m = (a + b) / 2
            if k.lod == 0:
                with k.at(a + 0.98, f + 0.95, LEDGE):
                    stamp(k, balusters, round(b - a - 1.95, 2), FOOT - LEDGE - 0.15, 0.4, 0.34, 0.0, True)
            else:
                k.box(b - a - 1.9, 0.35, FOOT - LEDGE - 0.15, m, f + 0.95, LEDGE)
    with k.use("column"):
        for x in xs:
            with k.at(x, f + 1.05, FOOT - 0.1):
                stamp(k, corinthian, top - FOOT + 0.1)
        for x in (-10.9, 10.9):                                      # pillar against the wall
            k.box(1.5, 1.2, top - LEDGE, x, back - 0.5, LEDGE)
    with k.at(0, back):
        big = [arched(x, FOOT + 0.2, 2.7, 6.6, n=10) for x in (-5.45, 0, 5.45)]
        with k.use("plain"):
            panel(k, 2 * PX, top - LEDGE, big, 0.45, x=-PX, z=LEDGE)
        for o in big:
            hood(k, o, 0.35, 0.15, "trim", foot=18.0)
        if k.lod == 0:
            with k.use("trim"):
                for x in (-8.2, -2.75, 2.75, 8.2):
                    k.box(1.1, 0.35, top - LEDGE - 1.0, x, -0.17, LEDGE); k.box(1.45, 0.5, 0.9, x, -0.25, top - 1.1, bottom=True)
                for x in (-5.45, 0, 5.45):
                    k.box(3.4, 0.3, 0.25, x, -0.15, 20.4, bottom=True); plate2(k, B(x - 1.3, 21.0, x + 1.3, 22.6).difference(B(x - 1.05, 21.25, x + 1.05, 22.35)), -0.1, 0)
    with k.use("trim"):
        k.face([(-PX, back, top), (PX, back, top), (PX, f + 0.15, top), (-PX, f + 0.15, top)])
        path = [(-PX + 0.3, back), (-PX + 0.3, f + 0.3), (PX - 0.3, f + 0.3), (PX - 0.3, back)]
        sweep(k, GABLE if k.lod == 0 else [(0, 0), (0, 2.0), (0.95, 2.5), (1.05, 3.0), (0, 3.1)], path, False, top - 0.15)
        if k.lod == 0:
            for a, b in zip(path[:-1], path[1:]):
                with k.along(a, b) as L, k.at(L / 2):
                    corbels(k, L - 0.3, top + 1.95, 0.32, 0.3, 0.62, 0.72)
    # gable
    z0, z1, w = 27.0, 32.0, PX + 0.75
    y0 = f - 0.75
    with k.use("plain"):
        k.face([(-w + 1.0, f + 0.5, z0), (w - 1.0, f + 0.5, z0), (0, f + 0.5, z1)])
    with k.use("trim"):
        for s in (-1, 1):
            A, C = (s * w, z0 - 0.05), (0, z1 + 0.35)
            t, dx = 0.75, 0.75 * w / (z1 - z0)
            q = [(A[0], y0, A[1]), (0, y0, C[1]), (0, y0, C[1] - t), (A[0] - s * dx, y0, A[1])]
            k.face(q if s > 0 else q[::-1])
            q = [(A[0] - s * dx, y0, A[1]), (0, y0, C[1] - t), (0, f + 0.5, C[1] - t), (A[0] - s * dx, f + 0.5, A[1])]
            k.face(q if s > 0 else q[::-1])
    with k.use("trim"):
        k.flat(B(-w, y0, w, f + 0.5), z0 - 0.05, up=False); k.flat(B(-w + 0.5, y0, w - 0.5, f + 0.5), z0 - 0.04)
    with k.use("copper"):
        for s in (-1, 1):
            q = [(s * w, y0, z0 - 0.05), (s * w, -29.4, z0 - 0.05), (0, -29.4, z1 + 0.36), (0, y0, z1 + 0.36)]
            k.face(q if s > 0 else q[::-1])
    if k.lod == 0:                                                    # relief: Justice between two groups
        with k.use("statue"), k.at(0, f + 0.35):
            for x, h, pose in ((0, 3.1, "seated"), (-2.0, 2.2, "robe"), (2.0, 2.2, "robe"), (-3.6, 1.8, "seated"), (3.6, 1.8, "seated")):
                k.statue(h, pose, x, 0, 27.0, tris=170)
            for s in (-1, 1):
                k.blobs([("cap", s * 5.0, 0, 27.4, s * 7.6, 0, 27.3, 0.36, 0.2), (s * 4.9, -0.05, 28.0, 0.24, 0.2, 0.3), ("cap", s * 5.6, 0, 27.5, s * 6.3, -0.1, 28.0, 0.2, 0.12), ("cap", s * 7.8, 0, 27.35, s * 9.2, 0, 27.2, 0.2, 0.1)], 0.13, tris=110)


def chariot_block(k):
    """Block over the portico with balustrade, sitting figures, inscription podium and the bronze chariot of three horses."""
    b = B(-PX + 0.2, -29.8, PX - 0.2, -21.5)
    with k.use("plain"):
        k.prism(b, 26.0, 34.0, top=False)
        k.prism(B(-3.2, -31.4, 3.2, -24.0), 26.5, 36.6)
    ring = [(b.bounds[0], b.bounds[1]), (b.bounds[2], b.bounds[1]), (b.bounds[2], b.bounds[3]), (b.bounds[0], b.bounds[3])]
    with k.use("trim"):
        sweep(k, [(0, 0), (0.15, 0.15), (0.55, 0.45), (0.7, 0.8), (0, 0.95)], ring, True, 33.6)
        sweep(k, [(0, 0), (0.3, 0.15), (0.3, 0.55), (-0.3, 0.6), (-0.3, -0.05)], [(-3.2, -31.4), (3.2, -31.4), (3.2, -24.0), (-3.2, -24.0)], True, 36.6)
        if k.lod == 0:
            with k.at(0, -31.4):
                plate2(k, B(-2.6, 34.4, 2.6, 36.0).difference(B(-2.35, 34.65, 2.35, 35.75)), -0.08, 0)
        for s in (-1, 1):
            k.box(3.2, 3.0, 1.9, s * 10.4, -28.6, 34.5); k.box(2.2, 2.2, 0.9, s * 10.4, -28.6, 36.4)
            if k.lod < 2:
                with k.at(3.3 if s > 0 else -8.7, -29.5, 34.5):
                    stamp(k, balusters, 5.4, 1.35, 0.42, 0.3, 0.0, True)
                with k.along((s * 11.8, -27.0), (s * 11.8, -21.8), 34.5) if s > 0 else k.along((s * 11.8, -21.8), (s * 11.8, -27.0), 34.5) as L:
                    stamp(k, balusters, round(L, 2), 1.35, 0.5, 0.3, 0.0, True)
    with k.use("roof"):
        k.flat(b, 34.45)
    with k.use("statue"):
        if k.lod < 2:
            for s in (-1, 1):
                k.statue(3.1, "seated", s * 10.4, -28.6, 37.3, tris=320 if k.lod == 0 else 80)
    with k.at(0, -28.2, 37.2, scale=1.2):
        triga(k)
    k.flood(0, -36.4, 33, 60, (0, 1)); k.flood(6, -29.4, 35.2, 30, (-0.6, 0.2)); k.flood(-6, -29.4, 35.2, 30, (0.6, 0.2))


def triga(k):
    """Chariot with three leaping horses, driven by a woman with torch and palm (Karoly Senyei), 6.5 m high; looks to -y."""
    if k.lod == 2:
        with k.use("patina"):
            k.box(3.2, 3.0, 1.9, 0, -1.6, 0.5); k.box(1.6, 1.6, 1.4, 0, 1.6); k.box(0.7, 0.7, 3.2, 0, 1.6, 1.4)
        return
    fine = k.lod == 0
    with k.use("patina"):
        for x, turn, lift, dy in ((-1.55, -10, 27, 0), (0, 0, 20, -0.35), (1.55, 10, 27, 0)):
            c = [(0, 0, 0, 0.5, 1.05, 0.52), (0, -0.95, 0.12, 0.46, 0.55, 0.58), (0, 0.95, 0.02, 0.48, 0.55, 0.56), ("cap", 0, -1.2, 0.45, 0, -1.75, 1.35, 0.38, 0.22), ("cap", 0, -1.75, 1.4, 0, -2.4, 1.05, 0.23, 0.13),
                 ("cap", 0, -1.45, 1.25, 0, -1.2, 0.75, 0.16, 0.12), ("cap", -0.1, -1.72, 1.6, -0.12, -1.7, 1.8, 0.06, 0.03), ("cap", 0.1, -1.72, 1.6, 0.12, -1.7, 1.8, 0.06, 0.03),
                 ("cap", -0.25, -1.15, -0.15, -0.3, -2.0, -0.05, 0.2, 0.13), ("cap", -0.3, -2.0, -0.05, -0.3, -2.3, -0.62, 0.11, 0.1), ("cap", 0.25, -1.15, -0.15, 0.3, -1.9, 0.3, 0.2, 0.13), ("cap", 0.3, -1.9, 0.3, 0.3, -2.35, -0.1, 0.11, 0.1),
                 ("cap", -0.27, 1.05, -0.2, -0.3, 0.75, -0.95, 0.27, 0.14), ("cap", -0.3, 0.75, -0.95, -0.3, 1.25, -1.75, 0.12, 0.1), ("cap", 0.27, 1.05, -0.2, 0.3, 1.0, -0.95, 0.27, 0.14), ("cap", 0.3, 1.0, -0.95, 0.3, 1.5, -1.7, 0.12, 0.1),
                 ("cap", 0, 1.45, 0.2, 0, 1.95, -0.7, 0.15, 0.17)]
            with k.at(x, -1.5 + dy, 1.75, yaw=turn), k.at(pitch=lift):
                k.blobs(c, 0.1 if fine else 0.2, tris=620 if fine else 130)
        with k.at(0, 1.7):                                           # car
            k.box(1.7, 1.5, 0.2, 0, 0, 0.75, bottom=True)
            sweep(k, [(0, 0), (0.12, 0.5), (0.05, 1.0), (0.16, 1.15), (-0.1, 1.15), (-0.1, 0)], [(-0.75, 0.75), (-0.75, -0.55), (-0.4, -0.85), (0.4, -0.85), (0.75, -0.55), (0.75, 0.75)], False, 0.95)
            for s in (-1, 1):
                with k.at(s * 1.05, 0.1, 0.8, yaw=90):
                    n = 16 if fine else 8
                    outer = round_(0, 0, 0.8, n=n)[0]
                    plate2(k, outer.difference(round_(0, 0, 0.62, n=n)[0]), -0.08, 0.08, back=True)
                    for i in range(3):
                        a = math.radians(60 * i)
                        k.beam((-0.7 * math.cos(a), 0, -0.7 * math.sin(a)), (0.7 * math.cos(a), 0, 0.7 * math.sin(a)), 0.09, 0.09, up=(0, 1, 0))
            k.beam((0, -0.8, 0.95), (0, -3.6, 1.35), 0.12, 0.12)
            k.statue(3.0, "raised", 0, 0.05, 0.95, tris=850 if fine else 160)
            k.blobs([("cap", 0, 0.4, 1.3, 0, 1.0, 1.2, 0.35, 0.2), ("cap", 0, 0.25, 2.6, 0, 0.7, 1.4, 0.25, 0.35)], 0.12, tris=100)
    with k.use("gold"):
        k.lathe([(0.12, 0), (0.28, 0.12), (0.2, 0.35), (0.05, 0.7)], 7, 0.62, 1.55, 4.75, crease=60)


# ---- rest of the building -----------------------------------------------------------------------------------------------------------------

def plain_front(k, a, b, pitch=4.15, door=None):
    """Side, back: rows of windows without columns."""
    with k.along(a, b) as L:
        n = max(1, round(L / pitch))
        W = L / n
        for i in range(n):
            with k.at((i + 0.5) * W):
                stamp(k, base_bay, round(W, 3), 1.5, i == door)
                stamp(k, upper_bay, round(W, 3), "plain", False, k.lod == 0)
        ledge(k, [(0, 0), (L, 0)])


def build(k):
    materials(k)
    for s in k.mirrored("x"):
        wing(k)
        with k.at((VX + 64.7) / 2, VY):
            stamp(k, pavilion)
        with k.at((TI + TO) / 2, TY + 3.7):
            stamp(k, tower)
        with k.at((PX + TI) / 2, LY):                              # link between portico and tower
            w = TI - PX
            stamp(k, base_bay, round(w, 2), 1.4)
            stamp(k, upper_bay, round(w, 2), "wall", False, True)
            with k.use("plain"):
                gate = arched(0, 29.4, 2.4, 2.9, n=8)
                if k.lod < 2:
                    plate2(k, B(-w / 2, CAP, w / 2, 33.4).difference(gate[0]), 0, 1.0, back=True)
                else:
                    poly_face(k, B(-w / 2, CAP, w / 2, 33.4), 0)
            with k.use("trim"):
                k.box(w, 1.5, 0.3, 0, 0.4, 33.4, bottom=True); k.box(w, 0.9, 0.5, 0, -0.25, 25.6, bottom=True)
                if k.lod < 2:
                    with k.at(-w / 2, 0.1, 33.7):
                        stamp(k, balusters, round(w, 2), 1.1, 0.42, 0.28, 0.0, True)
        with k.use("wall"):                                           # flank of the wing beside the pavilion
            k.face([(VX, VY, 0), (VX, VY, CAP), (VX, WY + 1.4, CAP), (VX, WY + 1.4, 0)])
            k.face([(TO, TY + 7.4, 0), (TO, WY + 1.4, 0), (TO, WY + 1.4, CAP), (TO, TY + 7.4, CAP)])   # behind the tower
            k.face([(PX, LY - 0.6, 0), (PX, LY + 0.1, 0), (PX, LY + 0.1, 33.4), (PX, LY - 0.6, 33.4)])      # beside the hall of the portico
        for x in (6, 15, 21, 30, 38, 46, 55, 62):
            k.flood(x, -46 if x < 25 else -36, 0.4, 150, (0, 1))
        k.flood(21, -35.5, 28, 50, (0, 1)); k.flood(21, -34.8, 31.6, 30, (0, 1))
        k.flood(72, -10, 0.4, 150, (-1, 0))
        for x in (14, 48):                                            # faint wide light, so that the upper floors, the towers and the statues do not vanish
            k.flood(x, -84, 22, 420, (0, 1))
    half = [(PX, PY), (PX, LY), (TI, LY), (TI, TY), (TO, TY), (TO, WY), (VX, WY), (VX, VY), (64.7, VY), (64.7, VD)]
    front = [(-x, y) for x, y in half[::-1]] + half
    ledge(k, front)
    portico(k)
    chariot_block(k)
    right, left = [(64.7, VD), (62.6, VD), (58.2, 27.2)], [(-64.6, 27.2), (-64.6, VD)]
    plain_front(k, right[1], right[2]); plain_front(k, *left)
    for i, (a, b) in enumerate(zip(BACK[:-1], BACK[1:])):
        if math.dist(a, b) < 1.5:
            with k.along(a, b) as L, k.use("plain"):
                k.wall(L, CORNICE)
        else:
            plain_front(k, a, b, door=5 if i == 4 else None)
    with k.use("plain"):
        k.face([(64.7, VD, 0), (62.6, VD, 0), (62.6, VD, CORNICE), (64.7, VD, CORNICE)])
    path = [(TO, WY), (VX, WY), (VX, VY), (64.7, VY), (64.7, VD), (62.6, VD)] + BACK + [(-64.6, VD), (-64.7, VD), (-64.7, VY), (-VX, VY), (-VX, WY), (-TO, WY)]
    path = [p for i, p in enumerate(path) if i == 0 or math.dist(p, path[i - 1]) > 0.3]
    entablature(k, path)
    with k.use("trim"):                                               # attic
        sweep(k, [(0.15, -0.05), (-0.15, -0.05), (-0.15, 1.75), (0.0, 1.85), (0.0, 2.2), (-0.7, 2.2), (-0.7, 0)], path, False, CORNICE)
    with k.use("base"):
        sweep(k, [(0, -1.0), (0.2, -1.0), (0.2, 1.2), (0, 1.35)], front[:9] + [(-PX, PY + 0.01)], False)
        sweep(k, [(0, -1.0), (0.2, -1.0), (0.2, 1.2), (0, 1.35)], [(PX, PY + 0.01)] + front[11:], False)
        sweep(k, [(0, -1.0), (0.2, -1.0), (0.2, 1.2), (0, 1.35)], [(64.7, VD), (62.6, VD)] + BACK + [(-64.6, VD), (-64.7, VD)], False)
    # roofs
    out = Polygon([(-TO, -29.8), (TO, -29.8)] + path).buffer(0)
    courts = shapely.union_all(COURTS)
    hall = B(-20.0, -14.0, 20.0, 24.0)
    ring = out.buffer(-0.6, join_style="mitre").difference(courts)
    with k.use("roof"):
        k.flat(ring, CORNICE + 0.1)
        slope(k, B(25.2, WY + 1.2, 64, WY + 13.5), 3.6); slope(k, B(-64, WY + 1.2, -25.2, WY + 13.5), 3.6)
        slope(k, B(43.5, WY + 13.5, 58.5, 26), 3.6); slope(k, B(-63.6, WY + 13.5, -39, 26), 3.6)
        slope(k, B(21.0, 12.0, 43.5, 25.6), 3.6); slope(k, B(-39, 12.0, -21.0, 26), 3.6)
        slope(k, B(-22, 24.6, 22, 32.8), 2.8)
    with k.use("plain"):
        k.prism(hall, CORNICE, 32.4, top=False)
        k.prism(B(-16, -21.5, 16, -14), CORNICE, 32.0)
    with k.use("trim"):
        sweep(k, [(0, 0), (0.5, 0.35), (0.6, 0.7), (-0.2, 0.75)], [(-20, -14), (20, -14), (20, 24), (-20, 24)], True, 32.2)
        if k.lod < 2:
            for x in (-20, 20):
                for y in (-14, 24):
                    k.box(3.0, 3.0, 1.6, x * 0.97, y + (0.6 if y < 0 else -0.6), 32.9)
    with k.use("hall"):
        k.hip_roof(hall.buffer(-0.2, join_style="mitre"), 5.4, 32.9)
    if k.lod < 2:
        with k.use("copper"):
            for y in (-0.5, 10.5):                                     # finials at the ends of the ridge
                k.lathe([(0.35, 0), (0.15, 0.6), (0.4, 1.0), (0.1, 1.6), (0.25, 2.2), (0.02, 3.6)], 7, 0, y, 38.2)
        with k.use("plain"):
            for x, y in ((57, 0), (55.8, 8), (54.8, 16), (-60, 0), (-60, 9), (-60, 18), (30, 20), (-30, 20), (48, -16), (-48, -16)):
                k.box(1.4, 0.9, 5.2, x, y, 26.0)
    # courtyards
    for c in COURTS:
        x0, y0, x1, y1 = c.bounds
        P = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
        for a, b in zip(P, P[1:] + P[:1]):
            with k.along(a, b) as L:
                with k.use("plain"):
                    k.wall(L, CORNICE + 0.1)
                n = int(L / 3.6)
                if k.lod < 2:
                    with k.use("glass"):
                        for i in range(n):
                            for z, h in ((1.5, 1.4), (5.2, 3), (13, 4), (20, 2.4)):
                                poly_face(k, rect((i + 0.5) * L / n, z, 1.5, h)[0], -0.05, aux=k.rng.random())
        with k.use("paving"):
            k.flat(c, 0.1)


def slope(k, b, h):
    """Low hipped metal roof on the attic level."""
    k.hip_roof(b, h, CORNICE + 0.2)


VIEWS = {"p10": ((158.9, -110.8, 1.6), (78.7, -55.3, 23.5), 25.5), "front": ((0, -78, 1.7), (0, -30, 21), 62), "p01": ((92, -135, 1.7), (2, -28, 21), 27), "air": ((90, -95, 75), (5, -8, 18), 50), "walk": ((38, -46, 1.7), (22, -28, 20), 72)}


def main(argv):
    write("palace_of_justice", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r11766"],
           info={"name": "Palace of Justice", "local": "Igazságügyi palota (Kúria)", "year": 1896, "by": "Alajos Hauszmann"})


if __name__ == "__main__":
    main(sys.argv[1:])
