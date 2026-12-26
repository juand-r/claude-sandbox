"""MOL Campus, Foster + Partners and Finta Studio, 2018 to 2022: the only tower of the city; its foot flows in a curve into a long low wing.

Origin: middle of the outline; the front looks south to the bay (compass 180), the tower stands at the west end (x = -68 to -32). z = 0 is 105.3 m.
Dimensions
  outline   OpenStreetMap w743811204 with the parts w858059511 (tower) and w858496628 (low wing): 137 x 52.3 m
  heights   Wikipedia: 143 m with the top, public terrace at 120 m
  curve     photograph 01, taken straight from the south (5.3 pixels for a metre across, 5.03 upwards at the tower): the line of the east edge and of the roof is read off it
  floors    28 white bands above each other in the same photograph, one every 4.3 m
Guessed: the north side (made like the south side), the garden on the terrace, the inner faces of the two cores.
The curve on the east side of the tower is one smooth surface without the bands in the collision model, so that one can ride from the roof of the wing up into the tower.

    python landmarks/mol_campus.py [preview picture.png]
"""
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview
from landmarks import shared_g11 as g
from landmarks.shared_ground import Ground

STEP = 4.3
TERRACE = 120.0
TOP = 143.0
FLOORS = [TERRACE - STEP * i for i in range(28)][::-1]                 # heights of the bands, the lowest 3.9
CURVE = np.array([(23.0, -11.0), (23.7, -13.6), (25, -20.4), (27, -23.8), (30, -26.4), (35, -28.0), (45, -29.0), (60, -30.0), (80, -31.1), (100, -31.9), (120, -33.6), (137, -35.6), (143, -37.4)])
ROOF = np.array([(-12, 23.0), (10, 22.3), (68.5, 18.8)])               # top of the wing, falls to the east
Y0, Y1 = -9.8, 13.5                                                    # east end of the tower

WING = [(-31.9, -9.8), (-13.0, -10.4), (-10.0, -10.8), (-7.2, -12.2), (4.5, -24.0), (6.0, -25.4), (8.0, -26.1), (64.9, -26.2), (67.4, -25.2), (68.5, -22.9), (68.5, 22.9), (67.4, 25.1), (65.5, 26.0),
        (4.2, 26.1), (1.8, 25.3), (-7.3, 16.2), (-9.5, 15.0), (-12.1, 14.5), (-31.8, 13.5)]


def materials(k):
    k.material("glass", "#5e7488", rough=0.07, kind="window", pattern="panes", size=(1.5, 4.3), color2="#8b98a1", line=0.05, vary=0.05, lit=0.4)
    k.material("band", "#c3c7c8", rough=0.45, metal=0.15, vary=0.04)
    k.material("core", "#bdbdb7", rough=0.55, metal=0.05, pattern="ashlar", size=(3.4, 4.3), color2="#8e908d", vary=0.05, line=0.03)
    k.material("slot", "#566574", rough=0.3, pattern="planks", size=(6.0, 0.43), color2="#69737b", vary=0.04, line=0.05)
    k.material("crown", "#b9c1c5", rough=0.5, metal=0.2, pattern="lattice", size=(1.5, 2.15), line=0.07, vary=0.0)
    k.material("crownglass", "#8ea2ae", rough=0.08, kind="window", vary=0.03, lit=0.25)
    k.material("steel", "#b6bbbd", rough=0.45, metal=0.3, vary=0.03)
    k.material("roof", "#8f9391", rough=0.7, pattern="ashlar", size=(2.4, 2.4), color2="#75797a", vary=0.06, line=0.02)
    k.material("paving", "#a7a49c", rough=0.9, pattern="paving", size=(1.2, 0.6), color2="#87847d", vary=0.07, line=0.012)
    k.material("green", "#4c5d33", rough=1.0, vary=0.25)
    k.material("solar", "#27303a", rough=0.2, pattern="panes", size=(1.0, 1.7), color2="#6b7379", line=0.05, vary=0.05)
    k.material("shade", "#2a2e31", rough=0.8, vary=0.04)
    k.material("glow", "#e6eef5", kind="light", lit=0.9)
    k.material("red", "#c02a20", kind="light", lit=1.0)


STEPS = (7.0, 14.0, 1000.0)                                              # width of the pieces of glass that are lit one by one, for each level


def rounded(pts, cuts, n=3):
    """Closed ring whose corners are rounded: cuts is the length cut off at each corner (0: sharp). The number of points depends on cuts only."""
    P = np.asarray(pts, float)
    out = []
    for i, c in enumerate(cuts):
        p, a, b = P[i], P[i - 1], P[(i + 1) % len(P)]
        if not c:
            out.append(p)
            continue
        u, w = p + (a - p) / np.linalg.norm(a - p) * c, p + (b - p) / np.linalg.norm(b - p) * c
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * u + 2 * t * (1 - t) * p + t * t * w)
    return np.array(out)


def tower_ring(z, out=0.0, n=3):
    """Outline of the tower at the height z, counter-clockwise from the south core over the south, east and north side; the west face with the cores is made apart."""
    x = float(np.interp(z, *CURVE.T))
    s = float(np.interp(z, [120, 143], [0, 1.6]))                       # the crown leans inwards a little
    pts = [(-61.5, -19 - out + s), (-48.4, -19 - out + s), (x + out, Y0 - out * 0.4), (x + out, Y1 + out * 0.4), (-48.8, 22.9 + out - s), (-61.5, 22.7 + out - s)]
    return rounded(pts, [0, 2.6, 1.6, 1.6, 2.6, 0], n)


def loft(k, a, za, b, zb, close=False, flip=False):
    """Faces between two lines with the same number of points; za, zb: one height or one for each point."""
    m = len(a)
    za, zb = np.broadcast_to(za, m), np.broadcast_to(zb, m)
    A, B = np.column_stack([a, za]), np.column_stack([b, zb])
    i = np.arange(m if close else m - 1)
    j = (i + 1) % m
    q = np.stack([A[i], A[j], B[j], B[i]], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([a, a[:1]]), axis=0), axis=1))])
    uv = np.stack([np.stack([s[i], za[i]], 1), np.stack([s[i + 1], za[j]], 1), np.stack([s[i + 1], zb[j]], 1), np.stack([s[i], zb[i]], 1)], 1)
    for f, t in zip(q[:, ::-1] if flip else q, uv[:, ::-1] if flip else uv):
        k.mesh(f, [[0, 1, 2], [0, 2, 3]], uv=t - (0, FLOORS[0]), aux=room_number(k))


def room_number(k):
    """Random number of a piece of glass. The game draws a curtain where fract(7.31 n + 0.13) > 0.55; these offices have none, so such numbers are not used."""
    while True:
        n = k.rng.random()
        if (7.31 * n + 0.13) % 1 < 0.5:
            return n


def rooms(k, a, za, b, zb, step):
    """Glass between two lines, cut into pieces of about `step` metres, each with its own number: it decides which of them are lit at night."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    za, zb = np.broadcast_to(za, len(a)), np.broadcast_to(zb, len(a))
    A, B = [], []
    for i in range(len(a) - 1):
        n = max(1, round(np.linalg.norm(a[i + 1] - a[i]) / step))
        for t in np.arange(n) / n:
            A.append([*(a[i] + (a[i + 1] - a[i]) * t), za[i] + (za[i + 1] - za[i]) * t]); B.append([*(b[i] + (b[i + 1] - b[i]) * t), zb[i] + (zb[i + 1] - zb[i]) * t])
    A.append([*a[-1], za[-1]]); B.append([*b[-1], zb[-1]])
    A, B = np.array(A), np.array(B)
    loft(k, A[:, :2], A[:, 2], B[:, :2], B[:, 2])


def lip(k, inner, outer, z, h=0.55, close=False):
    """White band: front, top and underside; z: its top."""
    z = np.asarray(z, float)
    with k.use("band"):
        loft(k, outer, z - h, outer, z, close)
        if k.lod < 2:
            loft(k, outer, z, inner, z, close)
        if k.lod == 0:
            loft(k, inner, z - h, outer, z - h, close)


def tower(k):
    n = 3 if k.lod == 0 else 2
    zs = [z for z in FLOORS]
    if k.lod == 2:
        zs = zs[::-1][::3][::-1]                                         # every third floor, the last one (terrace) always
    lines = [0.0, *zs]
    for a, b in zip(lines[:-1], lines[1:]):
        cuts = [a, b] if k.lod or not a < 31 < b + STEP else [a, *[z for z in (23.0, 23.7, 25, 26, 27, 28.5) if a < z < b], b]
        with k.use("glass"):
            for p, q in zip(cuts[:-1], cuts[1:]):
                rooms(k, tower_ring(p, 0, n), p, tower_ring(q, 0, n), q, STEPS[k.lod])
    for z in zs:
        with k.nocollide():
            lip(k, tower_ring(z, -0.05, n), tower_ring(z, 0.42 if abs(z - TERRACE) > 0.1 else 0.7, n), z + 0.28)
    ring = tower_ring(TERRACE, 0, n)
    with k.use("paving"):
        k.flat(Polygon(np.concatenate([ring, [(-68.5, 11), (-64.8, 4.6), (-64.8, -0.8), (-68.4, -7)]])), TERRACE + 0.3)


def cores(k):
    """The two white cores of the west side with a slot of dark louvres in the middle, and the glass between them."""
    for p, q in (((-68.4, -7.0), (-61.5, -19.0)), ((-61.5, 22.7), (-68.5, 11.0))):
        with k.along(p, q) as L:
            m = L / 2
            for a, b, mat in ((0, m - 1.35, "core"), (m - 1.35, m + 1.35, "slot"), (m + 1.35, L, "core")):
                y = 0.35 if mat == "slot" and k.lod == 0 else 0.0
                with k.use(mat):
                    g.quad(k, (a, y, -1.5), (b, y, -1.5), (b, y, 141.0), (a, y, 141.0))
            if k.lod == 0:
                with k.use("core"):
                    for x, s in ((m - 1.35, 1), (m + 1.35, -1)):
                        f = [(x, 0, -1.5), (x, 0.35, -1.5), (x, 0.35, 141.0), (x, 0, 141.0)]
                        g.quad(k, *(f if s > 0 else f[::-1]))
                with k.use("band"):
                    for z in FLOORS[2::3]:
                        g.box6(k, -0.05, m - 1.35, -0.12, 0, z, z + 0.28); g.box6(k, m + 1.35, L + 0.05, -0.12, 0, z, z + 0.28)
    with k.use("core"):                                                 # inner sides and tops, seen through the crown
        for y0, y1, x0 in ((-19.0, -7.0, -56.0), (11.0, 22.7, -56.0)):
            south = y0 < 0
            c = [(-68.4, -7.0), (-61.5, -19.0), (x0, -19.0), (x0, -7.0)] if south else [(-61.5, 22.7), (-68.5, 11.0), (x0, 11.0), (x0, 22.7)]
            k.flat(Polygon(c), 141.0)
            for a, b in ((c[2], c[3]), (c[3], c[0] if south else c[0]), ((c[1], c[2]))):
                with k.along(a, b) as L:
                    g.quad(k, (0, 0, TERRACE), (L, 0, TERRACE), (L, 0, 141.0), (0, 0, 141.0))
    if k.lod == 0:
        with k.use("green"), k.nocollide():                              # planted walls
            for y0, y1 in ((-17.5, -8.5), (12.5, 21.2)):
                with k.along((-56.0, y0), (-56.0, y1)) as L:
                    g.quad(k, (0, -0.15, TERRACE + 4), (L, -0.15, TERRACE + 4), (L, -0.15, 139.0), (0, -0.15, 139.0))
    west = [(-68.5, 11.0), (-64.8, 4.6), (-64.8, -0.8), (-68.4, -7.0)]
    for p, q in zip(west[:-1], west[1:]):
        with k.along(p, q) as L, k.use("glass"):
            g.quad(k, (0, 0, -1.5), (L, 0, -1.5), (L, 0, TERRACE + 1.2), (0, 0, TERRACE + 1.2))
        if k.lod == 0:
            with k.along(p, q) as L, k.use("band"):
                for z in FLOORS:
                    g.box6(k, 0, L, -0.3, 0, z - 0.27, z + 0.28)


def crown(k):
    """Steel and glass net round the terrace."""
    n = 3 if k.lod == 0 else 2
    zs = [TERRACE + 0.28, 128.0, 136.0, TOP - 0.4]
    if k.lod:
        zs = [zs[0], zs[-1]]
    for a, b in zip(zs[:-1], zs[1:]):
        for mat in ("crown",) if k.lod == 0 else ("crownglass",):
            with k.use(mat):
                loft(k, tower_ring(a, 0, n), a, tower_ring(b, 0, n), b)
                loft(k, tower_ring(a, -0.02, n), a, tower_ring(b, -0.02, n), b, flip=True)
    if k.lod == 2:
        return
    with k.use("steel"), k.nocollide():
        for z in zs[1:]:
            k.tube([(*p, z) for p in tower_ring(z, 0, n)], 0.28 if z > 140 else 0.16, 5)
        if k.lod == 0:
            a, c = tower_ring(zs[0], -0.6, n), tower_ring(zs[-1], -0.6, n)
            m = tower_ring(130.0, -0.6, n)
            for i in (1, 3, 4, 6, 7, 9, 10, 12):
                k.tube([(*a[i], zs[0]), (*m[i], 130.0), (*c[i], zs[-1])], 0.2, 5)
    if k.lod == 0:
        with k.use("paving"):
            for x, y in ((-44, -8), (-44, 11), (-52, 2)):
                k.cylinder(2.6, 0.6, x, y, TERRACE + 0.3, n=12)
        with k.use("green"), k.nocollide():
            for x, y, r in ((-44, -8, 1.7), (-44, 11, 1.9), (-52, 2, 1.6)):
                k.sphere(r, x, y, TERRACE + 3.2, n=8); k.cylinder(0.12, 2.0, x, y, TERRACE + 0.8, n=4)
    with k.use("red"), k.nocollide():
        for x, y in ((-62, -17), (-62, 21)):
            k.box(0.5, 0.5, 0.6, x, y, 141.0)


def inset(P, d):
    """Ring moved inwards by d (counter-clockwise), with the same number of corners."""
    P = np.asarray(P, float)
    a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
    na, nb = (np.column_stack([-v[:, 1], v[:, 0]]) / np.linalg.norm(v, axis=1)[:, None] for v in (a, b))
    m = na + nb
    m /= (1 + (na * nb).sum(1))[:, None]
    return P + m * d


def wing(k):
    ring = np.array(WING)
    if k.lod == 2:
        ring = ring[[0, 1, 4, 6, 7, 9, 10, 12, 13, 15, 17, 18]]
    top = lambda P: np.interp(P[:, 0], *ROOF.T)
    lev = 5
    R = [inset(ring, d) for d in (0.0, 0.0, 0.8, 1.6, 2.4)]
    Z = [np.interp(np.arange(lev)[i], [0, lev - 1], [0, 1]) for i in range(lev)]
    z = []
    for i, P in enumerate(R):
        t = top(ring)
        z.append(3.9 + (t - 3.9) * Z[i])
    with k.use("glass"):
        low = inset(ring, 2.2)                                           # the ground floor stands back
        loft(k, low, -1.5, low, 3.9)
        for i in range(lev - 1):
            if k.lod < 2:
                rooms(k, R[i], z[i], R[i + 1], z[i + 1], STEPS[k.lod])
        if k.lod == 2:
            loft(k, R[0], z[0], R[-1], z[-1])
    if k.lod < 2:
        with k.use("band"):
            loft(k, low, 3.6, R[0], 3.6)                                 # soffit over the ground floor
    for i in range(lev) if k.lod < 2 else (0, 2, 4):
        lip(k, inset(R[i], 0.05), inset(R[i], -0.42), z[i] + 0.28)
    P = R[-1]
    c = Polygon(P)
    e = z[-1] + 0.28
    from kit.kit import _earcut
    v, f = _earcut(c)
    with k.use("roof"):
        k.mesh(np.column_stack([v, np.interp(v[:, 0], *ROOF.T) + 0.28]), f, uv=v)
    if k.lod == 0:
        with k.use("steel"):
            for q in np.linspace(9.0, 64.0, 9):
                for s in (-1, 1):
                    k.cylinder(0.3, 5.2, q, s * 24.9, -1.5, n=8, top=False)
        west = [i for i in range(len(P)) if P[i][0] > 5]
        path = [(*P[i], e[i]) for i in west]
        g.rail(k, [(x - np.sign(x) * 0.5, y - np.sign(y) * 0.5, h) for x, y, h in path], 0.0, 1.05, lace="steelnet", top="steel", post=3.0)
    x0, x1, y = 18.0, 50.0, 13.0                                         # floor on the roof
    h0, h1 = np.interp([x0, x1], *ROOF.T)
    with k.use("glass"):
        for p, q in (((x0, -y), (x1, -y)), ((x1, -y), (x1, y)), ((x1, y), (x0, y)), ((x0, y), (x0, -y))):
            with k.along(p, q) as L:
                g.quad(k, (0, 0, h1 - 0.2), (L, 0, h1 - 0.2), (L, 0, 25.6), (0, 0, 25.6))
    with k.use("band"):
        k.box(x1 - x0 + 7, 2 * y + 5, 0.55, (x0 + x1) / 2 - 0.5, 0, 25.6, bottom=True)
    with k.use("solar"):
        a, b, c0 = x0 + 6, x1 + 2, 27.8
        g.quad(k, (a - 8, -y, 26.2), (b, -y, 26.2), (b - 3, -3, c0), (a - 8, -3, 26.6)); g.quad(k, (b, y, 26.2), (a - 8, y, 26.2), (a - 8, 3, 26.6), (b - 3, 3, c0))
        g.quad(k, (a - 8, -3, 26.6), (b - 3, -3, c0), (b - 3, 3, c0), (a - 8, 3, 26.6)); g.quad(k, (b, -y, 26.2), (b, y, 26.2), (b - 3, 3, c0), (b - 3, -3, c0))


def garden(k):
    """Long low walls in the grass on the bay side, photograph 02."""
    if k.lod:
        return
    with k.use("paving"):
        for x, y, L in ((-52, -34, 24), (-40, -39, 30), (-24, -44, 26), (10, -36, 30), (44, -36, 26)):
            k.box(L, 0.6, 1.6, x, y, -1.15)
        k.box(118, 4.5, 1.2, 9, -29.5, -1.17)


def build(k):
    materials(k)
    k.material("steelnet", "#a9b0b3", rough=0.4, metal=0.3, pattern="lattice", size=(0.5, 0.9), line=0.03, vary=0.0)
    tower(k); cores(k); crown(k); wing(k); garden(k)
    if k.lod == 0:
        for x in (-50, -30, 20, 50):
            k.lamp(x, -27.0, 3.2, 12)
    k.flood(-50, -5, TERRACE + 1.0, 60)


def main():
    e, n, front, ground = g.ground_of("mol_campus")
    level = [(-69.5, -20.0), (-32, -20.0), (-14, -12.5), (4, -28.0), (70, -28.0), (70, 27.5), (3, 27.5), (-12, 16.0), (-32, 15.0), (-48, 24.0), (-69.5, 24.0)]
    g.export("mol_campus", build, e=e, n=n, front=front, ground=ground, replaces=["w743811204"], rays=(64, 32, 24), pads=[(level, 0.0)] + Ground(e, n, front, ground).apron([(70, -28.0), (70, 27.5), (3, 27.5), (-12, 16.0), (-32, 15.0), (-48, 24.0), (-69.5, 24.0), (-69.5, -20.0)], 0.0, 12), info={"name": "MOL Campus", "year": 2022, "architect": "Foster + Partners, Finta Studio"})


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        main()
