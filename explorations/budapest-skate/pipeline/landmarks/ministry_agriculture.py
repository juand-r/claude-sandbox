"""Ministry of Agriculture, Budapest (Gyula Bukovics, 1885-1887), Kossuth Lajos ter 11, opposite the Parliament: arcades along the square, a loggia of Corinthian columns in the middle and at both corners.

The house is a building site since 2022. This is the finished state: the front as it was and is being restored, with the new roof (steep hipped roof in the middle, a glazed gallery set
back above the main cornice of the wings), after the model that the ministry exhibits and the steel frame that stood in February 2026. No scaffolding.

Looked up: outline from OpenStreetMap; year and architect from the Hungarian list of monuments (no. 510).
Measured in a frontal photograph of 2015 with the width of the outline as the scale (about 3 percent): all heights and axes of the front. In other photographs: number of axes at the sides,
dormers, columns, order of the storeys.
Guessed: the back towards the inner street (same storeys, no photograph), courts, the glass roof over the middle court, depth of the arcades (4.8 m), the way from the arcades of the wings into the middle (closed).
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FLOOR, FOOT, Row, g8, lv, pairs, spread  # noqa: E402
from kit import arched, rect  # noqa: E402

E, N, FRONT, GROUND = 623.81, 952.09, 268.9, 105.8
FL, FR, BR, BL = (-63.3, -26.9), (63.2, -26.9), (54.1, 35.4), (-71.0, 27.0)         # walls of the wings; the map has them slanting like the streets
COURTS = [[(-47.05, -9.19), (-24.36, -9.21), (-25.04, 12.09), (-47.58, 10.63)], [(-11.49, -9.04), (12.42, -9.24), (11.7, 14.16), (-12.23, 12.5)], [(25.6, -8.61), (42.55, -8.49), (40.69, 16.29), (24.48, 15.59)]]
OUT, PAV, SET = 0.6, 9.6, 1.0                                             # corner pavilions: how far they stand out, their width, how far their upper storey stands back over the loggia
AXIS, HALF = 20.3, 4.55                                                   # pavilions of the middle: distance from the axis, half width of the base
Y_PAV, Y_ARC, Y_WALL, Y_UP = -35.0, -34.4, -32.1, -32.7                    # fronts of the middle: pavilions, arches, wall behind the columns, upper storey of the pavilions
THICK, PASSAGE = 1.2, 4.8                                                 # wall of the arcades and width behind it
SPRING, ARCH = 5.95, 3.3                                                  # arches of the arcades
BASE, MID, TOP, PARAPET = 9.3, 18.5, 23.5, 25.0                            # string course, middle cornice, main cornice, top of the parapet
LOGGIA, ENT, DECK = 9.7, 17.8, 19.3                                       # floor of the loggias, underside and top of the entablature
ATTIC, PYRAMID = 26.3, 29.2
STEP = 2.95                                                               # distance of the windows of the wings
STONE, TRIM = "#d2cab8", "#dcd5c6"                                        # washed stone: it gets no soot and streaks in the game (roughness 0.7)
CLEAN = 0.7


def materials(k):
    k.material("wall", STONE, pattern="ashlar", size=(1.3, 0.62), line=0.008, vary=0.04, strength=0.35, color2=s.shade(STONE, 0.78), rough=CLEAN)
    k.material("trim", TRIM, vary=0.05, rough=CLEAN)
    k.material("rustic", "#cfc7b5", pattern="rustic", size=(1.45, 0.6), line=0.026, vary=0.06, color2="#8d877a", rough=CLEAN)
    k.material("wedge", "#d2cab8", pattern="rustic", size=(60.0, 0.47), line=0.026, vary=0.02, color2="#8d877a", rough=CLEAN)
    k.material("socle", "#c9c3b3", vary=0.1)
    k.material("plinth", "#c5a295", vary=0.12)
    k.material("glass", "#2b2f31", rough=0.12, kind="window", pattern="panes", size=(0.56, 1.35), color2="#5f4a3a", line=0.085, lit=0.4, sash="transom")
    k.material("dentil", TRIM, pattern="rustic", size=(0.42, 60.0), line=0.07, color2="#8f8978", vary=0.02, rough=CLEAN)
    k.material("vault", "#d8cfba", vary=0.05)
    k.material("floor", "#b9ab93", pattern="paving", size=(0.6, 0.6), line=0.008, vary=0.16)
    k.material("door", "#7c4527", rough=0.6, pattern="planks", size=(0.5, 1.1), line=0.02, vary=0.1)
    k.material("roof", "#48433f", pattern="tiles", size=(0.3, 0.34), vary=0.38)
    k.material("copper", "#6f9484", rough=0.6, metal=0.1, vary=0.1)
    k.material("wood", "#4d4038", rough=0.7)
    k.material("zinc", "#9aa3a5", rough=0.5, metal=0.3, pattern="seams", size=(0.6, 3.0), vary=0.05)
    k.material("gallery", "#2b3336", rough=0.1, kind="window", pattern="panes", size=(2.95, 50.0), color2="#a8a294", line=0.5, lit=0.5)
    k.material("skylight", "#5b6a70", rough=0.1, kind="window", pattern="panes", size=(1.5, 3.0), color2="#c9cbc8", line=0.16, lit=0.3)
    k.material("lamp", "#ffe2ac", kind="light", lit=0.9)
    s.balusters_material(k, TRIM)
    s.teeth_material(k, TRIM, "teeth", 0.34, 0.19)
    s.teeth_material(k, TRIM, "blocks", 0.78, 0.36)
    k.material("leaf", s.shade(TRIM, 0.97), pattern="scales", size=(0.24, 0.3), vary=0.12, rough=CLEAN)
    k.material("pipe", "#9a9f9e", rough=0.5, metal=0.3)
    k.material("green", "#4c6137", vary=0.2)
    k.material("geranium", "#a82f2b", vary=0.25)
    k.material("bronze", "#5d4b2f", rough=0.4, metal=0.6, vary=0.1)
    k.material("plaque", "#2e2f31", rough=0.35, pattern="rustic", size=(40.0, 0.09), line=0.008, color2="#8d8468", strength=0.5)
    s.flag_materials(k)
    s.rows_material(k, STONE)


# ---- storeys ------------------------------------------------------------------------------------------------------------------------------------

def upper_rows(xs, double=False, near=True):
    """The three rows of windows over the string course. double: twin windows of the pavilions in the two upper storeys."""
    w = pairs(xs, 1.25) if double else xs
    first = Row(tuple(xs), 10.3, 1.2, 2.3, top="triangle" if near else "", hood_w=2.3, hood_d=0.36, rise=0.5, consoles=0.3, frame=0.18 if near else 0, sill=0.14 if near else 0, flat=not near)
    second = Row(tuple(w), 15.2, 0.98 if double else 1.15, 2.1, frame=0.13 if near else 0, sill=0.18 if near else 0, flat=not near)
    third = Row(tuple(w), 20.0, 0.98 if double else 1.1, 2.1, top="" if double or not near else "flat", hood_w=1.9, hood_d=0.26, gap=0.3, frame=0.13 if near else 0, sill=0, flat=not near)
    return [first, second, third]


def storeys(k, L, xs, near=True, over=0.0):
    """Wall over the string course with its windows. over: how far it reaches behind the pavilions at both ends."""
    s.front(k, L + over, BASE, PARAPET, upper_rows(xs, near=near), depth=0.24, x0=-over)
    if near:
        with k.use("trim"):
            p = xs[1] - xs[0]
            s.pilasters(k, [xs[0] - p / 2 + 0.35, *[x + p / 2 for x in xs[:-1]], xs[-1] + p / 2 - 0.35], 0.5, 19.4, TOP, 0.09, 0)


def ground_floor(k, L, xs, near=True):
    """Rusticated wall of the side fronts: cellar, ground floor and mezzanine windows."""
    rows = [Row(xs, 2.1, 1.1, 2.3, frame=0.14 if near else 0, sill=0.14 if near else 0), Row(xs, 6.0, 1.1, 1.75, frame=0.14 if near else 0, sill=0.14 if near else 0), Row(xs, 0.15, 1.0, 0.75, frame=0, sill=0, far=False, flat=True)]
    with k.use("rustic"):
        s.front(k, L, FOOT, BASE, rows, depth=0.24)
    if k.lod < 2:
        with k.use("socle"):
            g8.strip(k, L, L / 2, 1.42, 0.3, 0.16)


def strings(k, path, high=None):
    """String course and cornices along a path; high: another path for those of the upper storey."""
    with k.use("trim"):
        s.mould(k, path, 0.3, 0.42, BASE - 0.1, kind="string")
        s.mould(k, path, 0.5, 0.62, MID)
        s.mould(k, high or path, 0.85, 0.72, TOP)
        s.mould(k, high or path, 0.14, 0.18, PARAPET - 0.12, kind="crown")
    cornice_teeth(k, path, high or path)


def cornice_teeth(k, path, high):
    """Small teeth and a row of blocks under the middle and the main cornice."""
    for P, z, wide, far in ((path, MID, 0.3, 0.12), (high, TOP, 0.52, 0.14)):
        s.teeth(k, P, z + 0.1, 0.26, wide, "blocks"); s.teeth(k, P, z - 0.14, 0.18, far)


def pier(k, x, y, w, d):
    """Foot and impost of a pillar of the arcade, all round it."""
    if k.lod == 2:
        return
    with k.use("plinth"):
        k.box(w + 0.34, d + 0.34, 0.75 - FOOT, x, y, FOOT)
    with k.use("socle"):
        k.box(w + 0.18, d + 0.18, 1.0, x, y, 0.75)
        if not k.lod:
            k.box(w + 0.3, d + 0.3, 0.16, x, y, 1.75, bottom=True)
    with k.use("trim"):
        k.box(w + 0.3, d + 0.3, 0.42, x, y, SPRING - 0.42, bottom=True)


def arches(k, L, xs, ends=(True, True), z1=BASE, w=ARCH, thick=THICK, piers=True):
    """Wall of an arcade in the frame of its front: arches at xs, wedge stones, pillars; the inner side too."""
    gates = [arched(x, 0.0, w, SPRING + w / 2, n=10 if k.lod == 0 else 6)[0] for x in xs]
    with k.use("rustic"):
        s.front(k, L, FOOT, z1, (), gates, back=thick, reveal="vault")
    if k.lod < 2:
        inner = sbox(0.35, 0, L - 0.35, SPRING + w / 2 + 0.3)
        for g in gates:
            inner = inner.difference(g)
        with k.use("vault"):
            lv.poly_face(k, inner, thick, flip=True)
        for x in xs:
            s.wedges(k, x, SPRING, w / 2, w / 2 + 1.05, 11)
        if piers:
            e = [0, *[v for x in xs for v in (x - w / 2, x + w / 2)], L]
            for i in range(0, len(e), 2):
                a, b = e[i] + (0.17 if i == 0 and ends[0] else 0), e[i + 1] - (0.17 if i == len(e) - 2 and ends[1] else 0)
                pier(k, (a + b) / 2, thick / 2, b - a, thick)


# ---- columns ------------------------------------------------------------------------------------------------------------------------------------

def column(k):
    s.corinthian(k, ENT - 11.75, 0.42)


def columns(k, xs, y):
    """Columns on pedestals, y: in front of the wall frame."""
    for x in xs:
        with k.at(x, y, 11.75), k.use("trim"):
            lv.stamp(k, column)


def pedestal(k, x, y, w, d=1.15):
    with k.use("trim"):
        k.box(w, d, 11.6 - BASE, x, y, BASE + 0.1)
        if k.lod < 2:
            k.box(w + 0.16, d + 0.16, 0.22, x, y, 11.55, bottom=True)


def entablature(k, path, d):
    """Architrave, frieze and cornice on columns along a path; its back is d metres behind."""
    with k.use("trim"):
        P = np.array(path, float)
        for a, b in zip(P[:-1], P[1:]):
            with k.along(a, b) as L:
                lv.quads(k, [[(0, 0, ENT), (L, 0, ENT), (L, 0, DECK - 0.2), (0, 0, DECK - 0.2)], [(0, d, ENT), (L, d, ENT), (L, 0, ENT), (0, 0, ENT)]])
                if k.lod < 2:
                    lv.quads(k, [[(L, d, ENT), (0, d, ENT), (0, d, ENT + 0.7), (L, d, ENT + 0.7)]])
        s.mould(k, path, 0.12, 0.16, ENT + 0.5, kind="string")
        s.mould(k, path, 0.75, 0.55, DECK - 0.55)
    if not k.lod:
        with k.use("dentil"):
            s.mould(k, path, 0.22, 0.22, DECK - 0.76, kind="crown")


def flowers(k, x, y, z, w):
    """Box with red geraniums on a railing."""
    if k.lod:
        return
    with k.use("green"), k.nocollide():
        k.box(w, 0.26, 0.24, x, y, z)
    with k.use("geranium"), k.nocollide():
        n = max(2, round(w / 0.45))
        for i in range(n):
            k.box(0.34, 0.3, 0.2, x - w / 2 + w * (i + 0.5) / n, y - 0.02 * (i % 2), z + 0.18 + 0.05 * (i % 2))


def recess(k, w, front_y, wall_y, pairs_at, rows, rail=True, sides=True):
    """Loggia of a pavilion, centred on x = 0: pedestals, two pairs of columns, wall with its windows and the side walls."""
    cy = front_y + 0.55
    for x in (-1, 1):
        pedestal(k, x * pairs_at, cy, 1.95)
        columns(k, (x * pairs_at - 0.52, x * pairs_at + 0.52), cy)
    with k.at(-w / 2, wall_y):
        with k.use("wall"):
            s.front(k, w, BASE, ENT + 0.1, rows, depth=0.22)
            if not k.lod:
                s.pilasters(k, (w / 2 - pairs_at, w / 2 + pairs_at), 0.8, 11.75, ENT, 0.12, 0.7, "leaf")
    if sides:
        with k.use("wall"):                                               # side walls
            for x in (-1, 1):
                k.box(0.35, wall_y - front_y - 0.95, ENT + 0.1 - BASE, x * (w / 2 - 0.18), (wall_y + front_y + 0.95) / 2, BASE, top=False)
    with k.use("trim"):
        k.flat([(-w / 2, front_y + 0.2), (w / 2, front_y + 0.2), (w / 2, wall_y), (-w / 2, wall_y)], LOGGIA)
    if rail:
        g = pairs_at - 0.97
        s.railing(k, (-g, front_y + 0.35), (g, front_y + 0.35), LOGGIA, 1.05)
        flowers(k, 0, front_y + 0.28, LOGGIA + 1.05, 2.6)


# ---- the middle ---------------------------------------------------------------------------------------------------------------------------------

def middle(k):
    a = AXIS - HALF                                                       # inner edge of the pavilions
    b = AXIS + HALF
    bays = [4.7 * (i - 3) for i in range(7)]
    with k.at(-a, Y_ARC):
        arches(k, 2 * a, [a + x for x in bays], (False, False), LOGGIA, 3.2)
    columns_at = [4.7 * (i - 2.5) for i in range(6)]
    for x in columns_at:
        pedestal(k, x, Y_ARC + 0.55, 1.0)
    columns(k, columns_at, Y_ARC + 0.55)
    e = [-a, *[v for x in columns_at for v in (x - 0.5, x + 0.5)], a]
    for x0, x1 in zip(e[::2], e[1::2]):
        s.railing(k, (x0, Y_ARC + 0.35), (x1, Y_ARC + 0.35), LOGGIA, 1.05)
    with k.use("trim"):
        m = a + 0.3                                                           # into the side walls of the pavilions, which stand a little further out than their bases
        hall = [(-m, Y_ARC), (m, Y_ARC), (m, Y_WALL), (-m, Y_WALL)]
        k.flat(hall, LOGGIA); k.flat(hall, ENT + 0.02, up=False); k.flat(hall, DECK - 0.03)
    with k.at(-m, Y_WALL):                                                      # wall behind the columns and the storey above
        xs = tuple(m + x for x in bays)
        rows = [Row(xs, 10.9, 1.35, 2.45, top="triangle", hood_w=2.7, hood_d=0.4, rise=0.6, consoles=0.35, frame=0.2), Row(pairs(xs, 1.15), 15.6, 0.92, 2.0, frame=0.12)]
        with k.use("wall"):
            s.front(k, 2 * m, BASE, ENT + 0.1, rows, depth=0.22)
            if not k.lod:
                s.pilasters(k, [m + x for x in columns_at], 0.8, 11.75, ENT, 0.12, 0.7, "leaf")
            s.front(k, 2 * m, DECK - 0.1, PARAPET, [Row(pairs(xs, 1.2), 20.35, 0.95, 1.8, frame=0.13, sill=0)], depth=0.22)
        with k.use("trim"):
            for x in xs if k.lod < 2 else ():
                g8.strip(k, 3.1, x, 22.5, 0.26, 0.3)
            s.pilasters(k, [m + x for x in columns_at], 0.55, 19.4, TOP, 0.12, 0.3)
    entablature(k, [(-m, Y_ARC + 0.1), (m, Y_ARC + 0.1)], 0.95)
    s.railing(k, (-a, Y_ARC + 0.45), (a, Y_ARC + 0.45), DECK, 0.95, posts=[a + x for x in columns_at])
    with k.use("trim"):
        s.mould(k, [(-a, Y_WALL), (a, Y_WALL)], 0.8, 0.72, TOP)
        s.mould(k, [(-a, Y_WALL), (a, Y_WALL)], 0.14, 0.18, PARAPET - 0.12, kind="crown")
    s.teeth(k, [(-a, Y_WALL), (a, Y_WALL)], TOP + 0.1, 0.26, 0.52, "blocks"); s.teeth(k, [(-a, Y_WALL), (a, Y_WALL)], TOP - 0.14, 0.18, 0.14)
    for x0, x1 in zip(e[::2], e[1::2]):                                     # geraniums on the balustrade
        flowers(k, (x0 + x1) / 2, Y_ARC + 0.28, LOGGIA + 1.05, min(1.9, x1 - x0 - 0.4))
    for x, name, turn in ((-9.4, "europe", -25), (0.0, "hungary", 20), (9.4, "szekely", 28)):
        s.flag(k, x + 0.3, Y_ARC + 0.2, LOGGIA + 1.1, name, 4.2, 32, turn, (1.15, 2.3), "pipe")
    for q in k.mirrored():
        pavilion(k, a, b)
    portico(k, a, b, bays)


def pavilion(k, a, b):
    """One of the two pavilions of the middle (the right one)."""
    w = 2 * HALF
    y_back = FL[1] + 0.6
    up = 4.1                                                              # half width of the upper storeys
    with k.at(AXIS, 0):
        with k.at(-HALF, Y_PAV):
            arches(k, w, [HALF], z1=LOGGIA, thick=THICK + 0.6)
        recess(k, w - 0.5, Y_PAV + 0.05, Y_WALL, 2.95, [Row((HALF - 0.25,), 10.9, 1.4, 2.45, top="triangle", hood_w=2.8, hood_d=0.4, rise=0.6, consoles=0.35, frame=0.2), Row(pairs((HALF - 0.25,), 1.2), 15.6, 0.95, 2.0, frame=0.12)])
        h = HALF - 0.25
        entablature(k, [(-h, Y_ARC + 0.1), (-h, Y_PAV + 0.12), (h, Y_PAV + 0.12), (h, y_back)], 0.95)
        with k.use("trim"):
            k.flat([(-h, Y_PAV), (h, Y_PAV), (h, Y_WALL), (-h, Y_WALL)], ENT + 0.02, up=False)
            g = h + 0.75                                                  # gable with its roof
            y = Y_PAV + 0.12
            z = DECK + 0.03
            e = 1.8 * (1 - h / g)                                         # the gable reaches up to the underside of its cornice
            lv.poly_face(k, Polygon([(-h, z), (h, z), (h, z + e), (0, z + 1.8), (-h, z + e)]), y)
        with k.use("trim"):
            for x in (-1, 1):
                p, q = (x * g, z), (0.0, z + 1.8)
                o = [(p[0], y - 0.72, p[1]), (q[0], y - 0.72, q[1]), (q[0], y - 0.72, q[1] + 0.36), (p[0], y - 0.72, p[1] + 0.12)]
                u = [(p[0], y - 0.72, p[1]), (p[0], y, p[1]), (q[0], y, q[1]), (q[0], y - 0.72, q[1])]
                c = [(x * g, y - 0.72, z), (x * g, Y_UP, z), (x * g, Y_UP, z + 0.12), (x * g, y - 0.72, z + 0.12)]
                lv.quads(k, [o[::-x], u[::-x], c[::x]] if k.lod < 2 else [o[::-x]])
        with k.use("zinc"):
            for x in (-1, 1):
                r = [(x * g, y - 0.74, z + 0.12), (0, y - 0.74, z + 2.17), (0, Y_UP + 0.1, z + 2.17), (x * g, Y_UP + 0.1, z + 0.12)]
                lv.quads(k, [r[::-x]])
        # storey above the cornice, attic and pyramid
        with k.use("wall"):
            with k.at(-up, Y_UP):
                s.front(k, 2 * up, DECK - 0.1, ATTIC, [Row(pairs((up,), 1.2), 20.35, 0.95, 1.8, frame=0.13, sill=0)], depth=0.22)
                with k.use("trim"):
                    g8.strip(k, 3.1, up, 22.5, 0.26, 0.3)
                    s.pilasters(k, [0.45, 1.55, 2 * up - 1.55, 2 * up - 0.45], 0.6, 19.4, TOP, 0.1, 0.3)
            y1 = -24.7
            with k.along((up, Y_UP), (up, y1)) as L:
                s.front(k, L, DECK - 1.6, ATTIC, [Row((L / 2 - 0.5,), 20.35, 1.0, 1.8, frame=0.13, sill=0, far=False)], depth=0.22)
            with k.along((up, y1), (-up, y1)) as L:
                lv.poly_face(k, sbox(0, PARAPET - 1, L, ATTIC), 0)
            with k.along((-up, y1), (-up, Y_UP)) as L:
                lv.poly_face(k, sbox(0, DECK - 0.2, L, ATTIC), 0)
        box = [(-up, Y_UP), (up, Y_UP), (up, y1), (-up, y1)]
        with k.use("trim"):
            s.mould(k, box, 0.85, 0.72, TOP, True)
            s.mould(k, box, 0.22, 0.24, ATTIC - 0.2, True, "crown")
        with k.use("roof"):
            k.pyramid(g8.inset(box, -0.1), PYRAMID - ATTIC, ATTIC - 0.02)
        s.knob(k, 0, (Y_UP + y1) / 2, PYRAMID - 0.15, 2.1, 0.36)
        for x, yy in ((-up + 0.3, Y_UP + 0.3), (up - 0.3, Y_UP + 0.3)):
            s.knob(k, x, yy, ATTIC, 0.8, 0.24, "trim", 4)
        # outer side, from the arcade up to the entablature
        with k.along((HALF, Y_PAV), (HALF, y_back)) as L:
            arches(k, L, [L / 2 + 0.2], (True, False), LOGGIA)
        with k.along((h, Y_PAV + 0.9), (h, y_back)) as L:
            with k.use("wall"):
                s.front(k, L, BASE, ENT + 0.1, [Row((L / 2 + 0.6,), 10.9, 1.2, 2.45, top="triangle", hood_w=2.3, hood_d=0.36, rise=0.5, frame=0.18, far=False), Row((L / 2 + 0.6,), 15.4, 1.1, 2.0, frame=0.13, far=False)], depth=0.22)
                if not k.lod:
                    s.pilasters(k, (0.45, L - 0.6), 0.8, 11.75, ENT, 0.12, 0.7, "leaf")
        with k.use("rustic"), k.along((-HALF, Y_ARC + 0.1), (-HALF, Y_PAV)) as L:
            lv.poly_face(k, sbox(0, FOOT, L, LOGGIA), 0)
        with k.use("trim"):
            s.mould(k, [(-HALF, Y_ARC), (-HALF, Y_PAV), (HALF, Y_PAV), (HALF, y_back)], 0.3, 0.45, BASE - 0.1, kind="string")


def portico(k, a, b, bays):
    """The covered walk in the middle: floor, vaults, back wall with the gate."""
    y0, y1 = Y_ARC + THICK, Y_ARC + THICK + 4.6
    x = b - THICK
    s.vaults(k, -a, a, y0, y1, 7, SPRING, 1.75)
    for q in (-1, 1):
        lo, hi = sorted((q * a, q * x))
        s.vaults(k, lo, hi, y0, y1, 1, SPRING, 1.75)
    with k.use("floor"):
        k.flat([(-b - 0.1, Y_PAV - 0.1), (b + 0.1, Y_PAV - 0.1), (b + 0.1, y1), (-b - 0.1, y1)], FLOOR)
    with k.at(-x, y1):
        xs = [x + v for v in bays]
        rows = [Row(tuple(v for i, v in enumerate(xs) if i != 3), 1.7, 1.3, 2.5, top="triangle", hood_w=2.4, hood_d=0.26, rise=0.45, frame=0.18, sill=0.2), Row((xs[0] - 6.1, xs[-1] + 6.1), 1.7, 1.3, 2.5, frame=0.18),
                Row((xs[3],), 0.0, 2.6, 4.6, "arch", frame=0.35, sill=0, fill="door"), Row(tuple(v for i, v in enumerate(xs) if i != 3), 5.5, 1.2, 1.2, frame=0.12, sill=0)]
        with k.use("rustic"):
            s.front(k, 2 * x, FOOT, SPRING + 1.8, rows, depth=0.3)
        if k.lod < 2:
            with k.use("socle"):
                for v in [x + 4.7 * (i - 2.5) for i in range(6)]:
                    g8.block(k, v - 0.45, v + 0.45, 0, SPRING - 0.42, 0.22)
            with k.use("trim"):
                for v in [x + 4.7 * (i - 2.5) for i in range(6)]:
                    g8.block(k, v - 0.6, v + 0.6, SPRING - 0.42, SPRING, 0.34)
    lamps(k, [4.7 * i for i in (-4, -2, 0, 2, 4)], (y0 + y1) / 2)
    if not k.lod:
        for v in (-14.1, -4.7, 4.7, 14.1):
            k.flood(v, Y_ARC - 6.0, 0.5, 26, (v, Y_ARC, 13.0))


def lamps(k, xs, y):
    """Hanging lamps under the vaults."""
    if k.lod:
        return
    for x in xs:
        with k.use("wood"), k.nocollide():
            k.lathe([(0.0, 6.12), (0.16, 6.16), (0.07, 6.42), (0.02, 7.5)], 6, x, y, crease=40)
        with k.use("lamp"), k.nocollide():
            k.lathe([(0.02, 6.02), (0.12, 6.13)], 6, x, y, crease=40)
        k.lamp(x, y, 5.9, 10)


# ---- wings ------------------------------------------------------------------------------------------------------------------------------------------

def wing(k):
    """The right wing with its arcade, ten windows over five arches, and the corner pavilion."""
    x0, x1 = AXIS + HALF, FR[0] - PAV + OUT                                 # from the middle to the pavilion
    L = x1 - x0
    y = FR[1]
    xs = spread(L, 10)
    with k.at(x0, y):
        arches(k, L, spread(L, 5), (False, False))
        with k.use("wall"):
            storeys(k, L, xs, over=0.6)
    strings(k, [(x0, y), (x1, y)])
    for x in (x0 + 0.16, x1 - 0.16):
        s.downpipe(k, x, 0.2, TOP, y, mat="pipe")
    y0, y1 = y + THICK, y + THICK + PASSAGE
    end = FR[0] - 0.3                                                      # the walk goes on through the corner pavilion
    s.vaults(k, x0, x1, y0, y1, 5, SPRING, 1.75)
    s.vaults(k, x1, end - 0.6, y0, y1, 1, SPRING, 1.75)
    with k.use("floor"):
        slant = (BR[0] - FR[0]) / (BR[1] - FR[1])
        k.flat([(x0, y - OUT - 0.15), (FR[0] + OUT + 0.25, y - OUT - 0.15), (FR[0] + OUT + 0.25 + slant * (y1 - y), y1), (x0, y1)], FLOOR)
    with k.at(x0, y1):
        v = [L * (i + 0.5) / 5 for i in range(5)]
        rows = [Row(tuple(v), 1.75, 1.2, 2.4, top="flat", hood_w=2.0, hood_d=0.26, consoles=0.35, frame=0.16, sill=0.2), Row(tuple(v), 5.4, 1.15, 1.35, frame=0.12, sill=0)]
        with k.use("rustic"):
            s.front(k, end - x0, FOOT, SPRING + 1.8, rows, depth=0.3)
        if k.lod < 2:
            for i in range(6):
                with k.use("socle"):
                    g8.block(k, L * i / 5 - 0.45, L * i / 5 + 0.45, 0, SPRING - 0.42, 0.22)
                with k.use("trim"):
                    g8.block(k, L * i / 5 - 0.6, L * i / 5 + 0.6, SPRING - 0.42, SPRING, 0.34)
    with k.use("rustic"), k.along((x0, y0), (x0, y1)) as W:                  # end of the walk at the middle of the house
        s.front(k, W, FOOT, SPRING + 1.8, [Row((W / 2,), 1.7, 1.3, 2.4, top="triangle", hood_w=2.2, hood_d=0.26, frame=0.16)], depth=0.25)
    lamps(k, [x0 + L * (i + 0.5) / 5 for i in (0, 2, 4)], (y0 + y1) / 2)
    if not k.lod:
        for q in (0.2, 0.5, 0.8):
            k.flood(x0 + L * q, y - 6.0, 0.5, 22, (x0 + L * q, y, 14.0))
    # gallery behind the parapet
    with k.at(x0 - 0.4, y + 2.4):
        with k.use("gallery"):
            lv.poly_face(k, sbox(0, 24.3, x1 - x0 + 2.0, 27.3), 0, uv0=(0.0, 1.0), aux=0.37)


def loggia_corner(k, inner):
    """Front of a corner pavilion, centred on its axis (wall frame, y = 0 is its front). inner: side on which the wing lies."""
    with k.at(-PAV / 2, 0):
        arches(k, PAV, [PAV / 2], z1=LOGGIA, thick=THICK + OUT)
    w = PAV - 0.5
    recess(k, w, 0.05, 1.75, 3.1, [Row((w / 2,), 10.6, 1.35, 2.5, top="triangle", hood_w=2.6, hood_d=0.36, rise=0.55, consoles=0.3, frame=0.2), Row(pairs((w / 2,), 1.2), 15.4, 0.95, 2.1, frame=0.12)])
    h = w / 2
    with k.use("wall"):                                                   # piers at both ends: the outer wall has no inner side, one looked through it between the columns
        for x in (-1, 1):
            k.box(0.3, 1.0, ENT + 0.1 - BASE, x * (PAV / 2 - 0.16), 0.55, BASE, top=False)
    with k.use("trim"):
        k.flat([(-h, 0), (h, 0), (h, 1.75), (-h, 1.75)], ENT + 0.02, up=False)
        k.flat([(-h, 0), (h, 0), (h, 1.75), (-h, 1.75)], DECK - 0.03)
    entablature(k, [(-h, 1.4), (-h, 0.1), (h, 0.1), (h, 1.4)], 0.95)
    s.railing(k, (-2.3, 0.45), (2.3, 0.45), DECK, 0.95, posts=(0.2, 4.4), post_w=0.5)
    with k.at(-PAV / 2, SET):
        attic_front(k, PAV)
    for x, y0, y1, z0, z1, mat in ((PAV / 2, 0, OUT, FOOT, LOGGIA, "rustic"), (PAV / 2, SET, SET + 1, DECK - 0.2, ATTIC, "wall")):          # returns to the wall of the wing
        with k.use(mat):
            q = [(inner * x, y0, z0), (inner * x, y1, z0), (inner * x, y1, z1), (inner * x, y0, z1)]
            lv.quads(k, [q[::inner]])


def memorial(k):
    """Memorial of 25 October 1956 on the arcade of the right corner: balls of bronze in the holes of the bullets, a plaque."""
    if k.lod:
        return
    with k.use("bronze"), k.nocollide():
        for x, z in k.rng.uniform((-PAV / 2 + 0.3, 1.9), (PAV / 2 - 0.3, LOGGIA - 0.6), (70, 2)):
            if abs(x) > ARCH / 2 + 0.25 or z > SPRING + ARCH / 2 + 1.1:
                lv.tris(k, [[(x + a * 0.075, 0, z), (x, 0, z + b * 0.075), (x, -0.075, z)][::1 if a * b > 0 else -1] for a in (-1, 1) for b in (-1, 1)])
    with k.use("plaque"):
        s.slab(k, PAV / 2 - 1.9, PAV / 2 - 0.9, 2.5, 3.9, 0.05)


def attic_front(k, w, z0=DECK - 0.1):
    """Upper storey and attic of a corner pavilion."""
    with k.use("wall"):
        s.front(k, w, z0, ATTIC, [Row(pairs((w / 2,), 1.25), 20.0, 0.98, 2.1, frame=0.13, sill=0)], depth=0.22)
    with k.use("trim"):
        g8.strip(k, 3.1, w / 2, 22.55, 0.26, 0.3)
        s.pilasters(k, [0.45, 1.6, w - 1.6, w - 0.45], 0.62, 19.4, TOP, 0.1, 0.3)


def pavilion_side(k, L, gate):
    """Side of a corner pavilion in the frame of its wall; gate: with the arch at the end of the arcade."""
    m = L / 2
    if gate:
        arches(k, L, [THICK + OUT + PASSAGE / 2], (True, False))
    else:
        ground_floor(k, L, pairs((m,), 2.6))
    low, mid, high = upper_rows((m,), True)
    with k.use("wall"):
        s.front(k, L, BASE, DECK, [low, mid], depth=0.24)
        s.front(k, L, DECK - 0.01, ATTIC, [high], depth=0.24, x0=SET if gate else 0.0)
    for z in (15.2, 20.0) if k.lod < 2 else ():
        with k.use("trim"):
            s.slab(k, m - 1.5, m + 1.5, z + 2.4, z + 2.62, 0.24)
    with k.use("trim"):
        s.pilasters(k, [0.5, 1.75, L - 1.75, L - 0.5], 0.85, 11.4, MID, 0.14, 0.9, "leaf")
        s.pilasters(k, [0.45 + (SET if gate else 0), 1.9, L - 1.6, L - 0.45], 0.62, 19.4, TOP, 0.1, 0.3)


def crown(k, box):
    """Attic edge, pyramid and knobs of a corner pavilion with the plan `box`."""
    with k.use("trim"):
        s.mould(k, box, 0.22, 0.24, ATTIC - 0.2, True, "crown")
    with k.use("roof"):
        k.pyramid(box, PYRAMID - ATTIC, ATTIC - 0.02)
    c = np.mean(box, 0)
    s.knob(k, *c, PYRAMID - 0.15, 2.1, 0.36)
    for p in box:
        q = np.asarray(p) + (c - p) * 0.07
        s.knob(k, *q, ATTIC, 0.8, 0.24, "trim", 4)


def corner_box(corner, a, b):
    """Plan of a pavilion at a corner of the outer ring, whose walls run towards a and b (counter-clockwise: a after, b before)."""
    p, q = s.point(corner, a, PAV), s.point(corner, b, PAV)
    return [corner, p, (p[0] + q[0] - corner[0], p[1] + q[1] - corner[1]), q]


def blocks(k):
    """Side fronts, back and the four corner pavilions."""
    ring = [FL, FR, BR, BL]
    O = g8.inset(ring, -OUT)
    for i, n in ((1, 15), (2, 36), (3, 12)):                               # right side, back, left side
        a, b = O[i], O[(i + 1) % 4]
        near = i != 2
        L = math.dist(a, b)
        with k.along(s.point(a, b, 0), b) as L:
            for j, (x, gate) in enumerate(((0, i == 1), (L - PAV, i == 3))):
                with k.at(x):
                    if i == 3 and j == 1:                                    # the arch of the left corner lies at the end of this wall
                        for _ in [0]:
                            with k.at(PAV, 0, 0, scale=(-1, 1, 1)):
                                pavilion_side(k, PAV, gate)
                    else:
                        pavilion_side(k, PAV, gate)
            with k.at(PAV, OUT):
                W = L - 2 * PAV
                xs = spread(W, n)
                ground_floor(k, W, xs, near)
                with k.use("wall"):
                    storeys(k, W, xs, near=near)
            if k.lod < 2:                                                  # short returns of the pavilions
                with k.use("wall"):
                    for x, f in ((PAV, 1), (L - PAV, -1)):
                        q = [(x, 0, FOOT), (x, OUT, FOOT), (x, OUT, ATTIC), (x, 0, ATTIC)]
                        lv.quads(k, [q[::f]])
        c, d = s.point(a, b, PAV), s.point(b, a, PAV)
        u = np.array([(b[1] - a[1]) / L, -(b[0] - a[0]) / L]) * OUT          # outwards
        path = [a, c, tuple(c - u), tuple(d - u), d, b]
        high = list(path)
        if i == 1:                                                           # the upper storey of the front pavilions stands back: its cornice begins at their fronts
            high[0] = s.point(a, b, SET)
            high.insert(0, (high[0][0] - PAV, high[0][1]))
        if i == 3:
            high[-1] = s.point(b, a, SET)
            high.append((high[-1][0] + PAV, high[-1][1]))
        strings(k, path, high)
        s_gallery(k, c, d, u)
    boxes = [corner_box(O[i], O[(i + 1) % 4], O[i - 1]) for i in range(4)]
    boxes[0][0], boxes[1][0] = s.point(O[0], O[3], SET), s.point(O[1], O[2], SET)
    boxes[0][1], boxes[1][3] = (boxes[0][0][0] + PAV, boxes[0][0][1]), (boxes[1][0][0] - PAV, boxes[1][0][1])
    for box in boxes:
        crown(k, box)
        with k.use("wall"):                                               # inner sides of the attic
            for a, b in zip(box, box[1:] + box[:1]):
                with k.along(a, b) as L, k.at(0, 0.03):
                    lv.poly_face(k, sbox(0, 23.5, L, ATTIC), 0)


def s_gallery(k, c, d, u):
    """Glazed gallery behind the parapet of a side."""
    a, b = np.asarray(c) - u * 5, np.asarray(d) - u * 5
    with k.along(a, b) as L, k.use("gallery"):
        lv.poly_face(k, sbox(-1.0, 24.3, L + 1.0, 27.3), 0, uv0=(0.0, 1.0), aux=0.61)


def roofs(k):
    ring = [FL, FR, BR, BL]
    eave, ridge, inner = g8.inset(ring, 1.5), g8.inset(ring, 9.0), g8.inset(ring, 17.2)
    with k.use("roof"):
        g8.skirt(k, eave, 27.2, ridge, 33.0)
        g8.skirt(k, ridge, 33.0, inner, 28.6)
        s.hip(k, -18.6, 18.6, Y_WALL + 0.9, -13.6, PARAPET - 0.2, 34.8, 5.6)
    with k.use("zinc"):
        k.flat(g8.inset(ring, 0.1), 24.25)                                   # gutter behind the parapet, floor of the gallery
    if k.lod < 2:
        with k.use("trim"):
            lv.sweep(k, [(0, 0), (0.12, 0), (0.12, 0.22), (0, 0.22)], eave, True, 27.05)
            k.flat(Polygon(eave).difference(Polygon(g8.inset(ring, 2.8))), 27.06, up=False)
            s.mould(k, [(-18.6, Y_WALL + 0.9), (18.6, Y_WALL + 0.9)], 0.2, 0.2, PARAPET - 0.35, kind="crown")
        slope = (33.0 - 27.2) / 7.5
        for i, n in ((0, 0), (1, 5), (2, 9), (3, 4)):
            a, b = np.array(eave[i]), np.array(eave[(i + 1) % 4])
            with k.along(a, b) as L:
                for x in (spread(L, n, 11.0) if n else [L * q for q in (0.17, 0.235, 0.3, 0.7, 0.765, 0.83)]):
                    s.dormer(k, x, 2.4, 27.2 + 2.4 * slope, 1.7, 1.05, 1.9, rise=0.85, over=0.3)
        for x in (-10.4, -5.2, 0, 5.2, 10.4):
            s.dormer(k, x, Y_WALL + 2.8, PARAPET - 0.2 + 1.9 * 10.0 / 8.8, 1.8, 1.1, 1.6, rise=0.9, over=0.3)
        for x in (-13.0, 13.0):
            s.knob(k, x, (Y_WALL + 0.9 - 13.6) / 2, 34.7, 2.2, 0.38)


def yards(k):
    """Courts: walls with arched windows, the two wings between them, and the glass roof of the middle court."""
    for c, court in enumerate(COURTS):
        P = court[::-1]                                                   # clockwise: the walls look into the court
        for a, b in zip(P, P[1:] + P[:1]):
            with k.along(a, b) as L:
                with k.use("wall"):
                    lv.poly_face(k, sbox(0, FOOT, L, 28.7), 0)
                n = max(3, round(L / 3.4))
                for z, h in ((1.2, 3.6), (7.0, 2.4), (11.0, 2.6), (15.2, 2.5), (20.0, 2.4)):
                    s.far_row(k, Row(spread(L, n), z, 1.4, h), -0.05)
    ring = g8.inset([FL, FR, BR, BL], 17.2)
    with k.use("zinc"):
        k.flat(Polygon(ring).difference(Polygon(COURTS[0]).union(Polygon(COURTS[1])).union(Polygon(COURTS[2]))), 28.6)
    with k.use("skylight"):
        c = COURTS[1]
        m = [((c[0][0] + c[3][0]) / 2, 0), ((c[1][0] + c[2][0]) / 2, 0)]
        mid0, mid1 = ((c[0][0] + c[3][0]) / 2, (c[0][1] + c[3][1]) / 2, 30.4), ((c[1][0] + c[2][0]) / 2, (c[1][1] + c[2][1]) / 2, 30.4)
        z = 28.7
        k.face([(*c[0], z), (*c[1], z), mid1, mid0]); k.face([(*c[2], z), (*c[3], z), mid0, mid1])
        k.face([(*c[1], z), (*c[2], z), mid1]); k.face([(*c[3], z), (*c[0], z), mid0])


def build(k):
    materials(k)
    middle(k)
    for q in k.mirrored():
        wing(k)
    for x in (-1, 1):
        with k.at(x * (FR[0] + OUT - PAV / 2), FR[1] - OUT):
            loggia_corner(k, -x)
            if x == 1:
                memorial(k)
    blocks(k)
    roofs(k)
    yards(k)


VIEWS = {"a": ((-2.0, -160.0, 22.0), (2.0, -30.0, 16.0), 32)}

if __name__ == "__main__":
    s.write("ministry_agriculture", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r7700814", "w1245205432"],
            info={"name": "Agrárminisztérium", "name_en": "Ministry of Agriculture", "year": 1887, "architect": "Bukovics Gyula"})
