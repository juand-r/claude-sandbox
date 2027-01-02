"""Church of Saint Joseph, Budapest, Horvath Mihaly ter: white front with a gable between two towers with clocks and dark domes, long nave with a gabled side portal on each side, choir between two sacristies.

Looked up: outline, year and architect from OpenStreetMap (see docs/sources/known_lipot.md). The outline of the map is too narrow and too short at the front:
the aerial photograph of 2016 shows the feet of the walls 12.5 m from the axis (map 9.6) and 3.1 m further out, and the photographs agree with it.
Measured: front and towers in a photograph of 2022 (state after the repair) with the width from the aerial photograph; left and right side agree within 0.2 m; side, eaves and roofs in two older photographs, within about 0.7 m.
Guessed: reliefs, the far side of the choir, roof colour after the repair.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_14 as s14  # noqa: E402
import shared_known_carved as cv  # noqa: E402
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FOOT, Row, arch, cross, disc, g8, lv, pane  # noqa: E402

E, N, FRONT, GROUND = 2639.44, -899.84, 264.7, 104.08 + 0.12              # origin in the middle of the real front line
H, D = 12.5, 6.8                                                          # half width and depth of the front block
R, P = 6.65, 0.8                                                          # middle part: half width, how far it stands out
TOP = 22.2                                                                # upper edge of the main cornice
A, AY = 12.3, 0.15                                                        # upper block: half width, front plane
INNER = 5.9                                                               # inner sides of the tower bases
BASE = 26.8                                                               # upper edge of its cornice
XT, YT, T = 9.1, 3.35, 2.96                                               # axes of the towers, half width of the belfries
W, NAVE_END = 11.05, 44.1                                                 # nave
EAVE, RIDGE = 19.0, 27.2
ARM, Y1, Y2 = 14.2, 22.1, 33.9                                            # side portals
CHOIR, END, CHOIR_RIDGE = 6.7, 53.1, 24.0
SAC, SY, SAC_TOP = 13.7, 43.9, 8.9                                        # sacristies: outer wall, front, roof
CLOCK = 35.9
WHITE = "#e2dfd8"
CLEAN = 0.7                                                                # roughness: up to 0.7 the shader adds no streaks and soot; the church is freshly white since 2020 (photographs of 2022)


def materials(k):
    k.material("wall", WHITE, vary=0.03, rough=CLEAN)
    k.material("trim", s.shade(WHITE, 1.05), vary=0.03, rough=CLEAN)
    k.material("stone", "#bdb3a2", vary=0.06, rough=CLEAN)
    k.material("carved", s.shade(WHITE, 1.0), pattern="scales", size=(0.24, 0.26), vary=0.08, rough=CLEAN)
    k.material("dentil", s.shade(WHITE, 1.02), pattern="lattice", size=(0.3, 1000.0), line=0.17, rough=CLEAN)
    k.material("fine dentil", s.shade(WHITE, 1.02), pattern="lattice", size=(0.19, 1000.0), line=0.11, rough=CLEAN)
    s.balusters_material(k, s.shade(WHITE, 1.03), step=0.42, bar=0.24)
    k.material("figure", "#b3a898", rough=0.85, vary=0.08)
    k.material("patina", "#a6b0a2", rough=0.8, vary=0.1)
    k.material("dome", "#3c312b", rough=0.75, metal=0.08, pattern="seams", size=(0.55, 6.0), vary=0.06)
    k.material("roof", "#645c57", rough=0.75, pattern="tiles", size=(0.32, 0.3), vary=0.12)
    k.material("cast", "#3a3a3c", rough=0.6, pattern="scales", size=(0.3, 0.3), vary=0.1)
    k.material("glass", "#30363a", rough=0.15, kind="window", pattern="panes", size=(0.5, 0.78), color2="#55534e", line=0.05, lit=0.25)
    k.material("louver", "#553d37", rough=0.7, pattern="rustic", size=(9.0, 0.15), line=0.045, strength=1.0, vary=0.03)
    k.material("iron", "#35343a", rough=0.5, metal=0.3, vary=0.08)
    k.material("dark", "#1a1817", rough=0.9)
    k.material("dial", "#eceef0", rough=0.5)
    k.material("marks", "#1d1f23", rough=0.5)
    k.material("gold", "#dcb040", rough=0.35, metal=0.7)
    k.material("door", "#44291d", rough=0.5, vary=0.08)
    k.material("pipe", "#77716a", rough=0.5, metal=0.3)
    s.rows_material(k, WHITE)


ION = cv.ionic(1.28, 0.33)
FRIEZE = [*cv.put(cv.shield(0.5, 0.55, 0.06), 0, 0), *cv.both([*cv.put(cv.tendril(1.35, 0.05, 0.045, 0.2), 0.3, -0.05), *cv.put(cv.leaves(0.34, 3, 110), 1.8, 0.05, turn=-80)])]
CONSOLE = [*cv.both(cv.put(cv.scroll(0.27, 1.4, 0.08, -1), 0.44, -0.36)), *cv.put(cv.leaves(0.75, 5, 120), 0, -0.45, turn=180), *cv.put(cv.bunch(1.15, 0.15, 5), 0, -0.8), ("cap", -0.55, -0.12, -0.08, 0.55, -0.12, -0.08, 0.1, 0.1)]     # its top is at z = 0
BRACKET = [*cv.put(cv.scroll(0.15, 1.2, 0.055), 0, -0.18, 1.0, -0.12), ("cap", 0, -0.18, -0.35, 0, -0.08, -1.0, 0.13, 0.1), *cv.put(cv.bunch(0.7, 0.1, 4), 0, -1.05)]
TOPPING = [*cv.put(cv.shell(0.42, 5), 0, 0.1), *cv.both([*cv.put(cv.scroll(0.2, 1.2, 0.065), 0.62, 0.2), *cv.put(cv.leaves(0.3, 3, 110), 0.95, 0.05, turn=-60)])]
LEAF = [*cv.put(cv.leaves(0.72, 5, 150), 0, 0.1), *cv.both(cv.put(cv.scroll(0.2, 1.1, 0.07), 0.28, 0.16))]
CROWN = [*cv.put(cv.shell(0.55, 7, 220), 0, 1.06), *cv.put(cv.head(), 0, 1.02, 0.36, -0.16), ("cap", 0, -0.02, 0.15, 0, -0.06, 0.85, 0.34, 0.24), *cv.both([*cv.put(cv.leaves(0.5, 3, 80), 0.22, 0.85, turn=-65), *cv.put(cv.scroll(0.33, 1.5, 0.1, -1), 0.42, 0.34, 1.0, -0.1),
         *cv.put(cv.leaves(0.46, 4, 130), 0.95, 0.02, turn=-20), *cv.put(cv.scroll(0.2, 1.3, 0.07), 1.25, -0.12), *cv.put(cv.leaves(0.38, 4, 140), 1.62, -0.42, turn=-45)])]                          # dark ornament on the gable, z = 0 at its point
STATUES = {"joseph": cv.saint("child", "", True, -1), "bishop": cv.saint("bless", "mitre", True, 1), "queen": cv.saint("book", "crown", False, -1)}
NUMERALS = ("I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII")
STROKES = {"I": (0.26, ((0.13, 0, 0.13, 1),)), "V": (0.62, ((0.03, 1, 0.31, 0), (0.31, 0, 0.59, 1))), "X": (0.62, ((0.03, 0, 0.59, 1), (0.03, 1, 0.59, 0)))}        # width and lines (x, z, x, z) of a figure 1 m high


def clock(k, z, r, y, hour=5.92):
    """Clock with Roman figures whose feet point to the middle; farther away the simple one of the kit."""
    if k.lod:
        return s14.clock(k, 0, z, r, y - 0.79, "dial", "marks", hour)
    q, h = [], 0.27 * r
    for i, text in enumerate(NUMERALS, 1):
        a = math.radians(90 - 30 * i)
        x = -sum(STROKES[c][0] for c in text) / 2
        for c in text:
            for x0, z0, x1, z1 in STROKES[c][1]:
                p = [(x + u, v) for u, v in ((x0 - 0.07, z0), (x0 + 0.07, z0), (x1 + 0.07, z1), (x1 - 0.07, z1))]
                p = [((0.64 * r + v * h) * math.cos(a) + u * h * math.sin(a), (0.64 * r + v * h) * math.sin(a) - u * h * math.cos(a)) for u, v in (p if z1 > z0 else p[::-1])]
                q.append([(u, y - 0.06, z + v) for u, v in p])
            x += STROKES[c][0]
    for ln, w, t in ((0.5, 0.07, hour / 12), (0.82, 0.05, hour % 1)):
        a = math.pi / 2 - 2 * math.pi * t
        q.append([(u * math.cos(a) - v * math.sin(a), y - 0.09, z + u * math.sin(a) + v * math.cos(a)) for u, v in ((-r * 0.12, -r * w), (r * ln, -r * w * 0.5), (r * ln, r * w * 0.5), (-r * 0.12, r * w))])
    with k.nocollide():
        with k.use("dial"):
            lv.poly_face(k, disc(0, z, r, 20), y - 0.03)
        with k.use("marks"):
            lv.quads(k, q)
            for a, b in ((0.95, 1.02), (0.57, 0.6)):                          # rings at the edge and inside the figures
                t = np.linspace(0, 2 * math.pi, 21)
                lv.quads(k, [[(r * u * math.cos(g), y - 0.045, z + r * u * math.sin(g)) for u, g in ((a, t0), (b, t0), (b, t1), (a, t1))] for t0, t1 in zip(t[:-1], t[1:])])


def saint(k, name, h, x, y, z, tris):
    """Statue h metres high; from level 1 on the simple one of the kit."""
    with k.use("figure"):
        if k.lod == 0:
            cv.carve(k, STATUES[name], tris, "figure", x, z, y, h, wall=9)
        else:
            with k.nocollide():
                k.statue(h, "robe", x, y, z, tris=110)


def staff(k, a, b, top):
    """Thin staff with a gilded end: lily or curl."""
    if k.lod:
        return
    with k.use("patina"), k.nocollide():
        k.beam(a, b, 0.05)
    x, y, z = b
    with k.use("gold"), k.nocollide():
        if top == "lily":
            lv.tris(k, [[(x - 0.03, y - 0.02, z), (x + 0.03, y - 0.02, z), (x + 0.36 * math.cos(t), y - 0.06, z + 0.1 + 0.36 * math.sin(t))] for t in np.radians((15, 50, 90, 130, 165))])
            lv.tris(k, [[(x + 0.27 * math.cos(t) - 0.07, y - 0.07, z + 0.1 + 0.3 * math.sin(t)), (x + 0.27 * math.cos(t) + 0.07, y - 0.07, z + 0.1 + 0.3 * math.sin(t)), (x + 0.42 * math.cos(t), y - 0.07, z + 0.1 + 0.42 * math.sin(t))] for t in np.radians((15, 50, 90, 130, 165))])
        else:
            p = [(x + 0.16 * (1 - i / 11) * math.cos(t), z + 0.2 + 0.16 * (1 - i / 11) * math.sin(t)) for i, t in enumerate(np.linspace(-1.5, 6.5, 9))]
            for u, v in zip(p[:-1], p[1:]):
                k.beam((u[0], y, u[1]), (v[0], y, v[1]), 0.04)


def segment_head(x, z0, w, top, rise=0.35):
    """Opening with a flat arch."""
    return s.segmental(x, z0, w, top - z0, rise, "window", 4)[0]


def capital(k, x, w, z0, z1, d):
    """Head of a pilaster with two volutes."""
    if k.lod:
        return s.slab(k, x - w / 2 - 0.1, x + w / 2 + 0.1, z0, z1, d + 0.1, top=False)
    h = z1 - z0
    with k.use("trim"):
        s.slab(k, x - w / 2 - 0.02, x + w / 2 + 0.02, z0, z1 - h * 0.14, d + 0.02, top=False)
        s.slab(k, x - w / 2 - 0.14, x + w / 2 + 0.14, z1 - h * 0.14, z1, d + 0.2)
    cv.carve(k, ION, 170, "trim", x, z0, -d - 0.02, h)


def pilaster(k, x, w, z0, z1, d, cap):
    if k.lod == 2:
        return
    with k.use("trim"):
        s.slab(k, x - w / 2, x + w / 2, z0, z1 - cap, d, top=False, bottom=False)
        if k.lod == 0:
            s.slab(k, x - w / 2 - 0.1, x + w / 2 + 0.1, z0, z0 + 0.35, d + 0.1, bottom=False)
        capital(k, x, w, z1 - cap, z1, d)


def rays(k, x, z, r0, lengths, y=0.0, w=0.09):
    """Gilded rays; lengths: angle in degrees and length."""
    with k.use("gold"), k.nocollide():
        lv.tris(k, [[(x + r0 * math.cos(t) + w * math.sin(t), y, z + r0 * math.sin(t) - w * math.cos(t)), (x + b * math.cos(t), y, z + b * math.sin(t)), (x + r0 * math.cos(t) - w * math.sin(t), y, z + r0 * math.sin(t) + w * math.cos(t))]
                    for a, b in lengths for t in [math.radians(a)]])


def broken_hood(k, z, w, d, h, rise, gap):
    """Flat arch over a door which is open in the middle; gap: half width of the opening."""
    s.slab(k, -w / 2, w / 2, z, z + h * 0.7, d)
    zz, th, n = z + h * 0.7, h * 0.7, 4 if k.lod == 0 else 2
    a = [(w / 2 * math.cos(t), rise * math.sin(t)) for t in np.linspace(0, math.acos(gap / (w / 2)), n + 1)]
    for q in (-1, 1):
        f = []
        for (x0, u0), (x1, u1) in zip(a[:-1], a[1:]):
            f += [[(q * x1, -d, zz + u1), (q * x0, -d, zz + u0), (q * x0, -d, zz + u0 + th), (q * x1, -d, zz + u1 + th)], [(q * x0, -d, zz + u0 + th), (q * x0, 0, zz + u0 + th), (q * x1, 0, zz + u1 + th), (q * x1, -d, zz + u1 + th)], [(q * x1, -d, zz + u1), (q * x1, 0, zz + u1), (q * x0, 0, zz + u0), (q * x0, -d, zz + u0)]]
        (xg, ug), (xe, _) = a[-1], a[0]
        f += [[(q * xg, 0, zz + ug), (q * xg, -d, zz + ug), (q * xg, -d, zz + ug + th), (q * xg, 0, zz + ug + th)], [(q * xe, -d, zz), (q * xe, 0, zz), (q * xe, 0, zz + th), (q * xe, -d, zz + th)]]
        lv.quads(k, [e[::q] for e in f])
        lv.poly_face(k, Polygon([(q * x, zz + u) for x, u in a] + [(q * gap, zz)]).buffer(0), -d * 0.35)
    k.box(2 * gap - 0.3, d * 0.8, rise * 0.75, 0, -d * 0.4, zz); k.box(2 * gap - 0.1, d * 0.9, 0.16, 0, -d * 0.45, zz + rise * 0.75, bottom=True)
    if k.lod == 0:
        g8.urn(k, 1.45, 0, -d * 0.45, zz + rise * 0.75 + 0.16)


def portal(k, door_w, door_h, col, foot, cap, top, rise, wings=0.0, round_head=False):
    """Portal of grey stone before a wall: two columns, entablature with a flat arch, at the sides pilasters (wings: their middle) with urns. The door is a hole in the wall."""
    c = col + 0.55                                                          # half width of the middle part
    e = wings + 0.45 if wings else c
    with k.use("stone"):
        if k.lod == 2:
            s.slab(k, -c, c, cap, top, 1.0)
            for q in (-1, 1):
                s.slab(k, *sorted((q * (door_w / 2 + 0.25), q * e)), FOOT, cap, 0.5, top=False, bottom=False)
            return
        for q in (-1, 1):
            k.box(0.8, 1.0, foot - FOOT, q * col, -0.5, FOOT)
            if k.lod == 0:
                k.lathe([(0.36, foot), (0.36, foot + 0.14), (0.27, foot + 0.3), (0.265, (foot + cap) / 2), (0.225, cap - 0.3), (0.3, cap - 0.22), (0.34, cap - 0.08)], 10, q * col, -0.6, crease=40)
                k.box(0.68, 0.68, 0.1, q * col, -0.6, cap - 0.1, bottom=True)
            else:
                k.box(0.45, 0.45, cap - foot, q * col, -0.6, foot, top=False)
            s.slab(k, q * col - 0.25, q * col + 0.25, foot, cap, 0.14, top=False, bottom=False)
            if wings:
                s.slab(k, q * wings - 0.42, q * wings + 0.42, FOOT, foot, 0.55, bottom=False)
                s.slab(k, q * wings - 0.31, q * wings + 0.31, foot, cap, 0.4, top=False, bottom=False)
                s.slab(k, *sorted((q * c, q * e)), cap, top - 0.5, 0.48)
                s.slab(k, *sorted((q * c, q * (e + 0.12))), top - 0.5, top, 0.8)
                if k.lod == 0:
                    s.slab(k, q * wings - 0.38, q * wings + 0.38, cap - 0.25, cap, 0.48, top=False)
                    g8.urn(k, 1.6, q * wings, -0.4, top)
        s.slab(k, -c, c, cap, top - 0.55, 0.95, top=False)
        if round_head:
            broken_hood(k, top - 0.6, 2 * c + 0.3, 1.22, 0.62, rise, 0.62)
        else:
            s.hood(k, 0, top - 0.6, 2 * c + 0.3, "segment", 1.22, 0.8, rise)
        if k.lod == 0:
            o = arch(0, 0.15, door_w, door_h, 10) if round_head else sbox(-door_w / 2, 0.15, door_w / 2, door_h)
            s.window_frame(k, o, 0.33, 0.14)
            if round_head:
                cv.carve(k, BRACKET, 60, "stone", 0, door_h + 0.3, -0.06, 0.55)
        k.box(2 * col + 0.9, 1.3, 0.15 + 0.6, 0, -0.62, -0.6)
    k.lamp(0, -1.5, cap - 0.6, 10)


def door(k, w, h, depth, round_head=False):
    """Hole with its reveal and the two leaves; the wall itself leaves the shape open."""
    o = arch(0, 0.15, w, h, 10 if k.lod == 0 else 6) if round_head else sbox(-w / 2, 0.15, w / 2, h)
    with k.use("wall"):
        lv.rim(k, o, 0, depth)
    pane(k, o, depth, "door")
    if k.lod == 0:
        split = h - w / 2 if round_head else h * 0.68
        pane(k, o.intersection(sbox(-w, split + 0.15, w, 20)), depth - 0.05, "cast")
        with k.use("door"):
            s.slab(k, -w / 2, w / 2, split - 0.12, split + 0.15, 0.12, y=depth); s.slab(k, -0.06, 0.06, 0.15, split - 0.12, 0.09, y=depth, top=False)
        for x0, x1 in ((-w / 2 + 0.04, -0.06), (0.06, w / 2 - 0.04)):
            s.leaf_of_door(k, x0, x1, 0.2, split - 0.15, ((0.0, 0.3), (0.32, 0.64), (0.66, 1.0)), 0.06, "door", depth)
    return o


# ---- front -------------------------------------------------------------------------------------------------------------------------------

def niche(k, x):
    """Niche with a statue on a console between a frame and a small cornice, wall frame."""
    o = arch(x, 11.9, 1.45, 15.9, 8)
    if k.lod == 0:
        with k.use("wall"):
            lv.rim(k, o, 0, 0.6); lv.poly_face(k, o, 0.6)
        with k.use("trim"):
            g8.relief(k, sbox(x - 1.32, 11.9, x + 1.32, 16.85).difference(arch(x, 11.8, 1.6, 15.97, 8)).buffer(0), 0.1)
            g8.relief(k, arch(x, 11.9, 2.1, 16.2, 8).difference(arch(x, 11.8, 1.6, 15.97, 8)).buffer(0), 0.16)
            s.slab(k, x - 1.4, x + 1.4, 11.55, 11.9, 0.38); s.slab(k, x - 1.6, x + 1.6, 17.0, 17.5, 0.42)
            k.box(0.7, 0.5, 0.5, x, 0.25, 11.9)
            s.slab(k, x - 1.3, x + 1.3, 16.85, 17.0, 0.24)
            for q in (-1, 1):
                g8.relief(k, disc(x + q * 1.02, 16.55, 0.13, 8), 0.16)
        cv.carve(k, CONSOLE, 240, "trim", x, 11.55)
        cv.carve(k, BRACKET, 60, "trim", x, 16.75, -0.1, 0.5)
    elif k.lod == 1:
        with k.use("trim"):
            s.slab(k, x - 1.6, x + 1.6, 17.0, 17.5, 0.42); s.slab(k, x - 1.4, x + 1.4, 11.55, 11.9, 0.38)
        with k.use("figure"):
            lv.poly_face(k, arch(x, 11.9, 1.3, 15.8, 4), -0.06)


def front_wall(k):
    path = [(-7.3, D), (-H, D), (-H, 0), (-R, 0), (-R, -P), (R, -P), (R, 0), (H, 0), (H, D), (7.3, D)]
    gate = sbox(-1.24, 0.15, 1.24, 5.7)
    window = segment_head(0, 10.85, 2.4, 16.35)
    for a, b in (((-H, 0), (-R, 0)), ((R, 0), (H, 0))):
        with k.along(a, b) as L:
            x = 9.15 - R if a[0] > 0 else H - 9.15
            with k.use("wall"):
                w = sbox(0, FOOT, L, TOP)
                lv.poly_face(k, w.difference(arch(x, 11.9, 1.45, 15.9, 8)) if k.lod == 0 else w, 0)
            niche(k, x)
            if k.lod == 0:
                name, q = ("queen", -1) if a[0] < 0 else ("bishop", 1)
                saint(k, name, 2.7, x, 0.16, 12.4, 620)
                staff(k, (x + q * 0.55, -0.16, 12.45), (x + q * 0.78, -0.18, 14.75 if q > 0 else 14.35), "curl" if q > 0 else "lily")
    with k.at(0, -P):
        with k.use("wall"):
            lv.poly_face(k, sbox(-R, FOOT, R, TOP).difference(gate).difference(window if k.lod == 0 else Polygon()), 0)
            for q in (-1, 1):
                lv.quads(k, [[(q * R, 0, FOOT), (q * R, P, FOOT), (q * R, P, TOP), (q * R, 0, TOP)][::q]])
        door(k, 2.48, 5.7, 0.55)
        portal(k, 2.48, 5.7, 2.05, 1.7, 6.65, 7.85, 1.1, wings=3.4)
        if k.lod == 0:
            with k.use("wall"):
                lv.rim(k, window, 0, 0.35)
            s.glazed(k, window, 0.35, "glass", 5, 0, 7)
            with k.use("trim"):
                s.window_frame(k, window, 0.62, 0.12)
                s.window_frame(k, segment_head(0, 10.85, 2.9, 16.62), 0.12, 0.17)
                s.slab(k, -2.25, 2.25, 10.25, 10.65, 0.35)
                s.hood(k, 0, 17.4, 5.1, d=0.62, h=0.55)
            for q in (-1, 1):
                cv.carve(k, BRACKET, 110, "trim", q * 1.76, 17.38, -0.1)
            cv.carve(k, BRACKET, 60, "trim", 0, 17.1, -0.1, 0.55)
            cv.carve(k, FRIEZE, 330, "trim", 0, 19.02)
        else:
            pane(k, sbox(-1.2, 10.85, 1.2, 16.2), -0.07, "glass")
            with k.use("trim"):
                s.hood(k, 0, 17.4, 5.1, d=0.62, h=0.55)
        for x in (-5.35, -3.3, 3.3, 5.35):
            pilaster(k, x, 1.2, 8.0, 19.5, 0.16, 1.0)
        with k.use("trim"):                                                  # gable
            s.hood(k, 0, TOP - 0.6, 2 * R + 1.75, "triangle", 0.92, 0.82, 2.55)
            t = TOP - 0.6 + 0.82 * 0.7 + (2.55 + 0.61 if k.lod == 0 else 2.55)
            z0 = t - 2.55
            for q in (-1, 1):
                lv.quads(k, [[(q * (R + 0.87), 0, z0), (q * (R + 0.87), P + AY, z0), (0, P + AY, t), (0, 0, t)][::q]])
            if k.lod:
                lv.quads(k, [[(q * (R + 0.87), -0.92, z0), (q * (R + 0.87), 0, z0), (0, 0, t), (0, -0.92, t)][::q] for q in (-1, 1)])
        if k.lod < 2:
            sun = [(84, 1.05), (90, 1.42), (96, 1.1)] + [(b, r) for a, r in ((66, 0.98), (33, 1.15), (39, 1.55), (45, 1.25), (20, 0.95), (1, 2.5), (-4, 3.0), (-9, 2.6), (-26, 0.9), (-33, 1.2), (-40, 0.95)) for b in (a, 180 - a)]
            rays(k, 0, 22.95, 0.45, sun if k.lod == 0 else [(6, 2.7), (174, 2.7), (45, 1.1), (90, 1.2), (135, 1.1)], -0.36 if k.lod == 0 else -0.95, 0.09 if k.lod == 0 else 0.16)
        if k.lod == 0:
            with k.use("gold"):
                lv.poly_face(k, disc(0, 22.95, 0.56, 14), -0.38)
            with k.use("trim"):
                lv.poly_face(k, disc(0, 22.95, 0.44, 14), -0.4)
            cv.carve(k, CROWN, 520, "iron", 0, 25.3, -0.5, wall=0.12)
            with k.use("marks"):                                               # sign of the saint on the disc
                lv.quads(k, [[(x0, -0.42, z0), (x1, -0.42, z0), (x1, -0.42, z1), (x0, -0.42, z1)] for x0, z0, x1, z1 in ((-0.03, 22.63, 0.03, 23.27), (-0.2, 22.92, 0.2, 22.97), (-0.2, 22.68, -0.14, 23.22), (0.14, 22.68, 0.2, 23.22))])
            slope = lambda x, d: 22.17 + 2.55 * (1 - abs(x) / 7.525) - d
            inside = sbox(-9, 22.2, 9, 30)
            with k.use("fine dentil"):                                        # the slopes of the gable carry smaller ones than the level cornice
                for d0, d1, y in ((0.0, 0.12, -0.72), (0.22, 0.38, -0.5)):
                    for q in (-1, 1):
                        lv.poly_face(k, Polygon([(0, slope(0, d1)), (q * 7.5, slope(7.5, d1)), (q * 7.5, slope(7.5, d0)), (0, slope(0, d0))]).buffer(0).intersection(inside), y)
            with k.use("gold"):
                for (x0, z0), (x1, z1) in (((-0.5, 7.92), (0.5, 7.92)), ((0.5, 7.92), (0, 8.5)), ((0, 8.5), (-0.5, 7.92))):       # eye of God: a triangle with rays
                    with k.nocollide():
                        k.beam((x0, -0.42, z0), (x1, -0.42, z1), 0.06)
            rays(k, 0, 8.05, 0.42, [(b, r) for a, r in ((3, 1.45), (12, 1.3), (22, 1.1), (34, 0.95), (48, 0.85), (64, 0.78)) for b in (a, 180 - a)], -0.4, 0.05)
        cross(k, 1.35, 0.36, 0, -0.65, 26.75 if k.lod == 0 else 25.3, 0.14) if k.lod < 2 else None
    # sides and back of the block
    with k.use("wall"):
        for q in k.mirrored():
            with k.along((H, 0), (H, D)) as L:
                rows = [Row((3.3,), 12.2, 1.65, 3.9, "seg", "flat", 0.35, 0.3, hood_w=3.3, hood_d=0.45, gap=0.75, bars=(3, 0, 5)), Row((3.4,), 3.0, 1.7, 2.6, frame=0.18, bars=(3, 0, 3))]
                s.front(k, L, FOOT, TOP, rows, depth=0.3)
                if k.lod == 0:
                    with k.use("trim"):
                        s.slab(k, 1.8, 4.8, 11.5, 11.9, 0.4)
                    cv.carve(k, CONSOLE, 150, "trim", 3.3, 11.5, 0, 0.75); cv.carve(k, TOPPING, 170, "trim", 3.3, 17.55, -0.12)
                    with k.use("figure"):
                        k.box(0.16, 0.2, 2.6, 3.4, 0.12, 3.0)
            with k.along((H, D), (7.3, D)) as L:
                lv.poly_face(k, sbox(0, FOOT, H - W, TOP).union(sbox(H - W, EAVE - 0.6, L, TOP)), 0)
            k.flat([(INNER - 0.5, AY), (H, 0), (H, D), (INNER - 0.5, D)], TOP + 0.01)
    with k.use("trim"):
        cut = [path[:4] + [(-R, -P), (-3.9, -P)], [(3.9, -P), (R, -P)] + path[6:]]         # the portal interrupts the lower mouldings
        for q in cut:
            s.mould(k, q, 0.28, 0.75, 6.6)
        s.mould(k, path, 0.2, 0.75, 19.6, kind="string"); s.mould(k, path, 0.88, 0.8, TOP - 0.8)
        if k.lod == 2:
            k.prism([(-H - 0.8, -0.8), (H + 0.8, -0.8), (H + 0.8, D + 0.8), (-H - 0.8, D + 0.8)], TOP - 0.75, TOP + 0.02, bottom=True)
    if k.lod < 2:
        with k.use("wall"):
            for q in cut:
                lv.sweep(k, [(0.14, FOOT), (0.14, 1.6), (0, 1.8)], q, False, 0)
    if k.lod == 0:
        with k.use("dentil"):
            for a, b in zip(path[:-1], path[1:]):
                with k.along(a, b) as L:
                    lv.poly_face(k, sbox(-0.3, 20.98, L + 0.3, 21.3), -0.38); lv.poly_face(k, sbox(-0.5, 21.34, L + 0.5, 21.52), -0.56)
        with k.use("wall"):
            s.mould(k, path, 0.32, 0.62, 20.8, kind="crown")


def upper_block(k):
    """Bases of the towers and the wall between them, balustrades with vases, statue of the saint."""
    y1 = 6.65
    with k.use("wall"):
        for q in k.mirrored():
            ring = [(INNER, AY), (A, AY), (A, y1), (INNER, y1)]
            for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
                with k.along(a, b) as L:
                    m = 9.03 - INNER if i == 0 else L / 2
                    s.front(k, L, TOP, BASE, [Row((m - 0.43, m + 0.43), 24.1, 0.36, 1.1, frame=0.1, sill=0.1, glass="dark", far=False)] if i < 2 else [], depth=0.25)
                    if k.lod == 0:
                        with k.use("trim"):
                            for x0, x1 in ((0, 1.5), (L - 1.5, L)):
                                s.slab(k, x0, x1, 23.4, BASE - 0.6, 0.1, top=False, bottom=False)
                            s.slab(k, 0, L, TOP, 23.4, 0.14, bottom=False)
            with k.use("trim"):
                s.ring_cornice(k, ring, 0.36, 0.65, BASE - 0.65)
                k.flat(ring, BASE)
        lv.quads(k, [[(-INNER, AY, TOP), (INNER, AY, TOP), (INNER, AY, BASE), (-INNER, AY, BASE)], [(INNER, 0.95, EAVE), (-INNER, 0.95, EAVE), (-INNER, 0.95, BASE), (INNER, 0.95, BASE)]])
        with k.use("trim"):
            s.mould(k, [(-INNER, AY), (INNER, AY)], 0.36, 0.65, BASE - 0.65)
            k.flat([(-INNER, AY), (INNER, AY), (INNER, 0.95), (-INNER, 0.95)], BASE)
    # balustrade between the towers
    with k.use("trim"):
        k.box(3.2, 0.95, 1.65 if k.lod < 2 else 2.6, 0, 0.5, BASE)
        if k.lod < 2:
            g8.skirt(k, [(-1.45, 0.05), (1.45, 0.05), (1.45, 0.95), (-1.45, 0.95)], BASE + 1.65, [(-0.95, 0.1), (0.95, 0.1), (0.95, 0.9), (-0.95, 0.9)], BASE + 2.6); k.box(1.95, 0.85, 0.32, 0, 0.5, BASE + 2.6, bottom=True)
            for q in (-1, 1):
                k.box(1.2, 0.9, 1.6, q * 5.3, 0.5, BASE)
                if k.lod == 0:
                    g8.urn(k, 2.5, q * 5.3, 0.5, BASE + 1.6)
                    cv.carve(k, cv.both(cv.put(cv.scroll(0.17, 1.1, 0.06), 0.42, 0)), 90, "trim", q * 5.3, BASE + 2.85, 0.45)
    for q in (-1, 1):
        a, b = ((q * 1.6, 0.5), (q * 4.7, 0.5))[::q]
        if k.lod:
            s.railing(k, a, b, BASE, 1.5, 0.36)
        else:
            with k.along(a, b, BASE) as L, k.use("trim"):
                lv.balusters(k, L, 1.5, 0.44, 0.36)
    if k.lod < 2:
        saint(k, "joseph", 3.75, 0, 0.5, BASE + 2.92, 900)
        staff(k, (-1.0, 0.05, BASE + 2.95), (-1.14, 0.03, BASE + 6.75), "lily")
    else:
        with k.use("figure"), k.nocollide():
            k.box(1.1, 0.8, 3.4, 0, 0.5, BASE + 2.6)
    if k.lod == 0:
        cv.carve(k, cv.both(cv.put(cv.scroll(0.33, 1.5, 0.1), 1.32, 0)), 240, "trim", 0, BASE + 2.02, 0.06)
        with k.use("marks"):
            for g in g8.letters("MDCCCXX", 0.2, gap=0.25):
                lv.poly_face(k, shapely.affinity.translate(g, 0, BASE + 2.66), 0.07)


# ---- towers ------------------------------------------------------------------------------------------------------------------------------

def sides(k, x):
    for i in range(4):
        with k.at(x, YT, 0, yaw=90 * i):
            yield i


def tower(k, x):
    wall = T - 0.1
    sq = lambda v: [(x - v, YT - v), (x + v, YT - v), (x + v, YT + v), (x - v, YT + v)]
    c = 1 / math.cos(math.pi / 8)
    oct_ = lambda r, n=8: [(x + u, YT + v) for u, v in lv.ngon(n, r * (c if n == 8 else 1.1))]
    o = arch(0, 28.45, 1.75, 32.75, 8)
    if k.lod == 2:
        with k.use("trim"):
            k.prism(sq(T), BASE, 36.0, top=False); k.prism(sq(T + 0.6), 35.95, 36.76, top=False, bottom=True)
            k.prism(oct_(2.6, 6), 36.7, 41.9, top=False)
        with k.use("patina"):
            k.flat(sq(T + 0.6), 36.76)
        for i in sides(k, x):
            pane(k, sbox(-0.87, 28.45, 0.87, 32.6), -T - 0.06, "louver")
            with k.use("dial"):
                lv.poly_face(k, disc(0, CLOCK, 1.1, 6), -T - 0.1)
        with k.use("dome"):
            for (r0, z0), (r1, z1) in zip(((2.62, 41.9), (2.6, 44.0), (1.2, 46.35)), ((2.6, 44.0), (1.2, 46.35), (0.9, 48.4))):
                g8.skirt(k, oct_(r0, 6), z0, oct_(r1, 6), z1)
            k.pyramid(oct_(1.2, 4), 2.6, 48.4)
        with k.use("gold"), k.nocollide():
            k.box(0.16, 0.16, 3.2, x, YT, 51.0)
        return
    for i in sides(k, x):
        with k.at(0, -wall):
            with k.use("wall"):
                lv.poly_face(k, sbox(-wall, BASE, wall, 36.0).difference(o) if k.lod == 0 else sbox(-wall, BASE, wall, 36.0), 0)
            if k.lod == 0:
                with k.use("trim"):
                    lv.rim(k, o, 0, 0.45)
                    s.window_frame(k, o, 0.3, 0.12)
                    s.slab(k, -1.35, -0.88, 31.55, 31.85, 0.17); s.slab(k, 0.88, 1.35, 31.55, 31.85, 0.17)
                    g8.relief(k, arch(0, 31.9, 2.9, 33.4, 10).difference(arch(0, 31.8, 2.5, 33.2, 10)).buffer(0), 0.06)
                    s.slab(k, -0.17, 0.17, 32.7, 33.5, 0.22)
                pane(k, o, 0.45, "louver")
                with k.use("louver"):                                        # post between its two leaves, frame under the round head
                    s.slab(k, -0.06, 0.06, 28.45, 32.7, 0.05, y=0.45, top=False, bottom=False); s.slab(k, -0.9, 0.9, 31.8, 31.95, 0.05, y=0.45, ends=False)
            else:
                pane(k, o.simplify(0.12), -0.06, "louver")
            for q in (-1, 1):
                pilaster(k, q * (wall - 0.62), 1.24, BASE + 1.6, 35.2, 0.1, 0.78)
            with k.use("trim"):
                for q in (-1, 1):
                    k.box(1.5, 0.35, 1.6, q * (wall - 0.62), -0.12, BASE)                                # pedestals of the pilasters
            if k.lod:
                s.railing(k, (-1.52, -0.12), (1.52, -0.12), BASE, 1.55, 0.3)
            else:
                with k.use("trim"):
                    k.box(3.04, 0.3, 0.28, 0, -0.12, BASE); k.box(3.04, 0.34, 0.24, 0, -0.12, BASE + 1.31, bottom=True)
                    lv.quads(k, lv._baluster_rows(np.linspace(-1.26, 1.26, 7), 0.12, 1.55, BASE, -0.14, 2))
            # clock under the arch of the cornice
            n = 16 if k.lod == 0 else 8
            if k.lod == 0:
                with k.use("trim"):
                    g8.relief(k, disc(0, CLOCK, 1.72, n).difference(disc(0, CLOCK, 1.3, n)).intersection(sbox(-3, CLOCK + 0.05, 3, 40)).buffer(0), 0.92)
                    g8.relief(k, disc(0, CLOCK, 1.36, n).difference(disc(0, CLOCK, 1.08, n)).buffer(0), 0.3)
                with k.use("cast"):
                    g8.relief(k, disc(0, CLOCK + 1.85, 0.42, 8).intersection(sbox(-1, CLOCK + 1.7, 1, 40)), 0.3, -0.45)
            else:
                with k.use("trim"):
                    g8.relief(k, disc(0, CLOCK, 1.72, n), 0.86)
        clock(k, CLOCK, 1.12, -T - 0.06)
        with k.use("trim"):
            g = 1.5 if k.lod == 0 else 1.2
            s.mould(k, [(g, -T), (T, -T), (T, -g)], 0.8, 0.8, 35.98)
            if k.lod == 0:
                s.mould(k, [(g - 0.2, -T), (T, -T), (T, -g + 0.2)], 0.14, 0.4, 35.2, kind="string")
        with k.at(0, 0, 0, yaw=45), k.use("patina"):                          # steps with vases in the corners
            d = 2.05 * math.sqrt(2)
            with k.at(0, -d, 0, yaw=45):
                for j, v in enumerate((1.7, 1.25, 0.85)):
                    k.box(v, v, 0.62, 0, 0, 36.75 + 0.6 * j)
            if k.lod == 0:
                with k.use("cast"):
                    g8.urn(k, 1.55, 0, -d, 38.55)
    with k.use("patina"):
        k.flat(sq(T + 0.1), 36.8)
        k.flat(sq(T + 0.1), 36.0, up=False)
    with k.use("trim"):
        k.prism(oct_(2.6), 36.75, 41.4, top=False)
        s.ring_cornice(k, oct_(2.6), 0.52, 0.8, 41.2)
    for i in sides(k, x):
        with k.at(0, -2.6):
            if k.lod == 0:
                with k.use("trim"):
                    g8.relief(k, disc(0, 40.2, 0.68, 12).difference(disc(0, 40.2, 0.44, 12)), 0.1)
            with k.use("dark"):
                lv.poly_face(k, disc(0, 40.2, 0.45, 12 if k.lod == 0 else 6), -0.03)
    with k.use("dome"):
        prof = [(3.02, 41.95), (2.72, 42.5), (2.66, 43.2), (2.5, 44.1), (2.1, 45.2), (1.55, 46.0), (1.25, 46.35)] if k.lod == 0 else [(3.0, 41.95), (2.62, 43.3), (2.1, 45.2), (1.25, 46.35)]
        for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
            g8.skirt(k, oct_(r0), z0, oct_(r1), z1)
        k.flat(oct_(1.25), 46.35)
        if k.lod == 0:                                                        # lantern
            with k.nocollide():
                k.prism(oct_(1.15), 46.35, 46.75)
                for i in range(8):
                    with k.at(x, YT, 0, yaw=45 * i + 22.5):
                        k.box(0.26, 0.26, 1.4, 0, -0.98, 46.7, top=False)
                k.prism(oct_(1.06), 47.75, 48.15, bottom=True)
        else:
            k.prism(oct_(0.95), 46.35, 48.15, top=False)
        g8.skirt(k, oct_(1.06), 48.1, oct_(1.36), 48.25); g8.skirt(k, oct_(1.36), 48.25, oct_(1.36), 48.45); g8.skirt(k, oct_(1.36), 48.45, oct_(0.72), 48.95)
        k.lathe([(0.7, 48.9), (0.98, 49.3), (0.98, 49.65), (0.62, 50.2), (0.2, 50.6), (0.14, 50.95)], 10 if k.lod == 0 else 6, x, YT, crease=50)
    with k.use("gold"), k.nocollide():
        k.lathe([(0.1, 50.9), (0.29, 51.12), (0.1, 51.35)], 8 if k.lod == 0 else 4, x, YT, crease=60)
    cross(k, 2.9, 0.62, x, YT, 51.3, 0.12)
    if k.lod == 0:
        with k.at(x, YT):
            rays(k, 0, 53.27, 0.05, [(a, 0.5) for a in range(22, 360, 45)], -0.08, 0.07)


# ---- nave, choir, sacristies -------------------------------------------------------------------------------------------------------------

def big_window(k, x, z=9.7, w=2.5, h=4.75):
    """Window of the side walls with frame, cornice and a relief below; wall frame."""
    if k.lod == 0:
        with k.use("trim"):
            s.slab(k, x - w / 2 - 0.55, x + w / 2 + 0.55, z - 0.55, z - 0.2, 0.32)
            s.hood(k, x, z + h + 0.85, w + 1.9, d=0.45, h=0.35)
        cv.carve(k, CONSOLE, 170, "trim", x, z - 0.55, 0, 1.0); cv.carve(k, BRACKET, 60, "trim", x, z + h + 0.75, -0.1, 0.5)


def nave(k):
    for q in k.mirrored():
        for y0, y1, win, strips in ((D, Y1, 16.4, (8.9, 12.2)), (Y2, NAVE_END, 38.6, (42.6,))):
            with k.along((W, y0), (W, y1)) as L:
                with k.use("wall"):
                    s.front(k, L, FOOT, EAVE, [Row((win - y0,), 9.7, 2.5, 4.75, "seg", frame=0.4, sill=0, bars=(5, 0, 6))], depth=0.32)
                    s.band(k, L, FOOT, 1.6, 0.14)
                big_window(k, win - y0)
                s.downpipe(k, L - 0.18 if y0 == D else 0.18, 0.2, EAVE - 0.9, mat="pipe")
                if k.lod == 0:
                    with k.use("trim"):
                        for x in strips:
                            s.slab(k, x - y0 - 0.75, x - y0 + 0.75, 1.6, 16.4, 0.14)
        with k.along((W, NAVE_END), (CHOIR, NAVE_END)) as L, k.use("wall"):
            lv.poly_face(k, sbox(0, FOOT, L, EAVE), 0)
        side_portal(k)
        # choir and sacristy
        with k.along((CHOIR, NAVE_END), (CHOIR, END)) as L, k.use("wall"):
            s.front(k, L, SAC_TOP, EAVE, [], depth=0.3)
            lunette = arch(L / 2, 11.0, 4.2, 13.1, 10 if k.lod == 0 else 6)
            pane(k, lunette, -0.06, "glass")
            if k.lod == 0:
                with k.use("trim"):
                    s.window_frame(k, lunette, 0.35, 0.12)
        sacristy(k)
        with k.use("trim"):
            line = [(W, D), (W, Y1), (ARM, Y1), (ARM, Y2), (W, Y2), (W, NAVE_END), (CHOIR, NAVE_END), (CHOIR, END), (0, END)]
            s.mould(k, line, 0.75, 0.85, EAVE - 0.8)
            s.mould(k, line, 0.15, 0.4, 17.2, kind="string")
    with k.along((CHOIR, END), (-CHOIR, END)) as L, k.use("wall"):
        s.front(k, L, FOOT, EAVE, [Row((L / 2,), 9.7, 1.6, 4.2, "arch", "flat", 0.35, 0.3, hood_w=3.4, hood_d=0.45, gap=0.5, glass="dark")], depth=0.4)
        if k.lod == 0:
            with k.use("trim"):
                for x in (1.0, L - 1.0):
                    s.slab(k, x - 0.75, x + 0.75, 1.6, 16.4, 0.14)
    roofs(k)


def side_portal(k):
    """Gabled part in the middle of the long side with a portal."""
    for a, b in (((W, Y1), (ARM, Y1)), ((ARM, Y2), (W, Y2))):
        with k.along(a, b) as L, k.use("wall"):
            lv.poly_face(k, sbox(0, FOOT, L, EAVE), 0)
    with k.along((ARM, Y1), (ARM, Y2)) as L:
        m = L / 2
        o = arch(m, 0.15, 2.0, 4.6, 10 if k.lod == 0 else 6)
        win = segment_head(m, 10.1, 2.0, 14.3)
        with k.use("wall"):
            w = sbox(0, FOOT, L, EAVE).difference(o)
            lv.poly_face(k, w.difference(win) if k.lod == 0 else w, 0)
        with k.at(m):
            door(k, 2.0, 4.6, 0.45, True)
            portal(k, 2.0, 4.6, 1.65, 1.5, 4.95, 5.95, 0.85, round_head=True)
        if k.lod == 0:
            with k.use("trim"):
                lv.rim(k, win, 0, 0.32); s.window_frame(k, win, 0.4, 0.12)
                s.slab(k, m - 1.6, m + 1.6, 9.55, 9.9, 0.32); s.hood(k, m, 15.0, 4.0, d=0.45, h=0.35)
            s.glazed(k, win, 0.32, "glass", 4, 0, 6)
        else:
            pane(k, sbox(m - 1, 10.1, m + 1, 14.2), -0.07, "glass")
        for x in (0.75, 2.85, L - 2.85, L - 0.75):
            pilaster(k, x, 1.15, 8.0, 17.2, 0.16, 0.85)
        with k.use("trim"):
            for a, b in (((0, 0), (m - 2.4, 0)), ((m + 2.4, 0), (L, 0))):
                s.mould(k, [a, b], 0.26, 0.7, 6.65)
            s.hood(k, m, EAVE - 0.55, L + 1.6, "triangle", 0.86, 0.78, 2.1)
            if k.lod == 0:
                for x, z in ((0.1, EAVE + 0.3), (m, 21.6), (L - 0.1, EAVE + 0.3)):
                    with k.nocollide():
                        k.box(0.75, 0.6, 0.45, x, -0.3, z)
                    cv.carve(k, LEAF, 90, "trim", x, z + 0.35, -0.3, 1.25, wall=0.15)
                g8.relief(k, sbox(m - 0.08, 19.4, m + 0.08, 20.7).union(sbox(m - 0.35, 20.1, m + 0.35, 20.26)), 0.06, -0.26)


def sacristy(k):
    ring = [(CHOIR, SY), (SAC, SY), (SAC, END), (CHOIR, END)]
    for i, (a, b) in enumerate(zip(ring[:-1], ring[1:])):
        with k.along(a, b) as L:
            xs = (L * 0.28, L * 0.7) if i == 1 else (L / 2,)
            with k.use("wall"):
                if i == 0:
                    lv.poly_face(k, sbox(0, FOOT, L, SAC_TOP), 0)
                else:
                    s.front(k, L, FOOT, SAC_TOP, [Row(xs, 5.5, 1.15, 2.0, frame=0.16), Row(xs[:1], 1.9, 1.15, 2.2, top="flat", frame=0.16, hood_d=0.22)] + ([Row(xs[1:], 0.15, 1.2, 3.6, top="flat", frame=0.16, sill=0, fill="door", hood_d=0.26)] if i == 1 else []), depth=0.25)
                s.band(k, L, FOOT, 1.6, 0.12)
            if i:
                s.railing(k, (0 if i == 1 else 0.2, 0.25), (L, 0.25), SAC_TOP, 1.15, 0.3, (0.2, L * 0.5, L - 0.2) if k.lod == 0 else ())
    with k.use("trim"):
        s.mould(k, ring, 0.5, 0.55, SAC_TOP - 0.5)
    with k.use("patina"):
        k.flat(ring, SAC_TOP)


def roofs(k):
    o, z0 = 0.69 if k.lod < 2 else 0.06, EAVE + 0.06
    a, slope = W + o, (RIDGE - z0) / (W + o)
    e, ce = NAVE_END + o, END + o
    ye = e - a                                                                # end of the ridge
    f = lambda x: RIDGE - slope * abs(x)
    c = CHOIR + o
    with k.use("roof"):
        for q in k.mirrored():
            lv.quads(k, [[(a, D, z0), (a, e, z0), (0, ye, RIDGE), (0, D, RIDGE)], [(INNER, 0.95, f(INNER)), (INNER, D, f(INNER)), (0, D, RIDGE), (0, 0.95, RIDGE)]])
            # choir: its ridge runs into the hip of the nave
            zc = CHOIR_RIDGE
            yr = e - (zc - z0) / slope
            lv.quads(k, [[(c, e, z0), (c, ce, z0), (0, ce - c, zc), (0, yr, zc)]])
            lv.tris(k, [[(a, e, z0), (c, e, z0), (0, yr, zc)], [(a, e, z0), (0, yr, zc), (0, ye, RIDGE)]])
            # side portal
            m, h, r = (Y1 + Y2) / 2, (Y2 - Y1) / 2 + o, 21.15
            xr, xg = (RIDGE - r) / slope, ARM + (0.1 if k.lod == 0 else 0.86)
            lv.quads(k, [[(xg, Y1 - o, z0), (xg, m, r), (xr, m, r), (a, Y1 - o, z0)], [(xg, m, r), (xg, Y2 + o, z0), (a, Y2 + o, z0), (xr, m, r)]])
        lv.tris(k, [[(c, ce, z0), (-c, ce, z0), (0, ce - c, CHOIR_RIDGE)]])
    for y, z in ((ye, RIDGE), (ce - c, CHOIR_RIDGE)):
        s.knob(k, 0, y, z - 0.1, 2.0, 0.28, "patina")
    if k.lod == 0:
        cross(k, 2.4, 0.5, 0, ye, RIDGE + 1.6, 0.1)


def build(k):
    materials(k)
    front_wall(k)
    upper_block(k)
    for x in (-XT, XT):
        tower(k, x)
    nave(k)


if __name__ == "__main__":
    s.write("st_joseph_church", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w164704143"], info={"name": "Szent József-templom", "name_en": "Church of Saint Joseph", "year": 1814, "architect": "Tallherr József"})
