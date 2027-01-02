"""Reformed church at Kálvin tér 7/a (1816-1830, József Hofrichter; porch and upper part of the front by József Hild, 1838; spire 1859): white block of ashlar with a console cornice, porch with four
Corinthian columns, square tower with four clocks, green helmet with a flat bulb and a tall spire.

Sources: outline from the map (w129917687): 20.4 by 42.5 m. Heights and widths from five photographs solved together, most points within 5 pixels of 1280 (about 0.1 m): Balon Greyjoy, 9 October 2021 (04,
CC0), Globetrotter19, 20 September 2026 (05), Acediscovery, 13 September 2012 (07, the tower from the front), Dguendel, 27 October 2024 (01, from the far side of the square) and Funke, 16 April 2011 (08, the
western side): plinth 0.7, columns 0.25 to 6.95, tip of the porch 9.7, main cornice 17.3, attic 19.7, cornice of the tower 24.1, upper cornice 36.5, bulb 39.5 to 43.1, tip 52.4, star 54.5, ridge 25.7 m.
Guessed: the eastern side and the back of the nave (drawn like the western side, without its door), everything under the porch that the columns hide.

Frame: origin in the middle of the front, which lies in y = 0 and looks to -y (north, towards the square); x = +10.2 is the western side.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from landmarks import shared_14 as s14  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

ID = "w129917687"
E, N, FRONT = 1583.92, -1019.2, 0.6
W, D, NW, LONG = 10.2, 8.7, 9.95, 42.5                              # half width and depth of the front block; half width and end of the nave
P0, FR, C1, ATT = 0.68, 15.55, 17.33, 19.67                         # plinth, foot of the frieze, main cornice, top of the attic
T, TY, FOOT_T, M0, M1, U0, U1 = 3.6, 3.8, 19.7, 23.1, 24.09, 35.7, 36.5   # tower: half width, middle, smooth foot, middle cornice, upper cornice
CLOCK = 32.6
EAVE, RIDGE, OUT, R0, R1 = 17.75, 25.7, 10.95, 16.0, 35.5           # roof of the nave; the ridge runs from R0 to R1
PX, PY, STEP = 5.36, -3.15, 0.25                                    # porch: outer half width and front of the beam; top of the steps
GREEN = "#6f9a86"


def materials(k):
    k.material("blocks", "#e0dcd0", rough=v.PAINT, pattern="ashlar", size=(1.6, 0.593), line=0.026, color2="#a39d8f", vary=0.04)
    k.material("smooth", "#e0dcd0", rough=v.PAINT, vary=0.05)
    k.material("trim", "#dbd4c4", rough=v.PAINT, vary=0.05)
    k.material("shade", "#aaa292", rough=v.PAINT, vary=0.06)
    k.material("teeth", "#dbd4c4", rough=v.PAINT, pattern="carved", motif="teeth", size=(1.2, 1.0), color2="#857d6e", vary=0.04)
    k.material("leafage", "#d3cbb9", rough=v.PAINT, pattern="carved", motif="leaves", size=(0.55, 1.0), color2="#8d8474", vary=0.05)
    k.material("zinc", "#b4b5b0", rough=0.5, metal=0.25, vary=0.08)
    k.material("plinth", "#9f968b", pattern="ashlar", size=(1.6, 0.7), line=0.02, color2="#7c746a", vary=0.14)
    k.material("column", "#c6c1b7", vary=0.1)
    k.material("frame", "#8c7d69", vary=0.14)
    k.material("glass", "#414a50", rough=0.14, kind="window", pattern="panes", size=(0.42, 0.5), color2="#2a2622", line=0.05, lit=0.35)
    k.material("fan", "#3a4650", rough=0.12, kind="window", lit=0.5)
    k.material("lead", "#2b2724", rough=0.6, vary=0.06)
    k.material("louvre", "#57372f", pattern="planks", size=(5.0, 0.13), line=0.04, color2="#291714", vary=0.08)
    k.material("sash", "#64423a", rough=0.6, vary=0.08)
    k.material("door", "#6a432b", rough=0.5, vary=0.1)
    k.material("panels", "#57351f", rough=0.5, pattern="paving", size=(0.5, 0.62), line=0.07, color2="#3a2314", vary=0.1)
    k.material("green", GREEN, rough=0.6, metal=0.15, pattern="ashlar", size=(0.62, 0.42), line=0.03, color2="#45675a", vary=0.16)
    k.material("tiles", "#8b4a39", pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#653528", color3="#9f5b47", vary=0.22)
    k.material("sheet", "#6d6a64", rough=0.6, metal=0.25, vary=0.14)
    k.material("dial", "#aab4b8", rough=0.4, vary=0.05)
    k.material("face", "#39434b", rough=0.35, vary=0.05)
    k.material("iron", "#26282a", rough=0.55, metal=0.4, vary=0.08)
    k.material("bars", "#26282a", rough=0.55, metal=0.4, pattern="lattice", size=(0.15, 0.9), line=0.028)
    k.material("crest", GREEN, rough=0.6, pattern="lattice", size=(0.2, 2.0), line=0.1)


def mirrored(x0, x1):
    """The same stretch left and right of the middle."""
    return ((x0, x1), (-x1, -x0))


def ring(poly, w):
    """Frame of the width w around a shape."""
    return poly.buffer(w, join_style="mitre").difference(poly)


def frieze(k, x0, x1, n, ends=True):
    """High frieze with n consoles and square panels between them; frame of a wall."""
    with k.use("trim"):
        s8.block(k, x0, x1, FR, FR + 0.16, 0.1); s8.block(k, x0, x1, FR + 0.16, 16.75, 0.05)
    if k.lod:
        return
    step = (x1 - x0 - 0.94) / (n - 1)
    xs = [x0 + 0.47 + step * i for i in range(n)]
    with k.use("trim"):
        for x in xs:                                                # upper arm and the curved foot of a console
            for d, h, z in ((0.95, 0.5, 16.25), (0.36, 0.66, 15.72)):
                s8.smooth(k, [[q, -o - 0.04, z + u] for o, u in ((0, 0), (d, h * 0.42), (d, h), (0, h)) for q in (x - 0.2, x + 0.2)],
                          [[2, 3, 5], [2, 5, 4], [0, 1, 3], [0, 3, 2], [0, 2, 4], [0, 4, 6], [1, 7, 5], [1, 5, 3]])
        for x in xs:                                                # upright strips that carry the consoles
            s8.block(k, x - 0.2, x + 0.2, FR + 0.16, 15.75, 0.09)
    for a, b in zip(xs[:-1], xs[1:]):                               # sunk panels, one in the other
        c, hw = (a + b) / 2, (b - a) / 2 - 0.27
        p = s8.box_poly(c - hw, 15.84, c + hw, 16.66)
        with k.use("trim"):
            s8.relief(k, p.difference(p.buffer(-0.1, join_style="mitre")), 0.11)
        with k.use("shade"):
            v.plane(k, p.buffer(-0.1, join_style="mitre").difference(p.buffer(-0.16, join_style="mitre")), -0.055)
            q = p.buffer(-0.24, join_style="mitre")
            v.plane(k, q.difference(q.buffer(-0.05, join_style="mitre")), -0.055)


def front(k):
    """Front of the block with the half-round window."""
    win = v.arch(0, 11.46, 4.48, 2.24, "fan" if not k.lod else "glass", 11 if not k.lod else 7)
    door = (s8.box_poly(-1.0, STEP, 1.0, 4.35), "door")
    with k.use("blocks"):
        v.wall(k, 2 * W, (16.8 if k.lod < 2 else C1) - v.FOOT, [win, door], 0.35, -W, v.FOOT, reveal="smooth")
    if k.lod == 2:
        with k.use("shade"):
            v.plane(k, s8.box_poly(-W, 16.3, W, C1), -0.03)
        return
    frieze(k, -W, W, 15)
    with k.use("plinth"):
        for a, b in mirrored(PX, W + 0.1):
            s8.block(k, a, b, v.FOOT, P0, 0.12)
    with k.use("smooth"):                                           # smooth square around the window, smooth wall under the porch
        v.plane(k, s8.box_poly(-3.05, 11.25, 3.05, 14.5).difference(win[0]), -0.03)
        v.plane(k, s8.box_poly(-PX - 0.3, STEP, PX + 0.3, 7.1).difference(door[0]), -0.04)
        if not k.lod:
            for a, b in mirrored(2.1, 3.3):
                s8.block(k, a, b, 0.5, 6.7, 0.14)
    if not k.lod:
        with k.at(0, 0.3, 0), k.use("lead"):                        # bars of the half-round window: rays and two arcs
            for i in range(11):
                a = math.pi * (i + 1) / 12
                c, s = math.cos(a), math.sin(a)
                r0 = 0.62 if i % 2 else 1.02
                v.plane(k, [(r0 * c + 0.03 * s, 11.46 + r0 * s - 0.03 * c), (2.2 * c + 0.03 * s, 11.46 + 2.2 * s - 0.03 * c), (2.2 * c - 0.03 * s, 11.46 + 2.2 * s + 0.03 * c), (r0 * c - 0.03 * s, 11.46 + r0 * s + 0.03 * c)])
            half = lambda r: v.arch(0, 11.46, 2 * r, r, None, 11)[0]
            for r in (0.62, 1.04, 1.62, 2.22):
                v.plane(k, half(r).difference(half(r - 0.07)), -0.01)
            v.plane(k, s8.box_poly(-2.22, 11.46, 2.22, 11.56), -0.01)
        with k.at(0, 0.33, 0), k.use("panels"):                     # door with two wings of panels under a field of its own
            for a, b in mirrored(0.06, 0.92):
                v.plane(k, s8.box_poly(a, STEP + 0.12, b, 3.2), -0.02, (a, STEP + 0.12)); v.plane(k, s8.box_poly(a, 3.36, b, 4.26), -0.02, (a, 3.36))
        for s in (-1, 1):
            v.pipe(k, s * 5.72, 0.0, 8.0)
    with k.use("trim"):
        if not k.lod:
            big = v.arch(0, 11.46, 5.7, 2.85, None, 11)[0]
            s8.relief(k, big.difference(v.arch(0, 11.46, 5.0, 2.5, None, 11)[0]), 0.13)
            s8.relief(k, v.arch(0, 11.46, 5.0, 2.5, None, 11)[0].difference(win[0]), 0.06)
            q = s8.box_poly(-3.05, 11.25, 3.05, 14.5)
            s8.relief(k, q.difference(q.buffer(-0.08, join_style="mitre")), 0.05)
            for s in (-1, 1):
                w = v.rounded(s * 2.4, 13.75, 0.76, 0.76, 12)
                s8.relief(k, w.difference(w.buffer(-0.13)), 0.13)
            s8.block(k, -3.1, 3.1, 11.12, 11.28, 0.16)
        for a, b in mirrored(4.65, 5.55):                           # pilasters behind the outer columns
            s8.block(k, a, b, STEP, 6.1, 0.2)
            if not k.lod:
                s8.block(k, a - 0.05, b + 0.05, STEP, 0.65, 0.28)
                with k.at((a + b) / 2, 0, 6.1):
                    s8.capital(k, 0.25, 0.85, 0.45)
    if not k.lod:
        with k.use("frame"):
            s8.relief(k, ring(door[0], 0.35).intersection(s8.box_poly(-2, STEP, 2, 9)), 0.16)
            s8.block(k, -1.35, 1.35, 4.7, 5.05, 0.12); s8.block(k, -1.72, 1.72, 5.05, 5.36, 0.5)
            for s in (-1, 1):
                s8.block(k, s * 1.52 - 0.14, s * 1.52 + 0.14, 4.1, 5.05, 0.34)
        with k.use("trim"):
            q = s8.box_poly(-0.46, 5.6, 0.46, 6.66)                 # tablet with a chalice
            s8.relief(k, q.difference(q.buffer(-0.09, join_style="mitre")), 0.11); v.plane(k, q, -0.05)
            s8.relief(k, [(-0.14, 5.82), (0.14, 5.82), (0.04, 5.92), (0.04, 6.08), (0.17, 6.2), (0.17, 6.36), (-0.17, 6.36), (-0.17, 6.2), (-0.04, 6.08), (-0.04, 5.92)], 0.1)


def block_side(k, s):
    """Side of the front block: half-round window, high window in a niche, panel with two small consoles. Frame of the wall: x from 0 to D."""
    x = D - 4.35 if s < 0 else 4.35
    half = v.arch(x, 11.05, 3.1, 1.55, "blind", 9)
    niche = (s8.box_poly(x - 1.65, 5.85, x + 1.65, 10.05), "blind")
    low = (s8.box_poly(x - 1.6, 1.9, x + 1.6, 5.0), "blind")
    with k.use("blocks"):
        v.wall(k, D, (16.8 if k.lod < 2 else C1) - v.FOOT, [half, niche, low], 0.28, 0, v.FOOT)
    y = 0.28 if not k.lod else 0.0
    with k.use("glass"):
        v.plane(k, v.arch(x, 11.35, 1.8, 0.9, None, 7 if not k.lod else 5)[0], y - 0.02, (0, 0), 0.3); v.plane(k, s8.box_poly(x - 0.62, 6.15, x + 0.62, 8.95), y - 0.02, (0, 0), 0.6)
    if k.lod == 2:
        return
    frieze(k, 0, D, 6)
    with k.use("plinth"):
        s8.block(k, 0, D, v.FOOT, P0, 0.12)
    if not k.lod:
        with k.use("smooth"), k.at(0, y, 0):
            q = s8.box_poly(x - 0.62, 6.15, x + 0.62, 8.95)
            s8.relief(k, ring(q, 0.36), 0.12); s8.relief(k, v.arch(x, 11.05, 3.1, 1.55, None, 9)[0].buffer(-0.02).difference(v.arch(x, 11.35, 1.8, 0.9, None, 7)[0]), 0.06)
        with k.use("trim"):
            s8.block(k, x - 1.8, x + 1.8, 5.68, 5.85, 0.16); s8.block(k, x - 1.7, x + 1.7, 5.0, 5.14, 0.14)
            for q in (-1, 1):
                s8.block(k, x + q * 1.1 - 0.17, x + q * 1.1 + 0.17, 3.5, 4.9, 0.1, 0.28)


def attic(k):
    """Main cornice of the block and the stone railing with balusters on it."""
    p = [(-W, D), (-W, 0), (W, 0), (W, D)]
    z = 17.36
    if k.lod < 2:
        with k.use("trim"):
            k.cornice(p, 1.35, 0.62, C1 - 0.62)
        with k.use("sheet"):
            k.flat([(-W - 1.35, -1.35), (W + 1.35, -1.35), (W + 1.35, D), (-W - 1.35, D)], C1 - 0.01)
        with k.along((W + 1.35, D), (-W - 1.35, D)) as L, k.use("trim"):   # back of the block above the nave
            v.plane(k, [(0, C1 - 0.12), (1.35, C1 - 0.62), (L - 1.35, C1 - 0.62), (L, C1 - 0.12), (L, C1), (0, C1)]); v.plane(k, s8.box_poly(1.35, 15.0, L - 1.35, C1 - 0.55))
        with k.use("smooth"):
            for s in (-1, 1):
                k.box(1.65, 1.65, ATT - 0.18 - z, s * 9.4, 1.13, z); k.box(1.5, 0.85, ATT - 0.18 - z, s * 4.4, 0.75, z)
                k.box(0.85, 1.6, ATT - 0.18 - z, s * 9.75, 7.8, z)
                k.box(3.6, 0.5, 1.0, s * 6.9, 0.75, z); k.box(0.5, 5.2, 1.0, s * 9.75, 4.5, z)
        with k.use("trim"):
            for s in (-1, 1):
                k.box(1.85, 1.85, 0.18, s * 9.4, 1.13, ATT - 0.18, bottom=True); k.box(1.65, 1.0, 0.18, s * 4.4, 0.75, ATT - 0.18, bottom=True); k.box(1.0, 1.75, 0.18, s * 9.75, 7.8, ATT - 0.18, bottom=True)
                k.box(3.6, 0.52, 0.26, s * 6.9, 0.75, ATT - 0.36, bottom=True); k.box(0.52, 5.2, 0.26, s * 9.75, 4.5, ATT - 0.36, bottom=True)
                if not k.lod:
                    for x, y in [(s * (5.35 + 0.39 * i), 0.75) for i in range(9)] + [(s * 9.75, 2.2 + 0.44 * i) for i in range(11)]:
                        k.lathe([(0.1, 0), (0.17, 0.3), (0.07, 0.72), (0.12, 0.96)], 5, x, y, z + 0.99, crease=80)
    else:
        with k.use("smooth"):
            k.box(2 * W, D, 1.55, 0, D / 2, C1)


def porch(k):
    """Porch: steps, four columns, beam, gable, roof, iron fence."""
    with k.use("plinth"):
        k.box(11.9, 3.75, STEP - v.FOOT, 0, -1.875, v.FOOT)
        if k.lod < 2:
            k.box(12.6, 4.1, 0.125 - v.FOOT, 0, -2.05, v.FOOT)
    y = PY + 0.38
    with k.use("column"):
        for x in (-5.0, -1.87, 1.87, 5.0):
            if k.lod == 2:                                          # four flat sides: a round one is too small for this level
                q = [(x - 0.4, y - 0.4), (x + 0.4, y - 0.4), (x + 0.4, y + 0.4), (x - 0.4, y + 0.4)]
                for a, b in zip(q, q[1:] + q[:1]):
                    k.face([(*a, STEP), (*b, STEP), (*b, 6.95), (*a, 6.95)])
                continue
            v.column(k, 6.95 - STEP - (0.36 if not k.lod else 0), 0.43, x, y, STEP + (0.36 if not k.lod else 0), 0.88, 14 if not k.lod else 7, 0.8, True)
            if not k.lod:
                k.box(1.12, 1.12, 0.13, x, y, STEP); k.lathe([(0.56, 0.13), (0.58, 0.2), (0.48, 0.27), (0.5, 0.32), (0.43, 0.38)], 14, x, y, STEP, crease=70)
    path = [(-PX, 0), (-PX, PY), (PX, PY), (PX, 0)]
    with k.use("smooth"):
        for a, b, d, x, yy in ((2 * PX, 0.76, 1.1, 0, PY + 0.38), (0.76, -PY - 0.7, 1.1, -PX + 0.38, (PY + 0.76) / 2), (0.76, -PY - 0.7, 1.1, PX - 0.38, (PY + 0.76) / 2)):
            k.box(a, b, d, x, yy, 6.95, bottom=True)
        k.face([(-PX, PY, 7.4), (-PX, 0, 7.4), (PX, 0, 7.4), (PX, PY, 7.4)])      # ceiling
        if k.lod < 2:
            v.field(k, [(-PX - 0.4, 8.35), (PX + 0.4, 8.35), (0, 9.6)], PY, 0.2)
        else:
            v.plane(k, [(-PX - 0.52, 8.0), (PX + 0.52, 8.0), (PX + 0.52, 8.58), (0, 9.72), (-PX - 0.52, 8.58)], PY)
    lx, ly = PX + 0.52, PY - (0.5 if k.lod < 2 else 0.0)
    with k.use("trim"):
        if k.lod < 2:
            if not k.lod:
                v.course(k, path, 7.3, 0.07, 0.04); v.course(k, path, 7.62, 0.1, 0.08)
            k.cornice(path, 0.5, 0.42, 7.98)
            v.carved(k, path, 7.82, 0.16, "teeth", 0.1, body="trim")
            with k.at(0, PY, 0):
                s8.relief(k, Polygon([(-lx, 8.4), (-lx, 8.58), (0, 9.72), (lx, 8.58), (lx, 8.4), (lx - 0.75, 8.4), (0, 9.36), (-lx + 0.75, 8.4)]), 0.5)
        else:
            v.plane(k, s8.box_poly(-lx, 8.0, lx, 8.4), PY - 0.05)
    with k.use("sheet"):
        for s in (-1, 1):
            a = [(s * lx, ly, 8.58), (s * lx, 0, 8.58), (0, 0, 9.72), (0, ly, 9.72)]
            k.face(a if s > 0 else a[::-1])
            z = 8.4 if k.lod < 2 else 8.0
            b = [(s * lx, ly, z), (s * lx, 0, z), (s * lx, 0, 8.58), (s * lx, ly, 8.58)]
            k.face(b if s > 0 else b[::-1])
    if not k.lod:                                                   # fence between the columns
        xs = [(-PX + 0.35, 0), (-5.0, y), (-1.87, y), (1.87, y), (5.0, y), (PX - 0.35, 0)]
        v.bars(k, xs, 1.95, STEP + 0.03, 0.16, posts=(0.5,))


def nave_side(k, s):
    """Long wall of the nave from y = D: low arches with an oval window, a great half-round window, on the western side a door under a hood."""
    L = LONG - D
    at = lambda y: (y - D) if s > 0 else L - (y - D)
    low = [v.arch(at(y), 3.4, 3.9, 4.95, "blind", 9) for y in (12.3, 33.0)]
    great = v.seg(at(21.4), 10.9, 8.2, 3.9, 3.0, "glass", 9)
    with k.use("smooth"):
        v.wall(k, L, (17.0 if k.lod < 2 else EAVE + 0.02) - v.FOOT, [*low, great], 0.3, 0, v.FOOT)
    y = 0.3 if not k.lod else 0.0
    with k.use("glass"):
        for q in (12.3, 33.0):
            v.plane(k, v.oval(at(q), 6.1, 1.75, 2.9, None, 12 if not k.lod else 6)[0], y - 0.03, (0, 0), 0.4)
    if k.lod == 2:
        return
    with k.use("trim"):
        k.cornice([(0, 0), (L, 0)] if s > 0 else [(0, 0), (L, 0)], 0.72, 0.8, EAVE - 0.82)
        s8.block(k, 0, L, 15.7, 15.95, 0.1)
        if not k.lod:
            for o in (low[0][0], low[1][0], great[0]):
                s8.relief(k, ring(o, 0.24), 0.08)
            for q in (12.3, 33.0):
                with k.at(0, y, 0):
                    o = v.oval(at(q), 6.1, 1.75, 2.9, None, 12)[0]
                    s8.relief(k, ring(o, 0.22).simplify(0.03), 0.1)
            s8.block(k, at(21.4) - 4.5, at(21.4) + 4.5, 10.6, 10.88, 0.22)
    with k.use("plinth"):
        s8.block(k, 0, L, v.FOOT, P0, 0.1)
    if s > 0:                                                       # door in the west
        with k.use("trim"):
            s8.block(k, at(21.4) - 3.4, at(21.4) + 3.4, 6.15, 6.5, 0.6)
        with k.use("smooth"):
            s8.relief(k, [(at(21.4) - 2.1, v.FOOT), (at(21.4) + 2.1, v.FOOT), (at(21.4) + 2.1, 4.5), (at(21.4), 5.4), (at(21.4) - 2.1, 4.5)], 0.9)
        with k.use("door"):
            v.plane(k, s8.box_poly(at(21.4) - 0.9, 0.05, at(21.4) + 0.9, 3.0), -0.95)


def body(k):
    """Walls and roof behind the front."""
    with k.along((W, 0), (W, D)):
        block_side(k, 1)
    with k.along((-W, D), (-W, 0)):
        block_side(k, -1)
    with k.along((NW, D), (NW, LONG)):
        nave_side(k, 1)
    with k.along((-NW, LONG), (-NW, D)):
        nave_side(k, -1)
    with k.along((NW, LONG), (-NW, LONG)) as L:
        with k.use("smooth"):
            v.plane(k, s8.box_poly(0, v.FOOT, L, EAVE + 0.02))
        with k.use("trim"):
            k.cornice([(0, 0), (L, 0)], 0.72, 0.8, EAVE - 0.82) if k.lod < 2 else None
    with k.use("blocks"):                                           # step between the block and the nave
        for s in (-1, 1):
            a = [(s * W, D, v.FOOT), (s * NW, D, v.FOOT), (s * NW, D, 17.0), (s * W, D, 17.0)]
            k.face(a if s > 0 else a[::-1])
    o, y1 = (OUT, LONG + 0.95) if k.lod < 2 else (NW + 0.03, LONG)
    y0 = 1.0 if k.lod < 2 else 2.0
    e = EAVE
    with k.use("tiles"):
        k.face([(o, y0, e), (o, y1, e), (0, R1, RIDGE), (0, R0, RIDGE)]); k.face([(-o, y1, e), (-o, y0, e), (0, R0, RIDGE), (0, R1, RIDGE)])
        k.face([(-o, y0, e), (o, y0, e), (0, R0, RIDGE)]); k.face([(o, y1, e), (-o, y1, e), (0, R1, RIDGE)])
    if k.lod < 2:
        with k.use("sheet"):                                        # gutter and underside of the overhang
            for a, b in (((NW, D), (NW, LONG)), ((NW, LONG), (-NW, LONG)), ((-NW, LONG), (-NW, D))):
                with k.along(a, b) as L:
                    k.face([(-1, -1, e - 0.12), (-1, 0.05, e - 0.12), (L + 1, 0.05, e - 0.12), (L + 1, -1, e - 0.12)]); k.face([(-1, -1, e - 0.12), (L + 1, -1, e - 0.12), (L + 1, -1, e), (-1, -1, e)])


def tower(k):
    """Square tower with four clocks; helmet of copper."""
    square = [(-T, -T), (T, -T), (T, T), (-T, T)]
    with k.at(0, TY, 0):
        for i in range(4):
            near = i != 2
            with k.at(0, 0, 0, yaw=90 * i), k.at(0, -T, 0):
                low = [(s8.box_poly(-1.0, 20.35, 1.0, 22.45), "louvre")] if i == 0 else []
                bell = (s8.box_poly(-1.0, 25.4, 1.0, 29.55), "louvre")
                with k.use("blocks"):
                    v.wall(k, 2 * T, 23.7 - 17.2, low, 0.25, -T, 17.2)
                with k.use("smooth"):
                    v.wall(k, 2 * T, (U1 - 0.2 if k.lod < 2 else U1) - 23.7, [bell], 0.35, -T, 23.7)
                    if k.lod == 2:
                        with k.use("face"):
                            v.plane(k, v.rounded(0, CLOCK, 2.5, 2.5, 6), -0.05)
                        continue
                    s8.block(k, -T, T, 17.2, FOOT_T, 0.05) if near else None
                if not near and k.lod:
                    continue
                with k.use("trim"):
                    s8.block(k, -T - 0.02, T + 0.02, M0, M0 + 0.22, 0.12); s8.block(k, -2.35, 2.35, 23.62, M1 + 0.02, 1.0 if i == 0 else 0.8)
                    s8.block(k, -2.1, 2.1, 30.0, 30.68, 0.32); s8.block(k, -2.22, 2.22, 30.68, 30.96, 0.5)
                    for a, b in mirrored(2.5, T + 0.12):
                        s8.block(k, a, b, 32.1, 32.72, 0.12)
                        if not k.lod:
                            s8.block(k, a, b + 0.1, 32.72, 32.94, 0.24)
                    half = lambda r: v.arch(0, CLOCK, 2 * r, r, None, 11 if not k.lod else 7)[0]
                    s8.relief(k, half(2.52).difference(half(2.15)), 0.17)
                    if not k.lod:
                        s8.relief(k, half(2.15).difference(half(1.88)), 0.07)
                        o = v.rounded(0, CLOCK, 2.95, 2.95, 20)
                        s8.relief(k, o.difference(v.rounded(0, CLOCK, 2.5, 2.5, 20)), 0.13)
                        for s in (-1, 1):                           # Ionic columns beside the window
                            x = s * 1.5
                            k.lathe([(0.3, 25.42), (0.3, 25.56), (0.25, 25.66), (0.21, 29.55)], 9, x, -0.14, 0, crease=60)
                            s8.block(k, x - 0.42, x + 0.42, 29.72, 30.0, 0.44); s8.block(k, x - 0.36, x + 0.36, 29.52, 29.74, 0.4)
                            for q in (-1, 1):
                                s8.relief(k, v.rounded(x + q * 0.3, 29.62, 0.26, 0.28, 7), 0.46)
                        if i == 0:                                  # consoles of the balcony, frame of the lower window
                            for s in (-1, 1):
                                s8.block(k, s * 1.82 - 0.18, s * 1.82 + 0.18, 22.6, 23.62, 0.7); s8.block(k, s * 1.82 - 0.15, s * 1.82 + 0.15, 21.6, 22.6, 0.3)
                            s8.relief(k, ring(low[0][0], 0.3), 0.08)
                with k.use("smooth"):                               # parapet under the bell window
                    for s in (-1, 1):
                        s8.block(k, s * 1.65 - 0.42, s * 1.65 + 0.42, M1, 25.2, 0.62)
                    s8.block(k, -2.12, 2.12, 25.2, 25.42, 0.7)
                    if not k.lod:
                        s8.block(k, -1.25, 1.25, M1, 24.4, 0.62)
                        for x in (-0.95, -0.47, 0, 0.47, 0.95):
                            k.lathe([(0.1, 24.4), (0.17, 24.65), (0.07, 24.98), (0.12, 25.2)], 5, x, -0.42, 0, crease=80)
                if not k.lod and near:                              # frames of the shutters
                    with k.at(0, 0.3, 0), k.use("sash"):
                        for o in ([low[0][0]] if i == 0 else []) + [bell[0]]:
                            x0, z0, x1, z1 = o.bounds
                            s8.relief(k, o.difference(o.buffer(-0.07, join_style="mitre")), 0.05)
                            s8.block(k, -0.06, 0.06, z0, z1, 0.06); s8.block(k, x0, x1, (z0 + z1) / 2 - 0.05, (z0 + z1) / 2 + 0.05, 0.06)
                s14.clock(k, 0, CLOCK, 1.28, -0.01, "face", "dial", 10.0)
        if k.lod < 2:
            with k.use("trim"):
                k.cornice(square, 0.72, 0.42, M1 - 0.42, True)
                k.cornice(square, 0.74, 0.62, U1 - 0.62, True)
                s8.dentils(k, square, 0.55, 0.26, 0.34, 0.2, U1 - 0.66, True)
            with k.use("sheet"):
                k.flat([(-T - 0.7, -T - 0.7), (T + 0.7, -T - 0.7), (T + 0.7, T + 0.7), (-T - 0.7, T + 0.7)], M1 - 0.01)
        with k.use("green"):
            low = [(4.3, 36.5, 0.1), (3.75, 36.8, 0.25), (3.35, 37.4, 0.45), (3.02, 37.95, 0.6), (2.84, 38.5, 0.68), (3.05, 38.6, 0.75), (3.05, 38.85, 0.75), (2.85, 38.95, 0.7), (2.85, 39.5, 0.7)]
            bulb = [(3.2, 39.75, 0.8), (3.65, 40.2, 0.95), (3.92, 40.85, 1.07), (3.95, 41.45, 1.1), (3.82, 42.05, 1.05), (3.5, 42.6, 0.95), (3.05, 42.95, 0.85), (2.52, 43.1, 0.7)]
            top = [(2.2, 43.12, 0.62), (1.75, 43.3, 0.5), (1.57, 43.84, 0.46), (1.23, 45.08, 0.4), (0.98, 46.8, 0.34), (0.78, 48.54, 0.28), (0.61, 50.28, 0.22), (0.47, 52.0, 0.17), (0.12, 52.4, 0.04)]
            if k.lod == 0:
                s14.square_turn(k, low + bulb + top, crease=28)
            elif k.lod == 1:
                s14.square_turn(k, [low[i] for i in (0, 2, 4, 7, 8)] + bulb[::2] + [bulb[-1], top[1], top[3], top[-2], top[-1]], crease=40)
            else:
                s14.square_turn(k, [(3.6, 36.5, 0.3), (2.85, 38.8, 0.7), (3.9, 41.1, 1.1), (2.4, 43.1, 0.7), (1.35, 44.6, 0.4), (0.3, 52.4, 0.1)], crease=60)
            if not k.lod:
                a = 2.62
                v.rail(k, [(-a, -a), (a, -a), (a, a), (-a, a), (-a, -a)], 0.36, 43.02, bars="crest", top=None)
            if k.lod < 2:
                k.sphere(0.24, 0, 0, 52.55, n=8 if not k.lod else 5)
                k.box(0.11, 0.11, 1.9, 0, 0, 52.6)
                with k.nocollide():                                 # star with many points
                    c, r = np.array([0, 0, 54.5]), 0.56
                    for a, b in ((0, 0), (45, 0), (90, 0), (135, 0), (0, 45), (90, 45), (180, 45), (270, 45), (0, 90)) if not k.lod else ((0, 0), (90, 0), (0, 90)):
                        a, b = math.radians(a), math.radians(b)
                        q = r * np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)])
                        k.beam(tuple(c - q), tuple(c + q), 0.09 if not k.lod else 0.2, up=(0.3, 0.2, 1) if b < 1 else (1, 0, 0))


def build(k):
    materials(k)
    s8.coarse(k, 0.35)
    front(k)
    attic(k)
    porch(k)
    body(k)
    tower(k)


if __name__ == "__main__":
    v.main("reformed_kalvin", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Kálvin téri református templom", "name_en": "Reformed church at Kálvin tér", "year": 1830, "architect": "József Hofrichter, József Hild"})
