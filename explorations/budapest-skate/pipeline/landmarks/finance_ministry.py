"""Former Ministry of Finance on Szentharomsag ter, now Ministry of the Interior (1901-1904, by Sandor Fellner; first form restored 2019-2025), with the Holy Trinity column before it.

Frame: -y looks to the square (compass 135). z = 0 is the square before the front, 167.3 m above the sea (docs/landmarks.json).
Looked up: outline and the two courtyards (OpenStreetMap), 14.4 m height of the Holy Trinity column (Wikipedia), roofs at 21.5, 24.7 and 28.8 m (laser).
From photographs 01, 03 and 04: axes and storeys of the front, eaves of the wings 20.4 m and attic 22.8 m, corner roofs 27.5 m, middle roof 29.5 m, tips of the flags 40.8 m;
from photograph 07: the side to Hess Andras ter. Guessed: the side to Orszaghaz utca, the back and the courtyards (same storeys, plain windows).

    python landmarks/finance_ministry.py [preview out.png [F01 F04 R07 AIR]]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import export, preview  # noqa: E402
from shared_4 import circle, doorway, facade, finial, foil, gothic_window, lancet, light_weight, on_plane, pairs, parapet, pierced, pinnacle, plane_frame, relief, rim, roof_ring, sheet, slab, spike, spread, string  # noqa: E402

E, N, FRONT, GROUND = -573.73, 501.73, 135.0, 167.3
C, HALF = -1.31, 11.84                               # axis and half width of the middle block
Y0, Y1 = -78.8, -73.9                                # front of the middle block, of the wings
LOW = -1.0
EAVES = 20.4
OUTLINE = [(-26.98, -73.9), (-13.15, -73.9), (-13.15, -78.8), (10.53, -78.8), (10.53, -73.9), (23.8, -74.24), (28.43, -36.54), (29.05, -36.62), (31.85, -14.71), (31.24, -14.64), (33.27, 0.4), (16.3, 6.12), (17.45, 21.71),
           (15.52, 22.78), (17.5, 35.55), (19.68, 34.73), (27.1, 59.23), (39.4, 56.73), (42.08, 77.72), (-36.08, 80.7), (-36.73, 38.91), (-33.3, -2.86)]
COURTS = [[(-15.7, -59.3), (15.7, -59.9), (19.4, -18.4), (-19.6, -18.2)], [(-13.1, 18.4), (1.4, 18.4), (6.0, 53.7), (-13.4, 54.1)]]
CELL = (0.9, 1.0)
box = shapely.box


def materials(k):
    k.material("wall", "#d2c9b5", pattern="ashlar", size=(1.0, 0.46), color2="#aa9f8a", line=0.008, vary=0.10)
    k.material("trim", "#e2dccf", vary=0.06)
    k.material("plinth", "#c3b9a5", pattern="ashlar", size=(1.3, 0.55), color2="#8f8674", line=0.012, vary=0.12)
    k.material("plaster", "#e3d9c0", pattern="ashlar", size=(1.4, 0.5), color2="#cfc4a9", line=0.006, vary=0.05)
    k.material("glass", "#1f2830", rough=0.1, kind="window", pattern="panes", size=(0.55, 0.75), color2="#4d3f33", line=0.05, lit=0.4)
    k.material("inside", "#4d463d", vary=0.08)
    k.material("door", "#3b2a20", rough=0.6, pattern="planks", size=(0.2, 2.6), color2="#1a120d", line=0.015)
    k.material("roof", "#5a2f2b", rough=0.35, pattern="tiles", size=(0.2, 0.17), color2="#472421", vary=0.12)
    k.material("roof_far", "#5f3a35", rough=0.4, pattern="tiles", size=(0.4, 0.34), vary=0.10)
    k.material("roof_band", "#4a2b2b", rough=0.35, pattern="diamond", size=(0.95, 1.05), color2="#33485f", color3="#d6cbae")
    k.material("tile_white", "#ddd3b8", rough=0.3, vary=0.06)
    k.material("tile_gold", "#c99b45", rough=0.3, vary=0.06)
    k.material("tile_green", "#4f7a66", rough=0.3, vary=0.06)
    k.material("orange", "#b4623c", rough=0.7, pattern="tiles", size=(0.22, 0.18), vary=0.12)
    k.material("tin", "#6d6e6e", rough=0.5, metal=0.4, pattern="seams", size=(0.6, 2.0), vary=0.06)
    k.material("brick", "#a4633f", pattern="brick", size=(0.25, 0.075), color2="#c9b79c", line=0.01, vary=0.15)
    k.material("iron", "#2d3230", rough=0.55, metal=0.6)
    k.material("bronze", "#3a332b", rough=0.5, metal=0.6, vary=0.1)
    k.material("gold", "#d3a83f", rough=0.3, metal=1.0)
    k.material("marble", "#cfc9bc", vary=0.16)
    k.material("step", "#b9b2a5", pattern="ashlar", size=(1.4, 0.5), color2="#8a8276", line=0.010, vary=0.12)


# ---- the middle of the front ----
def portals(k):
    """Three round arches on clustered piers; the balcony above them rests on fan-shaped corbels."""
    with k.at(C, Y0):
        n = 6 if k.lod == 0 else 3
        xs = (-4.85, 0, 4.85)
        arches = [lancet(x, 0, 3.1, 5.2, 0.55, n) for x in xs]
        small = [lancet(s * 9.7, 0, 1.7, 2.7, 0.55, n) for s in (-1, 1)]
        eyes = [foil(s * 9.7, 5.4, 0.62, 5, 6) for s in (-1, 1)]
        big = []
        for x in xs:
            big.append(gothic_window(k, x, 8.2, 3.3, 6.0, 3, 0.55, 0.24, 0.72, hood=0.18))
        for s in (-1, 1):
            big.append(gothic_window(k, s * 9.7, 8.3, 1.75, 5.4, 2, 0.5, 0.18, 0.72, hood=0.12))
        loggia = [shapely.union_all([*[Polygon(lancet(x + d, 16.7, 1.55, 3.0, 0.5, n)) for d in (-0.9, 0.9)], box(x - 0.3, 16.7, x + 0.3, 18.9)]) for x in xs]
        with k.use("wall"):
            holes = [Polygon(h).buffer(0) for h in [*arches, *small, *eyes, *[b for b in big if b]]] + loggia
            sheet(k, box(-HALF, LOW, HALF, 20.8).difference(shapely.union_all(holes)))
        with k.use("trim"):
            for a in arches:
                rim(k, a, 0, 1.0)
            for g in loggia:
                rim(k, list(shapely.geometry.polygon.orient(g).exterior.coords)[:-1], 0, 0.5)
            for x in xs:
                k.lathe([(0.2, 16.7), (0.13, 16.95), (0.12, 18.4), (0.22, 18.85)], 8, x, 0.25)
        for s, a in zip((-1, 1), small):
            doorway(k, a, 0.0, 0.4)
        with k.use("trim"):
            for e in eyes:
                rim(k, e, 0, 0.2)
        with k.use("glass"):
            for e in eyes:
                sheet(k, e, 0.2)
        with k.use("inside"):                                       # hall behind the arches, loggia
            for z0, z1, d, w in ((0.02, 5.8, 5.0, 7.6), (16.7, 20.2, 2.6, 7.4)):
                sheet(k, box(-w, z0, w, z1), d); k.flat(box(-w, 0, w, d), z1, up=False); k.flat(box(-w, 0, w, d), z0)
                k.face([(-w, 0, z0), (-w, d, z0), (-w, d, z1), (-w, 0, z1)]); k.face([(w, 0, z0), (w, d, z0), (w, d, z1), (w, 0, z1)][::-1])
        with k.use("door"):
            for x in xs:
                sheet(k, lancet(x, 0.05, 1.9, 3.4, 0.55, 4), 4.95)
        if k.lod < 2:
            with k.use("trim"):                                     # piers and corbels
                for i, x in enumerate((-7.0, -2.42, 2.42, 7.0)):
                    k.lathe([(0.42, 0), (0.42, 0.5), (0.3, 0.7), (0.3, 3.9), (0.42, 4.3), (0.75, 5.3), (1.35, 6.1), (1.5, 6.5)], 10, x, -0.05, crease=30)
                for a, x in zip(arches, xs):
                    if k.lod == 0:
                        relief(k, Polygon(lancet(x, 0, 3.7, 5.5, 0.55, n)).difference(Polygon(a)), 0.14)
        w = 8.1
        with k.use("trim"):
            k.box(2 * w, 1.65, 0.3, 0, -0.8, 6.5, bottom=True)
            string(k, 2 * HALF, 16.0, 0.25, 0.4, -HALF); string(k, 2 * HALF, 20.6, 0.28, 0.45, -HALF); string(k, 2 * HALF, 7.6, 0.1, 0.2, -HALF)
        with k.at(0, -1.5):
            parapet(k, 2 * w - 0.2, 6.8, 1.15, 1.05, 0.2, -w + 0.1, 5)
        for s in (-1, 1):
            with k.at(s * (w - 0.12), -0.75, 0, yaw=90):
                parapet(k, 1.4, 6.8, 1.15, 0.7, 0.2, -0.7, 5)


def screen(k):
    """Attic over the loggia: a terrace behind a row of ogee gables on thin posts, a second pierced parapet above."""
    with k.at(C, Y0):
        w = 7.6
        with k.use("wall"):
            with k.at(0, 1.7):
                sheet(k, box(-w, 20.8, w, 24.2)); k.flat(box(-HALF, -1.7, HALF, 0), 20.8)
        with k.use("glass"):
            if k.lod < 2:
                for x in (-4.85, 0, 4.85):
                    for d in (-0.75, 0, 0.75):
                        with k.at(0, 1.67):
                            sheet(k, lancet(x + d, 21.6, 0.5, 1.5, 0.5, 2))
        if k.lod < 2:
            parapet(k, 2 * w, 20.9, 1.15, 0.95, 0.2, -w, 4)
            n = 12 if k.lod == 0 else 6
            s = 2 * w / n
            with k.use("trim"):
                for i in range(n):
                    x = -w + s * (i + 0.5)
                    hole = lancet(x, 20.6, s - 0.26, 2.7, 0.75, 3)
                    slab(k, Polygon([(x - s / 2, 22.0), (x + s / 2, 22.0), (x + s / 2, 23.0), (x + 0.12, 23.7), (x, 24.3), (x - 0.12, 23.7), (x - s / 2, 23.0)]).difference(Polygon(hole)), -0.1, 0.12)
                for i in range(n + 1):
                    x = -w + s * i
                    k.box(0.2, 0.3, 3.6, x, 0, 20.8, top=False); k.pyramid(box(x - 0.1, -0.15, x + 0.1, 0.15), 0.8, 24.4)
        with k.at(0, 1.5):
            with k.use("trim"):
                k.box(2 * w, 0.6, 0.35, 0, 0.1, 24.0, bottom=True)
            parapet(k, 2 * w, 24.35, 0.95, 0.85, 0.2, -w, 4)


def lattice_spire(k, r, z0, z1, tip):
    """Open stone spire on eight ribs: pierced panels below, ribs that bend together above, crockets on the ribs."""
    rib = lambda t: r * (1 - t ** 2.2 * 0.86)                        # radius at the height t of the vaulted part
    mid = z0 + (z1 - z0) * 0.62
    hw = r * math.tan(math.pi / 8)
    with k.use("trim"):
        if k.lod:
            k.prism(circle(0, 0, r, 8, math.pi / 8), z0, mid, top=False); k.lathe([(rib(t) * 1.02, mid + (z1 - mid) * t) for t in (0, 0.35, 0.7, 1.0)], 10)
        else:
            for _ in k.ring(8, r):
                h = (mid - z0) / 3
                holes = [Polygon(foil(0, z0 + h * (i + 0.5), min(hw, h / 2) * 0.88, 4, 4)) for i in range(3)]
                holes += [Polygon([(-hw * 0.72, z0 + h * i), (0, z0 + h * i - h * 0.2), (hw * 0.72, z0 + h * i), (0, z0 + h * i + h * 0.2)]) for i in (1, 2)]
                panel = box(-hw, z0, hw, mid).difference(shapely.union_all(holes))
                sheet(k, panel); sheet(k, panel, 0.03, back=True)
            ts = np.linspace(0, 1, 7)
            for a in range(8):
                c, s = math.cos(math.radians(22.5 + 45 * a)), math.sin(math.radians(22.5 + 45 * a))
                pts = [(rib(t) * c / 0.924, rib(t) * s / 0.924, mid + (z1 - mid) * t) for t in ts]
                for p, q in zip(pts[:-1], pts[1:]):
                    k.beam(p, q, 0.17, 0.2, caps=False)
                with k.nocollide():
                    for t in np.linspace(0.04, 0.94, 8):
                        spike(k, (rib(t) * c / 0.924, rib(t) * s / 0.924, mid + (z1 - mid) * t), (c, s, 0), 0.26)
                    for z in np.linspace(z0 + 0.3, mid - 0.3, 6):
                        spike(k, (r * c / 0.924, r * s / 0.924, z), (c, s, 0), 0.24)
            for t in (0.0, 0.42, 0.72):
                ring = [(rib(t) * math.cos(math.radians(22.5 + 45 * i)) / 0.924, rib(t) * math.sin(math.radians(22.5 + 45 * i)) / 0.924) for i in range(8)]
                k.sweep([(0, -0.1), (0.1, -0.08), (0.1, 0.08), (0, 0.1)], ring, True, mid + (z1 - mid) * t)
        k.lathe([(0.24, z1 - 0.2), (0.18, z1 + 0.5), (0.34, z1 + 0.8), (0.24, z1 + 1.1), (0.42, z1 + 1.55), (0.42, tip)], 8, crease=30)


def turrets(k):
    """Corner piers of the middle block: a steep gable in front, an eight-sided open spire, a bronze halberdier with a flag."""
    for s in (-1, 1):
        x = C + s * (HALF - 2.13)
        with k.at(x, Y0):
            a = 2.13
            with k.use("wall"):
                slab(k, Polygon([(-a, 18.2), (a, 18.2), (0, 23.6)]), -0.35, 0.4)
                k.box(2 * a, 0.35, 18.2 - 15.5, 0, -0.17, 15.5, bottom=True)
                k.box(3.7, 3.7, 4.2, 0, 2.1, 19.0)
            if k.lod == 0:
                with k.use("trim"):
                    for t in (-1, 1):
                        d = np.array([-t * a, 5.4]) / math.hypot(a, 5.4)
                        nrm = np.array([t * abs(d[1]), abs(d[0])])
                        f, g = np.array([t * a, 18.2]), np.array([0, 23.6])
                        slab(k, Polygon([f, f + nrm * 0.28, g + (0, 0.8), g]).buffer(0), -0.5, 0.45)
                        for i in range(6):
                            p = f + nrm * 0.28 + (g + (0, 0.8) - f - nrm * 0.28) * (i + 0.6) / 6.4
                            spike(k, (p[0], 0, p[1]), (t * 0.8, 0, 0.2), 0.3)
                    finial(k, 0.35, 1.3, 0, 0, 24.2)
                    slab(k, Polygon(lancet(0, 16.9, 1.7, 2.6, 0.75, 4)).difference(Polygon(lancet(0, 17.1, 1.3, 2.1, 0.75, 4))), -0.5, -0.35); k.box(0.8, 0.18, 1.1, 0, -0.42, 17.3)
                    for t in (-0.6, 0.6):
                        k.box(0.55, 0.14, 0.7, t, -0.05, 14.8)
            with k.at(0, 2.1):
                with k.use("trim"):
                    k.prism(circle(0, 0, 1.72, 8, math.pi / 8), 23.2, 25.2, top=False)
                    if k.lod < 2:
                        for _ in k.ring(8, 1.6):
                            slab(k, Polygon([(-0.66, 23.6), (0.66, 23.6), (0.66, 24.8), (0, 26.6), (-0.66, 24.8)]).difference(Polygon(lancet(0, 23.7, 0.6, 1.4, 0.75, 3))), -0.05, 0.2)
                        for sx in (-1, 1):
                            for sy in (-1, 1):
                                pinnacle(k, 0.42, 4.6, sx * 1.7, sy * 1.7, 22.4, 0.45, 4)
                lattice_spire(k, 1.5, 25.0, 32.2, 34.0)
                with k.use("bronze"):
                    k.statue(2.6, "raised", 0, 0, 34.0, tris=480)
                with k.use("iron"), k.nocollide():
                    k.box(0.06, 0.06, 6.7, -0.55, -0.1, 34.0)
                    if k.lod == 0:
                        slab(k, [(-0.52, 40.0), (0.25, 40.15), (0.15, 40.5), (-0.52, 40.6)], -0.12, -0.08)


def crested(k, a, b, h=0.9):
    """Iron cresting on a ridge."""
    if k.lod:
        return
    with k.along(a[:2], b[:2]) as L, k.use("iron"), k.nocollide():
        n = max(2, round(L / 0.55))
        k.box(L, 0.05, 0.06, L / 2, 0, a[2] + 0.1, bottom=True); k.box(L, 0.04, 0.05, L / 2, 0, a[2] + 0.42, bottom=True)
        for i in range(n):
            x = L * (i + 0.5) / n
            for y, f in ((-0.02, 1), (0.02, -1)):
                k.face([(x - 0.03, y, a[2]), (x + 0.03, y, a[2]), (x + 0.15, y, a[2] + h * 0.62), (x, y, a[2] + h), (x - 0.15, y, a[2] + h * 0.62)][::f])


def patterned(k, pts, bands=((0.0, 1.0), (0.55, 0.92))):
    """Dark red roof plane with bands of blue diamonds outlined in white (drawn by the shader) at the given parts of the slope."""
    p = np.asarray(pts, float)
    u, v, n = plane_frame(p)
    lo = p[np.argmin(p @ v)]
    q = np.column_stack([(p - lo) @ u, (p - lo) @ v])
    area = Polygon(q).buffer(0)
    if k.lod == 2:
        return on_plane(k, area, u, v, lo, "roof_far")
    x0, _, x1, H = area.bounds
    a, b = CELL[1] * 1.05, H * 0.56
    m = max(1, int((H - b - 0.3) / 1.05))
    on_plane(k, area.intersection(box(x0, 0, x1, a)), u, v, lo, "roof_band", uv0=(0, 0)); on_plane(k, area.intersection(box(x0, a, x1, b)), u, v, lo, "roof")
    on_plane(k, area.intersection(box(x0, b, x1, b + 1.05 * m)), u, v, lo, "roof_band", uv0=(0, b)); on_plane(k, area.intersection(box(x0, b + 1.05 * m, x1, H + 1)), u, v, lo, "roof")


def middle_roof(k):
    """Steep roof between two stone gables with pinnacles."""
    w, y0, y1, z0, z1 = 7.7, Y0 + 2.2, Y0 + 14.0, 24.4, 29.6
    m = (y0 + y1) / 2
    patterned(k, [(C - w, y0, z0), (C + w, y0, z0), (C + w, m, z1), (C - w, m, z1)]); patterned(k, [(C + w, y1, z0), (C - w, y1, z0), (C - w, m, z1), (C + w, m, z1)])
    crested(k, (C - w, m, z1), (C + w, m, z1), 1.2)
    for s in (-1, 1):
        with k.at(C + s * (w + 0.2), m, 0, yaw=90):
            with k.use("wall"):
                slab(k, Polygon([(y0 - m - 0.3, 19), (y1 - m + 0.3, 19), (y1 - m + 0.3, 25.4), (0.8, 30.6), (-0.8, 30.6), (y0 - m - 0.3, 25.4)]), -0.25, 0.25)
            with k.use("trim"):
                for t, z in ((0, 30.4), (-2.9, 28.2), (2.9, 28.2)):
                    pinnacle(k, 0.6, 3.0, t, 0, z, 0.6, 0)
    if k.lod < 2:
        for x in (-4.6, 0, 4.6):
            with k.at(C + x, y0 + 2.2, z0 + 1.6), k.use("iron"):
                slab(k, Polygon([(-0.45, 0), (0.45, 0), (0.45, 0.8), (0, 1.7), (-0.45, 0.8)]), 0, 1.6)


# ---- wings ----
def front_wing(k, s):
    """Two axes: a narrow one beside the middle and a corner pavilion with a patterned pyramid roof."""
    x0, x1 = (10.53, 23.8) if s > 0 else (-26.98, -13.15)
    L = x1 - x0
    inner, outer = (2.4, 9.1) if s > 0 else (L - 2.4, L - 9.1)
    with k.at(x0, Y1):
        holes = [gothic_window(k, inner, 8.4, 2.5, 5.2, 3, 0.45, 0.2, 0.72, hood=0.12), gothic_window(k, outer, 8.4, 3.2, 5.7, 3, 0.45, 0.24, 0.72, hood=0.12)]
        for z, w, h, xs, g in ((3.4, 1.15, 2.4, pairs([inner, outer], 0.85), 0.5), (16.4, 0.72, 1.9, [inner + d for d in (-1.35, -0.45, 0.45, 1.35)] + [outer + d for d in (-1.1, 0, 1.1)], 0.5), (0.35, 1.9, 1.3, [inner, outer], 0)):
            for x in xs:
                a = lancet(x, z, w, h, g, 4 if k.lod == 0 else 2) if g else [(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h), (x - w / 2, z + h)]
                with k.use("glass"):
                    sheet(k, a, 0.25 if k.lod == 0 else -0.03)
                if k.lod == 0:
                    holes.append(a)
                    with k.use("trim"):
                        rim(k, a, 0, 0.25)
        with k.use("wall"):
            pierced(k, box(0, LOW, L, EAVES), holes)
        with k.use("plinth"):
            k.box(L, 0.2, 2.0 - LOW, L / 2, -0.1, LOW)
        with k.use("trim"):
            string(k, L, 2.0, 0.24, 0.3); string(k, L, 7.4, 0.14, 0.25); string(k, L, 15.6, 0.16, 0.28); string(k, L, EAVES - 0.45, 0.35, 0.5)
        parapet(k, L, EAVES + 0.05, 0.95, 0.95, 0.2, 0, 4)
    # corner pavilion above the parapet
    a, b = (x0 + 5.0, x1 - 0.7) if s > 0 else (x0 + 0.7, x1 - 5.0)
    c, d, y0, y1 = (a + b) / 2, (b - a) / 2, Y1 + 1.0, Y1 + 15.5
    with k.use("wall"):
        k.prism(box(a, y0, b, y1), EAVES, 22.8, top=False)
    with k.use("roof"):
        k.frustum(box(a - 0.5, y0 - 0.5, b + 0.5, y1 + 0.5), 0.5, 0.94, 22.7); k.flat(box(a - 0.5, y0 - 0.5, b + 0.5, y1 + 0.5), 22.7, up=False)
    i = d - 0.4
    ridge = (c, y0 + i + 0.2, 27.6), (c, y1 - i - 0.2, 27.6)
    lo, hi = y0 + 0.3, y1 - 0.3
    patterned(k, [(c - i, lo, 23.1), (c + i, lo, 23.1), ridge[0]]); patterned(k, [(c + i, hi, 23.1), (c - i, hi, 23.1), ridge[1]])
    patterned(k, [(c + i, lo, 23.1), (c + i, hi, 23.1), ridge[1], ridge[0]]); patterned(k, [(c - i, hi, 23.1), (c - i, lo, 23.1), ridge[0], ridge[1]])
    crested(k, *ridge)
    with k.use("iron"):
        for p in ridge:
            k.box(0.1, 0.1, 3.4, *p); finial(k, 0.35, 1.0, p[0], p[1], p[2] + 1.2)
    if k.lod < 2:
        with k.at(c, y0 - 0.25), k.use("trim"):                      # dormer of stone with an ogee gable
            hole = Polygon(lancet(0, 20.7, 0.85, 1.6, 0.5, 4))
            slab(k, Polygon([(-1.0, 20.4), (1.0, 20.4), (1.0, 22.6), (0.35, 23.4), (0, 24.6), (-0.35, 23.4), (-1.0, 22.6)]).difference(hole), 0, 1.4)
            for t in (-1, 1):
                pinnacle(k, 0.28, 2.0, t * 1.05, 0.1, 22.4, 0.4, 0)
        with k.use("glass"), k.at(c, y0 + 0.1):
            sheet(k, lancet(0, 20.7, 0.85, 1.6, 0.5, 4))
    # roof between the pavilion and the middle block
    p, q = (x0, a) if s > 0 else (b, x1)
    patterned(k, [(p, Y1 + 0.6, EAVES + 0.3), (q, Y1 + 0.6, EAVES + 0.3), (q, Y1 + 6.6, 25.7), (p, Y1 + 6.6, 25.7)]); crested(k, (p, Y1 + 6.6, 25.7), (q, Y1 + 6.6, 25.7))


def storeys(L, n, margin=1.6, gothic=False, low=True, ground=(3.4, 2.7)):
    """Rows of windows of the long sides, four storeys and the basement. ground: sill and height of the ground floor."""
    xs = spread(L, n, margin)
    r = [(ground[0], 1.5, ground[1], "a", xs), (16.6, 1.0, 2.1, "r", pairs(xs, 0.75))]
    r += [(8.2, 0.95, 2.5, "a", pairs(xs, 0.72)), (12.0, 2.0, 3.0, "g", xs)] if gothic else [(8.2, 1.3, 2.6, "a", xs), (12.2, 1.25, 2.4, "r", xs)]
    return r + ([(0.5, 1.5, 1.1, "r", xs)] if low else [])


def sides(k):
    e = OUTLINE
    # In the terrain of the game the street on the right side lies up to 1.2 m higher (in reality it is level): no basement there and shorter windows on the ground floor.
    # right side: stone pavilion, set-back part, high part with gables, plain part
    (x0, y0), (x1, y1) = e[5], e[6]
    u = np.array([x1 - x0, y1 - y0]) / math.dist(e[5], e[6])
    p = np.array([x0, y0]) + u * 17
    facade(k, e[5], tuple(p), LOW, EAVES, [(3.4, 0.9, 2.6, "a", pairs([3.2, 8.4, 13.6], 0.65)), (8.4, 2.0, 5.4, "g", [3.2, 8.4, 13.6]), (16.4, 0.75, 1.9, "a", pairs([3.2, 8.4, 13.6], 0.55))], strings=(2.0, 7.4, 15.6, EAVES - 0.4))
    with k.along(e[5], tuple(p)) as L:
        parapet(k, L, EAVES + 0.05, 0.95, 0.85, 0.2, 0, 4)
        with k.use("trim"):
            k.box(4.2, 1.2, 0.3, 8.4, -0.6, 7.4, bottom=True)
        with k.at(0, -1.1):
            parapet(k, 4.2, 7.7, 1.0, 0.8, 0.18, 6.3, 4)
    facade(k, tuple(p), e[6], LOW, 21.0, storeys(math.dist(p, e[6]), 5, low=False, ground=(4.0, 2.4)), "plaster", strings=(2.0, 7.4, 11.6, 16.0, 20.7))
    facade(k, e[7], e[8], LOW, 20.8, storeys(math.dist(e[7], e[8]), 5, 1.2, True, False, (4.7, 1.95)), "plaster", strings=(2.0, 7.4, 11.6, 16.0, 20.4))
    with k.along(e[7], e[8]) as L:                                    # stone gables before the steep roof
        xs = spread(L, 5, 1.2)
        holes = [box(x - 0.45, 21.3, x + 0.45, 22.7) for x in xs]
        pts = [(0, 20.8), (L, 20.8), (L, 22.6)]
        for x in xs[::-1]:
            pts += [(x + 1.0, 22.6), (x + 0.3, 23.6), (x, 25.0), (x - 0.3, 23.6), (x - 1.0, 22.6)]
        with k.use("trim"):
            slab(k, Polygon([*pts, (0, 22.6)]).difference(shapely.union_all(holes)), 0, 0.35)
        with k.use("glass"):
            for h in holes:
                sheet(k, h, 0.2)
    facade(k, e[9], e[10], LOW, 21.0, storeys(math.dist(e[9], e[10]), 4, low=False, ground=(4.9, 1.85)), "plaster", strings=(2.0, 7.4, 11.6, 20.7))
    # left side, back and the inner corner at the neighbouring house
    for i, n in ((21, 14), (20, 9), (19, 9)):
        a, b = e[i], e[(i + 1) % len(e)]
        facade(k, a, b, LOW, 21.0, storeys(math.dist(a, b), n, gothic=i == 21), "plaster", strings=(2.0, 7.4, 11.6, 20.7))
    facade(k, e[18], e[19], LOW, 21.0, storeys(math.dist(e[18], e[19]), 15), "plaster", strings=(2.0, 7.4, 20.7)); facade(k, e[17], e[18], LOW, 21.0, storeys(math.dist(e[17], e[18]), 4), "plaster", strings=(2.0, 7.4, 20.7))
    for i in (6, 8, *range(10, 17)):
        facade(k, e[i], e[i + 1], LOW, 21.0, [], "plaster")
    with k.use("wall"):
        for a, b in (((-13.15, -73.9), (-13.15, -78.8)), ((10.53, -78.8), (10.53, -73.9))):
            with k.along(a, b) as L:
                sheet(k, box(0, LOW, L, 20.85))
    for c in COURTS:
        ring = c[::-1]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            L = math.dist(a, b)
            facade(k, a, b, LOW, 21.0, [(z, 1.2, 2.2, "r", spread(L, max(2, int(L / 4.4)), 1.0)) for z in (3.4, 8.2, 12.2, 16.6)] if k.lod == 0 else [], "plaster", flat=True)
    if k.lod < 2:
        with k.use("plaster"):                                       # staircase behind the main entrance
            k.prism([(C + 4.2 * math.cos(t), -60 + 9.5 * math.sin(t)) for t in np.linspace(0, math.pi, 9)], LOW, 21.0)


def roofs(k):
    plan = Polygon(OUTLINE, COURTS)
    front, high = box(-60, -90, 60, -8), Polygon([(20, -36.4), (40, -36.4), (40, -14.8), (20, -14.8)])
    plan = plan.difference(box(-13.3, -80, 10.6, -64)).difference(box(-27.2, -75, -13, -64)).difference(box(10.4, -75, 25.5, -64))
    roof_ring(k, plan, 21.0, 4.7, 6.0, [("roof", front.difference(high)), ("orange", box(-60, -8, 60, 90))], "tin")
    with k.use("tin"):
        k.flat(box(-26.0, -66.0, 24.0, -60.0), 21.2)
    with k.use("plaster"), k.at(0, -64.0):                            # ends of the side roofs behind the corner pavilions
        sheet(k, [(10.4, 21), (25.1, 21), (19.1, 25.7), (10.4, 25.7)]); sheet(k, [(-27.9, 21), (-13, 21), (-13, 25.7), (-21.9, 25.7)])
    # steep black roof with brick walls at its ends
    (xa, ya), (xb, yb) = OUTLINE[7], OUTLINE[8]
    t = (np.array([xb, yb]) - [xa, ya]) / math.dist((xa, ya), (xb, yb))
    n = np.array([-t[1], t[0]])                                      # into the building
    P = lambda s, d, z: (*(np.array([xa, ya]) + t * s + n * d), z)
    L = math.dist((xa, ya), (xb, yb))
    patterned(k, [P(0, 0.5, 21.2), P(L, 0.5, 21.2), P(L, 6.6, 29.0), P(0, 6.6, 29.0)]); patterned(k, [P(L, 12.7, 21.2), P(0, 12.7, 21.2), P(0, 6.6, 29.0), P(L, 6.6, 29.0)])
    crested(k, P(0, 6.6, 29.0), P(L, 6.6, 29.0))
    for s in (-0.2, L + 0.2):
        with k.at(*P(s, 6.6, 0), yaw=math.degrees(math.atan2(n[1], n[0]))):
            steps = [(-6.6, 23.2), (-5.0, 25.3), (-3.4, 27.3), (-1.8, 29.4)]
            pts = [(-6.6, 20.8), (6.6, 20.8)] + [q for x, z in steps for q in ((-x, z), (-x - 1.0, z + 0.5))] + [q for x, z in steps[::-1] for q in ((x + 1.0, z + 0.5), (x, z))]
            with k.use("brick"):
                slab(k, Polygon(pts).buffer(0), -0.3, 0.3)
            with k.use("trim"):
                for x, z in [(x + 0.4, z) for x, z in steps] + [(-x - 0.4, z) for x, z in steps]:
                    k.box(0.75, 0.75, 1.0, x, 0, z - 0.1, bottom=True); k.pyramid(box(x - 0.4, -0.4, x + 0.4, 0.4), 0.4, z + 0.88)


# ---- Holy Trinity column ----
def trinity_column(k):
    """Plague column of 1713 by Fulop Ungleich and Antal Horger: a three-sided shaft on two pedestals with saints, clouds and a gilded sun on top; 14.4 m."""
    with k.at(-7.0, -106.2, -0.95):
        hexagon = lambda r, a=0.0: circle(0, 0, r, 6, math.pi / 6 + a)
        with k.use("step"):
            for i in range(4):
                k.prism(hexagon(6.6 - 0.42 * i), -0.6 if i == 0 else 0.17 * i, 0.17 * (i + 1))
        z = 0.68
        def body(r0, r1, a, b):
            k.frustum(hexagon(r0), b - a, r1 / r0, a); k.flat(hexagon(r0), a, up=False)
        with k.use("marble"):
            body(3.0, 2.85, z, z + 0.55); body(2.72, 2.66, z + 0.55, z + 2.6); body(2.95, 3.0, z + 2.6, z + 2.85)
            body(2.0, 1.9, z + 2.85, z + 3.1); body(1.75, 1.7, z + 3.1, z + 4.85); body(2.05, 2.1, z + 4.85, z + 5.1)
            body(1.3, 0.92, z + 5.1, z + 11.1); body(1.15, 1.3, z + 11.1, z + 11.5)
            if k.lod < 2:
                for i in range(6):
                    with k.at(yaw=60 * i):
                        if k.lod == 0:                                # the pilasters lean against the shaft; upright ones stand 24 cm away from it at the top, and one looks into a dark gap
                            foot = np.array(box(-0.34, -1.5, 0.34, -1.1).exterior.coords)[:4]
                            top = (foot - (0, -1.3)) * 0.72 + (0, -0.92)
                            foot, top = np.column_stack([foot, [z + 5.1] * 4]), np.column_stack([top, [z + 11.1] * 4])
                            for q in range(4):
                                k.face([foot[q], foot[(q + 1) % 4], top[(q + 1) % 4], top[q]])
                        else:
                            k.frustum(box(-0.34, -1.5, 0.34, -1.1), 6.0, 0.72, z + 5.1)
                    with k.at(yaw=60 * i + 30):
                        k.statue(2.05, ("robe", "standing")[i % 2], 0, -2.35, z + 2.85, tris=380)
                        if i % 2 == 0:
                            k.statue(1.6, "robe", 0, -1.55, z + 5.1, tris=260)
                        k.box(1.3, 0.12, 0.9, 0, -2.42, z + 1.1)
                r = np.random.default_rng(3)
                puffs = [(1.05 * math.cos(t) * q, 1.05 * math.sin(t) * q, h, s, s, s * 0.85) for t, q, h, s in zip(r.uniform(0, 6.28, 16), r.uniform(0.35, 1, 16), r.uniform(11.6, 13.0, 16), r.uniform(0.3, 0.5, 16))]
                k.blobs([(x, y, z + h, a, b, c) for x, y, h, a, b, c in puffs], 0.09, tris=800)
                for i in range(9):                                    # clouds with angels' heads on the shaft
                    a, h = i * 2.4, 5.9 + i * 0.58
                    q = 1.28 - 0.05 * i
                    k.blobs([(q * math.cos(a), q * math.sin(a), z + h, 0.3, 0.3, 0.22), (q * 1.08 * math.cos(a), q * 1.08 * math.sin(a), z + h + 0.24, 0.15, 0.15, 0.17)], 0.08, tris=70)
            else:
                body(1.3, 0.7, z + 11.5, z + 13.0)
        with k.use("gold"):
            k.sphere(0.24, z=z + 13.55, n=8)
            if k.lod == 0:
                with k.nocollide():
                    for i in range(20):
                        a = 2 * math.pi * i / 20
                        k.beam((0.2 * math.cos(a), 0, z + 13.55 + 0.2 * math.sin(a)), (0.75 * math.cos(a), 0, z + 13.55 + 0.75 * math.sin(a)), 0.05, 0.03)
                k.beam((0.5, 0.3, z + 12.4), (0.95, 0.3, z + 13.9), 0.09); k.beam((0.55, 0.3, z + 13.3), (1.1, 0.3, z + 13.12), 0.08)


def lights(k):
    for x in (-24, -10, 6, 21):
        k.flood(x, -90, 0.5, 420)
    for x in (-7.5, 4.9):
        k.flood(x, -83, 23, 60)
    for x, y in ((-14, -112), (0, -112), (-7, -97)):
        k.flood(x, y, 0.4, 70)
    for x in (-4.85, 0, 4.85):
        k.lamp(C + x, Y0 + 1.5, 4.7, 6); k.lamp(C + x, Y0 + 1.4, 19.6, 4)
    k.flood(42, -56, 3.8, 260); k.flood(46, -25, 3.8, 260)


def build(k):
    materials(k)
    portals(k); screen(k); turrets(k); middle_roof(k)
    for s in (-1, 1):
        front_wing(k, s)
    sides(k); roofs(k); trinity_column(k)
    lights(k)


PADS = [([(-27, -88), (19, -88), (19, -72.5), (-27, -72.5)], -0.08), ([(20, -88), (26, -88), (26, -73.5), (20, -73.5)], 0.05), *[(c, 0.0) for c in COURTS]]      # before the portals; the courtyards
VIEWS = {"F01": ((14, -140, 1.7), (-3, -76, 12), 62), "F04": ((24, -118, 1.7), (-3, -78, 13), 68), "R07": ((52, 12, 2.5), (31, -30, 12), 72), "AIR": ((70, -140, 75), (0, -10, 8), 50), "TOP": ((-1, -112, 26), (-1, -76, 22), 45), "TRI": ((6, -122, 1.7), (-7, -106, 6), 60)}

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], [VIEWS[v] for v in sys.argv[3:] or VIEWS], (480, 400))
    else:
        light_weight()
        export("finance_ministry", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r5639456", "w1462554195"], pads=PADS, info={"name": "Ministry of the Interior (former Ministry of Finance)", "local": "Pénzügyminisztérium", "year": 1904, "by": "Sándor Fellner"})
