"""Matthias Church (Budavari Nagyboldogasszony-templom), Szentharomsag ter, Buda Castle: 13th to 15th century, rebuilt 1874-1896 by Frigyes Schulek.

Frame: x to the south, y to the east along the nave; the west front looks towards -y. z = 0 is the square before the south transept (164.0 m above the sea);
the square before the west front lies 0.8 m higher.

Looked up: tower 78.16 m and its gallery 46.73 m above the church floor (Wikipedia); length 61.1 m, width 40.5 m, plan and place of the parts (OpenStreetMap).
Measured in photographs 01, 04 and 07, whose cameras were found from points of known plan position: eaves of the aisles 16.4 m, choir 17.6 m, ridge 27 m, cross roofs 22.6 m,
south gable 24.7 m, south turret 27.9 m, Bela tower eaves 20 m and tip 36.3 m, roof turret with its cross 45.4 m.
Guessed: the whole north side towards the hotel, of which there is no photograph; the depth of mouldings; the altitude 164.0 m (from the steps of the Fisherman's Bastion).

    python landmarks/matthias_church.py [preview out.png [S01 W04 S07 E05 AIR]]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import export, preview  # noqa: E402
from shared_4 import (_glass, buttress, circle, cross, doorway, finial, foil, frieze, gable_coping, gothic_window, lancet, light_weight, on_plane, parapet, pierced, pinnacle,  # noqa: E402
                      plane_frame, ridge_roll, rim, sheet, slab, sloped, spike, splay, string, tiled_roof)

E, N, FRONT, GROUND = -445.26, 456.27, 248.5, 164.0
SOUTH, NORTH, AXIS = 12.9, -12.3, 0.45              # faces of the aisle walls, axis of the nave
EAVES, CHOIR, RIDGE, CROSS, TRANSEPT = 16.4, 17.6, 27.0, 22.6, 24.0
T, LOW = 0.8, -3.0                                  # square before the west front; foot of all walls
BAYS = [(-21.0, -17.1, -13.3), (-13.3, -9.4, -5.4), (-5.4, -1.4, 2.8)]
RA, YA = 6.05, 24.2                                 # apse: five sides of a ten-sided figure
TOWER, AP = (9.65, -25.6), 4.4                      # Matthias tower: axis, half width of the octagon
CELL = (1.1, 1.6)                                   # one diamond of the great roof
COURSE = [(0, 0), (0.2, 0.12), (0.2, 0.28), (0, 0.42)]


def materials(k):
    k.material("wall", "#c6bca9", pattern="ashlar", size=(0.85, 0.42), color2="#9d927f", line=0.010, vary=0.13)
    k.material("trim", "#d6cfc0", vary=0.08)
    k.material("white", "#dbd6ca", pattern="ashlar", size=(0.8, 0.4), color2="#b9b2a3", line=0.008, vary=0.08)
    k.material("plinth", "#cbc3b3", pattern="ashlar", size=(1.25, 0.55), color2="#978d7c", line=0.012, vary=0.12)
    k.material("glass", "#232c33", rough=0.12, kind="window", pattern="panes", size=(0.45, 0.62), color2="#57534a", line=0.035, lit=0.25)
    k.material("louvre", "#34322f", pattern="bands", size=(0.10, 0.10), color2="#0e0e0f", vary=0.04)
    k.material("door", "#4a2e22", rough=0.6, pattern="planks", size=(0.22, 2.4), color2="#231812", line=0.015)
    k.material("roof", "#c47a35", rough=0.35, pattern="diamond", size=CELL, color2="#b4603a", color3="#5b3426")
    k.material("roof_far", "#c48d55", rough=0.45, pattern="diamond", size=CELL, color2="#a67554", color3="#5b3426")
    k.material("roof_band", "#8e4a30", rough=0.4, pattern="tiles", size=(0.2, 0.17), vary=0.10)
    k.material("roof_ridge", "#c9812f", rough=0.4, pattern="tiles", size=(0.2, 0.17), vary=0.10)
    k.material("tile_white", "#ddd8ca", rough=0.3, vary=0.06)
    k.material("tile_blue", "#7fbcae", rough=0.3, vary=0.06)
    k.material("tile_green", "#4d6b3a", rough=0.3, vary=0.06)
    k.material("roof_bela", "#a8482f", rough=0.35, pattern="diamond", size=(1.15, 2.1), color2="#94402c", color3="#35241f")
    k.material("roof_porch", "#c5762f", rough=0.35, pattern="diamond", size=(0.8, 0.9), color2="#b9662c", color3="#4b2c20")
    k.material("roof_chapel", "#d8d4c6", rough=0.35, pattern="diamond", size=(0.55, 0.6), color2="#5e7f6b", color3="#6d4438")
    k.material("copper", "#66ada0", rough=0.6, pattern="seams", size=(0.8, 1.5), vary=0.08)
    k.material("lead", "#373133", rough=0.5, metal=0.3, pattern="seams", size=(0.5, 1.2), vary=0.06)
    k.material("gold", "#c79b3f", rough=0.35, metal=1.0)
    k.material("iron", "#24262a", rough=0.55, metal=0.6)
    k.material("paving", "#99958d", pattern="paving", size=(0.6, 0.4), color2="#6e6a63", line=0.012, vary=0.10)
    k.material("step", "#b9b1a3", pattern="ashlar", size=(1.4, 0.5), color2="#8a8276", line=0.010, vary=0.12)


# ---- small helpers ----
def octagon(r, cx=0.0, cy=0.0):
    q = r / math.cos(math.pi / 8)
    return [(cx + q * math.cos(math.radians(22.5 + 45 * i)), cy + q * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]


def square(a, cx=0.0, cy=0.0):
    return [(cx - a, cy - a), (cx + a, cy - a), (cx + a, cy + a), (cx - a, cy + a)]


def around(x0, y0, x1, y1):
    """The four walls of a rectangle: west, south, east, north."""
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return [(c[i], c[(i + 1) % 4]) for i in range(4)]


def plinth(k, length, z, out=0.22, x=0.0):
    b, t = x + length, z + out * 1.2
    with k.use("plinth"):
        k.face([(x, -out, LOW), (b, -out, LOW), (b, -out, z), (x, -out, z)]); k.face([(x, -out, z), (b, -out, z), (b, 0, t), (x, 0, t)])
        k.face([(x, 0, LOW), (x, -out, LOW), (x, -out, z), (x, 0, t)]); k.face([(b, 0, LOW), (b, -out, LOW), (b, -out, z), (b, 0, t)][::-1])


def gutter(k, length, z, x=0.0):
    with k.use("copper"):
        k.box(length, 0.5, 0.32, x + length / 2, -0.12, z, bottom=True)


def rose(k, x, z, r, inset, depth, holes, n=20):
    """Round window with tracery -> the hole in the wall."""
    n = n if k.lod == 0 else 10
    a, b = circle(x, z, r, n), circle(x, z, r - inset, n)
    with k.use("trim"):
        splay(k, a, b, 0, depth)
    with k.use("glass"):
        k.mesh(*_glass(b, depth), aux=k.rng.random())
    if k.lod == 0 and holes:
        with k.use("trim"), k.nocollide():
            sheet(k, Polygon(b).difference(shapely.union_all([Polygon(h).buffer(0) for h in holes])), depth - 0.12)
    return a


def orders(k, rings, step):
    """Stepped reveal of a portal; every ring lies one step deeper -> depth of the last one."""
    with k.use("trim"):
        for i, (a, b) in enumerate(zip(rings[:-1], rings[1:])):
            if k.lod:
                splay(k, a, b, i * step, (i + 1) * step)
            else:
                rim(k, a, i * step, (i + 1) * step)
                sheet(k, Polygon(a).buffer(0).difference(Polygon(b).buffer(0)), (i + 1) * step)
    return (len(rings) - 1) * step


def moulding(k, pts, w=0.16, out=0.12, crockets=0.0):
    """Raised strip along a line in the plane of a wall, with crockets of the given size."""
    if k.lod:
        return
    with k.nocollide():
        for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
            d = np.array([x1 - x0, z1 - z0])
            n = np.array([-d[1], d[0]]) / np.hypot(*d) * w / 2
            a, b, c, e = (x0 - n[0], z0 - n[1]), (x1 - n[0], z1 - n[1]), (x1 + n[0], z1 + n[1]), (x0 + n[0], z0 + n[1])
            k.face([(p[0], -out, p[1]) for p in (a, b, c, e)])
            k.face([(e[0], -out, e[1]), (c[0], -out, c[1]), (c[0], 0, c[1]), (e[0], 0, e[1])]); k.face([(b[0], -out, b[1]), (a[0], -out, a[1]), (a[0], 0, a[1]), (b[0], 0, b[1])])
            if crockets:
                spike(k, ((x0 + x1) / 2, -out, (z0 + z1) / 2), (0.25 * np.sign(x0 + x1), -0.9, 0.2), crockets)


def block(k, w, out, h, rings, mat="white"):
    """Porch before a wall: front in y = 0 with an arch, sides back to y = out, sloping cap."""
    a, b = -w / 2, w / 2
    with k.use(mat):
        pierced(k, shapely.box(a, LOW, b, h), [rings[0]])
        side = [(out, LOW), (0, LOW), (0, h), (out, h)]
        k.face([(a, y, z) for y, z in side]); k.face([(b, y, z) for y, z in side][::-1])


def lucarne(k, x, y, z, yaw):
    """Small three-cornered copper dormer that looks towards -y."""
    if k.lod:
        return
    with k.at(x, y, z, yaw=yaw), k.nocollide():
        with k.use("louvre"):
            k.face([(-0.45, 0, 0), (0.45, 0, 0), (0, 0, 0.72)])
        with k.use("copper"):
            sloped(k, [(0.55, -0.12, -0.05), (0, 1.1, 0.85), (0, -0.12, 0.85)], 0.05); sloped(k, [(-0.55, -0.12, -0.05), (0, -0.12, 0.85), (0, 1.1, 0.85)], 0.05)


def rod(k, h, x, y, z, r=0.05):
    """Iron point on a roof with a knob."""
    with k.use("iron"), k.nocollide():
        k.box(2 * r, 2 * r, h, x, y, z); finial(k, r * 4, h * 0.55, x, y, z + h * 0.45)


# ---- south side ----
def south_side(k):
    """Aisle wall with two great windows; transept with the Romanesque door, a window and a gable."""
    y0 = -21.0
    X = lambda y: y - y0
    t, w = X(7.0), X(-14.0)
    with k.along((SOUTH, y0), (SOUTH, 11.2)) as L:
        holes = [gothic_window(k, X(y), 4.9, 3.9, 9.5, 4, 0.8, 0.45, 0.85, hood=0.25) for y in (-9.4, -1.4)]
        holes += [gothic_window(k, t, 7.3, 3.4, 7.3, 4, 0.8, 0.42, 0.85, hood=0.22), rose(k, t, 21.6, 0.62, 0.2, 0.4, [foil(t, 21.6, 0.4, 6, 6)], 12)]
        holes += [gothic_window(k, t + d, 17.2, 1.0, 3.2, 0, 0.45, 0.18) for d in (-0.72, 0.72)]
        with k.use("wall"):
            pierced(k, [(0, LOW), (L, LOW), (L, 17.0), (t, 24.3), (X(2.9), 17.0), (X(2.9), EAVES), (0, EAVES)], holes)
        plinth(k, L - w, 0.9, x=w)
        with k.use("trim"):
            string(k, L - w, 4.3, 0.2, 0.3, w); string(k, 8.3, 16.1, 0.25, 0.3, X(2.9))
            frieze(k, X(2.2), 15.2, 0.95, 0.85, 0.16); frieze(k, 6.2, 15.15, 0.95, 0.85, 0.16, X(3.4))
            gable_coping(k, 8.2, 7.3, 17.0, 0.25, 0.28, 0.5, t)
        cross(k, 1.5, "trim", t, 0, 24.8, t=0.16)
        gutter(k, X(2.4), EAVES - 0.2)
        for y in (-13.4, -5.4, 2.8):
            with k.use("white"):
                buttress(k, 1.15, [(1.5, LOW), (1.5, 4.25), (1.2, 4.7), (1.2, 10.2), (0.65, 11.4), (0.65, 16.7), (0, 16.7)], X(y))
                pinnacle(k, 0.62, 3.4, X(y), -0.92, 11.0, 0.55, 0); pinnacle(k, 0.8, 3.6, X(y), -0.33, 16.4, 0.42, 0)
            with k.use("copper"), k.nocollide():
                k.tube([(X(y) + 0.8, -0.15, 16.2), (X(y) + 0.8, -0.15, 0.9)], 0.09)
        transept_portal(k, t)


def transept_portal(k, x):
    n = 6 if k.lod == 0 else 3
    rings = [lancet(0, 0.0, 3.7 - 0.55 * i, 5.3 - 0.28 * i, 0.5, n) for i in range(4)]
    w, out, h = 5.0, 1.05, 6.5
    with k.at(x, -out, 0):
        block(k, w, out, h, rings)
        y = orders(k, rings, 0.3)
        door = shapely.box(-0.75, 0, 0.75, 3.0)
        with k.use("trim"):
            sheet(k, Polygon(rings[-1]).buffer(0).difference(door), y)
            string(k, w, h - 0.5, 0.2, 0.5, -w / 2); frieze(k, w, h - 1.15, 0.5, 0.6, 0.1, -w / 2)
            k.face([(-w / 2 - 0.15, -0.2, h), (w / 2 + 0.15, -0.2, h), (w / 2 + 0.15, out, h + 0.5), (-w / 2 - 0.15, out, h + 0.5)])
            for s in (-1, 1):
                for r, c in ((0.1, 1.72), (0.1, 1.45), (0.1, 1.17)):
                    k.lathe([(r, 0.0), (r, 2.9), (r * 1.7, 3.25)], 6, s * c, (1.85 - c) * 1.1 + 0.05)
                k.column(h - 1.1, 0.17, s * (w / 2 - 0.3), -0.18, 0, "gothic", 8)
        doorway(k, door, y, 0.12)


def south_turret(k):
    """Stair turret at the corner of the transept: square, then eight-sided, stone spire with the raven."""
    with k.at(12.95, 11.15):
        with k.use("wall"):
            k.box(3.2, 3.2, 9.3 - LOW, z=LOW); k.prism(octagon(1.4), 9.3, 17.4, top=False)
        with k.use("trim"):
            for i in range(4):
                with k.at(yaw=90 * i):
                    k.face([(1.6, 0.4, 9.3), (1.6, 1.6, 9.3), (1.0, 1.0, 11.2)]); k.face([(1.6, 1.6, 9.3), (0.4, 1.6, 9.3), (1.0, 1.0, 11.2)])
            k.sweep(COURSE, octagon(1.36), True, 17.2); k.sweep(COURSE, octagon(1.3), True, 20.4)
        hw = 1.32 * math.tan(math.pi / 8)
        for _ in k.ring(8, 1.32):
            hole = gothic_window(k, 0, 18.0, 0.62, 2.0, 0, 0.3, 0.1)
            with k.use("white"):
                pierced(k, shapely.box(-hw, 17.4, hw, 20.7), [hole])
                k.plate(Polygon([(-hw, 20.6), (hw, 20.6), (0, 21.9)]), 0.45, -0.1)
        with k.use("white"):
            k.pyramid(octagon(1.24), 7.2, 20.7)
        with k.use("gold"):
            k.sphere(0.2, z=28.0)
        with k.use("iron"):
            k.sphere(0.24, z=28.5, squash=1.7)
    with k.use("louvre"):
        for z in (2.2, 5.4, 8.0, 12.2, 15.0):
            k.box(0.04, 0.22, 0.7, 14.57 if z < 9 else 14.36, 11.15, z)


def annex(k):
    """Low building in the corner of transept and choir, with a terrace behind a stone balustrade."""
    top = 9.9
    for p, q, c in (((13.1, 12.6), (13.1, 18.2), 2.6), ((13.1, 18.2), (6.2, 18.2), 3.6)):
        with k.along(p, q) as L:
            holes = [gothic_window(k, c + d, 4.0, 1.15, 2.9, 0, 0.4, 0.15, round_arch=True) for d in (-0.72, 0.72)] + [rose(k, c, 7.75, 0.6, 0.15, 0.4, [], 12)]
            with k.use("wall"):
                pierced(k, shapely.box(0, LOW, L, top), holes)
            plinth(k, L, 0.9)
            with k.use("trim"):
                string(k, L, top - 0.3, 0.3, 0.4); frieze(k, L, top - 1.1, 0.8, 0.75, 0.14)
    with k.use("paving"):
        k.flat(shapely.box(6.0, 11.2, 13.1, 18.2), top)
    with k.use("trim"):
        k.balustrade([(12.95, 12.8), (12.95, 18.05), (6.4, 18.05)], 1.1, top + 0.05, step=0.42, post=3.0)
    with k.use("white"):
        k.box(1.4, 1.4, 4.2 - LOW, 12.95, 18.05, LOW); k.box(1.15, 1.15, 6.0, 12.95, 18.05, 4.2); pinnacle(k, 0.85, 4.9, 12.95, 18.05, 10.1, crockets=4)


# ---- choir, link and chapel ----
def choir(k):
    top = CHOIR - 0.1
    upper = lambda x: gothic_window(k, x, 11.7, 1.8, 3.8, 2, 0.5, 0.22, hood=0.12)
    lower = lambda x: gothic_window(k, x, 4.6, 1.5, 5.4, 0, 0.55, 0.22, round_arch=True, hood=0.1)
    oculus = lambda x: rose(k, x, 13.2, 0.95, 0.25, 0.4, [foil(x, 13.2, 0.65, 6, 6)], 14)

    def finish(L, holes, z0=LOW, full=True):
        with k.use("wall"):
            pierced(k, shapely.box(0, z0, L, top), holes)
        with k.use("trim"):
            frieze(k, L, top - 1.2, 0.93, 0.85, 0.16); string(k, L, top - 0.35, 0.22, 0.35)
            if full:
                string(k, L, 4.1, 0.2, 0.3); string(k, L, 10.7, 0.16, 0.4)
        if full:
            plinth(k, L, 0.9)
        gutter(k, L, top - 0.02)
    with k.along((AXIS + RA, 11.2), (AXIS + RA, YA)) as L:
        finish(L, [upper(10.1), lower(9.2), lower(11.0), oculus(3.8)])
    with k.along((AXIS - RA, YA), (AXIS - RA, 11.2)) as L:
        finish(L, [upper(2.9), oculus(9.2)], 8.0, False)
    with k.along((SOUTH, 11.2), (AXIS + RA, 11.2)) as L:
        finish(L, [oculus(3.6)], 9.0, False)
    with k.along((AXIS - RA, 11.3), (-20.2, 11.3)) as L:
        finish(L, [gothic_window(k, x, 11.8, 1.5, 3.6, 2, 0.5, 0.2) for x in (4.0, 10.5)], 9.0, False)
    c = [(AXIS + RA * math.cos(math.radians(a)), YA + RA * math.sin(math.radians(a))) for a in range(0, 181, 36)]
    for p, q in zip(c[:-1], c[1:]):
        with k.along(p, q) as L:
            finish(L, [upper(L / 2), lower(L / 2)])
    with k.use("white"):
        for a, p in zip(range(0, 181, 36), c):
            with k.at(*p, 0, yaw=a + 90):
                if a in (0, 180):
                    buttress(k, 1.2, [(1.3, LOW), (1.3, 4.2), (1.1, 4.6), (1.1, 11.0), (0.7, 12.2), (0.7, 17.8), (0, 17.8)]); pinnacle(k, 0.8, 3.6, 0, -0.35, 17.5, 0.42, 0)
                else:
                    buttress(k, 1.05, [(1.5, LOW), (1.5, 4.2), (1.25, 4.6), (1.25, 9.3), (0.8, 10.2), (0.8, 12.3), (0, 13.4)])
        for s in (1, -1):
            with k.at(AXIS + s * RA, 18.4, 0, yaw=90 * s):
                buttress(k, 1.1, [(0.9, LOW), (0.9, 11.0), (0.65, 12.0), (0.65, 17.8), (0, 17.8)]); pinnacle(k, 0.78, 3.5, 0, -0.33, 17.5, 0.42, 0)


def link(k):
    """Two storeys between choir and chapel (photograph 12): door, three windows above, statues on two buttresses, pierced parapet."""
    top = 9.2
    with k.along((AXIS - RA, YA), (-14.0, YA)) as L:
        xs = [L * f for f in (0.17, 0.5, 0.83)]
        holes = [gothic_window(k, x, 5.6, 1.7, 2.9, 2, 0.45, 0.18) for x in xs] + [gothic_window(k, x, 2.7, 0.95, 2.0, 0, 0.4, 0.14) for x in xs]
        with k.use("wall"):
            pierced(k, shapely.box(0, LOW, L, top), holes)
        plinth(k, L, 0.9)
        with k.use("trim"):
            string(k, L, 5.0, 0.2, 0.3); string(k, L, top - 0.3, 0.3, 0.4); parapet(k, L, top + 0.1, 1.2, 1.0, 0.18, foils=4)
        with k.at(L / 2, -0.5, 0):
            rings = [lancet(0, 0, 1.9, 2.7, 0.85, 4), lancet(0, 0, 1.4, 2.35, 0.85, 4)]
            block(k, 3.4, 0.5, 3.3, rings); y = orders(k, rings, 0.35)
            doorway(k, rings[-1], y, 0.1)
            with k.use("trim"):
                k.face([(-1.8, -0.1, 3.3), (1.8, -0.1, 3.3), (1.8, 0.5, 3.6), (-1.8, 0.5, 3.6)])
        for x in (L * 0.335, L * 0.665):
            with k.use("white"):
                buttress(k, 0.75, [(1.5, LOW), (1.4, 2.0), (0.75, 5.0), (0.75, 5.3), (0.3, 5.3), (0.3, 9.2), (0, 9.2)], x); pinnacle(k, 0.55, 3.6, x, -0.5, 7.6, 0.3, 5)
                if k.lod == 0:
                    k.statue(1.6, "robe", x, -0.55, 5.4, tris=350)
    with k.use("lead"):
        k.flat(shapely.box(-20.2, 11.3, AXIS - RA, YA), top)


def chapel(k):
    """North-east chapel: tall windows, pinnacles in tiers, parapet, pointed roof of white, green and brown tiles."""
    ring = [(-20.2, 17.1), (-14.0, 17.1), (-14.0, 25.76), (-15.67, 27.61), (-18.53, 27.6), (-20.2, 25.63)]
    top = 12.5
    for i in range(1, 6):
        p, q = ring[i], ring[(i + 1) % 6]
        with k.along(p, q) as L:
            xs = [7.85] if i == 1 else [2.4, 6.1] if i == 5 else [L / 2]
            holes = [] if i == 1 else [gothic_window(k, x, 4.7, 1.7, 6.7, 2, 0.55, 0.22, hood=0.12) for x in xs]
            with k.use("white"):
                pierced(k, shapely.box(0, LOW, L, top), holes)
            plinth(k, L, 1.9, 0.28)
            with k.use("trim"):
                string(k, L, 4.3, 0.25, 0.35); frieze(k, L, top - 1.0, 0.62, 0.8, 0.12); string(k, L, top - 0.3, 0.3, 0.45)
                parapet(k, L, top + 0.1, 1.6, 0.95, 0.18, foils=3)
    for i in range(2, 6):
        a, b, c = (np.array(ring[(i + j) % 6]) for j in (-1, 0, 1))
        d = (b - a) / np.hypot(*(b - a)) - (c - b) / np.hypot(*(c - b))
        with k.at(*b, 0, yaw=math.degrees(math.atan2(d[1], d[0])) + 90), k.use("white"):
            buttress(k, 0.75, [(0.95, LOW), (0.95, 2.0), (0.75, 2.2), (0.75, 4.4), (0.4, 4.8), (0.4, 12.6), (0, 12.6)])
            pinnacle(k, 0.42, 3.4, 0, -0.55, 4.7, 0.45, 3); pinnacle(k, 0.42, 3.4, 0, -0.5, 8.5, 0.45, 3); pinnacle(k, 0.5, 3.8, 0, -0.2, 12.5, 0.45, 5)
    with k.along(ring[0], ring[1]) as L:                             # side to the transept, above the roof of the low chapel
        with k.use("white"):
            sheet(k, shapely.box(0, 9.0, L, top))
        parapet(k, L, top + 0.1, 1.6, 0.95, 0.18, foils=3)
    with k.use("trim"):
        k.flat(ring, top)
    with k.use("roof_chapel"):
        k.pyramid([(-19.8, 17.5), (-14.4, 17.5), (-14.4, 25.6), (-15.9, 27.2), (-18.4, 27.2), (-19.8, 25.5)], 5.3, 12.9, (-17.1, 23.2))
    rod(k, 2.2, -17.1, 23.2, 18.1); cross(k, 1.5, "iron", -17.1, 23.2, 20.0)


def north_side(k):
    """Guessed from the map: low chapels along the lane, the aisle above them, the gable of the north transept."""
    X = lambda y: 17.1 - y
    t = X(7.0)
    with k.along((-20.2, 17.1), (-20.2, -21.2)) as L:
        holes = [gothic_window(k, x, 3.2, 1.7, 4.6, 2, 0.5, 0.22) for x in (2.7, 18.0, 23.0, 28.0, 33.0)]
        holes += [gothic_window(k, t, 6.5, 3.0, 7.6, 3, 0.7, 0.35, 0.85), rose(k, t, 20.6, 0.8, 0.2, 0.4, [foil(t, 20.6, 0.55, 6, 6)], 12)]
        with k.use("wall"):
            pierced(k, [(0, LOW), (L, LOW), (L, 9.6), (X(2.4), 9.6), (X(2.4), 17.0), (t, 24.3), (X(11.4), 17.0), (X(11.4), 9.6), (0, 9.6)], holes)
            sheet(k, [(X(11.4), 16.5), (X(2.4), 16.5), (X(2.4), 17.0), (t, 24.3), (X(11.4), 17.0)], 0.5, back=True)
        plinth(k, L, 0.9)
        with k.use("trim"):
            string(k, L, 9.3, 0.25, 0.35); string(k, 9.0, 16.1, 0.25, 0.3, X(11.4)); gable_coping(k, 9.0, 7.3, 17.0, 0.25, 0.28, 0.5, t, 8, 0.28)
        with k.use("white"):
            for x in (X(11.4), X(2.4)):
                buttress(k, 1.1, [(1.2, LOW), (1.2, 6.0), (0.9, 7.0), (0.9, 15.6), (0, 16.8)], x)
            for x in (20.5, 25.5, 30.5, 35.6):
                buttress(k, 0.9, [(0.8, LOW), (0.8, 7.6), (0, 8.8)], x)
    with k.along((NORTH, 2.4), (NORTH, -21.2)) as L:
        holes = [gothic_window(k, x, 12.9, 1.5, 2.6, 2, 0.45, 0.2) for x in (3.8, 11.8, 19.5)]
        with k.use("wall"):
            pierced(k, shapely.box(0, 9.0, L, EAVES), holes)
        gutter(k, L, EAVES - 0.2)
    with k.use("wall"):
        for p, q, h in (((-20.2, 2.4), (NORTH, 2.4), 17.0),):
            with k.along(p, q) as L:
                sheet(k, shapely.box(0, 9.0, L, h))
        with k.along((-20.2, -21.2), (-13.5, -21.2)) as L:
            sheet(k, Polygon([(0, LOW), (L, LOW), (L, 11.9), (0, 9.6)]))
    with k.use("roof_band"):
        for a, b in ((-21.2, 2.4), (11.4, 17.1)):
            k.face([(-20.5, a, 9.7), (NORTH, a, 12.4), (NORTH, b, 12.4), (-20.5, b, 9.7)])


# ---- west front and towers ----
def west_front(k):
    with k.along((-3.4, -29.7), (4.95, -29.7)) as L:
        c, z = 3.9, 12.6
        holes = [rose(k, c, z, 2.6, 0.5, 0.5, [foil(c + 1.4 * math.cos(a), z + 1.4 * math.sin(a), 0.5, 4, 6) for a in np.arange(8) * math.pi / 4] + [foil(c, z, 0.62, 8, 6)], 24)]
        for d in (-3.15, -2.1, -1.05, 0, 1.05, 2.1, 3.15):
            top = 25.1 - 2.11 * abs(d)
            holes.append(gothic_window(k, c + d, 16.9, 0.72, 1.5, 0, 0.35, 0.1))
            if top > 19.8:
                holes.append(gothic_window(k, c + d, 18.8, 0.8, top - 18.8, 2, 0.35, 0.08))
        with k.use("wall"):
            pierced(k, [(-0.5, LOW), (L, LOW), (L, 17.6), (c, 27.0), (-0.5, 17.6)], holes); sheet(k, [(-0.5, 17.0), (L, 17.0), (L, 17.6), (c, 27.0), (-0.5, 17.6)], 0.28, back=True)
        with k.use("trim"):
            string(k, L, 16.3, 0.28, 0.35); frieze(k, L, 15.3, 0.9, 0.85, 0.15); gable_coping(k, 8.85, 9.4, 17.6, 0.25, 0.35, 0.6, c, 9, 0.3); finial(k, 0.5, 1.7, c, 0, 27.7)
        n = 7 if k.lod == 0 else 3
        rings = [lancet(0, T, 4.7 - 0.62 * i, 6.9 - 0.38 * i, 0.62, n) for i in range(5)]
        with k.at(c - 0.15, -0.95, 0):
            w, h = 6.9, 8.5
            block(k, w, 0.95, h, rings)
            y = orders(k, rings, 0.21)
            door = shapely.box(-0.85, T, 0.85, T + 3.3)
            with k.use("trim"):
                sheet(k, Polygon(rings[-1]).buffer(0).difference(door), y); string(k, w, h - 0.4, 0.22, 0.4, -w / 2); frieze(k, w, h - 1.05, 0.55, 0.6, 0.1, -w / 2)
                string(k, 0.95, T + 3.6, 0.12, 0.25, -w / 2); string(k, 0.95, T + 3.6, 0.12, 0.25, w / 2 - 0.95)
                for s in (-1, 1):
                    for i in range(4):
                        k.lathe([(0.09, T), (0.09, T + 3.3), (0.16, T + 3.65)], 6, s * (2.24 - 0.31 * i), 0.1 + 0.21 * i)
            doorway(k, door, y, 0.05)                                 # just before the wall behind the portal
            with k.use("copper"):
                k.face([(-w / 2 - 0.15, -0.25, h), (w / 2 + 0.15, -0.25, h), (w / 2 + 0.15, 0.95, h + 0.55), (-w / 2 - 0.15, 0.95, h + 0.55)])
            with k.use("step"):
                k.box(5.2, 1.0, 0.15, 0, -0.5, T)


def spire_facet(k, p, q, z, apex, mat):
    """One side of a tiled spire -> frame of its plane (u, v, foot), half width, length of the slope."""
    pts = [(*p, z), (*q, z), apex]
    u, v, _ = plane_frame(pts)
    o = np.array([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z])
    h, H = math.dist(p, q) / 2, float(np.linalg.norm(np.array(apex) - o))
    on_plane(k, Polygon([(-h, 0), (h, 0), (0, H)]), u, v, o, mat)
    return u, v, o, h, H


def lay(k, frame, shapes, mat):
    u, v, o = frame
    with k.nocollide():
        for s in shapes:
            on_plane(k, Polygon(s), u, v, o, mat, lift=0.03)


def diamond(x, y, a, b):
    return [(x - a, y), (x, y - b), (x + a, y), (x, y + b)]


def bar(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def bela(k):
    """North-west tower: plain below, a storey of small round arches, one large and four small spires of patterned tiles with stone dormers between them."""
    x0, x1, y0, y1, top = -13.5, -3.4, -30.25, -21.1, 20.0
    for i, (p, q) in enumerate(around(x0, y0, x1, y1)):
        with k.along(p, q) as L:
            c = L / 2
            holes = [gothic_window(k, c + d, 16.7, 0.62, 1.75, 0, 0.35, 0.06, round_arch=True) for d in (-1.05, -0.35, 0.35, 1.05)] + [gothic_window(k, c + d, 16.7, 0.8, 2.0, 0, 0.35, 0.1) for d in (-3.35, 3.35)]
            if i in (0, 3):
                holes += [gothic_window(k, c, 9.3, 1.15, 4.4, 0, 0.5, 0.2), rose(k, c - 0.4, 4.0, 0.85, 0.2, 0.45, [], 14)]
            with k.use("wall"):
                pierced(k, shapely.box(0, LOW, L, top), holes)
            plinth(k, L, T + 0.7)
            with k.use("trim"):
                string(k, L, 7.1, 0.2, 0.3); string(k, L, 15.2, 0.28, 0.4); frieze(k, L, 14.2, 0.95, 0.9, 0.16); frieze(k, L, 18.9, 0.95, 0.8, 0.14); string(k, L, 19.7, 0.3, 0.4)
            with k.at(c, 0.05, top):
                hole = [lancet(d, 0.8, 0.42, 1.25, 0.8, 3) for d in (-0.28, 0.28)]
                with k.use("white"):
                    pierced(k, [(-1.0, 0), (1.0, 0), (1.0, 1.8), (0, 3.5), (-1.0, 1.8)], hole)
                    k.face([(1.0, 0, 0), (1.0, 2.0, 0), (1.0, 2.0, 1.8), (1.0, 0, 1.8)]); k.face([(-1.0, 2.0, 0), (-1.0, 0, 0), (-1.0, 0, 1.8), (-1.0, 2.0, 1.8)])
                with k.use("louvre"):
                    sheet(k, shapely.box(-0.6, 0.7, 0.6, 2.2), 0.3)
                with k.use("lead"):
                    sloped(k, [(1.15, -0.12, 1.7), (1.15, 2.6, 1.7), (0, 2.6, 3.75), (0, -0.12, 3.75)], 0.1); sloped(k, [(-1.15, 2.6, 1.7), (-1.15, -0.12, 1.7), (0, -0.12, 3.75), (0, 2.6, 3.75)], 0.1)
    cx, cy, tip = (x0 + x1) / 2, (y0 + y1) / 2, 36.3
    o = octagon(3.75, cx, cy)
    for i in range(8):
        u, v, m, h, H = spire_facet(k, o[i], o[(i + 1) % 8], top, (cx, cy, tip), "roof_bela")
        if k.lod == 0:
            f = (u, v, m)
            flower = lambda x, y, r=0.2: circle(x, y, r, 6)
            lay(k, f, [flower(x, 4.3) for x in (-0.72, 0, 0.72)] + [flower(0, 12.8, 0.17), flower(0, 1.7)], "tile_white")
            if i % 2:                                               # double cross and lily in turn
                lay(k, f, [bar(-0.09, 5.4, 0.09, 7.9), bar(-0.5, 6.2, -0.09, 6.38), bar(0.09, 6.2, 0.5, 6.38), bar(-0.34, 7.0, -0.09, 7.18), bar(0.09, 7.0, 0.34, 7.18)], "tile_white")
            else:
                lay(k, f, [diamond(0, 7.0, 0.16, 0.85), diamond(-0.36, 6.75, 0.13, 0.5), diamond(0.36, 6.75, 0.13, 0.5), bar(-0.4, 6.0, 0.4, 6.15)], "tile_white")
            lay(k, f, [diamond(0, 10.2, 0.26, 0.55), diamond(0, 14.6, 0.12, 0.35)], "tile_blue"); lay(k, f, [diamond(s * 0.62, y, 0.14, 0.42) for s in (-1, 1) for y in (2.7, 5.4)] + [diamond(0, 9.1, 0.16, 0.35)], "tile_green")
            ridge_roll(k, (*o[i], top), (cx, cy, tip), 0.1)
    rod(k, 2.6, cx, cy, tip - 0.4, 0.08); cross(k, 2.0, "iron", cx, cy, tip + 2.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * 3.5, cy + sy * 3.05
            s = square(1.62, x, y)
            for i in range(4):
                u, v, m, h, H = spire_facet(k, s[i], s[(i + 1) % 4], top, (x, y, 26.9), "roof_bela")
                if k.lod == 0:
                    lay(k, (u, v, m), [[(-0.55, 0.9), (0, 1.8), (0.55, 0.9), (0.35, 0.9), (0, 1.45), (-0.35, 0.9)]], "tile_blue"); lay(k, (u, v, m), [circle(0, 3.7, 0.18, 6)], "tile_white")
            rod(k, 1.8, x, y, 26.6)
    with k.use("wall"):
        k.prism(octagon(1.25, -14.7, -23.2), LOW, 17.5, top=False)
    with k.use("roof_bela"):
        k.pyramid(octagon(1.4, -14.7, -23.2), 3.2, 17.5)


def belfry(k, hw, z0, z1, hood):
    """One side of one storey of the octagon: a deep pointed recess in two steps, louvres behind a mullion."""
    H, n = z1 - z0, 4 if k.lod == 0 else 2
    a, b, c = lancet(0, z0 + 0.35, hw * 1.62, H - 1.9, 0.8, n), lancet(0, z0 + 0.65, hw * 1.10, H - 2.75, 0.8, n), lancet(0, z0 + 0.95, hw * 0.62, H - 3.55, 0.8, n)
    with k.use("white"):
        pierced(k, shapely.box(-hw, z0, hw, z1), [a])
        if k.lod:
            splay(k, a, c, 0, 0.8)
        else:
            splay(k, a, b, 0, 0.4); splay(k, b, c, 0.4, 0.8)
    with k.use("louvre"):
        sheet(k, c, 0.8)
    if k.lod:
        return
    head = z0 + H - 2.6
    with k.use("trim"), k.nocollide():
        k.box(0.15, 0.16, H - 4.6, 0, 0.74, z0 + 0.95)
        sheet(k, Polygon(c).buffer(0).intersection(shapely.box(-2, head - 1.25, 2, head)).difference(Polygon(foil(0, head - 0.72, 0.3, 4, 6))), 0.68)
        if hood:
            left = [(-0.88, 3.6), (-0.78, 2.9), (-0.52, 2.0), (-0.22, 1.35), (-0.06, 0.9), (0, 0.35)]
            moulding(k, [(x * hw, z1 - d) for x, d in left] + [(-x * hw, z1 - d) for x, d in left[-2::-1]], 0.17, 0.16, 0.24); finial(k, 0.24, 0.8, 0, -0.12, z1 - 0.75)
        else:
            frieze(k, 2 * hw, z1 - 0.8, 0.52, 0.7, 0.14, -hw)


def tower(k):
    """The great south-west tower: square to 16 m, eight-sided to the gallery, lantern behind an open arcade, spire with crockets."""
    cx, cy = TOWER
    x0, x1, y0, y1 = 4.95, 14.35, -30.45, -20.85
    for i, (p, q) in enumerate(around(x0, y0, x1, y1)):
        with k.along(p, q) as L:
            c = {0: 4.6, 1: 6.7}.get(i)
            holes = [gothic_window(k, c, 3.0, 1.6, 3.7, 2, 0.6, 0.25), gothic_window(k, c, 8.4, 1.6, 6.4, 2, 0.6, 0.25)] if c else []
            with k.use("white"):
                pierced(k, shapely.box(0, LOW, L, 16.0), holes)
            plinth(k, L, T + 0.9, 0.3)
            with k.use("trim"):
                string(k, L, 7.3, 0.25, 0.4); string(k, L, 15.7, 0.35, 0.5)
            for x, w, d in {0: ((0.75, 1.35, 1.0), (8.5, 1.8, 1.25)), 1: ((8.8, 1.4, 1.1),)}.get(i, ()):
                with k.use("white"):
                    buttress(k, w, [(d, LOW), (d, 7.3), (d * 0.6, 7.9), (d * 0.6, 16.3), (0, 16.3)], x)
                    for dx in ((0,) if w < 1.6 else (-0.5, 0.5)):
                        pinnacle(k, 0.55, 6.0, x + dx, -d * 0.85, 7.7, 0.42, 6); pinnacle(k, 0.42, 5.2, x + dx, -d * 0.55, 13.6, 0.45, 5)
    with k.use("trim"):
        k.flat(shapely.box(x0, y0, x1, y1), 16.0)
    # stair turret at the corner of the square, with a stone cap
    with k.at(14.0, -28.9):
        with k.use("white"):
            k.prism(octagon(1.75), LOW, 7.4); k.prism(octagon(1.5), 7.4, 16.0); k.prism(octagon(1.4), 16.0, 19.9); k.pyramid(octagon(1.36), 3.5, 19.9); finial(k, 0.35, 1.3, z=23.0)
        with k.use("trim"):
            for r, z in ((1.75, 7.1), (1.5, 15.7), (1.4, 19.6)):
                k.sweep(COURSE, octagon(r), True, z)
        for _ in k.ring(8, 1.42):
            with k.use("louvre"):
                for d in (-0.2, 0.2):
                    k.box(0.14, 0.04, 1.1, d, -0.0, 17.6)
            with k.use("white"):
                k.plate(Polygon([(-0.55, 19.8), (0.55, 19.8), (0, 21.1)]), 0.3, -0.12)
    hw = AP * math.tan(math.pi / 8)
    with k.at(cx, cy):
        for z0, z1, hood in ((16.0, 23.9, 0), (23.9, 32.9, 1), (32.9, 41.4, 0)):
            for _ in k.ring(8, AP):
                belfry(k, hw, z0, z1, hood)
        with k.use("white"):
            for a in k.ring(8, AP):
                sheet(k, shapely.box(-hw, 41.4, hw, 45.8))
                if a % 90 == 0:
                    with k.use("trim"):
                        curve = [(-0.98, 45.3), (-0.75, 43.9), (-0.42, 42.7), (-0.02, 41.7), (0.45, 40.6), (0.86, 39.0)]
                        for s in (1, -1):
                            moulding(k, [(s * x * hw, z) for x, z in curve], 0.17, 0.18, 0.26)
                        if k.lod == 0:
                            finial(k, 0.45, 1.9, 0, -0.15, 42.6); k.box(0.7, 0.35, 0.3, 0, -0.15, 44.4)
            for x, y in octagon(AP):
                k.lathe([(0.26, 16.0), (0.26, 45.8)], 6, x, y)
        with k.use("trim"):
            for z in (23.6, 32.6, 45.5):
                k.sweep(COURSE, octagon(AP + 0.04), True, z)
            k.prism(octagon(AP + 0.3), 45.7, 46.05)
            for _ in k.ring(4, AP + 0.2):
                parapet(k, 2 * hw, 46.05, 1.15, 0.62, 0.16, -hw)
        # corbelled turrets on the slanting sides; the one in the north-west holds the stairs and starts below
        for a in k.ring(4, AP + 0.2, 45):
            stairs = a == 225
            with k.use("white"):
                if stairs:
                    k.prism(octagon(1.15), 16.0, 43.4, top=False)
                else:
                    k.lathe([(0.12, 40.7), (0.45, 41.1), (0.62, 41.9), (1.3, 43.4)], 8, crease=20)
                k.prism(octagon(1.2), 43.4, 49.9); k.pyramid(octagon(1.12), 4.2, 49.9); finial(k, 0.26, 0.9, z=53.6)
                if k.lod == 0:
                    for x, y in octagon(1.2):
                        pinnacle(k, 0.24, 2.0, x, y, 48.9, 0.5, 0, gablets=False)
            with k.use("trim"):
                for z in (43.3, 46.2, 49.6):
                    k.sweep([(0, 0), (0.12, 0.08), (0.12, 0.2), (0, 0.3)], octagon(1.2), True, z)
            with k.use("louvre"):
                for _ in k.ring(8, 1.2):
                    for z in (44.4, 47.3):
                        k.box(0.3, 0.04, 0.85, 0, 0, z)
                if stairs:
                    for z in range(18, 43, 4):
                        k.box(0.26, 0.04, 0.6, 0, -1.16, z)
        # great pinnacles where the square corners are left over
        for a in (45, 315):
            t = math.radians(a)
            with k.at((AP + 1.0) * math.cos(t), (AP + 1.0) * math.sin(t), 16.0, yaw=a), k.use("white"):
                pinnacle(k, 1.5, 12.8, shaft=0.4, crockets=9)
                for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                    pinnacle(k, 0.45, 5.6, sx * 0.75, sy * 0.75, 2.2, 0.45, 4)
        # lantern: a closed core behind an open screen
        R = 3.55
        w = R * math.tan(math.pi / 8)
        with k.use("white"):
            k.prism(octagon(2.7), 46.0, 54.2, top=False)
            for _ in k.ring(8, R):
                if k.lod == 0:
                    arches = [Polygon(lancet(s * w * 0.48, 46.0, w * 0.82, 7.2, 0.8, 4)) for s in (-1, 1)]
                    plate = shapely.box(-w, 46.0, w, 54.0).difference(shapely.union_all(arches))
                    slab(k, plate, 0, 0.16)
                else:
                    sheet(k, shapely.box(-w, 52.6, w, 54.0))
            for x, y in octagon(R):
                k.box(0.34, 0.34, 8.2, x, y, 46.0); pinnacle(k, 0.34, 2.9, x, y, 54.2, 0.45, 3)
        with k.use("louvre"):
            for _ in k.ring(8, 2.71):
                k.box(0.22, 0.04, 1.3, 0.35, 0, 47.4)
        with k.use("trim"):
            k.sweep([(0, 0), (0.3, 0.2), (0.3, 0.4), (0, 0.55)], octagon(R + 0.1), True, 53.8); k.flat(octagon(R + 0.1), 54.3)
            for _ in k.ring(8, R + 0.05):                           # parapet of hanging half circles, as in photographs 01 and 04
                if k.lod == 0:
                    arcs = [LineString([(s * w / 2 + w / 2 * math.cos(a), 55.75 + 1.1 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 7)]).buffer(0.09, cap_style="flat", join_style="mitre") for s in (-1, 1)]
                    slab(k, shapely.union_all([*arcs, shapely.box(-w, 54.3, w, 54.62), shapely.box(-0.09, 54.3, 0.09, 56.0)]).intersection(shapely.box(-w, 54.3, w, 57)), -0.07, 0.07)
                else:
                    slab(k, shapely.box(-w, 54.3, w, 55.2), -0.07, 0.07)
            with k.nocollide():
                for x, y in octagon(1.0):
                    k.beam((x * (R + 0.2), y * (R + 0.2), 54.0), (x * (R + 1.5), y * (R + 1.5), 54.25), 0.2, 0.24)
        with k.use("white"):
            z0, z1, r0, r1 = 54.3, 73.2, 2.35, 0.5
            k.frustum(octagon(r0), z1 - z0, r1 / r0, z0, top=False)
            if k.lod == 0:
                with k.nocollide():
                    for x, y in octagon(1.0):
                        for i in range(16):
                            f = (i + 0.9) / 17
                            r = r0 + (r1 - r0) * f
                            spike(k, (x * r, y * r, z0 + (z1 - z0) * f), (x * 0.92, y * 0.92, 0), 0.36)
                    for _ in k.ring(8, r0 * 0.98):
                        k.plate(Polygon([(-0.8, 54.3), (0.8, 54.3), (0, 57.2)]), 0.25, -0.12)
            k.lathe([(0.5, 73.0), (0.82, 73.35), (0.82, 73.6), (0.42, 73.9), (0.4, 74.4)], 8, crease=30); finial(k, 1.0, 2.6, z=74.0); finial(k, 0.72, 2.2, z=75.6)
        with k.use("copper"):
            k.sphere(0.32, z=78.2)


def porch(k):
    """Porch of the Mary portal: great arch under an ogee, two doors, gallery with pierced parapet, hipped roof of orange tiles."""
    with k.along((20.1, -21.4), (20.1, -14.2)) as L:
        c, n = L / 2, 6 if k.lod == 0 else 3
        rings = [lancet(c, T, 4.7 - 0.55 * i, 7.0 - 0.42 * i, 0.9, n) for i in range(4)]
        with k.use("white"):
            pierced(k, shapely.box(0, LOW, L, 8.5), [rings[0]])
        y = orders(k, rings, 0.38)
        doors, z = [shapely.box(c + d - 0.6, T, c + d + 0.6, T + 2.9) for d in (-0.75, 0.75)], 5.2
        with k.use("glass"):
            k.mesh(*_glass(rings[-1], y + 0.3), aux=0.4)
        with k.use("trim"):
            holes = [*doors, *[Polygon(foil(c + 0.6 * math.cos(a), z + 0.6 * math.sin(a), 0.29, 4, 6)) for a in np.arange(6) * math.pi / 3], Polygon(foil(c, z, 0.24, 6, 6)), *[Polygon(foil(c + d, 4.05, 0.26, 3, 6)) for d in (-0.95, 0.95)]]
            sheet(k, Polygon(rings[-1]).buffer(0).difference(shapely.union_all(holes if k.lod == 0 else doors)), y)
            k.box(0.26, 0.3, 2.9, c, y - 0.1, T)
            if k.lod == 0:
                k.statue(1.35, "robe", c, y - 0.2, T + 2.95, tris=350)
            hood = lancet(c, T, 5.0, 7.15, 0.9, n)[2:]
            hood[n] = (c, 8.75)
            moulding(k, [(x, h) for x, h in hood], 0.28, 0.22, 0.34)
            string(k, L, 8.25, 0.28, 0.35); frieze(k, L - 2.2, 7.5, 0.6, 0.7, 0.12, 1.1); parapet(k, L - 2.2, 8.5, 1.3, 1.05, 0.2, 1.1, 6); finial(k, 0.35, 1.5, c, -0.1, 8.7)
        for d in doors:
            doorway(k, d, y, 0.15)
        with k.use("white"):
            for x in (0.55, L - 0.55):
                buttress(k, 1.35, [(0.95, LOW), (0.95, T + 0.9), (0.75, T + 1.15), (0.75, 4.1), (0.5, 4.5), (0.5, 8.5), (0, 8.5)], x)
                pinnacle(k, 0.55, 3.4, x, -0.62, 4.3, 0.45, 4); pinnacle(k, 0.75, 5.4, x, 0.1, 8.4, 0.4, 7)
                for dx in (-0.42, 0.42):
                    pinnacle(k, 0.4, 3.6, x + dx, -0.32, 8.4, 0.42, 5)
            with k.at(c, 1.0, 8.5):
                pierced(k, [(-1.15, 0), (1.15, 0), (1.15, 1.2), (0, 3.5), (-1.15, 1.2)], [lancet(0, 0.7, 1.0, 1.7, 0.8, 3)]); k.box(0.2, 0.2, 1.0, 0, 0, 3.3)
            with k.use("louvre"):
                sheet(k, shapely.box(c - 0.6, 9.1, c + 0.6, 11.0), 1.25)
    for p, q in (((20.1, -14.2), (SOUTH, -14.2)), ((SOUTH, -21.4), (20.1, -21.4))):
        with k.along(p, q) as L:
            with k.use("white"):
                sheet(k, shapely.box(0, LOW, L, 8.5))
            plinth(k, L, T + 0.8)
            with k.use("trim"):
                string(k, L, 8.25, 0.25, 0.35); parapet(k, L - 1.0, 8.5, 1.3, 1.05, 0.2, 1.0 if p[0] > 20 else 0.0, 6)
    with k.use("trim"):
        k.flat([(SOUTH, -21.4), (20.1, -21.4), (20.1, -14.2), (SOUTH, -14.2)], 8.5)
    a, b, m, z0, z1 = -20.9, -14.7, -17.8, 8.6, 13.2
    with k.use("roof_porch"):
        k.face([(SOUTH, m, z1), (16.2, m, z1), (19.4, b, z0), (SOUTH, b, z0)]); k.face([(SOUTH, a, z0), (19.4, a, z0), (16.2, m, z1), (SOUTH, m, z1)]); k.face([(19.4, a, z0), (19.4, b, z0), (16.2, m, z1)])
    rod(k, 1.6, 16.2, m, z1)


# ---- roofs ----
def roofs(k):
    """Steep roof of the nave and the choir; over each bay of the aisles a cross roof with a hipped end; the transept with gables."""
    W, hip = 12.8, 8.9                                              # distance from the axis: eaves, tips of the hipped ends
    nave, choir_ = (RIDGE - 17.6) / 4.45, (RIDGE - CHOIR) / 6.45
    dn, dc = (lambda z: (RIDGE - z) / nave), (lambda z: (RIDGE - z) / choir_)
    plain = dict(eaves=0.0, chevrons=0.0)
    for s in (1, -1):
        def plane(pts, **kw):
            p = [(AXIS + s * d, y, z) for d, y, z in pts]
            tiled_roof(k, p if s > 0 else p[::-1], CELL, **kw)
        inner = 4.45 if s > 0 else 3.85                             # the towers stand here
        line = [(0, -29.4), (inner, -29.4), (inner, -21.0), (dn(EAVES), -21.0)]
        for _, c, b in BAYS:
            line += [(dn(CROSS), c), (dn(EAVES), b)]
        line += [(dn(TRANSEPT), 7.0), (0, 7.0)]
        plane([(d, y, RIDGE - nave * d) for d, y in line], **plain)
        plane([(0, 7.0, RIDGE), (dc(TRANSEPT), 7.0, TRANSEPT), (6.45, 11.1, CHOIR), (6.45, YA, CHOIR), (0, YA + 0.3, RIDGE)])
        for a, c, b in BAYS:
            plane([(dn(EAVES), a, EAVES), (W, a, EAVES), (hip, c, CROSS), (dn(CROSS), c, CROSS)], **plain)
            plane([(dn(CROSS), c, CROSS), (hip, c, CROSS), (W, b, EAVES), (dn(EAVES), b, EAVES)], **plain)
            plane([(W, a, EAVES), (W, b, EAVES), (hip, c, CROSS)], crown=0.7)
            f = 0.30
            lucarne(k, AXIS + s * (W - (W - hip) * f), c, EAVES + (CROSS - EAVES) * f, 90 * s)
            rod(k, 1.7, AXIS + s * hip, c, CROSS - 0.1)
            for q in (a, b):
                ridge_roll(k, (AXIS + s * W, q, EAVES), (AXIS + s * hip, c, CROSS), 0.11)
        end = W - 0.4 if s > 0 else 20.4                            # the transept ends in gables, the northern one farther out
        plane([(dn(EAVES), 2.8, EAVES), (end, 2.8, EAVES), (end, 7.0, TRANSEPT), (dn(TRANSEPT), 7.0, TRANSEPT)], **plain)
        plane([(dc(TRANSEPT), 7.0, TRANSEPT), (end, 7.0, TRANSEPT), (end, 11.1, CHOIR), (6.45, 11.1, CHOIR)], **plain)
    apex = (AXIS, YA + 0.3, RIDGE)
    e = [(AXIS + 6.45 * math.cos(math.radians(a)), YA + 6.45 * math.sin(math.radians(a)), CHOIR) for a in range(0, 181, 36)]
    for i, (p, q) in enumerate(zip(e[:-1], e[1:])):
        tiled_roof(k, [p, q, apex], CELL, crown=0.8)
        ridge_roll(k, p, apex, 0.12)
        m = (np.array(p) + np.array(q)) / 2 * 0.82 + np.array(apex) * 0.18
        lucarne(k, *m, 18 + 36 * i + 90)
    ridge_roll(k, e[-1], apex, 0.12); ridge_roll(k, (AXIS, -29.3, RIDGE), apex, 0.15)
    rod(k, 2.2, *apex, 0.07); cross(k, 1.6, "iron", AXIS, YA + 0.3, RIDGE + 2.0)


def fleche(k):
    """Slender dark turret with gilded frames over the crossing."""
    with k.at(AXIS, 7.2):
        with k.use("lead"):
            k.prism(octagon(1.25), 22.5, 29.2, top=False); k.prism(octagon(1.32), 29.6, 33.1); k.pyramid(octagon(1.12), 6.6, 33.0)
            for _ in k.ring(8, 1.4):
                k.plate(Polygon([(-0.5, 33.0), (0.5, 33.0), (0, 34.5)]), 0.35)
        with k.use("gold"):
            k.sweep([(0, 0), (0.42, 0.42), (0.42, 0.68), (0, 0.72)], octagon(1.25), True, 29.0)
            if k.lod == 0:
                for _ in k.ring(8, 1.33):
                    for s in (-1, 1):
                        k.box(0.06, 0.06, 2.6, s * 0.36, -0.02, 30.2)
                for x, y in octagon(1.5):
                    k.sphere(0.1, x, y, 34.6, 6)
            k.sphere(0.24, z=40.9, n=8)
        with k.use("louvre"):
            for _ in k.ring(8, 1.33):
                k.box(0.6, 0.03, 2.4, 0, -0.01, 30.3)
        with k.use("iron"):
            if k.lod == 0:
                for x, y in octagon(1.5):
                    k.box(0.09, 0.09, 1.6, x, y, 33.0)
            k.box(0.12, 0.12, 3.2, z=39.2)
    cross(k, 2.6, "iron", AXIS, 7.2, 42.2, 2, 0.11)


# ---- ground, light, coarse level ----
def terrace(k):
    """Platform along the south side: five steps down to the square, a low wall at the foot of the church."""
    n, rise, run = 5, T / 5, 0.38
    for i in range(n):
        r = (n - 1 - i) * run
        with k.use("paving" if i == n - 1 else "step"):
            k.box(23.6 + r - SOUTH, 22.7 + r, (i + 1) * rise + 1.0, (SOUTH + 23.6 + r) / 2, (-21.5 + 1.2 + r) / 2, -1.0)
    with k.use("step"):
        k.box(0.55, 13.5, 0.5, 15.3, -6.0, T)


def lights(k):
    for q in ((25, -18, 0.6, 260), (25, -5, 0.6, 260), (25, 8, 0.6, 260), (17, 29, 0.6, 220), (0.5, 41, 0.6, 260), (-16, 37, 0.6, 180), (-6, -42, 0.9, 300), (10, -43, 0.9, 340),
              (19, -34, 17, 120), (19, -18, 18, 120), (9.6, -37, 24, 160), (20, -25, 32, 160), (9.6, -37, 38, 160), (0, -22, 36, 140), (15.5, -25.6, 50, 45), (9.6, -32, 50, 45), (4, -25.6, 50, 45),
              (16, -31, 62, 90), (3, -20, 62, 90), (8, 3, 25, 40), (0.4, 32, 22, 60)):
        k.flood(*q)
    k.lamp(14.8, 7.0, 4.6, 5); k.lamp(21.3, -17.8, 4.6, 7); k.lamp(0.5, -32.0, 5.5, 7)


def far(k):
    """Level 2: silhouette and dark windows only."""
    apse = [(AXIS + RA * math.cos(math.radians(a)), YA + RA * math.sin(math.radians(a))) for a in range(0, 181, 36)]
    with k.use("wall"):
        k.prism(shapely.box(NORTH, -21, SOUTH, 11.2), LOW, EAVES, top=False); k.prism(shapely.box(-20.2, -21.2, NORTH, 17.1), LOW, 9.8); k.prism(shapely.box(-20.2, 2.4, NORTH, 11.4), 9.0, CHOIR, top=False)
        k.prism([(AXIS - RA, 11.2), (AXIS + RA, 11.2), *apse], LOW, CHOIR, top=False); k.prism(shapely.box(6.0, 11.2, 13.1, 18.2), LOW, 10.6); k.prism(shapely.box(-14.0, 11.3, AXIS - RA, YA), LOW, 10.2)
        k.prism(shapely.box(-13.5, -30.25, -3.4, -21.1), LOW, 20.0, top=False)
        for p, q, c, h, z in (((SOUTH, 2.9), (SOUTH, 11.2), 4.1, 24.6, EAVES), ((-20.2, 11.4), (-20.2, 2.4), 4.4, 24.6, CHOIR), ((-3.4, -29.7), (4.95, -29.7), 3.9, 27.6, LOW)):
            with k.along(p, q) as L:
                sheet(k, Polygon([(0, z), (L, z), (L, max(z, 17.0)), (c, h), (0, max(z, 17.0))]).buffer(0))
    with k.use("white"):
        cx, cy = TOWER
        k.prism(shapely.box(4.95, -30.6, 14.5, -20.85), LOW, 16.0); k.prism(octagon(1.6, 14.0, -28.9), LOW, 19.9, top=False); k.pyramid(octagon(1.4, 14.0, -28.9), 3.8, 19.9)
        k.prism(octagon(AP, cx, cy), 16.0, 46.6); k.prism(octagon(3.4, cx, cy), 46.6, 55.2); k.frustum(octagon(2.35, cx, cy), 18.9, 0.24, 54.8); k.pyramid(square(0.75, cx, cy), 4.8, 73.4)
        for a in (45, 135, 225, 315):
            x, y = cx + (AP + 0.3) * math.cos(math.radians(a)), cy + (AP + 0.3) * math.sin(math.radians(a))
            k.prism(square(1.1, x, y), 16.0 if a == 225 else 42.5, 49.9, top=False); k.pyramid(square(1.1, x, y), 4.0, 49.9)
        for y in (-29.4, -21.8):
            k.pyramid(square(1.0, 13.47, y), 12.8, 16.0)
        k.prism(shapely.box(SOUTH, -21.4, 20.3, -14.2), LOW, 9.2); k.box(2.8, 2.8, 20.7 - LOW, 12.95, 11.15, LOW); k.pyramid(square(1.25, 12.95, 11.15), 7.2, 20.7)
        k.prism(shapely.box(-20.2, 17.1, -14.0, 27.2), LOW, 13.6)
    with k.use("roof_bela"):
        k.pyramid(octagon(3.75, -8.45, -25.7), 16.3, 20.0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.pyramid(square(1.62, -8.45 + sx * 3.5, -25.7 + sy * 3.05), 6.9, 20.0)
    with k.use("roof_porch"):
        k.pyramid(shapely.box(SOUTH, -20.9, 19.4, -14.7), 4.4, 9.2, (15.0, -17.8))
    with k.use("roof_chapel"):
        k.pyramid(shapely.box(-19.8, 17.5, -14.4, 27.0), 5.0, 13.4)
    with k.use("lead"):
        k.prism(square(1.15, AXIS, 7.2), 22.5, 33.0, top=False); k.pyramid(square(1.2, AXIS, 7.2), 9.0, 33.0)
    with k.use("louvre"):
        with k.at(*TOWER):
            for z0, h in ((17.0, 5.0), (24.9, 6.0), (33.9, 5.6)):
                for _ in k.ring(8, AP + 0.03):
                    sheet(k, shapely.box(-0.6, z0, 0.6, z0 + h))
    with k.use("glass"):
        with k.along((SOUTH + 0.03, -21.0), (SOUTH + 0.03, 11.2)):
            for x, z, h in ((11.6, 5.3, 8.4), (19.6, 5.3, 8.4), (28.0, 7.6, 6.4)):
                sheet(k, lancet(x, z, 2.9, h, 0.85, 2))
        for p, q in zip(apse[:-1], apse[1:]):
            with k.along(p, q) as L:
                sheet(k, shapely.box(L / 2 - 0.6, 4.8, L / 2 + 0.6, 9.8), -0.03); sheet(k, shapely.box(L / 2 - 0.7, 12.0, L / 2 + 0.7, 15.2), -0.03)
        with k.along((-3.4, -29.73), (4.95, -29.73)):
            sheet(k, circle(3.9, 12.6, 2.2, 8), -0.03)


def build(k):
    materials(k)
    if k.lod == 2:
        far(k)
    else:
        for part in (south_side, south_turret, annex, choir, link, chapel, north_side, west_front, bela, tower, porch, fleche, terrace):
            part(k)
    roofs(k)
    lights(k)


# The square before the west front lies at T; to the west and north the terrain is 1 to 2.5 m higher: a gentle ramp (12 %) instead of a bank, laid as nested levels, outermost first.
RAMP = [([(-21 - d, -42 - d), (24 - d, -42 - d), (24 - d, -21), (-21 - d, -21)], T + 0.12 * d) for d in (12.0, 10.5, 9.0, 7.5, 6.0, 4.5, 3.0, 1.5)]
PADS = [*RAMP, ([(-20, -42), (24, -42), (24, -21), (-20, -21)], T), ([(13, -20), (34, -20), (34, 34), (-22, 34), (-22, 24), (13, 24)], 0.0), ([(-27, -21), (-20.3, -21), (-20.3, 34), (-27, 34)], 0.3)]
VIEWS = {"S01": ((50.4, 34.9, 3.9), (-0.1, 2.6, 25.7), 73), "W04": ((42.7, -88.4, 1.7), (11.3, -37.2, 24.3), 57), "S07": ((42.7, -8.5, 2.7), (3.9, 1.5, 14.7), 53),
         "E05": ((-16, 66, 6), (-4, 20, 15), 50), "AIR": ((70, -60, 62), (0, 0, 18), 45), "N": ((-60, -30, 40), (-6, 0, 14), 50)}

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], [VIEWS[v] for v in sys.argv[3:] or VIEWS], (480, 480))
    else:
        light_weight()
        export("matthias_church", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w37135081"], pads=PADS, info={"name": "Matthias Church", "local": "Mátyás-templom", "year": 1896, "by": "Frigyes Schulek"})
