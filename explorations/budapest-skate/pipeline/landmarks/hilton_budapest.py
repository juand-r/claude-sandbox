"""Hotel at Hess Andras ter 1-3: the front of the Jesuit college of 1688 (late baroque after 1785), the new wings of Bela Pinter (1977) with bays of brown glass between
folded concrete, the tower of the Dominican church of St Nicholas with its cap of 1977, the church ruins between the wings.

Measured: the length of the front, 74.6 m, and its place come from the outline of the map; the places of wings, bays (3.8 m apart) and roof edges from the aerial photograph
of 2016, because the outline of the northern wing is up to 5 m off. The heights come from four photographs (01, 02, 14 of the list in docs/sources/known_buda.md) whose cameras were solved together with
the true focal lengths: windows of the old front 1.14 m wide, sills at -1.4, 3.7, 7.6 and 11.5 m, main cornice 15.0, attic 17.7, roof edge 19.3, string courses of the tower 13.6 and 20.0,
eaves of its cap 30.0, top 37.0; bays of the main wing from 0.7 to 14.5 and 17.0 m, of the northern wing from 0.9 to 9.8 and 12.2 m.
Guessed: the walls round the inner courts, the back of the tower, the floor of the ruined church and the walls of its choir below the garden (seen on photographs 09, 10 and 16 only in parts);
the storey on the roof of 2020 is drawn after photographs 13 and 22, taken from Pest.

z = 0 lies 169.38 m above the sea; the pavement at the front is at -1.9 to -1.4 m.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_14 as s14  # noqa: E402
import shared_4 as s4  # noqa: E402
import shared_group8 as s8  # noqa: E402
import shared_known_buda as kb  # noqa: E402
from kit.kit import pointed, preview, rect  # noqa: E402

E, N, FRONT, GROUND = -487.7, 536.4, 244.0, 169.38
P = 3.8                                                  # distance of the bays
DEEP = 0.9                                               # the concrete between two bays folds back by this
INSET = 2.1                                              # horizontal width of the steep roofs; main wing: passage, church square, river
WEST, SOUTH, RIVER = 3.2, 1.5, 2.4
A, B = (-16.48, -24.8), (58.1, -25.4)                    # line of the old front
RETURN = (59.0, -16.7)                                   # end of its return towards the church square
AXES = [2.95, 9.2, 15.4] + [20.03 + 4.71 * i for i in range(12)]      # windows of the old front, metres from A
EAVE, CORNICE = 13.3, 15.0                               # old front
ROOF = 19.3
MAIN = dict(foot=0.7, skirt=11.8, low=14.5, high=17.0, top=ROOF)
WING = dict(foot=0.9, skirt=7.0, low=9.8, high=12.2, top=14.5)
BLOCK = (-10.3, -16.6, 59.6, 29.6)                       # main wing behind the old front: x0, y0, x1, y1 of the bay fronts
WELL = (38.0, -13.0, 47.5, 16.5)                         # its inner court
HIP = (BLOCK[2] - SOUTH, -21.8)                          # corner of the flat roof above the corner of the old front
DOWN = -14.5                                             # walls above the garden below the castle go down to here


def materials(k):
    k.material("plaster", "#dedbd2", vary=0.05)
    k.material("trim", "#e6e3da", vary=0.05)
    k.material("limestone", "#c9c1ae", pattern="ashlar", size=(1.5, 0.6), line=0.01, color2="#a39a86", vary=0.1)
    k.material("statue", "#cbc4b4", vary=0.08)
    k.material("concrete", "#c6c1b2", pattern="ashlar", size=(60.0, 2.65), line=0.035, color2="#5f5b51", vary=0.05)
    k.material("bays_far", "#c6c1b2", pattern="planks", size=(P, 90.0), line=1.6, color2="#4a3d31", vary=0.03)
    k.material("tiles", "#5d4a49", pattern="tiles", size=(0.3, 0.26), line=0.012, color2="#4c3b3c", vary=0.2)
    k.material("sheet", "#7b8a81", rough=0.6, metal=0.3, pattern="seams", size=(0.6, 6.0), line=0.02, color2="#64726a", vary=0.1)
    k.material("darkmetal", "#2d3330", rough=0.6, metal=0.4)
    k.material("canopy", "#6f7779", rough=0.5, metal=0.5, pattern="planks", size=(0.3, 9.0), line=0.02, color2="#50575a")
    k.material("rubble", "#a59b87", pattern="ashlar", size=(0.52, 0.31), line=0.035, color2="#7d735f", vary=0.34)
    k.material("ruin", "#a39884", pattern="ashlar", size=(0.46, 0.27), line=0.04, color2="#756b5a", vary=0.36)
    k.material("crown", "#8d8371", vary=0.3)
    k.material("ashlar", "#bdb29b", pattern="ashlar", size=(0.85, 0.36), line=0.01, color2="#9f9377", vary=0.13)
    k.material("carved", "#c4b89c", vary=0.1)
    k.material("orange", "#b9795a", vary=0.1)
    k.material("paving", "#a39d90", pattern="ashlar", size=(0.9, 0.6), line=0.01, color2="#7f796d", vary=0.1)
    k.material("glass", "#3a3631", rough=0.12, kind="window", pattern="panes", size=(1.14, 2.6), line=0.09, color2="#6b4a2e", lit=0.45)
    k.material("bronze", "#5b4a3b", rough=0.1, kind="window", pattern="panes", size=(1.6, 1.325), line=0.08, color2="#3a2b20", lit=0.4)
    k.material("shop", "#443a31", rough=0.1, kind="window", pattern="panes", size=(1.27, 2.6), line=0.09, color2="#6d5335", lit=0.85)
    k.material("leaded", "#3f4348", rough=0.2, kind="window", pattern="panes", size=(0.16, 0.2), line=0.02, color2="#23262a", lit=0.2)
    k.material("door", "#4b3a2b", rough=0.4, pattern="panes", size=(0.9, 2.4), line=0.1, color2="#2c2119")
    k.material("iron", "#2a2826", rough=0.6, metal=0.4)
    k.material("green", "#3e4f34", vary=0.3)


# ---- the new wings -----------------------------------------------------------------------------------------------------------------------

def bays(k, a, b, at, h, inset=INSET):
    """Front of a new wing from a to b (outside right of the line): bays of glass at the distances `at` from a, folded concrete between them, steep tiled roof with two rows of dormers.
    h: heights (foot, skirt, low, high, top). The roof plane itself is made by steep()."""
    z0, zs, zl, zh, zt = (h[q] for q in ("foot", "skirt", "low", "high", "top"))
    slope = inset / (zt - zs)
    back = lambda z: (z - zs) * slope                                       # depth of the roof plane at height z
    g, f = 0.80, 0.92                                                       # half width of the glass, of glass and fins
    with k.along(a, b) as L:
        if k.lod == 2:
            with k.use("bays_far"):
                k.face([[0, 0, z0], [L, 0, z0], [L, 0, zs], [0, 0, zs]], uv=[[-at[0], 1], [L - at[0], 1], [L - at[0], 9], [-at[0], 9]])
                y = 0.05                                                    # the dormers: one sheet in front of the roof
                k.face([[at[0] - 1, y, zs], [at[-1] + 1, y, zs], [at[-1] + 1, back(zl) * 0.75, zh], [at[0] - 1, back(zl) * 0.75, zh]], uv=[[-1, 1], [at[-1] - at[0] + 1, 1], [at[-1] - at[0] + 1, 6], [-1, 6]])
            return
        edges = [0.0, *[q for c in at for q in (c - f, c + f)], L]
        with k.use("concrete"):
            for i in range(0, len(edges), 2):                               # the folds
                u, w = edges[i], edges[i + 1]
                s = min(0.75, (w - u) * 0.4)
                end = i in (0, len(edges) - 2)                              # the panels at the corners are flat
                p = [(u, 0), (w, 0)] if end else [(u, 0), (u + s, DEEP), (w - s, DEEP), (w, 0)]
                for (x0, y0), (x1, y1) in zip(p[:-1], p[1:]):
                    k.face([[x0, y0, z0], [x1, y1, z0], [x1, y1, zs], [x0, y0, zs]])
                if not end:
                    with k.use("darkmetal"):                                # underside of the roof's edge over the fold
                        k.flat(p, zs, up=False)
            for c in at:
                for s in (-1, 1):                                           # fins beside the glass, going on as cheeks of the dormers
                    x0, x1 = sorted((c + s * g, c + s * f))
                    k.face([[x0, 0, z0], [x1, 0, z0], [x1, 0, zl], [x0, 0, zl]])
                    k.face([[x0, back(zl), zl], [x1, back(zl), zl], [x1, back(zl), zh], [x0, back(zl), zh]])
                    x = c + s * f
                    low = [[x, 0, zs], [x, back(zl), zl], [x, 0, zl]]
                    top = [[x, back(zl), zl], [x, back(zh), zh], [x, back(zl), zh]]
                    for q in (low, top):
                        k.face(q if s > 0 else q[::-1])
                    if k.lod == 0:                                          # inner side of the fins
                        x = c + s * g
                        for y, za, zb in ((0, z0, zl), (back(zl), zl, zh)):
                            q = [[x, y, za], [x, y, zb], [x, y + 0.2, zb], [x, y + 0.2, za]]
                            k.face(q if s > 0 else q[::-1])
        gy = 0.2 if k.lod == 0 else 0.0
        for c in at:
            with k.use("bronze"):
                k.mesh([[c - g, gy, z0], [c + g, gy, z0], [c + g, gy, zl], [c - g, gy, zl]], [[0, 1, 2], [0, 2, 3]], uv=[[0, z0], [1.6, z0], [1.6, zl], [0, zl]], aux=k.rng.random())
                y = back(zl) + gy
                k.mesh([[c - g, y, zl], [c + g, y, zl], [c + g, y, zh], [c - g, y, zh]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [1.6, 0], [1.6, zh - zl], [0, zh - zl]], aux=k.rng.random())
            with k.use("darkmetal"):
                k.face([[c - f, 0, zl], [c + f, 0, zl], [c + f, back(zl), zl], [c - f, back(zl), zl]])
                k.face([[c - f, back(zl), zh], [c + f, back(zl), zh], [c + f, back(zh), zh], [c - f, back(zh), zh]])
                for y, z in ((0, z0), (0, zl), (back(zl), zh)) if k.lod == 0 else ():
                    k.face([[c - f, y, z - 0.02], [c - f, y + gy, z - 0.02], [c + f, y + gy, z - 0.02], [c + f, y, z - 0.02]])


def steep(k, ring, h, inset, inner=None, skip=(), at=None):
    """Steep tiled roof over a footprint (counter-clockwise corners): each side rises from the skirt to the top, `inset` metres inwards or to the corners `inner`.
    at: side -> places of its bays, where the glass goes on through the lower edge of the roof. -> ring at the top."""
    r = np.asarray(ring, float)
    inner = np.asarray(s8.inset(ring, inset) if inner is None else inner, float)
    rise = h["top"] - h["skirt"]
    for i in range(len(r)):
        j = (i + 1) % len(r)
        if i in skip:
            continue
        L = math.dist(r[i], r[j])
        d = (r[j] - r[i]) / L
        s0, s1 = float((inner[i] - r[i]) @ d), float((inner[j] - r[i]) @ d)
        deep = abs(float(d[0] * (inner[i] - r[i])[1] - d[1] * (inner[i] - r[i])[0]))
        gaps = sorted((at or {}).get(i, ())) if k.lod < 2 else []
        low = 0.24 / deep if gaps else 0.0                                   # share of the slope that lies in front of the glass
        up = math.hypot(deep, rise)
        with k.along(r[i], r[j], h["skirt"]):
            q = lambda s, f: [s + (s0 * f if s < 0.01 else (s1 - L) * f if s > L - 0.01 else 0), deep * f, rise * f]
            with k.use("tiles"):
                k.face([q(0, low), q(L, low), q(L, 1), q(0, 1)], uv=[[s0 * low, up * low], [L + (s1 - L) * low, up * low], [s1, up], [s0, up]])
            edge = [0, *[s for c in gaps for s in (c - 0.92, c + 0.92)], L]
            for u, w in zip(edge[::2], edge[1::2]):
                if low:
                    with k.use("tiles"):
                        k.face([q(u, 0), q(w, 0), q(w, low), q(u, low)], uv=[[u, 0], [w, 0], [w, up * low], [u, up * low]])
                if k.lod < 2:
                    with k.use("darkmetal"):                                 # edge of the roof
                        k.face([[u, -0.04, -0.16], [w, -0.04, -0.16], [w, 0, 0.02], [u, 0, 0.02]])
    return inner


def base(k, ring, z0, z1, mat="shop", skip=()):
    """Glazed ground floor that stands back under the wings."""
    with k.use(mat):
        n = len(ring)
        for i in range(n):
            if i in skip:
                continue
            with k.along(ring[i], ring[(i + 1) % n]) as L:
                k.mesh([[0, 0, z0], [L, 0, z0], [L, 0, z1], [0, 0, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [L, 0], [L, z1 - z0], [0, z1 - z0]], aux=k.rng.random())
                if k.lod == 0:
                    with k.use("concrete"):
                        m = max(2, round(L / (2 * P)) + 1)
                        for x in np.linspace(0.3, L - 0.3, m):
                            k.box(0.5, 0.3, z1 - z0, x, -0.14, z0, top=False)


def main_wing(k):
    x0, y0, x1, y1 = BLOCK
    south = [y0 + 5.94 + P * i for i in range(8)] + [22.2, 26.1]              # places of the bays along the sides, y
    river = [55.72 - P * i for i in range(17)]
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    low = dict(MAIN, foot=-0.15)                                              # the ground falls towards the river
    m = 19.1                                                                  # end of the terrace on the side of the church square
    bays(k, (x1, y0), (x1, m), [y - y0 for y in south if y < m], MAIN, SOUTH)
    bays(k, (x1, m), (x1, y1), [y - m for y in south if y > m], low, SOUTH)
    bays(k, (x1, y1), (x0, y1), [x1 - x for x in river], low, RIVER)
    bays(k, (x0, y1), (x0, y0), [y1 - y for y in reversed(south)], MAIN, WEST)
    inner = steep(k, ring, MAIN, 0, [(x0 + WEST, y0), (x1 - SOUTH, y0), (x1 - SOUTH, y1 - RIVER), (x0 + WEST, y1 - RIVER)], (0,),
                  {1: [y - y0 for y in south], 2: [x1 - x for x in river], 3: [y1 - y for y in south]})
    g = 1.9                                                                   # the ground floor stands back
    base(k, [(x0 + g, y0), (x1 - g, y0), (x1 - g, y1 - g), (x0 + g, y1 - g)], -3.6, MAIN["foot"], skip=(0,))
    with k.use("concrete"):
        k.flat(shapely.box(x0, y0, x1, m), MAIN["foot"], up=False)
        k.flat(shapely.box(x0, m, x1, y1), low["foot"], up=False)
        k.face([(x1 - g, m, low["foot"]), (x1, m, low["foot"]), (x1, m, MAIN["foot"]), (x1 - g, m, MAIN["foot"])])
    top = Polygon([(x0 + WEST, HIP[1]), HIP, tuple(inner[2]), tuple(inner[3])])
    well = shapely.box(*WELL)
    with k.use("sheet"):
        k.flat(top.difference(well), ROOF)
    c = [(WELL[0], WELL[1]), (WELL[2], WELL[1]), (WELL[2], WELL[3]), (WELL[0], WELL[3])]
    for a, b in zip(c, c[1:] + c[:1]):                                        # inner court, seen from its middle
        with k.along(b, a) as L:
            with k.use("bays_far" if k.lod else "concrete"):
                k.face([[0, 0, 0], [L, 0, 0], [L, 0, ROOF], [0, 0, ROOF]])
            if k.lod == 0:
                m = int(L / P)
                for i in range(m):
                    s = L * (i + 0.5) / m
                    with k.use("bronze"):
                        k.mesh([[s - 0.8, -0.06, 0], [s + 0.8, -0.06, 0], [s + 0.8, -0.06, 18], [s - 0.8, -0.06, 18]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [1.6, 0], [1.6, 18], [0, 18]], aux=k.rng.random())
    with k.use("sheet"):
        k.flat(shapely.box(*WELL), 0.05)
    # storey on the roof (sky bar) and boxes of the machines
    a = (-2.0, 1.0, 36.0, 19.5)
    with k.use("bronze"):
        k.prism(shapely.box(*a), ROOF, ROOF + 2.5, top=False)
    with k.use("darkmetal"):
        k.prism(shapely.box(a[0] - 1.6, a[1] - 1.0, a[2] + 1.6, a[3] + 1.6), ROOF + 2.5, ROOF + 2.95, bottom=k.lod < 2)
    if k.lod < 2:
        with k.use("concrete"):
            for x, y, w, d, h in ((12, -9, 4.2, 7.5, 2.4), (24.5, -10, 2.0, 5.5, 1.5), (50.5, 4.5, 2.4, 22.0, 1.3), (3.0, -14.0, 3.0, 3.0, 1.6)):
                k.box(w, d, h, x, y, ROOF)


def north_wing(k):
    h = WING
    ys, yr = -32.5, 18.1                                                     # fronts to the street and to the river
    xl, xr, xe = -71.4, -29.9, -16.5                                         # left end; right end at the street; right end at the river
    c0, c1 = -54.0, -36.6                                                    # the part between the two courts
    yi, yo = -19.3, 5.7                                                      # inner fronts of the two long parts
    ring = [(xl, ys), (xr, ys), (xr, -26.6), (c1, yi - 0.3), (c1, yo), (xe, yo), (xe, yr), (xl, yr), (xl, yo), (c0, yo), (c0, yi), (xl, yi)]
    street = [-32.0 - 3.72 * i for i in range(11)]
    river = [xe - 4.3 - P * i for i in range(13)]
    bays(k, (xl, ys), (xr, ys), sorted(x - xl for x in street), h)
    bays(k, (xe, yr), (xl, yr), [xe - x for x in river], h)
    bays(k, (c0, yo), (c0, yi), [2.6 + P * i for i in range(6)], h)
    with k.use("concrete"):                                                  # plain walls
        for i in (1, 2, 3, 4, 5, 7, 8, 10, 11):
            with k.along(ring[i], ring[(i + 1) % 12]) as L:
                k.face([[0, 0, h["foot"]], [L, 0, h["foot"]], [L, 0, h["skirt"]], [0, 0, h["skirt"]]])
                if k.lod == 0 and i in (7, 11):                              # upright joints of the end walls
                    with k.use("darkmetal"):
                        for x in np.arange(1.2, L - 0.4, 1.2):
                            k.face([[x - 0.02, -0.01, h["foot"]], [x + 0.02, -0.01, h["foot"]], [x + 0.02, -0.01, h["skirt"]], [x - 0.02, -0.01, h["skirt"]]])
        k.flat(Polygon(ring).buffer(-0.02), h["foot"], up=False)
    over = 1.3
    eave = [ring[0], (xr + over, ys), (xr + over, -26.6), *ring[3:]]
    with k.use("darkmetal"):
        k.flat(shapely.box(xr, ys - 0.05, xr + over + 0.05, -26.6), h["skirt"] - 0.16, up=False)
    inner = steep(k, eave, h, INSET, at={0: [x - xl for x in street], 6: [xe - x for x in river], 9: [2.6 + P * i for i in range(6)]})
    with k.use("sheet"):
        k.flat(Polygon(inner), h["top"])
    if k.lod == 0:                                                           # louvres in the roof of the end towards the car park
        with k.along(ring[7], ring[8]) as L, k.use("darkmetal"):
            for z in (8.0, 10.3):
                b = lambda q: (q - h["skirt"]) * INSET / (h["top"] - h["skirt"]) - 0.08
                k.face([[3.0, b(z), z], [5.2, b(z), z], [5.2, b(z + 1.8), z + 1.8], [3.0, b(z + 1.8), z + 1.8]])
    g = 1.7
    foot = [(xl + g, ys + g + 0.6), (xr - 0.8, ys + g + 0.6), (xr - 0.8, -26.9), (c1 - 0.6, yi - 0.6), (c1 - 0.6, yo + 0.8), (xe - g, yo + 0.8), (xe - g, yr - g), (xl + g, yr - g), (xl + g, yo + g), (c0 + 0.5, yo + g), (c0 + 0.5, yi - g), (xl + g, yi - g)]
    base(k, foot, -3.4, h["foot"])
    if k.lod < 2:
        with k.use("concrete"):
            for x, y, w, d, t in ((-46.5, -17.0, 2.4, 2.4, 1.3), (-46.5, -25.0, 4.6, 2.6, 1.6), (-39.8, -18.5, 1.6, 3.6, 1.4)):
                k.box(w, d, t, x, y, h["top"])
        with k.use("shop"):
            for y in (-2.0, -7.7, -13.4):                                    # roof lights
                k.box(3.0, 4.2, 0.5, -39.8, y, h["top"])
    # terrace on the castle wall below the river front
    wall = [(xe - 1.2, 22.6), (xl + 1.0, 22.9)]
    with k.use("ruin"):
        with k.along(wall[0], wall[1]) as L:
            k.face([[0, 0, DOWN], [L, 0, DOWN], [L, 0, -1.0], [0, 0, -1.0]])
            k.box(L, 0.45, 0.02, L / 2, 0.22, -1.02)
            k.face([[L, 0.45, -2.0], [0, 0.45, -2.0], [0, 0.45, -1.0], [L, 0.45, -1.0]])
        with k.along(wall[1], (xl + 1.0, yo + 2)) as L:
            k.face([[0, 0, DOWN], [L, 0, DOWN + 11], [L, 0, -1.6], [0, 0, -1.0]])
    with k.use("paving"):
        k.flat(Polygon([(xl + 1.0, yr - g - 0.5), (xe - 1.2, yr - g - 0.5), (xe - 1.2, 22.2), (xl + 1.0, 22.5)]), -2.0)


# ---- the old front -----------------------------------------------------------------------------------------------------------------------

def old_window(k, x):
    """Everything above one another on an axis of the old front, except the openings themselves."""
    for z, h in ((-1.41, 2.33), (3.67, 1.67), (7.59, 1.63), (11.46, 1.53)):
        s8.frame(k, rect(x, z, 1.14, h), 0.17, 0.07)
    s8.sill(k, x, -1.41, 1.6, 0.16, 0.14)
    s8.sill(k, x, 3.67, 1.7, 0.2, 0.16)
    s8.sill(k, x, 7.59, 1.7, 0.2, 0.16)
    s8.block(k, x - 0.8, x + 0.8, 5.5, 6.15, 0.07)
    s8.hood(k, x, 6.15, 2.0, "triangle", 0.34, 0.16, 0.42)
    s8.block(k, x - 0.75, x + 0.75, 7.05, 7.43, 0.06)
    if k.lod == 0:
        for s in (-1, 1):
            kb.garland(k, x + s * 0.38, 6.08, 0.62, 0.2, 0.11, 0.13)
        kb.garland(k, x, 10.22, 1.35, 0.36, 0.14, 0.1, ends=0.4)


def entablature(k, path):
    """Frieze band and main cornice along a path at the level of the walls."""
    k.sweep([(-0.13, 0), (0.1, 0.02), (0.1, 0.42), (0.2, 0.5), (0.2, 0.72), (0.34, 0.86), (0, 0.98)] if k.lod == 0 else [(-0.13, 0), (0.2, 0.1), (0.3, 0.9), (0, 0.98)], path, z=10.42)
    prof = [(-0.13, 0), (0.12, 0.03), (0.16, 0.3), (0.3, 0.42), (0.34, 0.62), (0.78, 0.72), (0.8, 1.05), (0.95, 1.3), (1.0, 1.6), (0, 1.72)]
    k.sweep(prof if k.lod == 0 else [(-0.13, 0), (0.3, 0.5), (0.95, 1.0), (1.0, 1.6), (0, 1.72)], path, z=EAVE)


def old_front(k):
    L = math.dist(A, B)
    RIS = 18.0                                                               # width of the projecting middle of the old college
    with k.along(A, B):
        ops = [rect(x, z, 1.14, h) for x in AXES for z, h in ((-1.41, 2.33), (3.67, 1.67), (7.59, 1.63), (11.46, 1.53))]
        door = AXES[4]
        ops = [o for o in ops if not (abs(o[0].centroid.x - door) < 0.1 and o[0].centroid.y < 1)] + [rect(door, -1.75, 2.6, 2.9, "door")]
        with k.use("plaster"):
            if k.lod < 2:
                k.wall(L, EAVE + 5.5, ops, 0.22, 0, -5.5)
            else:                                                            # far away: windows are dark sheets
                k.face([[0, 0, -3], [L, 0, -3], [L, 0, EAVE], [0, 0, EAVE]])
        if k.lod == 2:
            with k.use("glass"):
                for z, h in ((-1.41, 2.33), (3.67, 1.67), (7.59, 1.63), (11.46, 1.53)):
                    for x in AXES:
                        k.face([[x - 0.6, -0.03, z], [x + 0.6, -0.03, z], [x + 0.6, -0.03, z + h], [x - 0.6, -0.03, z + h]])
            with k.use("trim"):
                k.box(L + 1, 1.3, 1.3, L / 2 + 0.5, -0.3, EAVE + 0.4, bottom=True)
        else:
            with k.use("limestone"):
                s8.block(k, 0, L, -3.2, -1.62, 0.1)
            with k.use("trim"):
                for x in AXES:
                    old_window(k, x)
                pil = [0.95, 6.05, 12.35, 17.05] + [x + 2.355 for x in AXES[3:-1]] + [L - 0.95]
                for i, x in enumerate(pil):
                    kb.pillar(k, x, -1.62, 10.45, 1.25, 0.2 if i > 3 else 0.26, 1.05, foot=1.3)
                    s8.block(k, x - 0.8, x + 0.8, 11.4, EAVE, 0.1)
                    kb.panel(k, x - 0.62, x + 0.62, 11.62, 13.1, 0.06, 0.14)
                for x in AXES[3:]:                                           # fields beside the windows of the attic storey
                    for s in (-1, 1):
                        s8.block(k, x + s * 1.2 - 0.38, x + s * 1.2 + 0.38, 11.46, 13.02, 0.05)
                turn = math.atan2(RETURN[1] - B[1], RETURN[0] - B[0]) - math.atan2(B[1] - A[1], B[0] - A[0])
                R = math.dist(B, RETURN)
                entablature(k, [(0, -0.12), (RIS, -0.12), (RIS, 0), (L, 0), (L + R * math.cos(turn), R * math.sin(turn))])
                s8.modillions(k, [(0, -0.12), (RIS, -0.12)], 0.62, 0.24, 0.62, 0.26, z=EAVE + 0.44, inset=0.5)
        with k.use("limestone"):                                             # attic with garland, figures and urns
            k.box(RIS - 0.6, 0.6, 1.3, RIS / 2, 0.1, CORNICE)
            k.box(8.6, 0.8, 1.45, 9.2, 0.05, CORNICE + 1.3, top=False)
            if k.lod < 2:
                s8.block(k, 4.9, 13.5, CORNICE, CORNICE + 2.4, 0.35)
                k.sweep([(0, 0), (0.2, 0.1), (0.22, 0.24), (0, 0.3)], [(4.9, 0.45), (4.9, -0.35), (13.5, -0.35), (13.5, 0.45)], z=CORNICE + 2.42)
                k.flat(s8.box_poly(4.9, -0.35, 13.5, 0.45), CORNICE + 2.72)
        with k.use("statue"):
            if k.lod == 0:
                with k.at(0, -0.35, 0):
                    for s in (-1, 1):
                        kb.garland(k, 9.2 + s * 1.55, CORNICE + 1.75, 3.0, 0.5, 0.3, 0.2, ends=0.75)
                    s8.relief(k, Polygon([(9.2 + 0.34 * math.cos(a), CORNICE + 1.8 + 0.34 * math.sin(a)) for a in np.linspace(0, 6.283, 9)[:-1]]), 0.26)
            if k.lod < 2:
                with k.nocollide():
                    k.statue(1.25, "seated", 7.5, 0, CORNICE + 2.7, res=0.06, tris=420)
                    k.statue(1.75, "standing", 11.2, 0, CORNICE + 2.7, res=0.06, tris=420)
                    k.lathe([(0.2, 0), (0.3, 0.12), (0.44, 0.55), (0.5, 0.75), (0.34, 1.0), (0, 1.1)], 9, 9.35, 0, CORNICE + 2.7)
                    for x in (2.4, 16.0):
                        k.lathe([(0.32, 0), (0.18, 0.12), (0.5, 0.5), (0.42, 0.75), (0.2, 0.9), (0.24, 1.05), (0, 1.3)], 9, x, 0, CORNICE + 1.3)
        with k.use("darkmetal"):
            k.box(L + 0.97, 0.14, 0.12, L / 2 + 0.485, -0.95, CORNICE - 0.05)
        with k.use("plaster"):                                               # end of the wall beside the tower, which stands back a little
            k.face([(0, 0.4, -5.5), (0, 0, -5.5), (0, 0, CORNICE), (0, 0.4, CORNICE)])
    # return towards the church square
    p, q = B, RETURN
    with k.along(p, q) as R:
        with k.use("plaster"):
            k.wall(R, EAVE + 5.5, [rect(4.2, z, 1.14, h) for z, h in ((-1.41, 2.33), (3.67, 1.67), (7.59, 1.63), (11.46, 1.53))], 0.22, 0, -5.5)
        with k.use("limestone"):
            s8.block(k, 0, R, -3.2, -1.62, 0.1)
        with k.use("trim"):
            if k.lod == 2:
                k.box(R, 1.0, 1.3, R / 2, -0.5, EAVE + 0.4, bottom=True)
            else:
                old_window(k, 4.2)
                for x in (0.95, R - 0.95):
                    kb.pillar(k, x, -1.62, 10.45, 1.25, 0.2, 1.05, foot=1.3)
                    s8.block(k, x - 0.8, x + 0.8, 11.4, EAVE, 0.1)
    with k.use("plaster"):                                                   # end of the old house, higher than the edge of the new roof beside it
        k.face([(59.97, -16.7, CORNICE), (54.0, -16.7, CORNICE), (54.0, -16.7, ROOF), (HIP[0], -16.7, ROOF)])
        k.face([(59.0, -16.7, -3), (54.0, -16.7, -3), (54.0, -16.7, CORNICE), (59.0, -16.7, CORNICE)])
        k.face([(A[0], HIP[1], CORNICE), (A[0], A[1] - 0.95, CORNICE), (A[0], HIP[1], ROOF)])
    with k.use("tiles"):                                                     # slopes to the street and to the church square
        z = CORNICE - 0.12
        corner = (B[0] + 0.97, B[1] - 0.97, z)
        k.face([(A[0], A[1] - 0.95, z), corner, (*HIP, ROOF), (A[0], HIP[1], ROOF)])
        k.face([corner, (59.97, -16.7, z), (HIP[0], -16.7, ROOF), (*HIP, ROOF)])
    with k.use("concrete"):                                                  # the new wing stands out a little
        k.face([(59.0, -16.62, -3), (59.6, -16.62, -3), (59.6, -16.62, MAIN["skirt"]), (59.0, -16.62, MAIN["skirt"])])
        k.face([(59.0, -16.62, MAIN["skirt"]), (59.6, -16.62, MAIN["skirt"]), (59.0, -16.62, MAIN["skirt"] + 1.4)])
    # entrance roof (2024: a flat wedge covered with grey metal)
    with k.along(A, B):
        c = AXES[4]
        with k.use("canopy"):
            x0, x1, y0, z0, z1 = c - 6.2, c + 6.2, -6.4, 2.35, 3.3
            v = [(x0, 0, z0 - 0.35), (x1, 0, z0 - 0.35), (x1, y0, z0 + 0.25), (x0, y0, z0 + 0.25), (x0, 0, z1 - 0.15), (x1, 0, z1 - 0.15), (x1, y0, z1), (x0, y0, z1)]
            for f in ((0, 1, 2, 3), (3, 2, 6, 7), (4, 7, 6, 5), (3, 7, 4, 0), (1, 5, 6, 2)):
                k.face([v[i] for i in f])
        k.lamp(c, -3.0, 1.7, 26)
        if k.lod == 0:
            with k.use("iron"):
                for s in (-1, 1):
                    k.box(0.16, 0.16, 3.9, c + s * 5.4, -5.6, -1.9)


# ---- the tower --------------------------------------------------------------------------------------------------------------------------------

TX, TY, TW, TD = -21.7, -24.63, 10.45, 9.5                                  # middle of its front, width, depth
CAP_Y, CAP_EAVE, CAP_TOP = -20.9, 30.0, 37.0                                 # axis of the cap, its eaves and its point


def tower_window(k, x, z, h):
    """Window with two lights under a hood of two curves that meet in a point."""
    if k.lod == 2:
        return
    with k.use("carved"):
        s8.block(k, x - 1.12, x + 1.12, z - 0.18, z, 0.16)
        for s in (-1, 1):
            s8.block(k, x + s * 0.98 - 0.14, x + s * 0.98 + 0.14, z, z + h - 0.9, 0.12)
        t = np.linspace(0, 1, 5)
        curve = [(1.12 - 1.12 * a, z + h - 0.85 + 1.05 * a ** 1.7) for a in t]
        top = [(x + q, zz + 0.2) for q, zz in curve] + [(x - q, zz + 0.2) for q, zz in curve[::-1][1:]]
        low = [(x + q * 0.92, zz - 0.06) for q, zz in curve] + [(x - q * 0.92, zz - 0.06) for q, zz in curve[::-1][1:]]
        s8.relief(k, Polygon(top + low[::-1]).buffer(0), 0.24)
        hole = shapely.union_all([Polygon(s4.lancet(x + s * 0.42, z, 0.62, h - 1.0, 1.0, 4)) for s in (-1, 1)])
        if k.lod == 0:
            s8.relief(k, s8.box_poly(x - 0.84, z, x + 0.84, z + h - 0.75).difference(hole), 0.06)
    with k.use("leaded"):
        k.face([[x - 0.8, -0.012, z], [x + 0.8, -0.012, z], [x + 0.8, -0.012, z + h - 1.0], [x - 0.8, -0.012, z + h - 1.0]])


def king(k):
    """Relief of King Matthias (copy of the one at Bautzen): sill with openwork, throne niche between side fields, gable with spire."""
    if k.lod == 2:
        with k.use("carved"):
            k.box(3.6, 0.4, 5.0, 0, -0.2, 0.9)
        return
    with k.use("carved"):
        s8.block(k, -2.25, 2.25, 1.35, 1.75, 0.5)
        s8.block(k, -2.05, 2.05, 0.85, 1.35, 0.32)
        s8.block(k, -2.0, 2.0, 1.75, 4.3, 0.16)
        for x in (-2.0, -0.95, 0.95, 2.0):
            s8.block(k, x - 0.13, x + 0.13, 1.75, 4.9 if abs(x) < 1.5 else 4.3, 0.34)
        s8.block(k, -1.3, 1.3, 4.75, 5.35, 0.42)
        s8.relief(k, Polygon([(-1.2, 5.35), (1.2, 5.35), (0.24, 7.0), (0.14, 8.7), (0, 9.5), (-0.14, 8.7), (-0.24, 7.0)]), 0.3)
        if k.lod == 0:
            for s in (-1, 1):                                                # curved gables of the side fields
                s8.relief(k, Polygon([(s * 0.95, 4.3), (s * 2.0, 4.3), (s * 1.75, 4.5), (s * 1.35, 4.85), (s * 1.05, 5.5)][::s]).buffer(0), 0.2)
                for i in range(6):
                    s8.block(k, s * 1.48 - 0.34, s * 1.48 + 0.34, 1.95 + i * 0.38, 2.2 + i * 0.38, 0.24)
                for i in range(4):
                    t = i / 4
                    x = s * (1.2 - 0.9 * t)
                    s8.block(k, x - 0.13, x + 0.13, 5.4 + 1.5 * t, 5.66 + 1.5 * t, 0.38)
            for i in range(9):
                s8.block(k, -2.1 + i * 0.5, -1.86 + i * 0.5, 1.4, 1.68, 0.58)
    with k.use("statue"), k.nocollide():
        k.statue(2.3, "seated", 0, -0.42, 1.8, res=0.07, tris=700) if k.lod == 0 else k.box(0.9, 0.5, 2.0, 0, -0.35, 1.8)


def octagon(r, turn=22.5):
    return [(r * math.cos(math.radians(a + turn)), r * math.sin(math.radians(a + turn))) for a in range(-90, 270, 45)]


def tower(k):
    c = Polygon([(-TW / 2, 0), (TW / 2, 0), (TW / 2, TD), (-TW / 2, TD)])
    with k.at(TX, TY, 0):
        with k.use("rubble"):
            k.prism(c.buffer(0.14, join_style="mitre"), -5.5, 6.4, top=k.lod < 2)
        with k.use("ashlar"):
            k.prism(c, 6.4, 20.0, top=False)
        with k.use("carved"):
            if k.lod < 2:
                ring = list(c.exterior.coords)[:-1]
                k.sweep([(0, 0), (0.16, 0.12), (0.16, 0.2), (0, 0.32)], ring, closed=True, z=13.45)
                k.sweep([(0, 0), (0.14, 0.1), (0.3, 0.22), (0.3, 0.36), (0, 0.4)], ring, closed=True, z=19.65)
            tower_window(k, -0.15, 14.2, 4.7)
            tower_window(k, -0.15, 7.8, 4.7)
        with k.at(0.1, -0.14, 0):
            king(k)
        if k.lod == 0:
            with k.use("iron"):                                              # anchors
                for x in (-3.6, 3.75):
                    for a, b in (((0, 6.6), (0, 7.8)), ((0, 7.8), (-0.35, 8.3)), ((0, 7.8), (0.35, 8.3)), ((0, 6.6), (-0.32, 6.15)), ((0, 6.6), (0.32, 6.15))):
                        k.beam((x + a[0], -0.1, a[1]), (x + b[0], -0.1, b[1]), 0.1, 0.1)
        with k.use("tiles"):
            sq = [(-TW / 2 - 0.3, -0.3), (TW / 2 + 0.3, -0.3), (TW / 2 + 0.3, TD + 0.3), (-TW / 2 - 0.3, TD + 0.3)]
            k.frustum(sq, 1.35, 0.7, z=20.05, top=True)
            with k.use("darkmetal"):
                k.flat(sq, 20.05, up=False)
        with k.use("concrete"):
            for x, y, a in ((-5.0, 3.1, 90), (3.5, 0.65, 45)) if k.lod < 2 else ():       # upright blades beside the cap
                with k.at(x, y, 0, yaw=a):
                    q = [(-0.12, -0.36), (0.12, -0.36), (0.12, 0.36), (-0.12, 0.36)]
                    k.prism(q, 19.8, 24.6, top=False)
                    k.pyramid(q, 1.1, z=24.6, apex=(0, 0.3))
        with k.at(-0.2, CAP_Y - TY, 0):                                       # cap of 1977
            o = octagon(3.55)
            with k.use("bronze"):
                k.prism(o, 20.6, CAP_EAVE, top=False)
            with k.use("concrete"):
                if k.lod == 2:
                    k.prism(octagon(3.75), 20.4, 28.6, top=False)
                for i in range(8) if k.lod < 2 else ():                      # folded plates round the corners, their tops cut askew
                    a = math.radians(-90 + 22.5 + 45 * i)
                    d = np.array([math.cos(a), math.sin(a)])
                    p = np.array(octagon(4.0)[i])
                    e0, e1 = (np.array(octagon(4.0)[(i - 1) % 8]) - p), (np.array(octagon(4.0)[(i + 1) % 8]) - p)
                    l, r = p + e0 / np.linalg.norm(e0) * 1.08, p + e1 / np.linalg.norm(e1) * 1.08
                    top = 29.2 if i % 2 else 28.7
                    il, ir = l - d * 0.45, r - d * 0.45
                    k.face([[*l, 20.5], [*p, 20.5], [*p, top], [*l, top - 0.7]]); k.face([[*p, 20.5], [*r, 20.5], [*r, top - 0.7], [*p, top]])
                    k.face([[*r, 20.5], [*ir, 20.5], [*ir, top - 0.7], [*r, top - 0.7]]); k.face([[*il, 20.5], [*l, 20.5], [*l, top - 0.7], [*il, top - 0.7]])
                    k.face([[*l, top - 0.7], [*p, top], [*il, top - 0.4]]); k.face([[*p, top], [*r, top - 0.7], [*ir, top - 0.4]]); k.face([[*p, top], [*ir, top - 0.4], [*il, top - 0.4]])
            with k.use("tiles"):
                q = octagon(4.5)
                for i in range(8):
                    a, b = q[i], q[(i + 1) % 8]
                    k.face([[*a, CAP_EAVE], [*b, CAP_EAVE], [0, 0, CAP_TOP]], uv=[[0, 0], [3.4, 0], [1.7, 8.4]])
            with k.use("darkmetal"):
                k.flat(q, CAP_EAVE, up=False)
                if k.lod == 0:
                    k.sweep([(-0.3, 0), (0.08, 0.02), (0.06, 0.22), (0, 0.24)], q, closed=True, z=CAP_EAVE - 0.15)
                    k.sphere(0.09, z=CAP_TOP, n=6)
        # stair turret on the side of the main wing
        with k.at(TW / 2 + 0.6, TD - 1.7, 0):
            with k.use("concrete"):
                k.prism(octagon(1.35), 0, 27.4, top=False)
            with k.use("darkmetal"):
                k.flat(octagon(1.55), 27.4, up=False)
                k.pyramid(octagon(1.55), 2.6, z=27.4)


# ---- ruins of the church between the wings ---------------------------------------------------------------------------------------------------

def church(k):
    floor = -1.0
    xw = -16.6                                                               # wall of the nave
    y0, y1 = -13.0, 8.0
    with k.use("paving"):
        k.flat([(-25, -15.2), (BLOCK[0] + 2, -15.2), (BLOCK[0] + 2, 21.0), (-12.0, 24.4), (-15.2, 24.4), (-17.2, 20.6), (-17.2, 9.0), (-25, 9.0)], floor)
    n = 4
    s = (y1 - y0) / n
    if k.lod < 2:
        with k.along((xw + 0.45, y0), (xw + 0.45, y1)) as L:                 # seen from the nave
            with k.use("orange"):
                ops = [pointed(s * (i + 0.5), 3.4, 1.15, 4.0, n=4) for i in range(n - 1)]
                k.wall(L, 11.0, ops, 0.9, 0, floor)
            with k.use("carved"):
                for i in range(n + 1):
                    k.lathe([(0.34, floor), (0.34, 6.6), (0.5, 7.2), (0.3, 7.6), (0.24, 10.6)], 6, s * i, -0.05)
                for i in range(n):                                           # vault cells of 1977: shells that rise from the shafts to a point in front of the wall
                    a, b = s * i + 0.2, s * (i + 1) - 0.2
                    m = (a + b) / 2
                    t = np.linspace(0, 1, 6)
                    arch = [(a + (m - a) * math.sin(q * math.pi / 2) ** 0.9, 7.4 + 3.4 * (1 - math.cos(q * math.pi / 2)) ** 0.75) for q in t]
                    arch += [(2 * m - x, z) for x, z in arch[::-1][1:]]
                    tip = (m, -4.0, 12.6)
                    for (xa, za), (xb, zb) in zip(arch[:-1], arch[1:]):
                        k.face([(xb, -0.05, zb), tip, (xa, -0.05, za)])
                        with k.use("sheet"):
                            k.face([(xa, -0.05, za + 0.12), (tip[0], tip[1], tip[2] + 0.05), (xb, -0.05, zb + 0.12)])
        with k.along((xw - 0.45, y1), (xw - 0.45, y0)) as L, k.use("ruin"):  # seen from the cloister
            k.wall(L, 11.0, [pointed(L - s * (i + 0.5), 3.4, 1.15, 4.0, "open", 4) for i in range(n - 1)], 0.02, 0, floor)
            k.box(L, 0.9, 0.3, L / 2, 0.45, 10.0)
    s14.ruin(k, Polygon([(-17.3, 7.4), (-14.9, 7.4), (-14.9, 9.4), (-17.3, 9.4)]), lambda x, y: 11.4 + 1.3 * (x < -16) - 0.4 * (y > 8.4), -3.0, step=1.2, wall="ruin", crown="crown")
    if k.lod == 0:                                                           # what is left of the arch before the choir
        with k.at(-14.9, 8.4, 0), k.use("carved"):
            pts = [(0.0, 5.0), (0.5, 7.0), (1.3, 8.7), (2.4, 10.1)]
            for (a, z0), (b, z1) in zip(pts[:-1], pts[1:]):
                k.beam((a - 0.15, 0, z0), (b - 0.15, 0, z1), 0.7, 0.9)
    # choir: outer walls with buttresses above the garden, broken off at the height of the floor
    ring = [(-17.6, 9.4), (-17.6, 20.8), (-15.4, 25.0), (-11.8, 25.0), (-9.9, 20.8)]
    t = 0.9
    for i, (a, b) in enumerate(zip(ring[:-1], ring[1:])):
        a, b = np.array(a), np.array(b)
        d = (b - a) / math.dist(a, b)
        m = np.array([-d[1], d[0]])                                          # outwards: left of the walk round the choir
        q = [a, b, b - m * t, a - m * t]
        top = lambda x, y: 0.4 + 0.9 * s14.jitter(x * 0.7, y * 0.7) / 0.12 * 0.35 - (1.2 if y > 23 else 0)
        s14.ruin(k, Polygon([tuple(p) for p in q]), top, DOWN if i else -4.0, step=1.5, wall="ruin", crown="crown")
    for (x, y), a in zip(ring[1:4], (150, 112, 68)):
        with k.at(x, y, 0, yaw=a - 90 + 180):
            with k.use("ruin"):
                k.box(1.25, 2.6, 13.2, 0, -1.0, DOWN)
                k.box(1.35, 3.4, 6.5, 0, -1.2, DOWN)


def links(k):
    """Glazed halls between tower and wings, terrace with steps towards the church square."""
    with k.use("shop"):
        with k.along((-30.0, -25.5), (TX - TW / 2, -23.2)) as L:             # between northern wing and tower
            k.mesh([[0, 0, -3], [L, 0, -3], [L, 0, 5.2], [0, 0, 5.2]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [L, 0], [L, 7.8], [0, 7.8]], aux=0.4)
        with k.along((BLOCK[0] + 1.0, -14.9), (TX + TW / 2 - 0.5, -14.9)) as L:
            k.mesh([[0, 0, -1], [L, 0, -1], [L, 0, 11.4], [0, 0, 11.4]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [L, 0], [L, 12.4], [0, 12.4]], aux=0.6)
    with k.use("sheet"):
        k.face([(-36.4, -25.5, 5.2), (-30.0, -25.5, 5.2), (TX - TW / 2, -23.2, 5.2), (TX - TW / 2, -15.2, 5.4), (-36.4, -15.2, 5.4)])
        k.face([(-17, -21.8, ROOF - 0.02), (BLOCK[0] + WEST + 0.1, -21.8, ROOF - 0.02), (BLOCK[0] + WEST + 0.1, -14.9, 11.6), (-17, -14.9, 11.6)])
        k.flat(shapely.box(-36.6, -15.2, -30.5, 5.6), 5.4)                   # hall beside the cloister
    with k.use("shop"):
        with k.along((-30.5, -15.2), (-30.5, 5.6)) as L:
            k.mesh([[0, 0, -1], [L, 0, -1], [L, 0, 5.4], [0, 0, 5.4]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [L, 0], [L, 6.4], [0, 6.4]], aux=0.5)
    # terrace with three steps
    with k.use("paving"):
        for i in range(3):
            k.prism(shapely.box(57.6, -15.8 + 0.4 * i, 64.0 - 0.42 * i, 13.5), -3.2, -1.72 + 0.16 * i, top=True)
    with k.use("concrete"):
        k.box(0.35, 12.5, 1.1, 62.9, 7.2, -1.4)
        k.box(4.2, 0.35, 1.1, 60.9, 13.4, -1.4)
    if k.lod < 2:
        with k.use("green"):
            k.box(1.3, 11.8, 1.35, 62.1, 7.2, -1.4)
    k.lamp(58.6, -8.0, 0.4, 18); k.lamp(58.6, 2.0, 0.4, 18)
    k.lamp(-50, -31.6, 0.6, 18); k.lamp(-38, -31.6, 0.6, 18)


def build(k):
    materials(k)
    main_wing(k)
    north_wing(k)
    old_front(k)
    tower(k)
    church(k)
    links(k)
    k.flood(-21.7, -36.0, -1.5, 260, (-21.7, -24.6, 14))                      # lit in the evening: tower and old front (photograph 02)
    for x in (-6.0, 12.0, 30.0, 48.0):
        k.flood(x, -34.0, -1.5, 200, (x, -25.0, 7))


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], lod=int(sys.argv[3]) if len(sys.argv) > 3 else 0, size=(900, 600), views=[
            ((-40, -62, 1), (0, -25, 7), 62), ((52, -60, 1), (15, -25, 7), 62), ((95, 60, 1), (45, 10, 8), 58),
            ((-60, 110, 20), (-25, 10, 2), 50), ((90, -70, 1), (45, -10, 7), 58), ((20, -90, 120), (-5, 0, 0), 52)])
    else:
        s8.export("hilton_budapest", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r5647453"], rays=(48, 28, 20),
                  cut=[[(BLOCK[0] + 2, -24), (57.5, -24.6), (57.5, 27.5), (BLOCK[0] + 2, 27.5)], [(-25, -15), (BLOCK[0] + 2, -15), (BLOCK[0] + 2, 20.6), (-12, 24), (-15.2, 24), (-17, 20), (-17, 8.8), (-25, 8.8)]],
                  info={"name": "Hilton Budapest", "year": "1977", "architect": "Béla Pintér"})
