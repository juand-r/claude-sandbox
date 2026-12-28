"""Török bank house, Szervita tér 3 (Henrik Böhm and Ármin Hegedűs, 1906), glass front with the mosaic of Hungaria as patroness by Miksa Róth in the gable.

Sources: outline from the map (w227214781), front 11.4 m wide. Heights worked out from the photograph of Attila Brunner (2014, 07) with the width of the front, checked with the neighbours
(cornice of number 4 comes out at 22 m, as in the city); shapes and colours from the photographs of 19 April 2024 (02, CC0) and of 2017 (01, Globetrotter19).
The mosaic is drawn here with about 60 flat shapes: rays, halo, seated figure, two angels, a crowd on both sides. It is a free drawing after the composition, not a trace.
Guessed: everything behind the front (the aerial photograph shows a light roof with a green glass part), the depth of the shop.
The names of the shops are left out; the dark band over the shop windows is the place for them.

Frame: origin in the middle of the front, which lies in y = 0 and looks to -y (north-east, towards the square).
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

E, N, FRONT = 941.444, -281.684, 50.2                              # middle of the front
ID = "w227214781"
HALF = 5.66
BAYS = (-3.45, 0.0, 3.45)
BW = 1.4                                                            # half width of a bay
SIDE = 4.97                                                         # inner edge of the stone pillars at both sides
SHOP, SILL, FIRST, BAND, SPRING, ARCH = 5.25, 6.25, 10.55, 11.6, 22.85, 1.3
OUTER = [(0, 30.55), (0.5, 30.68), (1.0, 30.86), (1.5, 30.74), (2.0, 30.32), (2.45, 29.75), (2.85, 29.3), (3.3, 29.05), (3.75, 29.08), (4.2, 29.4), (4.7, 29.72), (5.1, 29.85), (HALF + 0.06, 29.9)]
ROOF = 24.6


def materials(k):
    k.material("stone", "#b9b4a8", pattern="ashlar", size=(1.4, 0.62), line=0.012, color2="#8f8a7f", vary=0.08)
    k.material("coping", "#aaa599", vary=0.12)
    k.material("dark", "#24282e", rough=0.45, metal=0.3, vary=0.08)
    k.material("black", "#17191c", rough=0.15, vary=0.05)
    k.material("bronze", "#2e3a3a", rough=0.5, metal=0.4, vary=0.16)
    k.material("frame", "#5f5239", rough=0.42, metal=0.55, vary=0.08)
    k.material("glass", "#46545d", rough=0.07, kind="window", pattern="panes", size=(3.0, 9.0), color2="#94793c", line=0.02, lit=0.4)
    k.material("grid", "#3d4a52", rough=0.08, kind="window", pattern="panes", size=(0.42, 0.42), color2="#94793c", line=0.03, lit=0.7)
    k.material("shop", "#343b3e", rough=0.08, kind="window", pattern="panes", size=(1.2, 1.75), color2="#7d6a40", line=0.05, lit=0.95)
    k.material("aqua", "#a3bdb8", rough=0.12, vary=0.05)
    k.material("door", "#2c2a26", rough=0.4, kind="window", pattern="panes", size=(0.62, 2.6), color2="#5d4a2e", line=0.07, lit=0.8)
    k.material("face", "#cbc5b2", vary=0.12)
    k.material("iron", "#262b30", rough=0.5, metal=0.4)
    k.material("bars", "#262b30", rough=0.5, metal=0.4, pattern="lattice", size=(0.14, 0.62), line=0.024)
    k.material("lantern", "#fff2dc", kind="light", lit=0.8)
    k.material("wall", "#cfc8b8", vary=0.08)
    k.material("roof", "#a7afb1", rough=0.7, pattern="seams", size=(0.6, 2.4), vary=0.1)
    k.material("green_glass", "#7fa39b", rough=0.15, kind="window", pattern="panes", size=(0.9, 1.6), color2="#b9c2bf", line=0.06, lit=0.6)
    for name, color, rough, metal in (("blue", "#2d3d5a", 0.4, 0.0), ("gold", "#b8914a", 0.34, 0.5), ("gold2", "#94804f", 0.4, 0.4), ("halo", "#cbb27a", 0.36, 0.4), ("purple", "#5d5b78", 0.5, 0.0),
                                      ("wine", "#572e34", 0.5, 0.0), ("white", "#b7b3a7", 0.5, 0.0), ("slate", "#535a64", 0.5, 0.0), ("teal", "#6a857f", 0.5, 0.0), ("red", "#7e3c34", 0.5, 0.0),
                                      ("orange", "#99653c", 0.5, 0.0), ("brown", "#584638", 0.5, 0.0), ("moss", "#434e41", 0.5, 0.0), ("ochre", "#ad946a", 0.5, 0.0), ("flag", "#50694f", 0.5, 0.0), ("gilt", "#927a45", 0.42, 0.6)):
        k.material(name, color, rough=rough, metal=metal, vary=0.1)


def both(line):
    """The line of one half and its mirror image, from the right end to the left."""
    return [(x, z) for x, z in line[::-1]] + [(-x, z) for x, z in line[1:]]


GABLE = Polygon([(HALF, 22.0), *both(OUTER), (-HALF, 22.0)])
CX, CZ = 0.05, 28.05                                                # middle of the halo


def garland_line():
    """Lower edge of the mosaic: garlands that hang between three roundels over the pillars and rise at both sides."""
    out = []
    for i in range(3):
        a = -SIDE + 0.35 + (2 * SIDE - 0.7) * i / 3
        b = -SIDE + 0.35 + (2 * SIDE - 0.7) * (i + 1) / 3
        c = BAYS[i]
        out += [(a + (c - a) * t, 24.62 + 0.85 * math.sin(t * math.pi / 2) ** 1.5) for t in (0.12, 0.35, 0.6, 0.82, 1.0)] + [(c + (b - c) * t, 24.62 + 0.85 * math.cos(t * math.pi / 2) ** 1.5) for t in (0.2, 0.42, 0.66, 0.88)]
    return out


def ell(x, z, w, h, n=8):
    return v.rounded(x, z, w, h, n)


def figures():
    """The mosaic: (material, shape), painted one over the other."""
    P = Polygon
    out = [("halo", ell(CX, CZ, 2.15, 2.15, 16))]
    for s in (-1, 1):                                               # wings of the two angels
        out += [("slate", P([(CX + s * x, z) for x, z in ((0.82, 26.5), (1.2, 26.35), (1.62, 26.75), (1.68, 27.45), (1.52, 28.1), (1.22, 28.55), (1.12, 28.1), (1.18, 27.5), (0.98, 27.0))])),
                ("teal", P([(CX + s * x, z) for x, z in ((0.72, 26.95), (0.98, 27.0), (1.15, 26.3), (1.25, 25.7), (0.8, 25.7))])),
                ("ochre", ell(CX + s * 0.86, 27.1, 0.26, 0.3, 6)),
                ("red", P([(CX + s * x, z) for x, z in ((0.85, 26.75), (1.22, 26.72), (1.2, 26.25), (1.02, 26.02), (0.84, 26.25))]))]
    out += [("ochre", v.s8.box_poly(CX - 0.62, 26.9, CX - 0.47, 27.95)), ("ochre", v.s8.box_poly(CX + 0.47, 26.9, CX + 0.62, 27.95)),      # throne
            ("wine", P([(CX - 0.3, 27.92), (CX + 0.3, 27.92), (CX + 0.62, 27.45), (CX + 0.72, 26.4), (CX + 1.0, 25.62), (CX - 1.0, 25.62), (CX - 0.72, 26.4), (CX - 0.62, 27.45)])),
            ("purple", P([(CX - 0.18, 27.7), (CX + 0.2, 27.7), (CX + 0.42, 27.2), (CX + 0.62, 26.3), (CX + 0.5, 25.7), (CX - 0.62, 25.75), (CX - 0.52, 26.6), (CX - 0.4, 27.2)])),
            ("white", P([(CX - 0.78, 25.95), (CX - 0.3, 26.12), (CX + 0.35, 26.0), (CX + 0.85, 26.25), (CX + 1.05, 25.62), (CX + 0.4, 25.5), (CX - 0.4, 25.48), (CX - 0.95, 25.62)])),
            ("gold2", ell(CX, 28.12, 0.74, 0.74, 10)), ("purple", ell(CX, 28.07, 0.42, 0.58, 8)), ("ochre", ell(CX, 28.12, 0.22, 0.3, 6)),
            ("ochre", ell(CX - 0.28, 25.3, 0.3, 0.42, 6)), ("ochre", ell(CX + 0.3, 25.3, 0.3, 0.42, 6))]
    left = [("orange", [(-4.5, 28.3), (-3.95, 28.65), (-3.55, 28.2), (-3.75, 27.6), (-3.95, 26.9), (-4.4, 26.6)]), ("blue", [(-4.2, 28.0), (-3.9, 28.2), (-3.8, 27.9), (-4.1, 27.7)]),
            ("brown", [(-3.62, 28.2), (-3.52, 28.2), (-3.3, 26.2), (-3.4, 26.2)]), ("red", [(-3.45, 27.45), (-3.1, 27.55), (-2.55, 27.7), (-2.5, 27.55), (-2.95, 27.25), (-2.95, 26.6), (-3.4, 26.5), (-3.7, 26.9)]),
            ("white", [(-3.35, 26.75), (-2.9, 26.95), (-2.35, 27.0), (-2.05, 26.7), (-2.2, 26.4), (-2.45, 26.45), (-2.5, 25.9), (-3.2, 25.75), (-3.5, 26.2)]), ("ochre", ell(-3.22, 27.65, 0.24, 0.3, 6)),
            ("wine", [(-4.5, 26.6), (-3.9, 26.9), (-3.5, 26.3), (-3.4, 25.4), (-3.9, 25.1), (-4.5, 25.3)]), ("moss", [(-4.5, 26.1), (-4.1, 26.2), (-3.9, 25.6), (-4.1, 25.0), (-4.5, 25.0)]),
            ("brown", [(-3.5, 26.0), (-3.0, 26.1), (-2.6, 25.8), (-2.5, 25.35), (-3.6, 25.2)]), ("ochre", ell(-3.95, 26.55, 0.26, 0.3, 6)), ("ochre", ell(-3.05, 26.05, 0.26, 0.28, 6)),
            ("brown", [(-2.3, 26.75), (-1.95, 27.35), (-1.8, 26.95), (-1.6, 27.3), (-1.45, 26.7), (-1.2, 26.5), (-1.3, 26.0), (-2.2, 26.1)]), ("red", [(-2.0, 26.6), (-1.75, 26.8), (-1.5, 26.5), (-1.6, 26.0), (-2.0, 26.0)]),
            ("moss", [(-2.6, 26.4), (-2.4, 26.7), (-2.2, 26.5), (-2.2, 26.0), (-2.6, 25.9)])]
    right = [("flag", [(3.7, 28.6), (4.5, 27.6), (4.5, 26.9), (3.7, 27.9)]), ("white", [(3.85, 28.55), (4.5, 28.1), (4.5, 27.55), (3.95, 28.2)]), ("red", [(4.0, 28.65), (4.5, 28.6), (4.5, 28.05), (4.1, 28.4)]),
             ("brown", [(3.72, 28.6), (3.82, 28.6), (3.45, 25.9), (3.35, 25.9)]), ("white", [(2.55, 27.3), (3.0, 27.0), (3.0, 26.5), (2.6, 26.7)]), ("ochre", [(1.75, 26.9), (2.05, 27.05), (2.7, 26.7), (2.6, 26.2), (1.9, 26.2)]),
             ("brown", [(1.3, 26.6), (1.6, 27.15), (1.8, 26.8), (1.95, 26.3), (1.8, 25.95), (1.3, 26.0)]), ("purple", [(2.6, 26.5), (3.2, 26.7), (3.4, 26.2), (3.2, 25.8), (2.6, 25.9)]),
             ("white", [(3.3, 26.4), (3.75, 26.7), (4.15, 26.3), (4.1, 25.5), (3.5, 25.3), (3.2, 25.6)]), ("ochre", [(3.9, 26.6), (4.3, 26.5), (4.5, 25.9), (4.5, 25.0), (3.9, 25.0)]), ("ochre", ell(3.72, 26.8, 0.26, 0.3, 6)),
             ("ochre", ell(4.05, 26.8, 0.26, 0.3, 6)), ("blue", [(4.25, 27.0), (4.5, 27.0), (4.5, 25.9), (4.3, 26.3)]), ("brown", [(2.5, 25.9), (3.3, 25.8), (3.5, 25.2), (2.6, 25.2)]), ("ochre", ell(2.9, 26.7, 0.24, 0.28, 6)),
             ("red", [(4.2, 26.7), (4.35, 27.3), (4.45, 26.8)])]
    return out + [(m, p if isinstance(p, shapely.Geometry) else P(p)) for m, p in left + right]


def mosaic(k):
    inner = GABLE.buffer(-0.7, join_style="mitre")
    low = garland_line()
    area = inner.intersection(Polygon([*low, (SIDE + 0.02, 24.7), (SIDE + 0.02, 31), (-SIDE - 0.02, 31), (-SIDE - 0.02, 24.7)]))
    with k.use("gold"):
        v.plane(k, area, -0.02)
    if k.lod == 2:
        with k.use("purple"):
            v.plane(k, s8.box_poly(-0.8, 25.7, 0.8, 27.8), -0.05)
        return
    rays = 26 if not k.lod else 12
    with k.use("gold2"):                                            # rays
        for i in range(0, rays, 2):
            a, b = math.pi * 2 * (i + 0.15) / rays, math.pi * 2 * (i + 0.95) / rays
            w = Polygon([(CX, CZ), (CX + 9 * math.cos(a), CZ + 9 * math.sin(a)), (CX + 9 * math.cos(b), CZ + 9 * math.sin(b))]).intersection(area)
            v.plane(k, w, -0.035)
    for i, (mat, p) in enumerate(figures()):
        if k.lod and p.area < 0.35:
            continue
        with k.use(mat):
            v.plane(k, p.intersection(area), -0.045 - 0.0025 * i)
    # blue ground between the arches and the garland, frame of the mosaic
    with k.use("blue"):
        v.plane(k, Polygon([(-SIDE, 22.0), (SIDE, 22.0), (SIDE, 24.7), *[(x, z + 0.05) for x, z in low[::-1]], (-SIDE, 24.7)]).buffer(0).difference(arches(0.0)), -0.01)
    with k.use("bronze"), k.nocollide():
        side = [(-SIDE + 0.22, 28.55), (-SIDE + 0.22, 27.0), (-SIDE + 0.22, 25.2)]
        path = side + low + [(-x, z) for x, z in side[::-1]]
        k.tube([(x, -0.14, z) for x, z in path], 0.15 if not k.lod else 0.13, 6 if not k.lod else 4)
        if not k.lod:
            for s in (-1, 1):
                k.sphere(0.2, s * (SIDE - 0.22), -0.16, 28.7, n=7)
            for x in BAYS:                                          # garlands beside the roundels
                for s in (-1, 1):
                    k.tube([(x + s * 0.34, -0.15, 25.2), (x + s * 0.42, -0.16, 24.85), (x + s * 0.3, -0.14, 24.45)], [0.1, 0.13, 0.03], 5)
    with k.use("face"):
        for x in BAYS:
            with k.at(x, -0.24, 25.42, pitch=90):
                k.cylinder(0.27, 0.12, n=10 if not k.lod else 6)


def arches(d):
    return shapely.union_all([v.arch(x, 20.7, 2 * BW - 0.1 + 2 * d, SPRING + ARCH + d - 20.7, n=10)[0] for x in BAYS])


def head(k, x, z):
    """Winged head with snakes for hair below a dark window with a frame like a cloud."""
    ox = [(-1.28, 0.32), (-1.05, 0.1), (-0.6, 0.12), (0, 0.3), (0.6, 0.12), (1.05, 0.1), (1.28, 0.32), (1.12, 0.75), (0.86, 0.98), (0.62, 1.3), (0.2, 1.42), (-0.2, 1.42), (-0.62, 1.3), (-0.86, 0.98), (-1.12, 0.75)]
    hole = v.rounded(0, 0.72, 1.62, 0.92, 12)
    ring = Polygon(ox).difference(hole)
    with k.at(x, 0, z):
        with k.use("bronze"):
            s8.relief(k, ring, 0.32, -0.12)
        with k.use("glass"):
            v.plane(k, hole, -0.17, (0, 0), 0.4)
        if k.lod:
            with k.use("face"):
                s8.relief(k, [(-1.0, 0.18), (-0.35, -0.15), (-0.3, -0.62), (0.3, -0.62), (0.35, -0.15), (1.0, 0.18), (0.5, 0.42), (-0.5, 0.42)], 0.4)
            return
        with k.use("frame"):
            for a in (-0.5, -0.17, 0.17, 0.5):
                k.beam((a, -0.2, 0.45), (a * 1.35, -0.2, 1.1), 0.04, caps=False)
        with k.use("face"), k.nocollide():
            with k.at(0, -0.42, 0.0):
                k.lathe([(0.0, -0.34), (0.16, -0.26), (0.24, -0.05), (0.26, 0.12), (0.2, 0.3), (0.0, 0.36)], 8, crease=70)          # face
                k.box(0.07, 0.12, 0.17, 0, -0.27, -0.06)            # nose
                k.lathe([(0, 0.2), (0.32, 0.16), (0.36, 0.26), (0.26, 0.44), (0, 0.52)], 8, crease=60)                                        # winged cap
            for s in (-1, 1):
                s8.relief(k, [(s * a, b) for a, b in ((0.22, 0.26), (0.5, 0.32), (1.12, 0.2), (1.06, 0.02), (0.92, 0.0), (0.86, -0.14), (0.7, -0.14), (0.6, -0.26), (0.32, -0.16))][::-s], 0.4)      # wings
                k.tube([(s * 0.26, -0.45, -0.1), (s * 0.34, -0.42, -0.4), (s * 0.3, -0.38, -0.66), (s * 0.44, -0.32, -0.82)], [0.09, 0.11, 0.1, 0.03], 5)                                          # hair


def gable(k):
    """Stone frame of the gable with its wave and two scrolled consoles."""
    line = both(OUTER)
    inner = GABLE.buffer(-0.7, join_style="mitre")
    ring = GABLE.difference(inner).intersection(s8.box_poly(-9, 24.9, 9, 40)).difference(s8.box_poly(-SIDE, 0, SIDE, 26.5))
    with k.use("coping"):
        s8.relief(k, ring, 0.3)
        outer = np.array(line)
        for p, q in zip(outer[:-1], outer[1:]):                     # top of the wall, 0.55 m thick, and its back
            y = -0.4 if not k.lod else -0.3
            k.face([(p[0], y, p[1]), (p[0], 0.5, p[1]), (q[0], 0.5, q[1]), (q[0], y, q[1])])
            if k.lod == 0:
                k.face([(p[0], -0.4, p[1] - 0.16), (p[0], -0.4, p[1]), (q[0], -0.4, q[1]), (q[0], -0.4, q[1] - 0.16)])
                k.face([(p[0], -0.3, p[1] - 0.24), (p[0], -0.4, p[1] - 0.16), (q[0], -0.4, q[1] - 0.16), (q[0], -0.3, q[1] - 0.24)])
        with k.at(0, 0.5):
            v.plane(k, GABLE.intersection(s8.box_poly(-9, ROOF - 0.5, 9, 40)), 0.0, back=True)
        for s in (-1, 1):                                           # ends of the wall
            x = s * HALF
            p, q = ((x, 0), (x, 0.5)) if s > 0 else ((x, 0.5), (x, 0))
            k.face([(*p, 20.0), (*q, 20.0), (*q, 29.9), (*p, 29.9)])
            if k.lod < 2:
                with k.use("face"):
                    k.box(0.24, 0.34, 0.95, s * 3.42, -0.42, 27.6, bottom=True); k.box(0.42, 0.4, 0.3, s * 3.42, -0.45, 28.55, bottom=True)
                with k.use("bronze"):
                    s8.relief(k, shapely.affinity.translate(v.rounded(0, 0, 1.15, 0.62, 10).difference(v.rounded(0, -0.08, 0.78, 0.36, 8)), s * 3.42, 29.32), 0.18, -0.1)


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
            for x in BAYS:                                          # raised arches
                s8.relief(k, arch_ring(x, BW - 0.05, 0.24), 0.26)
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
            with k.use("gilt"):
                y = 0.15
                door = v.arch(x, 20.72, 1.05, 2.72, n=8)[0]
                v.plane(k, door.buffer(0.1, join_style="mitre").difference(door).intersection(o), y)
                v.plane(k, o.difference(o.buffer(-0.1)), y - 0.01)
                for a in (-1, 1):
                    k.box(0.68, 0.05, 0.06, x + a * 0.92, y, 21.9, bottom=True)
                    for t in (28, 62):
                        q = math.radians(90 + a * t)
                        c = 22.85
                        k.beam((x + 0.66 * math.cos(q), y, c + 0.62 * math.sin(q)), (x + 1.28 * math.cos(q), y, c + 1.24 * math.sin(q)), 0.05, caps=False)
            with k.use("gilt"):
                arc = [(x + 0.92 * math.cos(math.radians(t)), z) for t, z in [(q, 22.85 + 0.92 * math.sin(math.radians(q))) for q in range(0, 181, 30)]]
                for p, q in zip(arc[:-1], arc[1:]):
                    k.beam((p[0], 0.15, p[1]), (q[0], 0.15, q[1]), 0.045, caps=False)
        path = [(x - BW - 0.06, 0.0), (x - BW, -0.42), (x - 0.75, -0.66), (x + 0.75, -0.66), (x + BW, -0.42), (x + BW + 0.06, 0.0)]
        with k.use("iron"):
            k.flat(path, 20.78); k.flat(path, 20.66 if not k.lod else 20.77, up=False)
            k.sweep([(0, 0), (0.02, 0), (0.02, 0.12), (0, 0.12)], path, z=20.66, caps=False)
        v.rail(k, path, 1.05, 20.78, "bars", "iron")
        if not k.lod:
            with k.use("bronze"), k.nocollide():
                k.tube([(x - 0.72, -0.7, 21.65), (x - 0.4, -0.72, 21.42), (x, -0.73, 21.32), (x + 0.4, -0.72, 21.42), (x + 0.72, -0.7, 21.65)], 0.06, 5)
    with k.use("bronze"):
        for x in (-1.725, 1.725, -SIDE + 0.16, SIDE - 0.16):         # capitals like masks
            w = 0.38 if abs(x) < 3 else 0.13
            s8.relief(k, [(x - w * 1.15, 22.75), (x - w * 0.9, 22.2), (x, 22.02), (x + w * 0.9, 22.2), (x + w * 1.15, 22.75), (x + w * 0.6, 22.62), (x - w * 0.6, 22.62)], 0.42)
    if not k.lod:
        with k.use("ochre"):
            for x in (-1.725, 1.725):
                s8.relief(k, [(x - 0.26, 24.25), (x, 23.55), (x + 0.26, 24.25), (x + 0.1, 24.5), (x - 0.1, 24.5)], 0.06, -0.02)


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
    with k.use("frame"):
        s8.strip(k, 2 * HALF, 0, SHOP + 0.6, 0.42, 0.62)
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
        for mat, x0, z0, x1, z1, y in (("dark", -HALF, SHOP, HALF, 25.5, 0.02), ("stone", -HALF, BAND, -SIDE, 29.9, -0.02), ("stone", SIDE, BAND, HALF, 29.9, -0.02),
                                       ("black", -HALF, FIRST, HALF, BAND, -0.03), ("black", -HALF, SHOP, HALF, SILL, -0.03)):
            with k.use(mat):
                v.plane(k, s8.box_poly(x0, z0, x1, z1), y)
    lower(k); upper(k); mosaic(k); gable(k)
    if k.lod < 2:
        for x in (-1.725, 1.725):
            head(k, x, 24.6 + 0.35)
    body(k, np.asarray(plan.exterior.coords)[:-1])
    k.flood(0, -7, 9, power=60, aim=(0, 0, 26))


if __name__ == "__main__":
    v.main("torok_bank_house", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Török-bankház", "name_en": "Turkish Bank House", "year": 1906, "architect": "Henrik Böhm, Ármin Hegedűs"})
