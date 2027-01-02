"""Franciscan church of the Inner City, Ferenciek tere 9 (1727-1758; helmet of the tower by Ferenc Wieser, 1863): baroque front with a wave in the main cornice, gable with scrolls, tower of stone at the back.

Sources: outline from the map (w24324325): front 21.6 m, side along Kossuth Lajos utca 40.7 m. Heights and widths from two photographs solved together (Dguendel, 26 October 2024, 01, from the square;
hakan kozan, 17 May 2015, 08, from the corner): plinth 1.5, moulding of the pedestals 5.6, main cornice 17.9 (19.0 in the middle), upper cornice 26.4, tip of the gable 29.5, ridge 28.3 m;
the two agree within half a metre. Tower: rays of four photographs meet near x = 5, y = 36 (within two metres); cornice 37.3, lantern 39.5 to 47, foot of the spire 50.7, ball 57.9, cross 61.0 m.
Forms of the tower: Yair Haklai, 25 September 2026 (07) and Dguendel 2007 (02). Portal: Dguendel 2024 (05).
The roof ends with a straight gable at the back (08). Guessed: the walls towards the convent and at the back, the lower part of the tower; the relief of the flood of 1838 and all statues are only free sketches.

Frame: origin in the middle of the front, which lies in y = 0 and looks to -y (west, towards the square); the side to Kossuth Lajos utca is x = -10.8.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely import unary_union
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

ID = "w24324325"
E, N, FRONT = 1206.801, -530.175, 247.7
HALF, LONG = 10.8, 40.7
P0, P1, CAP, ENT, C1 = 1.5, 5.6, 14.7, 15.15, 17.9                  # plinth, top of the pedestals, capitals, architrave, main cornice
C2, TIP, RIDGE, EAVE = 26.4, 29.5, 28.3, 17.6
TX, TY, T = 5.3, 36.9, 2.86                                         # middle and half width of the tower


def materials(k):
    k.material("wall", "#e0d8c9", rough=v.PAINT, vary=0.06)
    k.material("yellow", "#d8c499", rough=v.PAINT, vary=0.07)
    k.material("mould", "#ccb992", rough=v.PAINT, vary=0.08)
    k.material("plinth", "#a8a192", pattern="ashlar", size=(1.5, 0.75), line=0.02, color2="#857f72", vary=0.14)
    k.material("carved", "#b0a590", vary=0.18)
    k.material("folds", "#aea38e", vary=0.14, pattern="corrugated", size=(0.1, 1.0), strength=1.2)
    k.material("leafage", "#b5a98f", vary=0.12, pattern="carved", motif="leaves", size=(0.5, 1.0), color2="#62594a")
    k.material("garlands", "#b9ad93", vary=0.1, pattern="carved", motif="garland", size=(1.5, 1.0), color2="#857a66")
    k.material("relief", "#4b4a42", rough=0.55, metal=0.25, vary=0.2, pattern="carved", motif="scroll", size=(0.9, 1.0), color2="#23231f", strength=1.3)
    k.material("tower", "#aca28c", pattern="ashlar", size=(1.1, 0.5), line=0.02, color2="#81796a", vary=0.24)
    k.material("glass", "#474c4c", rough=0.14, kind="window", pattern="panes", size=(0.4, 0.55), color2="#24282a", line=0.035, lit=0.35)
    k.material("louvre", "#4b4138", pattern="planks", size=(5.0, 0.18), line=0.05, color2="#201b17", vary=0.12)
    k.material("door", "#40291f", rough=0.5, pattern="paving", size=(0.56, 0.95), line=0.06, color2="#2f1b15", vary=0.12)
    k.material("tiles", "#4f3e34", pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#3f3129", color3="#6b5345", vary=0.26)
    k.material("iron", "#2f2f2e", rough=0.5, metal=0.5, vary=0.1)
    k.material("gold", "#a98a3f", rough=0.42, metal=0.55, vary=0.12)
    k.material("bronze", "#5d594d", rough=0.55, metal=0.25, vary=0.2)
    k.material("sheet", "#6f726c", rough=0.6, metal=0.25, vary=0.14)


def wave(x, up=1.1, half=4.0):
    """The main cornice rises in the middle like a wave: how much higher it is at x."""
    q = min(1.0, abs(x) / half)
    return up * (0.5 + 0.5 * math.cos(math.pi * q)) if q < 1 else 0.0


def ribbon(x0, x1, z0, z1, n=16, up=1.1):
    """Band between the heights z0 and z1 that follows the wave."""
    xs = [x0, *np.linspace(-4.0, 4.0, n + 1), x1] if up else [x0, x1]
    return Polygon([(x, z0 + wave(x, up)) for x in xs] + [(x, z1 + wave(x, up)) for x in xs[::-1]])


def pilaster(k, x, w, z0, z1, d=0.18, foot=True):
    """Flat yellow pilaster; foot: with the high pedestal of the lower storey."""
    a = w / 2
    if k.lod == 2:
        with k.use("yellow"):
            v.plane(k, s8.box_poly(x - a, z0, x + a, z1), -0.08)
        return
    with k.use("yellow"):
        s8.block(k, x - a, x + a, (P1 if foot else z0), z1, d)
        if foot:
            s8.block(k, x - a * 1.22, x + a * 1.22, z0, P1 - 0.6, d + 0.14)
    if foot:
        with k.use("mould"):
            s8.block(k, x - a * 1.42, x + a * 1.42, P1 - 0.6, P1 - 0.38, d + 0.3); s8.block(k, x - a * 1.2, x + a * 1.2, P1 - 0.38, P1, d + 0.12)
            if not k.lod:
                s8.block(k, x - a * 1.3, x + a * 1.3, z0, z0 + 0.35, d + 0.22)


def hood(k, x, z, w, d=0.32, t=0.22, mat="mould"):
    """Curved hood with level ends over windows and niches."""
    if k.lod == 2:
        return
    a = w / 2
    n = 6 if not k.lod else 3
    c = [(x + a * 0.62 * math.cos(u), z + 0.42 * math.sin(u)) for u in np.linspace(math.pi, 0, n + 1)]
    lo = [(x - a, z), *c, (x + a, z)]
    with k.use(mat):
        s8.relief(k, Polygon(lo + [(p, q + t) for p, q in lo[::-1]]).buffer(0), d)


def crest(k, x, z, w, h, d=0.2):
    """Head in a carved frame with rolled ends, on the heads of the upper pilasters and as a shield."""
    if k.lod:
        return
    with k.use("carved"):
        s8.relief(k, [(x - w * 0.5, z + h * 0.42), (x - w * 0.42, z - h * 0.2), (x - w * 0.2, z - h * 0.5), (x + w * 0.2, z - h * 0.5), (x + w * 0.42, z - h * 0.2), (x + w * 0.5, z + h * 0.42), (x, z + h * 0.5)], d * 0.6)
        for q in (-1, 1):
            v.volute(k, x + q * w * 0.43, z + h * 0.42, w * 0.13, d + 0.05); v.volute(k, x + q * w * 0.36, z - h * 0.28, w * 0.11, d)
        v.mask(k, x, z + h * 0.02, w * 0.52, h * 0.56, d, drops=(0.16, 0.3, 0.16))


def niche(k, x, z, w, h):
    if k.lod:
        return
    o = v.arch(x, z, w, h, n=7)[0]
    s8.niche(k, x, z, w, h, "wall", n=6)
    with k.use("mould"):
        s8.relief(k, o.buffer(0.14, join_style="mitre").difference(o).intersection(s8.box_poly(x - 3, z, x + 3, z + h + 1)).simplify(0.02), 0.07)
        s8.block(k, x - w * 0.75, x + w * 0.75, z - 0.2, z, 0.25)


def front(k):
    """The front up to the main cornice."""
    mid = v.seg(0, 9.0, 2.4, 4.75, 0.35, "glass", 5)
    door = v.seg(0, 0.3, 2.25, 3.75, 0.4, "door", 5)
    lun = v.seg(0, 5.0, 2.2, 1.25, 0.6, "bronze", 5)
    low = [v.seg(s * 7.3, 2.95, 1.5, 2.3, 0.2, "glass", 4) for s in (-1, 1)]
    nn = [v.arch(s * 7.3, 9.35, 1.15, 2.65, "open", 7) for s in (-1, 1)] if not k.lod else []
    top = Polygon([(-HALF, v.FOOT), (HALF, v.FOOT), (HALF, C1)] + [(x, C1 + wave(x)) for x in np.linspace(4.0, -4.0, 13 if k.lod < 2 else 5)] + [(-HALF, C1)])
    # The fields beside the niches are walls of their own, with corners in the open between the pilasters and below the architrave: the light is baked at corners only, and in one large piece
    # all three corners of the triangle above a niche lay behind mouldings, so that it was black in the game.
    fields = [s8.box_poly(min(s * 5.16, s * 9.2), z0, max(s * 5.16, s * 9.2), z1) for s in (-1, 1) for z0, z1 in ((6.9, 13.75), (13.75, ENT - 0.1))] if not k.lod else []
    with k.use("wall"):
        v.wall(k, 0, 0, [mid, door, lun, *low], 0.4, outline=top.difference(unary_union(fields)))
        for q in fields:
            v.wall(k, 0, 0, nn, 0.4, outline=q)
    for s in (-1, 1):
        pilaster(k, s * 10.0, 1.45, P0, CAP); pilaster(k, s * 4.55, 1.1, P0, CAP)
        x = s * 7.3
        niche(k, x, 9.35, 1.15, 2.65)
        hood(k, x, 12.55, 2.2)
        v.figure(k, x, 0.1, 9.5, 2.15, "monk", s=s, tris=640)
        if not k.lod:
            with k.use("carved"):
                k.box(0.8, 0.6, 0.15, x, 0.1, 9.35)
            with k.use("mould"):                                    # keystone and imposts of the niche
                s8.relief(k, [(x - 0.14, 11.95), (x + 0.14, 11.95), (x + 0.24, 12.6), (x - 0.24, 12.6)], 0.16)
                for t in (-1, 1):
                    s8.block(k, x + t * 0.78 - 0.18, x + t * 0.78 + 0.18, 11.3, 11.52, 0.12)
        if not k.lod:                                               # thin frames of the fields
            with k.use("mould"):
                for q in (s8.box_poly(x - 1.85, 7.2, x + 1.85, 14.5), s8.box_poly(x - 1.75, 2.1, x + 1.75, 6.45)):
                    v.plane(k, q.difference(q.buffer(-0.07, join_style="mitre")), -0.03)
                o = low[0 if s < 0 else 1][0]
                s8.relief(k, o.buffer(0.24, join_style="mitre").difference(o), 0.09)
                s8.block(k, x - 1.1, x + 1.1, 2.55, 2.75, 0.2)
    with k.use("mould"):
        if not k.lod:
            o = mid[0]                                              # frame of the great window, its carved head, the shield above it
            s8.relief(k, o.buffer(0.32, join_style="mitre").difference(o), 0.14)
            s8.block(k, -1.65, 1.65, 8.45, 8.72, 0.34)
            for s in (-1, 1):
                s8.block(k, s * 1.5 - 0.2, s * 1.5 + 0.2, 13.4, 15.0, 0.22)
            v.plane(k, Polygon([(x, 14.55 + wave(x, 0.95)) for x in np.linspace(-3.85, 3.85, 15)] + [(x, 14.62 + wave(x, 0.95)) for x in np.linspace(3.85, -3.85, 15)]).buffer(0.001), -0.03)
    hood(k, 0, 15.05, 3.6, 0.45, 0.3)
    if not k.lod:
        with k.use("carved"):
            s8.relief(k, v.rounded(0, 14.35, 0.85, 0.95, 10), 0.34); s8.relief(k, v.rounded(0, 14.33, 0.5, 0.6, 8), 0.42)
            for q in (-1, 1):                                       # garlands from the shield of the window to its corners
                v.swag(k, q * 0.82, 14.45, 1.0, 0.2, 0.26, 0.26, ends=False, n=5, flat=False); v.volute(k, q * 0.42, 14.78, 0.14, 0.38)
            s8.relief(k, v.rounded(0, 16.55, 1.5, 1.85, 12), 0.72); s8.relief(k, v.rounded(0, 16.55, 1.0, 1.25, 10), 0.84)
            for q in (-1, 1):
                for dz, rr in ((0.72, 0.2), (0.05, 0.16), (-0.7, 0.18)):
                    v.volute(k, q * (0.62 if dz else 0.78), 16.55 + dz, rr, 0.86)
        with k.use("gold"):                                         # cross on the shield
            s8.block(k, -0.06, 0.06, 16.3, 17.05, 0.89); s8.block(k, -0.24, 0.24, 16.74, 16.86, 0.89)
    # entablature: three bands that follow the wave
    n = 16 if not k.lod else 8
    if k.lod < 2:
        with k.use("mould"):
            s8.relief(k, ribbon(-HALF - 0.12, HALF + 0.12, CAP, CAP + 0.18, n, 0.0), 0.3)
            s8.relief(k, ribbon(-HALF - 0.22, HALF + 0.22, ENT - 0.1, ENT + 0.25, n, 1.0), 0.32)
            s8.relief(k, ribbon(-HALF - 0.4, HALF + 0.4, 16.5, 16.95, n), 0.5)
            s8.relief(k, ribbon(-HALF - 0.75, HALF + 0.75, 16.95, 17.35, n), 0.85)
            s8.relief(k, ribbon(-HALF - 1.0, HALF + 1.0, 17.35, 17.75, n), 1.1)
        with k.use("yellow"):
            s8.relief(k, ribbon(-HALF - 0.1, HALF + 0.1, ENT + 0.25, 16.5, n), 0.2)
        with k.use("sheet"):                                        # sheet on the cornice
            xs = [-HALF - 1.0, *np.linspace(-4, 4, n + 1), HALF + 1.0]
            for a, b in zip(xs[:-1], xs[1:]):
                k.face([(a, -1.1, 17.76 + wave(a)), (b, -1.1, 17.76 + wave(b)), (b, 0, C1 + 0.05 + wave(b)), (a, 0, C1 + 0.05 + wave(a))])
            for x in (xs[0], xs[-1]):
                a = [(x, -1.1, 17.7), (x, 0, 17.7), (x, 0, C1 + 0.05)]
                k.face(a if x > 0 else a[::-1])
    else:
        with k.use("mould"):
            v.plane(k, ribbon(-HALF, HALF, 15.2, C1, 4), -0.12)
    with k.use("plinth"):
        if k.lod < 2:
            for a, b in ((-HALF, -3.6), (3.6, HALF)):
                s8.block(k, a - (0.14 if a < -5 else 0), b + (0.14 if b > 5 else 0), v.FOOT, P0, 0.32)


def portal(k):
    """Porch of stone: pairs of a column and a pilaster, cornice with a bow in the middle, three statues."""
    if k.lod == 2:
        with k.use("carved"):
            k.box(7.0, 0.9, 0.9, 0, -0.45, 5.4)
        return
    with k.use("carved"):
        for s in (-1, 1):
            k.box(2.05, 1.35, 1.3 - v.FOOT, s * 2.55, -0.67, v.FOOT)
            k.box(0.75, 0.55, 3.95, s * 1.95, -0.27, 1.3)
            with k.at(s * 2.9, -0.85, 1.3):
                k.lathe([(0.4, 0), (0.4, 0.12), (0.31, 0.24), (0.31, 1.2), (0.26, 3.3)] if not k.lod else [(0.31, 0), (0.26, 3.3)], 12 if not k.lod else 6, crease=40)
                if not k.lod:
                    with k.at(0, 0, 3.25):
                        k.lathe([(0.27, 0), (0.3, 0.3), (0.42, 0.58)], 8, crease=40); k.box(0.8, 0.8, 0.12, z=0.56, bottom=True)
                        for i in range(6):
                            with k.at(yaw=-100 + 40 * i), k.at(0, -0.27, 0.05):
                                s8._leaf(k, 0.24, 0.42, 0.14)
                    with k.at(-s * 0.95, 0.3, 3.25):
                        k.box(0.86, 0.62, 0.6, z=0.05, bottom=True)
                else:
                    k.box(0.7, 0.7, 0.6, z=3.2)
            k.box(2.2, 1.3, 0.7, s * 2.5, -0.65, 5.2, bottom=True)
        xs = np.linspace(-1, 1, 13 if not k.lod else 7)
        bow = [(1.55 * q, 5.55 + 0.75 * (0.5 + 0.5 * math.cos(math.pi * q))) for q in xs]
        s8.relief(k, Polygon(bow + [(x, z + 0.32) for x, z in bow[::-1]]), 0.6)
        s8.relief(k, Polygon([(-3.75, 5.9), *[(x, z + 0.32) for x, z in bow], (3.75, 5.9), (3.75, 6.2), *[(x, z + 0.72) for x, z in bow[::-1]], (-3.75, 6.2)]).buffer(0), 1.55)
        if not k.lod:
            o = v.seg(0, 0.3, 2.25, 3.75, 0.4, None, 5)[0]
            s8.relief(k, o.buffer(0.32, join_style="mitre").difference(o).intersection(s8.box_poly(-3, 0.3, 3, 6)), 0.16)
            for s in (-1, 1):
                s8.block(k, s * 1.3 - 0.24, s * 1.3 + 0.24, 0.3, 0.95, 0.24)
            with k.use("relief"):                                   # bronze relief in the half-round field
                v.plane(k, v.seg(0, 5.0, 2.2, 1.25, 0.6, None, 5)[0], 0.3, (-1.1, 5.02))
            for q in (-1, 1):                                       # leaves of the double capitals
                with k.use("leafage"):
                    v.carved(k, [(q * 1.95 - 0.42, -0.5), (q * 1.95 + 0.42, -0.5)], 4.62, 0.5, "leafage", 0.03)
            crest(k, 0, 4.45, 0.95, 1.05, 0.32)
        k.box(2.6, 1.0, 0.3 - v.FOOT, 0, -0.4, v.FOOT)
    v.figure(k, 0, -0.75, 7.55, 2.3, "madonna", tris=760)
    with k.use("carved"), k.nocollide():
        if k.lod < 2:
            k.sphere(0.36, 0, -0.75, 7.3, n=8 if not k.lod else 5); k.box(1.1, 0.7, 0.45, 0, -0.75, 6.68)
        for s in (-1, 1):
            k.box(0.7, 0.6, 0.3, s * 2.6, -0.75, 6.2) if not k.lod else None
    for s in (-1, 1):
        v.figure(k, s * 2.6, -0.75, 6.45, 2.0, "angel", -10 * s, s=s, tris=640)
    # crucifix of stone beside the right window
    if not k.lod:
        with k.use("carved"), k.at(8.35, -1.0, 0):
            k.box(1.5, 0.9, 1.1 - v.FOOT, 0, 0, v.FOOT); k.box(0.7, 0.5, 0.7, 0, 0, 1.1)
            k.box(0.28, 0.24, 4.9, 0, 0, 1.8); k.box(1.9, 0.22, 0.26, 0, 0, 5.55, bottom=True)
            with k.at(0, -0.14, 0):
                s8.relief(k, [(-0.13, 3.7), (0.13, 3.7), (0.2, 4.7), (0.24, 5.3), (0.75, 5.7), (0.72, 5.8), (0.12, 5.55), (0.1, 5.85), (-0.1, 5.85), (-0.12, 5.55), (-0.72, 5.8), (-0.75, 5.7), (-0.24, 5.3), (-0.2, 4.7)], 0.16)
        v.figure(k, 8.35, -1.5, 1.1, 1.55, "woman", tris=420)


def scroll():
    """Outline of the right half of the gable from the main cornice to the upper cornice."""
    return [(10.9, C1), (11.15, 18.4), (11.1, 19.3), (10.7, 19.85), (10.0, 20.0), (9.4, 20.15), (8.8, 20.6), (8.35, 21.3), (8.1, 22.0), (7.05, 22.1), (6.95, 22.6), (6.4, 23.3), (5.95, 24.1), (5.65, 25.1), (5.6, 25.6)]


def gable(k):
    """Curved gable with pilasters, niche, roundels, triangle with a sunburst, statues and urns."""
    side = scroll() if k.lod < 2 else scroll()[::3] + [scroll()[-1], (5.6, C2 + 0.3)]
    body = Polygon([(x, z) for x, z in side] + [(-x, z) for x, z in side[::-1]])
    foot = Polygon([(x, C1 - 0.2 + (wave(x) if abs(x) < 4 else 0)) for x in np.linspace(-11, 11, 23)] + [(11, C1 - 2), (-11, C1 - 2)])
    o = v.arch(0, 19.45, 1.45, 3.0, "open", 7)
    d = 1.1
    with k.use("wall"):
        v.wall(k, 0, 0, [o] if not k.lod else [], 0.4, outline=body.difference(foot).buffer(0))
        v.plane(k, body.union(s8.box_poly(-HALF, EAVE - 0.5, HALF, C1 + 0.2)), d, back=True)
        for s in (-1, 1) if k.lod < 2 else ():                      # ends of the wall between the cornices of front and side
            a = [(s * HALF, 0, 17.0), (s * HALF, d, 17.0), (s * HALF, d, C1 + 0.1), (s * HALF, 0, C1 + 0.1)]
            k.face(a if s > 0 else a[::-1])
    with k.use("sheet"):                                            # top of the curve
        for (x0, z0), (x1, z1) in zip(side[:-1], side[1:]):
            for s in (-1, 1):
                y = -0.12 if x0 < 9.9 and not k.lod else 0.0        # over the raised edge
                a = [(s * x0, y, z0), (s * x0, d, z0), (s * x1, d, z1), (s * x1, y, z1)]
                k.face(a if s > 0 else a[::-1])
    for s in (-1, 1):
        x = s * 4.7
        if k.lod < 2:
            with k.use("yellow"):
                s8.block(k, x - 0.52, x + 0.52, C1 + 0.05, 25.6, 0.16)
        if not k.lod:
            with k.use("carved"):
                crest(k, x, 24.75, 1.15, 1.5, 0.3)
            with k.use("mould"):                                    # scroll and raised edge
                e = v.rounded(s * 10.35, 18.95, 1.5, 1.25, 12)
                s8.relief(k, e.difference(e.buffer(-0.2)), 0.22); s8.relief(k, v.rounded(s * 10.35, 18.95, 0.72, 0.5, 8), 0.2)
                edge = [(q * s, z) for q, z in side[4:]]
                s8.relief(k, Polygon(edge + [(q * s - s * 0.3, z - 0.28) for q, z in side[4:][::-1]]).buffer(0), 0.12)
                q = [(5.55, C1 + 0.5), (9.6, C1 + 0.5), (8.9, 19.3), (8.0, 20.0), (7.3, 21.2), (6.2, 21.3), (5.55, 23.0)]
                p = Polygon([(s * a, b) for a, b in q])
                v.plane(k, p.difference(p.buffer(-0.08, join_style="mitre")), -0.03)
    if not k.lod:
        niche(k, 0, 19.45, 1.45, 3.0)
        v.figure(k, -0.1, 0.0, 19.75, 2.3, "saint", s=-1, tris=700)
        with k.use("carved"):
            k.box(0.2, 0.18, 2.9, 0.42, -0.35, 19.7); k.box(0.75, 0.16, 0.2, 0.42, -0.35, 21.9, bottom=True)
            for q, a, b, rr in ((-0.5, -0.25, 19.2, 0.36), (0.5, -0.25, 19.25, 0.34), (0.0, -0.4, 19.05, 0.4), (0.0, -0.2, 18.75, 0.32), (-0.75, -0.15, 19.45, 0.24), (0.78, -0.15, 19.5, 0.24)):
                k.sphere(rr, q, a, b, n=7, squash=0.8)              # clouds under the saint
        with k.use("mould"):
            q = Polygon([(-4.0, C1 + 0.45), *[(x, C1 + 0.4 + wave(x)) for x in np.linspace(-3.8, 3.8, 13)], (4.0, C1 + 0.45), (4.0, 25.2), (-4.0, 25.2)])
            v.plane(k, q.difference(q.buffer(-0.08, join_style="mitre")), -0.03)
        with k.use("louvre"):
            for x, z in ((-6.1, 18.95), (-2.35, 18.95), (2.35, 18.95), (6.1, 18.95)):
                v.plane(k, s8.box_poly(x - 0.12, z - 0.12, x + 0.12, z + 0.12), -0.03)
    hood(k, 0, 23.1, 2.7)
    # upper cornice and triangle
    p = [(-5.6, d), (-5.6, 0), (5.6, 0), (5.6, d)]
    with k.use("mould"):
        k.cornice(p, 0.75, 0.85, C2 - 0.85)
        w, z = 4.95 if k.lod < 2 else 5.6, C2 - 0.02
        if k.lod < 2:
            for s in (-1, 1):
                s8.relief(k, Polygon([(s * w, z), (s * w, z + 0.32), (0, TIP), (0, TIP - 0.55), (s * (w - 0.95), z)]).buffer(0), 0.55)
            k.box(1.0, 0.8, 0.55, 0, 0.1, TIP - 0.3)
    with k.use("wall"):
        v.plane(k, [(-w, z), (w, z), (w, z + 0.3), (0, TIP), (-w, z + 0.3)])
        v.plane(k, [(-w, z), (w, z), (w, z + 0.3), (0, TIP), (-w, z + 0.3)], d, back=True)
        if k.lod < 2:
            v.plane(k, [(-5.6, C2 - 0.86), (5.6, C2 - 0.86), (6.3, C2 - 0.1), (6.3, C2), (-6.3, C2), (-6.3, C2 - 0.1)], d, back=True)
    if k.lod == 2:
        with k.use("mould"):
            v.plane(k, s8.box_poly(-5.6, C2 - 0.86, 5.6, C2 + 0.02), -0.02); v.plane(k, s8.box_poly(-5.6, C2 - 0.86, 5.6, C2 + 0.02), d, back=True)
    with k.use("sheet"):
        k.flat([(-6.3, -0.7), (6.3, -0.7), (6.3, d), (-6.3, d)], C2) if k.lod < 2 else None
        for s in (-1, 1):
            a = [(s * w, -0.55 if k.lod < 2 else 0, z + 0.3), (s * w, d, z + 0.3), (0, d, TIP), (0, -0.55 if k.lod < 2 else 0, TIP)]
            k.face(a if s > 0 else a[::-1])
    if k.lod == 2:
        return
    if not k.lod:
        with k.use("gold"):                                         # eye in a sunburst
            for t in np.linspace(0, 2 * math.pi, 16, endpoint=False):
                r = 1.0 if round(t / (math.pi / 8)) % 2 == 0 else 0.7
                c = lambda a, q: (q * math.cos(a), 27.45 + q * 0.75 * math.sin(a))
                s8.relief(k, [c(t - 0.07, 0.3), c(t, r), c(t + 0.07, 0.3)][::1], 0.08) if math.sin(t) > -0.75 else None
        with k.use("iron"):
            v.iron_cross(k, 2.3, 0, 0.1, TIP + 0.2, 0.08)
    for s in (-1, 1):
        with k.use("mould"):
            k.box(0.9, 0.9, 0.4, s * 5.15, 0.2, C2); k.box(1.1, 0.9, 0.5, s * 10.2, 0.45, 19.6, bottom=True); k.box(0.9, 0.9, 0.35, s * 7.55, 0.45, 21.95, bottom=True)
        v.figure(k, s * 5.15, 0.2, C2 + 0.4, 2.45, "bishop", -8 * s, s=-s, tris=760)
        v.figure(k, s * 10.2, 0.45, 20.1, 2.45, "bishop" if s < 0 else "saint", -12 * s, s=s, tris=760)
        with k.use("carved"):
            v.vase(k, 1.85, s * 7.55, 0.45, 22.3)


def sides(k):
    """Long wall to Kossuth Lajos utca with two rows of windows and the relief of the flood; the other walls; roof."""
    with k.along((-HALF, LONG), (-HALF, 0)) as L:
        pos = [L - y for y in (6.3, 16.2, 25.7, 35.2)]
        up = [v.seg(x, 9.0, 1.65, 4.3, 0.3, "glass", 5) for x in pos]
        low = [v.seg(x, 3.8, 1.55, 3.0, 0.25, "glass", 4) for x in pos[1:]]
        with k.use("wall"):
            v.wall(k, L, (C1 - 0.8 if k.lod < 2 else EAVE + 0.64) - v.FOOT, up + low, 0.35, 0, v.FOOT)
        for y in (1.75, 11.4):
            pilaster(k, L - y, 1.5, P0, CAP)
        if k.lod < 2:
            with k.use("plinth"):
                v.course(k, [(0, 0), (L, 0)], v.FOOT, P0 - v.FOOT, 0.15)
            with k.use("mould"):
                s8.block(k, 0, L, CAP, CAP + 0.18, 0.25); s8.block(k, 0, L, 16.3, 16.7, 0.35)
                if not k.lod:
                    for o in up + low:
                        q = o[0]
                        s8.relief(k, q.buffer(0.26, join_style="mitre").difference(q), 0.09)
                        x0, z0, x1, z1 = q.bounds
                        s8.block(k, x0 - 0.42, x1 + 0.42, z0 - 0.42, z0 - 0.26, 0.2); s8.block(k, (x0 + x1) / 2 - 0.22, (x0 + x1) / 2 + 0.22, z1 - 0.05, z1 + 0.5, 0.18)
                    for y0, y1 in ((12.6, 20.6), (21.2, 30.2), (30.8, 40.2)):
                        a, b = L - y1, L - y0
                        q = s8.box_poly(a, 2.0, b, 14.5)
                        v.plane(k, q.difference(q.buffer(-0.07, join_style="mitre")), -0.03)
            x = L - 6.5                                             # relief of Miklós Wesselényi in his boat
            with k.use("carved"):
                s8.block(k, x - 2.75, x + 2.75, 2.75, 7.1, 0.3)
                if not k.lod:
                    s8.block(k, x - 2.95, x + 2.95, 7.1, 7.45, 0.45); s8.block(k, x - 2.0, x + 2.0, 2.2, 2.75, 0.35)
            with k.use("bronze"):
                v.plane(k, s8.box_poly(x - 2.35, 3.3, x + 2.35, 6.7), -0.33)
                if not k.lod:
                    with k.at(0, -0.33, 0):
                        s8.relief(k, [(x - 1.9, 4.3), (x - 1.5, 3.7), (x + 1.4, 3.7), (x + 2.0, 4.5), (x + 1.3, 4.25), (x - 1.3, 4.25)], 0.2)
                        for q, z, w, h in ((-1.2, 4.75, 0.5, 0.9), (-0.5, 5.0, 0.5, 1.4), (0.3, 5.05, 0.6, 1.6), (1.0, 4.7, 0.5, 0.9), (-1.7, 5.8, 0.7, 0.8), (1.7, 5.6, 0.6, 1.0)):
                            s8.relief(k, v.rounded(x + q, z, w, h, 7), 0.18)
        with k.use("mould"):
            k.cornice([(0, 0), (L + 0.9, 0)], 0.75, 0.9, 16.7) if k.lod < 2 else None
    with k.along((HALF, 0), (HALF, LONG)) as L, k.use("wall"):
        v.plane(k, s8.box_poly(0, v.FOOT, L, EAVE + 0.1))
        if k.lod < 2:
            with k.use("glass"):
                for y in (6.3, 16.2, 25.7):
                    v.plane(k, v.seg(y, 11.5, 1.65, 3.6, 0.3, None, 4)[0], -0.05, (0, 0), k.rng.random())
            with k.use("mould"):
                k.cornice([(0, 0), (L, 0)], 0.5, 0.5, EAVE - 0.45)
    top = EAVE + 0.62                                               # straight gable at the back (photograph 08)
    with k.along((HALF, LONG), (-HALF, LONG)) as L, k.use("wall"):
        v.plane(k, Polygon([(0, v.FOOT), (L, v.FOOT), (L, top), (L / 2, RIDGE), (0, top)]))
    o = 0.72 if k.lod < 2 else 0.02
    v.gable_roof(k, -HALF, HALF, 1.05, LONG + (0.12 if k.lod < 2 else 0.0), top, RIDGE - top, o, 0.0, "tiles")


def turned(k, a, r):
    """Frame of face number a of an eight-sided storey with the inner radius r (outside is -y)."""
    return k.at(0, 0, 0, yaw=45 * a), k.at(0, -r, 0)


def tower(k):
    """Square storey with paired pilasters, waved cornice, obelisks, eight-sided lantern, spire of stone, ball and cross."""
    ring = lambda r, n=8, t=22.5: [(r / math.cos(math.pi / n) * math.sin(math.radians(t + 360 / n * i)), -r / math.cos(math.pi / n) * math.cos(math.radians(t + 360 / n * i))) for i in range(n)]
    with k.at(TX, TY, 0):
        z0, z1 = 17.0, 36.3
        for i in range(4):
            near = i != 2
            with k.at(0, 0, 0, yaw=90 * i), k.at(0, -T, 0):
                o = v.arch(0, 30.7, 1.45, 3.4, "louvre", 7)
                with k.use("tower"):
                    v.wall(k, 2 * T, (z1 if k.lod < 2 else 37.2) - z0, [o], 0.4, -T, z0)
                    if k.lod < 2:
                        for x in ((-2.45, -1.6, 1.6, 2.45) if not k.lod else (-2.05, 2.05)):
                            w = 0.62 if not k.lod else 1.4
                            s8.block(k, x - w / 2, x + w / 2, 26.0, 34.9, 0.16)
                if k.lod < 2:
                    with k.use("carved"):
                        for s in (-1, 1):
                            s8.block(k, s * 2.03 - 0.86, s * 2.03 + 0.86, 34.9, 35.6, 0.34)
                        # cornice: level at the corners, bowed over the window
                        xs = np.linspace(-1, 1, 9 if not k.lod else 5)
                        c = [(1.35 * q, 36.2 + 0.75 * (0.5 + 0.5 * math.cos(math.pi * q))) for q in xs]
                        for d, t0, t1, out in ((0.3, -0.45, 0.05, 0.3), (0.62, 0.05, 0.5, 0.62)):
                            s8.relief(k, Polygon([(-T - out, 36.2 + t0), *[(x, z + t0) for x, z in c], (T + out, 36.2 + t0), (T + out, 36.2 + t1), *[(x, z + t1) for x, z in c[::-1]], (-T - out, 36.2 + t1)]).buffer(0), d)
                        if not k.lod and near:
                            s8.relief(k, o[0].buffer(0.22, join_style="mitre").difference(o[0]).intersection(s8.box_poly(-2, 30.7, 2, 40)).simplify(0.02), 0.12)
                            hood(k, 0, 34.45, 1.9, 0.3, 0.2, "carved")
                            s8.block(k, -1.1, 1.1, 30.4, 30.65, 0.22)
                            s8.relief(k, v.rounded(0, 38.3, 1.3, 1.7, 9), 0.75)       # shield above the bow
        with k.use("carved"):
            k.flat([(-T, -T), (T, -T), (T, T), (-T, T)], 36.75) if k.lod < 2 else None
            sk = lambda a, za, b, zb: s8.skirt(k, ring(a), za, ring(b), zb)
            if k.lod < 2:
                sk(3.05, 36.6, 2.95, 37.9); sk(2.95, 37.9, 2.5, 38.9); sk(2.5, 38.9, 2.2, 39.7)
            else:
                v.square_turn(k, [(2.9, 37.2, 0.6), (2.1, 39.7, 0.8)])
            if not k.lod:
                for a in range(8):
                    p, q = turned(k, a, 2.92)
                    with p, q:
                        with k.use("louvre"):
                            v.plane(k, v.rounded(0, 37.9, 0.42, 0.62, 8), -0.06) if a % 2 else None
                        with k.at(0, 0.45, 0):
                            s8.relief(k, v.rounded(0, 39.2, 1.3, 0.55, 7), 0.2)
        if k.lod < 2:
            with k.use("carved"):
                for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):   # obelisks on the corners
                    with k.at(x * 2.75, y * 2.75, 36.7):
                        k.box(0.85, 0.85, 1.2)
                        k.lathe([(0.45, 1.2), (0.52, 1.5), (0.3, 1.8), (0.12, 5.6), (0, 5.9)] if not k.lod else [(0.45, 1.2), (0, 5.9)], 4 if not k.lod else 3, crease=20, a0=45, a1=405)
        # lantern
        r = 2.08
        for a in range(8):
            p, q = turned(k, a, r)
            w = r * math.tan(math.pi / 8)
            with p, q:
                o = v.arch(0, 41.3, 0.62, 3.9, "louvre" if a % 2 == 0 else "blind", 5)
                with k.use("tower"):
                    v.wall(k, 2 * w, 47.0 - 39.4, [o] if not k.lod or a % 2 == 0 else [], 0.22, -w, 39.4)
                if not k.lod:
                    with k.use("carved"):
                        for s in (-1, 1):
                            s8.block(k, s * (w - 0.16) - 0.15, s * (w - 0.16) + 0.15, 40.0, 46.2, 0.13)
        with k.use("carved"):
            if k.lod < 2:
                k.cornice(ring(r), 0.45, 0.65, 46.3, True)
                sk(2.42, 46.9, 2.2, 47.4); sk(2.2, 47.4, 2.0, 48.3); sk(2.0, 48.3, 1.55, 49.4); sk(1.55, 49.4, 1.2, 50.2)
                k.cornice(ring(1.2), 0.2, 0.35, 50.2, True)
            else:
                v.square_turn(k, [(2.0, 47.0, 0.8), (1.2, 50.3, 0.45)])
            if not k.lod:
                for a in range(8):
                    p, q = turned(k, a, 1.86)
                    with p, q:
                        with k.use("carved"):
                            s8.relief(k, v.rounded(0, 48.75, 0.62, 0.95, 8), 0.2)
                        with k.use("louvre"):
                            v.plane(k, v.rounded(0, 48.8, 0.3, 0.5, 7), -0.22)
        with k.use("tower"):
            s8.skirt(k, ring(1.15), 50.15, ring(0.36), 56.6) if k.lod < 2 else v.square_turn(k, [(1.15, 50.3, 0.42), (0.34, 56.8, 0.1)])
        if not k.lod:
            with k.use("carved"):
                for i in range(8):
                    a, b = ring(1.13)[i], ring(0.36)[i]
                    k.beam((*a, 50.5), (*b, 56.55), 0.11, caps=False)
        with k.use("bronze"):
            if k.lod < 2:
                k.lathe([(0.44, 56.5), (0.44, 56.7), (0.16, 56.85), (0.14, 57.45)], 8 if not k.lod else 5)
                k.sphere(0.5, 0, 0, 57.9, n=10 if not k.lod else 6)
            with k.nocollide():
                t = 0.13 if k.lod < 2 else 0.22
                k.box(t, t, 2.8 if k.lod < 2 else 4.6, 0, 0, 58.3 if k.lod < 2 else 56.6); k.box(1.35, t, t, 0, 0, 60.1, bottom=True)


def build(k):
    materials(k)
    s8.coarse(k, 0.35)
    front(k)
    portal(k)
    gable(k)
    sides(k)
    tower(k)


if __name__ == "__main__":
    v.main("franciscan_church", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Belvárosi ferences templom", "name_en": "Franciscan church of the Inner City", "year": 1758, "architect": "Ferenc Wieser"})
