"""Károly körút 2 / Kossuth Lajos utca (about 1900): the pink corner house at the crossing of Astoria, opposite the hotel. Arcade of square pillars of pale stone, a storey of large wooden windows under a
deep cove, balcony of wrought iron all round, round-headed windows under scrolled hoods, oriel beside the corner, cartouches, mansard of two-coloured lozenges and a pavilion with a dome on the corner.

Sources: outline from the map (w228693186): 24.7 m to Kossuth Lajos utca, 12.6 m to Károly körút. Axes and heights from one photograph solved against the outline (Globetrotter19, 2016, "Cornerhouse. - 2 Karoly
Blvd, 2016 Budapest", CC BY-SA 3.0; 12 points, error 4 to 44 pixels of 2560, that is up to half a metre) and checked with a second one (Cabeza2000, September 2024, CC BY-SA 4.0), which also gives the colours.
Guessed: depth of the arcade and what lies behind it, the roof behind the mansards, yard and fire walls.

Frame: origin in the middle of the front to Kossuth Lajos utca, which lies in y = 0 and looks to -y (south-south-east). The corner to the crossing is on the right (+x), Károly körút runs from there towards +y.
Places along the fronts (s): metres from the left end of each front, for Károly körút from the corner.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

ID, FRONT, E, N = "w228693186", 159.9, 1453.095, -397.645
W2, SIDE = 12.325, (11.99, 12.63)                                                               # half of the front to Kossuth Lajos utca; the far end of the side to Károly körút
RING = [(W2, 0.0), SIDE, (0.41, 14.32), (-1.43, 14.19), (-1.46, 8.61), (-6.56, 8.65), (-6.8, 13.81), (-14.12, 13.23), (-W2, 0.0)]
LA, LB = 2 * W2, math.dist((W2, 0), SIDE)
LINTEL, LEDGE, HEAD, FLOOR1, COURSE, STR, FLOOR3, TOP, EAVE, ATTIC = 4.5, 6.15, 9.45, 10.6, 14.5, 19.15, 19.95, 24.2, 25.4, 25.95
AX_A, BAY, AX_B, LAST = [3.25, 6.4, 9.65, 12.85, 16.15], 20.85, [2.05, 4.7, 7.35], 10.25          # middles of the windows
OPEN_A = [(1.12, 4.45), (5.1, 7.0), (7.85, 10.95), (11.55, 13.6), (14.3, 17.6), (19.47, 22.99)]    # between the pillars of the arcade
OPEN_B = [(1.31, 3.41), (4.43, 6.54), (7.52, 11.35)]
MEZZ_A = [(1.5, 4.85), (5.45, 7.4), (8.0, 11.6), (12.1, 13.95), (14.5, 17.55)]                    # large windows of the storey above it
MEZZ_BAY, MEZZ_B = [(19.2, 20.1), (20.45, 22.1), (22.45, 23.2)], [(1.45, 3.6), (4.1, 6.2), (6.7, 8.85)]
DEEP = 1.5                                                                                         # depth of the pillars
TOWER, DRUM = (8.3, 4.7), 1.5                                                                       # middle of the dome, half of its width


def materials(k):
    k.material("pink", "#cf8a7e", rough=v.PAINT, vary=0.06)
    k.material("light", "#d9b1a6", rough=v.PAINT, vary=0.06)
    k.material("quoin", "#dab4a9", rough=v.PAINT, pattern="rustic", size=(3.0, 0.37), line=0.02, color2="#a06f66", vary=0.04)
    k.material("trim", "#cb877c", rough=v.PAINT, vary=0.06)
    k.material("stucco", "#b3a393", vary=0.16)
    k.material("slab", "#a79c8c", pattern="ashlar", size=(0.62, 0.95), line=0.012, color2="#6f665a", color3="#8d8171", vary=0.13)
    k.material("red", "#8b6257", pattern="rustic", size=(3.0, 0.42), line=0.03, color2="#573c35", vary=0.12)
    k.material("post", "#4b4a45", rough=0.6, vary=0.14)
    k.material("cove", "#59626a", rough=0.6, vary=0.08)
    k.material("panel", "#98a1a8", rough=0.6, vary=0.06)
    k.material("zinc", "#9c9f95", rough=0.66, metal=0.1, vary=0.16)
    k.material("sheet", "#8f9698", rough=0.55, metal=0.3, vary=0.08)
    k.material("lozenge", "#91856b", rough=0.8, pattern="diamond", size=(0.62, 0.62), color2="#796e57", color3="#5f5747", vary=0.2)
    k.material("glass", "#3a4247", rough=0.1, kind="window", pattern="panes", size=(0.62, 0.9), color2="#dfe0dc", line=0.085, lit=0.4, sash="transom")
    k.material("pair", "#3a4247", rough=0.1, kind="window", pattern="panes", size=(0.75, 1.2), color2="#dfe0dc", line=0.085, lit=0.4)
    k.material("large", "#3a4247", rough=0.1, kind="window", pattern="panes", size=(0.52, 0.66), color2="#d4d8d8", line=0.06, lit=0.5, inside="home")
    k.material("shop", "#2b3032", rough=0.08, kind="window", pattern="panes", size=(1.5, 2.9), color2="#4d4a44", line=0.07, lit=0.9, inside="hall")
    k.material("iron", "#2c2b2b", rough=0.55, metal=0.4)
    k.material("scrolls", "#2c2b2b", rough=0.55, metal=0.4, pattern="lattice", size=(0.62, 1.0), line=0.03, scrolls=True)
    k.material("floor", "#8b867c", pattern="paving", size=(0.6, 0.6), line=0.01, vary=0.1)
    k.material("ceiling", "#a9a196", vary=0.05)
    k.material("rear", "#b9ab97", vary=0.1)
    k.material("flat", "#9b9d9d", rough=0.8, vary=0.1)
    k.material("chimney", "#97735f", pattern="brick", size=(0.29, 0.08), line=0.01, vary=0.16)
    k.material("lantern", "#ffd9a0", kind="light")


# ---- pieces in the frame of a wall --------------------------------------------------------------------------------------------------------

def scroll(k, x, z, r, turn=1, d=0.3, n=9):
    """Volute: a band that rolls in, with a knob in the middle."""
    a = np.linspace(0, 1.55 * math.pi, n)
    out = [(x + turn * (r * (1 - 0.13 * t)) * math.cos(t), z + (r * (1 - 0.13 * t)) * math.sin(t)) for t in a]
    inn = [(x + turn * (r * (0.68 - 0.13 * t)) * math.cos(t), z + (r * (0.68 - 0.13 * t)) * math.sin(t)) for t in a]
    s8.relief(k, Polygon(out + inn[::-1]).buffer(0), d)
    s8.relief(k, v.rounded(x, z, r * 0.5, r * 0.5, 6), d)


def cartouche(k, x, z, w, h, d=0.3, mat="zinc"):
    """Shield with a rolled frame: on the attic, on the pilasters, over the windows."""
    if k.lod:
        if k.lod == 1:
            with k.use(mat):
                s8.relief(k, v.rounded(x, z + h * 0.45, w, h * 0.9, 6), d)
        return
    with k.use(mat):
        ring = v.rounded(x, z + h * 0.45, w, h * 0.86, 10).difference(v.rounded(x, z + h * 0.47, w * 0.52, h * 0.5, 8))
        s8.relief(k, ring, d)
        v.plane(k, v.rounded(x, z + h * 0.47, w * 0.56, h * 0.54, 8), -d * 0.55)
        s8.relief(k, [(x - w * 0.3, z + h * 0.8), (x + w * 0.3, z + h * 0.8), (x + w * 0.16, z + h), (x - w * 0.16, z + h)], d * 1.15)
        for s in (-1, 1):
            s8.relief(k, v.rounded(x + s * w * 0.46, z + h * 0.72, w * 0.3, w * 0.3, 6), d * 1.1)
            s8.relief(k, v.rounded(x + s * w * 0.3, z + h * 0.08, w * 0.26, w * 0.26, 6), d)


def garland(k, x, z, w, h):
    """Relief field over the windows of the top storey: a plate with an eared frame, a garland and a mask."""
    if k.lod == 2:
        return
    with k.use("stucco"):
        s8.relief(k, [(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h * 0.72), (x + w * 0.3, z + h * 0.86), (x - w * 0.3, z + h * 0.86), (x - w / 2, z + h * 0.72)], 0.07)
        if k.lod:
            return
        v.swag(k, x, z + h * 0.74, w * 0.84, h * 0.42, 0.15, 0.17, n=6, flat=False)
        s8.relief(k, v.rounded(x, z + h * 0.84, w * 0.2, h * 0.42, 7), 0.24)
        for s in (-1, 1):
            s8.relief(k, v.rounded(x + s * w * 0.42, z + h * 0.8, w * 0.13, h * 0.3, 6), 0.2)
            s8.relief(k, v.rounded(x + s * w * 0.2, z + h * 0.66, w * 0.14, h * 0.2, 5), 0.17)
    with k.use("light"):
        v.plane(k, s8.box_poly(x - w * 0.34, z + h * 0.1, x + w * 0.34, z + h * 0.34), -0.085)


def strip_field(k, x, z0, z1, w=0.5):
    """Flat pilaster between two windows with a sunk panel and drops."""
    if k.lod:
        return
    with k.use("pink"):
        s8.block(k, x - w / 2, x + w / 2, z0, z1, 0.06)
        s8.block(k, x - w * 0.62, x + w * 0.62, z1 - 0.16, z1, 0.12)
    with k.use("trim"):
        for q in (-0.3, 0.0, 0.3):
            s8.block(k, x + q * w - 0.035, x + q * w + 0.035, z1 - 0.95, z1 - 0.3, 0.085)


def pilaster(k, a, b, z0, z1, d=0.14, mat="quoin", cap=None):
    """Banded corner strip."""
    with k.use(mat):
        if k.lod == 2:
            v.plane(k, s8.box_poly(a, z0, b, z1), -d * 0.5)
        else:
            s8.block(k, a, b, z0, z1, d)
    if cap and not k.lod:
        cartouche(k, (a + b) / 2, z1 - 0.75, min(0.75, b - a), 1.05, 0.24, "stucco")


def hooded(k, x, z0, z1, w, rich=False, balls=True):
    """Round-headed window of the first floor: wedge stones round the arch, a scrolled hood on long consoles, flowers under it."""
    if k.lod == 2:
        return
    r = w / 2 + 0.52
    spring = z1 - w / 2
    top = [(x + r * math.cos(t), spring + 0.3 + r * math.sin(t)) for t in np.linspace(0, math.pi, 9 if not k.lod else 5)]
    low = [(x + (r - 0.3) * math.cos(t), spring + 0.3 + (r - 0.3) * math.sin(t)) for t in np.linspace(0, math.pi, 9 if not k.lod else 5)]
    with k.use("stucco" if rich else "trim"):
        s8.relief(k, Polygon([*top, *low[::-1]]).buffer(0), 0.5)
        if k.lod:
            return
        for s in (-1, 1):
            s8.strip(k, 0.42, x + s * (r + 0.12), spring + 0.18, 0.2, 0.62)                                                # the ends of the hood run out level
            s8.strip(k, 0.24, x + s * (r - 0.14), spring - 0.85, 1.05, 0.42, ((0.2, 0), (0.45, 0.25), (0.4, 0.6), (1, 0.9), (1, 1)))  # consoles
    with k.use("stucco"):
        if rich:
            for dx, dz, a in ((0, 0.62, 0.42), (-0.3, 0.48, 0.34), (0.3, 0.48, 0.34), (-0.52, 0.16, 0.28), (0.52, 0.16, 0.28), (-0.62, -0.22, 0.24), (0.62, -0.22, 0.24), (-0.66, -0.6, 0.2), (0.66, -0.6, 0.2)):
                s8.relief(k, v.rounded(x + dx * w / 1.2, spring + 0.28 + dz, a, a, 6), 0.34)
        else:
            s8.relief(k, [(x - 0.14, z1 - 0.05), (x + 0.14, z1 - 0.05), (x + 0.22, z1 + 0.42), (x - 0.22, z1 + 0.42)], 0.26)
        if balls:
            for s in (-1, 1):
                k.sphere(0.17, x + s * (r + 0.14), -0.32, spring + 0.56, n=6)


def keystone(k, x, z1, w):
    """Arched window without a hood: wedge stones and a cartouche on the keystone."""
    if k.lod:
        return
    spring = z1 - w / 2
    with k.use("light"):
        for t in np.linspace(0.12, math.pi - 0.12, 9):
            c, s, r0, r1 = math.cos(t), math.sin(t), w / 2 + 0.03, w / 2 + 0.42
            q = [(x + r0 * c - 0.1 * s * 0.8, spring + r0 * s + 0.1 * c * 0.8), (x + r0 * c + 0.1 * s * 0.8, spring + r0 * s - 0.1 * c * 0.8), (x + r1 * c + 0.14 * s, spring + r1 * s - 0.14 * c), (x + r1 * c - 0.14 * s, spring + r1 * s + 0.14 * c)]
            s8.relief(k, Polygon(q).buffer(0), 0.07)
    cartouche(k, x, z1 - 0.05, 0.8, 0.95, 0.26, "stucco")


# ---- the storeys ---------------------------------------------------------------------------------------------------------------------------

def arcade(k, L, opens):
    """Pillars of the ground floor, the band of slabs above them with its ledge."""
    ops = [(s8.box_poly(a, v.FOOT, b, LINTEL), "open") for a, b in opens]
    with k.use("slab"):
        if k.lod == 2:
            v.plane(k, s8.box_poly(0, v.FOOT, L, LEDGE))
            with k.use("shop"):
                for a, b in opens:
                    v.plane(k, s8.box_poly(a, 0, b, LINTEL), -0.05, (a, 0), k.rng.random())
            return
        g = s8.box_poly(0, v.FOOT, L, LEDGE)
        for p, _ in ops:
            g = g.difference(p)
        v.plane(k, g)
        for a, b in opens:                                                                          # the sides of the pillars and the underside of the beams
            k.face([(a, 0, v.FOOT), (a, 0, LINTEL), (a, DEEP, LINTEL), (a, DEEP, v.FOOT)][::-1]); k.face([(b, 0, v.FOOT), (b, 0, LINTEL), (b, DEEP, LINTEL), (b, DEEP, v.FOOT)])
            k.face([(a, 0, LINTEL), (b, 0, LINTEL), (b, DEEP, LINTEL), (a, DEEP, LINTEL)][::-1])
    with k.use("slab"):
        s8.block(k, 0, L, LEDGE - 0.12, LEDGE, 0.1)


def large_windows(k, parts, ends):
    """Storey over the arcade: posts of dark wood, windows with many white panes, grey panels under them, above them a cove with brackets that carries the balcony."""
    for a, b in parts:
        zs = LEDGE + 0.85
        with k.use("large"):
            y = 0.22 if not k.lod else -0.05
            if k.lod < 2 or b - a > 1:
                v.plane(k, s8.box_poly(a, zs, b, HEAD), y, (a, zs), k.rng.random())
        if k.lod < 2:
            with k.use("panel"):
                v.plane(k, s8.box_poly(a, LEDGE, b, zs), 0.16 if not k.lod else -0.05)
                if not k.lod:
                    k.face([(a, 0, LEDGE), (b, 0, LEDGE), (b, 0.24, LEDGE), (a, 0.24, LEDGE)])
    a, b = ends
    edges = [a] + [q for p in parts for q in p] + [b]
    with k.use("post"):
        for p, q in zip(edges[::2], edges[1::2]):
            if q - p < 0.05:
                continue
            if k.lod:
                v.plane(k, s8.box_poly(p, LEDGE, q, HEAD))
                continue
            k.face([(p, 0, LEDGE), (q, 0, LEDGE), (q, 0, HEAD), (p, 0, HEAD)])
            k.face([(q, 0, LEDGE), (q, 0.24, LEDGE), (q, 0.24, HEAD), (q, 0, HEAD)]); k.face([(p, 0.24, LEDGE), (p, 0, LEDGE), (p, 0, HEAD), (p, 0.24, HEAD)])
            m = (p + q) / 2
            s8.block(k, m - 0.1, m + 0.1, LEDGE + 0.1, HEAD - 0.5, 0.1)
            s8.strip(k, 0.26, m, HEAD - 0.6, 0.55, 0.3, ((0.3, 0), (0.55, 0.4), (1, 0.8), (1, 1)))
            k.beam((m, -0.05, HEAD - 0.05), (m, -0.78, FLOOR1 - 0.34), 0.16, 0.24)                        # bracket in the cove
        s8.block(k, a, b, HEAD, HEAD + 0.18, 0.08)
        k.face([(a, 0, HEAD), (a, 0.24, HEAD), (b, 0.24, HEAD), (b, 0, HEAD)])
    with k.use("cove"):
        k.face([(a, 0, HEAD + 0.18), (b, 0, HEAD + 0.18), (b, -0.82, FLOOR1 - 0.3), (a, -0.82, FLOOR1 - 0.3)])


def storeys(k, L, axes, pairs):
    """Wall of the first, second and third floor of a front. axes: middles of the single windows, pairs: middles of the coupled windows of the top storey (or single ones, if they are in `axes` too)."""
    first = [(v.arch(x, FLOOR1 + 0.1, 1.25, 3.2, n=6)[0] if k.lod < 2 else rect(x, FLOOR1 + 0.1, 1.25, 3.1)[0], "glass") for x in axes]
    second = [(rect(x, 16.0, 1.25, 2.2)[0], "glass") for x in axes]
    third = [(rect(x + s, 20.65, 0.78, 1.9)[0], "pair") for x in axes if x in pairs for s in (-0.63, 0.63)] + [(rect(x, 20.6, 1.12, 1.95)[0], "glass") for x in axes if x not in pairs]
    for z0, z1, ops, mat in ((LEDGE, COURSE, first, "quoin"), (COURSE, STR, second, "light"), (STR, EAVE + 0.3, third, "pink")):
        if z0 == LEDGE:
            z0 = HEAD                                                                                # below lies the storey of the large windows
        with k.use(mat):
            v.wall(k, 0, 0, ops, 0.24, outline=s8.box_poly(0, z0, L, z1), reveal="trim" if mat != "light" else "light")
    with k.use("trim"):
        for p, _ in second + third:
            x0, z0, x1, _z = p.bounds
            s8.sill(k, (x0 + x1) / 2, z0, x1 - x0 + 0.34, 0.2, 0.14)
        if not k.lod:
            for p, _ in second:
                s8.frame(k, (p, ""), 0.16, 0.06)


def front_a(k):
    """Kossuth Lajos utca."""
    L = LA
    arcade(k, L, OPEN_A)
    large_windows(k, MEZZ_A, (1.3, 17.9))
    with k.use("red"):
        v.plane(k, s8.box_poly(17.9, LEDGE, L, FLOOR1), -0.015)                             # before the wall of the storey above, which begins at HEAD
    storeys(k, L, [*AX_A, BAY], [*AX_A, BAY])
    with k.at(0, -0.02, 0):
        pilaster(k, 0, 1.3, LEDGE, FLOOR1 - 0.3, 0.1, "red")
        pilaster(k, 17.9, 19.0, LEDGE, FLOOR1 - 0.3, 0.1, "red")
        pilaster(k, 23.3, L + 0.12, LEDGE, FLOOR1 - 0.3, 0.1, "red")                                     # closes the corner with the strip of the other front
    for a, b in ((0.05, 0.95), (17.45, 18.6), (23.0, LA)):
        pilaster(k, a, b, STR + 0.8, TOP, 0.14, cap=True)
        pilaster(k, a, b, FLOOR1, STR - 0.3, 0.12)
    for x in AX_A:
        hooded(k, x, FLOOR1, FLOOR1 + 3.3, 1.25)
        garland(k, x, 22.75, 2.2, 1.15)
        if k.lod == 0:
            s8.relief(k, v.rounded(x, 24.0, 0.42, 0.5, 6), 0.3)
    for p, q in zip(AX_A[:-1], AX_A[1:]):
        strip_field(k, (p + q) / 2, 15.65, 18.75)
        strip_field(k, (p + q) / 2, 20.6, 23.9)
    strip_field(k, 1.55, 15.65, 18.75, 0.4)
    balcony(k, 0.0, 17.55, [0.12, 4.85, 8.0, 11.25, 14.5, 17.45])
    oriel(k)


def front_b(k):
    """Károly körút."""
    L = LB
    arcade(k, L, OPEN_B)
    large_windows(k, MEZZ_B, (1.25, 9.1))
    with k.use("red"):
        v.plane(k, s8.box_poly(9.1, LEDGE, L, FLOOR1), -0.015); v.plane(k, s8.box_poly(0, LEDGE, 1.25, FLOOR1), -0.015)
    storeys(k, L, [*AX_B, LAST], [])
    with k.at(0, -0.02, 0):
        pilaster(k, 0, 1.25, LEDGE, FLOOR1 - 0.3, 0.1, "red")
        pilaster(k, 9.1, L, LEDGE, FLOOR1 - 0.3, 0.1, "red")
    with k.use("large"):
        if k.lod < 2:
            v.plane(k, s8.box_poly(LAST - 0.58, LEDGE + 0.7, LAST + 0.58, HEAD), -0.14, (LAST - 0.58, LEDGE + 0.7), k.rng.random())
    for a, b in ((0.0, 0.95), (8.78, 9.62), (11.4, L)):
        pilaster(k, a, b, STR + 0.8, TOP, 0.14, cap=True)
        pilaster(k, a, b, FLOOR1, STR - 0.3, 0.12)
    for i, x in enumerate(AX_B):
        hooded(k, x, FLOOR1, FLOOR1 + 3.3, 1.25, rich=True) if i == 1 else keystone(k, x, FLOOR1 + 3.3, 1.25)
        garland(k, x, 22.75, 1.7, 1.1)
    garland(k, LAST, 22.75, 1.2, 0.8)
    for p, q in zip(AX_B[:-1], AX_B[1:]):
        strip_field(k, (p + q) / 2, 15.65, 18.75, 0.6)
        strip_field(k, (p + q) / 2, 20.6, 23.9, 0.7)
    balcony(k, 1.25, 8.9, [1.3, 3.55, 6.1, 8.85])
    parapet(k, [(0.0, -0.95), (1.25, -0.95)]); parapet(k, [(8.9, -0.95), (L, -0.95)], 1.05, holes=True)
    if not k.lod:
        with k.use("light"), k.at(0, -0.24, 0):
            s8.balusters(k, [(9.7, 0), (10.85, 0)], 0.7, STR + 0.8, step=0.24, post=9, w=0.2, r=0.07, n=5)


def parapet(k, path, h=0.95, holes=False):
    """Stone part of the balcony: slab, closed parapet with a handrail."""
    if k.lod == 2:
        return
    with k.use("light"):
        for a, b in zip(path[:-1], path[1:]):
            with k.along(a, b) as L:
                k.box(L, 0.16, h - 0.14, L / 2, 0.06, FLOOR1, top=False); k.box(L, 0.28, 0.14, L / 2, 0.06, FLOOR1 + h - 0.14, bottom=True)
                if not k.lod:
                    for x in v.spread(0.2, L - 0.2, max(1, round(L / 0.8))):
                        with k.use("trim" if holes else "stucco"):
                            s8.relief(k, v.rounded(x, FLOOR1 + 0.42, 0.42, 0.42, 8), 0.05, -0.02)


def balcony(k, a, b, posts):
    """Slab with a moulded edge, railing of wrought iron between stone posts."""
    d = 1.0
    if k.lod == 2:
        with k.use("iron"):
            v.plane(k, s8.box_poly(a, FLOOR1 - 0.3, b, FLOOR1 + 0.7), -0.2)
        return
    v.rail(k, [(a + 0.05, -d + 0.08), (b - 0.05, -d + 0.08)], 1.0, FLOOR1, "scrolls", "iron", 0.06)
    if not k.lod:
        with k.use("light"):
            for x in posts[1:-1]:
                k.box(0.26, 0.26, 1.06, x, -d + 0.1, FLOOR1); k.sphere(0.15, x, -d + 0.1, FLOOR1 + 1.04, n=5)


def slabs(k):
    """The balcony and the ledges run round the corner in one piece."""
    with k.use("light"):
        if k.lod < 2:
            k.sweep([(-0.2, 0), (0.86, 0), (0.98, 0.1), (1.04, 0.28), (-0.2, 0.3)], [(-W2, 0.0), (W2, 0.0), SIDE], z=FLOOR1 - 0.3)
    full = [(-W2, 0.0), (W2, 0.0), SIDE]
    with k.use("trim"):
        if k.lod < 2:
            v.course(k, full, COURSE - 0.14, 0.24, 0.12)
            v.course(k, full, STR + 0.8, 0.2, 0.14)
        v.crown(k, full, STR - 0.1, FLOOR3 - STR + 0.1, 0.72, 0.78 if not k.lod else 0.0, w=0.28)
        v.crown(k, full, TOP, EAVE - TOP, 0.85, 0.95 if not k.lod else 0.0, w=0.28)
    with k.use("pink"):
        k.sweep([(0.3, 0), (0.34, 0.5), (0.1, 0.56), (-0.3, 0.5)] if k.lod < 2 else [(0.3, 0), (0.3, 0.55), (0, 0.55)], full, z=EAVE - 0.02)


def oriel(k):
    """Bay beside the corner: three sides through the first and second floor, rich hood, stone balcony on top, arched gable with two volutes in the main cornice."""
    x, w, d, c = BAY, 2.3, 0.62, 0.85
    ring = [(x - w / 2 - c, 0), (x - w / 2, -d), (x + w / 2, -d), (x + w / 2 + c, 0)]
    for i, (p, q) in enumerate(zip(ring[:-1], ring[1:])):
        with k.along(p, q) as L:
            if i == 1:
                low = [(v.arch(L / 2, FLOOR1 + 0.1, 1.2, 3.25, n=6)[0] if k.lod < 2 else rect(L / 2, FLOOR1 + 0.1, 1.2, 3.1)[0], "glass")]
                up = [(rect(L / 2, 16.0, 1.25, 2.2)[0], "glass")]
            else:
                low, up = [(rect(L / 2, FLOOR1 + 0.1, 0.42, 2.9)[0], "pair")], [(rect(L / 2, 16.0, 0.42, 2.2)[0], "pair")]
            with k.use("quoin"):
                v.wall(k, 0, 0, low, 0.18, outline=s8.box_poly(0, FLOOR1, L, COURSE), reveal="light")
            with k.use("light" if i == 1 else "pink"):
                v.wall(k, 0, 0, up, 0.18, outline=s8.box_poly(0, COURSE, L, STR + 0.1), reveal="light")
            if i == 1:
                hooded(k, L / 2, FLOOR1, FLOOR1 + 3.35, 1.2, rich=True)
                with k.use("trim"):
                    s8.sill(k, L / 2, 16.0, 1.7, 0.2, 0.14)
            # the storey of the large windows below is part of the bay too
            with k.use("large"):
                v.plane(k, s8.box_poly(0.1, LEDGE + 0.85, L - 0.1, HEAD), 0.05, (0.1, LEDGE + 0.85), k.rng.random())
            if k.lod < 2:
                with k.use("panel"):
                    v.plane(k, s8.box_poly(0, LEDGE, L, LEDGE + 0.85), 0.04)
                with k.use("post"):
                    for a in (0, L - 0.1):
                        v.plane(k, s8.box_poly(a, LEDGE, a + 0.1, HEAD), 0.0)
                    v.plane(k, s8.box_poly(0, HEAD, L, FLOOR1 - 0.3), 0.0)
    with k.use("slab"):
        k.flat([(x - w / 2 - c, 0), (x - w / 2, -d), (x + w / 2, -d), (x + w / 2 + c, 0)], LEDGE, up=False)
    if k.lod < 2:
        parapet(k, [(17.55, -0.95), (19.0, -0.95), (19.6, -1.25), (22.1, -1.25), (22.8, -0.95), (LA + 0.95, -0.95)])
        with k.use("light"):
            k.prism([(18.5, -0.8), (19.58, -1.34), (22.12, -1.34), (23.38, -0.8)], FLOOR1 - 0.31, FLOOR1, bottom=True)      # its edge runs 0.09 m before the parapet and ends inside the slab of the balcony
        with k.use("light"):
            k.prism([(a, b) for a, b in ((x - w / 2 - c - 0.1, 0), (x - w / 2 - 0.1, -d - 0.5), (x + w / 2 + 0.1, -d - 0.5), (x + w / 2 + c + 0.1, 0))], STR - 0.1, FLOOR3 + 0.06, bottom=True)
            if not k.lod:
                s8.balusters(k, [(x - w / 2 - c, -0.1), (x - w / 2 - 0.02, -d - 0.32), (x + w / 2 + 0.02, -d - 0.32), (x + w / 2 + c, -0.1)], 0.85, FLOOR3 + 0.06, step=0.26, post=9, w=0.24, r=0.085, n=5)
        garland(k, x, 22.75, 2.2, 1.15)
    # the arched gable
    r, zc, half = 2.9, EAVE - 0.55, 2.72
    a0 = math.asin(half / r) * 0.98
    n = 8 if not k.lod else 4
    arc = lambda q, lo, hi: [(x + q * math.sin(t), zc + q * 0.72 * math.cos(t)) for t in np.linspace(lo, hi, n)]
    with k.use("pink"):
        v.plane(k, Polygon([(x - half, EAVE - 0.9), (x + half, EAVE - 0.9), *arc(r * 0.97, a0, -a0)]).buffer(0), -0.3)
    with k.use("trim"):
        for s in (-1, 1):
            s8.relief(k, Polygon([*arc(r * 1.06, s * a0, s * 0.42), *arc(r * 0.88, s * 0.42, s * a0)]).buffer(0), 0.95)
            if not k.lod:
                scroll(k, x + s * 0.95, zc + r * 0.58, 0.44, -s, 1.0)


# ---- roofs ---------------------------------------------------------------------------------------------------------------------------------

def roof(k):
    """Mansards along both streets, level roof behind them, fire walls and yard."""
    z0, z1, d, d0 = ATTIC - 0.1, 29.55, 3.1, 0.25
    a = -W2
    end = lambda y: a - 1.795 * y / 13.23                                                                              # line of the wall to the neighbour in Kossuth Lajos utca
    with k.use("lozenge"):
        k.face([(end(d0), d0, z0), (6.0, d0, z0), (6.0, d, z1), (end(d), d, z1)])                                                  # Kossuth Lajos utca, as far as the pavilion
        k.face([(12.06, 8.6, z0), (SIDE[0] - 0.25, SIDE[1], z0), (SIDE[0] - d, SIDE[1], z1), (12.06 - d, 8.6, z1)])        # Károly körút, behind the pavilion
    with k.use("sheet"):
        if k.lod < 2:
            for p, q in (((a, d, z1), (6.0, d, z1)), ((12.06 - d, 8.0, z1), (SIDE[0] - d, SIDE[1], z1))):
                k.beam(p, q, 0.34, 0.2)
            k.beam((SIDE[0] - 0.1, SIDE[1] - 0.12, z0), (SIDE[0] - d, SIDE[1] - 0.12, z1 + 0.15), 0.34, 0.3)               # coping of the fire walls
            k.beam((end(d0) + 0.12, d0, z0), (end(d) + 0.12, d, z1 + 0.15), 0.34, 0.3)
    with k.use("flat"):
        k.flat([(end(d), d), (SIDE[0] - d, d), (SIDE[0] - d, SIDE[1]), (0.41, 14.32), (-1.43, 14.19), (-1.46, 8.61), (-6.56, 8.65), (-6.8, 13.81), (-14.12, 13.23)], z1)
    rows = (11.0, 15.0, 19.0, 23.0)
    with k.use("rear"):
        for p, q, prof in ((SIDE, (0.41, 14.32), [(0, v.FOOT), (11.7, v.FOOT), (11.7, z1), (d, z1), (d0, z0), (0, z0)]), ((-14.12, 13.23), (-W2, 0.0), [(0, v.FOOT), (13.35, v.FOOT), (13.35, z0), (13.35 - d0, z0), (13.35 - d, z1), (0, z1)])):
            with k.along(p, q):
                v.plane(k, prof)
    ring = [(0.41, 14.32), (-1.43, 14.19), (-1.46, 8.61), (-6.56, 8.65), (-6.8, 13.81), (-14.12, 13.23)]
    for p, q in zip(ring[:-1], ring[1:]):
        v.plain(k, p, q, z1, max(1, round(math.dist(p, q) / 3.0)) if math.dist(p, q) > 2.5 else 0, rows, 1.1, 1.8, mat="rear", glass="pair")
    v.chimneys(k, [(-9.0, 6.0), (-2.0, 6.0), (3.5, 10.5, 90), (-12.9, 9.0, 90)], z1 - 0.2, 1.7, 0.7, 1.7)
    with k.at(-W2, 0, 0):                                                                                              # shields and points on the attic of the long front
        for x in AX_A:
            cartouche(k, x + 0.05, EAVE + 0.02, 1.15, 1.75, 0.3)
    if not k.lod:
        with k.use("zinc"):
            for x, y in ((-W2 + 0.3, 0.1), (17.6 - W2, 0.1), (11.9, 10.1), (11.9, 12.2)):
                point(k, x, y, ATTIC, 2.3)


def point(k, x, y, z, h):
    """Obelisk with a ball on a small foot, of zinc."""
    k.box(0.5, 0.5, h * 0.26, x, y, z)
    k.lathe([(0.3, h * 0.26), (0.2, h * 0.36), (0.1, h * 0.8), (0.17, h * 0.86), (0.13, h * 0.95), (0, h)], 5, x, y, z, crease=50)


def pavilion(k):
    """Roof over the corner: steep slopes of lozenges with ribs, railing below and a gallery half way up, oval window in a scrolled frame, square drum, dome with four edges, tall finial."""
    x0, x1, y0, y1 = 5.1, 12.0, 0.3, 9.3
    z0, zd, zc = ATTIC - 0.05, 30.75, 31.8
    cx, cy = TOWER
    h = DRUM
    foot, head = [(x0, y0), (x1, y0), (x1 - 0.1, y1), (x0, y1)], [(cx - h, cy - h), (cx + h, cy - h), (cx + h, cy + h), (cx - h, cy + h)]
    with k.use("lozenge"):
        s8.skirt(k, foot, z0, head, zd)
    rib = 0.3
    with k.use("zinc"):
        if k.lod < 2:
            for i in range(4):
                k.beam((*foot[i], z0), (*head[i], zd + 0.05), rib, 0.22)
            for s in (0.36, 0.64):                                                                                     # two ribs on each of the faces that the crossing sees
                for i in (0, 1):
                    p = lambda R, z: (R[i][0] + (R[i + 1][0] - R[i][0]) * s, R[i][1] + (R[i + 1][1] - R[i][1]) * s, z)
                    if not k.lod:
                        k.beam(p(foot, z0), p(head, zd + 0.05), rib * 0.8, 0.16)
        # drum: a band with a cornice
        box = lambda q, za, zb, **kw: k.prism([(cx - q, cy - q), (cx + q, cy - q), (cx + q, cy + q), (cx - q, cy + q)], za, zb, **kw)
        box(h + 0.05, zd - 0.1, zc - 0.25, top=False)
        if k.lod < 2:
            box(h + 0.14, zd - 0.1, zd + 0.12, bottom=True); box(h + 0.28, zc - 0.28, zc, bottom=True)
        # dome over four sides
        s8.mansard(k, (cx - h - 0.1, cy - h - 0.1, cx + h + 0.1, cy + h + 0.1), (cx - 0.42, cy - 0.42, cx + 0.42, cy + 0.42), zc, 33.75, rows=5, bulge=1.0, top=True)
        k.lathe([(0.62, 33.65), (0.62, 33.95), (0.42, 34.15), (0.24, 34.7), (0.19, 35.2), (0.4, 35.55), (0.4, 35.72), (0.16, 35.85), (0.2, 36.05), (0.3, 36.3), (0.2, 36.55), (0, 36.65)] if k.lod < 2 else [(0.5, 33.7), (0.2, 35.0), (0, 36.6)], 8 if not k.lod else 4, cx, cy, crease=45)
        if not k.lod:
            for sx, sy in ((1, -1), (1, 1), (-1, -1), (-1, 1)):
                with k.at(cx + sx * (h + 0.12), cy + sy * (h + 0.12), zc):
                    k.lathe([(0.16, 0), (0.1, 0.2), (0.16, 0.34), (0.14, 0.46), (0, 0.56)], 5, crease=50)
                with k.at(cx + sx * 0.5, cy + sy * 0.5, 33.8):
                    k.lathe([(0.11, 0), (0.08, 0.3), (0.13, 0.42), (0, 0.55)], 5, crease=50)
            for yaw in (0, 90, 180, 270):                                                                              # round dormers that break the cornice of the drum
                with k.at(cx, cy, 0, yaw=yaw), k.at(0, -h - 0.1, 0):
                    ring = v.rounded(0, zc + 0.1, 1.15, 1.15, 10).difference(v.rounded(0, zc + 0.1, 0.72, 0.72, 10))
                    s8.relief(k, ring, 0.3, 0.05)
                    with k.use("iron"):
                        v.plane(k, v.rounded(0, zc + 0.1, 0.76, 0.76, 10), -0.06)
                    s8.relief(k, v.rounded(0, zc + 0.82, 0.3, 0.42, 6), 0.3, 0.1)
    # railing at the foot, along both streets
    with k.use("zinc"):
        if k.lod < 2:
            s8.balusters(k, [(17.7 - W2, 0.12), (W2 - 0.12, 0.12), (W2 - 0.3, 9.4)], 0.62, ATTIC - 0.02, step=0.3, post=3.3, w=0.26, r=0.09, n=5)
    for (x, y, yaw) in ((W2 - 0.1, 2.9, 90), (W2 - 0.25, 8.9, 90)):
        with k.at(x, y, 0, yaw=yaw):
            cartouche(k, 0, EAVE - 0.1, 1.25, 1.95, 0.34)
    if not k.lod:
        with k.use("zinc"):
            point(k, W2 - 0.15, 0.15, ATTIC + 0.5, 2.0)
    gallery(k, foot, head, z0, zd)
    eye(k, foot, head, z0, zd)


def gallery(k, foot, head, z0, zd):
    """Stone railing on a ledge over the bay, near the top of the slope to Kossuth Lajos utca."""
    if k.lod == 2:
        return
    z, x0, x1, y0, y1 = 29.75, 6.55, 9.0, 1.15, 3.2
    with k.use("lozenge"):
        s8.skirt(k, [(5.9, 0.45), (9.5, 0.45), (9.5, 3.4), (5.9, 3.4)], z0, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z)
    with k.use("zinc"):
        k.prism([(x0 - 0.2, y0 - 0.2), (x1 + 0.2, y0 - 0.2), (x1 + 0.2, y1), (x0 - 0.2, y1)], z, z + 0.16, bottom=True)
        if not k.lod:
            s8.balusters(k, [(x0 - 0.05, y1), (x0 - 0.05, y0 - 0.05), (x1 + 0.05, y0 - 0.05), (x1 + 0.05, y1)], 0.6, z + 0.16, step=0.28, post=2.5, w=0.2, r=0.075, n=5)


def eye(k, foot, head, z0, zd):
    """Oval window in the slope to Károly körút: an upright dormer with a hood, volutes at its foot, a vase on top."""
    with k.at(11.35, 4.8, 0, yaw=90):
        zc, w, h = 28.0, 1.25, 1.75
        with k.use("glass"):
            v.plane(k, v.rounded(0, zc, w, h, 12 if not k.lod else 6), -0.02, (-w / 2, zc - h / 2), k.rng.random())
        if k.lod == 2:
            return
        with k.use("zinc"):
            ring = v.rounded(0, zc, w + 0.75, h + 0.75, 12).union(s8.box_poly(-1.15, 26.6, 1.15, 27.25)).difference(v.rounded(0, zc, w, h, 12))
            s8.relief(k, ring, 0.32)
            k.face([(-0.9, 0, 26.4), (-0.9, 1.9, 29.0), (-0.9, 0, 29.0)]); k.face([(0.9, 0, 26.4), (0.9, 0, 29.0), (0.9, 1.9, 29.0)])
            k.face([(-0.95, -0.3, 29.0), (0.95, -0.3, 29.0), (0.95, 2.0, 29.2), (-0.95, 2.0, 29.2)])
            if not k.lod:
                r = np.linspace(0.15, math.pi - 0.15, 8)
                s8.relief(k, Polygon([*[(1.25 * math.cos(t), zc + 0.35 + 1.05 * math.sin(t)) for t in r], *[(1.0 * math.cos(t), zc + 0.35 + 0.82 * math.sin(t)) for t in r[::-1]]]).buffer(0), 0.55)
                for s in (-1, 1):
                    s8.strip(k, 0.5, s * 1.25, zc + 0.38, 0.2, 0.55)
                    s8.relief(k, v.rounded(s * 1.15, 26.85, 0.55, 0.55, 7), 0.42)
                    s8.relief(k, v.rounded(s * 0.95, zc - 0.25, 0.3, 0.6, 6), 0.4)
                with k.at(0, -0.3, zc + 1.38):
                    k.lathe([(0.2, 0), (0.1, 0.12), (0.19, 0.3), (0.12, 0.46), (0, 0.56)], 5, crease=50)


def inside(k):
    """What one sees behind the pillars: floor, ceiling, walls of shop windows set back around the corner."""
    if k.lod == 2:
        return
    d = 4.2
    ring = [(-W2, 0.02), (W2 - 0.02, 0.02), (SIDE[0] - 0.02, SIDE[1]), (SIDE[0] - d, SIDE[1]), (W2 - d - 0.1, d), (-W2, d)]
    with k.use("floor"):
        k.flat(ring, 0.03)
    with k.use("ceiling"):
        k.flat(ring, LINTEL - 0.01, up=False)
    for p, q in (((-W2, d), (W2 - d - 0.1, d)), ((W2 - d - 0.1, d), (SIDE[0] - d, SIDE[1]))):
        with k.along(p, q) as L:
            n = max(1, round(L / 3.2))
            with k.use("slab"):
                v.plane(k, s8.box_poly(0, v.FOOT, L, LINTEL), 0.05)
            with k.use("shop"):
                for x in v.spread(0, L, n):
                    v.plane(k, s8.box_poly(x - 1.35, 0.25, x + 1.35, 3.3), 0.0, (x - 1.35, 0.25), k.rng.random())
            for x in v.spread(0, L, n):
                k.lamp(x, -1.9, 3.9, 5)
    with k.use("slab"):                                                                                                # ends of the passage
        k.face([(-W2, d, v.FOOT), (-W2, 0, v.FOOT), (-W2, 0, LINTEL), (-W2, d, LINTEL)][::-1]); k.face([(SIDE[0], SIDE[1], v.FOOT), (SIDE[0] - d, SIDE[1], v.FOOT), (SIDE[0] - d, SIDE[1], LINTEL), (SIDE[0], SIDE[1], LINTEL)][::-1])


def build(k):
    materials(k)
    with k.along((-W2, 0), (W2, 0)):
        front_a(k)
    with k.along((W2, 0), SIDE):
        front_b(k)
    slabs(k)
    inside(k)
    roof(k)
    pavilion(k)


if __name__ == "__main__":
    v.main("karoly_korut_2", build, sys.argv, e=E, n=N, front=FRONT, ground=None, replaces=[ID], info={"name": "Károly körút 2", "year": 1900})
