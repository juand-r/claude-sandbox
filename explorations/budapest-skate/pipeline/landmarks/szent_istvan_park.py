"""Dunapark house at Szent Istvan park and Pozsonyi ut (Bela Hofstatter and Ferenc Domany, 1935-1936), with its cafe at the corner.

Origin: middle of the building's box; -y looks to the park and the Danube, +x to the southern arm of the square, +y to Pozsonyi ut; z = 0 is the terrain at the origin.
Dimensions
  outline    OpenStreetMap r1974696, 50.8 x 28.8 m, with its inner yard; the neighbour stands at the left end
  height     24 m, 7 to 8 storeys (reference, from photographs); here a ground floor of 5.2 m and six storeys of 3.05 m
  front      photograph 03: stone plates, blocks that stand forward with one wide window a storey, recesses with rounded glazed staircases, rounded balconies that wind round the corner
Guessed: the rhythm of blocks and recesses along the 50 m (only one end is seen in the photograph), the ground floor and the side to Pozsonyi ut, the roof.
The park itself (r3217143, pergola, beds, figures) belongs to the ground of the city and is not part of this model.

    python landmarks/szent_istvan_park.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect
from kit.kit import preview
from landmarks import shared_group8 as s8

E, N, FRONT = 863.53, 2371.52, 291.2
A, B, C, D = (-25.4, -14.3), (24.3, -14.4), (25.4, 14.4), (-24.9, 12.9)          # corners: left front, right front, right back, left back
LEFT = [D, (-25.1, 5.8), (-17.2, 6.0), (-16.9, -1.5), (-25.2, -1.7), A]
YARD = [(10.7, -5.0), (-4.5, -5.5), (-4.7, 3.5), (10.4, 4.0)]
G, ST, NS = 5.2, 3.05, 6                       # ground floor, storey, number of upper storeys
TOP = G + ST * NS                              # 23.5
BACK, DEEP = 0.55, 2.7                         # corner parts stand back, recesses for the stairs
ROUND = 1.3                                    # radius of the corners
FOOT = -2.2
# pieces of the three fronts: length, kind (block, recess, corner)
FRONTS = {
    (A, B): ((6.4, "b"), (6.8, "r"), (6.4, "b"), (6.8, "r"), (6.4, "b"), (6.8, "r"), (4.7, "b"), (None, "c")),
    (B, C): ((6.6, "c"), (4.8, "b"), (6.0, "r"), (4.8, "b"), (None, "c")),
    (C, D): ((5.6, "c"), (4.7, "b"), (6.8, "r"), (6.4, "b"), (6.8, "r"), (6.4, "b"), (6.8, "r"), (None, "b")),
}


def materials(k):
    k.material("wall", "#dcd2bd", pattern="ashlar", size=(1.35, 0.76), color2="#ab9f88", vary=0.045, line=0.008)
    k.material("plinth", "#b9ae9b", pattern="ashlar", size=(1.1, 0.7), color2="#8a8070", vary=0.07, line=0.01)
    k.material("trim", "#d8cfbc", vary=0.06)
    k.material("teeth", "#d8cfbc", pattern="ashlar", size=(0.3, 1.2), color2="#6f6656", vary=0.02, line=0.13)
    k.material("plaster", "#cfc5ae", vary=0.09)
    k.material("glass", "#262b2f", rough=0.1, kind="window", pattern="panes", size=(0.98, 1.72), color2="#e6e3da", line=0.09, lit=0.6)
    k.material("shop", "#2a2d2e", rough=0.08, kind="window", pattern="panes", size=(1.3, 3.9), color2="#4a3428", line=0.08, lit=0.95)
    k.material("bow", "#2b3033", rough=0.1, kind="window", pattern="panes", size=(0.8, 2.6), color2="#4a332c", line=0.1, lit=0.8)
    k.material("door", "#4a3224", rough=0.4, pattern="panes", size=(0.8, 2.4), color2="#2c1d15", line=0.08)
    k.material("shutter", "#c9c4b8", rough=0.7, pattern="planks", size=(3.0, 0.055), color2="#908a7d", vary=0.03, line=0.008)
    k.material("iron", "#3c4044", rough=0.5, metal=0.3, vary=0.05)
    k.material("bars", "#3c4044", rough=0.5, pattern="lattice", size=(0.115, 1.0), line=0.022)
    k.material("flat", "#8b8984", rough=0.95, vary=0.1)
    k.material("canopy", "#c7bda9", vary=0.05)
    k.material("sign", "#ffd9a0", kind="light", lit=0.9)
    k.material("lamp", "#fff0d2", kind="light", lit=1.0)


def pieces(p, q):
    """[(from, to, set back, kind)] along the front from p to q."""
    L = math.dist(p, q)
    parts, s = FRONTS[p, q], 0.0
    rest = L - sum(a for a, _ in parts if a)
    out = []
    for a, kind in parts:
        a = a or rest
        out.append((s, s + a, {"b": 0.0, "r": DEEP, "c": BACK}[kind], kind))
        s += a
    return out


def plan(p, q, s, d):
    u = np.subtract(q, p) / math.dist(p, q)
    return (p[0] + u[0] * s - u[1] * d, p[1] + u[1] * s + u[0] * d)


def footprint():
    """Outline of the upper storeys with recesses and rounded corners."""
    g = Polygon([A, B, C, *LEFT[:-1]])
    for p, q in FRONTS:
        L = math.dist(p, q)
        for a, b, d, kind in pieces(p, q):
            if d:
                g = g.difference(Polygon([plan(p, q, a if a > 0 else -1, -1), plan(p, q, b if b < L else L + 1, -1), plan(p, q, b if b < L else L + 1, d), plan(p, q, a if a > 0 else -1, d)]))
    return g


def corner_arc(k, prev, at, nxt, n):
    """Rounded corner between two fronts that both stand back by BACK. -> points from the first to the second front"""
    a = plan(prev, at, math.dist(prev, at) - BACK, BACK)
    u, v = np.subtract(prev, at) / math.dist(prev, at), np.subtract(nxt, at) / math.dist(at, nxt)
    c = np.array(a) + (u + v) * ROUND
    t0 = math.atan2(*(-v)[::-1])
    arc = [tuple(c + ROUND * np.array([math.cos(t0 + t), math.sin(t0 + t)])) for t in np.linspace(0, math.pi / 2, k.seg(n, 3) + 1)]
    return [plan(prev, at, math.dist(prev, at) - BACK - ROUND, BACK), *arc[1:-1], plan(at, nxt, BACK + ROUND, BACK)]        # the ends meet the walls exactly


def front(k, p, q):
    parts = pieces(p, q)
    with k.along(p, q) as L:
        for i, (a, b, d, kind) in enumerate(parts):
            x0 = BACK + ROUND if kind == "c" and a == 0 else a
            x1 = L - BACK - ROUND if kind == "c" and b > L - 0.01 else b
            c = (a + b) / 2
            storey = [G + ST * j for j in range(NS)]
            with k.at(0, d):
                if kind == "b":
                    w = min(4.05, b - a - 1.2)
                    ops, low = [rect(c, z + 0.95, w, 1.72) for z in storey], [rect(c, 0.75, b - a - 1.1, 3.9)]
                elif kind == "c":
                    door = (x0 + 1.5) if a == 0 else (x1 - 1.5)
                    ops, low = [rect(door, z + 0.12, 2.4, 2.45) for z in storey] , [rect((x0 + x1) / 2, 0.75, x1 - x0 - 0.5, 3.9)]
                    if x1 - x0 > 4.4:
                        ops += [rect(x1 - 0.95 if a == 0 else x0 + 0.95, z + 0.95, 1.1, 1.6) for z in storey]
                else:
                    ops = [rect(x, z + 1.0, 0.75, 1.5) for z in storey for x in (a + 0.85, b - 0.85)] if k.lod < 2 else []
                    low = [rect(c, 0.42 if p != C else -0.35, 2.3, 3.2 if p != C else 3.9, "door"), rect(a + 1.1, 1.2, 1.0, 2.6), rect(b - 1.1, 1.2, 1.0, 2.6)]
                with k.use("plinth" if kind != "r" else "wall"):
                    k.wall(x1 - x0, G - FOOT, low, 0.35, x0, FOOT, glass="shop")
                with k.use("wall"):
                    k.wall(x1 - x0, TOP - G, ops, 0.22, x0, G)
                if kind != "r" and k.lod < 2:
                    with k.use("trim"):
                        for (o, *_) in ops:
                            ox0, oz0, ox1, _z = o.bounds
                            if ox1 - ox0 > 3:
                                k.box(ox1 - ox0 + 0.16, 0.2, 0.09, (ox0 + ox1) / 2, -0.02, oz0 - 0.09, bottom=True)
                if kind == "b" and k.lod < 2:                                                      # roller shutters, some of them half down
                    with k.use("shutter"):
                        for j, (o, *_) in enumerate(ops):
                            ox0, oz0, ox1, oz1 = o.bounds
                            m = (ox0 + ox1) / 2
                            for s in (0, 1):
                                h = (0.22, 0.9, 0.22, 1.3, 0.55, 0.22, 1.66)[(j * 3 + i * 5 + s * 2) % 7]
                                k.box(m - ox0 - 0.06, 0.05, h, (ox0 + m if s == 0 else m + ox1) / 2, 0.1, oz1 - h, bottom=True)
                if kind == "r":
                    bow(k, c, storey)
            if i:                                                                                   # side walls where the depth changes
                e = parts[i - 1][2]
                if e != d:
                    with k.use("wall"):
                        k.face([[a, e, FOOT], [a, d, FOOT], [a, d, TOP], [a, e, TOP]])
        with k.use("canopy"):                                                                       # thin roof over the ground floor
            k.box(L + (1.0 if q != D else 0), 1.0, 0.2, L / 2, -0.35, G - 0.32, bottom=True)
        for a, b, d, kind in parts:
            if kind == "r":
                k.lamp((a + b) / 2, -0.9, G - 0.6, 12)
                with k.use("lamp"):
                    k.box(0.5, 0.5, 0.06, (a + b) / 2, -0.45, G - 0.38, bottom=True)
                with k.use("plinth"):
                    for j in range(2):
                        k.box(3.0, DEEP + 0.3 - 0.32 * j, 0.15 + 0.15 * j + 1.8, (a + b) / 2, DEEP / 2 + 0.16 * j, -1.8 if p != C else -2.5)


def bow(k, c, storey):
    """Rounded staircase: a drum of glass and bands of stone that stands out of the back wall of the recess."""
    r, n = 1.75, k.seg(12, 5)
    turn = dict(a0=180, a1=360, x=c, y=0.0)
    if k.lod == 2:                                                 # one dark drum with its top
        with k.use("bow"):
            k.lathe([(r, storey[0]), (r, TOP)], 4, **turn)
        with k.use("trim"):
            k.lathe([(r, TOP), (0, TOP)], 4, **turn)
        return
    for z in storey:
        with k.use("trim"):
            k.lathe([(r, z - 0.32), (r + 0.06, z - 0.3), (r + 0.06, z + 0.34), (r - 0.06, z + 0.36)], n, **turn)
        with k.use("bow"):
            k.lathe([(r - 0.07, z + 0.3), (r - 0.07, z + ST - 0.3)], n, **turn)
        if k.lod < 2:
            with k.use("trim"):
                for i in range(1, 6):
                    t = math.pi + math.pi * i / 6
                    k.beam((c + r * math.cos(t), r * math.sin(t), z + 0.3), (c + r * math.cos(t), r * math.sin(t), z + ST - 0.3), 0.13, 0.13, up=(math.cos(t), math.sin(t), 0), caps=False)
    with k.use("trim"):
        z = storey[-1] + ST
        k.lathe([(r - 0.06, z - 0.32), (r + 0.1, z - 0.3), (r + 0.2, z - 0.05), (r + 0.2, z + 0.12), (0, z + 0.2)], n, **turn)
        k.lathe([(0, storey[0] - 0.36), (r, storey[0] - 0.32)], n, **turn)


def balconies(k, prev, at, nxt, arm0, arm1):
    """Six rounded balconies round a corner; arm0, arm1: how far they reach along both fronts."""
    a, c, b = plan(prev, at, math.dist(prev, at) - arm0, BACK), plan(prev, at, math.dist(prev, at) - BACK, BACK), plan(at, nxt, arm1, BACK)
    line = LineString([a, *corner_arc(k, prev, at, nxt, 6), b])
    house = footprint()
    round_corner = Polygon([*corner_arc(k, prev, at, nxt, 6), plan(at, nxt, 8, BACK), plan(prev, at, math.dist(prev, at) - 8, BACK)])
    slab = line.buffer(1.55, quad_segs=k.seg(7, 2)).difference(house.difference(Polygon(square(c, 2.0)))).difference(round_corner).difference(Polygon([a, c, b]).buffer(-0.02))
    slab = max(getattr(slab, "geoms", [slab]), key=lambda g: g.area).simplify(0.02)
    outer = slab.exterior.difference(house.buffer(0.12)).difference(round_corner.buffer(0.12))
    edge = max(getattr(outer, "geoms", [outer]), key=lambda g: g.length)
    if edge.geom_type != "LineString":
        raise ValueError("the edge of the balcony is not one line")
    p = np.asarray(edge.coords)
    way, out = p[-1] - p[0], np.array(at) - p[0]
    if way[0] * out[1] - way[1] * out[0] > 0:                                                    # outside on the right of the way, as for k.along
        p = p[::-1]
    for j in range(NS):
        z = G + ST * j
        with k.use("trim"):
            k.prism(slab, z - 0.14, z + 0.06, bottom=True)
        q = np.asarray(LineString(p).simplify(0.01 if k.lod == 0 else 0.1).coords)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        with k.use("bars"):
            for i in range(len(q) - 1):
                v = [[*q[i], z + 0.1], [*q[i + 1], z + 0.1], [*q[i + 1], z + 1.0], [*q[i], z + 1.0]]
                uv = [[s[i], 0], [s[i + 1], 0], [s[i + 1], 0.01], [s[i], 0.01]]
                k.face(v, uv=uv)
                e = np.array([q[i + 1][1] - q[i][1], q[i][0] - q[i + 1][0], 0]) / max(s[i + 1] - s[i], 1e-6) * 0.012
                k.face((np.array(v) - e)[::-1], uv=uv[::-1])
        if k.lod < 2:
            with k.use("iron"):
                k.tube([(*r, z + 1.0) for r in q], 0.03, 4)


def square(c, r):
    return [(c[0] - r, c[1] - r), (c[0] + r, c[1] - r), (c[0] + r, c[1] + r), (c[0] - r, c[1] + r)]


def build(k):
    materials(k)
    for p, q in FRONTS:
        front(k, p, q)
    for prev, at, nxt in ((A, B, C), (B, C, D)):
        arc = corner_arc(k, prev, at, nxt, 6)
        with k.use("plinth"):
            k.sweep([(0, FOOT), (0, 0.75), (-0.06, 0.75)], arc, caps=False); k.sweep([(-0.06, 4.65), (0, 4.65), (0, G)], arc, caps=False)
        with k.use("shop"):
            k.sweep([(-0.05, 0.75), (-0.05, 4.65)], arc)
        with k.use("wall"):
            k.sweep([(0, G), (0, TOP)], arc)
        with k.use("trim"):
            k.flat(Polygon([*arc, plan(prev, at, math.dist(prev, at) - BACK, BACK)]).buffer(0.02), TOP - 0.01, up=False)      # underside of the roof beyond the rounded wall
            for x, y in (arc[0], arc[-1]):
                k.box(0.2, 0.2, 3.95, x, y, 0.72)
    # walls to the neighbour and in the yards
    yards = [(p, q) for p, q in zip(LEFT[:-1], LEFT[1:])]
    c = YARD if Polygon(YARD).exterior.is_ccw is False else YARD[::-1]
    yards += list(zip(c, c[1:] + c[:1]))
    for i, (p, q) in enumerate(yards):
        with k.along(p, q) as L, k.use("plaster"):
            blind = i in (0, 4)
            n = max(1, round(L / 3.4))
            k.wall(L, TOP - FOOT, [] if blind or k.lod == 2 else [rect(L * (j + 0.5) / n, G + ST * f + 0.95, 1.2, 1.5) for j in range(n) for f in range(NS)], 0.15, 0, FOOT)
    house = footprint()
    # roof
    with k.use("flat"):
        k.flat(house.difference(Polygon(YARD)), TOP + 0.32)
        k.flat(Polygon(YARD), 0.3)
    ring = [tuple(r) for r in Polygon(house.exterior).simplify(0.01).exterior.coords[:-1]]
    if not Polygon(ring).exterior.is_ccw:
        ring = ring[::-1]
    with k.use("trim"):
        k.sweep([(0, 0), (0.1, 0.05), (0.14, 0.16), (0.5, 0.2), (0.55, 0.38), (-0.3, 0.42), (-0.3, 0.3)], ring, closed=True, z=TOP - 0.02)
        k.sweep([(0.25, TOP + 0.3), (0.25, TOP + 0.6), (-0.05, TOP + 0.6), (-0.05, TOP)], [tuple(r) for r in Polygon(YARD[::-1] if Polygon(YARD).exterior.is_ccw is False else YARD).exterior.coords[:-1]], closed=True)
    if k.lod == 0:                                                                               # row of teeth under the edge of the roof
        with k.use("teeth"):
            k.sweep([(0.05, 0), (0.05, 0.16)], ring, closed=True, z=TOP - 0.18)
    with k.use("plaster"):                                                                       # lift houses, chimneys, set-back flat on the roof
        k.prism(s8._rect((13.0, -9.0, 20.5, 8.5)), TOP + 0.3, TOP + 3.1, top=False)
        for x in (-19.5, -6.5, 6.5):
            k.box(3.6, 3.0, 2.4, x, -8.6, TOP + 0.3)
            k.box(1.6, 0.7, 1.9, x + 1.0, 8.6, TOP + 0.3); k.box(1.0, 0.6, 1.5, x - 3.2, -7.2, TOP + 0.3)
    with k.use("trim"):
        k.sweep([(0, 0), (0.45, 0.05), (0.45, 0.25), (-0.1, 0.28)], s8._rect((13.0, -9.0, 20.5, 8.5)), closed=True, z=TOP + 3.0)
    with k.use("flat"):
        k.flat(s8._rect((13.0, -9.0, 20.5, 8.5)), TOP + 3.27)
    balconies(k, A, B, C, 5.2, 6.2)
    balconies(k, B, C, D, 6.2, 5.2)
    # name of the cafe on the thin roof, tables lamps
    with k.along(A, B) as L:
        with k.at(L - 9.6, -0.78, G - 0.1), k.nocollide():
            if k.lod == 0:
                with k.use("sign"):
                    for g in s8.letters("DUNAPARK", 0.62):
                        s8.relief(k, g, 0.06)
            with k.use("sign"):
                k.box(6.0, 0.03, 0.03, 0, 0, -0.06)
        for x in (L - 3, L - 8, L - 13.5):
            k.lamp(x, -1.4, G - 0.7, 14)
    with k.along(B, C) as L:
        for x in (3, L - 3):
            k.lamp(x, -1.4, G - 0.7, 14)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("szent_istvan_park", build, e=E, n=N, front=FRONT, replaces=["r1974696"], rays=(56, 32, 24),
                  info={"name": "Dunapark-ház", "name_en": "Dunapark house, Szent István park", "year": 1936, "architect": "Bela Hofstatter, Ferenc Domany"})
