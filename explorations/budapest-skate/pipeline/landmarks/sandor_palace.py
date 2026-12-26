"""Sandor Palace (Johann Aman, Mihaly Pollack, 1803-1806), office of the president of the republic, on Szent Gyoergy ter beside the funicular.

Frame: front to the square (-y), z = 0 at 160.5 m above the sea, the pavement before the door.
From the map: footprint 47.8 x 62.6 m with a court.  Measured in photograph 01 (20.4 px a metre, scale from the front): 11 axes 3.71 m apart, porch 5.9 m high,
upper windows 6.8 to 9.8 m, main cornice 12.2 m, gable 12.4 m wide with its tip at 16.4 m, ridge 19.5 m.  West side after photograph 05: 13 axes (2 + 3 + 3 + 3 + 2) with a door
in the middle.  Guessed: the sides towards the river and towards the monastery, the walls of the court.
The terrain of 26 December 2026 falls by 5 m along the front, from 161.6 m at the street to 156.4 m at the funicular; in the photographs the front is level.  160.5 m is a compromise: the door
of the west side then lies at the height of the street (163.3 m), and before the front the pavement falls towards the station and the square (shared_sandor_square.py).  Streets keep the terrain; small pads (graded)
lead from them to the walls.
"""
import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import numpy as np
from shapely.geometry import Point, Polygon

from kit import rect
from kit.kit import preview
from kit.site import Site
from shared_sandor_square import FORECOURT, altitude
from shared_palace import common_materials, frame, graded, hood, lattice, publish, quad, slab, spot, wall

E, N, FRONT = -160.58, 7.64, 154.6
site = Site(E, N, FRONT)
GROUND = 160.5
SHIFT = site.altitude() - GROUND
OUT = [(-22.3, -30.2), (20.3, -30.3), (24.0, 23.8), (24.8, 30.1), (-22.1, 32.2), (-23.0, 5.3)]
COURTYARD = [(-5.7, 21.1), (7.2, 20.4), (5.6, -10.8), (3.5, -12.9), (-4.7, -12.5), (-7.2, -9.6)]
CORNICE = 12.2
BASE = -4.6                                                         # foot of the front, below the lowest pavement
C, STEP = -0.95, 3.71                                                # middle axis of the front, distance of the axes


def ground(x, y):
    return float(site.ground(x, y)) + SHIFT


def before_front(x, y):
    """Pavement before the front: level at the door, falling towards the station of the funicular on the right and towards the square."""
    return altitude(*map(float, site.to_world(x, y))) - GROUND


def laid(x, y):
    """Height that the ground step will make of the pads there (packlib.Terrain): each has a slope of 3 m round it, and the later one wins."""
    z = ground(x, y)
    for poly, h in PADS:
        z += (h - z) * max(1 - Polygon(poly).distance(Point(x, y)) / 3.0, 0)
    return z


def beside_west(y):
    """Pavement along the west side: it climbs with the street, 2.0 m at the door in the middle."""
    return float(np.interp(y, (-31.0, 32.0), (0.4, 3.5)))


def materials(k):
    common_materials(k)
    k.material("plaster", "#dcd9d4", rough=0.88, vary=0.07)
    k.material("limestone", "#cfc6b4", rough=0.82, pattern="ashlar", size=(1.2, 0.5), line=0.01, color2="#a69c88", vary=0.13)
    k.material("carved", "#d3cbbc", rough=0.82, vary=0.12)
    k.material("tiles", "#704b41", rough=0.85, pattern="tiles", size=(0.2, 0.33), line=0.02, color2="#4d342d", vary=0.22)
    k.material("shutter", "#8b9a94", rough=0.6, pattern="bands", size=(0.09, 0.09), line=0.025, color2="#66736e")
    k.material("panes", "#2a3238", rough=0.1, kind="window", pattern="panes", size=(0.62, 0.62), color2="#c8ccc6", line=0.06, lit=0.4)
    k.material("greydoor", "#71827b", rough=0.55, vary=0.05)
    k.material("lattice", "#4c524f", rough=0.5, metal=0.4, pattern="lattice", size=(0.26, 0.42), line=0.035)
    k.material("gutter", "#6e7a7a", rough=0.5, metal=0.3)
    k.material("brickstack", "#a06a50", rough=0.9, pattern="brick", size=(0.27, 0.078), line=0.012, color2="#c1b09a", vary=0.15)
    k.material("red", "#b3352c", rough=0.8)
    k.material("white", "#e6e4de", rough=0.8)
    k.material("greenpaint", "#3f7558", rough=0.7)
    k.material("blue", "#2c4a94", rough=0.8)
    k.material("boxgreen", "#93aca0", rough=0.6, pattern="planks", size=(0.14, 3.0), line=0.012, color2="#6f867b")
    k.material("setts", "#77756f", rough=0.88, pattern="paving", size=(0.12, 0.12), line=0.016, color2="#54524d", vary=0.18)


def shutters(k, x, z, w, h, open_=True):
    """Wooden shutters: a closed box in the upper part and open wings."""
    if k.lod:
        return
    with k.use("shutter"):
        slab(k, x, z + h * 0.62, w, 0.03, h * 0.38, bottom=True)
        if open_:
            for s in (-1, 1):
                slab(k, x + s * (w / 2 + w * 0.27), z, w * 0.5, 0.07, h * 0.62)


def upper_window(k, x, kind, z=6.8, h=3.0, w=1.3, wings=True):
    o = rect(x, z, w, h)
    frame(k, o, 0.12, 0.05, "carved", sill=0.12, edge=False)
    if k.lod == 0:
        hood(k, x, z + h + 0.42, 2.05, 0.32, 0.16, "gable" if kind == "gable" else "flat", "carved")
        with k.use("carved"):
            for s in (-1, 1):
                slab(k, x + s * 0.85, z + h - 0.15, 0.16, 0.2, 0.55)
    shutters(k, x, z, w, h, wings)
    return o


def crown(k, path, closed=False):
    """Main cornice with its gutter."""
    with k.use("carved"):
        k.sweep([(0, 0), (0.1, 0.05), (0.12, 0.22), (0.5, 0.3), (0.55, 0.52), (0.62, 0.62), (0, 0.66)] if k.lod == 0 else [(0, 0), (0.55, 0.3), (0.62, 0.62), (0, 0.66)], path, closed=closed, z=CORNICE)
    if k.lod < 2:
        with k.use("gutter"):
            k.sweep([(0.4, 0), (0.7, 0.02), (0.72, 0.2), (0.4, 0.24)], path, closed=closed, z=CORNICE + 0.6)


def front(k):
    a, b = OUT[0], OUT[1]
    with k.along(a, b) as L:
        o = -a[0]                                                     # local x of the frame's x = 0
        ax = [o + C + STEP * i for i in range(-5, 6)]
        kinds = ["gable", "flat", "flat", "gable", "flat", "flat", "flat", "gable", "flat", "flat", "gable"]
        ups = [upper_window(k, x, t, wings=i not in (7, 8)) for i, (x, t) in enumerate(zip(ax, kinds))]
        # ground floor lies back behind the porch
        D = 1.35
        with k.at(0, D):
            low = [rect(x, 1.6, 1.35, 2.5) for i, x in enumerate(ax) if i != 5] + [rect(x, 0.35, 1.0, 0.6) for i, x in enumerate(ax) if i != 5]
            with k.use("plaster"):
                wall(k, L, 5.5 - BASE, low + [rect(ax[5], 0.05, 3.1, 4.5, fill="door")], z=BASE, depth=0.25, glass="panes", door="greydoor")
            if k.lod == 0:                                            # raised panels of the two wings of the door
                with k.at(0, 0.25), k.use("greydoor"):
                    for s in (-1, 1):
                        for z, h in ((0.35, 0.85), (1.4, 0.95), (2.55, 1.6)):
                            slab(k, ax[5] + s * 0.76, z, 1.1, 0.07, h)
                    with k.use("gutter"):
                        slab(k, ax[5], 0.1, 0.1, 0.09, 4.4); slab(k, ax[5], 4.3, 3.1, 0.12, 0.2)
            for w in low[:10]:
                shutters(k, *[(w[0].bounds[0] + w[0].bounds[2]) / 2, 1.6, 1.35, 2.5])
                frame(k, w, 0.1, 0.04, "carved", edge=False)
            with k.use("limestone"):
                for a, b in ((0, ax[5] - 1.55), (ax[5] + 1.55, L)) if k.lod < 2 else ():      # on both sides of the door
                    slab(k, (a + b) / 2, BASE, b - a, 0.1, 0.8 - BASE)
        with k.use("plaster"):
            wall(k, L, CORNICE - 5.6, ups, z=5.6, depth=0.25, glass="panes")
        # porch: stone ends, pillars beside the door, eight Doric columns, long balcony
        with k.use("limestone"):
            for x0, x1 in ((0.0, 2.35), (L - 2.35, L)):
                m = (x0 + x1) / 2
                k.box(x1 - x0, D + 0.5, 4.6 - BASE, m, (D - 0.5) / 2, BASE)
            for i in (-1, 1):
                k.box(0.95, D + 0.5, 4.6 - BASE, ax[5] + i * 2.1, (D - 0.5) / 2, BASE)
            k.box(L + 0.3, D + 0.7, 0.02 - BASE, L / 2, (D - 0.7) / 2, BASE)       # level floor of the porch, on the right a ledge over the falling pavement
            for i in range(1, 5):
                for s in (-1, 1):
                    x = ax[5] + s * (STEP * (i + 0.5))
                    if 2.6 < x < L - 2.6:
                        k.column(4.6, 0.33, x, -0.1, 0, order="doric" if k.lod == 0 else "plain", n=12) if k.lod < 2 else k.box(0.6, 0.6, 4.6, x, -0.1)
            k.box(L + 0.3, D + 0.75, 0.95, L / 2, (D - 0.75) / 2, 4.6, bottom=True)
            k.sweep([(0, 0), (0.1, 0.05), (0.35, 0.15), (0.4, 0.35), (0, 0.4)], [(-0.15, D), (-0.15, -0.75), (L + 0.15, -0.75), (L + 0.15, D)], z=5.5) if k.lod < 2 else None
        with k.use("limestone"):
            k.flat([(-0.15, -0.75), (L + 0.15, -0.75), (L + 0.15, 0), (-0.15, 0)], 5.92)
        # railing: iron before the middle and the end windows, stone between
        for i in range(11):
            x0, x1 = (ax[i] - STEP / 2 if i else 0.0), (ax[i] + STEP / 2 if i < 10 else L)
            if i in (0, 4, 5, 6, 10):
                if k.lod < 2:
                    lattice(k, (x0 + 0.25, -0.6), (x1 - 0.25, -0.6), 5.95, 0.9)
                    with k.use("gutter"):
                        k.box(x1 - x0 - 0.5, 0.06, 0.06, (x0 + x1) / 2, -0.6, 6.85, bottom=True)
            else:
                with k.use("limestone"):
                    k.box(x1 - x0 - 0.02, 0.3, 0.85, (x0 + x1) / 2, -0.6, 5.92)
            if k.lod < 2:
                with k.use("limestone"):
                    k.box(0.42, 0.42, 1.02, x0 + (0.2 if i == 0 else 0), -0.6, 5.92)
        # middle part stands out a little: relief, gable
        m, G = ax[5], 6.2
        with k.use("carved"):
            if k.lod < 2:
                slab(k, m, 10.65, 9.6, 0.06, 1.05)
                slab(k, L / 2, 10.36, L, 0.05, 0.1)
            for s in (-1, 1):
                slab(k, m + s * (G - 0.35), 6.0, 0.5, 0.12, CORNICE - 6.0) if k.lod < 2 else None
        if k.lod == 0:
            with k.use("carved"):                                     # figures of the relief
                rng = np.random.default_rng(3)
                parts = []
                for x in np.arange(m - 4.45, m + 4.5, 0.36):          # crowded figures with arms, some of them lower (riders, animals)
                    top, lean = rng.uniform(11.2, 11.48), rng.uniform(-0.16, 0.16)
                    parts += [(x + lean, -0.06, top, 0.08, 0.07, 0.1), ("cap", x + lean, -0.06, top - 0.16, x, -0.06, 10.78, 0.13, 0.1), ("cap", x + lean, -0.06, top - 0.2, x + rng.uniform(-0.4, 0.4), -0.06, top - rng.uniform(0.1, 0.5), 0.05, 0.04)]
                    if rng.random() < 0.3:
                        parts.append((x + 0.2, -0.06, 10.98, 0.3, 0.08, 0.16))
                k.blobs(parts, 0.06, 0.04, tris=1300)
        with k.use("plaster"):
            k.face([[m - G, -0.12, CORNICE + 0.6], [m + G, -0.12, CORNICE + 0.6], [m, -0.12, 16.1]])
            k.face([[m + G, 1.2, CORNICE + 0.6], [m - G, 1.2, CORNICE + 0.6], [m, 1.2, 16.1]])
        with k.use("carved"):
            for s in (-1, 1):
                e = G + 0.55
                for q in ([[s * e, -0.68, CORNICE + 0.62], [0, -0.68, 16.5], [0, -0.68, 16.1], [s * (e - 0.75), -0.68, CORNICE + 0.62]], [[s * (e - 0.75), -0.68, CORNICE + 0.62], [0, -0.68, 16.1], [0, -0.1, 16.1], [s * (e - 0.75), -0.1, CORNICE + 0.62]]):
                    q = [[m + p[0], p[1], p[2]] for p in q]
                    k.face(q if s > 0 else q[::-1])
        with k.use("gutter"):
            for s in (-1, 1):
                q = [[m + s * (G + 0.55), -0.7, CORNICE + 0.62], [m + s * (G + 0.55), 1.3, CORNICE + 0.62], [m, 8.2, 16.5], [m, -0.7, 16.5]]
                k.face(q if s > 0 else q[::-1])
        if k.lod == 0:
            with k.use("greydoor"):                                   # year of the building in the gable
                for i, n in enumerate((2, 1, 1, 1, 1, 1, 1)):
                    k.box(0.09 * n + 0.12, 0.03, 0.42, m - 1.65 + i * 0.55, -0.14, 13.5)
            flags(k, m)


def flag(k, a, b, w, colors, drop=1.3):
    """Pole from a to b with a cloth that hangs from its outer part; three stripes."""
    with k.use("gutter"), k.nocollide():
        k.tube([a, b], 0.03, 5)
    a, b = np.array(a, float), np.array(b, float)
    p, q = a + (b - a) * 0.35, b
    with k.nocollide():
        for i, c in enumerate(colors):
            u, v = p + (q - p) * i / 3, p + (q - p) * (i + 1) / 3
            with k.use(c):
                f = [[*u], [*v], [v[0] + 0.05, v[1] + 0.12, v[2] - drop], [u[0] - 0.05, u[1] + 0.12, u[2] - drop]]
                k.face(f); k.face(f[::-1])


def flags(k, m):
    flag(k, (m - 1.0, -0.6, 6.9), (m - 1.5, -2.0, 8.9), 1.0, ("blue", "blue", "blue"), 1.5)
    flag(k, (m + 1.0, -0.6, 6.9), (m + 1.5, -2.0, 8.9), 1.0, ("greenpaint", "white", "red"), 1.5)


def west(k):
    """Long side to the street: corner parts with reliefs, middle part with door, balcony and attic."""
    pts = [(-22.1, 32.2), (-23.0, 5.3), (-22.3, -30.2)]
    total = sum(math.dist(p, q) for p, q in zip(pts[:-1], pts[1:]))
    done = 0.0
    ax = [3.4, 6.9, 12.2, 16.3, 20.4, 25.9, 30.6, 35.3, 40.6, 44.7, 48.8, 54.5, 58.6]
    ax = [x * total / 62.4 for x in ax]
    kind = ["flat", "flat", "gable", "flat", "gable", "flat", "flat", "flat", "gable", "flat", "gable", "flat", "flat"]
    for p, q in zip(pts[:-1], pts[1:]):
        with k.along(p, q) as L:
            sel = [(x - done, t, i) for i, (x, t) in enumerate(zip(ax, kind)) if done < x < done + L]
            ups = [upper_window(k, x, t, wings=False, h=2.7) for x, t, i in sel]
            low = [rect(x, 3.9, 1.25, 1.6) for x, t, i in sel if i != 6]
            door = [rect(x, 2.2, 2.4, 3.3, fill="door") for x, t, i in sel if i == 6]
            for w in low:
                frame(k, w, 0.1, 0.04, "carved", sill=0.1, edge=False)
            with k.use("plaster"):
                wall(k, L, CORNICE + 2.5, ups + low + door, z=-2.5, depth=0.22, glass="panes", door="greydoor")
            if k.lod < 2:
                with k.use("carved"):
                    slab(k, L / 2, 6.35, L, 0.12, 0.2); slab(k, L / 2, 5.7, L, 0.08, 0.12)
                with k.use("limestone"):
                    slab(k, L / 2, -2.5, L, 0.08, 5.1)
            for x0, x1, z in ((1.7, 8.6, 10.75), (52.8, 60.3, 10.75), (11.0, 21.6, 5.82), (39.4, 50.0, 5.82), (52.8, 60.3, 5.82)):
                x0, x1 = max(x0 - done, 0.1), min(x1 - done, L - 0.1)
                if x1 - x0 > 1 and k.lod < 2:
                    with k.use("carved"):
                        slab(k, (x0 + x1) / 2, z, x1 - x0, 0.07, 0.52 if z < 7 else 0.7)
            for x0 in (0.4, 9.6, 52.0, 61.6):
                if 0 < x0 - done < L and k.lod < 2:
                    with k.use("plaster"):
                        slab(k, x0 - done, 2.0, 0.9, 0.12, CORNICE - 2.0)
            for x, t, i in sel:
                if i == 6:                                            # door with four columns, balcony, flag; stone block over the cornice
                    with k.use("limestone"):
                        for d in (-4.1, -1.6, 1.6, 4.1):
                            k.box(0.7, 0.7, 4.5, x + d, -1.55, 1.2) if k.lod else k.column(4.35, 0.32, x + d, -1.55, 1.3, order="doric", n=12)
                        k.box(9.6, 2.0, 0.5, x, -1.0, 5.65, bottom=True)
                        k.box(12.6, 1.0, 1.35, x, 0.8, CORNICE + 0.5); k.box(8.6, 1.0, 0.6, x, 0.8, CORNICE + 1.8)
                    for a, b in (((x - 4.7, 0), (x - 4.7, -1.9)), ((x - 4.7, -1.9), (x + 4.7, -1.9)), ((x + 4.7, -1.9), (x + 4.7, 0))):
                        lattice(k, a, b, 6.15, 0.95)
                    if k.lod == 0:
                        flag(k, (x - 0.4, -1.9, 7.1), (x - 0.8, -3.3, 9.1), 1.0, ("greenpaint", "white", "red"), 1.5)
                        guard_box(k, x - 6.3, -1.6, beside_west(1.6 + 6.3)); guard_box(k, x + 6.3, -1.6, beside_west(1.6 - 6.3))
        done += L
    k.lamp(-24.4, 1.0, 5.0, 8)


def plain_side(k, pts, n, low_z, low_sill=3.9):
    """Side that no photograph shows: two rows of windows in the rhythm of the street side."""
    for (p, q), m in zip(zip(pts[:-1], pts[1:]), n):
        with k.along(p, q) as L:
            xs = [L * (i + 0.5) / m for i in range(m)]
            ups = [rect(x, 6.8, 1.25, 2.7) for x in xs]
            low = [rect(x, low_sill, 1.25, 5.5 - low_sill) for x in xs]
            foot = min(ground(*p), ground(*q), 0) + low_z
            with k.use("plaster"):
                wall(k, L, CORNICE - foot, ups + low, z=foot, depth=0.22, glass="panes")
            for o in ups + low:
                frame(k, o, 0.12, 0.05, "carved", sill=0.1, edge=False)
            if k.lod < 2:
                with k.use("carved"):
                    slab(k, L / 2, 6.1, L, 0.1, 0.2)


def court(k):
    pts = COURTYARD
    for p, q in zip(pts, pts[1:] + pts[:1]):
        with k.along(p, q) as L:                                      # looks into the court
            m = max(1, round(L / 3.9))
            with k.use("plaster"):
                wall(k, L, CORNICE - 0.0, [rect(L * (i + 0.5) / m, z, 1.2, h) for i in range(m) for z, h in ((1.4, 2.2), (6.8, 2.4))] if L > 3 else [], z=0, depth=0.18, glass="panes")
    with k.use("setts"):
        k.flat(pts, 0.05)
    crown(k, pts, closed=True) if k.lod < 2 else None


def roof(k):
    """Hipped roof of clay tiles around the court; the back wing is less deep and its ridge a little lower."""
    e = 0.66
    z = CORNICE + 0.66
    out = [(-22.6 - e, -30.2 - e), (20.3 + e, -30.3 - e), (24.6 + e, 31.0 + e), (-22.6 - e, 32.2 + e)]
    ridge = [(-13.2, -21.6, 19.5), (11.6, -21.6, 19.5), (15.0, 25.2, 18.2), (-13.6, 26.2, 18.2)]
    inn = [(-7.4 + 0.5, -12.9 + 0.5), (5.8 - 0.5, -12.9 + 0.5), (7.2 - 0.5, 20.6 - 0.5), (-5.9 + 0.5, 21.2 - 0.5)]
    with k.use("tiles"):
        for i in range(4):
            j = (i + 1) % 4
            for a, b, c, d in (((*out[i], z), (*out[j], z), ridge[j], ridge[i]), ((*inn[j], z), (*inn[i], z), ridge[i], ridge[j])):
                a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
                u = (b - a) / np.linalg.norm(b - a)
                n = np.cross(b - a, d - a); n /= np.linalg.norm(n)
                v = np.cross(n, u)
                k.mesh([a, b, c, d], [[0, 1, 2], [0, 2, 3]], uv=[[(p - a) @ u, (p - a) @ v] for p in (a, b, c, d)])
        if k.lod < 2:
            for i in range(4):
                k.beam(ridge[i], ridge[(i + 1) % 4], 0.35, 0.22)
                k.beam((*out[i], z), ridge[i], 0.3, 0.2)
    with k.use("carved"):                                            # close the eaves from below
        for i in range(4):
            j = (i + 1) % 4
            quad(k, [*out[j], z - 0.02], [*out[i], z - 0.02], [*(np.array(OUT)[[0, 1, 3, 4]][i]), z - 0.02], [*(np.array(OUT)[[0, 1, 3, 4]][j]), z - 0.02])
    if k.lod < 2:
        with k.use("brickstack"):
            for x, y in ((-12.5, 21.0), (-13.0, 13.5), (-13.0, 1.5), (-12.5, -14.0), (-12.5, -17.5), (-8.0, -20.0), (13.0, -12.0), (14.0, 8.0)):
                k.box(1.1, 1.9, 2.6, x, y, 18.0)
        for x, y, yaw in ((-11.2, -27.4, 0), (9.4, -27.4, 0), (-20.0, -10.0, -90), (-20.0, 14.0, -90)):
            with k.at(x, y, 14.4, yaw), k.use("gutter"):
                k.box(0.9, 1.6, 1.15, 0, 0.4)
                k.face([[-0.6, -0.5, 1.15], [0.6, -0.5, 1.15], [0, -0.5, 1.6]]); k.face([[0.6, -0.5, 1.15], [0.6, 1.6, 1.15], [0, 1.6, 1.6], [0, -0.5, 1.6]]); k.face([[-0.6, 1.6, 1.15], [-0.6, -0.5, 1.15], [0, -0.5, 1.6], [0, 1.6, 1.6]])
                with k.use("panes"):
                    k.mesh([[-0.3, -0.42, 0.2], [0.3, -0.42, 0.2], [0.3, -0.42, 0.95], [-0.3, -0.42, 0.95]], [[0, 1, 2], [0, 2, 3]], aux=0.3)


def guard_box(k, x, y, z=0.0, yaw=0):
    """Guard's house: grey-green wood with chevrons in the national colours and a pointed zinc roof."""
    with k.at(x, y, z, yaw):
        with k.use("boxgreen"):
            k.box(1.2, 1.2, 0.12, 0, 0, 0)
            for p, q in (((0.55, -0.55), (0.55, 0.55)), ((0.55, 0.55), (-0.55, 0.55)), ((-0.55, 0.55), (-0.55, -0.55))):
                with k.along(p, q) as L:
                    k.wall(L, 2.35, z=0.1)
                with k.along(q, p) as L, k.at(0, -0.06), k.use("door"):   # inside
                    k.wall(L, 2.35, z=0.1)
            k.box(1.25, 1.25, 0.2, 0, 0, 2.4, bottom=True)
            for s in (-1, 1):
                k.box(0.16, 0.08, 2.35, s * 0.5, -0.55, 0.1)
        with k.use("gutter"):
            k.pyramid([(-0.75, -0.75), (0.75, -0.75), (0.75, 0.75), (-0.75, 0.75)], 1.0, 2.6)
            k.lathe([(0.05, 3.5), (0.03, 3.95), (0, 4.0)], 5)
        for p, q in (((0.56, -0.55), (0.56, 0.55)), ((-0.56, 0.55), (-0.56, -0.55))):
            with k.along(p, q) as L:
                for i, c in enumerate(("greenpaint", "white", "red")):
                    with k.use(c):
                        z0 = 0.85 + i * 0.17
                        for a, b, d0, d1 in ((0, L / 2, 0.42, 0), (L / 2, L, 0, 0.42)):
                            k.mesh([[a, -0.01, z0 + d0], [b, -0.01, z0 + d1], [b, -0.01, z0 + d1 + 0.17], [a, -0.01, z0 + d0 + 0.17]], [[0, 1, 2], [0, 2, 3]])


def square(k):
    """Guards' houses, white bollards with chains and lamps before the front."""
    if k.lod == 2:
        return
    for s in (-1, 1):
        guard_box(k, C + s * 4.3, -32.6)
    if k.lod == 0:
        xs = [C + (i + 0.5) * 2.9 for i in range(-7, 7)]
        for i, x in enumerate(xs):
            with k.use("carved"):
                k.lathe([(0.2, -0.1), (0.2, 0.45), (0.12, 0.6), (0, 0.66)], 8, x, -36.0, laid(x, -36.0))
            if i and i != 7:
                with k.use("iron"), k.nocollide():
                    k.cable((xs[i - 1], -36.0, laid(xs[i - 1], -36.0) + 0.45), (x, -36.0, laid(x, -36.0) + 0.45), 0.16, 0.02, 6, 4)
    with k.use("setts"):
        k.box(3.4, 1.0, 0.15, C, -31.2, 0.0)


def lights(k):
    for x in (-18, -10, 8, 16):
        spot(k, x, -39.0, 0.5, 90, (x, -30))
    for y in (-22, -8, 8, 24):
        spot(k, -31.0, y, 2.6, 80, (-22, y))
    k.lamp(C - 2.0, -31.6, 4.0, 7); k.lamp(C + 2.0, -31.6, 4.0, 7)


def build(k):
    materials(k)
    front(k); west(k)
    plain_side(k, [(20.3, -30.3), (24.0, 23.8), (24.8, 30.1)], (13, 1), -2.0)
    plain_side(k, [(24.8, 30.1), (-22.1, 32.2)], (11,), -1.6, 4.5)           # the lane behind the palace lies 3.9 m above the front
    crown(k, [(-22.3, -30.2), (20.3, -30.3), (24.0, 23.8), (24.8, 30.1), (-22.1, 32.2), (-23.0, 5.3)], closed=True)
    court(k); roof(k); square(k); lights(k)


CUT = [COURTYARD]
STREET = [(-25.6, -80), (-60, -80), (-60, 60), (-25.6, 60)]              # Szent Gyorgy ter west of the palace, and the lane behind it: they keep the terrain
EAST = [(22.0, -60), (60, -60), (60, 40), (24.8, 30)]                    # the garden below the east side and the steps down to it keep the terrain too
LANE = [(-60, 32.4), (60, 30.5), (60, 60), (-60, 60)]
PADS = [*graded(site, GROUND, [(-25.4, -31.0), (-21.8, -31.0), (-21.8, 32.0), (-25.4, 32.0)], lambda x, y: beside_west(y), 1.0, keep=[OUT, STREET, LANE]),
        *graded(site, GROUND, FORECOURT, before_front, 0.1, keep=[OUT, EAST])]
BOX = (-60, -70, 60, 60)
REPLACES = ["r165910"]


if __name__ == "__main__":
    if not all(Polygon(p).is_valid for p in CUT) or not all(Polygon(p).is_valid for p, _ in PADS):
        raise ValueError("a ground polygon crosses itself")
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], eval(sys.argv[3]), size=eval(sys.argv[4]) if len(sys.argv) > 4 else (480, 320), lod=int(sys.argv[5]) if len(sys.argv) > 5 else 0, night=len(sys.argv) > 6)
        raise SystemExit
    publish("sandor_palace", build, E, N, FRONT, ground=GROUND, replaces=REPLACES, cut=CUT, pads=PADS,
            info={"name": "Sándor Palace", "hu": "Sándor-palota", "year": "1803-1806, rebuilt 1989-2003", "architect": "Johann Aman, Mihály Pollack", "text": "Office of the president of the republic on Castle Hill."})
