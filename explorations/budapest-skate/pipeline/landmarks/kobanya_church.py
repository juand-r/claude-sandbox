"""Church of Saint Ladislaus in Kobanya (Odon Lechner, 1894 to 1899): orange brick with white panels, helmets of coloured tiles.

Origin: middle of the outline on the map; the tower looks to the south-east (towards -y). z = 0 is the ground at the middle; the square before the tower lies 0.8 m higher.
Dimensions
  plan      OpenStreetMap: outline w1009647917 (30.6 x 64.6 m), high part w1009647918 (nave 10.1 m wide, transept 24.4 m, height 23 m), tower w198958798 (83 m), low parts 10 m
  tower     photograph 02, taken from far away, with the 83 m as measure: dark lantern from 67.5, helmet from 56, clocks 54, belfry windows 37 to 46.5, balcony 34.3, window with four leaves 30,
            gable of the porch 16; the side towers: cross 38.7, lantern 30.6, helmet from 25. Width of the storeys from photograph 07: 11.5 m with its piers at the balcony, 9 m at the clocks.
  details   photographs 03 (nave, transept, flying buttresses), 05 and 06 (helmets), 08 (porch, steps), 04 (roofs from the air)
Guessed: back of the choir (dark in photograph 09), size of the windows of the low parts.

    python landmarks/kobanya_church.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview
from landmarks import shared_4 as s4
from landmarks import shared_group8 as s8
from landmarks import shared_group12 as g12
from landmarks.shared_ground import Ground
from landmarks import shared_lipotvaros as lipot

TY = -25.6                                      # axis of the tower
F = 0.8                                         # height of the square before the tower
NX, EAVE, RIDGE = 5.1, 17.0, 24.6
LOW = [(14.1, -19.3), (14.1, 22.6), (11.5, 27.1), (7.5, 30.4), (2.6, 32.2), (-2.6, 32.2), (-7.5, 30.4), (-11.5, 27.1), (-14.1, 22.6), (-14.1, -19.3)]


def materials(k):
    k.material("brick", "#a08069", pattern="brick", size=(0.29, 0.085), color2="#8b7360", vary=0.16, line=0.01)
    k.material("trim", "#bfa784", rough=0.9, vary=0.12)
    k.material("panel", "#c2beb4", rough=0.75, pattern="brick", size=(0.29, 0.085), color2="#a9a499", vary=0.05, line=0.008)
    k.material("plinth", "#b59a8c", rough=0.85, pattern="ashlar", size=(1.5, 0.6), color2="#927b70", vary=0.09, line=0.012)
    k.material("roof", "#a2925f", rough=0.5, pattern="diamond", size=(0.95, 0.95), color2="#8c7a48", color3="#4d6350", vary=0.12)
    k.material("helmet", "#d2cbbb", rough=0.45, pattern="diamond", size=(0.95, 1.25), color2="#8b9886", color3="#9d6743", vary=0.1)
    k.material("orange", "#a06c48", rough=0.6, vary=0.14)
    k.material("glass", "#23282a", rough=0.12, kind="window", pattern="panes", size=(0.4, 0.4), color2="#42413b", line=0.035, lit=0.25)
    k.material("shade", "#38352f", rough=0.9, pattern="bands", size=(0.16, 0.12), color2="#171610", vary=0.08)
    k.material("metal", "#33383a", rough=0.6, metal=0.3, vary=0.08)
    k.material("gold", "#b08b3d", rough=0.35, metal=0.7, vary=0.06)
    k.material("door", "#2e2621", rough=0.7, pattern="planks", size=(0.24, 2.4), color2="#191411", vary=0.1, line=0.02)
    k.material("mosaic", "#a78338", rough=0.5, metal=0.2, pattern="ashlar", size=(0.4, 0.8), color2="#4b6480", vary=0.25, line=0.05)
    k.material("clock", "#d3d6cc", rough=0.5, vary=0.02)
    k.material("black", "#1b2422", rough=0.6, vary=0.05)
    k.material("step", "#bf9f96", rough=0.8, vary=0.08)
    k.material("statue", "#b3a48c", rough=0.9, vary=0.08)
    k.material("inside", "#8b8478", rough=0.95, vary=0.06)


def bulb(k, prof, z, ribs=True, lantern=1.0, gold=True):
    """Eight-sided helmet: profile [(distance of the sides, height)], ribs with thorns, dark lantern, spike and golden cross; lantern: its size."""
    n = 8
    rings = [np.array([(*p, z + h) for p in g12.octagon(r)]) for r, h in (prof if k.lod < 2 else [prof[0], prof[len(prof) // 2], prof[-1]])]
    with k.use("helmet"):
        at = 0.0
        for a, b in zip(rings[:-1], rings[1:]):
            up = np.linalg.norm((a[0] + a[1] - b[0] - b[1]) / 2)
            for i in range(n):
                j = (i + 1) % n
                w0, w1 = np.linalg.norm(a[i] - a[j]) / 2, np.linalg.norm(b[i] - b[j]) / 2
                k.face([a[i], a[j], b[j], b[i]], uv=[[-w0, at], [w0, at], [w1, at + up], [-w1, at + up]])
            at += up
    if k.lod < 2 and ribs:
        with k.use("orange"):
            for i in range(n):
                for a, b in zip(rings[:-1], rings[1:]):
                    k.beam(a[i], b[i], 0.24 * lantern + 0.06, 0.24 * lantern + 0.06, caps=False)
                    if k.lod == 0:
                        m = max(1, int(np.linalg.norm(b[i] - a[i]) / 0.62))
                        for t in range(m):
                            p = a[i] + (b[i] - a[i]) * (t + 0.5) / m
                            o = np.array([*a[i][:2], 0]) / np.linalg.norm(a[i][:2])
                            s4.spike(k, p + o * 0.1, o, 0.2 * lantern + 0.05)
    r, h = prof[-1]
    q = lantern
    with k.at(0, 0, z + h), k.use("metal"):
        if k.lod == 2:
            k.pyramid(g12.octagon(1.1 * q), 13.0 * q, 0)
        else:
            k.prism(g12.octagon(r + 0.12), -0.1, 0.25 * q)
            k.prism(g12.octagon(1.0 * q), 0.25 * q, 2.9 * q)
            with k.use("shade"):
                for a, b in g12.sides(g12.octagon(1.0 * q)):
                    with k.along(a, b) as L:
                        s4.sheet(k, shapely.box(L * 0.2, 0.7 * q, L * 0.8, 2.3 * q), -0.02)
            k.prism(g12.octagon(1.35 * q), 2.9 * q, 3.2 * q); k.flat(g12.octagon(1.35 * q), 2.9 * q, up=False)
            k.pyramid(g12.octagon(0.92 * q), 14.0 * q, 3.2 * q)
            for x, y in g12.octagon(1.2 * q):
                s4.pinnacle(k, 0.16 * q, 1.4 * q, x, y, 3.2 * q, crockets=0, gablets=False)
            with k.use("gold"):
                k.lathe([(0.42 * q, 9.6 * q), (0.5 * q, 9.9 * q), (0.32 * q, 12.6 * q), (0.42 * q, 12.8 * q), (0.1 * q, 13.0 * q)], 8)
        s4.cross(k, 3.0 * q, "gold", 0, 0, 12.7 * q, t=0.2 * q)


def leaves(x, z, r):
    """Opening with four round leaves."""
    return s4.foil(x, z, r, 4, 8)


def storey(k, half, z0, z1, draw, piers=1.5, out=0.55, pier_top=None):
    """Square storey of the tower round the origin; draw(k, L, i) returns the holes of side i; piers of brick on the corners."""
    ring = g12.rect_ring(-half, half, -half, half)
    for i, (a, b) in enumerate(g12.sides(ring)):
        with k.along(a, b) as L:
            holes = draw(k, L, i) if k.lod < 2 else []
            with k.use("panel"):
                s4.pierced(k, [(0, z0), (L, z0), (L, z1), (0, z1)], holes)
    with k.use("brick"):
        for x, y in ring:
            with k.at(x, y, 0, yaw=math.degrees(math.atan2(y, x)) + 90):
                q = piers / 2
                k.prism([(-q, -out), (q, -out), (q * 1.6, out * 0.9), (-q * 1.6, out * 0.9)], z0, pier_top or z1)


def tower(k):
    # porch: three open arches under gables, steps
    porch = [(-8.1, -19.4), (-8.1, -27.3), (-4.3, -32.0), (4.3, -32.0), (8.1, -27.3), (8.1, -19.4)]
    with k.at(0, 0, F):
        for (a, b), (w, h, gw, gz, gh) in zip(list(zip(porch[1:-1], porch[2:])), ((2.6, 6.6, 4.4, 8.2, 4.6), (4.6, 8.0, 6.6, 9.0, 7.0), (2.6, 6.6, 4.4, 8.2, 4.6))):
            with k.along(a, b) as L:
                c = L / 2
                arch = s4.lancet(c, 1.2, w, h - 1.2, 0.5, 6 if k.lod == 0 else 3)
                body = shapely.union_all([shapely.box(0, 1.2 if k.lod < 2 else -1.6, L, 9.4), Polygon([(c - gw / 2, gz), (c + gw / 2, gz), (c, gz + gh)])])
                with k.use("brick"):
                    s4.pierced(k, body, [arch] if k.lod < 2 else [])
                if k.lod == 2:
                    with k.use("door"):
                        s4.sheet(k, arch, -0.05)
                    continue
                with k.use("brick"):
                    s4.rim(k, arch, 0, 1.1)
                    g12.arc_sweep(k, [(w / 2 + 0.75, 0), (w / 2 + 0.75, -0.2), (w / 2 + 0.05, -0.2), (w / 2, 0.25)], h - w / 2, 0, 180, 14, c)
                with k.use("panel"):
                    s4.sheet(k, [(c - gw * 0.3, gz + 0.55 if w < 3 else gz + 0.3), (c + gw * 0.3, gz + 0.55 if w < 3 else gz + 0.3), (c, gz + gh * 0.82)], -0.05)
                with k.use("trim"):
                    s4.gable_coping(k, gw, gh, gz, out=0.3, t=0.3, depth=0.5, x=c, crockets=6, size=0.28)
                    for s in (-1, 1):                               # columns that carry the arch
                        k.lathe([(0.42, 1.2), (0.42, 1.5), (0.3, 1.7), (0.28, h - w / 2 - 0.9), (0.45, h - w / 2 - 0.2), (0.45, h - w / 2)], 10, c + s * (w / 2 + 0.32), -0.28, 0)
                        s4.pinnacle(k, 0.6, 3.0, c + s * (gw / 2 + 0.1), -0.1, gz, crockets=3)
                    k.box(0.5, 0.5, 0.5, c, 0, gz + gh)
                with k.use("gold"):
                    if k.lod == 0 and w > 3:
                        for d, e in ((0.5, 0.1), (0.1, 0.5)):
                            s4.sheet(k, shapely.box(c - d, gz + 2.3 - e, c + d, gz + 2.3 + e), -0.08)
                with k.use("statue"):
                    k.statue(2.6 if w > 3 else 2.0, "robe", c, 0, gz + gh + 0.5, res=0.08, tris=380)
                with k.use("plinth"):
                    s8.block(k, 0, c - w / 2, -1.6, 1.2, 0.15); s8.block(k, c + w / 2, L, -1.6, 1.2, 0.15)
        with k.use("brick"):                                        # piers between the arches, side walls
            for x, y in porch[1:-1]:
                with k.at(x, y, 0, yaw=math.degrees(math.atan2(y + 22, x)) + 90):
                    s4.buttress(k, 1.7, [(0.9, 0), (0.9, 7.6), (0.35, 9.0), (0.35, 9.6)])
            for a, b in ((porch[0], porch[1]), (porch[4], porch[5])):
                g12.lancet_wall(k, a, b, -1.6, 9.4)
        if k.lod < 2:
            with k.use("trim"):
                for x, y in porch[1:-1]:
                    s4.pinnacle(k, 0.8, 4.2, x * 0.98, y + 0.2, 9.4, crockets=4)
            with k.use("inside"):                                   # room of the porch: floor, ceiling, back wall with the door
                p = [(-7.0, -19.9), (-7.0, -26.8), (-3.8, -30.9), (3.8, -30.9), (7.0, -26.8), (7.0, -19.9)]
                k.flat(p, 8.4, up=False)
                for a, b in zip(p[1:-1], p[2:]):                    # insides of the walls beside the arches
                    w = 4.6 if abs(a[1] - b[1]) < 0.1 else 2.6
                    with k.along(b, a) as L:
                        s4.pierced(k, shapely.box(0, 1.2, L, 8.4), [s4.lancet(L / 2, 1.2, w + 0.3, (8.0 if w > 3 else 6.6) - 1.05, 0.5, 6 if k.lod == 0 else 3)])
                for a, b in ((p[0], p[1]), (p[4], p[5])):
                    g12.lancet_wall(k, b, a, 1.2, 8.4)
            with k.at(-7.0, -20.6, 0):
                hole = s4.lancet(7.0, 1.2, 3.2, 5.6, 0.5, 6)
                with k.use("brick"):
                    s4.pierced(k, shapely.box(0, 1.2, 14.0, 8.4), [hole])
                s4.doorway(k, shapely.box(5.4, 1.2, 8.6, 5.2), 0, 0.4)
                with k.use("mosaic"):
                    s4.sheet(k, Polygon(hole).difference(shapely.box(0, 0, 14, 5.2)), 0.25)
                with k.use("trim"):
                    s4.rim(k, hole, 0, 0.25)
                    g12.arc_sweep(k, [(2.0, 0), (2.0, -0.15), (1.6, -0.15), (1.6, 0)], 5.2, 0, 180, 12, 7.0)
            with k.use("step"):
                k.flat([(-7.0, -20.6), (-7.0, -27.0), (-4.0, -32.0), (4.0, -32.0), (7.0, -27.0), (7.0, -20.6)], 1.2)
                for (a, b), w in zip(zip(porch[1:-1], porch[2:]), (3.2, 5.6, 3.2)):
                    with k.along(a, b) as L:
                        k.box(w, 0.5, 1.2, L / 2, -0.25, 0)
                        g12.steps(k, L / 2 - w / 2, L / 2 + w / 2, -0.5, 1.2, 8, 0.36)
        with k.use("roof"):
            k.flat(porch, 9.4)
            for (a, b), (gw, gz, gh) in zip(zip(porch[1:-1], porch[2:]), ((4.4, 8.2, 4.6), (6.6, 9.0, 7.0), (4.4, 8.2, 4.6))):
                with k.along(a, b) as L:
                    c = L / 2
                    k.face([[c + gw / 2, 0, gz], [c + gw / 2, 4.0, gz], [c, 4.0, gz + gh], [c, 0, gz + gh]]); k.face([[c - gw / 2, 4.0, gz], [c - gw / 2, 0, gz], [c, 0, gz + gh], [c, 4.0, gz + gh]])
    with k.at(0, TY, 0):
        # storey with the window of four leaves
        def low(k, L, i):
            c = L / 2
            hole = leaves(c, 27.6, 1.75)
            with k.use("trim"):
                s4.rim(k, hole, 0, 0.4)
                if k.lod == 0:
                    s4.sheet(k, Polygon(leaves(c, 27.6, 2.15)).difference(Polygon(hole)), -0.08); s4.rim(k, leaves(c, 27.6, 2.15), -0.08, 0, outward=True)
                    for d, e in ((1.7, 0.05), (0.05, 1.7)):
                        s4.sheet(k, shapely.box(c - d, 27.6 - e, c + d, 27.6 + e), 0.3)
                    s4.frieze(k, L - 2.4, 31.6, 1.05, 0.9, 0.12, 1.2, mat="brick")
            with k.use("glass"):
                s4.sheet(k, hole, 0.4)
            with k.use("brick"):
                s8.block(k, 1.0, L - 1.0, 21.4, 22.0, 0.12); s8.block(k, 1.0, L - 1.0, 23.4, 24.0, 0.12)
                for x in (c - 1.5, c + 1.5):
                    s8.block(k, x - 0.25, x + 0.25, 17.0, 21.4, 0.1)
            return [hole]
        storey(k, 5.0, 9.0, 33.0, low, 2.1, 0.75)
        with k.use("brick"):
            for i in range(4):                                      # stepped piers beside the storey
                with k.at(yaw=90 * i), k.at(-5.0, -5.0, 0):
                    for x in (0.75, 9.25):
                        s4.buttress(k, 1.3, [(1.0, 9.0), (1.0, 20.0), (0.6, 21.4), (0.6, 32.0), (0.2, 33.4)], x)
            k.flat(g12.rect_ring(-5.0, 5.0, -5.0, 5.0), 33.0)
        if k.lod < 2:                                               # balcony
            with k.use("trim"):
                for i in range(4):
                    with k.at(yaw=90 * i), k.at(-5.0, -5.0, 0):
                        s4.string(k, 10.0, 20.6, 0.2, 0.3); s4.string(k, 10.0, 32.8, 0.3, 0.4)
                        s4.parapet(k, 6.6, 33.2, 1.5, 0.9, 0.2, 1.7)
                        for x in (0.6, 9.4):
                            s4.pinnacle(k, 0.8, 5.4, x, -0.2, 32.6, crockets=5)
        # belfry
        def bells(k, L, i):
            hole = s4.gothic_window(k, L / 2, 36.8, 1.9, 9.6, 0, 0.45, 0.16, 0.5, glass="shade", sill=False)
            with k.use("brick"):
                s8.block(k, 1.2, 1.9, 33.0, 48.0, 0.14); s8.block(k, L - 1.9, L - 1.2, 33.0, 48.0, 0.14); s8.block(k, 1.9, L - 1.9, 35.6, 36.2, 0.14)
                s4.frieze(k, L - 3.8, 47.2, 0.95, 0.9, 0.14, 1.9, mat="brick")
            with k.use("brick"):
                s8.block(k, 1.2, L - 1.2, 48.0, 49.8, 0.14)
            with k.use("trim"):
                s4.string(k, L, 49.6, 0.35, 0.5)
            return [hole]
        storey(k, 4.35, 33.0, 50.0, bells, 1.9, 0.6)
        if k.lod < 2:
            with k.use("trim"):
                for x, y in g12.rect_ring(-4.9, 4.9, -4.9, 4.9):
                    s4.pinnacle(k, 0.62, 4.0, x, y, 42.0, crockets=4)
        # clocks under gables
        def dial(k, L, i):
            c = L / 2
            with k.use("trim"):
                g12.arc_sweep(k, [(1.75, 0), (1.75, -0.16), (1.35, -0.16), (1.35, 0)], 54.0, 0, 360, 24, c)
            if i in (0, 1, 3):
                g12.clock(k, c, 54.0, 1.35)
            else:
                with k.use("glass"):
                    g12.disc(k, c, 54.0, 1.35, -0.1, 20)
            return []
        storey(k, 3.9, 50.0, 56.4, dial, 1.6, 0.55, 57.0)
        for i in range(4):
            with k.at(yaw=90 * i), k.at(0, -3.9, 0):
                with k.use("brick"):
                    s4.sheet(k, [(-2.9, 56.4), (2.9, 56.4), (0, 61.4)])
                if k.lod < 2:
                    with k.use("panel"):
                        s4.sheet(k, [(-1.5, 56.9), (1.5, 56.9), (0, 59.6)], -0.05)
                with k.use("trim"):
                    s4.gable_coping(k, 5.8, 5.0, 56.4, out=0.2, t=0.28, depth=0.5, crockets=6, size=0.26); s4.finial(k, 0.28, 1.2, 0, 0, 61.6)
                with k.use("helmet"):
                    k.face([[2.9, 0, 56.4], [2.9, 1.2, 56.4], [0, 2.4, 61.4], [0, 0, 61.4]]); k.face([[-2.9, 1.2, 56.4], [-2.9, 0, 56.4], [0, 0, 61.4], [0, 2.4, 61.4]])
        with k.use("trim"):
            for x, y in g12.rect_ring(-3.9, 3.9, -3.9, 3.9):
                s4.pinnacle(k, 0.7, 4.0, x, y, 56.6, crockets=4)
            k.flat(g12.rect_ring(-3.9, 3.9, -3.9, 3.9), 56.4)
        bulb(k, [(3.75, 0), (3.85, 1.8), (3.7, 4.0), (3.3, 6.2), (2.7, 8.2), (1.9, 10.0), (1.15, 11.3)], 56.3)
        # stair turret at the side
        with k.at(6.6, 3.4, 0):
            t = g12.octagon(1.5)
            with k.use("brick"):
                k.prism(t, 9.0, 33.4)
            with k.use("trim"):
                k.prism(g12.octagon(1.75), 33.0, 33.6); k.flat(g12.octagon(1.75), 33.0, up=False)
            with k.use("metal"):
                k.pyramid(g12.octagon(1.6), 6.0, 33.6)


def side_towers(k):
    """Two small towers on the front corners of the low part."""
    for s in (-1, 1):
        with k.at(11.4 * s, -17.0, 0):
            ring = g12.octagon(2.6)
            for i, (a, b) in enumerate(g12.sides(ring)):
                L = math.dist(a, b)
                with k.along(a, b):
                    win = [s4.circle(L / 2, 19.0, 0.62, 12)] if k.lod < 2 else []
                    with k.use("panel"):
                        s4.pierced(k, [(0, -1.0), (L, -1.0), (L, 21.4), (0, 21.4)], win)
                    for w in win:
                        with k.use("trim"):
                            s4.rim(k, w, 0, 0.25); g12.arc_sweep(k, [(0.85, 0), (0.85, -0.1), (0.62, -0.1), (0.62, 0)], 19.0, 0, 360, 12, L / 2)
                        with k.use("glass"):
                            s4.sheet(k, w, 0.25)
                    with k.use("brick"):
                        for x in (0, L):
                            s8.block(k, x - 0.3, x + 0.3, -1.0, 21.4, 0.16)
                        for z in (3.4, 10.2, 16.6, 20.4):
                            s8.block(k, 0.3, L - 0.3, z, z + 0.7, 0.14)
                        s4.sheet(k, [(0, 21.4), (L, 21.4), (L / 2, 24.2)])
                    with k.use("trim"):
                        s4.gable_coping(k, L, 2.8, 21.4, out=0.12, t=0.2, depth=0.35, x=L / 2, crockets=3, size=0.2)
                        if k.lod < 2:
                            s4.pinnacle(k, 0.4, 2.6, 0, -0.05, 21.2, crockets=3)
            bulb(k, [(2.4, 0), (2.5, 1.2), (2.35, 3.0), (1.9, 5.0), (1.2, 6.8), (0.62, 7.9)], 21.4, lantern=0.56)


def panelled(k, a, b, z0, z1, wins=(), gable=0.0, n=1, x0=0.6):
    """Wall of white panels between strips of brick: n fields; wins as for g12.lancet_wall."""
    with k.use("panel"):
        L = g12.lancet_wall(k, a, b, z0, z1, wins, gable)
    with k.along(a, b):
        with k.use("plinth"):
            if z0 < 2:
                s8.block(k, 0, L, z0 - 1.6, 1.0, 0.16)
        if k.lod == 2:
            return L
        with k.use("brick"):
            for i in range(n + 1):
                x = i * L / n
                s8.block(k, max(0, x - x0), min(L, x + x0), max(z0, 1.0), z1, 0.14)
            s8.block(k, 0, L, z1 - 1.4, z1, 0.12)
            if z0 < 2:
                s8.block(k, 0, L, 1.0, 2.2, 0.12)
            s4.frieze(k, L - 2 * x0, z1 - 2.1, 1.15, 0.8, 0.12, x0, mat="brick")
        with k.use("trim"):
            s4.string(k, L, z1 - 0.35, 0.3, 0.4)
    return L


def body(k):
    # low part: aisles, chapels, passage round the choir
    for a, b in zip(LOW[:-1], LOW[1:]):
        L = math.dist(a, b)
        n = 7 if L > 20 else 1
        if L > 20:
            wins = [dict(x=(i + 0.5) * L / n, z=3.2, w=1.5, h=4.6, lights=2, depth=0.4, inset=0.16, sharp=0.55, hood=0.14) for i in range(n) if not 2.4 < i < 3.6]
        else:
            wins = [dict(x=L / 2, z=3.6, w=1.7, h=3.6, lights=2, depth=0.4, inset=0.16, sharp=0.55, hood=0.14)]
        panelled(k, a, b, 0.0, 10.0, wins, n=n, x0=0.5)
        if k.lod < 2:
            with k.along(a, b):
                for i in range(n if L > 20 else 1):
                    with k.use("brick"):
                        s4.buttress(k, 0.9, [(1.0, -1.6), (1.0, 5.6), (0.6, 6.6), (0.6, 10.0)], i * L / n)
                    with k.use("trim"):
                        s4.pinnacle(k, 0.62, 3.6, i * L / n, -0.2, 10.0, crockets=4)
    with k.use("panel"):                                            # front of the aisles beside the porch, with a sloping top
        for s in (-1, 1):
            q = [[8.0 * s, -19.4, -1.6], [14.1 * s, -19.4, -1.6], [14.1 * s, -19.4, 10.0], [5.0 * s, -19.4, 17.0], [5.0 * s, -19.4, 9.0], [8.0 * s, -19.4, 9.0]]
            k.face(q if s > 0 else q[::-1]); k.face([[x, y + 0.5, z] for x, y, z in (q[::-1] if s > 0 else q)])
            if k.lod < 2:
                with k.use("brick"):
                    k.beam((13.6 * s, -19.5, 10.2), (4.9 * s, -19.5, 17.0), 0.5, 0.9, up=(0, -1, 0))
    # roofs of the low part
    with k.use("roof"):
        for s in (-1, 1):
            for y0, y1 in ((-19.3, 3.5), (13.2, 22.6)):
                q = [[14.4 * s, y0, 9.9], [14.4 * s, y1, 9.9], [NX * s, y1, 13.4], [NX * s, y0, 13.4]]
                k.face(q if s > 0 else q[::-1])
            q = [[14.4 * s, 3.5, 9.9], [14.4 * s, 13.2, 9.9], [12.2 * s, 13.2, 10.8], [12.2 * s, 3.5, 10.8]]
            k.face(q if s > 0 else q[::-1])
        inner = [(NX, 22.6), (NX, 24.2), (NX, 24.2), (1.6, 24.2), (-1.6, 24.2), (-NX, 24.2), (-NX, 24.2), (-NX, 22.6)]
        for i in range(7):
            a, b, c, d = LOW[1 + i], LOW[2 + i], inner[i + 1], inner[i]
            q = [[*a, 9.9], [*b, 9.9], [*c, 13.4]] + ([[*d, 13.4]] if c != d else [])
            k.face(q)
    # nave
    for s in (-1, 1):
        for y0, y1, n in ((-20.5, 3.4, 4), (13.2, 24.2, 2)):
            p, q = ((NX, y0), (NX, y1)) if s > 0 else ((-NX, y1), (-NX, y0))
            L = y1 - y0
            panelled(k, p, q, 10.0, EAVE, [dict(x=(i + 0.5) * L / n, z=13.6, w=1.6, h=2.7, lights=2, depth=0.35, inset=0.14, sharp=0.55) for i in range(n)], n=n, x0=0.45)
            if n == 4 and k.lod < 2:                                # flying buttresses
                with k.use("brick"):
                    for i in range(1, 4):
                        y = y0 + i * L / n
                        k.beam((13.6 * s, y, 11.4), (NX * s, y, 15.6), 0.5, 0.9)
    panelled(k, (NX, 24.2), (-NX, 24.2), 10.0, EAVE, [dict(x=NX + c, z=13.2, w=1.5, h=3.0, lights=2, depth=0.35, inset=0.14, sharp=0.55) for c in (-2.2, 2.2)], n=2, x0=0.45)
    g12.saddle(k, NX, -21.4, 20.0, EAVE, RIDGE, 0.35)
    with k.use("roof"):
        e, z = 5.45, EAVE - 0.5
        k.face([[e, 20.0, z], [e, 24.55, z], [0, 20.0, RIDGE]]); k.face([[-e, 24.55, z], [-e, 20.0, z], [0, 20.0, RIDGE]]); k.face([[e, 24.55, z], [-e, 24.55, z], [0, 20.0, RIDGE]])
    with k.use("panel"):
        f = [[-NX, -20.5, 9.0], [NX, -20.5, 9.0], [NX, -20.5, EAVE], [0, -20.5, RIDGE], [-NX, -20.5, EAVE]]
        k.face(f)
    # transept with gables
    for s in (-1, 1):
        with k.at(0, 8.35, 0, yaw=90 if s > 0 else -90):
            hw, end = 4.9, -13.4
            rose = s4.circle(0, 19.6, 0.85, 14)
            with k.at(0, end, 0):
                win = s4.gothic_window(k, 0, 8.4, 2.6, 6.8, 3, 0.5, 0.2, 0.55, hood=0.2)
                door = s4.lancet(0, 0.8, 2.2, 4.0, 0.5, 5)
                with k.use("panel"):
                    s4.pierced(k, [(-hw, -1.6), (hw, -1.6), (hw, EAVE), (0, RIDGE), (-hw, EAVE)], [win, rose, door] if k.lod < 2 else [])
                if k.lod < 2:
                    s4.doorway(k, door, 0, 0.6)
                    with k.use("glass"):
                        s4.sheet(k, rose, 0.3)
                    with k.use("trim"):
                        s4.rim(k, rose, 0, 0.3); g12.arc_sweep(k, [(1.2, 0), (1.2, -0.1), (0.85, -0.1), (0.85, 0)], 19.6, 0, 360, 14)
                        s4.gable_coping(k, 4.4, 3.4, 4.6, out=0.5, t=0.25, depth=0.1, crockets=4, size=0.24)
                    with k.use("brick"):
                        for x in (-hw, hw - 1.1):
                            s8.block(k, x, x + 1.1, -1.6, EAVE, 0.16)
                        for z in (6.9, EAVE - 0.6):
                            s8.block(k, -hw + 1.1, hw - 1.1, z, z + 0.7, 0.14)
                    with k.use("plinth"):
                        s8.block(k, -hw, -1.1, -1.6, 1.0, 0.22); s8.block(k, 1.1, hw, -1.6, 1.0, 0.22)
                    with k.use("step"):
                        k.box(3.2, 1.0, 1.9, 0, -0.5, -1.1); g12.steps(k, -1.6, 1.6, -1.0, 0.8, 6)
                with k.use("trim"):
                    s4.gable_coping(k, 2 * hw, RIDGE - EAVE, EAVE, out=0.3, t=0.3, depth=0.6, crockets=9, size=0.3)
                    for x in (-hw, hw):
                        s4.pinnacle(k, 0.9, 5.6, x, 0.1, EAVE - 0.8, crockets=5)
                    s4.finial(k, 0.35, 1.5, 0, 0.1, RIDGE + 0.3)
            g12.saddle(k, hw, end + 0.2, 0.0, EAVE, RIDGE, 0.3)
            with k.use("brick"):
                g12.lancet_wall(k, (hw, end), (hw, -NX), 9.0, EAVE); g12.lancet_wall(k, (-hw, -NX), (-hw, end), 9.0, EAVE)
    side_towers(k)
    # crest and turret on the crossing
    with k.use("metal"):
        if k.lod < 2:
            k.box(0.12, 40, 0.35, 0, -1, RIDGE - 0.05)
        with k.at(0, 8.35, 0):
            k.prism(g12.octagon(0.85), 22.5, 28.2)
            k.prism(g12.octagon(1.1), 28.2, 28.6); k.flat(g12.octagon(1.1), 28.2, up=False)
            with k.at(0, 0, 28.6):
                lipot.spire(k, 0.85, 9.0, rows=8, size=0.18)
            s4.cross(k, 2.0, "gold", 0, 0, 37.2)


def build(k):
    materials(k)
    tower(k)
    body(k)
    for x, y, p in ((-12, -44, 60), (12, -44, 60), (0, -48, 60), (-24, -14, 34), (24, -14, 34), (-24, 16, 30), (24, 16, 30), (0, 44, 28)):
        k.flood(x, y, 1.2, p)
    k.lamp(0, -26, 8.4, 20)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        at = dict(e=6915.85, n=-1194.02, front=151.5, ground=g12.ground("kobanya_church"))
        s8.export("kobanya_church", build, smallest=0.4, **at, replaces=["w1009647917"], rays=(48, 24, 16),
                  pads=[([(-11.5, -37), (11.5, -37), (11.5, -19), (-11.5, -19)], F)] + Ground(**at).apron([(-11.5, -19), (-11.5, -37), (11.5, -37), (11.5, -19)], F, 9),
                  info={"name": "Szent László-templom", "name_en": "Church of Saint Ladislaus, Kobanya", "year": 1899, "architect": "Ödön Lechner"})
