"""Szervita Square Building, the office house of about 2021 on the northern side of Szervita tér: a skin of glass panels of different widths with slender upright fins between them, rounded corners, a ground floor
set back behind white round columns, and two terraced storeys with white bands and small trees on top.

Sources: outline from the map (w519696082). Shape and colours from street photographs of KartaView (CC BY-SA 4.0), only looked at: 21 April 2026 (front and both sides), 29 May 2026 (front from the south-west),
10 November 2025 (east side with the cut-out at the corner), 27 November 2025 (the square itself). On free photographs of Wikimedia Commons the house is only seen as a building site (2019).
Heights read off the photograph of 10 November 2025 with the size of persons as scale: a storey is 4 m, the skin ends at 21.3 m; error about one metre.
The small house of 240 m2 that the table of footprints (ms2aca9449) puts into the middle of the square is not there: the photographs of 2025 and 2026 show flower beds and a lift of pedestrian size.
Guessed: the side to the north, the lower part behind the columns, the exact order of wide and narrow panels (drawn by lot).

Frame: origin in the middle of the front to the square, which looks to -y (south-south-west); the Servite church stands to the right.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402

IDS, FRONT, E, N = ["w519696082", "ms2aca9449-339f-4af9-afa0-ca067b26ffe9"], 206.0, 970.5, -253.0
SITE, OUTLINE = v.place(IDS[0], E, N, FRONT)
SKIN = OUTLINE.buffer(-3.2).buffer(3.2, quad_segs=3).simplify(0.12)                              # outline with its corners rounded
SHAPES = [SKIN, SKIN.simplify(0.35), SKIN.simplify(0.9)]                                         # the same with fewer sides for the levels seen from far
LOW, STOREY, ROWS = 5.3, 4.0, 4                                                                  # lower edge of the skin, height of a storey, storeys behind the skin
TOP = LOW + STOREY * ROWS
FIRST, SECOND, ROOF = TOP + 3.4, TOP + 6.9, TOP + 7.3                                            # terraces
CORNER, OPEN = (19.0, 1.4), 11.0                                                                 # round this corner the first floor is set back too
PANELS = (0.95, 1.5, 1.9, 2.6)


def materials(k):
    k.material("pane", "#3d5158", rough=0.06, kind="window", pattern="panes", size=(9.0, 9.0), color2="#8d857a", line=0.05, lit=0.5, inside="hall")
    k.material("slit", "#2b383d", rough=0.08, kind="window", pattern="panes", size=(9.0, 2.0), color2="#3a3a38", line=0.07, lit=0.4, inside="hall")
    k.material("low", "#222a2c", rough=0.07, kind="window", pattern="panes", size=(1.9, 3.2), color2="#3b3d3c", line=0.06, lit=0.9, inside="hall")
    k.material("fin", "#a79c8d", rough=0.45, metal=0.3)
    k.material("edge", "#8d857a", rough=0.5, metal=0.3)
    k.material("fascia", "#5b5650", rough=0.5, metal=0.3)
    k.material("soffit", "#8b8378", rough=0.7)
    k.material("column", "#d9d7d2", rough=0.6)
    k.material("band", "#d4d2cc", rough=0.65, vary=0.04)
    k.material("rail", "#b9c4c4", rough=0.15, pattern="lattice", size=(1.6, 1.0), line=0.05)
    k.material("terrace", "#a8a49b", rough=0.9, vary=0.1)
    k.material("roof", "#8e908f", rough=0.85, vary=0.1)
    k.material("dome", "#4e5558", rough=0.3, metal=0.3)
    k.material("bush", "#4f6a37", rough=0.95, vary=0.2)


def sides(ring):
    """(x, y, angle, length) of each side of a counter-clockwise ring: in the frame put there the wall runs along +x and looks to -y."""
    c = np.array(ring.exterior.coords) if ring.exterior.is_ccw else np.array(ring.exterior.coords)[::-1]
    for p, q in zip(c[:-1], c[1:]):
        d = q - p
        yield float(p[0]), float(p[1]), math.degrees(math.atan2(d[1], d[0])), float(np.hypot(*d))


def pane(k, mat, a, b, z0, z1, y=0.0):
    with k.use(mat):
        v.plane(k, s8.box_poly(a, z0, b, z1), y, (a, z0), k.rng.random())


def fin(k, x, z0, z1, d=0.34, w=0.085):
    """Upright blade of metal before the glass: two sides and the edge."""
    a, b = x - w / 2, x + w / 2
    with k.use("fin"):
        k.face([(a, 0, z0), (a, -d, z0), (a, -d, z1), (a, 0, z1)]); k.face([(a, -d, z0), (b, -d, z0), (b, -d, z1), (a, -d, z1)]); k.face([(b, -d, z0), (b, 0, z0), (b, 0, z1), (b, -d, z1)])


def pieces(x, y, a, length, region, inside):
    """The stretches of a side (as from `sides`) that lie inside of a region, or outside of it."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    line = LineString([(x, y), (x + c * length, y + s * length)])
    g = line.intersection(region) if inside else line.difference(region)
    out = [tuple(sorted(line.project(Point(q)) for q in (h.coords[0], h.coords[-1]))) for h in getattr(g, "geoms", [g]) if h.length > 0.05]
    return sorted(out)


def skin(k):
    gone = Point(CORNER).buffer(OPEN, quad_segs=4)
    for x, y, a, length in sides(SHAPES[k.lod]):
        with k.at(x, y, 0, a):
            if k.lod == 2:                                                                       # the cut-out on the first floor as a dark field
                pane(k, "pane", 0, length, LOW, TOP)
                for p, q in pieces(x, y, a, length, gone, True):
                    pane(k, "low", p, q, LOW, LOW + STOREY, -0.05)
                continue
            for row in range(ROWS):
                z0, z1 = LOW + row * STOREY, LOW + (row + 1) * STOREY
                for a0, a1 in [(0.0, length)] if row else pieces(x, y, a, length, gone, False):  # the lowest row leaves out the corner
                    if a1 - a0 < 0.3:
                        continue
                    if k.lod:
                        pane(k, "pane", a0, a1, z0, z1)
                        continue
                    cuts = [a0]
                    while a1 - cuts[-1] > PANELS[1] * 1.6:
                        cuts.append(cuts[-1] + float(k.rng.choice(PANELS, p=(0.22, 0.28, 0.3, 0.2))))
                    cuts = np.array(cuts + [a1]) if a1 - cuts[-1] > 0.5 or len(cuts) == 1 else np.array(cuts[:-1] + [a1])
                    for p, q in zip(cuts[:-1], cuts[1:]):
                        pane(k, "slit" if q - p < 1.1 else "pane", p, q, z0, z1)
                        fin(k, p + 0.04, z0, z1)
                    with k.use("edge"):
                        s8.block(k, a0, a1, z1 - 0.07, z1 + 0.07, 0.2)
            if k.lod:
                continue
            with k.use("edge"):                                                                  # upper end of the skin, seen from the terrace and from the air
                k.face([(0, -0.34, TOP + 0.5), (length, -0.34, TOP + 0.5), (length, 0.1, TOP + 0.5), (0, 0.1, TOP + 0.5)])
                k.face([(0, -0.34, TOP), (length, -0.34, TOP), (length, -0.34, TOP + 0.5), (0, -0.34, TOP + 0.5)]); k.face([(length, 0.1, TOP), (0, 0.1, TOP), (0, 0.1, TOP + 0.5), (length, 0.1, TOP + 0.5)])


def ground(k):
    """Set back behind the columns; round the corner CORNER two storeys high."""
    shape = SHAPES[k.lod]
    inner, gone, tall = shape.buffer(-2.6, join_style="mitre"), Point(CORNER).buffer(OPEN, quad_segs=4), Point(CORNER).buffer(OPEN + 0.3)
    for x, y, a, length in sides(inner):
        with k.at(x, y, 0, a):
            pane(k, "low", 0, length, v.FOOT, 4.9)
            with k.use("fascia"):
                v.plane(k, s8.box_poly(0, 4.9, length, LOW))
            for p, q in pieces(x, y, a, length, tall, True):
                pane(k, "low", p, q, LOW, LOW + STOREY)
    under = shape.difference(inner)
    with k.use("soffit"):
        if k.lod == 2:
            k.flat(under, LOW, up=False)
            return
        k.flat(under.difference(gone), LOW, up=False)
        k.flat(under.intersection(gone), LOW + STOREY, up=False)
        for part in getattr(gone.exterior.intersection(under), "geoms", [gone.exterior.intersection(under)]):                                     # wall between the two heights
            c = list(part.coords)
            for p, q in zip(c[:-1], c[1:]):
                k.face([(*p, LOW), (*q, LOW), (*q, LOW + STOREY), (*p, LOW + STOREY)]); k.face([(*q, LOW), (*p, LOW), (*p, LOW + STOREY), (*q, LOW + STOREY)])
    with k.use("fascia"):
        for x, y, a, length in sides(shape):
            with k.at(x, y, 0, a):
                for p, q in pieces(x, y, a, length, gone, False):
                    s8.block(k, p, q, LOW - 0.42, LOW + 0.14, 0.22)
                for p, q in pieces(x, y, a, length, gone, True):
                    s8.block(k, p, q, LOW + STOREY - 0.42, LOW + STOREY + 0.14, 0.22)
    ring = shape.buffer(-0.95).exterior
    n = round(ring.length / 8.2)
    with k.use("column"):
        for i in range(n):
            p = ring.interpolate((i + 0.35) * ring.length / n)
            k.cylinder(0.42, (LOW + STOREY if gone.contains(p) else LOW) - v.FOOT, p.x, p.y, v.FOOT, n=12 if k.lod == 0 else 6, top=False)


def terraces(k):
    shape = SHAPES[k.lod]
    a, b = (shape.buffer(-q, join_style="mitre").simplify((0.06, 0.3, 0.9)[k.lod]) for q in (2.4, 5.6))
    with k.use("terrace"):
        k.flat(shape.difference(a), TOP + 0.02); k.flat(a.difference(b), FIRST + 0.3)
    for ring, z0, z1 in ((a, TOP, FIRST), (b, FIRST + 0.3, SECOND)):
        for x, y, turn, length in sides(ring):
            with k.at(x, y, 0, turn):
                pane(k, "low", 0, length, z0 + 0.2, z1 - 0.75)
                if k.lod == 2:                                                                   # the white band lies flat on the wall
                    pane(k, "band", 0, length, z1 - 0.75, z1 + 0.3)
                    continue
                with k.use("band"):
                    v.plane(k, s8.box_poly(0, z0, length, z0 + 0.2))
                    s8.block(k, 0, length, z1 - 0.75, z1 + 0.3, 0.45)
        if k.lod == 2:
            continue
        with k.use("band"):
            k.flat(ring.buffer(0.45, join_style="mitre").difference(ring), z1 + 0.3); k.flat(ring.buffer(0.45, join_style="mitre").difference(ring), z1 - 0.75, up=False)
    with k.use("roof"):
        k.flat(b, SECOND + 0.3)
    if k.lod == 2:
        return
    for ring, z in ((shape.buffer(-0.3), TOP + 0.5), (a, FIRST + 0.3), (b, SECOND + 0.3)):        # railings of glass
        c = np.array(ring.simplify(0.3).exterior.coords)[:, :2]
        v.rail(k, [tuple(q) for q in (c if not ring.exterior.is_ccw else c[::-1])], 0.9, z, bars="rail", top="edge", t=0.05)
    with k.use("dome"):
        for x, y in ((-6, 14), (4, 15), (-3, 26)):
            k.lathe([(2.3, SECOND + 0.3), (2.3, SECOND + 1.0), (1.7, SECOND + 1.7), (0, SECOND + 2.0)], 12, x, y)
    if k.lod == 0:
        for ring, z, step in ((shape.buffer(-1.3), TOP + 0.1, 7.3), (a.buffer(-1.2), FIRST + 0.3, 9.1), (b.buffer(-1.0), SECOND + 0.3, 8.3)):                       # boxwood and small trees in tubs
            line = ring.exterior
            for t in np.arange(2.0, line.length * 0.62, step):
                p, r = line.interpolate(t), float(k.rng.uniform(0.45, 0.8))
                with k.use("edge"):
                    k.box(0.6, 0.6, 0.5, p.x, p.y, z)
                with k.use("bush"):
                    k.lathe([(0.1, z + 0.5), (r, z + 0.5 + r * 0.7), (r * 0.85, z + 0.5 + r * 1.4), (0, z + 0.5 + r * 2)], 6, p.x, p.y, crease=80)


def build(k):
    materials(k)
    ground(k)
    skin(k)
    terraces(k)


if __name__ == "__main__":
    v.main("szervita_square", build, sys.argv, e=E, n=N, front=FRONT, replaces=IDS, info={"name": "Szervita Square irodaház", "name_en": "Szervita Square Building", "year": 2021, "architect": ""})
