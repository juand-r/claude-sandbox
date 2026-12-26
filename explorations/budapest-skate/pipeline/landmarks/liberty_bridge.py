"""Liberty Bridge (Szabadsag hid), 1894-1896, Janos Feketehazy and Virgil Nagy, rebuilt 1946.            run: python landmarks/liberty_bridge.py

Frame: x along the bridge to Pest, y across it (north is +y), z = 0 at the water, 96.5 m above the sea.

Looked up (docs/landmarks.md; W = Wikipedia, D = Danube Commission album, L = laser points, O = OpenStreetMap):
  length 333.6 m, spans 79.3 + 175 + 79.3 m, width 20.1 m, hung girder of 46.94 m in the middle (W); piers at x = -88.8 and 86.7, 5.4 m thick, 26.4 m long (O);
  birds 46 m above the zero of the gauge = 141 m above the sea (W); toll houses at the Pest end 5.8 x 5.7 m (O).
Altitude of the road: 111.7 m near the Pest tower (L). The underside of the lower girder (D) is 111.06 m in the middle and 108.40 m at 80 m, which a parabola of 4.156e-4 d2 joins.
  Photo 03 shows the underside about 2.4 m below the footway in the middle, so the road is at 113.40 m there; from the middle to the tower it falls by 1.7 m. It is drawn as a parabola
  for 60 m and then straight with 2.86 percent, which gives 111.75 m at the towers and 109.5 m at the ends (the ground at the Buda end is at 109.3 m).
Measured on photographs, 5 to 10 percent: the top girder is a parabola in the main span, its top 1.65 m above the footway in the middle (07) and 17.9 m at the towers (03, by the ratio
  of nine panels), and falls with the power 1.8 of the distance to 1.4 m at the ends (05); panels of 8.0 and 7.9 m; beam of the gate 17.9 m, crown of its arch 14.4 m, capitals of the masts
  22.6 to 24.1 m above the road (06, 07); lamps 10 m high in the middle and at the ends, 6.5 m on the girders between (07).
Guessed: the stone body of the ends below the street.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export, rect  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_group2 import BELOW, calm, coarse_light, beside, FOOTWAY, WATER, Road, bar, bars, battered, crook, crossbeams, drape, edge_of, halved, laced, lantern4, grille, loft, meet, nose, rings, sheets, scaled, strips, veil, wall_to_ground  # noqa: E402

E, N, FRONT = 1109.12, -1352.91, 142.7
site = Site(E, N, FRONT)
PIERS = (-88.8, 86.7)
MID, HALF, SIDE = -1.05, 87.75, 79.3
ENDS = (PIERS[0] - SIDE, PIERS[1] + SIDE)
TRUSS_Y, EDGE_Y, RAIL_Y = 6.75, 10.0, 9.78
MAIN_PANELS, SIDE_PANELS = 22, 10
CHORD_W, CHORD_H = 1.0, 0.6                                        # top girder: as wide as a bench
BEAM_Z, CROWN_Z, CAPITAL = 17.9, 14.4, (22.6, 24.1)                # heights above the footway at the towers


def road_line():
    def alt(x):
        d = abs(x - MID)
        return 113.40 - 0.0286 / 120 * d * d if d <= 60 else 113.40 - 0.0286 * 30 - 0.0286 * (d - 60)
    xs = sorted({*np.round(np.linspace(ENDS[0], ENDS[1], 23), 2), *PIERS, MID})
    return Road([(x, alt(x)) for x in xs] + [(CITY[0], alt(CITY[0])), (CITY[1], alt(CITY[1]))])


NAME = "Szabadság híd"                                             # of the deck on the map
CITY = tuple(float(np.median(edge_of(site, NAME, s, [-8.0, -4.0, 0.0, 4.0, 8.0]))) for s in (-1, 1))      # behind the abutments the ground of the city begins: 167.8 m on both sides
RAMP = 0.058                                                       # slope of the squares towards the bridge, which ends 3.9 m above the terrain in Buda and 1.3 m in Pest
road = road_line()
LINES = [road.deck(), *[beside(road.deck(), [(-168, y), (168, y)]) for y in (-8.1, 7.9)]]              # the map shows the footways as decks of their own
PADS = [p for s in (-1, 1) for p in meet(site, NAME, LINES, s, -10.0, 10.2 if s < 0 else 9.7, slope=RAMP, signs=(-1,), back=4.0)]
# The quay streets run along the foot of the abutments, closer than the slope of a pad: this strip of their floor belongs to the model. (from x, to x, altitude)
quay = lambda x: site.altitude() + float(np.median(site.ground(np.full(21, x), np.linspace(-10, 10, 21))))
FLOORS = [(ENDS[0], -165.6, quay(-165.4)), (163.6, ENDS[1], quay(163.4))]
CUT = [[(a, -10.6), (b, -10.6), (b, 10.6), (a, 10.6)] for a, b, _ in FLOORS]


def top_z(x):
    """Top of the upper girder."""
    d = np.abs(np.asarray(x, float) - MID)
    s = np.clip(d - HALF, 0, SIDE)
    return road.z(x) + FOOTWAY + np.where(d <= HALF, 1.65 + 16.25 * (d / HALF) ** 2, 1.4 + 16.5 * (1 - s / SIDE) ** 1.8)


def low_z(x):
    """Underside of the lower girder: the album's parabola in the main span, a flatter arch in the side spans."""
    x = np.asarray(x, float)
    d = np.abs(x - MID)
    s = np.clip(d - HALF, 0, SIDE)
    return np.where(d <= HALF, 111.06 - 4.156e-4 * d * d - WATER, road.z(x) - 1.75 - 2.2 * np.clip(1 - s / 45, 0, 1) ** 2)


def nodes():
    """Panel points of the girders and the side to which each panel leans: +1 when the tower is on its left."""
    main = np.linspace(PIERS[0], PIERS[1], MAIN_PANELS + 1)
    left = np.linspace(ENDS[0], PIERS[0], SIDE_PANELS + 1)
    right = np.linspace(PIERS[1], ENDS[1], SIDE_PANELS + 1)
    return left, main, right


def materials(k):
    k.material("steel", "#5a7d60", pattern="none", vary=0.09, rough=0.55, cold=True)
    k.material("plates", "#668a6b", pattern="planks", size=(1.33, 4.0), line=0.03, color2="#3c5a43", vary=0.08, rough=0.5, cold=True)
    k.material("riveted", "#5a7d60", pattern="panes", size=(0.24, 0.2), line=0.0, vary=0.09, rough=0.55, cold=True)
    k.material("laces", "#5a7d60", pattern="lattice", size=(1, 1), line=0.2, rough=0.55, cold=True)
    k.material("cross", "#5a7d60", pattern="lattice", size=(1, 1), line=0.07, rough=0.55, cold=True)
    k.material("web", "#5a7d60", pattern="lattice", size=(1, 1), line=0.17, rough=0.55, cold=True)
    k.material("shade", "#24382a", pattern="none", vary=0.1, rough=0.8, cold=True)
    k.material("under", "#33483a", pattern="planks", size=(1.3, 1.4), line=0.05, color2="#1b2a20", vary=0.12, rough=0.8, cold=True)
    k.material("asphalt", "#77756f", pattern="none", vary=0.1, rough=0.95)
    k.material("stone", "#cdc3b0", pattern="ashlar", size=(1.7, 0.62), line=0.016, color2="#7d7363", vary=0.14, rough=0.9)
    k.material("trim", "#d8cfbd", pattern="none", vary=0.08, rough=0.9)
    k.material("quay", "#a89c88", pattern="ashlar", size=(1.4, 0.6), line=0.02, color2="#6b6154", vary=0.2, rough=0.93)
    k.material("zinc", "#98a39e", pattern="seams", size=(0.5, 2.0), line=0.03, vary=0.08, rough=0.5, metal=0.3)
    k.material("gold", "#d9a441", pattern="none", rough=0.28, metal=0.9)
    k.material("bird", "#33362f", pattern="none", vary=0.1, rough=0.55, metal=0.4, cold=True)
    k.material("red", "#a5302c", rough=0.5)
    k.material("white", "#e4dfd2", rough=0.5)
    k.material("blue", "#2f5a9c", rough=0.5)
    k.material("glass", "#fdf3da", kind="light", lit=1.5, rough=0.3)
    k.material("window", "#2c3436", kind="window", rough=0.12)
    k.material("bulb", "#e9fff4", kind="light", lit=2.0, rough=0.3)  # by this name bridge_lamps.py knows that it lights no street


# ---- the two girders --------------------------------------------------------------------------------------------------------------------------------

def girders(k):
    left, main, right = nodes()
    x = np.unique(np.concatenate([left, main, right, np.arange(ENDS[0], ENDS[1], 5.0)])) if k.lod == 0 else np.unique(np.concatenate([q[::k.lod] for q in (left, main, right)]))
    zt, zl = top_z(x), low_z(x)
    A, B = [], []                                                   # members: uprights, then slanting ones from the top (tower side) to the foot of the next upright
    for q, lean in ((left, -1), (main[:MAIN_PANELS // 2 + 1], 1), (main[MAIN_PANELS // 2:], -1), (right, 1)):
        q = q if lean > 0 else q[::-1]                              # from the tower outwards
        t, u = top_z(q) - 0.35, low_z(q) + 0.35
        A += [np.column_stack([q[1:-1], 0 * q[1:-1], u[1:-1]]), np.column_stack([q[1:], 0 * q[1:], u[1:]])]
        B += [np.column_stack([q[1:-1], 0 * q[1:-1], t[1:-1]]), np.column_stack([q[:-1], 0 * q[:-1], t[:-1]])]
    m = main[MAIN_PANELS // 2]
    A.append([[m, 0, float(low_z(m))]]); B.append([[m, 0, float(top_z(m)) - 0.3]])
    A, B = np.concatenate(A), np.concatenate(B)
    for s in (-1, 1):
        y = s * TRUSS_Y
        with k.use("steel"):
            if k.lod == 2:
                bar(k, x, y, zt - CHORD_H, CHORD_W, CHORD_H, mats=["steel", "steel", "plates", "steel"])
                bar(k, x, y, zl, 0.9, 0.6)
                veil(k, np.column_stack([x, 0 * x + y, zl + 0.3]), np.column_stack([x, 0 * x + y, zt - 0.3]), 8.0, "web")
                continue
            bar(k, x, y, zt - 0.09, CHORD_W, 0.09, mats=["steel", "steel", "plates", "steel"])
            bar(k, x, y, zt - CHORD_H, 0.84, CHORD_H - 0.09, mats=["shade", "riveted", "steel", "riveted"], caps=True)
            bar(k, x, y, zl, 0.95, 0.09); bar(k, x, y, zl + 0.09, 0.8, 0.5, mats=["steel", "riveted", "steel", "riveted"])
            o = np.array([0, y, 0])
            laced(k, A + o, B + o, 0.78, 0.5, 0.11, 0.62, "laces")
            if k.lod == 0:                                          # gusset plates at the panel points
                for q in np.concatenate([left[1:-1], main[1:-1], right[1:-1]]):
                    t = float(top_z(q)) - CHORD_H
                    if t - float(road.z(q)) < 1.6:
                        continue
                    bars(k, [[q - 0.52, y, t - 0.24]], [[q + 0.52, y, t - 0.24]], 0.82, 0.62, sides=(0, 1, 3))


def light_lines(k):
    """Rows of cold white lamps along both faces of the top girders; from afar they are a line of light (photos 12, 13)."""
    thick, high = 0.06, (0.20, 0.34, 0.50)[k.lod]                   # thinner than a pixel it would break into dots at the end of the reach of its level (models.js: 220, 900 m)
    x = halved(np.unique(np.concatenate(nodes()))) if k.lod == 2 else np.unique(np.concatenate(nodes()))
    with k.nocollide():
        for s in (-1, 1):
            for face in (-1, 1):
                bar(k, x, s * TRUSS_Y + face * (CHORD_W + thick) / 2, top_z(x) - 0.12 - high, thick, high, mats=["bulb"] * 4)


def deck(k, laid):
    left, main, right = nodes()
    x = road.x[(road.x >= ENDS[0]) & (road.x <= ENDS[1])]
    x = x if k.lod == 0 else halved(x)
    z = road.z(x)
    P = np.concatenate([left, main[1:], right[1:]])
    if k.lod == 2:
        with k.use("under"):
            bar(k, x, 0, z - 0.85, 2 * EDGE_Y, 0.85 - BELOW, mats=["under", "steel", "under", "steel"])
        return
    with k.use("under"):
        bar(k, x, 0, z - 0.4, 2 * TRUSS_Y + 0.8, 0.4 - BELOW, mats=["under", "under", "asphalt", "under"], caps=False)
        for s in (-1, 1):
            bar(k, x, s * 8.55, z - 0.1, 2.9, 0.16, mats=["under", "under", "asphalt", "under"], caps=False)
    fine = np.sort(np.concatenate([P, (P[:-1] + P[1:]) / 2]))
    crossbeams(k, P, road.z(P) - 0.38, TRUSS_Y, 0.4, 1.0, "under")
    if k.lod == 0:
        crossbeams(k, (P[:-1] + P[1:]) / 2, road.z((P[:-1] + P[1:]) / 2) - 0.38, TRUSS_Y, 0.24, 0.6, "under")
        with k.use("under"):
            for y in (-4.6, -2.3, 0, 2.3, 4.6):
                bar(k, x, y, z - 0.85, 0.22, 0.5, caps=False)
            low = np.column_stack([P, 0 * P, low_z(P) + 0.3])        # wind bracing between the lower girders
            bars(k, low[:-1] + [0, -TRUSS_Y, 0], low[1:] + [0, TRUSS_Y, 0], 0.24, 0.2, sides=(0, 1, 3)); bars(k, low[:-1] + [0, TRUSS_Y, 0], low[1:] + [0, -TRUSS_Y, 0], 0.24, 0.2, sides=(0, 1, 3))
            bars(k, low + [0, -TRUSS_Y, 0], low + [0, TRUSS_Y, 0], 0.3, 0.3)
    with k.use("steel"):
        for s in (-1, 1):                                           # edge beam of the footway with its flange: a ledge
            c = [(9.62, -0.5), (9.86, -0.5), (9.86, -0.1), (10.02, -0.06), (10.02, 0.16), (9.62, 0.16)]
            rows = np.stack([np.column_stack([x, 0 * x + s * p, z + q]) for p, q in c], 1)
            loft(k, rows if s > 0 else rows[:, ::-1], ["steel", "riveted", "steel", "steel", "steel", "steel"] if s > 0 else None, caps=True)
        q = fine[1:-1]
        zq = road.z(q)
        for s in (-1, 1):                                           # brackets under the footway
            foot = np.column_stack([q, 0 * q + s * (TRUSS_Y + 0.4), zq - 1.05])
            tip = np.column_stack([q, 0 * q + s * 9.7, zq - 0.32])
            bars(k, foot, tip, 0.22, 0.3); bars(k, foot + [0, 0, 0.72], tip + [0, 0, 0.14], 0.2, 0.2, sides=(0, 1, 3))
            if k.lod == 0:
                for a, b in zip(q[1::2], zq[1::2]):                  # cast scroll that hangs over the edge
                    with k.nocollide():
                        k.lathe([(0.0, -0.62), (0.07, -0.4), (0.13, 0.0), (0.0, 0.56)], 4, a, s * 10.0, b, crease=70)
    fill = shapely.box(ENDS[0], -9.95, ENDS[1], 9.95).difference(laid)
    with k.use("asphalt"):
        drape(k, fill, road, FOOTWAY - 0.004)


def railing(k):
    """Wrought railing of the footways: rings with rosettes and upright bars in turn, a broad rail on top."""
    H, step = 1.12, 2.4
    n = round((ENDS[1] - ENDS[0]) / step)
    P = np.linspace(ENDS[0], ENDS[1], n + 1)
    x = road.x[(road.x >= ENDS[0]) & (road.x <= ENDS[1])]
    x = x if k.lod == 0 else halved(x)
    for s in (-1, 1):
        y = s * RAIL_Y
        with k.use("steel"):
            bar(k, x, y, road.z(x) + 0.16 + H - 0.07, 0.12, 0.07)
            if k.lod:
                m = 2 if k.lod == 1 else 6
                q = P[::m]
                L = np.column_stack([q, 0 * q + y, road.z(q) + 0.16])
                veil(k, L, L + [0, 0, H - 0.06], 1.0, "laces")
                continue
            L = np.column_stack([P, 0 * P + y, road.z(P) + 0.16])
            bar(k, x, y, road.z(x) + 0.2, 0.05, 0.05, caps=False); bar(k, x, y, road.z(x) + 0.16 + 0.86, 0.045, 0.045, caps=False)
            bars(k, L, L + [0, 0, H - 0.05], 0.09)
            half = L[:-1] * 0.75 + L[1:] * 0.25                      # first half of each panel: ring with a cross; second half: five bars
            C = half + [0, 0, 0.47]
            rings(k, C, 0.31, 0.38, 6, thick=0.01); rings(k, C, 0.0, 0.1, 5, thick=0.02)
            a, b = np.array([0.42, 0, -0.4]), np.array([0.42, 0, 0.4])
            sheets(k, C - b, C + a, C + b, C - a, 0.84, "cross")
            grille(k, L[:-1] * 0.55 + L[1:] * 0.45, L[:-1] * 0.05 + L[1:] * 0.95, "laces", 0.24, H - 0.05)


# ---- the gates --------------------------------------------------------------------------------------------------------------------------------------

def shield(k, r=0.62):
    """Oval arms with red and white stripes, in the plane y = 0, looking towards -y, middle at z = 0."""
    n = 7
    for i in range(n):
        a, b = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
        w = lambda v: math.sqrt(max(0.0, 1 - v * v)) * r
        m = (a + b) / 2
        with k.use("red" if i % 2 == 0 else "white"):
            k.face([(-w(a), -0.1, 1.3 * r * a), (w(a), -0.1, 1.3 * r * a), (w(m), -0.12, 1.3 * r * m), (w(b), -0.1, 1.3 * r * b), (-w(b), -0.1, 1.3 * r * b), (-w(m), -0.12, 1.3 * r * m)])
    t = np.linspace(0, 2 * math.pi, 13 if k.lod == 0 else 9)[:-1]
    with k.use("steel"):
        k.tube([(r * 1.06 * math.cos(a), -0.06, 1.38 * r * math.sin(a)) for a in [*t, t[0]]], 0.09, 4)


def mast(k, inner):
    """One mast: z = 0 at the footway, inner = direction (+1 or -1 in y) towards the road."""
    half = (0.58, 0.53)
    sq = lambda a, b=None: [(-a, -(b or a)), (a, -(b or a)), (a, b or a), (-a, b or a)]
    if k.lod == 2:
        with k.use("steel"):
            k.box(1.15, 1.05, 26.5, z=-4.0); k.box(1.35, 1.35, 1.5, z=CAPITAL[0]); k.pyramid(sq(0.62), 4.6, CAPITAL[1])
        with k.use("gold"):
            k.sphere(0.36, z=28.85, n=6)
        with k.use("bird"):
            k.face([(0, -1.3, 29.9), (0.05, 0, 29.3), (0, 1.3, 29.9), (0, 0, 29.8)]); k.face([(0, 0, 29.8), (0, 1.3, 29.9), (-0.05, 0, 29.3), (0, -1.3, 29.9)])
        return
    with k.use("steel"):
        k.box(1.1, 1.0, 4.0, z=-4.0)
        k.prism(sq(0.95, 0.88), 0, 1.35); k.sweep([(0, 0), (0.1, 0.04), (0.1, 0.18), (0, 0.24)], sq(0.95, 0.88), True, 0)
        k.sweep([(0, 0), (0.12, 0.08), (0.12, 0.2), (-0.36, 0.5)], sq(0.95, 0.88), True, 1.3)
        k.prism(sq(*half), 1.5, BEAM_Z + 0.1)
        if k.lod == 0:
            for z in (5.5, 10.0, 14.2):
                k.sweep([(0, 0), (0.05, 0.02), (0.05, 0.16), (0, 0.18)], sq(*half), True, z)
            k.sweep([(0, 0), (0.09, 0.05), (0.09, 0.3), (0.02, 0.4), (0, 0.5)], sq(*half), True, 1.8)
        # quatrefoil holes
        if k.lod == 0:
            rows = np.concatenate([np.arange(2.8, 5.3, 0.86), np.arange(6.1, 9.7, 0.86), np.arange(10.7, 14.0, 0.86), np.arange(14.9, 16.6, 0.86)])
            with k.use("shade"), k.nocollide():
                for yaw, w, cols in ((0, half[1], (-0.27, 0.27)), (180, half[1], (-0.27, 0.27)), (90, half[0], (0,)), (-90, half[0], (0,))):
                    with k.at(yaw=yaw):
                        for z in rows:
                            for c in cols:
                                for a, b in ((0.17, 0.06), (0.06, 0.17)):
                                    d = -w - 0.012
                                    k.face([(c - a, d, z - b), (c + a, d, z - b), (c + a, d, z + b), (c - a, d, z + b)])
        # shaft above the girders
        s1 = [np.array([[0, 0, BEAM_Z]]), np.array([[0, 0, CAPITAL[0]]])]
        laced(k, s1[0], s1[1], 1.0, 1.08, 0.15, 0.95, "laces")
        with k.at(z=CAPITAL[0]):
            h = CAPITAL[1] - CAPITAL[0]
            k.prism(sq(0.6), 0, h)
            k.sweep([(0, 0), (0.16, 0.05), (0.16, 0.18), (0, 0.3)], sq(0.6), True, 0)
            k.sweep([(0, 0), (0.12, 0.1), (0.3, 0.16), (0.3, 0.28), (0, 0.42)], sq(0.6), True, h - 0.25)
            if k.lod == 0:
                for yaw in (0, 90, 180, 270):
                    with k.at(yaw=yaw):
                        with k.at(0, -0.6, 0.72, pitch=90):
                            k.lathe([(0.34, 0), (0.34, 0.08), (0.24, 0.09), (0.2, 0.03), (0, 0.03)], 10)
                    with k.at(yaw=yaw + 45):                          # horned scrolls at the corners
                        a = np.linspace(-1.9, 2.4, 8)
                        k.tube([(0, -0.98 - 0.25 * math.cos(t), 0.85 + 0.42 * math.sin(t)) for t in a], 0.075, 4)
                    with k.at(yaw=yaw + 45, z=-2.6):
                        a = np.linspace(-1.9, 1.9, 6)
                        k.tube([(0, -0.84 - 0.14 * math.cos(t), 0.4 + 0.3 * math.sin(t)) for t in a], 0.06, 4)
        # roof: small skirt, lattice spire, neck, ball
        k.frustum(sq(0.85), 0.55, 0.66, CAPITAL[1] + 0.15, top=False)
        laced(k, [[0, 0, CAPITAL[1] + 0.6]], [[0, 0, 28.0]], 1.1, 1.1, 0.12, 0.7, "laces", taper=0.32)
        k.lathe([(0.3, 27.95), (0.3, 28.1), (0.17, 28.2), (0.16, 28.5), (0.24, 28.56)], 8, crease=50)
    with k.use("gold"):
        k.sphere(0.34, z=28.85, n=10 if k.lod == 0 else 6)
    # arms on the river side at the height of the girder
    with k.at(0, -inner * (half[1] + 0.05), BEAM_Z - 0.55, yaw=0 if inner > 0 else 180):
        shield(k)
    # two lanterns on arms at the foot
    for sx in (-1, 1):
        with k.use("steel"):
            k.tube([(sx * 0.55, -inner * 0.3, 4.3), (sx * 0.95, -inner * 0.3, 4.15), (sx * 1.25, -inner * 0.3, 4.55)], 0.05, 4)
        lantern4(k, sx * 1.25, -inner * 0.3, 4.55, 0.95, "steel", "glass")


def portal(k):
    """Cross beam of a gate with its arch, lattice, cresting and the arms with the crown. Frame: x across the bridge, looks towards -y; z = 0 at the footway."""
    W, D = TRUSS_Y - 0.5, 1.0
    a, b, zc = W - 0.12, CROWN_Z - 8.0, 8.0
    arc = lambda t, g=0.0: ((a + g) * math.cos(t), zc + (b + g) * math.sin(t))
    n = (20, 12, 6)[k.lod]
    T = np.linspace(0, math.pi, n + 1)
    with k.use("steel"):
        k.box(2 * W, D + 0.25, 0.14, z=BEAM_Z - 0.14, bottom=True); k.box(2 * W, D, 0.34, z=BEAM_Z - 0.46, bottom=True)
        band = [arc(t) for t in T] + [arc(t, 0.34) for t in T[::-1]]
        band = Polygon(band).intersection(shapely.box(-W, 0, W, BEAM_Z - 0.4))
        with k.at(0, -D / 2):
            k.plate(band, D)
        if k.lod == 2:
            return
        # lattice between arch and beam
        X = np.linspace(-W, W, 11)
        arch = lambda x: zc + (b + 0.34) * np.sqrt(np.clip(1 - (np.asarray(x) / (a + 0.34)) ** 2, 0, 1))
        for y in (-D / 2 + 0.08, D / 2 - 0.08):
            lo, hi = np.column_stack([X, 0 * X + y, arch(X)]), np.column_stack([X, 0 * X + y, 0 * X + BEAM_Z - 0.46])
            bars(k, lo[1:-1], hi[1:-1], 0.2, 0.12, up=(0, 1, 0))
            bars(k, lo[:-1], hi[1:], 0.12, 0.16); bars(k, hi[:-1], lo[1:], 0.12, 0.16)
            if k.lod == 0:
                C = (lo[:-1] + lo[1:] + hi[:-1] + hi[1:]) / 4
                rings(k, C[1:-1], 0.0, 0.26, 8, thick=0.3); rings(k, C[1:-1], 0.26, 0.31, 8, "shade", 0.2)
        # hanging crest
        m = 24 if k.lod == 0 else 8
        X = np.linspace(-W, W, m + 1)
        crest = BEAM_Z + 0.95 + 1.15 * (X / W) ** 2
        k.tube(np.column_stack([X, 0 * X, crest]), 0.045, 4, caps=False)
        if k.lod == 0:
            k.tube(np.column_stack([X, 0 * X, crest - 0.22]), 0.03, 3, caps=False)
            bars(k, np.column_stack([X, 0 * X, 0 * X + BEAM_Z]), np.column_stack([X, 0 * X, crest + 0.12]), 0.05)
            C = np.column_stack([(X[:-1] + X[1:]) / 2, 0 * X[1:], (crest[:-1] + crest[1:]) / 4 + BEAM_Z / 2])
            rings(k, C, 0.12, 0.17, 7)
            for x, z in zip(X[2:-1:3], crest[2:-1:3]):
                k.lathe([(0.06, z), (0.12, z + 0.2), (0.05, z + 0.34), (0.08, z + 0.42), (0, z + 0.55)], 5, x, 0, 0, crease=70)
        else:
            veil(k, np.column_stack([X, 0 * X, 0 * X + BEAM_Z]), np.column_stack([X, 0 * X, crest]), 0.6, "laces", cross=False)
    # arms with the crown
    with k.at(0, 0, BEAM_Z + 0.75):
        with k.use("steel"):
            k.cylinder(0.3, 0.1, z=-0.75, n=6)
            c = [(0, 0, 0.0, 0.98, 0.2, 1.02), (0, 0, 1.05, 0.42, 0.24, 0.35)]
            for s in (-1, 1):
                c += [("cap", s * 0.8, 0, 0.75, s * 1.15, 0, 0.35, 0.16, 0.1), ("cap", s * 1.0, 0, -0.1, s * 1.25, 0, -0.65, 0.14, 0.08), ("cap", s * 0.35, 0, -0.95, s * 0.6, 0, -1.2, 0.14, 0.08), (s * 0.5, -0.05, 1.0, 0.24, 0.2, 0.3)]
            k.blobs(c, 0.07, tris=900 if k.lod == 0 else 160)
        for yaw in (0, 180):
            with k.at(yaw=yaw):
                r = 0.74
                for x0, x1, z0, z1, m in ((-1, 0, 0.12, 1, "blue"), (0, 1, 0.12, 1, "red"), (-1, 0, -1, 0.12, "white"), (0, 1, -1, 0.12, "gold")):
                    q = Polygon([(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]).intersection(shapely.box(r * x0, r * z0, r * x1, r * z1))
                    with k.use(m):
                        k.face([(x, -0.235, z) for x, z in np.asarray(shapely.geometry.polygon.orient(q).exterior.coords)[:-1]])
                if k.lod == 0:
                    for i in range(5):
                        z0, z1 = 0.36 - 0.17 * i, 0.36 - 0.17 * (i + 1)
                        w = 0.34 if i < 3 else 0.34 - 0.13 * (i - 2)
                        with k.use("red" if i % 2 == 0 else "white"):
                            k.box(2 * w, 0.03, z0 - z1, 0, -0.26, z1, bottom=True)
        with k.use("gold"):
            k.lathe([(0.52, 1.28), (0.56, 1.34), (0.56, 1.62), (0.6, 1.66), (0.6, 1.95), (0.42, 2.12), (0.2, 2.24), (0, 2.27)], 10 if k.lod == 0 else 6, crease=40)
            if k.lod == 0:
                k.box(0.05, 0.05, 0.34, 0.03, 0, 2.24); k.box(0.24, 0.05, 0.05, 0.03, 0, 2.42)


# ---- lamps, piers, ends ------------------------------------------------------------------------------------------------------------------------------

def candelabrum(k, x, y, z, toward):
    """Tall lamp with four lanterns on scrolled arms and a crook on top, 10 m high (photo 07)."""
    with k.at(x, y, z):
        if k.lod < 2:
            with k.use("steel"):
                k.lathe([(0.5, 0), (0.5, 0.3), (0.34, 0.42), (0.3, 1.0), (0.38, 1.25), (0.38, 1.7), (0.21, 2.0), (0.17, 4.2), (0.24, 4.3), (0.24, 4.5), (0.14, 4.7), (0.12, 5.6), (0.2, 5.7), (0.08, 5.9)] if k.lod == 0 else [(0.55, 0), (0.4, 1.2), (0.2, 2.2), (0.16, 5.9)], 8 if k.lod == 0 else 5, crease=55)
                for q in k.ring(4, 0, 45):
                    k.tube([(0.2, 0, 2.6), (0.7, 0, 2.5), (1.05, 0, 3.0), (1.0, 0, 3.4)] if k.lod == 0 else [(0.2, 0, 2.6), (1.0, 0, 3.4)], 0.055, 4)
                    k.beam((0.2, 0, 3.5), (1.2, 0, 3.5), 0.07)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            lantern4(k, 1.15 * math.cos(a), 1.15 * math.sin(a), 3.5, 1.15, "steel", "glass")
    crook(k, x, y, z + 3.4, 6.5, toward, "steel", "glass")


def pier(k, x0):
    z = lambda alt: alt - WATER
    n = (7, 4, 3)[k.lod]
    P = nose(2.75, 10.2, 13.2, "round", n)
    R = lambda d: scaled(P, d, d)
    with k.at(x0, 0):
        with k.use("stone"):
            battered(k, [(R(0.55), z(92.5)), (R(0.0), z(102.4))], top=False)
            battered(k, [(R(-0.5), z(103.1)), (R(-0.62), z(104.9))], top=False)
        with k.use("trim"):
            battered(k, [(R(0.0), z(102.4)), (R(0.12), z(102.5)), (R(0.14), z(102.75)), (R(0.32), z(102.85)), (R(0.32), z(103.0)), (R(-0.5), z(103.12))] if k.lod < 2 else [(R(0), z(102.4)), (R(0.3), z(102.9)), (R(-0.5), z(103.1))], top=False)
            battered(k, [(R(-0.62), z(104.9)), (R(-0.4), z(105.0)), (R(-0.4), z(105.2)), (R(-0.8), z(105.35))])
            if k.lod < 2:
                for s in k.mirrored("y"):                            # stone roll at each nose
                    with k.at(0, 0, z(105.3), yaw=90):
                        a = np.linspace(-0.6, 4.4, 9)
                        o = [(11.35 + 0.95 * math.cos(t), 0.95 + 0.95 * math.sin(t)) for t in a[:-1]]
                        q = Polygon([(12.2, 0), *o, (9.0, 0.35), (8.6, 0)]).buffer(0)
                        with k.at(0, -1.15):
                            k.plate(q, 2.3)
        with k.use("steel"):                                         # bearings under the girders
            for s in (-1, 1):
                with k.at(0, s * TRUSS_Y, z(105.3)):
                    k.frustum([(-1.3, -0.75), (1.3, -0.75), (1.3, 0.75), (-1.3, 0.75)], 2.75, 0.55)


def toll_house(k, x, y, w, d):
    """Stone pavilion with a metal dome at the Pest end (photo 05): stands on the quay wall, door and windows with small gables."""
    base = float(road.z(x)) + FOOTWAY + 0.03
    foot = site.altitude() + float(site.ground(x, y)) - WATER - 1.5
    with k.at(x, y):
        with k.use("quay"):
            k.box(w + 0.7, d + 0.7, base - foot, z=foot)
        with k.at(z=base):
            sq = lambda g: [(-w / 2 - g, -d / 2 - g), (w / 2 + g, -d / 2 - g), (w / 2 + g, d / 2 + g), (-w / 2 - g, d / 2 + g)]
            H = 4.9
            if k.lod == 2:
                with k.use("trim"):
                    k.box(w, d, H)
            for yaw, L, D in ((0, w, d), (90, d, w), (180, w, d), (270, d, w)):
                if k.lod == 2:
                    break
                with k.at(yaw=yaw), k.at(-L / 2, -D / 2):
                    door = yaw == 0 and y > 0 or yaw == 180 and y < 0
                    o = rect(L / 2 - 0.55, 0.12 if door else 1.25, L / 2 + 0.55, 2.9)
                    with k.use("trim"):
                        k.wall(L, H, [o], depth=0.28, glass="window")
                        k.surround(o, 0.18, 0.08)
                        with k.at(L / 2, -0.02, 3.15):
                            k.pediment(1.7, 0.5, 0.2, tympanum=True, out=0.12, t=0.14)
                        for q in (0.22, L - 0.22):
                            k.box(0.44, 0.14, H, q, -0.05)
            with k.use("trim"):
                k.sweep([(0, 0), (0.1, 0.02), (0.1, 0.6), (0, 0.7)], sq(0), True, 0)
                k.cornice(sq(0), 0.42, 0.6, H - 0.35, True)
                k.prism(sq(-0.15), H + 0.2, H + 1.0); k.sweep([(0, 0), (0.12, 0.05), (0.12, 0.18), (-0.1, 0.2)], sq(-0.15), True, H + 0.9)
                if k.lod < 2:
                    for a in (-1, 1):
                        for b in (-1, 1):
                            k.lathe([(0.2, 0), (0.12, 0.3), (0.24, 0.55), (0.1, 0.8), (0, 0.95)], 6, a * (w / 2 - 0.3), b * (d / 2 - 0.3), H + 1.08, crease=60)
            with k.use("zinc"):
                rows = [(1.0, 0.0), (0.985, 0.7), (0.9, 1.35), (0.72, 1.95), (0.45, 2.35), (0.16, 2.5)]
                battered(k, [(np.asarray(sq(-0.55)) * f, H + 1.05 + h) for f, h in rows])
                k.lathe([(0.3, 0), (0.3, 0.35), (0.1, 0.5), (0.05, 1.1), (0, 1.5)], 6, z=H + 3.5, crease=60)
    k.lamp(x, y - math.copysign(d / 2 + 0.6, y), base + 3.2, 5)


def ends(k, laid):
    """Abutments between the end of the girders and the squares, and the edge of the quay streets at their foot."""
    for a, b, alt in FLOORS:
        with k.use("asphalt"):
            k.flat(shapely.box(a, -10.6, b, 10.6), alt - WATER)
    for side, x0 in ((-1, ENDS[0]), (1, ENDS[1])):
        far = CITY[side > 0]
        body = shapely.geometry.polygon.orient(shapely.box(min(x0, far), -10.6, max(x0, far), 10.6))
        with k.use("asphalt"):
            drape(k, body.difference(laid), road, -0.10)
        c = np.asarray(body.exterior.coords)
        for a, b in zip(c[:-1], c[1:]):
            if abs(a[0] - far) < 0.1 and abs(b[0] - far) < 0.1:
                continue
            m = max(1, round(math.dist(a, b) / 7))
            path = [tuple(a + (b - a) * t) for t in np.linspace(0, 1, m + 1)]
            top = road.z(np.array([p[0] for p in path])) + FOOTWAY
            with k.use("quay"):
                wall_to_ground(k, path, top, site)
            if abs(a[1] - b[1]) < 0.1:                                # parapets along the ramp
                y = a[1] - math.copysign(0.25, a[1])
                xs = np.array(sorted(p[0] for p in path))
                with k.use("trim"):
                    bar(k, xs, y, road.z(xs) + 0.05, 0.42, 0.95); bar(k, xs, y, road.z(xs) + 0.98, 0.58, 0.18)


def build(k):
    materials(k)
    laid = strips(site, 190)
    girders(k)
    light_lines(k)
    deck(k, laid)
    railing(k)
    for x0 in PIERS:
        pier(k, x0)
        z0 = float(road.z(x0)) + FOOTWAY
        for s in (-1, 1):
            with k.at(x0, s * TRUSS_Y, z0):
                mast(k, -s)
        out = math.copysign(1, x0)
        if k.lod < 2:
            with k.use("bird"):
                for s in (-1, 1):
                    k.eagle(2.7, x0, s * TRUSS_Y, z0 + 29.1, yaw=90 * out, tris=700 if k.lod == 0 else 140)
        with k.at(x0, 0, z0, yaw=90):
            portal(k)
        for s in (-1, 1):                                            # light on masts, gate and piers, little on the girders: there the lines of light are what is seen (photos 12, 13)
            k.flood(x0 + 2.5, s * 5.0, z0 + 0.7, 45); k.flood(x0 - 2.5, s * 5.0, z0 + 0.7, 45)
            k.flood(x0, s * 9.4, z0 + 17.5, 45); k.flood(x0, s * 14.0, 5.0, 55, aim=(0, -s))
            for x in (*(x0 - out * np.array([15.0, 32.0, 50.0, 70.0])), *(x0 + out * np.array([15.0, 32.0, 50.0]))):
                z = float(road.z(x))
                k.flood(x, s * 13.0, z + 1.5, 34); k.flood(x, s * 4.6, z + 0.6, 10)
        k.flood(x0, 0, z0 + 8, 40)
    # lamps on the girders
    for x, kind in ((MID, 4), (MID - 39.5, 1), (MID + 39.5, 1), (PIERS[0] - 47.6, 1), (PIERS[1] + 47.6, 1), (ENDS[0] + 1.2, 4), (ENDS[1] - 1.2, 4)):
        for s in (-1, 1):
            z = float(top_z(x)) - 0.02
            if kind == 4:
                candelabrum(k, x, s * TRUSS_Y, z, (0, -s))
            else:
                crook(k, x, s * TRUSS_Y, z, 6.5, (0, -s), "steel", "glass")
    for x0 in PIERS:                                                 # lamps on arms at the uprights
        for d in (-31.7, -15.9, 16.0, 32.0):
            for s in (-1, 1):
                z = float(road.z(x0 + d)) + 5.2
                crook(k, x0 + d, s * (TRUSS_Y - 0.55), z, 2.6, (0, -s), "steel", "glass")
    ends(k, laid)
    toll_house(k, 168.4, 14.95, 5.3, 5.0)
    toll_house(k, 169.2, -14.85, 5.3, 5.0)
    calm(k)


if __name__ == "__main__":
    coarse_light()
    export("liberty_bridge", build, e=E, n=N, front=FRONT, ground=WATER, rays=(48, 32, 24), replaces=["w197315955", "w197315956", "w418480134", "r11327021"], pads=PADS, cut=CUT, deck=LINES,
           info={"name": "Liberty Bridge", "local": "Szabadság híd", "year": 1896, "by": "János Feketeházy, Virgil Nagy"})
