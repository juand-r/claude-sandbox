"""Telephone exchange of Jozsefvaros, Horvath Mihaly ter 17, Budapest (1917; a hotel today).  Red brick and pale stone: a high block with two gables, a wall over the gate, a lower block with a great window, reliefs and statues.

Looked up: outline and year from OpenStreetMap, height of the ground from the terrain of the city.
Measured: the whole front on the square in four photographs of 2021, whose cameras were found together from the joint with number 16, the corner of Nemet utca and the far end of number 16; places agree within 0.2 m, on the ground floor of the high block only within 0.5 m (each window stands under the strip of windows above it).
Seen: gables, roof, gate, balconies, reliefs, grilles in 20 photographs of 2021.
Guessed: front on Nemet utca, courts and everything behind the first 9 m, roofs there, faces and postures of the figures.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_carved as cv  # noqa: E402
import shared_known_city as city  # noqa: E402
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FOOT, Row, lv  # noqa: E402

E, N, FRONT, GROUND = 2595.25, -878.2, 162.4, 104.09 + 0.12                 # middle of the front of the map, on the line of the wall
CORNER, LEFT, RIGHT, BLOCK, JOINT = -27.45, -20.45, -2.87, 3.2, 27.45       # places along the front: Nemet utca, low wing | block with the great window | wall over the gate | high block | number 16
SILL, STONE, STRING = 2.42, 9.66, (11.34, 11.84)                            # ledge under the ground floor windows, top of the stone wall, white string course
ENDS, MIDS, WIDE, HALF = (6.28, 24.24), (10.5, 15.0, 19.64), 1.9, 1.42      # middles of the tall stone strips, width of a window, half width of a strip
ROWS = ((12.1, 1.84), (15.62, 2.12), (19.36, 2.1))                          # sill and height of the windows in the strips
GALLERY, EAVE, PARAPET = (23.15, 25.17), 26.44, 27.26
MAIN_DEEP, RIDGE = 9.2, (9.6, 21.35, 5.3, 34.0)                             # depth of the high block; ends of its ridge, its place in the depth and height
GREAT = (-11.45, 2.79, 11.08, 15.35, 1.92)                                  # great window: middle, half width, sill, where its arch begins, rise
GROUPS = (8.39, 12.75, 17.32)                                              # middles of the piers between the ground floor windows of the high block
ARCHES = (-14.4, -11.4, -8.3)                                               # ground floor windows below it
WEST_EAVE, LOW_EAVE = 20.4, 13.2
LAP = -0.12                                                                 # the brick reaches this far behind the stone that stands before it, so that no slit is left at its edges
PIER, STONE_EDGE = 2.9, [(3.65, 7.6), (4.1, 9.42)]                           # right jamb of the gate; slanting edge of the stone wall beside the brick
GATE = (0.15, 2.75, 3.6, 2.8)                                                # mouth of the gate: middle, half width, where the arch begins, rise


def materials(k):
    k.material("brick", "#a9654b", pattern="brick", size=(0.29, 0.085), color2="#c3ab97", color3="#8f4b39", line=0.012, strength=0.5, vary=0.12)
    k.material("dark brick", "#7b5d55", pattern="brick", size=(0.29, 0.085), color2="#a8968b", color3="#5f4742", line=0.012, strength=0.5, vary=0.12)
    k.material("stone", "#cfc8bb", pattern="ashlar", size=(1.15, 0.58), color2="#b3aa9b", color3="#c1b8a8", line=0.012, strength=0.35, vary=0.09)
    k.material("trim", "#d3ccc0", vary=0.09)
    k.material("rustic", "#c9c0b1", pattern="rustic", size=(60.0, 0.53), color2="#8c8375", color3="#b8ae9e", line=0.03, strength=1.0, vary=0.14)
    k.material("coping", "#d9d5cc", pattern="ashlar", size=(0.5, 0.15), color2="#8f887c", line=0.03, strength=0.8, vary=0.1)
    k.material("relief", "#c6bdae", vary=0.12)
    k.material("rosettes", "#cbc2b2", pattern="carved", motif="rosettes", size=(0.42, 0.3), color2="#8f8677", strength=1.0)
    k.material("braid", "#cbc2b2", pattern="carved", motif="braid", size=(0.6, 0.45), color2="#8f8677", strength=1.0)
    k.material("key", "#cbc2b2", pattern="carved", motif="leaves", size=(0.4, 0.3), color2="#8f8677", strength=1.0)
    k.material("scrolls", "#cbc2b2", pattern="carved", motif="scroll", size=(0.9, 0.42), color2="#8f8677", strength=1.0)
    k.material("hole", "#8b6b5d", vary=0.1)
    k.material("glass", "#2b3a45", rough=0.08, kind="window", pattern="panes", size=(0.63, 1.38), color2="#76826c", color3="#c9c2b2", line=0.075, lit=0.45, inside="home")
    k.material("great glass", "#2b3a45", rough=0.08, kind="window", pattern="panes", size=(0.4, 1.3), color2="#76826c", line=0.06, lit=0.7, inside="hall")
    k.material("dark glass", "#1d2529", rough=0.12, kind="window", pattern="panes", size=(0.7, 1.6), color2="#5d6657", line=0.07, lit=0.5, inside="hall")
    k.material("grille", "#1f2325", rough=0.6, metal=0.3, pattern="lattice", scrolls=True, size=(0.42, 1.25), line=0.035)
    k.material("bars", "#1b1e20", rough=0.6, metal=0.3, pattern="lattice", size=(0.17, 1000.0), line=0.03)
    k.material("iron", "#1f2325", rough=0.6, metal=0.3)
    k.material("oval", "#262c31", rough=0.5, metal=0.3, pattern="scales", size=(0.16, 0.16), color2="#4d575e", line=0.02)
    k.material("slate", "#454d5b", rough=0.5, pattern="diamond", size=(0.42, 0.42), color2="#2f3540", line=0.02, strength=0.7, vary=0.07)
    k.material("zinc", "#565f66", rough=0.5, metal=0.25, vary=0.06)
    k.material("flat", "#98958e", vary=0.1)
    k.material("chimney", "#a06a54", vary=0.12)
    k.material("yard", "#c9bda9", vary=0.1)
    k.material("door", "#4c5a4b", rough=0.55, pattern="planks", size=(0.5, 5.0), line=0.03)
    s.rows_material(k, "#b9a796")


# ---- shapes ---------------------------------------------------------------------------------------------------------------------------------

def bow(x, half, z0, spring, rise, n=14):
    """Opening with an elliptic head."""
    return Polygon([(x - half, z0), (x + half, z0), *[(x + half * math.cos(t), spring + rise * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]])


def behind_of(p):
    """Part of a wall that may be left out behind a stone field: a little less than the field."""
    return p.buffer(LAP, join_style=2)


def far_panes(k, y, mat, shapes):
    """Level 2: windows lie on the wall, no holes are cut."""
    for p in shapes:
        s.pane(k, p, y, mat)


def strip_band(k, x, r0, r1, z0, spring, mat, rise=None, y=-0.09):
    """Carved band up one side of a strip, round its arch and down again."""
    if k.lod == 2:
        return
    n, e = (12, 6)[k.lod], (rise or r0) / r0
    head = [(math.cos(t), math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]
    inner = [(x + r0, z0), *[(x + r0 * c, spring + r0 * e * q) for c, q in head], (x - r0, z0)]
    outer = [(x + r1, z0), *[(x + r1 * c, spring + (r0 * e + r1 - r0) * q) for c, q in head], (x - r1, z0)]
    at = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(inner[:-1], inner[1:])])]) * (r0 + r1) / 2 / r0
    v = [p for (a, b), (c, d) in zip(inner, outer) for p in ([a, y, b], [c, y, d])]
    with k.use(mat):
        k.mesh(v, [f for i in range(len(inner) - 1) for f in ([2 * i, 2 * i + 1, 2 * i + 3], [2 * i, 2 * i + 3, 2 * i + 2])], uv=[q for u in at for q in ([u, 0.0], [u, r1 - r0])])


def ribbon(k, outer, inner, d, back=0.25):
    """Coping that follows a bent line from right to left: front, outer and inner side."""
    q = []
    for a, b, c, e in zip(outer[:-1], outer[1:], inner[:-1], inner[1:]):
        q += [[(a[0], -d, a[1]), (b[0], -d, b[1]), (e[0], -d, e[1]), (c[0], -d, c[1])], [(a[0], back, a[1]), (b[0], back, b[1]), (b[0], -d, b[1]), (a[0], -d, a[1])], [(e[0], 0, e[1]), (c[0], 0, c[1]), (c[0], -d, c[1]), (e[0], -d, e[1])]]
    lv.quads(k, q)


def oval(k, x, z, rx, ry, ring, y=-0.05):
    """Oval grille in a wide stone ring with a garland over it."""
    n = (18, 10, 6)[k.lod]
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    shape = lambda a, b: Polygon([(x + a * math.cos(q), z + b * math.sin(q)) for q in t])
    if k.lod == 2:
        with k.use("trim"):
            lv.poly_face(k, shape(rx + ring, ry + ring), y - 0.12)
        with k.use("oval"):
            return lv.poly_face(k, shape(rx, ry), y - 0.2)
    with k.use("trim"):
        lv.poly_face(k, shape(rx + ring, ry + ring).difference(shape(rx, ry)), y)
    with k.use("oval"):
        lv.poly_face(k, shape(rx, ry), y + 0.03)
    if k.lod == 0:
        with k.use("iron"):
            lv.poly_face(k, shape(rx * 0.3, rx * 0.3), y)
        cv.carve(k, [(x + (rx + ring * 0.75) * math.cos(a), -0.1, z + (ry + ring * 0.75) * math.sin(a), 0.13, 0.12, 0.13) for a in np.radians(np.linspace(15, 165, 11))], 150, "trim")
        cv.carve(k, [("cap", x, -0.05, z - ry - ring + 0.12, x, -0.28, z - ry - ring + 0.05, 0.07, 0.05)], 20, "iron")


# ---- parts of the high block ------------------------------------------------------------------------------------------------------------------

def strip(k, x, top, rows, mat, arch_sill):
    """Tall strip of stone with windows one above the other and panels between them; its head is round."""
    shape = s.arch(x, STRING[1], 2 * HALF, top, n=(12, 6, 4)[k.lod])
    windows = [Row((x,), z, WIDE, h, frame=0, sill=0, bars=(3, 0.36, 1)) for z, h in rows] + [Row((x,), arch_sill, WIDE, top - 0.72 - arch_sill, kind="arch", frame=0, sill=0, bars=(3, 0.0, 1))]
    if k.lod == 2:
        with k.use("trim"):
            lv.poly_face(k, shape, -0.12)
        far_panes(k, -0.24, "glass", [sbox(x - WIDE / 2, w.z, x + WIDE / 2, w.z + w.h) for w in windows])
        return shape
    with k.use("trim"), k.at(0, -0.06, 0):
        s.front(k, 0, 0, 0, windows, depth=0.28, outline=shape)
    strip_band(k, x, 1.04, 1.34, STRING[1], top - HALF, mat)
    if k.lod:
        return shape
    tops = [z + h for z, h in rows]
    with k.use("trim"):
        for low, sill in zip(tops, [z for z, _ in rows[1:]] + [arch_sill]):
            s.slab(k, x - 1.0, x + 1.0, sill - 0.14, sill, 0.2, y=-0.06)
            s.slab(k, x - 0.98, x + 0.98, low + 0.1, low + 0.24, 0.14, y=-0.06)
            if x in ENDS:
                s.slab(k, x - 0.84, x + 0.84, low + 0.42, sill - 0.3, 0.05, y=-0.06)
            else:
                for q in (-0.46, 0.46):
                    s.slab(k, x + q - 0.34, x + q + 0.34, low + 0.42, sill - 0.3, 0.05, y=-0.06)
    with k.use("iron"):
        s.slab(k, x - WIDE / 2, x + WIDE / 2, arch_sill + 0.02, arch_sill + 0.16, 0.04)
    if x in ENDS:
        cv.carve(k, cv.shield(0.62, 0.72), 90, "relief", x, 14.78, -0.1)
    return shape


def gable_lines(k, x):
    """Outer and inner edge of the coping of a gable whose middle is at x; fewer corners from far away."""
    half = [(3.2, EAVE - 0.1), (3.2, EAVE + 0.75), (2.75, EAVE + 1.45), (1.35, EAVE + 3.45), (0.85, EAVE + 4.05), (0.4, EAVE + 4.45), (0.0, EAVE + 4.6)]
    less = [(2.55, EAVE - 0.1), (2.55, EAVE + 0.62), (2.25, EAVE + 1.12), (0.92, EAVE + 3.02), (0.6, EAVE + 3.48), (0.3, EAVE + 3.82), (0.0, EAVE + 3.95)]
    if k.lod == 2:
        half, less = ([p[i] for i in (0, 2, 4, 6)] for p in (half, less))
    line = lambda p: [(x + a, z) for a, z in p] + [(x - a, z) for a, z in p[-2::-1]]
    return line(half), line(less)


def console(k, x):
    """Long bracket under the foot of a gable: a fluted block, a round shaft and a beam with a head that looks out."""
    if k.lod == 2:
        return
    with k.use("trim"):
        s.slab(k, x - 0.34, x + 0.34, 22.76, 23.85, 0.5)
        s.slab(k, x - 0.42, x + 0.42, 26.0, 27.45, 0.52)
        if k.lod:
            return s.slab(k, x - 0.2, x + 0.2, 23.85, 26.0, 0.45, top=False, bottom=False)
        for q in (-0.2, 0.0, 0.2):
            s.slab(k, x + q - 0.07, x + q + 0.07, 22.6, 23.4, 0.57)
        with k.at(x, -0.26, 23.85):
            k.lathe([(0.27, 0.0), (0.27, 0.12), (0.2, 0.2), (0.2, 1.8), (0.25, 1.86), (0.25, 1.95), (0.31, 2.15)], 8)
    cv.carve(k, [("cap", 0, 0.0, 0, 0, -0.95, 0.02, 0.24, 0.2), ("cap", 0, -0.9, 0.05, 0, -1.25, -0.05, 0.2, 0.11), *cv.both([(0.13, -0.95, 0.17, 0.09, 0.12, 0.09)])], 110, "trim", x, 26.62, -0.4)


def gallery(k):
    """Top floor of the middle part: five windows between pairs of thick half columns, white cornice, parapet with square holes."""
    a, b = ENDS[0] + 3.2, ENDS[1] - 3.2
    xs = (10.69, 12.92, 15.15, 17.4, 19.65)
    with k.use("trim"):
        s.front(k, b, 22.71, EAVE, [Row(xs, GALLERY[0] + 0.05, 0.98, 1.84, frame=0, sill=0, bars=(2, 0.4, 1))], depth=0.3, x0=a)
    if k.lod < 2:
        s.carved(k, [(a, 0), (b, 0)], 22.72, 0.42, "scrolls", out=0.1)
        with k.use("trim"):
            s.slab(k, a, b, 23.1, 23.2, 0.34)
            s.slab(k, a, b, 25.2, 25.68, 0.3, top=False)
    if k.lod == 0:
        with k.use("trim"):
            for i, x in enumerate((9.9, 11.5, 12.1, 13.72, 14.34, 15.94, 16.54, 18.2, 18.82, 20.44)):
                with k.at(x, -0.06, 23.2):
                    k.lathe([(0.29, 0), (0.29, 0.1), (0.23, 0.18), (0.25, 0.8), (0.22, 1.4), (0.28, 1.46), (0.24, 1.54), (0.33, 1.74), (0.33, 1.84), (0.27, 2.0)] if i % 2 else [(0.29, 0), (0.29, 0.1), (0.22, 0.2), (0.22, 1.38), (0.28, 1.44), (0.3, 1.7), (0.36, 1.92), (0.36, 2.0)], 8, a0=180, a1=360)
    with k.use("coping"):
        s.mould(k, [(a, 0), (b, 0)], 0.5, EAVE - 25.68, 25.68)
    parapet(k, a, b, EAVE, PARAPET)


def parapet(k, a, b, z0, z1, y=-0.12, step=0.76, size=(0.42, 0.25)):
    """Low stone wall with a row of small square holes, 0.3 m thick."""
    with k.use("trim"):
        if k.lod == 2:
            return lv.poly_face(k, sbox(a, z0, b, z1), y)
        s.slab(k, a, b, z0, z1, 0.3, bottom=False, y=y + 0.3)
        lv.quads(k, [[(b, y + 0.3, z0), (a, y + 0.3, z0), (a, y + 0.3, z1), (b, y + 0.3, z1)]])
    if k.lod == 0:
        n, m = max(1, round((b - a) / step)), (z0 + z1) / 2
        with k.use("trim"):
            s.slab(k, a, b, z1 - 0.13, z1, 0.06, y=y)
        with k.use("hole"):
            for x in s.spread(b - a, n):
                lv.poly_face(k, sbox(a + x - size[0] / 2, m - size[1] / 2 - 0.05, a + x + size[0] / 2, m + size[1] / 2 - 0.05), y - 0.012)


def balcony(k, x):
    """Round balcony of stone on three rings, 3.6 m wide."""
    n = (12, 7)[k.lod > 0]
    if k.lod == 2:
        with k.use("trim"):
            return k.box(3.4, 1.05, 1.7, x, -0.5, 10.3, bottom=True)
    with k.at(x, 0, 0, scale=(1.8, 1.15, 1)), k.use("trim"):
        k.lathe([(0.0, 9.55), (0.62, 9.62), (0.7, 9.85), (0.8, 9.9), (0.86, 10.16), (0.94, 10.22), (1.0, 10.5), (1.05, 10.55), (1.05, 10.74), (0.98, 10.8), (0.98, 11.72), (1.03, 11.78), (1.03, 11.98), (0.86, 11.98), (0.86, 10.8), (0.0, 10.8)] if k.lod == 0
                else [(0.0, 9.55), (0.7, 9.7), (1.03, 10.55), (1.03, 11.98), (0.86, 11.98), (0.86, 10.8), (0.0, 10.8)], n, a0=180, a1=360, crease=35)
    if k.lod == 0:
        with k.use("hole"):
            for t in np.radians(np.linspace(198, 342, 9)):
                c, q = 1.8 * 0.985 * math.cos(t), 1.15 * 0.985 * math.sin(t)
                u = np.array([-1.8 * math.sin(t), 1.15 * math.cos(t)])
                u *= 0.15 / np.linalg.norm(u)
                o = np.array([1.15 * math.cos(t), 1.8 * math.sin(t)])
                o *= 0.015 / np.linalg.norm(o)
                lv.quads(k, [[(x + c + o[0] - u[0], q + o[1] - u[1], 11.1), (x + c + o[0] + u[0], q + o[1] + u[1], 11.1), (x + c + o[0] + u[0], q + o[1] + u[1], 11.42), (x + c + o[0] - u[0], q + o[1] - u[1], 11.42)]])


def bird(k, x, z):
    """Dove with a letter between two rays of feathers."""
    wing = [q for i in range(5) for q in cv.rod([(0.08, 0.02 + 0.07 * i), (0.66 - 0.07 * i, 0.12 + 0.17 * i)], 0.1, 0.06, 0.02)]
    cv.carve(k, [(0, -0.1, 0.05, 0.13, 0.14, 0.28), (0, -0.16, 0.36, 0.1, 0.11, 0.1), ("cap", 0, -0.1, -0.2, 0, -0.06, -0.42, 0.13, 0.17), *cv.both(wing), *cv.put(cv.scroll(0.16, 1.2, 0.06), 0, -0.55)], 200, "relief", x, z, 0.0, 1.15)


def high_block(k):
    a, b = BLOCK, JOINT
    low = STONE_EDGE[1][0]                                                    # the stone wall begins beside the gate
    strips = [strip(k, x, 25.82, ROWS, "rosettes", 22.97) for x in ENDS] + [strip(k, x, 22.02, ROWS[:2], "key", 19.36) for x in MIDS]
    ga, gb = ENDS[0] + 3.2, ENDS[1] - 3.2
    lines = [gable_lines(k, x) for x in ENDS]
    gables = [Polygon([(x - 3.1 if x > 9 else a, EAVE - 0.2), (min(x + 3.1, b), EAVE - 0.2), *[(min(max(u, a), b), z) for u, z in inner[1:-1]]]) for x, (_, inner) in zip(ENDS, lines)]
    wall = unary_union([sbox(a, STONE, b, 22.71), sbox(a, 22.6, ga, EAVE), sbox(gb, 22.6, b, EAVE), *[g.intersection(sbox(a, 0, b, EAVE + 2.25)) for g in gables]])
    dark = [sbox(MIDS[i] + HALF, STRING[1], MIDS[i + 1] - HALF, 20.19) for i in (0, 1)]
    bands = [sbox(a, STRING[0], b, STRING[1]), sbox(MIDS[0] - HALF - 0.5, 20.19, MIDS[2] + HALF + 0.5, 20.74), sbox(a, 23.81, ga - 0.9, 24.33), sbox(gb + 0.9, 23.81, b, 24.33)]
    cut = unary_union(strips)
    with k.use("brick"):
        lv.poly_face(k, wall.difference(unary_union([behind_of(cut), *dark, *[behind_of(p) for p in bands]])) if k.lod < 2 else wall, 0)
    with k.use("dark brick"):
        for p in dark:
            lv.poly_face(k, p.buffer(-LAP, join_style=2).difference(unary_union([wall.intersection(sbox(a, 20.19, b, 40)), sbox(a, 0, b, STRING[1])])) if k.lod < 2 else p, 0 if k.lod < 2 else -0.08)
    with k.use("trim"):
        for p in bands:
            lv.poly_face(k, p.difference(cut), -0.03 if k.lod < 2 else -0.1)
        for g in gables:
            lv.poly_face(k, g.intersection(sbox(a, EAVE + 2.2, b, 40)), -0.02)
    for x, (outer, inner) in zip(ENDS, lines):
        with k.use("coping"):
            ribbon(k, outer, inner, 0.38)
        oval(k, x, 28.8, 0.66, 0.74, 0.42, -0.09)
        for q in (-2.78, 2.78):
            console(k, x + q)
        balcony(k, x)
    gallery(k)
    # stone wall of the two lowest floors
    windows = [(x, 1.36) for x in (ENDS[0], *MIDS)]
    pairs = [Row(tuple(q for x in (*MIDS, ENDS[0], ENDS[1]) for q in (x - 0.77, x + 0.77)), 7.68, 0.72, 1.88, frame=0, sill=0.1, bars=(1, 0.3, 1))]
    shapes = [bow(x, h, SILL, 4.85, 1.35, (12, 6, 4)[k.lod]) for x, h in windows]
    gate = bow(ENDS[1], 1.67, FOOT, 4.4, 1.64, (12, 8, 6)[k.lod])
    with k.use("stone"), k.at(0, -0.05, 0):
        s.front(k, b, FOOT, STONE, pairs if k.lod < 2 else [], gates=[*shapes, gate] if k.lod < 2 else [gate], depth=0.3, back=0.45, x0=low)
    if k.lod == 2:
        far_panes(k, -0.17, "glass", [sbox(x - 1.1, 7.7, x + 1.1, 9.5) for x in (*MIDS, *ENDS)])
    with k.use("stone"):
        lv.quads(k, [[(low, -0.05, STONE), (b, -0.05, STONE), (b, 0, STONE), (low, 0, STONE)]])
    grilles(k, shapes)
    with k.use("bars"):
        lv.poly_face(k, gate.intersection(sbox(0, 0.05, 40, 9)), 0.4)
    with k.use("stone"):                                                       # porch behind the bars, a door at its end
        lv.rim(k, gate, 0.4, 2.2)
    with k.use("door"):
        lv.poly_face(k, gate, 2.2)
    with k.use("iron"):
        if k.lod < 2:
            s.slab(k, 22.5, 26.0, 4.2, 4.34, 0.06, y=0.4)
            lv.poly_face(k, s.disc(ENDS[1], 5.05, 0.42, 10), 0.36)
    plinth(k, PIER, 22.3, [ENDS[0], *MIDS]); plinth(k, 26.2, b, [])
    if k.lod == 2:
        return
    s.wedges(k, ENDS[1], 4.4, 1.67, 2.6, 13, -0.14, "trim", 1.64)
    with k.use("trim"):
        s.slab(k, 22.7, 25.8, 7.1, 7.45, 0.2)
        for x in (*MIDS, *ENDS):                                               # thick half column between the two windows
            if k.lod == 0:
                with k.at(x, -0.04, 7.68):
                    k.lathe([(0.4, 0), (0.4, 0.14), (0.31, 0.22), (0.29, 1.3), (0.35, 1.36), (0.37, 1.75), (0.45, 1.9)], 8, a0=180, a1=360)
                s.slab(k, x - 1.3, x + 1.3, 7.5, 7.68, 0.16)
        s.slab(k, GROUPS[1] - 0.55, GROUPS[1] + 0.55, SILL, 5.6, 0.12, bottom=False)
        for x in (GROUPS[0], GROUPS[2]):                                       # pairs of short thick columns between the arches
            s.slab(k, x - 0.66, x + 0.66, 4.85, 5.3, 0.3)
            for q in (-0.33, 0.33):
                if k.lod == 0:
                    with k.at(x + q, -0.02, SILL):
                        k.lathe([(0.32, 0), (0.32, 0.14), (0.25, 0.24), (0.25, 1.6), (0.3, 1.66), (0.26, 1.76), (0.33, 2.3), (0.33, 2.43)], 8, a0=180, a1=360)
                else:
                    s.slab(k, x + q - 0.25, x + q + 0.25, SILL, 4.85, 0.25, top=False, bottom=False)
    with k.use("rustic"):
        s.slab(k, PIER, 4.9, SILL, SILL + 2.35, 0.2, bottom=False)
    if k.lod == 0:
        for x in (GROUPS[0], GROUPS[2]):
            cv.carve(k, [*cv.put(cv.child(), -0.32, 0.0, 1.0), *cv.put(cv.child(), 0.32, 0.0, 1.0)], 300, "relief", x, 5.3, -0.12)
        for x in GROUPS:
            bird(k, x, 8.75)
        for x in (GROUPS[1], 21.95):
            cv.carve(k, cv.put(cv.rose(0.24, 7), 0, 0), 60, "relief", x, 6.1, -0.05)


def grilles(k, shapes):
    """Dark windows of the ground floor behind wrought iron."""
    for p in shapes:
        s.pane(k, p, (0.35, 0.02, -0.17)[k.lod], "dark glass")
        if k.lod < 2:
            with k.use("grille"):
                lv.poly_face(k, p, (0.08, -0.03)[k.lod], uv0=p.bounds[:2])


def plinth(k, a, b, cellars):
    """Ledge under the windows, a smooth band and the base with its low cellar windows."""
    if k.lod == 2 or b - a < 0.5:
        return
    with k.use("trim"):
        s.slab(k, a, b, SILL - 0.14, SILL, 0.36); s.slab(k, a, b, 1.72, SILL - 0.14, 0.24, top=False, bottom=False)
        s.slab(k, a, b, FOOT, 1.72, 0.3, bottom=False)
    if k.lod == 0:
        for x in cellars:
            p = bow(x, 0.76, 0.2, 0.75, 0.5, 8)
            with k.use("dark glass"):
                lv.poly_face(k, p, -0.31, aux=0.3)
            with k.use("bars"):
                lv.poly_face(k, p, -0.325)


def high_roof(k):
    a, b, d = BLOCK + 0.25, JOINT - 0.25, MAIN_DEEP
    x0, x1, y, z = RIDGE
    foot = EAVE + 0.1
    with k.use("slate"):
        lv.quads(k, [[(a, 0.7, foot), (b, 0.7, foot), (x1, y, z), (x0, y, z)], [(b, d, foot), (a, d, foot), (x0, y, z), (x1, y, z)]])
        lv.tris(k, [[(b, 0.7, foot), (b, d, foot), (x1, y, z)], [(a, d, foot), (a, 0.7, foot), (x0, y, z)]])
        for x in ENDS:                                                         # roofs of the two gables
            outer, _ = gable_lines(k, x)
            p = [(min(max(u, BLOCK), JOINT), w - 0.1) for u, w in outer[1:-1]]
            lv.quads(k, [[(u, 3.6, w), (m, 3.6, n), (m, 0.25, n), (u, 0.25, w)] for (u, w), (m, n) in zip(p[:-1], p[1:])])
            k.face([(u, 3.6, w) for u, w in p[::-1]])
    with k.use("slate"):
        k.flat([(BLOCK, 0), (JOINT, 0), (JOINT, d), (BLOCK, d)], EAVE - 0.05)
    if k.lod == 2:
        return
    at = lambda q: 0.7 + (q - foot) * (y - 0.7) / (z - foot)                   # depth of the front slope at a height
    for x in (10.75, 14.95, 19.1):
        p = Polygon([(x - 0.85, 27.2), (x + 0.85, 27.2), (x + 0.85, 28.75), (x + 0.5, 29.25), (x - 0.5, 29.25), (x - 0.85, 28.75)])
        f = at(27.2) + 0.05
        with k.use("zinc"):
            lv.poly_face(k, p.difference(p.buffer(-0.16)), f)
            c = list(p.exterior.coords)
            lv.quads(k, [[(u, f, w), (u, at(w) + 0.4, w), (m, at(n) + 0.4, n), (m, f, n)] for (u, w), (m, n) in zip(c[1:-1], c[2:])])
        s.pane(k, p.buffer(-0.16), f + 0.06, "glass")
    if k.lod:
        return
    for x, q, r in ((12.5, 30.35, 0.5), (17.4, 30.35, 0.5), (10.75, 31.75, 0.4), (15.1, 31.75, 0.4), (19.6, 31.75, 0.4)):
        f = at(q - r) - 0.12
        with k.use("zinc"):
            lv.poly_face(k, s.disc(x, q, r + 0.28, 12).difference(s.disc(x, q, r, 12)), f)
            c = [(x + (r + 0.28) * math.cos(t), q + (r + 0.28) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)]
            lv.quads(k, [[(u, f, w), (u, at(w) + 0.3, w), (m, at(n) + 0.3, n), (m, f, n)] for (u, w), (m, n) in zip(c[:-1], c[1:])])
            with k.at(x, f + 0.05, q + r + 0.25):
                k.lathe([(0.07, 0), (0.05, 0.15), (0.12, 0.25), (0.0, 0.5)], 5)
        s.pane(k, s.disc(x, q, r, 12), f + 0.05, "glass")
    with k.use("zinc"), k.at(0, y, z):                                         # crest with its spikes
        k.box(x1 - x0, 0.24, 0.3, (x0 + x1) / 2, 0, -0.1)
        for i, x in enumerate(np.linspace(x0, x1, 14)):
            big = i in (0, 13)
            with k.at(x, 0, 0.2, scale=2.0 if big else 1.0):
                k.lathe([(0.1, 0), (0.05, 0.3), (0.1, 0.4), (0.04, 0.5), (0.0, 0.95)], 5)
        for u, m in zip(np.linspace(x0, x1, 14)[:-1], np.linspace(x0, x1, 14)[1:]):
            lv.poly_face(k, s.disc((u + m) / 2, 0.28, 0.4, 10).difference(s.disc((u + m) / 2, 0.28, 0.3, 10)).intersection(sbox(u, 0.2, m, 1)), 0)


# ---- gate ------------------------------------------------------------------------------------------------------------------------------------

def gate_wall(k):
    """Brick wall over the gate of the court, its deep arch and the iron gate."""
    m, half, spring, rise = GATE
    a, b = RIGHT, STONE_EDGE[1][0]
    n = (14, 8, 6)[k.lod]
    mouth, inner = bow(m, half, FOOT, spring, rise, n), bow(m, 1.95, FOOT, 3.5, 2.4, n)
    ring = bow(m, half + 1.0, FOOT, spring, rise + 1.95, n)
    stone = unary_union([ring, sbox(a, FOOT, b, 5.2), Polygon([(PIER, 4), (b, 4), STONE_EDGE[1], STONE_EDGE[0], (PIER, 7.0)])]).intersection(sbox(a, FOOT, b, STONE_EDGE[1][1]))
    with k.use("trim"):
        lv.poly_face(k, stone.difference(mouth), -0.05)
    with k.use("brick"):
        lv.poly_face(k, unary_union([sbox(a, 4.0, BLOCK, 11.3), sbox(BLOCK, 4.0, b, STONE)]).difference(behind_of(stone)), 0)
    with k.use("coping"):
        s.slab(k, a, BLOCK, 11.3, 11.9, 0.28)
    with k.use("stone"):                                                       # splayed reveal, wall behind it seen from the court
        t = np.linspace(0, math.pi, n + 1)
        p = [(m + half, FOOT), *[(m + half * math.cos(q), spring + rise * math.sin(q)) for q in t], (m - half, FOOT)]
        g = [(m + 1.95, FOOT), *[(m + 1.95 * math.cos(q), 3.5 + 2.4 * math.sin(q)) for q in t], (m - 1.95, FOOT)]
        lv.quads(k, [[(p[i][0], -0.05, p[i][1]), (p[i + 1][0], -0.05, p[i + 1][1]), (g[i + 1][0], 1.95, g[i + 1][1]), (g[i][0], 1.95, g[i][1])] for i in range(len(p) - 1)])
    with k.use("brick"), k.along((BLOCK, 1.95), (RIGHT, 1.95)) as L:
        lv.poly_face(k, sbox(0, FOOT, L, 11.9).difference(Polygon([(BLOCK - x, z) for x, z in inner.exterior.coords])), 0)
    with k.use("trim"):
        lv.quads(k, [[(a, 0, 11.9), (BLOCK, 0, 11.9), (BLOCK, 1.95, 11.9), (a, 1.95, 11.9)]])
    with k.use("flat"):                                                        # threshold: the ground of the city ends at the wall, the floor of the court begins behind it
        k.face([(m - half, -0.3, 0.0), (m + half, -0.3, 0.0), (m + half, 1.9, 0.05), (m - half, 1.9, 0.05)])
    with k.use("bars"):
        lv.poly_face(k, inner.intersection(sbox(-9, 0.05, 9, 9)), 1.74)
    with k.use("iron"):
        for z in (2.9, 4.1) if k.lod < 2 else ():
            s.slab(k, m - 1.9, m + 1.9, z, z + 0.1, 0.05, y=1.74)
    if k.lod:
        return
    with k.use("trim"):                                                        # post of the small door with a child on it
        with k.at(m + 0.8, 1.35, 0):
            k.box(0.46, 0.46, 0.5); k.lathe([(0.23, 0.5), (0.19, 0.6), (0.19, 2.6), (0.28, 2.75), (0.28, 2.9)], 8); k.box(0.62, 0.5, 0.42, z=2.9)
        k.box(1.2, 0.4, 0.42, m + 1.55, 1.35, 2.9, bottom=True)
    cv.carve(k, cv.child(seated=False), 260, "relief", m + 0.8, 3.3, 1.35, 1.25, wall=9)
    with k.use("iron"):                                                        # two arms with the cable of a lamp before the wall
        for x in (-0.9, 1.45):
            s.slab(k, x - 0.05, x + 0.05, 10.35, 10.8, 0.5)
    pts = [(-0.9 + 2.35 * i / 8, -0.48, 10.6 - 1.35 * math.sin(math.pi * i / 8)) for i in range(9)]
    with k.use("iron"), k.nocollide():
        k.tube(pts, 0.035, 4)


# ---- block with the great window -------------------------------------------------------------------------------------------------------------

def person(h, x, z, pose="stand", turn=0.0, seed=0, lean=0.0):
    return cv.put(cv.person(h, pose, turn, seed), x, z, turn=lean)


def west_block(k):
    a, b = LEFT, RIGHT
    x, half, sill, spring, rise = GREAT
    n = (16, 8, 5)[k.lod]
    opening, frame = bow(x, half, sill, spring, rise, n), bow(x, half + 0.78, 9.6, spring, rise + 0.98, n)
    stone = Polygon([(a, 2), (b, 2), (b, 7.35), (-3.83, 8.86), (-6.47, 8.86), (-6.47, 9.35), (-16.4, 9.35), (-16.4, 8.86), (-19.4, 8.86), (a, 7.35)])
    band = sbox(-16.9, 19.66, -6.1, WEST_EAVE)
    wall = sbox(a, 7, b, WEST_EAVE).difference(unary_union([behind_of(p) for p in (stone, frame, band)]))
    far = k.lod == 2
    with k.use("dark brick"):
        lv.poly_face(k, sbox(a, 10.7, x, WEST_EAVE) if far else wall.intersection(sbox(a, 10.7, x, 30)), 0)
    with k.use("brick"):
        lv.poly_face(k, unary_union([sbox(x, 7, b, WEST_EAVE), sbox(a, 7, x, 10.7)]) if far else wall.difference(sbox(a, 10.7, x, 30)), 0)
    with k.use("trim"):
        lv.poly_face(k, band, -0.1 if far else -0.03)
        lv.poly_face(k, frame if far else frame.difference(opening), -0.16 if far else -0.08)
        if k.lod == 0:
            lv.rim(k, opening, -0.08, 0.5)
    strip_band(k, x, half + 0.16, half + 0.61, sill, spring, "braid", rise + 0.2, -0.1)
    for q in (-1, 1):
        oval(k, -11.6 + q * 6.24, 18.85, 0.68, 0.98, 0.42)
    s.pane(k, opening, (0.42, -0.04, -0.28)[k.lod], "great glass")
    if k.lod < 2:
        with k.use("trim"):                                                    # bars of stone in the great window, parapet under it
            for u, v in ((-12.86, -12.54), (-10.44, -10.12)):
                s.slab(k, u, v, sill, 17.1, 0.3, y=0.4 if k.lod == 0 else 0.1, top=False, bottom=False)
            s.slab(k, x - half, x + half, 14.9, 15.32, 0.34, y=0.4 if k.lod == 0 else 0.1)
            s.slab(k, x - 3.55, x + 3.55, 9.95, sill, 0.4)
            s.slab(k, x - 3.68, x + 3.68, 9.75, 9.95, 0.6)
    if k.lod == 0:
        with k.use("hole"):
            for q in s.spread(6.6, 13):
                lv.poly_face(k, sbox(x - 3.3 + q - 0.17, 10.35, x - 3.3 + q + 0.17, 10.65), -0.412)
        with k.use("trim"):
            s.slab(k, x - 3.3, x - 2.6, 9.42, 9.75, 0.4); s.slab(k, x + 2.6, x + 3.3, 9.42, 9.75, 0.4)
        with k.use("bars"):
            lv.poly_face(k, sbox(x - half, sill, x + half, sill + 0.85), 0.3)
        with k.use("trim"):                                                    # shield under the cornice
            lv.poly_face(k, Polygon([(-12.4, 20.4), *[(-11.55 + 0.85 * math.cos(t), 19.35 + 0.85 * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 9)], (-10.7, 20.4)]), -0.26)
            lv.rim(k, Polygon([(-12.4, 20.4), *[(-11.55 + 0.85 * math.cos(t), 19.35 + 0.85 * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 9)], (-10.7, 20.4)]), -0.26, 0)
            s.slab(k, -12.45, -10.65, 20.15, 20.4, 0.34)
        angel = [*cv.rod([(0.2, 0.3), (0.75, 0.2), (1.5, 0.12), (2.1, 0.05)], 0.19, 0.1), (0.1, -0.12, 0.42, 0.13, 0.13, 0.14), *cv.rod([(0.75, 0.3), (1.3, 0.62)], 0.13, 0.05), *cv.rod([(0.7, 0.3), (1.15, 0.72)], 0.12, 0.05)]
        cv.carve(k, cv.both(cv.put(angel, 0.95, 0)), 440, "relief", -11.55, 19.62, -0.03)     # two winged figures beside it
    # stone with three windows and the reliefs
    shapes = [bow(q, 0.94, SILL, 4.72, 0.92, (10, 6, 4)[k.lod]) for q in ARCHES]
    with k.use("trim"):
        lv.poly_face(k, stone if far else stone.difference(unary_union(shapes)), -0.05)
        for p in shapes if k.lod == 0 else ():
            lv.rim(k, p, -0.05, 0.4)
    with k.use("stone"):
        lv.poly_face(k, sbox(a, FOOT, b, 2.05), -0.05)
    grilles(k, shapes)
    plinth(k, a, b + 0.27, [ARCHES[0], ARCHES[2]])
    if k.lod < 2:
        with k.use("rustic"):
            s.slab(k, a, -15.5, SILL, 4.57, 0.2); s.slab(k, -7.2, b + 0.27, SILL, 4.57, 0.2)
        with k.use("trim"):
            s.slab(k, a, -15.5, 4.57, 4.72, 0.26); s.slab(k, -7.2, b + 0.27, 4.57, 4.72, 0.26)
    if k.lod == 0:
        with k.use("trim"):
            for q in ((ARCHES[0] + ARCHES[1]) / 2, (ARCHES[1] + ARCHES[2]) / 2):   # short thick columns between the arches
                with k.at(q, -0.02, SILL):
                    k.lathe([(0.52, 0), (0.52, 0.15), (0.42, 0.25), (0.4, 1.55), (0.5, 1.62), (0.42, 1.72), (0.56, 2.2), (0.56, 2.32)], 9, a0=180, a1=360)
        cv.carve(k, [*person(3.5, 0.25, 0.0, "reach", -0.6, 1, 6), *person(2.1, -1.15, 0.0, "stand", 0.8, 2), *person(2.3, 1.5, 0.0, "kneel", -0.8, 3), *cv.rod([(0.35, 2.9), (1.2, 3.3), (2.0, 2.75)], 0.16, 0.06), *cv.rod([(0.35, 2.7), (1.3, 2.9), (2.0, 2.3)], 0.14, 0.05)], 1100, "relief", -5.25, 4.85, -0.05)
        cv.carve(k, [*person(3.5, -0.3, 0.0, "up", 0.5, 2, -4), *person(2.5, 1.2, 0.0, "kneel", 0.7, 1), *person(2.0, -1.5, 0.0, "stand", 0.6, 3)], 950, "relief", -17.7, 4.85, -0.05)
        for q, t in ((-12.9, 1), (-9.85, -1)):                                 # resting figures over the pillars
            cv.carve(k, [*cv.rod([(0, 0.15), (0.05 * t, 0.75)], 0.2, 0.22), (0.05 * t, -0.16, 1.08, 0.15, 0.15, 0.18), *cv.rod([(0, 0.15), (0.6 * t, 0.42), (0.95 * t, 0.02)], 0.15, 0.08), *cv.rod([(0.05 * t, 0.8), (-0.45 * t, 0.45), (-0.5 * t, 0.05)], 0.1, 0.07)], 260, "relief", q, 5.5, -0.05)
        cv.carve(k, [*cv.rod([(-2.6, 0.1), (-1.2, 0.3), (0.0, 0.1), (1.3, 0.32), (2.6, 0.2)], 0.1, 0.05), *cv.rod([(0.7, 0.2), (1.6, 0.6), (2.5, 0.55)], 0.09, 0.05), (-1.1, -0.06, 0.45, 0.14, 0.1, 0.14), (1.2, -0.06, 0.5, 0.14, 0.1, 0.14), *cv.rod([(-1.2, 0.3), (-2.2, 0.62), (-2.9, 0.5)], 0.08, 0.04)], 260, "relief", -11.4, 7.9, -0.03)
    # cornice, attic, statues
    ring = [(a, 8.5), (a, 0), (b, 0), (b, 8.5)]
    with k.use("coping"):
        s.mould(k, ring, 0.55, 1.15, WEST_EAVE)
    top = WEST_EAVE + 1.2
    with k.use("flat"):
        k.flat([(a, 0), (b, 0), (b, 8.5), (a, 8.5)], top - 0.05)
    parapet(k, -15.1, -7.5, top, top + 0.82, -0.1)
    curve = Polygon([(-15.0, top), (-7.6, top), (-7.6, 22.9), (-8.3, 23.75), (-11.3, 24.05), (-14.3, 23.75), (-15.0, 22.9)])
    with k.use("brick"):
        lv.poly_face(k, curve, 0.9)
        k.face([(x, 1.15, z) for x, z in list(curve.exterior.coords)[:0:-1]])
    with k.use("trim"):
        edge = [(-15.0, 22.7), (-14.3, 23.75), (-11.3, 24.05), (-8.3, 23.75), (-7.6, 22.7)]
        with k.at(0, 0.9, 0):
            far or ribbon(k, edge[::-1], [(q, z - 0.4) for q, z in edge][::-1], 0.14, 0.5)
        for c in (-17.75, -5.45):
            if far:
                k.box(4.2, 2.4, 2.2, c, 1.5, top)
            else:
                k.box(4.6, 2.6, 1.15, c, 1.5, top); k.box(3.75, 2.1, 1.05, c, 1.5, top + 1.15)
            if k.lod == 0:
                k.statue(3.55, "robe", c, 1.45, top + 2.2, tris=900)
                for q in (-1, 1):
                    k.statue(2.9, "seated", c + q * 1.05, 1.75, top + 1.75, yaw=q * 38, tris=620)
            else:
                k.box(*((1.3, 1.3) if far else (0.9, 0.9)), 3.2, c, 1.45, top + 2.2)
                if k.lod == 1:
                    k.box(2.6, 0.9, 1.7, c, 1.7, top + 2.2)
    with k.use("brick"):
        for p, q in (((b, 0), (b, 8.5)), ((a, 8.5), (a, 0))):
            with k.along(p, q) as L:
                lv.poly_face(k, sbox(0, FOOT if p[0] == b else LOW_EAVE, L, WEST_EAVE), 0)
    with k.use("yard"), k.along((b, 8.5), (a, 8.5)) as L:
        lv.poly_face(k, sbox(0, LOW_EAVE, L, top), 0)


# ---- low wing, side and what lies behind ------------------------------------------------------------------------------------------------------

def low_wing(k):
    """Corner of Nemet utca: brick over stone, a window of three lights with a parapet, a green door."""
    a, b, far = CORNER, LEFT, 71.55
    for (p, q), rows, arches in ((((-28.97, far), (a, 0)), tuple(np.arange(4.2, 70, 4.6).tolist()), tuple(np.arange(4.2, 70, 4.6).tolist())), (((a, 0), (b, 0)), (5.15,), (2.6,))):
        front = p == (a, 0)
        with k.along(p, q) as L:
            with k.use("stone"):
                doors = [Row((5.85,), 0.05, 1.3, 2.9, fill="door", frame=0.12, sill=0)] if front else []
                s.front(k, L, FOOT, 7.9, [Row(arches, SILL, 1.7, 3.3, kind="arch", frame=0, sill=0.14, glass="dark glass", bars=(2, 0, 2)), *doors], depth=0.3)
            with k.use("brick"):
                s.front(k, L, 7.9, LOW_EAVE, [Row(rows, 10.25, 2.6 if front else 2.2, 2.2, frame=0.22, sill=0.16, bars=(3, 0.36, 1))], depth=0.3)
            with k.use("trim"):
                s.band(k, L, 7.8, 8.05, 0.1)
                if k.lod == 0 and front:
                    s.slab(k, 3.6, 6.7, 9.55, 10.2, 0.25)
                    for x in (4.72, 5.58):
                        s.slab(k, x - 0.13, x + 0.13, 10.25, 12.45, 0.05, y=0.25)
    path = [(-28.97, far), (a, 0), (b, 0)]
    plinth(k, a, b - 2.1, []); plinth(k, b - 0.5, b, [])
    with k.use("coping"):
        s.mould(k, path, 0.5, 1.0, LOW_EAVE)
    low = LOW_EAVE + (1.0 if k.lod < 2 else 0.0)                                # from far away the parapet stands for the cornice too
    with k.along(path[0], path[1]) as L:
        parapet(k, 0, L, low, LOW_EAVE + 1.75, step=1.5)
    parapet(k, a, b, low, LOW_EAVE + 1.75)


def behind(k):
    """Wings round the two courts with plain windows; roofs as one sees them from the air."""
    west = top = 17.0
    rows = (1.4, 5.2, 9.0, 12.8)
    flats = ("flat", [((CORNER, 0), (LEFT, 0), (LEFT, 8.5), (-22.5, 8.5), (-22.9, 71.4), (-28.97, 71.55))], LOW_EAVE + 1.02), ("zinc", [((-22.5, 8.5), (RIGHT, 8.5), (-1.35, 13.6), (-1.35, 26.1), (-1.5, 38.0), (-1.7, 53.9), (-1.3, 71.1), (-22.9, 71.4))], west), ("flat", [((6.8, 9.2), (27.0, 9.2), (26.27, 24.45), (25.7, 66.5), (-1.3, 66.5), (-1.7, 53.9), (7.2, 53.9), (7.4, 38.2), (-1.5, 38.1), (-1.35, 26.1), (6.8, 26.1))], top)
    for mat, rings, z in flats:
        with k.use(mat):
            for r in rings:
                k.flat(list(r), z)
    plain = lambda p, q, z, n, z0=FOOT, mat="yard": city.plain(k, p, q, z, n, rows if n else (), 1.3, 2.0, z0=z0, mat=mat)
    plain((-22.9, 71.4), (-22.5, 8.5), west, 0, LOW_EAVE)
    for p, q, n in (((RIGHT, 8.5), (-1.35, 13.6), 2), ((-1.35, 13.6), (-1.35, 26.1), 5), ((-1.5, 38.1), (-1.7, 53.9), 6)):
        plain(p, q, west, n)
    for p, q, n in (((6.8, 26.1), (6.8, 9.2), 6), ((7.2, 53.9), (7.4, 38.2), 6), ((-1.35, 26.1), (6.8, 26.1), 3), ((7.4, 38.2), (-1.5, 38.1), 3), ((-1.7, 53.9), (7.2, 53.9), 3)):
        plain(p, q, top, n)
    plain((27.0, 9.2), (26.27, 24.45), top, 0); plain((26.27, 24.45), (25.7, 66.5), top, 9); plain((25.7, 66.5), (-1.3, 66.5), top, 6); plain((-1.3, 71.1), (-22.9, 71.4), west, 5); plain((-22.9, 71.4), (-28.97, 71.55), LOW_EAVE + 1.02, 0); plain((-22.5, 8.5), (LEFT, 8.5), west, 0, LOW_EAVE); plain((-1.3, 66.5), (-1.3, 71.1), west, 0)
    with k.use("flat"):
        for r in ([(RIGHT, 1.9), (BLOCK, 1.9), (BLOCK, 9.2), (6.8, 9.2), (6.8, 26.1), (-1.35, 26.1), (-1.35, 13.6), (RIGHT, 8.5)], [(-1.5, 38.1), (7.4, 38.1), (7.2, 53.9), (-1.7, 53.9)]):
            k.flat(r, 0.05)
    # sides and back of the high block
    with k.use("brick"), k.along((BLOCK, MAIN_DEEP), (BLOCK, 0)) as L:
        s.front(k, L, FOOT, EAVE, [Row((2.9,), z, 2.4, 2.1, frame=0.25, sill=0.1, bars=(3, 0.36, 1)) for z in (8.2, 12.1, 15.62, 19.36, 22.97)], depth=0.2)
    with k.along((BLOCK, MAIN_DEEP), (BLOCK, 0)) as L:
        with k.use("coping"):
            s.mould(k, [(0, 0), (L, 0)], 0.4, EAVE - 25.68, 25.68)
        parapet(k, 0, L - 0.4, EAVE, PARAPET)
    with k.use("brick"):
        with k.along((JOINT, 0), (JOINT, MAIN_DEEP)) as L:
            lv.poly_face(k, sbox(0, FOOT, L, EAVE), 0)
    city.plain(k, (JOINT, MAIN_DEEP), (BLOCK, MAIN_DEEP), EAVE, 6, (*rows, 18.9, 22.6), 1.3, 2.0, mat="brick")
    city.chimneys(k, [(8.5, 8.6), (22.5, 8.6), (-6, 20), (-6, 40), (20, 30), (20, 48)], top, 1.5, 0.8, 1.8)


def build(k):
    materials(k)
    high_block(k)
    high_roof(k)
    gate_wall(k)
    west_block(k)
    low_wing(k)
    behind(k)


if __name__ == "__main__":
    s.write("telephone_exchange", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r18224460"], info={"name": "Józsefvárosi telefonközpont", "name_en": "Józsefváros telephone exchange", "year": 1917})
