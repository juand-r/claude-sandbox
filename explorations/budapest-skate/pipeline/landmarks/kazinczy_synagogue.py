"""Orthodox synagogue, Kazinczy utca 29-31 (Bela and Sandor Loffler, 1913).

Origin: middle of the hall; -y looks to Kazinczy utca (south-west); z = 0 is the terrain at the origin.
The street bends here. The front stands back in the bend between two low wings with rounded corners; steps of red marble lead up between them.
Measured with three fitted cameras (photographs of 2017, 2024 and 2025) that share all heights; scale: eye 1.65 m over the street, platform of four steps 0.6 m, a woman at the door 1.66 m. Errors 1 to 8 pixels.
The width of the front comes out as 23.7 m, not the 20.3 m of the map; the aerial photograph agrees (front block about 24 m, hall 19 m). The wings stand on the street line of the map.
Guessed: the slope of the roof, the walls towards the courtyards (yellow plaster and tall arched windows are seen in a photograph of the back of 2015).
The tall brick bay to the left of the front stands on the map piece of the neighbour (w259153145), who stays as he is: the bay stands 0.34 m before his wall and covers 3.6 m of it. Measured with a fourth
camera (photograph "(3)" of 2017, errors 1 to 9 pixels; the balcony rail, 1.05 m high, gives the scale). In places_own.json the cornice of this neighbour is kept flat enough to end behind the bay.
The right bay stands in the gap of the map between the synagogue and the university.

    python landmarks/kazinczy_synagogue.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect, arched
from kit.kit import preview
from landmarks import shared_group8 as s8
from landmarks import shared_known_quarter as q
from landmarks import shared_known_quarter_detail as d

E, N, FRONT = 1677.2, 73.2, 228.4
YF, YB = -9.6, -4.7                            # plane of the main front, back of the front block
XL, XR, CX = -12.0, 12.1, 0.24                 # ends of the front, its middle axis
PLATFORM, PLINTH = 0.6, 3.85                   # floor before the doors, top of the travertine
FRIEZE, TOP = 19.1, 21.15                      # lower and upper edge of the ceramic frieze
S = lambda x: -17.2 + 0.319 * (x + 12.3)       # street line
BRICK = (0.27, 0.078)


def materials(k):
    k.material("brick", "#a67250", pattern="brick", size=BRICK, color2="#b0957a", color3="#a07c7c", vary=0.17, line=0.009, rough=0.7)            # ochre and red brown, a quarter of the bricks with a lilac glaze
    k.material("travertine", "#aea497", pattern="ashlar", size=(1.35, 0.62), color2="#877c6f", color3="#968a78", vary=0.13, line=0.01, rough=0.7)
    k.material("stone", "#b0a594", vary=0.09, rough=0.7)
    k.material("beige", "#a8987f", rough=0.6, vary=0.12)
    k.material("blush", "#9d7a69", rough=0.6, vary=0.12)
    k.material("rose", "#874a3f", rough=0.5, vary=0.12)
    k.material("slate", "#53544f", rough=0.5, vary=0.1)
    k.material("letters", "#525c63", rough=0.9)                          # dull, or the sun makes them as bright as the band
    k.material("frieze", "#a3937a", pattern="bands", size=(0.5, 0.085), color2="#8d7766", rough=0.6, vary=0.08)
    k.material("glass", "#28323c", rough=0.12, kind="window", pattern="panes", size=(0.17, 0.17), color2="#7f8687", line=0.016, lit=0.35)
    k.material("blue", "#2c3f6e", rough=0.12, kind="window", pattern="panes", size=(0.15, 0.15), color2="#8b9297", line=0.02, lit=0.5, inside="plain")
    k.material("fan", "#3f4b47", rough=0.2, kind="window", pattern="panes", size=(0.12, 0.12), color2="#aeb1a6", line=0.014, lit=0.6)
    k.material("violet", "#37377a", rough=0.15, vary=0.15)
    k.material("amber", "#6d4526", rough=0.15, vary=0.15)
    k.material("leaf", "#31564a", rough=0.15, vary=0.15)
    k.material("shutter", "#62686b", rough=0.5, pattern="diamond", size=(0.09, 0.09), color2="#565c5f", color3="#7c8285", vary=0.05)
    k.material("door", "#56625c", rough=0.45, metal=0.2, vary=0.06)
    k.material("steel", "#8b958f", rough=0.5, metal=0.2)
    k.material("lead", "#c9cbc2", rough=0.6)
    k.material("steps", "#8c5f54", rough=0.6, pattern="paving", size=(1.1, 0.6), color2="#6b5048", vary=0.12, line=0.008)
    k.material("plaster", "#b8a380", vary=0.08)
    k.material("metal", "#a3acae", rough=0.55, metal=0.2, pattern="seams", size=(0.6, 3.0), vary=0.05, line=0.02)
    k.material("roof", "#8c8a83", rough=0.95, vary=0.1)
    k.material("skylight", "#27333b", rough=0.1, kind="glass")
    k.material("iron", "#23302c", rough=0.5, metal=0.3)
    k.material("lantern", "#ffe9c0", kind="light", lit=0.9)
    k.material("points", "#a8977c", pattern="diamond", size=(0.07, 0.07), color2="#7d6a55", color3="#b5a68c", rough=0.7, vary=0.05)
    k.material("bronze", "#5f594e", rough=0.5, metal=0.2)
    k.material("wood", "#6a4028", rough=0.55, vary=0.1)
    k.material("shopglass", "#2b3034", rough=0.1, kind="window", lit=0.8, inside="hall", **d.NO_BARS)


# ---- main front --------------------------------------------------------------------------------------------------------------------------

def front(k):
    n = k.seg(18, 8)
    gate = Polygon(q.arch_line(CX, PLATFORM, 3.82, 1.78, n))
    sides = [rect(CX + s * 3.12, PLATFORM, 1.25, 2.65, "door") for s in (-1, 1)]
    low = [rect(CX + s * o, 7.5, 1.06, 2.0) for s in (-1, 1) for o in (1.58, 3.12)]
    high = [arched(CX + o, 11.35, 1.1, 3.1, n=10 if k.lod < 2 else 3) for o in (-3.14, -1.57, 0, 1.57, 3.14)]
    eye = (shapely.Point(CX, 17.0).buffer(0.9, quad_segs=5 if k.lod < 2 else 2), "blue" if k.lod == 0 else "window")
    lone = [rect(CX + s * 8.15, 11.32, 1.0, 2.2) for s in (-1, 1)] + [rect(CX + s * 8.1, 7.4, 1.0, 2.2) for s in (-1, 1)] + [rect(CX + s * 5.75, 6.55, 0.8, 0.95) for s in (-1, 1)]
    with k.at(0, YF):
        with k.use("travertine"):
            k.wall(1, 1, [(gate, "open"), *sides], 0.5, outline=s8.box_poly(-4.6, -1.5, 5.2, PLINTH), door="door")
        brick = s8.box_poly(XL, 0, XR, FRIEZE).difference(s8.box_poly(-4.6, -1, 5.2, PLINTH))
        if k.lod == 2:
            with k.use("brick"):
                k.wall(1, 1, [(gate, "open"), *low, *high, eye, *lone], 0.26, outline=brick, back=0.5)
        else:                                                          # in pieces, or dark wedges run across the wall from the corners behind the ornaments and the wings
            groups = [(Polygon(q.arch_line(CX, PLINTH - 0.02, 3.86, 2.5, n)), [(gate, "open")]),
                      (s8.box_poly(CX - 5.15, 7.32, CX + 5.15, 9.96).union(s8.box_poly(CX - 1.0, 9.9, CX + 1.0, 10.5)), low),
                      (s8.box_poly(CX - 4.4, 11.08, CX + 4.4, 15.0), high), (shapely.Point(CX, 17.0).buffer(1.26, quad_segs=5), [eye])]
            groups += [(s8.box_poly(o[0].bounds[0] - 0.18, o[0].bounds[1], o[0].bounds[2] + 0.18, o[0].bounds[3] + 0.2), [o]) for o in lone]
            hidden = [s8.box_poly(XL, 0, -4.23, 6.5), s8.box_poly(4.9, 0, XR, 6.5), s8.box_poly(XL, 0, XR, PLINTH), s8.box_poly(XL, FRIEZE - 0.02, XR, FRIEZE)]      # wings, plinth, frieze
            if k.lod == 0:
                d.calm_wall(k, brick, groups, hidden, "brick", 0.26, top=0.5, foot=0.0, more=(PLINTH + 0.3, 6.5, 6.9, 10.2, 15.3))
            else:
                q.pieced_wall(k, brick, groups, hidden, "brick", 0.26, reveal=None, back=0.5)
        portal(k, gate, sides)
        lower_row(k)
        upper_row(k)
        with k.use("stone"):
            for o, _ in lone:
                x0, z0, x1, z1 = o.bounds
                s8.strip(k, x1 - x0 + 0.36, (x0 + x1) / 2, z1, 0.2, 0.1, ((0, 0), (1, 0.02), (1, 1)))
        frieze(k)


def portal(k, gate, sides):
    n = k.seg(18, 8)
    with k.use("stone"):                                               # smooth ring of travertine round the arch
        ring = Polygon(q.arch_line(CX, PLINTH - 0.02, 3.86, 2.5, n)).difference(gate)
        s8.relief(k, ring.buffer(0), 0.05)
        if k.lod < 2:                                                  # rest of the reveal behind the brick
            line = q.arch_line(CX, PLATFORM, 3.82, 1.78, n)
            for a, b in zip(line[:-1], line[1:]):
                k.face([(a[0], 0.2, a[1]), (b[0], 0.2, b[1]), (b[0], 0.5, b[1]), (a[0], 0.5, a[1])])
    with k.at(0, 0.5 if k.lod < 2 else 0.0):
        with k.use("door"):
            k.wall(1, 1, [(gate.intersection(s8.box_poly(-9, 3.9, 9, 9)).buffer(-0.07), "window")], 0.05, outline=gate, glass="fan")
            if k.lod == 0:
                for s in (-1, 1):                                      # two leaves with rows of raised key pattern
                    s8.block(k, CX + s * 0.88 - 0.84, CX + s * 0.88 + 0.84, 0.7, 3.24, 0.05)
                    for i in range(3):
                        for j in range(4):
                            keys(k, CX + s * 0.88 - 0.53 + 0.53 * i, 1.3 + 0.5 * j, 0.46, 0.42, -0.05, s)
                    d.beads(k, [(CX + s * 0.88 - 0.78, 0.86), (CX + s * 0.88 + 0.78, 0.86)], 0.17, 0.11, 0.03, y=-0.05, n=6)
                    k.box(0.05, 0.06, 1.3, CX + s * 0.09, -0.13, 1.3, bottom=True)
        if k.lod == 0:
            for i in range(21):                                        # border of coloured glass round the fan
                a0, a1 = math.pi * (i + 0.12) / 21, math.pi * (i + 0.88) / 21
                with k.use(("violet", "amber", "violet", "leaf")[i % 4]):
                    k.face([(CX + r * math.cos(a), -0.03, 3.92 + r * math.sin(a)) for r, a in ((1.47, a0), (1.66, a0), (1.66, a1), (1.47, a1))])
            for i in range(12):
                with k.use("violet" if i % 2 else "amber"):
                    a0, a1 = math.pi * (i + 0.1) / 12, math.pi * (i + 0.9) / 12
                    k.face([(CX + r * math.cos(a), -0.03, 3.92 + r * math.sin(a)) for r, a in ((0.38, a0), (0.6, a0), (0.6, a1), (0.38, a1))])
            with k.use("rose"):
                q.oval(k, CX, 3.98, 0.24, 0.24, 0.04, 9, y=-0.02)
            for s in (-1, 1):
                for i in range(5):
                    with k.use("violet" if i % 2 else "amber"):
                        s8.block(k, CX + s * (0.48 + 0.24 * i) - 0.05, CX + s * (0.48 + 0.24 * i) + 0.05, 3.5, 3.64, 0.01, y=-0.04)
            with k.use("lead"):                                        # fan of the round window, band with the star of David
                for a in np.linspace(15, 165, 11):
                    c, t = math.cos(math.radians(a)), math.sin(math.radians(a))
                    k.beam((CX + 0.35 * c, -0.02, 3.92 + 0.35 * t), (CX + 1.66 * c, -0.02, 3.92 + 1.66 * t), 0.03, 0.03, caps=False)
                for r in (0.35, 0.75, 1.1, 1.42):
                    k.tube([(CX + r * math.cos(a), -0.02, 3.92 + r * math.sin(a)) for a in np.linspace(0, math.pi, 13)], 0.016, 3, caps=False)
                for z in (3.3, 3.84):
                    k.box(3.5, 0.06, 0.05, CX, -0.03, z, bottom=True)
                for a in (90, 270):
                    p = [(CX + 0.24 * math.cos(math.radians(a + 120 * i)), -0.05, 3.58 + 0.24 * math.sin(math.radians(a + 120 * i))) for i in range(4)]
                    for u, v in zip(p[:-1], p[1:]):
                        k.beam(u, v, 0.04, 0.03, caps=False)
                for s in (-1, 1):
                    for z in (3.48, 3.66):
                        k.box(1.3, 0.05, 0.03, CX + s * 1.0, -0.03, z, bottom=True)
    if k.lod == 0:
        with k.use("door"), k.at(0, 0.5):
            for o, _ in sides:
                x = (o.bounds[0] + o.bounds[2]) / 2
                for i in range(2):
                    for j in range(4):
                        keys(k, x - 0.28 + 0.56 * i, 1.3 + 0.5 * j, 0.46, 0.42, 0.0, 1 if i else -1)
                d.beads(k, [(x - 0.55, 0.86), (x + 0.55, 0.86)], 0.17, 0.11, 0.03, n=6)
    with k.use("iron"):                                                # lamp on a long bracket under the tablets
        if k.lod < 2:
            k.beam((CX, -0.1, 7.78), (CX, -0.66, 7.82), 0.13); k.beam((CX, -0.6, 7.86), (CX, -0.66, 6.62), 0.1); k.beam((CX, -0.62, 7.3), (CX, 0.0, 7.05), 0.05)
            if k.lod == 0:
                d.beads(k, [(CX - 0.01, 7.7), (CX - 0.01, 6.75)], 0.14, 0.07, 0.05, y=-0.66, n=4)
                k.tube([(CX + 0.05, -0.66, 6.7), (CX + 0.26, -0.66, 6.66), (CX + 0.36, -0.66, 6.45), (CX + 0.3, -0.66, 6.26)], 0.018, 4)
            s8.lantern_hanging(k, CX, -0.68, 6.68, 0.12, 0.62, "iron", "lantern", 6.0)


def keys(k, x, z, w, h, y, s=1):
    """Raised key pattern on a steel door: a frame that is open at one side and a smaller one in it that is open at the other. Five bars, two triangles each."""
    b = 0.045
    bars = [(-w / 2, -h / 2, w / 2, -h / 2 + b), (-w / 2, h / 2 - b, w / 2, h / 2), (-w / 2, -h / 2 + b, -w / 2 + b, h / 2 - b), (-w / 4, -b / 2, w / 2, b / 2), (w / 2 - b, b / 2, w / 2, h / 2 - 2.4 * b)]
    with k.use("steel"):
        for x0, z0, x1, z1 in bars:
            x0, x1 = sorted((x + s * x0, x + s * x1))
            k.face([(x0, y - 0.014, z + z0), (x1, y - 0.014, z + z0), (x1, y - 0.014, z + z1), (x0, y - 0.014, z + z1)])


def capsule(k, x, z, w, h, d_=0.1):
    """Ceramic ornament of the lower windows: round-topped ribs one in the other with dark gaps, a red bar in the middle."""
    if k.lod:
        with k.use("beige"):
            s8.relief(k, q.round_top(x, z, w, h, 6), d_)
        return
    top = lambda g, n: q.round_top(x, z + 0.004 * g, w - g, h - g * 0.5, n)                 # the same shape, g metres narrower
    with k.use("slate"):
        s8.relief(k, top(0.02, 5), d_ * 0.55)
    with k.use("beige"):
        s8.relief(k, top(0.0, 6).difference(top(w * 0.26, 6)), d_)
        s8.relief(k, top(w * 0.38, 5).difference(top(w * 0.62, 5)), d_)
    with k.use("rose"):
        s8.relief(k, q.round_top(x, z + 0.02, w * 0.2, h - w * 0.5, 4), d_ * 1.1)


def squares(k, x, z0, z1, y, w=0.1, sides=1, seed=0):
    """Row of small panes of coloured glass, one above the other."""
    n = max(1, round((z1 - z0) / 0.135))
    for i in range(n):
        z = z0 + (z1 - z0) * (i + 0.5) / n
        with k.use(("violet", "violet", "amber", "violet", "leaf")[(i * 2 + seed) % 5]):
            k.face([(x - w / 2, y, z - 0.055), (x + w / 2, y, z - 0.055), (x + w / 2, y, z + 0.055), (x - w / 2, y, z + 0.055)])


def lower_row(k):
    """Four windows between ceramic pillars, in the middle the tablets of the law under a band of waves."""
    with k.use("stone"):
        s8.strip(k, 10.3, CX, 7.32, 0.2, 0.26, ((0, 0), (1, 0.3), (1, 1)))
    with k.use("slate"):
        s8.strip(k, 8.55, CX, 9.52, 0.24, 0.3, ((0, 0), (1, 0.25), (1, 1)))
    with k.use("stone"):
        s8.strip(k, 8.7, CX, 9.76, 0.2, 0.2, ((0, 0), (1, 0.02), (1, 1)))
        if k.lod == 2:                                                 # the row as one light plate with four windows
            s8.relief(k, s8.box_poly(CX - 4.2, 7.3, CX + 4.2, 10.1).difference(shapely.union_all([s8.box_poly(CX + s * o - 0.53, 7.5, CX + s * o + 0.53, 9.5) for s in (-1, 1) for o in (1.58, 3.12)])), 0.1)
            return
        s8.block(k, CX - 1.02, CX + 1.02, 7.5, 9.52, 0.14)
        s8.relief(k, q.round_top(CX - 0.34, 8.16, 0.68, 1.33, 7).union(q.round_top(CX + 0.34, 8.16, 0.68, 1.33, 7)), 0.26)
        k.box(2.1, 0.42, 0.13, CX, -0.24, 8.03, bottom=True)
        for s in (-1, 1):                                              # two thick rolls one below the other on each side
            for x0, x1, z, r in ((0.3, 0.78, 7.9, 0.13), (0.34, 0.74, 7.67, 0.11)):
                k.tube([(CX + s * x1, -0.26, z), (CX + s * x0, -0.26, z)][::s], r, 8)
            k.tube([(CX + s * 1.04, -0.3, 7.96), (CX + s * 0.84, -0.3, 7.96)][::s], 0.07, 6)
    for s in (-1, 1):
        for o in (2.35, 3.88):
            for i in range(3):
                capsule(k, CX + s * o, 7.5 + 0.67 * i, 0.44, 0.58, 0.14)
        with k.use("beige"):                                           # saw teeth at the end of the row
            x = CX + s * 4.18
            s8.relief(k, [(x + s * u, v) for u, v in ((0.0, 7.5), (0.74, 7.5), (0.74, 7.66), (0.52, 7.74), (0.62, 7.96), (0.4, 8.04), (0.5, 8.26), (0.28, 8.34), (0.37, 8.56), (0.16, 8.64), (0.22, 8.84), (0.0, 9.0))][::s], 0.14)
    for o in (-0.78, -0.26, 0.26, 0.78):
        with k.use("beige"):
            s8.relief(k, q.round_top(CX + o, 9.94, 0.42, 0.56, 6), 0.2)
        with k.use("rose"):
            if k.lod == 0:
                s8.relief(k, q.round_top(CX + o, 9.98, 0.1, 0.36, 4), 0.03, y=-0.2)
    if k.lod:
        return
    with k.use("slate"):                                               # waves
        for i in range(40):
            x = CX - 4.18 + 8.36 * (i + 0.5) / 40
            d.vine(k, [(x - 0.07, 9.55), (x - 0.07, 9.7), (x + 0.07, 9.7), (x + 0.07, 9.6), (x, 9.6)][::-1], 0.05, 0.06, y=-0.3)
    for s in (-1, 1):
        for o in (2.35, 3.88):                                         # meander between the ornaments
            for i in range(1, 3):
                with k.use("slate"):
                    s8.block(k, CX + s * o - 0.22, CX + s * o + 0.22, 7.5 + 0.67 * i - 0.09, 7.5 + 0.67 * i, 0.1)
                with k.use("beige"):
                    for j in range(5):
                        x = CX + s * o - 0.18 + 0.09 * j
                        s8.block(k, x - 0.028, x + 0.028, 7.5 + 0.67 * i - 0.075 + 0.02 * (j % 2), 7.5 + 0.67 * i - 0.025 + 0.02 * (j % 2), 0.03, y=-0.1)
        with k.use("slate"):                                           # stem with leaves between two rows of red ovals beside the tablets
            s8.block(k, CX + s * 0.86 - 0.16, CX + s * 0.86 + 0.16, 8.17, 9.5, 0.06, y=-0.14)
            d.vine(k, [(CX + s * 0.86, 8.2), (CX + s * 0.86, 9.45)], 0.07, 0.1, y=-0.2)
        for j in range(5):
            for o in (0.78, 0.95):
                z = 8.3 + 0.25 * j + (0.1 if o < 0.9 else 0.0)
                if z > 9.42:
                    continue
                with k.use("beige"):
                    d.boss(k, CX + s * o, z, 0.078, 0.115, 0.06, y=-0.2, n=6)
                with k.use("rose"):
                    d.boss(k, CX + s * o, z, 0.04, 0.075, 0.075, y=-0.215, n=5)
        with k.use("letters"):                                         # the ten commandments: words as short strokes
            for j in range(5):
                x = CX + s * 0.38
                for u, v in (((-0.19, -0.03), (0.02, 0.17)) if j % 2 else ((-0.17, 0.05), (0.09, 0.19))):
                    k.face([(x + u, -0.266, 8.62 + 0.14 * j), (x + v, -0.266, 8.62 + 0.14 * j), (x + v, -0.266, 8.68 + 0.14 * j), (x + u, -0.266, 8.68 + 0.14 * j)])
    with k.use("stone"):                                               # stairs up to the bowl with the flame, the rising sun at their foot
        s8.relief(k, [(CX + u, v) for u, v in ((-0.3, 8.17), (0.3, 8.17), (0.3, 8.46), (0.22, 8.46), (0.22, 8.58), (0.15, 8.58), (0.15, 8.7), (0.08, 8.7), (0.08, 8.86), (-0.08, 8.86), (-0.08, 8.7), (-0.15, 8.7), (-0.15, 8.58), (-0.22, 8.58), (-0.22, 8.46), (-0.3, 8.46))], 0.05, y=-0.26)
    with k.use("beige"):
        k.lathe([(0.09, 8.84), (0.05, 8.92), (0.05, 9.0), (0.1, 9.06), (0.17, 9.14), (0.18, 9.22), (0.1, 9.24)], 8, CX, -0.3)
        for o, h in ((-0.1, 0.16), (0.0, 0.27), (0.1, 0.16)):
            d.boss(k, CX + o, 9.28 + h * 0.3, 0.06, h * 0.6, 0.12, y=-0.24, n=5)
        d.shell(k, CX, 8.17, 0.26, 0.08, y=-0.31, n=7)
    with k.use("rose"):
        d.shell(k, CX, 8.17, 0.14, 0.05, y=-0.39, n=5)
    y = 0.245
    for s in (-1, 1):                                                  # leaded glass: borders of small coloured panes, a tulip in a light of its own, squares below
        for o in (1.58, 3.12):
            x = CX + s * o
            for e in (-1, 1):
                squares(k, x + e * 0.46, 7.55, 9.45, y, 0.09, seed=1 if e > 0 else 3)
                squares(k, x + e * 0.35, 7.55, 9.45, y, 0.07, seed=4 if e > 0 else 0)
            with k.use("steel"):
                for a, b, e, f in ((-0.3, 8.44, 0.3, 8.48), (-0.3, 9.36, 0.3, 9.4), (-0.3, 8.48, -0.27, 9.36), (0.27, 8.48, 0.3, 9.36)):
                    s8.block(k, x + a, x + e, b, f, 0.03, y=y)
            with k.use("leaf"):
                for pts in (((0.0, 8.52), (0.13, 8.6), (0.16, 8.78), (0.07, 8.86), (0.0, 8.74)), ((0.0, 8.52), (0.0, 8.74), (-0.07, 8.86), (-0.16, 8.78), (-0.13, 8.6))):
                    k.face([(x + u, y, v) for u, v in pts])
            with k.use("amber"):
                k.face([(x + u, y, v) for u, v in ((-0.1, 8.98), (0.1, 8.98), (0.13, 9.1), (0.07, 9.18), (-0.07, 9.18), (-0.13, 9.1))])
            with k.use("violet"):
                k.face([(x + u, y, v) for u, v in ((-0.07, 9.2), (0.07, 9.2), (0.08, 9.3), (-0.08, 9.3))])
            with k.use("steel"):
                for z in (7.78, 8.18):
                    for a, b in (((-0.13, 0.0), (0.0, 0.13)), ((0.0, 0.13), (0.13, 0.0)), ((0.13, 0.0), (0.0, -0.13)), ((0.0, -0.13), (-0.13, 0.0))):
                        d.ribbon(k, [(x + a[0], z + a[1]), (x + b[0], z + b[1])], 0.025, y=y)


def upper_row(k):
    """Five round-headed windows between columns under arches of ribs, a round window above."""
    zs = 13.9
    with k.use("stone"):
        s8.strip(k, 8.75, CX, 11.08, 0.28, 0.3, ((0, 0), (1, 0.25), (1, 1)))
        if k.lod == 2:
            s8.relief(k, s8.box_poly(CX - 4.2, 11.05, CX + 4.2, 14.7).difference(shapely.union_all([arched(CX + o, 11.35, 1.1, 3.1, n=3)[0] for o in (-3.14, -1.57, 0, 1.57, 3.14)])), 0.1)
            return
    for i, o in enumerate((-3.925, -2.355, -0.785, 0.785, 2.355, 3.925)):
        x = CX + o
        with k.use("stone"):
            s8.column(k, 1.62, 0.2, x, -0.2, 11.62, None, 10, 0.95, False)
            s8.relief(k, [(x - 0.2, 13.62), (x + 0.2, 13.62), (x + 0.34, 14.35), (x, 14.55), (x - 0.34, 14.35)] if 0 < i < 5 else [(x - 0.2, 13.62), (x + 0.2, 13.62), (x + 0.2, 13.95), (x - 0.2, 13.95)], 0.36)
        with k.use("rose"):
            k.box(0.44, 0.44, 0.3, x, -0.2, 11.33, bottom=True)
            k.lathe([(0.19, 13.22), (0.26, 13.55), (0.29, 13.64)], 10, x, -0.2, crease=50)
            if k.lod == 0:
                d.beads(k, [(x - 0.27, 13.99), (x + 0.27, 13.99)], 0.14, 0.09, 0.05, y=-0.36, n=5) if 0 < i < 5 else None
        with k.use("beige"):
            if k.lod == 0:
                k.lathe([(0.19, 13.14), (0.24, 13.2), (0.19, 13.28)], 10, x, -0.2)
                k.lathe([(0.26, 13.5), (0.31, 13.58), (0.27, 13.68)], 10, x, -0.2)
                for a in np.radians(np.linspace(195, 345, 7)):           # ribs of the capital
                    c, t = math.cos(a), math.sin(a)
                    k.beam((x + 0.2 * c, -0.2 + 0.2 * t, 13.26), (x + 0.285 * c, -0.2 + 0.285 * t, 13.52), 0.055, 0.04, caps=False)
                if 0 < i < 5:
                    q.oval_ring(k, x, 14.2, 0.1, 0.1, 0.035, 0.39, 6)
                q.oval_ring(k, x, 11.44, 0.09, 0.09, 0.04, 0.43, 8)
    for o in (-3.14, -1.57, 0, 1.57, 3.14):
        half = s8.box_poly(CX + o - (0.785 if o > -3 else 1.2), zs - 0.25, CX + o + (0.785 if o < 3 else 1.2), 16)
        if k.lod == 0:
            q.ribbed_arch(k, CX + o, zs, 0.6, 1.04, 0.32, 19, -8, 188, 0.74, ("beige", "blush"), half)
            with k.use("slate"):
                s8.relief(k, Polygon(q.arch_line(CX + o, zs - 0.2, zs, 1.0, 10)).difference(Polygon(q.arch_line(CX + o, zs - 0.4, zs, 0.62, 10))).intersection(half), 0.2)
        else:
            with k.use("beige"):
                s8.relief(k, Polygon(q.arch_line(CX + o, zs - 0.2, zs, 1.0, 8)).difference(Polygon(q.arch_line(CX + o, zs - 0.4, zs, 0.6, 8))).intersection(half), 0.28)
    if k.lod == 0:
        q.ribbed_arch(k, CX, 17.0, 0.93, 1.24, 0.22, 36, 0, 360, 0.72, ("beige", "blush"))
        with k.use("slate"):
            q.oval_ring(k, CX, 17.0, 0.92, 0.92, 0.28, 0.12, 20)
        with k.use("lead"):
            k.box(0.04, 0.04, 1.8, CX, 0.2, 16.1); k.box(1.8, 0.04, 0.04, CX, 0.2, 16.98)
            for a in (90, 270):                                        # star of coloured glass
                star = [(CX + 0.5 * math.cos(math.radians(a + 120 * i)), 17.0 + 0.5 * math.sin(math.radians(a + 120 * i))) for i in range(4)]
                for u, v in zip(star[:-1], star[1:]):
                    d.ribbon(k, [u, v], 0.05, y=0.22)
        for i in range(12):
            a = 2 * math.pi * i / 12
            with k.use("violet" if i % 2 else "leaf"):
                k.face([(CX + r * math.cos(a + e), 0.23, 17.0 + r * math.sin(a + e)) for r, e in ((0.58, -0.17), (0.8, -0.2), (0.8, 0.2), (0.58, 0.17))])
        for o in (-3.14, -1.57, 0, 1.57, 3.14):                        # coloured edges and green scales in the heads of the five windows
            for e in (-1, 1):
                squares(k, CX + o + e * 0.48, 11.42, 13.85, 0.245, 0.09, seed=2 + e)
            with k.use("leaf"):
                for i in range(5):
                    a = math.radians(18 + 36 * i)
                    k.face([(CX + o + r * math.cos(a + e), 0.245, 13.9 + r * math.sin(a + e)) for r, e in ((0.3, -0.18), (0.48, -0.26), (0.48, 0.26), (0.3, 0.18))])
    else:
        with k.use("beige"):
            q.oval_ring(k, CX, 17.0, 0.9, 0.9, 0.34, 0.16, 12)


def frieze(k):
    """Ceramic band with the verse Genesis 28:17 in dark letters, a cornice of thirteen half discs above."""
    W = XR - XL
    with k.use("frieze"):
        s8.block(k, XL, XR, FRIEZE, TOP if k.lod < 2 else TOP + 0.8, 0.12 if k.lod else 0.09)           # s8.block leaves out what is thinner than 0.1 m at levels 1 and 2
        if k.lod == 2:
            return
        # Behind the letters two plain fields with their corners in the open: with corners behind the mouldings the baked light left a dark patch in which the letters could not be read
        for z0, z1 in ((FRIEZE + 0.18, 20.08), (20.28, TOP - 0.1)) if k.lod == 0 else ():
            q.plane(k, s8.box_poly(XL, z0 + q.CLEAR, XR, z1 - q.CLEAR), -0.12)
    with k.use("beige"):
        for z in (FRIEZE - 0.02, 20.08, TOP - 0.1):
            s8.strip(k, W, (XL + XR) / 2, z, 0.12, 0.2, ((0, 0), (1, 0.3), (1, 1)))
        k.sweep([(0, 0), (0.42, 0.12), (0.5, 0.2), (0.5, 0.36), (-0.4, 0.4)], [(XL, 0), (XR, 0)], z=TOP)
    with k.use("letters"):
        q.text_on_wall(k, "מה נורא המקום הזה אין זה כי אם בית אלהים", 0.7, CX, 20.27, 0.14, 0.31)
        for word, x in (("וזה", 3.95), ("שער", 1.25), ("השמים", -2.75)):
            q.text_on_wall(k, word, 0.68, CX + x, 19.26, 0.14, 0.3)
    if k.lod == 0:
        palm = lambda x, s: d.shell(k, x - s * 0.24, 19.27, 0.56, 0.07, y=-0.12, n=6, a0=35 if s > 0 else 70, a1=110 if s > 0 else 145)
        with k.use("beige"):
            for x in (2.75, -0.3):
                palm(CX + x, -1)
        for s in (-1, 1):
            for i in range(6):
                x = CX + s * (5.25 + 0.97 * i) + (0.25 if s > 0 else 0)
                if i % 2:
                    with k.use("beige"):
                        palm(x, -1)
                else:
                    with k.use("rose"):
                        q.oval(k, x, 19.58, 0.15, 0.15, 0.17, 7)
                    with k.use("beige"):
                        q.oval_ring(k, x, 19.58, 0.17, 0.19, 0.08, 0.2, 8)
                for j, o in enumerate((0.34, 0.48, 0.62)):
                    with k.use("blush" if j == 1 else "beige"):
                        s8.block(k, x + s * o - 0.045, x + s * o + 0.045, 19.3, 19.86, 0.05, y=-0.09)
    n = 13
    for i in range(n):
        x, z = XL + W * (i + 0.5) / n, TOP + 0.42
        with k.use("beige"):
            k.plate([(x - 0.74, TOP + 0.36), (x + 0.74, TOP + 0.36), *q.arc(x, z, 0.74, 0.8, 0, 180, 10 if k.lod == 0 else 5)], 0.5, -0.5)
        if k.lod == 0:
            with k.at(0, -0.5):
                with k.use("beige"):
                    q.moulding(k, q.arc(x, z, 0.74, 0.8, 0, 180, 12), [(0.0, -0.08), (0.0, 0.1), (0.1, 0.1), (0.13, 0.0)])
                    if i % 2:                                          # a fan
                        d.shell(k, x, z, 0.56, 0.12, n=9)
                    else:                                              # arches one in the other
                        q.moulding(k, q.arc(x, z, 0.52, 0.56, 0, 180, 9), [(0.0, 0.0), (0.02, 0.09), (0.09, 0.09), (0.11, 0.0)])
                        for a in np.radians(np.linspace(20, 160, 6)):
                            d.beads(k, [(x + 0.34 * math.cos(a) - 0.01, z + 0.36 * math.sin(a)), (x + 0.34 * math.cos(a) + 0.01, z + 0.36 * math.sin(a))], 0.1, 0.1, 0.07, n=4)
                with k.use("rose"):
                    if i % 2:
                        q.oval(k, x, z + 0.04, 0.13, 0.13, 0.15, 7)
                    else:
                        q.moulding(k, q.arc(x, z, 0.24, 0.24, 0, 180, 7), [(0.0, 0.0), (0.02, 0.08), (0.08, 0.08), (0.1, 0.0)])
                with k.use("slate"):
                    q.moulding(k, q.arc(x, z, 0.61, 0.66, 0, 180, 10), [(0.0, 0.012), (0.05, 0.012)])
        if i:
            x = XL + W * i / n
            with k.use("stone"):
                if k.lod:
                    k.box(0.34, 0.85, 0.34, x, -0.2, TOP + 0.36, bottom=True)
                else:                                                  # two rolls one on the other
                    k.box(0.36, 0.7, 0.34, x, -0.12, TOP + 0.36, bottom=True)
                    k.tube([(x - 0.19, -0.5, TOP + 0.56), (x + 0.19, -0.5, TOP + 0.56)], 0.17, 8)
                    k.tube([(x - 0.15, -0.44, TOP + 0.33), (x + 0.15, -0.44, TOP + 0.33)], 0.12, 7)
    if k.lod == 0:
        for s in (-1, 1):                                              # big rosettes at the ends of both lines
            for z, r in ((19.62, 0.34), (20.62, 0.36)):
                x = (XL if s < 0 else XR) - s * 0.5
                with k.use("beige"):
                    q.oval_ring(k, x, z, r, r, 0.08, 0.2, 12)
                    d.shell(k, x, z, r - 0.1, 0.07, y=-0.13, n=8, a0=0, a1=360)
                with k.use("rose"):
                    q.oval(k, x, z, 0.09, 0.09, 0.2, 6)


# ---- wings, steps, side bays --------------------------------------------------------------------------------------------------------------

WL = [(-12.2, S(-12.2)), *q.rounded((-12.2, S(-12.2)), (-4.23, S(-4.23)), (-4.23, YF), 1.3, 6), (-4.23, YF + 0.1)]          # left wing, from the neighbour round the corner to the front
WR = [(4.9, YF + 0.1), *q.rounded((4.9, YF), (4.9, -11.5), (XR, -9.95), 1.15, 6), (XR, -9.95)]


def coping(k, path, z, straight):
    """Slab over the wall of a wing on short rollers of stone."""
    with k.use("slate"):
        k.sweep([(0, 0), (-0.03, 0.0), (-0.03, 0.3)], path, z=z)
    with k.use("stone"):
        k.sweep([(-0.35, 0), (0.2, 0), (0.26, 0.05), (0.24, 0.18), (-0.35, 0.22)], path, z=z + 0.28)
        if k.lod == 0:
            for a, b in straight:
                with k.along(a, b, z) as L:
                    for x in np.arange(0.3, L - 0.1, 0.62):
                        k.tube([(x, 0.05, 0.14), (x, -0.17, 0.14)], 0.13, 7)


def crown(k, x, y, z):
    """Little crown of columns on the rounded corners."""
    if k.lod == 2:
        return
    with k.use("stone"):
        k.lathe([(0.34, z), (0.5, z + 0.1), (0.56, z + 0.26), (0.44, z + 0.36)], 12, x, y)
        if k.lod == 0:
            for a in np.linspace(0, 2 * math.pi, 11)[:-1]:
                k.cylinder(0.09, 0.46, x + 0.42 * math.cos(a), y + 0.42 * math.sin(a), z + 0.34, n=6)
        k.lathe([(0.36, z + 0.34), (0.36, z + 0.8), (0.58, z + 0.8), (0.56, z + 0.98), (0.4, z + 1.0), (0.4, z + 0.86), (0, z + 0.86)], 12, x, y, crease=20)


def wings(k):
    """Low wings: travertine below, brick above, arched windows whose frames grow into the brick."""
    left, right = [2.55, 5.0], [2.3, 3.3, 4.3]
    m = len(WL) - 1
    with k.along(WL[0], WL[1]) as L:
        n = 6 if k.lod < 2 else 2
        frames = shapely.union_all([q.gothic(x, 0.5, 3.35, 1.16, 1.42, n) for x in left])
        holes = [(q.gothic(x, 1.3, 3.05, 0.86, 1.2, n), "open") for x in left]
        with k.use("travertine"):
            k.wall(1, 1, holes, 0.34, outline=s8.box_poly(0, -1.5, L, PLINTH).union(frames).buffer(0))
        with k.use("brick"):
            k.wall(1, 1, (), outline=s8.box_poly(0, PLINTH, L, 6.0).difference(frames))
        with k.at(0, 0.34 if k.lod < 2 else 0.0), k.use("travertine"):
            for x in left:
                k.wall(1, 1, [arched(x, 1.38, 1.5, 2.42, "door", n=8 if k.lod < 2 else 3)], 0.12, outline=q.gothic(x, 1.3, 3.05, 0.86, 1.2, n), door="shutter")
        if k.lod < 2:
            with k.use("stone"):
                for x in left:
                    s8.strip(k, 1.9, x, 1.18, 0.14, 0.12)
        if k.lod == 0:
            with k.use("iron"):
                for x in left:
                    for z in (2.15, 3.0):
                        k.box(1.5, 0.03, 0.04, x, 0.44, z, bottom=True)
    q_low = lambda path, z1: q.walls(k, path, -1.5, z1)
    with k.use("travertine"):
        q_low(WL[1:], PLINTH); q_low(WR[:-1], PLINTH)
    with k.use("brick"):
        q.walls(k, WL[1:], PLINTH, 6.0); q.walls(k, WR[:-1], PLINTH, 6.0)
    with k.use("plaster"):
        q.walls(k, [(WL[0][0], YF), WL[0]], -1.5, 6.0)                 # side towards the neighbour, who covers it
    with k.along(WR[-2], WR[-1]) as L:
        n = 6 if k.lod < 2 else 2
        xs = [L - 5.2 + x for x in right]
        frames = shapely.union_all([q.round_top(x, 1.6, 1.0, 2.95, n) for x in xs])
        with k.use("travertine"):
            k.wall(1, 1, [arched(x, 1.95, 0.58, 2.05, n=n) for x in xs], 0.35, outline=s8.box_poly(0, -1.5, L, PLINTH).union(frames).buffer(0), glass="glass")
        with k.use("brick"):
            k.wall(1, 1, (), outline=s8.box_poly(0, PLINTH, L, 6.0).difference(frames))
        with k.use("stone"):
            if k.lod < 2:
                s8.strip(k, 3.2, xs[1], 1.8, 0.14, 0.1)
                for x, z in ((L - 0.45, 6.5), (L - 1.05, 6.3)):       # two rolls where the coping meets the bay
                    k.tube([(x, 0.3, z), (x, -0.16, z)], 0.33, 9)
    u = (np.array(WL[1]) - WL[0]) / np.linalg.norm(np.array(WL[1]) - WL[0])
    at = tuple(np.array(WL[0]) + u * 2.0)                              # here the coping begins; before it the wall climbs in an S to the tall bay
    coping(k, [at, *WL[1:]], 6.0, [(at, WL[1]), (WL[m - 1], WL[m])])
    coping(k, WR, 6.0, [(WR[-2], WR[-1])])
    crown(k, -5.0, S(-5.0) + 0.95, 6.4)
    crown(k, 5.95, -10.55, 6.4)
    with k.use("roof"):
        k.flat(Polygon([*WL, (-12.2, YF + 0.1)]), 6.0); k.flat(Polygon([*WR, (XR, YF + 0.1)]), 6.0)
    with k.along(WL[0], WL[1]):
        line = [(2.05, 6.3), *q.arc(1.38, 6.3, 0.64, 0.5, 8, 90, 4), (1.3, 6.82), *q.arc(0.6, 6.84, 0.68, 0.62, 8, 90, 4), (0.36, 7.46)]          # two quarter circles, one above the other
        with k.use("brick"):
            k.plate([(0, 5.98), (2.05, 5.98), *line, (0, 7.46)], 0.3, 0.0)
        if k.lod < 2:
            with k.use("stone"):
                q.moulding(k, line, [(0.0, 0.0), (0.0, 0.14), (0.14, 0.16), (0.18, 0.08), (0.18, -0.32)])
    with k.use("travertine"):                                          # niche in the side wall of the left wing
        if k.lod == 0:
            with k.along((-4.23, -13.5), (-4.23, YF)) as L:
                s8.block(k, 0.2, 1.05, 0.6, 1.95, 0.2); s8.strip(k, 1.0, 0.62, 1.95, 0.14, 0.26)
                s8.relief(k, q.round_top(0.62, 2.05, 0.8, 1.2, 7).difference(q.round_top(0.62, 2.0, 0.48, 1.05, 7)), 0.1)


def steps(k):
    left, right = Polygon([*WL, (-12.2, YF)]).buffer(0), Polygon([*WR, (XR, YF)]).buffer(0)
    for i in range(4) if k.lod < 2 else (3,):
        o = 0.05 + 0.36 * i
        p = Polygon([(-6.4, S(-6.4) + o), (7.6, S(7.6) + o), (7.6, YF + 0.05), (-6.4, YF + 0.05)]).difference(left).difference(right)
        p = max(shapely.get_parts(p), key=lambda g: g.area)
        with k.use("steps"):
            k.prism(p, -1.5 if i == 0 or k.lod == 2 else PLATFORM * i / 4, PLATFORM * (i + 1) / 4)


def bay_crest(k, L, z):
    """Row of white ceramic pieces with three lobes on the tall side bays."""
    with k.use("stone"):
        if k.lod == 2:
            k.box(L, 0.4, 0.9, L / 2, 0.1, z)
            return
        s8.strip(k, L, L / 2, z - 0.1, 0.2, 0.14)
        n = max(1, round(L / 0.98))
        for i in range(n):
            x = L * (i + 0.5) / n
            k.plate([(x - 0.42, z), (x + 0.42, z), (x + 0.42, z + 0.5), (x + 0.28, z + 0.72), (x + 0.14, z + 0.72), (x, z + 0.86), (x - 0.14, z + 0.72), (x - 0.28, z + 0.72), (x - 0.42, z + 0.5)], 0.34, -0.12)
            if k.lod == 0:
                with k.use("rose"):
                    q.oval(k, x, z + 0.36, 0.12, 0.12, 0.03, 8, y=-0.12)
            if i:
                k.box(0.12, 0.3, 0.44, L * i / n, 0.05, z)


BAY = 6.25                                     # top of the travertine panel under the tall windows of the bays
OUT = 0.34                                     # the left bay stands this far before the street line: the map has the wall of the neighbour there, and the bay must cover it


def sheet_of_glass(k, x0, z0, x1, z1, y):
    """One pane with a light of its own. Wall frame."""
    k.mesh([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[x0, z0], [x1, z0], [x1, z1], [x0, z1]], aux=k.rng.random())


def border(k, x, z0, z1, d_, shift):
    """Upright strip of ceramic: in turn a dark field with a red bar, a little square, three pink leaves, a little square."""
    with k.use("beige"):
        s8.block(k, x - 0.088, x + 0.088, z0, z1, d_)
    if k.lod:
        return
    y, period = -d_ - 0.006, 1.62
    def patch(mat, a, b, lo, hi, up=0.0):
        lo, hi = max(lo, z0 + 0.02), min(hi, z1 - 0.02)
        if hi - lo > 0.03:
            with k.use(mat):
                k.face([(x + a, y - up, lo), (x + b, y - up, lo), (x + b, y - up, hi), (x + a, y - up, hi)])
    for i in range(-1, math.ceil((z1 - z0) / period) + 1):
        z = z0 + period * (i + shift)
        patch("slate", -0.065, 0.065, z + 0.02, z + 0.56); patch("beige", -0.042, 0.042, z + 0.05, z + 0.53, 0.02); patch("rose", -0.016, 0.016, z + 0.1, z + 0.48, 0.026)
        for o in (0.6, 1.41):
            patch("slate", -0.07, 0.07, z + o, z + o + 0.17); patch("beige", -0.045, 0.045, z + o + 0.03, z + o + 0.14, 0.02); patch("rose", -0.02, 0.02, z + o + 0.06, z + o + 0.11, 0.026)
        for j in range(3):
            u = z + 0.82 + 0.19 * j
            if z0 < u and u + 0.19 < z1:
                with k.use("blush"):
                    k.face([(x + a, y - 0.02, u + c) for a, c in ((0.0, 0.0), (0.055, 0.07), (0.07, 0.16), (0.0, 0.1))]); k.face([(x + a, y - 0.02, u + c) for a, c in ((0.0, 0.0), (0.0, 0.1), (-0.07, 0.16), (-0.055, 0.07))])


def carpet(k, x, z, h):
    """Carved panel between two windows of a bay: four fields of small points round a rosette."""
    with k.use("beige"):
        s8.block(k, x - 0.75, x + 0.75, z, z + h, 0.1)
    if k.lod:
        return
    f = h / 1.6
    with k.use("points"):
        for a, b, c, e in ((-0.66, 0.16, 1.1, 1.48), (0.28, 0.66, 0.68, 1.48), (-0.16, 0.66, 0.12, 0.5), (-0.66, -0.28, 0.12, 0.92)):
            s8.block(k, x + a, x + b, z + c * f, z + e * f, 0.04, y=-0.1)
    with k.use("blush"):
        d.shell(k, x, z + 0.8 * f, 0.2, 0.09, y=-0.1, n=8, a0=0, a1=360)


def tall_bay(k, L, xm, top, foot, opening, rolls):
    """Front of a tall bay in its wall frame, 0 to L: brick, in it a tall recess with two steel windows and two carved panels between three stepped strips of ceramic, a bowed iron balcony.
    xm: middle of the recess; foot: where the brick begins; opening: [openings of the ground floor]; rolls: end of the wall with the three rolls of brick (0 or L)."""
    low, high, zs = rect(xm, 6.64, 1.5, 2.85), rect(xm, 11.15, 1.5, 2.25), (9.49, 13.4, 14.85)
    with k.use("travertine"):
        k.wall(1, 1, opening, 0.4, outline=s8.box_poly(0, -1.5, L, foot), glass="glass")
    with k.use("brick"):
        if k.lod == 2:
            k.wall(1, 1, [low, high], 0.3, outline=s8.box_poly(0, foot, L, top))
        else:
            k.wall(1, 1, [(s8.box_poly(xm - 0.75, 6.64, xm + 0.75, zs[2]), "open")], 0.36, outline=s8.box_poly(0, foot, L, top))
    with k.use("travertine"):                                          # bench under the windows
        s8.block(k, xm - 1.42, xm + 1.42, BAY, 6.66, 0.34)
    if k.lod == 2:
        return
    with k.at(0, 0.36):
        for o, _ in (low, high):
            with k.use("glass"):
                sheet_of_glass(k, *o.bounds, -0.02)
        d.casement(k, low, -0.02, "bronze", (0.25, 0.75), ((1.0, 0.045), (1.92, 0.1)), w=0.07, bar=0.07, out=0.08)
        d.casement(k, high, -0.02, "bronze", (0.25, 0.75), ((0.75, 0.045), (1.5, 0.045)), w=0.07, bar=0.07, out=0.08)
        carpet(k, xm, zs[0], 1.66); carpet(k, xm, zs[1], 1.45)
    for s in (-1, 1):
        for j, out in enumerate((0.13, 0.09, 0.05)):
            border(k, xm + s * (1.23 - 0.19 * j), 6.66, 15.66 - 0.2 * j, out, 0.0 if j % 2 == 0 else 0.5)
    for j, out in enumerate((0.13, 0.09, 0.05)):                       # the strips close over the recess
        w, z = 2.64 - 0.38 * j, 15.48 - 0.2 * j
        with k.use("beige"):
            s8.block(k, xm - w / 2, xm + w / 2, z, z + 0.18, out)
        if k.lod == 0:
            with k.use("slate"):
                for i in range(7 - j):
                    x = xm + (i - (6 - j) / 2) * 0.34
                    k.face([(x - 0.1, -out - 0.006, z + 0.05), (x + 0.1, -out - 0.006, z + 0.05), (x + 0.1, -out - 0.006, z + 0.13), (x - 0.1, -out - 0.006, z + 0.13)])
    with k.use("iron"), k.at(xm, 0, 0):                                # bowed balcony
        bow = lambda r, n: [(0.78 * r * math.cos(a), -0.2 - 0.52 * r * math.sin(a)) for a in np.linspace(0, math.pi, n + 1)]
        if k.lod == 0:
            for z in (6.74, 7.5, 7.7):
                k.tube([(x, y, z) for x, y in bow(1.0, 9)], 0.022, 4, caps=False)
            for x, y in bow(1.0, 15):
                k.beam((x, y, 6.66), (x, y, 7.7), 0.022, 0.022, caps=False)
            for a, b in zip(bow(1.02, 12)[:-1], bow(1.02, 12)[1:]):
                with k.along(a, b) as w:
                    d.ribbon(k, d.spiral(w / 2, 7.6, 0.075, 0.03, 0, 400, 7), 0.018)
        else:
            for a, b in zip(bow(1.0, 4)[:-1], bow(1.0, 4)[1:]):
                k.beam((*a, 7.2), (*b, 7.2), 0.05, 1.0)
    if rolls is not None and k.lod == 0:
        with k.use("brick"):
            for i, (x, y) in enumerate(((0.0, 0.06), (0.15, 0.2), (0.28, 0.36))):
                k.lathe([(0.0, 7.5), (0.13, 7.5), (0.13, top)], 8, rolls + (x if rolls else -x), y)


def bays(k):
    """Two tall bays at the ends of the front. Left: on the street line beside the wing, in front of the neighbour's wall on the map. Right: between the synagogue and the university."""
    top, u = 18.2, np.array([1.0, 0.319]) / math.hypot(1, 0.319)
    n = np.array([u[1], -u[0]])
    at = lambda t, out=OUT: tuple(np.array([-12.3, S(-12.3)]) + u * t + n * out)
    A, B = at(-3.6), at(0.66)
    with k.along(A, B) as L:
        xm = 3.6 - 1.2
        shop = s8.box_poly(xm - 1.55, 0.05, xm + 1.25, 3.3)
        tall_bay(k, L, xm, top, 3.6, [(shop, "open")], L)
        with k.use("travertine"):                                      # smooth panel that reaches over the beginning of the wing
            s8.block(k, 0.0, 4.72, 3.55, BAY, 0.06)
            if k.lod < 2:
                with k.at(0, 0.2):
                    s8.block(k, L - 0.02, 4.72, 3.55, BAY, 0.2)
        with k.at(0, 0.4 if k.lod < 2 else 0.0):                       # wooden front of the restaurant under it
            with k.use("shopglass"):
                for x0, x1 in ((xm - 1.55, xm - 0.4), (xm - 0.4, xm + 0.4), (xm + 0.4, xm + 1.25)):
                    sheet_of_glass(k, x0, 0.05, x1, 3.3, 0.0)
            d.casement(k, shop, 0.0, "wood", (0.41, 0.7), ((0.5, 0.12), (2.45, 0.09)), w=0.11, bar=0.1, out=0.07)
        if k.lod == 0:
            with k.use("iron"):
                for x in (0.5, L - 0.2):                               # black lamps on the panel
                    k.lathe([(0.0, 4.56), (0.1, 4.55), (0.05, 4.68), (0.1, 4.82), (0.0, 4.82)], 7, x, -0.22, crease=40); k.box(0.05, 0.16, 0.05, x, -0.12, 4.66, bottom=True)
        bay_crest(k, L, top)
    xs = -11.45                                                        # wall that the bay turns to the steps
    with k.along((xs, B[1] + 0.3), (xs, YF)) as L:
        with k.use("brick"):
            m = 6 if k.lod < 2 else 2
            s8.wall(k, L, top - 6.0, [arched(L - 0.9 - 0.82 * i, 14.0, 0.52, 1.0, n=m) for i in range(5)] + [arched(L - 1.3 - 0.82 * i, 8.6, 0.52, 1.05, n=m) for i in range(4)], 0.18, 0, 6.0)
        with k.use("stone"):
            s8.strip(k, 4.2, L - 2.54, 13.84, 0.16, 0.14); s8.strip(k, 3.4, L - 2.53, 8.44, 0.16, 0.14)
        bay_crest(k, L, top)
    with k.use("brick"):
        q.walls(k, [B, (xs, B[1] + 0.3)], 6.0, top)
        q.walls(k, [(A[0], YF), A], -1.5, top)
    with k.use("plaster"):
        q.walls(k, [(XL, YF + 0.02), (A[0], YF + 0.02)], 6.0, top)
    with k.use("roof"):
        k.flat(Polygon([A, B, (xs, B[1] + 0.3), (xs, YF), (A[0], YF)]), top)

    a, b, c, e = (XR, -9.95), (15.25, -8.5), (15.95, YB), (XR, YB)
    with k.along(a, b) as L:
        tall_bay(k, L, 1.72, top, 5.0, [rect(2.35, 0.1, 1.3, 2.7, "door")], None)
        with k.use("stone"):
            s8.strip(k, L, L / 2, 4.9, 0.2, 0.16)
        bay_crest(k, L, top)
    with k.along(b, c) as L:
        with k.use("brick"):
            k.wall(L, top + 1.5, (), 0, 0, -1.5)
        bay_crest(k, L, top)
    with k.use("plaster"):
        q.walls(k, [c, e], -1.5, top)
    with k.use("brick"):
        k.face([[XR, YF, 6.0], [XR, -9.95, 6.0], [XR, -9.95, top], [XR, YF, top]])
    with k.use("roof"):
        k.flat(Polygon([a, b, c, e]), top)


# ---- body ------------------------------------------------------------------------------------------------------------------------------

def body(k):
    eave, ridge, x1, y1 = 19.0, 22.0, 9.5, 17.2
    with k.use("plaster"):
        for p, r in (((XR, YF), (XR, YB)), ((XR, YB), (x1, YB)), ((-x1, YB), (XL, YB)), ((XL, YB), (XL, YF))):         # sides and back of the front block
            q.walls(k, [p, r], -1.5, 20.2)
        q.walls(k, [(XR, YF), (XR, YF + 0.35), (XL, YF + 0.35), (XL, YF)], 20.2, TOP + (0.4 if k.lod < 2 else 0.8))                            # ends and back of the parapet
        tall = lambda x, w: arched(x, 6.0, w, 9.5, n=8 if k.lod < 2 else 3)
        with k.along((x1, YB), (x1, y1)) as L:
            s8.wall(k, L, eave + 1.5, [tall(3.5 + 4.9 * i, 1.7) for i in range(4)], 0.3, 0, -1.5)
        with k.along((x1, y1), (-x1, y1)) as L:
            s8.wall(k, L, eave + 1.5, [arched(L / 2, 4.5, 3.4, 11.0, n=10 if k.lod < 2 else 3), tall(3.2, 1.3), tall(L - 3.2, 1.3)], 0.35, 0, -1.5)
        with k.along((-x1, y1), (-x1, YB)) as L:
            s8.wall(k, L, eave + 1.5, [tall(3.7 + 4.9 * i, 1.7) for i in range(4)], 0.3, 0, -1.5)
    with k.use("roof"):
        k.flat(s8.box_poly(XL, YF + 0.35, XR, YB), 20.2)
    with k.use("metal"):
        e, z0 = 0.3, eave
        a, b, c, d = (-x1 - e, YB), (x1 + e, YB), (x1 + e, y1 + e), (-x1 - e, y1 + e)
        r0, r1 = (0, YB), (0, y1 - 7.0)
        q.slope(k, [(*b, z0), (*c, z0), (*r1, ridge), (*r0, ridge)])
        q.slope(k, [(*d, z0), (*a, z0), (*r0, ridge), (*r1, ridge)])
        q.slope(k, [(*c, z0), (*d, z0), (*r1, ridge)])
        for p, r in ((b, c), (c, d), (d, a)):
            with k.along(p, r) as L:
                k.wall(L, 0.25, (), 0, 0, z0 - 0.25)
        with k.use("plaster"):
            k.face([[*a, z0], [*b, z0], [0, YB, ridge]])
    for s in (-1, 1):
        q.skylights(k, (s * x1, YB, eave), (s * x1, y1, eave), (0, YB, ridge), [(2.4 + 4.3 * i, t) for i in range(4) for t in (3.6, 6.6)], 1.2, 1.5)


def build(k):
    materials(k)
    front(k)
    wings(k)
    steps(k)
    bays(k)
    body(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("kazinczy_synagogue", build, e=E, n=N, front=FRONT, replaces=["w259153134"], rays=(56, 32, 24),
                  info={"name": "Kazinczy utcai zsinagóga", "name_en": "Kazinczy Street Synagogue", "year": 1913, "architect": "Béla and Sándor Löffler"})
