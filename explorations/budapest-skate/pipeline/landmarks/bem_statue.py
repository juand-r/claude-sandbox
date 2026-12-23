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
    s = np.array([0.23, -0.02, 1.4])
    p = lambda t: tuple(s + arm * t)
    c = [
        (0, -0.02, 1.62, 0.085, 0.105, 0.125), (0, -0.075, 1.53, 0.065, 0.06, 0.08),                                            # head, beard
        ("cap", 0, 0, 1.42, 0, 0, 1.54, 0.075, 0.07),
        (0, 0, 1.22, 0.235, 0.155, 0.27), (0, 0.01, 0.95, 0.215, 0.155, 0.25),                                                  # chest, waist
        ("cap", -0.03, 0.04, 0.86, -0.13, 0.09, 0.42, 0.18, 0.21), ("cap", 0.07, 0.03, 0.86, 0.13, 0.07, 0.44, 0.17, 0.18),              # skirts of the coat
        ("cap", -0.18, 0.0, 0.8, -0.36, 0.04, 0.26, 0.09, 0.05), ("cap", 0.14, -0.1, 0.85, 0.2, -0.12, 0.3, 0.07, 0.045), ("cap", -0.06, 0.15, 0.8, -0.2, 0.24, 0.26, 0.09, 0.06), ("cap", 0.12, 0.16, 0.8, 0.22, 0.24, 0.28, 0.09, 0.06),
        ("cap", -0.08, -0.05, 0.62, -0.09, -0.1, 0.06, 0.1, 0.075), ("cap", 0.13, 0.0, 0.5, 0.17, 0.02, 0.06, 0.09, 0.075),             # boots
        (-0.09, -0.19, 0.045, 0.06, 0.15, 0.05), (0.19, -0.07, 0.045, 0.06, 0.15, 0.05),
        ("cap", *s, *p(0.32), 0.105, 0.085), ("cap", *p(0.32), *p(0.62), 0.085, 0.06), (*p(0.69), 0.05, 0.065, 0.045), ("cap", *p(0.7), *p(0.86), 0.022, 0.016),
        ("cap", -0.24, 0.0, 1.36, -0.36, -0.06, 1.12, 0.105, 0.085), ("cap", -0.36, -0.06, 1.12, -0.1, -0.2, 1.2, 0.08, 0.06), (-0.05, -0.2, 1.21, 0.055, 0.04, 0.045),
        ("cap", -0.1, -0.12, 1.38, 0.03, -0.15, 1.1, 0.045, 0.04), ("cap", 0.12, -0.12, 1.38, 0.06, -0.15, 0.9, 0.045, 0.04),             # lapels
    ]
    with k.at(0, 0, TOP + 0.12, scale=SIZE), k.use("bronze"):
        k.blobs(c, res=0.028, smooth=0.55, tris=5200)
        n = (16, 9, 5)[k.lod]
        with k.at(0, -0.01, 1.735, pitch=-5 if k.lod < 2 else 0):
            k.lathe([(0.0, -0.03), (0.1, -0.03), (0.185, 0.0), (0.188, 0.02), (0.112, 0.025), (0.104, 0.1), (0.092, 0.16), (0.0, 0.185)], n, crease=40)
        if k.lod < 2:
            k.tube([(0.03, -0.1, 1.77), (0.03, -0.1, 1.9), (0.03, -0.07, 1.98)], [0.024, 0.032, 0.008], 5)
            k.tube([(0.24, 0.02, 0.98), (0.3, 0.1, 0.62), (0.34, 0.22, 0.22)], [0.02, 0.018, 0.014], 5)
            k.tube([(0.24, 0.02, 0.98), (0.25, -0.03, 1.08), (0.22, -0.07, 1.0)], 0.013, 4)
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
            q = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
            k.prism(q, -0.3, h - 0.14, top=False)
            k.frustum(q, 0.14, 0.93, h - 0.14)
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
