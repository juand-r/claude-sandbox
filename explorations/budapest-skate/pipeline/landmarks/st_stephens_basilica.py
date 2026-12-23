"""St Stephen's Basilica, with its raised terrace, stairs, parapets and lamps.

Dimensions
- Outline: OpenStreetMap w313947864 (59 m x 89 m); terrace, retaining walls, steps (6 risers below) and lamps: OpenStreetMap barrier/steps/street_lamp objects.
- 96 m to the top of the cross on the dome (Wikipedia). Everything else is measured: cameras of the photographs 01, 02 and 05 were fitted to the outline, and photograph 03 (long
  lens from Castle Hill) was scaled with the distance of the two towers. The photographs agree within 0.5 m: tower crosses 77.8 m (OpenStreetMap says 79), main cornice 28.7 to 30.2 m,
  gable 35.2 m, floor of the porch 3.6 m, drum 38 to 52.6 m with a radius of 12.3 m, dome radius 11.45 m.
- Guessed: the depth of the porch, the coffers, the roof over the ambulatory, everything that is hidden by trees in the photographs (windows of the tower sides).

Frame: the west front looks towards -y; x grows towards the south. z = 0 is the square, the terrace lies 1.0 m higher.

run: python landmarks/st_stephens_basilica.py [preview out.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, export, rect, round_  # noqa: E402
from kit.kit import preview  # noqa: E402
import shared_6 as p6  # noqa: E402

E, N, FRONT = 1041.50, 323.87, 261.5
TERRACE = 1.0                                                      # 6 risers above the square
PORCH = 3.6                                                        # 16 more risers
PLINTH = 4.5                                                       # top of the white base moulding
CORNICE = (28.7, 30.2)
AISLE = (17.2, 18.9)                                               # cornice of the low parts
CY = -4.34                                                         # middle of the dome
TOWER = (24.15, -37.1)
APSE = (0.0, 22.4)
# outline of the terrace (right half, from the lamp at the front stairs to the ramp at the back), OpenStreetMap w1582106029 and w1582106027
WALL_R = [(18.7, -59.0), (29.7, -59.0), (29.7, -56.3), (32.1, -56.0), (34.2, -55.2), (36.1, -53.9), (37.5, -51.9), (38.2, -49.7), (38.3, -47.2), (41.3, -47.2), (41.3, -27.4), (38.6, -27.4), (38.7, -8.5)]
WALL_R2 = [(38.7, -0.7), (38.7, 19.3), (40.9, 19.3), (42.0, 22.5), (44.4, 26.2), (45.9, 27.9)]


def materials(k):
    k.material("wall", "#d9cfb8", pattern="ashlar", size=(1.3, 0.56), line=0.012, vary=0.1, color2="#a09478")
    k.material("trim", "#d6ccb6", vary=0.09)
    k.material("trimdark", "#bcb19a", vary=0.12)
    k.material("fluted", "#d8ceb8", pattern="corrugated", size=(0.235, 1.0), strength=0.9, vary=0.08)
    k.material("dentil", "#c0b49c", pattern="corrugated", size=(0.3, 1.0), strength=1.5, vary=0.05)
    k.material("plinth", "#c9ab97", pattern="ashlar", size=(1.5, 0.8), line=0.014, vary=0.13, color2="#9a7d6c")
    k.material("base", "#a9a694", pattern="ashlar", size=(1.6, 0.6), line=0.014, vary=0.12)
    k.material("white", "#dcd6c8", vary=0.1)
    k.material("shaft", "#b9b09b", rough=0.6, vary=0.07)
    k.material("glass", "#23292e", rough=0.12, kind="window", pattern="panes", size=(0.45, 0.6), color2="#4a4a46", line=0.05, lit=0.75)
    k.material("copper", "#535a52", rough=0.55, pattern="seams", size=(0.75, 1.0), line=0.03, vary=0.16)
    k.material("rib", "#7a877b", rough=0.6, vary=0.2)
    k.material("darkmetal", "#3d4644", rough=0.5, vary=0.15)
    k.material("roof", "#474a49", rough=0.6, pattern="seams", size=(0.6, 1.0), line=0.035, vary=0.13)
    k.material("gold", "#c4932f", rough=0.32, metal=1.0, vary=0.08)
    k.material("iron", "#1d2023", rough=0.5, vary=0.05)
    k.material("ironfar", "#1d2023", rough=0.5, pattern="lattice", size=(0.16, 0.7), line=0.045)
    k.material("door", "#5a4630", rough=0.45, metal=0.3, pattern="planks", size=(0.5, 1.0), line=0.02, vary=0.1)
    k.material("louver", "#4a3022", rough=0.8, pattern="planks", size=(6.0, 0.16), line=0.03, vary=0.1)
    k.material("redstone", "#c4a38e", rough=0.4, vary=0.12)
    k.material("mosaic", "#6a5330", rough=0.4, metal=0.2, vary=0.45)
    k.material("clock", "#17181a", rough=0.4)
    k.material("steps", "#8f918a", rough=0.8, pattern="ashlar", size=(1.9, 0.163), line=0.022, vary=0.12, color2="#5c5e57")
    k.material("floor", "#a5a093", rough=0.8, pattern="paving", size=(0.8, 0.8), line=0.012, vary=0.1)
    k.material("green", "#4c5a34", rough=1.0, vary=0.35)
    k.material("lampglass", "#ffe2b0", rough=0.3, kind="light", lit=1.0)
    k.material("terracotta", "#a8705a", vary=0.12)
    k.material("balusters", "#d5cebf", vary=0.08, **p6.BALUSTERS)
    k.material("lace", "#d8d2c4", pattern="lattice", size=(0.26, 0.26), line=0.085, vary=0.08)


# ---- the towers -----------------------------------------------------------------------------------------------------------------------------
def tower(k):
    """Upper part of a tower, from the main cornice (30.2 m) to the cross (77.8 m); origin in its axis."""
    a, b, z0 = 4.3, 3.5, CORNICE[1]
    if k.lod == 2:                                                 # the cornices are left out at this level: plain slabs close the gaps
        with k.use("trimdark"):
            k.box(2 * a + 1.8, 2 * a + 1.8, 1.35, 0, 0, 45.7, bottom=True); k.box(2 * b + 1.2, 2 * b + 1.2, 1.2, 0, 0, 55.9, bottom=True)
        with k.use("darkmetal"):
            k.lathe([(1.15, 67.3), (1.15, 70.6)], 16)
    for q in k.ring(4, 0):
        # lower belfry with louvres, columns and gable; -y looks outwards
        with k.at(0, -a, 0):
            with k.use("wall"):
                k.wall(2 * a, 45.9 - z0, [arched(0, 31.5, 2.3, 6.1, fill="door")], depth=0.55, x=-a, z=z0, door="louver")
            with k.use("trim"):
                k.box(2 * a + 0.5, 0.4, 1.2, 0, -0.2, z0)
                for s in (-1, 1):
                    k.box(1.0, 0.95, 1.35, s * 1.85, -0.48, z0)
                    p6.col(k, 6.3, 0.36, s * 1.85, -0.55, 31.5)
                k.box(5.0, 1.15, 0.75, 0, -0.55, 37.85, bottom=True)
                with k.use("trimdark"):
                    k.sweep([(0, 0), (0.12, 0.1), (0.45, 0.35), (0.5, 0.6), (0, 0.68)], [(-a, 0), (a, 0)], z=38.7)
                with k.at(y=-0.35):
                    p6.small_gable(k, 6.0, 1.25, 1.15, 38.62, 0.32, "trimdark")
            with k.use("white"):
                p6.rail(k, [(-1.35, -0.75), (1.35, -0.75)], 1.15, z0 + 0.1, step=0.38, posts=False)
            if not k.lod:
                with k.at(0, -0.02, 0), k.use("trim"):
                    p6.raised(k, arched(0, 31.5, 2.9, 6.4)[0].difference(arched(0, 31.4, 2.3, 6.2)[0]), 0.12)
            # clock
            with k.use("trim"):
                k.box(3.3, 0.16, 3.3, 0, -0.08, 41.35, bottom=True)
            with k.at(0, -0.17, 43.0, pitch=90):
                with k.use("white"):
                    k.lathe([(1.5, 0), (1.45, 0.1), (1.16, 0.03)], 16)
                with k.use("clock"):
                    k.lathe([(1.2, 0.02), (0.0, 0.021)], 16)
            if not k.lod:
                with k.at(0, -0.21, 43.0), k.use("gold"):
                    for h in range(12):
                        t = math.radians(30 * h)
                        c, s = math.cos(t), math.sin(t)
                        k.face([(0.72 * s - 0.05 * c, 0, 0.72 * c + 0.05 * s), (0.72 * s + 0.05 * c, 0, 0.72 * c - 0.05 * s), (1.06 * s + 0.07 * c, 0, 1.06 * c - 0.07 * s), (1.06 * s - 0.07 * c, 0, 1.06 * c + 0.07 * s)][::-1])
                    k.face([(-0.05, -0.02, 0), (0.0, -0.02, -0.08), (0.62, -0.02, 0.56), (0.55, -0.02, 0.62)]); k.face([(-0.03, -0.03, -0.1), (0.05, -0.03, -0.1), (-0.32, -0.03, 0.96), (-0.38, -0.03, 0.94)])
                    for sx in (-1, 1):
                        for sz in (-1, 1):
                            with k.use("clock"), k.at(sx * 1.32, 0.03, sz * 1.32, pitch=90):
                                k.lathe([(0.24, 0), (0, 0.001)], 10)
        # upper belfry: open arches, one sees the sky through them
        with k.at(0, -b, 0):
            with k.use("wall"):
                k.wall(2 * b, 56.0 - 47.0, [arched(0, 49.1, 2.3, 6.0, fill="open", n=k.seg(10, 5))], depth=0.7, x=-b, z=47.0)
                if k.lod < 2:
                    p6.back_of(k, 2 * b - 1.4, 56.0 - 49.0, [arched(0, 49.1, 2.3, 6.0, fill="open", n=k.seg(10, 5))], 49.0, 0.7)
            with k.use("trim"):
                for s in (-1, 1):
                    k.box(0.95, 1.05, 2.0, s * 1.8, -0.5, 47.0)
                    p6.col(k, 6.2, 0.34, s * 1.8, -0.58, 49.0, leafy=True)
                k.box(4.7, 1.1, 0.8, 0, -0.5, 55.15, bottom=True)
                with k.use("trimdark"):
                    k.sweep([(0, 0), (0.12, 0.05), (0.14, 0.3), (0.5, 0.38), (0.55, 0.85), (0, 0.95)], [(-b, 0), (b, 0)], z=56.0)
                    with k.at(y=-0.4):
                        p6.small_gable(k, 5.6, 1.2, 1.0, 56.1, 0.42, back=True)
            with k.use("terracotta"):
                p6.rail(k, [(-1.35, -0.7), (1.35, -0.7)], 1.3, 47.8, step=0.38, posts=False)
            with k.use("trim"):
                k.box(2 * b + 1.0, 0.55, 0.8, 0, -0.27, 47.0)
        with k.at(-3.75, -3.75):                                   # corner of this side: pedestal with obelisk below, vases above
            with k.use("trim"):
                k.box(1.1, 1.1, 1.3, -0.55, -0.55, z0); k.box(1.1, 1.1, 1.6, -0.0, -0.0, 47.0)
            with k.use("white"):
                p6.obelisk(k, 5.0, 0.85, -0.55, -0.55, z0 + 1.3)
                p6.urn(k, 3.0, 0, 0, 48.6)
                k.box(0.95, 0.95, 0.7, 0.75, 0.75, 56.9)
                p6.urn(k, 2.7, 0.75, 0.75, 57.6)
    sq = [(-a, -a), (a, -a), (a, a), (-a, a)]
    with k.use("trimdark"):
        p6.big_cornice(k, sq, 45.7, 1.3, 1.05, 1.3, closed=True, w=0.36)
        k.flat(shapely.box(-a - 1, -a - 1, a + 1, a + 1), 47.0)
        k.prism(shapely.box(-b, -b, b, b).buffer(0.4, join_style="mitre"), 56.8, 57.0); k.flat(shapely.box(-b, -b, b, b).buffer(0.4, join_style="mitre"), 56.8, up=False)
        k.flat(shapely.box(-b, -b, b, b), 49.0); k.flat(shapely.box(-b, -b, b, b), 55.9, up=False)
        k.flat(shapely.box(-5.5, -5.5, 5.5, 5.5), z0 + 0.02)
    with k.use("trim"):                                            # drum with round windows
        k.lathe([(3.3, 57.0), (3.3, 57.5), (3.12, 57.6), (3.12, 61.6)], 24)
        with k.use("trimdark"):
            k.lathe([(3.12, 61.4), (3.25, 61.6), (3.25, 61.9), (3.62, 62.05), (3.66, 62.45), (3.45, 62.6), (3.3, 62.9), (3.2, 62.9)], 24)
        if not k.lod:
            for q in k.ring(8, 3.13, 22.5):
                with k.at(0, 0, 60.0, pitch=90):
                    k.lathe([(0.46, 0), (0.3, 0.08)], 8)
                    with k.use("clock"):
                        k.lathe([(0.32, 0.04), (0, 0.041)], 8)
    with k.use("copper"):
        t = np.linspace(0, math.acos(1.45 / 3.2), k.seg(6, 3) + 1)
        k.lathe([(3.2 * math.cos(q), 62.85 + 4.7 * math.sin(q)) for q in t], 24, crease=80)
    with k.use("gold"):
        k.lathe([(1.5, 66.9), (1.78, 67.05), (1.8, 67.3), (1.5, 67.5)], 20)
        for q in k.ring(4, 2.75, 0):                               # gilded dormers
            with k.at(0, 0, 64.6):
                if k.lod < 2:
                    k.box(0.75, 0.6, 0.9, 0, 0.0, 0); k.sphere(0.2, 0, -0.1, 1.2, 6)
                    with k.use("clock"):
                        k.box(0.42, 0.1, 0.45, 0, -0.3, 0.2)
    with k.use("darkmetal"):
        k.lathe([(1.45, 67.4), (1.35, 67.9), (1.2, 68.0), (0, 68.0)], 16)
        for q in k.ring(8, 1.02, 22.5):
            k.box(0.24, 0.24, 2.6, 0, 0, 68.0, top=False)
        k.lathe([(0.55, 68.0), (0.55, 70.6)], 6)
        k.lathe([(0, 70.3), (1.0, 70.3), (1.2, 70.55), (1.2, 71.0), (1.5, 71.1), (1.52, 71.4), (1.15, 71.6), (1.0, 72.2), (0.62, 72.9), (0.34, 73.3), (0.3, 73.8), (0.22, 74.0)], 16, crease=50)
    cross(k, 73.9, 77.8, 0.42)


def cross(k, z0, z1, r):
    """Gilded vase, stem and cross on a dome."""
    h = z1 - z0
    with k.use("gold"):
        k.lathe([(0.5 * r, z0), (r, z0 + 0.1 * h), (0.9 * r, z0 + 0.17 * h), (0.35 * r, z0 + 0.26 * h), (0.3 * r, z0 + 0.45 * h), (0.55 * r, z0 + 0.5 * h), (0.3 * r, z0 + 0.55 * h), (0.16 * r, z0 + 0.62 * h)], 10, crease=60)
        k.box(0.3 * r, 0.3 * r, 0.38 * h, 0, 0, z0 + 0.62 * h); k.box(1.9 * r, 0.3 * r, 0.3 * r, 0, 0, z0 + 0.82 * h, bottom=True)


# ---- the dome -------------------------------------------------------------------------------------------------------------------------------
def dome(k):
    """Everything above the crossing; origin in the axis."""
    a, c = 13.0, 5.6                                               # square block with cut corners, on which the drum stands
    block = shapely.Polygon([(a - c, -a), (a, -a + c), (a, a - c), (a - c, a), (c - a, a), (-a, a - c), (-a, c - a), (c - a, -a)])
    ring = list(np.asarray(shapely.geometry.polygon.orient(block).exterior.coords))[:-1]
    with k.use("wall"):
        k.prism(block, 29.0, 37.0, top=False)
        k.flat(block.buffer(0.8, join_style="mitre"), 37.72)
    with k.use("trimdark"), p6.kept(k):
        k.sweep([(0, 0), (0.15, 0.1), (0.2, 0.35), (0.65, 0.45), (0.7, 0.75), (0, 0.85)], ring, True, 36.9)
    with k.use("trim"):
        k.sweep([(0.0, 0), (0.25, 0), (0.25, 0.35), (0, 0.45)], ring, True, 34.6)
    bays, w0 = 16, 22.5
    R, face = 12.35, 15.0
    chord = 2 * R * math.tan(math.radians(w0 / 2))
    for i in range(bays):
        ang = -90 + w0 * i                                         # bay 0 looks towards the front
        ear = i % 4 == 2
        with k.at(0, 0, 0, yaw=ang + 90), k.at(0, -R, 0):
            if not ear:
                op = arched(0, 41.6, 2.8, 6.3, n=k.seg(9, 4))
                with k.use("wall"):
                    k.wall(chord, 50.3 - 41.2, [op], depth=0.45, x=-chord / 2, z=41.2)
                with k.use("trim"):
                    if not k.lod:
                        p6.raised(k, arched(0, 41.6, 3.5, 6.65)[0].difference(arched(0, 41.5, 2.8, 6.4)[0]), 0.14)
                        for s in (-1, 1):
                            k.box(0.5, 0.22, 0.24, s * 1.62, -0.11, 46.3, bottom=True)
                        k.box(0.34, 0.3, 0.7, 0, -0.15, 47.75, bottom=True)
                        k.box(2.4, 0.14, 1.5, 0, -0.67, 39.2)
                        p6.raised(k, shapely.box(-1.5, 49.0, 1.5, 49.75).difference(shapely.box(-1.2, 49.4, 1.2, 49.8)), 0.2)
            else:
                d = face - R
                with k.at(0, -d, 0):
                    op = arched(0, 41.7, 3.0, 6.4, fill="open", n=k.seg(9, 4))
                    with k.use("wall"):
                        k.wall(6.3, 50.3 - 41.2, [op] if k.lod < 2 else [], depth=0.3, x=-3.15, z=41.2)
                        for s in k.mirrored("x"):
                            k.face([(3.15, 0, 41.2), (3.15, d + 1.2, 41.2), (3.15, d + 1.2, 50.3), (3.15, 0, 50.3)])
                        if k.lod < 2:
                            p6.concave(k, 0, 41.7, 3.0, 6.4, 10, 0.3)
                    with k.use("trim"):
                        for s in (-1, 1):
                            k.box(1.45, 1.0, 3.5, s * 2.45, -0.5, 37.7)
                            p6.col(k, 9.0, 0.52, s * 2.45, -0.55, 41.2, 10, True)
                        k.box(2.9, 0.4, 3.3, 0, -0.2, 37.7)
                    if k.lod < 2:
                        with k.use("white"):
                            k.box(1.7, 1.3, 1.0, 0, 0.2, 41.7)
                            k.statue(3.6, "seated", 0, 0.45, 42.75, tris=260)
    # pilasters between the windows
    with k.use("trim"):
        for i in range(bays):
            near = i % 4 in (1, 2)                                 # beside the projecting bays there are half pilasters only
            for q in k.ring(1, R + 0.1, -90 + w0 * (i + 0.5)):
                with k.at(-0.45 if i % 4 == 1 else 0.45 if near else 0, 0, 0) if near else k.at():
                    k.box(1.0 if near else 1.35, 0.75, 8.0, 0, 0, 41.2, top=False)
                    if k.lod < 2:
                        with k.at(0, 0.0, 49.1):
                            p6.flat_capital(k, 1.0 if near else 1.3, 0.38, 1.15, 2)
                        k.box(1.6, 1.15, 3.4, 0, -0.1, 37.7)
    def outline(r, f, h):                                          # ring that follows the projecting bays: radius r, front at f, half width h
        pts = []
        for q in range(4):
            m = -45 + 90 * q
            u, v = np.array([math.cos(math.radians(m)), math.sin(math.radians(m))]), np.array([-math.sin(math.radians(m)), math.cos(math.radians(m))])
            half = math.degrees(math.asin(h / r))
            pts += [tuple(u * r * math.cos(math.radians(half)) - v * h), tuple(u * f - v * h), tuple(u * f + v * h), tuple(u * r * math.cos(math.radians(half)) + v * h)]
            pts += p6.arc(0, 0, r, m + half, m + 90 - half, (7.5, 11.25, 23)[k.lod])[1:-1]
        return pts
    o1, o2 = outline(R + 0.55, face + 0.5, 3.25), outline(R + 0.35, face + 0.35, 3.1)
    if k.lod == 2:
        with k.use("trimdark"):
            k.prism(outline(R + 1.1, face + 1.0, 3.8), 51.2, 52.6, bottom=True); k.prism(o2, 50.1, 51.3, top=False); k.prism(o1, 40.6, 41.3, bottom=True)
    with k.use("trim"):
        k.prism(outline(R + 0.45, face + 0.1, 3.1), 37.7, 41.2, top=False)
        k.sweep([(0, 0), (0.25, 0), (0.25, 0.3), (0.05, 0.45)], outline(R + 0.45, face + 0.4, 3.2), True, 37.7)
        k.sweep([(-0.6, 0), (0.12, 0.05), (0.25, 0.25), (0.25, 0.42), (-0.6, 0.5)], o1, True, 40.8)
        k.sweep([(-0.7, 0), (0.05, 0), (0.05, 0.35), (0.12, 0.35), (0.12, 0.75), (0.05, 0.8), (0.05, 1.3)], o2, True, 50.15)
    with k.use("trimdark"):
        p6.big_cornice(k, o2, 51.35, 1.25, 1.0, 1.9, closed=True, w=0.45)
        k.flat(shapely.Polygon(outline(R + 1.3, face + 1.2, 4.0)).buffer(0).difference(shapely.Point(0, 0).buffer(11.6, 12)), 52.6)
    with k.use("white"):
        p6.rail(k, outline(R + 0.55, face + 0.3, 3.15), 2.2, 52.6, step=0.62, w=0.34, closed=True, post=99, posts=False)
        for i in range(bays):
            for q in k.ring(1, R + 0.55, -90 + w0 * (i + 0.5)):
                k.box(0.75, 0.5, 2.3, 0, 0, 52.6)
    with k.use("darkmetal"):
        for q in k.ring(4, face + 0.2, -45):
            for s in (-1, 1):
                with k.use("white"):
                    k.box(0.75, 0.75, 2.35, s * 2.95, 0, 52.6)
                p6.urn(k, 1.9, s * 2.95, 0, 54.95)
    # attic storey with eight windows
    r = 11.75
    with k.use("wall"):
        k.lathe([(r, 52.6), (r, 58.9)], 40)
    with k.use("trim"):
        k.lathe([(r + 0.2, 52.6), (r + 0.2, 53.6), (r, 53.75)], 40)
        for q in k.ring(8, r - 0.05, -90):
            k.box(2.3, 0.6, 3.9, 0, 0, 55.4)
            if k.lod < 2:
                with k.use("glass"):
                    k.box(1.3, 0.1, 2.1, 0, -0.33, 56.2)
                k.box(1.9, 0.25, 0.25, 0, -0.35, 55.8, bottom=True)
                for s in (-1, 1):
                    p6.bracket(k, 0.3, 0.75, 1.0, s * 1.0, 58.2)
                with k.at(0, 0.6, 0):
                    p6.small_gable(k, 3.3, 0.85, 1.7, 59.2, 0.24, "trimdark", back=True)
    with k.use("trimdark"):
        k.lathe([(r, 58.5), (r + 0.2, 58.6), (r + 0.25, 58.85), (r + 0.75, 58.95), (r + 0.8, 59.15)], 40)
    with k.use("copper"):
        k.lathe([(r + 0.6, 59.1), (r + 0.95, 59.1), (r + 0.95, 59.3), (r + 0.45, 59.7), (r + 0.1, 60.3)], 40, crease=60)
    with k.use("rib"):
        k.lathe([(r + 0.12, 60.25), (r + 0.2, 60.45), (r + 0.1, 60.65), (11.45, 60.7)], 40, crease=60)
    with k.use("copper"):
        H, z1, top = 14.35, 60.6, 5.1
        t = np.linspace(0, math.acos(top / 11.45), k.seg(14, 5) + 1)
        prof = [(11.45 * math.cos(q), z1 + H * math.sin(q)) for q in t]
        k.lathe(prof, 40, crease=80)
    with k.use("rib"):
        P = np.array(prof)
        if k.lod < 2:
            for i in range(8):
                ang = math.radians(22.5 + 45 * i)
                path = np.column_stack([P[:, 0] * math.cos(ang), P[:, 0] * math.sin(ang), P[:, 1]])
                w = 1.25
                side = np.array([-math.sin(ang), math.cos(ang), 0])
                n = np.gradient(P, axis=0)
                n = np.column_stack([n[:, 1], -n[:, 0]]) / np.hypot(*n.T)[:, None]
                off = np.column_stack([n[:, 0] * math.cos(ang), n[:, 0] * math.sin(ang), n[:, 1]])
                for s0, s1, dd in ((-w / 2, -w / 2 + 0.2, 0.3), (w / 2 - 0.2, w / 2, 0.3), (-w / 2 + 0.2, w / 2 - 0.2, 0.12)):
                    for j in range(len(P) - 1):
                        a0, a1 = path[j] + off[j] * dd, path[j + 1] + off[j + 1] * dd
                        k.face([a0 + side * s0, a0 + side * s1, a1 + side * s1, a1 + side * s0])
                        if dd > 0.2:
                            for sg, sd in ((1, s1), (-1, s0)):
                                u = [path[j] + side * sd, path[j + 1] + side * sd, a1 + side * sd, a0 + side * sd]
                                k.face(u if sg > 0 else u[::-1])
    with k.use("darkmetal"):                                       # four dormers with a figure on top
        for q in k.ring(4, 10.2, -90):
            if k.lod < 2:
                k.box(1.7, 1.9, 0.4, 0, -0.1, 63.9); k.box(1.35, 1.7, 2.0, 0, 0, 64.2)
                with k.use("clock"):
                    k.box(0.75, 0.2, 1.3, 0, -0.8, 64.5)
                with k.at(0, 1.0, 0):
                    p6.small_gable(k, 1.9, 0.5, 2.0, 66.2, 0.16)
                k.sphere(0.24, 0, -0.4, 67.2, 6)
    # rings under the lantern, gallery, lantern
    with k.use("darkmetal"):
        k.lathe([(5.2, 73.4), (6.0, 73.0), (6.05, 73.25), (5.3, 73.7), (5.2, 74.0), (4.7, 74.15), (4.6, 74.5), (4.15, 74.7), (4.05, 75.3), (4.3, 75.7), (4.75, 76.0), (4.85, 76.45), (4.6, 76.6), (3.0, 76.62)], 24, crease=40)
        if not k.lod:
            for q in k.ring(16, 4.05, 11.25):
                k.box(0.55, 0.5, 0.9, 0, 0, 74.8, bottom=True)
        p6.rail(k, p6.arc(0, 0, 4.5, 0, 315, 45), 1.45, 76.6, step=0.5, w=0.22, closed=True, post=99, posts=False)
        for q in k.ring(8, 4.5, 0):
            k.box(0.42, 0.42, 1.55, 0, 0, 76.6)
            with k.use("rib"):
                p6.urn(k, 1.35, 0, 0, 78.15, 6)
        k.lathe([(3.05, 76.6), (3.05, 79.3), (2.85, 79.5), (2.85, 79.8)], 8, a0=22.5, a1=382.5, crease=20)
        for q in k.ring(8, 0, 0):                                  # eight open arches
            hw = 2.8 * math.sin(math.radians(22.5))
            with k.at(0, -2.8 * math.cos(math.radians(22.5)), 0):
                k.wall(2 * hw, 84.2 - 79.8, [arched(0, 79.85, 1.15, 3.4, fill="open", n=k.seg(8, 4))], depth=0.35, x=-hw, z=79.8)
                if k.lod < 2:
                    p6.back_of(k, 2 * hw - 0.3, 84.2 - 79.8, [arched(0, 79.85, 1.15, 3.4, fill="open", n=k.seg(8, 4))], 79.8, 0.35)
        for q in k.ring(8, 2.85, 22.5):
            k.box(0.5, 0.5, 0.35, 0, 0, 79.8); k.cylinder(0.2, 3.9, 0, 0, 80.1, 6, top=False); k.box(0.52, 0.52, 0.4, 0, 0, 83.9, bottom=True)
        with k.use("gold"):
            for q in k.ring(8, 2.66, 0):
                k.box(1.1, 0.08, 0.35, 0, 0, 83.7)
        k.lathe([(0, 84.2), (2.7, 84.2), (2.95, 84.3), (2.95, 84.75), (3.35, 84.95), (3.4, 85.3), (3.0, 85.45), (2.6, 85.6)], 8, a0=22.5, a1=382.5, crease=20)
        for q in k.ring(8, 2.95, 22.5):
            k.lathe([(0.16, 85.4), (0.07, 85.7), (0.17, 86.4), (0.07, 86.9), (0.13, 87.2), (0, 87.5)], 6, crease=60)
            with k.use("gold"):
                k.sphere(0.15, 0, 0, 87.6, 6)
        with k.use("copper"):
            k.lathe([(2.6 * math.cos(q), 85.55 + 3.4 * math.sin(q)) for q in np.linspace(0, 1.15, k.seg(6, 3) + 1)], 16, crease=80)
        k.lathe([(1.15, 88.6), (1.2, 88.9), (0.8, 89.3), (0.85, 89.6), (0.5, 90.2), (0.42, 90.8), (0.3, 91.2)], 12, crease=50)
    cross(k, 91.1, 96.0, 0.52)


# ---- walls of the church --------------------------------------------------------------------------------------------------------------------
def plinth(k, path, closed=False):
    """Three layers at the foot of the walls, on the terrace: grey, red, white moulding."""
    with k.use("base"):
        k.sweep([(0.34, TERRACE - 1.6), (0.34, 1.95), (0.26, 2.0)], path, closed)
    with k.use("plinth"):
        k.sweep([(0.26, 2.0), (0.26, 3.55)], path, closed)
    with k.use("white"):
        k.sweep([(0.26, 3.55), (0.36, 3.6), (0.36, 3.9), (0.2, 4.05), (0.24, 4.3), (0.12, 4.42), (0, PLINTH)], path, closed)


def entablature(k, path, closed=False):
    """Architrave, frieze and main cornice of the high parts, 25.4 to 30.2 m."""
    with k.use("trim"):
        k.sweep([(0, 25.4), (0.1, 25.42), (0.1, 25.85), (0.16, 25.88), (0.16, 26.3), (0.3, 26.45), (0.34, 26.75), (0, 26.9)], path, closed)
    with k.use("trimdark"):
        p6.big_cornice(k, path, CORNICE[0] - 0.15, 1.65, 1.2, 1.8, closed, w=0.5)


def low_cornice(k, path, closed=False, blocks=True):
    with k.use("trim"):
        k.sweep([(0, 15.5), (0.08, 15.52), (0.08, 15.95), (0.2, 16.1), (0.22, 16.3), (0, 16.4)], path, closed)
    with k.use("trimdark"):
        if k.lod < 2:
            with k.use("dentil"):
                k.sweep([(0, 17.2), (0.25, 17.25), (0.25, 17.6), (0, 17.6)], path, closed)
        k.sweep([(0, 17.6), (0.3, 17.65), (0.75, 17.9), (0.8, 18.3), (0.95, 18.6), (1.0, 18.8), (0, 18.95)] if not k.lod else [(0, 17.4), (0.9, 18.0), (1.0, 18.8), (0, 18.95)], path, closed)


def right_half(k):
    """Walls of the right half without the middle of the front; drawn twice, mirrored."""
    top = CORNICE[0]
    def wall(p, q, openings, z0=0.6, z1=top, depth=0.35, **kw):
        with k.along(p, q), k.use("wall"):
            k.wall(math.dist(p, q), z1 - z0, openings, depth, z=z0, **kw)
    # base of the tower: front with niche, pair of windows, attic windows
    niche = arched(5.45, 8.6, 1.75, 4.6, fill="open", n=k.seg(9, 4))
    attic = lambda x: [rect(x + s * 0.62, 27.45, 0.7, 0.75) for s in (-1, 1)]
    a, b, c = (18.8, -42.5), (29.5, -42.5), (29.5, -31.67)
    wall(a, b, ([niche] if k.lod < 2 else []) + p6.twin_window(k, 5.45, 20.15, 0.92, 2.75) + attic(5.45))
    with k.along(a, b):
        p6.framed_window(k, 5.45, 8.6, 1.75, 4.6)
        p6.twin_frame(k, 5.45, 20.15, 0.92, 2.75)
        if k.lod < 2:
            with k.use("wall"):
                p6.concave(k, 5.45, 8.6, 1.75, 4.6, 10, 0.35)
            with k.use("white"):
                k.box(1.2, 0.7, 0.75, 5.45, 0.25, 8.6)
                k.statue(3.05, "robe", 5.45, 0.3, 9.35, tris=380)
                if not k.lod:
                    with k.nocollide():
                        k.beam((5.0, -0.18, 9.4), (4.9, -0.2, 12.9), 0.07)
    side = arched(5.4, 8.6, 1.75, 4.6, n=k.seg(9, 4))
    wall(b, c, [side] + p6.twin_window(k, 5.4, 20.15, 0.92, 2.75) + attic(5.4))
    with k.along(b, c):
        p6.framed_window(k, 5.4, 8.6, 1.75, 4.6)
        p6.twin_frame(k, 5.4, 20.15, 0.92, 2.75)
    wall(c, (24.1, -31.67), []); wall((24.1, -31.67), (14.3, -31.67), [rect(3.2 + s * 0.62, 27.45, 0.7, 0.75) for s in (-1, 1)], 18.0)
    # between tower and portico
    d, e = (13.5, -41.9), (18.8, -41.9)
    side = arched(2.62, 8.6, 1.75, 4.6, n=k.seg(9, 4))
    wall(d, e, [side] + p6.twin_window(k, 2.55, 20.15, 0.92, 2.75))
    with k.along(d, e):
        p6.framed_window(k, 2.62, 8.6, 1.75, 4.6)
        p6.twin_frame(k, 2.55, 20.15, 0.92, 2.75)
        if not k.lod:
            with k.use("trim"):
                p6.raised(k, shapely.box(1.0, 5.3, 4.25, 7.3).difference(shapely.box(1.2, 5.5, 4.05, 7.1)), 0.12)
                for i in range(7):                                 # relief: small figures
                    k.sphere(0.2, 1.5 + 0.38 * i, 0.02, 6.25, 5, 2.4)
    wall(e, a, [])
    # the low parts at the side
    f, g, h = (24.1, -31.67), (24.1, -27.82), (27.04, -27.82)
    wall(f, g, [], z1=17.8); wall(g, h, [], z1=17.8)
    win = arched(4.6, 8.0, 1.75, 4.6, n=k.seg(9, 4))
    i, j, l = (27.04, -18.61), (28.3, -18.61), (28.3, 9.33)
    wall(h, i, [win], z1=17.8)
    with k.along(h, i):
        p6.framed_window(k, 4.6, 8.0, 1.75, 4.6, flat_top=True)
    # transept
    wall(i, j, [])
    wall((14.3, -18.61), i, [], 18.0)
    mid = 13.97
    lunette = arched(mid, 18.8, 7.4, 3.7, n=k.seg(20, 7))
    portal = arched(mid, 1.15, 1.9, 4.9, fill="door", n=k.seg(9, 4))
    wall(j, l, [lunette, portal], depth=0.6, frame="iron", bars=(0, 0), door="door")
    with k.along(j, l):
        transept_front(k, mid)
    m, o = (26.9, 9.33), (26.9, 17.76)
    wall(l, m, []); wall(m, (14.3, 9.33), [], 18.0)
    win = arched(4.0, 8.0, 1.75, 4.6, n=k.seg(9, 4))
    wall(m, o, [win], z1=17.8)
    with k.along(m, o):
        p6.framed_window(k, 4.0, 8.0, 1.75, 4.6, flat_top=True)
    r, s = (24.07, 17.76), (24.07, 24.26)
    win = arched(3.25, 8.0, 1.3, 3.4, n=k.seg(9, 4))
    wall(o, r, [], z1=17.8); wall(r, s, [win] + [rect(3.25 + u * 0.6, 16.55, 0.6, 0.6) for u in (-1, 1)], z1=17.8); wall(s, (21.0, 24.26), [], z1=17.8)
    with k.along(r, s):
        p6.framed_window(k, 3.25, 8.0, 1.3, 3.4, side=0.5)
    # high walls behind the low parts
    with k.use("wall"):
        for p, q in (((14.3, -31.67), (14.3, -18.61)), ((14.3, 9.33), (14.3, 22.4))):
            with k.along(p, q):
                L = math.dist(p, q)
                k.wall(L, top - 18.0, [], z=18.0)
    plinth(k, [(7.0, -42.0), (7.0, -44.2), (13.5, -44.2), d, e, a, b, c, f, g, h, i, j, (28.3, -6.4)]); plinth(k, [(28.3, -2.9), l, m, o, r, s, (21.7, 24.26)])
    low_cornice(k, [f, g, h, i]); low_cornice(k, [m, o, r, s, (21.9, 24.26)])
    with k.use("white"):
        for path in ([(24.5, -28.2), (26.75, -28.2), (26.75, -18.7)], [(26.6, 9.4), (26.6, 17.6)]):
            p6.rail(k, path, 1.7, 18.9)
        for x, y in ((26.75, -28.2), (26.6, 17.5), (26.75, -18.9), (26.6, 9.6)):
            k.box(0.8, 0.8, 1.9, x, y, 18.9)
            with k.at(x, y, 20.8):
                k.lathe([(0.3, 0), (0.3, 1.2), (0.5, 1.35), (0.55, 1.6), (0.5, 2.1), (0.2, 2.5), (0.0, 3.4)], 7, crease=50)
    with k.use("roof"):
        k.face([(24.1, -31.67, 18.9), (24.1, -27.82, 18.9), (14.3, -27.82, 22.0), (14.3, -31.67, 22.0)]); k.face([(27.0, -27.82, 18.9), (27.0, -18.61, 18.9), (14.3, -18.61, 22.0), (14.3, -27.82, 22.0)])
        k.face([(26.9, 9.33, 18.9), (26.9, 17.76, 18.9), (14.3, 17.76, 22.0), (14.3, 9.33, 22.0)]); k.face([(26.9, 17.76, 18.9), (14.3, 17.76, 18.9), (14.3, 17.76, 22.0)])
    small_tower(k, 20.7, 21.1)
    # transept roof and gable
    with k.at(28.3, -4.64, 0, yaw=90):
        gable(k, 27.93, "roof", 28.0)


def transept_front(k, mid):
    """Giant pilasters, arch over the half-round window, tablet and small portal; frame of the wall, x from 0 to 27.9."""
    for s in (-1, 1):
        p6.giant_pilaster(k, mid + s * 12.7, PLINTH, 25.4, 2.4, 0.35, "wall", cap=2.6); p6.giant_pilaster(k, mid + s * 8.4, PLINTH, 25.4, 1.85, 0.35, "wall", cap=2.6)
        with k.use("base"):
            for x, w in ((12.7, 2.9), (8.4, 2.35)):
                k.box(w, 0.72, 4.4 - 0.6, mid + s * x, -0.36, 0.6)
        with k.use("trim"):
            k.box(1.7, 0.22, 0.6, mid + s * 10.45, -0.11, 18.0, bottom=True)
    with k.use("trim"):
        if k.lod < 2:
            p6.raised(k, arched(mid, 18.8, 12.2, 6.1, n=k.seg(16, 7))[0].difference(arched(mid, 18.0, 10.4, 6.0, n=k.seg(16, 7))[0]), 0.35)
            p6.raised(k, arched(mid, 18.8, 8.4, 4.2, n=k.seg(16, 7))[0].difference(arched(mid, 18.0, 7.4, 4.5, n=k.seg(16, 7))[0]), 0.15)
        with k.use("trimdark"):
            k.sweep([(0, 0), (0.15, 0.1), (0.2, 0.4), (0.5, 0.55), (0.55, 0.85), (0, 0.95)], [(mid - 7.4, 0), (mid + 7.4, 0)], z=17.9)
        if not k.lod:                                              # window bars, angels over the arch
            with k.use("iron"), k.nocollide():
                for q in range(1, 8):
                    x = mid - 3.7 + 7.4 * q / 8
                    k.box(0.07, 0.06, math.sqrt(3.7 ** 2 - (x - mid) ** 2), x, 0.5, 18.8)
                for z in (19.9, 21.0):
                    k.box(2 * math.sqrt(3.7 ** 2 - (z - 18.8) ** 2), 0.06, 0.07, mid, 0.5, z)
            with k.use("white"):
                for s in (-1, 1):
                    with k.at(mid + s * 5.6, -0.15, 22.4, roll=-s * 38):
                        k.statue(2.6, "robe", 0, 0, 0, tris=180)
        # tablet
        k.box(3.6, 0.3, 3.0, mid, -0.15, 11.8)
        with k.use("darkmetal"):
            k.box(2.0, 0.1, 2.0, mid, -0.33, 12.3)
        with k.use("trimdark"):
            k.sweep([(0, 0), (0.2, 0.2), (0.6, 0.35), (0.65, 0.6), (0, 0.7)], [(mid - 1.95, -0.25), (mid + 1.95, -0.25)], z=14.7)
            k.box(4.2, 0.7, 0.3, mid, -0.35, 11.4, bottom=True)
    # portal: a small house front with gable and two columns
    with k.at(mid, 0, 0):
        with k.use("wall"):
            body = shapely.box(-2.5, 1.0, 2.5, 7.0).difference(arched(0, 1.0, 1.9, 5.05, n=k.seg(9, 4))[0])
            p6.raised(k, body, 1.5)
        with k.use("trim"):
            for s in (-1, 1):
                k.box(0.95, 0.95, 0.6, s * 1.95, -1.95, TERRACE); k.column(5.2, 0.3, s * 1.95, -1.95, TERRACE + 0.6, "ionic", n=7)
            k.box(5.2, 2.5, 0.9, 0, -1.25, 6.8, bottom=True)
            with k.use("trimdark"):
                p6.small_gable(k, 6.2, 1.45, 3.0, 7.6, 0.3)
        with k.use("roof"):
            k.face([(3.1, -3.0, 8.0), (3.1, 0, 8.0), (0, 0, 9.5), (0, -3.0, 9.5)]); k.face([(0, -3.0, 9.5), (0, 0, 9.5), (-3.1, 0, 8.0), (-3.1, -3.0, 8.0)])
        if k.lod < 2:
            with k.use("steps"):
                k.box(4.0, 0.5, 0.16, 0, -2.7, TERRACE)


def gable(k, w, roof, depth, figures=False, tip=35.2):
    """Triangular gable over the main cornice (front in the plane y = 0) and the roof behind it, `depth` long."""
    z, a, out, t = CORNICE[1], w / 2, 1.2, 0.75
    h = tip - z - t
    with k.use("wall"):
        k.face([(-a, 0.5 if figures else 0.15, z), (a, 0.5 if figures else 0.15, z), (0, 0.5 if figures else 0.15, z + h)])
    L = math.hypot(a + out, h)
    ang = math.degrees(math.atan2(h, a + out))
    with k.use("trimdark"):
        for s in k.mirrored("x"):
            with k.at(0, 0, z + h, roll=-ang):
                k.sweep([(-0.6, 0.0), (0.0, 0.05), (0.2, 0.15), (0.2, 0.35), (1.0, 0.36), (1.2, 0.72), (1.2, 0.8), (-0.6, 0.82), (-0.6, 0.0)] if not k.lod else [(-0.6, 0), (0.2, 0.35), (1.1, 0.36), (1.2, 0.8), (-0.6, 0.82), (-0.6, 0)], [(-0.15, 0), (L, 0)])
                if not k.lod:
                    with k.at(0, -0.2, 0.05):
                        n = round(L / 1.6)
                        for i in range(n):
                            p6.bracket(k, 0.32, 0.62, 0.3, 0.45 + (L - 1.2) * i / n, 0)
        if figures:
            k.face([(-a - 0.2, -out + 0.3, z + 0.05), (a + 0.2, -out + 0.3, z + 0.05), (a + 0.2, 0.5, z + 0.12), (-a - 0.2, 0.5, z + 0.12)])
    with k.use(roof):
        e = a + 1.1
        for s in k.mirrored("x"):
            k.face([(e, 0.55, z + 0.45), (e, depth, z + 0.45), (0, depth, tip - 0.05), (0, 0.55, tip - 0.05)])
            k.face([(a - 0.4, 0.55, z + 0.4), (a - 0.4, depth, z + 0.4), (e, depth, z + 0.4), (e, 0.55, z + 0.4)])      # underside of the eaves


def small_tower(k, x, y):
    """Loggia with a white stone cap beside the apse, 18.9 to 39.6 m."""
    a = 3.0
    with k.at(x, y, 0):
        with k.use("white"):
            k.box(2 * a + 0.55, 2 * a + 0.55, 1.75, 0, 0, 18.9)
        for q in k.ring(4, 0):
            with k.at(0, -a, 0):
                op = [arched(s * 1.1, 21.0, 1.45, 4.3, fill="open", n=k.seg(8, 4)) for s in (-1, 1)]
                with k.use("wall"):
                    k.wall(2 * a, 27.0 - 20.6, op if k.lod < 2 else [], depth=0.5, x=-a, z=20.6)
                    if k.lod < 2:
                        p6.back_of(k, 2 * a - 1.0, 27.0 - 20.6, op, 20.6, 0.5)
                with k.use("trim"):
                    if k.lod < 2:
                        k.cylinder(0.17, 3.4, 0, -0.1, 21.0, 8, top=False); k.box(0.5, 0.5, 0.25, 0, -0.05, 24.35, bottom=True)
                        for s in (-1, 1):
                            k.box(0.75, 0.2, 6.2, s * (a - 0.35), -0.1, 20.6)
                    k.box(2 * a + 0.2, 0.25, 0.45, 0, -0.1, 26.5, bottom=True)
                    with k.at(0, 0.1, 0):
                        p6.small_gable(k, 2 * a + 1.2, 1.5, 0.75, 27.0, 0.3, "trimdark")
        with k.use("roof"):
            k.flat(shapely.box(-a, -a, a, a), 27.35)
            for s in (0, 1):                                       # crossed gable roofs
                with k.at(yaw=90 * s):
                    k.face([(a + 0.5, -a - 0.5, 27.4), (a + 0.5, a + 0.5, 27.4), (0, a + 0.5, 28.95), (0, -a - 0.5, 28.95)]); k.face([(-a - 0.5, a + 0.5, 27.4), (-a - 0.5, -a - 0.5, 27.4), (0, -a - 0.5, 28.95), (0, a + 0.5, 28.95)])
        with k.use("wall"):
            k.lathe([(2.65, 27.4), (2.65, 31.0)], 24)
        with k.use("trimdark"):
            k.lathe([(2.65, 30.9), (2.8, 31.1), (3.05, 31.35), (3.1, 31.75), (2.7, 31.95)], 24)
        if not k.lod:
            for q in k.ring(8, 2.66, 22.5):
                with k.at(0, 0, 30.0, pitch=90), k.use("clock"):
                    k.lathe([(0.27, 0.0), (0, 0.001)], 10)
        with k.use("white"):                                       # stone cap with steps like a beehive
            n = (6, 3, 2)[k.lod]
            prof = [(2.8, 31.9)]
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                r = lambda t: 2.75 * math.cos(t * 1.32) + 0.05
                zz = lambda t: 32.0 + 4.0 * math.sin(t * 1.45)
                prof += [(r(t0), zz(t0)), (r(t1) + 0.1 * (r(t0) - r(t1)) + 0.08, zz(t1) - 0.02)]
            k.lathe(prof + [(0.62, 36.0), (0.42, 36.3), (0.62, 37.0), (0.25, 37.5), (0.3, 37.9), (0.1, 38.3), (0.1, 39.2)], 16, crease=30)
        with k.use("gold"):
            k.sphere(0.17, 0, 0, 39.4, 8)


# ---- the front ------------------------------------------------------------------------------------------------------------------------------
def front(k):
    """Portico: giant pilasters, the big arch on Ionic columns, porch with door, gable with figures."""
    y0, back = -44.2, 6.6                                          # plane of the wall, depth of the porch
    arch = arched(0, 14.0, 8.8, 23.25 - 14.0, fill="open", n=k.seg(20, 8))[0]
    hole = shapely.union_all([arch, shapely.box(-7.0, 0.5, 7.0, 15.9)])
    with k.at(0, y0, 0):
        with k.use("wall"):
            k.wall(27.0, CORNICE[0] - 0.6, [(hole, "open")] if k.lod < 2 else [], 0.6, x=-13.5, z=0.6)
        for s in k.mirrored("x"):
            with k.use("wall"):
                k.face([(13.5, 0, 0.6), (13.5, 2.3, 0.6), (13.5, 2.3, 28.7), (13.5, 0, 28.7)])
            p6.giant_pilaster(k, 12.4, PLINTH, 25.4, 1.9, 0.4, cap=2.5); p6.giant_pilaster(k, 8.35, PLINTH, 25.4, 1.9, 0.4, cap=2.5)
            for x in (12.4, 8.35):
                with k.at(x, 0, 0):
                    plinth(k, [(-1.2, 0.2), (-1.2, -0.32), (1.2, -0.32), (1.2, 0.2)])
                    with k.use("white"):
                        k.flat(shapely.box(-1.22, -0.34, 1.22, 0), PLINTH)
            if k.lod < 2:
                with k.use("trim"):
                    k.box(2.0, 0.25, 0.5, 10.38, -0.12, 18.2, bottom=True); k.box(2.0, 0.18, 0.3, 10.38, -0.09, 17.0, bottom=True)
                    with k.at(10.38, -0.1, 24.1):
                        k.sphere(0.55, 0, 0, 0, 10); k.sphere(0.25, 0, -0.45, 0.05, 8); k.box(1.7, 0.2, 0.25, 0, 0, 0.75)
                    with k.at(5.75, 0, 23.0, pitch=90):            # medallion beside the arch
                        k.lathe([(1.0, 0), (1.0, 0.16), (0.78, 0.2), (0.76, 0.08), (0, 0.1)], 20)
                    k.sphere(0.4, 5.75, -0.1, 23.05, 8, 1.3)
                    with k.use("trimdark"):
                        for i in range(6):                         # carved leaves in the corner of the arch
                            k.sphere(0.24, 6.45 - 0.09 * i, 0.0, 21.8 - 0.55 * i, 6, 1.3)
                            k.sphere(0.2, 4.6 - 0.5 * i, 0.0, 24.45 + 0.09 * i, 6, 1.0)
            # block that carries the arch, with its cornice running into the porch
            path = [(4.4, back), (4.4, -0.12), (7.35, -0.12)]
            with k.use("trim"):
                if k.lod < 2:
                    k.prism(shapely.box(4.4, -0.12, 7.35, back), 15.9, 18.8, top=False, bottom=True)
                    k.sweep([(0, 15.95), (0.06, 16.0), (0.06, 16.4), (0.16, 16.55), (0.18, 16.8), (0, 16.9)], path)
                    with k.use("trimdark"):
                        p6.big_cornice(k, path, 17.55, 1.25, 0.8, 0.72, w=0.24)
                    k.box(1.0, 0.9, 12.3 - 1.0, 6.6, 0.55, PORCH + 1.0, top=False)
                    k.box(1.25, 0.5, 0.6, 6.6, 0.2, 15.3, bottom=True)
            if k.lod < 2:
                with k.use("white"):
                    k.box(2.0, 2.0, 0.85, 5.1, 0.85, PORCH); k.box(2.1, 2.1, 0.15, 5.1, 0.85, PORCH + 0.85)
                with k.use("shaft"):
                    k.column(15.9 - PORCH - 1.0, 0.66, 5.1, 0.85, PORCH + 1.0, "ionic", n=16)
                    k.column(15.9 - PORCH - 1.0, 0.6, 5.1, 4.6, PORCH + 1.0, "ionic", n=10)
        with k.use("trim"):
            if k.lod < 2:                                          # archivolt and keystone with an angel
                p6.raised(k, arched(0, 18.85, 10.9, 5.45, n=k.seg(20, 8))[0].difference(arched(0, 14.0, 8.8, 9.25, n=k.seg(20, 8))[0]), 0.16)
                p6.raised(k, arched(0, 18.85, 10.2, 5.1, n=k.seg(20, 8))[0].difference(arched(0, 14.0, 9.5, 9.6, n=k.seg(20, 8))[0]), 0.24)
                k.box(1.1, 0.75, 1.9, 0, -0.3, 23.3, bottom=True)
                with k.use("white"):
                    k.statue(1.9, "wings", 0, -0.72, 23.45, tris=320)
            # frieze with the inscription
            with k.use("redstone"):
                k.box(18.4, 0.08, 1.15, 0, -0.04, 26.95, bottom=True)
            with k.use("gold"), k.at(0, -0.09, 0):
                p6.letters(k, "EGO SUM VIA VERITAS ET VITA", 0, 27.2, 0.66, 0.03, 16.2)
        if k.lod < 2:
            porch(k, back)
        with k.at(0, 0, 0):
            gable(k, 27.0, "roof", 66.6, figures=True)
        if k.lod < 2:
            tympanum(k)
    # the stepped base under the porch: 16 risers, widening towards the square
    n, rise, run = 16, (PORCH - TERRACE) / 16, 5.7 / 16
    with k.use("steps"):
        if k.lod == 2:
            k.face([(-11.1, -50.2, TERRACE), (11.1, -50.2, TERRACE), (7.0, -44.4, PORCH), (-7.0, -44.4, PORCH)])
            k.face([(11.1, -50.2, TERRACE), (11.1, -44.2, TERRACE), (7.0, -44.2, PORCH), (7.0, -44.4, PORCH)]); k.face([(-11.1, -44.2, TERRACE), (-11.1, -50.2, TERRACE), (-7.0, -44.4, PORCH), (-7.0, -44.2, PORCH)])
        else:
            for i in range(n):
                z = PORCH - i * rise
                xa, ya = 7.0 + 4.1 * i / n, -44.5 - i * run
                xb, yb = 7.0 + 4.1 * (i + 1) / n, -44.5 - (i + 1) * run
                yw = -44.0                                         # against the plinth of the portico
                for s in k.mirrored("x"):
                    k.face([(xa, ya, z - rise), (xa, yw, z - rise), (xa, yw, z), (xa, ya, z)])
                    if i < n - 1:
                        k.face([(xa, ya, z - rise), (xb, yb, z - rise), (xb, yw, z - rise), (xa, yw, z - rise)])
                k.face([(-xa, ya, z - rise), (xa, ya, z - rise), (xa, ya, z), (-xa, ya, z)])
                if i < n - 1:
                    k.face([(-xb, yb, z - rise), (xb, yb, z - rise), (xa, ya, z - rise), (-xa, ya, z - rise)])
    with k.use("floor"):
        k.face([(-7.0, -44.5, PORCH), (7.0, -44.5, PORCH), (7.0, y0 + back, PORCH), (-7.0, y0 + back, PORCH)])
    if k.lod < 2:                                                  # handrails at both sides of the stairs
        with k.use("iron"):
            for s in k.mirrored("x"):
                for (x0, yy0, z0), (x1, yy1, z1) in (((7.3, -44.9, PORCH), (9.0, -47.2, PORCH - 1.05)), ((9.4, -47.8, PORCH - 1.3), (11.0, -50.0, TERRACE + 0.05))):
                    p6.bars(k, [(x0, yy0, z0), (x0, yy0, z0 + 0.95), (x1, yy1, z1 + 0.95), (x1, yy1, z1)], 0.03); k.tube([(x0, yy0, z0 + 0.5), (x1, yy1, z1 + 0.5)], 0.02, 5)


def porch(k, back):
    """Inside of the porch: walls, vault with coffers, mosaic, door with its marble frame, iron screens."""
    with k.at(0, back, 0):
        with k.use("wall"):
            k.wall(14.0, 18.85 - PORCH + 0.4, [rect(0, PORCH, 2.7, 6.4, fill="door")], 0.5, x=-7.0, z=PORCH - 0.4)
        with k.use("mosaic"):
            k.face([(4.4, -0.02, 18.8)] + [(4.4 * math.cos(t), -0.02, 18.8 + 4.45 * math.sin(t)) for t in np.linspace(0, math.pi, k.seg(20, 7) + 1)[1:-1]] + [(-4.4, -0.02, 18.8)])
        with k.use("gold"):
            if not k.lod:
                k.sphere(0.75, 0, 0.35, 21.4, 12); k.box(1.0, 0.1, 2.4, 0, -0.05, 18.95)
        with k.use("trimdark"):
            p6.big_cornice(k, [(-4.4, 0), (4.4, 0)], 17.0, 1.3, 0.6, 0.7, w=0.22)
        with k.use("trim"):
            k.box(8.8, 0.15, 0.4, 0, -0.07, 15.4, bottom=True)
        with k.use("redstone"):                                    # door frame
            for s in (-1, 1):
                k.box(0.75, 0.35, 6.75, s * 1.72, -0.17, PORCH)
                k.box(0.55, 0.3, 7.2, s * 2.55, -0.15, PORCH)
            k.box(4.2, 0.35, 0.75, 0, -0.17, 9.98, bottom=True)
            k.box(5.6, 0.4, 0.75, 0, -0.2, 10.7, bottom=True)
            k.sweep([(0, 0), (0.15, 0.1), (0.25, 0.3), (0.7, 0.4), (0.75, 0.65), (0, 0.72)], [(-3.0, -0.3), (3.0, -0.3)], z=11.5)
            k.box(3.3, 0.35, 2.6, 0, -0.17, 12.15)
            k.box(4.0, 0.6, 0.35, 0, -0.3, 14.8, bottom=True)
        with k.use("white"):
            with k.at(0, -0.36, 13.5, pitch=90):
                k.lathe([(1.1, 0), (1.1, 0.12), (0.85, 0.16), (0.82, 0.05), (0, 0.06)], 20)
            k.sphere(0.4, 0, -0.42, 13.7, 10, 1.2); k.sphere(0.55, 0, -0.36, 12.95, 10, 0.7)
            for s in (-1, 1):
                p6.urn(k, 1.9, s * 2.55, -0.35, 12.2)
        with k.use("shaft"):
            for s in (-1, 1):
                k.column(6.7, 0.24, s * 2.55, -0.55, PORCH + 0.4, "corinthian", n=10); k.box(0.75, 0.75, 0.4, s * 2.55, -0.55, PORCH)
        with k.use("door"):
            if not k.lod:
                for s in (-1, 1):
                    for z in (0.35, 1.75, 3.15):
                        k.box(1.02, 0.08, 1.2, s * 0.66, 0.46, PORCH + z)
                        with k.at(s * 0.66, 0.42, PORCH + z + 0.6, pitch=90):
                            k.lathe([(0.42, 0), (0.36, 0.07), (0.28, 0.02), (0.12, 0.05), (0, 0.09)], 12)
                with k.use("iron"):
                    k.box(2.7, 0.12, 0.16, 0, 0.42, PORCH + 4.75, bottom=True)
                    for i in range(1, 9):
                        k.box(0.04, 0.05, 1.5, -1.35 + 0.3 * i, 0.44, PORCH + 4.9)
        k.lamp(-2.3, -3.2, PORCH + 3.2, 16); k.lamp(2.3, -3.2, PORCH + 3.2, 16); k.lamp(0, -3.0, 17.0, 30)
    with k.use("wall"):
        for s in k.mirrored("x"):                                  # side walls
            k.face([(7.0, back, PORCH - 0.4), (7.0, 0.0, PORCH - 0.4), (7.0, 0.0, 15.95), (7.0, back, 15.95)])
        n = k.seg(20, 7)                                           # barrel vault, seen from below
        t = np.linspace(0, math.pi, n + 1)
        for a, b in zip(t[:-1], t[1:]):
            p, q = (4.4 * math.cos(a), 18.8 + 4.45 * math.sin(a)), (4.4 * math.cos(b), 18.8 + 4.45 * math.sin(b))
            k.face([(p[0], back, p[1]), (p[0], 0.5, p[1]), (q[0], 0.5, q[1]), (q[0], back, q[1])])
    if not k.lod:
        with k.use("trimdark"):
            for y in (0.8, 2.4, 4.0, 5.6):                         # ribs of the vault
                with k.at(0, y, 0):
                    k.plate(arched(0, 18.8, 8.8, 4.42, n=20)[0].difference(arched(0, 18.0, 8.3, 4.97, n=20)[0]), 0.4)
    with k.use("iron" if k.lod == 0 else "ironfar"):               # iron screens left and right of the entrance
        for s in k.mirrored("x"):
            k.fence([(1.6, 1.2), (4.2, 1.2)], 2.6, PORCH, step=0.17, bar=0.03, rail=0.06, post=1.3)
            k.fence([(6.0, 1.0), (7.0, 1.0)], 2.6, PORCH, step=0.17, bar=0.03, rail=0.06, post=1.0)
    if not k.lod:
        for s in k.mirrored("x"):
            with k.use("iron"):
                k.cylinder(0.07, 3.0, 1.6, 1.2, PORCH, 8)
            with k.use("lampglass"):
                k.sphere(0.2, 1.6, 1.2, PORCH + 3.2, 10)


def tympanum(k):
    """Hungaria as patroness with saints of the country: figures of falling size under the slopes of the gable."""
    with k.use("white"):
        k.box(2.4, 0.8, 0.9, 0, -0.1, 30.3); k.statue(3.55, "seated", 0, -0.1, 30.85, tris=460)
        k.box(23.0, 0.6, 0.35, 0, 0.1, 30.25)
        row = [(1.65, 3.2, "robe", 20), (2.9, 2.95, "standing", 10), (4.15, 2.65, "robe", -25), (5.35, 2.4, "seated", 30), (6.55, 2.1, "robe", 15), (7.8, 1.75, "seated", -20), (9.0, 1.4, "robe", 30), (10.1, 1.25, "seated", 40)]
        between = [(2.3, 2.5, "robe", -15), (3.5, 2.3, "seated", 15), (4.75, 2.1, "standing", -10), (5.95, 1.8, "robe", 25), (7.15, 1.5, "seated", 5), (8.4, 1.15, "robe", 20)]
        for s in (-1, 1):
            for i, (x, h, pose, yaw) in enumerate(row):
                k.statue(h, pose, s * x, -0.05 + 0.1 * (i % 2), 30.58, yaw=s * yaw, tris=130)
            for x, h, pose, yaw in between if not k.lod else ():   # a second row behind them fills the gaps
                k.statue(h, pose, s * x, 0.22, 30.58, yaw=s * yaw, tris=90)
            with k.at(s * 11.2, 0.0, 30.75, roll=s * 78):
                k.statue(1.35, "robe", 0, 0, -0.6, tris=130)


# ---- choir and apse -------------------------------------------------------------------------------------------------------------------------
def choir(k):
    x0, y0 = APSE
    top = CORNICE[0]
    with k.along((14.3, 22.4), (-14.3, 22.4)), k.use("wall"):
        k.wall(28.6, top - 18.0, [], z=18.0)
    with k.at(0, 22.4, 0, yaw=180):
        gable(k, 28.6, "roof", 6.0)
        with k.use("white"):
            for x, h, z, pose in ((0, 3.4, 35.2, "robe"), (-14.2, 2.4, 30.4, "wings"), (14.2, 2.4, 30.4, "wings")):
                k.frustum(shapely.box(x - 0.8, -0.8, x + 0.8, 0.8), 0.9, 0.55, z - 0.2)
                k.statue(h, pose, x, 0, z + 0.7, tris=200)
    # round clerestory
    r, r0 = 10.2, 10.9
    n = 14
    da = 180 / n
    chord = 2 * r * math.sin(math.radians(da / 2))
    with k.at(x0, y0, 0):
        for i in range(n):
            a = da * (i + 0.5)
            with k.at(0, 0, 0, yaw=a + 90), k.at(0, -r * math.cos(math.radians(da / 2)), 0):
                with k.use("wall"):
                    k.wall(chord, 27.8 - 18.5, [arched(0, 23.95, 1.15, 2.5, fill="window", n=k.seg(8, 4))], 0.6, x=-chord / 2, z=18.5)
                if k.lod < 2:
                    with k.use("trim"):
                        if not k.lod:
                            p6.raised(k, arched(0, 23.95, 1.6, 2.75)[0].difference(arched(0, 23.9, 1.15, 2.55)[0]), 0.1)
                        k.box(chord, 0.2, 0.22, 0, -0.1, 23.6, bottom=True)
        for q in k.ring(n + 1, r + 0.12, 0, 180):
            with k.use("trim"):
                k.box(0.95, 0.9, 1.3, 0, -0.1, 22.6); p6.col(k, 3.75, 0.33, 0, -0.18, 23.9, 7)
        ring = p6.arc(0, 0, r + 0.15, 0, 180, (5, 9, 22)[k.lod])
        with k.use("trim"):
            k.sweep([(-0.3, 27.5), (0.45, 27.52), (0.45, 27.95), (0.52, 28.0), (0.52, 28.45)], ring)
        with k.use("trimdark"):
            k.sweep([(0.4, 28.4), (0.62, 28.55), (1.0, 28.7), (1.1, 29.0), (1.15, 29.3), (0.0, 29.45)], ring)
        with k.use("roof"):
            k.lathe([(r + 0.8, 29.38), (0.5, 30.6)], 28, a0=0, a1=180)
        apse(k)


def apse(k):
    """Ambulatory: 12 bays of 15 degrees, columns with diagonal capitals, two rows of windows, balustrade with the apostles; origin in the middle."""
    R, C = 20.35, 21.15                                            # wall, axes of the columns
    chord = 2 * R * math.sin(math.radians(7.5))
    fine = (5, 7.5, 15)[k.lod]
    full = p6.arc(0, 0, R, 0, 180, 15)
    for i in range(12):
        a = 15 * (i + 0.5)
        with k.at(0, 0, 0, yaw=a + 90), k.at(0, -R * math.cos(math.radians(7.5)), 0):
            edge = i in (0, 11)
            op = [arched(0, 6.65, 1.85, 3.65, n=k.seg(9, 4))] + p6.twin_window(k, 0, 12.35, 0.72, 2.4, 0.42)
            with k.use("wall"):
                k.wall(chord, 15.6 - 4.8, op if not edge else [], 0.3, x=-chord / 2, z=4.8)
            if edge or k.lod == 2:
                continue
            with k.use("trim"):
                p6.raised(k, arched(0, 6.65, 2.75, 4.1, n=k.seg(9, 4))[0].difference(arched(0, 6.6, 1.85, 3.7, n=k.seg(9, 4))[0]), 0.12)
                k.box(3.1, 0.4, 0.22, 0, -0.2, 6.42, bottom=True)
                if not k.lod:
                    for s in (-1, 1):
                        p6.bracket(k, 0.35, 0.3, 0.4, s * 1.25, 6.02)
                    k.cylinder(0.11, 1.95, 0, -0.08, 12.35, 6, top=False)
                    p6.raised(k, shapely.box(-1.25, 12.35, 1.25, 15.1).difference(shapely.union_all([p for p, _ in op[1:]]).buffer(0.001)), 0.08)
    with k.use("trimdark"):
        k.sweep([(0, 11.85), (0.22, 11.95), (0.26, 12.2), (0, 12.3)], full)
    with k.use("plinth"):
        k.sweep([(2.05, -1.2), (2.05, 2.25)], p6.arc(0, 0, R, 0, 180, fine))
    with k.use("base"):
        k.sweep([(2.05, 2.25), (1.75, 2.4), (1.75, 4.25)], p6.arc(0, 0, R, 0, 180, fine))
    with k.use("trim"):
        k.sweep([(1.75, 4.25), (1.88, 4.35), (1.88, 4.7), (1.7, 4.85), (0, 4.87)], p6.arc(0, 0, R, 0, 180, fine))
        if k.lod == 0:                                             # little cellar windows
            for i in range(1, 11):
                for q in k.ring(1, R + 2.06, 15 * (i + 0.5)):
                    for s in (-1, 1):
                        with k.use("clock"):
                            k.box(0.55, 0.06, 0.95, s * 0.5, 0, 0.75)
    for i in range(12 + 1):
        for q in k.ring(1, C, 15 * i):
            if i in (0, 12):
                continue
            with k.use("base"):
                k.box(1.95, 1.7, 2.45, 0, -0.1, 2.4, top=False)
            with k.use("shaft"):
                p6.col(k, 15.5 - 4.85, 0.75, 0, 0, 4.85, 10)
            if k.lod < 2:
                with k.use("trim"):                                # diagonal volutes
                    for s in (-1, 1):
                        for u in (-1,):
                            with k.at(s * 0.72, u * 0.72, 14.95, yaw=45 * s * u):
                                k.box(0.34, 0.5, 0.5, 0, 0, -0.32, bottom=True)
    ring = p6.arc(0, 0, C + 0.62, -6, 186, fine)
    with k.use("trim"):
        k.sweep([(-1.6, 15.5), (0.0, 15.5), (0.0, 15.85), (0.07, 15.87), (0.07, 16.2), (0.2, 16.35), (0.22, 16.5), (0.05, 16.55), (0.05, 17.25)], ring)
        with k.use("dentil"):
            k.sweep([(0.05, 17.25), (0.28, 17.25), (0.28, 17.6), (0.05, 17.6)], ring)
        with k.use("trimdark"):
            k.sweep([(0.05, 17.6), (0.35, 17.65), (0.9, 17.95), (0.95, 18.35), (1.1, 18.65), (1.15, 18.85), (-0.7, 18.95)], ring)
    with k.use("roof"):
        k.lathe([(C + 0.4, 18.92), (10.2, 22.6)], 48, a0=0, a1=180)
    with k.use("white"):
        for i in range(12):
            pts = p6.arc(0, 0, C + 0.35, 15 * i, 15 * (i + 1), 7.5)
            p6.rail(k, pts, 1.65, 18.92, step=0.46, w=0.36, posts=False)
        for i in range(1, 12):
            for q in k.ring(1, C + 0.35, 15 * i):
                k.box(1.25, 0.95, 1.85, 0, 0, 18.92)
                if k.lod < 2:
                    k.box(1.1, 0.9, 0.18, 0, 0, 20.77)
                    k.statue(3.0, ("robe", "standing", "robe", "raised", "robe")[i % 5], 0, 0, 20.95, yaw=(-18, 10, 22, -8)[i % 4], tris=200)


# ---- terrace --------------------------------------------------------------------------------------------------------------------------------
def terrace_wall(k, path, z, solid=True):
    """Parapet of the terrace: foot, pierced panels between piers, coping. z: level of the terrace; the outside is on the right of the path."""
    with k.use("white"):
        for a, b in zip(path[:-1], path[1:]):
            with k.along(a, b) as L:
                k.box(L, 0.4, z + 0.32 + 1.3, L / 2, 0, -1.3)      # retaining wall
                k.box(L, 0.5, 0.16, L / 2, 0, z + 1.1, bottom=True)
                if k.lod:
                    k.box(L, 0.24, 0.8, L / 2, 0, z + 0.3)
                    continue
                m = max(1, round(L / 3.4))
                for i in range(m + 1):
                    k.box(0.55, 0.46, 0.8, min(max(L * i / m, 0.27), L - 0.27), 0, z + 0.32)
                for i in range(m):
                    x0, x1 = L * i / m + 0.3, L * (i + 1) / m - 0.3
                    if x1 - x0 < 0.6:
                        continue
                    with k.at(x0, 0, 0):
                        p6.lace(k, x1 - x0, z + 0.32, z + 1.1)
    with k.use("plinth"):
        for a, b in zip(path[:-1], path[1:]):
            with k.along(a, b) as L:
                k.box(L + 0.1, 0.56, z + 0.02 + 1.3, L / 2, 0, -1.3)


def terrace(k):
    """Floor one metre above the square, front stairs of 6 risers between two lamps, iron gates, side stairs, ramps to the street behind."""
    z = TERRACE
    right = [(0, -58.4), (18.4, -58.4), (18.4, -59.0), *WALL_R[1:], (38.7, -4.6), (38.7, 19.3)]
    poly = shapely.Polygon(right + [(21.6, 19.3), (0, 19.3)])
    church = shapely.Polygon([(0, -44.0), (7, -44.0), (13.6, -44.0), (13.6, -41.7), (18.9, -41.7), (18.9, -42.3), (29.3, -42.3), (29.3, -31.8), (23.9, -31.8), (23.9, -27.6), (26.8, -27.6), (26.8, -18.4), (28.1, -18.4), (28.1, 9.1), (26.7, 9.1), (26.7, 17.6), (23.9, 17.6), (23.9, 24), (0, 24)])
    bed = shapely.Polygon([(29.7, -59.0), (32.0, -58.9), (34.2, -58.3), (36.3, -57.2), (38.1, -55.7), (39.9, -53.2), (41.0, -50.4), (41.3, -47.2), (38.3, -47.2), (38.2, -49.7), (37.5, -51.9), (36.1, -53.9), (34.2, -55.2), (32.1, -56.0), (29.7, -56.3)])
    for s in k.mirrored("x"):
        with k.use("floor"):
            k.flat(poly.difference(church), z)
        if k.lod == 2:
            continue
        # front stairs
        with k.use("steps"):
            n, run = 6, 2.35 / 6
            for i in range(n):
                y = -60.75 + i * run
                a = i * z / n
                k.face([(0, y, a - (0.5 if i == 0 else 0)), (18.35, y, a - (0.5 if i == 0 else 0)), (18.35, y, a + z / n), (0, y, a + z / n)]); k.face([(0, y, a + z / n), (18.35, y, a + z / n), (18.35, y + run, a + z / n), (0, y + run, a + z / n)])
        # piers with lamps at the ends of the stairs, parapet
        with k.use("white"):
            k.box(1.15, 2.6, 0.5 + z, 18.95, -59.7, -0.5); k.box(0.95, 0.95, 1.55, 18.95, -59.0, z); k.box(1.15, 1.15, 0.16, 18.95, -59.0, z + 1.55, bottom=True)
        p6.street_lamp(k, 4.3, 18.95, -59.0, z + 1.7)
        path = [(19.4, -59.0), *WALL_R[1:]]
        terrace_wall(k, path, z)
        terrace_wall(k, WALL_R2[:2], z)
        for x, y in ((38.7, -19.2), (41.3, -27.4), (38.7, -8.5), (38.7, -0.7), (38.7, 19.3), (41.3, -47.2)):
            with k.use("white"):
                k.box(0.85, 0.85, 1.45 + z + 0.3, x, y, -0.3); k.box(1.0, 1.0, 0.14, x, y, z + 1.45, bottom=True)
            if y != -47.2:
                p6.street_lamp(k, 4.0, x, y, z + 1.59)
        # planted bed outside the curved corner
        with k.use("white"):
            k.sweep([(-0.3, 0), (0, 0), (0, 0.45), (-0.3, 0.45)], [(29.7, -59.0), (32.0, -58.9), (34.2, -58.3), (36.3, -57.2), (38.1, -55.7), (39.9, -53.2), (41.0, -50.4), (41.3, -47.2)], z=0)
        with k.use("green"):
            rng = np.random.default_rng(4)
            k.flat(bed, 0.4)
            if not k.lod:
                for t in np.linspace(0.04, 0.96, 18):
                    q = shapely.LineString([(30.2, -57.6), (33.4, -56.9), (36.8, -55.1), (39.0, -52.0), (39.8, -47.6)]).interpolate(t, normalized=True)
                    k.sphere(0.8 + 0.3 * rng.random(), q.x + 0.3 * rng.random(), q.y + 0.3 * rng.random(), 0.75, 5, 0.75)
        # iron gates on the top step; they stand open and leave gaps of 3.4 m
        with k.use("iron" if k.lod == 0 else "ironfar"):
            for x0, x1 in ((1.75, 5.15), (8.6, 12.05), (15.5, 18.4)):
                k.fence([(x0, -58.1), (x1, -58.1)], 1.3, z, step=0.15, bar=0.024, rail=0.05, post=1.7)
                if not k.lod:
                    with k.at(0, -58.1, z), k.nocollide():
                        m = round((x1 - x0) / 0.86)
                        for i in range(m):
                            x = x0 + (x1 - x0) * (i + 0.5) / m
                            k.box(0.3, 0.05, 0.3, x, 0, 0.45, bottom=True)
                            with k.at(x, 0, 0.6, roll=45):
                                k.box(0.62, 0.035, 0.035, 0, 0, -0.017, bottom=True); k.box(0.035, 0.035, 0.62, 0, 0, -0.31, bottom=True)
                            k.cone(0.05, 0.16, x, 0, 1.3, 5)
        # handrails on the stairs
        with k.use("iron"):
            for x in (6.9, 14.0):
                p6.bars(k, [(x, -60.7, 0.1), (x, -60.7, 0.95), (x, -58.5, z + 0.95), (x, -58.5, z)], 0.028)
        # side stairs, 6 risers, towards the parked cars
        with k.at(43.9, -4.6, 0, yaw=90), k.use("steps"):
            k.stairs(7.6, 6, z / 6, 0.42, 0)
        with k.use("floor"):
            k.prism(shapely.box(38.6, -8.4, 41.4, -0.8), -0.6, z)
        with k.use("white"):
            for y in (-8.5, -0.7):
                k.box(5.0, 0.5, 0.65 + z, 41.2, y, -0.6)
        # ramp at the back: from the terrace down to the street
        with k.use("floor"):
            k.face([(27.0, 19.3, z), (40.8, 19.3, z), (45.8, 28.0, 0.05), (41.0, 33.0, 0.05)]); k.face([(21.6, 19.3, z), (27.0, 19.3, z), (41.0, 33.0, 0.05), (39.0, 34.0, 0.05), (34.0, 29.5, 0.6), (24.0, 26.0, 1.0)])
        with k.use("white"):
            for (a, b, za, zb) in (((40.9, 19.3), (42.0, 22.5), z, 0.75), ((42.0, 22.5), (44.4, 26.2), 0.75, 0.3), ((44.4, 26.2), (45.9, 27.9), 0.3, 0.05)):
                with k.along(a, b) as L:
                    p = [(0, -0.8), (L, -0.8), (L, zb + 1.0), (0, za + 1.0)]
                    k.plate(p, 0.4, -0.2)
        with k.use("plinth"):
            k.box(2.2, 0.3, 2.6, 39.8, 19.45, -0.6)
        with k.use("base"):                                        # side of the ramp towards the street
            for (p, zp), (q, zq) in ((((39.0, 34.0), 0.05), ((34.0, 29.5), 0.6)), (((34.0, 29.5), 0.6), ((24.0, 26.0), 1.0))):
                k.face([(*p, -0.6), (*q, -0.6), (*q, zq), (*p, zp)])


# ---- far away -------------------------------------------------------------------------------------------------------------------------------
def coarse(k):
    """Level 2: silhouette only."""
    top = CORNICE[1]
    with k.use("wall"):
        for s in k.mirrored("x"):
            k.prism(shapely.box(18.8, -42.5, 29.5, -31.67), 0, top)
            k.prism(shapely.box(13.5, -41.9, 27.0, 17.8), 0, 18.9)
            k.prism(shapely.box(24.0 - 6.7, 17.7, 24.07, 24.26), 0, 20.6)
        k.prism(shapely.box(-18.8, -41.9, 18.8, -31.67), 0, top); k.prism(shapely.box(-13.5, -44.4, 13.5, -40), 0, top)
        k.prism(shapely.box(-14.3, -31.67, 14.3, 22.4), 18, top); k.prism(shapely.box(-28.3, -18.61, 28.3, 9.33), 0, top)
    with k.at(0, -44.45, 0):                                       # the high porch with its arch in the shade, the band with the inscription
        with k.use("mosaic"):
            k.wall(8.6, 19.3, [], outline=arched(0, 3.6, 8.6, 19.3, n=8)[0])
        with k.use("terracotta"):
            k.wall(21.0, 0.9, [], x=-10.5, z=27.0)
    with k.at(0, -42.55, 0):
        p6.panes(k, [rect(x * s, z, w, h) for s in (-1, 1) for x in (24.25, 16.1) for z, w, h in ((8.6, 1.8, 4.6), (20.1, 2.2, 2.8))])
    with k.use("trimdark"):
        for s in k.mirrored("x"):
            k.box(12.6, 12.6, 1.0, 24.15, -37.1, 29.3, bottom=True)
        k.box(39, 1.0, 1.0, 0, -42.2, 29.3, bottom=True)


def build(k):
    materials(k)
    for s in k.mirrored("x"):
        with k.at(*TOWER):
            tower(k)
    with k.at(0, CY, 0):
        dome(k)
    if k.lod == 2:
        coarse(k)
        with k.at(0, -44.4, 0):
            gable(k, 27.0, "roof", 27.0, figures=True)
        for s in k.mirrored("x"):
            with k.at(28.3, -4.64, 0, yaw=90):
                gable(k, 27.93, "roof", 15.4)
            small_tower(k, 20.7, 21.1)
    else:
        for s in k.mirrored("x"):
            right_half(k)
        front(k)
        path = [(-29.5, -42.5), (-18.8, -42.5), (-18.8, -41.9), (-13.5, -41.9), (-13.5, -44.2), (13.5, -44.2), (13.5, -41.9), (18.8, -41.9), (18.8, -42.5), (29.5, -42.5), (29.5, -31.67), (14.3, -31.67),
                (14.3, -18.61), (28.3, -18.61), (28.3, 9.33), (14.3, 9.33), (14.3, 22.4), (-14.3, 22.4), (-14.3, 9.33), (-28.3, 9.33), (-28.3, -18.61), (-14.3, -18.61), (-14.3, -31.67), (-29.5, -31.67)]
        entablature(k, path, True)
        with k.use("roof"):
            for s in k.mirrored("x"):
                k.flat(shapely.box(13.0, -42.3, 19.5, -31.2), CORNICE[1] + 0.05)
    choir(k)
    terrace(k)
    # floodlights: on the terrace against the front, on the roofs against the towers and the drum, in the street behind
    for s in (-1, 1):
        k.flood(s * 24, -52, 2.0, 240, (0, 1)); k.flood(s * 10, -52, 2.0, 240, (0, 1)); k.flood(s * 36, -36, 2.0, 200, (-s, 0)); k.flood(s * 38, -5, 2.0, 300, (-s, 0)); k.flood(s * 34, 24, 2.0, 200, (-s, 0.3))
        k.flood(s * 24.15, -47.0, 31.0, 90); k.flood(s * 32, -36, 31.0, 90); k.flood(s * 24.15, -44.0, 48.0, 45); k.flood(s * 16.5, -36, 33.0, 90); k.flood(s * 14, 47, 3.0, 300, (-s * 0.3, -1))
        k.flood(s * 18, -22, 33.5, 170); k.flood(s * 18, 13, 33.5, 170); k.flood(s * 13.8, CY - 13.8, 54.5, 60); k.flood(s * 13.8, CY + 13.8, 54.5, 60); k.flood(s * 5.6, CY, 77.5, 14)
    k.flood(0, 52, 3.0, 300, (0, -1)); k.flood(0, -47, 32.0, 45)


TERRACE_CUT_R = [(0, -60.7), (18.4, -60.7), (19.5, -60.9), (19.5, -59.2), (29.7, -59.2), (32.0, -59.0), (34.2, -58.4), (36.3, -57.3), (38.1, -55.8), (39.9, -53.3), (41.1, -50.5), (41.5, -47.2), (41.5, -27.3), (38.9, -27.3), (38.9, -8.7), (43.8, -8.7), (43.8, -0.6), (38.9, -0.6), (38.9, 19.2),
                 (41.0, 19.2), (42.2, 22.5), (44.6, 26.2), (45.8, 27.9), (41.0, 32.9), (39.0, 33.9), (34.0, 29.4), (24.0, 25.9), (21.0, 24.0), (0, 24.0)]

if __name__ == "__main__":
    p6.refine(4.0, 30.0, 0.25, 2, far=1.6)
    if sys.argv[1:2] == ["preview"]:
        views = [((0, -101, 1.6), (0, -44, 27), 56), ((-75, -110, 75), (0, -10, 35), 45), ((70, 92, 4), (4, 0, 34), 45), ((-10, -62, 2.6), (6, -44, 9), 70), ((60, -70, 50), (0, 0, 40), 60), ((0, -230, 60), (0, 0, 48), 26)]
        preview(build, sys.argv[2], views, (560, 420), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    else:
        cut = TERRACE_CUT_R + [(-x, y) for x, y in TERRACE_CUT_R[::-1][1:-1]]
        # z = 0 is the square at the foot of the stairs, 0.5 m lower than the terrain in the middle of the terrace
        export("st_stephens_basilica", build, e=E, n=N, front=FRONT, ground=105.2, replaces=["w313947864"], cut=[cut], info={"name": "St Stephen's Basilica", "local": "Szent István-bazilika", "year": 1905, "height": 96, "architect": "József Hild, Miklós Ybl, József Kauser"})
