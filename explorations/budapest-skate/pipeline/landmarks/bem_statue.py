"""Statue of General Bem, 1934 by Janos Istok.              run: python landmarks/bem_statue.py

Frame: origin = middle of the pedestal, front looks east to the river, z = 0 at 104.4 m above the sea.
Looked up: figure 4.5 m (docs/landmarks.md). Measured on photograph 01 with the figure as scale: pedestal 7.1 m high, its block 2.4 to 2.65 m wide, base 3.85 m. The arm points forwards and a little
up (photograph 04 from the side). Texts from photographs 01 and 02. Guessed: length of the hedges, depth of the flower bed, the back of the pedestal, texts of the sides are left out.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_lipotvaros import quads  # noqa: E402
from shared_5 import sign  # noqa: E402
from shared_14 import place  # noqa: E402

TOP = 7.1                                                            # under his boots
SIZE = 4.5 / 1.92                                                    # figure drawn as a man of 1.92 m with his hat


def materials(k):
    k.material("stone", "#b5b1a7", vary=0.1, rough=0.85)
    k.material("joint", "#b5b1a7", pattern="ashlar", size=(1.35, 0.8), line=0.008, color2="#8d897f", vary=0.1, rough=0.85)
    k.material("letters", "#77736a", rough=0.9)
    k.material("bronze", "#5f7168", vary=0.3, rough=0.55, metal=0.45)
    k.material("hedge", "#4c5a35", vary=0.5, rough=1.0)
    k.material("bed", "#6a6540", vary=0.5, rough=1.0)
    k.material("kerb", "#a09b90", pattern="ashlar", size=(1.2, 0.5), line=0.01, color2="#76726a", vary=0.14, rough=0.92)


def slab(k, low, high, z0, z1, mat="stone", top=True):
    """Square block that tapers from half width `low` to `high`."""
    q = [(-low, -low), (low, -low), (low, low), (-low, low)]
    with k.use(mat):
        k.frustum(q, z1 - z0, high / low, z0, top=top)


def bem(k):
    """The general: high hat with brim and feather, beard, long open coat blown to his right, right hand on the breast, left arm pointing, sabre."""
    arm = np.array([0.36, -0.86, 0.36]); arm /= np.linalg.norm(arm)
    s = np.array([0.2, -0.02, 1.4])
    p = lambda t: tuple(s + arm * t)
    c = [
        (0, -0.02, 1.64, 0.092, 0.11, 0.13), (0, -0.125, 1.62, 0.022, 0.035, 0.035), (0, -0.085, 1.535, 0.075, 0.07, 0.07),         # head, nose, beard
        ("cap", -0.09, 0.03, 1.45, 0.09, 0.03, 1.46, 0.075, 0.075), ("cap", -0.21, 0.0, 1.375, 0.19, 0.0, 1.4, 0.1, 0.105),              # collar, shoulders
        (0, 0, 1.24, 0.22, 0.155, 0.22), (0.01, 0.01, 1.02, 0.18, 0.145, 0.22),                                                  # chest, waist
        ("cap", -0.03, 0.05, 0.92, -0.15, 0.1, 0.32, 0.16, 0.15), ("cap", 0.06, 0.02, 0.92, 0.13, 0.03, 0.3, 0.165, 0.175),               # skirts of the coat, down to the calves
        ("cap", -0.13, -0.03, 0.9, -0.33, 0.02, 0.26, 0.07, 0.05), ("cap", -0.33, 0.02, 0.26, -0.22, 0.12, 0.2, 0.05, 0.05), ("cap", 0.02, -0.12, 1.0, 0.0, -0.14, 0.27, 0.05, 0.045),
        ("cap", 0.13, -0.08, 0.95, 0.12, -0.13, 0.26, 0.035, 0.04), ("cap", 0.19, -0.02, 0.95, 0.27, -0.06, 0.26, 0.05, 0.05), ("cap", 0.1, 0.15, 0.9, 0.2, 0.2, 0.26, 0.08, 0.07), ("cap", -0.08, 0.14, 0.9, -0.12, 0.22, 0.26, 0.08, 0.07),
        ("cap", -0.08, -0.06, 0.7, -0.1, -0.12, 0.06, 0.09, 0.07), ("cap", 0.17, 0.0, 0.4, 0.2, 0.0, 0.06, 0.08, 0.07),                 # boots
        (-0.1, -0.2, 0.045, 0.06, 0.14, 0.05), (0.21, -0.08, 0.045, 0.06, 0.14, 0.05),
        ("cap", *s, *p(0.36), 0.105, 0.088), ("cap", *p(0.36), *p(0.68), 0.088, 0.066), ("cap", *p(0.66), *p(0.7), 0.078, 0.076),            # arm with its cuff, fist, finger
        (*p(0.79), 0.055, 0.075, 0.055), ("cap", *p(0.8), *p(0.99), 0.026, 0.02),
        ("cap", -0.24, 0.0, 1.36, -0.34, -0.06, 1.1, 0.1, 0.085), ("cap", -0.34, -0.06, 1.1, -0.1, -0.2, 1.2, 0.082, 0.065), (-0.03, -0.2, 1.22, 0.065, 0.045, 0.05),
        ("cap", -0.08, -0.13, 1.42, 0.03, -0.17, 1.02, 0.03, 0.03), ("cap", 0.11, -0.1, 1.42, 0.07, -0.16, 1.05, 0.03, 0.03),            # edges of the open coat
    ]
    with k.at(0, 0, TOP + 0.12, scale=SIZE), k.use("bronze"):
        k.blobs(c, res=0.024, smooth=0.35, tris=6500)
        n = (18, 9, 5)[k.lod]
        with k.at(0, 0.0, 1.74, pitch=-7 if k.lod < 2 else 0):
            k.lathe([(0.0, -0.03), (0.1, -0.03), (0.2, 0.01), (0.2, 0.03), (0.125, 0.025), (0.118, 0.1), (0.1, 0.16), (0.0, 0.18)], n, crease=40)
        if k.lod < 2:
            k.tube([(0.03, -0.11, 1.77), (0.03, -0.11, 1.9), (0.03, -0.08, 1.98)], [0.024, 0.032, 0.008], 5)
            k.tube([(0.24, 0.06, 1.0), (0.3, 0.14, 0.62), (0.34, 0.26, 0.22)], [0.022, 0.02, 0.014], 5)
            k.tube([(0.24, 0.06, 1.0), (0.25, 0.01, 1.12), (0.22, -0.03, 1.03)], 0.015, 4)
    with k.use("bronze"):
        k.box(1.35, 1.25, 0.14, 0, 0.0, TOP)


def pedestal(k):
    slab(k, 3.0, 3.0, -0.6, 0.3); slab(k, 2.55, 2.55, 0.3, 0.6)
    with k.use("stone"):
        k.box(3.85, 3.6, 2.0, 0, 0, 0.6)
    slab(k, 1.55, 1.52, 2.6, 2.95)
    slab(k, 1.33, 1.2, 2.95, 6.45, "joint")
    slab(k, 1.02, 1.0, 6.45, TOP)
    if k.lod < 2:                                                      # battle scene in front, between two plain blocks
        with k.use("stone"):
            for s in (-1, 1):
                k.box(0.75, 0.2, 2.0, s * 1.55, -1.88, 0.6)
            if k.lod == 0:
                with k.nocollide():
                    men = []
                    for x, lean, h in ((-0.95, 0.3, 1.0), (-0.55, 0.5, 0.8), (-0.1, 0.35, 1.1), (0.35, 0.55, 0.75), (0.75, 0.3, 1.0)):
                        hip, neck = (x, -1.79, 0.85 + 0.5 * h), (x + lean * 0.5, -1.81, 0.85 + 1.05 * h)
                        men += [("cap", *hip, *neck, 0.09, 0.12), (neck[0] + lean * 0.14, -1.83, neck[2] + 0.17, 0.07, 0.07, 0.09),
                                ("cap", *hip, x + 0.28, -1.83, 0.85 + 0.3 * h, 0.075, 0.06), ("cap", x + 0.28, -1.83, 0.85 + 0.3 * h, x + 0.22, -1.8, 0.7, 0.055, 0.04),
                                ("cap", *hip, x - 0.2, -1.8, 0.68, 0.075, 0.045), ("cap", *neck, neck[0] + 0.3, -1.85, neck[2] - 0.12, 0.05, 0.035),
                                ("cap", x - 0.1, -1.84, neck[2] - 0.25, x + 0.95, -1.84, neck[2] + 0.05, 0.022, 0.018)]
                    k.blobs(men, res=0.045, tris=2200)
    with k.use("letters"):
        front = lambda z: -(1.33 + (1.2 - 1.33) * (z - 2.95) / 3.5) - 0.012
        sign(k, "BEM APÓ", 0.26, 0.03, 0, 6.65, -1.01)
        if k.lod == 0:
            for text, h, z in (("PISKI", 0.22, 5.3), ("CSATA 1849", 0.07, 5.12), ("A HIDAT VISSZAFOGLALOM", 0.095, 4.8), ("VAGY ELESEM", 0.095, 4.62), ("ELŐRE MAGYAR!", 0.095, 4.3), ("HA NINCS HÍD NINCS HAZA", 0.095, 4.12)):
                sign(k, text, h, 0.012, 0, z, front(z))


def garden(k):
    """Hedges left and right, low border of the flower bed, memorial plate."""
    with k.use("hedge"):
        for x, y, w, d, h in ((6.3, 0.4, 5.4, 1.3, 1.75), (-6.0, 0.4, 4.8, 1.3, 1.6), (-7.0, -2.0, 4.6, 1.8, 1.05)):
            if k.lod == 2:
                k.box(w, d, h + 0.3, x, y, -0.3)
                continue
            nx, ny = max(2, round(w / (0.5 if k.lod == 0 else 1.2))), max(2, round(d / (0.5 if k.lod == 0 else 0.9)))      # clipped, but not smooth: every corner moves a little
            g = [[(x - w / 2 + w * i / nx, y - d / 2 + d * j / ny, h) for j in range(ny + 1)] for i in range(nx + 1)]
            jit = lambda p, a: tuple(np.array(p) + a * (k.rng.random(3) - 0.5))
            top = [[jit((u + 0.1 * (x - u) / w, v + 0.14 * (y - v) / d, t), 0.12) for u, v, t in row] for row in g]
            rim = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
            mid = {q: jit((g[q[0]][q[1]][0], g[q[0]][q[1]][1], h * 0.5), 0.16) for q in rim}
            f = [[top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]] for i in range(nx) for j in range(ny)]
            for q, r in zip(rim, rim[1:] + rim[:1]):
                a, b = g[q[0]][q[1]], g[r[0]][r[1]]
                f += [[(a[0], a[1], -0.3), (b[0], b[1], -0.3), mid[r], mid[q]], [mid[q], mid[r], top[r[0]][r[1]], top[q[0]][q[1]]]]
            quads(k, f)
    with k.use("kerb"):
        k.box(19.0, 0.42, 0.95, 0, -4.9, -0.5)
        for s in (-1, 1):
            k.box(0.42, 4.0, 0.95, s * 9.29, -2.69, -0.5)
    with k.use("bed"):
        k.flat(box(-9.08, -4.7, 9.08, -3.0), 0.26)
    with k.use("stone"):
        k.prism([(5.6, -4.35), (7.7, -4.35), (7.5, -3.4), (5.8, -3.4)], 0.1, 0.32)
        P = [(5.7, -4.2, 0.32), (7.6, -4.2, 0.32), (7.4, -3.5, 0.95), (5.9, -3.5, 0.95)]
        k.face(P); k.face([P[1], (7.4, -3.5, 0.32), P[2]]); k.face([(5.9, -3.5, 0.32), P[0], P[3]]); k.face([(7.4, -3.5, 0.32), (5.9, -3.5, 0.32), P[3], P[2]])


def build(k):
    materials(k)
    pedestal(k)
    bem(k)
    garden(k)
    for x, y in ((-3.6, -4.3), (3.6, -4.3)):
        k.flood(x, y, 0.5, 60, aim=(-x, -y))
    k.flood(0, 5.0, 0.5, 35, aim=(0, -1))


if __name__ == "__main__":
    light_weight()
    export("bem_statue", build, **place("bem_statue"), rays=(64, 32, 24), info={"name": "Statue of General Bem", "local": "Bem József szobra", "year": 1934})
