"""Török bank house, Szervita tér 3 (Henrik Böhm and Ármin Hegedűs, 1906), glass front with the mosaic of Hungaria as patroness by Miksa Róth in the gable.

Sources: outline from the map (w227214781), front 11.4 m wide. Heights worked out from the photograph of Attila Brunner (2014, 07) with the width of the front, checked with the neighbours
(cornice of number 4 comes out at 22 m, as in the city); shapes and colours from the photographs of 19 April 2024 (02, CC0) and of 2017 (01, Globetrotter19).
The mosaic is a drawing of its own in flat shapes (shared_torok_mosaic.py), made by hand with the photograph open beside it. Nothing is traced.
Guessed: everything behind the front (the aerial photograph shows a light roof with a green glass part), the depth of the shop.
The names of the shops are left out; the dark band over the shop windows is the place for them.

Frame: origin in the middle of the front, which lies in y = 0 and looks to -y (north-east, towards the square).
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402
from landmarks import shared_torok_mosaic as art  # noqa: E402

E, N, FRONT = 941.444, -281.684, 50.2                              # middle of the front
ID = "w227214781"
HALF = 5.66
BAYS = (-3.45, 0.0, 3.45)
BW = 1.4                                                            # half width of a bay
SIDE = 4.97                                                         # inner edge of the stone pillars at both sides
SHOP, SILL, FIRST, BAND, SPRING, ARCH = 5.25, 6.25, 10.55, 11.6, 22.85, 1.3
ROOF = 24.6


def materials(k):
    k.material("stone", "#c6c2b8", rough=v.PAINT, pattern="ashlar", size=(1.4, 0.62), line=0.012, color2="#99948a", vary=0.1)
    k.material("coping", "#b3aea3", rough=v.PAINT, vary=0.14)
    k.material("dark", "#272c37", rough=0.42, metal=0.2, pattern="paving", size=(0.62, 1.05), line=0.012, color2="#14171d", vary=0.1)
    k.material("black", "#15161a", rough=0.14, vary=0.05)
    k.material("bronze", "#414c57", rough=0.5, metal=0.3, vary=0.22)
    k.material("snake", "#35424f", rough=0.42, metal=0.35, vary=0.18)
    k.material("frame", "#75644a", rough=0.5, metal=0.3, vary=0.2)
    k.material("glass", "#46545d", rough=0.07, kind="window", pattern="panes", size=(3.0, 9.0), color2="#7a6748", line=0.02, lit=0.4)
    k.material("loft", "#39434b", rough=0.1, kind="window", pattern="panes", size=(0.5, 0.5), color2="#232a2e", line=0.03, lit=0.0)      # the two round windows under the hoods: nobody lives behind them
    k.material("grid", "#3d4a52", rough=0.08, kind="window", pattern="panes", size=(0.42, 0.42), color2="#7a6748", line=0.03, lit=0.7)
    k.material("shop", "#343b3e", rough=0.08, kind="window", pattern="panes", size=(1.2, 1.75), color2="#7d6a40", line=0.05, lit=0.95)
    k.material("aqua", "#9cc4c0", rough=0.12, vary=0.05)
    k.material("ledge", "#cdbf9e", rough=0.6, vary=0.06)
    k.material("door", "#2c2a26", rough=0.4, kind="window", pattern="panes", size=(0.62, 2.6), color2="#5d4a2e", line=0.07, lit=0.8)
    k.material("face", "#cbc5b2", vary=0.12)
    k.material("iron", "#262b30", rough=0.5, metal=0.4)
    k.material("bars", "#262b30", rough=0.5, metal=0.4, pattern="lattice", size=(0.14, 0.62), line=0.024)
    k.material("lantern", "#fff2dc", kind="light", lit=0.8)
    k.material("wall", "#cfc8b8", vary=0.08)
    k.material("roof", "#a7afb1", rough=0.7, pattern="seams", size=(0.6, 2.4), vary=0.1)
    k.material("green_glass", "#7fa39b", rough=0.15, kind="window", pattern="panes", size=(0.9, 1.6), color2="#b9c2bf", line=0.06, lit=0.6)
    k.material("blue_ground", "#2c4f7d", rough=0.4, vary=0.28)
    for name, (color, rough, metal) in art.COLOURS.items():
        k.material(name, color, rough=rough, metal=metal, vary=0.14)


def both(line):
    """The line of one half and its mirror image, from the right end to the left."""
    return [(x, z) for x, z in line[::-1]] + [(-x, z) for x, z in line[1:]]


# half of the stone wave, from the middle to the right: its outer edge beside its inner one, read off the photograph of 2024
WAVE = [((0, 30.4), (0, 29.58)), ((0.4, 30.47), (0.33, 29.62)), ((0.8, 30.6), (0.67, 29.73)), ((1.1, 30.62), (0.93, 29.78)), ((1.42, 30.5), (1.2, 29.67)), ((1.7, 30.35), (1.45, 29.54)), ((2.05, 30.23), (1.78, 29.47)),
        ((2.38, 30.04), (1.98, 29.33)), ((2.62, 29.78), (2.13, 29.03)), ((2.77, 29.5), (2.3, 28.74)), ((2.88, 29.24), (2.55, 28.52)), ((3.02, 29.12), (2.8, 28.36)), ((3.15, 29.08), (2.95, 28.1)), ((3.42, 29.07), (3.4, 27.93)),
        ((3.7, 29.08), (3.8, 28.03)), ((3.9, 29.13), (3.92, 28.24)), ((4.13, 29.37), (4.02, 28.46)), ((4.4, 29.6), (4.3, 28.76)), ((4.8, 29.81), (4.6, 29.0)), ((5.2, 29.88), (4.9, 29.14)), ((HALF + 0.06, 29.92), (HALF + 0.06, 29.3))]
# half of the garland below the picture, from the middle to the right and up at the side
GARLAND = [(0, 25.73), (0.22, 25.66), (0.38, 25.45), (0.52, 25.25), (0.75, 25.07), (1.05, 24.95), (1.4, 24.86), (1.73, 24.82), (2.06, 24.86), (2.4, 24.93), (2.7, 25.05), (2.93, 25.22), (3.07, 25.44), (3.22, 25.64), (3.45, 25.73),
           (3.68, 25.66), (3.83, 25.46), (3.96, 25.27), (4.15, 25.1), (4.45, 25.01), (4.7, 25.04), (4.84, 25.16), (4.88, 25.36)]


def wave(t):
    """The line between the outer edge of the stone (0) and the picture (1), from the right end to the left."""
    return both([(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in WAVE])


GABLE = Polygon([(HALF, 22.0), *wave(0.0), (-HALF, 22.0)])


def mosaic_area():
    """All of the mosaic between the stone and the garland."""
    low = both(GARLAND)
    return Polygon([*wave(1.0), (-HALF, 25.3), *low[::-1], (HALF, 25.3)]).buffer(0).intersection(s8.box_poly(-SIDE, 20, SIDE, 40))


def mosaic_field():
    """The picture itself, inside of its border."""
    low = [(x, z + 0.24) for x, z in both(GARLAND)]
    side = Polygon([(4.64, 24), (4.64, 28.32), (4.4, 28.38), (4.2, 28.5), (4.02, 28.42), (3.8, 31), (-3.8, 31), (-4.02, 28.42), (-4.2, 28.5), (-4.4, 28.38), (-4.64, 28.32), (-4.64, 24)])
    round_ = side.intersection(Polygon([*low, (-9, 25.3), (-9, 31), (9, 31), (9, 25.3)]).buffer(0)).buffer(-0.12).buffer(0.12, quad_segs=3)
    return round_.intersection(mosaic_area().buffer(-0.09, join_style="mitre"))


def mosaic(k):
    area, low = mosaic_area(), both(GARLAND)
    if k.lod == 2:
        for mat, p in (("gold", area.simplify(0.25)), ("halo", v.rounded(art.CX, art.CZ, 2.0, 1.9, 8)), ("purple", Polygon([(-0.9, 25.6), (0.9, 25.6), (0.6, 28.3), (0, 28.9), (-0.6, 28.3)])), ("brown", s8.box_poly(-4.6, 25.6, -2.9, 27.2)), ("beige", s8.box_poly(2.9, 25.6, 4.6, 27.0))):
            with k.use(mat):
                v.plane(k, p, -0.03 if mat == "gold" else -0.08)
        return
    with k.use("gold"):
        v.plane(k, area, -0.01)                                     # behind the shapes, closes the seams between them
    for mat, p in art.picture(area, mosaic_field(), least=0.1 * k.lod):
        with k.use(mat):
            v.plane(k, p.simplify(0.05) if k.lod else p, -0.03 - 0.01 * k.lod)
    with k.use("blue_ground"):                                      # between the arches and the garland
        v.plane(k, Polygon([(-SIDE, 22.0), (SIDE, 22.0), (SIDE, 25.3), *low, (-SIDE, 25.3)]).buffer(0).difference(arches(0.0)), -0.01)
    side = [(4.88, z) for z in np.arange(25.5, 28.75, 0.17)]
    path = side[::-1] + low + [(-x, z) for x, z in side]
    with k.use("bronze"), k.nocollide():                            # rope of roses
        k.tube([(x, -0.12, z) for x, z in (path if not k.lod else LineString(path).simplify(0.06).coords)], 0.085 if not k.lod else 0.13, 5 if not k.lod else 4)
        if not k.lod:
            line = LineString(path)
            for i in range(int(line.length / 0.125)):
                q = line.interpolate(0.125 * i)
                t = 0.06 * math.sin(2.4 * i)
                v.bud(k, q.x + t, -0.18 - 0.03 * (i % 3), q.y + 0.07 * math.cos(3.9 * i), 0.085 + 0.02 * (i % 2))
            for x in (-1.725, 1.725):                               # fruit under the heads
                for i in range(7):
                    v.bud(k, x + 0.11 * (i % 3 - 1), -0.24 - 0.04 * (i % 2), 24.62 + 0.09 * (i // 2), 0.1)
            for x in BAYS:                                          # leaves beside the discs
                for s in (-1, 1):
                    k.tube([(x + s * 0.28, -0.16, 25.36), (x + s * 0.34, -0.2, 25.0), (x + s * 0.24, -0.15, 24.66)], [0.09, 0.12, 0.02], 5)
            for s in (-1, 1):
                with k.at(s * 4.94, -0.3, 28.82, pitch=90):
                    k.cylinder(0.15, 0.1, n=10); k.cylinder(0.09, 0.14, n=8)
    with k.use("dark"):
        for x in BAYS:                                              # keystones
            s8.relief(k, [(x - 0.2, 24.3), (x + 0.2, 24.3), (x + 0.27, 25.2), (x - 0.27, 25.2)], 0.32)
    with k.use("face"):
        for x in BAYS:
            with k.at(x, -0.34, 25.42, pitch=90):
                k.cylinder(0.2, 0.1, n=14 if not k.lod else 6)


def arches(d):
    return shapely.union_all([v.arch(x, 20.7, 2 * BW - 0.1 + 2 * d, SPRING + ARCH + d - 20.7, n=10)[0] for x in BAYS])


def opening(d=0.0):
    """Window in the picture: a broad arch with a round lobe at each side."""
    return shapely.union_all([v.arch(0, 25.72, 1.2 + 2 * d, 0.92 + d, n=7)[0], *(v.rounded(s * 0.56, 25.98, 0.52 + 2 * d, 0.52 + 2 * d, 10) for s in (-1, 1))]).buffer(0)


def head(k, x):
    """Winged head below a window whose dark frame is made of snakes."""
    half = [(0, 26.93), (0.24, 26.9), (0.34, 27.0), (0.52, 26.97), (0.62, 26.84), (0.64, 26.7), (0.76, 26.63), (0.96, 26.58), (1.07, 26.4), (1.05, 26.12), (1.15, 25.86), (1.05, 25.64), (0.76, 25.6), (0.5, 25.66), (0.3, 25.6), (0, 25.6)]
    cloud = Polygon([*half, *((-a, b) for a, b in half[::-1])]).buffer(0)
    with k.at(x):
        hole = opening()
        with k.use("bronze"):
            s8.relief(k, cloud.difference(hole), 0.3, -0.02)
        with k.use("loft"):
            v.plane(k, hole, -0.14, (-1.0, 25.0), 0.4)
        if k.lod:
            with k.use("face"):
                s8.relief(k, [(-1.0, 25.55), (-0.3, 25.3), (-0.28, 24.7), (0.28, 24.7), (0.3, 25.3), (1.0, 25.55), (0.5, 25.72), (0.22, 26.05), (-0.22, 26.05), (-0.5, 25.72)], 0.42)
            return
        with k.use("bronze"), k.nocollide():
            inner = opening(0.0).difference(opening(-0.07))
            s8.relief(k, inner.intersection(s8.box_poly(-1, 25.8, 1, 27)), 0.06, -0.15)
            for t in (40, 68, 112, 140):
                a = math.radians(t)
                k.beam((0.34 * math.cos(a), -0.17, 26.02 + 0.3 * math.sin(a)), (0.6 * math.cos(a), -0.17, 26.02 + 0.6 * math.sin(a)), 0.03, caps=False)
            arc = [(0.34 * math.cos(a), -0.17, 26.02 + 0.3 * math.sin(a)) for a in np.linspace(0.2, math.pi - 0.2, 6)]
            for p, q in zip(arc[:-1], arc[1:]):
                k.beam(p, q, 0.035, caps=False)
        with k.use("snake"), k.nocollide():
            for s in (-1, 1):
                way = [(0.2, 26.9, 0.3), (0.34, 27.02, 0.42), (0.52, 27.0, 0.4), (0.62, 26.84, 0.36), (0.68, 26.68, 0.36), (0.9, 26.62, 0.37), (1.05, 26.44, 0.36), (1.02, 26.16, 0.35), (1.12, 25.9, 0.36), (1.05, 25.66, 0.37), (0.84, 25.62, 0.38), (0.74, 25.78, 0.4), (0.9, 25.92, 0.38)]
                k.tube([(s * a, -d, b) for a, b, d in way], [0.03, 0.085, 0.075, 0.065, 0.07, 0.07, 0.075, 0.07, 0.07, 0.065, 0.06, 0.05, 0.02], 5)
                k.tube([(s * 0.95, -0.36, 25.62), (s * 0.6, -0.42, 25.66), (s * 0.3, -0.5, 25.72)], [0.05, 0.07, 0.05], 5)
        with k.use("face"), k.nocollide():
            cap = lambda a, b, r0, r1: ("cap", *a, *b, r0, r1)
            k.blobs([(0, -0.4, 25.36, 0.23, 0.2, 0.33), cap((0, -0.58, 25.5), (0, -0.66, 25.33), 0.035, 0.055), cap((-0.13, -0.56, 25.55), (0.13, -0.56, 25.55), 0.05, 0.05), (0, -0.55, 25.1, 0.1, 0.07, 0.07),          # face, nose, brow, chin
                     *[c for s in (-1, 1) for c in (cap((s * 0.2, -0.44, 25.68), (s * 0.3, -0.42, 25.4), 0.1, 0.07), cap((s * 0.25, -0.42, 25.12), (s * 0.3, -0.38, 24.9), 0.06, 0.09), cap((s * 0.3, -0.38, 24.9), (s * 0.24, -0.34, 24.66), 0.09, 0.05),
                                                    cap((s * 0.34, -0.36, 24.86), (s * 0.4, -0.32, 24.62), 0.06, 0.03))]], res=0.035, tris=620)
            k.lathe([(0.12, 0.0), (0.29, 0.0), (0.27, 0.1), (0.2, 0.24), (0.0, 0.3)], 10, x=0, y=-0.4, z=25.68, crease=50)                                                      # cap with its ridge
            for a in (-0.11, 0.0, 0.11):
                k.box(0.07, 0.3, 0.2, a, -0.46, 25.88, bottom=True)
            for s in (-1, 1):                                       # wings in three rows of feathers
                for d, tips in ((0.16, ((0.26, 25.42), (0.5, 25.5), (1.02, 25.62), (1.03, 25.5), (0.98, 25.44), (1.0, 25.3), (0.9, 25.24), (0.88, 25.12), (0.74, 25.08), (0.66, 24.98), (0.44, 25.04), (0.28, 25.18))),
                                (0.22, ((0.26, 25.42), (0.5, 25.5), (0.84, 25.57), (0.84, 25.42), (0.74, 25.34), (0.7, 25.22), (0.54, 25.16), (0.28, 25.22))), (0.28, ((0.26, 25.42), (0.5, 25.5), (0.62, 25.52), (0.6, 25.4), (0.48, 25.3), (0.28, 25.26)))):
                    s8.relief(k, [(s * a, b) for a, b in tips[::-s]], d)
        with k.use("slate2"):                                       # eyes and the open mouth
            for s in (-1, 1):
                v.plane(k, v.rounded(s * 0.095, 25.46, 0.1, 0.055, 6), -0.605)
            v.plane(k, v.rounded(0, 25.2, 0.13, 0.055, 6), -0.615)


def gable(k):
    """Stone frame of the gable: a wave of five mouldings that hangs deep round two consoles, with a bow of bronze over each."""
    shape = [(0, 0.46), (0.3, 0.46), (0.34, 0.3), (0.41, 0.3), (0.44, 0.4), (0.56, 0.4), (0.6, 0.26), (0.68, 0.26), (0.71, 0.33), (0.93, 0.33), (1.0, 0.02)] if not k.lod else [(0, 0.44), (0.5, 0.42), (0.94, 0.3), (1.0, 0.02)] if k.lod == 1 else [(0, 0.4), (1.0, 0.3)]
    lines = [[(x, -d, z) for x, z in wave(t)][::3 if k.lod == 2 else 1] for t, d in shape]
    with k.use("coping"):
        for a, b in zip(lines[:-1], lines[1:]):
            n = len(a)
            s8.smooth(k, np.array(a + b), [t for i in range(n - 1) for t in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))])
        top = lines[0]
        for p, q in zip(top[:-1], top[1:]):                         # top of the wall
            k.face([p, (p[0], 0.5, p[2]), (q[0], 0.5, q[2]), q])
        with k.at(0, 0.5):
            v.plane(k, GABLE.intersection(s8.box_poly(-9, ROOF - 0.5, 9, 40)).simplify(0.02 * 4 ** k.lod), 0.0, back=True)
        for s in (-1, 1):                                           # ends of the wall
            j = 0 if s > 0 else -1
            x = top[j][0]
            k.face([*(l[j] for l in lines), (x, 0.5, lines[-1][j][2]), (x, 0.5, top[j][2])][::s])
            a, b = ((s * HALF, 0), (s * HALF, 0.5))[::s]
            k.face([(*a, 20.0), (*b, 20.0), (*b, 29.4), (*a, 29.4)])
            if k.lod < 2:
                x0, x1 = sorted((s * SIDE, s * (HALF + 0.05)))
                for z, h, d in ((28.96, 0.1, 0.36), (29.06, 0.12, 0.44), (29.18, 0.14, 0.52)):        # the pillar ends under the wave
                    s8.block(k, x0, x1, z, z + h, d)
                x = s * 3.45
                k.box(0.36, 0.5, 0.3, x, -0.5, 28.92, bottom=True)
                if not k.lod:
                    with k.at(x + 0.19, -0.56, 29.2, roll=90):
                        k.cylinder(0.13, 0.38, n=9)
                    s8.relief(k, [(x - 0.15, 28.92), (x - 0.13, 28.3), (x - 0.1, 27.9), (x + 0.1, 27.9), (x + 0.13, 28.3), (x + 0.15, 28.92)], 0.28, -0.3)
                    s8.relief(k, s8.box_poly(x - 0.17, 28.3, x + 0.17, 28.38), 0.34, -0.3); s8.relief(k, s8.box_poly(x - 0.13, 27.88, x + 0.13, 27.95), 0.32, -0.3)
                    k.sphere(0.12, x, -0.46, 27.76, n=8, squash=1.25)
                with k.use("snake"):
                    y = -0.1
                    s8.relief(k, shapely.affinity.translate(v.rounded(0, 0, 1.0, 0.62, 12).difference(v.rounded(0, -0.05, 0.7, 0.4, 10)).intersection(s8.box_poly(-1, -0.14, 1, 1)), x, 29.3), 0.2, y)
                    if not k.lod:
                        for a in (-1, 1):
                            v.bud(k, x + a * 0.42, y - 0.12, 29.2, 0.17)


def bow(k, x, z0, z1, low=0.0):
    """Glazed bow of one storey between two pillars: flat middle, curved ends, bronze bars; above it the dark band of the floor."""
    plan = [(-BW, 0.0), (-BW + 0.12, -0.26), (-0.98, -0.42), (0.98, -0.42), (BW - 0.12, -0.26), (BW, 0.0)] if not k.lod else [(-BW, 0.0), (-0.98, -0.42), (0.98, -0.42), (BW, 0.0)]
    zt = z0 + (z1 - z0) * 0.76
    lit = k.rng.random()
    for (ax, ay), (bx, by) in zip(plan[:-1], plan[1:]):
        L = math.hypot(bx - ax, by - ay)
        with k.use("glass"):
            k.mesh([(x + ax, ay, z0), (x + bx, by, z0), (x + bx, by, z1), (x + ax, ay, z1)], [[0, 1, 2], [0, 2, 3]], uv=[[0.6, 0.6], [0.6 + L, 0.6], [0.6 + L, 0.6 + z1 - z0], [0.6, 0.6 + z1 - z0]], aux=lit)
    if k.lod:
        return
    with k.use("frame"):
        for ax, ay in plan[1:-1]:
            k.box(0.075, 0.075, z1 - z0, x + ax, ay - 0.02, z0, top=False)
        path = [(x + a, b) for a, b in plan]
        for z in (z0, zt, z1 - 0.07):
            k.sweep([(0, 0), (0.05, 0), (0.05, 0.07), (0, 0.07)], path, z=z, caps=False)
        pane = s8.box_poly(x - 0.94, zt + 0.07, x + 0.94, z1 - 0.07)              # the light over the big pane has a frame of its own
        s8.relief(k, pane.difference(pane.buffer(-0.09, join_style="mitre")), 0.05, -0.42)


def spandrel(k, x, z0, z1):
    plan = [(-BW, 0.0), (-BW + 0.12, -0.28), (-0.98, -0.46), (0.98, -0.46), (BW - 0.12, -0.28), (BW, 0.0)] if not k.lod else [(-BW, 0.0), (-0.98, -0.46), (0.98, -0.46), (BW, 0.0)]
    with k.use("dark"):
        for (ax, ay), (bx, by) in zip(plan[:-1], plan[1:]):
            k.face([(x + ax, ay, z0), (x + bx, by, z0), (x + bx, by, z1), (x + ax, ay, z1)])
        k.flat([(x + a, b) for a, b in plan], z1)
        k.flat([(x + a, b) for a, b in plan], z0, up=False)


def upper(k):
    """Second to fourth floor: stone pillars at the sides, dark pillars, three bows on two storeys, three arched windows with balconies."""
    with k.use("stone"):
        for s in (-1, 1):
            a, b = sorted((s * SIDE, s * HALF))
            s8.block(k, a, b, BAND - 0.1, 29.3, 0.3)
    with k.use("dark"):
        v.plane(k, s8.box_poly(-SIDE, BAND, SIDE, SPRING + ARCH + 0.2).difference(arches(0.0)).difference(shapely.union_all([s8.box_poly(x - BW + 0.02, BAND + 0.1, x + BW - 0.02, 20.7) for x in BAYS])), 0.0)
        for x in (-1.725, 1.725, -SIDE + 0.06, SIDE - 0.06):
            w = 0.6 if abs(x) < 3 else 0.12
            k.box(w, 0.3, SPRING - BAND, x, -0.15, BAND)
        if not k.lod:
            for x in BAYS:                                          # raised arches in two steps
                s8.relief(k, arch_ring(x, BW - 0.05, 0.22), 0.3); s8.relief(k, arch_ring(x, BW + 0.17, 0.14), 0.18)
    if k.lod == 2:
        with k.use("glass"):
            for x in BAYS:
                for z0, z1 in ((11.8, 15.5), (16.5, 20.0), (20.8, 23.9)):
                    v.plane(k, s8.box_poly(x - 1.25, z0, x + 1.25, z1), -0.05, (0, 0), k.rng.random())
        return
    for x in BAYS:
        spandrel(k, x, BAND, BAND + 0.12); bow(k, x, BAND + 0.12, 15.5); spandrel(k, x, 15.5, 16.5)
        bow(k, x, 16.5, 19.95); spandrel(k, x, 19.95, 20.72)
        o = v.arch(x, 20.72, 2 * BW - 0.1, SPRING + ARCH - 20.72, n=10)[0]
        with k.use("glass"):
            v.plane(k, o, 0.22 if not k.lod else -0.04, (x - 0.9, 20.1), k.rng.random())
        if not k.lod:
            with k.use("dark"):
                v._reveal(k, o.exterior if o.exterior.is_ccw else shapely.geometry.polygon.orient(o).exterior, 0.22)
            with k.use("frame"):
                s8.relief(k, sashes(x).intersection(o), 0.06, 0.2)
        path = [(x - BW - 0.06, 0.0), (x - BW, -0.42), (x - 0.75, -0.66), (x + 0.75, -0.66), (x + BW, -0.42), (x + BW + 0.06, 0.0)]
        with k.use("iron"):
            k.flat(path, 20.78); k.flat(path, 20.66 if not k.lod else 20.77, up=False)
            k.sweep([(0, 0), (0.02, 0), (0.02, 0.12), (0, 0.12)], path, z=20.66, caps=False)
        v.rail(k, path, 1.05, 20.78, "bars", "iron")
        if not k.lod:
            with k.use("iron"), k.nocollide():
                k.tube([(a, b - 0.02, 21.68) for a, b in path], 0.018, 4)
            with k.use("bronze"), k.nocollide():                    # wreath and garland on the railing
                k.tube([(x + 0.17 * math.cos(a), -0.72, 21.38 + 0.17 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)], 0.045, 5, caps=False)
                for s in (-1, 1):
                    k.tube([(x + s * 0.12, -0.72, 21.52), (x + s * 0.3, -0.73, 21.44), (x + s * 0.5, -0.73, 21.5), (x + s * 0.66, -0.71, 21.7), (x + s * 0.68, -0.71, 21.5)], [0.04, 0.055, 0.045, 0.05, 0.02], 5)
    with k.use("bronze"), k.nocollide():
        for x, w in ((-1.725, 1.0), (1.725, 1.0), (-SIDE + 0.2, 0.45), (SIDE - 0.2, 0.45)):        # capitals like winged masks
            if k.lod:
                s8.relief(k, [(x - w * 0.46, 22.9), (x - w * 0.36, 22.1), (x + w * 0.36, 22.1), (x + w * 0.46, 22.9), (x, 22.6)], 0.42)
                continue
            cap = lambda a, b, r0, r1: ("cap", a[0] * w, a[1], a[2], b[0] * w, b[1], b[2], r0, r1)
            with k.at(x):
                k.blobs([(0, -0.3, 22.34, 0.3 * w, 0.17, 0.24), cap((0, -0.44, 22.52), (0, -0.5, 22.26), 0.05, 0.09)]
                        + [c for s in (-1, 1) for c in (cap((s * 0.05, -0.42, 22.5), (s * 0.42, -0.34, 22.84), 0.075, 0.05), cap((s * 0.34, -0.33, 22.66), (s * 0.34, -0.33, 22.12), 0.09, 0.07), cap((s * 0.12, -0.42, 22.3), (s * 0.28, -0.4, 22.2), 0.08, 0.06), cap((0, -0.4, 22.06), (s * 0.3, -0.37, 22.06), 0.06, 0.05))], res=0.04, tris=300)
    if not k.lod:
        for x in (-1.725, 1.725, -4.9, 4.9):                        # ornament between the arches: a leaf of gold and blue on a pale ground
            leaf = Polygon([(x + a, b) for a, b in ((0, 23.3), (0.13, 23.56), (0.34, 23.98), (0.3, 24.14), (0.13, 24.2), (0, 24.4), (-0.13, 24.2), (-0.3, 24.14), (-0.34, 23.98), (-0.13, 23.56))]).intersection(s8.box_poly(-SIDE, 20, SIDE, 30))
            with k.use("gilt"):
                s8.relief(k, leaf, 0.06, -0.01)
            with k.use("halo"):
                v.plane(k, leaf.buffer(-0.035), -0.075)
            with k.use("blue"):
                for s in (-1, 1):
                    v.plane(k, Polygon([(x + s * a, b) for a, b in ((0.03, 23.5), (0.13, 23.74), (0.24, 23.98), (0.1, 23.94))]).intersection(leaf), -0.08)
            with k.use("gilt"):
                v.plane(k, v.rounded(x, 24.06, 0.15, 0.2, 7).intersection(leaf), -0.085); v.plane(k, v.rounded(x, 23.66, 0.05, 0.26, 5).intersection(leaf), -0.085)


def sashes(x):
    """Bronze frame of an arched window: a door with a round top, an arc and bars round it."""
    c = SPRING
    at = lambda r, t: (x + r * math.cos(math.radians(t)), c + r * math.sin(math.radians(t)))
    bar = lambda a, b, w: LineString([a, b]).buffer(w / 2, cap_style="flat")
    door = v.arch(x, 20.72, 1.06, 2.66, n=8)[0]
    whole = v.arch(x, 20.72, 2 * BW - 0.1, SPRING + ARCH - 20.72, n=10)[0]
    parts = [whole.difference(whole.buffer(-0.09)), door.buffer(0.12, join_style="mitre").difference(door), LineString([at(0.97, t) for t in range(0, 181, 15)]).buffer(0.028, cap_style="flat")]
    parts += [bar(at(0.6, t), at(1.34, t), 0.085) for t in (60, 120)] + [bar(at(0.6, t), at(0.97, t), 0.04) for t in (30, 90, 150)]
    for s in (-1, 1):
        parts += [bar((x + s * 0.6, c), (x + s * 1.35, c), 0.085), bar((x + s * 0.97, c), (x + s * 0.97, 20.72), 0.05), *(bar((x + s * 0.6, z), (x + s * 0.97, z), 0.035) for z in (21.5, 22.2))]
    return shapely.union_all(parts).difference(door)


def arch_ring(x, r, w):
    c = SPRING
    t = np.linspace(0, math.pi, 13)
    out = [(x + (r + w) * math.cos(a), c + (r + w - 0.05) * math.sin(a)) for a in t]
    inn = [(x + r * math.cos(a), c + (r - 0.05) * math.sin(a)) for a in t[::-1]]
    return Polygon(out + inn).buffer(0)


def lower(k):
    """Shop with panes in bronze, dark band, gallery storey with three large panes, black band."""
    y = -0.12
    with k.use("black"):
        s8.block(k, -HALF, HALF, FIRST, BAND, 0.42)
        s8.block(k, -HALF, HALF, SHOP, SHOP + 0.62, 0.5)
        for s in (-1, 1):
            a, b = sorted((s * 4.78, s * HALF))
            s8.block(k, a, b, SHOP + 0.6, FIRST, 0.3)
    with k.use("ledge"):
        s8.strip(k, 2 * HALF, 0, SHOP + 0.6, 0.42, 0.62)
    if not k.lod:
        with k.use("gilt"):
            for z, d in ((FIRST + 0.01, 0.44), (BAND - 0.05, 0.44), (SHOP + 0.01, 0.52)):
                s8.block(k, -HALF, HALF, z, z + 0.04, d)
    parts = [(-4.72, -2.52), (-2.38, 2.38), (2.52, 4.72)]
    for i, (a, b) in enumerate(parts):
        with k.use("glass"):
            v.plane(k, s8.box_poly(a, SILL, b, FIRST), y, (a - 0.5, SILL - 0.5), 0.2 + 0.3 * i)
        if i == 1 and k.lod < 2:
            with k.use("grid"):
                v.plane(k, s8.box_poly(a, 9.2, b, FIRST), y - 0.02, (a, 9.2), 0.7)
        if not k.lod:
            with k.use("frame"):
                for x in (a, b):
                    k.box(0.14, 0.14, FIRST - SILL, x, y - 0.05, SILL, top=False)
                if i == 1:
                    k.box(b - a, 0.12, 0.12, 0, y - 0.05, 9.12, bottom=True)
                    for x in (-1.3, 1.3):
                        k.box(0.09, 0.1, FIRST - 9.2, x, y - 0.05, 9.2, top=False)
    # ground floor
    with k.use("black"):
        v.plane(k, s8.box_poly(-HALF, v.FOOT, HALF, 0.12), 0.0)
        k.flat(s8.box_poly(-HALF, -0.0, HALF, 0.6), 0.12)
    for a, b, mat in ((-HALF, -4.5, "aqua"), (-4.5, -2.75, "door"), (-2.75, 1.2, "shop"), (1.2, 2.75, "door"), (2.75, 4.5, "shop"), (4.5, HALF, "aqua")):
        d = 0.35 if mat == "door" and not k.lod else 0.05 if not k.lod else -0.02
        with k.use(mat):
            v.plane(k, s8.box_poly(a, 0.12, b, 3.35), d, (a, 0.12), k.rng.random())
        with k.use("shop"):
            v.plane(k, s8.box_poly(a, 3.35, b, SHOP + 0.3), 0.05 if not k.lod else -0.02, (a, 3.35), k.rng.random())
        if not k.lod:
            with k.use("frame"):
                k.box(0.1, 0.16, SHOP - 0.12, a + (0.05 if a == -HALF else 0), 0.02, 0.12, top=False)
                k.box(b - a, 0.16, 0.12, (a + b) / 2, 0.02, 3.3, bottom=True)
            if mat == "door":
                with k.use("dark"):
                    k.face([(a, 0.05, 0.12), (a, d, 0.12), (a, d, 3.35), (a, 0.05, 3.35)]); k.face([(b, 0.05, 0.12), (b, d, 0.12), (b, d, 3.35), (b, 0.05, 3.35)][::-1])
                    k.face([(a, 0.05, 3.35), (a, d, 3.35), (b, d, 3.35), (b, 0.05, 3.35)])
    if not k.lod:
        with k.use("frame"):
            k.box(0.1, 0.16, SHOP - 0.12, HALF - 0.05, 0.02, 0.12, top=False)
        for x in (-3.7, -1.2, 1.7, 4.1):                            # round lamps under the band
            with k.use("iron"), k.nocollide():
                k.beam((x, -0.4, 4.05), (x, -0.4, SHOP), 0.03, caps=False)
            with k.use("lantern"), k.nocollide():
                k.sphere(0.17, x, -0.4, 3.9, n=7)
            k.lamp(x, -0.9, 3.8, 4)


def body(k, plan):
    """The house behind the front: walls towards the yards and neighbours, roof with a glass part."""
    c = [tuple(q) for q in plan]
    front = min(range(len(c)), key=lambda i: c[i][1] + c[(i + 1) % len(c)][1])
    for i in range(len(c)):
        if i == front:
            continue
        p, q = c[i], c[(i + 1) % len(c)]
        L = math.dist(p, q)
        back = min(p[1], q[1]) > 25
        v.plain(k, p, q, ROOF, 3 if back else 0, (1.2, 5.4, 9.6, 13.8, 18.0), mat="wall")
    with k.use("roof"):
        k.flat(Polygon(c), ROOF)
    if k.lod < 2:
        with k.use("green_glass"):
            k.face([(-3.2, 2.2, ROOF + 0.1), (3.2, 2.2, ROOF + 0.1), (3.2, 6.5, ROOF + 1.9), (-3.2, 6.5, ROOF + 1.9)])
        with k.use("roof"):
            k.face([(3.2, 6.5, ROOF + 1.9), (3.2, 9.5, ROOF + 0.05), (-3.2, 9.5, ROOF + 0.05), (-3.2, 6.5, ROOF + 1.9)])
            for s in (-1, 1):
                t = [(s * 3.2, 2.2, ROOF + 0.05), (s * 3.2, 9.5, ROOF + 0.05), (s * 3.2, 6.5, ROOF + 1.9)]
                k.face(t if s > 0 else t[::-1])
        v.chimneys(k, [(-4.6, 14, 90), (4.4, 20, 90)], ROOF, mat="wall")


def build(k):
    materials(k)
    s8.coarse(k, 0.4)
    _, plan = v.place(ID, E, N, FRONT)
    if k.lod:                                                       # from afar a closed wall lies behind the panes, bands and pillars
        for mat, x0, z0, x1, z1, y in (("dark", -HALF, SHOP, HALF, 25.5, 0.02), ("stone", -HALF, BAND, -SIDE, 29.3, -0.02), ("stone", SIDE, BAND, HALF, 29.3, -0.02),
                                       ("black", -HALF, FIRST, HALF, BAND, -0.03), ("black", -HALF, SHOP, HALF, SILL, -0.03)):
            with k.use(mat):
                v.plane(k, s8.box_poly(x0, z0, x1, z1), y)
    lower(k); upper(k); mosaic(k); gable(k)
    if k.lod < 2:
        for x in (-1.725, 1.725):
            head(k, x)
    body(k, np.asarray(plan.exterior.coords)[:-1])
    k.flood(0, -7, 9, power=60, aim=(0, 0, 26))


if __name__ == "__main__":
    v.main("torok_bank_house", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Török-bankház", "name_en": "Turkish Bank House", "year": 1906, "architect": "Henrik Böhm, Ármin Hegedűs"})
