"""Church of Saint Elizabeth on Rozsak tere (Imre Steindl, 1893 to 1901), brick Gothic.

Origin: middle of the outline on the map; the front with the two towers looks to the north-west (towards -y). z = 0 is the square.
Dimensions
  outline   OpenStreetMap w25277227: 40 x 66.8 m; front 28.3 m wide, body 23.4 m, choir 10.8 m, chapels at the transept to x = +-20
  heights   photograph 03, with the camera solved from the outline and the axes of the towers (19.8 m apart; camera 44 m before the front, tilted 16 degrees): towers 61 m to their tips;
            drawn 5 % higher, 64 m, because the solution is uncertain by about that much. The 76 m that the press gives do not fit any photograph (docs/landmarks.md).
            From the same photograph: balcony 5.8, middle of the rose 10.6, string course 14.1, gable 24.9, clocks 23.7, end of the square storeys 25.5, of the octagon 36.2.
  back      photograph 06 (choir, transept, chapels), photograph 09 (length of the roof, ridge turret)
Guessed: ridge 23.6 m, the five bays of the aisles (only their gables show in photographs 07 and 09), the top of the ridge turret (43 m).

    python landmarks/st_elizabeth_church.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview
from landmarks import shared_4 as s4
from landmarks import shared_group8 as s8
from landmarks import shared_group12 as g12
from landmarks import shared_lipotvaros as lipot

EAVE, RIDGE = 15.0, 23.6
TX, TY, TW = 9.9, -29.4, 2.9                    # axis of the right tower, half its width
APSE = [(5.4, 12.0), (5.4, 27.0), (4.2, 30.6), (1.7, 32.9), (-1.7, 32.9), (-4.2, 30.6), (-5.4, 27.0), (-5.4, 12.0)]
CHAPEL = [(11.6, 1.2), (16.6, 1.8), (19.8, 4.9), (20.0, 8.3), (17.5, 11.4), (13.6, 12.6)]


def materials(k):
    k.material("brick", "#a49679", pattern="brick", size=(0.29, 0.085), color2="#8c7b58", vary=0.1, line=0.01)
    k.material("trim", "#bfb49b", rough=0.9, vary=0.1)
    k.material("plinth", "#a59b86", rough=0.9, pattern="ashlar", size=(1.2, 0.5), color2="#827968", vary=0.1, line=0.012)
    k.material("roof", "#565c65", rough=0.7, pattern="scales", size=(0.32, 0.26), vary=0.12)
    k.material("spire", "#b3a58a", rough=0.9, pattern="bands", size=(1.3, 0.5), color2="#94805c", vary=0.09)
    k.material("glass", "#23292b", rough=0.12, kind="window", pattern="panes", size=(0.42, 0.42), color2="#3f4443", line=0.035, lit=0.25)
    k.material("shade", "#35312a", rough=0.9, pattern="bands", size=(0.16, 0.12), color2="#17150f", vary=0.08)
    k.material("door", "#3c332b", rough=0.7, pattern="planks", size=(0.24, 2.4), color2="#211b16", vary=0.1, line=0.02)
    k.material("mosaic", "#a88f6d", rough=0.7, pattern="tiles", size=(0.55, 0.55), color2="#9a6a4a", color3="#b9ab8c", vary=0.1)
    k.material("picture", "#7d5a42", rough=0.7, pattern="ashlar", size=(0.5, 1.1), color2="#a98a4e", vary=0.35, line=0.05)
    k.material("metal", "#40454a", rough=0.6, metal=0.3, vary=0.08)
    k.material("clock", "#d8d6cb", rough=0.5, vary=0.02)
    k.material("black", "#1c1c1b", rough=0.6, vary=0.05)
    k.material("gold", "#a98a45", rough=0.4, metal=0.6, vary=0.06)
    k.material("step", "#a9a295", rough=0.9, vary=0.08)
    k.material("statue", "#aaa293", rough=0.9, vary=0.08)


def tower(k, s):
    """Tower with its axis at the origin; s: side (+1 right), the outer side lies there."""
    w = TW
    ring = g12.rect_ring(-w, w, -w, w)
    deep = [(1.35, 0.0), (1.35, 5.8), (1.05, 6.5), (1.05, 13.2), (0.62, 14.3), (0.62, 21.6), (0.0, 23.0)]
    for i, (a, b) in enumerate(g12.sides(ring)):
        face = "front right back left".split()[i]
        hidden = face == ("left" if s > 0 else "right") or face == "back"             # towards the nave: plain below the roof
        wins = [dict(x=w + c, z=14.8, w=1.25, h=7.0, lights=0, depth=0.35, inset=0.1, glass="shade", sill=False) for c in (-0.82, 0.82)]
        if not hidden:
            wins += [dict(x=w, z=8.2, w=0.42, h=4.6, lights=0, depth=0.3, inset=0.04, glass="shade", sill=False), dict(x=w, z=2.2, w=0.36, h=1.8, lights=0, depth=0.3, inset=0.04, glass="shade", sill=False)]
        with k.use("brick"):
            g12.lancet_wall(k, a, b, 1.1 if not hidden else -0.5, 23.4, wins, top=[(2 * w, 25.5), (2 * w - 0.9, 25.5), (2 * w - 0.9, 24.3), (w + 2.0, 24.3), (w, 27.8), (w - 2.0, 24.3), (0.9, 24.3), (0.9, 25.5), (0, 25.5)])
        with k.along(a, b) as L:
            if not hidden:
                with k.use("plinth"):
                    s8.block(k, 0, L, -0.8, 1.1, 0.14)
            with k.use("trim"):
                if k.lod < 2:
                    for z in ((5.8, 14.1) if not hidden else (14.1,)):
                        s4.string(k, L, z)
                    s4.string(k, L, 22.3, 0.12, 0.18)
                s4.gable_coping(k, 4.0, 3.5, 24.3, out=0.22, t=0.24, depth=0.3, x=w, crockets=7, size=0.24)
                s4.finial(k, 0.26, 1.2, w, 0, 28.0)
                if k.lod == 0:
                    with k.nocollide():
                        lipot.colonnette(k, w, 0.05, 14.8, 5.6, 0.12)
            with k.at(0, 0, 0):
                g12.clock(k, w, 23.9, 0.88, rim="trim")
            with k.use("brick"):
                for x in ((0.42, L - 0.42) if not hidden else ()):
                    s4.buttress(k, 0.84, deep, x)
            if not hidden and k.lod < 2:
                with k.use("trim"):
                    for x in (0.42, L - 0.42):
                        s4.pinnacle(k, 0.55, 3.0, x, -0.95, 13.6, crockets=3)
                        s8.block(k, x - 0.46, x + 0.46, 5.75, 6.0, 1.45); s8.block(k, x - 0.46, x + 0.46, 13.1, 13.3, 1.12)
    with k.use("trim"):
        for x, y in ring:
            s4.pinnacle(k, 0.62, 6.0, x * 0.88, y * 0.88, 25.4, crockets=5)
        k.flat(g12.rect_ring(-w, w, -w, w), 25.4)
    # gables run back to the octagon
    r = 2.65
    for i in range(4):
        with k.at(yaw=90 * i), k.use("roof"):
            k.face([[2.0, -w, 24.3], [2.0, -r + 0.6, 24.3], [0, -r + 0.6, 27.8], [0, -w, 27.8]]); k.face([[-2.0, -r + 0.6, 24.3], [-2.0, -w, 24.3], [0, -w, 27.8], [0, -r + 0.6, 27.8]])
    # octagon with louvred windows, crown of gables, spire
    oct_ = g12.octagon(r)
    for a, b in g12.sides(oct_):
        L = math.dist(a, b)
        with k.use("brick"):
            g12.lancet_wall(k, a, b, 25.4, 36.4, [dict(x=L / 2, z=29.0, w=1.05, h=5.3, lights=0, depth=0.3, inset=0.09, glass="shade", sill=False)] if k.lod < 2 else ())
        with k.along(a, b), k.use("trim"):
            if k.lod < 2:
                s4.string(k, L, 28.2, 0.1, 0.16); s4.string(k, L, 35.6, 0.2, 0.35)
            if k.lod == 0:
                s4.pierced(k, [(0.1, 36.0), (L - 0.1, 36.0), (L - 0.1, 37.6), (L / 2, 40.0), (0.1, 37.6)], [s4.lancet(L / 2 + c, 36.4, 0.62, 1.9, n=3) for c in (-0.42, 0.42)])
                s4.gable_coping(k, L - 0.2, 2.4, 37.6, out=0.1, t=0.16, depth=0.25, x=L / 2, crockets=3, size=0.2)
                s4.finial(k, 0.18, 0.9, L / 2, 0, 40.1)
        if k.lod < 2:
            with k.use("trim"):
                s4.pinnacle(k, 0.42, 4.6, a[0] * 1.02, a[1] * 1.02, 36.0, crockets=4, gablets=False)
                if k.lod == 0:
                    lipot.colonnette(k, a[0], a[1], 28.4, 7.2, 0.14)
    with k.use("trim"):
        k.flat(oct_, 36.3)
    with k.use("spire"):
        k.pyramid(g12.octagon(1.95) if k.lod < 2 else g12.rect_ring(-1.9, 1.9, -1.9, 1.9), 26.4, 36.3)
    with k.use("trim"):
        s4.finial(k, 0.62, 2.0, 0, 0, 61.9)


def front(k):
    """Middle part between the towers: gable with the rose and the niche of statues, portal, galleries, doors of the aisles."""
    y, w = -31.2, 4.4
    with k.at(0, y, 0):
        rose = s4.circle(0, 10.6, 2.35, 28 if k.lod == 0 else 14)
        niche = s4.lancet(0, 14.3, 5.3, 5.2, 0.62, 7 if k.lod == 0 else 3)
        door = s4.lancet(0, 1.1, 2.6, 4.2, 0.6, 5)
        with k.use("brick"):
            s4.pierced(k, [(-w, 1.1), (w, 1.1), (w, 17.4), (0, 24.9), (-w, 17.4)], [rose, niche, door] if k.lod < 2 else [])
        with k.use("plinth"):
            s8.block(k, -w, -1.3, -0.6, 1.1, 0.12); s8.block(k, 1.3, w, -0.6, 1.1, 0.12)
            if k.lod == 2:                                          # stands for the steps
                s8.block(k, -1.3, 1.3, -0.6, 1.1, 0.12)
        with k.use("brick"):                                        # back of the gable, which stands higher than the roof
            s4.sheet(k, [(-w, 14.0), (w, 14.0), (w, 17.4), (0, 24.9), (-w, 17.4)], 1.0, back=True)
        if k.lod == 2:
            with k.use("glass"):
                s4.sheet(k, rose, -0.04)
            with k.use("picture"):
                s4.sheet(k, niche, -0.04)
        else:
            with k.use("trim"):
                s4.rim(k, rose, 0, 0.6); s4.rim(k, niche, 0, 0.9)
                if k.lod == 0:                                      # tracery of the rose: a ring of ten leaves and ten rounds
                    holes = [Polygon(s4.circle(0, 10.6, 0.42, 10))]
                    for i in range(10):
                        a = 2 * math.pi * i / 10
                        c, q = math.cos(a), math.sin(a)
                        leaf = [(0.55, 0.0), (0.95, -0.2), (1.32, -0.27), (1.5, 0.0), (1.32, 0.27), (0.95, 0.2)]
                        holes.append(Polygon([(u * c - v * q, 10.6 + u * q + v * c) for u, v in leaf]))
                        a += math.pi / 10
                        holes.append(Polygon(s4.circle(1.78 * math.cos(a), 10.6 + 1.78 * math.sin(a), 0.36, 9)))
                    s4.sheet(k, Polygon(rose).difference(shapely.union_all(holes)), 0.32)
                    s4.sheet(k, Polygon(s4.circle(0, 10.6, 2.75, 28)).difference(Polygon(rose)), -0.08); g12.arc_sweep(k, [(2.75, 0), (2.75, -0.08)], 10.6, 0, 360, 28)
            with k.use("glass"):
                s4.sheet(k, rose, 0.45)
            with k.use("picture"):
                s4.sheet(k, niche, 0.9)
            with k.use("mosaic"):
                s4.sheet(k, shapely.box(-2.95, 7.75, 2.95, 13.6).difference(Polygon(s4.circle(0, 10.6, 2.75 if k.lod == 0 else 2.35, 28 if k.lod == 0 else 14))), -0.04)
            with k.use("trim"):
                for x0, x1, z0, z1 in ((-3.15, -2.95, 7.6, 13.8), (2.95, 3.15, 7.6, 13.8), (-2.95, 2.95, 13.6, 13.8), (-2.95, 2.95, 7.6, 7.75)):
                    s8.block(k, x0, x1, z0, z1, 0.12)
                if k.lod == 0:                                      # seven statues under small canopies, the tallest in the middle
                    for i, h in enumerate((1.5, 1.9, 2.2, 2.7, 2.2, 1.9, 1.5)):
                        x = (i - 3) * 0.7
                        with k.use("statue"):
                            k.statue(h, "robe", x, 0.55, 14.75, res=0.09, tris=160)
                        k.box(0.09, 0.3, h + 0.6, x - 0.35, 0.6, 14.3)
                    k.box(5.0, 0.8, 0.4, 0, 0.5, 14.3)
        with k.use("trim"):
            s4.gable_coping(k, 2 * w, 7.5, 17.4, out=0.3, t=0.35, depth=0.6, crockets=13, size=0.3)
            k.box(0.5, 0.5, 0.8, 0, 0.15, 25.0)
            if k.lod < 2:
                s4.string(k, 2 * w, 13.95, 0.16, 0.25, -w); s4.string(k, 2 * w, 5.6, 0.2, 0.3, -w)
                k.box(7.0, 0.7, 0.25, 0, -0.35, 5.75, bottom=True)
        if k.lod == 0:
            with k.use("trim"), k.at(-3.3, -0.55, 5.95):
                s8.balusters(k, [(0, 0), (6.6, 0)], h=0.95, step=0.34)
        with k.use("statue"):
            k.statue(2.6, "robe", 0, 0.15, 25.8, res=0.08, tris=400)
        with k.use("brick"):
            for x in (-3.85, 3.85):
                s4.buttress(k, 0.95, [(1.3, 0), (1.3, 5.8), (1.0, 6.4), (1.0, 13.0), (0.6, 14.0), (0.6, 17.2)], x)
        with k.use("trim"):
            for x in (-3.85, 3.85):
                s4.pinnacle(k, 0.75, 5.0, x, -0.3, 17.2, crockets=5); s4.pinnacle(k, 0.6, 3.2, x, -0.85, 13.1, crockets=4)
        # portal: two columns, pointed arch under a crocketed gable
        if k.lod < 2:
            s4.doorway(k, door, 0.0, 0.7)
            with k.use("trim"), k.at(0, -1.5, 0):
                arch = s4.lancet(0, 1.1, 2.5, 4.0, 0.62, 5)
                s4.slab(k, Polygon([(-1.9, 4.1), (1.9, 4.1), (1.9, 4.6), (0, 7.8), (-1.9, 4.6)]).difference(Polygon(arch)), 0, 0.45)
                for s in (-1, 1):
                    k.lathe([(0.34, 0.0), (0.34, 0.5), (0.24, 0.65), (0.2, 2.55), (0.34, 3.0), (0.34, 3.1)], 10, s * 1.58, 0.25, 1.0)
                    k.box(0.35, 1.5, 0.5, s * 1.72, 0.75, 4.1, bottom=True)
                s4.gable_coping(k, 3.9, 3.2, 4.6, out=0.12, t=0.22, depth=0.5, crockets=5, size=0.22); s4.finial(k, 0.25, 1.0, 0, 0.2, 7.9)
            with k.use("roof"):
                k.face([[1.9, -1.5, 4.6], [1.9, 0, 4.6], [0, 0, 7.8], [0, -1.5, 7.8]]); k.face([[-1.9, 0, 4.6], [-1.9, -1.5, 4.6], [0, -1.5, 7.8], [0, 0, 7.8]])
            with k.use("step"):
                k.box(4.6, 2.4, 1.1, 0, -1.2, 0)
                g12.steps(k, -2.3, 2.3, -2.4, 1.1, 7)
        else:
            with k.use("door"):
                s4.sheet(k, door, -0.05)
    # fronts of the aisles
    for s in (-1, 1):
        x0, x1 = (4.4, 7.1) if s > 0 else (-7.1, -4.4)
        with k.at(x0, -30.8, 0):
            c = 1.35
            d = s4.lancet(c, 1.1, 1.7, 3.9, 0.5, 4)
            hole = s4.gothic_window(k, c, 7.4, 1.6, 4.9, 2, 0.5, 0.16, hood=0.16)
            with k.use("brick"):
                s4.pierced(k, [(0, 1.1), (2.7, 1.1), (2.7, 14.1), (0, 14.1)], [hole, d] if k.lod < 2 else [])
            with k.use("plinth"):
                s8.block(k, 0, c - 0.85, -0.6, 1.1, 0.1); s8.block(k, c + 0.85, 2.7, -0.6, 1.1, 0.1)
            if k.lod < 2:
                s4.doorway(k, shapely.box(c - 0.85, 1.1, c + 0.85, 3.7), 0, 0.5)
                with k.use("picture"):
                    s4.sheet(k, Polygon(d).difference(shapely.box(-9, 0, 9, 3.7)), 0.25)
                with k.use("trim"):
                    s4.rim(k, d, 0, 0.25); s8.block(k, c - 0.85, c + 0.85, 3.6, 3.8, -0.1, 0.3)
                    s4.string(k, 2.7, 13.95, 0.16, 0.25); s4.string(k, 2.7, 5.6, 0.2, 0.3); k.box(2.7, 0.5, 0.25, c, -0.25, 5.75, bottom=True)
                    if k.lod == 0:
                        for z, y1 in ((5.95, -0.36), (14.2, 0.1)):
                            with k.at(0.15, y1, z):
                                s8.balusters(k, [(0, 0), (2.4, 0)], h=0.95, step=0.32)
                with k.use("step"):
                    k.box(2.3, 1.0, 1.1, c, -0.5, 0); g12.steps(k, c - 1.15, c + 1.15, -1.0, 1.1, 7, 0.3)
        with k.use("roof"):
            k.flat(g12.rect_ring(x0, x1, -30.8, -26.0), 14.0)


def body(k):
    """Nave with aisles of five bays, transept, choir, chapels, roofs, ridge turret."""
    y0, y1, n, X = -26.6, 1.2, 5, 11.6
    bay = (y1 - y0) / n
    for s in (-1, 1):
        for i in range(n):
            a, b = y0 + i * bay, y0 + (i + 1) * bay
            p, q = ((X, a), (X, b)) if s > 0 else ((-X, b), (-X, a))
            with k.use("brick"):
                g12.lancet_wall(k, p, q, 1.0, 10.4, [dict(x=bay / 2, z=3.4, w=2.0, h=6.2, lights=2, depth=0.45, inset=0.2, hood=0.18)], gable=4.6)
            with k.along(p, q) as L:
                with k.use("plinth"):
                    s8.block(k, 0, L, -0.8, 1.0, 0.14)
                with k.use("trim"):
                    if k.lod < 2:
                        s4.string(k, L, 2.9)
                    s4.gable_coping(k, bay - 0.6, 4.6, 10.4, out=0.2, t=0.25, depth=0.4, x=L / 2, crockets=5, size=0.24); s4.finial(k, 0.24, 1.0, L / 2, 0.1, 15.2)
                    if k.lod < 2:
                        s4.pinnacle(k, 0.7, 4.4, 0, -0.35, 10.2, crockets=4)
                with k.use("brick"):
                    s4.buttress(k, 0.85, [(1.5, 0), (1.5, 3.0), (1.2, 3.6), (1.2, 7.2), (0.75, 8.3), (0.75, 10.2)], 0)
            if k.lod < 2:                                           # small saddle roof of the bay, running into the wall of the nave
                m = (a + b) / 2
                e = X * s
                with k.use("roof"):
                    f = [[e, a, 10.4], [e, m, 15.0], [5.4 * s, m, 15.0], [5.4 * s, a, 10.4]]
                    g = [[e, m, 15.0], [e, b, 10.4], [5.4 * s, b, 10.4], [5.4 * s, m, 15.0]]
                    for h in (f, g):
                        k.face(h if s > 0 else h[::-1])
        if k.lod == 2:
            f = [[X * s, y0, 10.4], [X * s, y1, 10.4], [5.4 * s, y1, EAVE], [5.4 * s, y0, EAVE]]
            with k.use("roof"):
                k.face(f if s > 0 else f[::-1])
        # wall of the nave over the aisles, wall at the back of the tower
        p, q = ((5.4, y0), (5.4, y1)) if s > 0 else ((-5.4, y1), (-5.4, y0))
        with k.use("brick"):
            g12.lancet_wall(k, p, q, 10.0, EAVE)
            f = [[X * s, y0, -0.5], [5.4 * s, y0, -0.5], [5.4 * s, y0, 14.0], [X * s, y0, 14.0]]
            k.face(f[::-1] if s > 0 else f)
    g12.saddle(k, 5.4, -30.9, 27.0, EAVE, RIDGE)
    with k.use("brick"):                                            # what the gable leaves open of the front end of the roof
        for s in (-1, 1):
            f = [[4.3 * s, -30.95, 14.0], [5.75 * s, -30.95, 14.0], [5.75 * s, -30.95, 14.5], [4.3 * s, -30.95, 16.8]]
            k.face(f if s > 0 else f[::-1])
    # transept: gable ends behind the chapels
    for s in (-1, 1):
        with k.at(0, 7.0, 0, yaw=90 if s > 0 else -90):             # x runs along the end wall, y towards the crossing
            hw, end = 5.4, -13.2
            with k.at(0, end, 0):
                hole = s4.gothic_window(k, 0, 11.6, 3.0, 5.4, 3, 0.5, 0.2, hood=0.2)
                with k.use("brick"):
                    s4.pierced(k, [(-hw, -0.5), (hw, -0.5), (hw, EAVE), (0, RIDGE), (-hw, EAVE)], [hole])
                with k.use("trim"):
                    s4.gable_coping(k, 2 * hw, RIDGE - EAVE, EAVE, out=0.25, t=0.3, depth=0.5, crockets=9, size=0.28)
                    for x in (-hw, hw):
                        s4.pinnacle(k, 0.9, 5.4, x, 0.1, EAVE - 0.6)
                    s4.finial(k, 0.35, 1.5, 0, 0.1, RIDGE + 0.3)
            g12.saddle(k, hw, end + 0.2, 0.0, EAVE, RIDGE)
            with k.use("brick"):
                for t in (-1, 1):
                    p, q = ((hw, end), (hw, -5.4)) if t > 0 else ((-hw, -5.4), (-hw, end))
                    g12.lancet_wall(k, p, q, 9.0 if t * s < 0 else -0.5, EAVE)
    # chapels: two storeys round a half circle, roof leaning against the gable of the transept
    for s in (-1, 1):
        pts = CHAPEL if s > 0 else [(-x, y) for x, y in CHAPEL][::-1]
        for a, b in zip(pts[:-1], pts[1:]):
            L = math.dist(a, b)
            with k.use("brick"):
                g12.lancet_wall(k, a, b, 1.0, 10.4, [*[dict(x=L / 2 + c, z=2.8, w=0.9, h=2.7, lights=0, depth=0.35, inset=0.14, sharp=0.8, hood=0.12) for c in (-0.8, 0.8)],
                                                    *[dict(x=L / 2 + c, z=7.0, w=0.85, h=2.0, lights=0, depth=0.35, inset=0.1, round_arch=True) for c in (-1.0, 0, 1.0)]])
            with k.along(a, b), k.use("trim"):
                if k.lod < 2:
                    for z in (6.4, 10.0):
                        s4.string(k, L, z, 0.2, 0.3)
            with k.along(a, b), k.use("plinth"):
                s8.block(k, 0, L, -0.8, 1.0, 0.14)
        for x, y in pts[1:-1]:
            c = np.array([x - 12.0 * s, y - 7.0])
            with k.at(x, y, 0, yaw=math.degrees(math.atan2(c[1], c[0])) + 90):
                with k.use("brick"):
                    s4.buttress(k, 0.8, [(1.0, 0), (1.0, 6.2), (0.7, 6.9), (0.7, 10.4)])
                with k.use("trim"):
                    s4.pinnacle(k, 0.62, 3.8, 0, -0.35, 10.4, crockets=4)
        with k.use("roof"):
            tip = [13.2 * s, 7.0, 15.4]
            for a, b in zip(pts[:-1], pts[1:]):
                k.face([[*a, 10.4], [*b, 10.4], tip])
            a, b = pts[-1], pts[0]
            k.face([[*a, 10.4], [*b, 10.4], tip])
        # stair turret between nave and transept
        with k.at(12.0 * s, 0.6, 0):
            t = g12.octagon(1.25)
            with k.use("brick"):
                for a, b in g12.sides(t):
                    g12.lancet_wall(k, a, b, -0.5, 18.5, [dict(x=0.52, z=16.0, w=0.4, h=1.7, lights=0, depth=0.2, inset=0.04, glass="shade", sill=False)] if k.lod == 0 else ())
            with k.use("roof"):
                k.pyramid(g12.octagon(1.45), 5.0, 18.5)
            with k.use("trim"):
                s4.finial(k, 0.2, 1.0, 0, 0, 23.3)
    # choir
    for i, (a, b) in enumerate(zip(APSE[:-1], APSE[1:])):
        L = math.dist(a, b)
        xs = (L * 0.27, L * 0.73) if L > 8 else (L / 2,)
        w = 2.0 if L > 3.6 else 1.7
        with k.use("brick"):
            g12.lancet_wall(k, a, b, 1.0, EAVE, [dict(x=x, z=4.4, w=w, h=8.6, lights=2, depth=0.45, inset=0.18, hood=0.16) for x in xs])
        with k.along(a, b):
            with k.use("plinth"):
                s8.block(k, 0, L, -0.8, 1.0, 0.14)
            with k.use("trim"):
                if k.lod < 2:
                    s4.string(k, L, 3.8, 0.2, 0.3); s4.string(k, L, EAVE - 0.35, 0.35, 0.4)
                s4.frieze(k, L, EAVE - 1.0, 0.5, 0.6, 0.18)
            if L > 8:
                with k.use("brick"):
                    s4.buttress(k, 0.8, [(1.2, 0), (1.2, 4.0), (0.95, 4.6), (0.95, 9.6), (0.55, 10.8), (0.55, 13.0)], L / 2)
                with k.use("trim"):
                    s4.pinnacle(k, 0.6, 3.6, L / 2, -0.28, 13.0, crockets=4)
        if 0 < i:
            c = np.array([a[0], max(a[1] - 27.0, 0)])
            with k.at(*a, 0, yaw=math.degrees(math.atan2(c[1], c[0])) + 90):
                with k.use("brick"):
                    s4.buttress(k, 0.8, [(1.2, 0), (1.2, 4.0), (0.95, 4.6), (0.95, 9.6), (0.55, 10.8), (0.55, 13.0)])
                with k.use("trim"):
                    s4.pinnacle(k, 0.6, 3.6, 0, -0.28, 13.0, crockets=4)
    with k.use("roof"):
        hip = [(x * 1.05, 27.0 + (y - 27.0) * 1.05) for x, y in APSE[1:-1]]
        for a, b in zip(hip[:-1], hip[1:]):
            k.face([[*a, EAVE - 0.3], [*b, EAVE - 0.3], [0, 27.0, RIDGE]])
    with k.use("metal"):
        if k.lod < 2:                                               # crest on the ridge
            k.box(0.12, 57, 0.3, 0, -2, RIDGE - 0.05)
        s4.cross(k, 2.2, "metal", 0, 26.8, RIDGE)
        with k.at(0, 7.0, 0):
            k.prism(g12.octagon(1.0), 21.5, 27.4)
            if k.lod < 2:
                for a, b in g12.sides(g12.octagon(1.02)):
                    with k.along(a, b) as L, k.use("shade"):
                        s4.sheet(k, s4.lancet(L / 2, 24.6, 0.5, 2.0, n=3), -0.02)
                    with k.along(a, b) as L:
                        s4.slab(k, Polygon([(0.0, 27.0), (L, 27.0), (L / 2, 28.9)]), -0.1, 0.05)
                for x, y in g12.octagon(1.05):
                    s4.pinnacle(k, 0.22, 2.4, x, y, 26.8, crockets=0, gablets=False)
            with k.at(0, 0, 27.2):
                lipot.spire(k, 1.0, 14.4, rows=14, size=0.17)
            s4.cross(k, 2.0, "gold", 0, 0, 41.4)


def build(k):
    materials(k)
    for s in (-1, 1):
        with k.at(TX * s, TY, 0):
            tower(k, s)
    front(k)
    body(k)
    for x, y, p in ((-13, -46, 60), (13, -46, 60), (0, -48, 45), (-24, -18, 30), (24, -18, 30), (-24, 22, 26), (24, 22, 26), (0, 44, 26)):
        k.flood(x, y, 0.6, p)
    k.lamp(0, -32.4, 4.6, 10)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("st_elizabeth_church", build, smallest=0.4, e=2719.21, n=357.66, front=328.0, ground=g12.ground("st_elizabeth_church"), replaces=["w25277227"], rays=(48, 24, 16),
                  info={"name": "Árpád-házi Szent Erzsébet-templom", "name_en": "Church of Saint Elizabeth", "year": 1901, "architect": "Imre Steindl"})
