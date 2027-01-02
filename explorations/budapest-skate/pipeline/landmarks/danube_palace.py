"""Danube Palace, Budapest (Vilmos Freund, 1895 to 1897, casino of Lipotvaros), corner of Zrinyi utca 5 and Nador utca: yellow palace with two round balconies, giant grey columns, a gable and a small dome on its corner.

Looked up: outline from OpenStreetMap; year and architect: see docs/sources/known_lipot.md.
Measured in the photograph of the corner, with the length of the front on Zrinyi utca and the distance of its windows in the aerial photograph as the scale: storeys, windows, corner, dome (about 5 percent).
Seen, sizes estimated: ornaments, the depth of the balconies, the entrance block at the far end (its first floor in a photograph from the front).
Guessed: end of the front on Nador utca, everything towards the yard.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_known_carved as cv  # noqa: E402
import shared_known_lipot as s  # noqa: E402
from shared_known_lipot import FOOT, Row, g8, lv, pane  # noqa: E402

E, N, FRONT, GROUND = 684.72, 262.79, 36.7, 107.17 + 0.12                 # origin in the middle of the cut corner, the frame looks out of the corner
A, B = (-2.65, 0.0), (2.65, 0.0)                                          # corners of the plan
NADOR, ZRINYI = (-19.99, 17.56), (28.45, 26.04)                           # far ends of the two fronts
BACK = [(-1.05, 54.85), (-7.58, 48.16), (0.74, 39.77)]
G1, F1, F2, TOP, EAVE = 6.75, 12.2, 12.75, 22.0, 23.1                      # cornice over the ground floor, cornice over the first floor, main cornice
W1, W2, W3 = 8.6, 13.65, 18.85                                            # sills
UP, DEEP = 28.9, 3.1                                                      # upper edge of the steep roof and its distance from the wall (both ends of the ridge in the photograph)
ENTRY = 24.3                                                              # beginning of the entrance block on Zrinyi utca
PLASTER, FIRST, LOW = "#cfbb9c", "#b9a486", "#dac69b"                      # upper floors, first floor, ground floor: photographs of 2010 and 2016, allowing for the blue of their shadows
SHUTTERS = ("blind", 0.0, 0.4, 0.0, 0.3, 0.0, 0.0, 0.5)                    # some of the red-brown roller shutters are always half down


def materials(k):
    k.material("wall", PLASTER, vary=0.07)
    k.material("bands", s.shade(PLASTER, 0.98), pattern="rustic", size=(30.0, 0.52), line=0.012, strength=0.6, vary=0.06)
    k.material("first", FIRST, pattern="rustic", size=(30.0, 0.45), line=0.014, strength=0.6, vary=0.08)
    k.material("low", LOW, pattern="rustic", size=(30.0, 0.55), line=0.018, strength=0.7, vary=0.05)
    k.material("wedge", s.shade(LOW, 1.02), pattern="rustic", size=(30.0, 0.5), line=0.018, strength=0.7, vary=0.05)
    k.material("trim", s.shade(PLASTER, 1.04), vary=0.06)
    k.material("orn", s.shade(FIRST, 0.86), vary=0.12)
    k.material("marble", "#8a5a50", rough=0.45, vary=0.12)
    k.material("socle", "#b5a596", pattern="ashlar", size=(1.4, 1.0), line=0.01, vary=0.1)
    k.material("pier", "#b3a59b", pattern="rustic", size=(30.0, 0.5), line=0.014, strength=0.6, vary=0.1)
    k.material("flutes", s.shade(FIRST, 1.04), pattern="planks", size=(0.085, 9.0), line=0.03, vary=0.04)
    k.material("grey", "#75787c", rough=0.75, vary=0.08)
    k.material("dirty", "#5d5b5a", vary=0.14)
    k.material("figure", "#77695d", vary=0.16)                               # the sitting figures are of bare stone and nearly black with soot
    k.material("blind", "#96553f", rough=0.6, pattern="rustic", size=(9.0, 0.09), line=0.008, strength=0.9, vary=0.02)
    k.material("bronze", "#3b332c", rough=0.5, metal=0.5, vary=0.08)
    k.material("zinc", "#7b8386", rough=0.55, metal=0.15, vary=0.06)
    k.material("hole", "#17181a", rough=0.7)
    s.teeth_material(k, s.shade(FIRST, 1.08), step=0.3, tooth=0.14)
    s.balusters_material(k, "#7c7f83", "greybars", 0.26, 0.14)
    k.material("iron", "#26282a", rough=0.5, metal=0.4)
    k.material("glass", "#323a3f", rough=0.1, kind="window", pattern="panes", size=(0.68, 1.2), color2="#dfdcd3", color3="#96553f", line=0.085, lit=0.45, sash="transom")
    k.material("bars", "#39424a", rough=0.1, kind="window", pattern="panes", size=(0.5, 0.62), color2="#dfdcd3", line=0.06, lit=0.6, inside="hall")
    k.material("door", "#5a4636", rough=0.6, pattern="planks", size=(0.5, 5.0), line=0.03, vary=0.1)
    k.material("frames", "#dfdcd3", rough=0.6)
    k.material("slate", "#6f7d86", rough=0.6, pattern="tiles", size=(0.3, 0.34), vary=0.12)
    k.material("metal", "#8fa0a6", rough=0.5, metal=0.35, pattern="seams", size=(0.55, 4.0), vary=0.06)
    k.material("shingle", "#7c93a0", rough=0.5, metal=0.25, pattern="tiles", size=(0.42, 0.36), vary=0.12)
    k.material("plain", "#b9ad94", vary=0.06)
    k.material("deck", "#b8b2a4", vary=0.08)
    k.material("lamp", "#ffdca6", kind="light", lit=0.9)
    s.rows_material(k, PLASTER)
    k.material("shaft", "#92959a", rough=0.68, vary=0.08)


# ---- ornaments ------------------------------------------------------------------------------------------------------------------------------------------

# Carvings, each about its own foot (x to the right, z up, metres).
LION = [(0, -0.07, 0, 0.17, 0.13, 0.19), (0, -0.2, -0.06, 0.09, 0.1, 0.08), *cv.both([(0.12, -0.05, 0.13, 0.09, 0.09, 0.09), (0.15, -0.03, -0.1, 0.08, 0.08, 0.12)])]
HOOD = [*cv.put(cv.head(), 0, 1.3, 0.44, -0.06), *cv.put(cv.shield(0.6, 0.66, 0.08), 0, 0.66, 1.0, -0.05), *cv.both([*cv.put(cv.scroll(0.2, 1.1, 0.06), 0.48, 0.5), *cv.garland((0.28, 1.16), (0.66, 0.72), 0.06, 0.11, 4), *cv.put(cv.leaves(0.32, 3, 110), 0.34, 0.2, turn=-120)])]
CREST = [*cv.put(cv.shell(0.36, 5), 0, 0.22), *cv.both([*cv.put(cv.scroll(0.17, 1.1, 0.055), 0.4, 0.22), *cv.put(cv.leaves(0.3, 3, 90), 0.52, 0.1, turn=-60)]), ("cap", -0.25, -0.08, 0.1, 0.25, -0.08, 0.1, 0.1, 0.1)]
MASK = [*cv.put(cv.head(True, True), 0, 0.6, 0.62), *cv.both([*cv.put(cv.leaves(0.44, 4, 150), 0.38, 0.42, turn=-80), *cv.put(cv.scroll(0.16, 1.1, 0.05), 0.5, 0.74)])]
VASE = [*cv.put(cv.shield(0.42, 0.62, 0.08), 0, 0.52), *cv.both([*cv.garland((0.16, 0.86), (0.66, 0.86), 0.3, 0.11, 6), *cv.put(cv.bunch(0.5, 0.09, 4), 0.66, 0.8)])]
CROWN = [*cv.put(cv.shield(0.46, 0.5, 0.075), 0, 0.45), *cv.put(cv.shell(0.22, 5), 0, 0.72), *cv.both([*cv.put(cv.scroll(0.17, 1.1, 0.055), 0.42, 0.56), *cv.put(cv.scroll(0.14, 1.0, 0.05, -1), 0.5, 0.22), *cv.put(cv.leaves(0.26, 3, 90), 0.34, 0.1, turn=-110)])]
FANS = [*cv.put(cv.shell(0.3, 5), 0, 0.28), *cv.both([*cv.put(cv.scroll(0.16, 1.1, 0.05), 0.28, 0.16), ("cap", 0.05, -0.08, 0.06, 0.42, -0.08, 0.02, 0.07, 0.05)])]
RINGS = [*cv.put(cv.shield(0.3, 0.5, 0.07), 0, 0.36), *cv.both([*cv.put(cv.scroll(0.25, 1.3, 0.065), 0.42, 0.38), *cv.put(cv.scroll(0.2, 1.2, 0.06, -1), 0.82, 0.34), ("cap", 0.2, -0.08, 0.04, 0.95, -0.08, 0.05, 0.06, 0.05)])]
GRIFFIN = cv.both([("cap", 0.2, 0, 0.26, 0.55, 0, 0.36, 0.12, 0.1), ("cap", 0.22, 0, 0.3, 0.13, 0, 0.58, 0.085, 0.07), (0.09, 0, 0.64, 0.1, 0.085, 0.085), ("cap", 0.24, 0, 0.22, 0.06, 0, 0.1, 0.07, 0.04), ("cap", 0.36, 0, 0.42, 0.62, 0, 0.76, 0.085, 0.05), ("cap", 0.46, 0, 0.42, 0.82, 0, 0.72, 0.085, 0.05),
                  ("cap", 0.54, 0, 0.38, 0.95, 0, 0.6, 0.08, 0.045), *cv.put(cv.scroll(0.17, 1.1, 0.055), 0.86, 0.26), ("cap", 0.5, 0, 0.2, 0.72, 0, 0.1, 0.08, 0.05), ("cap", 0.0, 0, 0.05, 1.1, 0, 0.05, 0.05, 0.05)])
BUST = [*cv.put(cv.head(), 0, 0.62, 0.4, -0.12), (0, -0.14, 0.3, 0.24, 0.15, 0.14), ("cap", 0, -0.1, 0.0, 0, -0.1, 0.2, 0.1, 0.07), *cv.put(cv.shell(0.62, 7, 190), 0, 0.42),
        *cv.both([*cv.put(cv.child(), 0.66, 0.0, 0.75, -0.06, 14), *cv.put(cv.scroll(0.2, 1.1, 0.06, -1), 0.5, -0.12), *cv.put(cv.leaves(0.34, 3, 100), 0.95, -0.05, turn=-70)])]
CARTOUCHE = [*cv.put(cv.shield(1.5, 1.75, 0.13), 0, 1.15), *cv.put(cv.head(), 0, 2.2, 0.62, -0.1), *cv.put(cv.shell(0.5, 7), 0, -0.05), *cv.both([*cv.put(cv.scroll(0.27, 1.2, 0.08, -1), 0.42, 2.12), *cv.put(cv.scroll(0.27, 1.2, 0.08), 0.98, 1.55), *cv.put(cv.scroll(0.25, 1.2, 0.08, -1), 1.0, 0.5),
             *cv.put(cv.bunch(0.75, 0.15, 5), 0.78, 2.0), *cv.put(cv.bunch(0.6, 0.14, 4), 0.9, 0.95), *cv.garland((0.3, 0.2), (1.1, 0.12), 0.05, 0.13, 5), ("cap", 0.98, -0.1, 1.3, 1.02, -0.1, 0.75, 0.09, 0.08)])]
OVAL = cv.both([*cv.put(cv.scroll(0.13, 1.1, 0.045), 0.72, 0.18), ("cap", 0.25, -0.06, 0.26, 0.66, -0.06, 0.24, 0.06, 0.05), *cv.put(cv.leaves(0.3, 3, 80), 0.82, 0.1, turn=-70), *cv.put(cv.scroll(0.14, 1.1, 0.05, -1), 0.42, -0.3), ("cap", 0.56, -0.06, 0.02, 0.48, -0.06, -0.2, 0.05, 0.05), *cv.put(cv.shield(0.3, 0.28, 0.05), 0, -0.45)])
BENCH = cv.both([*cv.put(cv.scroll(0.3, 1.3, 0.08), 0.62, 0.36), *cv.put(cv.scroll(0.2, 1.2, 0.07, -1), 1.06, 0.24), ("cap", 0.2, -0.1, 0.9, 0.5, -0.1, 0.62, 0.09, 0.08), *cv.put(cv.shield(0.4, 0.5, 0.07), 0, 0.5), *cv.put(cv.shell(0.24, 5), 0, 0.86), ("cap", 0.0, -0.1, 0.06, 1.3, -0.1, 0.06, 0.08, 0.08)])
# Two bearded giants of each pair that carries the upper balcony, seen from the hips up, 2.9 m: one bends over his crossed arms with a lion's skin, the other lifts an arm behind his head.
SKIRT = [(0, -0.08, 0.72, 0.4, 0.27, 0.34), (0, -0.12, 0.3, 0.42, 0.2, 0.42), ("cap", -0.3, -0.2, 0.95, -0.4, -0.16, 0.08, 0.15, 0.09), ("cap", 0.0, -0.3, 0.9, -0.08, -0.26, 0.1, 0.15, 0.1), ("cap", 0.28, -0.22, 0.92, 0.36, -0.2, 0.0, 0.15, 0.09), ("cap", -0.36, -0.26, 0.98, 0.36, -0.28, 0.9, 0.12, 0.12)]
TRUNK = [(0, -0.12, 1.28, 0.31, 0.24, 0.3), (0, -0.16, 1.72, 0.4, 0.28, 0.34), *cv.both([(0.17, -0.36, 1.8, 0.17, 0.1, 0.14), (0.42, -0.12, 2.02, 0.19, 0.19, 0.18)]), ("cap", 0, -0.18, 2.0, 0, -0.3, 2.25, 0.13, 0.12)]
CURLS = lambda x, z: [(x + 0.2 * math.cos(w), -0.3 + 0.1 * math.sin(3 * w), z + 0.2 * math.sin(w), 0.1, 0.11, 0.1) for w in np.linspace(-0.3, math.pi + 0.3, 8)]
GIANT_A = [*SKIRT, *TRUNK, *cv.put(cv.head(False), -0.02, 2.38, 0.56, -0.26), *CURLS(-0.02, 2.44), *cv.rod([(-0.45, -0.14, 2.0), (-0.56, -0.36, 1.48), (0.14, -0.5, 1.42)], 0.14, 0.09), *cv.rod([(0.45, -0.14, 2.0), (0.52, -0.38, 1.5), (-0.3, -0.52, 1.32)], 0.14, 0.09),
           (0.2, -0.42, 0.62, 0.24, 0.2, 0.25), (0.16, -0.6, 0.48, 0.13, 0.13, 0.12), *[(0.2 + 0.25 * math.cos(w), -0.38, 0.66 + 0.25 * math.sin(w), 0.11, 0.12, 0.11) for w in np.linspace(0, 2 * math.pi, 8)[:-1]]]
GIANT_B = [*SKIRT, *TRUNK, *cv.put(cv.head(True, True), 0.05, 2.36, 0.56, -0.26), *cv.rod([(-0.45, -0.14, 2.02), (-0.74, -0.3, 2.5), (-0.24, -0.16, 2.74)], 0.15, 0.1), *cv.rod([(0.45, -0.14, 2.0), (0.62, -0.4, 1.5), (0.2, -0.52, 1.95)], 0.14, 0.09), ("cap", 0.45, -0.18, 1.1, 0.62, -0.14, -0.25, 0.15, 0.07)]


def carve(k, spec, x=0.0, z=0.0, y=0.0, f=1.0, tris=160, mat="orn", **kw):
    cv.carve(k, spec, tris, mat, x, z, y, f, **kw)


def surround(k, x, round_):
    """Rich frame of a window of the second floor: flat side pillars with a curved or a stepped hood, ornament in between."""
    if k.lod:
        return
    z, w = W2, 1.25
    with k.use("trim"):
        for q in (-1, 1):
            s.slab(k, *sorted((x + q * 0.72, x + q * 1.02)), z + 0.9, 17.0, 0.12, top=False)
            s.slab(k, *sorted((x + q * 0.68, x + q * 1.1)), 16.55, 17.0, 0.2)
        if round_:
            n = 5
            s.slab(k, x + 0.62, x + 1.24, 17.0, 17.2, 0.41); s.slab(k, x - 1.24, x - 0.62, 17.0, 17.2, 0.41)
            s.curved_hood(k, x, 17.15, 1.2, 0.62, 0.2, 0.4, n)
        else:
            s.slab(k, x - 1.24, x + 1.24, 17.05, 17.28, 0.36)
            s.slab(k, x - 0.5, x + 0.5, 17.28, 17.45, 0.36, bottom=False)
    if round_:
        carve(k, HOOD, x, 16.2, tris=170)
    else:
        carve(k, CREST, x, 16.95, -0.3, 1.0, 90)
        carve(k, FANS, x, 16.1, 0.0, 0.9, 46)


def crown3(k, x):
    """Ornament over a window of the top floor."""
    carve(k, CROWN, x, 20.52, 0.0, 1.0, 90)


def first_floor(k, x, w=1.35, mask=True):
    """Two fluted pillars with the heads of lions beside a window of the first floor, a mask or garlands over it."""
    if k.lod:
        return
    for q in (-1, 1):
        u = x + q * (w / 2 + 0.34)
        with k.use("flutes"):
            s.slab(k, u - 0.17, u + 0.17, 11.1, 11.8, 0.14, top=False)
        with k.use("trim"):
            s.slab(k, u - 0.22, u + 0.22, 11.8, F1, 0.22, top=False)
        carve(k, LION, u, 11.72, -0.16, 1.0, 24)
    carve(k, MASK if mask else VASE, x, 11.12, 0.0, 1.0, 120)


# ---- fronts ---------------------------------------------------------------------------------------------------------------------------------------------------

def rows(xs, plain=False):
    return ([Row(tuple(xs), W1, 1.35, 2.5, frame=0.0, sill=0.18)],
            [Row(tuple(xs), W2, 1.25, 2.5, "arch", frame=0.12, sill=0.2, shut=SHUTTERS), Row(tuple(xs), W3, 1.05, 1.6, frame=0.12, sill=0.2, shut=SHUTTERS[:1] + SHUTTERS[:3:-1])])


def ground_floor(k, L, xs, doors=(), x0=0.0, w=2.05, y=0.0):
    """Banded wall with big round-headed windows; in the bays named in doors a half round window over a door."""
    tall = [x for x in xs if x not in doors]
    r = [Row(tuple(tall), 1.25, w, 4.4, "arch", frame=0, sill=0, glass="bars", bars=(4, 0.25, 5))] if tall else []
    if doors:
        r += [Row(tuple(doors), 3.75, w, 1.9, "arch", frame=0, sill=0.1, glass="bars", bars=(4, 0.5, 2)), Row(tuple(doors), 0.05, 1.5, 2.6, frame=0.1, sill=0, glass="bars", far=False, bars=(4, 0, 4))]
    with k.use("low"):
        s.front(k, L, FOOT, G1, r, depth=0.42, x0=x0)
    if k.lod < 2:
        for x in xs:
            s.wedges(k, x, 5.65 - w / 2, w / 2, w / 2 + 0.85, 9, -0.05)
    if k.lod == 0:
        with k.use("socle"):
            e = [x0, *[v for x in doors for v in (x - 0.85, x + 0.85)], L]
            for a, b in zip(e[::2], e[1::2]):
                s.slab(k, a, b, FOOT, 1.2, 0.1, bottom=False, ends=False)
        mids = [(a + b) / 2 for a, b in zip(xs[1:-1], xs[2:])] if len(xs) > 2 else []
        for x in mids:                                                     # piers of grey stone with panels of red marble, a shell on their ledge
            g = (xs[2] - xs[1] - w) / 2
            with k.use("pier"):
                s.slab(k, x - g, x + g, 1.2, 3.6, 0.07, bottom=False)
            with k.use("trim"):
                s.slab(k, x - g, x + g, 3.6, 3.74, 0.14); s.slab(k, x - 0.36, x + 0.36, 3.74, 3.86, 0.24)
            with k.use("marble"):
                s.slab(k, x - 0.3, x + 0.3, 1.42, 3.34, 0.1)
            carve(k, FANS, x, 3.5, -0.14, 0.95, 50, "trim")
        for x in tall:                                                     # white bars of the round heads, carved rings below the sills
            fanlight(k, x, 5.65 - w / 2, w / 2, 0.38)
            carve(k, RINGS, x, 0.32, -0.1, 0.95, 92, "trim")
            with k.use("trim"):
                s.slab(k, x - w / 2 - 0.05, x + w / 2 + 0.05, 1.13, 1.27, 0.2)


def fanlight(k, x, z, r, y):
    """Bars of wood in the round head of a window: an inner arch and three rays."""
    arc = lambda f, n=9: LineString([(x + f * r * math.cos(t), z + f * r * math.sin(t)) for t in np.linspace(0, math.pi, n)])
    rays = [LineString([(x + 0.55 * r * math.cos(t), z + 0.55 * r * math.sin(t)), (x + r * math.cos(t), z + r * math.sin(t))]) for t in (0.25 * math.pi, 0.75 * math.pi)]
    with k.use("frames"):
        lv.poly_face(k, lv.shapely.union_all([arc(0.55).buffer(0.035, cap_style="flat", quad_segs=1), *[q.buffer(0.03, cap_style="flat", quad_segs=1) for q in rays], sbox(x - 0.05, z, x + 0.05, z + r), sbox(x - r, z - 0.06, x + r, z + 0.06)]).simplify(0.008), y - 0.03)


def wall_front(k, L, xs0, xs, doors, x0=0.0):
    """One front from the corner block to the end of its regular bays. xs0: axis of the banded bay beside the corner."""
    every = (xs0, *xs)
    ground_floor(k, L, every, doors, x0)
    r1, r2 = rows(every)
    with k.use("first"):
        s.front(k, L, G1 - 0.02, F1 + 0.1, r1, depth=0.3, x0=x0)
    with k.use("wall"):
        s.front(k, L, F1, EAVE, r2, depth=0.26, x0=x0)
    if k.lod == 0:
        with k.use("bands"):
            edge = xs[0] - 1.35                                             # rustic strip of the bay beside the corner
            hole = sbox(xs0 - 1.0, F2 + 0.6, xs0 + 1.0, 20.6)
            lv.poly_face(k, sbox(x0, F2, edge, TOP).difference(hole), -0.05)
    for i, x in enumerate(every):
        if i:
            first_floor(k, x, mask=i % 2 == 1)
            surround(k, x, i % 2 == 1)
        else:
            carve(k, FANS, x, 11.25, 0.0, 1.5, 110)
            carve(k, HOOD, x, 16.15, tris=200)
        crown3(k, x)
    if k.lod == 0:                                                         # air holes between the windows, a string with rolls between the hoods, the downpipe
        for a, b in zip(xs[:-1], xs[1:]):
            m = (a + b) / 2
            with k.use("hole"):
                lv.poly_face(k, lv.shapely.affinity.scale(s.disc(m, 10.95, 0.2, 10), 1.25, 1.0), -0.02)
            with k.use("trim"):
                s.slab(k, a + 1.24, b - 1.24, 17.06, 17.2, 0.12)
                g8.relief(k, sbox(m - 0.5, F2 + 0.15, m + 0.5, W2 - 0.25), 0.05)
                g8.relief(k, sbox(m - 0.42, W3 + 0.1, m + 0.42, 20.3), 0.05)
            carve(k, [("cap", -0.34, -0.1, 0, 0.34, -0.1, 0, 0.12, 0.12)], m, 17.16, -0.06, 1.0, 26, "trim")
        s.downpipe(k, xs[0] - 1.42, 0.3, TOP)
    if k.lod == 0:
        with k.use("trim"):                                                # panels between the windows of the second floor
            for a, b in zip(xs[:-1], xs[1:]):
                m = (a + b) / 2
                g8.relief(k, sbox(m - 0.42, 14.5, m + 0.42, 16.75), 0.05)


def cornices(k, path):
    with k.use("trim"):
        s.mould(k, path, 0.35, 0.4, G1 - 0.05)
        s.mould(k, path, 0.45, 0.45, F1 + 0.08)
        s.mould(k, path, 0.95, 0.95, TOP + 0.1)
    s.teeth(k, path, F1 - 0.08, 0.17, 0.2)


def attic(k, a, b, flip):
    """Low wall over the cornice of the banded bay beside the corner."""
    L = math.dist(a, b)
    x0, x1 = (L - 5.3, L - 0.5) if flip else (0.5, 5.3)
    with k.along(a, b), k.use("trim"):
        k.box(x1 - x0, 0.45, 1.05, (x0 + x1) / 2, -0.1, EAVE - 0.02)
        if k.lod == 0:
            k.box(x1 - x0 + 0.1, 0.6, 0.18, (x0 + x1) / 2, -0.12, EAVE + 1.0, bottom=True)


def brackets(k, L, z=TOP + 0.12, x0=0.0):
    if k.lod == 0:
        with k.use("trim"), k.at((L + x0) / 2):
            lv.corbels(k, L - x0, z, 0.32, 0.24, 0.55, 0.85)


def fronts(k):
    n = [6.9 + 3.62 * i for i in range(5)]
    z = [7.47 + 3.72 * i for i in range(5)]
    LN, LZ = math.dist(A, NADOR), math.dist(B, ZRINYI)
    P = ENTRY
    with k.along(NADOR, A) as L:                                              # Nador utca: x runs towards the corner
        with k.at(L, 0, 0, scale=(-1, 1, 1)):
            wall_front(k, L, 2.86, n, (), 0.3)
        brackets(k, L - 0.3)
        a, b = L - n[-1] - 1.4, L - n[0] + 1.6                              # long balcony with an iron railing
        with k.use("grey"):
            k.box(b - a, 1.05, 0.22, (a + b) / 2, -0.52, 7.2, bottom=True)
            for x in (a + 0.12, b - 0.12):
                if k.lod < 2:
                    k.box(0.3, 1.05, 0.95, x, -0.52, 7.42)
        with k.use("trim"):
            if k.lod == 0:
                for i in range(11):
                    lv.slab_yz(k, a + 0.35 + (b - a - 0.7) * i / 10, 0.3, [(0, 6.2), (0.35, 6.3), (0.75, 6.75), (0.8, 7.2), (0, 7.2)])
        with k.use("iron"):
            if k.lod:
                lv.poly_face(k, sbox(a, 7.42, b, 7.5).union(sbox(a, 8.25, b, 8.35)), -1.0)
            else:
                m = round((b - a - 0.5) / 0.66)
                curls(k, a + 0.25, (b - a - 0.5) / m, m, 7.44, 0.9, -1.0)
    with k.along(B, ZRINYI) as L:
        wall_front(k, P, 2.81, z, (z[1], z[3]), 0.3)
        brackets(k, P, x0=0.3)
    entrance(k, P, LZ)
    for a, b, f in ((NADOR, A, 0), (B, ZRINYI, 1)):
        L = math.dist(a, b)
        cornices(k, [B, s.point(B, ZRINYI, P)] if f else [NADOR, A])
        attic(k, a, b, not f)


def curls(k, x0, w, n, z, h, y):
    """Railing of wrought iron: n fields of curls, each w wide, under a handrail."""
    spiral = lambda u, v, r, q, turn: LineString([(u + q * r * (1 - 0.13 * i) * math.cos(0.9 * i + turn), v + r * (1 - 0.13 * i) * math.sin(0.9 * i + turn)) for i in range(6)])
    one = [LineString([(0, 0), (0, h)])]
    for q in (-1, 1):
        one += [spiral(w / 2 + q * w * 0.24, h * 0.68, w * 0.23, q, -0.6), spiral(w / 2 + q * w * 0.24, h * 0.3, w * 0.2, q, 0.8), LineString([(w / 2, h * 0.04), (w / 2 + q * w * 0.1, h * 0.5), (w / 2, h * 0.9)])]
    shape = lv.shapely.union_all([q.buffer(0.02, cap_style="flat", quad_segs=1) for q in one] + [s.disc(w / 2 + q * w * 0.24, h * v, 0.055, 6) for q in (-1, 1) for v in (0.68, 0.3)]).simplify(0.02)
    with k.use("iron"):
        for i in range(n):
            with k.at(x0 + i * w, 0, z):
                lv.poly_face(k, shape, y)
        k.box(n * w, 0.07, 0.07, x0 + n * w / 2, y, z + h); k.box(n * w, 0.05, 0.05, x0 + n * w / 2, y, z)


def entrance(k, u0, u1):
    """Block with the main entrance at the end of the front on Zrinyi utca: three axes, tall round-headed windows of the hall between flat pillars."""
    out = 0.45
    a, b = s.point(B, ZRINYI, u0), ZRINYI
    d = (np.array(b) - np.array(a)) / math.dist(a, b)
    nrm = np.array([d[1], -d[0]]) * out
    a1, b1 = tuple(np.array(a) + nrm), tuple(np.array(b) + nrm)
    with k.along(a, a1) as L, k.use("wall"):
        lv.poly_face(k, sbox(0, FOOT, L, EAVE + 0.1), 0)
    with k.along(b1, b) as L, k.use("wall"):
        lv.poly_face(k, sbox(0, FOOT, L, EAVE + 0.1), 0)
    with k.along(a1, b1) as L:
        m = L / 2
        side = (m - 3.9, m + 3.9)
        with k.use("low"):
            s.front(k, L, FOOT, G1, [Row(side, 1.25, 1.9, 4.3, "arch", frame=0, sill=0, glass="bars"), Row((m,), 0.0, 2.9, 5.9, "arch", frame=0, sill=0, fill="door")], depth=0.5)
        s.wedges(k, m, 4.45, 1.45, 2.2, 9, -0.05)
        for x in side:
            s.wedges(k, x, 4.6, 0.95, 1.8, 9, -0.05)
        with k.use("first"):
            s.front(k, L, G1 - 0.02, F1 + 0.1, [Row(side, W1, 1.75, 2.55, frame=0, sill=0.2), Row((m,), W1, 2.55, 2.75, "seg", frame=0.15, sill=0.2)], depth=0.3)
        with k.use("wall"):
            s.front(k, L, F1, EAVE + 0.1, [Row(side, W2, 1.6, 4.4, "arch", frame=0.14, sill=0.2, glass="bars"), Row((m,), W2, 2.5, 6.0, "arch", frame=0.18, sill=0.2, glass="bars"), Row(side, 19.0, 1.3, 1.5, frame=0.12, sill=0.15)], depth=0.35)
        for x in side:
            first_floor(k, x, 1.75); crown3(k, x)
        carve(k, HOOD, m, 11.0, -0.05, 0.9)
        carve(k, CREST, m, 5.75, -0.2, 1.3, mat="trim")
        carve(k, HOOD, m, 19.7, -0.1, 1.35, 240)
        if k.lod < 2:
            with k.use("trim"):
                for x in (0.9, m - 2.15, m + 2.15, L - 0.9):
                    s.slab(k, x - 0.42, x + 0.42, F2, 13.6, 0.32)
                    s.slab(k, x - 0.34, x + 0.34, 13.6, 20.6, 0.22, top=False, bottom=False)
                    s.slab(k, x - 0.44, x + 0.44, 20.6, 21.4, 0.34)
        for x, t in ((m, 7.0),):
            k.lamp(x, -0.8, 3.6, 9)
        with k.use("lamp"):
            if k.lod < 2:
                for q in (-1, 1):
                    k.box(0.24, 0.24, 0.5, m + q * 1.95, -0.3, 3.4, bottom=True)
        brackets(k, L)
        s.railing(k, (0.2, 0.25), (L - 0.2, 0.25), EAVE + 0.15, 1.05, 0.3, posts=(0.4, m - 2.15, m + 2.15, L - 0.8), mat="trim", bars="greybars")
    cornices(k, [a, a1, b1, b])


# ---- corner ------------------------------------------------------------------------------------------------------------------------------------------------------

F = 3.55                                                                    # half width of the corner block
YF = -0.4


def arc(half, out, n, y=YF):
    """Points of a curved balcony from left to right: half: half width, out: how far its middle stands out."""
    return [(half * u, y - 0.6 - (out - 0.6) * (1 - u * u)) for u in np.linspace(-1, 1, n + 1)]


def corner(k):
    side = lambda q, y: (q * 2.75, y)
    with k.use("low"):                                                     # ground floor with the niche of the bust
        with k.at(-F, YF):
            niche = Polygon([(F - 1.6, 1.0), (F + 1.6, 1.0), *[(F + 1.6 * math.cos(t), 4.1 + 1.35 * math.sin(t)) for t in np.linspace(0, math.pi, 9)]])
            wall = sbox(0, FOOT, 2 * F, 7.2)
            lv.poly_face(k, wall.difference(niche) if k.lod < 2 else wall, 0)
            if k.lod < 2:
                lv.rim(k, niche, 0, 0.45)
                with k.use("wedge"):
                    lv.poly_face(k, niche, 0.45)
                s.wedges(k, F, 4.1, 1.6, 2.35, 11, -0.05, rise=1.35)
        for q in k.mirrored():
            with k.along((F, YF), (2.85, 0.35)) as L:
                lv.poly_face(k, sbox(0, FOOT, L, EAVE), 0)
    if k.lod == 0:
        with k.use("socle"):
            with k.at(-F, YF):
                s.slab(k, 0, 2 * F, FOOT, 1.25, 0.1, bottom=False)
        with k.use("grey"), k.at(0, YF + 0.1):                             # monument of a composer in the niche: bench with scrolls, pedestal, bust
            k.box(2.9, 0.5, 0.2, 0, 0.1, 1.0)
            for q in (-1, 1):
                k.box(0.36, 0.5, 0.85, q * 1.32, 0.1, 1.2); k.box(0.46, 0.6, 0.12, q * 1.32, 0.1, 2.05)
            k.box(0.95, 0.5, 0.95, 0, 0.12, 1.2)
            lv.quads(k, [[(-0.5, -0.1, 2.15), (0.5, -0.1, 2.15), (0.44, -0.1, 2.95), (-0.44, -0.1, 2.95)], [(0.5, -0.1, 2.15), (0.5, 0.35, 2.15), (0.44, 0.35, 2.95), (0.44, -0.1, 2.95)], [(-0.5, 0.35, 2.15), (-0.5, -0.1, 2.15), (-0.44, -0.1, 2.95), (-0.44, 0.35, 2.95)]])
            k.box(1.1, 0.62, 0.14, 0, 0.12, 2.95, bottom=True)
        carve(k, BENCH, 0, 1.2, YF, 1.0, 300, "grey")
        carve(k, [*cv.put(cv.head(), 0, 0.86, 0.5, 0.06), (0, 0.06, 0.28, 0.46, 0.25, 0.24), ("cap", 0, 0.04, 0.4, 0, 0.0, 0.68, 0.15, 0.12), *cv.both([("cap", 0.1, -0.08, 0.46, 0.34, -0.06, 0.16, 0.12, 0.13)])], 0, 3.07, YF + 0.12, 1.0, 260, "bronze", wall=9)
        with k.use("bronze"), k.at(0, YF + 0.45):
            for x in (-1.05, 1.05):
                s.slab(k, x - 0.17, x + 0.17, 2.55, 3.35, 0.04)
        with k.use("hole"), k.at(0, YF + 0.45):                             # oval air opening under the crown of the niche
            lv.poly_face(k, lv.shapely.affinity.scale(s.disc(0, 4.95, 0.24, 14), 2.3, 1.0), -0.02)
        carve(k, OVAL, 0, 4.97, YF + 0.45, 1.0, 260, "orn")
    # first floor: loggia behind the lower balcony
    with k.at(-F, YF):
        for z0, z1, mat, r in ((7.2, 12.7, "first", [Row((F,), 7.7, 2.5, 3.6, "arch", frame=0.2, sill=0, glass="glass", bars=(3, 0.36, 1))]), (12.7, EAVE, "bands", [Row((F,), 14.0, 1.35, 2.75, "arch", frame=0.15, sill=0), Row((F,), W3, 1.2, 1.6, frame=0.15, sill=0.2, shut=("blind", 0.2))])):
            with k.use(mat):
                s.front(k, 2 * F, z0, z1, r, depth=0.35)
        with k.use("shaft"):
            for q in (-1, 1) if k.lod < 2 else ():
                k.lathe([(0.27, 7.5), (0.22, 8.0), (0.2, 11.5), (0.3, 11.9)], 8 if k.lod == 0 else 5, F + q * 1.95, -0.3, crease=50)
        if k.lod == 0:
            with k.use("trim"):
                s.slab(k, F - 2.4, F + 2.4, 11.9, 12.15, 0.5)
            carve(k, [*cv.put(cv.shield(0.4, 0.36, 0.06), 0, 0.2), *cv.both([*cv.put(cv.scroll(0.16, 1.1, 0.05), 0.42, 0.16), ("cap", 0.5, -0.06, 0.28, 1.3, -0.06, 0.0, 0.1, 0.05), *cv.put(cv.leaves(0.26, 3, 90), 0.75, 0.2, turn=-60)])], F, 11.42, -0.02, 1.0, 150)
        surround_corner(k, F)
    for q in k.mirrored():                                                   # pairs of figures that carry the upper balcony
        with k.at(3.05, YF - 0.45):
            with k.use("trim"):
                k.box(1.15, 0.9, 1.5, 0, 0.1, 7.3)
                k.box(1.25, 1.0, 0.55, 0, 0.1, 12.1, bottom=True)
                if k.lod:
                    k.box(0.85, 0.6, 3.3, 0, 0.15, 8.8, top=False)
                else:
                    k.box(0.9, 0.5, 3.3, 0, 0.3, 8.8, top=False)
                    with k.nocollide():
                        for a, spec in ((-1, GIANT_A), (1, GIANT_B)):
                            with k.at(0.46 * a, 0.02, 8.95, yaw=14 * a):
                                cv.carve(k, spec, 620, "figure", res=0.055, smooth=0.3, wall=0.12)
            with k.use("shaft"):                                              # giant columns
                k.box(1.05, 1.05, 1.15, -0.25, 0.05, 13.0)
                with k.at(-0.25, 0.05, 14.15):
                    lv.stamp(k, giant)
            with k.use("trim"):
                k.box(1.15, 1.15, 1.45, -0.25, 0.1, 20.55, bottom=True)
                if k.lod < 2:
                    k.box(1.5, 1.5, 0.4, -0.25, 0.1, 22.0, bottom=True); k.box(1.75, 1.75, 0.35, -0.25, 0.1, 22.4, bottom=True); k.box(1.95, 1.95, 0.31, -0.25, 0.1, 22.75, bottom=True)
                else:
                    k.box(1.95, 1.95, 1.06, -0.25, 0.1, 22.0, bottom=True)
    balcony(k, 4.35, 1.75, 7.15, 1.05)
    balcony(k, 4.25, 1.6, 12.75, 1.1, bars=True)
    # main cornice, bowed forward between the columns; its ends and those of the two fronts lie inside the blocks over the columns (a path round the sharp corners at F would give mitres of 2.5 m)
    with k.use("trim"):
        P = [(-2.85, 0.35), (-F, YF), (-1.9, YF - 0.02), (0, YF - 0.2), (1.9, YF - 0.02), (F, YF), (2.85, 0.35)]
        s.mould(k, P[2:5], 0.95, 0.95, TOP + 0.1)
        k.flat([(-3.0, 1.2), *P, (3.0, 1.2)], EAVE)
    gable(k)
    dome(k)





def surround_corner(k, x):
    if k.lod:
        return
    with k.use("trim"):
        for q in (-1, 1):
            s.slab(k, *sorted((x + q * 0.85, x + q * 1.25)), 14.0, 17.1, 0.16, top=False)
        s.curved_hood(k, x, 17.55, 1.5, 0.85, 0.26, 0.6, 8)
        for q in (-1, 1):
            s.slab(k, *sorted((x + q * 0.95, x + q * 1.66)), 17.38, 17.62, 0.61)
    with k.use("flutes"):
        for q in (-1, 1):
            s.slab(k, *sorted((x + q * 1.08, x + q * 1.48)), 16.7, 17.38, 0.3)
    carve(k, BUST, x, 17.0, -0.05, 1.0, 420)
    carve(k, cv.both(cv.put(cv.scroll(0.2, 1.2, 0.07), 0.22, 0)), x, 18.42, -0.5, 1.0, 90)
    carve(k, [*CROWN, *cv.both(cv.put(cv.leaves(0.4, 4, 120), 0.7, 0.3, turn=-70))], x, 20.55, 0.0, 1.25, 190)


def giant(k):
    """Grey column with an Ionic head, about 6.4 m."""
    r, h = 0.42, 6.4
    if k.lod == 2:
        k.box(0.75, 0.75, h, top=False)
        return
    n = 12 if k.lod == 0 else 6
    k.lathe([(0.55, 0), (0.55, 0.15), (0.44, 0.35), (r, h * 0.4), (0.36, h - 0.45), (0.42, h - 0.4)], n, crease=45)
    if k.lod == 0:
        for turn in (0, 90, -90):                                            # volutes on three sides, a leaf between them
            with k.at(0, 0, h - 0.3, yaw=turn):
                cv.carve(k, [*cv.both(cv.put(cv.scroll(0.2, 1.1, 0.07), 0.42, 0)), *cv.put(cv.shell(0.22, 3), 0, -0.05)], 90 if turn == 0 else 60, "shaft", y=-0.4)
    k.box(1.05, 0.95, 0.14, 0, 0, h - 0.14, bottom=True)
    k.box(0.85, 0.75, 0.28, 0, 0, h - 0.42)


def balcony(k, half, out, z, h, bars=False):
    """Round stone balcony: bars: with balusters, otherwise with winged beasts and scrolls between the pillars."""
    n = {0: 8, 1: 4, 2: 2}[k.lod]
    P = arc(half, out, n)
    with k.use("grey"):
        k.prism([(-half + 0.5, YF + 0.2), *P, (half - 0.5, YF + 0.2)], z, z + 0.3, bottom=True)
        k.flat([(-half + 0.5, YF + 0.2), *P, (half - 0.5, YF + 0.2)], z + 0.301)
        if k.lod < 2:
            s.mould(k, [P[0], *P[1:]], 0.12, 0.16, z + 0.1, kind="string")
    line = [(-half + 0.75, YF + 0.55), *[(x * 0.97, y + 0.14) for x, y in P], (half - 0.75, YF + 0.55)]
    for a, b in zip(line[:-1], line[1:]):
        if k.lod:
            s.railing(k, a, b, z + 0.3, h, 0.24, mat="grey", bars="greybars")
            continue
        with k.along(a, b, z + 0.3) as L, k.use("grey"):
            k.box(L, 0.24, 0.16, L / 2); k.box(L, 0.28, 0.14, L / 2, 0, h - 0.14, bottom=True)
            if bars:
                m = max(1, round(L / 0.34))
                lv.quads(k, lv._baluster_rows(L * (np.arange(m) + 0.5) / m, 0.1, h, 0, 0, 4))
    if k.lod == 0 and not bars:
        front = line[1:-1]
        S = sum(math.dist(a, b) for a, b in zip(front[:-1], front[1:]))
        for u in (-2.5, 0.0, 2.5):
            cv.carve(k, cv.bend([(q if q[0] == "cap" else tuple(q)) for q in cv.put(GRIFFIN, 0, 0, 1.04)], front, S / 2 + u), 300, "dirty", z=z + 0.43, res=0.03, smooth=0.3, wall=99)
    if k.lod < 2:
        with k.use("grey"):
            mids = (P[len(P) // 2 - 1], P[len(P) // 2 + 1])
            for x, y in mids:
                k.box(0.36, 0.36, h + 0.1, x * 1.06, y + 0.16, z + 0.3)
            for q in (-1, 1):                                                 # broad blocks at both ends
                k.box(0.85, 0.75, h + 0.08, q * (half - 0.5), YF - 0.42, z + 0.3)
        with k.use("low" if z < 10 else "trim"):                                # brackets
            for x in (-3.3, -2.7, -1.0, 1.0, 2.7, 3.3):
                e = -YF + 0.45 + (out - 0.6) * (1 - (x / half) ** 2)
                lv.slab_yz(k, x, 0.42, [(-YF, z - 1.5), (0.25 - YF, z - 1.45), (0.4 - YF, z - 0.95), (0.75 - YF, z - 0.75), (e, z - 0.4), (e, z), (-YF, z)])
                carve(k, LION, x, z - 0.28, -e, 1.15, 40, "low" if z < 10 else "trim")


def gable(k):
    """Attic with a cartouche under a curved top, two sitting figures beside it."""
    y = YF + 0.25
    n = 8 if k.lod == 0 else 4
    with k.use("trim"):
        k.box(2 * F - 0.4, 0.8, 1.35, 0, y + 0.4, EAVE - 0.05)
        shape = Polygon([(-2.15, 24.4), (2.15, 24.4), (2.15, 25.7), *[(1.95 * math.cos(t), 25.75 + 1.75 * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)], (-2.15, 25.7)])
        lv.poly_face(k, shape, y); lv.poly_face(k, shape, y + 0.5, flip=True)
        edge = np.array(shape.exterior.coords)[::-1] if shape.exterior.is_ccw else np.array(shape.exterior.coords)
        lv.quads(k, [[(b[0], y, b[1]), (a[0], y, a[1]), (a[0], y + 0.5, a[1]), (b[0], y + 0.5, b[1])][::-1] for a, b in zip(edge[:-1], edge[1:]) if min(a[1], b[1]) > 24.41 or abs(a[0] - b[0]) < 0.01])
        t = np.linspace(0, math.pi, n + 1)
        q = []
        for u, v in zip(t[:-1], t[1:]):
            p = lambda r, w: (r * math.cos(w), 25.75 + (r - 0.2) * math.sin(w))
            a, b, c_, d = p(1.95, u), p(1.95, v), p(2.2, v), p(2.2, u)
            q += [[(b[0], y - 0.3, b[1]), (a[0], y - 0.3, a[1]), (d[0], y - 0.3, d[1]), (c_[0], y - 0.3, c_[1])], [(d[0], y - 0.3, d[1]), (d[0], y + 0.5, d[1]), (c_[0], y + 0.5, c_[1]), (c_[0], y - 0.3, c_[1])], [(b[0], y - 0.3, b[1]), (b[0], y, b[1]), (a[0], y, a[1]), (a[0], y - 0.3, a[1])]]
        q += [[(1.95 * a, y - 0.3, 25.75), (2.2 * a, y - 0.3, 25.75), (2.2 * a, y + 0.5, 25.75), (1.95 * a, y + 0.5, 25.75)][::a] for a in (-1, 1)]
        lv.quads(k, q)
    if k.lod == 0:
        with k.at(0, y):
            carve(k, CARTOUCHE, 0, 24.55, 0.0, 1.0, 620)
            with k.use("trim"):
                for q in (-1, 1):                                              # flat pillars beside the cartouche
                    s.slab(k, *sorted((q * 1.55, q * 2.1)), 24.4, 25.55, 0.1); s.slab(k, *sorted((q * 1.5, q * 2.2)), 25.55, 25.75, 0.22)
            s.teeth(k, [(-2.0, -0.02), (2.0, -0.02)], 24.3, 0.14, 0.05)
    for x in (-1, 1):
        with k.use("trim"):
            if k.lod == 0:
                with k.nocollide():
                    k.statue(2.5, "seated", x * 2.75, y + 0.3, 24.3, yaw=x * 28, tris=460)
                with k.at(x * 3.25, y + 0.15, 24.3, yaw=x * 55):                     # a child leans on each of the sitting figures
                    cv.carve(k, cv.child(), 190, "trim", f=1.25, wall=9)
                k.box(0.95, 0.7, 0.85, x * 2.8, y + 0.45, 24.25)
            else:
                k.box(0.7, 0.6, 1.5, x * 2.75, y + 0.35, 24.3)


def dome(k):
    """Round metal cap on a drum behind the gable."""
    n = {0: 20, 1: 10, 2: 6}[k.lod]
    with k.use("metal"):
        k.lathe([(2.35, 24.0), (2.3, 28.3)], n, 0, 2.7, crease=30)
        k.lathe([(2.3, 28.15), (2.85, 28.2), (2.85, 28.42), (2.8, 28.46)], n, 0, 2.7, crease=30)
        k.lathe([(1.74, 30.45), (1.88, 30.5), (1.88, 30.68), (1.78, 30.72)], n, 0, 2.7, crease=30)
    with k.use("shingle"):
        k.lathe([(2.8, 28.46), (2.25, 28.9), (1.95, 29.5), (1.74, 30.45)], n, 0, 2.7, crease=40)
        k.lathe([(1.78, 30.72), (1.5, 31.6), (0.95, 32.3), (0.0, 32.65)], n, 0, 2.7, crease=40)
    with k.use("metal"):
        if k.lod < 2:
            k.lathe([(0.07, 32.5), (0.04, 34.2)], 4, 0, 2.7)


# ---- roofs and yard -----------------------------------------------------------------------------------------------------------------------------------------------------

def roofs(k):
    P = ENTRY
    inn = lambda a, b, u, d: (np.array(s.point(a, b, u)) + d * np.array([-(b[1] - a[1]), b[0] - a[0]]) / math.dist(a, b))
    depth = DEEP
    with k.use("slate"):
        for a, b, u0, u1 in ((NADOR, A, 0.0, math.dist(A, NADOR) - 1.2), (B, ZRINYI, 1.2, P)):
            lo0, lo1, hi0, hi1 = inn(a, b, u0, 0.15), inn(a, b, u1, 0.15), inn(a, b, u0 + (depth if u0 == 0 else 1.6), depth), inn(a, b, u1 - (1.6 if u0 == 0 else 0), depth)
            lv.quads(k, [[(*lo0, EAVE - 0.1), (*lo1, EAVE - 0.1), (*hi1, UP), (*hi0, UP)]])
            if u0 == 0:
                back0, back1 = inn(a, b, 0.0, 11.0), inn(a, b, depth, 11.0)
                lv.quads(k, [[(*back0, EAVE - 0.1), (*lo0, EAVE - 0.1), (*hi0, UP), (*back1, UP)]])
        # corner between the two slopes
        c0, c1 = inn(NADOR, A, math.dist(A, NADOR) - 1.2, 0.15), inn(B, ZRINYI, 1.2, 0.15)
        d0, d1 = inn(NADOR, A, math.dist(A, NADOR) - 2.8, depth), inn(B, ZRINYI, 2.8, depth)
        lv.quads(k, [[(*c0, EAVE - 0.1), (*c1, EAVE - 0.1), (*d1, UP), (*d0, UP)]])
        L = math.dist(B, ZRINYI)                                            # steeper roof over the entrance block
        q = [inn(B, ZRINYI, P - 0.1, -0.2), inn(B, ZRINYI, L, -0.2), inn(B, ZRINYI, L, 9.0), inn(B, ZRINYI, P - 0.1, 9.0)]
        top = [inn(B, ZRINYI, P + 1.7, 2.6), inn(B, ZRINYI, L - 1.7, 2.6), inn(B, ZRINYI, L - 1.7, 8.0), inn(B, ZRINYI, P + 1.7, 8.0)]
        g8.skirt(k, [tuple(v) for v in q], EAVE - 0.05, [tuple(v) for v in top], 29.5)
    with k.use("metal"):
        k.flat([tuple(v) for v in top], 29.5)
        if k.lod < 2:
            for a, b in zip(top, top[1:] + top[:1]):
                with k.along(tuple(a), tuple(b)) as L_:
                    s.slab(k, 0, L_, 29.25, 29.5, 0.12)
    with k.use("deck"):
        ring = [tuple(inn(NADOR, A, depth, depth)), tuple(d0), tuple(d1), tuple(inn(B, ZRINYI, P, depth)), tuple(inn(B, ZRINYI, P, 11.5)), tuple(inn(NADOR, A, depth, 11.0))]
        k.flat(ring, UP)
    with k.use("deck"):
        yard = [tuple(inn(B, ZRINYI, P, 9.0)), tuple(inn(B, ZRINYI, L, 9.0)), *BACK, NADOR, tuple(inn(NADOR, A, 0, 11.0)), tuple(inn(NADOR, A, depth, 11.0)), tuple(inn(B, ZRINYI, P, 11.5))]
        k.flat(Polygon(yard).buffer(0), 15.0)
    with k.use("plain"):
        ends = [ZRINYI, *BACK, NADOR]
        for i, (a, b) in enumerate(zip(ends[:-1], ends[1:])):
            with k.along(a, b) as L_:
                lv.poly_face(k, sbox(0, FOOT, L_, 15.0), 0)
        e0, e1 = tuple(inn(NADOR, A, 0, depth)), tuple(inn(NADOR, A, 0, 11.0))
        with k.along(tuple(inn(NADOR, A, 0, 11.0)), NADOR) as L_:                  # fire wall on Nador utca
            lv.poly_face(k, sbox(0, 14.9, L_, EAVE), 0)
        with k.along(ZRINYI, tuple(inn(B, ZRINYI, L, 9.0))) as L_:
            lv.poly_face(k, sbox(0, 14.9, L_, EAVE), 0)
        with k.along(tuple(inn(B, ZRINYI, L, 9.0)), tuple(inn(B, ZRINYI, P, 9.0))) as L_:
            lv.poly_face(k, sbox(0, 14.9, L_, EAVE), 0)
        back = [tuple(inn(B, ZRINYI, P, 11.5)), tuple(inn(NADOR, A, depth, 11.0))]
        with k.along(tuple(inn(NADOR, A, depth, 11.0)), tuple(inn(NADOR, A, 0, 11.0))) as L_:
            lv.poly_face(k, Polygon([(0, 14.9), (L_, 14.9), (L_, EAVE - 0.1), (0, UP)]), 0)
        with k.along(tuple(inn(B, ZRINYI, P, 9.0)), back[0]) as L_:
            lv.poly_face(k, sbox(0, 14.9, L_, UP), 0)
        with k.along(*back) as L_:
            lv.poly_face(k, sbox(0, 14.9, L_, UP), 0)
        with k.along(tuple(inn(B, ZRINYI, P, 0.1)), tuple(inn(B, ZRINYI, P, 9.0))) as L_:
            lv.poly_face(k, Polygon([(0, EAVE - 0.2), (L_, EAVE - 0.2), (L_, UP), (depth - 0.1, UP)]), 0)


def build(k):
    materials(k)
    fronts(k)
    corner(k)
    roofs(k)


if __name__ == "__main__":
    s.write("danube_palace", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w24052098"], info={"name": "Duna Palota", "name_en": "Danube Palace", "year": 1897, "architect": "Freund Vilmos"})
