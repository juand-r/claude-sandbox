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
import shared_known_carved as cv  # noqa: E402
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
GREEN = "#b5cab6"
CLEAN = 0.7                                                                # roughness of the painted plaster: up to 0.7 the shader adds no streaks and soot


def materials(k):
    k.material("green", GREEN, vary=0.03, rough=CLEAN)
    k.material("ears", "#ccd7c5", pattern="ashlar", size=(0.42, 0.27), line=0.008, vary=0.04, rough=CLEAN)
    k.material("rough", "#8f9a86", pattern="rustic", size=(40.0, 0.05), line=0.004, strength=0.28, vary=0.04, rough=CLEAN)       # combed plaster
    k.material("stone", "#c2b4a0", pattern="ashlar", size=(0.95, 0.46), line=0.01, vary=0.08)
    k.material("socle", "#c6bcae", pattern="ashlar", size=(1.6, 1.2), line=0.01, vary=0.05)
    k.material("tile", "#b0693a", rough=0.35, pattern="tiles", size=(0.14, 0.16), vary=0.16)
    k.material("majolica", "#33505a", rough=0.3, vary=0.14)
    k.material("field", "#42605f", rough=0.3, vary=0.16)
    k.material("leafage", "#688a80", rough=0.35, vary=0.14)
    k.material("blossom", "#a9643c", rough=0.35, vary=0.14)
    k.material("gold", "#c9a04c", rough=0.4, vary=0.1)
    k.material("white", "#dcd9cd", vary=0.04, rough=CLEAN)
    k.material("pillar", "#4b444b", rough=0.3, pattern="ashlar", size=(0.6, 0.42), line=0.012, vary=0.12)
    k.material("wood", "#a8703c", rough=0.55, vary=0.1)
    k.material("oak", "#8d6b47", rough=0.6, vary=0.1)
    k.material("dark", "#5b4434", rough=0.6, pattern="planks", size=(0.2, 3.0), line=0.012, vary=0.12)
    k.material("glass", "#2d3335", rough=0.1, kind="window", pattern="panes", size=(0.55, 1.1), color2="#7a5f45", line=0.085, lit=0.45, sash="transom")
    k.material("greyglass", "#2d3335", rough=0.1, kind="window", pattern="panes", size=(0.8, 1.4), color2="#948a78", line=0.085, lit=0.45, sash="transom")
    k.material("redglass", "#2d3335", rough=0.1, kind="window", pattern="panes", size=(0.6, 1.1), color2="#834a33", line=0.09, lit=0.45, sash="transom")
    k.material("shop", "#2a2e30", rough=0.1, kind="window", pattern="panes", size=(6.0, 6.0), color2="#6f4a2a", line=0.05, lit=0.85, inside="hall")
    k.material("blind", "#a07263", rough=0.6, pattern="rustic", size=(9.0, 0.085), line=0.007, strength=0.9, vary=0.01)
    k.material("slats", "#8a6c50", rough=0.6, pattern="rustic", size=(9.0, 0.085), line=0.007, strength=0.9, vary=0.01)
    k.material("iron", "#33373a", rough=0.45, metal=0.5)
    k.material("grille", "#2c3032", rough=0.5, metal=0.3, pattern="lattice", size=(0.13, 1000.0), line=0.03)
    k.material("redtile", "#ab544c", pattern="tiles", size=(0.2, 0.22), vary=0.12)
    k.material("roof", "#64493b", pattern="tiles", size=(0.24, 0.26), vary=0.3)
    k.material("zinc", "#98a0a3", rough=0.5, metal=0.3, pattern="seams", size=(0.6, 3.0), vary=0.05)
    k.material("plain", "#d3cec0", vary=0.05, rough=CLEAN)
    k.material("lamp", "#ffdca6", kind="light", lit=0.9)
    k.material("letters", "#666a6e", rough=0.5, vary=0.05)
    k.material("pot", "#a9694b", vary=0.08)
    k.material("box", "#3f5a33", vary=0.25)
    k.material("awning", "#2f4a42", rough=0.6, pattern="seams", size=(0.5, 4.0), vary=0.05)
    s.rows_material(k, GREEN)


# ---- windows of the flat part of the front ----------------------------------------------------------------------------------------------------

RIGHT = [Row((4.11, 6.89), 7.15, 1.28, 2.55, "seg", frame=0, sill=0), Row((4.06, 6.81), 11.6, 1.25, 2.25, "seg", frame=0, sill=0),
         Row((3.82, 6.48), 15.5, 1.2, 2.1, "seg", frame=0, sill=0), Row((1.2,), 14.95, 1.1, 2.4, "seg", frame=0, sill=0), Row((1.16, 3.81, 6.41), 19.4, 1.1, 1.85, "seg", frame=0, sill=0)]
LEFT = [Row((-6.09,), 6.6, 1.77, 3.2, "arch", frame=0, sill=0, bars=(3, 0.3, 1)), Row((-5.8,), 10.95, 2.05, 2.7, "seg", frame=0, sill=0, glass="redglass", bars=(3, 0.3, 1)), Row((-6.13,), 19.45, 0.75, 1.45, frame=0, sill=0), Row((-1.55,), 23.5, 1.1, 0.75, frame=0, sill=0, bars=(2, 0, 1))]
SHUT = {(4.11, 7.15): (0.96, "slats"), (6.89, 7.15): (0.96, "slats"), (4.06, 11.6): (0.9, "blind"), (6.81, 11.6): (0.92, "blind"), (3.82, 15.5): (0.4, "slats"), (6.48, 15.5): (0.95, "slats"), (1.2, 14.95): (0.85, "slats"),
        (1.16, 19.4): (0.93, "blind"), (3.81, 19.4): (0.97, "blind"), (6.41, 19.4): (0.97, "blind"), (-6.13, 19.45): (0.45, "slats")}             # roller shutters: closed share of the window, material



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
    """Light raised band round the head of a window that ends in two ears; on the upper floors the sill ends in two curls."""
    if k.lod:
        return
    p = s.SHAPES[r.kind](x, r.z, r.w, r.h)[0]
    top, w = r.z + r.h, r.w / 2
    band = p.buffer(0.27, join_style="round", quad_segs=2).union(sbox(x - w - 0.5, top - 0.85, x + w + 0.5, top - 0.5)).difference(p).intersection(sbox(x - 9, top - 0.85, x + 9, top + 1))
    with k.use("ears"):
        g8.relief(k, band.simplify(0.02), 0.05)
    if r.z > 15:
        with k.use("white"):
            for q in (-1, 1):
                for u, v, a in ((0.24, -0.17, 0.12), (0.4, -0.2, 0.09)):
                    lv.poly_face(k, s.disc(x + q * (w + u), r.z + v, a, 8).difference(s.disc(x + q * (w + u), r.z + v, a * 0.55, 6)), -0.05)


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
                pane(k, sbox(x - r.w / 2, r.z, x + r.w / 2, r.z + r.h), -0.06, SHUT[x, r.z][1] if SHUT.get((x, r.z), (0,))[0] > 0.5 else "glass")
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
    if k.lod == 0:                                                         # three-part window behind the stone balcony, its middle shutter half down
        pane(k, sbox(-6.47, 8.15, -5.71, 9.75), 0.2, "slats")
        with k.use("white"):                                              # light band along the whole edge of the gable
            g8.relief(k, LineString(GABLE[1:-1]).buffer(0.34, cap_style="flat", join_style="mitre").intersection(green).simplify(0.03), 0.07)
        for x, z0, z1 in ((-8.8, 0.2, 21.9), (8.8, 0.2, 22.3), (3.1, 0.1, 5.3)):
            s.downpipe(k, x, z0, z1, r=0.045, funnel=z1 > 9)
    for r in RIGHT:
        for x in r.xs if r.xs != (1.2,) else ():
            tile_sill(k, x, r.z, r.w + 0.25)
    tile_sill(k, -6.27, 2.68, 1.85)
    tile_sill(k, -6.13, 19.45, 0.95)
    with k.use("socle"):
        for a, b in ((-W, -7.15), (-5.4, -4.82), (-2.94, -1.55), (1.67, 3.5), (7.42, W)):
            s.slab(k, a, b, FOOT, 1.1, 0.05, bottom=False)
    if not k.lod:
        with k.use("socle"):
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
    pane(k, house, {0: 0.25, 1: -0.04}[k.lod], "slats")
    for q in (gate, vent):
        pane(k, q, back, "shop")
        if not k.lod:
            with k.use("grille"):
                lv.poly_face(k, q, 0.2, uv0=q.bounds[:2])
    if not k.lod:                                                         # iron gate with plants, grille of cells before the cellar window
        m = -3.88
        on = lambda q, *p: LineString([(m + q * u, z) for u, z in bent(*p)])
        edge = lambda *p: LineString([(m + u, z) for u, z in p])
        thick = [edge((-0.89, 3.05), (0.89, 3.05)), edge((-0.89, 3.98), (0.89, 3.98)), edge((-0.85, 0.02), (-0.85, 4.0)), edge((0.85, 0.02), (0.85, 4.0)), edge((-0.85, 0.05), (0.85, 0.05)), edge((-0.07, 0.02), (-0.07, 3.05)), edge((0.07, 0.02), (0.07, 3.05)), edge((0, 3.05), (0, 3.95))]
        thin = [edge((0.84 * u, 4.06), (0.84 * u, 5.0)) for u in (-0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75)]
        buds = [s.disc(m + 0.84 * u, 4.1, 0.035, 6) for u in (-0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75)]
        for q in (-1, 1):                                                   # each leaf: rods that fan out from a knot of leaves in the middle and end in buds, a shell of curved bars below it, a row of rosettes at the foot
            thick += [on(q, (0.05, 1.78), (0.24, 1.72), (0.3, 1.55), (0.16, 1.45), (0.05, 1.5)), on(q, (0.1, 1.2), (0.45, 1.26), (0.72, 1.06), (0.83, 0.75)), on(q, (0.05, 0.3), (0.4, 0.34), (0.83, 0.26)), on(q, (0.1, 3.0), (0.16, 2.85), (0.34, 2.97))]
            thin += [on(q, (0.1, 1.95), (0.4, 2.35), (0.68, 2.72)), on(q, (0.14, 1.72), (0.42, 2.1), (0.68, 2.48)), on(q, (0.2, 1.66), (0.36, 1.92), (0.62, 2.16)), on(q, (0.04, 3.25), (0.4, 3.32), (0.6, 3.16), (0.84, 3.3)), on(q, (0.4, 3.0), (0.44, 2.55)), on(q, (0.58, 3.0), (0.6, 2.62)), on(q, (0.26, 3.0), (0.3, 2.3))]
            thin += [edge((q * u, z), (q * u, 1.2)) for u, z in ((0.36, 1.92), (0.48, 2.04), (0.6, 2.14), (0.74, 2.2))]
            thin += [on(q, (0.12, 0.42), (0.1 + 0.16 * i, 0.72 + 0.06 * i), (0.24 + 0.15 * i, 1.0 + 0.02 * i), (0.42 + 0.1 * i, 1.12 - 0.03 * i)) for i in range(4)] + [on(q, (0.16, 0.95), (0.4, 1.06), (0.62, 0.94), (0.72, 0.66), (0.52, 0.42), (0.28, 0.46))]
            buds += [s.disc(m + q * u, z, r, 7) for u, z, r in ((0.7, 2.75, 0.07), (0.7, 2.5, 0.065), (0.63, 2.17, 0.05), (0.49, 2.06, 0.04), (0.37, 1.94, 0.04), (0.12, 1.6, 0.08), (0.2, 0.17, 0.05), (0.38, 0.17, 0.05), (0.56, 0.17, 0.05), (0.73, 0.17, 0.05))]
        with k.use("iron"):
            lv.poly_face(k, unary_union([q.buffer(0.036, cap_style="flat", quad_segs=1) for q in thick] + [q.buffer(0.016, cap_style="flat", quad_segs=1) for q in thin] + buds).simplify(0.01).intersection(gate), 0.14)
            cells = [vent.exterior, *[LineString(q) for q in (((-7.2, 0.6), (-6.85, 0.62), (-6.6, 0.85), (-6.65, 1.2)), ((-6.85, 0.62), (-6.75, 0.35), (-6.9, 0.1)), ((-6.6, 0.85), (-6.25, 0.8), (-6.1, 1.2)), ((-6.25, 0.8), (-6.3, 0.45), (-6.0, 0.1)), ((-6.3, 0.45), (-6.75, 0.35)),
                                                              ((-5.9, 0.65), (-6.25, 0.8)), ((-5.9, 0.65), (-5.6, 1.0)), ((-5.9, 0.65), (-5.75, 0.35), (-5.35, 0.5)), ((-5.75, 0.35), (-5.7, 0.1)))]]
            lv.poly_face(k, unary_union([q.buffer(0.03, cap_style="flat", quad_segs=1) for q in cells]).intersection(vent), 0.1)
    for q, x, w in shops:
        shop_window(k, q, x, w)
    shop_heads(k)


def pieces(k, poly, rows, holes):
    """Wall with openings of any shape (holes: without reveal and pane) and rows of windows, many of them with a roller shutter."""
    ops = [(s.SHAPES[r.kind](x, r.z, r.w, r.h)[0], r, SHUT.get((x, r.z))) for r in rows for x in r.xs]
    if k.lod:
        lv.poly_face(k, poly, 0)
        for o, r, shut in ops:
            pane(k, o.simplify(0.1), -0.05, shut[1] if shut and shut[0] > 0.5 else r.glass or "glass")
        return
    lv.poly_face(k, poly.difference(unary_union([*holes, *[o for o, _, _ in ops]])), 0)
    for o, r, shut in ops:
        d = 0.55 if r.glass == "redglass" else 0.24                       # the loggia of the second floor is deep
        with k.use("rough") if d > 0.5 else k.at():
            lv.rim(k, o, 0, d)
        if shut:
            s.shaded(k, o, d, *shut, bars=r.bars)
        else:
            s.glazed(k, o, d, r.glass or "glass", *r.bars)


def horseshoe(k, hole=False):
    """Window of the third floor in its ring of ribbed plaster, which runs down to the loggia below."""
    c, z = -5.76, 16.75                                                    # middle of its round
    n = 14 if k.lod == 0 else 8
    at = lambda r, t: (c + r * math.cos(t), z + r * math.sin(t))
    ring = Polygon([*[at(1.4, t) for t in np.linspace(-0.62, math.pi + 0.62, n + 1)], (c - 1.05, 13.65), (c + 1.05, 13.65)])
    glass = Polygon([(c - 1.0, 15.85), (c + 1.0, 15.85), *[(c + 1.05 * math.cos(t), z + 1.05 * math.sin(t)) for t in np.linspace(-0.15, math.pi + 0.15, n - 1)]])
    if hole:
        return [glass]
    with k.use("rough"):
        lv.poly_face(k, ring.difference(glass) if k.lod == 0 else ring, -0.05)
    pane(k, glass, 0.12 if k.lod == 0 else -0.09, "slats")
    if not k.lod:
        with k.use("rough"):
            lv.rim(k, glass, -0.05, 0.12)
        with k.use("oak"):
            for x in (c - 0.36, c + 0.36):
                s.slab(k, x - 0.045, x + 0.045, 15.85, 17.7, 0.05, top=False, bottom=False, y=0.12)
        with k.use("blossom"):                                            # orange sill that turns up at both ends
            g8.relief(k, LineString([(c - 1.16, 16.25), (c - 1.14, 16.0), (c - 0.95, 15.82), (c + 0.95, 15.82), (c + 1.14, 16.0), (c + 1.16, 16.25)]).buffer(0.07, quad_segs=1), 0.14, -0.04)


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
    main = [0, 1, 2, 3, 4, 5, 6, 7, 12]                                     # the edge, the posts and rails of the door, the two big curves
    widths = [0.1 if i == 0 else 0.065 if i in main else 0.036 for i in range(len(bars))]
    shapes = [q.buffer(w_, cap_style="flat", quad_segs=1, join_style="mitre") for q, w_ in zip(bars, widths)]
    with k.use("wood"):
        g8.relief(k, unary_union([q for i, q in enumerate(shapes) if i in main]).intersection(shape).simplify(0.012), 0.12, 0.2)
        lv.poly_face(k, unary_union([q for i, q in enumerate(shapes) if i not in main]).intersection(shape).simplify(0.012), 0.13)
        for u0, u1 in ((x - a, x - d), (x + d, x + a)):                       # foot with a row of small square openings
            n = int((u1 - u0 - 0.1) / 0.24)
            u = u0 + (u1 - u0 - 0.24 * n) / 2
            lv.poly_face(k, sbox(u0, 0.1, u1, 0.72).difference(unary_union([sbox(u + 0.24 * i + 0.05, 0.42, u + 0.24 * i + 0.19, 0.56) for i in range(n)])), 0.12)
        lv.poly_face(k, sbox(x - d, 0.1, x + d, 0.88), 0.12)
    s.leaf_of_door(k, x - d + 0.02, x + d - 0.02, 0.12, 0.88, ((0.0, 1.0),), 0.03, "wood", 0.12)
    k.lamp(x, -0.9, 3.4, 8)


def shop_heads(k):
    """Green plaster over the shop windows: a beam with bunches of flowers at its ends, whose stems follow the arch."""
    if k.lod == 2:
        return
    n = 10 if k.lod == 0 else 6
    for x, w, z1, out in ((0.06, 3.1, 5.1, 0.0), (5.46, 3.8, 5.5, 0.35)):
        rise = 2.08 if x < 1 else 2.03
        hole = Polygon([(x - w / 2, 2.0), (x + w / 2, 2.0), *[(x + w / 2 * math.cos(t), 2.9 + rise * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]])
        with k.use("green"):
            g8.relief(k, sbox(x - w / 2 - out, 3.0 if out == 0 else 2.95, x + w / 2 + out, z1).difference(hole), 0.05)
            if out:
                s.slab(k, 3.2, 7.95, 5.5, 5.95, 0.24)
        for q in (-1, 1):
            cx, cz = (x + q * (w / 2 - 0.25), 4.72) if not out else (x + q * (w / 2 + 0.05), 5.62)
            spec = blossoms()
            if out:
                spec += [b for u in (0.0, 0.09, 0.19) for b in cv.rod([(-0.32 + 0.3 * u, -0.1), (-0.4 - u, -0.34), (-0.33 - u, -0.62), (-0.12 - 0.8 * u, -0.95), (0.04 - 0.4 * u, -1.35 + 0.3 * u), (0.08 - 0.2 * u, -1.9 + 1.5 * u)], 0.04, 0.022, y=-0.02)]
            cv.carve(k, [tuple(b) for b in spec] if q > 0 else cv.both(spec)[len(spec):], 1100 if out else 560, "green", cx, cz, -0.2 if out else -0.05, res=0.013, smooth=0.12, far=True)
        if out and k.lod == 0:
            with k.use("green"):                                              # ribbons that hang from the beam over the arch, and the thin lines that leave them for the corners
                for q in (-1, 1):
                    line = lambda *p: LineString([(x + q * u, z) for u, z in bent(*p)])
                    g8.relief(k, unary_union([line((1.24, 5.5), (1.24, 5.28), (1.16, 5.14), (1.2, 5.02), (1.1, 4.78)).buffer(0.035, cap_style="flat", quad_segs=1), line((1.16, 5.0), (1.45, 4.94), (1.75, 4.72), (1.92, 4.45)).buffer(0.014, cap_style="flat", quad_segs=1)]).difference(hole), 0.035, -0.05)
            with k.use("letters"):
                for g in g8.letters("BEDŐ-HÁZ", 0.27, gap=0.35):
                    g8.relief(k, lv.shapely.affinity.translate(g, x, 5.12), 0.05, -0.05)


def blossoms():
    """Bunch of an open flower, one with petals and three buds on stems that curl out of the corner of the beam, 0.8 m wide; on the left it is mirrored."""
    ring = lambda u, v, r, thick, y: cv.rod([(u + r * math.cos(t), v + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)], thick, y=y)
    out = [*ring(-0.02, 0.19, 0.11, 0.042, -0.07), *ring(-0.02, 0.19, 0.05, 0.026, -0.08), (-0.02, -0.02, 0.19, 0.13, 0.05, 0.13)]
    out += [(0.25 + 0.075 * math.cos(t), -0.07, 0.16 + 0.075 * math.sin(t), 0.056, 0.05, 0.056) for t in np.linspace(0, 2 * math.pi, 7)[:-1]] + [(0.25, -0.11, 0.16, 0.036, 0.03, 0.036)]
    for u, v, wide, high, turn in ((-0.31, 0.09, 0.075, 0.11, 40), (0.28, -0.08, 0.1, 0.085, 0), (0.12, -0.22, 0.12, 0.075, -25)):
        out.append((u, -0.07, v, wide, 0.07, high, 0, 0, turn))
    for line in (((-0.36, -0.1), (-0.16, -0.12), (-0.02, 0.0), (-0.03, 0.12)), ((-0.16, -0.12), (0.04, -0.1), (0.17, 0.0), (0.22, 0.1)), ((0.04, -0.1), (0.2, -0.1)), ((-0.3, -0.13), (-0.12, -0.2), (0.06, -0.22)), ((-0.36, -0.1), (-0.37, 0.0), (-0.33, 0.06))):
        out += cv.rod(line, 0.026, y=-0.04)
    return out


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
    with k.use("plain"):                                                  # first floor: stone balcony on two big brackets
        k.box(3.05, 1.0, 0.22, -6.15, -0.5, 6.2, bottom=True)
        if k.lod == 0:
            s.slab(k, -7.74, -4.56, 6.34, 6.48, 1.08)
        for x in (-7.35, -4.95):
            lv.slab_yz(k, x, 0.5, [(0, 4.45), (0.5, 4.5), (0.58, 4.75), (0.6, 5.5), (0.78, 5.95), (0.86, 6.2), (0, 6.2)])
        y = -0.88
        k.box(2.95, 0.2, 0.24, -6.15, y, 6.48); k.box(2.95, 0.2, 0.16, -6.15, y, 7.12, bottom=True)
        if k.lod == 0:                                                     # thick upright blocks between the rails, some of them cut short
            k.box(2.4, 0.13, 0.12, -6.15, y, 6.86, bottom=True)
            for i in range(4):
                k.box(0.3, 0.17, 0.42, -7.1 + 1.9 * i / 3, y, 6.72, top=False)
        for x in (-7.48, -4.82):
            k.box(0.36, 1.0, 0.86, x, -0.5, 6.46)
    if k.lod == 0:
        with k.use("iron"):
            k.beam((-7.55, y, 7.42), (-4.75, y, 7.42), 0.035)
            for x in (-7.5, -6.15, -4.8):
                k.box(0.03, 0.03, 0.16, x, y, 7.28)
    if k.lod:
        with k.use("plain"):
            k.box(2.4, 0.1, 0.5, -6.15, y, 6.62)
    # second floor: round balcony with a railing of blue majolica
    n = 10 if k.lod == 0 else 5
    a = np.linspace(math.pi, 2 * math.pi, n + 1)
    rim = lambda f=1.0: [(-5.88 + 1.24 * f * math.cos(t), f * math.sin(t)) for t in a]
    foot = [(x, y, 10.32 - 0.72 * ((x + 5.88) / 1.24) ** 2) for x, y in rim(0.98)]                # the foot is cut out like a flat arch below
    with k.use("plain"):
        g8.smooth(k, [(x, y, 10.9) for x, y, _ in foot] + foot, [f for i in range(n) for f in ((i, i + n + 1, i + n + 2), (i, i + n + 2, i + 1))])
        lv.quads(k, [[(*p[:2], p[2]), (p[0], 0, p[2]), (q[0], 0, q[2]), (*q[:2], q[2])] for p, q in zip(foot[:-1], foot[1:])])
    with k.at(-5.88, 0, 0, scale=(1.24, 1.0, 1.0)), k.use("majolica"):
        k.lathe([(0.98, 10.86), (1.07, 10.9), (1.07, 11.0), (0.98, 11.04), (0.0, 11.04)], n, a0=180, a1=360, crease=40)
        k.lathe([(1.03, 12.0), (1.08, 12.03), (1.03, 12.07), (0.98, 12.03)], n, a0=180, a1=360, crease=40)
    if k.lod:
        with k.use("grille"):
            lv.quads(k, [[(*p, 11.03), (*q, 11.03), (*q, 12.0), (*p, 12.0)] for p, q in zip(rim(1.03)[:-1], rim(1.03)[1:])])
    else:
        R = rim(1.05)
        for i, (p, q) in enumerate(zip(R[:-1], R[1:])):
            with k.along(p, q) as L:
                with k.use("majolica"):                                       # lilies of iron, each with its flower
                    lv.poly_face(k, lily(L).simplify(0.008), 0, uv0=(0, 0)); lv.poly_face(k, lily(L).simplify(0.008), 0.02, flip=True)
                with k.use("blossom"):
                    flower(k, L / 2, 11.84, 0.095, 0.0)
                    flower(k, L * 0.02, 11.62, 0.06, 0.0)
    wooden_bay(k)


def lily(L):
    """Plant of wrought iron in a field of the round railing, L wide, about 1 m high."""
    m, lines = L / 2, [[(0.02, 11.06), (0.02, 11.98)]]
    for q in (-1, 1):
        lines += [[(m, 11.05), (m + q * 0.1, 11.3), (m + q * 0.03, 11.6), (m + q * 0.08, 11.85)], [(m + q * L * 0.42, 11.06), (m + q * L * 0.25, 11.35), (m + q * L * 0.4, 11.65), (m + q * L * 0.3, 11.95)], [(m, 11.35), (m + q * 0.12, 11.5), (m + q * L * 0.44, 11.42)]]
    return unary_union([LineString(bent(*p)).buffer(0.026, cap_style="flat", quad_segs=1) for p in lines] + [s.disc(m + q * L * 0.33, 11.4, 0.05, 6) for q in (-1, 1)])


def wooden_bay(k):
    """Fourth floor: a small oak bay window with a balcony on its roof, under the arch of the gable."""
    P = [(-5.5, 0.0), (-5.2, -0.75), (-4.25, -0.75), (-3.95, 0.0)]
    with k.use("green"):
        low = [(-5.0, 0.0), (-4.95, -0.25), (-4.5, -0.25), (-4.45, 0.0)]
        mid = [(-5.45, 0.0), (-5.17, -0.66), (-4.28, -0.66), (-4.0, 0.0)]
        for i in range(3):
            lv.quads(k, [[(*low[i], 18.05), (*low[i + 1], 18.05), (*mid[i + 1], 18.3), (*mid[i], 18.3)], [(*mid[i], 18.3), (*mid[i + 1], 18.3), (*P[i + 1], 18.7), (*P[i], 18.7)]])
        k.flat(low, 18.05, up=False)
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b) as L:
            with k.use("oak"):
                lv.poly_face(k, sbox(0, 18.7, L, 20.7), 0)
                if k.lod == 0:
                    for u in (0.05, L - 0.05):
                        s.slab(k, u - 0.06, u + 0.06, 18.7, 20.7, 0.07, top=False, bottom=False)
            s.glazed(k, sbox(0.12, 18.95, L - 0.12, 20.5), -0.03, "glass", 1, 0.25, 1)
            if not k.lod:
                with k.use("tile"):
                    s.slab(k, 0, L, 18.65, 18.8, 0.1)
    with k.use("redtile"):                                                # its small roof
        o, i = [(-5.75, 0.0), (-5.35, -1.0), (-4.1, -1.0), (-3.7, 0.0)], [(-5.55, 0.0), (-5.2, -0.7), (-4.25, -0.7), (-3.9, 0.0)]
        for a, b, a1, b1 in zip(o[:-1], o[1:], i[:-1], i[1:]):
            lv.quads(k, [[(*a, 20.7), (*b, 20.7), (*b1, 20.93), (*a1, 20.93)]])
    with k.use("dark"):
        k.flat(o, 20.69, up=False)
        e = [(-6.0, 0.0), (-5.55, -1.15), (-3.9, -1.15), (-3.45, 0.0)]
        k.prism(e, 21.3, 21.45, bottom=True)
        if k.lod == 0:
            for x in (-5.5, -4.72, -3.95):                                  # brackets
                lv.slab_yz(k, x, 0.16, [(0.2, 20.75), (0.45, 20.8), (0.95, 20.75), (0.0, 20.75)])
        for j in range(3):                                                # railing of the balcony on it
            with k.along(e[j], e[j + 1]) as L:
                k.box(L, 0.1, 0.12, L / 2, 0.05, 22.05, bottom=True)
                if k.lod == 0:
                    for u in np.linspace(0.05, L - 0.05, 5 if j == 1 else 3):
                        k.box(0.13, 0.12, 0.85, u, 0.05, 21.35)
                    lv.poly_face(k, sbox(0, 21.5, L, 21.78), 0.03)
    with k.use("oak"):                                                    # glazed wall behind, in the arch
        if k.lod == 0:
            for x in (-5.5, -4.74, -3.98):
                s.slab(k, x - 0.06, x + 0.06, 21.45, 24.0, 0.08, y=0.38, top=False, bottom=False)


# ---- the bay ----------------------------------------------------------------------------------------------------------------------------------------

def belly(k):
    """Underside of the bay: a smooth barrel under the glazed part that is round at its right end, a bowl with ledges under the turret."""
    top, n, m = 6.95, 7 if k.lod == 0 else 3, 5 if k.lod == 0 else 2
    R = 1.44
    q = np.linspace(0, math.pi / 2, n + 1)
    prof = [(1.0, top), *[(math.cos(u) ** 0.75, 6.45 - 1.75 * math.sin(u)) for u in q]]                 # (share of the depth, height) from the front down to the wall
    plan = lambda f: [(-1.2, -R * f), (0.0, -R * f), *[(3.02 - R + R * f * math.sin(a), -R * f * math.cos(a)) for a in np.linspace(0, math.pi / 2, m + 1)]]
    rows = [[(*p, z) for p in plan(f)] for f, z in prof]
    w = len(rows[0])
    with k.use("green"):
        g8.smooth(k, [p for r in rows for p in r], [f for i in range(len(rows) - 1) for j in range(w - 1) for f in ((i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1), (i * w + j, (i + 1) * w + j + 1, i * w + j + 1))])
        k.flat([(-1.2, -1.3), (BAY[3][0], -1.3), (BAY[3][0], 0), (-1.2, 0)], top, up=False)                                  # floor of the glazed part where the round end leaves its corner free
        lv.quads(k, [[(-1.2, 0, z0), (-1.2, -R * f0, z0), (-1.2, -R * f1, z1), (-1.2, 0, z1)][::-1] for (f0, z0), (f1, z1) in zip(prof[:-1], prof[1:])])      # its left end beside the bowl
        rings = [(1.1, top), (1.17, 6.9), (1.17, 6.74), (1.06, 6.62), (1.06, 6.22), (1.15, 6.14), (1.13, 6.04), (1.0, 5.75), (0.72, 5.25), (0.38, 4.9), (0.1, 4.78)] if k.lod == 0 else [(1.1, top), (1.1, 6.1), (0.3, 4.8)]
        c0 = (-1.7, 0.0)
        ring = lambda f: [(c0[0] + (x - c0[0]) * f, y * f) for x, y in BAY[:3]] + [(c0[0] + 1.0 * f, 0.0)]
        for (f, z), (g, y) in zip(rings[:-1], rings[1:]):
            a, b = ring(f), ring(g)
            with k.use("rough" if (f, z) == (1.06, 6.62) else "green"):
                lv.quads(k, [[(*b[i], y), (*b[i + 1], y), (*a[i + 1], z), (*a[i], z)] for i in range(3)])


def bay(k):
    belly(k)
    lo, hi = 6.95, 14.6
    # turret of the first and second floor
    for i in range(2):
        with k.along(BAY[i], BAY[i + 1]) as L:
            w = 0.62
            rows = [Row((L / 2,), 7.4, w, 2.5, "seg", frame=0, sill=0, glass="greyglass", bars=(1, 0.28, 1)), Row((L / 2,), 12.15, w, 2.0, "seg", frame=0, sill=0, glass="greyglass", bars=(1, 0, 1))]
            with k.use("rough"):
                s.front(k, L, lo, hi, rows, depth=0.16)
            if k.lod == 0:
                pane(k, s.SHAPES["seg"](L / 2, 12.15, w, 2.0)[0].intersection(sbox(0, 12.35, L, 15)), 0.1, "blind")
                tendrils(k, 0.05, L - 0.05, 11.0, 11.62, -0.1, 4)
            if k.lod < 2:
                with k.use("field"):
                    s.slab(k, 0, L, 11.0, 11.65, 0.09, ends=False)
                with k.use("majolica"):
                    s.slab(k, 0, L, 10.9, 11.02, 0.14, ends=False)
                with k.use("tile"):
                    s.slab(k, 0, L, 11.65, 11.78, 0.13, ends=False)
                    s.slab(k, L / 2 - 0.42, L / 2 + 0.42, 7.22, 7.4, 0.12)
                with k.use("green"):                                       # smooth band round the heads of the lower windows
                    lv.poly_face(k, sbox(0, 9.45, L, 10.3).difference(s.SHAPES["seg"](L / 2, 7.4, w, 2.5)[0]), -0.03)
    # glazed part with majolica pillars
    x0, x1 = BAY[2][0], BAY[3][0]
    with k.at(x0, BAY[2][1]):
        L = x1 - x0
        if k.lod == 2:
            with k.use("pillar"):
                lv.poly_face(k, sbox(0, lo, L, hi), 0)
            for z, h in ((7.2, 2.4), (11.75, 2.1)):
                pane(k, sbox(0.15, z, L - 0.3, z + h), -0.06, "glass")
            with k.use("field"):
                lv.poly_face(k, sbox(0, 10.3, L, 11.6), -0.06)
        else:
            cols = [(0.0, 0.14), (1.0, 1.24), (2.16, 2.4), (3.46, 3.9)]      # pillars from .. to
            with k.use("green"):
                lv.poly_face(k, sbox(0, 9.6, L, 11.7), 0.02)
            for i, ((a, b), (d, e)) in enumerate(zip(cols[:-1], cols[1:])):
                if k.lod:
                    pane(k, sbox(b, 7.15, d, 9.65), 0.0, "greyglass"); pane(k, sbox(b, 11.7, d, 13.9), 0.0, "blind")
                    continue
                s.glazed(k, sbox(b, 7.15, d, 9.65), 0.12, "greyglass", 1, 0.3, 1)
                s.shaded(k, sbox(b, 11.62, d, 13.9), 0.12, 0.93)
                if i:
                    pane(k, sbox(b + 0.09, 9.1, d - 0.09, 9.55), 0.09, "slats")
                # a branch of the pillar rises through each field; above it blue glaze with flowers, below it green plaster
                branch = bent((d, 9.8), (d - 0.14, 10.25), (d - 0.45, 10.62), (b, 10.85)) if i != 1 else bent((b, 9.8), (b + 0.14, 10.25), (b + 0.45, 10.62), (d, 10.85))
                end = (d, 11.62), (b, 11.62)
                with k.use("field"):
                    lv.poly_face(k, Polygon([*branch, *(end[::-1] if i != 1 else end)]).buffer(0), -0.05)
                with k.use("pillar"):
                    g8.relief(k, LineString(branch).buffer(0.07, cap_style="flat", quad_segs=1).intersection(sbox(b, 9, d, 12)), 0.09, -0.04)
                side = 1 if i != 1 else -1
                spot = [(0.72, 0.9), (0.45, 0.74), (0.18, 0.88), (0.87, 0.57), (0.64, 0.55), (0.9, 0.22), (0.27, 0.63), (0.46, 0.93), (0.78, 0.72), (0.93, 0.8), (0.75, 0.38)]
                for j, (u, v) in enumerate(spot):
                    x, z = (b + u * (d - b), 9.9 + v * 1.7) if side > 0 else (d - u * (d - b), 9.9 + v * 1.7)
                    if j < 7:
                        with k.use("blossom" if j % 3 != 2 else "gold"):
                            flower(k, x, z, 0.065, 0.06)
                    for w_ in (20, 95, 170, 245, 320):
                        with k.use("leafage" if (w_ + j) % 3 else "majolica"):
                            leaf(k, x + 0.13 * math.cos(math.radians(w_ + 25 * j)), z + 0.13 * math.sin(math.radians(w_ + 25 * j)), 0.16, w_ + 25 * j, -0.065)
                with k.use("blossom"):                                      # flowers over the windows of the first floor
                    g8.relief(k, Polygon([(b, 9.62), (d, 9.62), (d, 9.76), ((b + d) / 2, 9.9), (b, 9.76)]), 0.07, 0.02)
                with k.use("white"):
                    for x in (b + 0.12, d - 0.12):
                        flower(k, x, 9.74, 0.08, 0.07)
                with k.use("gold"):                                         # golden fans under the roof
                    for q in (-1, 1):
                        x = (b + d) / 2 + q * 0.27
                        for w_ in (15, 50, 85):
                            leaf(k, x + q * 0.08 * math.cos(math.radians(w_)), 14.0 + 0.08 * math.sin(math.radians(w_)), 0.17, w_ if q > 0 else 180 - w_, -0.1)
            with k.use("pillar"):
                lv.poly_face(k, sbox(0, 13.9, L, 14.25), -0.07)
                if k.lod:
                    with k.use("field"):
                        lv.poly_face(k, sbox(0, 10.6, L, 11.62), -0.07)
                for a, b in cols:
                    s.slab(k, a, b, lo, 14.3, 0.14, top=False, bottom=False)
            with k.use("tile"):
                s.slab(k, 0, L + 0.05, 6.95, 7.15, 0.2)
                if k.lod == 0:
                    for a, b in cols:
                        s.slab(k, a - 0.03, b + 0.03, 6.8, 7.15, 0.24)
    with k.along(BAY[3], BAY[4]) as L:
        with k.use("pillar"):
            lv.poly_face(k, sbox(0, lo, L, hi), 0)
        if k.lod < 2:
            s.glazed(k, sbox(0.25, 7.2, L - 0.25, 9.6), -0.03, "greyglass", 1, 0.3, 1); pane(k, sbox(0.25, 11.75, L - 0.25, 13.8), -0.03, "blind")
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
                posts = np.linspace(0.1, L - 0.1, 4 if L > 2 else 2)
                with k.use("pillar"):
                    for u in posts if k.lod < 2 else ():
                        k.box(0.17, 0.16, 1.1, u, 0, 14.95)
                    if k.lod:
                        lv.poly_face(k, sbox(0, 14.95, L, 15.95), -0.02)
                    else:                                                     # waves that cross each other
                        w_ = [LineString(bent((u + e, 15.05), (u + e + d_ * 0.12, 15.35), (u + e + d_ * 0.04, 15.65), (u + e + d_ * 0.2, 15.97))).buffer(0.03, cap_style="flat", quad_segs=1)
                              for u, v in zip(posts[:-1], posts[1:]) for e in np.arange(0.15, v - u - 0.1, 0.22) for d_ in (-1, 1)]
                        w_ = unary_union(w_).intersection(sbox(0, 15, L, 16)).simplify(0.01)
                        lv.poly_face(k, w_, -0.03); lv.poly_face(k, w_, 0.03, flip=True)
    # turret of the third floor and its parapet
    for i in range(4):
        with k.along(TUR[i], TUR[i + 1]) as L:
            rows = [Row((L / 2,), 15.8, 0.6, 1.95, "seg", frame=0, sill=0, glass="greyglass", bars=(1, 0.3, 1))] if i < 3 else []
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
                with k.use("pillar"):
                    k.box(L, 0.1, 0.1, L / 2, 0.08, 20.05, bottom=True)
                    for u in (0.05, L / 3, L * 2 / 3) if k.lod == 0 else ():
                        k.box(0.1, 0.1, 0.35, u, 0.08, 19.72)
        with k.use("pillar"):                                           # two carved posts before the window of the fourth floor
            for x in (-2.75, -0.55):
                k.box(0.34, 0.34, 2.45, x, -0.3, 19.7)
                k.box(0.44, 0.44, 0.12, x, -0.3, 21.35, bottom=True)
                k.lathe([(0.24, 22.1), (0.26, 22.35), (0.2, 22.75), (0.09, 22.98), (0.0, 23.02)], 8, x, -0.3, crease=50)
                with k.at(x, -0.47, 22.3):                                      # the face of a bird on each
                    cv.carve(k, [(0, -0.02, 0.0, 0.16, 0.06, 0.2), ("cap", 0, -0.08, 0.05, 0, -0.14, -0.08, 0.035, 0.02), *cv.both([(0.075, -0.06, 0.08, 0.05, 0.05, 0.05), ("cap", 0.1, -0.03, -0.1, 0.12, -0.03, -0.9, 0.04, 0.04)])], 90, "pillar")
            k.box(2.0, 0.25, 0.24, -1.65, -0.25, 21.6, bottom=True)
        pane(k, sbox(-2.6, 19.5, -0.7, 21.6), -0.12, "blind")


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
    with k.use("white"):                                                  # low hut behind the middle of the gable with a green roof
        k.box(5.4, 3.0, 4.5, -0.3, 3.0, TERRACE, top=False)
    with k.use("awning"):
        k.prism([(-3.3, 0.9), (2.7, 0.9), (2.7, 4.8), (-3.3, 4.8)], 26.9, 27.15, bottom=True)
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


def leaf(k, x, z, size, turn, y):
    """Pointed leaf of two triangles whose middle stands out."""
    d, e = (math.cos(math.radians(turn)) * size, math.sin(math.radians(turn)) * size), (-math.sin(math.radians(turn)) * size * 0.34, math.cos(math.radians(turn)) * size * 0.34)
    a, b, u, v = (x - d[0] * 0.5, y, z - d[1] * 0.5), (x + d[0] * 0.5, y, z + d[1] * 0.5), (x + e[0], y - size * 0.12, z + e[1]), (x - e[0], y - size * 0.12, z - e[1])
    lv.tris(k, [[a, b, u], [a, v, b]])


def tendrils(k, x0, x1, z0, z1, y, n):
    """Band of climbing roses: leaves below, a row of flowers above."""
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        with k.use("blossom"):
            flower(k, x, z1 - 0.14, 0.085, -y)
        with k.use("leafage"):
            for u, v, w_ in ((-0.06, 0.14, 100), (0.07, 0.12, 60), (-0.1, 0.3, 150), (0.1, 0.31, 20), (0.0, 0.4, 95)):
                leaf(k, x + u, z0 + v, 0.17, w_, y - 0.01)


def pots(k):
    """Two box trees in pots between the doors."""
    for x in (-1.95, 2.25):
        if k.lod < 2:
            with k.use("pot"):
                k.lathe([(0.16, 0), (0.24, 0.42), (0.28, 0.44), (0.28, 0.54), (0.2, 0.54)], 8 if k.lod == 0 else 5, x, -0.35, crease=40)
            with k.use("box"), k.nocollide():
                k.box(0.05, 0.05, 0.5, x, -0.35, 0.5)
                cv.carve(k, [(0, 0, 1.28, 0.36, 0.36, 0.38), (0.12, -0.14, 1.42, 0.24, 0.22, 0.22), (-0.15, 0.1, 1.2, 0.24, 0.24, 0.24)], 110, "box", x, 0, -0.35, far=True, wall=9)


def build(k):
    materials(k)
    wall_front(k)
    pots(k)
    balconies(k)
    bay(k)
    pergola(k)
    body(k)


if __name__ == "__main__":
    s.write("bedo_house", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r12981"], info={"name": "Bedő-ház", "name_en": "Bedő House", "year": 1903, "architect": "Vidor Emil"})
