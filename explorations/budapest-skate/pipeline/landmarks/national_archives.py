"""National Archives of Hungary on Becsi kapu ter (1913-1923, by Samu Pecz), without its lost tower, and the Vienna Gate (1936) beside it.

Frame: -y looks to the square (compass 168). z = 0 is the ground before the front, 162.9 m above the sea; the street falls to -2.5 m at the gate.
Looked up: outlines (OpenStreetMap); roofs at 26.6, 30.4 and 35.0 m (laser).
From photographs 01, 03 and 04: axes and storeys; eaves of the wings 22.6, of the middle 20.8, gables 30, middle gable 26 (heights scaled to the laser points);
roof pattern after photograph 01 and photograph 11 of the Magdalene tower. From photograph 11: gate 9.1 m high, arch 5.8 m wide and 6 m high.
Guessed: the fronts to the courtyards and to the garden (same storeys, plain), thickness of the gate from the map.

    python landmarks/national_archives.py [preview out.png [A01 A03 A02 GATE AIR]]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import export, preview  # noqa: E402
from shared_4 import circle, doorway, facade, finial, foil, gable_coping, lancet, light_weight, on_plane, pairs, pierced, plane_frame, relief, ridge_roll, rim, sheet, slab, spread, string  # noqa: E402

E, N, FRONT, GROUND = -768.52, 786.04, 168.0, 162.9
LOW = -3.2
WING, MAIN = 22.6, 20.8                              # eaves
RIDGE, MID, SIDE, REAR = 34.5, 31.0, 28.6, 26.6      # ridges: wings, high middle part, low side parts, block in the courtyard
Y = -16.75                                           # front wall of the middle part
box = shapely.box
W, A = [(-33.72, -19.86), (-33.66, 19.6)], [(33.66, -20.68), (32.88, 12.28)]


def materials(k):
    k.material("stone", "#a29684", pattern="ashlar", size=(0.85, 0.40), color2="#7f766a", line=0.012, vary=0.24)
    k.material("trim", "#bdb3a1", vary=0.14)
    k.material("plinth", "#a39a8d", pattern="rustic", size=(1.1, 0.5), color2="#6d655a", line=0.03, vary=0.18)
    k.material("brick", "#8e5f4c", pattern="brick", size=(0.27, 0.08), color2="#b39a88", line=0.012, vary=0.26)
    k.material("band", "#c9b8a2", pattern="diamond", size=(0.62, 0.62), color2="#8f4b38", color3="#e2d8c4", line=0.06)
    k.material("dark", "#2f3a34", rough=0.4, pattern="diamond", size=(0.5, 0.3), color2="#d8d2c2", color3="#2f3a34", line=0.12)
    k.material("glass", "#20272c", rough=0.1, kind="window", pattern="panes", size=(0.4, 0.62), color2="#3a2f27", line=0.05, lit=0.35)
    k.material("blind", "#bfb8aa", vary=0.08)
    k.material("inside", "#3b352e", vary=0.1)
    k.material("door", "#4a3222", rough=0.6, pattern="planks", size=(0.18, 2.4), color2="#241810", line=0.015)
    k.material("roof", "#553831", rough=0.38, pattern="tiles", size=(0.21, 0.18), color2="#3f2723", vary=0.20)
    k.material("tile_white", "#cdc1a6", rough=0.3, vary=0.08)
    k.material("tile_gold", "#b98b49", rough=0.3, vary=0.08)
    k.material("tin", "#77777a", rough=0.5, metal=0.4, pattern="seams", size=(0.6, 2.0), vary=0.06)
    k.material("iron", "#2c2e2f", rough=0.5, metal=0.7)
    k.material("lantern", "#fff1d0", rough=0.3, kind="light")
    k.material("gate", "#c0b7a5", pattern="ashlar", size=(1.15, 0.56), color2="#877e6e", line=0.022, vary=0.22)
    k.material("soffit", "#8d6f5e", pattern="brick", size=(0.29, 0.085), color2="#a99687", line=0.012, vary=0.2)


# ---- roofs ----
def tiles(k, pts, period=3.0, high=None):
    """Tiled plane (corners counter-clockwise, eaves first). Below the ridge three zigzag lines of white, yellow and white tiles, from every lower tip a chain of lozenges hangs down.
    high: height of the ridge whose pattern the plane follows, if the plane itself ends lower."""
    p = np.asarray(pts, float)
    u, v, n = plane_frame(p)
    lo = p[np.argmin(p @ v)]
    q = np.column_stack([(p - lo) @ u, (p - lo) @ v])
    area = Polygon(q).buffer(0)
    on_plane(k, area, u, v, lo, "roof")
    if k.lod:
        return
    x0, y0, x1, y1 = area.bounds
    H = y1 if high is None else (high - lo[2]) / v[2]
    safe = area.buffer(-0.12)
    m = max(1, round((x1 - x0) / period))
    s = (x1 - x0) / m
    amp, low = min(3.1, H * 0.25), H * 0.62
    line = [(x0 + s * i / 2, low + amp * (i % 2 == 0)) for i in range(2 * m + 1)]
    with k.nocollide():
        def draw(shape, mat, lift=0.02):
            for g in getattr(shape.intersection(safe), "geoms", [shape.intersection(safe)]):
                if g.geom_type == "Polygon" and g.area > 0.01:
                    on_plane(k, g, u, v, lo, mat, lift)
        for d, mat in ((0.0, "tile_white"), (0.42, "tile_gold"), (0.84, "tile_white"), (1.5, "tile_gold")):
            draw(LineString([(a, b + d) for a, b in line]).buffer(0.13, join_style="mitre", cap_style="flat"), mat)
        draw(box(x0, H - 0.75, x1, H - 0.45), "tile_gold")
        lozenge = lambda x, y, a, b: Polygon([(x - a, y), (x, y - b), (x + a, y), (x, y + b)])
        for i in range(m):
            c = x0 + s * (i + 0.5)
            for y, a, b in ((low - 0.75, 0.42, 0.55), (low - 2.0, 0.26, 0.36), (low - 3.1, 0.22, 0.3), (low - 4.4, 0.2, 0.27)):
                if y > 0.5:
                    draw(lozenge(c, y, a, b), "tile_gold")
            draw(lozenge(c, low - 0.75, 0.2, 0.27), "tile_white", 0.035)
            for y in (low + 0.35, low - 1.4, low - 3.7):
                if y > 0.5:
                    draw(lozenge(c + s / 2, y, 0.2, 0.28), "tile_gold")


def spire(k, x, y, z, h=2.6):
    if k.lod < 2:
        with k.use("iron"):
            k.lathe([(0.2, z - 0.3), (0.12, z + 0.4 * h), (0.24, z + 0.5 * h), (0.09, z + 0.58 * h), (0.16, z + 0.72 * h), (0, z + h)], 6, x, y)


def hipped(k, x0, x1, y0, y1, z, top, over=0.5, period=3.0, north=True):
    """Steep roof with its ridge along y and a hip at each end."""
    x0, x1, y0, y1 = x0 - over, x1 + over, y0 - over, y1 + over
    c, h = (x0 + x1) / 2, (x1 - x0) / 2
    a, b = (c, y0 + h * 0.95, top), (c, y1 - h * 0.95, top)
    P = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    tiles(k, [P[0], P[1], a], period); tiles(k, [P[1], P[2], b, a], period); tiles(k, [P[2], P[3], b], period); tiles(k, [P[3], P[0], a, b], period)
    for p, q in ((P[0], a), (P[1], a), (P[2], b), (P[3], b), (a, b)):
        ridge_roll(k, (p[0], p[1], p[2] + 0.03), (q[0], q[1], q[2] + 0.03), 0.11, "tile_gold")
    spire(k, *a); spire(k, *b)
    with k.use("trim"):
        k.flat([(p[0], p[1]) for p in P], z, up=False)


def skylights(k, x, y0, y1, n, z, s, slope):
    """Row of roof windows; s: direction in which the roof looks along x."""
    if k.lod:
        return
    with k.use("glass"), k.nocollide():
        for y in spread(y1 - y0, n, 0.5):
            a, b = 0.42, 0.75
            dx = math.cos(slope) * b
            dz = math.sin(slope) * b
            f = [(x + s * dx, y0 + y - a * s, z - dz), (x + s * dx, y0 + y + a * s, z - dz), (x - s * dx, y0 + y + a * s, z + dz), (x - s * dx, y0 + y - a * s, z + dz)]
            k.face([(px + s * 0.1, py, pz + 0.08) for px, py, pz in f], uv=np.array([(0, 0), (0.8, 0), (0.8, 1.5), (0, 1.5)]) + 0.02)


# ---- brick fronts of the store wings ----
def store_front(k, p, q, n, top=WING, base=LOW, detail=True):
    """Bays between flat piers: arched windows on the ground, two storeys of tall windows, twin windows under round arches, a row of three small ones."""
    L = math.dist(p, q)
    xs = spread(L, n, 0.35)
    two = pairs(xs, 0.68)
    rows = [(2.4, 0.85, 2.9, "a", two), (6.9, 0.85, 3.3, "r", two), (11.3, 0.85, 3.2, "r", two), (15.6, 0.8, 2.9, "a", two), (20.75, 0.5, 1.15, "r", [x + d for x in xs for d in (-0.72, 0, 0.72)])]
    facade(k, p, q, base, top, rows, "brick", "brick", sills=False, depth=0.28, flat=not detail)
    if k.lod == 2:
        return
    with k.along(p, q):
        with k.use("trim"):
            k.box(L, 0.24, 0.55, L / 2, -0.12, 6.0, bottom=True); k.box(L, 0.2, 0.2, L / 2, -0.1, 1.5, bottom=True)
        with k.use("band"):
            for z in (10.45, 14.75):
                k.box(L, 0.05, 0.62, L / 2, -0.025, z, bottom=True)
        with k.use("dark"):
            k.box(L, 0.08, 0.3, L / 2, -0.04, 19.95, bottom=True); k.box(L, 0.3, 0.25, L / 2, -0.15, top - 0.3, bottom=True)
        with k.use("brick"):
            for i in range(n + 1):
                x = min(max(0.35 + (L - 0.7) * i / n, 0.3), L - 0.3)
                k.box(0.62, 0.22, 10.6, x, -0.11, 6.55); k.box(0.5, 0.12, 2.0, x, -0.06, 20.3, top=False) if k.lod == 0 else None
        if k.lod == 0 and detail:
            w = (L - 0.7) / n - 0.62
            for x in xs:
                ring = Polygon(lancet(x, 17.1, w + 0.5, w / 2 + 0.25, 0.5, 5)).difference(Polygon(lancet(x, 17.0, w, w / 2 + 0.1, 0.5, 5)))
                with k.use("brick"):
                    relief(k, ring, 0.12)
                with k.use("trim"):
                    sheet(k, circle(x, 19.0, 0.2, 8), -0.03)


# ---- front ----
def corner_part(k, x0, x1, y):
    """Outer end of the front: stone pier, brick field with a blind twin window, three small arches under the eaves."""
    L = x1 - x0
    outer = 1 if x0 > 0 else -1
    c = L / 2 - outer * L * 0.16
    with k.at(x0, y):
        f = box(c - 1.35, 6.6, c + 1.35, 19.8)
        blind = [lancet(c + d, 15.2, 0.95, 3.3, 0.5, 4) for d in (-0.6, 0.6)]
        small = [lancet(c + d, 20.3, 0.55, 1.2, 0.5, 3) for d in (-0.8, 0, 0.8)]
        with k.use("stone"):
            sheet(k, box(0, LOW, L, WING).difference(shapely.union_all([f, *[Polygon(s) for s in small]])) if k.lod < 2 else box(0, LOW, L, WING))
        if k.lod == 2:
            return
        with k.use("brick"):
            sheet(k, f.difference(shapely.union_all([Polygon(b) for b in blind])), 0.12); rim(k, list(f.exterior.coords)[:-1][::1 if f.exterior.is_ccw else -1], 0, 0.12)
        with k.use("blind"):
            for b in blind:
                sheet(k, b, 0.3)
        with k.use("inside"):
            for s in small:
                sheet(k, s, 0.4)
        with k.use("trim"):
            for b in blind:
                rim(k, b, 0.12, 0.3)
            for b in small:
                rim(k, b, 0.0, 0.4)
            string(k, L, 6.1, 0.2, 0.45); k.box(3.0, 0.3, 0.2, c, -0.1, 19.95, bottom=True)
        with k.use("dark"):
            k.box(2.7, 0.06, 0.35, c, 0.09, 14.6, bottom=True); k.box(L, 0.3, 0.25, L / 2, -0.15, WING - 0.3, bottom=True)
        with k.use("plinth"):
            k.box(L, 0.18, 1.9 - LOW, L / 2, -0.09, LOW)


def gable_pavilion(k, x0, x1, y):
    """High stone gable: twin windows in three storeys, the upper ones under round arches; four stepped arches in the gable."""
    L = x1 - x0
    c, tip, sh = L / 2, 29.6, 20.6
    axes = (c - 1.75, c + 1.75)
    with k.at(x0, y):
        holes = []
        n = 4 if k.lod == 0 else 2
        cut = lambda g, d, reveal="trim": (doorway(k, g, 0, d, "glass", reveal), holes.append(g))
        if k.lod < 2:
            for x in pairs(axes, 0.82):
                cut(lancet(x, 2.5, 1.0, 2.7, 0.5, n), 0.3, "stone")
                for z, h in ((6.9, 3.3), (10.95, 3.3)):
                    cut(box(x - 0.5, z, x + 0.5, z + h), 0.45, "stone")
            for x in axes:                                           # twin windows below one arch
                arch = Polygon(lancet(x, 15.1, 2.75, 3.95, 0.5, n + 2))
                holes.append(arch)
                twins = [Polygon(lancet(x + d, 15.1, 1.05, 2.9, 0.5, n)) for d in (-0.64, 0.64)]
                with k.use("trim"):
                    rim(k, list(shapely.geometry.polygon.orient(arch).exterior.coords)[:-1], 0, 0.55); sheet(k, arch.difference(shapely.union_all(twins)), 0.55)
                    if k.lod == 0:
                        relief(k, Polygon(lancet(x, 17.3, 3.25, 2.0, 0.5, n + 2)).difference(Polygon(lancet(x, 17.2, 2.75, 1.85, 0.5, n + 2))), 0.12)
                with k.use("glass"):
                    for t in twins:
                        sheet(k, t, 0.57)
            four = [Polygon(lancet(c + d, 20.35, 1.0, h, 0.5, n)) for d, h in ((-2.0, 2.5), (-0.68, 3.9), (0.68, 3.9), (2.0, 2.5))]
            for g in four:
                cut(g, 0.5)
            rosette = Polygon(foil(c, 26.6, 0.62, 4, 6))
            cut(rosette, 0.25)
        with k.use("stone"):
            wall = Polygon([(0, LOW), (L, LOW), (L, sh), (c, tip), (0, sh)])
            sheet(k, wall.difference(shapely.union_all([g if isinstance(g, shapely.Geometry) else Polygon(g) for g in holes])) if holes else wall)
            sheet(k, [(0, MAIN - 0.5), (L, MAIN - 0.5), (L, sh), (c, tip), (0, sh)], 0.6, back=True)
            for s in (0, L):                                         # sides back to the wall behind
                f = [(s, 0, LOW), (s, 5.0, LOW), (s, 5.0, sh), (s, 0, sh)]
                k.face(f if s else f[::-1])
        if k.lod < 2:
            with k.use("trim"):
                string(k, L, 6.1, 0.25, 0.5); string(k, L, 19.7, 0.22, 0.4)
                for x in axes:
                    k.box(3.0, 0.2, 0.3, x, -0.1, 14.6, bottom=True)
                gable_coping(k, L + 0.3, tip - sh, sh, out=0.22, t=0.35, depth=0.65, x=c)
                for s in (0.25, L - 0.25):
                    k.box(0.9, 1.0, 1.3, s, 0.1, sh - 0.5, bottom=True); k.pyramid(box(s - 0.5, -0.45, s + 0.5, 0.65), 0.6, sh + 0.8)
                finial(k, 0.42, 2.2, c, 0.1, tip + 0.35)
                if k.lod == 0:
                    relief(k, Polygon(lancet(c, 21.6, 6.0, 3.9, 0.6, 7)).difference(Polygon(lancet(c, 21.5, 5.4, 3.65, 0.6, 7))), 0.1)
                    for x in (c - 3.35, c, c + 3.35):
                        k.lathe([(0.2, 15.1), (0.13, 15.3), (0.13, 16.9), (0.24, 17.3)], 7, x, -0.1)
            with k.use("plinth"):
                k.box(L, 0.2, 1.9 - LOW, c, -0.1, LOW)
        h = 5.0
        zc = 29.2
        tiles(k, [(L + 0.1, 0.3, sh - 0.1), (L + 0.1, h + 6, sh - 0.1), (c, h + 6, zc), (c, 0.3, zc)], 3.0); tiles(k, [(-0.1, h + 6, sh - 0.1), (-0.1, 0.3, sh - 0.1), (c, 0.3, zc), (c, h + 6, zc)], 3.0)


def main_front(k, x0, x1, n):
    """Middle part between gables: arcade with a balcony, two storeys of wide windows, colonnade gallery, frieze of small arches."""
    L = x1 - x0
    xs = spread(L, n, 0.3)
    s = (L - 0.6) / n
    with k.at(x0, Y):
        holes = []
        m = 4 if k.lod == 0 else 2
        if k.lod < 2:
            for x in xs:
                for z, w, h in ((1.7, 2.3, 2.9), (6.8, 1.65, 3.0), (11.0, 1.65, 3.1)):
                    g = lancet(x, z, w, h, 0.5 if z > 10 or z < 3 else 0.62, m)
                    doorway(k, g, 0, 0.45, "glass", "stone"); holes.append(g)
                g = box(x - s / 2 + 0.16, 15.9, x + s / 2 - 0.16, 18.75)
                doorway(k, g, 0, 0.75, "glass"); holes.append(g)
                if k.lod == 0:                                       # gallery: three trefoil arches on columns
                    w = (s - 0.32) / 3
                    arches = shapely.union_all([Polygon(lancet(x + (i - 1) * w, 15.8, w - 0.24, 2.55, 0.62, 3)) for i in range(3)])
                    with k.use("trim"):
                        slab(k, box(x - s / 2 + 0.16, 17.1, x + s / 2 - 0.16, 18.75).difference(arches), 0.05, 0.3)
                        for i in (-0.5, 0.5):
                            k.lathe([(0.16, 15.9), (0.11, 16.05), (0.11, 16.9), (0.2, 17.12)], 6, x + i * w, 0.17)
        with k.use("stone"):
            pierced(k, box(0, LOW, L, MAIN), [g if isinstance(g, list) else list(g.exterior.coords)[:-1] for g in holes])
        if k.lod == 2:
            return
        with k.use("trim"):
            string(k, L, 15.45, 0.3, 0.4); string(k, L, 10.3, 0.12, 0.25); string(k, L, MAIN - 0.45, 0.45, 0.5)
            if k.lod == 0:
                for i in range(int(L / 0.62)):                        # small arches under the eaves and below the gallery
                    x = 0.31 + i * 0.62
                    for z, h in ((19.3, 0.6), (14.75, 0.65)):
                        k.face([(x - 0.3, -0.14, z + h), (x - 0.3, -0.14, z + 0.25), (x - 0.18, -0.14, z), (x - 0.18, -0.14, z + h)]); k.face([(x + 0.18, -0.14, z), (x + 0.3, -0.14, z + 0.25), (x + 0.3, -0.14, z + h), (x + 0.18, -0.14, z + h)])
                        k.face([(x - 0.18, -0.14, z + h * 0.6), (x + 0.18, -0.14, z + h * 0.6), (x + 0.18, -0.14, z + h), (x - 0.18, -0.14, z + h)]); k.face([(x - 0.3, 0, z + 0.25), (x + 0.3, 0, z + 0.25), (x + 0.3, -0.14, z + 0.25), (x - 0.3, -0.14, z + 0.25)])
        arcade(k, L, xs, s)


def arcade(k, L, xs, s):
    """Round arches on short thick columns before the ground floor, with a balcony on top."""
    d, spring, floor = 2.45, 3.1, 5.55
    m = 6 if k.lod == 0 else 3
    r = s / 2 - 0.28
    with k.at(0, -d):
        g = shapely.union_all([Polygon(lancet(x, spring - 0.01, 2 * r, r + 0.01, 0.5, m)) for x in xs])
        with k.use("trim"):
            slab(k, box(0, spring, L, floor).difference(g), 0, 0.5)
            if k.lod == 0:
                for x in xs:
                    relief(k, Polygon(lancet(x, spring, 2 * r + 0.55, r + 0.28, 0.5, m)).difference(Polygon(lancet(x, spring - 0.1, 2 * r, r + 0.1, 0.5, m))), 0.09)
            for x in [xs[0] - s / 2, *[x + s / 2 for x in xs]]:
                x = min(max(x, 0.35), L - 0.35)
                k.lathe([(0.42, -0.6), (0.42, 0.5), (0.3, 0.62), (0.27, 2.45), (0.34, 2.55), (0.47, 2.95)], 10, x, 0.25, crease=30); k.box(1.0, 0.75, 0.2, x, 0.25, 2.93, bottom=True)
            string(k, L, floor - 0.2, 0.22, 0.35)
            k.flat(box(0, 0.4, L, d), 5.2, up=False)
            if k.lod == 0:
                k.balustrade([(0.1, 0.2), (L - 0.1, 0.2)], 1.05, floor, step=0.42, post=s, w=0.32)
            else:
                k.box(L, 0.3, 1.05, L / 2, 0.2, floor)
        with k.use("plinth"):
            k.flat(box(0, 0, L, d), floor)


def middle_gable(k, x0, x1, y):
    """Gabled middle axis with the porch of the main door."""
    L = x1 - x0
    c, tip, sh = L / 2, 25.9, 20.9
    with k.at(x0, y):
        holes = []
        m = 5 if k.lod == 0 else 3
        if k.lod < 2:
            big = Polygon(lancet(c, 6.8, 4.2, 8.4, 0.5, m + 1))
            holes.append(big)
            with k.use("trim"):
                rim(k, list(shapely.geometry.polygon.orient(big).exterior.coords)[:-1], 0, 0.5)
                win = [Polygon(lancet(c + d, z, 1.05, h, 0.5, 4)) for d in (-1.25, 0, 1.25) for z, h in ((7.0, 2.7), (11.0, 2.9 if d else 3.5))]
                sheet(k, big.difference(shapely.union_all(win)), 0.5)
                if k.lod == 0:
                    relief(k, Polygon(lancet(c, 12.9, 5.0, 2.7, 0.5, 8)).difference(Polygon(lancet(c, 12.8, 4.2, 2.4, 0.5, 8))), 0.14)
            with k.use("glass"):
                for g in win:
                    sheet(k, g, 0.52)
            for d in (-2.0, 0, 2.0):
                g = lancet(c + d, 16.0, 1.45, 2.7, 0.6, 4)
                doorway(k, g, 0, 0.5, "glass"); holes.append(Polygon(g))
            rose = Polygon(circle(c, 22.2, 0.85, 14 if k.lod == 0 else 8))
            doorway(k, rose, 0, 0.3, "stone"); holes.append(rose)
            if k.lod == 0:
                with k.use("trim"):
                    sheet(k, foil(c, 22.2, 0.7, 5, 5), 0.2); relief(k, Polygon(lancet(c, 20.9, 4.6, 3.4, 0.55, 7)).difference(Polygon(lancet(c, 20.8, 4.1, 3.2, 0.55, 7))), 0.1)
        with k.use("stone"):
            wall = Polygon([(0, LOW), (L, LOW), (L, sh), (c, tip), (0, sh)])
            sheet(k, wall.difference(shapely.union_all(holes)) if holes else wall); sheet(k, [(0, sh - 1), (L, sh - 1), (L, sh), (c, tip), (0, sh)], 0.6, back=True)
            for s in (0, L):
                f = [(s, 0, LOW), (s, 1.7, LOW), (s, 1.7, sh), (s, 0, sh)]
                k.face(f if s else f[::-1])
        tiles(k, [(L + 0.1, 0.3, sh), (L + 0.1, 5.5, sh), (c, 5.5, tip - 0.4), (c, 0.3, tip - 0.4)], 9); tiles(k, [(-0.1, 5.5, sh), (-0.1, 0.3, sh), (c, 0.3, tip - 0.4), (c, 5.5, tip - 0.4)], 9)
        if k.lod == 2:
            return
        with k.use("trim"):
            string(k, L, 15.45, 0.25, 0.4); string(k, L, 19.6, 0.3, 0.45)
            gable_coping(k, L + 0.2, tip - sh, sh, out=0.2, t=0.32, depth=0.65, x=c); finial(k, 0.4, 1.9, c, 0.1, tip + 0.3)
            for s in (0.4, L - 0.4):
                k.box(0.9, 0.45, 13.6, s, -0.2, 6.6); k.box(1.0, 1.0, 1.4, s, 0.1, 20.2, bottom=True); k.pyramid(box(s - 0.55, -0.45, s + 0.55, 0.65), 0.7, 21.6)
        # porch
        d = 2.6
        a = Polygon(lancet(c, 0.0, 3.6, 5.0, 0.5, m + 2))
        with k.at(0, -d):
            with k.use("trim"):
                slab(k, Polygon([(c - 2.9, -0.8), (c + 2.9, -0.8), (c + 2.9, 5.2), (c, 7.4), (c - 2.9, 5.2)]).difference(a), 0, 0.7)
                gable_coping(k, 6.0, 2.3, 5.2, out=0.12, t=0.25, depth=0.9, x=c)
                for s in (-1, 1):
                    k.lathe([(0.4, 0), (0.4, 0.6), (0.27, 0.75), (0.27, 2.5), (0.45, 3.1)], 10, c + s * 2.1, -0.15, crease=30)
                    k.box(0.7, d - 0.7, 5.3, c + s * 2.55, 0.7 + (d - 0.7) / 2, -0.8)
            with k.use("tin"):
                k.face([(c, 0.7, 7.4), (c - 3.0, 0.7, 5.2), (c - 3.0, d, 5.2), (c, d, 7.4)][::-1]); k.face([(c, 0.7, 7.4), (c + 3.0, 0.7, 5.2), (c + 3.0, d, 5.2), (c, d, 7.4)])
            with k.use("plinth"):
                k.flat(box(c - 2.9, -0.4, c + 2.9, d), 0.45)
                with k.at(c, -1.4, 0):
                    k.stairs(4.4, 3, 0.15, 0.33)
        with k.use("door"):
            sheet(k, lancet(c, 0.45, 2.5, 4.2, 0.5, 5), -0.05)
        with k.use("inside"):
            sheet(k, box(c - 2.2, 0.4, c + 2.2, 5.6), -0.02)
        k.lamp(c, -1.3, 4.2, 9)
        with k.use("iron"), k.nocollide():
            for s in (-1, 1):
                k.beam((c + s * 3.4, -0.4, 6.9), (c + s * 4.0, -2.6, 9.6), 0.06)


def middle(k):
    main_front(k, -18.45, -2.57, 4); main_front(k, 6.47, 19.73, 4)
    middle_gable(k, -2.57, 6.46, -18.44)
    # roof of the middle part: one plane to the front, higher between two hips
    y0, back = Y - 0.55, 60.0
    m = (SIDE - MAIN) / 4.3
    yr, ym = y0 + 4.75, y0 + 4.75 * (MID - MAIN) / (SIDE - MAIN)
    a, b = -8.5, 11.5
    y_b = -7.9
    for x0, x1 in ((-19.2, a), (b, 20.2)):
        tiles(k, [(x0, y0, MAIN), (x1, y0, MAIN), (x1, yr, SIDE), (x0, yr, SIDE)], high=SIDE); tiles(k, [(x1, y_b, MAIN), (x0, y_b, MAIN), (x0, yr, SIDE), (x1, yr, SIDE)], high=SIDE)
        ridge_roll(k, (x0, yr, SIDE), (x1, yr, SIDE), 0.11, "tile_gold")
    c0, c1 = a + 2.2, b - 2.2
    tiles(k, [(a, y0, MAIN), (b, y0, MAIN), (b, yr, SIDE), (c1, ym, MID), (c0, ym, MID), (a, yr, SIDE)], high=MID)
    ridge_roll(k, (c0, ym, MID), (c1, ym, MID), 0.11, "tile_gold"); ridge_roll(k, (a, yr, SIDE), (c0, ym, MID), 0.11, "tile_gold"); ridge_roll(k, (b, yr, SIDE), (c1, ym, MID), 0.11, "tile_gold")
    yb = y_b + 2.0
    with k.use("trim"):                                              # undersides of the eaves
        k.flat(box(-19.2, y0, 20.2, Y + 0.05), MAIN, up=False); k.flat(box(-19.2, -8.5, 20.2, y_b), MAIN, up=False); k.flat(box(a, y_b, b, yb), MAIN, up=False)
    with k.use("brick"):                                             # ends of the higher roof above the lower ones
        k.face([(a, yb, MAIN), (a, y_b, MAIN), (a, yr, SIDE)]); k.face([(b, y_b, MAIN), (b, yb, MAIN), (b, yr, SIDE)])
    with k.use("roof"):
        k.face([(b, yb, MAIN), (c1, ym, MID), (b, yr, SIDE)]); k.face([(a, yb, MAIN), (a, yr, SIDE), (c0, ym, MID)]); k.face([(b, yb, MAIN), (a, yb, MAIN), (c0, ym, MID), (c1, ym, MID)])
    spire(k, c0, ym, MID); spire(k, c1, ym, MID)
    if k.lod < 2:                                                    # small dormers
        for x in (-16, -12, -8, 8.6, 12.6, 16.6):
            with k.at(x, y0 + 1.15, MAIN + 1.7):
                with k.use("iron"):
                    slab(k, Polygon([(-0.55, 0), (0.55, 0), (0, 1.5)]), 0, 0.95)
                with k.use("inside"):
                    k.face([(-0.3, -0.03, 0.15), (0.3, -0.03, 0.15), (0, -0.03, 1.0)])


def garden_block(k):
    """Block in the courtyard, joined to the middle part by a neck."""
    plain = lambda p, q, n, top=18.4: facade(k, p, q, LOW, top, [(z, 1.3, 2.4, "a" if z > 10 else "r", spread(math.dist(p, q), n, 0.8)) for z in (2.4, 6.9, 11.3, 15.0)] if n else [], "brick", "trim", flat=True, strings=(6.1, 18.0))
    ring = [(8.85, -1.31), (11.73, -1.33), (11.76, 8.4), (-9.87, 8.49), (-9.89, -0.17), (-6.26, -0.18), (-6.29, -8.36)]
    for (p, q), n in zip(zip(ring[:-1], ring[1:]), (0, 3, 7, 3, 0, 2)):
        plain(p, q, n)
    plain((8.83, -7.84), (8.85, -1.31), 2); plain((20.11, -7.89), (8.83, -7.84), 3, MAIN); plain((-6.29, -8.36), (-18.76, -8.31), 4, MAIN)
    x0, x1, y0, y1, z = -10.3, 12.2, -8.0, 8.95, 18.4
    a, b = (1.0, y0 + 2.0, REAR), (1.0, y1 - 7.0, REAR)
    P = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    tiles(k, [P[1], P[2], b, a]); tiles(k, [P[2], P[3], b]); tiles(k, [P[3], P[0], a, b])
    for p, q in ((P[2], b), (P[3], b), (a, b)):
        ridge_roll(k, p, q, 0.11, "tile_gold")
    with k.use("brick"):
        sheet(k, box(-9.9, 18, 11.8, MAIN + 0.1), y0 + 0.05)


def wings(k):
    n_w, n_e = 11, 9
    store_front(k, W[1], W[0], n_w); store_front(k, A[0], A[1], n_e)
    corner_part(k, -33.72, -27.14, -19.86); corner_part(k, 28.03, 33.66, -20.7)
    gable_pavilion(k, -27.15, -18.46, -21.42); gable_pavilion(k, 19.79, 28.03, -21.6)
    # rear ends and sides to the courtyards
    store_front(k, (-18.68, 21.63), (-27.99, 21.66), 3, detail=False); store_front(k, (-28.0, 19.57), W[1], 2, detail=False); store_front(k, (-18.76, -8.31), (-18.68, 21.63), 8, detail=False)
    store_front(k, (30.03, 13.52), (20.17, 13.56), 3, detail=False); store_front(k, (20.17, 13.56), (20.11, -7.89), 6, detail=False)
    with k.use("brick"):
        for p, q in (((-27.99, 21.66), (-28.0, 19.57)), ((32.88, 12.28), (29.94, 12.26)), ((29.94, 12.26), (30.03, 13.52))):
            with k.along(p, q) as L:
                sheet(k, box(0, LOW, L, WING))
        for x0, x1, y in ((-27.14, -18.46, -19.86), (19.79, 28.03, -20.7)):     # upper wall behind the gables
            sheet(k, box(x0, 19, x1, WING), y)
        for x, s in ((-18.46, 1), (19.79, -1)):
            f = [(x, -20.0, MAIN - 1), (x, -8.3, MAIN - 1), (x, -8.3, WING), (x, -20.0, WING)]
            k.face(f[::s])
    hipped(k, -33.72, -18.6, -19.86, 21.6, WING, RIDGE); hipped(k, 19.95, 33.3, -20.7, 13.4, WING, RIDGE - 0.6)
    slope = math.atan2(RIDGE - WING, 8.0)
    skylights(k, -33.3, -16, 18, 14, WING + 1.5, -1, slope); skylights(k, 32.9, -17, 10, 11, WING + 1.5, 1, slope)


# ---- Vienna Gate ----
def vienna_gate(k):
    """Massive arch of rough limestone over the street, two small passages for pedestrians."""
    z = -2.6
    with k.at(45.8, -2.6, -0.4, yaw=3.07):
        w, d, h = 7.93, 2.92, 5.2                                    # half length, half depth, cornice
        a = 5.0
        n = 12 if k.lod == 0 else 6
        arch = Polygon(lancet(0, z - 1.6, 5.8, 7.6, 0.5, n))
        side = [Polygon(lancet(s * 6.05, z - 1.6, 1.35, 5.6, 0.5, 5 if k.lod == 0 else 3)) for s in (-1, 1)]
        eye = Polygon(circle(-7.35, 1.4, 0.27, 10))
        for f in (0, 180):
            with k.at(yaw=f), k.at(0, -d):
                m = shapely.box(-w, z - 1.6, w, 4.3).difference(shapely.union_all([arch, *side]))
                body = shapely.box(-a - 0.15, z - 1.6, a + 0.15, h + 0.2).difference(arch)
                with k.use("gate"):
                    sheet(k, m.difference(shapely.box(-a - 0.15, -9, a + 0.15, 9))); slab(k, body, -0.3, 0.05)
                if k.lod == 0:
                    with k.use("trim"):                              # joints of the wedge stones as low ribs left out: separate blocks round the arch
                        c0 = z - 1.6 + 7.6 - 2.9
                        for i in range(15):
                            t0, t1 = math.pi * (i + 0.04) / 15, math.pi * (i + 0.96) / 15
                            r1 = 4.55 if i % 2 else 4.25
                            pt = lambda r, t: (r * math.cos(t), c0 + r * math.sin(t))
                            g = Polygon([pt(2.92, t0), pt(r1, t0), pt(r1, t1), pt(2.92, t1)]).intersection(shapely.box(-a - 0.1, -9, a + 0.1, h - 0.1))
                            slab(k, g, -0.42, -0.3)
                        for x in np.arange(-a - 0.1, a + 0.2, 0.34):
                            k.box(0.17, 0.16, 0.16, x, -0.42, h - 0.02, bottom=True)
                with k.use("gate"):
                    k.box(2 * a + 1.0, 0.9, 0.42, 0, -0.2, h + 0.14, bottom=True)
        with k.use("gate"):
            k.box(2 * a, 2 * d - 0.7, 1.35, 0, 0, h + 0.5)
            k.flat(box(-w, -d, w, d), 4.3)
            for s in (-1, 1):
                f = [(s * w, -d, z - 1.6), (s * w, d, z - 1.6), (s * w, d, 4.3), (s * w, -d, 4.3)]
                k.face(f[::s]); f = [(s * (a + 0.15), -d, 4.3), (s * (a + 0.15), d, 4.3), (s * (a + 0.15), d, h + 0.5), (s * (a + 0.15), -d, h + 0.5)]; k.face(f[::s])
        with k.use("soffit"):
            for g in (arch, *side):
                rim(k, list(shapely.geometry.polygon.orient(g).exterior.coords)[:-1], -d, d)
        with k.use("trim"):
            for f in (0, 180):
                with k.at(yaw=f), k.at(0, -d - 0.32):
                    k.box(0.9, 0.12, 1.0, 0, 0, h + 0.7, bottom=True)
        with k.use("iron"):
            k.beam((0, 0, 3.4), (0, 0, 2.0), 0.03)
        with k.use("lantern"), k.nocollide():
            k.lathe([(0.12, 1.35), (0.24, 1.9), (0, 2.1)], 6)
        k.lamp(0, 0, 1.6, 18)
        for s in (-1, 1):
            k.lamp(s * 6.05, 0, 0.6, 6)


def lights(k):
    for x in (-23, 2, 24):
        k.flood(x, -29, 0.5, 200)
    for x in (41.5, 50.0):
        k.flood(x, -10.5, -1.6, 90)


def build(k):
    materials(k)
    middle(k); garden_block(k); wings(k); vienna_gate(k); lights(k)


VIEWS = {"A01": ((40, -75, 1.7), (2, -16, 14.5), 62), "A03": ((-62, -38, 2.7), (-32, -8, 14), 62), "A02": ((26, -44, 1.7), (0, -18, 13), 62), "GATE": ((46, -24, -0.6), (45, 0, 2.2), 62), "AIR": ((-60, -80, 75), (0, -2, 14), 48), "BACK": ((40, 70, 60), (0, 0, 14), 48)}

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], [VIEWS[v] for v in sys.argv[3:] or VIEWS], (480, 400))
    else:
        light_weight()
        export("national_archives", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w25540067", "w306002212"], pads=[([(38.3, -7.5), (53.2, -7.5), (53.2, 2.5), (38.3, 2.5)], -3.0)], info={"name": "National Archives of Hungary and Vienna Gate", "local": "Magyar Országos Levéltár, Bécsi kapu", "year": 1923, "by": "Samu Pecz"})
