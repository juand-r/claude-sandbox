"""Towers of the Obuda gasworks, 1912-1914 by Kalman Reichl: water tower and three tar towers.              run: python landmarks/obuda_gasworks.py

Frame: origin = middle of the water tower, z = 0 at 104.3 m above the sea.
Looked up: places and widths from the map (head 13.6 m, tar towers 20 m), tips 45.9 and 38.1 m, eaves of the tar towers 24.8 m, foot of the head 28.7 m (docs/landmarks.md).
All other heights and radii measured on photograph 01, whose scale (26.4 to 27.7 pixels per metre) follows from those widths. Photograph 01 was taken from the back left of this frame; the small
gabled house in it is placed after that view. Photograph 03 (from below) shows the wall with arched windows that closes the gaps between the tar towers.
Guessed: sides of the head without a photograph repeat the seen ones; the wall between the towers stands on the lines between their middles.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.kit import arched, rect, round_  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_14 import arcs, clock, facing, on, place, relief, sheet  # noqa: E402

TAR = [(9.7, 21.1), (24.2, 4.0), (31.2, 25.6)]
FOOT = -0.8


def materials(k):
    k.material("red", "#7a5044", pattern="brick", size=(0.29, 0.077), line=0.011, color2="#6b5f55", vary=0.24, rough=0.9)
    k.material("yellow", "#998b68", pattern="brick", size=(0.29, 0.077), line=0.011, color2="#8b8067", vary=0.18, rough=0.9)
    k.material("plaster", "#b3b0a6", vary=0.08, rough=0.92)
    k.material("field", "#9d9a90", vary=0.14, rough=0.96)
    k.material("metal", "#878c90", pattern="scales", size=(0.55, 0.42), line=0.02, color2="#6b7074", vary=0.14, rough=0.5, metal=0.3)
    k.material("white", "#b9bab8", pattern="seams", size=(0.55, 3.0), line=0.025, color2="#9a9c9b", vary=0.06, rough=0.55, metal=0.15)
    k.material("tiles", "#7f5140", pattern="tiles", size=(0.24, 0.32), line=0.02, color2="#58392d", vary=0.22, rough=0.9)
    k.material("rock", "#a59a84", pattern="rustic", size=(0.8, 0.4), line=0.025, color2="#6f6656", vary=0.3, rough=0.95)
    k.material("stone", "#b1a996", vary=0.1, rough=0.9)
    k.material("glass", "#2b3339", rough=0.12, kind="window", pattern="panes", size=(0.32, 0.42), color2="#4a4d4e", line=0.04, lit=0.25)
    k.material("iron", "#4a4e50", rough=0.5, metal=0.5)
    k.material("dial", "#aeb8b2", kind="window", rough=0.3, lit=0.9)
    k.material("dark", "#4c4a45", vary=0.2, rough=0.95)
    k.material("door", "#3f3a36", pattern="planks", size=(0.16, 3.0), line=0.012, color2="#26221f", vary=0.12, rough=0.75)


def belt(k, r, z, n):
    """Double string with small holes between the lines, like a perforated band."""
    with k.use("plaster"):
        k.lathe([(r, z), (r + 0.1, z + 0.08), (r + 0.1, z + 0.62), (r, z + 0.7)], n, crease=10, a0=-90 - 180 / n, a1=270 - 180 / n)
    if k.lod == 0:
        with k.use("dark"), k.nocollide():
            for i, L in arcs(k, (r + 0.105), -90 - 180 / n, 360, n):
                for z0 in (0.2, 0.42):
                    sheet(k, box(0.1, z + z0, L - 0.1, z + z0 + 0.07), -0.004)


def rail(k, r, z, h, n, rows=2):
    if k.lod == 2:
        return
    with k.use("iron"), k.nocollide():
        for j in range(rows if k.lod == 0 else 1):
            q = z + h * (rows - j) / rows
            for i, L in arcs(k, r, 0, 360, n):
                k.box(L, 0.05, 0.05, L / 2, 0, q)
        if k.lod == 0:
            for i in range(n):
                with facing(k, r, 360 * i / n):
                    k.box(0.05, 0.05, h, 0, 0, z)


def cap(k, r, z0, z1, z2, z3, sides=8):
    """Lantern on the roof: ring with small square windows, white tent roof, knob."""
    a0 = -90 - 180 / sides
    with k.use("plaster"):
        for i, L in arcs(k, r, a0, 360, sides):
            holes = [rect(L * (0.5 + d), z0 + 0.55, 0.3, 0.4) for d in (-0.27, 0.0, 0.27)] if k.lod == 0 else []
            k.wall(L, z1 - z0, holes, 0.1, z=z0)
        k.lathe([(r - 0.3, z1 - 0.22), (r + 0.28, z1 - 0.18), (r + 0.28, z1)], sides, crease=10, a0=a0, a1=a0 + 360)
    with k.use("white"):
        k.lathe([(r - 0.2, z1 - 0.03), (r + 0.32, z1 - 0.02), (r * 0.55, z1 + (z2 - z1) * 0.5), (0.12, z2)], sides, crease=10, a0=a0, a1=a0 + 360)
    with k.use("metal"):
        k.lathe([(0.16, z2 - 0.15), (0.2, z2 + 0.15), (0.05, z2 + 0.4), (0.0, z3)], 6 if not k.lod else 4)


def strips(k, r0, r1, z0, z1, n, share, low, high, windows=lambda i: None, a0=-90.0):
    """Brick shaft that tapers from r0 to r1, with a field of yellow bricks on each of its n sides."""
    start = a0 - 180 / n
    with k.use("red"):
        k.lathe([(r0, z0), (r1, z1)], n, crease=10, a0=start, a1=start + 360)
    if k.lod == 2:
        return
    lean = lambda z: r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    half = math.sin(math.pi / n)
    for i in range(n):
        a = a0 + 360 * i / n
        with facing(k, 0.0, a):
            ap = math.cos(math.pi / n)
            P = lambda x, z, d=0.0: (x, -(lean(z) * ap + d), z)
            w = windows(i)
            w0, w1 = share * half * lean(low), share * half * lean(high)
            wide = lambda z: w0 + (w1 - w0) * (z - low) / (high - low)
            for a_, b_ in ([(low, high)] if w is None else [(low, w[1] - 0.3), (w[1] + w[2] + 0.45, high)]):
                with k.use("yellow"):
                    k.face([P(-wide(a_), a_, 0.03), P(wide(a_), a_, 0.03), P(wide(b_), b_, 0.03), P(-wide(b_), b_, 0.03)])
            if w is not None:
                count, z, h, width = w
                y = -(lean(z) * ap)
                gap = 0.22
                total = count * width + (count + 1) * gap
                with k.use("stone"):
                    p = box(-total / 2, z - 0.25, total / 2, z + h + 0.4)
                    lights = [box(-total / 2 + gap + j * (width + gap), z, -total / 2 + gap + j * (width + gap) + width, z + h) for j in range(count)]
                    for q in lights:
                        p = p.difference(q)
                    relief(k, p, 0.12, y)
                with k.use("glass"):
                    for q in lights:
                        sheet(k, q, y - 0.03)


def tar_tower(k, x, y, turn):
    n = 16
    fine = k.lod == 0
    m = n
    a0 = -90 - 180 / n
    ring = lambda prof, **q: k.lathe(prof, m, crease=10, a0=a0, a1=a0 + 360, **q)
    with k.at(x, y, yaw=turn):
        with k.use("rock"):
            ring([(9.2, FOOT), (9.2, 0.55), (9.05, 0.6)])
        for i, L in arcs(k, 9.05, a0, 360, n):
            holes = [rect(L / 2 + d, 1.7, 0.72, 1.1) for d in (-0.45, 0.45)] if i % 2 == 0 else []
            with k.use("red"):
                k.wall(L, 3.5, holes, 0.25, z=0.55, reveal="stone")
                if k.lod < 2:                                          # pillars at the corners
                    k.box(0.9, 0.3, 3.4, 0, 0.0, 0.55, top=False)
        with k.use("stone"):
            ring([(9.05, 3.95), (9.35, 4.0), (9.35, 4.18)])
        with k.use("tiles"):
            ring([(9.75, 4.05), (9.75, 4.15), (8.62, 5.5)])
        strips(k, 8.65, 8.75, 5.3, 14.7, n, 0.62, 5.75, 13.9, lambda i: (3, 8.5, 2.5, 0.52) if i % 4 == 1 else None)
        with k.use("plaster"):
            ring([(8.7, 14.5), (8.95, 14.75), (9.3, 15.4), (9.6, 16.3), (9.6, 16.8)])
        belt(k, 9.6, 16.75, n)
        for i, L in arcs(k, 9.6, a0, 360, n):
            kind = i % 4
            holes = [arched(L / 2, 18.4, 2.0, 3.8, n=8)] if kind == 0 else [rect(L / 2 + d, 20.9, 0.95, 1.9) for d in (-0.75, 0.75)] if kind in (1, 3) else []
            with k.use("plaster"):
                k.wall(L, 6.9, holes, 0.25, z=17.4)
            if k.lod < 2:
                with k.use("field"):
                    if kind == 2:
                        sheet(k, box(0.35, 17.8, L - 0.35, 23.6), -0.02)
                    elif kind == 0:
                        relief(k, arched(L / 2, 18.4, 2.0, 3.8, n=8)[0].buffer(0.42, join_style="mitre").difference(arched(L / 2, 18.4, 2.0, 3.8, n=8)[0]).intersection(box(0, 18.2, L, 24)), 0.05)
                    else:
                        sheet(k, box(0.4, 17.8, L - 0.4, 20.4), -0.02)
                if fine and i % 2 == 0:                                # down pipes
                    with k.use("iron"):
                        k.beam((0, -0.12, 17.2), (0, -0.12, 24.2), 0.13)
        with k.use("plaster"):
            ring([(9.6, 24.15), (9.75, 24.25), (9.95, 24.55), (10.05, 24.8)])
        with k.use("metal"):
            ring([(10.05, 24.8), (10.05, 24.92), (9.6, 25.0), (7.6, 26.4), (5.4, 28.8), (3.7, 31.3), (2.5, 33.6)])
        rail(k, 9.75, 24.95, 0.55, 32, 1)
        cap(k, 2.55, 33.4, 34.9, 37.5, 38.1)


def water_tower(k):
    n = 12
    fine = k.lod == 0
    a0 = -90 - 180 / n
    ring = lambda prof: k.lathe(prof, n, crease=10, a0=a0, a1=a0 + 360)
    # low stone house round the foot, eight sides with pillars
    with k.use("rock"):
        for i, L in arcs(k, 7.2, -112.5, 360, 8):
            holes = [rect(L / 2 + d, 2.0, 0.8, 1.05) for d in (-0.5, 0.5)] if i not in (0,) else [rect(L / 2, 0.0, 1.5, 2.6, "door")]
            k.wall(L, 3.7 - FOOT, holes, 0.3, z=FOOT, reveal="stone")
            if k.lod < 2:
                k.box(1.1, 0.7, 3.7 - FOOT, 0, 0.05, FOOT, top=False)
                k.box(0.9, 0.5, 3.7 - FOOT, L * 0.3, 0.05, FOOT, top=False) if fine else None
    with k.use("white"):
        k.lathe([(7.75, 3.62), (7.75, 3.8), (6.4, 4.35), (5.4, 5.0), (4.9, 5.8)], 8, crease=10, a0=-112.5, a1=247.5)
    strips(k, 5.0, 4.5, 5.2, 27.4, n, 0.55, 7.2, 26.4, lambda i: (1, 13.7, 2.3, 0.75) if i % 3 != 1 else (1, 24.0, 1.4, 0.55) if i % 2 else None)
    with k.use("plaster"):
        ring([(4.5, 27.2), (4.8, 27.5), (5.35, 28.5), (6.05, 29.7), (6.05, 30.2)])
        if fine:                                                     # ribs under the head
            for i in range(24):
                with facing(k, 0.0, -90 + 15 * i + 7.5), k.at(yaw=-90), k.at(0, -0.16):
                    k.plate([(4.6, 27.4), (4.9, 27.45), (6.1, 29.45), (6.1, 29.8), (5.6, 29.3)], 0.32)
    belt(k, 6.05, 30.1, n)
    for i, L in arcs(k, 6.05, a0, 360, n):
        dial = i % 3 == 0
        with k.use("plaster"):
            k.wall(L, 36.4 - 30.7, [] if dial else [rect(L * 0.26, 33.6, 0.85, 1.9), rect(L * 0.74, 33.6, 0.85, 1.9)], 0.22, z=30.7)
        if dial:
            with k.use("dark"):
                sheet(k, box(L / 2 - 1.45, 31.4, L / 2 + 1.45, 35.6), -0.03)
            clock(k, L / 2, 33.6, 1.36, -0.05, "dial", "iron", 11.95)
            if fine:
                with k.use("plaster"):
                    q = round_(L / 2, 33.6, 1.36, n=20)[0]
                    relief(k, q.buffer(0.09, join_style="mitre").difference(q), 0.07, -0.04)
        elif k.lod < 2:
            with k.use("field"):
                sheet(k, box(L * 0.1, 31.1, L * 0.9, 33.1), -0.02)
    with k.use("plaster"):
        ring([(6.05, 36.0), (6.2, 36.1), (6.7, 36.5), (6.8, 36.8)])
    with k.use("metal"):
        ring([(6.8, 36.8), (6.8, 36.95), (5.95, 37.05)])
        ring([(5.75, 37.0), (5.7, 38.3), (5.55, 38.45), (4.7, 38.9), (3.6, 40.5), (2.75, 42.0), (2.15, 43.3)])
    rail(k, 6.65, 36.95, 1.15, 24)
    cap(k, 2.05, 43.0, 44.0, 45.4, 45.9)


def between(k):
    """Brick block between the tar towers; only narrow strips of it are seen, each with two tall windows and a round one."""
    order = [TAR[0], TAR[1], TAR[2]]
    if Polygon(order).exterior.is_ccw is False:
        order = order[::-1]
    with k.use("red"):
        for a, b in zip(order, order[1:] + order[:1]):
            with k.along(a, b) as L:
                holes = [arched(L / 2 + d, 5.2, 0.95, 6.6, n=8) for d in (-0.75, 0.75)] + [round_(L / 2, 13.0, 0.6, n=10)]
                k.wall(L, 14.8 - FOOT, holes, 0.3, x=0, z=FOOT)
    with k.use("metal"):
        k.flat(Polygon(order), 14.8)


def house(k):
    """Small gabled house beside the third tower."""
    d = np.array(TAR[2]) - np.array([22.8, 37.9])
    yaw = math.degrees(math.atan2(-d[0], d[1]))
    w, deep, eaves, ridge = 8.8, 8.5, 3.9, 8.4
    with k.at(22.8, 37.9, yaw=yaw):
        with k.use("rock"):
            k.box(w + 0.2, deep + 0.1, 0.45 - FOOT, 0, deep / 2, FOOT, top=False)
        with k.use("red"):
            k.wall(w, 2.6 - 0.45, [arched(s * 2.7, 1.1, 0.95, 2.3, n=6) for s in (-1, 1)] + [rect(0, 0.45, 1.1, 2.1, "door")], 0.25, x=-w / 2, z=0.45, reveal="red")
            for a, b in (((w / 2, 0), (w / 2, deep)), ((-w / 2, deep), (-w / 2, 0))):
                with k.along(a, b) as L:
                    k.wall(L, eaves - 0.45, [rect(q, 1.4, 0.7, 1.1) for q in (2.0, 3.3)], 0.22, z=0.45, reveal="stone")
        with k.use("yellow"):
            g = Polygon([(-w / 2, 2.6), (w / 2, 2.6), (w / 2, eaves), (0, ridge), (-w / 2, eaves)])
            tops = [arched(s * 2.7, 1.1, 0.95, 2.3, n=6) for s in (-1, 1)] + [arched(0, 3.0, 1.15, 2.9, n=8)]
            k.wall(w, 9, tops, 0.25, outline=g, reveal="red")
        if k.lod < 2:
            with k.use("red"):
                o = tops[2][0]
                relief(k, o.buffer(0.32, join_style="mitre").difference(o).intersection(box(-3, 3.0, 3, 9)), 0.05)
        with k.use("tiles"):
            s = (ridge - eaves) / (w / 2)
            for e in (-1, 1):
                q = [(0, -0.8, ridge + 0.12), (0, deep + 2, ridge + 0.12), (e * (w / 2 + 0.7), deep + 2, eaves - 0.7 * s + 0.12), (e * (w / 2 + 0.7), -0.8, eaves - 0.7 * s + 0.12)]
                k.face(q if e < 0 else q[::-1])
                q = [(x, y, z - 0.14) for x, y, z in q]
                with k.use("stone"):
                    k.face(q[::-1] if e < 0 else q)
                    k.box(0.05, deep + 2.8, 0.2, e * (w / 2 + 0.7), deep / 2 + 0.6, eaves - 0.7 * s - 0.05, bottom=True)
        with k.use("stone"):
            for e in (-1, 1):                                       # barge boards and undersides
                P = [(0, ridge + 0.1), (e * (w / 2 + 0.7), eaves - 0.7 * s + 0.1), (e * (w / 2 + 0.7), eaves - 0.7 * s - 0.15), (0, ridge - 0.18)]
                with k.at(0, -0.8):
                    k.plate(Polygon(P).buffer(0), 0.12)


def build(k):
    materials(k)
    water_tower(k)
    for (x, y), turn in zip(TAR, (0.0, 45.0, 90.0)):
        tar_tower(k, x, y, turn)
    between(k)
    house(k)
    for a in (-135, -45, 45, 135):
        k.flood(*on(11.0, a), 0.8, 120, aim=on(-1, a))
    k.flood(28.0, -12.0, 0.8, 130, aim=(0, 1))
    k.flood(-4.0, 34.0, 0.8, 130, aim=(1, -1))
    k.lamp(0, -7.9, 2.9, 5)


if __name__ == "__main__":
    light_weight(4.5, 30.0)
    export("obuda_gasworks", build, **place("obuda_gasworks"), rays=(48, 24, 24), replaces=["w253040244", "w253040245", "w253040247", "w253040248"], info={"name": "Towers of the Obuda Gasworks", "local": "Óbudai Gázgyár", "year": 1914})
