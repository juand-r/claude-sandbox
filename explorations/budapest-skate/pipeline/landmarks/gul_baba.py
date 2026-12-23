"""Tomb of Gul Baba (1543-1548) with its terrace, arcades and fountain, Mecset utca.

    python landmarks/gul_baba.py            writes web/data/landmarks/gul_baba.bin and .json

Frame: -y = the side to the Danube (east), x to the north, z = 0 is 125.7 m, the ground below the terrace.

Sources. Outlines: OpenStreetMap w37126204 (tomb, eight sides, 7.7 m wide) and r165809 (arcades round the yard, 40 x 30 m). Height of the tomb 8 m with the dome (estimated in photograph 02
from the people beside it). Door to the south 01, 02, 03; dome with seams and golden half moon 04, 05; arcades with white columns and blue-green capitals 02, 03, 06, 07; retaining wall of brick with
a stone balustrade on it 09; fountain with Turkish tiles 11.
Guessed: height of the terrace (2.4 m, between the levels of the slope around it), stairs on the south side, number of columns, position of the fountain at the back wall.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as B
from shapely.geometry.polygon import orient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, pointed  # noqa: E402
from shared_lipotvaros import panel, plate2, poly_face, quads, stamp  # noqa: E402
from shared_g13 import oct_corners, write  # noqa: E402

OUT = [(-22.7, -9.3), (17.1, -8.6), (16.7, 14.6), (10.7, 14.5), (10.6, 20.8), (-21.2, 20.2), (-21.1, 13.7), (-23.1, 13.6)]
YARD = [(-12.7, -4.4), (10.7, -3.9), (10.2, 16.2), (-13.1, 15.6)]
F = 2.4                                                               # floor of the terrace
CEIL = F + 3.25
GATE = (-1.0, 2.2)                                                    # opening on the south side (y from, to)


def materials(k):
    m = k.material
    m("lime", "#b3aa94", 0.92, pattern="ashlar", size=(0.75, 0.36), color2="#8f8773", color3="#c0b7a2", vary=0.28, line=0.012)
    m("smooth", "#bbb4a2", 0.88, vary=0.18)
    m("lead", "#454b4f", 0.55, 0.45, pattern="seams", size=(0.55, 4.0), color2="#33383b", vary=0.12, line=0.03)
    m("gold", "#c49a3e", 0.3, 0.9)
    m("white", "#c9c7bf", 0.8, vary=0.08)
    m("turquoise", "#2f7d80", 0.6, vary=0.15)
    m("wood", "#6a442c", 0.75, pattern="planks", size=(0.16, 2.5), color2="#4a2f1f", vary=0.2, line=0.012)
    m("brick", "#8c6f5e", 0.92, pattern="brick", size=(0.27, 0.08), color2="#776b60", color3="#9c8070", vary=0.3, line=0.012)
    m("paving", "#aaa294", 0.85, pattern="paving", size=(1.2, 0.8), color2="#857e72", vary=0.12, line=0.012)
    m("cobbles", "#6f6b64", 0.95, pattern="paving", size=(0.16, 0.16), color2="#4d4a45", vary=0.35, line=0.02)
    m("iron", "#0f1011", 0.7, 0.2, pattern="panes", size=(0.15, 0.15), color2="#3a3c3b", line=0.025)
    m("dark", "#121313", 0.9)
    m("tiles", "#4a7ba0", 0.35, pattern="diamond", size=(0.3, 0.3), color2="#c3c6bd", color3="#2f5a86", vary=0.2, line=0.02)
    m("marble", "#c2c0b8", 0.55, vary=0.15)
    m("copper", "#6f9c87", 0.6, 0.2, pattern="seams", size=(0.3, 2.0), vary=0.12, line=0.02)
    m("grass", "#56683a", 1.0, vary=0.35)
    m("leaf", "#46592f", 1.0, vary=0.45)
    m("rose", "#b06a72", 0.9, vary=0.4)
    m("lamp", "#ffdca0", 0.4, kind="light", lit=0.9)


def tomb(k):
    P = oct_corners(7.7, 7.7, 2.25, 0, 0)
    n = len(P)
    with k.use("smooth"):
        g = Polygon(P)
        k.prism(g.buffer(0.55, join_style="mitre"), F - 0.4, F + 0.14)
        k.prism(g.buffer(0.22, join_style="mitre"), F, F + 0.34)
    h = 5.0
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        door = mid[0] < -3 and abs(mid[1]) < 0.5
        with k.along(a, b) as L, k.at(L / 2, 0, F):
            if door:
                d = arched(0, 0.34, 1.25, 2.15, n=8)[0]
                w = pointed(0, 3.05, 1.15, 0.72, n=4)[0]
                with k.use("lime"):
                    panel(k, L, h, [(d, "window"), (w, "window")], 0.35, x=-L / 2, glass="iron")
                if k.lod < 2:
                    with k.use("smooth"):
                        o = B(-0.95, 0.34, 0.95, 2.75).difference(d)
                        plate2(k, o, -0.06, 0)
                        q = pointed(0, 2.95, 1.9, 1.3, n=5)[0]
                        plate2(k, q.difference(w), -0.05, 0)
                        k.box(2.4, 0.9, 0.2, 0, -0.55, 0.0); k.box(1.9, 0.5, 0.36, 0, -0.35, 0.0)
            else:
                with k.use("lime"):
                    k.wall(L, h, x=-L / 2)
            if k.lod == 0:                                             # flat frame of each side
                with k.use("smooth"):
                    fr = B(-L / 2 + 0.02, 0.35, L / 2 - 0.02, h - 0.05).difference(B(-L / 2 + 0.42, 0.35, L / 2 - 0.42, h - 0.55))
                    plate2(k, fr, -0.05, 0)
            if k.lod < 2:
                with k.use("lead"):
                    k.beam((-L / 2, -0.12, 0.3), (-L / 2, -0.12, h), 0.09, caps=False) if i % 2 else None
    m = (24, 16, 8)[k.lod]
    with k.use("lead"), k.at(0, 0, F):
        E = Polygon(P).buffer(0.38, join_style="mitre")
        k.prism(E, h, h + 0.16, bottom=True)
        c = np.array(list(E.exterior.coords)[:-1])
        c = c[np.argsort(np.arctan2(c[:, 1], c[:, 0]))]
        prof = [(3.75, 0.3), (3.42, 0.62), (3.1, 1.12), (2.65, 1.68), (2.05, 2.18), (1.3, 2.56), (0.6, 2.75), (0.0, 2.82)]
        if k.lod == 2:
            prof = [prof[i] for i in (0, 2, 4, 7)]
        k.lathe([(r, h + z) for r, z in prof], m, crease=50)
        rr = [(x, y, h + 0.16) for x, y in c]
        s = [(3.75 * math.cos(math.atan2(y, x)), 3.75 * math.sin(math.atan2(y, x)), h + 0.31) for x, y, _ in rr]
        for i in range(len(rr)):
            j = (i + 1) % len(rr)
            k.face([rr[i], rr[j], s[j], s[i]])
        k.flat(Polygon([p[:2] for p in s]), h + 0.3)
    with k.use("gold"), k.nocollide(), k.at(0, 0, F + h + 2.75):
        k.lathe([(0.1, 0), (0.07, 0.25), (0.2, 0.5), (0.2, 0.62), (0.05, 0.85), (0.1, 0.95), (0.03, 1.1), (0.03, 1.25)], 8 if k.lod < 2 else 4, crease=60)
        if k.lod < 2:
            a = np.linspace(-1.05, math.pi + 1.05, 13)
            out, inn = [(0.3 * math.cos(t + math.pi), 1.55 + 0.32 * math.sin(t + math.pi)) for t in a], [(0.21 * math.cos(t + math.pi), 1.63 + 0.26 * math.sin(t + math.pi)) for t in a[::-1]]
            plate2(k, Polygon(out + inn).buffer(0), -0.03, 0.03, back=True)


def column(k):
    """Marble column with grey foot and blue-green capital, 3.25 m."""
    if k.lod == 2:
        with k.use("white"):
            return k.box(0.34, 0.34, 3.25, top=False)
    n = 10 if k.lod == 0 else 6
    with k.use("smooth"):
        k.box(0.5, 0.5, 0.32)
    with k.use("white"):
        k.lathe([(0.2, 0.32), (0.2, 0.42), (0.17, 0.48), (0.155, 2.68)], n, crease=40)
    with k.use("turquoise"):
        k.lathe([(0.17, 2.66), (0.19, 2.74), (0.2, 2.85), (0.33, 3.12), (0.33, 3.25)], 8 if k.lod == 0 else 4, crease=30)


def balustrade(k, L):
    """Stone parapet of slabs with narrow slits between square posts, 0.95 m; its level top can be ridden."""
    with k.use("smooth"):
        k.box(L, 0.16, 0.6, L / 2, 0, 0.12)
        k.box(L, 0.3, 0.14, L / 2, 0, 0.0); k.box(L, 0.28, 0.14, L / 2, 0, 0.82, bottom=k.lod == 0)
        if k.lod == 0:
            n = int(L / 0.22)
            for i in range(n):
                k.box(0.11, 0.12, 0.12, L * (i + 0.5) / n, 0, 0.71, top=False)
        else:
            k.box(L, 0.1, 0.12, L / 2, 0, 0.71, top=False)
    if k.lod == 0:
        with k.use("dark"):
            n = max(2, int(L / 0.32))
            q = []
            for i in range(n):
                x = L * (i + 0.5) / n
                for s in (-1, 1):
                    f = [(x - 0.045, s * 0.085, 0.22), (x + 0.045, s * 0.085, 0.22), (x + 0.045, s * 0.085, 0.62), (x - 0.045, s * 0.085, 0.62)]
                    q.append(f if s < 0 else f[::-1])
            quads(k, q)


def terrace(k):
    O, Y = Polygon(OUT), Polygon(YARD)
    n = len(OUT)
    with k.use("brick"):
        for i in range(n):
            a, b = OUT[i], OUT[(i + 1) % n]
            with k.along(a, b) as L:
                if i == 0:
                    k.wall(L, F + 3.0, z=-3.0)                        # retaining wall to the Danube side
                    continue
                if i == n - 1:                                         # south side with the gate
                    g = B(a[1] - GATE[1], F, a[1] - GATE[0], F + 2.7)
                    panel(k, L, CEIL + 3.2, [(g, "open")], 0.4, z=-3.0, back=0.4)
                else:
                    k.wall(L, CEIL + 3.2, z=-3.0)
    if k.lod < 2:                                                      # inner faces, 0.4 m inside
        ring = list(orient(O.buffer(-0.4, join_style="mitre"), -1).exterior.coords)
        for a, b in zip(ring, ring[1:]):
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if my < -8:                                                # open side
                continue
            with k.along(a, b) as L, k.use("brick"):
                P = B(0, F, L, CEIL + 0.2)
                if mx < -22:                                           # gate
                    P = P.difference(B(GATE[0] - a[1], F, GATE[1] - a[1], F + 2.7))
                for part in getattr(P, "geoms", [P]):
                    poly_face(k, part, 0)
    if k.lod < 2:
        with k.along(OUT[0], OUT[1]) as L, k.use("brick"):             # ends of the side walls beside the open walk
            for x in (0.0, L - 0.42):
                k.face([(x, 0, F), (x + 0.42, 0, F), (x + 0.42, 0, CEIL + 0.2), (x, 0, CEIL + 0.2)])
                e = x + 0.42 if x == 0 else x
                k.face([(e, 0, F), (e, 0.42, F), (e, 0.42, CEIL + 0.2), (e, 0, CEIL + 0.2)] if x == 0 else [(e, 0.42, F), (e, 0, F), (e, 0, CEIL + 0.2), (e, 0.42, CEIL + 0.2)])
    with k.use("paving"):
        k.flat(O.difference(Y.buffer(0.3, join_style="mitre")), F)
    with k.use("cobbles"):
        k.flat(Y.buffer(0.3, join_style="mitre"), F)
    with k.use("grass"):
        k.flat(B(-12.0, 5.4, 9.4, 14.6), F + 0.06)
    if k.lod < 2:
        with k.use("smooth"):                                          # kerbs round the grass, 0.16 m high
            g = B(-12.0, 5.4, 9.4, 14.6)
            k.prism(g.buffer(0.2, join_style="mitre").difference(g), F - 0.1, F + 0.16)
    # roof over the walks
    roof = O.buffer(0.45, join_style="mitre").difference(Y.buffer(-0.45, join_style="mitre"))
    with k.use("wood"):
        k.flat(roof, CEIL + 0.2, up=False)
        k.prism(roof, CEIL + 0.2, CEIL + 0.36, top=False)
    with k.use("lead"):
        k.flat(roof, CEIL + 0.36)
        # low ridge above the walks: a strip of standing seams on each side
        x0, y0, x1, y1 = Y.buffer(-0.45, join_style="mitre").bounds
        for a, b, w in (((x0, y0 - 2.7), (x1, y0 - 2.7), 4.7), ((x1 + 3.3, y0), (x1 + 3.3, y1 - 1.6), 5.4), ((x1 - 1, y1 + 2.4), (x0, y1 + 2.4), 4.0), ((x0 - 4.8, y1 - 2.0), (x0 - 4.8, y0), 8.4)):
            with k.along(a, b) as L:
                z = CEIL + 0.36
                k.face([(-2, -w / 2, z), (L + 2, -w / 2, z), (L + 0.5, 0, z + 0.7), (-0.5, 0, z + 0.7)])
                k.face([(L + 2, w / 2, z), (-2, w / 2, z), (-0.5, 0, z + 0.7), (L + 0.5, 0, z + 0.7)])
                k.face([(-2, w / 2, z), (-2, -w / 2, z), (-0.5, 0, z + 0.7)]); k.face([(L + 2, -w / 2, z), (L + 2, w / 2, z), (L + 0.5, 0, z + 0.7)])
    # beams and columns
    lines = [(YARD[i], YARD[(i + 1) % 4], 0.0) for i in range(4)]
    lines.append(((OUT[0][0] + 0.45, OUT[0][1] + 0.35), (OUT[1][0] - 0.45, OUT[1][1] + 0.35), 1.0))
    for a, b, bal in lines:
        with k.along(a, b) as L:
            m = max(2, round(L / 2.62))
            with k.use("wood"):
                k.box(L, 0.24, 0.22, L / 2, 0, CEIL, bottom=True)
            for i in range(m + (1 if bal else 0)):
                with k.at(L * i / m, 0, F):
                    stamp(k, column)
            if bal:
                for i in range(m):
                    with k.at(L * i / m + 0.22, 0, F):
                        stamp(k, balustrade, round(L / m - 0.44, 3))
            if k.lod == 0:
                with k.use("wood"):
                    for i in range(m * 2):                             # rafters
                        k.box(0.1, 0.9, 0.12, L * (i + 0.5) / m / 2, 0, CEIL + 0.1, bottom=True)
    # beds with edges to sit on at the front of the yard
    if k.lod < 2:
        for x0, x1 in ((-11.6, -5.6), (5.4, 9.6)):
            g = B(x0, -3.4, x1, -1.9)
            with k.use("smooth"):
                k.prism(g.difference(g.buffer(-0.28, join_style="mitre")), F - 0.1, F + 0.42)
            with k.use("leaf"):
                k.flat(g.buffer(-0.2, join_style="mitre"), F + 0.36)
        if k.lod == 0:
            rng = k.rng
            for i in range(46):
                x, y = (-11.2 + 5.2 * rng.random(), -3.0 + 0.8 * rng.random()) if i < 18 else (5.8 + 3.4 * rng.random(), -3.0 + 0.8 * rng.random()) if i < 28 else (-11 + 19 * rng.random(), 13.0 + 1.2 * rng.random())
                with k.nocollide(), k.use("leaf"):
                    w, h = 0.24 + 0.14 * rng.random(), 0.5 + 0.25 * rng.random()
                    k.lathe([(0.05, 0), (0.85 * w, 0.2 * h), (w, 0.5 * h), (0.7 * w, 0.85 * h), (0, h)], 7, x, y, F + (0.3 if i < 28 else 0.05), crease=80)
                if i % 3 == 0:
                    with k.nocollide(), k.use("rose"):
                        k.sphere(0.07, x + 0.1, y - 0.12, F + 0.8, n=5)


def fountain(k):
    """Turkish wall fountain: marble basin on five sides, tiles, small copper roof."""
    P = [(-0.95, 0), (-0.62, -0.75), (0.62, -0.75), (0.95, 0)]
    Q = [(-1.35, 0), (-0.95, -1.2), (0.95, -1.2), (1.35, 0)]
    with k.use("tiles"):
        for a, b in zip(P, P[1:]):
            with k.along(a, b) as L:
                k.wall(L, 2.75)
    with k.use("marble"):
        k.prism(Polygon(Q).difference(Polygon([(-1.1, 0.01), (-0.8, -1.0), (0.8, -1.0), (1.1, 0.01)])), 0, 0.85)
        k.flat(Polygon(Q), 0.6)
        with k.at(0, -0.75):
            g = pointed(0, 0.75, 0.85, 1.15, n=5)[0]
            plate2(k, B(-0.5, 0.75, 0.5, 2.05).difference(g), -0.08, 0); poly_face(k, g, -0.02)
            k.box(0.8, 0.1, 0.42, 0, -0.03, 2.2, bottom=True)
        k.prism(Polygon([(x * 1.12, y * 1.15) for x, y in P]), 2.72, 2.9, bottom=True)
    with k.use("copper"):
        o = [(x * 1.35, y * 1.4) for x, y in P]
        for a, b in zip(o, o[1:]):
            k.face([(*a, 2.9), (*b, 2.9), (b[0] * 0.3, 0, 3.6), (a[0] * 0.3, 0, 3.6)])
        k.flat(Polygon(o), 2.9, up=False)
    if k.lod == 0:
        with k.use("gold"), k.nocollide():
            k.tube([(0, -0.8, 1.35), (0, -1.0, 1.36), (0, -1.02, 1.28)], 0.03, 5)


def stairs(k):
    """Flight up to the south gate with low walls on both sides."""
    n, r, t = 13, 0.16, 0.34
    with k.use("paving"):
        if k.lod < 2:
            for i in range(n):
                k.box(t, 3.1, F - r * (i + 1) + 3.0, -23.0 - 0.9 - t * (i + 0.5), 0.6, -3.0)
        k.box(0.9, 3.1, F + 3.0, -23.35, 0.6, -3.0)
    with k.use("smooth"):
        for y in (0.6 - 1.75, 0.6 + 1.75):
            a, b = -22.9, -23.9 - t * n
            with k.at(0, y):
                g = Polygon([(b, -3.0), (a, -3.0), (a, F + 0.5), (a - 1.0, F + 0.5), (b, F + 0.5 - r * n)])
                plate2(k, g, -0.2, 0.2, back=True)


def build(k):
    materials(k)
    terrace(k)
    tomb(k)
    with k.at(-1.0, 15.3, F):
        fountain(k)
    stairs(k)
    if k.lod < 2:
        with k.use("lamp"):
            for x in (-16, -7.5, 1, 9.5):
                k.box(0.24, 0.24, 0.3, x, -6.6, CEIL - 0.12, bottom=True)
                k.lamp(x, -6.6, CEIL - 0.3, 10)
            for x, y in ((-17.5, 4), (13.5, 5), (-1, 18)):
                k.box(0.24, 0.24, 0.3, x, y, CEIL - 0.12, bottom=True)
                k.lamp(x, y, CEIL - 0.3, 10)
    for x, y in ((-5.6, -3.4), (-5.6, 3.6), (4.8, 3.6)):
        k.flood(x, y, F + 0.3, 36)


if __name__ == "__main__":
    write("gul_baba", build, also=("r165809",), cut=[OUT], info={"name": "Tomb of Gul Baba", "year": 1548})
