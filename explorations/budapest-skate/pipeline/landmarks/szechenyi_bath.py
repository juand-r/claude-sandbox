"""Szechenyi Bath in the City Park (Gyozo Czigler, 1909-1913; yard with the pools 1927).

Run from pipeline/: python landmarks/szechenyi_bath.py [preview]

Plan: outline, yard, side courts and the three pools of OpenStreetMap. z = 0 is 107.3 m above the sea, the pavement before the south-east front; that front looks towards -y.
Heights (metres), from photographs 03 and 04 with the plan as the scale, compared with docs/landmarks.md: tip of the middle spire 36.4 (docs 36.4, own 35.5), foot of its dome 21.1,
foot of the lantern 27.2 (docs 26.2), pediment 14.8 (docs 15.1), main cornice 11.3 (docs 11.2); side domes: foot 14.7, top 18.5, spire 26.4; wings 9.3 (laser 9.4).
Guessed: walls of the two side courts, the roofs between the front and the hall in the yard, the round lookout on the back block (only photograph 10 shows it).
The steam over the pools has to come from the game: the model has only the water.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from shared_g10 import *                                            # noqa: E402,F401,F403
import shared_hidden                                                # noqa: E402
from shared_lights import lit_windows  # noqa: E402
from kit.kit import preview                                         # noqa: E402

LOW = -2.0                                                          # foot of all walls, below the ground
TOP = 9.3                                                           # flat roofs of the wings
YARD_Z = 0.6

# outer line, counter-clockwise from the left end of the back: (corner, style of the wall that begins there)
OUTER = [((-76.9, 41.3), "side"), ((-79.7, 32.0), "plain"), ((-81.2, 30.5), "side"), ((-81.2, 21.6), "plain"), ((-80.1, 21.6), "side"), ((-80.1, 16.4), "side"), ((-88.3, 16.5), "side"),
         ((-88.6, -0.6), "bow"), ((-90.7, -4.2), "bow"), ((-91.3, -9.4), "bow"), ((-90.3, -13.6), "bow"), ((-88.5, -16.8), "side"), ((-88.6, -32.8), "side"), ((-80.4, -33.0), "side"),
         ((-80.6, -38.3), "plain"), ((-82.2, -38.3), "side"), ((-82.2, -47.4), "plain"), ((-80.6, -47.5), "side"), ((-80.7, -52.8), "bow"), ((-81.9, -57.2), "bow"), ((-79.4, -61.3), "bow"),
         ((-75.6, -62.6), "bow"), ((-72.2, -61.5), "side"), ((-57.9, -61.6), "side"), ((-49.0, -61.6), "front"), ((-11.0, -60.3), "front"), ((9.2, -60.3), "front"), ((47.0, -61.6), "side"),
         ((55.3, -62.5), "side"), ((70.6, -62.4), "bow"), ((73.6, -63.5), "bow"), ((77.0, -62.7), "bow"), ((79.8, -57.4), "bow"), ((78.5, -53.5), "side"), ((78.6, -49.0), "plain"),
         ((80.4, -49.0), "side"), ((80.4, -40.2), "plain"), ((79.0, -40.1), "side"), ((79.1, -34.4), "side"), ((88.0, -34.5), "side"), ((88.0, -17.7), "bow"), ((90.1, -14.3), "bow"),
         ((90.8, -9.2), "bow"), ((89.6, -4.0), "bow"), ((87.9, -1.4), "side"), ((88.4, 14.3), "side"), ((80.0, 14.6), "side"), ((80.2, 20.0), "plain"), ((81.6, 20.0), "side"), ((81.6, 29.1), "plain"),
         ((80.3, 29.1), "side"), ((79.4, 35.4), "side"), ((76.5, 42.0), "side"), ((69.8, 49.6), "side"), ((62.0, 55.0), "side"), ((54.1, 58.1), "side"), ((43.2, 60.8), "side"), ((32.4, 62.2), "side"),
         ((22.3, 62.6), "back"), ((22.3, 66.4), "back"), ((-20.0, 67.2), "back"), ((-20.0, 63.0), "side"), ((-34.7, 62.6), "side"), ((-47.6, 60.6), "side"), ((-60.4, 56.0), "side"), ((-69.4, 50.6), "side")]
# yard, clockwise: the walls look into it
YARD = [((-61.8, 41.4), "arcade"), ((-54.2, 46.8), "arcade"), ((-44.5, 50.4), "arcade"), ((-32.3, 52.7), "arcade"), ((-21.9, 53.0), "plain"), ((-22.0, 39.9), "loggia"), ((26.1, 39.4), "plain"),
        ((27.3, 52.2), "arcade"), ((38.6, 51.8), "arcade"), ((54.6, 47.5), "arcade"), ((63.7, 42.2), "arcade"), ((68.5, 37.6), "arcade"), ((71.0, 32.5), "arcade"), ((70.3, 25.1), "plain"),
        ((70.5, 20.7), "plain"), ((72.0, 19.3), "yard"), ((72.2, 0.2), "yard"), ((54.4, -2.8), "yard"), ((54.4, -4.6), "plain"), ((15.9, -4.5), "hall"), ((15.5, 0.3), "hall"), ((13.5, 6.1), "hall"),
        ((8.3, 10.1), "hall"), ((2.2, 11.6), "hall"), ((-3.5, 10.2), "hall"), ((-8.7, 6.6), "hall"), ((-10.6, -4.2), "yard"), ((-29.4, -3.8), "plain"), ((-29.3, -0.5), "yard"), ((-68.1, 0.3), "yard"),
        ((-67.7, 20.3), "arcade"), ((-65.6, 32.0), "arcade")]
COURTS = [[(-70.4, -16.6), (-68.4, -17.5), (-66.5, -22.6), (-59.5, -24.6), (-53.7, -22.2), (-52.3, -13.4), (-48.9, -13.6), (-49.4, -51.8), (-66.1, -51.4), (-70.7, -46.6)],
          [(48.6, -19.0), (51.4, -19.0), (54.0, -23.8), (60.0, -25.2), (66.0, -23.0), (67.0, -14.6), (69.5, -14.9), (69.2, -45.5), (64.5, -52.2), (48.5, -52.6)]]
WELLS = [[(-30.0, -18.0), (-10.5, -18.0), (-10.5, -47.0), (-30.0, -47.0)], [(8.5, -18.0), (28.0, -18.0), (28.0, -47.0), (8.5, -47.0)]]                # lower roofs between the front and the hall
POOLS = [[(-44.4, 36.6), (-46.9, 32.7), (-48.4, 27.8), (-48.6, 23.1), (-47.4, 18.0), (-45.1, 13.9), (-41.1, 10.6), (-36.7, 8.7), (-31.9, 7.8), (-28.9, 8.4), (-29.5, 21.8), (-31.7, 22.7), (-32.9, 25.2),
          (-31.8, 27.7), (-29.6, 28.6), (-28.3, 41.9), (-31.5, 42.2), (-35.7, 42.0), (-40.5, 39.9)],
         [(-23.1, 31.7), (-23.2, 29.7), (-24.3, 24.9), (-23.3, 18.1), (-21.6, 16.2), (-9.7, 16.1), (-5.9, 14.5), (9.4, 14.3), (12.7, 15.9), (23.8, 15.9), (25.8, 18.0), (27.1, 24.6), (25.9, 29.2), (26.0, 31.4),
          (24.0, 33.4), (12.1, 33.3), (8.7, 33.9), (-5.5, 34.2), (-21.2, 34.0)],
         [(31.3, 41.3), (32.2, 27.8), (34.6, 26.6), (35.4, 24.3), (34.2, 21.8), (32.1, 20.9), (30.7, 7.6), (34.1, 7.2), (39.1, 7.8), (43.4, 9.6), (47.1, 12.9), (49.8, 17.3), (51.4, 22.2), (51.2, 26.5),
          (49.8, 31.1), (47.3, 35.1), (43.6, 38.3), (39.6, 40.3), (34.7, 41.5)]]


def materials(k):
    m = k.material
    m("yellow", "#cfa95c", rough=0.92, vary=0.08)
    m("yellowband", "#c9a358", rough=0.92, pattern="rustic", size=(3.0, 0.55), color2="#a07c3c", vary=0.07, line=0.03)
    m("cream", "#cdc2a5", rough=0.9, vary=0.1)
    m("creamband", "#c6bb9e", rough=0.9, pattern="rustic", size=(2.6, 0.5), color2="#8f8468", vary=0.09, line=0.03)
    m("cap", "#d6cdb6", rough=0.88, vary=0.09)
    m("base", "#aca594", rough=0.92, pattern="rustic", size=(1.6, 0.6), color2="#7f786a", vary=0.12, line=0.025)
    m("dome", "#575350", rough=0.55, metal=0.25, pattern="seams", size=(0.62, 1.4), color2="#3f3c3a", vary=0.14)
    m("domeplain", "#4e4a47", rough=0.5, metal=0.3, vary=0.14)
    m("zinc", "#8e979b", rough=0.6, metal=0.15, pattern="seams", size=(0.6, 6.0), color2="#747d82", vary=0.08)
    m("darkroof", "#5f6163", rough=0.7, pattern="seams", size=(0.6, 6.0), color2="#494b4d", vary=0.1)
    m("redroof", "#a4583c", rough=0.85, pattern="tiles", size=(0.22, 0.3), color2="#74382a", vary=0.16)
    m("glassroof", "#5d7480", rough=0.2, metal=0.1, pattern="panes", size=(0.8, 1.6), color2="#9aa3a6", line=0.05)
    m("window", "#35434d", rough=0.1, kind="window", pattern="panes", size=(0.5, 0.62), color2="#cfd4d2", line=0.05, lit=0.4)
    m("bigwindow", "#2f3a42", rough=0.1, kind="window", pattern="panes", size=(0.45, 0.45), color2="#6f7274", line=0.035, lit=0.5)
    m("dark", "#2b2823", rough=1.0)
    m("door", "#4d3828", rough=0.6, pattern="planks", size=(0.25, 3.0), color2="#35261b")
    m("statue", "#c0b7a1", rough=0.85, vary=0.12)
    m("green", "#5f9382", rough=0.6, metal=0.2, vary=0.16)                                                              # weathered bronze of the horsemen
    m("water", "#5cb1c4", rough=0.06, vary=0.05)
    m("rim", "#cfc8b8", rough=0.8, pattern="ashlar", size=(1.2, 0.5), color2="#a49c8b", vary=0.08)
    m("paving", "#b4ab99", rough=0.95, pattern="paving", size=(0.22, 0.12), color2="#8f8676", vary=0.12)
    m("step", "#bdb5a4", rough=0.9, pattern="ashlar", size=(1.6, 0.15), color2="#8f8778", vary=0.1)
    m("iron", "#24382f", rough=0.5, metal=0.4)
    m("wood", "#7d5a3b", rough=0.8, pattern="planks", size=(0.1, 2.0), color2="#5b402a")
    m("canvas_red", "#b2473d", rough=0.9, vary=0.1)
    m("canvas_white", "#ddd8cb", rough=0.9, vary=0.1)
    m("hedge", "#4e6137", rough=1.0, vary=0.25)
    m("lantern", "#ffe2a8", kind="light", strength=2.2)


# ---- walls: one function for each kind; the frame stands on the wall line, outside is -y ----------------------------------------------------
def side(k, L, first=0):
    """Yellow two-storey wall: cellar windows in arches, tall arched windows above, cornice and low parapet."""
    n = max(1, round(L / 3.7))
    xs = g4.spread(L, n, 0.3 if L < 6 else 0.8)
    lo = [segmental(x, 0.7, 1.55, 2.1, 0.4, n=3) for x in xs]
    up = [arched(x, 4.9, 1.6, 3.0, n=4) for x in xs]
    with k.use("base"):
        k.box(L, 0.08, 0.35 - LOW, L / 2, -0.04, LOW)
    with k.use("yellow"):
        wall(k, L, 3.7 - 0.3, lo if k.lod < 2 else [], 0.25, 0, 0.3, glass="window")
    with k.use("yellowband"):
        wall(k, L, TOP - 3.7, up if k.lod < 2 else [], 0.28, 0, 3.7, glass="window")
    if k.lod == 2:
        flat = [rect(x, 5.0, 1.5, 2.6) for x in xs]
        with k.use("window"):
            for p, _ in flat[::2]:
                x0, z0, x1, z1 = p.bounds
                k.face([(x0 - 0.4, -0.04, z0), (x1 + 0.4, -0.04, z0), (x1 + 0.4, -0.04, z1), (x0 - 0.4, -0.04, z1)])
    with k.use("cap"):
        g4.string(k, L, 3.6, 0.16, 0.3)
        if k.lod == 0:
            for o in up:
                flat_frame(k, o, 0.18)
                x = o[0].centroid.x
                g8.strip(k, 0.34, x, 7.7, 0.55, 0.2, ((0, 0), (1, 1)))


def edge(k, path, z=TOP, mat="cap", parapet=0.95, vases=0.0, closed=False, out=0.55, brackets=2.3):
    """Cornice with brackets and a low parapet on it."""
    with k.use(mat):
        k.cornice(path, out, 0.65, z=z - 0.5, closed=closed, kind="classic" if brackets else "simple")
        if k.lod == 0 and brackets:
            g8.modillions(k, path, brackets, 0.24, out - 0.15, 0.2, z - 0.5, closed)
        P = list(path) + ([path[0]] if closed else [])
        for a, b in zip(P[:-1], P[1:]) if parapet else ():
            with k.along(a, b) as L:
                k.box(L, 0.35, parapet, L / 2, 0.2, z + 0.1)
                if vases and k.lod == 0:
                    for x in g4.spread(L, max(1, round(L / vases)), 0.2):
                        g4.finial(k, 0.26, 0.95, x, 0.2, z + parapet)


def small_column(k, h, r, x, y, z):
    """Column with a cup-shaped capital, light enough for long rows."""
    k.box(3.0 * r, 3.0 * r, 0.16, x, y, z)
    k.lathe([(1.3 * r, 0.16), (1.3 * r, 0.3), (r, 0.4), (0.86 * r, h - 3.0 * r), (1.15 * r, h - 2.9 * r), (1.0 * r, h - 2.2 * r), (1.6 * r, h - 0.6 * r)] if k.lod == 0 else [(r, 0.16), (0.86 * r, h - 2.8 * r), (1.5 * r, h - 0.6 * r)],
            9 if k.lod == 0 else 5, x, y, z, crease=40)
    k.box(3.2 * r, 3.2 * r, 0.6 * r, x, y, z + h - 0.6 * r, bottom=True)


def bow(k, L, columns=True):
    """Side of the round bays: like `side`, with columns in front of the upper storey and a balustrade."""
    side(k, L)
    if columns and k.lod < 2:
        with k.use("cap"):
            small_column(k, TOP - 4.7, 0.27, 0.0, -0.42, 3.9)
        with k.use("yellow"):
            k.box(0.9, 0.9, 3.8 - LOW, 0, -0.35, LOW)


def flat_frame(k, op, w, y=-0.05):
    """White frame round a window as a flat band: the long yellow wings have 200 of them."""
    x0, z0, x1, z1 = op[0].bounds
    band = op[0].simplify(0.05).buffer(w, join_style="mitre").difference(op[0].simplify(0.05)).intersection(shapely.box(x0 - 1, z0, x1 + 1, z1 + 1))
    g4.sheet(k, band, y)


def front(k, L):
    """Stone wall of the low wings between the domes: groups of tall windows, flat pilasters."""
    n = max(1, round(L / 2.9))
    xs = g4.spread(L, n, 0.9)
    ops = [rect(x, 2.3, 1.75, 4.7) for x in xs]
    with k.use("base"):
        k.box(L, 0.12, 1.5 - LOW, L / 2, -0.12 / 2, LOW)
    with k.use("cream"):
        wall(k, L, TOP - 1.5, ops if k.lod < 2 else [], 0.4, 0, 1.5, glass="bigwindow")
    if k.lod == 2:
        with k.use("bigwindow"):
            for x in xs:
                k.face([(x - 0.8, -0.05, 2.3), (x + 0.8, -0.05, 2.3), (x + 0.8, -0.05, 7), (x - 0.8, -0.05, 7)])
        return
    with k.use("cap"):
        g8.block(k, 0, L, 7.45, 7.75, 0.1)
        if k.lod == 0:
            for i, x in enumerate(xs):
                k.box(0.12, 0.12, 4.7, x, 0.34, 2.3, top=False); k.box(1.75, 0.12, 0.14, x, 0.34, 5.3, bottom=True)
                g8.sill(k, x, 2.3, 2.0, 0.25, 0.2)
                if i % 3 == 0 and i:
                    m = (x + xs[i - 1]) / 2
                    g8.pilaster(k, 0.62, 0.16, 5.9, m, 1.5)
                    g8.strip(k, 0.8, m, 7.8, 0.8, 0.3)


def arcade(k, L):
    """Curved wing on the side of the yard: arches on pillars, small windows above, balustrade of the roof terrace."""
    n = max(1, round(L / 3.5))
    s = L / n
    ops = [arched(s * (i + 0.5), YARD_Z, s - 0.95, 4.2, "blind", 7) for i in range(n)]
    up = [rect(s * (i + 0.5) + d, 6.0, 0.62, 1.15) for i in range(n) for d in (-0.75, 0.0, 0.75)]
    with k.use("yellow"):
        wall(k, L, TOP - LOW, ops + (up if k.lod == 0 else []) if k.lod < 2 else [], 0.9, 0, LOW, glass="window")
    if k.lod < 2:
        with k.at(0, 0.88, 0):
            flat_windows(k, ops, "dark"); flat_windows(k, [rect(s * (i + 0.5), YARD_Z + 0.1, 1.5, 2.6) for i in range(n)], "window", -0.05)
        with k.use("cap"):
            g4.string(k, L, 5.35, 0.2, 0.3)
            for i in range(n + 1):
                g8.block(k, max(0, s * i - 0.34), min(L, s * i + 0.34), YARD_Z, 3.2, 0.14)
            if k.lod == 0:
                for o in ops:
                    x = o[0].centroid.x
                    g4.sheet(k, arched(x, YARD_Z, s - 0.55, 4.4, n=7)[0].difference(o[0]).intersection(shapely.box(0, 3.35, L, 9)), -0.05)
    else:
        with k.use("dark"):
            for i in range(n):
                k.face([(s * i + 0.6, -0.05, YARD_Z), (s * (i + 1) - 0.6, -0.05, YARD_Z), (s * (i + 1) - 0.6, -0.05, 4.4), (s * i + 0.6, -0.05, 4.4)])


def yard(k, L):
    """Yellow wall in the yard: stone foot with round cellar openings, arched windows."""
    n = max(1, round(L / 4.4))
    xs = g4.spread(L, n, 0.6)
    ops = [arched(x, 4.3, 2.0, 3.1, n=7) for x in xs]
    with k.use("base"):
        k.box(L, 0.1, 2.2 - LOW, L / 2, -0.1 / 2, LOW)
    with k.use("yellowband"):
        wall(k, L, TOP - 2.2, ops if k.lod < 2 else [], 0.3, 0, 2.2, glass="window")
    if k.lod < 2:
        flat_windows(k, [arched(x, YARD_Z + 0.35, 1.0, 0.95, n=5) for x in xs], "dark", -0.13)
    if k.lod == 0:
        with k.use("cap"):
            for o in ops:
                flat_frame(k, o, 0.2); g8.sill(k, o[0].centroid.x, 4.3, 2.3)


def hall(k, L):
    """Side of the half-round hall."""
    ops = [arched(L / 2, 4.4, min(2.5, L * 0.5), 2.9, n=8)] if L > 4 else []
    with k.use("base"):
        k.box(L, 0.1, 2.2 - LOW, L / 2, -0.1 / 2, LOW)
    with k.use("yellow"):
        wall(k, L, TOP - 2.2, ops if k.lod < 2 else [], 0.35, 0, 2.2, glass="window")
    if k.lod == 0:
        with k.use("cap"):
            for o in ops:
                g8.dressed(k, o, "cap", 0.22, 0.1); g8.strip(k, 0.4, L / 2, 7.2, 0.7, 0.24)
        flat_windows(k, [arched(L / 2, YARD_Z + 0.35, 1.0, 0.95, n=5)], "dark", -0.13)


def plain(k, L):
    with k.use("yellow"):
        k.face([(0, 0, LOW), (L, 0, LOW), (L, 0, TOP), (0, 0, TOP)])


def loggia(k, L):
    """Middle block of the back towards the yard: arches below, an open gallery with arches on columns above; its floor at 5.4."""
    n = 13
    s = L / n
    d, top = 3.6, 11.4
    ops = [arched(s * (i + 0.5), YARD_Z, s - 1.1, 3.9, "blind", 7) for i in range(n)]
    with k.use("yellow"):
        wall(k, L, 5.4 - LOW, ops if k.lod < 2 else [], 0.8, 0, LOW)
    if k.lod < 2:
        with k.at(0, 0.78, 0):
            flat_windows(k, ops, "window")
    with k.use("cap"):
        g4.string(k, L, 5.2, 0.3, 0.35)
    with k.use("paving"):
        k.face([(0, 0, 5.4), (L, 0, 5.4), (L, d, 5.4), (0, d, 5.4)])
    with k.use("yellow"):
        k.face([(0, d, 5.4), (L, d, 5.4), (L, d, top), (0, d, top)])
        heads = [arched(s * (i + 0.5), 7.6, s - 0.6, 2.35, n=8)[0] for i in range(n)]
        face_ = shapely.box(0, 8.6, L, top)
        if k.lod < 2:
            g4.slab(k, face_.difference(shapely.union_all(heads)), 0.1, 0.6)
            k.face([(0, d, 10.6), (L, d, 10.6), (L, 0.5, 10.6), (0, 0.5, 10.6)])
        else:
            k.face([(0, 0.1, 9.6), (L, 0.1, 9.6), (L, 0.1, top), (0, 0.1, top)])
    for x in (0, L):
        with k.use("yellow"):
            k.box(0.6, d, top - 5.4, x + (0.3 if x == 0 else -0.3), d / 2, 5.4)
    with k.at(0, d, 0):
        flat_windows(k, [arched(s * (i + 0.5), 5.5, 1.6, 3.6, n=6) for i in range(n)], "window")
    if k.lod < 2:
        with k.use("cap"):
            for i in range(1, n):
                small_column(k, 3.2, 0.21, s * i, 0.35, 5.4)
            k.cornice([(0, 0.1), (L, 0.1)], 0.6, 0.7, z=top - 0.5)
            g8.balusters(k, [(0, 0.3), (L, 0.3)], 0.95, top + 0.2, 0.55, s * 2, grade="far", n=4)
        with k.use("iron"):
            for i in range(n):
                k.box(s - 0.4, 0.05, 0.06, s * (i + 0.5), 0.35, 6.35, bottom=True)
                if k.lod == 0:
                    for j in range(9):
                        k.box(0.03, 0.03, 0.9, s * i + 0.35 + (s - 0.7) * j / 8, 0.35, 5.45, top=False)


STYLES = {"side": side, "bow": bow, "front": front, "arcade": arcade, "yard": yard, "hall": hall, "plain": plain, "back": side}


def walls_round(k, line, closed=True):
    P = [p for p, _ in line]
    for (a, style), b in zip(line, P[1:] + P[:1]):
        with k.along(a, b) as L:
            if style == "loggia":
                loggia(k, L)
            else:
                STYLES[style](k, L)


# ---- domes --------------------------------------------------------------------------------------------------------------------------------
def soft_square(a, n=24, power=4.0):
    """Plan between a square and a circle: |x|^p + |y|^p = a^p."""
    out = []
    for i in range(n):
        t = 2 * math.pi * (i + 0.5) / n - math.pi / 2
        c, s = math.cos(t), math.sin(t)
        out.append((a * math.copysign(abs(c) ** (2 / power), c), a * math.copysign(abs(s) ** (2 / power), s)))
    return out


def lantern(k, z, r, h, tip):
    """Little eight-sided lantern with a bell-shaped cap and a long needle with balls."""
    with k.use("domeplain"):
        if k.lod == 2:
            k.lathe([(r * 1.2, z), (r, z + h), (0.1, z + h + r * 1.2), (0, tip)], 6)
            return
        k.lathe([(r * 1.45, z - 0.2), (r * 1.3, z + 0.35), (r * 1.05, z + 0.5), (r * 0.72, z + 0.55)], 8, crease=30)
        for a in k.ring(8, r * 0.9, 22.5):
            k.box(0.26 * r, 0.26 * r, h - 0.5, 0, 0, z + 0.5)
        k.lathe([(r * 0.62, z + 0.5), (r * 0.62, z + h)], 8)
        k.lathe([(r * 0.8, z + h - 0.1), (r * 1.32, z + h + 0.1), (r * 1.32, z + h + 0.35), (r * 1.05, z + h + 0.75), (r * 0.62, z + h + 1.2 * r + 0.2), (r * 0.28, z + h + 1.6 * r + 0.3), (r * 0.36, z + h + 1.8 * r + 0.3),
                 (0.1, z + h + 2.2 * r + 0.3), (0.06, tip - 0.3), (0, tip)], 8, crease=30)
        k.sphere(0.24, z=z + (tip - z) * 0.7, n=8); k.sphere(0.2, z=tip - 0.15, n=6)


def oculus(k, r, z):
    """Round dormer in the dome, front at y = 0."""
    with k.use("domeplain"), k.nocollide():
        g4.slab(k, Polygon(g4.circle(0, z, r * 1.35, 12)).union(shapely.box(-r * 1.35, z - r * 1.7, r * 1.35, z)), 0, 1.6)
    with k.use("dark"), k.nocollide():
        g4.sheet(k, g4.circle(0, z, r, 12), -0.03)


def side_dome(k, stone, foot=TOP):
    """One of the four lower domes: attic with a great half-round window on each side, square dome with soft corners."""
    a = 6.1
    corner = [(-a, -a + 1.5), (-a + 1.5, -a), (a - 1.5, -a), (a, -a + 1.5), (a, a - 1.5), (a - 1.5, a), (-a + 1.5, a), (-a, a - 1.5)]
    z0, z1 = foot, 14.6
    for i, L in enumerate(k.sides(corner)):
        long_ = L > 4
        m = 7 if k.lod == 0 else 5
        o = arched(L / 2, 11.6, 4.6, 2.3, n=10 if k.lod == 0 else 6)
        with k.use(stone):
            top = Polygon([(0, z0), (L, z0), (L, z1), *([(L / 2 + 3.6 * math.cos(t), z1 - 0.5 + 1.5 * math.sin(t)) for t in np.linspace(0.33, math.pi - 0.33, m)] if long_ else []), (0, z1)])
            if k.lod < 2 and long_:
                g4.pierced(k, top.buffer(0), [list(o[0].exterior.coords)[:-1]])
                g4.rim(k, list(shapely.geometry.polygon.orient(o[0]).exterior.coords)[:-1], 0, 0.45)
            else:
                g4.sheet(k, top.buffer(0))
        if long_:
            if k.lod < 2:
                with k.at(0, 0.45, 0):
                    flat_windows(k, [o], "bigwindow")
                with k.use("cap"):
                    if k.lod == 0:
                        g4.sheet(k, arched(L / 2, 11.6, 5.3, 2.7, n=10)[0].difference(o[0]), -0.06)
                    arc = [(L / 2 + 3.6 * math.cos(t), z1 - 0.5 + 1.5 * math.sin(t)) for t in np.linspace(0.33, math.pi - 0.33, m)][::-1]
                    for (x0, u0), (x1, u1) in zip(arc[:-1], arc[1:]):      # curved cornice over the window
                        k.face([(x0, -0.45, u0 - 0.1), (x1, -0.45, u1 - 0.1), (x1, -0.45, u1 + 0.3), (x0, -0.45, u0 + 0.3)]); k.face([(x0, -0.45, u0 + 0.3), (x1, -0.45, u1 + 0.3), (x1, 1.2, u1 + 0.3), (x0, 1.2, u0 + 0.3)])
                        k.face([(x0, 0, u0 - 0.1), (x1, 0, u1 - 0.1), (x1, -0.45, u1 - 0.1), (x0, -0.45, u0 - 0.1)])
                    g8.strip(k, 0.8, L / 2, 13.7, 1.5, 0.6)
                    for x in (0.25, L - 0.25):
                        g8.block(k, max(0, x - 0.5), min(L, x + 0.5), z0, z1 - 0.5, 0.2)
                        if k.lod == 0 and i % 4 == 0:
                            with k.use("statue"):
                                g8.urn(k, 1.3, x, 0.3, z1 + 0.1)
            else:
                with k.use("bigwindow"):
                    k.face([(L / 2 - 1.9, -0.05, 11.6), (L / 2 + 1.9, -0.05, 11.6), (L / 2 + 1.9, -0.05, 13.7), (L / 2 - 1.9, -0.05, 13.7)])
    with k.use("cap"):
        k.cornice(corner, 0.35, 0.4, z=z1 - 0.35, closed=True, kind="simple")
        k.flat(corner, z1 + 0.02)
    prof = [(5.2, 14.6), (5.2, 15.0), (5.05, 15.6), (4.75, 16.5), (4.15, 17.5), (3.3, 18.3), (2.3, 18.85), (1.4, 19.1)]
    if k.lod:
        prof = [prof[i] for i in ((0, 2, 3, 5, 7) if k.lod == 1 else (0, 3, 7))]
    n = 20 if k.lod == 0 else 16 if k.lod == 1 else 12
    with k.use("dome"):
        for (r0, u0), (r1, u1) in zip(prof[:-1], prof[1:]):
            g8.skirt(k, soft_square(r0, n), u0, soft_square(r1, n, 4.0 if r1 > 2 else 2.2), u1)
        k.flat(soft_square(1.4, n, 2.2), 19.1)
    if k.lod < 2:
        with k.use("domeplain"):
            k.sweep([(0, 0), (0.18, 0.06), (0.18, 0.26), (0, 0.32)], soft_square(5.2, n), True, 14.95)
            for i in range(4):                                     # ribs over the corners
                t = math.pi / 4 + i * math.pi / 2
                f = 0.5 ** (1 / 4.0)
                path = np.array([(r * f * math.cos(t) * 2 ** 0.5, r * f * math.sin(t) * 2 ** 0.5, u) for r, u in prof[2:-1]])
                k._strip(path, (-math.sin(t), math.cos(t), 0), 0.55, 0.14, center=(0, 0, 13))
        for i in range(4 if k.lod == 0 else 0):
            with k.at(yaw=90 * i), k.at(0, -4.65, 0):
                oculus(k, 0.5, 16.5)
    lantern(k, 19.2, 1.1, 2.1, 26.4)


def pavilion(k):
    """Entrance pavilion under a side dome: great arched window between columns, curved parapets. The frame stands in the middle of its plan, front at y = -9.6."""
    w, y = 13.4, -9.6
    ring = [(-w / 2, y + 2.4), (-w / 2 + 2.3, y), (w / 2 - 2.3, y), (w / 2, y + 2.4), (w / 2, 7.0), (-w / 2, 7.0)]
    top = 11.2
    sides_ = list(zip(ring, ring[1:] + ring[:1]))
    for i, (a, b) in enumerate(sides_):
        with k.along(a, b) as L:
            ops = [arched(L / 2, 2.0, 3.9, 6.2, n=10)] if i == 1 else [rect(L / 2, 2.4, 1.3, 2.6)] if i in (0, 2) else [rect(x, 3.0, 1.5, 3.6) for x in (3.4, L - 3.4)] if i in (3, 5) else []
            with k.use("base"):
                k.box(L, 0.15, 1.4 - LOW, L / 2, -0.15 / 2, LOW)
            with k.use("creamband"):
                wall(k, L, top - 1.4, ops if k.lod < 2 else [], 0.6 if i == 1 else 0.35, 0, 1.4, glass="bigwindow")
            if k.lod == 2 and i == 1:
                with k.use("bigwindow"):
                    k.face([(L / 2 - 1.9, -0.05, 2), (L / 2 + 1.9, -0.05, 2), (L / 2 + 1.9, -0.05, 7.6), (L / 2 - 1.9, -0.05, 7.6)])
            if k.lod == 0:
                for o in ops:
                    g8.dressed(k, o, "cap", 0.28, 0.12)
                if i == 1:
                    with k.use("cap"):
                        for x in (-0.95, 0.95):
                            k.box(0.16, 0.14, 5.4, L / 2 + x, 0.5, 2.0)
                        k.box(3.9, 0.16, 0.2, L / 2, 0.5, 4.9, bottom=True); g8.strip(k, 0.7, L / 2, 7.9, 1.1, 0.45)
                        for x in (0.9, L - 0.9):
                            g8.relief(k, round_(x, 7.4, 0.55, n=14)[0].difference(round_(x, 7.4, 0.36, n=14)[0]), 0.1)
    if k.lod < 2:
        for x in (-2.75, 2.75):
            with k.use("cap"):
                k.box(1.2, 1.2, 2.0 - LOW, x, y - 0.5, LOW)
                g8.column(k, 7.2, 0.42, x, y - 0.55, 2.0, n=12)
        with k.use("cap"):
            k.box(7.2, 1.3, top - 9.3, 0, y - 0.55, 9.3, bottom=True)
            g8.balusters(k, [(-2.1, y - 0.5), (2.1, y - 0.5)], 1.0, 1.4, 0.36, 2.1)
            k.box(4.6, 1.2, 1.4 - LOW, 0, y - 0.5, LOW)
    front_line = [(-w / 2, 7.0), ring[0], ring[1], (-3.6, y), (-3.6, y - 1.2), (3.6, y - 1.2), (3.6, y), ring[2], ring[3], (w / 2, 7.0)]
    edge(k, front_line, top, parapet=1.0, out=0.65)
    with k.use("zinc"):
        k.flat(ring, top + 0.12)
    if k.lod < 2:
        with k.use("cap"):                                          # curved blocks of the parapet and vases
            for x, yy in ((-5.6, y + 1.2), (5.6, y + 1.2)):
                k.box(1.9, 1.5, 1.7, x, yy, top + 0.1); k.box(2.2, 1.8, 0.22, x, yy, top + 1.8, bottom=True)
            k.box(4.2, 1.2, 1.7, 0, y - 0.6, top + 0.2); k.box(4.5, 1.5, 0.22, 0, y - 0.6, top + 1.9, bottom=True)
        with k.use("statue"):
            for x, yy in ((-5.6, y + 1.2), (5.6, y + 1.2), (0, y - 0.6)):
                g8.urn(k, 1.5, x, yy, top + (2.0 if x else 2.1))


def centaur(k, x, y, z, yaw):
    if k.lod == 2:
        return
    with k.use("green"):
        k.horse_rider(3.2, x, y, z, yaw, tris=330 if k.lod == 0 else 90)


def middle(k):
    """The high middle block: portico with four columns and a gable, eight-sided storey with triple windows, the great dome. The frame stands under the dome, front at y = -11.5."""
    w, y0, y1, top = 21.0, -11.5, 10.5, 11.4
    ring = [(-w / 2, y0), (w / 2, y0), (w / 2, y1), (-w / 2, y1)]
    for i, L in enumerate(k.sides(ring)):
        big = arched(L / 2, 1.5, 4.4, 7.7, "blind", 12)
        ops = [big, rect(2.4, 2.6, 1.1, 2.0), rect(L - 2.4, 2.6, 1.1, 2.0), *[rect(x + d, 7.0, 0.55, 1.7) for x in (2.4, L - 2.4) for d in (-0.75, 0, 0.75)]] if i == 0 else [rect(x, 7.0, 0.8, 1.7) for x in g4.spread(L, 5, 1)]
        with k.use("base"):
            k.box(L, 0.15, 1.5 - LOW, L / 2, -0.15 / 2, LOW)
        with k.use("creamband"):
            wall(k, L, top - 1.5, ops if k.lod < 2 else [], 0.4 if i else 1.0, 0, 1.5, glass="bigwindow")
        if i == 0:
            with k.at(0, 1.0 if k.lod < 2 else -0.05, 0):
                with k.use("cream"):
                    g4.sheet(k, big[0], 0)
                with k.use("bigwindow"):
                    g4.sheet(k, arched(L / 2, 6.0, 3.9, 2.9, n=10)[0], -0.03)
                with k.use("door"):
                    g4.sheet(k, shapely.box(L / 2 - 1.1, 1.5, L / 2 + 1.1, 4.4), -0.05)
                if k.lod == 0:
                    with k.use("cap"):
                        g8.frame(k, rect(L / 2, 1.5, 2.2, 2.9), 0.3, 0.16); g8.hood(k, L / 2, 4.75, 3.2, "triangle", 0.45, 0.24)
            if k.lod == 0:
                for o in ops[1:3]:
                    g8.dressed(k, o, "cap", 0.2, 0.1, "flat")
                with k.use("cap"):
                    g8.frame(k, big, 0.35, 0.12)
    edge(k, [ring[3], ring[0], (-6.9, y0), (-6.9, y0 - 3.4), (6.9, y0 - 3.4), (6.9, y0), ring[1], ring[2]], top, parapet=0.0, out=0.75)
    with k.use("zinc"):
        k.flat(ring, top + 0.1)
    # portico
    py = y0 - 2.8
    cols = (-5.6, -3.3, 3.3, 5.6)
    with k.use("cap"):
        for x in cols:
            if k.lod < 2:
                k.box(1.35, 1.35, 1.5, x, py, 1.0)
                g8.column(k, 7.4, 0.52, x, py, 2.5, n=14)
            else:
                k.box(1.0, 1.0, 9.0, x, py, 1.0)
        k.box(13.6, 1.2, 1.5, 0, py, top - 1.5, bottom=True)
        for x in (-6.2, 6.2):
            k.box(1.2, 2.8, 1.5, x, py + 1.5, top - 1.5, bottom=True)
        with k.at(0, py - 0.6, 0):
            g4.slab(k, Polygon([(-7.4, top + 0.1), (7.4, top + 0.1), (0, 14.4)]), 0.25, 0.8)
            if k.lod < 2:
                k.pediment(14.9, 3.2, 0.7, z=top + 0.1, tympanum=False)
    with k.use("zinc"):
        for s in k.mirrored("x"):
            g4.sloped(k, [(7.5, py - 0.9, top + 0.35), (7.5, y0 + 2.0, top + 0.35), (0, y0 + 2.0, 14.8), (0, py - 0.9, 14.8)], 0.12)
    if k.lod == 0:
        with k.use("statue"), k.at(0, py - 0.42, 0):                 # figures in the gable
            for x, h, pose in ((0, 1.9, "seated"), (-1.6, 1.6, "robe"), (1.6, 1.6, "robe"), (-3.0, 1.1, "seated"), (3.0, 1.1, "seated"), (-4.3, 0.75, "seated"), (4.3, 0.75, "seated")):
                k.statue(h, pose, x, 0, top + 0.6, tris=170)
    with k.use("step"):
        k.box(14.4, 4.4, 1.05 - LOW, 0, py + 0.6, LOW)
        with k.at(0, py - 1.6 - 5 * 0.38, 0):
            k.stairs(14.4, 6, 1.35 / 6, 0.38, -0.3)
    # attic with balustrade and the four groups of horsemen
    with k.use("cap"):
        for x in (-1, 1):
            for x0, yy in ((9.2, y0 + 1.1), (9.2, y1 - 1.1), (7.3, y0 + 3.4)):
                k.box(2.0, 2.0, 2.1, x * x0, yy, top + 0.1)
                if k.lod < 2:
                    k.box(2.3, 2.3, 0.22, x * x0, yy, top + 2.1, bottom=True)
        if k.lod < 2:
            for x in (-1, 1):
                p = [(x * 10.0, y0 + 2.2), (x * 10.0, y1 - 2.2)]
                g8.balusters(k, p if x > 0 else p[::-1], 1.1, top + 0.2, 0.4, 4.0, grade="far", n=4)
    for x, yy, yaw in ((-9.2, y0 + 1.1, -25), (9.2, y0 + 1.1, 25), (-7.3, y0 + 3.4, 0), (7.3, y0 + 3.4, 0)):
        centaur(k, x, yy, top + 2.3, yaw)
    # eight-sided storey
    r = 6.9
    o8 = ngon(8, r)
    z0, z1 = top, 19.4
    for i, L in enumerate(k.sides(o8)):
        ops = [rect(L / 2, 15.3, 1.35, 3.0), *[rect(L / 2 + d, 15.3, 1.05, 2.4) for d in (-1.45, 1.45)]]
        with k.use("cream"):
            wall(k, L, z1 - z0, ops if k.lod < 2 else [], 0.4, 0, z0, glass="bigwindow")
        if k.lod < 2:
            with k.use("cap"):
                g8.relief(k, arched(L / 2, 14.9, 4.5, 4.1, n=10)[0].difference(arched(L / 2, 14.9, 4.0, 3.75, n=10)[0]), 0.22)
                g4.string(k, L, 14.6, 0.25, 0.35)
                k.box(0.85, 0.85, 6.4, 0, -0.05, 14.0); k.box(1.1, 1.1, 0.25, 0, -0.05, 20.3, bottom=True)
                if k.lod == 0:
                    g8.strip(k, 1.0, L / 2, 18.0, 1.1, 0.4)
                    with k.use("statue"):
                        g8.urn(k, 1.5, 0, -0.05, 20.5)
        else:
            with k.use("bigwindow"):
                k.face([(L / 2 - 1.9, -0.05, 15.3), (L / 2 + 1.9, -0.05, 15.3), (L / 2 + 1.9, -0.05, 18), (L / 2 - 1.9, -0.05, 18)])
    with k.use("cap"):
        k.cornice(o8, 0.5, 0.6, z=z1 - 0.3, closed=True)
        k.flat(o8, z1 + 0.3)
    prof = [(5.5, 19.6), (5.5, 20.5), (5.35, 20.65), (5.35, 21.4), (5.5, 21.5), (5.35, 21.8), (5.1, 22.8), (4.5, 24.2), (3.6, 25.5), (2.5, 26.4), (1.5, 26.8)] if k.lod < 2 else [(5.5, 19.6), (5.4, 21.6), (4.3, 24.5), (1.5, 26.8)]
    with k.use("dome"):
        k.lathe(prof, 24 if k.lod < 2 else 12, crease=50)
    if k.lod < 2:
        with k.use("domeplain"):
            for i in range(8):
                t = math.pi / 8 + i * math.pi / 4
                path = np.array([(p * math.cos(t), p * math.sin(t), u) for p, u in prof[5:]])
                k._strip(path, (-math.sin(t), math.cos(t), 0), 0.6, 0.16, center=(0, 0, 20))
                with k.at(5.4 * math.cos(t), 5.4 * math.sin(t), 0, yaw=math.degrees(t) + 90):
                    k.box(0.75, 0.6, 2.3, z=19.6); k.box(0.95, 0.8, 0.3, z=21.8, bottom=True)
        for i in range(8):
            with k.at(yaw=45 * i), k.at(0, -4.95, 0):
                oculus(k, 0.5, 23.3)
    lantern(k, 26.9, 1.4, 3.3, 36.4)


# ---- yard ---------------------------------------------------------------------------------------------------------------------------------
def half_round_hall(k):
    """Upper storey of the hall between the pools: ring of windows, dark roof, round shield; two small domes at its shoulders."""
    c = (2.4, -4.0)
    with k.use("darkroof"):
        r = [p for p, s in YARD if s == "hall"] + [(-10.6, -4.2)]
        for a, b in zip(r[:-1], r[1:]):
            f = lambda p: tuple(np.asarray(c) + (np.asarray(p) - c) * 0.72)
            k.face([(*a, TOP + 0.2), (*b, TOP + 0.2), (*f(b), TOP + 1.4), (*f(a), TOP + 1.4)])
    with k.at(*c, 0):
        with k.use("cream"):
            drum(k, 9.2, TOP + 0.4, 13.6, 14, {i: [lambda L: arched(L / 2, 11.0, 1.15, 1.8, n=6)] for i in range(14)}, glass="window", a0=0, a1=180, depth=0.3)
            k.face([(-9.2, 0, TOP), (9.2, 0, TOP), (9.2, 0, 13.6), (-9.2, 0, 13.6)])
        with k.use("cap"):
            k.lathe([(9.2, 13.2), (9.7, 13.45), (9.7, 13.75), (9.1, 13.9)], 14, a0=0, a1=180)
            if k.lod == 0:
                for i in range(1, 14):
                    t = math.pi * i / 14
                    with k.at(9.25 * math.cos(t), 9.25 * math.sin(t), 0, yaw=math.degrees(t) + 90):
                        k.box(0.42, 0.3, 2.9, z=10.5)
        with k.use("darkroof"):
            k.lathe([(9.2, 13.8), (6.6, 14.4), (6.6, 14.9), (0, 16.0)], 14, a0=0, a1=180)
            k.face([(-9.2, 0, 13.8), (9.2, 0, 13.8), (6.6, 0, 14.9), (0, 0, 16.0), (-6.6, 0, 14.9)])
        if k.lod < 2:
            with k.at(0, 8.3, 0, yaw=180), k.use("cap"):
                g4.slab(k, Polygon(g4.circle(0, 15.1, 1.15, 16)).union(shapely.box(-1.5, 13.8, 1.5, 14.4)), 0, 0.5)
        for s in (-1, 1):
            with k.at(s * 9.6, -2.6, 0):
                with k.use("yellowband"):
                    k.box(5.6, 5.6, 13.0 - TOP, z=TOP)
                with k.use("cap"):
                    k.cornice([(-2.8, -2.8), (2.8, -2.8), (2.8, 2.8), (-2.8, 2.8)], 0.35, 0.5, z=12.8, closed=True, kind="simple")
                for i in range(4):
                    with k.at(yaw=90 * i), k.at(0, -2.8, 0):
                        flat_windows(k, [round_(0, 11.4, 0.75, n=14)], "window")
                        if k.lod == 0:
                            g8.dressed(k, round_(0, 11.4, 0.75, n=14), "cap", 0.2, 0.1, sill_d=0)
                with k.use("dome"):
                    k.lathe([(2.6, 13.3), (2.6, 13.8), (2.3, 14.7), (1.6, 15.5), (0.7, 15.9)] if k.lod < 2 else [(2.6, 13.3), (2.2, 14.8), (0.7, 15.9)], 12, crease=40)
                with k.use("domeplain"):
                    k.lathe([(0.7, 15.8), (0.55, 16.5), (0.75, 16.7), (0.3, 17.2), (0.06, 17.5), (0.06, 18.8), (0, 19.0)], 8 if k.lod < 2 else 5, crease=30)
                    if k.lod < 2:
                        k.sphere(0.28, z=18.6, n=8)


def lamp(k, x, y, arms=2):
    with k.at(x, y, YARD_Z):
        with k.use("iron"):
            k.lathe([(0.3, 0), (0.3, 0.3), (0.16, 0.5), (0.12, 1.4), (0.07, 1.5), (0.05, 4.4)] if k.lod == 0 else [(0.16, 0), (0.05, 4.4)], 5 if k.lod == 0 else 4)
            for i in range(arms):
                a = 2 * math.pi * i / arms
                c, s = math.cos(a), math.sin(a)
                if k.lod == 0:
                    with k.nocollide():
                        k.tube([(0, 0, 4.2), (0.3 * c, 0.3 * s, 4.85), (0.85 * c, 0.85 * s, 4.65)], 0.035, 3)
        for i in range(arms):
            a = 2 * math.pi * i / arms
            with k.use("lantern"):
                k.box(0.27, 0.27, 0.3, 0.85 * math.cos(a), 0.85 * math.sin(a), 4.32, bottom=True)


def yard_floor(k):
    """Floor of the yard with the three pools: raised stone rims, water 25 cm below them."""
    line = Polygon([p for p, _ in YARD]).buffer(0)
    pools = [Polygon(p).buffer(0) for p in POOLS]
    rims = [p.buffer(0.9, join_style=2) for p in pools]
    with k.use("paving"):
        for g in shapely.get_parts(line.difference(shapely.union_all(rims))):
            k.flat(g, YARD_Z)
    for p, r in zip(pools, rims):
        with k.use("water"):
            k.flat(p, YARD_Z + 0.2)
        with k.use("rim"):
            k.flat(r.difference(p), YARD_Z + 0.45)
            ro = list(shapely.geometry.polygon.orient(r).exterior.coords)[:-1]
            pi = list(shapely.geometry.polygon.orient(p).exterior.coords)[:-1]
            for a, b in zip(ro, ro[1:] + ro[:1]):
                k.face([(*a, YARD_Z - 0.1), (*b, YARD_Z - 0.1), (*b, YARD_Z + 0.45), (*a, YARD_Z + 0.45)])
            for a, b in zip(pi, pi[1:] + pi[:1]):
                k.face([(*b, YARD_Z + 0.15), (*a, YARD_Z + 0.15), (*a, YARD_Z + 0.45), (*b, YARD_Z + 0.45)])
    if k.lod == 2:
        return
    for p in pools:                                                 # vases on blocks, lamps round the pools
        ring = p.buffer(0.45).exterior
        n = round(ring.length / 12)
        for i in range(n):
            q = ring.interpolate((i + 0.5) / n, normalized=True)
            with k.use("rim"):
                k.box(0.85, 0.85, 0.75, q.x, q.y, YARD_Z + 0.4)
            if k.lod == 0:
                with k.use("statue"):
                    k.lathe([(0.2, 0), (0.12, 0.2), (0.5, 0.6), (0.62, 0.75)], 6, q.x, q.y, YARD_Z + 1.15)
                with k.use("hedge"):
                    k.cone(0.6, 0.45, q.x, q.y, YARD_Z + 1.88, 6)
        ring = p.buffer(3.0).exterior
        n = round(ring.length / 27)
        for i in range(n):
            q = ring.interpolate((i + 0.2) / n, normalized=True)
            if line.buffer(-1.5).contains(shapely.Point(q.x, q.y)) and not any(t.distance(shapely.Point(q.x, q.y)) < 1.2 for t in rims):
                lamp(k, q.x, q.y, 4 if i % 5 == 0 else 2)
    for x, y in ((-26.6, 25.2), (29.6, 24.3)):                       # round kiosks of iron and glass between the pools
        with k.at(x, y, YARD_Z):
            with k.use("iron"):
                for a in k.ring(8, 1.35):
                    k.box(0.09, 0.09, 2.5)
                k.lathe([(1.6, 2.5), (1.5, 2.75), (1.1, 3.3), (0.4, 3.6), (0.05, 4.1), (0, 4.4)], 8, crease=40)
    with k.at(-22.5, 10.6, YARD_Z):                                   # statue groups on the walls beside the swimming pool
        with k.use("rim"):
            k.box(3.4, 1.6, 0.9)
        with k.use("statue"):
            k.lion(2.6, 0, 0, 0.9, yaw=90, tris=320 if k.lod == 0 else 120)
    with k.at(23.5, 10.6, YARD_Z):
        with k.use("rim"):
            k.box(3.4, 1.6, 0.9)
        with k.use("statue"):
            k.lion(2.6, 0, 0, 0.9, yaw=-90, tris=320 if k.lod == 0 else 120)
    rng = np.random.default_rng(10)
    zone = line.buffer(-2.2).difference(shapely.union_all([r.buffer(1.6) for r in rims]))
    spots = [(x, y) for x in np.arange(-64, 70, 4.6) for y in np.arange(2, 50, 5.2) if zone.contains(shapely.Point(x, y)) and (abs(x) > 50 or y > 36)]
    with k.nocollide():
        for i, (x, y) in enumerate(spots):                          # loungers, benches, a few umbrellas
            with k.at(x + rng.uniform(-0.5, 0.5), y + rng.uniform(-0.8, 0.8), YARD_Z, yaw=rng.uniform(0, 360)):
                if i % 6 == 0:
                    with k.use("canvas_red" if i % 12 else "canvas_white"):
                        k.cone(1.5, 0.55, z=2.1, n=8)
                    with k.use("iron"):
                        k.box(0.06, 0.06, 2.4)
                elif k.lod == 0:
                    with k.use("canvas_white"):
                        k.box(0.62, 1.35, 0.1, 0, 0.2, 0.32, bottom=True); k.face([(-0.31, -0.45, 0.42), (0.31, -0.45, 0.42), (0.31, -0.95, 0.85), (-0.31, -0.95, 0.85)][::-1]); k.face([(-0.31, -0.45, 0.4), (0.31, -0.45, 0.4), (0.31, -0.95, 0.83), (-0.31, -0.95, 0.83)])
                    with k.use("iron"):
                        k.box(0.5, 0.9, 0.32, 0, 0.2, top=False)


# ---- everything else ----------------------------------------------------------------------------------------------------------------------
def side_steps(k):
    """Stairs with stone cheeks to the doors of the two side entrances, at the ends of the long side walls."""
    for x, y, yaw in ((-88.4, 12.6, -90), (-88.6, -28.8, -90), (88.2, 10.4, 90), (88.0, -30.4, 90)):
        with k.at(x, y, 0, yaw=yaw):
            n, rise, run = 14, 3.4 / 14, 0.34
            with k.use("step"):
                k.box(4.6, 1.6, 3.6 - LOW, 0, -0.8, LOW)
                with k.at(0, -1.6 - n * run, 0):
                    k.stairs(3.6, n, 3.6 / n, run, 0.0)
            with k.use("cap"):
                for s in (-2.1, 2.1):
                    for i in range(4):
                        k.box(0.6, n * run / 4 + 0.02, 0.9 + 3.6 * (i + 1) / 4 - LOW, s, -1.6 - n * run + (i + 0.5) * n * run / 4, LOW)
                    k.box(0.6, 1.6, 4.5 - LOW, s, -0.8, LOW)
                    if k.lod < 2:
                        with k.use("statue"):
                            g8.urn(k, 1.1, s, -1.6 - n * run + 0.5, 1.8)
            if k.lod < 2:
                with k.use("door"):
                    g4.sheet(k, arched(0, 3.6, 2.3, 4.3, n=8)[0], -0.05)
                with k.use("cap"):
                    g8.relief(k, arched(0, 3.6, 3.0, 4.7, n=8)[0].difference(arched(0, 3.6, 2.3, 4.3, n=8)[0]), 0.2)
                    for s in (-2.4, 2.4):
                        g8.pilaster(k, 0.7, 0.25, 5.0, s, 3.7)
                k.lamp(0, -1.4, 6.0, 9)


BLOCK_ROOF = [(26.1, 39.4), (26.14, 43.04), (22.2, 43.08), (22.2, 66.2), (-19.9, 67.0), (-19.9, 43.52), (-21.96, 43.54), (-22.0, 39.9)]


def roofs(k):
    holes = [Polygon([p for p, _ in YARD]).buffer(0), *[Polygon(c).buffer(0) for c in COURTS], *[Polygon(w) for w in WELLS]]
    area = Polygon([p for p, _ in OUTER]).buffer(0).difference(shapely.union_all([*holes, Polygon(BLOCK_ROOF)]))          # the block at the back has its own, higher roof; without the hole this one cuts through its loggia
    with k.use("zinc"):
        for g in shapely.get_parts(area):
            k.flat(g, TOP + 0.12)
    for w, mat, z in zip(WELLS, ("darkroof", "redroof"), (4.4, 4.8)):
        for a, b in zip(w, w[1:] + w[:1]):
            with k.along(a, b) as L:
                with k.use("yellow"):
                    k.face([(0, 0, 3.0), (L, 0, 3.0), (L, 0, TOP + 0.1), (0, 0, TOP + 0.1)])
                flat_windows(k, [arched(x, 6.4, 1.4, 2.1, n=5) for x in g4.spread(L, max(2, round(L / 4)), 0.6)], "window")
        (x0, y1), (x1, _), (_, y0) = w[0], w[1], w[2]
        hipped(k, [(x1, y0), (x1, y1), (x0, y1), (x0, y0)], z, 3.4, 4.0, 0.0, mat, soffit=False)
    # ridges and skylights on the long ranges
    z = TOP + 0.1
    for x in (-39.5, 37.5):
        hipped(k, [(x + 5.0, -46.0), (x + 5.0, -18.5), (x - 5.0, -18.5), (x - 5.0, -46.0)], z, 2.6, 0, 0.3, "darkroof", soffit=False)
        with k.use("glassroof"):
            k.box(3.2, 20.0, 1.2, x, -32, z + 1.9)
    with k.use("yellow"):
        k.box(13.0, 28.0, 3.4, -1.0, -24.5, TOP)
    hipped(k, [(5.5, -38.5), (5.5, -10.0), (-7.5, -10.0), (-7.5, -38.5)], TOP + 3.4, 2.4, 0, 0.4, "darkroof", soffit=False)
    with k.along((5.5, -38.5), (5.5, -10.5)) as L:
        flat_windows(k, [rect(x, TOP + 1.0, 1.6, 1.4) for x in g4.spread(L, 7, 1)], "window")
    with k.along((-7.5, -10.5), (-7.5, -38.5)) as L:
        flat_windows(k, [rect(x, TOP + 1.0, 1.6, 1.4) for x in g4.spread(L, 7, 1)], "window")
    for x0, x1, y0, y1, h in ((-86, -73, -31, 15, 1.3), (73, 86, -33, 13, 1.3), (-78, -72, 20, 38, 1.0), (74.5, 79, 19, 34, 1.0), (-66, -51, -61, -53.5, 1.2), (51, 67, -61.5, -54, 1.2)):
        with k.use("zinc"):
            r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            k.frustum(r, h, 0.9, z)
    if k.lod == 0:                                                  # chimneys and vents
        with k.use("yellow"):
            for x, y in ((-34, -21), (32, -21), (-74, -20), (74, 5), (-45, 57), (45, 57), (-15, 50), (18, 50)):
                k.box(1.3, 0.9, 2.0, x, y, TOP if abs(y) < 50 or abs(x) > 30 else 11.4)


def back_block(k):
    """The block on the side of the zoo: higher roof, gabled entrance, round lookout."""
    ring = [(22.2, 43.0), (22.2, 66.2), (-19.9, 67.0), (-19.9, 43.2)]
    top = 11.4
    with k.use("yellowband"):
        k.prism(ring, TOP, top, top=False)
    with k.use("zinc"):
        k.flat(BLOCK_ROOF, top)
        k.frustum([(-17, 47), (19, 47), (19, 63), (-17, 63)], 1.3, 0.85, top)
    for a, b in ((0, 1), (1, 2), (5, 6), (6, 7)):                      # ends and back of the loggia, seen over the lower roofs
        with k.along(BLOCK_ROOF[a], BLOCK_ROOF[b]) as L, k.use("yellow"):
            k.face([(0, 0, TOP), (L, 0, TOP), (L, 0, top), (0, 0, top)])
    edge(k, [(22.2, 43.0), (22.2, 66.2), (-19.9, 67.0), (-19.9, 43.2)], top, parapet=0.95, vases=4.0)
    with k.at(1.2, 66.7, 0, yaw=180.0):                                # main door of today
        w = 13.0
        with k.use("creamband"):
            k.box(w, 1.6, top + 0.8 - LOW, 0, -0.1, LOW)
        with k.at(0, -0.9, 0):
            if k.lod < 2:
                with k.use("door"):
                    g4.sheet(k, arched(0, 0.9, 3.4, 6.6, n=10)[0], -0.03)
                with k.use("bigwindow"):
                    g4.sheet(k, arched(0, 4.4, 3.0, 2.9, n=10)[0], -0.06)
                with k.use("cap"):
                    g8.relief(k, arched(0, 0.9, 4.4, 7.2, n=10)[0].difference(arched(0, 0.9, 3.4, 6.6, n=10)[0]), 0.25)
                    for x in (-5.4, -3.2, 3.2, 5.4):
                        k.box(1.1, 0.9, 2.2 - LOW, x, -0.45, LOW); g8.column(k, 7.4, 0.42, x, -0.45, 2.2, n=12)
                    k.box(12.6, 1.2, 1.3, 0, -0.4, 9.6, bottom=True)
            with k.use("cap"):
                k.cornice([(-6.6, -0.9), (6.6, -0.9)], 0.6, 0.7, z=10.8)
                g4.slab(k, Polygon([(-6.4, 11.4), (6.4, 11.4), (4.0, 12.4), *[(3.2 * math.cos(t), 12.4 + 2.2 * math.sin(t)) for t in np.linspace(0, math.pi, 9)], (-4.0, 12.4)]).buffer(0), -0.5, 0.6)
            if k.lod == 0:
                with k.use("statue"):
                    for x in (-5.0, 5.0):
                        k.statue(2.3, "robe", x, -0.2, 12.1, tris=180)
                    k.statue(2.2, "seated", 0, -0.7, 12.6, tris=210)
            with k.use("step"):
                with k.at(0, -1.2 - 5 * 0.36, 0):
                    k.stairs(6.0, 5, 0.17, 0.36, 0.1)
                k.box(6.0, 1.4, 0.95 - LOW, 0, -0.6, LOW)
            k.lamp(0, -1.6, 5.0, 14)
    with k.at(-13.5, 49.0, 0):
        with k.use("yellow"):
            drum(k, 2.7, top, 15.4, 14, {i: [lambda L: rect(L / 2, 12.6, 0.6, 1.5)] for i in range(0, 14, 2)}, glass="window")
        with k.use("cap"):
            k.lathe([(2.7, 15.0), (3.2, 15.3), (3.2, 15.6), (2.9, 15.7), (2.9, 16.5), (2.6, 16.5), (2.6, 15.7)], 14)
        with k.use("zinc"):
            k.lathe([(2.6, 15.7), (0, 15.9)], 14)


def build(k):
    materials(k)
    walls_round(k, OUTER)
    walls_round(k, YARD)
    ring = [p for p, _ in OUTER]
    edge(k, ring, closed=True, vases=22.0)
    for run in ([p for p, s in YARD if s == "arcade"][:4] + [(-21.9, 53.0)], [(27.3, 52.2), (38.6, 51.8), (54.6, 47.5), (63.7, 42.2), (68.5, 37.6), (71.0, 32.5), (70.3, 25.1)]):
        edge(k, run, parapet=0.0, brackets=0)
        if k.lod < 2:
            with k.use("cap"):
                g8.balusters(k, run, 0.95, TOP + 0.15, 0.85, 3.6, r=0.13, grade="far", n=4)
    edge(k, [(72.0, 19.3), (72.2, 0.2), (54.4, -2.8), (54.4, -4.6), (15.9, -4.5), (15.5, 0.3), (13.5, 6.1), (8.3, 10.1), (2.2, 11.6), (-3.5, 10.2), (-8.7, 6.6), (-10.6, -4.2), (-29.4, -3.8), (-29.3, -0.5), (-68.1, 0.3),
             (-67.7, 20.3), (-65.6, 32.0), (-61.8, 41.4)], parapet=0.0, out=0.45, brackets=0)
    for c in COURTS:
        for a, b in zip(c, c[1:] + c[:1]):
            with k.along(a, b) as L:
                with k.use("yellow"):
                    k.face([(0, 0, LOW), (L, 0, LOW), (L, 0, TOP + 0.1), (0, 0, TOP + 0.1)])
                xs = g4.spread(L, max(1, round(L / 4.2)), 0.6)
                flat_windows(k, [arched(x, z, 1.5, h, n=5) for x in xs for z, h in ((0.8, 1.9), (4.8, 3.0))] if L > 2.4 else [], "window")
        with k.use("paving"):
            k.flat(ccw(c), 0.75 if c[0][0] < 0 else -0.2)
    roofs(k)
    with k.at(-0.9, -50.0, 0):
        middle(k)
    for x in (-41.3, 39.4):
        with k.at(x, -57.0, 0):
            pavilion(k)
            with k.at(0, 0.2, 0):
                side_dome(k, "cream", 11.2)
    for x, y in ((-41.3, -8.6), (39.6, -11.2)):
        with k.at(x, y, 0):
            with k.use("yellowband"):
                k.prism([(-7.6, -7.4), (7.6, -7.4), (7.6, 7.4), (-7.6, 7.4)], TOP, 11.0)
            edge(k, [(-7.6, -7.4), (7.6, -7.4), (7.6, 7.4), (-7.6, 7.4)], 11.0, parapet=0.5, closed=True)
            side_dome(k, "cream", 11.0)
    half_round_hall(k)
    yard_floor(k)
    back_block(k)
    side_steps(k)
    for x in (-24, -10, 8, 22):
        k.flood(x, -76, 0.5, 420, (-0.4 * x, 26))
    for x in (-41.3, 39.4):
        k.flood(x, -78, 0.5, 420, (0, 1))
    for x, y in ((-62, 24), (64, 22), (-26, 46), (30, 46), (-22, 6), (24, 6)):
        k.flood(x, y, 1.2, 330, (-0.3 * x, -20 if y < 40 else 60 - y))


CUT = [Polygon([p for p, _ in YARD]).buffer(0.2), *[Polygon(c).buffer(0.2) for c in COURTS]]

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        export("szechenyi_bath", shared_hidden.seen_only(lit_windows(build)), cut=CUT)
