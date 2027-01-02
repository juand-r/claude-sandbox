"""Mai Mano house, Nagymezo utca 20 (Rezso Nay, 1894): narrow house of a photographer with coloured tiles, a glass bay and a daylight studio.

Origin: middle of the map piece; -y looks to Nagymezo utca (north-east); z = 0 is the terrain, the pavement is level.
Measured in one photograph of 2016 with a fitted camera; the width of the map (14.0 m) gives the scale. Errors mostly 1 to 4 pixels of 960, three points 8 to 12 (the front is not quite symmetrical, the model is).
The ground floor was seen in two other photographs (2016 and 2017), its heights are good to about 0.3 m.
Guessed: everything behind the front house (courtyard with a low glass roof, back house of 15 m). The painted walls of the third floor are plain mottled plaster: the paintings are not copied.

    python landmarks/mai_mano_house.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from kit import rect
from kit.kit import _parts, preview
import shared_g7 as g7
import shared_group8 as s8
import shared_known_quarter as q
import shared_known_quarter_detail as d

E, N, FRONT = 1477.7, 623.5, 47.2
AX, Y, HW = -0.08, -12.9, 6.98                 # axis, plane and half width of the front
BACK = 1.6                                     # the third floor stands this far behind the front
SIDE = 4.95                                    # axes of the side bays
SHOP = 4.3                                     # axes of the two shop arches
HT = 5.65                                      # half width of the third floor, which is narrower than the house
S1, S2, TERRACE, FRIEZE, EAVE = 5.5, 11.15, 15.3, 18.15, 19.12              # strings over the ground floor and the first floor, terraces, frieze and edge of the upper cornice


def materials(k):
    k.material("stone", "#937666", pattern="ashlar", size=(0.95, 0.42), color2="#4a3b33", vary=0.15, line=0.045, rough=0.72)
    k.material("trim", "#877464", vary=0.1, rough=0.72)
    k.material("plinth", "#77726c", vary=0.12, rough=0.72)
    k.material("tiles", "#bfa877", pattern="diamond", size=(0.36, 0.36), color2="#cbb78a", color3="#8d7848", vary=0.1, rough=0.45)
    k.material("green", "#25403a", rough=0.2, pattern="ashlar", size=(0.56, 0.3), color2="#5c6f66", vary=0.38, line=0.014)
    k.material("yellow", "#9a7030", rough=0.3, vary=0.14)
    k.material("cream", "#c69f74", rough=0.35, vary=0.1)
    k.material("red", "#8b4436", rough=0.3, vary=0.3)
    k.material("blue", "#3f6183", rough=0.35, vary=0.15)
    k.material("iron", "#3f5e54", rough=0.5, vary=0.08)
    k.material("lace", "#3f5e54", rough=0.5, pattern="diamond", size=(0.16, 0.16), color2="#4d6c62", color3="#2c443c")
    k.material("bay", "#8f9da3", rough=0.06, kind="window", lit=0.7, color2="#3f5e54", inside="plain", **d.NO_BARS)
    d.glass(k, "glass", "#2b3538", "#2d4a40", size=(0.7, 1.3), line=0.1, lit=0.4)
    d.glass(k, "shop", "#20272a", "#5a2018", size=(0.87, 2.6), line=0.1, lit=0.85)
    k.material("doorglass", "#23292a", rough=0.15, kind="window", lit=0.6, inside="hall", **d.NO_BARS)
    k.material("gate", "#373c3c", rough=0.5, metal=0.2, vary=0.05)
    k.material("wood", "#5f2a1e", rough=0.5, vary=0.08)
    k.material("panel", "#a9b3a2", rough=0.6, vary=0.06)
    k.material("paint", "#2f4f44", rough=0.45, vary=0.04)
    k.material("blind", "#a68558", rough=0.6, pattern="ashlar", size=(6.0, 0.06), color2="#5e4a30", vary=0.06, line=0.014)
    k.material("fresco", "#a9957c", rough=0.72, vary=0.25)
    k.material("fresco_red", "#96695a", rough=0.72, vary=0.25)
    k.material("fresco_blue", "#788289", rough=0.72, vary=0.25)
    k.material("fresco_pale", "#b5a58c", rough=0.72, vary=0.25)
    k.material("skin", "#b08c70", rough=0.72, vary=0.15)
    k.material("sheet", "#7b8994", rough=0.45, metal=0.3, pattern="seams", size=(0.55, 2.5), vary=0.05, line=0.02)
    k.material("studio", "#8fa6b0", rough=0.1, kind="window", pattern="panes", size=(0.75, 0.6), color2="#c9d0d0", line=0.06, lit=0.6, inside="plain")
    k.material("statue", "#3c3834", rough=0.45, metal=0.35, vary=0.08)
    k.material("awning", "#d8c9ae", rough=0.8, vary=0.04)
    k.material("awning2", "#a06a3c", rough=0.8, vary=0.04)
    k.material("yard", "#a89c88", vary=0.08)
    k.material("roof", "#7d5a49", pattern="tiles", size=(0.3, 0.35), color2="#6b4b3c", vary=0.1)
    k.material("globe", "#ffe2b0", kind="light", lit=0.5)


def arch(cx, foot, crown, half, n):
    return Polygon(q.arch_line(cx, foot, crown - half, half, n))


def low_arch(cx, foot, spring, crown, half, n):
    """Opening with a flat curved head."""
    return Polygon(q.arch_line(cx, foot, spring, half, n, crown - spring))


def ring(k, outer, inner, d, y=0):
    s8.relief(k, outer.difference(inner), d, y) if k.lod == 0 else g7.plane(k, outer.difference(inner), -d - y)


STRIPS = ((1.34, 1.6), (2.53, 2.71), (5.98, 6.16), (6.68, 6.94))        # upright bands of olive and gold ceramic on each side of the door: they frame the tiles


def ground(k):
    """Ground floor of green glazed tiles: portal with two columns, a shop arch on each side, frames and garlands of glazed ceramic."""
    n = 14 if k.lod == 0 else 5
    door = arch(0, -1.6, 4.38, 0.88, n)
    shops = [low_arch(s * SHOP, -1.6, 3.75, 4.62, 1.3, n) for s in (-1, 1)]
    frames = [low_arch(s * SHOP, 0.9, 3.75, 4.94, 1.56, n) for s in (-1, 1)]
    portal = arch(0, -1.5, 4.74, 1.24, n).union(s8.box_poly(-1.4, -1.5, 1.4, 3.5))
    low = s8.box_poly(-HW, -1.5, HW, 0.95)
    covered = [s8.box_poly(s * a if s > 0 else -b, 0.95, b if s > 0 else -a, 5.16) for s in (-1, 1) for a, b in STRIPS] + [low, s8.box_poly(-HW, 5.1, HW, 5.55)]
    q.pieced_wall(k, s8.box_poly(-HW, -1.5, HW, 6.15), [(portal, [(door, "open")])] + [(f.union(s8.box_poly(s * SHOP - 1.56, -1.5, s * SHOP + 1.56, 1.0)), [(p, "open")]) for s, f, p in zip((-1, 1), frames, shops)], covered, "green", 0.55, reveal="cream")
    with k.at(0, 0.55):
        with k.use("doorglass"):
            g7.plane(k, arch(0, 0.05, 4.38, 0.88, n), 0.0, aux=0.21)
        with k.use(d.pane(k, "shop")):
            for s in (-1, 1):
                g7.plane(k, low_arch(s * SHOP, 0.05, 3.75, 4.62, 1.3, n), 0.0, aux=0.34 + 0.2 * s)
    if k.lod == 0:
        gate_of_iron(k, n)
        for s in (-1, 1):                                              # shop fronts of dark red wood; left with pale panels beside the door
            c = s * SHOP
            o = low_arch(c, 0.05, 3.75, 4.62, 1.3, n)
            fields = [s8.box_poly(c + a, 0.3, c + b, 2.75).buffer(-0.01) for a, b in ((-1.18, -0.5), (-0.38, 0.38), (0.5, 1.18))] + [o.buffer(-0.1).intersection(s8.box_poly(c + a, 2.95, c + b, 4.7)) for a, b in ((-1.25, -0.42), (-0.34, 0.34), (0.42, 1.25))]
            d.lattice(k, o, shapely.union_all(fields), 0.55, 0.1, "wood")
            if s < 0:
                with k.use("panel"):
                    for a, b in ((-1.18, -0.5), (0.5, 1.18)):
                        s8.block(k, c + a, c + b, 0.3, 2.75, 0.03, y=0.55)
                with k.use("paint"):
                    for a in (-0.84, 0.84):
                        d.vine(k, [(c + a + 0.1 * math.sin(4 * t), 0.6 + 1.9 * t) for t in np.linspace(0, 1, 9)], 0.05, 0.01, y=0.515)
                        for i in range(5):
                            d.boss(k, c + a + (0.16 if i % 2 else -0.16), 0.8 + 0.38 * i, 0.09, 0.13, 0.01, y=0.515, n=5)
        with k.nocollide():                                            # striped awning over the right shop, globes at its ends
            for i in range(16):
                x0, x1 = SHOP - 1.62 + 3.24 * i / 16, SHOP - 1.62 + 3.24 * (i + 1) / 16
                with k.use("awning2" if i % 2 else "awning"):
                    for a, b in (((-0.1, 3.02), (-1.45, 2.42)), ((-1.45, 2.42), (-1.45, 2.2))):
                        f = [(x0, b[0], b[1]), (x1, b[0], b[1]), (x1, a[0], a[1]), (x0, a[0], a[1])]
                        k.face(f); k.face([(x, y + 0.01, z - 0.01) for x, y, z in f][::-1])
            with k.use("globe"):
                for x in (SHOP - 1.72, SHOP + 1.72):
                    k.sphere(0.12, x, -0.32, 3.1, n=7)
            with k.use("gate"):
                for x in (SHOP - 1.72, SHOP + 1.72):
                    k.tube([(x, -0.1, 3.3), (x, -0.32, 3.32), (x, -0.32, 3.2)], 0.015, 4, caps=False)
                for x in (SHOP - 1.6, SHOP + 1.6):
                    k.tube([(x, -0.06, 2.45), (x, -1.43, 2.4)], 0.015, 4, caps=False)
    with k.use("trim"):                                                # steps
        for x, w in ((-SHOP, 1.3), (0, 0.88), (SHOP, 1.3)):
            k.flat([(x - w, 0.0), (x + w, 0.0), (x + w, 0.55), (x - w, 0.55)], 0.06)
            k.face([(x - w, 0.0, -1.5), (x + w, 0.0, -1.5), (x + w, 0.0, 0.06), (x - w, 0.0, 0.06)])
    with k.use("plinth"), q.keep(k):                                   # foot of grey stone with cut diamonds
        for a, b in ((-HW, -SHOP - 1.3), (-SHOP + 1.3, -1.42), (1.42, SHOP - 1.3), (SHOP + 1.3, HW)):
            s8.block(k, a, b, -1.5, 0.86, 0.12)
            s8.block(k, a, b, 0.84, 0.97, 0.18)
            if k.lod == 0:
                x0, x1, z0, z1 = a + 0.12, b - 0.12, 0.14, 0.74
                m = ((x0 + x1) / 2, -0.24, (z0 + z1) / 2)
                c = [(x0, -0.121, z0), (x1, -0.121, z0), (x1, -0.121, z1), (x0, -0.121, z1)]
                for i in range(4):
                    k.face([c[i], c[(i + 1) % 4], m])
    with k.use("cream"):
        if k.lod == 0:
            q.moulding(k, q.arc(0, 3.5, 0.88, 0.88, 0, 180, 14), [(0.0, 0.0), (-0.02, 0.12), (-0.12, 0.14), (-0.16, 0.2), (-0.26, 0.2), (-0.29, 0.14), (-0.36, 0.1), (-0.36, 0.0)])
        else:
            ring(k, arch(0, 3.4, 4.74, 1.24, n), arch(0, 0, 4.38, 0.88, n), 0.12)
        for s in (-1, 1):
            x = s * 1.1
            k.lathe([(0.21, 0.9), (0.225, 0.97), (0.2, 1.04), (0.165, 1.08), (0.15, 2.76), (0.19, 2.8), (0.19, 2.86), (0.15, 2.9), (0.16, 3.1), (0.24, 3.28)] if k.lod == 0 else [(0.17, 0.85), (0.17, 3.2)], 12 if k.lod == 0 else 4, x, -0.16)
            k.box(0.5, 0.44, 0.1, x, -0.14, 3.28, bottom=True); k.box(0.56, 0.5, 0.12, x, -0.14, 3.38, bottom=True)
        with q.keep(k):
            k.box(2 * HW, 0.3, 0.36, 0, -0.1, S1 - 0.34, bottom=True)
            if k.lod == 0:
                k.box(2 * HW, 0.12, 0.1, 0, -0.3, S1 - 0.08, bottom=True)
    with k.use("plinth"), q.keep(k):
        for s in (-1, 1):
            k.box(0.46, 0.44, 0.2, s * 1.1, -0.15, 0.0)
            k.lathe([(0.24, 0.2), (0.25, 0.27), (0.2, 0.33), (0.19, 0.8), (0.2, 0.9)], 10 if k.lod == 0 else 4, s * 1.1, -0.16, crease=50)
            if k.lod == 0:                                             # the foot of the column is a twisted drum
                for a in np.radians(np.arange(150, 391, 30)):
                    k.tube([(s * 1.1 + 0.19 * math.cos(a + t), -0.16 + 0.19 * math.sin(a + t), 0.34 + 0.5 * t / 0.9) for t in (0, 0.45, 0.9)], 0.03, 3, caps=False)
    with k.use("yellow"):                                              # frames of glazed ceramic
        for s, f, p in zip((-1, 1), frames, shops):
            c = s * SHOP
            if k.lod == 0:
                line = q.arch_line(c, 0.97, 3.75, 1.3, n, 0.87)
                q.moulding(k, line, [(0.0, 0.0), (-0.02, 0.1), (-0.1, 0.14), (-0.2, 0.2), (-0.26, 0.12), (-0.26, 0.0)])
                d.beads(k, d.offset(line, -0.11), 0.21, 0.065, 0.06, y=-0.12, n=4)
            else:
                ring(k, f, p, 0.12)
            bands = [s8.box_poly(*((a, 1.0, b, 5.14) if s > 0 else (-b, 1.0, -a, 5.14))) for a, b in STRIPS]
            bars = [s8.box_poly(*((a, z, b, z + 0.16) if s > 0 else (-b, z, -a, z + 0.16))) for a, b in ((STRIPS[0][0], STRIPS[1][1]), (STRIPS[2][0], STRIPS[3][1])) for z in (0.98, 4.98)]
            for g in _parts(shapely.union_all(bands + bars)):
                s8.relief(k, g, 0.1) if k.lod == 0 else g7.plane(k, g, -0.1)
                if k.lod == 0:
                    for r in _parts(g.buffer(-0.05, join_style="mitre")):
                        d.beads(k, list(r.exterior.coords)[:-1], 0.27, 0.065, 0.06, y=-0.1, n=4, closed=True)
            if k.lod == 0:                                             # leaves in the spandrels of the shop arches and in the narrow fields beside them
                for t in (-1, 1):
                    d.vine(k, [(c + t * (x - c), z) for x, z in d.spiral(c + 1.3, 4.86, 0.2, 0.04, 200, -230, 10)][::t], 0.1, 0.1)
                    d.vine(k, [(c + t * x, z) for x, z in ((0.3, 5.0), (0.62, 5.06), (0.95, 4.98), (1.1, 4.84))][::t], 0.12, 0.1, taper=0.5)
                    d.acanthus(k, c + t * 0.74, 4.84, 0.3, 0.26, 0.14)
                d.mask(k, c, 4.86, 0.44, 0.6, 0.28, y=-0.08)
                for a, b in ((1.66, 2.48), (6.2, 6.64)):
                    x = s * (a + b) / 2
                    for z in (4.72, 1.3):
                        for t in (-1, 1):
                            d.vine(k, [(x + t * u, z + v) for u, v in ((0.02, -0.2), (0.1, -0.02), (0.18, 0.1), (min(0.34, (b - a) / 2 - 0.05), 0.12))][::t], 0.09, 0.07, taper=0.4)
                        d.boss(k, x, z + 0.02, 0.1, 0.14, 0.09, n=7)
        if k.lod == 0:                                                 # head over the door, garlands with ribbons
            d.shell(k, 0, 4.78, 0.42, 0.14, y=-0.1, n=9, a0=-10, a1=190)
            d.mask(k, 0, 4.78, 0.42, 0.66, 0.3, y=-0.12)
            d.acanthus(k, 0, 4.36, 0.34, 0.26, 0.1, y=-0.16)
            for s in (-1, 1):
                d.fruit(k, s * 0.26, s * 1.16, 5.02, 0.16, 0.1, n=10, hang=0.0)
                d.fruit(k, s * 1.18, s * 1.2, 5.02, 0.0, 0.1, n=7, z1=4.1)
                d.vine(k, [(s * x, z) for x, z in ((0.3, 5.02), (0.45, 5.08), (0.6, 5.0), (0.75, 5.08), (0.95, 5.05))][::s], 0.05, 0.05)
    k.lamp(0, -0.5, 4.0, 5)
    k.lamp(SHOP, -0.8, 2.3, 5)


def gate_of_iron(k, n):
    """Two leaves of wrought iron before dark glass, a fan over them."""
    with k.at(0, 0.55):
        leaves = [s8.box_poly(a, 0.1, b, 3.24) for a, b in ((-0.82, -0.04), (0.04, 0.82))]
        glass = [g.buffer(-0.09, join_style="mitre").intersection(s8.box_poly(-1, 0.86, 1, 3.3)) for g in leaves]
        head = arch(0, 3.5, 4.38, 0.88, n).buffer(-0.1).intersection(s8.box_poly(-1, 3.52, 1, 5))
        d.lattice(k, arch(0, 0.05, 4.38, 0.88, n), shapely.union_all(glass + [head]), 0.0, 0.08, "gate")
        with k.use("gate"), k.at(0, -0.03):
            s8.block(k, -0.86, 0.86, 3.28, 3.42, 0.12)
            for s in (-1, 1):
                m = s * 0.43
                for t in (-0.16, -0.05, 0.05, 0.16):
                    d.vine(k, [(m + t, 1.0), (m + t, 2.85 - abs(t))], 0.02, 0.02)
                for t in (-1, 1):
                    d.vine(k, [(m + t * (0.27 + 0.025 * math.sin(i * 1.57)), 0.92 + 2.1 * i / 16) for i in range(17)][::t], 0.02, 0.02)
                    d.vine(k, [(m + t * x, z) for x, z in d.spiral(0.14, 2.98, 0.12, 0.03, 180, -200, 8)][::t], 0.03, 0.03)
                    d.vine(k, [(m + t * x, z) for x, z in d.spiral(0.14, 0.46, 0.16, 0.03, 230, -240, 10)][::t], 0.035, 0.04, y=-0.05)
                    d.vine(k, [(m + t * x, z) for x, z in d.spiral(0.12, 0.72, 0.08, 0.02, 90, 420, 7)][::t], 0.025, 0.03, y=-0.05)
            for a in np.linspace(15, 165, 7):
                r = 0.42 - 0.0016 * abs(a - 90)
                e = (r * math.cos(math.radians(a)), 3.56 + r * math.sin(math.radians(a)))
                d.vine(k, [(0, 3.56), (0.5 * e[0], 3.56 + 0.62 * (e[1] - 3.56)), e], 0.035, 0.03)
                d.boss(k, *e, 0.045, 0.045, 0.04, n=5)
            for s in (-1, 1):
                d.vine(k, [(s * x, z) for x, z in d.spiral(0.55, 3.66, 0.12, 0.03, 200, -200, 8)][::s], 0.03, 0.03)
            d.vine(k, q.arc(0, 3.5, 0.68, 0.68, 4, 176, 12), 0.03, 0.03)


def first(k):
    """First floor of grooved reddish stone with three windows between carved strips, wooden blinds half down, balcony in the middle."""
    places = [(-SIDE + 0.03, 7.43, 1.38, 2.62), (0, 6.62, 1.64, 3.43), (SIDE - 0.03, 7.43, 1.38, 2.62)]
    ops = [rect(*p) for p in places]
    with k.use("green"), q.keep(k):
        k.face([(-HW, -0.04, 10.42), (HW, -0.04, 10.42), (HW, -0.04, 10.86), (-HW, -0.04, 10.86)])
    with k.use("trim"), q.keep(k):
        s8.block(k, -HW, HW, 6.15, 6.5, 0.2)
        s8.block(k, -HW, HW, 10.86, S2, 0.24)
        if k.lod == 0:
            s8.block(k, -HW, HW, 6.34, 6.46, 0.28)
    with k.use("stone"):
        k.wall(1, 1, ops, 0.3, outline=s8.box_poly(-HW, 6.15, HW, S2), glass=d.pane(k, "glass"), reveal="trim")
    for (x, z, w, h), o, down in zip(places, ops, (0.28, 0.42, 0.2)):
        d.casement(k, o, 0.3, "paint", rails=[(h * 0.68, 0.1)], w=0.09, bar=0.07)
        if k.lod < 2:                                                  # blind of wooden slats
            with k.use("blind"):
                y = 0.19
                k.face([(x - w / 2, y, z + h * (1 - down)), (x + w / 2, y, z + h * (1 - down)), (x + w / 2, y, z + h), (x - w / 2, y, z + h)])
    with k.use("trim"):
        for c, h in ((-SIDE, 0.7), (0, 0.83), (SIDE, 0.7)):
            for s in (-1, 1):
                x = c + s * (h + 0.22)
                s8.block(k, x - 0.19, x + 0.19, 6.7, 10.12, 0.16)
                if k.lod == 0:                                         # carved strip: head, leaves, hanging fruit
                    s8.block(k, x - 0.24, x + 0.24, 9.9, 10.12, 0.26)
                    d.mask(k, x, 9.56, 0.3, 0.46, 0.2, y=-0.15)
                    d.fruit(k, x, x, 9.28, 0.0, 0.12, y=-0.14, n=7, z1=7.7)
                    d.acanthus(k, x, 7.3, 0.3, 0.44, 0.12, y=-0.15)
                    s8.block(k, x - 0.23, x + 0.23, 6.7, 6.9, 0.22)
            s8.block(k, c - h - 0.5, c + h + 0.5, 10.12, 10.42, 0.28)
            if k.lod == 0:
                d.beads(k, [(c - h - 0.45, 10.2), (c + h + 0.45, 10.2)], 0.17, 0.055, 0.05, y=-0.28, n=4)
        for s in (-1, 1):
            c = s * SIDE
            s8.block(k, c - 0.76, c + 0.76, 7.3, 7.43, 0.2)
            s8.block(k, c - 0.76, c + 0.76, 6.62, 6.78, 0.18)
            if k.lod == 0:
                for i in range(7):
                    k.lathe([(0.055, 6.78), (0.1, 6.95), (0.045, 7.18), (0.08, 7.3)], 4, c - 0.57 + 0.19 * i, -0.06, a0=45, a1=405)
        # balcony
        with q.keep(k):
            k.box(6.2, 1.15, 0.24, 0, -0.57, 6.4, bottom=True)
            if k.lod:
                k.box(5.3, 0.14, 0.78, 0, -1.04, 6.64)
            else:
                k.box(6.34, 1.25, 0.1, 0, -0.6, 6.54, bottom=True)
                k.box(5.3, 0.24, 0.12, 0, -1.02, 6.64)
                k.box(5.3, 0.3, 0.13, 0, -1.02, 7.31, bottom=True)
                for i in range(22):
                    k.lathe([(0.055, 6.76), (0.1, 6.92), (0.045, 7.18), (0.08, 7.31)], 4, -2.5 + 5.0 * i / 21, -1.02, a0=45, a1=405)
            for x in (-2.85, 2.85):
                k.box(0.44, 0.44, 0.86, x, -0.92, 6.64); k.box(0.54, 0.54, 0.1, x, -0.92, 7.44, bottom=True)
            k.box(0.14, 0.75, 0.74, -2.95, -0.42, 6.64)
            k.box(0.14, 0.75, 0.74, 2.95, -0.42, 6.64)
        for x in (-2.35, -0.95, 0.95, 2.35):
            if k.lod == 0:
                d.leafy_console(k, x, 5.62, 0.32, 0.8, 0.92)
            else:
                k.box(0.26, 0.85, 0.5, x, -0.42, 5.9, bottom=True)


MUSE = [*d.head(0.0, -0.01, 1.66, turn=-25), *d.BUST, *d.limb((-0.05, 0.0, 0.95, 0.13), (-0.1, -0.03, 0.5, 0.085), (-0.1, 0.02, 0.06, 0.055)), *d.limb((0.08, 0.0, 0.95, 0.12), (0.14, -0.1, 0.52, 0.08), (0.08, 0.04, 0.08, 0.055)), *d.FEET,     # standing woman, one arm at her head
        *d.limb((0.17, 0.0, 1.41, 0.05), (0.3, -0.04, 1.6, 0.042), (0.1, -0.06, 1.77, 0.034)), *d.limb((-0.17, 0.0, 1.41, 0.05), (-0.28, 0.0, 1.16, 0.042), (-0.3, -0.12, 0.95, 0.034)),
        *d.limb((0.18, 0.06, 1.2, 0.05), (0.3, 0.04, 0.8, 0.09), (0.33, 0.06, 0.1, 0.12)), *d.limb((-0.3, -0.06, 0.98, 0.06), (-0.3, 0.0, 0.5, 0.08), (-0.28, 0.02, 0.06, 0.1)), *d.limb((-0.16, -0.08, 0.95, 0.06), (0.05, -0.14, 0.82, 0.055), (0.2, -0.06, 0.95, 0.05))]
MUSE2 = [*d.head(0.02, -0.01, 1.66, turn=30), *d.BUST, *d.limb((-0.07, 0.0, 0.95, 0.12), (-0.13, -0.08, 0.5, 0.085), (-0.06, 0.03, 0.06, 0.055)), *d.limb((0.07, 0.0, 0.95, 0.13), (0.1, -0.02, 0.52, 0.085), (0.12, 0.0, 0.08, 0.055)), *d.FEET,     # both arms spread to the sides
         *d.limb((0.17, 0.0, 1.41, 0.05), (0.3, -0.06, 1.2, 0.042), (0.45, -0.14, 1.12, 0.034)), *d.limb((-0.17, 0.0, 1.41, 0.05), (-0.32, -0.02, 1.22, 0.042), (-0.36, -0.16, 1.02, 0.034)),
         *d.limb((0.3, 0.0, 1.15, 0.05), (0.33, 0.04, 0.6, 0.08), (0.34, 0.03, 0.08, 0.13)), *d.limb((-0.15, -0.09, 1.0, 0.055), (0.06, -0.14, 0.86, 0.06), (0.22, -0.02, 1.0, 0.05))]


def child(x, y=-0.1, s=0.55, up=1):
    """Small naked boy beside a figure."""
    p = lambda *q: [x + s * q[0], y + s * q[1], s * q[2], s * q[3]]
    return [(x, y, 1.5 * s, 0.12 * s, 0.13 * s, 0.14 * s), (x, y, 1.12 * s, 0.17 * s, 0.13 * s, 0.24 * s), (x, y, 0.84 * s, 0.17 * s, 0.14 * s, 0.14 * s), *d.limb(p(-0.09, 0, 0.8, 0.1), p(-0.12, -0.06, 0.42, 0.075), p(-0.1, 0, 0.05, 0.05)),
            *d.limb(p(0.09, 0, 0.8, 0.1), p(0.13, -0.03, 0.42, 0.075), p(0.12, 0.03, 0.05, 0.05)), *d.limb(p(-0.18, 0, 1.28, 0.06), p(-0.34, -0.06, 1.42 if up < 0 else 1.05, 0.05), p(-0.36, -0.1, 1.75 if up < 0 else 0.95, 0.04)),
            *d.limb(p(0.18, 0, 1.28, 0.06), p(0.34, -0.06, 1.42 if up > 0 else 1.05, 0.05), p(0.38, -0.1, 1.75 if up > 0 else 0.95, 0.04))]


def figure(k, x, y, z, h, left):
    """Group of bronze in a niche: a woman and a boy. Free work after photographs, without likeness."""
    with k.use("plinth"):
        k.box(0.78, 0.5, 0.26, x, y, z)
    if k.lod == 0:
        with k.use("statue"):
            d.person(k, MUSE + child(0.36, -0.12, 0.55, -1) if left else MUSE2 + child(-0.38, -0.12, 0.5, 1), h, x + (-0.1 if left else 0.06), y, z + 0.26, tris=650, res=0.03, smooth=0.3)
    else:
        with k.use("statue"):
            k.lathe([(0.24, z + 0.26), (0.18, z + 0.9), (0.24, z + 1.4), (0.07, z + 1.55), (0.1, z + 1.75), (0.0, z + 1.9)], 5, x, y)


def side_bay(k, s):
    """Second floor beside the glass bay: niche with a bronze group between red columns, gable with a shield, yellow tiles round it, terrace on top."""
    n = 12 if k.lod == 0 else 5
    c = s * SIDE
    a, b = sorted((s * HW, s * 3.0))
    niche = arch(c, 11.3, 13.42, 0.68, n)
    temple = s8.box_poly(c - 1.28, S2, c + 1.28, 14.06).union(Polygon([(c - 1.45, 14.0), (c + 1.45, 14.0), (c + 0.2, 15.0), (c - 0.2, 15.0)]))
    whole = s8.box_poly(a, S2, b, TERRACE - 0.3)
    corners = [s8.box_poly(*((min(u, v), S2, max(u, v), TERRACE - 0.3))) for u, v in ((s * HW, s * (HW - 0.62)), (s * 3.0, s * 3.45))]
    with k.use("trim"):
        k.wall(1, 1, [(niche, "open")], 0.42, outline=temple.intersection(whole), reveal="yellow")
    with k.use("tiles"):
        q.plane(k, whole.difference(shapely.union_all([temple, *corners])))
    with k.at(0, 0.42), k.use("yellow"):
        g7.plane(k, niche, 0.0)
    with k.use("cream"), k.at(0, 0.4):                                 # shell of the niche
        d.shell(k, c, 12.72, 0.66, 0.14, n=11)
    figure(k, c, 0.14, 11.3, 1.72, s < 0)
    with k.use("stone" if k.lod else "trim"):
        for g in corners:                                              # corner stones
            x0, _, x1, _ = g.bounds
            m = 8 if k.lod == 0 else 1
            for i in range(m):
                h = (TERRACE - 0.3 - S2) / m
                s8.relief(k, s8.box_poly(x0, S2 + h * i + (0.035 if k.lod == 0 else 0), x1, S2 + h * (i + 1)), 0.1)
    with k.use("trim"):
        with q.keep(k):
            s8.block(k, c - 1.3, c + 1.3, S2, 11.32, 0.42)
            s8.block(k, c - 1.16, c + 1.16, 13.5, 13.6, 0.34)
            s8.block(k, c - 1.36, c + 1.36, 13.94, 14.08, 0.5)
        if k.lod == 0:
            for t in (-1, 1):
                s8.block(k, c + t * 0.95 - 0.12, c + t * 0.95 + 0.12, 10.86, 11.14, 0.34)
                d.acanthus(k, c + t * 0.95, 10.66, 0.24, 0.4, 0.22, y=-0.1)
            s8.dentils(k, [(c - 1.3, 0.0), (c + 1.3, 0.0)], 0.2, 0.1, 0.44, 0.1, 13.84)
        for t in (-1, 1):                                              # broken gable
            s8.relief(k, Polygon([(c + t * 1.48, 14.08), (c + t * 1.48, 14.22), (c + t * 0.3, 14.84), (c + t * 0.3, 14.6), (c + t * 1.06, 14.2), (c + t * 1.06, 14.08)]), 0.46)
            s8.relief(k, Polygon([(c + t * 1.1, 14.08), (c + t * 1.1, 14.2), (c + t * 0.3, 14.6), (c + t * 0.3, 14.08)]), 0.12)
            s8.block(k, c + t * 0.95 - 0.2, c + t * 0.95 + 0.2, 13.6, 13.94, 0.4)
            if k.lod == 0:
                d.vine(k, [(c + t * (x - c), z) for x, z in d.spiral(c + 0.42, 14.5, 0.2, 0.04, 170, -250, 9)][::t], 0.1, 0.16, y=-0.34)
                d.acanthus(k, c + t * 0.44, 14.12, 0.3, 0.3, 0.12, y=-0.34)
    with k.use("blue"):
        s8.block(k, c - 0.74, c + 0.74, 13.6, 13.94, 0.24)
        if k.lod == 0:                                                 # blue field round the head of the niche
            s8.relief(k, s8.box_poly(c - 0.76, 12.75, c + 0.76, 13.5).difference(arch(c, 11.3, 13.48, 0.74, n)), 0.05)
    with k.use("yellow"):
        ring(k, arch(c, 11.3, 13.5, 0.76, n), niche, 0.09)
        if k.lod == 0:
            s8.relief(k, Polygon([(c - 0.3, 14.1), (c + 0.3, 14.1), (c + 0.36, 14.55), (c + 0.18, 14.98), (c, 15.06), (c - 0.18, 14.98), (c - 0.36, 14.55)]), 0.16, y=-0.38)
            for t in (-1, 1):
                d.fruit(k, c + t * 0.1, c + t * 0.68, 13.9, 0.16, 0.055, y=-0.23, n=5)
        for t in (-1, 1):
            x = c + t * 0.95
            if k.lod == 0:                                             # foot, decorated drum and capital of the column
                k.lathe([(0.23, 11.32), (0.23, 11.42), (0.17, 11.52), (0.17, 12.06), (0.19, 12.12), (0.15, 12.17)], 8, x, -0.2)
                for i in range(6):
                    ang = math.radians(190 + 32 * i)
                    with k.at(x + 0.165 * math.cos(ang), -0.2 + 0.165 * math.sin(ang), 11.84, yaw=math.degrees(ang) + 90):
                        d.boss(k, 0, 0, 0.05, 0.16, 0.04, n=5)
                with k.at(x, -0.2, 13.04):
                    s8.capital(k, 0.135, 0.46)
            else:
                s8.block(k, x - 0.2, x + 0.2, 13.1, 13.5, 0.4)
    with k.use("red"):
        for t in (-1, 1):
            k.lathe([(0.15, 11.4 if k.lod else 12.15), (0.135, 13.06 if k.lod == 0 else 13.2)], 10 if k.lod == 0 else 5, c + t * 0.95, -0.2)
        if k.lod == 0:
            s8.relief(k, [(c - 0.2, 14.3), (c - 0.07, 14.25), (c - 0.07, 14.84), (c - 0.19, 14.8)], 0.06, y=-0.54)
    if k.lod == 0:                                                     # shield in three colours
        with k.use("fresco_pale"):
            s8.relief(k, [(c - 0.07, 14.25), (c + 0.07, 14.25), (c + 0.07, 14.84), (c - 0.07, 14.84)], 0.06, y=-0.54)
        with k.use("iron"):
            s8.relief(k, [(c + 0.07, 14.25), (c + 0.2, 14.3), (c + 0.19, 14.8), (c + 0.07, 14.84)], 0.06, y=-0.54)
    # cornice and terrace with balustrade
    path = [(a, 0.0), (b, 0.0), (b, BACK)] if s < 0 else [(a, BACK), (a, 0.0), (b, 0.0)]
    with q.keep(k):
        with k.use("trim"):
            k.sweep([(0.0, TERRACE - 0.36), (0.12, TERRACE - 0.32), (0.18, TERRACE - 0.18), (0.4, TERRACE - 0.12), (0.46, TERRACE), (-0.3, TERRACE + 0.02)] if k.lod == 0 else [(0.0, TERRACE - 0.34), (0.36, TERRACE - 0.08), (0.38, TERRACE), (-0.3, TERRACE + 0.02)], path)
            if k.lod == 0:
                s8.dentils(k, [(a, 0.0), (b, 0.0)], 0.18, 0.09, 0.24, 0.08, TERRACE - 0.26)
            k.flat([(a, 0), (b, 0), (b, BACK), (a, BACK)], TERRACE + 0.02)
            for x in (a + 0.3, b - 0.3):
                k.box(0.62, 0.56, 1.0, x, 0.02, TERRACE)
                if k.lod == 0:
                    k.box(0.7, 0.64, 0.1, x, 0.02, TERRACE + 0.94, bottom=True)
                    k.lathe([(0.12, TERRACE + 1.04), (0.26, TERRACE + 1.22), (0.0, TERRACE + 1.36)], 8, x, 0.02)
            for z, h in ((TERRACE, 0.14), (TERRACE + 0.84, 0.14)):
                k.box(b - a - 1.2, 0.3, h, (a + b) / 2, -0.02, z, bottom=True)
                k.box(0.3, BACK - 0.3, h, (b - 0.2 if s < 0 else a + 0.2), BACK / 2 + 0.15, z, bottom=True)
            if k.lod == 0:
                for i in range(13):
                    x = a + 0.72 + (b - a - 1.44) * i / 12
                    k.lathe([(0.06, TERRACE + 0.14), (0.11, TERRACE + 0.34), (0.05, TERRACE + 0.62), (0.09, TERRACE + 0.84)], 4, x, -0.02, a0=45, a1=405)
                for i in range(4):
                    k.box(0.12, 0.12, 0.7, (b - 0.2 if s < 0 else a + 0.2), 0.5 + 0.3 * i, TERRACE + 0.14)


def glass_bay(k):
    """Bay of green cast iron with three large panes between turned columns, scrolls of leaves on its foot, crest on its roof."""
    dd, h = 0.85, 2.88
    z0, z1, z2, z3 = 10.86, 11.5, 13.55, 14.05
    ring_ = [(-h, 0.0), (-h, -dd), (h, -dd), (h, 0.0)]
    with k.use("trim"), q.keep(k):
        k.face([(-3.0, 0.02, S2), (3.0, 0.02, S2), (3.0, 0.02, z3), (-3.0, 0.02, z3)])                                   # wall behind the bay
        for p, o in (((-3.0, 0.0), (-3.0, BACK)), ((3.0, BACK), (3.0, 0.0))):                                            # inner sides of the terraces
            with k.along(p, o) as L:
                k.wall(L, TERRACE - 0.3 - S2, (), 0, 0, S2)
        k.box(2 * h + 0.3, dd + 0.12, 0.2, 0, -dd / 2 - 0.05, z0 - 0.2, bottom=True)
        if k.lod == 0:
            k.box(2 * h + 0.5, dd + 0.24, 0.08, 0, -dd / 2 - 0.1, z0 - 0.08, bottom=True)
    with k.use("trim"):
        for x in (-2.6, -0.95, 0.95, 2.6):
            if k.lod == 0:
                d.leafy_console(k, x, z0 - 1.0, 0.3, 0.8, 0.86)
            elif k.lod == 1:
                k.box(0.26, 0.9, 0.5, x, -0.45, z0 - 0.7, bottom=True)
    for i, (p, o) in enumerate(zip(ring_[:-1], ring_[1:])):
        with k.along(p, o) as L:
            m = 3 if i == 1 else 1
            w = L / m
            with k.use("iron" if k.lod == 0 else "lace"):
                k.face([(0, 0, z0), (L, 0, z0), (L, 0, z1), (0, 0, z1)])
            with k.use("bay"):
                y = 0.08 if k.lod == 0 else 0.0
                for j in range(m):
                    k.mesh([(w * j, y, z1), (w * (j + 1), y, z1), (w * (j + 1), y, z2), (w * j, y, z2)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0), (w, 0), (w, z2 - z1), (0, z2 - z1)], aux=k.rng.random())
            with k.use("iron"):
                if k.lod < 2:
                    r = 0.42 if m == 3 else 0.25
                    for j in range(m):
                        x0, x1 = w * j + 0.12, w * (j + 1) - 0.12
                        head = Polygon([(x0, z1 + 0.06), (x1, z1 + 0.06), *[(x1 - r + r * math.cos(t), z2 - 0.12 - r + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 5 if k.lod == 0 else 2)],
                                        *[(x0 + r + r * math.cos(t), z2 - 0.12 - r + r * math.sin(t)) for t in np.linspace(math.pi / 2, math.pi, 5 if k.lod == 0 else 2)]])
                        frame = s8.box_poly(w * j, z1, w * (j + 1), z2)
                        if k.lod == 0:
                            d.lattice(k, frame, head, 0.08, 0.1, "iron")
                            for t in (-1, 1):                          # curl in the corner of each arch
                                d.vine(k, [((x0 + x1) / 2 + t * (x - (x0 + x1) / 2), z) for x, z in d.spiral(x1 - 0.14, z2 - 0.24, 0.12, 0.02, 20, 380, 7)][::t], 0.03, 0.04, y=-0.02)
                            c = (x0 + x1) / 2                          # leaves and scrolls on the foot
                            ww = (x1 - x0) / 2
                            d.boss(k, c, (z0 + z1) / 2, 0.09, 0.16, 0.06, n=7)
                            for t in (-1, 1):
                                for q_ in range(2 if m == 3 else 1):
                                    e = c + t * (0.26 + 0.45 * q_)
                                    d.vine(k, [(e + t * (x - e), z) for x, z in d.spiral(e, (z0 + z1) / 2, 0.19, 0.04, 190 if q_ % 2 else 90, -260 if q_ % 2 else 470, 7)][::t], 0.05, 0.045)
                                    d.acanthus(k, e + t * 0.22, z0 + 0.12, 0.14, 0.34, 0.05)
                        else:
                            g7.plane(k, frame.difference(head), -0.02)
                with q.keep(k):
                    s8.block(k, 0, L, z1 - 0.06, z1 + 0.06, 0.1)
                    s8.block(k, 0, L, z0, z0 + 0.1, 0.08)
    with k.use("iron"):
        for x in (-h, -h / 3, h / 3, h):                               # turned columns
            k.lathe([(0.15, z0), (0.15, z1), (0.1, z1 + 0.05), (0.14, 11.75), (0.1, 11.9), (0.14, 12.15), (0.09, 12.28), (0.13, 12.5), (0.09, 12.62), (0.13, 12.85), (0.09, 12.97), (0.11, 13.2), (0.17, z2)] if k.lod == 0 else [(0.12, z0), (0.12, z2)], 8 if k.lod == 0 else 4, x, -dd - 0.03)
        with q.keep(k):
            k.sweep([(0.0, z2), (0.12, z2 + 0.06), (0.12, z2 + 0.2), (0.24, z2 + 0.34), (0.3, z2 + 0.36), (0.3, z3)] if k.lod == 0 else [(0.0, z2), (0.26, z3)], ring_)
            k.flat([(-h - 0.3, -dd - 0.3), (h + 0.3, -dd - 0.3), (h + 0.3, BACK), (-h - 0.3, BACK)], z3)
        if k.lod == 0:
            for i in range(13):
                k.lathe([(0.07, z3), (0.05, z3 + 0.1), (0.09, z3 + 0.17), (0.0, z3 + 0.3)], 5, -h + 2 * h * i / 12, -dd - 0.15)
            d.beads(k, [(-h, z2 + 0.13), (h, z2 + 0.13)], 0.2, 0.055, 0.05, y=-dd - 0.12, n=4)


def third(k):
    """Third floor behind the terraces: three arched windows between painted walls, blue frieze with gold garlands, cornice on short brackets.
    The paintings are free patches in the colours of the originals, no copies."""
    n = 10 if k.lod == 0 else 5
    k_ops = [arch(x, 14.75, 16.8, 0.5, n) for x in (-1.38, 0.0, 1.38)]
    with k.use("fresco"):
        k.wall(1, 1, [(p, "window") for p in k_ops], 0.25, outline=s8.box_poly(-HT, S2, HT, EAVE - 0.1), glass=d.pane(k, "glass"), reveal="iron")
    for p in k_ops:
        d.casement(k, p, 0.25, "paint", posts=(), rails=[(1.35, 0.08)], w=0.09)
    if k.lod < 2:                                                      # the painted wall
        wall = s8.box_poly(-HT + 0.05, 15.4, HT - 0.05, FRIEZE - 0.1).difference(shapely.union_all([arch(x, 14.7, 17.05, 0.74, 8) for x in (-1.38, 0, 1.38)] + [s8.box_poly(s * 2.9 - 0.34, 15, s * 2.9 + 0.34, 19) for s in (-1, 1)]))
        people = [(-5.25, 16.2, 4, 0.95), (-4.75, 16.3, -7, 1.0), (-4.2, 16.15, 9, 0.9), (-3.7, 16.3, -4, 1.0), (-2.38, 16.3, 5, 0.95), (-2.0, 17.2, 14, 0.8), (-1.45, 17.5, -12, 0.62), (-0.7, 17.35, 12, 0.7), (-0.1, 17.5, -14, 0.6), (0.65, 17.35, -10, 0.7), (1.3, 17.5, 12, 0.62), (1.95, 17.2, -12, 0.8), (2.38, 16.3, -4, 0.95),
                  (3.65, 16.2, 6, 0.95), (4.15, 16.35, -8, 1.0), (4.7, 16.2, 8, 0.92), (5.2, 16.3, -3, 1.0)]                       # place, lean in degrees, size
        layers = {m: [] for m in ("fresco_pale", "fresco_red", "fresco_blue", "skin")}
        for i, (x, z, lean, size) in enumerate(people):
            turn = lambda g: shapely.affinity.translate(shapely.affinity.rotate(shapely.affinity.scale(g, size, size, origin=(0, 0)), lean, origin=(0, 0)), x, z)
            robe = Polygon([(-0.11, 0.46), (0.11, 0.46), (0.15, 0.2), (0.13, 0.02), (0.2, -0.35), (0.24, -0.78), (0.05, -0.74), (-0.08, -0.8), (-0.22, -0.76), (-0.18, -0.3), (-0.13, 0.02), (-0.16, 0.2)])
            cloud = shapely.LineString([(-0.42, 0.25), (-0.1, 0.5), (0.4, 0.3)]).buffer(0.17, quad_segs=2)
            body = shapely.union_all([shapely.Point(0.02, 0.6).buffer(0.09, quad_segs=2), shapely.LineString([(0, 0.48), (0.0, 0.3)]).buffer(0.1, quad_segs=1), shapely.LineString([(-0.02, 0.4), (-0.3, 0.3), (-0.42, 0.52)]).buffer(0.045, quad_segs=1), shapely.LineString([(0.02, 0.4), (0.3, 0.44), (0.5, 0.3)]).buffer(0.045, quad_segs=1)])
            layers["fresco_pale"].append(turn(cloud)); layers[("fresco_red", "fresco_blue", "fresco_red", "fresco_pale")[i % 4]].append(turn(robe)); layers["skin"].append(turn(body))
        for y, (m, g) in zip((0.006, 0.012, 0.018, 0.024), layers.items()):
            with k.use(m), k.nocollide(), q.keep(k):
                q.plane(k, shapely.union_all(g).intersection(wall).buffer(-0.005).simplify(0.02 if k.lod == 0 else 0.06), -y)
    with k.use("cream"):
        for x, p in zip((-1.38, 0.0, 1.38), k_ops):
            ring(k, arch(x, 16.2, 17.0, 0.68, n), p, 0.1)
            if k.lod == 0:
                s8.relief(k, [(x - 0.07, 16.78), (x + 0.07, 16.78), (x + 0.1, 17.14), (x - 0.1, 17.14)], 0.18)
    if k.lod < 2:
        with k.use("red"):
            for x in (-2.06, -0.69, 0.69, 2.06):
                s8.block(k, x - 0.14, x + 0.14, 15.3, 16.05, 0.08)
        with k.use("cream"):
            for x in (-2.06, -0.69, 0.69, 2.06):
                s8.block(k, x - 0.18, x + 0.18, 16.05, 16.25, 0.14)
    with k.use("trim"):
        for s in (-1, 1):
            a, b = sorted((s * 2.62, s * 3.2))
            m = 7 if k.lod == 0 else 1
            for i in range(m):
                h = (FRIEZE - TERRACE - 0.08) / m
                s8.block(k, a, b, TERRACE + h * i + (0.03 if k.lod == 0 else 0), TERRACE + h * (i + 1), 0.12)
    w = HT
    path = [(-w, 1.5), (-w, 0.0), (w, 0.0), (w, 1.5)]
    with q.keep(k):
        with k.use("blue"):
            k.face([(-w, -0.06, FRIEZE + 0.1), (w, -0.06, FRIEZE + 0.1), (w, -0.06, 18.8), (-w, -0.06, 18.8)])
        with k.use("trim"):
            s8.block(k, -w, w, FRIEZE - 0.08, FRIEZE + 0.12, 0.16)
            k.sweep([(0.05, 18.72), (0.14, 18.77), (0.14, 18.88), (0.5, 18.93), (0.54, 19.0), (0.62, 19.03), (0.64, EAVE - 0.03)] if k.lod == 0 else [(0.05, 18.72), (0.14, 18.88), (0.52, 18.96), (0.6, EAVE - 0.03)], path, caps=True)
        with k.use("sheet"):
            k.sweep([(0.64, EAVE - 0.03), (0.68, EAVE), (-0.3, EAVE + 0.25)], path)
    if k.lod == 0:
        with k.use("trim"):
            for x in (-5.5, -5.05, -3.2, -2.7, -0.95, 0.95, 2.7, 3.2, 5.05, 5.5):
                s8.block(k, x - 0.09, x + 0.09, FRIEZE + 0.3, FRIEZE + 0.78, 0.34)
                d.acanthus(k, x, FRIEZE + 0.12, 0.2, 0.5, 0.2, y=-0.1)
            s8.dentils(k, [(-w, 0.0), (w, 0.0)], 0.26, 0.13, 0.26, 0.1, 18.8)
        with k.use("yellow"):
            for a, b in ((-4.9, -4.3), (-3.95, -3.35), (-2.55, -1.85), (-1.8, -1.1), (-0.8, 0.0), (0.0, 0.8), (1.1, 1.8), (1.85, 2.55), (3.35, 3.95), (4.3, 4.9)):
                d.fruit(k, a, b, 18.66, 0.2, 0.075, y=-0.06, n=5)
            for x in (-4.12, 4.12):                                    # palette of a painter between two garlands
                d.boss(k, x, 18.5, 0.19, 0.15, 0.07, y=-0.06, n=8)


def roofs(k):
    """Two steep pavilion roofs with rich stone dormers, glass roof of the studio between them."""
    e = EAVE + 0.15
    for s in (-1, 1):
        a, b = sorted((s * 5.6, s * 2.3))
        c, dd = sorted((s * 5.5, s * 3.15))
        lo = [(a, -0.05, e), (b, -0.05, e), (b, 4.2, e), (a, 4.2, e)]
        hi = [(c, 0.75, 22.6), (dd, 0.75, 22.6), (dd, 3.4, 22.6), (c, 3.4, 22.6)]
        with k.use("sheet"):
            for i in range(4):
                j = (i + 1) % 4
                k.face([lo[i], lo[j], hi[j], hi[i]])
            k.flat([p[:2] for p in hi], 22.6)
            with q.keep(k):
                k.box(dd - c + 0.3, 2.95, 0.22, (c + dd) / 2, 2.07, 22.6, bottom=True)
        x = s * 4.45
        n = 8 if k.lod == 0 else 4
        with k.use("trim"):
            if k.lod == 2:
                k.face([(x - 1.0, -0.1, e), (x + 1.0, -0.1, e), (x + 0.95, -0.1, 21.4), (x, -0.1, 22.1), (x - 0.95, -0.1, 21.4)])
            else:
                hole = arch(x, e + 0.05, 21.0, 0.37, n)
                body = shapely.union_all([s8.box_poly(x - 0.85, e, x + 0.85, 21.35), arch(x, 21.3, 22.05, 0.72, n)])
                with k.at(0, -0.1):
                    k.wall(1, 1, [(hole, "window")], 0.2, outline=body, glass=d.pane(k, "glass"))
                    s8.strip(k, 2.0, x, 21.2, 0.2, 0.3)
                    ring(k, arch(x, 21.38, 22.24, 0.82, n), arch(x, 21.3, 22.02, 0.6, n), 0.24)
                    if k.lod == 0:
                        d.shell(k, x, 21.44, 0.56, 0.1, n=9)
                        d.mask(k, x, 21.6, 0.42, 0.6, 0.32)
                        ring(k, arch(x, e + 0.05, 21.1, 0.47, n), hole[0] if isinstance(hole, tuple) else hole, 0.1)
                        k.lathe([(0.14, 22.2), (0.1, 22.3), (0.16, 22.42), (0.0, 22.62)], 7, x, 0.0)
                        for t in (-1, 1):
                            s8.block(k, x + t * 0.68 - 0.13, x + t * 0.68 + 0.13, e, 21.2, 0.14)
                            d.mask(k, x + t * 0.68, 20.85, 0.26, 0.42, 0.16, y=-0.13)
                            wing = Polygon([(x + t * 0.85, e), (x + t * 1.75, e), (x + t * 1.5, e + 0.3), (x + t * 1.2, e + 0.5), (x + t * 1.05, e + 0.85), (x + t * 0.97, e + 1.3), (x + t * 0.85, e + 1.4)])
                            s8.relief(k, wing, 0.1)
                            d.vine(k, [(x + t * (u - x), v) for u, v in d.spiral(x + 1.38, e + 0.26, 0.26, 0.05, 90, -290, 10)][::t], 0.1, 0.12, y=-0.1)
                            d.vine(k, [(x + t * u, e + v) for u, v in ((1.3, 0.52), (1.1, 0.72), (1.0, 1.1), (0.94, 1.38))][::t], 0.1, 0.12, y=-0.08)
                            k.box(0.26, 0.26, 0.3, x + t * 1.72, 0.05, e)
                            k.lathe([(0.1, e + 0.3), (0.06, e + 0.42), (0.14, e + 0.6), (0.05, e + 0.76), (0.0, e + 1.0)], 6, x + t * 1.72, 0.05)
                d.casement(k, hole, 0.1, "paint", rails=[(1.1, 0.06)], w=0.06, whole_head=True)
                for t in (-1, 1):                                      # sides and roof of the dormer
                    f = [(x + t * 0.85, -0.1, e), (x + t * 0.85, 0.8, e), (x + t * 0.85, 0.8, 21.4), (x + t * 0.85, -0.1, 21.4)]
                    k.face(f if t > 0 else f[::-1])
        if k.lod < 2:
            with k.use("sheet"):
                k.face([(x - 0.85, -0.1, 21.4), (x + 0.85, -0.1, 21.4), (x + 0.85, 0.8, 21.4), (x - 0.85, 0.8, 21.4)])
    g0, g1, g2 = (0.15, e + 0.15), (1.5, 22.0), (4.6, 21.12)             # glass roof of the studio: foot, ridge, end of the metal behind it; ridge after the photograph of 2016 (21.8 to 22.2)
    with k.use("studio"):
        k.face([(-2.3, *g0), (2.3, *g0), (2.3, *g1), (-2.3, *g1)], uv=[(0, 0), (4.6, 0), (4.6, 2.95), (0, 2.95)])
    with k.use("sheet"):
        k.face([(-2.45, *g1), (2.45, *g1), (2.45, *g2), (-2.45, *g2)])
        for x, s in ((-2.45, -1), (2.45, 1)):
            k.face([(x, *g0), (x, *g1), (x, *g2), (x, g2[0], g0[1])][::-s])
        if k.lod < 2:
            k.box(5.0, 0.12, 0.1, 0, g1[0], g1[1], bottom=True)
        k.face([(-3.2, -0.05, e), (3.2, -0.05, e), (3.2, 2.0, 21.1), (-3.2, 2.0, 21.1)])
        k.flat([(-HT, 2.0), (HT, 2.0), (HT, 9.6), (-HT, 9.6)], 21.12)
        for x0, x1, y0, y1 in ((HT, HT, 2.0, 9.6), (HT, -HT, 9.6, 9.6), (-HT, -HT, 9.6, 2.0)):
            k.face([(x0, y0, EAVE - 0.1), (x1, y1, EAVE - 0.1), (x1, y1, 21.12), (x0, y0, 21.12)])


def far(k):
    """Front for the far level."""
    box = lambda x0, x1, z0, z1, y=0.0: k.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)])
    with k.use("green"):
        box(-HW, HW, -1.5, 6.15)
    with k.use("stone"):
        box(-HW, HW, 6.15, S2)
    with k.use("tiles"):
        box(-HW, -3.0, S2, TERRACE)
        box(3.0, HW, S2, TERRACE)
    with k.use("yellow"):
        for s in (-1, 1):
            box(s * SHOP - 1.6, s * SHOP + 1.6, 0.3, 4.9, -0.06)
            box(s * SIDE - 1.1, s * SIDE + 1.1, 11.4, 13.4, -0.06)
    with k.use("cream"):
        box(-1.3, 1.3, 0.1, 4.7, -0.06)
        box(-HW, HW, 5.15, S1, -0.1)
    q.panes(k, [(-SHOP, 0.1, 2.6, 4.3), (SHOP, 0.1, 2.6, 4.3)], -0.13, "shop_far")
    q.panes(k, [(0, 0.1, 1.76, 4.1)], -0.13, "doorglass")
    q.panes(k, [(-SIDE, 7.43, 1.38, 2.62), (0, 6.62, 1.64, 3.43), (SIDE, 7.43, 1.38, 2.62)], -0.08, "glass_far")
    with k.use("statue"):
        for s in (-1, 1):
            box(s * SIDE - 0.4, s * SIDE + 0.4, 11.4, 13.2, -0.13)
    with k.use("red"):
        for s in (-1, 1):
            for t in (-1, 1):
                box(s * SIDE + t * 0.95 - 0.16, s * SIDE + t * 0.95 + 0.16, 11.5, 13.3, -0.13)
    with k.use("trim"), q.keep(k):
        for s in (-1, 1):
            s8.block(k, s * SIDE - 1.35, s * SIDE + 1.35, 13.5, 14.3, 0.4)
            a, b = sorted((s * HW, s * 3.0))
            box(a, b, TERRACE - 0.3, TERRACE + 0.98, -0.3)
            k.flat([(a, -0.3), (b, -0.3), (b, BACK), (a, BACK)], TERRACE)
        s8.block(k, -HW, HW, 6.15, 6.5, 0.2)
        k.box(6.2, 1.15, 1.0, 0, -0.57, 6.4, bottom=True)
        s8.block(k, -HW, HW, 10.86, S2, 0.22)


def behind(k):
    """Side walls, courtyard with a low glass roof, back house."""
    x0, x1 = AX - HW, AX + HW
    yf, y1, y2, yb = Y, -1.7, 3.0, 12.95
    with k.use("yard"):
        for (p, o, z) in (((x1, yf), (x1, y1), TERRACE), ((x1, y1), (x0, y1), TERRACE), ((x0, y1), (x0, yf), TERRACE), ((x1, y1), (x1, y2), 6.0), ((x0, y2), (x0, y1), 6.0),
                          ((x1, y2), (x1, yb), 15.0), ((x1, yb), (x0, yb), 15.0), ((x0, yb), (x0, y2), 15.0), ((x0, y2), (x1, y2), 15.0)):
            with k.along(p, o) as L:
                k.wall(L, z + 1.5, (), 0, 0, -1.5)
                if k.lod == 0 and abs(p[1] - o[1]) < 0.1:
                    q.panes(k, [(L * (i + 0.5) / 4, z0, 1.1, 2.0) for i in range(4) for z0 in (6.9, 11.0)], -0.05)
        w = HT - 0.02
        for p, o in (((AX + w, yf + BACK), (AX + w, y1)), ((AX + w, y1), (AX - w, y1)), ((AX - w, y1), (AX - w, yf + BACK))):
            with k.along(p, o) as L:
                k.wall(L, EAVE - TERRACE, (), 0, 0, TERRACE)
    with k.use("sheet"):
        for a, b in ((x0, AX - w), (AX + w, x1)):
            k.flat([(a, yf + BACK), (b, yf + BACK), (b, y1), (a, y1)], TERRACE)
    with k.use("studio"):
        k.flat([(x0, y1), (x1, y1), (x1, y2), (x0, y2)], 4.6)
    m = (y2 + yb) / 2
    with k.use("roof"):
        k.face([(x0, y2 - 0.3, 15.0), (x1, y2 - 0.3, 15.0), (x1, m, 17.6), (x0, m, 17.6)])
        k.face([(x1, yb + 0.3, 15.0), (x0, yb + 0.3, 15.0), (x0, m, 17.6), (x1, m, 17.6)])
    with k.use("yard"):
        k.face([(x1, y2, 15.0), (x1, yb, 15.0), (x1, m, 17.6)])
        k.face([(x0, yb, 15.0), (x0, y2, 15.0), (x0, m, 17.6)])
        if k.lod < 2:
            for x, y in ((-5.2, -4.5), (5.2, -4.5)):
                k.box(1.4, 0.8, 1.6, x, y, 21.1)


def build(k):
    materials(k)
    with k.at(AX, Y):
        if k.lod == 2:
            far(k)
        else:
            ground(k)
            first(k)
            for s in (-1, 1):
                side_bay(k, s)
        glass_bay(k)
        with k.at(0, BACK):
            third(k)
            roofs(k)
    behind(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("mai_mano_house", build, e=E, n=N, front=FRONT, replaces=["w25291053"], rays=(48, 28, 20),
                  info={"name": "Mai Manó Ház", "name_en": "Mai Manó House", "year": 1894, "architect": "Rezső Nay"})
