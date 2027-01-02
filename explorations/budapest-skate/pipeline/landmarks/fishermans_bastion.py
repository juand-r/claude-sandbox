"""Fisherman's Bastion (Halaszbastya), Buda Castle, 1895-1902, by Frigyes Schulek: seven stone towers with pointed cone roofs, arcades with a walkway on top,
the great stairs down to the lower town, the arcade wall behind the Matthias Church and the statue of King Stephen.

Frame: -y looks to the Danube (compass 69), x runs to the north. z = 0 is the paving of the courtyards, level with the square of the Matthias Church: CHURCH_SQUARE in shared_4.py.

Looked up: outline, line and number of the steps (45 in each long flight, 5 at the street) and place of the statue (OpenStreetMap); 8 m width of the great stairs (Wikipedia).
Measured in photographs 04, 05, 08, 13 and 14, whose cameras were found from the outline: walkway 5.9 m, top of its parapet 7.0 m, tips of the towers 17.7 (north-west),
19.6 and 20.3 (south wing), 25.3 m (great tower), diameter of the towers 6.3 to 7 m, of the gallery of the great tower 8 m.
Guessed: 26 steps in each side flight at the bottom; with them every step of the great stairs is 16.5 cm high, because the path at their foot lies 24.2 m below the
courtyards in the terrain (142.5 m); the altitude of the platforms between; the rooms inside, the side of the great tower towards the river.

    python landmarks/fishermans_bastion.py [preview out.png [S08 S13 S04 S02 AIR]]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import export, preview  # noqa: E402
from shared_4 import CHURCH_SQUARE, circle, lancet, light_weight, old_lamp, relief, rim, sheet, slab, sloped, string  # noqa: E402

E, N, FRONT, GROUND = -403.22, 491.09, 69.0, CHURCH_SQUARE
WALK, RAIL, CEIL = 5.9, 1.1, 5.15                    # walkway on the arcades, height of its parapet, ceiling of the arcades
UPPER, GALLERY = 9.0, 13.6                           # terrace and gallery of the great tower
STREET = -24.2                                       # path at the foot of the great stairs
LONG, SIDE_STEPS, LAST = 45, 26, 5                   # steps of a long flight, of a side flight at the bottom, and between the lowest platform and the path
RISE = -STREET / (2 * LONG + 2 * SIDE_STEPS + LAST)
LANDING, PLATFORM = -LONG * RISE, -2 * LONG * RISE    # the great stairs from above
TURN, LOW = PLATFORM - SIDE_STEPS * RISE, PLATFORM - 2 * SIDE_STEPS * RISE
FOOT = STREET - 1.2                                  # foot of all walls, below the ground
MID = -8.7                                           # axis of the lower stairs
T, TURRET = (64.5, -9.0), (66.8, -5.2)               # great tower and the stair turret beside it
SIDE = 2.1                                           # width of the side flights of the great tower
YARD = 224.4                                         # the front of the great tower looks into the northern courtyard
box = shapely.box


def materials(k):
    k.material("wall", "#d3cbba", pattern="ashlar", size=(0.95, 0.45), color2="#a39985", line=0.009, vary=0.10)
    k.material("trim", "#dcd5c6", vary=0.07)
    k.material("rough", "#b9ae9a", pattern="ashlar", size=(0.75, 0.36), color2="#7f7564", line=0.016, vary=0.22)
    k.material("cone", "#c9c1b0", pattern="ashlar", size=(1.15, 0.52), color2="#918878", line=0.012, vary=0.12)
    k.material("floor", "#b7ab98", pattern="paving", size=(0.8, 0.8), color2="#877d6d", line=0.010, vary=0.10)
    k.material("step", "#aaa395", pattern="ashlar", size=(1.5, 0.6), color2="#7f7869", line=0.008, vary=0.12)
    k.material("vault", "#cbb79c", vary=0.12)
    k.material("inside", "#4a423a", vary=0.08)
    k.material("door", "#5b2620", rough=0.6, pattern="planks", size=(0.18, 2.2), color2="#2b1411", line=0.015)
    k.material("glass", "#232a30", rough=0.12, kind="window", pattern="panes", size=(0.35, 0.45), color2="#3d3a35", line=0.03, lit=0.35)
    k.material("bronze", "#43695a", rough=0.55, metal=0.5, vary=0.12)
    k.material("gold", "#c79b3f", rough=0.35, metal=1.0)
    k.material("iron", "#1f2124", rough=0.55, metal=0.6)
    k.material("lantern", "#fff1d0", rough=0.3, kind="light")


def runs(path, closed=False):
    path = list(path) + ([path[0]] if closed else [])
    return list(zip(path[:-1], path[1:]))


# ---- parts of the walls ----
def colonnette(k, x, y, z, h, r=0.14):
    with k.use("trim"):
        if k.lod:
            return k.box(1.7 * r, 1.7 * r, h, x, y, z, top=False)
        k.lathe([(r, z + 0.3), (r * 0.94, z + h - 0.38)], 6, x, y, crease=40)
        with k.nocollide():
            k.box(r * 3.1, r * 3.1, 0.14, x, y, z); k.lathe([(r * 1.5, z + 0.14), (r, z + 0.3)], 6, x, y, crease=40); k.lathe([(r * 0.94, z + h - 0.38), (r * 1.75, z + h - 0.11)], 6, x, y, crease=40)
            k.box(r * 4.2, r * 4.2, 0.12, x, y, z + h - 0.12, bottom=True, top=False)


def dentils(k, L, z, step=0.62, s=0.26, x=0.0):
    """Row of small blocks under a cornice."""
    if k.lod:
        return
    n = max(1, round(L / step))
    with k.use("trim"), k.nocollide():
        for i in range(n):
            a = x + L * (i + 0.5) / n - s / 2
            b = a + s
            k.face([(a, -0.13, z), (b, -0.13, z), (b, -0.13, z + 0.2), (a, -0.13, z + 0.2)]); k.face([(a, 0, z), (b, 0, z), (b, -0.13, z), (a, -0.13, z)])
            k.face([(a, 0, z), (a, -0.13, z), (a, -0.13, z + 0.2), (a, 0, z + 0.2)]); k.face([(b, -0.13, z), (b, 0, z), (b, 0, z + 0.2), (b, -0.13, z + 0.2)])


def cornice(k, L, z, x=0.0):
    """Round moulding under the parapet of the walkway, with blocks."""
    with k.use("trim"), k.nocollide():
        string(k, L, z - 0.34, 0.27, 0.4, x)
    dentils(k, L, z - 0.52, x=x)


def opening(c, x, s, sill, n):
    """Openings of one bay -> shape, columns [(x, z, height)], springing line. t: two arches on a column, b: one big arch from the ground, s: small arch, d: door, w: window."""
    if c == "t":
        w = min(1.4, (s - 0.8) / 2 - 0.17)
        d, spring = w / 2 + 0.17, 3.15
        return shapely.union_all([*[Polygon(lancet(x + e * d, sill, w, spring + w / 2 - sill, 0.5, n)) for e in (-1, 1)], box(x - 0.3, sill, x + 0.3, spring)]), [(x, sill, spring - sill)], spring
    w, h, z = {"b": (min(3.1, s - 0.9), 4.45, 0.0), "s": (min(1.25, s - 0.7), 3.8 - sill, sill), "d": (1.25, 2.7, 0.0), "w": (0.85, 1.7, 1.7)}[c]
    return Polygon(lancet(x, z, w, h, 0.5, n + 2 if c == "b" else n)), [], z + h - w / 2


def arcade(k, p, q, bays, sill=0.95, t=0.7, top=WALK, bottom=0.0, width=0.0, strips=True):
    """Wall on the line p-q (its outer face), as thick as t; bays: one letter for each bay (see opening, '.' is plain). width: distance to the wall opposite, for the ribs of the vault."""
    n = 4 if k.lod == 0 else 2
    with k.along(p, q) as L:
        s = L / len(bays)
        shapes = [(c, s * (i + 0.5), *opening(c, s * (i + 0.5), s, sill, n)) for i, c in enumerate(bays) if c != "."]
        wall = box(0, bottom, L, top)
        with k.use("wall"):
            slab(k, wall.difference(shapely.union_all([g for _, _, g, _, _ in shapes])) if shapes else wall, 0, t)
        for c, x, g, cols, spring in shapes:
            for cx, cz, h in cols:
                colonnette(k, cx, t / 2, cz, h)
            if c in "dw":
                with k.use("door" if c == "d" else "glass"):
                    sheet(k, g, 0.3)
            if k.lod == 0:
                ring = g.buffer(0.2, join_style="mitre").difference(g).intersection(box(0, spring, L, top))
                with k.use("trim"), k.nocollide():
                    relief(k, ring, 0.06)
        if strips:
            with k.use("wall"):
                for i in range(len(bays) + 1):
                    k.box(0.5, 0.16, top - 0.4 - bottom, min(max(s * i, 0.25), L - 0.25), -0.08, bottom)
        if width and k.lod == 0:
            with k.use("vault"):
                for i in range(1, len(bays)):
                    with k.at(s * i, 0, 0, yaw=90):
                        w = width - 2 * t
                        slab(k, box(t, 2.4, t + w, CEIL).difference(Polygon(lancet(width / 2, 0, w - 0.4, CEIL - 0.2, 0.5, 5))), -0.22, 0.22)


def rampart(k, path, z=WALK, h=RAIL, closed=False, t=0.42, base=0.0, trimmed=True, slots=True):
    """Parapet with narrow slots along a path, outer face on the line; base: plain height below the slots."""
    for p, q in runs(path, closed):
        with k.along(p, q) as L:
            wall = box(0, z, L, z + base + h - 0.2)
            if k.lod == 0 and slots and L > 0.7:
                m = max(1, round(L / 1.7))
                wall = wall.difference(shapely.union_all([box(L * (i + 0.5) / m - 0.07, z + base + 0.22, L * (i + 0.5) / m + 0.07, z + base + 0.7) for i in range(m)]))
            with k.use("wall"):
                slab(k, wall, 0, t)
            with k.use("trim"):
                k.box(L + 0.12, t + 0.14, 0.2, L / 2, t / 2, z + base + h - 0.2, bottom=True)
            if trimmed:
                cornice(k, L, z + base)


def pierced_rail(k, prof, y, t=0.34, h=1.0, low=None, step=1.25, r=0.25, holes=True):
    """Stone parapet along a line in x, z (the slope of a stair): plate with round holes, smooth coping on top. low: lower end of the wall, or None for the line itself."""
    top = [(x, z + h - 0.18) for x, z in prof]
    base = [(x, z - 0.12) for x, z in prof] if low is None else [(prof[0][0], low), (prof[-1][0], low)]
    g = Polygon([*base, *top[::-1]]).buffer(0)
    if holes and k.lod == 0:
        xs, zs = [p[0] for p in prof], [p[1] for p in prof]
        L = xs[-1] - xs[0]
        m = max(1, round(L / step))
        g = g.difference(shapely.union_all([Polygon(circle(x, float(np.interp(x, xs, zs)) + h * 0.45, r, 8, math.pi / 8)) for x in (xs[0] + L * (i + 0.5) / m for i in range(m))]))
    with k.use("wall"):
        slab(k, g, y, y + t)
    with k.use("trim"):
        slab(k, Polygon([*top, *[(x, z + 0.2) for x, z in top[::-1]]]).buffer(0), y - 0.09, y + t + 0.09)


def flight(k, p, q, w, z0, z1, plan):
    """Straight stairs from the lower end p to the upper end q; they lie on the left of this line and are w wide. plan: [(steps, length of the landing after them), ...]
    -> outline of the nosing [(x, z)] for the parapets. The frame of the line stays the caller's business."""
    L = math.dist(p, q)
    count = sum(n for n, _ in plan)
    run, rise = (L - sum(f for _, f in plan)) / count, (z1 - z0) / count
    x, z, prof = 0.0, z0, [(0.0, z0)]
    with k.along(p, q), k.use("step"):
        for n, flat in plan:
            if k.lod == 2:
                k.face([(x, 0, z), (x + n * run, 0, z + n * rise), (x + n * run, w, z + n * rise), (x, w, z)])
            else:
                m = 1 if k.lod == 0 else 3
                for i in range(0, n, m):
                    a, b = x + i * run, z + i * rise
                    k.face([(a, w, b), (a, 0, b), (a, 0, b + m * rise), (a, w, b + m * rise)]); k.face([(a, 0, b + m * rise), (a + m * run, 0, b + m * rise), (a + m * run, w, b + m * rise), (a, w, b + m * rise)])
            x, z = x + n * run, z + n * rise
            prof.append((x, z))
            if flat:
                k.face([(x, 0, z), (x + flat, 0, z), (x + flat, w, z), (x, w, z)])
                x += flat
                prof.append((x, z))
    return prof


def newel(k, x, y, z, h=1.35, lamp=True):
    with k.use("trim"):
        if k.lod:
            k.box(0.75, 0.75, h, x, y, z)
        else:
            k.lathe([(0.52, z), (0.52, z + 0.2), (0.43, z + 0.3), (0.43, z + h - 0.25), (0.54, z + h - 0.12), (0.54, z + h), (0, z + h + 0.1)], 10, x, y, crease=30)
    if lamp:
        old_lamp(k, x, y, z + h + 0.08, 3.4, 14)


def skirt(k, path, z=-0.3, d=0.7, foot=FOOT):
    """Rough wall below a path; it leans out by d down to its foot. Corners are mitred, the ends closed."""
    low = offset(path, -d)
    with k.use("rough"):
        for (p, q), (a, b) in zip(runs(path), runs(low)):
            k.face([(*a, foot), (*b, foot), (*q, z), (*p, z)])
        for p, a, s in ((path[0], low[0], 1), (path[-1], low[-1], -1)):
            k.face([(*a, foot), (*p, z), (*p, foot)][::s])


def niches(k, path, z0, z1, pitch=1.5, depth=0.65, foot=FOOT):
    """Tall blind arches between pilasters under the corner balconies; the rough wall below leans outwards."""
    for p, q in runs(path):
        with k.along(p, q) as L:
            m = max(1, round((L - 0.4) / pitch))
            s = (L - 0.4) / m
            holes = [Polygon(lancet(0.2 + s * (i + 0.5), z0, s - 0.42, z1 - z0 - 0.35, 0.5, 3)) for i in range(m)]
            with k.use("wall"):
                sheet(k, box(0, z0, L, z1).difference(shapely.union_all(holes)))
                for g in holes:
                    rim(k, list(shapely.geometry.polygon.orient(g).exterior.coords)[:-1], 0, depth); sheet(k, g, depth)
            with k.use("trim"):
                string(k, L, z0 - 0.15, 0.12, 0.3)
    skirt(k, path, z0, 0.9, foot)


def balcony(k, path, z=0.0, out=0.35):
    """Edge of a balcony: floor slab with mouldings, parapet with round holes."""
    for p, q in runs(path):
        with k.along(p, q) as L:
            with k.use("trim"):
                k.box(L + 0.2, 0.7, 0.3, L / 2, 0.25, z - 0.3, bottom=True); string(k, L, z - 0.65, 0.1, 0.35)
            dentils(k, L, z - 0.5)
            pierced_rail(k, [(0, z), (L, z)], 0.0, 0.3, 1.0, step=1.15)


# ---- towers ----
def cone(k, r, z, tip, slits=2):
    h = tip - z
    with k.use("trim"):
        k.flat(circle(0, 0, r, 24), z, up=False)
    with k.use("cone"):
        shape = ((1.0, 0.0), (1.02, 0.012), (0.9, 0.07), (0.73, 0.18), (0.54, 0.34), (0.21, 0.70), (0.045, 0.945)) if k.lod == 0 else ((1.02, 0.0), (0.73, 0.18), (0.4, 0.48), (0.0, 1.0))
        k.lathe([(r * a, z + h * b) for a, b in shape], 28, crease=12)
    if k.lod:
        return
    with k.use("trim"), k.nocollide():
        k.sphere(r * 0.085, z=tip - r * 0.07, n=10); k.lathe([(r * 0.05, z + h * 0.94), (r * 0.09, z + h * 0.95), (r * 0.04, z + h * 0.965)], 8)
    if k.lod == 0:
        with k.use("inside"), k.nocollide():
            for _ in k.ring(4, r * 0.455, 20):
                k.box(0.14, 0.3, 0.55, 0, 0.13, z + h * 0.42)


def eaves(k, r, z):
    """Cornice of a tower: two rows of blocks between round mouldings."""
    with k.use("trim"), k.nocollide():
        k.lathe([(r * 0.90, z - 1.0), (r * 0.94, z - 0.9), (r * 0.94, z - 0.72), (r * 0.97, z - 0.6), (r * 0.97, z - 0.3), (r * 1.02, z - 0.16), (r * 1.02, z)] if k.lod == 0 else [(r * 0.9, z - 1.0), (r * 1.02, z - 0.2), (r * 1.02, z)], 28, crease=30)
    if k.lod == 0:
        n = 26
        with k.use("trim"), k.nocollide():
            for z1, r1 in ((z - 0.70, r * 0.945), (z - 0.34, r * 0.975)):
                for _ in k.ring(n, r1):
                    k.box(r * 0.12, 0.18, 0.15, 0, 0.02, z1, bottom=True, top=False)


def drum(k, r, z0, z1, pattern, sill, head, t=0.5, share=0.7, start=0.0):
    """Round wall of flat pieces, one letter each: o open arch, p open arch down to the floor, g glazed arch, else plain."""
    n = len(pattern)
    hw = r * math.tan(math.pi / n)
    for i, _ in enumerate(k.ring(n, r, start)):                      # not zip(): the frame of the last piece would stay in force
        c, wall = pattern[i], box(-hw, z0, hw, z1)
        if c in "ogp":
            low = z0 if c == "p" else sill
            hole = Polygon(lancet(0, low, 2 * hw * share, head - low, 0.5, 3 if k.lod == 0 else 2))
            with k.use("wall"):
                slab(k, wall.difference(hole), 0, t)
            if c == "g":
                with k.use("glass"):
                    sheet(k, hole, t * 0.6)
        else:
            with k.use("wall"):
                sheet(k, wall); sheet(k, wall, t, back=True)


def small_tower(k, x, y, r, z0, tip, eave, pattern, sill, head, start=0.0, foot=None, rows=()):
    """Round tower with a ring of arches and a hollow-sided stone cone."""
    with k.at(x, y):
        with k.use("wall"):
            if foot is not None:
                k.lathe([(r, foot), (r, z0)], 32)
            k.flat(circle(0, 0, r, 24), z0); k.flat(circle(0, 0, r, 24), eave - 1.0, up=False)
        drum(k, r, z0, eave - 0.95, pattern, sill, head, start=start)
        n = len(pattern)
        for i, _ in enumerate(k.ring(n, r / math.cos(math.pi / n), start + 180 / n)):
            if pattern[i] in "og" or pattern[(i + 1) % n] in "og":
                colonnette(k, 0, 0.0, sill, head - sill - 0.35, 0.12)
        with k.use("trim"):
            k.lathe([(r, sill - 0.35), (r + 0.16, sill - 0.25), (r + 0.16, sill - 0.12), (r, sill)], 32, crease=30)
        eaves(k, r * 1.06, eave); cone(k, r * 1.09, eave, tip)


def curved_stairs(k, x, y, r0, r1, a0, a1, z1, n):
    """Steps around a tower from z = 0 at angle a0 up to z1 at a1; outer parapet with round holes."""
    with k.at(x, y):
        pt = lambda r, a, z: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)
        d, rise = (a1 - a0) / n, z1 / n
        m = 1 if k.lod == 0 else 4
        with k.use("step"):
            for i in range(0, n, m):
                a, b, z = a0 + i * d, a0 + (i + m) * d, i * rise
                k.face([pt(r1, a, z), pt(r1, a, z + m * rise), pt(r0, a, z + m * rise), pt(r0, a, z)][::1 if d > 0 else -1])
                k.face([pt(r0, a, z + m * rise), pt(r1, a, z + m * rise), pt(r1, b, z + m * rise), pt(r0, b, z + m * rise)][::1 if d > 0 else -1])
        c = 3 if k.lod == 0 else 6
        for i in range(0, n, c):
            p, q = pt(r1, a0 + i * d, 0)[:2], pt(r1, a0 + (i + c) * d, 0)[:2]
            if d < 0:
                raise ValueError("the stairs must turn to the left, seen from above")
            with k.along(p, q) as L:
                pierced_rail(k, [(0, i * rise + 0.1), (L, (i + c) * rise + 0.1)], -0.15, 0.32, 1.0, low=-1.5, step=2.0)
        newel(k, *pt((r0 + r1) / 2 + 1.1, a0 - 5, 0), lamp=True)


# ---- the two wings ----
S_FRONT = [(-61.37, -12.53), (-35.17, -6.70), (-28.85, -5.11), (-27.53, -0.86), (-27.97, 2.34)]
S_YARD = [(-32.5, 3.21), (-34.64, 2.57), (-36.67, 0.92), (-62.31, -5.49), (-66.55, 11.32)]
N_FRONT = [(10.12, 1.52), (10.81, -2.51), (15.45, -4.91), (18.88, -5.29), (56.15, -15.79)]
BASTION = [(-67.89, -8.76), (-70.34, -11.04), (-70.79, -12.49), (-70.65, -14.47), (-69.23, -16.73), (-67.2, -17.79), (-64.64, -17.7), (-62.63, -16.42), (-61.71, -15.03), (-61.37, -12.53)]
CORNER = [(56.15, -15.79), (59.31, -17.36), (62.02, -20.36), (68.33, -21.54), (72.79, -18.88), (74.49, -11.2), (72.08, -7.34)]
YARD_EDGE = [(68.89, 3.71), (63.41, 3.76), (57.66, 1.64), (52.82, -2.78), (50.44, -6.94)]
SOUTH = [(-71.4, 10.29), *BASTION[:-1], *S_FRONT, (-26.01, 10.98), (-29.29, 14.18), *S_YARD]
NORTH_FRONT = [(9.72, 11.87), (10.89, 6.02), *N_FRONT, (50.44, -6.94), (17.6, 3.51), (14.74, 3.58), (13.25, 13.33)]
NORTH_ARM = [(72.08, -7.34), (75.7, 18.16), (70.51, 14.14), (68.89, 3.71)]


def gate(k, outer, inner, c0, c1):
    """Great arch over the top of the stairs: outer and inner wall (each a line), place of its axis on them, vault between, raised parapet."""
    n = 8 if k.lod == 0 else 4
    arcs = []
    for (p, q), c in ((outer, c0), (inner, c1)):
        a = lancet(c, 0, 5.0, 5.05, 0.5, n)
        with k.along(p, q) as L:
            with k.use("wall"):
                sheet(k, box(0, -1.4, L, WALK).difference(Polygon(a)))
            with k.use("trim"):
                if k.lod == 0:
                    relief(k, Polygon(lancet(c, 0, 6.3, 5.7, 0.5, n)).difference(Polygon(a)).intersection(box(0, 2.6, L, WALK - 0.45)), 0.09)
                for s in (-1, 1):
                    k.box(0.75, 0.3, 0.26, c + s * 2.85, -0.05, 2.35, bottom=True)
            arcs.append([(k.M @ [x, 0, z, 1])[:3] for x, z in a])
        rampart(k, [p, q], base=RAIL)
    a, b = arcs
    m = len(a)
    inv = np.linalg.inv(k.M)
    back = lambda p: tuple((inv @ [*p, 1])[:3])
    b = [b[(1 - i) % m] for i in range(m)]                           # the inner wall is seen from the other side: its corners run the other way round
    with k.use("vault"):
        for i in range(1, m):
            k.face([back(a[i]), back(a[(i + 1) % m]), back(b[(i + 1) % m]), back(b[i])])


def south_wing(k):
    arcade(k, (-71.4, 10.29), (-67.89, -8.76), "tttt", width=5.0)
    arcade(k, *S_FRONT[0:2], "tttttt", width=7.2)
    arcade(k, *S_FRONT[1:3], "t", 0.0); arcade(k, *S_FRONT[2:4], "t", 0.0); arcade(k, *S_FRONT[3:5], "s", 0.95)
    arcade(k, *S_YARD[0:2], "s", 0.5); arcade(k, *S_YARD[1:3], "s", 0.5); arcade(k, *S_YARD[2:4], "tbttbt", 0.5); arcade(k, *S_YARD[3:5], "ttbt", 0.5)
    for p, q in runs(BASTION):
        arcade(k, p, q, "s" if math.dist(p, q) > 2.2 else ".", strips=False)
    gate(k, ((-27.97, 2.34), (-26.01, 10.98)), ((-29.29, 14.18), (-32.5, 3.21)), 6.1, 5.4)
    with k.use("wall"):
        with k.along((-26.01, 10.98), (-29.29, 14.18)) as L:
            sheet(k, box(0, 0, L, WALK + 2 * RAIL - 0.1))
        with k.along((-32.5, 3.21), (-27.97, 2.34)) as L:             # end of the arcade at the gate
            sheet(k, box(0, 0, L, WALK))
    with k.use("floor"):
        k.flat(SOUTH, 0.0); k.flat(SOUTH, WALK)
    with k.use("vault"):
        k.flat(Polygon(SOUTH).difference(box(-33, 3.3, -25, 15)), CEIL, up=False)
    rampart(k, [(-71.4, 10.29), (-67.89, -8.76)]); rampart(k, BASTION); rampart(k, S_FRONT); rampart(k, S_YARD)
    skirt(k, [(-71.4, 10.29), *BASTION, *S_FRONT[1:], (-27.4, 5.0)])
    with k.use("trim"):
        for p, q in runs([(-71.4, 10.29), *BASTION, *S_FRONT[1:]]):
            with k.along(p, q) as L:
                string(k, L, -0.35, 0.22, 0.4)
    small_tower(k, -31.0, -1.9, 3.05, WALK, 19.6, 10.4, "ooosooosooosooos", 7.6, 9.2, 11.25)
    small_tower(k, -66.1, -13.0, 3.1, WALK, 20.3, 10.6, "ooosooosooosooos", 7.7, 9.3)
    # corner balcony towards the river
    edge = [(-35.9, -8.6), (-27.5, -6.5), (-25.8, -1.0), (-26.2, 1.8)]
    ring = [(-36.3, -7.0), *edge, (-27.9, 1.6), *S_FRONT[1:4][::-1]]
    with k.use("floor"):
        k.flat(ring, 0.01)
    with k.use("trim"):
        k.flat(ring, -0.3, up=False)
    balcony(k, [ring[0], *edge, ring[5]]); niches(k, [(-36.1, -6.95), (-35.8, -8.2), (-27.75, -6.15), (-26.15, -0.95), (-26.5, 1.6), (-27.8, 1.75)], -6.4, -0.6)


def pavilion(k):
    """Porch of the covered stairs beside the south-west tower: three carved arches, low roof of stone slabs."""
    with k.at(-65.9, 17.3, 0, yaw=8):
        a = 2.05
        for i, _ in enumerate(k.ring(4, a)):
            hole = Polygon(lancet(0, 0, 2.5, 3.35, 0.5, 6 if k.lod == 0 else 3))
            with k.use("wall"):
                slab(k, box(-a, 0, a, 4.2).difference(hole), 0, 0.55)
            if k.lod == 0:
                with k.use("trim"):
                    relief(k, Polygon(lancet(0, 0, 3.3, 3.75, 0.5, 6)).difference(hole).intersection(box(-3, 2.1, 3, 5)), 0.08)
                    for s in (-1, 1):
                        colonnette(k, s * 1.4, -0.12, 0.7, 1.45, 0.13)
            with k.use("trim"):
                string(k, 2 * a, 3.95, 0.28, 0.35, -a)
        with k.use("vault"):
            k.flat(box(-a, -a, a, a), 3.9, up=False)
        with k.use("cone"):
            for i in range(5):
                k.frustum(box(-a - 0.3 + 0.42 * i, -a - 0.3 + 0.42 * i, a + 0.3 - 0.42 * i, a + 0.3 - 0.42 * i), 0.3, 0.88, 4.3 + 0.32 * i)
        with k.use("trim"):
            k.flat(box(-a - 0.3, -a - 0.3, a + 0.3, a + 0.3), 4.3, up=False); k.sphere(0.3, z=6.1)


def south_west_tower(k):
    """Largest tower of the south wing: groups of three narrow arches in shallow frames; stairs curl round it to the walkway."""
    x, y, r, eave = -70.0, 16.0, 3.45, 10.9
    with k.at(x, y):
        with k.use("wall"):
            k.lathe([(r, FOOT), (r, 0), (r, 6.7)], 32); k.flat(circle(0, 0, r, 24), WALK); k.flat(circle(0, 0, r, 24), eave - 1.0, up=False)
        n = 8
        hw = r * math.tan(math.pi / n)
        for _ in k.ring(n, r):
            holes = [Polygon(lancet(d * 0.72, 7.6, 0.52, 1.85, 0.5, 3 if k.lod == 0 else 2)) for d in (-1, 0, 1)]
            g = shapely.union_all([*holes, box(-0.8, 7.6, 0.8, 9.15)])
            with k.use("wall"):
                slab(k, box(-hw, 6.7, hw, eave - 0.95).difference(g), 0.1, 0.55)
                k.box(0.42, 0.24, 3.2, -hw + 0.1, 0.05, 6.7)
            for d in (-0.36, 0.36):
                colonnette(k, d, 0.32, 7.6, 1.55, 0.1)
        with k.use("trim"):
            k.lathe([(r, 6.6), (r + 0.14, 6.7), (r + 0.14, 6.95), (r - 0.05, 7.1)], 32, crease=30)
        eaves(k, r * 1.08, eave); cone(k, r * 1.12, eave, 21.0)
        with k.use("door"), k.at(yaw=145):
            sheet(k, lancet(0, 0, 0.95, 2.3, 0.5, 3), -r - 0.02)
    curved_stairs(k, x, y, 3.5, 5.5, 72, 232, WALK, 36)
    pavilion(k)


def north_wing(k):
    arcade(k, *N_FRONT[0:2], "t"); arcade(k, *N_FRONT[1:3], "t"); arcade(k, *N_FRONT[2:4], "s"); arcade(k, *N_FRONT[3:5], "ttttttttt", width=8.1)
    arcade(k, (50.44, -6.94), (17.6, 3.51), "tbtbtbtb", 0.5); arcade(k, (17.6, 3.51), (14.74, 3.58), "s", 0.5)
    gate(k, ((9.72, 11.87), (10.89, 6.02)), ((14.74, 3.58), (13.25, 13.33)), 2.98, 6.1)
    with k.use("wall"):
        with k.along((13.25, 13.33), (9.72, 11.87)) as L:
            sheet(k, box(0, 0, L, WALK + 2 * RAIL - 0.1))
        with k.along((10.89, 6.02), (10.12, 1.52)) as L:
            sheet(k, box(0, 0, L, WALK))
        for a, b in (((10.89, 6.02), (14.74, 3.58)), ((56.15, -15.79), (50.44, -6.94))):   # ends of the arcade
            with k.along(a, b) as L:
                slab(k, box(0, 0, L, WALK), 0, 0.3)
    with k.use("floor"):
        k.flat(NORTH_FRONT, 0.0); k.flat(NORTH_FRONT, WALK)
    with k.use("vault"):
        k.flat(Polygon(NORTH_FRONT).difference(box(9, 5.9, 16, 15)), CEIL, up=False)
    rampart(k, [(10.89, 6.02), *N_FRONT]); rampart(k, [(50.44, -6.94), (17.6, 3.51), (14.74, 3.58)])
    skirt(k, [(10.89, 6.02), *N_FRONT, *CORNER[1:], (75.7, 18.16)])
    with k.use("trim"):
        for p, q in runs([*N_FRONT, *CORNER[1:]]):
            with k.along(p, q) as L:
                string(k, L, -0.35, 0.22, 0.4)
    small_tower(k, 14.6, -0.6, 3.05, WALK + 1.2, 19.6, 10.7, "ooosooosooosooos", 7.9, 9.55, 11.25)
    with k.use("wall"), k.at(14.6, -0.6):
        k.prism(circle(0, 0, 3.6, 8, math.pi / 8), WALK, WALK + 1.2)
    # north arm: rooms below, walkway above, tower with curling stairs at its end
    arcade(k, (70.51, 14.14), (68.89, 3.71), "dbd", t=0.6); arcade(k, *CORNER[-1:], (75.7, 18.16), "wwwwww", t=0.5)
    with k.use("inside"):
        with k.along((72.2, 14.0), (70.9, 3.7)) as L:
            sheet(k, box(0, 0, L, CEIL))
    with k.use("floor"):
        k.flat(NORTH_ARM, 0.0); k.flat(NORTH_ARM, WALK)
    rampart(k, [(72.08, -7.34), (75.7, 18.16)]); rampart(k, [(70.2, 12.1), (68.89, 3.71)])
    x, y = 71.8, 17.8
    small_tower(k, x, y, 3.0, WALK, 17.8, 9.4, "ooooooooss", 6.8, 8.35, 0, FOOT)
    if k.lod < 2:
        with k.at(x, y):
            for _ in k.ring(4, 2.55, 45):                            # pointed dormers on the cone
                with k.use("trim"):
                    slab(k, Polygon([(-0.55, 9.9), (0.55, 9.9), (0.55, 11.3), (0, 12.5), (-0.55, 11.3)]).difference(Polygon(lancet(0, 10.2, 0.5, 1.2, 0.5, 3))), 0, 1.4)
                    k.pyramid(box(-0.1, 0, 0.1, 0.2), 1.0, 12.3)
                with k.use("inside"):
                    sheet(k, box(-0.4, 10.1, 0.4, 11.5), 0.3)
    curved_stairs(k, x, y, 3.05, 4.9, 95, 250, WALK, 36)


# ---- the great tower ----
def great_tower(k):
    upper = shapely.union_all([Polygon(circle(*T, 6.86, 24, math.radians(YARD - 90 + 7.5))), Polygon([(60.4, -18.6), *CORNER[2:], (69.5, -6.0), T])]).buffer(0)
    lower = Polygon([*CORNER, *offset(YARD_EDGE, SIDE)]).buffer(0)       # the strip along the edge belongs to the side flights
    with k.use("floor"):
        k.flat(lower, WALK); k.flat(upper, UPPER)
    # wall of the upper terrace, seen from the courtyard and from the river
    ring = list(shapely.geometry.polygon.orient(upper.simplify(0.05)).exterior.coords)[:-1]
    for p, q in runs(ring, True):
        L = math.dist(p, q)
        with k.along(p, q), k.use("wall"):
            sheet(k, box(0, WALK - 0.2, L, UPPER))
        m = (np.array(p) + q) / 2 - T
        if np.hypot(*m) > 8.5 and L > 3 and k.lod < 2:
            with k.along(p, q):
                for i in range(max(1, int(L / 2.4))):
                    x = L * (i + 0.5) / max(1, int(L / 2.4))
                    for z, h in ((1.6, 2.1), (6.4, 1.9)):
                        g = lancet(x, z, 0.85, h, 0.5, 3)
                        with k.use("glass"):
                            sheet(k, g, -0.02)
                        if k.lod == 0:
                            with k.use("trim"):
                                relief(k, Polygon(lancet(x, z - 0.15, 1.25, h + 0.35, 0.5, 3)).difference(Polygon(g)), 0.1)
    door = np.array([math.cos(math.radians(YARD - 90)), math.sin(math.radians(YARD - 90))])
    for p, q in runs(ring, True):
        m = (np.array(p) + q) / 2 - T
        if m @ door < 6.7:                                           # open where the stairs arrive
            rampart(k, [p, q], UPPER)
    with k.use("wall"):
        for p, q in runs(CORNER):
            with k.along(p, q) as L:
                sheet(k, box(0, -0.3, L, WALK))
    rampart(k, CORNER[:2])
    with k.at(*T, yaw=YARD):
        stairs_of_the_tower(k)
    with k.at(*T):
        r = 3.9
        drum(k, r, UPPER, GALLERY - 0.4, "psoosooosoos", UPPER + 0.75, UPPER + 3.2, 0.6, 0.76, YARD - 90)
        with k.use("inside"):
            k.flat(circle(0, 0, r, 24), GALLERY - 0.5, up=False)
        with k.use("trim"):
            k.lathe([(r, 12.2), (r + 0.12, 12.3), (r + 0.12, 12.5), (r + 0.45, 13.1), (r + 0.45, GALLERY)], 32, crease=30)
        if k.lod == 0:
            with k.use("trim"), k.nocollide():
                for _ in k.ring(36, r + 0.3):
                    k.box(0.26, 0.4, 0.5, 0, 0.1, 12.55, bottom=True)
        g = r + 0.45
        with k.use("floor"):
            k.flat(circle(0, 0, g, 32), GALLERY)
        rampart(k, circle(0, 0, g, 24), GALLERY, closed=True, trimmed=False)
        # cone with a ring of pointed dormers
        with k.use("cone"):
            k.lathe([(3.0, GALLERY), (2.92, GALLERY + 0.8), (2.35, 17.2), (1.3, 21.0), (0.4, 24.2)], 32, crease=12)
        with k.use("trim"):
            k.lathe([(0.4, 24.1), (0.52, 24.2), (0.3, 24.45), (0.2, 24.6)], 10); k.sphere(0.36, z=24.95, n=10); k.box(0.12, 0.12, 0.5, z=25.2)
            for _ in k.ring(8, 3.02):
                if k.lod < 2:
                    slab(k, Polygon([(-0.72, GALLERY), (0.72, GALLERY), (0.72, 15.7), (0, 17.1), (-0.72, 15.7)]).difference(Polygon(lancet(0, GALLERY + 0.1, 0.72, 1.75, 0.5, 3))), 0, 1.1)
            for _ in k.ring(8, 2.95, 22.5):
                k.box(0.26, 0.26, 3.2, 0, 0, GALLERY); k.pyramid(box(-0.2, -0.2, 0.2, 0.2), 0.6, GALLERY + 3.2)
        with k.use("glass"):
            for _ in k.ring(8, 2.98):
                sheet(k, box(-0.5, GALLERY, 0.5, 15.5), 0.25)
        if k.lod == 0:
            with k.use("inside"):
                for _ in k.ring(4, 1.32, 20):
                    k.box(0.14, 0.3, 0.6, 0, 0.1, 20.6)
    with k.at(*TURRET):
        r = 1.85
        with k.use("wall"):
            k.lathe([(r + 0.25, WALK), (r + 0.25, 8.9), (r, 9.3), (r, 15.0)], 24, crease=30)
        with k.use("trim"):
            for z in (12.6, 15.0):
                k.lathe([(r, z), (r + 0.18, z + 0.1), (r + 0.18, z + 0.3), (r, z + 0.4)], 24, crease=30)
            k.lathe([(r + 0.1, 15.3), (r + 0.28, 15.7), (r + 0.28, 15.95)], 24, crease=30)
            for _ in k.ring(10, r + 0.05):
                if k.lod < 2:
                    slab(k, Polygon([(-0.55, 15.9), (0.55, 15.9), (0, 17.5)]), 0, 0.5)
        with k.use("glass"):
            for _ in k.ring(8, r + 0.03):
                sheet(k, lancet(0, 13.4, 0.5, 1.35, 0.5, 3))
        with k.use("inside"):
            for _ in k.ring(3, r + 0.02, 40):
                k.box(0.2, 0.04, 0.8, 0, 0, 10.7)
        with k.use("cone"):
            k.lathe([(r + 0.28, 15.95), (1.5, 16.5), (0.75, 18.4), (0.6, 18.6), (0.6, 19.3), (0.8, 19.4), (0.12, 21.3)], 24, crease=30)
        with k.use("trim"):
            k.sphere(0.2, z=21.5, n=8)


def offset(path, d):
    """The path moved to its left by d, corners mitred."""
    p = np.asarray(path, float)
    u = np.diff(p, axis=0)
    u /= np.hypot(*u.T)[:, None]
    n = np.column_stack([-u[:, 1], u[:, 0]])
    m = np.vstack([n[:1], (n[:-1] + n[1:]) / (1 + (n[:-1] * n[1:]).sum(1))[:, None], n[-1:]])
    return [tuple(q) for q in p + m * d]


def side_flight(k, path, w, z0, z1, n, length):
    """Stairs along the edge of the podium, going up to the right; pierced parapet outside. What is longer than `length` stays level."""
    lengths = [math.dist(p, q) for p, q in runs(path)]
    done, i0 = 0.0, 0
    for (p, q), L in zip(runs(path), lengths):
        go = min(L, length - done)
        i1 = n if done + L >= length - 1e-6 else round(n * (done + go) / length)
        a, b = z0 + (z1 - z0) * i0 / n, z0 + (z1 - z0) * i1 / n
        u = (np.array(q) - p) / L
        prof = [(0, a), (L, a)]
        if go > 0.1:
            prof = flight(k, p, tuple(p + u * go), w, a, b, [(i1 - i0, 0.0)])
            if L > go + 0.05:
                prof.append((L, b))
        with k.along(p, q):
            if L > go + 0.05:
                with k.use("floor"):
                    k.face([(max(go, 0), 0, b), (L, 0, b), (L, w, b), (max(go, 0), w, b)])
            pierced_rail(k, prof, -0.02, 0.36, 1.0, low=-1.0, step=1.25)
        done, i0 = done + L, i1


def stairs_of_the_tower(k):
    """Stairs on the courtyard side, in a frame whose -y looks into the courtyard: nine steps up to a landing, two flights along the edge of the podium to the walkway,
    behind them two flights to the door of the tower."""
    a = math.radians(YARD)
    turn = lambda p: (float((p[0] - T[0]) * math.cos(a) + (p[1] - T[1]) * math.sin(a)), float(-(p[0] - T[0]) * math.sin(a) + (p[1] - T[1]) * math.cos(a)))
    e = [turn(p) for p in YARD_EDGE]                                 # from left to right, seen from the courtyard
    w, z, n, run = SIDE, 1.35, 9, 0.34
    xa, xb = e[2][0] + 0.1, e[2][0] + 4.0                            # the stair in the middle
    y = e[2][1]
    with k.use("step"):
        with k.at((xa + xb) / 2, y - n * run, 0):
            k.stairs(xb - xa, n, z / n, run)
        k.flat(box(xa - 0.3, y - 0.05, xb + 0.3, y + w + 0.2), z)
    for x in (xa - 0.3, xb):
        with k.along((x, y - n * run), (x, y)):
            pierced_rail(k, [(0, 0.05), (n * run, z + 0.05)], -0.3, 0.3, 1.0, low=-1.0, step=1.4)
    for x in (xa - 0.15, xb + 0.15):
        newel(k, x, y - n * run - 0.35, 0)
    side_flight(k, [(xb, e[2][1] - 0.05), e[3], e[4]], w, z, WALK, 30, 7.4)
    for s in k.mirrored("x"):
        if s < 0:
            m = [(-p[0], p[1]) for p in e]
            side_flight(k, [(-xa, e[2][1]), m[1], m[0]], w, z, WALK, 30, 9.0)
    # wall of the podium behind the flights
    back = offset(e, w)
    for p, q in runs(back):
        with k.along(p, q) as L:
            m = int((L - 0.6) / 1.9)
            holes = [Polygon(lancet(L * (i + 0.5) / m + d, 3.3, 0.5, 1.35, 0.5, 3)) for i in range(m) for d in (-0.34, 0.34)] if k.lod == 0 else []
            with k.use("wall"):
                sheet(k, box(0, -0.5, L, WALK).difference(shapely.union_all(holes)) if holes else box(0, -0.5, L, WALK))
            with k.use("trim"):
                for h in holes:
                    rim(k, list(shapely.geometry.polygon.orient(h).exterior.coords)[:-1], 0, 0.3)
            with k.use("glass"):
                for h in holes:
                    sheet(k, h, 0.3)
    rampart(k, back)
    # upper pair of flights before the round wall
    y0, y1, half, m, run = -8.95, -7.15, 0.95, 18, 0.3
    top = half + m * run
    with k.use("step"):
        k.flat(box(-half, y0, half, -6.5), UPPER)
    for s in k.mirrored("x"):
        with k.use("step"):                                          # climbing towards the middle
            for i in range(m if k.lod == 0 else 3):
                j = m if k.lod == 0 else 3
                xs, zs, r = top - i * (top - half) / j, WALK + i * (UPPER - WALK) / j, (UPPER - WALK) / j
                d = (top - half) / j
                k.face([(xs, y0, zs), (xs, y1, zs), (xs, y1, zs + r), (xs, y0, zs + r)]); k.face([(xs - d, y0, zs + r), (xs, y0, zs + r), (xs, y1, zs + r), (xs - d, y1, zs + r)])
        prof = [(half, UPPER), (top, WALK)]
        with k.at(0, y0, 0):
            pierced_rail(k, [(0, UPPER), *prof] if s > 0 else prof, 0.0, 0.34, 1.0, low=WALK - 0.1, step=1.2)
            if s < 0:
                pierced_rail(k, [(0, UPPER), (half, UPPER)], 0.0, 0.34, 1.0, low=WALK - 0.1, holes=False)
        with k.at(0, y1, 0):
            pierced_rail(k, prof, -0.17, 0.34, 1.0, low=WALK - 0.1, holes=False)
        newel(k, top + 0.35, y0 + 0.2, WALK, 1.2, lamp=False)
    with k.at(0, y0 - 0.02, 0):
        with k.use("glass"):
            sheet(k, lancet(0.0, WALK + 0.1, 0.9, 2.0, 0.5, 4))
            for d in (-1.9, 1.9):
                sheet(k, lancet(d, WALK + 0.5, 0.5, 1.25, 0.5, 3))
    old_lamp(k, -half - 0.1, y0 - 0.0, UPPER + 1.0, 3.2, 14); old_lamp(k, half + 0.1, y0 - 0.0, UPPER + 1.0, 3.2, 14)


# ---- the great stairs ----
def great_stairs(k):
    long = [(15, 1.0), (15, 1.0), (15, 0.0)]
    # upper flight in the north: outer parapet on the river side, the wall of the arcade on the other
    u = np.array([14.7, 3.1]) / math.hypot(14.7, 3.1)
    p = np.array([-4.4, 3.1])
    q = p + 15.0 * u
    prof = flight(k, tuple(p), tuple(q), 5.75, LANDING, 0.0, long)
    with k.along(tuple(p), tuple(q)):
        pierced_rail(k, [*prof, (15.75, 0.0)], 0.0, 0.45, 1.0, low=FOOT, holes=False)
        pierced_rail(k, prof, 5.15, 0.4, 0.55, holes=False)
    # upper flight in the south: the line runs along the arcade wall
    v = np.array([-0.987, 0.162])
    p = np.array([-13.0, 8.95])
    q = p + 15.0 * v
    prof = flight(k, tuple(p), tuple(q), 5.85, LANDING, 0.0, long)
    with k.along(tuple(p), tuple(q)):
        arch = Polygon(lancet(8.6, LANDING - 1.65, 4.6, 5.1, 0.5, 6 if k.lod == 0 else 3))
        top = [(x, z + 0.82) for x, z in prof]
        g = Polygon([(0, FOOT), (15.0, FOOT), *top[::-1]]).difference(arch)
        with k.use("wall"):
            slab(k, g, 5.4, 5.85)
        with k.use("trim"):
            slab(k, Polygon([*top, *[(x, z + 0.2) for x, z in top[::-1]]]).buffer(0), 5.31, 5.94)
        with k.use("inside"):
            sheet(k, arch, 5.0, back=True)
        with k.use("trim"):
            slab(k, Polygon(lancet(8.6, LANDING - 1.65, 5.4, 5.5, 0.5, 6)).difference(arch).intersection(box(0, LANDING + 0.65, 15, 0)), 5.85, 5.95)
    with k.use("floor"):
        k.flat([(-13.0, 3.1), (-4.4, 3.1), (-4.5, 9.0), (-13.0, 9.0)], LANDING)
        k.flat([(-28.6, 5.0), (-27.3, 5.0), (-26.2, 11.3), (-28.6, 11.6)], 0.0)
        k.flat([(9.9, 5.9), (11.5, 5.9), (11.0, 12.0), (9.4, 12.0)], 0.0)
    # lower flight straight down towards the river
    prof = flight(k, (-4.4, -16.3), (-4.4, 3.1), 8.6, PLATFORM, LANDING, [(15, 2.05), (15, 2.05), (15, 0.0)])
    with k.along((-4.4, -16.3), (-4.4, 3.1)):
        for y in (0.0, 8.15):
            pierced_rail(k, prof, y, 0.45, 1.0, low=FOOT, holes=False)
    for x in (-4.6, -12.8):
        newel(k, x, 3.0, LANDING, 1.5)
    with k.at(MID, 0, 0):
        lower_stairs(k)


def lower_stairs(k):
    """Platform behind the gabled wall with the great arch, two pairs of flights at its sides, five steps to the street."""
    front, back, h = -21.7, -16.6, 4.3
    n = 7 if k.lod == 0 else 3
    arch = lancet(0, LOW, 4.8, 5.1, 0.5, n)
    top = PLATFORM + RAIL
    with k.use("floor"):
        k.flat(box(-5.5, front + 0.4, 5.5, back + 0.4), PLATFORM); k.flat(box(-5.5, -27.0, 5.5, front + 6.0), LOW)
    # gabled wall with ringed arch and round windows
    outline = [(-14.2, FOOT), (14.2, FOOT), (14.2, TURN + RAIL), (12.7, TURN + RAIL), (5.5, top), (-5.5, top), (-12.7, TURN + RAIL), (-14.2, TURN + RAIL)]
    eye = PLATFORM - 3.6                                              # height of the round windows
    eyes = [Polygon(circle(s * 6.4, eye, 0.55, 14 if k.lod == 0 else 8)) for s in (-1, 1)]
    with k.at(0, front):
        with k.use("wall"):
            slab(k, Polygon(outline).difference(shapely.union_all([Polygon(arch), *eyes])), 0, 0.5)
        with k.use("trim"):
            rail = [(-14.2, TURN + RAIL), (-12.7, TURN + RAIL), (-5.5, top), (5.5, top), (12.7, TURN + RAIL), (14.2, TURN + RAIL)]
            slab(k, Polygon([*rail, *[(x, z + 0.2) for x, z in rail[::-1]]]), -0.1, 0.6)
            for r0, r1, d in ((2.4, 2.75, 0.10), (2.75, 3.1, 0.2), (3.1, 3.4, 0.3)):
                if k.lod == 0:
                    spring = LOW + 5.1 - 2.4
                    ring = Polygon(lancet(0, spring - 0.01, 2 * r1, r1 + 0.01, 0.5, 8)).difference(Polygon(lancet(0, spring - 1, 2 * r0, r0 + 1, 0.5, 8)))
                    relief(k, ring, d)
            for s in (-1, 1):
                for x, z in ((2.62, LOW), (3.05, LOW)):
                    k.box(0.36, 0.3, 2.7, s * x, -0.1, z)
                if k.lod == 0:
                    relief(k, Polygon(circle(s * 6.4, eye, 0.95, 14)).difference(Polygon(circle(s * 6.4, eye, 0.55, 14))), 0.12)
                k.box(0.95, 0.3, 1.5, s * 4.0, -0.08, top - 1.0)
            k.box(0.95, 0.3, 1.5, 0, -0.08, top - 1.0)
        with k.use("inside"):
            for g in eyes:
                sheet(k, g, 0.4)
            # hall behind the arch
            sheet(k, box(-3.6, LOW, 3.6, LOW + 5.6), 6.0); k.face([(-3.6, 6.0, LOW), (-3.6, 0.5, LOW), (-3.6, 0.5, LOW + 5.6), (-3.6, 6.0, LOW + 5.6)][::-1])
            k.face([(3.6, 6.0, LOW), (3.6, 0.5, LOW), (3.6, 0.5, LOW + 5.6), (3.6, 6.0, LOW + 5.6)]); k.flat(box(-3.6, 0.5, 3.6, 6.0), LOW + 5.6, up=False)
    k.lamp(0, front + 3.0, LOW + 4.4, 10)
    for s in k.mirrored("x"):
        # from the platform down to the turn
        prof = flight(k, (12.7, back), (5.5, back), front * -1 + back - 0.5, TURN, PLATFORM, [(SIDE_STEPS, 0.0)])
        with k.along((12.7, back), (5.5, back)):
            pierced_rail(k, prof, 0.0, 0.42, 1.0, low=FOOT)
        with k.use("floor"):
            k.flat(box(12.7, -26.9, 19.4, back), TURN)
        # from the turn down to the lower platform, in front of the wall
        prof = flight(k, (5.5, -26.9), (12.7, -26.9), 26.9 + front, LOW, TURN, [(SIDE_STEPS, 0.0)])
        with k.along((5.5, -26.9), (12.7, -26.9)):
            pierced_rail(k, prof, 0.0, 0.42, 1.0, low=FOOT, step=1.3)
        with k.use("wall"):
            for p, q in runs([(12.7, -26.9), (19.4, -26.9), (19.4, back), (12.7, back)]):
                with k.along(p, q) as L:
                    sheet(k, box(0, FOOT, L, TURN))
            k.face([(5.5, back + 0.4, FOOT), (5.5, back, FOOT), (5.5, back, PLATFORM), (5.5, back + 0.4, PLATFORM)])
        for p, q in runs([(12.7, -26.9), (19.4, -26.9), (19.4, back), (12.7, back)]):
            with k.along(p, q) as L:
                pierced_rail(k, [(0, TURN), (L, TURN)], 0.0, 0.42, 1.0)
        for x, y, z in ((5.3, -27.0, LOW - 0.1), (12.7, -26.7, TURN)):
            newel(k, x, y, z, 1.45)
    with k.use("step"):
        with k.at(0, -28.75, 0):
            k.stairs(11.0, LAST, RISE, 0.35, STREET)
    with k.use("wall"):
        for s in (-1, 1):
            k.box(0.3, 1.8, LOW - STREET + 0.85, s * 5.5, -27.9, STREET - 0.85)


# ---- arcade wall behind the church ----
def crest(k, L, piers, z):
    """Row of merlons: pointed stone pinnacles on the piers, curved ones with a flower between them."""
    if k.lod == 2:
        return
    with k.use("trim"):
        for i, (a, b) in enumerate(zip(piers[:-1], piers[1:])):
            m = max(2, round((b - a) / 1.35)) if k.lod == 0 else 2
            s = (b - a) / m
            pts = []
            for j in range(m):
                x = a + s * j
                pts += [(x + s * t, z + 0.62 - 0.62 * math.sin(math.pi * t)) for t in ((0.06, 0.2, 0.35, 0.5, 0.65, 0.8, 0.94) if k.lod == 0 else (0.06, 0.5, 0.94))]
            slab(k, Polygon([(a, z - 0.05), (b, z - 0.05), *pts[::-1]]).buffer(0), 0.1, 0.4)
            for j in range(1, m):
                x, h = a + s * j, 0.62 if j % 2 else 0.95
                if k.lod == 0:
                    slab(k, Polygon([(x - 0.08, z + 0.5), (x + 0.08, z + 0.5), (x + 0.08, z + h), (x + 0.24, z + h + 0.12), (x + 0.1, z + h + 0.24), (x, z + h + 0.44), (x - 0.1, z + h + 0.24), (x - 0.24, z + h + 0.12), (x - 0.08, z + h)]), 0.17, 0.33)
        for x in piers:
            k.box(0.72, 0.72, 0.7, x, 0.25, z); k.frustum(box(x - 0.36, -0.11, x + 0.36, 0.61), 1.6, 0.35, z + 0.7)
            if k.lod == 0:
                k.sphere(0.2, x, 0.25, z + 2.55, 8, 1.4)


def church_arcade(k):
    """Open arcade on the edge of the church square: a sill to sit on, short columns, groups of arches between buttresses, a crest of stone flowers."""
    path = [(-26.0, 10.98), (-19.2, 9.0), (-12.0, 8.2), (-4.6, 8.83), (9.72, 11.87)]
    z, spring, top, t = 1.0, 2.35, 3.55, 0.6
    n = 4 if k.lod == 0 else 2
    for i, (p, q) in enumerate(runs(path)):
        with k.along(p, q) as L:
            with k.use("rough"):
                sheet(k, box(0, FOOT if i == 2 else LANDING - 1.0, L, -0.1))
            if i == 2:
                continue
            g = max(1, round(L / 5.45))
            s = L / g
            m = max(2, round((s - 1.1) / 1.42))
            a = (s - 1.1) / m
            holes = []
            for j in range(g):
                x0 = s * j + 0.55
                holes += [Polygon(lancet(x0 + a * (e + 0.5), z, a - 0.24, spring - z + (a - 0.24) / 2, 0.5, n)) for e in range(m)]
                holes.append(box(x0 + 0.12, z, x0 + a * m - 0.12, spring))
                for e in range(1, m):
                    colonnette(k, x0 + a * e, t / 2, z, spring - z, 0.13)
            with k.use("wall"):
                slab(k, box(0, -0.1, L, top).difference(shapely.union_all(holes)), 0, t)
                for j in range(g + 1):
                    x = min(max(s * j, 0.5), L - 0.5)
                    k.box(1.05, 1.0, 2.2, x, 0.2, 0); k.frustum(box(x - 0.52, -0.3, x + 0.52, 0.7), 1.35, 0.72, 2.2)
            with k.use("trim"):
                k.box(L, 0.95, 0.16, L / 2, t / 2, z - 0.1, bottom=True); string(k, L, top - 0.3, 0.2, 0.4); k.box(L, t + 0.24, 0.12, L / 2, t / 2, top, bottom=True)
                with k.at(L, t, 0, yaw=180):
                    string(k, L, top - 0.3, 0.2, 0.4)
            dentils(k, L, top - 0.45)
            crest(k, L, [min(max(s * j, 0.5), L - 0.5) for j in range(g + 1)], top + 0.12)
    gable_house(k)


def gable_house(k):
    """Small gabled house in the middle of the arcade, with a balcony over the landing of the stairs."""
    w, y0, y1, eave, tip = 5.0, 8.05, 10.4, 3.7, 6.6
    x = -8.4
    hole = Polygon(lancet(0, 0, 2.7, 3.3, 0.5, 6 if k.lod == 0 else 3))
    shape = Polygon([(-w / 2, 0), (w / 2, 0), (w / 2, eave), (0, tip), (-w / 2, eave)]).difference(shapely.union_all([hole, Polygon(circle(0, 4.6, 0.42, 12))]))
    with k.at(x, 0, 0):
        with k.use("wall"):
            with k.at(0, y0, 0):
                slab(k, shape, 0, 0.5)
            with k.at(0, y1, 0):
                slab(k, shape, -0.5, 0)
            for s in (-1, 1):
                side = Polygon(lancet(0, 0.9, 1.1, 2.0, 0.5, 4))
                with k.at(s * w / 2, (y0 + y1) / 2, 0, yaw=90 * s):
                    slab(k, box(-(y1 - y0) / 2 + 0.5, 0, (y1 - y0) / 2 - 0.5, eave).difference(side), 0, 0.4)
        with k.use("cone"):
            for s in k.mirrored("x"):
                sloped(k, [(w / 2 + 0.25, y0 - 0.2, eave - 0.2), (w / 2 + 0.25, y1 + 0.2, eave - 0.2), (0, y1 + 0.2, tip + 0.15), (0, y0 - 0.2, tip + 0.15)], 0.22)
                if k.lod == 0:
                    with k.at(w / 2 - 0.35, (y0 + y1) / 2, 0, yaw=90):
                        slab(k, Polygon([(-0.55, 4.0), (0.55, 4.0), (0.55, 5.0), (0, 5.9), (-0.55, 5.0)]).difference(Polygon(lancet(0, 4.3, 0.5, 0.95, 0.5, 3))), 0, 1.1)
        with k.use("trim"):
            slab_ring = Polygon(lancet(0, 0, 3.6, 3.75, 0.5, 6)).difference(hole).intersection(box(-3, 1.95, 3, 5))
            if k.lod == 0:
                with k.at(0, y0, 0):
                    relief(k, slab_ring, 0.1)
                    for s in (-1, 1):
                        colonnette(k, s * 1.6, -0.15, 0.0, 1.95, 0.15)
                for y in (y0, y1):
                    k.box(0.16, 0.16, 1.2, 0, y, tip); k.box(0.5, 0.14, 0.14, 0, y, tip + 0.75, bottom=True); k.sphere(0.13, 0, y, tip + 1.3, 6)
        with k.use("floor"):
            k.flat(box(-3.7, 5.7, 3.7, 11.0), 0.01)
        with k.use("trim"):
            k.flat(box(-3.7, 5.7, 3.7, 8.4), -0.3, up=False)
        edge = [(-3.7, 8.2), (-3.7, 5.7), (3.7, 5.7), (3.7, 8.2)]
        balcony(k, edge); niches(k, [(-3.3, 8.2), (-3.3, 6.1), (3.3, 6.1), (3.3, 8.2)], LANDING + 0.1, -0.6, 1.4, foot=LANDING - 0.5)


# ---- King Stephen ----
def king_stephen(k):
    """Rider on a carved base with four lions, inside a round balustrade (statue by Alajos Strobl, 1906)."""
    with k.at(-51.1, 13.2, 0):
        with k.use("step"):
            k.lathe([(4.7, 0), (4.7, 0.15), (4.45, 0.15), (4.45, 0.3), (0, 0.3)], 32, crease=20)
        n = 8
        r = 4.15
        hw = r * math.tan(math.pi / n)
        for i, _ in enumerate(k.ring(n, r)):
            holes = [Polygon(lancet(d * hw * 0.62, 0.55, hw * 0.42, 0.62, 0.5, 3)) for d in (-1, 0, 1)]
            with k.use("wall"):
                slab(k, box(-hw, 0.3, hw, 1.25).difference(shapely.union_all(holes)) if k.lod == 0 else box(-hw, 0.3, hw, 1.25), 0, 0.3)
            with k.use("trim"):
                k.box(2 * hw, 0.48, 0.18, 0, 0.15, 1.25, bottom=True)
        for _ in k.ring(4, r * 1.06, 22.5 + 45):
            with k.use("trim"):
                k.box(0.7, 0.7, 1.5, 0, 0.1, 0.2); k.pyramid(box(-0.38, -0.28, 0.38, 0.48), 0.9, 1.7)
        with k.use("trim"):
            k.box(3.6, 5.2, 0.35, z=0.3); k.box(3.3, 4.9, 0.25, z=3.05, bottom=True); k.box(3.0, 4.4, 0.4, z=3.3); k.box(2.9, 4.3, 0.35, z=5.45, bottom=True); k.box(2.3, 3.7, 0.35, z=5.8)
            for sx in (-1, 1):
                for y in (-1.75, -0.6, 0.6, 1.75):
                    colonnette(k, sx * 1.15, y, 3.7, 1.75, 0.17)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    k.box(0.95, 0.95, 3.0, sx * 1.6, sy * 2.35, 0.3)
        with k.use("wall"):
            k.box(3.1, 4.7, 2.4, z=0.65); k.box(1.5, 2.9, 1.8, z=3.7)
        if k.lod < 2:
            with k.use("trim"):
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        k.lion(1.15, sx * 1.6, sy * 2.35, 3.3, yaw=0 if sy < 0 else 180, tris=220)
        with k.use("bronze"), k.nocollide():
            k.horse_rider(4.1, 0, 0, 6.15, yaw=0, tris=2000)
            if k.lod == 0:
                k.beam((0.55, -0.55, 9.2), (0.62, -0.75, 11.1), 0.07); k.box(0.42, 0.06, 0.06, 0.6, -0.72, 10.7, bottom=True); k.box(0.3, 0.06, 0.06, 0.6, -0.73, 10.95, bottom=True)
        with k.use("gold"), k.nocollide():
            if k.lod == 0:
                k.tube([(0.34 * math.cos(t), 0.15, 9.98 + 0.34 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)], 0.03, 4)


def lights(k):
    """Warm light from below on all walls, lamps in the arcades."""
    for q in ((-66, -30, -12, 700), (-48, -26, -12, 700), (-30, -22, -12, 600), (24, -22, -12, 700), (42, -26, -12, 700), (62, -34, -12, 800), (86, -10, -8, 600), (-60, 8, 0.5, 160), (-44, 12, 0.5, 160),
              (36, 12, 0.5, 200), (54, 8, 0.5, 260), (60, 16, 0.5, 200), (-84, 4, -6, 400), (-9, -36, -19, 260), (-3, 16, 0.6, 80), (-20, 18, 0.6, 80)):
        k.flood(*q)
    for x, y, z in ((T[0] + 6, T[1] - 4, UPPER + 0.5), (T[0] - 5, T[1] + 5, UPPER + 0.5), (T[0] - 5, T[1] - 6, UPPER + 0.5)):
        k.flood(x, y, z, 45)
    for x, y in ((-31, -1.9), (-66.1, -13), (-70, 16), (14.6, -0.6), (71.8, 17.8), T):
        k.lamp(x, y, 8.6 if (x, y) != T else 11.5, 7)
    for f in np.linspace(0.06, 0.94, 6):
        k.lamp(-62 + 30 * f, -8.2 + 7.2 * f, 4.4, 5); k.lamp(20 + 34 * f, -1.2 - 9.8 * f, 4.4, 6)
    for f in (0.2, 0.5, 0.8):
        k.lamp(-65 - 3.8 * f, -7 + 16 * f, 4.4, 5)
    k.lamp(-29.3, 9, 4.6, 6); k.lamp(12.2, 9.2, 4.6, 6)
    if k.lod < 2:
        for x, y in ((-28.9, 9.5), (12.0, 10.5)):
            old_lamp(k, x, y, WALK, 4.2, 18)


def far(k):
    """Level 2: silhouette."""
    with k.use("wall"):
        k.prism(SOUTH, -0.3, WALK + RAIL); k.prism(NORTH_FRONT, -0.3, WALK + RAIL); k.prism(NORTH_ARM, -0.3, WALK + RAIL); k.prism([*CORNER, *YARD_EDGE], -0.3, WALK + 0.6)
        k.prism([(60.4, -18.6), *CORNER[2:], (69.5, -6.0), (60, -4)], WALK, UPPER + RAIL); k.prism(circle(*T, 6.6, 10), WALK, UPPER + RAIL); k.prism(circle(*T, 4.2, 10), UPPER, GALLERY + RAIL); k.prism(circle(*TURRET, 1.9, 8), WALK, 15.9)
        for x, y, r, z in ((-31, -1.9, 3.1, 10.4), (-66.1, -13, 3.1, 10.6), (-70, 16, 3.5, 10.9), (14.6, -0.6, 3.1, 10.7), (71.8, 17.8, 3.0, 9.4)):
            k.prism(circle(x, y, r, 8), 0, z, top=False)
        k.prism([(-26, 11), (-19.2, 9), (-12, 8.2), (-4.6, 8.8), (9.7, 11.9), (9.7, 12.5), (-4.6, 9.4), (-12, 8.8), (-19.2, 9.6), (-26, 11.6)], -0.3, 3.9); k.box(5, 2.4, 4.6, -8.4, 9.2)
        k.prism(box(-23, -21.7, 5.6, -21.2), FOOT, PLATFORM + 0.6)
    with k.use("rough"):
        for ring in (SOUTH, NORTH_FRONT, [*CORNER, *NORTH_ARM[1:], *YARD_EDGE[1:]]):
            k.prism(ring, FOOT, -0.3, top=False)
        k.prism(box(-28.1, -26.9, 10.7, -21.7), FOOT, TURN); k.prism([(-26, 11), (-12.9, 8.2), (-12.9, 3), (-27.3, 5.2)], FOOT, -3); k.prism([(-4.4, 3.1), (10, 6), (9.7, 11.9), (-4.4, 8.8)], FOOT, -3)
    with k.use("step"):
        k.face([(-13, -16.3, PLATFORM), (-4.4, -16.3, PLATFORM), (-4.4, 3.1, LANDING), (-13, 3.1, LANDING)]); k.flat(box(-13, 3.1, -4.4, 8.8), LANDING); k.flat(box(-28.1, -21.7, 10.7, -16.3), PLATFORM - 1.5)
    with k.use("cone"):
        for x, y, r, z, tip in ((-31, -1.9, 3.35, 10.4, 19.6), (-66.1, -13, 3.4, 10.6, 20.3), (-70, 16, 3.85, 10.9, 21.0), (14.6, -0.6, 3.35, 10.7, 19.6), (71.8, 17.8, 3.3, 9.4, 17.8), (*T, 3.0, 13.6, 25.3), (*TURRET, 2.0, 15.9, 21.5)):
            k.pyramid(circle(x, y, r, 10), tip - z, z)
    with k.use("inside"):
        for (p, q), m in ((S_FRONT[0:2], 6), (N_FRONT[3:5], 9), (((50.44, -6.94), (17.6, 3.51)), 8), ((S_YARD[2], S_YARD[3]), 6), ((S_YARD[3], S_YARD[4]), 4)):
            with k.along(p, q) as L:
                for i in range(m):
                    sheet(k, lancet(L * (i + 0.5) / m, 0.9, 2.6, 3.4, 0.5, 2), -0.03)
        for x, y, r in ((-31, -1.9, 3.12), (-66.1, -13, 3.12), (-70, 16, 3.52), (14.6, -0.6, 3.12)):
            with k.at(x, y):
                for _ in k.ring(8, r * 0.93):
                    sheet(k, box(-0.75, 7.7, 0.75, 9.2), -0.03)
        sheet(k, lancet(MID, LOW, 4.8, 5.1, 0.5, 3), -21.75)
    with k.use("bronze"):
        k.box(1.2, 2.8, 2.4, -51.1, 13.2, 6.2); k.box(0.7, 0.8, 1.7, -51.1, 13.2, 8.5)
    with k.use("trim"):
        k.box(3.2, 4.8, 6.0, -51.1, 13.2); k.prism(circle(-51.1, 13.2, 4.2, 8), 0, 1.3)


def build(k):
    materials(k)
    if k.lod == 2:
        far(k)
    else:
        for part in (south_wing, south_west_tower, north_wing, great_tower, great_stairs, church_arcade, king_stephen):
            part(k)
    lights(k)


STAIRS = [(-28.6, 5.6), (-24.0, 5.6), (-19.6, 5.0), (-19.6, 3.9), (-13.2, 3.0), (-13.2, -16.4), (-28.2, -16.4), (-28.2, -27.0), (-14.3, -27.0), (-14.3, -28.8), (-3.1, -28.8), (-3.1, -27.0), (10.8, -27.0), (10.8, -16.4), (-4.2, -16.4), (-4.2, 3.0), (10.9, 6.1), (9.7, 11.8), (-4.6, 8.8), (-12.0, 8.2), (-19.2, 9.0), (-26.0, 11.0)]
CUT = [SOUTH, NORTH_FRONT, [*CORNER, *NORTH_ARM[1:3], *YARD_EDGE], STAIRS]
PADS = [([(-64.5, 15), (-58, 20), (-45, 24), (-31, 27), (-31, 20), (-45, 14)], -0.3),       # south of the yard the square lies 0.3 to 0.6 m lower
        ([(-29.3, 14.2), (-32.5, 3.2), (-36.7, 0.9), (-62.3, -5.5), (-66.6, 11.3), (-64, 13), (-58, 17.5), (-45, 21), (-31, 24), (13, 24), (13.3, 13.4), (9.7, 11.9), (-4.6, 8.9), (-12.0, 8.3), (-19.2, 9.1), (-26.0, 11.1)], 0.0),
        ([(13.3, 13.4), (14.7, 3.6), (17.6, 3.5), (50.4, -6.9), (57.7, 1.6), (68.9, 3.7), (70.5, 14.1), (68, 24), (16, 22)], 0.0),
        ([(-29.5, -27.0), (4.5, -27.0), (4.5, -33.0), (-29.5, -33.0)], STREET)]
VIEWS = {"S08": ((9, 4, 1.8), (-30, 3, 1.5), 62), "S13": ((-29, -3, 1.6), (30, -3.5, 3), 75), "S04": ((20, 27, 1.7), (62, 0, 7), 50), "S02": ((8, -50, -18.5), (-14, 0, -4), 58), "S14": ((-54.6, 55, 1.6), (-50, 0, 5), 60),
         "AIR": ((40, -95, 55), (0, -2, -3), 62), "S06": ((-62, 34, 1.6), (-68, 14, 8), 62), "IN": ((22, -1.5, 1.7), (50, -10, 2.4), 70), "ST": ((-8.7, -10, -8), (-20, 8, 0), 75)}

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], [VIEWS[v] for v in sys.argv[3:] or VIEWS], (480, 360))
    else:
        light_weight()
        export("fishermans_bastion", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r17948384"], solid_level=0, cut=CUT, pads=PADS,
               info={"name": "Fisherman's Bastion", "local": "Halászbástya", "year": 1902, "by": "Frigyes Schulek"})
