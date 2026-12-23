"""Car of the Castle Hill funicular: three compartments one below the other, dark brown with gold lines.

Measures: 6.6 x 2.4 x 3.3 m (docs/sources/transit.md), gradient of the track 48 % (hu.wikipedia.org/wiki/Budavari_Siklo). The faces were read from the photographs siklo_2 (from above) and siklo_3 (from below).
Frame: y = 0 is always the UPPER end, on the way down the car runs backwards. The y axis lies along the inclined track, so the car leans in its own frame and its floors
become level when the engine tilts it by the gradient. The doors in the sides are guessed: the photographs show the sides only at a flat angle.
    python rail_siklo.py [preview <folder>]
"""
import contextlib
import math

import numpy as np

import rail_common as R
from rail_common import Polygon, box, disc, rr
from kit.kit import _earcut, _parts

SLOPE = 0.48
TILT = math.degrees(math.atan(SLOPE))
HW, STEP, DROP = 1.14, 1.98, 1.98 * SLOPE
FLOORS = [0.24 - i * DROP for i in range(3)]
EAVE, CROWN, SILL, TOP = 1.96, 2.28, 0.86, 1.82                     # above the floor of the compartment
BASE = 0.42                                                         # height of the lower edge of the walls above the rail, at y = 0


def rail(y):
    """Height of the lower edge of the wall in the level frame."""
    return BASE - SLOPE * y


def plate(k, mat, poly, at, solid=False, flip=False):
    """Flat piece in a wall. at(a, z) -> point; the outside is where (a, z) reads from left to right."""
    with k.use(mat), (contextlib.nullcontext() if solid else k.nocollide()):
        for p in _parts(poly):
            v, f = _earcut(p)
            k.mesh(np.array([at(*q) for q in v]), f[:, ::-1] if flip else f)


def wall(k, area, panes, panels, at):
    """Wooden wall with openings, their gold frames, painted panels with a gold line, and glass set back a little. at(a, z, d): d metres in front of the wall."""
    k0 = k.lod == 0
    holes = shapely_union(panes) if k0 else Polygon()
    plate(k, "body", area.difference(holes), lambda a, z: at(a, z, 0), solid=True)
    for p in panes:
        if k0:
            plate(k, "gold", p.buffer(0.035, join_style="mitre").difference(p), lambda a, z: at(a, z, 0.006))
            plate(k, "glass", p, lambda a, z: at(a, z, -0.02))
        elif k.lod == 1:
            plate(k, "pane", p, lambda a, z: at(a, z, 0.02))
    if k0:
        plate(k, "wood", area.difference(holes), lambda a, z: at(a, z, -0.04), flip=True)
        for p in panels:
            plate(k, "gold", p.difference(p.buffer(-0.018, join_style="mitre")), lambda a, z: at(a, z, 0.006))
            q = p.buffer(-0.045, join_style="mitre")
            plate(k, "gold", q.difference(q.buffer(-0.008, join_style="mitre")), lambda a, z: at(a, z, 0.006))


def shapely_union(polys):
    import shapely
    return shapely.union_all(polys) if polys else Polygon()


def arch(w, eave, crown, n):
    t = np.linspace(-1, 1, n)
    return [(w * a, eave + (crown - eave) * (1 - abs(a) ** 2.3)) for a in t]


def letters_at(k, mat, words, height, x, z, at):
    t, w = R.letters(words, height)
    plate(k, mat, R.affinity.translate(t, x - w / 2, z), lambda a, b: at(a, b, 0.007))


def car(k):
    R.materials(k, "#3f2019", seats="#5a2f22", poles="#b99a4c", inside="#8a6a45", head=1.6, tail=0.0,
                extra=[("gold", "#c79a3a", 0.35), ("top", "#b9b6ab", 0.6), ("wood", "#7a5633", 0.5)])
    k0 = k.lod == 0
    n = (13, 7, 5)[k.lod]
    ends = {"up": (0.0, -1), "down": (3 * STEP, 1)}
    edges = []
    with k.at(pitch=TILT):
        for i, f in enumerate(FLOORS):
            y0, y1 = i * STEP, (i + 1) * STEP
            # side walls with the door in the middle
            foot = Polygon([(y0, rail(y0)), (y1, rail(y1)), (y1, f + EAVE), (y0, f + EAVE)])
            m = (y0 + y1) / 2
            panes = [box(y0 + 0.13, f + SILL, m - 0.42, f + TOP), box(m - 0.30, f + SILL, m + 0.30, f + TOP), box(m + 0.42, f + SILL, y1 - 0.13, f + TOP)]
            panels = [box(y0 + 0.11, f + 0.14, m - 0.41, f + 0.74), box(m - 0.31, f + 0.14, m + 0.31, f + 0.74), box(m + 0.41, f + 0.14, y1 - 0.11, f + 0.74)]
            wall(k, foot, panes, panels, lambda a, z, d: (HW + d, a, z))
            mirror = lambda p: R.affinity.scale(p, -1, 1, origin=(0, 0))
            wall(k, mirror(foot), [mirror(p) for p in panes], [mirror(p) for p in panels], lambda a, z, d: (-HW - d, -a, z))
            if k0:
                for s in (1, -1):
                    at = (lambda a, z: (HW + 0.004, a, z)) if s > 0 else (lambda a, z: (-HW - 0.004, -a, z))
                    e = box(m - 0.385, f - 0.02, m + 0.385, f + EAVE - 0.03)
                    plate(k, "under", (lambda q: q if s > 0 else mirror(q))(e.difference(e.buffer(-0.008, join_style="mitre"))), at)
                    with k.use("gold"), k.nocollide():
                        k.beam((s * (HW + 0.05), m - 0.33, f + 0.72), (s * (HW + 0.05), m - 0.33, f + 1.02), 0.02, 0.02)
                    with k.use("dark"), k.nocollide():
                        k.box(0.16, 0.8, 0.04, s * (HW + 0.08), m, f - 0.10, bottom=True)
            # roof, a little wider than the walls, with a dark edge
            ring = arch(HW + 0.07, f + EAVE, f + CROWN, n)
            a, c = y0 - 0.10, y1 + 0.10
            with k.use("top"):
                for (xa, za), (xb, zb) in zip(ring[:-1], ring[1:]):
                    k.face([(xa, a, za), (xb, a, zb), (xb, c, zb), (xa, c, za)])
            with k.use("body"), k.nocollide():
                for y, d in ((a, -1), (c, 1)):
                    if k0:
                        q = Polygon(ring + [(x, z - 0.05) for x, z in arch(HW + 0.07, f + EAVE, f + CROWN, n)[::-1]])
                        plate(k, "body", q if d < 0 else mirror(q), (lambda x, z, y=y: (x, y, z)) if d < 0 else (lambda x, z, y=y: (-x, y, z)))
                if k0:
                    for (xa, za), (xb, zb) in zip(ring[:-1], ring[1:]):
                        k.face([(xb, a, zb - 0.05), (xa, a, za - 0.05), (xa, c, za - 0.05), (xb, c, zb - 0.05)])
                    x, z = ring[-1]
                    k.face([(x, a, z - 0.05), (x, c, z - 0.05), (x, c, z), (x, a, z)])
                    k.face([(-x, c, z - 0.05), (-x, a, z - 0.05), (-x, a, z), (-x, c, z)])
            for s in (1, -1):
                p = [(s * (HW + 0.07), y, f + EAVE) for y in (a, c)]
                edges.append(p)
            # cross walls: the upper face, the lower face and the walls between the compartments
            for y, d in ((y0, -1), (y1, 1)):
                outer = (i == 0 and d < 0) or (i == 2 and d > 0)
                at = (lambda x, z, e, y=y: (x, y - e, z)) if d < 0 else (lambda x, z, e, y=y: (-x, y + e, z))
                low = rail(y) if outer else f - 0.02
                area = Polygon([(-HW, low), (HW, low)] + [(x, z) for x, z in arch(HW, f + EAVE, f + CROWN - 0.02, n)[::-1]])
                panes = [rr(x0, f + SILL, x1, f + TOP - 0.02, 0.01, 1) for x0, x1 in ((-1.03, -0.41), (-0.31, 0.31), (0.41, 1.03))]
                panels = []
                if outer:
                    rows = [(f + 0.10, f + 0.74)] if d < 0 else [(f + 0.04, f + 0.74), (low + 0.06, f - 0.08)]
                    panels = [rr(x0, z0, x1, z1, 0.05, 2) for z0, z1 in rows for x0, x1 in ((-1.05, -0.39), (-0.33, 0.33), (0.39, 1.05))]
                wall(k, area, panes, panels, at)
                if outer:
                    z = low + 0.33 if d > 0 else f + 0.24
                    if k0:
                        letters_at(k, "gold", "MARGIT", 0.13, 0, f + TOP + 0.10, at)
                        for w, x in (("BS1", 0.72),):
                            letters_at(k, "gold", w, 0.10, x, f + 0.37, at)
                        plate(k, "gold", R.shapely.union_all([rr(-0.12, f + 0.44, 0.12, f + 0.66, 0.05, 2), disc(-0.19, f + 0.52, 0.06, 8), disc(0.19, f + 0.52, 0.06, 8), box(-0.07, f + 0.64, 0.07, f + 0.70)]), lambda x, z: at(x, z, 0.007))
                        with k.use("steel"), k.nocollide():
                            for j in range(12):
                                a0, a1 = 2 * math.pi * j / 12, 2 * math.pi * (j + 1) / 12
                                p = lambda a, r, e: at(r * math.cos(a), z + r * math.sin(a), e)
                                k.face([p(a0, 0.115, 0.0), p(a1, 0.115, 0.0), p(a1, 0.10, 0.10), p(a0, 0.10, 0.10)])
                    if k.lod < 2:
                        plate(k, "headlight", disc(0, z, 0.10, 12 if k0 else 6), lambda x, z: at(x, z, 0.09))
                    with k.nocollide(), k.use("dark"):
                        if k.lod < 2:
                            for s in (1, -1):                      # buffers
                                yy, zz = y + d * 0.05, low - 0.05
                                k.beam((s * 0.86, y - d * 0.3, zz), (s * 0.86, y + d * 0.16, zz), 0.14 if k0 else 0.2, 0.14 if k0 else 0.2)
            if k0:
                inside(k, i, f, y0, y1)
    # frame and wheels along the track
    with k.use("under"):
        k.box(2.0, 6.3, 0.26, 0, 3.3, 0.22, bottom=True)
    for y in (1.3, 5.3):
        R.bogie(k, y, base=1.2, out=0.92, r=0.28)
    c, s = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
    turn = lambda p: [round(p[0], 3), round(p[1] * c - p[2] * s, 3), round(p[1] * s + p[2] * c, 3)]
    y = turn((0, -0.09, FLOORS[0] + 0.24)), turn((0, 3 * STEP + 0.09, rail(3 * STEP) + 0.33))
    k.about = {"edges": [[*map(turn, p), "ledge"] for p in edges], "display": [], "doors": [[round(turn((0, (i + 0.5) * STEP, FLOORS[i]))[1], 2), 0.77] for i in range(3)],
               "lights": {"head": [y[0]], "tail": [], "lower": [y[1]]}}


def inside(k, i, f, y0, y1):
    """Lined walls, two benches, floor, lamp."""
    with k.nocollide():
        with k.use("floor"):
            k.flat(box(-HW + 0.03, y0 + 0.03, HW - 0.03, y1 - 0.03), f)
        with k.use("inside"):
            k.flat(box(-HW + 0.03, y0 + 0.03, HW - 0.03, y1 - 0.03), f + EAVE + 0.02, up=False)
        with k.use("tube"):
            k.box(0.24, 0.24, 0.05, 0, (y0 + y1) / 2, f + EAVE - 0.05, bottom=True)
        with k.use("seat"):
            for y in (y0 + 0.26, y1 - 0.26):
                k.box(2.0, 0.40, 0.42, 0, y, f)
    k.lamp(0, (y0 + y1) / 2, f + EAVE - 0.25, 2.2)
    for x, y, yaw in (((0.6, y0 + 0.28, 180), (-0.5, y1 - 0.28, 0)), ((-0.6, y0 + 0.28, 180), (0.1, y0 + 0.28, 180), (0.6, y1 - 0.28, 0)), ((0.5, y0 + 0.28, 180), (-0.2, y1 - 0.28, 0), (-0.7, y1 - 0.28, 0)))[i]:
        R.person(k, x, y, f, yaw, True, f"cloth{(i + int(y * 7)) % 3 + 1}")


PARTS = {"siklo_car": car}


def after():
    R.finish("siklo", [R.unit("siklo_car")], {"slope": SLOPE, "upper_end": "y = 0"})


if __name__ == "__main__":
    R.main(PARTS, after)
