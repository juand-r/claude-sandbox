"""Corvin cinema, Budapest, Corvin koz (Emil Bauer, 1922): yellow hall in the round court, entrance with three doors on curved steps, two reliefs, round bay with a clock, thick round corners, green metal roof.

Looked up: outline, year and architect from OpenStreetMap.
Measured: front in one photograph (scale from the porch in the aerial photograph of 2016, 10.8 m), whose camera is good to about 0.3 m; heights of the sides follow the front.
Seen: south side with its porch in two photographs. The billboards and the signs of the cinema are left out (names of today).
Guessed: north side (drawn like the south side), back, number of windows in the long recess, height of the metal roof (within about 1 m).
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_14 as s14  # noqa: E402
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FOOT, Row, disc, g8, lv, pane  # noqa: E402

E, N, FRONT, GROUND = 2315.13, -1302.68, 275.2, 103.34 + 0.12             # origin in the middle of the front line of the map
Y = 3.3                                                                   # front wall
PORCH_Y, PW = -1.3, 5.4                                                   # porch: front plane, half width
CX, CY, CR = 10.5, 14.8, 10.7                                             # round corners: centre, radius
SIDE, NICHE = 15.9, 13.71                                                 # planes of the long sides
BAYS = (24.0, 33.9, 51.65, 63.8, 67.6)                                    # where the sides jump
FLOOR = 1.2                                                               # terrace before the doors
CORNICE, TOP = 8.45, 10.0
HALL, HALL_Y, EAVE, RIDGE = 10.8, 7.6, 12.2, 14.6                         # upper hall: half width, front gable
YELLOW = "#e2bb3e"
CLEAN = 0.7                                                                # roughness of the painted white parts: up to 0.7 the shader adds no streaks and soot


def materials(k):
    k.material("wall", YELLOW, pattern="bands", size=(4.0, 0.52), color2="#b08a2a", line=0.03, vary=0.03)
    k.material("plain", YELLOW, vary=0.03)
    k.material("plinth", "#75342b", pattern="bands", size=(4.0, 0.45), color2="#55241e", line=0.03, vary=0.05)
    k.material("trim", "#e9e9e6", vary=0.03, rough=CLEAN)
    k.material("carved", "#e4e4e0", pattern="scales", size=(0.26, 0.5), vary=0.06, rough=CLEAN)
    k.material("stone", "#b9b0a2", vary=0.06)
    k.material("relief", "#b09a80", rough=0.85, vary=0.12)
    k.material("figure", "#a19a90", rough=0.85, vary=0.1)
    k.material("step", "#9d8f84", vary=0.08)
    k.material("pillar", "#a3a9af", vary=0.03)
    k.material("glass", "#3a4148", rough=0.12, kind="window", pattern="panes", size=(0.42, 0.42), color2="#c9cbca", line=0.05, lit=0.4)
    k.material("doorglass", "#30363c", rough=0.1, kind="window", pattern="panes", size=(0.85, 0.72), color2="#8d949a", line=0.13, lit=0.8)
    k.material("metal", "#87a383", rough=0.55, pattern="seams", size=(0.6, 9.0), vary=0.05)
    k.material("flat", "#a9aeb0", vary=0.05)
    k.material("white", "#e6e7e6", vary=0.03, rough=CLEAN)
    k.material("dial", "#9fb0b8", rough=0.5)
    k.material("marks", "#2e3a40", rough=0.5)
    k.material("rail", "#8d98a0", rough=0.5, metal=0.3)
    s.rows_material(k, YELLOW)


def crown(k, path, top=TOP, z=CORNICE):
    """White frieze and cornice, parapet with its coping."""
    with k.use("trim"):
        if k.lod < 2:
            lv.sweep(k, [(0.05, z - 0.55), (0.05, z), (0, z)] if k.lod else [(0.0, z - 0.55), (0.07, z - 0.5), (0.07, z), (0, z)], path, False, 0)
        s.mould(k, path, 0.5, 0.75, z)
    if k.lod == 0:
        with k.use("plain"):
            s.mould(k, path, 0.12, 0.16, top - 0.16, kind="crown")


def bay(k, L, xs, doors=(), top=TOP, low=True, plinth=True, strips=True):
    """Straight piece of the long sides: windows above each other at xs (one of them a door with a white frame where doors says so)."""
    win = tuple(x for x in xs)
    rows = [Row(win, 6.55, 0.85, 1.5, frame=0, sill=0)]
    low_xs = tuple(x for x in xs if x not in doors)
    if low and low_xs:
        rows.append(Row(low_xs, 3.3, 0.85, 1.2, frame=0, sill=0))
    if doors:
        rows.append(Row(tuple(doors), 0.1, 1.5, 2.9, fill="window", glass="doorglass", frame=0, sill=0, far=False))
    with k.use("wall"):
        s.front(k, L, FOOT, top, rows, depth=0.2)
    if k.lod < 2 and plinth:
        with k.use("plinth"):
            edges = [0.0, *[e for d in doors for e in (d - 1.15, d + 1.15)], L]
            for a, b in zip(edges[::2], edges[1::2]):
                s.slab(k, a, b, FOOT, 1.35, 0.08, bottom=False, ends=False)
    if k.lod == 0:
        with k.use("trim"):
            for x in xs:                                                     # sill on brackets with a knob
                s.slab(k, x - 0.6, x + 0.6, 6.1, 6.28, 0.24); s.slab(k, x - 0.48, x + 0.48, 5.88, 6.1, 0.14)
                g8.relief(k, disc(x, 5.6, 0.13, 6), 0.12)
            for d in doors:
                g8.relief(k, sbox(d - 1.12, FOOT, d + 1.12, 3.45).difference(sbox(d - 0.75, -3, d + 0.75, 3.0)), 0.22)
        if strips:
            edges = [0.35, *[(a + b) / 2 for a, b in zip(xs[:-1], xs[1:])], L - 0.35]
            with k.use("wall"):
                for x in edges:
                    s.slab(k, x - 0.33, x + 0.33, 1.35, top - 0.2, 0.1, top=True, bottom=False)
            with k.use("trim"):
                for x in edges:
                    s.slab(k, x - 0.36, x + 0.36, CORNICE - 0.9 + top - TOP, CORNICE - 0.5 + top - TOP, 0.2)


def body(k):
    n = 9 if k.lod == 0 else 6 if k.lod == 1 else 4
    a1 = math.atan2(BAYS[0] - CY, SIDE - CX)
    arc = [(CX + CR * math.cos(t), CY + CR * math.sin(t)) for t in np.linspace(-math.pi / 2, a1, n + 1)]
    for q in k.mirrored():
        # front: relief over three small windows
        with k.along((0, Y), (CX, Y)) as L:
            rows = [Row((6.55, 8.65), 2.8, 0.98, 1.32, frame=0.07, sill=0.1), Row((3.45,), 6.93, 0.55, 0.82, frame=0, sill=0, far=False)]
            with k.use("wall"):
                s.front(k, L, FOOT, TOP, rows, depth=0.2)
            relief(k, 8.7)
            if k.lod == 0:
                with k.use("wall"):
                    s.slab(k, 4.35, 5.25, FLOOR, TOP, 0.16, bottom=False)
                with k.use("trim"):                                              # volutes under the cornice
                    s.slab(k, 4.3, 5.3, 8.05, 8.45, 0.3)
                    for x in (4.52, 5.08):
                        g8.relief(k, disc(x, 8.0, 0.2, 8), 0.27)
        crown(k, [(4.3, Y), (CX, Y), *arc[1:]] if k.lod < 2 else [(4.3, Y), (CX, Y)])
        with k.use("wall"), k.along((CX, Y), arc[0]) as L:
            lv.poly_face(k, sbox(0, FOOT, L, TOP), 0)
        for i, (a, b) in enumerate(zip(arc[:-1], arc[1:])):
            with k.along(a, b) as L:
                if k.lod == 2:
                    with k.use("wall"):
                        lv.poly_face(k, sbox(0, FOOT, L, TOP), 0)
                    with k.use("trim"):
                        lv.poly_face(k, sbox(0, 8.0, L, 9.2), -0.05)
                    continue
                door = k.lod == 0 and i in (3, 5) or k.lod == 1 and i in (2, 3)
                bay(k, L, (L / 2,), (L / 2,) if door else (), strips=False)
                if k.lod == 0:
                    with k.use("wall"):
                        s.slab(k, 0, 0.3, 1.35, TOP - 0.2, 0.09, bottom=False); s.slab(k, L - 0.3, L, 1.35, TOP - 0.2, 0.09, bottom=False)
                    with k.use("trim"):
                        s.slab(k, 0, 0.36, 7.55, 7.95, 0.18); s.slab(k, L - 0.36, L, 7.55, 7.95, 0.18)
        # long side: three windows, recess with the porch, higher part at the back
        y0, y1, y2, y3, y4 = BAYS
        path = [(SIDE, y0), (SIDE, y1), (NICHE, y1), (NICHE, y2)]
        with k.along(path[0], path[1]) as L:
            bay(k, L, s.spread(L, 3, 0.4))
        with k.along(path[1], path[2]) as L, k.use("wall"):
            lv.poly_face(k, sbox(0, FOOT, L, TOP), 0)
        with k.along(path[2], path[3]) as L:
            xs = s.spread(L, 6, 0.3)
            bay(k, L, xs, low=False)
            low = Row(xs[3:], 3.3, 0.85, 1.2, frame=0, sill=0, flat=True)
            for x in low.xs if k.lod < 2 else ():
                pane(k, sbox(x - 0.43, 3.3, x + 0.43, 4.5), -0.03 if k.lod == 0 else -0.07, "glass")
            side_porch(k)
        crown(k, [arc[-1], *path[1:]])
        top = TOP + 1.2
        rear = [(NICHE, y2), (SIDE, y2), (SIDE, y3), (NICHE, y3), (NICHE, y4)]
        for i, (a, b) in enumerate(zip(rear[:-1], rear[1:])):
            with k.along(a, b) as L:
                if i == 1:
                    bay(k, L, s.spread(L, 3, 0.5), top=top)
                else:
                    with k.use("wall"):
                        lv.poly_face(k, sbox(0, FOOT, L, top), 0)
        crown(k, rear, top, CORNICE + 1.2)
        with k.use("wall"):                                                    # step between the two flat roofs
            lv.quads(k, [[(0, y2, TOP - 0.1), (NICHE, y2, TOP - 0.1), (NICHE, y2, top), (0, y2, top)]])
        with k.use("flat"):                                                    # flat roofs behind the parapets
            k.flat([(0, Y), (CX, Y), *arc, (SIDE, y1), (NICHE, y1), (NICHE, y2), (0, y2)], TOP - 0.03)
            k.flat([(0, y2), (SIDE, y2), (SIDE, y3), (NICHE, y3), (NICHE, y4), (0, y4)], top - 0.03)
    with k.along((NICHE, BAYS[4]), (-NICHE, BAYS[4])) as L:
        bay(k, L, s.spread(L, 6, 1.0), top=TOP + 1.2)
        crown(k, [(0, 0), (L, 0)], TOP + 1.2, CORNICE + 1.2)


def relief(k, x):
    """Panel with standing figures in a white frame."""
    a, b, z0, z1 = x - 2.75, x + 2.75, 5.12, 7.15
    if k.lod == 2:
        return pane(k, sbox(a, z0, b, z1), -0.06, "relief")
    with k.use("trim"):
        g8.relief(k, sbox(a - 0.12, z0 - 0.12, b + 0.12, z1 + 0.12).difference(sbox(a, z0, b, z1)), 0.09)
    pane(k, sbox(a, z0, b, z1), -0.02, "relief")
    if k.lod == 0:
        with k.use("relief"):
            for i in range(11):
                u, h, w = a + 0.3 + 0.49 * i + (0.0, 0.12, -0.1, 0.06)[i % 4], (1.7, 1.05, 1.8, 1.35, 1.62, 0.85, 1.74)[i * 3 % 7], (0.24, 0.31, 0.27, 0.2)[i * 3 % 4]
                lean = (0.05, -0.07, 0.03)[i % 3]
                body_ = [(u - w, z0), (u + w, z0), (u + w * 0.8, z0 + h * 0.45), (u + w + lean, z0 + h * 0.78), (u + 0.07 + lean, z0 + h * 0.84), (u + 0.1 + lean, z0 + h * 0.97), (u + lean, z0 + h), (u - 0.1 + lean, z0 + h * 0.96),
                         (u - 0.07 + lean, z0 + h * 0.84), (u - w + lean, z0 + h * 0.76), (u - w * 0.75, z0 + h * 0.45)]
                g8.relief(k, Polygon(body_).buffer(0), 0.14 - 0.03 * (i % 2), -0.02)


# ---- entrance ----------------------------------------------------------------------------------------------------------------------------

def bird(k, x, y, z, turn):
    """Raven of the king on the parapet."""
    c = [("cap", 0, 0.22, 0.6, 0, -0.1, 1.0, 0.17, 0.2), ("cap", 0, -0.12, 1.02, 0, -0.2, 1.3, 0.14, 0.1), (0, -0.24, 1.36, 0.1, 0.13, 0.1), ("cap", 0, -0.33, 1.37, 0, -0.52, 1.27, 0.055, 0.02), ("cap", 0, 0.28, 0.55, 0, 0.5, 0.16, 0.11, 0.07)]
    for q in (-1, 1):                                                      # folded wings, legs
        c += [("cap", q * 0.15, -0.08, 1.02, q * 0.1, 0.36, 0.42, 0.11, 0.05), ("cap", q * 0.08, 0.02, 0.62, q * 0.09, -0.02, 0.2, 0.08, 0.05)]
    with k.at(x, y, z, yaw=turn), k.use("figure"), k.nocollide():
        k.box(0.7, 0.8, 0.2, 0, 0.05)
        k.blobs(c, 0.045, tris=420)


def child(k, x, y, z, turn):
    """Sitting child with a large head, 0.9 m, looks towards -y."""
    c = [(0, 0.02, 0.36, 0.17, 0.15, 0.27), (0, 0, 0.56, 0.18, 0.12, 0.1), (0, -0.03, 0.78, 0.13, 0.14, 0.15)]
    for q in (-1, 1):
        c += [("cap", q * 0.09, -0.05, 0.17, q * 0.12, -0.36, 0.36, 0.1, 0.08), ("cap", q * 0.12, -0.36, 0.36, q * 0.11, -0.42, 0.06, 0.075, 0.05), ("cap", q * 0.17, -0.02, 0.55, q * 0.12, -0.34, 0.52, 0.06, 0.05)]
    with k.at(x, y, z, yaw=turn):
        k.blobs(c, 0.04, tris=230)


def porch(k):
    """Entrance: three doors in white frames under a thin canopy, parapet with ravens and the group round the head of king Matthias."""
    w, y = PW, PORCH_Y
    with k.at(0, y):
        xs = (-3.45, 0, 3.45)
        holes = [sbox(x - 0.85, FLOOR + 0.02, x + 0.85, 4.2) for x in xs]
        e = 0.45 if k.lod < 2 else 0.0                                         # rounded corners, square ones far away
        wall = sbox(-w + e, FOOT, w - e, 5.0)
        for h in holes:
            wall = wall.difference(h)
        with k.use("plain"):
            lv.poly_face(k, wall, 0)
            for q in (-1, 1):
                lv.quads(k, [[(q * w, e, FOOT), (q * w, Y - y, FOOT), (q * w, Y - y, 5.0), (q * w, e, 5.0)][::q]])
        for x, h in zip(xs, holes):
            with k.use("trim"):
                lv.rim(k, h, 0, 0.45)
                if k.lod < 2:
                    f = sbox(x - 1.62, FLOOR, x + 1.62, 4.9).difference(sbox(x - 0.85, FLOOR - 1, x + 0.85, 4.2))
                    g8.relief(k, f, 0.12)
                    if k.lod == 0:
                        g8.relief(k, sbox(x - 1.4, FLOOR, x + 1.4, 4.68).difference(sbox(x - 1.05, FLOOR - 1, x + 1.05, 4.4)), 0.2)
            pane(k, h, 0.45, "doorglass")
        with k.use("pillar"):
            for q in (-1, 1) if k.lod < 2 else ():
                k.lathe([(0.45, FOOT), (0.45, 5.0)], 12 if k.lod == 0 else 6, q * (w - 0.45), 0.45, crease=60)
        with k.use("plain"):
            out = 0.55 if k.lod < 2 else 0.3
            k.box(2 * w + 2 * out, Y - y + out, 0.22, 0, (Y - y - out) / 2, 4.95, bottom=True)
            k.box(2 * w, Y - y, 6.05 - 5.17, 0, (Y - y) / 2, 5.17)
        if k.lod == 0:
            with k.use("trim"):
                k.box(2 * w + 0.1, 0.3, 0.06, 0, 0.12, 6.05)
        for q in (-1, 1):
            if k.lod < 2:
                bird(k, q * (w - 0.45), 0.45, 6.05, q * 70)                 # they look away from the door
            k.lamp(q * 1.72, -0.35, 4.7, 9)
    # group: medallion between children
    with k.at(0, y + 0.6, 6.05, scale=1.18), k.use("figure"), k.nocollide():
        if k.lod < 2:
            k.box(2.5, 0.6, 0.12)
            o = s.arch(0, 0.12, 0.95, 1.45, 8)
            lv.poly_face(k, o, -0.22); lv.rim(k, o, -0.22, 0.2); lv.poly_face(k, o, 0.2, flip=True)
            if k.lod == 0:
                g8.relief(k, disc(0.02, 0.92, 0.27, 10).union(sbox(-0.22, 0.3, 0.2, 0.75)), 0.12, -0.22)
                for q in (-1, 1):
                    child(k, q * 0.92, -0.05, 0.1, -q * 55)
                    child(k, q * 0.56, 0.05, 0.62, -q * 35)
                    k.box(0.5, 0.4, 0.62, q * 0.6, 0.08, 0.1)
        else:
            k.box(1.6, 0.4, 1.3)
    # round bay with a clock
    r = 2.55
    n = 14 if k.lod == 0 else 8 if k.lod == 1 else 5
    pts = [(r * math.sin(t), Y + 0.15 - r * math.cos(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, n + 1)]
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        with k.along(a, b) as L:
            with k.use("plain"):
                lv.poly_face(k, sbox(0, 6.0, L, 9.1), 0)
            if k.lod == 0 and i % 2 == 0 and 2 <= i <= 12 or k.lod == 1 and 1 < i < 6:
                pane(k, sbox(0.02, 6.3, L - 0.02, 7.85), -0.02, "glass")
            elif k.lod == 0:
                with k.use("plain"):
                    s.slab(k, 0.02, L - 0.02, 6.05, 7.9, 0.12, top=False, bottom=False)
    with k.use("carved"):
        if k.lod == 0:
            lv.sweep(k, [(0.1, 8.25), (0.32, 8.35), (0.32, 8.85), (0.1, 8.95)], pts, False, 0)
    with k.use("plain"):
        s.mould(k, pts, 0.34, 0.3, 7.95, kind="string"); s.mould(k, pts, 0.36, 0.3, 8.95, kind="crown")
        k.flat(pts, 9.12)
    if k.lod < 2:
        with k.at(0, 1.35), k.use("pillar"):
            k.box(0.5, 0.3, 0.45, 0, 0.18, 9.1)
            lv.rim(k, disc(0, 10.2, 0.8, 14 if k.lod == 0 else 8), -0.02, 0.3)
            lv.poly_face(k, disc(0, 10.2, 0.8, 14 if k.lod == 0 else 8), 0.3, flip=True)
        s14.clock(k, 0, 10.2, 0.86, 1.36, "dial", "marks", 11.92)


def steps(k):
    """Curved steps between two low walls, landing before the doors, balls of stone on drums."""
    c, n = 24.0, 8 if k.lod == 0 else 4
    half, y0 = 7.4, -3.9
    rise = FLOOR / 8

    def edge(d, m):
        R = c - y0 + d
        return [(x, c - math.sqrt(R * R - x * x)) for x in np.linspace(-half, half, m + 1)]
    m = 8 if k.lod == 0 else 4 if k.lod == 1 else 2
    with k.use("step"):
        if k.lod == 2:
            top, low = edge(0, 2), edge(2.7, 2)
            lv.quads(k, [[(*low[i], -0.3), (*low[i + 1], -0.3), (*top[i + 1], FLOOR), (*top[i], FLOOR)] for i in range(2)])
        else:
            for i in range(8):
                z1 = FLOOR - rise * i
                e, f = edge(0.36 * i, m), edge(0.36 * (i + 1), m)
                z0 = z1 - rise if i < 7 else -0.5
                q = [[(*e[j], z0), (*e[j + 1], z0), (*e[j + 1], z1), (*e[j], z1)] for j in range(m)]
                if i < 7:
                    q += [[(*f[j], z0), (*f[j + 1], z0), (*e[j + 1], z0), (*e[j], z0)] for j in range(m)]
                lv.quads(k, q)
        k.flat([*edge(0, m), (half, Y), (-half, Y)], FLOOR)
    for q in (-1, 1):
        with k.use("stone"):
            x = q * (half + 0.18)
            y1 = edge(0, 2)[0][1] - 0.2
            lv.quads(k, [[(q * half, Y, -0.5), (q * half, y1, -0.5), (q * half, y1, FLOOR), (q * half, Y, FLOOR)][::-q]] if k.lod == 2 else [])
            if k.lod < 2:
                k.box(0.36, Y - y1, FLOOR + 0.12 + 0.5, x, (Y + y1) / 2, -0.5)
                a, b = y1 - 2.9, y1
                with k.at(x):
                    p = [(a, -0.5), (b, -0.5), (b, FLOOR + 0.12), (a, 0.2)]
                    lv.quads(k, [[(0.18, *p[0]), (0.18, *p[1]), (0.18, *p[2]), (0.18, *p[3])], [(-0.18, *p[1]), (-0.18, *p[0]), (-0.18, *p[3]), (-0.18, *p[2])], [(-0.18, *p[3]), (0.18, *p[3]), (0.18, *p[2]), (-0.18, *p[2])], [(-0.18, *p[0]), (0.18, *p[0]), (0.18, *p[3]), (-0.18, *p[3])]])
                bx, by = q * (half + 1.15), y1 - 2.6
                n = 12 if k.lod == 0 else 6
                k.lathe([(0.8, -0.5), (0.8, 0.75), (0.0, 0.8)], n, bx, by, crease=40)
                k.lathe([(0.62 * math.cos(t), 1.36 + 0.62 * math.sin(t)) for t in np.linspace(-1.35, math.pi / 2, 7 if k.lod == 0 else 4)], n, bx, by, crease=60)
        if k.lod == 0:
            with k.use("rail"):
                x = q * (half + 0.18)
                for z in (0.55, 0.95):
                    k.beam((x, y1, FLOOR + z), (x, Y - 0.1, FLOOR + z), 0.05); k.beam((x, y1 - 2.7, 0.35 + z), (x, y1, FLOOR + z), 0.05)
                for y, z in ((y1 - 2.7, 0.2), (y1 - 1.3, 0.7), (y1, 1.25), (y1 + 1.7, 1.25), (y1 + 3.4, 1.25), (Y - 0.4, 1.25)):
                    k.box(0.09, 0.09, 1.15, x, y, z)


def side_porch(k):
    """Porch of the side entrance in the frame of the recessed wall."""
    x0, x1, d = 0.25, 9.6, 2.7
    pillars = (x0 + 0.5, 3.35, 6.2, x1 - 0.5)
    doors = (2.0, 4.75, 7.6)
    with k.use("plain"):
        k.box(x1 - x0, d, 0.9, (x0 + x1) / 2, -d / 2, 4.2, bottom=True)
        for x in pillars:
            k.box(0.95 if k.lod < 2 else 0.7, 0.8, 4.2 - 0.5, x, -d + 0.45, 0.5, top=False)
    with k.use("stone"):
        for x in pillars:
            k.box(1.0, 0.85, 1.0, x, -d + 0.45, -0.5)
        k.box(x1 - x0 - 0.2, d - 0.2, 0.4 + 0.5, (x0 + x1) / 2, -(d - 0.2) / 2, -0.5)
    for x in doors:
        pane(k, sbox(x - 0.85, 0.45, x + 0.85, 3.3), -0.05, "doorglass")
    with k.use("flat"):
        k.box(x1 - x0 + 0.16, d + 0.12, 0.08, (x0 + x1) / 2, -d / 2, 5.1)
    if k.lod < 2:
        bird(k, x0 + 0.6, -d + 0.6, 5.18, -60)
    k.lamp((x0 + x1) / 2, -d / 2, 4.0, 8)


def hall(k):
    """White gable and metal roof over the auditorium, wider and hipped over the stage."""
    a, y0, y1, y2 = HALL, HALL_Y, BAYS[2], BAYS[4]
    with k.use("white"):
        lv.poly_face(k, Polygon([(-a, TOP - 0.4), (a, TOP - 0.4), (a, EAVE), (0, RIDGE), (-a, EAVE)]), y0)
        for q in k.mirrored():
            lv.quads(k, [[(a, y0, TOP - 0.4), (a, y1, TOP - 0.4), (a, y1, EAVE), (a, y0, EAVE)]])
    slope = (RIDGE - EAVE) / a
    o, w = 0.3, SIDE - 0.4
    z = lambda x: RIDGE - slope * abs(x)
    with k.use("metal"):
        for q in k.mirrored():
            b, y = a + 0.05, y0 - (o if k.lod < 2 else 0.0)
            lv.quads(k, [[(b, y, z(b)), (b, y1, z(b)), (0, y1, RIDGE + 0.02), (0, y, RIDGE + 0.02)]])
            if k.lod < 2:                                                      # edge of the roof before the gable
                lv.quads(k, [[(0, y, RIDGE - 0.2), (b, y, z(b) - 0.22), (b, y, z(b)), (0, y, RIDGE + 0.02)], [(0, y0, RIDGE - 0.2), (b, y0, z(b) - 0.22), (b, y, z(b) - 0.22), (0, y, RIDGE - 0.2)], [(b, y, z(b) - 0.22), (b, y0, z(b) - 0.22), (b, y0, z(b)), (b, y, z(b))]])
            t = TOP + 1.2
            lv.quads(k, [[(w, y1, t), (w, y2 - 1.0, t), (0, y2 - 9.0, RIDGE + 0.02), (0, y1, RIDGE + 0.02)]])
            lv.tris(k, [[(w, y1, t), (0, y1, RIDGE + 0.02), (0, y1, t)]])
        lv.tris(k, [[(w, y2 - 1.0, TOP + 1.2), (-w, y2 - 1.0, TOP + 1.2), (0, y2 - 9.0, RIDGE + 0.02)]])


def build(k):
    materials(k)
    body(k)
    porch(k)
    steps(k)
    hall(k)


if __name__ == "__main__":
    s.write("corvin_cinema", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w26734077"], info={"name": "Corvin mozi", "name_en": "Corvin cinema", "year": 1922, "architect": "Bauer Emil"})
