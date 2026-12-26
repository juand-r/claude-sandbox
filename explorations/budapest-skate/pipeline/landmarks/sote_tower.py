"""Theoretical Block of Semmelweis University at Nagyvarad ter, Laszlo Wagner, 1967 to 1978.

Origin: middle of the outline; the front looks to compass 29.0, x to the right of somebody who stands before it. z = 0 is 113.6 m.
Dimensions
  outline   OpenStreetMap: low building w82620322 (43.5 x 167.8 m, 8.8 m high), two round halls on its roof up to 12 m, tower w152856646 (45.9 x 13.4 m)
  height    88 m (Wikipedia); 24 floors counted on photograph 03, that is 3.3 m each above the low building
  look      photographs 01, 03, 09: white walls round the corners (14 percent of the long side), on the narrow ends a ribbon of windows on every
            floor with a dark slot that turns round the corner, between them on the long sides an olive curtain wall with 37 white ribs;
            07, 08: terrace of concrete with a flight of 14 steps between walls and a blank wall with the name
Guessed: the division of the low building (ribbon windows under a wide roof edge), the place of the terrace on the east side (the steps are on the map at 24..30, -36).

    python landmarks/sote_tower.py [preview picture.png]
"""
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Point, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview
from landmarks import shared_g11 as g
from landmarks.shared_5 import sign
from landmarks.shared_g11 import box6, layered, quad

X0, X1, Y0, Y1 = -10.5, 35.4, -23.1, -9.7                              # tower
LX0, LX1, LY = -35.5, 7.8, 83.9                                        # low building
BASE, LOW = 1.6, 8.8                                                   # floor of the terrace, roof of the low building
FLOOR, N = 3.3, 23
ROOF = LOW + FLOOR * N                                                 # 84.7
TOP = 88.0


def materials(k):
    k.material("white", "#bcbdb7", rough=0.8, vary=0.06)
    k.material("panel", "#bcbebb", rough=0.85, pattern="ashlar", size=(6.3, 1.65), color2="#9da09c", vary=0.05, line=0.02)
    k.material("curtain", "#59646a", rough=0.12, kind="window", pattern="panes", size=(0.925, 1.85), color2="#8f8f86", line=0.10, vary=0.06, lit=0.5)
    k.material("spandrel", "#8f8b78", rough=0.5, metal=0.1, pattern="planks", size=(0.925, 1.45), color2="#77745f", vary=0.08, line=0.04)
    k.material("strip", "#4d5863", rough=0.1, kind="window", pattern="panes", size=(0.9, 2.0), color2="#767a78", line=0.07, vary=0.05, lit=0.5)
    k.material("concrete", "#9a978f", rough=0.92, pattern="ashlar", size=(2.4, 2.4), color2="#7e7b74", vary=0.10, line=0.02)
    k.material("steps", "#a19e95", rough=0.92, pattern="ashlar", size=(1.8, 0.4), color2="#85827a", vary=0.09, line=0.012)
    k.material("roof", "#7d7d78", rough=0.95, vary=0.08)
    k.material("glass", "#2b3437", rough=0.08, kind="window", pattern="panes", size=(1.8, 2.8), color2="#6d7270", line=0.07, vary=0.05, lit=0.6)
    k.material("steel", "#8d9191", rough=0.5, metal=0.4, vary=0.04)
    k.material("rail", "#5d6262", rough=0.5, metal=0.3, pattern="lattice", size=(0.14, 0.95), line=0.02, vary=0.0)
    k.material("sign", "#3d6fd0", kind="light", lit=1.0)
    k.material("letters", "#d5d6d2", rough=0.6, vary=0.02)
    k.material("glow", "#fff0d2", kind="light", lit=0.9)


def slot(i):
    """Heights of the dark slot of floor i: it runs from the windows of the narrow side round the corners (photograph 01)."""
    z = LOW + i * FLOOR
    return z + 2.1, z + 2.55


def pane(k, x0, x1, y, z0, z1):
    """Glass of one room; its own number decides whether it is lit at night."""
    w, h = x1 - x0, z1 - z0
    k.mesh([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [[0, 1, 2], [0, 2, 3]], uv=[(0, 0), (w, 0), (w, h), (0, h)], aux=k.rng.random())


def slots(k, x0, x1):
    if k.lod == 2:
        return
    with k.use("strip"):
        for i in range(N - 1):
            z0, z1 = slot(i)
            quad(k, (x0, -0.03, z0), (x1, -0.03, z0), (x1, -0.03, z1), (x0, -0.03, z1))


def long_side(k, L):
    """Curtain wall with fine ribs between two broad white walls; frame of the facade."""
    e = 6.3
    H = ROOF
    for x0, x1, s0, s1 in ((0, e, -0.03, 1.0), (L - e, L, L - 1.0, L + 0.03)):
        layered(k, [(x0, x1, LOW, H, "panel")])
        slots(k, s0, s1)
    if k.lod == 2:
        with k.use("curtain"):
            w, h = (L - 2 * e) / 3, (H - LOW) / 8
            for i in range(24):                                        # pieces that are lit one by one at night
                pane(k, e + i % 3 * w, e + (i % 3 + 1) * w, 0, LOW + i // 3 * h, LOW + (i // 3 + 1) * h)
        with k.use("spandrel"):
            for i in range(0, N, 2):                                   # every second floor, twice as high
                z = LOW + i * FLOOR
                quad(k, (e, -0.05, z), (L - e, -0.05, z), (L - e, -0.05, z + 2.9), (e, -0.05, z + 2.9))
        return
    y = 0.25
    for i in range(N):
        z = LOW + i * FLOOR
        with k.use("spandrel"):
            quad(k, (e, y, z), (L - e, y, z), (L - e, y, z + 1.45), (e, y, z + 1.45))
        with k.use("curtain"):
            m = 9 if k.lod == 0 else 3
            w = (L - 2 * e) / m
            for j in range(m):
                pane(k, e + j * w, e + (j + 1) * w, y, z + 1.45, z + FLOOR)
    with k.use("white"):
        n = 36 if k.lod == 0 else 18                                    # upright ribs, about 37 counted on photograph 01
        r = 0.08 if k.lod == 0 else 0.13
        for x in np.linspace(e, L - e, n + 1):
            box6(k, x - r, x + r, -0.05, y, LOW, H, bottom=False)
        quad(k, (e, y, H - 0.01), (L - e, y, H - 0.01), (L - e, 0.0, H - 0.01), (e, 0.0, H - 0.01))


def short_side(k, L):
    """Narrow end: white wall, on every floor a ribbon of windows over the middle and a slot from it to both corners."""
    a, b = 0.16 * L, 0.84 * L
    ops = [(sbox(a, LOW + i * FLOOR + 0.95, b, LOW + i * FLOOR + 2.55), "window") for i in range(N)]
    layered(k, [(0, L, LOW, ROOF, "panel")], ops, depth=0.25, glass="strip", reveal="panel")
    slots(k, -0.03, a); slots(k, b, L + 0.03)


def tower(k):
    c = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    for i in range(4):
        with k.along(c[i], c[(i + 1) % 4]) as L:
            (long_side if i % 2 == 0 else short_side)(k, L)
    with k.use("concrete"):                                              # foot
        k.prism(sbox(X0, Y0, X1, Y1), -1.5, LOW, top=False)
    with k.use("roof"):
        k.flat(sbox(X0, Y0, X1, Y1), ROOF)
    with k.use("panel"):
        k.box(30, 7.5, TOP - ROOF, (X0 + X1) / 2, (Y0 + Y1) / 2, ROOF)
        for y in (Y0 + 0.1, Y1 - 0.1):
            k.box(X1 - X0, 0.25, 1.1, (X0 + X1) / 2, y, ROOF)
        for x in (X0 + 0.125, X1 - 0.125):
            k.box(0.25, Y1 - Y0 - 0.2, 1.1, x, (Y0 + Y1) / 2, ROOF)
    if k.lod < 2:
        with k.use("steel"), k.nocollide():
            for x, h in ((-4, 8), (2, 5), (9, 11), (14, 6), (21, 9), (27, 5)):
                k.cylinder(0.09, h, x, (Y0 + Y1) / 2, TOP, n=4)
                if k.lod == 0:
                    k.box(0.25, 0.12, 1.6, x + 0.3, (Y0 + Y1) / 2, TOP + h * 0.55); k.box(0.25, 0.12, 1.6, x - 0.3, (Y0 + Y1) / 2, TOP + h * 0.4)
    with k.use("sign"), k.nocollide():                                   # name on the roof as a row of blue letters
        for y, s in ((Y0 - 0.1, 1), (Y1 + 0.1, -1)):
            if k.lod == 2:
                k.box(30, 0.2, 1.5, (X0 + X1) / 2, y, ROOF + 1.2)
                continue
            with k.at((X0 + X1) / 2, y, 0, yaw=0 if s > 0 else 180):
                sign(k, "SEMMELWEIS EGYETEM", 1.9, 0.12, z=ROOF + 1.25)
                for x in (-19.5, 19.5):                                 # round badge at both ends
                    with k.at(x, 0, ROOF + 2.3), k.use("letters"):
                        g.flat_shape(k, Point(0, 0).buffer(1.35, 5), -0.05)


def low_side(k, L, blank=()):
    """Side of the low building: concrete foot, tall glass, wide roof edge with a ribbon of windows below it."""
    if k.lod == 2:
        for a, b, m in ((-1.5, 2.0, "concrete"), (2.0, 7.0, "glass"), (7.0, LOW, "concrete")):
            with k.use(m):
                quad(k, (0, 0, a), (L, 0, a), (L, 0, b), (0, 0, b))
        return
    n = max(1, round(L / 6.0))
    p = L / n
    with k.use("concrete"):
        quad(k, (0, 0, -1.5), (L, 0, -1.5), (L, 0, BASE + 0.4), (0, 0, BASE + 0.4))
        box6(k, -0.9, L + 0.9, -0.9, 0.3, 7.4, LOW + 0.25)
    closed = [any(u <= (i + 0.5) * p <= v for u, v in blank) for i in range(n)]
    for i in range(n):
        a, b = i * p, (i + 1) * p
        if closed[i]:
            with k.use("concrete"):
                quad(k, (a, 0, BASE + 0.4), (b, 0, BASE + 0.4), (b, 0, 7.4), (a, 0, 7.4))
            continue
        with k.use("glass"):
            quad(k, (a, 0.3, BASE + 0.4), (b, 0.3, BASE + 0.4), (b, 0.3, 7.4), (a, 0.3, 7.4), uv=[(0, 0), (p, 0), (p, 5.4), (0, 5.4)])
        with k.use("concrete"):
            for x in (a, b) if i == n - 1 or closed[i + 1] else (a,):
                box6(k, x - 0.25, x + 0.25, -0.12, 0.3, BASE + 0.4, 7.4)
            if k.lod == 0:
                box6(k, a, b, 0.0, 0.3, 4.6, 5.3)
    with k.use("concrete"):
        quad(k, (0, 0, BASE + 0.4), (L, 0, BASE + 0.4), (L, 0.3, BASE + 0.4), (0, 0.3, BASE + 0.4))


def low(k):
    c = [(LX0, -LY), (LX1, -LY), (LX1, LY), (LX0, LY)]
    blanks = [((15, 43),), (), ((0, 14),), ()]
    for i in range(4):
        with k.along(c[i], c[(i + 1) % 4]) as L:
            low_side(k, L, blanks[i])
    with k.use("roof"):
        k.flat(sbox(LX0 - 0.6, -LY - 0.6, LX1 + 0.6, LY + 0.6), LOW + 0.2)
    for y in (59.1, 23.5):                                               # round lecture halls
        with k.use("panel"):
            k.lathe([(10.95, LOW), (10.95, 12.0), (0, 12.6)], 28 if k.lod == 0 else 12, -12.6, y)
    if k.lod == 0:
        with k.use("panel"):
            for x, y, w, d in ((-25, -40, 7, 12), (-8, -52, 5, 8), (-26, -8, 6, 6)):
                k.box(w, d, 2.2, x, y, LOW)


def terrace(k):
    """Raised terrace on the east side of the low building and round the foot of the tower, with stairs, walls and planters."""
    if k.lod == 2:
        with k.use("concrete"):
            k.prism(sbox(LX1, -62, 24, -23.2), -1.0, BASE); k.prism(sbox(LX1, -9.6, 24, 60), -1.0, BASE)
        return
    with k.use("concrete"):
        for a, b in ((-62.0, -23.2), (-9.6, 60.0)):
            k.prism(sbox(LX1, a, 24.0, b), -1.0, BASE)
    gaps = [(-44.0, -32.0), (6.0, 18.0), (38.0, 50.0)]
    with k.use("steps"):
        for a, b in gaps:
            with k.at(24.0, (a + b) / 2, 0, yaw=90):
                n = 11
                for i in range(n):
                    box6(k, -(b - a) / 2, (b - a) / 2, -(i + 1) * 0.36, -i * 0.36, -0.6, BASE * (1 - (i + 1) / (n + 1)), bottom=False)
    walls = [(-62.0, -44.0), (-32.0, -23.2), (-9.6, 6.0), (18.0, 38.0), (50.0, 60.0)]
    with k.use("concrete"):
        for a, b in walls:
            box6(k, 23.55, 24.0, a, b, BASE, BASE + 0.55)                 # parapet: a long ledge
        for a, b in gaps:
            for y in (a, b):
                box6(k, 24.0, 28.3, y - 0.22, y + 0.22, -0.6, BASE + 0.55)
        for x, y, w, d in ((15.5, -52, 5, 9), (15.5, 28, 5, 12), (15.5, 54, 5, 6)):
            k.box(w, d, 0.55, x, y, BASE)
        box6(k, 25.5, 37.8, -29.5, -26.0, -1.0, 6.2); box6(k, 24.8, 38.5, -30.2, -25.4, -1.0, 1.1)   # blank wall with the name, photograph 08
    if k.lod == 0:
        with k.use("letters"), k.nocollide():
            sign(k, "SEMMELWEIS EGYETEM", 0.8, 0.06, 31.6, 4.5, -29.5, squeeze=0.85)
            sign(k, "Nagyv\u00e1rad t\u00e9ri Elm\u00e9leti T\u00f6mb", 0.55, 0.06, 31.6, 3.4, -29.5, squeeze=0.85)
        for a, b in gaps:
            with k.use("steel"):
                k.tube([(23.9, (a + b) / 2, BASE + 0.95), (28.1, (a + b) / 2, 0.98)], 0.035, 6)
            for x, z in ((24.0, BASE), (26.0, BASE / 2), (28.0, 0.0)):
                with k.use("steel"):
                    k.cylinder(0.03, 0.97, x, (a + b) / 2, z, n=5)
        for y in (-38.0, 12.0, 44.0):
            k.lamp(LX1 + 1.0, y, 6.8, 12)


def build(k):
    materials(k)
    tower(k); low(k); terrace(k)


def main():
    e, n, front, ground = g.ground_of("sote_tower")
    g.export("sote_tower", build, e=e, n=n, front=front, ground=ground, replaces=["w681986337"], solid_level=0, rays=(64, 32, 24), pads=[([(LX0 - 1, -LY - 1), (39.5, -LY - 1), (39.5, 63.0), (LX1 + 1, LY + 1), (LX0 - 1, LY + 1)], 0.0)],
             info={"name": "Semmelweis University, Theoretical Block", "year": 1978, "architect": "Laszlo Wagner"})


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        main()
