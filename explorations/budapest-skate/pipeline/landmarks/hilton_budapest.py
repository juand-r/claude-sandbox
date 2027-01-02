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
    """Plaster and concrete are smooth and clean since the repairs of 2017 to 2024: a roughness below 0.7 keeps the streaks of old stone off them (weathered() in models.js)."""
    k.material("plaster", "#d8d4ca", rough=0.68, vary=0.035)
    k.material("trim", "#e2ded4", rough=0.68, vary=0.03)
    k.material("limestone", "#cdc4b1", pattern="ashlar", size=(1.5, 0.6), line=0.012, color2="#a39a86", vary=0.1)
    k.material("statue", "#d3ccbc", vary=0.08)
    k.material("concrete", "#d0c8b2", rough=0.69, pattern="ashlar", size=(60.0, 2.65), line=0.03, color2="#6b665a", vary=0.04)
    k.material("bays_far", "#cac2ac", rough=0.69, pattern="planks", size=(P, 90.0), line=1.6, color2="#4a3d31", vary=0.03)
    k.material("tiles", "#77625f", pattern="tiles", size=(0.22, 0.18), line=0.01, color2="#5b4a4a", vary=0.16)
    k.material("sheet", "#7b8a81", rough=0.6, metal=0.3, pattern="seams", size=(0.6, 6.0), line=0.02, color2="#64726a", vary=0.1)
    k.material("darkmetal", "#33322e", rough=0.6, metal=0.3)
    k.material("canopy", "#8d9294", rough=0.55, metal=0.3, pattern="planks", size=(0.42, 9.0), line=0.015, color2="#5d6365", vary=0.04)
    k.material("rubble", "#c3b699", pattern="ashlar", size=(0.46, 0.25), line=0.035, color2="#9a8d73", vary=0.3)
    k.material("rubble2", "#cec2a8", pattern="ashlar", size=(0.68, 0.33), line=0.03, color2="#a09277", vary=0.22)
    k.material("rubble3", "#b9a47e", pattern="ashlar", size=(0.3, 0.17), line=0.035, color2="#958361", vary=0.36)
    k.material("ruin", "#b0a48d", pattern="ashlar", size=(0.46, 0.27), line=0.04, color2="#82765f", vary=0.36)
    k.material("crown", "#988d79", vary=0.3)
    k.material("ashlar", "#cbbf9f", rough=0.69, pattern="ashlar", size=(0.85, 0.36), line=0.012, color2="#a8997a", vary=0.12)
    k.material("ashlar2", "#d2c8ae", rough=0.69, pattern="ashlar", size=(0.62, 0.42), line=0.014, color2="#ad9f82", vary=0.16)
    k.material("carved", "#ddd6c6", rough=0.68, vary=0.05)
    k.material("jamb", "#a3967c", vary=0.16)
    k.material("hood", "#736a58", vary=0.22)
    k.material("orange", "#b9795a", vary=0.1)
    k.material("bricks", "#ae8c6e", pattern="brick", size=(0.26, 0.08), line=0.01, color2="#9a8d73", vary=0.2)
    k.material("paving", "#b5ad9c", pattern="ashlar", size=(0.9, 0.6), line=0.01, color2="#8d8678", vary=0.08)
    k.material("glass", "#3b332b", rough=0.12, kind="window", pattern="panes", size=(1.14, 1.6), line=0.075, color2="#7a5232", lit=0.42)
    k.material("bronze", "#8b7f6c", rough=0.1, kind="window", pattern="panes", size=(1.6, 1.7), line=0.04, color2="#a18b6c", inside="home", lit=0.36)
    k.material("spandrel", "#17120e", rough=0.1, kind="window", pattern="panes", size=(1.6, 0.95), line=0.035, color2="#a18b6c", inside="plain", lit=0.0)
    k.material("shop", "#40372e", rough=0.1, kind="window", pattern="panes", size=(1.27, 1.75), line=0.08, color2="#6f6048", lit=0.85)
    k.material("leaded", "#2e3136", rough=0.2, kind="window", pattern="panes", size=(0.16, 0.2), line=0.02, color2="#191b1e", lit=0.2)
    k.material("door", "#4b3a2b", rough=0.4, kind="window", pattern="panes", size=(0.9, 2.4), line=0.09, color2="#8c7350", inside="hall", lit=1.0)
    k.material("iron", "#2a2826", rough=0.6, metal=0.4)
    k.material("green", "#3f5230", vary=0.35)
    k.material("copper", "#7f9d8c", rough=0.6, metal=0.1, vary=0.15)
    k.material("lantern", "#ffd9a0", kind="light", lit=0.9)


# ---- the new wings -----------------------------------------------------------------------------------------------------------------------

STOREY, LOW = 2.65, 0.95                                                     # heights of a storey and of the dark pane in front of its floor
BREAK = ((0.0, 0.42, 1.0), (0.0, 0.6, 1.0))                                  # the steep roofs have a break: share of the height, share of the depth there


def storeys(k, c, g, y, z0, z1, low=LOW):
    """Glass of a bay: for every storey a dark pane in front of the floor and a tall one, what is left over goes to the lowest pane and to the top. Every pane is a window of its own at night."""
    n = max(1, int((z1 - z0 - low) / STOREY))
    rest = z1 - z0 - n * STOREY
    first = low + max(0.0, rest - 0.6) if low else 0.0
    z = z0
    for i in range(n):
        d = first if i == 0 else low
        if d:
            kb.glaze(k, rect(c, z, 2 * g, d), y, "spandrel")
        z += d
        t = STOREY - low if low else min(STOREY, z1 - z0) - 0.5
        kb.glaze(k, rect(c, z, 2 * g, t), y, "bronze")
        z += t
    if z1 - z > 0.05:
        kb.glaze(k, rect(c, z, 2 * g, z1 - z), y, "spandrel")

def bays(k, a, b, at, h, inset=INSET):
    """Front of a new wing from a to b (outside right of the line): bays of glass at the distances `at` from a, folded concrete between them, steep tiled roof with two rows of dormers.
    h: heights (foot, skirt, low, high, top). The roof plane itself is made by steep()."""
    z0, zs, zl, zh, zt = (h[q] for q in ("foot", "skirt", "low", "high", "top"))
    back = lambda z: inset * np.interp((z - zs) / (zt - zs), *BREAK)         # depth of the roof plane at height z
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
                            q = [[x, y, za], [x, y, zb], [x, y + 0.3, zb], [x, y + 0.3, za]]
                            k.face(q if s > 0 else q[::-1])
        gy = 0.3 if k.lod == 0 else 0.0
        for c in at:
            storeys(k, c, g, gy, z0, zl)
            storeys(k, c, g, back(zl) + gy, zl, zh, 0.0)
            with k.use("darkmetal"):
                k.face([[c - f, 0, zl], [c + f, 0, zl], [c + f, back(zl), zl], [c - f, back(zl), zl]])
                k.face([[c - f, back(zl), zh], [c + f, back(zl), zh], [c + f, back(zh), zh], [c - f, back(zh), zh]])
                for y, z in ((0, z0), (0, zl), (back(zl), zh)) if k.lod == 0 else ():
                    k.face([[c - f, y, z - 0.02], [c - f, y + gy, z - 0.02], [c + f, y + gy, z - 0.02], [c + f, y, z - 0.02]])


def steep(k, ring, h, inset, inner=None, skip=(), at=None, hips=()):
    """Steep tiled roof over a footprint (counter-clockwise corners): each side rises from the skirt to the top, `inset` metres inwards or to the corners `inner`, flatter below the break.
    at: side -> places of its bays, where the glass goes on through the lower edge of the roof; hips: corners with a strip of copper. -> ring at the top."""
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
        low = 0.36 / deep if gaps else 0.0                                   # share of the depth that lies in front of the glass
        with k.along(r[i], r[j], h["skirt"]):
            up = lambda f: float(np.interp(f, BREAK[1], BREAK[0]))           # share of the height at a share of the depth
            q = lambda s, f: [s + (s0 * f if s < 0.01 else (s1 - L) * f if s > L - 0.01 else 0), deep * f, rise * up(f)]
            far = [0.0, *np.cumsum([math.hypot(deep * (b - a), rise * (up(b) - up(a))) for a, b in zip(BREAK[1][:-1], BREAK[1][1:])])]
            way = lambda f: float(np.interp(f, BREAK[1], far))
            steps = [low, *BREAK[1][1:]]
            with k.use("tiles"):
                for a, b in zip(steps[:-1], steps[1:]):
                    k.face([q(0, a), q(L, a), q(L, b), q(0, b)], uv=[[s0 * a, way(a)], [L + (s1 - L) * a, way(a)], [L + (s1 - L) * b, way(b)], [s0 * b, way(b)]])
            edge = [0, *[s for c in gaps for s in (c - 0.92, c + 0.92)], L]
            for u, w in zip(edge[::2], edge[1::2]):
                if low:
                    with k.use("tiles"):
                        k.face([q(u, 0), q(w, 0), q(w, low), q(u, low)], uv=[[u, 0], [w, 0], [w, way(low)], [u, way(low)]])
                if k.lod < 2:
                    with k.use("darkmetal"):                                 # edge of the roof
                        k.face([[u, -0.04, -0.16], [w, -0.04, -0.16], [w, 0, 0.02], [u, 0, 0.02]])
            if k.lod == 0 and i in hips:
                with k.use("copper"):
                    k.tube([np.array(q(0, f)) + [0, -0.02, 0.03] for f in (0.0, BREAK[1][1], 1.0)], 0.09, 4, caps=False)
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
                  {1: [y - y0 for y in south], 2: [x1 - x for x in river], 3: [y1 - y for y in south]}, hips=(1, 2, 3))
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
    inner = steep(k, eave, h, INSET, at={0: [x - xl for x in street], 6: [xe - x for x in river], 9: [2.6 + P * i for i in range(6)]}, hips=(0, 1, 2, 6, 7, 8))
    with k.use("sheet"):
        k.flat(Polygon(inner), h["top"])
    if k.lod == 0:                                                           # louvres in the roof of the end towards the car park
        with k.along(ring[7], ring[8]) as L, k.use("darkmetal"):
            for z in (7.9, 10.45):
                b = lambda q: INSET * np.interp((q - h["skirt"]) / (h["top"] - h["skirt"]), *BREAK) - 0.1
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
            kb.swag(k, x + s * 0.38, 6.08, 0.6, 0.2, 0.06, 0.1, n=5, y=-0.07)
        kb.swag(k, x, 10.2, 1.3, 0.36, 0.085, 0.13, ends=0.42, n=7)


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
        gates = [(AXES[3] + 0.6, 1.5), (door, 2.6), (AXES[5] - 0.6, 1.5)]                    # doors below the entrance roof
        ops = [o for o in ops if not (abs(o[0].centroid.x - door) < 5 and o[0].centroid.y < 1)]
        doors = [rect(x, -1.75, w, 3.2) for x, w in gates]
        with k.use("plaster"):
            if k.lod < 2:
                kb_ops = kb.pierced(k, ops, 0.3, "glass") + [o for x, w in gates for o in kb.pierced(k, [rect(x, -1.75, w, 3.2)], 0.4, "door")]
                k.wall(L, EAVE + 5.5, kb_ops, 0.3, 0, -5.5)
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
                    d = 0.2 if i > 3 else 0.26
                    kb.pillar(k, x, -1.62, 10.45, 1.25, d, 0, foot=1.3)
                    with k.at(x, -d, 9.4):
                        kb.volutes(k, 1.25, 1.05, 0.14)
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
            if k.lod == 0:                                                   # cloth hung in two bows, tied in the middle
                for s in (-1, 1):
                    for sag, z, w in ((0.34, 1.86, 0.1), (0.55, 1.84, 0.15)):
                        kb.stroke(k, [(9.2 + s * (0.25 + 2.75 * t), CORNICE + z - sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 9)], w, 0.24, -0.35, (0.6, 1.3, 0.6))
                    for u in (0.0, 0.14):                                    # the hanging ends
                        kb.stroke(k, [(9.2 + s * (3.1 + u), CORNICE + 2.05), (9.2 + s * (3.2 + u), CORNICE + 1.5 + u), (9.2 + s * (3.12 + u), CORNICE + 0.95 + 1.5 * u)], 0.14, 0.2, -0.35, (0.5, 1, 0.9))
                kb.palmette(k, 9.2, CORNICE + 1.75, 0.5, 0.24, 3, -0.35, 100)
                kb.palmette(k, 9.2, CORNICE + 1.85, -0.5, 0.2, 3, -0.35, 100)
                kb.boss(k, kb.oval(9.2, CORNICE + 1.8, 0.15, 0.15, 7), 0.34, -0.35, 0.2)
            if k.lod < 2:
                with k.nocollide():
                    for x, w in ((7.55, 1.15), (11.15, 1.15), (9.2, 0.55)):          # slabs below the two boys and the basket; the boys are 1.25 and 1.75 m high in the photograph
                        k.box(w, 0.5, 0.12, x, 0, CORNICE + 2.7)
                    kb.figure(k, 1.58, 7.5, 0, CORNICE + 2.82, 0, "seated", [(0.42, -0.34, 0.2, 0.15, 0.14, 0.16), ("cap", 0.2, -0.2, 0.8, 0.4, -0.34, 0.36, 0.06, 0.05), ("cap", -0.3, -0.1, 0.45, 0.25, -0.2, 0.5, 0.14, 0.1)], 0.045, 800)
                    kb.figure(k, 1.75, 11.2, 0, CORNICE + 2.82, 0, "standing", [("cap", -0.34, -0.05, 0.0, -0.3, -0.05, 0.62, 0.1, 0.12), (-0.38, -0.2, 0.22, 0.13, 0.2, 0.15), ("cap", -0.5, -0.2, 0.32, -0.26, -0.24, 0.36, 0.05, 0.05)], 0.045, 900)   # ram's head at his feet
                    k.lathe([(0.1, 0), (0.18, 0.06), (0.29, 0.28), (0.34, 0.44), (0.3, 0.46), (0.37, 0.5), (0.37, 0.6), (0.33, 0.64)], 9, 9.2, 0, CORNICE + 2.82)   # basket full of fruit
                    k.blobs([(9.2 + 0.2 * math.cos(a), 0.2 * math.sin(a), CORNICE + 3.5, 0.15, 0.15, 0.13) for a in (0.3, 1.5, 2.7, 3.9, 5.1)] + [(9.2, 0, CORNICE + 3.58, 0.18, 0.18, 0.14)], 0.07, 0.3, 160)
                    for x in (2.4, 16.0):
                        k.lathe([(0.32, 0), (0.18, 0.12), (0.5, 0.5), (0.42, 0.75), (0.2, 0.9), (0.24, 1.05), (0, 1.3)], 9, x, 0, CORNICE + 1.3)
        with k.use("darkmetal"):
            k.box(L + 0.97, 0.14, 0.12, L / 2 + 0.485, -0.95, CORNICE - 0.05)
            if k.lod == 0:
                for x in (18.2, 38.4, 57.3):                                 # rain pipes beside the pillars
                    k.box(0.09, 0.09, EAVE + 1.7, x + 0.95, -0.14, -1.62)
                for i in range(int(L / 1.1)):                                # snow guards along the edge of the roof
                    x = 18.8 + 1.1 * i
                    if x < L:
                        k.face([(x - 0.09, -0.62, CORNICE + 0.42), (x + 0.09, -0.62, CORNICE + 0.42), (x, -0.6, CORNICE + 0.72)])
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
    entrance(k)


def entrance(k):
    """Roof over the doors as it is since 2024: a flat tray of grey metal with ribs on its edge, without supports in front; stone round the doors, two lanterns, box trees in pots."""
    with k.along(A, B):
        c = AXES[4]
        with k.use("canopy"):
            x0, x1, y0, z0, z1 = c - 6.2, c + 6.2, -6.4, 2.35, 3.1
            v = [(x0, 0, z0 - 0.1), (x1, 0, z0 - 0.1), (x1, y0, z0 + 0.25), (x0, y0, z0 + 0.25), (x0, 0, z1 - 0.15), (x1, 0, z1 - 0.15), (x1, y0, z1), (x0, y0, z1)]
            for f in ((0, 1, 2, 3), (3, 2, 6, 7), (4, 7, 6, 5), (3, 7, 4, 0), (1, 5, 6, 2)):
                k.face([v[i] for i in f])
            if k.lod == 0:                                                   # upright ribs of the edge
                for i in range(25):
                    k.box(0.07, 0.06, z1 - z0 - 0.3, x0 + 0.2 + (x1 - x0 - 0.4) * i / 24, y0 - 0.03, z0 + 0.28, top=False)
        k.lamp(c, -3.0, 1.9, 26)
        k.lamp(c - 3.5, -3.0, 1.9, 14); k.lamp(c + 3.5, -3.0, 1.9, 14)
        if k.lod == 2:
            return
        with k.use("limestone"):
            for x, w in ((AXES[3] + 0.6, 1.5), (c, 2.6), (AXES[5] - 0.6, 1.5)):
                s8.frame(k, rect(x, -1.75, w, 3.2), 0.28, 0.16)
                s8.strip(k, w + 1.0, x, 1.72, 0.26, 0.34)
        if k.lod == 0:
            for s in (-1, 1):
                x = c + s * 1.95
                with k.use("iron"):
                    k.box(0.06, 0.34, 0.05, x, -0.34, 1.15, bottom=True)
                    k.pyramid([(x - 0.2, -0.68), (x + 0.2, -0.68), (x + 0.2, -0.28), (x - 0.2, -0.28)], 0.2, 1.02)
                    k.box(0.22, 0.22, 0.05, x, -0.48, 0.44, bottom=True)
                with k.use("lantern"):
                    k.prism([(x - 0.15, -0.63), (x + 0.15, -0.63), (x + 0.15, -0.33), (x - 0.15, -0.33)], 0.49, 1.02, top=False)
                for y in (-0.95, -5.6):                                      # pots with box trees clipped to balls
                    u = c + s * (2.45 if y > -2 else 4.6)
                    with k.use("iron"):
                        k.lathe([(0.24, -1.86), (0.34, -1.3), (0.3, -1.3), (0, -1.34)], 9, u, y)
                        k.cylinder(0.035, 0.6, u, y, -1.34, 5, top=False)
                    with k.use("green"):
                        k.sphere(0.42, u, y, -0.5, 9)


# ---- the tower --------------------------------------------------------------------------------------------------------------------------------

TX, TY, TW, TD = -21.7, -24.63, 10.45, 9.5                                  # middle of its front, width, depth
CAP_Y, CAP_EAVE, CAP_TOP = -20.9, 30.0, 37.0                                 # axis of the cap, its eaves and its point


def ogee(x, z, w, h, i=0.0, n=5):
    """Outline of a window under two hollow curves that meet in a point, made smaller by i on all sides: from the lower left corner, counter-clockwise. h: height of the shoulders."""
    t = np.linspace(0, 1, n)
    curve = [(x + (w - i) * (1 - a), z + h - 0.5 * i + (1.02 - 0.3 * i) * a ** 1.9) for a in t]
    return [(x - w + i, z + 0.35 * i), (x + w - i, z + 0.35 * i), *curve, *[(2 * x - q[0], q[1]) for q in curve[::-1][1:]]]


def tower_window(k, x, z, h):
    """Gothic window: jamb in three steps, mullion and tracery, leaded glass; above it the dark hood of two hollow curves."""
    if k.lod == 2:
        return
    w, top = 1.0, h - 0.95
    if k.lod:
        with k.use("jamb"):
            s8.relief(k, Polygon(ogee(x, z, w, top, 0, 3)).difference(Polygon(ogee(x, z, w, top, 0.34, 3))), 0.1)
        with k.use("leaded"):
            k.face([[x - 0.7, -0.012, z], [x + 0.7, -0.012, z], [x + 0.7, -0.012, z + top], [x - 0.7, -0.012, z + top]])
    else:
        steps = [(0.0, 0.0), (0.05, 0.16), (0.13, 0.16), (0.18, 0.32), (0.26, 0.32), (0.34, 0.46)]
        with k.use("jamb"):
            for (i, a), (j, b) in zip(steps[:-1], steps[1:]):
                p, q = ogee(x, z, w, top, i), ogee(x, z, w, top, j)
                for m in range(len(p)):
                    n = (m + 1) % len(p)
                    k.face([[p[m][0], a, p[m][1]], [p[n][0], a, p[n][1]], [q[n][0], b, q[n][1]], [q[m][0], b, q[m][1]]])
            inner = Polygon(ogee(x, z, w, top, 0.33))
            zs = z + top - 0.75                                              # where the tracery starts
            holes = [Polygon(s4.lancet(x + s * 0.315, z + 0.1, 0.5, zs - z + 0.3, 1.0, 3)) for s in (-1, 1)]
            holes += [Polygon([(x + s * 0.1, zs + 0.5), (x + s * 0.34, zs + 0.42), (x + s * 0.58, zs + 0.72), (x + s * 0.3, zs + 0.74)]) for s in (-1, 1)]
            holes.append(Polygon([(x, zs + 0.72), (x + 0.2, zs + 0.92), (x + 0.1, zs + 1.1), (x, zs + 1.2), (x - 0.1, zs + 1.1), (x - 0.2, zs + 0.92)]))
            s8.relief(k, inner.difference(shapely.union_all([g.buffer(0) for g in holes])), 0.07, 0.5)
        with k.use("leaded"):
            s14.sheet(k, inner, 0.5)
    with k.use("hood"):
        edge = ogee(x, z, w, top)[2:]
        pr = [(0.0, -0.02), (0.14, 0.0), (0.2, 0.1), (0.36, 0.16), (0.36, 0.25), (0.0, 0.34)] if k.lod == 0 else [(0.0, -0.02), (0.34, 0.16), (0.0, 0.34)]
        s14.moulding(k, edge[::-1], pr)                                      # from left to right, "up" is the outside
        if k.lod == 0:
            s14.moulding(k, [(q[0] * 0.9 + x * 0.1, q[1] - 0.16) for q in edge[::-1]], [(0.0, 0.0), (0.12, 0.02), (0.12, 0.1), (0.0, 0.14)], 0.05)


def king(k):
    """Relief of King Matthias in white limestone (copy of the one at Bautzen): inscription and foliage below, the king in a niche between two side fields with shields, a pierced gable with a finial."""
    if k.lod == 2:
        with k.use("carved"):
            k.box(3.6, 0.4, 5.0, 0, -0.2, 0.9)
        return
    vine = lambda x0, x1, z, n, up: [(x0 + (x1 - x0) * i / n, z + up * (1 if i % 2 else -1)) for i in range(n + 1)]
    with k.use("carved"):
        s8.block(k, -2.05, 2.05, 0.82, 1.0, 0.24)
        s8.block(k, -1.95, 1.95, 1.0, 1.55, 0.14)
        s8.block(k, -2.1, 2.1, 1.55, 1.95, 0.34)
        s8.block(k, -1.02, 1.02, 5.35, 5.85, 0.34)
        s8.block(k, -1.18, 1.18, 5.85, 6.2, 0.46)
        for s in (-1, 1):
            s8.block(k, *sorted((s * 0.98, s * 1.95)), 1.95, 4.2, 0.1)
            s8.block(k, *sorted((s * 0.94, s * 2.02)), 4.2, 4.36, 0.26)
            s8.relief(k, Polygon([(s * 0.98, 4.36), (s * 1.95, 4.36), (s * 1.72, 4.5), (s * 1.4, 4.85), (s * 1.2, 5.35), (s * 0.98, 5.35)][::s]).buffer(0), 0.12)
        gable = [(-1.12, 6.2), (1.12, 6.2), (0.12, 8.1), (-0.12, 8.1)]
        if k.lod:
            s8.relief(k, Polygon(gable), 0.25)
            k.cone(0.16, 1.5, 0, -0.16, 8.0, 5)
            with k.use("statue"), k.nocollide():
                k.box(0.9, 0.3, 2.0, 0, -0.2, 2.2)
            return
        for i in range(9):                                                    # foliage of the sill and of the cornice
            x = -1.85 + 3.7 * i / 8
            kb.palmette(k, x, 1.58, 0.33, 0.1, 3, -0.34, 130)
            if i < 6:
                kb.palmette(k, -0.98 + 1.96 * i / 5, 5.87, 0.3, 0.1, 3, -0.46, 130)
        kb.stroke(k, vine(-2.0, 2.0, 1.66, 20, 0.05), 0.045, 0.06, -0.34, (1, 1, 1))
        s8.relief(k, Polygon([(-0.95, 1.95), (0.95, 1.95), (0.95, 5.35), (-0.95, 5.35)]).difference(Polygon([(-0.68, 1.95), (0.68, 1.95), (0.68, 4.2), (0.5, 4.72), (0.22, 4.86), (0, 5.12), (-0.22, 4.86), (-0.5, 4.72), (-0.68, 4.2)])), 0.34)
        for s in (-1, 1):
            k.lathe([(0.15, 1.95), (0.15, 2.1), (0.1, 2.2), (0.1, 4.3), (0.18, 4.6), (0.18, 4.7)], 7, s * 0.84, -0.42)
            k.pyramid([(s * 0.84 - 0.14, -0.56), (s * 0.84 + 0.14, -0.56), (s * 0.84 + 0.14, -0.3), (s * 0.84 - 0.14, -0.3)], 0.65, 4.7)
            for z in (2.35, 3.05, 3.75):                                      # shields in scrollwork
                x = s * 1.46
                kb.boss(k, [(x, z - 0.24), (x + 0.17, z - 0.06), (x + 0.17, z + 0.2), (x - 0.17, z + 0.2), (x - 0.17, z - 0.06)], 0.1, -0.1, 0.06)
                for e in (-1, 1):
                    kb.stroke(k, [(x + e * 0.1, z - 0.3), (x + e * 0.34, z - 0.22), (x + e * 0.4, z + 0.05), (x + e * 0.28, z + 0.22), (x + e * 0.24, z + 0.08)], 0.045, 0.08, -0.1)
            kb.stroke(k, [(s * 2.0, 4.42), (s * 1.74, 4.52), (s * 1.42, 4.86), (s * 1.2, 5.4), (s * 1.34, 5.52)], 0.09, 0.3, 0, (1, 1, 0.8))
            kb.palmette(k, s * 1.38, 4.42, 0.42, 0.1, 3, -0.12, 120)
            kb.stroke(k, [(s * 0.66, 4.3), (s * 0.5, 4.0), (s * 0.58, 3.3), (s * 0.62, 2.9)], 0.07, 0.1, -0.05)      # curtain behind the throne
            kb.stroke(k, [(s * 1.15, 6.2), (s * 0.62, 7.15), (s * 0.1, 8.15)], 0.1, 0.36, 0, (1, 1, 1))
            for i in range(5):                                                # crockets
                t = (i + 0.5) / 5
                x, z = s * (1.18 - 1.05 * t), 6.25 + 1.9 * t
                kb.boss(k, [(x, z - 0.1), (x + s * 0.2, z + 0.02), (x + s * 0.14, z + 0.2), (x, z + 0.14)][::s], 0.24, -0.1, 0.12)
        s8.relief(k, Polygon(gable), 0.06)
        k.lathe([(0.17, 8.0), (0.1, 8.55), (0.2, 8.68), (0.08, 8.82), (0.05, 9.15), (0.14, 9.28), (0, 9.5)], 6, 0, -0.16)
    with k.use("statue"), k.nocollide():
        k.box(1.0, 0.5, 0.42, 0, -0.28, 1.95)
        k.statue(2.05, "seated", 0, -0.2, 2.3, res=0.06, tris=620)
        k.lathe([(0.14, 0), (0.2, 0.2), (0, 0.2)], 6, 0, -0.2, 4.05)
        for s in (-1, 1):
            k.sphere(0.17, s * 0.3, -0.5, 2.2, 6)                            # lions at his feet
            k.statue(1.0, "robe", s * 0.5, -0.12, 3.35, res=0.07, tris=110)
            k.statue(0.62, "robe", s * 0.5, -0.25, 6.2, res=0.07, tris=80)
        k.statue(0.85, "robe", 0, -0.27, 6.2, res=0.07, tris=110)
    with k.use("jamb"):
        s8.relief(k, [(-0.5, -0.25), (0.5, -0.25), (0.5, 0.5), (-0.5, 0.5)], 0.04)
    with k.use("bricks"):                                                     # relieving arch of bricks below the sill
        arc = lambda r: [(r * math.sin(a), -1.6 + r * math.cos(a)) for a in np.linspace(-0.75, 0.75, 7)]
        s8.relief(k, Polygon(arc(2.3) + arc(1.98)[::-1]).intersection(s8.box_poly(-1.7, -0.6, 1.7, 0.8)), 0.02)


def octagon(r, turn=22.5):
    return [(r * math.cos(math.radians(a + turn)), r * math.sin(math.radians(a + turn))) for a in range(-90, 270, 45)]


def old_walls(k):
    """Walls of the church tower near by: rubble of mixed stones and, above an uneven edge, courses of squared blocks; larger blocks at the corners."""
    low = [("rubble", 0.42), ("rubble2", 0.34), ("rubble3", 0.14), ("ashlar2", 0.1)]
    high = [("ashlar", 0.6), ("ashlar2", 0.4)]
    for side, (a, b) in enumerate((((-TW / 2, 0), (TW / 2, 0)), ((TW / 2, 0), (TW / 2, TD)), ((TW / 2, TD), (-TW / 2, TD)), ((-TW / 2, TD), (-TW / 2, 0)))):
        with k.along(a, b) as L:
            t = 0.14
            edge = [(x, 6.4 + 0.45 * math.sin(1.9 * x + side) + 0.25 * math.sin(4.3 * x)) for x in np.linspace(0, L, 9)]
            edge[0], edge[-1] = (0, 6.3), (L, 6.3)
            foot = Polygon([(-t, -2.6), (L + t, -2.6), (L + t, 6.3), *edge[::-1], (-t, 6.3)])
            kb.masonry(k, foot, low, (1.15, 0.8) if side == 0 else (1.9, 1.3), 5 + side, y=-t)
            holes = [Polygon(ogee(L / 2 - 0.15, z, 1.0, 3.75)) for z in (7.8, 14.2)] if side == 0 else []
            kb.masonry(k, s8.box_poly(0, 5.6, L, 20.0), high, (2.3, 1.5) if side == 0 else (3.2, 2.4), 15 + side, holes)
            with k.use("rubble"):
                k.face([(-t, -t, -5.5), (L + t, -t, -5.5), (L + t, -t, -2.6), (-t, -t, -2.6)])
                for (x0, z0), (x1, z1) in zip(edge[:-1], edge[1:]):
                    k.face([(x0, -t, z0), (x1, -t, z1), (x1, 0, z1 + 0.06), (x0, 0, z0 + 0.06)])
            with k.use("ashlar2"):                                           # blocks of the corners
                for i in range(16):
                    for x, s in ((0, 1), (L, -1)):
                        w = 0.72 if (i + side) % 2 else 0.42
                        x0, x1 = sorted((x, x + s * w))
                        z = 7.0 + 0.8 * i
                        k.face([(x0, -0.012, z), (x1, -0.012, z), (x1, -0.012, z + 0.4), (x0, -0.012, z + 0.4)])


def tower(k):
    c = Polygon([(-TW / 2, 0), (TW / 2, 0), (TW / 2, TD), (-TW / 2, TD)])
    with k.at(TX, TY, 0):
        if k.lod:
            with k.use("rubble"):
                k.prism(c.buffer(0.14, join_style="mitre"), -5.5, 6.4, top=k.lod < 2)
            with k.use("ashlar"):
                k.prism(c, 6.4, 20.0, top=False)
        else:
            old_walls(k)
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
            if k.lod:
                with k.use("bronze"):
                    k.prism(o, 20.6, CAP_EAVE, top=False)
            else:                                                            # upright strips of glass between the plates, a ring of panes below the roof
                for p, q in zip(o, o[1:] + o[:1]):
                    with k.along(p, q) as L:
                        kb.glaze(k, rect(L / 2, 20.6, 1.1, 7.7), 0, "bronze")
                        kb.glaze(k, rect(L / 2, 28.3, L, CAP_EAVE - 28.3), 0, "spandrel")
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
                    if k.lod == 0:                                           # the second, narrower fold behind the first
                        u = p - d * 0.22
                        a, b = u + e0 / np.linalg.norm(e0) * 0.8, u + e1 / np.linalg.norm(e1) * 0.8
                        k.face([[*a, top - 0.9], [*u, top - 0.3], [*u, top + 0.95], [*a, top + 0.45]]); k.face([[*u, top - 0.3], [*b, top - 0.9], [*b, top + 0.45], [*u, top + 0.95]])
                        k.face([[*a, top + 0.45], [*u, top + 0.95], [*(u - d * 0.5), top + 0.7]]); k.face([[*u, top + 0.95], [*b, top + 0.45], [*(u - d * 0.5), top + 0.7]])
                        if i % 2:                                            # narrow slit with a small box
                            n0 = np.array([e0[1], -e0[0]]) / np.linalg.norm(e0)
                            n0 = n0 if n0 @ d > 0 else -n0
                            m0 = p + e0 / np.linalg.norm(e0) * 0.62 + n0 * 0.012
                            w0 = e0 / np.linalg.norm(e0) * 0.07
                            with k.use("darkmetal"):
                                k.face([[*(m0 + w0), 24.2], [*(m0 - w0), 24.2], [*(m0 - w0), 27.0], [*(m0 + w0), 27.0]])
                                k.prism(Polygon([tuple(m0 + w0 * 1.6), tuple(m0 - w0 * 1.6), tuple(m0 - w0 * 1.6 + n0 * 0.16), tuple(m0 + w0 * 1.6 + n0 * 0.16)]).convex_hull, 25.4, 25.8, bottom=True)
            with k.use("tiles"):
                q = octagon(4.5)
                bell = [(1.0, CAP_EAVE), (0.55, CAP_EAVE + 2.55), (0.24, CAP_EAVE + 4.75), (0.0, CAP_TOP)] if k.lod < 2 else [(1.0, CAP_EAVE), (0.0, CAP_TOP)]
                for i in range(8):                                           # slightly hollow like a bell
                    a, b = np.array(q[i]), np.array(q[(i + 1) % 8])
                    for (f, z0), (g, z1) in zip(bell[:-1], bell[1:]):
                        k.face([[*(a * f), z0], [*(b * f), z0], [*(b * g), z1], [*(a * g), z1]] if g else [[*(a * f), z0], [*(b * f), z0], [0, 0, z1]],
                               uv=[[1.7 - 1.7 * f, 9 - 9 * f], [1.7 + 1.7 * f, 9 - 9 * f], [1.7 + 1.7 * g, 9 - 9 * g], [1.7 - 1.7 * g, 9 - 9 * g]][:4 if g else 3])
                    if k.lod == 0:
                        with k.use("copper"):
                            k.tube([[*(a * f), z + 0.02] for f, z in bell], 0.06, 4, caps=False)
            with k.use("darkmetal"):
                k.flat(q, CAP_EAVE, up=False)
                if k.lod == 0:
                    k.sweep([(-0.3, 0), (0.08, 0.02), (0.06, 0.22), (0, 0.24)], q, closed=True, z=CAP_EAVE - 0.15)
                    k.sphere(0.09, z=CAP_TOP, n=6)
        if k.lod < 2:                                                         # shrubs at the foot of the tower
            with k.use("green"), k.nocollide():
                k.blobs([(3.0, -1.1, -1.5, 0.9, 0.7, 0.7), (3.9, -1.0, -1.1, 0.8, 0.7, 0.9), (4.6, -0.9, -1.2, 0.7, 0.6, 0.8), (2.2, -1.2, -1.7, 0.6, 0.6, 0.5), (3.5, -1.5, -1.6, 0.6, 0.5, 0.6), (4.4, -0.7, -0.5, 0.5, 0.45, 0.6)], 0.14, smooth=0.25, tris=420)
                k.blobs([(-2.6, -0.8, -1.75, 1.3, 0.55, 0.35), (-1.6, -0.7, -1.8, 0.8, 0.5, 0.3)], 0.14, tris=160)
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
