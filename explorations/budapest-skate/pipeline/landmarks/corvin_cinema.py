"""Corvin cinema, Budapest, Corvin koz (Emil Bauer, 1922): yellow hall in the round court, entrance with three doors on curved steps, two reliefs, round bay with a clock, thick round corners, green metal roof.

Looked up: outline, year and architect from OpenStreetMap.
Measured: front in one photograph (scale from the porch in the aerial photograph of 2016, 10.8 m), whose camera is good to about 0.3 m; heights of the sides follow the front.
Seen: south side with its porch in two photographs; reliefs, ravens, group of children, plaques and the fountain in the left court in photographs from near by, their figures simplified.
The billboards and the signs of the cinema are left out (names of today, pipeline/pack_names.py).
Guessed: north side (drawn like the south side), back, number of windows in the long recess, height of the metal roof (within about 1 m).
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_carved as cv  # noqa: E402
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
    k.material("wall", YELLOW, pattern="rustic", size=(60.0, 0.52), color2="#a8852c", line=0.011, strength=0.55, vary=0.012, rough=CLEAN)
    k.material("plain", YELLOW, vary=0.03, rough=CLEAN)
    k.material("plinth", "#75342b", pattern="rustic", size=(60.0, 0.45), color2="#55241e", line=0.012, strength=0.5, vary=0.02)
    k.material("trim", "#e9e9e6", vary=0.03, rough=CLEAN)
    k.material("carved", "#e4e4e0", pattern="scales", size=(0.26, 0.5), vary=0.06, rough=CLEAN)
    k.material("stone", "#b9b0a2", vary=0.06)
    k.material("relief", "#b09a80", rough=0.85, vary=0.12)
    k.material("figure", "#a19a90", rough=0.85, vary=0.1)
    k.material("step", "#9d8f84", vary=0.08)
    k.material("pillar", "#a3a9af", vary=0.03)
    k.material("glass", "#3a4148", rough=0.12, kind="window", pattern="panes", size=(0.42, 0.42), color2="#dcdcd6", line=0.07, lit=0.4)
    k.material("doorglass", "#30363c", rough=0.1, kind="window", pattern="panes", size=(0.8, 1.6), color2="#8d949a", line=0.15, lit=0.8)
    k.material("metal", "#87a383", rough=0.55, pattern="seams", size=(0.6, 9.0), vary=0.05)
    k.material("flat", "#a9aeb0", vary=0.05)
    k.material("white", "#e6e7e6", vary=0.03, rough=CLEAN)
    k.material("dial", "#5f8a8c", rough=0.5)
    k.material("marks", "#2c3f63", rough=0.5)
    k.material("rail", "#8d98a0", rough=0.5, metal=0.3)
    s.rows_material(k, YELLOW)
    k.material("fence", "#8d98a0", rough=0.5, metal=0.3, pattern="lattice", size=(0.13, 1000.0), line=0.025)
    k.material("cream", "#ead9a4", vary=0.03, rough=CLEAN)
    k.material("plaque", "#1f2021", rough=0.35, pattern="rustic", size=(40.0, 0.085), color2="#7d6c44", line=0.006, strength=0.6, vary=0.02)
    k.material("zinc", "#9aa1a4", rough=0.5, metal=0.3, vary=0.05)
    k.material("dark", "#2b2e31", rough=0.4)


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
    rows = [Row(win, 6.55, 0.85, 1.5, frame=0, sill=0, bars=(2, 0, 3))]
    low_xs = tuple(x for x in xs if x not in doors)
    if low and low_xs:
        rows.append(Row(low_xs, 3.3, 0.85, 1.2, frame=0, sill=0, bars=(2, 0, 3)))
    if doors:
        rows.append(Row(tuple(doors), 0.1, 1.5, 2.9, fill="window", glass="doorglass", frame=0, sill=0, far=False, bars=(2, 0.64, 1)))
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
            rows = [Row((6.55, 8.65), 2.8, 0.98, 1.32, frame=0.0, sill=0.1, bars=(2, 0, 3)), Row((3.45,), 6.93, 0.55, 0.82, frame=0, sill=0, far=False, bars=(2, 0, 2))]
            with k.use("wall"):
                s.front(k, L, FOOT, TOP, rows, depth=0.2)
            relief(k, 8.7, q)
            plaques(k, q)
            if k.lod == 0:
                with k.use("wall"):
                    s.slab(k, 4.35, 5.25, FLOOR, TOP, 0.16, bottom=False)
                with k.use("trim"):                                              # volutes under the cornice
                    s.slab(k, 4.3, 5.3, 8.05, 8.45, 0.3)
                    s.slab(k, 4.42, 5.18, 7.72, 8.06, 0.2, top=False)
                cv.carve(k, cv.both(cv.put(cv.scroll(0.17, 1.2, 0.06), 0.3, 0.0)) + cv.put(cv.leaves(0.26, 3, 120), 0, -0.05), 170, "figure", x=4.8, z=7.95, y=-0.2)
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
                s.glazed(k, sbox(x - 0.43, 3.3, x + 0.43, 4.5), -0.03 if k.lod == 0 else -0.07, "glass", 2, 0, 3)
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


def scene(q):
    """Figures of the two reliefs, x from the middle of the panel. Left: king Matthias among his people; right: his entry on horseback."""
    if q < 0:
        people = [(-2.45, 1.5, "stand", 1), (-2.1, 1.72, "reach", 1), (-1.75, 1.5, "stand", 1), (-1.45, 1.66, "up", 1), (-1.0, 1.3, "kneel", 1), (-0.62, 1.45, "stand", 1), (-0.1, 1.9, "reach", 1), (0.42, 1.2, "kneel", -1),
                  (0.8, 1.55, "reach", -1), (1.2, 1.7, "stand", -1), (1.55, 1.5, "stand", -1), (1.95, 1.72, "reach", -1), (2.4, 1.62, "stand", -1)]
        more = [(-0.1, -0.1, 1.05, 0.28, 0.12, 0.5), ("cap", -1.25, -0.06, 0.1, -0.5, -0.06, 0.1, 0.12, 0.1)]
    else:                                                                  # drawn in the mirrored half: x runs outwards
        people = [(-2.5, 1.55, "stand", 1), (-2.15, 1.7, "stand", 1), (0.55, 1.5, "reach", -1), (0.95, 1.7, "stand", -1), (1.3, 1.45, "stand", -1), (1.65, 1.68, "up", -1), (2.05, 1.5, "stand", -1), (2.45, 1.64, "stand", -1)]
        more = cv.put(cv.horse(1.95), -0.75, 0.0) + [("cap", -1.9, -0.05, 0.9, -1.9, -0.05, 1.95, 0.03, 0.03), ("cap", 1.05, -0.05, 1.2, 1.05, -0.05, 1.98, 0.03, 0.03), (1.25, -0.05, 1.8, 0.2, 0.06, 0.15)]
    spec = list(more)
    for i, (x, h, pose, turn) in enumerate(people):
        spec += cv.put(cv.person(h, pose, turn, i), x, 0.02)
    return [b if b[0] == "cap" else tuple(b[:9]) for b in spec]


def relief(k, x, q):
    """Panel with round figures in a white frame."""
    a, b, z0, z1 = x - 2.75, x + 2.75, 5.12, 7.15
    if k.lod == 2:
        return pane(k, sbox(a, z0, b, z1), -0.06, "relief")
    with k.use("trim"):
        for d, e in ((0.16, 0.1), (0.05, 0.15)):
            g8.relief(k, sbox(a - d, z0 - d, b + d, z1 + d).difference(sbox(a, z0, b, z1)), e)
    pane(k, sbox(a, z0, b, z1), -0.02, "relief")
    cv.carve(k, scene(q), 1000, "relief", x, z0, -0.02, (1.0, 0.62, 1.0), res=0.035, smooth=0.3, far=True)


def plaques(k, q):
    """Memorial plaques of black stone and bronze between the small windows."""
    if k.lod == 2:
        return
    for x, z, w, h in ((7.6, 2.55, 0.72, 1.7), (5.5, 3.15, 0.62, 0.9), (9.72, 2.7, 0.55, 1.35)) if q > 0 else ((7.6, 2.5, 0.78, 1.85), (5.35, 2.6, 0.7, 1.75), (9.75, 2.6, 0.72, 1.7)):
        with k.use("plaque"):
            s.slab(k, x - w / 2, x + w / 2, z, z + h, 0.05)
        if k.lod == 0 and h > 1.5:
            cv.carve(k, [(0, -0.03, 0, 0.13, 0.05, 0.17)], 24, "relief", x, z + h - 0.25, -0.05)


# ---- entrance ----------------------------------------------------------------------------------------------------------------------------

RAVEN = [("cap", 0, 0.16, 0.5, 0, -0.06, 0.92, 0.17, 0.17), (0, -0.1, 0.84, 0.15, 0.15, 0.2), ("cap", 0, -0.07, 1.0, 0, -0.1, 1.2, 0.12, 0.1), (0, -0.13, 1.25, 0.095, 0.13, 0.1), ("cap", 0, -0.22, 1.25, 0, -0.42, 1.19, 0.052, 0.02),
         ("cap", 0, 0.2, 0.48, 0, 0.33, 0.1, 0.11, 0.07), *cv.both([("cap", 0.15, -0.02, 0.98, 0.13, 0.24, 0.3, 0.09, 0.04), ("cap", 0.09, -0.02, 0.55, 0.1, -0.06, 0.26, 0.09, 0.05), ("cap", 0.1, -0.02, 0.22, 0.1, -0.2, 0.2, 0.04, 0.025)]),
         (0, 0.02, 0.08, 0.34, 0.36, 0.13), (0.12, -0.16, 0.06, 0.2, 0.16, 0.12)]


def bird(k, x, y, z, turn):
    """Raven of the king on a rock, 1.3 m, looks towards -y."""
    with k.at(x, y, z, yaw=turn):
        cv.carve(k, RAVEN, 380, "figure", res=0.03, smooth=0.28, far=True, wall=9)


CHILDREN = cv.both([                                                          # right half: a child that sits in profile, one that leans over the garland above it
    (1.02, -0.05, 1.03, 0.13, 0.145, 0.155), (1.06, 0.0, 1.1, 0.14, 0.13, 0.1), (0.9, -0.1, 0.99, 0.03, 0.04, 0.035),
    ("cap", 1.06, 0.0, 0.8, 1.02, 0.02, 0.42, 0.125, 0.165), (1.02, 0.02, 0.27, 0.19, 0.17, 0.16),
    ("cap", 0.96, -0.14, 0.3, 0.66, -0.24, 0.5, 0.12, 0.085), ("cap", 0.66, -0.24, 0.5, 0.74, -0.26, 0.12, 0.08, 0.055), (0.68, -0.28, 0.06, 0.11, 0.055, 0.045),
    ("cap", 1.06, -0.06, 0.26, 1.34, -0.2, 0.42, 0.11, 0.08), ("cap", 1.34, -0.2, 0.42, 1.28, -0.24, 0.08, 0.075, 0.05),
    ("cap", 1.0, -0.13, 0.78, 0.86, -0.27, 0.64, 0.055, 0.045), ("cap", 0.86, -0.27, 0.64, 0.66, -0.24, 0.86, 0.045, 0.04),
    (0.64, -0.02, 1.7, 0.125, 0.14, 0.15), (0.67, 0.02, 1.77, 0.135, 0.125, 0.1), (0.54, -0.1, 1.66, 0.03, 0.04, 0.035), (0.72, 0.03, 1.44, 0.19, 0.13, 0.13), ("cap", 0.74, 0.05, 1.38, 0.8, 0.08, 1.1, 0.14, 0.12),
    ("cap", 0.6, -0.08, 1.48, 0.5, -0.2, 1.38, 0.055, 0.045), ("cap", 0.5, -0.2, 1.38, 0.34, -0.2, 1.5, 0.045, 0.035), *cv.garland((0.44, 1.34), (0.74, 0.72), -0.02, 0.15, 5)])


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
                    steps_ = ((1.62, 4.9, 0.85, 4.2, 0.1),) if k.lod else ((1.62, 4.9, 1.42, 4.72, 0.16), (1.42, 4.72, 1.3, 4.61, 0.3), (1.3, 4.61, 1.14, 4.46, 0.24), (1.14, 4.46, 1.0, 4.33, 0.16), (1.0, 4.33, 0.85, 4.2, 0.08))
                    for a, b, a1, b1, d in steps_:                         # frame in steps, highest in the middle
                        g8.relief(k, sbox(x - a, FLOOR, x + a, b).difference(sbox(x - a1, FLOOR - 1, x + a1, b1)), d)
                    if k.lod == 0:
                        with k.use("stone"):
                            for q in (-1, 1):
                                s.slab(k, *sorted((x + q * 0.84, x + q * 1.66)), FLOOR, FLOOR + 0.38, 0.33, bottom=False)
            s.glazed(k, h, 0.45, "doorglass", 2, 0.64, 1)
            if k.lod == 0:
                with k.use("rail"):                                          # long handles
                    for q in (-1, 1):
                        k.box(0.035, 0.05, 1.1, x + q * 0.1, 0.38, FLOOR + 0.75)
        with k.use("pillar"):
            for q in (-1, 1) if k.lod < 2 else ():
                k.lathe([(0.45, FOOT), (0.45, 5.0)], 12 if k.lod == 0 else 6, q * (w - 0.45), 0.45, crease=60)
        with k.use("plain"):
            out = 0.55 if k.lod < 2 else 0.3
            k.box(2 * w + 2 * out, Y - y + out, 0.22, 0, (Y - y - out) / 2, 4.95, bottom=True)
            k.box(2 * w, Y - y, 6.05 - 5.17, 0, (Y - y) / 2, 5.17)
        if k.lod == 0:
            with k.use("zinc"):
                k.box(2 * w + 0.12, Y - y + 0.06, 0.05, 0, (Y - y) / 2, 6.05)
            for a, b in ((-5.1, -1.85), (-1.6, 1.6), (1.85, 5.1)):               # three panels in the parapet
                with k.use("plain"):
                    g8.relief(k, sbox(a, 5.3, b, 5.94).difference(sbox(a + 0.1, 5.4, b - 0.1, 5.84)), 0.05)
                pane(k, sbox(a + 0.1, 5.4, b - 0.1, 5.84), -0.012, "cream")
        for q in (-1, 1):
            if k.lod < 2:
                bird(k, q * (w - 0.5), 0.5, 6.05, q * 62)                   # they look away from the door
            k.lamp(q * 1.72, -0.35, 4.7, 9)
    with k.at(0, y + 0.62, 6.08, scale=0.95), k.use("figure"), k.nocollide():
        if k.lod < 2:
            k.box(2.6, 0.7, 0.1)
            o = s.arch(0, 0.1, 0.92, 1.42, 8)
            lv.poly_face(k, o, -0.16); lv.rim(k, o, -0.16, 0.2, inside=False); lv.poly_face(k, o, 0.2, flip=True)
            k.box(1.1, 0.5, 0.34, 0, -0.06, 0.08)
            cv.carve(k, CHILDREN, 1300, "figure", res=0.03, smooth=0.22, far=True, wall=9)
            king = [(0.03, 0, 0.0, 0.21, 0.1, 0.24), ("cap", -0.14, -0.02, 0.06, -0.24, -0.02, -0.03, 0.05, 0.035), (-0.13, -0.02, -0.15, 0.09, 0.07, 0.07), ("cap", 0.06, 0, -0.18, 0.1, 0, -0.4, 0.1, 0.13), (0.2, -0.02, -0.12, 0.1, 0.07, 0.16)]
            cv.carve(k, king + cv.rod([(-0.17, 0.14), (-0.04, 0.24), (0.12, 0.2), (0.22, 0.06)], 0.05, 0.05, y=-0.06) + cv.put(cv.shell(0.2, 5), 0, 0.5), 150, "figure", 0, 0.95, -0.16)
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
                s.glazed(k, sbox(0.02, 6.3, L - 0.02, 7.85), -0.02, "glass", 2 if k.lod else 1, 0, 4)
            elif k.lod == 0:
                with k.use("plain"):
                    s.slab(k, 0.02, L - 0.02, 6.05, 7.9, 0.12, top=False, bottom=False)
    if k.lod == 0:                                                         # band of curled leaves
        with k.use("trim"):
            lv.sweep(k, [(0.1, 8.25), (0.24, 8.35), (0.24, 8.85), (0.1, 8.95)], pts, False, 0)
            R, m = r + 0.24, 34
            leaf = []
            for i in range(m):
                a, b, d = (-math.pi / 2 + math.pi * (i + e) / m for e in (0.06, 0.5, 0.94))
                p = lambda t, o, z: ((R + o) * math.sin(t), Y + 0.15 - (R + o) * math.cos(t), z)
                leaf += [[p(a, 0.0, 8.3), p(b, 0.08, 8.3), p(b, 0.15, 8.72), p(a, 0.03, 8.66)], [p(b, 0.08, 8.3), p(d, 0.0, 8.3), p(d, 0.03, 8.66), p(b, 0.15, 8.72)], [p(a, 0.03, 8.66), p(b, 0.15, 8.72), p(d, 0.03, 8.66), p(b, 0.0, 8.9)]]
            lv.quads(k, leaf)
    elif k.lod == 1:
        with k.use("carved"):
            lv.sweep(k, [(0.1, 8.25), (0.32, 8.35), (0.32, 8.85), (0.1, 8.95)], pts, False, 0)
    with k.use("plain"):
        s.mould(k, pts, 0.34, 0.3, 7.95, kind="string"); s.mould(k, pts, 0.36, 0.3, 8.95, kind="crown")
        k.flat(pts, 9.12)
    if k.lod < 2:
        with k.at(0, 1.35), k.use("pillar"):
            k.box(0.5, 0.3, 0.45, 0, 0.18, 9.1)
            lv.rim(k, disc(0, 10.2, 0.8, 14 if k.lod == 0 else 8), -0.02, 0.3)
            lv.poly_face(k, disc(0, 10.2, 0.8, 14 if k.lod == 0 else 8), 0.3, flip=True)
        with k.at(0, 1.36):                                                 # grey ring with twelve blue squares round a green dial, white hands
            lv.poly_face(k, disc(0, 10.2, 0.56, 12), -0.02) if k.lod else None
            with k.use("pillar"):
                g8.relief(k, disc(0, 10.2, 0.86, 16 if k.lod == 0 else 8).difference(disc(0, 10.2, 0.52, 12 if k.lod == 0 else 8)), 0.06)
            pane(k, disc(0, 10.2, 0.53, 12 if k.lod == 0 else 8), -0.03, "dial")
            if k.lod == 0:
                for i in range(12):
                    u, v = 0.69 * math.sin(math.pi * i / 6), 10.2 + 0.69 * math.cos(math.pi * i / 6)
                    pane(k, sbox(u - 0.065, v - 0.065, u + 0.065, v + 0.065), -0.07, "marks")
                with k.use("white"):
                    for a, L, w_ in ((math.radians(-32), 0.3, 0.05), (math.radians(28), 0.44, 0.035)):
                        d, e = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
                        lv.poly_face(k, Polygon([(e[0] * w_ - d[0] * 0.1, 10.2 + e[1] * w_ - d[1] * 0.1), (-e[0] * w_ - d[0] * 0.1, 10.2 - e[1] * w_ - d[1] * 0.1), (d[0] * L, 10.2 + d[1] * L)]), -0.05)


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
                    k.lathe([(0.075, z), (0.045, z + 0.14), (0.045, z + 1.02), (0.075, z + 1.06), (0.085, z + 1.14), (0.0, z + 1.24)], 6, x, y, crease=50)


def fountain(k, x=-10.9, y=-1.2):
    """Fountain with four bowls in the left court: round basin with a railing, scrolls round its foot."""
    n = 16 if k.lod == 0 else 8
    with k.at(x, y):
        if k.lod == 2:
            return
        with k.use("stone"):
            k.lathe([(1.75, -0.3), (1.8, 0.1), (1.75, 0.42), (1.6, 0.5), (1.4, 0.5), (1.35, 0.1)], n, crease=40)
            k.flat(disc(0, 0, 1.38, 12), 0.12)
            k.box(0.62, 0.62, 0.95, 0, 0, 0.1)
            k.lathe([(0.5, 1.0), (0.56, 1.14), (0.3, 1.2), (0.22, 1.42), (0.3, 1.52), (0.84, 1.86), (0.84, 1.93), (0.2, 1.95), (0.2, 2.1), (0.62, 2.36), (0.62, 2.43), (0.16, 2.46), (0.15, 2.6), (0.44, 2.82), (0.44, 2.88), (0.12, 2.9), (0.28, 3.12), (0.3, 3.2), (0.0, 3.42)], 10 if k.lod == 0 else 6, crease=30)
            if k.lod == 0:
                for a in range(4):
                    with k.at(0, 0, 0, yaw=90 * a + 45):
                        cv.carve(k, cv.both(cv.put(cv.scroll(0.2, 1.2, 0.06), 0.24, 0)), 120, "stone", 0, 0.72, -0.33)
        with k.use("rail"):
            ring = [(1.5 * math.cos(t), 1.5 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
            for a, b in zip(ring, ring[1:] + ring[:1]):
                k.beam((*a, 1.28), (*b, 1.28), 0.04)
            with k.use("fence"), k.nocollide():
                k.lathe([(1.5, 0.5), (1.5, 1.28)], 12, crease=60)
                k.lathe([(1.5, 1.28), (1.5, 0.5)], 12, crease=60)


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
        s.glazed(k, sbox(x - 0.85, 0.45, x + 0.85, 3.3), -0.05, "doorglass", 2, 0.64, 1)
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


BOARDS = ((-7.85, 5.9, 10.42, 2.66), (7.52, 5.68, 10.3, 2.55))                # middle, width, foot, height of the two cases on the roof


def boards(k):
    """Empty cases of the two advertising boards on the roof; what stands on them belongs to the layer of signs (pipeline/places_own.json)."""
    for x, w, z, h in BOARDS:
        with k.use("zinc"):
            k.box(w, 0.34, h, x, 4.33, z, bottom=True)
            for u in (-0.4, 0.0, 0.4) if k.lod < 2 else ():
                k.box(0.12, 0.3, z - TOP + 0.2, x + u * w, 4.33, TOP - 0.2, top=False)
        if k.lod < 2:
            with k.use("dark"), k.at(x, 4.33 - 0.17):
                lv.poly_face(k, sbox(-w / 2 + 0.11, z + 0.11, w / 2 - 0.11, z + h - 0.11), -0.01)


def build(k):
    materials(k)
    body(k)
    porch(k)
    steps(k)
    fountain(k)
    hall(k)
    boards(k)


if __name__ == "__main__":
    s.write("corvin_cinema", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w26734077"], info={"name": "Corvin mozi", "name_en": "Corvin cinema", "year": 1922, "architect": "Bauer Emil"})
