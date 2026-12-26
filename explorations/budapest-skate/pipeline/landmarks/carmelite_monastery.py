"""Carmelite Monastery and the Castle Theatre in its former church (1725-1736, theatre by Farkas Kempelen 1787; rebuilt by Gabor Zoboki 2014-2018), office of the prime minister.

Frame: front to Szinhaz utca (-y), x to the south, z = 0 at 164.3 m above the sea, the pavement before the theatre (terrain of 26 December 2026).
The street falls by 2 m along the front to the north; the doors there begin at the height of the street.
From the map: footprint 104.6 x 51.1 m with its court.  Measured in photograph 02 (37.4 px a metre from the 20.2 m of the theatre): steps 1.2 m, balcony 6.1 m, cornice 17.2 m, attic 18 m,
eaves of the long wing 13.4 m, its ridge about 19.5 m; tip of the theatre roof about 27 m (corrected for its distance behind the front; without this correction 22 to 23 m).
From photograph 04: long wing 13 axes, 3 axes with flat pillars beside the theatre, 5 axes at the theatre.  From 07: arcade with a balcony towards the river.
Guessed: the court, the back of the theatre, the number of axes on the river side (22).
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import numpy as np
from shapely.geometry import Polygon

from kit import arched, rect
from kit.kit import preview
from kit.site import Site
from shared_palace import common_materials, frame, hood, lattice, publish, rail, slab, spot, stone_wall, wall

E, N, FRONT = -191.10, 88.99, 249.8
site = Site(E, N, FRONT)
GROUND = 164.3
SHIFT = site.altitude() - GROUND
EAVES, TERRACE = 13.0, -0.3


def ground(x, y):
    return float(site.ground(x, y)) + SHIFT


def materials(k):
    common_materials(k)
    k.material("cream", "#e2d7bd", rough=0.88, vary=0.07)
    k.material("creamlight", "#ece5d3", rough=0.85, vary=0.06)
    k.material("bands", "#dfd3b8", rough=0.88, pattern="bands", size=(0.6, 0.6), line=0.035, color2="#b9ab8c", vary=0.06)
    k.material("redtile", "#98503b", rough=0.85, pattern="tiles", size=(0.2, 0.32), line=0.02, color2="#683527", vary=0.2)
    k.material("stack", "#a8634a", rough=0.9, pattern="brick", size=(0.27, 0.078), line=0.012, color2="#8a4e3a", vary=0.18)
    k.material("plinth", "#c8b3a2", rough=0.85, pattern="ashlar", size=(1.2, 0.6), line=0.01, color2="#9d8b7c", vary=0.1)
    k.material("sandstone", "#a89476", rough=0.88, vary=0.2)
    k.material("brown", "#4a2b20", rough=0.6, pattern="bands", size=(0.08, 0.08), line=0.02, color2="#34190f")
    k.material("panes", "#262d33", rough=0.1, kind="window", pattern="panes", size=(0.62, 0.6), color2="#3b2a22", line=0.06, lit=0.4)
    k.material("wood", "#7a3f22", rough=0.5, pattern="planks", size=(0.75, 0.95), line=0.03, color2="#4a2413", vary=0.06)
    k.material("steps", "#c3ad92", rough=0.85, vary=0.1)
    k.material("modernstone", "#c4b190", rough=0.85, pattern="ashlar", size=(1.5, 0.5), line=0.012, color2="#99876a", vary=0.2)
    k.material("paleplaster", "#ccd0bf", rough=0.88, vary=0.05)
    k.material("darkpane", "#20262b", rough=0.08, kind="window", lit=0.5)
    k.material("lattice", "#2a2b2a", rough=0.5, metal=0.4, pattern="lattice", size=(0.2, 0.5), line=0.03)
    k.material("gutter", "#3d3c3a", rough=0.5, metal=0.3)
    k.material("red", "#b3352c", rough=0.8)
    k.material("white", "#e6e4de", rough=0.8)
    k.material("greenpaint", "#3f7558", rough=0.7)
    k.material("leaves", "#35502a", rough=1.0, vary=0.3)
    k.material("hedge", "#3f5a2c", rough=1.0, vary=0.25)
    k.material("flowers", "#dcdcd0", rough=1.0, vary=0.3)


def brown_windows(k, xs, rows, w=1.2, wings=True):
    """Openings of the rows [(sill, height), ...] with open brown shutters."""
    ops = [rect(x, z, w, h) for z, h in rows for x in xs]
    if k.lod == 0:
        with k.use("brown"):
            for z, h in rows:
                for x in xs:
                    if wings:
                        slab(k, x - w * 0.76, z, w * 0.5, 0.06, h); slab(k, x + w * 0.76, z, w * 0.5, 0.06, h)
        with k.use("creamlight"):
            for z, h in rows:
                for x in xs:
                    slab(k, x, z - 0.16, w + 0.3, 0.12, 0.14)
    return ops


def eaves(k, path, z, out=0.82, closed=False):
    with k.use("creamlight"):
        k.sweep([(0, -0.7), (0.1, -0.62), (0.12, -0.3), (out * 0.75, -0.12), (out, 0.1), (0, 0.12)] if k.lod == 0 else [(0, -0.5), (out, 0.1), (0, 0.12)], path, closed=closed, z=z)


def slope(k, a, b, c, d):
    """Roof surface with tiles that run along the edge a-b."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    u = (b - a) / np.linalg.norm(b - a)
    n = np.cross(b - a, d - a); n /= np.linalg.norm(n)
    v = np.cross(n, u)
    pts = [a, b, c, d] if np.linalg.norm(c - d) > 0.01 else [a, b, c]
    k.mesh(pts, [[0, 1, 2], [0, 2, 3]][:len(pts) - 2], uv=[[(p - a) @ u, (p - a) @ v] for p in pts])


# ---- theatre ----
TX0, TX1, TY0, TY1 = 32.0, 52.2, -25.5, 8.1


def theatre(k):
    H = 17.2
    with k.along((TX0, TY0), (TX1, TY0)) as L:
        m = L / 2
        S = 3.42
        mid = [m - S, m, m + S]
        out = [m - 7.95, m + 7.95]
        door = arched(m, 1.2, 2.5, 4.0, fill="door", n=8)
        side = [rect(m + s * S, 1.2, 1.4, 2.4, fill="door") for s in (-1, 1)]
        low = [rect(x, 3.2, 1.45, 1.55) for x in out]
        first = [arched(x, 6.6, 1.35, 3.4, n=8) for x in mid]
        firstout = [rect(x, 6.55, 1.45, 2.8) for x in out]
        second = [rect(x, 12.5, 1.45, 1.8) for x in mid + out]
        with k.use("bands"):
            wall(k, L, 6.0 + 1.5, [door] + side + low, z=-1.5, depth=0.3, glass="panes", door="wood")
        with k.use("cream"):
            wall(k, L, H - 6.0, first + firstout + second, z=6.0, depth=0.25, glass="panes")
        for o in first:
            frame(k, o, 0.14, 0.06, "creamlight", key=True)
        for o in firstout + second + low:
            frame(k, o, 0.13, 0.05, "creamlight", sill=0.12, edge=False)
        if k.lod < 2:
            with k.use("creamlight"):
                slab(k, L / 2, 5.85, L, 0.2, 0.3); slab(k, L / 2, 6.15, 11.6, 0.3, 0.3); slab(k, L / 2, 15.3, L, 0.12, 0.4)
                for i in range(4):                                    # flat pillars with leafy capitals
                    x = m + (i - 1.5) * S
                    slab(k, x, 6.45, 1.05, 0.26, 7.9); slab(k, x, 6.45, 1.25, 0.34, 0.4)
                    slab(k, x, 14.35, 1.3, 0.4, 0.22, bottom=True); slab(k, x, 14.57, 1.15, 0.32, 0.45); slab(k, x, 15.0, 1.45, 0.45, 0.28)
                for x in mid:
                    hood(k, x, 10.65, 2.1, 0.32, 0.2, "curve", "creamlight")
                for x in out:
                    hood(k, x, 10.7, 2.2, 0.28, 0.2, "flat", "creamlight"); slab(k, x, 9.75, 1.5, 0.08, 0.8)
        if k.lod < 2:                                                 # balcony with flags, seven steps
            with k.use("sandstone"):
                k.box(5.0, 1.35, 0.3, m, -0.67, 5.95, bottom=True)
                for s in (-1, 1):
                    k.box(0.45, 1.0, 1.0, m + s * 1.75, -0.5, 4.95, bottom=True)
                    k.box(0.5, 0.4, 1.0, m + s * 1.2, -1.15, 6.25)
            for a, b in (((m - 2.45, 0), (m - 2.45, -1.3)), ((m - 2.45, -1.3), (m + 2.45, -1.3)), ((m + 2.45, -1.3), (m + 2.45, 0))):
                lattice(k, a, b, 6.25, 1.0)
            with k.use("gutter"):
                k.box(5.0, 0.07, 0.07, m, -1.3, 7.22, bottom=True)
            with k.use("steps"):
                for i in range(7):
                    k.box(11.2 - i * 0.66, 4.3 - i * 0.34, 1.2 / 7, m, -(4.3 - i * 0.34) / 2, 1.2 / 7 * i)
                k.box(11.2, 4.3, 0.6, m, -2.15, -0.6)
        if k.lod == 0:
            for s in (-1, 1):
                x = m + s * 1.72
                with k.use("gutter"):
                    k.tube([(x, -0.15, 7.6), (x, -1.5, 13.0)], 0.045, 5)
                for i, c in enumerate(("red", "white", "greenpaint")):
                    with k.use(c), k.nocollide():
                        t0, t1 = 0.52 + i * 0.14, 0.52 + (i + 1) * 0.14
                        p, q = [x, -0.15 - 1.35 * t0, 7.6 + 5.4 * t0], [x, -0.15 - 1.35 * t1, 7.6 + 5.4 * t1]
                        f = [p, q, [x + 0.75, q[1] + 0.1, q[2] - 1.0], [x + 0.75, p[1] + 0.1, p[2] - 1.0]]
                        k.face(f); k.face(f[::-1])
            with k.use("gutter"):                                     # handrails of the steps
                for s in (-1, 1):
                    x = m + s * 2.4
                    k.tube([(x, -4.2, 0.05), (x, -4.2, 0.95), (x, -2.0, 2.1), (x, -2.0, 1.2)], 0.035, 5)
        # attic, name and the arms of Buda
        with k.use("sandstone"):
            k.box(L + 0.2, 0.5, 0.8, m, 0.25, H + 0.15); k.box(4.4, 0.6, 1.45, m, 0.15, H + 0.15)
        if k.lod == 0:
            with k.use("sandstone"):
                k.blobs([(m, -0.1, 19.6, 0.95, 0.3, 1.05), (m, -0.1, 20.85, 0.62, 0.3, 0.32), (m, -0.1, 21.2, 0.4, 0.25, 0.25), (m - 1.0, -0.05, 19.5, 0.3, 0.25, 0.95), (m + 1.0, -0.05, 19.5, 0.3, 0.25, 0.95), (m - 1.55, 0, 18.85, 0.75, 0.22, 0.22), (m + 1.55, 0, 18.85, 0.75, 0.22, 0.22)], 0.1, 0.12, tris=600)
            with k.use("gutter"):
                for i, n in enumerate((0.3, 0.34, 0.3, 0.38, 0.26, 0.24, 0.12, 0.3, 0.34)):
                    k.box(n, 0.04, 0.42, m - 1.85 + i * 0.46, -0.17, H + 0.45)
        elif k.lod == 1:
            with k.use("sandstone"):
                k.box(2.2, 0.5, 2.6, m, 0.1, 18.8)
    for p, q in (((TX1, TY0), (TX1, TY1)), ((TX1, TY1), (TX0, TY1)), ((TX0, TY1), (TX0, TY0))):
        with k.along(p, q) as L:
            n = 5 if L > 25 else 0
            op = [arched(L * (i + 1.5) / 6.5, 8.6, 1.5, 4.6, n=6) for i in range(n)] if p[0] == TX1 else []
            with k.use("cream"):
                wall(k, L, H + 3.5, op, z=-3.5, depth=0.3, glass="panes")
            for o in op:
                frame(k, o, 0.13, 0.05, "creamlight", edge=False)
    q = [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)]
    with k.use("sandstone"):
        k.sweep([(0, 0), (0.12, 0.05), (0.15, 0.3), (0.65, 0.45), (0.8, 0.8), (0, 0.9)], q, closed=True, z=H - 0.75)
    with k.use("redtile"):
        z, e, tip = H + 0.2, 0.35, 27.0
        a = [(TX0 - e, TY0 + 0.35), (TX1 + e, TY0 + 0.35), (TX1 + e, TY1 + e), (TX0 - e, TY1 + e)]
        r0, r1 = ((TX0 + TX1) / 2, TY0 + 10.2, tip), ((TX0 + TX1) / 2, TY1 - 9.0, tip)
        slope(k, (*a[0], z), (*a[1], z), r0, r0); slope(k, (*a[1], z), (*a[2], z), r1, r0); slope(k, (*a[2], z), (*a[3], z), r1, r1); slope(k, (*a[3], z), (*a[0], z), r0, r1)
        if k.lod < 2:
            for p, s in ((a[0], r0), (a[1], r0), (a[2], r1), (a[3], r1)):
                k.beam((*p, z), s, 0.28, 0.2)
            k.beam(r0, r1, 0.3, 0.2)
    # lower part behind the theatre
    b = [(48.3, TY1), (48.3, 24.8), (35.9, 24.8), (35.9, TY1)]
    for p, q in zip(b[:-1], b[1:]):
        with k.along(p, q) as L, k.use("cream"):
            n = max(1, round(L / 3.8))
            wall(k, L, EAVES + 6.0, brown_windows(k, [L * (i + 0.5) / n for i in range(n)], [(1.4, 1.9), (5.6, 2.0), (9.3, 1.8)]), z=-6.0, depth=0.2, glass="panes")
    eaves(k, b, EAVES)
    with k.use("redtile"):
        k.hip_roof([(35.2, TY1 - 0.5), (49.0, TY1 - 0.5), (49.0, 25.5), (35.2, 25.5)], 6.0, EAVES + 0.1)


# ---- wings ----
def wings(k):
    # west front: 13 axes, then 3 axes with flat pillars that stand forward
    rows = [(1.5, 1.8), (5.6, 2.05), (9.4, 1.75)]
    with k.along((-24.2, -20.5), (20.6, -20.5)) as L:
        xs = [L * (i + 0.5) / 13 for i in range(13)]
        ops = [o for o in brown_windows(k, xs, rows) if not (o[0].bounds[1] < 3 and abs(o[0].centroid.x - xs[5]) < 0.1)]
        sill = ground(xs[5] - 24.2, -21.5) + 0.1
        gate = rect(xs[5], sill, 2.3, 3.5 - sill, fill="door")
        with k.use("cream"):
            wall(k, L, EAVES + 3.0, ops + [gate], z=-3.0, depth=0.22, glass="panes", door="wood")
        frame(k, gate, 0.4, 0.2, "sandstone", key=True)
        if k.lod < 2:
            with k.use("plinth"):
                for a, b in ((0, xs[5] - 1.15), (xs[5] + 1.15, L)):   # on both sides of the gate
                    slab(k, (a + b) / 2, -3.0, b - a, 0.1, 3.9)
            with k.use("creamlight"):
                slab(k, L / 2, 4.5, L, 0.12, 0.25)
                if k.lod == 0:
                    for x in xs:
                        slab(k, x, 7.85, 1.7, 0.2, 0.14)
        if k.lod == 0:
            with k.use("gutter"):                                     # rain pipes
                for x in (L * 3.0 / 13, L * 9.0 / 13):
                    slab(k, x, -1.0, 0.12, 0.14, EAVES + 0.6)
    with k.along((20.6, -22.4), (32.0, -23.3)) as L:
        xs = [L * (i + 0.5) / 3 for i in range(3)]
        ops = brown_windows(k, xs, rows)
        sill = ground(20.6 + xs[0], -23.5) + 0.12
        ops[0] = rect(xs[0], sill, 1.5, 3.1 - sill, fill="door")
        with k.use("cream"):
            wall(k, L, EAVES + 2.0, ops, z=-2.0, depth=0.22, glass="panes", door="wood")
        if k.lod < 2:
            with k.use("creamlight"):
                for i in range(4):
                    slab(k, min(max(L * i / 3, 0.45), L - 0.45), 4.8, 0.85, 0.16, EAVES - 5.2)
                slab(k, L / 2, 4.5, L, 0.2, 0.28)
            with k.use("plinth"):
                for a, b in ((0, xs[0] - 0.75), (xs[0] + 0.75, L)):
                    slab(k, (a + b) / 2, -2.0, b - a, 0.1, 2.9)
    with k.along((20.6, -20.5), (20.6, -22.4)) as L, k.use("cream"):
        k.wall(L, EAVES + 2.0, z=-2.0)
    # modern north end: stone below, pale plaster above, slits as windows
    for p, q, n in (((-37.0, -24.6), (-24.2, -22.2), 5), ((-37.0, 9.3), (-37.0, -24.6), 9)):
        with k.along(p, q) as L:
            xs = [L * (i + 0.5) / n for i in range(n)]
            with k.use("modernstone"):
                wall(k, L, 5.0 + 5.0, [rect(x, 1.6, 0.85, 2.2) for x in xs], z=-5.0, depth=0.5, glass="darkpane")
            with k.use("paleplaster"):
                wall(k, L, EAVES - 5.0, [rect(x, 7.0, 0.85, 2.3) for x in xs], z=5.0, depth=0.5, glass="darkpane")
            for x in xs:
                frame(k, rect(x, 7.0, 0.85, 2.3), 0.22, 0.05, "modernstone", edge=False)
    with k.along((-24.2, -22.2), (-24.2, -20.5)) as L, k.use("paleplaster"):
        k.wall(L, EAVES + 3.0, z=-3.0)
    # river side: 22 axes with the arcade and its balcony
    a, b = (35.9, 22.7), (-52.3, 22.7)
    with k.along(a, b) as L:
        n = 22
        xs = [L * (i + 0.5) / n for i in range(n)]
        with k.use("creamlight"):
            wall(k, L, EAVES + 8.0, brown_windows(k, xs, [(0.4, 2.3), (5.0, 2.0), (9.2, 1.8)]), z=-8.0, depth=0.22, glass="panes")
        if k.lod < 2:
            i0, i1 = 3, 17
            x0, x1 = L * i0 / n, L * i1 / n
            with k.use("slabs"):
                k.box(x1 - x0, 3.2, 0.35, (x0 + x1) / 2, -1.6, 3.75, bottom=True)
            with k.use("creamlight"):
                for i in range(i0, i1 + 1):
                    k.box(0.5, 0.5, 3.75 - TERRACE + 0.5, min(max(L * i / n, x0 + 0.3), x1 - 0.3), -2.85, TERRACE - 0.5)
            rail(k, [(x0, 0), (x0, -3.0), (x1, -3.0), (x1, 0)], 1.0, 4.1, post=4.0, w=0.3, mat="creamlight")
    for p, q in (((-52.3, 22.7), (-52.3, 9.3)), ((-52.3, 9.3), (-37.0, 9.3))):
        with k.along(p, q) as L:
            n = max(1, round(L / 3.8))
            with k.use("creamlight"):
                wall(k, L, EAVES + 9.0, brown_windows(k, [L * (i + 0.5) / n for i in range(n)], [(1.5, 1.8), (5.6, 2.0), (9.4, 1.75)]), z=-9.0, depth=0.2, glass="panes")
    # court
    c = [(-24.0, -8.0), (31.1, -8.4), (31.1, 10.2), (-24.0, 10.4)]
    for p, q in zip(c, c[1:] + c[:1]):
        with k.along(q, p) as L:
            n = round(L / 4.0)
            with k.use("creamlight"):
                wall(k, L, EAVES + 1.0, [rect(L * (i + 0.5) / n, z, 1.2, h) for i in range(n) for z, h in rows], z=-1.0, depth=0.18, glass="panes")
    with k.use("slabs"):
        k.flat(c, -0.4)
    eaves(k, [(-24.2, -20.5), (20.6, -20.5)], EAVES); eaves(k, [(20.6, -22.4), (32.0, -23.3)], EAVES); eaves(k, [(-37.0, 9.3), (-37.0, -24.6), (-24.2, -22.2)], EAVES, 0.6)
    eaves(k, [(35.9, 22.7), (-52.3, 22.7), (-52.3, 9.3), (-37.0, 9.3)], EAVES)
    if k.lod < 2:
        eaves(k, c[::-1], EAVES, closed=True)


def wing_roofs(k):
    """Red tiled roofs with chimneys and small dormers."""
    z, h = EAVES + 0.12, 6.4
    with k.use("redtile"):
        o = 0.75
        ya, yb, ym = -20.5 - o, -7.6, -14.0                           # west wing, ridge along x
        slope(k, (-30.6, ya, z), (32.0, ya, z), (32.0, ym, z + h), (-30.6, ym, z + h)); slope(k, (32.0, yb, z), (-30.6, yb, z), (-30.6, ym, z + h), (32.0, ym, z + h))
        k.hip_roof([(19.9, -23.2), (32.0, -24.1), (32.0, -9.0), (19.9, -9.0)], h + 0.5, z) if k.lod < 2 else None
        ya, yb, ym = 10.0, 22.7 + o, 16.4                             # river wing
        slope(k, (-46.0, ya, z), (36.0, ya, z), (36.0, ym, z + h), (-46.0, ym, z + h)); slope(k, (36.0, yb, z), (-46.0, yb, z), (-46.0, ym, z + h), (36.0, ym, z + h))
        slope(k, (-46.0, yb, z), (-52.9, yb, z), (-46.0, ym, z + h), (-46.0, ym, z + h)); slope(k, (-52.9, yb, z), (-52.9, 8.8, z), (-46.0, ym, z + h), (-46.0, ym, z + h)); slope(k, (-52.9, 8.8, z), (-46.0, 8.8, z), (-46.0, ym, z + h), (-46.0, ym, z + h))
        slope(k, (-46.0, 8.8, z), (-37.0, 8.8, z), (-37.0, ym, z + h), (-46.0, ym, z + h))
        xa, xb, xm = -37.5, -23.6, -30.6                              # north wing, ridge along y
        slope(k, (xb, -22.6, z), (xb, 16.4, z), (xm, 16.4, z + h), (xm, -17.0, z + h)); slope(k, (xa, 16.4, z), (xa, -25.2, z), (xm, -17.0, z + h), (xm, 16.4, z + h)); slope(k, (xa, -25.2, z), (xb, -22.6, z), (xm, -17.0, z + h), (xm, -17.0, z + h))
        if k.lod < 2:
            for p, q in (((-30.6, -14.0, z + h), (32.0, -14.0, z + h)), ((-46.0, 16.4, z + h), (36.0, 16.4, z + h)), ((-30.6, -17.0, z + h), (-30.6, 16.4, z + h))):
                k.beam(p, q, 0.32, 0.2)
    with k.use("creamlight"):                                         # open end of the river wing above the lower block
        k.face([(36.0, 10.0, z), (36.0, 23.45, z), (36.0, 16.4, z + 6.35)])
    if k.lod == 2:
        return
    with k.use("stack"):
        for x in (-20.0, -12.5, -5.0, 2.5, 10.0, 17.0):
            k.box(1.6, 0.9, 3.0, x, -15.5, z + 4.5)
        for x in (-38, -26, -14, -2, 10, 22):
            k.box(1.4, 0.9, 2.8, x, 17.6, z + 4.6)
    with k.use("redtile"):
        for x in (-20.0, -12.5, -5.0, 2.5, 10.0, 17.0):
            k.box(1.9, 1.2, 0.22, x, -15.5, z + 7.5, bottom=True)
    for y0, yaw, xs in ((-18.9, 0, [-19.5 + 7.0 * i for i in range(6)]), (21.2, 180, [-40.0 + 6.6 * i for i in range(11)])):
        for x in xs:
            with k.at(x, y0, z + 1.6, yaw):
                with k.use("gutter"):
                    k.box(1.05, 1.9, 0.95, 0, 0.75)
                with k.use("redtile"):
                    k.face([[-0.7, -0.35, 0.95], [0.7, -0.35, 0.95], [0, -0.35, 1.45]]); k.face([[0.7, -0.35, 0.95], [0.7, 2.6, 0.95], [0, 2.6, 1.45], [0, -0.35, 1.45]]); k.face([[-0.7, 2.6, 0.95], [-0.7, -0.35, 0.95], [0, -0.35, 1.45], [0, 2.6, 1.45]])
                with k.use("darkpane"):
                    k.mesh([[-0.35, -0.22, 0.2], [0.35, -0.22, 0.2], [0.35, -0.22, 0.8], [-0.35, -0.22, 0.8]], [[0, 1, 2], [0, 2, 3]], aux=0.6)


    p, q = np.array([-37.5, z]), np.array([-30.6, z + h])               # windows in the roof of the modern north end
    u = (q - p) / np.hypot(*(q - p))
    n = np.array([-u[1], u[0]]) * 0.06
    with k.use("darkpane"):
        for y in (-13.0, -8.5, -4.0, 0.5, 5.0):
            a, b = p + u * 2.4 + n, p + u * 4.2 + n
            k.mesh([[a[0], y + 0.5, a[1]], [a[0], y - 0.5, a[1]], [b[0], y - 0.5, b[1]], [b[0], y + 0.5, b[1]]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [1, 0], [1, 1.8], [0, 1.8]], aux=k.rng.random())


def garden(k):
    """Terrace towards the river with its wall, railing, hedge and round bed."""
    line = [(48.0, 34.0), (34.0, 35.0), (-34.0, 35.0), (-52.0, 33.0), (-52.0, 22.9)]
    stone_wall(k, line, TERRACE + 0.1, lambda x, y: ground(x, y) - 2.0, 1.0, 0.05, mat="masonry", cope="coping", step=9.0)
    with k.use("slabs"):
        k.flat([(-52.0, 22.0), (48.0, 22.0), (48.0, 34.0), (34.0, 35.0), (-34.0, 35.0), (-52.0, 33.0)], TERRACE)
    if k.lod == 2:
        return
    rail(k, [(47.6, 33.6), (34.0, 34.6), (-34.0, 34.6), (-51.6, 32.6), (-51.6, 23.0)], 1.0, TERRACE + 0.3, post=5.0, w=0.32, mat="creamlight")
    n = 28 if k.lod == 0 else 14
    with k.at(-4.0, 29.6, TERRACE):
        for r0, r1, h, m in ((2.0, 4.2, 0.45, "creamlight"), (0.0, 3.9, 0.75, "hedge"), (0.0, 3.2, 0.95, "flowers")):
            with k.use(m):
                k.lathe([(r1, 0), (r1, h), (r0, h)], n)
    for x in (-40, -26, 16, 30):
        with k.at(x, 30.0, TERRACE), k.use("grass"):
            k.box(9.0, 4.5, 0.12); 
            with k.use("hedge"):
                k.box(9.0, 0.7, 0.8, 0, -2.2); k.box(9.0, 0.7, 0.8, 0, 2.2)


def street(k):
    """White stone drums that keep cars off, stone bowls with young trees (photographs 01, 06, 08)."""
    if k.lod == 2:
        return
    for x, y in ((-31.0, -29.0), (-18.0, -26.0), (-8.0, -26.0), (6.5, -26.0), (17.0, -26.0), (28.0, -28.0), (49.8, -29.5)):
        with k.at(x, y, ground(x, y) if x < 33 else -0.02):
            with k.use("creamlight"):
                k.lathe([(0.42, 0), (0.8, 0.45), (0.86, 0.95), (0.72, 0.95), (0.6, 0.8), (0, 0.8)] if k.lod == 0 else [(0.42, 0), (0.84, 0.95), (0, 0.9)], 12)
            if k.lod == 0:
                with k.use("brown"), k.nocollide():
                    k.tube([(0, 0, 0.8), (0.04, 0, 2.6)], 0.05, 4)
                with k.use("leaves"), k.nocollide():
                    k.blobs([(0.05, 0, 3.2, 0.62, 0.6, 0.8), (0.25, 0.2, 4.0, 0.45, 0.45, 0.6), (-0.3, -0.15, 2.7, 0.42, 0.4, 0.4)], 0.2, 0.2, tris=110)
    if k.lod:
        return
    with k.use("creamlight"):
        for x in np.arange(-22, 52, 3.6):
            if not 35 < x < 49:
                k.lathe([(0.3, -0.4), (0.3, 0.55), (0, 0.58)], 9, x, -31.0, ground(x, -31.0))


def lights(k):
    for x in (36, 42, 48):
        spot(k, x, -36, 0.6, 130, (x, -25))
    for x in (-32, -20, -8, 4, 16, 27):
        spot(k, x, -29.5, ground(x, -29) + 0.5, 60, (x, -20))
    for x in (-40, -20, 0, 20):
        spot(k, x, 31.5, TERRACE + 0.5, 60, (x, 22))
    k.lamp(38.6, -27.0, 4.2, 8); k.lamp(45.6, -27.0, 4.2, 8); k.lamp(-3.0, -22.0, 3.4, 8)


def build(k):
    materials(k)
    theatre(k); wings(k); wing_roofs(k); garden(k); street(k); lights(k)


CUT = [[(-23.8, -7.8), (30.9, -8.2), (30.9, 10.0), (-23.8, 10.2)], [(-52.0, 22.9), (35.7, 22.9), (35.9, 25.0), (48.0, 25.0), (48.0, 34.0), (34.0, 35.0), (-34.0, 35.0), (-52.0, 33.0)]]
PADS = [([(44.0, 25.0), (48.0, 25.0), (48.0, 32.5), (44.0, 33.0)], TERRACE - 0.03), ([(33.0, -34.5), (51.5, -34.5), (51.5, -25.0), (33.0, -25.0)], -0.02)]
BOX = (-75, -60, 75, 70)
REPLACES = ["r165909"]


if __name__ == "__main__":
    if not all(Polygon(p).is_valid for p in CUT) or not all(Polygon(p).is_valid for p, _ in PADS):
        raise ValueError("a ground polygon crosses itself")
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], eval(sys.argv[3]), size=eval(sys.argv[4]) if len(sys.argv) > 4 else (480, 320), lod=int(sys.argv[5]) if len(sys.argv) > 5 else 0, night=len(sys.argv) > 6)
        raise SystemExit
    publish("carmelite_monastery", build, E, N, FRONT, ground=GROUND, replaces=REPLACES, cut=CUT, pads=PADS,
            info={"name": "Carmelite Monastery", "hu": "Karmelita kolostor", "year": "1736, theatre 1787, rebuilt 2014-2018", "architect": "Farkas Kempelen; Gábor Zoboki", "text": "Former monastery and Castle Theatre, office of the prime minister."})
