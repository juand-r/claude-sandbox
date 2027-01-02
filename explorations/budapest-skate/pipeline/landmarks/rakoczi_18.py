"""Former bank house Rakoczi ut 18 at the corner of Kazinczy utca (Bela Lajta, 1912), opposite the Urania: a base of three storeys of glass with blue bands between pillars of pinkish stone, four storeys of brick with carved
terracotta plates between the windows, a pleated white parapet, a pink attic of patterned plates.

Origin: middle of the front to Rakoczi ut; -y looks to the street (south-south-east, 159.1 degrees); z = 0 is the terrain there.
Measured in two photographs whose cameras were fitted on their own: places along the front in the frontal one of 2023 (errors 1 to 6 pixels of 1581), heights in the oblique one of 2017. Both give 4.0 m from storey to storey,
and with this scale a course of bricks with its joint measures 7.4 to 7.5 cm, the usual size. The house is 32 m high; the map had only four storeys.
Guessed: the side to Kazinczy utca beyond the first 12 m, the whole back. Names of shops belong to the layer of signs.

    python landmarks/rakoczi_18.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from kit import rect
from kit.kit import preview
import shared_group8 as s8
import shared_known_quarter as q
import shared_known_quarter_detail as d
import shared_known_quarter_street as st

E, N, FRONT = 1810.57, -265.30, 159.10
W = 12.51                                      # half width of the front
LEDGE, BRICK, STOREY, HIGH = 10.0, 11.5, 4.0, 2.05                                         # stone band over the glass, foot of the windows of the first brick storey, distance of the storeys, height of the windows
TOP, PARAPET, ATTIC = 26.4, 27.6, 32.0
LONE, LAST = (-10.36, 0.97), (9.4, 2.05)       # single windows at both ends: middle, width
ROW = ((-7.2, 1.95), (-4.18, 1.1), (-1.2, 1.92), (1.77, 1.08), (4.76, 1.98))               # windows of the long band
CARVED = ((-5.48, 1.5), (-2.9, 1.48), (0.5, 1.47), (3.03, 1.47))                           # plates between them
PILLARS = ((-12.1, 0.82), (-9.0, 1.32), (-5.59, 1.36), (-2.85, 1.26), (0.55, 1.3), (3.15, 1.2), (6.72, 1.2), (11.95, 1.12))
SIDE = (12.51, 0.0), (11.76, 10.6), (10.27, 31.95)                                         # front to Kazinczy utca: corner, where the bay begins is 7.7 m from the corner
BOX = s8.box_poly
PAINT = "#dcdbd5"


def materials(k):
    k.material("brick", "#a67551", pattern="brick", size=(0.3, 0.075), color2="#91644a", color3="#7a4b3c", vary=0.14)               # between the sooty red of 2017 and the ochre of 2023
    k.material("stone", "#a78f84", pattern="ashlar", size=(1.9, 0.9), color2="#8f786e", color3="#ad9a8f", vary=0.1, line=0.006)
    k.material("carved", "#a07a6d", vary=0.07)
    k.material("grooves", "#5f413a", vary=0.07)                                  # ground of the carved plates, lines of the signs on the attic
    k.material("plates", "#9c6f67", pattern="ashlar", size=(1.45, 0.62), color2="#7d554e", vary=0.05, line=0.02)
    k.material("pale", "#b5b1a5", vary=0.1)
    d.glass(k, "glass", "#2c343b", PAINT, size=(0.5, 1.9), line=0.08, lit=0.45)
    d.glass(k, "hallglass", "#66736f", "#c9cbc8", size=(1.0, 1.7), line=0.08, lit=0.7)
    k.material("frame", PAINT, rough=0.5, vary=0.03)
    k.material("metal", "#c3c6c4", rough=0.4, metal=0.2, vary=0.03)
    k.material("blue", "#22387a", rough=0.2, vary=0.06)
    k.material("blind", "#6b574d", pattern="planks", size=(3.0, 0.05), color2="#55443c", vary=0.04, line=0.006)
    k.material("shop", "#24272a", rough=0.1, kind="window", lit=0.95, inside="hall", **d.NO_BARS)
    k.material("fascia", "#8f8b82", rough=0.5)
    k.material("hood", "#5a4039", rough=0.5, metal=0.2, vary=0.1)
    k.material("copper", "#7d9482", rough=0.5, metal=0.3, pattern="seams", size=(0.6, 2.0), vary=0.08)
    k.material("iron", "#26282a", rough=0.5, metal=0.3)
    k.material("dark", "#17181a", rough=0.9)
    k.material("flat_roof", "#8b8a85", vary=0.08)
    st.common(k, "#b0a594")


def four_lights(k, o, y, n):
    """White window of n narrow leaves; the post in the middle is broad."""
    posts = tuple((i + 1) / n for i in range(n - 1))
    d.casement(k, o, y, "frame", posts, (), w=0.07, bar=0.08, out=0.06, whole_head=False, sides=False)
    if n == 4 and k.lod == 0:
        x0, z0, x1, z1 = o[0].bounds
        with k.use("frame"), k.at(0, y):
            k.box(0.16, 0.1, z1 - z0, (x0 + x1) / 2, -0.05, z0)


def plate(k, x, z, w, h, kind):
    """Two columns of carved plates: arches, buttons and bars in a frame."""
    with k.use("carved" if k.lod else "grooves"):
        s8.relief(k, BOX(x - w / 2, z, x + w / 2, z + h), 0.05 if k.lod == 0 else 0.1)                            # s8.block and s8.relief: thinner parts are left out farther away
    if k.lod:
        return
    with k.use("carved"):
        for s in (-1, 1):
            c = x + s * w / 4; a = w / 4 - 0.05
            with k.at(0, -0.05):
                ring = lambda u, v, t=0.05: BOX(c - u, v[0], c + u, v[1]).difference(BOX(c - u + t, v[0] + t, c + u - t, v[1] - t))
                s8.relief(k, ring(a, (z + 0.06, z + h * 0.48), 0.09), 0.05); s8.relief(k, BOX(c - a * 0.55, z + 0.28, c + a * 0.55, z + h * 0.37), 0.05)
                s8.relief(k, ring(a, (z + h * 0.53, z + h - 0.04), 0.07), 0.05)
                for i in range(2):
                    for t in (-1, 1):
                        s8.relief(k, BOX(c + t * a * 0.42 - 0.07, z + h * (0.6 + 0.19 * i), c + t * a * 0.42 + 0.07, z + h * (0.7 + 0.19 * i)), 0.05)
                if kind % 2:
                    d.boss(k, c, z + h * 0.72, 0.07, 0.09, 0.07, n=6)


def brick_front(k):
    """Four storeys of brick to Rakoczi ut."""
    wins = [(x, BRICK + STOREY * i, w, i) for i in range(4) for x, w in (LONE, *ROW, LAST)]
    band = (-8.2, 5.78)
    if k.lod == 2:
        with k.use("brick"):
            k.face([(-W, 0, BRICK), (W, 0, BRICK), (W, 0, TOP), (-W, 0, TOP)])
        q.panes(k, [(x, z, w, HIGH) for x, z, w, _ in wins], -0.05, "glass_far"); q.panes(k, [(x, BRICK + STOREY * i, w, HIGH) for i in range(4) for x, w in CARVED], -0.05, "carved")
        return
    groups = []
    for i in range(4):
        z = BRICK + STOREY * i
        for x, w in (LONE, LAST):
            groups.append((BOX(x - w / 2 - 0.12, z - 0.12, x + w / 2 + 0.12, z + HIGH + 0.12), [rect(x, z, w, HIGH)]))
        groups.append((BOX(band[0] - 0.2, z - 0.15, band[1] + 0.2, z + HIGH + (0.35 if i < 3 else 0.15)), [rect(x, z, w, HIGH) for x, w in ROW]))
    d.calm_wall(k, BOX(-W, BRICK, W, TOP), groups, [], "brick", 0.24, top=0.7, glass=d.pane(k, "glass"))
    for n, (x, z, w, i) in enumerate(wins):
        o = rect(x, z, w, HIGH)
        four_lights(k, o, 0.24, 4 if w > 1.5 else 2)
        r = (n * 7 + i * 3) % 11
        if r < 7:                                                      # brown roller blinds, let down to different heights
            down = (1.0, 0.72, 0.0, 0.45, 1.0, 0.3, 0.0)[r]
            if down:
                with k.use("blind"), k.at(0, 0.17):
                    q.plane(k, BOX(x - w / 2, z + HIGH * (1 - down), x + w / 2, z + HIGH))
        with k.use("frame" if k.lod == 0 else "carved"):
            s8.strip(k, w + 0.16, x, z - 0.08, 0.08, 0.1)
    for i in range(4):
        z = BRICK + STOREY * i
        for j, (x, w) in enumerate(CARVED):
            plate(k, x, z, w, HIGH, i + j)
        if i < 3:
            with k.use("carved"):
                s8.strip(k, band[1] - band[0] + 0.56, sum(band) / 2, z + HIGH + 0.06, 0.24, 0.24, ((0.4, 0), (0.6, 0.5), (1, 0.6), (1, 1)))


def glass_wall(k, a, b, n, sign=True):
    """Glass from the pavement to the stone band in the frame of a wall: shop window, board, blue band, windows, blue band, windows."""
    w = b - a
    if k.lod == 2:
        q.panes(k, [((a + b) / 2, 0.0, w, 2.35)], 0.0, "shop"); q.panes(k, [((a + b) / 2, 3.2, w, 0.8), ((a + b) / 2, 6.2, w, 0.85)], 0.0, "blue"); q.panes(k, [((a + b) / 2, 4.05, w, 2.15), ((a + b) / 2, 7.05, w, 2.9)], 0.0, "hallglass_far")
        return
    with k.use("shop"):
        k.mesh([(a, 0, 0), (b, 0, 0), (b, 0, 2.35), (a, 0, 2.35)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0), (w, 0), (w, 2.35), (0, 2.35)], aux=k.rng.random())
    q.panes(k, [((a + b) / 2, 2.35, w, 0.7)], 0.0, "fascia"); q.panes(k, [((a + b) / 2, 3.05, w, 0.98), ((a + b) / 2, 6.18, w, 0.9)], 0.0, "blue")
    with k.use(d.pane(k, "hallglass")):
        for i in range(n):
            for z0, z1 in ((4.03, 6.18), (7.08, 9.92)):
                u, v = a + w * i / n, a + w * (i + 1) / n
                k.mesh([(u, 0, z0), (v, 0, z0), (v, 0, z1), (u, 0, z1)], [[0, 1, 2], [0, 2, 3]], uv=[(u, z0), (v, z0), (v, z1), (u, z1)], aux=k.rng.random())
    with k.use("metal"):
        for z, h in ((2.3, 0.07), (3.02, 0.08), (3.98, 0.08), (6.14, 0.08), (7.04, 0.08), (9.12, 0.07)):
            k.box(w, 0.12, h, (a + b) / 2, -0.06, z, bottom=True)
        for i in range(n + 1):
            x = a + w * i / n
            k.box(0.08, 0.14, 9.92, x, -0.06, 0.0)
        if k.lod == 0:
            k.box(w, 0.1, 0.3, (a + b) / 2, -0.04, 0.0)


def pillar(k, x, w, y=0.0):
    """Pillar of pinkish stone with a front of flat facets."""
    with k.use("stone"):
        if k.lod == 2:
            k.face([(x - w / 2, y - 0.02, -1.0), (x + w / 2, y - 0.02, -1.0), (x + w / 2, y - 0.02, LEDGE), (x - w / 2, y - 0.02, LEDGE)])
            return
        u = w / 2
        pts = [(x - u, y + 0.6), (x - u, y + 0.16), (x - u * 0.62, y + 0.0), (x - u * 0.3, y + 0.05), (x, y - 0.05), (x + u * 0.3, y + 0.05), (x + u * 0.62, y + 0.0), (x + u, y + 0.16), (x + u, y + 0.6)]
        k.prism(pts if k.lod == 0 else [pts[0], pts[1], pts[2], pts[6], pts[7], pts[8]], -1.5, LEDGE)


def base(k):
    """Three storeys of glass between pillars, the stone band with its reliefs on the corner."""
    gaps = [(a + wa / 2, b - wb / 2) for (a, wa), (b, wb) in zip(PILLARS[:-1], PILLARS[1:])]
    with k.at(0, 0.45 if k.lod < 2 else 0.0):
        for i, (a, b) in enumerate(gaps):
            glass_wall(k, a, b, 4 if b - a > 4 else 2)
    for x, w in PILLARS[:-1]:
        pillar(k, x, w)
    with k.use("stone"):
        k.box(1.14, 1.2, LEDGE + 1.5, W - 0.57, 0.6, -1.5)
    with k.along(SIDE[0], SIDE[2]) as L:
        for a, b, n in ((1.25, 7.3, 4), (8.4, 14.0, 4), (15.2, 20.8, 4), (22.0, 27.6, 4)):
            with k.at(0, 0.45 if k.lod < 2 else 0.0):
                glass_wall(k, a, b, n)
        for x, w in ((7.85, 1.1), (14.6, 1.2), (21.4, 1.2)):
            pillar(k, x, w)
        with k.use("stone"):
            k.face([(27.6, 0, -1.5), (L, 0, -1.5), (L, 0, LEDGE), (27.6, 0, LEDGE)]); k.face([(27.6, 0.62, -1.5), (27.6, 0, -1.5), (27.6, 0, LEDGE), (27.6, 0.62, LEDGE)])
        with k.use("dark"):
            k.face([(0.7, 0.62, -1.5), (L, 0.62, -1.5), (L, 0.62, LEDGE), (0.7, 0.62, LEDGE)])
    with k.use("dark"):
        k.face([(-W, 0.62, -1.5), (W, 0.62, -1.5), (W, 0.62, LEDGE), (-W, 0.62, LEDGE)])
    line = [(-W, 0.0), SIDE[0], SIDE[2]]
    with k.use("stone"):
        if k.lod == 2:
            for a, b in zip(line[:-1], line[1:]):
                k.face([(*a, LEDGE), (*b, LEDGE), (*b, BRICK), (*a, BRICK)])
            return
        k.sweep([(-0.62, LEDGE - 0.06), (0.2, LEDGE - 0.05), (0.24, LEDGE + 0.06), (0.1, LEDGE + 0.22), (0.05, LEDGE + 0.36), (0.05, BRICK - 0.05), (0.0, BRICK)], line)
    with k.use("hood"):
        for x in (-8.6, -5.2, -2.3, 1.3, 4.2, 7.9):
            s8.block(k, x - 0.1, x + 0.1, 10.72, 11.08, 0.18)
    if k.lod == 0:                                                     # corner stones: a ship, a coat of arms
        for place in (0, 1):
            with (k.at(W - 0.68, -0.05) if place == 0 else k.at(W + 0.05, 0.68, 0, yaw=94.0)):
                with k.use("carved"):
                    s8.relief(k, BOX(-0.6, 10.45, 0.6, 11.55), 0.05)
                with k.use("stone"), k.at(0, -0.05):
                    q.oval_ring(k, 0, 11.0, 0.44, 0.46, 0.07, 0.07, 12)
                    if place:
                        s8.relief(k, [(-0.22, 11.2), (-0.22, 10.9), (0, 10.68), (0.22, 10.9), (0.22, 11.2)], 0.08)
                    else:
                        d.vine(k, [(-0.3, 10.92), (-0.1, 10.8), (0.12, 10.8), (0.32, 10.95)], 0.16, 0.08); d.vine(k, [(0.0, 10.85), (0.0, 11.35)], 0.05, 0.08)
                        d.vine(k, [(0.05, 11.3), (0.22, 11.15), (0.05, 11.0)], 0.1, 0.07)


def brick_side(k):
    """Kazinczy utca: 7.7 m of plain brick, then a bay that stands over the pavement with a row of windows, a studio window under a curved copper roof on top."""
    with k.along(SIDE[0], SIDE[2]) as L:
        with k.use("brick"):
            if k.lod < 2:
                for a, b in zip((BRICK, 15.0, 19.0, 23.0), (15.0, 19.0, 23.0, TOP)):
                    k.face([(0, 0, a), (7.8, 0, a), (7.8, 0, b), (0, 0, b)])
            else:
                k.face([(0, 0, BRICK), (7.8, 0, BRICK), (7.8, 0, TOP), (0, 0, TOP)])
        out, x0, x1, top = 0.85, 7.7, 20.5, 27.3
        rows = [BRICK + 0.3 + STOREY * i for i in range(4)]
        xs = (10.4, 14.1, 17.8)
        with k.at(0, -out):
            with k.use("brick"):
                if k.lod == 2:
                    k.face([(x0, 0, LEDGE), (x1, 0, LEDGE), (x1, 0, top), (x0, 0, top)]); q.panes(k, [(x, z, 1.5, 1.9) for x in xs for z in rows], -0.05, "glass_far")
                else:
                    ops = [rect(x, z, 1.5, 1.9) for z in rows for x in xs]
                    d.calm_wall(k, BOX(x0, LEDGE, x1, top), [(BOX(x - 0.9, z - 0.15, x + 0.9, z + 2.05), [rect(x, z, 1.5, 1.9)]) for z in rows for x in xs], [], "brick", 0.22, top=0.5, glass=d.pane(k, "glass"))
                    for j, o in enumerate(ops):
                        four_lights(k, o, 0.22, 4 if k.lod == 0 else 2)
                        if j % 3 == 1:
                            with k.use("blind"), k.at(0, 0.16):
                                x_, z_, x__, z__ = o[0].bounds; q.plane(k, BOX(x_, z_ + 0.9, x__, z__))
            with k.use("brick"):
                k.face([(x0, out, LEDGE), (x0, 0, LEDGE), (x0, 0, top), (x0, out, top)]); k.face([(x1, 0, LEDGE), (x1, out, LEDGE), (x1, out, top), (x1, 0, top)])
            with k.use("stone"):
                k.face([(x0, 0, LEDGE), (x0, out + 0.1, LEDGE), (x1, out + 0.1, LEDGE), (x1, 0, LEDGE)])
                if k.lod < 2:
                    s8.block(k, x0 - 0.02, x1 + 0.02, LEDGE, LEDGE + 0.45, 0.06)
            # studio: glass wall, curved roof
            curve = [(0.1, top), (0.1, 29.2), (0.35, 30.0), (1.0, 30.6), (2.2, 30.9), (5.0, 31.0)]
            with k.use("hallglass_far"):
                k.face([(x0 + 0.2, 0.1, top), (x1, 0.1, top), (x1, 0.1, 29.2), (x0 + 0.2, 0.1, 29.2)])
            with k.use("copper"):
                for (ya, za), (yb, zb) in zip(curve[1:-1], curve[2:]):
                    k.face([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)])
            with k.use("brick"):
                side_ = [(x0, 5.0, top), *[(x0, y_, z_) for y_, z_ in curve]]
                k.face(side_); k.face([(x1, y_, z_) for _, y_, z_ in side_][::-1])
        rest = [(20.5, L)]
        for a, b in rest:
            with k.use("brick"):
                k.face([(a, 0, BRICK), (b, 0, BRICK), (b, 0, TOP), (a, 0, TOP)])
            q.panes(k, [(x, BRICK + STOREY * i, 1.5, 1.9) for x in (23.2, 27.4) for i in range(4)], -0.03, "glass_far")


def crown(k):
    """Slab over the brick with a pleated white parapet, the attic of pink plates behind it with seven windows under small roofs of sheet metal."""
    c = SIDE[0]; u = (np.array(SIDE[2]) - c) / np.linalg.norm(np.array(SIDE[2]) - c); end = tuple(np.array(c) + u * 7.7)
    line = [(-W, 0.0), c, end]
    out = 0.95
    with k.use("dark" if k.lod == 2 else "hood"):
        k.sweep([(-0.3, TOP), (out + 0.2, TOP + 0.02), (out + 0.22, TOP + 0.12), (out - 0.1, TOP + 0.16)], line) if k.lod < 2 else k.face([(-W, -out, TOP - 0.05), (W, -out, TOP - 0.05), (W, -out, TOP + 0.15), (-W, -out, TOP + 0.15)])
    with k.use("pale"):
        corner = (c[0] + out, -out)
        for i, (a, b) in enumerate((((-W, -out), corner), (corner, tuple(np.array(end) + np.array([u[1], -u[0]]) * out)))):
            with k.along(a, b) as L:
                if k.lod == 2:
                    k.face([(0, 0, TOP + 0.1), (L, 0, TOP + 0.1), (L, 0, PARAPET), (0, 0, PARAPET)]); continue
                n = round(L / (0.58 if k.lod == 0 else 1.2)); deep = 0.13
                for j in range(n):                                     # each fold hangs down to a point: wide at the top edge, closed below
                    x0, xm, x1 = L * j / n, L * (j + 0.5) / n, L * (j + 1) / n
                    k.face([(x0, 0, TOP + 0.12), (xm, -deep * 0.3, TOP + 0.12), (xm, -deep, PARAPET), (x0, 0, PARAPET)]); k.face([(xm, -deep * 0.3, TOP + 0.12), (x1, 0, TOP + 0.12), (x1, 0, PARAPET), (xm, -deep, PARAPET)])
                k.box(L + 0.1, 0.35, 0.08, L / 2, 0.06, PARAPET, bottom=True)
                k.face([(L, 0.2, TOP + 0.1), (0, 0.2, TOP + 0.1), (0, 0.2, PARAPET), (L, 0.2, PARAPET)])
    with k.use("flat_roof"):
        k.flat(Polygon([(-W, -out), (W + out, -out), (W + out - 0.5, 8.0), (-W, 8.0)]), TOP + 0.14)
    # attic: leans back a little
    y0, y1, foot = 1.0, 1.9, TOP + 0.14
    a0, a1 = -W + 0.1, W - 1.2
    lean = math.degrees(math.atan2(y1 - y0, ATTIC - foot))
    wins = ((-10.1, 0.9), (-7.3, 1.8), (-4.5, 1.8), (-1.25, 1.9), (1.6, 1.9), (4.5, 1.6), (8.7, 1.1))
    with k.at(0, y0, foot, pitch=-lean):
        H = math.hypot(y1 - y0, ATTIC - foot)
        with k.use("plates"):
            if k.lod == 2:
                k.face([(a0, 0, 0), (a1, 0, 0), (a1, 0, H), (a0, 0, H)])
            else:
                s8.wall(k, a1 - a0, H, [rect(x, 1.6, w, 1.75) for x, w in wins], 0.3, a0, 0, glass=d.pane(k, "glass"))
        if k.lod == 2:
            q.panes(k, [(x, 1.6, w, 1.75) for x, w in wins], -0.05, "glass_far")
        else:
            for x, w in wins:
                four_lights(k, rect(x, 1.6, w, 1.75), 0.3, 4 if w > 1.5 else 2)
                with k.use("hood"):
                    s8.sheet(k, [(x - w / 2 - 0.25, -0.65, 3.08), (x + w / 2 + 0.25, -0.65, 3.08), (x + w / 2 + 0.2, 0, 3.52), (x - w / 2 - 0.2, 0, 3.52)], 0.015)
                    k.face([(x - w / 2 - 0.25, -0.66, 3.02), (x + w / 2 + 0.25, -0.66, 3.02), (x + w / 2 + 0.25, -0.66, 3.12), (x - w / 2 - 0.25, -0.66, 3.12)])
        if k.lod == 0:
            with k.use("grooves"):                                     # signs on the plates, in lines: squares, triangles, bars, fans
                line = lambda p, w=0.05: q.plane(k, Polygon(p).difference(Polygon(p).buffer(-w, join_style=2)), -0.04)
                i = 0
                for z in (0.75, 1.42, 2.1, 2.78, 3.92, 4.55, 5.15):
                    x = a0 + 0.5 + 0.35 * (i % 2)
                    while x < a1 - 0.5:
                        if not any(abs(x - wx) < ww / 2 + 0.62 for wx, ww in wins) or z > 3.7 or z < 1.0:
                            kind = (i * 3 + round(z * 7)) % 4
                            if kind == 0:
                                line(BOX(x - 0.18, z - 0.18, x + 0.18, z + 0.18))
                            elif kind == 1:
                                line([(x - 0.4, z - 0.22), (x + 0.4, z - 0.22), (x, z + 0.24)])
                            elif kind == 2:
                                for o in (-0.16, 0.0, 0.16):
                                    q.plane(k, BOX(x - 0.42, z + o - 0.02, x + 0.42, z + o + 0.025), -0.04)
                            else:
                                line([(x - 0.4, z + 0.22), (x, z - 0.24), (x + 0.4, z + 0.22)])
                        x += 1.0; i += 1
    with k.use("plates"):
        for x, s in ((a0, 1), (a1, -1)):
            pts = [(x, y0, foot), (x, y1, ATTIC), (x, 9.0, ATTIC), (x, 9.0, foot)]
            k.face(pts if s > 0 else pts[::-1])
        k.face([(a1, 9.0, foot), (a0, 9.0, foot), (a0, 9.0, ATTIC), (a1, 9.0, ATTIC)])
    with k.use("flat_roof"):
        k.flat(Polygon([(a0, y1), (a1, y1), (a1, 9.0), (a0, 9.0)]), ATTIC)


def behind(k):
    """Plain walls to the neighbours and the yard, flat roofs."""
    wing = [(-W, 0.0), (W, 0.0), (10.27, 31.95), (1.0, 31.2), (1.59, 12.0), (-13.1, 12.0)]; low = [(1.3, 20.5), (1.0, 31.2), (-13.48, 30.09), (-13.3, 19.0)]
    floors = lambda top: tuple(z for z in (2.0, 5.5, 9.0, 12.5, 16.5, 20.5, 23.6) if z + 2.2 < top)
    for poly, top, first, yard in ((wing, TOP, 2, (3, 4)), (low, 22.0, 2, (0, 3))):          # front and side street are walls of their own; the wall to the lower neighbour on the left begins over his street front
        for i, (a, b) in enumerate(zip(poly, poly[1:] + poly[:1])):
            if i < first and poly is wing:
                continue
            if k.lod == 0 and i in yard:
                q.yard_wall(k, a, b, -1.5, top, floors(top), 3.4, 1.2, 1.9, "yard", 0.15)
            else:
                z0 = LEDGE if poly is wing and i == 5 else -1.5
                with k.use("yard"):
                    k.face([(*a, z0), (*b, z0), (*b, top), (*a, top)])
        with k.use("flat_roof"):
            k.flat(Polygon(poly), top)
    st.chimneys(k, [(-6.0, 10.6, 2.0), (4.0, 10.6, 2.4), (6.5, 24.0, 1.8)], TOP + 1.0, 4.2)


def build(k):
    materials(k)
    base(k)
    brick_front(k)
    brick_side(k)
    crown(k)
    behind(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("rakoczi_18", build, e=E, n=N, front=FRONT, replaces=["w259308693"], rays=(56, 32, 24),
                  info={"name": "Lajta Béla bankháza", "name_en": "Bank house by Bela Lajta", "year": 1912, "architect": "Lajta Béla"})
