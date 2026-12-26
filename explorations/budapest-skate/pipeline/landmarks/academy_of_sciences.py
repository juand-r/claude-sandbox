"""Hungarian Academy of Sciences (Friedrich August Stuler, 1862-1865), at the Pest end of the Chain Bridge.

    python landmarks/academy_of_sciences.py             writes web/data/landmarks/academy_of_sciences.bin and .json

Frame: origin in the middle of the building, -y = Szechenyi Istvan ter (compass 171.2 degrees), -x = the Danube, z = 0 is 104.55 m above the sea.

Sources. Outline: OpenStreetMap r11772. Heights and axes: photograph 01 with a solved camera (15 points, error below 0.4 m): ledge of the ground floor 5.4, cornice of the
middle storey 18.5, cornice of the block 28.0, its railing 30.0; wings: ledges 5.4 and 11.9, cornice 18.7, railing 20.5 m. Middle block: five axes of 6 m, wings four axes of
3.5 m, long sides thirteen axes (photograph 04: 5 + 3 + 5, the middle three with statues). The heights in docs/landmarks.md (32.1 and 26 m) are too high for the wings.
Guessed: east side (like the Danube side), courtyard, roofs behind the railings.
"""
import math
import sys
from pathlib import Path

import shapely
from shapely.geometry import Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, round_  # noqa: E402
from shared_lipotvaros import balusters, corbels, gate_rim, hood, panel, plate2, poly_face, stamp, sweep, write  # noqa: E402

E, N, FRONT, GROUND = 470.75, 373.30, 171.2, 104.55

LW, LE, YW = -30.8, 33.1, -21.15                                      # front of the wings: west corner, east corner, y
MW, ME, YM = -14.8, 17.1, -29.3                                       # middle block
OUT = [(LW, YW), (MW, YW), (MW, YM), (ME, YM), (ME, YW), (LE, YW), (23.9, 29.3), (-33.1, 29.4)]
COURT = Polygon([(-14.3, 16.7), (-14.7, -1.4), (-7.1, -1.6), (-6.4, 2.2), (-3.2, 5.8), (1.3, 6.7), (6.0, 4.5), (7.8, 1.4), (8.1, -2.1), (14.9, -2.3), (11.7, 16.2)])
L1, L2, LC, LR = 5.4, 11.9, 18.7, 20.5                                # wings: ledges, cornice, railing
CAPS, M1, TOP, RAIL = 16.7, 18.5, 28.0, 30.0                          # block: top of the great columns, ledge above the inscription, cornice, railing


def materials(k):
    m = k.material
    m("wall", "#b2a994", 0.9, pattern="ashlar", size=(1.2, 0.46), color2="#8f8672", vary=0.1, line=0.012)
    m("rough", "#a9a08c", 0.93, pattern="bands", size=(1.3, 0.46), color2="#807764", vary=0.12, line=0.035)
    m("block", "#a5997f", 0.9, pattern="ashlar", size=(1.3, 0.5), color2="#81755f", vary=0.13, line=0.012)
    m("trim", "#b9b09c", 0.88, vary=0.1)
    m("column", "#a3987f", 0.85, vary=0.12)
    m("statue", "#c6b99b", 0.85, vary=0.12)
    m("plinth", "#a39a86", 0.93, pattern="ashlar", size=(1.4, 0.5), color2="#7d7565", vary=0.12, line=0.012)
    m("glass", "#262d33", 0.1, pattern="panes", size=(0.62, 0.95), color2="#4a3423", line=0.055, kind="window", lit=0.25)
    m("shade", "#3c382f", 0.95)
    m("door", "#5b3520", 0.5, pattern="planks", size=(0.45, 1.2), color2="#341c0f", vary=0.08, line=0.03)
    m("roof", "#5e5a57", 0.6, 0.2, pattern="seams", size=(0.65, 3.0), color2="#494644", vary=0.1, line=0.03)
    m("marble", "#b5846f", 0.5, vary=0.05)
    m("gold", "#d9b04e", 0.35, 0.85)
    m("plaster", "#bdb39c", 0.92, vary=0.06)
    m("step", "#b3aca0", 0.9, pattern="ashlar", size=(1.6, 0.6), color2="#918b7e", vary=0.1, line=0.01)
    m("paving", "#a19c91", 0.9, pattern="paving", size=(0.6, 0.6), color2="#837e74", vary=0.1, line=0.01)
    m("iron", "#2c4a42", 0.5, 0.4)
    m("lamp", "#ffe0a8", 0.4, kind="light", lit=0.9)


# ---- wings --------------------------------------------------------------------------------------------------------------------------------

def pair(k, z, w=0.98, h=2.75, gap=0.36):
    """Two round-arched windows side by side."""
    return [arched(s * (w + gap) / 2, z, w, h, n=5) for s in (-1, 1)]


def wing_bay(k, W, statue=False, top="wall"):
    """Axis of the wings: round-arched windows in three rows, the upper one in pairs."""
    g, m, t = arched(0, 0.95, 1.5, 2.8, n=6), arched(0, 6.5, 1.75, 3.95, n=7), pair(k, 13.15)
    with k.use("rough"):
        panel(k, W, L1 - 0.3, [g], 0.35, x=-W / 2)
    with k.use("wall"):
        panel(k, W, LC - 1.6 - L1, [m] + t, 0.38, x=-W / 2, z=L1)
    hood(k, g, 0.24, 0.08, "rough", foot=2.9)
    hood(k, m, 0.28, 0.12, "trim", foot=9.4)
    for o in t:
        hood(k, o, 0.15, 0.09, "trim", foot=15.3)
    if k.lod:
        return
    with k.use("trim"):
        k.box(W - 0.8, 0.12, 0.16, 0, -0.06, 9.4, bottom=True)
        k.box(2.3, 0.26, 0.18, 0, -0.13, 6.32, bottom=True)
        k.box(2.9, 0.26, 0.18, 0, -0.13, 12.98, bottom=True)
        k.box(0.3, 0.2, 2.2, 0, -0.1, 13.15); k.box(0.42, 0.28, 0.24, 0, -0.14, 15.2, bottom=True)
        for s in (-1, 1):                                            # small columns of the main window, panels
            k.box(0.24, 0.14, 2.9, s * 1.02, -0.07, 6.5)
    with k.use("shade"):
        for i in range(6):                                           # pierced panel below the sill
            poly_face(k, B(-0.8 + i * 0.28, 5.72, -0.64 + i * 0.28, 6.2), -0.015)


def flat_pillar(k):
    """Pilasters between two axes of the wings, both upper storeys."""
    with k.use("trim"):
        for z0, z1 in ((L1 + 0.15, 11.2), (L2 + 0.15, LC - 1.75)):
            k.box(0.55, 0.16, z1 - z0, 0, -0.08, z0, bottom=True)
            if k.lod == 0:
                k.box(0.72, 0.26, 0.42, 0, -0.13, z1 - 0.42, bottom=True)


CORN = [(0, 0), (0.1, 0.05), (0.1, 0.35), (0.2, 0.45), (0.25, 1.05), (0.85, 1.12), (0.85, 1.35), (1.0, 1.6), (0, 1.7)]


def crown(k, path, z, closed=False, step=0.85):
    """Main cornice with its row of long brackets, 1.7 m high."""
    with k.use("trim"):
        sweep(k, CORN if k.lod == 0 else [(0, 0), (0.25, 1.0), (0.95, 1.15), (1.0, 1.6), (0, 1.7)], path, closed, z)
        P = list(path) + ([path[0]] if closed else [])
        for a, b in zip(P[:-1], P[1:]):
            with k.along(a, b) as L, k.at(L / 2, -0.2):
                corbels(k, L - 0.3, z + 0.45, 0.66, 0.24, 0.52, step)


def band(k, path, z, closed=False, out=0.28):
    with k.use("trim"):
        sweep(k, [(0, -0.35), (out * 0.5, -0.22), (out, -0.15), (out, 0.0), (0, 0.08)], path, closed, z)


def rail(k, a, b, z, h, post):
    """Stone railing between two points, posts at the axes."""
    with k.along(a, b, z) as L, k.use("trim"):
        if k.lod < 2:
            stamp(k, balusters, round(L, 2), h, 0.5, 0.34, post, True)
        else:
            k.box(L, 0.3, h, L / 2, 0.1)


def standing(k, h, pose="robe", tris=260):
    with k.use("statue"):
        if k.lod == 2:
            return k.box(0.7, 0.5, h)
        k.statue(h, pose, tris=tris if k.lod == 0 else 50)


def wing_front(k, a, b, axes, statues=(), corner=(0.0, 0.0)):
    """A straight front of the wings with equal axes; corner: plain strips at both ends; statues: numbers of the axes with a statue on the right."""
    with k.along(a, b) as L:
        c0, c1 = corner
        W = (L - c0 - c1) / axes
        for i in range(axes):
            with k.at(c0 + (i + 0.5) * W):
                stamp(k, wing_bay, round(W, 3))
        for i in range(axes + 1):
            with k.at(min(max(c0 + i * W, 0.3), L - 0.3)):
                if i in statues:
                    with k.use("trim"):
                        k.box(1.05, 0.42, 1.3, 0, -0.21, L2)
                        k.box(1.05, 0.3, 11.2 - L1, 0, -0.15, L1)
                    with k.at(0, -0.24, L2 + 1.3):
                        stamp(k, standing, 2.75, ("robe", "standing")[i % 2])
                else:
                    stamp(k, flat_pillar)
        for x, w in ((c0 / 2, c0), (L - c1 / 2, c1)):
            if w:
                with k.at(x):
                    with k.use("rough"):
                        k.box(w, 0.12, L1 - 0.3, 0, -0.0)
                    with k.use("wall"):
                        panel(k, w, L1 - 0.3, (), x=-w / 2); panel(k, w, LC - 1.6 - L1, (), x=-w / 2, z=L1)


# ---- middle block -------------------------------------------------------------------------------------------------------------------------

def half_column(k, h, r=0.52):
    """Fluted three-quarter column of the middle storey with its ornate lower third."""
    if k.lod == 2:
        return k.box(2 * r, r, h, 0, -r / 2)
    n = 9 if k.lod == 0 else 5
    k.box(2.6 * r, 1.7 * r, 0.5, 0, -0.7 * r)
    k.lathe([(1.25 * r, 0.5), (1.25 * r, 0.65), (1.0 * r, 0.8), (1.08 * r, 2.2), (1.14 * r, 2.35), (0.98 * r, 2.45), (0.86 * r, h - 1.15), (0.92 * r, h - 1.1), (1.25 * r, h - 0.22)], n, a0=-180, a1=0, crease=30)
    k.box(2.7 * r, 1.8 * r, 0.22, 0, -0.75 * r, h - 0.22, bottom=True)
    if k.lod == 0:
        for i in range(5):                                           # leaves of the capital
            with k.at(yaw=-72 + 36 * i), k.at(0, -0.95 * r, h - 1.1):
                k.mesh([(-0.2 * r, 0, 0), (0.2 * r, 0, 0), (0.22 * r, -0.16, 0.62), (-0.22 * r, -0.16, 0.62), (0, -0.28, 0.8)], [[0, 1, 2], [0, 2, 3], [3, 2, 4]])


def block_bay(k, W, door):
    """Axis of the middle block: arch on the ground floor, great window with a round window in its head, pair of windows above."""
    gate = arched(0, 0.35 if door else 1.0, 2.5, 4.05 if door else 3.4, "door" if door else "window", n=10)
    great, t = arched(0, 7.0, 2.75, 6.6, n=12), pair(k, 20.4, 1.15, 3.6, 0.42)
    with k.use("block"):
        panel(k, W, L1 - 0.3, [gate], 0.7, x=-W / 2)
        panel(k, W, CAPS - L1, [great], 0.45, x=-W / 2, z=L1)
        panel(k, W, TOP - 1.7 - M1, t, 0.4, x=-W / 2, z=M1)
    hood(k, gate, 0.36, 0.12, "trim", foot=3.0)
    hood(k, great, 0.34, 0.16, "trim", foot=7.0)
    for o in t:
        hood(k, o, 0.17, 0.1, "trim", foot=23.2)
    if k.lod:
        return
    with k.use("trim"):
        k.box(3.3, 0.2, 0.2, 0, 0.3, 11.95, bottom=True)              # stone bars of the great window
        for s in (-0.5, 0.5):
            k.box(0.16, 0.18, 4.95, s, 0.32, 7.0)
        ring = round_(0, 12.75, 0.72, n=12)[0].difference(round_(0, 12.75, 0.52, n=12)[0])
        plate2(k, ring, 0.22, 0.42)
        k.box(3.5, 0.2, 0.18, 0, -0.1, 20.2, bottom=True); k.box(0.34, 0.24, 2.9, 0, -0.12, 20.4); k.box(0.48, 0.32, 0.28, 0, -0.16, 23.1, bottom=True)
        plate2(k, B(-1.6, 14.2, 1.6, 15.3).difference(B(-1.42, 14.38, 1.42, 15.12)), -0.1, 0)
        # garlands over the tablet and over the upper windows
        k.blobs([(x, -0.06, 15.95 + 0.12 * math.cos(4 * x), 0.34, 0.1, 0.26) for x in (-1.3, -0.65, 0, 0.65, 1.3)], 0.13, tris=70)
        k.blobs([(x, -0.05, 25.2 + 0.08 * math.cos(5 * x), 0.4, 0.09, 0.22) for x in (-1.2, -0.4, 0.4, 1.2)], 0.13, tris=50)
        for s in (-0.8, 0.8):
            k.box(1.2, 0.08, 0.9, s, -0.04, 19.05, bottom=True)
    with k.use("marble"):
        poly_face(k, B(-1.42, 14.38, 1.42, 15.12), -0.03)


def pier(k, corner=False):
    """Between two axes of the block: pair of great columns, above them pair of pilasters with a statue between."""
    with k.use("trim"):
        k.box(2.9, 1.05, 1.5, 0, -0.52, L1)
        if k.lod == 0:
            plate2(k, B(-0.8, L1 + 0.35, 0.8, L1 + 1.2).difference(B(-0.65, L1 + 0.5, 0.65, L1 + 1.05)), -1.1, -1.05)
    with k.use("column"):
        for s in (-1, 1):
            with k.at(s * 0.8, -0.05, L1 + 1.5):
                stamp(k, half_column, CAPS - L1 - 1.5)
    with k.use("trim"):
        k.box(2.75, 0.55, 0.75, 0, -0.27, M1)
        for s in (-1, 1):
            k.box(0.5, 0.35, TOP - 1.7 - M1 - 0.75, s * 0.95, -0.17, M1 + 0.75)
            if k.lod == 0:
                k.box(0.68, 0.45, 0.5, s * 0.95, -0.22, TOP - 2.2, bottom=True)
        k.box(0.95, 0.7, 2.1, 0, -0.35, M1)
        if k.lod == 0:
            plate2(k, round_(0, 25.0, 0.42, n=10)[0], -0.16, 0)
    with k.at(0, -0.38, M1 + 2.1):
        stamp(k, standing, 3.05, "robe", 260)


def middle_block(k):
    n, W = 5, 5.98
    cx = (MW + ME) / 2
    with k.at(cx, YM):
        for i in range(n):
            with k.at((i - 2) * W):
                stamp(k, block_bay, W, i in (1, 2, 3))
        for i in range(n + 1):
            with k.at((i - 2.5) * W):
                stamp(k, pier)
        end = ((ME - MW) - n * W) / 2
        for s in (-1, 1):
            with k.at(s * (n * W + end) / 2), k.use("block"):
                k.wall(end, TOP - 1.7, x=-end / 2)
        if k.lod == 0:
            with k.use("plinth"):
                for i in range(n + 1):
                    k.box(2.6, 0.5, 1.0, (i - 2.5) * W, -0.25)
        # balcony on the whole width
        half = (ME - MW) / 2 + 0.35
        with k.use("trim"):
            k.box(2 * half, 1.5, 0.4, 0, -0.75, L1 - 0.35, bottom=True)
            corbels(k, 2 * half - 0.6, L1 - 0.75, 0.4, 0.4, 1.1, 1.5)
        for i in range(n):
            with k.at((i - 2) * W - 1.45, -1.15, L1 + 0.05), k.use("trim"):
                stamp(k, balusters, 2.9, 1.35, 0.4, 0.3, 0.0, True)
        with k.use("gold"):
            if k.lod == 0:                                            # MAGYAR TUDOMANYOS AKADEMIA, the letters as small strokes
                for a, m in ((-7.3, 6), (-2.7, 10), (4.2, 8)):
                    for j in range(m):
                        x = a + j * 0.62
                        k.box(0.09, 0.05, 0.5, x, -0.24, 17.35); k.box(0.3, 0.05, 0.08, x + 0.16, -0.24, 17.77 if j % 2 else 17.35); k.box(0.09, 0.05, 0.5, x + 0.32, -0.24, 17.35)
    # sides of the block above the wings
    for a, b in (((ME, YM), (ME, -8.0)), ((MW, -8.0), (MW, YM))):
        with k.along(a, b) as L:
            with k.use("block"):
                k.wall(L, TOP - 1.7)
            inner = (0.0, 8.1) if a[0] > 0 else (L - 8.1, L)
            with k.use("trim"):
                for x in (inner[0] + 0.45, inner[1] - 0.45):
                    k.box(0.9, 0.25, CAPS - L1, x, -0.12, L1); k.box(0.9, 0.25, TOP - 1.7 - M1, x, -0.12, M1)
                if k.lod == 0:
                    plate2(k, B(inner[0] + 1.6, 7.5, inner[1] - 1.6, 15.6).difference(B(inner[0] + 1.85, 7.75, inner[1] - 1.85, 15.35)), -0.1, 0)
                    plate2(k, B(inner[0] + 1.6, 20.0, inner[1] - 1.6, 25.0).difference(B(inner[0] + 1.85, 20.25, inner[1] - 1.85, 24.75)), -0.1, 0)
    with k.use("block"):
        with k.along((ME, -8.0), (MW, -8.0)) as L:
            k.wall(L, TOP - 1.7, z=0)
    ring = [(MW, YM), (ME, YM), (ME, -8.0), (MW, -8.0)]
    band(k, [(MW, YW), (MW, YM), (ME, YM), (ME, YW)], L1)
    with k.use("trim"):                                               # beam with the inscription
        sweep(k, [(-0.05, 0), (0.1, 0), (0.1, 0.55), (0.22, 0.6), (0.18, 1.35), (0.6, 1.6), (0.7, 1.85), (0, 1.95)], [(MW, YW), (MW, YM), (ME, YM), (ME, YW)], False, CAPS)
    crown(k, ring, TOP - 1.7, True, 0.9)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        rail(k, a, b, TOP, RAIL - TOP, 5.98 if abs(a[1] - b[1]) < 1 else 5.3)
    with k.use("roof"):
        k.hip_roof(B(MW + 0.8, YM + 0.8, ME - 0.8, -8.8), 3.4, TOP + 0.2)
    with k.use("step"):                                               # steps before the three doors
        for i in (-1, 0, 1):
            with k.at(cx + i * W, YM - 0.9):
                k.stairs(3.0, 3, 0.12, 0.32)
        k.box(2.5 * W + 3, 0.9, 0.35, cx, YM - 0.4)


def lamp_post(k):
    """Green iron lamp with two arms, as along the river (photograph 04)."""
    with k.use("iron"):
        k.lathe([(0.28, 0), (0.22, 0.5), (0.1, 0.9), (0.08, 5.6), (0.14, 5.8), (0.05, 6.1), (0.1, 6.5), (0, 6.7)], 8, crease=30)
        for s in (-1, 1):
            k.tube([(0, 0, 5.6), (s * 0.6, 0, 5.95), (s * 1.1, 0, 5.7), (s * 1.1, 0, 5.3)], 0.035, 5)
            k.lathe([(0.34, 4.85), (0.32, 4.95), (0.05, 5.3)], 8, s * 1.1, 0, 0, crease=40)
    with k.use("lamp"):
        for s in (-1, 1):
            k.sphere(0.17, s * 1.1, 0, 4.82, 6)
    k.lamp(0, 0, 4.6, 24)


def build(k):
    materials(k)
    wing_front(k, (LW, YW), (MW, YW), 4, corner=(2.0, 0.0))
    wing_front(k, (ME, YW), (LE, YW), 4, corner=(0.0, 2.0))
    wing_front(k, (-33.1, 29.4), (LW, YW), 13, statues=(5, 6, 7, 8), corner=(2.0, 2.0))
    wing_front(k, (LE, YW), (23.9, 29.3), 13, statues=(5, 6, 7, 8), corner=(2.0, 2.0))
    middle_block(k)
    with k.along((23.9, 29.3), (-33.1, 29.4)) as L, k.use("plaster"):
        k.wall(L, LC)
    west, east = [(-33.1, 29.4), (LW, YW), (MW, YW)], [(ME, YW), (LE, YW), (23.9, 29.3)]
    for path in (west, east):
        band(k, path, L1); band(k, path, L2)
        crown(k, path, LC - 1.7)
        with k.use("plinth"):
            sweep(k, [(0.16, -1.0), (0.16, 0.7), (0, 0.8)], path, False)
        for a, b in zip(path[:-1], path[1:]):
            rail(k, a, b, LC, LR - LC, 3.5)
    with k.use("plinth"):
        sweep(k, [(0.16, -1.0), (0.16, 0.7), (0, 0.8)], [(MW, YW), (MW, YM), (ME, YM), (ME, YW)], False)
    for x, y, yaw in ((LW, YW, -45), (LE, YW, 45)):                   # corners: pair of statues, vase on the railing
        with k.at(x, y, yaw=yaw):
            with k.use("trim"):
                k.box(1.7, 0.9, 1.35, 0, 0.1, L2, bottom=True)
            for s in (-1, 1):
                with k.at(s * 0.45, -0.1, L2 + 1.35):
                    stamp(k, standing, 2.7, "robe")
        with k.use("trim"):
            k.lathe([(0.45, LR), (0.2, LR + 0.5), (0.28, LR + 1.0), (0.14, LR + 1.5), (0.12, LR + 2.2), (0.42, LR + 2.6), (0.4, LR + 2.75), (0, LR + 2.75)], 9 if k.lod == 0 else 5, x + (0.4 if x < 0 else -0.4), y + 0.4, crease=40)
    out = Polygon(OUT)
    with k.use("roof"):
        k.flat(out.buffer(-0.02, join_style="mitre").difference(COURT), LC + 0.05)
    roof(k, out)
    ring = list(shapely.geometry.polygon.orient(COURT, -1).exterior.coords)
    for a, b in zip(ring[:-1], ring[1:]):
        with k.along(a, b) as L:
            with k.use("plaster"):
                k.wall(L, LC + 0.12)
            if k.lod < 2 and L > 2.5:
                n = max(1, int(L / 3.6))
                with k.use("glass"):
                    for i in range(n):
                        for z, h in ((1.0, 2.4), (6.6, 3.2), (13.2, 2.4)):
                            poly_face(k, B((i + 0.5) * L / n - 0.7, z, (i + 0.5) * L / n + 0.7, z + h), -0.05, aux=k.rng.random())
    with k.use("paving"):
        k.flat(COURT, 0.05)
    for x in (-19.5, 22):
        with k.at(x, YM - 1.0):
            stamp(k, lamp_post)
    for i in range(6):
        k.flood((MW + ME) / 2 + (i - 2.5) * 5.98, YM - 1.3, L1 + 0.6, 26, (0, 1)); k.flood((MW + ME) / 2 + (i - 2.5) * 5.98, YM - 0.9, M1 + 0.4, 12, (0, 1))
    for x in (-27, -19, 21, 29):
        k.flood(x, YW - 5, 0.3, 45, (0, 1))
    for x in (-10, 1, 12):
        k.flood(x, YM - 9, 0.3, 50, (0, 1))
    for y in (-14, 0, 14, 26):
        k.flood(-38, y, 0.3, 55, (1, 0))
    for x in (-24, 1, 26):                                            # wide light on the whole front up to the railing (photo 09), from lamps on the square that are not drawn
        k.flood(x, YM - 36, 13, 620, (0, 1))
    for y in (-8, 18):
        k.flood(LW - 34, y, 12, 480, (1, 0))


def roof(k, out):
    """Low tiled roof with one slope to every side round the courtyard."""
    ring = out.buffer(-1.2, join_style="mitre").difference(COURT.buffer(0.8, join_style="mitre")).difference(B(MW - 0.3, -40, ME + 0.3, -7.7))
    top = ring.buffer(-4.4, join_style="mitre")
    z0, z1 = LC + 0.1, LC + 1.7
    v, f = [], []
    for g in shapely.constrained_delaunay_triangles(ring.difference(top)).geoms:
        c = list(shapely.geometry.polygon.orient(g).exterior.coords)[:3]
        f.append([len(v), len(v) + 1, len(v) + 2])
        v += [(x, y, z1 if top.distance(shapely.Point(x, y)) < 1e-3 else z0) for x, y in c]
    with k.use("roof"):
        k.mesh(v, f)
        for g in shapely.get_parts(top):
            k.flat(g, z1)


VIEWS = {"p01": ((-28.4, -108.5, 1.6), (0.7, -15.2, 22.6), 31.6), "p04": ((-52, -52, 2.0), (-28, -8, 11), 50), "air": ((-75, -85, 60), (0, -5, 8), 45), "walk": ((-8, -42, 1.7), (4, -28, 13), 75)}


def main(argv):
    write("academy_of_sciences", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["r11772"],
           info={"name": "Hungarian Academy of Sciences", "local": "Magyar Tudományos Akadémia", "year": 1865, "by": "Friedrich August Stüler"})


if __name__ == "__main__":
    main(sys.argv[1:])
