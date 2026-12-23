"""Gresham Palace on Szechenyi Istvan ter, Art Nouveau, 1907.

Dimensions
- Outline: OpenStreetMap r11847; front 78.8 m wide.
- Heights and axes: read off photograph 01, which looks square on at the front with upright verticals (14.9 pixels per metre at the front, from the known width): gate 7.95 m high,
  cornice of the middle 22.9 m, loggia 23.3 to 26.4 m, foot of the slate roof 29.1 m, ridge 34.1 m, middle gable 36.5 m, top of the steep roof 39.5 m, corner domes 42 m, spires 44 m.
- Guessed: depth of the roofs, the side street fronts beyond their first bays, the courtyard.

Heights count from the pavement at the gate. The terrain of the game falls from the bridge towards the house, so the foot of the walls follows it.

run: python landmarks/gresham_palace.py [preview out.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, export, rect, segmental  # noqa: E402
from kit.kit import preview  # noqa: E402
from kit.site import Site  # noqa: E402
import shared_6 as p6  # noqa: E402

E, N, FRONT = 590.68, 210.81, 251.0
site = Site(E, N, FRONT)
XC, YF = -2.12, -16.45                                             # middle and plane of the front
G = float(site.ground(XC, YF - 1.5))                               # pavement at the gate
OUT = [(-39.42, 0.0), (39.42, 0.0), (39.44, 7.86), (44.21, 32.83), (-32.41, 45.79), (-39.42, 7.8)]        # outline in the frame of the front
COURT = [(-2.95, 15.81), (5.59, 15.82), (8.22, 31.48), (-0.10, 32.87)]
MID, WING, END = 10.95, 31.2, 39.42                                # half widths of the middle, up to the towers, of the whole


def floor_at(x, y=-1.5):
    """Height of the ground in the frame of the front, for the foot of doors."""
    return float(site.ground(XC + x, YF + y)) - G


def materials(k):
    k.material("wall", "#b9b1a1", pattern="ashlar", size=(0.95, 0.42), line=0.01, vary=0.08, color2="#8f8777")
    k.material("trim", "#c4bcac", vary=0.1)
    k.material("relief", "#b5ac9a", vary=0.16)
    k.material("granite", "#878684", pattern="ashlar", size=(1.2, 0.75), line=0.01, vary=0.07, rough=0.6)
    k.material("plaster", "#d6d0c3", vary=0.07)
    k.material("back", "#bdb6a6", vary=0.12)
    k.material("glass", "#222a30", rough=0.08, kind="window", pattern="panes", size=(0.72, 1.55), color2="#e8e6de", line=0.075, lit=0.6)
    k.material("shop", "#12171a", rough=0.06, kind="window", pattern="panes", size=(1.2, 2.45), color2="#26221e", line=0.09, lit=1.0)
    k.material("slate", "#494c54", rough=0.55, pattern="tiles", size=(0.32, 0.24), vary=0.1)
    k.material("flatroof", "#6b6b69", vary=0.14)
    k.material("zinc", "#808991", rough=0.45, metal=0.3, pattern="seams", size=(0.5, 0.8), line=0.02, vary=0.1)
    k.material("gold", "#c4963a", rough=0.3, metal=0.9, vary=0.1)
    k.material("dots", "#c9a04a", rough=0.4, pattern="bands", size=(0.17, 0.15), color2="#a89f8c", vary=0.08)
    k.material("mosaic", "#5f7056", rough=0.4, pattern="bands", size=(0.3, 0.12), color2="#a8843e", vary=0.25)
    k.material("white", "#e4e1d8", rough=0.5, vary=0.04)
    k.material("iron", "#1a1c1f", rough=0.5, vary=0.05)
    k.material("ironfar", "#1a1c1f", rough=0.5, pattern="lattice", size=(0.2, 0.55), line=0.04)
    k.material("dark", "#0f1113", rough=0.7)
    k.material("green", "#3f5230", rough=1.0, vary=0.3)
    k.material("lampglass", "#ffe2b0", rough=0.3, kind="light", lit=1.0)


def strip(k, a, b, w, d=0.02, mat="dots"):
    """Line of gold tesserae on the wall from a to b (x, z), w wide; the pattern runs along it."""
    if k.lod:
        return
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    u = (b - a) / L
    n = np.array([-u[1], u[0]]) * w / 2
    p = [a - n, b - n, b + n, a + n]
    with k.use(mat):
        k.mesh([[q[0], -d, q[1]] for q in p], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [0, L], [w, L], [w, 0]])


def coping(k, pts, t, y0, y1, mat="trim"):
    """Band along a curved upper edge, points from right to left (x, z): t high, from y0 (front) to y1."""
    P = np.asarray(pts, float)
    d = np.gradient(P, axis=0)
    n = np.column_stack([d[:, 1], -d[:, 0]]) / np.hypot(*d.T)[:, None]            # to the right of the way: upwards
    Q = P + n * t
    with k.use(mat):
        for i in range(len(P) - 1):
            a, b, c, e = P[i], P[i + 1], Q[i + 1], Q[i]
            k.face([(b[0], y0, b[1]), (a[0], y0, a[1]), (e[0], y0, e[1]), (c[0], y0, c[1])])
            k.face([(c[0], y0, c[1]), (e[0], y0, e[1]), (e[0], y1, e[1]), (c[0], y1, c[1])])
            k.face([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])])
            k.face([(a[0], y1, a[1]), (b[0], y1, b[1]), (c[0], y1, c[1]), (e[0], y1, e[1])])


def hood(k, x, z, w, h, d=0.4):
    """Curved cap over a window: flat arch with rolled ends."""
    if k.lod == 2:
        return
    n = k.seg(10, 4)
    t = np.linspace(-1, 1, n + 1)
    up = [(x + w / 2 * q, z + h * max(0.0, 1 - abs(q) ** 2.4)) for q in t]
    with k.use("trim"):
        p6.raised(k, [(x - w / 2, z - 0.32), (x + w / 2, z - 0.32), *up[::-1]], d)
        with k.use("relief"):
            p6.raised(k, [(x - w * 0.3, z - 0.1), (x + w * 0.3, z - 0.1), (x + w * 0.24, z + h * 0.55), (x, z + h * 0.72), (x - w * 0.24, z + h * 0.55)], d + 0.06)


def railing(k, path, h, z):
    """Wrought iron of balconies: a veil with a hand rail; real bars would cost too much on forty balconies."""
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b, z) as L, k.use("ironfar"):
            if h < k.min:
                continue
            p6.veil(k, L, 0, h)
            if not k.lod:
                with k.use("iron"):
                    k.box(L, 0.05, 0.05, L / 2, 0, h)


def round_column(k, x, y, z0, z1, r):
    """Thick half-sunk column of the front, with bands of gold and a capital of leaves."""
    with k.use("wall"):
        k.lathe([(r * 1.1, z0), (r * 1.1, z0 + 0.5), (r, z0 + 0.7), (r * 0.94, z1 - 1.1)], k.seg(10, 5), x, y, a0=170, a1=370)
    with k.use("trim"):
        k.lathe([(r * 1.04, z1 - 1.1), (r * 1.08, z1 - 0.6), (r * 1.34, z1 - 0.15), (r * 1.34, z1)], k.seg(10, 5), x, y, a0=170, a1=370, crease=20)
        if not k.lod:
            for i in range(5):                                     # leaves
                a = 200 + 140 * i / 4
                with k.at(x + r * 1.02 * math.cos(math.radians(a)), y + r * 1.02 * math.sin(math.radians(a)), z1 - 0.95, yaw=a + 90):
                    k.face([(-0.13, -0.06, 0), (0.13, -0.06, 0), (0.1, -0.22, 0.6), (-0.1, -0.22, 0.6)])
    if not k.lod:
        with k.use("dots"):
            k.lathe([(r * 1.13, z0 + 0.55), (r * 1.08, z0 + 0.95)], 10, x, y, a0=170, a1=370)


# ---- one wing -------------------------------------------------------------------------------------------------------------------------------
def wing(k):
    """Right wing from x = 10.95 to 31.2, five axes 4.15 m apart."""
    L = WING - MID
    g = min(floor_at(s * x) for s in (-1, 1) for x in (12, 21, 30))
    xs = [1.95 + 4.09 * i for i in range(5)]
    bounds = [xs[0] - 2.04 + 4.09 * i for i in range(6)]
    with k.at(MID, 0, 0):
        # shop front with canopy
        with k.use("granite"):
            k.wall(L, 2.0 - g + 1.5, [rect(L / 2, g - 1.5, L - 1.5, 6, fill="open")], 0.8, z=g - 1.5)
        with k.use("wall"):
            k.wall(L, 8.0 - 2.0, [rect(L / 2, 1.0, L - 1.5, 6.6, fill="open")], 0.8, z=2.0)
        with k.at(0, 0.8, 0), k.use("shop"):
            k.mesh([[0.75, 0, g - 1.5], [L - 0.75, 0, g - 1.5], [L - 0.75, 0, 7.6], [0.75, 0, 7.6]], [[0, 1, 2], [0, 2, 3]], uv=[[0, g - 1.5], [L - 1.5, g - 1.5], [L - 1.5, 7.6], [0, 7.6]], aux=0.3)
        with k.use("dark"):
            for i in range(6):
                k.box(0.34, 0.5, 9.1 - g, 0.75 + (L - 1.5) * i / 5, 0.62, g - 1.5)
            for z in (4.9, 2.45):
                k.box(L - 1.5, 0.2, 0.16, L / 2, 0.72, z, bottom=True)
            k.box(L - 0.6, 1.75, 0.3, L / 2, -0.55, 7.75, bottom=True)
        railing(k, [(0.35, 0), (0.35, -1.38), (L - 0.35, -1.38), (L - 0.35, 0)], 1.05, 8.05)
        # wall with three rows of windows
        op = []
        for x in xs:
            op += [segmental(x, 8.5, 1.55, 3.55, 0.35, n=k.seg(8, 4)), rect(x, 14.4, 1.45, 2.3), arched(x, 18.9, 1.45, 2.35, n=k.seg(10, 5))]
        with k.use("wall"):
            k.wall(L, 23.3 - 8.0, op, 0.3, z=8.0)
        with k.use("trim"):
            for i, x in enumerate(xs):
                if k.lod < 2:
                    p6.raised(k, arched(x, 18.9, 2.25, 2.95, n=k.seg(12, 5))[0].difference(arched(x, 18.8, 1.45, 2.45, n=k.seg(12, 5))[0]), 0.13)
                    k.box(1.85, 0.42, 0.16, x, -0.21, 18.62, bottom=True)
                    if not k.lod:
                        railing(k, [(x - 0.85, 0), (x - 0.85, -0.36), (x + 0.85, -0.36), (x + 0.85, 0)], 0.42, 18.78)
                        p6.raised(k, [(x - 0.95, 16.75), (x + 0.95, 16.75), (x + 0.75, 17.3), (x + 0.25, 17.35), (x, 17.75), (x - 0.25, 17.35), (x - 0.75, 17.3)], 0.12)
                        k.box(1.7, 0.2, 0.12, x, -0.1, 14.26, bottom=True)
                if i % 2 == 0:
                    hood(k, x, 13.0, 2.7, 0.95)
                elif k.lod < 2:
                    with k.use("relief"):                          # vase with garlands
                        k.lathe([(0.2, 0), (0.42, 0.25), (0.28, 0.45), (0.5, 0.95), (0.34, 1.3), (0, 1.35)], 8, x, -0.05, 12.6)
                        if not k.lod:
                            for s in (-1, 1):
                                k.tube([(x + s * 0.5, -0.12, 13.6), (x + s * 1.0, -0.16, 13.25), (x + s * 1.5, -0.12, 13.7)], [0.1, 0.17, 0.09], 4)
        # frieze of figures between the windows of the first floor
        if k.lod < 2:
            with k.use("relief"):
                for i, x in enumerate(bounds[1:-1]):
                    for j, s in enumerate((-1, 1)):
                        with k.at(x + s * 0.48, -0.02, 12.0, scale=(1.0, 0.75, 1.0)):
                            k.statue(2.25 - 0.25 * ((i + j) % 2), ("robe", "standing", "raised")[(2 * i + j) % 3], yaw=s * (25 - 10 * (i % 2)), tris=190)
                for x in bounds[1:-1]:
                    k.box(1.7, 0.42, 0.25, x, -0.2, 11.78, bottom=True)
        loggia(k, L, xs, bounds)
    # slate roof with round dormers and an iron crest
    with k.at(MID, 0, 0):
        with k.use("glass"):
            k.mesh([[0, 0.85, 28.0], [L, 0.85, 28.0], [L, 0.85, 29.1], [0, 0.85, 29.1]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [L, 0], [L, 1.1], [0, 1.1]], aux=0.8)
        for i in range(3):
            x = L / 2 + (i - 1) * 5.6
            z = 31.3
            y = 0.6 + (z - 29.1) * 3.6 / 5.0
            if k.lod < 2:
                with k.at(x, y - 0.35, z, pitch=90):
                    with k.use("zinc"):
                        k.lathe([(0.62, -0.9), (0.62, 0.15), (0.4, 0.12)], 12)
                    with k.use("dark"):
                        k.lathe([(0.41, 0.1), (0, 0.101)], 12)
        crest(k, (0.3, 4.2), (L - 0.4, 4.2), 34.1)


def crest(k, a, b, z, h=0.95):
    """Iron lace on a ridge."""
    if k.lod == 2:
        return
    with k.along(a, b, z) as L, k.nocollide():
        with k.use("ironfar"):
            p6.veil(k, L, 0, h * 0.5)
        with k.use("iron"):
            n = max(1, round(L / 2.8))
            for i in range(n + 1):
                x = L * i / n
                k.box(0.07, 0.07, h, x, 0, 0)
                if i < n and not k.lod:
                    for s in (0.25, 0.5, 0.75):
                        k.beam((x + L / n * (s - 0.25), 0, h * 0.5), (x + L / n * s, 0, h * (0.95 if s == 0.5 else 0.7)), 0.04); k.beam((x + L / n * (s + 0.25), 0, h * 0.5), (x + L / n * s, 0, h * (0.95 if s == 0.5 else 0.7)), 0.04)


def loggia(k, L, xs, bounds):
    """Open gallery under the roof: pairs of short columns with shields at their feet, white wall behind, wavy parapet."""
    z0, z1, dep = 23.3, 26.4, 1.35
    with k.use("white"):
        op = [rect(x + s * 0.66, 24.2, 0.85, 1.85) for x in xs for s in (-1, 1)]
        with k.at(0, dep, 0):
            k.wall(L, z1 - z0, op, 0.12, z=z0)
        if k.lod < 2:
            k.face([(0, 0, z0 + 0.35), (L, 0, z0 + 0.35), (L, dep, z0 + 0.35), (0, dep, z0 + 0.35)])
            k.face([(0, dep, z1), (L, dep, z1), (L, 0, z1), (0, 0, z1)])
    with k.use("trim"):
        pts = [(0, z0)] + [(L, z0)]
        up = []
        for i in range(5):
            a, b = bounds[i], bounds[i + 1]
            up += [(max(a, 0) + 0.02, 24.35), (a + 0.62, 24.3), (a + 0.8, 23.85), (b - 0.8, 23.85), (b - 0.62, 24.3)]
        k.plate(shapely.Polygon(pts + [(L, 24.35)] + up[::-1]), 0.3) if k.lod < 2 else k.wall(L, 0.6, [], z=z0)
        for i, x in enumerate(bounds):
            for s in (-1, 1):
                if (i == 0 and s < 0) or (i == 5 and s > 0) or k.lod == 2:
                    continue
                cx = min(max(x + s * 0.38, 0.25), L - 0.25)
                k.lathe([(0.24, 24.3), (0.2, 24.45), (0.18, 25.7), (0.24, 25.8), (0.3, 26.1), (0.36, 26.4)], 10, cx, 0.2, crease=50)
                if not k.lod:
                    k.box(0.62, 0.62, 0.14, cx, 0.2, 26.26, bottom=True)
            if 0 < i < 5 and k.lod < 2:
                p6.raised(k, [(x - 0.6, 24.25), (x - 0.62, 23.4), (x - 0.35, 22.75), (x, 22.45), (x + 0.35, 22.75), (x + 0.62, 23.4), (x + 0.6, 24.25)], 0.22)
                k.sphere(0.3, x, -0.2, 23.6, 8, 1.3)
        k.box(L, dep + 0.35, 0.9, L / 2, dep / 2 - 0.17, z1, bottom=True)
        k.sweep([(0, 0), (0.12, 0.06), (0.2, 0.2), (0.24, 0.3), (0, 0.36)], [(0, -0.35), (L, -0.35)], z=27.05)
        up = [(0, 28.25)]
        for i, x in enumerate(bounds):
            up += [(q, z) for q, z in ((x - 0.95, 28.12), (x - 0.42, 28.7), (x, 28.95), (x + 0.42, 28.7), (x + 0.95, 28.12)) if 0.05 < q < L - 0.05]
        up += [(L, 28.25)]
        with k.at(0, -0.1, 0):
            k.plate(shapely.Polygon([(0, 27.3), (L, 27.3), *up[::-1]]), 0.32) if k.lod < 2 else k.wall(L, 1.1, [], z=27.3)
            if not k.lod:
                for x in bounds[1:-1]:
                    k.box(0.5, 0.36, 1.2, x, -0.1, 27.5)
    with k.at(0, -0.35, 0):
        strip(k, (0.1, 26.78), (L - 0.1, 26.78), 0.2)


# ---- the middle -----------------------------------------------------------------------------------------------------------------------------
GABLE = [(10.95, 29.2), (9.9, 29.15), (8.9, 29.3), (7.9, 29.75), (7.1, 30.35), (6.5, 31.05), (6.05, 31.9), (5.8, 32.5), (5.35, 32.85), (4.4, 33.1), (3.4, 33.65), (2.4, 34.4), (1.7, 34.75), (1.25, 35.2), (0.95, 35.9), (0.5, 36.3), (0.0, 36.45)]


def bay(k, x0, x1, z0, z1, rows, d=0.5):
    """Shallow bow window between two columns: three facets; rows: [(foot, height, kind)]."""
    w = x1 - x0
    pts = [(x0, 0.0), (x0 + 0.24 * w, -d), (x1 - 0.24 * w, -d), (x1, 0.0)]
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        with k.along(a, b) as L:
            op = []
            for foot, h, kind in rows:
                if i != 1:
                    op.append(rect(L / 2, foot, 0.56, h if kind != "arch" else h * 0.76))
                elif kind == "arch":
                    op.append(arched(L / 2, foot, min(1.55, L * 0.7), h, n=k.seg(10, 5)))
                else:
                    op += [rect(L / 2 + s * L * 0.24, foot, min(0.6, L * 0.27), h) for s in (-1, 1)]
            with k.use("trim"):
                k.wall(L, z1 - z0, op, 0.16, z=z0)
            if not k.lod and len(rows) > 1:                        # gilded panels between the storeys
                z = rows[0][0] + rows[0][1] + 0.35
                for u in ((-0.3, 0, 0.3) if i == 1 else (0,)):
                    with k.use("dots"):
                        k.box(0.3, 0.05, 1.15, L / 2 + u * L * 0.8, -0.02, z, bottom=True)
    with k.use("trim"):
        k.flat(shapely.Polygon(pts), z1); k.flat(shapely.Polygon(pts), z0, up=False)


def middle(k):
    g = min(floor_at(s * x) for s in (-1, 1) for x in (0, 7.6, 10))
    arch = arched(0, g - 1.5, 5.95, 7.95 - g + 1.5, fill="open", n=k.seg(22, 8))
    sides = [arched(s * 7.6, g - 1.5, 3.6, 7.8 - g + 1.5, fill="open", n=k.seg(16, 7)) for s in (-1, 1)]
    first = [segmental(0, 9.95, 1.8, 2.6, 0.25, n=k.seg(6, 3)), rect(-1.62, 10.0, 0.66, 2.15), rect(1.62, 10.0, 0.66, 2.15)] + [segmental(s * 7.55, 9.95, 2.0, 2.6, 0.25, n=k.seg(6, 3)) for s in (-1, 1)]
    niche = arched(0, 14.75, 6.7, 27.9 - 14.75, fill="open", n=k.seg(24, 9))
    attic = [rect(s * 7.6, 23.95, 1.5, 2.05) for s in (-1, 1)]
    with k.use("granite"):
        k.wall(2 * MID, 2.0 - g + 1.5, [arch] + sides, 1.2, x=-MID, z=g - 1.5)
        for a, b in ((-MID, -9.45), (-5.75, -3.05), (3.05, 5.75), (9.45, MID)):
            k.box(b - a, 0.3, 3.4 - g, (a + b) / 2, -0.15, g - 1.5)
    with k.use("wall"):
        k.wall(2 * MID, 9.0 - 2.0, [arch] + sides, 1.2, x=-MID, z=2.0); k.wall(2 * MID, 14.75 - 9.0, first, 0.35, x=-MID, z=9.0)
        shape = shapely.Polygon([(-MID, 14.75), (MID, 14.75), *GABLE, *[(-x, z) for x, z in GABLE[::-1][1:]]])
        k.wall(0, 0, ([niche] if k.lod < 2 else []) + attic, 0.35, outline=shape)
        k.face([(x, 0.7, z) for x, z in [(-MID, 28.0), *[(-x, z) for x, z in GABLE], *GABLE[::-1][1:], (MID, 28.0)]])
    curve = GABLE + [(-x, z) for x, z in GABLE[::-1][1:]]
    if k.lod < 2:
        coping(k, curve if not k.lod else curve[::2], 0.26, -0.32, 0.85)
        if not k.lod:
            for a, b in zip(curve[:-1], curve[1:]):
                strip(k, (a[0], a[1] - 0.35), (b[0], b[1] - 0.35), 0.14)
    gates(k, g)
    # frames of the arches, gold studs
    with k.use("trim"):
        if k.lod < 2:
            p6.raised(k, arched(0, g - 0.5, 6.75, 8.35 - g + 0.5, n=k.seg(22, 8))[0].difference(arched(0, g - 1.6, 5.95, 7.95 - g + 1.6, n=k.seg(22, 8))[0]), 0.12)
            p6.raised(k, arched(0, 14.75, 8.2, 14.05, n=k.seg(24, 9))[0].difference(arched(0, 14.0, 6.7, 13.9, n=k.seg(24, 9))[0]), 0.35)
            p6.raised(k, arched(0, 22.9, 9.4, 6.6, n=k.seg(24, 9))[0].difference(arched(0, 22.0, 8.2, 6.8, n=k.seg(24, 9))[0]), 0.14)
    if not k.lod:
        with k.use("gold"):
            for cx, r, zc in ((0, 3.85, 4.95), (-7.6, 2.4, 6.0), (7.6, 2.4, 6.0)):
                for a in np.linspace(10, 170, 15 if cx == 0 else 11):
                    k.box(0.2, 0.05, 0.2, cx + r * math.cos(math.radians(a)), -0.02, zc + r * math.sin(math.radians(a)) - 0.1, bottom=True)
    inner_niche(k)
    # side strips: columns, bow windows, cornice, terrace with herms
    for s in k.mirrored("x"):
        for x in (4.78, 10.3):
            round_column(k, x, -0.1, 11.6, 20.75, 0.62)
            if k.lod < 2:
                with k.use("trim"):
                    k.box(1.7, 0.9, 0.35, x, -0.42, 11.3, bottom=True); k.sphere(0.32, x, -0.1, 9.9, 8, 1.0)
        bay(k, 5.42, 9.68, 14.3, 21.7, [(14.7, 2.4, "pair"), (19.1, 2.45, "arch")])
        hood(k, 7.55, 13.1, 3.2, 1.0, 0.5)
        path = [(3.85, 0.0), (3.85, -0.85), (MID, -0.85), (MID, 0.0)]
        with k.use("trim"):
            k.prism([(3.85, 0), (3.85, -0.85), (MID, -0.85), (MID, 0)], 20.75, 22.2, top=False, bottom=True)
            p6.big_cornice(k, path, 21.75, 1.15, 0.75, 0.55, dentil=None, w=0.22)
            k.flat([(3.6, 0), (3.6, -1.3), (MID + 0.2, -1.3), (MID + 0.2, 0)], 22.92)
            if k.lod < 2:
                top = [(MID, 24.9), (MID - 0.6, 24.9), (MID - 1.1, 24.0), (9.2, 23.75), (6.0, 23.75), (5.4, 24.0), (4.9, 24.9), (4.3, 24.9)]
                with k.at(0, -1.1, 0):
                    k.plate([(4.3, 22.9), (MID, 22.9), *top], 0.25)
                for x in (4.72, 10.4):                             # herms: tapering post with a bust
                    k.frustum(shapely.box(x - 0.42, -1.45, x + 0.42, -0.6), 2.3, 1.25, 22.9)
                    with k.use("relief"):
                        with k.at(x, -1.0, 23.35, yaw=0):
                            k.blobs([(0, 0, 3.75, 0.23, 0.26, 0.3), ("cap", 0, 0.02, 3.2, 0, 0, 3.55, 0.15, 0.14), (0, 0.02, 2.75, 0.52, 0.3, 0.45), (0, 0, 2.2, 0.42, 0.3, 0.5), ("cap", -0.5, 0, 2.95, -0.45, -0.25, 2.2, 0.15, 0.12), ("cap", 0.5, 0, 2.95, 0.15, -0.35, 2.4, 0.15, 0.12), (0, 0.05, 3.85, 0.29, 0.3, 0.24)], 0.09, tris=420)
                k.sphere(0.14, 7.6, -1.0, 23.9, 6)
        # obelisk at the end of the gable and the curved fire wall behind it
        with k.use("trim"):
            with k.at(10.4, 0, 0):
                k.box(1.15, 1.1, 1.3, 0, 0.2, 29.0); p6.obelisk(k, 2.6, 0.95, 0, 0.2, 30.2)
                if not k.lod:
                    k.sphere(0.24, 0, -0.35, 30.6, 6); strip(k, (0, 24.95), (0, 29.0), 0.2)
        with k.use("trim"):
            with k.at(10.7, 0, 0, yaw=90):                         # plate stands across the front
                wallp = [(0.6, 28.5), (6.4, 28.5), (6.4, 35.7), (5.0, 36.0), (4.5, 35.9), (4.35, 35.2), (3.4, 33.9), (2.5, 33.0), (1.7, 32.0), (1.1, 31.6), (0.6, 31.7)]
                k.plate(wallp, 0.55)
        if not k.lod:
            strip(k, (4.72, 29.9), (4.72, 32.4), 0.14); strip(k, (2.45, 30.6), (2.45, 33.3), 0.14); strip(k, (6.9, 26.6), (6.9, 29.9), 0.1); strip(k, (8.4, 26.6), (8.4, 29.0), 0.1)
    # gable: golden niche with the bust of Sir Thomas Gresham, swans, name scroll
    if k.lod < 2:
        with k.use("gold"):
            p6.raised(k, arched(0, 30.9, 1.65, 1.95, n=k.seg(12, 6))[0], 0.03)
        with k.use("relief"):
            k.blobs([(0, -0.25, 32.0, 0.25, 0.28, 0.33), (0, -0.15, 31.45, 0.5, 0.25, 0.35), (0, -0.2, 32.25, 0.34, 0.33, 0.12), (0, -0.05, 31.0, 0.55, 0.25, 0.4)], 0.09, tris=400)
            k.box(0.9, 0.5, 1.6, 0, -0.2, 28.8, bottom=True)
            if not k.lod:
                for s in (-1, 1):
                    k.tube([(s * 0.1, -0.4, 30.5), (s * 0.55, -0.45, 30.65), (s * 0.8, -0.4, 30.3), (s * 0.5, -0.4, 29.95), (s * 0.05, -0.45, 30.15)], 0.13, 6)
                    k.tube([(s * 0.6, -0.12, 33.7), (s * 1.6, -0.15, 33.95), (s * 2.3, -0.1, 33.6), (s * 1.9, -0.1, 33.2)], 0.14, 6)
                p6.raised(k, [(-1.7, 33.3), (1.7, 33.3), (1.5, 34.05), (0, 34.3), (-1.5, 34.05)], 0.14)
                with k.use("gold"):
                    p6.letters(k, "GRESHAM", 0, 33.45, 0.42, 0.17, 2.4)
                for s in (-1, 1):
                    k.sphere(0.5, s * 3.6, 0.0, 32.6, 8, 0.6); k.sphere(0.34, s * 0.9, 0.02, 35.0, 8, 1.2)
                k.sphere(0.5, 0, 0.0, 35.4, 8, 1.1)
    # steep roof of the middle with two chimneys
    base = np.array([(-9.75, 0.75), (9.75, 0.75), (9.75, 13.5), (-9.75, 13.5)])
    top = np.array([(-3.1, 5.2), (3.1, 5.2), (3.1, 9.0), (-3.1, 9.0)])
    with k.use("slate"):
        for i in range(4):
            j = (i + 1) % 4
            k.face([(*base[i], 29.2), (*base[j], 29.2), (*top[j], 39.5), (*top[i], 39.5)])
        k.flat(top, 39.5)
        a, b = -10.2, 10.2                                         # lower roof beside it, between the fire walls
        k.face([(a, 0.7, 29.2), (b, 0.7, 29.2), (b, 4.9, 35.0), (a, 4.9, 35.0)]); k.face([(b, 9.5, 35.0), (b, 4.9, 35.0), (b, 4.9, 33.0), (b, 9.5, 33.0)][::-1])
        k.flat([(a, 4.9), (b, 4.9), (b, 12.0), (a, 12.0)], 35.0)
        k.face([(a, 12.0, 33.0), (a, 4.9, 33.0), (a, 4.9, 35.0), (a, 12.0, 35.0)]); k.face([(b, 4.9, 33.0), (b, 12.0, 33.0), (b, 12.0, 35.0), (b, 4.9, 35.0)]); k.face([(b, 12.0, 33.0), (a, 12.0, 33.0), (a, 12.0, 35.0), (b, 12.0, 35.0)])
    with k.use("dark"):
        for s in (-1, 1):
            k.box(0.95, 1.6, 3.6, s * 3.2, 6.2, 38.0); k.box(1.2, 1.9, 0.25, s * 3.2, 6.2, 41.6, bottom=True)
            if k.lod < 2:
                k.lathe([(0.5, 41.85), (0.3, 42.2), (0.12, 42.6), (0.05, 43.2)], 8, s * 3.2, 6.2)
    crest(k, (-2.7, 5.2), (2.7, 5.2), 39.5)
    for s in k.mirrored("x"):
        crest(k, (7.0, 4.9), (10.2, 4.9), 35.0)


def gates(k, g):
    """Glass behind the three arches of the middle, iron gate and canopy over the entrance."""
    with k.at(0, 1.2, 0), k.use("shop"):
        for x, w in ((0, 5.95), (-7.6, 3.6), (7.6, 3.6)):
            z0, z1 = g - 1.5, 7.95
            k.mesh([[x - w / 2 - 0.1, 0, z0], [x + w / 2 + 0.1, 0, z0], [x + w / 2 + 0.1, 0, z1], [x - w / 2 - 0.1, 0, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[0, z0], [w, z0], [w, z1], [0, z1]], aux=0.2)
    if k.lod < 2:
        with k.at(0, 1.05, 0), k.use("dark"):
            for x, w in ((0, 5.95), (-7.6, 3.6), (7.6, 3.6)):
                k.box(w, 0.25, 0.55, x, 0, 4.9, bottom=True)
                for u in ((-0.5, -0.17, 0.17, 0.5) if w > 4 else (-0.5, 0, 0.5)):
                    k.box(0.14, 0.2, 5.0 - g, x + u * w, 0, g - 0.1)
            z = floor_at(0)
            with k.at(0, -1.9, 3.7):                               # curved glass canopy
                pts = [(-2.75, 0.8), (-2.75, 0.2), (-1.7, -1.1), (0, -1.6), (1.7, -1.1), (2.75, 0.2), (2.75, 0.8)]
                k.prism(pts, 0, 0.12, bottom=True)
        for s in (-1, 1):
            k.lamp(s * 1.8, 0.2, 3.4, 10); k.lamp(s * 7.6, 0.2, 5.5, 8)


def inner_niche(k):
    """Wall at the back of the great niche: three rows of windows, balcony, mosaic border."""
    dep = 1.7
    if k.lod == 2:
        with k.at(0, -0.02, 0), k.use("glass"):
            k.mesh([[-1.9, 0, 15.0], [1.9, 0, 15.0], [1.9, 0, 26.0], [-1.9, 0, 26.0]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [3.8, 0], [3.8, 11], [0, 11]], aux=0.4)
        return
    shape = arched(0, 14.75, 6.7, 27.9 - 14.75, n=k.seg(24, 9))[0]
    with k.use("mosaic"):                                          # reveal of the arch
        c = np.asarray(shapely.geometry.polygon.orient(shape).exterior.coords)
        for a, b in zip(c[:-1], c[1:]):
            if a[1] < 14.8 and b[1] < 14.8:
                continue
            L = math.dist(a, b)
            k.mesh([[a[0], 0.35, a[1]], [b[0], 0.35, b[1]], [b[0], dep, b[1]], [a[0], dep, a[1]]], [[0, 1, 2], [0, 2, 3]], uv=[[0, a[1]], [0, b[1]], [1.3, b[1]], [1.3, a[1]]])
    with k.at(0, dep, 0):
        op = [rect(0, 14.95, 1.4, 2.3), rect(-1.9, 14.95, 0.68, 2.3), rect(1.9, 14.95, 0.68, 2.3), arched(0, 19.35, 1.5, 2.4, n=k.seg(10, 5)), rect(-1.88, 19.3, 0.78, 1.75), rect(1.88, 19.3, 0.78, 1.75),
              segmental(0, 23.2, 1.45, 2.8, 0.2, n=k.seg(6, 3)), segmental(-1.93, 23.2, 0.92, 2.1, 0.25, n=k.seg(6, 3)), segmental(1.93, 23.2, 0.92, 2.1, 0.25, n=k.seg(6, 3))]
        with k.use("wall"):
            k.wall(0, 0, op, 0.22, outline=shape)
        if not k.lod:
            n = 14
            ring = [(2.72, 15.0), (2.72, 24.55)] + [(2.72 * math.cos(t), 24.55 + 2.72 * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)[1:]] + [(-2.72, 15.0)]
            for a, b in zip(ring[:-1], ring[1:]):
                strip(k, a, b, 0.2, 0.03)
        with k.use("trim"):
            pts = [(-1.5, 0), (-1.2, -0.75), (1.2, -0.75), (1.5, 0)]                    # balcony of the second floor
            k.prism(pts, 17.9, 19.0, bottom=True)
            k.prism([(-1.1, 0), (-0.8, -0.45), (0.8, -0.45), (1.1, 0)], 17.4, 17.9, top=False, bottom=True)
            if not k.lod:
                for s in (-1, 1):
                    k.lathe([(0.17, 19.0), (0.15, 21.7), (0.26, 22.2)], 9, s * 1.15, -0.35)
            k.sweep([(0, 0), (0.1, 0.1), (0.5, 0.4), (0.55, 0.7), (0, 0.8)], [(-2.45, 0), (-1.5, -0.35), (1.5, -0.35), (2.45, 0)], z=22.1)
        if not k.lod:
            for z, h in ((23.2, 1.0), (15.0, 1.0)):
                with k.at(0, -0.1 if z > 20 else -0.4, 0):
                    railing(k, [(-2.4, 0), (2.4, 0)], h * 0.6, z)
    with k.use("trim"):                                            # sill in front with box trees
        k.box(6.7, 0.4, 0.95, 0, 0.35, 14.7)
        k.face([(-3.35, 0.3, 14.76), (3.35, 0.3, 14.76), (3.35, dep, 14.76), (-3.35, dep, 14.76)])
        if not k.lod:
            for s in (-1, 1):
                with k.use("green"):
                    k.sphere(0.42, s * 2.45, 0.75, 16.1, 9)
        # cap over the window of the first floor with two seated figures
        shape = [(-3.1, 12.5), (3.1, 12.5), (2.9, 13.1), (1.9, 13.4), (1.45, 14.1), (0.8, 14.7), (0, 14.95), (-0.8, 14.7), (-1.45, 14.1), (-1.9, 13.4), (-2.9, 13.1)]
        p6.raised(k, shape, 0.5)
        with k.use("relief"):
            p6.raised(k, [(-1.0, 13.0), (1.0, 13.0), (0.7, 13.7), (0, 14.05), (-0.7, 13.7)], 0.6)
            for s in k.mirrored("x"):
                k.statue(1.75, "seated", 1.75, -0.45, 13.35, yaw=55, tris=300)


# ---- corner towers --------------------------------------------------------------------------------------------------------------------------
def tower_face(k, w, g):
    """Lower part of a corner tower, one face of width w, middle at x = 0."""
    a = w / 2
    arch = arched(0, g - 1.5, min(4.3, w - 3.4), 7.8 - g + 1.5, fill="open", n=k.seg(16, 7))
    with k.use("granite"):
        k.wall(w, 2.0 - g + 1.5, [arch], 0.8, x=-a, z=g - 1.5)
        for s in (-1, 1):
            ww = a - arch[0].bounds[2]
            k.box(ww, 0.25, 3.3 - g, s * (a - ww / 2), -0.12, g - 1.5)
    with k.use("wall"):
        k.wall(w, 9.0 - 2.0, [arch], 0.8, x=-a, z=2.0); k.wall(w, 22.1 - 9.0, [segmental(0, 9.95, 2.1, 2.5, 0.25, n=k.seg(6, 3))], 0.35, x=-a, z=9.0)
    with k.at(0, 0.8, 0), k.use("shop"):
        b = arch[0].bounds[2] + 0.1
        k.mesh([[-b, 0, g - 1.5], [b, 0, g - 1.5], [b, 0, 7.8], [-b, 0, 7.8]], [[0, 1, 2], [0, 2, 3]], uv=[[0, g - 1.5], [2 * b, g - 1.5], [2 * b, 7.8], [0, 7.8]], aux=0.6)
    if k.lod < 2:
        with k.use("dark"):
            k.box(2 * b, 0.2, 0.45, 0, 0.7, 4.9, bottom=True)
        with k.use("trim"):
            r = arch[0].bounds[2]
            p6.raised(k, arched(0, g - 0.5, 2 * r + 0.7, 8.15 - g + 0.5, n=k.seg(16, 7))[0].difference(arched(0, g - 1.6, 2 * r, 7.8 - g + 1.6, n=k.seg(16, 7))[0]), 0.1)
    hood(k, 0, 13.0, 3.4, 1.0, 0.5)
    for s in (-1, 1):
        round_column(k, s * (a - 1.0), -0.05, 11.6, 20.75, 0.56)
    bay(k, -a + 1.7, a - 1.7, 14.3, 21.7, [(14.7, 2.4, "pair"), (19.1, 2.4, "arch")], 0.45)
    if not k.lod:
        with k.use("trim"):
            k.prism([(-1.35, -0.4), (-1.05, -1.0), (1.05, -1.0), (1.35, -0.4)], 18.0, 19.0, bottom=True)


def tower(k, outer):
    """Corner tower, 8.2 x 7.8 m; origin in its middle at the level of the gate. outer: x direction of the free side (+1)."""
    w, d = END - WING, 7.8
    a, b = w / 2, d / 2
    gs = [floor_at(s * 35, -1.0) for s in (-1, 1)]
    g = min(gs)
    with k.at(0, -b, 0):
        tower_face(k, w, g)
    with k.at(a, 0, 0, yaw=90):
        tower_face(k, d, g)
    path = [(-a, b), (-a, -b), (a, -b), (a, b), (-a, b)]
    with k.use("trim"):
        with k.at():
            k.prism(shapely.box(-a - 0.0, -b - 0.55, a + 0.55, b), 20.75, 22.2, top=False, bottom=True)
        p6.big_cornice(k, [(-a, b), (-a, -b - 0.5), (a + 0.5, -b - 0.5), (a + 0.5, b)], 21.75, 1.15, 0.85, 0.55, dentil=None, w=0.22)
        k.flat(shapely.box(-a, -b - 1.2, a + 1.2, b), 22.93)
        if k.lod < 2:
            for p, q in (((-a, -b - 1.05), (a + 1.05, -b - 1.05)), ((a + 1.05, -b - 1.05), (a + 1.05, b))):
                with k.along(p, q) as L:
                    top = [(L, 24.3), (L - 0.7, 24.3), (L - 1.3, 23.65), (L * 0.62, 23.5), (L * 0.55, 23.75), (L * 0.45, 23.75), (L * 0.38, 23.5), (1.3, 23.65), (0.7, 24.3), (0, 24.3)]
                    k.plate([(0, 22.9), (L, 22.9), *top], 0.25)
    # set-back upper storey with a gable on each side
    c = 3.15
    prof = [(c, 32.1), (2.75, 32.25), (2.45, 32.7), (2.1, 33.25), (1.6, 33.6), (1.1, 34.15), (0.85, 34.9), (0.6, 35.5), (0.25, 35.8), (0, 35.9)]
    curve = prof + [(-x, z) for x, z in prof[::-1][1:]]
    for i, q in enumerate(k.ring(4, 0, -90)):
        with k.at(0, -c - 0.25, 0):
            op = [arched(0, 23.8, 3.4, 2.75, n=k.seg(12, 5))]
            with k.use("wall"):
                k.wall(0, 0, op if k.lod < 2 else [], 0.4, outline=shapely.Polygon([(-c, 22.9), (c, 22.9), *curve]))
            if k.lod < 2:
                coping(k, curve if not k.lod else curve[::3], 0.2, -0.22, 0.6)
                with k.use("trim"):
                    p6.raised(k, arched(0, 23.8, 4.4, 3.3, n=k.seg(12, 5))[0].difference(arched(0, 23.7, 3.4, 2.85, n=k.seg(12, 5))[0]), 0.14)
                    for s in (-1, 1):
                        k.box(0.3, 0.3, 2.5, s * 0.72, 0.2, 23.8)
                    k.box(2 * c, 0.3, 0.3, 0, -0.1, 27.1, bottom=True)
                    hood(k, 0, 27.0, 2.4, 0.55, 0.45)
                    if not k.lod:
                        for u in (-1, 1):
                            k.box(0.18, 0.12, 3.2, u * 1.25, -0.06, 28.0, bottom=True)
                            strip(k, (u * 1.05, 28.0), (u * 1.05, 31.2), 0.12)
                    with k.use("relief"):
                        if i in (0, 1, 3):
                            with k.at(0, 0.0, 27.6, scale=(1.0, 0.8, 1.0)):
                                k.statue(3.3, "robe", tris=360 if i < 2 else 160)
                        with k.at(0, -0.05, 33.4, pitch=90):       # wreath in the gable
                            k.lathe([(0.55, 0), (0.62, 0.12), (0.42, 0.2), (0.3, 0.05), (0, 0.12)], 14)
                        for s in (-1, 1):
                            k.sphere(0.36, s * 0.85, 0.0, 32.5, 7, 0.8)
    # four pinnacles
    for sx in (-1, 1):
        for sy in (-1, 1):
            with k.at(sx * (c + 0.25), sy * (c + 0.25), 0):
                e = 0.78
                with k.use("wall"):
                    k.frustum(shapely.box(-e - 0.15, -e - 0.15, e + 0.15, e + 0.15), 4.4, 0.9, 22.9)
                    k.box(1.5, 1.5, 5.4, 0, 0, 27.3)
                with k.use("trim"):
                    k.box(1.75, 1.75, 0.3, 0, 0, 27.2, bottom=True); k.box(1.62, 1.62, 0.25, 0, 0, 30.7, bottom=True)
                    if k.lod < 2:
                        k.box(1.72, 1.72, 0.3, 0, 0, 32.6, bottom=True); k.box(1.35, 1.35, 1.1, 0, 0, 32.9)
                        k.box(1.5, 1.5, 0.22, 0, 0, 34.0, bottom=True); k.box(1.1, 1.1, 0.5, 0, 0, 34.2)
                        k.lathe([(0.62, 34.7), (0.6, 36.2), (0.72, 36.4), (0.24, 37.05), (0.4, 37.4), (0.0, 37.85)], 8, crease=60)
                        with k.use("relief"):
                            for q in k.ring(4, 0.52, 0):           # four maidens round the top
                                if k.lod:
                                    k.box(0.4, 0.4, 1.4, 0, 0, 34.7)
                                else:
                                    k.lathe([(0.3, 34.65), (0.24, 35.2), (0.27, 35.65), (0.1, 35.8), (0.2, 36.05), (0, 36.28)], 5, crease=80)
                    else:
                        k.box(1.2, 1.2, 4.8, 0, 0, 32.7)
                if not k.lod:
                    for q in k.ring(4, 0.76, 0):
                        strip(k, (-0.28, 27.8), (-0.28, 30.5), 0.12); strip(k, (0.28, 27.8), (0.28, 30.5), 0.12); strip(k, (0, 31.0), (0, 32.4), 0.16)
    # drum with oval windows and the scalloped dome
    with k.use("trim"):
        k.lathe([(2.5, 31.0), (2.5, 36.9), (2.78, 37.2), (2.78, 37.5), (2.6, 37.55)], k.seg(20, 8))
        if k.lod < 2:
            for q in k.ring(8, 2.5, 22.5):
                with k.at(0, 0, 36.2, pitch=90, scale=(1.35, 0.8, 1)), k.use("dark"):
                    k.lathe([(0.36, 0.015), (0, 0.02)], 8)
                strip(k, (0.9, 32.6), (0.9, 35.6), 0.14)
    with k.use("zinc"):
        k.lathe([(2.75, 37.4), (2.72, 37.95), (2.5, 38.65), (2.0, 39.4), (1.3, 40.1), (0.72, 40.75), (0.3, 41.6), (0.1, 42.6)], k.seg(20, 8), crease=60)
    with k.use("iron"):
        k.lathe([(0.06, 42.5), (0.03, 44.4)], 6)
        if not k.lod:
            for q in k.ring(8, 0.5, 0):
                k.box(0.4, 0.08, 0.1, 0, 0, 42.55, bottom=True)
            for q in k.ring(4, 0.25, 0):
                k.box(0.05, 0.5, 0.05, 0, 0, 42.57, bottom=True)


# ---- side streets, back, roofs --------------------------------------------------------------------------------------------------------------
def side(k, p, q, plain=False):
    """Front to a side street from p to q (outside on the right): shops, four storeys, attic."""
    with k.along(p, q) as L:
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        d = np.subtract(q, p) / L
        n = np.array([d[1], -d[0]])
        gs = [floor_at(*(np.array(p) + d * L * t + n * 1.2)) for t in (0.05, 0.5, 0.95)]
        g = min(gs)
        if plain:
            with k.use("back"):
                k.wall(L, 27.3 - g + 1.5, [], z=g - 1.5)
            return
        m = max(2, round(L / 4.1))
        s = L / m
        xs = [s * (i + 0.5) for i in range(m)]
        op, low = [], []
        for x in xs:
            low.append(arched(x, max(gs) - 0.2, 2.6, 6.6 - max(gs), n=k.seg(10, 5)))
            op += [segmental(x, 9.6, 1.5, 2.5, 0.25, n=k.seg(6, 3)), rect(x, 14.4, 1.45, 2.3), arched(x, 18.9, 1.45, 2.35, n=k.seg(10, 5)), rect(x - 0.6, 24.0, 0.85, 1.9), rect(x + 0.6, 24.0, 0.85, 1.9)]
        with k.use("granite"):
            k.wall(L, 2.0 - g + 1.5, low, 0.4, z=g - 1.5, glass="shop")
        with k.use("wall"):
            k.wall(L, 8.0 - 2.0, low, 0.4, z=2.0, glass="shop")
        with k.use("plaster"):
            k.wall(L, 27.3 - 8.0, op, 0.28, z=8.0)
        with k.use("trim"):
            k.sweep([(0, 0), (0.25, 0.1), (0.3, 0.35), (0, 0.42)], [(0, 0), (L, 0)], z=7.8); k.sweep([(0, 0), (0.2, 0.1), (0.25, 0.3), (0, 0.36)], [(0, 0), (L, 0)], z=22.9)
            p6.big_cornice(k, [(0, 0), (L, 0)], 26.5, 0.9, 0.6, 0.8, dentil=None, w=0.2)
            k.box(L, 0.3, 1.0, L / 2, 0.2, 27.3)
            for x in xs:
                if k.lod < 2:
                    p6.raised(k, arched(x, 18.9, 2.15, 2.85, n=k.seg(10, 5))[0].difference(arched(x, 18.8, 1.45, 2.45, n=k.seg(10, 5))[0]), 0.1)
                    k.box(1.8, 0.3, 0.16, x, -0.15, 18.7, bottom=True); k.box(1.8, 0.3, 0.16, x, -0.15, 14.2, bottom=True)
                if not k.lod:
                    hood(k, x, 12.6, 2.3, 0.6, 0.25)
        for i in range(m):
            k.lamp(xs[i], -0.8, 5.5, 1.5) if i % 3 == 1 else None


def roofs(k):
    o = [tuple(p) for p in OUT]
    a, b = p6._shift(o, -0.65, True), p6._shift(o, -4.2, True)
    with k.use("slate"):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            if i == 0:                                             # front: leave the middle to its own roof
                for x0, x1 in ((a[0][0], -MID), (MID, a[1][0])):
                    u0, u1 = max(x0, b[0][0]), min(x1, b[1][0])
                    k.face([(x0, a[0][1], 29.1), (x1, a[0][1], 29.1), (u1, b[0][1], 34.1), (u0, b[0][1], 34.1)])
                continue
            k.face([(*a[i], 29.1), (*a[j], 29.1), (*b[j], 34.1), (*b[i], 34.1)])
    with k.use("flatroof"):
        k.flat(shapely.Polygon(b).difference(shapely.Polygon(COURT)), 34.1)
    with k.use("dark"):
        k.sweep([(0, 0), (0.12, 0.02), (0.12, 0.16), (0, 0.2)], a[1:] + a[:1], z=29.0)
    # courtyard with a glass roof over the arcade
    with k.use("back"):
        c = COURT
        for p, q in zip(c, c[1:] + c[:1]):
            with k.along(q, p) as L:
                n = max(2, round(L / 3.2))
                k.wall(L, 34.1 - 8.5, [rect(L * (i + 0.5) / n, z, 1.2, 1.9) for i in range(n) for z in (10.0, 14.4, 18.8, 23.2, 27.6)] if k.lod < 2 else [], 0.12, z=8.5)
    with k.use("shop"):
        k.pyramid(COURT, 2.6, 8.6)


def build(k):
    materials(k)
    with k.at(XC, YF, G):
        for s in k.mirrored("x"):
            wing(k)
            with k.at((WING + END) / 2, 3.9, 0):
                tower(k, s)
        middle(k)
        side(k, OUT[2], OUT[3]); side(k, OUT[3], OUT[4], plain=True); side(k, OUT[4], OUT[5])
        roofs(k)
        for s in (-1, 1):
            for x in (4, 14, 21, 28, 35.5):
                k.flood(s * x, -5.5, 1.2, 62, (0, 1))
            for x in (13, 17.0, 21.1, 25.2, 29.3):
                k.flood(s * x, 0.6, 23.9, 2.2)
            k.flood(s * 7.5, -2.6, 23.4, 16); k.flood(s * 35.3, -3.4, 24.4, 20); k.flood(s * 35.3, 4, 40.6, 0.1)
            k.flood(s * 41.5, 4, 24.4, 20); k.flood(s * 46, 8, 2.0, 60)
            k.flood(s * 30.6, 1.0, 32.0, 8)
        k.flood(0, 0.9, 15.4, 9); k.flood(0, -3.0, 24.0, 18)


if __name__ == "__main__":
    p6.refine(3.0, 25.0, 0.2, 2)
    if sys.argv[1:2] == ["preview"]:
        z = G
        views = [((XC, YF - 62, z + 3), (XC, YF, z + 20), 47), ((XC + 60, YF - 45, z + 2), (XC + 10, YF, z + 19), 52), ((XC - 40, YF - 60, z + 60), (XC, YF + 12, z + 18), 52), ((XC - 6, YF - 15, z + 1.7), (XC + 2, YF, z + 17), 75)]
        preview(build, sys.argv[2], views, (640, 420), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    else:
        export("gresham_palace", build, e=E, n=N, front=FRONT, replaces=["r11847"], info={"name": "Gresham Palace", "local": "Gresham-palota", "year": 1907, "architect": "Zsigmond Quittner, József Vágó, László Vágó"})
