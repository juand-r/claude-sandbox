"""Budapest Operetta Theatre, Nagymezo utca 17 (Somossy Orfeum, Fellner and Helmer, 1894; rebuilt 1922, 1971 and 2001).

Origin: middle of the block of the auditorium; -y looks to Nagymezo utca (south-west); z = 0 is the terrain at the origin.
Two buildings of the map: the house on the street with the entrance (w188329198, 24.8 x 16.9 m) and the auditorium with the stage behind it (w188329204).
Measured in a photograph of the whole front (Elekes Andor, 23 March 2015), camera fitted to the mapped width with errors of 1 to 7 pixels: axes of the right range 10.04, 15.04 and 19.91, its cornice 15.7 m,
string course 6.1 m, top of the gable 17.8 m, finials 19.5 m, big niche 4.7 m wide and up to 15.9 m high.
Ground floor of the right range as it is since 2018 (three cream arches in dark pink plaster): photographs of 2018 and 2020.
Auditorium from the state aerial photograph of 2016: ring roof of 20.5 m radius, upper roof of 14.3 m, stage house at 45 degrees behind it. That picture leans by 0.18 m for each metre of height (measured at
the cornice of the street house), which gives the places and about 20 m for the stage house.
Details of the front (figure, ironwork of the canopy, doors, leaves, garlands) after photographs of 2016 to 2020, by eye.
Guessed: heights of the ring (16.6) and of the low flat parts (12), the walls towards the courtyards, slope of the tiled roof. The letters with the name of the theatre are left out: they belong to the signs.

    python landmarks/operetta_theatre.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect, arched
from kit.kit import preview
from kit.site import Site
from landmarks import shared_group8 as s8
from landmarks import shared_known_quarter as q
from landmarks import shared_known_quarter_detail as d

E, N, FRONT = 1527.8, 699.3, 227.7
FY = -46.4                                     # street front
X0, XB, X1 = -1.2, 7.5, 23.6                   # left end, end of the entrance bay, right end
CX = 3.14                                      # middle axis of the entrance bay
AXES = (10.05, 15.0, 19.92)                    # window axes of the right range
BELT, EAVE = 6.12, 15.66                       # string course over the ground floor, top of the main cornice
C, RING, DRUM = (2.1, 8.2), 20.5, 14.4         # auditorium: centre, radius of the ring roof, of the upper roof


def materials(k):
    k.material("pink", "#d3a19a", rough=0.7, vary=0.05)
    k.material("rose", "#a06b6c", rough=0.7, pattern="rustic", size=(3.2, 0.42), color2="#7c4d50", vary=0.05, line=0.016)
    k.material("rosa", "#a46c6d", rough=0.68, vary=0.06)
    k.material("trim", "#dbcfc4", rough=0.7, vary=0.06)
    k.material("cream", "#dad3c0", rough=0.6, vary=0.04)
    k.material("marble", "#7f4136", rough=0.3, vary=0.2)
    d.glass(k, "glass", "#2a3136", "#efece4", size=(0.66, 1.15), line=0.1, lit=0.5)
    d.glass(k, "shop", "#1f262a", "#dfd9c6", size=(0.66, 3.2), line=0.12, lit=0.9, rough=0.08)
    k.material("door", "#2a2623", rough=0.12, kind="window", lit=0.95, **d.NO_BARS)
    k.material("white", "#f0ede6", rough=0.5, vary=0.02)
    k.material("iron", "#17191b", rough=0.45, metal=0.35, vary=0.04)
    k.material("lace", "#17191b", rough=0.5, pattern="lattice", size=(0.3, 0.3), line=0.06)
    k.material("pane", "#b9c6c8", rough=0.12, kind="glass")
    k.material("brass", "#b8923f", rough=0.35, metal=0.65, vary=0.05)
    k.material("stone", "#b9a47e", rough=0.72, vary=0.1)
    k.material("tile", "#b5735a", rough=0.85, pattern="tiles", size=(0.22, 0.34), vary=0.1)
    k.material("metal", "#a4b0b4", rough=0.6, metal=0.15, pattern="seams", size=(0.65, 3.0), vary=0.06, line=0.03)
    k.material("flat", "#96978f", rough=0.95, vary=0.12)
    k.material("render", "#c3bcae", vary=0.1)
    k.material("terrace", "#8d6f63", rough=0.9, pattern="paving", size=(0.5, 0.5), line=0.015, vary=0.08)
    k.material("skylight", "#2c3a42", rough=0.1, kind="glass")
    k.material("plinth", "#a77f76", rough=0.6, vary=0.1)
    k.material("lantern", "#ffe9c2", kind="light", lit=0.9)
    k.material("poster", "#26323c", rough=0.25, vary=0.25)
    for name, color in (("red", "#a5432f"), ("orange", "#c98a45"), ("violet", "#4b4683"), ("pale", "#cfc9bd"), ("night", "#26263f")):
        k.material("print_" + name, color, rough=0.5, vary=0.05)
    d.flag_colours(k)


# ---- entrance bay ------------------------------------------------------------------------------------------------------------------------

GABLE = [(7.72, 15.98), (6.75, 15.98), (6.35, 16.28), (6.05, 16.66), (5.45, 17.24), (4.47, 17.63), (CX, 17.78), (1.75, 17.63), (0.82, 17.24), (0.2, 16.66), (-0.1, 16.28), (-0.48, 15.98), (-1.55, 15.98)]      # upper edge of the cornice, from right to left
CORNICE = [(0.0, -1.2), (0.0, 0.8), (0.1, 0.78), (0.13, 0.66), (0.27, 0.62), (0.3, 0.34), (0.44, 0.3), (0.48, 0.12), (0.6, 0.1), (0.64, 0.0)]                 # (below that edge, out of the wall)
SPLAY = 49.5                                   # degrees: turns a part of the wall into the plane of the slanting reveal

WOMAN = [*d.head(0.02, -0.02, 1.665, turn=35), *d.BUST, *d.robe(-0.02, -0.05, knee=0.1), *d.FEET,                 # Karoly Antal's woman with a lyre: one hand raised, cloth hanging from the other arm
         *d.limb((-0.19, 0.0, 1.41, 0.052), (-0.325, -0.02, 1.2, 0.042), (-0.35, -0.12, 1.47, 0.034), (-0.315, -0.16, 1.6, 0.026)), *d.limb((-0.32, 0.01, 1.24, 0.06), (-0.33, 0.03, 1.06, 0.03)),
         *d.limb((0.19, 0.0, 1.41, 0.052), (0.30, -0.02, 1.18, 0.045), (0.45, -0.14, 1.37, 0.032), (0.49, -0.16, 1.44, 0.024)),
         *d.limb((0.34, 0.03, 1.2, 0.055), (0.335, 0.06, 0.75, 0.085), (0.31, 0.08, 0.06, 0.12)), *d.limb((0.27, 0.0, 1.15, 0.03), (0.25, -0.04, 0.6, 0.035), (0.22, -0.06, 0.05, 0.04))]


def bay(k):
    W = XB - X0
    outer, inner = q.arch_line(CX, 6.0, 13.6, 2.81, k.seg(18, 8)), q.arch_line(CX, 6.0, 13.55, 2.34, k.seg(18, 8))
    wall = Polygon([(X0, 5.9), (XB, 5.9), (XB, 15.6), *[(min(max(x, X0), XB), z - 0.02) for x, z in GABLE], (X0, 15.6)]).buffer(0)
    with k.use("trim"):
        k.wall(1, 1, (), outline=wall.difference(Polygon(outer)))
        q.splay(k, outer, inner, 0.0, 0.55)
    ups = [arched(CX + s * 1.33, 11.45, 1.32, 2.2, n=8 if k.lod < 2 else 3) for s in (-1, 1)]
    low = [rect(CX + s * 1.33, 7.2, 1.3, 2.35) for s in (-1, 1)]
    with k.at(0, 0.55):
        with k.use("pink"):
            k.wall(1, 1, [*ups, *low], 0.22, outline=Polygon(inner), glass=d.pane(k, "glass"))
        for o in ups:
            d.casement(k, o, 0.22, "white", rails=[(1.53, 0.1)], whole_head=True, w=0.085)
        for o in low:
            d.casement(k, o, 0.22, "white", rails=[(1.5, 0.1)], whole_head=True, w=0.085)
        with k.use("trim"):
            for (o, _), s in zip(ups, (-1, 1)):
                x = CX + s * 1.33
                if k.lod < 2:
                    ring = arched(x, 13.0, 1.98, 0.99, n=8)[0].difference(arched(x, 12.9, 1.4, 0.8, n=8)[0])
                    s8.relief(k, ring, 0.16)
                    s8.frame(k, (o,), 0.07, 0.06)
                    s8.block(k, x - 0.16, x + 0.16, 13.66, 14.08, 0.24)
                    for t in (-1, 1):
                        q.scroll_console(k, x + t * 0.85, 12.45, 0.28, 0.58, 0.26)
                    s8.strip(k, 1.95, x, 11.25, 0.2, 0.34)
                    if k.lod == 0:
                        s8.relief(k, [(x - 0.85, 11.25), (x - 0.75, 11.02), (x - 0.35, 11.08), (x, 10.92), (x + 0.35, 11.08), (x + 0.75, 11.02), (x + 0.85, 11.25)], 0.16)
                        for t in (-0.75, 0, 0.75):
                            d.boss(k, x + t, 11.0, 0.09, 0.12, 0.12, y=-0.1, n=6)
            for (o, _), s in zip(low, (-1, 1)):
                x = CX + s * 1.33
                s8.frame(k, (o,), 0.16, 0.12)
                s8.strip(k, 1.85, x, 9.75, 0.16, 0.32)
                if k.lod == 0:                                         # hood: shield between leaves
                    s8.relief(k, [(x - 0.75, 9.91), (x + 0.75, 9.91), (x + 0.75, 10.28), (x + 0.42, 10.28), (x + 0.36, 10.42), (x - 0.36, 10.42), (x - 0.42, 10.28), (x - 0.75, 10.28)], 0.09)
                    d.boss(k, x, 10.42, 0.27, 0.33, 0.2, y=-0.08)
                    d.shell(k, x, 10.62, 0.3, 0.12, y=-0.1, n=5, a0=20, a1=160)
                    for t in (-1, 1):
                        d.vine(k, [(x + t * (a - x), b) for a, b in d.spiral(x + 0.55, 10.1, 0.13, 0.02, 180, -300, 8)][::t], 0.07, 0.1, y=-0.08)
                        d.vine(k, [(x + t * 0.2, 9.99), (x + t * 0.34, 10.2), (x + t * 0.44, 10.08)][::t], 0.07, 0.09, y=-0.08)
            if k.lod == 0:                                             # round shield with garlands under the arch
                q.oval_ring(k, CX, 14.62, 0.36, 0.36, 0.12, 0.16, 12)
                d.boss(k, CX, 14.62, 0.36, 0.36, 0.1, n=10)
                s8.relief(k, [(CX - 0.2, 15.08), (CX + 0.2, 15.08), (CX + 0.16, 15.42), (CX - 0.16, 15.42)], 0.22)
                for s in (-1, 1):
                    s8.relief(k, [(CX + s * 0.3, 15.0), (CX + s * 0.62, 15.02), (CX + s * 0.55, 15.24), (CX + s * 0.24, 15.16)][::s], 0.12)
                    d.fruit(k, CX + s * 0.6, CX + s * 1.42, 15.0, 0.26, 0.085, hang=0.5)
                    d.boss(k, CX + s * 1.42, 15.03, 0.1, 0.1, 0.13, n=6)
                s8.relief(k, [(CX - 0.16, 14.15), (CX, 13.9), (CX + 0.16, 14.15)], 0.12)
        if k.lod == 0:
            with k.use("brass"):
                d.boss(k, CX, 14.62, 0.2, 0.22, 0.1, y=-0.09, n=8)
    if k.lod == 0:                                                     # leaves in the slanting reveal: twelve in the arch, nine down each side
        with k.use("trim"):
            turns = [(CX + 2.575 * math.cos(a), 13.58 + 2.575 * math.sin(a), math.degrees(a) - 90) for a in np.radians(np.linspace(7, 173, 12))] + [(CX + s * 2.575, z, -90 if s > 0 else 90) for s in (-1, 1) for z in np.arange(7.6, 13.3, 0.66)]
            for x, z, a in turns:
                with k.at(x, 0.27, z, roll=a), k.at(pitch=SPLAY):
                    d.boss(k, 0, 0.02, 0.12, 0.24, 0.13, n=7)
                    d.boss(k, 0, 0.18, 0.15, 0.09, 0.2, n=6)
        with k.use("stone"):                                           # lyre
            with k.at(CX, 0.1, 8.34, yaw=6, scale=2.45 / 1.8):
                k.tube([(0.47, -0.15, 1.38), (0.43, -0.15, 1.47), (0.44, -0.15, 1.6), (0.39, -0.15, 1.69)], 0.014, 4)
                k.tube([(0.49, -0.15, 1.38), (0.56, -0.15, 1.44), (0.58, -0.15, 1.56), (0.63, -0.15, 1.64)], 0.014, 4)
                k.tube([(0.42, -0.15, 1.57), (0.6, -0.15, 1.53)], 0.01, 3)
    # the woman with the lyre on a pedestal with two rolls and a garland
    with k.use("trim"):
        k.box(1.25, 0.9, 0.5, CX, 0.12, 6.95, bottom=True)
        k.box(1.02, 0.8, 0.6, CX, 0.12, 7.45)
        k.box(1.5, 1.05, 0.2, CX, 0.12, 8.05, bottom=True); k.box(1.3, 0.95, 0.1, CX, 0.12, 8.25)
        if k.lod == 0:
            with k.at(0, -0.28):
                for s in (-1, 1):
                    d.boss(k, CX + s * 0.56, 7.88, 0.2, 0.2, 0.16, n=9)
                    d.vine(k, [(CX + s * 0.56, 7.7), (CX + s * 0.6, 7.45), (CX + s * 0.72, 7.25)][::-s], 0.14, 0.1)
                d.fruit(k, CX - 0.42, CX + 0.42, 7.78, 0.26, 0.1)
    with k.use("stone"):
        d.person(k, WOMAN, 2.45, CX, 0.1, 8.34, yaw=6, tris=1700, res=0.022, smooth=0.3)
    # piers beside the niche: panel, monogram shield with garland and tassel, pair of consoles
    for x in (-0.44, 6.72):
        with k.use("trim"):
            s8.block(k, x - 0.82, x + 0.78, 6.15, 8.05, 0.12)
            s8.strip(k, 1.72, x, 8.05, 0.2, 0.3)
            if k.lod == 0:
                f = Polygon([(x - 0.6, 8.75), (x + 0.6, 8.75), (x + 0.6, 12.35), (x - 0.6, 12.35)])
                s8.relief(k, f.difference(f.buffer(-0.1, join_style="mitre")), 0.06)
                s8.relief(k, [(x - 0.36, 13.25), (x, 13.02), (x + 0.36, 13.25), (x + 0.42, 14.2), (x + 0.2, 14.3), (x - 0.2, 14.3), (x - 0.42, 14.2)], 0.09)
                d.shell(k, x, 14.22, 0.3, 0.16, n=7)
                for s in (-1, 1):
                    d.fruit(k, x + s * 0.5, x + s * 0.34, 14.15, 0.0, 0.08, n=7, z1=13.1)
                    d.vine(k, [(x + s * a, b) for a, b in ((0.0, 12.98), (0.14, 12.85), (0.26, 12.9), (0.3, 12.72), (0.16, 12.66))][::s], 0.06, 0.08)
                d.fruit(k, x, x, 13.05, 0.0, 0.1, n=6, z1=12.42)
            for s in (-1, 1):
                d.leafy_console(k, x + s * 0.33, 14.44, 0.42, 0.9, 0.46)
            s8.block(k, x - 0.8, x + 0.76, 15.3, 15.46, 0.34)
        if k.lod == 0:
            with k.use("brass"):
                s8.relief(k, Polygon([(x - 0.3, 13.3), (x, 13.1), (x + 0.3, 13.3), (x + 0.33, 14.12), (x - 0.33, 14.12)]).difference(Polygon([(x - 0.24, 13.34), (x, 13.18), (x + 0.24, 13.34), (x + 0.27, 14.06), (x - 0.27, 14.06)])), 0.05, y=-0.09)
                q.text_on_wall(k, "SZ", 0.36, x, 13.5, 0.13, gap=0.02)
    for x, out, ground, upper, flag in ((-0.44, -0.55, "red", "orange", ("red", "white", "green")), (6.72, 0.0, "violet", "pale", ("blue",))):
        if k.lod < 2:                                                  # tall prints for the plays of the season on both piers, here without words
            with k.nocollide():
                for mat, shape, y in ((ground, s8.box_poly(x - 0.62, 9.15, x + 0.62, 12.55), 0.16), (upper, s8.box_poly(x - 0.56, 11.25, x + 0.56, 12.45), 0.165), ("night", s8.box_poly(x - 0.56, 9.22, x + 0.56, 9.95), 0.165)):
                    with k.use("print_" + mat):
                        if y == 0.16:
                            s8.relief(k, shape, 0.03, y=-0.13)
                        else:
                            q.plane(k, shape, -y)
                if k.lod == 0:
                    with k.use("print_night"):                         # somebody on the picture
                        q.plane(k, Polygon(q.arc(x + 0.05, 11.45, 0.2, 0.25, 0, 360, 10)[:-1]), -0.17); q.plane(k, Polygon([(x - 0.42, 10.0), (x + 0.5, 10.0), (x + 0.36, 10.9), (x + 0.16, 11.24), (x - 0.06, 11.24), (x - 0.3, 10.85)]), -0.168)
                    with k.use("print_pale" if ground != "violet" else "print_orange"):
                        for z, w in ((10.35, 0.8), (9.75, 0.9), (9.6, 0.7), (9.45, 0.84)):
                            q.plane(k, s8.box_poly(x - w / 2, z, x + w / 2, z + (0.2 if z > 10 else 0.06)), -0.172)
        d.flag(k, (x + out, -0.25, 7.3), (x + out * 1.3, -1.35, 9.3), flag)
    # gable: cornice that swings up over the arch, row of eggs below it, broad band with a fillet round the niche
    line = GABLE if k.lod < 2 else GABLE[:2] + GABLE[3:10:2] + GABLE[-2:]
    with k.use("trim"):
        if k.lod == 2:
            q.moulding(k, line, [(0.0, -1.2), (0.0, 0.7), (0.5, 0.3), (0.6, 0.0)])
        else:
            q.moulding(k, line, CORNICE)
            q.moulding(k, q.arc(CX, 13.6, 2.81, 2.81, 2, 178, k.seg(20, 8)), [(-0.3, 0.0), (-0.28, 0.1), (-0.1, 0.12), (-0.08, 0.17), (0.0, 0.15), (0.02, 0.0)])
            d.beads(k, d.offset(GABLE[1:-1], 0.52), 0.24, 0.085, 0.13, y=-0.1, long=0.11)
        for s, x in ((-1, line[-1][0]), (1, line[0][0])):              # ends of the cornice towards the neighbours
            k.face([[x, y, z] for y, z in ((0.4, 15.36), (0, 15.36), (-0.3, 15.5), (-0.6, 15.68), (-0.82, 15.98), (0.4, 15.98))][::s])
        if k.lod == 0:
            for s in (-1, 1):                                          # rolls on the band from which garlands hang to the piers
                d.vine(k, [(CX + s * (a - CX), b) for a, b in d.spiral(CX + 2.02, 16.32, 0.22, 0.04, 200, -330, 10)][::s], 0.1, 0.16)
                d.fruit(k, CX + s * 2.1, CX + s * 3.05, 16.05, 0.22, 0.11, z1=15.35, n=10)
    with k.use("trim"):                                                # posts with lyres
        for x in (-0.44, 6.68):
            k.box(1.28, 1.0, 1.55, x, 0.55, 15.9); k.box(1.46, 1.18, 0.16, x, 0.55, 17.36, bottom=True)
            if k.lod < 2:
                k.box(0.75, 0.6, 0.22, x, 0.5, 17.52)
                lyre = Polygon([(x - 0.34, 17.74), (x + 0.34, 17.74), (x + 0.42, 18.1), (x + 0.24, 18.4), (x + 0.3, 18.78), (x - 0.3, 18.78), (x - 0.24, 18.4), (x - 0.42, 18.1)])
                k.plate(lyre, 0.4, 0.3)
                k.lathe([(0, 18.78), (0.3, 18.78), (0.34, 18.95), (0.24, 19.15), (0.12, 19.25), (0.2, 19.36), (0.0, 19.55)], 7, x, 0.5, crease=50)
                with k.at(0, 0.3):
                    for s in (-1, 1):
                        d.vine(k, [(x + s * 0.1, 17.85), (x + s * 0.27, 18.0), (x + s * 0.2, 18.35), (x + s * 0.26, 18.6)][::s], 0.09, 0.1)
                        d.boss(k, x + s * 0.34, 17.86, 0.14, 0.14, 0.14, n=7)
                    d.shell(k, x, 18.55, 0.24, 0.1, n=5)
            else:
                k.box(0.6, 0.5, 1.9, x, 0.5, 17.5)


def leaf_outline(x, z0, z1, w, r=0.14):
    """Glass of a door leaf with round corners: middle x, width w."""
    return s8.box_poly(x - w / 2, z0, x + w / 2, z1).buffer(-r).buffer(r, quad_segs=2)


def entrance(k):
    """Portal between two leaning piers: flat arch, three double doors with waves of brass behind it, low iron gates that stand open, two steps of red marble."""
    a = lambda w, h, n=16: Polygon([(CX - w, -1.5), (CX + w, -1.5), *q.arc(CX, 3.85, w, h, 0, 180, k.seg(n, 6))])
    gate = a(2.66, 1.55)
    with k.at(0, -0.12):
        with k.use("rosa"):
            k.wall(XB - X0, 1, [(gate, "open")], 1.2, outline=Polygon([(X0, -1.5), (XB, -1.5), (XB, 5.95), (X0, 5.95)]), reveal="cream")
        with k.use("cream"):
            if k.lod < 2:
                q.moulding(k, q.arc(CX, 3.85, 2.66, 1.55, 0, 180, k.seg(18, 6)), [(-0.3, 0.0), (-0.27, 0.09), (-0.1, 0.12), (-0.06, 0.18), (0.0, 0.16), (0.03, 0.0)])
                for s in (-1, 1):                                      # feet of the arch: a big roll on a bracket
                    q.scroll_console(k, CX + s * 2.62, 2.95, 0.36, 0.95, 0.42)
                    d.boss(k, CX + s * 2.62, 3.72, 0.24, 0.24, 0.14, y=-0.4, n=10)
                    d.boss(k, CX + s * 2.62, 3.72, 0.09, 0.09, 0.1, y=-0.5, n=6)
    lo, hi = 0.36, 3.0
    xs = (-2.13, -1.35, -0.39, 0.39, 1.35, 2.13)
    with k.at(0, 1.08):
        leaves = [(leaf_outline(CX + x, lo, hi, 0.58), "door") for x in xs] if k.lod < 2 else [rect(CX + x, 0.62, 1.25, 2.2, "door") for x in (-1.74, 0, 1.74)]
        under = lambda x: 3.72 + 0.16 * math.cos((x - CX) / 2.6 * math.pi)                                   # the heads of the three fields stand on a waving line
        cut = lambda x0, x1: Polygon([(CX + x0, under(CX + x0)), *[(CX + x0 + (x1 - x0) * i / 6, under(CX + x0 + (x1 - x0) * i / 6)) for i in range(1, 7)], (CX + x1, 5.28), (CX + x0, 5.28)])
        top = [(gate.intersection(cut(x0, x1)).buffer(-0.07, join_style="mitre"), "door") for x0, x1 in ((-2.6, -0.93), (-0.84, 0.84), (0.93, 2.6))]
        with k.use("cream"):
            k.wall(1, 1, leaves + top, 0.12, outline=gate, door="door")
            if k.lod == 0:
                for x in (-1.74, 0, 1.74):                             # a raised frame with round corners round each pair of leaves
                    f = s8.box_poly(CX + x - 0.84, 0.1, CX + x + 0.84, 3.14).buffer(-0.3).buffer(0.3, quad_segs=3)
                    s8.relief(k, f.difference(f.buffer(-0.07)), 0.07)
                s8.strip(k, 5.0, CX, 3.2, 0.08, 0.08); s8.strip(k, 5.0, CX, 3.56, 0.08, 0.08)
        if k.lod == 0:
            with k.use("brass"):
                for x in (-1.74, 0, 1.74):
                    edge = [(CX + x - 0.7 + 1.4 * i / 8, 0.66 + 0.13 * math.cos(math.pi * (i - 4) / 2)) for i in range(9)]
                    s8.relief(k, [(CX + x - 0.7, 0.14), (CX + x + 0.7, 0.14), *edge[::-1]], 0.05)
                    for j, z in enumerate((0.98, 1.1, 1.22, 1.33)):
                        d.vine(k, [(CX + x - 0.7 + 1.4 * i / 10, z + (0.1 - 0.03 * j) * math.cos(math.pi * (i - 5) / 2.5)) for i in range(11)], 0.035, 0.05, y=-0.05)
    if k.lod == 0:                                                     # gates of dark iron, folded back towards the piers
        with k.use("iron"), k.at(0, 0.28), k.nocollide():
            for s in (-1, 1):
                x0, x1 = CX + s * 0.98, CX + s * 2.5
                k.box(0.12, 0.12, 1.7, x0, 0, 0.16); k.box(0.1, 0.1, 1.95, x1, 0, 0.16)
                k.lathe([(0, 1.86), (0.07, 1.9), (0.09, 1.98), (0.0, 2.1)], 6, x0, 0, crease=70)
                curve = lambda t: 1.72 - 1.5 * t * (1 - t) + 0.25 * t
                s8.relief(k, s8.box_poly(min(x0, x1), 0.18, max(x0, x1), 0.42), 0.04, y=0.02)
                d.ribbon(k, [(x0 + (x1 - x0) * t, curve(t)) for t in np.linspace(0, 1, 9)], 0.07)
                for i in range(1, 10):
                    t = i / 10
                    d.ribbon(k, [(x0 + (x1 - x0) * (t + 0.02 * math.sin(6.28 * u)), 0.42 + (curve(t) - 0.42) * u) for u in np.linspace(0, 1, 5)], 0.03)
    with k.use("marble"):
        k.box(5.3, 2.0, 1.62, CX, 0.1, -1.5)
        k.box(4.9, 0.9, 0.1, CX, 0.62, 0.12)
    for s in (-1, 1):
        x = CX + s * 3.5
        with k.use("marble"):
            k.box(1.62, 1.0, 2.15, x, -0.22, -1.5); k.box(1.74, 1.1, 0.14, x, -0.22, 0.64, bottom=True)
        with k.use("rosa"):                                            # pier with rounded corners, leaning back
            n = 4 if k.lod == 0 else 1
            plan = lambda w, o: [(-w, 0.2), *[(-w + 0.16 - 0.16 * math.cos(t), -o + 0.16 - 0.16 * math.sin(t)) for t in np.linspace(0, math.pi / 2, n + 1)], *[(w - 0.16 + 0.16 * math.sin(t), -o + 0.16 - 0.16 * math.cos(t)) for t in np.linspace(0, math.pi / 2, n + 1)], (w, 0.2)]
            foot, top = plan(0.75, 0.62), plan(0.68, 0.48)
            m = len(foot)
            s8.smooth(k, [[x + u, v, 0.78] for u, v in foot] + [[x + u, v, 3.72] for u, v in top], [t for i in range(m - 1) for t in ([i, i + 1, m + i + 1], [i, m + i + 1, m + i])])
        with k.use("cream"), k.at(0, -0.4):
            k.box(1.62, 0.95, 0.14, x, 0.1, 3.66, bottom=True)
            k.box(1.74, 1.05, 0.1, x, 0.1, 3.8, bottom=True)
            if k.lod < 2:                                              # hood that bends over the oval niche
                s8.relief(k, [(x - 0.84, 3.9), (x + 0.84, 3.9), (x + 0.6, 4.02), *q.arc(x, 3.94, 0.52, 0.42, 10, 170, 8), (x - 0.6, 4.02)], 0.3, y=0.28)
                with k.at(0, -0.08):
                    q.oval_ring(k, x, 3.22, 0.27, 0.4, 0.13, 0.12, 16)
                    d.boss(k, x, 3.22, 0.27, 0.4, 0.02, n=12)
        if k.lod < 2:
            with k.at(0, -0.56):
                with k.use("iron"):                                    # case for posters with a round head, lantern on a hook
                    case = s8.box_poly(x - 0.46, 1.02, x + 0.46, 2.12).union(Polygon([(x - 0.46, 2.1), (x + 0.46, 2.1), (x + 0.44, 2.3), (x + 0.3, 2.45), (x, 2.5), (x - 0.3, 2.45), (x - 0.44, 2.3)]))
                    s8.relief(k, case, 0.1, y=0.03)
                    k.box(0.07, 0.34, 0.05, x, -0.15, 3.56)
                    k.lathe([(0.0, 2.72), (0.06, 2.8), (0.12, 2.86)], 6, x, -0.26, crease=20)
                    k.lathe([(0.19, 3.22), (0.2, 3.26), (0.1, 3.4), (0.05, 3.44), (0.06, 3.5), (0.0, 3.62)], 6, x, -0.26, crease=20)
                    if k.lod == 0:
                        for c in np.radians(np.arange(6) * 60):
                            k.tube([(x + 0.12 * math.cos(c), -0.26 + 0.12 * math.sin(c), 2.86), (x + 0.185 * math.cos(c), -0.26 + 0.185 * math.sin(c), 3.24)], 0.014, 3, caps=False)
                with k.use("lantern"), k.nocollide():
                    k.lathe([(0.1, 2.87), (0.165, 3.22)], 6, x, -0.26, crease=5)
                with k.use("poster"):
                    s8.relief(k, case.buffer(-0.08), 0.02, y=-0.07)
        k.lamp(x, -1.1, 3.1, 6)


def canopy(k):
    """Fan of wrought iron and glass over the entrance: the rim lies higher than the beam at the wall. Curved ribs, lace between two rims, palmettes on top, scrolls in the brackets."""
    n = k.seg(22, 8)
    t = np.linspace(0, math.pi, n + 1)
    ring = lambda s: [(CX - 4.2 * (0.62 + 0.38 * s) * math.cos(a), -0.13 - (0.22 + 2.75 * math.sin(a) ** 0.75) * s) for a in t]      # s: 0 at the wall, 1 at the rim
    rim, foot = ring(1.0), ring(0.0)
    z0, z1, zw = 6.12, 6.46, 5.93
    with k.use("pane"), k.nocollide():
        for a, b, c, e in zip(rim[:-1], rim[1:], foot[1:], foot[:-1]):
            f = [[*e, zw], [*a, z0], [*b, z0], [*c, zw]]
            k.face(f); k.face([[x, y, z - 0.03] for x, y, z in f][::-1])
    if k.lod == 2:
        return
    with k.use("iron"), k.nocollide():
        for z, r in ((z0, 0.055), (z1, 0.05)):
            k.tube([(x, y, z) for x, y in rim], r, 4, caps=False)
        k.box(5.4, 0.12, 0.14, CX, -0.14, zw - 0.06, bottom=True)
    if k.lod == 1:
        with k.use("lace"), k.nocollide():
            for a, b in zip(rim[:-1], rim[1:]):
                s8.sheet(k, [[*a, z0], [*b, z0], [*b, z1], [*a, z1]])
            for s in (-1, 1):
                x = CX + s * 4.05
                s8.sheet(k, [[x, -0.1, 4.05], [x, -0.75, 4.2], [x, -1.35, 5.5], [x, -1.25, 6.12], [x, -0.1, 6.12]])
        return
    zs = lambda s: zw + (z0 - zw) * s
    mid = ring(0.84)
    with k.use("iron"), k.nocollide():
        k.tube([(x, y, zs(0.84) + 0.02) for x, y in mid], 0.03, 4, caps=False)
        for i in range(1, n, 2):                                       # ribs, bent like the ribs of an umbrella
            (x0, y0), (xm, ym), (x1, y1) = foot[i], mid[i], rim[i]
            bend = 0.1 * (i - n / 2)
            k.tube([(x0 - bend * 0.25, y0, zw), (x0 + (xm - x0) * 0.35 - bend * 0.35, y0 + (ym - y0) * 0.35, zs(0.3) - 0.1), (x0 + (xm - x0) * 0.72 - bend * 0.12, y0 + (ym - y0) * 0.72, zs(0.62) - 0.04), (x1, y1, z0)], 0.028, 4, caps=False)
        for i, ((xa, ya), (xb, yb)) in enumerate(zip(rim[:-1], rim[1:])):
            with k.along((xa, ya), (xb, yb), 0) as L:
                lie = lambda y: z0 + 0.02 - 0.085 * y
                s = 1 if i % 2 else -1                                 # lace in the glass: an S and a leaf in each field
                d.ribbon(k, [(L / 2 + s * L * 0.42 * math.cos(a) * (1 - 0.35 * abs(math.cos(a))), 0.22 + 0.16 * math.sin(2 * a)) for a in np.linspace(0, math.pi, 8)], 0.03, slope=lie)
                d.ribbon(k, d.spiral(L / 2 - s * L * 0.2, 0.15, 0.09, 0.02, 90, 90 + s * 400, 7), 0.025, slope=lie)
                for c in (0.17, 0.5, 0.83):                            # upright band of the rim: small rings
                    d.ribbon(k, [(L * c + 0.075 * math.cos(a), (z0 + z1) / 2 + 0.11 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 7)], 0.03)
                if i % 3 == 1:                                         # palmettes on the rim: a ring, a fan in it, a curl on each side
                    zc = z1 + 0.27
                    d.ribbon(k, d.spiral(L / 2, zc, 0.25, 0.25, -60, 240, 10), 0.04)
                    for a in (35, 62, 90, 118, 145):
                        r = 0.2 if a == 90 else 0.17
                        d.ribbon(k, [(L / 2, zc - 0.2), (L / 2 + 0.55 * r * math.cos(math.radians(a)), zc - 0.06), (L / 2 + r * math.cos(math.radians(a)), zc + r * math.sin(math.radians(a)) - 0.03)], 0.055)
                    for c in (-1, 1):
                        d.ribbon(k, [(L / 2 + c * (x - L / 2), z) for x, z in d.spiral(L / 2 + 0.36, z1 + 0.1, 0.11, 0.025, 200, -200, 8)], 0.035)
                elif i % 3 == 0:
                    d.ribbon(k, [(0.0, z1 + 0.03), (L * 0.5, z1 + 0.13), (L, z1 + 0.15)], 0.03)
                else:
                    d.ribbon(k, [(0.0, z1 + 0.15), (L * 0.5, z1 + 0.13), (L, z1 + 0.03)], 0.03)
        for s in (-1, 1):                                              # brackets from the piers up to the rim: bent bars filled with scrolls
            for x, o in ((CX + s * 4.1, 1.35), (CX + s * 2.9, 1.05)):
                k.tube([(x, -0.55, 4.05), (x, -0.8, 4.45), (x, -o, 5.4), (x, -o - 0.1, 6.1)], 0.045, 4, caps=False)
                k.tube([(x, -0.14, 4.0), (x, -0.14, 6.0)], 0.04, 4, caps=False)
                with d.side(k, x):
                    for c in ([(0.14, 4.3), (0.35, 4.6), (0.6, 5.2), (o - 0.1, 5.5)], [(0.14, 5.0), (0.4, 5.15), (0.62, 5.6), (o, 5.95)]):
                        d.ribbon(k, c, 0.04)
                    d.ribbon(k, d.spiral(0.42, 5.68, 0.26, 0.04, -60, 400, 11), 0.04)
                    d.ribbon(k, d.spiral(0.36, 4.86, 0.2, 0.03, 200, -250, 10), 0.035)
                    d.ribbon(k, d.spiral(o * 0.72, 5.62, 0.18, 0.03, 250, -170, 10), 0.035)
                    d.ribbon(k, d.spiral(0.5, 4.42, 0.14, 0.03, 90, 480, 8), 0.03)
            for z in (4.5, 5.2, 5.9):
                k.tube([(CX + s * 2.9, -0.14, z), (CX + s * 4.1, -0.14, z)], 0.025, 4, caps=False)


# ---- right range -------------------------------------------------------------------------------------------------------------------------

def right_range(k):
    L = X1 - XB
    curve = k.seg(14, 6) if k.lod < 2 else 4
    gates = [Polygon([(x - 1.36, 0.18), (x + 1.36, 0.18), *q.arc(x, 3.85, 1.36, 1.36, 0, 180, curve)]) for x in AXES]
    frames = [Polygon([(x - 1.86, -0.05), (x + 1.86, -0.05), *q.arc(x, 3.85, 1.86, 1.8, 0, 180, curve)]) for x in AXES]
    side = rect(23.13, 0.15, 0.68, 2.3, "door")
    cases = [s8.box_poly(x - 0.42, 1.15, x + 0.42, 2.45) for x in (12.52, 17.46)] if k.lod < 2 else []
    d.calm_wall(k, s8.box_poly(XB, 0.72, X1, BELT).difference(shapely.union_all(frames)), [(side[0].intersection(s8.box_poly(20, 0.72, 30, 3)), [side])], cases, "rose", 0.0, top=0.5, more=(3.0,))
    with k.use("plinth"):
        k.wall(L, 1, [(f, "open") for f in frames] + [side], 0.0, outline=s8.box_poly(XB, -1.5, X1, 0.72))
    for x, g, f in zip(AXES, gates, frames):
        with k.at(0, -0.08):
            doors = s8.box_poly(x - 1.3, 0.2, x + 1.3, 3.3)
            top = [(g.intersection(s8.box_poly(x + a, 3.86, x + b, 5.2)).buffer(-0.03), "window") for a, b in (((-1.3, -0.52), (-0.44, 0.44), (0.52, 1.3)) if k.lod < 2 else ((-1.3, 1.3),))]
            with k.use("cream"):
                k.wall(1, 1, [(g.intersection(doors), "window"), *top], 0.22, outline=f.intersection(s8.box_poly(0, -1.5, 40, 9)), glass=d.pane(k, "shop"))
                for a, b in zip(list(f.exterior.coords)[1:-1], list(f.exterior.coords)[2:]):
                    k.face([[a[0], 0.08, a[1]], [b[0], 0.08, b[1]], [b[0], 0, b[1]], [a[0], 0, a[1]]])
                if k.lod < 2:
                    q.moulding(k, q.arc(x, 3.85, 1.86, 1.8, 0, 180, curve), [(0.0, 0.0), (0.02, 0.07), (0.12, 0.07), (0.16, 0.0)])
                    s8.relief(k, [(x - 0.15, 5.16), (x + 0.15, 5.16), (x + 0.22, 5.78), (x - 0.22, 5.78)], 0.18)
                    s8.strip(k, 2.7, x, 3.36, 0.09, 0.07); s8.strip(k, 2.7, x, 3.74, 0.09, 0.1)
            if k.lod == 0:                                             # four glass leaves with round corners, brass at their feet
                glass = [leaf_outline(x + a, 0.36, 3.14, 0.5) for a in (-0.99, -0.34, 0.34, 0.99)]
                d.lattice(k, doors, shapely.union_all(glass), 0.22, 0.1, "cream")
                with k.use("brass"):
                    for a in (-0.66, 0.66):
                        edge = [(x + a - 0.6 + 1.2 * i / 8, 0.55 + 0.1 * math.cos(math.pi * (i - 4) / 4)) for i in range(9)]
                        s8.relief(k, [(x + a - 0.6, 0.2), (x + a + 0.6, 0.2), *edge[::-1]], 0.02, y=0.12)
                with k.use("iron"):
                    for a in (-0.66, 0.66):
                        for c in (-0.06, 0.06):
                            k.tube([(x + a + c, 0.1, 1.0), (x + a + c, 0.06, 1.08), (x + a + c, 0.06, 1.62), (x + a + c, 0.1, 1.7)], 0.018, 4, caps=False)
    if k.lod < 2:
        for x in (12.52, 17.46):
            with k.use("cream"):
                q.oval_ring(k, x, 4.95, 0.4, 0.42, 0.15, 0.12, 16)
                if k.lod == 0:
                    for a in (0, 90, 180, 270):
                        d.boss(k, x + 0.48 * math.cos(math.radians(a)), 4.95 + 0.5 * math.sin(math.radians(a)), 0.08, 0.08, 0.1, y=-0.1, n=6)
            with k.use("iron"):
                s8.block(k, x - 0.42, x + 0.42, 1.15, 2.45, 0.1)
            with k.use("poster"):
                s8.block(k, x - 0.33, x + 0.33, 1.24, 2.36, 0.02, y=-0.1)
    # upper storeys: pairs of round-headed windows below, straight ones above
    first = [arched(x + s * 0.61, 7.18, 0.7, 2.24, n=8 if k.lod < 2 else 2) for x in AXES for s in (-1, 1)]
    second = [rect(x + s * 0.57, 11.5, 0.72, 2.08) for x in AXES for s in (-1, 1)]
    z0, z1 = (6.4, 14.45) if k.lod == 0 else (BELT, EAVE - 0.5)                 # the far levels have no architrave
    heads = lambda x: shapely.union_all([arched(x + s * 0.61, 8.5, 1.2, 1.5, n=8)[0] for s in (-1, 1)] + [s8.box_poly(x - 1.0, 7.1, x + 1.0, 9.0)])
    casing = lambda x: s8.box_poly(x - 1.36, 11.4, x + 1.36, 14.06)
    if k.lod == 0:
        groups = [(heads(x), first[2 * i:2 * i + 2]) for i, x in enumerate(AXES)] + [(casing(x), second[2 * i:2 * i + 2]) for i, x in enumerate(AXES)]
        d.calm_wall(k, s8.box_poly(XB, z0, X1, z1), groups, [], "pink", 0.26, top=0.4, foot=0.3, glass="glass", more=(10.3,))
    else:
        with k.use("pink"):
            s8.wall(k, L, z1 - z0, first + second, 0.26, XB, z0, glass="glass_far")
    for o in first:
        d.casement(k, o, 0.26, "white", rails=[(1.5, 0.08)], w=0.06, bar=0.045, whole_head=True)
    for o in second:
        d.casement(k, o, 0.26, "white", rails=[(1.38, 0.08)], w=0.06, bar=0.045, whole_head=True)
    with k.use("trim"):
        for x in AXES:
            if k.lod < 2:
                f = Polygon([(x - 1.26, 11.46), (x + 1.26, 11.46), (x + 1.26, 13.75), (x + 1.36, 13.78), (x + 1.36, 14.06), (x - 1.36, 14.06), (x - 1.36, 13.78), (x - 1.26, 13.75)])
                s8.relief(k, f.difference(shapely.union_all([second[i][0] for i in range(6) if abs(second[i][0].centroid.x - x) < 1.2])), 0.14)
                s8.strip(k, 3.0, x, 11.2, 0.26, 0.36)
                arches = shapely.union_all([arched(x + s * 0.61, 8.5, 1.2, 1.2 + 0.3, n=8)[0] for s in (-1, 1)] + [s8.box_poly(x - 0.24, 7.1, x + 0.24, 8.8)])
                s8.relief(k, arches.difference(shapely.union_all([o[0] for o in first if abs(o[0].centroid.x - x) < 1.2])), 0.14)
            if k.lod == 0:
                s8.strip(k, 2.8, x, 14.0, 0.14, 0.26)
                d.mask(k, x, 13.72, 0.42, 0.72, 0.3, y=-0.12)                                 # head between leaves over the upper windows
                for s in (-1, 1):
                    d.vine(k, [(x + s * (a - x), b) for a, b in d.spiral(x + 0.52, 13.88, 0.14, 0.03, 190, -240, 8)][::s], 0.07, 0.1, y=-0.13)
                    d.vine(k, [(x + s * 0.66, 13.86), (x + s * 0.9, 13.96), (x + s * 1.15, 13.84)][::s], 0.1, 0.09, y=-0.13, taper=0.3)
                s8.relief(k, [(x - 1.3, 11.2), (x - 1.32, 10.9), (x - 0.9, 11.0), (x - 0.4, 10.85), (x + 0.4, 10.85), (x + 0.9, 11.0), (x + 1.32, 10.9), (x + 1.3, 11.2)], 0.14)
                d.mask(k, x, 10.55, 0.56, 0.9, 0.34)                                          # mask under the sill, leaves round it, garlands to both sides
                d.shell(k, x, 10.86, 0.46, 0.14, n=7)
                for s in (-1, 1):
                    d.fruit(k, x + s * 0.34, x + s * 1.08, 10.8, 0.24, 0.1, hang=0.42, n=8)
                    d.vine(k, [(x + s * (a - x), b) for a, b in d.spiral(x + 0.3, 10.16, 0.13, 0.03, 90, 480, 8)][::s], 0.07, 0.1)
                    q.scroll_console(k, x + s * 1.18, 8.0, 0.24, 0.56, 0.24)
                    s8.relief(k, [(x + s * 0.61 - 0.1, 9.38), (x + s * 0.61 + 0.1, 9.38), (x + s * 0.61 + 0.14, 9.82), (x + s * 0.61 - 0.14, 9.82)], 0.24)
                k.lathe([(0.15, 7.14), (0.15, 7.24), (0.1, 7.3), (0.095, 8.42), (0.13, 8.5), (0.1, 8.54), (0.17, 8.74), (0.17, 8.82)], 8, x, -0.14, crease=50)        # small column between the arches
            # balustrade
            k.box(2.5, 0.42, 0.12, x, -0.16, 6.42, bottom=True)
            s8.balusters(k, [(x - 1.1, -0.2), (x + 1.1, -0.2)], 0.68, 6.46, step=0.27, post=1.1, w=0.22, r=0.08, n=6)
        # pedestals and pilasters, pairs between the axes; over each pilaster a tall leaf console in the frieze
        for x0, x1, ps in ((7.72, 8.56, (8.12,)), (11.62, 13.5, (12.14, 13.06)), (16.55, 18.42, (17.05, 17.96)), (21.5, 23.5, (22.02, 22.95))):
            if k.lod == 2:                                             # each pair becomes one white strip
                s8.block(k, x0 + 0.1, x1 - 0.1, 6.4, 14.5, 0.16)
                continue
            s8.block(k, x0 - 0.04, x1 + 0.04, 6.4, 6.66, 0.24)           # foot: the light is baked for each corner, so the dark over the ledge stays in this low piece
            s8.block(k, x0, x1, 6.66, 8.1, 0.2)
            s8.strip(k, x1 - x0 + 0.12, (x0 + x1) / 2, 8.1, 0.22, 0.34)
            for x in ps:
                s8.pilaster(k, 0.66, 0.2, 14.45 - 8.32, x, 8.32, cap=0.9)
                d.leafy_console(k, x, 14.62, 0.46, 0.62, 0.5)
                if k.lod == 0:
                    for s in (-1, 1) if len(ps) == 1 else ((-1,) if x == ps[0] else (1,)):
                        d.vine(k, [(x + s * (a - x), b) for a, b in d.spiral(x + 0.5, 15.0, 0.16, 0.03, 190, -270, 8)][::s], 0.08, 0.08)
                        d.vine(k, [(x + s * 0.66, 15.0), (x + s * 0.9, 15.1), (x + s * 1.2, 14.96)][::s], 0.1, 0.07, taper=0.2)
        path = [(XB, 0), (X1, 0)]
        with q.keep(k) if k.lod == 1 else k.at():
            k.sweep([(0, 0), (0.1, 0.03), (0.16, 0.2), (0.3, 0.24), (0.3, 0.3), (0, 0.34)] if k.lod == 0 else [(0, 0), (0.3, 0.2), (0, 0.34)], path, z=BELT)
            s8.block(k, XB, X1, 14.45, 14.62, 0.2)
        if k.lod < 2:
            with k.at(0, -0.01 * k.lod):
                k.wall(L, 0.75, (), 0.0, XB, 14.6)
        k.sweep([(0, 0), (0.16, 0.02), (0.18, 0.1), (0.5, 0.16), (0.56, 0.32), (0.7, 0.4), (0.7, 0.5), (0, 0.54)] if k.lod == 0 else [(0, 0), (0.65, 0.3), (0.7, 0.5), (0, 0.54)] if k.lod == 1 else [(0, -0.7), (0.7, 0.4), (0, 0.54)], path, z=EAVE - 0.5)
        s8.dentils(k, path, 0.26, 0.14, 0.14, 0.13, EAVE - 0.63)


# ---- roofs and what lies behind ----------------------------------------------------------------------------------------------------------

def street_roof(k):
    """Tiled roof with the ridge along the street; a light court with a metal hood is cut into its back."""
    d0, dr, d1 = FY + 0.1, FY + 8.2, -29.5
    ze, zr = EAVE - 0.05, 19.25
    zb = ze + 0.4
    lc = (6.9, 11.6)                                                   # light court, x
    with k.use("tile"):
        q.slope(k, [(XB, d0, ze), (X1, d0, ze), (X1 - 1.2, dr, zr), (XB - 3.5, dr, zr), (XB - 0.0, d0 + 4.2, 17.4)])
        q.slope(k, [(X0 + 0.9, dr, zr), (lc[0], dr, zr), (lc[0], d1, zb), (X0 + 0.9, d1, zb)])
        q.slope(k, [(lc[1], dr, zr), (X1 - 1.2, dr, zr), (X1 - 1.2, d1, zb), (lc[1], d1, zb)])
        q.slope(k, [(lc[0], dr, zr), (lc[1], dr, zr), (lc[1], dr + 0.9, zr - 0.35), (lc[0], dr + 0.9, zr - 0.35)])
        q.slope(k, [(X0 + 0.9, dr, zr), (X0 + 0.9, FY + 4.4, 17.55), (XB, FY + 4.4, 17.55), (XB - 3.5, dr, zr)][::1])
    with k.use("metal"):                                               # behind the gable
        q.slope(k, [(X0, FY + 0.9, 17.3), (XB, FY + 0.9, 17.3), (XB, FY + 4.5, 17.5), (X0, FY + 4.5, 17.5)])
        k.box(0.9, 12.8, 1.9, X0 + 0.45, FY + 10.5, 16.2)
        k.box(1.2, 16.0, 0.5, X1 - 0.6, FY + 8.9, 15.6)
        k.face([[lc[0], dr + 0.9, 15.95], [lc[1], dr + 0.9, 15.95], [lc[1], d1, 15.95], [lc[0], d1, 15.95]])      # floor of the light court
        k.box(4.3, 7.4, 0.5, 9.25, -34.2, 17.0)                        # hood of the light court
        if k.lod < 2:
            k.lathe([(2.15, 17.0), (2.15, 17.5), (0.0, 17.7)], 10, 9.25, -37.9)
    with k.use("trim"):                                                # sides and back of the gable above the roofs
        k.box(XB - X0, 0.35, 1.4, CX, FY + 0.72, 15.95)
        with k.along((XB, FY), (XB, FY + 4.4)) as L:
            k.wall(L, 2.0, (), 0, 0, 15.5)
    with k.use("render"):
        with k.along((X1, -29.5), (X0, -29.5)) as L:
            s8.wall(k, L, zb + 1.5, [rect(L * (i + 0.5) / 7, z, 1.1, 1.8) for i in range(7) for z in (7.4, 11.4)] if k.lod < 2 else [], 0.2, 0, -1.5)
        zc = zr - 0.35                                                 # walls of the light court follow the slope of the roof
        k.face([[lc[0], d1, 15.9], [lc[0], dr + 0.9, 15.9], [lc[0], dr + 0.9, zc], [lc[0], d1, zb]][::-1])
        k.face([[lc[1], d1, 15.9], [lc[1], dr + 0.9, 15.9], [lc[1], dr + 0.9, zc], [lc[1], d1, zb]])
        k.face([[lc[0], dr + 0.9, 15.9], [lc[1], dr + 0.9, 15.9], [lc[1], dr + 0.9, zc], [lc[0], dr + 0.9, zc]][::-1])
        k.face([[X1, d0, ze], [X1 - 1.2, d1, zb], [X1 - 1.2, dr, zr]])                                              # ends of the tiled roof
        k.face([[X0 + 0.9, d1, zb], [X0 + 0.9, FY + 4.4, 16.0], [X0 + 0.9, FY + 4.4, 17.55], [X0 + 0.9, dr, zr]])
        for x, s in ((X0, -1), (X1, 1)):                               # party walls: nobody sees them, they keep the light out
            k.face([[x, FY, -1.5], [x, d1, -1.5], [x, d1, zb], [x, dr, 17.0], [x, FY, 15.5]][::s])
    q.skylights(k, (XB, d0, ze), (X1, d0, ze), (XB, dr, zr), [(4.6, 2.0), (10.2, 2.0), (14.0, 2.0)])
    for x in (12.9, 14.7, 16.6):
        for t in (3.2, 6.4):
            q.skylights(k, (0, dr, zr), (1, dr, zr), (0, d1, zb), [(x, t)])


def auditorium(k):
    site = Site(E, N, FRONT)
    ring = site.outline("w188329204")
    court = Polygon([(17.2, -30.5), (25.5, -30.5), (25.5, -7.4), (19.4, -7.4), (17.2, -10.4)])          # yard beside the street house
    wedge = Polygon([(-3.5, 26.6), (-3.5, 32), (11.2, 32), (11.2, 28.0), (4.0, 23.0), (1.0, 26.0)])       # yard behind the stage
    base = q.cut(ring, court, wedge)
    base = max(shapely.get_parts(base), key=lambda g: g.area)
    with k.use("render"):
        k.prism(base, -1.5, 12.0, top=False)
    with k.use("flat"):
        k.flat(base.difference(shapely.Point(*C).buffer(RING - 0.3, quad_segs=16 if k.lod < 2 else 3)), 12.0)
    terrace = Polygon([(-24.2, 3.0), (-18.4, 3.0), (-17.2, 16.0), (-24.4, 16.0)])
    with k.use("terrace"):
        k.flat(terrace, 12.12)
    n = 56 if k.lod < 2 else 40
    with k.at(*C):
        with k.use("render"):
            k.lathe([(RING, 11.8), (RING, 16.5)], n)
            k.lathe([(DRUM, 17.2), (DRUM, 18.5)], n)
        roof = [[(RING - 0.1, 16.45), (RING + 0.25, 16.45), (RING + 0.25, 16.6), (DRUM - 0.1, 17.35)], [(DRUM - 0.1, 18.42), (DRUM + 0.2, 18.42), (DRUM + 0.2, 18.56), (1.3, 19.6)]]
        with k.use("metal"):
            for line in roof if k.lod < 2 else [r[2:] for r in roof]:
                k.lathe(line, n, crease=15)
            k.lathe([(1.3, 19.5), (1.3, 20.5), (1.75, 20.5), (1.75, 20.75), (0, 21.0)] if k.lod < 2 else [(1.6, 19.4), (1.6, 20.9), (0, 21.0)], 14, crease=20)
    a, b, c, d, e = (4.0, 23.0), (17.5, 7.6), (23.55, 13.5), (23.55, 30.4), (11.2, 30.1)                   # stage house: the wall a-b looks at the audience
    foot = Polygon([a, b, c, d, e])
    top, ridge = 20.2, 21.3
    m, far = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (22.6, 26.7)
    with k.use("render"):
        k.prism(foot, 11.8, top, top=False)
        for p, r in ((a, b),):
            k.face([[*a, top], [*b, top], [*m, ridge]])
    with k.use("metal"):
        q.slope(k, [(*a, top), (*m, ridge), (*far, ridge - 0.2), (*e, top)])
        q.slope(k, [(*e, top), (*far, ridge - 0.2), (*d, top)])
        q.slope(k, [(*b, top), (*c, top), (*far, ridge - 0.2), (*m, ridge)])
        q.slope(k, [(*c, top), (*d, top), (*far, ridge - 0.2)])
        # foyer between the street house and the auditorium, and the wing on the right
        for x0, x1, y0, y1, z in ((7.3, 11.6, -29.4, -10.2, 14.2), (11.6, 17.1, -29.4, -10.6, 13.4)):
            k.box(x1 - x0, y1 - y0, z - 11.5, (x0 + x1) / 2, (y0 + y1) / 2, 11.5)
        k.prism(Polygon([(14.0, -9.0), (19.4, -7.4), (23.5, -7.2), (23.5, 13.4), (17.5, 7.6)]), 11.5, 16.6)
        for y in (-27.0, -23.2, -19.4) if k.lod < 2 else ():
            k.box(3.4, 1.7, 0.6, 14.4, y, 13.4)
    if k.lod == 0:
        with k.use("skylight"):
            for x, y in ((-13.5, -13.0), (-8.6, -13.2), (-20.0, -9.0), (-3.2, -15.2), (3.4, -20.5), (4.2, -26.0), (9.4, -20.0), (9.4, -26.0)):
                k.cylinder(0.55, 0.45, x, y, 12.0 if x < 7 else 14.2, n=8)


def build(k):
    materials(k)
    with k.at(0, FY):
        bay(k)
        entrance(k)
        canopy(k)
        right_range(k)
        for x in (-0.5, 7.0, 14.0, 21.0):
            k.flood(x, -9.0, 0.5, 34)
    street_roof(k)
    auditorium(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("operetta_theatre", build, e=E, n=N, front=FRONT, replaces=["w188329204", "w188329198"], rays=(56, 32, 24),
                  info={"name": "Operettszínház", "name_en": "Operetta Theatre", "year": 1894, "architect": "Fellner and Helmer"})
