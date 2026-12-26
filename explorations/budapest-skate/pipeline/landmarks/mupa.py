"""Mupa, Palace of Arts, Gabor Zoboki, 2002 to 2005.

Origin: middle of the outline; the front of the data (compass 177.3) is the long south side on Komor Marcell utca with the main entrance. z = 0 is 106.5 m.
The famous open side with the thin columns looks north-west, to the ziggurat and the National Theatre (photographs 01, 02, 03 and 08), not south as the notes say.
Dimensions
  outline   OpenStreetMap w35779030 and its building parts w1381325372 to w1381325380: 166.9 x 83.1 m, west side 40 m, north-west side 90.4 m
  heights   laser: roofs 28.3 m, high parts 34.9; photograph 08: the top of the open hall lies at two thirds of the white block (20.5 m)
  open hall triangle between the north-west line, the white block of the Ludwig Museum (y = -1.7) and a glass wall at x = -38; 37 m of its front are open
Guessed: the south, east and north-east sides (there is no photograph of them): the same stone with narrow upright windows, the entrance as a high glass front.

    python landmarks/mupa.py [preview picture.png]
"""
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview
from landmarks import shared_g11 as g
from landmarks.shared_ground import Ground
from landmarks.shared_g11 import box6, layered, quad

HALL, SLAB, WHITE, MID = 1.5, 18.2, 29.5, 20.5                          # floor of the open hall, underside of its roof, top of the white block, top of the rest
A, B = (-82.7, 2.0), (-1.6, 41.9)                                        # ends of the north-west side
XG = -38.2                                                              # glass wall at the back of the hall
YN = -1.7                                                               # north face of the white block
WEST = [(-82.6, YN), (-80.8, -38.2), (-21.3, -38.1), (-21.3, -28.8), (-12.6, -28.8), (-12.6, YN)]
CONCERT = [(-11.0, -29.2), (24.2, -27.6), (23.2, 24.2), (19.7, 33.7), (-11.3, 32.9), (-13.9, 22.9), (-12.6, -3.4)]


def materials(k):
    k.material("travertine", "#b4aa98", rough=0.85, pattern="ashlar", size=(0.75, 2.6), color2="#978d7c", vary=0.17, line=0.012)
    k.material("brown", "#8d7d6d", rough=0.85, pattern="ashlar", size=(1.2, 0.9), color2="#75634f", vary=0.12, line=0.012)
    k.material("column", "#a59782", rough=0.8, pattern="ashlar", size=(1.4, 1.3), color2="#8a785f", vary=0.10, line=0.012)
    k.material("slate", "#626a66", rough=0.9, pattern="ashlar", size=(1.3, 0.3), color2="#4c5350", vary=0.16, line=0.01)
    k.material("window", "#1f3a38", rough=0.08, kind="window", pattern="panes", size=(1.0, 3.4), color2="#2b3331", line=0.05, vary=0.05, lit=0.5)
    k.material("glass", "#2c4350", rough=0.05, kind="window", pattern="panes", size=(2.4, 1.25), color2="#4a5459", line=0.05, vary=0.05, lit=0.9)
    k.material("slats", "#8a7a62", rough=0.6, metal=0.2, pattern="planks", size=(16.0, 0.35), color2="#5a4e3e", vary=0.05, line=0.08)
    k.material("soffit", "#a79d8d", rough=0.9, vary=0.04)
    k.material("roof", "#4a4a49", rough=0.6, metal=0.1, pattern="seams", size=(0.6, 6.0), color2="#343535", vary=0.06, line=0.03)
    k.material("flat", "#8b887f", rough=0.95, vary=0.07)
    k.material("steel", "#7b8080", rough=0.5, metal=0.3, vary=0.04)
    k.material("rail", "#6b7070", rough=0.5, metal=0.3, pattern="lattice", size=(0.14, 0.95), line=0.02, vary=0.0)
    k.material("letters", "#4c4338", rough=0.7, vary=0.02)
    k.material("shade", "#26282a", rough=0.9, vary=0.04)
    k.material("glow", "#fff0d6", kind="light", lit=1.0)


def strips(k, L, z0, z1, seed, floors, density=0.5, blank=0.0, top=None, mat="travertine"):
    """Stone wall with upright windows of different widths, one row for each floor (bottom, height)."""
    rng = np.random.default_rng(seed)
    ops = []
    for zf, h in floors:
        x = 2.0 + rng.random() * 2
        while x < L - 4:
            w = float(rng.choice([0.9, 1.3, 2.2, 3.0]))
            if rng.random() < density and x + w < L - 1.5:
                ops.append((sbox(x, zf, x + w, zf + h), "window"))
            x += w + float(rng.choice([0.7, 1.4, 2.6]))
    if k.lod == 2:
        ops = [o for i, o in enumerate(ops) if i % 2 == 0 and o[0].area > 5]
    layered(k, [(0, L, z0, z1, mat)], ops, depth=0.35, glass="window", reveal="shade")
    if k.lod == 0:                                                       # thin dark upright joints, set at random
        with k.use("shade"):
            q = []
            for _ in range(int(L * 0.5)):
                x, z = rng.random() * (L - 1) + 0.5, z0 + 2 + rng.random() * (z1 - z0 - 6)
                h = 1.2 + rng.random() * 2.6
                if not any(o[0].intersects(sbox(x - 0.2, z, x + 0.3, z + h)) for o in ops):
                    q.append([(x, -0.012, z), (x + 0.14, -0.012, z), (x + 0.14, -0.012, z + h), (x, -0.012, z + h)])
            if q:
                g.quads(k, np.array(q))


def side(k, p, q, z0, z1, seed, floors, **o):
    with k.along(p, q) as L:
        strips(k, L, z0, z1, seed, floors, **o)
        if k.lod < 2:
            with k.use("flat"):
                box6(k, 0, L, -0.06, 0.5, z1, z1 + 0.12)


def white_block(k):
    """Ludwig Museum: the tall block of pale travertine at the west end with saw-tooth lights on its roof."""
    P = WEST
    three = [(2.6, 3.4), (8.0, 3.8), (13.6, 3.6)]
    side(k, P[0], P[1], -1.5, WHITE, 3, [(9.0, 2.6), (15.0, 2.4), (21.0, 2.4)], density=0.12)
    side(k, P[1], P[2], -1.5, WHITE, 5, three + [(20.5, 3.0)], density=0.42)
    side(k, P[2], P[3], MID - 7, WHITE, 6, [], density=0)
    side(k, P[3], P[4], MID - 7, WHITE, 6, [], density=0)
    side(k, P[4], P[5], MID - 1, WHITE, 7, [], density=0)
    with k.along(P[5], P[0]) as L:                                        # north face: lower part inside the open hall, upper part above its roof
        ribbon = [(sbox(3.0 + i * 5.6, 24.2, 7.6 + i * 5.6, 26.2), "window") for i in range(10)] + [(sbox(62.0, 24.0, 66.5, 26.4), "window")] + [(sbox(60.0 + i * 1.1, 21.4, 60.6 + i * 1.1, 23.2), "window") for i in range(4)]
        layered(k, [(0, L, MID - 0.4, WHITE, "travertine")], ribbon, depth=0.3, glass="window", reveal="shade")
        inner = P[5][0] - XG
        with k.at(inner):
            strips(k, L - inner, 0, MID, 11, [(HALL + 0.3, 3.2), (6.3, 3.9), (12.0, 3.7)], density=0.8)
    with k.use("flat"):
        k.flat(Polygon(P), WHITE)
    n = 7
    x0, w = -69.6, 40.0 / n
    for i in range(n if k.lod < 2 else 2):                                 # saw-tooth roof lights, w1381325379
        ww = w if k.lod < 2 else 20.0
        a, b, y0, y1, z = x0 + i * ww, x0 + (i + 1) * ww - 0.4, -37.4, -11.5, WHITE
        with k.use("roof"):
            quad(k, (a, y0, z), (b, y0, z + 2.6), (b, y1, z + 2.6), (a, y1, z))
            k.mesh([(a, y0, z), (b, y0, z), (b, y0, z + 2.6)], [[0, 1, 2]]); k.mesh([(b, y1, z), (a, y1, z), (b, y1, z + 2.6)], [[0, 1, 2]])
        with k.use("glass"):
            quad(k, (b, y0, z), (b, y1, z), (b, y1, z + 2.6), (b, y0, z + 2.6))


def open_side(k):
    """The north-west side: brown stone frame, high hall with thin columns, glass front of the foyer."""
    with k.along(B, A) as L:                                              # x = 0 at the north end, L at the river
        s0, s1 = 47.0, 84.0                                               # open part
        layers = [(0, L, -1.5, MID, "brown")]
        ops = [(sbox(2.0, 0.6, 9.0, 17.6), "window", "slats"), (sbox(9.0, 0.6, 41.5, 17.6), "window", "glass")]
        if k.lod < 2:
            hole = sbox(s0, 0.0, s1, SLAB)
            shape = sbox(0, -1.5, L, MID).difference(hole)
            if k.lod == 0:
                layered(k, [(shape, "brown")], ops, depth=0.7, glass="glass", reveal="brown")
                with k.use("brown"):
                    g.edge(k, hole, 0, 2.6, floor=False)
                    g.flat_shape(k, sbox(s1, 0, L - 1.8, SLAB), 2.6, back=True); g.flat_shape(k, sbox(41.7, HALL, s0, SLAB), 2.6, back=True)
            else:
                layered(k, [(shape, "brown")], ops, depth=0.7, glass="glass", reveal="brown")
        else:
            layered(k, layers, ops + [(sbox(s0, 0.0, s1, SLAB), "window", "shade")], glass="glass")
            return
        with k.use("slate"):                                              # steps along the whole opening
            n = 9
            for i in range(n):
                box6(k, s0 - (0.0 if i else 1.5), s1 + (0.0 if i else 2.5), -4.6 + i * 0.6, (-4.6 + (i + 1) * 0.6) if i < n - 1 else 0.9, -0.8, HALL * (i + 1) / n, bottom=False)
        if k.lod == 0:
            with k.use("steel"):
                for x in (s0 + 8, s1 - 7):
                    k.tube([(x, -4.4, 1.05), (x, 0.4, HALL + 0.95)], 0.035, 6)
                    for f in (0, 0.5, 1):
                        k.cylinder(0.03, 1.0, x, -4.4 + 4.8 * f, 0.05 + (HALL - 0.05) * f, n=5)
        with k.use("column"):
            for x, y in [(s, 1.2) for s in (51.5, 59.0, 66.5, 74.0, 80.5)] + [(54.5, 8.0), (62.5, 8.5), (70.0, 7.0)]:
                k.cylinder(0.62, SLAB - HALL, x, y, HALL, n=18 if k.lod == 0 else 7, top=False)
    T = Polygon([(-82.0, YN), (XG, YN), (XG, 23.7), (A[0] + 0.6, A[1] + 0.1)])
    with k.use("slate"):
        k.flat(T, HALL)
    with k.use("soffit"):
        k.flat(T, SLAB, up=False)
    with k.along((XG, 23.7), (XG, YN)) as L:                                # wall of the foyer, with the balcony of the museum
        with k.use("glass"):
            quad(k, (0, 0, HALL), (L, 0, HALL), (L, 0, SLAB), (0, 0, SLAB))
        with k.use("brown"):
            box6(k, 0, L, -2.4, 0, 5.4, 6.5)
        if k.lod == 0:
            g.rail(k, [(0, -2.3), (L, -2.3)], 6.5, 1.0, lace="rail", top="steel", post=2.0)
            with k.use("letters"), k.nocollide():
                x = 2.0
                for w in (6, 6, 1, 7, 9, 6):
                    for _ in range(w):
                        box6(k, x, x + 0.34, -2.46, -2.4, 5.75, 6.2); x += 0.5
                    x += 0.5
            with k.use("shade"):
                for s in (6.0, 13.0, 20.0):
                    box6(k, s - 1.6, s + 1.6, -0.08, 0, HALL, HALL + 2.6)
            for s in (5, 12, 19):
                k.lamp(XG - 3, 23.7 - s, 16.5, 18)


def rest(k):
    """Lower roofs, south front, east side, concert hall, theatre."""
    three = [(1.6, 3.6), (7.0, 4.0), (12.6, 3.6)]
    ne = [(67.4, -2.8), (54.9, 23.3), (9.9, 37.9), B]
    side(k, ne[1], ne[2], -2.5, MID, 21, three, density=0.35)
    side(k, ne[2], ne[3], -2.5, MID, 22, [], density=0)
    side(k, (84.2, -38.7), ne[1], -2.5, MID, 23, three, density=0.3)
    side(k, (20.3, -38.5), (84.2, -38.7), -2.5, MID, 24, three, density=0.45)
    with k.use("flat"):
        k.flat(Polygon([A, (-82.6, YN), (-12.7, YN), (-12.7, -28.8), (20.3, -28.8), (20.3, -38.5), (84.2, -38.7), (54.9, 23.3), (9.9, 37.9), B]), MID)
    with k.along(A, (-82.6, YN)) as L, k.use("brown"):
        quad(k, (0, 0, -1.5), (L, 0, -1.5), (L, 0, MID), (0, 0, MID))
    for p, q in (((-21.3, -38.1), (-21.3, -41.1)), ((20.3, -41.2), (20.3, -38.5)), ((-21.3, -28.8), (-21.3, -28.7))):
        with k.along(p, q) as L, k.use("brown"):
            quad(k, (0, 0, -1.5), (L, 0, -1.5), (L, 0, 16.0), (0, 0, 16.0))
    with k.along((-21.3, -41.1), (20.3, -41.2)) as L:                       # main entrance
        layered(k, [(0, L, -1.5, 16.0, "brown")], [(sbox(1.6, 0.0, L - 1.6, 14.4), "window", "glass")], depth=0.8, glass="glass", reveal="brown")
        if k.lod < 2:
            with k.use("steel"):
                box6(k, 6, L - 6, -3.6, 0.8, 3.6, 3.95)
            with k.use("column"):
                for x in np.linspace(5, L - 5, 6):
                    k.cylinder(0.3, 14.4, x, 0.35, 0, n=10 if k.lod == 0 else 5, top=False)
            with k.use("shade"):
                for x in np.linspace(12, L - 12, 4):
                    box6(k, x - 1.6, x + 1.6, 0.7, 0.8, 0, 2.7)
            for x in np.linspace(9, L - 9, 4):
                k.lamp(-21.3 + x, -43.5, 3.3, 12)
    with k.use("flat"):
        k.flat(sbox(-21.3, -41.1, 20.3, -28.8), 16.0)
        with k.along((-12.6, -28.8), (20.3, -28.8)) as L:
            quad(k, (0, 0, 15.9), (L, 0, 15.9), (L, 0, MID), (0, 0, MID))
    lean(k, CONCERT, MID, 28.6, 1.6, "travertine")
    dark_roof(k, CONCERT, 28.6, 3.8, 1.6)
    T = [(34.5, -7.0), (53.8, -7.0), (53.6, 10.5), (51.6, 22.5), (35.0, 22.3), (34.1, 9.6)]
    lean(k, T, MID, 25.0, 0.6, "travertine")
    dark_roof(k, T, 25.0, 2.2, 0.6)
    with k.use("travertine"):
        k.prism(sbox(31.4, -25.0, 55.9, -7.2), MID, 34.9, top=False)
    with k.use("flat"):
        k.flat(sbox(31.4, -25.0, 55.9, -7.2), 34.9)
        if k.lod == 0:
            for x, y, w, d, h in ((66, -24, 9, 6, 2.6), (64, -12, 5, 5, 2.0), (28, 28, 4, 3, 2.0), (-28, 8, 7, 4, 2.0), (-24, 20, 4, 4, 1.6)):
                k.box(w, d, h, x, y, MID)


def out_ring(P, d):
    """Convex ring, counter-clockwise, pushed outwards by d."""
    P = np.asarray(P, float)
    a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P
    na, nb = (np.column_stack([v[:, 1], -v[:, 0]]) / np.linalg.norm(v, axis=1)[:, None] for v in (a, b))
    m = na + nb
    return P + m / (1 + (na * nb).sum(1))[:, None] * d


def lean(k, P, z0, z1, d, mat):
    """Walls that lean outwards by d."""
    Q = out_ring(P, d)
    with k.use(mat):
        for i in range(len(P)):
            j = (i + 1) % len(P)
            L = float(np.linalg.norm(np.subtract(P[j], P[i])))
            quad(k, (*P[i], z0), (*P[j], z0), (*Q[j], z1), (*Q[i], z1), uv=[(0, 0), (L, 0), (L, z1 - z0), (0, z1 - z0)])


def dark_roof(k, P, z, h, d):
    """Rounded dark roof with folds."""
    Q = out_ring(P, d)
    c = Q.mean(0)
    rings = [(1.0, z), (0.93, z + h * 0.55), (0.72, z + h * 0.92), (0.0, z + h)] if k.lod < 2 else [(1.0, z), (0.75, z + h)]
    fine = []
    for i in range(len(Q)):                                                # each side in pieces of about 5 m
        a, b = Q[i], Q[(i + 1) % len(Q)]
        n = max(1, round(np.linalg.norm(b - a) / 5.0)) if k.lod == 0 else 1
        fine += [a + (b - a) * t / n for t in range(n)]
    Q = np.array(fine)
    fold = np.where(np.arange(len(Q)) % 2 == 0, 0.35, -0.2) if k.lod == 0 else np.zeros(len(Q))
    R = [np.column_stack([c + (Q - c) * f, np.full(len(Q), zz) + (fold if 0 < f < 1 else 0)]) for f, zz in rings]
    with k.use("roof"):
        for a, b in zip(R[:-1], R[1:]):
            for i in range(len(Q)):
                j = (i + 1) % len(Q)
                k.mesh([a[i], a[j], b[j], b[i]], [[0, 1, 2], [0, 2, 3]] if rings[-1][0] or b is not R[-1] else [[0, 1, 2]])
        if k.lod == 2:
            k.flat(Polygon(R[-1][:, :2]), rings[-1][1])


def build(k):
    materials(k)
    white_block(k); open_side(k); rest(k)
    if k.lod == 0:                                                        # low walls on the square before the open side
        with k.along(B, A) as L, k.use("brown"):
            box6(k, 20.0, 40.0, -9.0, -8.5, -0.6, 0.5); box6(k, 50.0, 78.0, -12.5, -12.0, -0.6, 0.45)
    for y in (-34, -20, -6):                                              # coloured light in reality; the game has warm light only
        k.flood(-88, y, 0.6, 50)
    for x in (-70, -45, -20, 35, 55, 75):
        k.flood(x, -44, 0.6, 26)
    for x, y in ((-60, 0), (-35, 3)):
        k.flood(x, y + 4, MID + 0.5, 30)


def main():
    e, n, front, ground = g.ground_of("mupa")
    d = np.array([-39.9, 81.1]) / 90.4                                    # outwards at the north-west side
    a, b = np.array(A), np.array(B)
    square = [tuple(a), tuple(b), tuple(b + d * 15), tuple(a + d * 15)]
    g.export("mupa", build, e=e, n=n, front=front, ground=ground, replaces=["w35779030"], solid_level=0, rays=(64, 32, 24), pads=[(square, -0.02)] + Ground(e, n, front, ground).apron([square[1], square[2], square[3], square[0]], -0.02, 12), info={"name": "Mupa, Palace of Arts", "year": 2005, "architect": "Gabor Zoboki"})


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        main()
