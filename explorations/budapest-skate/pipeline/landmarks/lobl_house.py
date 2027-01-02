"""House of David Lobl, Nagymezo utca 26 (1899): red brick with ornament of white stucco, five axes, opposite the Operetta Theatre, cafes with sun blinds on the ground floor.

Origin: middle of the front; -y looks to Nagymezo utca (north-east, 47.8 degrees); z = 0 is the terrain there.
Measured with one camera fitted to the photograph "David Lobl building (1899), 2018 Terezvaros.jpg" (eleven pairs of points left and right of the axis, errors 0 to 3 pixels of 1280, width of the front from the map, eye at 1.65 m).
Guessed: depth of the ornament, what lies behind the sun blinds, the whole back. The names of the cafes belong to the layer of signs.

    python landmarks/lobl_house.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from kit import rect, arched
from kit.kit import preview
import shared_group8 as s8
import shared_known_quarter as q
import shared_known_quarter_detail as d
import shared_known_quarter_street as st

E, N, FRONT = 1461.96, 660.46, 47.78
W = 6.86                                       # half width of the front
TOP, EAVE = 18.41, 19.65                       # upper edge of the brick, gutter
SIDE = 4.62                                    # axes of the groups of two windows
BOX = s8.box_poly
PAINT = "#dedbd0"


def materials(k):
    k.material("brick", "#9d5c49", pattern="brick", size=(0.27, 0.078), color2="#86503f", color3="#8a4534", vary=0.1)
    k.material("trim", "#cbc6b7", vary=0.08)
    k.material("plaster", "#b7b09e", vary=0.1)
    k.material("relief", "#c3bdad", vary=0.07)
    d.glass(k, "glass", "#2b333b", PAINT, size=(0.45, 0.75), line=0.08, lit=0.45)
    k.material("frame", PAINT, rough=0.5, vary=0.03)
    k.material("shutter", "#cfcac4", pattern="seams", size=(3.0, 3.0), rough=0.6, vary=0.04)
    k.material("blind", "#84502f", pattern="planks", size=(3.0, 0.07), color2="#5a351f", vary=0.1, line=0.01)
    k.material("shade", "#6b3c30", rough=0.7, vary=0.05)
    k.material("rail", "#1e2021", rough=0.5, metal=0.3, pattern="lattice", size=(0.62, 0.9), line=0.03, scrolls=True)
    k.material("iron", "#1e2021", rough=0.5, metal=0.3)
    k.material("green", "#2c5a4b", rough=0.5)
    k.material("canopy", "#6f8a86", rough=0.12, kind="glass")
    k.material("cloth", "#1d6b4d", rough=0.9, vary=0.1)
    k.material("stripes", "#cfcfcb", pattern="bands", size=(0.16, 0.16), color2="#8e98a3", rough=0.9, vary=0.04)
    k.material("wood", "#4e2a1e", rough=0.45, vary=0.12)
    k.material("shop", "#2a2623", rough=0.1, kind="window", lit=0.9, inside="hall", **d.NO_BARS)
    k.material("gate", "#26282a", rough=0.5, metal=0.3, pattern="lattice", size=(0.5, 0.7), line=0.04, scrolls=True)
    k.material("dark", "#17181a", rough=0.9)
    st.common(k)


def sash(k, o, y, rails=((0.66, 0.08),), posts=(0.5,), whole=True):
    """White frame of a window: two leaves under a fixed head. rails: shares of the height."""
    h = o[0].bounds[3] - o[0].bounds[1]
    d.casement(k, o, y, "frame", posts, tuple((u * h, b) for u, b in rails), w=0.065, bar=0.06, out=0.07, whole_head=whole, sides=False)


def half_arch_hood(k, xs, foot, spring, r, top, half):
    """White frame round one or two round-headed windows of the top floor: straight sides, an arched hood that ends in small scrolls, a mask as keystone."""
    n = 8 if k.lod == 0 else 4
    outer = shapely.union_all([BOX(xs[0] - half + 0.06, foot - 0.29, xs[-1] + half - 0.06, spring)] + [Polygon(q.arch_line(x, spring - 0.3, spring + 0.02, half, n, top - spring)) for x in xs])
    holes = shapely.union_all([arched(x, foot, 2 * r, spring + r - foot, n=n)[0] for x in xs])
    with k.use("trim"):
        s8.relief(k, outer.difference(holes), 0.09)
        if k.lod == 0:
            a, b = xs[0] - half - 0.06, xs[-1] + half + 0.06
            s8.strip(k, b - a, (a + b) / 2, foot - 0.27, 0.24, 0.17, ((0.6, 0), (1, 0.5), (1, 1)))
            for x in xs:                                               # raised rim along the arch, thin inner rib, mask
                cut = [p for p in q.arc(x, spring + 0.02, half, top - spring, 8, 172, 9)]
                if len(xs) == 2:
                    cut = [p for p in cut if (p[0] - sum(xs) / 2) * (x - sum(xs) / 2) > -0.02]
                q.moulding(k, cut, [(-0.1, 0.09), (-0.08, 0.16), (0.03, 0.17), (0.05, 0.0)])
                q.moulding(k, q.arc(x, spring, r + 0.07, r + 0.07, 0, 180, 8), [(-0.04, 0.09), (0.0, 0.13), (0.04, 0.09)])
                d.mask(k, x, top + 0.0, 0.27, 0.36, 0.2, y=-0.08)
            for s, x in ((-1, xs[0]), (1, xs[-1])):
                q.oval(k, x + s * (half - 0.02), spring - 0.16, 0.09, 0.15, 0.15, 7)


def pediment_side(k, x):
    """Swung gable with a shield, two volutes and an urn over the pair of windows on the second floor."""
    with k.at(x), k.use("trim"):
        n = 7 if k.lod == 0 else 3
        curve = [(1.42, 13.72), (1.42, 13.9), (1.12, 13.92), *q.arc(1.12, 14.42, 0.52, 0.5, 270, 200, n)[1:], *q.arc(0.0, 14.02, 0.6, 0.5, 20, 90, n)]
        body = Polygon([(1.24, 13.42), *curve, *[(-a, b) for a, b in curve[::-1]], (-1.24, 13.42)]).buffer(0)
        s8.relief(k, body, 0.12)
        if k.lod == 0:
            line = curve[1:]
            q.moulding(k, line, [(-0.14, 0.1), (-0.1, 0.26), (0.0, 0.3), (0.04, 0.1)]); q.moulding(k, [(-a, b) for a, b in line[::-1]], [(-0.14, 0.1), (-0.1, 0.26), (0.0, 0.3), (0.04, 0.1)])
            with k.at(0, -0.12):
                q.cartouche(k, 0, 13.86, 1.0, 0.62, 0.12)
                for s in (-1, 1):
                    d.vine(k, d.spiral(s * 0.16, 14.42, 0.15, 0.03, 180 if s < 0 else 0, (180 + 420) if s < 0 else -420, 12), 0.07, 0.16)
                    d.vine(k, [(s * 0.55, 13.7), (s * 0.8, 13.62), (s * 1.0, 13.66), (s * 1.1, 13.58)], 0.1, 0.06, taper=0.4)
            k.lathe([(0.0, 14.52), (0.14, 14.54), (0.06, 14.64), (0.07, 14.7), (0.19, 14.84), (0.2, 14.94), (0.1, 15.02), (0.12, 15.06), (0.04, 15.1), (0.0, 15.24)], 8, 0, -0.14)
            for s in (-1, 1):
                k.tube([(s * 0.18, -0.14, 14.8), (s * 0.28, -0.14, 14.88), (s * 0.25, -0.14, 14.98), (s * 0.15, -0.14, 14.98)], 0.02, 4, caps=False)


def pilaster(k, x, z0, z1, w, out=0.13):
    """Flat pillar with a sunk field, base and leafy capital."""
    with k.use("trim"):
        s8.block(k, x - w / 2, x + w / 2, z0, z1, out)
        if k.lod == 0:
            s8.strip(k, w + 0.08, x, z0, 0.22, out + 0.05, ((1, 0), (1, 0.7), (0.72, 1)))
            s8.strip(k, w + 0.1, x, z1 - 0.1, 0.1, out + 0.08, ((0.7, 0), (1, 0.5), (1, 1)))
            d.acanthus(k, x, z1 - 0.42, w, 0.32, 0.1, y=-out, n=2)
            d.beads(k, [(x - w / 2 + 0.05, z1 - 0.46), (x + w / 2 - 0.05, z1 - 0.46)], 0.09, 0.035, 0.03, y=-out, n=4)


def second_floor(k):
    for s in (-1, 1):
        x = s * SIDE
        for o in (-1.085, 0.0, 1.085):
            pilaster(k, x + o, 10.06, 13.2, 0.32 if o else 0.22)
        with k.use("trim"):
            s8.block(k, x - 1.24, x + 1.24, 13.2, 13.46, 0.1)
            if k.lod == 0:
                s8.strip(k, 2.6, x, 13.36, 0.1, 0.2)
        pediment_side(k, x)
    for x in (-1.91, -0.625, 0.625, 1.91):
        pilaster(k, x, 10.97, 13.2, 0.37)
    with k.use("trim"):
        s8.block(k, -2.1, 2.1, 13.2, 13.46, 0.12)
        if k.lod == 0:
            s8.strip(k, 4.34, 0, 13.34, 0.12, 0.24); s8.strip(k, 4.36, 0, 10.85, 0.12, 0.22)
        # gable over the three windows in the middle: swung wings, a raised block with a shield, a shell on top
        n = 7 if k.lod == 0 else 3
        curve = [(2.24, 13.72), (2.24, 13.9), (1.85, 13.92), *q.arc(1.85, 14.55, 0.62, 0.62, 270, 205, n)[1:], (0.95, 14.44)]
        body = Polygon([(2.06, 13.44), *curve, *[(-a, b) for a, b in curve[::-1]], (-2.06, 13.44)]).buffer(0)
        s8.relief(k, body, 0.12); s8.block(k, -0.84, 0.84, 13.44, 14.66, 0.2)
        cap = Polygon([(0.92, 14.66), (0.92, 14.8), (0.5, 14.82), *q.arc(0, 14.78, 0.46, 0.38, 0, 180, n + 1), (-0.5, 14.82), (-0.92, 14.8), (-0.92, 14.66)])
        s8.relief(k, cap, 0.26)
        if k.lod == 0:
            line = curve[1:]
            prof = [(-0.14, 0.1), (-0.1, 0.26), (0.0, 0.3), (0.04, 0.1)]
            q.moulding(k, line, prof); q.moulding(k, [(-a, b) for a, b in line[::-1]], prof)
            q.moulding(k, q.arc(0, 14.78, 0.5, 0.42, 0, 180, 8), [(-0.08, 0.24), (-0.04, 0.34), (0.04, 0.34), (0.05, 0.1)])
            d.shell(k, 0, 14.8, 0.34, 0.1, y=-0.26, n=7)
            with k.at(0, -0.2):
                q.cartouche(k, 0, 14.05, 0.9, 1.05, 0.14)
                for s in (-1, 1):
                    d.vine(k, d.spiral(s * 0.5, 14.42, 0.17, 0.03, 180 if s < 0 else 0, 180 + 400 if s < 0 else -400, 11), 0.06, 0.08)
            for s in (-1, 1):
                with k.at(0, -0.12):
                    d.boss(k, s * 1.3, 13.78, 0.26, 0.19, 0.08, n=8)
                    d.vine(k, d.spiral(s * 1.05, 14.35, 0.16, 0.03, 180 if s > 0 else 0, 180 - 400 if s > 0 else 400, 11), 0.07, 0.14)
                    d.vine(k, [(s * 1.5, 13.68), (s * 1.7, 13.6), (s * 1.88, 13.66), (s * 1.98, 13.56)], 0.09, 0.05, taper=0.4)
        # relief under these windows: two reclining figures with a wreath
        s8.block(k, -2.05, 2.05, 9.35, 10.86, 0.06)
    if k.lod == 0:
        with k.use("relief"):
            q.oval_ring(k, 0.0, 10.42, 0.24, 0.24, 0.09, 0.14, 10)
            d.fruit(k, -0.7, 0.7, 10.62, 0.06, 0.045, y=-0.06, n=6)
            for s in (-1, 1):
                with k.at(0, -0.06):
                    d.boss(k, s * 0.83, 10.62, 0.11, 0.13, 0.17, n=7); d.boss(k, s * 0.88, 10.3, 0.17, 0.25, 0.15, n=8)
                    d.vine(k, [(s * 0.9, 10.15), (s * 1.15, 10.02), (s * 1.32, 9.82), (s * 1.62, 9.62)], 0.24, 0.13, taper=0.5); d.vine(k, [(s * 0.95, 10.1), (s * 1.28, 10.12), (s * 1.5, 9.86), (s * 1.72, 9.72)], 0.17, 0.11, taper=0.5)
                    d.vine(k, [(s * 0.78, 10.42), (s * 0.55, 10.3), (s * 0.4, 10.38)], 0.09, 0.1, taper=0.7); d.vine(k, [(s * 0.98, 10.45), (s * 1.25, 10.5), (s * 1.5, 10.38)], 0.09, 0.09, taper=0.6)
                    q.scroll_console(k, s * 1.88, 10.35, 0.3, 0.5, 0.18); q.oval(k, s * 1.88, 9.7, 0.11, 0.22, 0.12, 7)


def first_floor(k):
    for s in (-1, 1):
        x = s * (SIDE + 0.015)
        for o in (-1.16, 0.0, 1.16):
            pilaster(k, x + o, 6.2, 8.5, 0.38 if o else 0.22)
        with k.use("trim"):
            s8.block(k, x - 1.36, x + 1.36, 8.5, 8.74, 0.12)
            s8.block(k, x - 1.1, x + 1.1, 8.74, 9.92, 0.06)
            s8.block(k, x - 1.36, x + 1.36, 5.6, 6.02, 0.07)
            if k.lod == 0:
                s8.strip(k, 2.84, x, 6.08, 0.14, 0.24); s8.strip(k, 2.84, x, 8.64, 0.1, 0.2)
                q.moulding(k, [(x + 0.86, 9.5), (x + 0.68, 9.5), *q.arc(x, 9.3, 0.66, 0.6, 20, 160, 9), (x - 0.68, 9.5), (x - 0.86, 9.5)], [(-0.1, 0.06), (-0.06, 0.24), (0.03, 0.26), (0.06, 0.06)])
                d.shell(k, x, 9.0, 0.56, 0.16, y=-0.06, n=9); s8.strip(k, 0.24, x, 9.84, 0.12, 0.3)
                d.fruit(k, x - 0.55, x + 0.55, 8.96, 0.05, 0.05, y=-0.08, n=6)
                for t in (-1, 1):                                      # scrolls round a button under the sills
                    with k.at(0, -0.07):
                        d.boss(k, x + t * 0.52, 5.8, 0.09, 0.09, 0.07, n=7)
                        for u in (-1, 1):
                            d.vine(k, d.spiral(x + t * 0.52 + u * 0.3, 5.8, 0.15, 0.03, 180 if u > 0 else 0, 180 - 380 if u > 0 else 380, 9), 0.05, 0.05)
                    q.scroll_console(k, x + t * 1.16, 5.56, 0.3, 0.52, 0.2)
        for t in (-1, 1):
            st.atlas(k, x + t * 1.16, 8.74, 1.18, 0.7, t)
        st.iron_balcony(k, x - 1.36, x + 1.36, 10.06, 0.98, 0.92, 0.12, mat="iron", posts=(x - 0.86, x, x + 0.86))
        with k.use("trim"):                                            # stone posts at both ends of the railing
            for t in (-1, 1):
                k.box(0.33, 0.33, 0.98, x + t * 1.19, -0.8, 10.06)
    for x in (-1.9, -0.865, 0.865, 1.9):
        pilaster(k, x, 5.5, 8.5, 0.36)
    with k.use("trim"):
        s8.block(k, -2.1, 2.1, 8.5, 8.74, 0.12)
        n = 8 if k.lod == 0 else 4
        curve = [(2.24, 9.2), (2.24, 9.36), (1.78, 9.38), *q.arc(1.78, 10.0, 0.62, 0.62, 270, 215, n)[1:], *q.arc(0.0, 9.3, 0.98, 0.75, 22, 90, n)]
        body = Polygon([(2.06, 8.72), *curve, *[(-a, b) for a, b in curve[::-1]], (-2.06, 8.72)]).buffer(0)
        s8.relief(k, body, 0.14)
        if k.lod == 0:
            line = curve[1:]; prof = [(-0.16, 0.12), (-0.11, 0.32), (0.0, 0.36), (0.05, 0.12)]
            q.moulding(k, line, prof); q.moulding(k, [(-a, b) for a, b in line[::-1]], prof)
            s8.strip(k, 4.34, 0, 8.64, 0.11, 0.24)
            for s in (-1, 1):
                with k.at(0, -0.14):
                    d.vine(k, d.spiral(s * 0.2, 10.0, 0.19, 0.03, 180 if s < 0 else 0, 180 + 420 if s < 0 else -420, 12), 0.08, 0.28)
                    d.boss(k, s * 1.55, 9.12, 0.2, 0.15, 0.06, n=7)
                    d.vine(k, [(s * 1.0, 8.95), (s * 1.25, 9.05), (s * 1.5, 8.92), (s * 1.8, 8.98)], 0.08, 0.05, taper=0.4)
    if k.lod == 0:
        with k.use("relief"), k.at(0, -0.14):                          # portrait of a bearded man in a round frame
            q.oval_ring(k, 0.0, 9.26, 0.56, 0.56, 0.08, 0.12, 16)
            d.boss(k, 0.0, 9.42, 0.13, 0.19, 0.17, n=9); d.boss(k, 0.0, 9.24, 0.11, 0.17, 0.16, n=7); d.boss(k, 0.0, 9.55, 0.15, 0.1, 0.13, n=8)
            d.vine(k, [(-0.36, 8.86), (-0.2, 9.02), (0.0, 9.07), (0.2, 9.02), (0.36, 8.86)], 0.24, 0.12)
    st.iron_balcony(k, -2.05, 2.05, 5.46, 0.98, 0.88, 0.17, mat="trim", posts=(-1.98, -0.75, 0.75, 1.98))
    if k.lod == 0:                                                     # thin rods with scrolls that carry lamps
        with k.use("iron"), k.nocollide():
            for x in (-1.98, -0.75, 0.75, 1.98):
                k.beam((x, -0.9, 6.4), (x, -0.9, 8.1), 0.025, 0.025, caps=False); k.beam((x, -0.9, 8.1), (x, -0.1, 8.42), 0.025, 0.025, caps=False)


def top_floor(k):
    for s in (-1, 1):
        half_arch_hood(k, (s * 4.58 - 0.52, s * 4.58 + 0.52), 15.49, 17.3, 0.385, 18.22, 0.72)
        half_arch_hood(k, (s * 2.11,), 15.49, 17.2, 0.475, 18.24, 0.81)
    half_arch_hood(k, (0.0,), 15.49, 17.2, 0.465, 18.24, 0.81)
    with k.use("trim"):                                                # bracket under the window in the middle that grows out of the gable
        if k.lod < 2:
            s8.relief(k, [(-0.74, 14.84), (0.74, 14.84), (0.78, 15.24), (-0.78, 15.24)], 0.14)


def cornice(k):
    """White frieze with shields, teeth, brackets in pairs and a wide gutter."""
    with k.at(0, 0):
        with k.use("trim"):
            if k.lod == 2:
                k.face([(-W, -0.06, TOP), (W, -0.06, TOP), (W, -0.06, EAVE - 0.3), (-W, -0.06, EAVE - 0.3)])
                k.face([(-W, -0.06, EAVE - 0.3), (W, -0.06, EAVE - 0.3), (W, -0.75, EAVE - 0.05), (-W, -0.75, EAVE - 0.05)]); k.face([(-W, -0.75, EAVE - 0.05), (W, -0.75, EAVE - 0.05), (W, -0.75, EAVE + 0.08), (-W, -0.75, EAVE + 0.08)])
                return
            s8.block(k, -W, W, TOP, EAVE - 0.3, 0.06 if k.lod == 0 else 0.1)           # s8.block leaves out what is thinner than 0.1 m farther away
            k.sweep([(0.06, 18.41), (0.16, 18.43), (0.18, 18.55), (0.08, 18.62)], [(-W, 0), (W, 0)])
            k.sweep([(0.06, 19.3), (0.14, 19.32), (0.16, 19.4), (0.3, 19.46), (0.62, 19.5), (0.66, 19.58), (0.66, 19.64), (0.74, 19.7)], [(-W, 0), (W, 0)])
            if k.lod == 0:
                s8.dentils(k, [(-W, -0.06), (W, -0.06)], 0.15, 0.08, 0.07, 0.1, 19.2)
                for x in (-6.62, -6.02, -3.2, -1.07, 1.07, 3.2, 6.02, 6.62):
                    q.scroll_console(k, x, 18.86, 0.26, 0.62, 0.44)
                for x in (-4.6, -2.12, 0.0, 2.12, 4.6):
                    with k.at(0, -0.06):
                        q.cartouche(k, x, 18.92, 0.42, 0.44, 0.1)
                        for s in (-1, 1):
                            d.vine(k, [(x + s * 0.24, 18.84), (x + s * 0.45, 18.98), (x + s * 0.64, 18.84), (x + s * 0.8, 18.94)], 0.09, 0.05, taper=0.4)
        with k.use("sheet"):
            k.sweep([(0.74, 19.7), (0.82, 19.72), (0.84, 19.8), (0.72, 19.82), (-0.3, 19.86)], [(-W, 0), (W, 0)])
    with k.use("sheet"), k.nocollide():                                # rain pipes at both ends
        for s in (-1, 1):
            k.tube([(s * (W - 0.1), -0.72, 19.68), (s * (W - 0.1), -0.13, 18.9), (s * (W - 0.1), -0.13, 0.0)], 0.055, 5 if k.lod == 0 else 4, caps=False)


def ground_floor(k):
    """Behind the blinds: wooden front of the cafe on the left, glass doors on the right, arched gate of iron in the middle; round canopies of glass on green iron above."""
    left, right = BOX(-6.45, -1.4, -1.65, 3.66), BOX(1.65, -1.4, 6.45, 3.66)
    gate = arched(0.0, -1.4, 1.96, 5.98, "open", n=10 if k.lod == 0 else 5)
    if k.lod == 2:
        with k.use("plaster"):
            k.face([(-W, 0, -1.5), (W, 0, -1.5), (W, 0, 5.49), (-W, 0, 5.49)])
        with k.use("dark"):
            q.plane(k, gate[0], -0.05)
        q.panes(k, [(-4.05, 0.0, 4.8, 3.6), (4.05, 0.0, 4.8, 3.6)], -0.05, "shop")
        for s in (-1, 1):
            with k.use("canopy"):
                k.face([(s * 4.2 - 2.6, -0.85, 3.8), (s * 4.2 + 2.6, -0.85, 3.8), (s * 4.2 + 2.6, -0.05, 5.0), (s * 4.2 - 2.6, -0.05, 5.0)])
    else:
        with k.use("plaster"):
            k.wall(1, 1, [(left, "open"), (right, "open"), gate], 0.35, outline=BOX(-W, -1.5, W, 5.49))
        with k.at(0, 0.35):
            with k.use("gate"):
                k.face([(x, -0.04, z) for x, z in list(gate[0].exterior.coords)[:-1]])
            with k.use("dark"):
                q.plane(k, gate[0], 0.0)
                k.flat(BOX(-6.5, -0.35, 6.5, 0.0), 0.02)
            for a, b, mat in ((-6.45, -1.65, "wood"), (1.65, 6.45, "frame")):
                hole = BOX(a, 0.0, b, 3.66)
                with k.use("shop"):
                    k.mesh([[a, 0, 0], [b, 0, 0], [b, 0, 3.66], [a, 0, 3.66]], [[0, 1, 2], [0, 2, 3]], uv=[[a, 0], [b, 0], [b, 3.66], [a, 3.66]], aux=k.rng.random())
                n = 5
                d.lattice(k, hole, shapely.union_all([BOX(a + 0.12 + (b - a - 0.12) * i / n, 0.75 if mat == "wood" and i != 2 else 0.1, a + (b - a - 0.12) * (i + 1) / n, 2.5) for i in range(n)] + [BOX(a + 0.12 + (b - a - 0.12) * i / n, 2.62, a + (b - a - 0.12) * (i + 1) / n, 3.5) for i in range(n)]),
                          0.0, 0.1, mat)
        if k.lod == 0:
            with k.use("trim"):                                        # rim of the gate, stucco with an eagle under the balcony
                q.moulding(k, q.arch_line(0, 0.0, 3.6, 1.05, 10), [(-0.07, 0.0), (-0.05, 0.1), (0.06, 0.1), (0.1, 0.0)])
                d.boss(k, 0, 4.92, 0.16, 0.24, 0.2, n=8); d.boss(k, 0, 5.16, 0.08, 0.1, 0.24, n=6)
                for s in (-1, 1):
                    d.vine(k, [(s * 0.1, 4.95), (s * 0.35, 5.18), (s * 0.7, 5.2), (s * 1.0, 5.02), (s * 1.12, 4.84)], 0.22, 0.12, taper=0.4)
                    d.vine(k, d.spiral(s * 1.25, 4.35, 0.2, 0.04, 90, 90 - s * 400, 11), 0.06, 0.05)
        for a, b in ((-6.8, -1.62), (1.62, 6.8)):                      # canopies: glass on bent ribs
            curve = [(0.0, 5.02), (-0.42, 4.94), (-0.74, 4.68), (-0.9, 4.3), (-0.95, 3.78)]
            curve = curve if k.lod == 0 else curve[::2]
            with k.nocollide():
                with k.use("canopy"):
                    for (y0, z0), (y1, z1) in zip(curve[:-1], curve[1:]):
                        k.face([(a, y1, z1), (b, y1, z1), (b, y0, z0), (a, y0, z0)]); k.face([(a, y0 + 0.02, z0), (b, y0 + 0.02, z0), (b, y1 + 0.02, z1), (a, y1 + 0.02, z1)])
                    for x, t in ((a, 1), (b, -1)):
                        k.face([(x, 0.0, 3.78), *[(x, y, z) for y, z in curve]][::t])
                with k.use("green"):
                    k.box(b - a, 1.0, 0.1, (a + b) / 2, -0.5, 3.7, bottom=True)
                    if k.lod == 0:
                        for i in range(13):
                            k.tube([(a + (b - a) * i / 12, y - 0.01, z) for y, z in curve], 0.022, 3, caps=False)
                        for y, z in curve[1:4]:
                            k.beam((a, y - 0.01, z), (b, y - 0.01, z), 0.03, 0.03, caps=False)
    st.awning(k, -6.7, 1.7, 3.52, 2.5, 1.0, "cloth")
    with k.at(0, 0, 0):
        x0, x1, z, deep, drop = 2.3, 6.8, 3.6, 2.6, 0.95
        pts = [(x0, -deep, z - drop), (x1, -deep, z - drop), (x1, -0.1, z), (x0, -0.1, z)]
        with k.nocollide(), k.use("stripes"):                          # the pattern has level bands; here they run with the slope
            uv = [(0, x0), (0, x1), (deep, x1), (deep, x0)]
            k.face(pts, uv=uv)
            if k.lod < 2:
                k.face([(a, b, c - 0.02) for a, b, c in pts[::-1]], uv=uv[::-1])
                low = [(x0, -deep, z - drop - 0.3), (x1, -deep, z - drop - 0.3), (x1, -deep, z - drop), (x0, -deep, z - drop)]
                with k.use("frame"):
                    k.face(low); k.face([(a, b + 0.015, c) for a, b, c in low[::-1]])


def front(k):
    n = 8 if k.lod == 0 else 4
    top = [arched(s * 4.58 + o, 15.49, 0.77, 2.19, n=n) for s in (-1, 1) for o in (-0.52, 0.52)] + [arched(x, 15.49, 0.95, 2.18, n=n) for x in (-2.11, 0.0, 2.11)]
    second = [rect(s * SIDE + o, 10.06, 0.78, 2.94) for s in (-1, 1) for o in (-0.545, 0.545)] + [rect(x, 10.97, 0.9, 2.04) for x in (-1.265, 0.0, 1.265)]
    first = [rect(s * (SIDE + 0.015) + o, 6.22, 0.8, 2.17) for s in (-1, 1) for o in (-0.52, 0.52)] + [rect(-1.385, 5.46, 0.66, 2.86), rect(0.0, 5.46, 1.36, 2.86), rect(1.385, 5.46, 0.66, 2.86)]
    whole = BOX(-W, 5.49, W, TOP)
    if k.lod == 2:
        with k.use("brick"):
            k.face([(-W, 0, 5.49), (W, 0, 5.49), (W, 0, TOP), (-W, 0, TOP)])
        with k.use("trim"):
            for a, b, z0, z1 in [(s * SIDE - 1.3, s * SIDE + 1.3, 5.6, 9.9) for s in (-1, 1)] + [(s * SIDE - 1.25, s * SIDE + 1.25, 10.0, 14.2) for s in (-1, 1)] + [(-2.1, 2.1, 5.5, 14.5)] + [(s * 4.58 - 1.2, s * 4.58 + 1.2, 15.2, 18.1) for s in (-1, 1)] + [(x - 0.75, x + 0.75, 15.2, 18.1) for x in (-2.11, 0, 2.11)]:
                k.face([(a, -0.05, z0), (b, -0.05, z0), (b, -0.05, z1), (a, -0.05, z1)])
        box = lambda o: ((o[0].bounds[0] + o[0].bounds[2]) / 2, o[0].bounds[1], o[0].bounds[2] - o[0].bounds[0], o[0].bounds[3] - o[0].bounds[1] - 0.1)
        q.panes(k, [box(o) for o in (*top, *second, *first[4:])], -0.1, "glass_far"); q.panes(k, [box(o) for o in first[:4]], -0.1, "shutter")
        st.iron_balcony(k, -2.05, 2.05, 5.46, 0.95, 0.88, mat="trim")
        for s in (-1, 1):
            st.iron_balcony(k, s * SIDE - 1.36, s * SIDE + 1.36, 10.06, 0.95, 0.92, mat="iron")
    else:
        groups = [(BOX(s * SIDE - 1.37, 5.55, s * SIDE + 1.37, 9.94), first[i:i + 2], "trim") for s, i in ((-1, 0), (1, 2))] + [(BOX(s * SIDE - 1.26, 9.94, s * SIDE + 1.26, 13.38), second[i:i + 2], "trim") for s, i in ((-1, 0), (1, 2))]
        groups += [(BOX(-2.1, 5.49, 2.1, 13.38), [*first[4:], *second[4:]], "trim")]
        groups += [(BOX(x - w, 13.46, x + w, z), []) for x, w, z in ((-SIDE, 1.5, 14.7), (0.0, 2.3, 15.0), (SIDE, 1.5, 14.7))]                  # brick round the swung gables
        groups += [(BOX(s * 4.58 - 1.24, 15.18, s * 4.58 + 1.24, 18.2), top[i:i + 2]) for s, i in ((-1, 0), (1, 2))] + [(BOX(x - 0.82, 15.18, x + 0.82, 18.2), [o]) for x, o in zip((-2.11, 0, 2.11), top[4:])]
        d.calm_wall(k, whole, groups, [], "brick", 0.24, top=0.0, glass=d.pane(k, "glass"), more=(6.0, 10.0, 15.2, 18.2))
        with k.use("trim"):                                            # level band between the groups of windows
            for a, b in ((-W, -6.0), (-3.25, -2.1), (2.1, 3.25), (6.0, W)):
                s8.strip(k, b - a, (a + b) / 2, 5.99, 0.18, 0.07, ((1, 0), (1, 1)))
        for i, o in enumerate(top):                                    # the two windows on the right have brown blinds
            if i in (2, 3):
                with k.use("blind"), k.at(0, 0.2):
                    q.plane(k, o[0])
            else:
                sash(k, o, 0.24, ((0.68, 0.09),))
        for i, o in enumerate(second):
            if i in (1, 2):
                with k.use("shade"), k.at(0, 0.18):
                    q.plane(k, o[0])
            else:
                sash(k, o, 0.24, ((0.72, 0.09),), whole=False)
        for o in first[:4]:                                            # white roller shutters, closed
            with k.use("shutter"), k.at(0, 0.16):
                q.plane(k, o[0])
        for o in first[4:]:
            sash(k, o, 0.24, ((0.78, 0.09), (0.3, 0.05)), whole=False)
        top_floor(k); second_floor(k); first_floor(k)
    cornice(k)
    ground_floor(k)


def behind(k):
    """House at the street with its saddle roof, a wing on the right, a house at the end of the plot."""
    st.wing(k, [(-W, 0.0), (W, 0.0), (7.41, 12.54), (-6.46, 12.54)], EAVE + 0.12, 3.6, hidden=(0,), rows=(5.9, 10.3, 14.8))
    st.wing(k, [(7.41, 12.5), (8.2, 37.0), (2.1, 37.2), (1.0, 12.5)], 18.2, 2.0, rows=(1.5, 5.9, 10.3, 14.6))
    st.wing(k, [(-5.63, 30.6), (8.1, 30.3), (8.67, 57.6), (-5.1, 57.6)], 18.2, 3.2, rows=(1.5, 5.9, 10.3, 14.6), far=False)
    st.chimneys(k, [(-4.2, 4.6, 1.6), (2.6, 7.6, 2.1), (5.6, 5.0, 1.2)], EAVE + 2.3)


def build(k):
    materials(k)
    front(k)
    behind(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("lobl_house", build, e=E, n=N, front=FRONT, replaces=["w261301468"], rays=(56, 32, 24),
                  info={"name": "Löbl Dávid-ház", "name_en": "Lobl House", "year": 1899, "architect": ""})
