"""Puskas Arena (Gyorgy Skardelli, 2017 to 2019) with the stone tower of the old People's Stadium (Karoly David, 1953) before its front.

Origin: middle of the outline on the map; x along the pitch, the front with the old tower looks to the east (towards -y). z = 0 is the square before the front.
Dimensions
  outline       OpenStreetMap r8766354: edge of the roof 315.9 x 259.3 m, a super-ellipse of exponent 2.05 (fits the 67 points within 0.8 m); opening of the roof r10981440: 182.6 x 127.6 m
  height        50.7 m (Wikipedia) = highest ring of the roof; 38 stair towers (Wikipedia)
  elevation     read off photograph 06, taken from far away, with the 50.7 m as measure: towers 32.5, white tube on the upper edge of the skin 41, edge of the roof 47, tubes over the
                stairs 10.5. The towers stand 22.7 m apart (40 places on the ring); two places are empty behind the old tower.
  old tower     w629944829: 16.6 x 31 m, about 26 m high (from photograph 01)
Guessed: the inside of the terraces, the depth of the concourse (7.2 m above the square), the shape of the three tiers (photograph 08). The white foot bridges at both ends are missing.
The seats are smooth slopes with the rows drawn by the shader, so that one can ride them like a bowl; the aisles are strips between them.

    python landmarks/puskas_arena.py [preview picture.png]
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
from landmarks import shared_group8 as s8
from landmarks import shared_group12 as g12
from landmarks.shared_ground import Ground

E, N, FRONT = 4347.83, 575.19, 103.0
A, B, EXP = 157.95, 129.65, 2.05
A1, B1, EXP1 = 91.3, 63.8, 2.25
SECTORS = 40
OLD = 9.5                                       # x of the old tower; the ring starts there
TOP, TUBE, EDGE = 32.5, 41.0, 47.0
DECK = 7.2                                      # floor of the concourse above the square
SKIN = [(10.6, 14.0), (15.5, 12.8), (21.0, 11.2), (27.0, 9.2), (33.0, 7.2), (37.5, 5.8), (TUBE, 4.8)]        # height, distance behind the edge of the roof


def materials(k):
    k.material("mesh", "#949591", rough=0.8, pattern="ashlar", size=(2.9, 3.75), color2="#575956", vary=0.07, line=0.07)
    k.material("concrete", "#aeaba3", rough=0.9, pattern="ashlar", size=(3.4, 2.6), color2="#8d8a82", vary=0.07, line=0.012)
    k.material("panel", "#c3c4bf", rough=0.7, vary=0.05)
    k.material("holes", "#2f8a4a", rough=0.95, kind="light", lit=0.6, pattern="bands", size=(0.01, 400.0), color2="#2c2d2b", vary=0.1)      # dark by day (second colour), green at night (first colour)
    k.material("eaves", "#c8281e", rough=0.6, kind="light", lit=0.14, pattern="bands", size=(0.01, 400.0), color2="#7c7f7d", vary=0.05)    # underside of the roof's edge: grey by day, red at night (photographs 10, 11)
    k.material("grid", "#bdbab0", rough=0.85, pattern="lattice", size=(0.92, 0.92), line=0.36)
    k.material("white", "#d9dbd8", rough=0.45, vary=0.03)
    k.material("rim", "#8f928f", rough=0.5, metal=0.3, pattern="ashlar", size=(2.95, 2.4), color2="#6b6d6b", vary=0.05, line=0.03)
    k.material("roof", "#7d8285", rough=0.5, metal=0.3, pattern="seams", size=(0.9, 6.0), vary=0.05, line=0.05)
    k.material("clear", "#b9c3c6", rough=0.25, metal=0.1, pattern="panes", size=(2.8, 2.8), color2="#8d9798", line=0.1, vary=0.05, kind="glass")
    k.material("under", "#4b4e50", rough=0.8, vary=0.06)
    k.material("steel", "#8b9092", rough=0.5, vary=0.05)
    k.material("truss", "#83898b", rough=0.55, pattern="lattice", size=(4.4, 4.4), line=0.5)
    k.material("seats", "#8e2a2b", rough=0.6, pattern="bands", size=(0.55, 0.3), color2="#5d3432", vary=0.09)
    k.material("aisle", "#a9a69e", rough=0.9, pattern="bands", size=(0.24, 0.18), color2="#7f7c75", vary=0.06)
    k.material("floor", "#a29f98", rough=0.9, pattern="paving", size=(1.2, 0.6), color2="#85827b", vary=0.06, line=0.012)
    k.material("dark", "#1f2325", rough=0.1, kind="window", pattern="panes", size=(1.9, 3.2), color2="#5e6365", line=0.09, lit=0.5)
    k.material("step", "#b2afa7", rough=0.9, vary=0.07)
    k.material("grass", "#48613a", rough=0.95, pattern="bands", size=(5.5, 5.5), color2="#546f43", vary=0.06)
    k.material("line", "#e4e6de", rough=0.9, vary=0.02)
    k.material("rail", "#8fa0a8", rough=0.5, metal=0.4, vary=0.04)
    k.material("stone", "#a39b88", pattern="ashlar", size=(1.3, 0.6), color2="#7f7869", vary=0.14, line=0.02)
    k.material("trim", "#c0b9a8", rough=0.9, vary=0.09)
    k.material("door", "#4a3c30", rough=0.6, pattern="panes", size=(0.9, 1.4), color2="#2e251d", line=0.08)
    k.material("lamp", "#f1f3ee", kind="light", lit=1.2)
    k.material("board", "#30363a", kind="light", lit=0.5)


def rings(k):
    """Points of the roof's edge and of its opening, `per` for each of the 40 places, and the outward vectors."""
    per = (4, 2, 1)[k.lod]
    start = math.degrees(math.atan2(-B, OLD))
    out = g12.superellipse(A, B, SECTORS * per, EXP, start)
    return out, g12.superellipse(A1, B1, SECTORS * per, EXP1, start), g12.ring_normals(out), per


class Ring:
    """Lines at a distance d behind the edge of the roof, and points on them by place number (0 = the old tower, counted counter-clockwise)."""
    def __init__(self, k):
        self.fine = g12.superellipse(A, B, SECTORS * 8, EXP, math.degrees(math.atan2(-B, OLD)))
        self.n = g12.ring_normals(self.fine)

    def at(self, u, d):
        i = u * 8
        a, t = int(math.floor(i)), i - math.floor(i)
        p, q = (self.fine[j % len(self.fine)] - self.n[j % len(self.fine)] * d for j in (a, a + 1))
        return p + (q - p) * t

    def yaw(self, u):
        n = self.n[int(round(u * 8)) % len(self.fine)]
        return math.degrees(math.atan2(n[1], n[0])) + 90


def tower(k):
    """One stair tower: concrete wedge, frame and openwork on its front. Frame: y = 0 is the front, 7 m behind the edge of the roof."""
    w = 7.4
    if k.lod == 2:
        with k.use("concrete"):
            k.face([[-w / 2, 0, 0], [w / 2, 0, 0], [w / 2, 0.4, TOP], [-w / 2, 0.4, TOP]])
        with k.use("concrete"):
            for s in (-1, 1):
                q = [[s * w / 2, 0, 0], [s * w / 2, 7, 0], [s * w / 2, 0.8, TOP], [s * w / 2, 0.4, TOP]]
                k.face(q if s > 0 else q[::-1])
        return
    side = [(0, -0.6), (7.6, -0.6), (7.2, 10.6), (6.0, 15.5), (4.4, 21.0), (2.4, 27.0), (0.9, TOP), (0.4, TOP)]
    with k.use("concrete"):
        for s in (-1, 1):
            q = [[s * w / 2, y, z] for y, z in side]
            k.face(q if s > 0 else q[::-1])
    lean = lambda z: 0.4 * z / TOP
    with k.use("panel"):
        k.face([[-w / 2, 0.4, TOP], [w / 2, 0.4, TOP], [w / 2, 1.4, TOP], [-w / 2, 1.4, TOP]])
        # frame of the front: two posts, head, sill
        for x0, x1, z0, z1 in ((-w / 2, -w / 2 + 0.55, 0, TOP), (w / 2 - 0.55, w / 2, 0, TOP), (-w / 2 + 0.55, w / 2 - 0.55, TOP - 0.6, TOP), (-w / 2 + 0.55, w / 2 - 0.55, 2.7, 3.5)):
            k.face([[x0, lean(z0), z0], [x1, lean(z0), z0], [x1, lean(z1), z1], [x0, lean(z1), z1]])
        a, b, z0, z1 = -w / 2 + 0.55, w / 2 - 0.55, 3.5, TOP - 0.6
        if k.lod == 0:
            d = 0.55
            k.face([[a, lean(z0), z0], [a, lean(z0) + d, z0], [a, lean(z1) + d, z1], [a, lean(z1), z1]]); k.face([[b, lean(z0) + d, z0], [b, lean(z0), z0], [b, lean(z1), z1], [b, lean(z1) + d, z1]])
            k.face([[a, lean(z0), z0], [b, lean(z0), z0], [b, lean(z0) + d, z0], [a, lean(z0) + d, z0]])
    with k.use("holes"):
        d = 0.55 if k.lod == 0 else 0.0
        k.face([[a, lean(z0) + d, z0], [b, lean(z0) + d, z0], [b, lean(z1) + d, z1], [a, lean(z1) + d, z1]])
    uv = [[0, 0], [6.44, 0], [6.44, 28.52], [0, 28.52]]
    with k.use("grid"):
        d = -0.03                                                   # flush with the frame: in a recess its corners, which carry the baked light, would be dark
        k.face([[a, lean(z0) + d, z0], [b, lean(z0) + d, z0], [b, lean(z1) + d, z1], [a, lean(z1) + d, z1]], uv=uv)
    with k.use("dark"):                                             # doors at the foot
        k.face([[a, 0.02, 0], [b, 0.02, 0], [b, 0.05, 2.7], [a, 0.05, 2.7]])


def fin(k):
    """Two upright plates over each tower that carry the edge of the roof."""
    with k.use("panel"):
        for x in (-3.3, 3.3):
            y = lambda d: d - 7.0
            q = [(y(7.4), 36.6), (y(5.0), TUBE), (y(1.4), EDGE - 1.2), (y(8.0), EDGE - 1.6), (y(8.0), 40.0)]
            if k.lod == 2:
                return
            for s in (-1, 1):
                p = [[x + s * 0.22, a, z] for a, z in q]
                k.face(p[::-1] if s > 0 else p)
            for (a, z), (b, h) in zip(q[:3], q[1:3]):
                k.face([[x - 0.22, a, z], [x + 0.22, a, z], [x + 0.22, b, h], [x - 0.22, b, h]])


def flight(k):
    """Broad stairs between two towers from the square up to the concourse, with rails, and the white tubes over them. Same frame as the towers."""
    w, n, run = 12.6, 45, 0.345
    rise = DECK / n
    y0 = 6.6 - n * run
    if k.lod < 2:
        with k.at(0, y0, 0):
            with k.use("step"):
                if k.lod == 0:
                    v, f = [], []
                    for i in range(n):
                        for y, z in ((i * run, i * rise), (i * run, (i + 1) * rise), ((i + 1) * run, (i + 1) * rise)):
                            v += [[-w / 2, y, z], [w / 2, y, z]]
                        j = 6 * i
                        f += [[j, j + 1, j + 3], [j, j + 3, j + 2], [j + 2, j + 3, j + 5], [j + 2, j + 5, j + 4]]
                    k.mesh(v, f)
                else:
                    k.face([[-w / 2, 0, 0], [w / 2, 0, 0], [w / 2, n * run, DECK], [-w / 2, n * run, DECK]])
            with k.use("concrete"):
                for s in (-1, 1):
                    q = [[s * w / 2, 0, -0.6], [s * w / 2, n * run, -0.6], [s * w / 2, n * run, DECK + 0.02], [s * w / 2, 0, 0.02]]
                    k.face(q if s > 0 else q[::-1])
            if k.lod == 0:
                with k.use("rail"):
                    for x in (-w / 2 + 0.15, -w / 4, 0, w / 4, w / 2 - 0.15):
                        k.tube([(x, 0.3, 1.0), (x, n * run, DECK + 0.95)], 0.045, 4, caps=False)
                        for i in range(5):
                            t = (i + 0.1) / 4.4
                            k.box(0.06, 0.06, 1.0, x, 0.3 + (n * run - 0.3) * t, DECK * t, top=False)
        with k.use("floor"):
            k.face([[-w / 2, 6.6, DECK], [w / 2, 6.6, DECK], [w / 2, 9.0, DECK], [-w / 2, 9.0, DECK]])


def canopy(k):
    with k.use("white"):
        if k.lod < 2:
            for z, y in ((10.5, 5.6), (11.4, 6.6)):
                k.tube([(-7.7, y, z), (7.7, y, z)], 0.24, 6)


def entrance(k):
    """Level entrances: dark glass at the foot of the concourse with a sign above."""
    with k.use("dark"):
        k.face([[-7.8, 6.5, 0], [7.8, 6.5, 0], [7.8, 6.5, 4.6], [-7.8, 6.5, 4.6]])
    with k.use("panel"):
        if k.lod < 2:
            k.box(15.6, 0.5, 1.5, 0, 6.3, 4.6, bottom=True)


def bowl(k, ring):
    """Three tiers, walkways, boxes, back wall."""
    n = len(ring[0])
    inner = g12.superellipse(63.0, 44.5, n, 3.4, math.degrees(math.atan2(-44.5, OLD * 0.42)))
    outer = ring[0] - ring[2] * 13.5
    at = lambda t: inner + (outer - inner) * t
    def slope(t0, z0, t1, z1, mat):
        with k.use(mat):
            g12.skin(k, [g12.at_height(at(t0), z0), g12.at_height(at(t1), z1)], flip=True)
    t = ((0.03, 1.1, 0.36, 10.6), (0.41, 14.2, 0.66, 23.4), (0.66, 27.0, 0.965, 40.0))
    for i, (a, za, b, zb) in enumerate(t):
        slope(a, za, b, zb, "seats")
    slope(0.0, 0.05, 0.0301, 0.05, "floor"); slope(0.03, 0.05, 0.0302, 1.1, "white"); slope(0.36, 10.6, 0.41, 10.6, "floor"); slope(0.41, 10.6, 0.4101, 14.2, "dark")
    slope(0.66, 23.4, 0.6601, 27.0, "dark"); slope(0.965, 40.0, 0.9651, 41.2, "white")
    with k.use("concrete"):                                         # back of the upper tier, seen through the gap under the roof
        g12.skin(k, [g12.at_height(at(0.86), 24.0), g12.at_height(at(0.97), 41.2)])
    if k.lod == 2:
        return
    step = 2 if k.lod == 0 else 1
    with k.use("aisle"):
        for a, za, b, zb in t:
            p, q = at(a), at(b)
            for i in range(0, n, step):
                d = q[i] - p[i]
                L = np.hypot(*d)
                s = np.array([-d[1], d[0]]) / L * 0.62
                lift = 0.05
                far = math.hypot(L, zb - za)
                k.face([[*(p[i] - s), za + lift], [*(q[i] - s), zb + lift], [*(q[i] + s), zb + lift], [*(p[i] + s), za + lift]], uv=[[0, 0], [0, far], [1.2, far], [1.2, 0]])
    if k.lod == 0:                                                  # mouths of the passages in the middle tier
        with k.use("white"):
            for i in range(1, n, 4):
                p, q = at(0.5)[i], at(0.6)[i]
                d = (q - p) / np.hypot(*(q - p))
                with k.at(*p, 16.4, yaw=math.degrees(math.atan2(d[1], d[0])) - 90):
                    for s in (-1, 1):
                        k.box(0.3, 5.6, 4.0, s * 1.5, 2.8, 0)
                    k.box(3.3, 5.6, 0.3, 0, 2.8, 3.7, bottom=True)
                    with k.use("dark"):
                        k.face([[-1.4, 1.0, 1.0], [1.4, 1.0, 1.0], [1.4, 1.0, 3.7], [-1.4, 1.0, 3.7]])


def pitch(k, half=(63.0, 44.5), e=3.4, middle=(-2.2, -2.0)):
    """Grass with mown stripes and white lines (105 x 68 m along x), goals. half, e: super-ellipse of the grass; middle: centre of the pitch, here from the map."""
    if k.lod < 2:
        with k.use("grass"):
            k.flat(g12.superellipse(*half, 48, e), 0.04)
    with k.at(*middle, 0):
        with k.use("grass"):
            v = [(-57, -37.5), (57, -37.5), (57, 37.5), (-57, 37.5)]
            k.face([[x, y, 0.06] for x, y in v], uv=[[y, x] for x, y in v])
        if k.lod == 2:
            return
        w = 0.14 if k.lod == 0 else 0.45
        with k.use("line"), k.nocollide():
            def bar(x0, y0, x1, y1):
                k.flat(g12.rect_ring(x0 - w / 2, x1 + w / 2, y0 - w / 2, y1 + w / 2), 0.075)
            for s in (-1, 1):
                bar(-52.5, s * 34, 52.5, s * 34); bar(s * 52.5, -34, s * 52.5, 34)
                for d, h in ((16.5, 20.15), (5.5, 9.15)):
                    x = s * (52.5 - d)
                    bar(x, -h, x, h)
                    for q in (-1, 1):
                        bar(min(x, s * 52.5), q * h, max(x, s * 52.5), q * h)
            bar(0, -34, 0, 34)
            m = k.seg(40, 12)
            t = np.linspace(0, 2 * math.pi, m, endpoint=False)
            k.flat(Polygon([(9.22 * math.cos(a), 9.22 * math.sin(a)) for a in t], [[(9.08 * math.cos(a), 9.08 * math.sin(a)) for a in t]]) if k.lod == 0 else Polygon([(9.4 * math.cos(a), 9.4 * math.sin(a)) for a in t], [[(8.95 * math.cos(a), 8.95 * math.sin(a)) for a in t]]), 0.075)
        if k.lod == 0:
            with k.use("white"):
                for s in (-1, 1):
                    k.tube([(s * 52.5, -3.66, 0), (s * 52.5, -3.66, 2.44), (s * 52.5, 3.66, 2.44), (s * 52.5, 3.66, 0)], 0.06, 5)
                    for q in (-1, 1):
                        k.tube([(s * 52.5, q * 3.66, 2.44), (s * 54.6, q * 3.66, 0.05)], 0.04, 4)


def roof(k, ring):
    out, inn, nrm, per = ring
    n = len(out)
    at = lambda t: out + (inn - out) * t
    prof = [(0.018, 47.85), (0.3, 49.9), (0.55, 50.7), (0.74, 50.55)]
    glass = [(0.74, 50.55), (0.87, 50.0), (1.0, 49.0)]
    if k.lod == 2:
        prof, glass = [prof[0], prof[2], prof[3]], [glass[0], glass[2]]
    up = lambda p: [g12.at_height(at(t), z) for t, z in p]
    def turned(rows):                                               # seams run from the edge to the middle
        g = np.stack(rows)
        du = np.concatenate([[0], np.cumsum(np.full(n, 2 * math.pi * 143 / n))])
        dv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=2).mean(1))])
        return np.stack([np.broadcast_to(du, (len(rows), n + 1)), np.broadcast_to(dv[:, None], (len(rows), n + 1))], -1)
    with k.use("roof"):
        g12.skin(k, up(prof), uv=turned(up(prof)))
    with k.use("clear"):
        g12.skin(k, up(glass), uv=turned(up(glass))); g12.skin(k, [r - [0, 0, 0.25] for r in up(glass)], flip=True, uv=turned(up(glass)))
    with k.use("rim"):
        d = lambda q: out - nrm * q
        g12.skin(k, [g12.at_height(d(0.5), 46.5), g12.at_height(d(0.0), 46.9), g12.at_height(d(0.0), 47.5), g12.at_height(at(0.018), 47.85)])
    with k.use("eaves"):
        g12.skin(k, [g12.at_height(d(9.0), 44.6), g12.at_height(d(0.5), 46.5)])
    with k.use("under"):
        g12.skin(k, [g12.at_height(d(9.0), 44.6), *[r - [0, 0, 1.0] for r in up(prof[1:])]], flip=True)
    if k.lod == 2:
        return
    with k.use("white"):                                            # ribs on the roof
        rows = [np.asarray(r) for r in up([*prof, *glass[1:]])]
        for i in range(0, n, per):
            line = [r[i] + [0, 0, 0.12] for r in rows]
            for a, b in zip(line[:-1], line[1:]):
                k.beam(a, b, 0.55, 0.3, caps=False)
        b = up([(1.0, 49.0)])[0]
        g12.skin(k, [b - [0, 0, 0.9], b + [0, 0, 0.25]], flip=True)
    with k.use("truss"):                                            # girders under the roof
        low = {0.06: 41.8, 0.3: 43.6, 0.55: 44.6, 0.8: 44.6, 1.0: 45.6}
        ts = sorted(low)
        z = lambda t: float(np.interp(t, [p[0] for p in (*prof, *glass[1:])], [p[1] for p in (*prof, *glass[1:])])) - 1.0
        for i in range(0, n, max(1, per // 2) if k.lod == 0 else per):
            for a, b in zip(ts[:-1], ts[1:]):
                p, q = at(a)[i], at(b)[i]
                s8.sheet(k, [[*p, low[a]], [*q, low[b]], [*q, z(b)], [*p, z(a)]])
        for t in (1.0, 0.76, 0.5, 0.25):
            za = float(np.interp(t, ts, [low[q] for q in ts]))
            for f in (False, True):
                g12.skin(k, [g12.at_height(at(t), za), g12.at_height(at(t), z(t))], flip=f)
    with k.use("lamp"):
        for i in range(0, n, 2 if k.lod == 0 else 1):
            p, q = at(0.97)[i], at(0.9)[i]
            d = (p - q) / np.hypot(*(p - q))
            with k.at(*p, 45.0, yaw=math.degrees(math.atan2(d[1], d[0])) + 90):
                k.box(3.4, 0.5, 0.9, bottom=True)
    for s in (-1, 1):                                               # screens
        for x in (-34, 34):
            with k.at(x, s * 57, 37.0, yaw=0 if s > 0 else 180):
                with k.use("under"):
                    k.box(15, 1.0, 8.5, bottom=True)
                with k.use("board"):
                    k.face([[-7.2, -0.55, 0.3], [7.2, -0.55, 0.3], [7.2, -0.55, 8.2], [-7.2, -0.55, 8.2]])


def old_tower(k):
    """The stone tower of 1953: a broad lower block with a high arch and steps, a narrower upper one."""
    x0, x1, y0, y1 = 1.2, 17.8, -144.2, -113.2
    c = (x0 + x1) / 2
    w = x1 - x0
    with k.use("stone"):
        g12.shell(k, x0, x1, y0, y1, -0.8, 17.0, front=[arched(w / 2, 1.0, 5.2, 11.0, "open", 10)], left=[rect(7 + 6 * i, 8.0, 1.0, 2.2) for i in range(4)], right=[rect(7 + 6 * i, 8.0, 1.0, 2.2) for i in range(4)], depth=1.6, glass="dark")
        g12.shell(k, x0 + 0.5, x1 - 0.5, y0 + 1.0, y1, 17.0, 26.5, skip="b")
        k.face([[x1 - 0.5, y1, 17.0], [x0 + 0.5, y1, 17.0], [x0 + 0.5, y1, 26.5], [x1 - 0.5, y1, 26.5]])
    with k.use("trim"):
        k.flat(g12.rect_ring(x0, x1, y0, y1), 17.0); k.flat(g12.rect_ring(x0 + 0.5, x1 - 0.5, y0 + 1.0, y1), 26.4)
        k.cornice(g12.rect_ring(x0, x1, y0, y1), 0.35, 0.6, 16.6, closed=True, kind="simple"); k.cornice(g12.rect_ring(x0 + 0.5, x1 - 0.5, y0 + 1.0, y1), 0.45, 0.9, 25.9, closed=True, kind="simple")
        if k.lod < 2:
            with k.at(c, y0, 0):
                g12.arc_sweep(k, [(3.2, 0), (3.2, -0.2), (2.6, -0.2), (2.6, 0)], 9.4, n=14)
                s8.block(k, -3.2, -2.6, 1.0, 9.4, 0.2); s8.block(k, 2.6, 3.2, 1.0, 9.4, 0.2)
                k.box(5.2, 1.6, 0.8, 0, 1.0, 6.2, bottom=True)
                for s in (-1, 1):
                    k.lathe([(0.42, 0), (0.42, 0.3), (0.34, 0.4), (0.3, 4.8), (0.42, 5.2)], 12, s * 1.5, 0.9, 1.0)
    with k.use("door"):
        k.face([[c - 2.6, y0 + 1.6, 1.0], [c + 2.6, y0 + 1.6, 1.0], [c + 2.6, y0 + 1.6, 6.2], [c - 2.6, y0 + 1.6, 6.2]])
    with k.use("dark"):
        k.face([[c - 2.6, y0 + 1.6, 6.2], [c + 2.6, y0 + 1.6, 6.2], [c + 2.6, y0 + 1.6, 12.2], [c - 2.6, y0 + 1.6, 12.2]])
    with k.use("trim"), k.at(c, y0, 0):
        k.flat([(-2.6, 0), (2.6, 0), (2.6, 1.7), (-2.6, 1.7)], 1.0)
        for i in range(6 if k.lod < 2 else 0):                      # steps of 1/6 m around the landing
            k.box(9.0 + 0.7 * i, 2.0 + 0.36 * i, 1 / 6, 0, -1.0 - 0.18 * i, 1.0 - (i + 1) / 6)


def build(k):
    materials(k)
    ring = rings(k)
    out, inn, nrm, per = ring
    line = Ring(k)
    d = lambda q: out - nrm * q
    rows = [g12.at_height(d(q), z) for z, q in (SKIN if k.lod < 2 else (SKIN[0], SKIN[3], SKIN[-1]))]
    with k.use("mesh"):
        g12.skin(k, rows)
    with k.use("concrete"):                                         # inner face of the skin and what is behind it, seen from below and through the gap
        g12.skin(k, [r - np.column_stack([nrm * 0.4, np.zeros(len(nrm))]) for r in rows], flip=True)
    if k.lod < 2:
        with k.use("lamp"):                                         # line of light under the edge of the roof
            g12.skin(k, [g12.at_height(d(0.75), 46.38), g12.at_height(d(0.45), 46.44)])
        with k.use("white"):
            p = g12.at_height(d(4.4), TUBE + 0.3)
            for a, b in zip(p, np.roll(p, -1, 0)):
                k.tube([a, b], 0.42, 8, caps=False)
            if k.lod == 0:
                for (z, q) in SKIN[1:-1]:
                    p = g12.at_height(d(q - 0.3), z)[::2]
                    for a, b in zip(p, np.roll(p, -1, 0)):
                        k.beam(a, b, 0.16, 0.24, caps=False)
    with k.use("concrete"):                                         # wall under the concourse, its floor and back wall
        g12.skin(k, [g12.at_height(d(13.6), -0.8), g12.at_height(d(13.6), DECK)])
        g12.skin(k, [g12.at_height(d(27.0), 12.0), g12.at_height(d(14.2), 10.7)])
    with k.use("floor"):
        g12.level_ring(k, d(13.6), d(27.0), DECK)
    with k.use("dark"):
        g12.skin(k, [g12.at_height(d(27.0), DECK), g12.at_height(d(27.0), 12.0)])
    level = (1, 2, 3, 37, 38, 39, 0, 10, 30)
    for i in range(SECTORS):
        if 1 <= i < SECTORS - 1:                                    # places i + 1/2; the two beside the old tower stay empty
            with k.at(*line.at(i + 0.5, 7.0), 0, yaw=line.yaw(i + 0.5)):
                tower(k); fin(k)
        with k.at(*line.at(i, 7.0), 0, yaw=line.yaw(i)):
            if i in level:
                entrance(k)
            else:
                flight(k)
            canopy(k)
    bowl(k, ring)
    pitch(k)
    roof(k, ring)
    old_tower(k)
    for i in range(0, SECTORS, 2):
        p = line.at(i, -6.0)
        k.flood(*p, 0.8, 160)
    for a in range(0, 360, 45):
        k.lamp(70 * math.cos(math.radians(a)), 48 * math.sin(math.radians(a)), 43.0, 900)


def polygon(d, n=60):
    p = g12.superellipse(A, B, n, EXP)
    return [tuple(q) for q in p - g12.ring_normals(p) * d]


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        edge = shapely.geometry.polygon.orient(Polygon(polygon(-11.0))).exterior.coords[:-1]
        s8.export("puskas_arena", build, smallest=0.4, e=E, n=N, front=FRONT, ground=g12.ground("puskas_arena"), replaces=["r8766354", "r10981440", "w629944829"],
                  cut=[polygon(13.9)], pads=[(edge, 0.0)] + Ground(E, N, FRONT, g12.ground("puskas_arena")).apron(edge, 0.0, 15, step=18, closed=True, least=0.35), rays=(56, 32, 24),
                  info={"name": "Puskás Aréna", "name_en": "Puskas Arena", "year": 2019, "architect": "György Skardelli"})
