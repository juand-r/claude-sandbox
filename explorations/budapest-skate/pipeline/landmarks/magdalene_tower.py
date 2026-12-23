"""Mary Magdalene Tower (Maria Magdolna-torony) on Kapisztran ter: tower of the Gothic Franciscan and later Hungarian parish church (13th to 15th century), whose nave was pulled down
after 1945; restored 1950-1952. With the ruin walls, the rebuilt choir window that stands alone, the classical porch and the two low side rooms.

Frame: -y looks to Uri utca (compass 223.2); the church lay behind the tower, towards +y. z = 0 is the ground before the porch, 162.9 m above the sea (final terrain, in the middle of the plot).
Looked up: outlines of tower, porch and side rooms, tower 50 m (OpenStreetMap; taken as the height of the ball, the rod above it comes on top).
From photographs 01 and 04 with the camera height at 1.6 m: top of the square part 23.5, string 29.9, eaves 38, windows; from photograph 11: standing window 11.4 m.
Guessed: the south-east side of the tower, thickness and height of the ruin walls (about knee to hip height), their line is read off the plan of the site.

    python landmarks/magdalene_tower.py [preview out.png [B01 S04 P07 W08]]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import export, preview  # noqa: E402
from shared_4 import buttress, circle, doorway, lancet, light_weight, pierced, relief, rim, sheet, slab, sloped, splay, string, tracery_holes  # noqa: E402

E, N, FRONT, GROUND = -839.69, 668.42, 223.2, 162.9
C, A, B = (0.8, -21.0), 4.4, 4.2                     # axis, half width of the square part, inner radius of the octagon
SQUARE, STRING, EAVES = 23.5, 29.9, 37.0
LOW = -1.2
box = shapely.box


def materials(k):
    k.material("stone", "#b9aa90", pattern="ashlar", size=(0.62, 0.30), color2="#857a67", line=0.016, vary=0.30)
    k.material("rubble", "#a3937b", pattern="ashlar", size=(0.42, 0.21), color2="#6b6253", line=0.028, vary=0.38)
    k.material("pale", "#d8cdb6", pattern="ashlar", size=(0.9, 0.42), color2="#a89c85", line=0.010, vary=0.12)
    k.material("brick", "#8f6350", pattern="brick", size=(0.29, 0.085), color2="#bfa691", line=0.013, vary=0.32)
    k.material("trim", "#d9d0bd", vary=0.12)
    k.material("plaster", "#d2b88a", vary=0.09)
    k.material("white", "#dcd6c8", pattern="ashlar", size=(1.6, 0.6), color2="#cbc5b7", line=0.008, vary=0.05)
    k.material("glass", "#1e2529", rough=0.08, kind="window", pattern="panes", size=(0.9, 1.5), color2="#191b1c", line=0.045, lit=0.35)
    k.material("inside", "#37312a", vary=0.1)
    k.material("tiles", "#6f4f43", rough=0.8, pattern="tiles", size=(0.2, 0.18), vary=0.22)
    k.material("tin", "#8d9698", rough=0.5, metal=0.5, pattern="seams", size=(0.55, 2.0), vary=0.05)
    k.material("copper", "#6fb09a", rough=0.6, metal=0.2, pattern="seams", size=(0.6, 1.6), vary=0.10)
    k.material("iron", "#2b2d2e", rough=0.5, metal=0.7)
    k.material("bronze", "#5a4a33", rough=0.4, metal=0.8)


def patch(k, x, z, w, h, mat, seed):
    """Repair in another stone or in brick: a field with toothed edges on the wall."""
    if k.lod:
        return
    r = np.random.default_rng(seed)
    n = max(2, round(h / 0.42))
    s = h / n
    left, right = [], []
    for i in range(n):
        a, b = x - w / 2 + r.uniform(0, 0.4) * w * 0.5, x + w / 2 - r.uniform(0, 0.4) * w * 0.5
        left += [(a, z + i * s), (a, z + (i + 1) * s)]; right += [(b, z + i * s), (b, z + (i + 1) * s)]
    with k.use(mat):
        sheet(k, Polygon([*right, *left[::-1]]).buffer(0), -0.03)


def window(k, x, z, w, h, lights=2, depth=0.6, inset=0.28, sharp=1.0, reveal="trim", surround=0.28):
    """Pointed window with splayed stone reveal, glass and stone bars. -> hole"""
    n = 5 if k.lod == 0 else 3
    outer, inner = lancet(x, z, w, h, sharp, n), lancet(x, z + 0.2, w - 2 * inset, h - 0.2 - inset * 1.3, sharp, n)
    with k.use(reveal):
        splay(k, outer, inner, 0, depth)
        if k.lod == 0 and surround:                                  # blocks round the opening
            ring = Polygon(lancet(x, z - surround, w + 2 * surround, h + 2.3 * surround, sharp, n)).difference(Polygon(outer))
            sheet(k, ring, -0.04)
    with k.use("glass"):
        sheet(k, inner, depth)
    if k.lod == 0 and lights:
        with k.use(reveal), k.nocollide():
            holes = [Polygon(q).buffer(0) for q in tracery_holes(x, z + 0.2, w - 2 * inset, h - 0.2 - inset * 1.3, lights, sharp, 0.1)]
            sheet(k, Polygon(inner).buffer(0).difference(shapely.union_all(holes)), depth - 0.12)
    return outer


# ---- tower ----
def body(k):
    """Square part: four walls of patched rubble, two buttresses at each corner."""
    with k.at(*C):
        for i, _ in enumerate(k.ring(4, A, -90)):
            side = ("street", "river", "church", "annex")[i]           # -y, +x, +y, -x
            holes = []
            if k.lod < 2:
                if side == "church":
                    a = lancet(0, 0.05, 3.5, 6.2, 0.95, 6 if k.lod == 0 else 3)
                    b = lancet(0, 0.05, 2.9, 5.7, 0.95, 6 if k.lod == 0 else 3)
                    with k.use("trim"):
                        splay(k, a, b, 0, 0.9)
                    with k.use("glass"):
                        sheet(k, b, 0.9)
                    big = lancet(0, 6.8, 3.4, 6.3, 0.95, 6 if k.lod == 0 else 3)
                    small = lancet(0, 7.0, 2.9, 5.8, 0.95, 6 if k.lod == 0 else 3)
                    with k.use("trim"):
                        splay(k, big, small, 0, 0.45)
                    with k.use("glass"):
                        sheet(k, small, 0.45)
                    if k.lod == 0:
                        with k.use("iron"), k.nocollide():
                            for x in (-0.55, 0.55):
                                k.box(0.08, 0.1, 5.2, x, 0.38, 7.0); k.box(0.08, 0.1, 4.8, x, 0.83, 0.1)
                            for z in (8.6, 10.2):
                                k.box(2.8, 0.1, 0.08, 0, 0.38, z, bottom=True)
                            for z in (2.5, 4.2):
                                k.box(2.9, 0.1, 0.08, 0, 0.83, z, bottom=True)
                        with k.use("bronze"), k.nocollide():             # bells of the carillon
                            for i in range(6):
                                for x in ((-0.2, 0.2) if i < 4 else (0,)):
                                    k.lathe([(0.17 + 0.012 * (6 - i), 7.5 + 0.55 * i), (0.09, 7.7 + 0.55 * i), (0.0, 7.78 + 0.55 * i)], 7, x, 0.3)
                    holes = [a, big, window(k, 0, 14.8, 1.7, 5.9, 0, 0.5, 0.3)]
                    for args in ((-2.6, 16.2, 1.6, 3.4, "pale", 1), (2.5, 12.5, 2.2, 2.0, "pale", 2), (2.9, 20.3, 1.5, 2.6, "brick", 3), (-2.9, 4.2, 1.5, 3.0, "brick", 4), (-3.0, 9.6, 1.6, 2.2, "pale", 5), (2.8, 8.6, 1.7, 3.0, "pale", 6)):
                        patch(k, *args)
                elif side == "street":
                    holes = [window(k, 0, 13.6, 2.0, 7.6, 2), window(k, 0.0, 9.6, 1.7, 3.2, 2)]
                    for args in ((-2.8, 15.5, 1.5, 4.0, "brick", 7), (2.8, 20.3, 1.6, 2.5, "brick", 8), (2.4, 11.2, 1.8, 2.8, "pale", 9), (-2.4, 21.0, 1.8, 1.9, "pale", 10)):
                        patch(k, *args)
                elif side == "annex":
                    holes = [window(k, -0.6, 12.6, 2.0, 8.4, 2)]
                    for args in ((-3.0, 17.0, 1.8, 5.5, "brick", 11), (2.9, 14.0, 1.7, 7.0, "brick", 12), (0.9, 21.4, 2.6, 1.8, "brick", 13), (-2.8, 12.0, 1.4, 2.8, "pale", 14)):
                        patch(k, *args)
                else:
                    holes = [window(k, 0, 13.0, 2.0, 8.0, 2)]
                    for args in ((-2.7, 14.8, 1.6, 4.2, "brick", 15), (2.7, 18.4, 1.7, 3.6, "brick", 16), (2.4, 11.8, 2.0, 2.0, "pale", 17)):
                        patch(k, *args)
            with k.use("stone"):
                pierced(k, box(-A, LOW, A, SQUARE), holes)
            for s in (-1, 1):
                if side == "church":                                 # cut off flat where the nave stood
                    prof = [(0.3, LOW), (0.3, 13.0), (0.18, 13.8), (0.18, 19.4), (0.02, 20.2)]
                else:
                    prof = [(1.75, LOW), (1.75, 10.2), (1.1, 11.7), (1.1, 16.9), (0.7, 18.0), (0.7, 20.6), (0.05, 22.2)]
                with k.use("stone"):
                    buttress(k, 1.45, prof, s * (A - 0.35))
                if k.lod == 0:
                    with k.use("trim"):
                        for (d0, z0), (d1, z1) in zip(prof[:-1], prof[1:]):
                            if abs(d1 - d0) > 0.1:
                                buttress(k, 1.6, [(0, z0 - 0.35), (d0 + 0.08, z0 - 0.35), (d0 + 0.08, z0), (d1 + 0.02, z1 + 0.02)], s * (A - 0.35))
                    if side != "church":
                        with k.use("brick"):
                            k.box(1.47, 0.72, 3.0, s * (A - 0.35), -0.35, 17.6)
            with k.use("trim"):
                string(k, 2 * A, SQUARE - 0.35, 0.25, 0.4, -A)
            with k.use("pale"):                                       # balustrade, broken at the sides
                for s in (-1, 1):
                    k.box(2.3, 0.25, 0.95, s * (A - 1.0), 0.05, SQUARE, bottom=True)
            if k.lod == 0:
                with k.use("trim"):
                    for s in (-1, 1):
                        k.box(2.4, 0.36, 0.14, s * (A - 1.0), 0.05, SQUARE + 0.95, bottom=True)
        with k.use("pale"):
            k.flat(box(-A, -A, A, A), SQUARE)
        octagon(k)


def octagon(k):
    side = 2 * B * math.tan(math.pi / 8)
    skin = ["stone", "stone", "stone", "stone", "stone", "brick", "brick", "brick"]   # -y first, then round by +x, +y, -x
    for i, _ in enumerate(k.ring(8, B, -90)):
        holes = []
        if k.lod < 2:
            holes = [window(k, 0, 25.4, 1.45, 3.5 if i % 2 else 4.0, 2, 0.5, 0.3), window(k, 0, 30.4, 1.45, 5.3, 2, 0.5, 0.3)]
        with k.use(skin[i]):
            pierced(k, box(-side / 2, SQUARE, side / 2, EAVES), holes)
        if k.lod == 0:
            other = "brick" if skin[i] == "stone" else "pale"
            patch(k, -side * 0.38, 26 + i % 3, 0.6, 3.0, other, 30 + i); patch(k, side * 0.36, 31 + i % 4, 0.65, 3.4, other, 40 + i); patch(k, 0, 35.9, 2.2, 0.8, "brick", 50 + i)
        with k.use("trim"):
            string(k, side + 0.1, STRING - 0.15, 0.16, 0.35, -side / 2 - 0.05)
    ring = lambda r, z: (r / math.cos(math.pi / 8), z)
    with k.use("trim"):                                              # wide stone cornice
        k.lathe([ring(B, EAVES - 0.2), ring(B + 0.12, EAVES), ring(B + 0.12, EAVES + 0.2), ring(B + 0.6, EAVES + 0.75), ring(B + 0.6, EAVES + 1.0), ring(B + 0.2, EAVES + 1.1)], 8, a0=22.5, a1=382.5, crease=10)
    with k.use("copper"):
        k.lathe([ring(B + 0.35, 38.05), ring(B + 0.1, 39.3), ring(3.75, 41.0), ring(3.1, 42.6), ring(2.35, 43.7), ring(1.75, 44.2)], 8, a0=22.5, a1=382.5, crease=14)
        k.lathe([ring(1.95, 44.15), ring(1.95, 44.45), ring(1.25, 44.8), ring(1.0, 45.9), ring(1.35, 46.1), ring(1.3, 46.4), ring(0.8, 47.1), ring(0.45, 47.9), ring(0.55, 48.1), ring(0.2, 48.5)], 8, a0=22.5, a1=382.5, crease=14)
        k.sphere(0.5, z=49.1, n=10)
    with k.use("iron"), k.nocollide():
        k.beam((0, 0, 49.5), (0, 0, 53.0), 0.07)


def turret(k):
    """Eight-sided brick turret of the winding stairs on the north-west side."""
    with k.at(C[0] - A - 1.15, C[1] - 1.3):
        with k.use("rubble"):
            k.prism(circle(0, 0, 1.75, 8, math.pi / 8), 6.0, 10.2)
        with k.use("brick"):
            k.prism(circle(0, 0, 1.65, 8, math.pi / 8), 10.2, 14.2); k.prism(circle(0, 0, 1.38, 8, math.pi / 8), 14.2, 23.4, top=False)
        with k.use("trim"):
            k.lathe([(1.6, 14.05), (1.74, 14.1), (1.74, 14.3), (1.36, 14.9)], 8, a0=22.5, a1=382.5, crease=10)
        with k.use("copper"):
            k.pyramid(circle(0, 0, 1.6, 8, math.pi / 8), 1.7, 23.35); k.flat(circle(0, 0, 1.6, 8, math.pi / 8), 23.35, up=False)
        if k.lod == 0:
            with k.use("inside"):
                for a, z in ((-60, 21.9), (-100, 21.9), (-80, 18.5), (-80, 15.2), (-80, 11.8)):
                    with k.at(yaw=a), k.at(0, -1.3, 0):
                        k.box(0.28, 0.1, 0.7, 0, 0, z)


# ---- low buildings ----
def lean_to(k, x0, x1, y0, y1, z0, z1, windows=True):
    """Side room with a plain sloping roof from z1 at the tower (x1) down to z0 at x0."""
    s = 1 if x1 > x0 else -1
    ends = [((x0, y0), (x1, y0)), ((x1, y1), (x0, y1))] if s > 0 else [((x1, y0), (x0, y0)), ((x0, y1), (x1, y1))]
    with k.use("plaster"):
        for p, q in ends:
            with k.along(p, q) as L:
                a, b = (z0, z1) if p[0] == x0 else (z1, z0)
                sheet(k, [(0, LOW), (L, LOW), (L, b), (0, a)])
        p, q = ((x0, y1), (x0, y0)) if s > 0 else ((x0, y0), (x0, y1))
        with k.along(p, q) as L:
            holes = [box(L * t - 0.45, 1.5, L * t + 0.45, 3.4) for t in (0.27, 0.73)] if windows and k.lod < 2 else []
            sheet(k, box(0, LOW, L, z0).difference(shapely.union_all(holes)) if holes else box(0, LOW, L, z0))
            for h in holes:
                doorway(k, h, 0, 0.3, "glass")
                if k.lod == 0:
                    with k.use("trim"):
                        relief(k, h.buffer(0.18, join_style="mitre").difference(h), 0.05)
                    with k.use("iron"), k.nocollide():
                        a, b, c, d = h.bounds
                        for x in np.linspace(a, c, 5)[1:-1]:
                            k.box(0.03, 0.03, d - b, x, 0.08, b)
            if k.lod < 2:
                with k.use("rubble"):
                    k.box(L, 0.1, 0.8 - LOW, L / 2, -0.05, LOW)
    e = 0.4
    m = (z1 - z0) / (x1 - x0)
    pts = [(x0 - s * e, y0 - e * 0.6, z0 - abs(m) * e), (x1, y0 - e * 0.6, z1), (x1, y1 + e * 0.6, z1), (x0 - s * e, y1 + e * 0.6, z0 - abs(m) * e)]
    with k.use("tiles"):
        sloped(k, pts if s > 0 else pts[::-1], 0.16)


def porch(k):
    """Classical porch of about 1800: pilasters, arched door, pediment."""
    x0, x1, y0, y1, z, tip = -3.7, 5.5, -31.5, C[1] - A, 6.6, 8.75
    c, w = (x0 + x1) / 2, (x1 - x0) / 2
    with k.at(c, y0):
        door = lancet(0, 0.12, 2.0, 4.7, 0.5, 6 if k.lod == 0 else 3)
        with k.use("white"):
            pierced(k, box(-w, LOW, w, z), [door])
        doorway(k, door, 0, 0.5, "glass")
        if k.lod < 2:
            with k.use("rubble"):
                for s in (-1, 1):
                    k.box(w - 1.25, 0.1, 1.0 - LOW, s * (w + 1.25) / 2, -0.05, LOW)
            with k.use("white"):
                for x in (-w + 0.35, -w + 1.55, w - 1.55, w - 0.35):
                    k.box(0.56, 0.12, 4.75, x, -0.06, 1.0, top=False)
            with k.use("trim"):
                for x in (-w + 0.35, -w + 1.55, w - 1.55, w - 0.35):
                    k.box(0.74, 0.2, 0.32, x, -0.1, 5.5, bottom=True); k.box(0.72, 0.2, 0.2, x, -0.1, 1.0)
                relief(k, Polygon(lancet(0, 0.12, 2.6, 5.0, 0.5, 6)).difference(Polygon(door)), 0.1)
                string(k, 2 * w, 5.85, 0.12, 0.2, -w)
                k.box(2 * w + 0.7, 0.42, 0.28, 0, -0.2, z - 0.28, bottom=True)
                if k.lod == 0:
                    for x in np.linspace(-w + 0.15, w - 0.15, 24):
                        k.box(0.16, 0.18, 0.16, x, -0.12, z - 0.46, bottom=True)
                    k.box(0.5, 0.2, 0.7, 0, -0.12, 4.75, bottom=True)
        with k.use("white"):
            sheet(k, [(-w, z), (w, z), (0, tip)], 0.0)
        with k.use("trim"):
            for s in (-1, 1):
                a, b = (s * (w + 0.35), -0.2, z + 0.1), (0, -0.2, tip + 0.22)
                k.beam(a, b, 0.42, 0.24)
        with k.use("tin"):
            d = y1 - y0
            for s in (-1, 1):
                p = [(s * (w + 0.35), -0.4, z + 0.12), (s * (w + 0.35), d, z + 0.12), (0, d, tip + 0.36), (0, -0.4, tip + 0.36)]
                sloped(k, p if s > 0 else p[::-1], 0.06)
    with k.use("white"):
        for p, q in (((x0, y1), (x0, y0)), ((x1, y0), (x1, y1))):
            with k.along(p, q) as L:
                h = box(L / 2 - 0.55, 1.9, L / 2 + 0.55, 4.6)
                sheet(k, box(0, LOW, L, z).difference(h) if k.lod < 2 else box(0, LOW, L, z))
                if k.lod < 2:
                    doorway(k, h, 0, 0.35, "glass")
                    with k.use("trim"):
                        k.box(L, 0.3, 0.28, L / 2, -0.15, z - 0.28, bottom=True)
                    with k.use("rubble"):
                        k.box(L, 0.1, 1.0 - LOW, L / 2, -0.05, LOW)
    k.lamp(c, y0 - 0.6, 4.3, 8)


# ---- what is left of the church ----
def ruin(k, path, w, h, seed):
    """Low wall of rubble along a path; the top goes up and down a little in steps, as the masons left it."""
    r = np.random.default_rng(seed)
    for p, q in zip(path[:-1], path[1:]):
        L = math.dist(p, q)
        n = max(1, round(L / 2.6)) if k.lod == 0 else 1
        with k.along(p, q), k.use("rubble"):
            for i in range(n):
                k.box(L / n + (0.02 if i % 2 else 0.0), w + (0.03 if i % 2 else 0.0), h + r.uniform(-0.10, 0.10) + 0.6, L * (i + 0.5) / n, 0, -0.6)


def church(k):
    """Ground plan of the nave with two aisles and of the choir, as walls to sit on; the choir window; the stump of the aisle beside the tower."""
    ruin(k, [(11.3, -15.0), (11.9, -8.0), (12.1, 5.8), (10.4, 8.8), (6.6, 11.8)], 1.0, 0.75, 1)
    ruin(k, [(-10.6, -16.0), (-11.6, -11.0), (-12.8, 11.2)], 1.0, 0.7, 2); ruin(k, [(-13.3, 12.0), (-13.4, 19.0), (-12.5, 27.0), (-10.6, 28.9), (-6.9, 28.9)], 0.9, 0.85, 3)
    ruin(k, [(6.9, 12.8), (7.3, 27.4), (6.9, 28.3), (2.2, 30.6), (-2.6, 30.6), (-6.2, 28.2), (-6.0, 14.0)], 1.1, 0.95, 4)
    ruin(k, [(-10.4, 12.0), (-7.0, 12.2)], 0.9, 0.55, 5); ruin(k, [(-3.0, 12.4), (-1.6, 12.4)], 0.9, 0.6, 6); ruin(k, [(3.6, 12.4), (6.4, 12.4)], 0.9, 0.6, 7)
    for i, (x, y) in enumerate([(sx, sy) for sy in (-9.5, -2.5, 4.5) for sx in (-4.4, 5.4)]):
        with k.use("rubble"):
            k.prism(circle(x, y, 0.95, 8, math.pi / 8), -0.6, 0.42 + 0.06 * (i % 3))
    # stump of the west wall of the aisle: slopes down from the tower
    with k.at(C[0] + A, C[1] + A - 0.9), k.use("stone"):
        slab(k, [(0, LOW), (5.7, LOW), (5.7, 6.4), (4.9, 7.4), (3.6, 9.2), (2.4, 10.9), (1.0, 13.4), (0, 14.6)], 0, 1.1)
    with k.at(0.0, 30.6):
        standing_window(k)


def standing_window(k):
    """The rebuilt window of the choir: slender pointed stone frame with three lights and tracery, 11.4 m high, on the ruin wall."""
    z0, h, w = 0.85, 10.5, 3.05
    n = 7 if k.lod == 0 else 4
    outer = lancet(0, z0, w, h, 0.62, n)
    a, b = lancet(0, z0 + 0.25, 1.95, h - 1.0, 0.85, n), lancet(0, z0 + 0.65, 1.4, h - 1.75, 0.85, n)
    if k.lod == 2:
        with k.use("pale"):
            return slab(k, Polygon(outer).difference(Polygon(b)), -0.45, 0.45)
    for f in (1, -1):                                                # the same on both sides
        with k.at(yaw=0 if f > 0 else 180), k.use("pale"):
            sheet(k, Polygon(outer).difference(Polygon(a)), -0.5); splay(k, a, b, -0.5, -0.12)
            sheet(k, Polygon(b).buffer(0).difference(shapely.union_all([Polygon(q).buffer(0) for q in tracery_holes(0, z0 + 0.65, 1.4, h - 1.75, 3, 0.85, 0.09)])), -0.1)
    with k.use("pale"):
        rim(k, outer, -0.5, 0.5, outward=True)
        if k.lod == 0:
            for q in tracery_holes(0, z0 + 0.65, 1.4, h - 1.75, 3, 0.85, 0.09):
                rim(k, q, -0.1, 0.1)
            for s in (-1, 1):                                        # toothed blocks at the sides
                for i in range(8):
                    k.box(0.12, 0.8, 0.52, s * (w / 2 + 0.03), 0, z0 + 0.3 + i * 1.04, bottom=True)
    with k.use("iron"), k.nocollide():
        for i in range(8):
            k.box(1.4, 0.03, 0.03, 0, 0, z0 + 1.7 + i * 0.95, bottom=True)


def lights(k):
    for x, y, p in ((-12, -36, 260), (13, -34, 260), (0.8, -7, 320), (-14, -10, 200), (15, -12, 200)):
        k.flood(x, y, 0.4, p)
    for a in range(4):
        k.flood(C[0] + 3.9 * math.cos(a * math.pi / 2 + 0.8), C[1] + 3.9 * math.sin(a * math.pi / 2 + 0.8), SQUARE + 0.3, 30)
    k.flood(0, 26.5, 0.5, 70)


def build(k):
    materials(k)
    body(k); turret(k); porch(k)
    lean_to(k, -10.2, C[0] - A, -25.8, -17.4, 6.0, 10.2); lean_to(k, 11.1, C[0] + A, -25.0, -18.6, 5.9, 9.6)
    church(k); lights(k)


PLOT = [(-14, -33), (13, -33), (13.5, 13), (8.5, 30), (3, 32), (-8, 31.5), (-14.5, 28)]          # levelled: tower and ruin garden
VIEWS = {"B01": ((-6.5, 9, 1.7), (0.2, -20, 20.5), 70), "S04": ((-30, -48, 1.7), (-1, -21, 20), 66), "P07": ((-9, -46, 1.7), (2, -26, 11), 72), "W08": ((-2.5, 14, 1.7), (0.6, 30, 4.6), 52), "AIR": ((-60, -60, 60), (0, -5, 12), 45)}

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], [VIEWS[v] for v in sys.argv[3:] or VIEWS], (420, 520))
    else:
        light_weight()
        export("magdalene_tower", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w250071203"], pads=[(PLOT, 0.0)], info={"name": "Mary Magdalene Tower", "local": "Mária Magdolna-torony", "year": 1470, "by": "unknown"})
