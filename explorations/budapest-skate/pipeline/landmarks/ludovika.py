"""Ludovika academy (Mihaly Pollack 1836, today University of Public Service), Ludovika ter.

    python landmarks/ludovika.py            writes web/data/landmarks/ludovika.bin and .json

Frame: -y = the front to Orczy park (compass 261.9 degrees), z = 0 is the forecourt.

Sources. Outline: OpenStreetMap r2897635 (104.2 x 79.4 m with one court). Heights from photograph 02 (nearly square on, 11.65 pixels a metre from the length of the front):
string over the ground floor 8.7, eaves of the wings 20.4, ridge 25.9 (seen 3.5 m above the eaves from 120 m), entablature of the middle 18.4 to 20.2, tip of the gable 23.1 m; the height
data give 21.4 m. Axes: eleven on each side of the middle, 3.74 m apart; five in the middle, 3.82 m. Details of the front 03, 04, 06, of the back 05, sentry boxes 09.
The memorial with the seated Madonna in front (07) stands about 30 m before the front; its place and size are estimated. Guessed: the short sides, the court.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.affinity import translate
from shapely.geometry import Point, Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect  # noqa: E402
from shared_lipotvaros import corbels, gate_rim, hood, panel, plate2, poly_face, quads, rim, stamp, sweep  # noqa: E402
from shared_5 import sign  # noqa: E402
from shared_g13 import rail, write  # noqa: E402

W, D = 52.05, 39.7
E, S1, S2 = 20.4, 8.7, 14.35                                          # eaves, strings over the ground floor and below the second floor
MW, MF = 10.95, 1.1                                                   # half width of the middle part, how far it stands out
COURT = Polygon([(-17.5, -18.9), (19.8, -18.5), (30.2, -6.7), (29.8, 8.6), (20.2, 19.8), (-18.5, 20.2), (-27.0, 11.5), (-26.9, -8.8)])


def materials(k):
    m = k.material
    m("plaster", "#bab19e", 0.9, vary=0.1)
    m("ashlar", "#b5ac99", 0.9, pattern="ashlar", size=(1.9, 0.62), color2="#958d7c", vary=0.05, line=0.018)
    m("trim", "#c1b9a8", 0.88, vary=0.08)
    m("stone", "#8e7568", 0.9, pattern="ashlar", size=(1.6, 0.8), color2="#6b5a51", vary=0.3, line=0.012)
    m("glass", "#2d3538", 0.1, pattern="panes", size=(0.75, 0.9), color2="#6d3a28", line=0.08, kind="window", lit=0.3)
    m("cellar", "#2a322f", 0.2, pattern="panes", size=(0.24, 0.24), color2="#34433b", line=0.03, kind="window", lit=0.1)
    m("roof", "#7b4537", 0.85, pattern="tiles", size=(0.24, 0.2), color2="#5d352b", vary=0.2, line=0.02)
    m("tin", "#5f5753", 0.6, 0.3, vary=0.12)
    m("door", "#23382f", 0.6, pattern="planks", size=(0.5, 1.2), color2="#16241e", line=0.03)
    m("letter", "#1d1e1e", 0.5, 0.3)
    m("iron", "#2a2c2b", 0.5, 0.5)
    m("white", "#cfcbc0", 0.75, vary=0.12)
    m("travertine", "#a4967f", 0.85, pattern="ashlar", size=(1.4, 0.7), color2="#94886f", vary=0.2, line=0.012)
    m("paving", "#948f86", 0.85, pattern="paving", size=(0.6, 0.6), color2="#7a756d", vary=0.12, line=0.012)
    m("wreath", "#4f3a26", 1.0, vary=0.4)


def bay(k, w, court=False):
    """One axis of the wings with cellar window, three storeys and sills."""
    lo = [rect(0, 1.0, 1.25, 0.9), rect(0, 3.7, 1.3, 2.4)]
    hi = [rect(0, 9.15, 1.35, 2.65), rect(0, 14.6, 1.3, 2.4)]
    if k.lod == 2:
        with k.use("ashlar"):
            k.wall(w, S1 + 1.5, x=-w / 2, z=-1.5)
        with k.use("plaster"):
            k.wall(w, E - S1, x=-w / 2, z=S1)
        return
    with k.use("ashlar"):
        panel(k, w, S1 + 1.5, lo[1:], 0.3, x=-w / 2, z=-1.5)
    with k.use("plaster"):
        panel(k, w, E - S1, hi, 0.3, x=-w / 2, z=S1)
    if court:
        return
    with k.use("cellar"):
        poly_face(k, lo[0][0], -0.03, uv0=lo[0][0].bounds[:2], aux=0.3)
    if k.lod:
        return
    with k.use("trim"):
        for o in hi:
            hood(k, o, 0.2, 0.06)
        k.box(2.3, 0.34, 0.16, 0, -0.17, 12.5, bottom=True); k.box(2.1, 0.2, 0.2, 0, -0.1, 12.3, bottom=True)
        for x in (-0.95, 0.95):
            k.box(0.2, 0.22, 0.5, x, -0.11, 11.8, bottom=True)
        k.box(1.6, 0.18, 0.1, 0, -0.09, 3.6, bottom=True)
        for x in (-w / 2, 0):
            k.box(0.35, 0.14, 0.18, x + w / 4, -0.07, 2.3, bottom=True)


def wing(k, p0, p1, n, court=False):
    with k.along(p0, p1) as L:
        for i in range(n):
            with k.at(L * (i + 0.5) / n):
                stamp(k, bay, round(L / n, 3), court)
        if k.lod == 2:
            with k.use("glass"):
                quads(k, [[(1, -0.14, z), (L - 1, -0.14, z), (L - 1, -0.14, z + 1.05), (1, -0.14, z + 1.05)] for z in (4.3, 9.9, 15.2)])
        path = [(0, 0), (L, 0)]
        with k.use("trim"):
            sweep(k, [(0, E - 1.55), (0.08, E - 1.5), (0.1, E - 0.75), (0.45, E - 0.6), (0.85, E - 0.42), (0.95, E), (-0.4, E + 0.1)], path)
            if court:
                return
            sweep(k, [(0, S1 - 0.3), (0.16, S1 - 0.22), (0.25, S1), (0.25, S1 + 0.12), (0, S1 + 0.25)], path)
            if k.lod < 2:
                sweep(k, [(0, S2 - 0.16), (0.12, S2 - 0.1), (0.14, S2 + 0.08), (0, S2 + 0.14)], path)
            if k.lod == 0:
                with k.at(L / 2):
                    corbels(k, L, E - 0.72, 0.26, 0.24, 0.42, 0.78)
        with k.use("stone"):
            k.box(L, 0.24, 2.1, L / 2, -0.06, -1.5)


def pilaster(k, h, w=1.15, d=0.3):
    """Fluted pilaster with a capital of eagles."""
    k.box(w + 0.3, d + 0.15, 0.5, 0, -(d + 0.15) / 2, 0)
    if k.lod == 0:
        n = 7
        for i in range(n):
            x = -w / 2 + w * (i + 0.5) / n
            k.box(w / n * 0.62, 0.09, h - 1.7, x, -d - 0.04, 0.6)
        k.box(w, d, h - 1.0, 0, -d / 2, 0.5)
        z = h - 1.05
        for s in (-1, 1):                                              # wings and leaves
            for q in ([(0.05, -d - 0.1, z), (0.5, -d - 0.05, z + 0.1), (0.85, -d - 0.25, z + 0.85), (0.1, -d - 0.2, z + 0.6)], [(0.05, -d - 0.12, z - 0.05), (0.42, -d - 0.12, z - 0.05), (0.5, -d - 0.32, z + 0.35), (0.05, -d - 0.3, z + 0.4)]):
                q = [(x * s, y, zz) for x, y, zz in q]
                k.face(q if s > 0 else q[::-1]); k.face(q[::-1] if s > 0 else q)
        k.lathe([(0, 0), (0.22, 0.2), (0.2, 0.6), (0, 0.9)], 6, 0, -d - 0.12, z, crease=70)
        k.box(w + 0.1, d + 0.1, 0.85, 0, -(d + 0.1) / 2, h - 1.0)
    else:
        k.box(w, d, h, 0, -d / 2, 0)
    k.box(w + 0.45, d + 0.3, 0.17, 0, -(d + 0.3) / 2, h - 0.17, bottom=True)


def gable(k, relief):
    """Entablature and gable of the middle parts; the frame stands in the plane of the front, x = 0 in the middle."""
    a, z0, z1, tip = MW, 18.4, 20.2, 23.2
    with k.use("trim"):
        path = [(-a, 6), (-a, 0), (a, 0), (a, 6)]
        sweep(k, [(0, z0 - 0.05), (0.12, z0), (0.16, z0 + 0.35), (0.05, z0 + 0.4), (0.05, z1 - 0.7), (0.45, z1 - 0.55), (0.8, z1 - 0.4), (0.9, z1), (-0.5, z1 + 0.05)], path)
        if k.lod == 0:
            corbels(k, 2 * a, z1 - 0.66, 0.26, 0.24, 0.42, 0.78)
        t = Polygon([(-a - 0.9, z1), (a + 0.9, z1), (0, tip)])
        i = Polygon([(-a + 0.6, z1 + 0.02), (a - 0.6, z1 + 0.02), (0, tip - 0.75)])
        plate2(k, t.difference(i) if k.lod < 2 else t, -0.9, 6)
        if k.lod < 2:
            rim(k, i, -0.9, 0.1); poly_face(k, i, 0.1)
    with k.use("tin"):
        for s in (-1, 1):
            q = [(0, -0.9, tip + 0.02), (0, 9.5, tip + 0.02), (s * (a + 0.9), 9.5, z1 + 0.02), (s * (a + 0.9), -0.9, z1 + 0.02)]
            k.face(q if s < 0 else q[::-1])
    if relief and k.lod == 0:
        with k.use("white"), k.nocollide():
            g = Polygon([(-0.9, 0), (0.9, 0), (0.9, 1.0), (0, 1.35), (-0.9, 1.0)])
            plate2(k, translate(g, 0, z1 + 0.1), -0.35, 0.1)
            k.lathe([(0, 0), (0.75, 0.02), (0.6, 0.22), (0.25, 0.4), (0, 0.45)], 8, 0, -0.1, z1 + 1.45, crease=50)
            c = []
            for s in (-1, 1):                                          # angels, then flags and arms, lower towards the corners
                c += [(s * 1.5, -0.1, z1 + 1.35, 0.17, 0.17, 0.2), ("cap", s * 1.55, -0.1, z1 + 1.15, s * 1.9, -0.1, z1 + 0.55, 0.26, 0.3), ("cap", s * 1.9, -0.1, z1 + 0.5, s * 2.5, -0.1, z1 + 0.25, 0.28, 0.2),
                      ("cap", s * 1.45, -0.15, z1 + 1.05, s * 1.0, -0.2, z1 + 0.75, 0.09, 0.08), ("cap", s * 1.75, 0, z1 + 1.1, s * 2.7, 0, z1 + 1.35, 0.16, 0.1), ("cap", s * 2.7, 0, z1 + 1.35, s * 3.1, 0, z1 + 0.9, 0.12, 0.07)]
                for j, x in enumerate((3.3, 4.0, 4.8, 5.6, 6.4, 7.2)):
                    h = 1.3 - 0.17 * j
                    c += [("cap", s * x, 0, z1 + 0.15, s * (x + 0.55), -0.05, z1 + h, 0.16, 0.09), (s * (x + 0.2), -0.1, z1 + 0.25, 0.3, 0.2, 0.2)]
            k.blobs(c, 0.09, tris=2200)


def front(k):
    """Middle of the front: three arches and two doors below, five tall arched windows between pilasters above, gable with the arms."""
    a, zb = MW, 9.3
    niche = [arched(x, 0.0, 3.5, 6.7, n=12)[0] for x in (-7.6, 0, 7.6)]
    side = [n.intersection(B(-20, 0.9, 20, 9)) for n in (niche[0], niche[2])]
    doors = [rect(x, 0.35, 1.6, 3.4, "door") for x in (-3.8, 3.8)]
    with k.use("ashlar"):
        panel(k, 2 * a, zb + 1.5, [(n, "cut") for n in side] + [(niche[1], "open")] + doors, 0.4, x=-a, z=-1.5, back=0.9)
        for s in (-1, 1):                                              # return walls to the wings
            with k.along(*(((-a, 1.2), (-a, 0)) if s < 0 else ((a, 0), (a, 1.2)))) as L:
                k.wall(L, E + 1.5, z=-1.5)
    if k.lod == 0:
        for n, x in zip(side, (-7.6, 7.6)):
            with k.use("trim"):
                rim(k, n, 0, 0.45)
            with k.use("plaster"):
                with k.at(0, 0.45):
                    panel(k, 3.6, 6.4, [rect(x, 2.4, 1.35, 2.4), (Point(x, 5.25).buffer(0.95, quad_segs=5).intersection(B(x - 2, 5.25, x + 2, 9)), "window")], 0.2, x=x - 1.8, z=0.9, outline=n)
    with k.use("door"):
        poly_face(k, niche[1], 0.9, uv0=(-1.75, 0))
    with k.use("trim"):
        if k.lod < 2:
            for n in niche:
                o = n.buffer(0.62, quad_segs=6).intersection(B(-30, 4.4, 30, 9)).difference(n).simplify(0.02)
                plate2(k, o, -0.12, 0)
                b = n.bounds
                for x in (b[0] - 0.4, b[2] + 0.4):
                    k.box(0.85, 0.24, 0.3, x, -0.1, 4.75, bottom=True)
        path = [(-a, 0), (a, 0)]
        sweep(k, [(0, zb - 0.75), (0.1, zb - 0.7), (0.1, zb - 0.5), (0.5, zb - 0.3), (0.55, zb), (-0.4, zb + 0.1)], path)
    if k.lod == 0:
        with k.use("letter"):
            sign(k, "NEMZETI KÖZSZOLGÁLATI EGYETEM", 0.52, 0.06, 0, 7.75, 0, 1.25)
        with k.use("white"), k.nocollide():                            # two round reliefs with arms and flags
            for x in (-3.8, 3.8):
                k.mesh(*disc(1.0, 0.14, x, 6.1))
                c = [(x, -0.2, 6.1, 0.4, 0.14, 0.5)]
                for i in range(12):
                    t = 2 * math.pi * i / 12
                    c += [("cap", x + 0.4 * math.cos(t), -0.16, 6.1 + 0.4 * math.sin(t), x + 0.8 * math.cos(t + 0.3), -0.14, 6.1 + 0.8 * math.sin(t + 0.3), 0.1, 0.07)]
                k.blobs(c, 0.06, tris=500)
    xs = [(i - 2) * 3.82 for i in range(5)]
    tall = [arched(x, 9.75, 1.95, 3.85, n=8) for x in xs]
    eyes = [(Point(x, 15.75).buffer(0.56, quad_segs=4), "window") for x in xs]
    with k.use("plaster"):
        panel(k, 2 * a, 18.5 - zb, tall + eyes, 0.4, x=-a, z=zb)
    with k.use("trim"):
        for x in [q + 1.91 for q in xs[:-1]]:
            with k.at(x, 0, zb):
                stamp(k, pilaster, 9.1)
        for s in (-1, 1):
            k.box(1.75, 0.35, 9.1, s * (a - 0.87), -0.17, zb, top=False)
            k.box(1.95, 0.6, 0.3, s * (a - 0.87), -0.3, 18.05, bottom=True)
        if k.lod == 0:
            for o in tall:
                x = (o[0].bounds[0] + o[0].bounds[2]) / 2
                hood(k, o, 0.3, 0.14)
                k.box(2.75, 0.26, 0.16, x, -0.13, 14.6, bottom=True)
                for s in (-1, 1):
                    k.box(0.5, 0.2, 0.16, x + s * 1.2, -0.1, 12.9, bottom=True)
                    k.lathe([(0, 0), (0.2, 0.15), (0.24, 0.45), (0.12, 0.7), (0.14, 0.85), (0, 1.0)], 6, x + s * 0.85, -0.12, 13.55, crease=70)
                k.box(0.34, 0.3, 0.42, x, -0.15, 13.85, bottom=True)
                e = Point(x, 15.75)
                plate2(k, e.buffer(0.82, quad_segs=5).difference(e.buffer(0.56, quad_segs=5)), -0.14, 0)
                k.box(1.9, 0.12, 0.35, x, -0.06, 16.65, bottom=True)
                plate2(k, Polygon([(x - 1.15, 17.05), (x + 1.15, 17.05), (x, 17.6)]), -0.3, 0)
                with k.use("iron"):
                    k.box(0.09, 0.1, 4.2, x - 0.33, 0.3, 9.75, top=False); k.box(0.09, 0.1, 4.2, x + 0.33, 0.3, 9.75, top=False)
        sign(k, "M. K. HONVÉD LUDOVIKA AKADÉMIA", 0.42, 0.04, 0, 18.95, -0.05, 1.4)
    gable(k, True)
    with k.use("paving"):                                              # threshold steps before the doors
        for x, w in ((0, 5.0), (-3.8, 2.4), (3.8, 2.4)):
            k.box(w, 1.5, 1.7, x, -0.75, -1.5); k.box(w + 0.7, 2.0, 1.58, x, -1.0, -1.5)
    for s in (-1, 1):
        with k.at(s * (a - 0.6), -1.3):
            stamp(k, sentry)
    with k.use("iron"):
        for i, x in enumerate((-3.82, 0, 3.82)):                       # flag poles
            if k.lod < 2:
                k.beam((x, -0.2, 9.4), (x, -2.3, 11.7), 0.07)


def disc(r, d, x, z, n=20):
    """Flat round plate standing out of a wall."""
    v = [(x, -d, z)] + [(x + r * math.cos(2 * math.pi * i / n), -d, z + r * math.sin(2 * math.pi * i / n)) for i in range(n)] + [(x + r * math.cos(2 * math.pi * i / n), 0, z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    f = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for i in range(n):
        a, b = 1 + i, 1 + (i + 1) % n
        f += [(a, a + n, b), (b, a + n, b + n)]
    return v, f


def sentry(k):
    """Stone sentry box with a tooth cornice."""
    with k.use("travertine"):
        g = Polygon([(-0.65, 0), (0.65, 0), (0.6, 2.6), (-0.6, 2.6)])
        o = Polygon([(-0.36, 0), (0.36, 0), (0.36, 1.95), (0.18, 1.95), (0.18, 2.15), (-0.18, 2.15), (-0.18, 1.95), (-0.36, 1.95)])
        if k.lod == 2:
            return k.box(1.25, 1.2, 2.9, 0, 0.6)
        plate2(k, g.difference(o), 0, 1.2, back=False)
        gate_rim(k, o, 0, 1.0)
        poly_face(k, o, 1.0)
        k.box(1.6, 1.6, 0.18, 0, 0.6, 2.75, bottom=True)
        k.pyramid([(-0.75, -0.15), (0.75, -0.15), (0.75, 1.35), (-0.75, 1.35)], 0.35, 2.93)
        if k.lod == 0:
            for i in range(8):
                k.box(0.1, 1.45, 0.14, -0.61 + 0.174 * i, 0.6, 2.6, bottom=True, top=False)


def back(k):
    """Middle of the park side with the great half round window."""
    a, zb = MW, 9.3
    three = [rect(x, 3.6, w, 4.6) for x, w in ((-2.65, 1.35), (0, 2.1), (2.65, 1.35))]
    with k.use("ashlar"):
        panel(k, 2 * a, zb + 1.5, three + [rect(s * 7.9, 4.6, 1.45, 2.6) for s in (-1, 1)] + [rect(s * 7.9, 1.0, 1.5, 1.1) for s in (-1, 1)], 0.35, x=-a, z=-1.5)
        for s in (-1, 1):
            with k.along(*(((-a, 1.2), (-a, 0)) if s < 0 else ((a, 0), (a, 1.2)))) as L:
                k.wall(L, E + 1.5, z=-1.5)
    t = np.linspace(0, math.pi, 17)
    lun = Polygon([(3.65 * math.cos(q), 9.7 + 3.4 * math.sin(q)) for q in t])
    with k.use("plaster"):
        panel(k, 2 * a, 18.5 - zb, [(lun, "window")] + [rect(x, 15.3, 1.3, 2.2) for x in (-7.9, -3.4, 0, 3.4, 7.9)] + [rect(s * 7.9, 9.9, 1.4, 2.8) for s in (-1, 1)], 0.35, x=-a, z=zb)
    with k.use("trim"):
        sweep(k, [(0, zb - 0.55), (0.1, zb - 0.5), (0.45, zb - 0.3), (0.5, zb), (-0.4, zb + 0.1)], [(-a, 0), (a, 0)])
        for x in (-a + 0.6, -5.7, 5.7, a - 0.6):
            with k.at(x, 0, zb):
                stamp(k, pilaster, 9.1, 1.05, 0.25)
        if k.lod < 2:
            big = lun.buffer(1.1, quad_segs=6).intersection(B(-9, 9.45, 9, 20)).simplify(0.02)
            plate2(k, big.difference(lun), -0.12, 0)
            k.box(2 * a, 0.16, 0.2, 0, -0.08, 14.75, bottom=True)
            k.box(8.4, 0.7, 3.2, 0, -0.35, 0.1); k.box(8.8, 0.95, 0.25, 0, -0.45, 3.3, bottom=True)
            for s in (-1, 1):
                k.box(2.2, 0.4, 0.2, s * 7.9, -0.2, 13.4, bottom=True)
    gable(k, False)


def roofs(k):
    """Ring of tiled roofs round the court, valleys at the inner corners; over both middle parts a small hipped cross roof."""
    P = Polygon([(-W, -D), (W, -D), (W, D), (-W, D)])
    o = 0.93
    A = [(-W - o, -D - o), (W + o, -D - o), (W + o, D + o), (-W - o, D + o)]
    z0, zr, ZT = E + 0.03, 25.9, 26.9                                # photographs 01 and 02: the ridge is seen 3.5 m above the eaves, the cross roof 0.9 m more
    m = 7.5
    R = [(-W + m, -D + m), (W - m, -D + m), (W - m, D - m), (-W + m, D - m)]
    I = [(-W + 2 * m, -D + 2 * m), (W - 2 * m, -D + 2 * m), (W - 2 * m, D - 2 * m), (-W + 2 * m, D - 2 * m)]
    with k.use("roof"):
        for i in range(4):
            j = (i + 1) % 4
            k.face([(*A[i], z0), (*A[j], z0), (*R[j], zr), (*R[i], zr)])
            k.face([(*R[i], zr), (*R[j], zr), (*I[j], z0), (*I[i], z0)])
        for s in (-1, 1):                                              # behind the gables
            y0, y1 = s * (D + MF - 0.3), s * (D - 13.5)
            q = [(-MW - 0.9, y0, 20.3), (MW + 0.9, y0, 20.3), (3.4, s * (D - 8.5), ZT), (-3.4, s * (D - 8.5), ZT)]
            k.face(q if s < 0 else q[::-1])
            for t in (-1, 1):
                q = [(t * (MW + 0.9), y0, 20.3), (t * (MW + 0.9), y1, 20.3), (t * 3.4, y1, ZT), (t * 3.4, s * (D - 8.5), ZT)]
                k.face(q if t * s < 0 else q[::-1])
            k.flat(B(-3.4, min(s * (D - 8.5), y1), 3.4, max(s * (D - 8.5), y1)), ZT)
            q = [(-MW - 0.9, y1, 20.3), (MW + 0.9, y1, 20.3), (3.4, y1, ZT), (-3.4, y1, ZT)]
            k.face(q if s > 0 else q[::-1])
    with k.use("tin"):
        k.flat(Polygon(I).difference(COURT), z0)
        if k.lod < 2:
            for i in range(4):
                j = (i + 1) % 4
                k.beam((*R[i], zr), (*R[j], zr), 0.35, 0.2); k.beam((*A[i], z0), (*R[i], zr), 0.3, 0.16)
    if k.lod < 2:
        with k.use("plaster"):
            for x in (-40, -30, -20, 20, 30, 40):
                for y in (-D + 9.5, D - 9.5):
                    k.box(1.6, 0.8, 2.4, x, y, zr - 1.1)


def memorial(k):
    """Memorial of the academy: travertine wall, seated Madonna in white marble, low terrace with ledges."""
    with k.use("travertine"):
        for i, (w, d, h) in enumerate(((9.0, 6.4, 0.55), (6.4, 4.6, 0.8), (5.0, 3.6, 1.05))):
            k.box(w, d, h + 0.6, 0, 0, -0.6)
        k.box(3.4, 1.3, 6.4, 0, 0.7, 1.05); k.box(2.9, 1.1, 0.5, 0, 0.7, 7.45)
        k.box(1.5, 1.3, 0.9, 0, -0.6, 1.05)
    if k.lod < 2:
        with k.use("white"), k.nocollide(), k.at(0, -0.45, 1.95):
            k.statue(3.7, "seated", tris=2600)
        if k.lod == 0:
            with k.use("wreath"), k.nocollide():
                p = [(0.5 * math.cos(q), -1.35, 1.5 + 0.5 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 15)]
                k.tube(p, 0.15, 6, caps=False)


def build(k):
    materials(k)
    for s in (-1, 1):
        for y, t in ((-D, 1), (D, -1)):
            a, b = (MW, W) if s > 0 else (-W, -MW)
            wing(k, *(((a, y), (b, y)) if t > 0 else ((b, y), (a, y))), 11)
    wing(k, (W, -D), (W, D), 21)
    wing(k, (-W, D), (-W, -D), 21)
    ring = list(shapely.geometry.polygon.orient(COURT, -1).exterior.coords)
    for a, b in zip(ring, ring[1:]):
        wing(k, a, b, max(2, round(math.dist(a, b) / 4.2)), True)
    with k.at(0, -D - MF):
        front(k)
    with k.at(0, D + MF, yaw=180):
        back(k)
    roofs(k)
    with k.at(0, -70.0, 0):
        memorial(k)
    for x in (-45, -34, -23, 23, 34, 45):
        k.flood(x, -D - 5, 0.4, 70)
    for x in (-8, 0, 8):
        k.flood(x, -D - 7, 0.4, 130); k.flood(x + 1.9 * (1 if x < 0 else -1 if x > 0 else 0), -D - MF - 0.45, 9.5, 14)
    k.lamp(0, -D - 2.6, 5.6, 14)


if __name__ == "__main__":
    write("ludovika", build, info={"name": "Ludovika academy", "year": 1836, "architect": "Mihaly Pollack"})
