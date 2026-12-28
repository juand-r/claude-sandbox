"""Budapest Operetta Theatre, Nagymezo utca 17 (Somossy Orfeum, Fellner and Helmer, 1894; rebuilt 1922, 1971 and 2001).

Origin: middle of the block of the auditorium; -y looks to Nagymezo utca (south-west); z = 0 is the terrain at the origin.
Two buildings of the map: the house on the street with the entrance (w188329198, 24.8 x 16.9 m) and the auditorium with the stage behind it (w188329204).
Measured in a photograph of the whole front (Elekes Andor, 23 March 2015), camera fitted to the mapped width with errors of 1 to 7 pixels: axes of the right range 10.04, 15.04 and 19.91, its cornice 15.7 m,
string course 6.1 m, top of the gable 17.8 m, finials 19.5 m, big niche 4.7 m wide and up to 15.9 m high.
Ground floor of the right range as it is since 2018 (three cream arches in dark pink plaster): photographs of 2018 and 2020.
Auditorium from the state aerial photograph of 2016: ring roof of 20.5 m radius, upper roof of 14.3 m, stage house at 45 degrees behind it. That picture leans by 0.18 m for each metre of height (measured at
the cornice of the street house), which gives the places and about 20 m for the stage house.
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

E, N, FRONT = 1527.8, 699.3, 227.7
FY = -46.4                                     # street front
X0, XB, X1 = -1.2, 7.5, 23.6                   # left end, end of the entrance bay, right end
CX = 3.14                                      # middle axis of the entrance bay
AXES = (10.05, 15.0, 19.92)                    # window axes of the right range
BELT, EAVE = 6.12, 15.66                       # string course over the ground floor, top of the main cornice
C, RING, DRUM = (2.1, 8.2), 20.5, 14.4         # auditorium: centre, radius of the ring roof, of the upper roof


def materials(k):
    k.material("pink", "#cb9f99", vary=0.05)
    k.material("rose", "#a06a6b", pattern="rustic", size=(3.2, 0.42), color2="#7c4d50", vary=0.05, line=0.016)
    k.material("trim", "#d5cbc3", vary=0.06)
    k.material("cream", "#d6d0bd", rough=0.6, vary=0.04)
    k.material("marble", "#844b40", rough=0.35, vary=0.14)
    k.material("glass", "#252b30", rough=0.1, kind="window", pattern="panes", size=(0.7, 1.42), color2="#e4e0d6", line=0.1, lit=0.5)
    k.material("shop", "#20262a", rough=0.08, kind="window", pattern="panes", size=(0.66, 3.2), color2="#d8d2be", line=0.12, lit=0.9)
    k.material("door", "#2a2623", rough=0.12, kind="window", pattern="none", lit=0.95)
    k.material("iron", "#1c2022", rough=0.5, metal=0.4, vary=0.04)
    k.material("lace", "#1c2022", rough=0.5, pattern="lattice", size=(0.3, 0.3), line=0.06)
    k.material("pane", "#b9c6c8", rough=0.12, kind="glass")
    k.material("brass", "#a98a42", rough=0.35, metal=0.7, vary=0.05)
    k.material("stone", "#a8977a", vary=0.1)
    k.material("tile", "#b5735a", rough=0.85, pattern="tiles", size=(0.22, 0.34), vary=0.1)
    k.material("metal", "#a4b0b4", rough=0.6, metal=0.15, pattern="seams", size=(0.65, 3.0), vary=0.06, line=0.03)
    k.material("flat", "#96978f", rough=0.95, vary=0.12)
    k.material("render", "#c3bcae", vary=0.1)
    k.material("terrace", "#8d6f63", rough=0.9, pattern="paving", size=(0.5, 0.5), line=0.015, vary=0.08)
    k.material("skylight", "#2c3a42", rough=0.1, kind="glass")
    k.material("plinth", "#94736c", rough=0.6, vary=0.1)
    k.material("lantern", "#ffe9c2", kind="light", lit=0.9)


# ---- entrance bay ------------------------------------------------------------------------------------------------------------------------

GABLE = [(7.72, 15.98), (6.75, 15.98), (6.35, 16.28), (6.05, 16.66), (5.45, 17.24), (4.47, 17.63), (CX, 17.78), (1.75, 17.63), (0.82, 17.24), (0.2, 16.66), (-0.1, 16.28), (-0.48, 15.98), (-1.55, 15.98)]      # upper edge of the cornice, from right to left


def bay(k):
    W = XB - X0
    outer, inner = q.arch_line(CX, 6.0, 13.6, 2.81, k.seg(18, 8)), q.arch_line(CX, 6.0, 13.55, 2.34, k.seg(18, 8))
    wall = Polygon([(X0, 5.9), (XB, 5.9), (XB, 15.6), *[(min(max(x, X0), XB), z - 0.35) for x, z in GABLE], (X0, 15.6)]).buffer(0)
    with k.use("trim"):
        for g in [wall.difference(Polygon(outer))]:
            k.wall(1, 1, (), outline=g)
        q.splay(k, outer, inner, 0.0, 0.55)
    ups = [arched(CX + s * 1.33, 11.45, 1.32, 2.2, n=8 if k.lod < 2 else 3) for s in (-1, 1)]
    low = [rect(CX + s * 1.33, 7.2, 1.3, 2.35) for s in (-1, 1)]
    with k.at(0, 0.55):
        with k.use("pink"):
            k.wall(1, 1, [*ups, *low], 0.22, outline=Polygon(inner), glass="glass")
        with k.use("trim"):
            for (o, _), s in zip(ups, (-1, 1)):
                x = CX + s * 1.33
                if k.lod < 2:
                    ring = arched(x, 13.0, 1.98, 0.99, n=8)[0].difference(arched(x, 12.9, 1.4, 0.8, n=8)[0])
                    s8.relief(k, ring, 0.13)
                    s8.frame(k, (o,), 0.07, 0.06)
                    s8.block(k, x - 0.16, x + 0.16, 13.7, 14.05, 0.2)
                    for t in (-1, 1):
                        q.scroll_console(k, x + t * 0.85, 12.55, 0.26, 0.5, 0.2)
                    s8.strip(k, 1.95, x, 11.25, 0.2, 0.3)
                    if k.lod == 0:
                        s8.relief(k, [(x - 0.85, 11.25), (x - 0.75, 11.02), (x - 0.35, 11.08), (x, 10.92), (x + 0.35, 11.08), (x + 0.75, 11.02), (x + 0.85, 11.25)], 0.12)
            for (o, _), s in zip(low, (-1, 1)):
                x = CX + s * 1.33
                s8.frame(k, (o,), 0.16, 0.1)
                s8.strip(k, 1.85, x, 9.75, 0.16, 0.26)
                if k.lod == 0:
                    s8.relief(k, [(x - 0.75, 9.91), (x + 0.75, 9.91), (x + 0.7, 10.3), (x + 0.3, 10.36), (x - 0.3, 10.36), (x - 0.7, 10.3)], 0.1)
                    q.cartouche(k, x, 10.38, 0.62, 0.8, 0.18)
            if k.lod == 0:                                             # shield with garlands under the arch
                q.cartouche(k, CX, 14.68, 1.25, 1.3, 0.14, "brass")
                for s in (-1, 1):
                    q.swag(k, CX + s * 0.72, CX + s * 1.42, 14.82, 0.28)
                    s8.relief(k, [(CX + s * 1.5 - 0.07, 14.95), (CX + s * 1.5 + 0.07, 14.95), (CX + s * 1.5 + 0.05, 14.35), (CX + s * 1.5 - 0.05, 14.35)][::1], 0.1)
    # consoles in the slanting reveal: ten in the arch, small leaves down the sides
    if k.lod == 0:
        with k.use("trim"):
            for a in np.linspace(14, 166, 10):
                with k.at(CX + 2.72 * math.cos(math.radians(a)), 0.2, 13.58 + 2.72 * math.sin(math.radians(a)), yaw=0, roll=a - 90):
                    k.box(0.22, 0.34, 0.22, 0, 0.02, -0.2, bottom=True)
            for s in (-1, 1):
                for z in np.arange(8.8, 13.6, 0.8):
                    k.box(0.14, 0.12, 0.22, CX + s * 2.6, 0.16, z, bottom=True)
    # statue of a woman with a harp (Karoly Antal) on a bracket between the lower windows
    with k.use("trim"):
        s8.block(k, CX - 0.52, CX + 0.52, 6.95, 7.55, 0.1)
        k.box(1.15, 0.85, 0.75, CX, 0.12, 7.45, bottom=True); k.box(1.35, 1.0, 0.14, CX, 0.12, 8.2, bottom=True)
    if k.lod < 2:
        with k.use("stone"), k.nocollide():
            k.statue(2.45, "robe", CX, 0.1, 8.34, yaw=8, res=0.06, tris=850)
            k.tube([(CX + 0.3, -0.15, 9.85), (CX + 0.62, -0.2, 10.2), (CX + 0.55, -0.15, 10.55)], 0.055, 5)
            k.tube([(CX - 0.3, 0.05, 9.95), (CX - 0.62, -0.1, 10.1), (CX - 0.5, -0.2, 10.6)], 0.06, 5)
    # piers beside the niche: panel, monogram shield, pair of consoles
    for x in (-0.44, 6.72):
        with k.use("trim"):
            s8.block(k, x - 0.82, x + 0.78, 6.15, 8.05, 0.12)
            s8.strip(k, 1.72, x, 8.05, 0.2, 0.26)
            if k.lod == 0:
                f = Polygon([(x - 0.6, 8.75), (x + 0.6, 8.75), (x + 0.6, 12.5), (x - 0.6, 12.5)])
                s8.relief(k, f.difference(f.buffer(-0.1, join_style="mitre")), 0.05)
                q.cartouche(k, x, 13.7, 0.95, 1.15, 0.16, "brass")
                q.swag(k, x - 0.4, x + 0.4, 13.05, 0.35, 0.14, 0.1)
                s8.relief(k, [(x - 0.12, 12.55), (x + 0.12, 12.55), (x + 0.3, 13.0), (x, 13.15), (x - 0.3, 13.0)], 0.1)
                for s in (-1, 1):
                    q.scroll_console(k, x + s * 0.3, 14.55, 0.36, 0.8, 0.42)
            s8.block(k, x - 0.8, x + 0.76, 15.35, 15.5, 0.3)
    # gable: cornice that swings up over the arch, archivolt below it
    line = GABLE if k.lod < 2 else GABLE[:2] + GABLE[3:10:2] + GABLE[-2:]
    with k.use("trim"):
        if k.lod == 2:
            q.moulding(k, line, [(0.0, 0.0), (0.0, 0.7), (-0.55, 0.45), (-0.6, 0.0)])
        else:
            q.moulding(k, line, [(0.04, -1.2), (0.0, 0.8), (-0.09, 0.78), (-0.12, 0.66), (-0.34, 0.62), (-0.36, 0.36), (-0.52, 0.33), (-0.54, 0.16), (-0.68, 0.14), (-0.7, 0.0)])
            q.moulding(k, q.arc(CX, 13.6, 2.81, 2.81, 12, 168, k.seg(18, 8)), [(0.34, 0.0), (0.32, 0.12), (0.1, 0.16), (0.0, 0.0)])
        for s, x in ((-1, line[-1][0]), (1, line[0][0])):              # ends of the cornice towards the neighbours
            k.face([[x, y, z] for y, z in ((0.4, 15.36), (0, 15.36), (-0.3, 15.5), (-0.6, 15.68), (-0.82, 15.98), (0.4, 15.98))][::s])
        if k.lod == 0:
            for s in (-1, 1):
                q.swag(k, CX + s * 1.95, CX + s * 2.85, 16.0 if s > 0 else 16.0, 0.35, 0.16, 0.14)
    with k.use("trim"):                                                # posts with lyres
        for x in (-0.44, 6.68):
            k.box(1.28, 1.0, 1.55, x, 0.55, 15.9); k.box(1.46, 1.18, 0.16, x, 0.55, 17.36, bottom=True)
            if k.lod < 2:
                k.box(0.75, 0.6, 0.22, x, 0.5, 17.52)
                lyre = Polygon([(x - 0.34, 17.74), (x + 0.34, 17.74), (x + 0.42, 18.1), (x + 0.24, 18.4), (x + 0.3, 18.78), (x - 0.3, 18.78), (x - 0.24, 18.4), (x - 0.42, 18.1)])
                k.plate(lyre, 0.4, 0.3)
                k.lathe([(0, 18.78), (0.3, 18.78), (0.34, 18.95), (0.24, 19.15), (0.12, 19.25), (0.2, 19.36), (0.0, 19.55)], 7, x, 0.5, crease=50)
            else:
                k.box(0.6, 0.5, 1.9, x, 0.5, 17.5)
    # balcony behind the canopy
    with k.use("trim"):
        k.box(5.9, 0.5, 0.3, CX, -0.2, 5.95, bottom=True)
        s8.balusters(k, [(CX - 2.75, -0.25), (CX - 0.6, -0.25)], 0.85, 6.25, step=0.3, post=9, w=0.24, r=0.09, n=5)
        s8.balusters(k, [(CX + 0.6, -0.25), (CX + 2.75, -0.25)], 0.85, 6.25, step=0.3, post=9, w=0.24, r=0.09, n=5)


def entrance(k):
    """Portal between two leaning piers: flat arch, three double doors behind it, step."""
    a = lambda w, h, n=14: Polygon([(CX - w, -1.5), (CX + w, -1.5), *q.arc(CX, 3.85, w, h, 0, 180, k.seg(n, 6))])
    gate = a(2.66, 1.55)
    with k.at(0, -0.12):
        with k.use("rose"):
            k.wall(XB - X0, 1, [(gate, "open")], 1.2, outline=Polygon([(X0, -1.5), (XB, -1.5), (XB, 5.95), (X0, 5.95)]), reveal="cream")
        with k.use("cream"):
            if k.lod < 2:
                q.moulding(k, q.arc(CX, 3.85, 2.66, 1.55, 0, 180, k.seg(16, 6)), [(0.2, 0.0), (0.18, 0.1), (0.04, 0.14), (0.0, 0.0)])
                for s in (-1, 1):
                    q.scroll_console(k, CX + s * 2.55, 3.05, 0.3, 0.85, 0.32)
    with k.at(0, 1.08):
        leaves = [rect(CX + x, 0.62, 0.52, 2.2, "door") for x in (-2.1, -1.35, -0.38, 0.38, 1.35, 2.1)] if k.lod < 2 else [rect(CX + x, 0.62, 1.25, 2.2, "door") for x in (-1.72, 0, 1.72)]
        top = [(gate.intersection(s8.box_poly(CX + x0, 3.72, CX + x1, 5.28)).buffer(-0.06, join_style="mitre"), "door") for x0, x1 in ((-2.6, -0.92), (-0.84, 0.84), (0.92, 2.6))]
        with k.use("cream"):
            k.wall(1, 1, leaves + top, 0.1, outline=gate, door="door")
        if k.lod == 0:
            with k.use("brass"):
                for x in (-1.72, 0, 1.72):
                    s8.block(k, CX + x - 0.72, CX + x + 0.72, 0.14, 0.5, 0.03)
                for x in (-2.1, -1.35, -0.38, 0.38, 1.35, 2.1):
                    for z in (0.75, 0.95, 1.12):
                        s8.block(k, CX + x - 0.3, CX + x + 0.3, z, z + 0.035, 0.05)
    with k.use("marble"):
        k.box(5.3, 2.0, 1.62, CX, 0.1, -1.5)
    for s in (-1, 1):
        x = CX + s * 3.5
        with k.use("marble"):
            k.box(1.62, 1.0, 2.15, x, -0.22, -1.5); k.box(1.72, 1.08, 0.12, x, -0.22, 0.65, bottom=True)
        with k.use("rose"):
            foot = [(-0.75, -0.62), (0.75, -0.62), (0.75, 0.2), (-0.75, 0.2)]
            head = [(-0.68, -0.48), (0.68, -0.48), (0.68, 0.2), (-0.68, 0.2)]
            for i in range(4):
                j = (i + 1) % 4
                k.face([[x + foot[i][0], foot[i][1], 0.77], [x + foot[j][0], foot[j][1], 0.77], [x + head[j][0], head[j][1], 3.75], [x + head[i][0], head[i][1], 3.75]])
        with k.use("cream"), k.at(0, -0.4):
            k.box(1.62, 0.95, 0.2, x, 0.1, 3.62, bottom=True)
            if k.lod < 2:
                s8.relief(k, [(x - 0.8, 3.82), (x + 0.8, 3.82), (x + 0.62, 3.95), *q.arc(x, 3.9, 0.55, 0.42, 10, 170, 6), (x - 0.62, 3.95)], 0.3, y=0.3)
                q.oval_ring(k, x, 3.15, 0.27, 0.36, 0.12, 0.28)
        if k.lod < 2:
            with k.use("iron"), k.at(0, -0.56):
                k.box(0.95, 0.14, 1.5, x, 0.0, 0.98)
                k.lathe([(0.05, 2.9), (0.14, 2.95), (0.17, 3.28), (0.06, 3.42), (0.0, 3.55)], 6, x, -0.22, crease=20)
            with k.use("lantern"), k.nocollide():
                k.lathe([(0.12, 2.98), (0.15, 3.26)], 6, x, -0.78, crease=5)
            with k.use("skylight"):
                s8.block(k, x - 0.38, x + 0.38, 1.08, 2.35, 0.08, y=-0.62)
        k.lamp(x, -1.0, 3.1, 6)


def canopy(k):
    """Fan of wrought iron and glass over the entrance: the rim lies higher than the beam at the wall."""
    n = k.seg(18, 8)
    t = np.linspace(0, math.pi, n + 1)
    rim = [(CX - 4.2 * math.cos(a), -0.35 - 2.75 * math.sin(a) ** 0.75) for a in t]
    z0, z1, zw = 6.12, 6.42, 5.93
    foot = [(CX + (x - CX) * 0.62, -0.13) for x, y in rim]
    with k.use("pane"), k.nocollide():
        for a, b, c, d in zip(rim[:-1], rim[1:], foot[1:], foot[:-1]):
            f = [[*d, zw], [*a, z0], [*b, z0], [*c, zw]]
            k.face(f); k.face([[x, y, z - 0.03] for x, y, z in f][::-1])
    if k.lod == 2:
        return
    with k.use("iron"), k.nocollide():
        for z, r in ((z0, 0.05), (z1, 0.06)):
            k.tube([(x, y, z) for x, y in rim], r, 4, caps=False)
        k.box(5.4, 0.12, 0.14, CX, -0.14, zw - 0.06, bottom=True)
        if k.lod == 0:
            for (x, y), (u, v) in zip(rim[1:-1], foot[1:-1]):
                m = ((x + u) / 2, (y + v) / 2, zw + 0.02)
                k.tube([(u, v, zw), m, (x, y, z0)], 0.03, 4, caps=False)
            for i, ((xa, ya), (xb, yb)) in enumerate(zip(rim[:-1], rim[1:])):       # palmettes on the rim
                if i % 2 == 0:
                    with k.along((xa, ya), (xb, yb), z1) as L:
                        s8.relief(k, [(L / 2 + 0.26 * math.cos(a), 0.36 * math.sin(a)) for a in np.linspace(0, math.pi, 7)], 0.04)
    with k.use("lace"), k.nocollide():
        for a, b in zip(rim[:-1], rim[1:]):
            s8.sheet(k, [[*a, z0], [*b, z0], [*b, z1], [*a, z1]])
        for s in (-1, 1):                                              # scrollwork from the piers up to the rim
            x = CX + s * 4.05
            s8.sheet(k, [[x, -0.1, 4.05], [x, -0.75, 4.2], [x, -1.35, 5.5], [x, -1.25, 6.12], [x, -0.1, 6.12]])
            x = CX + s * 2.85
            s8.sheet(k, [[x, -0.1, 4.05], [x, -0.6, 4.2], [x, -1.0, 5.4], [x, -1.4, 6.0], [x, -0.1, 6.0]])
    if k.lod == 0:
        with k.use("iron"), k.nocollide():
            for s in (-1, 1):
                for x, o in ((CX + s * 4.05, 1.35), (CX + s * 2.85, 1.05)):
                    k.tube([(x, -0.55, 4.05), (x, -0.8, 4.45), (x, -o, 5.4), (x, -o - 0.1, 6.1)], 0.04, 4, caps=False)
                    k.tube([(x, -0.12, 5.9), (x, -0.55, 5.85), (x, -0.62, 5.3), (x, -0.3, 5.15), (x, -0.2, 5.45)], 0.03, 4, caps=False)


# ---- right range -------------------------------------------------------------------------------------------------------------------------

def right_range(k):
    L = X1 - XB
    curve = k.seg(12, 6) if k.lod < 2 else 4
    gates = [Polygon([(x - 1.36, 0.18), (x + 1.36, 0.18), *q.arc(x, 3.85, 1.36, 1.36, 0, 180, curve)]) for x in AXES]
    frames = [Polygon([(x - 1.86, -0.05), (x + 1.86, -0.05), *q.arc(x, 3.85, 1.86, 1.8, 0, 180, curve)]) for x in AXES]
    side = rect(23.13, 0.15, 0.68, 2.3, "door")
    with k.use("rose"):
        k.wall(L, 1, [(f, "open") for f in frames] + [side], 0.0, outline=s8.box_poly(XB, 0.72, X1, BELT))
    with k.use("plinth"):
        k.wall(L, 1, [(f, "open") for f in frames] + [side], 0.0, outline=s8.box_poly(XB, -1.5, X1, 0.72))
    for x, g, f in zip(AXES, gates, frames):
        with k.use("cream"), k.at(0, -0.06):
            low = [(g.intersection(s8.box_poly(x + a, 0.3, x + b, 3.3)), "window") for a, b in ((-1.3, 1.3),)]
            top = [(g.intersection(s8.box_poly(x + a, 3.86, x + b, 5.2)).buffer(-0.02), "window") for a, b in (((-1.3, -0.5), (-0.42, 0.42), (0.5, 1.3)) if k.lod < 2 else ((-1.3, 1.3),))]
            k.wall(1, 1, low + top, 0.16, outline=f.intersection(s8.box_poly(0, -1.5, 40, 9)), glass="shop")
            edge = shapely.LineString(f.exterior.coords)
            for a, b in zip(list(f.exterior.coords)[1:-1], list(f.exterior.coords)[2:]):
                k.face([[a[0], 0.06, a[1]], [b[0], 0.06, b[1]], [b[0], 0, b[1]], [a[0], 0, a[1]]])
            if k.lod < 2:
                s8.block(k, x - 0.18, x + 0.18, 5.2, 5.72, 0.14)
    if k.lod < 2:
        with k.use("cream"):
            for x in (12.62, 17.46):
                q.oval_ring(k, x, 4.95, 0.4, 0.42, 0.15, 0.1, 14)
    # upper storeys: pairs of round-headed windows below, straight ones above
    first = [arched(x + s * 0.61, 7.18, 0.7, 2.24, n=8 if k.lod < 2 else 2) for x in AXES for s in (-1, 1)]
    second = [rect(x + s * 0.57, 11.5, 0.72, 2.08) for x in AXES for s in (-1, 1)]
    with k.use("pink"):
        z0, z1 = (6.4, 14.45) if k.lod < 2 else (BELT, EAVE - 0.5)              # level 2 has no string course and no architrave
        s8.wall(k, L, z1 - z0, first + second, 0.24, XB, z0)
    with k.use("trim"):
        for x in AXES:
            if k.lod < 2:
                f = Polygon([(x - 1.26, 11.46), (x + 1.26, 11.46), (x + 1.26, 13.75), (x + 1.36, 13.78), (x + 1.36, 14.06), (x - 1.36, 14.06), (x - 1.36, 13.78), (x - 1.26, 13.75)])
                s8.relief(k, f.difference(shapely.union_all([second[i][0] for i in range(6) if abs(second[i][0].centroid.x - x) < 1.2])), 0.12)
                s8.strip(k, 3.0, x, 11.2, 0.26, 0.3)
                arches = shapely.union_all([arched(x + s * 0.61, 8.5, 1.2, 1.2 + 0.3, n=8)[0] for s in (-1, 1)] + [s8.box_poly(x - 0.24, 7.1, x + 0.24, 8.8)])
                s8.relief(k, arches.difference(shapely.union_all([o[0] for o in first if abs(o[0].centroid.x - x) < 1.2])), 0.12)
            if k.lod == 0:
                q.cartouche(k, x, 14.0, 0.5, 0.75, 0.2)                                       # ornament over the upper windows
                for s in (-1, 1):
                    s8.relief(k, [(x + s * 0.3, 13.85), (x + s * 1.05, 13.8), (x + s * 0.95, 14.0), (x + s * 0.3, 14.15)][::s], 0.17)
                q.cartouche(k, x, 10.55, 0.62, 1.05, 0.22)                                    # mask between two garlands under the sill
                s8.relief(k, [(x - 1.3, 11.2), (x - 1.32, 10.85), (x - 0.9, 10.95), (x - 0.4, 10.8), (x + 0.4, 10.8), (x + 0.9, 10.95), (x + 1.32, 10.85), (x + 1.3, 11.2)], 0.1)
                for s in (-1, 1):
                    q.swag(k, x + s * 0.38, x + s * 1.05, 10.7, 0.32, 0.17, 0.13)
                    q.scroll_console(k, x + s * 1.18, 8.0, 0.22, 0.5, 0.18)
            # balustrade
            k.box(2.5, 0.42, 0.12, x, -0.16, 6.42, bottom=True)
            s8.balusters(k, [(x - 1.1, -0.2), (x + 1.1, -0.2)], 0.68, 6.46, step=0.27, post=1.1, w=0.22, r=0.08, n=5)
        # pedestals and pilasters, pairs between the axes
        for x0, x1, ps in ((7.72, 8.56, (8.12,)), (11.62, 13.5, (12.14, 13.06)), (16.55, 18.42, (17.05, 17.96)), (21.5, 23.5, (22.02, 22.95))):
            if k.lod == 2:                                             # each pair becomes one white strip
                s8.block(k, x0 + 0.1, x1 - 0.1, 6.4, 14.5, 0.16)
                continue
            s8.block(k, x0, x1, 6.4, 8.1, 0.18)
            s8.strip(k, x1 - x0 + 0.12, (x0 + x1) / 2, 8.1, 0.22, 0.3)
            for x in ps:
                s8.pilaster(k, 0.66, 0.16, 14.45 - 8.32, x, 8.32, cap=0.8)
                if k.lod == 0:
                    q.scroll_console(k, x, 14.72, 0.34, 0.5, 0.36)
        path = [(XB, 0), (X1, 0)]
        k.sweep([(0, 0), (0.1, 0.03), (0.16, 0.2), (0.26, 0.24), (0.26, 0.3), (0, 0.34)], path, z=BELT)
        s8.block(k, XB, X1, 14.45, 14.75, 0.2)
        if k.lod < 2:
            k.wall(L, 0.75, (), 0.0, XB, 14.7)
        k.sweep([(0, 0), (0.16, 0.02), (0.18, 0.1), (0.5, 0.16), (0.56, 0.32), (0.7, 0.4), (0.7, 0.5), (0, 0.54)] if k.lod == 0 else [(0, 0), (0.65, 0.3), (0.7, 0.5), (0, 0.54)] if k.lod == 1 else [(0, -0.7), (0.7, 0.4), (0, 0.54)], path, z=EAVE - 0.5)
        s8.dentils(k, path, 0.26, 0.14, 0.12, 0.13, EAVE - 0.63)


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
