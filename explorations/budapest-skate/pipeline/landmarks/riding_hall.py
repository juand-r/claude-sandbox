"""Royal Riding Hall, Main Guard, Stoeckl stairs and the yard between them (Alajos Hauszmann, 1901-1904; rebuilt 2019-2021).

Frame: origin and direction of the riding hall (front to the yard), z = 0 at 135.2 m above the sea, the yard in front of the hall (terrain of 26 December 2026; Lovarda utca lies at 135.2 to 135.3 m).

From the map: footprints of the hall (61.8 x 20.4 m) and of the Main Guard, lines of the stairs and of the walls.
Measured in photographs (scale from the 20.4 m of the hall): cornice 13.3 m, crown of the round gable 17.2 m, flat top of the roof 22.3 m, crest 23.2 m, small domes 19.3 m;
Main Guard: plinth 1.9 m, cornice 11.6 m, railing 13.9 m, figures 15.6 m above the upper court.
Height of the yard: photograph 07 looks from the upper court (151.0 m) over the hall; its cornice lies 2 to 4 m below the eye, which gives about 136.6 m for
the yard; the terrain, used here, gives 4 m.  The stairs climb 10 m (photographs 11 and 12, scale from a door of 2.4 m); the yard rises by 5.8 m from the hall to their foot.
Guessed: back sides, the number of steps (48 on the four flights and 6 below the niche).
"""
import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import numpy as np
import shapely
from shapely.geometry import Polygon

from kit import arched, rect, round_
from kit.kit import _earcut, preview
from kit.site import Site
from shared_palace import column, common_materials, dense, frame, hood, lantern_post, lattice, offset_line, publish, quad, rail, slab, slope_rail, spot, stone_wall, urn, wall

E, N, FRONT = -169.25, -213.38, 129.6
site = Site(E, N, FRONT)
GROUND = 135.2
SHIFT = site.altitude() - GROUND
COURT = 151.0 - GROUND                                               # the courts of the palace lie at 151.0 m (buda_castle.py)
FOOT = COURT - 10.0                                              # foot of the stairs


def ground(x, y):
    return float(site.ground(x, y)) + SHIFT


def yard(x, y):
    """Height of the paved yard: level at the hall, rising towards the stairs and the library."""
    return FOOT * float(np.clip(((x - 8) * 0.5 - 35 - y) / 43.0, 0, 1))


def materials(k):
    common_materials(k)
    k.material("cream", "#ddd6c4", rough=0.8, pattern="ashlar", size=(1.15, 0.42), line=0.012, color2="#b3aa96", vary=0.09)
    k.material("rustic", "#d8d0bd", rough=0.88, pattern="rustic", size=(1.0, 0.45), line=0.03, color2="#a89f8c", vary=0.12)
    k.material("orn", "#e0dacb", rough=0.8, vary=0.1)
    k.material("ornbars", "#e0dacb", rough=0.8, pattern="lattice", size=(0.36, 50.0), line=0.2)
    k.material("scales", "#4d5d63", rough=0.5, pattern="scales", size=(0.34, 0.34), line=0.03, color2="#36444a", vary=0.14)
    k.material("zinc", "#68757a", rough=0.5, pattern="seams", size=(0.6, 1.0), line=0.03, color2="#4d585c", vary=0.1)
    k.material("lead", "#3f4a4e", rough=0.5, metal=0.3)
    k.material("crest", "#2e3638", rough=0.5, metal=0.4, pattern="lattice", size=(0.42, 0.9), line=0.12)
    k.material("greenglass", "#2c3a33", rough=0.1, kind="window", pattern="panes", size=(0.5, 0.62), color2="#46604a", line=0.05, lit=0.5)
    k.material("greenframe", "#33503c", rough=0.5)
    k.material("oak", "#a5672d", rough=0.5, pattern="planks", size=(0.62, 0.9), line=0.03, color2="#63391a", vary=0.08)
    k.material("canopy", "#6d8178", rough=0.2, kind="glass", pattern="seams", size=(0.55, 1.0), color2="#23292a", line=0.05)
    k.material("sett", "#a08c79", rough=0.85, pattern="paving", size=(0.22, 0.14), line=0.014, color2="#6e6155", vary=0.2)
    k.material("wallrough", "#a89d8a", rough=0.95, pattern="ashlar", size=(1.05, 0.46), line=0.022, color2="#7c7262", vary=0.26)
    k.material("wallsmooth", "#b9ae9a", rough=0.88, vary=0.16)
    k.material("steps", "#a9a497", rough=0.88, vary=0.1)
    k.material("flatroof", "#8d8b84", rough=0.9, vary=0.1)
    k.material("green", "#6fa08d", rough=0.6, metal=0.2, vary=0.18)


# ---- the hall ----
X, YF, YB = 10.2, -26.9, 21.5                                        # main body
PX0, PX1, PY = -6.85, 6.45, -30.9                                    # front part
CORNICE = 13.3


def moulding(k, path, z, out=0.75, h=0.85, closed=False):
    with k.use("orn"):
        k.sweep([(0, 0), (0.12, 0.06), (0.16, 0.26), (out * 0.8, 0.4), (out * 0.85, 0.66), (out, h), (0, h + 0.05)] if k.lod == 0 else [(0, 0), (out * 0.8, 0.4), (out, h), (0, h + 0.05)], path, closed=closed, z=z)


def bosses(k, x, z0, z1, w):
    """Corner of rough stones that stand out in turn."""
    if k.lod:
        return
    n = int((z1 - z0) / 0.52)
    with k.use("rustic"):
        for i in range(n):
            slab(k, x, z0 + i * 0.52 + 0.03, w - (0.25 if i % 2 else 0), 0.11, 0.46, top=False, bottom=False)


def base_wall(k, w, h, op, foot=-1.5):
    """Wall with a rough lower part: smooth foot, rough stones up to 5.2 m, a thin course, smooth above."""
    lo, hi = [o for o in op if o[0].bounds[1] < 5.0], [o for o in op if o[0].bounds[1] >= 5.0]
    with k.use("rustic"):
        wall(k, w, 5.2 - foot, lo, z=foot, depth=0.35, glass="greenglass", door="oak")
    with k.use("cream"):
        wall(k, w, h - 5.2, hi, z=5.2, depth=0.3, glass="greenglass")
    if k.lod < 2:
        with k.use("orn"):
            slab(k, w / 2, 5.1, w, 0.1, 0.24); slab(k, w / 2, 7.4, w, 0.12, 0.22); slab(k, w / 2, foot, w, 0.12, 0.7 - foot, bottom=False)


def hall(k):
    c = (PX0 + PX1) / 2
    # front part with the round gable
    with k.along((PX0, PY), (PX1, PY)) as L:
        m = L / 2
        op = [arched(m, 0.45, 2.6, 4.45, fill="door", n=10), round_(m - 4.25, 3.4, 0.55), round_(m + 4.25, 3.4, 0.55)]
        op += [rect(m - 4.95, 8.65, 0.95, 2.75), rect(m + 4.95, 8.65, 0.95, 2.75), rect(m - 1.75, 8.6, 0.95, 2.95), rect(m + 1.75, 8.6, 0.95, 2.95), arched(m, 8.6, 1.95, 3.5, n=8)]
        base_wall(k, L, CORNICE, op)
        for o in op[3:5]:
            frame(k, o, 0.18, 0.08, "orn", sill=0.18, key=True)
            hood(k, m - 4.95 if o is op[3] else m + 4.95, 11.75, 1.5, 0.25, 0.2, "flat", "orn")
        for o in op[1:3]:
            frame(k, o, 0.3, 0.12, "orn", key=True)
        if k.lod == 0:                                                # stones around the door
            with k.use("rustic"):
                for i in range(9):
                    a = math.radians(180 * (i + 0.5) / 9)
                    with k.at(m, 0, 3.6, 0, 0, 0):
                        r0, r1 = 1.36, 2.35 if i % 2 else 2.1
                        t0, t1 = a - 0.155, a + 0.155
                        p = [(r0 * math.cos(t0), r0 * math.sin(t0)), (r1 * math.cos(t0), r1 * math.sin(t0)), (r1 * math.cos(t1), r1 * math.sin(t1)), (r0 * math.cos(t1), r0 * math.sin(t1))]
                        k.plate(p, 0.2, -0.2)
                for s in (-1, 1):
                    for i in range(6):
                        slab(k, m + s * (1.36 + (0.42 if i % 2 else 0.52)), 0.5 + i * 0.52, 0.84 if i % 2 else 1.04, 0.2, 0.46, top=False, bottom=False)
        # the arch over the windows: recess with its own window, wall ring above the cornice
        R, r, zc = 3.95, 2.45, 13.15
        n = (18, 10, 6)[k.lod]
        t = np.linspace(0, math.pi, n + 1)
        with k.use("greenglass"):
            k.mesh([[m, -0.02, zc - 0.55]] + [[m + r * math.cos(a), -0.02, zc - 0.55 + r * 0.98 * math.sin(a)] for a in t], [[0, i + 1, i + 2] for i in range(n)], aux=0.4)
        with k.use("orn"):
            ring = [(m + R * math.cos(a), zc + R * math.sin(a)) for a in t] + [(m + r * math.cos(a), zc - 0.55 + r * math.sin(a)) for a in t[::-1]]
            k.plate(ring, 0.5, -0.45)
            if k.lod < 2:
                for q0, q1, d0, d1 in ((R - 0.45, R + 0.18, 0.95, 0.95), (R - 0.95, R - 0.45, 0.68, 0.68)):   # the cornice bends over the arch
                    for a, b in zip(t[:-1], t[1:]):
                        P = lambda q, u, d: [m + q * math.cos(u), -d, zc + q * math.sin(u)]
                        quad(k, P(q0, b, d0), P(q0, a, d0), P(q1, a, d1), P(q1, b, d1)); quad(k, P(q1, a, 0), P(q1, b, 0), P(q1, b, d1), P(q1, a, d1)); quad(k, P(q0, b, 0), P(q0, a, 0), P(q0, a, d0), P(q0, b, d0))
        if k.lod == 0:
            with k.use("orn"):
                for s in (-1, 1):
                    slab(k, m + s * 1.12, 8.4, 0.3, 0.22, 3.4); slab(k, m + s * 2.42, 8.4, 0.34, 0.25, 4.0); slab(k, m + s * 1.75, 11.6, 1.5, 0.3, 0.3)
                slab(k, m, 8.2, 5.4, 0.35, 0.28)
                k.plate([(m - 1.2, 12.05), (m + 1.2, 12.05), (m + 0.5, 12.6), (m, 12.95), (m - 0.5, 12.6)], 0.3, -0.3)
            with k.use("lead"), k.at(m, -1.0, 16.3):                  # arms at the crown
                k.blobs([(0, 0, 0.1, 0.62, 0.3, 0.8), (-0.75, 0.05, 0.05, 0.4, 0.25, 0.6), (0.75, 0.05, 0.05, 0.4, 0.25, 0.6), (0, 0, 0.9, 0.35, 0.25, 0.25), (-0.95, 0.05, -0.55, 0.25, 0.2, 0.4), (0.95, 0.05, -0.55, 0.25, 0.2, 0.4)], 0.1, 0.15, tris=360)
    for p, q in (((PX1, PY), (PX1, YF)), ((PX0, YF), (PX0, PY))):
        with k.along(p, q) as L:
            base_wall(k, L, CORNICE, [])
    if k.lod < 2:
        moulding(k, [(PX0, YF), (PX0, PY), (c - 3.9, PY)], CORNICE - 0.75); moulding(k, [(c + 3.9, PY), (PX1, PY), (PX1, YF)], CORNICE - 0.75)
    with k.use("orn"):                                                # attic with the two domes
        for s in (-1, 1):
            x0, x1 = sorted((c + s * 3.9, PX1 if s > 0 else PX0))
            k.box(x1 - x0, 4.3, 1.75, (x0 + x1) / 2, PY + 2.15, CORNICE)
        k.box(7.9, 3.6, 3.0, c, PY + 2.3, CORNICE)
    for s in (-1, 1):
        x = c + s * 5.15
        with k.at(x, PY + 1.75, CORNICE + 1.7):
            with k.use("scales"):
                k.frustum([(-1.55, -1.55), (1.55, -1.55), (1.55, 1.55), (-1.55, 1.55)], 2.5, 0.72, 0, top=False)
            with k.use("lead"):
                k.box(2.5, 2.5, 0.22, 0, 0, 2.45, bottom=True)
                k.lathe([(1.12, 2.65), (1.08, 3.0), (0.8, 3.45), (0.35, 3.72), (0.28, 3.95), (0.42, 4.2), (0.2, 4.45), (0, 4.6)], 12)
                if k.lod == 0:
                    with k.at(0, -1.32, 0.9):
                        k.blobs([(0, 0, 0.35, 0.42, 0.2, 0.42), (-0.4, 0.05, 0.3, 0.25, 0.15, 0.3), (0.4, 0.05, 0.3, 0.25, 0.15, 0.3)], 0.09, 0.1, tris=140)
            for a in (-1, 1):
                urn(k, a * 1.45, -1.35, 0.05, 1.45, "orn")
    # sides of the main body
    Lb = YB - YF
    for side in (1, -1):
        p, q = ((X, YF), (X, YB)) if side > 0 else ((-X, YB), (-X, YF))
        foot = -1.5 if side > 0 else min(ground(-X, y) for y in range(-26, 22, 6)) - 1.5
        with k.along(p, q) as L:
            bay = 4.06
            m = L / 2
            big = [arched(m + (i - 4) * bay, 4.3, 2.55, 7.35, n=8) for i in range(9)]
            c0, c1 = m - 4.5 * bay, m + 4.5 * bay                     # corner blocks at both ends
            pairs = [rect(x + d, 8.0, 0.82, 2.35) for x in (c0 / 2, (c1 + L) / 2) for d in (-0.62, 0.62)]
            with k.use("cream"):
                wall(k, L, CORNICE - 3.9, big + pairs, z=3.9, depth=0.55, glass="greenglass")
            with k.use("rustic" if k.lod else "cream"):
                wall(k, L, 3.9 - foot, [], z=foot)
            with k.use("orn"):
                if k.lod < 2:
                    slab(k, m, 3.8, L, 0.14, 0.3); slab(k, m, foot, L, 0.16, 0.9 - foot, bottom=False)
            for o in big:
                frame(k, o, 0.42, 0.14, "orn", key=False)
                if k.lod == 0:
                    x0, z0, x1, z1 = o[0].bounds
                    x = (x0 + x1) / 2
                    with k.use("greenframe"), k.at(0, 0.5, 0):
                        slab(k, x, 4.3, 0.12, 0.06, 7.25); slab(k, x, 8.6, 2.5, 0.06, 0.12)
                    with k.use("orn"):                                # hood arch over the window
                        t = np.linspace(0, math.pi, 9)
                        P = lambda r, a, d: [x + r * math.cos(a), -d, 10.55 + r * 0.86 * math.sin(a)]
                        for a, b in zip(t[:-1], t[1:]):
                            quad(k, P(1.95, b, 0.42), P(1.95, a, 0.42), P(2.12, a, 0.42), P(2.12, b, 0.42)); quad(k, P(2.12, a, 0), P(2.12, b, 0), P(2.12, b, 0.42), P(2.12, a, 0.42)); quad(k, P(1.95, b, 0), P(1.95, a, 0), P(1.95, a, 0.42), P(1.95, b, 0.42))
            if k.lod == 0:
                with k.use("orn"):
                    for i in range(10):
                        x = m + (i - 4.5) * bay
                        slab(k, x, 3.9, 0.72, 0.2, 6.6); slab(k, x, 10.4, 0.95, 0.42, 0.4)
                for o in pairs:
                    frame(k, o, 0.14, 0.07, "orn", sill=0.15, edge=False)
                for x in (0.6, c0 - 0.6, c1 + 0.6, L - 0.6):
                    bosses(k, x, 0.9, 7.3, 1.15)
                for x in (c0 / 2, (c1 + L) / 2):                      # blind arches in the corner blocks
                    frame(k, arched(x, 0.6, 1.5, 3.2, n=6), 0.3, 0.14, "orn", key=True)
                    with k.use("oak"):
                        slab(k, x, 0.0, 1.2, 0.05, 2.9)
            if k.lod < 2:                                             # small gables over the corner blocks, urns between the windows
                for x in (c0 / 2, (c1 + L) / 2):
                    with k.use("orn"), k.at(x, 0.05, CORNICE):
                        k.plate([(-1.9, 0), (1.9, 0), (1.75, 1.5), (1.15, 1.75), (0.85, 2.9), (0, 3.5), (-0.85, 2.9), (-1.15, 1.75), (-1.75, 1.5)], 0.5, -0.3)
                        if k.lod == 0:
                            with k.use("greenglass"):
                                k.mesh([[0, -0.33, 2.0]] + [[0.42 * math.cos(a), -0.33, 2.0 + 0.55 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 9)], [[0, i, i + 1] for i in range(1, 9)])
                            urn(k, 0, 0, 3.45, 1.1, "orn"); urn(k, -1.6, 0, 1.5, 0.9, "orn"); urn(k, 1.6, 0, 1.5, 0.9, "orn")
                for i in range(10):
                    urn(k, m + (i - 4.5) * bay, -0.1, CORNICE + 1.2, 1.25, "orn")
        moulding(k, [p, q], CORNICE - 0.75, 0.7)
        rail(k, [(side * (X - 0.15), YF if side > 0 else YB), (side * (X - 0.15), YB if side > 0 else YF)], 1.15, CORNICE, post=4.06, w=0.3, mat="orn", bars="ornbars")
    # front strips beside the front part, back wall
    for p, q in (((-X, YF), (PX0, YF)), ((PX1, YF), (X, YF))):
        with k.along(p, q) as L:
            op = [rect(L / 2 + d, 8.0, 0.8, 2.35) for d in (-0.65, 0.65)]
            base_wall(k, L, CORNICE, op)
            for o in op:
                frame(k, o, 0.13, 0.07, "orn", sill=0.15, key=True)
            bosses(k, L / 2, 0.9, 7.3, L - 0.3) if k.lod == 0 else None
        moulding(k, [p, q], CORNICE - 0.75, 0.7)
        rail(k, [p, q], 1.15, CORNICE, post=3.4, w=0.3, mat="orn", bars="ornbars")
    with k.along((X, YB), (-X, YB)) as L, k.use("cream"):
        foot = -1.5 + min(0, ground(-X, YB))
        wall(k, L, CORNICE - foot, z=foot)
    moulding(k, [(X, YB), (-X, YB)], CORNICE - 0.75, 0.7)
    canopy(k, c)
    # three steps with stone balls
    if k.lod < 2:
        with k.use("orn"):
            for i in range(3):
                k.box(7.4 - i * 0.9, 2.9 - i * 0.55, 0.15, c, PY - 1.4 + i * 0.27, 0.15 * i)
            for s in (-1, 1):
                k.box(0.55, 2.2, 0.75, c + s * 3.4, PY - 1.7); k.sphere(0.3, c + s * 3.4, PY - 2.6, 1.0, 9)
                k.box(0.5, 0.5, 0.5, c + s * 6.0, PY - 3.0); k.sphere(0.27, c + s * 6.0, PY - 3.0, 0.7, 9)


def canopy(k, c):
    """Curved canopy of iron and glass over the door."""
    if k.lod == 2:
        return
    y0, y1, h = PY - 2.7, PY, 7.05
    n = 10 if k.lod == 0 else 5
    f = lambda t: h + 0.62 * math.cos(t * math.pi) if abs(t) < 0.999 else h - 0.62
    xs = np.linspace(-1, 1, n + 1)
    with k.use("canopy"):
        for a, b in zip(xs[:-1], xs[1:]):
            p, q = (c + a * 3.9, f(a * 0.8)), (c + b * 3.9, f(b * 0.8))
            quad(k, [p[0], y0, p[1]], [q[0], y0, q[1]], [q[0], y1, q[1] + 0.45], [p[0], y1, p[1] + 0.45]); quad(k, [q[0], y0, q[1] - 0.05], [p[0], y0, p[1] - 0.05], [p[0], y1, p[1] + 0.4], [q[0], y1, q[1] + 0.4])
    with k.use("iron"):
        for a, b in zip(xs[:-1], xs[1:]):
            k.beam((c + a * 3.9, y0, f(a * 0.8)), (c + b * 3.9, y0, f(b * 0.8)), 0.1, 0.22)
        if k.lod == 0:
            for s in (-1, 1):
                k.tube([(c + s * 3.8, y1 - 0.15, 0.4), (c + s * 3.8, y1 - 0.15, 7.2)], 0.06, 6)
                k.tube([(c + s * 3.8, y1 - 0.15, 4.4), (c + s * 3.8, y1 - 0.7, 5.6), (c + s * 3.8, y0 + 0.2, 6.6)], 0.05, 5)
                k.beam((c + s * 3.85, y0, f(0.8)), (c + s * 3.85, y1, f(0.8) + 0.45), 0.1, 0.22)
            for a in xs[1:-1:2]:
                k.beam((c + a * 3.9, y0, f(a * 0.8) + 0.05), (c + a * 3.9, y1, f(a * 0.8) + 0.5), 0.06, 0.08)
            for s in (-1, 1):
                with k.at(c + s * 2.7, y0 + 0.3, 5.7):
                    k.lathe([(0.02, 1.0), (0.16, 0.62), (0.2, 0.55)][::-1], 6)
                    with k.use("bulb"):
                        k.lathe([(0.08, 0.1), (0.18, 0.55)], 6)
    k.lamp(c - 2.7, y0 + 0.3, 5.8, 9); k.lamp(c + 2.7, y0 + 0.3, 5.8, 9)


def hall_roof(k):
    """Roof bent like a barrel on all four sides with a level top, iron crest and two spires."""
    z0, H, D = CORNICE + 0.35, 8.65, 5.9
    x1, ya, yb = X - 0.55, YF + 0.55, YB - 0.4
    n = (8, 5, 3)[k.lod]
    t = np.radians(np.linspace(0, 82, n + 1))
    lev = [(D * (1 - math.cos(a)), z0 + H * math.sin(a) / math.sin(t[-1])) for a in t]
    arc = np.concatenate([[0], np.cumsum([math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(lev[:-1], lev[1:])])])
    box = lambda d: [(-x1 + d, ya + d), (x1 - d, ya + d), (x1 - d, yb - d), (-x1 + d, yb - d)]
    with k.use("scales"):
        for i in range(n):
            a, b = box(lev[i][0]), box(lev[i + 1][0])
            for j in range(4):
                m = (j + 1) % 4
                ax = 0 if j % 2 == 0 else 1
                quad(k, [*a[j], lev[i][1]], [*a[m], lev[i][1]], [*b[m], lev[i + 1][1]], [*b[j], lev[i + 1][1]], uv=[[a[j][ax], arc[i]], [a[m][ax], arc[i]], [b[m][ax], arc[i + 1]], [b[j][ax], arc[i + 1]]])
    foot, rim, zg = box(0), [(-X, YF), (X, YF), (X, YB), (-X, YB)], CORNICE + 0.02
    with k.use("lead"):                                               # gutter behind the balustrade; without it one looks into the hall from the terrace above
        for j in range(4):
            m = (j + 1) % 4
            k.face([[*rim[j], zg], [*rim[m], zg], [*foot[m], zg], [*foot[j], zg]]); k.face([[*foot[j], zg], [*foot[m], zg], [*foot[m], z0 + 0.01], [*foot[j], z0 + 0.01]])
    top = box(lev[-1][0])
    zt = lev[-1][1]
    with k.use("lead"):
        if k.lod < 2:
            k.sweep([(0, 0), (0.3, 0.12), (0.34, 0.4), (0, 0.45)], top, closed=True, z=zt - 0.1)
    with k.use("zinc"):
        k.hip_roof(top, 0.75, zt + 0.3)
    if k.lod < 2:
        with k.use("crest"), k.nocollide():                           # iron crest on the edge
            for p, q in zip(top, top[1:] + top[:1]):
                lattice(k, p, q, zt + 0.35, 0.7, "crest")
        with k.use("lead"):
            if k.lod == 0:
                for y in np.linspace(top[0][1], top[2][1], 5):        # flat bands over the long sides
                    for s in (-1, 1):
                        out = [(s * (x1 - d + 0.1 * math.cos(a)), h + 0.1 * math.sin(a)) for (d, h), a in zip(lev, t)]
                        for (u0, h0), (u1, h1) in zip(out[:-1], out[1:]):
                            q = [[u0, y - 0.13, h0], [u0, y + 0.13, h0], [u1, y + 0.13, h1], [u1, y - 0.13, h1]]
                            k.face(q if s > 0 else q[::-1])
                            for e in (-1, 1):
                                q = [[u0, y + e * 0.13, h0], [u0 - s * 0.12, y + e * 0.13, h0], [u1 - s * 0.05, y + e * 0.13, h1 - 0.12], [u1, y + e * 0.13, h1]]
                                k.face(q if s * e > 0 else q[::-1])
                for i in range(n):
                    for p, q in zip(box(lev[i][0]), box(lev[i + 1][0])):
                        k.beam((*p, lev[i][1]), (*q, lev[i + 1][1]), 0.24, 0.24)
                for y in np.linspace(top[0][1] + 3.9, top[2][1] - 3.9, 4):   # round windows in the roof
                    for s in (-1, 1):
                        with k.at(s * (x1 - 1.35), y, z0 + 4.3, 90 * s):
                            k.box(1.15, 1.3, 1.25, 0, 0.55, -0.1)
                            frame(k, round_(0, 0.55, 0.42), 0.2, 0.12, "lead")
                            with k.use("greenglass"):
                                k.mesh([[0, -0.11, 0.55]] + [[0.42 * math.cos(a), -0.11, 0.55 + 0.42 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 9)], [[0, i, i + 1] for i in range(1, 9)])
            for y in (top[0][1] + 2.0, top[2][1] - 2.0):              # spires
                k.lathe([(0.45, zt + 0.8), (0.2, zt + 1.3), (0.3, zt + 1.6), (0.1, zt + 1.9), (0.05, zt + 3.2), (0.03, zt + 4.6)], 7, 0, y)


def annex(k):
    """Lower part at the back: round-arched low windows, three upper windows, metal roof (photograph 08)."""
    q = [(7.45, YB), (7.45, 30.9), (-7.45, 30.9), (-7.45, YB)]
    for p, r in zip(q[:-1], q[1:]):
        with k.along(p, r) as L:
            foot = min(ground(*p), ground(*r), 0) - 1.6
            n = max(3, round(L / 2.6))
            xs = [L * (i + 0.5) / n for i in range(n)]
            with k.use("cream"):
                wall(k, L, 10.4 - foot, [rect(x, 7.1, 0.95, 1.9) for x in xs] + [arched(x, 4.3, 1.5, 0.9, n=6) for x in xs], z=foot, depth=0.25, glass="greenglass")
            if k.lod == 0:
                for x in xs:
                    frame(k, rect(x, 7.1, 0.95, 1.9), 0.14, 0.07, "orn", sill=0.14, edge=False)
            if k.lod < 2:
                with k.use("orn"):
                    slab(k, L / 2, 5.7, L, 0.14, 0.25)
    moulding(k, q, 9.7, 0.6)
    with k.use("zinc"):
        k.hip_roof([(-7.45, YB - 0.5), (7.45, YB - 0.5), (7.45, 30.9), (-7.45, 30.9)], 3.2, 10.5)
    if k.lod < 2:
        with k.use("orn"):
            k.box(0.9, 0.9, 5.5, 5.6, YB + 1.0, 10.4); k.box(1.2, 1.2, 0.25, 5.6, YB + 1.0, 15.9, bottom=True); k.lathe([(0.45, 16.1), (0.5, 16.6), (0.1, 17.2), (0, 17.5)], 8, 5.6, YB + 1.0)


def horse_tamer(k):
    """Csikos: horseherd who holds a rearing horse (Gyoergy Vastagh junior, 1901), on a block of limestone."""
    with k.at(-5.2, -42.0, yard(-5.2, -42.0) - 0.3, 12):
        with k.use("orn"):
            if k.lod < 2:
                k.box(6.2, 3.5, 1.35); k.frustum([(-3.0, -1.65), (3.0, -1.65), (3.0, 1.65), (-3.0, 1.65)], 0.4, 0.88, 1.35, top=False)
                k.box(5.2, 2.85, 1.35, 0, 0, 1.7); k.box(5.6, 3.15, 0.25, 0, 0, 2.6, bottom=True); k.box(5.0, 2.7, 0.35, 0, 0, 3.1)
            else:
                k.box(5.6, 3.1, 3.4)
        with k.use("green"), k.at(0, 0, 3.4):
            if k.lod < 2:
                k.box(4.4, 2.3, 0.22)
            k.blobs([(0.15, 0.2, 2.15, 0.95, 0.52, 0.6, 0, -38, 0), (0.85, 0.2, 1.6, 0.62, 0.55, 0.62), ("cap", -0.45, 0.2, 2.7, -1.05, 0.15, 3.6, 0.42, 0.24), ("cap", -1.05, 0.15, 3.65, -1.6, 0.1, 3.35, 0.24, 0.13), ("cap", -0.98, 0.05, 3.75, -0.95, 0.0, 4.05, 0.07, 0.03),
                     ("cap", -0.5, 0.0, 2.35, -1.45, -0.1, 2.35, 0.2, 0.12), ("cap", -1.45, -0.1, 2.35, -1.75, -0.1, 1.75, 0.11, 0.09), ("cap", -0.45, 0.4, 2.2, -1.25, 0.45, 1.95, 0.2, 0.12), ("cap", -1.25, 0.45, 1.95, -1.7, 0.45, 1.65, 0.11, 0.1),
                     ("cap", 0.9, -0.05, 1.45, 0.45, -0.1, 0.8, 0.3, 0.15), ("cap", 0.45, -0.1, 0.8, 0.75, -0.1, 0.15, 0.13, 0.11), ("cap", 1.05, 0.45, 1.45, 0.75, 0.5, 0.8, 0.3, 0.15), ("cap", 0.75, 0.5, 0.8, 1.1, 0.5, 0.15, 0.13, 0.11),
                     ("cap", 1.4, 0.2, 1.8, 1.85, 0.25, 0.7, 0.16, 0.2), ("cap", -0.8, 0.2, 3.7, -0.1, 0.2, 2.75, 0.16, 0.12),
                     (0.05, -0.85, 1.95, 0.13, 0.14, 0.17), (0.05, -0.85, 2.05, 0.3, 0.3, 0.05), ("cap", 0.05, -0.8, 1.6, 0.1, -0.75, 1.0, 0.25, 0.22), ("cap", -0.05, -0.8, 1.6, -0.55, -0.5, 2.1, 0.1, 0.07), ("cap", 0.2, -0.75, 1.55, 0.5, -0.6, 1.2, 0.1, 0.07),
                     ("cap", 0.0, -0.8, 0.95, -0.25, -0.95, 0.15, 0.17, 0.1), ("cap", 0.2, -0.75, 0.95, 0.4, -0.7, 0.15, 0.17, 0.1), ("cap", 0.3, -0.75, 1.5, 0.5, -0.8, 0.4, 0.2, 0.28)], 0.09, 0.12, tris=2000)


# ---- the yard ----
def yard_floor(k):
    """Sloping paved floor, balustrade over the high wall in the west, posts of the lamps."""
    P = Polygon(YARD)
    x0, y0, x1, y1 = P.bounds
    with k.use("sett"):
        step = (6.0, 12.0, 30.0)[k.lod]
        nx, ny = math.ceil((x1 - x0) / step), math.ceil((y1 - y0) / step)
        for i in range(nx):
            for j in range(ny):
                q = P.intersection(shapely.box(x0 + i * step, y0 + j * step, x0 + (i + 1) * step, y0 + (j + 1) * step))
                for part in shapely.get_parts(q):
                    if part.geom_type == "Polygon" and part.area > 0.01:
                        v, f = _earcut(shapely.geometry.polygon.orient(part))
                        k.mesh([[a, b, yard(a, b)] for a, b in v], f, uv=v)
    line = [(-9.6, -27.2), (-8.9, -40.5), (-8.7, -60.0), (-9.7, -66.9), (-10.6, -75.9)]
    pts = np.array([[*p, yard(*p)] for p in line])
    pts = dense(pts, 6.0 if k.lod == 0 else 12.0)
    pts[:, 2] = [yard(a, b) for a, b in pts[:, :2]]
    foot = [min(ground(a, b), ground(a - 5, b), z) - 2.5 for a, b, z in pts]
    stone_wall(k, pts[:, :2], pts[:, 2] + 0.12, foot, 0.7, mat="wallrough", cope="wallsmooth")
    if k.lod < 2:
        for a, b in zip(pts[:-1], pts[1:]):
            slope_rail(k, (a[0] + 0.35, a[1], a[2] + 0.3), (b[0] + 0.35, b[1], b[2] + 0.3), 1.0, 0.36, mat="wallsmooth", step=0.5)
        for x, y in ((14.0, -34.0), (4.0, -56.0), (18.0, -60.0)):
            with k.at(x, y, yard(x, y) - 0.1), k.use("iron"):
                k.cylinder(0.11, 6.4, 0, 0, 0) if k.lod == 0 else k.box(0.22, 0.22, 6.4)
                with k.use("bulb"):
                    k.box(0.16, 0.16, 0.7, 0, 0, 6.4)
                k.lamp(0, 0, 6.6, 16)
    if k.lod == 0:
        with k.use("oak"):                                            # benches
            for x, y in ((-7.6, -34.0), (-7.4, -50.0), (15.5, -40.0), (16.5, -48.0)):
                with k.at(x, y, yard(x, y)):
                    k.box(0.5, 2.2, 0.08, 0, 0, 0.42, bottom=True)
                    with k.use("iron"):
                        for v in (-0.8, 0.8):
                            k.box(0.42, 0.06, 0.42, 0, v)


def hill_walls(k):
    """The north-eastern corner of the yard is cut into the hill, which stands up to 8 m higher there: a wall that holds it, with a breast wall for those above, and a plinth under the
    back of the Main Guard, whose wall begins half a metre over the paving.  Under the way in from the north the paving goes on a little below the edge of the ground."""
    hill = lambda x, y: ground(x + 0.4, y + 0.7) + 1.0
    stone_wall(k, HILL[:3], hill, lambda x, y: yard(x, y) - 1.0, 0.7, mat="wallrough", cope="wallsmooth", step=1.5)
    stone_wall(k, offset_line(HILL[2:], 0.06), 1.9, lambda x, y: yard(x, y) - 1.0, 0.5, mat="wallrough", cope=None)
    a, b = np.array(YARD[-1]), np.array(YARD[-2])
    out = 0.4 * np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a))
    with k.use("sett"):
        k.flat([tuple(a), tuple(b), tuple(b + out), tuple(a + out)], min(yard(*a), yard(*b)) - 0.02)
        foot = [(30.6, -57.3), (31.6, -57.5), (33.3, -47.4), (32.4, -47.2)]                  # the wall of the library stands up to 0.6 m behind the edge of the yard
        k.mesh([[x, y, yard(x, y)] for x, y in foot], [[0, 1, 2], [0, 2, 3]], uv=foot)


def flight(k, x0, z0, x1, z1, y0, y1, n):
    """Steps along x from (x0, z0) to (x1, z1) between y0 and y1, with treads and risers only."""
    with k.use("steps"):
        if k.lod:
            p = [[x0, y0, z0], [x1, y0, z1], [x1, y1, z1], [x0, y1, z0]]
            k.face(p if x1 > x0 else p[::-1])
            return
        t, h = (x1 - x0) / n, (z1 - z0) / n
        for i in range(n):
            a, b, z = x0 + i * t, x0 + (i + 1) * t, z0 + (i + 1) * h
            r = [[a, y1, z - h], [a, y0, z - h], [a, y0, z], [a, y1, z]]
            q = [[a, y0, z], [b, y0, z], [b, y1, z], [a, y1, z]]
            k.face(r if x1 > x0 else r[::-1]); k.face(q if x1 > x0 else q[::-1])


def stairs(k):
    """Stoeckl stairs. Local frame: x to the right for somebody who stands in the yard before them, y into the hill, z = 0 the foot."""
    H = COURT - FOOT
    s = H / 54
    z1, z2, z3, z4 = 6 * s, 18 * s, 30 * s, 42 * s                    # floor of the niche, right landing, middle balcony, left landing
    A, L0, R0, R1, L1 = 1.4, -7.5, 5.2, 7.7, -5.2                     # half width of the middle, ends of flights and landings
    D1, D2 = 2.15, 4.0                                                # back of the outer and of the inner flight
    with k.at(26.0, -69.7, FOOT, -99.85):
        def front(poly, y, op=(), mat="wallrough"):
            with k.at(0, y), k.use(mat):
                wall(k, 0, 0, op, outline=poly, depth=0.25, glass="glass", door="oak")
        door, eye = rect(-4.2, 0.12, 1.25, 2.45, fill="door"), round_(-4.2, 4.5, 0.45)
        front([(A, -1.5), (R1, -1.5), (R1, z2), (R0, z2), (A, z1)], 0)
        front([(L0, -1.5), (-A, -1.5), (-A, z3), (L1, z4), (L0, z4)], 0, [door, eye])
        frame(k, door, 0.2, 0.1, "wallsmooth", key=True); frame(k, eye, 0.26, 0.1, "wallsmooth", key=True)
        front([(A, z1), (R0, z2), (A, z3)], D1); front([(L1, z4), (-A, z3), (-A, H)], D1)
        front([(A, z3), (R0, z2), (R1, z2), (R1, H), (A, H)], D2); front([(L0, z4), (L1, z4), (-A, H), (L0, H)], D2)
        with k.use("wallrough"):                                      # ends of the block
            quad(k, [R1, 0, -1.5], [R1, D2, -1.5], [R1, D2, z2], [R1, 0, z2]); quad(k, [L0, D2, -1.5], [L0, 0, -1.5], [L0, 0, z4], [L0, D2, z4])
        flight(k, A, z1, R0, z2, 0, D1, 12); flight(k, R0, z2, A, z3, D1, D2, 12)
        flight(k, -A, z3, L1, z4, 0, D1, 12); flight(k, L1, z4, -A, H, D1, D2, 12)
        with k.use("steps"):
            k.flat([(R0, 0), (R1, 0), (R1, D2), (R0, D2)], z2); k.flat([(L0, 0), (L1, 0), (L1, D2), (L0, D2)], z4)
            k.flat([(-A, -0.3), (A, -0.3), (A, D2), (-A, D2)], z3); k.flat([(-A, 1.7), (A, 1.7), (A, D2 + 0.3), (-A, D2 + 0.3)], H); k.flat([(-A, 0.0), (A, 0.0), (A, D1), (-A, D1)], z1)
            for i in range(6 if k.lod < 2 else 0):                    # steps before the niche
                k.box(2.3 + (5 - i) * 0.14 if i > 2 else 3.6 + (2 - i) * 0.3, 0.34, s * (i + 1) + 0.4, 0, -0.17 - (5 - i) * 0.33, -0.4)
        # lower niche with the balcony on it, upper arch with one column
        a0 = arched(0, z1, 1.85, z3 - z1 - 0.75, fill="open", n=9)
        with k.at(0, -0.3), k.use("wallsmooth"):
            k.wall(2 * A, z3 + 1.5, [a0], x=-A, z=-1.5, depth=0.45, back=0.45)
            frame(k, a0, 0.22, 0.08, "wallsmooth", key=True)
        with k.use("wallsmooth"):
            for x, f in ((-A, -1), (A, 1)):
                q = [[x, -0.3, -1.5], [x, 0.0, -1.5], [x, 0.0, z3], [x, -0.3, z3]]
                k.face(q if f > 0 else q[::-1])
        with k.use("wallrough"):
            quad(k, [-A, D1, z1], [A, D1, z1], [A, D1, z3], [-A, D1, z3]); quad(k, [-A + 0.4, 0.1, z1], [-A + 0.4, D1, z1], [-A + 0.4, D1, z3], [-A + 0.4, 0.1, z3])
            quad(k, [-A, D1, z3 - 0.35], [-A, 0.1, z3 - 0.35], [A, 0.1, z3 - 0.35], [A, D1, z3 - 0.35])
            quad(k, [-A, D2 + 0.02, z3], [A, D2 + 0.02, z3], [A, D2 + 0.02, H], [-A, D2 + 0.02, H])
            quad(k, [-A, D1, z3], [-A, D2 + 0.02, z3], [-A, D2 + 0.02, H], [-A, D1, H])                  # under the last flight
        if k.lod < 2:
            with k.at(0, 1.7), k.use("wallsmooth"):
                a1 = arched(0, z3, 1.7, H - z3 - 0.65, fill="open", n=9)
                k.wall(2 * A, H - z3, [a1], x=-A, z=z3, depth=0.42, back=0.42)
                with k.at(0, 0.42, 0, 180):
                    k.wall(2 * A, H - z3, [a1], x=-A, z=z3, depth=0.01)
                frame(k, a1, 0.18, 0.07, "wallsmooth", key=True)
            with k.use("wallsmooth"):
                k.face([[-A, D2, H - 0.3], [A, D2, H - 0.3], [A, 1.7, H - 0.3], [-A, 1.7, H - 0.3]])
                k.sweep([(0, 0), (0.18, 0.08), (0.22, 0.3), (0, 0.32)], [(-A, 0.0), (-A, -0.3), (A, -0.3), (A, 0.0)], z=z3 - 0.3); k.sweep([(0, 0), (0.15, 0.08), (0.2, 0.28), (0, 0.3)], [(-A, D2), (-A, 1.7), (A, 1.7), (A, D2)], z=H - 0.3)
                for x0, x1 in ((L0, -A), (A, R1)):                    # smooth course through the wall
                    slab(k, (x0 + x1) / 2, 3.2, x1 - x0, 0.07, 0.22) if x0 < 0 else None
                    slab(k, (x0 + x1) / 2, -1.5, x1 - x0, 0.12, 2.1)
            R = dict(h=1.0, w=0.36, mat="wallsmooth", step=0.48)
            slope_rail(k, (A, 0.2, z1 + 0.1), (R0, 0.2, z2 + 0.05), **R); slope_rail(k, (R0, 0.2, z2), (R1 - 0.2, 0.2, z2), **R); slope_rail(k, (R1 - 0.2, 0.2, z2), (R1 - 0.2, D2, z2), **R)
            slope_rail(k, (R0, D1, z2 + 0.05), (A, D1, z3 + 0.05), **R)
            slope_rail(k, (-A, 0.2, z3 + 0.05), (L1, 0.2, z4 + 0.05), **R); slope_rail(k, (L1, 0.2, z4), (L0 + 0.2, 0.2, z4), **R)
            slope_rail(k, (L1, D1, z4 + 0.05), (-A, D1, H + 0.05), **R)
            for p, q in (((-A, -0.1), (A, -0.1)), ((A, -0.1), (A, 0.25))):
                slope_rail(k, (*p, z3), (*q, z3), **R)
            slope_rail(k, (-A, 1.9, H), (A, 1.9, H), **R); slope_rail(k, (A, 1.9, H), (A, D2, H), **R); slope_rail(k, (A, D2 + 0.1, H), (R1, D2 + 0.1, H), **R); slope_rail(k, (L0, D2 + 0.1, H), (-A - 0.9, D2 + 0.1, H), **R)
            for x in (-A, A):
                lantern_post(k, x, 1.9, H + 1.05, 1.9, 9)
            for y, z in ((0.8, z3 - 1.2), (2.9, H - 1.3)):            # hanging lanterns
                with k.at(0, y, z), k.nocollide():
                    with k.use("iron"):
                        k.lathe([(0.2, 0.0), (0.06, 0.18), (0.015, 0.25), (0.015, 0.9)], 6)
                    with k.use("bulb"):
                        k.lathe([(0.1, -0.42), (0.19, 0.0)], 6)
                    k.lamp(0, 0, -0.2, 7)
            if k.lod == 0:
                with k.use("wallrough"):                              # rough corner stones
                    for x in (L0 + 0.55, R1 - 0.55):
                        for i in range(int(((z4 if x < 0 else z2) - 0.7) / 0.62)):
                            slab(k, x, 0.65 + i * 0.62, 1.1 if i % 2 else 0.85, 0.2, 0.5)
    # walls to both sides up to the court, terrace on the level of the left landing
    zl = FOOT + z4
    f = lambda x, y: min(yard(x, y), ground(x, y)) - 2.0
    stone_wall(k, [(30.6, -57.3), (29.6, -62.7), (27.3, -62.3)], zl, FOOT - 5.0, 0.7, mat="wallrough", cope="wallsmooth")
    stone_wall(k, [(33.5, -57.8), (32.5, -63.0), (31.0, -62.8), (30.1, -68.0)], COURT, zl - 1.0, 0.6, mat="wallrough", cope="wallsmooth")
    stone_wall(k, [(28.3, -77.9), (30.0, -78.3), (31.0, -83.6)], COURT, FOOT - 3.0, 0.7, mat="wallrough", cope="wallsmooth")
    if k.lod < 2:
        for a, b, z in (((30.7, -57.4), (29.8, -62.6), zl), ((33.6, -57.9), (32.7, -63.1), COURT), ((32.7, -63.1), (31.2, -62.9), COURT), ((30.2, -78.2), (31.2, -83.4), COURT)):
            slope_rail(k, (*a, z + 0.2), (*b, z + 0.2), 1.0, 0.36, mat="wallsmooth", step=0.48)
    with k.use("cobble"):
        k.flat([(30.4, -57.3), (29.4, -62.6), (31.1, -62.9), (32.6, -63.1), (33.6, -57.7)], zl + 0.02)
        k.flat(COURT_EDGE, COURT)


# ---- Main Guard ----
def main_guard(k):
    """Low building with a portico on the upper court; its back stands in the yard, three storeys high. Local frame: front to -y, x from 0 to 35.5."""
    W, D, S = 35.5, 13.55, 10.3                                      # S: part in the south that is only 7.5 m deep
    E1, P, C = 7.6, 1.9, 11.6                                        # width of the end blocks, plinth, cornice
    with k.at(38.62, -58.86, COURT, 80.8):
        for i, x0 in enumerate((0.0, W - E1)):
            with k.at(x0, 0):
                op = [rect(E1 / 2, 3.1, 1.6, 3.2)]
                with k.use("cream"):
                    wall(k, E1, C - 0.8 - P, op, z=P, depth=0.35)
                with k.use("rustic"):
                    if k.lod == 0:
                        for x in (0.8, E1 - 0.8):
                            for j in range(11):
                                slab(k, x, 2.1 + j * 0.56, 1.5, 0.16, 0.5)
                if k.lod < 2:
                    with k.use("orn"):
                        slab(k, E1 / 2, -1.5, E1, 0.25, P + 1.5); slab(k, E1 / 2, C - 1.75, E1, 0.12, 0.35); slab(k, E1 / 2, 7.0, 3.6, 0.22, 1.75) if k.lod else None
                        frame(k, op[0], 0.32, 0.2, "orn", sill=0.25)
                        hood(k, E1 / 2, 6.45, 2.9, 0.4, 0.22, "curve", "orn")
                if k.lod == 0:
                    with k.use("orn"), k.at(E1 / 2, -0.1, 8.55):      # trophies of arms over the window, lion heads on the corners
                        k.blobs([(0, 0, 0, 0.45, 0.3, 0.7), (0, -0.05, 0.75, 0.24, 0.22, 0.24), ("cap", -0.3, 0, -0.3, -1.55, 0, 0.7, 0.13, 0.05), ("cap", 0.3, 0, -0.3, 1.55, 0, 0.7, 0.13, 0.05), ("cap", -0.3, 0, 0, -1.6, 0, -0.3, 0.2, 0.12),
                                 ("cap", 0.3, 0, 0, 1.6, 0, -0.3, 0.2, 0.12), ("cap", -0.3, 0, 0.3, -0.9, 0, 1.0, 0.12, 0.05), ("cap", 0.3, 0, 0.3, 0.9, 0, 1.0, 0.12, 0.05)], 0.09, 0.12, tris=300)
                        for x in (-3.0, 3.0):
                            k.blobs([(x, -0.1, 0.55, 0.42, 0.28, 0.4), (x, -0.3, 0.45, 0.22, 0.2, 0.2)], 0.09, 0.1, tris=80); slab(k, x, -1.4, 0.9, 0.18, 1.7)
        a, b = E1, W - E1                                             # portico: back wall, four columns, floor with railing and terrace in front
        for x, s in ((a, 1), (b, -1)):
            q = [[x, 0, -0.5], [x, 3.4, -0.5], [x, 3.4, C - 1.5], [x, 0, C - 1.5]]
            with k.use("cream"):
                k.face(q if s > 0 else q[::-1])
        xs = [a + (b - a) * (i + 0.5) / 5 for i in range(5)]
        with k.at(0, 3.4), k.use("cream"):
            op = [rect(x, P, 1.7, 3.3, fill="door" if i in (1, 3) else "window") for i, x in enumerate(xs)] + [round_(x, 7.9, 0.55) for x in xs]
            wall(k, b - a, C - 1.0 - P, op, x=a, z=P, depth=0.2)
            for o in op:
                frame(k, o, 0.2, 0.09, "orn")
        with k.use("slabs"):
            k.flat([(a, -3.2), (b, -3.2), (b, 3.4), (a, 3.4)], P)
        with k.use("orn"):
            k.box(b - a, 0.5, P + 1.5, (a + b) / 2, -3.0, -1.5)
            for x, s in ((a + 0.02, -1), (b - 0.02, 1)):
                q = [[x, -3.2, -1.5], [x, 0, -1.5], [x, 0, P], [x, -3.2, P]]
                k.face(q if s > 0 else q[::-1])
            k.face([[a, 3.4, C - 1.6], [b, 3.4, C - 1.6], [b, 0.0, C - 1.6], [a, 0.0, C - 1.6]])
            with k.at(0, 0):
                k.wall(b - a, 1.0, x=a, z=C - 1.6)
            for x in [a + (b - a) * i / 5 for i in range(1, 5)]:
                if k.lod < 2:
                    k.box(1.35, 1.35, 0.3, x, 0.7, P)
                column(k, C - 1.6 - P - (0.3 if k.lod < 2 else 0), 0.52, x, 0.7, P + (0.3 if k.lod < 2 else 0), n=12)
        if k.lod < 2:
            rail(k, [(a + 0.3, -3.0), (a + 0.3 + (b - a) / 2 - 2.0, -3.0)], 0.95, P, post=3.8, mat="orn", bars="ornbars"); rail(k, [(b - 0.3 - (b - a) / 2 + 2.0, -3.0), (b - 0.3, -3.0)], 0.95, P, post=3.8, mat="orn", bars="ornbars")
            with k.at((a + b) / 2, -3.2 - 11 * 0.33, 0), k.use("steps"):
                k.stairs(3.6, 11, P / 11, 0.33)
                for s in (-1, 1):
                    k.box(0.5, 11 * 0.33, P * 0.55 + 0.6, s * 2.05, 11 * 0.165, -0.3)
        # the other sides: down to the yard behind
        Q = [(W, 0), (W, D), (S, D), (S, 7.55), (0, 7.55), (0, 0)]
        for i, (p, q) in enumerate(zip(Q[:-1], Q[1:])):
            low = FOOT - COURT - 5.0 if i else -12.0
            with k.along(p, q) as L:
                n = max(1, round(L / 3.9))
                xs = [L * (j + 0.5) / n for j in range(n)]
                with k.use("rustic"):
                    wall(k, L, P - low, [rect(x, -4.6, 1.2, 2.1) for x in xs] if i in (1, 2, 3, 4) and L > 3 else [], z=low, depth=0.3)
                op = [rect(x, 2.6, 1.35, 2.9) for x in xs] + [rect(x, 7.4, 1.15, 1.6) for x in xs]
                with k.use("cream"):
                    wall(k, L, C - 0.8 - P, op, z=P, depth=0.28)
                for o in op:
                    frame(k, o, 0.18, 0.08, "orn", sill=0.16, key=o[0].bounds[1] < 5, edge=False)
                if k.lod < 2:
                    with k.use("orn"):
                        slab(k, L / 2, P - 0.3, L, 0.2, 0.45); slab(k, L / 2, 6.6, L, 0.12, 0.25); slab(k, L / 2, C - 1.75, L, 0.1, 0.3)
        full = [(0, 0), (W, 0)] + Q[1:-1]
        moulding(k, full, C - 0.85, 0.95, 0.95, closed=True)
        if k.lod == 0:                                                # brackets under the cornice of the front
            with k.along((0, 0), (W, 0)) as L, k.use("orn"), k.nocollide():
                for i in range(48):
                    slab(k, L * (i + 0.5) / 48, C - 0.62, 0.26, 0.62, 0.26, top=False)
        with k.use("orn"):
            for x0 in (0.0, W - E1):                                  # gables
                with k.at(x0 + E1 / 2, 0):
                    g = E1 / 2 + 0.6
                    k.face([[-g, -0.5, C + 0.1], [g, -0.5, C + 0.1], [0, -0.5, C + 2.0]])
                    for s in (-1, 1):
                        p = [[s * g, -0.95, C + 0.12], [0, -0.95, C + 2.3], [0, -0.95, C + 2.02], [s * (g - 0.55), -0.95, C + 0.12]]
                        k.face(p if s > 0 else p[::-1])
                        p = [[s * g, -0.95, C + 0.12], [s * g, 1.2, C + 0.12], [0, 1.2, C + 2.3], [0, -0.95, C + 2.3]]
                        k.face(p if s > 0 else p[::-1])
                        p = [[s * (g - 0.55), -0.95, C + 0.12], [0, -0.95, C + 2.02], [0, -0.5, C + 2.02], [s * (g - 0.55), -0.5, C + 0.12]]
                        k.face(p if s > 0 else p[::-1])
                    k.box(E1 - 0.4, 0.8, 2.3, 0, 0.9, C) if k.lod < 2 else None
        inner = [tuple(p) for p in np.asarray(Polygon(full).buffer(-0.25, join_style="mitre").exterior.coords)[:-1]]
        with k.use("flatroof"):
            k.flat(full, C + 0.12)
            k.box(W - 6, 5.2, 1.5, W / 2, 3.9, C) if k.lod < 2 else None
        if k.lod < 2:
            inner = inner if Polygon(inner).exterior.is_ccw else inner[::-1]
            for p, q in zip(inner, inner[1:] + inner[:1]):
                if not (p[1] < 1 and q[1] < 1):
                    rail(k, [p, q], 1.3, C + 0.1, post=3.6, w=0.32, mat="orn", bars="ornbars")
            rail(k, [(E1 + 0.5, 0.25), (W - E1 - 0.5, 0.25)], 1.75, C + 0.1, post=4.0, w=0.4, mat="orn", bars="ornbars")
            for x in [E1 + 0.5 + (W - 2 * E1 - 1.0) * i / 5 for i in range(6)]:
                urn(k, x, 0.25, C + 1.95, 1.0, "orn")
            with k.use("lead"):                                       # suits of armour on the corners
                for x, y in ((0.7, 0.7), (E1 - 0.6, 0.9), (W - E1 + 0.6, 0.9), (W - 0.7, 0.7), (0.7, 6.8), (W - 0.7, D - 0.7)):
                    k.box(1.0, 1.0, 1.9, x, y, C) if k.lod == 0 else None
                    k.blobs([(x, y, C + 2.55, 0.42, 0.3, 0.62), (x, y - 0.05, C + 3.3, 0.2, 0.22, 0.24), (x, y, C + 3.6, 0.07, 0.3, 0.16), (x - 0.5, y, C + 2.6, 0.22, 0.2, 0.5), (x + 0.5, y, C + 2.6, 0.22, 0.2, 0.5)], 0.11, 0.12, tris=120)


def lights(k):
    for x in (-8, 0, 8):
        spot(k, x, PY - 9, 0.5, 90, (x, PY))
    for y in (-20, -8, 4, 16):
        spot(k, X + 6, y, 0.6, 55, (X, y))
    with k.at(38.62, -58.86, COURT, 80.8):
        for x in (4, 12, 23, 31):
            spot(k, x, -8, 0.6, 80, (x, 0))
    spot(k, 16.0, -68.0, FOOT, 90, (26, -69.7))


def build(k):
    materials(k)
    hall(k); hall_roof(k); annex(k); horse_tamer(k); yard_floor(k); hill_walls(k); stairs(k); main_guard(k); lights(k)


YARD = [(-9.6, -26.9), (-8.9, -40.5), (-8.7, -60.0), (-9.7, -66.9), (-10.57, -76.43), (30.93, -83.23), (30.0, -78.2), (24.7, -77.4), (27.3, -62.2), (29.7, -62.6), (30.6, -57.3), (32.4, -47.2), (26.6, -46.1), (30.9, -22.0), (27.5, -20.0), (22.0, -24.0), (10.2, -26.9)]
HILL = [(24.3, -22.4), (27.5, -20.0), (30.9, -22.0), (26.6, -46.1)]          # edge of the yard under the hill and the Main Guard; the yard lies on its right hand
COURT_EDGE = [(33.5, -57.8), (32.5, -63.0), (31.1, -62.8), (30.0, -69.3), (29.8, -71.4), (28.4, -78.0), (30.0, -78.3), (31.0, -83.23), (36.0, -84.2), (39.9, -58.5)]
CUT = [YARD, COURT_EDGE, [(30.4, -57.2), (29.3, -62.7), (31.1, -62.9), (32.6, -63.1), (33.6, -57.7)], [(24.6, -77.4), (28.4, -78.0), (31.6, -63.0), (27.2, -62.2)]]
PADS = [([(10.4, -27.0), (22.0, -24.2), (21.0, 0.0), (20.0, 22.0), (10.4, 22.0)], -0.03), ([(7.6, 22.0), (20.0, 22.0), (19.0, 34.0), (-6.0, 34.0), (-6.0, 31.2), (7.6, 31.2)], -0.2)]
PADS += [([(x0, y0), (x0 + 8.0, y0), (x0 + 8.0, y0 + 6.0), (x0, y0 + 6.0)], yard(x0 + 4.0, y0 + 3.0) - 0.02) for x0 in (-8.0, 0.0, 8.0, 16.0) for y0 in range(-76, -30, 6)]     # trees and lamps on the slope
BOX = (-60, -110, 70, 60)
REPLACES = ["w753428261", "w753428262", "w1005408897", "w1005408898"]        # the last two: small sheds of 13 square metres in the yard, height unknown, left out


if __name__ == "__main__":
    if not all(Polygon(p).is_valid for p in CUT) or not all(Polygon(p).is_valid for p, _ in PADS):
        raise ValueError("a ground polygon crosses itself")
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], eval(sys.argv[3]), size=eval(sys.argv[4]) if len(sys.argv) > 4 else (480, 320), lod=int(sys.argv[5]) if len(sys.argv) > 5 else 0, night=len(sys.argv) > 6)
        raise SystemExit
    publish("riding_hall", build, E, N, FRONT, ground=GROUND, replaces=REPLACES, cut=CUT, pads=PADS,
            info={"name": "Royal Riding Hall, Main Guard and Stöckl Stairs", "hu": "Királyi Lovarda, Főőrség, Stöckl-lépcső", "year": "1901-1904, rebuilt 2019-2021", "architect": "Alajos Hauszmann",
                  "text": "Riding hall and guard house of the royal palace, destroyed after the war and built again after the old drawings."})
