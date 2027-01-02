"""Erkel theatre, Budapest, II. Janos Pal papa ter 30 (1911, Dezso Jakab, Marcell Komor and Geza Markus; plain front and foyers of 1959 to 1961, Ivan Kotsis): curved front with seven tall windows
over a long white canopy, stair blocks at both sides, fan-shaped hall with a metal roof, high white stage block with a round turret.

Looked up: outline from OpenStreetMap, which leaves out the low wings beside the hall; roofs from the aerial photograph of 2016.
Measured: front and stair blocks with three photographs of 2016 and 2017 whose cameras agree within a few pixels; the stage from one photograph of 2016 by proportion (about 0.5 m).
Seen: north, east and west side. Guessed: back, east side of the stage (like the west side without turret and balcony), blocks on the roof of the stage.
Left out: the letters on the front and the posters between the windows (names of today). In 2025 a white sheet hung before the front; the model shows the stone.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_lipot as s  # noqa: E402
from shared_ground import Ground  # noqa: E402
from shared_known_lipot import FOOT, Row, g8, lv, pane  # noqa: E402

E, N, FRONT, GROUND = 2749.04, -75.97, 340.0, 105.43 + 0.12               # origin in the middle of the curved front
END, SAG, TOP = 24.2, 4.4, 18.1                                           # front: half chord, sagitta, height
R = (END ** 2 + SAG ** 2) / 2 / SAG
STEP = 5.03                                                               # distance of the tall windows
STAIR, WHITE = 13.5, 13.3                                                 # heights of the stair blocks
EAVE, EDGE, RIDGE = 15.6, 19.7, 20.4                                      # hall: wall, upper edge of the steep roof, ridge
SX, SY0, SY1, ROOF = 19.0, 60.9, 86.5, 22.0                               # stage block
BACK, REAR = 99.7, 9.7                                                    # low block at the back
# Ground round the theatre.  The map has one lawn from the wall to the streets; the photographs of 2016 and 2017 and the aerial photograph show grey paving.  The lawn on the east side begins at y = 38.
LAWN = [(41.0, 38.0), (41.41, -7.69), (-38.63, -8.61), (-39.64, -8.14), (-40.06, -7.73), (-40.37, -7.23), (-40.55, -6.61), (-40.5, 21.26), (-40.61, 49.54), (-40.38, 50.2), (-39.96, 50.78), (-39.25, 51.28),
        (-35.5, 51.8), (-32.89, 52.44), (-30.39, 53.96), (-27.67, 57.18), (-25.34, 61.82), (-24.43, 65.73), (-24.3, 68.69), (-24.77, 71.53), (-26.02, 73.86), (-27.73, 76.15), (-17.0, 76.15), (20.0, 38.0)]
HOUSE = [(-22.0, 6.0), (0, 1.5), (22.0, 6.0), (30.0, 12.0), (32.0, 21.0), (20.0, 37.0), (16.0, 53.0), (18.0, 76.0), (-18.0, 76.0), (-16.0, 53.0), (-20.0, 36.0), (-32.0, 21.0), (-29.0, 12.0)]
BENCHES = [(15.6, -5.4), (22.3, -6.0), (22.8, -2.6), (28.4, -6.3), (28.6, -3.4), (33.6, -6.5), (-15.6, -5.4), (-22.3, -6.0)]      # the last two by symmetry
COLUMN, POLES = (37.4, -5.6), [(32.4, -2.2), (32.9, -2.0), (33.4, -1.8)]
SMALL = dict(frame=0, sill=0, bars=(1, 0, 1))


def arc(x, d=0.0):
    """Point of the front line at x, d metres before it (d > 0) or behind it."""
    a = math.asin(x / R)
    return (R + d) * math.sin(a), R - (R + d) * math.cos(a)
CLEAN = 0.7                                                                # roughness: up to 0.7 the shader adds no streaks and soot; travertine and plaster are clean since the repair of 2013 (photographs of 2016, 2017)


def materials(k):
    k.material("stone", "#d6cfc3", pattern="ashlar", size=(1.15, 0.52), color2="#b0a798", color3="#cdc2b1", line=0.015, vary=0.1, rough=CLEAN)
    k.material("yellow", "#d3c7b0", vary=0.1, rough=CLEAN)                     # single slabs of travertine with another colour
    k.material("brown", "#cabdac", vary=0.1, rough=CLEAN)
    k.material("plaster", "#e8e9e8", vary=0.03, rough=CLEAN)
    k.material("canopy", "#f0f1f2", vary=0.02, rough=CLEAN)
    k.material("under", "#8e9294", vary=0.04)
    k.material("glass", "#3a444c", rough=0.1, kind="window", pattern="panes", size=(0.46, 0.86), color2="#b3bac0", line=0.07, lit=0.45, inside="hall")
    k.material("tall", "#3a444c", rough=0.1, kind="window", pattern="panes", size=(0.93, 1.52), color2="#b3bac0", line=0.1, lit=0.45, inside="hall")
    k.material("bar", "#b3bac0", rough=0.5)
    k.material("pipe", "#a29f98", rough=0.6)
    k.material("small", "#414b51", rough=0.15, kind="window", pattern="panes", size=(0.6, 1.2), color2="#dcdfdf", line=0.06, lit=0.25)
    k.material("doorglass", "#39424a", rough=0.1, kind="window", pattern="panes", size=(0.98, 2.4), color2="#b3b9bc", line=0.1, lit=0.9)
    k.material("lamp", "#fff0d2", kind="light", lit=0.9)
    k.material("strip", "#a9b4ba", rough=0.2, kind="window", pattern="panes", size=(0.95, 0.85), color2="#e3e6e7", line=0.1, lit=0.2, inside="plain")
    k.material("door", "#aeb5b3", rough=0.5)
    k.material("louvre", "#8f9698", rough=0.5, pattern="bands", size=(9.0, 0.16), color2="#5a6062", line=0.05)
    k.material("sheet", "#cdd3d6", rough=0.5, pattern="seams", size=(0.6, 12.0), vary=0.05)
    k.material("flat", "#7d8886", vary=0.06)
    k.material("rim", "#7b8183", rough=0.5)
    k.material("iron", "#54585a", rough=0.5, metal=0.4)
    k.material("paving", "#77767a", pattern="paving", size=(0.5, 0.25), color2="#5b5a5e", line=0.012, vary=0.12)
    k.material("kerb", "#a8a59e", pattern="paving", size=(1.0, 0.5), color2="#7d7a74", line=0.012, vary=0.08)
    k.material("plank", "#5a4033", rough=0.7, pattern="planks", size=(0.14, 4.0), line=0.02)
    k.material("foot", "#b9b6ae", vary=0.08)
    k.material("column", "#2c3a63", rough=0.5)
    k.material("poster", "#6d7378", rough=0.6, pattern="paving", size=(1.6, 2.6), color2="#4b5156", line=0.03, vary=0.25)
    s.flag_materials(k)
    k.material("rail", "#c9cccd", rough=0.5, metal=0.2)
    s.rows_material(k, "#e8e9e8")


def walls(k, pts, z1, mat, rows=None, z0=FOOT, rim=0.0):
    """Walls along pts (outside on the right), rows[i] are the windows of piece i; rim: thin edge of the roof."""
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        with k.along(a, b) as L, k.use(mat):
            s.front(k, L, z0, z1, (rows or {}).get(i, ()), depth=0.22, glass="small")
    if rim and k.lod < 2:
        with k.use("rim"):
            lv.sweep(k, [(0, z1 - 0.12), (rim, z1 - 0.1), (rim, z1 + 0.06), (0, z1 + 0.06)] if k.lod == 0 else [(0, z1 - 0.12), (rim, z1), (0, z1 + 0.06)], pts, False, 0)


# ---- front -------------------------------------------------------------------------------------------------------------------------------

def tapered(k, x, z0, z1):
    """Window of the top floor in an opening that narrows to the inside."""
    w, v, d = 2.03, 1.88, 0.5
    a, b = z0 + 0.04, z1 - 0.2
    if k.lod == 2:
        return pane(k, sbox(x - w + 0.3, z0, x + w - 0.3, z1), -0.07, "small")
    o, i = [(x - w, z0), (x + w, z0), (x + w, z1), (x - w, z1)], [(x - v, a), (x + v, a), (x + v, b), (x - v, b)]
    lv.quads(k, [[(*o[j - 1][:1], 0, o[j - 1][1]), (o[j][0], 0, o[j][1]), (i[j][0], d, i[j][1]), (i[j - 1][0], d, i[j - 1][1])] for j in range(4)])
    s.glazed(k, sbox(x - v, a, x + v, b), d, "glass", 5, 0, 1)


def slabs(k, L, z0, z1, n, free, seed):
    """Single slabs of travertine that are yellower or browner than the rest, in the grid of the joints; free: shape of the wall without its openings."""
    if k.lod:
        return
    rng, (a, b) = np.random.default_rng(seed), (1.15, 0.52)
    for mat, m in (("yellow", n), ("brown", n // 2)):
        q = []
        for i, j in zip(rng.integers(0, int(L / a) + 1, 4 * m), rng.integers(int(z0 / b) + 1, int(z1 / b), 4 * m)):
            x = (i + (0.5 if j % 2 else 0)) * a
            p = sbox(x + 0.015, j * b + 0.015, x + a * (1 if i % 3 else 2) - 0.015, (j + 1) * b - 0.015)
            if free.contains(p) and len(q) < m:
                u0, v0, u1, v1 = p.bounds
                q.append([(u0, -0.006, v0), (u1, -0.006, v0), (u1, -0.006, v1), (u0, -0.006, v1)])
        with k.use(mat):
            lv.quads(k, q)


def main_front(k):
    """Seven bays between two blank ends."""
    edges = [-END, *[STEP * (i - 3.5) for i in range(8)], END]
    for i, (x0, x1) in enumerate(zip(edges[:-1], edges[1:])):
        with k.along(arc(x0), arc(x1)) as L:
            if 0 < i < 8:
                m = L / 2
                hole, top = sbox(m - 1.98, FOOT, m + 1.98, 4.5), sbox(m - 2.03, 15.76, m + 2.03, 17.14)
                wall = sbox(0, FOOT, L, TOP).difference(hole)
                tall = sbox(m - 0.93, 6.7, m + 0.93, 12.78)
                if k.lod < 2:
                    wall = wall.difference(top)
                if k.lod == 0:
                    wall = wall.difference(tall)
                with k.use("stone"):
                    lv.poly_face(k, wall, 0)
                    lv.gate_rim(k, hole, 0, 0.75)
                    if k.lod == 0:
                        lv.rim(k, tall, 0, 0.3)
                        s.slab(k, m - 1.0, m + 1.0, 6.6, 6.7, 0.1)
                    tapered(k, m, 15.76, 17.14)
                if k.lod == 0:
                    slabs(k, L, 5.9, TOP - 0.3, 8, sbox(0, 5.9, L, TOP - 0.2).difference(tall.buffer(0.1)).difference(top.buffer(0.1)), i)
                    with k.use("bar"):                                         # two panes side by side, four above each other, between thick bars
                        s.slab(k, m - 0.055, m + 0.055, 6.7, 12.78, 0.07, top=False, bottom=False, y=0.3)
                        for z in (8.22, 9.74, 11.26):
                            s.slab(k, m - 0.93, m + 0.93, z - 0.055, z + 0.055, 0.05, ends=False, y=0.3)
                        g8.relief(k, tall.difference(tall.buffer(-0.09)), 0.05, 0.3)
                    with k.use("lamp"), k.nocollide():
                        k.box(2.2, 0.16, 0.05, m, -1.7, 4.46, bottom=True)
                s.glazed(k, tall, 0.3 if k.lod == 0 else -0.05, "tall", 2, 0, 4)
                s.glazed(k, sbox(m - 1.98, 0.0, m + 1.98, 4.5), 0.75, "doorglass", 4, 0.36, 1)
                if k.lod == 0:
                    with k.use("door"):
                        g8.relief(k, sbox(m - 1.98, 0.0, m + 1.98, 0.16), 0.05, 0.75)
                        g8.relief(k, sbox(m - 1.98, 2.75, m + 1.98, 2.9), 0.05, 0.75)
            else:
                door = 3.35 if i else L - 3.35
                with k.use("stone"):
                    s.front(k, L, FOOT, TOP, [Row((door,), 0.02, 1.7, 2.9, fill="door", far=False, **SMALL)], depth=0.25)
                slabs(k, L, 0.3, TOP - 0.3, 15, sbox(0, 0.3, L, TOP - 0.2).difference(sbox(door - 1, 0, door + 1, 3.1)), i)
    pts = [arc(x) for x in edges]
    out = [arc(x, 3.2) for x in edges]
    out[0], out[-1] = (-END - 0.55, SAG - 3.15), (END + 0.55, SAG - 3.15)
    with k.use("canopy"):
        for a, b in zip(out[:-1], out[1:]):
            lv.quads(k, [[(*a, 4.5), (*b, 4.5), (*b, 5.7), (*a, 5.7)]])
        lv.quads(k, [[(*pts[0], 4.5), (*out[0], 4.5), (*out[0], 5.7), (*pts[0], 5.7)], [(*out[-1], 4.5), (*pts[-1], 4.5), (*pts[-1], 5.7), (*out[-1], 5.7)]])
        for a, b, c, d in zip(out[:-1], out[1:], pts[1:], pts[:-1]):
            k.flat([a, b, c, d], 5.68)
    with k.use("under"):
        for a, b, c, d in zip(out[:-1], out[1:], pts[1:], pts[:-1]):
            k.flat([a, b, c, d], 4.52, up=False)
    for i in range(7):
        x, y = arc(STEP * (i - 3), 1.3)
        k.lamp(x, y, 4.35, 10)
    for x, name in ((-8.2, "hungary"), (-6.9, "europe")):
        s.flag(k, *arc(x, 3.1), 5.5, name, 2.6, 48, 0, (1.0, 1.6))
    if k.lod == 0:                                                            # aerials on the roof
        with k.use("iron"), k.nocollide():
            for x, y, h in ((-14.0, 9.0, 2.4), (-3.5, 6.0, 4.6), (9.5, 6.5, 3.6)):
                k.beam((x, y, TOP), (x, y, TOP + h), 0.06)
            for j in range(3):
                k.beam((-3.9 + 0.1 * j, 6.0, TOP + 3.4 + 0.35 * j), (-3.1 - 0.1 * j, 6.0, TOP + 3.4 + 0.35 * j), 0.04)
    if k.lod < 2:
        with k.use("rim"):
            lv.sweep(k, [(0, TOP - 0.14), (0.1, TOP - 0.1), (0.1, TOP + 0.05), (0, TOP + 0.05)] if k.lod == 0 else [(0, TOP - 0.14), (0.1, TOP), (0, TOP + 0.05)], pts, False, 0)


INNER = [(-21.4, 19.5), (-11.0, 14.9), (0, 13.4), (11.0, 14.9), (21.4, 19.5)]           # where the roof of the hall begins


def sides(k):
    """Ends of the front block, stair blocks, low annexes: the same on both sides."""
    for q in k.mirrored():
        c, m, e = (END, SAG), (23.6, 7.7), INNER[-1]
        with k.along(c, e) as L, k.use("stone"):
            rows = [Row((1.45,), z, 0.9, h, far=False, **SMALL) for z, h in ((13.95, 2.45), (9.0, 2.6), (4.2, 2.55), (1.0, 1.6))] + [Row((6.0, 9.8), 14.9, 0.9, 1.3, far=False, **SMALL)]
            s.front(k, L, FOOT, TOP, rows, depth=0.22, glass="small")
        a, b, w0, w1, r = (31.6, 9.8), (30.4, 15.2), (33.1, 15.9), (27.9, 38.4), (20.8, 36.4)
        slots = [Row((0.8,), z, 0.5, 1.0, far=False, **SMALL) for z in (11.4, 7.45, 3.5)] + [Row((0.6, 1.8, 2.9), 0.55, 0.45, 0.5, far=False, flat=True, **SMALL)]
        four = [Row((0.95, 2.05, 3.15, 4.25), z, 0.34, 0.95, far=False, **SMALL) for z in (11.3, 7.4, 3.3)] + [Row((0.95, 2.05, 3.15, 4.25), 0.55, 0.34, 0.5, far=False, flat=True, **SMALL)]
        walls(k, [m, a, b], STAIR, "stone", {0: slots, 1: four}, rim=0.2)
        with k.along(m, a) as L:
            slabs(k, L, 0.3, STAIR - 0.3, 14, sbox(1.4, 1.2, L, STAIR - 0.2), 20 + q)
            s.downpipe(k, 0.14, 0.2, STAIR - 0.3, mat="pipe", funnel=False)
        fives = tuple(4.9 + 0.95 * i for i in range(5)) + tuple(15.4 + 0.95 * i for i in range(5))
        long = [Row((1.5, 12.6), 8.2, 0.55, 3.6, **SMALL), Row((1.5, 12.6), 4.0, 0.55, 2.6, far=False, **SMALL), *[Row(fives, z, 0.42, 1.2, far=False, **SMALL) for z in (10.9, 7.4)]]
        walls(k, [b, w0, w1, r], WHITE, "plaster", {1: long, 2: [Row((1.6, 3.6, 5.6), z, 0.7, 1.3, far=False, **SMALL) for z in (10.0, 6.6)]}, rim=0.15)
        with k.use("flat"):
            k.flat([m, a, b, (21.9, 16.7)], STAIR)
            k.flat([(21.9, 16.7), b, w0, w1, r, e], WHITE)
        p = [(32.0, 21.4), (36.2, 23.3), (33.2, 34.6), (28.6, 33.4)]
        walls(k, p, 4.8, "plaster", {0: [Row((1.0,), 1.3, 0.55, 1.4, far=False, **SMALL), Row((3.1,), 1.3, 1.3, 1.3, far=False, **SMALL)], 1: [Row((2.0, 3.3, 4.6), 1.2, 0.6, 1.9, far=False, **SMALL), Row((8.6,), 0.2, 1.1, 2.3, fill="door", far=False, **SMALL)]}, rim=0.2)
        with k.use("flat"):
            k.flat(p, 4.8)
    with k.use("flat"):
        for i in range(4):
            x0, x1 = INNER[i][0], INNER[i + 1][0]
            n = 5
            top = [arc(x) for x in np.linspace(-END + 2 * END * i / 4, -END + 2 * END * (i + 1) / 4, n)]
            k.flat([*top, INNER[i + 1], INNER[i]], TOP)


# ---- hall --------------------------------------------------------------------------------------------------------------------------------

def hall(k):
    """Fan-shaped auditorium: low wall, steep edge of the roof, sheet with a ridge along the axis; low wings beside it."""
    y1 = 58.2
    foot, edge = [(25.4, 20.0), (15.0, y1)], [(21.4, 19.5), (12.5, y1)]
    for q in k.mirrored():
        with k.along(foot[0], foot[1]) as L, k.use("plaster"):
            s.front(k, L, 4.0, EAVE, [Row((26.0, 29.5), 9.0, 0.8, 1.6, far=False, **SMALL)], glass="small")
            if k.lod == 0:
                s.slab(k, 0, L, 12.55, 12.75, 0.12)
        with k.use("sheet"):
            lv.quads(k, [[(*foot[0], EAVE), (*foot[1], EAVE), (*edge[1], EDGE), (*edge[0], EDGE)]])
            lv.tris(k, [[(*edge[0], EDGE), (*edge[1], EDGE), (0, y1, RIDGE)], [(*edge[0], EDGE), (0, y1, RIDGE), (0, 13.4, RIDGE)], [(*edge[0], EDGE), (0, 13.4, RIDGE), (11.0, 14.9, (EDGE + RIDGE) / 2)]])
        with k.use("plaster"):                                                 # wall between the roof of the front and that of the hall
            lv.quads(k, [[(0, 13.4, TOP - 0.1), (11.0, 14.9, TOP - 0.1), (11.0, 14.9, (EDGE + RIDGE) / 2), (0, 13.4, RIDGE)], [(11.0, 14.9, TOP - 0.1), (21.4, 19.5, TOP - 0.1), (21.4, 19.5, EDGE), (11.0, 14.9, (EDGE + RIDGE) / 2)]])
            lv.quads(k, [[(21.4, 19.5, WHITE - 0.1), (25.4, 20.0, WHITE - 0.1), (25.4, 20.0, EAVE), (21.4, 19.5, EDGE)]])
        # block beside the stage
        p = [(16.2, 52.9), (24.7, 55.2), (22.7, 61.9), (18.8, 60.9)]
        walls(k, p, 13.9, "plaster", {1: [Row((3.1, 3.95), z, 0.45, 1.6, far=False, **SMALL) for z in (10.5, 7.0)]}, rim=0.15)
        with k.use("flat"):
            k.flat([p[0], p[1], p[2], p[3], (14.3, 60.9), (14.3, 52.9)], 13.9)
        with k.use("plaster"):
            k.prism([(0, 57.6), (14.3, 57.6), (14.3, SY0 + 0.2), (0, SY0 + 0.2)], 13.0, 20.0, top=False)
        with k.use("flat"):
            k.flat([(0, 57.6), (14.3, 57.6), (14.3, SY0 + 0.2), (0, SY0 + 0.2)], 20.0)
    # low wing in the west with the side entrance, narrower one in the east
    p = [(27.4, 38.3), (34.5, 40.4), (28.7, 63.3), (22.3, 61.7)]
    with k.along(p[1], p[2]) as L:
        porch = sbox(16.7, FOOT, 22.4, 4.2)
        with k.use("plaster"):
            s.front(k, L, FOOT, 5.5, [Row((4.0, 8.0), 1.6, 1.4, 1.2, far=False, **SMALL)], gates=[porch], back=1.8, glass="small")
        pane(k, sbox(11.8, 0.3, 14.4, 4.1), -0.05, "louvre")
        with k.use("plaster"):
            lv.poly_face(k, porch, 1.8)
        with k.use("under"):
            k.box(5.7, 1.8 + 0.6, 0.3 - FOOT, 19.55, 0.6, FOOT)
        for x in (18.1, 21.1):
            pane(k, sbox(x - 1.05, 0.32, x + 1.05, 3.5), 1.74, "doorglass")
        k.lamp(19.55, 0.9, 3.9, 8)
    for a, b in ((p[0], p[1]), (p[2], p[3])):
        with k.along(a, b) as L, k.use("plaster"):
            lv.poly_face(k, sbox(0, FOOT, L, 5.5), 0)
    with k.use("flat"):
        k.flat([*p, (16.2, 52.9), (20.8, 36.4)], 5.5)
    o = [(-22.6, 61.9), (-28.4, 40.2), (-26.8, 38.0)]
    walls(k, o, 5.5, "plaster", {0: [Row(s.spread(22.4, 6, 1.0), 1.6, 0.9, 1.4, **SMALL)]}, rim=0.2)
    with k.use("flat"):
        k.flat([*o, (-20.8, 36.4), (-16.2, 52.9)], 5.5)


# ---- stage -------------------------------------------------------------------------------------------------------------------------------

COLUMNS = (1.1, 3.95, 6.7, 9.45, 12.2)
FLOORS = ((1.3, 1.7), (5.1, 1.5), (8.5, 1.5), (11.7, 1.4), (15.1, 1.3))


def steps_of_glass(k, x0, x1, top):
    """Band of glass under the roof, deeper in the middle."""
    for a, b, z in ((x0, x1, top - 1.7), (x0 + 1.8, x1 - 2.2, top - 2.6), (x0 + 2.6, x1 - 3.1, top - 3.6)) if x1 - x0 > 10 else ((x0, x1, top - 1.8),):
        pane(k, sbox(a, z, b, top - 0.1), -0.05 - 0.02 * (top - z - 1.7), "strip")


def stage(k):
    W = SY1 - SY0
    for side in (1, -1):
        turn = lambda u: u if side > 0 else W - u                               # u runs from the hall to the back
        a, b = ((SX, SY0), (SX, SY1)) if side > 0 else ((-SX, SY1), (-SX, SY0))
        with k.along(a, b) as L:
            rows = [Row(tuple(sorted(turn(u) for u in COLUMNS)), z, 0.74, h, **SMALL) for z, h in FLOORS] + [Row(tuple(sorted(turn(u) for u in ((20.2, 23.2) if side > 0 else (15.5, 18.5, 21.5, 24.3)))), z, 0.74, h, far=False, **SMALL) for z, h in FLOORS]
            with k.use("plaster"):
                s.front(k, L, FOOT, ROOF, rows, glass="small")
                u = sorted((turn(0), turn(13.8)))
                k.box(13.8, 0.5, 0.9, sum(u) / 2, 0.25, ROOF)                                         # higher part of the wall
            u = sorted((turn(0.9), turn(13.7)))
            steps_of_glass(k, *u, ROOF + 0.9)
            u = sorted((turn(18.6), turn(25.3)))
            steps_of_glass(k, *u, ROOF)
            if side > 0:
                turret(k)
                balcony(k)
    with k.use("plaster"):
        for y, back in ((SY0, False), (SY1, True)):
            with k.along(*(((-SX, y), (SX, y)) if not back else ((SX, y), (-SX, y)))) as L:
                lv.poly_face(k, sbox(0, REAR - 0.1 if back else 5.0, L, ROOF), 0)
    with k.use("flat"):
        k.flat([(-SX, SY0), (SX, SY0), (SX, SY1), (-SX, SY1)], ROOF)
    for x0, x1, y0, y1, z, mat in ((-13, -5, 63, 75, 24.5, "plaster"), (-4.9, 11.6, 63, 75, 23.8, "flat"), (12, 16, 74.6, 82.5, 24.6, "louvre")):
        with k.use(mat):
            k.box(x1 - x0, y1 - y0, z - ROOF, (x0 + x1) / 2, (y0 + y1) / 2, ROOF)
    # low block at the back
    X = 19.3
    nine = lambda L, n: [Row(s.spread(L, n, 0.6), z, 0.8, h, **SMALL) for z, h in ((1.3, 1.7), (5.1, 1.5))]
    L = BACK - SY1
    walls(k, [(SX, SY1), (X, SY1), (X, BACK), (-X, BACK), (-X, SY1), (-SX, SY1)], REAR, "plaster", {1: nine(L, 4), 2: nine(2 * X, 11), 3: nine(L, 4)}, rim=0.2)
    with k.use("flat"):
        k.flat([(-X, SY1), (X, SY1), (X, BACK), (-X, BACK)], REAR)


def turret(k):
    """Round stair tower in the west wall with slots and a small porch."""
    c, r, top = 16.1, 2.35, ROOF + 1.1
    n = 10 if k.lod == 0 else 6 if k.lod == 1 else 4
    pts = [(c + r * math.sin(t), 0.35 - r * math.cos(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, n + 1)]
    with k.use("plaster"):
        lv.quads(k, [[(*a, FOOT), (*b, FOOT), (*b, top), (*a, top)] for a, b in zip(pts[:-1], pts[1:])])
        k.box(4.6, 2.9, 4.0 - FOOT, c + 0.1, -1.75, FOOT)
        k.flat([*pts, (pts[-1][0], 1.2), (pts[0][0], 1.2)], top)
        x0, x1, z = pts[0][0], pts[-1][0], ROOF - 0.1
        lv.quads(k, [[(x1, 1.2, z), (x0, 1.2, z), (x0, 1.2, top), (x1, 1.2, top)], [(x1, 0.35, z), (x1, 1.2, z), (x1, 1.2, top), (x1, 0.35, top)], [(x0, 1.2, z), (x0, 0.35, z), (x0, 0.35, top), (x0, 1.2, top)]])
    with k.use("flat"):
        k.box(5.0, 3.1, 0.12, c + 0.1, -1.75, 4.0, bottom=True)
    y = 0.35 - r - 0.03
    for x, z, w, h in ((0, 17.7, 0.6, 3.2), (0, 14.2, 0.6, 1.7), (-0.75, 10.4, 0.3, 2.0), (0, 10.4, 0.3, 2.0), (0.75, 10.4, 0.3, 2.0), (-0.75, 7.0, 0.3, 2.0), (0, 7.0, 0.3, 2.0), (0.75, 7.0, 0.3, 2.0)) if k.lod < 2 else ((0, 14.2, 0.6, 6.7), (0, 7.0, 1.6, 5.4)):
        a = math.asin(x / r)
        with k.at(c + r * math.sin(a), 0.35 - r * math.cos(a), yaw=math.degrees(a)):
            pane(k, sbox(-w / 2, z, w / 2, z + h), -0.06 if k.lod == 0 else -0.2, "small")
    pane(k, sbox(c + 0.5, 0.35, c + 2.1, 3.0), -3.24, "doorglass")
    k.lamp(c + 1.3, -3.6, 3.4, 6)


def balcony(k):
    """Three shallow niches over a long balcony."""
    if k.lod == 2:
        return
    with k.use("plaster"):
        for x0, x1 in ((2.75, 3.1), (5.05, 5.75), (7.75, 8.4), (10.45, 10.8)):
            s.slab(k, x0, x1, 7.5, 14.0, 0.35, bottom=False)
        s.slab(k, 2.75, 10.8, 13.95, 14.1, 0.38)
        s.slab(k, 2.7, 10.9, 7.3, 7.5, 1.15)
    with k.use("rail"):
        path = [(2.75, 0), (2.75, -1.1), (10.85, -1.1), (10.85, 0)]
        for a, b in zip(path[:-1], path[1:]):
            k.beam((*a, 8.55), (*b, 8.55), 0.05)
        if k.lod == 0:
            for x in np.arange(2.75, 10.9, 0.27):
                k.box(0.025, 0.025, 1.05, x, -1.1, 7.5, top=False)


def forecourt(k):
    """Paving round the theatre with its kerb, benches, a poster column and three white poles, as in the photographs of 2016."""
    ground = Ground(E, N, FRONT, GROUND)
    s.paved(k, ground, LAWN, HOUSE, "paving", "kerb", [LAWN[1:22]])
    if k.lod == 2:
        return
    z = lambda x, y: ground(x, y) + 0.12
    for x, y in BENCHES:
        with k.at(x, y, z(x, y)):
            with k.use("foot"):
                for q in (-0.85, 0.85):
                    k.box(0.16, 0.42, 0.46, q, 0, -0.06)
            with k.use("plank"):
                k.box(2.0, 0.46, 0.07, 0, 0, 0.4, bottom=True)
    with k.at(*COLUMN, z(*COLUMN)):
        n = (16, 8)[k.lod]
        with k.use("column"):
            k.lathe([(0.72, -0.1), (0.72, 0.45), (0.64, 0.5)], n); k.lathe([(0.64, 3.1), (0.76, 3.15), (0.76, 3.5), (0.5, 3.75), (0.0, 3.95)], n)
        with k.use("poster"):
            k.lathe([(0.64, 0.5), (0.64, 3.1)], n)
    with k.use("canopy"):
        for x, y in POLES:
            k.tube([(x, y, z(x, y) - 0.1), (x, y, 8.5)], 0.05, 5)


def build(k):
    materials(k)
    forecourt(k)
    main_front(k)
    sides(k)
    hall(k)
    stage(k)


if __name__ == "__main__":
    s.write("erkel_theatre", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w26829510"], cut=[LAWN], info={"name": "Erkel Színház", "name_en": "Erkel Theatre", "year": 1911, "architect": "Jakab Dezső, Komor Marcell, Márkus Géza, Kotsis Iván"})
