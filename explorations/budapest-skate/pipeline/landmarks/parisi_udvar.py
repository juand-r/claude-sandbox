"""Parisi Udvar (Paris Court), Budapest (Henrik Schmahl, 1909-1913): house of the Inner City Savings Bank with a glazed shopping passage, today a hotel.

Looked up: outline from OpenStreetMap; towers 40 m (Wikipedia). Measured: photograph 02 (camera fitted on the outline) gives all heights as a share of the towers: balcony over the second floor 11.0 m,
cornice with the green tiles 23.8 m, walls of the attic 27.0 m, top of the round gable 31.8 m, its finial 35 m, tower cornice 33 m. The width of the portal (4.8 m) agrees with the people in photograph 01.
Fields of the long front towards Szabad sajto ut from photographs 04 and 08: end with two flanks and a round gable (portal PARISI UDVAR), field, middle with a round gable, field, corner.
Guessed: the front in Petofi Sandor utca (same system, one gable), the course of the passage (an L from the square to the second portal, with two glass domes), plain back walls.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_g7 as s  # noqa: E402
from shared_lights import lit_windows  # noqa: E402
from kit import rect  # noqa: E402

E, N, FRONT, GROUND = 1100.13, -513.40, 108.7, 105.0
AX = 12.9                                                                 # axis of the narrow front
P0, P1 = (-24.8, 24.3), (5.1, -30.2)                                      # Szabad sajto ut
Q0, Q1 = (20.7, -30.2), (37.8, 1.4)                                       # Petofi Sandor utca
YF = -31.1                                                                # plane of the narrow front
BACK = [Q1, (22.4, 11.7), (1.3, 24.5), (-14.0, 36.2), P0]
B, C, T, FLOOR = 11.0, 23.8, 27.0, 0.12                                   # balcony, main cornice, top of the attic, floor of the passage
D = np.array([5.1 + 24.8, -30.2 - 24.3]); D /= np.linalg.norm(D)          # direction of the long front
IN = np.array([-D[1], D[0]])                                              # into the house
END = np.array(P0) + D * 6.6                                              # second portal
HUB, BEND = np.array([AX, 0.0]), END + IN * 11.0
HUB[1] = BEND[1] + D[1] * (AX - BEND[0]) / D[0]
PATH = [(AX, YF - 0.5), tuple(HUB), tuple(BEND), tuple(END - IN * 0.5)]
HALF = 2.4                                                                # half width of the passage


def materials(k):
    k.material("white", "#cbc8b8", pattern="brick", size=(0.3, 0.085), line=0.008, vary=0.12)
    k.material("terra", "#745c52", pattern="brick", size=(0.3, 0.085), line=0.008, vary=0.16)
    k.material("carved", "#725b50", vary=0.17)                            # pink-brown terracotta mouldings
    k.material("stone", "#8f8076", pattern="ashlar", size=(1.1, 0.55), line=0.012, vary=0.1)
    k.material("glaze", "#6c7350", rough=0.35, vary=0.22)                 # olive green ceramic frames of the windows
    k.material("cast", "#45584c", rough=0.5, metal=0.3, vary=0.12)        # green cast iron of the lower floors
    k.material("mosaic", "#97865f", rough=0.45, pattern="diamond", size=(0.2, 0.2), color2="#7a6a4a", vary=0.12)
    k.material("panel", "#a9786a", rough=0.5, vary=0.1)
    k.material("gold", "#ab8747", rough=0.4, metal=0.6, vary=0.15)
    k.material("relief", "#cdc4b4", vary=0.1)
    k.material("glass", "#2a3438", rough=0.1, kind="window", pattern="panes", size=(0.55, 1.6), color2="#5c5340", line=0.06, lit=0.45)
    k.material("shop", "#262a2b", rough=0.1, kind="window", pattern="panes", size=(1.3, 2.9), color2="#2f3a33", line=0.07, lit=0.85)
    k.material("sign", "#24211f", rough=0.5)
    k.material("face", "#e4e2d8", kind="light", lit=0.25)
    k.material("tiles", "#6f7d4e", rough=0.4, pattern="tiles", size=(0.3, 0.4), vary=0.16)
    k.material("zinc", "#777c78", rough=0.6, metal=0.2, pattern="seams", size=(0.6, 2.6), vary=0.08)
    k.material("floor", "#a5927a", pattern="paving", size=(0.6, 0.6), color2="#6f5a4d", line=0.02, vary=0.12)
    k.material("vault", "#8fa0a2", rough=0.15, kind="window", pattern="panes", size=(0.6, 0.6), color2="#4b4032", line=0.07, lit=0.35)
    k.material("plaster", "#b5ab98", vary=0.08)
    k.material("lamp", "#ffdfa0", kind="light", lit=1.0)
    k.material("rails", "#2e3a34", pattern="lattice", size=(0.16, 100.0), line=0.03)


W, PITCH = 0.98, 1.3                                                      # clear width of a light, distance of two lights


def lights(x, n, z, h, w=W, seg=6):
    return [s.headed(x + PITCH * (i - (n - 1) / 2), z, w, h - w / 2, w / 2, seg) for i in range(n)]


def cluster(k, x, n, busts=True, d=0.12):
    """Two storeys of n arched windows in one green frame with golden busts between them, and the row of the fourth floor above."""
    if k.lod == 2:
        with k.use("glass"):
            for z0, z1 in ((11.3, 13.5), (14.9, 17.3), (19.0, 21.3)):
                s.plane(k, s.box(x - PITCH * n / 2 + 0.1, z0, x + PITCH * n / 2 - 0.1, z1), -0.06)
        return
    half = PITCH * (n - 1) / 2 + W / 2
    seg = 6 if k.lod == 0 else 3
    outer = shapely.unary_union([s.box(x - half - 0.24, 11.0, x + half + 0.24, 16.8)] + [q.buffer(0.24, join_style="mitre") for q in lights(x, n, 15.0, 2.35, seg=seg)])
    low, up, top = lights(x, n, 11.35, 2.25, seg=seg), lights(x, n, 15.0, 2.35, seg=seg), lights(x, n, 19.0, 2.3, seg=seg)
    with k.use("glaze"):
        s.relief(k, outer.difference(shapely.unary_union(low + up + [s.box(x - half, 13.85, x + half, 14.8)])), d)
        s.relief(k, shapely.unary_union([q.buffer(0.24, join_style="mitre") for q in top]).difference(shapely.unary_union(top)).difference(s.box(-99, 0, 999, 19.0)), d)
    with k.use("gold"):
        s.plane(k, s.box(x - half, 13.85, x + half, 14.8), -0.03)
        if k.lod == 0 and busts:
            for i in range(n):
                k.blobs([(x + PITCH * (i - (n - 1) / 2), -0.12, 14.2, 0.27, 0.22, 0.25), (x + PITCH * (i - (n - 1) / 2), -0.25, 14.55, 0.13, 0.14, 0.17)], 0.11, tris=60)
    with k.use("carved"):
        s.ledge(k, x - half - 0.35, x + half + 0.35, 18.8, 0.2, 0.2)


def openings(x, n, seg):
    return [(q, "window") for q in lights(x, n, 11.35, 2.25, seg=seg) + lights(x, n, 15.0, 2.35, seg=seg) + lights(x, n, 19.0, 2.3, seg=seg)]


def upper(k, x0, x1, groups, mat="white", d=0.0):
    """Wall between balcony and cornice; groups: [(axis, number of lights), ...]."""
    seg = 6 if k.lod == 0 else 3
    with k.at(0, -d):
        with k.use(mat):
            if k.lod == 2:
                s.plane(k, s.box(x0, B, x1, C))
            else:
                s.wall(k, x1 - x0, C - B, [o for x, n in groups for o in openings(x, n, seg)], depth=0.3, x=x0, z=B)
                if d:
                    for x, q in ((x0, -1), (x1, 1)):
                        p = [[x, 0, B], [x, d, B], [x, d, C], [x, 0, C]]
                        k.face(p if q > 0 else p[::-1])
        for x, n in groups:
            cluster(k, x, n)


def lower(k, x0, x1, bays, d=0.0):
    """Three lower storeys: shops, then two rows of cast iron windows between mosaic pillars; bays: axes of the pillars."""
    if k.lod == 2:
        with k.use("stone"):
            s.plane(k, s.box(x0, 0, x1, 4.0))
        with k.use("cast"):
            s.plane(k, s.box(x0, 4.0, x1, B))
        with k.use("glass"):
            for a, b in zip(bays[:-1], bays[1:]):
                s.plane(k, s.box(a + 0.5, 4.3, b - 0.5, 7.0), -0.06); s.plane(k, s.box(a + 0.5, 7.8, b - 0.5, 10.0), -0.06)
        with k.use("shop"):
            for a, b in zip(bays[:-1], bays[1:]):
                s.plane(k, s.box(a + 0.5, 0.4, b - 0.5, 3.1), -0.06)
        return
    seg = 6 if k.lod == 0 else 3
    shops, mid, top, frames = [], [], [], []
    for a, b in zip(bays[:-1], bays[1:]):
        L = b - a - 0.7
        shops.append(rect((a + b) / 2, 0.35, L, 2.75))
        n = max(2, round(L / 1.35))
        w = L / n
        for i in range(n):
            q = a + 0.35 + w * (i + 0.5)
            mid.append(rect(q, 4.35, w - 0.16, 1.85)); mid.append((s.headed(q, 6.3, w - 0.2, 0.35, 0.35, seg), "window"))
            top.append((s.headed(q, 7.85, w - 0.2, 1.75, (w - 0.2) / 2, seg), "window"))
    with k.use("stone"):
        s.wall(k, x1 - x0, 4.0, shops, depth=0.3, x=x0, glass="shop")
    with k.use("cast"):
        s.wall(k, x1 - x0, 6.3, mid + top, depth=0.22, x=x0, z=4.0)
        s.ledge(k, x0, x1, 7.05, 0.12, 0.14, ends=False); s.ledge(k, x0, x1, 7.62, 0.12, 0.14, ends=False); s.ledge(k, x0, x1, 3.95, 0.14, 0.2, ends=False)
    with k.use("sign"):
        s.band(k, x0, x1, 3.2, 3.9, "sign", d=0.08)
    s.band(k, x0, x1, 7.17, 7.62, "panel", d=0.05)
    with k.use("mosaic"):
        for q in bays:
            q = min(max(q, x0 + 0.3), x1 - 0.3)
            s.relief(k, s.box(q - 0.28, 4.1, q + 0.28, 10.2), 0.12)
    if k.lod == 0:
        with k.use("rails"):                                             # iron railings before the windows
            for a, b in zip(bays[:-1], bays[1:]):
                for z in (4.35, 7.85):
                    s.plane(k, s.box(a + 0.35, z, b - 0.35, z + 0.75), -0.2); s.plane(k, s.box(a + 0.35, z, b - 0.35, z + 0.75), -0.18, back=True)


def balcony(k, path):
    """Terracotta cornice on consoles with the red and white railing."""
    with k.use("carved"):
        k.sweep([(0, -0.75), (0.12, -0.7), (0.14, -0.45), (0.7, -0.38), (0.78, -0.12), (0.82, 0.0), (0, 0.02)] if k.lod < 2 else [(0, -0.7), (0.8, -0.1), (0.8, 0), (0, 0)], path, z=B)
        if k.lod < 2:
            for a, b in zip(path[:-1], path[1:]):
                with k.along(a, b, B) as L:
                    if k.lod == 0:
                        m = max(1, round(L / 1.35))
                        for i in range(m):
                            x = L * (i + 0.5) / m
                            s.relief(k, s.box(x - 0.13, -0.95, x + 0.13, -0.38), 0.55)
        off = LineString(path).parallel_offset(0.62, "right", join_style="mitre") 
        pts = list(off.coords)
        if np.hypot(*(np.array(pts[0]) - path[0])) > np.hypot(*(np.array(pts[-1]) - path[0])):
            pts = pts[::-1]
        if k.lod == 0:
            for a, b in zip(pts[:-1], pts[1:]):
                with k.along(a, b, B) as L:
                    if L < 0.3:
                        continue
                    k.box(L, 0.2, 0.12, L / 2, 0, 0); k.box(L, 0.24, 0.13, L / 2, 0, 0.8, bottom=True)
                    m = max(1, round(L / 1.5))
                    for i in range(m + 1):
                        k.box(0.22, 0.24, 0.95, L * i / m)
                    with k.use("relief"):                                 # small columns of light stone
                        for i in range(m):
                            for j in range(4):
                                x = L * (i + (j + 0.7) / 4.4) / m
                                k.box(0.11, 0.09, 0.68, x, 0, 0.12, top=False)
        elif k.lod == 1:
            with k.use("relief"):
                for a, b in zip(pts[:-1], pts[1:]):
                    with k.along(a, b, B) as L:
                        k.box(L, 0.15, 0.93, L / 2)


def cornice(k, path):
    """Main cornice: row of small pointed arches, dark mouldings and a skirt of green tiles."""
    with k.use("carved"):
        k.sweep([(0, -1.0), (0.2, -0.95), (0.22, -0.65), (0.4, -0.6), (0.44, -0.4), (0.8, -0.34), (0.85, -0.05), (0.8, 0.0)] if k.lod < 2 else [(0, -1.0), (0.8, -0.3), (0.8, 0)], path, z=C)
        if k.lod == 0:
            for a, b in zip(path[:-1], path[1:]):
                with k.along(a, b) as L:
                    m = max(1, round(L / 0.62))
                    shape = Polygon([(0.0, 0.3), (0.0, 0.95), (0.62, 0.95), (0.62, 0.3), (0.53, 0.3), (0.5, 0.62), (0.31, 0.84), (0.12, 0.62), (0.09, 0.3)])
                    for i in range(m):
                        s.relief(k, shapely.affinity.translate(shapely.affinity.scale(shape, L / m / 0.62, 1, origin=(0, 0)), L * i / m, C - 1.98), 0.1)
    with k.use("tiles"):
        k.sweep([(0.85, 0.0), (0.0, 0.42)], path, z=C, caps=False)


def pinnacle(k, x, y, z, h, r=0.32):
    """Brick pier that ends in a slender turned finial."""
    if k.lod == 2:
        return
    with k.use("carved"):
        if k.lod == 1:
            k.lathe([(r, z), (r, z + h * 0.55), (r * 0.5, z + h * 0.6), (r * 0.6, z + h * 0.92), (0, z + h)], 5, x, y)
            return
        k.lathe([(r, z), (r, z + h * 0.42), (r * 1.35, z + h * 0.46), (r * 0.85, z + h * 0.52), (r * 0.72, z + h * 0.62), (r * 1.15, z + h * 0.65), (r * 0.55, z + h * 0.7), (r * 0.42, z + h * 0.84), (r * 0.85, z + h * 0.88), (r * 0.7, z + h * 0.93), (0, z + h)], 6, x, y, crease=50)


def strip(k, x, w=1.0, d=0.3, tip=True):
    """Reddish brick pilaster through all upper floors."""
    with k.use("terra"):
        s.g8.block(k, x - w / 2, x + w / 2, B, C, d)
        if k.lod == 0:
            for q in (-0.28, 0.28):
                s.g8.block(k, x + q * w - 0.09, x + q * w + 0.09, B + 1.2, C - 1.2, 0.1, y=-d)
            with k.use("carved"):
                s.relief(k, s.box(x - w / 2 - 0.06, B + 2.6, x + w / 2 + 0.06, B + 3.0), 0.12, y=-d)
                s.relief(k, Polygon([(x - w / 2, B + 3.0), (x + w / 2, B + 3.0), (x, B + 4.0)]), 0.1, y=-d)
    if tip:
        pinnacle(k, x, 0.1, C, 6.0)


def attic(k, x0, x1, groups):
    """Set-back top storey with windows between brick piers."""
    if k.lod == 2:
        with k.use("white"):
            s.plane(k, s.box(x0, C, x1, T), 0.1)
        return
    seg = 6 if k.lod == 0 else 3
    ops = [(q, "window") for x, n in groups for q in lights(x, n, C + 0.45, 1.75, w=0.85, seg=seg)]
    with k.at(0, 0.1):
        with k.use("white"):
            s.wall(k, x1 - x0, T - C, ops, depth=0.25, x=x0, z=C)
        with k.use("glaze"):
            if k.lod == 0:
                s.relief(k, shapely.unary_union([q.buffer(0.18, join_style="mitre") for q, _ in ops]).difference(shapely.unary_union([q for q, _ in ops])).difference(s.box(-99, 0, 999, C + 0.4)), 0.1)
        with k.use("carved"):
            s.ledge(k, x0, x1, T - 0.32, 0.32, 0.22)
        with k.use("zinc"):
            k.face([[x0, 0, T], [x1, 0, T], [x1, 6.0, T + 0.4], [x0, 6.0, T + 0.4]])
            for x, q in ((x0, -1), (x1, 1)):
                p = [[x, 0, C], [x, 6.0, C], [x, 6.0, T + 0.4], [x, 0, T]]
                k.face(p if q > 0 else p[::-1])
            k.face([[x1, 6.0, C], [x0, 6.0, C], [x0, 6.0, T + 0.4], [x1, 6.0, T + 0.4]])


def gallery(k, x0, x1):
    """Open brick arcade as a railing over the long fields, with two small gables (photograph 08)."""
    if k.lod == 2:
        return
    h = 1.75
    with k.at(0, 0.1), k.use("terra"):
        m = max(1, round((x1 - x0) / 0.62))
        w = (x1 - x0) / m
        if k.lod == 0:
            holes = shapely.unary_union([s.headed(x0 + w * (i + 0.5), C + 0.35, w - 0.2, 0.75, 0.2, 3) for i in range(m)])
            body = s.box(x0, C, x1, C + h).difference(holes)
            s.relief(k, body, 0.3, y=0.3); s.plane(k, body, 0.3, back=True)
        else:
            s.plane(k, s.box(x0, C, x1, C + h), 0); s.plane(k, s.box(x0, C, x1, C + h), 0.3, back=True)
        with k.use("carved"):
            s.ledge(k, x0, x1, C + h - 0.12, 0.2, 0.42, y=0.36)
            for q in (0.28, 0.72):
                x = x0 + (x1 - x0) * q
                g = Polygon([(x - 0.65, C), (x + 0.65, C), (x + 0.65, C + 1.9), (x + 0.3, C + 2.4), (x, C + 3.0), (x - 0.3, C + 2.4), (x - 0.65, C + 1.9)])
                s.relief(k, g, 0.2); s.plane(k, g, 0.3, back=True)
                if k.lod == 0:
                    with k.use("relief"):
                        s.plane(k, s.headed(x, C + 0.9, 0.7, 0.7, 0.35, 5), -0.22)


def round_gable(k, x, clock=False, r=2.35, y=0.0):
    """Horseshoe gable with a white relief (or the clock), an ogee tip and a tall finial; its springing is at the top of the attic."""
    zs = T + 0.9
    n = 15 if k.lod == 0 else 7
    t = np.linspace(0, math.pi, n)
    if k.lod == 2:
        with k.use("terra"):
            g = Polygon([(x + 3.0, C), (x + 3.0, zs), (x, zs + 4.0), (x - 3.0, zs), (x - 3.0, C)])
            s.plane(k, g, y - 0.1); s.plane(k, g, y + 1.0, back=True)
        return
    inner = Polygon([(x - r, T + 0.1), (x + r, T + 0.1)] + [(x + r * math.cos(u), zs + r * math.sin(u)) for u in t])
    R = r + 0.62
    ogee = [(x + R * math.cos(u), zs + R * math.sin(u) + (0.0 if abs(u - math.pi / 2) > 0.55 else 1.15 * (1 - abs(u - math.pi / 2) / 0.55) ** 1.4)) for u in t]
    outer = Polygon([(x - R, T - 0.3), (x + R, T - 0.3)] + ogee).buffer(0)
    with k.use("carved"):
        s.relief(k, outer.difference(inner), 0.45, y=y)
        s.plane(k, outer, y + 0.8, back=True)
        xy = np.array(shapely.geometry.polygon.orient(outer).exterior.coords)
        for p, q in zip(xy[:-1], xy[1:]):
            if max(p[1], q[1]) > T:
                k.face([[p[0], y, p[1]], [p[0], y + 0.8, p[1]], [q[0], y + 0.8, q[1]], [q[0], y, q[1]]])
        pinnacle(k, x, y + 0.2, zs + R + 0.6, 3.1, 0.36)
        if k.lod == 0:
            for i in range(1, n - 1):                                     # crockets along the edge
                if abs(i - (n - 1) / 2) > 1:
                    px, pz = ogee[i]
                    k.box(0.24, 0.3, 0.3, px, y + 0.1, pz - 0.02)
    with k.use("relief"):
        s.plane(k, inner, y - 0.05)
        if k.lod == 0 and not clock:
            k.blobs([(x, y - 0.08, zs + 0.9, 0.35, 0.14, 0.6), (x + 0.1, y - 0.1, zs + 1.65, 0.16, 0.12, 0.18), (x - 1.1, y - 0.08, zs + 0.1, 0.4, 0.14, 0.45), (x - 1.0, y - 0.1, zs + 0.65, 0.15, 0.12, 0.17), (x + 1.1, y - 0.08, zs + 0.15, 0.35, 0.14, 0.55), (x + 1.05, y - 0.1, zs + 0.8, 0.15, 0.12, 0.17),
                     (x + 1.7, y - 0.08, zs - 0.2, 0.3, 0.12, 0.35), (x - 1.7, y - 0.08, zs - 0.25, 0.3, 0.12, 0.3)], 0.1, tris=420)
    if clock:
        with k.use("carved"):
            s.relief(k, s.circle(x, zs + 0.75, 1.12, 20).difference(s.circle(x, zs + 0.75, 0.9, 20)), 0.18, y=y - 0.05)
        with k.use("face"):
            s.plane(k, s.circle(x, zs + 0.75, 0.9, 20), y - 0.1)
        if k.lod == 0:
            with k.use("sign"):
                for i in range(12):
                    u = math.radians(30 * i)
                    k.beam((x + 0.62 * math.sin(u), y - 0.12, zs + 0.75 + 0.62 * math.cos(u)), (x + 0.8 * math.sin(u), y - 0.12, zs + 0.75 + 0.8 * math.cos(u)), 0.07, 0.02, up=(0, 1, 0))
                for a, l_, w in ((-125, 0.45, 0.08), (75, 0.72, 0.05)):
                    u = math.radians(a)
                    k.beam((x, y - 0.13, zs + 0.75), (x + l_ * math.sin(u), y - 0.13, zs + 0.75 + l_ * math.cos(u)), w, 0.02, up=(0, 1, 0))


def portal(k, x, w=6.6, letters="MCMIX"):
    """Great arch with tracery over a row of four hanging small arches; the passage begins behind it."""
    seg = 14 if k.lod == 0 else 7
    if k.lod == 2:
        with k.use("terra"):
            s.plane(k, s.box(x - w / 2, 0, x + w / 2, B).difference(s.box(x - HALF, 0, x + HALF, 5.6)), -0.3)
        return
    d = 0.55
    whole = s.headed(x, 0, 2 * HALF, 6.3, 2.25, seg)
    with k.at(0, -d):
        with k.use("terra"):
            s.wall(k, w, B - 0.7, [(whole, "open")], depth=0.7, x=x - w / 2)
            for q, a in ((-1, x - w / 2), (1, x + w / 2)):
                p = [[a, 0, 0], [a, d, 0], [a, d, B], [a, 0, B]]
                k.face(p if q > 0 else p[::-1])
        with k.use("carved"):
            t = np.linspace(0, math.pi, seg + 1)
            ring = s.headed(x, 5.8, 2 * HALF + 0.7, 0.5, 2.6, seg).union(Polygon([(x - 0.9, 8.6), (x + 0.9, 8.6), (x, 10.1)])).difference(whole)
            s.relief(k, ring, 0.16)
            for q in (-1, 1):
                for a in (HALF + 0.25,):
                    k.lathe([(0.2, 0.0), (0.2, 0.7), (0.13, 0.8), (0.13, 5.4), (0.22, 5.8)], 8 if k.lod == 0 else 5, x + q * a, -0.1)
                s.relief(k, s.box(x + q * (w / 2 - 0.48) - 0.45, 6.6, x + q * (w / 2 - 0.48) + 0.45, 7.3), 0.45)
                s.relief(k, Polygon([(x + q * (w / 2 - 0.48) - 0.4, 6.6), (x + q * (w / 2 - 0.48) + 0.4, 6.6), (x + q * (w / 2 - 0.48), 5.6)]), 0.3)
                s.relief(k, s.box(x + q * (w / 2 - 0.48) - 0.45, 9.4, x + q * (w / 2 - 0.48) + 0.45, B - 0.5), 0.4)
                if k.lod == 0:
                    with k.use("relief"):
                        for v in (-0.26, 0.26):
                            k.lathe([(0.11, 7.3), (0.11, 7.45), (0.075, 7.55), (0.07, 9.1), (0.13, 9.4)], 6, x + q * (w / 2 - 0.48) + v, -0.24)
        # tracery, sign and hanging arches, 0.6 m inside
        with k.at(0, 0.6):
            head = whole.intersection(s.box(x - 9, 6.0, x + 9, 20))
            with k.use("cast"):
                holes = shapely.unary_union([s.circle(x + 1.55 * math.cos(u), 6.45 + 1.45 * math.sin(u), 0.4, 6, turn=u) for u in np.linspace(0.35, math.pi - 0.35, 5)] + [s.circle(x + 0.85 * math.cos(u), 7.0 + 0.35 * math.sin(u), 0.24, 6) for u in (0, math.pi / 2, math.pi)])
                s.relief(k, head.difference(holes) if k.lod == 0 else head, 0.12)
                s.plane(k, head, 0.1, back=True)
            with k.use("glass"):
                s.plane(k, holes, 0.02)
            with k.use("mosaic"):
                s.relief(k, s.headed(x, 6.02, 2.5, 0.35, 0.3, 6), 0.14)
                s.relief(k, s.box(x - HALF, 5.35, x + HALF, 6.0), 0.1)
            with k.use("sign"):
                if k.lod == 0:
                    for shp in s.g8.letters(letters, 0.4 if len(letters) < 7 else 0.36):
                        s.plane(k, shapely.affinity.translate(shp, x, 6.1 if len(letters) < 7 else 5.5), -0.16 if len(letters) < 7 else -0.12)
            with k.use("carved"):
                p = 2 * HALF / 4
                arches = shapely.unary_union([s.headed(x - HALF + p * (i + 0.5), 0, p - 0.24, 4.25, 0.45, 6 if k.lod == 0 else 3) for i in range(4)])
                body = s.box(x - HALF, 4.1, x + HALF, 5.35).difference(arches)
                s.relief(k, body, 0.22)
                s.plane(k, body, 0.02, back=True)
                if k.lod == 0:
                    for i in range(1, 4):
                        k.lathe([(0.0, 3.6), (0.1, 3.72), (0.16, 3.95), (0.17, 4.12)], 6, x - HALF + p * i, -0.1)
            if k.lod == 0:
                with k.use("lamp"):
                    k.sphere(0.24, x, 0.9, 4.6, 8)
    k.lamp(x, 0.6, 3.6, 40)


def tower(k, x, y):
    """Octagonal tower over a rounded corner: white shaft, cornice with gargoyles, lantern of brown ceramic, 40 m."""
    with k.at(x, y):
        if k.lod == 2:
            with k.use("white"):
                k.lathe([(1.6, T), (1.6, 32.6)], 6)
            with k.use("carved"):
                k.lathe([(2.2, 32.7), (1.4, 33.6), (1.4, 36.2), (0.4, 37.5), (0, 40.0)], 6)
            return
        n = 8
        with k.use("white"):
            k.lathe([(1.68, T - 1.5), (1.68, 32.2)], n, a0=22.5, a1=382.5, crease=10)
        with k.use("carved"):
            k.lathe([(1.7, 31.9), (1.85, 32.2), (1.88, 32.5), (2.2, 32.75), (2.3, 33.05), (2.3, 33.2)], n, a0=22.5, a1=382.5, crease=10)
            if k.lod == 0:
                for i in range(n):                                        # gargoyles
                    u = math.radians(45 * i + 22.5)
                    c, d = math.cos(u), math.sin(u)
                    k.beam((2.1 * c, 2.1 * d, 32.95), (3.0 * c, 3.0 * d, 33.15), 0.22, 0.26)
        with k.use("tiles"):
            k.lathe([(2.3, 33.2), (1.55, 33.75)], n, a0=22.5, a1=382.5, crease=10)
        prof = [(1.42, 33.7), (1.42, 35.3), (1.32, 36.0), (1.0, 36.75), (0.6, 37.25), (0.4, 37.4)]
        with k.use("carved"):
            k.lathe(prof, n, a0=22.5, a1=382.5, crease=15)
            for i in range(n):                                            # ribs on the edges
                u = math.radians(45 * i + 22.5)
                pts = [(r_ * 1.03 * math.cos(u), r_ * 1.03 * math.sin(u), z) for r_, z in (prof if k.lod == 0 else prof[1:5:2])]
                for a, b in zip(pts[:-1], pts[1:]):
                    k.beam(a, b, 0.2, 0.2, up=(math.cos(u), math.sin(u), 0), caps=False)
            f = [(0.42, 37.3), (0.3, 37.7), (0.5, 37.95), (0.24, 38.15), (0.4, 38.5), (0.18, 38.7), (0.3, 39.1), (0.33, 39.4), (0.2, 39.65), (0.0, 40.0)]
            k.lathe(f if k.lod == 0 else f[::3], 7, crease=60)
        for i in range(n):
            with k.at(1.32 * math.sin(math.radians(45 * i)), -1.32 * math.cos(math.radians(45 * i)), 0, yaw=45 * i):
                with k.use("relief"):
                    s.plane(k, s.headed(0, 34.05, 0.52, 0.9, 0.3, 4), -0.03)
                if k.lod == 0:
                    with k.use("relief"):
                        for q in (-0.2, 0.2):
                            s.plane(k, s.circle(q, 33.85, 0.08, 4), -0.03)
                    with k.use("carved"):
                        s.relief(k, s.circle(0, 35.85, 0.34, 8).difference(s.circle(0, 35.85, 0.2, 8)), 0.12, y=0.08)


FACES = [np.array(p) for p in ((8.8, -31.35), (6.5, -31.35), (4.78, -30.34), (3.68, -28.32))]


def corner(k, right):
    """Three-sided bay on the corner with one window on each side and storey, shop below, small attic above."""
    pts = [(2 * AX - p[0], p[1]) for p in FACES] if right else FACES[::-1]
    pts = [tuple(p) for p in pts]
    for a, b in zip(pts[:-1], pts[1:]):
        with k.along(a, b) as L:
            x = L / 2
            upper(k, 0, L, [(x, 1)])
            lower(k, 0, L, [0.0, L])
            if k.lod < 2:
                with k.at(0, 0.25):
                    with k.use("white"):
                        s.wall(k, L, 3.3, [rect(x, C + 0.6, 0.62, 1.7)], depth=0.2, z=C)
                    with k.use("carved"):
                        s.ledge(k, 0, L, C + 3.3, 0.2, 0.16, ends=False)
                        s.relief(k, s.headed(x, C + 3.4, L * 0.8, 0.1, 0.62, 6).difference(s.headed(x, C + 3.5, L * 0.5, 0.0, 0.36, 6)), 0.12)
                        s.plane(k, s.headed(x, C + 3.4, L * 0.8, 0.1, 0.62, 6), 0.1, back=True)
                    with k.use("relief"):
                        s.plane(k, s.headed(x, C + 3.5, L * 0.5, 0.0, 0.36, 6), -0.03)
                    pinnacle(k, 0.0, 0.0, C, 5.0, 0.2)
            else:
                with k.use("white"):
                    s.plane(k, s.box(0, C, L, C + 3.3), 0.2)
    c = np.mean(pts, axis=0)
    for a, b, back in ((pts[0], pts[1], -1), (pts[-2], pts[-1], 1)):      # the bay stands 0.35 m before the fronts beside it
        d = np.array(b) - np.array(a)
        inward = np.array([-d[1], d[0]]) / np.hypot(*d) * 0.5
        p = (pts[0] + inward, np.array(pts[0])) if back < 0 else (np.array(pts[-1]), pts[-1] + inward)
        with k.along(tuple(p[0]), tuple(p[1])) as L, k.use("terra"):
            s.plane(k, s.box(0, 0, L, C + 3.3))
    with k.use("zinc"):
        q = [tuple(np.array(p) * 0.98 + c * 0.02) for p in pts]
        inner = (2 * AX - 9.6, -24.0) if right else (9.6, -24.0)
        k.flat(Polygon([*q, inner]).buffer(0), C + 3.4)
    tower(k, (2 * AX - 6.75) if right else 6.75, -28.35)
    return pts


def passage(k):
    """Ride through the house: mosaic floor, glazed shop fronts, glass vault on iron ribs, two glass domes."""
    way = LineString(PATH).buffer(HALF, cap_style="flat", join_style="mitre")
    with k.use("floor"):
        k.flat(way, FLOOR)
    if k.lod == 2:
        return way
    corners = [PATH[1], PATH[2]]
    for side in (1, -1):
        line = list(LineString(PATH).parallel_offset(HALF, "left" if side > 0 else "right", join_style="mitre").coords)
        if np.hypot(*(np.array(line[0]) - PATH[0])) > np.hypot(*(np.array(line[-1]) - PATH[0])):
            line = line[::-1]
        line = line if side > 0 else line[::-1]                           # the room lies on the right of the walls' direction, which is their outside
        for a, b in zip(line[:-1], line[1:]):
            with k.along(a, b) as L:
                if L < 1:
                    continue
                n = max(1, round(L / 3.4))
                w = L / n
                ax = [w * (i + 0.5) for i in range(n)]
                with k.use("stone"):
                    s.wall(k, L, 5.6, [rect(x, 0.5, w - 0.7, 2.7) for x in ax] + [(s.headed(x, 3.7, w - 0.9, 0.7, 0.5, 6 if k.lod == 0 else 3), "window") for x in ax], depth=0.22, z=0.0, glass="shop")
                with k.use("carved"):
                    s.ledge(k, 0, L, 3.35, 0.16, 0.16, ends=False); s.ledge(k, 0, L, 5.35, 0.25, 0.3, ends=False)
                if k.lod == 0:
                    with k.use("mosaic"):
                        for i in range(n + 1):
                            q = min(max(w * i, 0.2), L - 0.2)
                            s.relief(k, s.box(q - 0.16, 0.0, q + 0.16, 5.3), 0.1)
    # glass vault
    m = 8 if k.lod == 0 else 4
    for (a, b), near, far in zip(zip(PATH[:-1], PATH[1:]), (1.2, 3.4, 3.4), (3.4, 3.4, 1.2)):
        a, b = np.array(a), np.array(b)
        L = np.linalg.norm(b - a)
        with k.along(tuple(a), tuple(b)):
            t = np.linspace(0, math.pi, m + 1)
            pr = [(HALF * math.cos(u), 5.6 + 2.2 * math.sin(u)) for u in t]
            with k.use("vault"):                                          # near by only the bars: the kit bakes glass as if it kept all daylight out
                for (y0, z0), (y1, z1) in zip(pr[:-1], pr[1:]) if k.lod else ():
                    k.face([[near, y0, z0], [near, y1, z1], [L - far, y1, z1], [L - far, y0, z0]][::-1])
            with k.use("cast"):
                r = max(1, round((L - near - far) / (3.4 if k.lod else 0.85)))
                for i in range(r + 1):
                    x = near + (L - near - far) * i / r
                    w = 0.12 if k.lod or i % 4 == 0 else 0.05
                    for (y0, z0), (y1, z1) in zip(pr[:-1], pr[1:]):
                        k.beam((x, y0, z0 - 0.08), (x, y1, z1 - 0.08), w, w * 1.33, caps=False)
                if k.lod == 0:
                    for y, z in pr[1:-1]:
                        k.beam((near, y, z - 0.05), (L - far, y, z - 0.05), 0.05, 0.05, caps=False)
            if k.lod == 0:
                for i in range(1, max(2, round(L / 7))):
                    x = L * i / max(2, round(L / 7))
                    with k.use("cast"):
                        k.beam((x, 0, 7.7), (x, 0, 5.6), 0.03)
                    with k.use("lamp"):
                        k.sphere(0.22, x, 0, 5.4, 8)
                    k.lamp(x, 0, 4.9, 75)
    for c in corners:                                                     # domes over the two bends
        turn = math.degrees(math.atan2(D[1], D[0]))
        with k.at(*c, 0):
            with k.use("carved"):
                k.lathe([(3.4, 7.0), (3.4, 5.6), (3.6, 5.6), (3.6, 8.0)], 24, crease=30)
            with k.use("vault"):
                k.lathe([(3.4 * math.cos(u), 7.0 + 2.6 * math.sin(u)) for u in np.linspace(math.pi / 2, 0, 7)], 24, crease=60)
            if k.lod == 0:
                with k.use("cast"):
                    for i in range(12):
                        u = math.radians(30 * i)
                        pts = [(3.36 * math.cos(v) * math.cos(u), 3.36 * math.cos(v) * math.sin(u), 7.0 + 2.55 * math.sin(v)) for v in np.linspace(0, math.pi / 2 - 0.15, 5)]
                        for a, b in zip(pts[:-1], pts[1:]):
                            k.beam(a, b, 0.09, 0.12, caps=False)
                with k.use("lamp"):
                    k.sphere(0.4, 0, 0, 7.4, 10)
                with k.use("cast"):
                    k.beam((0, 0, 9.5), (0, 0, 7.7), 0.04)
        k.lamp(c[0], c[1], 6.2, 170)
    return way


def street_front(k, a, b, plan):
    """One long front from a to b; plan: [(kind, x0, x1, ...), ...] with the kinds strip, field, gable, portal."""
    with k.along(a, b) as L:
        for kind, *v in plan:
            if kind == "strip":
                strip(k, v[0])
            elif kind == "field":
                x0, x1, groups = v
                upper(k, x0, x1, groups); gallery(k, x0, x1)
            elif kind == "attic":
                x0, x1, groups, gable = v
                upper(k, x0, x1, groups); attic(k, x0, x1, groups)
                if gable is not None:
                    round_gable(k, gable)
            elif kind == "low":
                lower(k, *v)
            elif kind == "portal":
                portal(k, v[0], letters="PARISI UDVAR")


def light_court(k, way, inner):
    """Court over the glass vault, so that daylight reaches the passage. Its width (4 m on both sides) and its windows are guessed."""
    court = way.buffer(4.0, join_style="mitre").intersection(inner)
    with k.use("zinc"):
        for p in shapely.get_parts(court.difference(way)):
            k.flat(p, 5.62)
    ring = np.array(orient(court).exterior.coords)
    for a, b in zip(ring[:-1], ring[1:]):
        across = LineString([a, b]).intersection(way).length > 0.1        # end wall: leaves the vault open
        with k.along(tuple(b), tuple(a)) as L:
            with k.use("white"):
                s.plane(k, s.box(0, 8.0 if across else 5.6, L, C))
            with k.use("glass"):
                for x in np.arange(1.6, L - 1.0, 2.8):
                    for z in (8.8, 12.6, 16.4, 20.2):
                        s.plane(k, s.box(x - 0.6, z, x + 0.6, z + 2.2), -0.03)
    return court


def roof(k, outline, way):
    inner = Polygon(outline).buffer(-7.0, join_style="mitre")
    court = light_court(k, way, inner) if k.lod == 0 else Polygon()
    with k.use("zinc"):
        holes = Polygon(outline).buffer(-0.35, join_style="mitre")
        for p in shapely.get_parts(holes.difference(court)):
            k.flat(p, C + 0.05)
        for p in shapely.get_parts(inner.difference(court.buffer(0.02))):
            if p.area > 4:
                k.prism(p, C, T + 0.6)
        if k.lod < 2:
            for x, y in ((14, -8), (2, 6), (-8, 20), (22, 0)):
                with k.use("terra"):
                    k.box(1.6, 0.8, 2.4, x, y, T + 0.6)


def build(k):
    materials(k)
    a, b = np.array(P0), FACES[3] - (FACES[3] - np.array(P1)) @ IN * IN  # end of the long front at the corner bay
    L = float(np.linalg.norm(b - a))
    g = L - 1.0 - 5.0 - 1.0                                               # the field before the corner ends here
    m0, m1 = 25.6, 37.8
    street_front(k, a, b, [
        ("low", 0.0, 3.2, [0.3, 3.0]), ("portal", 6.6), ("low", 10.0, 13.2, [10.2, 13.0]),
        ("low", 13.2, m0, [13.2, 17.3, 21.4, m0]), ("low", m0, m1, [m0, 29.6, 33.8, m1]), ("low", m1, L, [m1, 41.8, 45.8, g + 0.5, L - 0.4]),
        ("attic", 0.0, 13.4, [(2.0, 2), (6.6, 3), (11.2, 2)], 6.6), ("strip", 0.4), ("strip", 3.9), ("strip", 9.3), ("strip", 13.2),
        ("field", 13.4, m0, [(15.9, 2), (19.5, 3), (23.1, 2)]),
        ("attic", m0, m1, [(27.3, 1), (31.7, 3), (36.1, 1)], 31.7),
        ("field", m1, g, [(m1 + (g - m1) * 0.2, 2), (m1 + (g - m1) * 0.5, 3), (m1 + (g - m1) * 0.8, 2)]),
        ("attic", g, L, [(L - 3.4, 2)], None), ("strip", g + 0.5), ("strip", L - 0.5)])
    if k.lod < 2:
        with k.along(a, b):
            for x in (m0 + 0.2, 29.0, 34.4, m1 - 0.2):                    # piers of the middle gable (photograph 07)
                pinnacle(k, x, 0.0, C, 6.4)
    # narrow front
    strips = (AX - 3.35, AX + 3.35)
    with k.at(0, YF):
        upper(k, AX - 4.1, AX + 4.1, [(AX, 3)])
        for x in strips:
            strip(k, x, 1.5, 0.35, tip=False)
            pinnacle(k, x + (0.4 if x < AX else -0.4), 0.0, C, 8.6, 0.34)
        portal(k, AX, 8.2)
        attic(k, AX - 4.1, AX + 4.1, [(AX, 3)])
        round_gable(k, AX, clock=True, r=2.3)
        with k.use("carved"):                                             # deep balcony over the portal
            if k.lod < 2:
                k.box(5.2, 0.9, 0.4, AX, -1.0, B - 0.36, bottom=True)
                for x in (-2.2, -0.75, 0.75, 2.2):
                    s.relief(k, s.box(AX + x - 0.15, B - 1.7, AX + x + 0.15, B - 0.36), 1.2)
    left, right = corner(k, False), corner(k, True)
    c0 = np.array(Q0) + (np.array(right[-1]) - np.array(Q0)) @ np.array([0.476, 0.8795]) * np.array([0.476, 0.8795])
    R = float(np.linalg.norm(np.array(Q1) - c0))
    r0 = R - 15.0
    street_front(k, tuple(c0), Q1, [
        ("low", 0.0, R, [0.4, 5.6] + [5.6 + (R - 6.0) * i / 7 for i in range(1, 8)]),
        ("attic", 0.0, 6.0, [(3.2, 2)], None), ("strip", 0.5), ("strip", 5.8),
        ("field", 6.0, r0, [(6.0 + (r0 - 6.0) * 0.25, 2), (6.0 + (r0 - 6.0) * 0.72, 3)]),
        ("attic", r0, R, [(r0 + 2.1, 2), (r0 + 7.5, 3), (R - 2.1, 2)], r0 + 7.5), ("strip", r0 + 0.3), ("strip", r0 + 4.4), ("strip", r0 + 10.6), ("strip", R - 0.4)])
    front = [tuple(a), tuple(b), *left, (AX - 4.1, YF), (AX + 4.1, YF), *right, tuple(c0), Q1]
    balcony(k, front); cornice(k, front)
    with k.use("plaster"):
        for p, q in zip(BACK[:-1], BACK[1:]):
            with k.along(p, q) as n:
                s.plane(k, s.box(0, -0.6, n, C + 0.05))
    roof(k, [P0, P1, (8.8, YF), (17.0, YF), Q0, *BACK[:-1]], passage(k))
    # night: white light on the bright walls from the balcony, warm at the lower floors
    with k.along(a, b) as n:
        for x in np.linspace(2, n - 2, 13):
            k.flood(float(x), -2.4, B + 1.2, 13)
            k.flood(float(x), -3.5, 1.2, 8)
    with k.along(a, b):
        for x in (6.6, 31.7):
            k.flood(x, -3.0, C + 1.5, 16)
    with k.along(tuple(c0), Q1) as n:
        for x in np.linspace(2, n - 2, 8):
            k.flood(float(x), -2.4, B + 1.2, 13)
    for x in (6.5, AX, 19.3):
        k.flood(x, YF - 2.2, B + 0.6, 13); k.flood(x, YF - 5, 0.8, 16)
        k.flood(x, YF - 1.6, C + 1.0, 10)
    for x in (6.75, 2 * AX - 6.75):
        k.flood(x, -31.5, T + 1.5, 12)


if __name__ == "__main__":
    way = LineString(PATH).buffer(HALF, cap_style="flat", join_style="mitre")
    s.export("parisi_udvar", lit_windows(build), rays=(56, 32, 24), e=E, n=N, front=FRONT, ground=GROUND, replaces=["w24324025"], cut=[list(way.exterior.coords)[:-1]], pads=[([(6.1, -31.4), (19.2, -31.6), Q1, *BACK[1:-1], P0], 0.08)],
             info={"name": "Párisi Udvar", "name_en": "Parisi Udvar (Paris Court)", "year": 1913, "architect": "Schmahl Henrik"})
