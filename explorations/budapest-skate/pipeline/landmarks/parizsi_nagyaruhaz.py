"""Parisi Nagy Aruhaz, Andrassy ut 39 (Zsigmond Sziklai, 1911, opened again in 2009): department store behind a stone gable with one great window.

Origin: middle of the map piece; -y looks to Andrassy ut (south-west); z = 0 is the terrain at the origin, the pavement lies at 0.07 there. The front stands at y = -27.4, the back in Paulay Ede utca at y = 27.
Measured with two cameras fitted together (street photograph of 2021, photograph from the house opposite of 2023), errors 0 to 4 pixels of 960; width of the front from the map, eye of the photographer at 1.6 m.
Guessed: everything behind the front (heights of the terraces and yards after the aerial photograph) and most of the back front, for which only one photograph of a detail was found (arched windows, small square windows
with reliefs and the pilasters between them; five axes follow from their distance).

    python landmarks/parizsi_nagyaruhaz.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from kit import rect, arched
from kit.kit import preview
import shared_g7 as g7
import shared_group8 as s8
import shared_known_quarter as q
import shared_known_quarter_detail as d

E, N, FRONT = 1619.7, 631.1, 315.7
AX, Y, W = 0.08, -27.4, 11.64                  # axis of the front, its plane, half of its width
EAVE, RIDGE, RIDGE_Y = 25.95, 32.9, Y + 3.67   # slate roof behind the gable
SIDE, HALF = 8.9, 0.93                         # axis and half width of the tall windows in the wings
GABLE = [(11.64, 19.9), (9.95, 19.95), (9.27, 20.2), (8.69, 20.72), (8.14, 21.33), (1.67, 29.88)]              # upper edge of the great gable, right half from outside to the top
ARCH = [(6.15, 4.9), (6.15, 12.8), (6.02, 14.9), (5.79, 16.86), (5.5, 18.05), (5.13, 19.35), (4.72, 20.45), (4.13, 21.6), (3.3, 22.95), (2.36, 24.15), (1.5, 24.85), (0.75, 25.2), (0.0, 25.29)]
LOW = [(6.03, 7.2), (5.5, 7.28), (4.95, 7.52), (4.1, 8.25), (2.42, 9.93)]                                       # upper edge of the small gable over the porch
FRAME = "#8a6a4a"                              # bronze and oak of the window frames
BAND, TIE = 4.95, 5.72                         # band with the name over the porch
TRANSOMS = ((9.8, 10.3), (13.96, 14.32), (18.05, 18.6), (22.2, 22.7))


def materials(k):
    k.material("stone", "#a6a099", pattern="ashlar", size=(1.4, 0.56), color2="#857f76", color3="#9a9186", vary=0.1, line=0.01)
    k.material("rough", "#8b7c6a", pattern="rustic", size=(1.7, 0.56), color2="#5d5347", color3="#9b8b76", vary=0.16, line=0.02)
    k.material("smooth", "#a19a90", vary=0.09)
    k.material("pink", "#a08c80", pattern="ashlar", size=(1.15, 0.72), color2="#7e6a5e", color3="#a17f68", vary=0.1, line=0.01)
    k.material("carved", "#8f7465", pattern="diamond", size=(0.16, 0.16), color2="#846a5b", color3="#5f4a3e", vary=0.07)
    k.material("figure", "#a39386", vary=0.1)
    k.material("bronze", "#85562c", rough=0.3, pattern="ashlar", size=(0.45, 0.3), color2="#4d3420", color3="#a06f35", vary=0.16, line=0.01)
    k.material("frame", FRAME, rough=0.45)
    k.material("granite", "#262220", rough=0.25, pattern="ashlar", size=(0.6, 0.6), color2="#3a3431", line=0.006)
    d.glass(k, "glass", "#33434f", FRAME, size=(0.62, 1.24), line=0.08, lit=0.35)
    d.glass(k, "hall", "#33434f", FRAME, size=(0.62, 1.24), line=0.08, lit=0.9)
    d.glass(k, "small", "#2e3a43", FRAME, size=(0.47, 1.2), line=0.07, lit=0.35)
    k.material("shop", "#23292b", rough=0.08, kind="window", pattern="panes", size=(1.16, 4.2), color2="#8d6237", line=0.07, lit=0.8)
    k.material("case", "#b9bdb8", rough=0.2, kind="window", lit=0.6)
    k.material("dark", "#1b1a19", rough=0.8)
    k.material("face", "#dcd7c8", vary=0.03)
    k.material("slate", "#707983", pattern="scales", size=(0.34, 0.3), color2="#5c656f", vary=0.1)
    k.material("sheet", "#5f6d73", rough=0.5, metal=0.3)
    k.material("skylight", "#a9bcc6", rough=0.1, kind="glass", pattern="panes", size=(2.1, 2.5), color2="#d8dad6", line=0.09)
    k.material("plaster", "#b3a998", vary=0.08)
    k.material("terrace", "#b9b5ab", pattern="paving", size=(1.2, 1.2), color2="#a29e94", vary=0.05, line=0.015)
    k.material("green", "#4b5f36", vary=0.25)
    k.material("leaves", "#6a7a45", vary=0.25)
    k.material("iron", "#2b2d2e", rough=0.5, metal=0.3)
    k.material("back", "#b5b0a5", vary=0.06)
    k.material("floor", "#8b8479", pattern="paving", size=(0.6, 0.6), color2="#6f695f", vary=0.08, line=0.008)
    k.material("lantern", "#b08f4a", kind="light", lit=0.75)
    k.material("letters", "#7a5230", rough=0.35, metal=0.4)
    k.material("brass", "#c2ab62", rough=0.35, metal=0.2)
    k.material("oak", "#9a6636", rough=0.4, pattern="planks", size=(0.14, 2.4), color2="#6d4524", vary=0.1, line=0.006)
    k.material("relief", "#a98d78", vary=0.08)
    k.material("chimney", "#70372c", vary=0.1)


def both(right):
    """Closed outline from the points of the right half; the last point lies on or right of the axis."""
    left = [(-x, z) for x, z in right[::-1] if x > 0]
    return Polygon([*right, *left])


def wall_plate(k, poly, openings=(), depth=0.3, **how):
    k.wall(1, 1, openings, depth, outline=poly, **how)


# ---- the great gable ---------------------------------------------------------------------------------------------------------------------

def gable(k):
    arch = ARCH if k.lod == 0 else [ARCH[i] for i in (0, 1, 3, 5, 7, 8, 9, 10, 12)] if k.lod == 1 else [ARCH[i] for i in (0, 1, 4, 7, 9, 12)]
    whole = both([(W, 4.9), *GABLE])
    hole = both(arch)
    slit = lambda s: Polygon([(s * SIDE - HALF, 6.02), (s * SIDE + HALF, 6.02), (s * SIDE + HALF, 16.65), (s * SIDE + 0.48, 18.05), (s * SIDE - 0.48, 18.05), (s * SIDE - HALF, 16.65)])
    low = s8.box_poly(-W, 4.9, W, 12.75)
    deep = 0.6 if k.lod < 2 else 0.0
    with k.at(AX, Y):
        ops = [(hole, "open"), *((slit(s), "open") for s in (-1, 1))]
        if k.lod == 2:
            with k.use("stone"):
                wall_plate(k, whole.difference(low).difference(hole))
            with k.use("rough"):
                for s in (-1, 1):
                    a, b = sorted((s * 6.15, s * W))
                    k.face([(a, 0, 4.9), (b, 0, 4.9), (b, 0, 12.75), (a, 0, 12.75)])
            for s in (-1, 1):
                q.panes(k, [(s * SIDE, 6.02, 1.7, 11.4)], -0.07, "small_far")
        else:
            with k.use("stone"):
                wall_plate(k, whole.difference(low), ops, deep, reveal="smooth")
            with k.use("rough"):
                wall_plate(k, low, ops, deep, reveal="smooth")
        # courses where the smooth wall begins: three steps
        with k.use("smooth"):
            for s in (-1, 1):
                a, b = sorted((s * 6.15, s * (SIDE - HALF)))
                c, d = sorted((s * (SIDE + HALF), s * W))
                for u, v in ((a, b), (c, d)):
                    for i in range(3 if k.lod == 0 else 1):
                        k.box(v - u, 0.1 * (i + 1) if k.lod == 0 else 0.2, 0.5 if k.lod == 0 else 1.6, (u + v) / 2, 0, (12.75 - 0.55 * i) if k.lod == 0 else 11.7, bottom=True)
        # coping of the gable
        if k.lod < 2:
            path = [(x, z) for x, z in GABLE] + [(-x, z) for x, z in GABLE[::-1]]
            with k.use("smooth"):
                if k.lod == 0:
                    q.moulding(k, path, [(-0.34, 0.0), (-0.3, 0.12), (-0.1, 0.2), (0.0, 0.2), (0.06, -0.5)])
                else:
                    s8.relief(k, whole.difference(whole.buffer(-0.32, join_style=2)).intersection(s8.box_poly(-W + 0.02, 19.5, W - 0.02, 31)), 0.15)
        with k.use("sheet"):                                           # back and top of the gable wall
            pts = [(x, z) for x, z in GABLE] + [(-x, z) for x, z in GABLE[::-1]]
            for a, b in zip(pts[:-1], pts[1:]):
                k.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], 0.6, b[1]), (a[0], 0.6, a[1])][::-1])
        with k.at(0, 0.6), k.use("plaster"):
            top = whole.intersection(s8.box_poly(-W, EAVE - 0.3, W, 31))
            g7.plane(k, top, 0.0, back=True)
        slits(k, slit, deep)
        great_window(k, hole, deep)


def slits(k, slit, deep):
    """Pairs of tall windows in the wings with a pillar between them."""
    if k.lod == 2:
        return
    for s in (-1, 1):
        x = s * SIDE
        with k.at(0, deep - 0.08):
            with k.use(d.pane(k, "small")):
                k.wall(1, 1, (), outline=slit(s))
            if k.lod == 0:
                for o in (-1, 1):
                    a, b = sorted((x + o * 0.15, x + o * HALF))
                    for z0, z1, rails in ((6.02, 9.75, ((1.25, 0.05), (2.5, 0.07))), (10.25, 13.7, ((1.15, 0.05), (2.3, 0.07))), (14.0, 18.0, ((1.3, 0.05), (2.6, 0.07)))):
                        shape = slit(s).intersection(s8.box_poly(a, z0, b, z1))
                        if shape.geom_type == "Polygon":
                            d.casement(k, shape, 0.0, "frame", (0.5,), rails, w=0.06, bar=0.045, out=0.06, sides=False)
            with k.use("pink"):
                for z0, z1 in ((9.75, 10.25), (13.7, 14.0)):
                    k.box(2 * HALF, 0.14, z1 - z0, x, 0, z0, bottom=True)
                if k.lod == 0:
                    for o in (-1, 1):
                        k.box(0.1, 0.14, 10.6, x + o * (HALF - 0.05), 0, 6.02)
        with k.use("rough"):
            k.box(0.3, 0.55, 12.1, x, deep - 0.25, 6.02)
        with k.use("smooth"):
            if k.lod == 0:                                             # blocks at the head of the pillar
                for i in range(3):
                    k.box(0.36, 0.6, 0.16, x, deep - 0.25, 16.9 + 0.36 * i, bottom=True)
        with k.use("rough"):                                           # raised block under the sill, with teeth
            if k.lod == 0:
                p = Polygon([(x - 0.98, 4.95), (x + 0.98, 4.95), (x + 0.98, 5.75), (x + 0.5, 6.0), (x - 0.5, 6.0), (x - 0.98, 5.75)])
                s8.relief(k, p, 0.16)
                for i in range(4):
                    k.box(0.22, 0.18, 0.2, x - 0.6 + 0.4 * i, -0.06, 4.78, bottom=True)


def great_window(k, hole, deep):
    """Glass wall in the arch: two pillars and level beams of reddish stone, window frames of bronze."""
    piers = [s8.box_poly(s * 2.18 - 0.35, 4.9, s * 2.18 + 0.35, 25.3) for s in (-1, 1)]
    beams = [s8.box_poly(-6.3, a, 6.3, b) for a, b in TRANSOMS]
    if k.lod == 2:
        with k.use("hall_far"):
            g7.plane(k, hole, 0.0, aux=0.3)
        with k.use("pink"):
            for p in (*piers, *beams):
                x0, z0, x1, z1 = p.intersection(hole).bounds
                if x1 - x0 > 5:
                    w = {9.8: 6.1, 13.96: 6.0, 18.05: 5.4, 22.2: 3.7}[round(p.bounds[1], 2)]
                    x0, x1 = -w, w
                else:
                    z0, z1 = 9.9, min(z1, 24.2)
                k.face([(x0, -0.08, z0), (x1, -0.08, z0), (x1, -0.08, z1), (x0, -0.08, z1)])
        return
    with k.at(0, deep - 0.05):
        with k.use(d.pane(k, "hall")):                                 # each field is a piece of its own with a light of its own in the evening
            for part in q._parts(hole.difference(shapely.union_all([*piers, *beams]).buffer(-0.03))):
                g7.plane(k, part, 0.0, aux=k.rng.random())
        with k.use("pink"):
            for p in piers:
                s8.relief(k, p.intersection(hole), 0.28)
            for b in beams:
                for part in shapely.get_parts(b.intersection(hole).difference(shapely.union_all(piers))):
                    s8.relief(k, part, 0.2)
            if k.lod == 0:                                             # band along the arch, layered heads of the pillars
                s8.relief(k, hole.difference(hole.buffer(-0.16, join_style=2)).intersection(s8.box_poly(-7, 12, 7, 26)), 0.1)
                for s in (-1, 1):
                    for i in range(4):
                        s8.block(k, s * 2.18 - 0.42, s * 2.18 + 0.42, 22.85 + 0.4 * i, 23.05 + 0.4 * i, 0.34)
        if k.lod == 0:
            solid = shapely.union_all([*piers, *beams])
            inner = hole.buffer(-0.16, join_style=2)
            for z0, z1 in ((7.0, 9.8), (10.3, 13.96), (14.32, 18.05), (18.6, 22.2), (22.7, 25.3)):        # bronze: three parts in each field, a row of small panes over the large ones
                for a, b in ((-1.83, 1.83), (2.53, 6.15), (-6.15, -2.53)):
                    field = inner.intersection(s8.box_poly(a, z0, b, z1)).difference(solid)
                    for part in q._parts(field):
                        if part.area < 0.4:
                            continue
                        x0, y0, x1, y1 = part.bounds
                        w, h = b - a, z1 - z0
                        line = lambda x, r: s8.box_poly(x - r, z0, x + r, z1)
                        level = lambda z, r: s8.box_poly(a, z - r, b, z + r)
                        bars = [line(a + w * t, 0.055) for t in (0.3, 0.7)] + [level(z1 - 0.28 * h, 0.05)] + [line(a + w * t, 0.02).intersection(s8.box_poly(a, z1 - 0.28 * h, b, z1)) for t in (0.15, 0.5, 0.85)] + \
                               [line(a + w * 0.5, 0.025), level(z0 + 0.36 * h, 0.02)]
                        panes = part.buffer(-0.07, join_style=2).difference(shapely.union_all(bars))
                        d.lattice(k, part, panes, 0.0, 0.09, "frame", sides=False)


# ---- porch, small gable, balcony with the clock -----------------------------------------------------------------------------------------------

def small_gable(k):
    """Bay over the porch with a slanting coping, windows between pillars and the band with the name."""
    body = both([(6.15, BAND), *LOW])
    inner = both([(5.15, TIE), (4.15, 6.75), (2.35, 8.8)])
    with k.at(AX, Y - 0.5):
        if k.lod == 2:
            with k.use("pink"):
                g7.plane(k, body, 0.0)
                k.face([(-6.15, 0, BAND), (-6.15, 0.6, BAND), (6.15, 0.6, BAND), (6.15, 0, BAND)])
            with k.use("small_far"):
                g7.plane(k, inner, -0.08)
            return
        with k.use("pink"):
            wall_plate(k, body, [(inner, "open")], 0.35)
            k.face([(-6.15, 0, BAND), (-6.15, 1.15, BAND), (6.15, 1.15, BAND), (6.15, 0, BAND)])
            top = [*LOW, *((-x, z) for x, z in LOW[::-1])]
            for a, b in zip(top[:-1], top[1:]):
                k.face([(a[0], 1.1, a[1]), (b[0], 1.1, b[1]), (b[0], 0, b[1]), (a[0], 0, a[1])][::-1])
            for s in (-1, 1):
                k.face([(s * 6.15, 0, BAND), (s * 6.15, 1.1, BAND), (s * LOW[0][0], 1.1, 7.2), (s * LOW[0][0], 0, 7.2)][::s])
        with k.at(0, 0.3):
            with k.use(d.pane(k, "small")):
                k.wall(1, 1, (), outline=inner)
            if k.lod == 0:
                bars = [s8.box_poly(s * x - 0.03, TIE, s * x + 0.03, 8.8) for s in (-1, 1) for x in (0.0, 0.76, 1.52, 2.62, 3.3, 4.0, 4.7)] + [s8.box_poly(-5.2, z - 0.03, 5.2, z + 0.03) for z in (6.7, 7.75)]
                d.lattice(k, inner, inner.buffer(-0.05, join_style=2).difference(shapely.union_all(bars)), 0.0, 0.05, "frame", sides=False)
            with k.use("pink"):
                for x in (0.38, 1.14, 2.95, 3.65, 4.35):
                    for s in (-1, 1):
                        h = 8.8 if x < 2.4 else 8.8 - (x - 2.35) * 1.12
                        k.box(0.26, 0.3, h - TIE, s * x, -0.08, TIE)
            with k.use("carved" if k.lod == 0 else "pink"):
                for s in (-1, 1):
                    k.box(0.52, 0.5, 8.85 - TIE, s * 2.08, -0.1, TIE)
        with k.use("pink"):
            if k.lod == 0:
                for s in (-1, 1):                                      # blocks under the two pillars
                    k.box(0.62, 0.3, TIE - BAND + 0.12, s * 2.08, -0.02, BAND - 0.12, bottom=True)
                    k.box(0.4, 0.26, 0.2, s * 2.08, 0.02, BAND - 0.32, bottom=True)
                s8.strip(k, 9.9, 0, TIE - 0.02, 0.1, 0.08)
                edge = [(x, z - 0.12) for x, z in LOW] + [(-x, z - 0.12) for x, z in LOW[::-1]]
                q.moulding(k, edge, [(-0.12, 0.0), (-0.12, 0.1), (0.12, 0.16), (0.12, 0.0)])
        if k.lod == 0:
            with k.use("carved"):                                      # frieze of small animals under the coping
                line = [(x, z - 0.42) for x, z in LOW[1:]] + [(-x, z - 0.42) for x, z in LOW[:0:-1]]
                for a, b in zip(line[:-1], line[1:]):
                    a, b = np.array(a), np.array(b)
                    n = max(1, int(np.linalg.norm(b - a) / 0.62))
                    u = (b - a) / np.linalg.norm(b - a)
                    v = np.array([-u[1], u[0]])
                    for i in range(n):
                        m = a + (b - a) * (i + 0.5) / n
                        box = lambda w, h: Polygon([m + u * p * w + v * o * h for p, o in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).buffer(0)
                        with k.use("relief"):                          # sunk field with an animal that walks
                            s8.relief(k, box(0.25, 0.15).difference(box(0.205, 0.105)), 0.05)
                            q.oval(k, *(m + v * 0.02), 0.11, 0.045, 0.04, 6)
                            q.oval(k, *(m + u * 0.12 + v * 0.035), 0.045, 0.035, 0.035, 5)
                            for t in (-0.075, 0.07):
                                s8.relief(k, Polygon([m + u * (t + p * 0.014) + v * (o * 0.045 - 0.05) for p, o in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).buffer(0), 0.025)
        with k.use("letters"):
            for words, x in (("PARISI", -3.8), ("= NAGY =", 0), ("ÁRUHÁZ", 3.98)):
                q.text_on_wall(k, words, 0.42, x, BAND + 0.17, 0.05)


def balcony(k):
    """Bowed balcony with two figures and the house of the clock."""
    top, rail = 9.93, 10.95
    if k.lod == 2:
        with k.at(AX, Y), k.use("pink"):
            k.face([(-0.9, -0.15, top), (0.9, -0.15, top), (0.9, -0.15, 14.3), (0.46, -0.15, 14.8), (-0.46, -0.15, 14.8), (-0.9, -0.15, 14.3)])
            k.face([(-2.4, -0.55, top), (2.4, -0.55, top), (2.4, -0.55, rail), (-2.4, -0.55, rail)])
            with k.use("face"):
                k.face([(0.42 * math.cos(a), -0.22, 13.95 + 0.42 * math.sin(a)) for a in np.radians(np.arange(6) * 60)])
        return
    n = 13 if k.lod == 0 else 5
    bow = lambda t, deep: (1.78 * math.sin(t) / math.sin(0.9), -0.5 - deep * (math.cos(t) - math.cos(0.9)) / (1 - math.cos(0.9)))
    line = [bow(t, 0.62) for t in np.linspace(-0.9, 0.9, n + 1)]
    with k.at(AX, Y):
        with k.use("pink"):
            k.flat([(-2.45, 0.3), *[(x, y) for x, y in [(-2.45, -0.5), *line, (2.45, -0.5)]], (2.45, 0.3)], top)
            c = lambda p, f, z: (p[0] * f, -0.5 + (p[1] + 0.5) * f, z)
            rings = [(0.0, 8.72), (0.5, 8.84), (0.8, 9.1), (0.95, 9.45), (1.0, 9.78)] if k.lod == 0 else [(0.0, 8.72), (0.9, 9.3), (1.0, 9.78)]       # bowl that swells out of the wall
            s8.smooth(k, [c(p, f, z) for f, z in rings for p in line], [t for i in range(len(rings) - 1) for j in range(n) for t in ((i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1), (i * (n + 1) + j, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j))])
            for (a, b) in zip(line[:-1], line[1:]):                    # slab, foot and rail
                k.face([(*a, 9.78), (*b, 9.78), (*b, top), (*a, top)])
                for z0, z1 in ((rail - 0.18, rail), (top, top + 0.1)):
                    k.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)])
                    k.face([(b[0], b[1] + 0.26, z0), (a[0], a[1] + 0.26, z0), (a[0], a[1] + 0.26, z1), (b[0], b[1] + 0.26, z1)])
                    k.face([(*a, z1), (*b, z1), (b[0], b[1] + 0.26, z1), (a[0], a[1] + 0.26, z1)])
                    k.face([(a[0], a[1] + 0.26, z0), (b[0], b[1] + 0.26, z0), (*b, z0), (*a, z0)])
                if k.lod == 0:
                    with k.along(a, b) as w:                           # upright slab with a head of two steps
                        k.box(0.15, 0.17, rail - top - 0.4, w / 2, 0.13, top + 0.1); k.box(0.19, 0.2, 0.07, w / 2, 0.13, rail - 0.3, bottom=True); k.box(0.22, 0.23, 0.05, w / 2, 0.13, rail - 0.23, bottom=True)
            if k.lod == 1:
                for a, b in zip(line[:-1], line[1:]):
                    k.face([(*a, top), (*b, top), (*b, rail), (*a, rail)])
            for s in (-1, 1):                                          # pedestals and figures
                k.box(0.72, 0.8, rail - top + 0.42, s * 2.12, -0.15, top)
                k.box(0.8, 0.88, 0.1, s * 2.12, -0.15, rail + 0.42, bottom=True)
                if k.lod == 0:                                         # slanting notches on the front of the pedestal
                    with k.at(0, -0.55), k.use("relief"):
                        s8.relief(k, s8.box_poly(s * 2.12 - 0.25, top + 0.2, s * 2.12 + 0.25, rail + 0.3).difference(s8.box_poly(s * 2.12 - 0.2, top + 0.25, s * 2.12 + 0.2, rail + 0.25)), 0.03)
                        for i in range(4):
                            z = top + 0.34 + 0.22 * i
                            s8.relief(k, Polygon([(s * 2.12 - 0.17, z), (s * 2.12 + 0.17, z + s * 0.0 + 0.16), (s * 2.12 + 0.17, z + 0.25), (s * 2.12 - 0.17, z + 0.09)]), 0.025)
            face = Polygon([(-0.9, top), (0.9, top), (0.9, 14.3), (0.46, 14.8), (-0.46, 14.8), (-0.9, 14.3)])
            with k.at(0, 0.05):
                holes = [rect(-0.0, 11.4, 1.22, 1.62), rect(0, top, 1.0, 1.2)]
                k.wall(1, 1, holes, 0.2, outline=face, glass=d.pane(k, "small"))
                d.casement(k, holes[0], 0.2, "frame", (0.25, 0.5, 0.75), ((0.55, 0.03), (1.1, 0.05)), w=0.05, bar=0.03, out=0.05, sides=False)
                k.box(1.8, 0.3, 4.35, 0, 0.42, top)
                for s in (-1, 1):                                      # beams beside the house of the clock
                    for z in (12.55, 11.55) if k.lod == 0 else (12.55,):
                        k.box(0.95, 0.3, 0.3, s * 1.36, 0.15, z, bottom=True)
                if k.lod == 0:
                    q.moulding(k, [(-0.9, 14.3), (-0.46, 14.8), (0.46, 14.8), (0.9, 14.3)][::-1], [(-0.16, 0.0), (-0.14, 0.06), (0.0, 0.06), (0.0, -0.2)])
                    for s in (-1, 1):                                  # incised rays under the dial
                        for i in range(3):
                            k.beam((s * (0.5 + 0.1 * i), -0.005, 13.42 - 0.02 * i), (s * (0.78 + 0.02 * i), -0.005, 13.66 - 0.16 * i), 0.018, 0.014, caps=False)
            with k.at(0, 0.05):
                if k.lod == 0:
                    q.oval_ring(k, 0, 13.95, 0.5, 0.5, 0.05, 0.05, 18); q.oval_ring(k, 0, 13.95, 0.55, 0.55, 0.09, 0.1, 18)
            m = 18 if k.lod == 0 else 8
            with k.at(0, 0.02), k.use("face"):
                k.face([(0.5 * math.cos(a), 0, 13.95 + 0.5 * math.sin(a)) for a in np.radians(np.arange(m) * (360 / m))])
            if k.lod == 0:
                with k.at(0, 0.0), k.use("dark"):
                    def stroke(a, o, r0, r1, w):                       # narrow field along a ray at the angle a (clockwise from the top), o metres beside it
                        c, t = math.sin(a), math.cos(a)
                        k.face([(c * r0 + t * (o - w), 0, 13.95 + t * r0 - c * (o - w)), (c * r0 + t * (o + w), 0, 13.95 + t * r0 - c * (o + w)), (c * r1 + t * (o + w), 0, 13.95 + t * r1 - c * (o + w)), (c * r1 + t * (o - w), 0, 13.95 + t * r1 - c * (o - w))][::-1])
                    for hour, strokes in enumerate((4, 1, 2, 3, 3, 2, 3, 4, 5, 3, 2, 3)):                # XII I II III IV V VI VII VIII IX X XI: number of their strokes
                        for i in range(strokes):
                            stroke(math.radians(30 * hour), (i - (strokes - 1) / 2) * 0.026, 0.33, 0.44, 0.0075)
                    stroke(math.radians(61), 0.0, -0.1, 0.38, 0.016); stroke(math.radians(5), 0.0, -0.08, 0.26, 0.022)
                    q.oval(k, 0, 13.95, 0.045, 0.045, 0.02, 7); q.oval(k, 0.18 * math.sin(math.radians(5)), 13.95 + 0.18, 0.042, 0.05, 0.012, 7); q.oval(k, 0.27 * math.sin(math.radians(61)), 13.95 + 0.27 * math.cos(math.radians(61)), 0.034, 0.034, 0.012, 7)
        for s in (-1, 1):
            figure(k, s * 2.12, -0.15, rail + 0.52, s)


SMITH = [*d.head(0.0, -0.03, 1.66, turn=38, bun=False, beard=True), *d.CHEST, *d.robe(0.0, 0.03, knee=-0.1, wide=0.24, folds=8), (-0.1, -0.2, 0.035, 0.05, 0.12, 0.045), (0.14, -0.2, 0.035, 0.05, 0.12, 0.045),          # craftsman in a long apron, one hand at the breast
         *d.limb((-0.2, 0.0, 1.42, 0.065), (-0.31, -0.05, 1.16, 0.055), (-0.12, -0.19, 1.24, 0.042), (-0.07, -0.19, 1.28, 0.038)), *d.limb((0.2, 0.0, 1.42, 0.065), (0.3, -0.03, 1.14, 0.055), (0.06, -0.19, 1.1, 0.045)),
         *d.limb((-0.17, -0.1, 1.0, 0.045), (0.17, -0.1, 1.0, 0.045)), *d.limb((0.26, 0.05, 0.05, 0.1), (0.25, 0.05, 0.55, 0.05))]
TRADER = [*d.head(0.0, -0.03, 1.66, turn=-32, bun=False), *d.CHEST, (0, 0, 0.9, 0.17, 0.12, 0.1), *d.limb((-0.08, -0.02, 0.88, 0.1), (-0.12, -0.12, 0.5, 0.072), (-0.1, -0.03, 0.1, 0.052)), *d.limb((0.08, 0.0, 0.88, 0.1), (0.09, -0.02, 0.5, 0.07), (0.07, 0.02, 0.1, 0.052)),
          (-0.11, -0.1, 0.04, 0.05, 0.11, 0.045), (0.08, -0.06, 0.04, 0.05, 0.11, 0.045),                                                                     # young man with a cloth from the shoulder to the ground
          *d.limb((-0.2, 0.0, 1.42, 0.06), (-0.31, -0.03, 1.16, 0.05), (-0.09, -0.19, 1.14, 0.04)), *d.limb((0.2, 0.0, 1.42, 0.06), (0.32, -0.02, 1.2, 0.05), (0.1, -0.19, 1.32, 0.04)),
          *d.limb((0.2, 0.06, 1.44, 0.06), (0.26, 0.03, 0.95, 0.075), (0.28, 0.04, 0.45, 0.085), (0.3, 0.05, 0.05, 0.11)), *d.limb((0.15, 0.08, 1.35, 0.05), (0.17, 0.06, 0.7, 0.07), (0.18, 0.06, 0.05, 0.1)), *d.limb((0.3, -0.06, 1.1, 0.03), (0.33, -0.06, 0.5, 0.035), (0.37, -0.06, 0.05, 0.04))]


def figure(k, x, y, z, side):
    """The two figures of stone beside the clock, 2.3 m high on a low block: craftsman on the left, trader on the right."""
    with k.use("figure"):
        k.box(0.62, 0.62, 0.12, x, y, z)
        d.person(k, SMITH if side < 0 else TRADER, 2.3, x, y + 0.02, z + 0.12, yaw=4 * side, tris=1300 if k.lod == 0 else 160, res=0.026 if k.lod == 0 else 0.06, smooth=0.3)


def porch(k):
    """Open space before the glass wall of the shop: walls of black granite, corbels at the sides, five lanterns."""
    edge = [(6.0, -1.5), (6.0, 2.9), (5.78, 2.95), (5.78, 3.7), (5.5, 3.75), (5.5, 4.5), (5.2, 4.55), (5.2, BAND)]
    hole = both(edge)
    deep = 4.0
    shell = s8.box_poly(-W, -1.5, W, BAND)
    if k.lod == 2:
        with k.at(AX, Y):
            with k.use("rough"):
                k.face([(-W, 0, -1.5), (W, 0, -1.5), (W, 0, BAND), (-W, 0, BAND)])
            with k.use("dark"):
                g7.plane(k, both([(6.0, -1.5), (6.0, 2.9), (5.2, BAND)]), -0.08)
            with k.use("bronze"):
                for s in (-1, 1):
                    a, b = sorted((s * 6.3, s * W))
                    k.face([(a, -0.1, -1.5), (b, -0.1, -1.5), (b, -0.1, 3.5), (a, -0.1, 3.5)])
            q.panes(k, [(s * SIDE, 0.0, 2.3, 3.2) for s in (-1, 1)], -0.18, "shop")
        return
    door = lambda s: s8.box_poly(s * 9.03 - 1.16, -1.6, s * 9.03 + 1.16, 3.5)
    with k.at(AX, Y):
        with k.use("rough"):
            wall_plate(k, shell, [(hole, "open"), *((door(s), "open") for s in (-1, 1))], 0.5, reveal="pink")
        for s in (-1, 1):
            shop(k, s)
        # room of the porch
        with k.use("granite"):
            for s in (-1, 1):
                k.face([(s * 6.0, 0.5, -1.0), (s * 6.0, deep, -1.0), (s * 6.0, deep, BAND), (s * 6.0, 0.5, BAND)][::-s])
        with k.use("dark"):
            k.flat(s8.box_poly(-6.2, 0.45, 6.2, deep), BAND, up=False)
        with k.use("floor"):
            k.flat(s8.box_poly(-6.1, -0.02, 6.1, deep), 0.09)
            k.face([(-6.0, -0.02, -1.5), (6.0, -0.02, -1.5), (6.0, -0.02, 0.09), (-6.0, -0.02, 0.09)])
        with k.at(0, deep):
            with k.use("shop"):
                k.wall(1, 1, (), outline=s8.box_poly(-6.0, 0.0, 6.0, BAND))
            if k.lod == 0:
                with k.use("oak"):
                    for x in (-4.6, -3.1, -1.7, -0.85, 0.0, 0.85, 1.7, 3.1, 4.6):
                        k.box(0.09, 0.16, BAND - 0.09 if abs(x) not in (0.0, 0.85) else 2.65, x, -0.06, 0.09)
                    k.box(3.4, 0.2, 0.12, 0, -0.06, 2.7, bottom=True)
        if k.lod == 0:                                                 # show cases on the side walls
            for s in (-1, 1):
                with k.along((s * 6.0, 2.6 - s * 0.7), (s * 6.0, 2.6 + s * 0.7)) as L:
                    with k.use("oak"):
                        k.box(L, 0.12, 2.3, L / 2, -0.04, 0.5, bottom=True)
                    with k.use("case"):
                        k.face([(0.1, -0.11, 0.62), (L - 0.1, -0.11, 0.62), (L - 0.1, -0.11, 2.7), (0.1, -0.11, 2.7)])
        for x in (-3.65, -2.08, 0.0, 2.08, 3.65):
            lantern(k, x, -0.2, BAND - 0.1)
        for s in (-1, 1):
            for x in (6.9, 8.97, 10.95):
                lantern(k, s * x, -0.42, 4.72, arm=True)


def lantern(k, x, y, z, arm=False):
    """Eight-sided tube of brass, 0.72 m long; the light comes through the holes of its lower half."""
    n = 8 if k.lod == 0 else 5
    with k.nocollide():
        with k.use("brass"):
            k.lathe([(0.13, z - 0.4), (0.13, z - 0.02), (0.1, z), (0.0, z)], n, x, y, crease=20)
        with k.use("lantern"):
            k.lathe([(0.0, z - 0.72), (0.125, z - 0.72), (0.125, z - 0.4)], n, x, y, crease=20)
        if k.lod == 0:
            with k.use("dark"):                                        # the holes, drawn as small dark leaves between the brass
                for j in range(3):
                    for i in range(8):
                        a = math.radians(45 * i + 22.5 * (j % 2))
                        c, t, r = math.cos(a), math.sin(a), 0.128 if j % 2 else 0.124
                        k.face([(x + r * c - 0.022 * t, y + r * t + 0.022 * c, z - 0.66 + 0.1 * j), (x + r * c, y + r * t, z - 0.7 + 0.1 * j), (x + r * c + 0.022 * t, y + r * t - 0.022 * c, z - 0.66 + 0.1 * j), (x + r * c, y + r * t, z - 0.62 + 0.1 * j)][::-1])
            with k.use("iron"):
                if arm:
                    k.box(0.06, -y + 0.1, 0.06, x, y / 2 - 0.03, z + 0.03, bottom=True); k.box(0.16, 0.08, 0.3, x, -0.04, z - 0.1, bottom=True)
                else:
                    k.box(0.04, 0.04, 0.2, x, y, z)
    if arm and abs(x) in (8.97,) or not arm and abs(x) in (0.0, 3.65):
        k.lamp(x, y - 0.1, z - 0.95, 6.0)


def shop(k, s):
    """Front of the shop in a wing: golden brown glazed tiles with a stepped upper edge, door with two leaves of oak in the middle, show cases on both sides."""
    for a, b in ((6.33, 7.87), (10.19, W)):
        a, b = sorted((s * a, s * b))
        with k.use("bronze"):
            k.box(b - a, 0.22, 4.5, (a + b) / 2, 0.0, -1.5)
            if k.lod == 0:
                n, w = 9, (b - a) / 9
                for i in range(n):                                     # steps of the upper edge
                    h = (0.16, 0.34, 0.34, 0.5, 0.5, 0.5, 0.34, 0.34, 0.16)[i]
                    k.box(w, 0.22 + 0.06 * (h > 0.4), h, a + w * (i + 0.5), 0.0, 3.0)
                k.box(b - a, 0.3, 0.07, (a + b) / 2, 0.0, 2.93, bottom=True)
            else:
                k.box(b - a, 0.22, 0.4, (a + b) / 2, 0.0, 3.0)
        with k.use("granite"):
            k.box(b - a + 0.02, 0.26, 1.72, (a + b) / 2, 0.0, -1.5)
    with k.at(s * 9.03, 0.45):
        with k.use("shop"):
            k.wall(1, 1, (), outline=s8.box_poly(-1.16, 0.0, 1.16, 3.5))
        frame = s8.box_poly(-1.16, 0.06, 1.16, 3.5)
        d.lattice(k, frame, shapely.union_all([s8.box_poly(x0, 0.3, x1, 2.55) for x0, x1 in ((-1.0, -0.62), (-0.5, -0.1), (0.1, 0.5), (0.62, 1.0))] + [s8.box_poly(x0, 2.68, x1, 3.4) for x0, x1 in ((-1.0, -0.1), (0.1, 1.0))]), 0.0, 0.1, "oak")
        with k.use("granite"):
            k.box(2.3, 0.5, 1.56, 0, -0.2, -1.5)
    for a, b in ((6.5, 7.72), (10.4, 11.5)):
        a, b = sorted((s * a, s * b))
        with k.use("oak"):
            k.box(b - a, 0.24, 2.6, (a + b) / 2, -0.13, 0.22, bottom=True)
            if k.lod == 0:
                k.box(b - a + 0.1, 0.32, 0.07, (a + b) / 2, -0.13, 2.82, bottom=True)
        with k.use("case"):
            k.face([(a + 0.12, -0.26, 0.36), (b - 0.12, -0.26, 0.36), (b - 0.12, -0.26, 2.68), (a + 0.12, -0.26, 2.68)])


# ---- upper floor and roof behind the gable ------------------------------------------------------------------------------------------------------

def crown(k):
    """Walls with small windows beside the gable, cornice with teeth, steep slate roof with four great roof lights, railing of the roof garden."""
    yb = Y + 0.6
    with k.at(AX, yb):
        for s in (-1, 1):
            a, b = sorted((s * 1.0, s * W))
            body = s8.box_poly(a, 19.6, b, EAVE - 0.5)
            ops = [rect(s * x, z, 0.92, 1.8) for x in (6.78, 8.3, 9.85) for z in (20.4, 22.6) if not (x < 7 and z < 21)]
            with k.use("stone" if k.lod == 2 else "smooth"):
                k.wall(1, 1, ops if k.lod < 2 else (), 0.25, outline=body, glass=d.pane(k, "small"))
                for o in ops:
                    d.casement(k, o, 0.25, "frame", (0.5,), ((0.6, 0.03), (1.2, 0.05)), w=0.07, bar=0.05, out=0.06, sides=False)
                if k.lod < 2:
                    for x in (7.54, 9.08, 10.75):
                        k.box(0.42, 0.26, 4.1, s * x, -0.05, 20.35)
            if k.lod == 2:
                q.panes(k, [(s * x, 22.3 if x < 7 else 20.5, 0.9, 2.0 if x < 7 else 3.8) for x in (6.9, 8.3, 9.85)], -0.08, "small_far")
            if k.lod == 0:
                with k.use("smooth"):
                    for i in range(14):                                # teeth under the cornice
                        k.box(0.22, 0.22, 0.32, s * (4.9 + 0.5 * i), -0.08, 24.95, bottom=True)
            a, b = sorted((s * 4.5, s * W))                            # the gable hides the rest
            with k.use("smooth"), q.keep(k):
                k.sweep([(-0.05, EAVE - 0.75), (0.12, EAVE - 0.7), (0.3, EAVE - 0.45), (0.5, EAVE - 0.42), (0.5, EAVE - 0.3)] if k.lod < 2 else [(-0.05, EAVE - 0.75), (0.5, EAVE - 0.3)], [(a, 0), (b, 0)], caps=True)
            with k.use("sheet"), q.keep(k):
                k.sweep([(0.5, EAVE - 0.3), (0.62, EAVE - 0.26), (0.62, EAVE), (0.4, EAVE + 0.1)] if k.lod < 2 else [(0.5, EAVE - 0.3), (0.55, EAVE + 0.05)], [(a, 0), (b, 0)], caps=True)
    y0, y1 = Y + 0.15, RIDGE_Y
    a, b = AX - W, AX + W
    with k.use("slate"):
        k.face([(a, y0, EAVE), (b, y0, EAVE), (b, y1, RIDGE), (a, y1, RIDGE)])
    at = lambda z: y0 + (y1 - y0) * (z - EAVE) / (RIDGE - EAVE) - 0.12
    with k.use("skylight"):
        for s in (-1, 1):
            for u in (5.75, 8.0):
                p, o = sorted((AX + s * u, AX + s * (u + 2.1)))
                k.face([(p, at(27.0), 27.05), (o, at(27.0), 27.05), (o, at(31.2), 31.25), (p, at(31.2), 31.25)])
    with k.use("sheet"), q.keep(k):
        k.box(2 * W, 0.4, 0.22, AX, y1 + 0.1, RIDGE - 0.1, bottom=True)
        if k.lod < 2:
            for x in (a, b):                                           # edges of the roof
                k.tube([(x, y0, EAVE + 0.05), (x, y1, RIDGE + 0.05)], 0.12, 4)
    if k.lod == 0:
        with k.use("iron"):
            k.fence([(a + 0.1, y1 + 0.2), (b - 0.1, y1 + 0.2)], 1.05, RIDGE + 0.1, step=0.45, post=2.6)
    rng = np.random.default_rng(39)
    count = 30 if k.lod == 0 else 8 if k.lod == 1 else 0
    for i in range(count):                                             # plants of the roof garden behind the railing
        x = a + 0.7 + (2 * W - 1.4) * (i + rng.uniform(0.2, 0.8)) / count
        r, h = rng.uniform(0.22, 0.5), rng.uniform(0.5, 1.15)
        with k.use("green" if i % 3 else "leaves"):
            k.lathe([(0.0, RIDGE + 0.15), (r * 0.8, RIDGE + 0.2 + h * 0.25), (r, RIDGE + 0.2 + h * 0.6), (0.0, RIDGE + 0.25 + h)], 5, x, y1 + rng.uniform(0.5, 1.1), crease=50)
    if k.lod < 2:
        with k.use("chimney"):                                         # red stair house on the terrace
            k.box(3.4, 2.4, 2.5, AX + 8.4, y1 + 3.4, RIDGE - 0.5)
        with k.use("iron"), k.nocollide():                             # two thin rods at the ends of the roof
            for x in (a + 0.25, b - 0.25):
                k.beam((x, y1 + 0.3, RIDGE), (x, y1 + 0.3, RIDGE + 6.0), 0.05 if k.lod == 0 else 0.09)


# ---- behind -----------------------------------------------------------------------------------------------------------------------------------

def behind(k):
    """Body of the house: roof garden round a yard, lower part, and the old casino in Paulay Ede utca."""
    L, R = AX - W, AX + W
    top = RIDGE - 0.6
    yard = [(4.69, -12.28), (-4.47, -12.24), (-4.45, -0.58), (4.7, -0.62)]
    with k.use("plaster"):
        for x, turn, end in ((L, 1, 27.42), (R, -1, 26.38)):           # walls to both neighbours
            p = [(x, Y, -1.5), (x, Y, 19.9), (x, Y + 0.6, 19.9), (x, Y + 0.6, EAVE - 0.3), (x, Y + 0.15, EAVE), (x, RIDGE_Y, RIDGE), (x, RIDGE_Y + 0.4, top), (x, 6.0, top), (x, 6.0, 25.0), (x, 13.0, 25.0), (x, 13.0, 19.6), (x, end, 19.6), (x, end, -1.5)]
            k.face(p[::turn])
        k.face([(R, RIDGE_Y + 0.4, top), (L, RIDGE_Y + 0.4, top), (L, RIDGE_Y + 0.4, RIDGE), (R, RIDGE_Y + 0.4, RIDGE)])
        k.face([(R, 6.0, 24.9), (L, 6.0, 24.9), (L, 6.0, top), (R, 6.0, top)])
        k.face([(R, 13.0, 19.5), (L, 13.0, 19.5), (L, 13.0, 25.0), (R, 13.0, 25.0)])
        for a, b in zip(yard, yard[1:] + yard[:1]):
            q.yard_wall(k, a, b, 3.0, top, [5.0, 9.0, 13.0, 17.0, 21.0, 25.0], 2.6, 1.3, 2.2, "plaster")
    with k.use("terrace"):
        body = Polygon([(L, RIDGE_Y + 0.4), (R, RIDGE_Y + 0.4), (R, 6.0), (L, 6.0)]).difference(Polygon(yard))
        k.flat(body, top)
        k.flat(Polygon(yard), 3.0)
        k.flat(s8.box_poly(L, 6.0, R, 13.0), 25.0)
        k.flat(Polygon([(L, 13.0), (R, 13.0), (R, 26.38), (L, 27.42)]), 19.6)
    if k.lod < 2:                                                      # stair house and lifts on the roof garden, glass roof of the great hall
        with k.use("plaster"):
            k.box(5.0, 4.0, 2.8, 7.4, -9.0, top)
            k.box(3.4, 3.0, 2.4, -8.6, 1.5, top)
    with k.use("skylight"):
        n = 8 if k.lod == 0 else 4
        ts = np.linspace(0, math.pi, n + 1)
        for a, b in zip(ts[:-1], ts[1:]):
            y = lambda t: 19.4 - 5.0 * math.cos(t)
            z = lambda t: 19.6 + 2.1 * math.sin(t)
            k.face([(-7.5, y(a), z(a)), (-7.5, y(b), z(b)), (7.5, y(b), z(b)), (7.5, y(a), z(a))][::-1])
    with k.use("terrace"):
        for x, s in ((-7.5, -1), (7.5, 1)):
            k.face([(x, 19.4 - 5.0 * math.cos(t), 19.6 + 2.1 * math.sin(t)) for t in np.linspace(0, math.pi, 7)][::-s])


def back_front(k):
    """Front of the old casino in Paulay Ede utca: five axes with arched windows, small square windows with reliefs above them, pilasters, cornice. Only details are known from a photograph."""
    a, b = (AX + W, 26.38), (AX - W, 27.42)
    with k.along(a, b) as L:
        step = L / 5
        xs = [step * (i + 0.5) for i in range(5)]
        n = 9 if k.lod == 0 else 5 if k.lod == 1 else 3
        ops = [*(arched(x, 6.5, 2.4, 4.6, n=n) for x in xs), *(rect(x, 12.75, 1.15, 1.0) for x in xs), *(rect(x, -1.6, 2.1, 5.3, "door" if i == 2 else "window") for i, x in enumerate(xs))]
        with k.use("back"):
            if k.lod == 2:
                k.wall(L, 21.1, (), 0, 0, -1.5)
                q.panes(k, [*((x, 6.5, 2.2, 4.3) for x in xs), *((x, 12.75, 1.15, 1.0) for x in xs), *((x, 0.4, 2.1, 3.2) for x in xs)], -0.08, "small_far")
                with q.keep(k):
                    k.sweep([(0.0, 15.2), (0.7, 16.7), (-0.4, 16.8)], [(0, 0), (L, 0)])
                return
            k.wall(L, 21.1, ops, 0.35, 0, -1.5, glass="small_far", door="bronze")
            with q.keep(k):
                k.sweep([(0, 15.15), (0.12, 15.2), (0.12, 15.75), (0.3, 15.95), (0.62, 16.15), (0.7, 16.4), (0.7, 16.55), (-0.3, 16.75)], [(0, 0), (L, 0)], caps=True)
                k.sweep([(0, 5.35), (0.2, 5.45), (0.24, 5.7), (0.0, 5.8)], [(0, 0), (L, 0)], caps=True)
                k.sweep([(0, 11.75), (0.14, 11.82), (0.16, 12.05), (0.0, 12.12)], [(0, 0), (L, 0)], caps=True)
            for i in range(6):
                s8.block(k, np.clip(step * i, 0.36, L - 0.36) - 0.34, np.clip(step * i, 0.36, L - 0.36) + 0.34, 5.8, 15.2, 0.14)
            if k.lod == 0:
                for x in xs:
                    arch = Polygon(q.arch_line(x, 9.8, 9.9, 1.5, n)).difference(Polygon(q.arch_line(x, 9.0, 9.9, 1.2, n)))
                    s8.relief(k, arch, 0.1)
                    q.oval(k, x, 11.35, 0.24, 0.32, 0.25, 8)
                    s8.relief(k, s8.box_poly(x - 0.78, 12.55, x + 0.78, 13.95).difference(s8.box_poly(x - 0.575, 12.75, x + 0.575, 13.75)), 0.1)
                    for s in (-1, 1):                                  # figures beside the small windows
                        q.oval(k, x + s * 1.15, 13.35, 0.2, 0.5, 0.12, 7)
                        q.oval(k, x + s * 1.1, 14.0, 0.13, 0.15, 0.12, 6)
                        q.swag(k, x + s * 0.75, x + s * 1.55, 12.8, 0.28, 0.12)
                s8.dentils(k, [(0.1, 0), (L - 0.1, 0)], 0.32, 0.17, 0.26, 0.16, 15.78)


def build(k):
    materials(k)
    gable(k)
    small_gable(k)
    balcony(k)
    porch(k)
    crown(k)
    behind(k)
    back_front(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("parizsi_nagyaruhaz", build, e=E, n=N, front=FRONT, replaces=["r20573252"], rays=(56, 32, 24),
                  info={"name": "Párisi Nagy Áruház", "name_en": "Paris Department Store", "year": 1911, "architect": "Zsigmond Sziklai"})
