"""Klotild and Matild Palace, the twin houses at the head of Elisabeth Bridge, 1899-1902.

Dimensions
- Outlines: OpenStreetMap r14580 (south) and w24324019 (north); the two are mirror images within 1 to 3 m, so one function builds both from their own corner points.
- 48 m to the top of the crown: Wikipedia.
- Heights: photograph 09 looks straight at the 34.1 m wide west front of the south house (30.6 pixels per metre): balcony 9.7 to 10.1 m, main cornice 24.7 m, gables 29.6 m, corner turrets 32.2 m.
  A camera fitted to photograph 06 gives the same within 0.5 m, and for the tower: railing 32.7 to 34 m, arches 39 m.
- Guessed: how the long sides are divided (from photographs 03 and 04), the roofs, the lanes behind.

Frame: x across the road (north is +x), -y is the end at Ferenciek tere, where the towers stand next to the road.

run: python landmarks/klotild_palaces.py [preview out.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, export, rect, round_  # noqa: E402
from kit.kit import preview  # noqa: E402
from kit.site import Site  # noqa: E402
import shared_6 as p6  # noqa: E402

E, N, FRONT = 1038.67, -588.45, 62.2
site = Site(E, N, FRONT)
NORTH = [(15.96, -37.41), (31.42, -36.89), (54.02, 33.31), (52.85, 35.21), (17.77, 36.91), (16.27, 35.26)]
SOUTH = [(13.63, -37.56), (29.55, -37.53), (52.17, 37.20), (50.74, 39.64), (16.61, 38.74), (13.84, 35.72)]        # x turned round
SLAB, COURSE, CORNICE = 9.75, 14.7, 24.3                           # balcony, string course, foot of the main cornice
TOP = 25.3
T = 6.5                                                            # width of the tower


def materials(k):
    k.material("wall", "#b7ab96", pattern="ashlar", size=(1.1, 0.5), line=0.012, vary=0.1, color2="#8d8270")
    k.material("rustic", "#b1a58f", pattern="rustic", size=(1.3, 0.46), line=0.03, vary=0.12, color2="#776d5c")
    k.material("tile", "#bfb08a", pattern="brick", size=(0.3, 0.1), line=0.012, vary=0.12, color2="#98895f", rough=0.55)
    k.material("trim", "#b8ac97", vary=0.12)
    k.material("balusters", "#b8ac97", vary=0.1, **p6.BALUSTERS)
    k.material("trimdark", "#a2967f", vary=0.15)
    k.material("glass", "#26313a", rough=0.08, kind="window", pattern="panes", size=(0.75, 1.02), color2="#5b4436", line=0.09, lit=0.6)
    k.material("shop", "#141a1e", rough=0.06, kind="window", pattern="panes", size=(1.25, 1.9), color2="#40281f", line=0.08, lit=1.0)
    k.material("shopiron", "#40281f", rough=0.5, metal=0.2, vary=0.08)
    k.material("slate", "#3a3f4a", rough=0.5, pattern="tiles", size=(0.3, 0.22), vary=0.1)
    k.material("flatroof", "#6d6c69", vary=0.14)
    k.material("iron", "#1a1c1f", rough=0.5, vary=0.05)
    k.material("ironfar", "#1a1c1f", rough=0.5, pattern="lattice", size=(0.16, 0.5), line=0.035)
    k.material("gold", "#c4963a", rough=0.32, metal=0.9)
    k.material("dark", "#101214", rough=0.7)
    k.material("lampglass", "#ffe2b0", rough=0.3, kind="light", lit=1.0)


def finial(k, x, y, z, h, w=0.72):
    """Post of the parapet with a vase."""
    if k.lod == 2:
        return
    with k.use("trim"):
        k.box(w, 0.6, 0.62 * h, x, y, z)
        if not k.lod:
            k.box(0.92, 0.85, 0.14, x, y, z + 0.62 * h, bottom=True)
            k.lathe([(0.3, 0), (0.18, 0.2), (0.36, 0.55), (0.0, 1.25)], 5, x, y, z + 0.62 * h + 0.14, crease=80)


def cap(k, x, z, w, d=0.35, big=False):
    """Curved cap with a shield over a window."""
    if k.lod == 2:
        return
    h = 0.95 if big else 0.6
    t = np.linspace(-1, 1, k.seg(4, 2) + 1)
    with k.use("trimdark"):
        p6.raised(k, [(x - w / 2, z), (x + w / 2, z), *[(x + w / 2 * q, z + 0.18 + h * (1 - abs(q) ** 2.2)) for q in t[::-1]]], d)
        if not k.lod:
            with k.use("trim"):
                if big:
                    k.box(0.45, 0.14, 0.66, x, -d - 0.05, z + 0.42 * h - 0.3, bottom=True)


def hood(k, x, w):
    """Window of the third floor with two half columns, a deep curved gable and a stone balcony."""
    if k.lod == 2:
        return
    a = w / 2 + 0.42
    with k.use("trim"):
        for s in (-1, 1):
            k.cylinder(0.2, 3.2, x + s * a, -0.36, 15.44, 6, top=False); p6.block(k, 0.52, 0.5, 0.28, x + s * a, -0.36, 18.62, bottom=True)
            p6.block(k, 0.7, 0.75, 0.42, x + s * a, -0.37, 18.9, bottom=True)
        p6.block(k, 2 * a + 1.3, 0.85, 0.42, x, -0.42, COURSE + 0.02, bottom=True)
        if not k.lod:
            for s in (-1, 1):
                p6.bracket(k, 0.4, 0.75, 0.9, x + s * a, COURSE - 0.9)
        with k.at(x - a - 0.1, -0.62, 0):
            p6.rail(k, [(0, 0), (2 * a + 0.2, 0)], 0.95, COURSE + 0.44, step=0.42, w=0.2, posts=False)
    t = np.linspace(-1, 1, k.seg(8, 3) + 1)
    out = [(x + (a + 0.55) * q, 19.3 + 1.45 * math.sqrt(max(0.0, 1 - (0.98 * q) ** 2))) for q in t]
    inn = [(x + (a + 0.1) * q, 19.3 + 1.05 * math.sqrt(max(0.0, 1 - (0.98 * q) ** 2))) for q in t]
    with k.use("trimdark"):                                        # curved roof: front, top, underside
        for (a0, b0), (a1, b1), (c0, d0), (c1, d1) in zip(out[:-1], out[1:], inn[:-1], inn[1:]):
            k.face([(c0, -0.95, d0), (c1, -0.95, d1), (a1, -0.95, b1), (a0, -0.95, b0)]); k.face([(a0, -0.95, b0), (a1, -0.95, b1), (a1, 0, b1 + 0.1), (a0, 0, b0 + 0.1)]); k.face([(c1, -0.95, d1), (c0, -0.95, d0), (c0, 0, d0), (c1, 0, d1)])
        for s, (a0, b0), (c0, d0) in ((-1, out[0], inn[0]), (1, out[-1], inn[-1])):
            k.face([(c0, 0, d0), (c0, -0.95, d0), (a0, -0.95, b0), (a0, 0, b0 + 0.1)][::s])
    with k.use("trim"):
        k.face([(x - a, -0.12, 19.05), (x + a, -0.12, 19.05), *[(u, -0.12, v) for u, v in inn[::-1]]])
        if not k.lod:
            k.box(0.75, 0.4, 0.95, x, -0.2, 19.2, bottom=True)


def wave(k, x0, x1, posts):
    """Parapet that swings between posts with vases."""
    xs = [x0, *posts, x1]
    up = []
    for a, b in zip(xs[:-1], xs[1:]):
        n = k.seg(5, 3)
        up += [(a + (b - a) * i / n, TOP + 1.95 - 0.95 * math.sin(math.pi * i / n)) for i in range(n)]
    up.append((x1, TOP + 1.95))
    with k.use("tile"):
        k.plate([(x0, TOP), (x1, TOP), *up[::-1]], 0.4) if k.lod < 2 else k.wall(x1 - x0, 1.5, [], x=x0, z=TOP)
    if not k.lod:
        with k.use("trimdark"):
            for a, b in zip(up[:-1], up[1:]):
                k.face([(a[0], -0.1, a[1]), (b[0], -0.1, b[1]), (b[0], -0.1, b[1] + 0.2), (a[0], -0.1, a[1] + 0.2)]); k.face([(a[0], -0.1, a[1] + 0.2), (b[0], -0.1, b[1] + 0.2), (b[0], 0.5, b[1] + 0.2), (a[0], 0.5, a[1] + 0.2)])
                k.face([(b[0], 0.5, b[1]), (a[0], 0.5, a[1]), (a[0], 0.5, a[1] + 0.2), (b[0], 0.5, b[1] + 0.2)]); k.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], -0.1, b[1]), (a[0], -0.1, a[1])])
    for x in posts:
        finial(k, x, 0.15, TOP, 2.6)


def gable(k, x, w, wide=False):
    """Rounded gable with a round window between two scrolls and posts."""
    r = 1.75
    side = [(w / 2 - 0.4, TOP + 1.5), (w / 2 - 0.9, TOP + 1.95), (r + 0.4, TOP + 2.1), (r, TOP + 2.7)] if w > 5 else [(w / 2 - 0.3, TOP + 1.6), (r, TOP + 2.3)]
    top = [(r * math.cos(t), TOP + 2.75 + 1.5 * math.sin(t)) for t in np.linspace(0, math.pi, k.seg(8, 4) + 1)]
    shape = [(-w / 2, TOP), (w / 2, TOP), *side, *top, *[(-a, b) for a, b in side[::-1]]]
    with k.at(x, 0, 0):
        with k.use("trim"):
            k.plate(shape, 0.45) if k.lod < 2 else k.wall(w, 1, [], outline=shape)
            if k.lod < 2:
                with k.use("trimdark"):
                    for (a, b), (c, d) in zip(top[:-1], top[1:]):  # moulding round the arch
                        g = lambda q, z: (q * 1.16, TOP + 2.75 + (z - TOP - 2.75) * 1.16)
                        k.face([(c, -0.25, d), (a, -0.25, b), (g(a, b)[0], -0.25, g(a, b)[1]), (g(c, d)[0], -0.25, g(c, d)[1])]); k.face([(g(c, d)[0], -0.25, g(c, d)[1]), (g(a, b)[0], -0.25, g(a, b)[1]), (g(a, b)[0], 0.55, g(a, b)[1]), (g(c, d)[0], 0.55, g(c, d)[1])])
                        k.face([(a, -0.25, b), (c, -0.25, d), (c, 0, d), (a, 0, b)])
                    p6.disc(k, 0.82, 0.12, 0, TOP + 2.6, 10)
                with k.use("dark"):
                    p6.disc(k, 0.55, 0.14, 0, TOP + 2.6, 10)
                for s in (-1, 1):
                    p6.disc(k, 0.72, 0.32, s * (r + 0.95), TOP + 1.75, 8)
            if not k.lod:
                k.box(1.5, 0.5, 0.25, 0, -0.25, TOP + 1.0, bottom=True); k.pyramid(shapely.box(-0.45, -0.5, 0.45, 0), 1.0, TOP + 1.25)
    for s in (-1, 1):
        finial(k, x + s * (w / 2 - 0.35), 0.15, TOP, 3.4)


def spike(k, x, y, r=2.5, z1=35.0):
    """Steep slate cap with hollow sides behind a gable."""
    with k.use("slate"):
        k.lathe([(r * 1.4, 26.2), (r * 0.86, 28.2), (r * 0.5, 30.2), (r * 0.24, 32.4), (0.06, z1)], 4, x, y, a0=45, a1=405, crease=20)


def turret(k, x, y, big=True):
    """Little stone tower on a cut corner."""
    s = 1.0 if big else 0.75
    with k.at(x, y, 0):
        with k.use("trim"):
            k.lathe([(0.7 * s, 24.0), (1.75 * s, 24.0), (1.75 * s, 24.0 + 4.4 * s), (2.0 * s, 24.0 + 4.55 * s), (2.0 * s, 24.0 + 4.85 * s), (1.6 * s, 24.0 + 4.95 * s), (1.45 * s, 24 + 5.6 * s), (0.8 * s, 24 + 6.3 * s), (0.45 * s, 24 + 6.9 * s), (0.3 * s, 24 + 7.2 * s), (0.42 * s, 24 + 7.4 * s), (0.12 * s, 24 + 7.8 * s), (0.0, 24 + 8.3 * s)], 8, a0=22.5, a1=382.5, crease=30)
            if not k.lod:
                for q in k.ring(8, 1.72 * s, 22.5):
                    k.box(0.4 * s, 0.35, 3.0 * s, 0, 0, 25.3)
        if k.lod < 2:
            with k.use("glass"):
                for q in k.ring(4, 1.66 * s, 0):
                    k.box(0.6 * s, 0.06, 1.5 * s, 0, 0, 25.9)


def base(k, x0, w, n, gate=False, back=False):
    """Two storeys of iron and glass between piers of rough stone, 0 to 9.6 m."""
    p = 0.62                                                       # half a pier
    foot = -1.6
    with k.at(x0, 0, 0):
        with k.use("rustic"), p6.kept(k):
            for a in (0.0, w - p):
                k.box(p, 0.62, SLAB + 0.05 - foot, a + p / 2, 0.19, foot, top=False)
        x1, x2 = p, w - p
        with k.at(0, 0.5, 0), k.use("shop"):
            for z0, z1 in ((foot, 4.35), (5.3, 8.45)):
                k.mesh([[x1, 0, z0], [x2, 0, z0], [x2, 0, z1], [x1, 0, z1]], [[0, 1, 2], [0, 2, 3]], uv=[[0, z0], [x2 - x1, z0], [x2 - x1, z1], [0, z1]], aux=k.rng.random())
        with k.use("shopiron"):
            c = (x1 + x2) / 2
            p6.ledge(k, x2 - x1, -0.025, 0.95, c, 4.35, 0.55); p6.ledge(k, x2 - x1, 0.03, SLAB + 0.05 - 8.35, c, 8.35, 0.55)
            if k.lod < 2:
                k.box(x2 - x1, 0.4, 0.45 + 0.0 - foot, c, 0.4, foot)
                m = max(2, 2 * n if w / n > 2.8 and not back else n)
                for i in range(m + 1):
                    p6.block(k, 0.17, 0.26, 8.4 - foot, x1 + 0.08 + (x2 - x1 - 0.16) * i / m, 0.36, foot, top=False)
                if not k.lod and not back:
                    k.sweep([(0, 0), (0.12, 0.05), (0.14, 0.2), (0, 0.24)], [(x1, 0.02), (x2, 0.02)], z=5.12); k.sweep([(0, 0), (0.12, 0.05), (0.14, 0.2), (0, 0.24)], [(x1, 0.02), (x2, 0.02)], z=8.35)
        if gate:
            gx = w / 2
            with k.use("rustic"):
                hole = arched(gx, foot, 2.9, 5.6 - foot, fill="open", n=k.seg(8, 4))[0]
                p6.raised(k, shapely.box(gx - 2.05, foot, gx + 2.05, 8.6).difference(hole), 0.25)
            with k.use("trim"):
                p6.raised(k, arched(gx, 5.0, 4.2, 3.2, n=k.seg(8, 4))[0].difference(arched(gx, 4.9, 3.0, 2.4, n=k.seg(8, 4))[0]), 0.5)
                k.sphere(0.6, gx, -0.3, 7.9, 7, 1.0)
                for s in (-1, 1):
                    p6.disc(k, 0.45, 0.6, gx + s * 1.5, 7.4, 10)
            with k.use("ironfar"), k.at(gx - 1.45, 0.2, 0):
                p6.veil(k, 2.9, foot, 5.5)


def balcony(k, L, posts, out=0.95):
    """Slab along the whole house over the shops, with an iron railing between stone posts."""
    with k.use("trim"):
        k.box(L, out, 0.32, L / 2, -out / 2, SLAB, bottom=True)
        if k.lod < 2:
            for x in posts:
                k.box(0.55, 0.5, 1.2, x, -out + 0.28, SLAB + 0.32)
                if not k.lod:
                    k.pyramid(shapely.box(x - 0.33, -out - 0.05, x + 0.33, -out + 0.61), 0.5, SLAB + 1.52)
                    p6.bracket(k, 0.62, out * 0.95, 1.5, x, SLAB - 1.5, 0.25)
    if k.lod < 2:
        with k.at(0, -out + 0.12, 0):
            if k.lod:
                with k.use("ironfar"):
                    p6.veil(k, L, SLAB + 0.35, SLAB + 1.32)
            else:
                with k.use("ironfar"):
                    p6.veil(k, L, SLAB + 0.4, SLAB + 1.3)
                with k.use("iron"):
                    k.box(L, 0.06, 0.05, L / 2, 0, SLAB + 1.3); k.box(L, 0.04, 0.04, L / 2, 0, SLAB + 0.4)


def facade(k, p, q, bays, back=False):
    """One front from p to q. bays: (kind, width, windows); kinds: T under the tower, G gable over two windows, C gable over one, P plain, E end."""
    with k.along(p, q) as L:
        f = L / sum(b[1] for b in bays)
        x = 0.0
        edges = [0.0]
        for i, (kind, w, n) in enumerate(bays):
            w *= f
            xs = [x + w * (j + 0.5) / n for j in range(n)]
            rich = kind in "TGCE"
            low = [rect(u, 10.3, 1.55, 3.1) for u in xs]
            high = [rect(u, 15.9, 1.6 if rich else 1.45, 2.9) for u in xs] + [rect(u, 20.65 + 0.35 * rich, 1.35, 2.3 - 0.35 * rich) for u in xs]
            with k.use("wall"):
                p6.facade(k, w, COURSE - SLAB, low, 0.3, x=x, z=SLAB, flat=back)
            with k.use("tile"):
                p6.facade(k, w, CORNICE + 0.45 - COURSE, high, 0.3, x=x, z=COURSE, flat=back)
            base(k, x, w, n, gate=kind == "P" and n >= 5 and not back, back=back)
            with k.use("trim"):
                if k.lod < 2:
                    for u in xs:
                        for z, h, ww in ((10.3, 3.1, 1.55), (15.9, 2.9, 1.6 if rich else 1.45), (20.65 + 0.35 * rich, 2.3 - 0.35 * rich, 1.35)):
                            p6.band(k, ww, h, u, z, 0.24, sill=0.16 * (z > 14 and not back))
                        if back:
                            continue
                        if not k.lod:
                            p6.ledge(k, 2.2, 0.3, 0.2, u, 13.68)
                        cap(k, u, 23.0, 2.0, 0.28)
                        if rich and not back:
                            hood(k, u, 1.6)
                        else:
                            cap(k, u, 18.95, 2.1, 0.4, True)
                if rich:                                           # strips of cut stone at both sides
                    with k.use("rustic"):
                        for u in (x + 0.55, x + w - 0.55):
                            p6.block(k, 1.1, 0.14, CORNICE - SLAB, u, -0.07, SLAB, top=False)
            if back:                                               # towards the street behind: plain parapet with its gables
                with k.use("tile"):
                    k.box(w, 0.4, 1.5 if kind == "P" else 2.4, x + w / 2, 0.2, TOP)
                if kind == "C" and k.lod < 2:
                    with k.use("trim"):
                        k.plate([(x + 0.6, TOP + 2.4), (x + w - 0.6, TOP + 2.4), (x + w / 2 + 1.5, TOP + 3.9), (x + w / 2 - 1.5, TOP + 3.9)], 0.4)
            elif kind == "P":
                m = max(1, round(n / 2)) if n > 4 else n - 1
                wave(k, x, x + w, [x + w * j / (m + 1) for j in range(1, m + 1)])
            elif kind in "GC":
                gable(k, x + w / 2, w)
                if kind == "C":
                    spike(k, x + w / 2, 3.6)
            elif kind == "E":
                with k.use("tile"):
                    k.box(w, 0.4, 2.0, x + w / 2, 0.2, TOP)
            x += w
            edges.append(x)
        with k.use("trim"):
            k.sweep([(0, 0), (0.16, 0.05), (0.22, 0.25), (0.05, 0.36), (0, 0.4)], [(0, 0), (L, 0)], z=COURSE)
        with k.use("trimdark"), p6.kept(k):
            p6.big_cornice(k, [(0, 0), (L, 0)], CORNICE, TOP - CORNICE, 0.85, 0.0 if back or k.lod == 2 else 1.25, dentil=None, w=0.32)
        balcony(k, L, [min(max(e, 0.4), L - 0.4) for e in edges])
        if not back:
            for i in range(max(1, round(L / 11))):
                u = L * (i + 0.5) / max(1, round(L / 11))
                k.flood(u, -7.0, 6.0, 90, (0, 1))
        for e in edges[1:-1]:
            k.lamp(e, -0.9, 5.4, 6)


def tower(k):
    """Tower with an open crown: shaft to 32.7 m, balustrade, arches to 39 m, scrolls, crown to 48 m; origin in its axis."""
    a = T / 2
    for q in k.ring(4, 0):
        with k.at(0, -a, 0):
            op = [rect(s * 0.42, 28.0, 0.42, 2.9) for s in (-1, 1)] + [rect(0, 25.9, 0.95, 1.2)]
            with k.use("tile"):
                p6.facade(k, T, 32.0 - TOP + 0.6, op, 0.25, x=-a, z=TOP - 0.6)
            with k.use("rustic"):
                for s in (-1, 1):
                    k.box(1.15, 0.14, 32.0 - TOP, s * (a - 0.575), -0.07, TOP)
            if k.lod < 2:
                with k.use("trim"):
                    p6.raised(k, shapely.box(-0.95, 27.7, 0.95, 31.3).difference(shapely.union_all([o[0] for o in op[:2]])), 0.14)
                    k.box(2.3, 0.6, 0.3, 0, -0.3, 31.3, bottom=True);
                    pts = [(-1.25, 0), (-0.9, -0.75), (0.9, -0.75), (1.25, 0)]
                    k.prism(pts, TOP + 0.1, TOP + 1.0, bottom=True)
                    for z in (27.2, 29.6):
                        k.box(T, 0.18, 0.2, 0, -0.06, z, bottom=True)
            with k.use("trim"):
                k.sweep([(0, 0), (0.1, 0.05), (0.12, 0.55), (0.6, 0.6), (0.65, 0.95), (0, 1.0)], [(-a, 0), (a, 0)], z=31.8)
                p6.brackets(k, [(-a, -0.1), (a, -0.1)], 31.85, 0.5, 0.52, 0.28, 0.8)
                if k.lod < 2:                                      # bowed balcony in the middle of each side
                    with k.at(0, -0.35, 0):
                        pts = [(1.5 * math.cos(t), -0.85 * math.sin(t)) for t in np.linspace(math.pi, 0, k.seg(6, 3) + 1)]
                        k.prism(pts[::-1] if shapely.Polygon(pts).exterior.is_ccw is False else pts, 32.3, 32.82, bottom=True)
                        p6.rail(k, pts[::2], 1.15, 32.8, step=0.4, w=0.2, posts=False)
                with k.at(0, -0.3, 0):
                    for s in (-1, 1):
                        p6.rail(k, [(-a, 0), (-1.5, 0)] if s < 0 else [(1.5, 0), (a, 0)], 1.15, 32.8, step=0.4, w=0.2, posts=False)
        # open arches with columns and a curved gable
        c = 2.1
        with k.at(0, -c, 0):
            with k.use("trim"):
                hole = arched(0, 33.0, 1.75, 5.2, fill="open", n=k.seg(8, 4))
                k.wall(2 * c, 39.4 - 32.8, [hole] if k.lod < 2 else [], 0.4, x=-c, z=32.8)
                if k.lod < 2:
                    p6.back_of(k, 2 * c - 0.8, 6.4, [hole], 32.8, 0.4)
                    for s in (-1, 1):
                        k.box(0.65, 0.7, 1.2, s * 1.4, -0.4, 32.8); p6.col(k, 3.3, 0.22, s * 1.4, -0.42, 34.0, 6, True); k.box(0.8, 0.95, 0.5, s * 1.4, -0.42, 37.3, bottom=True)
                    t = np.linspace(0, math.pi, k.seg(7, 4) + 1)
                    ring = [(2.0 * math.cos(v), 37.8 + 1.75 * math.sin(v)) for v in t] + [(1.55 * math.cos(v), 37.8 + 1.3 * math.sin(v)) for v in t[::-1]]
                    with k.use("trimdark"):
                        k.plate(ring, 1.0, -0.95)
        with k.at(0, -1.75, 0), k.use("trim"):                     # scrolls and round gables over the arches
            if k.lod < 2:
                p6.disc(k, 1.05, 0.5, 0, 41.4, 10); k.box(1.9, 0.5, 1.9, 0, 0.1, 39.5)
                for s in (-1, 1):
                    p6.disc(k, 0.52, 0.55, s * 1.05, 40.4, 7)
    for q in k.ring(4, a * math.sqrt(2) - 0.55, 45):               # corner posts with obelisks
        with k.at(yaw=45), k.use("trim"):
            k.box(0.95, 0.95, 2.5, 0, 0, 32.8); k.box(1.1, 1.1, 0.2, 0, 0, 35.3, bottom=True); k.box(0.75, 0.75, 0.9, 0, 0, 35.5)
            k.frustum(shapely.box(-0.33, -0.33, 0.33, 0.33), 2.7, 0.2, 36.4)
            if not k.lod:
                k.sphere(0.12, 0, 0, 39.2, 5)
    with k.use("trim"):
        with k.at(yaw=45):
            if k.lod < 2:
                for q in k.ring(4, 2.2, 0):                        # volutes on the diagonals
                    with k.at(yaw=90):
                        for s, y in ((0.75, 40.3), (0.5, 42.2)):
                            with k.at(0.35 if s > 0.6 else 0.65, -0.18, y, pitch=90):
                                k.lathe([(0, -0.04), (s, 0), (s, 0.36), (0, 0.4)], k.seg(8, 6))
        k.flat(shapely.box(-a, -a, a, a), 32.82); k.flat(shapely.box(-2.1, -2.1, 2.1, 2.1), 39.3, up=False)
        k.lathe([(2.75, 39.2), (2.8, 39.5), (2.25, 39.7), (2.1, 41.0), (1.75, 42.4), (1.2, 43.3), (1.35, 43.6), (1.0, 43.9), (0.8, 44.9), (1.1, 45.4), (1.15, 45.7), (0.8, 45.9)], 8, a0=22.5, a1=382.5, crease=30)
        if k.lod < 2:                                              # the crown of the archduchess
            for q in k.ring(8, 0, 0):
                k.tube([(0, -0.8, 45.8), (0, -1.12, 46.6), (0, -0.8, 47.25), (0, -0.05, 47.4)], 0.15, 4, caps=False)
            for q in k.ring(8, 1.02, 0):
                k.box(0.22, 0.22, 0.34, 0, 0, 46.75, bottom=True)
            k.sphere(0.3, 0, 0, 47.55, 7); k.cylinder(0.05, 0.4, 0, 0, 47.6, 5)
        k.lathe([(0.7, 45.8), (0.9, 46.6), (0.5, 47.2), (0, 47.4)], 8)
    for q in k.ring(4, 0):
        k.flood(0, -a - 3.0, 27.0, 60, (0, 1)); k.flood(0, -a - 0.4, 34.0, 14)


def palace(k, P):
    """One house; the tower stands at P[0]."""
    a, b, c, d, e, f = P
    facade(k, a, b, [("T", T, 1), ("G", math.dist(a, b) - T, 2)])
    facade(k, b, c, [("G", 9, 2), ("P", 14, 5), ("C", 5.8, 1), ("P", 15, 5), ("C", 5.8, 1), ("P", 14, 5), ("C", 6, 1)], back=True)
    facade(k, c, d, [("E", 2.4, 1)])
    facade(k, d, e, [("C", 6.4, 1), ("P", 20.9, 7), ("C", 6.4, 1)])
    facade(k, e, f, [("E", 2.4, 1)])
    facade(k, f, a, [("C", 6.2, 1), ("P", 27.7, 7), ("C", 5.5, 1), ("P", 10.4, 4), ("C", 5.5, 1), ("G", 9.0, 2), ("T", T, 1)])
    C = shapely.Polygon(P).centroid
    for p, q in ((c, d), (e, f)):
        m = np.add(p, q) / 2
        n = np.array([C.x, C.y]) - m
        turret(k, *(m + n / np.linalg.norm(n) * 1.1))
    turret(k, b[0] - 1.2, b[1] + 1.2, False)
    with k.at(a[0] + T / 2 + 0.02, a[1] + T / 2 + 0.02, 0):
        tower(k)
    base_ = [a, b, tuple(np.add(c, d) / 2 + (0.3, 0.5)), tuple(np.add(e, f) / 2 + (-0.4, 0.8))]
    lo, hi = p6._shift(base_, -1.2, True), p6._shift(base_, -5.2, True)
    with k.use("slate"):
        for i in range(4):
            j = (i + 1) % 4
            k.face([(*lo[i], 25.6), (*lo[j], 25.6), (*hi[j], 32.4), (*hi[i], 32.4)])
    with k.use("flatroof"):
        k.flat(hi, 32.4)
        k.flat(shapely.Polygon(P).difference(shapely.Polygon(lo)), TOP + 0.1)
    with k.use("trim"):
        k.sweep([(-0.3, 0.2), (-0.3, 0.0), (0.25, 0.05), (0.25, 0.25), (0, 0.32), (-0.3, 0.2)], hi, True, 32.2)
    with k.use("dark"):
        for i in range(4):                                         # row of dormer windows over the parapet
            p, q = np.array(lo[i]), np.array(lo[(i + 1) % 4])
            L = np.linalg.norm(q - p)
            if L > 20 and k.lod < 2:
                with k.along(p, q) as L:
                    for j in range(1, round(L / 5.6) - 1):
                        with k.use("slate"):
                            p6.block(k, 1.8, 1.6, 1.9, 5.6 * (j + 0.5), 1.2, 27.4)
                        with k.at(0, 0.37, 0):
                            p6.panes(k, [rect(5.6 * (j + 0.5), 27.8, 1.3, 1.2)])


def build(k):
    materials(k)
    for s in k.mirrored("x"):
        palace(k, NORTH if s > 0 else SOUTH)


if __name__ == "__main__":
    p6.refine(5.0, 40.0, 0.35, 1, far=1.6)
    if sys.argv[1:2] == ["preview"]:
        views = [((4, -100, 2), (-8, 0, 21), 50), ((-18, 100, 6), (-34, 38, 15), 33), ((60, -110, 55), (0, 0, 16), 45), ((-2, -62, 1.7), (-20, -37, 24), 65)]
        preview(build, sys.argv[2], views, (640, 420), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    else:
        export("klotild_palaces", build, e=E, n=N, front=FRONT, replaces=["r14580", "w24324019"], info={"name": "Klotild Palaces", "local": "Klotild paloták", "year": 1902, "height": 48, "architect": "Flóris Korb, Kálmán Giergl"})
