"""Masts of trams, trolleybuses, railways and power lines, 8 kinds (descriptions and sizes: prop_kinds.py).      python props/masts.py [kind ...]

Without arms and wires: those come from world/wires.js.  -y looks towards the track.
"""
import math

import numpy as np

from grain import along_posts
from lamps import CONCRETE, IRON, far_mast, frustum4, main, stick

ZINC = dict(color="#969c9d", rough=0.5, metal=0.35, vary=0.07)
GREY_GREEN = dict(color="#5f6f66", rough=0.6, vary=0.12)          # paint of the lattice masts, faded
PORCELAIN = dict(color="#6a3b2a", rough=0.2, vary=0.05)


def clamp(k, z, r, mat, eyes=(90, 270)):
    """Band round a mast to which wires are fixed, with eyes for them."""
    with k.use(mat):
        k.lathe([(r, z - 0.045), (r + 0.016, z - 0.04), (r + 0.016, z + 0.04), (r, z + 0.045)], 10)
        if not k.lod:
            for a in eyes:
                with k.at(0, 0, z, yaw=a):
                    k.box(0.016, 0.075, 0.05, 0, -r - 0.045, -0.025, bottom=True)


def strip(k, a, b, w, out):
    """Flat bar between two points, seen from both sides; out: the way its broad side looks."""
    a, b, out = (np.asarray(q, float) for q in (a, b, out))
    s = np.cross(b - a, out)
    s = s / np.linalg.norm(s) * w / 2
    k.face([a - s, a + s, b + s, b - s]); k.face([a + s, a - s, b - s, b + s])


def lattice(k, sizes, leg, bracing, battens=False, panels=None):
    """Column of four corner bars.  sizes: [(z, width x, width y), ...] from bottom to top, one bay for each pair; leg: width of a corner bar; bracing: width of the bars between
    them, crossed, or level plates when battens is True."""
    for (z0, wx0, wy0), (z1, wx1, wy1) in zip(sizes, sizes[1:]):
        c0, c1 = [[(sx * wx / 2, sy * wy / 2, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, wx, wy in ((z0, wx0, wy0), (z1, wx1, wy1))]
        for i in range(4):
            j = (i + 1) % 4
            a = math.radians(-90 + 90 * i)
            out = (math.cos(a), math.sin(a), 0)
            if battens:
                p, q = np.array(c1[i]), np.array(c1[j])
                strip(k, p - [0, 0, bracing / 2], q - [0, 0, bracing / 2], bracing, out)
            else:
                strip(k, c0[i], c1[j], bracing, out)
                strip(k, c0[j], c1[i], bracing, out)
    first, last = sizes[0], sizes[-1]
    straight = all(abs(np.interp(z, (first[0], last[0]), (first[1], last[1])) - wx) < 0.02 for z, wx, _ in sizes)
    for (z0, wx0, wy0), (z1, wx1, wy1) in ([(first, last)] if straight else zip(sizes, sizes[1:])):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            k.beam((sx * wx0 / 2, sy * wy0 / 2, z0), (sx * wx1 / 2, sy * wy1 / 2, z1), leg, leg, up=(0, 1, 0), caps=False)


def insulator(k, x, y, z, s=1.0, down=False):
    """Pin insulator of brown porcelain on a level bar (down: string below it)."""
    with k.use("porcelain"), k.at(x, y, z, scale=(s, s, -s if down else s)):
        k.lathe([(0.012, 0), (0.012, 0.06), (0.045, 0.065), (0.04, 0.10), (0.028, 0.11), (0.036, 0.13), (0.026, 0.17), (0, 0.18)] if not k.lod else [(0.035, 0.03), (0.035, 0.13), (0, 0.18)], 8)


def mast_tram(k):
    k.material("steel", "#4b5a54", rough=0.5, metal=0.1, vary=0.08)
    k.material("fitting", "#7b8080", rough=0.55, metal=0.4)
    h = 7.5
    if k.lod == 2:
        return far_mast(k, 0.24, 0.16, h, "steel")
    with k.use("steel"):
        k.lathe([(0.19, 0), (0.19, 0.02), (0.122, 0.025), (0.122, 0.30), (0.112, 0.33), (0.110, 2.55), (0.096, 2.62), (0.092, 5.05), (0.078, 5.12), (0.075, h - 0.02), (0.05, h + 0.02), (0, h + 0.03)] if not k.lod else
                [(0.12, 0), (0.11, 2.55), (0.094, 2.62), (0.092, 5.05), (0.077, 5.12), (0.075, h), (0, h + 0.03)], 14)
        if not k.lod:
            k.box(0.13, 0.02, 0.45, 0, 0.115, 0.6, bottom=True)
    clamp(k, 6.75, 0.076, "fitting")
    clamp(k, 5.9, 0.077, "fitting", (0,))


def mast_tram_arm(k):
    """The riveted masts of the old tram lines: four angles joined by plates, on a cast iron foot, with a ball on top."""
    k.material("steel", "#3f4f48", rough=0.5, vary=0.10)
    k.material("iron", **IRON)
    k.material("fitting", "#7b8080", rough=0.55, metal=0.4)
    h, z0, z1 = 7.5, 1.0, 7.18
    if k.lod == 2:
        with k.use("iron"):
            frustum4(k, 0.40, 0.32, 0, z0, 4)
        with k.use("steel"):
            frustum4(k, 0.18, 0.13, z0, z1 + 0.15, 4)                  # narrower than the real one, of which half is air
        return
    w = lambda z: 0.27 - 0.12 * (z - z0) / (z1 - z0)
    levels = np.linspace(z0, z1, 12 if not k.lod else 7)
    with k.use("steel"):
        lattice(k, [(z, w(z), w(z)) for z in levels], 0.045 if not k.lod else 0.055, 0.13 if not k.lod else 0.15, battens=True)
        if k.lod == 0:                                             # rivets: two on each end of the plates that look to the street and to the track
            for z in levels[1:]:
                for turn in (0, 180):
                    with k.at(0, 0, 0, yaw=turn):
                        for sx in (-1, 1):
                            x, y = sx * w(z) / 2, -w(z) / 2 - 0.023
                            for q in (z - 0.035, z - 0.095):
                                k.face([(x - 0.012, y, q), (x, y - 0.006, q - 0.012), (x + 0.012, y, q), (x, y - 0.006, q + 0.012)])
    with k.use("iron"):
        if k.lod:
            frustum4(k, 0.46, 0.38, 0, 0.14); frustum4(k, 0.38, 0.32, 0.14, z0 + 0.06, top=True)
        else:
            frustum4(k, 0.52, 0.50, 0, 0.10); frustum4(k, 0.50, 0.40, 0.10, 0.17); frustum4(k, 0.40, 0.335, 0.17, z0 - 0.08); frustum4(k, 0.335, 0.41, z0 - 0.08, z0 - 0.03); frustum4(k, 0.41, 0.39, z0 - 0.03, z0 + 0.03)
            frustum4(k, 0.39, 0.29, z0 + 0.03, z0 + 0.08, top=True)
        k.lathe([(0.11, z1), (0.115, z1 + 0.03), (0.07, z1 + 0.06), (0.03, z1 + 0.10), (0.035, z1 + 0.12), (0.078, z1 + 0.17), (0.092, z1 + 0.225), (0.078, z1 + 0.28), (0.03, z1 + 0.32), (0.012, z1 + 0.36), (0, z1 + 0.42)] if not k.lod else
                [(0.115, z1), (0.03, z1 + 0.1), (0.09, z1 + 0.22), (0, z1 + 0.34)], 10, crease=50)
    with k.use("fitting"):
        if not k.lod:
            for z in (6.75, 5.9):
                frustum4(k, w(z) + 0.075, w(z) + 0.075, z - 0.035, z + 0.035)
                k.box(0.02, 0.08, 0.05, 0, -w(z) / 2 - 0.07, z - 0.025, bottom=True)


def mast_trolley(k):
    k.material("steel", **ZINC)
    k.material("fitting", "#7b8080", rough=0.55, metal=0.4)
    h = 8.5
    if k.lod == 2:
        return far_mast(k, 0.25, 0.16, h, "steel")
    with k.use("steel"):
        k.lathe([(0.21, 0), (0.21, 0.025), (0.128, 0.03), (0.118, 1.2), (0.077, h - 0.01), (0, h)] if not k.lod else [(0.128, 0), (0.077, h), (0, h + 0.01)], 14)
        if not k.lod:
            k.box(0.14, 0.02, 0.45, 0, 0.12, 0.6, bottom=True)
            for _ in k.ring(4, 0.17, 45):
                k.lathe([(0.02, 0.025), (0.02, 0.07), (0, 0.075)], 5)
    clamp(k, 7.4, 0.084, "fitting")
    clamp(k, 6.6, 0.088, "fitting", (0,))


def mast_rail(k):
    k.material("steel", **GREY_GREEN)
    k.material("concrete", **CONCRETE)
    k.material("fitting", "#6e7372", rough=0.6, metal=0.3)
    k.material("porcelain", **PORCELAIN)
    h, foot = 8.5, 0.40
    with k.use("concrete"):
        k.box(0.80, 0.80, foot + 0.3, 0, 0, -0.3)                  # reaches into the ballast
    if k.lod == 2:
        with k.use("steel"):
            frustum4(k, 0.28, 0.17, foot, h, 3, 90)
        return
    n = 11 if not k.lod else 5
    wx, wy = (lambda z: 0.36 - 0.14 * (z - foot) / (h - foot)), (lambda z: 0.50 - 0.28 * (z - foot) / (h - foot))
    with k.use("steel"):
        lattice(k, [(z, wx(z), wy(z)) for z in np.linspace(foot, h, n)], 0.05, 0.032 if not k.lod else 0.05)
        if not k.lod:
            k.box(0.52, 0.64, 0.025, 0, 0, foot)
            k.box(0.26, 0.26, 0.02, 0, 0, h, bottom=True)
    if not k.lod:
        for z in (5.35, 7.0):                                      # where the cantilever is hinged
            with k.use("fitting"):
                k.box(wx(z) + 0.10, 0.05, 0.10, 0, -wy(z) / 2 - 0.045, z - 0.05, bottom=True)
                k.box(0.05, 0.12, 0.08, 0, -wy(z) / 2 - 0.11, z - 0.04, bottom=True)


# ---- power lines ----
def hollow_pole(k, h, w0, w1, d0, d1, holes):
    """Concrete pole with two flanges and a web with openings, as nearly all poles in the suburbs.  Width along x (flanges), depth along y; the openings are seen from +-y."""
    w, d = (lambda z: w0 + (w1 - w0) * z / h), (lambda z: d0 + (d1 - d0) * z / h)
    if k.lod:
        lo, hi = [[(sx * w(z) / 2, sy * d(z) / 2, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (0, h)]
        for i in range(4):
            j = (i + 1) % 4
            k.face([lo[i], lo[j], hi[j], hi[i]])
        return
    fl = 0.30                                                      # share of the width that one flange takes
    for s in (-1, 1):                                              # flanges
        def ring(z):
            a, b = s * w(z) / 2, s * w(z) / 2 * (1 - 2 * fl)
            x0, x1 = min(a, b), max(a, b)
            return [(x0, -d(z) / 2, z), (x1, -d(z) / 2, z), (x1, d(z) / 2, z), (x0, d(z) / 2, z)]
        lo, hi = ring(0), ring(h)
        for i in range(4):
            j = (i + 1) % 4
            k.face([lo[i], lo[j], hi[j], hi[i]])
        k.face(hi)
    z = 0.0                                                        # web: solid below, bridges between the openings
    for a, b in [*holes, (h, h)]:
        for sy in (-1, 1):
            i0, i1 = w(z) / 2 * (1 - 2 * fl), w(a) / 2 * (1 - 2 * fl)
            q = [(-i0, sy * d(z) * 0.18, z), (i0, sy * d(z) * 0.18, z), (i1, sy * d(a) * 0.18, a), (-i1, sy * d(a) * 0.18, a)]
            k.face(q if sy < 0 else q[::-1])
        if a < h:                                                  # upper side of the bridge and lower side of the next one
            i, e = w(a) / 2 * (1 - 2 * fl), d(a) * 0.18
            k.face([(-i, -e, a), (i, -e, a), (i, e, a), (-i, e, a)])
            i, e = w(b) / 2 * (1 - 2 * fl), d(b) * 0.18
            k.face([(-i, e, b), (i, e, b), (i, -e, b), (-i, -e, b)])
        z = b


def power_concrete(k):
    k.material("concrete", **CONCRETE)
    k.material("steel", "#6c706e", rough=0.7, metal=0.2, vary=0.12)
    k.material("porcelain", **PORCELAIN)
    h = 9.0
    if k.lod == 2:
        far_mast(k, 0.30, 0.17, h, "concrete")
    else:
        with k.use("concrete"):
            hollow_pole(k, h, 0.36, 0.17, 0.24, 0.15, [(1.3 + 1.12 * i, 1.3 + 1.12 * i + 0.86) for i in range(6)])
    arms = ((h - 0.35, 0.80), (h - 1.0, 0.55))
    if k.lod == 2:
        with k.use("steel"):
            stick(k, (-0.8, -0.1, h - 0.35), (0.8, -0.1, h - 0.35), 0.10)
        return
    for z, a in arms:
        with k.nocollide():
            with k.use("steel"):
                k.beam((-a, -0.10, z), (a, -0.10, z), 0.06, 0.07, caps=k.lod == 0)
                if not k.lod:
                    for s in (-1, 1):
                        k.beam((s * a * 0.6, -0.10, z - 0.02), (s * 0.08, -0.10, z - 0.38), 0.03, 0.03, caps=False)
            for x in (-a + 0.06, -a * 0.45, a * 0.45, a - 0.06):
                insulator(k, x, -0.10, z + 0.035)


def power_wood(k):
    """Pole of tarred pine, bound to a short concrete stake, because the wood would rot in the ground."""
    k.material("wood", "#5a4a3c", rough=0.95, vary=0.18, pattern="planks", size=(2.5, 0.03), color2="#3a2f27", line=0.004)
    along_posts(k, "wood")
    k.material("concrete", **CONCRETE)
    k.material("steel", "#6c706e", rough=0.7, metal=0.2, vary=0.12)
    k.material("porcelain", **PORCELAIN)
    h = 8.0
    if k.lod == 2:
        far_mast(k, 0.24, 0.17, h, "wood")
        with k.use("steel"):
            stick(k, (-0.55, -0.1, h - 0.4), (0.55, -0.1, h - 0.4), 0.09)
        return
    with k.use("wood"):
        k.lathe([(0.118, 0.25), (0.105, 2.0), (0.08, h - 0.05), (0, h + 0.02)], 9)
        if not k.lod:
            k.lathe([(0, 0.25), (0.118, 0.25)][::-1], 9)
    with k.use("concrete"):
        k.box(0.17, 0.15, 1.75, 0, 0.185, 0)
    with k.use("steel"):
        if not k.lod:
            for z in (0.75, 1.45):
                k.lathe([(0.124, z - 0.02), (0.128, z - 0.02), (0.128, z + 0.02), (0.124, z + 0.02)], 9)
                for s in (-1, 1):
                    k.box(0.012, 0.22, 0.04, s * 0.105, 0.16, z - 0.02, bottom=True)
        with k.nocollide():
            for z, a in ((h - 0.35, 0.60), (h - 0.85, 0.60)):
                k.beam((-a, -0.12, z), (a, -0.12, z), 0.05, 0.06, caps=k.lod == 0)
                for x in (-a + 0.06, a - 0.06):
                    insulator(k, x, -0.12, z + 0.03)


def power_steel(k):
    k.material("steel", **ZINC)
    k.material("porcelain", **PORCELAIN)
    h = 12.0
    if k.lod == 2:
        far_mast(k, 0.36, 0.18, h, "steel")
    else:
        with k.use("steel"):
            k.lathe([(0.28, 0), (0.28, 0.03), (0.185, 0.035), (0.085, h), (0, h + 0.02)] if not k.lod else [(0.185, 0), (0.085, h), (0, h + 0.02)], 12)
    for z, s in ((h - 0.7, 1), (h - 1.7, -1), (h - 2.7, 1)):
        with k.nocollide():
            if k.lod == 2:
                with k.use("steel"):
                    stick(k, (0, 0, z - 0.1), (s * 1.25, 0, z), 0.10)
                continue
            with k.use("steel"):
                k.beam((0, 0, z), (s * 1.25, 0, z + 0.12), 0.075, 0.09, caps=k.lod == 0)
                if not k.lod:
                    k.lathe([(0.105, z - 0.10), (0.125, z - 0.09), (0.125, z + 0.09), (0.105, z + 0.10)], 10)
            with k.use("porcelain"):                               # string of caps that carries the wire
                n = 5
                k.lathe([(0, 0.03), *(q for i in range(n) for q in ((0.075, 0.14 * i), (0.02, 0.14 * i + 0.09)))] if not k.lod else [(0.05, 0), (0.05, 0.65)], 8, s * 1.2, 0, z - 0.62)


def power_tower(k):
    """Lattice tower for 132 kV: legs apart at the foot, waist at 16 m, three pairs of arms, the middle one widest, a peak for the earth wire."""
    k.material("steel", "#7d8482", rough=0.6, metal=0.3, vary=0.12)
    k.material("concrete", **CONCRETE)
    k.material("porcelain", "#54605e", rough=0.15, vary=0.05)
    arms = ((17.6, 3.7), (21.6, 4.9), (25.6, 3.4))                 # height of the lower side, reach from the middle
    width = lambda z: float(np.interp(z, (0, 16.0, 26.8, 30.0), (5.2, 1.7, 1.1, 0.12)))
    if k.lod == 2:
        k.material("veil", "#7d8482", rough=0.6, metal=0.3, pattern="lattice", size=(0.8, 0.8), line=0.16)
        with k.use("veil"):
            for a, b in ((0, 16.0), (16.0, 30.0)):
                w0, w1 = width(a), width(b)
                lo, hi = [[(sx * w / 2, sy * w / 2, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((w0, a), (w1, b))]
                for i in range(4):
                    j = (i + 1) % 4
                    k.face([lo[i], lo[j], hi[j], hi[i]]); k.face([lo[j], lo[i], hi[i], hi[j]])
        with k.use("steel"):
            for z, r in arms:
                k.face([(-r, 0, z), (r, 0, z), (0, 0, z + 1.1)]); k.face([(r, 0, z), (-r, 0, z), (0, 0, z + 1.1)])
        return
    k.material("veil", "#7d8482", rough=0.6, metal=0.3, pattern="lattice", size=(0.8, 0.8), line=0.16)
    with k.use("concrete"):
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box(0.75, 0.75, 0.75, sx * 2.6, sy * 2.6, -0.4)
    levels = [0.3, 4.4, 8.0, 11.0, 13.6, 16.0, 17.6, 19.1, 20.4, 21.6, 23.1, 24.4, 25.6, 26.8, 30.0] if not k.lod else [0.3, 6.0, 11.0, 16.0, 21.6, 26.8, 30.0]
    with k.use("steel"):
        lattice(k, [(z, width(z), width(z)) for z in levels], 0.11, 0.065 if not k.lod else 0.09)
        if not k.lod:
            for z in (4.4, 8.0, 11.0, 13.6, 16.0):
                w = width(z) / 2
                for i in range(4):
                    with k.at(0, 0, 0, yaw=90 * i):
                        strip(k, (-w, -w, z), (w, -w, z), 0.07, (0, -1, 0))
    with k.nocollide():
        for z, r in arms:
            w = width(z) / 2
            for s in (-1, 1):
                tip = (s * r, 0, z + 0.05)
                with k.use("steel"):
                    for sy in (-1, 1):
                        if k.lod:
                            strip(k, (s * w, sy * w, z), tip, 0.10, (0, 0, 1)); strip(k, (s * w, sy * w, z + 1.15), tip, 0.10, (0, 1, 0))
                            continue
                        k.beam((s * w, sy * w, z), tip, 0.08, 0.08, caps=False)
                        k.beam((s * w, sy * w * 0.95, z + 1.2), tip, 0.07, 0.07, caps=False)
                        for t0, t1 in ((0.0, 0.28), (0.28, 0.56), (0.56, 0.80)):                                                             # zigzag between the lower and the upper bar
                            lo = lambda t: np.array([s * (w + (r - w) * t), sy * w * (1 - t), z + 0.05 * t])
                            hi = lambda t: np.array([s * (w + (r - w) * t), sy * w * 0.95 * (1 - t), z + 1.2 - 1.15 * t])
                            strip(k, hi(t0), lo(t1), 0.05, (0, 1, 0)); strip(k, lo(t1), hi(t1), 0.05, (0, 1, 0))
                    if not k.lod:
                        for t in (0.0, 0.28, 0.56):
                            strip(k, (s * (w + (r - w) * t), -w * (1 - t), z + 0.05 * t), (s * (w + (r - w) * (t + 0.28)), w * (1 - t - 0.28), z + 0.05 * t), 0.05, (0, 0, 1))
                with k.use("porcelain"):
                    n = 9
                    k.lathe([(0, 0.04), *(q for i in range(n) for q in ((0.13, 0.17 * i), (0.03, 0.17 * i + 0.12)))] if not k.lod else [(0.09, 0), (0.09, 1.5)], 8, s * r, 0, z - 1.55)


KINDS = [mast_tram, mast_tram_arm, mast_trolley, mast_rail, power_concrete, power_wood, power_steel, power_tower]
SQUARE = lambda w, z: [[[-w, -w, z], [w, -w, z], "ledge"], [[w, -w, z], [w, w, z], "ledge"], [[w, w, z], [-w, w, z], "ledge"], [[-w, w, z], [-w, -w, z], "ledge"]]
INFO = {"mast_rail": {"edges": SQUARE(0.40, 0.40)}}

if __name__ == "__main__":
    main(KINDS, INFO, refine=False)
