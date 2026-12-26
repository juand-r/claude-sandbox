"""Terror Haza Muzeum, the House of Terror at Andrassy ut 60 (house of 1880 by Adolf Feszty, rebuilt as a museum in 2002).

Origin: middle of the building's box; -y looks to Andrassy ut, -x to Csengery utca; z = 0 is the terrain at the origin.
Dimensions
  outline    OpenStreetMap r2203495, 23.2 x 31.6 m, neighbours on the right and behind; the corner to the crossing is cut off by 3 m (photographs 03 and 06)
  heights    19.8 m (EUBUCCO); four storeys on a low cellar; the black frame stands out about 3 m over the roof edge and at both ends (photographs)
The word TERROR is cut out of the frame, mirrored and upside down for somebody in the street, so that the sun writes it upright on the wall. In reality a five-pointed star and an
arrow cross are cut out at the corner too. They are left out here, because the reference asks the lead to decide about them; the frame is plain at that place.
Guessed: number of axes (6 and 8), the roof, the yard.

    python landmarks/house_of_terror.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit import rect, arched
from kit.kit import preview
from landmarks import shared_group8 as s8

E, N, FRONT = 1876.30, 1000.86, 137.9
RING = [(-9.4, -15.65), (11.6, -15.8), (11.6, 15.8), (4.0, 15.7), (-11.4, 14.9), (-11.6, -13.4)]
YARD = [(0.9, 8.6), (8.2, 8.7), (8.6, -4.3), (1.3, -4.3)]
TOP, OUT, Z0, Z1 = 19.6, 3.1, 20.2, 20.3          # cornice, how far the frame stands out, its underside and top
WORD = 1.95                                       # height of the letters


FRONTS = ((6, 4), (0, None), (0, None), (0, None), (8, None), (1, None))      # for each side of RING: windows in a row, which of them is the door


def materials(k):
    k.material("wall", "#7c808b", pattern="rustic", size=(0.95, 0.42), color2="#595c67", vary=0.06, line=0.012)
    k.material("trim", "#898d98", vary=0.06)
    k.material("plinth", "#6e717b", pattern="ashlar", size=(1.2, 0.5), color2="#55535a", vary=0.07, line=0.014)
    k.material("glass", "#23272c", rough=0.1, kind="window", pattern="panes", size=(0.7, 1.0), color2="#a5a3aa", line=0.09, lit=0.2)
    k.material("door", "#3a3a3f", rough=0.5, pattern="panes", size=(0.8, 1.2), color2="#232327", line=0.08)
    k.material("black", "#15131a", rough=0.55, metal=0.1, pattern="seams", size=(1.25, 3.0), color2="#0b0a0e", vary=0.03, line=0.015)
    k.material("roof", "#6a5a52", rough=0.85, pattern="tiles", size=(0.2, 0.33), vary=0.12)
    k.material("flat", "#7d7c7a", rough=0.9, vary=0.1)
    k.material("yard", "#a9a396", vary=0.09)
    k.material("photo", "#cfccc6", rough=0.3, vary=0.12)
    k.material("rust", "#4c352c", rough=0.9, metal=0.3, vary=0.2)
    k.material("concrete", "#b5b1a7", rough=0.9, vary=0.14)
    k.material("lantern", "#fff0d8", kind="light", lit=0.8)


def facade(k, L, n, door=None):
    st = L / n
    xs = [st * (i + 0.5) for i in range(n)]
    ground = [arched(x, 2.3, 1.5, 3.0, n=8) if i != door else arched(x, 0.15, 2.0, 5.0, "door", n=8) for i, x in enumerate(xs)]
    cellar = [rect(x, 0.45, 0.9, 0.55) for i, x in enumerate(xs) if i != door]
    first, second, third = ([rect(x, z, w, h) for x in xs] for z, w, h in ((7.1, 1.35, 2.7), (11.4, 1.3, 2.5), (15.7, 1.2, 1.9)))
    with k.use("wall"):
        k.wall(L, TOP - 1.7, ground + first + second + third, 0.3, 0, 1.7)
    with k.use("plinth"):
        k.wall(L, 3.2, cellar + [o for i, o in enumerate(ground) if i == door], 0.25, 0, -1.5)
    with k.use("trim"):
        for i, x in enumerate(xs):
            if i != door:
                s8.frame(k, ground[i], 0.28, 0.1)
                s8.strip(k, 0.4, x, 5.0, 0.65, 0.3, ((0.4, 0), (1, 0.5), (1, 1)))
                s8.sill(k, x, 2.3, 2.1, 0.2, 0.18)
            for o, top, rise in ((first[i], "flat", None), (second[i], "triangle", 0.55), (third[i], None, None)):
                s8.dressed(k, o, w=0.26, d=0.12, top=top, top_w=2.3, top_d=0.4, top_h=0.24, rise=rise, gap=0.2, consoles=0.5 if top else 0, sill_d=0.26, sill_h=0.2)
            s8.block(k, x - 0.75, x + 0.75, 6.5, 6.9, 0.14); s8.block(k, x - 0.75, x + 0.75, 10.8, 11.2, 0.14)
    if door is not None:
        with k.use("trim"):
            for s in (-1, 1):
                s8.column(k, 5.2, 0.24, xs[door] + s * 1.45, -0.45, 0.4, n=8)
            s8.block(k, xs[door] - 1.9, xs[door] + 1.9, 5.6, 6.0, 0.85)
            for s in (-1, 1):
                k.box(0.8, 0.8, 1.9, xs[door] + s * 1.45, -0.45, -1.5)
    if k.lod == 0:                                                                                  # portraits of victims along the plinth
        with k.use("photo"), k.nocollide():
            m = int(L / 0.42)
            for i in range(m):
                x = L * (i + 0.5) / m
                if min(abs(x - q) for q in xs) > 0.55 and (door is None or abs(x - xs[door]) > 2.0):
                    s8.relief(k, [(x + 0.1 * math.cos(a), 1.25 + 0.14 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]], 0.13)


def word(k, cx):
    """Letters in the plane of the frame, in wall coordinates (x along the wall, distance from the wall): upper edge of the letters towards the house."""
    out = []
    for g in s8.letters("TERROR", WORD, gap=0.42):
        for r in g.interiors:                                       # stencil letters: a bar holds the inner piece of O and R
            x = r.centroid.x
            g = g.difference(s8.box_poly(x - 0.07, -1, x + 0.07, WORD + 1))
        out.append(shapely.affinity.translate(g, cx, 0))
    return out


def frame(k):
    a, b, c, d = np.array((-11.45, 14.9)), np.array((-11.6, -13.4)), np.array((-9.4, -15.65)), np.array((11.6, -15.8))
    outer = [(-11.45 - OUT, 14.9), (-11.6 - OUT, -14.45), (-10.45, -15.7 - OUT), (11.6, -15.8 - OUT)]
    inner = [(11.6, -15.2), (-9.15, -15.05), (-11.0, -13.15), (-10.85, 14.9)]
    plate = Polygon(outer + inner)
    def on(p, q, g):                                                                                 # wall coordinates (u, v) -> plan
        L = np.linalg.norm(q - p)
        u = (q - p) / L
        n = np.array([u[1], -u[0]])
        base = p + n * (OUT - 0.32)
        return shapely.affinity.affine_transform(g, [u[0], -n[0], u[1], -n[1], base[0], base[1]])
    cut = [on(c, d, g) for g in word(k, 9.6)] + [on(a, b, g) for g in word(k, 17.2)]
    if k.lod < 2:
        plate = plate.difference(shapely.union_all(cut))
    with k.use("black"):
        k.prism(plate, Z0, Z1, bottom=True)
        for x0, y0, x1, y1 in ((11.2, -15.8 - OUT, 11.6, -15.7), (-11.45 - OUT, 14.5, -11.4, 14.9)):    # end walls down to the pavement
            k.prism(s8._rect((x0, y0, x1, y1)), -1.5, Z0, top=False)


def build(k):
    materials(k)
    for i, (n, door) in enumerate(FRONTS):
        p, q = RING[i], RING[(i + 1) % len(RING)]
        with k.along(p, q) as L:
            if n:
                facade(k, L, n, door)
            else:
                with k.use("yard"):
                    k.wall(L, TOP + 1.5, (), 0.2, 0, -1.5)
    path = [RING[4], RING[5], RING[0], RING[1]]
    with k.use("trim"):
        k.sweep([(0, 0), (0.12, 0.04), (0.16, 0.26), (0.4, 0.36), (0, 0.44)], path, z=6.0)
        k.sweep([(0, 0), (0.1, 0.03), (0.12, 0.2), (0, 0.24)], path, z=10.5); k.sweep([(0, 0), (0.1, 0.03), (0.12, 0.2), (0, 0.24)], path, z=14.9)
        k.cornice(path, 0.95, 1.1, z=TOP - 1.0)
        s8.modillions(k, path, 0.9, 0.26, 0.6, 0.34, TOP - 0.9)
    p, q = np.array(RING[0], float), np.array(RING[1], float)
    n, door = FRONTS[0]
    left, right = (tuple(p + (q - p) * (door + 0.5) / n + (q - p) / np.hypot(*(q - p)) * s) for s in (-1.05, 1.05))      # the plinth stops at the door, behind the feet of the two columns
    with k.use("plinth"):
        for part in ([RING[4], RING[5], RING[0], left], [right, RING[1]]):
            k.sweep([(0, 0), (0.16, 0), (0.16, 3.0), (0.3, 3.05), (0.3, 3.2), (0, 3.3)], part, z=-1.5)
    inner = [(-6.2, -11.1), (11.6, -11.1), (11.6, 15.8), (4.0, 15.7), (-6.9, 15.1), (-7.0, -10.3)]      # slopes towards the streets only
    with k.use("roof"):
        s8.skirt(k, RING, TOP - 0.05, inner, TOP + 2.7)
    with k.use("flat"):
        g = Polygon(inner).buffer(0).difference(Polygon(YARD))
        for q in getattr(g, "geoms", [g]):
            k.flat(q, TOP + 2.7)
    c = [tuple(q) for q in shapely.geometry.polygon.orient(Polygon(YARD), -1).exterior.coords]
    for p, q in zip(c[:-1], c[1:]):
        with k.along(p, q) as L, k.use("yard"):
            m = max(1, round(L / 3.2))
            k.wall(L, TOP + 3.2, [rect(L * (j + 0.5) / m, z, 1.1, 1.9) for j in range(m) for z in (7.2, 11.4, 15.6)] if k.lod < 2 else (), 0.2, 0, -0.5)
    frame(k)
    # iron chains and a piece of the Berlin Wall on the pavement (places from the map)
    with k.at(2.7, -22.0, -0.12):
        with k.use("rust"):
            k.box(4.4, 0.9, 0.35, z=-0.3); k.box(4.2, 0.5, 0.28, z=2.75, bottom=True)
            for s in (-1, 1):
                k.box(0.22, 0.5, 2.75, s * 2.0)
            m = 26 if k.lod == 0 else 5
            for i in range(m):
                for y in (-0.14, 0.14):
                    k.box(0.1 if k.lod == 0 else 0.6, 0.1, 2.75, -1.85 + 3.7 * i / (m - 1), y, 0, top=False)
    with k.at(-5.2, -21.8, -0.1), k.use("concrete"):
        k.box(1.2, 0.24, 3.6, z=0); k.box(1.2, 1.4, 0.4, z=-0.3)
    for x in (-7, 0, 7):
        k.flood(x, -20.0, 0.4, 28)
    for y in (-8, 0, 8):
        k.flood(-15.6, y, 0.4, 28)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        s8.export("house_of_terror", build, e=E, n=N, front=FRONT, replaces=["r2203495"], rays=(56, 32, 24),
               info={"name": "Terror Háza Múzeum", "name_en": "House of Terror Museum", "year": 1880})
