"""Theoretical Block of Semmelweis University at Nagyvarad ter, Laszlo Wagner, 1967 to 1978.

Origin: middle of the outline; the front looks to compass 29.0, x to the right of somebody who stands before it. z = 0 is 113.6 m.
Dimensions
  outline   OpenStreetMap: low building w82620322 (43.5 x 167.8 m, 8.8 m high), two round halls on its roof up to 12 m, tower w152856646 (45.9 x 13.4 m)
  height    88 m (Wikipedia); 24 floors counted on photograph 03, that is 3.3 m each above the low building
  look      photographs 01, 03, 09: narrow ends with thick white bands that turn round the corners and dark strips of windows, long sides with a grey curtain wall between white corner strips;
            07, 08: terrace of concrete with a flight of 14 steps between walls and a blank wall with the name
Guessed: the division of the low building (ribbon windows under a wide roof edge), the place of the terrace on the east side (the steps are on the map at 24..30, -36).

    python landmarks/sote_tower.py [preview picture.png]
"""
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview
from landmarks import shared_g11 as g
from landmarks.shared_g11 import box6, quad

X0, X1, Y0, Y1 = -10.5, 35.4, -23.1, -9.7                              # tower
LX0, LX1, LY = -35.5, 7.8, 83.9                                        # low building
BASE, LOW = 1.6, 8.8                                                   # floor of the terrace, roof of the low building
FLOOR, N = 3.3, 23
ROOF = LOW + FLOOR * N                                                 # 84.7
TOP = 88.0


def materials(k):
    k.material("white", "#b9bab4", rough=0.8, vary=0.06)
    k.material("panel", "#b3b4ae", rough=0.85, pattern="ashlar", size=(3.0, 3.3), color2="#94958f", vary=0.07, line=0.03)
    k.material("curtain", "#4e575b", rough=0.12, kind="window", pattern="panes", size=(1.5, 1.65), color2="#8f9592", line=0.10, vary=0.06, lit=0.5)
    k.material("spandrel", "#7c8483", rough=0.5, metal=0.1, pattern="planks", size=(1.5, 1.2), color2="#5f6766", vary=0.08, line=0.04)
    k.material("strip", "#262d31", rough=0.1, kind="window", pattern="panes", size=(1.6, 2.0), color2="#767a78", line=0.07, vary=0.05, lit=0.5)
    k.material("concrete", "#9a978f", rough=0.92, pattern="ashlar", size=(2.4, 2.4), color2="#7e7b74", vary=0.10, line=0.02)
    k.material("steps", "#a19e95", rough=0.92, pattern="ashlar", size=(1.8, 0.4), color2="#85827a", vary=0.09, line=0.012)
    k.material("roof", "#7d7d78", rough=0.95, vary=0.08)
    k.material("glass", "#2b3437", rough=0.08, kind="window", pattern="panes", size=(1.8, 2.8), color2="#6d7270", line=0.07, vary=0.05, lit=0.6)
    k.material("steel", "#8d9191", rough=0.5, metal=0.4, vary=0.04)
    k.material("rail", "#5d6262", rough=0.5, metal=0.3, pattern="lattice", size=(0.14, 0.95), line=0.02, vary=0.0)
    k.material("sign", "#3d6fd0", kind="light", lit=1.0)
    k.material("letters", "#d5d6d2", rough=0.6, vary=0.02)
    k.material("glow", "#fff0d2", kind="light", lit=0.9)


def long_side(k, L):
    """Curtain wall between two white strips; frame of the facade."""
    e = 1.6
    H = ROOF
    with k.use("panel"):
        quad(k, (0, 0, LOW), (e, 0, LOW), (e, 0, H), (0, 0, H)); quad(k, (L - e, 0, LOW), (L, 0, LOW), (L, 0, H), (L - e, 0, H))
    if k.lod == 2:
        with k.use("curtain"):
            quad(k, (e, 0, LOW), (L - e, 0, LOW), (L - e, 0, H), (e, 0, H), uv=[(0, 0), (L - 2 * e, 0), (L - 2 * e, H - LOW), (0, H - LOW)])
        return
    y = 0.25
    for i in range(N):
        z = LOW + i * FLOOR
        with k.use("spandrel"):
            quad(k, (e, y, z), (L - e, y, z), (L - e, y, z + 1.2), (e, y, z + 1.2))
        with k.use("curtain"):
            w = (L - 2 * e) / 7
            for j in range(7) if k.lod == 0 else (0,):
                a, b = (e + j * w, e + (j + 1) * w) if k.lod == 0 else (e, L - e)
                quad(k, (a, y, z + 1.2), (b, y, z + 1.2), (b, y, z + FLOOR), (a, y, z + FLOOR), uv=[(0, 0), (b - a, 0), (b - a, 2.1), (0, 2.1)])
    with k.use("white"):
        n = 28 if k.lod == 0 else 7                                     # upright ribs
        for x in np.linspace(e, L - e, n + 1):
            box6(k, x - 0.07, x + 0.07, 0.0, y, LOW, H, bottom=False)
        quad(k, (e, y, H - 0.01), (L - e, y, H - 0.01), (L - e, 0.0, H - 0.01), (e, 0.0, H - 0.01))


def short_side(k, L):
    """Narrow end: white bands that stand out, dark strips between them."""
    if k.lod == 2:
        with k.use("strip"):
            quad(k, (0, 0, LOW), (L, 0, LOW), (L, 0, ROOF), (0, 0, ROOF))
        with k.use("white"):
            for i in range(0, N, 2):
                z = LOW + i * FLOOR
                quad(k, (-0.3, -0.4, z), (L + 0.3, -0.4, z), (L + 0.3, -0.4, z + 3.0), (-0.3, -0.4, z + 3.0))
        return
    with k.use("strip"):
        for i in range(N):
            z = LOW + i * FLOOR + 1.45
            quad(k, (0, 0, z), (L, 0, z), (L, 0, z + FLOOR - 1.45), (0, 0, z + FLOOR - 1.45), uv=[(0, 0), (L, 0), (L, 1.85), (0, 1.85)])
    with k.use("white"):
        for i in range(N + 1):
            z = LOW + i * FLOOR
            box6(k, -0.75, L + 0.75, -0.75, 0.9, z, z + (1.45 if i < N else 1.6))
            if k.lod == 0 and i < N:
                for x in (L / 3, 2 * L / 3):
                    box6(k, x - 0.2, x + 0.2, -0.05, 0.2, z + 1.45, z + FLOOR)


def tower(k):
    c = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    for i in range(4):
        with k.along(c[i], c[(i + 1) % 4]) as L:
            (long_side if i % 2 == 0 else short_side)(k, L)
    with k.use("concrete"):                                              # foot
        k.prism(sbox(X0, Y0, X1, Y1), -1.5, LOW, top=False)
    with k.use("roof"):
        k.flat(sbox(X0 - 0.7, Y0, X1 + 0.7, Y1), ROOF)
    with k.use("panel"):
        k.box(30, 7.5, TOP - ROOF, (X0 + X1) / 2, (Y0 + Y1) / 2, ROOF)
        for y in (Y0 + 0.1, Y1 - 0.1):
            k.box(X1 - X0, 0.25, 1.1, (X0 + X1) / 2, y, ROOF)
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
            x = X0 + 5.5
            for w in (9, 7):
                for j in range(w):
                    k.box(1.2, 0.2, 1.7, x, y, ROOF + 1.25)
                    if k.lod == 0 and j % 3 == 1:
                        k.box(0.5, 0.2, 0.7, x + 0.35, y, ROOF + 2.95)
                    x += 2.0
                x += 2.4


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
    for i in range(n):
        a, b = i * p, (i + 1) * p
        if any(u <= (a + b) / 2 <= v for u, v in blank):
            with k.use("concrete"):
                quad(k, (a, 0, BASE + 0.4), (b, 0, BASE + 0.4), (b, 0, 7.4), (a, 0, 7.4))
            continue
        with k.use("glass"):
            quad(k, (a, 0.3, BASE + 0.4), (b, 0.3, BASE + 0.4), (b, 0.3, 7.4), (a, 0.3, 7.4), uv=[(0, 0), (p, 0), (p, 5.4), (0, 5.4)])
        with k.use("concrete"):
            box6(k, a - 0.25, a + 0.25, -0.12, 0.3, BASE + 0.4, 7.4)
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
            with k.at(31.6, -29.5, 0):
                for row, (z, h, words) in enumerate(((4.6, 0.75, (10, 7)), (3.5, 0.5, (9, 4, 8, 4)))):
                    pitch = h * 0.82
                    x = -(sum(words) + 1.2 * (len(words) - 1)) * pitch / 2
                    for w in words:
                        for _ in range(w):
                            box6(k, x, x + pitch * 0.7, -0.06, 0.0, z, z + h); x += pitch
                        x += 1.2 * pitch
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
