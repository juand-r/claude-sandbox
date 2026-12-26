"""New York Palace, Budapest (Alajos Hauszmann with Floris Korb and Kalman Giergl, 1894), today a hotel with the New York Cafe on the ground floor.

Looked up: outline from OpenStreetMap; middle tower about 60 m (Wikipedia); sixteen bronze devils with lamps beside the cafe windows.
Measured in photograph 01 (camera fitted on the outline and on the 59 m of the tower): balcony over the first floor 12.4 m, cornice over the third floor 21.8 m, main cornice 27.0 m, side towers 39.6 m,
first stage of the middle tower up to 36.2 m, second up to 42.6 m, foot of the top 49.1 m; axes of the windows and columns of the front. Photographs 06, 07 and 11 give the lower floors.
Guessed: the back front in Osvat utca (plain, same storeys), walls towards the neighbours, the roof behind the railing.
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
import shared_hidden  # noqa: E402
from shared_lights import lit_windows  # noqa: E402
from kit import rect  # noqa: E402

E, N, FRONT, GROUND = 2295.81, 75.92, 258.3, 103.7
A, B = (-17.4, -21.05), (35.6, -21.1)                                     # front on the boulevard
C0, C1 = (-22.4, -17.9), (-42.0, 16.9)                                    # Dohany utca
BACK = (7.1, 45.2)                                                        # end of the front in Osvat utca
PARTY = [B, (28.4, -7.2), (20.7, -6.3), (1.7, 27.5), (6.9, 29.7), (8.6, 27.0), (14.5, 31.3), BACK]
OUT = [A, *PARTY, C1, C0]
F1, BAL, MID, EAVE = 7.2, 12.4, 21.8, 27.0                                # first floor, balcony, cornice over the third floor, main cornice
CLOCK = 6.6 + 17.4                                                        # middle axis, measured from the left end of the front


def materials(k):
    k.material("rough", "#b7a98a", pattern="ashlar", size=(1.15, 0.52), line=0.045, vary=0.17)
    k.material("wall", "#c8b994", pattern="ashlar", size=(1.4, 0.56), line=0.014, vary=0.09)
    k.material("banded", "#c3b48f", pattern="ashlar", size=(2.6, 0.52), line=0.05, vary=0.10)       # deeply cut joints beside the great columns (photographs 02 and 06)
    k.material("trim", "#cfc3a4", vary=0.1)
    k.material("pale", "#d6cfbd", vary=0.09)                              # cleaned limestone of the towers and railings
    k.material("granite", "#7d4f42", rough=0.35, vary=0.12)
    k.material("glass", "#28323a", rough=0.1, kind="window", pattern="panes", size=(0.68, 1.55), color2="#6e4a34", line=0.08, lit=0.5)
    k.material("shop", "#2b2a28", rough=0.12, kind="window", pattern="panes", size=(1.5, 3.4), color2="#38261c", line=0.1, lit=0.8)
    k.material("door", "#55301f", rough=0.5, vary=0.08)
    k.material("sign", "#1f1d1c", rough=0.5)
    k.material("gold", "#c39a45", rough=0.35, metal=0.75)
    k.material("amber", "#b57f36", rough=0.55, vary=0.12)                 # mosaic in the loggia of the tower
    k.material("face", "#c9dbd6", kind="light", lit=0.25)
    k.material("bronze", "#3d3a34", rough=0.55, metal=0.45, vary=0.14)
    k.material("iron", "#2d3032", rough=0.55, metal=0.45)
    k.material("canopy", "#6d7f86", rough=0.12, kind="glass")
    k.material("slate", "#6b7072", rough=0.7, pattern="scales", size=(0.42, 0.36), vary=0.13)
    k.material("zinc", "#7d8586", rough=0.55, metal=0.2, pattern="seams", size=(0.6, 2.5), vary=0.08)
    k.material("plaster", "#b9ab8d", vary=0.09)
    k.material("lamp", "#ffdf9c", kind="light", lit=1.0)
    k.material("lace", "#cfc6ae", pattern="lattice", size=(0.36, 100.0), line=0.17, vary=0.05)


# ---- parts of a wall (frame of k.along) --------------------------------------------------------------------------------------------------

def opening(x, z, w, h, rise, fill="window", seg=8):
    return s.headed(x, z, w, h, rise, seg), fill


def win(x, z, w=1.15, h=2.35):
    return rect(x, z, w, h)


def framed(k, x, z, w, h, kind=0, d=0.09):
    """Stone frame, sill and lintel of one window. kind 0 plain, 1 straight cornice on consoles, 2 keystone."""
    if k.lod:
        if kind == 1:
            s.ledge(k, x - w / 2 - 0.35, x + w / 2 + 0.35, z + h + 0.38, 0.22, 0.3)
        return
    s.relief(k, s.box(x - w / 2 - 0.2, z - 0.12, x + w / 2 + 0.2, z + h + 0.2).difference(s.box(x - w / 2, z, x + w / 2, z + h)), d)
    if kind == 1:
        s.ledge(k, x - w / 2 - 0.4, x + w / 2 + 0.4, z + h + 0.42, 0.2, 0.32)
        for q in (-1, 1):
            s.ledge(k, x + q * (w / 2 + 0.17) - 0.1, x + q * (w / 2 + 0.17) + 0.1, z + h - 0.05, 0.47, 0.2)
        s.ledge(k, x - w / 2 - 0.05, x + w / 2 + 0.05, z - 0.62, 0.34, 0.08)
    elif kind == 2:
        s.relief(k, Polygon([(x - 0.16, z + h - 0.1), (x + 0.16, z + h - 0.1), (x + 0.3, z + h + 0.55), (x - 0.3, z + h + 0.55)]), 0.2)


def mould(k, path, z, h, d, closed=False, blocks=0.0):
    """Cornice whose top edge is at z; with blocks underneath if asked for."""
    prof = [(0, -h), (d * 0.12, -h * 0.94), (d * 0.12, -h * 0.72), (d * 0.3, -h * 0.62), (d * 0.34, -h * 0.42), (d * 0.86, -h * 0.4), (d * 0.86, -h * 0.2), (d, -h * 0.06), (d, 0), (0, 0.02)]
    if k.lod:
        prof = [(0, -h), (d * 0.3, -h * 0.6), (d * 0.9, -h * 0.4), (d, 0), (0, 0.02)]
    k.sweep(prof, path, closed=closed, z=z, caps=True)
    if blocks and k.lod == 0:
        P = [*path, path[0]] if closed else path
        for a, b in zip(P[:-1], P[1:]):
            with k.along(a, b, z) as L:
                m = round(L / blocks)
                for i in range(m):
                    x = L * (i + 0.5) / m
                    s.ledge(k, x - 0.11, x + 0.11, -h * 0.58, h * 0.18, d * 0.42, y=-d * 0.32)


def column(k, x, y, z0, z1, r, n=14):
    """Three-quarter column with an Ionic capital on a plinth."""
    k.box(r * 2.9, r * 2.9, 0.5, x, y, z0, bottom=True)
    k.lathe([(r * 1.35, z0 + 0.5), (r * 1.35, z0 + 0.72), (r * 1.08, z0 + 0.9), (r, z0 + 1.0), (r * 0.99, z0 + (z1 - z0) * 0.4), (r * 0.86, z1 - 0.75), (r * 0.95, z1 - 0.66), (r * 0.88, z1 - 0.55), (r * 1.12, z1 - 0.28)], n if k.lod == 0 else 8, x, y, crease=45)
    k.box(r * 2.5, r * 2.5, 0.26, x, y, z1 - 0.26, bottom=True)
    if k.lod == 0:
        for q in (-1, 1):                                                # volutes
            for f in (-1,):
                with k.at(x + q * r * 1.02, y + f * r * 1.05, z1 - 0.45, pitch=90):
                    k.cylinder(r * 0.36, 0.14, n=8)


def storeys(k, L, xs, ground="shops", kinds=(1, 0, 0), rich=True, piers=()):
    """One plain piece of the street fronts: xs are the axes of the windows."""
    n = len(xs)
    if k.lod == 2:
        with k.use("wall"):
            s.plane(k, s.box(0, F1, L, EAVE))
        with k.use("rough"):
            s.plane(k, s.box(0, 0, L, F1))
        with k.use("glass"):
            for z0, z1 in ((7.9, 10.8), (13.0, 15.4), (17.8, 20.0), (22.5, 24.7)):
                for x in xs:
                    s.plane(k, s.box(x - 0.65, z0, x + 0.65, z1), -0.06)
        return
    # ground floor
    if ground == "shops":
        w = L / 2
        ops = [opening(L * (i + 0.5) / 2, 0.45, w - 1.05, 3.9, 1.0) for i in range(2)]
        with k.use("rough"):
            s.wall(k, L, F1, ops, depth=0.55, glass="shop")
        with k.use("sign"):
            s.relief(k, s.box(0.25, 5.55, L - 0.25, 6.55), 0.12)
        with k.use("gold"):
            if k.lod == 0 and rich:
                for i in range(2):
                    for shp in s.g8.letters("NEW YORK CAFÉ", 0.4):
                        s.plane(k, shapely.affinity.translate(shp, L * (i + 0.5) / 2, 5.88), -0.13)
        with k.use("granite"):
            for x in (0.28, L / 2, L - 0.28):
                s.relief(k, s.box(x - 0.28, 0, x + 0.28, 4.4), 0.1)
    else:                                                                # row of shop windows in the side streets
        ops = [opening(x, 0.5, w, 3.4, 0.5) for x, w in ground]
        with k.use("rough"):
            s.wall(k, L, F1, ops, depth=0.45, glass="shop")
    # first floor
    wide = min(2.35, (xs[1] - xs[0]) - 0.75) if rich and n > 1 else 1.25
    with k.use("trim" if rich else "rough"):
        s.wall(k, L, BAL - F1 - 0.5, [opening(x, 7.75, wide, 2.7, 0.4) if rich else win(x, 7.9, 1.25, 2.7) for x in xs], depth=0.35, z=F1)
    with k.use("wall"):
        ops = [win(x, 13.0, 1.2, 2.4) for x in xs] + [win(x, 17.8, 1.2, 2.15) for x in xs]
        s.wall(k, L, MID - BAL - 0.4, ops, depth=0.28, z=BAL)
        s.wall(k, L, EAVE - MID - 0.8, [win(x, 22.4, 1.2, 2.2) for x in xs], depth=0.28, z=MID)
    with k.use("trim"):
        s.ledge(k, 0, L, F1 - 0.1, 0.42, 0.22, ends=False)
        for x in xs:
            framed(k, x, 13.0, 1.2, 2.4, kinds[0]); framed(k, x, 17.8, 1.2, 2.15, kinds[1]); framed(k, x, 22.4, 1.2, 2.2, kinds[2])
        if rich and k.lod == 0:
            for i in range(n + 1):                                       # consoles in pairs that carry the balcony
                x = min(max(L * i / n, 0.35), L - 0.35)
                for q in (-0.2, 0.2):
                    s.relief(k, s.box(x + q - 0.11, 10.95, x + q + 0.11, 11.95), 0.5)
    if rich:
        with k.use("trim"):
            s.ledge(k, 0, L, BAL - 0.5, 0.5, 0.85, ends=False)
        with k.use("pale"):
            s.g8.balusters(k, [(0, -0.72), (L, -0.72)], 0.95, BAL, post=L / n, w=0.2, r=0.08, lace="lace")
    else:
        with k.use("trim"):
            s.ledge(k, 0, L, BAL - 0.5, 0.5, 0.3, ends=False)


def risalit(k, x, w=4.35, d=0.65, windows=True):
    """Narrow projecting bay with two columns through two storeys, statues over them and a round gable (axis x)."""
    a, b = x - w / 2, x + w / 2
    if k.lod == 2:
        with k.use("wall"):
            s.g8.block(k, a, b, 0, EAVE + 0.3, d)
        with k.use("glass"):
            for z0, z1 in ((7.9, 10.8), (13.0, 15.4), (17.8, 20.0), (22.5, 24.7)):
                s.plane(k, s.box(x - 0.65, z0, x + 0.65, z1), -d - 0.06)
        return
    with k.at(0, -d):
        with k.use("rough"):
            s.wall(k, w, F1, [rect(x, 0.0, 1.9, 3.5, "door"), win(x, 4.9, 1.7, 1.0)], depth=0.4, x=a)
            s.wall(k, w, BAL - F1 - 0.5, [win(x, 7.9, 1.35, 2.8)], depth=0.35, x=a, z=F1)
        with k.use("banded"):
            s.wall(k, w, MID - BAL + 0.0, [win(x, 13.0, 1.25, 2.5), win(x, 17.8, 1.25, 2.2)], depth=0.3, x=a, z=BAL)
            s.wall(k, w, EAVE - MID, [win(x, 22.4, 1.2, 2.2)], depth=0.3, x=a, z=MID)
        for q, (z0, z1, m) in ((0, (0, BAL, "rough")), (1, (BAL, EAVE, "banded"))):
            with k.use(m):
                k.face([[b, 0, z0], [b, d, z0], [b, d, z1], [b, 0, z1]]); k.face([[a, d, z0], [a, 0, z0], [a, 0, z1], [a, d, z1]])
        with k.use("trim"):
            s.ledge(k, a, b, F1 - 0.1, 0.42, 0.22)
            s.ledge(k, x - 1.35, x + 1.35, 3.95, 0.3, 0.4)
            s.ledge(k, a - 0.15, b + 0.15, BAL - 0.5, 0.5, 0.75)
            framed(k, x, 13.0, 1.25, 2.5, 0); framed(k, x, 17.8, 1.25, 2.2, 0); framed(k, x, 22.4, 1.2, 2.2, 0); framed(k, x, 7.9, 1.35, 2.8, 2)
            for q in (-1, 1):
                column(k, x + q * (w / 2 - 0.62), -0.32, BAL, MID - 1.45, 0.5)
                k.box(1.25, 1.1, 1.0, x + q * (w / 2 - 0.62), -0.25, MID - 1.45, bottom=True)
                s.relief(k, s.box(x + q * (w / 2 - 0.62) - 0.32, MID, x + q * (w / 2 - 0.62) + 0.32, EAVE - 1.3), 0.35)
                if k.lod == 0:
                    with k.at(x + q * (w / 2 - 0.62), -0.45):             # console with a garland and a mask
                        k.box(0.95, 0.7, 0.4, 0, 0, MID, top=True)
                        s.relief(k, Polygon([(-0.24, 22.4), (0.24, 22.4), (0.42, 24.6), (-0.42, 24.6)]), 0.25, y=0.12)
                        k.box(1.0, 0.75, 0.24, 0, 0.1, 24.6, bottom=True)
                        k.blobs([(0, -0.22, 23.9, 0.22, 0.2, 0.3), (0, -0.2, 23.2, 0.17, 0.14, 0.32), (0, -0.18, 22.65, 0.1, 0.1, 0.22)], 0.1, tris=110)
            p = [(a, d), (a, 0), (b, 0), (b, d)]
            mould(k, p, MID, 0.75, 0.75, blocks=0.0)
        if k.lod == 0:
            with k.use("granite"):
                pass
    # round gable with an oval hole
    with k.at(x, -d):
        with k.use("trim"):
            t = np.linspace(0, math.pi, 13 if k.lod == 0 else 7)
            r = w / 2 - 0.35
            outer = [(r * math.cos(u), EAVE - 0.9 + (r + 0.35) * math.sin(u)) for u in t]
            arc(k, 0, EAVE - 0.9, r, r + 0.35, 0.42, 0.6, 13 if k.lod == 0 else 7)
            hole = Polygon([(0.62 * math.cos(u), EAVE + 0.45 + 0.34 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 14)[:-1]])
        with k.use("wall"):
            s.plane(k, Polygon(outer).difference(hole) if k.lod == 0 else Polygon(outer), 0)
        with k.use("sign"):
            if k.lod == 0:
                s.plane(k, hole.buffer(0.05), 0.12)
        with k.use("zinc"):                                              # body behind the gable
            top = [(-r, 0, EAVE - 0.9)] + [(px, 0, pz) for px, pz in outer[::-1]]
            for (p0, _, z0), (p1, _, z1) in zip(top[:-1], top[1:]):
                if abs(p1 - p0) + abs(z1 - z0) > 1e-6:
                    k.face([[p0, 0, z0], [p1, 0, z1], [p1, 3.0, z1], [p0, 3.0, z0]][::-1])
            s.plane(k, Polygon(outer), 3.0, back=True)


def arc(k, x, z, rx, rz, w, d, n):
    """Round moulding in front of a wall (radii rx, rz of its inner edge), w high and d deep."""
    t = np.linspace(math.pi, 0, n)
    P = [(x + rx * math.cos(u), z + rz * math.sin(u)) for u in t]
    Q = [(x + (rx + w) * math.cos(u), z + (rz + w) * math.sin(u)) for u in t]
    for i in range(n - 1):
        (a, b), (c, e), (f, g), (h, j) = P[i], P[i + 1], Q[i + 1], Q[i]
        k.face([[a, -d, b], [c, -d, e], [f, -d, g], [h, -d, j]])
        k.face([[h, -d, j], [f, -d, g], [f, 0, g], [h, 0, j]])
        k.face([[a, 0, b], [c, 0, e], [c, -d, e], [a, -d, b]])


def devil(k, x, z=2.0, scale=1.0):
    """Bronze faun on a scroll that holds a lamp with an egg-shaped glass (photograph 09)."""
    if k.lod:
        return
    with k.at(x, 0, z, scale=scale), k.nocollide():
        with k.use("bronze"):
            k.blobs([("cap", 0, -0.12, -0.9, 0, -0.2, 0.0, 0.08, 0.15), (0, -0.28, 0.15, 0.17, 0.26, 0.22), ("cap", 0, -0.3, 0.3, 0, -0.62, 0.62, 0.14, 0.17), (0, -0.78, 0.86, 0.11, 0.14, 0.15), ("cap", -0.13, -0.62, 0.68, -0.08, -1.05, 0.52, 0.06, 0.05),
                     ("cap", 0.13, -0.62, 0.68, 0.08, -1.05, 0.58, 0.06, 0.05), ("cap", 0.1, -0.5, 0.75, 0.25, -0.15, 1.15, 0.05, 0.1), ("cap", -0.1, -0.5, 0.75, -0.25, -0.15, 1.15, 0.05, 0.1)], 0.07, tris=260)
            k.lathe([(0.035, 0.2), (0.035, 0.85), (0.12, 0.95), (0.13, 1.05)], 6, 0, -1.08)
            k.lathe([(0.16, 1.62), (0.09, 1.74), (0.08, 1.9), (0.0, 2.05)], 6, 0, -1.08)
        with k.use("lamp"):
            k.lathe([(0.12, 1.05), (0.24, 1.32), (0.23, 1.46), (0.15, 1.62)], 8, 0, -1.08)
    k.lamp(x, -1.25 * scale, z + 1.3 * scale, 9)


def middle(k, x0, x1):
    """Three bays between the narrow towers: arches of the entrance, wide windows, three great arched fields between columns; x0, x1 along the front."""
    w = (x1 - x0) / 3
    ax = [x0 + w * (i + 0.5) for i in range(3)]
    if k.lod == 2:
        with k.use("wall"):
            s.plane(k, s.box(x0, F1, x1, EAVE), -0.1)
        with k.use("rough"):
            s.plane(k, s.box(x0, 0, x1, F1), -0.1)
        with k.use("glass"):
            for x in ax:
                for z0, z1, q in ((0, 5, 1.6), (7.9, 10.8, 1.5), (13, 15.4, 1.5), (17.6, 20.2, 0.6), (22.4, 24.6, 1.2)):
                    s.plane(k, s.box(x - q, z0, x + q, z1), -0.16)
        return
    seg = 10 if k.lod == 0 else 5
    with k.use("rough"):
        s.wall(k, x1 - x0, F1, [opening(x, 0.0, 3.1, 3.45, 1.55, fill="window" if i != 1 else "door", seg=seg) for i, x in enumerate(ax)], depth=0.75, x=x0, glass="shop")
        s.wall(k, x1 - x0, BAL - F1 - 0.5, [rect(x, 7.75, 3.0, 2.95) for x in ax], depth=0.9, x=x0, z=F1)
    with k.use("wall"):
        s.wall(k, x1 - x0, MID - BAL, [(p, "open") for p in [s.headed(x, BAL, 3.7, 6.35, 1.85, seg) for x in ax]], depth=0.55, x=x0, z=BAL)
        for x in ax:                                                     # inner field of the great arch
            field = s.headed(x, BAL, 3.7, 6.35, 1.85, seg)
            holes = shapely.unary_union([s.box(x + q - a / 2, 13.0, x + q + a / 2, 15.4) for q, a in ((-1.25, 0.6), (0, 1.3), (1.25, 0.6))] + [s.headed(x, 17.4, 1.25, 2.0, 0.6, 6)])
            s.plane(k, field.difference(holes), 0.55)
            for hole in s._parts(holes):
                with k.use("glass"):
                    s.plane(k, hole.buffer(0.1, join_style="mitre"), 0.6)
                if k.lod == 0:
                    with k.use("trim"):
                        s.relief(k, hole.buffer(0.14, join_style="mitre").difference(hole).intersection(field), 0.1, y=0.55)
        s.wall(k, x1 - x0, EAVE - MID - 0.8, [win(x + q, 22.4, 1.05, 2.2) for x in ax for q in (-0.85, 0.85)], depth=0.28, x=x0, z=MID)
    with k.use("trim"):
        s.ledge(k, x0, x1, F1 - 0.1, 0.42, 0.22, ends=False)
        s.ledge(k, x0, x1, 10.75, 0.42, 0.3, ends=False)
        s.ledge(k, x0, x1, BAL - 0.5, 0.5, 0.55, ends=False)
        for x in ax:
            s.ledge(k, x - 1.95, x + 1.95, BAL - 0.42, 0.42, 1.35)
            for q in (-0.85, 0.85):
                framed(k, x + q, 22.4, 1.05, 2.2, 0)
            if k.lod == 0:
                for q in (-1.72, 1.72):
                    k.lathe([(0.24, 7.75), (0.24, 7.95), (0.19, 8.05), (0.17, 10.4), (0.25, 10.75)], 8, x + q, -0.12)       # columns beside the wide windows
                    s.relief(k, s.box(x + q - 0.14, 11.1, x + q + 0.14, 12.0), 0.9)
                arc(k, x, BAL + 6.35, 1.85, 1.85, 0.3, 0.14, seg + 1)
                s.relief(k, Polygon([(x - 0.2, 20.3), (x + 0.2, 20.3), (x + 0.36, 21.0), (x - 0.36, 21.0)]), 0.32)
                with k.at(0, 0.55):                                     # shell gable with a mask over the middle window
                    s.relief(k, s.box(x - 1.15, 15.75, x + 1.15, 15.95), 0.5); s.relief(k, s.headed(x, 15.95, 1.9, 0.25, 0.75, 9), 0.18)
                    arc(k, x, 16.2, 0.95, 0.75, 0.2, 0.5, 9)
                    k.blobs([(x, -0.3, 16.4, 0.2, 0.2, 0.27), (x - 0.45, -0.25, 16.3, 0.28, 0.14, 0.16), (x + 0.45, -0.25, 16.3, 0.28, 0.14, 0.16), (x, -0.25, 16.75, 0.3, 0.14, 0.14)], 0.09, tris=240)
                    for q in (-0.85, 0.85):
                        s.relief(k, s.box(x + q - 0.13, 15.35, x + q + 0.13, 15.75), 0.38)
        for i in (1, 2):                                                 # giant columns with statues over them
            x = x0 + w * i
            column(k, x, -0.35, BAL, MID - 1.45, 0.56)
            k.box(1.4, 1.3, 1.0, x, -0.3, MID - 1.45, bottom=True)
        mould(k, [(x0, 0), (x1, 0)], MID, 0.75, 0.6)
        for i in (1, 2):
            mould(k, [(x0 + w * i - 0.72, 0), (x0 + w * i - 0.72, -0.95), (x0 + w * i + 0.72, -0.95), (x0 + w * i + 0.72, 0)], MID, 0.5, 0.45)
    with k.use("pale"):
        for x in ax:
            s.g8.balusters(k, [(x - 1.85, -0.05), (x - 1.85, -1.22), (x + 1.85, -1.22), (x + 1.85, -0.05)], 0.95, BAL, post=1.9, w=0.2, r=0.08, lace="lace")
        for i in (1, 2):
            x = x0 + w * i
            if k.lod == 0:
                k.box(0.9, 0.8, 0.35, x, -0.55, MID)
                k.statue(3.5, "robe", x, -0.55, MID + 0.35, tris=750)
                # pair of giants at the door
                for q in (-0.42, 0.42):
                    k.blobs([(x + q, -0.55, 5.0, 0.2, 0.22, 0.24), (x + q, -0.5, 4.25, 0.34, 0.26, 0.42), (x + q, -0.42, 3.6, 0.3, 0.26, 0.36), ("cap", x + q, -0.4, 3.4, x + q, -0.25, 2.7, 0.3, 0.12), ("cap", x + q * 1.5, -0.5, 4.5, x + q * 2.0, -0.6, 5.0, 0.12, 0.1),
                             ("cap", x + q * 2.0, -0.6, 5.0, x + q * 1.1, -0.5, 5.4, 0.1, 0.08)], 0.1, tris=420)
                k.box(1.5, 0.9, 0.7, x, -0.35, 5.45, bottom=True)
                s.relief(k, s.box(x - 0.55, 1.1, x + 0.55, 2.6), 0.22)
        if k.lod == 0:
            for i in (1, 2):                                             # busts over the canopy
                k.box(1.1, 0.7, 0.35, x0 + w * i, -0.35, 7.6, bottom=True)
                k.blobs([(x0 + w * i, -0.45, 9.5, 0.15, 0.17, 0.2), (x0 + w * i, -0.4, 9.62, 0.24, 0.17, 0.2), (x0 + w * i, -0.35, 8.85, 0.36, 0.22, 0.36), ("cap", x0 + w * i - 0.3, -0.38, 9.0, x0 + w * i - 0.5, -0.42, 8.3, 0.12, 0.1), ("cap", x0 + w * i + 0.3, -0.38, 9.0, x0 + w * i + 0.5, -0.42, 8.3, 0.12, 0.1), ("cap", x0 + w * i, -0.35, 8.6, x0 + w * i, -0.35, 8.0, 0.3, 0.2)], 0.08, tris=420)
    # glass canopy on curved ribs
    c, half, out = (x0 + x1) / 2, 7.4, 2.9
    with k.nocollide():
        with k.use("canopy"):
            for i in range(8):
                a, b = -half + 2 * half * i / 8, -half + 2 * half * (i + 1) / 8
                d0, d1 = (out * math.sqrt(max(0.12, 1 - (q / (half * 1.06)) ** 2)) for q in (a, b))
                k.face([[c + a, -d0, 6.35], [c + b, -d1, 6.35], [c + b, 0, 6.95], [c + a, 0, 6.95]])
                k.face([[c + a, 0, 6.88], [c + b, 0, 6.88], [c + b, -d1, 6.28], [c + a, -d0, 6.28]])
        with k.use("iron"):
            for i in range(9):
                a = -half + 2 * half * i / 8
                d0 = out * math.sqrt(max(0.12, 1 - (a / (half * 1.06)) ** 2))
                k.beam((c + a, 0, 6.88), (c + a, -d0 - 0.3, 6.28), 0.08, 0.2)
                if i < 8:
                    b = -half + 2 * half * (i + 1) / 8
                    k.beam((c + a, -d0, 6.34), (c + b, -out * math.sqrt(max(0.12, 1 - (b / (half * 1.06)) ** 2)), 6.34), 0.07, 0.12)
    for x in ax:
        k.lamp(x, -1.2, 5.6, 12)


# ---- towers ------------------------------------------------------------------------------------------------------------------------------

def tip(k, z, h, r, eagle, wheel=False):
    """Swelling stone knob, obelisk, gilt ball and eagle; r half width of the obelisk's foot."""
    with k.use("pale"):
        if k.lod < 2:
            k.lathe([(0, z), (r * 1.5, z), (r * 1.9, z + h * 0.1), (r * 2.05, z + h * 0.18), (r * 1.6, z + h * 0.28), (r * 1.15, z + h * 0.32)], 12 if k.lod == 0 else 8, crease=60)
            s.square(k, [(0, z + h * 0.3), (r * 1.5, z + h * 0.3), (r * 1.5, z + h * 0.34), (r * 1.1, z + h * 0.36), (r * 1.0, z + h * 0.44), (r * 1.15, z + h * 0.45), (r * 0.9, z + h * 0.47)])
        s.square(k, [(r, z + h * (0.46 if k.lod < 2 else 0)), (r * 0.34, z + h * 0.93)], top=True)
    with k.use("gold"):
        k.sphere(r * 0.45, 0, 0, z + h * 0.95, 8)
    if k.lod < 2:
        with k.use("bronze"), k.nocollide():
            k.eagle(eagle, 0, 0, z + h * 0.96, tris=170)


def side_tower(k, x, y):
    """Small tower over a narrow bay: 29 to 39.6 m."""
    z = EAVE + 1.0
    with k.at(x, y):
        with k.use("pale"):
            if k.lod == 2:
                s.square(k, [(1.5, EAVE), (1.1, 33.2)])
            else:
                s.square(k, [(1.75, EAVE - 0.3), (1.75, z), (1.3, z + 0.5), (1.12, z + 1.6), (1.08, 32.3), (1.3, 32.45), (1.42, 32.7), (1.42, 32.85), (0.85, 33.7), (0.7, 34.0)])
                for i in s.four(k, 1.08):
                    with k.use("sign"):
                        for q in (-0.24, 0.24):
                            s.plane(k, s.box(q - 0.1, 30.2, q + 0.1, 31.3), -0.03)
                        s.plane(k, s.circle(0, 31.75, 0.24, 8), -0.03)
                    if k.lod == 0:
                        arc(k, 0, 32.35, 0.55, 0.5, 0.22, 0.42, 7)
                for q in (-1, 1):
                    for p in (-1, 1):
                        s.g8.obelisk(k, 2.6, q * 1.6, p * 1.6, EAVE + 0.4)
                if k.lod == 0:
                    s.g8.urn(k, 1.6, 0, -1.65, EAVE + 1.5)
        tip(k, 33.9 if k.lod < 2 else 33.2, 5.6 if k.lod < 2 else 6.3, 0.52, 1.7)


def main_tower(k, x, y):
    """Stepped middle tower, 27 to 59 m; x, y is its axis."""
    front = -21.05 - y                                                   # plane of the facade in this frame
    with k.at(x, y):
        # shoulders with the concave sweep down to the narrow towers
        n = 9 if k.lod == 0 else 4
        t = np.linspace(0, 1, n)
        curve = [(4.75 + 3.2 * (1 - u) ** 3.0, 28.2 + 7.0 * u) for u in t]                 # half width, height
        foot = [(-7.95, EAVE), (7.95, EAVE)]
        shape = Polygon(foot + curve + [(-a, b) for a, b in curve[::-1]])
        loggia = s.box(-1.95, 31.4, 1.95, 35.2)
        with k.use("pale"):
            yf = front + 0.45
            s.plane(k, shape.difference(loggia) if k.lod < 2 else shape, yf)
            s.plane(k, shape, 4.6, back=True)
            side = [(7.95, EAVE), *curve]
            for q in k.mirrored("x"):
                for (a, za), (b, zb) in zip(side[:-1], side[1:]):
                    k.face([[a, yf, za], [a, 4.6, za], [b, 4.6, zb], [b, yf, zb]])
            if k.lod == 2:
                k.box(9.5, 4.6 - yf, 1.2, 0, (4.6 + yf) / 2, 35.0)
                s.square(k, [(2.9, 36.2), (2.7, 43.2), (1.5, 45), (1.4, 49.2), (0.9, 53.5)])
            else:
                P = [(-4.75, 4.6), (-4.75, yf), (4.75, yf), (4.75, 4.6)]
                mould(k, P, 36.2, 1.1, 0.55, closed=True, blocks=0.0)
                k.flat([(-4.8, yf - 0.05), (4.8, yf - 0.05), (4.8, 4.65), (-4.8, 4.65)], 36.2)
                for q in (-1, 1):                                        # banded pillars beside the loggia
                    for z0 in np.arange(31.4, 35.0, 0.6):
                        s.relief(k, s.box(q * 2.9 - 0.75, z0, q * 2.9 + 0.75, z0 + 0.5), 0.12, y=yf)
                s.ledge(k, -7.6, 7.6, 28.0, 0.25, 0.25, y=yf)
                s.ledge(k, -3.7, 3.7, 30.95, 0.4, 0.35, y=yf)
                # inside of the loggia
                for a, b in (((-1.95, yf + 1.6), (-1.95, yf)), ((1.95, yf), (1.95, yf + 1.6)), ((-1.95, yf + 1.6), (1.95, yf + 1.6))):
                    with k.along(a, b) as L:
                        s.plane(k, s.box(0, 31.4, L, 35.2), 0) if a[1] == b[1] else s.plane(k, s.box(0, 31.4, L, 35.2), 0, back=True)
                k.flat([(-1.95, yf), (1.95, yf), (1.95, yf + 1.6), (-1.95, yf + 1.6)], 31.4)
                k.flat([(-1.95, yf), (1.95, yf), (1.95, yf + 1.6), (-1.95, yf + 1.6)], 35.2, up=False)
                with k.use("amber"):
                    s.plane(k, s.box(-0.85, 31.6, 0.85, 34.6), yf + 0.9)
                    for q in (-1.55, 1.55):
                        s.plane(k, s.box(q - 0.2, 31.8, q + 0.2, 33.6), yf + 0.9)
                for q in (-0.98, 0.98):
                    k.lathe([(0.28, 31.4), (0.28, 31.7), (0.22, 31.8), (0.19, 34.7), (0.3, 35.0), (0.3, 35.2)], 9 if k.lod == 0 else 6, q, yf + 0.25)
                # railing
                s.g8.balusters(k, [(-4.9, yf - 0.25), (4.9, yf - 0.25)], 1.05, 36.2, posts=[0.2, 3.0, 6.8, 9.6], step=0.36, w=0.26, r=0.1, n=5, grade="far")
                # second stage
                s.square(k, [(3.0, 36.2), (3.0, 37.7), (2.55, 37.75), (2.45, 41.3)])
                P = [(-2.95, -2.95), (2.95, -2.95), (2.95, 2.95), (-2.95, 2.95)]
                mould(k, P, 42.7, 1.0, 0.5, closed=True)
                k.flat(P, 41.72, up=False)
                k.flat(P, 42.7)
                for q in (-1, 1):
                    for p in (-1, 1):
                        k.box(0.8, 0.8, 1.6, q * 2.72, p * 2.72, 36.2)
                        k.lathe([(0.3, 37.8), (0.3, 38.0), (0.24, 38.1), (0.21, 41.2), (0.34, 41.7)], 8 if k.lod == 0 else 5, q * 2.72, p * 2.72)
                        s.g8.urn(k, 1.5, q * 2.75, p * 2.75, 42.7)
                        s.g8.obelisk(k, 3.0, q * 1.95, p * 1.95, 42.9)
                        if k.lod == 0:
                            s.g8.urn(k, 1.8, q * 4.3, p * 3.6 + 0.4, 36.2)
                for i in s.four(k, 2.5):
                    with k.use("sign"):
                        s.plane(k, s.box(-0.62, 38.3, 0.62, 40.2), -0.1)
                    if k.lod == 0:
                        s.relief(k, s.box(-0.95, 38.0, 0.95, 40.6).difference(s.box(-0.62, 38.3, 0.62, 40.2)), 0.2)
                        for q in (-1.65, 1.65):
                            s.relief(k, s.box(q - 0.38, 37.8, q + 0.38, 41.5), 0.22)
                    arc(k, 0, 41.9, 1.35, 1.85, 0.4, 0.75, 11 if k.lod == 0 else 7)
                    s.plane(k, s.headed(0, 41.6, 2.7, 0.3, 1.85, 6), -0.3)
                    with k.use("sign"):
                        s.plane(k, Polygon([(0.5 * math.cos(u), 42.7 + 0.28 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 11)[:-1]]), -0.34)
                # third stage with concave sides
                s.square(k, [(2.2, 42.7), (2.0, 43.6), (1.7, 44.6), (1.45, 45.8), (1.36, 46.6), (1.3, 48.4), (1.55, 48.6), (1.75, 48.95), (1.75, 49.15), (1.25, 49.7), (1.05, 50.3)])
                for i in s.four(k, 1.34):
                    with k.use("sign"):
                        for q in (-0.3, 0.3):
                            s.plane(k, s.box(q - 0.13, 45.9, q + 0.13, 47.3), -0.08)
                        s.plane(k, s.circle(0, 47.8, 0.3, 8), -0.06)
                    arc(k, 0, 48.3, 0.7, 0.55, 0.26, 0.45, 7)
                    if k.lod == 0:
                        s.g8.urn(k, 1.5, 0, -0.75, 44.4)
                # wheel windows
                s.square(k, [(0.8, 49.9), (0.8, 53.4)])
                for i in s.four(k, 0.8):
                    ring = s.circle(0, 51.55, 1.12, 16).difference(s.circle(0, 51.55, 0.76, 16))
                    s.relief(k, ring, 0.45)
                    if k.lod == 0:
                        for u in range(4):
                            a = math.pi * u / 4
                            k.beam((-0.78 * math.cos(a), -0.3, 51.55 - 0.78 * math.sin(a)), (0.78 * math.cos(a), -0.3, 51.55 + 0.78 * math.sin(a)), 0.13, 0.13, up=(0, 1, 0))
                    with k.use("sign"):
                        s.plane(k, s.circle(0, 51.55, 0.76, 12), -0.12)
                s.square(k, [(1.15, 52.9), (1.15, 53.15), (0.85, 53.25)])
        tip(k, 53.0 if k.lod < 2 else 53.5, 5.4 if k.lod < 2 else 4.9, 0.6, 2.3)
        # clock in a scrolled gable at the foot
        if k.lod < 2:
            with k.at(0, front - 0.15):
                with k.use("trim"):
                    s.relief(k, s.circle(0, 28.1, 1.6, 20).difference(s.circle(0, 28.1, 1.02, 20)), 0.4)
                    s.plane(k, s.box(-2.4, EAVE - 0.9, 2.4, 28.6).union(s.headed(0, 28.0, 3.6, 0.4, 1.7, 8)), -0.02)
                    s.plane(k, s.box(-2.4, EAVE - 0.9, 2.4, 28.6).union(s.headed(0, 28.0, 3.6, 0.4, 1.7, 8)), 0.6, back=True)
                    arc(k, 0, 28.3, 1.75, 1.75, 0.3, 0.6, 11 if k.lod == 0 else 7)
                    if k.lod == 0:
                        for q in (-1, 1):
                            k.blobs([("cap", q * 1.9, -0.3, 27.7, q * 1.2, -0.4, 30.4, 0.32, 0.22), ("cap", q * 1.2, -0.4, 30.4, 0, -0.45, 30.7, 0.24, 0.3)], 0.12, tris=170)
                with k.use("face"):
                    s.plane(k, s.circle(0, 28.1, 1.02, 20), -0.12)
                with k.use("sign"):
                    if k.lod == 0:
                        for a, l_, w in ((40, 0.55, 0.09), (-75, 0.82, 0.06)):
                            u = math.radians(a)
                            k.beam((0, -0.16, 28.1), (l_ * math.sin(u), -0.16, 28.1 + l_ * math.cos(u)), w, 0.02, up=(0, 1, 0))
                        for i in range(12):
                            u = math.radians(30 * i)
                            k.beam((0.8 * math.sin(u), -0.14, 28.1 + 0.8 * math.cos(u)), (0.96 * math.sin(u), -0.14, 28.1 + 0.96 * math.cos(u)), 0.06, 0.02, up=(0, 1, 0))


def corner(k):
    """Slanting corner towards the crossing: arched entrance, columns, gable with NEW-YORK and the figure of Liberty with two eagles."""
    with k.along(C0, A) as L:
        x = L / 2
        if k.lod == 2:
            with k.use("wall"):
                s.plane(k, s.box(0, F1, L, EAVE + 2.6))
            with k.use("rough"):
                s.plane(k, s.box(0, 0, L, F1))
            with k.use("glass"):
                for z0, z1 in ((0, 5), (7.9, 10.8), (13.0, 15.4), (17.8, 20.0), (22.5, 24.7)):
                    s.plane(k, s.box(x - 1.2, z0, x + 1.2, z1), -0.06)
            return
        seg = 10 if k.lod == 0 else 5
        with k.use("rough"):
            s.wall(k, L, F1, [opening(x, 0.0, 3.1, 3.5, 1.55, seg=seg)], depth=0.7, glass="shop")
            s.wall(k, L, BAL - F1 - 0.5, [rect(x, 7.75, 2.5, 2.95)], depth=0.8, z=F1)
        with k.use("wall"):
            ops = [rect(x, 13.0, 1.9, 2.4), s.headed(x, 17.5, 1.2, 2.0, 0.6, 6)]
            s.wall(k, L, MID - BAL, [ops[0], (ops[1], "glass")], depth=0.4, z=BAL)
            s.wall(k, L, EAVE - MID - 0.8, [win(x - 0.75, 22.4, 0.95, 2.2), win(x + 0.75, 22.4, 0.95, 2.2)], depth=0.28, z=MID)
        with k.use("trim"):
            s.ledge(k, 0, L, F1 - 0.1, 0.42, 0.22, ends=False); s.ledge(k, -0.3, L + 0.3, BAL - 0.5, 0.5, 0.9)
            arc(k, x, 18.8, 1.75, 1.75, 0.3, 0.14, seg + 1)
            framed(k, x, 13.0, 1.9, 2.4, 1)
            for q in (-1, 1):
                column(k, x + q * (L / 2 - 0.75), -0.35, BAL, MID - 1.45, 0.52)
                k.box(1.35, 1.2, 1.0, x + q * (L / 2 - 0.75), -0.25, MID - 1.45, bottom=True)
            mould(k, [(0, 0), (L, 0)], MID, 0.75, 1.0)
        with k.use("pale"):
            s.g8.balusters(k, [(0.3, -0.75), (L - 0.3, -0.75)], 0.95, BAL, post=1.9, w=0.2, r=0.08, lace="lace")
            # attic
            t = np.linspace(0, math.pi, 13 if k.lod == 0 else 7)
            g = Polygon([(x - L / 2, EAVE), (x + L / 2, EAVE), (x + L / 2 - 0.2, EAVE + 1.6)] + [(x + 2.35 * math.cos(u), EAVE + 2.4 + 1.9 * math.sin(u)) for u in t] + [(x - L / 2 + 0.2, EAVE + 1.6)])
            s.plane(k, g, 0.1); s.plane(k, g, 0.9, back=True)
            xy = np.array(g.exterior.coords)[::-1] if g.exterior.is_ccw else np.array(g.exterior.coords)
            for p, q in zip(xy[:-1], xy[1:]):
                if max(p[1], q[1]) > EAVE + 0.1:
                    k.face([[p[0], 0.1, p[1]], [p[0], 0.9, p[1]], [q[0], 0.9, q[1]], [q[0], 0.1, q[1]]][::-1])
            arc(k, x, EAVE + 2.4, 2.3, 1.85, 0.32, 0.35, 13 if k.lod == 0 else 7)
            k.box(1.5, 0.9, 1.0, x, 0.35, EAVE + 4.2)
            if k.lod == 0:
                k.blobs([(x, -0.1, EAVE + 2.9, 0.75, 0.3, 0.95), (x, -0.2, EAVE + 3.3, 0.35, 0.3, 0.4), (x - 1.5, 0.0, EAVE + 1.9, 0.4, 0.2, 0.6), (x + 1.5, 0.0, EAVE + 1.9, 0.4, 0.2, 0.6)], 0.13, tris=420)
                for q in (-1, 1):
                    s.g8.urn(k, 1.6, x + q * 2.6, 0.5, EAVE + 1.6)
                    k.statue(3.4, "robe", x + q * (L / 2 - 0.75), -0.55, MID + 0.1, tris=700)
        if k.lod == 0:
            with k.use("gold"), k.nocollide():
                for shp in s.g8.letters("NEW-YORK", 0.62):
                    s.plane(k, shapely.affinity.translate(shp, x, EAVE + 0.75), 0.07)
            with k.use("bronze"), k.nocollide():
                k.statue(2.4, "raised", x, 0.35, EAVE + 5.4, tris=700)
                k.eagle(2.6, x - 0.75, 0.2, EAVE + 5.1, yaw=-20, tris=300); k.eagle(2.6, x + 0.75, 0.2, EAVE + 5.1, yaw=20, tris=300)
            for q in (-1, 1):
                devil(k, x + q * 2.2)


# ---- roofs -------------------------------------------------------------------------------------------------------------------------------

def roofs(k):
    """Slate slope behind the stone railing, flat zinc above; dormers with round windows."""
    foot = Polygon(OUT).buffer(-0.9, join_style="mitre")
    head = Polygon(OUT).buffer(-4.6, join_style="mitre")
    z0, z1 = EAVE - 0.05, 32.3
    with k.use("zinc"):
        k.flat(Polygon(OUT).difference(foot), EAVE)
    ring = list(shapely.geometry.polygon.orient(foot).exterior.coords)[:-1]
    q = np.array(shapely.geometry.polygon.orient(head).exterior.coords)[:-1]
    with k.use("slate"):
        # each corner of the foot goes to the nearest corner of the head (the narrow courtyard side keeps its shape)
        idx = [int(np.argmin(((q - p) ** 2).sum(1))) for p in ring]
        for i, p in enumerate(ring):
            j = (i + 1) % len(ring)
            a, b = q[idx[i]], q[idx[j]]
            r = ring[j]
            if idx[i] == idx[j]:
                k.face([[*p, z0], [*r, z0], [*b, z1]])
            else:
                k.face([[*p, z0], [*r, z0], [*b, z1], [*a, z1]])
    with k.use("zinc"):
        k.flat(head, z1)
    if k.lod == 2:
        return
    # dormers with round windows on the two street sides
    for a, b, xs in ((A, B, (3.4, 7.5, 41.0, 45.0, 49.0)), (C1, C0, (5, 10, 15, 20, 25, 30, 35))):
        with k.along(a, b):
            for x in xs:
                with k.at(x, 1.9, 28.6):
                    with k.use("pale"):
                        s.relief(k, s.circle(0, 0.75, 0.85, 12).difference(s.circle(0, 0.75, 0.5, 12)), 0.35)
                        k.box(1.5, 1.3, 0.35, 0, 0.5, -0.45)
                    with k.use("glass"):
                        s.plane(k, s.circle(0, 0.75, 0.52, 10), -0.05)
                    with k.use("zinc"):
                        arc_back(k, 0.85, 0.75, 1.6)


def arc_back(k, r, z, d):
    t = np.linspace(math.pi, 0, 7)
    for u, v in zip(t[:-1], t[1:]):
        k.face([[r * math.cos(u), 0, z + r * math.sin(u)], [r * math.cos(v), 0, z + r * math.sin(v)], [r * math.cos(v), d, z + r * math.sin(v)], [r * math.cos(u), d, z + r * math.sin(u)]])


def railing(k, a, b, posts):
    with k.use("pale"):
        with k.along(a, b) as L:
            s.g8.balusters(k, [(0, -0.05), (L, -0.05)], 1.3, EAVE, posts=posts, step=0.42, w=0.3, r=0.13, n=5, grade="far")
            if k.lod == 0:
                for x in posts[1:-1]:
                    s.g8.urn(k, 1.5, x, -0.05, EAVE + 1.3)


def build(k):
    materials(k)
    with k.along(A, B) as L:
        xs = lambda *v: [q + 17.4 for q in v]
        with k.at(0, 0):
            storeys(k, 12.0, xs(-15.75, -12.74, -9.83, -6.8))
        with k.at(36.0, 0):
            storeys(k, 12.4, [1.8, 4.8, 7.8, 10.8])
        with k.at(48.4, 0):                                              # last bay at the neighbour
            storeys(k, L - 48.4, [(L - 48.4) / 2], ground=[((L - 48.4) / 2, 2.0)], rich=False)
        risalit(k, CLOCK - 9.85); risalit(k, CLOCK + 9.85)
        middle(k, CLOCK - 7.7, CLOCK + 7.7)
        for x in (0.7, 5.98, 11.6, CLOCK - 8.3, CLOCK + 8.3, 36.6, 42.3, 48.0, 49.2):
            with k.at(0, -0.65 if abs(abs(x - CLOCK) - 8.3) < 0.1 else -0.1):
                devil(k, x)
        with k.use("trim"):
            mould(k, [(0, 0), (12.0, 0)], MID, 0.6, 0.45); mould(k, [(36.0, 0), (L, 0)], MID, 0.6, 0.45)
        if k.lod < 2:                                                    # gable with a round hole over the last bay (photograph 11)
            with k.at(50.7, 0.0), k.use("pale"):
                s.relief(k, s.box(-1.9, EAVE, 1.9, EAVE + 1.5).union(s.headed(0, EAVE, 2.8, 1.9, 1.4, 8)).difference(s.circle(0, EAVE + 1.95, 0.72, 12)), 0.6, y=0.6)
                s.plane(k, s.box(-1.9, EAVE, 1.9, EAVE + 1.5).union(s.headed(0, EAVE, 2.8, 1.9, 1.4, 8)).difference(s.circle(0, EAVE + 1.95, 0.72, 12)), 0.6, back=True)
                for q in (-1.9, 1.9):
                    s.g8.urn(k, 1.6, q, 0.3, EAVE + 1.4)
    with k.use("rough"):
        k.prism(OUT, -1.0, 0.02, top=False)
    corner(k)
    with k.along(C1, C0) as L:
        m = 12
        w = L / m
        xs = [w * (i + 0.5) for i in range(m)]
        shops = [(L * (i + 0.5) / 7, 3.6) for i in range(7)]
        storeys(k, L, xs, ground=shops, rich=False)
        if k.lod == 0:
            for i in (4, 5, 6):
                devil(k, L * i / 7)
        with k.use("trim"):
            mould(k, [(0, 0), (L, 0)], MID, 0.6, 0.45)
    with k.along(BACK, C1) as L:
        m = 17
        xs = [L * (i + 0.5) / m for i in range(m)]
        storeys(k, L, xs, ground=[(L * (i + 0.5) / 11, 2.6) for i in range(11)], kinds=(0, 0, 0), rich=False)
        with k.use("trim"):
            mould(k, [(0, 0), (L, 0)], MID, 0.6, 0.45)
    with k.use("trim"):
        mould(k, [BACK, C1, C0, A, B], EAVE, 1.1, 0.95, blocks=0.72)
    with k.use("plaster"):                                               # walls towards the neighbours
        for a, b in zip(PARTY[:-1], PARTY[1:]):
            with k.along(a, b) as L:
                s.plane(k, s.box(0, 0, L, EAVE))
    roofs(k)
    railing(k, A, (A[0] + 11.8, A[1]), [0.2, 2.9, 5.9, 8.9, 11.6])
    railing(k, (A[0] + 36.3, -21.1), (A[0] + 48.8, -21.1), [0.2, 3.2, 6.2, 9.2, 12.3])
    railing(k, C1, C0, [0.2] + [39.9 * i / 9 for i in range(1, 9)] + [39.7])
    side_tower(k, CLOCK - 9.85 + A[0], -20.1); side_tower(k, CLOCK + 9.85 + A[0], -20.1)
    main_tower(k, CLOCK + A[0], -17.0)
    # night: warm light from the balconies and cornices upwards, cooler at the tower (photographs 11 and 12)
    for x in np.linspace(-14, 32, 9):
        k.flood(float(x), -23.6, 13.2, 9)
        k.flood(float(x), -24.5, 1.0, 9)
        k.flood(float(x), -23.2, 22.4, 6)
    for x, y in ((-2.0, -23.0), (15.2, -23.0), (1.5, -13.0), (11.7, -13.0)):
        k.flood(x, y, 33.0, 36)
    for q in (-1, 1):
        k.flood(6.6 + q * 3.6, -20.4, 43.5, 14); k.flood(6.6 + q * 5.5, -21.6, 37.4, 16)
    for x, y in ((-24.5, -20.5), (-29, -12), (-33, -5), (-37, 2), (-41, 9)):
        k.flood(x - 1.5, y - 1, 13.0, 12); k.flood(x - 2.5, y - 1.4, 0.8, 9)
    k.flood(-21.5, -22.4, 26.0, 10)


if __name__ == "__main__":
    s.export("new_york_palace", shared_hidden.seen_only(lit_windows(build)), rays=(56, 32, 24), e=E, n=N, front=FRONT, ground=GROUND, replaces=["w259011268"],
             info={"name": "New York-palota", "name_en": "New York Palace", "year": 1894, "architect": "Hauszmann Alajos"})
