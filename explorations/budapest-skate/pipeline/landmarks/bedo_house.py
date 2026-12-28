"""Bedo house, Budapest (Emil Vidor, 1903), Honved utca 3: the green Art Nouveau house with the glazed bay on dark majolica pillars, two shop windows of curved wood and a round gable.

Looked up: outline from OpenStreetMap; year and architect there and on the plate of the house.
Measured in two photographs of 2015 with the width of the front (17.9 m) as the scale: every opening, the bay, the balconies, the edge of the gable (about 2 percent; what stands out from the
wall, the bay and the balconies, is less sure: their depth of 1.3 m and 1 m is estimated). An aerial photograph shows the roofs: brown mottled tiles, a look-out with a pyramid roof.
Guessed: heights behind the front, the yard and the back wings.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon, box as sbox
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FOOT, Row, g8, lv, pane  # noqa: E402

E, N, FRONT, GROUND = 758.69, 851.49, 263.53, 105.84 + 0.12
W = 8.94                                                                 # half width of the front
PLAN = [(-8.94, 0.0), (8.94, 0.0), (8.31, 32.0), (-8.5, 37.9), (-10.29, 35.72)]
YARD = [(-4.69, 20.21), (1.03, 20.28), (0.91, 30.89), (-4.81, 30.81)]
STONE_L, STONE_R = 7.24, 11.05                                            # top of the stone wall left and right of the bay
TERRACE = 22.4
GABLE = [(-8.94, 22.3), (-8.3, 22.5), (-7.85, 23.2), (-7.25, 24.3), (-6.45, 25.2), (-5.45, 25.75), (-4.55, 25.9), (-3.65, 25.7), (-2.85, 25.15), (-2.85, 24.95), (-1.75, 24.95), (0.25, 24.95), (0.25, 25.3), (0.6, 25.3), (0.6, 23.3),
         (1.55, 23.15), (2.65, 23.35), (3.85, 23.35), (5.35, 23.0), (6.65, 22.75), (7.05, 22.85), (7.15, 23.4), (7.45, 23.95), (7.95, 23.95), (8.15, 23.1), (8.94, 22.9)]
BAY = [(-3.2, 0.0), (-2.45, -1.3), (-1.0, -1.3), (2.9, -1.3), (2.9, 0.0)]     # plan of the bay in the first and second floor: turret and glazed part
TUR = [(-3.1, 0.0), (-2.5, -1.15), (-1.15, -1.15), (-0.45, -0.55), (-0.3, 0.0)]      # turret above
GREEN = "#b3c8b0"


def materials(k):
    k.material("green", GREEN, vary=0.05)
    k.material("ears", "#bfccbb", vary=0.05)
    k.material("rough", "#9fa796", pattern="ashlar", size=(0.7, 0.11), line=0.015, vary=0.07)       # ribbed plaster
    k.material("stone", "#cbbfac", pattern="ashlar", size=(0.95, 0.46), line=0.01, vary=0.08)
    k.material("socle", "#cdc6b8", pattern="ashlar", size=(1.6, 1.2), line=0.01, vary=0.05)
    k.material("tile", "#a5673d", rough=0.35, pattern="tiles", size=(0.14, 0.16), vary=0.16)
    k.material("majolica", "#3f525b", rough=0.3, vary=0.14)
    k.material("frieze", "#47616a", rough=0.3, pattern="diamond", size=(0.34, 0.42), color2="#58756f", color3="#b0793f", vary=0.1)
    k.material("lace", "#38505c", rough=0.35, pattern="lattice", size=(0.17, 0.3), line=0.07, vary=0.1)
    k.material("pillar", "#4f454c", rough=0.3, pattern="ashlar", size=(0.6, 0.42), line=0.012, vary=0.12)
    k.material("wood", "#996a43", rough=0.55, vary=0.1)
    k.material("dark", "#4a392e", rough=0.6, pattern="planks", size=(0.2, 3.0), line=0.012, vary=0.12)
    k.material("glass", "#2d3335", rough=0.1, kind="window", pattern="panes", size=(0.62, 1.05), color2="#65503f", line=0.085, lit=0.45)
    k.material("shop", "#2a2e30", rough=0.1, kind="window", lit=0.85)
    k.material("blind", "#8f7062", pattern="planks", size=(5.0, 0.05), line=0.01, vary=0.05)
    k.material("iron", "#25282a", rough=0.5, metal=0.4)
    k.material("grille", "#25282a", rough=0.5, metal=0.3, pattern="lattice", size=(0.2, 0.62), line=0.035)
    k.material("redtile", "#8d4238", pattern="tiles", size=(0.2, 0.22), vary=0.14)
    k.material("roof", "#64493b", pattern="tiles", size=(0.24, 0.26), vary=0.3)
    k.material("zinc", "#98a0a3", rough=0.5, metal=0.3, pattern="seams", size=(0.6, 3.0), vary=0.05)
    k.material("plain", "#c9c4b4", vary=0.07)
    k.material("lamp", "#ffdca6", kind="light", lit=0.9)
    s.rows_material(k, GREEN)


# ---- windows of the flat part of the front ----------------------------------------------------------------------------------------------------

RIGHT = [Row((4.11, 6.89), 7.15, 1.28, 2.55, "seg", frame=0, sill=0), Row((4.06, 6.81), 11.6, 1.25, 2.25, "seg", frame=0, sill=0),
         Row((3.82, 6.48), 15.5, 1.2, 2.1, "seg", frame=0, sill=0), Row((1.2,), 14.95, 1.1, 2.4, "seg", frame=0, sill=0), Row((1.16, 3.81, 6.41), 19.4, 1.1, 1.85, "seg", frame=0, sill=0)]
LEFT = [Row((-6.09,), 6.6, 1.77, 3.2, "arch", frame=0, sill=0), Row((-5.8,), 10.95, 2.05, 2.7, "seg", frame=0, sill=0, glass="glass"), Row((-6.13,), 19.45, 0.75, 1.45, frame=0, sill=0), Row((-1.55,), 23.5, 1.1, 0.75, frame=0, sill=0)]
SHUT = {(4.11, 7.15), (6.89, 7.15), (4.06, 11.6), (6.81, 11.6), (6.48, 15.5), (3.81, 19.4)}             # windows with closed shutters


def tile_sill(k, x, z, w):
    """Sloping row of orange tiles under a window."""
    a, b, d = x - w / 2, x + w / 2, 0.26
    if k.lod == 2:
        return
    with k.use("tile"):
        lv.quads(k, [[(a, -d, z - 0.3), (b, -d, z - 0.3), (b, 0, z), (a, 0, z)]])
        if not k.lod:
            lv.quads(k, [[(a, 0, z - 0.36), (b, 0, z - 0.36), (b, -d, z - 0.3), (a, -d, z - 0.3)]])
            lv.tris(k, [[(b, -d, z - 0.3), (b, 0, z - 0.36), (b, 0, z)], [(a, 0, z - 0.36), (a, -d, z - 0.3), (a, 0, z)]])


def ears(k, x, r):
    """Light band round the head of a window that ends in two ears."""
    if k.lod:
        return
    p = s.SHAPES[r.kind](x, r.z, r.w, r.h)[0]
    top, w = r.z + r.h, r.w / 2
    band = p.buffer(0.27, join_style="round", quad_segs=2).union(sbox(x - w - 0.5, top - 0.85, x + w + 0.5, top - 0.5)).difference(p).intersection(sbox(x - 9, top - 0.85, x + 9, top + 1))
    with k.use("ears"):
        lv.poly_face(k, band.simplify(0.02), -0.04)


def wall_front(k):
    """The front in the plane of the street: stone below, green plaster above."""
    n = 10 if k.lod == 0 else 6
    arch = lambda x, w, spring, rise, z=0.1: Polygon([(x - w / 2, z), (x + w / 2, z), *[(x + w / 2 * math.cos(t), spring + rise * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]])
    shops = [(arch(0.06, 3.1, 2.9, 2.08), 0.06, 3.1), (arch(5.46, 3.8, 2.9, 2.03), 5.46, 3.8)]
    gate = arch(-3.88, 1.78, 4.07, 0.89, 0.0)
    house = arch(-6.24, 1.75, 4.15, 0.87, 2.69)
    vent = Polygon([(-7.1, 0.12), (-5.45, 0.12), (-5.35, 0.75), (-5.6, 1.1), (-6.27, 1.2), (-6.95, 1.1), (-7.2, 0.75)])
    stone = Polygon([(-W, FOOT), (W, FOOT), (W, STONE_R), (0.0, STONE_R), (0.0, STONE_L), (-W, STONE_L)])
    green = Polygon([(-W, STONE_L), (0.0, STONE_L), (0.0, STONE_R), (W, STONE_R), *GABLE[::-1]])
    niche = arch(-4.74, 2.8, 22.6, 1.45, 21.6)
    holes = [q for q, _, _ in shops] + [gate, house, vent]
    if k.lod == 2:
        with k.use("stone"):
            lv.poly_face(k, stone, 0)
        with k.use("green"):
            lv.poly_face(k, green.simplify(0.15), 0)
        for q in holes + [niche]:
            pane(k, q.simplify(0.3), -0.06, "glass")
        for r in RIGHT + LEFT:
            for x in r.xs:
                pane(k, sbox(x - r.w / 2, r.z, x + r.w / 2, r.z + r.h), -0.06, "blind" if (x, r.z) in SHUT else "glass")
        horseshoe(k)
        return
    with k.use("stone"):
        pieces(k, stone, [r for r in RIGHT[:1]], holes)
        if not k.lod:
            for y0, y1, q in ((0.0, 0.3, gate), (0.0, 0.25, house), (0.0, 0.3, vent), *[(0.0, 0.22, q) for q, _, _ in shops]):
                lv.rim(k, q, y0, y1)
    with k.use("green"):
        pieces(k, green, RIGHT[1:] + LEFT, [niche, *horseshoe(k, hole=True)])
        if not k.lod:
            lv.rim(k, niche, 0, 0.38)
    y = 0.38 if k.lod == 0 else -0.05
    pane(k, niche, y, "dark" if k.lod else "glass")
    horseshoe(k)
    for r in RIGHT[1:]:
        for x in r.xs:
            ears(k, x, r)
    for r in RIGHT:
        for x in r.xs if r.xs != (1.2,) else ():
            tile_sill(k, x, r.z, r.w + 0.25)
    tile_sill(k, -6.27, 2.68, 1.85)
    tile_sill(k, -6.13, 19.45, 0.95)
    with k.use("socle"):
        for a, b in ((-W, -7.15), (-5.4, -4.82), (-2.94, -1.55), (1.67, 3.5), (7.42, W)):
            s.slab(k, a, b, FOOT, 1.1, 0.05, bottom=False)
    if not k.lod:
        with k.use("rough"):
            lv.poly_face(k, sbox(-W, 6.8, -3.3, STONE_L), -0.03)
        with k.use("zinc"):                                               # sheet metal on the edge of the gable
            P = GABLE[::-1]
            lv.quads(k, [[(a[0], -0.08, a[1]), (a[0], 0.4, a[1]), (b[0], 0.4, b[1]), (b[0], -0.08, b[1])][::-1] for a, b in zip(P[:-1], P[1:])])
    else:
        with k.use("zinc"):
            P = GABLE[::-1]
            lv.quads(k, [[(a[0], 0, a[1]), (a[0], 0.4, a[1]), (b[0], 0.4, b[1]), (b[0], 0, b[1])][::-1] for a, b in zip(P[:-1], P[1:])])
    with k.use("plain"):
        lv.poly_face(k, green.intersection(sbox(-W, TERRACE - 0.2, W, 30)), 0.4, flip=True)
    back = {0: 0.3, 1: -0.04}[k.lod]
    # gate of iron before dark glass, cellar window, window of the ground floor
    pane(k, house, {0: 0.25, 1: -0.04}[k.lod], "blind")
    for q in (gate, vent):
        pane(k, q, back, "shop")
        if not k.lod:
            with k.use("grille"):
                lv.poly_face(k, q, 0.2, uv0=q.bounds[:2])
    if not k.lod:
        with k.use("iron"):
            c = -3.88
            lines = [LineString([(c, 0.05), (c, 3.0)]), LineString([(c - 0.89, 3.0), (c + 0.89, 3.0)]), LineString([(c - 0.89, 3.9), (c + 0.89, 3.9)]), LineString([(c - 0.86, 0.05), (c - 0.86, 4.0)]), LineString([(c + 0.86, 0.05), (c + 0.86, 4.0)])]
            for q in (-1, 1):
                lines += [LineString([(c + q * u, z) for u, z in bent(*w)]) for w in (((0.05, 2.9), (0.3, 2.3), (0.36, 1.6), (0.2, 1.2), (0.45, 0.8), (0.82, 1.25)), ((0.82, 2.9), (0.6, 2.2), (0.72, 1.5), (0.5, 0.5)), ((0.06, 0.4), (0.3, 0.75), (0.7, 0.3)), ((0.4, 3.0), (0.55, 2.6), (0.82, 2.4)))]
            lv.poly_face(k, unary_union([q.buffer(0.045, cap_style="flat", quad_segs=1) for q in lines]).simplify(0.01).intersection(gate), 0.16)
    for q, x, w in shops:
        shop_window(k, q, x, w)
    shop_heads(k)


def pieces(k, poly, rows, holes):
    """Wall with openings of any shape (holes: without reveal and pane) and rows of windows, some of them with closed shutters."""
    ops, shut = [], []
    for r in rows:
        for x in r.xs:
            o = s.SHAPES[r.kind](x, r.z, r.w, r.h)
            (shut if (x, r.z) in SHUT else ops).append(o)
    if k.lod:
        lv.poly_face(k, poly, 0)
        for o in ops + shut:
            pane(k, o[0].simplify(0.1), -0.05, "blind" if o in shut else "glass")
        return
    gone = unary_union([*holes, *[o[0] for o in ops + shut]])
    lv.poly_face(k, poly.difference(gone), 0)
    for o in ops + shut:
        d = 0.12 if o in shut else 0.24
        lv.rim(k, o[0], 0, d)
        pane(k, o[0], d, "blind" if o in shut else "glass")


def horseshoe(k, hole=False):
    """Window of the third floor in its ring of ribbed plaster, which runs down to the loggia below."""
    c, z = -5.76, 16.75
    n = 14 if k.lod == 0 else 8
    at = lambda r, t: (c + r * math.cos(t), z + r * math.sin(t))
    ring = Polygon([*[at(1.4, t) for t in np.linspace(-0.62, math.pi + 0.62, n + 1)], (c - 1.05, 13.65), (c + 1.05, 13.65)])
    glass = Polygon([(c - 1.0, 15.85), (c + 1.0, 15.85), *[(c + 1.05 * math.cos(t), z + 1.05 * math.sin(t)) for t in np.linspace(-0.15, math.pi + 0.15, n - 1)]])
    if hole:
        return [glass]
    with k.use("rough"):
        lv.poly_face(k, ring.difference(glass) if k.lod == 0 else ring, -0.05)
    pane(k, glass, 0.2 if k.lod == 0 else -0.09, "glass")
    if not k.lod:
        with k.use("rough"):
            lv.rim(k, glass, -0.05, 0.2)
        with k.use("tile"):
            s.slab(k, c - 1.15, c + 1.15, 15.72, 15.86, 0.16)


def bent(*p, n=2):
    """Smooth line through points (Catmull-Rom), n pieces between two of them."""
    P = np.array([p[0], *p, p[-1]], float)
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, e = P[i - 1:i + 3]
        for t in np.arange(n) / n:
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3)))
    return [*out, tuple(P[-1])]


def shop_window(k, shape, x, w):
    """Shop window with a door in the middle and the curved bars of the wooden frame."""
    pane(k, shape, 0.22 if k.lod == 0 else -0.04, "shop")
    if k.lod:
        return
    a = w / 2
    line = lambda *p: LineString([(x + u, z) for u, z in p])
    top = 4.95
    bars = [shape.exterior]
    d = 0.5                                                              # half width of the door
    bars += [line((-d, 0.1), (-d, 2.75)), line((d, 0.1), (d, 2.75)), line((-d, 2.2), (d, 2.2)), line((-a, 0.75), (-d, 0.75)), line((d, 0.75), (a, 0.75)), line((-d, 0.9), (d, 0.9))]
    for q in (-1, 1):                                                     # the two big curves from the sides over the door up to the head
        bars.append(line(*[(q * u, z) for u, z in bent((a, 2.72), (a * 0.7, 2.72), (d * 1.15, 3.0), (d * 0.95, 3.4), (d * 1.1, 3.95), (d * 1.55, 4.45), (d * 1.75, top))]))
        for i, (u, z) in enumerate(((0.985, 3.35), (0.92, 3.85), (0.8, 4.3))):         # fans at the sides
            bars.append(line(*[(q * u, z) for u, z in bent((a * u, z), (a * (u * 0.72 + 0.1), z - 0.12), (a * (u * 0.5 + 0.12), z - 0.42), (d * (1.0 + 0.1 * i), z - 0.62 + 0.05 * i))]))
        bars.append(line(*[(q * u, z) for u, z in bent((a * 0.62, 2.74), (a * 0.72, 3.3), (a * 0.62, 3.9), (a * 0.5, 4.3))]))
    for i in range(5):                                                    # arcs over the door
        z, h = 2.95 + 0.37 * i, d * (0.98 + 0.08 * i * i / 4)
        bars.append(line(*[(h * math.cos(t), z + 0.3 * math.sin(t)) for t in np.linspace(math.pi, 0, 7)]))
    fine = unary_union([q.buffer(0.045 if i else 0.09, cap_style="flat", quad_segs=1, join_style="mitre") for i, q in enumerate(bars)]).intersection(shape)
    with k.use("wood"):
        lv.poly_face(k, fine.simplify(0.012), 0.13)
        lv.poly_face(k, sbox(x - a, 0.1, x - d, 0.7), 0.15); lv.poly_face(k, sbox(x + d, 0.1, x + a, 0.7), 0.15); lv.poly_face(k, sbox(x - d, 0.1, x + d, 0.88), 0.15)
    k.lamp(x, -0.9, 3.4, 8)


def shop_heads(k):
    """Green plaster over the shop windows: a beam with bunches of flowers at its ends."""
    if k.lod == 2:
        return
    n = 10 if k.lod == 0 else 6
    for x, w, z1, out in ((0.06, 3.1, 5.1, 0.0), (5.46, 3.8, 5.5, 0.35)):
        rise = 2.08 if x < 1 else 2.03
        hole = Polygon([(x - w / 2, 2.0), (x + w / 2, 2.0), *[(x + w / 2 * math.cos(t), 2.9 + rise * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]])
        with k.use("green"):
            lv.poly_face(k, sbox(x - w / 2 - out, 3.0 if out == 0 else 2.95, x + w / 2 + out, z1).difference(hole), -0.05)
            if out:
                s.slab(k, 3.2, 7.95, 5.5, 5.95, 0.24)
        if k.lod == 0:
            with k.use("ears"):
                for q in (-1, 1):
                    cx, cz = (x + q * (w / 2 - 0.25), 4.75) if not out else (x + q * (w / 2 + 0.12), 5.6)
                    for u, v, r in ((0, 0, 0.17), (0.2, 0.16, 0.15), (-0.16, 0.2, 0.15), (0.05, -0.27, 0.13)):
                        flower(k, cx - u * q, cz + v, r, 0.26 if out else 0.05)
            if out:
                with k.use("ears"):
                    for g in g8.letters("BEDŐ-HÁZ", 0.24, gap=0.35):
                        lv.poly_face(k, lv.shapely.affinity.translate(g, x, 5.12), -0.08)


def flower(k, x, z, r, y):
    c = [(x + r * math.cos(t), -y, z + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]]
    lv.tris(k, [[c[i], c[(i + 1) % 6], (x, -y - 0.09, z)] for i in range(6)])


# ---- balconies on the left ------------------------------------------------------------------------------------------------------------------------

def balconies(k):
    if k.lod == 2:
        with k.use("plain"):
            k.box(2.9, 0.9, 0.95, -6.15, -0.45, 6.35, bottom=True)
        with k.use("majolica"):
            k.box(2.4, 0.95, 2.0, -5.9, -0.47, 10.2, bottom=True)
        with k.use("dark"):
            k.box(1.4, 0.75, 3.8, -4.72, -0.37, 18.6, bottom=True)
        return
    with k.use("plain"):                                                  # first floor: stone balcony on two brackets
        k.box(2.95, 0.95, 0.25, -6.15, -0.47, 6.22, bottom=True)
        for x in (-7.4, -4.9):
            lv.slab_yz(k, x, 0.42, [(0, 4.8), (0.28, 4.95), (0.5, 5.6), (0.78, 5.95), (0.8, 6.22), (0, 6.22)])
        y = -0.86
        k.box(2.95, 0.16, 0.2, -6.15, y, 7.12, bottom=True); k.box(2.95, 0.14, 0.16, -6.15, y, 6.47)
        for i in range(8 if k.lod == 0 else 0):
            k.box(0.17, 0.12, 0.5, -7.35 + 2.4 * i / 7, y, 6.62, top=False)
        for x in (-7.5, -4.8):
            k.box(0.3, 0.95, 0.9, x, -0.5, 6.46)
    if k.lod:
        with k.use("plain"):
            k.box(2.4, 0.1, 0.5, -6.15, y, 6.62)
    # second floor: round balcony with a railing of blue majolica
    n = 9 if k.lod == 0 else 5
    with k.at(-5.88, 0, 0, scale=(1.24, 1.0, 1.0)):
        with k.use("plain"):
            k.lathe([(0.0, 10.2), (0.72, 10.05), (0.9, 9.95), (0.98, 10.85)], n, a0=180, a1=360, crease=40)
        with k.use("majolica"):
            k.lathe([(1.0, 10.85), (1.06, 10.9), (1.06, 11.0), (0.98, 11.03), (0.0, 11.03)], n, a0=180, a1=360, crease=40)
            k.lathe([(1.02, 12.0), (1.1, 12.04), (1.02, 12.1), (0.94, 12.06)], n, a0=180, a1=360, crease=40)
        with k.use("lace"):
            k.lathe([(1.0, 11.03), (1.08, 11.4), (1.02, 12.02)], n, a0=180, a1=360, crease=80)
            t = np.linspace(math.pi, 2 * math.pi, n + 1)
            for a, b in zip(t[:-1], t[1:]):
                for r0, r1, z0, z1 in ((0.98, 1.06, 11.03, 11.4), (1.06, 1.0, 11.4, 12.02)):
                    k.face([(r0 * math.cos(b), r0 * math.sin(b), z0), (r0 * math.cos(a), r0 * math.sin(a), z0), (r1 * math.cos(a), r1 * math.sin(a), z1), (r1 * math.cos(b), r1 * math.sin(b), z1)])
        if k.lod == 0:
            with k.use("tile"):
                for t in np.linspace(math.pi + 0.2, 2 * math.pi - 0.2, 8):
                    with k.at(1.1 * math.cos(t), 1.1 * math.sin(t), 11.72, yaw=math.degrees(t) + 90):
                        flower(k, 0, 0, 0.12, 0.0)
    wooden_bay(k)


def wooden_bay(k):
    """Fourth floor: a small wooden bay window with a balcony on its roof, under the arch of the gable."""
    P = [(-5.5, 0.0), (-5.2, -0.75), (-4.25, -0.75), (-3.95, 0.0)]
    with k.use("green"):
        low = [(-5.0, 0.0), (-4.95, -0.25), (-4.5, -0.25), (-4.45, 0.0)]
        for i in range(3):
            lv.quads(k, [[(*low[i], 18.35), (*low[i + 1], 18.35), (*P[i + 1], 18.95), (*P[i], 18.95)]])
        k.flat(low, 18.35, up=False)
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b) as L:
            with k.use("dark"):
                lv.poly_face(k, sbox(0, 18.95, L, 21.25), 0)
            pane(k, sbox(0.12, 19.25, L - 0.12, 20.95), -0.03, "glass")
            if not k.lod:
                with k.use("tile"):
                    s.slab(k, 0, L, 18.9, 19.03, 0.08)
    with k.use("dark"):
        e = [(-5.85, 0.0), (-5.45, -1.05), (-4.0, -1.05), (-3.6, 0.0)]
        k.prism(e, 21.25, 21.45, bottom=True)
        for i in range(3):                                                # railing of the balcony on it
            with k.along(e[i], e[i + 1]) as L:
                for z in (21.95, 22.3):
                    k.box(L, 0.08, 0.13, L / 2, 0.05, z, bottom=True)
                if k.lod == 0:
                    for u in np.linspace(0.08, L - 0.08, 4 if i == 1 else 3):
                        k.box(0.1, 0.09, 0.95, u, 0.05, 21.45, top=False)


# ---- the bay ----------------------------------------------------------------------------------------------------------------------------------------

def belly(k):
    """Underside of the bay: a barrel under the glazed part, a faceted bowl under the turret."""
    top, n = 6.95, 5 if k.lod == 0 else 3
    t = np.linspace(0, math.pi / 2, n + 1)
    prof = [(1.42 * math.cos(q) ** 0.8, 6.35 - 1.65 * math.sin(q)) for q in t]                      # (out, z) from the front down to the wall
    with k.use("green"):
        x0, x1 = -1.7, 3.0
        P = [(1.42, top), *prof]
        for (a, za), (b, zb) in zip(P[:-1], P[1:]):
            lv.quads(k, [[(x0, -b, zb), (x1, -b, zb), (x1, -a, za), (x0, -a, za)]])
        with k.along((x1, -1.5), (x1, 0.0)):                                # right end
            lv.poly_face(k, Polygon([(1.5 - a, z) for a, z in P] + [(1.5, 4.7), (1.5, top)]).buffer(0), 0)
        rings = [(1.1, top), (1.13, 6.75), (1.0, 6.45), (0.98, 6.1), (0.62, 5.2), (0.3, 4.75)] if k.lod == 0 else [(1.1, top), (1.0, 6.2), (0.3, 4.75)]
        c = (-1.7, 0.0)
        ring = lambda f: [(c[0] + (x - c[0]) * f, y * f) for x, y in BAY[:3]] + [(c[0] + 1.0 * f, 0.0)]
        for (f, z), (g, y) in zip(rings[:-1], rings[1:]):
            a, b = ring(f), ring(g)
            lv.quads(k, [[(*b[i], y), (*b[i + 1], y), (*a[i + 1], z), (*a[i], z)] for i in range(3)])


def bay(k):
    belly(k)
    lo, hi = 6.95, 14.6
    # turret of the first and second floor
    for i in range(2):
        with k.along(BAY[i], BAY[i + 1]) as L:
            w = 0.62
            rows = [Row((L / 2,), 7.4, w, 2.5, "seg", frame=0, sill=0), Row((L / 2,), 12.15, w, 2.0, "seg", frame=0, sill=0)]
            with k.use("rough"):
                s.front(k, L, lo, hi, rows, depth=0.16)
            if k.lod < 2:
                with k.use("frieze"):
                    s.slab(k, 0, L, 11.0, 11.65, 0.09, ends=False)
                with k.use("tile"):
                    s.slab(k, 0, L, 11.65, 11.78, 0.13, ends=False)
                    s.slab(k, L / 2 - 0.42, L / 2 + 0.42, 7.22, 7.4, 0.12)
                with k.use("green"):
                    lv.poly_face(k, sbox(0, 9.95, L, 10.35), -0.03)
    # glazed part with majolica pillars
    x0, x1 = BAY[2][0], BAY[3][0]
    with k.at(x0, BAY[2][1]):
        L = x1 - x0
        if k.lod == 2:
            with k.use("pillar"):
                lv.poly_face(k, sbox(0, lo, L, hi), 0)
            for z, h in ((7.2, 2.4), (11.75, 2.1)):
                pane(k, sbox(0.15, z, L - 0.3, z + h), -0.06, "glass")
            with k.use("frieze"):
                lv.poly_face(k, sbox(0, 10.3, L, 11.6), -0.06)
        else:
            cols = [(0.0, 0.14), (1.0, 1.24), (2.16, 2.4), (3.46, 3.9)]      # pillars from .. to
            with k.use("green"):
                lv.poly_face(k, sbox(0, 9.6, L, 11.7), 0.02)
            for (a, b), (c, d) in zip(cols[:-1], cols[1:]):
                pane(k, sbox(b, 7.15, c, 9.65), 0.1 if k.lod == 0 else 0.0, "glass"); pane(k, sbox(b, 11.7, c, 13.9), 0.1 if k.lod == 0 else 0.0, "blind")
                if k.lod == 0:
                    m, h = (b + c) / 2, (c - b) / 2                          # pointed arches of openwork over the windows of the first floor
                    leaf = Polygon([(b, 9.85), (c, 9.85), *[(m + h * math.cos(t), 9.95 + 0.95 * math.sin(t) ** 1.4) for t in np.linspace(0, math.pi, 9)]])
                    with k.use("frieze"):
                        lv.poly_face(k, sbox(b, 9.95, c, 11.62).difference(leaf), -0.07)
                        lv.poly_face(k, sbox(b, 9.62, c, 9.85), -0.07)
            with k.use("frieze"):
                if k.lod:
                    lv.poly_face(k, sbox(0, 10.6, L, 11.62), -0.07)
                lv.poly_face(k, sbox(0, 13.9, L, 14.25), -0.07)
            with k.use("pillar"):
                for a, b in cols:
                    s.slab(k, a, b, lo, 14.3, 0.14, top=False, bottom=False)
            with k.use("tile"):
                s.slab(k, 0, L + 0.05, 6.95, 7.15, 0.2)
    with k.along(BAY[3], BAY[4]) as L:
        with k.use("pillar"):
            lv.poly_face(k, sbox(0, lo, L, hi), 0)
        if k.lod < 2:
            pane(k, sbox(0.25, 7.2, L - 0.25, 9.6), -0.03, "glass"); pane(k, sbox(0.25, 11.75, L - 0.25, 13.8), -0.03, "glass")
    # eaves with red tiles, and the balcony on it
    xa, xb = x0 - 0.35, x1 + 0.45
    y0, y1 = -1.95, -1.1
    with k.use("redtile"):
        lv.quads(k, [[(xa, y0, 14.35), (xb, y0, 14.35), (xb - 0.5, y1, 14.9), (xa + 0.3, y1, 14.9)], [(xb, y0, 14.35), (xb, 0, 14.35), (xb - 0.5, 0, 14.9), (xb - 0.5, y1, 14.9)]])
    with k.use("dark"):
        lv.quads(k, [[(xa, 0, 14.28), (xb, 0, 14.28), (xb, y0, 14.28), (xa, y0, 14.28)]])
        s.slab(k, xa, xb, 14.22, 14.36, 0.06, y=y0)
    with k.use("majolica"):
        k.flat([(x0 - 0.1, y1 - 0.1), (x1 - 0.1, y1 - 0.1), (x1 - 0.1, 0), (x0 - 0.1, 0)], 14.92)
        for a, b in (((x0 + 0.1, y1), (x1 - 0.15, y1)), ((x1 - 0.15, y1), (x1 - 0.15, 0))):
            with k.along(a, b) as L:
                if k.lod < 2:
                    k.box(L, 0.13, 0.12, L / 2, 0, 15.95, bottom=True); k.box(L, 0.12, 0.12, L / 2, 0, 14.95)
                    for u in np.linspace(0.1, L - 0.1, 4 if L > 2 else 2):
                        k.box(0.17, 0.16, 1.1, u, 0, 14.95)
                with k.use("lace"):
                    lv.poly_face(k, sbox(0, 14.95, L, 15.95), -0.02); lv.poly_face(k, sbox(0, 14.95, L, 15.95), 0.02, flip=True)
    # turret of the third floor and its parapet
    for i in range(4):
        with k.along(TUR[i], TUR[i + 1]) as L:
            rows = [Row((L / 2,), 15.8, 0.6, 1.95, "seg", frame=0, sill=0)] if i < 3 else []
            with k.use("rough"):
                s.front(k, L, hi - 0.2, 18.5, rows, depth=0.16)
            with k.use("green"):
                lv.poly_face(k, sbox(0, 17.95, L, 18.5), -0.03)
    out = [(-3.35, 0.0), (-2.68, -1.38), (-1.0, -1.38), (-0.2, -0.7), (-0.05, 0.0)]
    with k.use("green"):
        for i in range(4):
            lv.quads(k, [[(*TUR[i], 18.45), (*TUR[i + 1], 18.45), (*out[i + 1], 18.9), (*out[i], 18.9)], [(*out[i], 18.9), (*out[i + 1], 18.9), (*out[i + 1], 19.6), (*out[i], 19.6)]])
        k.flat(out, 19.3)
    if k.lod < 2:
        for i in range(4):
            with k.along(out[i], out[i + 1]) as L:
                with k.use("tile"):
                    s.slab(k, 0, L, 19.6, 19.72, 0.08, ends=False)
                with k.use("majolica"):
                    k.box(L, 0.1, 0.1, L / 2, 0.08, 20.0, bottom=True)
                    for u in (0.05, L / 2):
                        k.box(0.08, 0.08, 0.35, u, 0.08, 19.72)
        with k.use("majolica"):                                           # two carved posts before the window of the fourth floor
            for x in (-2.75, -0.55):
                k.box(0.3, 0.32, 1.75, x, -0.3, 19.7)
                k.lathe([(0.2, 21.45), (0.19, 21.75), (0.0, 22.0)], 6, x, -0.3, crease=50)
            k.box(2.0, 0.25, 0.22, -1.65, -0.25, 20.95, bottom=True)
        pane(k, sbox(-2.6, 19.5, -0.7, 20.95), -0.12, "blind")


# ---- behind the front ----------------------------------------------------------------------------------------------------------------------------

def pergola(k):
    """Timber roof over the terrace behind the low part of the gable."""
    x0, x1 = 0.55, 7.1
    with k.use("dark"):
        q = [(x0, -1.0, 24.05), (x1, -1.0, 24.05), (x1, 3.6, 24.75), (x0, 3.6, 24.75)]
        lv.quads(k, [q, [(x, y, z - 0.14) for x, y, z in q[::-1]], [(x0, -1.0, 23.91), (x1, -1.0, 23.91), (x1, -1.0, 24.05), (x0, -1.0, 24.05)],
                     [(x1, -1.0, 23.91), (x1, 3.6, 24.61), (x1, 3.6, 24.75), (x1, -1.0, 24.05)], [(x0, 3.6, 24.61), (x0, -1.0, 23.91), (x0, -1.0, 24.05), (x0, 3.6, 24.75)]])
        if k.lod < 2:
            for x in np.linspace(x0 + 0.25, x1 - 0.25, 9 if k.lod == 0 else 4):
                k.beam((x, -0.95, 23.84), (x, 3.5, 24.5), 0.12, 0.16, caps=k.lod == 0)
            for x in (x0 + 0.15, 2.6, 4.7, x1 - 0.15):
                k.box(0.2, 0.22, 1.2, x, 0.2, 22.9)
            k.box(x1 - x0, 0.16, 0.2, (x0 + x1) / 2, 0.2, 23.75, bottom=True)
            for a, b in ((0.8, 2.5), (2.7, 4.6), (4.8, 6.85)) if k.lod == 0 else ():
                m, h = (a + b) / 2, (b - a) / 2
                lv.poly_face(k, sbox(a, 23.35, b, 23.8).difference(Polygon([(m + h * math.cos(t), 23.3 + 0.36 * math.sin(t)) for t in np.linspace(0, math.pi, 8)])), 0.18)


def body(k):
    """Walls towards the neighbours, the yard, roofs and the look-out."""
    with k.use("plain"):
        for a, b in zip(PLAN[1:], PLAN[2:] + PLAN[:1]):
            with k.along(a, b) as L:
                lv.poly_face(k, sbox(0, FOOT, L, TERRACE), 0)
        Y = YARD[::-1]
        for a, b in zip(Y, Y[1:] + Y[:1]):
            with k.along(a, b) as L:
                lv.poly_face(k, sbox(0, FOOT, L, TERRACE), 0)
                for z in (1.5, 6.5, 11.0, 15.0, 19.0):
                    s.far_row(k, Row(s.spread(L, 3 if L > 6 else 2), z, 1.2, 2.1), -0.04)
    with k.use("zinc"):
        k.flat(Polygon(PLAN).difference(Polygon(YARD)), TERRACE)
    with k.use("roof"):                                                   # tiled roof behind the terrace
        a, b = (-8.7, 4.5, 8.6, 18.5), 26.0
        s.hip(k, a[0], a[2], a[1], a[3], TERRACE - 0.05, b, 5.0)
    with k.use("green"):                                                  # look-out
        k.box(5.6, 5.6, 5.2, 0.6, 11.3, TERRACE)
    pane(k, sbox(-1.7, 26.3, 2.9, 27.3), 8.44, "glass")
    with k.use("zinc"):
        o, i = [(-3.0, 7.7), (4.2, 7.7), (4.2, 14.9), (-3.0, 14.9)], [(-1.5, 9.2), (2.7, 9.2), (2.7, 13.4), (-1.5, 13.4)]
        g8.skirt(k, o, 27.5, i, 28.1)
        k.flat(o, 27.48, up=False)
    with k.use("roof"):
        k.pyramid(i, 2.6, 28.1)


def build(k):
    materials(k)
    wall_front(k)
    balconies(k)
    bay(k)
    pergola(k)
    body(k)


if __name__ == "__main__":
    s.write("bedo_house", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r12981"], info={"name": "Bedő-ház", "name_en": "Bedő House", "year": 1903, "architect": "Vidor Emil"})
