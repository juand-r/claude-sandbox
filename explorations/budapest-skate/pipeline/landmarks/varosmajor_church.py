"""Sacred Heart church in Varosmajor (Aladar and Bertalan Arkay, 1932-1933): stepped church of concrete and travertine, bell tower, arcades and the small older church (1923).

    python landmarks/varosmajor_church.py            writes web/data/landmarks/varosmajor_church.bin and .json

Frame: -y = the front (compass 142.4 degrees), z = 0 is the forecourt.

Sources. Outlines: OpenStreetMap w250716920 (church), w250716921 (small church), w375364524 (tower), arcades and apse. Heights: church 18 m, tower 55 m (OpenStreetMap, laser top 18.2 m above
the ground in the middle, which is 1.3 m higher than the forecourt).
The steps of the front are solved from photographs 03 and 04 together (two cameras, 36 points, errors below 10 pixels of 1200): their half widths are to each other as 6.9 : 9.75 : 12.5 and the heights as
19.6 : 15.5 : 12.1 m. The map draws the steps narrower (8.3 and 10 m), but then the front would be 23 m high; the scale is set by the height of the church and of the tower.
Photograph 05 (back), 07 (head of the tower: cells of 3 x 3, cross of five, one), 09 and 10 (small church).
Guessed: roofs, courts between the churches, the small church above the eaves within 1 m, the steps of the sides behind the second one (photograph 02 shows them nearly equally high).
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Point, Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect  # noqa: E402
from shared_lipotvaros import panel, plate2, poly_face, quads  # noqa: E402
from shared_g13 import write  # noqa: E402

TOP, WING, HALL = 19.6, 3.5, 5.65                                    # front blocks, low wings beside the door, entrance hall
PAD = 0.28                                                             # the ground below the arcade to the tower is levelled to this height; the pavement lies 0.12 m above it, one step below the floor


def materials(k):
    m = k.material
    m("stone", "#b6ab98", 0.88, pattern="ashlar", size=(1.9, 0.62), color2="#a39782", color3="#c4b9a4", vary=0.1, line=0.008)
    m("plaster", "#a39677", 0.92, vary=0.15)
    m("tower", "#a4a29a", 0.92, vary=0.2)
    m("concrete", "#8d8b84", 0.95, vary=0.25)
    m("metal", "#b9bdbe", 0.35, 0.6, vary=0.08)
    m("copper", "#4c4a45", 0.7, 0.3, vary=0.1)
    m("glass", "#33454d", 0.15, pattern="panes", size=(1.05, 1.05), color2="#55595a", line=0.05, vary=0.25, kind="window", lit=0.6)
    m("door", "#2c2723", 0.6, pattern="panes", size=(0.5, 0.7), color2="#5a4c38", line=0.05)
    m("dark", "#1f2122", 0.9)
    m("white", "#c9c7c0", 0.6, vary=0.05)
    m("step", "#8f8c86", 0.8, pattern="paving", size=(1.6, 0.4), color2="#716e69", vary=0.12, line=0.012)
    m("iron", "#2c2e2e", 0.5, 0.5)
    m("rubble", "#8f816c", 0.95, pattern="rustic", size=(0.6, 0.35), color2="#655a4b", color3="#a39781", vary=0.35, line=0.03)
    m("render", "#b5ab98", 0.95, vary=0.2)
    m("tiles", "#8f5340", 0.85, pattern="scales", size=(0.2, 0.17), color2="#7d412f", vary=0.25, line=0.02)
    m("wood", "#4b3526", 0.8, pattern="planks", size=(0.16, 2.0), color2="#33231a", vary=0.15, line=0.015)
    m("lamp", "#ffe0a8", 0.4, kind="light", lit=0.9)


def block(k, x0, x1, y0, y1, h, z=-1.0, mat="stone"):
    """Plain block with a thin dark roof edge."""
    P = B(x0, y0, x1, y1)
    with k.use(mat):
        k.prism(P, z, h - 0.12, top=False)
    with k.use("copper"):
        k.prism(P.buffer(0.1, join_style="mitre"), h - 0.12, h, bottom=k.lod == 0)


def church(k):
    # front pylons and window
    for s in (-1, 1):
        a, b = sorted((s * 1.9, s * 6.9))
        block(k, a, b, -17.3, -12.0, TOP)
        for x, y0, y1, h in ((9.75, -14.6, -8.4, 15.5), (12.4, -11.4, -4.4, 12.1), (10.4, -4.4, -0.3, 11.9), (12.4, -0.3, 3.8, 12.0), (10.4, 3.8, 7.3, 11.6), (12.4, 7.3, 12.0, 11.7), (10.2, 12.0, 18.0, 11.0)):
            a, b = sorted((s * 5.0, s * x))
            block(k, a, b, y0, y1, h)
            if k.lod < 2 and 10 < x < 12:                              # narrow high windows in the recesses
                with k.along(*(((x, y0), (x, y1)) if s > 0 else ((-x, y1), (-x, y0)))) as L, k.use("glass"):
                    poly_face(k, B(L / 2 - 0.6, 3.0, L / 2 + 0.6, h - 1.0), -0.04, uv0=(L / 2 - 0.6, 3.0), aux=0.5)
        a, b = sorted((s * 6.0, s * 8.5))
        block(k, a, b, -17.0, -14.0, 6.8)
    block(k, -5.7, 5.7, -12.4, 22.2, 18.4)
    with k.at(0, -16.4):
        with k.use("glass"):
            k.wall(3.8, 10.0, x=-1.9, z=5.4)
        with k.use("metal"):                                           # bright sheet over the window, runs back between the blocks
            k.box(3.8, 4.4, 1.0, 0, 2.2, 15.4, bottom=True)
        if k.lod == 0:
            with k.use("copper"):
                for x in (-0.63, 0.63):
                    k.box(0.09, 0.12, 10.0, x, -0.05, 5.4, top=False)
                for z in (7.3, 9.3, 11.3, 13.3):
                    k.box(3.7, 0.12, 0.09, 0, -0.05, z, bottom=True)
    # entrance hall, 1 m recessed in the middle, with the big arch
    r = 3.15
    arch = arched(0, 0.85, 2 * r, 3.8, n=20)[0]
    with k.at(0, -21.2), k.use("stone"):
        panel(k, 12.0, HALL + 1.0, [(arch, "open")], 0.4, x=-6.0, z=-1.0, back=1.3)
        with k.use("plaster"):
            poly_face(k, arch, 1.3)
        with k.use("door"):
            poly_face(k, B(-1.7, 0.85, 1.7, 3.5), 1.27, uv0=(-1.7, 0.85))
        if k.lod < 2:
            o = arch.buffer(0.42, quad_segs=8).intersection(B(-9, 0.85, 9, 9)).difference(arch).simplify(0.01)
            plate2(k, o, -0.14, 0)
            with k.use("iron"):
                for s in (-1, 1):
                    k.box(0.75, 0.08, 1.0, s * 2.35, 1.22, 2.0)
        if k.lod == 0:                                                 # flying angels over the arch
            with k.nocollide():
                c = []
                for s in (-1, 1):
                    c += [(s * 2.2, -0.02, 5.12, 0.17, 0.12, 0.2), ("cap", s * 2.35, 0, 4.9, s * 3.1, 0, 4.55, 0.24, 0.24), ("cap", s * 3.1, 0, 4.55, s * 4.2, 0, 4.25, 0.24, 0.12), ("cap", s * 2.2, 0, 4.85, s * 1.65, 0, 5.2, 0.08, 0.06)]
                    c += [("cap", s * 2.7, 0, 4.95, s * (3.6 + 0.35 * i), 0, 5.4 - 0.17 * i, 0.1, 0.06) for i in range(3)]
                k.blobs(c, 0.07, tris=900)
            with k.use("lamp"):
                for s in (-1, 1):
                    k.box(0.5, 0.05, 0.7, s * 2.35, 1.17, 2.15)
    with k.use("copper"):
        k.prism(B(-6.1, -21.32, 6.1, -16.4), HALL, HALL + 0.14, bottom=True)
    with k.use("stone"):                                               # sides of the hall above the wings
        for a, b in (((6.0, -21.2), (6.0, -16.4)), ((-6.0, -16.4), (-6.0, -21.2))):
            with k.along(a, b) as L:
                k.wall(L, HALL - WING + 0.2, z=WING - 0.2)
    for s in (-1, 1):
        a, b = sorted((s * 3.95, s * 11.6))
        block(k, a, b, -22.2, -13.0, WING)
        with k.along(*(((11.6, -22.2), (11.6, -13.0)) if s > 0 else ((-11.6, -13.0), (-11.6, -22.2)))) as L:
            c = L * 0.42 if s > 0 else L * 0.58
            with k.use("dark"):
                poly_face(k, B(c - 1.8, 1.6, c + 1.8, 2.9), -0.03)
            if k.lod == 0:
                with k.use("concrete"):                                # stone grille of bars in different lengths
                    for i in range(5):
                        k.box(3.6, 0.1, 0.07, c, -0.05, 1.6 + 0.31 * i, bottom=True)
                    for i in range(34):
                        k.box(0.07, 0.1, 0.31, c - 1.75 + 3.5 * ((i * 0.618) % 1), -0.05, 1.6 + 0.31 * (i % 4), top=False)
    with k.use("step"):
        if k.lod < 2:
            for i in range(5):
                q = 0.4 * (4 - i)
                k.box(7.6 + 1.2 * q, 1.0 + q, 0.17 if i else 1.17, 0, -21.2 - (1.0 + q) / 2, 0.17 * i if i else -1.0)
        k.box(2 * r, 1.4, 1.86, 0, -20.5, -1.0)
    if k.lod == 0:                                                     # hand rails
        with k.use("iron"):
            for s in (-1, 1):
                k.tube([(s * 3.4, -21.25, 1.75), (s * 3.9, -22.6, 1.3), (s * 4.3, -23.6, 0.9)], 0.035, 5)
                k.beam((s * 4.3, -23.6, 0), (s * 4.3, -23.6, 0.92), 0.05); k.beam((s * 3.5, -21.4, 0.8), (s * 3.5, -21.4, 1.72), 0.05)
    # two angels in white metal with a cross before the window
    if k.lod < 2:
        with k.at(0, -21.0, HALL + 0.14), k.use("white"), k.nocollide():
            if k.lod == 0:
                c = []
                for s in (-1, 1):
                    c += [(s * 0.3, 0, 1.55, 0.13, 0.09, 0.16), ("cap", s * 0.32, 0, 1.35, s * 0.35, 0, 0.2, 0.16, 0.22), ("cap", s * 0.3, -0.05, 1.2, s * 0.08, -0.08, 1.35, 0.07, 0.06), ("cap", s * 0.5, 0.05, 1.4, s * 0.85, 0.05, 1.1, 0.14, 0.12), ("cap", s * 0.85, 0.05, 1.1, s * 0.75, 0.05, 0.3, 0.12, 0.06)]
                k.blobs(c, 0.06, tris=900)
            else:
                k.box(1.4, 0.15, 1.5, 0, 0)
        with k.use("iron"), k.at(0, -21.35, 4.6):
            k.box(0.09, 0.09, 3.0, 0, 0); k.box(0.8, 0.09, 0.09, 0, 0, 2.2, bottom=True)
    # apse
    n = (16, 10, 6)[k.lod]
    with k.at(0, 20.9):
        t = [math.radians(a) for a in np.linspace(12, 168, n + 1)]
        arc = [(3.45 * math.cos(q), 3.0 * math.sin(q)) for q in t]
        with k.use("stone"):
            for a, b in zip(arc, arc[1:]):
                with k.along(a, b) as L:
                    k.wall(L, 5.0, z=-1.0); k.wall(L, 1.0, z=14.4)
        with k.use("glass"):
            for a, b in zip(arc, arc[1:]):
                with k.along(a, b) as L:
                    k.wall(L, 10.4, z=4.0, uv_offset=0.4)
        with k.use("copper"):
            k.prism(Polygon([(x * 1.05, y * 1.05) for x, y in arc] + [(-3.6, 0), (3.6, 0)]), 15.4, 15.6, bottom=True)
        if k.lod < 2:
            with k.use("stone"):
                for i in np.linspace(12, 168, 7):
                    q = math.radians(i)
                    k.beam((3.5 * math.cos(q), 3.05 * math.sin(q), 3.8), (3.5 * math.cos(q), 3.05 * math.sin(q), 14.6), 0.36, caps=False)
            with k.use("dark"):
                for i in (35, 60, 120, 145):
                    q = math.radians(i)
                    with k.at(3.48 * math.cos(q), 3.03 * math.sin(q), 2.9, yaw=i + 90):
                        poly_face(k, Point(0, 0).buffer(0.42, quad_segs=3), -0.06)
                with k.at(0, 3.0, 0, yaw=180):
                    poly_face(k, B(-0.5, 1.6, 0.5, 3.7), -0.06)
    if k.lod == 0:
        with k.at(0, 22.2, yaw=180), k.use("dark"):                    # pierced panels high in the back wall
            for s in (-1, 1):
                for i in range(4):
                    for j in range(7):
                        x, z = s * (4.1 + 0.42 * (j - 3) * 0.9), 15.6 + 0.42 * i
                        poly_face(k, Polygon([(x - 0.15, z), (x, z - 0.13), (x + 0.15, z), (x, z + 0.13)]), -0.02)


def bell_tower(k):
    """Tower of 6.9 x 6.8 m, 55 m high with its cross; the head is a frame of cells 2.3 m wide: nine, then a cross of five, then one."""
    x0, y0, x1, y1 = -32.1, -20.6, -25.2, -13.8
    H, c = 39.6, 2.3
    with k.use("tower"):
        k.prism(B(x0, y0, x1, y1), -1.5, H)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tiers = [(H, 4.3, [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]), (H + 4.3, 4.0, [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]), (H + 8.3, 3.7, [(0, 0)])]
    w = 0.42 if k.lod < 2 else 0.55
    with k.use("concrete"):
        for z, h, cells in tiers:
            posts = {(i + a, j + b) for i, j in cells for a in (0, 1) for b in (0, 1)}
            for i, j in posts:
                x, y = cx + (i - 0.5) * c * 0.97, cy + (j - 0.5) * c * 0.97
                if k.lod < 2 or not {(i - 1, j - 1), (i, j - 1), (i - 1, j), (i, j)} <= set(cells):   # far away only the outer posts; a prism, because the kit drops thin boxes there
                    k.prism(B(x - w / 2, y - w / 2, x + w / 2, y + w / 2), z, z + h, top=False)
            P = shapely.union_all([B(cx + (i - 0.5) * c * 0.97 - w / 2, cy + (j - 0.5) * c * 0.97 - w / 2, cx + (i + 0.5) * c * 0.97 + w / 2, cy + (j + 0.5) * c * 0.97 + w / 2) for i, j in cells]).buffer(0)
            k.prism(P, z + h - 0.5, z + h, bottom=True)
            if k.lod == 0:
                with k.use("iron"), k.nocollide():
                    q = list(shapely.geometry.polygon.orient(P.buffer(-w / 2, join_style="mitre")).exterior.coords)
                    for a, b in zip(q, q[1:]):
                        k.beam((*a, z + 1.0), (*b, z + 1.0), 0.05, caps=False)
                        L = math.dist(a, b)
                        n = int(L / 0.3)
                        for t in range(1, n):
                            p = (a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n)
                            k.beam((*p, z), (*p, z + 1.0), 0.025, caps=False)
        zt = H + 12.0
        t = 0.16 if k.lod < 2 else 0.24
        k.prism(B(cx - t, cy - t, cx + t, cy + t), zt, zt + 3.4); k.prism(B(cx - 1, cy - t, cx + 1, cy + t), zt + 2.0, zt + 2.0 + 2 * t, bottom=True)
    if k.lod < 2:
        with k.use("iron"):
            k.lathe([(0, 0), (0.75, 0.0), (0.7, 0.25), (0.5, 0.7), (0.42, 1.1), (0.15, 1.3), (0, 1.35)], 10, cx, cy, H + 1.2, crease=60)
            k.box(4.4, 0.2, 0.2, cx, cy, H + 2.6, bottom=True)
        with k.use("dark"):
            for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
                with k.along(a, b) as L:
                    quads(k, [[(L / 2 - 0.16, -0.03, z), (L / 2 + 0.16, -0.03, z), (L / 2 + 0.16, -0.03, z + 0.75), (L / 2 - 0.16, -0.03, z + 0.75)] for z in np.arange(9.5, 38, 4.2)])
            with k.along((x0, y0), (x1, y0)) as L:
                quads(k, [[(L / 2 + s * 0.55 - 0.32, -0.03, 1.2 + 1.45 * i), (L / 2 + s * 0.55 + 0.32, -0.03, 1.2 + 1.45 * i), (L / 2 + s * 0.55 + 0.32, -0.03, 2.4 + 1.45 * i), (L / 2 + s * 0.55 - 0.32, -0.03, 2.4 + 1.45 * i)] for s in (-1, 1) for i in range(4)])


def arcade(k, x0, x1, n):
    """Covered way of round arches between church and tower or small church."""
    y0, y1, zf, h = -16.2, -13.8, 0.75, WING - 0.02
    L = x1 - x0
    w = L / n
    with k.use("step"):
        k.box(L, y1 - y0 + 0.9, zf + 2.0, (x0 + x1) / 2, (y0 + y1) / 2 - 0.2, -2.0)
        if k.lod < 2:
            for i in range(1 if x0 < 0 else 5):
                k.box(L, 0.4, zf - 0.19 * (i + 1) + 2.0, (x0 + x1) / 2, y0 - 0.85 - 0.4 * i, -2.0)
    ops = [(arched(w * (i + 0.5), zf, w - 0.75, 2.2, n=(10, 5, 3)[k.lod])[0], "open") for i in range(n)]
    for a, b in (((x0, y0), (x1, y0)), ((x1, y1), (x0, y1))):
        with k.along(a, b), k.use("plaster"):
            panel(k, L, h - zf, ops, 0.4, x=0, z=zf, back=0.4)
    for a, b in (((x0, y0 + 0.4), (x1, y0 + 0.4)), ((x1, y1 - 0.4), (x0, y1 - 0.4))):
        with k.along(b, a), k.use("plaster"):
            g = B(0, zf, L, h - 0.3).difference(shapely.union_all([o[0] for o in ops]))
            for part in shapely.get_parts(g):
                poly_face(k, part, 0.0)
    if k.lod < 2:
        with k.use("plaster"):
            k.flat(B(x0, y0 + 0.4, x1, y1 - 0.4), h - 0.3, up=False)
    with k.use("copper"):
        k.prism(B(x0, y0 - 0.15, x1, y1 + 0.15), h, h + 0.14, bottom=True)
    with k.use("lamp"):
        if k.lod == 0:
            for i in range(0, n, 2):
                x = x0 + w * (i + 0.5)
                k.box(0.3, 0.3, 0.12, x, (y0 + y1) / 2, h - 0.45, bottom=True)
                k.lamp(x, (y0 + y1) / 2, h - 0.6, 9)


def small_church(k):
    """Older church of rubble and render with steep red roofs, porch, tower with a spire."""
    x0, x1, y0, y1, e, zr = 27.8, 41.2, -32.6, -13.6, 3.7, 12.4
    c = (x0 + x1) / 2
    with k.use("rubble"):
        k.prism(B(x0, y0, x1, y1), -1.0, 1.4, top=False)
    with k.use("render"):
        k.prism(B(x0, y0, x1, y1), 1.4, e, top=False)
        for a, b in (((x0, y0), (x1, y0)), ((x1, y1), (x0, y1))):
            with k.along(a, b) as L:
                k.wall(L, 9, outline=[(0, e), (L, e), (L / 2, zr)])
    with k.use("tiles"):
        for s in (-1, 1):
            a, o = (x0 if s < 0 else x1) + s * 0.6, 0.25
            q = [(a, y0 - o, e - 0.5), (a, y1 + o, e - 0.5), (c, y1 + o, zr + 0.15), (c, y0 - o, zr + 0.15)]
            k.face(q if s > 0 else q[::-1])
            if k.lod < 2:
                q = [(a, y0 - o, e - 0.7), (a, y1 + o, e - 0.7), (c, y1 + o, zr - 0.05), (c, y0 - o, zr - 0.05)]
                k.face(q[::-1] if s > 0 else q)
                for y, t in ((y0 - o, 1), (y1 + o, -1)):
                    q = [(a, y, e - 0.7), (c, y, zr - 0.05), (c, y, zr + 0.15), (a, y, e - 0.5)]
                    k.face(q[::-1] if s * t > 0 else q)
                q = [(a, y0 - o, e - 0.7), (a, y1 + o, e - 0.7), (a, y1 + o, e - 0.5), (a, y0 - o, e - 0.5)]
                k.face(q if s > 0 else q[::-1])
        n = 16
        k.lathe([(3.6, 3.0), (3.3, 3.4), (1.6, 5.9), (0, 8.6)], n, 33.9, -13.4)     # apse
        k.pyramid([(c - 3.4, y0 - 2.1), (c + 3.4, y0 - 2.1), (c + 3.0, y0 + 0.2), (c - 3.0, y0 + 0.2)], 1.9, 3.0) if k.lod else None
    with k.use("render"):
        k.lathe([(3.05, -1.0), (3.05, 3.2)], n, 33.9, -13.4)
    if k.lod < 2:
        with k.at(c, y0):
            with k.use("glass"):
                poly_face(k, arched(0, 5.6, 1.7, 1.95, n=6)[0], -0.04, uv0=(-0.85, 5.6), aux=0.5)
            with k.use("rubble"):
                plate2(k, arched(0, 5.6, 1.7, 1.95, n=6)[0].buffer(0.25, join_style="mitre").difference(arched(0, 5.6, 1.7, 1.95, n=6)[0]), -0.1, 0)
                k.box(0.6, 0.35, 1.7, 0, -0.17, 8.3, bottom=True)
            with k.use("door"):
                poly_face(k, arched(0, 0.35, 1.7, 2.3, n=6)[0], -0.05, uv0=(-0.85, 0.35))
            with k.use("rubble"):                                      # porch on battered pillars
                for x in (-2.7, 2.7):
                    k.frustum([(x - 0.75, -2.2), (x + 0.75, -2.2), (x + 0.75, -0.9), (x - 0.75, -0.9)], 3.0, 0.62, -0.6)
                k.box(6.4, 0.9, 0.6, 0, -1.3, -0.6)
            with k.use("step"):
                k.box(3.4, 2.4, 0.95, 0, -1.2, -0.6)
            with k.use("wood"):
                k.box(6.2, 0.25, 0.3, 0, -1.6, 2.35, bottom=True)
        if k.lod == 0:
            with k.use("tiles"):
                for q in ([(c - 3.6, y0 - 2.4, 2.6), (c + 3.6, y0 - 2.4, 2.6), (c + 2.2, y0, 4.5), (c - 2.2, y0, 4.5)], [(c - 3.6, y0, 2.6), (c - 3.6, y0 - 2.4, 2.6), (c - 2.2, y0, 4.5)], [(c + 3.6, y0 - 2.4, 2.6), (c + 3.6, y0, 2.6), (c + 2.2, y0, 4.5)]):
                    k.face(q)
            with k.use("wood"):
                k.face([(c - 3.6, y0 - 2.4, 2.58), (c - 3.6, y0, 2.58), (c + 3.6, y0, 2.58), (c + 3.6, y0 - 2.4, 2.58)])
        for a, b in (((x1, -24.0), (x1, y1)), ((x0, y1), (x0, -24.0))):
            with k.along(a, b) as L, k.use("glass"):
                for i in range(4):
                    x = L * (i + 0.5) / 4
                    k.face([(x - 0.45, -0.04, 1.7), (x + 0.45, -0.04, 1.7), (x + 0.45, -0.04, 2.9), (x - 0.45, -0.04, 2.9)])
    # tower with spire, stair turret, chapel
    tx, ty, w = 43.6, -30.0, 4.6
    with k.use("rubble"):
        k.box(w, w, 12.4, tx, ty, -1.0, top=False)
        k.lathe([(1.7, -1.0), (1.7, 6.6)], n, 40.9, -32.4)
    with k.use("render"):
        k.box(w, w, 1.6, tx, ty, 11.4, top=False)
        k.prism(B(41.0, -28.5, 46.8, -24.8), -1.0, 3.2, top=False)
    with k.use("tiles"):
        q = w / 2 + 0.45
        for z0, z1, a, b in ((12.7, 14.6, q, 1.55), (14.6, 21.6, 1.55, 0.02)):
            P, R = [(-a, -a), (a, -a), (a, a), (-a, a)], [(-b, -b), (b, -b), (b, b), (-b, b)]
            for i in range(4):
                j = (i + 1) % 4
                k.face([(tx + P[i][0], ty + P[i][1], z0), (tx + P[j][0], ty + P[j][1], z0), (tx + R[j][0], ty + R[j][1], z1), (tx + R[i][0], ty + R[i][1], z1)])
        k.lathe([(1.95, 6.4), (0.9, 8.6), (0, 10.6)], n, 40.9, -32.4)
        q = [(47.2, -28.8, 3.0), (47.2, -24.4, 3.0), (41.0, -24.4, 7.6), (41.0, -28.8, 7.6)]
        k.face(q)
        k.face([(47.2, -28.8, 3.0), (41.0, -28.8, 7.6), (41.0, -28.8, 3.0)]); k.face([(41.0, -24.4, 3.0), (41.0, -24.4, 7.6), (47.2, -24.4, 3.0)])
        k.flat(B(41.0, -28.8, 47.2, -24.4), 3.0, up=False)
    if k.lod < 2:
        with k.use("wood"):
            k.flat(B(tx - 2.75, ty - 2.75, tx + 2.75, ty + 2.75), 12.7, up=False)
        with k.use("dark"):
            for a in range(4):
                with k.at(tx, ty, 0, yaw=90 * a):
                    quads(k, [[(x - 0.3, -w / 2 - 0.03, 10.9), (x + 0.3, -w / 2 - 0.03, 10.9), (x + 0.3, -w / 2 - 0.03, 12.3), (x - 0.3, -w / 2 - 0.03, 12.3)] for x in (-1.4, -0.47, 0.47, 1.4)])
        with k.use("iron"), k.nocollide():
            k.box(0.07, 0.07, 1.3, tx, ty, 21.5); k.box(0.6, 0.07, 0.07, tx, ty, 22.3)


def build(k):
    materials(k)
    church(k)
    bell_tower(k)
    arcade(k, -25.2, -11.6, 4)
    arcade(k, 11.6, 27.8, 5)
    small_church(k)
    k.lamp(0, -20.6, 4.2, 20)
    for x in (-8, 0, 8):
        k.flood(x, -29, 0.4, 110)
    k.flood(-28.6, -29, 0.4, 260); k.flood(-20, -8, 0.6, 160); k.flood(-28.6, -17.2, 40.5, 40)


if __name__ == "__main__":
    write("varosmajor_church", build, pads=[([(-25.0, -18.6), (-11.8, -18.6), (-11.8, -12.8), (-25.0, -12.8)], PAD)], info={"name": "Varosmajor church", "year": 1933, "architect": "Aladar and Bertalan Arkay"})
