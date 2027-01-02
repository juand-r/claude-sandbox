"""Buda Castle, the Royal Palace (Budavari Palota).

Frame: x along the river front (north-west is right), y away from the river, z = 0 at 151.0 m above the sea, the level of the river terrace and of the courts.
The terrain model shows 157 m there because the palace itself is in the measurement. The level follows from the funicular (50.5 m above Clark Adam ter), from the
Habsburg stairs (about 6.4 m down from Szent Gyorgy ter to the terrace in photograph 01; built as 6.0 m, down from the 157.0 m of siklo_tunnel.py) and from the ground floors, which are equally high on the river and in the courts.

Looked up: outline from OpenStreetMap; main front 304 m (Wikipedia); inner diameter of the great round bastion 33 m with walls 5 m thick (Wikipedia).
Read off photograph 01 (scale 13.8 pixels a metre in the threefold crop): floors 5.3 and 17.2 (main cornice), 22.8 (upper cornice), 24.1 (railing), 27.9 (edge of the
steep roof), 30.6 (ridge), drum 27 to 40.6, crown of the dome 54, tip 62.3; 13 axes in each big block (4 + 5 + 4), 5 in the wings beside the dome, 3 in the middle.
Guessed: west front and roofs that no photograph shows, heights of the medieval walls (from their picture and the terrain).

run: python landmarks/buda_castle.py [preview]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, gapped, rect, round_, segmental  # noqa: E402
from kit.kit import preview  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_palace import (candelabrum, column, common_materials, dense, dormer, frame, hood, lattice, mansard, offset_line, pilaster, publish, quad, rail, ribbon, slope_rail, spot, spread,  # noqa: E402
                           stepped_wall, stone_wall, urn, wall)
import shared_g9 as S  # noqa: E402
import shared_hidden  # noqa: E402
from heroes_square import relief  # noqa: E402

E, N, FRONT, GROUND = -67.07, -230.84, 48.8, 151.0
site = Site(E, N, FRONT)
GF, MAIN, ENT, COR, ATT, RAIL = 5.3, 5.9, 15.3, 17.2, 22.8, 24.0          # floors and cornices above the terrace


def ground(x, y):
    """Height of the terrain in this frame."""
    return float(site.ground(x, y)) + site.altitude() - GROUND


# window rows of a front: ground floor, main floor, upper floor: (shape, width, height, sill)
STYLES = {
    "river": dict(rust="rust", wall="ochre", g=("seg", 1.6, 2.5, 1.45), a=("arch", 1.75, 3.6, 6.85), b=("arch", 1.5, 2.3, 12.1), hoods="arc"),
    "court": dict(rust="rustlight", wall="cream", g=("seg", 1.4, 1.8, 2.1), a=("arch", 1.7, 3.6, 6.9), b=("rect", 1.45, 1.6, 12.7), hoods="curve"),
    "hall": dict(rust="rustlight", wall="cream", g=("seg", 1.4, 1.8, 2.1), a=("arch", 2.0, 5.0, 6.7), b=("round", 1.25, 1.1, 13.0), hoods="curve"),
    "south": dict(rust="rust", wall="ochre", g=("seg", 1.5, 2.3, 1.6), a=("rect", 1.75, 3.2, 6.9), b=("rect", 1.55, 2.1, 12.2), hoods="gable"),
}


def shape(row, x):
    kind, w, h, z = row
    return {"seg": lambda: segmental(x, z, w, h, n=3), "arch": lambda: arched(x, z, w, h, n=5 if h > 3 else 4), "rect": lambda: rect(x, z, w, h), "round": lambda: round_(x, z + h / 2, w / 2)}[kind]()


def front(k, L, axes, style="river", pil=None, doors=(), passages=(), z0=-1.6, plain=False, rows="gab", upper=COR, glass="glass"):
    """One front from the terrace to the main cornice in the frame of its wall. axes: window axes; pil: places of pillars; doors: axes with a door instead of a window;
    passages: (x, width, height) of open arches; rows: which rows of windows there are; plain: for sides that are only seen from afar, frames around the tall windows only."""
    s = STYLES[style]
    free = [x for x in axes if all(abs(x - p[0]) > p[1] / 2 + 0.9 for p in passages)]
    g = [shape(s["g"], x) if x not in doors else arched(x, 0.05, 2.3, 4.1, fill="door", n=7) for x in free] if "g" in rows else []
    holes = [arched(x, z0, w, h - z0, fill="open", n=9) for x, w, h in passages]
    a, b = [shape(s["a"], x) for x in axes] if "a" in rows else [], [shape(s["b"], x) for x in axes] if "b" in rows else []
    if k.lod == 2:
        with k.use(s["rust"]):
            wall(k, L, GF - z0, holes, z=z0, depth=1.0)
        with k.use(s["wall"]):
            wall(k, L, upper - GF, (a + b) if style == "river" or L > 40 else [], z=GF, glass=glass)
        return
    with k.use(s["rust"]):
        wall(k, L, GF - z0, g + holes, z=z0, depth=0.42, glass=glass, back=1.2)
    with k.use(s["wall"]):
        wall(k, L, upper - GF, a + b, z=GF, depth=0.36, glass=glass)
    if k.lod == 0:
        for o in a:
            frame(k, o, 0.2, 0.06, "trim", sill=0 if plain else 0.2, key=s["a"][0] == "arch" and not plain, edge=False)
        for o in b if not plain else ():
            frame(k, o, 0.17, 0.05, "trim", sill=0.14, edge=False)
        for x in axes if "a" in rows and not plain else ():
            z = s["a"][3] + s["a"][2] + 0.62
            if s["hoods"] == "arc":
                hood(k, x, z, 2.7, 0.3, 0.2, "curve")
            else:
                hood(k, x, z, 2.7, 0.34, 0.2, s["hoods"])
        for x, w, h in passages:
            frame(k, arched(x, 0, w, h, n=9), 0.45, 0.14, "trim", key=True)
    for x in pil or ():
        pilaster(k, x, MAIN, ENT - MAIN)


PASSAGE = (3, 3.0, 4.4)                                               # way from the outer court to the terrace (w59719025 of the map): arch of the arcade at which it ends, width, height


def loggia(k, a, b, n, proj, back, style="river", arches=True, urns=True, arcade="pale", width=2.45, through=None):
    """Open arcade with a row of tall columns above it, in the frame of the wall: from x = a to b, n axes, standing out by proj and going in by back metres.
    through: passage that ends in the wall behind the arches, as PASSAGE"""
    s, w = STYLES[style], b - a
    ax, step, y0 = spread(a, b, n), w / n, -proj
    z0 = -1.6
    holes = [arched(x - a, z0, width, 4.15 - z0, fill="open", n=9) for x in ax] if arches else []
    with k.at(a, y0), k.use(arcade):
        wall(k, w, MAIN - z0, holes, z=z0, depth=0.7, back=0.7)       # one can stand behind the arches, so the piers have backs
        if k.lod == 0:
            for x in ax:
                frame(k, arched(x - a, 0, width, 4.15, n=9), 0.34, 0.1, "trim", key=True)
    with k.use(arcade):
        if proj:
            for x, d in ((a, 1), (b, -1)):
                q = [[x, 0, z0], [x, y0, z0], [x, y0, MAIN], [x, 0, MAIN]]
                k.face(q if d > 0 else q[::-1])
    with k.use(s["rust"]):                                          # behind the arches
        with k.at(a, back):
            i, w_, h_ = through or (None, 0, 0)
            way = [arched(ax[i] - a, z0, w_, h_ - z0, fill="open", n=9)] if through else []
            wall(k, w, GF - z0, [shape(s["g"], x - a) for j, x in enumerate(ax) if j != i] + way, z=z0, depth=0.3, back=1.2 if through else None)
        for x, d in ((a, 1), (b, -1)):
            q = [[x, y0 + 0.02, z0], [x, back, z0], [x, back, GF], [x, y0 + 0.02, GF]]
            k.face(q if d > 0 else q[::-1])
        quad(k, [a, back, GF - 0.2], [b, back, GF - 0.2], [b, y0 + 0.7, GF - 0.2], [a, y0 + 0.7, GF - 0.2])
    with k.use("slabs"):
        quad(k, [a, y0, MAIN], [b, y0, MAIN], [b, back, MAIN], [a, back, MAIN])
        lip = 0.1 if proj else 0.0                                   # under a loggia that stands out the terrace goes on up to 0.1 m before the wall
        quad(k, [a, -lip, 0.0], [b, -lip, 0.0], [b, back, 0.0], [a, back, 0.0])
    with k.use(s["wall"]), k.at(a, back):
        ab = [shape(s["a"], x - a) for x in ax] + [shape(s["b"], x - a) for x in ax]
        wall(k, w, ENT - MAIN, ab, z=MAIN, depth=0.3)
        for o in ab if k.lod == 0 else ():
            frame(k, o, 0.18, 0.06, "trim", sill=0.16, edge=False)
        for x in ax:
            hood(k, x - a, 11.05, 2.6, 0.26, 0.18, "curve")
    with k.use(s["wall"]):
        for x, d in ((a, 1), (b, -1)):
            q = [[x, 0, MAIN], [x, back, MAIN], [x, back, ENT], [x, 0, ENT]]
            k.face(q if d > 0 else q[::-1])
    with k.use("trim"):
        quad(k, [a, back, ENT], [b, back, ENT], [b, y0, ENT], [a, y0, ENT])       # ceiling
        yc = y0 + 0.75
        for i in range(n + 1):
            x = a + i * step + (0.6 if i == 0 else -0.6 if i == n else 0)
            if k.lod < 2:
                k.box(1.35, 1.35, 1.0, x, yc, MAIN)
            column(k, ENT - MAIN - 1.0, 0.52, x, yc, MAIN + 1.0)
            if i < n and k.lod < 2:
                x1 = a + (i + 1) * step + (-0.6 if i + 1 == n else 0)
                rail(k, [(x + 0.67, yc), (x1 - 0.67, yc)], 1.0, MAIN, w=0.3, posts=False, mat="trim")
    return ax


ENTABLATURE = [(0, 0), (0.12, 0.04), (0.12, 0.72), (0.2, 0.8), (0.2, 1.0), (0.42, 1.12), (0.46, 1.2), (0.95, 1.3), (0.95, 1.58), (1.06, 1.76), (1.08, 1.86), (0, 2.0)]


def entablature(k, path, closed=False, z=ENT, scale=1.0):
    p = ENTABLATURE if k.lod == 0 else [(0, 0), (0.15, 0.05), (0.2, 1.05), (1.0, 1.3), (1.05, 1.85), (0, 2.0)] if k.lod == 1 else [(0, 0.9), (1.0, 1.5), (0, 2.0)]
    with k.use("trim"):
        k.sweep([(a * scale, b * scale) for a, b in p], path, closed, z)


def strings(k, path, closed=False, gates=()):
    """String course over the ground floor and plinth at the foot. gates: (x, y, width) of passages and doors, where the plinth stops."""
    if k.lod == 2:
        return
    with k.use("trim"):
        k.sweep([(0, 0), (0.3, 0.12), (0.34, 0.3), (0.34, 0.5), (0.1, 0.6), (0, 0.62)] if k.lod == 0 else [(0, 0), (0.33, 0.2), (0.33, 0.5), (0, 0.6)], path, closed, GF)
        if k.lod == 0:
            for q in gapped(path, [(x, y, w + 0.7) for x, y, w in gates], closed) if gates else [path]:
                k.sweep([(0, 0), (0.22, 0), (0.22, 0.75), (0.1, 0.9), (0, 0.9)], q, closed and not gates, 0.0)


def tall_block(k, x0, x1, y0, y1, axes, side=5, back=True):
    """Attic storey, railing and steep roof with small windows over one of the two big blocks."""
    poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for e, (p, q) in enumerate(zip(poly, poly[1:] + poly[:1])):
        with k.along(p, q, COR) as L:
            ax = axes if e == 0 else spread(1.5, L - 1.5, 11) if e == 2 else spread(1.5, L - 1.5, 7)
            op = [segmental(x, 1.15, 1.6, 2.4, n=3) for x in ax]
            with k.use("ochre"):
                wall(k, L, ATT - COR, op, depth=0.3) if k.lod < 2 or e == 0 else wall(k, L, ATT - COR)
            if k.lod == 0 and e != 2:
                for o in op:
                    frame(k, o, 0.18, 0.05, "trim", sill=0.14, key=e == 0, edge=False)
            if k.lod < 2:
                edges = [0.45] + [(a + b) / 2 for a, b in zip(ax[:-1], ax[1:])] + [L - 0.45]
                for x in edges:
                    pilaster(k, x, 0.3, ATT - COR - 0.4, 0.75, 0.16, cap=False)
    with k.use("trim"):
        k.cornice(poly, 0.75, 0.85, ATT - 0.6, closed=True)
        k.flat(poly, ATT + 0.1) if k.lod == 0 else None
    rail(k, poly, RAIL - ATT, ATT + 0.15, post=6.4, closed=True)
    inner = [(x0 + 1.5, y0 + 1.5), (x1 - 1.5, y0 + 1.5), (x1 - 1.5, y1 - 1.5), (x0 + 1.5, y1 - 1.5)]
    mansard(k, inner, ATT + 0.1, 5.1, 2.3, 2.6)
    for e, (p, q) in enumerate(zip(inner, inner[1:] + inner[:1])):
        with k.along(p, q, ATT) as L:
            for x in (spread(1.2, L - 1.2, 11) if e in (0, 2) else spread(1.0, L - 1.0, 6)):
                dormer(k, x, 1.25, d=1.9, kind="flat")
    if k.lod == 0:
        with k.use("copper"):
            for x in (x0 + 17.5, x1 - 17.5):
                k.lathe([(0.3, 0), (0.12, 0.4), (0.28, 0.8), (0.1, 1.2), (0.03, 2.2), (0, 2.25)], 7, x, (y0 + y1) / 2, 30.5)


def river_front(k):
    """The front to the Danube from the south wing to the north wing."""
    # big blocks: 4 axes, 5 open axes with columns, 4 axes
    for x0, x1 in ((-85.2, -23.4), (47.0, 106.5)):
        L = x1 - x0
        side = 0.5 * (L - 5 * 4.42)
        left, mid, right = spread(1.5, side - 0.1, 4), spread(side, L - side, 5), spread(L - side + 0.1, L - 1.5, 4)
        pl = [0.6] + [(a + b) / 2 for a, b in zip(left[:-1], left[1:])] + [side - 0.7]
        with k.along((x0, -74.6), (x1, -74.6)):
            front(k, side, left, "river", pl)
            with k.at(L - side):
                front(k, side, [x - L + side for x in right], "river", [side - x for x in pl])
            arches = loggia(k, side, L - side, 5, 1.3, 1.9)
            with k.use("trim"):
                quad(k, [side, -1.3, COR], [L - side, -1.3, COR], [L - side, 0.1, COR], [side, 0.1, COR])
                quad(k, [side, 1.9, ENT], [side, -1.3, ENT], [side, -1.3, ENT + 0.01], [side, 1.9, ENT + 0.01])
            rail(k, [(side, 0), (side, -1.05), (L - side, -1.05), (L - side, 0)], 1.1, COR, post=4.42)
        tall_block(k, x0, x1, -74.6, -42.5, left + mid + right)
        path = [(x0, -53.3 if x0 < 0 else -60.0), (x0, -74.6), (x0 + side, -74.6), (x0 + side, -75.9), (x1 - side, -75.9), (x1 - side, -74.6), (x1, -74.6), (x1, -59.5 if x0 < 0 else -56.5)]
        entablature(k, path); strings(k, path, gates=[(x0 + x, -75.9, 2.45) for x in arches])
        for p, q, n in (((x0, path[0][1]), (x0, -74.6), 4 if x0 < 0 else 3), ((x1, -74.6), (x1, path[-1][1]), 3 if x0 < 0 else 4)):
            with k.along(p, q) as S:
                ax = spread(1.4, S - 1.4, n)
                front(k, S, ax, "river", [0.6] + [(a + b) / 2 for a, b in zip(ax[:-1], ax[1:])] + [S - 0.6])
    # wings beside the dome: arcade and columns, attic storey set back
    for x0, x1, y, through in ((-23.4, 0.5, -59.5, None), (23.9, 47.0, -60.0, PASSAGE)):
        with k.along((x0, y), (x1, y)) as L:
            ax = loggia(k, 0, L, 5, 0, 3.6, arcade="rust", width=2.2, through=through)
            with k.use("trim"):
                quad(k, [0, 0, COR], [L, 0, COR], [L, 3.6, COR], [0, 3.6, COR])
            rail(k, [(0, 0.3), (L, 0.3)], 1.1, COR, post=L / 5)
            for i in range(1, 5):
                urn(k, i * L / 5, 0.3, COR + 1.1, 1.3)
            with k.at(0, 3.6, COR):
                op = [segmental(x, 1.2, 1.6, 2.3, n=3) for x in ax]
                with k.use("ochre"):
                    wall(k, L, ATT - COR, op, depth=0.3)
                for o in op:
                    frame(k, o, 0.18, 0.05, "trim", sill=0.14, edge=False)
                for i in range(6):
                    pilaster(k, min(max(i * L / 5, 0.5), L - 0.5), 0.3, ATT - COR - 0.4, 0.75, 0.16, cap=False)
            with k.use("trim"):
                k.cornice([(0, 3.6), (L, 3.6)], 0.75, 0.85, ATT - 0.6)
            rail(k, [(0, 3.7), (L, 3.7)], RAIL - ATT, ATT + 0.15)
        path = [(x0, y), (x1, y)]
        entablature(k, path); strings(k, path, gates=[(x0 + x, y, 2.2) for x in ax])                      # one walks in under every arch: photos 03 to 05


def gable(k, w, h, d, out=0.8, t=0.5, mat="trim", field=None, z=0.0):
    """Triangular gable over columns: centred on x, its field at y = 0, reaching back d metres; the sloping cornice stands out by `out`."""
    a = w / 2
    with k.use(field or mat):
        k.face([[-a + out, 0, z], [a - out, 0, z], [0, 0, z + h * (1 - out / a)]])
    slope = h / a
    with k.use(mat):
        for s in k.mirrored("x"):
            tz = t * math.hypot(1, slope)
            o, low, edge = -out, z + h - tz, z + tz * 0.45                                           # front, underside at the tip, top at the corner
            quad(k, [0, o, low], [a, o, z], [a, o, edge], [0, o, z + h])                             # front of the sloping cornice
            quad(k, [0, o, z + h], [a, o, edge], [a, d, edge], [0, d, z + h])                        # its top, which is the roof
            quad(k, [a, o, z], [a, d, z], [a, d, edge], [a, o, edge])
            quad(k, [0, o, low], [0, 0.02, low], [a, 0.02, z], [a, o, z])                            # underside
            if k.lod == 0:
                n = int(a / 0.75)
                for i in range(n):                                  # small blocks under the slope
                    x = (i + 0.5) * a / n
                    k.box(0.28, out * 0.6, 0.22, x, -out * 0.35, low - x * (low - z) / a - 0.2, top=False)
        k.face([[a, d, z], [-a, d, z], [-a, d, z + 0.2], [0, d, z + h], [a, d, z + 0.2]])


def pavilion(k):
    """The middle of the river front: three doors, six tall columns under a triangular gable, rounded corners and the block that carries the drum."""
    x0, x1, yf, yw = 0.5, 23.9, -64.1, -61.2
    c = (x0 + x1) / 2
    with k.along((x0, yf), (x1, yf)) as L:
        doors = [arched(L / 2 + i * 4.75, 0.02, 3.3, 4.5, n=9) for i in (-1, 0, 1)]
        with k.use("rust"):
            wall(k, L, MAIN + 1.6, doors, z=-1.6, depth=0.8, glass="glassdoor")
        for o in doors:
            frame(k, o, 0.4, 0.12, "trim", key=True)
        with k.use("trim"):
            for i, z in enumerate((0.28, 0.14, 0.0)) if k.lod == 0 else ():
                k.box(L - 6 + i * 0.8, 1.1 + i * 0.4, 0.14, L / 2, -(1.1 + i * 0.4) / 2, z)
            for x in (1.9, 5.05, 9.45, L - 9.45, L - 5.05, L - 1.9):
                if k.lod == 0:
                    with k.use("iron"):
                        k.box(0.22, 0.3, 0.5, x, -0.2, 3.2, bottom=True)
        if k.lod == 0:
            for x in (3.4, L - 3.4):                                # posters of the gallery beside the doors
                with k.use("poster"):
                    k.box(2.3, 0.08, 2.6, x, -0.05, 1.1)
    with k.use("rust"):
        for x, y in ((x0, -59.5), (x1, -60.0)):
            q = [[x, y, -1.6], [x, yf, -1.6], [x, yf, MAIN], [x, y, MAIN]]
            k.face(q if x < c else q[::-1])
    with k.use("slabs"):
        k.flat([(x0, yf), (x1, yf), (x1, yw), (x0, yw)], MAIN)
    with k.along((x0, yw), (x1, yw)) as L:
        ax = [L / 2 + i * 4.42 for i in (-1, 0, 1)]
        op = [shape(STYLES["river"]["a"], x) for x in ax] + [shape(STYLES["river"]["b"], x) for x in ax]
        with k.use("ochre"):
            wall(k, L, ATT - MAIN, op, z=MAIN, depth=0.35)
        for o in op:
            frame(k, o, 0.2, 0.12, "trim", sill=0.18, key=True)
        for x in ax:
            hood(k, x, 11.0, 2.9, 0.42, 0.22, "curve")
        # columns: pairs at the ends, single ones between the windows
        cols = [L / 2 + s for s in (-8.55, -6.75, -2.21, 2.21, 6.75, 8.55)]
        y = -1.95
        for x in cols:
            with k.use("trim"):
                if k.lod < 2:
                    k.box(1.4, 1.4, 1.0, x, y, MAIN)
                column(k, ENT - MAIN - 1.0, 0.56, x, y, MAIN + 1.0)
            pilaster(k, x, MAIN + 0.9, ENT - MAIN - 0.9, 0.9, 0.2)
        for a, b in zip(cols[:-1], cols[1:]):
            rail(k, [(a + 0.7, y), (b - 0.7, y)], 1.0, MAIN, w=0.3, posts=False)
        w = 19.6
        a, b = L / 2 - w / 2, L / 2 + w / 2
        with k.use("trim"):
            k.box(w, 2.9, COR - ENT, L / 2, -1.45, ENT, bottom=True)
        entablature(k, [(a, 0), (a, -2.9), (b, -2.9), (b, 0)])
        with k.at(L / 2, -2.9, COR):
            gable(k, w + 1.6, 3.9, 3.0)
        for i in (-1, 1):                                           # blank panels beside the gable
            for x in (7.6, 9.6):
                pilaster(k, L / 2 + i * x, COR + 0.3, ATT - COR - 0.9, 0.8, 0.18, cap=False)
    # corners: three-quarter towers that run up to the top
    for x, d in ((x0 + 1.5, 1), (x1 - 1.5, -1)):
        with k.use("ochre"):
            k.lathe([(1.55, MAIN), (1.55, ATT)], 14, x, yw + 0.35, 0)
        with k.use("trim"):
            k.lathe([(1.7, 0), (1.95, 0.6), (1.95, 1.0), (1.6, 1.2)], 14, x, yw + 0.35, MAIN) if k.lod == 0 else None
            for z, s in ((ENT, 1.0), (ATT - 0.75, 0.6)) if k.lod < 2 else ():
                k.lathe([(1.55 + p * s, q * s) for p, q in ENTABLATURE], 14, x, yw + 0.35, z)
            k.lathe([(1.75, ATT), (1.75, RAIL), (0, RAIL)], 14, x, yw + 0.35, 0.1)
    body = [(x0, yw + 0.2), (x1, yw + 0.2), (x1, -39.0), (x0, -39.0)]
    with k.use("ochre"):
        for p, q in zip(body[1:], body[2:] + body[:1]):
            with k.along(p, q, COR) as L:
                wall(k, L, ATT - COR + 0.1)
        for x, y in ((x0, -59.5), (x1, -60.0)):
            q = [[x, y + 3.6, MAIN], [x, yw, MAIN], [x, yw, ATT], [x, y + 3.6, ATT]]
            k.face(q if x < c else q[::-1])
    with k.use("trim"):
        k.cornice([body[3], body[0], body[1], body[2]], 0.7, 0.85, ATT - 0.6)
        k.prism([(x0 + 0.2, yw + 0.1), (x1 - 0.2, yw + 0.1), (x1 - 0.2, -39.2), (x0 + 0.2, -39.2)], ATT + 0.1, RAIL)
        if k.lod == 0:                                              # empty stand for the crown over the gable
            with k.at(c, yw + 0.1, RAIL):
                k.plate([(-3.4, 0), (3.4, 0), (3.4, 0.5), (2.2, 0.8), (1.5, 1.9), (-1.5, 1.9), (-2.2, 0.8), (-3.4, 0.5)], 1.2)


DOME = (12.2, -49.6)


def ribs(k, x, y, z, r, h, t1, angles, w=0.42, d=0.17, n=8):
    """Raised bands from the foot of the dome to its crown."""
    t = np.linspace(0, t1, max(4, k.seg(n)) + 1)
    for a in angles:
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        side = np.array([-s, c, 0]) * w / 2
        P = np.array([[x + r * math.cos(u) * c, y + r * math.cos(u) * s, z + h * math.sin(u)] for u in t])
        O = np.array([[math.cos(u) / r * c, math.cos(u) / r * s, math.sin(u) / h] for u in t])
        O = O / np.linalg.norm(O, axis=1)[:, None] * d
        fade = np.linspace(1, 0.62, len(t))[:, None]
        L, R = P - side * fade, P + side * fade
        for i in range(len(P) - 1):
            j = i + 1
            quad(k, L[i] + O[i], R[i] + O[i], R[j] + O[j], L[j] + O[j]); quad(k, R[i], R[j], R[j] + O[j], R[i] + O[i]); quad(k, L[i], L[i] + O[i], L[j] + O[j], L[j])


def dome(k):
    """Drum with eight pairs of columns and eight windows, attic with round windows, ribbed copper dome, lantern and spire."""
    x, y = DOME
    with k.at(x, y):
        with k.use("drumstone"):
            k.lathe([(11.7, RAIL - 0.3), (11.7, 25.3), (11.3, 25.5), (11.3, 26.7), (11.5, 26.8), (11.5, 27.1), (9.0, 27.15)], 32)
            if k.lod:
                k.lathe([(9.0, 27.1), (9.0, 36.4)], 24)
            else:                                                   # eight bays, each with a tall arched and a small square window
                for a in k.ring(8, 9.0 * math.cos(math.radians(22.5)) + 0.35, 270):
                    w = 7.24
                    with k.at(-w / 2):
                        op = [arched(w / 2, 28.0, 1.55, 3.3, n=8), rect(w / 2, 33.1, 1.35, 1.6)]
                        k.wall(w, 9.4, op, z=27.1, depth=0.4, glass="glass")
                        for o in op:
                            frame(k, o, 0.22, 0.06, "drumstone", sill=0.18, key=True, edge=False)
                        k.box(5.0, 0.2, 0.25, w / 2, -0.05, 32.1, bottom=True)
                        rail(k, [(w / 2 - 1.3, -0.35), (w / 2 + 1.3, -0.35)], 0.9, 27.15, w=0.2, posts=False)
            if k.lod == 2:
                k.lathe([(11.3, 27.1), (10.6, 27.2), (10.6, 36.2), (11.3, 36.3), (11.3, 37.8), (9.4, 37.9)], 16)
            for a in k.ring(8, 0, 292.5) if k.lod < 2 else ():      # pairs of columns with their own piece of beam
                with k.at(0, -10.35):
                    k.box(4.0, 2.2, 0.9, 0, 0.6, 27.1)
                    for s in (-1, 1):
                        column(k, 8.2, 0.5, s * 1.05, 0, 28.0, n=7)
                    if k.lod == 0:
                        for s in (-1, 1):
                            k.box(0.9, 0.25, 8.2, s * 1.05, 1.2, 28.0)
                    k.box(3.6, 2.9, 0.95, 0, 0.85, 36.2, bottom=True)
                    if k.lod < 2:
                        k.sweep([(0, 0), (0.12, 0.1), (0.55, 0.22), (0.6, 0.62), (0, 0.72)], [(-1.8, 1.6), (-1.8, -0.6), (1.8, -0.6), (1.8, 1.6)], z=37.15)
                        k.box(3.7, 2.4, 0.12, 0, 0.5, 37.75)
                    k.box(3.1, 1.9, 1.5, 0, 1.0, 37.85)
            k.lathe([(9.0, 36.2), (9.25, 36.25), (9.25, 37.0), (9.35, 37.1), (9.95, 37.3), (10.0, 37.75), (9.3, 37.85), (9.3, 40.0), (9.5, 40.1), (9.95, 40.3), (10.0, 40.65), (9.2, 40.8)] if k.lod < 2 else [(9.3, 37.8), (9.4, 40.0), (10.0, 40.4), (9.2, 40.8)], 36)
        if k.lod < 2:
            for a in k.ring(8, 9.32, 270):                          # round windows in the attic
                with k.at(0, 0.0, 39.0):
                    with k.use("glass"):
                        o = round_(0, 0, 0.55, n=10)[0]
                        k.mesh([[p, -0.07, q] for p, q in np.asarray(o.exterior.coords)[:-1]], [[0, i, i + 1] for i in range(1, 9)], uv=np.asarray(o.exterior.coords)[:-1], aux=0.5)
                    if k.lod == 0:
                        with k.use("drumstone"):
                            frame(k, round_(0, 0, 0.55, n=10), 0.2, 0.1, edge=False)
        h, r = 12.8, 9.15
        with k.use("domecopper"):
            t1 = math.acos(1.9 / r)
            k.lathe([(r * math.cos(t), 40.75 + h * math.sin(t)) for t in np.linspace(0, t1, k.seg(11, 5) + 1)], 40, crease=80)
            if k.lod < 2:
                ribs(k, 0, 0, 40.75, r, h, t1, [22.5 + 45 * i + d for i in range(8) for d in (-6.2, 6.2)])
            zt = 40.75 + h * math.sin(t1)
            k.lathe([(2.0, zt - 0.1), (1.7, zt + 0.9), (2.4, zt + 1.7), (0.4, zt + 2.95), (0.45, zt + 3.7), (0, zt + 8.6)] if k.lod == 2 else [(1.95, zt - 0.1), (2.1, zt + 0.15), (1.75, zt + 0.35), (1.7, zt + 0.9), (2.35, zt + 1.5), (2.45, zt + 1.75), (1.9, zt + 1.85), (1.5, zt + 2.3), (0.7, zt + 2.75), (0.35, zt + 2.95), (0.3, zt + 3.4),
                     (0.5, zt + 3.7), (0.3, zt + 4.0), (0.12, zt + 4.2), (0.06, zt + 7.5), (0, zt + 8.6)], 12, crease=40)
            if k.lod == 0:
                for a in k.ring(12, 1.72):
                    k.box(0.22, 0.3, 0.75, 0, 0, zt + 0.35)


def curved_roof(k, poly, profile, mat="copper", cap=True):
    """Roof over a rectangle whose sides follow a curve: profile = [(way in from the edge, height), ...]."""
    p = Polygon(poly)
    rings = []
    for inset, z in profile:
        c = np.asarray((p.buffer(-inset, join_style="mitre") if inset > 1e-6 else p).exterior.coords)[:-1]
        rings.append((np.array([min(c, key=lambda t: np.hypot(*(t - s))) for s in np.asarray(poly, float)]), z))
    with k.use(mat):
        for (a, za), (b, zb) in zip(rings[:-1], rings[1:]):
            for i in range(len(a)):
                j = (i + 1) % len(a)
                quad(k, [*a[i], za], [*a[j], za], [*b[j], zb], [*b[i], zb])
        if cap:
            k.flat(rings[-1][0], rings[-1][1])


def cap_roof(k, x0, x1, y0, y1, z=COR + 0.1, h=4.2, window=True, mat="slate"):
    """The small steep roofs with copper tops over the corners of the court wings."""
    poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    b = mansard(k, poly, z, h, 1.7, 1.5, slate=mat)
    if window:
        for p, q in zip(poly, poly[1:] + poly[:1]):
            with k.along(p, q, z) as L:
                dormer(k, L / 2, 1.0, 1.5, 1.9, 1.5, kind="curve")
    if k.lod == 0:
        with k.use("copper"):
            c = np.mean(b, 0)
            k.lathe([(0.35, 0), (0.12, 0.3), (0.3, 0.75), (0.06, 1.2), (0, 2.0)], 7, *c, z + h + 1.6)


def between(ax, L, e=0.65):
    return [e] + [(a + b) / 2 for a, b in zip(ax[:-1], ax[1:])] + [L - e]


def passage(k, x, w, h, depth, mat="rustlight", y0=1.0):
    """Vaulted way through a wing, seen in the frame of the wall where it begins."""
    if k.lod == 2:
        return
    a, r = np.linspace(0, math.pi, k.seg(8, 4) + 1), w / 2
    with k.use(mat):
        for s in (-1, 1):
            q = [[x + s * r, y0, -1.0], [x + s * r, depth - y0, -1.0], [x + s * r, depth - y0, h - r], [x + s * r, y0, h - r]]
            k.face(q[::-1] if s > 0 else q)
        for t0, t1 in zip(a[:-1], a[1:]):
            p, q = (x + r * math.cos(t0), h - r + r * math.sin(t0)), (x + r * math.cos(t1), h - r + r * math.sin(t1))
            quad(k, [p[0], y0, p[1]], [q[0], y0, q[1]], [q[0], depth - y0, q[1]], [p[0], depth - y0, p[1]])
    k.lamp(x, depth / 2, h - 1.2, 9)


def court_wing(k, p, q, n, style="court", roof=True, **kw):
    """Front of a wing with n axes, with railing on the main cornice."""
    with k.along(p, q) as L:
        ax = spread(0.9, L - 0.9, n)
        front(k, L, ax, style, between(ax, L), **kw)
    return ax


def lion_court(k):
    """The four fronts of the Lion court; the river wing has a middle part with nine tall windows and a portico of four columns."""
    x0, x1, y0, y1 = -93.8, -12.1, -37.7, 25.1
    if k.lod == 2:                                                    # a closed court: plain walls are enough from far away
        ring = [(x1, y0), (x0, y0), (x0, y1), (-69.6, y1), (-69.6, 18.8), (-33.9, 18.8), (-33.9, y1), (x1, y1), (x1, y0)]
        for p, q in zip(ring[:-1], ring[1:]):
            with k.along(p, q) as L, k.use("cream"):
                k.wall(L, COR + 3.2, z=-1.2)
        return
    # towards the river: 5 axes, 9 with tall windows, 5 axes
    a, b = -71.7, -34.3
    with k.along((x1, y0), (x0, y0)) as L:
        u, v = x1 - b, x1 - a
        s = spread(0.6, u, 5)
        front(k, u, s, "court", between(s, u))
        with k.at(v):
            t = spread(0, L - v - 0.6, 5)
            front(k, L - v, t, "court", between(t, L - v))
        w = v - u
        st = STYLES["hall"]
        with k.at(u, -0.9):
            ax = spread(0.5, w - 0.5, 9)
            g = [shape(st["g"], x) for x in ax[:3] + ax[6:]] + [arched(x, 0.05, 2.2, 4.0, fill="door", n=7) for x in ax[3:6]]
            with k.use("rustlight"):
                wall(k, w, GF + 1.6, g, z=-1.6, depth=0.45, door="glassdoor")
                for x, d in ((0, 1), (w, -1)):
                    f = [[x, 0.9, -1.6], [x, 0, -1.6], [x, 0, GF], [x, 0.9, GF]]
                    k.face(f if d > 0 else f[::-1])
            ab = [shape(st["a"], x) for x in ax] + [shape(st["b"], x) for x in ax]
            with k.use("cream"):
                wall(k, w, COR - GF, ab, z=GF, depth=0.4)
                for x, d in ((0, 1), (w, -1)):
                    f = [[x, 0.9, GF], [x, 0, GF], [x, 0, COR], [x, 0.9, COR]]
                    k.face(f if d > 0 else f[::-1])
            for o in ab:
                frame(k, o, 0.18, 0.06, "trim", sill=0.16 if o[0].area > 2 else 0, edge=False)
            for x in ax:
                hood(k, x, 12.05, 2.7, 0.32, 0.2, "curve")
            for x in between(ax, w)[:3] + between(ax, w)[7:]:
                pilaster(k, x, MAIN, ENT - MAIN)
            c = between(ax, w)[3:7]                                 # portico
            with k.use("rustlight"):
                for x in c:
                    k.box(1.5, 2.0, MAIN + 1.0, x, -1.0, -1.0)
                k.box(c[3] - c[0] + 1.5, 2.0, 0.7, (c[0] + c[3]) / 2, -1.0, GF - 0.1, bottom=True)
            with k.use("trim"):
                for x in c:
                    k.box(1.3, 1.3, 1.0, x, -1.2, MAIN)
                    column(k, ENT - MAIN - 1.0, 0.52, x, -1.2, MAIN + 1.0)
                k.box(c[3] - c[0] + 1.5, 1.95, COR - ENT, (c[0] + c[3]) / 2, -0.98, ENT, bottom=True)
                for p, q in zip(c[:-1], c[1:]):
                    rail(k, [(p + 0.65, -1.2), (q - 0.65, -1.2)], 1.0, MAIN, w=0.3, posts=False)
                if k.lod == 0:
                    for i, x in enumerate(c):
                        k.box(0.8, 0.8, 1.3, x, -1.2, COR)
                        k.statue(2.3, ("robe", "standing", "raised", "robe")[i], x, -1.2, COR + 1.3, tris=220)
        path = [(0, 0), (u, 0), (u, -0.9), (u + c[0] - 0.75, -0.9), (u + c[0] - 0.75, -2.85), (u + c[3] + 0.75, -2.85), (u + c[3] + 0.75, -0.9), (v, -0.9), (v, 0), (L, 0)]
        entablature(k, path); strings(k, [(0, 0), (u, 0), (u, -0.9), (v, -0.9), (v, 0), (L, 0)], gates=[(u + x, -0.9, 2.2) for x in ax[3:6]])
        rail(k, [(0, 0.35), (u + 0.35, 0.35), (u + 0.35, -0.55), (v - 0.35, -0.55), (v - 0.35, 0.35), (L, 0.35)], 1.15, COR, post=6.4)
        if k.lod == 0:                                              # stone gable with a window over the middle of the attic
            with k.at(L / 2 + 0.6, 4.6, ATT):
                with k.use("trim"):
                    k.wall(4.4, 4.6, [arched(2.2, 1.3, 1.2, 2.0)], x=-2.2, depth=0.4, outline=[(-2.2, 0), (2.2, 0), (2.2, 0.8), (1.5, 1.6), (1.4, 3.4), (0.7, 4.3), (-0.7, 4.3), (-1.4, 3.4), (-1.5, 1.6), (-2.2, 0.8)])
                    k.plate([(-1.6, 3.4), (1.6, 3.4), (0.8, 4.4), (0, 4.9), (-0.8, 4.4)], 0.5, -0.25)
    # towards the museum (south), the library (west) and the gate (north)
    with k.along((x0, y0), (x0, y1)) as L:
        ax = spread(0.9, L - 0.9, 14)
        gate = 42.0
        front(k, L, ax, "court", between(ax, L), passages=[(gate, 3.0, 4.4)])
        passage(k, gate, 3.0, 4.4, 15.0)
        with k.at(31.4, -1.0):                                      # entrance of the museum: portal, balcony, bronze groups
            with k.use("rustlight"):
                k.wall(7.6, 7.1, [arched(0, -0.6, 3.0, 5.4, fill="door", n=9)], x=-3.8, z=-1.2, depth=0.6, door="glassdoor")
                for s in (-1, 1):
                    f = [[s * 3.8, 0, -1.2], [s * 3.8, 1, -1.2], [s * 3.8, 1, MAIN], [s * 3.8, 0, MAIN]]
                    k.face(f if s > 0 else f[::-1])
            with k.use("trim"):
                k.lathe([(0, MAIN - 0.75), (1.6, MAIN - 0.7), (2.5, MAIN - 0.15), (2.6, MAIN)], 14, 0, 0.6, 0, 180, 360)
                k.flat([(-3.8, 0), (3.8, 0), (3.8, 1), (-3.8, 1)], MAIN)
                k.flat([(2.6 * math.cos(t), 0.6 + 2.6 * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 13)], MAIN)
                if k.lod < 2:
                    rail(k, [(2.4 * math.cos(t), 0.6 + 2.4 * math.sin(t)) for t in np.linspace(math.pi * 1.02, 1.98 * math.pi, 7)], 1.0, MAIN, w=0.26, posts=False)
                for s in (-1, 1):
                    for x in (3.2, 5.1):
                        column(k, ENT - MAIN, 0.6, s * x, 0.25, MAIN)
                    k.box(2.6, 1.5, 1.9, s * 5.2, -1.5, 0)
            with k.use("bronze"):
                for s in (-1, 1) if k.lod == 0 else ():
                    k.statue(3.3, "wings", s * 5.2, -1.3, 2.6, tris=520)
                    k.statue(2.0, "seated", s * 4.6, -1.9, 1.9, yaw=20 * s, tris=220); k.statue(1.9, "standing", s * 5.8, -1.95, 1.9, yaw=-20 * s, tris=220)
    with k.along((x1, y1), (x1, y0)) as L:
        ax = spread(0.9, L - 0.9, 14)
        front(k, L, ax, "court", between(ax, L), passages=[(23.5, 4.6, 5.0)])
    for p, q, n in (((x0, 25.1), (-69.6, 25.1), 5), ((-69.6, 18.8), (-33.9, 18.8), 8), ((-33.9, 25.1), (x1, 25.1), 5)):
        court_wing(k, p, q, n, "hall" if n == 8 else "court", doors=())
    for p, q in (((-69.6, 25.1), (-69.6, 18.8)), ((-33.9, 18.8), (-33.9, 25.1))):
        court_wing(k, p, q, 1)
    entablature(k, [(x1, y1), (x1, y0)]); strings(k, [(x1, y1), (x1, y0)], gates=[(x1, y1 - 23.5, 4.6)])
    west = [(x0, y0), (x0, y1), (-69.6, y1), (-69.6, 18.8), (-33.9, 18.8), (-33.9, y1), (x1, y1)]
    entablature(k, west); strings(k, west, gates=[(x0, y0 + 42.0, 3.0)])
    rail(k, [(x1 + 0.35, y1), (x1 + 0.35, y0)], 1.15, COR, post=6.4)
    rail(k, [(x0 - 0.35, y0), (x0 - 0.35, y1 + 0.35), (-69.95, y1 + 0.35), (-69.95, 19.15), (-33.55, 19.15), (-33.55, y1 + 0.35), (x1, y1 + 0.35)], 1.15, COR, post=6.4)


def south_wing(k):
    """Building E, the museum: plain fronts to the river and to the south, two corners with copper tops."""
    legs = [((-143.1, -53.3), (-85.2, -53.3), 14), ((-143.1, -45.8), (-143.1, -53.3), 1), ((-169.8, -45.8), (-143.1, -45.8), 6), ((-169.8, -26.6), (-169.8, -45.8), 4),
            ((-142.4, -26.5), (-169.8, -26.6), 6), ((-142.4, -4.9), (-142.4, -26.5), 5), ((-108.8, -4.8), (-142.4, -4.9), 8), ((-108.8, 70.9), (-108.8, -4.8), 17)]
    for p, q, n in legs:
        with k.along(p, q) as L:
            ax = spread(0.7, L - 0.7, n)
            low = min(ground(*p), ground(*q)) - 2.0
            if low < -1.6:
                with k.use("masonry"):                              # rough stone foot where the hill falls away
                    wall(k, L, -1.0 - low, z=low)
            front(k, L, ax, "south", between(ax, L), passages=[(70.9 - 4.2, 3.0, 4.4)] if n == 17 else (), z0=-1.6, plain=n != 14)
    path = [(-108.8, 70.9), (-108.8, -4.8), (-142.4, -4.9), (-142.4, -26.5), (-169.8, -26.6), (-169.8, -45.8), (-143.1, -45.8), (-143.1, -53.3), (-85.2, -53.3)]
    entablature(k, path); strings(k, path, gates=[(-108.8, 4.2, 3.0)])
    rail(k, [(-108.4, 70.5), (-108.4, -5.2), (-142.0, -5.3), (-142.0, -26.9), (-169.4, -27.0), (-169.4, -45.4), (-142.7, -45.4), (-142.7, -52.9), (-85.2, -52.9)], 1.05, COR, post=6.4)


def west_wing(k):
    """Building F, the library: high above the town on the west side; four more storeys below the level of the courts."""
    legs = [((3.4, 14.0), (3.4, 71.6), 12), ((3.4, 71.6), (-36.4, 71.1), 9), ((-36.4, 71.1), (-36.4, 74.6), 0), ((-36.4, 74.6), (-68.0, 74.5), 7), ((-68.0, 74.5), (-68.0, 71.0), 0), ((-68.0, 71.0), (-108.8, 70.9), 9)]
    for p, q, n in legs:
        with k.along(p, q) as L:
            low = min(ground(*p), ground(*q), ground((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) - 2.0
            ax = spread(0.8, L - 0.8, n) if n else []
            rows = [rect(x, z, 1.35, 1.9) for z in (-4.0, -8.2, -12.4) if z > low + 1.5 for x in ax]
            with k.use("rustlight"):
                wall(k, L, -low, rows if k.lod < 2 else (), z=low, depth=0.35)
            with k.use("trim"):
                k.box(L, 0.3, 0.45, L / 2, -0.15, -0.9, bottom=True)
            tall = n in (7, 12)
            front(k, L, ax, "hall" if tall else "court", None if tall else between(ax, L) if n else (), z0=-0.45, plain=n != 12)
            if n == 7 or n == 12:
                mid = between(ax, L)[1:-1] if n == 7 else between(ax, L)[4:9]
                for x in mid:
                    with k.use("trim"):
                        k.box(1.3, 1.1, 1.0, x, -0.5, MAIN); column(k, ENT - MAIN - 1.0, 0.5, x, -0.55, MAIN + 1.0)
                for x in (between(ax, L)[:4] + between(ax, L)[9:]) if n == 12 else ():
                    pilaster(k, x, MAIN, ENT - MAIN)
    path = [(3.4, 14.0), (3.4, 71.6), (-36.4, 71.1), (-36.4, 74.6), (-68.0, 74.5), (-68.0, 71.0), (-108.8, 70.9)]
    entablature(k, path); strings(k, path)
    rail(k, [(3.0, 14.0), (3.0, 71.2), (-36.8, 70.7), (-36.8, 74.2), (-67.6, 74.1), (-67.6, 70.6), (-108.4, 70.5)], 1.15, COR, post=6.4)


def hunyadi_court(k):
    """Fronts of the outer court: gate with the lions, former chapel wing, wall with the fountain of King Matthias, back of the block beside the terrace."""
    with k.along((2.0, -5.8), (2.0, 14.0)) as L:                    # gate, looks north-west
        front(k, L, [2.6, 12.2, 16.6], "court", (0.6, 4.6, 10.1, 14.4, 19.2), passages=[(7.4, 4.6, 5.0)])
        passage(k, 7.4, 4.6, 5.0, 14.1)
        entablature(k, [(0, 0), (L, 0)]); strings(k, [(0, 0), (L, 0)], gates=[(7.4, 0, 4.6)]); rail(k, [(0, 0.35), (L, 0.35)], 1.15, COR, post=6.4)
        with k.use("trim"):
            for s in (-1, 1) if k.lod < 2 else ():                  # lions outside: calm; inside: roaring
                k.box(1.7, 3.6, 1.5, 7.4 + s * 3.9, -2.2, 0)
                k.lion(2.9, 7.4 + s * 3.9, -2.2, 1.5, tris=(680, 300)[k.lod])
                with k.at(0, 14.1, 0, 0):
                    k.box(1.7, 3.6, 1.5, 7.4 + s * 3.9, 2.2, 0)
                    k.lion(2.9, 7.4 + s * 3.9, 2.2, 1.5, yaw=180, tris=(560, 300)[k.lod])
            if k.lod == 0:
                k.box(5.6, 0.6, 1.2, 7.4, -0.3, 5.9, bottom=True)
                for s in (-1, 1):
                    k.statue(2.1, "seated", 7.4 + s * 1.7, -0.45, 7.1, tris=240)
    legs = [((36.2, -5.8), (2.0, -5.8), 8, ()), ((112.2, -39.2), (36.2, -39.2), 18, [(72.13, *PASSAGE[1:])]), ((106.5, -56.5), (116.9, -56.5), 2, ()), ((116.9, -39.0), (112.2, -39.1), 1, ())]
    for p, q, n, ps in legs:
        with k.along(p, q) as L:
            ax = spread(0.9, L - 0.9, n)
            front(k, L, ax, "river", between(ax, L), passages=ps)
            for x, w, h in ps:
                passage(k, x, w, h, 17.2, mat="rust")
            entablature(k, [(0, 0), (L, 0)]); strings(k, [(0, 0), (L, 0)], gates=[(x, 0, w) for x, w, _ in ps]); rail(k, [(0, 0.35), (L, 0.35)], 1.15, COR, post=6.4)
    with k.along((2.0, 14.0), (3.4, 14.0)) as L, k.use("ochre"):      # step between the gate wing and the library
        k.wall(L, COR + 11.0, z=-10.0)
    with k.along((36.2, -39.2), (36.2, -5.8)) as L:                 # wall of the fountain
        c, w = 25.9, 15.0
        ax = spread(0.7, c - w / 2 - 0.1, 4)
        front(k, c - w / 2, ax, "river", between(ax, c - w / 2))
        matthias(k, c, w)
        path = [(0, 0), (c - w / 2, 0), (c - w / 2, -0.5), (c - 7.0, -0.5), (c - 7.0, -1.6), (c - 3.9, -1.6), (c - 3.9, -0.5), (c + 3.9, -0.5), (c + 3.9, -1.6), (c + 7.0, -1.6), (c + 7.0, -0.5), (L, -0.5), (L, 0.4)]
        entablature(k, path); strings(k, [(0, 0), (c - w / 2, 0)])
        rail(k, [(0, 0.35), (c - w / 2 + 0.35, 0.35), (c - w / 2 + 0.35, -0.15), (L - 0.35, -0.15)], 1.15, COR, post=6.4)


def matthias(k, c, w):
    """Fountain of King Matthias (Alajos Strobl, 1904): niche between pairs of columns, rocks with the hunting party in bronze, basin."""
    st = "drumstone"
    with k.at(c, -0.5):
        niche = arched(0, 0.0, 6.0, 14.2, fill="blind")
        with k.use(st):
            k.wall(w, COR + 1.6, [] if k.lod == 2 else [arched(0, 0.0, 6.0, 14.2, fill="open")], x=-w / 2, z=-1.6, depth=1.9)
            for s in (-1, 1):
                f = [[s * w / 2, 0, -1.6], [s * w / 2, 0.5, -1.6], [s * w / 2, 0.5, COR], [s * w / 2, 0, COR]]
                k.face(f if s > 0 else f[::-1])
            if k.lod < 2:
                k.plate(niche[0], 0.2, 1.9)
            frame(k, niche, 0.55, 0.25, st, key=True)
        with k.use("pale"):
            for s in (-1, 1):
                k.box(3.6, 1.1, MAIN + 0.6, s * 5.45, -0.55, -0.9)
        with k.use("trim"):
            for s in (-1, 1):
                for x in (4.5, 6.35):
                    k.box(1.4, 1.2, 1.1, s * x, -0.6, MAIN - 0.3, bottom=True) if k.lod < 2 else None; column(k, ENT - MAIN - 0.8, 0.52, s * x, -0.62, MAIN + 0.8)
                k.box(3.3, 1.1, COR - ENT, s * 5.45, -0.55, ENT, bottom=True)
            if k.lod == 0:
                k.sphere(0.8, 0, -0.2, 14.9, 8, 1.2)
        if k.lod == 2:
            return
        with k.use("rock"):
            r = np.random.default_rng(4)
            spec = [(0, 0.6, 3.2, 2.7, 1.5, 3.4), (-0.4, -0.2, 1.8, 3.2, 2.0, 1.9), (0.5, 0.7, 6.2, 2.0, 1.2, 1.1), (-3.2, -1.6, 0.7, 1.6, 1.3, 0.9), (2.9, -1.5, 0.8, 1.7, 1.3, 1.0), (0, -2.2, 0.5, 2.6, 1.3, 0.7)]
            spec += [(float(r.uniform(-4, 4)), float(r.uniform(-3, -1)), float(r.uniform(0.2, 1.0)), *[float(q) for q in r.uniform(0.5, 1.0, 3)]) for _ in range(9)]
            k.blobs(spec, 0.16, 0.25, tris=700)
        with k.use("bronze"):
            if k.lod == 0:
                for args, x, y, z, yaw, size in ((dict(hat="cap", beard=0, hair=0.9, dress="coat", cloak=0, right=((-0.33, 0.04, 1.16), (-0.42, -0.14, 0.92)), left=((0.36, 0.08, 1.20), (0.20, -0.08, 1.02))), 0.1, -0.2, 7.1, 0, 1.68),
                                                 (dict(hat="cap", beard=0.3, dress="coat", cloak=0, right=((-0.36, -0.08, 1.34), (-0.14, -0.26, 1.66)), prop="stick"), -2.3, -1.3, 3.4, 15, 1.35)):
                    f = S.Fig(); S.king(f, **args)                      # the king; the hunter who blows the horn
                    with k.at(x, y, z, yaw, scale=size):
                        f.draw(k, 620, res=0.02)
                k.blobs([(1.6, -0.6, 7.3, 1.1, 0.5, 0.45), ("cap", 2.4, -0.7, 7.5, 3.0, -0.9, 8.2, 0.14, 0.08), ("cap", 2.4, -0.7, 7.5, 2.7, -1.2, 8.1, 0.12, 0.06)], 0.12, tris=220)   # the stag
                k.statue(2.2, "standing", -2.9, -1.9, 1.5, 20, tris=330); k.statue(2.0, "seated", -1.6, -2.3, 1.7, tris=280)
                for x, y, z, yaw in ((-0.2, -2.4, 1.7, 0), (0.9, -2.3, 1.6, 30), (2.6, -1.9, 1.7, -20)):
                    with k.at(x, y, z, yaw):
                        k.blobs([(0, 0, 0.65, 0.2, 0.5, 0.24), ("cap", 0, -0.45, 0.8, 0, -0.75, 1.05, 0.13, 0.11), ("cap", 0.1, -0.35, 0.5, 0.1, -0.4, 0, 0.07, 0.05), ("cap", -0.1, -0.35, 0.5, -0.1, -0.4, 0, 0.07, 0.05),
                                 ("cap", 0.1, 0.4, 0.5, 0.1, 0.45, 0, 0.08, 0.05), ("cap", -0.1, 0.4, 0.5, -0.1, 0.45, 0, 0.08, 0.05)], 0.07, tris=140)
                k.statue(2.3, "seated", -5.5, -1.9, 1.7, 15, tris=360); k.statue(2.3, "seated", 5.5, -1.9, 1.7, -15, tris=360)
        with k.use("trim"):
            for s in (-1, 1):
                k.box(1.9, 1.7, 1.7, s * 5.5, -1.95, 0)
            pts = [(6.4 * math.cos(t), -1.4 + 4.2 * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 15)]
            k.sweep([(-0.2, 0), (0.25, 0), (0.3, 0.42), (0.12, 0.6), (-0.3, 0.6), (-0.3, 0)], pts, z=0)
        with k.use("water"):
            k.flat([(6.2 * math.cos(t), -1.4 + 4.0 * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi, 15)], 0.4)


def north_wing(k):
    """Building A as planned after the present rebuilding: fronts in the manner of the others, low steep roof, three small copper domes."""
    x0, x1, y0, y1 = 116.9, 169.8, -56.4, -3.6
    poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    up, doors = 1.0, []
    for e, (p, q, n) in enumerate(((poly[0], poly[1], 11), (poly[1], poly[2], 11), (poly[2], poly[3], 11), (poly[3], poly[0], 11))):
        with k.along(p, q) as L:
            ax = spread(1.2, L - 1.2, n)
            with k.use("rust"):
                k.wall(L, 1.6, z=-1.6)
            with k.at(0, 0, up):
                front(k, L, ax, "south", between(ax, L), z0=-1.0, doors=(ax[5],) if e in (1, 3) else (), plain=e == 2)
            if e in (1, 3):
                doors.append((*(np.array(p) + np.subtract(q, p) / L * ax[5]), 2.3))
    with k.at(0, 0, up):
        entablature(k, poly, closed=True); strings(k, poly, closed=True, gates=doors)
    zr = COR + up
    b = mansard(k, [(x0 - 0.3, y0 - 0.3), (x1 + 0.3, y0 - 0.3), (x1 + 0.3, y1 + 0.3), (x0 - 0.3, y1 + 0.3)], zr, 3.6, 2.6, 0.8, top=False)
    with k.use("metal"):                                            # ring of low roofs round a court
        inner = Polygon(b).buffer(-9.5, join_style="mitre")
        for p, q in zip(b, np.roll(b, -1, 0)):
            c = np.asarray(inner.exterior.coords)[:-1]
            a1, a2 = min(c, key=lambda t: np.hypot(*(t - p))), min(c, key=lambda t: np.hypot(*(t - q)))
            m1, m2 = (p + a1) / 2, (q + a2) / 2
            k.face([[*p, zr + 3.8], [*q, zr + 3.8], [*m2, zr + 5.2], [*m1, zr + 5.2]]); k.face([[*m1, zr + 5.2], [*m2, zr + 5.2], [*a2, zr + 3.8], [*a1, zr + 3.8]])
        k.flat(inner, zr + 3.0)
        c = np.asarray(shapely.geometry.polygon.orient(inner).exterior.coords)
        for p, q in zip(c[:-1], c[1:]):
            k.face([[*q, zr + 3.0], [*p, zr + 3.0], [*p, zr + 3.8], [*q, zr + 3.8]])
    for e, (p, q) in enumerate(zip(poly, poly[1:] + poly[:1])):
        with k.along(p, q, zr) as L:
            for x in spread(9, L - 9, 7):
                dormer(k, x, 0.8, d=1.8)
    w = 12.0
    for cx, cy in ((x1 - w / 2, y0 + w / 2), (x1 - w / 2, y1 - w / 2), (x0 + w / 2, y1 - w / 2)):
        sq = [(cx - w / 2 - 0.3, cy - w / 2 - 0.3), (cx + w / 2 + 0.3, cy - w / 2 - 0.3), (cx + w / 2 + 0.3, cy + w / 2 + 0.3), (cx - w / 2 - 0.3, cy + w / 2 + 0.3)]
        curved_roof(k, sq, [(0, zr), (0.6, zr + 2.2), (1.7, zr + 4.6)], "slate", cap=False)
        curved_roof(k, [(cx - 4.9, cy - 4.9), (cx + 4.9, cy - 4.9), (cx + 4.9, cy + 4.9), (cx - 4.9, cy + 4.9)], [(-0.25, zr + 4.55), (0.3, zr + 6.2), (1.2, zr + 7.6), (2.6, zr + 8.7), (4.0, zr + 9.2)], "copper")
        with k.use("copper"):
            k.lathe([(0.7, 0), (0.7, 0.9), (0.95, 1.0), (0.5, 1.6), (0.15, 2.0), (0.06, 3.4), (0, 3.5)] if k.lod < 2 else [(0.8, 0), (0.6, 1.5), (0, 3.5)], 8, cx, cy, zr + 9.1)
        for a in range(4):
            with k.at(cx, cy, zr, a * 90), k.at(0, -w / 2 - 0.2):
                dormer(k, 0, 0.7, 2.0, 2.4, 1.6, kind="curve")


def roofs(k):
    """Roofs of the lower wings: grey sheet metal behind the railings, small steep roofs with copper tops at the corners."""
    z = COR + 0.12
    with k.use("metal"):
        for poly in ([(-23.4, -55.9), (0.6, -55.9), (0.6, -37.9), (-23.4, -37.9)], [(23.8, -56.4), (47, -56.4), (47, -39.3), (23.8, -39.3)]):
            k.hip_roof(poly, 1.6, ATT + 0.1)
            for p, q in zip(poly[1:], poly[2:] + poly[:1]):           # attic storey of the wings beside the dome, on the side of the courts
                with k.along(p, q, COR) as L, k.use("cream" if poly[0][0] < 0 else "ochre"):
                    wall(k, L, ATT - COR + 0.1, [rect(x, 1.5, 1.4, 1.9) for x in spread(0.8, L - 0.8, 5)] if p[1] == q[1] else [], depth=0.25)
        k.hip_roof([(-85.4, -42.6), (-23.2, -42.6), (-23.2, -38.3), (-85.4, -38.3)], 0.5, z); k.hip_roof([(46.8, -42.6), (112.4, -42.6), (112.4, -39.7), (46.8, -39.7)], 0.4, z)
        k.hip_roof([(-11.5, -37.9), (1.6, -37.9), (1.6, 24.0), (-11.5, 24.0)], 2.4, z)
        k.hip_roof([(1.0, -39.6), (35.7, -39.6), (35.7, -6.3), (1.0, -6.3)], 3.0, z)
        k.hip_roof([(106.0, -56.0), (117.2, -56.0), (117.2, -39.2), (106.0, -39.2)], 1.8, z)
        k.hip_roof([(-108.2, -36.0), (-94.4, -36.0), (-94.4, 26.0), (-108.2, 26.0)], 2.6, z)
        mansard(k, [(-141.9, -52.8), (-85.0, -52.8), (-85.0, -5.4), (-141.9, -5.4)], z, 3.6, 3.0, 1.2, slate="slate", copper="metal")
        mansard(k, [(-169.3, -45.3), (-141.5, -45.3), (-141.5, -27.1), (-169.3, -27.1)], z, 3.2, 3.0, 1.0, slate="slate", copper="metal")
        mansard(k, [(-108.2, 25.8), (2.9, 25.8), (2.9, 70.4), (-108.2, 70.4)], z, 3.0, 5.0, 2.0, slate="metal", copper="metal")
    for c in ((-169.2, -154.6, -45.2, -27.2), (-141.8, -127.4, -52.6, -38.2), (-108.1, -94.5, 56.0, 70.2), (-11.6, 2.7, 56.4, 70.8), (-11.7, 1.6, -4.6, 7.8), (21.4, 35.2, -20.0, -6.6)):
        cap_roof(k, *c)
    b = [(-68.2, 19.4), (-35.3, 19.4), (-35.3, 73.8), (-68.2, 73.8)]                                                              # middle of the library
    with k.use("cream"):
        k.prism(b, COR, COR + 3.4, top=False)
    with k.use("trim"):
        k.cornice(b, 0.6, 0.7, COR + 3.0, closed=True)
    mansard(k, b, COR + 3.8, 4.2, 2.2, 2.4)
    for p, q in zip(b, b[1:] + b[:1]):
        with k.along(p, q, COR + 3.8) as L:
            for x in spread(1.5, L - 1.5, max(3, int(L / 5))):
                dormer(k, x, 0.9, d=1.7, kind="curve")


# ---------------------------------------------------------------- terraces, walls and streets between the palace and the river
STAIR = -20.2                                                       # x of the stair beside the bastion
TERRACE = [(-160.9, -57.9), (-110.0, -68.5), (-93.0, -72.0), (-92.7, -79.3), (-74.5, -84.8), (-71.6, -88.4), (-64.4, -90.4), (-63.8, -88.5), (-18.4, -88.4), (-18.9, -101.1), (35.4, -101.5)]
TERRACE_N = [(48.9, -88.0), (64.7, -85.8), (65.3, -89.2), (156.2, -89.0)]
ROAD_OUT = [(43.6, -105.4), (32.7, -112.5), (31.2, -113.4), (-2.0, -111.6), (-2.8, -115.8), (-8.0, -116.1), (-22.3, -111.5), (-21.6, -109.0), (-34.0, -106.0), (-42.9, -103.8), (-71.4, -93.2)]
CORNER = [(50.0, -97.6), (53.8, -98.8), (53.6, -101.4), (50.6, -104.5), (47.8, -102.5), (43.6, -105.4)]
ROAD_Z = ([-76.0, -45.0, -20.0, -2.0, 31.0, 44.0], [-12.2, -8.6, -6.2, -5.0, -2.0, 0.0])          # read off photograph 01


def road_z(x):
    return float(np.interp(x, *ROAD_Z))


def below(d=1.5):
    """Foot of a wall: d metres under the measured ground."""
    return lambda x, y: ground(x, y) - d


def parapet(k, pts, z=0.0, h=0.95, w=0.5, mat="masonry"):
    """Solid breast wall with a cover stone along the edge of a terrace; its outer face lies on the line."""
    if k.lod == 2:
        return
    P = np.asarray(pts, float)
    zs = P[:, 2] if P.shape[1] > 2 else np.full(len(P), z)
    stone_wall(k, P[:, :2], list(zs + h), list(zs - 0.1), w, mat=mat, cope_h=0.14)


def grounds(k):
    """Floors, terrace walls with railings, the cobbled road below the terrace, stairs."""
    e_front = [(-85.2, -53.2), (-143.1, -53.3), (-143.1, -45.8), (-169.8, -45.8), (-166.7, -52.1), (-160.0, -53.6)]
    floor = TERRACE + [(43.0, -100.0), (48.9, -88.0)] + TERRACE_N[1:] + [(156.6, -57.0), (170.0, -56.3), (106.4, -56.4), (106.4, -74.7), (47.0, -74.7), (47.0, -60.0), (23.9, -60.0), (23.9, -64.1), (0.5, -64.1), (0.5, -59.5),
                                                               (-23.4, -59.5), (-23.4, -74.7), (-85.2, -74.7)] + e_front
    p = Polygon(floor)
    if not p.is_valid:
        raise ValueError("terrace polygon crosses itself")
    beds = [[(-12.7, -96), (2.0, -96), (2.0, -85.5), (-12.7, -85.5)], [(20.5, -95.2), (35.0, -95.2), (35.0, -85.2), (20.5, -85.2)], [(116.0, -75.6), (125.6, -75.6), (127.0, -70.2), (125.6, -64.8), (116.0, -64.8)],
            [(137.4, -76.0), (148.6, -76.0), (148.6, -64.8), (138.8, -64.8), (137.0, -70.2)]]
    with k.use("slabs"):
        k.flat(p.difference(shapely.union_all([Polygon(b) for b in beds])), 0.0)
        for x0, x1, y0, y1 in ((-0.4, 24.8, -68.6, -64.0),):         # three steps before the doors
            for i in range(3):
                if k.lod < 2:
                    k.box(x1 - x0 - 0.7 * i, 0.5 + (3 - i) * 0.36, 0.14, (x0 + x1) / 2, y1 - (0.5 + (3 - i) * 0.36) / 2, 0.14 * i)
    for b in beds:                                                   # lawns with a stone edge, good to grind on
        with k.use("grass"):
            k.flat(b, 0.22)
        if k.lod < 2:
            with k.use("trim"):
                k.sweep([(0.0, 0), (0.0, 0.34), (-0.32, 0.34), (-0.32, 0.15)], b, closed=True)
    # terrace walls: outside on the right hand when walking north
    foot = lambda x, y: min(ground(x, y) - 1.5, -3.0) if x < -66 or x > 47 else road_z(x) - 0.6
    south = TERRACE[:7]
    stone_wall(k, south, -0.02, lambda x, y: ground(x, y) - 3.0, 1.6, 0.06, cope=None)
    stone_wall(k, TERRACE[6:10], -0.02, foot, 1.6, 0.06, cope=None)
    stone_wall(k, TERRACE[9:], -0.02, foot, 1.6, 0.03, cope=None)
    stone_wall(k, [(50.0, -97.6), (48.9, -88.0)], -0.02, foot, 1.2, 0.0, cope=None)
    stone_wall(k, TERRACE_N, -0.02, lambda x, y: min(ground(x, y) - 2.5, -7.0 if x < 104 else -4.4), 1.6, 0.05, cope=None)
    parapet(k, TERRACE[:8] + [(STAIR - 1.6, -88.4)])                 # it stops at the stair down to the road
    stone_wall(k, [(-169.8, -45.0), (-169.8, -53.0), (-166.7, -52.1), (-160.0, -53.6), (-160.9, -57.9)], -0.02, lambda x, y: ground(x, y) - 3.0, 1.2, 0.05)
    rail(k, offset_line(TERRACE[9:], -0.3), 1.05, 0.0, post=4.5, real=True)
    rail(k, offset_line(TERRACE_N, -0.3), 1.05, 0.0, post=4.5)
    stone_wall(k, [(43.2, -99.95), TERRACE[-1]], -0.05, foot, 0.8, 0.0, cope=None)                 # between the bastion and the block the road runs up to 1 m below the terrace
    # the block at the turn of the road
    with k.use("cobble"):
        k.flat([(43.0, -100.0), (43.6, -105.4), (47.8, -102.5), (50.6, -104.5), (53.6, -101.4), (53.8, -98.8), (50.0, -97.6), (48.9, -88.0)], -0.01)
    stone_wall(k, CORNER[::-1], -0.02, lambda x, y: ground(x, y) - 2.5, 1.0, 0.03, cope=None)
    parapet(k, CORNER[::-1])
    # the road: floor from the foot of the terrace wall to the outer breast wall
    xs = [44.0, 38.0, 31.0, 20.0, 9.0, -2.0, -2.8, -8.0, -12.0, -20.0, -30.0, -40.0, -52.0, -64.0, -72.0]
    outer = Polygon(ROAD_OUT + [(-71.4, -60.0), (43.6, -60.0)])
    def edge(x):
        """y of the outer breast wall at x."""
        g = outer.intersection(shapely.LineString([(x, -130), (x, -60)]))
        return g.bounds[1]
    out = [(x, edge(min(x, 43.5)) if x > -71.3 else -93.4, road_z(x)) for x in xs]
    wall_y = lambda x: -101.4 if x > -18.6 else -88.4 if x > -63.8 else -90.6
    inn = [(x, wall_y(x) if x < 35 else -100.0, road_z(x) + (0 if x > -10 else 0.9)) for x in xs]
    kerb = [(x, max(o[1] + 6.6, -101.4) if x < -18 else i[1], road_z(x)) for x, o, i in zip(xs, out, inn)]
    # road_z falls towards the south, so the way runs from north to south: the outer edge lies on the left
    with k.use("cobble"):
        ribbon(k, kerb, out)
    with k.use("grass"):
        t = [i for i, x in enumerate(xs) if x <= -20.0]
        ribbon(k, [(x, wall_y(x), road_z(x) + 1.3) for x in (xs[i] for i in t)], [kerb[i] for i in t])
    q = [(x, y, road_z(x)) for x, y in ROAD_OUT]
    pts = dense(np.array(q), 6.0 * (1, 2, 4)[k.lod])[::-1]
    pts[:, 2] = [road_z(x) for x in pts[:, 0]]
    stone_wall(k, pts[:, :2], list(pts[:, 2] - 0.02), [ground(x, y) - 2.0 for x, y in pts[:, :2]], 0.9, 0.05, cope=None)
    parapet(k, pts, h=0.9)
    # stair beside the bastion from the terrace to the road, with a landing before it and the pavement of the road beside it
    top, bottom, n = -88.9, -101.0, 38
    with k.use("cobble"):
        k.flat([(STAIR - 1.3, -102.2), (-18.5, -101.4), (-18.5, -88.4), (STAIR - 1.3, -88.4)], road_z(STAIR) - 0.05)
    if k.lod < 2:
        z1 = road_z(-20.4)
        with k.use("slabs"):
            with k.at(STAIR, bottom, z1):
                k.stairs(2.4, n, -z1 / n, (top - bottom) / n)
            k.flat([(STAIR - 1.4, top - 0.02), (-18.5, top - 0.02), (-18.5, -88.3), (STAIR - 1.4, -88.3)], -0.01)
        with k.at(-21.6, 0, 0), k.use("masonry"):
            k.mesh([[0, bottom, z1 - 0.8], [0, top, z1 - 0.8], [0, top, 0.9], [0, bottom, z1 + 0.9], [0.4, bottom, z1 - 0.8], [0.4, top, z1 - 0.8], [0.4, top, 0.9], [0.4, bottom, z1 + 0.9]],
                   [[1, 0, 3], [1, 3, 2], [4, 5, 6], [4, 6, 7], [3, 7, 6], [3, 6, 2], [0, 4, 7], [0, 7, 3]])


def eugene(k):
    """Prince Eugene of Savoy: pedestal 7 m, rider 5 m high. Photos 03 and 04: a die with a dark bronze relief on both long sides, a heavy cornice with scrolls, a naked
    prisoner of white stone at the rear of each side, and above them a sloping block on which the horse climbs towards the river."""
    climb = 11.0
    with k.at(11.2, -86.9):
        with k.use("slabs"):
            for i in range(3 if k.lod < 2 else 1):
                k.box(9.6 - i * 0.9, 12.0 - i * 0.9, 0.17, 0, 0, 0.17 * i)
        around = lambda a, b: [(-a, -b), (a, -b), (a, b), (-a, b)]
        with k.use("pale"):
            k.prism([(-2.6, -4.2), (2.6, -4.2), (3.0, 0), (2.6, 4.2), (-2.6, 4.2), (-3.0, 0)], 0.5, 1.5)
            k.box(3.5, 6.2, 4.0, 0, 0, 1.5)
            if k.lod < 2:
                k.sweep([(0.42, 0), (0.42, 0.45), (0.2, 0.62), (0.0, 0.95)], around(1.75, 3.1), closed=True, z=1.5)
                k.sweep([(0, 0), (0.12, 0.08), (0.16, 0.3), (0.42, 0.5), (0.48, 0.75), (0.1, 0.9)], around(1.75, 3.1), closed=True, z=4.95)
            k.box(3.7, 6.4, 0.35, 0, 0, 5.5)
            t = math.tan(math.radians(climb))
            lo, hi = [(-1.45, -3.0), (1.45, -3.0), (1.45, 2.5), (-1.45, 2.5)], [(-0.95, -2.5), (0.95, -2.5), (0.95, 2.2), (-0.95, 2.2)]
            top = [(x, y, 6.85 - (y - 0.0) * t) for x, y in hi]
            for i in range(4):
                j = (i + 1) % 4
                k.face([[*lo[i], 5.8], [*lo[j], 5.8], [*top[j]], [*top[i]]])
            if k.lod == 0:                                             # scrolls at the ends, consoles beside the reliefs
                for y in (-3.05, 3.05):
                    with k.at(-1.5, y, 6.15, roll=90), k.at(z=-3.0):
                        k.lathe([(0, 0), (0.36, 0), (0.36, 3.0), (0, 3.0)], 10, crease=40)
                for s in (-1, 1):
                    for y in (-2.75, 2.75):
                        with k.at(s * 1.75, y, 0, yaw=90 * s):
                            k.box(0.5, 0.3, 0.8, 0, -0.05, 4.1, bottom=True); k.box(0.36, 0.18, 1.5, 0, -0.02, 2.6, bottom=True)
                k.lathe([(0.1, 4.2), (0.3, 4.6), (0.38, 5.0), (0.22, 5.3), (0.34, 5.5), (0, 5.85)], 9, 0, -3.3)      # vase with garland on the front
        with k.use("bronze"):
            with k.at(0, 0, 6.85, pitch=-climb):
                k.box(1.9, 4.8, 0.2, 0, -0.15, -0.1)
                f = S.Fig()
                S.horse(f, "step", head=0.35, turn=-8)
                S.rider(f, hat="hat", beard=0, hair=1.1, cloak=0, right=((-0.46, 0.10, 2.06), (-0.76, 0.20, 2.02)), look=-12)
                S.rod(f, (-0.78, 0.22, 1.68), (-0.78, 0.18, 2.42), 0.03)
                with k.at(0, -0.1, 0.1, scale=1.72):
                    f.draw(k, 3000, res=0.024, lod=(1, 0.13, 0.03), far=True)
        if k.lod < 2:
            for s in (-1, 1):
                with k.at(s * 1.75, 0, 0, yaw=90 * s):                 # the long sides
                    with k.use("relief"):
                        k.box(4.3, 0.12, 2.1, 0, -0.02, 2.55, bottom=True)
                        if k.lod == 0:
                            f = S.Fig(); relief(f, 60 + s)
                            with k.at(0, -0.02, 2.62, scale=(2.2, 1.6, 2.1)):
                                f.draw(k, 420, res=0.018, least=60)
                    with k.use("pale"):
                        k.statue(2.5, "seated", -s * 2.0, 0.1, 5.75, 0, tris=420)


def turul(k):
    """The turul (Gyula Donath, 1905) on its post beside the upper gate: 3.1 m high, wings of 5 m, a sword in its claws. It looks towards the river."""
    with k.at(163.3, -91.6):                                          # the upper square lies at z = 6.4 beside it
        with k.use("trim"):
            k.box(3.0, 3.0, 7.4, 0, 0, -1.0); k.box(2.3, 2.3, 2.6, 0, 0, 6.4)
            if k.lod < 2:
                k.sweep([(0, 0), (0.3, 0.1), (0.35, 0.5), (0, 0.6)], [(-1.15, -1.15), (1.15, -1.15), (1.15, 1.15), (-1.15, 1.15)], closed=True, z=8.9)
            k.box(1.9, 1.9, 0.9, 0, 0, 9.3)
        f = S.Fig()
        f.group(0.10)
        f.chain([(0, 0.42, 0.85, 0.30), (0, 0.10, 1.25, 0.44), (0, -0.14, 1.62, 0.42), (0, -0.20, 2.00, 0.28), (0, -0.24, 2.32, 0.20)])
        f.ell((0, -0.34, 2.56), (0.17, 0.25, 0.18))
        f.group(0.03, crease=0.02)
        f.chain([(0, -0.50, 2.60, 0.115), (0, -0.70, 2.57, 0.075), (0, -0.78, 2.44, 0.02)]); f.chain([(0, -0.48, 2.47, 0.07), (0, -0.66, 2.40, 0.03)])          # open beak
        f.group(0.06, crease=0.03)
        for s in (-1, 1):
            f.chain([(s * 0.24, 0.02, 1.10, 0.26), (s * 0.32, -0.10, 0.70, 0.22), (s * 0.34, -0.14, 0.34, 0.11), (s * 0.34, -0.16, 0.10, 0.09)])                     # thighs with feathers
            for dx, dy in ((-0.10, -0.26), (0.02, -0.32), (0.14, -0.24), (0.0, 0.18)):
                f.cap((s * 0.34, -0.18, 0.09), (s * (0.34 + dx), -0.16 + dy, 0.05), 0.07, 0.035)
        f.group(0.03, crease=0.02)
        for i in range(-2, 3):                                        # tail
            f.sheet([(i * 0.12 - 0.09, 0.55, 0.95), (i * 0.12 + 0.09, 0.55, 0.95), (i * 0.24 + 0.12, 1.02, -0.02), (i * 0.24 - 0.12, 1.02, -0.02)], 0.07)
        for s in (-1, 1):
            f.group(0.05, crease=0.03)
            f.chain([(s * 0.22, -0.02, 1.86, 0.24), (s * 0.80, 0.16, 2.30, 0.20), (s * 1.35, 0.20, 2.62, 0.14), (s * 1.70, 0.18, 2.66, 0.08)])                       # arm of the wing
            f.group(0.02, crease=0.012)
            for i, u in enumerate(np.linspace(0, 1, 10)):              # flight feathers: from hanging beside the body to pointing outwards and up at the tip
                a = math.radians(-84 + 104 * u ** 1.25)
                x0, z0, l = 0.32 + 1.36 * u, 1.92 + 0.74 * u ** 0.8, 1.02 + 0.10 * math.sin(math.pi * u)
                d, w = np.array([math.cos(a), math.sin(a)]), 0.135 + 0.03 * u
                e = np.array([-d[1], d[0]]) * w
                P = lambda t, side, y: (s * (x0 + d[0] * l * t + e[0] * side), y, z0 + d[1] * l * t + e[1] * side)
                y0 = 0.16 + 0.02 * (i % 2)
                f.sheet([P(0, -1, y0), P(0, 1, y0), P(1, 0.7, y0 + 0.10), P(1, -0.7, y0 + 0.10)], 0.055)
            for i, u in enumerate(np.linspace(0.05, 0.92, 7)):         # shorter feathers over their roots
                a = math.radians(-80 + 92 * u)
                x0, z0 = 0.34 + 1.2 * u, 1.92 + 0.70 * u ** 0.8
                f.chain([(s * x0, 0.10, z0, 0.10), (s * (x0 + 0.46 * math.cos(a)), 0.11, z0 + 0.46 * math.sin(a), 0.07)])
        S.rod(f, (-0.95, -0.36, 0.14), (1.15, -0.36, 0.16), 0.035); f.cap((-0.72, -0.36, -0.02 + 0.02), (-0.72, -0.36, 0.30), 0.04)
        with k.use("bronze"), k.at(0, 0, 10.2, scale=1.08):
            f.draw(k, 2600, res=0.022, lod=(1, 0.13, 0.03), far=True)


def statues(k):
    """Prince Eugene of Savoy (Jozsef Rona, 1900), the turul (Gyula Donath, 1905), Csongor and Tunde, the fishing children, lamps and benches of the terrace."""
    if k.lod == 2:                                                    # from far away only the rider on his block counts
        eugene(k); turul(k)
        return
    eugene(k)
    turul(k)
    for x, y, pose, yaw in ((29.3, -65.4, "standing", 0), (-3.6, -66.0, "robe", 0)):
        with k.at(x, y, 0, yaw):
            with k.use("trim"):
                k.box(1.5, 1.5, 0.3); k.box(1.15, 1.15, 1.7, 0, 0, 0.3); k.box(1.35, 1.35, 0.2, 0, 0, 2.0, bottom=True)
            with k.use("bronze"):
                k.statue(2.3, pose, 0, 0, 2.2, tris=360)
    with k.at(131.6, -70.0):                                          # children with a giant fish, on a rock in a round basin
        with k.use("trim"):
            k.lathe([(3.5, 0), (3.5, 0.55), (3.0, 0.55), (3.0, 0.2)], 32)
        with k.use("water"):
            k.flat([(3.05 * math.cos(t), 3.05 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]], 0.42)
        if k.lod < 2:
            with k.use("rock"):
                k.blobs([(0, 0, 0.5, 1.3, 1.1, 0.7), (0.5, 0.3, 0.9, 0.7, 0.6, 0.5)], 0.14, 0.2, tris=220)
            with k.use("bronze"):
                k.blobs([(0, -0.2, 1.5, 0.45, 0.9, 0.4), ("cap", 0, 0.6, 1.7, 0.2, 1.1, 2.3, 0.2, 0.05)], 0.1, tris=300)
                k.statue(1.5, "raised", -0.5, 0.2, 1.4, 20, tris=280); k.statue(1.4, "standing", 0.6, 0.3, 1.3, -30, tris=280)
    for x, y in ((-2.5, -70.5), (26.5, -70.5), (-15.5, -98.5), (4.0, -98.5), (18.5, -98.5), (33.0, -98.5), (60.0, -82.5), (80.0, -86.0), (100.0, -86.0), (120.0, -86.0), (140.0, -86.0), (-30.0, -86.0), (-50.0, -86.0)):
        candelabrum(k, x, y, arms=4 if abs(y + 70.5) < 1 else 2, h=5.4)
    if k.lod < 2:
        with k.use("trim"):
            for x in (70.0, 90.0, 110.0, -40.0, -60.0):               # stone benches along the railing
                k.box(2.4, 0.55, 0.12, x, -87.3 if x > 0 else -86.6, 0.4, bottom=True)
                for s in (-0.8, 0.8):
                    k.box(0.3, 0.45, 0.4, x + s, -87.3 if x > 0 else -86.6)


def habsburg(k):
    """Upper gate beside the funicular: stairs of 6.0 m between walls, wrought iron gate (Gyula Jungfer) between stone pillars."""
    H = 157.0 - GROUND                                                # square before the upper station, UPPER in siklo_tunnel.py
    with k.use("slabs"):
        with k.at(158.6, -88.6, 0):                                   # first flight goes in from the river side
            k.stairs(3.6, 20, H / 40, 0.36) if k.lod < 2 else None
        if k.lod < 2:
            k.flat([(156.8, -81.4), (161.2, -81.4), (161.2, -78.4), (156.8, -78.4)], H / 2)
            with k.at(158.6, -78.4, H / 2):
                k.stairs(3.6, 20, H / 40, 0.36)
            k.flat([(156.8, -71.2), (161.2, -71.2), (161.2, -57.1), (156.8, -57.1)], H)
        else:
            quad(k, [156.8, -88.6, 0], [161.2, -88.6, 0], [161.2, -71.2, H], [156.8, -71.2, H]); k.flat([(156.8, -71.2), (161.2, -71.2), (161.2, -57.1), (156.8, -57.1)], H)
    line = lambda y: float(np.interp(y, [-88.6, -81.4, -78.4, -71.2], [0, H / 2, H / 2, H]))
    for x, d in ((156.7, 1), (161.3, -1)):
        ys = [-89.2, -88.6, -81.4, -78.4, -71.2, -57.2]
        pts = [(x, y) for y in ys]
        top = [line(y) + 0.95 for y in ys]
        if d > 0:
            stone_wall(k, pts[::-1], top[::-1], -1.5, 0.45, mat="pale")
        else:
            stone_wall(k, pts, top, -1.5, 0.45, mat="pale")
    with k.at(161.6, -74.1, H):                                       # gate: pillars with urns, two iron wings
        for y in (-3.3, 3.3):
            with k.use("pale"):
                k.box(1.3, 1.3, 4.4, 0, y, -1.5); k.box(1.7, 1.7, 0.4, 0, y, 2.9, bottom=True); k.box(1.2, 1.2, 0.5, 0, y, 3.3)
            urn(k, 0, y, 3.8, 1.5)
        lattice(k, (0, -2.6), (0, 2.6), -0.3, 3.5, "irongate")


def fortress(k):
    """The medieval and Renaissance works rebuilt after 1945: great round bastion with its gate tower, Mace tower, Karakas pasha tower, curtain walls."""
    # great round bastion: inner diameter 33 m, walls 5 m thick; ring from the map
    ring = [(-219.8, 14.8), (-222.2, 18.7), (-225.0, 21.7), (-228.2, 23.7), (-232.7, 25.0), (-238.0, 24.9), (-243.1, 24.2), (-247.6, 21.8), (-251.8, 18.1), (-254.2, 15.2), (-256.5, 9.9), (-257.3, 4.1), (-256.6, -0.8), (-253.9, -5.7), (-250.6, -9.6), (-244.4, -16.2)]
    ring = ring if k.lod < 2 else ring[::3]
    eave = -8.5                                                       # photo 11: about 11 m above the meadow, which lies at -18.5 to -23
    T = 5.0
    out = ring                                                         # the outer edge, counter-clockwise: outside on the right hand
    inn = offset_line(out, -T)
    for i in range(len(out) - 1):
        p, q = out[i], out[i + 1]
        with k.along(p, q) as L:                                      # rubble below, 3.3 m of brick with embrasures on top; every third part has a gun port (photo 11)
            f = min(ground(*p), ground(*q)) - 1.8
            port = i % 3 == 1 and k.lod == 0
            with k.use("rubble"):
                k.wall(L, eave - 3.3 - f, [segmental(L / 2, eave - 5.4, 2.0, 1.55, n=5)] if port else [], z=f, depth=1.4, glass="dark")
                n = max(1, round(L / 3.4))
            with k.use("brick"):
                k.wall(L, 3.3, [rect(L * (j + 0.5) / n, eave - 1.6, 1.15, 1.45, fill="open") for j in range(n)] if k.lod == 0 else (), z=eave - 3.3, depth=1.0, back=1.4)
            if port:
                frame(k, segmental(L / 2, eave - 5.4, 2.0, 1.55, n=5), 0.3, 0.04, "brick", edge=False)
        a, b = inn[i], inn[i + 1]
        with k.along(b, a) as L:
            f = min(ground(*a), ground(*b)) - 1.8
            with k.use("rubble"):
                k.wall(L, eave - 3.2 - f, z=f)
            if k.lod:                                                 # from afar the open walk is a dark wall
                with k.use("shingle"):
                    k.wall(L, 3.2, z=eave - 3.2)
            if k.lod == 0:                                            # open walk under the roof on posts
                with k.use("shingle"):
                    k.box(0.25, 0.25, 3.0, 0.2, 0.3, eave - 3.2); k.box(L, 0.2, 0.25, L / 2, 0.3, eave - 0.4, bottom=True)
                    k.box(L, 0.08, 0.9, L / 2, 0.3, eave - 3.2)
    with k.use("slabs"):
        ribbon(k, [(*a, eave - 3.2) for a in np.asarray(out)], [(*b, eave - 3.2) for b in inn])
    slant = offset_line(out, 0.9)                                      # the lower half leans outwards
    with k.use("rubble"):
        for i in range(len(out) - 1):
            f0, f1, z = ground(*out[i]) - 1.8, ground(*out[i + 1]) - 1.8, eave - 6.0
            u = np.hypot(*(np.asarray(out[i + 1]) - out[i]))
            quad(k, [*slant[i], f0], [*slant[i + 1], f1], [*out[i + 1], z], [*out[i], z], uv=[[0, f0], [u, f1], [u, z], [0, z]])
    O, I = offset_line(out, 0.5), offset_line(out, -T - 0.5)
    mid = offset_line(out, -T * 0.45)
    with k.use("redtile"):
        for i in range(len(out) - 1):
            quad(k, [*O[i], eave - 0.1], [*O[i + 1], eave - 0.1], [*mid[i + 1], eave + 2.4], [*mid[i], eave + 2.4])
            quad(k, [*mid[i], eave + 2.4], [*mid[i + 1], eave + 2.4], [*I[i + 1], eave - 0.1], [*I[i], eave - 0.1])
    with k.use("shingle"):
        for i in range(len(out) - 1):
            quad(k, [*O[i + 1], eave - 0.12], [*O[i], eave - 0.12], [*I[i], eave - 0.12], [*I[i + 1], eave - 0.12])
        for i, s in ((0, 1), (len(out) - 1, -1)):
            t = [[*O[i], eave - 0.1], [*mid[i], eave + 2.4], [*I[i], eave - 0.1]]
            k.face(t if s > 0 else t[::-1])
    with k.use("masonry"):
        for i, s in ((0, 1), (len(out) - 1, -1)):
            f = min(ground(*out[i]), ground(*inn[i])) - 1.8
            t = [[*out[i], f], [*out[i], eave - 0.12], [*inn[i], eave - 0.12], [*inn[i], f]]
            k.face(t if s > 0 else t[::-1])
    # gate tower: high red gable roof, passage with a pointed arch
    tower = [(-237.6, -27.0), (-226.5, -20.0), (-233.3, -9.2), (-244.4, -16.2)]
    g0 = min(ground(*p) for p in tower)
    ht = g0 + 14.8
    def corner_stones(L, z0, z1):
        with k.use("pale"), k.nocollide():
            for j, z in enumerate(np.arange(z0, z1 - 0.5, 0.52)):
                w = 0.8 if j % 2 else 0.45
                for a, b in ((0, w), (L - w, L)):
                    quad(k, [a, -0.04, z], [b, -0.04, z], [b, -0.04, z + 0.44], [a, -0.04, z + 0.44])
    for i, (p, q) in enumerate(zip(tower, tower[1:] + tower[:1])):
        with k.along(p, q) as L:
            f = g0 - 1.8
            op = [arched(L / 2, f, 3.2, 1.8 + 4.4, fill="open", n=8)] if i in (0, 2) else []
            slits = [rect(L * u, z, 0.7, 1.1) for u in (0.25, 0.75) for z in (g0 + 8.2, g0 + 11.6)] if k.lod == 0 else []
            with k.use("rubble"):
                wall(k, L, ht - f, op + slits, z=f, depth=0.9)
            for o in slits:
                frame(k, o, 0.22, 0.05, "pale", edge=False)
            if k.lod == 0:
                corner_stones(L, g0, ht)
            for o in op:
                frame(k, arched(L / 2, g0, 3.2, 4.4, n=8), 0.4, 0.12, "trim")
    p, q = np.array(tower[0]), np.array(tower[1])
    with k.along(p, q, ht) as L:
        W = float(np.hypot(*(np.array(tower[2]) - q)))
        with k.use("redtile"):
            a, b, h = -0.5, W + 0.5, 8.8
            xm = L / 2
            quad(k, [L + 0.5, a, -0.1], [L + 0.5, b, -0.1], [xm, b, h], [xm, a, h]); quad(k, [-0.5, b, -0.1], [-0.5, a, -0.1], [xm, a, h], [xm, b, h])
        with k.use("rubble"):
            e = h * 0.5 / (xm + 0.5) - 0.12                           # height of the roof above the corner of the wall
            k.face([[0, 0, 0], [L, 0, 0], [L, 0, e], [xm, 0, h - 0.06], [0, 0, e]]); k.face([[L, W, 0], [0, W, 0], [0, W, e], [xm, W, h - 0.06], [L, W, e]])
        with k.use("shingle"):
            quad(k, [L + 0.5, b, -0.12], [L + 0.5, a, -0.12], [xm, a, h - 0.1], [xm, b, h - 0.1]); quad(k, [-0.5, a, -0.12], [-0.5, b, -0.12], [xm, b, h - 0.1], [xm, a, h - 0.1])
        if k.lod == 0:
            for y, s in ((-0.08, 1), (W + 0.08, -1)):                 # windows in the gables
                with k.at(xm, y, 2.0, 0 if s > 0 else 180), k.use("glass"):
                    k.mesh([[-0.5, 0, 0], [0.5, 0, 0], [0.5, 0, 1.5], [-0.5, 0, 1.5]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [1, 0], [1, 1.5], [0, 1.5]])
    with k.use("masonry"):                                            # way through the tower: side walls and vault
        with k.along(p, q, g0) as L:
            r = 1.6
            for s in (-1, 1):
                f = [[L / 2 + s * r, 0.8, -1.8], [L / 2 + s * r, W - 0.8, -1.8], [L / 2 + s * r, W - 0.8, 2.8], [L / 2 + s * r, 0.8, 2.8]]
                k.face(f[::-1] if s > 0 else f)
            t = np.linspace(0, math.pi, 7)
            for t0, t1 in zip(t[:-1], t[1:]):
                a, b = (L / 2 + r * math.cos(t0), 2.8 + r * math.sin(t0)), (L / 2 + r * math.cos(t1), 2.8 + r * math.sin(t1))
                quad(k, [a[0], 0.8, a[1]], [b[0], 0.8, b[1]], [b[0], W - 0.8, b[1]], [a[0], W - 0.8, a[1]])
    # Mace tower: thick round tower with a crown that stands out on stone brackets, cone of red tiles
    round_tower(k, -185.6, 46.1, 4.1, 15.1, 6.6)
    # Karakas pasha tower: 14.7 m wide, polygonal, 30 m from the lower street
    karakas(k)
    # curtain walls that go down the hill to the Danube, with steps on their tops
    for a, b, n in (((-81.9, -103.4), (-92.0, -137.1), 9), ((-168.4, -74.4), (-181.0, -131.0), 14)):
        stepped_wall(k, a, b, ground(*a) + 5.2, ground(*b) + 4.6, n, below())
    line = [(-185.0, 12.3), (-184.9, 3.3), (-184.5, -53.7), (-167.7, -56.8), (-164.4, -57.6), (-166.4, -65.9), (-168.4, -74.4), (-163.7, -75.7), (-117.8, -85.7), (-80.3, -98.3), (-81.9, -103.4), (-77.5, -104.9)]
    stone_wall(k, line, [-9.5, -9.5, -11.0, -11.0, -11.2, -11.2, -11.2, -11.4, -11.4, -11.2, -11.2, -11.2], lambda x, y: min(ground(x, y) - 3.0, -23.5 if -166 < x < -79 and y < -75 else 0.0), 1.4, 0.05, step=9.0)
    if k.lod < 2:                                                     # buttresses with sloping stones on top
        with k.along((-163.7, -75.7), (-117.8, -85.7)) as L, k.use("masonry"):
            for u in np.linspace(4.0, L - 4.0, 7):
                x, y = -163.7 + u / L * 45.9, -75.7 - u / L * 10.0
                f, b = min(ground(x + 0.5, y - 3.0) - 2.0, -22.5), -15.0
                k.box(1.9, 2.9, b - f, u, -1.45, f, top=False)
                for q in ([[u - 0.95, -2.9, b], [u + 0.95, -2.9, b], [u + 0.95, 0, b + 2.2], [u - 0.95, 0, b + 2.2]], [[u + 0.95, -2.9, b], [u + 0.95, 0, b], [u + 0.95, 0, b + 2.2]], [[u - 0.95, 0, b], [u - 0.95, -2.9, b], [u - 0.95, 0, b + 2.2]]):
                    k.face(q)
    # gate across the lower end of the road
    with k.along((-77.5, -104.9), (-71.6, -88.4)) as L:
        z = road_z(-75.0)
        for v, yaw in ((0.0, 0), (1.4, 180)):
            with k.at(L / 2, v, 0, yaw), k.use("masonry"):
                c = 5.3 if yaw == 0 else -5.3                   # in line with the road
                hole = arched(c, z - 0.1, 3.8, 4.3, fill="open", n=9)
                k.wall(L, 7.6, [hole], x=-L / 2, z=z - 2.0, depth=0.7)
                frame(k, arched(c, z, 3.8, 4.2, n=9), 0.4, 0.1, "trim", key=True)
        with k.use("masonry"):                                        # both ends of the gate wall
            quad(k, [0, 1.4, z - 2.0], [0, 0, z - 2.0], [0, 0, z + 5.6], [0, 1.4, z + 5.6]); quad(k, [L, 0, z - 2.0], [L, 1.4, z - 2.0], [L, 1.4, z + 5.6], [L, 0, z + 5.6])
        with k.use("coping"):
            k.box(L + 0.2, 1.7, 0.25, L / 2, 0.7, z + 5.6, bottom=True)
    west = [(-221.0, 16.0), (-185.2, 12.6), (-184.4, 46.4), (-113.3, 50.3), (-113.0, 75.8), (-71.4, 77.3), (-34.0, 77.1), (4.6, 75.0), (6.5, 73.2), (6.6, 64.1), (13.25, 64.25), (19.9, 64.4)]   # a point where the ground dips: else the top at level 1, on which one skates, lies 0.9 m above the one that one sees
    stone_wall(k, west[::-1], lambda x, y: ground(x, y) + (3.2 if y > 60 else 4.6), below(2.5), 1.5, 0.05)
    stone_wall(k, [(19.9, 64.4), (20.7, 67.2), (26.4, 73.5), (34.8, 76.5), (80.0, 79.8), (111.0, 82.6), (155.0, 87.6)][::-1], lambda x, y: ground(x, y) + 1.2, below(3.0), 1.2, 0.04)
    # wall of Ellyps promenade on the slope to the river
    ell = [(-83.1, -106.4), (-67.5, -113.2), (-51.0, -124.9), (-29.5, -137.8), (-1.7, -145.4), (20.7, -146.1), (49.9, -153.2), (73.7, -158.2)]
    if k.lod < 2:
        stone_wall(k, ell, lambda x, y: ground(x, y) + 1.4, below(3.0), 0.8, 0.05)


def round_tower(k, x, y, r, h, cone):
    """Mace tower (Buzogany-torony), photos 09 and 10: smooth light shaft, crown that stands out 1 m on brackets with small arches, tall openings under the eaves,
    cone of dark wooden shingles with a stub on its tip."""
    z0 = min(ground(x + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)) - 1.5
    top, R, n = ground(x, y) + h, r + 0.95, (24, 16, 8)[k.lod]
    foot, arch = top - 5.0, top - 3.35                                 # brackets begin, underside of the crown
    with k.at(x, y):
        with k.use("pale"):
            k.lathe([(r * 1.06, z0), (r, foot), (r, arch)], n)
            k.lathe([(r, arch), (R, arch), (R, top)] if k.lod < 2 else [(r, foot), (R, arch), (R, top)], n, crease=40)
            if k.lod < 2:
                m = 18 if k.lod == 0 else 9
                for a in k.ring(m, r - 0.06):
                    w, d = 0.24, R - r + 0.06
                    v = [[s * w, -t, z] for s in (-1, 1) for t, z in ((0, foot), (d * 0.45, foot + 0.35), (d, foot + 1.05), (d, arch + 0.02), (0, arch + 0.02))]
                    k.mesh(v, [[0, 1, 2], [0, 2, 3], [0, 3, 4], [5, 7, 6], [5, 8, 7], [5, 9, 8], [0, 6, 1], [0, 5, 6], [1, 7, 2], [1, 6, 7], [2, 8, 3], [2, 7, 8]])
        if k.lod == 0:                                                # arches between the brackets: the spandrels
            step = 2 * math.pi * R / 18
            with k.use("pale"):
                for a in k.ring(18, R * math.cos(math.pi / 18) - 0.02, 270 + 10):
                    q, s2 = arched(0, arch - 0.75, step - 0.46, 0.72, n=6)[0], step / 2 + 0.02
                    band = Polygon([(-s2, arch - 0.32), (s2, arch - 0.32), (s2, arch + 0.03), (-s2, arch + 0.03)]).difference(q)
                    k.plate(band, 0.12)
        if k.lod < 2:
            with k.use("dark"):
                for a in k.ring(8, R + 0.03):
                    k.mesh([[-0.55, 0, top - 2.0], [0.55, 0, top - 2.0], [0.55, 0, top - 0.1], [-0.55, 0, top - 0.1]], [[0, 1, 2], [0, 2, 3]])
        with k.use("shake"):
            k.lathe([(R + 0.65, top - 0.35), (R * 0.45, top + cone * 0.62), (0, top + cone)], n, crease=60)
        with k.use("shingle"):
            k.lathe([(R - 0.1, top - 0.02), (R + 0.65, top - 0.36)], n)
            if k.lod == 0:
                k.cylinder(0.1, 0.8, 0, 0, top + cone - 0.15, n=6)


def karakas(k):
    """Karakas pasha tower on the west side, rebuilt in 2024: stone shaft with a timber gallery under a pointed roof; 30 m high."""
    x, y, r = 162.2, 84.0, 7.35
    n = (28, 20, 10)[k.lod]
    z0 = min(ground(x + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9))
    with k.at(x, y):
        with k.use("masonry"):
            k.lathe([(r * 1.03, z0 - 1.8), (r, z0 + 15.5)], n)
        if k.lod == 0:
            with k.use("dark"):
                for z, m, w, h in ((z0 + 6.0, 6, 0.7, 1.4), (z0 + 11.0, 8, 0.9, 1.3)):
                    for a in k.ring(m, r + 0.12):
                        k.mesh([[-w / 2, 0, z], [w / 2, 0, z], [w / 2, 0, z + h], [-w / 2, 0, z + h]], [[0, 1, 2], [0, 2, 3]])
        with k.use("shingle"):
            k.lathe([(r, z0 + 15.5), (r + 0.9, z0 + 16.2), (r + 0.9, z0 + 17.5)], n)
            k.lathe([(r + 0.8, z0 + 17.5), (r - 0.4, z0 + 17.5), (r - 0.4, z0 + 20.0)], n)
            if k.lod == 0:
                for a in k.ring(14, r + 0.75):
                    k.box(0.28, 0.28, 2.6, 0, 0, z0 + 17.4)
            k.lathe([(r - 0.45, z0 + 20.0), (r + 1.5, z0 + 20.0)], n)
        with k.use("rooftile"):
            k.lathe([(r + 1.5, z0 + 20.0), (r * 0.45, z0 + 25.5), (0.12, z0 + 29.3)], n, crease=60)
        with k.use("copper"):
            k.lathe([(0.2, z0 + 29.0), (0.05, z0 + 29.7), (0.2, z0 + 30.0), (0, z0 + 30.6)], 7) if k.lod == 0 else None

def materials(k):
    common_materials(k)
    # Colours of the walls: a third more light than at first, and less yellow.  On photo 07, on a grey day, the fronts of the court have 2.2 times the light of the dark setts before them.
    # The ochre plaster of the river front stays: on photo 04 it has a third of the light of the columns.
    k.material("trim", "#d9d0bf", rough=0.8, pattern="ashlar", size=(1.3, 0.55), line=0.006, vary=0.12)
    k.material("balusters", "#d9d0bf", rough=0.8, pattern="lattice", size=(0.36, 50.0), line=0.19)
    k.material("ochre", "#9a846a", rough=0.9, vary=0.18)
    k.material("cream", "#ddd1b8", rough=0.85, pattern="ashlar", size=(1.2, 0.5), line=0.008, vary=0.14)
    k.material("rust", "#aaa190", rough=0.9, pattern="rustic", size=(1.3, 0.55), line=0.03, color2="#797165", vary=0.14)
    k.material("rustlight", "#d6ccb8", rough=0.9, pattern="rustic", size=(1.3, 0.55), line=0.03, color2="#978c79", vary=0.14)
    k.material("pale", "#dbd2bf", rough=0.9, pattern="rustic", size=(1.3, 0.55), line=0.025, color2="#aaa08b", vary=0.14)
    k.material("drumstone", "#d9d0be", rough=0.85, pattern="ashlar", size=(1.1, 0.55), line=0.01, vary=0.18)
    k.material("copper", "#7c9f93", rough=0.7, metal=0.1, pattern="seams", size=(0.62, 1.6), vary=0.14)
    k.material("domecopper", "#658d7f", rough=0.68, metal=0.1, pattern="ashlar", size=(1.0, 0.7), line=0.02, color2="#3f5f55", vary=0.2)
    k.material("slate", "#4b4f50", rough=0.8, pattern="tiles", size=(0.3, 0.3), vary=0.16)
    k.material("glassdoor", "#1d2426", rough=0.1, kind="window", pattern="panes", size=(1.1, 2.2), color2="#3a4a48", line=0.1, lit=0.8)
    k.material("poster", "#8d5f4c", rough=0.7, vary=0.3)
    k.material("metal", "#8d9294", rough=0.6, metal=0.2, pattern="seams", size=(0.6, 2.0), vary=0.12)
    k.material("rock", "#a4957e", rough=0.95, vary=0.25)
    k.material("brick", "#a4705a", rough=0.9, pattern="brick", size=(0.27, 0.08), line=0.012, color2="#c0b29c", vary=0.2)
    k.material("redtile", "#935a45", rough=0.85, pattern="tiles", size=(0.2, 0.32), color2="#6f3524", vary=0.22)
    k.material("rooftile", "#6d5140", rough=0.85, pattern="tiles", size=(0.22, 0.3), color2="#4a372c", vary=0.2)
    k.material("shingle", "#57524a", rough=0.85, pattern="planks", size=(0.2, 1.6), line=0.012, color2="#38342e", vary=0.2)
    k.material("dark", "#1c1b19", rough=1.0)
    k.material("rubble", "#9a9184", rough=0.95, pattern="ashlar", size=(0.42, 0.19), line=0.03, color2="#6d655a", vary=0.36)
    k.material("shake", "#5f5a53", rough=0.9, pattern="scales", size=(0.24, 0.3), line=0.012, color2="#46423d", vary=0.2)
    k.material("relief", "#34463f", rough=0.55, metal=0.3, vary=0.15)
    k.material("bands", "#8f8779", rough=0.8, pattern="paving", size=(0.5, 0.5), line=0.01, vary=0.1)
    k.material("irongate", "#1f2425", rough=0.5, metal=0.5, pattern="lattice", size=(0.16, 1.2), line=0.03)
    k.material("setts", "#5d5c5c", rough=0.85, pattern="paving", size=(0.17, 0.14), line=0.016, color2="#353433", vary=0.3)


WEST = (-129.9, -1.4)                                                # end of the stairs before the west gate: x, altitude over the court


def court_floor(k):
    """Pavement of the Lion court (dark setts, a paler strip along the walls: photos 06, 07), its two light wells, the ways through the gates and the stairs that go down west of the museum."""
    x0, x1, y0, y1 = -93.8, -12.1, -37.7, 25.1
    wells = [[(-93.8, 13.2), (-88.5, 14.4), (-84.9, 16.5), (-76.0, 16.8), (-71.7, 18.7), (-69.6, 18.7), (-69.6, 25.1), (-93.8, 25.1)], [(-33.9, 18.8), (-31.4, 17.7), (-26.1, 16.8), (-19.0, 16.7), (-15.4, 14.5), (-12.1, 13.2), (-12.1, 25.1), (-33.9, 25.1)]]
    floor = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).difference(shapely.union_all([Polygon(w) for w in wells]))
    with k.use("setts"):
        k.flat(floor, 0.0)
        for a, b, c, d in ((x1, 2.1, -0.75, 4.0), (-108.9, x0, 2.6, 5.8), (38.4, 42.8, -60.1, -39.1)):
            k.flat([(a, c), (b, c), (b, d), (a, d)], 0.0)
    if k.lod < 2:
        with k.use("bands"):
            k.flat(floor.difference(shapely.box(x0 + 2.4, y0 + 2.4, x1 - 2.4, y1)), 0.012)
    for w in wells:
        edge = [p for p in w if p[1] < 19.0]
        with k.use("slabs"):
            k.flat(w, -4.6)
        stone_wall(k, edge[::-1], -0.05, -4.6, 0.5, mat="rustlight", cope=None)
        parapet(k, edge[::-1], h=0.9, w=0.42, mat="rustlight")
        rest = (w[len(edge) - 1:] + w[:1])[::-1]                      # along the wings, whose fronts begin only 1.6 m under the court; 6 cm before them
        stone_wall(k, offset_line(rest, 0.06), -0.05, -4.7, 0.5, mat="rustlight", cope=None)
    # west side: stairs from the court down to the garden, lawns beside them; they end on the ground that the laser scan measured there
    x2, z2 = WEST
    n = round(-z2 / 0.155)
    with k.at(-108.9, 4.2, 0, 90):
        with k.use("slabs"):
            if k.lod < 2:
                with k.at(0, 21.0, z2, 180):
                    k.stairs(4.0, n, -z2 / n, 21.0 / n)
            else:
                quad(k, [2, 0, 0], [-2, 0, 0], [-2, 21, z2], [2, 21, z2])
        with k.use("grass"):
            quad(k, [-9.0, 0, 0.1], [-2.0, 0, 0.1], [-2.0, 21, z2 + 0.1], [-9.0, 21, z2 + 0.1]); quad(k, [2.0, 0, 0.1], [5.1, 0, 0.1], [3.4, 21, z2 + 0.1], [2.0, 21, z2 + 0.1])
    slope_rail(k, (-109.0, 2.1, 0.0), (x2, 2.1, z2), posts=(True, True)); slope_rail(k, (-109.0, 6.3, 0.0), (x2, 6.3, z2), posts=(True, True))
    bank = lambda x, y: max(float(np.interp(x, (x2, -108.9), (z2 + 1.0, 1.0))), ground(x, y + 0.8) + 0.2)                      # it holds the hill, which is higher there than the stairs
    stone_wall(k, [(x2, 7.5), (-108.9, 9.3)], bank, lambda x, y: z2 - 2.0, 0.5, mat="masonry")


def lights(k):
    """Warm floodlight on the fronts, the drum and the walls."""
    for x in (-78, -64, -50, -36, -18, -6, 34, 46, 56, 70, 84, 98):
        spot(k, x, -84.0 if x < -20 or x > 40 else -74.0, 1.0, 110, (x, -66, 14))
    for x in (4.0, 20.5):
        spot(k, x, -75.0, 1.0, 120, (12.2, -62, 14))
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        spot(k, DOME[0] + 14.5 * math.cos(a), DOME[1] + 14.5 * math.sin(a), 25.5, 70, (*DOME, 36))
    for x in (-140, -124, -108, -94):
        spot(k, x, -58.0 if x < -112 else -62.0, 1.0, 90, (x, -50, 10))
    for x in (124, 140, 156):
        spot(k, x, -68.0, 1.0, 110, (x, -56, 10))
    for x, y, a in ((-53, -24, (-53, -37, 10)), (-72, -24, (-72, -37, 10)), (-34, -24, (-34, -37, 10)), (-26, 0, (-12, 0, 9)), (-26, -18, (-12, -18, 9)), (-80, 0, (-94, 0, 9)), (-80, -18, (-94, -18, 9)), (-52, 6, (-52, 19, 9)),
                    (52, -13, (36, -13, 9)), (16, 10, (16, -6, 9)), (14, 14, (2, 8, 9)), (60, -22, (60, -39, 9)), (85, -22, (85, -39, 9))):
        spot(k, x, y, 1.0, 120, a)
    # wide light that stands for the hundreds of small lamps on ledges and roofs (photo 12: walls, columns, roof edges and dome are evenly yellow); nothing of it is visible
    for x in (-150, -115, -80, -45, -10, 25, 60, 95, 130, 165):
        spot(k, x, -138, 24.0, 820, (x + (3 if x < 0 else -3), -60, 10))
    for x in (-150, -100, -50, 20, 80, 140):                          # terrace walls and curtain walls from below
        spot(k, x, -150, 2.0, 420, (x, -90, -6))
    for i in range(8):
        a = math.radians(45 * i)
        spot(k, DOME[0] + 34 * math.cos(a), DOME[1] + 34 * math.sin(a), 36.0, 620, (*DOME, 46))
    for x, y, tx, ty in ((-290, 5, -240, 5), (-240, 80, -238, 5), (-185, 92, -185, 46), (-215, -60, -232, -18), (-130, 88, -130, 30), (-60, 105, -60, 40), (20, 100, 20, 40)):
        spot(k, x, y, 0.0, 420, (tx, ty))
    for x, y in ((-50, -104), (-34, -104), (-6, -109), (12, -109), (28, -109), (70, -98), (95, -98), (120, -98), (145, -98)):
        spot(k, x, y, (road_z(x) if x < 45 else ground(x, y)) + 1.0, 70, (x, -88, -2))


def build(k):
    materials(k)
    river_front(k); pavilion(k); dome(k)
    lion_court(k); south_wing(k); west_wing(k); hunyadi_court(k); north_wing(k); roofs(k)
    grounds(k); court_floor(k); statues(k); habsburg(k); fortress(k); lights(k)


def ring_of(poly):
    return [tuple(np.round(p, 2)) for p in np.asarray(shapely.geometry.polygon.orient(poly).exterior.coords)[:-1]]


# ground of the city: our own floors on the terrace, the road below it, the Lion court and the gates; level places for the trees and lamps that stand there
CUT = [TERRACE + [(43.6, -101.0)] + [ROAD_OUT[0]] + CORNER[:5][::-1] + [(48.9, -88.0)] + TERRACE_N[1:] + [(161.6, -89.2), (161.6, -57.0), (106.5, -56.5), (106.5, -74.6), (47.0, -74.6), (47.0, -60.0), (0.5, -60.0), (-23.4, -60.0), (-23.4, -74.6), (-85.2, -74.6),
                                                                                (-85.2, -53.3), (-143.1, -53.3), (-143.1, -45.8), (-169.8, -45.8), (-166.7, -52.1), (-160.0, -53.6)],
       ROAD_OUT + [(-71.6, -88.4), (-64.4, -90.4), (-63.8, -88.5), (-18.4, -88.4), (-18.9, -101.1), (35.4, -101.5), (43.6, -101.0)],
       [(-93.8, -37.7), (-12.1, -37.7), (-12.1, -0.75), (2.0, -0.75), (2.0, 4.0), (-12.1, 4.0), (-12.1, 25.1), (-93.8, 25.1), (-93.8, 5.8), (-108.8, 5.8), (-108.8, 9.3), (-129.9, 7.5), (-129.9, -4.8), (-108.8, -4.8), (-108.8, 2.6), (-93.8, 2.6)],
       [(38.4, -60.0), (42.8, -60.0), (42.8, -39.2), (38.4, -39.2)]]
PADS = [([(53.0, -97.0), (64.0, -97.0), (103.0, -98.0), (103.0, -90.0), (66.0, -90.0), (64.5, -87.0), (52.0, -89.0)], -5.5), ([(103.0, -96.0), (154.0, -96.0), (154.0, -90.0), (103.0, -90.0)], -2.9),       # foot of the northern terrace wall: 6 m and 3 m high in photograph 01
        ([(-157.0, -56.0), (-108.0, -65.0), (-89.0, -70.0), (-80.0, -78.0), (-66.0, -84.0), (-22.0, -84.5), (-22.0, -95.0), (33.0, -95.0), (45.0, -85.0), (150.0, -86.0), (150.0, -50.0), (-85.0, -50.0), (-143.0, -48.0)], 0.0),
        ([(-90.0, -40.0), (116.0, -45.0), (116.0, -6.0), (104.0, 4.0), (70.0, 10.0), (64.0, 17.0), (28.0, 19.0), (3.0, 19.0), (-15.0, 21.0), (-90.0, 21.0), (-105.0, 0.0)], 0.0),
        ([(34.0, -104.5), (26.0, -109.0), (12.0, -109.0), (12.0, -104.5)], road_z(23.0)), ([(6.0, -104.5), (6.0, -109.0), (-10.0, -112.0), (-10.0, -104.5)], road_z(-2.0)), ([(-25.0, -94.0), (-25.0, -103.5), (-40.0, -100.0), (-40.0, -94.0)], road_z(-32.0)),
        ([(-46.0, -93.0), (-46.0, -98.5), (-58.0, -94.5), (-58.0, -93.0)], road_z(-52.0)),
        ([(-163.7, -75.7), (-117.8, -85.7), (-82.0, -97.7), (-84.1, -103.9), (-119.5, -92.1), (-165.1, -82.1)], -20.4),                # foot of the southern curtain wall: the grid of the terrain has humps there
        ([(-160.0, -61.5), (-112.0, -71.5), (-97.5, -75.0), (-97.5, -82.5), (-80.0, -88.0), (-82.0, -96.8), (-117.5, -84.7), (-159.8, -75.5)], -12.4),
        ([(-57.0, -88.9), (-57.0, -96.5), (-64.0, -95.4), (-64.0, -90.5)], road_z(-64.0) - 0.1), ([(-64.0, -90.5), (-64.0, -95.4), (-70.0, -93.7), (-70.0, -89.0)], road_z(-70.0) - 0.1),       # road before the lower gate
        ([(-70.5, -89.0), (-70.5, -98.0), (-76.0, -101.5), (-82.0, -98.0), (-82.0, -88.0), (-73.0, -88.6)], road_z(-75.0) - 0.03), ([(-129.0, -4.6), (-129.0, 7.4), (-136.0, 7.4), (-136.0, -4.6)], WEST[1])]
BOX = (-270, -170, 215, 100)
WAYS = [[(-92.0, 3.8, 0.0), (-109.0, 3.8, 0.0), (-128.0, 3.8, WEST[1] + 0.1)]]      # gate of the Lion Court to the west: the plinth of level 0 runs through it (to be repaired in the model)
REPLACES = ["r6486918", "w1385658763", "w306003619", "w486454446", "w592850906"]


if __name__ == "__main__":
    if not all(Polygon(p).is_valid for p in CUT) or not all(Polygon(p).is_valid for p, _ in PADS):
        raise ValueError("a ground polygon crosses itself")
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], eval(sys.argv[3]), size=eval(sys.argv[4]) if len(sys.argv) > 4 else (480, 320), lod=int(sys.argv[5]) if len(sys.argv) > 5 else 0, night=len(sys.argv) > 6)
        raise SystemExit
    publish("buda_castle", shared_hidden.seen_only(build), E, N, FRONT, ground=GROUND, replaces=REPLACES, cut=CUT, pads=PADS, ways=WAYS,
           info={"name": "Buda Castle", "hu": "Budavári Palota", "year": "1905, rebuilt 1950-1987", "architect": "Miklós Ybl, Alajos Hauszmann, Lajos Hidasi, István Janáky",
                 "text": "Royal palace on the southern end of Castle Hill; National Gallery, Budapest History Museum and National Library."})
