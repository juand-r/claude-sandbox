"""Amphitheatre of the legion in Obuda, middle of the 2nd century, dug out 1937-1940.              run: python landmarks/military_amphitheatre.py

Frame of docs/landmarks.md: front looks south, z = 0 at 103.9 m above the sea.
Looked up: 131.8 x 108.4 m, arena 89.6 x 66.1 m (Wikipedia); plans of 31 remains of the outer walls (map). From the plans: the long axis lies 55 degrees from the x axis, with a gate at both ends
(gap in the walls at one end; at the other the map has a cross wall of 11 square metres with two thin walls behind it, taken for the arch). From photographs 02 to 11: grass bank between the arena and the outer walls, low stone rim round the arena, higher on one side; one gate with
a complete arch about 5 m high, blocks up to 6 m beside it.
Guessed: height of the bank (2.4 m), tops of the single walls, and that the arch stands on that cross wall in the south-west.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.kit import arched  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_4 import light_weight  # noqa: E402
from shared_14 import jitter, place, reference, ruin  # noqa: E402

AXIS = 55.0
INNER, OUTER = (44.8, 33.05), (62.5, 51.0)                             # half axes of the arena and of the crest of the bank
SPREAD = 1.075                                                         # foot of the bank outside
ARCH = (-39.9, -43.7)                                                  # middle of the cross wall w198702424
TURN = 0.158                                                          # the south-western passage lies this much (radians on the oval) beside the axis
GATE = 3.4                                                            # half width of the passages at both ends
CREST = 2.4
FOOT = -1.0
REPLACES = reference("military_amphitheatre")["replaces"]
u = np.array([math.cos(math.radians(AXIS)), math.sin(math.radians(AXIS))])
v = np.array([-u[1], u[0]])


def oval(half, t):
    return u * half[0] * math.cos(t) + v * half[1] * math.sin(t)


def share(x, y):
    """0 on the rim of the arena, 1 on the crest of the bank."""
    a, b = float(np.dot((x, y), u)), float(np.dot((x, y), v))
    t = math.hypot(a, b)
    a, b = a / t, b / t
    r0, r1 = (1 / math.hypot(a / h[0], b / h[1]) for h in (INNER, OUTER))
    return (t - r0) / (r1 - r0)


def bank(q):
    return float(np.interp(q, [0.0, 0.3, 0.9, 1.0, 1.0 + 0.32], [0.55, 1.1, CREST, CREST, -0.1]))


def materials(k):
    k.material("ruin", "#77736a", pattern="rustic", size=(0.62, 0.26), line=0.028, color2="#5a554b", color3="#82796a", vary=0.4, rough=0.97)
    k.material("crown", "#827e75", pattern="rustic", size=(0.8, 0.7), line=0.04, color2="#6a665b", vary=0.35, rough=0.97)
    k.material("grass", "#5a6240", vary=0.35, rough=1.0)
    k.material("path", "#7f786b", vary=0.25, rough=0.98)
    k.material("arch", "#8b867b", pattern="none", vary=0.3, rough=0.95)
    k.material("iron", "#2f3130", rough=0.6, metal=0.5)


def slope(k):
    """Grass bank in two halves, stone cheeks at the passages, rim of the arena."""
    n = (40, 20, 10)[k.lod]
    qs = [0.03, 0.3, 0.9, 1.0, 1.32] if k.lod < 2 else [0.03, 0.9, 1.3]
    half = lambda q: tuple(a + (b - a) * q for a, b in zip(INNER, OUTER))
    for side in (1, -1):
        rows = []
        for q in qs:
            h = half(q)
            cut = math.asin(GATE / h[1])
            t = np.linspace(cut, math.pi - cut - side * TURN, n + 1) * side
            rows.append(np.array([[*oval(h, a), bank(q)] for a in t]))
        G = np.array(rows)
        m = n + 1
        f = []
        for i in range(len(qs) - 1):
            for j in range(n):
                a, b, c, d = i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j
                f += [[a, d, c], [a, c, b]] if side > 0 else [[a, c, d], [a, b, c]]
        P = G.reshape(-1, 3)
        with k.use("grass"):
            k.mesh(P, f, uv=P[:, :2])
        for j, inward in ((0, 1), (-1, -1)):                          # cheeks of the passages
            for a, b in zip(G[:-1, j, :2], G[1:, j, :2]):
                d = (b - a) / np.hypot(*(b - a))
                w = np.array([-d[1], d[0]]) * 0.55 * inward * side
                ruin(k, Polygon([a, b, b + w, a + w]), lambda x, y: bank(share(x, y)) + 0.3 + 0.3 * jitter(x, y, seed=5), FOOT)
        # rim: a low wall, higher on the side of the second half
        a = np.linspace(math.asin(GATE / INNER[1]), math.pi - math.asin(GATE / INNER[1]) - side * TURN, n + 1) * side
        out = [tuple(oval((INNER[0] + 0.75, INNER[1] + 0.75), t)) for t in a]
        inn = [tuple(oval(INNER, t)) for t in a]
        tall = lambda x, y: 0.75 + 0.35 * jitter(x, y, seed=3) + (1.0 if side < 0 and x > 0 else 0.0)
        for i in range(n):
            q = Polygon([inn[i], inn[i + 1], out[i + 1], out[i]]).buffer(0)
            ruin(k, q, tall, FOOT, step=5.0)
        with k.use("path"):                                           # shallow stone channel inside the rim
            c = [tuple(oval((INNER[0] - 1.1, INNER[1] - 1.1), t)) for t in a], [tuple(oval((INNER[0] - 0.5, INNER[1] - 0.5), t)) for t in a]
            for i in range(n if k.lod < 2 else 0):
                q = [(*c[0][i], 0.12), (*c[1][i], 0.12), (*c[1][i + 1], 0.12), (*c[0][i + 1], 0.12)]
                k.face(q if side > 0 else q[::-1])


def walls(k):
    site = Site(**{a: b for a, b in place("military_amphitheatre").items() if a != "ground"})
    for i, name in enumerate(REPLACES):
        if name == "w198702424":                                       # the arch stands here
            continue
        p = site.outline(name)
        ruin(k, p, lambda x, y: bank(min(share(x, y), 1.0)) + 0.45 + 0.75 * jitter(x, y, seed=i) + 0.7 * max(0.0, share(x, y) - 0.55), FOOT)


def gate(k):
    """The gate that still has its arch, with stepped remains on both sides."""
    c = ARCH
    yaw = math.degrees(math.atan2(-c[1], -c[0])) - 90.0                 # the outside of the gate is -y
    w, h, d = 3.1, 4.5, 2.4
    with k.at(*c, yaw=yaw), k.at(0, -1.2):
        hole = arched(0, FOOT, w, h - FOOT, n=14)[0]
        body = Polygon([(-5.6, FOOT), (5.8, FOOT), (5.8, 5.9), (3.4, 6.1), (3.0, 5.7), (1.5, 5.5), (-1.7, 5.4), (-2.3, 4.9), (-3.0, 4.4), (-3.6, 4.0), (-5.6, 3.6)])
        with k.use("ruin"):
            k.plate(body.difference(hole), d)
        if k.lod < 2:
            with k.use("arch"):
                for i, a in enumerate(np.linspace(0, math.pi, 22)[:-1] if k.lod == 0 else []):       # stones of the arch
                    b = a + math.pi / 21 * 0.93
                    q = [(r * math.cos(t), h - w / 2 + r * math.sin(t)) for r, t in ((w / 2, a), (w / 2 + 0.62, a), (w / 2 + 0.62, b), (w / 2, b))]
                    with k.at(0, -0.05):
                        k.plate(Polygon(q), 0.08)
        ruin(k, Polygon([(3.0, 0.4), (7.4, 0.4), (7.4, 9.0), (3.6, 9.0)]), lambda x, y: 4.2 - 0.18 * y + 0.6 * jitter(x, y, seed=71), FOOT)
        ruin(k, Polygon([(-6.4, 0.4), (-3.0, 0.4), (-3.6, 8.0), (-6.4, 8.0)]), lambda x, y: 3.4 - 0.12 * y + 0.6 * jitter(x, y, seed=72), FOOT)
        with k.use("path"):
            k.flat(Polygon([(-w / 2, -5.0), (w / 2, -5.0), (w / 2, 18.0), (-w / 2, 18.0)]), 0.09)


def build(k):
    materials(k)
    slope(k)
    walls(k)
    gate(k)
    for s in (-1, 1):
        k.flood(*(s * u * 30), 0.6, 60, aim=tuple(s * u))
        k.flood(*(s * v * 22), 0.6, 60, aim=tuple(s * v))


if __name__ == "__main__":
    light_weight(6.0, 40.0)
    export("military_amphitheatre", build, **place("military_amphitheatre"), rays=(48, 24, 24), replaces=REPLACES, info={"name": "Military Amphitheatre", "local": "Katonavárosi amfiteátrum", "year": 150})
