"""Church of Saint Francis of Assisi, Budapest (Miklos Ybl, 1865 to 1879), Bakats ter: slender tower of white stone and orange brick with a gallery on small columns, a belfry, clocks under four gables and a tall spire; two stair turrets, nave, transept.

Looked up: outline, year and architect from OpenStreetMap; see docs/sources/known_lipot.md for the years.
Measured: tower, portal and turrets in three photographs whose cameras were solved together (the plan gives the scale; whole height 72.4 m, errors of the points about 0.3 m).
Seen: colours after the repair (photograph of 2026), the side with its low aisle in a picture of 1906.
Guessed: north side, transept windows, choir and apse (their plan and roofs from the map and the aerial photograph).
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_carved as cv  # noqa: E402
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FOOT, Row, arch, cross, disc, foil, g8, lv, pane, window_frame  # noqa: E402

E, N, FRONT, GROUND = 2001.31, -1632.6, 239.9, 103.18 + 0.12            # origin in the middle of the front line of the map, at the foot of the steps
YC = 6.7                                                                  # axis of the tower
CORE, BUT = 3.67, 4.6                                                     # brick walls and buttresses of the tower, distance from its axis
W = 5.6                                                                   # half width of the nave
AISLE, FRONT_Y = 11.1, 12.1                                               # half width with the aisles, plane of their front
EAVE, RIDGE = 18.8, 23.5
CROSS = (38.4, 50.1)                                                      # transept
ARM = 14.05                                                               # its half length
FLOOR_UP = 1.05                                                           # floor of the porch
GATE_SIDE = 2                                                             # the side of ring_of() that has the gate
END = 60.0                                                                # end of the choir
STONE, BRICK = "#dcd9cf", "#dfb08a"
CLEAN = 0.7                                                                # roughness: up to 0.7 the game adds no streaks and soot; the church was cleaned (photograph of 2026)


def materials(k):
    k.material("stone", STONE, pattern="ashlar", size=(1.1, 0.55), line=0.012, vary=0.08, rough=CLEAN)
    k.material("brick", BRICK, pattern="brick", size=(0.46, 0.155), line=0.018, vary=0.3, color2="#e9d5bd", rough=CLEAN)
    k.material("trim", s.shade(STONE, 1.03), vary=0.05, rough=CLEAN)
    k.material("carved", s.shade(STONE, 0.97), pattern="scales", size=(0.24, 0.26), vary=0.1, rough=CLEAN)
    k.material("dentil", s.shade(STONE, 0.98), pattern="lattice", size=(0.22, 1000.0), line=0.12, rough=CLEAN)
    k.material("glass", "#3a3432", rough=0.2, kind="window", pattern="panes", size=(0.31, 0.5), color2="#2a2522", line=0.035, lit=0.25)
    k.material("louver", "#1c191a", rough=0.8, pattern="bands", size=(4.0, 0.5), color2="#b9b2a6", line=0.25)
    k.material("spire", "#74676a", rough=0.6, pattern="scales", size=(0.42, 0.42), vary=0.1)
    k.material("metal", "#6a5652", rough=0.5, metal=0.3, pattern="seams", size=(0.6, 5.0), vary=0.06)
    k.material("roof", "#6f625e", rough=0.7, pattern="tiles", size=(0.32, 0.3), vary=0.12)
    k.material("dark", "#1c1917", rough=0.9)
    k.material("dial", "#25282e", rough=0.5)
    k.material("pale", "#93a5ab", rough=0.5)
    k.material("marks", "#cfcabb", rough=0.5)
    k.material("gold", "#d8ad3c", rough=0.35, metal=0.7)
    k.material("door", "#4a3426", rough=0.6, pattern="planks", size=(0.3, 4.0), line=0.03, vary=0.1)
    k.material("plaster", "#cbb29a", vary=0.05)
    k.material("step", "#c9c2b2", vary=0.06)
    k.material("iron", "#26282a", rough=0.5, metal=0.4)
    k.material("grille", "#26282a", rough=0.5, metal=0.4, pattern="lattice", size=(0.14, 1000.0), line=0.03)
    k.material("lamp", "#ffe2b0", kind="light", lit=0.9)
    s.rows_material(k, BRICK)


def quoins(k, x, z0, z1, side, short=0.0, long=0.36, h=0.52, y=-0.015):
    """Toothed edge of a brick wall: every second stone of the corner reaches further into the bricks. side: 1 or -1, towards the bricks; wall frame."""
    if k.lod:
        return
    n = max(2, round((z1 - z0) / h))
    z = np.linspace(z0, z1, n + 1)
    with k.use("trim"):
        lv.quads(k, [[(a, y, z[i]), (b, y, z[i]), (b, y, z[i + 1]), (a, y, z[i + 1])] for i in range(n) for a, b in [sorted((x, x + side * (long if i % 2 else short)))] if b > a])


CHRIST = [*cv.put(cv.head(True, True), 0, 0.17, 0.46, -0.02), ("cap", -0.26, -0.03, -0.2, 0.26, -0.03, -0.2, 0.12, 0.12), ("cap", 0, -0.03, -0.25, 0, -0.03, -0.42, 0.24, 0.2), (0.16, -0.2, -0.27, 0.12, 0.05, 0.15), *cv.rod([(-0.3, -0.05, -0.25), (-0.34, -0.14, -0.05), (-0.24, -0.2, 0.1)], 0.06, 0.05)]
PEAK = [*cv.put(cv.leaves(0.5, 5, 130), 0, 0.15), *cv.both(cv.put(cv.scroll(0.17, 1.2, 0.06), 0.34, 0.2))]          # leaves in the small gables of the portal


def faces(k, which=(0, 1, 2, 3)):
    """The four sides of the tower one after the other; the wall frame has x = 0 in the middle and y = 0 on the axis of the tower."""
    for i in which:
        with k.at(0, YC, 0, yaw=90 * i):
            yield i


def foil_window(k, x, z, r, y, ring):
    with k.use("trim"):
        if k.lod == 0:
            g8.relief(k, ring, 0.06, y)
    if k.lod < 2:
        with k.use("dark"):
            lv.poly_face(k, foil(x, z, r, 4 if ring.area > 0 else 3), y - 0.075)


# ---- tower --------------------------------------------------------------------------------------------------------------------------------------------------------

def ring_of(c, b, x0=2.5, x1=3.6):
    """Outline of the tower with two buttresses on each side; c: half width of the core, b: how far the buttresses reach."""
    side = [(-x1, -b), (-x0, -b), (-x0, -c), (x0, -c), (x0, -b), (x1, -b), (x1, -x1)]
    turn = ((1, 0), (0, 1), (-1, 0), (0, -1))                              # cosine and sine of the four quarter turns
    return [(x * u - y * v, x * v + y * u + YC) for u, v in turn for x, y in side]


def tower_base(k):
    low = ring_of(CORE + 0.4, BUT + 0.4, 2.1, 4.0)
    high = ring_of(CORE, BUT)
    with k.use("stone"):
        for i, (a, b) in enumerate(zip(low, low[1:] + low[:1])):
            with k.along(a, b) as L:
                wall = sbox(0, FOOT, L, 6.8)
                gate = i == GATE_SIDE and k.lod < 2
                lv.poly_face(k, wall.difference(arch(L / 2, FLOOR_UP, 2.9, 6.35, 12).union(sbox(L / 2 - 1.45, FOOT, L / 2 + 1.45, FLOOR_UP + 0.01))) if gate else wall, 0)
    with k.use("trim"):
        g8.skirt(k, low, 6.8, high, 7.5)
        if k.lod == 0:
            s.ring_cornice(k, low, 0.12, 0.3, 1.1, kind="string")


def big_window(k, w0):
    """Round-headed window of two lights with a circle, in a frame of stone; wall frame with x = 0 on the left."""
    o = arch(w0, 9.5, 3.0, 17.1, 12)
    lights = [arch(w0 + q * 0.68, 9.7, 0.92, 15.95, 8) for q in (-1, 1)] + [disc(w0, 16.35, 0.36, 10)]
    if k.lod == 2:
        return pane(k, sbox(w0 - 1.2, 9.6, w0 + 1.2, 16.6), -0.06, "glass")
    if k.lod == 1:
        with k.use("trim"):
            lv.poly_face(k, arch(w0, 9.4, 3.7, 17.5, 6), -0.05)
        for q in lights[:2]:
            pane(k, q.simplify(0.1), -0.1, "glass")
        return
    with k.use("trim"):
        lv.rim(k, o, 0, 0.35)
        lv.poly_face(k, o.difference(unary_union(lights)), 0.35)
        for q in lights:
            lv.rim(k, q, 0.35, 0.5)
        window_frame(k, o, 0.36, 0.07)
        with k.at(w0, 0.32):
            k.lathe([(0.11, 9.7), (0.09, 10.0), (0.08, 14.7), (0.16, 15.1)], 6, crease=50)
        s.slab(k, w0 - 1.95, w0 + 1.95, 9.2, 9.5, 0.2)
    for q in lights:
        pane(k, q, 0.5, "glass")


def buttress(k, x):
    """Front buttress of the tower at x: pier, sloping step, narrower pier with a blind panel, cap with a small gable."""
    with k.use("stone"):
        k.box(1.1, BUT - CORE + 0.1, 16.6 - 7.4, x, -(CORE + BUT) / 2 + 0.05, 7.4, top=False)
        k.box(0.92, 0.72, 19.2 - 16.6, x, -CORE - 0.34, 16.6, top=False)
    with k.use("trim"):
        lv.quads(k, [[(x - 0.6, -BUT - 0.08, 16.55), (x + 0.6, -BUT - 0.08, 16.55), (x + 0.46, -CORE - 0.68, 17.15), (x - 0.46, -CORE - 0.68, 17.15)]])
        if k.lod < 2:
            lv.tris(k, [[(x + 0.6, -BUT - 0.08, 16.55), (x + 0.6, -CORE - 0.68, 16.55), (x + 0.46, -CORE - 0.68, 17.15)], [(x - 0.6, -CORE - 0.68, 16.55), (x - 0.6, -BUT - 0.08, 16.55), (x - 0.46, -CORE - 0.68, 17.15)]])
            k.box(1.2, 0.1, 0.18, x, -BUT - 0.03, 16.4, bottom=True)
        k.box(1.1, 0.85, 0.22, x, -CORE - 0.38, 19.2, bottom=True)
        a, y0, y1 = 0.5, -CORE - 0.78, -CORE
        lv.tris(k, [[(x - a, y0, 19.42), (x + a, y0, 19.42), (x, y0, 20.55)]])
        lv.quads(k, [[(x + a, y0, 19.42), (x + a, y1, 19.42), (x, y1, 20.55), (x, y0, 20.55)], [(x - a, y1, 19.42), (x - a, y0, 19.42), (x, y0, 20.55), (x, y1, 20.55)]])
    if k.lod == 0:
        with k.at(x, -CORE - 0.7), k.use("carved"):
            lv.poly_face(k, arch(0, 17.4, 0.4, 18.9, 6), -0.02)


def gallery(k):
    """Small arcade of seven arches on corbels under a rich cornice."""
    w, a = 3.76, 4.25
    ring = [(-w, -a), (w, -a), (w, -w), (a, -w), (a, w), (w, w), (w, a), (-w, a), (-w, w), (-a, w), (-a, -w), (-w, -w)]
    ring = [(x, y + YC) for x, y in ring]
    xs = [0.893 * (i - 3) for i in range(7)]
    with k.use("stone"):
        k.prism(ring, 23.2 if k.lod < 2 else 20.4, 24.3 if k.lod < 2 else 24.7, top=k.lod == 2, bottom=True)
    if k.lod < 2:
        ar = unary_union([arch(x, 22.0, 0.6, 23.05, 6) for x in xs])
        for i in faces(k):
            with k.use("trim"):
                p = sbox(-w, 22.3, w, 23.2)
                if k.lod == 0:
                    lv.poly_face(k, p.difference(ar), -a)
                    for x in xs:
                        lv.gate_rim(k, arch(x, 22.3, 0.6, 23.05, 6), -a, -a + 0.6)
                else:
                    lv.poly_face(k, p, -a)
                    k.flat([(-w, -a), (w, -a), (w, -CORE), (-w, -CORE)], 22.3, up=False)
                for q in (-1, 1):
                    lv.quads(k, [[(q * w, -a, 22.3), (q * w, -w, 22.3), (q * w, -w, 23.2), (q * w, -a, 23.2)][::q]])
                for j in range(8):
                    x = 0.893 * (j - 3.5)
                    if k.lod == 0:
                        k.lathe([(0.15, 20.35), (0.15, 20.6), (0.09, 20.75), (0.085, 21.8), (0.17, 22.15)], 6, x, -a + 0.17, crease=50)
                        k.box(0.36, 0.36, 0.17, x, -a + 0.17, 22.14, bottom=True)
                    else:
                        k.box(0.2, 0.2, 1.8, x, -a + 0.17, 20.5, top=False)
                    if k.lod == 0:
                        lv.slab_yz(k, x, 0.36, [(CORE, 19.5), (CORE + 0.2, 19.55), (CORE + 0.28, 19.95), (a + 0.02, 20.2), (a + 0.02, 20.5), (CORE, 20.5)])
                    else:
                        k.box(0.36, a - CORE, 0.8, x, -(a + CORE) / 2, 19.8, top=False, bottom=True)
            if k.lod == 0:
                with k.use("carved"):
                    lv.poly_face(k, sbox(-w + 0.1, 23.65, w - 0.1, 24.05), -a - 0.02)
                with k.use("dentil"):
                    lv.poly_face(k, sbox(-w, 23.25, w, 23.6), -a - 0.1)
    with k.use("trim"):
        s.ring_cornice(k, ring, 0.42, 0.55, 24.15)
        if k.lod == 0:
            s.ring_cornice(k, ring, 0.14, 0.16, 23.55, kind="string")


def belfry(k):
    a = 3.48
    sq = lambda h: [(-h, YC - h), (h, YC - h), (h, YC + h), (-h, YC + h)]
    with k.use("stone"):
        g8.skirt(k, sq(4.1 if k.lod < 2 else 3.75), 24.68, sq(3.72), 25.05)
        k.prism(sq(3.72), 25.0, 26.35 if k.lod < 2 else 26.6, top=False)
        g8.skirt(k, sq(3.72), 26.6, sq(a), 26.95)
    with k.use("trim"):
        s.ring_cornice(k, sq(3.6), 0.2, 0.35, 26.3, kind="string")
    xs = (a - 1.55, a, a + 1.55)
    crown = [disc(x, 33.4, 0.86, 16) for x in xs]
    for i in faces(k):
        if k.lod == 0:
            with k.use("trim"):
                for j in range(8):                                           # row of half balls
                    with k.at(0.91 * (j - 3.5), -3.72, 25.6):
                        p = [(0.2 * math.cos(t), 0.2 * math.sin(t)) for t in np.arange(6) * math.pi / 3]
                        lv.quads(k, [[(a, 0, b), (c, 0, d), (c * 0.6, -0.15, d * 0.6), (a * 0.6, -0.15, b * 0.6)] for (a, b), (c, d) in zip(p, p[1:] + p[:1])])
                        lv.poly_face(k, Polygon([(a * 0.6, b * 0.6) for a, b in p]), -0.15)
        with k.at(-a, -a):
            with k.use("stone"):
                s.front(k, 2 * a, 26.9, 35.7, [Row((x,), 27.0, 0.72, 6.76, "arch", frame=0, sill=0, glass="louver") for x in xs], depth=0.55, glass="louver")
            if k.lod < 2:
                with k.use("brick"):
                    lv.poly_face(k, sbox(0.75, 33.25, 2 * a - 0.75, 35.35).difference(unary_union(crown)) if k.lod == 0 else sbox(0.75, 34.1, 2 * a - 0.75, 35.35), -0.04)
            with k.use("trim"):
                if k.lod == 0:
                    for c in crown[:1]:
                        ring = unary_union(crown).buffer(0.0).difference(sbox(-1, 30, 9, 33.4))
                        g8.relief(k, ring.difference(unary_union([disc(x, 33.4, 0.62, 16) for x in xs])).buffer(0), 0.12)
                    for x in (a - 0.775, a + 0.775):
                        k.lathe([(0.24, 26.95), (0.24, 27.2), (0.17, 27.35), (0.17, 32.4), (0.26, 32.75)], 7, x, 0.02, crease=50)
                        s.slab(k, x - 0.34, x + 0.34, 32.75, 33.1, 0.3)
                if k.lod == 0:
                    for x in (a - 0.79, a + 0.79):                               # heads in rings
                        with k.use("trim"):
                            g8.relief(k, disc(x, 34.95, 0.36, 10).difference(disc(x, 34.95, 0.25, 10)), 0.1, -0.04)
                        cv.carve(k, cv.head(), 90, "trim", x, 34.95, -0.04, 0.4)
                    for q in (-1, 1):
                        quoins(k, a + q * (a - 0.75), 33.25, 35.35, -q, 0.0, 0.4, 0.52, -0.055)
                    with k.use("dentil"):
                        for q in (-1, 1):
                            lv.poly_face(k, sbox(*sorted((a + q * 2.15, a + q * (a + 0.16))), 32.3, 32.52), -0.12)
                for q in (-1, 1) if k.lod < 2 else ():
                    x0, x1 = sorted((a + q * 2.15, a + q * (a + 0.16)))
                    s.slab(k, x0, x1, 32.55, 33.1, 0.17)
    # roof of the belfry with a peak at each cut corner of the next storey
    e, m, n = 3.98, 2.2, 3.35
    with k.use("metal"):
        for i in faces(k):
            lv.quads(k, [[(-e, -e, 35.72), (e, -e, 35.72), (m, -n, 36.55), (-m, -n, 36.55)]])
            lv.tris(k, [[(m, -n, 36.55), (e, -e, 35.72), (2.8, -2.8, 38.0)], [(e, -e, 35.72), (n, -m, 36.55), (2.8, -2.8, 38.0)]])
        k.flat(sq(e), 35.72, up=False)
    with k.use("trim"):
        s.ring_cornice(k, sq(a), 0.4, 0.3, 35.45, kind="crown")


def clock_stage(k):
    m, n = 2.2, 3.35
    oct_ = [(-m, -n), (m, -n), (n, -m), (n, m), (m, n), (-m, n), (-n, m), (-n, -m)]
    ring = [(x, y + YC) for x, y in oct_]
    with k.use("stone"):
        k.prism(ring, 35.8, 41.4, top=False)
    for i in faces(k):
        if k.lod < 2:
            with k.use("brick"):
                lv.poly_face(k, sbox(-1.75, 36.9, 1.75, 39.9).difference(disc(0, 38.05, 1.55, 16) if k.lod == 0 else disc(0, 38.05, 1.5, 8)), -n - 0.02)
        with k.at(0, -n):
            if k.lod < 2:
                with k.use("trim"):
                    g8.relief(k, disc(0, 38.05, 1.55, 16 if k.lod == 0 else 8).difference(disc(0, 38.05, 1.27, 16 if k.lod == 0 else 8)), 0.16)
            with k.use("dial"):
                lv.poly_face(k, disc(0, 38.05, 1.3, 16 if k.lod == 0 else 8), -0.05)
            for q in (-1, 1):
                quoins(k, q * 1.75, 36.9, 39.9, -q, 0.0, 0.34, 0.5, -0.035)
            if k.lod == 0:
                with k.use("pale"):
                    lv.poly_face(k, disc(0, 38.05, 0.72, 14), -0.065)
            if k.lod == 0:
                with k.use("marks"), k.nocollide():
                    q = []
                    for h in range(12):
                        t = h * math.pi / 6
                        u, v = np.array([math.sin(t), math.cos(t)]), np.array([math.cos(t), -math.sin(t)])
                        p = [u * 0.8 - v * 0.07, u * 0.8 + v * 0.07, u * 1.2 + v * 0.13, u * 1.2 - v * 0.13]
                        q.append([(c[0], -0.08, 38.05 + c[1]) for c in p])
                    for t, L, b in ((math.radians(305), 0.75, 0.07), (math.radians(60), 1.05, 0.05)):
                        u, v = np.array([math.sin(t), math.cos(t)]), np.array([math.cos(t), -math.sin(t)])
                        p = [-u * 0.2 - v * b, -u * 0.2 + v * b, u * L + v * b * 0.5, u * L - v * b * 0.5]
                        q.append([(c[0], -0.1, 38.05 + c[1]) for c in p])
                    lv.quads(k, q[:12])
                    with k.use("dial"):
                        lv.quads(k, q[12:])
        with k.at(0, 0, 0, yaw=45):                                          # brick in the cut corners
            if k.lod < 2:
                with k.use("brick"):
                    d = (m + n) / math.sqrt(2)
                    lv.poly_face(k, sbox(-0.42, 38.2, 0.42, 40.2), -d - 0.02)
                for q in (-1, 1):
                    quoins(k, q * 0.42, 38.2, 40.2, -q, 0.0, 0.2, 0.5, -d - 0.035)
    with k.use("trim"):
        s.ring_cornice(k, ring, 0.42, 0.65, 41.25)
        if k.lod == 0:
            for i in faces(k):
                with k.at(0, -n):
                    lv.corbels(k, 2 * m, 40.75, 0.4, 0.3, 0.3, 0.72)
    # gables
    b, z0, z1, y = 2.62, 41.9, 48.05, 3.45
    for i in faces(k):
        tri = Polygon([(-b, z0), (b, z0), (0, z1)])
        field = Polygon([(-1.5, 42.25), (1.5, 42.25), (0, 45.85)])
        with k.use("trim"):
            lv.poly_face(k, tri if k.lod else tri.difference(field), -y)
            if k.lod == 0:
                lv.rim(k, field, -y, -y + 0.12)
                for q in (-1, 1):                                             # raking mouldings
                    p = [(q * b, z0), (q * (b + 0.22), z0), (0, z1 + 0.42), (0, z1)]
                    lv.poly_face(k, Polygon(p), -y - 0.22)
                    f = [[(q * b, -y - 0.22, z0), (0, -y - 0.22, z1), (0, -2.4, z1), (q * b, -2.4, z0)][::q]]
                    lv.quads(k, f)
        with k.use("metal"):
            t, o = (0.42, 0.22) if k.lod == 0 else (0.0, 0.0)
            for q in (-1, 1):
                lv.quads(k, [[(q * (b + o), -y - o, z0), (q * (b + o), -2.4, z0), (0, -1.7, z1 + t), (0, -y - o, z1 + t)][::q]])
        if k.lod < 2:
            with k.use("brick"):
                lv.poly_face(k, field, -y + (0.12 if k.lod == 0 else -0.03))
        if k.lod == 0:
            with k.use("trim"):
                for q in (-1, 1):                                                 # steps of stone along both slopes
                    for j in range(7):
                        u = (j + 0.45) / 7.4
                        x, z = q * 1.5 * (1 - u), 42.25 + 3.6 * u
                        lv.quads(k, [[(a, -y + 0.05, z - 0.1), (b, -y + 0.05, z - 0.1), (b, -y + 0.05, z + 0.17), (a, -y + 0.05, z + 0.17)] for a, b in [sorted((x + q * 0.1, x - q * 0.26))]])
                g8.relief(k, disc(0, 43.35, 0.62, 10), 0.08, -y + 0.12)
            with k.use("dark"):
                lv.poly_face(k, foil(0, 43.35, 0.4, 3, math.pi / 2), -y + 0.03)
        s.knob(k, 0, -y - 0.05, z1 + 0.3, 1.9, 0.26, "metal")


def spire(k):
    c = 1 / math.cos(math.pi / 8)
    n = 8 if k.lod < 2 else 4
    z0, z1, r0, r1 = 41.8, 67.4, 2.98 * c, 0.26 * c
    lo, hi = lv.ngon(n, r0), lv.ngon(n, r1)
    with k.use("spire"):
        g8.skirt(k, [(x, y + YC) for x, y in lo], z0, [(x, y + YC) for x, y in hi], z1)
        if k.lod == 0:                                                      # raised seams on the edges
            with k.use("metal"), k.nocollide():
                for (a, b), (d, e) in zip(lo, hi):
                    k.beam((a, b + YC, z0), (d, e + YC, z1), 0.09, caps=False)
    with k.use("metal"):
        if k.lod < 2:
            k.lathe([(r1, z1), (0.42, 67.7), (0.2, 67.95), (0.44, 68.3), (0.16, 68.7), (0.1, 69.2)], 8 if k.lod == 0 else 5, 0, YC, crease=50)
    cross(k, 3.4, 0.9, 0, YC, 69.0, 0.2)


# ---- portal ------------------------------------------------------------------------------------------------------------------------------------------------------------

def portal(k):
    Y, FL, SP = 1.3, FLOOR_UP, 4.9                                             # front plane, floor, springing of the arch
    gate = arch(0, FL, 2.9, SP + 1.45, 12)
    with k.at(0, Y):
        body = Polygon([(-3.75, FOOT), (3.75, FOOT), (3.75, 7.0), (2.3, 7.0), (0, 9.6), (-2.3, 7.0), (-3.75, 7.0)])
        if k.lod == 2:
            with k.use("trim"):
                lv.poly_face(k, body, 0)
            pane(k, sbox(-1.4, 0.3, 1.4, 6.0), -0.06, "dark")
        else:
            orders = [2.3, 2.02, 1.74, 1.45] if k.lod == 0 else [2.1, 1.45]
            with k.use("trim"):
                first = arch(0, FL, 2 * orders[0], SP + orders[0], 14 if k.lod == 0 else 8)
                lv.poly_face(k, body.difference(first).difference(sbox(-2.9, FOOT, 2.9, FL)), 0)
                for i, r in enumerate(orders):
                    o = arch(0, FL, 2 * r, SP + r, 14 if k.lod == 0 else 8)
                    lv.gate_rim(k, o, 0.26 * i, 0.26 * (i + 1) if i < len(orders) - 1 else 1.4)
                    if i < len(orders) - 1:
                        q = arch(0, FL, 2 * orders[i + 1], SP + orders[i + 1], 14 if k.lod == 0 else 8)
                        lv.poly_face(k, o.difference(q), 0.26 * (i + 1))
        for q in (-1, 1):                                                     # sides
            with k.use("stone"):
                lv.quads(k, [[(q * 3.75, 0, FOOT), (q * 3.75, 1.4, FOOT), (q * 3.75, 1.4, 7.0), (q * 3.75, 0, 7.0)][::q]])
            with k.use("trim"):
                lv.quads(k, [[(q * 3.75, 0, 7.0), (q * 3.75, 2.5, 7.0), (q * 2.3, 2.5, 7.0), (q * 2.3, 0, 7.0)][::q], [(q * 2.3, 0, 7.0), (q * 2.3, 2.5, 7.0), (0, 2.5, 9.6), (0, 0, 9.6)][::q]])
        if k.lod < 2:
            with k.use("trim"):
                for q in (-1, 1):
                    k.box(1.62, 0.95, FL + 0.45 - FOOT, q * 2.92, -0.47, FOOT)                      # plinth and cornice of the columns
                    k.box(1.75, 1.0, 0.3, q * 2.92, -0.45, 4.15, bottom=True); k.box(1.95, 1.12, 0.35, q * 2.92, -0.5, 4.5, bottom=True)
                    if k.lod == 0:
                        for x in (2.3, 2.72, 3.14, 3.56):
                            k.lathe([(0.17, 1.5), (0.17, 1.62), (0.12, 1.75), (0.115, 2.55), (0.16, 2.62), (0.16, 2.72), (0.115, 2.8), (0.11, 3.75), (0.2, 4.15)], 7, q * x, -0.7, crease=45)
                    else:
                        k.box(1.4, 0.3, 2.7, q * 2.92, -0.7, 1.45, top=False)
                    s.slab(k, *sorted((q * 2.35, q * 3.85)), 6.55, 7.0, 0.2)                          # block of the pinnacle
                    if k.lod == 0:
                        cv.carve(k, cv.saint("book" if q < 0 else "bless", "", True, 0), 420, "trim", q * 3.08, 5.25, -0.3, 1.5, wall=9)
                        k.lathe([(0.12, 4.86), (0.3, 5.1), (0.34, 5.25)], 7, q * 3.08, -0.3)
                        cv.carve(k, PEAK, 110, "trim", q * 3.09, 7.0, -0.07, 1.0)
                        g8.relief(k, Polygon([(q * 2.45, 7.0), (q * 3.72, 7.0), (q * 3.6, 7.45), (q * 3.25, 7.75), (q * 3.09, 8.35), (q * 2.93, 7.75), (q * 2.57, 7.45)]).buffer(0), 0.12, 0.05)
                        k.box(0.12, 0.12, 0.75, q * 3.09, 0.0, 8.3); k.box(0.42, 0.12, 0.14, q * 3.09, 0.0, 8.65, bottom=True)
                    p = [(q * 2.25, 7.0), (q * 2.7, 7.0), (0, 9.95), (0, 9.5)]                        # moulding of the gable
                    g8.relief(k, Polygon(p), 0.25)
                    if k.lod == 0:
                        for i in range(6):                                   # flowers along the slopes
                            t = (i + 0.7) / 6.6
                            cv.carve(k, cv.rose(), 64, "trim", q * 2.72 * (1 - t), 7.2 + 2.95 * t, -0.06, 1.05, wall=0.1)
                        with k.use("carved"):                                  # leaves under the moulding, a row of teeth below them
                            lv.poly_face(k, Polygon([(q * 2.22, 6.95), (0, 9.42), (0, 9.02), (q * 1.95, 6.85)]).buffer(0), -0.07)
                        with k.use("dentil"):
                            lv.poly_face(k, Polygon([(q * 1.93, 6.84), (0, 9.0), (0, 8.84), (q * 1.8, 6.84)]).buffer(0), -0.04)
            if k.lod == 0:
                with k.use("carved"):
                    ring = arch(0, SP, 5.2, SP + 2.6, 16).difference(arch(0, SP - 1, 4.65, SP + 2.32, 16))
                    g8.relief(k, ring, 0.1)
                with k.use("trim"):
                    g8.relief(k, disc(0, 8.05, 0.66, 14).difference(disc(0, 8.05, 0.54, 14)), 0.1)
                    a = np.radians(np.linspace(4, 176, 26))                       # zigzag round the arch
                    lv.tris(k, [[(2.34 * math.cos(u), -0.03, SP + 2.34 * math.sin(u)), (2.34 * math.cos(v), -0.03, SP + 2.34 * math.sin(v)), (2.52 * math.cos((u + v) / 2), -0.13, SP + 2.52 * math.sin((u + v) / 2))][::-1] for u, v in zip(a[:-1], a[1:])])
                cv.carve(k, CHRIST, 260, "trim", 0, 8.05, 0, 1.0)
                with k.use("trim"), k.nocollide():                                # Saint Francis on his column before the window
                    k.lathe([(0.34, 9.6), (0.26, 9.75), (0.22, 10.0)], 8, 0, 0, crease=50); k.box(0.95, 0.75, 0.16, 0, 0.0, 10.72, bottom=True)
                cv.carve(k, cv.leaf_head(), 170, "trim", 0, 9.98, 0, 0.33, wall=99)
                cv.carve(k, cv.saint("bless", "", False, 0), 640, "trim", 0, 10.9, 0, 2.05, wall=9)
            # porch: walls, vault, door
            with k.use("plaster"):
                lv.gate_rim(k, gate, 1.4, 3.6)
            with k.use("trim"):
                lv.poly_face(k, gate.difference(arch(0, FL, 2.1, 4.9, 10)), 3.6)
            pane(k, arch(0, FL, 2.1, 4.9, 10), 3.66, "door")
            k.lamp(0, 2.0, 4.6, 12)
        with k.use("step"):
            n = 7
            z = [FL * i / n for i in range(n + 1)]
            if k.lod < 2:
                for i in range(n):
                    y = -1.75 + 0.3 * i
                    lv.quads(k, [[(-2.1, y, z[i] - (0.6 if i == 0 else 0)), (2.1, y, z[i] - (0.6 if i == 0 else 0)), (2.1, y, z[i + 1]), (-2.1, y, z[i + 1])], [(-2.1, y, z[i + 1]), (2.1, y, z[i + 1]), (2.1, y + 0.3, z[i + 1]), (-2.1, y + 0.3, z[i + 1])]])
                    if y < -0.9:
                        lv.quads(k, [[(q * 2.1, y, -0.6), (q * 2.1, y + 0.3, -0.6), (q * 2.1, y + 0.3, z[i + 1]), (q * 2.1, y, z[i + 1])][::q] for q in (-1, 1)])
                k.flat([(-2.3, 0.35), (2.3, 0.35), (2.3, 1.4), (1.5, 1.4), (1.5, 3.7), (-1.5, 3.7), (-1.5, 1.4), (-2.3, 1.4)], FL)
        if k.lod == 0:
            with k.use("grille"):
                for q in (-1, 1):
                    f = [(q * 1.8, -1.6, 0.12), (q * 1.8, 0.35, 1.12), (q * 1.8, 0.35, 1.93), (q * 1.8, -1.6, 0.93)]
                    uv = [(p[1], p[2]) for p in f]
                    k.face(f, uv=uv); k.face(f[::-1], uv=uv[::-1])
            with k.use("lamp"), k.nocollide():
                k.box(0.26, 0.26, 0.34, 0, 2.0, 4.7, bottom=True)
            with k.use("iron"):
                for q in (-1, 1):
                    k.beam((q * 1.8, -1.6, 0.95), (q * 1.8, 0.35, 1.95), 0.07); k.beam((q * 1.8, -1.6, 0.0), (q * 1.8, -1.6, 1.0), 0.09)
                    k.beam((q * 1.8, 0.35, 1.0), (q * 1.8, 0.35, 2.0), 0.09)


# ---- turrets --------------------------------------------------------------------------------------------------------------------------------------------------------------

def turret(k):
    """Stair turret on a square base, frame with the origin on its axis."""
    h, h2 = 2.05, 1.95
    sq = lambda v: [(-v, -v), (v, -v), (v, v), (-v, v)]
    with k.use("brick"):
        k.prism(sq(h), FOOT, 13.9, top=False); k.prism(sq(h2), 13.9, 18.7, top=False)
    with k.use("stone"):
        k.prism(sq(h + 0.12), FOOT, 3.2, top=False)
        g8.skirt(k, sq(h + 0.12), 3.2, sq(h), 3.45)
        for x in (-1, 1):
            for y in (-1, 1):
                k.box(0.75, 0.75, 10.6, x * (h - 0.34), y * (h - 0.34), 3.4); k.box(0.75, 0.75, 4.8, x * (h2 - 0.34), y * (h2 - 0.34), 13.9, top=False)
    for i in (0, 1, 3):
        with k.at(0, 0, 0, yaw=90 * i):
            for q in (-1, 1):
                quoins(k, q * (h - 0.72), 3.5, 13.6, -q, 0.0, 0.3, 0.55, -h - 0.015); quoins(k, q * (h2 - 0.72), 14.1, 18.5, -q, 0.0, 0.3, 0.55, -h2 - 0.015)
            if k.lod == 0:
                with k.use("dentil"):
                    lv.poly_face(k, sbox(-h2 - 0.1, 18.35, h2 + 0.1, 18.58), -h2 - 0.12)
    with k.use("trim"):
        s.ring_cornice(k, sq(h), 0.16, 0.3, 13.75, kind="string")
        s.ring_cornice(k, sq(h2), 0.42, 0.85, 18.6)
    with k.use("metal"):
        k.pyramid(sq(h2 + 0.4), 2.4, 19.45) if k.lod < 2 else k.pyramid(sq(h2), 3.0, 18.7)
    c = 1 / math.cos(math.pi / 8)
    n = 8 if k.lod < 2 else 6
    with k.use("stone"):
        k.prism(lv.ngon(n, 1.72 * c), 19.5, 24.8, top=False)
    if k.lod < 2:
        for i in range(8):
            with k.at(0, 0, 0, yaw=45 * i):
                if i % 2:
                    with k.use("brick"):
                        lv.poly_face(k, sbox(-0.36, 20.4, 0.36, 24.0), -1.74)
                    for q in (-1, 1):
                        quoins(k, q * 0.36, 20.4, 24.0, -q, 0.0, 0.16, 0.5, -1.755)
                else:
                    pane(k, arch(0, 21.0, 0.34, 23.6, 6) if k.lod == 0 else sbox(-0.17, 21.0, 0.17, 23.5), -1.74, "dark")
                    if k.lod == 0:
                        with k.use("trim"):
                            with k.at(0, -1.72):
                                window_frame(k, arch(0, 21.0, 0.34, 23.6, 6), 0.12, 0.05)
    with k.use("trim"):
        s.ring_cornice(k, lv.ngon(n, 1.72 * c), 0.36, 0.55, 24.6)
    with k.use("spire"):
        prof = [(2.12, 25.1) if k.lod < 2 else (1.72, 24.8), (1.5, 26.1), (1.1, 27.4), (0.78, 28.9), (0.1, 35.3)]
        for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
            g8.skirt(k, lv.ngon(n, r0 * c), z0, lv.ngon(n, r1 * c), z1)
    if k.lod < 2:
        with k.use("metal"):
            k.lathe([(0.1, 35.2), (0.24, 35.5), (0.12, 35.75), (0.3, 36.1), (0.08, 36.5)], 6, crease=50)
        cross(k, 2.3, 0.62, 0, 0, 36.4, 0.13)


# ---- body ----------------------------------------------------------------------------------------------------------------------------------------------------------------------

def nave(k):
    y0, y1, y2, y3 = FRONT_Y, *CROSS, END
    for q in k.mirrored():
        # aisle: front with half a gable, side with four bays
        with k.at(0, y0):
            up = lambda x: 13.5 - 0.7 * (x - W)                                 # roof of the aisle
            p = Polygon([(4.5, FOOT), (AISLE, FOOT), (AISLE, up(AISLE)), (W, up(W)), (4.5, up(W))])
            o = arch(8.25, 3.8, 1.75, 7.25, 8)
            with k.use("brick"):
                lv.poly_face(k, p.difference(o) if k.lod == 0 else p, 0)
            if k.lod == 0:
                with k.use("trim"):
                    lv.rim(k, o, 0, 0.3)
                    window_frame(k, o, 0.3, 0.05)
                    s.slab(k, 7.2, 10.2, 3.3, 3.6, 0.15)
                pane(k, o, 0.3, "glass")
                for q_ in (-1, 1):
                    quoins(k, 8.25 + q_ * 1.17, 3.8, 6.4, q_, 0.0, 0.34)
                quoins(k, AISLE - 0.95, 0.4, 9.3, -1, 0.0, 0.34)
                foil_window(k, 8.6, 9.6, 0.42, 0, disc(8.6, 9.6, 0.62, 8))
            else:
                pane(k, o.simplify(0.1), -0.05, "glass")
            with k.use("trim"):
                x1, x0 = AISLE + 0.45, W - 0.5
                a, b = up(x1), up(x0)
                lv.quads(k, [[(x0, -0.3, b + 0.3), (x1, -0.3, a + 0.3), (x1, 0.3, a + 0.3), (x0, 0.3, b + 0.3)], [(x0, -0.3, b - 0.15), (x1, -0.3, a - 0.15), (x1, -0.3, a + 0.3), (x0, -0.3, b + 0.3)],
                             [(x0, 0, b - 0.15), (x1, 0, a - 0.15), (x1, -0.3, a - 0.15), (x0, -0.3, b - 0.15)], [(x1, -0.3, a - 0.15), (x1, 0.3, a - 0.15), (x1, 0.3, a + 0.3), (x1, -0.3, a + 0.3)]])
        with k.use("stone"):
            k.box(1.1, 1.0, 7.4 - FOOT, AISLE - 0.4, y0 - 0.3, FOOT, top=False); k.box(1.0, 1.1, 7.4 - FOOT, AISLE + 0.2, y0 + 0.65, FOOT, top=False)
            k.box(0.9, 0.8, 1.9, AISLE - 0.35, y0 - 0.1, 7.4)
        with k.along((AISLE, y0), (AISLE, y1)) as L:
            bay = L / 4
            xs = tuple(bay * (i + 0.5) for i in range(4))
            door = q > 0                                                      # the side door is known only on the south-east side
            with k.use("brick"):
                s.front(k, L, FOOT, 9.3, [Row(xs[:3] if door else xs, 3.8, 1.75, 3.45, "arch", frame=0.26, sill=0.2)], depth=0.35)
            with k.use("stone"):
                s.band(k, L, FOOT, 1.4, 0.14)
                for i in range(1, 4):
                    lv.buttress(k, bay * i, 0.95, ((5.2, 0.95), (7.9, 0.55)), FOOT)
                    for d in (-1, 1):
                        quoins(k, bay * i + d * 0.475, 1.4, 8.4, d)
                quoins(k, 0.5, 1.4, 8.4, 1); quoins(k, L - 0.02, 1.4, 8.4, -1)
            with k.use("trim"):
                s.mould(k, [(0, 0), (L, 0)], 0.4, 0.55, 8.95)
                if k.lod == 0:
                    with k.at(L / 2):
                        lv.corbels(k, L, 8.6, 0.32, 0.26, 0.22, 0.62)
            if door:
                side_door(k, xs[3])
        with k.use("roof"):
            lv.quads(k, [[(AISLE + 0.42, y0, 9.35), (AISLE + 0.42, y1, 9.35), (W, y1, 13.5), (W, y0, 13.5)]])
        # nave wall with groups of three windows
        with k.along((W, y0), (W, y1)) as L:
            bay = L / 4
            mid = tuple(bay * (i + 0.5) for i in range(4))
            with k.use("brick"):
                s.front(k, L, 13.2, EAVE - 0.4, [Row(mid, 15.0, 0.62, 2.6, "arch", frame=0.2, sill=0.15), Row(tuple(x + d for x in mid for d in (-0.95, 0.95)), 15.0, 0.62, 2.0, "arch", frame=0.2, sill=0.15)], depth=0.3)
            with k.use("stone"):
                for i in range(5):
                    x = min(max(bay * i, 0.4), L - 0.4)
                    if k.lod < 2:
                        s.slab(k, x - 0.42, x + 0.42, 13.3, EAVE - 0.4, 0.22, top=False, bottom=False)
            with k.use("trim"):
                s.mould(k, [(0, 0), (L, 0)], 0.45, 0.6, EAVE - 0.5)
                if k.lod == 0:
                    with k.at(L / 2):
                        lv.corbels(k, L, EAVE - 0.85, 0.32, 0.26, 0.25, 0.62)
        # transept
        with k.along((AISLE, y1), (ARM, y1)) as L, k.use("brick"):
            lv.poly_face(k, sbox(0, FOOT, L, EAVE), 0)
        with k.along((W, y1), (AISLE, y1)) as L, k.use("brick"):
            lv.poly_face(k, sbox(0, 9.0, L, EAVE), 0)
        with k.along((ARM, y2), (W, y2)) as L, k.use("brick"):
            lv.poly_face(k, sbox(0, FOOT, L, EAVE), 0)
        for a, b, outer, eye in ((W, ARM, -0.5, 4.6), (ARM, W, 0.5, None)):          # cornice, stone corner and round window of the two side walls
            if k.lod == 2:
                break
            with k.along((a, y1 if a == W else y2), (b, y1 if a == W else y2)) as L:
                with k.use("trim"):
                    s.mould(k, [(0, 0), (L, 0)], 0.45, 0.6, EAVE - 0.5)
                    if k.lod == 0:
                        with k.at(L / 2):
                            lv.corbels(k, L, EAVE - 0.85, 0.32, 0.26, 0.25, 0.62)
                with k.use("stone"):
                    x = outer % L
                    s.slab(k, x - 0.5, x + 0.5, FOOT, EAVE - 0.4, 0.2, top=False, bottom=False)
                    quoins(k, x - 0.5 if outer < 0 else x + 0.5, 1.4, EAVE - 0.6, -1 if outer < 0 else 1)
                    if a == ARM:
                        s.band(k, ARM - AISLE, FOOT, 1.4, 0.14)
                if k.lod == 0 and eye:
                    o = foil(eye, 15.9, 0.75)
                    with k.use("trim"):
                        window_frame(k, o, 0.2, 0.07)
                    pane(k, o, -0.03, "dark")
        with k.along((ARM, y1), (ARM, y2)) as L:
            m = L / 2
            wall = Polygon([(0, FOOT), (L, FOOT), (L, EAVE), (m, RIDGE), (0, EAVE)])
            big = [arch(m + d * 1.35, 9.2, 1.5, 15.2, 8) for d in (-1, 1)]
            low = [arch(m + d * 2.3, 3.8, 1.3, 7.0, 8) for d in (-1, 1)]
            rose = disc(m, 18.6, 1.1, 14)
            ops = unary_union([*big, *low, rose])
            with k.use("brick"):
                lv.poly_face(k, wall.difference(ops) if k.lod == 0 else wall, 0)
            for o in (*big, *low, rose):
                if k.lod == 0:
                    with k.use("trim"):
                        lv.rim(k, o, 0, 0.35); window_frame(k, o, 0.28, 0.06)
                    pane(k, o, 0.35, "glass")
                else:
                    pane(k, o.simplify(0.15), -0.05, "glass")
            with k.use("stone"):
                for x in (0.45, L - 0.45):
                    lv.buttress(k, x, 1.0, ((7.8, 1.1), (17.2, 0.6)), FOOT)
                    quoins(k, 0.95 if x < 1 else L - 0.95, 1.4, 17.0, 1 if x < 1 else -1)
                s.band(k, L, FOOT, 1.4, 0.16); s.band(k, L, 8.0, 8.4, 0.16)
            with k.use("trim"):
                for d in (-1, 1):                                              # coping of the gable
                    a, b = (m + d * (m + 0.5), EAVE - 0.35), (m, RIDGE + 0.35)
                    lv.quads(k, [[(a[0], -0.35, a[1]), (a[0], 0.3, a[1]), (b[0], 0.3, b[1]), (b[0], -0.35, b[1])][::d], [(a[0], -0.35, a[1] - 0.45), (a[0], -0.35, a[1]), (b[0], -0.35, b[1]), (b[0], -0.35, b[1] - 0.45)][::d], [(a[0], 0, a[1] - 0.45), (a[0], -0.35, a[1] - 0.45), (b[0], -0.35, b[1] - 0.45), (b[0], 0, b[1] - 0.45)][::d]])
                if k.lod < 2:
                    k.box(0.4, 0.4, 1.3, m, -0.05, RIDGE + 0.3)
                    for x in (-0.25, L + 0.25):
                        k.box(0.7, 0.8, 0.75, x, 0.0, EAVE - 0.95, bottom=True)
        ym = (y1 + y2) / 2
        with k.use("roof"):
            wr = W + 0.4
            lv.quads(k, [[(wr, y1, EAVE), (ARM + 0.05, y1, EAVE), (ARM + 0.05, ym, RIDGE), (0, ym, RIDGE)], [(ARM + 0.05, y2, EAVE), (wr, y2, EAVE), (0, ym, RIDGE), (ARM + 0.05, ym, RIDGE)]])
            lv.quads(k, [[(wr, y0, EAVE), (wr, y1, EAVE), (0, y1, RIDGE), (0, y0, RIDGE)], [(wr, y2, EAVE), (wr, y3, EAVE), (0, y3, RIDGE), (0, y2, RIDGE)]])
            lv.tris(k, [[(wr, y1, EAVE), (0, ym, RIDGE), (0, y1, RIDGE)], [(wr, y2, EAVE), (0, y2, RIDGE), (0, ym, RIDGE)]])
        # choir with a low side room
        with k.along((W, y2), (W, y3)) as L:
            with k.use("brick"):
                s.front(k, L, 10.0, EAVE - 0.4, [Row((L / 2 - 1.0, L / 2 + 1.0), 13.0, 1.0, 4.0, "arch", frame=0.25, sill=0.2)], depth=0.3)
            with k.use("trim"):
                s.mould(k, [(0, 0), (L, 0)], 0.45, 0.6, EAVE - 0.5)
        with k.along((AISLE + 0.1, y2), (AISLE + 0.1, y3)) as L:
            with k.use("brick"):
                s.front(k, L, FOOT, 9.2, [Row((L * 0.25, L * 0.5, L * 0.75), 4.0, 1.2, 3.0, "arch", frame=0.25, sill=0.2)], depth=0.3)
            with k.use("trim"):
                s.mould(k, [(0, 0), (L, 0)], 0.35, 0.5, 8.9)
        with k.along((AISLE + 0.1, y3), (4.6, y3)) as L, k.use("brick"):
            lv.poly_face(k, sbox(0, FOOT, L, 9.4), 0)
        with k.use("roof"):
            lv.quads(k, [[(AISLE + 0.4, y2, 9.35), (AISLE + 0.4, y3, 9.35), (W, y3, 11.0), (W, y2, 11.0)]])
        with k.along((AISLE + 0.1, y3), (W, y3)) as L, k.use("brick"):
            lv.quads(k, [[(0, 0, 9.3), (L, 0, 9.3), (L, 0, 11.0), (0, 0, 9.44)]])
        if k.lod < 2:                                                            # verge, so that the underside of the roof is not seen from behind
            with k.use("trim"):
                k.beam((AISLE + 0.45, y3 + 0.02, 9.38), (W, y3 + 0.02, 11.03), 0.3, 0.32)
    # gables of the nave
    with k.at(0, y0), k.use("brick"):
        lv.poly_face(k, Polygon([(-W, 9), (W, 9), (W, EAVE), (0, RIDGE), (-W, EAVE)]), 0)
    with k.at(0, y3, 0, yaw=180):
        with k.use("brick"):
            lv.poly_face(k, Polygon([(-W, FOOT), (W, FOOT), (W, EAVE), (0, RIDGE + 0.3), (-W, EAVE)]), 0)
        with k.use("trim"):
            for d in (-1, 1):
                lv.quads(k, [[(d * (W + 0.5), -0.3, EAVE - 0.1), (d * (W + 0.5), 0.3, EAVE - 0.1), (0, 0.3, RIDGE + 0.5), (0, -0.3, RIDGE + 0.5)][::d], [(d * (W + 0.5), -0.3, EAVE - 0.6), (d * (W + 0.5), -0.3, EAVE - 0.1), (0, -0.3, RIDGE + 0.5), (0, -0.3, RIDGE)][::d],
                             [(d * (W + 0.5), 0, EAVE - 0.6), (d * (W + 0.5), -0.3, EAVE - 0.6), (0, -0.3, RIDGE), (0, 0, RIDGE)][::d]])
    with k.at(0, y0 + 0.0), k.use("trim"):
        if k.lod < 2:
            k.beam((-W - 0.3, 0, EAVE), (0, 0, RIDGE + 0.15), 0.5, 0.4); k.beam((0, 0, RIDGE + 0.15), (W + 0.3, 0, EAVE), 0.5, 0.4)
    apse(k)


def apse(k):
    r, y = 5.55, END
    n = 5
    a = [math.pi * i / n for i in range(n + 1)]
    p = [(r * math.cos(t), y + r * math.sin(t)) for t in a]
    for i, (u, v) in enumerate(zip(p[:-1], p[1:])):
        with k.along(u, v) as L:
            with k.use("brick"):
                s.front(k, L, FOOT, 13.6, [Row((L / 2,), 5.2, 1.4, 6.4, "arch", frame=0.25, sill=0.2)], depth=0.35)
            with k.use("stone"):
                s.band(k, L, FOOT, 1.4, 0.14)
                if k.lod < 2:
                    for x in (0.28, L - 0.28):
                        s.slab(k, x - 0.28, x + 0.28, 1.4, 13.4, 0.12, top=False, bottom=False)
    with k.use("trim"):
        s.mould(k, p, 0.4, 0.6, 13.3)
    q = [(1.075 * x, y + 1.075 * (b - y)) for x, b in p]
    with k.use("roof"):
        lv.tris(k, [[(*u, 13.85), (*v, 13.85), (0, y, 18.2)] for u, v in zip(q[:-1], q[1:])])


def side_door(k, x):
    """Small porch with a gable in the last bay of the aisle."""
    with k.use("trim"):
        body = Polygon([(x - 1.5, FOOT), (x + 1.5, FOOT), (x + 1.5, 4.1), (x, 5.9), (x - 1.5, 4.1)])
        gate = arch(x, 0.35, 1.5, 3.7, 8)
        lv.poly_face(k, body.difference(gate) if k.lod == 0 else body, -0.9)
        if k.lod == 0:
            lv.gate_rim(k, gate, -0.9, -0.3)
        lv.quads(k, [[(x + 1.5, -0.9, FOOT), (x + 1.5, 0, FOOT), (x + 1.5, 0, 4.1), (x + 1.5, -0.9, 4.1)], [(x - 1.5, 0, FOOT), (x - 1.5, -0.9, FOOT), (x - 1.5, -0.9, 4.1), (x - 1.5, 0, 4.1)]])
    with k.use("metal"):
        lv.quads(k, [[(x + 1.7, -1.0, 3.95), (x + 1.7, 0, 3.95), (x, 0, 6.0), (x, -1.0, 6.0)], [(x - 1.7, 0, 3.95), (x - 1.7, -1.0, 3.95), (x, -1.0, 6.0), (x, 0, 6.0)]])
    pane(k, gate, -0.3 if k.lod == 0 else -0.95, "door")
    if k.lod == 0:
        with k.use("step"):
            k.box(2.2, 0.5, 0.36 + 0.6, x, -1.15, -0.6)
            k.flat([(x - 0.75, -0.9), (x + 0.75, -0.9), (x + 0.75, -0.3), (x - 0.75, -0.3)], 0.36)


def tower(k):
    tower_base(k)
    for i in faces(k):
        with k.at(-CORE, -CORE):
            c = CORE
            opening = arch(c, 9.5, 3.0, 17.1, 12)
            hole = i != 2
            if i == 2:                                                       # towards the nave only the upper part is free
                with k.use("brick"):
                    lv.poly_face(k, sbox(0, 17.0, 2 * c, 23.3), 0)
            else:
                with k.use("brick"):
                    p = sbox(0, 7.3, 2 * c, 23.3)
                    lv.poly_face(k, p.difference(opening) if k.lod == 0 else p, 0)
                big_window(k, c)
                for q in (-1, 1):
                    quoins(k, c + q * 2.5, 7.6, 19.3, -q, 0.0, 0.3); quoins(k, c + q * 1.86, 9.5, 15.6, q, 0.0, 0.3)
                if k.lod < 2:
                    foil_window(k, c, 18.8, 0.5, 0, unary_union([sbox(c - 0.8, 18.5, c + 0.8, 19.1), sbox(c - 0.3, 18.0, c + 0.3, 19.6)]))
        if i != 2:
            for x in (-3.05, 3.05):
                buttress(k, x)
        if i in (1, 3):                                                      # strong rear buttress towards the turret
            x = 3.45 if i == 1 else -3.45
            with k.use("stone"):
                k.box(1.1, 1.65, 16.6 - 7.0, x, -CORE - 0.78, 7.0, top=False)
                lv.slab_yz(k, x, 1.1, [(CORE, 16.6), (CORE + 1.6, 16.6), (CORE + 1.3, 17.4), (CORE + 1.3, 19.3), (CORE, 20.2)])
    with k.use("stone"):                                                      # the corner between two buttresses
        for a in (-1, 1):
            for b in (-1, 1):
                k.box(0.55, 0.55, 23.3 - 7.0, a * (CORE - 0.2), YC + b * (CORE - 0.2), 7.0, top=False)
    gallery(k)
    belfry(k)
    clock_stage(k)
    spire(k)


def build(k):
    materials(k)
    tower(k)
    portal(k)
    for q in (-1, 1):
        with k.at(q * 5.36, 12.4):
            turret(k)
    nave(k)


if __name__ == "__main__":
    s.write("st_francis_church", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w54246264"], info={"name": "Assisi Szent Ferenc-templom", "name_en": "Church of Saint Francis of Assisi", "year": 1879, "architect": "Ybl Miklós"})
