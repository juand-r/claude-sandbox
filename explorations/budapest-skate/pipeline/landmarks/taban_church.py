"""Church of Saint Catherine in the Taban, Attila ut 11: built 1728 to 1736, new front 1753, burnt in 1810 and given its present helmet afterwards; pale yellow with white window frames.

Measured: outline from the map (front 19.7 m). Heights from photographs 01 of 2023 and 02 of 2021, solved together (3 and 4 pixels off): main cornice 13.4, cornices of the tower 21.85 and 30.1, gable 22.25,
ball 50.9, cross 53.2 m; places of all windows, niches and pillars of the front from the same cameras. Roof from the aerial photograph and from photograph 09 (ridge at 21 m).
Guessed: windows of the long sides (07 shows two of the south side, with the shape of those of the front), choir windows.

z = 0 lies 106.91 m above the sea; the place before the front is at -0.25 m.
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
from kit.kit import arched, preview, rect, segmental  # noqa: E402

E, N, FRONT, GROUND = 277.1, -625.7, 134.1, 106.91
Y0 = -20.8                                                         # plane of the front
XL, XR, XT = -11.95, 7.77, -5.3                                    # ends of the front, right edge of the tower
XM = 0.7                                                           # axis of gable, door and nave window
TX, TY, HALF = (XL + XT) / 2, Y0 + 3.33, 3.32                      # axis and half width of the tower
FOOT, BASE = -2.0, 1.36
CORN, TOP, OUT = 12.4, 13.4, 1.0                                   # main cornice
PILLARS = [(-11.9, -10.8), (-6.5, -5.35), (-2.74, -1.66), (3.1, 4.35), (6.8, 7.77)]
RIDGE = 21.0


def materials(k):
    """Painted plaster in good order, so its roughness stays below 0.7 (weathered() in web/src/world/models.js puts rain streaks on rougher walls)."""
    k.material("wall", "#dac897", rough=0.68, vary=0.05)
    k.material("trim", "#dfd0a4", rough=0.68, vary=0.05)
    k.material("white", "#d6d4cc", rough=0.68, vary=0.05)
    k.material("shadow", "#a49c84", rough=0.69, vary=0.06)
    k.material("statue", "#a79c8a", vary=0.2)
    k.material("glass", "#34383a", rough=0.15, kind="window", pattern="panes", size=(0.5, 0.6), line=0.05, color2="#4a3222", lit=0.3)
    k.material("louvre", "#372c26", pattern="planks", size=(3.0, 0.13), line=0.045, color2="#211915", vary=0.1)
    k.material("door", "#5a3c29", rough=0.6, pattern="planks", size=(0.3, 5.0), line=0.02, color2="#33211a", vary=0.1)
    k.material("tiles", "#a4563d", pattern="tiles", size=(0.2, 0.17), line=0.012, color2="#783b2b", vary=0.22)
    k.material("copper", "#5f8274", rough=0.65, pattern="seams", size=(0.5, 4.0), line=0.04, color2="#2b463d", vary=0.4)
    k.material("patina", "#2f4039", rough=0.65, pattern="seams", size=(0.5, 4.0), line=0.03, color2="#1f2d27", vary=0.3)   # where the rain does not reach
    k.material("spire", "#7fab98", rough=0.65, pattern="seams", size=(0.4, 4.0), line=0.03, color2="#55806f", vary=0.16)
    k.material("gold", "#b3924a", rough=0.35, metal=0.7)
    k.material("iron", "#2b2d2d", rough=0.5, metal=0.5)
    k.material("dial", "#dcdbd3", rough=0.5)
    k.material("hands", "#1f2224", rough=0.5)
    k.material("sheet", "#7d8280", rough=0.6, metal=0.3)
    k.material("bronze", "#6e4b36", rough=0.5, metal=0.4)


def scroll(k, s):
    """Raised band along the hollow wing of the gable that rolls up into a snail of two turns; s = -1 left, 1 right."""
    x, z = 6.68, 15.65
    if k.lod == 1:
        s8.relief(k, Polygon(s4.circle(XM + s * x, z, 0.95, 8)).difference(Polygon(s4.circle(XM + s * x, z, 0.7, 8))), 0.14)
    if k.lod:
        return
    line = [(5.35 - 1.85 * math.cos(t), 18.72 - 2.45 * math.sin(t)) for t in np.linspace(0.15, math.pi / 2 - 0.1, 6)]
    for i in range(27):
        a, q = math.radians(122 - 30 * i), 0.93 - 0.75 * i / 26
        line.append((x + q * math.cos(a), z + q * math.sin(a)))
    kb.stroke(k, [(XM + s * u, v) for u, v in line], 0.17, 0.16, 0, (1, 1, 0.8))
    kb.boss(k, kb.oval(XM + s * x, z, 0.14, 0.14, 7), 0.2)


def gable(k):
    """Wall over the nave: middle part with a round top, hollow wings that end in snails."""
    n = (10, 6, 3)[k.lod]
    wing = lambda s: [(XM + s * (5.35 - 1.85 * math.cos(t)), 18.9 - 2.45 * math.sin(t)) for t in np.linspace(0, math.pi / 2, n)] \
        + [(XM + s * (6.68 + 1.05 * math.sin(a)), 15.65 + 1.05 * math.cos(a)) for a in np.linspace(-0.6, math.pi * 0.62, n)] + [(XM + s * 7.05, 14.5), (XM + s * 7.05, TOP - 0.3)]
    crown = kb.arc_line(XM, 20.96, 3.95, 1.39, 10 if k.lod < 2 else 4)              # upper edge of the round moulding
    ring = Polygon([*wing(-1)[::-1], *crown, *wing(1)]).buffer(0)
    ring = ring.union(shapely.box(XM - 3.5, 14, XM + 3.5, 20.05))
    niche = arched(XM + 0.02, 14.95, 1.25, 3.65, "open")
    with k.use("wall"):
        if k.lod < 2:
            k.wall(1, 1, [niche], 0.3, outline=ring, reveal="white")
        else:
            s14.sheet(k, ring, 0.0)
        with k.at(yaw=180):
            s8.relief(k, shapely.affinity.scale(ring, -1, 1, origin=(0, 0)), 0.7)
    if k.lod < 2:
        kb.hollow(k, XM + 0.02, 14.95, 1.25, 3.65)
        kb.saint(k, XM + 0.02, 14.95, 2.35, more=[("cap", 0.3, -0.15, 0.1, 0.3, -0.15, 1.9, 0.025, 0.025), (-0.16, -0.22, 1.22, 0.1, 0.05, 0.13)])
        with k.use("white"):
            s8.frame(k, niche, 0.24, 0.1)
            if k.lod == 0:
                x = XM + 0.02
                s8.block(k, x - 0.13, x + 0.13, 18.55, 18.95, 0.17); s8.sill(k, x, 14.95, 1.9, 0.2, 0.13)
                for q in (-1, 1):
                    s8.block(k, x + q * 0.75 - 0.15, x + q * 0.75 + 0.15, 17.9, 18.2, 0.12)
    kb.capping(k, [(XM - 3.55, 0.6), (XM - 3.55, -0.12), (XM + 3.55, -0.12), (XM + 3.55, 0.6)], 0.45, 20.3)
    with k.use("trim"):
        for a, b, d in ((-3.5, -2.55, 0.24), (2.55, 3.5, 0.24), (-1.75, -1.05, 0.14), (1.1, 1.8, 0.14)):
            kb.plate(k, XM + a, XM + b, 14.3, 19.2, d)
            if k.lod == 0:                                         # capital and foot
                s8.block(k, XM + a - 0.07, XM + b + 0.07, 18.72, 18.84, d + 0.07); s8.block(k, XM + a - 0.12, XM + b + 0.12, 18.98, 19.2, d + 0.13); s8.block(k, XM + a - 0.07, XM + b + 0.07, 14.3, 14.55, d + 0.07)
                if abs(a + b) > 5:                                 # the ledge steps forward over the outer pillars
                    kb.step(k, XM + a - 0.05, XM + b + 0.05, 19.75, 0.55, 0.57, 0.14)
        kb.plate(k, XM - 3.5, XM + 3.5, 19.2, 19.6, 0.26)
        kb.plate(k, XM - 7.05, XM + 7.05, TOP - 0.2, 14.3, 0.1)
        kb.eaves(k, [(XM - 3.55, 0.6), (XM - 3.55, -0.12), (XM + 3.55, -0.12), (XM + 3.55, 0.6)], 0.45, 0.55, 19.75)
        curve = kb.arc_line(XM, 20.3, 3.95, 1.55, (10, 6, 4)[k.lod])
        s14.moulding(k, curve, [(0, 0), (0.35, 0.1), (0.6, 0.3), (0.6, 0.42), (0, 0.5)] if k.lod == 0 else [(0, 0), (0.6, 0.42), (0, 0.5)])
        for s in (-1, 1):
            scroll(k, s)
    if k.lod < 2:
        with k.use("statue"):
            k.box(0.55, 0.5, 0.35, XM, 0.0, 22.2)
            s4.cross(k, 1.9, "statue", XM, 0.0, 22.5, t=0.26)


def framed_niche(k, x):
    """Niche with a saint, white frame with ears and a small gable."""
    op = arched(x, 6.45, 1.02, 2.65, "open")
    if k.lod < 2:
        kb.hollow(k, x, 6.45, 1.02, 2.65)
        kb.saint(k, x, 6.45, 1.85, foot=0.3, more=kb.CHILD if x < 0 else [("cap", 0.28, -0.18, 0.5, 0.28, -0.18, 1.7, 0.025, 0.025), ("cap", -0.1, -0.2, 1.2, -0.2, -0.25, 1.45, 0.05, 0.04)])
        if k.lod == 0:
            with k.use("white"):                                   # ears of the frame, three drops below the sill, moulding of the gable
                for s in (-1, 1):
                    s8.block(k, x + s * 0.8 - 0.1, x + s * 0.8 + 0.1, 8.55, 9.25, 0.13); s8.block(k, x + s * 0.62 - 0.1, x + s * 0.62 + 0.1, 6.0, 6.3, 0.11)
                s8.block(k, x - 0.1, x + 0.1, 9.05, 9.35, 0.17)
                kb.boss(k, kb.oval(x, 9.9, 0.16, 0.13, 6), 0.08, -0.1)
        with k.use("white"):
            s8.frame(k, op, 0.24, 0.1)
            s8.sill(k, x, 6.45, 1.75, 0.2, 0.15)
            s8.block(k, x - 0.8, x + 0.8, 9.25, 9.6, 0.1)
            s8.hood(k, x, 9.6, 1.8, "triangle", 0.28, 0.13, 0.5)
    else:
        with k.use("white"):
            k.face([(x - 0.8, -0.06, 6.3), (x + 0.8, -0.06, 6.3), (x + 0.8, -0.06, 9.7), (x - 0.8, -0.06, 9.7)])
        with k.use("shadow"):
            k.face([(x - 0.5, -0.08, 6.5), (x + 0.5, -0.08, 6.5), (x + 0.5, -0.08, 8.9), (x - 0.5, -0.08, 8.9)])
    return op


def window(k, x, z=6.4, h=3.15, w=1.45):
    """White frame of an upper window with keystone and a sill on two small feet."""
    if k.lod == 2:
        return
    with k.use("white"):
        s8.frame(k, segmental(x, z, w, h, 0.3), 0.27, 0.1)
        s8.sill(k, x, z, w + 0.95, 0.2, 0.15)
        for s in (-1, 1):
            s8.block(k, x + s * w * 0.55 - 0.12, x + s * w * 0.55 + 0.12, z - 0.42, z - 0.15, 0.1)
        if k.lod == 0:
            s8.block(k, x - 0.14, x + 0.14, z + h - 0.05, z + h + 0.4, 0.15)
            for s in (-1, 1):                                      # ears
                s8.block(k, x + s * (w / 2 + 0.31) - 0.07, x + s * (w / 2 + 0.31) + 0.07, z + h - 0.75, z + h - 0.3, 0.13)
            s14.moulding(k, [(x - w / 2 - 0.3, z + h - 0.02), (x - w / 4, z + h + 0.2), (x, z + h + 0.28), (x + w / 4, z + h + 0.2), (x + w / 2 + 0.3, z + h - 0.02)], [(0.08, 0), (0.19, 0.05), (0.19, 0.11), (0, 0.13)])


def facade(k):
    with k.at(0, Y0, 0):
        w1, w2 = segmental(-8.83, 6.4, 1.45, 3.15, 0.3), segmental(XM, 6.4, 1.43, 3.1, 0.3)
        door = segmental(XM, -1.2, 2.12, 4.5, 0.42, "door")
        low = segmental(-8.8, 2.25, 1.5, 0.95, 0.22)
        n1, n2 = framed_niche(k, -4.05), framed_niche(k, 5.64)
        with k.use("wall"):
            k.wall(1, 1, [(w1[0], "open")] + kb.pierced(k, [w2], 0.32, "glass") + [door] + kb.pierced(k, [low], 0.32, "glass") + ([n1, n2] if k.lod < 2 else []), 0.32, outline=shapely.box(XL, FOOT, XR, TOP - 0.05), reveal="white")
        kb.sash(k, w2, 0.31, "bronze", 0.11, 0.07, (XM,), (8.3,)); kb.sash(k, low, 0.31, "bronze", 0.08, 0.05)
        shutter(k, w1)
        window(k, -8.83); window(k, XM)
        if k.lod == 0:                                             # leaves of the door with fields, lanterns on both sides, notice board
            with k.use("door"), k.at(0, 0.3, 0):
                s8.block(k, XM - 0.06, XM + 0.06, -1.0, 3.25, 0.09)
                for s in (-1, 1):
                    for z0, z1 in ((-0.95, 0.15), (0.35, 1.7), (1.9, 2.75)):
                        kb.boss(k, [(XM + s * 0.53 - 0.38, z0), (XM + s * 0.53 + 0.38, z0), (XM + s * 0.53 + 0.38, z1), (XM + s * 0.53 - 0.38, z1)], 0.09, 0, 0.03)
            for s in (-1, 1):
                kb.lantern(k, XM + s * 1.95, 2.3)
            with k.use("white"):
                s8.block(k, XM - 0.16, XM + 0.16, 3.2, 3.85, 0.22)
                s14.moulding(k, [(XM - 1.5, 3.05), (XM - 1.1, 3.35), (XM, 3.75), (XM + 1.1, 3.35), (XM + 1.5, 3.05)], [(0.1, 0), (0.28, 0.06), (0.28, 0.14), (0, 0.17)])
            with k.use("iron"):                                    # grille of the low window
                for i in range(5):
                    k.beam((-9.4 + 0.3 * i, 0.12, 2.25), (-9.4 + 0.3 * i, 0.12, 3.15), 0.03)
                k.beam((-9.5, 0.12, 2.7), (-8.05, 0.12, 2.7), 0.03)
        with k.use("white"):
            s8.frame(k, door, 0.42, 0.14)
            s8.frame(k, low, 0.24, 0.09)
            if k.lod < 2:
                s8.sill(k, -8.8, 2.25, 2.1, 0.18, 0.14)
        with k.use("trim"):
            for a, b in PILLARS:
                pillar(k, a, b)
            for a, b in ((XL, XM - 1.5), (XM + 1.5, XR)):
                kb.plate(k, a, b, FOOT, BASE - 0.05, 0.1)
            kb.plate(k, XL, XR, 11.8, CORN + 0.05, 0.12)
        gable(k)
        if k.lod < 2:                                              # stone cross with Mary, dated 1806
            with k.at(-4.0, -0.75, 0), k.use("statue"):
                k.box(1.7, 1.2, 0.3, 0, 0, -0.45); k.box(0.95, 0.75, 1.55, 0, 0, -0.15); k.box(1.1, 0.9, 0.18, 0, 0, 1.4, bottom=True)
                if k.lod == 0:
                    kb.panel(k, -0.33, 0.33, 0.0, 1.15, 0.06, 0.4)
                k.box(0.32, 0.26, 3.9, 0, 0.12, 1.55); k.box(1.7, 0.26, 0.36, 0, 0.12, 4.5, bottom=True)
                kb.crucified(k, 1.75, 0, -0.12, 3.05)
                with k.nocollide():
                    kb.figure(k, 1.65, 0, -0.2, 1.58, 0, "robe", kb.CLOAK, 0.05, 620)
                if k.lod == 0:
                    kb.halo(k, 0, 3.2, 0.2, -0.12, "iron")
                    s8.relief(k, [(-0.14, 5.05), (0.14, 5.05), (0.14, 5.3), (0, 5.38), (-0.14, 5.3)], 0.05, -0.01)


def shutter(k, op):
    """Two leaves of boards in a brown frame."""
    with k.use("louvre"), k.at(0, 0.28 if k.lod == 0 else -0.015, 0):
        s8.relief(k, Polygon(op[0]).buffer(-0.02), 0.01)
    x0, z0, x1, z1 = op[0].bounds
    kb.sash(k, op, 0.27, "bronze", 0.1, 0.06, ((x0 + x1) / 2,), (z0 + (z1 - z0) * 0.36, z0 + (z1 - z0) * 0.7))


def pillar(k, a, b, top=11.8):
    kb.plate(k, a, b, BASE, top, 0.18)
    if k.lod == 2:
        return
    lo, hi = a - 0.12 * (a > XL + 0.2), b + 0.12 * (b < XR)
    s8.block(k, lo, hi, FOOT, BASE - 0.12, 0.24); s8.block(k, lo, hi, BASE - 0.12, BASE + 0.12, 0.3)
    s8.block(k, lo, hi, 11.2, 11.36, 0.25); s8.block(k, lo, hi, 11.55, 11.8, 0.34)
    s8.block(k, a, b, 11.8, CORN, 0.17)
    kb.step(k, a - 0.05 * (a > XL + 0.2), b + 0.05 * (b < XR), CORN, TOP - CORN, OUT)


def tower(k):
    """Tower over the left end of the front, all four sides alike above the main cornice."""
    sq = lambda h: [(-h, -h), (h, -h), (h, h), (-h, h)]
    with k.at(TX, TY, 0):
        for i in range(4):
            with k.at(yaw=90 * i):
                with k.at(0, -3.2, 0):
                    op, x = rect(-0.2 if i == 0 else 0, 15.7, 1.5, 3.25), -0.2 if i == 0 else 0
                    kb.storey(k, 3.2, 14.6, 21.05, op, 20.35, shapely.box(-3.2, TOP - 0.4, 3.2, 21.7), "wall", "trim", "white")
                    kb.sash(k, op, 0.29, "bronze", 0.09, 0.06, (x,), (17.3,))
                    if k.lod == 0:
                        with k.use("white"):                       # ears, sill with two drops
                            s8.sill(k, x, 15.7, 2.5, 0.22, 0.15)
                            for s in (-1, 1):
                                s8.block(k, x + s * 1.1 - 0.09, x + s * 1.1 + 0.09, 18.3, 18.95, 0.12); s8.block(k, x + s * 0.8 - 0.12, x + s * 0.8 + 0.12, 15.25, 15.55, 0.1)
                    with k.use("trim"):
                        kb.plate(k, -3.2, 3.2, TOP - 0.1, 14.6, 0.12)
                with k.at(0, -3.1, 0):
                    top = kb.arc_line(0, 29.4, 1.5, 0.95, 8 if k.lod < 2 else 4)
                    kb.storey(k, 3.1, 22.7, 29.2, kb.round_top(k, 0, 23.75, 1.6, 3.25), 28.4, Polygon([(-3.1, 21.7), (3.1, 21.7), (3.1, 29.4), *top[::-1], (-3.1, 29.4)]), "wall", "trim", "white", rail=(22.75, 23.85), gap=1.15)
                    kb.sash(k, kb.round_top(k, 0, 23.75, 1.6, 3.25), 0.29, "bronze", 0.09, 0.06, (0,), (25.3,))
                    with k.use("trim"):
                        kb.plate(k, -3.1, 3.1, 21.7, 22.7, 0.12)
                        kb.clock_cornice(k, 3.1, 29.2, 0.92, 0.42, 1.5, 0.95)
                    if k.lod < 2:
                        s14.clock(k, 0, 28.9, 0.92, -0.05, "dial", "hands", hour=8.6)
                        with k.use("white"):
                            s8.relief(k, Polygon(s4.circle(0, 28.9, 1.04, 14)).difference(Polygon(s4.circle(0, 28.9, 0.92, 14))), 0.1)
        with k.use("trim"):
            kb.eaves(k, sq(3.2), 0.5, 0.85, 21.0, closed=True)
            if k.lod == 0:                                         # steps forward over the corner pillars
                for i in range(4):
                    with k.at(yaw=90 * i), k.at(0, -3.2, 0):
                        kb.breaks(k, 3.2, 0.95, 21.0, 0.85, 0.5)
            k.flat(sq(3.7), 21.86)
        kb.capping(k, sq(3.2), 0.5, 21.86, True)
        with k.use("copper"):
            if k.lod < 2:
                with k.use("patina"):
                    s14.square_turn(k, [(2.75, 30.3), (2.3, 30.9), (2.05, 31.7), (1.98, 32.7)], 0.22)
                    s14.square_turn(k, [(2.1, 32.85), (2.5, 33.05), (2.8, 33.4), (2.93, 33.8)], 0.22)
                    s14.square_turn(k, [(1.55, 36.55), (1.48, 36.9), (1.3, 37.1), (1.3, 40.2), (1.75, 40.5), (1.75, 40.8), (1.2, 41.15)], 0.25)
                with k.use("spire"):                               # pale line where the water drips
                    s14.square_turn(k, [(1.98, 32.7), (2.16, 32.72), (2.1, 32.86)], 0.22)
                s14.square_turn(k, [(2.93, 33.8), (2.97, 34.25), (2.92, 34.75), (2.74, 35.25), (2.42, 35.7), (1.95, 36.08), (1.66, 36.25), (1.62, 36.5), (1.55, 36.55)], 0.22)
                for i in range(4):
                    with k.at(yaw=90 * i), k.use("louvre"), k.at(0, -1.31, 0):
                        s8.relief(k, rect(0, 37.5, 1.05, 2.3)[0], 0.01)
                    if k.lod == 0:
                        with k.at(yaw=90 * i), k.use("patina"):    # corner posts and small gable of the lantern
                            with k.at(0, -1.3, 0):
                                for e in (-1, 1):
                                    s8.block(k, e * 0.82 - 0.14, e * 0.82 + 0.14, 37.1, 40.2, 0.08)
                            s8.relief(k, [(-1.25, 40.8), (1.25, 40.8), (0, 41.5)], 0.12, -1.62)
                        with k.at(yaw=90 * i):                     # raised seams on the bulge
                            for x in (-0.9, 0.0, 0.9):
                                k.tube([(x, -2.6, 33.12), (x, -2.94, 33.8), (x, -2.98, 34.25), (x, -2.93, 34.75), (x * 0.95, -2.75, 35.25), (x * 0.85, -2.43, 35.72), (x * 0.7, -1.96, 36.09)], 0.05, 4, caps=False)
            else:
                k.frustum(sq(2.75), 2.8, 0.73, z=30.1, top=False)
                k.frustum(sq(2.0), 1.3, 1.47, z=32.9, top=False); k.frustum(sq(2.94), 2.2, 0.46, z=34.2, top=True)
                k.prism(sq(1.3), 36.4, 40.8, top=True)
                if k.lod == 0:                                     # ledges and frames of the lantern, folds at the foot of the point
                    for z, out in ((40.35, 1.52), (37.1, 1.5)):
                        k.sweep([(0, 0), (0.14, 0.04), (0.14, 0.12), (0, 0.18)], sq(out), closed=True, z=z)
                    for i in range(4):
                        with k.at(yaw=90 * i), k.at(0, -1.31, 0):
                            s8.relief(k, arched(0, 37.3, 1.25, 2.75)[0].difference(arched(0, 37.4, 1.0, 2.5)[0]), 0.08)
                            for s in (-1, 1):
                                s8.block(k, s * 1.12 - 0.12, s * 1.12 + 0.12, 37.1, 40.3, 0.08)
        with k.use("spire"):
            if k.lod < 2:
                s14.square_turn(k, [(1.45, 41.0), (1.02, 41.45), (0.86, 41.9), (0.92, 42.0), (0.92, 42.15), (0.78, 42.3), (0.2, 48.9)], 0.3)
                k.lathe([(0.2, 48.8), (0.36, 49.2), (0.36, 49.6), (0.14, 49.9), (0.1, 50.4)], 8 if k.lod == 0 else 5)
                with k.use("bronze"):
                    k.sphere(0.62, z=50.9, n=10 if k.lod == 0 else 5)
            else:
                k.pyramid(sq(1.0), 8.8, z=40.8)
        if k.lod < 2:
            s4.cross(k, 1.75, "gold", 0, 0, 51.45, t=0.12)


def body(k):
    ring = [(XL, -14.1), (XL, Y0), (XR, Y0), (7.95, -12.17), (7.81, 12.07), (6.8, 12.08), (6.76, 21.15), (5.78, 22.67), (4.27, 24.0), (2.9, 24.7), (0.69, 25.14), (-1.31, 24.92), (-3.16, 24.13), (-4.47, 23.1), (-5.52, 21.74),
            (-6.1, 12.43), (-6.99, 12.5), (-6.69, -14.13)]
    if k.lod == 2:
        ring = [p for i, p in enumerate(ring) if i not in (7, 9, 11, 13)]
    n = len(ring)
    for i in [0] + list(range(2, n)):
        a, b = ring[i], ring[(i + 1) % n]
        L0 = math.dist(a, b)
        ops, own = [], []
        if i == 0:
            own = [3.35]
        elif L0 > 20:
            own = [L0 * (j + 0.5) / 5 for j in range(5)]
        elif L0 > 8 and i > 3:
            own = [L0 / 2]
        with k.along(a, b) as L:
            ops = [segmental(x, 6.4, 1.45, 3.15, 0.3) if k.lod < 2 else rect(x, 6.4, 1.45, 3.0) for x in own]
            with k.use("wall"):
                k.wall(1, 1, [(o[0], "open") for o in ops] if i == 0 else kb.pierced(k, ops, 0.32, "glass"), 0.32, outline=shapely.box(0, FOOT, L, TOP - 0.05), reveal="white")
            for x, o in zip(own, ops) if i else ():
                kb.sash(k, o, 0.31, "bronze", 0.11, 0.07, (x,), (8.3,))
            if i == 0:
                shutter(k, ops[0])
            for x in own:
                window(k, x)
            with k.use("trim"):
                if L0 > 5:
                    kb.plate(k, 0, L, FOOT, BASE - 0.05, 0.1)
                    for x in ([0.55, L - 0.55] if L0 < 20 else [L * j / 5 for j in range(1, 5)]) if k.lod < 2 else ():
                        s8.block(k, x - 0.5, x + 0.5, BASE, CORN, 0.16)
    with k.use("trim"):
        kb.eaves(k, [(-6.69, -14.13), (XL, -14.1), (XL, Y0), (XR, Y0), (7.95, -12.17), (7.95, -11.0)], OUT, TOP - CORN, CORN)
        kb.eaves(k, ring[3:] if k.lod < 2 else ring[3:], 0.5, 0.6, TOP - 0.65)
    kb.capping(k, [(-6.69, -14.13), (XL, -14.1), (XL, Y0), (XR, Y0), (7.95, -12.17), (7.95, -11.0)], OUT, TOP)
    e = TOP - 0.06
    o = 0.48
    p, q = (0.55, Y0 + 0.65, RIDGE), (0.3, 16.6, RIDGE)
    eaves = [(8.35, Y0 + 0.65), (8.3, 12.6), (7.3, 12.6), (7.25, 21.3), (6.1, 23.0), (4.5, 24.45), (0.7, 25.65), (-3.4, 24.55), (-4.85, 23.4), (-6.0, 21.9), (-6.6, 12.95), (-7.45, 13.0), (-7.2, Y0 + 0.65)]
    with k.use("tiles"):
        c = (0.35, 12.8, RIDGE)
        k.face([(*eaves[0], e), (*eaves[1], e), c, p]); k.face([(*eaves[11], e), (*eaves[12], e), p, c])
        k.face([(*eaves[2], e), (*eaves[3], e), q, c]); k.face([(*eaves[9], e), (*eaves[10], e), c, q])
        k.face([(*eaves[1], e), (*eaves[2], e), c]); k.face([(*eaves[10], e), (*eaves[11], e), c])
        for i in range(3, 9):
            k.face([(*eaves[i], e), (*eaves[i + 1], e), q])
        if k.lod == 0:
            k.tube([(p[0], p[1], RIDGE + 0.03), (c[0], c[1], RIDGE + 0.03), (q[0], q[1], RIDGE + 0.03)], 0.14, 5, caps=False)
            for a in (*eaves[3:10],):                              # tiles along the hips of the choir
                k.tube([(*a, e + 0.05), (q[0], q[1], RIDGE)], 0.1, 4, caps=False)
            for s, x0 in ((1, 8.3), (-1, -7.35)):                  # two roof windows and a row of snow guards on each side
                for y in (-8.0, 4.0):
                    t = 0.3
                    x, z = x0 + (p[0] - x0) * t, e + (RIDGE - e) * t
                    with k.use("sheet"), k.at(x, y, z, yaw=90 * s):
                        k.box(0.9, 1.1, 0.35, 0, 0.1, -0.1)
                for j in range(30):
                    y, t = -18.5 + 1.03 * j, 0.1
                    x, z = x0 + (p[0] - x0) * t, e + (RIDGE - e) * t
                    with k.use("iron"):
                        g = [(x, y - 0.08, z), (x, y + 0.08, z), (x, y, z + 0.2)]
                        k.face(g if s > 0 else g[::-1])
    kb.lightning(k, [(q[0], q[1], RIDGE)], 1.6)
    with k.use("wall"):                                            # end wall of the roof behind the gable
        k.face([(eaves[12][0], Y0 + 0.66, e), (eaves[0][0], Y0 + 0.66, e), p])
    with k.use("copper"):                                          # lids over the main cornice
        k.flat([(XT - 0.4, Y0 + 0.03), (8.8, Y0 + 0.03), (8.8, Y0 + 0.75), (XT - 0.4, Y0 + 0.75)], TOP + 0.01)
        k.flat([(XL - 1.0, Y0 - 0.98), (8.75, Y0 - 0.98), (8.75, Y0 + 0.03), (XL - 1.0, Y0 + 0.03)], TOP + 0.005)
        k.flat([(XL - 1.0, Y0 + 0.03), (XT - 0.3, Y0 + 0.03), (XT - 0.3, -13.2), (XL - 1.0, -13.2)], TOP + 0.005)


def build(k):
    materials(k)
    kb.calm_walls(k)
    facade(k)
    body(k)
    tower(k)
    k.lamp(XM - 1.7, Y0 - 0.5, 2.6, 7); k.lamp(XM + 1.7, Y0 - 0.5, 2.6, 7)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(700, 860), views=[
            ((-18.3, -62.5, 1.0), (-3, -20.8, 23), 58), ((-21.9, -49.7, 1.3), (-3, -20.8, 6), 36), ((-60, -25, 1.5), (-5, -8, 20), 56),
            ((-14, -40, 2), (-6, -20.8, 26), 40), ((50, 60, 45), (0, 0, 16), 40), ((-50, 45, 50), (-2, 0, 18), 45)])
    else:
        s8.export("taban_church", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w26469311"], rays=(56, 32, 24),
                  info={"name": "Alexandriai Szent Katalin Church (Tabán)", "year": "1736"})
