"""Rózsavölgyi house, Szervita tér 5 (Béla Lajta, 1911-1912): shops and two storeys of glass below, four storeys of flats in courses of pale stone between bands of majolica above.

Sources: outline from the map (r3019294), front 21.4 m wide. Storeys and axes worked out from the photograph of Globetrotter19 (2017, 01) with the width of the front (error of the fit 3 to 8 pixels);
majolica from the detail by Fransvannes (11 June 2017, 04), shops from the photographs of 27 December 2017 (Misibacsi, 02) and 2017 (Globetrotter19, 06).
Guessed: the back and the yard, the windows of the top floor behind the railing beyond the four that the photograph shows.
Names of shops are left out: the pale bands over the shop windows and over the first floor are the places for them.

Frame: origin in the middle of the front, which lies in y = 0 and looks to -y (north-east, towards the square).
"""
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect  # noqa: E402
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

ID = "r3019294"
E, N, FRONT = 966.028, -310.414, 51.7
HALF = 10.69
WIDE = [(-10.25, -6.98), (-4.48, -1.36), (1.26, 4.54), (7.02, 10.3)]                            # large windows of the first and second floor
NARROW = [(-6.5, -5.05), (-0.8, 0.7), (5.02, 6.54)]                                            # faceted bays between them
FLATS = [(-9.35, -7.5), (-3.8, -1.75), (1.95, 4.15), (7.6, 9.8)]                                # windows of the four upper storeys
ROWS = [(15.52, 17.2), (19.5, 21.4), (23.68, 25.5)]
BANDS = [17.52, 19.2, 21.66, 23.4]
RED, TOP, ROOF = 14.5, 26.05, 31.0                                                              # lower and upper cornice of majolica, roof
BACK = 1.0                                                                                      # the top floor stands back


def materials(k):
    k.material("pale", "#c3bebb", pattern="brick", size=(0.42, 0.085), line=0.007, color2="#9c9694", vary=0.12)
    k.material("majolica", "#62403b", rough=0.35, pattern="planks", size=(0.31, 6.0), line=0.1, color2="#c2b292", vary=0.1)
    k.material("folk", "#65403b", rough=0.35, pattern="paving", size=(0.72, 0.66), line=0.17, color2="#cbbb9a", vary=0.1)
    k.material("under", "#54302e", rough=0.4, pattern="paving", size=(0.9, 0.55), line=0.14, color2="#8d7f6c", vary=0.1)
    k.material("stone", "#a9a59b", vary=0.12)
    k.material("panel", "#98a09d", rough=0.55, vary=0.05)
    k.material("board", "#c9c6b6", rough=0.6, vary=0.04)
    k.material("metal", "#3b4a45", rough=0.5, metal=0.35, vary=0.1)
    k.material("bronze", "#4a3a2e", rough=0.4, metal=0.45, vary=0.1)
    k.material("tall", "#4c5a5e", rough=0.09, kind="window", pattern="panes", size=(0.65, 6.0), color2="#dcd9cf", line=0.07, lit=0.5)
    k.material("cross", "#46545a", rough=0.09, kind="window", pattern="panes", size=(0.65, 0.95), color2="#dcd9cf", line=0.07, lit=0.45)
    k.material("small", "#4a585d", rough=0.09, kind="window", pattern="panes", size=(0.47, 0.57), color2="#dfdcd3", line=0.055, lit=0.5)
    k.material("flat", "#414c52", rough=0.1, kind="window", pattern="panes", size=(0.5, 6.0), color2="#d9d5ca", line=0.08, lit=0.4)
    k.material("shop", "#2b2d2c", rough=0.08, kind="window", pattern="panes", size=(3.4, 2.3), color2="#4a3a2e", line=0.07, lit=1.0)
    k.material("door", "#26282a", rough=0.15, kind="window", pattern="panes", size=(0.6, 2.4), color2="#3c3026", line=0.09, lit=0.9)
    k.material("canopy", "#a9b4b6", rough=0.25, metal=0.3, pattern="paving", size=(0.2, 0.17), line=0.045, color2="#3f4a52", vary=0.16)
    k.material("iron", "#26292c", rough=0.55, metal=0.4)
    k.material("bars", "#26292c", rough=0.55, metal=0.4, pattern="lattice", size=(0.17, 1.5), line=0.028)
    k.material("fire", "#8e6652", pattern="brick", size=(0.29, 0.08), line=0.01, vary=0.16)
    k.material("wall", "#c6beaf", vary=0.1)
    k.material("roof", "#a3a7a8", rough=0.75, vary=0.14)
    k.material("cream", "#c9bb9d", rough=0.35, vary=0.08)
    k.material("white", "#d9d6cc", rough=0.6, vary=0.04)
    k.material("plinth", "#4b3c33", rough=0.45, metal=0.3, pattern="planks", size=(0.14, 2.0), line=0.03, color2="#2c231d", vary=0.08)


def facet(k, a, b, z0, z1, mat, d=0.36):
    """Narrow bay with three faces between two pillars."""
    s = (b - a) * 0.2
    plan = [(a, 0.0), (a + s, -d), (b - s, -d), (b, 0.0)]
    lit = k.rng.random()
    with k.use(mat):
        for (ax, ay), (bx, by) in zip(plan[:-1], plan[1:]):
            L = float(np.hypot(bx - ax, by - ay))
            k.mesh([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [L, 0], [L, z1 - z0], [0, z1 - z0]], aux=lit)
    with k.use("stone"):
        k.flat(plan, z0, up=False); k.flat(plan, z1)


def glazed(k, z0, z1, mats):
    """One of the two storeys of large windows. mats: material of each of the four wide windows."""
    if k.lod == 2:
        with k.use("tall"):
            for a, b in WIDE:
                v.plane(k, s8.box_poly(a, z0, b, z1), -0.03, (a, z0), k.rng.random())
        return
    y = 0.22 if not k.lod else -0.03
    with k.use("stone"):
        v.plane(k, s8.box_poly(-HALF, z0 - 0.25, HALF, z1 + 0.15).difference(Polygon()) if k.lod else s8.box_poly(-HALF, z0 - 0.25, HALF, z0), 0)
        if not k.lod:
            v.plane(k, s8.box_poly(-HALF, z1, HALF, z1 + 0.15), 0)
            solid = [(-HALF, WIDE[0][0])] + [(WIDE[0][1], NARROW[0][0]), (NARROW[0][1], WIDE[1][0]), (WIDE[1][1], NARROW[1][0]), (NARROW[1][1], WIDE[2][0]), (WIDE[2][1], NARROW[2][0]), (NARROW[2][1], WIDE[3][0])] + [(WIDE[3][1], HALF)]
            for i, (a, b) in enumerate(solid):
                if 0 < i < len(solid) - 1:                          # round pillars
                    r = (b - a) / 2
                    k.lathe([(r, z0 - 0.15), (r, z1)], 10, (a + b) / 2, 0.05, a0=-190, a1=10, crease=60)
                else:
                    s8.block(k, a, b, z0, z1, 0.0)
            for a, b in WIDE:                                       # sill, sides and head of the recess
                k.face([(a, 0, z0), (b, 0, z0), (b, y, z0), (a, y, z0)]); k.face([(a, 0, z1), (a, y, z1), (b, y, z1), (b, 0, z1)])
                k.face([(a, 0, z0), (a, y, z0), (a, y, z1), (a, 0, z1)]); k.face([(b, 0, z0), (b, 0, z1), (b, y, z1), (b, y, z0)])
            with k.use("white"):
                for a, b in WIDE:                                   # white posts between the panes
                    for i in range(6):
                        k.box(0.08, 0.1, z1 - z0, a + 0.04 + (b - a - 0.08) * i / 5, y - 0.05, z0, top=False)
                    k.box(b - a, 0.1, 0.08, (a + b) / 2, y - 0.05, z1 - 0.08, bottom=True)
    for (a, b), m in zip(WIDE, mats):
        with k.use(m):
            v.plane(k, s8.box_poly(a, z0, b, z1), y, (a, z0), k.rng.random())
    for a, b in NARROW:
        facet(k, a, b, z0, z1, "small")


def shops(k):
    """Ground floor: pharmacy, entrance of the house, music shop; curved canopies of metal and glass over the three doors."""
    with k.use("plinth"):
        for a, b in ((-10.4, -7.5), (-5.4, -1.75), (1.2, 4.95), (6.55, 10.45)):
            s8.block(k, a, b, 0.0, 0.55, 0.1) if k.lod < 2 else None
    with k.use("bronze"):
        v.plane(k, s8.box_poly(-HALF, v.FOOT, HALF, 5.85), 0.02)
    groups = [(-10.4, -1.75, -6.45, "panel"), (1.2, 10.45, 5.75, "board")]
    for a, b, door, board in groups:
        with k.use(board):
            s8.block(k, a, b, 4.85, 5.62, 0.16) if k.lod < 2 else v.plane(k, s8.box_poly(a, 4.85, b, 5.62), -0.03)
        for p, q in ((a, door - 0.8), (door + 0.8, b)):
            with k.use("shop"):
                v.plane(k, s8.box_poly(p + 0.12, 0.55, q - 0.12, 4.8), -0.03, (p + 0.12, 0.42), k.rng.random())
            if not k.lod:
                with k.use("bronze"):
                    for x in (p + 0.06, q - 0.06):
                        k.box(0.12, 0.14, 4.3, x, -0.07, 0.55, top=False)
                    k.box(q - p, 0.12, 0.1, (p + q) / 2, -0.07, 2.75, bottom=True)
        entrance(k, door, 0.78, 3.35 if board == "panel" else 3.0, 4.75)
    with k.use("panel"):
        v.plane(k, s8.box_poly(-1.6, 4.6, 1.05, 5.7), -0.03)
    entrance(k, -0.28, 1.2, 3.3, 4.3)
    with k.use("metal"):
        s8.block(k, -HALF, HALF, 5.72, 5.95, 0.34) if k.lod < 2 else None


def entrance(k, x, w, z0, z1):
    """Door between two quarter-round posts under a curved canopy."""
    with k.use("door"):
        v.plane(k, s8.box_poly(x - w * 0.62, 0.05, x + w * 0.62, z0), -0.035, (x - w * 0.62, 0.05), k.rng.random())
    if k.lod == 2:
        return
    t = np.linspace(0, np.pi, 9 if not k.lod else 5)
    plan = [(x + w * 1.05 * np.cos(q), -0.62 * np.sin(q)) for q in t]
    with k.use("canopy"):
        run = 0.0
        for p, q in zip(plan[::-1][:-1], plan[::-1][1:]):
            L = float(np.hypot(q[0] - p[0], q[1] - p[1]))
            k.mesh([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], [[0, 1, 2], [0, 2, 3]], uv=[[run, 0], [run + L, 0], [run + L, z1 - z0], [run, z1 - z0]])
            run += L
    with k.use("bronze"):
        k.flat(plan[::-1], z1); k.flat(plan[::-1], z0, up=False)
        if not k.lod:
            for s in (-1, 1):
                k.lathe([(0.2, 0.05), (0.2, z0)], 8, x + s * w * 0.8, -0.02, crease=60)
            k.lamp(x, -0.9, z0 - 0.2, 4)


def flats(k):
    """Upper storeys: courses of pale stone, broad windows of four panes, two bands of majolica to each storey, projecting cornices."""
    ops = [rect((a + b) / 2, z0, b - a, z1 - z0) for z0, z1 in ROWS for a, b in FLATS]
    with k.use("pale"):
        v.wall(k, 2 * HALF, TOP + 0.2 - RED, ops, 0.2, -HALF, RED, glass="flat")
    if k.lod < 2:
        with k.use("majolica"):
            for z in BANDS:
                s8.strip(k, 2 * HALF, 0, z, 0.24, 0.14, ((0, 0), (1, 0.12), (1, 0.88), (0, 1)))
            s8.strip(k, 2 * HALF, 0, 25.62, 0.22, 0.12, ((0, 0), (1, 0.12), (1, 0.88), (0, 1)))
        if not k.lod:
            with k.use("white"):
                for z0, z1 in ROWS:                                 # white posts and a bar across the lower part of the windows
                    for a, b in FLATS:
                        k.box(b - a, 0.05, 0.05, (a + b) / 2, 0.05, z0 + 0.62, bottom=True)
                        for i in range(1, 4):
                            k.box(0.09, 0.08, z1 - z0, a + (b - a) * i / 4, 0.16, z0, top=False)
    # cornice over the shops and the glazed storeys
    ledge(k, RED, 0.72, 0.62, "folk", 0.3)
    ledge(k, TOP + 0.35, 0.85, 1.05, "folk", 0.0)
    # railing and top floor
    z = TOP + 1.22
    with k.use("roof"):
        k.flat(s8.box_poly(-HALF, -1.05 if k.lod < 2 else -0.1, HALF, BACK), z)
    v.rail(k, [(-HALF + 0.05, 0.6), (-HALF + 0.05, -0.98), (HALF - 0.05, -0.98), (HALF - 0.05, 0.6)], 1.45, z, "bars", "iron", 0.06)
    if not k.lod:
        with k.use("iron"), k.nocollide():                          # club-shaped bars between the plain ones
            for x in v.spread(-HALF, HALF, 24):
                k.frustum([(x - 0.045, -1.03), (x + 0.045, -1.03), (x + 0.045, -0.94), (x - 0.045, -0.94)], 0.75, 0.4, z + 0.7)
    tops = [rect(x, z + 0.35, w, 2.1) for x, w in ((-8.45, 1.7), (-3.0, 1.7), (-0.6, 1.5), (1.4, 1.5), (4.3, 1.7), (8.6, 1.9))]
    with k.at(0, BACK), k.use("pale"):
        v.wall(k, 2 * HALF + 0.16, ROOF - z, tops, 0.15, -HALF, z, glass="flat")
        with k.use("board"):
            s8.strip(k, 2 * HALF, 0, ROOF - 0.16, 0.2, 0.18) if k.lod < 2 else None


def ledge(k, z, h, d, mat, slope):
    """Projecting band of majolica: patterned underside that rises outwards, patterned front."""
    if k.lod == 2:
        with k.use("majolica"):
            v.plane(k, s8.box_poly(-HALF, z - 0.3, HALF, z + h), -0.1)
        return
    a, b = -HALF, HALF
    zl = z - 0.35
    with k.use("under"):
        k.mesh([(a, 0, zl), (b, 0, zl), (b, -d, z), (a, -d, z)], [[0, 1, 2], [0, 2, 3]], uv=[[a, 0], [b, 0], [b, d + 0.1], [a, d + 0.1]])
    with k.use(mat):
        k.mesh([(a, -d, z), (b, -d, z), (b, -d, z + h), (a, -d, z + h)], [[0, 1, 2], [0, 2, 3]], uv=[[a, 0], [b, 0], [b, h], [a, h]])
    if not k.lod:                                                   # squares and leaves in turn, as on the glazed tiles
        q = 0.34 * h
        for i, x in enumerate(v.spread(a, b, 28 if h > 0.65 else 36)):
            with k.use("cream"):
                v.plane(k, s8.box_poly(x - q, z + h / 2 - q, x + q, z + h / 2 + q) if i % 2 else [(x - q * 0.9, z + h * 0.2), (x + q * 0.9, z + h * 0.2), (x + q * 0.25, z + h * 0.82), (x - q * 0.25, z + h * 0.82)], -d - 0.012)
            if i % 2:
                with k.use(mat):
                    v.plane(k, s8.box_poly(x - q * 0.62, z + h / 2 - q * 0.62, x + q * 0.62, z + h / 2 + q * 0.62), -d - 0.02)
    with k.use("majolica"):
        k.face([(a, 0, zl), (a, -d, z), (a, -d, z + h), (a, 0, z + h)]); k.face([(b, 0, zl), (b, 0, z + h), (b, -d, z + h), (b, -d, z)])
    with k.use("metal"):
        k.face([(a, -d - 0.03, z + h), (b, -d - 0.03, z + h), (b, 0, z + h + slope), (a, 0, z + h + slope)])
        k.face([(a, -d - 0.03, z + h - 0.08), (b, -d - 0.03, z + h - 0.08), (b, -d - 0.03, z + h), (a, -d - 0.03, z + h)])


def body(k, plan):
    c = [tuple(q) for q in np.asarray(plan.exterior.coords)[:-1]]
    c = [(x, y) for x, y in c]
    i0 = min(range(len(c)), key=lambda i: c[i][1] + c[(i + 1) % len(c)][1])
    yards = [list(r.coords)[:-1] for r in plan.interiors] if k.lod < 2 else []
    top = Polygon(c)
    for i in range(len(c)):
        if i == i0:
            continue
        p, q = np.array(c[i]), np.array(c[(i + 1) % len(c)])
        L = float(np.linalg.norm(q - p))
        side = i == (i0 + 1) % len(c) or i == (i0 - 1) % len(c)
        if side:                                                    # the wall steps down where the top floor stands back
            t = TOP + 1.3
            with k.along(p, q), k.use("fire"):
                v.plane(k, [(0, v.FOOT), (L, v.FOOT), (L, ROOF), (BACK, ROOF), (BACK, t), (0, t)] if i == (i0 + 1) % len(c) else [(0, v.FOOT), (L, v.FOOT), (L, t), (L - BACK, t), (L - BACK, ROOF), (0, ROOF)])
            continue
        v.plain(k, p, q, ROOF, max(0, round(L / 3.2)), (1.5, 5.5, 9.5, 13.5, 17.5, 21.5), mat="wall", glass="flat")
    ring = Polygon(c).intersection(s8.box_poly(-40, BACK, 40, 80))
    g = ring
    for y in yards:
        g = g.difference(Polygon(y))
    with k.use("roof"):
        k.flat(g, ROOF)
    if k.lod < 2:
        for y in yards:
            v.yard(k, y, ROOF, (1.5, 5.5, 9.5, 13.5, 17.5, 21.5), 3.0, "wall", glass="flat")
            with k.use("roof"):
                k.flat(y, 0.0)
        v.chimneys(k, [(-7.5, 9.0), (8.2, 12.0, 90), (2.0, 5.0)], ROOF, 1.5, 0.7, 1.8, "fire")
        with k.use("wall"):
            k.box(4.5, 3.6, 2.2, -5.0, 19.0, ROOF)
    return top


def yard_outline():
    from kit.site import _osm
    import shapely
    s = v.Site(E, N, FRONT)
    b, _ = _osm()
    g = next(x["geom"] for x in b if x["id"] == ID)
    p = max(shapely.get_parts(s.local(g)), key=lambda q: q.area)
    return shapely.geometry.polygon.orient(p.simplify(0.05))


def build(k):
    materials(k)
    s8.coarse(k, 0.4)
    shops(k)
    with k.use("panel"):
        v.plane(k, s8.box_poly(-HALF, 9.1, HALF, 10.3), -0.0)
        v.plane(k, s8.box_poly(-HALF, 13.4, HALF, RED), -0.0)
    if k.lod == 2:
        with k.use("stone"):
            v.plane(k, s8.box_poly(-HALF, 5.8, HALF, 9.1)); v.plane(k, s8.box_poly(-HALF, 10.3, HALF, 13.4))
    else:
        with k.use("board"):
            s8.block(k, -8.1, 8.1, 9.35, 10.2, 0.08)
        with k.use("metal"):
            s8.block(k, -HALF, HALF, 10.25, 10.42, 0.2)
    glazed(k, 6.1, 9.0, ("tall", "tall", "tall", "tall"))
    glazed(k, 10.5, 13.3, ("cross", "cross", "tall", "tall"))
    flats(k)
    body(k, yard_outline())


if __name__ == "__main__":
    v.main("rozsavolgyi_house", build, sys.argv, e=E, n=N, front=FRONT, replaces=[ID],
           info={"name": "Rózsavölgyi-ház", "name_en": "Rózsavölgyi house", "year": 1912, "architect": "Béla Lajta"})
