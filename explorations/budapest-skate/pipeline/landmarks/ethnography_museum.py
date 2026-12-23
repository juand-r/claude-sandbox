"""Museum of Ethnography (Neprajzi Muzeum), 2017-2022; architect Marcel Ferencz (Napur).

Plan: OpenStreetMap r13957874: two halves of 100 x 53 m with a square of 82 m between them (the rest of the building lies under it).  The city lays the square; this model is the two halves.
Published: the roof is a part of a circle about 1 km in diameter; two thirds of the building are under the ground.  With the slope of that circle the ends rise to 18 m above the square,
with the parapet about 21 m above the pavement of Dozsa Gyorgy ut, which agrees with photographs 01, 02 and 06.
Roof garden: paths, lawns, beds and sunk courts as in photographs 01 to 03; their places are only similar.  The roof is one smooth surface that starts flush with the square: it can be ridden.
Facade: bands of metal grids filled with small pale cubes, parallel to the roof, with strips of dark glass between them (photographs 07 to 09); ends of glass (photograph 06).
The cubes form motifs of folk embroidery, one per panel; level 0 shows a simplified star in cells of 0.2 m (in reality 0.1 m) on the panels less than 9 m above the ground.
Guessed: heights of the single bands, glazing of the ends.
"""
import re
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import box as rectangle

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit.site import Site  # noqa: E402
import shared_g9 as S  # noqa: E402

E, N, FRONT = 3102.36, 1515.98, 232.3
site = Site(E, N, FRONT)
LIFT = 0.12
START = {-1: 39.6, 1: 42.1}                                        # |x| where the halves leave the square
LENGTH = {-1: 100.4, 1: 98.0}
Y0, Y1 = -27.0, 26.0                                               # street side, park side
EDGE = 2.4                                                         # width of the double parapet with its stairs
SLOPE, RADIUS = 0.078, 490.0

LAWNS = [(9, -22, 36, -7), (12, 5, 33, 22), (41, -23, 69, -14), (38, 3, 47, 22), (47, 18.5, 62, 22), (73, -23, 95, -5), (72, 6, 95, 22), (47, -10, 63, -3), (62, 4, 69, 16)]
COURTS = [(49, 5, 60, 16), (75, -17, 86, -9), (80, 10, 90, 17), (18, -17, 29, -12)]
BEDS = [(3, -14, 7, -4), (4, 8, 9, 11), (36, -4, 44, -1)]


def materials(k):
    k.material("paving", "#8b8984", rough=0.85, pattern="paving", size=(0.6, 0.3), line=0.010, vary=0.13, color2="#6a6864")
    k.material("lawn", "#6c6f45", rough=1.0, vary=0.26)
    k.material("shrub", "#545f36", rough=1.0, vary=0.25)
    k.material("concrete", "#c6c5c0", rough=0.8, pattern="ashlar", size=(2.4, 6.0), line=0.02, vary=0.06, color2="#8e8d89")
    k.material("grating", "#83878a", rough=0.5, metal=0.6, pattern="corrugated", size=(0.12, 0.12))
    k.material("pixels", "#73767a", rough=0.6, metal=0.2, pattern="paving", size=(0.20, 0.20), line=0.045, vary=0.60, color2="#1f2224")
    k.material("cubes", "#d2d2cb", rough=0.7, pattern="paving", size=(0.10, 0.10), line=0.012, vary=0.08, color2="#7e8080")
    k.material("dark", "#1d2124", rough=0.15, kind="window", pattern="panes", size=(1.6, 1.2), color2="#3a3f43", line=0.08, lit=0.25)
    k.material("glass", "#28343b", rough=0.08, kind="window", pattern="panes", size=(2.0, 3.6), color2="#596268", line=0.09, lit=0.55)
    k.material("far", "#757862", rough=0.95, vary=0.15)


def surface(side):
    """Height of the roof over the local frame for one half."""
    def f(x, y):
        s = np.clip(np.abs(np.asarray(x, float)) - START[side], 0, None); edge = site.ground(np.full(np.shape(x), side * START[side]), y) + LIFT
        return SLOPE * s + s * s / (2 * RADIUS) + edge * np.clip(1 - s / 18, 0, 1) + 0.12 * np.clip(s / 18, 0, 1)
    return f


def ribbon(k, a, b, look):
    """Strip between two lines of points, turned so that its front looks in the direction `look`."""
    a, b = np.asarray(a, float), np.asarray(b, float); n = len(a); v = np.concatenate([a, b]); i = np.arange(n - 1); f = np.concatenate([np.column_stack([i, i + 1, i + n + 1]), np.column_stack([i, i + n + 1, i + n])])
    p = v[f]
    if (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]).sum(0) @ np.asarray(look, float)) < 0:
        f = f[:, ::-1]
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]); k.mesh(v, f, uv=np.concatenate([np.column_stack([run, a[:, 2]]), np.column_stack([run, b[:, 2]])]))


PANEL, CELL = 2.66, 0.20                                           # width of a facade panel with its joint, size of a cell of the motif
STAR = ["#############", "", "#..#..#..#..#", "", "......#......", "#....###....#", "##..#####..##", ".#####.#####.", "##..#####..##", "#....###....#", "......#......", "", "#..#..#..#..#", "#############"]


def motifs(k, X, side, y, out, hi, depth, ground):
    """Pale cubes in the shape of a star, one star per panel of a band; hi: upper edge of the band over X, ground: lower limit."""
    rows = STAR if depth > 2.8 else STAR[4:11]; first = (depth - len(rows) * CELL) / 2; V = []
    for a in np.arange(X[0], X[-1] - PANEL, PANEL):
        at = lambda u: float(np.interp(a + 0.03 + u, X, hi)); low = float(np.interp(a, X, ground)) + 1.3
        if not low + 0.8 < at(PANEL / 2) < low + 9.0:
            continue
        for r, row in enumerate(rows):
            for run in re.finditer("#+", row):
                u0, u1 = run.start() * CELL, run.end() * CELL; t = first + r * CELL
                if at(u0) - t - CELL > low:
                    c = [(a + 0.03 + u0, at(u0) - t - CELL), (a + 0.03 + u1, at(u1) - t - CELL), (a + 0.03 + u1, at(u1) - t), (a + 0.03 + u0, at(u0) - t)]
                    V.append([[side * x, y + out * 0.05, z] for x, z in (c if side * out < 0 else c[::-1])])
    if V:
        i = 4 * np.arange(len(V))[:, None]
        with k.use("cubes"), k.nocollide():
            k.mesh(np.array(V).reshape(-1, 3), np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]))


def half(k, side):
    z = surface(side); x0, x1 = START[side], START[side] + LENGTH[side]; X = np.linspace(x0, x1, (34, 17, 7)[k.lod]); px = side * X
    grow = np.clip((X - x0) / 14, 0.10, 1.0)                       # the parapets start low at the square
    line = lambda y, h: np.column_stack([px, np.full(len(X), y), z(px, np.full(len(X), y)) + h * grow if not np.isscalar(h) or h > 0 else z(px, np.full(len(X), y)) + h])
    world = lambda r: rectangle(*sorted((side * (x0 + r[0]), side * (x0 + r[2])))[:1], r[1], sorted((side * (x0 + r[0]), side * (x0 + r[2])))[1], r[3])
    inner = rectangle(min(px), Y0 + EDGE, max(px), Y1 - EDGE)
    courts = shapely.union_all([world(c) for c in COURTS]) if k.lod < 2 else shapely.Polygon()
    S.paved(k, z, inner.difference(courts), [("lawn", shapely.union_all([world(c) for c in LAWNS]).difference(courts.buffer(0.35)))], "paving", "far", cell=6.0 if k.lod == 0 else 10.0, skirt=0.3)
    if k.lod < 2:
        for c in COURTS:                                           # sunk courts: pale rim that one can grind, dark glass below
            a = world(c); bx0, by0, bx1, by1 = a.bounds; cor = [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]; h = [float(z(x, y)) for x, y in cor]; deep = min(h) - 3.2
            for i in range(4):
                (xa, ya), (xb, yb), ha, hb = cor[i], cor[(i + 1) % 4], h[i], h[(i + 1) % 4]; L = np.hypot(xb - xa, yb - ya); ux, uy = (xb - xa) / L, (yb - ya) / L; ox, oy = uy * 0.35, -ux * 0.35; r = 0.32
                with k.use("concrete"):
                    A, B = (xa - ux * 0.35 + ox, ya - uy * 0.35 + oy), (xb + ux * 0.35 + ox, yb + uy * 0.35 + oy)
                    k.face([[*A, ha - 0.4], [*B, hb - 0.4], [*B, hb + r], [*A, ha + r]]); k.face([[*A, ha + r], [*B, hb + r], [xb, yb, hb + r], [xa, ya, ha + r]])
                with k.use("dark"):
                    k.face([[xb, yb, deep], [xa, ya, deep], [xa, ya, ha + r], [xb, yb, hb + r]])
            with k.use("paving"):
                k.flat(cor, deep)
        for c in BEDS:
            a = world(c); bx0, by0, bx1, by1 = a.bounds; h = float(z(bx0 if side > 0 else bx1, by0))
            with k.use("concrete"):
                k.box(bx1 - bx0, by1 - by0, 0.9, (bx0 + bx1) / 2, (by0 + by1) / 2, h - 0.45)
            with k.use("shrub"), k.nocollide():
                q = np.random.default_rng(int(c[0]))
                k.blobs([(q.uniform(bx0 + 0.6, bx1 - 0.6), q.uniform(by0 + 0.5, by1 - 0.5), h + 0.5, q.uniform(0.4, 0.8), q.uniform(0.4, 0.8), q.uniform(0.3, 0.6)) for _ in range(7)], res=0.14, tris=220)
    # double parapets with the stairs between them, outside walls
    for y, inw in ((Y0, 1), (Y1, -1)):
        out = -inw; o0, o1, i0, i1 = y, y + inw * 0.55, y + inw * 2.0, y + inw * EDGE
        with k.use("concrete"):
            ribbon(k, line(o0, 1.35), line(o1, 1.35), (0, 0, 1)); ribbon(k, line(o1, -0.12), line(o1, 1.35), (0, inw, 0)); ribbon(k, line(i0, 1.15), line(i1, 1.15), (0, 0, 1)); ribbon(k, line(i0, -0.12), line(i0, 1.15), (0, out, 0)); ribbon(k, line(i1, -0.25), line(i1, 1.15), (0, inw, 0))
            z0 = float(z(px[:1], np.array([y]))[0]); k.box(0.24, EDGE, 0.9 + 1.35 * grow[0], px[0] - side * 0.06, y + inw * EDGE / 2, z0 - 0.9)          # low end towards the square
        with k.use("grating"):
            ribbon(k, line(o1, -0.12), line(i0, -0.12), (0, 0, 1))
        g = site.ground(px, np.full(len(X), y)) - 1.2; top = line(y, 1.35)[:, 2]; cut = 0.0
        for depth, mat, off in ((1.9, "concrete", 0.0), (0.7, "dark", 0.30), (3.0, "pixels", 0.0), (0.9, "dark", 0.30), (2.2, "pixels", 0.0), (1.1, "dark", 0.30), (2.6, "pixels", 0.0), (0.9, "dark", 0.30), (2.4, "pixels", 0.0), (1.6, "dark", 0.30), (30.0, "concrete", 0.12)):
            hi, lo = np.maximum(top - cut, g), np.maximum(top - cut - depth, g); yy = np.full(len(X), y + inw * off)
            keep = hi > g + 1e-6
            if keep.any():
                m = min(len(X), int(np.argmax(keep)) + 0); q = slice(max(m - 1, 0), None)
                with k.use(mat):
                    ribbon(k, np.column_stack([px, yy, lo])[q], np.column_stack([px, yy, hi])[q], (0, out, 0))
                    if off == 0.0 and k.lod == 0 and cut > 0:       # undersides and tops of the panels in front of the glass
                        back = np.full(len(X), y + inw * 0.30); ribbon(k, np.column_stack([px, yy, lo])[q], np.column_stack([px, back, lo])[q], (0, 0, -1)); ribbon(k, np.column_stack([px, yy, hi])[q], np.column_stack([px, back, hi])[q], (0, 0, 1))
                    if mat == "pixels" and k.lod == 0:
                        motifs(k, X, side, y, out, top - cut, depth, g)
                    if cut == 0:
                        back = np.full(len(X), y + inw * 0.30); ribbon(k, np.column_stack([px, yy, lo])[q], np.column_stack([px, back, lo])[q], (0, 0, -1))
            cut += depth
    # glazed end under the edge of the roof
    e = side * x1; ze = lambda y: float(z(np.array([e]), np.array([y]))[0]); g = float(min(site.ground(e, Y0), site.ground(e, Y1))) - 1.2; back = side * (x1 - 1.6)
    q = lambda x, a, b, za, zb: [[x, a if side > 0 else b, za], [x, b if side > 0 else a, za], [x, b if side > 0 else a, zb], [x, a if side > 0 else b, zb]]
    zt = ze(0); step = 0.8 if k.lod == 0 else 2.4
    with k.use("glass"):
        k.face(q(back, Y0 + 0.5, Y1 - 0.5, g, zt - 0.9))
    with k.use("concrete"):
        k.face(q(e, Y0, Y1, zt - 0.9, zt + 1.35)); k.face([[e, Y0, zt + 1.35], [e, Y1, zt + 1.35], [e - side * 0.5, Y1, zt + 1.35], [e - side * 0.5, Y0, zt + 1.35]][::side]); k.face(q(e - side * 0.5, Y0, Y1, zt - 0.2, zt + 1.35)[::-1])
        k.face([[e, Y0, zt - 0.9], [e, Y1, zt - 0.9], [back, Y1, zt - 0.9], [back, Y0, zt - 0.9]][::-side])
        for y in (Y0, Y1 - 0.5):
            for yy, d in ((y, -1), (y + 0.5, 1)):
                k.face([[back, yy, g], [e, yy, g], [e, yy, zt - 0.9], [back, yy, zt - 0.9]][::(1 if d * side < 0 else -1)])
            k.face(q(e, y, y + 0.5, g, zt - 0.9)); k.face(q(back, y, y + 0.5, g, zt - 0.9)[::-1])
    if k.lod == 0:
        with k.use("grating"), k.nocollide():                      # posts and cross bars before the glass
            for y in np.arange(Y0 + 4.4, Y1 - 3, 4.4):
                k.box(0.16, 0.12, zt - 0.9 - g, back + side * 0.12, y, g, top=False)
            for h in (4.2, 8.4, 12.6, 16.2):
                k.beam((back + side * 0.15, Y0 + 0.5, g + 1.2 + h), (back + side * 0.15, Y1 - 0.5, g + 1.2 + h), 0.14)


def build(k):
    materials(k)
    for side in (-1, 1):
        half(k, side)
        for s in (30, 50, 70, 90):
            for y, d in ((Y0 - 4, 1), (Y1 + 4, -1)):
                k.flood(side * (START[side] + s), y, 0.4 + float(site.ground(side * (START[side] + s), y)), 16, (0, d))
        for y in (-18, 0, 18):
            k.flood(side * (START[side] + LENGTH[side] + 9), y, 0.8, 55, (-side, 0))


def footprint(side):
    a, b = START[side], START[side] + LENGTH[side]
    return [(x * side, y) for x, y in ((a, Y0), (b, Y0), (b, Y1), (a, Y1))]


if __name__ == "__main__":
    S.export("ethnography_museum", build, e=E, n=N, front=FRONT, replaces=["r13957874"], solid_level=0, refine=(4.0, 26.0, 0.18, 3), info={"name": "Néprajzi Múzeum", "year": 2022}, cut=[footprint(-1), footprint(1)])
