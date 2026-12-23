"""Water tower on Margaret Island, 1909-1911 by Rezso Vilmos Ray and Szilard Zielinski.              run: python landmarks/island_water_tower.py

Frame: origin = middle, z = 0 at the paving (101.8 m above the sea).
Looked up: height 57 m, tank 13 m wide (docs/landmarks.md). Measured on photographs 04, 05 and 06 with the width of the tank as scale: legs on a circle of 4.7 m, balconies at 29.2 m, tank wall
35.0 to 40.0 m, gallery of the lantern at 45.9 m, crown 50.0 to 52.2 m, then the mast. The lowest part stands behind the open-air stage on all photographs: round plinth, two rings of beams and the
stair core with its long windows are drawn after what is visible above it.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.kit import rect, round_  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_14 import arcs, disc, facing, leaning, on, place, relief, sheet  # noqa: E402

LEGS = 4.7
FLOOR, TANK, EAVES, TOP = 29.2, 35.0, 40.0, 57.0
LAMP = 45.9                                                          # gallery round the lantern
FOOT = -1.0
BAY = [-112.5 + 45 * i for i in range(8)]                             # directions of the legs


def materials(k):
    k.material("concrete", "#b0a88f", pattern="ashlar", size=(2.4, 1.2), line=0.008, color2="#a99f83", vary=0.1, rough=0.93)
    k.material("trim", "#b8b099", vary=0.08, rough=0.92)
    k.material("shade", "#8f8871", vary=0.1, rough=0.95)
    k.material("copper", "#64736d", pattern="seams", size=(0.62, 0.9), line=0.03, color2="#4b5853", vary=0.18, rough=0.65)
    k.material("glass", "#262d32", rough=0.12, kind="window", pattern="panes", size=(0.55, 0.75), color2="#5a5648", line=0.045, lit=0.4)
    k.material("frame", "#5d584a", rough=0.7)
    k.material("iron", "#3b3d3b", rough=0.5, metal=0.6)
    k.material("stone", "#a69e8c", pattern="ashlar", size=(1.0, 0.45), line=0.015, color2="#6f6858", vary=0.2, rough=0.93)
    k.material("paving", "#a29c90", pattern="paving", size=(0.6, 0.6), line=0.012, color2="#7e786c", vary=0.14, rough=0.95)
    k.material("door", "#5a4a38", pattern="planks", size=(0.14, 3.0), line=0.012, color2="#3a2f23", vary=0.12, rough=0.75)


def loops(k, r, z, n, h, post):
    """Low posts with bent iron bars between them, round the edge of a roof."""
    if k.lod == 2:
        return
    for i in range(n):
        a = 360 * i / n
        with facing(k, r, a, z):
            with k.use("trim"):
                k.box(post, 0.2, h, 0, 0, 0)
        if k.lod == 0:
            w = math.radians(360 / n) * r
            with facing(k, r, a + 180 / n, z), k.use("iron"), k.nocollide():
                for s in (-1, 1):
                    k.beam((s * w * 0.27, 0, 0), (s * w * 0.27, 0, h * 1.25), 0.03)
                k.beam((-w * 0.27, 0, h * 1.25), (w * 0.27, 0, h * 1.25), 0.03)
                k.beam((-w * 0.5, 0, h * 0.7), (w * 0.5, 0, h * 0.7), 0.025)


def foot(k):
    n = (32, 16, 8)[k.lod]
    with k.use("stone"):
        k.lathe([(6.1, FOOT), (6.1, 0.3), (5.75, 0.3), (5.75, 0.6)], n, crease=20)
    with k.use("paving"):
        k.flat(disc(5.75, n), 0.6)
    with k.use("concrete"):                                          # core with the stair
        k.lathe([(1.95, 0.6), (1.95, FLOOR)], (16, 8, 6)[k.lod], crease=50)
    for a in BAY:
        with facing(k, LEGS, a):
            with k.use("concrete"):
                k.box(*((0.62, 0.95) if k.lod < 2 else (1.15, 1.15)), FLOOR, 0, 0, 0.6, top=False)
            if k.lod < 2:
                with k.use("trim"):
                    k.box(0.9, 1.25, 0.9, 0, 0, 0.6)
                    k.frustum([(-0.45, -0.62), (0.45, -0.62), (0.45, 0.62), (-0.45, 0.62)], 0.3, 0.7, 1.5)
                    for s in (-1, 1):                                  # rounded strips on the outer face
                        k.box(0.14, 0.1, FLOOR - 4.6, s * 0.2, -0.5, 2.0, top=False)
                    if k.lod == 0:
                        for z in (26.2, 27.5):
                            k.box(0.78, 1.12, 0.22, 0, 0, z, bottom=True)
    if k.lod == 2:
        return
    for z in (10.2, 19.8):                                           # rings of beams with spokes to the core
        with k.use("concrete"):
            for i, L in arcs(k, LEGS - 0.1, BAY[0], 360, 8):
                k.box(L, 0.4, 0.75, L / 2, 0, z, bottom=True)
            for a in BAY:
                with facing(k, (LEGS + 1.9) / 2, a):
                    k.box(0.34, LEGS - 1.9, 0.6, 0, 0, z + 0.05, bottom=True)
    for a in (-90, 0, 90, 180):                                       # long windows of the stair, doors below
        with facing(k, 1.95, a):
            with k.use("trim"):
                for z in (4.6, 12.0, 21.4):
                    relief(k, box(-0.62, z - 0.25, 0.62, z + 5.2).difference(box(-0.38, z, 0.38, z + 4.9)), 0.24, 0.13)
            for z in (4.6, 12.0, 21.4):
                with k.use("glass"):
                    sheet(k, box(-0.38, z, 0.38, z + 4.9), -0.03)
            with k.use("trim"):
                relief(k, box(-0.75, 0.6, 0.75, 3.2).difference(box(-0.5, 0.6, 0.5, 2.9)), 0.3, 0.16)
            with k.use("door"):
                sheet(k, box(-0.5, 0.6, 0.5, 2.9), -0.03)


def balconies(k):
    """Room behind the legs with a bowed balcony and a high window in every bay, then the panels that lead out to the tank."""
    fine = k.lod == 0
    r = LEGS - 0.1
    with k.use("shade"):
        k.flat(disc(r + 0.3, 16 if k.lod < 2 else 8), FLOOR - 0.55, up=False)
    curve = [(LEGS + 0.45, FLOOR + 0.4), (LEGS + 0.5, FLOOR + 1.7), (LEGS + 0.72, FLOOR + 3.1), (LEGS + 1.15, FLOOR + 4.4), (6.42, TANK - 0.2), (6.42, TANK + 0.35)]
    for i, L in arcs(k, r, BAY[0], 360, 8):
        a = BAY[0] + 22.5 + 45 * i
        w = L - 0.62
        glass = Polygon([(L / 2 - w * 0.43, FLOOR), (L / 2 + w * 0.43, FLOOR), (L / 2 + w * 0.43, FLOOR + 2.45), (L / 2 + w * 0.24, FLOOR + 3.1), (L / 2 - w * 0.24, FLOOR + 3.1), (L / 2 - w * 0.43, FLOOR + 2.45)])
        with k.use("concrete"):
            k.wall(L, 3.9, [(glass, "window")], 0.3, z=FLOOR - 0.55, frame="frame", bars=(3, 3), bar=0.06, reveal="trim")
            # sloping panel from the lintel out to the tank
            half = lambda q: (q * math.sin(math.radians(22.5)), -(q * math.cos(math.radians(22.5)) - r * math.cos(math.radians(22.5))))
            a0, b0 = half(r + 0.02), half(6.25)
            P = [(L / 2 - a0[0], a0[1], FLOOR + 3.3), (L / 2 + a0[0], a0[1], FLOOR + 3.3), (L / 2 + b0[0], b0[1], TANK - 0.1), (L / 2 - b0[0], b0[1], TANK - 0.1)]
            k.face(P)
        if k.lod == 2:
            continue
        depth = 1.0
        n = 7 if fine else 4
        bow = [(L / 2 + (w / 2 - 0.02) * math.sin(t), 0.12 - (depth + 0.15) * math.cos(t) ** 0.8 if abs(t) < 1.57 else 0.12) for t in np.linspace(-math.pi / 2, math.pi / 2, n)]
        slab = Polygon([(L / 2 - w / 2 + 0.02, 0.25), *bow, (L / 2 + w / 2 - 0.02, 0.25)])
        with k.use("trim"):
            k.prism(slab, FLOOR - 0.28, FLOOR, bottom=True)
            path = bow
            if fine:
                k.sweep([(-0.28, -0.75), (-0.05, -0.42), (0.1, -0.28), (0.1, 0.0)], path, z=FLOOR, caps=False)
                k.sweep([(-0.12, 0.92), (0.08, 0.92), (0.08, 1.06), (-0.12, 1.06), (-0.12, 0.92)], path, z=FLOOR, caps=False)
                k.sweep([(0.03, 0.0), (0.03, 0.22), (-0.1, 0.22), (-0.1, 0.0)], path, z=FLOOR, caps=False)
                pts = np.array(path)
                s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
                for q in np.linspace(0.12, s[-1] - 0.12, 9):
                    x, y = np.interp(q, s, pts[:, 0]), np.interp(q, s, pts[:, 1])
                    k.box(0.16, 0.13, 0.72, x, y, FLOOR + 0.21, top=False)
            else:
                k.sweep([(0.05, -0.5), (0.05, 1.05), (-0.1, 1.05), (-0.1, 0)], path, z=FLOOR, caps=False)
    for a in BAY:                                                    # ribs from the legs to the tank
        with facing(k, 0.0, a), k.use("trim"):
            with k.at(yaw=-90):                                       # x now runs outwards
                p = Polygon([(LEGS - 0.4, FLOOR), *curve, (6.0, TANK + 0.35), (5.6, TANK - 0.2), (LEGS - 0.4, FLOOR + 3.2)])
                with k.at(0, 0.24):
                    if k.lod < 2:
                        with k.at(0, -0.48):
                            k.plate(p, 0.48)
                    else:
                        with k.at(0, -0.48):
                            k.plate(p.simplify(0.4), 0.48)


def tank(k):
    fine = k.lod == 0
    R = 6.5
    if k.lod == 2:
        with k.use("concrete"):
            k.lathe([(6.2, TANK - 0.1), (R, TANK), (R, EAVES)], 16)
    else:
        with k.use("shade"):
            k.flat(disc(R, 24), TANK - 0.02, up=False)
        with k.use("concrete"):
            for b in range(8):
                for i, L in arcs(k, R, BAY[0] + 45 * b, 45, 3 if fine else 1):
                    if fine:
                        holes = [rect(L / 2 + d * L, TANK + 1.3, 0.3, 2.15) for d in (-0.32, 0.0, 0.32)] if i == 1 else [rect(L * (0.86 if i == 0 else 0.14), TANK + 1.3, 0.3, 2.15)]
                    else:
                        holes = [rect(L / 2, TANK + 1.3, 2.8, 2.15)]
                    k.wall(L, EAVES - TANK, holes, 0.22, z=TANK)
        for a in BAY:                                                # flat pilaster on every rib, field round the windows
            with facing(k, R, a), k.use("trim"):
                k.box(0.7, 0.2, EAVES - TANK, 0, 0.0, TANK)
        with k.use("trim"):
            n = 48 if fine else 24
            k.lathe([(R - 0.3, TANK - 0.02), (R + 0.12, TANK), (R + 0.14, TANK + 0.3), (R, TANK + 0.38)], n, crease=25)
            for z in (TANK + 1.05, TANK + 3.62):
                k.lathe([(R, z), (R + 0.07, z + 0.03), (R + 0.07, z + 0.14), (R, z + 0.17)], n, crease=25)
            if fine:
                for b in range(8):
                    for d in (-10.5, -3.6, 3.6, 10.5):
                        with facing(k, R, BAY[0] + 22.5 + 45 * b + d):
                            k.box(0.16, 0.16, 2.2, 0, 0.0, TANK + 1.25)
    with k.use("trim"):
        if k.lod < 2:
            n = 48 if fine else 24
            k.lathe([(R, EAVES - 0.75), (R + 0.1, EAVES - 0.7), (R + 0.1, EAVES - 0.5), (R + 0.48, EAVES - 0.42), (R + 0.5, EAVES - 0.12), (R + 0.6, EAVES + 0.02), (R + 0.6, EAVES + 0.18), (4.8, EAVES + 0.26)], n, crease=25)
            if fine:
                for _ in k.ring(48, R + 0.1):
                    k.box(0.26, 0.36, 0.2, 0, -0.14, EAVES - 0.62, bottom=True)
        else:
            k.lathe([(R, EAVES - 0.6), (R + 0.6, EAVES - 0.1), (R + 0.6, EAVES + 0.2), (4.8, EAVES + 0.25)], 16)
    loops(k, R + 0.42, EAVES + 0.16, 36, 0.62, 0.24)


def roof(k):
    fine = k.lod == 0
    n = (40, 20, 10)[k.lod]
    foot_r, top_r = 5.35, 2.0
    slope = [(foot_r, EAVES + 0.2), (4.0, EAVES + 2.5), (2.85, EAVES + 4.35), (top_r, LAMP - 0.35)]
    with k.use("copper"):
        k.lathe(slope, n, crease=40)
    if k.lod < 2:                                                     # round eyes in two rows
        for row, (z, shift) in enumerate(((EAVES + 3.1, 0.0), (EAVES + 4.3, 22.5))):
            r = float(np.interp(z, [p[1] for p in slope], [p[0] for p in slope]))
            for i in range(8 if fine else 4):
                with facing(k, r + 0.04, -90 + shift + 360 * i / (8 if fine else 4), z):
                    with leaning(k, 32.0):
                        o = round_(0, 0, 0.36, n=10)[0]
                        with k.use("copper"):
                            relief(k, o.buffer(0.13, join_style="mitre").difference(o), 0.16, y=0.1)
                        with k.use("glass"):
                            sheet(k, o, -0.02)
    with k.use("trim"):                                              # gallery round the lantern
        k.lathe([(top_r - 0.05, LAMP - 0.75), (2.1, LAMP - 0.4), (2.45, LAMP - 0.25), (2.5, LAMP), (1.0, LAMP + 0.02)], n, crease=25)
        if fine:
            for _ in k.ring(24, 2.1):
                k.box(0.16, 0.34, 0.18, 0, -0.1, LAMP - 0.42, bottom=True)
    loops(k, 2.36, LAMP, 16, 0.75, 0.2)
    with k.use("concrete"):
        k.lathe([(1.35, LAMP), (1.35, 49.7)], 8, crease=20, a0=22.5, a1=382.5)
    with k.use("trim"):
        if k.lod < 2:
            for a in BAY:
                with facing(k, 1.35, a):
                    k.box(0.3, 0.2, 3.5, 0, 0.0, LAMP)
        k.lathe([(1.35, 49.4), (1.5, 49.55), (1.85, 49.72), (1.85, 49.95), (0.0, 50.02)], n, crease=25)
        if fine:
            for a in range(4):
                with facing(k, 1.25, -90 + 90 * a):
                    with k.use("glass"):
                        sheet(k, box(-0.25, LAMP + 1.3, 0.25, LAMP + 2.6), -0.02)
        for i in range(8 if k.lod < 2 else 4):                          # crown of bent ribs
            a = -90 + 360 * i / (8 if k.lod < 2 else 4)
            path = [(1.42, 50.0), (1.36, 50.6), (1.0, 51.2), (0.55, 51.75), (0.22, 52.2)]
            k.tube([(*on(r, a), z) for r, z in (path if fine else path[::2])], 0.11, 5 if fine else 3)
        k.lathe([(0.0, 52.0), (0.3, 52.1), (0.22, 52.3), (0.34, 52.5), (0.3, 52.72), (0.1, 52.9)], 8 if fine else 5, crease=60)
    with k.use("iron"):
        k.lathe([(0.1, 52.85), (0.04, TOP)], 6 if fine else 3)
        if fine:
            k.lathe([(0.35, 50.0), (0.42, 50.4), (0.3, 50.9), (0.0, 51.0)], 8)       # bell of the crown


def build(k):
    materials(k)
    foot(k)
    balconies(k)
    tank(k)
    roof(k)
    for a in (-45, 45, 135, 225):                                     # warm light from the ground and from the balconies
        k.flood(*on(13.0, a), 1.0, 240, aim=on(-1, a))
        k.lamp(*on(5.2, a), FLOOR + 0.5, 9)
        k.lamp(*on(2.2, a), LAMP + 0.5, 4)
        k.lamp(*on(3.3, a), 8.0, 7)


if __name__ == "__main__":
    light_weight()
    export("island_water_tower", build, **place("island_water_tower"), rays=(64, 32, 24), replaces=["w135302046"], info={"name": "Margaret Island Water Tower", "local": "Margitszigeti víztorony", "year": 1911})
