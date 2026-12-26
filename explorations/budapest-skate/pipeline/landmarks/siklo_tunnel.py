"""Castle Hill Funicular (Budavari Siklo, 1870, rebuilt 1986) and the two gates of the Castle Hill Tunnel (Adam Clark, 1853-1857).

Frame: x to the north, y uphill to the west, z = 0 at 137.1 m above the sea.  The levels of the two squares and of the two gates are read from the terrain (LEVELS below).

Looked up (Wikipedia): track 95 m long, rise 50.5 m, gauge 1.435 m; tunnel 350 m long, 9.5 m wide, 7.83 m high, 10.6 m high at the gates.
From the map: tracks, side walls, footbridges, both stations and the footprint of the east gate (33 x 10.5 m).
Measured in photographs 01, 02 and 04 (scale from the 33 m of the gate and from people): end blocks of the gate 17.7 m high, columns 11.4 m, arch 9.9 m wide and 11 m high,
ring of rough stones 16.6 m wide; lower station 4.3 m to the eaves and 7.2 m to the tips of its glass roofs; brick walls beside the station about 9 m high.

In the terrain of 26 December 2026 the squares lie 50 m apart, as in reality, and the track is 30 degrees steep; its lower end lies 2 m below the square and its
upper end in the hall under the upper station.  The west gate follows photograph 14.
"""
import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import numpy as np
from shapely.geometry import Polygon

from kit import arched, rect
from kit.kit import polygon, preview
from kit.site import Site
from shared_sandor_square import STATION, STATION_ALT, STATION_REACH, outline  # noqa: E402
from shared_palace import common_materials, frame, graded, publish, quad, ribbon, slab, spot, stone_wall, wall

E, N, FRONT = -78.45, -14.06, 74.0
site = Site(E, N, FRONT)
GROUND = 137.1                                                     # metres above the sea at z = 0
SHIFT = site.altitude() - GROUND


def ground(x, y):
    return float(site.ground(x, y)) + SHIFT


# LEVELS: lower square 106.8 m, road in the east gate 107.5 m, in the west gate 113.5 m above the sea (terrain); upper square 50.2 m above the lower one (published: 50 to 50.5 m)
SQUARE, ROAD, WEST = (round(ground(x, y), 1) for x, y in ((0.0, -62.0), (35.5, -50.0), (36.0, 312.0)))
UPPER = SQUARE + 50.2
Y0, YM, Y1 = -45.3, 37.4, 44.0                                       # lower end of the track, mouths in the upper wall, upper end
SLOPE = (UPPER - 4.56 - (SQUARE - 2.0)) / (YM - Y0)
CARS = False                                                       # the moving cars of web/src/world/transit.js take their place; True: two cars that stand still
DECK = 4.75                                                          # footbridges above the track


def tz(y):
    """Height of the top of the rails."""
    return SQUARE - 2.0 + SLOPE * (y - Y0)


def left_track(y):
    return -2.6 - 0.7 * (min(y, 39.1) - Y0) / 84.4


def left_wall(y):
    return -5.1 - 0.8 * (y + 39.6) / 77.0


def right_wall(y):
    return 2.3 - 0.8 * (y + 44.7) / 82.1


def materials(k):
    common_materials(k)
    k.material("stone", "#79715f", rough=0.92, pattern="ashlar", size=(1.5, 0.62), line=0.014, color2="#4f4a40", vary=0.24)
    k.material("darktrim", "#807867", rough=0.9, vary=0.24)
    k.material("rough", "#6d665b", rough=0.98, vary=0.3)
    k.material("wallstone", "#6b665d", rough=0.95, pattern="ashlar", size=(0.9, 0.36), line=0.02, color2="#4b4741", vary=0.24)
    k.material("brick", "#835a4f", rough=0.9, pattern="brick", size=(0.27, 0.078), line=0.012, color2="#a89a8c", vary=0.18)
    k.material("oldbrick", "#8c6c60", rough=0.95, pattern="brick", size=(0.29, 0.085), line=0.02, color2="#a89c8d", vary=0.34)
    k.material("westwall", "#8c867a", rough=0.96, pattern="ashlar", size=(0.75, 0.36), line=0.016, color2="#5f594f", vary=0.32)
    k.material("awning", "#cbc1a6", rough=0.9, vary=0.05)
    k.material("cap", "#a49e92", rough=0.9, vary=0.16)
    k.material("concrete", "#a19e95", rough=0.9, vary=0.14)
    k.material("steps", "#959188", rough=0.9, vary=0.12)
    k.material("railtop", "#7d6f66", rough=0.35, metal=0.8)
    k.material("rust", "#5b4336", rough=0.85, pattern="bands", size=(0.6, 0.6), color2="#8d857a", line=0.3)
    k.material("steel", "#b1b5b8", rough=0.4, metal=0.7)
    k.material("green", "#1f4a40", rough=0.5)
    k.material("wood", "#3b2116", rough=0.3, vary=0.06)
    k.material("gold", "#c39a45", rough=0.35, metal=0.6)
    k.material("carroof", "#b8c2c9", rough=0.35, metal=0.2)
    k.material("sign", "#7d6428", rough=0.35, metal=0.4)
    k.material("redwood", "#5a2420", rough=0.6)
    k.material("carglass", "#20262a", rough=0.08, kind="window", lit=0.95)
    k.material("stationglass", "#33403e", rough=0.08, kind="window", pattern="panes", size=(1.05, 0.95), color2="#1d3a30", line=0.07, lit=0.95)
    k.material("ironglass", "#2c3536", rough=0.08, kind="window", pattern="panes", size=(0.47, 0.8), color2="#1c2222", line=0.055, lit=0.9)
    k.material("gatewindow", "#2e363a", rough=0.12, kind="window", pattern="panes", size=(0.68, 0.66), color2="#6b6c67", line=0.07, lit=0.2)
    k.material("pyramid", "#64756f", rough=0.12, kind="glass", pattern="panes", size=(0.86, 1.6), color2="#33443c", line=0.06)
    k.material("roofgrey", "#6d7472", rough=0.6, pattern="seams", size=(0.55, 1.0), line=0.03, vary=0.12)
    k.material("greendoor", "#2d5a45", rough=0.5, pattern="planks", size=(0.6, 1.0), line=0.03, color2="#173026")
    k.material("setts", "#8b8780", rough=0.85, pattern="paving", size=(0.11, 0.11), line=0.014, color2="#625f58", vary=0.14)
    k.material("asphalt", "#49494a", rough=0.92, vary=0.1)
    k.material("tile", "#b09a78", rough=0.45, pattern="ashlar", size=(0.32, 0.16), line=0.006, color2="#7d6a50", vary=0.1)
    k.material("hall", "#3c3b38", rough=0.9)
    k.material("limestone", "#cdc7b6", rough=0.85, vary=0.12)
    k.material("hedge", "#3b5529", rough=1.0, vary=0.25)
    k.material("yellow", "#c7a22d", rough=1.0, vary=0.3)
    k.material("purple", "#6d4c7a", rough=1.0, vary=0.3)


# ---- the track ----
def flight(k, a, b, y0, y1, sides=True):
    """Concrete steps between the lines x = a(y) and x = b(y), a < b, parallel to the track."""
    n = round((y1 - y0) * SLOPE / 0.21)
    if k.lod:
        with k.use("steps"):
            ribbon(k, [(b(y), y, tz(y) + 0.02) for y in (y0, y1)], [(a(y), y, tz(y) + 0.02) for y in (y0, y1)])
        return
    y = np.linspace(y0, y1, n + 1)
    v, f = [], []
    for i in range(n):
        p, q, z0, z1 = y[i], y[i + 1], tz(y[i]) - 0.02, tz(y[i + 1]) - 0.02
        o = len(v)
        v += [[a(p), p, z0], [b(p), p, z0], [b(p), p, z1], [a(p), p, z1], [b(q), q, z1], [a(q), q, z1]]
        f += [[o, o + 1, o + 2], [o, o + 2, o + 3], [o + 3, o + 2, o + 4], [o + 3, o + 4, o + 5]]
        if sides:
            f += [[o + 1, o + 4, o + 2], [o, o + 3, o + 5]]
    with k.use("steps"):
        k.mesh(v, f)


def track(k):
    ys = np.linspace(Y0, Y1, 10 if k.lod == 0 else 3)
    with k.use("concrete"):
        ribbon(k, [(right_wall(y) + 0.1, y, tz(y) - 0.2) for y in ys], [(left_wall(y) - 0.1, y, tz(y) - 0.2) for y in ys])
    if k.lod == 2:
        return
    for c in (left_track, lambda y: 0.2):
        for s in (-0.75, 0.75):
            with k.use("rust"):
                ribbon(k, [(c(y) + s + 0.17, y, tz(y) - 0.17) for y in (Y0, Y1)], [(c(y) + s - 0.17, y, tz(y) - 0.17) for y in (Y0, Y1)])
            if k.lod == 0:
                with k.use("railtop"):
                    k.beam((c(Y0) + s, Y0, tz(Y0) - 0.09), (c(Y1) + s, Y1, tz(Y1) - 0.09), 0.075, 0.18)
        if k.lod == 0:
            with k.use("iron"), k.nocollide():
                k.tube([(c(Y0), Y0, tz(Y0) - 0.02), (c(Y1), Y1, tz(Y1) - 0.02)], 0.022, 4, caps=False)
                for y in np.arange(Y0 + 6, 38, 8.0):
                    k.box(0.42, 0.3, 0.14, c(y), y, tz(y) - 0.2)
    flight(k, lambda y: (left_track(y) + 0.2) / 2 - 0.3, lambda y: (left_track(y) + 0.2) / 2 + 0.3, Y0, 37.4)
    flight(k, lambda y: left_wall(y), lambda y: left_wall(y) + 0.85, -39.6, 37.4)
    flight(k, lambda y: right_wall(y) - 0.62, lambda y: right_wall(y), -44.7, 37.4)
    if k.lod == 0:                                                    # steel railings beside the outer stairs
        with k.use("steel"), k.nocollide():
            for x, y0 in ((lambda y: left_wall(y) + 0.95, -39.6), (lambda y: right_wall(y) - 0.72, -44.7)):
                for h in (0.55, 1.0):
                    k.tube([(x(y), y, tz(y) + h) for y in (y0, 37.2)], 0.035 if h == 1.0 else 0.022, 5, caps=False)
                for y in np.arange(y0 + 0.4, 37, 2.0):
                    k.box(0.07, 0.07, 1.2, x(y), y, tz(y) - 0.2, top=False)


def side_wall(k, x, y0, y1, n, s):
    """Wall beside the track: rough old brick, a sloping band, new brick with level steps under concrete slabs. s = 1: its inner face looks to +x."""
    T = 0.75
    n = max(3, n // (1, 2, 6)[k.lod])
    y = np.linspace(y0, y1, n + 1)
    top = [tz((y[i] + y[i + 1]) / 2) + 5.0 for i in range(n)]
    flip = lambda q: q if s > 0 else q[::-1]
    out = lambda t: x(t) - s * T
    with k.use("oldbrick"):
        for a, b in zip(y[:-1:max(1, 4 // (k.lod + 1))], list(y[max(1, 4 // (k.lod + 1))::max(1, 4 // (k.lod + 1))]) + [y1]):
            if b > a:
                k.mesh(flip([[x(a), a, tz(a) - 0.6], [x(b), b, tz(b) - 0.6], [x(b), b, tz(b) + 3.4], [x(a), a, tz(a) + 3.4]]), [[0, 1, 2], [0, 2, 3]], uv=flip([[a, tz(a)], [b, tz(b)], [b, tz(b) + 4], [a, tz(a) + 4]]))
    with k.use("brick"):
        for i in range(n):
            a, b, z = y[i], y[i + 1], top[i]
            k.mesh(flip([[x(a), a, tz(a) + 3.4], [x(b), b, tz(b) + 3.4], [x(b), b, z], [x(a), a, z]]), [[0, 1, 2], [0, 2, 3]], uv=flip([[a, tz(a) + 3.4], [b, tz(b) + 3.4], [b, z], [a, z]]))
            f0, f1 = (min(ground(out(t), t), tz(t) + 4) - 1.6 for t in (a, b))
            k.mesh(flip([[out(b), b, f1], [out(a), a, f0], [out(a), a, z], [out(b), b, z]]), [[0, 1, 2], [0, 2, 3]], uv=flip([[-b, f1], [-a, f0], [-a, z], [-b, z]]))
            lo, hi = sorted((x(a), out(a)))
            z0 = top[i - 1] if i else SQUARE - 1.5
            quad(k, [lo, a, z0], [hi, a, z0], [hi, a, z], [lo, a, z], uv=[[lo, z0], [hi, z0], [hi, z], [lo, z]])
    with k.use("cap"):
        for i in range(n):
            a, b = y[i], y[i + 1]
            k.box(T + (0.24 if k.lod < 2 else 0), b - a + (0.2 if k.lod < 2 else 0), 0.17, (x(a) + out(a)) / 2, (a + b) / 2, top[i], bottom=k.lod == 0)
    if k.lod < 2:
        with k.use("brick"):
            k.beam((x(y0) + s * 0.03, y0, tz(y0) + 3.4), (x(y1) + s * 0.03, y1, tz(y1) + 3.4), 0.2, 0.28)
    if k.lod == 0:
        with k.use("green"), k.nocollide():                           # cable pipe along the wall
            k.tube([(x(y0) + s * 0.1, y0, tz(y0) + 1.5), (x(y1) + s * 0.1, y1, tz(y1) + 1.5)], 0.03, 4, caps=False)


def lantern(k, x, y, z, h=1.5, light=5):
    """Black lantern of the hill on a short post."""
    if k.lod == 2:
        return
    with k.at(x, y, z), k.nocollide():
        with k.use("iron"):
            k.lathe([(0.1, 0), (0.045, 0.2), (0.035, h - 0.7), (0.1, h - 0.62)], 6)
            k.lathe([(0.25, h - 0.05), (0.1, h + 0.13), (0.05, h + 0.24), (0, h + 0.3)], 6)
        with k.use("bulb"):
            k.lathe([(0.11, h - 0.62), (0.21, h - 0.05)], 6)
        k.lamp(0, 0, h - 0.3, light)


def lattice_rail(k, a, b, z, h=1.02, rings=True):
    """Green iron railing: crosses between two bars, on the footbridges with rings."""
    with k.along(a, b, z) as L, k.use("green"):
        if k.lod == 2:
            return
        if k.lod:
            for z0, z1 in ((0.08, 0.2), (h - 0.12, h)):
                k.box(L, 0.08, z1 - z0, L / 2, 0, z0)
            return
        k.box(L, 0.09, 0.07, L / 2, 0, h, bottom=True); k.box(L, 0.06, 0.06, L / 2, 0, h - 0.16, bottom=True); k.box(L, 0.06, 0.06, L / 2, 0, 0.1, bottom=True)
        n = max(1, round(L / 0.62))
        w = L / n
        with k.nocollide():
            for i in range(n):
                x = i * w
                for p, q in (((x, 0.13), (x + w, h - 0.13)), ((x + w, 0.13), (x, h - 0.13))):
                    d = np.array([-(q[1] - p[1]), q[0] - p[0]]); d = d / np.hypot(*d) * 0.02
                    r = [[p[0] - d[0], p[1] - d[1]], [q[0] - d[0], q[1] - d[1]], [q[0] + d[0], q[1] + d[1]], [p[0] + d[0], p[1] + d[1]]]
                    k.mesh([[u, -0.01, v] for u, v in r] + [[u, 0.01, v] for u, v in r], [[0, 1, 2], [0, 2, 3], [6, 5, 4], [7, 6, 4]])
                if not rings:
                    continue
                t = np.linspace(0, 2 * math.pi, 7)[:-1]
                ring = [[x + w / 2 + c * math.cos(u), -0.015, h / 2 + 0.02 + c * math.sin(u)] for c in (0.13, 0.09) for u in t]
                j = np.arange(6)
                f = np.concatenate([np.column_stack([j, (j + 1) % 6, (j + 1) % 6 + 6]), np.column_stack([j, (j + 1) % 6 + 6, j + 6])])
                k.mesh(ring, f); k.mesh([[p[0], 0.015, p[2]] for p in ring], f[:, ::-1])
        for i in range(0, n + 1, 4):
            k.box(0.1, 0.1, h + 0.08, i * w, 0, 0)


def footbridge(k, y, x0, x1):
    z = tz(y) + DECK
    with k.use("concrete"):
        k.box(x1 - x0, 2.3, 0.14, (x0 + x1) / 2, y, z - 0.14, bottom=True)
    with k.use("green"):
        for s in (-1, 1):
            k.box(x1 - x0 - 0.8, 0.22, 0.52, (x0 + x1) / 2, y + s * 1.05, z - 0.62, bottom=True)
            if k.lod == 0:
                k.box(x1 - x0 - 0.8, 0.34, 0.06, (x0 + x1) / 2, y + s * 1.05, z - 0.64, bottom=True)
                for x in np.arange(x0 + 1.4, x1 - 0.6, 1.4):
                    slab_y = y + s * 1.19
                    k.box(0.07, 0.1, 0.42, x, slab_y, z - 0.57)
    lattice_rail(k, (x0 + 0.4, y - 1.05), (x1 - 0.4, y - 1.05), z)
    lattice_rail(k, (x0 + 0.4, y + 1.05), (x1 - 0.4, y + 1.05), z)
    if k.lod < 2:
        for x in (x0 + 0.1, x1 - 0.1):
            for s in (-1, 1):
                with k.use("limestone"):
                    k.box(0.62, 0.62, 2.4, x, y + s * 1.2, z - 1.2); k.box(0.78, 0.78, 0.14, x, y + s * 1.2, z + 1.2, bottom=True)
                if s > 0:
                    lantern(k, x, y + s * 1.2, z + 1.34, 1.9, 6)


def car(k, c, y):
    """One car: three cabins like stairs, dark varnished wood with gold lines. c: x of the track, y: its middle."""
    W, L = 2.3, 2.05
    if k.lod == 2:
        with k.use("wood"):
            for j in (-1, 0, 1):
                k.box(W, L, 2.9, c, y + j * L, tz(y + j * L) + 0.2)
        return
    with k.at(c, y, tz(y)):
        for j in (-1, 0, 1):
            with k.at(0, j * L, SLOPE * j * L + 0.75):
                q = [(-W / 2, -L / 2), (W / 2, -L / 2), (W / 2, L / 2), (-W / 2, L / 2)]
                for i, (p, r) in enumerate(zip(q, q[1:] + q[:1])):
                    with k.along(p, r) as w, k.use("wood"):
                        low = -0.45 + (0 if i else -0.1)
                        if i in (0, 2) and (j != -1 if i == 0 else j != 1):   # between two cabins only the upper strip is seen
                            quad(k, [0, 0, low], [w, 0, low], [w, 0, 2.05], [0, 0, 2.05])
                            continue
                        e = 0.36 if i in (1, 3) else 0.62
                        op = [rect(x, 0.95, b, 0.92) for x, b in ((0.12 + e / 2, e), (w / 2, w - 2 * e - 0.42), (w - 0.12 - e / 2, e))]
                        k.wall(w, 2.05 - low, op, z=low, depth=0.05, glass="carglass")
                        for o in op:
                            frame(k, o, 0.035, 0.012, "gold", edge=False)
                            x0, _, x1, _ = o[0].bounds
                            frame(k, rect((x0 + x1) / 2, 0.1, x1 - x0 - 0.06, 0.66), 0.03, 0.012, "gold", edge=False)
                with k.use("carroof"):
                    n = 7 if k.lod == 0 else 3
                    t = np.linspace(math.pi, 0, n)
                    arc = [((W / 2 + 0.08) * math.cos(a), 2.05 + 0.3 * math.sin(a)) for a in t]
                    k.plate(arc[::-1], L + 0.16, -L / 2 - 0.08)
        with k.use("iron"):
            pitch = math.degrees(math.atan(SLOPE))
            k.beam((-0.72, -3.15, -3.15 * SLOPE + 0.5), (-0.72, 3.05, 3.05 * SLOPE + 0.5), 0.14, 0.36); k.beam((0.72, -3.15, -3.15 * SLOPE + 0.5), (0.72, 3.05, 3.05 * SLOPE + 0.5), 0.14, 0.36)
            k.box(2.2, 0.16, 0.42, 0, -3.18, -3.18 * SLOPE + 0.42, bottom=True)
            if k.lod == 0:
                with k.nocollide():
                    for v in (-2.0, 1.9):
                        for s in (-1, 1):
                            k.tube([(s * 0.68, v, v * SLOPE + 0.32), (s * 0.82, v, v * SLOPE + 0.32)], 0.33, 10)
                    for s in (-1, 1):
                        k.tube([(s * 0.85, -3.2, -3.2 * SLOPE + 0.62), (s * 0.85, -3.62, -3.2 * SLOPE + 0.62)], 0.09, 6); k.tube([(s * 0.85, -3.6, -3.2 * SLOPE + 0.62), (s * 0.85, -3.68, -3.2 * SLOPE + 0.62)], 0.21, 9)
        if k.lod == 0:
            with k.use("bulb"), k.nocollide():
                k.sphere(0.12, 0, -L * 1.5 - 0.02, -L * SLOPE + 1.13, 7)


# ---- stations ----
def lower_station(k):
    F, C = 4.3, 2.9                                                   # eaves, height of the glass roofs
    x0, x1, y0, y1 = -4.8, 3.7, -51.2, -46.8
    m = (x0 + x1) / 2
    with k.at(0, 0, SQUARE):
        with k.use("setts"):                                          # platform between station and track
            k.flat([(-12.0, -51.6), (9.5, -51.6), (9.5, -45.3), (-4.6, -45.3), (-4.6, -39.5), (-12.0, -39.5)], 0.06)
            k.box(8.3, 0.4, 0.16, m, y0 - 0.45) if k.lod == 0 else None
        with k.use("wallstone"):                                      # pit at the end of the track
            quad(k, [2.4, -45.3, -2.7], [-4.6, -45.3, -2.7], [-4.6, -45.3, 0.06], [2.4, -45.3, 0.06])
            quad(k, [-4.6, -45.3, -2.7], [-4.6, -39.5, -2.7], [-4.6, -39.5, 0.06], [-4.6, -45.3, 0.06])
            quad(k, [2.3, -44.6, -2.7], [2.3, -45.3, -2.7], [2.3, -45.3, 0.06], [2.3, -44.6, 0.06])
        if k.lod < 2:
            with k.use("green"):
                k.box(5.4, 0.16, 1.16, m, -45.4, 0.06)
            with k.use("sign"):
                k.box(5.0, 0.06, 0.98, m, -45.29, 0.16)
            if k.lod == 0:
                with k.at(m, -45.25, 0, 180):
                    for x in (-1.25, 1.25):
                        frame(k, rect(x, 0.24, 2.32, 0.82), 0.03, 0.012, "gold", edge=False)
                with k.use("redwood"):                                # crossed wooden gates
                    for a in (-6.9, -4.4, 2.5, 4.3):
                        if a < -5 or a > 2:
                            for z in (0.12, 0.92):
                                k.box(1.7, 0.06, 0.1, a + 0.85, -45.1, z, bottom=True)
                            for z0, z1 in ((0.2, 0.92), (0.92, 0.2)):
                                k.beam((a, -45.1, z0), (a + 1.7, -45.1, z1), 0.05, 0.08)
                            for x in (a, a + 1.7):
                                k.box(0.09, 0.09, 1.1, x, -45.1, 0.06)
        with k.use("green"):
            for x in (x0, m, x1):
                for y in (y0, y1):
                    k.box(0.2, 0.2, F, x, y)
        for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x0, y1), (x0, y0))):
            with k.along(p, q) as L, k.use("stationglass"):
                k.wall(L, F - 0.1, z=0.05)
        with k.at(m, y1, 0, 180):                                     # towards the track: open between iron pillars, glass above
            wall(k, x1 - x0, F - 0.1, [rect(s * 2.1, 0, 3.7, 2.7, fill="open") for s in (-1, 1)], x=-(x1 - x0) / 2, depth=0.08) if k.lod == 2 else None
            with k.use("stationglass"):
                k.wall(x1 - x0, F - 0.1, [rect(s * 2.1, 0, 3.7, 2.7, fill="open") for s in (-1, 1)], x=-(x1 - x0) / 2, depth=0.08) if k.lod < 2 else None
        with k.use("sign"):                      # gutter
            for a, b in ((x0, m), (m, x1)):
                k.box(b - a + 0.5, y1 - y0 + 0.7, 0.24, (a + b) / 2, (y0 + y1) / 2, F - 0.12, bottom=True)
        with k.use("pyramid"):
            for a, b in ((x0, m), (m, x1)):
                k.pyramid([(a - 0.1, y0 - 0.2), (b + 0.1, y0 - 0.2), (b + 0.1, y1 + 0.2), (a - 0.1, y1 + 0.2)], C, F + 0.12)
        if k.lod == 0:
            with k.use("green"):
                for a, b in ((x0, m), (m, x1)):
                    c = ((a + b) / 2, (y0 + y1) / 2, F + 0.14 + C)
                    for p in ((a - 0.1, y0 - 0.2), (b + 0.1, y0 - 0.2), (b + 0.1, y1 + 0.2), (a - 0.1, y1 + 0.2)):
                        k.beam((*p, F + 0.14), c, 0.1, 0.1)
                    k.lathe([(0.1, 0), (0.05, 0.12), (0.09, 0.25), (0, 0.5)], 6, c[0], c[1], c[2] - 0.05)
                with k.at(m, y0 - 0.04, 0):
                    k.box(3.6, 0.08, 0.5, 0, 0, 3.35, bottom=True)
                    with k.use("greendoor"):
                        slab(k, -2.0, 0.05, 1.8, 0.05, 2.4); slab(k, 2.0, 0.05, 1.8, 0.05, 2.4)
            with k.use("gold"):                                       # letters of the name as small blocks
                for i, ch in enumerate("BUDAVARI SIKLO"):
                    if ch != " ":
                        k.box(0.15, 0.03, 0.27, m - 1.53 + i * 0.235, y0 - 0.1, 3.47)
        if k.lod < 2:                                                 # sloping glass canopy over the platform
            with k.use("pyramid"):
                a, b = x0 - 0.2, x1 + 0.2
                quad(k, [b, y1 + 1.7, 3.35], [a, y1 + 1.7, 3.35], [a, y1, 4.0], [b, y1, 4.0]); quad(k, [a, y1 + 1.7, 3.33], [b, y1 + 1.7, 3.33], [b, y1, 3.98], [a, y1, 3.98])
            with k.use("green"):
                k.box(b - a, 0.08, 0.12, m, y1 + 1.7, 3.28, bottom=True)
                for x in (x0 + 0.2, x1 - 0.2):
                    k.cylinder(0.11, 3.3, x, y1 + 1.45, 0) if k.lod == 0 else k.box(0.2, 0.2, 3.3, x, y1 + 1.45)
        for a, b, door in ((-12.0, -4.9, False), (3.8, 9.5, True)):   # brick rooms on both sides
            q = [(a, -51.0), (b, -51.0), (b, -46.6), (a, -46.6)]
            for i, (p, r) in enumerate(zip(q, q[1:] + q[:1])):
                with k.along(p, r) as L, k.use("brick"):
                    op = [] if i % 2 else [rect(L / 2 + 0.6, 0.05, 1.7, 2.35, fill="door")] if door or i == 2 else [rect(L / 2, 1.0, 3.2, 1.2)]
                    wall(k, L, 4.2, op, z=-0.7, depth=0.14, glass="stationglass", door="greendoor")
            with k.use("cap"):
                k.box(b - a + 0.2, 4.6, 0.18, (a + b) / 2, -48.8, 3.5, bottom=True)
        for x, y in ((-6.6, -41.2), (3.3, -45.6), (-9.8, -45.2), (7.4, -45.2)):
            lantern(k, x, y, 0.06, 2.6, 6)
        if k.lod < 2:
            k.lamp(-2.5, -49, 3.4, 9); k.lamp(1.5, -49, 3.4, 9); k.lamp(m, -45.8, 3.1, 7)


UP = [(-6.3, 39.1), (2.1, 39.1), (5.9, 42.9), (5.8, 49.9), (3.1, 53.0), (-5.5, 53.1), (-8.3, 49.5), (-8.1, 42.6)]


def upper_station(k):
    z = UPPER
    P = Polygon(UP)
    ring = lambda d: [tuple(p) for p in np.asarray(P.buffer(d, join_style="mitre").exterior.coords)[:-1]]
    with k.use("setts"):                                              # the square between the wall and the terrain
        k.flat(Polygon([(-25.7, 34.4), (-6.0, 37.9), (1.6, 37.5), (17.7, 38.2), (17.7, 44.3), (-25.7, 44.3)]).difference(P.buffer(-0.3)), z + 0.03)
        if k.lod < 2:                                                 # its edges, where the slope lies lower
            for p, q in (((-25.7, 44.3), (-25.7, 34.4)), ((17.7, 38.2), (17.7, 44.3)), ((17.7, 44.3), (-25.7, 44.3))):
                with k.along(p, q) as L:
                    quad(k, [0, 0, z - 4], [L, 0, z - 4], [L, 0, z + 0.03], [0, 0, z + 0.03])
    if k.lod == 2:
        with k.use("ironglass"):
            k.prism(UP, z - 0.5, z + 3.7, top=False)
        with k.use("roofgrey"):
            k.frustum(ring(0.6), 1.5, 0.55, z + 3.7)
            k.frustum([((x + 1.3) * 0.62 - 1.3, (y - 46.1) * 0.62 + 46.1) for x, y in UP], 0.9, 0.45, z + 5.5)
        return
    for L in k.sides(UP, z):
        n = max(1, round(L / 1.75))
        w = L / n
        op = [arched(w * (i + 0.5), 0.55, w - 0.32, 2.85, n=6) for i in range(n)]
        with k.use("iron"):
            wall(k, L, 3.75, op, z=0, depth=0.1, glass="ironglass")
            k.box(0.24, 0.24, 3.75, 0, 0)
            if k.lod == 0:
                slab(k, L / 2, 0.0, L, 0.09, 0.42)
                slab(k, L / 2, 3.45, L, 0.12, 0.3)
                for i in range(1, n):
                    slab(k, w * i, 0.4, 0.14, 0.09, 3.1)
    with k.use("roofgrey"):
        k.prism(ring(0.75), z + 3.62, z + 3.78, top=False, bottom=True)
        k.frustum(ring(0.75), 1.35, 0.56, z + 3.78)
        inner = [((x + 1.3) * 0.56 - 1.3, (y - 46.1) * 0.56 + 46.1) for x, y in UP]
        with k.use("ironglass"):
            k.prism(inner, z + 5.0, z + 5.75, top=False)
        wide = [((x + 1.3) * 0.64 - 1.3, (y - 46.1) * 0.64 + 46.1) for x, y in UP]
        k.prism(wide, z + 5.7, z + 5.82, top=False, bottom=True)
        k.frustum(wide, 0.75, 0.42, z + 5.82)
    if k.lod == 0:
        with k.use("iron"), k.nocollide():
            for x, y in inner:
                k.box(0.12, 0.12, 0.75, x, y, z + 5.0)
    lantern(k, -7.4, 38.6, z, 3.4, 7); lantern(k, 3.2, 38.6, z, 3.4, 7)
    k.lamp(-1.3, 38.0, z + 3.2, 6)


def upper_wall(k):
    """Wall of the upper square with the two mouths of the track, the balcony above them, and the hall behind."""
    z = UPPER
    a, b = left_wall(37.4), right_wall(37.4)
    with k.along((a - 0.8, 37.5), (b + 0.8, 37.5), 0) as L, k.use("oldbrick"):
        x = lambda t: t - a + 0.8
        op = [rect(x(c), z - 5.2, 2.75, 4.35, fill="open") for c in (left_track(37.4), 0.2)]
        k.wall(L, 6.7, op, z=z - 6.7, depth=0.8)
    with k.use("hall"):
        y0, y1, t, b0 = 38.0, Y1, z - 0.4, z - 5.7
        quad(k, [a, y0, b0], [a, y1, b0], [a, y1, t], [a, y0, t]); quad(k, [b, y1, b0], [b, y0, b0], [b, y0, t], [b, y1, t])
        quad(k, [a, y1, b0], [b, y1, b0], [b, y1, t], [a, y1, t]); quad(k, [a, y1, t], [b, y1, t], [b, y0, t], [a, y0, t])
    with k.use("concrete"):
        k.box(b - a + 2.0, 2.1, 0.3, (a + b) / 2, 38.2, z - 0.24, bottom=True)
    lattice_rail(k, (a - 0.9, 37.25), (b + 0.9, 37.25), z + 0.06, rings=False)
    foot = lambda x, y: ground(x, y) - 2.0
    stone_wall(k, [(-25.7, 33.8), (-23.7, 34.2), (-6.9, 37.3)], z + 0.85, foot, 0.7, mat="wallstone", cope="cap", step=7.0)
    stone_wall(k, [(2.3, 37.3), (17.7, 38.0)], z + 0.85, foot, 0.7, mat="wallstone", cope="cap", step=7.0)
    stone_wall(k, [(17.7, 38.0), (16.9, 48.0)], z + 0.85, foot, 0.5, mat="wallstone", cope="cap", step=7.0)


# ---- gates of the tunnel ----
def arch_line(w, h, n):
    """Outline of the opening from the right foot over the top to the left foot: steep at the sides, slightly pointed."""
    t = np.linspace(0, 1, n + 1)
    z = h * np.sin(t * math.pi / 2) ** 0.92
    x = w / 2 * np.clip(1 - (z / h) ** 3, 0, 1) ** 0.45
    right = np.column_stack([x, z])
    return np.concatenate([right, (right * [-1, 1])[::-1][1:]])


def fluted(k, h, r, x, y, z):
    """Doric column with 18 flutes, capital and square plate."""
    cap = 1.25
    with k.at(x, y, z), k.use("stone"):
        if k.lod:
            k.lathe([(r, 0), (r * 0.82, h - cap), (r * 1.18, h - 0.55)], 8 if k.lod == 1 else 5)
        else:
            m = 36
            a = np.arange(m) * 2 * math.pi / m
            f = np.where(np.arange(m) % 2 == 0, 1.0, 0.915)
            lev = [(0.0, r), (h * 0.45, r * 0.95), (h - cap, r * 0.82)]
            v = np.array([[q * g * math.cos(t), q * g * math.sin(t), zz] for zz, q in lev for t, g in zip(a, f)])
            i = np.arange(m); j = (i + 1) % m
            fs = [np.column_stack(t) for o in (0, m) for t in ((i + o, j + o, j + o + m), (i + o, j + o + m, i + o + m))]
            uv = np.array([[t * r, zz] for zz, q in lev for t in a])
            k.mesh(v, np.concatenate(fs), uv=uv)
            k.lathe([(r * 0.86, h - cap), (r * 0.9, h - cap + 0.1), (r * 0.84, h - cap + 0.16), (r * 1.2, h - 0.6), (r * 1.2, h - 0.5)], 20, crease=40)
        with k.use("darktrim"):
            k.box(r * 2.5, r * 2.5, 0.5, 0, 0, h - 0.5, bottom=True)


def dentils(k, L, z, w, h, d, gap):
    """Row of small blocks under a cornice, on a wall frame."""
    if k.lod:
        return
    n = int(L / (w + gap))
    v, f = [], []
    for i in range(n):
        x = L * (i + 0.5) / n
        o = len(v)
        v += [[x - w / 2, 0, z], [x - w / 2, -d, z], [x + w / 2, -d, z], [x + w / 2, 0, z], [x - w / 2, 0, z + h], [x - w / 2, -d, z + h], [x + w / 2, -d, z + h], [x + w / 2, 0, z + h]]
        f += [[o + 1, o + 2, o + 6], [o + 1, o + 6, o + 5], [o + 2, o + 3, o + 7], [o + 2, o + 7, o + 6], [o, o + 1, o + 5], [o, o + 5, o + 4], [o, o + 3, o + 2], [o, o + 2, o + 1]]
    with k.nocollide():
        k.mesh(v, f)


def sunburst(k, line, z0, n, reach, y):
    """Ring of rough wedge stones around the opening."""
    c = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    low = np.interp(z0, line[:len(line) // 2 + 1, 1], c[:len(line) // 2 + 1])
    s = np.linspace(low, c[-1] - low, n + 1)
    at = lambda t: np.array([np.interp(t, c, line[:, 0]), np.interp(t, c, line[:, 1])])
    top = line[:, 1].max()
    def outer(t):
        p = at(t)
        f = p[1] / top
        d = p - np.array([0, top * 0.30 * f + 0.0])
        return p + d / np.hypot(*d) * (reach[0] + (reach[1] - reach[0]) * f ** 1.5)
    with k.use("rough"):
        for i in range(n):
            g = 0.06
            a, b = s[i] + g, s[i + 1] - g
            p0, p1, q0, q1 = at(a), at(b), outer(a), outer(b)
            long, d = (1.0, 0.62) if i % 2 == 0 else (0.88, 0.5)
            q0, q1 = p0 + (q0 - p0) * long, p1 + (q1 - p1) * long
            v = [[*u, 0] for u in (p0, p1, q1, q0)]
            r = [p0 * 0.93 + q1 * 0.07, p1 * 0.93 + q0 * 0.07, q1 * 0.9 + p0 * 0.1, q0 * 0.9 + p1 * 0.1]
            v = [[u[0], 0.05, u[1]] for u in (p0, q0, q1, p1)] + [[u[0], -d * 0.7, u[1]] for u in (p0, q0, q1, p1)] + [[u[0], -d, u[1]] for u in (r[0], r[3], r[2], r[1])]
            f = []
            for o in (0, 4):
                for e in range(4):
                    h = (e + 1) % 4
                    f += [[o + e, o + h, o + h + 4], [o + e, o + h + 4, o + e + 4]]
            f += [[8, 9, 10], [8, 10, 11]]
            v, f = np.array(v, float), np.array(f)
            nrm = np.cross(v[f[-1, 1]] - v[f[-1, 0]], v[f[-1, 2]] - v[f[-1, 0]])
            k.mesh(v + [0, y, 0], f if nrm[1] < 0 else f[:, ::-1])


TUBE = 9.5, 7.83                                                     # width and height of the tube behind the gates, castle_tunnel.py


def barrel(k, line, y0, y1, lean=0.0):
    """Inside of the opening with road, kerbs and footways: narrows from the opening of the gate to the size of the tube, so that no gap is left between the two.
    lean: metres that the front of the gate goes back per metre of height."""
    w = line[:, 0].max()
    end = arch_line(*TUBE, (len(line) - 1) // 2)
    c = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    with k.use("tile"):
        for i in range(len(line) - 1):
            a, b, c1, d1 = line[i], line[i + 1], end[i], end[i + 1]
            k.mesh([[b[0], y0 + b[1] * lean, b[1]], [d1[0], y1, d1[1]], [c1[0], y1, c1[1]], [a[0], y0 + a[1] * lean, a[1]]], [[0, 1, 2], [0, 2, 3]], uv=[[y0, c[i + 1]], [y1, c[i + 1]], [y1, c[i]], [y0, c[i]]])
    with k.use("asphalt"):
        k.flat([(-w, y0 - 0.6), (w, y0 - 0.6), (w, y1), (-w, y1)], -0.05)
    if k.lod < 2:
        with k.use("coping"):
            for s in (-1, 1):
                k.box(1.35, y1 - y0, 0.2, s * (w - 0.67), (y0 + y1) / 2, -0.05)


def east_gate(k):
    """Gate on Clark Adam ter. Local frame: x along the front, y = 0 the front of the end blocks, z = 0 the road."""
    W, D, B = 33.0, 10.5, 8.9                                        # width, depth, inner edge of the end blocks
    M = 1.5                                                           # the middle lies back
    T, TOP = 12.9, 17.7
    line = arch_line(9.9, 11.0, (14, 6, 3)[k.lod])
    hole = polygon([tuple(p) for p in np.concatenate([[[4.95, -0.3]], line, [[-4.95, -0.3]]])], fill="open")
    with k.use("stone"):
        with k.at(0, M):
            k.wall(2 * B + 0.2, TOP, [hole], x=-B - 0.1, z=-1.0, depth=1.2, back=1.2)
        for s in (-1, 1):
            a, b = sorted((s * B, s * W / 2))
            m = (a + b) / 2
            with k.at(0, 1.9):                                        # wall between the columns
                op = [rect(m, 1.8, 1.4, 2.1), rect(m, 5.1, 1.4, 3.4), rect(m, 9.7, 1.4, 1.75)]
                wall(k, b - a, T + 1.5, op, x=a, z=-1.5, depth=0.4, glass="gatewindow")
                for o in op:
                    frame(k, o, 0.22, 0.12, "darktrim")
            q = s * B
            quad(k, *([[q, 1.9, -1.5], [q, 0.4, -1.5], [q, 0.4, 1.4], [q, 1.9, 1.4]] if s > 0 else [[q, 0.4, -1.5], [q, 1.9, -1.5], [q, 1.9, 1.4], [q, 0.4, 1.4]]))
            for i in ((0,) if k.lod == 2 else (0, 1)):                # plinth with two steps
                k.box(b - a + 0.3 - i * 0.3, 2.6 - i * 0.3, (0.55, 1.5)[i] + 2.0, m, 0.95 + i * 0.15, -2.0)
            for x in (B + 1.25, W / 2 - 1.25):
                fluted(k, T - 1.5, 1.1, s * x, 1.1, 1.5)
            x = s * (W / 2 - 0.15)                                    # outer side of the block, retaining wall colour
            quad(k, *([[x, 1.9, -3], [x, D, -3], [x, D, TOP - 1], [x, 1.9, TOP - 1]] if s > 0 else [[x, D, -3], [x, 1.9, -3], [x, 1.9, TOP - 1], [x, D, TOP - 1]]))
        # entablature: runs forward over the end blocks
        path = lambda o: [(-W / 2, D), (-W / 2, 0.0), (-B, 0.0), (-B, M), (B, M), (B, 0.0), (W / 2, 0.0), (W / 2, D)]
        for p, q in zip(path(0)[:-1], path(0)[1:]):
            with k.along(p, q) as L:
                k.wall(L, TOP - 1.3 - T, z=T)
                with k.use("darktrim"):
                    dentils(k, L, T + 1.18, 0.22, 0.16, 0.12, 0.2); dentils(k, L, T + 3.0, 0.32, 0.34, 0.26, 0.34)
        for s in (-1, 1):                                             # underside over the columns
            a, b = sorted((s * B, s * W / 2))
            k.face([[a, 1.95, T], [b, 1.95, T], [b, 0, T], [a, 0, T]])
    with k.use("darktrim"):
        k.sweep([(0, 0), (0.12, 0), (0.12, 0.14), (0, 0.18)], path(0), z=T + 1.34) if k.lod == 0 else None
        cornice = [(0, 0), (0.3, 0.05), (0.35, 0.35), (1.05, 0.42), (1.05, 0.95), (1.3, 1.3), (1.3, 1.45), (0, 1.5)] if k.lod < 2 else [(0, 0), (1.1, 0.4), (1.2, 1.45), (0, 1.5)]
        k.sweep(cornice, path(0), z=TOP - 1.45)
        for s in (-1, 1):                                             # its ends on the hill side (the end caps of k.sweep look inwards)
            f = [[s * (W / 2 + o), D + 0.01, TOP - 1.45 + h] for o, h in cornice]
            k.face(f if s < 0 else f[::-1])
    with k.use("cap"):
        k.flat([(-W / 2, D + 1.2), (-W / 2, 0), (-B, 0), (-B, M), (B, M), (B, 0), (W / 2, 0), (W / 2, D + 1.2)], TOP + 0.04)
    if k.lod < 2:
        for x0 in (-11.2, 7.2):                                       # planters on the terrace over the gate
            with k.use("wallstone"):
                k.box(4.4, 4.5, 0.7, x0 + 2.2, 7.6, TOP)
            with k.use("hedge"):
                k.box(3.9, 4.0, 1.2, x0 + 2.2, 7.6, TOP)
        with k.use("green"):                                          # iron railing with posts
            rim = [(-W / 2 + 0.2, D), (-W / 2 + 0.2, 0.2), (-B - 0.2, 0.2), (-B - 0.2, M + 0.2), (B + 0.2, M + 0.2), (B + 0.2, 0.2), (W / 2 - 0.2, 0.2), (W / 2 - 0.2, D)]
            for p, q in zip(rim[:-1], rim[1:]):
                lattice_rail(k, p, q, TOP + 0.05, 1.05, rings=False)
        if k.lod == 0:
            sunburst(k, line, 1.0, 29, (3.3, 1.75), M)
            with k.use("rough"):
                with k.at(0, M - 0.25, 11.0):                         # lion head as keystone
                    k.blobs([(0, 0, 0.9, 0.85, 0.7, 1.0), (0, -0.62, 0.75, 0.42, 0.42, 0.5), (0, -0.95, 0.45, 0.27, 0.22, 0.22), (-0.5, -0.45, 1.35, 0.2, 0.2, 0.25), (0.5, -0.45, 1.35, 0.2, 0.2, 0.25)], 0.12, 0.12, tris=500)
            with k.use("darktrim"):
                with k.at(0, M - 0.3, 13.2):                          # coat of arms with crown between branches
                    k.plate([(0, -0.05), (0.6, 0.25), (0.95, 0.9), (0.95, 2.2), (-0.95, 2.2), (-0.95, 0.9), (-0.6, 0.25)], 0.35, -0.2)
                    k.blobs([(0, 0, 2.65, 0.75, 0.35, 0.3), (0, 0, 3.0, 0.45, 0.3, 0.25), (-1.35, 0, 0.9, 0.42, 0.25, 1.0), (1.35, 0, 0.9, 0.42, 0.25, 1.0), (-1.2, 0, 1.9, 0.3, 0.22, 0.55), (1.2, 0, 1.9, 0.3, 0.22, 0.55), (0, 0.05, -0.1, 1.5, 0.3, 0.22)], 0.12, 0.1, tris=600)
        else:
            sunburst(k, line, 1.0, 9, (3.0, 1.75), M)
    barrel(k, line, M + 0.1, D)
    if k.lod < 2:
        for y in (3.0, 7.5):
            k.lamp(0, y, 8.8, 60)
    for x, y, p in ((-13, -11, 170), (-5, -13, 170), (5, -13, 170), (13, -11, 170)):
        spot(k, x, y, 0.6, p, (x * 0.9, 1.5))


def west_gate(k):
    """Gate on Alagut utca, photograph 14 (Wikimedia Commons, "Buda Castle Tunnel west, Varkerulet, 2016 Budapest"): a bare wall of rough grey ashlar that leans back, the opening cut into
    it without any frame but the joints of the arch stones, on top an iron railing with plants and the glazed pavilion of a restaurant under a flat cream awning (its outline of 18.6 x 18.6 m
    comes from the map).  Height of the wall from the arch of 10.6 m below it.  Guessed: the lower parts at both ends, the inside of the pavilion.  Left out: the brick stairs beside the wall."""
    W, D, BACK, H, LEAN = 26.0, 7.0, 15.0, 13.6, 3.4                  # width, length of the mouth, end of the terrace in the slope, height, degrees
    line = arch_line(9.9, 10.6, (12, 6, 3)[k.lod])
    lean = math.tan(math.radians(LEAN))
    hole = polygon([tuple(p) for p in np.concatenate([[[4.95, -0.3]], line, [[-4.95, -0.3]]])], fill="open")
    with k.use("westwall"):
        with k.at(pitch=-LEAN):
            k.wall(W, H + 1.5, [hole], x=-W / 2, z=-1.5, depth=1.0)
        for s in (-1, 1):
            w = [[s * W / 2, -1.5 * lean, -1.5], [s * W / 2, BACK, -1.5], [s * W / 2, BACK, H + 0.12], [s * W / 2, H * lean, H + 0.12]]
            k.face(w if s > 0 else w[::-1])
        quad(k, [W / 2, BACK, 8.6], [-W / 2, BACK, 8.6], [-W / 2, BACK, H + 0.12], [W / 2, BACK, H + 0.12])           # over the tube, seen from the slope
    if k.lod == 0:                                                    # arch stones, smoother and lighter than the wall, hardly in front of it
        c = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        at = lambda t: np.array([np.interp(t, c, line[:, 0]), np.interp(t, c, line[:, 1])])
        n = 27
        with k.use("darktrim"), k.at(pitch=-LEAN), k.nocollide():
            for i in range(n):
                a, b = at(c[-1] * i / n + 0.02), at(c[-1] * (i + 1) / n - 0.02)
                out = lambda q: q + (q - [0, 3.0]) / np.hypot(*(q - [0, 3.0])) * (1.6 if i == n // 2 else 0.75 if i % 2 else 0.95)
                k.face([[b[0], -0.05, b[1]], [a[0], -0.05, a[1]], [out(a)[0], -0.05, out(a)[1]], [out(b)[0], -0.05, out(b)[1]]])
    with k.use("cap"):
        k.flat([(-W / 2, H * lean - 0.12), (W / 2, H * lean - 0.12), (W / 2, BACK), (-W / 2, BACK)], H + 0.12)
        k.box(W, 0.12, 0.3, 0, H * lean - 0.08, H - 0.18, bottom=True)
    y0 = H * lean + 0.25
    for p, q in (((-W / 2 + 0.1, y0), (W / 2 - 0.1, y0)), ((W / 2 - 0.1, y0), (W / 2 - 0.1, BACK - 1)), ((-W / 2 + 0.1, BACK - 1), (-W / 2 + 0.1, y0))):
        lattice_rail(k, p, q, H + 0.12, 0.8, rings=False)
    if k.lod < 2:
        with k.use("hedge"), k.nocollide():
            for x in np.arange(-W / 2 + 1.0, W / 2 - 0.5, 1.25):
                k.box(1.0, 0.4, 0.55 + 0.12 * math.sin(x * 5), x, y0 + 0.45, H + 0.12)
    x0, x1, a, b, z = -9.5, 9.1, 2.6, BACK - 0.6, H + 0.12            # the restaurant
    with k.use("ironglass"):
        for p, q in (((x0, a), (x1, a)), ((x1, a), (x1, b)), ((x1, b), (x0, b)), ((x0, b), (x0, a))):
            with k.along(p, q) as L:
                quad(k, [0, 0, z], [L, 0, z], [L, 0, z + 2.5], [0, 0, z + 2.5])
    with k.use("awning"):
        k.prism([(x0 - 0.9, a - 1.1), (x1 + 0.9, a - 1.1), (x1 + 0.9, b), (x0 - 0.9, b)], z + 2.5, z + 3.0, bottom=True)
        k.hip_roof([(x0 - 0.9, a - 1.1), (x1 + 0.9, a - 1.1), (x1 + 0.9, b), (x0 - 0.9, b)], 0.9, z + 3.0)
    if k.lod == 0:
        with k.use("wood"):
            for x in np.linspace(x0, x1, 7):
                k.box(0.12, 0.12, 2.5, x, a - 0.06, z)
    barrel(k, line, 0.1, D, lean)
    if k.lod < 2:
        k.lamp(0, 4, 8.6, 60)
    for x in (-9, 0, 9):
        spot(k, x, -11, 0.6, 120, (x * 0.9, 0))


def zero_stone(k):
    """Kilometre zero, a limestone ring 3 m high (Miklos Borsos, 1975)."""
    x, y = -11.2, -81.2
    z = ground(x, y)
    with k.at(x, y, z - 0.1), k.use("limestone"):
        if k.lod == 2:
            return
        k.box(2.2, 1.3, 0.55)
        n = 18 if k.lod == 0 else 8
        t = np.linspace(0, 2 * math.pi, n + 1)
        out = [(1.0 * math.cos(a), 2.05 + 1.5 * math.sin(a)) for a in t]
        inn = [(0.42 * math.cos(a), 2.05 + 0.85 * math.sin(a)) for a in t]
        for i in range(n):
            (a, b), (c, d) = (out[i], out[i + 1]), (inn[i], inn[i + 1])
            quad(k, [c[0], -0.3, c[1]], [a[0], -0.3, a[1]], [b[0], -0.3, b[1]], [d[0], -0.3, d[1]]); quad(k, [a[0], 0.3, a[1]], [c[0], 0.3, c[1]], [d[0], 0.3, d[1]], [b[0], 0.3, b[1]])
            quad(k, [a[0], -0.3, a[1]], [a[0], 0.3, a[1]], [b[0], 0.3, b[1]], [b[0], -0.3, b[1]]); quad(k, [c[0], 0.3, c[1]], [c[0], -0.3, c[1]], [d[0], -0.3, d[1]], [d[0], 0.3, d[1]])


def walls_of_the_square(k):
    """Red walls beside the lower station, dark walls beside the gate, and the strips of grass behind them."""
    foot = SQUARE - 1.8
    top_l, top_r = SQUARE + 10.0, SQUARE + 9.2
    stone_wall(k, [(-34.0, -42.0), (-28.0, -39.7), (left_wall(-39.6) - 0.7, -39.7)], [top_l - 1.9, top_l, top_l], foot, 0.9, mat="brick", cope="cap")
    stone_wall(k, [(right_wall(-44.7) + 0.7, -44.7), (11.5, -44.7)], top_r, foot, 0.9, mat="brick", cope="cap")
    stone_wall(k, [(11.5, -44.5), (19.4, -41.2)], [top_r, top_r + 1.2], foot, 1.2, 0.05, mat="wallstone", cope="cap")
    stone_wall(k, [(51.6, -41.0), (66.0, -43.5)], [top_r - 0.1, top_r - 3.1], foot, 1.2, 0.05, mat="wallstone", cope="cap")
    if k.lod < 2:
        with k.use("wallstone"):                                      # low planted beds in front of the dark wall
            k.box(6.5, 1.2, 0.8, 15.0, -45.6, SQUARE - 0.1)
        with k.use("hedge"):
            k.box(6.1, 0.9, 1.3, 15.0, -45.6, SQUARE)
    with k.use("grass"):
        k.flat([(-28.0, -39.0), (left_wall(-39) - 0.7, -39.0), (left_wall(-34) - 0.7, -34.0), (-28.0, -34.0)], top_l - 0.75)
        k.face([[-33.0, -41.0, top_l - 2.7], [-28.0, -39.0, top_l - 0.75], [-28.0, -34.0, top_l - 0.75], [-33.5, -35.0, top_l - 2.0]])
        k.flat([(right_wall(-44) + 0.7, -44.0), (11.5, -44.0), (18.9, -41.0), (18.9, -37.5), (right_wall(-38) + 0.7, -37.5)], top_r - 0.75)


def flower_beds(k):
    """Round beds on the island of Clark Adam ter."""
    if k.lod == 2:
        return
    (cx, cy), n = ISLAND, (40, 16)[k.lod]
    z = max(ground(cx + 7 * math.cos(a), cy + 7 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)) + 0.05
    with k.at(cx, cy, z):
        for r0, r1, h, m in ((0.0, 2.6, 0.95, "hedge"), (2.6, 4.6, 0.22, "yellow"), (4.6, 5.6, 0.18, "purple"), (5.6, 6.1, 0.2, "yellow")):
            with k.use(m):
                k.lathe([(r1, -0.8), (r1, h * 0.8), (r1 - 0.12, h), (r0, h)], n)


ISLAND = (34.7, -111.2)                                             # middle of the roundabout on the map


def build(k):
    materials(k)
    track(k)
    side_wall(k, left_wall, -39.6, 37.4, 34, 1)
    side_wall(k, right_wall, -44.7, 37.4, 36, -1)
    for y, x0, x1 in ((-8.85, -7.2, 4.6), (9.95, -7.2, 4.3)):
        footbridge(k, y, x0, x1)
    for i, y in enumerate((-36, -27, -18, 1, 20, 28, 35)):
        lantern(k, left_wall(y) - 0.4, y, tz(y) + 5.0, 1.3); lantern(k, right_wall(y) + 0.4, y + 2.2, tz(y) + 5.9, 1.3)
    if CARS:
        car(k, left_track(-25.0), -25.0); car(k, 0.2, 26.5)
    lower_station(k); upper_station(k); upper_wall(k); walls_of_the_square(k)
    with k.at(35.5, -41.9, ROAD, 0.87):
        east_gate(k)
    with k.at(36.1, 308.1, WEST, 180):
        west_gate(k)
    zero_stone(k); flower_beds(k)


# the trough of the track, the pit at its end, and the two mouths of the tunnel are free of ground
CUT = [[(-4.6, -45.3), (2.3, -45.3), (right_wall(37.4), 37.4), (right_wall(37.4), Y1), (left_wall(37.4), Y1), (left_wall(37.4), 37.4), (-5.1, -39.6), (-4.6, -39.6)],
       [(19.2, -42.2), (51.8, -41.8), (51.6, -30.6), (19.0, -31.0)], [(-28.0, -39.7), (-6.0, -39.7), (-6.0, -34.3), (-28.0, -34.3)], [(3.1, -44.7), (11.5, -44.7), (18.9, -41.6), (18.9, -37.8), (3.1, -37.8)],
       [(30.2, 300.8), (42.0, 300.8), (42.0, 308.6), (30.2, 308.6)]]
def beside_track(x, y):
    """Ground beside the walls of the track: never higher than the slabs on them."""
    return min(ground(x, y), tz(y) + 3.3)


TRACK = [(left_wall(-46) - 0.7, -46.0), (right_wall(-46) + 0.7, -46.0), (right_wall(39) + 0.7, 39.0), (left_wall(39) - 0.7, 39.0)]
if abs(UPPER + GROUND - STATION_ALT) > 0.01:
    raise ValueError(f"the upper station stands at {UPPER + GROUND} m, but shared_sandor_square.py leads the ground to {STATION_ALT} m")
PADS = [*graded(site, GROUND, [(left_wall(-34) - 3.0, -34.0), (left_wall(-34), -34.0), (left_wall(34), 34.0), (left_wall(34) - 3.0, 34.0)], beside_track, 7.0, keep=[TRACK, [(-60, 33), (60, 33), (60, 60), (-60, 60)]], least=0.2),
        *graded(site, GROUND, [(right_wall(-36), -36.0), (right_wall(-36) + 3.0, -36.0), (right_wall(34) + 3.0, 34.0), (right_wall(34), 34.0)], beside_track, 7.0, keep=[TRACK, [(-60, 33), (60, 33), (60, 60), (-60, 60)]], least=0.2),
        *graded(site, GROUND, STATION, lambda x, y: UPPER, STATION_REACH, keep=[TRACK, outline(site), [(-60, 30), (60, 30), (60, 38), (-60, 38)], [(-60, 30), (-27, 30), (-27, 60), (-60, 60)], [(18, 30), (60, 30), (60, 60), (18, 60)]]),
        ([(-28.0, -38.0), (-6.0, -38.0), (-6.0, -31.5), (-28.0, -31.5)], SQUARE + 9.2), ([(3.2, -43.0), (18.4, -40.5), (18.4, -36.5), (3.2, -36.5)], SQUARE + 8.4),
        ([(19.6, -31.2), (51.6, -31.0), (51.6, -27.5), (19.6, -27.5)], ROAD + 17.7),
        ([(-28.0, -48.0), (15.0, -48.0), (15.0, -43.4), (11.5, -44.8), (2.4, -44.8), (2.4, -45.6), (-5.0, -45.6), (-5.0, -39.8), (-28.0, -39.8)], SQUARE),
        ([(17.5, -48.0), (54.0, -48.0), (52.0, -39.5), (19.0, -39.5), (19.0, -41.5), (17.5, -42.2)], ROAD),
        ([(24.0, 309.0), (49.0, 309.0), (49.0, 322.0), (24.0, 322.0)], WEST)]
PADS += [([(x0, y - 1.7), (x1, y - 1.7), (x1, y + 1.7), (x0, y + 1.7)], tz(y) + DECK - 0.03) for y in (-8.85, 9.95) for x0, x1 in ((-10.0, -6.6), (3.6, 7.2))]
BOX = (-50, -110, 80, 70)
REPLACES = ["w293068538", "w33300733", "w347623537", "w756491478", "w904417742"]  # restaurant over the west gate, which closed the tunnel as a house of the city; shed that stood in the wall of the lower station


if __name__ == "__main__":
    if not all(Polygon(p).is_valid for p in CUT) or not all(Polygon(p).is_valid for p, _ in PADS):
        raise ValueError("a ground polygon crosses itself")
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], eval(sys.argv[3]), size=eval(sys.argv[4]) if len(sys.argv) > 4 else (480, 320), lod=int(sys.argv[5]) if len(sys.argv) > 5 else 0, night=len(sys.argv) > 6)
        raise SystemExit
    publish("siklo_tunnel", build, E, N, FRONT, ground=GROUND, replaces=REPLACES, cut=CUT, pads=PADS,
           info={"name": "Castle Hill Funicular and Tunnel", "hu": "Budavári Sikló és Váralagút", "year": "1870 (funicular), 1857 (tunnel)", "architect": "Ödön Széchenyi, Henrik Wohlfahrt; Adam Clark",
                 "text": "Funicular from the Chain Bridge to the Royal Palace, beside the gate of the 350 m long tunnel under Castle Hill."})
