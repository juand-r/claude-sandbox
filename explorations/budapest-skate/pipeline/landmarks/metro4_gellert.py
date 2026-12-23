"""Szent Gellert ter at street level: the spring pavilion (Forrashaz, 2003) with its white lattice dome, and the entrance of metro line 4 (2014, architects Sporaarchitects)
with its broad stairs, the three mirror pools and the glass railing. No underground hall.

From the map: pavilion 6.8 m wide with eight sides, round path of radius 6.8 m, six steps in front and five at the left, the entrance with 30 steps down between
the pools, the line of the glass wall. Photograph 09 shows the dome (lattice of diamonds on eight strong legs), 01 and 02 the entrance.
Guessed: height of the pavilion (6.4 m, from its width in photograph 09), its basin, profile of the concrete beam.

z = 0 is the round platform of the pavilion, 107.7 m above the sea; the ground around lies 0.5 to 1 m lower (laser heights).
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.kit import export  # noqa: E402
from shared_5 import calmer_light, floor, sign, wall  # noqa: E402

E, N, FRONT, GROUND = 979.49, -1561.84, 81.8, 107.7
R = 3.45                                                # radius of the eight legs
SPRING, RISE = 3.0, 3.1                                 # foot of the dome, its height
STREET = -0.9                                           # pavement in front of the pavilion
PIT = [(-41.4, -41.2), (-55.8, -38.6), (-57.6, -46.4), (-43.5, -49.9)]            # stairs of the metro: upper edge, left, right
POOLS = [[(-36.7, -42.6), (-41.3, -41.9), (-43.3, -49.9), (-36.1, -45.1)], [(-55.9, -39.7), (-62.9, -38.7), (-64.8, -41.1), (-63.1, -45.1), (-57.7, -46.4)],
         [(-45.8, -51.7), (-62.2, -47.7), (-59.1, -54.7), (-53.1, -56.4)]]
PAVEMENT = -0.9                                         # ground at the metro
DOWN, TURN = 4.5, -13.9                                 # depth of the pit, direction of its stairs


def materials(k):
    k.material("white", "#e9e8e2", vary=0.06)
    k.material("limestone", "#cdbfa5", pattern="ashlar", size=(1.2, 0.6), line=0.008, color2="#9d8f76", vary=0.16)
    k.material("paving", "#bcb09b", pattern="paving", size=(0.6, 0.6), line=0.012, color2="#94886f", vary=0.12)
    k.material("step", "#c4b9a5", pattern="ashlar", size=(1.2, 9.0), line=0.01, color2="#978b75", vary=0.1)
    k.material("concrete", "#a59f94", vary=0.2)
    k.material("water", "#3b6a70", rough=0.04, kind="glass", vary=0.02)
    k.material("glass", "#8fb0ae", rough=0.05, kind="glass", vary=0.02)
    k.material("steel", "#9a9d9f", rough=0.35, metal=0.7)
    k.material("shutter", "#6b5227", rough=0.5, kind="window", pattern="bands", size=(1.0, 0.12), line=0.02, color2="#3c2d14", lit=1.0)
    k.material("blue", "#1d2b4d", rough=0.4)
    k.material("letters", "#e8e8e8", rough=0.5)
    k.material("lamp", "#fff0c8", kind="light")


def pavilion(k):
    """Eight strong legs, ring, dome of crossing ribs with diamond openings, basin with the hot spring."""
    n = 8
    a = np.radians(22.5 + 45 * np.arange(n))
    with k.use("white"):
        for t in a:
            with k.at(R * math.cos(t), R * math.sin(t), 0, yaw=math.degrees(t) + 90):
                p = [(-0.42, 0), (0.42, 0), (0.27, SPRING), (-0.27, SPRING)]
                k.face([(p[0][0], -0.55, 0), (p[1][0], -0.55, 0), (p[2][0], -0.3, SPRING), (p[3][0], -0.3, SPRING)])
                k.face([(p[1][0], 0.45, 0), (p[0][0], 0.45, 0), (p[3][0], 0.25, SPRING), (p[2][0], 0.25, SPRING)])
                k.face([(p[1][0], -0.55, 0), (p[1][0], 0.45, 0), (p[2][0], 0.25, SPRING), (p[2][0], -0.3, SPRING)])
                k.face([(p[0][0], 0.45, 0), (p[0][0], -0.55, 0), (p[3][0], -0.3, SPRING), (p[3][0], 0.25, SPRING)])
        m = (32, 16, 8)[k.lod]
        k.lathe([(R - 0.32, SPRING), (R + 0.36, SPRING), (R + 0.4, SPRING + 0.12), (R + 0.36, SPRING + 0.42), (R - 0.28, SPRING + 0.42), (R - 0.32, SPRING)], m, crease=25)
        k.lathe([(0.62, SPRING + RISE + 0.36), (0.62, SPRING + RISE + 0.55), (0, SPRING + RISE + 0.62)], (16, 8, 5)[k.lod])
        if k.lod < 2:
            ribs, rows = (16, 6) if k.lod == 0 else (12, 4)
            r0, z0 = R + 0.05, SPRING + 0.4
            def point(i, j, s):
                """Node j on rib i; ribs of both directions (s) cross at the nodes."""
                u = 2 * math.pi * (i + s * j / 2) / ribs
                e = math.radians(80) * j / rows
                return np.array([r0 * math.cos(e) * math.cos(u), r0 * math.cos(e) * math.sin(u), z0 + RISE * math.sin(e)])
            for s in (-1, 1):
                for i in range(ribs):
                    for j in range(rows):
                        w = 0.34 - 0.2 * j / rows
                        p, q = point(i, j, s), point(i, j + 1, s)
                        k.beam(tuple(p), tuple(q), w, 0.16)
        else:
            k.dome(R + 0.05, RISE, z=SPRING + 0.4, n=10, rows=4)
    with k.use("limestone"):                                          # basin
        k.lathe([(1.75, 0), (1.75, 0.55), (1.45, 0.55), (1.45, 0.3)], (24, 12, 8)[k.lod], crease=30)
        k.lathe([(0.32, 0.3), (0.24, 0.9), (0.6, 1.1), (0.55, 1.14), (0, 1.05)], (14, 8, 5)[k.lod], crease=30)
    with k.use("water"):
        k.flat(shapely.Point(0, 0).buffer(1.46, quad_segs=5), 0.42)
    k.lamp(0, 0, 2.4, 26)


def platform(k):
    """Round path with steps in front (6) and at the left (5)."""
    n = (48, 24, 12)[k.lod]
    disc = shapely.Point(0, 0).buffer(6.9, quad_segs=n // 4)
    left = shapely.box(-10.6, -1.6, -6.4, 1.6)
    front = shapely.box(-1.75, -9.6, 1.75, -6.6)
    with k.use("paving"):
        k.flat(shapely.union_all([disc, left, front]), 0.0)
    with k.use("limestone"):
        k.lathe([(6.92, -1.6), (6.92, 0.0)], n)
        for s in (-1, 1):
            with k.along((-1.75, -6.6), (-1.75, -9.6)) if s < 0 else k.along((1.75, -9.6), (1.75, -6.6)) as L:
                wall(k, L, 1.6, z=-1.6)
        k.box(4.2, 0.3, 1.6, -8.5, -1.6, -1.6, top=True); k.box(4.2, 0.3, 1.6, -8.5, 1.6, -1.6, top=True)
    with k.use("step"):
        with k.at(0, -9.6 - 6 * 0.4, 0):
            k.stairs(3.5, 6, -STREET / 6, 0.4, z=STREET)
        with k.at(-10.6 - 5 * 0.4, 0, 0, yaw=-90):
            k.stairs(3.2, 5, 0.12, 0.4, z=-0.6)


def entrance(k):
    """Stairs down to the metro between the pools: 30 steps, concrete walls, beam with lamps, sign and shutter below the glass railing."""
    top = PAVEMENT
    c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    with k.at(-50.6, -48.1, top, yaw=TURN):                           # middle of the lower edge; +y climbs to the street
        w, run = 14.2, 0.31
        with k.use("step"):
            with k.at(0, 0.6, 0):
                k.stairs(w, 30, DOWN / 30, run, z=-DOWN)
            k.flat(shapely.box(-w / 2, -2.4, w / 2, 0.6), -DOWN)
        with k.use("limestone"):
            for q in (-1, 1):
                a, b = (q * w / 2, -2.4), (q * w / 2, 0.6 + 30 * run)
                with k.along(*((a, b) if q < 0 else (b, a))) as L:    # the faces look into the pit
                    wall(k, L, DOWN - 0.4, z=-DOWN)
                    k.box(L, 0.34, 1.35, L / 2, 0.17, -0.4)          # parapet, seen from both sides
        with k.use("shutter"):
            with k.at(0, -2.1, 0):
                k.plate(shapely.box(-w / 2, -DOWN, w / 2, -1.3), 0.1, y=-0.1)
                k.face([(w / 2, 0.02, -DOWN), (-w / 2, 0.02, -DOWN), (-w / 2, 0.02, -1.3), (w / 2, 0.02, -1.3)])
        with k.use("blue"):
            with k.at(0, -1.0, 0, yaw=180):
                k.box(9.0, 0.12, 0.42, 0, 0, -1.72, bottom=True)
        if k.lod < 2:
            with k.use("letters"), k.at(0, -1.0, 0, yaw=180):
                sign(k, "Szent Gellért tér - Műegyetem", 0.24, 0.02, 0, -1.63, -0.065)
        with k.use("concrete"):                                       # rounded beam below the bridge
            t = np.linspace(-0.5 * math.pi, 0.5 * math.pi, (9, 6, 4)[k.lod])
            sec = [(0.0, -1.35)] + [(0.75 * math.cos(u), -0.7 + 0.62 * math.sin(u)) for u in t] + [(0.55, -0.05), (0.55, 0.32), (0.0, 0.32)]
            k.sweep(sec, [(w / 2, -0.95), (-w / 2, -0.95)], z=0.0)
        with k.use("paving"):
            k.flat(shapely.box(-w / 2, -3.4, w / 2, -0.95), 0.33)
        with k.use("glass"), k.nocollide():
            k.box(w, 0.03, 0.95, 0, -0.5, 0.32)
        if k.lod < 2:
            with k.use("steel"):
                for x in np.linspace(-w / 2 + 0.2, w / 2 - 0.2, (15, 8)[k.lod]):
                    k.box(0.1, 0.16, 1.1, float(x), -0.42, 0.2, bottom=True)
                for x in (-2.4, 2.4, -w / 2 + 0.25, w / 2 - 0.25):   # rails down the stairs
                    p, q = np.array([x, 0.7, -DOWN]), np.array([x, 0.6 + 30 * run, 0.0])
                    for h in (0.5, 0.75, 1.0):
                        k.beam((*p[:2], p[2] + h), (*q[:2], q[2] + h), 0.05, 0.05)
                    for f in np.linspace(0, 1, 6):
                        m = p + (q - p) * f
                        k.box(0.07, 0.07, 1.05, x, float(m[1]), float(m[2]))
            with k.use("lamp"):
                for x in (-4.6, 0, 4.6):
                    k.box(2.6, 0.1, 0.08, x, 0.02, -0.12, bottom=True)
        k.lamp(0, 1.6, -1.6, 45)
    for i, p in enumerate(POOLS):                                     # mirror pools with a rounded rim over which the water runs
        q = Polygon(p).buffer(0.25)
        z = top + (0.95 if i == 2 else 0.6)
        rim = q.exterior.simplify(0.06 if k.lod == 0 else 0.3).coords
        with k.use("limestone"):
            k.sweep([(0.12, -1.2), (0.12, z - 0.16), (0.02, z - 0.03), (-0.25, z)], shapely.geometry.polygon.orient(Polygon(rim)).exterior.coords[:-1], closed=True)
        with k.use("water"):
            floor(k, Polygon(rim).buffer(-0.25), z + 0.005)


def build(k):
    materials(k)
    platform(k)
    pavilion(k)
    entrance(k)
    k.flood(0, 5.2, 0.4, 24, aim=(0, -1)); k.flood(0, -5.2, 0.4, 24, aim=(0, 1))


if __name__ == "__main__":
    disc = [(7.0 * math.cos(t), 7.0 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]]
    c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    hole = [(-50.6 + c * x - s * y, -48.1 + s * x + c * y) for x, y in ((-7.1, -1.0), (7.1, -1.0), (7.1, 9.9), (-7.1, 9.9))]
    around = [(-50.6 + c * x - s * y, -48.1 + s * x + c * y) for x, y in ((-15.5, -9.5), (15.5, -9.5), (15.5, 11.5), (-15.5, 11.5))]
    calmer_light()
    export("metro4_gellert", build, E, N, FRONT, GROUND, replaces=["w114812517"], cut=[disc, hole], pads=[([(-3, -14.5), (3, -14.5), (3, -11.9), (-3, -11.9)], STREET), (around, PAVEMENT)],
           info={"name": "Szent Gellért tér, Forrásház és metróbejárat", "name_en": "Szent Gellért tér: spring pavilion and metro entrance", "year": "2003, 2014", "architect": "Sporaarchitects (metro)"})
