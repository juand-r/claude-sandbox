"""Kodaly korond, the round square on Andrassy ut with its four curved blocks of flats (1880 to 1885).

Origin: middle of the square. Andrassy ut runs along y; -y looks to the north-east (City Park), x to the north-west.
  west  (x+, y+)  Andrassy 88-90, dark brown, belvedere towers            north (x+, y-)  Andrassy 92-94, rusticated and ochre, mansard towers with loggias
  east  (x-, y-)  Andrassy 87-89, light plaster, pyramids and domed tower south (x-, y+)  Andrassy 83-85, red brick and white stone, mansard towers
Dimensions
  outlines     OpenStreetMap r2832063, r2834398, r3461792, r3463897 (small notches of the back walls straightened)
  square       123 m across (Wikipedia)
  heights      storeys of 4.2 to 5.4 m counted and measured in the photographs with the main cornice as unit: cornices 18.6 (west), 19.4 (north), 20.5 (east), 19.8 (south);
               towers of the south house 25 m to the eaves, 31 m to the crest, of the east house 28 m (EUBUCCO: 28.0 east, 26.4 south, 21.8 west, 19.9 north)
Guessed: the back walls and courtyards, the second wing of the east house.

    python landmarks/kodaly_korond.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect, arched, segmental
from kit.kit import preview
from landmarks import shared_group8 as s8

E, N, FRONT = 2246.08, 1309.79, 45.1

# outline, inner yards, number of the leading corners between which the walls are fronts to the street or a garden
WEST = [(24.5, 86.7), (24.9, 62.4), (46.7, 47.2), (64.3, 58.9), (63.0, 65.5), (63.0, 71.1), (67.4, 72.0), (68.7, 83.8), (48.7, 86.4)]
NORTH = [(44.6, -47.9), (41.4, -52.0), (32.9, -57.2), (25.8, -61.2), (25.9, -84.5), (43.2, -84.1), (66.7, -85.0), (67.6, -78.5), (61.7, -78.8), (61.4, -68.2), (55.7, -63.6), (54.6, -55.9)]
EAST = [(-26.8, -85.6), (-27.2, -58.3), (-38.2, -52.1), (-47.1, -42.5), (-53.2, -46.8), (-63.1, -32.2), (-58.0, -29.2), (-63.4, -17.2), (-65.6, -1.9), (-75.3, -0.8), (-79.6, -21.8), (-84.0, -42.8), (-65.7, -46.6),
        (-61.7, -47.2), (-62.7, -70.5), (-62.6, -85.9)]
SOUTH = [(-80.8, 13.5), (-64.7, 11.9), (-58.4, 30.1), (-52.1, 36.0), (-63.7, 44.9), (-50.6, 57.4), (-40.3, 48.2), (-34.6, 55.6), (-24.8, 62.0), (-20.3, 61.1), (-19.1, 65.4), (-21.9, 108.0), (-82.1, 103.6),
         (-81.0, 73.4), (-62.0, 72.0), (-80.0, 52.5)]
YARDS = {"west": [[(57.9, 77.0), (56.9, 70.3), (48.8, 65.0), (40.6, 71.4), (41.8, 77.4)]], "north": [[(50.4, -72.2), (50.2, -78.6), (41.5, -78.5), (41.2, -72.4), (45.6, -68.4)]],
         "east": [[(-37.4, -67.9), (-37.7, -79.4), (-48.4, -79.6), (-48.6, -67.9)]], "south": [[(-40.1, 90.7), (-38.7, 71.7), (-49.4, 70.9), (-50.8, 89.9)], [(-55.4, 91.0), (-55.0, 84.8), (-68.0, 83.8), (-68.4, 90.0)]]}
STATUES = [(28.3, 18.5), (29.7, -22.7), (-27.7, -25.5), (-26.7, 20.1)]        # Szondy, Balassi, Zrinyi, Vak Bottyan: OpenStreetMap


def materials(k):
    for n, wall, base, trim, upper in (("w", "#7f6348", "#6f5842", "#957a5b", "#7f6348"), ("n", "#93795a", "#75644f", "#a98f68", "#a5885a"), ("e", "#d0c2a3", "#bfb193", "#dccfb3", "#d0c2a3"), ("s", "#7a483c", "#b5b0a5", "#c3beb3", "#b0a68f")):
        k.material(n + "wall", wall, pattern="brick" if n in "ws" else "rustic" if n == "n" else "none", size=(0.27, 0.08) if n in "ws" else (1.0, 0.45), color2="#b5a391" if n == "s" else "#54452f" if n == "n" else "#5b4634", vary=0.1)
        k.material(n + "base", base, pattern="rustic", size=(1.1, 0.5), color2="#5a5146" if n in "wn" else "#8d8577", vary=0.09, line=0.014)
        k.material(n + "trim", trim, vary=0.09)
        k.material(n + "upper", upper, pattern="brick" if n in "ws" else "none", size=(0.27, 0.08), color2="#5b4634" if n == "w" else "#9a8c6c", vary=0.1)
    for n, trim in (("n", "#a98f68"), ("e", "#dccfb3")):
        k.material(n + "rail", trim, vary=0.05, pattern="lattice", size=(0.44, 3.0), line=0.19)             # balusters on the edge of the roof
    k.material("glass", "#20262b", rough=0.1, kind="window", pattern="panes", size=(0.62, 0.85), color2="#d9d3c4", line=0.08, lit=0.4)
    k.material("door", "#4a3223", rough=0.6, pattern="planks", size=(0.9, 0.22), color2="#2f1f15", vary=0.08)
    k.material("slate", "#5c626b", rough=0.6, pattern="scales", size=(0.3, 0.24), vary=0.1)
    k.material("darkslate", "#46474b", rough=0.65, pattern="tiles", size=(0.28, 0.3), vary=0.1)
    k.material("clay", "#7c4f3c", rough=0.85, pattern="tiles", size=(0.2, 0.33), vary=0.14)
    k.material("zinc", "#9aa1a4", rough=0.5, metal=0.2, pattern="seams", size=(0.6, 1.8), vary=0.06)
    k.material("chimney", "#ab9566", pattern="brick", size=(0.27, 0.08), color2="#9a8350", vary=0.08)
    k.material("redchimney", "#a4634a", pattern="brick", size=(0.27, 0.08), color2="#c7b39f", vary=0.1)
    k.material("iron", "#2d2f31", rough=0.5, vary=0.04)
    k.material("rail", "#2d2f31", rough=0.5, pattern="lattice", size=(0.16, 0.9), line=0.035)
    k.material("statue_stone", "#cfcabd", vary=0.06)
    k.material("bronze", "#5a6e5e", rough=0.6, metal=0.45, vary=0.12)
    k.material("lantern", "#ffe3b4", kind="light", lit=1.0)


# storey: sill, height, width of the opening, "a"rched / "r"ectangular / "p"air of arched ones, hood, balcony
STYLE = {
    "w": dict(corn=17.8, top=18.6, step=3.9, floors=[(1.6, 2.5, 1.25, "a", None), (6.4, 2.6, 1.0, "p", None), (10.7, 2.5, 1.0, "p", None), (14.6, 2.1, 1.1, "r", None)], belts=[5.2, 9.6, 13.7], parapet=0),
    "n": dict(corn=18.5, top=19.4, step=3.8, floors=[(1.5, 2.6, 1.5, "a", None), (6.5, 2.8, 1.35, "a", None), (11.0, 2.6, 1.3, "a", None), (15.1, 2.3, 1.2, "a", None)], belts=[5.3, 9.9, 14.2], parapet=1.0),
    "e": dict(corn=19.6, top=20.5, step=3.7, floors=[(1.5, 2.6, 1.4, "a", None), (6.7, 2.9, 1.35, "a", "flat"), (11.6, 2.8, 1.3, "a", None), (16.1, 2.3, 1.15, "a", None)], belts=[5.5, 10.6, 15.0], parapet=1.0),
    "s": dict(corn=18.9, top=19.8, step=3.7, floors=[(1.7, 2.3, 1.2, "a", None), (6.5, 2.8, 1.35, "r", "triangle"), (11.0, 2.5, 1.25, "r", "flat"), (15.4, 2.4, 1.2, "a", None)], belts=[5.4, 14.7], parapet=0)}
BALCONY = ("e", "s")


def openings(k, L, st, door=False):
    arc = 4 if k.lod == 0 else 2
    n = max(1, round(L / st["step"]))
    ops = []
    for f, (z, h, w, kind, hood) in enumerate(st["floors"]):
        for i in range(n):
            x = L * (i + 0.5) / n
            if f == 0 and door and i == n // 2:
                ops.append((f, i, arched(x, 0.05, 1.9, 3.9, "door", n=6)))
            elif kind == "p" and L / n > 3.0:
                ops += [(f, i, arched(x - 0.62, z, w, h, n=arc)), (f, i, arched(x + 0.62, z, w, h, n=arc))]
            else:
                ops.append((f, i, rect(x, z, w, h) if kind == "r" else arched(x, z, w, h, n=6 if f == 0 and k.lod == 0 else arc)))
    return n, ops


def front(k, L, s, door=False):
    """One street wall in its wall frame: base, brick or plaster, trim, windows."""
    st = STYLE[s]
    n, ops = openings(k, L, st, door)
    b0, bt, corn = st["belts"][0], st["belts"][-1], st["corn"]
    if k.lod == 2:                                                        # far away: one dark strip for the three upper storeys of each axis
        z0, z1 = st["floors"][1][0], st["floors"][3][0] + st["floors"][3][1]
        with k.use(s + "wall"):
            k.wall(L, corn + 1.5, [rect(L * (i + 0.5) / n, z0, 1.0, z1 - z0) for i in range(n)], 0.28, 0, -1.5)
        return
    for mat, z0, z1, floors in ((s + "base", -1.5, b0, (0,)), (s + "wall", b0, bt, (1, 2)), (s + "upper", bt, corn, (3,))):
        with k.use(mat):
            s8.wall(k, L, z1 - z0, [o for f, i, o in ops if f in floors], 0.28, 0, z0)
    with k.use(s + "trim"):
        for f, i, o in ops:
            x0, z0, x1, z1 = o[0].bounds
            c = (x0 + x1) / 2
            if f:
                if f < 3 or s == "n":
                    s8.frame(k, o, 0.3 if s == "s" else 0.2, 0.09)
                    s8.sill(k, c, z0, x1 - x0 + 0.6, 0.24, 0.18)
                hood = st["floors"][f][4]
                if hood:
                    s8.hood(k, c, z1 + 0.35, x1 - x0 + 0.9, hood if (i % 2 == 0 or hood == "flat") else "flat", 0.35, 0.2, 0.42)
            elif k.lod == 0:
                s8.block(k, c - 0.2, c + 0.2, z1 - 0.1, z1 + 0.5, 0.14)
        if s == "s":                                                      # white quoins between the red panels
            for i in range(n + 1):
                x = min(max(L * i / n, 0.32), L - 0.32)
                if k.lod == 0:                                            # toothed outline in one flat piece
                    edge = [(0.34 if j % 2 else 0.2, 5.9 + 0.97 * (j + t)) for j in range(9) for t in (0, 1)]
                    v = [(x + e, -0.05, z) for e, z in edge] + [(x - e, -0.05, z) for e, z in edge[::-1]]
                    k.face(v)
                else:
                    s8.block(k, x - 0.26, x + 0.26, 5.9, 14.6, 0.1)
        elif s in "en":
            for x in (0.35, L - 0.35):
                s8.block(k, x - 0.35, x + 0.35, b0 + 0.3, corn, 0.08)
    if s == "s" and k.lod == 0:                                           # yellow brick panels between the upper windows
        with k.use("strim"):
            for i in range(n):
                x = L * (i + 0.5) / n
                for q in (-1, 1):
                    c = x + q * 1.15
                    k.face([[c - 0.09, -0.05, 15.1], [c + 0.09, -0.05, 15.1], [c + 0.09, -0.05, 18.7], [c - 0.09, -0.05, 18.7]])


def house(k, ring, s, first, last, yards, roof, slope=(3.4, 4.6), doors=()):
    """Block over a footprint. The walls from corner `first` to corner `last` are fronts, the others plain."""
    st = STYLE[s]
    p = [tuple(q) for q in np.asarray(orient(Polygon(ring)).exterior.coords)[:-1]]
    i0 = p.index(tuple(map(float, ring[0])))
    p = p[i0:] + p[:i0]
    n = len(p)
    for i in range(n):
        with k.along(p[i], p[(i + 1) % n]) as L:
            if first <= i < last:
                front(k, L, s, i in doors)
            else:
                with k.use(s + "upper"):
                    k.wall(L, st["top"] + 1.38, (), 0.2, 0, -1.5)
    path = p[first:last + 1] if last < n else p[first:] + p[:last - n + 1]
    with k.use(s + "trim"):
        for z in st["belts"] if k.lod < 2 else ():
            k.sweep([(0, 0), (0.14, 0.05), (0.14, 0.2), (0.3, 0.3), (0, 0.36)], path, z=z - 0.1)
        k.sweep([(0, 0), (0.12, 0.05), (0.18, 0.25), (0.5, 0.35), (0.85, 0.5), (0.95, 0.85), (0, 0.95)] if k.lod < 2 else [(0, 0.2), (0.95, 0.6), (0.95, 0.95), (0, 0.95)], path, z=st["corn"] - 0.05)
        s8.modillions(k, path, 1.9, 0.36, 0.6, 0.34, st["corn"] - 0.02)
    if k.lod < 2:
        with k.use(s + "base"):
            k.sweep([(0, 0), (0.12, 0), (0.12, 2.1), (0, 2.2)], path, z=-1.5)
    holes = [orient(Polygon(h), -1).exterior.coords[:-1] for h in yards]
    d, h = slope
    inner = s8.inset(p, d)
    if not Polygon(inner).is_valid:
        raise ValueError(f"roof of house {s}: a slope of {d} m is too wide for the narrow parts of the outline")
    z = st["top"]
    with k.use(roof):
        s8.skirt(k, p, z - 0.1, inner, z + h)
    with k.use("zinc"):
        g = orient(Polygon(inner)).buffer(0)
        for y in yards:
            g = g.difference(Polygon(y))
        for q in getattr(g, "geoms", [g]):
            k.flat(q, z + h)
    for y in yards:                                                       # walls of the yards
        with k.use(s + "upper"):
            c = [tuple(q) for q in orient(Polygon(y), -1).exterior.coords]
            for a, b in zip(c[:-1], c[1:]):
                with k.along(a, b) as L:
                    m = max(1, round(L / 5.0))
                    k.wall(L, z + h + 0.5, [rect(L * (j + 0.5) / m, 2.2 + 4.4 * f, 1.1, 2.0) for j in range(m) for f in (2, 3)] if k.lod < 2 else (), 0.2, 0, -0.5)
    if st["parapet"]:
        with k.use(s + "trim"):
            q = p[first:last + 1]
            s8.balusters(k, s8_line(q, 0.35), st["parapet"], z - 0.02, post=3.7, w=0.3, r=0.11, lace=s + "rail")
    # dormers along the fronts, chimneys on the flat
    for i in range(first, last):
        a, b = np.array(p[i]), np.array(p[(i + 1) % n])
        with k.along(a, b) as L:
            m = int(L // 3.7)
            for j in range(m):
                if j % 2 == 0 and L > 6:
                    dormer(k, L * (j + 0.5) / m, z + 0.9, s)
    return p


def s8_line(path, d):
    """Path moved inwards (to its left) by d."""
    p = [np.asarray(q, float) for q in path]
    out = []
    for i, q in enumerate(p):
        ns = []
        for a, b in ((i - 1, i), (i, i + 1)):
            if a >= 0 and b < len(p):
                u = (p[b] - p[a]) / np.linalg.norm(p[b] - p[a])
                ns.append(np.array([-u[1], u[0]]))
        m = sum(ns)
        out.append(q + m / (1 + (ns[0] @ ns[1] if len(ns) > 1 else 0) if len(ns) > 1 else 1) * d)
    return out


def dormer(k, x, z, s):
    if k.lod == 2:
        return
    with k.at(x, 0.95, z):
        with k.use("zinc"):
            k.box(1.0, 1.6, 1.15, 0, 0.8)
            s8.relief(k, [(-0.62, 0), (0.62, 0), (0.62, 0.95), (0.3, 1.35), (-0.3, 1.35), (-0.62, 0.95)], 0.12)
        with k.use("glass"):
            k.face([[-0.3, -0.13, 0.25], [0.3, -0.13, 0.25], [0.3, -0.13, 1.0], [-0.3, -0.13, 1.0]])


def chimneys(k, pts, z, mat, h=2.6):
    for x, y, yaw in pts:
        with k.at(x, y, z, yaw=yaw):
            with k.use(mat):
                k.box(2.2, 0.8, h)
                k.box(2.4, 1.0, 0.2, z=h - 0.5, bottom=True)
            if k.lod == 0:
                with k.use("iron"):
                    for i in range(2):
                        k.cylinder(0.14, 0.7, -0.55 + 1.1 * i, 0, h, 5)


def bay_tower(k, s, w, z1, x, y, tx=0.0, ty=0.0, out=0.7):
    """Square tower body in front of the wall: windows of all storeys, eaves at z1. The frame stays on its front face."""
    st = STYLE[s]
    with k.at(x, y, 0, yaw=s8.towards(x, y, tx, ty)):
        c = [(-w / 2, -out), (w / 2, -out), (w / 2, w - out), (-w / 2, w - out)]
        for i, (a, b) in enumerate(zip(c, c[1:] + c[:1])):
            with k.along(a, b) as L:
                ops = [arched(L / 2 + q * 0.62, z1 - 4.0, 1.0, 2.6, n=4) for q in (-1, 1)]
                z0 = -1.5 if i == 0 else st["top"] - 1.5
                if i == 0:
                    ops += [arched(L / 2, z, 1.3, h, n=4) for z, h, *_ in st["floors"]]
                b0, bt = st["belts"][0], st["belts"][-1]
                for mat, lo, hi in ((s + "base", z0, b0), (s + "wall", b0, bt), (s + "upper", bt, z1)) if i == 0 else ((s + "upper", z0, z1),):
                    with k.use(mat):
                        s8.wall(k, L, hi - lo, [o for o in ops if lo < o[0].bounds[1] < hi], 0.28, 0, lo)
                with k.use(s + "trim"):
                    for o in ops:
                        s8.frame(k, o, 0.22, 0.09)
                        s8.sill(k, (o[0].bounds[0] + o[0].bounds[2]) / 2, o[0].bounds[1], 1.6, 0.2, 0.16)
                    for q in (0.35, L - 0.35):
                        s8.block(k, q - 0.35, q + 0.35, z0 if i else 0.4, z1, 0.1)
        for i, q in ((1, 1), (3, -1)):                                     # the short returns below
            a = (w / 2 * q, -out)
            for mat, lo, hi in ((s + "base", -1.5, st["belts"][0]), (s + "wall", st["belts"][0], st["belts"][-1]), (s + "upper", st["belts"][-1], st["top"])):
                with k.use(mat):
                    f = [[a[0], -out, lo], [a[0], 0.6, lo], [a[0], 0.6, hi], [a[0], -out, hi]]
                    k.face(f if q > 0 else f[::-1])
        with k.use(s + "trim"):
            for z in st["belts"] if k.lod < 2 else ():
                k.sweep([(0, 0), (0.14, 0.05), (0.14, 0.2), (0.3, 0.3), (0, 0.36)], c, closed=True, z=z - 0.1)
            k.sweep([(0, 0), (0.12, 0.05), (0.2, 0.3), (0.55, 0.45), (0.6, 0.7), (0, 0.8)], c, closed=True, z=st["corn"])
            k.sweep([(0, 0), (0.12, 0.05), (0.2, 0.3), (0.65, 0.45), (0.75, 0.75), (0, 0.85)], c, closed=True, z=z1 - 0.1)
        yield c


def spikes(k, c, z, h):
    with k.use("iron"):
        for x, y in c:
            s8.spike(k, h, x, y, z, 0.12)


def mansard_tower(k, s, w, z1, x, y, h=6.0, scale=0.46, mat="slate", crest=True):
    for c in bay_tower(k, s, w, z1, x, y):
        cy = w / 2 - 0.7
        with k.at(0, cy, z1 + 0.7):
            q = w / 2 + 0.25
            lv = [(1.0, 0), (0.78, h * 0.3), (0.62, h * 0.62), (scale, h)] if k.lod < 2 else [(1.0, 0), (scale, h)]
            sq = lambda t: [(-q * t, -q * t), (q * t, -q * t), (q * t, q * t), (-q * t, q * t)]
            with k.use(mat):
                for (a, za), (b, zb) in zip(lv[:-1], lv[1:]):
                    s8.skirt(k, sq(a), za, sq(b), zb)
            with k.use("zinc"):
                t = q * scale + 0.2
                k.box(2 * t, 2 * t, 0.4, z=h - 0.05, bottom=True)
                for r in (0, 1, 2, 3):
                    a = math.radians(45 + 90 * r)
                    k.tube([(math.cos(a) * q * 1.414 * u, math.sin(a) * q * 1.414 * u, v) for u, v in lv], 0.14, 4, caps=False)
            for r in range(4):
                with k.at(0, 0, 0, yaw=90 * r), k.at(0, -q * 0.93, 0.2):
                    with k.use(s + "trim"):
                        k.box(1.9, 1.7, 2.2, 0, 0.85)
                        s8.hood(k, 0, 2.2, 2.3, "triangle", 0.3, 0.2, 0.6)
                        k.prism([(-0.95, 0), (0.95, 0), (0.95, 1.4), (-0.95, 1.4)], 2.2, 2.45)
                    with k.use("glass"):
                        k.face([[-0.45, -0.02, 0.5], [0.45, -0.02, 0.5], [0.45, -0.02, 1.9], [-0.45, -0.02, 1.9]])
            t = q * scale
            if crest:
                if k.lod < 2:
                    with k.use("rail"):
                        for r in range(4):
                            with k.at(0, 0, h + 0.35, yaw=90 * r):
                                s8.sheet(k, [[-t, -t, 0], [t, -t, 0], [t, -t, 0.9], [-t, -t, 0.9]])
                spikes(k, sq(scale), h + 0.3, 2.8)


def west(k):
    p = house(k, WEST, "w", 0, 3, YARDS["west"], "clay", (3.6, 2.6), doors=(0, 1))
    for x, y in ((26.3, 64.2), (46.0, 49.6), (62.6, 59.2), (26.0, 83.5)):
        for c in bay_tower(k, "w", 6.0, 22.0, x, y):
            with k.at(0, 2.3, 22.6), k.use("clay"):
                k.pyramid([(-4.1, -4.1), (4.1, -4.1), (4.1, 4.1), (-4.1, 4.1)], 1.7)
            with k.at(0, 2.3, 22.55), k.use("wtrim"):
                k.flat([(-4.1, -4.1), (4.1, -4.1), (4.1, 4.1), (-4.1, 4.1)], 0, up=False)
    chimneys(k, [(33, 72, 90), (36, 64, 40), (52, 60, 120), (56, 81, 0), (40, 82, 0)], STYLE["w"]["top"] + 2.4, "redchimney")


def columns_loggia(k, x, y):
    """Pairs of columns over two storeys that carry an arch, in front of the corner towers of the north house."""
    with k.at(x, y, 0, yaw=s8.towards(x, y)):
        with k.use("ntrim"):
            k.box(6.4, 1.5, 0.5, 0, -1.4, 5.1, bottom=True)
            for s in (-1, 1):
                for d in (2.7, 1.85):
                    k.box(0.75, 0.9, 1.5, s * d, -1.6, 5.6)
                    s8.column(k, 5.6, 0.27, s * d, -1.6, 7.1, n=8)
                k.box(1.9, 1.3, 1.5, s * 2.25, -1.5, 12.7, bottom=True)
            k.box(6.4, 1.5, 0.35, 0, -1.4, 14.2, bottom=True)
            k.box(3.0, 0.9, 0.2, 0, -1.3, 9.9, bottom=True)
            s8.balusters(k, [(-1.4, -1.65), (1.4, -1.65)], 0.9, 10.1, step=0.35, post=9, w=0.24, r=0.09, n=5)


def north(k):
    house(k, NORTH, "n", 0, 4, YARDS["north"], "slate", (2.6, 2.1), doors=(3,))
    for x, y in ((28.0, -63.0), (43.0, -50.6)):
        mansard_tower(k, "n", 6.4, 22.4, x, y, 4.4, 0.55)
        columns_loggia(k, x, y)
    chimneys(k, [(33, -70, 90), (36, -80, 0), (55, -71, 0)], STYLE["n"]["top"] + 2.2, "redchimney")


def balconies(k, x, y, yaw, zs, s, w=3.6):
    """Stone balconies on consoles one above the other."""
    with k.at(x, y, 0, yaw=yaw), k.use(s + "trim"):
        for z in zs:
            k.box(w, 1.25, 0.28, 0, -0.6, z - 0.28, bottom=True)
            for q in (-1, 0, 1):
                s8.strip(k, 0.32, q * (w / 2 - 0.4), z - 1.2, 0.95, 1.0, ((0.15, 0), (0.3, 0.3), (0.6, 0.55), (0.95, 0.9), (1, 1)))
            s8.balusters(k, [(-w / 2 + 0.15, -0.1), (-w / 2 + 0.15, -1.1), (w / 2 - 0.15, -1.1), (w / 2 - 0.15, -0.1)], 0.95, z, step=0.3, post=9, w=0.24, r=0.09, n=5, grade="far")


def east(k):
    house(k, EAST, "e", 0, 9, YARDS["east"], "darkslate", (2.9, 2.9), doors=(0,))
    z = STYLE["e"]["top"]
    for x, y in ((-30.6, -61.6), (-30.4, -82.0), (-61.5, -28.4), (-68.8, -5.0)):
        with k.at(x, y, z):
            with k.use("darkslate"):
                k.pyramid([(-3.4, -3.4), (3.4, -3.4), (3.4, 3.4), (-3.4, 3.4)], 5.6, z=0.6)
            spikes(k, [(0, 0)], 6.1, 2.2)
            for r in range(4):
                with k.at(0, 0, 0, yaw=90 * r), k.at(0, -3.1, 0.4):
                    with k.use("etrim"):
                        k.box(1.7, 1.7, 2.0, 0, 0.85); s8.hood(k, 0, 2.0, 2.1, "triangle", 0.3, 0.2, 0.7)
                        k.prism([(-0.85, 0), (0.85, 0), (0.85, 1.6), (-0.85, 1.6)], 2.0, 2.25)
                    with k.use("glass"):
                        k.face([[-0.42, -0.02, 0.3], [0.42, -0.02, 0.3], [0.42, -0.02, 1.75], [-0.42, -0.02, 1.75]])
    # the domed tower
    x, y, w, z1 = -46.6, -43.2, 7.0, 24.6
    for c in bay_tower(k, "e", w, z1, x, y):
        with k.at(0, w / 2 - 0.7, z1 + 0.7):
            with k.use("etrim"):
                s8.balusters(k, [(-3.5, -3.5), (3.5, -3.5), (3.5, 3.5), (-3.5, 3.5)], 0.95, 0, post=3.5, w=0.3, r=0.11, closed=True, lace="erail")
            with k.use("darkslate"):
                s8.mansard(k, (-3.2, -3.2, 3.2, 3.2), (-0.9, -0.9, 0.9, 0.9), 0.0, 3.6, 6, 0.95, top=True)
            with k.use("zinc"):
                k.lathe([(1.15, 3.5), (1.15, 3.8), (0.8, 3.9), (0.75, 5.0), (1.05, 5.1), (1.0, 5.3), (0.8, 5.75), (0.2, 6.1), (0.08, 6.4), (0.03, 8.0)], 8, crease=30)
            for r in range(4):
                with k.at(0, 0, 0, yaw=90 * r), k.at(0, -3.05, 0.1), k.use("etrim"):
                    k.box(1.3, 1.6, 1.9, 0, 0.8); s8.hood(k, 0, 1.9, 1.7, "segment", 0.25, 0.16, 0.35)
                    with k.use("glass"):
                        k.face([[-0.35, -0.02, 0.4], [0.35, -0.02, 0.4], [0.35, -0.02, 1.7], [-0.35, -0.02, 1.7]])
    balconies(k, -46.3, -42.9, s8.towards(-46.3, -42.9) - 0, (6.5, 11.4, 15.9), "e")
    with k.at():
        x, y = -27.6, -58.0
        balconies(k, x, y, s8.towards(x, y), (6.5, 11.4, 15.9), "e", 3.2)
    chimneys(k, [(-41, -62, 60), (-35, -72, 90), (-52, -72, 90), (-56, -60, 90), (-70, -36, 20), (-71, -20, 10)], z + 3.4, "redchimney")


def lantern_turret(k, x, y):
    """Eight-sided corner of the south house with dome and open lantern."""
    z = STYLE["s"]["top"]
    with k.at(x, y, 0, yaw=s8.towards(x, y)):
        o = lambda r: [(r * math.cos(math.radians(22.5 + 45 * i)), r * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
        with k.use("slate"):
            s8.skirt(k, o(4.0), z - 0.05, o(2.9), z + 2.6); s8.skirt(k, o(2.9), z + 2.6, o(2.3), z + 4.6)
            k.face([[a, b, z - 0.05] for a, b in o(4.0)[::-1]])          # underside where it hangs over the eaves
        with k.use("zinc"):
            k.lathe([(2.2, z + 4.5), (2.45, z + 4.5), (2.5, z + 4.8), (2.1, z + 5.0), (1.9, z + 5.8), (1.2, z + 6.5), (0.95, z + 6.7), (0.0, z + 6.7)], 8, a0=22.5, a1=382.5)
            k.box(1.7, 1.7, 0.3, z=z + 6.6, bottom=True)
            for _ in k.ring(6, 0.62):
                k.cylinder(0.1, 1.9, 0, 0, z + 6.9, 5)
            k.lathe([(0.0, z + 8.7), (0.9, z + 8.7), (0.95, z + 8.95), (0.7, z + 9.4), (0.35, z + 9.8), (0.3, z + 10.1), (0.08, z + 10.5), (0.03, z + 12.6)], 8)
        for i in range(8):
            with k.at(0, 0, 0, yaw=45 * i), k.at(0, -3.45, z + 0.5):
                with k.use("strim"):
                    k.box(1.2, 1.4, 1.9, 0, 0.7, bottom=True); s8.hood(k, 0, 1.9, 1.5, "segment", 0.2, 0.15, 0.3)
                with k.use("glass"):
                    k.face([[-0.34, -0.02, 0.35], [0.34, -0.02, 0.35], [0.34, -0.02, 1.7], [-0.34, -0.02, 1.7]])


def south(k):
    house(k, SOUTH, "s", 0, 11, YARDS["south"], "slate", (3.2, 4.8), doors=(7, 10))
    for x, y in ((-37.6, 51.6), (-55.4, 32.8)):
        mansard_tower(k, "s", 6.6, 25.0, x, y, 6.0, 0.45)
    lantern_turret(k, -23.2, 64.2); lantern_turret(k, -66.0, 15.6)
    chimneys(k, [(-30, 74, 90), (-31, 88, 90), (-31, 98, 90), (-46, 64, 45), (-60, 60, 45), (-67, 42, 40), (-70, 25, 90), (-55, 98, 0), (-72, 97, 0)], STYLE["s"]["top"] + 4.6, "chimney")


def build(k):
    materials(k)
    west(k)
    north(k)
    east(k)
    south(k)
    for x, y in STATUES:
        monument_at(k, x, y)
    for x, y in ((24, 44), (24, -44), (-24, -44), (-24, 44)):
        k.lamp(x * 1.15, y * 1.15, 5.0, 14)


def monument_at(k, x, y):
    s8.monument(k, x, y, s8.towards(x, y))


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("kodaly_korond", build, e=E, n=N, front=FRONT, replaces=["r2832063", "r2834398", "r3461792", "r3463897"],
               rays=(56, 32, 24), info={"name": "Kodály körönd", "name_en": "Kodály körönd", "year": 1885})
