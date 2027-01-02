"""Buda Vigado (Budai Vigado), Corvin ter 8: theatre of 1898 to 1900 by Mor Kallina and Aladar Arkay, home of the folk art house. It is the main front of the square beside the Capuchin church.

Measured: front to the square from two photographs together (31 mm of November 2021, nearly frontal one of October 2011), three to four pixels off, with the 43.03 m of the map as width and the horizon at the foot of
the front: belt cornice 6.7, cornice of the wings 19.1, main cornice 21.0, pediment 23.9 m above the pavement; columns at 2.02 and 6.0 m, outer windows at 9.5, windows of the wings at 17.26 m from the middle. Roofs from
the aerial photograph of 2016. East side from one photograph that shows its first five axes.
Guessed: number of axes on both long sides, the whole west side (it repeats the east side), everything behind the front roof. The back stands against the next house.

z = 0 is the pavement before the front. Towards Iskola utca the ground rises by 2 m, towards Fo utca it falls by 1.7 m.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_14 as s14  # noqa: E402
import shared_group8 as s8  # noqa: E402
import shared_known_buda as kb  # noqa: E402
from kit.kit import _earcut, _parts, preview, rect  # noqa: E402

E, N, FRONT, GROUND = -149.9, 566.91, 168.3, 106.35
FOOT = -3.3
X, M, C = 21.5, 13.8, 6.8                                          # half width of the front, of the high block, of the part with the columns
YW, YC, YB = 1.0, -1.75, -0.5                                      # wall of the wings, of the stone ground floor in the middle, of the wall behind the columns; the high block has its wall at y = 0
BELT, EAVE, TOP, APEX, ATTIC = 6.7, 20.4, 21.0, 23.9, 22.8         # belt cornice, main cornice from and to, pediment, attic
WEAVE, WTOP, RAIL = 18.55, 19.1, 20.25                             # wings: cornice from and to, balustrade
BACK_L, BACK_R = (-21.15, 56.9), (26.25, 56.57)
COLUMNS, INNER, OUTER, WING = (-6.0, -2.02, 2.02, 6.0), 4.0, 9.5, 17.26


def materials(k):
    k.material("plaster", "#cfcbc2", rough=0.8, pattern="rustic", size=(60.0, 0.6), line=0.022, color2="#8f8b82", vary=0.05)
    k.material("trim", "#d3cfc6", rough=0.8, vary=0.05)
    k.material("stone", "#b9ae9c", rough=0.8, pattern="ashlar", size=(1.5, 0.6), line=0.01, color2="#8f8473", color3="#aba08e", vary=0.1)
    k.material("boss", "#b7ac9a", rough=0.8, pattern="rustic", size=(1.5, 0.62), line=0.035, color2="#6f675a", vary=0.1)
    k.material("carve", "#bdb2a0", rough=0.8, vary=0.08)
    k.material("leaves", "#c4bcad", rough=0.8, pattern="carved", motif="leaves", size=(0.6, 1.3), color2="#8f8777", strength=1.3)
    k.material("teeth", "#b9ae9c", rough=0.8, pattern="carved", motif="teeth", size=(0.24, 0.22), color2="#8c8271")
    k.material("plaque", "#c9b3a4", rough=0.5)
    k.material("glass", "#38434a", rough=0.1, kind="window", pattern="panes", size=(0.75, 1.1), line=0.09, color2="#4b3328", sash="transom", inside="hall", lit=0.4)
    k.material("shop", "#3a454b", rough=0.1, kind="window", pattern="panes", size=(1.3, 1.5), line=0.08, color2="#43302a", sash="grid", inside="home", lit=0.4)
    k.material("disc", "#9fabb0", rough=0.15)
    k.material("wood", "#4b3328", rough=0.55, pattern="planks", size=(0.5, 2.4), line=0.02, color2="#38261d")
    k.material("dark", "#2b2a29", rough=0.8)
    k.material("grille", "#1e1f1f", rough=0.5, metal=0.4, pattern="lattice", scrolls=True, size=(0.8, 1.4), line=0.05)
    k.material("slate", "#747d83", rough=0.6, pattern="scales", size=(0.32, 0.3), line=0.02, color2="#59626a", vary=0.1)
    k.material("zinc", "#9aa4a8", rough=0.55, metal=0.2, pattern="seams", size=(0.6, 0.6), line=0.015, color2="#7d878b", vary=0.1)
    k.material("crest", "#39413f", rough=0.5, metal=0.4)
    k.material("iron", "#232526", rough=0.5, metal=0.5)
    k.material("globe", "#f4efe2", rough=0.3, kind="light")
    k.material("statue", "#b5ab9a", rough=0.8)
    k.material("letter", "#3d3a35", rough=0.6)
    k.material("red", "#b1232c", rough=0.7); k.material("white", "#e6e4de", rough=0.7); k.material("green", "#2c6b41", rough=0.7)
    k.material("blue", "#24408e", rough=0.7); k.material("star", "#e2b93b", rough=0.6)


def sheet(k, poly, z0, y=0.0):
    """Flat shape on a wall whose pattern starts at the height z0."""
    for p in _parts(poly):
        v, f = _earcut(shapely.geometry.polygon.orient(p))
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, uv=v - [0, z0])


def big_window(k, x, z0=0.75, w=3.9):
    """Window of the ground floor as wide as the pier is not: brown posts, a beam at two thirds, a closed panel on top."""
    op = rect(x, z0, w, 5.6 - z0)
    if k.lod == 2:
        return op
    with k.use("wood"):
        with k.at(0, 0.28, 0):
            s8.block(k, x - w / 2, x + w / 2, 5.05, 5.6, 0.14)
            s8.block(k, x - w / 2, x + w / 2, 3.85, 4.1, 0.14)
            if k.lod == 0:
                for i in range(4):
                    a = x - w / 2 + 0.06 + (w - 0.12) * i / 3
                    s8.block(k, a - 0.07, a + 0.07, z0, 5.05, 0.1)
    return op


def panes(k, ops, outline, mat, glass="glass"):
    """kb.window_wall with another glass."""
    old, kb.glaze.__defaults__ = kb.glaze.__defaults__, (0.22, glass)
    try:
        kb.window_wall(k, ops, outline, mat)
    finally:
        kb.glaze.__defaults__ = old


def upper_windows(k, x, medal=True):
    """First and second floor on one axis of the wings and sides: pilasters, hood and a medallion between garlands; above a smaller window under a hood with hanging leaves."""
    low, up = rect(x, 7.75, 1.5, 3.0), rect(x, 14.4, 1.25, 2.4)
    with k.use("trim"):
        for s in (-1, 1):
            s8.block(k, x + s * 1.02 - 0.2, x + s * 1.02 + 0.2, 6.95, 11.0, 0.13)
        s8.block(k, x - 0.95, x + 0.95, 11.0, 11.35, 0.1)
        s8.strip(k, 2.75, x, 11.35, 0.24, 0.36)
        s8.frame(k, up, 0.3, 0.1)
        s8.strip(k, 2.3, x, 17.15, 0.24, 0.34)
        s8.strip(k, 2.3, x, 14.12, 0.2, 0.24)
        if k.lod == 0 and medal:
            s8.strip(k, 2.5, x, 9.95, 0.12, 0.2, ((1, 0), (1, 1)))
            s8.block(k, x - 0.78, x + 0.78, 7.0, 7.6, 0.06)
            kb.boss(k, kb.oval(x, 12.3, 0.46, 0.46, 10), 0.13, 0, 0.07)
            for s in (-1, 1):
                kb.stroke(k, [(x + s * 0.5, 12.5), (x + s * 0.85, 12.15), (x + s * 1.2, 12.55)], 0.2, 0.12, 0, (0.5, 1, 0.4))
                kb.stroke(k, [(x + s * 0.8, 16.95), (x + s * 0.8, 16.3), (x + s * 0.8, 15.7)], 0.16, 0.14, 0, (1, 0.8, 0.2))
    return [low, up]


def flank(k, L, rich):
    """Long side: stone ground floor with pairs of windows, two floors of plaster, in the middle a part that stands forward with three arched windows and a balcony."""
    a, b = L / 2 - 7.6, L / 2 + 7.6
    axes = [2.7 + 4.15 * i for i in range(5)] + [L - 2.7 - 4.15 * i for i in range(5)]
    for x0, x1, xs, y in ((0, a, axes[:5], 0.0), (b, L, axes[5:], 0.0), (a, b, [L / 2 - 4.6, L / 2, L / 2 + 4.6], -0.45)):
        with k.at(0, y, 0):
            mid = y < 0
            low = [big_window(k, x, -0.9 if rich else 0.9, 3.0) for x in xs]
            if mid:
                low[1] = kb.round_top(k, L / 2, -1.7 if rich else 1.9, 2.3, 5.6, "door")
            panes(k, low, shapely.box(x0, FOOT, x1, BELT - 0.3), "boss", "shop")
            high = []
            for x in xs:
                high += [kb.round_top(k, x, 7.7, 1.9, 4.7), rect(x, 14.4, 2.1, 2.4)] if mid else upper_windows(k, x, rich)
            kb.window_wall(k, high, shapely.box(x0, BELT - 0.3, x1, WEAVE + 0.1), "plaster")
            with k.use("trim"):
                if mid and k.lod < 2:
                    for o in high:
                        s8.frame(k, o, 0.28, 0.12)
                    for x in xs:
                        s8.strip(k, 2.9, x, 17.15, 0.24, 0.34)
                        if k.lod == 0:
                            s8.relief(k, Polygon([(x - 0.18, 12.2), (x + 0.18, 12.2), (x + 0.28, 12.95), (x - 0.28, 12.95)]), 0.26)
                            kb.swag(k, x, 13.75, 2.3, 0.35, 0.16, 0.12, 0.3)
            if mid:
                for x, s in ((a, 1), (b, -1)):
                    with k.use("plaster"):
                        k.face([(x, 0, FOOT), (x, 0, WEAVE), (x, 0.45, WEAVE), (x, 0.45, FOOT)][::s])
                if k.lod < 2:
                    with k.use("stone"):
                        k.box(6.4, 1.3, 0.35, L / 2, -0.65, BELT - 0.25, bottom=True)
                        s8.balusters(k, [(L / 2 - 3.1, 0), (L / 2 - 3.1, -1.15), (L / 2 + 3.1, -1.15), (L / 2 + 3.1, 0)], 0.95, BELT + 0.1, step=0.42, post=3.1, w=0.3, r=0.1, n=5, grade="far")
                    if k.lod == 0:
                        with k.use("carve"):
                            for x in (-2.6, 2.6):
                                kb.console(k, L / 2 + x, 5.1, 0.5, 1.3, 1.1)
    if k.lod < 2:
        with k.use("boss"):
            s8.block(k, 0, L, FOOT, -1.3 if rich else 0.9, 0.16)


def wing(k, s):
    """Lower part of the front at both ends."""
    a, b = (-X, -M) if s < 0 else (M, X)
    with k.at(0, YW, 0):
        panes(k, [big_window(k, s * WING)], shapely.box(a, FOOT, b, BELT - 0.3), "boss", "shop")
        kb.window_wall(k, upper_windows(k, s * WING), shapely.box(a, BELT - 0.3, b, WEAVE + 0.1), "plaster")


def bay(k, x, y, mat):
    """One axis of the high block: arched window with a balustrade, plaque and leaves over it, round window with a mask and garlands."""
    high = [kb.round_top(k, x, 7.7, 2.05, 4.75), (Polygon(s14.ring_xz(x, 15.45, 0.95, 16 if k.lod == 0 else 8)), "window")]
    if k.lod == 2:
        return [high[0]]
    with k.at(0, y, 0):
        with k.use(mat):
            s8.frame(k, high[0], 0.26, 0.13)
            s8.relief(k, Polygon(s14.ring_xz(x, 15.45, 1.18, 16)).difference(high[1][0]), 0.13)
            s8.block(k, x - 0.95, x + 0.95, 13.5, 14.15, 0.09)
            if k.lod == 0:
                for s in (-1, 1):
                    s8.block(k, x + s * 1.18 - 0.17, x + s * 1.18 + 0.17, 11.2, 11.42, 0.18)
                    kb.stroke(k, [(x + s * 0.25, 17.05), (x + s * 0.85, 16.85), (x + s * 1.35, 16.35), (x + s * 1.42, 15.7)], 0.24, 0.17, 0, (0.7, 1, 0.4))
                    kb.stroke(k, [(x + s * 0.3, 17.35), (x + s * 0.7, 17.5), (x + s * 1.05, 17.25)], 0.16, 0.14, 0, (0.8, 1, 0.3))
                s8.relief(k, Polygon([(x - 0.2, 12.2), (x + 0.2, 12.2), (x + 0.34, 13.1), (x - 0.34, 13.1)]), 0.3)
                kb.boss(k, kb.oval(x, 14.35, 0.22, 0.14, 8), 0.16)
        if k.lod == 0:
            kb_mask(k, x)
            with k.use("leaves"):
                ring = shapely.box(x - 1.45, 11.75, x + 1.45, 13.3).difference(high[0][0].buffer(0.27))
                sheet(k, ring, 11.75, -0.05)
            with k.use("plaque"):
                s14.sheet(k, shapely.box(x - 0.82, 13.6, x + 0.82, 14.05), -0.1)
        with k.use(mat):
            kb.sill_rail(k, x, BELT + 0.05, 7.6, 2.35, 0.32, 6)
    return high


def kb_mask(k, x):
    with k.use("carve"):
        kb.mask(k, x, 17.0, 0.44, 0.0, 130)


def high_block(k):
    """Front wall of the high block beside the columns, with flat pillars and a great mask with hanging instruments at each end."""
    for s in (-1, 1):
        a, b = (-M, -C) if s < 0 else (C, M)
        x = s * OUTER
        panes(k, [big_window(k, x)], shapely.box(a, FOOT, b, BELT - 0.3), "boss", "shop")
        ops = bay(k, x, 0.0, "trim")
        put_round(k, ops, shapely.box(a, BELT - 0.3, b, EAVE + 0.1), "plaster")
        with k.use("trim"):
            for e in (-1.9, 1.9):
                s8.block(k, x + e - 0.42, x + e + 0.42, BELT, 9.45, 0.2)
                s8.strip(k, 1.0, x + e, 9.45, 0.18, 0.3)
                s8.block(k, x + e - 0.33, x + e + 0.33, 9.6, 18.0, 0.15)
                s8.strip(k, 0.95, x + e, 17.9, 0.42, 0.3)
            s8.strip(k, b - a, (a + b) / 2, 18.4, 0.3, 0.26)
        if k.lod == 0:
            with k.use("trim"):
                u = s * 12.65
                kb.mask(k, u, 16.55, 0.72, 0.0, 300)
                kb.palmette(k, u, 17.2, 0.85, 0.3, 5, 0, 130)
                for z, w, h, d in ((15.3, 0.5, 0.42, 0.26), (14.45, 0.42, 0.4, 0.24), (13.6, 0.34, 0.42, 0.22), (12.75, 0.24, 0.42, 0.2)):
                    kb.boss(k, kb.oval(u, z, w, h, 8), d, 0, 0.1)
                    for e in (-1, 1):
                        kb.stroke(k, [(u + e * w * 0.5, z + h), (u + e * (w + 0.22), z + h * 0.3), (u + e * (w + 0.05), z - h * 0.7)], 0.13, 0.17, 0, (0.6, 1, 0.3))
                        kb.stroke(k, [(u - e * w * 0.8, z + h * 0.8), (u + e * w * 1.2, z - h * 0.8)], 0.08, d + 0.03, 0, (1, 1, 1))
                kb.stroke(k, [(u, 12.3), (u, 11.8)], 0.16, 0.16, 0, (1, 0.6, 0.2))
        with k.use("plaster"):                                     # sides of the block: beside the wings and above them, back to the hall
            p = ((-M, YW + 0.1), (-M, 0)) if s < 0 else ((M, 0), (M, YW + 0.1))
            q = ((-M, 14.0), (-M, 0)) if s < 0 else ((M, 0), (M, 14.0))
            with k.along(*p) as L:
                k.face([(0, 0, FOOT), (L, 0, FOOT), (L, 0, WEAVE), (0, 0, WEAVE)])
            with k.along(*q) as L:
                k.face([(0, 0, WEAVE), (L, 0, WEAVE), (L, 0, EAVE + 0.1), (0, 0, EAVE + 0.1)])


def put_round(k, ops, outline, mat):
    """Wall with the arched windows and, in plain pale glass, the round ones."""
    tall = [o for o in ops if o[0].bounds[1] < 10]
    disc = [o for o in ops if o[0].bounds[1] > 10]
    with k.use(mat):
        if k.lod == 2:
            kb.window_wall(k, tall, outline, mat)
            return
        k.wall(1, 1, kb.pierced(k, tall, 0.28) + kb.pierced(k, disc, 0.28, "disc"), 0.28, outline=outline, glass="dark", door="dark", reveal="trim")
    with k.use("wood"):
        for o in tall:                                             # broad beam where the arch begins
            x = o[0].centroid.x
            with k.at(0, 0.26, 0):
                s8.block(k, x - 1.02, x + 1.02, 10.75, 11.05, 0.13)


def middle(k):
    """Four Ionic columns on high pedestals before three windows, under them the stone ground floor with the doors."""
    doors = [rect(x, 0.05, 1.75, 3.35, "door") for x in (-INNER, 0, INNER)]
    lights = [rect(x, 4.05, 1.9, 1.45) for x in (-INNER, 0, INNER)]
    with k.at(0, YC, 0):
        if k.lod < 2:
            with k.use("boss"):
                k.wall(1, 1, doors + lights, 0.4, outline=shapely.box(-C, FOOT, C, BELT - 0.3), glass="dark", door="wood", reveal="stone")
            with k.use("carve"):
                for x in (-INNER, 0, INNER):
                    s8.strip(k, 2.3, x, 3.75, 0.26, 0.2)
            with k.use("grille"):
                for o in lights:
                    s14.sheet(k, o[0], 0.1)
            with k.use("wood"):
                for o in doors if k.lod == 0 else ():              # two leaves with two panels each
                    x = o[0].centroid.x
                    for s in (-1, 1):
                        for z0, z1 in ((0.25, 1.2), (1.4, 3.1)):
                            s8.relief(k, shapely.box(x + s * 0.43 - 0.3, z0, x + s * 0.43 + 0.3, z1), 0.05, 0.4)
            for x in (-5.95, 5.95):
                kb.lantern(k, x, 3.3) if k.lod == 0 else None
            with k.use("plaque"):
                for z0, z1 in ((1.35, 2.0), (2.2, 2.45)) if k.lod == 0 else ():
                    s8.block(k, 5.3, 6.55, z0, z1, 0.05)
        else:
            with k.use("boss"):
                s14.sheet(k, shapely.box(-C, FOOT, C, BELT - 0.3), 0)
            with k.use("dark"):
                s14.sheet(k, shapely.box(-5, 0, 5, 3.4), -0.05)
    for s in (-1, 1):
        with k.use("boss"):
            k.face([(s * C, YC, FOOT), (s * C, 0, FOOT), (s * C, 0, BELT), (s * C, YC, BELT)][::s])
    with k.use("stone"):
        k.flat([(-C, YC), (C, YC), (C, YB), (-C, YB)], BELT + 0.02)
    ops = [o for x in (-INNER, 0, INNER) for o in bay(k, x, YB, "carve")]
    with k.at(0, YB, 0):
        put_round(k, ops, shapely.box(-C, BELT - 0.3, C, EAVE + 0.1), "stone")
        if k.lod == 0:
            for x in (-INNER, 0, INNER):                           # carved band with a lyre under the beam
                with k.use("carve"):
                    s8.relief(k, shapely.box(x - 1.45, 17.75, x + 1.45, 18.35).difference(shapely.box(x - 1.33, 17.85, x + 1.33, 18.25)), 0.06)
                    for e in (-1, 1):
                        kb.stroke(k, [(x + e * 0.08, 17.7), (x + e * 0.26, 17.95), (x + e * 0.16, 18.3)], 0.08, 0.12)
    for s in (-1, 1):
        with k.use("stone"):
            k.face([(s * C, 0, BELT), (s * C, YB, BELT), (s * C, YB, 18.4), (s * C, 0, 18.4)][::-s])
    with k.use("carve"):
        for x in COLUMNS:
            if k.lod == 2:                                         # too thin for the rule of sizes, but the four columns make the front
                k.face([(x - 0.5, -1.5, BELT), (x + 0.5, -1.5, BELT), (x + 0.5, -1.5, 18.4), (x - 0.5, -1.5, 18.4)])
                continue
            k.box(1.22, 1.3, 2.75, x, -1.1, BELT)
            k.box(1.36, 1.44, 0.16, x, -1.1, 9.45, bottom=True)
            s8.column(k, 17.75 - 9.6, 0.44, x, -1.08, 9.6, cap=0.01, n=14, taper=0.88) if k.lod == 0 else k.column(18.4 - 9.6, 0.42, x, -1.08, 9.6, n=6)
            if k.lod == 0:
                with k.at(x, -1.08, 0):
                    k.lathe([(0.45, 11.75), (0.5, 11.82), (0.5, 11.95), (0.45, 12.02)], 14, crease=40)   # ring on the shaft, flutes below it
                    for i in range(14):
                        t = 2 * math.pi * (i + 0.5) / 14
                        with k.at(0.44 * math.sin(t), -0.44 * math.cos(t), 0, yaw=math.degrees(t)):
                            s8.block(k, -0.045, 0.045, 10.15, 11.75, 0.03)
                    with k.at(0, -0.37, 17.72):
                        kb.volutes(k, 0.95, 0.68, 0.2)
                    k.box(1.0, 1.0, 0.14, 0, 0, 18.28, bottom=True)
        # beam, frieze and pediment
        k.prism([(-C + 0.05, -1.5), (C - 0.05, -1.5), (C - 0.05, 0.05), (-C + 0.05, 0.05)], 18.4, EAVE + 0.1, top=False, bottom=True)
        if k.lod < 2:
            with k.at(0, -1.5, 0):
                s8.strip(k, 2 * C + 0.1, 0, 18.85, 0.2, 0.16)
        o = 0.7
        w, y = C + o, -1.5
        k.face([(-w + 0.3, y, TOP - 0.05), (w - 0.3, y, TOP - 0.05), (0, y, APEX - 0.25)])
        line = [(-w, TOP - 0.02), (0, APEX), (w, TOP - 0.02)]
        if k.lod < 2:
            s14.moulding(k, line, [(0.0, -0.4), (0.3, -0.34), (0.34, -0.2), (0.62, -0.16), (0.7, 0.03), (0.0, 0.08)], y)
        else:
            k.face([(-w + 0.7, y, TOP), (0, y, APEX - 0.3), (0, y - 0.6, APEX), (-w, y - 0.6, TOP)]); k.face([(0, y, APEX - 0.3), (w - 0.7, y, TOP), (w, y - 0.6, TOP), (0, y - 0.6, APEX)])
    with k.use("zinc"):
        for s in (-1, 1):
            k.face([(s * w, y - 0.05, TOP + 0.06), (0, y - 0.05, APEX + 0.07), (0, 2.2, APEX + 0.07), (s * w, 2.2, TOP + 0.06)][::-s])
    if k.lod == 0:
        arms(k, y)


def beast(k, s, griffin):
    """Lion or griffin in relief that holds the shield; s: side on which it stands."""
    f = lambda *q: [(s * a if i in (0, 3) else a) for i, a in enumerate(q)]
    cap = lambda a, b, c, d, e, g, r, q: ("cap", s * a, b, c, s * d, e, g, r, q)
    body = [cap(1.35, 0, 0.55, 0.85, 0, 1.15, 0.27, 0.25), cap(0.85, 0, 1.1, 0.72, 0, 1.5, 0.2, 0.17), (s * 0.68, -0.05, 1.68, 0.22, 0.17, 0.2), (s * 0.5, -0.08, 1.62, 0.12, 0.1, 0.09),
            cap(0.85, -0.1, 1.15, 0.45, -0.1, 1.05, 0.08, 0.06), cap(0.9, -0.05, 0.95, 0.5, -0.1, 0.65, 0.08, 0.06), cap(1.4, -0.05, 0.5, 1.05, -0.08, 0.1, 0.13, 0.08), cap(1.5, 0, 0.45, 1.5, -0.08, 0.06, 0.13, 0.08),
            cap(1.6, 0, 0.5, 1.95, 0, 0.75, 0.05, 0.05), cap(1.95, 0, 0.75, 1.85, 0, 1.15, 0.05, 0.07)]
    if griffin:
        body += [cap(1.0, 0.05, 1.3, 1.5, 0.1, 1.75, 0.12, 0.05), cap(1.05, 0.05, 1.2, 1.7, 0.1, 1.45, 0.12, 0.05)]
    else:
        body += [(s * 0.78, 0, 1.55, 0.28, 0.16, 0.28)]
    with k.at(0, 0, 0, scale=(1, 0.8, 1)):
        k.blobs(body, 0.08, 0.5, 420)


def arms(k, y):
    """Arms of Buda with the crown between lion and griffin in the pediment; over it a winged woman with a torch."""
    with k.at(0, y, TOP), k.use("carve"):
        kb.boss(k, [(-0.5, 0.1), (0.5, 0.1), (0.5, 1.35), (-0.5, 1.35)], 0.26, 0, 0.06)
        for z, w, h in ((0.25, 0.7, 0.3), (0.62, 0.5, 0.28), (0.96, 0.26, 0.24)):   # castle on the shield
            s8.block(k, -w / 2, w / 2, z, z + h, 0.33)
        k.lathe([(0.34, 1.38), (0.38, 1.5), (0.34, 1.6), (0.3, 1.78), (0.1, 1.95), (0.0, 2.05)], 8, 0, -0.1)
        for s in (-1, 1):
            beast(k, s, s > 0)
            kb.stroke(k, [(s * 1.9, 0.2), (s * 2.6, 0.35), (s * 3.2, 0.12)], 0.2, 0.16, 0, (1, 0.9, 0.2))
            for x, z in ((2.3, 0.5), (2.9, 0.42)):
                kb.stroke(k, [(s * (x - 0.3), 0.2), (s * x, z)], 0.13, 0.15, 0, (0.5, 1, 0.3))
    with k.use("statue"), k.at(0, y + 0.75, APEX):
        k.box(1.5, 1.1, 0.3, 0, 0, -0.1)
        kb.figure(k, 2.35, 0, 0, 0.2, 0, "seated", [("cap", 0.2, 0, 1.42, 0.42, -0.05, 1.8, 0.07, 0.06), ("cap", 0.42, -0.05, 1.8, 0.36, -0.05, 2.15, 0.055, 0.045), ("cap", 0.36, -0.05, 2.1, 0.35, -0.05, 2.5, 0.035, 0.07), (0.35, -0.05, 2.6, 0.1, 0.1, 0.12), (0, 0.05, 0.3, 0.4, 0.3, 0.3)], 0.045, 900)
        for s in (-1, 1):                                          # wings of the eagle beside her, seen from both sides
            for i in range(6):
                q = [(s * (0.35 + 0.1 * i), 0.5 - 0.02 * i), (s * (1.0 + 0.1 * i), 0.95 - 0.12 * i), (s * (2.05 - 0.17 * i), 0.55 - 0.13 * i)]
                kb.stroke(k, q, 0.27, 0.16, -0.05, (0.9, 1, 0.5))
                with k.at(0, 0, 0, yaw=180):
                    kb.stroke(k, q, 0.27, 0.1, -0.05, (0.9, 1, 0.5))


def stele(k, x, y, z, side=0, face=False):
    """Stone post with a cap like a bud; side: direction of the curved slab with a lyre beside it."""
    with k.at(x, y, z):
        if k.lod:
            k.box(0.9, 0.5, 1.7)
            return
        if face:                                                   # at the corners of the wings: round-topped stone with a face
            p = Polygon([(-0.55, 0), (0.55, 0), *[(0.55 * math.cos(t), 1.25 + 0.5 * math.sin(t)) for t in np.linspace(0, math.pi, 9)]])
            s8.relief(k, p, 0.6, 0.3)
            with k.at(0, 0, 0, yaw=180):
                s8.relief(k, p, 0.05, 0.3)
            kb.mask(k, 0, 1.2, 0.4, -0.3, 120)
            return
        k.box(0.6, 0.6, 1.65)
        k.box(0.72, 0.72, 0.1, 0, 0, 1.55, bottom=True)
        k.lathe([(0.22, 1.65), (0.3, 1.8), (0.26, 1.98), (0.1, 2.1), (0, 2.16)], 7)
        if side:
            p = Polygon([(0.3, 0), (1.75, 0), (1.78, 0.5), (1.55, 1.05), (1.1, 1.2), (0.7, 1.15), (0.3, 1.25)])
            p = p if side > 0 else shapely.affinity.scale(p, -1, 1, origin=(0, 0))
            s8.relief(k, p, 0.24, 0.12)
            with k.at(0, 0, 0, yaw=180):
                s8.relief(k, shapely.affinity.scale(p, -1, 1, origin=(0, 0)), 0.24, 0.12)
            for e in (-1, 1):
                kb.stroke(k, [(side * 1.05 + e * 0.1, 0.25), (side * 1.05 + e * 0.24, 0.55), (side * 1.05 + e * 0.16, 0.95)], 0.07, 0.07, -0.12)


def crown(k):
    """Belt cornices, main cornice with brackets, attic with its figures, balustrades of the wings."""
    high = [(-M, 2.2), (-M, 0), (-C, 0), (-C, -1.5), (C, -1.5), (C, 0), (M, 0), (M, 2.2)]
    with k.use("carve"):
        if k.lod < 2:
            k.cornice([(-X, YW + 2), (-X, YW), (-M, YW), (-M, 0), (-C, 0), (-C, YC), (C, YC), (C, 0), (M, 0), (M, YW), (X, YW), (X + 0.17, YW + 2)], 0.3, 0.42, BELT - 0.42)
        kb.eaves(k, high, 0.7, TOP - EAVE, EAVE)
        if k.lod == 0:
            s8.modillions(k, high[1:-1], step=0.62, w=0.26, d=0.56, h=0.3, z=EAVE - 0.28, inset=0.3)
            kb.soffit(k, high[1:-1], 0.56, EAVE + 0.02)
    if k.lod == 0:
        with k.use("teeth"):
            for a, b in zip(high[1:-2], high[2:-1]):
                with k.along(a, b) as L:
                    sheet(k, shapely.box(0, EAVE - 0.56, L, EAVE - 0.34), EAVE - 0.56, -0.05)
    with k.use("trim"):
        for s, p in ((-1, [BACK_L, (-X, YW), (-M, YW)]), (1, [(M, YW), (X, YW), BACK_R])):
            kb.eaves(k, p, 0.68, WTOP - WEAVE, WEAVE)
            for (a, b) in zip(p[:-1], p[1:]):
                with k.along(a, b, WTOP) as L:
                    if L > 20 or k.lod:
                        k.box(L, 0.35, RAIL - WTOP, L / 2, 0.2)
                    else:
                        s8.block(k, 0, L, 0, 0.2, 0.0, 0.05)
                        k.box(L, 0.3, 0.22, L / 2, 0.2); k.box(L, 0.36, 0.2, L / 2, 0.2, RAIL - WTOP - 0.2, bottom=True)
                        e = L - 1.0 if s < 0 else 1.0              # closed piece at the corner, turned posts beside it
                        c0, c1 = (0, 2.6) if s < 0 else (L - 2.6, L)
                        k.box(c1 - c0, 0.3, 0.8, (c0 + c1) / 2, 0.2, 0.2); k.box(1.3, 0.3, 0.8, e, 0.2, 0.2)
                        q0, q1 = (2.6, L - 1.6) if s < 0 else (1.6, L - 2.6)
                        for i in range(9):
                            k.lathe([(0.08, 0.2), (0.13, 0.5), (0.06, 0.95)], 5, q0 + (q1 - q0) * (i + 0.5) / 9, 0.2, crease=80)
            stele(k, s * 20.2, YW + 0.3, RAIL, face=True)
    with k.use("stone"):                                           # attic
        ring = [(-M + 0.35, 0.35), (M - 0.35, 0.35), (M - 0.35, 14.0), (-M + 0.35, 14.0)]
        k.prism(ring, TOP - 0.1, ATTIC, top=False)
        k.flat(Polygon(ring, [list(shapely.box(-12.95, 0.85, 12.95, 13.95).exterior.coords)[:-1]]), ATTIC - 0.03)   # its top, as far as the foot of the roof
        if k.lod < 2:
            k.cornice(ring, 0.16, 0.2, ATTIC - 0.2, closed=True, kind="string")
            for s in (-1, 1):
                k.box(1.9, 1.0, ATTIC + 0.1 - TOP, s * 12.9, 0.55, TOP)
                k.box(3.2, 1.2, ATTIC + 0.15 - TOP, s * 5.6, 0.0, TOP)
        if k.lod == 0:
            with k.at(0, 0.35, 0):
                for s in (-1, 1):
                    for a, b in ((8.0, 9.5), (9.8, 11.5)):
                        s8.block(k, min(s * a, s * b), max(s * a, s * b), TOP + 0.45, TOP + 1.25, 0.07)
            s8.dentils(k, [(-M + 0.35, 0.35), (M - 0.35, 0.35)], 0.28, 0.14, 0.1, 0.12, ATTIC - 0.34)
    with k.use("statue"):
        for s in (-1, 1):
            if k.lod == 0:
                kb.figure(k, 2.1, s * 12.9, 0.5, ATTIC + 0.1, s * 24, "seated", [*kb.CLOAK[:2], ("cap", s * 0.2, -0.1, 1.3, s * 0.45, -0.3, 1.1, 0.06, 0.05)], 0.05, 520)
            elif k.lod == 1:
                kb.figure(k, 2.1, s * 12.9, 0.5, ATTIC + 0.1, s * 24, "seated", [], 0.12, 120)
            if k.lod < 2:
                stele(k, s * 6.3, 0.0, ATTIC + 0.15, -s)


def portico(k):
    """Open porch before the middle door: two banded columns, beam with the name, small gable with two resting figures, terrace with a balustrade and two candelabra on top."""
    x, y0, y1 = 2.05, -6.1, YC
    if k.lod == 2:
        with k.use("stone"):
            k.prism([(-2.75, -6.7), (2.75, -6.7), (2.75, YC), (-2.75, YC)], 5.3, BELT + 0.3, bottom=True)
            for s in (-1, 1):
                k.face([(s * x - 0.5, y0 - 0.5, FOOT), (s * x + 0.5, y0 - 0.5, FOOT), (s * x + 0.5, y0 - 0.5, 5.3), (s * x - 0.5, y0 - 0.5, 5.3)])
        return
    with k.use("carve"):
        for s in (-1, 1):
            k.box(1.1, 1.1, 0.75 - FOOT, s * x, y0, FOOT)
            k.lathe([(0.5, 0.75), (0.5, 0.9), (0.4, 1.0), (0.37, 4.75), (0.5, 4.85), (0.5, 5.0)], 12 if k.lod == 0 else 6, s * x, y0, crease=40)
            k.box(1.06, 1.06, 0.3, s * x, y0, 5.0, bottom=True)
            if k.lod == 0:
                for z in (1.45, 2.6, 3.75):                        # broad drums on the shaft
                    k.lathe([(0.38, z), (0.47, z + 0.03), (0.47, z + 0.55), (0.38, z + 0.58)], 12, s * x, y0, crease=30)
            k.box(0.95, 0.5, 5.3 - FOOT, s * x, YC - 0.25, FOOT)   # half pillars at the wall
    body = [(-2.65, YC), (-2.65, -6.65), (2.65, -6.65), (2.65, YC)]
    with k.use("carve"):
        k.prism([body[1], body[2], body[3], body[0]], 5.3, 6.2, top=False, bottom=True)
        k.cornice(body, 0.4, 0.34, 6.15)
        w = 3.05
        k.face([(-w + 0.2, -6.65, 6.48), (w - 0.2, -6.65, 6.48), (0, -6.65, 7.5)])
        s14.moulding(k, [(-w, 6.5), (0, 7.6), (w, 6.5)], [(0.0, -0.22), (0.2, -0.18), (0.38, -0.05), (0.42, 0.04), (0.0, 0.08)], -6.65)
        for s in (-1, 1):                                          # short roof behind the gable
            k.face([(s * w, -6.68, 6.54), (0, -6.68, 7.64), (0, -5.5, 7.64), (s * w, -5.5, 6.54)][::-s])
            k.face([(0, -5.5, 6.45), (s * w, -5.5, 6.45), (s * w, -5.5, 6.54), (0, -5.5, 7.64)][::-s])
        k.flat([(-2.9, -5.6), (2.9, -5.6), (2.9, YC), (-2.9, YC)], 6.5)
        for s in (-1, 1):
            k.box(0.9, 0.9, 1.25, s * 2.35, -5.1, 6.5)             # posts of the terrace with their round caps
            k.lathe([(0.5, 7.75), (0.45, 7.95), (0.2, 8.15), (0, 8.2)], 8 if k.lod == 0 else 5, s * 2.35, -5.1)
            s8.balusters(k, [(s * 2.55, -4.65), (s * 2.55, YC)][::s], 0.95, 6.5, step=0.42, post=3.0, w=0.3, r=0.1, n=5, grade="far")
            a = (s * 5.35, s * 2.66)
            s8.balusters(k, [(min(a), YC + 0.25), (max(a), YC + 0.25)], 0.95, BELT, step=0.42, post=3.0, w=0.3, r=0.1, n=5, grade="far")
    if k.lod:
        return
    with k.at(0, -6.65, 0):
        with k.use("plaque"):
            s8.block(k, -1.15, 1.15, 5.45, 5.95, 0.04)
        with k.use("carve"):
            for s in (-1, 1):
                s8.block(k, s * 1.75 - 0.3, s * 1.75 + 0.3, 5.45, 5.95, 0.05)
        words = shapely.union_all(s8.letters("BUDAI VIGADÓ", 0.24, font="DejaVu Serif", weight="normal", gap=0.16))
        b = words.bounds
        with k.use("letter"), k.nocollide():
            s14.sheet(k, shapely.affinity.translate(words.simplify(0.008), -(b[0] + b[2]) / 2, 5.6 - b[1]), -0.055)
    with k.use("statue"):
        for s in (-1, 1):                                          # a boy and a girl resting on the gable
            with k.at(s * 1.15, -6.35, 7.12):
                k.blobs([("cap", -s * 0.25, 0, 0.15, s * 0.3, 0, 0.1, 0.2, 0.17), ("cap", -s * 0.3, 0, 0.2, -s * 0.35, 0, 0.6, 0.19, 0.15), (-s * 0.36, -0.03, 0.85, 0.14, 0.15, 0.17), ("cap", s * 0.3, -0.05, 0.12, s * 0.75, -0.08, 0.22, 0.11, 0.09),
                         ("cap", s * 0.75, -0.08, 0.2, s * 1.1, -0.05, -0.15, 0.09, 0.06), ("cap", -s * 0.2, -0.1, 0.58, s * 0.2, -0.2, 0.35, 0.07, 0.05), ("cap", -s * 0.48, 0, 0.55, -s * 0.7, -0.05, 0.1, 0.07, 0.05)], 0.05, 0.4, 420)
    for s in (-1, 1):
        candelabrum(k, s * 2.05, -2.35, 7.45)


def candelabrum(k, x, y, z):
    """Wrought iron basket with one globe on top and four on arms."""
    with k.at(x, y, z), k.nocollide():
        with k.use("iron"):
            k.lathe([(0.14, 0), (0.08, 0.1), (0.05, 0.3), (0.05, 1.7)], 6)
            for a in range(6):
                t = math.radians(60 * a)
                c, d = math.cos(t), math.sin(t)
                k.tube([(0.05 * c, 0.05 * d, 0.3), (0.3 * c, 0.3 * d, 0.75), (0.3 * c, 0.3 * d, 1.25), (0.06 * c, 0.06 * d, 1.65)], 0.022, 4, caps=False)
            for a in range(4):
                t = math.radians(45 + 90 * a)
                c, d = math.cos(t), math.sin(t)
                k.tube([(0.05 * c, 0.05 * d, 1.45), (0.35 * c, 0.35 * d, 1.35), (0.5 * c, 0.5 * d, 1.55), (0.5 * c, 0.5 * d, 1.7)], 0.025, 4, caps=False)
        with k.use("globe"):
            for a in range(4):
                t = math.radians(45 + 90 * a)
                k.lathe([(0.07, 1.7), (0.16, 1.84), (0.07, 1.98), (0, 2.0)], 6, 0.5 * math.cos(t), 0.5 * math.sin(t))
            k.lathe([(0.08, 1.75), (0.18, 1.95), (0.08, 2.13), (0, 2.15)], 6)
        k.lamp(0, 0, 1.9, 14)


def roofs(k):
    with k.use("slate"):
        s8.mansard(k, (-12.9, 0.9, 12.9, 13.9), (-6.6, 5.2, 6.6, 9.6), ATTIC - 0.1, 26.0, rows=6, bulge=0.75)
    with k.use("zinc"):
        k.prism([(-6.9, 5.0), (6.9, 5.0), (6.9, 9.8), (-6.9, 9.8)], 25.8, 26.35)
        k.prism([(-13.2, 14.0), (13.2, 14.0), (5.5, 33.0), (-5.5, 33.0)], WEAVE, 24.2)          # the hall behind
        yard = shapely.box(-5.0, 34.5, 6.0, 49.0)
        side = Polygon([(-X, YW + 0.3), (X, YW + 0.3), BACK_R, BACK_L]).difference(shapely.box(-M + 0.3, 0, M - 0.3, 13.9)).difference(yard)
        for p in _parts(side):
            v, f = _earcut(shapely.geometry.polygon.orient(p))
            k.mesh(np.column_stack([v, np.full(len(v), WTOP + 0.15)]), f, uv=v)
    with k.use("trim"):
        y = list(shapely.geometry.polygon.orient(yard).exterior.coords)[:-1]
        for a, b in zip(y, y[1:] + y[:1]):
            k.face([(*b, 2.0), (*a, 2.0), (*a, WTOP + 0.15), (*b, WTOP + 0.15)])
        k.flat(y, 2.0)
    if k.lod < 2:
        with k.use("crest"):
            s8.crest(k, [(-6.7, 5.2), (6.7, 5.2)], 0.55, 26.35, closed=False, step=0.6, rings=False)
            if k.lod == 0:
                for s in (-1, 1):                                  # scrolls at both ends of the crest
                    with k.at(s * 6.9, 5.2, 26.3):
                        k.lathe([(0.2, 0), (0.36, 0.25), (0.36, 0.55), (0.18, 0.8), (0.1, 1.0), (0, 1.05)], 7)
        kb.lightning(k, [(-3, 7, 26.35), (5, 7, 26.35)], 1.3, "iron") if k.lod == 0 else None


def build(k):
    materials(k)
    kb.calm_walls(k)
    wing(k, -1); wing(k, 1)
    high_block(k)
    middle(k)
    crown(k)
    portico(k)
    with k.along((X, YW), BACK_R) as L:
        flank(k, L, True)
    with k.along(BACK_L, (-X, YW)) as L:
        flank(k, L, False)
    with k.along(BACK_R, BACK_L) as L, k.use("trim"):              # fire wall to the next house
        k.face([(0, 0, FOOT), (L, 0, FOOT), (L, 0, RAIL), (0, 0, RAIL)])
        k.face([(L, 0.3, WTOP), (0, 0.3, WTOP), (0, 0.3, RAIL), (L, 0.3, RAIL)]); k.face([(0, 0, RAIL), (L, 0, RAIL), (L, 0.3, RAIL), (0, 0.3, RAIL)])
    roofs(k)
    if k.lod < 2:
        with k.at(0, YC - 0.05, 0):
            for s in (-1, 1):
                with k.at(s * 6.05, 0, 8.3, scale=0.62):
                    kb.wall_flag(k, 0, 0, s, s < 0)
    for x in (-15, -5, 5, 15):
        k.flood(x, -17, 0.4, 120)
    k.flood(-4, -1.9, 7.2, 14); k.flood(4, -1.9, 7.2, 14)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("buda_vigado", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w234250234"], rays=(56, 32, 24), pads=[([(-X, -8.0), (X, -8.0), (X, 0.5), (-X, 0.5)], -0.1)],
                  info={"name": "Budai Vigadó", "year": "1900", "architect": "Mór Kallina, Aladár Árkay"})
