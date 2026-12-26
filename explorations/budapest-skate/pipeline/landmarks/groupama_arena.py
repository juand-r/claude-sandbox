"""Groupama Arena (Agota Streit, Szabolcs Kormos, 2014), stadium of Ferencvaros, with the steel eagle on its forecourt (Gabor Miklos Szoke).

Origin: middle of the outline on the map; the front looks to Ulloi ut (towards -y), the pitch lies along y. z = 0 is the forecourt.
Dimensions
  outline   OpenStreetMap r3346783: 160.6 x 191.4 m, a super-ellipse of exponent 4 (fits the 33 points within 0.8 m); the opening of about 10 000 m2 in the relation gives a roof 36 m deep
  height    29.4 to 31.1 m (laser)
  section   photographs 03 to 05: level tube 5.2 m up, from there a skin of level slats on a white frame that bulges and leans inwards from 15 m on; ribs about 11 m apart
  eagle     16 m span, 8 m high with its ball (reference); its place, at the northern corner, from the position of photographs 05 and 06 and the view of photograph 02
  pitch     105 x 68 m
Guessed: the two tiers of seats and the building of the main stand on the side +x (photograph 10), the ground floor behind the struts, the length of the row of gates.

    python landmarks/groupama_arena.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect
from kit.kit import preview
from landmarks import shared_group8 as s8
from landmarks import shared_group12 as g12
from landmarks.puskas_arena import pitch

s8.CLEAR.add("frame")                                             # the corners of the skin lie inside the bars on it: these must not darken them
A, B, EXP = 80.3, 95.72, 4.0
RIBS = 56
TUBE = 5.2
SKIN = [(TUBE, 1.4), (10.0, 0.2), (15.5, 0.4), (21.0, 3.2), (25.6, 8.4)]          # height, distance behind the outline
ROOF = [(25.6, 8.4), (28.6, 15.5), (30.4, 23.0), (31.0, 29.5), (30.6, 36.0)]
EAGLE = (59.0, -108.0)


def materials(k):
    k.material("mesh", "#8f9391", rough=0.5, metal=0.4, pattern="lattice", size=(0.26, 0.2), line=0.07)
    k.material("frame", "#c4c8c8", rough=0.45, metal=0.2, vary=0.04)
    k.material("concrete", "#97948c", rough=0.9, pattern="ashlar", size=(3.0, 1.5), color2="#75726b", vary=0.08, line=0.012)
    k.material("roof", "#b4b8b9", rough=0.5, metal=0.25, pattern="seams", size=(1.1, 7.0), vary=0.04, line=0.05)
    k.material("under", "#54585a", rough=0.8, vary=0.06)
    k.material("truss", "#a2a7a8", rough=0.55, pattern="lattice", size=(3.4, 3.4), line=0.36)
    k.material("seats", "#2f7546", rough=0.6, pattern="bands", size=(0.55, 0.3), color2="#2b4a36", vary=0.12)
    k.material("aisle", "#a9a69e", rough=0.9, pattern="bands", size=(0.24, 0.18), color2="#7f7c75", vary=0.06)
    k.material("floor", "#9f9c95", rough=0.9, pattern="paving", size=(1.0, 0.5), color2="#7f7c75", vary=0.07, line=0.012)
    k.material("dark", "#1d2324", rough=0.1, kind="window", pattern="panes", size=(1.8, 2.8), color2="#5f6869", line=0.09, lit=0.5)
    k.material("white", "#d9dbd8", rough=0.45, vary=0.03)
    k.material("grass", "#48613a", rough=0.95, pattern="bands", size=(5.5, 5.5), color2="#546f43", vary=0.06)
    k.material("line", "#e4e6de", rough=0.9, vary=0.02)
    k.material("green", "#2d6440", rough=0.5, vary=0.05)
    k.material("rail", "#8a9294", rough=0.5, metal=0.5, vary=0.04)
    k.material("bars", "#8a9294", rough=0.5, metal=0.5, pattern="lattice", size=(0.14, 1.2), line=0.03)
    k.material("steel", "#a4a6a4", rough=0.33, metal=0.6, vary=0.16)
    k.material("ball", "#3a2f2a", rough=0.4, metal=0.5, vary=0.12)
    k.material("back", "#2f9a4e", kind="light", lit=0.4, rough=0.95, pattern="bands", size=(0.01, 400.0), color2="#7d7c76", vary=0.08)      # wall behind the slats: grey by day (second colour), green at night (first colour)
    k.material("letters", "#e6e8e6", kind="light", lit=1.0)
    k.material("badge_green", "#2f8f55", kind="light", lit=0.8)
    k.material("badge_red", "#b8352c", kind="light", lit=0.8)
    k.material("lamp", "#f1f3ee", kind="light", lit=1.2)


def skin(k, d, n, per):
    rows = [g12.at_height(d(q), z) for z, q in (SKIN if k.lod < 2 else (SKIN[0], SKIN[2], SKIN[4]))]
    with k.use("mesh"):
        g12.skin(k, rows)
    if k.lod == 2:
        return
    with k.use("frame"):
        for i in range(0, n, per):
            for a, b in zip(rows[:-1], rows[1:]):
                k.beam(a[i], b[i], 0.34, 0.42, caps=False)
        for r in [q[::2] for q in rows[1:]] if k.lod == 0 else rows[-1:]:
            for a, b in zip(r, np.roll(r, -1, 0)):
                k.beam(a, b, 0.2, 0.26, caps=False)
        if k.lod == 0:                                              # diagonals, one in every field, turned in turn
            for i in range(0, n, per):
                j = (i + per) % n
                for m, (a, b) in enumerate(zip(rows[:-1], rows[1:])):
                    p, q = (a[i], b[j]) if (i // per + m) % 2 else (a[j], b[i])
                    k.beam(p, q, 0.13, 0.16, caps=False)
        for a, b in zip(rows[0], np.roll(rows[0], -1, 0)):          # tube along the lower edge
            k.tube([a, b], 0.26, k.seg(8, 5), caps=False)


def foot(k, d, n, per):
    """Ground floor behind the skin: wall with gates, leaning struts, floor, and the back of the stands."""
    with k.use("dark"):
        g12.skin(k, [g12.at_height(d(11.0), -0.6), g12.at_height(d(11.0), 4.6)])
    with k.use("concrete"):
        g12.skin(k, [g12.at_height(d(11.0), 4.6), g12.at_height(d(9.0), 5.6), g12.at_height(d(9.0), 7.0)])
    with k.use("back"):
        g12.skin(k, [g12.at_height(d(9.0), 7.0), g12.at_height(d(9.0), 9.0), g12.at_height(d(12.0), 9.0), g12.at_height(d(9.2), 22.5), g12.at_height(d(9.2), 24.9)])
    with k.use("floor"):
        g12.level_ring(k, d(0.8), d(11.2), 0.05)
    if k.lod == 2:
        return
    p, q, w = d(1.6), d(8.4), d(10.9)
    with k.use("concrete"):
        for i in range(0, n, per):
            t = math.degrees(math.atan2(*(w[i] - p[i])[::-1])) - 90
            with k.at(*w[i], 0, yaw=t):
                k.box(1.1, 1.0, 5.6, 0, 0.1, -0.6, top=False)
            if i // per % 2 == 0:                                   # solid bays between the gates
                a, b = w[i], w[(i + per) % n]
                with k.along(a, b) as L:
                    k.box(L, 0.4, 5.2, L / 2, 0, -0.6, top=False)
    with k.use("frame"):
        for i in range(0, n, per):
            m = d(4.8)[i]
            for j in (i - per // 2 if per > 1 else i, i + per // 2 if per > 1 else i)[:2 if k.lod == 0 else 1]:
                k.tube([(*m, -0.2), (*p[j % n], TUBE - 0.1)], 0.17, 6, caps=False)
            k.tube([(*q[i], 5.3), (*p[i], TUBE)], 0.12, 5, caps=False)


def roof(k, d, n, per):
    rows = [g12.at_height(d(q), z) for z, q in (ROOF if k.lod < 2 else (ROOF[0], ROOF[2], ROOF[4]))]
    run = np.linspace(0, 610, n + 1)
    dv = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a, axis=1).mean() for a, b in zip(rows[:-1], rows[1:])])])
    uv = np.stack([np.broadcast_to(run, (len(rows), n + 1)), np.broadcast_to(dv[:, None], (len(rows), n + 1))], -1)
    with k.use("roof"):
        g12.skin(k, rows, uv=uv)
    with k.use("under"):
        g12.skin(k, [r - [0, 0, 0.7] for r in rows], flip=True)
    with k.use("frame"):
        g12.skin(k, [rows[-1] - [0, 0, 0.9], rows[-1] + [0, 0, 0.2]], flip=True)
        if k.lod < 2:
            for i in range(0, n, per):
                for a, b in zip(rows[:-1], rows[1:]):
                    k.beam(a[i] + [0, 0, 0.1], b[i] + [0, 0, 0.1], 0.35, 0.3, caps=False)
    if k.lod == 2:
        return
    low = [(9.5, 22.8), (20.0, 25.2), (30.0, 27.4), (36.0, 28.8)]
    z = lambda q: float(np.interp(q, [r[1] for r in ROOF], [r[0] for r in ROOF])) - 0.7
    with k.use("truss"):
        for i in range(0, n, per // 2 if k.lod == 0 else per):
            for (a, za), (b, zb) in zip(low[:-1], low[1:]):
                p, q = d(a)[i], d(b)[i]
                s8.sheet(k, [[*p, za], [*q, zb], [*q, z(b)], [*p, z(a)]])
        for a, za in low[1:]:
            for f in (False, True):
                g12.skin(k, [g12.at_height(d(a), za), g12.at_height(d(a), z(a))], flip=f)
    with k.use("lamp"):
        for i in range(0, n, per):
            p, q = d(34.5)[i], d(36)[i]
            with k.at(*p, 28.2, yaw=math.degrees(math.atan2(*(q - p)[::-1])) + 90):
                k.box(2.8, 0.4, 0.8, bottom=True)


def bowl(k, d, n, per):
    inner = g12.superellipse(37.6, 56.0, n, 5.0, -90)
    outer = d(9.5)
    at = lambda t: inner + (outer - inner) * t
    def slope(t0, z0, t1, z1, mat):
        with k.use(mat):
            g12.skin(k, [g12.at_height(at(t0), z0), g12.at_height(at(t1), z1)], flip=True)
    tiers = ((0.05, 1.2, 0.5, 9.6), (0.55, 13.4, 0.985, 24.0))
    for a, za, b, zb in tiers:
        slope(a, za, b, zb, "seats")
    slope(0.0, 0.05, 0.0499, 0.05, "floor"); slope(0.0499, 0.05, 0.05, 1.2, "green"); slope(0.5, 9.6, 0.55, 9.6, "floor"); slope(0.55, 9.6, 0.5501, 12.6, "dark"); slope(0.5501, 12.6, 0.5502, 13.4, "green")
    slope(0.985, 24.0, 0.9852, 24.8, "white")
    if k.lod == 2:
        return
    with k.use("aisle"):
        for a, za, b, zb in tiers:
            p, q = at(a), at(b)
            for i in range(0, n, max(1, per // 2)):
                e = q[i] - p[i]
                L = np.hypot(*e)
                s = np.array([-e[1], e[0]]) / L * 0.6
                far = math.hypot(L, zb - za)
                k.face([[*(p[i] - s), za + 0.05], [*(q[i] - s), zb + 0.05], [*(q[i] + s), zb + 0.05], [*(p[i] + s), za + 0.05]], uv=[[0, 0], [0, far], [1.2, far], [1.2, 0]])
    # main stand: three storeys of boxes with balconies in front of the upper tier
    with k.at(54.0, 0, 0, yaw=-90):
        for i, (z, y) in enumerate(((12.6, 0.0), (16.6, 1.4), (20.4, 2.8))):
            with k.use("dark"):
                k.face([[-46, y, z], [46, y, z], [46, y, z + 3.4], [-46, y, z + 3.4]])
            with k.use("green"):
                k.box(93, 0.3, 1.1, 0, y - 1.6, z - 0.6, bottom=True)
            with k.use("concrete"):
                k.box(93, 3.2, 0.4, 0, y, z - 0.5, bottom=True)
        with k.use("concrete"):
            k.box(94, 9.0, 0.5, 0, 6.2, 24.0, bottom=True)
            for s in (-1, 1):
                k.box(0.6, 10, 12.4, s * 46.6, 5.0, 12.0)


def eagle(k):
    """Eagle of steel strips with spread wings on a dark football. Looks towards -y."""
    with k.use("ball"):
        r = 1.3
        k.lathe([(r * math.sin(t), r - r * math.cos(t)) for t in np.linspace(0.05, math.pi, k.seg(14, 6))], 22)
    if k.lod == 2:
        with k.use("steel"):
            s8.sheet(k, [[-8, 0, 6.6], [0, 0, 4.4], [8, 0, 6.6], [0, 0, 7.6]])
        return
    rng = np.random.default_rng(4)
    def strip(p, q, w, side, t=0.03):
        """Bent sheet from p to q; side: direction of its width."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        s = np.asarray(side, float)
        s = s / np.linalg.norm(s) * w / 2
        v = [p - s, q - s * 0.75, q + s * 0.75, p + s]
        s8.sheet(k, [list(map(float, x)) for x in v])
    with k.use("steel"):
        if k.lod == 0:
            k.lathe([(0.12, 3.6), (0.5, 4.1), (0.72, 5.0), (0.78, 5.8), (0.55, 6.6), (0.36, 7.0), (0.34, 7.4), (0.16, 7.72), (0.0, 7.75)], 10, 0, 0.1, 0)
        else:
            k.lathe([(0.2, 3.6), (0.75, 5.0), (0.75, 5.9), (0.34, 7.2), (0.0, 7.75)], 6, 0, 0.1, 0)
        s8.sheet(k, [[-0.1, -0.2, 7.45], [0.0, -0.75, 7.15], [0.1, -0.2, 7.45], [0.0, -0.3, 7.6]])      # beak
        for s in (-1, 1):
            k.tube([(s * 0.4, 0.1, 4.3), (s * 0.62, 0.0, 3.2), (s * 0.6, -0.1, 2.5)], 0.24, 6)          # legs and claws
            for a in (-0.7, 0.0, 0.7):
                k.tube([(s * 0.6, -0.1, 2.6), (s * 0.6 + 0.45 * math.sin(a), -0.1 - 0.5 * math.cos(a), 2.45), (s * 0.6 + 0.6 * math.sin(a), -0.1 - 0.75 * math.cos(a), 2.05)], 0.07, 4)
            arm = np.array([(0.5, 0.15, 6.2), (1.8, 0.05, 6.75), (3.6, 0.0, 7.35), (4.7, 0.05, 7.25), (5.6, 0.15, 6.95)])
            k.tube([tuple(p * [s, 1, 1]) for p in arm], 0.2, 6)
            run = np.linspace(0, 1, len(arm))
            on = lambda t: np.array([np.interp(t, run, arm[:, c]) for c in range(3)]) * [s, 1, 1]
            m = 22 if k.lod == 0 else 9
            for i in range(m):                                      # long feathers: hanging near the body, spread flat at the tip
                t = (i + 0.4) / m
                a = math.radians(-88 + 92 * t ** 1.7)
                L = 2.0 + 0.9 * t + (0.6 if 0.4 < t < 0.95 else 0)
                p = on(t) + [0, 0.12, -0.05]
                q = p + np.array([s * math.cos(a), 0.0, math.sin(a)]) * L + [0, 0.25 + rng.uniform(-0.1, 0.1), 0]
                strip(p, q, 0.36 * (22 / m) ** 0.6, (-math.sin(a) * s, 0.35, math.cos(a)))
            for row, (L, y, c) in enumerate(((1.15, -0.08, 26), (0.6, -0.22, 26)) if k.lod == 0 else ((1.2, -0.1, 7),)):      # short feathers on top of them
                for i in range(c):
                    t = (i + 0.5) / c
                    a = math.radians(-92 + 75 * t ** 1.8 + rng.uniform(-7, 7))
                    p = on(t) + [0, y, 0.18 - 0.1 * row]
                    q = p + np.array([s * math.cos(a), 0.0, math.sin(a)]) * L + [0, rng.uniform(-0.12, 0.1), 0]
                    strip(p, q, 0.3 if k.lod == 0 else 0.7, (-math.sin(a) * s, rng.uniform(-0.3, 0.3), math.cos(a)))
        for i in range(70 if k.lod == 0 else 10):                   # feathers of the body, legs and tail
            a, z = rng.uniform(0, 2 * math.pi), rng.uniform(4.0, 7.2)
            r = float(np.interp(z, [3.6, 5.0, 5.8, 6.6, 7.0, 7.4], [0.25, 0.78, 0.84, 0.6, 0.42, 0.38]))
            p = np.array([r * math.sin(a), 0.1 - r * math.cos(a), z])
            strip(p, p + [0.14 * math.sin(a), -0.14 * math.cos(a), -0.62], 0.26, (math.cos(a), math.sin(a), 0.2))
        for i in range(9 if k.lod == 0 else 4):
            a = math.radians(-60 + 120 * i / 8)
            strip((0, 0.5, 4.5), (1.5 * math.sin(a), 1.0, 4.5 - 1.6 * math.cos(a)), 0.34, (math.cos(a), 0, math.sin(a)))
        if k.lod == 0:
            for s in (-1, 1):
                for i in range(18):
                    a, z = rng.uniform(0, 2 * math.pi), rng.uniform(2.9, 4.2)
                    p = np.array([s * 0.58 + 0.27 * math.sin(a), 0.0 - 0.27 * math.cos(a), z])
                    strip(p, p + [0.08 * math.sin(a), -0.08 * math.cos(a), -0.45], 0.2, (math.cos(a), math.sin(a), 0.2))


def forecourt(k):
    """Gates with turnstiles, fence, eagle with its two slabs."""
    with k.at(*EAGLE, 0, yaw=18):
        eagle(k)
        if k.lod < 2:
            with k.use("white"):
                k.flat([(-3.2, -1.2), (1.4, -2.6), (3.2, 1.2), (-1.2, 2.6)], 0.03)
            with k.use("rail"):
                for s in (-1, 1):
                    k.prism([(s * 4.6 - 0.22, -2.1), (s * 4.6 + 0.22, -2.1), (s * 4.6 + 0.22, -1.9), (s * 4.6 - 0.22, -1.9)], 0, 1.55)
                    k.lamp(s * 4.6, -2.6, 0.5, 8)
    if k.lod == 2:
        return
    y = -101.5
    for c in (-34, -10, 14):                                        # groups of four turnstiles
        for i in range(4):
            with k.at(c + 2.6 * (i - 1.5), y, 0):
                with k.use("rail"):
                    for x in (-1.25, 1.25):
                        k.box(0.12, 1.5, 2.5, x, 0, 0)
                    k.box(2.62, 1.6, 0.12, 0, 0, 2.4, bottom=True)
                    if k.lod == 0:
                        for z in (0.35, 0.7, 1.05, 1.4, 1.75, 2.1):
                            k.tube([(-1.2, 0, z), (0.1, 0, z)], 0.025, 4, caps=False)
                        k.lathe([(0.06, 0), (0.06, 2.4)], 6, 0.1, 0, 0)
                with k.use("green"):
                    k.box(2.4, 0.12, 0.62, 0, -0.85, 2.5)
                if k.lod == 0:
                    with k.at(0, -0.92, 2.66), k.use("white"):
                        g12.word(k, "B1-B4", 0.3, 0, 0, 0.01)
    with k.use("bars"):
        for a, b in ((-60, -39.4), (-28.6, -15.4), (-4.6, 8.6), (19.4, 40)):
            s8.sheet(k, [[a, y, 0.1], [b, y, 0.1], [b, y, 2.4], [a, y, 2.4]])
    with k.use("rail"):
        for a, b in ((-60, -39.4), (-28.6, -15.4), (-4.6, 8.6), (19.4, 40)):
            for z in (0.12, 2.42):
                k.beam((a, y, z), (b, y, z), 0.06, 0.06, caps=False)
            for x in np.linspace(a, b, int(round((b - a) / 2.6)) + 1):
                k.box(0.08, 0.08, 2.45, x, y, 0)


def build(k):
    materials(k)
    per = (4, 2, 1)[k.lod]
    out = g12.superellipse(A, B, RIBS * per if k.lod < 2 else 28, EXP, -90)
    n, nrm = len(out), g12.ring_normals(out)
    d = lambda q: out - nrm * q
    skin(k, d, n, per)
    foot(k, d, n, per)
    roof(k, d, n, per)
    bowl(k, d, n, per)
    with k.at(0, 0, 0, yaw=90):
        pitch(k, (57.4, 39.0), 5.0, (0, 0))
    with k.at(-4.0, -96.6, 0), k.use("letters"):
        g12.word(k, "Groupama Aréna", 2.7, 0, 16.4, 0.25, weight="normal", wide=1.12)
        if k.lod < 2:                                               # round badge, green with a red lower part (photograph 02)
            for mat, a0, a1 in (("badge_green", -20, 215), ("badge_red", 215, 340)):
                with k.use(mat):
                    s8.relief(k, [(-20.7 + 1.7 * math.cos(math.radians(a)), 17.7 + 1.7 * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 12)], 0.2)
    forecourt(k)
    for i in range(0, n, max(1, n // 18)):
        p = d(-5.0)[i]
        k.flood(*p, 0.6, 70)
    for a in range(0, 360, 60):
        k.lamp(42 * math.cos(math.radians(a)), 60 * math.sin(math.radians(a)), 27.0, 700)
    k.flood(EAGLE[0], EAGLE[1] - 4, 0.4, 40)


def edge(d, n=48):
    p = g12.superellipse(A, B, n, EXP)
    return [tuple(q) for q in p - g12.ring_normals(p) * d]


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("groupama_arena", build, smallest=0.4, e=4146.94, n=-2499.38, front=28.6, ground=g12.ground("groupama_arena"), replaces=["r3346783"], cut=[edge(1.0)], pads=[(edge(-6.0), 0.0)], rays=(56, 32, 24),
                  info={"name": "Groupama Aréna", "name_en": "Groupama Arena", "year": 2014, "architect": "Ágota Streit, Szabolcs Kormos"})
