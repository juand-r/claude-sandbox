"""White House, Budapest (1947 to 1950), Szechenyi rakpart 19: office block of the ministries and of the members of parliament, two long wings clad with travertine, a colonnade along the quay.

Looked up: outline and year from OpenStreetMap; a photograph of 1950 (Fortepan) shows the house finished. No source for the architect could be opened.
Measured in a photograph from the river with the outline as the scale, storeys (3.73 m) in a frontal photograph: rows of windows, loggia, strips of small windows in the narrow fronts, the higher block in the middle.
From the air: how the wings, the courts and the higher block lie.
Guessed: the front towards Balassi Balint utca (no photograph), the inner court, the windows behind the colonnade (their number).
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FOOT, Row, g8, lv, pane  # noqa: E402

E, N, FRONT, GROUND = 487.61, 1589.48, 279.06, 105.53 + 0.12
X = 42.14                                                                 # half length of the front on the quay
BAY = 3.918
STOREY = 3.73
FIRST = 9.88                                                              # sill of the first of the five regular storeys
PITCH, BAR = (0.98, 1.02), 0.16                                            # small windows of the narrow fronts: three by three, width of the stone between them
W_, H_ = 1.85, 1.72                                                       # regular window
HALL, SLAB, TOP, HIGH = 3.9, 5.15, 28.9, 34.4                             # soffit of the colonnade, parapet of the loggia, roof of the wings, of the block in the middle
DEEP = 4.2                                                                # depth of the colonnade
WS = [(42.14, 0.0), (42.95, 15.14)]                                       # south end of the west wing
WN = [(-41.32, 15.14), (-42.14, 0.0)]                                      # north end
ES, EN = [(44.06, 36.32), (44.82, 50.69)], [(-39.12, 55.72), (-39.9, 41.34)]
MID = (-18.5, 17.5)                                                       # the cross wing between the courts, from north to south
STONE = "#c9c2b5"
CLEAN = 0.7                                                                # roughness: up to 0.7 the shader adds no streaks and soot; the travertine is clean in all photographs of 2013 to 2017


def materials(k):
    k.material("stone", STONE, pattern="ashlar", size=(1.3, STOREY / 4), line=0.012, vary=0.08, rough=CLEAN)
    k.material("trim", s.shade(STONE, 1.04), vary=0.04, rough=CLEAN)
    k.material("rubble", "#8f7b5f", pattern="ashlar", size=(0.55, 0.33), line=0.03, vary=0.3)
    k.material("grid", STONE, pattern="lattice", size=PITCH, line=BAR, vary=0.05, rough=CLEAN)
    k.material("column", "#c9c1b3", vary=0.05, rough=CLEAN)
    k.material("green", "#2f665a", rough=0.5, vary=0.06)
    k.material("glass", "#323c40", rough=0.08, kind="window", pattern="panes", size=(1.18, 6.0), color2="#2f665a", line=0.13, lit=0.35)
    k.material("glass2", "#323c40", rough=0.08, kind="window", pattern="panes", size=(0.88, 0.62), color2="#2f665a", line=0.12, lit=0.5)
    k.material("small", "#2e3638", rough=0.1, kind="window", lit=0.3)
    k.material("band", "#2c3639", rough=0.1, kind="window", pattern="panes", size=(0.98, 6.0), color2="#8d9387", line=0.16, lit=0.3)
    k.material("black", "#1d2225", rough=0.12, kind="window", pattern="panes", size=(1.9, 8.0), color2="#0f1214", line=0.1, lit=0.3)
    k.material("rail", "#9ba09d", metal=0.4, pattern="lattice", size=(0.14, 1000.0), line=0.03)
    k.material("roof", "#6d7072", pattern="seams", size=(1.2, 8.0), vary=0.1)
    k.material("pale", "#d6d5d0", vary=0.05)
    k.material("floor", "#8f8b83", pattern="paving", size=(0.8, 0.8), line=0.01, vary=0.08)
    k.material("lamp", "#fff0cf", kind="light", lit=0.9)
    s.rows_material(k, STONE, "#2c3639", 0.35)


def shutters(k, r, y=0.18):
    """Green boxes of the roller shutters in the heads of the windows of a row."""
    if k.lod:
        return
    with k.use("green"):
        lv.quads(k, [[(x - r.w / 2, y, r.z + r.h - 0.3), (x + r.w / 2, y, r.z + r.h - 0.3), (x + r.w / 2, y, r.z + r.h), (x - r.w / 2, y, r.z + r.h)] for x in r.xs])


def regular(xs, floors=range(5), **kw):
    return [Row(tuple(xs), FIRST + STOREY * i, W_, H_, frame=0, sill=0, **kw) for i in floors]


def wall(k, a, b, rows, z0=FOOT, z1=TOP, gates=(), back=None):
    """Clad wall from a to b with rows of windows. Returns its length."""
    with k.along(a, b) as L:
        with k.use("stone"):
            s.front(k, L, z0, z1, rows, gates, depth=0.22, back=back)
        for r in rows:
            if r.fill == "window" and not r.glass:
                shutters(k, r)
    return L


def quay_front(k):
    """Front on the Danube: colonnade, seven and seven big windows with the loggia between them, five storeys above."""
    with k.at(-X, 0):
        L = 2 * X
        xs = [X + BAY * i for i in range(-10, 11)]
        hole = sbox(X - 13.75, SLAB, X + 13.75, 9.15)
        with k.use("stone"):
            s.front(k, L, HALL, TOP, regular(xs), [hole], depth=0.22, back=1.9)
        for r in regular(xs):
            shutters(k, r)
        for x in [q for q in xs if abs(q - X) > 14]:                         # big windows in stone frames
            big_window(k, x)
        with k.use("stone"):
            lv.poly_face(k, sbox(X - 13.75, SLAB, X + 13.75, 9.15), 1.9)
        with k.use("floor"):
            k.flat([(X - 13.75, 0), (X + 13.75, 0), (X + 13.75, 1.9), (X - 13.75, 1.9)], SLAB + 0.01)
        for i in range(7):                                                  # glass walls and columns of the loggia
            x = X + BAY * (i - 3)
            pane(k, sbox(x - 1.55, SLAB + 0.05, x + 1.55, 8.9), 1.86, "band")
        with k.use("column"):
            for i in range(6):
                k.lathe([(0.27, SLAB), (0.25, 9.15)], 10 if k.lod == 0 else 5, X + BAY * (i - 2.5), 0.4, crease=60)
        with k.use("rail"):
            for y, f in ((0.1, False), (0.12, True)):
                lv.poly_face(k, sbox(X - 13.75, SLAB, X + 13.75, SLAB + 0.95), y, flip=f)
        # colonnade
        with k.use("trim"):
            k.flat([(0, 0), (L, 0), (L + 0.2, DEEP), (0.2, DEEP)], HALL, up=False)
        with k.use("column"):
            for i in range(22):
                k.lathe([(0.32, -0.4), (0.3, HALL)], 12 if k.lod == 0 else 6 if k.lod == 1 else 4, X + BAY * (i - 10.5), 0.42, crease=60)
        with k.use("floor"):
            z = [(0.0, -0.13), (24.0, 0.0), (L, 0.0)]
            lv.quads(k, [[(a, 0, u + s.FLOOR), (b, 0, v + s.FLOOR), (b, DEEP + 0.3, v + s.FLOOR), (a, DEEP + 0.3, u + s.FLOOR)] for (a, u), (b, v) in zip(z[:-1], z[1:])])
    with k.at(-X, DEEP):                                                    # wall behind the columns
        near = [i for i in range(-9, 10) if 3 <= abs(i) <= 8]
        xw = [X + BAY * i + d for i in near for d in (-0.95, 0.95)]
        rows = [Row(tuple(xw), 0.35, 1.6, 1.35, frame=0, sill=0, glass="glass2", far=False), Row(tuple(xw), 2.05, 1.6, 1.6, frame=0, sill=0, glass="glass2"), Row((X - 4.2, X + 4.2), 0.0, 2.6, 3.0, frame=0, sill=0, glass="glass2")]
        with k.use("rubble"):
            s.front(k, 2 * X + 0.22, FOOT, HALL, rows, depth=0.3, x0=0.23)
        if k.lod < 2:
            with k.use("trim"):
                g8.block(k, X - 2.8, X + 2.8, 0, HALL, 0.06)
                for q in (-1, 1):                                              # stone posts between the windows
                    for i in range(3, 10):
                        x = X + q * BAY * (i - 0.5)
                        s.slab(k, x - 0.25, x + 0.25, 0, HALL, 0.12, top=False, bottom=False)
    for i in range(-10, 11, 4):
        x = BAY * i
        with k.use("lamp"):
            if k.lod < 2:
                k.box(0.42, 0.42, 0.07, x, DEEP / 2, HALL - 0.07, bottom=True, top=False)
        k.lamp(x, DEEP / 2, HALL - 0.3, 9)


def big_window(k, x):
    z0, z1, w = SLAB + 0.05, 8.5, 1.15
    if k.lod == 2:
        pane(k, sbox(x - w, z0 + 0.8, x + w, z1), -0.07, "glass2")
        return
    with k.use("trim"):
        if k.lod == 0:
            g8.relief(k, sbox(x - w - 0.14, z0 - 0.14, x + w + 0.14, z1 + 0.14).difference(sbox(x - w, z0, x + w, z1)), 0.16)
    y = -0.05
    with k.use("green"):
        lv.poly_face(k, sbox(x - w, z0, x + w, z1), y)
    pane(k, sbox(x - 0.88, z0 + 0.95, x + 0.88, z1 - 0.62), y - 0.03, "glass2")


def group(x, z):
    """Outline of three by three small windows, x: middle, z: lower edge."""
    w, h = 3 * PITCH[0] - BAR, 3 * PITCH[1] - BAR
    return sbox(x - w / 2, z, x + w / 2, z + h)


def strip(k, x, z):
    """One group of small windows: the pane and before it the stone bars. The pattern has its bars in the middle of its cells, so the first cell begins half an opening beside the edge."""
    p = group(x, z)
    start = (p.bounds[0] + (PITCH[0] - BAR) / 2, z + (PITCH[1] - BAR) / 2)
    if k.lod == 0:
        with k.use("stone"):
            lv.rim(k, p, 0.0, 0.25)
        pane(k, p, 0.25, "small")
    else:
        pane(k, p, -0.03, "small")
    with k.use("grid"):
        lv.poly_face(k, p, -0.01 if k.lod == 0 else -0.1, uv0=start)


def narrow(k, a, b, x, groups, balcony=False, base=0):
    """Narrow front of a wing: almost closed wall with one strip of small windows; z: sills of its groups. base: 1, -1: the wing stands on a base of rough stone, which leaves the end of the colonnade open at x = 0 or at the other end."""
    with k.along(a, b) as L:
        ps = [] if k.lod else [group(x, z) for z in groups]
        door = [sbox(x - 1.4, 6.15, L - 1.0, 7.85)] if balcony else []
        with k.use("stone"):
            poly = sbox(0, HALL if base else FOOT, L, TOP)
            for p in ps + door:
                poly = poly.difference(p)
            lv.poly_face(k, poly, 0)
            for p in door:
                lv.rim(k, p, 0, 1.2)
        if k.lod == 2:                                                         # the groups above each other as one surface, whose bars are the wall between them
            z0, z1 = groups[0], groups[-1] + STOREY
            with k.use("rows"):
                k.mesh([[x - 1.39, -0.06, z0], [x + 1.39, -0.06, z0], [x + 1.39, -0.06, z1], [x - 1.39, -0.06, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[0.29, 1], [0.29, 2], [0.29 + len(groups), 2], [0.29 + len(groups), 1]], aux=k.rng.random())
        for z in groups if k.lod < 2 else ():
            strip(k, x, z)
        if balcony:
            pane(k, door[0], 1.2 if k.lod < 2 else -0.05, "band")
            with k.use("trim"):
                s.slab(k, x - 1.4, L - 1.0, 5.0, 6.2, 0.45)
        if base:
            u0, u1 = (DEEP, L) if base > 0 else (0, L - DEEP)
            with k.use("rubble"):
                lv.poly_face(k, sbox(u0, FOOT, u1, HALL + 0.02), 0.02)
            for xx in s.spread(u1 - u0, 4):
                for z, h in ((0.5, 0.75), (2.7, 0.75)):
                    pane(k, sbox(u0 + xx - 0.75, z, u0 + xx + 0.75, z + h), -0.03, "glass2")
    return L


def ends(k):
    g4 = [FIRST - 0.35 + STOREY * i for i in range(5)]
    narrow(k, *WS, 9.1, g4, balcony=True, base=1)
    g3 = [FIRST - 0.35 + STOREY * i for i in range(-1, 5)]
    narrow(k, *WN, 7.6, g3, base=-1)
    with k.along(*WN) as L:                                                 # coat of arms
        if k.lod == 0:
            with k.use("black"):
                g8.relief(k, Polygon([(L - 3.5 + a, 25.6 + b) for a, b in ((-0.55, 0.9), (-0.6, -0.1), (-0.35, -0.75), (0, -1.0), (0.35, -0.75), (0.6, -0.1), (0.55, 0.9), (0.35, 1.05), (0.3, 1.5), (0.1, 1.75), (-0.1, 1.75), (-0.3, 1.5), (-0.35, 1.05))]), 0.14)
    narrow(k, *ES, 7.0, [FIRST - 0.35 + STOREY * i for i in range(-2, 5)])
    narrow(k, *EN, 7.2, [FIRST - 0.35 + STOREY * i for i in range(-1, 5)])


def street_front(k):
    """Front towards Balassi Balint utca."""
    with k.along(ES[1], EN[0]) as L:
        xs = [L / 2 + BAY * i for i in range(-10, 11)]
        rows = [*regular(xs), Row(tuple(xs), FIRST - STOREY, W_, H_, frame=0, sill=0), Row(tuple(xs), 2.6, W_, 1.3, frame=0, sill=0)]
        with k.use("stone"):
            s.front(k, L, FOOT, TOP, rows, depth=0.22)
        for r in rows:
            shutters(k, r)


def courts(k):
    """Walls towards the two open courts, and the low buildings in them."""
    n, m = MID
    y0, y1 = 15.14, 37.1
    floors = range(-1, 5)
    line = lambda x0, x1, c: [abs(x1 - x0) / 2 + BAY * (i - (c - 1) / 2) for i in range(c)]
    wall(k, (WS[1][0], y0), (m, y0), regular(line(m, WS[1][0], 6), floors, far=False))
    wall(k, (n, y0), (WN[0][0], y0), regular(line(n, WN[0][0], 5), floors, far=False))
    wall(k, (m, y1), ES[0], regular(line(m, ES[0][0], 6), floors, far=False))
    wall(k, EN[1], (n, 40.1), regular(line(n, EN[1][0], 5), floors, far=False))
    # cross wing: regular windows and a field of small ones
    for a, b, big, small in (((m, y0), (m, y1), (11.2, 14.1, 17.0, 19.9), (2.2, 3.9, 5.6, 7.3)), ((n, 40.1), (n, y0), (3.2, 6.6, 10.0, 13.4), (16.6, 18.3, 20.0, 21.7))):
        with k.along(a, b) as L:
            tiny = [Row(small, FIRST + 1.25 * i, 0.75, 0.72, frame=0, sill=0, glass="small", flat=True, far=False) for i in range(-1, 14)]
            with k.use("stone"):
                s.front(k, L, FOOT, TOP, [*regular(big, floors), *tiny], depth=0.22)
            for r in regular(big, floors):
                shutters(k, r)
    # north: closed low building with a glass front; south: black glass box on pillars
    a, b = (-39.95, 41.3), (-41.32, 15.1)
    with k.along(a, b) as L:
        with k.use("stone"):
            lv.poly_face(k, sbox(0, HALL, L, 9.3).difference(sbox(1.0, 4.9, L - 1.4, 8.3)), 0)
            lv.rim(k, sbox(1.0, 4.9, L - 1.4, 8.3), 0, 0.5)
        pane(k, sbox(1.0, 4.9, L - 1.4, 8.3), 0.5, "band")
        with k.use("rubble"):
            lv.poly_face(k, sbox(0, FOOT, L, HALL), 0.6)
        pane(k, sbox(7, 0.9, L - 5, 3.6), 0.55, "band")
        with k.use("trim"):
            k.flat([(0, 0), (L, 0), (L, 0.65), (0, 0.65)], HALL, up=False)
    with k.use("pale"):
        k.flat([(-41.3, 15.1), (-27.5, 15.1), (-26.6, 37.0), (-39.9, 40.4)], 9.3)
    wall(k, (-27.5, 15.1), (-26.6, 37.0), [Row(s.spread(21.9, 6), 5.6, 1.85, 1.9, frame=0, sill=0)], z1=9.3)
    x0, x1, y0, y1 = 24.0, 31.5, 18.6, 34.0
    with k.use("trim"):
        for p, q in (((x0 - 6, y0), (x1, y0)), ((x1, y1), (x0 - 6, y1))):
            with k.along(p, q) as L:
                lv.poly_face(k, sbox(0, HALL, L, 9.5), 0)
        k.flat([(x0 - 6, y0), (x1, y0), (x1, y1), (x0 - 6, y1)], HALL, up=False)
        with k.along((x1, y0), (x1, y1)) as L:
            lv.poly_face(k, sbox(0, HALL, L, 9.5).difference(sbox(0.3, 4.3, L - 0.3, 9.25)), 0)
            lv.poly_face(k, sbox(0.3, 4.3, L - 0.3, 5.6), 0.12)
        for x, y in ((x1 - 1.0, y0 + 1.6), (x1 - 1.0, y0 + 3.0), (x1 - 1.0, y1 - 3.4), (x1 - 1.0, y1 - 1.8)):
            k.box(0.4, 0.4, HALL - FOOT, x, y, FOOT, top=False)
    with k.along((x1, y0), (x1, y1)) as L:
        pane(k, sbox(0.3, 5.6, L - 0.3, 9.25), 0.3, "black")
    pane_ = [(x0, y0 + 0.5), (x0, y1 - 0.5)]
    with k.along(*pane_) as L:
        pane(k, sbox(0, FOOT, L, HALL), 0, "black")
    with k.use("pale"):
        k.flat([(MID[1], y0), (x1, y0), (x1, y1), (MID[1], y1)], 9.5)


def roofs(k):
    with k.use("roof"):
        k.flat([(-X, 0), (X, 0), WS[1], WN[0]], TOP)
        k.flat([EN[1], ES[0], ES[1], EN[0]], TOP)
        n, m = MID
        k.flat(Polygon([(n, 15.1), (m, 15.1), (m, 37.1), (n, 40.1)]).difference(sbox(-6.3, 14.6, 6.3, 34.9)), TOP - 0.02)
    # penthouse behind a band of windows, with a thin slab over it, on both long wings
    for x0, x1, y0, y1, side in ((-39.5, 40.2, 1.3, 13.5, 0), (-36.0, 42.6, 42.1, 54.1, 1)):
        ring = [(x0, y0), (x1, y0 - 4.7 * side), (x1, y1 - 4.7 * side), (x0, y1)]
        z1 = 30.55
        with k.use("trim"):
            for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
                with k.along(a, b) as L:
                    lv.poly_face(k, sbox(0, TOP, L, z1 + 0.32), 0)
                    if i == (2 if side else 0):
                        pane(k, sbox(0.3, TOP + 0.25, L - 0.3, z1 - 0.12), -0.04, "band")
                    if i == 1:
                        pane(k, sbox(1.5, TOP + 0.25, L - 5.0, z1 - 0.12), -0.04, "band")
            slab = [(x0 - 2.0, -0.95), (x1 + 1.5, -0.95), (x1 + 1.9, 9.5), (x0 - 1.6, 12.0)] if not side else [(x0 - 1.5, 44.0), (x1 + 0.9, 38.5), (x1 + 1.4, 51.2), (x0 - 2.7, 56.6)]
            k.prism(slab, z1, z1 + 0.3, bottom=True)
        with k.use("roof"):
            k.flat(ring, z1 + 0.32)
    # higher block in the middle, round the inner court
    n, m, y0, y1 = MID[0], MID[1], 4.6, 47.6
    out, court = [(n, y0), (m, y0), (m, y1), (n, y1)], [(-6.3, 14.6), (6.3, 14.6), (6.3, 34.9), (-6.3, 34.9)]
    with k.use("trim" if k.lod == 2 else "stone"):
        for a, b in zip(out, out[1:] + out[:1]):
            with k.along(a, b) as L:
                lv.poly_face(k, sbox(0, TOP - 0.1, L, HIGH), 0)
        c = court[::-1]
        for a, b in zip(c, c[1:] + c[:1]):
            with k.along(a, b) as L:
                lv.poly_face(k, sbox(0, 0, L, HIGH), 0)
                for r in regular(s.spread(L, 3 if L < 15 else 5), range(-2, 6)):
                    s.far_row(k, r, -0.05)
    with k.use("floor"):
        k.flat(court, 0.0)
    with k.use("pale"):
        edge = g8.inset(out, -0.12)
        k.prism(edge, HIGH - 0.05, HIGH + 0.15, bottom=True, top=False)
        k.flat(Polygon(edge).difference(Polygon(court)), HIGH + 0.15)
        if k.lod < 2:
            for x, y, w, d, h in ((-10, 10, 2.4, 1.6, 1.4), (11, 24, 1.5, 3.0, 1.2), (-12, 30, 1.2, 1.2, 1.8), (2, 41, 3.0, 1.6, 1.3)):
                k.box(w, d, h, x, y, HIGH)


def build(k):
    materials(k)
    quay_front(k)
    ends(k)
    street_front(k)
    courts(k)
    roofs(k)


if __name__ == "__main__":
    s.write("white_house", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r11764"], info={"name": "Fehér Ház", "name_en": "White House", "year": 1947})
