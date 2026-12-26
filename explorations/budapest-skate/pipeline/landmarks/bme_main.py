"""Budapest University of Technology and Economics, main building K (Alajos Hauszmann, 1905-1909), Muegyetem rakpart 3.

    python landmarks/bme_main.py            writes web/data/landmarks/bme_main.bin and .json

Frame: -y = the Danube (compass 52.2 degrees), z = 0 is the forecourt.

Sources. Outline: OpenStreetMap w24727135 (200.4 x 113.6 m); courts read off the plan. Heights: photograph 02 (nearly square on, scale from the 58.5 m wide middle block, 61 mm a pixel)
and 04: string over the ground floor 7.3, columns to 20.8, main cornice 24.0, balustrade 26.3, ridge of the middle 34.5 (laser top 35.2), attic of the towers 28.6, tips 41.5 m;
wings: cornice 21.6 m, attic of the sides 24.6, ridge 27.5 (laser 25 to 30). Axes: five great arched windows between six columns, three doors, towers with rows of three windows (02);
wings of 12 axes (04), end pavilions with three pairs (03), long sides and back with an attic storey (08, 10).
Guessed: the back of the middle block, the courts, the number of axes at the sides.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.affinity import translate
from shapely.geometry import Point, Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect, segmental  # noqa: E402
from shared_lipotvaros import balusters, corbels, gate_rim, hood, panel, plate2, poly_face, quads, rim, stamp, sweep, tris  # noqa: E402
from shared_g13 import Plane, hip, lattice, lay, lozenge, write  # noqa: E402

CORNICE, ATTIC, PAV = 21.6, 24.6, 26.2                               # wings: cornice, attic storey, top of the end pavilions
MAIN, PARAPET = 24.0, 26.3                                           # middle block
TX0, TX1 = 18.5, 29.25                                               # its towers
YT, YC, YW = -52.2, -50.3, -46.6                                     # fronts of the towers, of the ground floor with the doors, wall behind the columns
COURTS = [(72.4, -14.0, 19.0, 24.6), (32.7, -13.7, 19.0, 24.0), (-0.5, -13.7, 20.0, 22.9), (-33.0, -13.7, 19.0, 24.0), (-72.4, -14.0, 19.0, 24.6), (0.0, 25.0, 22.0, 24.0)]


def materials(k):
    m = k.material
    m("lime", "#b9b1a2", 0.88, pattern="ashlar", size=(1.15, 0.5), color2="#8b8478", vary=0.13, line=0.012)
    m("trim", "#c2baab", 0.88, vary=0.16)
    m("rustic", "#a9a193", 0.92, pattern="rustic", size=(1.3, 0.62), color2="#777065", vary=0.14, line=0.03)
    m("brick", "#765646", 0.88, pattern="brick", size=(0.27, 0.078), color2="#5b4336", color3="#8e6049", vary=0.2, line=0.01)
    m("cream", "#b5a68a", 0.88, vary=0.2)
    m("base", "#8f8575", 0.92, pattern="rustic", size=(1.2, 0.55), color2="#655d51", vary=0.16, line=0.03)
    m("glass", "#28323a", 0.1, pattern="panes", size=(0.62, 0.72), color2="#a8aca6", line=0.055, kind="window", lit=0.3)
    m("darkglass", "#1f272d", 0.1, pattern="panes", size=(0.65, 0.95), color2="#37413f", line=0.08, kind="window", lit=0.6)
    m("roof", "#74332c", 0.6, pattern="scales", size=(0.24, 0.2), color2="#562521", vary=0.16, line=0.02)
    m("rooftop", "#30443a", 0.6, pattern="scales", size=(0.24, 0.2), color2="#22332b", vary=0.16, line=0.02)
    m("orange", "#a4583a", 0.45, pattern="scales", size=(0.24, 0.2), color2="#7d412b", vary=0.18, line=0.02)
    m("white", "#c9c4b0", 0.4, vary=0.1)
    m("green", "#4a6a50", 0.4, vary=0.12)
    m("yellow", "#b99a56", 0.4, vary=0.12)
    m("slate", "#5b534d", 0.75, pattern="tiles", size=(0.25, 0.2), color2="#46403b", vary=0.16, line=0.02)
    m("lead", "#747b7c", 0.55, 0.4, vary=0.16)
    m("iron", "#23282a", 0.5, 0.5)
    m("bronze", "#5b4a2f", 0.45, 0.5, pattern="panes", size=(0.45, 0.45), color2="#2a2319", line=0.05)
    m("statue", "#c9c4ba", 0.8, vary=0.12)
    m("step", "#a7a094", 0.8, pattern="paving", size=(1.6, 0.36), color2="#7f786d", vary=0.1, line=0.01)
    m("lamp", "#ffe2b0", 0.4, kind="light", lit=0.8)
    m("tin", "#6f7472", 0.6, 0.3, pattern="seams", size=(0.6, 3.0), vary=0.1, line=0.03)


# ---- brick wings ----------------------------------------------------------------------------------------------------------------------------------

ROWS = [(0.8, 1.7), (4.0, 2.6), (8.9, 2.75), (14.2, 2.9)]


def axis(k, w, attic=False, pair=False, fine=True):
    """One axis of a wing: base, floor with a stone field, two floors in brick, entablature; attic: one more storey above the cornice."""
    xs = (-0.95, 0.95) if pair else (0,)
    ww = 1.35 if pair else 1.85
    ops = [rect(x, ROWS[0][0], ww, ROWS[0][1]) for x in xs] + [segmental(x, z, ww, h, rise=0.36, n=3) for z, h in ROWS[1:] for x in xs]
    a, b = -w / 2, w / 2
    panels = (("base", -1.5, 3.2, ops[:len(xs)]), ("brick", 3.2, 18.9, ops[len(xs):]), ("cream", 18.9, CORNICE, []))
    for mat, z0, z1, o in panels:
        with k.use(mat):
            panel(k, w, z1 - z0, o, 0.3, x=a, z=z0)
    y = -0.05 if k.lod == 0 else -0.12
    if k.lod < 2:
        half = max(xs) + ww / 2
        holes = shapely.union_all([o[0] for o in ops])
        stone = B(a, 5.6, b, 7.6).union(B(a, 3.2, b, 3.75)).difference(holes)
        for z, h in ROWS[1:]:
            stone = stone.union(shapely.union_all([o[0].buffer(0.26, join_style="mitre", mitre_limit=1.6).intersection(B(-9, z - 0.3, 9, z + h + 0.5)) for o in ops if abs(o[0].bounds[1] - z) < 0.1]))
        stone = stone.union(B(-half - 0.3, 13.75, half + 0.3, 14.0)).difference(holes).simplify(0.03)
        with k.use("cream"):
            poly_face(k, stone, y)
    if k.lod == 0 and not fine:
        with k.use("cream"):
            for z, h in ROWS[1:]:
                quads(k, [f for x in xs for f in ([(x - ww / 2 - 0.3, -0.18, z - 0.14), (x + ww / 2 + 0.3, -0.18, z - 0.14), (x + ww / 2 + 0.3, -0.18, z), (x - ww / 2 - 0.3, -0.18, z)],
                                                  [(x - ww / 2 - 0.3, -0.18, z), (x + ww / 2 + 0.3, -0.18, z), (x + ww / 2 + 0.3, 0, z), (x - ww / 2 - 0.3, 0, z)],
                                                  [(x - ww / 2 - 0.3, 0, z - 0.14), (x + ww / 2 + 0.3, 0, z - 0.14), (x + ww / 2 + 0.3, -0.18, z - 0.14), (x - ww / 2 - 0.3, -0.18, z - 0.14)])])
    if k.lod == 0 and fine:
        with k.use("cream"):
            for z, h in ROWS[1:]:
                for x in xs:
                    k.box(ww + 0.7, 0.2, 0.14, x, -0.1, z - 0.14, bottom=True)
                    k.box(0.34, 0.16, 0.55, x, -0.08, z + h - 0.12, bottom=True)
            for z in (12.7, 8.3) if fine else ():
                for i in range(3):
                    k.box(0.42, 0.06, 0.42, (i - 1) * 0.62, -0.03, z, bottom=False)
            for i in range(2):
                k.box(0.7, 0.07, 1.1, a + 0.36 + i * (w - 0.72), -0.035, 19.5)
    if attic:
        op = [rect(x * (0.75 if pair else 1), CORNICE + 0.75, 1.2 if pair else 2.1, 1.5) for x in xs]
        with k.use("brick"):
            panel(k, w, ATTIC - CORNICE, op, 0.2, x=a, z=CORNICE)
        with k.use("cream"):
            if k.lod < 2:
                k.box(w, 0.12, 0.4, 0, -0.06, ATTIC - 0.4, bottom=True)


def wing(k, p0, p1, n, attic=False, pair=False, fine=True):
    """Wall line of n axes with cornices; without attic a parapet with round-headed little stones."""
    with k.along(p0, p1) as L:
        if k.lod == 2:
            top = ATTIC if attic else CORNICE + 1.2
            with k.use("brick"):
                k.box(L, 0.4, 19 + 1.5, L / 2, 0.2, -1.5, top=False)
            with k.use("cream"):
                k.box(L, 0.4, top - 19, L / 2, 0.2, 19)
            with k.use("glass"):
                for z, h in ((4.2, 2.3), (9.2, 2.5), (14.5, 2.6)):
                    k.face([(1.5, -0.15, z), (L - 1.5, -0.15, z), (L - 1.5, -0.15, z + h * 0.42), (1.5, -0.15, z + h * 0.42)])
            return
        for i in range(n):
            with k.at(L * (i + 0.5) / n):
                stamp(k, axis, round(L / n, 3), attic, pair, fine)
        path = [(0, 0), (L, 0)]
        with k.use("cream"):
            sweep(k, [(0, 7.55), (0.14, 7.65), (0.22, 7.95), (0, 8.1)], path)
            if k.lod == 0:
                sweep(k, [(0, 3.1), (0.12, 3.15), (0.12, 3.35), (0, 3.45)], path)
            e = CORNICE
            sweep(k, [(0, e - 0.75), (0.15, e - 0.68), (0.2, e - 0.4), (0.72, e - 0.32), (0.78, e), (-0.4, e + 0.1), (-0.4, e - 0.5)], path)
            if fine and k.lod == 0:
                with k.at(L / 2):
                    corbels(k, L, e - 0.62, 0.28, 0.22, 0.6, 0.95)
            if attic:
                sweep(k, [(0, ATTIC - 0.1), (0.34, ATTIC), (0.38, ATTIC + 0.2), (-0.4, ATTIC + 0.25), (-0.4, ATTIC)], path)
            else:
                k.box(L, 0.4, 1.0, L / 2, 0.35, e)
                for i in range(n):
                    with k.at(L * (i + 0.5) / n, 0.1, e):
                        stamp(k, ear)


def court_side(k, p0, p1):
    """Wall to a court: brick with plain windows, which nobody sees from near."""
    with k.along(p0, p1) as L:
        n = round(L / 4.6)
        with k.use("brick"):
            k.wall(L, ATTIC - 3.2, z=3.2)
            k.box(L, 0.35, ATTIC - CORNICE, L / 2, 0.2, CORNICE)       # its other side, seen over the lower roof of the front
        with k.use("base"):
            k.wall(L, 4.7, z=-1.5)
        with k.use("cream"):
            k.box(L, 0.5, 0.5, L / 2, -0.2, CORNICE - 0.4, bottom=True); k.box(L, 0.4, 0.4, L / 2, -0.15, ATTIC - 0.1, bottom=True)
        for z, h in ROWS + [(CORNICE + 0.75, 1.5)]:
            for i in range(n):
                x = L * (i + 0.5) / n
                with k.use("cream"):
                    quads(k, [[(x - 1.15, -0.05, z - 0.2), (x + 1.15, -0.05, z - 0.2), (x + 1.15, -0.05, z + h + 0.25), (x - 1.15, -0.05, z + h + 0.25)]])
                with k.use("glass"):
                    poly_face(k, B(x - 0.92, z, x + 0.92, z + h), -0.1, uv0=(x - 0.92, z), aux=k.rng.random())


def ear(k):
    """Round-headed stone with an oval on the parapet of the wings."""
    if k.lod < 2:
        g = arched(0, 0, 1.0, 1.7, n=6)[0]
        plate2(k, g, 0, 0.5, back=True)
        if k.lod == 0:
            with k.use("darkglass"):
                poly_face(k, Point(0, 1.1).buffer(0.22, quad_segs=3), -0.02)


def vent(k, h=3.2):
    """Ventilation turret of sheet metal on the ridges."""
    with k.use("lead"):
        if k.lod == 2:
            return k.box(0.9, 0.9, h * 0.8)
        k.box(1.15, 1.15, h * 0.22)
        k.lathe([(0.42, h * 0.22), (0.42, h * 0.62), (0.58, h * 0.66), (0.4, h * 0.76), (0.12, h * 0.86), (0.16, h * 0.9), (0, h * 1.05)], 8, crease=40)
        if k.lod == 0:
            with k.use("iron"):
                for a in k.ring(8, 0.43, start=22.5):
                    k.face([(-0.1, 0, h * 0.26), (0.1, 0, h * 0.26), (0.1, 0, h * 0.58), (-0.1, 0, h * 0.58)])


def ball(k, h=1.9):
    """Stone urn on a corner."""
    if k.lod < 2:
        k.box(0.95, 0.95, h * 0.5)
        k.lathe([(0.3, h * 0.5), (0.52, h * 0.66), (0.5, h * 0.82), (0.22, h * 0.96), (0, h * 1.05)], 8, crease=50)


def diamonds(k, plane):
    """Roof of an end pavilion: rows of large lozenges in white, yellow and green on orange tiles."""
    a = plane.area.buffer(-0.2)
    x0, _, x1, H = plane.area.bounds
    c, d = (x0 + x1) / 2, 1.7
    lift = 0.035 if k.lod == 0 else 0.1
    out = {"white": [], "yellow": [], "green": []}
    for r in range(4 if k.lod == 0 else 3):
        y = H * (0.24 + 0.2 * r)
        for i in range(-7, 8):
            x = c + (i + 0.5 * (r % 2)) * d * 1.25
            if r % 2 == 0:
                out["white"].append(lozenge(x, y, d, 1.5, 0.72)); out["yellow"].append(lozenge(x, y, d * 0.4, 0.62))
            else:
                out["green"].append(lozenge(x, y, d * 0.75, 1.15)); out["white"].append(lozenge(x, y + 0.02, d * 0.3, 0.45))
    for m, g in out.items():
        lay(k, plane, g, m, lift, a)


def pavilion(k, x0, x1, y0, y1, open_):
    """End pavilion x0..x1, y0..y1 with its attic and pointed roof. open_: walls that are seen: letters of f(ront) r(ight) b(ack) l(eft)."""
    walls = {"f": ((x0, y0), (x1, y0), 3, True), "r": ((x1, y0), (x1, y1), 3, False), "b": ((x1, y1), (x0, y1), 3, True), "l": ((x0, y1), (x0, y0), 3, False)}
    for s, (a, b, n, pair) in walls.items():
        if s in open_:
            wing(k, a, b, n, True, pair, s == "f")
        else:
            with k.along(a, b) as L, k.use("brick"):
                k.wall(L, ATTIC + 1.5, z=-1.5)
    P = B(x0, y0, x1, y1)
    ring = list(shapely.geometry.polygon.orient(P).exterior.coords)[:-1]
    with k.use("cream"):
        k.prism(P.buffer(0.06, join_style="mitre"), ATTIC + 0.1, PAV - 0.4, top=False)
        sweep(k, [(0, PAV - 0.6), (0.3, PAV - 0.45), (0.36, PAV - 0.2), (-0.6, PAV - 0.1)], ring, True)
        for x, y in ring:
            for q in ((x, y),):
                with k.at(x + (0.75 if x == x0 else -0.75), y + (0.75 if y == y0 else -0.75), PAV - 0.5):
                    stamp(k, ball)
    cx, cy, e = (x0 + x1) / 2, (y0 + y1) / 2, 0.8 if k.lod < 2 else -0.1   # far away the roof covers the walls
    h = 32.4
    along = (x1 - x0) > (y1 - y0)
    r0, r1 = ((cx - 3.2, cy, h), (cx + 3.2, cy, h)) if along else ((cx - 1.2, cy, h), (cx + 1.2, cy, h))
    hip(k, (x0 + e, y0 + e, PAV - 0.6), (x1 - e, y0 + e, PAV - 0.6), (x1 - e, y1 - e, PAV - 0.6), (x0 + e, y1 - e, PAV - 0.6), r0, r1, "orange", diamonds, "lead", knobs=0)
    for r in (r0, r1):
        with k.at(r[0], r[1], h - 0.3):
            stamp(k, vent, 2.7)


def ridge_roof(k, x0, x1, y0, y1, h0, h1, mat="slate", hips=(0, 0, 0, 0)):
    """Roof over a rectangle with the ridge along its longer side; hips: how far the four ends run in (left, right / front, back)."""
    if x1 - x0 >= y1 - y0:
        c = (y0 + y1) / 2
        hip(k, (x0, y0, h0), (x1, y0, h0), (x1, y1, h0), (x0, y1, h0), (x0 + hips[0], c, h1), (x1 - hips[1], c, h1), mat, None, "lead", knobs=0)
    else:
        c = (x0 + x1) / 2
        hip(k, (x1, y0, h0), (x1, y1, h0), (x0, y1, h0), (x0, y0, h0), (c, y0 + hips[2], h1), (c, y1 - hips[3], h1), mat, None, "lead", knobs=0)


# ---- middle block ---------------------------------------------------------------------------------------------------------------------------------

def triple(z, w, h, step, round_=False):
    return [(arched if round_ else rect)(i * step, z, w, h) for i in (-1, 0, 1)]


def tower_face(k, L, near=True):
    """One side of a tower of the middle block, 10.7 m wide."""
    c = L / 2
    with k.at(c):
        lo = triple(0.75, 1.15, 1.5, 1.95) + triple(3.3, 1.3, 3.0, 1.95)
        hi = triple(8.75, 1.3, 3.2, 2.0) + triple(14.8, 1.3, 3.0, 2.0, True)
        with k.use("rustic"):
            panel(k, L, 4.1, lo[:3], 0.35, x=-c, z=-1.5)
        with k.use("lime"):
            panel(k, L, MAIN - 2.6, lo[3:] + hi, 0.35, x=-c, z=2.6)
        if k.lod == 0 and near:
            with k.use("trim"):
                for o in lo[3:] + hi:
                    hood(k, o, 0.16, 0.08)
                for z in (3.3, 8.75, 14.8):
                    k.box(5.9, 0.3, 0.2, 0, -0.15, z - 0.2, bottom=True)
                    for i in (-2.7, -0.95, 0.95, 2.7):
                        k.box(0.3, 0.2, 0.4, i, -0.1, z - 0.6, bottom=True)
                for i in range(3):                                    # relief under the cornice
                    x = (i - 1) * 2.0
                    k.box(1.55, 0.12, 1.5, x, -0.06, 19.5, bottom=True)
                    k.lathe([(0, 0), (0.32, 0.1), (0.4, 0.5), (0.26, 0.85), (0, 0.95)], 6, x, -0.1, 19.75, crease=70)
                for s in (-1, 1):
                    for i in range(3):
                        k.box(0.22, 0.12, 1.5, s * (3.6 + 0.42 * i), -0.06, 19.5, bottom=True)
        op = [rect((i - 2) * 1.18, MAIN + 1.25, 0.82, 1.75, "window") for i in range(5)]
        with k.use("lime"):
            panel(k, L, 4.5, op, 0.5, x=-c, z=MAIN, glass="darkglass")
        if k.lod == 0:
            with k.use("trim"):
                k.box(6.6, 0.25, 0.25, 0, -0.12, MAIN + 1.0, bottom=True); k.box(6.6, 0.25, 0.25, 0, -0.12, MAIN + 3.05, bottom=True)


def tower_diamonds(k, plane):
    a = plane.area.buffer(-0.12)
    x0, _, x1, H = plane.area.bounds
    c = (x0 + x1) / 2
    lift = 0.035 if k.lod == 0 else 0.1
    out = {"white": [], "green": [], "yellow": []}
    for r, y in enumerate((H * 0.45, H * 0.62, H * 0.72, H * 0.8, H * 0.87)):
        for i in range(-4, 5):
            x = c + (i + 0.5 * (r % 2)) * (1.7 if r < 2 else 0.85)
            out[("white", "white", "green", "yellow", "green")[r]].append(lozenge(x, y, 0.42 if r < 2 else 0.7, 0.55 if r < 2 else 0.95))
    for m, g in out.items():
        lay(k, plane, g, m, lift, a)


def main_tiles(k, plane):
    """Dark green band with white crosses along the ridge."""
    a = plane.area.buffer(-0.1)
    x0, _, x1, H = plane.area.bounds
    c, lift = (x0 + x1) / 2, 0.03 if k.lod == 0 else 0.1
    lay(k, plane, [B(x0, H - 0.75, x1, H)] + [lozenge(c + i * 1.25, H - 0.75, 1.25, 3.6) for i in range(-15, 16)], "rooftop", lift, a)
    n = 1 if k.lod else 2
    for r in range(n):
        lay(k, plane, [lozenge(c + (i + 0.5 * (r % 2)) * 1.25, H - 1.35 - 1.25 * r, 0.5, 0.75) for i in range(-15, 16)], "white" if r == 0 else "yellow", lift * 2, a)
    if k.lod == 0:
        lay(k, plane, [lozenge(c + (i + 0.5) * 1.25, H - 3.35, 0.36, 0.55) for i in range(-15, 16)], "white", lift, a)


def lantern(k, h=5.0):
    """Sheet metal finial on the pointed towers."""
    with k.use("lead"), k.nocollide():
        if k.lod == 2:
            return k.cone(0.7, h, n=5)
        k.lathe([(0, -0.3), (0.75, -0.3), (0.62, 0.1), (0.55, 0.3), (0.5, 1.5), (0.68, 1.6), (0.4, 2.1), (0.16, 2.6), (0.3, 2.8), (0.1, 3.1), (0.05, h * 0.9), (0, h)], 8, crease=40)
        if k.lod == 0:
            for a in k.ring(8, 0.56, start=22.5):
                k.box(0.1, 0.12, 1.2, 0, 0, 0.3)


def tower(k, s):
    """Corner tower of the middle block, s = -1 left, 1 right."""
    x0, x1 = (TX0, TX1) if s > 0 else (-TX1, -TX0)
    y0, y1 = YT, -39.0
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        with k.along(a, b) as L:
            stamp(k, tower_face, round(L, 3), i != 2)
    with k.use("trim"):
        sweep(k, [(0.0, 2.45), (0.3, 2.5), (0.34, 2.75), (0, 3.0)], ring, True)
        sweep(k, [(0, 6.95), (0.2, 7.05), (0.55, 7.25), (0.6, 7.55), (0, 7.75)], ring, True)
        sweep(k, [(0, 21.8), (0.12, 21.85), (0.12, 22.1), (0, 22.2)], ring, True)
        sweep(k, [(0, MAIN - 1.0), (0.2, MAIN - 0.9), (0.3, MAIN - 0.55), (1.0, MAIN - 0.45), (1.1, MAIN), (0, MAIN + 0.25)], ring, True)
        top = MAIN + 4.5
        sweep(k, [(0, top - 0.7), (0.3, top - 0.6), (0.4, top - 0.2), (-0.8, top - 0.1)], ring, True)
        if k.lod == 0:
            for a, b in zip(ring, ring[1:] + ring[:1]):
                with k.along(a, b) as L, k.at(L / 2):
                    corbels(k, L, MAIN - 0.85, 0.36, 0.3, 0.85, 0.9)
        for x, y in ring:                                              # heavy corner blocks
            with k.at(x + (0.85 if x == x0 else -0.85), y + (0.85 if y == y0 else -0.85), MAIN):
                k.box(2.0, 2.0, 4.2)
                if k.lod < 2:
                    k.lathe([(0.85, 4.2), (0.95, 4.6), (0.75, 5.3), (0.35, 5.8), (0, 6.0)], 8, crease=60)
    m, e = ((x0 + x1) / 2, (y0 + y1) / 2, 37.4), 3.45                  # photograph 02: the pointed roof is 6.9 m wide at its foot, behind the attic
    R = [(m[0] - e, m[1] - e, top - 0.2), (m[0] + e, m[1] - e, top - 0.2), (m[0] + e, m[1] + e, top - 0.2), (m[0] - e, m[1] + e, top - 0.2)]
    with k.use("tin"):
        k.flat(B(x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3), top - 0.2)
    hip(k, *R, m, m, "roof", tower_diamonds, "lead", knobs=0)
    with k.at(*m):
        stamp(k, lantern)
    if k.lod == 0:
        for a in range(4):
            with k.at(m[0], m[1], 30.6, yaw=90 * a), k.use("lead"), k.nocollide():
                with k.at(0, -2.8):
                    k.box(0.9, 1.2, 1.3, 0, 0.3); k.pyramid([(-0.6, -0.4), (0.6, -0.4), (0.6, 0.9), (-0.6, 0.9)], 1.3, 1.3); k.flat([(-0.6, -0.4), (0.6, -0.4), (0.6, 0.9), (-0.6, 0.9)], 1.3, up=False)
                    with k.use("iron"):
                        k.face([(-0.25, -0.32, 0.2), (0.25, -0.32, 0.2), (0.25, -0.32, 1.1), (-0.25, -0.32, 1.1)])


def seated(k):
    """One of the four allegories: a seated woman in a long robe on a high plinth."""
    with k.use("lime"):
        k.box(2.1, 2.5, 2.3, 0, 0); 
    with k.use("trim"):
        k.box(2.3, 2.7, 0.35, 0, 0); k.box(2.3, 2.7, 0.22, 0, 0, 2.12, bottom=k.lod == 0)
    if k.lod == 2:
        return
    s = 2.0
    c = [(0, 0.08, 1.62, 0.11, 0.125, 0.15), (0, 0.17, 1.66, 0.12, 0.1, 0.12), ("cap", 0, 0.08, 1.45, 0, 0.08, 1.55, 0.065, 0.06), (0, 0.1, 1.22, 0.21, 0.15, 0.25), (0, 0.12, 0.92, 0.2, 0.17, 0.2),
         ("cap", -0.12, 0.05, 0.75, -0.17, -0.42, 0.78, 0.17, 0.14), ("cap", 0.12, 0.05, 0.75, 0.17, -0.45, 0.74, 0.17, 0.14), ("cap", -0.17, -0.45, 0.72, -0.2, -0.42, 0.1, 0.16, 0.2), ("cap", 0.17, -0.48, 0.68, 0.17, -0.55, 0.1, 0.16, 0.2),
         ("cap", 0, -0.35, 0.55, 0, -0.35, 0.08, 0.2, 0.28), ("cap", -0.1, 0.0, 0.62, 0.1, 0.0, 0.62, 0.24, 0.24), ("cap", -0.22, 0.08, 1.36, -0.36, -0.05, 1.05, 0.085, 0.07), ("cap", -0.36, -0.05, 1.05, -0.12, -0.32, 1.0, 0.06, 0.05),
         ("cap", 0.22, 0.08, 1.36, 0.38, -0.02, 1.02, 0.085, 0.07), ("cap", 0.38, -0.02, 1.02, 0.2, -0.34, 1.12, 0.06, 0.05), (0.08, -0.38, 1.1, 0.2, 0.05, 0.15)]
    with k.use("trim"):                                               # throne
        k.box(1.5, 1.0, 1.3, 0, 0.55, 2.34); k.box(1.5, 0.25, 2.5, 0, 1.0, 2.34)
    with k.use("statue"), k.nocollide(), k.at(0, 0.2, 2.34, scale=s):
        k.blobs(c, 0.05, tris=1500)


def corinthian(k, h, r):
    """Giant column with leaves."""
    if k.lod == 0:
        k.box(2.9 * r, 2.9 * r, 0.35)
        k.lathe([(1.4 * r, 0.35), (1.45 * r, 0.5), (1.2 * r, 0.62), (1.25 * r, 0.75), (1.0 * r, 0.9)], 16, crease=60)
        cap = 1.75
        k.lathe([(r, 0.9), (r * 1.01, h * 0.3), (r * 0.86, h - cap)], 18, crease=60)
        z = h - cap
        k.lathe([(r * 0.8, z), (r * 0.98, z + 0.02), (r * 0.88, z + 0.12), (r * 0.95, z + 0.9), (r * 1.25, z + cap - 0.3)], 12, crease=60)
        for ring, (z0, hh, n, o) in enumerate(((z + 0.1, 0.65, 8, 0.0), (z + 0.45, 0.75, 8, 22.5), (z + 0.85, 0.65, 4, 45.0))):
            for a in k.ring(n, r * (0.92 + 0.06 * ring), start=o):
                w = 0.2 if n == 8 else 0.26
                quads(k, [[(-w, 0, z0), (w, 0, z0), (w * 0.9, -0.12, z0 + hh * 0.75), (-w * 0.9, -0.12, z0 + hh * 0.75)], [(-w * 0.9, -0.12, z0 + hh * 0.75), (w * 0.9, -0.12, z0 + hh * 0.75), (w * 0.5, -0.36, z0 + hh), (-w * 0.5, -0.36, z0 + hh)],
                          [(-w * 0.9, -0.1, z0 + hh * 0.75), (-w * 0.5, -0.34, z0 + hh), (w * 0.5, -0.34, z0 + hh), (w * 0.9, -0.1, z0 + hh * 0.75)]])
        k.box(3.0 * r, 3.0 * r, 0.3, 0, 0, h - 0.3, bottom=True)
    else:
        k.column(h, r, n=12, order="corinthian")


def middle(k):
    """Ground floor with three doors, six giant columns before a brick wall with five great windows, entablature, balustrade and roof."""
    W, z1 = TX0, 7.4
    fl = 0.9                                                          # level of the doors
    gates = [translate(arched(0, fl, 4.0, 4.6, n=12)[0], x) for x in (-6.75, 0, 6.75)]
    small = [rect(s * (13.9 + 1.1 * i), 1.0, 0.85, 2.0) for s in (-1, 1) for i in (-0.55, 0.55)] + [rect(s * 13.9 + 1.15 * i, 4.6, 0.7, 1.35) for s in (-1, 1) for i in (-1, 0, 1)]
    with k.at(0, YC):
        with k.use("lime"):
            panel(k, 2 * W, z1 + 1.5, [(g, "open") for g in gates] + small, 0.35, x=-W, z=-1.5, back=1.6)
        for g, x in zip(gates, (-6.75, 0, 6.75)):
            with k.use("bronze"):
                poly_face(k, g, 1.6, uv0=(x - 2, fl))
            if k.lod == 0:
                with k.use("trim"):
                    out = g.buffer(0.75, quad_segs=6).intersection(B(-30, 2.9, 30, 9)).simplify(0.02)
                    plate2(k, out.difference(g), -0.16, 0); rim(k, g, -0.16, 0)
                    for a in np.linspace(0.15, math.pi - 0.15, 13):    # beads on the arch
                        k.box(0.24, 0.12, 0.24, x + 2.45 * math.cos(a), -0.2, 3.5 + 2.45 * math.sin(a) - 0.12, bottom=True)
                    k.box(0.75, 0.4, 1.0, x, -0.25, 5.35, bottom=True)
                with k.use("darkglass"):
                    poly_face(k, g.intersection(B(x - 1.75, fl + 0.1, x + 1.75, 3.1)), 1.57, uv0=(x - 1.75, fl), aux=0.4)
                with k.use("iron"):
                    k.box(4.0, 0.12, 0.16, x, 1.5, 3.1, bottom=True)
                    for q in (-0.9, 0.9):
                        k.box(0.12, 0.1, 2.2, x + q, 1.5, fl)
        with k.use("trim"):
            sweep(k, [(0, 2.45), (0.12, 2.5), (0.12, 2.75), (0, 2.85)], [(-W, 0), (-12.2, 0)]) if k.lod == 0 else None
            sweep(k, [(0, 2.45), (0.12, 2.5), (0.12, 2.75), (0, 2.85)], [(12.2, 0), (W, 0)]) if k.lod == 0 else None
            sweep(k, [(0, z1 - 0.45), (0.2, z1 - 0.35), (0.5, z1 - 0.15), (0.55, z1 + 0.1), (0, z1 + 0.15)], [(-W, 0), (W, 0)])
    with k.use("step"):                                               # floor before and between the doors, steps to the forecourt
        k.box(17.8, 3.2, fl + 1.5, 0, YC + 1.4, -1.5)
        if k.lod < 2:
            for i in range(5):
                q = (4 - i) * 0.38
                k.box(26.5 + 2 * q, 1.9 + q, fl / 6 if i else 1.65, 0, YC - (1.9 + q) / 2 + 0.05, i * fl / 6 if i else -1.5)
            k.box(26.0, 1.55, 0.15, 0, YC - 0.75, fl - 0.15)
    for x in (-10.2, -3.38, 3.38, 10.2):
        with k.at(x, YC - 1.35, 0.55):
            stamp(k, seated)
    with k.use("lime"):
        k.flat(B(-W, YC, W, YW + 0.1), z1)
    # wall behind the columns
    big = [arched(x, 8.5, 4.0, 8.3, n=12) for x in (-13.5, -6.75, 0, 6.75, 13.5)]
    with k.at(0, YW):
        with k.use("brick"):
            panel(k, 2 * W, 20.9 - z1, big, 0.5, x=-W, z=z1, glass="darkglass")
        with k.use("trim"):
            if k.lod < 2:
                holes = shapely.union_all([o[0] for o in big])
                y = -0.06 if k.lod == 0 else -0.14
                field = shapely.union_all([o[0].buffer(0.5, quad_segs=5).intersection(B(-30, z1, 30, 30)) for o in big] + [B(-W, z1, W, 8.5), B(-W, 18.6, W, 20.9)] + [B(x - 0.55, z1, x + 0.55, 20.9) for x in (-16.9, -10.12, -3.37, 3.37, 10.12, 16.9)])
                poly_face(k, field.difference(holes).simplify(0.02), y)
            if k.lod == 0:
                for o in big:
                    x = (o[0].bounds[0] + o[0].bounds[2]) / 2
                    hood(k, o, 0.22, 0.2)
                    k.box(0.8, 0.45, 1.2, x, -0.25, 16.6, bottom=True)
                    for s in (-1, 1):
                        k.box(1.7, 0.14, 1.3, x + s * 1.15, -0.1, 19.0, bottom=True)
                    with k.use("iron"):
                        for q in (-1.0, 0, 1.0):
                            k.box(0.12, 0.14, 7.2, x + q, 0.42, 8.5, top=False)
                        for z in (10.5, 12.5, 14.6):
                            k.box(4.0, 0.14, 0.14, x, 0.42, z, bottom=True)
    cols = (-16.9, -10.12, -3.37, 3.37, 10.12, 16.9)
    yc = YC + 0.95
    for x in cols:
        with k.at(x, yc, z1):
            with k.use("lime"):
                k.box(2.0, 2.0, 1.3)
            with k.use("trim"):
                if k.lod < 2:
                    k.box(2.2, 2.2, 0.2, 0, 0, 1.2, bottom=k.lod == 0)
                with k.at(0, 0, 1.4):
                    stamp(k, corinthian, 12.0, 0.72)
    with k.use("trim"):
        for a, b in zip(cols[:-1], cols[1:]):
            with k.at(a + 1.0, yc - 0.55, z1):
                stamp(k, balusters, round(b - a - 2.0, 3), 1.15)
    # entablature, balustrade
    with k.use("lime"):
        k.box(2 * W, YW - YC + 1.0, MAIN - 20.8, 0, (YW + YC) / 2, 20.8, bottom=True)
    y0 = YC - 0.5
    with k.use("trim"):
        sweep(k, [(0, 21.75), (0.14, 21.8), (0.14, 22.0), (0, 22.1)], [(-W, y0), (W, y0)])
        sweep(k, [(0, MAIN - 1.0), (0.2, MAIN - 0.9), (0.3, MAIN - 0.55), (1.0, MAIN - 0.45), (1.1, MAIN), (0, MAIN + 0.25)], [(-W, y0), (W, y0)])
        if k.lod == 0:
            with k.at(0, y0):
                corbels(k, 2 * W, MAIN - 0.85, 0.36, 0.3, 0.85, 0.9)
            with k.use("iron"):                                        # inscription
                quads(k, [[(x, y0 - 0.015, 22.3), (x + 0.24, y0 - 0.015, 22.3), (x + 0.24, y0 - 0.015, 22.72), (x, y0 - 0.015, 22.72)] for i, x in enumerate(np.arange(-7.6, 7.4, 0.36)) if i % 9 != 8])
        xs = np.linspace(-W + 0.6, W - 0.6, 6)
        for a, b in zip(xs[:-1], xs[1:]):
            m = (a + b) / 2
            for p, q in ((a + 0.55, m - 1.25), (m + 1.25, b - 0.55)):
                with k.at(p, y0 + 0.5, MAIN + 0.25):
                    stamp(k, balusters, round(q - p, 3), 1.55, simple=True)
            if k.lod < 2:
                with k.at(m, y0 + 0.3, MAIN + 0.25):
                    g = arched(0, 0, 2.5, 2.45, n=10)[0]
                    o = arched(0, 0.0, 1.5, 1.75, n=8)[0]
                    plate2(k, g.difference(o) if k.lod == 0 else g, 0, 0.5, back=True)
                    if k.lod == 0:
                        gate_rim(k, o, 0, 0.5)
        for x in xs:
            k.box(1.1, 0.7, 1.75, x, y0 + 0.5, MAIN + 0.2)
        if k.lod == 2:
            k.box(2 * W, 0.6, 1.7, 0, y0 + 0.5, MAIN)
    with k.use("tin"):
        k.flat(B(-W, y0, W, -26), MAIN + 0.1)
    # roof
    zf, yr = 24.15, -37.6
    r0, r1 = (-10.3, yr, 34.5), (10.3, yr, 34.5)
    hip(k, (-W + 0.2, YC + 1.6, zf), (W - 0.2, YC + 1.6, zf), (W - 0.2, -26.2, zf), (-W + 0.2, -26.2, zf), r0, r1, "roof", main_tiles, "lead", knobs=0)
    for r in (r0, r1):
        with k.at(*r[:2], r[2] - 0.3):
            stamp(k, vent, 4.4)
    if k.lod < 2:
        n = np.array([0, -(34.5 - zf), (YC + 1.6) - yr]); n = -n / np.linalg.norm(n) if n[2] < 0 else n / np.linalg.norm(n)
        for x in (-6.6, 0, 6.6):                                       # skylights
            with k.at(x, YC + 4.7, zf + 3.1 * (34.5 - zf) / (yr - YC - 1.6) - 0.3):
                with k.use("lead"):
                    k.box(2.7, 1.6, 1.7, 0, 0.45)
                with k.use("glass"):
                    k.face([(-1.2, -0.38, 0.35), (1.2, -0.38, 0.35), (1.2, -0.38, 1.5), (-1.2, -0.38, 1.5)])


def candelabrum(k):
    """Cast iron lamp with five lights before the entrance."""
    if k.lod == 2:
        return
    with k.use("trim"):
        k.lathe([(0.75, 0), (0.75, 0.25), (0.5, 0.4), (0.45, 1.0), (0.55, 1.1)], 8, crease=30)
    with k.use("iron"):
        k.lathe([(0.32, 1.1), (0.16, 1.5), (0.1, 2.2), (0.13, 2.3), (0.08, 3.6), (0.14, 3.7), (0.05, 4.6)], 8, crease=40)
        for i in range(4):
            c, s = math.cos(math.pi / 2 * i + 0.4), math.sin(math.pi / 2 * i + 0.4)
            k.tube([(0, 0, 3.3), (0.45 * c, 0.45 * s, 3.2), (0.85 * c, 0.85 * s, 3.5), (0.85 * c, 0.85 * s, 3.75)], 0.035, 4)
    with k.use("lamp"):
        for i in range(4):
            c, s = math.cos(math.pi / 2 * i + 0.4), math.sin(math.pi / 2 * i + 0.4)
            k.lathe([(0.1, 0), (0.2, 0.42), (0.05, 0.62)], 6, 0.85 * c, 0.85 * s, 3.75, crease=30)
        k.lathe([(0.12, 0), (0.24, 0.5), (0.05, 0.75)], 6, 0, 0, 4.6, crease=30)
    k.lamp(0, 0, 4.2, 14)


def build(k):
    materials(k)
    # river front and long sides; every wall once with x > 0 and mirrored
    for s in (-1, 1):
        f = (lambda a, b, *q: wing(k, a, b, *q)) if s > 0 else (lambda a, b, *q: wing(k, (-b[0], b[1]), (-a[0], a[1]), *q))
        f((29.25, -39.2), (82.0, -39.2), 12)
        f((99.2, -42.6), (99.2, 15.2), 13, True, False, False)
        f((82.4, 11.0), (23.6, 11.0), 13, True, False, False)
        f((23.6, 11.0), (23.6, 38.7), 6, True, False, False)
        f((82.2, -39.1), (82.2, -42.8), 1, True)
        with k.along(*(((82.0, 11.2), (82.0, -39.2)) if s > 0 else ((-82.0, -39.2), (-82.0, 11.2)))) as L, k.use("brick"):   # side wing above the roof of the front wing
            k.wall(L, ATTIC + 1.2 - CORNICE, z=CORNICE - 1)
        f((82.2, 15.4), (82.2, 10.9), 1, True)
        a, b = (81.75, 99.95) if s > 0 else (-99.95, -81.75)
        pavilion(k, a, b, -56.7, -42.5, "frl")
        pavilion(k, a, b, 15.2, 29.0, "rbl")
        c, d = (14.4, 27.5) if s > 0 else (-27.0, -14.4)
        pavilion(k, c, d, 38.6, 56.7, "rbl")
        tower(k, s)
    wing(k, (14.4, 54.8), (-14.4, 54.8), 7, True, False, False)
    middle(k)
    # courts
    for i, (x, y, w, d) in enumerate(COURTS):
        c = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
        if k.lod < 2:
            for a, b in zip(c, c[1:] + c[:1]):
                court_side(k, b, a)
        if k.lod == 2:
            with k.use("cream"):
                for a, b in zip(c, c[1:] + c[:1]):
                    with k.along(b, a) as L:
                        k.wall(L, ATTIC, z=0); k.box(L, 0.6, ATTIC - CORNICE + 0.5, L / 2, 0.32, CORNICE - 0.5)
    # roofs of the wings
    e = CORNICE + 0.2
    t = ATTIC + 0.2
    for s in (-1, 1):
        X = lambda a, b: (a, b) if s > 0 else (-b, -a)
        ridge_roof(k, *X(10.4, 82.4), -38.6, -25.9, e, 26.6)
        ridge_roof(k, *X(9.6, 82.4), -1.9, 11.3, t, 28.2)
        ridge_roof(k, *X(42.0, 63.0), -32.0, 4.0, t, 28.6)
        ridge_roof(k, *X(9.4, 23.3), -32.0, 40.0, t, 28.6)
        ridge_roof(k, *X(81.7, 99.6), -44.0, 17.0, t, 29.2)
    ridge_roof(k, -24.0, 24.0, 37.0, 55.2, t, 29.4)
    ridge_roof(k, -24.0, 24.0, -2.0, 13.0, t, 28.9)
    with k.use("tin"):                                                 # nothing may be seen between the roofs and the cornices
        P = Polygon([(-99.2, -42.5), (99.2, -42.5), (99.2, 15.2), (82, 15.2), (82, 11), (23.6, 11), (23.6, 54.8), (-23.6, 54.8), (-23.6, 11), (-82, 11), (-82, 15.2), (-99.2, 15.2)]).difference(B(-82, -43, 82, -39.2))
        k.flat(P.difference(shapely.union_all([B(x - w / 2, y - d / 2, x + w / 2, y + d / 2) for x, y, w, d in COURTS])), CORNICE - 0.3)
    if k.lod < 2:
        with k.use("brick"):
            for s in (-1, 1):
                for x in (36, 47, 58, 69, 78):
                    k.box(0.9, 1.6, 2.2, s * x, -29.0, 25.0)
                for y in (-32, -20, -8, 4):
                    k.box(1.6, 0.9, 2.2, s * 93.6, y, 27.4)
    for s in (-1, 1):
        for x in (15.8, 31.5):
            with k.at(s * x, -57.5, 0):
                stamp(k, candelabrum)
    k.flood(-10, -72, 0.5, 420); k.flood(10, -72, 0.5, 420); k.flood(-27, -66, 0.5, 200); k.flood(27, -66, 0.5, 200)
    for x in (-13.5, -6.75, 0, 6.75, 13.5):
        k.flood(x, YC + 0.9, 8.9, 9)
    for x in (-24, 24):
        k.flood(x, -62, 26, 120)
    for x in (-88, -68, -50, 50, 68, 88):
        k.flood(x, -62, 0.6, 60)


if __name__ == "__main__":
    write("bme_main", build, info={"name": "Budapest University of Technology", "year": 1909, "architect": "Alajos Hauszmann"})
