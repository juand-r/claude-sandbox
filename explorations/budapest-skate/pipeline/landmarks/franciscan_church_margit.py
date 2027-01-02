"""Franciscan church of Saint Stephen the First Martyr, Margit korut 23: built 1731 to 1770, front by Mate Nopauer; two towers and a hollow front between them, yellow and white.

Measured: distance of the tower axes (13.56 m) and the nave from the map. Heights and all parts of the front from photographs 01 and 03 of 2015, whose focal length is known, solved together
(5 and 9 pixels off): main cornice 13.3, string course 15.4, second cornice 22.9, top cornice 30.9, roof tips 35.6, ball 37.0, cross 39.9 m; ridge of the nave about 25, its gutter about 16 m.
The hollow between the towers from 02. The roof of the south tower is of green copper, that of the north tower dark (03, 05).
Guessed: windows of the long sides, choir and its roof.

z = 0 lies 113.38 m above the sea; the pavement before the front is at -0.3 to -0.4 m.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_14 as s14  # noqa: E402
import shared_4 as s4  # noqa: E402
import shared_group8 as s8  # noqa: E402
import shared_known_buda as kb  # noqa: E402
from kit.kit import arched, preview, rect  # noqa: E402

E, N, FRONT, GROUND = -442.8, 1637.7, 108.0, 113.38
TOWERS = (-6.735, 6.825)                                           # axes, seen from the street: south tower left, north tower right
YT = -15.5                                                         # middle of the towers
H1, H2, H3 = 2.5, 2.3, 2.07                                        # half width of the three storeys
FOOT = -2.0
CORN = (12.4, 0.9, 0.78)                                           # main cornice: lower edge, height, how far it reaches out
HOLLOW = [(-4.235, -17.1), (-3.05, -16.55), (-1.75, -16.1), (1.75, -16.1), (3.05, -16.55), (4.325, -17.1)]     # wall between the towers
NAVE, YN = 8.67, 11.35                                             # half width and end of the nave
EAVE, RIDGE, SLOPE = 15.9, 25.2, 1.01                              # height of the gutter and of the ridge, rise of the roof for each metre


def materials(k):
    k.material("wall", "#c29c5e", vary=0.07)
    k.material("trim", "#cbc8be", vary=0.05)
    k.material("stone", "#766b5d", vary=0.14)
    k.material("plinth", "#8c857a", vary=0.14, pattern="ashlar", size=(1.1, 0.55), line=0.02, color2="#6b655c")
    k.material("shadow", "#a19e95", vary=0.05)
    k.material("statue", "#6f665a", vary=0.12)
    k.material("glass", "#30363a", rough=0.15, kind="window", pattern="panes", size=(0.62, 0.8), line=0.05, color2="#1d2224", lit=0.3)
    k.material("louvre", "#1c2526", pattern="planks", size=(3.0, 0.2), line=0.06, color2="#0c1112", vary=0.1)
    k.material("shutter", "#46616a", pattern="planks", size=(3.0, 0.14), line=0.04, color2="#2c4148", vary=0.1)
    k.material("door", "#1d3f2d", rough=0.6, pattern="planks", size=(0.5, 5.0), line=0.02, color2="#122a1d", vary=0.1)
    k.material("tiles", "#a3573a", pattern="tiles", size=(0.2, 0.3), line=0.015, color2="#7c3e29", vary=0.12)
    k.material("copper", "#79a593", rough=0.65, pattern="seams", size=(0.5, 4.0), line=0.03, color2="#58806f", vary=0.14)
    k.material("slate", "#363c3e", rough=0.55, pattern="seams", size=(0.5, 4.0), line=0.03, color2="#23282a", vary=0.12)
    k.material("iron", "#2b2d2d", rough=0.5, metal=0.5)
    k.material("gold", "#a98d4a", rough=0.35, metal=0.7)


def pilaster(k, x0, x1):
    """Flat pillar of the main storey from the plinth to the main cornice."""
    if k.lod == 2:                                                 # plates without edges have to meet at the corners of the tower
        x0, x1 = x0 - 0.16 * (x0 == -H1), x1 + 0.16 * (x1 == H1)
    kb.plate(k, x0, x1, 0.7, 12.4, 0.16)
    if k.lod < 2:
        s8.block(k, x0 - 0.05, x1 + 0.05, 3.45, 3.95, 0.23)
        s8.block(k, x0 - 0.06, x1 + 0.06, 11.15, 11.3, 0.24); s8.block(k, x0 - 0.1, x1 + 0.1, 11.36, 11.56, 0.32)


def tower_foot(k, t):
    """Front of the main storey of a tower: low window, tall window with stucco, niche with a saint."""
    low = kb.round_top(k, 0.05, 1.05, 1.1, 1.38)
    tall = rect(0, 4.78, 1.4, 2.35)
    holy = arched(0, 8.5, 1.24, 2.5, "open")
    with k.at(t, YT - H1, 0):
        with k.use("wall"):
            k.wall(1, 1, [low, tall] + ([holy] if k.lod < 2 else []), 0.35, outline=shapely.box(-H1, FOOT, H1, 12.45), reveal="trim")
        with k.use("trim"):
            pilaster(k, -H1, -H1 + 1.3); pilaster(k, H1 - 1.3, H1)
            kb.plate(k, -H1, H1, 11.56, 12.42, 0.1)
            if k.lod < 2:
                s8.frame(k, holy, 0.24, 0.1)
            else:
                k.face([(-0.65, -0.05, 8.4), (0.65, -0.05, 8.4), (0.65, -0.05, 11.1), (-0.65, -0.05, 11.1)])
        with k.use("stone"):
            s8.strip(k, 2 * H1 + 0.3, 0, 3.12, 0.33, 0.32)
            s8.frame(k, low, 0.24, 0.1); s8.frame(k, tall, 0.2, 0.1)
            if k.lod < 2:
                s8.sill(k, 0, 4.78, 1.95, 0.2, 0.16); s8.sill(k, 0, 8.5, 1.8, 0.22, 0.15); s8.sill(k, 0.05, 1.05, 1.5, 0.16, 0.14)
                s8.block(k, -0.95, 0.95, 7.32, 7.45, 0.24)
                s8.relief(k, Polygon([(-0.6, 7.45), (0.6, 7.45), (0.36, 7.8), (0.3, 8.05), (0, 8.25), (-0.3, 8.05), (-0.36, 7.8)]), 0.2)
        if k.lod < 2:
            kb.hollow(k, 0, 8.5, 1.24, 2.5)
            kb.saint(k, 0, 8.5, 1.75, foot=0.15)
        with k.use("plinth"):
            kb.plate(k, -H1 - 0.05, H1 + 0.05, FOOT, 0.72, 0.24)


def window_hood(k, z, half):
    """Bent stone cornice over a tower window: a round piece between two short level ends."""
    if k.lod:
        return
    s14.moulding(k, kb.arc_line(0, z, half * 0.7, half * 0.5, 6, wings=(-half, half)), [(0, 0), (0.14, 0.03), (0.22, 0.16), (0, 0.2)])


def opening(k, z, w, h, x=0.0):
    """Round-headed window; a plain rectangle at the farthest level."""
    return arched(x, z, w, h) if k.lod < 2 else rect(x, z, w, h - 0.15)


def tower(k, t, roof):
    tower_foot(k, t)
    sq = lambda h: [(-h, -h), (h, -h), (h, h), (-h, h)]
    outer = 3 if t < 0 else 1                                      # number of the side that looks away from the nave
    with k.at(t, YT, 0):
        for i in range(4):
            with k.at(yaw=90 * i):
                if i == outer:                                     # side wall of the main storey
                    with k.at(0, -H1, 0):
                        with k.use("wall"):
                            k.wall(1, 1, [], 0.3, outline=shapely.box(-H1, FOOT, H1, 12.45))
                        with k.use("trim"):
                            pilaster(k, -H1, -H1 + 1.3); pilaster(k, H1 - 1.3, H1)
                            kb.plate(k, -H1, H1, 11.56, 12.42, 0.1)
                        with k.use("stone"):
                            s8.strip(k, 2 * H1 + 0.3, 0, 3.12, 0.33, 0.32)
                        with k.use("plinth"):
                            kb.plate(k, -H1 - 0.05, H1 + 0.05, FOOT, 0.72, 0.24)
                with k.at(0, -H2, 0):
                    ops = opening(k, 17.15, 1.25, 2.8)
                    kb.storey(k, H2, 15.4, 22.05, ops, 21.5, shapely.box(-H2, CORN[0], H2, 22.4), "wall", "trim", "stone", rail=(16.05, 17.1) if i != 2 else None, w=1.12, louvre="shutter", caps="stone")
                    with k.use("trim"):
                        for s in (-1, 1) if k.lod < 2 or i in (0, outer) else ():
                            kb.plate(k, s * (H2 - 0.55) - 0.6, s * (H2 - 0.55) + 0.6, 13.2, 15.05, 0.17)
                    with k.use("stone"):
                        window_hood(k, 20.35, 1.05)
                with k.at(0, -H3, 0):
                    arch = [(x, z + 0.05) for x, z in kb.arc_line(0, 30.3, 1.25, 0.8, 8)[::-1]] if k.lod < 2 else []
                    kb.storey(k, H3, 22.95, 30.3, opening(k, 25.0, 1.46, 3.15), 29.5, Polygon([(-H3, 22.3), (H3, 22.3), (H3, 30.35), *arch, (-H3, 30.35)]), "wall", "trim", "stone", w=0.88, gap=0.9, cap_h=1.0, caps="stone")
                    with k.use("stone"):
                        window_hood(k, 28.45, 1.1)
                        if k.lod < 2:
                            s8.sill(k, 0, 25.0, 2.1, 0.2, 0.2)
                    with k.use("trim"):
                        if k.lod < 2:
                            s8.relief(k, Polygon(s4.circle(0, 30.22, 0.8, 14 if k.lod == 0 else 8)), 0.08)
                            kb.clock_cornice(k, H3, 30.25, 0.62, 0.72, 1.25, 0.8, lid=roof)
        with k.use("stone"):
            kb.eaves(k, sq(H2 + 0.12), 0.42, 0.36, 15.02, closed=True)
        with k.use("trim"):
            kb.eaves(k, sq(H2), 0.82, 0.86, 22.05, closed=True)
            k.flat(sq(H2 + 0.5), 22.92)
            if k.lod == 2:                                         # the arches of the top cornice do not show from far
                kb.eaves(k, sq(H3), 0.72, 0.62, 30.25, closed=True)
        with k.use(roof):                                          # hollow tent roof
            profile = [(2.03, 31.2), (1.58, 32.3), (1.0, 33.75), (0.42, 35.1), (0.14, 35.7)]
            if k.lod < 2:
                s14.square_turn(k, profile, 0.12)
                k.lathe([(0.14, 35.6), (0.1, 36.5), (0.12, 36.7)], 6)
                k.sphere(0.32, z=36.98, n=8 if k.lod == 0 else 5)
            else:
                k.frustum(sq(2.7), 2.9, 0.38, z=30.85, top=False); k.pyramid(sq(1.03), 3.4, z=33.75)
        if k.lod < 2:
            s4.cross(k, 2.55, "iron", 0, 0, 37.3, t=0.09)


def hollow_front(k):
    """Wall between the towers: hollow in plan, two storeys and a gable."""
    c = [(0.93, 5.2), (1.43, 5.8), (1.2, 6.3), (1.04, 6.95), (1.15, 7.6), (1.42, 8.3), (0.95, 8.75), (0.5, 9.1)]
    if k.lod == 2:
        c = [c[0], c[1], c[3], c[5], c[7]]
    big = (Polygon(c + [(-x, z) for x, z in c[::-1]]), "window")
    door = arched(0, -1.2, 1.96, 4.27, "door")
    mary = arched(0, 15.55, 1.05, 3.0, "open")
    for i, (a, b) in enumerate(zip(HOLLOW[:-1], HOLLOW[1:])):
        with k.along(a, b) as L, k.at(L / 2, 0, 0):
            mid = i == 2
            box = lambda z0, z1: shapely.box(-L / 2, z0, L / 2, z1)
            with k.use("trim"):                                    # the ground floor is white
                k.wall(1, 1, [(door[0].intersection(box(FOOT, 3.3)), "door")] if mid else [], 0.4, outline=box(FOOT, 3.3), reveal="stone")
            with k.use("wall"):
                k.wall(1, 1, [big] if mid else [], 0.35, outline=box(3.3, 12.45), reveal="trim")
                k.wall(1, 1, [mary] if mid and k.lod < 2 else [], 0.3, outline=box(12.45, 22.2), reveal="trim")
            if i in (1, 3):
                with k.use("trim"):
                    pilaster(k, -0.55, 0.55)
                    kb.plate(k, -0.5, 0.5, 13.2, 15.05, 0.12)
                    kb.plate(k, -0.45, 0.45, 15.4, 21.5, 0.15)
                with k.use("stone"), k.at(0, 0, 20.55):
                    kb.ionic(k, 0.9, 0.95, 0.24, drop=False)
            elif not mid:
                with k.use("wall"):
                    kb.field(k, shapely.box(-0.5, 0.95, 0.5, 2.6), 0.04)
            with k.use("trim"):
                kb.plate(k, -L / 2, L / 2, 21.5, 22.1, 0.1)
                if k.lod < 2:
                    kb.plate(k, -L / 2, L / 2, 11.56, 12.42, 0.1)
                if mid:
                    kb.plate(k, -1.42, 1.42, 13.2, 15.05, 0.08)
                    if k.lod < 2:
                        s8.frame(k, big, 0.34, 0.14); s8.block(k, -1.35, 1.35, 4.88, 5.2, 0.16)
                        s8.relief(k, shapely.box(-1.32, 15.45, 1.32, 19.35).difference(mary[0]), 0.14)
                        kb.shield(k, 0, 10.35, 0.36)
                        for s in (-1, 1):
                            kb.garland(k, s * 1.12, 9.75, 1.0, 0.3, 0.2, 0.1, ends=0.9)
                    else:
                        k.face([(-1.3, -0.05, 15.5), (1.3, -0.05, 15.5), (1.3, -0.05, 19.4), (-1.3, -0.05, 19.4)])
            if not mid:
                continue
            if k.lod < 2:
                kb.hollow(k, 0, 15.55, 1.05, 3.0)
                kb.saint(k, 0, 15.55, 2.05, foot=0.3)
            else:
                with k.use("statue"):
                    k.face([(-0.45, -0.08, 15.7), (0.45, -0.08, 15.7), (0.45, -0.08, 18.4), (-0.45, -0.08, 18.4)])
            with k.use("stone"):
                portal(k, door)
                if k.lod < 2:                                      # broken gable over the niche of Mary
                    s8.strip(k, 3.0, 0, 19.35, 0.28, 0.36)
                    s8.block(k, -0.2, 0.2, 19.63, 20.6, 0.2)
                    for s in (-1, 1):
                        p = [(s * (1.35 - 0.95 * math.sin(q)), 19.63 + 1.1 * (1 - math.cos(q))) for q in np.linspace(0, math.pi / 2, 5)]
                        s14.moulding(k, p[::-1] if s > 0 else p, [(0, 0), (0.24, 0.02), (0.24, 0.24), (0, 0.26)])
    for a, b in (((HOLLOW[0][0], YT - H1), HOLLOW[0]), (HOLLOW[-1], (HOLLOW[-1][0], YT - H1))):       # inner sides of the towers
        with k.along(a, b) as L, k.use("trim"):
            k.wall(1, 1, [], 0.2, outline=shapely.box(0, FOOT, L, 12.45))
    with k.use("stone"):
        kb.eaves(k, HOLLOW, 0.4, 0.36, 15.02)
        if k.lod < 2:
            k.cornice(HOLLOW, 0.28, 0.33, 3.12)
    with k.use("trim"):
        kb.eaves(k, HOLLOW, 0.55, 0.8, 22.05)
    gable(k)


def gable(k):
    """Low gable over the middle, with the eye of God."""
    y, z, half, top = -16.62, 22.86, 3.45, 24.95
    with k.at(0, y, 0):
        with k.use("wall"):
            s14.sheet(k, Polygon([(-half, z), (half, z), (0, top)]), 0.0)
        with k.use("stone"):
            rise = math.atan2(top - z, half)
            up = 0.34 / math.cos(rise)
            out = 0.42 if k.lod < 2 else 0.15
            if k.lod < 2:
                s14.moulding(k, [(-half, z), (0, top), (half, z)], [(0, 0), (0.18, 0.04), (0.42, 0.22), (0.42, 0.34), (0, 0.36)])
            else:
                for a, b in (((-half, z), (0, top)), ((0, top), (half, z))):
                    k.face([(a[0], -out, a[1]), (b[0], -out, b[1]), (b[0], -out, b[1] + up), (a[0], -out, a[1] + up)])
            with k.at(yaw=180):                                    # back of the gable
                s14.sheet(k, Polygon([(-half, z), (half, z), (0, top + up)]), -0.5)
            for s in (-1, 1):                                      # lids of the two slopes
                q = [(s * half, -out, z + up), (0, -out, top + up), (0, 0.5, top + up), (s * half, 0.5, z + up)]
                k.face(q if s < 0 else q[::-1])
        if k.lod == 0:
            with k.use("gold"):
                for q in np.linspace(math.radians(20), math.radians(160), 7):
                    s8.relief(k, Polygon([(0.45 * math.cos(q - 0.06), 23.45 + 0.45 * math.sin(q - 0.06)), (1.0 * math.cos(q), 23.45 + 1.0 * math.sin(q)), (0.45 * math.cos(q + 0.06), 23.45 + 0.45 * math.sin(q + 0.06))]), 0.08)
        if k.lod < 2:
            with k.use("statue"):
                s8.relief(k, Polygon(s4.circle(0, 23.5, 0.42, 8)), 0.2)


def portal(k, door):
    """Stone frame of the door with a round cornice, two vases and a child on top."""
    top = kb.arc_line(0, 3.45, 1.45, 0.62, 8 if k.lod < 2 else 4)
    edge = Polygon([(-1.72, FOOT), (1.72, FOOT), (1.72, 3.45), *top[::-1], (-1.72, 3.45)])
    kb.field(k, edge.difference(door[0]), 0.26)
    if k.lod == 2:
        return
    s14.moulding(k, kb.arc_line(0, 3.45, 1.45, 0.62, 8 if k.lod == 0 else 5, wings=(-1.95, 1.95)), [(0.2, 0), (0.45, 0.06), (0.62, 0.22), (0.62, 0.3), (0, 0.36)] if k.lod == 0 else [(0.2, 0), (0.62, 0.22), (0, 0.36)])
    for s in (-1, 1):
        s8.block(k, s * 1.45 - 0.2, s * 1.45 + 0.2, FOOT, 3.2, 0.36)
        k.lathe([(0.12, 3.75), (0.2, 3.95), (0.08, 4.1), (0.16, 4.3), (0.02, 4.75)], 6 if k.lod == 0 else 4, s * 1.72, -0.3)
    with k.nocollide(), k.use("statue"):
        k.statue(1.0, "raised", 0, -0.3, 4.35, res=0.05, tris=260)


def body(k):
    """Nave, choir and roofs."""
    path = [(-NAVE, YT + H1), (-NAVE, YN), (-5.18, YN + 1.8), (-5.18, 21.0), (-2.9, 21.95), (-1.5, 22.5), (1.5, 22.5), (2.9, 21.95), (5.18, 21.0), (5.18, YN + 1.8), (NAVE, YN), (NAVE, YT + H1)][::-1]
    ring = [(TOWERS[1] + H1, YT + H1), *path, (TOWERS[0] - H1, YT + H1)]             # with the short walls behind the towers
    for a, b in zip(ring[:-1], ring[1:]):
        L0 = math.dist(a, b)
        high = 0.5 * (abs(a[0]) + abs(b[0])) > 6
        long = L0 > 20
        at = [L0 * (j + 0.5) / 4 for j in range(4)] if long else [L0 / 2] if L0 > 6 else []
        with k.along(a, b) as L:
            ops = [opening(k, 8.6 if long else 7.6, 1.7, 3.9, x) for x in at]
            with k.use("wall"):
                k.wall(1, 1, ops, 0.35, outline=shapely.box(0, FOOT, L, 12.45 if L0 < 1 else 15.1 if high else 12.9), reveal="trim")
            with k.use("trim"):
                for op in ops:
                    s8.frame(k, op, 0.24, 0.08)
                if long and k.lod < 2:
                    for j in range(1, 4):
                        s8.block(k, L * j / 4 - 0.5, L * j / 4 + 0.5, 0.7, 14.9, 0.14)
            if L0 > 6:
                with k.use("plinth"):
                    kb.plate(k, 0, L, FOOT, 0.7, 0.1)
    with k.use("trim"):
        kb.eaves(k, path[:3], 0.5, 0.8, 15.05); kb.eaves(k, path[-3:], 0.5, 0.8, 15.05)
        kb.eaves(k, path[2:-2], 0.4, 0.6, 12.85)
    o, yt, y1 = NAVE + 0.55, YT + H1 - 0.02, YN + 0.55
    zr = lambda x: RIDGE - (RIDGE - EAVE) / o * abs(x)
    ridge = (0, 5.0, RIDGE)
    with k.use("tiles"):
        for s in (-1, 1):
            w = 4.25 * s
            p = [(w, yt, zr(w)), (s * o, yt, EAVE), (s * o, y1, EAVE), ridge, (0, -15.6, RIDGE), (w, -15.6, zr(w))]      # starts at the inner corner, from which all others are in sight
            k.face(p if s > 0 else p[::-1])
        k.face([(o, y1, EAVE), (5.6, YN + 2.4, EAVE), ridge]); k.face([(5.6, YN + 2.4, EAVE), (-5.6, YN + 2.4, EAVE), ridge]); k.face([(-5.6, YN + 2.4, EAVE), (-o, y1, EAVE), ridge])
        e, c0, c1 = 13.4, (0, YN + 0.5, 19.0), (0, 18.6, 19.0)     # roof of the choir
        q = [(5.6, YN + 0.5), (5.6, 21.3), (3.1, 22.4), (1.6, 23.0), (-1.6, 23.0), (-3.1, 22.4), (-5.6, 21.3), (-5.6, YN + 0.5)]
        k.face([(*q[0], e), (*q[1], e), c1, c0]); k.face([(*q[6], e), (*q[7], e), c0, c1])
        for i in range(1, 6):
            k.face([(*q[i], e), (*q[i + 1], e), c1])
        if k.lod == 0:
            k.tube([(0, -15.6, RIDGE + 0.03), (0, 5.0, RIDGE + 0.03)], 0.13, 5, caps=False)
    with k.use("trim"):                                            # end wall of the nave above the choir, back of the front
        k.face([(5.18, YN + 1.8, 12.8), (-5.18, YN + 1.8, 12.8), (-5.18, YN + 1.8, 15.5), (5.18, YN + 1.8, 15.5)])
        k.face([(4.3, -15.6, 17.0), (-4.3, -15.6, 17.0), (-4.3, -15.6, 22.85), (4.3, -15.6, 22.85)])
    with k.use("slate"):                                           # lid over the upper cornice of the hollow front
        for a, b in zip(HOLLOW[:-1], HOLLOW[1:]):
            k.face([(a[0], a[1] - 0.5, 22.86), (b[0], b[1] - 0.5, 22.86), (b[0], -15.6, 22.86), (a[0], -15.6, 22.86)])


def build(k):
    materials(k)
    kb.calm_walls(k)
    hollow_front(k)
    body(k)
    tower(k, TOWERS[0], "copper")
    tower(k, TOWERS[1], "slate")
    with k.use("trim"):                                            # main cornice round both towers and through the hollow
        kb.eaves(k, [(TOWERS[0] - H1, YT + H1), (TOWERS[0] - H1, YT - H1), (TOWERS[0] + H1, YT - H1), *HOLLOW, (TOWERS[1] - H1, YT - H1), (TOWERS[1] + H1, YT - H1), (TOWERS[1] + H1, YT + H1)], CORN[2], CORN[1], CORN[0])
    with k.use("wall"):                                            # closes the slit to the convent, whose wall lies further out than the tower
        k.box(0.5, 1.5, 11.0 - FOOT, TOWERS[0] - H1 - 0.2, YT - 1.0, FOOT)
    k.lamp(-1.6, -17.2, 2.8, 7); k.lamp(1.6, -17.2, 2.8, 7)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(700, 860), views=[
            ((0, -46, 1.3), (0, -17, 17), 62), ((-33, -38, 1.3), (-3, -17, 16), 56), ((8, -40, 1.3), (0, -17, 6), 36),
            ((-14, -40, 3), (-3, -17, 27), 40), ((45, 55, 45), (0, 0, 14), 42), ((-50, 40, 45), (-2, 0, 14), 45)])
    else:
        s8.export("franciscan_church_margit", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w249858428", "w1512632221", "w1512632220", "w1512632222"], rays=(56, 32, 24),
                  info={"name": "Országúti Szent István első vértanú Ferences templom", "year": "1770", "architect": "Máté Nöpauer"})
