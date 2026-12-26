"""Market Hall VI at Batthyany ter, 1900-1902 by Pal Klunzinger.              run: python landmarks/batthyany_market.py

Frame of docs/landmarks.md: x to the right along the front, front line y = -29.55, z = 0 at 103.3 m above the sea.
Looked up: outline from the map (front 44.1 m, 63 m deep, the left side runs outwards to the back), shoulders of the gable 18.7 m, tip 22.1 m, edge of the wings 13.1 m (laser).
From photograph 01, scaled with these: middle 17.2 m wide with piers of 5.05 m and an opening of 7.1 m, cornice of the piers 15.3 m, course between the storeys 6.2 m; photographs 03 to 06 for the
window, clock, coat of arms, shops and corner piers; 08 and 09 for the side walls with a gable over every group of three windows.
Guessed: number of bays at the side (7), the nave with windows above the aisles (from the laser heights 14.6 and 20 m), the wall to the neighbour on the right.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.kit import arched, rect, segmental  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_5 import sign  # noqa: E402
from shared_14 import CLASSIC, STRING, clock, mirror, moulding, place, relief, scaled, sheet  # noqa: E402

FRONT, LEFT, RIGHT, MID = -29.55, -22.5, 21.6, -0.45
W, PIER = 8.6, 5.05                                                   # half width of the middle, width of its piers
OPEN = W - PIER                                                       # half width of the great opening
SHOULDER, TIP, WING = 18.7, 22.1, 13.1
STRING_Z, CORNICE_Z = 6.2, 14.7
BACK_L, BACK_R = (-25.2, 26.0), (21.0, 31.3)
HEAD = 7.0                                                           # depth of the front building
FOOT = -0.8


def materials(k):
    k.material("yellow", "#8c7850", pattern="brick", size=(0.29, 0.077), line=0.011, color2="#75684c", vary=0.26, rough=0.9)
    k.material("red", "#824e3c", pattern="brick", size=(0.29, 0.077), line=0.011, color2="#6d6157", vary=0.24, rough=0.9)
    k.material("stone", "#b3ac9b", vary=0.12, rough=0.88)
    k.material("plinth", "#aea99c", pattern="ashlar", size=(1.1, 0.5), line=0.012, color2="#8c8574", vary=0.12, rough=0.9)
    k.material("plaster", "#bfbcb4", vary=0.06, rough=0.9)
    k.material("metal", "#8b9092", pattern="seams", size=(0.6, 2.0), line=0.03, color2="#6f7476", vary=0.12, rough=0.55, metal=0.25)
    k.material("glass", "#2b343b", rough=0.1, kind="window", pattern="panes", size=(0.42, 0.55), color2="#3d3b38", line=0.035, lit=0.55)
    k.material("wood", "#63482f", rough=0.6, vary=0.12)
    k.material("iron", "#3a3c3d", rough=0.5, metal=0.5)
    k.material("dial", "#e6e2d6", rough=0.6)
    k.material("letters", "#4a4438", rough=0.8)
    k.material("lamp", "#ffe2b0", kind="light", lit=1.2)
    k.material("dark", "#25272a", rough=0.8)


def toothed(k, x, z0, z1, wide, narrow, side=1, step=0.62, y=-0.02, mat="red"):
    """Red corner bricks: a strip that is wide and narrow in turn, from the line x to the given side."""
    p = [(x, z0)]
    if k.lod == 0:
        n = max(2, round((z1 - z0) / step))
        h = (z1 - z0) / n
        for i in range(n):
            w = wide if i % 2 == 0 else narrow
            p += [(x + side * w, z0 + i * h), (x + side * w, z0 + (i + 1) * h)]
    else:
        w = (wide + narrow) / 2
        p += [(x + side * w, z0), (x + side * w, z1)]
    p.append((x, z1))
    with k.use(mat):
        sheet(k, p, y)


def bands(k, x0, x1, zs, h, y, mat):
    with k.use(mat):
        for z in zs:
            sheet(k, box(x0, z, x1, z + h), y)


def course(k, x0, x1, z, out, h, y=0.0, profile=CLASSIC):
    with k.use("stone"):
        moulding(k, [(x0, z), (x1, z)], scaled(profile, out, h), y)


def shop_door(k, x, w, h):
    """Wooden shop front in an arch: leaves below, a bar, glass above."""
    if k.lod:
        return
    with k.use("wood"):
        for dx in (-w / 2 + 0.07, -0.04, w / 2 - 0.07):
            k.box(0.14, 0.12, h * 0.68, x + dx, 0.3, 0.0)
        k.box(w, 0.16, 0.16, x, 0.3, h * 0.66, bottom=True)
        for s in (-1, 1):
            k.box(w / 2 - 0.1, 0.07, 0.75, x + s * w / 4, 0.32, 0.02)


def wing(k, L):
    """One wing of the front, from x = 0 at the middle to x = L at its outer corner."""
    fine = k.lod == 0
    piers = 2.1
    inner = L - piers
    c = [inner * t for t in (0.19, 0.5, 0.81)]
    doors = [arched(q, 0.02, 2.35, 4.1, n=10) for q in c]
    with k.use("red"):
        k.wall(L, STRING_Z - FOOT, doors, 0.42, z=FOOT, reveal="red")
    with k.use("plaster"):
        p = box(0.35, 0.95, inner + 0.05, 5.35)
        for q, _ in doors:
            p = p.difference(q.buffer(0.34, join_style="mitre")).difference(box(q.bounds[0] - 0.12, 0, q.bounds[2] + 0.12, 3.0))
        relief(k, p, 0.06)
    for q, _ in doors:
        shop_door(k, q.centroid.x, 2.35, 4.1)
    with k.use("plinth"):
        for a, b in zip([0.0] + [q + 1.2 for q in c], [q - 1.2 for q in c] + [L]):
            k.box(b - a, 0.14, 0.9 - FOOT, (a + b) / 2, -0.07, FOOT)
    lights = [segmental(q + s * 0.62, STRING_Z + 0.42, 1.02, 2.75, 0.3, n=4) for q in c for s in (-1, 1)]
    with k.use("yellow"):
        k.wall(L, WING - 0.2 - STRING_Z, lights, 0.32, z=STRING_Z, frame="wood", bars=(2, 2), bar=0.07, reveal="stone")
    if k.lod < 2:
        for q in c:
            with k.use("stone"):
                relief(k, box(q - 0.11, STRING_Z + 0.4, q + 0.11, STRING_Z + 3.0), 0.06)
                head = Polygon([(q - 1.2, STRING_Z + 2.86), *[(q - 1.2 + 2.4 * t, STRING_Z + 2.86 + 1.7 * t * (1 - t)) for t in np.linspace(0, 1, 9)], (q + 1.2, STRING_Z + 2.86)])
                sheet(k, head.difference(shapely.union_all([p for p, _ in lights])), -0.015)
            with k.use("red"):
                a = [(q - 1.25 + 2.5 * t, STRING_Z + 2.95 + 1.75 * t * (1 - t)) for t in np.linspace(0, 1, 9)]
                relief(k, Polygon(a + [(x + (x - q) * 0.12, z + 0.42) for x, z in a[::-1]]), 0.05)
            for s in (-1, 1):
                toothed(k, q + s * 1.17, STRING_Z + 0.4, STRING_Z + 2.9, 0.42, 0.24, s)
            with k.use("stone"):
                k.box(2.8, 0.2, 0.16, q, -0.06, STRING_Z + 0.26, bottom=True)
        with k.use("red"):                                            # corbel table: small arches under the cornice
            n = max(3, round(inner / 0.78))
            w = inner / n
            z = 10.55
            if fine:
                holes = shapely.union_all([arched((i + 0.5) * w, z - 1, w * 0.66, 1.42, n=5)[0] for i in range(n)])
                relief(k, box(0, z, inner, 11.15).difference(holes), 0.16)
            else:
                k.box(inner, 0.16, 0.4, inner / 2, -0.08, z + 0.2, bottom=True)
            n = max(4, round(inner / 0.42))
            for i in range(n if fine else 0):                          # upright bricks of the parapet
                k.box(0.2, 0.12, 0.86, (i + 0.5) * inner / n, -0.05, 11.85, top=False)
        toothed(k, 0.0, STRING_Z + 0.3, 10.5, 0.5, 0.3, 1)
    course(k, 0, inner, 11.15, 0.42, 0.42)
    course(k, 0, inner, 12.68, 0.2, 0.42, profile=STRING)
    with k.at(inner + piers / 2, 0):                                    # corner pier with four stone buds
        with k.use("yellow"):
            k.box(piers, 0.5, 13.75 - STRING_Z, 0, 0.05, STRING_Z)
        if k.lod < 2:
            with k.at(0, -0.2):
                for s in (-1, 1):
                    toothed(k, s * piers / 2, STRING_Z + 0.35, 13.7, 0.62, 0.4, -s)
        with k.use("red"):
            k.box(piers, 0.5, STRING_Z - 0.9, 0, 0.05, 0.9, top=False)
        with k.use("stone"):
            k.box(piers + 0.3, piers + 0.3, 0.24, 0, piers / 2 - 0.25, 13.75, bottom=True)
            k.box(piers - 0.1, piers - 0.1, 0.4, 0, piers / 2 - 0.25, 13.99)
            if k.lod < 2:
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        k.lathe([(0.3, 14.39), (0.3, 14.95), (0.36, 15.0), (0.36, 15.12), (0.24, 15.35), (0.0, 15.48)], 8 if fine else 5, sx * 0.62, piers / 2 - 0.25 + sy * 0.62)
        with k.use("yellow"):
            k.box(piers, piers - 0.3, 2.5, 0, piers / 2 + 0.1, WING - 1.9)
    course(k, 0, L, STRING_Z - 0.1, 0.28, 0.42)
    if k.lod < 2:
        with k.use("yellow"):
            k.box(L, 0.26, 1.35, L / 2, 0.29, 11.6)


def window(k):
    """The great window: glass under the arch, a stone beam with the clock, four windows between stone pillars, coat of arms and name."""
    fine = k.lod == 0
    y = 1.0
    crown, spring = 16.7, 14.75
    curve = [(OPEN * math.cos(t), spring + (crown - spring) * math.sin(t)) for t in np.linspace(0, math.pi, 17 if fine else 9)]
    with k.at(0, y):
        with k.use("glass"):
            sheet(k, Polygon([(-OPEN, 12.0), (OPEN, 12.0), *curve]), 0.12)
        if k.lod < 2:
            with k.use("iron"):
                for x in (-OPEN / 3 * 1.05, OPEN / 3 * 1.05):
                    k.box(0.16, 0.14, 4.2, x, 0.05, 12.1)
                if fine:
                    for x in np.arange(-3, 3.1, 0.59):
                        top = spring + (crown - spring) * math.sqrt(max(0.0, 1 - (x / OPEN) ** 2))
                        k.box(0.045, 0.05, top - 12.1, x, 0.08, 12.1)
                    for z in (13.0, 13.9, 14.8, 15.7):
                        half = OPEN * (math.sqrt(max(0.0, 1 - ((z - spring) / (crown - spring)) ** 2)) if z > spring else 1)
                        k.box(2 * half, 0.05, 0.045, 0, 0.08, z)
        holes = [segmental(x, 7.35, 1.35, 3.95, 0.3, n=4) for x in (-2.62, -0.9, 0.9, 2.62)]
        with k.use("stone"):
            k.wall(2 * OPEN, 12.0 - STRING_Z, holes, 0.22, x=-OPEN, z=STRING_Z, frame="iron", bars=(2, 5), bar=0.05)
            if k.lod < 2:
                for x in (-3.42, -1.76, 0.0, 1.76, 3.42):
                    k.box(0.34, 0.2, 4.3, x, -0.1, 7.1)
                    k.box(0.46, 0.28, 0.24, x, -0.12, 11.1, bottom=True)
            moulding(k, [(-OPEN, 11.4), (OPEN, 11.4)], scaled(CLASSIC, 0.4, 0.62))
            if k.lod < 2:                                             # clock house with scrolls
                body = Polygon([(-0.95, 12.0), (0.95, 12.0), (0.85, 13.6), (0.55, 14.0), (0.35, 14.35), (-0.35, 14.35), (-0.55, 14.0), (-0.85, 13.6)])
                relief(k, body, 0.3)
                moulding(k, [(-1.0, 13.62), (-0.55, 14.02), (0.0, 14.4), (0.55, 14.02), (1.0, 13.62)], scaled(STRING, 0.12, 0.18), -0.3)
                if fine:
                    for s in (-1, 1):
                        q = [(0.95, 12.0), (2.0, 12.0), (1.95, 12.3), (1.55, 12.35), (1.3, 12.7), (1.2, 13.2), (0.95, 13.3)]
                        relief(k, Polygon([(s * a, b) for a, b in q]).buffer(0), 0.2)
                        k.sphere(0.2, s * 2.35, -0.15, 12.35, n=6)
                    k.sphere(0.18, 0, -0.18, 14.72, n=6)
        clock(k, 0, 13.05, 0.56, -0.32, "dial", "iron", 10.4)
        if fine:                                                     # crowned shield between two lions
            with k.use("stone"), k.nocollide():
                k.blobs([(0, -0.35, 7.9, 0.42, 0.16, 0.6), (0, -0.4, 8.75, 0.36, 0.2, 0.18), (0, -0.4, 9.0, 0.2, 0.16, 0.16)]
                        + [("cap", s * a, -0.4, b, s * c, -0.4, d, r, q) for s in (-1, 1) for a, b, c, d, r, q in ((0.72, 8.35, 1.15, 7.6, 0.24, 0.3), (0.66, 8.6, 0.5, 8.85, 0.2, 0.16), (0.7, 8.3, 0.36, 8.2, 0.1, 0.07), (1.15, 7.55, 0.75, 7.3, 0.14, 0.09), (1.4, 7.5, 1.75, 7.35, 0.12, 0.07))], res=0.07, tris=1100)
    with k.use("stone"):
        k.box(5.2, 1.3, 0.24, 0, 0.35, 7.0, bottom=True)                    # beam that carries it, board with the name
        k.box(4.6, 1.0, 0.9, 0, 0.5, 6.12, bottom=True)
    with k.use("letters"):
        sign(k, "VI. VÁSÁRCSARNOK", 0.36, 0.02, 0.0, 6.4, -0.01, 0.75)
    return curve


def middle(k):
    fine = k.lod == 0
    curve = window(k)
    opening = Polygon([(-OPEN, STRING_Z), (OPEN, STRING_Z), *curve])
    # ground floor inside the opening: great arch and two side doors
    with k.at(0, 0.55):
        holes = [arched(0, 0.02, 3.3, 4.95, n=12), arched(-2.75, 0.02, 1.2, 3.9, n=8), arched(2.75, 0.02, 1.2, 3.9, n=8)]
        with k.use("red"):
            k.wall(2 * OPEN, STRING_Z - FOOT, holes, 0.6, x=-OPEN, z=FOOT, reveal="stone")
        if k.lod < 2:
            with k.use("stone"):
                k.box(0.34, 0.12, 0.7, 0, -0.03, 4.9, bottom=True)
                for x in (-1.92, 1.92):
                    k.box(0.5, 0.12, 0.3, x, -0.04, 3.2, bottom=True)
            for x, w in ((-2.75, 1.2), (2.75, 1.2)):
                shop_door(k, x, w, 3.9)
            if fine:
                with k.use("wood"):
                    k.box(3.3, 0.2, 0.2, 0, 0.45, 3.1, bottom=True)
                    for x in (-1.55, -0.55, 0.55, 1.55):
                        k.box(0.12, 0.12, 3.1, x, 0.45, 0)
    if k.lod < 2:
        with k.use("plinth"):
            for x in (-2.0, 2.0):
                k.box(0.34, 0.14, 0.9, x, 0.5, 0)
    # wall of the gable with the great opening
    gable = Polygon([(-W, STRING_Z), (W, STRING_Z), (W, SHOULDER), (0, TIP), (-W, SHOULDER)])
    with k.use("yellow"):
        sheet(k, gable.difference(opening))
        for (x0, z0), (x1, z1) in zip(curve[:-1], curve[1:]):
            with k.use("red"):
                k.face([(x0, 0, z0), (x0, 1.12, z0), (x1, 1.12, z1), (x1, 0, z1)][::-1])
        with k.use("red"):
            for s in (-1, 1):
                q = [(s * OPEN, 0, FOOT), (s * OPEN, 1.12, FOOT), (s * OPEN, 1.12, curve[0][1]), (s * OPEN, 0, curve[0][1])]
                k.face(q if s < 0 else q[::-1])
    # brick arch, keystone and springers
    outer = Polygon([(-OPEN - 1.05, 14.7), (OPEN + 1.05, 14.7), *[(x * (1 + 1.05 / OPEN), 14.75 + (z - 14.75) * 1.5) for x, z in curve]])
    ring = outer.difference(opening).intersection(box(-W, 15.55, W, 20))
    with k.use("red"):
        relief(k, ring, 0.07)
    if k.lod < 2:
        with k.use("stone"):
            for s in (-1, 1):
                relief(k, Polygon([(s * (OPEN + 0.05), 15.5), (s * (OPEN + 1.1), 15.5), (s * (OPEN + 1.1), 16.35), (s * (OPEN - 0.42), 16.0)]).buffer(0), 0.1)
            relief(k, box(-0.36, 16.6, 0.36, 18.0), 0.14)
            for s in (-1, 1):                                          # stone corners at the shoulders
                relief(k, box(min(s * W, s * (W - 0.8)), 17.6, max(s * W, s * (W - 0.8)), 18.7), 0.06)
        slope = (TIP - SHOULDER) / W                                   # stepped red stripes under the slopes
        for s in (-1, 1):
            for i in range(7 if fine else 3):
                a = W - 0.6 - (i + 1) * 1.05 * (1 if fine else 2.2)
                z = SHOULDER + (W - a) * slope - 1.35
                bands(k, min(s * a, s * (a + 0.95)), max(s * a, s * (a + 0.95)), [z], 0.3, -0.02, "red")
        for s in (-1, 1):
            toothed(k, s * W, 15.7, 17.5, 1.5, 0.9, -s, step=0.45)
    # the two piers
    for s in (-1, 1):
        x = s * (W - PIER / 2)
        d = 0.55
        with k.at(x, 0):
            with k.use("yellow"):
                k.box(PIER, d, CORNICE_Z - STRING_Z, 0, -d / 2, STRING_Z, top=False)
            with k.use("red"):
                k.box(PIER, d, STRING_Z - 1.0, 0, -d / 2, 1.0, top=False)
            with k.use("plinth"):
                k.box(PIER + 0.16, d + 0.16, 1.0 - FOOT, 0, -d / 2, FOOT)
            if k.lod < 2:
                with k.at(0, -d):
                    for e in (-1, 1):
                        toothed(k, e * PIER / 2, STRING_Z + 0.4, CORNICE_Z, 1.15, 0.7, -e, step=0.5)
                    bands(k, -PIER / 2, PIER / 2, (9.4, 11.9, 12.9), 0.32, -0.028, "stone")
                    bands(k, -PIER / 2, PIER / 2, (3.2, 4.4), 0.26, -0.022, "yellow")
                    with k.use("stone"):                                # hanging panel with carved fruit
                        panel = Polygon([(-0.42, 9.8), (0, 9.35), (0.42, 9.8), (0.42, 13.7), (0.5, 13.9), (0, 14.35), (-0.5, 13.9), (-0.42, 13.7)])
                        relief(k, panel, 0.14)
                        if fine:
                            k.blobs([(0.1 * (-1) ** i, -0.16, 10.0 + i * 0.36, 0.2, 0.1, 0.17) for i in range(11)], res=0.08, tris=450)
                if fine:
                    with k.use("iron"):                                 # lantern on an arm, notice board
                        k.beam((-0.3, -d, 5.4), (-0.3, -d - 0.8, 5.4), 0.05)
                        k.beam((-0.3, -d, 4.9), (-0.3, -d - 0.7, 5.36), 0.03)
                        k.lathe([(0.24, 4.75), (0.05, 5.1), (0.05, 5.35)], 8, -0.3, -d - 0.75)
                    with k.use("lamp"):
                        k.lathe([(0.0, 4.45), (0.16, 4.5), (0.2, 4.74)], 8, -0.3, -d - 0.75)
                    k.lamp(-0.3, -d - 0.75, 4.4, 9)
            course(k, -PIER / 2 - 0.02, PIER / 2 + 0.02, STRING_Z - 0.1, 0.3, 0.45, -d)
            course(k, -PIER / 2 - 0.02, PIER / 2 + 0.02, CORNICE_Z, 0.5, 0.62, -d)
            with k.use("stone"):
                k.box(PIER, d, 0.35, 0, -d / 2, CORNICE_Z + 0.35)
                for e in (-1, 1):
                    if k.lod < 2:
                        with k.at(e * (PIER / 2 + 0.1), -d / 2):
                            k.box(0.24, d + 0.5, 0.36, 0, 0, CORNICE_Z + 0.3, bottom=True)
                            k.box(0.2, d + 0.3, 0.2, 0, 0, STRING_Z + 0.1, bottom=True)
        k.flood(s * 5.6, -1.6, CORNICE_Z + 0.9, 9, aim=(0, 1))
        k.flood(s * 6.0, -2.2, STRING_Z + 0.6, 12, aim=(0, 1))
    with k.use("stone"):                                              # raking cornice
        moulding(k, [(-W - 0.75, SHOULDER - 0.42), (-W, SHOULDER - 0.12), (0, TIP - 0.12), (W, SHOULDER - 0.12), (W + 0.75, SHOULDER - 0.42)], scaled(CLASSIC, 0.85, 0.62))
        back = Polygon([(-W - 0.75, SHOULDER - 0.4), (0, TIP - 0.1), (W + 0.75, SHOULDER - 0.4), (W + 0.75, SHOULDER + 0.2), (0, TIP + 0.52), (-W - 0.75, SHOULDER + 0.2)])
        sheet(k, back, 0.5, back=True)
        P = [(-W - 0.75, SHOULDER + 0.2), (0, TIP + 0.52), (W + 0.75, SHOULDER + 0.2)]
        for (x0, z0), (x1, z1) in zip(P[:-1], P[1:]):
            k.face([(x0, -0.1, z0), (x1, -0.1, z1), (x1, 0.5, z1), (x0, 0.5, z0)])
        for s in (-1, 1):
            k.box(0.8, 0.62, 0.6, s * (W + 0.36), 0.2, SHOULDER - 0.42, bottom=True)
        if k.lod < 2:
            k.box(0.9, 0.9, 0.5, 0, 0.0, TIP + 0.4)


def hall(k):
    """Nave with windows above, aisles with a gable over every bay, back wall."""
    fine = k.lod == 0
    y0, y1 = FRONT + 0.02, 28.5
    n0 = FRONT + HEAD
    x0, x1 = MID - W, MID + W
    bays = 7
    ridge, eaves = TIP - 0.5, SHOULDER - 0.35
    with k.use("stone"):
        for x in (x0 - 0.26, x1 + 0.26):
            k.box(0.52, y1 - y0 - 0.5, 0.24, x, (y0 + y1) / 2 + 0.25, eaves - 0.46, bottom=True)
    with k.use("metal"):                                              # roof of the nave
        for a, b in (((x0 - 0.5, y0), (x0 - 0.5, y1)), ((x1 + 0.5, y1), (x1 + 0.5, y0))):
            k.face([(*b, eaves - 0.2), (*a, eaves - 0.2), (MID, a[1], ridge), (MID, b[1], ridge)])
        k.box(3.0, y1 - n0 - 8, 0.9, MID, (n0 + y1) / 2, ridge - 0.55)     # raised ridge with vents
        # flat roof of the front building
        for a, b in ((LEFT + 0.3, x0), (x1, RIGHT - 0.3)):
            k.flat(box(a, FRONT + 0.3, b, n0), 11.7)
    ys = np.linspace(n0, y1 - 1.0, bays + 1)
    left = lambda y: LEFT + (BACK_L[0] - LEFT) * (y + 28.0) / (BACK_L[1] + 28.0)
    right = lambda y: np.interp(y, [FRONT, 22.8, 31.3], [RIGHT, 22.5, 20.9])
    valley, top = 11.4, 14.4
    with k.use("yellow"):
        for a, b in (((x0, y1), (x0, y0)), ((x1, y0), (x1, 30.15))):       # upper walls of the nave; the back wall stands askew
            with k.along(a, b) as L:
                w = L / bays
                holes = [rect(HEAD * 0.5 + (i + 0.5) * w, 15.2, w * 0.62, 1.9) for i in range(bays - 1)]
                k.wall(L, eaves - FOOT, holes, 0.2, z=FOOT)
    with k.use("metal"):
        for a, b in zip(ys[:-1], ys[1:]):
            m = (a + b) / 2
            for side in (-1, 1):
                q = (lambda y: float(left(y)) - 0.25) if side < 0 else (lambda y: float(right(y)) + 0.05)
                nave = x0 if side < 0 else x1
                P = [(q(a), a, valley), (nave, a, valley), (nave, m, top), (q(m), m, top)]
                Q = [(q(m), m, top), (nave, m, top), (nave, b, valley), (q(b), b, valley)]
                for f in (P, Q):
                    k.face(f if side < 0 else f[::-1])
    # left side: three windows under every gable, string courses, drain pipes
    A = np.array([LEFT, -28.0]); B = np.array(BACK_L)
    with k.along(tuple(B), tuple(A)) as L:
        s = lambda y: L * (BACK_L[1] - y) / (BACK_L[1] + 28.0)
        edges = [s(y) for y in ys[::-1]]
        edges[0] = max(edges[0], 0.0)
        shape = [(0, FOOT), (L, FOOT), (L, WING), (edges[-1], WING), (edges[-1], valley)]
        for a, b in list(zip(edges[:-1], edges[1:]))[::-1]:
            shape += [((a + b) / 2, top + 0.25), (a, valley + 0.1)]
        shape.append((0, valley + 0.1))
        shape = Polygon(shape).buffer(0)
        up, down = [], []
        for a, b in zip(edges[:-1], edges[1:]):
            m = (a + b) / 2
            up += [arched(m, 5.6, 2.2, 5.6, n=8), segmental(m - 2.3, 5.6, 1.35, 3.6, 0.25, n=4), segmental(m + 2.3, 5.6, 1.35, 3.6, 0.25, n=4)]
            down += [rect(m + d, 1.7, 1.1, 2.1) for d in (-1.95, -0.65, 0.65, 1.95)]
        up += [segmental(L - x, STRING_Z + 0.42, 1.02, 2.75, 0.3, n=4) for x in (2.2, 3.5)]
        with k.use("red"):
            k.wall(L, STRING_Z - 0.9 - FOOT, down, 0.3, z=FOOT, frame="wood", bars=(1, 2), reveal="stone")
            k.wall(L, 30, up, 0.32, outline=shape.intersection(box(0, STRING_Z - 0.9, L, 30)), frame="iron", bars=(3, 5), bar=0.05, reveal="red")
        with k.use("plinth"):
            k.box(L, 0.12, 0.9 - FOOT, L / 2, -0.06, FOOT)
        with k.use("stone"):
            moulding(k, [(0, STRING_Z - 1.0), (L, STRING_Z - 1.0)], scaled(STRING, 0.16, 0.3))
            k.box(L - edges[-1], 0.4, 0.14, (L + edges[-1]) / 2, 0.16, WING)
        if k.lod < 2:
            bands(k, 0, L, (2.6, 3.6), 0.22, -0.02, "yellow")
            with k.use("red"):
                sheet(k, shape.intersection(box(0, 11.0, L, 30)), 0.32, back=True)
            with k.use("metal"):                                      # flashing on the gables, pipes in the valleys
                line = [(0.0, valley + 0.1)]
                for a, b in zip(edges[:-1], edges[1:]):
                    line += [(a, valley + 0.1), ((a + b) / 2, top + 0.25), (b, valley + 0.1)]
                line = [p for i, p in enumerate(line) if i == 0 or math.dist(p, line[i - 1]) > 0.1]
                moulding(k, line, [(-0.35, 0.02), (0.1, 0.02), (0.1, 0.16), (-0.35, 0.16)])
            with k.use("iron"):
                for a in edges[1:]:
                    k.lathe([(0.08, 0.0), (0.08, valley - 0.2)], 6 if fine else 3, a, -0.18)
                    if fine:
                        k.box(0.42, 0.36, 0.4, a, -0.2, valley - 0.25)
    # corner cut at the front left, wall to the neighbour, back
    with k.use("red"):
        with k.along((LEFT, -28.0), (LEFT + 1.45, FRONT + 0.25)) as L:
            k.box(L, 0.3, 13.75 - FOOT, L / 2, 0.15, FOOT)
    with k.use("yellow"):
        with k.along((RIGHT, FRONT + 0.25), (22.5, 22.8)) as L:
            k.box(L, 0.35, 14.7 - FOOT, L / 2, 0.175, FOOT)
        with k.along((22.5, 22.8), (20.9, 31.3)) as L:
            k.box(L, 0.35, 14.7 - FOOT, L / 2, 0.175, FOOT)
    back = [(20.9, 31.3), (-24.2, 27.1), BACK_L]
    with k.along(back[1], back[2]) as L, k.use("red"):
        k.wall(L, valley + 0.1 - FOOT, z=FOOT)
    with k.along(back[0], back[1]) as L:
        c = L * (20.9 - MID) / (20.9 + 24.2)
        g = Polygon([(0, STRING_Z - 0.9), (L, STRING_Z - 0.9), (L, valley + 0.5), (c + W, valley + 0.5), (c + W, SHOULDER), (c, TIP), (c - W, SHOULDER), (c - W, valley + 0.5), (0, valley + 0.5)])
        up = [arched(c, 6.4, 3.0, 9.0, n=10), arched(c - 4.6, 6.4, 2.0, 6.4, n=8), arched(c + 4.6, 6.4, 2.0, 6.4, n=8)] + [segmental(c + s * d, 6.4, 1.6, 3.4, 0.25, n=4) for s in (-1, 1) for d in (10.8, 14.3, 17.8)]
        down = [rect(c + d, 1.6, 1.2, 2.2) for d in (-17, -13.5, -10, -6, 6, 10, 13.5, 17)] + [arched(c, 0.0, 3.2, 4.2, n=8, fill="door")]
        with k.use("red"):
            k.wall(L, STRING_Z - 0.9 - FOOT, down, 0.3, z=FOOT, frame="wood", bars=(1, 2), reveal="stone", door="wood")
            k.wall(L, 30, up, 0.32, outline=g, frame="iron", bars=(3, 6), bar=0.05, reveal="red")
        with k.use("stone"):
            moulding(k, [(0, STRING_Z - 1.0), (L, STRING_Z - 1.0)], scaled(STRING, 0.16, 0.3))
            moulding(k, [(c - W - 0.3, SHOULDER - 0.1), (c, TIP), (c + W + 0.3, SHOULDER - 0.1)], scaled(STRING, 0.4, 0.4))
        with k.use("plinth"):
            for a, b in ((0, c - 1.6), (c + 1.6, L)):                 # on both sides of the door
                k.box(b - a, 0.12, 0.9 - FOOT, (a + b) / 2, -0.06, FOOT)
        # slab that closes the roofs behind the back wall
        with k.use("metal"):
            for s in (-1, 1):
                k.face([(c, 0.0, TIP), (c, 4.6, TIP), (c + s * (W + 0.3), 4.6, SHOULDER - 0.1), (c + s * (W + 0.3), 0.0, SHOULDER - 0.1)][::-s])
            k.flat(box(0, 0, L, 4.6), valley + 0.4)


def build(k):
    materials(k)
    with k.at(MID, FRONT):
        middle(k)
    left, right = MID - W, MID + W
    with k.at(right, FRONT + 0.35):
        wing(k, RIGHT - right)
    with k.at(left, FRONT + 0.35), mirror(k):
        wing(k, left - (LEFT + 1.45))
    hall(k)
    for x in (-18.5, -14.6, -11.0, 10.2, 14.0, 17.8):
        k.flood(x, FRONT - 1.1, STRING_Z + 0.5, 6, aim=(0, 1))
        k.lamp(x, FRONT - 0.8, 3.6, 5)
    k.lamp(MID, FRONT + 0.2, 3.6, 9)


if __name__ == "__main__":
    light_weight()
    export("batthyany_market", build, **place("batthyany_market"), rays=(48, 24, 24), replaces=["w50880840"], info={"name": "Market Hall at Batthyany ter", "local": "Batthyány téri vásárcsarnok", "year": 1902})
