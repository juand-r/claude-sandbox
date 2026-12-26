"""Royal Hungarian Postal Savings Bank (Odon Lechner, Sandor Baumgarten, 1899-1901), Hold utca.

    python landmarks/postal_savings_bank.py             writes web/data/landmarks/postal_savings_bank.bin and .json

Frame: origin in the middle of the building, -y = Hold utca (compass 82.2 degrees), z = 0 is 105.4 m above the sea.

Sources. Outline: OpenStreetMap r11846 (65.4 x 39.4 m, courtyard). Heights and axes: photograph 01 with a solved camera (8 points): wavy ledge 14.4, valleys of the crest 26.3,
its lobes 28.5 and 29.4, corner gables 31.0, beehives 30.0, gable 36.7, ridge 33.3, corner spires 41.5, middle tower 43.3 m. The laser points agree (29.5 / 32.5 / 32.6 m).
Axes of the front: 2 + 5 + (2 + 2 + 2) + 5 + 2, of the sides: 2 + 9 + 1. Figures on the roof: photograph 07, drawn as thin plates on the tiles.
Guessed: courtyard and inner slopes, the back (built against its neighbours).
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.affinity import scale as stretch
from shapely.geometry import LineString, Point, Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect, round_, segmental  # noqa: E402
from shared_lipotvaros import gate_rim, hood, panel, plate2, poly_face, quads, stamp, sweep, tris, write  # noqa: E402

E, N, FRONT, GROUND = 898.38, 721.05, 82.2, 105.4

HX, YF, YB = 32.65, -19.6, 19.5                                       # half length, front, back
COURT = B(-18.5, -5.5, 20.2, 8.4)
LEDGE, WALL, VALLEY = 14.4, 25.2, 26.3                                # wavy ledge, top of the plain wall, valleys of the crest
ROWS = [(1.4, 3.0), (6.5, 2.6), (11.5, 2.6), (16.5, 2.6), (21.2, 2.6)]   # sill and height of the five rows of windows
P1, P2, P3 = 26.1, 9.45, 3.15                                         # pillars of the front
SY = [-13.1, 16.6]                                                    # pillars of the sides
EAVE, RIDGE, RD = 26.6, 33.3, 6.6                                     # roof: foot, ridge, distance of the ridge from the front


def materials(k):
    m = k.material
    m("white", "#d8d4ca", 0.92, vary=0.07)
    m("brick", "#a2917a", 0.85, pattern="brick", size=(0.27, 0.078), color2="#8b7c66", color3="#a07d67", vary=0.16, line=0.01)
    m("red", "#9c7159", 0.85, pattern="brick", size=(0.27, 0.078), color2="#7f5c49", color3="#a88868", vary=0.16, line=0.01)
    m("gold", "#8c6838", 0.35, 0.05, vary=0.16)
    m("paint", "#a58d68", 0.85, vary=0.05)
    m("green", "#335a51", 0.3, 0.0, pattern="scales", size=(0.24, 0.2), color2="#26443e", color3="#426d62", vary=0.18, line=0.02)
    m("ridge", "#7a5442", 0.35, 0.0, pattern="scales", size=(0.24, 0.2), color2="#5d4031", vary=0.16, line=0.02)
    m("yellow", "#c2ad80", 0.25, 0.0, pattern="scales", size=(0.24, 0.2), color2="#a8925f", vary=0.1, line=0.02)
    m("purple", "#4b2c40", 0.25, 0.0, pattern="scales", size=(0.24, 0.2), color2="#33202d", vary=0.15, line=0.02)
    m("blue", "#587f98", 0.25, 0.0, pattern="scales", size=(0.24, 0.2), color2="#426177", vary=0.12, line=0.02)
    m("glass", "#2a343a", 0.1, pattern="panes", size=(0.6, 1.35), color2="#71897a", line=0.06, kind="window", lit=0.22)
    m("shade", "#1d1b1a", 0.95)
    m("stone", "#a19c93", 0.9, pattern="ashlar", size=(1.3, 0.5), color2="#7c776e", vary=0.12, line=0.012)
    m("door", "#2b241e", 0.45, 0.3, pattern="planks", size=(0.4, 1.3), color2="#8a6a34", vary=0.1, line=0.03)
    m("iron", "#1f2123", 0.5, 0.5)
    m("sheet", "#7f8583", 0.6, 0.3, pattern="seams", size=(0.6, 3.0), color2="#686e6c", vary=0.1, line=0.03)
    m("plaster", "#c9c2b2", 0.92, vary=0.07)
    m("paving", "#8f8b83", 0.9, pattern="paving", size=(0.5, 0.5), color2="#726e67", vary=0.1, line=0.01)
    m("lamp", "#ffd9a0", 0.4, kind="light", lit=0.9)


# ---- walls --------------------------------------------------------------------------------------------------------------------------------

def frame(k, op, w=0.36, mat="brick"):
    """Brick band round a window, 5 cm proud, wider at the foot, and its zigzag of small ceramic teeth as a yellow line."""
    if k.lod:
        return
    p = op[0]
    x0, z0, x1, z1 = p.bounds
    out = p.buffer(w, join_style="mitre", mitre_limit=1.5).simplify(0.05).union(B(x0 - w - 0.14, z0 - w, x1 + w + 0.14, z0 - 0.05))
    with k.use(mat):
        poly_face(k, out.difference(p), -0.05)
    with k.use("gold"):
        poly_face(k, p.buffer(0.07, join_style="mitre", mitre_limit=1.5).simplify(0.02).difference(p), -0.06)


def flower(k, x, z, s=1.0, mat="paint"):
    """Painted folk flower: vase, stem, two leaves, tulip."""
    if k.lod:
        return
    y = -0.012
    T = lambda pts: [(x + s * a, y, z + s * b) for a, b in pts]
    with k.use(mat):
        tris(k, [T([(0.16, 0), (-0.16, 0), (0.0, -0.3)]), T([(-0.03, 0), (0.03, 0), (0.0, 1.0)]), T([(0, 0.15), (0.55, 0.62), (0.2, 0.55)]), T([(0, 0.15), (-0.2, 0.55), (-0.55, 0.62)]),
                 T([(-0.2, 1.0), (0, 0.78), (0.2, 1.0)]), T([(-0.2, 1.0), (0.0, 1.0), (-0.24, 1.32)]), T([(0.0, 1.0), (0.2, 1.0), (0.24, 1.32)]), T([(-0.1, 1.0), (0.1, 1.0), (0, 1.38)])])


def chain(k, x, z0, z1, n=9):
    """Hanging row of small painted leaves between two windows."""
    if k.lod:
        return
    h = (z1 - z0) / n
    with k.use("paint"):
        tris(k, [[(x - 0.13 * (1 - 0.6 * i / n), -0.012, z1 - i * h), (x, -0.012, z1 - (i + 0.8) * h), (x + 0.13 * (1 - 0.6 * i / n), -0.012, z1 - i * h)] for i in range(n)])


def lobe_outline(W, top, cut=0.74):
    """Outline of one wave of the crest: a rounded head between two round hollows."""
    neck = B(-W / 2, WALL, W / 2, top - 0.75)
    head = stretch(Point(0, top - 0.95).buffer(1.0, quad_segs=4), W / 2 - 0.42, 0.95)
    hollow = [Point(s * W / 2, VALLEY + cut).buffer(cut, quad_segs=4) for s in (-1, 1)]
    above = [B(s * W / 2 - 0.36, VALLEY + cut, s * W / 2 + 0.36, top + 1) for s in (-1, 1)]
    p = neck.union(head).difference(shapely.union_all(hollow + above))
    return max(shapely.get_parts(p), key=lambda q: q.area).simplify(0.03)


def corner_outline(W, top):
    """Outline of the taller wave over a pair of windows: a narrow head on two steps."""
    half = [(0, top), (0.55, top - 0.08), (0.95, top - 0.5), (0.85, top - 1.0), (1.05, top - 1.4), (1.65, top - 1.75), (2.0, top - 2.4), (1.95, top - 3.1), (2.25, top - 3.7), (W / 2, top - 4.1)]
    return Polygon([(-W / 2, WALL)] + [(-x, z) for x, z in half[::-1][:-1]] + half + [(W / 2, WALL)])


def crest(k, W, top, eyes=True, oval=False):
    """One wave of the crest above the wall: white field, brick band, thick gold rim, gold loops in the hollows. Foot at z = WALL."""
    p = corner_outline(W, top) if oval else lobe_outline(W, top)
    if k.lod == 2:
        with k.use("white"):
            poly_face(k, p.simplify(0.5), 0); poly_face(k, p.simplify(0.5), 0.45, flip=True)
        return
    edge = LineString([c for c in p.exterior.coords][:-1] + [p.exterior.coords[0]])
    upper = edge.intersection(B(-W / 2 + 0.01, WALL + 0.3, W / 2 - 0.01, 99))
    rim_ = upper.buffer(0.15 if k.lod == 0 else 0.2, cap_style="flat", join_style="mitre", quad_segs=2).simplify(0.045 if k.lod == 0 else 0.12)
    with k.use("white"):
        poly_face(k, p, 0)
        poly_face(k, p, 0.45, flip=True)
    with k.use("gold"):
        for q in shapely.get_parts(rim_):
            plate2(k, q, -0.2, 0.55, back=True)
        if k.lod == 0:
            k.lathe([(0.1, top + 0.05), (0.16, top + 0.25), (0.3, top + 0.5), (0.12, top + 0.62), (0, top + 0.66)], 6, 0, 0.15, crease=60)
            if eyes:
                for s in (-1, 1):                                    # half of the double loop in the hollow
                    c = Point(s * W / 2 - s * 0.34, VALLEY + 0.52)
                    ring = c.buffer(0.36, quad_segs=2).difference(c.buffer(0.2, quad_segs=2))
                    plate2(k, ring, -0.05, 0.2, back=True)
    if k.lod == 0:
        with k.use("red"):
            band = p.buffer(-0.12, quad_segs=2).difference(p.buffer(-0.42, quad_segs=2)).intersection(B(-W / 2 + 0.5, WALL + 0.45, W / 2 - 0.5, 99))
            for q in shapely.get_parts(band):
                if q.area > 0.05:
                    poly_face(k, q.simplify(0.07), -0.03)
        if oval:
            o = stretch(round_(0, VALLEY + 1.0, 0.5, n=10)[0], 0.8, 1.25)
            with k.use("shade"):
                poly_face(k, o, -0.02)
            with k.use("brick"):
                poly_face(k, o.buffer(0.2).difference(o), -0.05)
            flower(k, 0, VALLEY + 2.0, 0.7)
        else:
            flower(k, 0, VALLEY + 0.1, 0.95)


def axis(k, W, pair=False, top=28.6, door=False, crested=True):
    """One axis from the ground to the crest. pair: two coupled windows in the upper rows."""
    w = 1.5
    ops = [segmental(0, z, w + (0.1 if i == 0 else 0), h, rise=0.5, n=4) for i, (z, h) in enumerate(ROWS[:3])]
    if door:
        ops[0] = arched(0, 0.0, 3.3, 5.0, "door", n=10)
    up = []
    for z, h in ROWS[3:]:
        up += [segmental(s * 0.92, z, 1.2, h, rise=0.45, n=4) for s in (-1, 1)] if pair else [segmental(0, z, 1.45, h, rise=0.5, n=4)]
    with k.use("brick"):
        panel(k, W, LEDGE, ops, 0.32, x=-W / 2)
    with k.use("white"):
        panel(k, W, WALL - LEDGE, up, 0.32, x=-W / 2, z=LEDGE)
    if k.lod == 0:
        for z, h in ROWS[3:]:
            if pair:
                a = B(-0.92 - 0.6, z, 0.92 + 0.6, z + h - 0.3).union(shapely.union_all([o[0] for o in up if abs(o[0].bounds[1] - z) < 0.1]))
                out = a.buffer(0.34, join_style="mitre", mitre_limit=1.5).simplify(0.02)
                with k.use("brick"):
                    poly_face(k, out.difference(shapely.union_all([o[0] for o in up])), -0.05)
            else:
                frame(k, next(o for o in up if abs(o[0].bounds[1] - z) < 0.1))
        with k.use("white"):                                          # white strips and panels in the brick of the lower storeys
            strips = [B(s * (W / 2 - 0.42) - 0.2, 5.6, s * (W / 2 - 0.42) + 0.2, 13.4) for s in (-1, 1)] + [B(-0.75, 9.75, 0.75, 10.95)] + ([] if door else [B(-0.8, 4.85, 0.8, 5.9)])
            for q in strips:
                poly_face(k, q, -0.012)
            if door:
                poly_face(k, segmental(0, 5.35, 4.0, 1.0, rise=0.9, n=8)[0], -0.03)
        for s in (-1, 1):
            chain(k, s * W / 2 * 0.985, 19.6, 23.6)
        flower(k, 0, 14.95, 0.55)
        if not pair:
            flower(k, -W / 2 + 0.0, 24.3, 0.45); flower(k, W / 2, 24.3, 0.45)
    if k.lod < 2:                                                     # wavy golden ledge
        n = 6 if k.lod == 0 else 2
        pts = [(-W / 2 + W * i / n, -0.14, LEDGE - 0.12 + 0.3 * math.sin(math.pi * i / n) ** 1.3) for i in range(n + 1)]
        with k.use("gold"):
            k.tube(pts, 0.17, 4 if k.lod == 0 else 3)
    if crested:
        stamp(k, crest, W, top, not pair, pair)


def pillar(k, top=28.5, r=0.62):
    """Brick pillar with eight sides, golden bees climbing up, beehive on top."""
    lo, hi = r + 0.16, r
    a = [math.radians(-180 + 45 * i + 22.5) for i in range(9)] if k.lod < 2 else [math.radians(x) for x in (-180, -90, 0)]
    def shell(z0, z1, q):
        P = [(q * math.cos(t), q * math.sin(t)) for t in a]
        quads(k, [[(*p, z0), (*s, z0), (*s, z1), (*p, z1)] for p, s in zip(P[:-1], P[1:])])
    with k.use("brick"):
        shell(0, LEDGE, lo); shell(LEDGE, top, hi)
        if k.lod < 2:
            k.prism([(hi * math.cos(t), hi * math.sin(t)) for t in (math.radians(45 * i + 22.5) for i in range(8))], VALLEY - 0.6, top, bottom=False)
    with k.use("stone"):
        if k.lod < 2:
            shell(0, 1.3, lo + 0.1)
    with k.use("gold"):
        if k.lod < 2:
            R = 0.42
            k.lathe([(0.4, top), (0.62, top), (0.62, top + 0.12), (0.4, top + 0.2), (0.46, top + 0.3), (R + 0.06, top + 0.5), (R, top + 0.62), (R + 0.04, top + 0.8), (R - 0.06, top + 0.95), (R - 0.05, top + 1.1), (R - 0.18, top + 1.25), (0.1, top + 1.45), (0, top + 1.5)]
                    if k.lod == 0 else [(0.5, top), (0.5, top + 0.9), (0, top + 1.5)], 8 if k.lod == 0 else 5, crease=70)
        if k.lod == 0:
            for t in (-112.5, -67.5):
                c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
                q = hi * math.cos(math.radians(22.5))
                for j in range(9):
                    z = 18.5 + j * 0.82
                    p = lambda u, v, d: ((q + d) * c - u * s, (q + d) * s + u * c, z + v)
                    apex = p(0, 0.02, 0.1)
                    tris(k, [[p(-0.11, -0.12, 0), p(0.11, -0.12, 0), apex], [p(0.11, -0.12, 0), p(0.0, 0.17, 0), apex], [p(0.0, 0.17, 0), p(-0.11, -0.12, 0), apex]])


def gable(k):
    """The great gable over the entrance, 18.9 m wide: three fields between four pillars, stepped waves of gold down to the sides."""
    half = [(0, 36.4), (0.75, 36.3), (1.25, 35.7), (1.05, 35.1), (1.3, 34.6), (1.95, 34.2), (2.35, 33.6), (3.15, 33.4), (3.85, 33.7), (4.35, 33.1), (4.45, 32.0), (5.2, 31.5), (5.45, 30.4), (6.25, 29.9), (6.6, 28.9), (7.5, 28.6), (7.9, 27.6), (8.6, 26.9), (9.45, 26.7)]
    line = [(-x, z) for x, z in half[::-1][:-1]] + half
    p = Polygon([(-P2, WALL)] + line + [(P2, WALL)])
    with k.use("white"):
        poly_face(k, p, 0); poly_face(k, p, 0.5, flip=True)
    if k.lod == 2:
        return
    with k.use("gold"):
        band = LineString(line).buffer(0.2, cap_style="flat", join_style="mitre", mitre_limit=2).simplify(0.03 if k.lod == 0 else 0.15)
        plate2(k, band, -0.25, 0.65, back=True)
        if k.lod == 0:
            k.lathe([(0.12, 36.5), (0.2, 36.7), (0.4, 37.0), (0.14, 37.15), (0, 37.2)], 7, 0, 0.2, crease=60)
            for s in (-1, 1):
                for x, z, r in ((4.75, 33.0, 0.42), (5.85, 31.3, 0.42), (7.05, 29.8, 0.42), (8.35, 28.0, 0.5), (2.0, 35.2, 0.45), (2.62, 34.55, 0.4)):
                    c = Point(s * x, z)
                    ring = c.buffer(r, quad_segs=3).difference(c.buffer(r * 0.52, quad_segs=3))
                    plate2(k, ring, -0.05, 0.25, back=True)
    if k.lod:
        return
    ovals = [stretch(round_(x, z, 0.5, n=12)[0], 0.8, 1.3) for x, z in ((0, 32.6), (-6.3, 26.9), (6.3, 26.9))]
    with k.use("shade"):
        for o in ovals:
            poly_face(k, o, -0.02)
    with k.use("brick"):
        for o in ovals:
            poly_face(k, o.buffer(0.24).difference(o), -0.05)
        inner = p.buffer(-0.3).difference(p.buffer(-0.62)).intersection(B(-20, WALL + 0.5, 20, 40))
        for q in shapely.get_parts(inner):
            if q.area > 0.05:
                poly_face(k, q.simplify(0.05), -0.03)
        f = Polygon([(-1.4, 30.9), (-1.1, 30.4), (-1.7, 29.2), (-1.3, 27.4), (-0.6, 26.6), (0, 26.4), (0.6, 26.6), (1.3, 27.4), (1.7, 29.2), (1.1, 30.4), (1.4, 30.9), (0, 31.4)])
        poly_face(k, f.difference(f.buffer(-0.3)), -0.04)
    for x, z, s in ((-2.35, 30.6, 1.0), (2.35, 30.6, 1.0), (-4.3, 29.2, 1.0), (4.3, 29.2, 1.0), (0, 33.6, 0.75), (-6.3, 28.0, 0.6), (6.3, 28.0, 0.6)):
        flower(k, x, z, s)
    with k.use("red"):                                                # coat of arms
        poly_face(k, Polygon([(-0.55, 28.9), (0.55, 28.9), (0.55, 28.0), (0, 27.35), (-0.55, 28.0)]), -0.07)
    with k.use("blue"):
        poly_face(k, B(-0.45, 28.4, 0.0, 28.8), -0.09); poly_face(k, B(0.0, 27.95, 0.4, 28.35), -0.09)
    with k.use("gold"):
        poly_face(k, Polygon([(-0.45, 28.95), (0.45, 28.95), (0.5, 29.35), (0, 29.6), (-0.5, 29.35)]), -0.08)


def front(k):
    """Front to Hold utca, half x > 0."""
    W = (P1 - P2) / 5
    for i in range(5):
        with k.at(P2 + (i + 0.5) * W, YF):
            stamp(k, axis, round(W, 3), False, 29.4 if i % 2 else 28.5)
    with k.at((P1 + HX) / 2, YF):
        stamp(k, axis, round(HX - P1, 3), True, 31.0)
    with k.at((P2 + P3) / 2, YF):
        stamp(k, axis, round(P2 - P3, 3), True, 31.0, False, False)
    for x, t in ((P1, 28.5), (P2, 28.7), (P3, 34.8), (HX - 0.12, 28.5)):
        with k.at(x, YF + (0.1 if x < HX - 1 else 0.12)):
            stamp(k, pillar, t)
    for x in (P3 + 1.0,):                                             # iron lantern beside the gate
        with k.at(x - 0.9, YF - 1.35, 4.2):
            with k.use("iron"):
                if k.lod < 2:
                    k.beam((0, 0.6, 1.2), (0, -0.1, 1.2), 0.06, 0.06); k.lathe([(0.26, 0.85), (0.05, 1.2)], 6, crease=20); k.lathe([(0.03, -0.2), (0.16, 0.05)], 6, crease=20)
            with k.use("lamp"):
                k.lathe([(0.14, 0.05), (0.22, 0.85)], 6, crease=20)
            k.lamp(0, -0.1, 0.4, 14)
    k.flood(16, YF - 5, 0.3, 9, (0, 1))


def side(k):
    """Front to Kiss Erno utca or Perczel Mor utca (x > 0)."""
    with k.along((HX, YF), (HX, YB)) as L:
        s0, s1 = SY[0] - YF, SY[1] - YF
        W = (s1 - s0) / 9
        with k.at(s0 / 2):
            stamp(k, axis, round(s0, 3), True, 31.0)
        for i in range(9):
            with k.at(s0 + (i + 0.5) * W):
                stamp(k, axis, round(W, 3), False, 28.5 if i % 2 else 29.4)
        with k.at((s1 + L) / 2):
            stamp(k, axis, round(L - s1, 3), False, 29.4)
        for x in (s0, s1):
            with k.at(x, 0.1):
                stamp(k, pillar)


# ---- roof ---------------------------------------------------------------------------------------------------------------------------------

def figures(k, L, H, n=None):
    """Yellow, purple and blue tiles on a slope of length L (along x) and height H (along the slope, z here), after photograph 07; the plates lie 2 cm above the tiles.
    Every 4.7 m the same picture: a dormer in the middle, a beast's head with two blue eyes on each side of it, a snake between two pictures; a garland joins them under
    the ridge. Drawn in the plane y = 0 of the current frame, z up the slope."""
    if k.lod == 2:
        return
    n = n or max(1, round(L / 4.7))
    w, top, near = L / n, H - 1.15, k.lod == 0
    lift = 0.02 if near else 0.09
    Y, P, U = [], [], []
    def poly(kind, x, z, pts):
        kind.append([(x + a, z + b) for a, b in pts])
    def diamond(kind, x, z, a, b):
        poly(kind, x, z, [(-a, 0), (0, -b), (a, 0), (0, b)])
    def line(a, b, t=0.13):
        (x0, z0), (x1, z1) = sorted((a, b))
        Y.append([(x0, z0 - t), (x1, z1 - t), (x1, z1 + t), (x0, z0 + t)])
    def head(x):
        diamond(Y, x, top - 0.45, 0.26, 0.5)
        for s in (-1, 1):                                             # open neck of two loops
            line((x, top - 0.85), (x + s * 0.3, top - 1.25), 0.11); line((x + s * 0.3, top - 1.25), (x, top - 1.65), 0.11)
        poly(Y, x, top - 2.0, [(-0.34, 0.35), (-0.42, 0), (-0.72, -1.35), (-0.4, -1.95), (0.4, -1.95), (0.72, -1.35), (0.42, 0), (0.34, 0.35)])
        poly(P, x, top - 2.0, [(-0.26, 0.02), (-0.52, -1.25), (-0.26, -1.6), (0.26, -1.6), (0.52, -1.25), (0.26, 0.02)])
        diamond(Y, x, top - 4.6, 0.24, 0.6)
        if near:
            for s in (-1, 1):
                diamond(U, x + s * 0.21, top - 2.85, 0.14, 0.26)
            diamond(U, x, top - 4.6, 0.1, 0.17)
    def snake(x):
        for z, a, b in ((1.35, 0.22, 0.5), (2.35, 0.32, 0.55), (3.3, 0.2, 0.5), (4.6, 0.42, 0.95)):
            diamond(Y, x, top - z, a, b)
        diamond(P, x, top - 2.35, 0.18, 0.32)
        if near:
            for dx, z in ((0, 1.35), (0, 3.3), (0, 4.15), (-0.16, 4.6), (0.16, 4.6), (0, 5.05)):
                diamond(U, x + dx, top - z, 0.09, 0.16)
    for i in range(n):
        c, h, m = (i + 0.5) * w, 0.27 * w, 0.23 * w
        for s in (-1, 1):
            head(c + s * h)
            line((c + s * h, top - 0.35), (c + s * h * 0.45, top - 0.35)); line((c + s * h * 0.45, top - 0.35), (c, top - 1.0))        # garland over the dormer
            line((c + s * h, top - 0.35), (c + s * (h + m * 0.45), top - 0.35)); line((c + s * (h + m * 0.45), top - 0.35), (c + s * (h + m), top - 0.95))
        diamond(Y, c, top - 4.75, 0.34, 0.85)
        if near:
            for dx, z in ((0, 4.4), (-0.13, 4.75), (0.13, 4.75), (0, 5.1)):
                diamond(U, c + dx, top - z, 0.09, 0.16)
        if i:
            snake(i * w)
    for name, q, up in (("yellow", Y, 1), ("purple", P, 2), ("blue", U, 3)):
        q = [f for f in q if min(z for _, z in f) > 0.05 and min(x for x, _ in f) > 0 and max(x for x, _ in f) < L]
        with k.use(name):
            for f in q:
                k.face([(x, -lift * up, z) for x, z in f])


def eye(k):
    """Golden dormer like an open mouth; stands on a slope, looks to -y."""
    if k.lod == 2:
        return
    n = 9 if k.lod == 0 else 5
    with k.use("gold"), k.at(pitch=-90):
        k.lathe([(0.3, 0.05), (0.42, -0.04), (0.56, 0.05), (0.56, 0.9)], n, crease=50)
    with k.use("shade"):
        poly_face(k, round_(0, 0, 0.34, n=n)[0], 0.0)
    if k.lod == 0:
        with k.use("gold"):
            for s in (-1, 1):
                tris(k, [[(s * 0.15, 0.1, 0.5), (s * 0.5, 0.1, 0.35), (s * 0.55, 0.0, 0.85)][::s], [(s * 0.15, 0.1, 0.5), (s * 0.5, 0.1, 0.35), (s * 0.55, 0.0, 0.85)][::-s]])


def tiled(k, a, b, d, dormers=0, plain=False):
    """Slope from the eave a-b up to the ridge, with figures, a red-brown strip and a golden cresting."""
    h = RIDGE - EAVE
    s = math.hypot(d, h)
    L = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    up = lambda x, t, o=0.0: (a[0] + ux * x - uy * d * t + uy * o, a[1] + uy * x + ux * d * t - ux * o, EAVE + h * t + o * 0.6)
    top = 1 - 1.0 / s
    with k.use("green"):
        k.face([up(0, 0), up(L, 0), up(L, top), up(0, top)], uv=[(0, 0), (L, 0), (L, s * top), (0, s * top)])
    with k.use("ridge"):
        k.face([up(0, top), up(L, top), up(L, 1), up(0, 1)], uv=[(0, 0), (L, 0), (L, 1), (0, 1)])
    if plain:
        return
    pitch = -math.degrees(math.atan2(d, h))
    with k.along(a, b, EAVE), k.at(pitch=pitch):
        figures(k, L, s)
    for i in range(dormers):
        x = L * (i + 0.5) / dormers
        t = 0.5
        with k.along(a, b), k.at(x, d * t - 0.45, EAVE + h * t + 0.35):
            stamp(k, eye)
    ridge_crest(k, up(0, 1), up(L, 1))


def ridge_crest(k, a, b):
    """Row of golden loops on a ridge."""
    if k.lod == 2:
        return
    with k.along(a[:2], b[:2], a[2]) as L, k.use("gold"):
        k.box(L, 0.35, 0.18, L / 2, 0)
        if k.lod == 0:
            n = round(L / 0.95)
            for i in range(n):
                c = Point(L * (i + 0.5) / n, 0.42)
                q = c.buffer(0.36, quad_segs=2).difference(c.buffer(0.2, quad_segs=2)).intersection(B(-1, 0.15, L + 1, 2))
                poly_face(k, q, -0.004); poly_face(k, q, 0.004, flip=True)


def spire(k, levels, crown):
    """Concave four-sided tiled roof: levels = (half width x, half width y, z); golden ribs with curls on the four edges, golden crown on top."""
    for (a, b, z), (c, d, w) in zip(levels[:-1], levels[1:]):
        P = [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]
        Q = [(-c, -d, w), (c, -d, w), (c, d, w), (-c, d, w)]
        with k.use("green"):
            for i in range(4):
                j = (i + 1) % 4
                wide, narrow = math.dist(P[i], P[j]), math.dist(Q[i], Q[j])
                s = math.hypot(w - z, (b - d) if i % 2 == 0 else (a - c))
                k.face([P[i], P[j], Q[j], Q[i]], uv=[(-wide / 2, 0), (wide / 2, 0), (narrow / 2, s), (-narrow / 2, s)])
    if k.lod == 2:
        with k.use("gold"):
            a, b, z = levels[-1]
            k.pyramid(B(-a, -b, a, b), crown * 0.8, z)
        return
    with k.use("gold"):
        for sx in (-1, 1):
            for sy in (-1, 1):
                pts = [(sx * a, sy * b, z) for a, b, z in levels]
                k.tube(pts, 0.17 if k.lod == 0 else 0.2, 4 if k.lod == 0 else 3, caps=False)
                if k.lod == 0:
                    for (a, b, z), (c, d, w) in zip(levels[:-1], levels[1:]):
                        for t in (0.35, 0.85):
                            x, y, q = sx * (a + (c - a) * t), sy * (b + (d - b) * t), z + (w - z) * t
                            with k.at(x, y, q, yaw=math.degrees(math.atan2(sy * 1.0, sx * 1.0))):
                                o = Point(0.34, 0.14).buffer(0.34, quad_segs=2).difference(Point(0.4, 0.2).buffer(0.17, quad_segs=2))
                                poly_face(k, o, -0.004); poly_face(k, o, 0.004, flip=True)
        a, b, z = levels[-1]
        if crown > 3:                                                 # flower on a thin neck
            k.lathe([(a * 1.3, z - 0.3), (a * 0.9, z + 0.3), (0.2, z + 1.6), (0.12, z + 2.4), (0.26, z + 2.6), (0.08, z + 2.9)], 8 if k.lod == 0 else 4, crease=40)
            for i in range(4 if k.lod == 0 else 2):
                with k.at(0, 0, z + 2.8, yaw=(45 if k.lod == 0 else 90) * i):
                    o = Polygon([(-0.1, 0), (0.1, 0), (0.18, 0.9), (0.75, 1.25), (0.95, 1.05), (0.85, 1.55), (0.3, 1.45), (0.1, 1.9), (-0.1, 1.9), (-0.3, 1.45), (-0.85, 1.55), (-0.95, 1.05), (-0.75, 1.25), (-0.18, 0.9)])
                    poly_face(k, o, -0.004); poly_face(k, o, 0.004, flip=True)
        else:                                                         # open crown of the middle tower
            sweep(k, [(0.12, -0.6), (0.18, 0.1), (0.04, 0.7), (0.1, 1.0), (-0.12, 1.0), (-0.12, 0)], [(-a, -b), (a, -b), (a, b), (-a, b)], True, z)
            horn = Polygon([(-0.35, 0.6), (0.12, 0.6), (0.2, 1.4), (0.75, 2.1), (1.15, 2.15), (0.95, 2.55), (0.35, 2.45), (-0.1, 1.8)])
            for i in range(4):
                with k.at(yaw=45 + 90 * i), k.at(math.hypot(a, b) - 0.1, 0, z):
                    plate2(k, horn, -0.12, 0.12, back=True)
            for s in (-1, 1):
                o = Point(0, z + 2.0).buffer(0.62, quad_segs=3).difference(Point(0, z + 2.0).buffer(0.4, quad_segs=3))
                with k.at(0, s * b * 0.6):
                    poly_face(k, o, -0.004); poly_face(k, o, 0.004, flip=True)
    if k.lod < 2:
        with k.use("iron"):
            k.box(0.05, 0.05, 3.5, 0.55, 0.3, levels[-1][2])


def roofs(k):
    a, r = 1.1, RD - 1.1                                              # the slopes begin 1.1 m behind the crest
    xe, ye = HX - a, YF + a
    xr, yr = HX - RD, YF + RD
    with k.use("sheet"):
        k.flat(B(-HX + 0.4, YF + 0.4, HX - 0.4, YB - 0.05).difference(COURT), EAVE - 0.02)
    mid = 7.4                                                         # half width of the middle tower at its foot
    for s in k.mirrored("x"):
        tiled(k, (mid, ye), (xr, ye), r, 4)
        tiled(k, (xe, yr), (xe, YB - RD), r, 5)
        tiled(k, (xr, -5.9), (mid, -5.9), -5.9 - yr, plain=True)      # inner slopes
        tiled(k, (20.6, YB - RD), (20.6, yr), xr - 20.6, plain=True)
        with k.use("green"):                                          # corner between the two slopes, hip at the far end
            k.face([(xr, ye, EAVE), (xe, ye, EAVE), (xr, yr, RIDGE)]); k.face([(xe, ye, EAVE), (xe, yr, EAVE), (xr, yr, RIDGE)])
            k.face([(xe, YB - RD, EAVE), (xe, YB - 0.4, EAVE), (xr, YB - RD, RIDGE)])
            k.face([(xe, YB - 0.4, EAVE), (20.6, YB - 0.4, EAVE), (xr, YB - RD, RIDGE)]); k.face([(20.6, YB - 0.4, EAVE), (20.6, YB - RD, EAVE), (xr, YB - RD, RIDGE)])
        with k.use("gold"):
            if k.lod < 2:
                k.tube([(xe, ye, EAVE), (xr, yr, RIDGE)], 0.16, 4, caps=False); k.tube([(xe, YB - 0.4, EAVE), (xr, YB - RD, RIDGE)], 0.16, 4, caps=False)
        with k.at(xr, yr):
            stamp(k, spire, ((2.75, 2.75, 31.6), (1.75, 1.75, 33.6), (1.0, 1.0, 35.3), (0.45, 0.45, 36.8)), 4.7)
            for i in range(4):
                with k.at(yaw=90 * i), k.at(0, -1.45, 34.4):
                    stamp(k, eye)
    with k.at(0, (ye - 5.9) / 2):
        b = (-5.9 - ye) / 2
        stamp(k, spire, ((mid, b, EAVE), (4.9, 4.4, 31.0), (3.0, 2.7, 35.2), (1.75, 1.6, 38.4), (1.05, 1.0, 40.7)), 2.6)
        for i in range(4):
            with k.at(yaw=90 * i), k.at(0, -2.35 if i % 2 == 0 else -2.6, 36.9):
                stamp(k, eye)
        if k.lod == 0:                                                # figures on the faces of the tower
            for i, (w0, w1, d0, d1) in enumerate(((mid, 4.9, b, 4.4), (b, 4.4, mid, 4.9), (mid, 4.9, b, 4.4), (b, 4.4, mid, 4.9))):
                h, run = 31.0 - EAVE, d0 - d1
                with k.at(yaw=90 * i), k.at(0, -d0, EAVE), k.at(pitch=-math.degrees(math.atan2(run, h))), k.at(-w1):
                    figures(k, 2 * w1, math.hypot(h, run) + 1.0)
            for i, (d0, d1) in enumerate(((4.4, 2.7), (4.9, 3.0), (4.4, 2.7), (4.9, 3.0))):
                h, run = 4.2, d0 - d1
                with k.at(yaw=90 * i), k.at(0, -d0, 31.0), k.at(pitch=-math.degrees(math.atan2(run, h))), k.at(-1.95):
                    figures(k, 3.9, math.hypot(h, run) + 1.0)
    # north and south wings at the back: a flat roof over the hall of the bank
    with k.use("sheet"):
        k.box(38, 9.5, 1.2, 0.8, 14.2, EAVE - 0.02)


def build(k):
    materials(k)
    for _ in k.mirrored("x"):
        front(k)
        side(k)
    with k.at(0, YF):
        stamp(k, axis, round(2 * P3, 3), True, 31.0, True, False)
        gable(k)
        if k.lod < 2:
            with k.use("stone"):
                k.box(5.2, 1.6, 0.15, 0, -0.8); k.box(4.4, 0.9, 0.15, 0, -0.45, 0.15)
    with k.use("stone"):                                              # plinth of blocks with a sloping top
        for s in k.mirrored("x"):
            sweep(k, [(0.18, -1.0), (0.18, 1.0), (0.0, 1.3)], [(1.9, YF), (HX, YF), (HX, YB)], False)
    roofs(k)
    with k.use("plaster"):
        with k.along((HX, YB), (-HX, YB)) as L:
            k.wall(L, EAVE)
    q = [(-18.5, -5.5), (-18.5, 8.4), (20.2, 8.4), (20.2, -5.5)]
    for a, b in zip(q, q[1:] + q[:1]):
        with k.along(a, b) as L:
            with k.use("plaster"):
                k.wall(L, EAVE)
            if k.lod < 2:
                n = int(L / 3.3)
                with k.use("glass"):
                    for i in range(n):
                        for z, h in ROWS:
                            poly_face(k, rect((i + 0.5) * L / n, z, 1.5, h)[0], -0.05, aux=k.rng.random())
    with k.use("sheet"):                                              # glass roof of the banking hall, drawn as metal
        k.hip_roof(COURT, 2.0, 5.0)
    k.lamp(0, YF - 1.5, 3.8, 16)


VIEWS = {"p01": ((-62.4, -61.1, 36.5), (-6.1, 21.0, 26.9), 45), "p09": ((-24, -48, 37.5), (-1, -14, 32), 48), "front": ((0, -42, 1.7), (0, -19, 17), 70), "p12": ((14, -34, 10), (14, -19, 23), 40), "air": ((60, -70, 62), (0, 0, 20), 45)}


def main(argv):
    write("postal_savings_bank", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r11846"],
           info={"name": "Postal Savings Bank", "local": "Postatakarékpénztár", "year": 1901, "by": "Ödön Lechner, Sándor Baumgarten"})


if __name__ == "__main__":
    main(sys.argv[1:])
