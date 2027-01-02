"""Town houses in a row whose front to the street is made exactly and whose back is simple: what the models lobl_house, thalia_theatre, rakoczi_18 and rakoczi_23 have in common. They are the neighbours that one sees together with the
Operetta Theatre and the Urania; the rules for ordinary houses cannot show their fronts."""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

from kit import rect, arched
from landmarks import shared_group8 as s8
from landmarks import shared_known_quarter as q
from landmarks import shared_known_quarter_detail as d


def common(k, plaster="#b9ad98", tiles="#8d4f3c"):
    """Materials of the parts that nobody looks at from near."""
    k.material("yard", plaster, vary=0.1)
    k.material("tiles", tiles, pattern="tiles", size=(0.2, 0.33), vary=0.14)
    k.material("sheet", "#7d8685", rough=0.5, metal=0.2, vary=0.06)
    k.material("yardglass", "#2a3138", rough=0.1, kind="window", pattern="panes", size=(0.5, 0.8), color2="#cfcabd", line=0.07, lit=0.45)
    k.material("chimney", "#8b5546", pattern="brick", size=(0.27, 0.078), color2="#73463a", vary=0.12)


def wing(k, quad, eave, rise, z0=-1.5, hidden=(), rows=(), far=True):
    """Part of a house over four corners (x, y), counter-clockwise seen from above, first and third side along the ridge: walls, gables, two planes of roof. hidden: numbers of sides without a wall (the exact front);
    rows: heights of the sills of the yard windows on the two long sides; far: part is drawn at the farthest level too."""
    if k.lod == 2 and not far:
        return
    a, b, c, e = (np.asarray(p, float) for p in quad)
    r0, r1, top = (a + e) / 2, (b + c) / 2, eave + rise
    for i, (p, o) in enumerate(((a, b), (b, c), (c, e), (e, a))):
        if i in hidden:
            continue
        if i % 2 == 0 and rows and k.lod == 0:
            q.yard_wall(k, tuple(p), tuple(o), z0, eave, rows, 3.3, 1.1, 1.9, "yard", 0.15)
            continue
        if i % 2 == 0 and rows and k.lod == 1:                         # from the distance of level 1 flat windows do
            with k.along(tuple(p), tuple(o)) as L:
                n = max(1, round(L / 3.3))
                q.panes(k, [(L * (j + 0.5) / n, z, 1.1, 1.9) for j in range(n) for z in rows], -0.03, "yardglass")
        with k.use("yard"):
            m = r1 if i == 1 else r0
            pts = [(*p, z0), (*o, z0), (*o, eave), *([(*m, top)] if i % 2 else []), (*p, eave)]
            k.face(pts)
    with k.use("tiles"):
        q.slope(k, [(*a, eave), (*b, eave), (*r1, top), (*r0, top)]); q.slope(k, [(*c, eave), (*e, eave), (*r0, top), (*r1, top)])


def chimneys(k, places, z, h=1.7):
    """Brick chimneys with a slab and pots. places: [(x, y, length along x), ...]; z: where they leave the roof."""
    if k.lod == 2:
        return
    for x, y, w in places:
        with k.use("chimney"):
            k.box(w, 0.55, h + 0.8, x, y, z - 0.8)
            k.box(w + 0.16, 0.7, 0.12, x, y, z + h - 0.1, bottom=True)
        if k.lod == 0:
            with k.use("tiles"):
                n = max(1, round(w / 0.45))
                for i in range(n):
                    k.cylinder(0.11, 0.42, x - w / 2 + w * (i + 0.5) / n, y, z + h + 0.02, 6)


def iron_balcony(k, x0, x1, z, deep, high, slab=0.14, returns=True, posts=None, y=0.0, mat="stone", bow=0.0):
    """Slab with a railing of wrought iron before a wall. The railing is a pattern on a sheet (material "rail", a lattice with scrolls) between real bars. posts: places of stronger uprights."""
    with k.at(0, y):
        with k.use(mat):
            k.box(x1 - x0, deep, slab, (x0 + x1) / 2, -deep / 2, z - slab, bottom=True)
        o = 0.07
        line = [(x0 + o, 0.0), (x0 + o, -deep + o), (x1 - o, -deep + o), (x1 - o, 0.0)] if returns else [(x0 + o, -deep + o), (x1 - o, -deep + o)]
        if k.lod == 2:
            with k.use("iron"):
                k.face([(x0, -deep, z), (x1, -deep, z), (x1, -deep, z + high), (x0, -deep, z + high)])
            return
        with k.use("rail"):
            for a, b in zip(line[:-1], line[1:]):
                L = math.dist(a, b); n = max(1, round(L / 0.62)) * 0.62
                pts = [(*a, z + 0.06), (*b, z + 0.06), (*b, z + high - 0.03), (*a, z + high - 0.03)]; uv = [(0, 0), (n, 0), (n, high), (0, high)]
                k.face(pts, uv=uv); k.face(pts[::-1], uv=uv[::-1])
        with k.use("iron"):
            for u, v in zip(line[:-1], line[1:]):
                k.beam((*u, z + high), (*v, z + high), 0.05, 0.035)
                if k.lod == 0:
                    k.beam((*u, z + 0.07), (*v, z + 0.07), 0.03, 0.03, caps=False)
            if k.lod == 0:
                for x in posts if posts is not None else (x0 + o, x1 - o):
                    k.box(0.05, 0.05, high + 0.1, x, -deep + o, z)
                    k.sphere(0.05, x, -deep + o, z + high + 0.13, 5)


def atlas(k, x, z, h, out, side=1, mat="trim"):
    """Half figure of a bearded man with bent arms on a tapering foot that carries a balcony; h: whole height, out: how far its head stands before the wall."""
    if k.lod == 2:
        return
    with k.use(mat):
        k.box(0.42, out * 1.1, h * 0.09, x, -out * 0.5, z + h * 0.91, bottom=True)
        with k.at(x, 0, z):
            k.mesh([(-0.1, 0, 0), (0.1, 0, 0), (0.07, -0.08, 0.0), (-0.07, -0.08, 0.0), (-0.2, 0, h * 0.5), (0.2, 0, h * 0.5), (0.15, -out * 0.55, h * 0.5), (-0.15, -out * 0.55, h * 0.5)],
                   [[3, 2, 6], [3, 6, 7], [2, 1, 5], [2, 5, 6], [0, 3, 7], [0, 7, 4], [0, 2, 3], [0, 1, 2]])
        if k.lod == 0:
            for dx, dz, r, dd in ((0.0, 0.62, 0.2, 0.6), (0.0, 0.8, 0.105, 0.98), (-0.17, 0.66, 0.085, 0.62), (0.17, 0.66, 0.085, 0.62), (-0.2, 0.8, 0.07, 0.66), (0.2, 0.8, 0.07, 0.66)):
                d.boss(k, x + dx, z + h * dz, r, h * (0.15 if r > 0.15 else 0.1), out * dd, n=7)


def awning(k, x0, x1, z, deep, drop, mat, valance=0.28, y=-0.1):
    """Sun blind of cloth over a shop: slanting cloth seen from both sides, hanging edge, two arms."""
    if k.lod == 2:
        with k.use(mat):
            k.face([(x0, y - deep, z - drop), (x1, y - deep, z - drop), (x1, y, z), (x0, y, z)], uv=[(x0, 0), (x1, 0), (x1, deep), (x0, deep)])
        return
    with k.nocollide(), k.use(mat):
        low, top = z - drop, z
        pts = [(x0, y - deep, low), (x1, y - deep, low), (x1, y, top), (x0, y, top)]; uv = [(x0, 0), (x1, 0), (x1, deep), (x0, deep)]
        k.face(pts, uv=uv); k.face([(p[0], p[1], p[2] - 0.02) for p in pts[::-1]], uv=uv[::-1])
        v = [(x0, y - deep, low - valance), (x1, y - deep, low - valance), (x1, y - deep, low), (x0, y - deep, low)]; uv = [(x0, 0), (x1, 0), (x1, valance), (x0, valance)]
        k.face(v, uv=uv); k.face([(p[0], p[1] + 0.015, p[2]) for p in v[::-1]], uv=uv[::-1])
        with k.use("iron"):
            k.beam((x0, y - deep + 0.02, low), (x1, y - deep + 0.02, low), 0.05)
            if k.lod == 0:
                for x in (x0 + 0.3, x1 - 0.3):
                    k.beam((x, y, z - 0.35), (x, y - deep + 0.05, low), 0.04)


def scroll_end(k, x, z, r, s, dd=0.12, w=0.07, y=0.0, turns=420):
    """Volute that rolls in at the side s."""
    d.vine(k, d.spiral(x, z, r, r * 0.25, 90, 90 + s * turns, 12), w, dd, y, 0.6)
