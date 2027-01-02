"""House of the Red Hedgehog (Vörös Sün-ház), Hess Andras ter 3: joined out of several medieval houses, front to the square of about 1810 with painted block joints and a red hedgehog in relief over the gate.

Measured: outline from the map, eaves 9.55 m above the ground from the map; front from one photograph of May 2022 (camera placed by the foot of the wall and the eaves, about 12 m before the front): belt 4.55 to 4.85,
windows 5.4 to 7.4 m at -7.1, -3.75, -0.6, 3.2 and 6.15 m from the middle, gate 0.8 to 3.8 m. The long sides from three photographs of the same day; places of the windows there from their size in the picture, to about 0.5 m.
Roofs from the aerial photograph of 2016. Guessed: heights of the ridges, walls of the courtyard, the middle of the ochre part, the north ends.

z = 0 is the pavement before the front. The ground rises by 0.9 m from the south-west corner to the north-east corner.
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
import shared_group12 as s12  # noqa: E402
import shared_group8 as s8  # noqa: E402
import shared_known_buda as kb  # noqa: E402
from kit.kit import preview, rect  # noqa: E402

E, N, FRONT, GROUND = -568.2, 577.65, 160.9, 167.49
FOOT, EAVE, RIDGE = -0.9, 9.2, 12.5
A, B, C, D = (-9.0, 0.0), (9.0, 0.0), (5.4, 41.57), (-7.46, 39.89)      # corners: square, Tancsics street, north end
F, H = (-16.01, 24.96), (-4.78, 25.62)                                  # north end on Fortuna street
YARD = [(-6.48, 34.15), (-0.85, 34.53), (-0.22, 15.26), (-5.0, 14.59), (-6.69, 21.31), (-4.1, 21.47), H]
AXES, GATE, SHOP = (-7.1, -3.75, -0.6, 3.2, 6.15), -0.65, 4.8


def materials(k):
    k.material("blocks", "#d6d5d1", rough=0.85, pattern="ashlar", size=(0.56, 0.26), line=0.014, color2="#9a9a97", vary=0.03)
    k.material("white", "#d9d6cf", rough=0.85, vary=0.05)
    k.material("ochre", "#bd9f74", rough=0.85, pattern="ashlar", size=(1.2, 0.48), line=0.012, color2="#94784f", vary=0.07)
    k.material("trim", "#dbd8d1", rough=0.85, vary=0.03)
    k.material("stone", "#b5a88f", rough=0.8, vary=0.1)
    k.material("base", "#bfb39c", rough=0.8, pattern="ashlar", size=(1.3, 0.5), line=0.01, color2="#978b74", vary=0.1)
    k.material("glass", "#39434a", rough=0.1, kind="window", pattern="panes", size=(0.5, 0.48), line=0.075, color2="#4c2823", sash="grid", inside="home", lit=0.35)
    k.material("wood", "#54302a", rough=0.6, pattern="planks", size=(0.28, 3.0), line=0.012, color2="#3b201c")
    k.material("oak", "#7a5233", rough=0.6, pattern="planks", size=(0.14, 3.0), line=0.012, color2="#513520")
    k.material("dark", "#2a2625", rough=0.8)
    k.material("gold", "#a9853a", rough=0.6)
    k.material("panel", "#dedad2", rough=0.8, pattern="carved", motif="scroll", size=(1.15, 0.36), color2="#a5813c", strength=1.2)
    k.material("red", "#8f2d22", rough=0.7)
    k.material("tiles", "#a4563d", pattern="tiles", size=(0.2, 0.17), line=0.012, color2="#783b2b", vary=0.22)
    k.material("brick", "#8f5846", rough=0.85, pattern="brick", size=(0.25, 0.08), line=0.01, color2="#a99a89", vary=0.15)
    k.material("zinc", "#6f6c67", rough=0.55, metal=0.3)
    k.material("iron", "#232526", rough=0.5, metal=0.5)
    k.material("lamp", "#f2e6c8", rough=0.3, kind="light")


def window(k, x, z, w=1.05, h=1.75, mat="stone", hood=None):
    """Window in a flat stone frame with a sill; hood: material of the straight hood over it."""
    op = rect(x, z, w, h)
    if k.lod < 2:
        with k.use(mat):
            s8.frame(k, op, 0.2, 0.06)
            s8.strip(k, w + 0.62, x, z - 0.2, 0.14, 0.14)
        if hood:
            with k.use(hood):
                s8.strip(k, w + 0.95, x, z + h + 0.38, 0.17, 0.17)
    return op


def shutters(k, x, z, w, h):
    """Outer sashes that stand open at right angles to the wall."""
    if k.lod:
        return
    with k.use("wood"), k.nocollide():
        for s in (-1, 1):
            u = x + s * (w / 2 + 0.04)
            for a in (-0.06, -0.52):
                k.box(0.04, 0.06, h, u, a, z)
            for t in (0.0, 0.5, 0.97):
                k.box(0.04, 0.46, 0.06, u, -0.29, z + t * (h - 0.03))


def front(k):
    """Side to the square: five windows with half-round fields of leaves above and carved panels below, gate and shop door behind steps, the hedgehog."""
    up = [window(k, x, 5.4, 1.08, 2.0) for x in AXES]
    gate, shop = rect(GATE, 0.8, 2.25, 3.0, "door"), rect(SHOP, 0.8, 1.15, 2.7, "door")
    L = 9.0
    if k.lod < 2:
        with k.use("blocks"):
            k.wall(1, 1, kb.pierced(k, up, 0.24) + [gate, shop], 0.4, outline=shapely.box(-L, FOOT, L, EAVE + 0.1), glass="dark", door="wood", reveal="stone")
    else:
        kb.window_wall(k, up, shapely.box(-L, FOOT, L, EAVE + 0.1), "blocks")
        with k.use("wood"):
            s14.sheet(k, gate[0], -0.05); s14.sheet(k, shop[0], -0.05)
        return
    with k.use("trim"):
        s8.strip(k, 2 * L, 0, 4.55, 0.3, 0.16)
    with k.use("base"):
        for a, b in ((-L, GATE - 1.5), (GATE + 1.5, SHOP - 0.95), (SHOP + 0.95, L)):
            s8.block(k, a, b, FOOT, 0.82, 0.05)
        for x, w in ((GATE, 1.75), (SHOP, 1.2)):
            s12.steps(k, x - w + 0.3, x + w - 0.3, -0.35, 0.8, 5, 0.33)
            k.box(2 * w - 0.6, 0.4, 0.2, x, -0.16, 0.6)
    with k.use("stone"):
        for o, w, d in ((gate, 0.36, 0.14), (shop, 0.24, 0.1)):
            a, b, c, e = o[0].bounds
            s8.relief(k, Polygon([(a - w, 0.8), (a, 0.8), (a, e), (c, e), (c, 0.8), (c + w, 0.8), (c + w, e + w), (a - w, e + w)]), d)
            s8.strip(k, c - a + 2 * w + 0.25, (a + c) / 2, e + w, 0.14, d + 0.1)
            if k.lod == 0:
                for s in (-1, 1):                                  # blocks at the foot, small brackets in the upper corners
                    u = (a if s < 0 else c)
                    s8.block(k, u + s * w / 2 - w / 2 - 0.03, u + s * w / 2 + w / 2 + 0.03, 0.8, 1.55, d + 0.05)
                    if w > 0.3:
                        k.face([(u, -d + 0.02, e), (u - s * 0.28, -d + 0.02, e), (u, -d + 0.02, e - 0.24)][::s])
    if k.lod:
        return
    with k.use("wood"):                                            # two leaves with three panels each
        for s in (-1, 1):
            for z0, z1 in ((0.95, 1.5), (1.65, 2.0), (2.15, 3.6)):
                s8.relief(k, shapely.box(GATE + s * 0.56 - 0.43, z0, GATE + s * 0.56 + 0.43, z1), 0.05, 0.4)
        for z0, z1 in ((0.95, 1.6), (1.75, 3.3)):
            s8.relief(k, shapely.box(SHOP - 0.43, z0, SHOP + 0.43, z1), 0.05, 0.4)
    for x in AXES:
        arch = [(x + 0.56 * math.cos(t), 7.72 + 0.56 * math.sin(t)) for t in np.linspace(0, math.pi, 10)]
        with k.use("trim"):
            s8.relief(k, Polygon(arch), 0.03)
            kb.palmette(k, x, 7.74, 0.42, 0.05, 7, -0.03, 170)
        with k.use("gold"):                                        # wreath of shells
            for i, t in enumerate(np.linspace(0.14, math.pi - 0.14, 8)):
                kb.boss(k, kb.oval(x + 0.55 * math.cos(t), 7.74 + 0.55 * math.sin(t), 0.12, 0.085, 6, t), 0.1, 0, 0.03)
        with k.use("stone"):
            s8.block(k, x - 0.72, x + 0.72, 7.63, 7.72, 0.1)
        if x != AXES[2]:
            with k.use("panel"):
                with k.at(x - 0.575, -0.05, 4.87):
                    s14.sheet(k, shapely.box(0, 0, 1.15, 0.36), 0)
            with k.use("stone"):
                s8.relief(k, shapely.box(x - 0.66, 4.85, x + 0.66, 5.25).difference(shapely.box(x - 0.575, 4.87, x + 0.575, 5.23)), 0.06)
    hedgehog(k, AXES[2] - 0.05, -0.16, 4.9)
    with k.use("trim"):                                            # leaves under the animal
        for s in (-1, 1):
            kb.stroke(k, [(AXES[2] - 0.05, 4.82), (AXES[2] + s * 0.35, 4.86), (AXES[2] + s * 0.62, 5.02)], 0.15, 0.16, 0, (1, 1, 0.3))
            kb.stroke(k, [(AXES[2] + s * 0.1, 4.72), (AXES[2] + s * 0.4, 4.7), (AXES[2] + s * 0.55, 4.8)], 0.12, 0.2, 0, (1, 1, 0.3))
    with k.use("base"):
        s8.block(k, 7.55, 8.75, 2.05, 2.75, 0.05)                 # plaque of 1866 and the one of the monument
        s8.block(k, 1.45, 1.9, 2.55, 3.05, 0.03)
    with k.use("iron"), k.nocollide():
        for x in (GATE - 1.35, SHOP - 0.85, SHOP + 0.85):
            k.tube([(x, -1.65, 0.0), (x, -1.65, 0.95), (x, -0.35, 1.7), (x, -0.35, 0.8)], 0.022, 4)


def hedgehog(k, x, y, z, size=1.0):
    """The animal seen from its side: a round back of spines, a small pointed head to the left."""
    with k.use("red"), k.at(x, y, z, scale=size):
        k.blobs([(0.02, 0, 0.17, 0.24, 0.12, 0.17), ("cap", -0.15, 0, 0.1, -0.33, -0.01, 0.05, 0.085, 0.03), (-0.12, -0.04, 0.02, 0.05, 0.05, 0.05), (0.14, -0.04, 0.02, 0.05, 0.05, 0.05)], 0.035, 0.5, 180)
        for i in range(5):
            for j in range(3):
                t, u = math.radians(25 + 28 * i), math.radians(18 + 32 * j)
                n = np.array([math.cos(t) * math.cos(u), -math.sin(u), math.sin(t) * math.cos(u)])
                p = np.array([0.03, 0, 0.16]) + n * [0.23, 0.11, 0.17]
                q = np.cross(n, [0, 1, 0.3]); q = q / np.linalg.norm(q) * 0.03
                k.face([p - q, p + q, p + n * 0.09]); k.face([p + q, p - q, p + n * 0.09])


def side(k, x0, x1, mat, upper, lower, frame="stone", hood=None, ground=0.0, doors=()):
    """Piece of a long side between x0 and x1 with two rows of windows; lower: (x, height of the sill, height)."""
    ops = [window(k, x, 5.7, 1.05, 1.75, frame, hood) for x in upper] + [window(k, x, z, 1.1, h, "trim" if mat == "white" and hood else frame) for x, z, h in lower]
    wall = shapely.box(x0, FOOT, x1, EAVE + 0.1)
    if k.lod < 2:
        with k.use(mat):
            k.wall(1, 1, kb.pierced(k, ops, 0.2) + list(doors), 0.3, outline=wall, glass="dark", door="dark", reveal="trim")
        with k.use("base"):
            cuts = shapely.union_all([d[0].buffer(0.02) for d in doors]) if doors else None
            p = shapely.box(x0, FOOT, x1, ground + 0.75)
            s8.relief(k, p.difference(cuts) if cuts else p, 0.05)
    else:
        kb.window_wall(k, ops, wall, mat)


def pipe(k, x):
    if k.lod == 0:
        with k.use("zinc"), k.nocollide():
            k.tube([(x, -0.3, EAVE + 0.1), (x, -0.1, EAVE - 0.5), (x, -0.1, 0.1)], 0.055, 5)


def tancsics(k, L):
    """Long side on Tancsics street: white with the piece of a medieval niche, ochre with painted blocks, white with two round-headed doors."""
    side(k, 0, 10.4, "white", (3.4, 8.5), ((3.5, 1.8, 1.85), (8.5, 1.8, 1.85)), hood="trim", ground=0.15)
    side(k, 10.4, 27.6, "ochre", (12.3, 15.6, 18.9, 22.2, 25.6), [(x, 1.7, 1.85) for x in (12.9, 16.0, 19.3, 22.6, 25.7)], "trim", "trim", 0.3)
    doors = [kb.round_top(k, x, 0.75, 1.55, 2.75, "door") for x in (35.4, 38.7)]
    side(k, 27.6, L, "white", (30.4, 35.0, 38.7), ((30.5, 1.9, 1.85),), hood="trim", ground=0.45, doors=doors)
    pipe(k, 10.1); pipe(k, L - 0.3)
    if k.lod:
        return
    with k.use("stone"):
        for o in doors:
            s8.frame(k, o, 0.16, 0.05)
        kb.hollow(k, 7.15, 5.6, 0.72, 1.85, "trim")
        s8.relief(k, Polygon([(6.75, 6.75), (6.8, 7.2), (7.15, 7.55), (7.5, 7.2), (7.55, 6.75), (7.4, 6.8), (7.3, 7.05), (7.15, 7.15), (7.0, 7.05), (6.9, 6.8)]), 0.05)
    with k.use("oak"):
        for o in doors:                                            # one leaf closed, one open against the wall
            x = o[0].centroid.x
            s14.sheet(k, o[0].intersection(shapely.box(x - 1, 0, x, 4)), 0.2)
            k.box(0.05, 0.75, 2.2, x + 0.8, -0.38, 0.8)
    with k.use("base"):
        s12.steps(k, 34.3, 39.8, -0.3, 0.75, 3, 0.33)
        k.box(5.5, 0.34, 0.5, 37.05, -0.15, 0.25)
    hx = 32.9                                                      # hanging sign of old: bracket, cushion, hedgehog
    with k.use("iron"), k.nocollide():
        k.beam((hx, 0, 4.35), (hx, -0.95, 4.35), 0.04, 0.04); k.beam((hx, 0, 5.6), (hx, -0.95, 4.37), 0.015, 0.015)
        k.box(0.16, 0.16, 0.3, hx, -0.3, 3.75)
    hedgehog(k, hx, -0.85, 4.02, 1.1)
    with k.use("red"):
        k.box(0.62, 0.34, 0.12, hx, -0.85, 3.88, bottom=True)


def fortuna(k, L):
    """Long side on Fortuna street: white, two rows of windows in flat stone frames."""
    side(k, 0, 16.1, "white", (2.1, 4.9, 8.6, 12.2, 14.6), [(x, 1.55, 1.6) for x in (1.8, 4.3, 6.9, 9.8, 12.3, 14.6)], ground=-0.15)
    side(k, 16.1, L, "white", (19.8, 22.9), [(x, 1.6, 1.6) for x in (19.8, 23.1)], ground=-0.1)
    pipe(k, 16.1)
    if k.lod == 0:
        shutters(k, 8.6, 5.7, 1.05, 1.75); shutters(k, 14.6, 5.7, 1.05, 1.75)
        with k.use("dark"):
            for x, z in ((3.1, -0.05), (13.5, -0.05), (18.3, 0.0)):   # cellar openings
                s8.block(k, x - 0.35, x + 0.35, z, z + 0.3, 0.06)


def wing_roof(k, a, b, w, gable):
    """Saddle over a wing whose outer wall runs from a to b (outside on the right hand), w metres deep; gable: the end that stands free, 0 at a or 1 at b."""
    with k.along(a, b) as L:
        o, h = 0.35, RIDGE - EAVE - 0.3
        g, z = h / (w / 2), EAVE + 0.3
        k.face([(0, -o, z - o * g), (L, -o, z - o * g), (L, w / 2, z + h), (0, w / 2, z + h)])
        k.face([(L, w + 0.1, z - 0.1 * g), (0, w + 0.1, z - 0.1 * g), (0, w / 2, z + h), (L, w / 2, z + h)])
        with k.use("white"):
            f = [(gable * L, 0, z), (gable * L, w, z), (gable * L, w / 2, z + h)]
            k.face(f); k.face(f[::-1])


def roofs(k):
    with k.use("tiles"):
        z, y1 = EAVE + 0.3, 15.0                                   # front block: hips to both streets, long slope back to the yard
        west, east = (lambda y: -9.0 - y * 0.281 - 0.4), (lambda y: 9.0 - y * 0.0866 + 0.4)
        r0, r1 = (-5.8, 4.7, RIDGE), (4.4, 4.7, RIDGE)
        a, b, c, d = (west(-0.4), -0.4, z), (east(-0.4), -0.4, z), (east(y1), y1, z), (west(y1), y1, z)
        k.face([a, b, r1, r0]); k.face([b, c, r1]); k.face([c, d, r0, r1]); k.face([d, a, r0])
        wing_roof(k, (8.6, 4.7), C, 7.9, 1)
        wing_roof(k, F, (-10.3, 4.7), 8.0, 0)
        with k.along(C, D) as L:                                   # low wing at the north end of the yard
            z = EAVE + 0.3
            k.face([(5, 0, z), (L, 0, z), (L, 2.9, z + 1.6), (5, 2.9, z + 1.6)]); k.face([(L, 5.8, z), (5, 5.8, z), (5, 2.9, z + 1.6), (L, 2.9, z + 1.6)])
            with k.use("white"):
                f = [(L, 0, z), (L, 5.8, z), (L, 2.9, z + 1.6)]
                k.face(f); k.face(f[::-1])
    with k.use("zinc"):
        k.flat([(-8.6, 22.0), (-4.1, 21.47), H, (-9.0, 25.3)], EAVE + 0.3)
    if k.lod == 2:
        return
    with k.use("brick"):
        for x, y, h in ((1.0, 5.2, 2.0), (3.6, 9.0, 2.2), (4.3, 12.0, 2.2), (2.6, 20.5, 2.0), (2.1, 29.5, 1.8), (-5.2, 5.0, 1.8), (-7.0, 9.8, 2.1), (-9.6, 15.0, 2.0), (-11.6, 20.5, 1.8)):
            k.box(0.55, 0.75, h + 1.0, x, y, RIDGE - 1.0)
            k.box(0.72, 0.92, 0.16, x, y, RIDGE + h - 0.35, bottom=True)
    if k.lod:
        return
    with k.along(B, C) as L:
        for x in (15.0, 21.0, 29.0, 36.0):
            eyelid(k, x)
    with k.along(F, A) as L:
        for x in (6.0, 13.0):
            eyelid(k, x)


def eyelid(k, x):
    """Small round-topped roof window of sheet metal."""
    with k.at(x, 1.1, EAVE + 0.95):
        p = Polygon([(-0.32, 0), (0.32, 0), *[(0.32 * math.cos(t), 0.4 + 0.32 * math.sin(t)) for t in np.linspace(0, math.pi, 7)]])
        with k.use("zinc"):
            s8.relief(k, p, 0.9, 0.9)
        with k.use("dark"):
            s14.sheet(k, p.buffer(-0.08), -0.01)


def eaves(k):
    with k.use("trim"):
        kb.eaves(k, [F, A, B, C], 0.44, 0.5, EAVE - 0.2)
        if k.lod == 0:
            s8.modillions(k, [A, B], step=0.62, w=0.2, d=0.3, h=0.2, z=EAVE - 0.34, inset=0.2)
            kb.soffit(k, [A, B], 0.3, EAVE - 0.14)
    if k.lod == 0:
        with k.use("zinc"), k.nocollide():                         # gutters
            for a, b in ((A, B), (B, C), (F, A)):
                with k.along(a, b) as L:
                    k.tube([(-0.2, -0.49, EAVE + 0.3), (L + 0.2, -0.49, EAVE + 0.3)], 0.07, 5)


def build(k):
    materials(k)
    kb.calm_walls(k)
    front(k)
    with k.along(B, C) as L:
        tancsics(k, L)
    with k.along(F, A) as L:
        fortuna(k, L)
    ring = [C, D, *YARD, F]
    with k.use("white"):                                           # yard and north ends
        for a, b in zip(ring[:-1], ring[1:]):
            with k.along(a, b) as L:
                k.face([(0, 0, FOOT), (L, 0, FOOT), (L, 0, EAVE + 0.3), (0, 0, EAVE + 0.3)])
    eaves(k)
    roofs(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("red_hedgehog_house", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w379070848"], rays=(56, 32, 24),
                  info={"name": "Vörös Sün-ház", "year": "1260 to 1810"})
