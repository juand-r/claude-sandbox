"""Citadella on Gellert Hill, 1851-1854, in its state of 2026: walls cut open in the east (great stairs from the Liberty Statue) and beside the west bastion,
a park on top, glass hall in the court of the bastion, roof walk with glass pavilion.

Outline, stairs with their numbers of steps, paths, retaining walls and the flagpole (36 m) are from the map. Heights of the wall tops and of the ground at their
foot, and the places of the windows, were measured in the air photograph citadella/02, whose camera was solved with 20 corners of the outline (remaining
errors 1 to 3 pixels, about 0.5 m). Shapes of windows, glass hall, pavilion and railings from photographs 03, 04, 05, 08, 12. Guessed: inside levels between
the stairs (the difference of a flight = steps x 0.165 m), size of the roof pavilion, the water basin, the inner fronts of the two blocks.

z = 0 is 219.9 m above the sea, the ground in front of the north wall. x points to the west, y to the south.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.kit import _earcut, export, rect  # noqa: E402
from shared_5 import arched, bent, block, calmer_light, floor, frame, pieces, rail, round_wall, segmental, wall  # noqa: E402

E, N, FRONT, GROUND = 469.76, -1209.21, 4.5, 219.9
FOOT = -2.5                                             # lower edge of all walls, below the ground
CX, CY, R = 83.5, 6.1, 29.6                             # circle of the west bastion
ROOF, TOP = 13.6, 14.9                                  # west bastion: roof, upper edge of the parapet
COURT = 3.0                                             # floor of the glass hall
GATE = 4.7                                              # level of the passage beside the bastion
STEP = 0.165

# corner points of the walls, counter-clockwise, with the height of the wall top
NORTH = [(-113.2, 11.4, 11.6), (-112.4, 7.4, 11.4), (-111.0, 3.5, 11.2), (-108.8, -0.1, 11.0), (-106.1, -3.2, 10.9), (-102.8, -5.7, 10.8), (-97.2, 2.7, 10.8), (-74.9, -11.3, 10.7), (-42.3, -17.3, 10.6),
         (-44.4, -30.4, 10.4), (-34.8, -36.4, 10.4), (-23.9, -33.0, 10.5), (-23.5, -19.8, 10.7), (14.7, -20.9, 10.7)]
SOUTH = [(-5.5, 21.2, 7.4), (-7.6, 34.0, 7.6), (-18.5, 36.5, 7.8), (-20.5, 36.23, 8.7), (-22.5, 35.96, 9.6), (-24.5, 35.7, 10.5), (-26.5, 35.43, 11.4), (-28.2, 35.2, 12.4), (-29.7, 35.0, 12.6), (-32.8, 21.4, 11.4),
         (-66.6, 30.1, 12.3), (-91.5, 26.7, 12.3), (-92.7, 36.5, 12.6), (-96.7, 35.7, 12.6), (-100.6, 34.2, 12.5), (-104.1, 32.0, 12.4), (-107.2, 29.2, 12.4), (-109.7, 25.9, 12.3)]
NBLOCK = Polygon([(52.0, -10.6), (52.3, -3.8), (50.1, -2.8), (38.6, -6.0), (36.0, -6.7), (27.3, -9.3), (14.9, -13.0), (14.7, -20.9), (16.7, -21.0), (29.8, -17.1), (33.6, -16.0), (38.4, -14.6)])
SBLOCK = Polygon([(22.3, 18.6), (21.2, 25.5), (26.2, 26.3), (52.7, 20.0), (52.7, 13.7), (49.9, 12.1), (38.3, 14.9)])
STAIR = [(-113.2, 11.4), (-109.7, 25.9), (-79.6, 12.7), (-80.8, 7.5)]          # great stairs: wide foot line, narrow top line
BASTION = Polygon([(57.8, -9.0), (62.0, -22.4), (86.5, -23.3), *[(CX + R * math.cos(t), CY + R * math.sin(t)) for t in np.radians(np.linspace(-80, 85, 20))], (82.9, 35.5), (60.8, 32.5), (57.7, 18.8)])
YARD = Polygon([(73.3, -6.0), (82.6, -6.3), (86.8, -5.9), (90.6, -4.1), (93.6, -1.0), (95.3, 2.8), (95.7, 7.0), (94.5, 11.1), (92.4, 14.2), (89.5, 16.5), (86.0, 17.8), (82.2, 18.0), (73.3, 17.1)])
HALL = shapely.box(57.2, -6.0, 73.3, 17.1)
SERVICE = Polygon([(114.1, -19.5), (105.8, -13.2), (106.9, -11.9), (108.5, -9.5), (110.5, -5.6), (111.9, -1.5), (112.6, 1.9), (113.2, 6.3), (113.0, 10.9), (112.1, 14.5), (110.5, 18.5), (108.5, 21.9), (105.6, 25.6),
                   (102.8, 28.4), (106.9, 32.0), (110.7, 35.3), (114.5, 31.1), (118.3, 26.1), (121.0, 19.7), (122.6, 14.3), (123.3, 7.9), (123.1, 2.1), (121.6, -5.1), (119.5, -10.7), (116.5, -16.2)])
FORT = Polygon([p[:2] for p in NORTH] + [(16.7, -21.0), (52.0, -10.6), *BASTION.exterior.coords[:-1], (52.7, 20.0), (26.2, 26.3), (21.2, 25.5)] + [p[:2] for p in SOUTH])
SUNK = Polygon([(21.0, 24.9), (-5.0, 20.7), (-4.2, 12.8), (8.0, 10.6), (21.6, 11.0)])                 # lower terrace with the cafe
LITTLE = Polygon([(-5.5, 21.2), (-7.6, 34.0), (-18.5, 36.5), (-29.7, 35.0), (-32.8, 21.4)])           # small south bastion
CORNER = Polygon([(-42.3, -17.3), (-44.4, -30.4), (-34.8, -36.4), (-23.9, -33.0), (-23.5, -19.8), (-24.2, -22.6), (-42.7, -20.4)])      # north bastion with view
PASSAGE = Polygon([(52.0, -10.6), (57.8, -9.0), (57.7, 18.8), (52.7, 20.0)])

# height of the park, bilinear between these lines
GX = (-125, -95, -80, -60, -47, -36, -22, 0, 20, 40, 53)
GY = (-22, -11, 0, 5, 11, 20, 30)
GZ = ((9.3, 9.3, 9.2, 8.5, 7.3, 7.2, 7.4, 8.0, 8.1, 8.1, 8.1), (9.4, 9.5, 9.4, 9.1, 8.5, 8.4, 8.5, 8.5, 8.3, 8.1, 8.1), (9.5, 9.6, 9.4, 9.6, 10.6, 11.2, 9.9, 8.8, 8.4, 8.2, 8.1), (9.5, 9.6, 9.3, 9.7, 10.8, 11.3, 9.9, 8.8, 8.4, 8.2, 8.1),
      (9.5, 9.6, 9.2, 9.4, 9.9, 10.2, 9.4, 8.8, 8.4, 8.2, 8.1), (9.7, 10.0, 9.9, 10.0, 9.9, 9.6, 9.0, 8.8, 8.4, 8.2, 8.1), (10.2, 11.0, 11.1, 11.1, 10.9, 10.4, 9.4, 8.8, 8.4, 8.2, 8.1))
PATHS = [([(52, 5.2), (38.5, 4.9), (18.5, 1.3), (13.0, 7.2), (-7.1, 11.4), (-20.4, 14.2), (-35.4, 16.4), (-59.5, 16.6), (-68.1, 11.7), (-77.5, 11.0), (-80.2, 10.1)], 5.4),
         ([(18.5, 1.3), (13.8, -5.1), (-5.1, -8.8), (-26.7, -12.1), (-38.1, -11.1), (-67.2, -2.7), (-70.8, 4.0), (-78.8, 8.0), (-80.2, 10.1)], 4.6), ([(-67.2, -2.7), (-81.9, 4.0), (-98.4, 6.4), (-94.6, 3.2), (-74.3, -9.4), (-38.8, -16.1)], 3.0),
         ([(-26.7, -12.1), (-27.1, -24)], 3.0), ([(-38.1, -11.1), (-39.5, -23)], 3.0), ([(-31.8, 18.9), (-66.6, 27.6), (-92.4, 24.0), (-96.0, 21.0), (-76.9, 15.9), (-77.5, 11.0)], 3.0)]
PLAZA = Polygon([(14.9, -13.0), (27.3, -9.3), (38.6, -6.0), (50.1, -2.8), (52.3, -3.8), (52.7, 13.7), (49.9, 12.1), (38.3, 14.9), (22.3, 18.6), (21.6, 11.0), (12.0, 6.5), (13.0, -5.0)])


def materials(k):
    k.material("rubble", "#b3a88f", pattern="ashlar", size=(0.78, 0.36), line=0.02, color2="#8a7f69", vary=0.24, strength=1.2)      # weathered limestone blocks of the fortress
    k.material("frame", "#a2977f", pattern="rustic", size=(0.62, 0.42), line=0.04, color2="#6e6553", vary=0.24)                    # rough blocks round the windows
    k.material("coping", "#c4bba8", pattern="ashlar", size=(1.5, 1.4), line=0.014, color2="#99907d", vary=0.12)
    k.material("concrete", "#dcdad3", pattern="ashlar", size=(2.4, 3.2), line=0.008, color2="#b9b6ae", vary=0.05)                  # smooth new parts
    k.material("steps", "#cbc3b3", pattern="ashlar", size=(1.4, 9.0), line=0.01, color2="#a39b8a", vary=0.08)
    k.material("slabs", "#c9bbab", pattern="paving", size=(0.95, 0.55), line=0.014, color2="#9d9181", vary=0.12)
    k.material("gravel", "#b5a48c", vary=0.16)
    k.material("lawn", "#5b6b38", vary=0.3)
    k.material("earth", "#7d6246", vary=0.3)                                                                                       # young planting on the roofs
    k.material("glass", "#2b343a", rough=0.12, kind="window", pattern="panes", size=(0.65, 0.95), color2="#d9d6ce", line=0.07, lit=0.35)
    k.material("tall", "#3c5a63", rough=0.06, kind="window", pattern="panes", size=(2.72, 5.0), color2="#15191b", line=0.16, lit=0.9)            # glass hall and pavilion
    k.material("skylight", "#4c86a8", rough=0.05, kind="glass", vary=0.03)
    k.material("steel", "#1e2325", rough=0.45, metal=0.5)
    k.material("iron", "#25292a", rough=0.5, metal=0.5)
    k.material("lattice", "#25292a", rough=0.5, metal=0.5, pattern="lattice", size=(0.12, 3.0), line=0.05)
    k.material("dark", "#191714")
    k.material("door", "#4a3b2c", pattern="planks", size=(0.2, 4.0), line=0.012, vary=0.12)
    k.material("water", "#27424a", rough=0.05, kind="glass", vary=0.02)
    k.material("red", "#c02f36")
    k.material("white", "#efeeea")
    k.material("green", "#3a7347")
    k.material("lamp", "#fff1d6", kind="light")


def level(x, y):
    """Height of the park."""
    x, y = float(np.clip(x, GX[0], GX[-1])), float(np.clip(y, GY[0], GY[-1]))
    rows = [np.interp(x, GX, r) for r in GZ]
    return float(np.interp(y, GY, rows))


def ground(k, area, cell):
    """The park surface inside `area`, cut into cells so that it follows the height of the park; all areas share the same grid."""
    x0, y0, x1, y1 = area.bounds
    for x in np.arange(math.floor(x0 / cell) * cell, x1, cell):
        for y in np.arange(math.floor(y0 / cell) * cell, y1, cell):
            for p in pieces(area.intersection(shapely.box(x, y, x + cell, y + cell))):
                v, f = _earcut(p)
                k.mesh(np.column_stack([v, [level(*q) for q in v]]), f, uv=v)


def holes(k, L, z0, z1, n):
    """Small dark holes of the scaffolding and the bullets of 1945 and 1956 in a wall of length L."""
    if k.lod:
        return
    with k.use("dark"), k.nocollide():
        for _ in range(n):
            x, z, s = k.rng.uniform(0.4, L - 0.4), k.rng.uniform(z0, z1), k.rng.choice([0.1, 0.14, 0.22, 0.26])
            k.face([(x, -0.012, z), (x + s, -0.012, z), (x + s, -0.012, z + s * 0.9), (x, -0.012, z + s * 0.9)])


def window(k, w):
    """Deep window with a frame of rough blocks."""
    if k.lod < 2:
        with k.use("frame"):
            frame(k, w, 0.42, 0.09)


def rampart(k, line, thick=1.3, slits=None, low=()):
    """Fortress wall along points (x, y, height of the top) with coping. slits: distance of the narrow gun slits. The inner face goes down to the park, or to
    z = 6.5 on the stretches whose number is in `low` (small bastions, whose floors lie lower)."""
    ring = LineString([p[:2] for p in line])
    back = ring.offset_curve(thick, join_style="mitre")
    b = np.array(back.coords)
    for i, (p, q) in enumerate(zip(line[:-1], line[1:])):
        with k.along(p[:2], q[:2]) as L:
            shape = Polygon([(0, FOOT), (L, FOOT), (L, q[2]), (0, p[2])])
            o = []
            if slits and k.lod < 2:
                n = max(0, int((L - 0.8) / slits))
                o = [rect(L * (j + 0.5) / n, 3.05, 0.34, 1.05, "blind") for j in range(n)]
            with k.use("rubble"):
                wall(k, L, 1, o if k.lod == 0 else [], outline=shape, depth=0.5, uv_offset=i * 7.31)
            if o:
                y = 0.49 if k.lod == 0 else -0.02                     # from afar a dark patch on the wall is enough
                with k.use("dark"):
                    for w, _ in o:
                        x0, z0, x1, z1 = w.bounds
                        k.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)])
            holes(k, L, 4.5, min(p[2], q[2]) - 0.7, int(L * 0.55))
    if len(b) != len(line):
        raise ValueError(f"offset line has {len(b)} points instead of {len(line)}")
    for i, (p, q) in enumerate(zip(line[:-1], line[1:])):
        a, c = b[i], b[i + 1]
        foot = 6.5 if i in low else min(level(*a), level(*c)) - 0.6
        with k.use("rubble"):
            k.face([(*c, foot), (*a, foot), (*a, p[2]), (*c, q[2])])
        d = np.subtract(q[:2], p[:2]) / np.hypot(*np.subtract(q[:2], p[:2])); n = np.array([d[1], -d[0]]) * 0.14
        pa, qa, ia, ic = np.array(p[:2]) + n, np.array(q[:2]) + n, a - n, c - n
        with k.use("coping"):                                         # slab that stands out a little on both sides
            k.face([(*pa, p[2] + 0.2), (*qa, q[2] + 0.2), (*ic, q[2] + 0.2), (*ia, p[2] + 0.2)])
            if k.lod < 2:
                k.face([(*pa, p[2]), (*qa, q[2]), (*qa, q[2] + 0.2), (*pa, p[2] + 0.2)]); k.face([(*ic, q[2]), (*ia, p[2]), (*ia, p[2] + 0.2), (*ic, q[2] + 0.2)])
                k.face([(*qa, q[2]), (*pa, p[2]), (*p[:2], p[2]), (*q[:2], q[2])])


def cut_end(k, a, b, top):
    """Smooth new concrete end where the old wall was cut open."""
    with k.use("concrete"), k.along(a, b) as L:
        k.box(L, 1.0, top + 0.25 - FOOT, L / 2, 0.45, FOOT)


# ---- west bastion ---------------------------------------------------------------------------------------------------------------------
def bastion(k):
    """Horseshoe with two rows of deep windows, sloping foot, parapet and corner block."""
    pair = lambda x: [rect(x, 4.65, 1.25, 1.9), segmental(x, 9.15, 1.35, 1.25, 0.25)]
    a0, a1 = -83.0, 92.0
    arc = math.radians(a1 - a0) * R
    mid = [math.radians(90 - 15.9 * i - a0) * R for i in range(11)]
    folds = [c for c in sorted([m + s * 1.4 for m in mid for s in (-1, 1)] + [m + 4.1 for m in mid]) if 0.5 < c < arc - 0.5]
    folds = folds if k.lod < 2 else folds[::3]
    o = [w for m in mid for w in pair(m)]
    with k.use("rubble"):
        round_wall(k, R, CX, CY, a0, [0, *folds, arc], FOOT, TOP, o, depth=0.75)
    line = [(c, 0) for c in (0, *folds, arc)]                         # with a point at every fold, so that no long face has to be cut
    with bent(k, R, CX, CY, a0, cuts=folds):
        for w in o:
            window(k, w)
        holes(k, arc, 4.4, TOP - 0.8, 190)
        with k.use("rubble"):
            k.sweep([(0.75, FOOT), (0.42, 3.75), (0.0, 4.05)], line, caps=False)
        with k.use("coping"):
            k.sweep([(0.0, TOP), (0.2, TOP), (0.2, TOP + 0.22), (-1.1, TOP + 0.22), (-1.1, TOP - 0.3)], line, caps=False)
    end = [(CX + R * math.cos(math.radians(a)), CY + R * math.sin(math.radians(a))) for a in (a0, a1)]
    flats = [(end[1], (60.8, 32.5), [end[1][0] - 75.5, end[1][0] - 69.0]), ((62.0, -22.4), end[0], [7.0, 13.6, 20.2])]
    for p, q, xs in flats:
        with k.along(p, q) as L:
            o = [w for x in xs for w in pair(x)]
            with k.use("rubble"):
                wall(k, L, TOP - FOOT, o, z=FOOT, depth=0.75)
                k.sweep([(0.75, FOOT), (0.42, 3.75), (0.0, 4.05)], [(0, 0), (L, 0)])
            for w in o:
                window(k, w)
            holes(k, L, 4.4, TOP - 0.8, 60)
            with k.use("coping"):
                k.sweep([(0.0, TOP), (0.2, TOP), (0.2, TOP + 0.22), (-1.1, TOP + 0.22), (-1.1, TOP - 0.3)], [(0, 0), (L, 0)])
    with k.use("coping"):                                             # raised corner blocks
        for x, y, a in ((60.8, 32.5, 8), (62.0, -22.4, -2)):
            with k.at(x, y, 0, yaw=a):
                s = -1 if y > 0 else 1
                k.box(1.9, 1.3, 0.95, 1.0, s * 0.65, TOP)
    # east front: old wall left and right, new white frame with the glass hall between them
    for p, q in (((60.8, 32.5), (57.7, 18.8)), ((57.8, -9.0), (62.0, -22.4))):
        with k.along(p, q) as L:
            o = [w for x in (3.6, 9.6) for w in pair(x)]
            with k.use("rubble"):
                wall(k, L, TOP - FOOT, o, z=FOOT, depth=0.75)
            for w in o:
                window(k, w)
            holes(k, L, 5.0, TOP - 0.8, 40)
            with k.use("coping"):
                k.sweep([(0.0, TOP), (0.2, TOP), (0.2, TOP + 0.22), (-1.1, TOP + 0.22), (-1.1, TOP - 0.3)], [(0, 0), (L, 0)])


def hall(k):
    """Glass hall in the middle of the bastion, open court behind it with its round end."""
    x0, x1, y0, y1 = 57.75, 73.2, -5.1, 16.2
    with k.use("concrete"):
        for y in (y0 - 0.45, y1 + 0.45):                              # white side walls that rise above the glass roof
            k.box(x1 - x0 + 2.4, 0.9, 15.4 - FOOT, (x0 + x1) / 2, y, FOOT)
        for a, b in (((57.7, 18.8), (57.75, 16.6)), ((57.75, -5.5), (57.8, -9.0))):
            with k.along(a, b) as L:
                wall(k, L, 15.4 - FOOT, z=FOOT)
        k.box(0.5, y1 - y0, 0.55, x0 + 0.35, (y0 + y1) / 2, 12.55)
    with k.along((x0 + 0.3, y1), (x0 + 0.3, y0)) as L, k.use("tall"):         # east front above the passage
        wall(k, L, 12.6 - GATE, z=GATE)
    with k.along((x1, y0), (x1, y1)) as L:
        with k.use("tall"):
            wall(k, L, 12.9 - COURT, z=COURT)
        if k.lod < 2:
            with k.use("steel"):
                for i in range(9):
                    k.box(0.12, 0.3, 12.9 - COURT, L * i / 8, -0.1, COURT)
                for z in (7.6, 12.8):
                    k.box(L, 0.22, 0.2, L / 2, -0.08, z)
    with k.use("skylight"):
        k.face([(x0 + 0.1, y0, 13.35), (x1 + 0.3, y0, 12.95), (x1 + 0.3, y1, 12.95), (x0 + 0.1, y1, 13.35)])
    if k.lod < 2:
        with k.use("steel"):
            for i in range(1, 8):
                y = y0 + (y1 - y0) * i / 8
                k.beam((x0 + 0.1, y, 13.38), (x1 + 0.3, y, 12.98), 0.09, 0.08)
            for i in range(4):
                t = i / 3
                k.beam((x0 + 0.1 + t * 15.65, y0, 13.38 - 0.4 * t), (x0 + 0.1 + t * 15.65, y1, 13.38 - 0.4 * t), 0.09, 0.08)
    ring = list(YARD.exterior.coords)[:-1]
    ring = ring[::-1] if YARD.exterior.is_ccw else ring               # seen from inside the court
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if a[0] < 73.4 and b[0] < 73.4:
            continue
        with k.along(a, b) as L:
            o = [f(L / 2, z, 1.0, 1.6) for z, f in ((4.2, rect), (8.6, segmental))] if L > 3.0 else []
            with k.use("rubble"):
                wall(k, L, ROOF - COURT + 0.95, o, z=COURT, depth=0.4)
            for w in o:
                window(k, w)
            with k.use("coping"):
                k.sweep([(0.12, ROOF + 0.95), (0.12, ROOF + 1.13), (-0.5, ROOF + 1.13), (-0.5, ROOF - 0.1)], [(0, 0), (L, 0)])
    with k.use("slabs"):
        k.flat(YARD, COURT)
    with k.use("water"):
        k.flat(YARD.buffer(-3.4), COURT + 0.06)
    for y in (0, 11):
        k.lamp(70, y, 9.0, 60)


def roof(k):
    """Planted roof with the curved walk, dark railings, white benches and the glass pavilion."""
    whole = BASTION.buffer(-1.05).difference(YARD.buffer(0.5)).difference(HALL)
    t = np.radians(np.linspace(-88, 88, (23, 13, 7)[k.lod]))
    way = [(66.0, -14.8), (74.0, -15.2)] + [(CX + 20.8 * math.cos(q), CY + 20.8 * math.sin(q)) for q in t] + [(74.0, 26.4), (64.5, 25.0)]
    walk = LineString(way).buffer(2.3, cap_style="flat", join_style="mitre").intersection(whole)
    with k.use("slabs"):
        floor(k, walk, ROOF + 0.12)
    with k.use("earth"):
        floor(k, whole.difference(walk), ROOF + 0.08)
    if k.lod < 2:
        for o in (2.2, -2.2):
            c = LineString(way[2:-2]).offset_curve(o, join_style="mitre").intersection(whole)
            for part in shapely.get_parts(c):
                rail(k, [(x, y, ROOF + 0.12) for x, y in part.coords], 1.1, solid="steel")
        with k.use("concrete"):                                       # long curved benches along the middle of the walk
            for s, e in ((-52, -18), (12, 44), (58, 80)):
                q = np.radians(np.linspace(s, e, (9, 5)[k.lod]))
                b = Polygon([(CX + 20.0 * math.cos(u), CY + 20.0 * math.sin(u)) for u in q] + [(CX + 20.75 * math.cos(u), CY + 20.75 * math.sin(u)) for u in q[::-1]])
                k.prism(b, ROOF + 0.12, ROOF + 0.6)
    for x0, y0, x1, y1, z0, z1 in ((63.6, -19.8, 77.4, -12.9, ROOF, 17.0), (66.8, -18.6, 71.6, -14.0, 17.0, 19.0)):          # pavilion with lift tower
        p = shapely.box(x0, y0, x1, y1)
        for L in k.sides(p):
            with k.use("tall"):
                wall(k, L, z1 - z0, z=z0)
            if k.lod < 2:
                with k.use("steel"):
                    for z in (z0 + 0.02, z1 - 0.24):
                        k.box(L + 0.1, 0.14, 0.24, L / 2, -0.02, z)
                    for i in range(max(1, round(L / 2.3))):
                        k.box(0.1, 0.12, z1 - z0, L * i / max(1, round(L / 2.3)), -0.02, z0)
        with k.use("skylight"):
            k.flat(p, z1)
    k.lamp(70.5, -16.4, 16.4, 30)


# ---- blocks beside the bastion ----------------------------------------------------------------------------------------------------------
def blocks(k):
    """North block with the old gate and south block with the cafe: fortress wall outside, plain stone front with doors to the park."""
    for shape, top, outside in ((NBLOCK, 11.6, -1), (SBLOCK, 13.4, 1)):
        for L in k.sides(shape):
            a, d = k.M[:2, 3], k.M[:2, 0]
            n = np.array([d[1], -d[0]])                               # direction in which the side looks
            out = n[1] * outside > 0.55
            m = a + d * L / 2
            if out:
                o = [w for i in range(int(L // 6.3)) for w in [segmental(L - 3.6 - 6.3 * i, 7.65, 1.3, 1.15, 0.25)]] if outside > 0 else [segmental(L * (i + 0.5) / max(1, int(L // 5)), 6.6, 1.2, 1.15, 0.25) for i in range(int(L // 5))]
                gate = outside < 0 and 27 < m[0] < 38.4
                if gate:
                    o = [arched(L / 2, 2.0, 3.6, 5.2, "door")] if 29.8 < m[0] < 33.6 else []
                with k.use("rubble"):
                    wall(k, L, top - FOOT, o, z=FOOT, depth=0.7, door="door")
                for w in o:
                    window(k, w)
                holes(k, L, 4.2, top - 0.8, int(L))
            else:
                base = GATE if abs(n[0]) > 0.6 and m[0] > 50 else level(*(m + n * 0.5)) - 0.3
                z = level(*(m + n * 0.5))
                o = [arched(L * (i + 0.5) / max(1, int(L // 4.2)), z + 0.02, 1.7, 2.7, "window" if i % 2 else "door") for i in range(int(L // 4.2))]
                with k.use("rubble"):
                    wall(k, L, top - base, o, z=base, depth=0.45, door="tall", glass="tall")
                if k.lod < 2:
                    with k.use("concrete"):
                        for w in o:
                            frame(k, w, 0.16, 0.06, sill=False)
            with k.use("coping"):
                k.sweep([(0.0, top), (0.16, top), (0.16, top + 0.2), (-0.95, top + 0.2), (-0.95, top - 0.75)], [(-0.1, 0), (L + 0.1, 0)])
        with k.use("earth"):
            floor(k, shape.buffer(-0.9), top - 0.7)


# ---- inside ------------------------------------------------------------------------------------------------------------------------------
def great_stairs(k):
    """52 steps that narrow from 15 m at the cut wall to 5 m at the park, between white walls."""
    a, b, c, d = (np.array(p) for p in STAIR)                         # foot line a-b, top line d-c
    n = 52
    z0, z1 = 0.6, 0.6 + n * STEP
    if k.lod == 2:
        with k.use("steps"):
            k.face([(*b, z0), (*a, z0), (*d, z1), (*c, z1)])
    else:
        with k.use("steps"):
            for i in range(n):
                p, q, r, s = a + (d - a) * i / n, b + (c - b) * i / n, b + (c - b) * (i + 1) / n, a + (d - a) * (i + 1) / n
                z = z0 + i * STEP
                k.face([(*q, z), (*p, z), (*p, z + STEP), (*q, z + STEP)]); k.face([(*q, z + STEP), (*p, z + STEP), (*s, z + STEP), (*r, z + STEP)])
    with k.use("concrete"):
        for p, q, s in ((a, d, 1), (c, b, 1)):
            with k.along(p, q) as L:
                k.box(L + 0.3, 0.42, 10.35 - z0 + 1.6, L / 2, -0.21, z0 - 1.6)
    return z1


def flights(k):
    """The other stairs of the map: from the passage up to the park and down to both roads, to the two outer bastions."""
    with k.use("steps"):
        with k.at(53.4, 5.2, 0, yaw=90):                              # 22 steps to the park (climb towards -x)
            k.stairs(9.0, 22, (level(38.5, 4.9) - GATE) / 22, 0.36, z=GATE)
        with k.at(56.6, 33.6, 0, yaw=180 + 5):                        # 11 steps down to the south road
            k.stairs(5.0, 11, STEP, 0.36, z=GATE - 11 * STEP)
        with k.at(56.9, -24.0, 0, yaw=8):                       # 24 steps down to the north road
            k.stairs(5.4, 24, STEP, 0.36, z=GATE - 24 * STEP)
        with k.at(-27.0, -20.6, 0, yaw=180):                          # 14 and 16 steps to the view bastion
            k.stairs(2.6, 13, (9.4 - level(-27, -20.4)) / 13, 0.3, z=level(-27, -20.4))
        with k.at(-39.7, -20.0, 0, yaw=180):
            k.stairs(2.6, 13, (9.4 - level(-39.5, -20)) / 13, 0.3, z=level(-39.5, -20))
        with k.at(-29.2, 25.7, 0, yaw=163.6):                         # 16 steps from the small bastion up to the walk on the wall; they climb to the north
            k.stairs(2.2, 16, (level(-31, 20) - 6.8) / 16, 0.36, z=6.8)


def park(k):
    """Lawns with the hill of the flag, paths, lower terrace, the floors of the small bastions, water basin and benches."""
    cell = (4.0, 9.0, 24.0)[k.lod]
    paths = shapely.union_all([LineString(p).buffer(w / 2, join_style="round", quad_segs=(4, 2, 1)[k.lod]) for p, w in PATHS] + [PLAZA])
    inside = FORT.buffer(-1.2, join_style="mitre").difference(shapely.union_all([BASTION.buffer(0.1), NBLOCK, SBLOCK, PASSAGE, SUNK, LITTLE.buffer(0.05), CORNER, Polygon(STAIR).buffer(0.05)]))
    basin = Polygon([(23.5, -5.5), (36.5, -1.8), (35.4, 2.0), (22.4, -1.7)])
    lawn = inside.difference(paths)
    with k.use("slabs"):
        ground(k, inside.intersection(paths).difference(basin).difference(shapely.box(45.4, 0.6, 54, 9.8)), cell)
    with k.use("lawn"):
        ground(k, lawn, cell)
    zb = level(29, -2)
    with k.use("concrete"):
        rim = basin.difference(basin.buffer(-0.5, join_style="mitre"))
        block(k, rim, zb - 0.5, zb + 0.45)
    with k.use("water"):
        k.flat(basin.buffer(-0.5, join_style="mitre"), zb + 0.28)
    # lower terrace: seat steps down from the path, stone floor
    z = 6.5
    with k.use("slabs"):
        k.flat(SUNK, z)
    edge = [(21.6, 11.0), (8.0, 10.6), (-4.2, 12.8)]
    with k.use("concrete"):
        for i in range(5):
            strip = LineString(edge).buffer(0.85 * (5 - i), cap_style="flat", join_style="mitre").intersection(SUNK)
            block(k, strip, z, z + 0.45 * (i + 1) if i < 4 else level(8, 10.6))
    with k.use("rubble"):
        for p, q in (((-4.2, 12.8), (-5.0, 20.7)), ((21.0, 24.9), (21.6, 11.0))):
            with k.along(q, p) as L:
                wall(k, L, 9.4 - z, z=z)
    with k.use("coping"):
        block(k, LineString([(-4.35, 12.6), (-5.2, 20.9)]).buffer(0.3, cap_style="flat"), 8.6, 9.6)
    # floors of the two small bastions; a ramp leads down into the south one
    ramp = Polygon([(-11.5, 21.0), (-6.4, 21.0), (-6.4, 25.5), (-11.5, 25.5)])
    with k.use("slabs"):
        floor(k, Polygon([(-6.6, 22.4), (-8.6, 33.0), (-18.5, 35.2), (-28.6, 33.9), (-31.4, 21.6), (-31.9, 20.0), (-6.4, 20.0)]).difference(ramp), 6.8)
    with k.use("concrete"):
        r0 = level(-9, 14)
        k.face([(-11.5, 14.0, r0), (-6.4, 14.0, r0), (-6.4, 25.5, 6.8), (-11.5, 25.5, 6.8)][::1])
    with k.use("rubble"):
        for x0, x1 in ((-32.4, -11.5), (-6.4, -5.2)):
            for i in range((8, 4, 2)[k.lod]):
                n = (8, 4, 2)[k.lod]
                xa, xb = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
                k.face([(xb, 20.0, 6.8), (xa, 20.0, 6.8), (xa, 20.0, level(xa, 20) + 0.05), (xb, 20.0, level(xb, 20) + 0.05)])
    with k.use("slabs"):
        floor(k, CORNER.buffer(-1.2, join_style="mitre").intersection(shapely.box(-50, -40, -20, -23.6)), 9.4)
    with k.use("rubble"):
        k.face([(-22.0, -23.6, 7.0), (-43.8, -23.6, 7.0), (-43.8, -23.6, 9.4), (-22.0, -23.6, 9.4)])
    if k.lod < 2:                                                     # railings at the edges inside, benches
        rail(k, [(-29.6, 20.0, level(-29.6, 20) + 0.05), (-22, 20.0, level(-22, 20) + 0.05), (-11.6, 20.0, level(-11.6, 20) + 0.05)], 1.05, solid="steel")
        rail(k, [(-28.6, -23.7, 9.4), (-38.1, -23.7, 9.4)], 1.05, solid="steel")
        with k.use("concrete"):
            for x, y, a in ((2.0, 13.6, -12), (-14.0, 10.0, -10), (-28.0, 12.0, -6), (-48.0, 13.4, 0), (-48.5, -11.9, 14), (-10.0, -12.8, 10), (8.0, -9.5, 12), (44.0, 9.6, 0)):
                with k.at(x, y, level(x, y), yaw=a):
                    k.box(5.0, 0.62, 0.48, 0, 0, -0.03)


def passage(k):
    """Way between the blocks and the bastion, 4.7 m high above the zero level, open to both roads."""
    with k.use("slabs"):
        k.flat(PASSAGE, GATE)
    with k.use("concrete"):
        for x, y0, y1 in ((52.35, -10.4, 0.6), (52.9, 9.8, 19.8)):
            k.box(0.35, y1 - y0, level(50, 5) + 0.95 - GATE, x - 0.1, (y0 + y1) / 2, GATE)


def flag(k):
    """Flagpole of 36 m with the national flag."""
    x, y = -35.2, 2.9
    z = level(x, y)
    with k.use("white"):
        k.lathe([(0.26, z - 0.3), (0.2, z + 18), (0.11, z + 36)], (10, 6, 4)[k.lod], x, y)
        k.sphere(0.2, x, y, z + 36.1, 8)
    with k.use("concrete"):
        k.lathe([(2.4, z - 0.5), (2.4, z + 0.42), (1.9, z + 0.42), (1.9, z + 0.1), (0.3, z + 0.1)], (24, 14, 6)[k.lod], x, y)
    n = (14, 7, 3)[k.lod]
    with k.nocollide():
        for i, m in enumerate(("red", "white", "green")):
            top, h = z + 35.2 - i * 1.65, 1.65
            u = np.linspace(0, 1, n + 1)
            px, py = x + 0.15 + 9.4 * u, y + 0.75 * u ** 0.7 * np.sin(1.1 + 7.5 * u)
            sag = -1.1 * u ** 1.6 + 0.16 * np.sin(9 * u)
            with k.use(m):
                for j in range(n):
                    q = [(px[j], py[j], top - h + sag[j]), (px[j + 1], py[j + 1], top - h + sag[j + 1]), (px[j + 1], py[j + 1], top + sag[j + 1]), (px[j], py[j], top + sag[j])]
                    k.face(q); k.face(q[::-1])


def service(k):
    """Low building of 2025 around the west side: a stone terrace, half in the ground."""
    with k.use("rubble"):
        k.prism(SERVICE, FOOT, 3.75, top=False)
    with k.use("slabs"):
        k.flat(SERVICE, 3.75)
    edge = shapely.LineString([p for p in SERVICE.exterior.coords[15:25]])
    with k.use("coping"):
        block(k, edge.buffer(0.3, cap_style="flat", join_style="mitre"), 3.6, 4.2)


def build(k):
    materials(k)
    rampart(k, NORTH, slits=3.1, low=range(7, 13))
    rampart(k, SOUTH, slits=6.3, low=range(0, 9))
    cut_end(k, (-113.2, 12.4), (-111.6, 11.0), 11.6)
    cut_end(k, (-108.4, 26.8), (-110.2, 24.9), 12.3)
    with k.along((21.2, 25.5), (-5.5, 21.2)) as L:                    # low outer wall of the terrace with the cafe
        with k.use("rubble"):
            wall(k, L, 7.4 - FOOT, z=FOOT)
        holes(k, L, 3.6, 6.8, 18)
        with k.use("coping"):
            k.sweep([(0.0, 7.4), (0.16, 7.4), (0.16, 7.62), (-0.9, 7.62), (-0.9, 6.4)], [(0, 0), (L, 0)])
    bastion(k)
    hall(k)
    roof(k)
    blocks(k)
    great_stairs(k)
    flights(k)
    park(k)
    passage(k)
    flag(k)
    service(k)
    for x, y in ((-60, 33.5), (-95, 41), (-10, 40), (36, 29), (70, 40), (92, 40), (116, 24), (118, -6), (96, -29), (72, -29), (30, -26), (-4, -27), (-34, -42), (-60, -22), (-90, -10)):
        a = np.array([np.clip(x, -90, 84) - x, 4 - y], float)
        k.flood(x, y, 2.5, 70, aim=tuple(a / np.hypot(*a)))


def strip(p, q, w, o=0.0):
    """Ground along the outside of a wall from p to q (counter-clockwise), w metres wide."""
    d = np.subtract(q, p) / np.hypot(*np.subtract(q, p)); n = np.array([d[1], -d[0]])
    return [tuple(np.array(a) + n * b) for a, b in ((p, o), (p, o + w), (q, o + w), (q, o))]


if __name__ == "__main__":
    walls = [(strip(SOUTH[9][:2], SOUTH[10][:2], 6), 2.6), (strip(SOUTH[10][:2], SOUTH[11][:2], 7), 2.0), (strip(SOUTH[0][:2], SOUTH[1][:2], 6), 3.3), (strip(SOUTH[1][:2], SOUTH[2][:2], 4), 2.9), (strip(SOUTH[2][:2], SOUTH[8][:2], 4), 2.7),
             (strip((26.2, 26.3), (-5.5, 21.2), 7), 3.4), (strip((52.7, 20.0), (26.2, 26.3), 7), 3.3), (strip((82.9, 35.5), (60.8, 32.5), 4), 2.2), (strip((-97.2, 2.7), (-74.9, -11.3), 5), 2.6), (strip((-74.9, -11.3), (-42.3, -17.3), 5), 3.0),
             (strip((-23.5, -19.8), (14.7, -20.9), 5), 3.8), ([(-95 + 20 * math.cos(t), 15.5 + 21.5 * math.sin(t)) for t in np.radians(np.arange(110, 236, 12))] + [(-95 + 27 * math.cos(t), 15.5 + 28 * math.sin(t)) for t in np.radians(np.arange(230, 106, -12))], 0.5)]
    calmer_light()
    export("citadella", build, E, N, FRONT, GROUND, replaces=["mseb9219a4-49d6-4de5-82f1-b084bf229c4f", "r20421437", "w345057628", "w828709363", "w1497471344"],
           cut=[list(FORT.buffer(-0.4).exterior.coords)], pads=walls, info={"name": "Citadella", "name_en": "Citadella", "year": "1851-1854, 2026", "architect": "Emmanuel Zitta, Ferenc Kasselik"})
