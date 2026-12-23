"""Rudas Bath at the foot of Gellert Hill: Turkish domed bath of 1571/72 in a low stone wing, yellow swimming hall of 1896 with five arched bays, white houses
left and right, glazed entrance, and the round roof pool of 2012/14 at the south end.

Outline and parts from the map (building w24256098 with its eight parts). Heights from photographs 03 (from across the river), 04 and 02, whose cameras were solved with the
corners of the map: cornice of the front 6.7, top of its balustrade 7.6, gables 8.3, eaves of the hall 12.2, ridge 16.3, white house left 7.3 and 10.9, white house right
4.8 and 10, entrance 4.5, low wing 0.9, dome top 4.8 (z = 0 is 105.5 m; by the laser data the street falls from 104.4 in the south to 102.8 in the north). Bays 4.55 m apart.
Guessed: the back towards Szent Gellert rakpart apart from photograph 13, depth of the side wings, size of the chimney.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.kit import export, rect, round_  # noqa: E402
from shared_5 import arched, balustrade, frame, inset_roof, rail, save_weight, sign, wall  # noqa: E402

E, N, FRONT, GROUND = 576.89, -991.11, 53.0, 105.5
FACE = -18.9                                            # line of all fronts at the river street
CORNICE, HALL, RIDGE = 6.7, 12.2, 16.3
BAYS = [-31.4 + 4.55 * i for i in range(5)]             # middles of the arched bays
POOL = (-73.5, -14.1)                                   # roof pool
DOME = (52.5, 1.5)                                      # Turkish dome


def street(x):
    """Height of the pavement along the front, from the terrain (laser)."""
    return float(np.interp(x, (-80, 0, 80), (-1.1, -2.0, -2.7)))


def materials(k):
    k.material("yellow", "#d9c088", vary=0.13)
    k.material("trim", "#dfcb9c", vary=0.12)
    k.material("rustic", "#d6bf8c", pattern="ashlar", size=(9.0, 0.42), line=0.05, color2="#94804f", vary=0.12)
    k.material("brick", "#b9a58c", pattern="brick", size=(0.25, 0.078), line=0.012, color2="#d8cdb6", vary=0.22)
    k.material("white", "#e6e3da", vary=0.08)
    k.material("plinth", "#b9b1a2", pattern="ashlar", size=(1.1, 0.55), line=0.012, color2="#877e6e", vary=0.16)
    k.material("stone", "#a99f88", pattern="ashlar", size=(0.62, 0.3), line=0.025, color2="#6d6451", vary=0.3, strength=1.3)         # old wall of the Turkish bath
    k.material("limestone", "#d5cdbd", pattern="ashlar", size=(1.2, 0.6), line=0.008, color2="#a89f8e", vary=0.1)
    k.material("modern", "#e4e6e4", pattern="ashlar", size=(1.5, 0.75), line=0.008, color2="#b4b8b6", vary=0.05)
    k.material("tiles", "#84452f", pattern="tiles", size=(0.24, 0.32), line=0.02, color2="#5c2d20", vary=0.22)
    k.material("sheet", "#7f8688", rough=0.55, metal=0.35, pattern="seams", size=(0.6, 4.0), line=0.02, color2="#62686a", vary=0.12)
    k.material("copper", "#6f9584", rough=0.7, metal=0.2, pattern="seams", size=(0.72, 1.6), line=0.025, color2="#4c6a5c", vary=0.28)
    k.material("deck", "#8f8a80", pattern="paving", size=(0.6, 0.6), line=0.01, color2="#706b62", vary=0.1)
    k.material("glass", "#4a4238", rough=0.2, kind="window", pattern="panes", size=(0.5, 0.75), line=0.05, color2="#7b6b52")
    k.material("whiteglass", "#4c5358", rough=0.2, kind="window", pattern="panes", size=(0.55, 0.8), line=0.05, color2="#8d9896")
    k.material("bigglass", "#3e5258", rough=0.08, kind="window", pattern="panes", size=(1.6, 1.5), line=0.05, color2="#38474b", lit=0.7)
    k.material("rail", "#9fc4c6", rough=0.06, kind="glass", vary=0.02)
    k.material("door", "#4b3c2c", rough=0.6, pattern="planks", size=(0.4, 4.0), line=0.02, color2="#2c231a", vary=0.1)
    k.material("rib", "#eceeec", rough=0.4, vary=0.03)
    k.material("water", "#3f8f9c", rough=0.05, kind="glass", vary=0.03)
    k.material("eyes", "#7a5a30", rough=0.15, kind="window", lit=0.8)                                                                  # glass eyes of the dome
    k.material("iron", "#2b2f31", rough=0.5, metal=0.4)
    k.material("lattice", "#4b5254", rough=0.5, metal=0.4, pattern="lattice", size=(0.9, 0.9), line=0.04)
    k.material("letters", "#262421", rough=0.5)
    k.material("lamp", "#ffe6b8", kind="light")


def window(k, x, z, w, h, hood=False, d=0.09):
    """Frame, sill and, on the yellow fronts, a small gable."""
    if k.lod == 2:
        return
    with k.use("trim" if hood else "white"):
        frame(k, rect(x, z, w, h), 0.18, d)
        k.box(w + 0.5, 0.2, 0.12, x, -0.1, z - 0.16, bottom=True)
        k.box(w + 0.6, 0.24, 0.14, x, -0.12, z + h + 0.3, bottom=True)
        if hood:
            with k.at(x, -0.16, z + h + 0.44):
                k.plate(Polygon([(-w / 2 - 0.35, 0), (w / 2 + 0.35, 0), (0, 0.42)]), 0.16)


def gable(k, w, h, d, out=0.22, t=0.3):
    """Low gable on the cornice, front at y = 0: triangle and a sloping moulding that stands out in front, closed on all sides."""
    k.face([(-w / 2, 0, 0), (w / 2, 0, 0), (0, 0, h)]); k.face([(w / 2, d, 0), (-w / 2, d, 0), (0, d, h)])
    e = w / 2 + out
    k.plate(Polygon([(-e, 0), (-w / 2, 0), (0, h), (w / 2, 0), (e, 0), (e, t), (0, h + t), (-e, t)]), out + d, y=-out)


def swimming_hall(k):
    """Middle block: five arched bays between columns, three gables, balustrade; the raised hall with a hipped roof behind."""
    x0, x1 = -35.3, -7.6
    foot = -3.4
    with k.at(0, FACE, 0):
        op = []
        for x in BAYS:
            op += [arched(x, 3.55, 2.3, 1.5)] + [rect(x + s * 0.62, 0.35, 1.02, 2.35) for s in (-1, 1)]
        for x in (x0 + 1.05, x1 - 1.35):
            op += [rect(x, 0.5, 0.95, 1.9), rect(x, 4.3, 0.8, 0.8)]
        with k.use("yellow"):
            wall(k, 1, 1, op, 0.42, outline=shapely.box(x0, foot, x1, CORNICE - 1.1), reveal="trim", frame="trim", bars=(1, 2))
        with k.use("trim"):
            for x in BAYS:
                with k.at(x, -0.1, 0):
                    k.arch(2.3, 1.5, 0.24, 0.22, 3.55, n=12)
                k.box(3.3, 0.3, 0.42, x, -0.12, 2.9, bottom=True)
                k.box(0.26, 0.24, 2.6, x, -0.02, 0.3)
                if k.lod < 2:
                    balustrade(k, [(x - 1.25, -0.3), (x + 1.25, -0.3)], 0.85, -0.55, step=0.32, post=9, w=0.24)
                k.box(3.0, 0.5, 0.45, x, -0.2, -1.0)
                for s in (-1, 1):
                    k.column(4.6, 0.24, x + s * 1.75, -0.24, 0.3, "corinthian", (8, 6, 4)[k.lod])
                    k.box(0.62, 0.6, 1.35, x + s * 1.75, -0.24, -1.05)
            for x in (x0 + 1.05, x1 - 1.35):
                k.box(1.4, 0.2, 0.14, x, -0.1, 0.32, bottom=True)
            for x in (x0 + 1.05, x1 - 1.35):
                window(k, x, 0.5, 0.95, 1.9, True)
        with k.use("rustic"):                                         # piers between the bays
            for i in range(6):
                x = BAYS[0] - 2.275 + 4.55 * i
                k.box(0.86, 0.34, CORNICE - 1.1 + 1.2, x, -0.17, -1.2)
            for x in (x0 + 0.25, x1 - 0.3):
                k.box(0.55, 0.16, CORNICE - 1.1 + 1.2, x, -0.08, -1.2)
        with k.use("trim"):
            for i in range(6):
                x = BAYS[0] - 2.275 + 4.55 * i
                if k.lod < 2:
                    k.box(1.0, 0.5, 0.75, x, -0.25, CORNICE - 1.85, bottom=True)
            prof = [(0, 0), (0.1, 0.05), (0.1, 0.4), (0.18, 0.46), (0.2, 0.66), (0.58, 0.74), (0.58, 0.94), (0.7, 1.12), (0, 1.2)]
            k.sweep(prof if k.lod == 0 else [prof[0], prof[4], prof[5], prof[7], prof[8]], [(x0, 0.3), (x0, 0), (x1, 0), (x1, 0.3)], z=CORNICE - 1.2)
            if k.lod == 0:
                for x in np.arange(x0 + 0.3, x1, 0.55):
                    k.box(0.2, 0.3, 0.17, float(x), -0.28, CORNICE - 0.66, bottom=True, top=False)
            for i in (0, 2, 4):                                       # gables over the first, third and fifth bay
                with k.at(BAYS[i], -0.62, CORNICE - 0.06):
                    gable(k, 4.9, 1.25, 0.95)
            for a, b in ((BAYS[0] + 2.6, BAYS[2] - 2.6), (BAYS[2] + 2.6, BAYS[4] - 2.6)):
                balustrade(k, [(a, 0.15), (b, 0.15)], 0.85, CORNICE, step=0.3, post=2.2, w=0.26)
            for x in (x0 + 0.4, x1 - 0.7):
                k.box(1.0, 0.5, 0.85, x, 0.2, CORNICE)
        with k.use("plinth"):
            k.box(x1 - x0 + 0.1, 0.18, 2.35, (x0 + x1) / 2, -0.09, foot)
    with k.use("sheet"):
        k.flat(shapely.box(x0, FACE, x1, -13.5), CORNICE)
        k.flat(Polygon([(-37.8, -0.1), (-37.4, -3.4), (-9.8, 0.4), (-10.9, 5.3)]), CORNICE)
        k.flat(Polygon([(-10.2, -13.6), (-8.6, -13.6), (-8.6, 0.6), (-11.8, 0.6)]), CORNICE)                    # gutter between the hall and the side wing
    # the hall
    hall = [(-35.5, -17.4), (-10.0, -14.0), (-11.6, 0.5), (-37.4, -3.0)]
    for i, (a, b) in enumerate(zip(hall, hall[1:] + hall[:1])):
        with k.along(a, b) as L:
            if i in (0, 2):
                n, g = 6, L / 6
                op = [arched(g * (j + 0.5) + d, 8.75, 0.78, 1.75) for j in range(n) for d in (-1.05, 0, 1.05)]
            else:
                op = [arched(L / 2 + d, 8.75, 0.9, 1.75) for d in (-3.2, 0, 3.2)]
            with k.use("yellow"):
                wall(k, L, 1, op if k.lod < 2 else [], 0.3, outline=shapely.box(0, CORNICE - 0.5, L, HALL - 0.6), reveal="trim")
            with k.use("trim"):
                k.box(L, 0.14, 0.24, L / 2, -0.07, 8.35, bottom=True)
                if i in (0, 2):
                    for j in range(n + 1):
                        k.box(0.62, 0.16, HALL - 8.9, min(max(g * j, 0.31), L - 0.31), -0.08, 8.5)
    with k.use("trim"):
        k.cornice(hall, 0.6, 0.75, z=HALL - 0.7, closed=True)
    with k.use("tiles"):
        k.hip_roof(hall, RIDGE - HALL - 0.05, HALL + 0.05, over=0.55)
    if k.lod < 2:
        with k.at(-23.6, -8.4, 0, yaw=7.6):
            for x in (-7, 0, 7):                                      # small dormers and finials
                with k.use("sheet"):
                    k.box(1.0, 1.6, 0.7, x, -5.3, HALL + 1.0)
            with k.use("sheet"):
                for x in (-5.6, 5.6):
                    k.lathe([(0.18, 0), (0.1, 0.5), (0.2, 0.75), (0.03, 1.5)], 6, x, 0, RIDGE - 0.1)
        rail(k, [(x0 + 0.3, FACE + 0.75, CORNICE + 0.85), (x1 - 0.3, FACE + 0.75, CORNICE + 0.85)], 1.1, lattice="lattice", post=2.6)      # railing of the roof walk


def side_wing(k):
    """Yellow wing with brick panels right of the hall, with a gate and niches, and the chimney."""
    x0, x1 = -7.6, 10.6
    foot = -4.2
    path = [(x0, FACE), (x1, FACE), (5.8, 8.7), (-10.9, 5.3), (x0, FACE)]
    with k.at(0, FACE, 0):
        gate = -7.6 + 9.4
        op = [rect(gate, -1.9, 2.0, 3.6, "door"), arched(gate, 3.0, 2.3, 1.6)]
        op += [rect(x, -0.2, 1.15, 2.5) for x in (-6.0, -2.2, 8.6)] + [arched(gate + s * 3.1, -0.1, 1.0, 2.6, "blind") for s in (-1, 1)]
        with k.use("brick"):
            wall(k, 1, 1, op, 0.35, outline=shapely.box(x0, foot, x1, CORNICE - 1.6), reveal="trim", frame="trim", bars=(1, 2))
        with k.use("yellow"):
            k.box(8.6, 0.16, 1.5, gate, -0.08, -3.0)
            for x in (gate - 4.35, gate - 1.75, gate + 1.75, gate + 4.35):
                k.pilaster(0.72, 0.26, CORNICE - 1.6 + 1.7, x, -1.7)
            k.box(x1 - x0, 0.12, 0.9, (x0 + x1) / 2, -0.06, CORNICE - 1.9)
        with k.use("rustic"):
            k.box(0.9, 0.2, CORNICE - 1.6 + 2.8, x1 - 0.45, -0.1, -2.8)
        for x in (-6.0, -2.2, 8.6):
            window(k, x, -0.2, 1.15, 2.5, True)
            if k.lod == 0:
                with k.use("trim"):
                    frame(k, rect(x, 4.0, 1.0, 0.75), 0.14, 0.07)
        with k.use("trim"):
            for s in (-1, 1):
                window(k, gate + s * 3.1, -0.1, 1.0, 2.6, True)
                if k.lod == 0:
                    k.plate(Polygon([(gate + s * 3.1 + 0.5 * math.cos(t), 4.3 + 0.5 * math.sin(t)) for t in np.linspace(0, 6.283, 15)[:-1]]), 0.12, y=-0.12)
            with k.at(gate, -0.12, 0):
                k.arch(2.3, 1.6, 0.26, 0.24, 3.0, n=8)
            k.box(2.9, 0.26, 0.24, gate, -0.12, 2.55, bottom=True)
            balustrade(k, [(gate - 4.3, 0.2), (gate + 4.3, 0.2)], 0.85, CORNICE, step=0.3, post=2.9, w=0.26)
        with k.use("plinth"):
            k.box(x1 - x0 + 0.05, 0.2, 2.6, (x0 + x1) / 2, -0.1, foot)
    with k.use("trim"):
        k.sweep([(0, 0), (0.12, 0.05), (0.12, 0.5), (0.22, 0.6), (0.24, 0.86), (0.7, 0.94), (0.7, 1.14), (0.82, 1.32), (0, 1.4)] if k.lod == 0 else [(0, 0), (0.2, 0.86), (0.8, 1.0), (0.8, 1.32), (0, 1.4)], [(x0, FACE), (x1, FACE), (5.8, 8.7)], z=CORNICE - 1.4)
    for a, b in ((path[1], path[2]), (path[2], path[3])):
        with k.along(a, b) as L, k.use("yellow"):
            n = max(1, round(L / 4.5))
            wall(k, L, 1, [rect(L * (i + 0.5) / n, 2.6, 1.15, 2.2) for i in range(n)], 0.3, outline=shapely.box(0, foot, L, CORNICE - 0.4), reveal="trim")
    roof = [(x0 - 0.4, FACE + 0.6), (x1 + 0.5, FACE + 0.1), (6.2, 9.2), (-11.0, 5.8)]
    with k.use("tiles"):
        k.hip_roof(roof, 2.6, CORNICE + 0.05)
    with k.use("white"):                                              # round chimney
        k.lathe([(0.95, 6.0), (0.85, 14.0), (1.05, 14.1), (1.05, 14.5), (0.9, 14.6), (0, 14.6)], (16, 10, 6)[k.lod], 1.0, -7.0)


def house(k, corners, eaves, ridge, n, rows, foot, name=None, door=None):
    """White two-storey house with plain windows and a hipped roof. rows = heights of the sills; n = windows of the four sides."""
    for i, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
        if not n[i]:
            continue
        with k.along(a, b) as L:
            g = L / n[i]
            xs = [g * (j + 0.5) for j in range(n[i])]
            op = [rect(x, z, 1.1, 1.85) for z in rows for x in xs if not (i == 0 and door is not None and z == rows[0] and abs(x - xs[door]) < 0.1)]
            if i == 0 and door is not None:
                op.append(rect(xs[door], rows[0] - 1.25, 1.5, 3.1, "door"))
            with k.use("white"):
                wall(k, L, 1, op, 0.24, glass="whiteglass", outline=shapely.box(0, foot, L, eaves - 0.3), reveal="white", frame="iron", bars=(1, 1))
            if i in (0, 2):
                for x in xs:
                    for z in rows:
                        window(k, x, z, 1.1, 1.85, False, 0.05)
            with k.use("white"):
                k.box(L, 0.1, 0.26, L / 2, -0.05, rows[1] - 0.95, bottom=True)
                for x in (0.4, L - 0.4):
                    k.box(0.8, 0.07, eaves - rows[0] + 1.0, x, -0.035, rows[0] - 1.3)
            with k.use("plinth"):
                k.box(L + 0.1, 0.12, rows[0] - 0.9 - foot, L / 2, -0.06, foot)
            if i == 0 and name:
                with k.use("letters"):
                    sign(k, name, 0.42, 0.06, L * 0.42, rows[1] - 0.72, -0.12)
                with k.use("sheet"):
                    k.box(5.0, 0.9, 0.08, xs[door], -0.45, rows[0] + 2.35, bottom=True)
    with k.use("white"):
        k.sweep([(0, 0), (0.15, 0.05), (0.3, 0.3), (0.42, 0.36), (0.42, 0.5), (0, 0.55)], corners, closed=True, z=eaves - 0.5)
    with k.use("tiles"):
        k.hip_roof(corners, ridge - eaves, eaves, over=0.5)


def entrance(k):
    """Glazed hall between the yellow wing and the right white house: stone frame with the name, glass front, glass roof behind."""
    x0, x1 = 10.6, 16.4
    top, foot = 2.35, -4.2
    s = street(13.5)
    with k.at(0, FACE - 0.05, 0):
        with k.use("limestone"):
            wall(k, 1, 1, [rect(13.5, s - 0.05, 4.6, 1.05 - s, "open")], 0.7, outline=shapely.box(x0, foot, x1, top), reveal="limestone")
            k.box(x1 - x0, 0.9, 0.2, 13.5, 0.4, top)
            frame(k, rect(13.5, s, 4.6, 1.0 - s), 0.22, 0.1, sill=False)
        with k.use("bigglass"):
            k.box(4.7, 0.06, 1.1 - s, 13.5, 0.72, s - 0.1)
        with k.use("letters"):
            sign(k, "RUDAS GYÓGYFÜRDŐ", 0.42, 0.06, 13.5, top - 0.95, -0.03)
        if k.lod < 2:
            with k.use("iron"):
                for x in (11.9, 12.75, 14.25, 15.1):
                    k.box(0.07, 0.12, 1.0 - s, x, 0.62, s)
                k.box(4.6, 0.12, 0.09, 13.5, 0.62, s + 2.2)
    with k.use("deck"):
        k.flat(shapely.box(11.2, FACE - 0.1, 15.8, FACE + 0.75), s + 0.02)
    with k.use("bigglass"):
        with k.along((x0, FACE + 1.4), (x1, FACE + 1.4)) as L:
            wall(k, L, 1.6, z=top)
    with k.use("rail"):
        k.flat(Polygon([(x0, FACE + 1.4), (x1, FACE + 1.4), (11.8, 9.7), (5.8, 8.7)]), top + 1.6)
    with k.use("white"):
        with k.along((11.8, 9.7), (5.8, 8.7)) as L:
            wall(k, L, 8.5, z=-1.0 - 2.5)


def bath(k):
    """Low stone wing with small windows, and the Turkish dome with glass eyes on an eight-sided drum."""
    path = [(34.2, FACE), (80.3, FACE), (80.4, -9.4), (64.9, -9.5), (61.5, 19.0), (28.1, 16.1)]
    top = 0.95
    for i, (a, b) in enumerate(zip(path[:-1], path[1:])):
        with k.along(a, b) as L:
            n = max(1, round(L / 3.15))
            foot = -5.6
            op = [rect(L * (j + 0.5) / n, -1.35, 0.85, 1.25) for j in range(n)] if i in (0, 1, 2) else []
            if i == 4:
                op = [round_(L * 0.3, -0.9, 0.6, "blind"), round_(L * 0.68, -0.9, 0.6, "blind")]
            with k.use("yellow" if i < 3 else "stone"):
                wall(k, L, 1, op, 0.28, glass="whiteglass", outline=shapely.box(0, foot, L, top - 0.2), reveal="trim" if i < 3 else "stone")
            if i < 3:
                with k.use("trim"):
                    for o in op if k.lod < 2 else ():
                        frame(k, o, 0.14, 0.06)
                with k.use("plinth"):
                    k.box(L + 0.1, 0.12, 1.2 + (0 if i else 0.4), L / 2, -0.06, street(60) - 0.7)
    with k.use("trim"):
        k.sweep([(0, 0), (0.3, 0.12), (0.34, 0.34), (0, 0.4)], path, z=top - 0.3)
    with k.use("copper"):
        area = Polygon(path)
        oct8 = [(DOME[0] + 6.9 * math.cos(t), DOME[1] + 6.9 * math.sin(t)) for t in np.radians(np.arange(22.5, 382, 45))]
        k.flat(area.difference(Polygon(oct8)), top + 0.1)
        inner = [(DOME[0] + 6.1 * math.cos(t), DOME[1] + 6.1 * math.sin(t)) for t in np.radians(np.arange(22.5, 382, 45))]
        for i in range(8):                                            # low sloping skirt and drum
            a, b, c, d = oct8[i], oct8[(i + 1) % 8], inner[(i + 1) % 8], inner[i]
            k.face([(*a, top + 0.1), (*b, top + 0.1), (*c, top + 0.65), (*d, top + 0.65)])
            k.face([(*d, top + 0.65), (*c, top + 0.65), (*c, top + 1.15), (*d, top + 1.15)])
        k.sweep([(0, 0), (0.28, 0.05), (0.28, 0.16), (-0.9, 0.42)], inner, closed=True, z=top + 1.1)
        k.dome(5.35, 2.75, *DOME, top + 1.45, n=(32, 16, 8)[k.lod], rows=(8, 5, 3)[k.lod])
    if k.lod < 2:                                                     # glass eyes in rings
        for r, m, off in ((5.0, 16, 0), (4.35, 16, 0.5), (3.4, 12, 0), (2.3, 8, 0.5), (1.1, 5, 0)):
            z = top + 1.45 + 2.75 * math.sqrt(max(0, 1 - (r / 5.35) ** 2))
            tilt = math.degrees(math.atan2(2.75 * r / 5.35, 5.35 * math.sqrt(max(1e-6, 1 - (r / 5.35) ** 2))))
            for i in range(m):
                t = 2 * math.pi * (i + off) / m
                with k.at(DOME[0] + r * math.cos(t), DOME[1] + r * math.sin(t), z, yaw=math.degrees(t) - 90), k.at(pitch=-tilt):
                    with k.use("iron"):
                        k.lathe([(0.22, -0.05), (0.2, 0.14), (0.15, 0.16)], 6 if k.lod == 0 else 4)
                    with k.use("eyes"):
                        k.lathe([(0.15, 0.15), (0.09, 0.2), (0, 0.22)], 6 if k.lod == 0 else 4)
        with k.use("copper"):                                         # small vents on the flat roof
            for t in range(0, 360, 24):
                x, y = DOME[0] + 9.6 * math.cos(math.radians(t)), DOME[1] + 9.6 * math.sin(math.radians(t))
                if area.buffer(-0.6).contains(shapely.Point(x, y)):
                    k.box(0.35, 0.35, 0.5, x, y, top + 0.1)


def roof_pool(k):
    """Modern south end: white perforated base, glass storeys with rounded corner, terrace with glass railing, round pool below eight arched ribs."""
    body = Polygon([(-57.0, FACE), (-74.9, FACE), (-76.8, -18.4), (-78.6, -17.0), (-80.1, -15.0), (-80.4, -12.8), (-79.6, -10.2), (-77.9, -8.4), (-75.8, -7.6), (-58.6, -4.1)][::-1])
    ring = [(float(x), float(y)) for x, y in shapely.geometry.polygon.orient(body).exterior.coords]
    lower, upper, deck = 3.1, 5.0, 7.4
    with k.use("modern"):
        for L in k.sides(ring[:-1]):
            wall(k, L, lower + 3.0, z=-3.0)
        k.prism(body, upper + 0.2, deck + 0.35, top=False, bottom=True)
        k.box(0.3, 14.0, 5.0, -57.2, -11.6, lower)
    with k.use("bigglass"):
        glass = body.buffer(-1.1, join_style="mitre")
        g = [(float(x), float(y)) for x, y in shapely.geometry.polygon.orient(glass).exterior.coords]
        for L in k.sides(g[:-1]):
            wall(k, L, upper + 0.2 - lower, z=lower)
        with k.along((-72.0, FACE - 0.03), (-59.5, FACE - 0.03)) as L:
            k.box(L, 0.05, 1.5, L / 2, 0, 0.9)
    with k.use("deck"):
        k.flat(body, lower); k.flat(body, deck)
    with k.use("rail"), k.nocollide():
        for a, b in zip(ring[:-1], ring[1:]):
            with k.along(a, b) as L:
                k.box(L, 0.03, 1.0, L / 2, 0.2, lower); k.box(L, 0.03, 0.95, L / 2, 0.15, deck + 0.35)
    x, y = POOL
    n = (32, 16, 8)[k.lod]
    with k.use("limestone"):
        k.lathe([(3.9, deck), (3.9, deck + 1.25), (3.55, deck + 1.25), (3.55, deck + 0.9)], n, x, y, crease=30)
    with k.use("water"):
        k.flat(Polygon([(x + 3.56 * math.cos(t), y + 3.56 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]]), deck + 1.05)
    with k.use("rib"):
        m = (9, 6, 4)[k.lod]
        for i in range(8):
            t = 2 * math.pi * i / 8
            pts = [(x + 4.3 * math.cos(a) * math.cos(t), y + 4.3 * math.cos(a) * math.sin(t), deck + 0.1 + 4.0 * math.sin(a)) for a in np.linspace(0, math.radians(78), m)]
            for p, q in zip(pts[:-1], pts[1:]):
                k.beam(p, q, 0.14, 0.3)
        k.lathe([(0.95, deck + 3.92), (1.05, deck + 4.05), (0.95, deck + 4.18), (0.8, deck + 4.05), (0.95, deck + 3.92)], (16, 10, 6)[k.lod], x, y)
    if k.lod == 0:
        with k.use("rib"), k.at(x + 3.9, y, 0, yaw=90):               # steps up to the pool
            k.stairs(1.2, 5, 0.22, 0.28, z=deck)
    k.lamp(x, y, deck + 1.4, 40)


def back_wall(k):
    """Back of the hall towards Szent Gellert rakpart: the arched bays repeat there (photograph 13)."""
    with k.along((-9.8, 5.5), (-37.8, -0.1)) as L:
        n = 6
        g = L / n
        op = [arched(g * (i + 0.5), 1.6, 2.2, 3.7) for i in range(n)]
        with k.use("yellow"):
            wall(k, L, 1, op, 0.4, outline=shapely.box(0, -1.5, L, CORNICE - 1.0), reveal="trim", frame="trim", bars=(1, 3))
        with k.use("trim"):
            for i, o in enumerate(op):
                frame(k, o, 0.24, 0.1)
            k.sweep([(0, 0), (0.12, 0.05), (0.2, 0.6), (0.62, 0.7), (0.7, 1.0), (0, 1.1)], [(0, 0), (L, 0)], z=CORNICE - 1.1)
        with k.use("rustic"):
            for i in range(n + 1):
                k.box(0.9, 0.3, CORNICE, min(max(g * i, 0.45), L - 0.45), -0.15, -0.8)
        if k.lod < 2:
            with k.use("trim"):
                for i in (0, 2, 4):
                    with k.at(g * (i + 0.5), -0.55, CORNICE - 0.06):
                        gable(k, 4.6, 1.2, 0.9, 0.2)


def build(k):
    materials(k)
    swimming_hall(k)
    back_wall(k)
    side_wing(k)
    house(k, [(-57.0, FACE), (-35.3, FACE), (-37.8, -0.1), (-58.4, -4.1)], 7.3, 10.9, (5, 0, 5, 4), (0.95, 4.75), -3.0, "RUDAS ÉTTEREM ÉS BÁR", 1)
    house(k, [(16.4, FACE), (34.2, FACE), (28.1, 16.1), (11.6, 12.1)], 4.8, 10.0, (5, 8, 4, 8), (-1.35, 2.2), -5.2)
    with k.use("limestone"), k.at(-50.5, FACE - 6 * 0.34, 0):         # steps to the restaurant (guessed: its door lies 1.1 m above the street)
        k.stairs(3.0, 6, 0.185, 0.34, z=-1.42)
    entrance(k)
    bath(k)
    roof_pool(k)
    for x in BAYS[::2]:
        k.flood(x, FACE - 5.5, street(x) + 0.4, 55, aim=(0, 1))
    k.flood(2, FACE - 6, street(2) + 0.4, 60, aim=(0, 1))
    k.lamp(13.5, FACE - 0.8, 1.0, 22)


# Open-air club in the corner behind the green terrace. The map calls it a building and the city would draw a box of 11 m there; photographs from the river show only trees above the terrace.
ROMKERT = "w704265987"

if __name__ == "__main__":
    outline = [(-74.9, -18.9), (80.3, -18.9), (80.4, -9.4), (64.9, -9.5), (61.5, 19.0), (28.1, 16.1), (11.6, 12.1), (11.8, 9.7), (-10.9, 5.3), (-58.1, -4.1), (-75.8, -7.6), (-77.9, -8.4), (-79.6, -10.2), (-80.4, -12.8), (-80.1, -15.0),
               (-78.6, -17.0), (-76.8, -18.4)]
    save_weight()
    export("rudas_bath", build, E, N, FRONT, GROUND, replaces=["r9096453", ROMKERT] + [f"w34505530{i}" for i in range(1, 9)], cut=[outline],
           pads=[([(-37.8, 0.1), (-9.8, 5.7), (-10.8, 10.6), (-38.8, 5.0)], 1.1), ([(-58.4, -3.9), (-37.8, 0.1), (-38.6, 4.0), (-59.2, 0.0)], 0.6)],                 # way along the back, below the arched windows
           info={"name": "Rudas gyógyfürdő", "name_en": "Rudas Baths", "year": "1572", "architect": "Sokollu Mustafa Pasha (builder)"})
