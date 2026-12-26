"""Madach houses, Budapest (Gyula Walder, 1937-1940): two brick corner blocks, two wings and the great arch of Madach Imre ter.

Looked up: outlines from OpenStreetMap; roofs from the laser map: arch block and wings 26.7 m.
Measured: photograph 01 gives the corner blocks 34.4 m on their front of 32.5 m, and the stone arcade 7.8 m; photograph 08 gives the arch block 25.2 m wide, 27.6 m high, its balcony at 21.8 m,
the arch 12.8 m high inside and about 15 m wide with a stone ring of 1.5 m.
Guessed: depth of the arcades (4.6 m), the fronts towards the back streets and yards (plain, same storeys), the shops. The clock that some descriptions name is not on any photograph, so there is none.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_g7 as s  # noqa: E402
from kit import rect  # noqa: E402

E, N, FRONT, GROUND = 1267.04, -59.61, 215.0, 104.5
HIGH, LOW, BLOCK = 34.4, 26.7, 27.6                                       # corner blocks, wings, arch block
BASE, CEIL, DEEP = 7.8, 6.9, 4.6                                          # top of the stone arcade, its ceiling, its depth
STOREY = 3.05
XW, XE = -16.2, 15.7                                                      # fronts towards the square
WALKS = [([(-48.8, -43.6), (XW, -43.6), (-16.15, 24.3)], [(-48.8, -43.6 + DEEP), (XW - DEEP, -43.6 + DEEP), (-16.15 - DEEP, 24.3)]),        # covered walks: outer and inner edge
         ([(XE, -23.3), (XE, -43.3), (48.5, -43.3)], [(XE + DEEP, -23.3), (XE + DEEP, -43.3 + DEEP), (48.5, -43.3 + DEEP)]),
         ([(15.6, 24.3), (XE, -11.4)], [(15.6 + DEEP, 24.3), (XE + DEEP, -11.4)])]


def materials(k):
    k.material("brick", "#6d574e", pattern="brick", size=(0.27, 0.09), line=0.011, vary=0.17)
    k.material("arch", "#8f654f", pattern="brick", size=(0.27, 0.09), line=0.011, vary=0.17)
    k.material("rib", "#624e47", vary=0.16)                               # projecting headers and lisenes
    k.material("stone", "#b7ad98", pattern="ashlar", size=(1.2, 0.6), line=0.008, vary=0.1)
    k.material("trim", "#c3b99f", vary=0.08)
    k.material("glass", "#2f393f", rough=0.12, kind="window", pattern="panes", size=(0.72, 1.7), color2="#d8d5cb", line=0.075, lit=0.45)
    k.material("white", "#323c42", rough=0.12, kind="window", pattern="panes", size=(0.62, 2.7), color2="#dcdad2", line=0.09, lit=0.45)   # arch house
    k.material("cap", "#a9b5b2", rough=0.6, metal=0.2, pattern="seams", size=(1.3, 1.2), vary=0.06)
    k.material("blind", "#c9c1ae", rough=0.8, pattern="planks", size=(0.055, 4.0), line=0.008, vary=0.14)
    k.material("shop", "#262a2c", rough=0.1, kind="window", pattern="panes", size=(1.4, 2.8), color2="#3b4038", line=0.07, lit=0.8)
    k.material("door", "#2c4a38", rough=0.6, vary=0.06)
    k.material("plaster", "#c2b8a3", vary=0.05)
    k.material("floor", "#8d8a84", pattern="paving", size=(0.9, 0.9), line=0.008, vary=0.08)
    k.material("roof", "#7f8687", rough=0.6, metal=0.25, pattern="seams", size=(0.7, 2.6), vary=0.08)
    k.material("iron", "#2a2c2d", rough=0.6, metal=0.4)
    k.material("grille", "#2a2c2d", pattern="lattice", size=(0.2, 0.3), line=0.028)
    k.material("marble", "#85655a", rough=0.35, vary=0.16)
    k.material("bronze", "#5a4636", rough=0.5, metal=0.5, vary=0.12)
    k.material("lamp", "#ffe2ac", kind="light", lit=0.9)


def grille(k, x0, x1, z, h, d):
    """Iron railing around a balcony; only the near level, seen from both sides."""
    if k.lod:
        return
    P = [(x0, 0), (x0, -d), (x1, -d), (x1, 0)]
    with k.use("grille"):
        for (a, b), (c, e) in zip(P[:-1], P[1:]):
            L = math.hypot(c - a, e - b)
            for f, uv in (([[a, b, z], [c, e, z], [c, e, z + h], [a, b, z + h]], [[0, 0], [L, 0], [L, h], [0, h]]), ([[c, e, z], [a, b, z], [a, b, z + h], [c, e, z + h]], [[L, 0], [0, 0], [0, h], [L, h]])):
                k.face(f, uv=uv)
    with k.use("iron"):
        s.ledge(k, x0, x1, z + h - 0.03, 0.05, 0.05, y=-d + 0.05, ends=False)


def balcony(k, x, z, w, d=0.75):
    with k.use("trim"):
        s.ledge(k, x - w / 2, x + w / 2, z - 0.16, 0.16, d)
    grille(k, x - w / 2 + 0.03, x + w / 2 - 0.03, z, 0.95, d - 0.05)


def wall(k, a, b, z0, z1, n, first, floors, w=1.25, ribs=False, balconies=0, mat="brick", seed=0, rows=None, flat=False, parapet=False, skip=0.0):
    """Brick front with n columns of windows; first: sill of the lowest row; balconies: every so many-th column has balconies; flat: windows drawn on the wall (yards)."""
    with k.along(a, b) as L:
        at = [skip + (L - skip) * (i + 0.5) / n for i in range(n)]
        zs = rows or [first + STOREY * j for j in range(floors)]
        rng = np.random.default_rng(seed)
        shut = rng.random((n, len(zs))) < 0.36
        if k.lod == 2 or flat:
            with k.use(mat):
                s.plane(k, s.box(0, z0, L, z1))
            if k.lod == 2 and flat:
                return
            if k.lod == 2:
                for j, z in enumerate(zs):
                    if n > 8:                                             # far away: bands of windows, two columns in one
                        for i in range(0, n, 2):
                            with k.use("blind" if shut[i, j] else "glass"):
                                s.plane(k, s.box(at[i] - w / 2, z, at[i] + w / 2, z + 1.75), -0.06, uv0=(at[i] - w / 2, z), aux=rng.random())
                    else:
                        with k.use("glass"):
                            s.plane(k, s.box(at[0] - w / 2, z, at[-1] + w / 2, z + 1.4), -0.06, aux=rng.random())
                return
            for i, x in enumerate(at):
                for j, z in enumerate(zs):
                    with k.use("blind" if shut[i, j] else "glass"):
                        s.plane(k, s.box(x - w / 2, z, x + w / 2, z + 1.75), -0.03, uv0=(x - w / 2, z), aux=rng.random())
            return
        ops = {"glass": [], "blind": []}
        for i, x in enumerate(at):
            for j, z in enumerate(zs):
                door = balconies and i % balconies == 1
                ops["blind" if shut[i, j] else "glass"].append(rect(x, z - (0.72 if door else 0), w, 1.75 + (0.72 if door else 0)))
        holes = shapely.unary_union([o for v in ops.values() for o, _ in v])
        body = s.box(0, z0, L, z1)
        with k.use(mat):
            s.wall(k, L, z1 - z0, [(p, "open") for p in s._parts(holes)], depth=0.2, z=z0)
        for m, v in ops.items():
            with k.use(m):
                for o, _ in v:
                    s.plane(k, o, 0.0 if k.lod else 0.2 if m == "glass" else 0.1, uv0=o.bounds[:2], aux=rng.random())      # every window has its own number for the light in the evening; no reveals on the coarser levels
        with k.use("trim"):
            if k.lod == 0:
                for v in ops.values():
                    for o, _ in v:
                        q = o.bounds
                        s.ledge(k, q[0] - 0.04, q[2] + 0.04, q[1] - 0.07, 0.07, 0.08, ends=False)
            if parapet:                                                   # stone edge with small caps over the lisenes (photograph 05)
                s.ledge(k, 0, L, z1 - 0.18, 0.2, 0.1, ends=False)
                for i in range(n + 1):
                    x = min(max(skip + (L - skip) * i / n, 0.22), L - 0.22)
                    if k.lod == 0:
                        s.relief(k, s.headed(x, z1 - 0.3, 0.44, 0.45, 0.22, 4), 0.2, y=0.05); s.plane(k, s.headed(x, z1, 0.44, 0.15, 0.22, 4), 0.05, back=True)
                if parapet == "holes" and k.lod == 0:
                    for x in at:
                        s.relief(k, s.box(x - 0.3, z1 - 1.85, x + 0.3, z1 - 0.95).difference(s.box(x - 0.17, z1 - 1.7, x + 0.17, z1 - 1.1)), 0.09)
                        with k.use("iron"):
                            s.plane(k, s.box(x - 0.17, z1 - 1.7, x + 0.17, z1 - 1.1), -0.02)
        if ribs:
            with k.use("rib"):
                for i in range(n + 1):
                    x = min(max(skip + (L - skip) * i / n, 0.17), L - 0.17)
                    s.relief(k, s.box(x - 0.15, z0 + 3.4, x + 0.15, z1 - 0.3), 0.13)
        if balconies:
            for i, x in enumerate(at):
                if i % balconies == 1:
                    for z in zs[1:] if ribs else zs:
                        balcony(k, x, z - 0.76, w + 0.35)


# ---- arcades -----------------------------------------------------------------------------------------------------------------------------

def arcade(k, outer, inner, ends, step=4.7):
    """Stone pillars with a lintel, ceiling and shop fronts behind; outer and inner: paths in the same direction with the street on the right; ends: short walls that close it."""
    room = Polygon([*outer, *inner[::-1]])
    for a, b in zip(outer[:-1], outer[1:]):
        with k.along(a, b) as L:
            n = max(2, round(L / step))
            with k.use("stone"):
                if k.lod == 2:
                    s.plane(k, s.box(0, CEIL, L, BASE))
                    for i in range(0, n + 1):
                        x = 0.55 + (L - 1.1) * i / n
                        s.plane(k, s.box(x - 0.6, 0, x + 0.6, CEIL), 0)
                    continue
                s.plane(k, s.box(0, CEIL, L, BASE), 0)
                s.plane(k, s.box(0.0, CEIL, L, BASE), 1.0, back=True)
                k.flat([(0, 0), (L, 0), (L, 1.0), (0, 1.0)], CEIL, up=False)
                for i in range(n + 1):
                    x = 0.55 + (L - 1.1) * i / n
                    k.box(1.1, 1.0, CEIL + 1.0, x, 0.5, -1.0, top=False)
                s.ledge(k, 0, L, BASE - 0.22, 0.3, 0.9, ends=True)       # stone balcony over the arcade
            grille(k, 0.03, L - 0.03, BASE + 0.08, 0.95, 0.85)
    for path, close in ((inner, False), (None, True)):
        for a, b in (zip(path[:-1], path[1:]) if path else ends):
            with k.along(a, b) as L:
                n = max(1, round(L / 4.7))
                with k.use("plaster"):
                    if k.lod == 2 or close:
                        s.plane(k, s.box(0, -1.0, L, CEIL + 0.02))
                    else:
                        s.wall(k, L, CEIL + 0.02, [rect(L * (i + 0.5) / n, 0.0 if i % 3 == 1 else 0.45, 1.6 if i % 3 == 1 else L / n - 0.9, 2.9 if i % 3 == 1 else 3.6, "door" if i % 3 == 1 else "window") for i in range(n)], depth=0.2, glass="shop")
                if k.lod == 0 and not close:
                    for i in range(n):
                        k.lamp(L * (i + 0.5) / n, -DEEP / 2, CEIL - 0.6, 12)
                        with k.use("lamp"):
                            k.lathe([(0.0, CEIL - 0.42), (0.22, CEIL - 0.3), (0.22, CEIL - 0.02)], 8, L * (i + 0.5) / n, -DEEP / 2)
    with k.use("plaster"):
        k.flat(room, CEIL, up=False)
    if k.lod < 2:
        with k.use("floor"):
            k.flat(room, 0.02)


# ---- the arch ----------------------------------------------------------------------------------------------------------------------------

AX, AW, SPRING, RISE = -0.35, 7.5, 6.4, 6.4                               # axis, half width, springing and rise of the arch


def arch_front(k, front=True):
    """Front of the arch block in the frame of a wall of 25.2 m."""
    L, c = 25.25, 12.6
    n = 24 if k.lod == 0 else 10 if k.lod == 1 else 7
    hole = s.headed(c, -0.5, 2 * AW, SPRING + 0.5, RISE, n)
    ring = s.headed(c, 0.0, 2 * (AW + 1.45), SPRING, RISE + 1.45, n).difference(hole)
    xs = [c + 2.62 * (i - 4) for i in range(9)]
    rows = [(x, 12.2) for x in (xs[0], xs[-1])] + [(x, z) for z in (15.7, 19.2) for x in xs]
    tall = [(x, 21.95) for x in xs]
    if k.lod == 2:
        with k.use("arch"):
            s.plane(k, s.box(0, 0, L, BLOCK).difference(hole))
        with k.use("glass"):
            for z, h in ((15.7, 1.7), (19.2, 1.7), (22.0, 3.6)):
                for x in xs:
                    s.plane(k, s.box(x - 0.65, z, x + 0.65, z + h), -0.06)
        with k.use("trim"):
            s.plane(k, ring, -0.08)
        return
    with k.use("arch"):
        seg = 6 if k.lod == 0 else 3
        ops = [(hole, "open")] + [rect(x, z, 1.25, 1.75) for x, z in rows] + [rect(x, z, 1.25, 2.65) for x, z in tall] + [(s.headed(x, 25.0, 1.2, 0.12, 0.6, seg), "window") for x in xs]
        s.wall(k, L, BLOCK, ops, depth=0.18, glass="white")
    with k.use("trim"):
        s.relief(k, ring, 0.28)
        if k.lod == 0:
            s.relief(k, s.headed(c, 0.0, 2 * (AW + 1.45), SPRING, RISE + 1.45, n).difference(s.headed(c, -0.5, 2 * (AW + 1.0), SPRING + 0.5, RISE + 1.0, n)), 0.12, y=-0.28)
            s.relief(k, Polygon([(c - 0.55, 12.6), (c + 0.55, 12.6), (c + 0.72, 14.6), (c - 0.72, 14.6)]), 0.42)
            s.relief(k, Polygon([(c - 0.4, 13.0), (c, 12.8), (c + 0.4, 13.0), (c + 0.42, 14.2), (c - 0.42, 14.2)]), 0.1, y=-0.42)
        for x, z in rows:
            s.ledge(k, x - 0.7, x + 0.7, z - 0.07, 0.07, 0.07, ends=False)
        s.ledge(k, -0.15, L + 0.15, 21.6, 0.2, 0.7)
        s.ledge(k, 0.9, L - 0.9, BLOCK - 0.15, 0.24, 0.18, ends=False)
        with k.use("cap"):                                                # sheet metal over the parapet
            k.face([(0.9, -0.05, BLOCK + 0.05), (L - 0.9, -0.05, BLOCK + 0.05), (L - 0.9, 0.35, BLOCK + 0.75), (0.9, 0.35, BLOCK + 0.75)])
        for q in (0, 1):                                                  # curved horns at the ends of the parapet
            horn = Polygon([(0, BLOCK - 1.5), (0.0, BLOCK + 1.35), (0.45, BLOCK + 1.3), (0.62, BLOCK + 0.85), (0.95, BLOCK + 0.45), (1.0, BLOCK + 0.05), (0.75, BLOCK - 0.1), (0.6, BLOCK - 1.5)])
            horn = horn if q == 0 else shapely.affinity.scale(horn, -1, 1, origin=(L / 2, 0))
            s.relief(k, horn, 0.1); s.plane(k, horn, 0.45, back=True)
            xy = np.array(shapely.geometry.polygon.orient(horn).exterior.coords)
            for (a, b), (d, e) in zip(xy[:-1], xy[1:]):
                k.face([[a, 0, b], [a, 0.45, b], [d, 0.45, e], [d, 0, e]])
    grille(k, -0.1, L + 0.1, 21.8, 1.0, 0.65)
    if k.lod == 0:
        with k.use("iron"), k.nocollide():                                # hooks for flower chains between the tall windows
            for i in range(8):
                x = c + 2.62 * (i - 3.5)
                k.box(0.05, 0.05, 0.9, x, -0.1, 23.5, bottom=True); k.box(0.34, 0.05, 0.05, x, -0.1, 23.75, bottom=True)
        with k.use("rib"):                                                # zigzag of projecting headers between the windows (photograph 08)
            for i in range(10):
                x = c + 2.62 * (i - 4.5)
                for z0, z1 in ((14.9, 18.0), (18.3, 21.3)):
                    for q in (-1, 1):
                        a, b = (x - q * 0.55, z0), (x + q * 0.55, z1)
                        if a[0] < 0.3 or b[0] < 0.3 or a[0] > L - 0.3 or b[0] > L - 0.3:
                            continue
                        dx, dz = b[0] - a[0], b[1] - a[1]
                        m = math.hypot(dx, dz)
                        nx, nz = -dz / m * 0.055, dx / m * 0.055
                        s.relief(k, Polygon([(a[0] - nx, a[1] - nz), (b[0] - nx, b[1] - nz), (b[0] + nx, b[1] + nz), (a[0] + nx, a[1] + nz)]).buffer(0), 0.05)


def arch_block(k):
    x0, x1, y0, y1 = -12.95, 12.3, 23.4, 34.4
    with k.along((x0, y0), (x1, y0)):
        arch_front(k)
    with k.along((x1, y1), (x0, y1)):
        arch_front(k, False)
    # vault: brick lozenges
    n = 24 if k.lod == 0 else 10 if k.lod == 1 else 7
    c = (x0 + x1) / 2
    pts = [(c - AW, -0.5)] + [(c + AW * math.cos(t), SPRING + RISE * math.sin(t)) for t in np.linspace(math.pi, 0, n + 1)] + [(c + AW, -0.5)]
    pts = [pts[0], (c - AW, 4.0), *pts[1:-1], (c + AW, 4.0), pts[-1]]
    with k.use("arch"):
        for i, ((a, b), (d, e)) in enumerate(zip(pts[:-1], pts[1:])):
            with k.use("stone" if i in (0, len(pts) - 2) else "arch"):
                k.face([[a, y1, b], [a, y0, b], [d, y0, e], [d, y1, e]][::-1])
        if k.lod == 0:                                                    # ribs of projecting bricks in a net
            with k.use("rib"):
                m, rows = 12, 5
                u = np.linspace(0, math.pi, m + 1)
                P = [(c + (AW - 0.03) * math.cos(t), SPRING + (RISE - 0.03) * math.sin(t)) for t in u]
                for i in range(m):
                    for j in range(rows):
                        ya, yb = y0 + (y1 - y0) * j / rows, y0 + (y1 - y0) * (j + 1) / rows
                        if (i + j) % 2:
                            ya, yb = yb, ya
                        nrm = np.array([math.cos((u[i] + u[i + 1]) / 2), 0, math.sin((u[i] + u[i + 1]) / 2)])
                        k.beam((P[i][0], ya, P[i][1]), (P[i + 1][0], yb, P[i + 1][1]), 0.14, 0.1, up=nrm, caps=False)
    # sides above the recesses and the roof
    with k.use("arch"):
        for a, b in (((x0, y1), (x0, y0)), ((x1, y0), (x1, y1))):
            with k.along(a, b) as L:
                s.plane(k, s.box(0, 0 if k.lod < 2 else LOW - 1, L, BLOCK))
    with k.use("roof"):
        k.flat([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], BLOCK - 0.1)
        if k.lod < 2:
            k.box(x1 - x0 - 2.4, y1 - y0 - 1.2, 0.75, c, (y0 + y1) / 2, BLOCK - 0.1)


def sisi(k, x, y, yaw):
    """Statue of Queen Elisabeth with a parasol on a red marble base (photograph 12)."""
    with k.at(x, y, 0, yaw=yaw):
        with k.use("marble"):
            k.box(1.9, 1.9, 0.62, 0, 0, 0.18); k.box(0.78, 0.78, 1.45, 0, 0, 0.8); k.box(1.7, 1.7, 0.7, 0, 0, -0.5)
        if k.lod < 2:
            with k.use("bronze"):
                k.statue(2.0, "robe", 0, 0, 2.25, tris=1500)
                k.blobs([("cap", 0, 0.02, 3.2, 0, 0.05, 2.3, 0.17, 0.42)], 0.08, tris=300)
                k.lathe([(0.62, 4.32), (0.5, 4.5), (0.25, 4.64), (0.0, 4.7)], 8, 0.1, 0.05)
                k.flat([(0.1 + 0.62 * math.cos(u), 0.05 + 0.62 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 9)[:-1]], 4.33, up=False)
                k.beam((0.3, -0.1, 3.4), (0.12, 0.05, 4.6), 0.03)


def pole(k, x, y, z, h=6.0):
    with k.use("iron"):
        k.lathe([(0.07, z), (0.05, z + h * 0.7), (0.16, z + h * 0.72), (0.05, z + h * 0.75), (0.03, z + h)], 6, x, y)


def build(k):
    materials(k)
    xw, xe = XW, XE
    # corner blocks
    wall(k, (-48.8, -43.6), (xw, -43.6), BASE, HIGH, 14, 8.9, 8, ribs=True, balconies=2, parapet="holes", seed=1)
    wall(k, (xw, -43.6), (xw, -23.15), BASE, HIGH, 9, 8.9, 8, ribs=True, balconies=2, parapet="holes", seed=2)
    wall(k, (xw, -23.15), (-30.6, -23.15), LOW - 0.3, HIGH, 5, 27.2, 2, flat=True, seed=3)
    wall(k, (-30.6, -23.15), (-48.8, -23.15), 0.0, HIGH, 7, 8.9, 8, flat=True, seed=15)
    wall(k, (-48.8, -23.15), (-48.8, -43.6), 0.0, HIGH, 7, 24.15, 3, flat=True, seed=4)
    wall(k, (xe, -43.3), (48.5, -43.3), BASE, HIGH, 14, 8.9, 8, ribs=True, balconies=2, parapet="holes", seed=5)
    wall(k, (xe, -23.3), (xe, -43.3), BASE, HIGH, 9, 8.9, 8, ribs=True, balconies=2, parapet="holes", seed=6)
    wall(k, (48.5, -43.3), (48.5, -23.3), 0.0, HIGH, 7, 24.15, 3, flat=True, seed=7)
    wall(k, (48.5, -23.3), (xe, -23.3), 0.0, HIGH, 12, 8.9, 8, flat=True, seed=8)
    # wings
    wall(k, (xw, -23.15), (-16.15, 11.0), BASE, LOW, 12, 8.9, 6, w=1.6, balconies=3, seed=9)
    wall(k, (-16.15, 11.0), (-16.15, 24.3), BASE, LOW, 5, 8.9, 6, ribs=True, parapet=True, seed=10)
    wall(k, (15.6, 24.3), (15.65, 11.0), BASE, LOW, 5, 8.9, 6, ribs=True, parapet=True, seed=11)
    wall(k, (15.65, 11.0), (xe, -11.4), BASE, LOW, 8, 8.9, 6, w=1.6, balconies=3, seed=12)
    # recesses beside the arch
    for a, b, q in (((-16.15, 24.3), (-12.95, 24.3), 13), ((12.3, 24.3), (15.6, 24.3), 14)):
        with k.use("stone"):
            with k.along(a, b) as L:
                s.wall(k, L, BASE, [rect(L / 2, 0.0, 1.8, 3.2, "door"), rect(L / 2, 4.2, 1.8, 1.7)], depth=0.25) if k.lod < 2 else s.plane(k, s.box(0, 0, L, BASE))
        wall(k, a, b, BASE, LOW, 1, 8.9, 6, w=1.9, seed=q, mat="arch")
    arch_block(k)
    # backs, yards and side streets (simple)
    P = [((-30.6, -23.15), (-30.6, -0.1)), ((-30.6, -0.1), (-42.8, -0.1)), ((-42.8, -0.1), (-42.8, 14.1)), ((-42.8, 14.1), (-23.3, 14.1)), ((-23.3, 14.1), (-23.3, 23.9)), ((-23.3, 23.9), (-31.8, 23.9)), ((-31.8, 23.9), (-31.6, 36.1)),
         ((-31.6, 36.1), (-23.4, 36.1)), ((-23.4, 36.1), (-23.2, 43.2)), ((-23.2, 43.2), (-12.9, 41.8)), ((-12.9, 41.8), (-12.9, 34.4)),
         ((12.3, 34.4), (26.0, 34.7)), ((26.0, 34.7), (38.5, 34.8)), ((38.5, 34.8), (38.5, 23.7)), ((38.5, 23.7), (22.95, 23.6)), ((22.95, 23.6), (22.95, 14.5)), ((22.95, 14.5), (38.0, 14.1)), ((38.0, 14.1), (35.7, -0.6)), ((35.7, -0.6), (30.2, -4.3)), ((30.2, -4.3), (30.2, -11.4)), ((30.2, -11.4), (xe, -11.4))]
    for i, (a, b) in enumerate(P[:11]):                                   # the left row runs clockwise in this list
        L = math.dist(a, b)
        wall(k, b, a, 0.0, LOW, max(1, round(L / 2.7)), 5.6, 7, flat=True, seed=20 + i)
    for i, (a, b) in enumerate(P[11:]):
        L = math.dist(a, b)
        wall(k, b, a, 0.0, LOW, max(1, round(L / 2.7)), 5.6, 7, flat=True, seed=40 + i)
    with k.use("roof"):
        k.flat([(-48.8, -43.6), (xw, -43.6), (xw, -23.15), (-48.8, -23.15)], HIGH - 0.02)
        k.flat([(xe, -43.3), (48.5, -43.3), (48.5, -23.3), (xe, -23.3)], HIGH - 0.02)
        k.flat([(-30.6, -23.15), (xw, -23.15), (-16.15, 24.3), (-12.95, 24.3), (-12.9, 41.8), (-23.2, 43.2), (-23.4, 36.1), (-31.6, 36.1), (-31.8, 23.9), (-23.3, 23.9), (-23.3, 14.1), (-42.8, 14.1), (-42.8, -0.1), (-30.6, -0.1)], LOW - 0.02)
        k.flat([(xe, -11.4), (30.2, -11.4), (30.2, -4.3), (35.7, -0.6), (38.0, 14.1), (22.95, 14.5), (22.95, 23.6), (38.5, 23.7), (38.5, 34.8), (26.0, 34.7), (12.3, 34.4), (12.3, 24.3), (15.6, 24.3)], LOW - 0.02)
        if k.lod < 2:
            for x, y, z in ((-40, -31, HIGH), (-26, -30, HIGH), (25, -30, HIGH), (40, -32, HIGH), (-23, -10, LOW), (-23, 6, LOW), (23, 0, LOW)):
                k.box(5.0, 3.6, 2.3, x, y, z - 0.35)
    # arcades
    arcade(k, *WALKS[0], [((-48.8, -43.6), (-48.8, -43.6 + DEEP)), ((-16.15 - DEEP, 24.3), (-16.15, 24.3))])
    arcade(k, *WALKS[1], [((xe, -23.3), (xe + DEEP, -23.3)), ((48.5, -43.3 + DEEP), (48.5, -43.3))])
    arcade(k, *WALKS[2], [((15.6, 24.3), (15.6 + DEEP, 24.3)), ((xe + DEEP, -11.4), (xe, -11.4))])
    if k.lod < 2:
        for x, y in ((-47.4, -43.2), (-17.3, -43.2), (16.9, -42.9), (47.2, -42.9)):
            pole(k, x, y, HIGH - 1.0)
    sisi(k, 3.7, -35.6, 0)
    # night: light in the arch and on the front above it
    for y in (24.8, 28.9, 33.0):
        for q in (-1, 1):
            k.flood(AX + q * 6.4, y, 5.6, 16)
    for q in (-1, 1):
        k.flood(AX + q * 6.5, 20.4, 0.6, 55)
        k.flood(AX + q * 9.0, 21.0, 12.0, 14)


if __name__ == "__main__":
    s.export("madach_houses", build, rays=(48, 32, 24), e=E, n=N, front=FRONT, ground=GROUND, replaces=["w259518694", "w259518702", "w259518704", "w259518705"],
             cut=[[*a, *b[::-1]] for a, b in WALKS], pads=[([*a, *b[::-1]], 0.0) for a, b in WALKS],
             info={"name": "Madách-házak", "name_en": "Madach houses", "year": 1940, "architect": "Wälder Gyula"})
