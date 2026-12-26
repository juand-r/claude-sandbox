"""Playgrounds and things for sport, as they stand in the parks and housing estates of Budapest.      python props/play.py [names]

Round posts of robinia wood or zinc-coated steel, coloured boards, red and blue ropes. Children look and slide towards -y.
"""
import functools
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import export  # noqa: E402

RAYS = (64, 48, 32)


def paints(k):
    """The same palette for all, so that one playground looks like one delivery."""
    k.material("wood", "#8a6e52", rough=0.86, pattern="planks", size=(2.4, 0.11), line=0.006, vary=0.14)
    k.material("post", "#6f543c", rough=0.80, vary=0.20)
    k.material("steel", "#9b9fa1", rough=0.42, metal=0.7, vary=0.06)
    k.material("red", "#9c4239", rough=0.5, vary=0.06)
    k.material("yellow", "#c69f45", rough=0.5, vary=0.06)
    k.material("blue", "#44688a", rough=0.5, vary=0.06)
    k.material("green", "#5b7a4c", rough=0.5, vary=0.06)
    k.material("rope", "#7c3a35", rough=0.9)
    k.material("black", "#26272a", rough=0.75)
    k.material("shine", "#b9bdbf", rough=0.20, metal=0.9, vary=0.03)


def keep_thin(k):
    """Ropes and bars are all there is of these things: the kit would leave them out at level 1, and they would come back at level 2."""
    if k.lod == 1:
        k.min = 0.015


def rod(k, a, b, r, n=8):
    k.tube([a, b], r, n)


def board(k, w, d, h, x, y, z):
    k.box(w, d, h, x, y, z, bottom=True)


def swing(k):
    paints(k)
    keep_thin(k)
    top = 2.30
    if k.lod == 2:
        with k.use("post"):
            k.box(3.7, 0.11, 0.11, 0, 0, top - 0.05, bottom=True)
            for x in (-1.75, 1.75):
                for s in (-1, 1):
                    k.beam((x, s * 0.85, 0), (x, 0, top), 0.10)
        with k.use("black"):
            for x in (-0.75, 0.75):
                k.box(0.44, 0.18, 0.05, x, 0, 0.45)
        return
    with k.use("post"):
        k.tube([(-1.92, 0, top), (1.92, 0, top)], 0.062, 10)
        for x in (-1.75, 1.75):
            for s in (-1, 1):
                k.tube([(x + (0.08 if x > 0 else -0.08), s * 0.92, -0.05), (x, s * 0.03, top + 0.02)], (0.062, 0.052), 9)
            k.tube([(x + (0.05 if x > 0 else -0.05), -0.60, 0.72), (x + (0.05 if x > 0 else -0.05), 0.60, 0.72)], 0.038, 7)
    with k.nocollide():
        for x, baby in ((-0.80, False), (0.80, True)):
            with k.use("steel"):
                for s in (-1, 1):
                    k.box(0.03, 0.05, 0.12, x + s * 0.22, 0, top - 0.17, bottom=True)
                    k.tube([(x + s * 0.22, 0, top - 0.15), (x + s * 0.215, 0.03, 0.72 if baby else 0.50)], 0.0065 if k.lod == 0 else 0.011, 4 if k.lod == 0 else 3, caps=False)
            with k.use("black"):
                if baby:                                           # seat with a bar for small children
                    k.box(0.42, 0.28, 0.03, x, 0.03, 0.50, bottom=True)
                    for y in (-0.11, 0.17):
                        k.tube([(x - 0.215, y, 0.72), (x + 0.215, y, 0.72)], 0.016, 6)
                    for s in (-1, 1):
                        k.tube([(x + s * 0.215, -0.11, 0.72), (x + s * 0.215, 0.17, 0.72)], 0.016, 6)
                        for y in (-0.11, 0.17):
                            k.box(0.03, 0.02, 0.22, x + s * 0.19, y, 0.51)
                    k.box(0.05, 0.02, 0.22, x, -0.11, 0.51)
                else:
                    k.sweep([(-0.02, 0), (0.0, 0.012), (0, 0.034), (-0.02, 0.045)], [(x - 0.23, -0.06), (x + 0.23, -0.06), (x + 0.23, 0.12), (x - 0.23, 0.12)], True, 0.465)
                    k.flat([(x - 0.21, -0.04), (x + 0.21, -0.04), (x + 0.21, 0.10), (x - 0.21, 0.10)], 0.510)


HORSE = [(-0.44, 0.60), (-0.50, 0.68), (-0.47, 0.76), (-0.36, 0.84), (-0.31, 0.94), (-0.26, 0.86), (-0.17, 0.80), (-0.09, 0.66), (0.02, 0.585), (0.16, 0.60), (0.27, 0.64), (0.35, 0.62), (0.42, 0.50), (0.44, 0.34), (0.38, 0.36), (0.33, 0.46),
         (0.29, 0.34), (0.20, 0.26), (0.05, 0.30), (-0.10, 0.27), (-0.22, 0.31), (-0.27, 0.44), (-0.31, 0.56), (-0.37, 0.61)]


def springy(k):
    paints(k)
    if k.lod == 2:
        with k.use("red"), k.at(0, 0, 0.06, yaw=90):
            k.plate([HORSE[i] for i in (0, 1, 4, 7, 11, 13, 17, 20, 22)], 0.05, -0.025)
        with k.use("black"):
            k.box(0.16, 0.16, 0.36)
        return
    with k.use("black"):
        k.cylinder(0.17, 0.02, n=12)
        if k.lod == 0:                                             # the coil
            t = np.linspace(0, 1, 34)
            a = t * 2 * math.pi * 4
            k.tube(np.column_stack([0.088 * np.cos(a), 0.088 * np.sin(a), 0.03 + 0.30 * t]), 0.013, 4)
        else:
            k.cylinder(0.095, 0.32, z=0.02, n=7)
        k.box(0.17, 0.26, 0.02, 0, 0, 0.33, bottom=True)
    with k.at(0, 0, 0.06, yaw=90):                                 # the nose looks to -y
        with k.use("red"):
            k.plate(HORSE, 0.022, -0.105)
            k.plate(HORSE, 0.022, 0.083)
        with k.use("yellow"), k.nocollide():
            if k.lod == 0:
                mane = [(-0.33, 0.93), (-0.25, 0.93), (-0.12, 0.82), (-0.05, 0.68), (-0.12, 0.66), (-0.19, 0.77), (-0.27, 0.84)]
                for y in (-0.112, 0.105):
                    k.plate(mane, 0.007, y)
                k.plate([(0.40, 0.53), (0.52, 0.50), (0.53, 0.33), (0.46, 0.25), (0.43, 0.40)], 0.02, -0.01)
        with k.use("black"), k.nocollide():
            if k.lod == 0:
                for y in (-0.109, 0.107):
                    k.box(0.030, 0.003, 0.030, -0.385, y, 0.735, bottom=True)
        with k.use("yellow"):
            k.box(0.32, 0.23, 0.025, 0.10, 0, 0.590, bottom=True)
            k.box(0.03, 0.23, 0.16, 0.27, 0, 0.60, bottom=True)
    with k.use("steel"), k.nocollide():
        k.tube([(-0.24, -0.20, 0.77), (0.24, -0.20, 0.77)], 0.014, 7)
        k.tube([(-0.26, -0.08, 0.42), (0.26, -0.08, 0.42)], 0.015, 7)
    if k.lod == 0:
        with k.use("black"), k.nocollide():
            for s in (-1, 1):
                k.tube([(s * 0.15, -0.20, 0.77), (s * 0.245, -0.20, 0.77)], 0.019, 7)
                k.tube([(s * 0.15, -0.08, 0.42), (s * 0.265, -0.08, 0.42)], 0.021, 7)


def chute(k, y0, z0, y1, w=0.50, x=0, mat="shine", side="steel"):
    """Slide from (y0, z0) down to the end at y1: steel sheet between two cheeks. -> the line of the upper edge of a cheek."""
    L = y0 - y1
    line = [(y0 + 0.45, z0), (y0, z0), (y0 - 0.12, z0 - 0.05), (y1 + 0.75, 0.40), (y1 + 0.50, 0.29), (y1, 0.24)]
    if k.lod:
        line = [line[1], line[3], line[5]]
    P = np.array(line)
    d = np.gradient(P, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]
    n *= np.sign(n[:, 1:2])
    with k.use(mat):
        m = len(P)
        V = np.array([(x + s * w / 2, y, z) for y, z in P for s in (-1, 1)])
        I = np.arange(m - 1) * 2
        f = np.concatenate([np.column_stack([I + 1, I, I + 2]), np.column_stack([I + 1, I + 2, I + 3])])
        k.mesh(V, f)
        k.mesh(V - (0, 0, 0.012), f[:, ::-1])
    with k.use(side):
        for s in (-1, 1):
            up, lo = P + n * 0.16, P - n * 0.05
            o = [(x + s * (w / 2), up), (x + s * (w / 2 + 0.035), up), (x + s * (w / 2 + 0.035), lo), (x + s * (w / 2), lo)]
            for (xa, A), (xb, B) in zip(o, o[1:] + o[:1]):
                for i in range(m - 1):
                    q = [(xa, *A[i]), (xb, *B[i]), (xb, *B[i + 1]), (xa, *A[i + 1])]
                    k.face(q[::-s])
            for i, flip in ((0, 1), (m - 1, -1)):
                q = [(xa, *A[i]) for xa, A in o]
                k.face(q[::flip * s])
    return P + n * 0.16


def slide(k):
    paints(k)
    y0, h = 0.95, 1.80
    if k.lod == 2:
        with k.use("shine"):
            k.beam((0, y0, h), (0, -1.55, 0.3), 0.55, 0.12)
        with k.use("steel"):
            k.beam((0, 1.75, 0), (0, y0 + 0.2, h), 0.5, 0.06)
            k.box(0.55, 0.5, 0.05, 0, y0 + 0.2, h)
            k.box(0.5, 0.05, 0.8, 0, y0 + 0.1, h)
            k.box(0.45, 0.06, h, 0, y0, 0)
        return
    chute(k, y0, h, -1.65)
    with k.use("green"):
        board(k, 0.62, 0.50, 0.04, 0, y0 + 0.24, h - 0.04)
    with k.use("steel"):
        for s in (-1, 1):
            k.tube([(s * 0.30, y0, -0.05), (s * 0.30, y0, h - 0.04)], 0.024, 8)
            k.tube([(s * 0.25, -1.25, -0.05), (s * 0.25, -1.25, 0.24)], 0.022, 7)
            k.tube([(s * 0.29, 1.80, -0.05), (s * 0.29, y0 + 0.50, h - 0.02), (s * 0.29, y0 + 0.46, h + 0.62), (s * 0.29, y0 + 0.36, h + 0.72), (s * 0.29, y0 + 0.02, h + 0.72), (s * 0.29, y0 - 0.06, h + 0.62), (s * 0.29, y0 - 0.10, h + 0.05)], 0.021, 8)
        for i in range(7):                                         # rungs
            t = (i + 0.7) / 7.4
            k.tube([(-0.29, 1.80 - 0.35 * t, h * t), (0.29, 1.80 - 0.35 * t, h * t)], 0.017, 6, caps=False)
        k.tube([(-0.29, y0 - 0.06, h + 0.62), (0.29, y0 - 0.06, h + 0.62)], 0.019, 7, caps=False)
    with k.use("red"):
        for s in (-1, 1):
            board(k, 0.022, 0.40, 0.42, s * 0.315, y0 + 0.24, h + 0.16)


def tower_posts(k, x, y, w, d, h):
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.tube([(x + sx * w / 2, y + sy * d / 2, -0.05), (x + sx * w / 2, y + sy * d / 2, h)], 0.058, 9)


def pitched(k, x, y, w, d, z, h, mat):
    """Tent roof of boards over a tower."""
    with k.use(mat), k.at(x, y, 0):
        a, o, t = w / 2, 0.14, np.array([0, 0, 0.035])
        k.gable_roof(w, d, h, z, o, ends=False)
        for s in (-1, 1):
            k.box(0.07, d + 0.16, 0.09, s * (a - 0.02), 0, z - 0.13, bottom=True)
        for s in (-1, 1):                                          # underside and the edges of the boards
            e0, e1, r1, r0 = (np.array(q) for q in ((s * (a + o), -d / 2 - o, z - o * h / a), (s * (a + o), d / 2 + o, z - o * h / a), (0, d / 2 + o, z + h), (0, -d / 2 - o, z + h)))
            for q in ([e0 - t, e1 - t, r1 - t, r0 - t], [e1, e0, e0 - t, e1 - t][::-1], [e0, r0, r0 - t, e0 - t][::-1], [r1, e1, e1 - t, r1 - t][::-1]):
                k.face(q[::-s])


def climber(k):
    """Two towers of round posts, joined by a swaying bridge: slide to the front, climbing net on the left, climbing wall and ladder behind."""
    paints(k)
    k.material("ochre", "#b0803c", rough=0.55, vary=0.08)
    k.material("net", "#7c3a35", rough=0.9, pattern="lattice", size=(0.22, 0.22), line=0.018)
    A, B, w, za, zb = (1.55, 0.35), (-1.65, 0.35), 1.15, 1.50, 1.20         # middle of the towers, their width, height of the floors
    if k.lod == 2:
        with k.use("ochre"):
            for (x, y), h, z in ((A, 2.75, za), (B, 2.4, zb)):
                for sx in (-1, 1):
                    k.box(0.11, w, h, x + sx * w / 2, y, 0)
        with k.use("wood"):
            k.box(4.3, 1.1, 0.10, 0, 0.35, 1.25, bottom=True)
        with k.use("red"):
            k.box(1.2, 1.2, 0.55, A[0], A[1], za + 0.08)
        with k.use("yellow"):
            k.box(1.2, 1.2, 0.5, B[0], B[1], zb + 0.08)
        with k.use("red"):
            k.beam((A[0], -0.25, za), (A[0], -2.0, 0.25), 0.55, 0.14)
        for (x, y), z, m in ((A, 2.70, "red"), (B, 2.35, "blue")):
            with k.use(m), k.at(x, y, 0):
                k.pyramid([(-0.75, -0.75), (0.75, -0.75), (0.75, 0.75), (-0.75, 0.75)], 0.85, z)
        return
    with k.use("ochre"):
        tower_posts(k, *A, w, w, 2.73)
        tower_posts(k, *B, w, w, 2.37)
        for x in (A[0], B[0]):
            for s in (-1, 1):
                k.tube([(x - w / 2, 0.35 + s * w / 2, 0.30), (x + w / 2, 0.35 + s * w / 2, 0.30)] if k.lod == 0 else [(x - 0.1, 0.35, 0.3), (x + 0.1, 0.35, 0.3)], 0.03, 6, caps=False)
    with k.use("wood"):
        board(k, w + 0.06, w + 0.06, 0.09, *A, za - 0.09)
        board(k, w + 0.06, w + 0.06, 0.09, *B, zb - 0.09)
    pitched(k, *A, w, w, 2.86, 0.88, "red")
    pitched(k, *B, w, w, 2.50, 0.80, "blue")
    # boards round the platforms
    with k.use("red"):
        board(k, 0.030, 0.96, 0.66, A[0] + w / 2 + 0.03, A[1], za + 0.08)
        for s in (-1, 1):
            board(k, 0.16, 0.030, 0.66, A[0] + s * 0.42, A[1] - w / 2, za + 0.08)
        board(k, 0.96, 0.030, 0.30, A[0], A[1] - w / 2, za + 0.92)
    with k.use("yellow"):
        from kit import round_
        from shapely.geometry import box as B2
        sheet = B2(-0.48, 0, 0.48, 0.70)
        hole = round_(0, 0.38, 0.17, n=12 if k.lod == 0 else 6)[0]
        with k.at(B[0], B[1] - w / 2 - 0.03, zb + 0.08):
            k.plate(sheet.difference(hole), 0.03)
        with k.at(B[0], B[1] + w / 2, zb + 0.08):
            k.plate(sheet.difference(hole), 0.03)
    chute(k, A[1] - w / 2, za, -2.45, 0.52, A[0], "red", "red")
    with k.use("steel"):
        for s in (-1, 1):
            k.tube([(A[0] + s * 0.26, -2.05, -0.05), (A[0] + s * 0.26, -2.05, 0.22)], 0.022, 6)
            k.tube([(A[0] + s * 0.44, A[1] + w / 2 + 0.05, za + 0.05), (A[0] + s * 0.44, A[1] + w / 2 + 0.06, za + 0.85)], 0.017, 6)
    # bridge of planks on ropes
    x0, x1 = B[0] + w / 2, A[0] - w / 2
    sag = lambda t: zb + (za - zb) * t - 0.16 * 4 * t * (1 - t)
    n = 11 if k.lod == 0 else 5
    with k.use("wood"):
        for i in range(n):
            t = (i + 0.5) / n
            board(k, (x1 - x0) / n * 0.82, 0.86, 0.045, x0 + (x1 - x0) * t, 0.35, sag(t) - 0.045)
    with k.use("rope"):
        for s in (-1, 1):
            y = 0.35 + s * 0.46
            for dz, r in ((0.0, 0.012), (0.42, 0.012), (0.78, 0.018)):
                k.tube([(x0 + (x1 - x0) * t, y, sag(t) + dz) for t in np.linspace(0, 1, 7 if k.lod == 0 else 4)], r, 5, caps=False)
            if k.lod == 0:
                with k.nocollide():
                    for i in range(1, 7):
                        t = i / 7
                        k.tube([(x0 + (x1 - x0) * t, y, sag(t)), (x0 + (x1 - x0) * t, y, sag(t) + 0.78)], 0.009, 4, caps=False)
    # climbing net on the left, leaning against the tower
    xt, xb = B[0] - w / 2 - 0.05, B[0] - w / 2 - 1.05
    if k.lod == 0:
        with k.use("rope"):
            P = lambda u, v: (xb + (xt - xb) * v, 0.35 - 0.52 + 1.04 * u, 0.02 + (zb - 0.05) * v)
            for i in range(6):
                k.tube([P(i / 5, 0), P(i / 5, 1)], 0.011, 5, caps=False)
            for j in range(1, 7):
                k.tube([P(0, j / 7), P(1, j / 7)], 0.011, 5, caps=False)
    else:
        with k.use("net"):
            q = [(xb, -0.17, 0), (xb, 0.87, 0), (xt, 0.87, zb), (xt, -0.17, zb)]
            k.face(q), k.face(q[::-1])
    with k.use("post"):
        k.tube([(xb, -0.30, 0.03), (xb, 1.00, 0.03)], 0.05, 7)
        k.tube([(xt - 0.02, -0.25, zb + 0.82), (xt - 0.02, 0.95, zb + 0.82)], 0.032, 6)
    # climbing wall behind tower A, ladder behind tower B
    y2 = A[1] + w / 2 + 0.06
    with k.use("wood"):
        with k.at(A[0], y2 + 0.42, 0, pitch=15):
            k.box(0.96, 0.035, za / math.cos(math.radians(15)) + 0.02, 0, 0, 0)
    if k.lod == 0:
        g = np.random.default_rng(5)
        with k.nocollide(), k.at(A[0], y2 + 0.44, 0, pitch=15):
            for i in range(11):
                with k.use(("red", "yellow", "blue", "green")[i % 4]):
                    k.sphere(0.042, (-0.30, 0.02, 0.30)[i % 3] + g.uniform(-0.09, 0.09), 0.015, 0.18 + i * 0.115, n=6)
    y3 = B[1] + w / 2 + 0.06
    with k.use("post"):
        for s in (-1, 1):
            k.tube([(B[0] + s * 0.30, y3 + 0.42, -0.05), (B[0] + s * 0.30, y3, zb + 0.02)], 0.034, 7)
        for i in range(4):
            t = (i + 0.8) / 4.6
            k.tube([(B[0] - 0.30, y3 + 0.42 * (1 - t), zb * t), (B[0] + 0.30, y3 + 0.42 * (1 - t), zb * t)], 0.024, 6, caps=False)


def sandpit(k):
    paints(k)
    k.material("sand", "#b7a27c", rough=0.97, vary=0.12)
    a, w = 2.0, 0.32
    if k.lod == 2:
        with k.use("wood"):
            for s in (-1, 1):
                k.box(4.0, w, 0.32, 0, s * (a - w / 2))
                k.box(w, 4.0, 0.32, s * (a - w / 2), 0)
        with k.use("sand"):
            k.flat([(-1.8, -1.8), (1.8, -1.8), (1.8, 1.8), (-1.8, 1.8)], 0.16)
        return
    for yaw in (0, 90, 180, 270):
        with k.at(yaw=yaw):
            with k.use("wood"):
                k.box(4.0 - 0.18, 0.09, 0.27, 0, -a + 0.14, 0)
                k.box(4.0 - 0.60, w, 0.045, 0, -a + w / 2, 0.275, bottom=True)
            with k.use(("yellow", "green", "red", "blue")[yaw // 90]):
                k.box(0.42, 0.42, 0.05, -a + 0.20, -a + 0.20, 0.275, bottom=True)
            with k.use("post"):
                k.cylinder(0.07, 0.275, -a + 0.20, -a + 0.20, 0, 9, top=False)
    with k.use("sand"):                                            # trodden sand with a heap
        n = 11 if k.lod == 0 else 5
        t = np.linspace(-1.84, 1.84, n)
        X, Y = np.meshgrid(t, t, indexing="ij")
        Z = 0.15 + 0.035 * np.sin(3.1 * X + 1.0) * np.cos(2.7 * Y) + 0.24 * np.exp(-((X - 0.55) ** 2 + (Y + 0.4) ** 2) / 0.16) - 0.06 * np.exp(-((X + 0.5) ** 2 + (Y - 0.5) ** 2) / 0.2)
        gx, gy = np.gradient(Z, t, t)
        N = np.column_stack([-gx.ravel(), -gy.ravel(), np.ones(n * n)])
        I = np.array([i * n + j for i in range(n - 1) for j in range(n - 1)])
        k.mesh(np.column_stack([X.ravel(), Y.ravel(), Z.ravel()]), np.concatenate([np.column_stack([I, I + n, I + n + 1]), np.column_stack([I, I + n + 1, I + 1])]), n=N)
    if k.lod == 0:
        with k.nocollide():
            with k.use("red"):                                     # a forgotten bucket and a mould
                k.lathe([(0.055, 0), (0.08, 0.15), (0.075, 0.15), (0.05, 0.02), (0, 0.02)], 10, 0.95, -0.75, 0.17)
            with k.use("blue"):
                k.lathe([(0.06, 0), (0.05, 0.05), (0, 0.055)], 8, -0.35, -0.9, 0.17)


def net_pyramid(k):
    """Mast with a net of ropes over a square with cut corners, a second net inside, and the short frame on the ground."""
    paints(k)
    k.material("net", "#8d3f39", rough=0.9, pattern="lattice", size=(0.55, 0.42), line=0.024)
    keep_thin(k)
    H, R, n = 4.0, 2.5, 8
    ang = [2 * math.pi * (i + 0.5) / n for i in range(n)]
    if k.lod == 2:
        with k.use("steel"):
            k.box(0.11, 0.11, H + 0.1)
        with k.use("net"):
            for a, b in zip(ang, ang[1:] + ang[:1]):
                q = [(R * math.cos(a), R * math.sin(a), 0.1), (R * math.cos(b), R * math.sin(b), 0.1), (0, 0, H - 0.1)]
                k.face(q)
                if math.sin(a) + math.sin(b) > -0.1:
                    k.face(q[::-1])
        return
    with k.use("steel"):
        k.lathe([(0.075, -0.05), (0.075, H), (0.095, H + 0.01), (0.095, H + 0.05), (0.03, H + 0.12), (0, H + 0.12)], 12)
        for a in ang:
            k.tube([(R * math.cos(a), R * math.sin(a), -0.05), (R * 0.985 * math.cos(a), R * 0.985 * math.sin(a), 0.16)], 0.035, 6)
    ropes = lambda pts, r=0.011: k.tube(pts, r, 5 if k.lod == 0 else 4, caps=False)
    at = lambda a, t, f=1.0: (f * R * (1 - t) * 0.985 * math.cos(a), f * R * (1 - t) * 0.985 * math.sin(a), 0.16 + (H - 0.22) * t - 0.10 * math.sin(math.pi * t))
    rings = (0.0, 0.14, 0.28, 0.42, 0.56, 0.70, 0.84) if k.lod == 0 else (0.0, 0.28, 0.56, 0.80)
    with k.use("rope"):
        for a in ang:
            ropes([at(a, t) for t in np.linspace(0, 0.985, 6 if k.lod == 0 else 3)], 0.013)
        for t in rings:
            ropes([at(a, t) for a in ang + ang[:1]])
        if k.lod == 0:
            for t in (0.14, 0.28, 0.42, 0.56):                     # halfway between, and spokes to the mast
                for i, a in enumerate(ang):
                    b = ang[(i + 1) % n]
                    if i % 2 == int(t * 100) // 14 % 2:
                        p, q = np.array(at(a, t)), np.array(at(b, t))
                        ropes([(p + q) / 2, (np.array(at(a, t + 0.14)) + np.array(at(b, t + 0.14))) / 2])
    with k.use("blue"):
        for t in (0.28, 0.56) if k.lod == 0 else ():
            ropes([at(a, t, 0.5) for a in ang + ang[:1]])
            for i, a in enumerate(ang):
                if i % 2 == 0:
                    ropes([(0.07 * math.cos(a), 0.07 * math.sin(a), at(a, t)[2]), at(a, t)])


def seesaw(k):
    paints(k)
    with k.at(0, 0, 0.50, yaw=90, roll=8):                         # the beam lies along y
        with k.use("wood"):
            k.box(3.0, 0.16, 0.10, 0, 0, 0, bottom=True)
        with k.use("red"):
            for s in (-1, 1):
                k.box(0.34, 0.30, 0.03, s * 1.27, 0, 0.10, bottom=True)
        if k.lod < 2:
            with k.use("steel"):
                for s in (-1, 1):
                    k.tube([(s * 0.98, 0, 0.09), (s * 0.98, 0, 0.33)], 0.017, 6)
                    k.tube([(s * 0.98, -0.20, 0.33), (s * 0.98, 0.20, 0.33)], 0.016, 6)
    with k.use("steel"):
        if k.lod == 2:
            k.box(0.24, 0.12, 0.5)
        else:
            for s in (-1, 1):
                k.tube([(s * 0.24, 0, -0.03), (s * 0.12, 0, 0.55)], 0.032, 8)
            k.tube([(-0.17, 0, 0.55), (0.17, 0, 0.55)], 0.030, 8)
    if k.lod < 2:                                                  # half tyres that take the blow
        with k.use("black"):
            for s in (-1, 1):
                k.tube([(0, s * 1.22 - 0.22, -0.02), (0, s * 1.22 - 0.16, 0.13), (0, s * 1.22, 0.20), (0, s * 1.22 + 0.16, 0.13), (0, s * 1.22 + 0.22, -0.02)], 0.065, 7)


def carousel(k):
    paints(k)
    with k.use("green"):
        k.lathe([(0.84, 0.10), (0.90, 0.12), (0.90, 0.16), (0.88, 0.18), (0, 0.18)], 28)
        k.lathe([(0.30, 0.02), (0.84, 0.10)], 20 if k.lod < 2 else 8)
    with k.use("steel"):
        if k.lod == 2:
            k.tube([(0.70 * math.cos(a), 0.70 * math.sin(a), 0.86) for a in np.linspace(0, 2 * math.pi, 9)], 0.038, 3, caps=False)
            k.box(0.1, 0.1, 0.7, z=0.18)
            return
        k.cylinder(0.045, 0.62, z=0.18, n=10)
        k.tube([(0.70 * math.cos(a), 0.70 * math.sin(a), 0.86) for a in np.linspace(0, 2 * math.pi, 25 if k.lod == 0 else 13)], 0.019, 7, caps=False)
        for a in k.ring(4, 0, 45):
            k.tube([(0, -0.70, 0.86), (0, -0.70, 0.20)], 0.018, 7, caps=False)
            k.tube([(0, -0.70, 0.62), (0, -0.05, 0.62)], 0.016, 6, caps=False)
    with k.use("yellow"):
        k.lathe([(0.17, 0.80), (0.20, 0.815), (0.17, 0.84), (0, 0.84)], 16)
    with k.use("red"):
        for a in k.ring(4, 0, 0):                                  # seats between the bars
            k.box(0.40, 0.20, 0.03, 0, -0.48, 0.45, bottom=True)
            k.box(0.05, 0.05, 0.27, 0, -0.48, 0.18)


def playhouse(k):
    paints(k)
    from shapely.geometry import Polygon
    from kit import arched, rect
    w, d, h = 1.5, 1.3, 1.25
    if k.lod == 2:
        with k.use("wood"):
            k.box(w, d, h)
        with k.use("green"):
            k.gable_roof(w, d, 0.55, h, 0.16)
        return
    with k.use("post"):
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.tube([(sx * w / 2, sy * d / 2, -0.05), (sx * w / 2, sy * d / 2, h - 0.12)], 0.05, 8)
    gable = Polygon([(-w / 2, 0.08), (w / 2, 0.08), (w / 2, h), (0, h + 0.52), (-w / 2, h)])
    with k.use("wood"):
        with k.at(0, -d / 2, 0):
            k.plate(gable.difference(arched(-0.30, 0.02, 0.52, 1.10, n=8)[0]).difference(rect(0.38, 0.62, 0.38, 0.38)[0]), 0.035)
        with k.at(0, d / 2, 0):
            k.plate(gable.difference(rect(0, 0.62, 0.70, 0.40)[0]), 0.035)
        with k.at(-w / 2, 0, 0, yaw=-90):
            k.plate(Polygon([(-d / 2, 0.08), (d / 2, 0.08), (d / 2, 0.55), (-d / 2, 0.55)]), 0.035)
        with k.at(w / 2, 0, 0, yaw=90):
            k.plate(Polygon([(-d / 2, 0.08), (d / 2, 0.08), (d / 2, h), (-d / 2, h)]).difference(rect(0, 0.62, 0.5, 0.40)[0]), 0.035)
        board(k, w, d, 0.05, 0, 0, 0.05)
        board(k, 0.28, d - 0.1, 0.035, 0.55, 0, 0.36)
    pitched(k, 0, 0, w, d, h, 0.55, "green")
    with k.use("red"):
        if k.lod == 0:
            for y, x in ((-d / 2 - 0.012, 0.38),):
                for s in (-1, 1):
                    board(k, 0.10, 0.02, 0.42, x + s * 0.26, y, 0.60)
            board(k, 0.52, 0.10, 0.03, 0.38, -d / 2 - 0.04, 0.57)


def trampoline(k):
    paints(k)
    k.material("rubber", "#6d3f37", rough=0.95, vary=0.10)
    k.material("mat", "#2b2d30", rough=0.8, pattern="planks", size=(0.9, 0.05), line=0.008, color2="#15161a", vary=0.04)
    a = 0.75
    with k.use("rubber"):                                          # sloping frame
        k.frustum([(-a, -a), (a, -a), (a, a), (-a, a)], 0.045, 0.94, 0, top=False)
        b, c = a * 0.94, a * 0.70
        for yaw in (0, 90, 180, 270):
            with k.at(yaw=yaw):
                k.face([(-b, -b, 0.045), (b, -b, 0.045), (c, -c, 0.045), (-c, -c, 0.045)])
    with k.use("mat"):
        k.flat([(-c, -c), (c, -c), (c, c), (-c, c)], 0.040)


def beam(k):
    paints(k)
    with k.use("post"):
        if k.lod == 2:
            k.box(4.0, 0.18, 0.12, 0, 0, 0.28, bottom=True)
            k.box(3.2, 0.12, 0.28)
            return
        k.tube([(-2.0, 0, 0.32), (-0.7, 0, 0.32), (0.7, 0, 0.32), (2.0, 0, 0.32)], (0.082, 0.088, 0.088, 0.080), 12)
        for x in (-1.55, 0, 1.55):
            k.cylinder(0.075, 0.27, x, 0, -0.02, 9)
    with k.use("wood"):
        k.box(4.0, 0.10, 0.012, 0, 0, 0.400)                       # trodden flat on top


def fitness(k):
    """Frame for bodyweight training: high bars, ladder overhead, wall bars, parallel bars, bench. Yellow clamps on dark posts."""
    k.material("post", "#33373b", rough=0.55, metal=0.2, vary=0.05)
    k.material("bar", "#a7aaab", rough=0.35, metal=0.8, vary=0.05)
    k.material("clamp", "#b99236", rough=0.5, vary=0.05)
    k.material("wood", "#7d6248", rough=0.85, pattern="planks", size=(1.6, 0.12), vary=0.12)
    keep_thin(k)
    posts = [(-2.95, -1.0, 2.60), (-2.95, 1.0, 2.60), (-0.75, -1.0, 2.60), (-0.75, 1.0, 2.60), (0.85, -1.0, 2.30), (0.85, 1.0, 2.30)]
    with k.use("post"):
        for x, y, h in posts:
            if k.lod == 2:
                k.box(0.11, 0.11, h, x, y)
            else:
                k.lathe([(0.052, -0.05), (0.052, h), (0.030, h + 0.03), (0, h + 0.03)], 10, x, y)
    with k.use("bar"):
        r = 0.0215
        for y in (-1.0, 1.0):
            rod(k, (-2.95, y, 2.45), (-0.75, y, 2.45), r)
            rod(k, (-0.75, y, 2.15), (0.85, y, 2.15), r)
        rod(k, (0.85, -1.0, 2.15), (0.85, 1.0, 2.15), r)
        rod(k, (0.85, -1.0, 1.35), (0.85, 1.0, 1.35), r)
        if k.lod == 2:
            k.box(2.2, 2.0, 0.05, -1.85, 0, 2.42, bottom=True)
            for y in (0.7, 1.25):
                k.box(1.6, 0.06, 1.25, 2.1, y - 1.0)
            return
        for i in range(8):                                         # ladder overhead
            x = -2.75 + 1.8 * i / 7
            rod(k, (x, -1.0, 2.45), (x, 1.0, 2.45), 0.017, 6)
        for i in range(8):                                         # wall bars
            rod(k, (-2.95, -1.0, 0.35 + 0.255 * i), (-2.95, 1.0, 0.35 + 0.255 * i), 0.017, 6)
        for y in (-0.28, 0.28):                                    # parallel bars
            k.tube([(1.45, y, -0.05), (1.45, y, 1.20), (1.50, y, 1.25), (2.95, y, 1.25), (3.0, y, 1.20), (3.0, y, -0.05)], 0.024, 8)
    if k.lod == 0:
        with k.use("clamp"):
            for x, y, h in posts:
                k.lathe([(0.062, h - 0.22), (0.062, h - 0.10)], 10, x, y)
            for y in (-1.0, 1.0):
                k.lathe([(0.062, 1.30), (0.062, 1.40)], 10, 0.85, y)
                for z in (0.33, 1.10, 1.87):
                    k.lathe([(0.062, z), (0.062, z + 0.06)], 10, -2.95, y)
    with k.use("wood"):                                            # sloping bench for the belly
        with k.at(-1.85, -1.35, 0.38, roll=7):
            k.box(1.5, 0.32, 0.05, 0, 0, 0, bottom=True)
    with k.use("post"):
        for x in (-2.4, -1.3):
            k.box(0.06, 0.26, 0.40 + (x + 1.85) * 0.12, x, -1.35, 0)


def goal(k):
    """Goal of a street court, 3.0 x 2.0: steel, white and red, net of wire or string behind. It looks towards -y."""
    k.material("frame", "#c9c9c4", rough=0.5, vary=0.10)
    k.material("red", "#98423a", rough=0.5, vary=0.10)
    k.material("net", "#8d9294", rough=0.7, pattern="lattice", size=(0.12, 0.12), line=0.011, vary=0.05)
    w, h, d = 3.0, 2.0, 0.9
    a = w / 2 + 0.04
    if k.lod == 2:
        with k.use("frame"):
            k.box(0.08, 0.08, h + 0.08, -a, 0), k.box(0.08, 0.08, h + 0.08, a, 0), k.box(w, 0.08, 0.08, 0, 0, h, bottom=True)
    else:
        n = 7 if k.lod == 0 else 1
        for s in (-1, 1):                                          # striped posts and bar
            for i in range(n):
                with k.use("red" if i % 2 else "frame"):
                    k.box(0.08, 0.08, h / n, s * a, 0, h * i / n, top=False)
        m = 11 if k.lod == 0 else 1
        for i in range(m):
            with k.use("red" if i % 2 else "frame"):
                k.box((2 * a + 0.08) / m, 0.08, 0.08, -a - 0.04 + (2 * a + 0.08) * (i + 0.5) / m, 0, h, bottom=True)
        with k.use("frame"):
            for s in (-1, 1):
                k.tube([(s * a, 0, h + 0.02), (s * a, 0.45, h), (s * a, d, 0.05), (s * a, 0, 0.03)], 0.019, 6)
            k.tube([(-a, d, 0.05), (a, d, 0.05)], 0.019, 6, caps=False)
    with k.use("net"), k.nocollide():
        q = [[(-a, 0.45, h), (-a, d, 0.05), (a, d, 0.05), (a, 0.45, h)], [(-a, 0, h), (-a, 0.45, h), (a, 0.45, h), (a, 0, h)]]
        side = [(0, 0.03), (d, 0.05), (0.45, h), (0, h)]
        for s in (-1, 1):
            q.append([(s * a, y, z) for y, z in side])
        for p in q:
            k.face(p), k.face(p[::-1])


def hoop(k):
    """Basketball post of a housing estate: bent steel tube, board 1.20 x 0.90, ring at 3.05. It looks towards -y; the ring hangs 1.2 in front of the foot."""
    k.material("steel", "#6e7f78", rough=0.55, metal=0.3, vary=0.12)
    k.material("board", "#cfcfc8", rough=0.55, vary=0.10)
    k.material("line", "#8e3d35", rough=0.55, vary=0.08)
    k.material("ring", "#a65336", rough=0.5, vary=0.08)
    k.material("net", "#c8c8c2", rough=0.9)
    yb = -0.95
    if k.lod == 2:
        with k.use("steel"):
            k.box(0.14, 0.14, 2.9)
            k.beam((0, 0, 2.85), (0, yb, 3.3), 0.12)
        with k.use("board"):
            k.box(1.2, 0.05, 0.9, 0, yb, 2.9, bottom=True)
        return
    with k.use("steel"):
        k.box(0.42, 0.42, 0.025)
        k.tube([(0, 0, 0), (0, 0, 2.35), (0, -0.05, 2.65), (0, -0.20, 2.95), (0, -0.45, 3.15), (0, yb + 0.05, 3.32)], (0.075, 0.072, 0.068, 0.064, 0.060, 0.055), 10)
        k.tube([(0, -0.02, 2.30), (0, yb + 0.05, 3.00)], 0.026, 7)
        for s in (-1, 1):
            k.tube([(s * 0.42, yb + 0.04, 3.55), (0, -0.40, 3.12)], 0.018, 6)
    with k.use("board"):
        board(k, 1.20, 0.03, 0.90, 0, yb, 2.92)
    with k.use("line"), k.nocollide():
        y = yb - 0.0185
        e = [(-0.60, 2.92, 1.20, 0.035), (-0.60, 3.785, 1.20, 0.035), (-0.60, 2.955, 0.035, 0.83), (0.565, 2.955, 0.035, 0.83)]
        if k.lod == 0:
            e += [(-0.295, 3.10, 0.59, 0.04), (-0.295, 3.51, 0.59, 0.04), (-0.295, 3.14, 0.04, 0.37), (0.255, 3.14, 0.04, 0.37)]
        for x, z, w, h in e:
            k.face([(x, y, z), (x + w, y, z), (x + w, y, z + h), (x, y, z + h)])
    yr = yb - 0.15 - 0.225
    with k.use("ring"), k.nocollide():
        k.tube([(0.225 * math.cos(a), yr + 0.225 * math.sin(a), 3.05) for a in np.linspace(0, 2 * math.pi, 17 if k.lod == 0 else 9)], 0.011, 5, caps=False)
        k.box(0.16, 0.16, 0.012, 0, yb - 0.08, 3.045, bottom=True)
    if k.lod == 0:
        with k.use("net"), k.nocollide():
            n = 10
            P = lambda i, j: ((0.225 - 0.028 * j) * math.cos(2 * math.pi * (i + 0.5 * (j % 2)) / n), yr + (0.225 - 0.028 * j) * math.sin(2 * math.pi * (i + 0.5 * (j % 2)) / n), 3.045 - 0.13 * j)
            for i in range(n):
                for j in range(3):
                    s = 0 if j % 2 == 0 else 1
                    k.tube([P(i, j), P(i + s, j + 1)], 0.005, 3, caps=False)
                    k.tube([P(i, j), P(i + s - 1, j + 1)], 0.005, 3, caps=False)


def line(a, b, kind="rail"):
    return [list(a), list(b), kind]


def slope(x, y0, z0, y1, w):
    """Edges of a slide: the straight part of both cheeks."""
    return [line((x + s * (w / 2 + 0.017), y0 - 0.10, z0 + 0.10), (x + s * (w / 2 + 0.017), y1 + 0.72, 0.53)) for s in (-1, 1)]


def with_posts(build):
    """The shapes of the last level are drawn by hand here: posts and bars from 7.5 cm stay, which the kit would leave out."""
    @functools.wraps(build)
    def f(k):
        if k.lod == 2:
            k.min = min(k.min, 0.075)
        build(k)
    return f


MODELS = {f.__name__: with_posts(f) for f in (swing, springy, climber, slide, sandpit, net_pyramid, seesaw, carousel, playhouse, trampoline, beam, fitness, goal, hoop)}
EDGES = {
    "swing": [line((-1.92, 0, 2.362), (1.92, 0, 2.362))],
    "climber": slope(1.55, 0.35 - 0.575, 1.50, -2.45, 0.52) + [line((-1.075, 0.35 + s * 0.46, 1.98), (0.0, 0.35 + s * 0.46, 1.988)) for s in (-1, 1)],
    "slide": slope(0, 0.95, 1.80, -1.65, 0.50),
    "sandpit": [line((-1.68, s * 1.98, 0.32), (1.68, s * 1.98, 0.32), "bench") for s in (-1, 1)] + [line((s * 1.98, -1.68, 0.32), (s * 1.98, 1.68, 0.32), "bench") for s in (-1, 1)],
    "beam": [line((-2.0, 0, 0.412), (2.0, 0, 0.412))],
    "fitness": [line((1.50, y, 1.274), (2.95, y, 1.274)) for y in (-0.28, 0.28)] + [line((-0.75, y, 2.172), (0.85, y, 2.172)) for y in (-1.0, 1.0)],
    "goal": [line((-1.58, 0, 2.08), (1.58, 0, 2.08))],
}


def main():
    for name in sys.argv[1:] or MODELS:
        export(name, MODELS[name], group="props", rays=RAYS, info={"edges": EDGES.get(name, [])})


if __name__ == "__main__":
    main()
