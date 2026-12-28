"""Danube Palace, Budapest (Vilmos Freund, 1895 to 1897, casino of Lipotvaros), corner of Zrinyi utca 5 and Nador utca: yellow palace with two round balconies, giant grey columns, a gable and a small dome on its corner.

Looked up: outline from OpenStreetMap; year and architect: see docs/sources/known_lipot.md.
Measured in the photograph of the corner, with the length of the front on Zrinyi utca and the distance of its windows in the aerial photograph as the scale: storeys, windows, corner, dome (about 5 percent).
Seen, sizes estimated: ornaments, the depth of the balconies, the entrance block at the far end (its first floor in a photograph from the front).
Guessed: end of the front on Nador utca, everything towards the yard.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FOOT, Row, g8, lv, pane  # noqa: E402

E, N, FRONT, GROUND = 684.72, 262.79, 36.7, 107.17 + 0.12                 # origin in the middle of the cut corner, the frame looks out of the corner
A, B = (-2.65, 0.0), (2.65, 0.0)                                          # corners of the plan
NADOR, ZRINYI = (-19.99, 17.56), (28.45, 26.04)                           # far ends of the two fronts
BACK = [(-1.05, 54.85), (-7.58, 48.16), (0.74, 39.77)]
G1, F1, F2, TOP, EAVE = 6.75, 12.2, 12.75, 22.0, 23.1                      # cornice over the ground floor, cornice over the first floor, main cornice
W1, W2, W3 = 8.6, 13.65, 18.85                                            # sills
UP, DEEP = 28.9, 3.1                                                      # upper edge of the steep roof and its distance from the wall (both ends of the ridge in the photograph)
ENTRY = 24.3                                                              # beginning of the entrance block on Zrinyi utca
PLASTER, FIRST, LOW = "#c6b288", "#b19c76", "#d3c081"


def materials(k):
    k.material("wall", PLASTER, vary=0.07)
    k.material("bands", s.shade(PLASTER, 0.98), pattern="rustic", size=(30.0, 0.52), line=0.012, strength=0.6, vary=0.06)
    k.material("first", FIRST, pattern="rustic", size=(30.0, 0.45), line=0.014, strength=0.6, vary=0.08)
    k.material("low", LOW, pattern="rustic", size=(30.0, 0.55), line=0.018, strength=0.7, vary=0.05)
    k.material("wedge", s.shade(LOW, 1.02), pattern="rustic", size=(30.0, 0.5), line=0.018, strength=0.7, vary=0.05)
    k.material("trim", s.shade(PLASTER, 1.04), vary=0.06)
    k.material("orn", s.shade(FIRST, 0.98), pattern="scales", size=(0.3, 0.34), vary=0.14)
    k.material("marble", "#8a5a50", rough=0.45, vary=0.12)
    k.material("socle", "#b5a596", pattern="ashlar", size=(1.4, 1.0), line=0.01, vary=0.1)
    k.material("grey", "#83868a", rough=0.75, vary=0.08)
    s.balusters_material(k, "#7c7f83", "greybars", 0.26, 0.14)
    k.material("iron", "#26282a", rough=0.5, metal=0.4, pattern="lattice", size=(0.2, 0.34), line=0.05)
    k.material("glass", "#323a3f", rough=0.1, kind="window", pattern="panes", size=(0.68, 0.95), color2="#d9d6cc", line=0.09, lit=0.45)
    k.material("bars", "#39424a", rough=0.1, kind="window", pattern="panes", size=(0.5, 0.55), color2="#d9d6cc", line=0.07, lit=0.6)
    k.material("door", "#5a4636", rough=0.6, pattern="planks", size=(0.5, 5.0), line=0.03, vary=0.1)
    k.material("slate", "#6f7d86", rough=0.6, pattern="tiles", size=(0.3, 0.34), vary=0.12)
    k.material("metal", "#8fa0a6", rough=0.5, metal=0.35, pattern="seams", size=(0.55, 4.0), vary=0.06)
    k.material("plain", "#b9ad94", vary=0.06)
    k.material("deck", "#b8b2a4", vary=0.08)
    k.material("lamp", "#ffdca6", kind="light", lit=0.9)
    s.rows_material(k, PLASTER)
    k.material("shaft", "#a3abb3", rough=0.68, vary=0.06)


# ---- ornaments ------------------------------------------------------------------------------------------------------------------------------------------

def fig(*half, x=0.0, z=0.0, f=1.0):
    p = [(x + a * f, z + b * f) for a, b in half]
    return Polygon(p + [(2 * x - a, b) for a, b in p[::-1]]).buffer(0)


BOUQUET = ((0, -0.1), (0.35, 0.0), (0.6, -0.2), (0.72, 0.15), (0.4, 0.3), (0.45, 0.6), (0.2, 0.85), (0, 0.9))
SHELL = ((0, 0), (0.3, 0.02), (0.75, -0.05), (0.62, 0.28), (0.3, 0.4), (0.26, 0.72), (0, 0.8))


def carve(k, poly, d, y=0.0, mat="orn"):
    if k.lod == 0:
        with k.use(mat):
            g8.relief(k, poly, d, y)


def curved_hood(k, x, z, half, rise, th, d, n):
    """Curved moulding over a window, thin at its two ends."""
    p = [(x + half * math.cos(t), z + rise * math.sin(t), z + rise * math.sin(t) + th * math.sin(t) + 0.03) for t in np.linspace(0, math.pi, n + 1)]
    q = []
    for (a, b, bt), (c, e, et) in zip(p[:-1], p[1:]):
        q += [[(c, -d, e), (a, -d, b), (a, -d, bt), (c, -d, et)], [(a, -d, bt), (a, 0, bt), (c, 0, et), (c, -d, et)], [(c, -d, e), (c, 0, e), (a, 0, b), (a, -d, b)]]
    lv.quads(k, q)


def surround(k, x, round_):
    """Rich frame of a window of the second floor: flat side pillars with a curved or a stepped hood, ornament in between."""
    if k.lod:
        return
    z, w = W2, 1.25
    with k.use("trim"):
        for q in (-1, 1):
            s.slab(k, *sorted((x + q * 0.72, x + q * 1.02)), z + 0.9, 17.0, 0.12, top=False)
            s.slab(k, *sorted((x + q * 0.68, x + q * 1.1)), 16.55, 17.0, 0.2)
        if round_:
            n = 5
            s.slab(k, x + 0.62, x + 1.24, 17.0, 17.2, 0.41); s.slab(k, x - 1.24, x - 0.62, 17.0, 17.2, 0.41)
            curved_hood(k, x, 17.15, 1.2, 0.62, 0.2, 0.4, n)
        else:
            s.slab(k, x - 1.24, x + 1.24, 17.05, 17.28, 0.36)
            s.slab(k, x - 0.5, x + 0.5, 17.28, 17.45, 0.36, bottom=False)
    carve(k, fig(*BOUQUET, x=x, z=16.5 if round_ else 16.85, f=1.1 if round_ else 0.65), 0.22 if round_ else 0.42)


def crown3(k, x):
    """Ornament over a window of the top floor, and the sill under it."""
    carve(k, fig(*SHELL, x=x, z=20.62, f=0.9), 0.16)


def first_floor(k, x, w=1.35):
    """Two flat pillars beside a window of the first floor, bouquet over it."""
    if k.lod:
        return
    with k.use("trim"):
        for q in (-1, 1):
            s.slab(k, *sorted((x + q * (w / 2 + 0.18), x + q * (w / 2 + 0.52))), 11.2, F1, 0.12, top=False)
            s.slab(k, *sorted((x + q * (w / 2 + 0.14), x + q * (w / 2 + 0.56))), 11.85, F1, 0.22, top=False)
    carve(k, fig(*SHELL, x=x, z=11.2, f=1.05), 0.2)


# ---- fronts ---------------------------------------------------------------------------------------------------------------------------------------------------

def rows(xs, plain=False):
    return ([Row(tuple(xs), W1, 1.35, 2.5, frame=0.0, sill=0.18)],
            [Row(tuple(xs), W2, 1.25, 2.5, "arch", frame=0.12, sill=0.2), Row(tuple(xs), W3, 1.05, 1.6, frame=0.12, sill=0.2)])


def ground_floor(k, L, xs, doors=(), x0=0.0, w=2.05, y=0.0):
    """Banded wall with big round-headed windows; in the bays named in doors a half round window over a door."""
    tall = [x for x in xs if x not in doors]
    r = [Row(tuple(tall), 1.25, w, 4.4, "arch", frame=0, sill=0, glass="bars")] if tall else []
    if doors:
        r += [Row(tuple(doors), 3.75, w, 1.9, "arch", frame=0, sill=0.1, glass="bars"), Row(tuple(doors), 0.05, 1.5, 2.6, frame=0.1, sill=0, glass="bars", far=False)]
    with k.use("low"):
        s.front(k, L, FOOT, G1, r, depth=0.42, x0=x0)
    if k.lod < 2:
        for x in xs:
            s.wedges(k, x, 5.65 - w / 2, w / 2, w / 2 + 0.85, 9, -0.05)
    if k.lod == 0:
        with k.use("socle"):
            e = [x0, *[v for x in doors for v in (x - 0.85, x + 0.85)], L]
            for a, b in zip(e[::2], e[1::2]):
                s.slab(k, a, b, FOOT, 1.2, 0.1, bottom=False, ends=False)
        mids = [(a + b) / 2 for a, b in zip(xs[:-1], xs[1:])] if len(xs) > 2 else []
        for x in mids:                                                     # panels of red marble between the windows
            with k.use("marble"):
                s.slab(k, x - 0.3, x + 0.3, 1.35, 3.6, 0.07, bottom=False)
            carve(k, fig(*SHELL, x=x, z=3.62, f=0.62), 0.16, mat="trim")


def wall_front(k, L, xs0, xs, doors, x0=0.0):
    """One front from the corner block to the end of its regular bays. xs0: axis of the banded bay beside the corner."""
    every = (xs0, *xs)
    ground_floor(k, L, every, doors, x0)
    r1, r2 = rows(every)
    with k.use("first"):
        s.front(k, L, G1 - 0.02, F1 + 0.1, r1, depth=0.3, x0=x0)
    with k.use("wall"):
        s.front(k, L, F1, EAVE, r2, depth=0.26, x0=x0)
    if k.lod == 0:
        with k.use("bands"):
            edge = xs[0] - 1.35                                             # rustic strip of the bay beside the corner
            hole = sbox(xs0 - 1.0, F2 + 0.6, xs0 + 1.0, 20.6)
            lv.poly_face(k, sbox(x0, F2, edge, TOP).difference(hole), -0.05)
    for i, x in enumerate(every):
        first_floor(k, x)
        if i:
            surround(k, x, i % 2 == 1)
        else:
            carve(k, fig(*BOUQUET, x=x, z=16.45, f=1.0), 0.18)
        crown3(k, x)
    if k.lod == 0:
        with k.use("trim"):                                                # panels between the windows of the second floor
            for a, b in zip(xs[:-1], xs[1:]):
                m = (a + b) / 2
                g8.relief(k, sbox(m - 0.36, 15.4, m + 0.36, 16.9), 0.05)


def cornices(k, path):
    with k.use("trim"):
        s.mould(k, path, 0.35, 0.4, G1 - 0.05)
        s.mould(k, path, 0.45, 0.45, F1 + 0.08)
        s.mould(k, path, 0.95, 0.95, TOP + 0.1)


def attic(k, a, b, flip):
    """Low wall over the cornice of the banded bay beside the corner."""
    L = math.dist(a, b)
    x0, x1 = (L - 5.3, L - 0.5) if flip else (0.5, 5.3)
    with k.along(a, b), k.use("trim"):
        k.box(x1 - x0, 0.45, 1.05, (x0 + x1) / 2, -0.1, EAVE - 0.02)
        if k.lod == 0:
            k.box(x1 - x0 + 0.1, 0.6, 0.18, (x0 + x1) / 2, -0.12, EAVE + 1.0, bottom=True)


def brackets(k, L, z=TOP + 0.12, x0=0.0):
    if k.lod == 0:
        with k.use("trim"), k.at((L + x0) / 2):
            lv.corbels(k, L - x0, z, 0.32, 0.24, 0.55, 0.85)


def fronts(k):
    n = [6.9 + 3.62 * i for i in range(5)]
    z = [7.47 + 3.72 * i for i in range(5)]
    LN, LZ = math.dist(A, NADOR), math.dist(B, ZRINYI)
    P = ENTRY
    with k.along(NADOR, A) as L:                                              # Nador utca: x runs towards the corner
        with k.at(L, 0, 0, scale=(-1, 1, 1)):
            wall_front(k, L, 2.86, n, (), 0.3)
        brackets(k, L - 0.3)
        a, b = L - n[-1] - 1.4, L - n[0] + 1.6                              # long balcony with an iron railing
        with k.use("grey"):
            k.box(b - a, 1.05, 0.22, (a + b) / 2, -0.52, 7.2, bottom=True)
            for x in (a + 0.12, b - 0.12):
                if k.lod < 2:
                    k.box(0.3, 1.05, 0.95, x, -0.52, 7.42)
        with k.use("trim"):
            if k.lod == 0:
                for i in range(11):
                    lv.slab_yz(k, a + 0.35 + (b - a - 0.7) * i / 10, 0.3, [(0, 6.2), (0.35, 6.3), (0.75, 6.75), (0.8, 7.2), (0, 7.2)])
        with k.use("iron"):
            q = sbox(a, 7.42, b, 8.35)
            lv.poly_face(k, q, -1.0); lv.poly_face(k, q, -0.97, flip=True)
    with k.along(B, ZRINYI) as L:
        wall_front(k, P, 2.81, z, (z[1], z[3]), 0.3)
        brackets(k, P, x0=0.3)
    entrance(k, P, LZ)
    for a, b, f in ((NADOR, A, 0), (B, ZRINYI, 1)):
        L = math.dist(a, b)
        c = s.point(B, ZRINYI, P) if f else None
        cornices(k, [B, c] if f else [NADOR, A])
        attic(k, a, b, not f)


def entrance(k, u0, u1):
    """Block with the main entrance at the end of the front on Zrinyi utca: three axes, tall round-headed windows of the hall between flat pillars."""
    out = 0.45
    a, b = s.point(B, ZRINYI, u0), ZRINYI
    d = (np.array(b) - np.array(a)) / math.dist(a, b)
    nrm = np.array([d[1], -d[0]]) * out
    a1, b1 = tuple(np.array(a) + nrm), tuple(np.array(b) + nrm)
    with k.along(a, a1) as L, k.use("wall"):
        lv.poly_face(k, sbox(0, FOOT, L, EAVE + 0.1), 0)
    with k.along(b1, b) as L, k.use("wall"):
        lv.poly_face(k, sbox(0, FOOT, L, EAVE + 0.1), 0)
    with k.along(a1, b1) as L:
        m = L / 2
        side = (m - 3.9, m + 3.9)
        with k.use("low"):
            s.front(k, L, FOOT, G1, [Row(side, 1.25, 1.9, 4.3, "arch", frame=0, sill=0, glass="bars"), Row((m,), 0.0, 2.9, 5.9, "arch", frame=0, sill=0, fill="door")], depth=0.5)
        s.wedges(k, m, 4.45, 1.45, 2.2, 9, -0.05)
        for x in side:
            s.wedges(k, x, 4.6, 0.95, 1.8, 9, -0.05)
        with k.use("first"):
            s.front(k, L, G1 - 0.02, F1 + 0.1, [Row(side, W1, 1.75, 2.55, frame=0, sill=0.2), Row((m,), W1, 2.55, 2.75, "seg", frame=0.15, sill=0.2)], depth=0.3)
        with k.use("wall"):
            s.front(k, L, F1, EAVE + 0.1, [Row(side, W2, 1.6, 4.4, "arch", frame=0.14, sill=0.2, glass="bars"), Row((m,), W2, 2.5, 6.0, "arch", frame=0.18, sill=0.2, glass="bars"), Row(side, 19.0, 1.3, 1.5, frame=0.12, sill=0.15)], depth=0.35)
        for x in side:
            first_floor(k, x, 1.75); crown3(k, x)
        carve(k, fig(*BOUQUET, x=m, z=11.5, f=1.2), 0.3)
        carve(k, fig(*BOUQUET, x=m, z=5.8, f=0.9), 0.35, mat="trim")
        carve(k, fig(*BOUQUET, x=m, z=20.0, f=1.3), 0.3)
        if k.lod < 2:
            with k.use("trim"):
                for x in (0.9, m - 2.15, m + 2.15, L - 0.9):
                    s.slab(k, x - 0.42, x + 0.42, F2, 13.6, 0.32)
                    s.slab(k, x - 0.34, x + 0.34, 13.6, 20.6, 0.22, top=False, bottom=False)
                    s.slab(k, x - 0.44, x + 0.44, 20.6, 21.4, 0.34)
        for x, t in ((m, 7.0),):
            k.lamp(x, -0.8, 3.6, 9)
        with k.use("lamp"):
            if k.lod < 2:
                for q in (-1, 1):
                    k.box(0.24, 0.24, 0.5, m + q * 1.95, -0.3, 3.4, bottom=True)
        brackets(k, L)
        s.railing(k, (0.2, 0.25), (L - 0.2, 0.25), EAVE + 0.15, 1.05, 0.3, posts=(0.4, m - 2.15, m + 2.15, L - 0.8), mat="trim", bars="greybars")
    cornices(k, [a, a1, b1, b])


# ---- corner ------------------------------------------------------------------------------------------------------------------------------------------------------

F = 3.55                                                                    # half width of the corner block
YF = -0.4


def arc(half, out, n, y=YF):
    """Points of a curved balcony from left to right: half: half width, out: how far its middle stands out."""
    return [(half * u, y - 0.6 - (out - 0.6) * (1 - u * u)) for u in np.linspace(-1, 1, n + 1)]


def corner(k):
    side = lambda q, y: (q * 2.75, y)
    with k.use("low"):                                                     # ground floor with the niche of the bust
        with k.at(-F, YF):
            niche = Polygon([(F - 1.6, 1.0), (F + 1.6, 1.0), *[(F + 1.6 * math.cos(t), 4.1 + 1.35 * math.sin(t)) for t in np.linspace(0, math.pi, 9)]])
            wall = sbox(0, FOOT, 2 * F, 7.2)
            lv.poly_face(k, wall.difference(niche) if k.lod < 2 else wall, 0)
            if k.lod < 2:
                lv.rim(k, niche, 0, 0.45)
                with k.use("wedge"):
                    lv.poly_face(k, niche, 0.45)
                s.wedges(k, F, 4.1, 1.6, 2.35, 11, -0.05, rise=1.35)
        for q in k.mirrored():
            with k.along((F, YF), (2.85, 0.35)) as L:
                lv.poly_face(k, sbox(0, FOOT, L, EAVE), 0)
    if k.lod == 0:
        with k.use("socle"):
            with k.at(-F, YF):
                s.slab(k, 0, 2 * F, FOOT, 1.25, 0.1, bottom=False)
            with k.at(0, YF + 0.1):                                        # monument in the niche
                g8.relief(k, fig((0, 0), (1.5, 0), (1.45, 0.75), (0.95, 0.6), (0.6, 1.1), (0.45, 1.3), (0, 1.3), z=1.0), 0.35, 0.3)
                k.box(0.85, 0.5, 1.0, 0, 0.0, 2.25)
        with k.use("door"), k.nocollide():
            k.lathe([(0.36, 3.25), (0.4, 3.5), (0.13, 3.72), (0.19, 3.95), (0.15, 4.15), (0, 4.22)], 8, 0, YF + 0.05, crease=50)
    # first floor: loggia behind the lower balcony
    with k.at(-F, YF):
        for z0, z1, mat, r in ((7.2, 12.7, "first", [Row((F,), 7.7, 2.5, 3.6, "arch", frame=0.2, sill=0, glass="glass")]), (12.7, EAVE, "bands", [Row((F,), 14.0, 1.35, 2.75, "arch", frame=0.15, sill=0), Row((F,), W3, 1.2, 1.6, frame=0.15, sill=0.2)])):
            with k.use(mat):
                s.front(k, 2 * F, z0, z1, r, depth=0.35)
        with k.use("shaft"):
            for q in (-1, 1) if k.lod < 2 else ():
                k.lathe([(0.27, 7.5), (0.22, 8.0), (0.2, 11.5), (0.3, 11.9)], 8 if k.lod == 0 else 5, F + q * 1.95, -0.3, crease=50)
        if k.lod == 0:
            with k.use("trim"):
                s.slab(k, F - 2.4, F + 2.4, 11.9, 12.15, 0.5)
        surround_corner(k, F)
    for q in k.mirrored():                                                   # pairs of figures that carry the upper balcony
        with k.at(3.05, YF - 0.45):
            with k.use("trim"):
                k.box(1.15, 0.9, 1.5, 0, 0.1, 7.3)
                k.box(1.25, 1.0, 0.55, 0, 0.1, 12.1, bottom=True)
                if k.lod:
                    k.box(0.85, 0.6, 3.3, 0, 0.15, 8.8, top=False)
                else:
                    k.box(0.9, 0.5, 3.3, 0, 0.3, 8.8, top=False)
                    with k.nocollide():
                        for a in (-1, 1):
                            atlas(k, 0.34 * a, 0.0, 8.8, 30 * a, a)
            with k.use("shaft"):                                              # giant columns
                k.box(1.05, 1.05, 1.15, -0.25, 0.05, 13.0)
                with k.at(-0.25, 0.05, 14.15):
                    lv.stamp(k, giant)
            with k.use("trim"):
                k.box(1.15, 1.15, 1.45, -0.25, 0.1, 20.55, bottom=True)
                if k.lod < 2:
                    k.box(1.5, 1.5, 0.4, -0.25, 0.1, 22.0, bottom=True); k.box(1.75, 1.75, 0.35, -0.25, 0.1, 22.4, bottom=True); k.box(1.95, 1.95, 0.31, -0.25, 0.1, 22.75, bottom=True)
                else:
                    k.box(1.95, 1.95, 1.06, -0.25, 0.1, 22.0, bottom=True)
    balcony(k, 4.35, 1.75, 7.15, 1.05)
    balcony(k, 4.25, 1.6, 12.75, 1.1, bars=True)
    # main cornice, bowed forward between the columns; its ends and those of the two fronts lie inside the blocks over the columns (a path round the sharp corners at F would give mitres of 2.5 m)
    with k.use("trim"):
        P = [(-2.85, 0.35), (-F, YF), (-1.9, YF - 0.02), (0, YF - 0.2), (1.9, YF - 0.02), (F, YF), (2.85, 0.35)]
        s.mould(k, P[2:5], 0.95, 0.95, TOP + 0.1)
        k.flat([(-3.0, 1.2), *P, (3.0, 1.2)], EAVE)
    gable(k)
    dome(k)


def atlas(k, x, y, z, yaw, side):
    """Bearded giant with a lion skin, seen from the hips up, 3.2 m: one arm carries the balcony, the other lies across the breast."""
    c = [("cap", 0, 0.05, 0.3, 0, 0.0, 1.15, 0.3, 0.33), (0, -0.05, 1.7, 0.4, 0.27, 0.45), (0, -0.02, 2.1, 0.5, 0.25, 0.23), (0, -0.2, 2.52, 0.19, 0.21, 0.26),
         ("cap", side * 0.45, -0.05, 2.12, side * 0.68, -0.22, 2.55, 0.14, 0.12), ("cap", side * 0.68, -0.22, 2.55, side * 0.3, -0.12, 2.98, 0.12, 0.1),
         ("cap", -side * 0.45, -0.05, 2.1, -side * 0.56, -0.32, 1.6, 0.14, 0.12), ("cap", -side * 0.56, -0.32, 1.6, side * 0.05, -0.42, 1.55, 0.11, 0.09),
         ("cap", side * 0.12, -0.25, 1.1, side * 0.2, -0.3, 0.1, 0.16, 0.1)]
    with k.at(x, y, z, yaw=yaw):
        k.blobs(c, 0.06, tris=320)


def surround_corner(k, x):
    if k.lod:
        return
    with k.use("trim"):
        for q in (-1, 1):
            s.slab(k, *sorted((x + q * 0.85, x + q * 1.25)), 14.0, 17.1, 0.16, top=False)
        curved_hood(k, x, 17.23, 1.5, 0.75, 0.24, 0.5, 6)
        s.slab(k, x + 0.8, x + 1.54, 17.05, 17.28, 0.51); s.slab(k, x - 1.54, x - 0.8, 17.05, 17.28, 0.51)
    carve(k, fig(*BOUQUET, x=x, z=16.9, f=1.1), 0.3)
    carve(k, fig(*SHELL, x=x, z=20.75, f=1.2), 0.2)


def giant(k):
    """Grey column with an Ionic head, about 6.4 m."""
    r, h = 0.42, 6.4
    if k.lod == 2:
        k.box(0.75, 0.75, h, top=False)
        return
    n = 12 if k.lod == 0 else 6
    k.lathe([(0.55, 0), (0.55, 0.15), (0.44, 0.35), (r, h * 0.4), (0.36, h - 0.45), (0.42, h - 0.4)], n, crease=45)
    if k.lod == 0:
        for q in (-1, 1):
            k.tube([(q * 0.46, -0.42, h - 0.28), (q * 0.46, 0.42, h - 0.28)], 0.2, 8)
    k.box(1.05, 0.95, 0.14, 0, 0, h - 0.14, bottom=True)
    k.box(0.85, 0.75, 0.28, 0, 0, h - 0.42)


def balcony(k, half, out, z, h, bars=False):
    n = {0: 8, 1: 4, 2: 2}[k.lod]
    P = arc(half, out, n)
    with k.use("grey"):
        k.prism([(-half + 0.5, YF + 0.2), *P, (half - 0.5, YF + 0.2)], z, z + 0.3, bottom=True)
        k.flat([(-half + 0.5, YF + 0.2), *P, (half - 0.5, YF + 0.2)], z + 0.301)
        if k.lod < 2:
            s.mould(k, [P[0], *P[1:]], 0.12, 0.16, z + 0.1, kind="string")
    line = [(-half + 0.75, YF + 0.55), *[(x * 0.97, y + 0.14) for x, y in P], (half - 0.75, YF + 0.55)]
    for a, b in zip(line[:-1], line[1:]):
        if bars:
            s.railing(k, a, b, z + 0.3, h, 0.24, mat="grey", bars="greybars")
        else:
            with k.along(a, b, z + 0.3) as L:
                with k.use("grey"):
                    if k.lod < 2:
                        k.box(L, 0.24, 0.16, L / 2); k.box(L, 0.28, 0.14, L / 2, 0, h - 0.14, bottom=True)
                with k.use("iron"):
                    lv.poly_face(k, sbox(0, 0.1, L, h - 0.1), -0.02); lv.poly_face(k, sbox(0, 0.1, L, h - 0.1), 0.02, flip=True)
    if k.lod < 2:
        with k.use("grey"):
            for x, y in (P[0], P[-1], P[len(P) // 2 - 1], P[len(P) // 2 + 1]):
                k.box(0.36, 0.36, h + 0.1, x * 0.97, y + 0.14, z + 0.3)
        with k.use("low" if z < 10 else "trim"):                                # brackets
            for x in (-3.3, -2.7, -1.0, 1.0, 2.7, 3.3):
                e = -YF + 0.45 + (out - 0.6) * (1 - (x / half) ** 2)
                lv.slab_yz(k, x, 0.42, [(-YF, z - 1.5), (0.25 - YF, z - 1.45), (0.4 - YF, z - 0.95), (0.75 - YF, z - 0.75), (e, z - 0.4), (e, z), (-YF, z)])


def gable(k):
    """Attic with a cartouche under a curved top, two sitting figures beside it."""
    y = YF + 0.25
    n = 8 if k.lod == 0 else 4
    with k.use("trim"):
        k.box(2 * F - 0.4, 0.8, 1.35, 0, y + 0.4, EAVE - 0.05)
        shape = Polygon([(-2.15, 24.4), (2.15, 24.4), (2.15, 25.7), *[(1.95 * math.cos(t), 25.75 + 1.75 * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)], (-2.15, 25.7)])
        lv.poly_face(k, shape, y); lv.poly_face(k, shape, y + 0.5, flip=True)
        c = np.array(shape.exterior.coords)[::-1] if shape.exterior.is_ccw else np.array(shape.exterior.coords)
        lv.quads(k, [[(b[0], y, b[1]), (a[0], y, a[1]), (a[0], y + 0.5, a[1]), (b[0], y + 0.5, b[1])][::-1] for a, b in zip(c[:-1], c[1:]) if min(a[1], b[1]) > 24.41 or abs(a[0] - b[0]) < 0.01])
        t = np.linspace(0, math.pi, n + 1)
        q = []
        for u, v in zip(t[:-1], t[1:]):
            p = lambda r, w: (r * math.cos(w), 25.75 + (r - 0.2) * math.sin(w))
            a, b, c_, d = p(1.95, u), p(1.95, v), p(2.2, v), p(2.2, u)
            q += [[(b[0], y - 0.3, b[1]), (a[0], y - 0.3, a[1]), (d[0], y - 0.3, d[1]), (c_[0], y - 0.3, c_[1])], [(d[0], y - 0.3, d[1]), (d[0], y + 0.5, d[1]), (c_[0], y + 0.5, c_[1]), (c_[0], y - 0.3, c_[1])], [(b[0], y - 0.3, b[1]), (b[0], y, b[1]), (a[0], y, a[1]), (a[0], y - 0.3, a[1])]]
        q += [[(1.95 * a, y - 0.3, 25.75), (2.2 * a, y - 0.3, 25.75), (2.2 * a, y + 0.5, 25.75), (1.95 * a, y + 0.5, 25.75)][::a] for a in (-1, 1)]
        lv.quads(k, q)
    if k.lod == 0:
        with k.at(0, y):
            carve(k, fig((0, 0.0), (0.7, 0.1), (1.0, 0.45), (0.85, 0.9), (1.05, 1.5), (0.75, 2.0), (0.4, 1.95), (0.3, 2.3), (0, 2.45), z=24.6), 0.2)
            carve(k, fig((0, 0.5), (0.45, 0.55), (0.6, 1.1), (0.45, 1.65), (0, 1.8), z=24.6), 0.3, mat="trim")
    for x in (-1, 1):
        with k.use("trim"):
            if k.lod == 0:
                with k.nocollide():
                    k.statue(2.7, "seated", x * 2.8, y + 0.3, 24.3, yaw=x * 25, tris=300)
                k.box(0.85, 0.6, 0.85, x * 2.8, y + 0.45, 24.25)
            else:
                k.box(0.7, 0.6, 1.5, x * 2.75, y + 0.35, 24.3)


def dome(k):
    """Round metal cap on a drum behind the gable."""
    n = {0: 20, 1: 10, 2: 6}[k.lod]
    with k.use("metal"):
        k.lathe([(2.35, 24.0), (2.3, 28.3)], n, 0, 2.7, crease=30)
        k.lathe([(2.3, 28.15), (2.85, 28.2), (2.85, 28.42), (2.0, 29.3), (1.72, 30.5), (1.85, 30.52), (1.85, 30.72), (1.5, 31.6), (0.95, 32.3), (0.0, 32.65)], n, 0, 2.7, crease=30)
        if k.lod < 2:
            k.lathe([(0.07, 32.5), (0.04, 34.2)], 4, 0, 2.7)


# ---- roofs and yard -----------------------------------------------------------------------------------------------------------------------------------------------------

def roofs(k):
    P = ENTRY
    inn = lambda a, b, u, d: (np.array(s.point(a, b, u)) + d * np.array([-(b[1] - a[1]), b[0] - a[0]]) / math.dist(a, b))
    depth = DEEP
    with k.use("slate"):
        for a, b, u0, u1 in ((NADOR, A, 0.0, math.dist(A, NADOR) - 1.2), (B, ZRINYI, 1.2, P)):
            lo0, lo1, hi0, hi1 = inn(a, b, u0, 0.15), inn(a, b, u1, 0.15), inn(a, b, u0 + (depth if u0 == 0 else 1.6), depth), inn(a, b, u1 - (1.6 if u0 == 0 else 0), depth)
            lv.quads(k, [[(*lo0, EAVE - 0.1), (*lo1, EAVE - 0.1), (*hi1, UP), (*hi0, UP)]])
            if u0 == 0:
                back0, back1 = inn(a, b, 0.0, 11.0), inn(a, b, depth, 11.0)
                lv.quads(k, [[(*back0, EAVE - 0.1), (*lo0, EAVE - 0.1), (*hi0, UP), (*back1, UP)]])
        # corner between the two slopes
        c0, c1 = inn(NADOR, A, math.dist(A, NADOR) - 1.2, 0.15), inn(B, ZRINYI, 1.2, 0.15)
        d0, d1 = inn(NADOR, A, math.dist(A, NADOR) - 2.8, depth), inn(B, ZRINYI, 2.8, depth)
        lv.quads(k, [[(*c0, EAVE - 0.1), (*c1, EAVE - 0.1), (*d1, UP), (*d0, UP)]])
        L = math.dist(B, ZRINYI)                                            # steeper roof over the entrance block
        q = [inn(B, ZRINYI, P - 0.1, -0.2), inn(B, ZRINYI, L, -0.2), inn(B, ZRINYI, L, 9.0), inn(B, ZRINYI, P - 0.1, 9.0)]
        top = [inn(B, ZRINYI, P + 1.7, 2.6), inn(B, ZRINYI, L - 1.7, 2.6), inn(B, ZRINYI, L - 1.7, 8.0), inn(B, ZRINYI, P + 1.7, 8.0)]
        g8.skirt(k, [tuple(v) for v in q], EAVE - 0.05, [tuple(v) for v in top], 29.5)
    with k.use("metal"):
        k.flat([tuple(v) for v in top], 29.5)
        if k.lod < 2:
            for a, b in zip(top, top[1:] + top[:1]):
                with k.along(tuple(a), tuple(b)) as L_:
                    s.slab(k, 0, L_, 29.25, 29.5, 0.12)
    with k.use("deck"):
        ring = [tuple(inn(NADOR, A, depth, depth)), tuple(d0), tuple(d1), tuple(inn(B, ZRINYI, P, depth)), tuple(inn(B, ZRINYI, P, 11.5)), tuple(inn(NADOR, A, depth, 11.0))]
        k.flat(ring, UP)
    with k.use("deck"):
        yard = [tuple(inn(B, ZRINYI, P, 9.0)), tuple(inn(B, ZRINYI, L, 9.0)), *BACK, NADOR, tuple(inn(NADOR, A, 0, 11.0)), tuple(inn(NADOR, A, depth, 11.0)), tuple(inn(B, ZRINYI, P, 11.5))]
        k.flat(Polygon(yard).buffer(0), 15.0)
    with k.use("plain"):
        ends = [ZRINYI, *BACK, NADOR]
        for i, (a, b) in enumerate(zip(ends[:-1], ends[1:])):
            with k.along(a, b) as L_:
                lv.poly_face(k, sbox(0, FOOT, L_, 15.0), 0)
        e0, e1 = tuple(inn(NADOR, A, 0, depth)), tuple(inn(NADOR, A, 0, 11.0))
        with k.along(tuple(inn(NADOR, A, 0, 11.0)), NADOR) as L_:                  # fire wall on Nador utca
            lv.poly_face(k, sbox(0, 14.9, L_, EAVE), 0)
        with k.along(ZRINYI, tuple(inn(B, ZRINYI, L, 9.0))) as L_:
            lv.poly_face(k, sbox(0, 14.9, L_, EAVE), 0)
        with k.along(tuple(inn(B, ZRINYI, L, 9.0)), tuple(inn(B, ZRINYI, P, 9.0))) as L_:
            lv.poly_face(k, sbox(0, 14.9, L_, EAVE), 0)
        back = [tuple(inn(B, ZRINYI, P, 11.5)), tuple(inn(NADOR, A, depth, 11.0))]
        with k.along(tuple(inn(NADOR, A, depth, 11.0)), tuple(inn(NADOR, A, 0, 11.0))) as L_:
            lv.poly_face(k, Polygon([(0, 14.9), (L_, 14.9), (L_, EAVE - 0.1), (0, UP)]), 0)
        with k.along(tuple(inn(B, ZRINYI, P, 9.0)), back[0]) as L_:
            lv.poly_face(k, sbox(0, 14.9, L_, UP), 0)
        with k.along(*back) as L_:
            lv.poly_face(k, sbox(0, 14.9, L_, UP), 0)
        with k.along(tuple(inn(B, ZRINYI, P, 0.1)), tuple(inn(B, ZRINYI, P, 9.0))) as L_:
            lv.poly_face(k, Polygon([(0, EAVE - 0.2), (L_, EAVE - 0.2), (L_, UP), (depth - 0.1, UP)]), 0)


def build(k):
    materials(k)
    fronts(k)
    corner(k)
    roofs(k)


if __name__ == "__main__":
    s.write("danube_palace", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w24052098"], info={"name": "Duna Palota", "name_en": "Danube Palace", "year": 1897, "architect": "Freund Vilmos"})
