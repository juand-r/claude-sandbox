"""Castle Garden Bazaar (Varkert Bazar), Miklos Ybl 1875-1883: arcades, niche pavilion, gloriette with ramps, stairs pavilion, two palaces, and the Ybl kiosk across the road.

Frame: x along the street towards the north-west (upstream), y away from the river, z = 0 at 105.0 m above the sea,
about the level of the road at the south end.  The model levels the ground itself (PADS): the pavement in front of the walls, the space under the terraces and the garden.
The outlines come from OpenStreetMap; the parts form a bent line of 245 m. No measured heights were found. They were read off the photographs with people, steps (15 cm)
and railings (0.9 m) as a scale: garden terrace 6.4 m above the street at the south arcade and 7.9 m at the gloriette, eaves of the gloriette 4.9 m and tips of its domes 8 m
above the terrace, top of the niche pavilion 7.3 m above the terrace, palaces 17.3 m, tower of the kiosk about 21 m.
In the terrain of 26 December 2026 the quay road is level (104.8 to 105.0 m) and the lane before the palaces 1.3 m higher.  With the heights above the street from the photographs
the garden terrace is almost level too, 7.2 m in the south and 7.7 m (TOP) from the gloriette on.  The yard behind the north arcade (YARD) lies 3 m higher, behind a wall.
Guessed: the front of the stairs pavilion and of the north arcade (no photograph), all back sides of the palaces.

run: python landmarks/castle_garden_bazaar.py [preview]
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import arched, rect  # noqa: E402
from kit.kit import preview  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_palace import column, common_materials, frame, graded, hood, pilaster, publish, quad, rail, slab, slope_rail, spot, spread, stone_wall, urn, wall  # noqa: E402

E, N, FRONT = 215.61, -384.41, 64.2
site = Site(E, N, FRONT)
GROUND = 105.0                                                     # metres above the sea at z = 0; all heights below count from here
SHIFT = site.altitude() - GROUND
SOUTH_TOP, TOP, YARD = 7.2, 7.7, 10.8                              # garden terrace in the south and from the gloriette on, yard behind the north arcade (terrain)
PALACES = 1.1                                                      # the palaces stand on the lane, which is that much higher than the quay road


def front_y(x):
    """y of the front line of the whole row."""
    return float(np.interp(x, [-60.5, -12.2, 12.8, 111.8, 111.9, 135.3, 184.8], [20.1, 11.9, 8.6, -1.2, -4.6, -7.1, -7.3]))


def street(x):
    """Height of the pavement along the walls: the terrain of the lane in the south and of the quay road."""
    return float(np.interp(x, [-60, -40, -22, -4, 14, 30, 185], [1.25, 1.15, 0.8, 0.35, 0.0, -0.12, -0.05]))


def ground(x, y):
    """The ground as the city will have it: the levelled pavement near the row, the terrain elsewhere."""
    return street(x) if x > -62 and y < front_y(x) + 6 else float(site.ground(x, y)) + SHIFT


def garden(x):
    """Height of the garden terrace."""
    return float(np.interp(x, [13, 30], [SOUTH_TOP, TOP]))


SOUTH = ((-60.5, 20.1), (-12.2, 11.9))
NICHE = ((-12.3, 10.9), (12.8, 8.6))
RAMPS = ((12.8, 8.6), (111.8, -1.2))
STAIRS = ((111.2, -4.6), (135.3, -7.1))
NORTH = ((135.3, -7.1), (184.8, -7.3))
ENT = [(0, 0), (0.1, 0.03), (0.1, 0.3), (0.32, 0.42), (0.34, 0.62), (0.5, 0.74), (0.5, 0.86), (0, 0.95)]


def entablature(k, path, z, closed=False, red=True):
    """Cornice of white stone over a row of small blocks of burnt clay; z: its top."""
    with k.use("stone"):
        k.sweep(ENT if k.lod == 0 else [(0, 0), (0.12, 0.3), (0.5, 0.65), (0.5, 0.86), (0, 0.95)] if k.lod == 1 else [(0, 0.2), (0.5, 0.6), (0, 0.95)], path, closed, z - 0.95)
    if red and k.lod < 2:
        with k.use("clay"):
            k.sweep([(0.1, 0), (0.3, 0.02), (0.3, 0.16), (0.1, 0.2)] if k.lod == 0 else [(0.1, 0), (0.33, 0.1), (0.1, 0.22)], path, closed, z - 0.76)


def arcade(k, p, q, n, top, depth=9.0, urns=True, back=0.6):
    """Row of round arches with shops behind them, garden terrace with railing and vases on top."""
    with k.along(p, q) as L:
        step = L / n
        foot = min(ground(*p), ground(*q)) - 1.5
        zf = [ground(*(np.array(p) + (np.array(q) - np.array(p)) * (i + 0.5) / n)) for i in range(n)]
        ax = spread(0, L, n)
        zt = top - 1.75
        op = [arched(x, max(z, zt - 6.2) + 0.12, 3.0, zt - max(z, zt - 6.2) - 0.12, n=9) for x, z in zip(ax, zf)]
        with k.use("stone"):
            wall(k, L, top - 0.9 - foot, op, z=foot, depth=0.7, glass="shop")
            for i, o in enumerate(op):
                frame(k, o, 0.3, 0.1, "stone", key=True)
        for i in range(n + 1):
            x = min(max(i * step, 0.45), L - 0.45)
            z = min(zf[min(i, n - 1)], zf[max(i - 1, 0)])
            with k.use("rusticwhite"):
                if k.lod < 2:
                    slab(k, x, z - 0.8, 0.95, 0.42, zt - 1.55 - z + 0.8, bottom=False)
            with k.use("stone"):
                if k.lod == 0:
                    slab(k, x, zt - 1.55, 1.1, 0.5, 0.22); slab(k, x, zt - 1.33, 0.8, 0.34, top - 0.95 - zt + 1.33, bottom=False, top=False)
            if 0 < i < n and k.lod < 2:
                k.lamp(x, -0.9, zt - 1.9, 2.5)
        entablature(k, [(0, 0), (L, 0)], top + 0.05)
        rail(k, [(0, 0.05), (L, 0.05)], 0.95, top + 0.05, post=step / 2, w=0.32, mat="stone")
        if urns:
            for i in range(n):
                urn(k, ax[i], 0.05, top + 1.0, 1.15, "stone")
        with k.use("gravel"):
            quad(k, [0, 0, top], [L, 0, top], [L, depth, top], [0, depth, top])
        with k.use("stone"):
            for x, s in ((0, 1), (L, -1)):
                w = [[x, depth, foot], [x, 0, foot], [x, 0, top], [x, depth, top]]
                k.face(w if s > 0 else w[::-1])
            quad(k, [L, depth, foot], [0, depth, foot], [0, depth, top], [L, depth, top])      # edge towards the garden
        pergola(k, 0.8, L - 0.8, depth - back, lambda u: top)


def pergola(k, a, b, v, z, step=4.4, h=3.0):
    """One row of supports, a brick pillar and a round stone column in turn, two beams and short cross-beams; z: function of x."""
    n = max(2, round((b - a) / step))
    xs = np.linspace(a, b, n + 1)
    for i, x in enumerate(xs):
        zz = z(x)
        with k.use("stone"):
            k.box(0.85, 0.85, 0.75, x, v, zz - 0.1)
        if i % 2 == 0:
            with k.use("yellowbrick"):
                k.box(0.66, 0.66, h - 1.0, x, v, zz + 0.65, top=False)
        else:
            with k.use("stone"):
                k.lathe([(0.24, 0.65), (0.21, h - 0.5), (0.2, h - 0.35)], 10, x, v, zz)
        with k.use("stone"):
            k.box(0.86, 0.86, 0.22, x, v, zz + h - 0.35, bottom=True)
    if k.lod == 2:
        with k.use("stone"):
            quad(k, [a, v - 0.7, z(a) + h + 0.2], [b, v - 0.7, z(b) + h + 0.2], [b, v + 0.7, z(b) + h + 0.2], [a, v + 0.7, z(a) + h + 0.2])
        return
    with k.use("stone"), k.nocollide():
        for x0, x1 in zip(xs[:-1], xs[1:]):
            z0, z1 = z(x0) + h - 0.13, z(x1) + h - 0.13
            v_ = [[x, y, t] for x, zz in ((x0, z0), (x1, z1)) for y in (v - 0.22, v + 0.22) for t in (zz, zz + 0.3)]
            k.mesh(v_, [[0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [1, 5, 7], [1, 7, 3], [0, 2, 6], [0, 6, 4]])
        m = max(2, int((b - a) / (0.72 if k.lod == 0 else 1.6)))
        for x in np.linspace(a, b, m + 1):
            k.box(0.14, 1.9, 0.2, x, v, z(x) + h + 0.15, bottom=True)


def broad_pergola(k, a, b, v0, v1, z, h=3.0):
    """Pergola beside the gloriette: pairs of columns in front, brick pillars behind, beams across."""
    with k.use("stone"):
        for x in (a + 0.35, b - 0.45, b - 1.2) if abs(b) > abs(a) else (b - 0.35, a + 0.45, a + 1.2):
            if k.lod < 2:
                k.box(0.6, 0.6, 0.15, x, v0, z + 0.9); k.lathe([(0.22, 1.05), (0.19, h - 0.2)], 10, x, v0, z); k.box(0.55, 0.55, 0.2, x, v0, z + h - 0.25, bottom=True)
        o = (b - 0.8) if abs(b) > abs(a) else (a + 0.8)
        k.box(1.7, 1.0, 1.0, o, v0, z - 0.05)
        for v in (v0, v1):
            k.box(b - a, 0.24, 0.3, (a + b) / 2, v, z + h - 0.05, bottom=True)
        if k.lod < 2:
            for x in np.linspace(a + 0.15, b - 0.15, 7 if k.lod == 0 else 4):
                k.box(0.14, v1 - v0 + 1.2, 0.2, x, (v0 + v1) / 2, z + h + 0.25, bottom=True)
    with k.use("yellowbrick"):
        k.box(0.66, 0.66, h, o, v1, z)


def niche(k):
    """Niche pavilion (Fulkepavilon): a block with a wide arch above the terrace on both sides; painted vault, balcony on brackets, groups of statues on the corners."""
    p, q = NICHE
    with k.along(p, q) as L:
        G, c, w = SOUTH_TOP, L / 2, 11.2
        foot = -1.5
        g = [ground(*(np.array(p) + (np.array(q) - np.array(p)) * t)) for t in (0.15, 0.5, 0.85)]
        holes = [arched(c, g[1] + 0.1, 3.2, 4.6, n=9, fill="door")] + [arched(c + s * 9.0, g[1] + 0.15, 2.4, 4.4, n=8) for s in (-1, 1)] + [rect(c + s * 3.6, g[1] + 1.6, 1.3, 2.2) for s in (-1, 1)]
        with k.use("rusticwhite"):
            wall(k, L, G - 0.9 - foot, holes, z=foot, depth=0.55, glass="shop", door="shop")
        for o in holes:
            frame(k, o, 0.28, 0.12, "stone", key=True)
        for x in (0.5, L - 0.5, c - w / 2 + 0.7, c + w / 2 - 0.7):
            pilaster(k, x, foot, G - 0.9 - foot, 1.3, 0.3, "rusticwhite", cap=False)
        entablature(k, [(0, 0), (c - w / 2, 0), (c - w / 2, -0.35), (c + w / 2, -0.35), (c + w / 2, 0), (L, 0)], G + 0.05)
        with k.use("gravel"):
            for a, b in ((0, c - w / 2), (c + w / 2, L)):
                quad(k, [a, 0, G], [b, 0, G], [b, 10, G], [a, 10, G])
            quad(k, [c - w / 2, 8.0, G], [c + w / 2, 8.0, G], [c + w / 2, 10, G], [c - w / 2, 10, G])       # behind the block, up to the edge of the terrace
        with k.use("stone"):
            quad(k, [c - w / 2, -0.35, G], [c + w / 2, -0.35, G], [c + w / 2, 0.1, G], [c - w / 2, 0.1, G])
            for x, s in ((0, 1), (L, -1)):
                f = [[x, 10, foot], [x, 0, foot], [x, 0, G], [x, 10, G]]
                k.face(f if s > 0 else f[::-1])
            quad(k, [L, 10, foot], [0, 10, foot], [0, 10, G], [L, 10, G])
        for a, b in ((0.1, c - w / 2), (c + w / 2, L - 0.1)):
            rail(k, [(a, 0.05), (b, 0.05)], 0.95, G + 0.05, post=2.6, w=0.32, mat="stone")
        D, r, spring, top = 8.6, 3.55, G + 1.15, G + 5.5
        # block above the terrace: front and back wall with the arch, niches 3.6 m deep
        for v, yaw in ((-0.2, 0), (D, 180)):
            with k.at(c, v, 0, yaw):
                arch = arched(0, G, 2 * r, spring - G + r, fill="open", n=20)
                with k.use("rusticwhite"):
                    k.wall(w, top - G, [arch], x=-w / 2, z=G, depth=0.6)
                t = np.linspace(math.pi, 0, k.seg(20, 8) + 1)
                with k.use("stone"):                                  # raised arch with a red bead, key stone
                    if k.lod == 0:
                        ri, ro = r, r + 0.62
                        for a0, a1 in zip(t[:-1], t[1:]):
                            c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
                            quad(k, [ri * c0, -0.12, spring + ri * s0], [ri * c1, -0.12, spring + ri * s1], [ro * c1, -0.12, spring + ro * s1], [ro * c0, -0.12, spring + ro * s0])
                            quad(k, [ro * c0, -0.12, spring + ro * s0], [ro * c1, -0.12, spring + ro * s1], [ro * c1, 0, spring + ro * s1], [ro * c0, 0, spring + ro * s0])
                        for s in (-1, 1):
                            slab(k, s * (r + 0.3), G + 0.0, 0.75, 0.25, spring - G - 0.2, bottom=False); slab(k, s * (r + 0.3), spring - 0.22, 0.95, 0.4, 0.24)
                        slab(k, 0, spring + r - 0.1, 1.5, 0.35, 1.0)
                if k.lod == 0:
                    with k.use("clay"):
                        for a0, a1 in zip(t[:-1], t[1:]):
                            c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
                            ri, ro = r + 0.42, r + 0.55
                            quad(k, [ri * c0, -0.15, spring + ri * s0], [ri * c1, -0.15, spring + ri * s1], [ro * c1, -0.15, spring + ro * s1], [ro * c0, -0.15, spring + ro * s0])
                with k.use("fresco"):                                 # painted triangles beside the arch
                    for s in k.mirrored("x"):
                        pts = [((r + 0.72) * math.cos(a), spring + (r + 0.72) * math.sin(a)) for a in np.linspace(0.32, math.pi / 2 - 0.25, k.seg(7, 3) + 1)]
                        for a, b in zip(pts[:-1], pts[1:]):
                            k.face([[a[0], -0.03, a[1]], [r + 0.75, -0.03, top - 0.2], [b[0], -0.03, b[1]]])
                back = 3.7
                with k.use("coffer"):                                 # vault
                    for a0, a1 in zip(t[:-1], t[1:]):
                        u0, u1 = r * (math.pi - a0), r * (math.pi - a1)
                        quad(k, [r * math.cos(a1), 0.6, spring + r * math.sin(a1)], [r * math.cos(a0), 0.6, spring + r * math.sin(a0)], [r * math.cos(a0), back, spring + r * math.sin(a0)], [r * math.cos(a1), back, spring + r * math.sin(a1)],
                             uv=[[u1, 0], [u0, 0], [u0, back], [u1, back]])
                with k.use("stone"):
                    for s in (-1, 1):
                        f = [[s * r, 0.6, G], [s * r, back, G], [s * r, back, spring], [s * r, 0.6, spring]]
                        k.face(f[::-1] if s > 0 else f)
                    k.flat([(-r, -0.2), (r, -0.2), (r, back), (-r, back)], G + 0.01)
                with k.use("mural"):
                    k.face([[-r, back, G], [r, back, G]] + [[r * math.cos(a), back, spring + r * math.sin(a)] for a in t[::-1]])
                with k.at(0, back - 0.02):
                    d = rect(0, G + 0.1, 1.5, 2.6)
                    with k.use("stone"):
                        if k.lod == 0:
                            frame(k, d, 0.3, 0.15, "stone"); hood(k, 0, G + 3.05, 2.6, 0.35, 0.25, "curve", "stone")
                    with k.use("door"):
                        k.mesh([[-0.75, -0.03, G + 0.1], [0.75, -0.03, G + 0.1], [0.75, -0.03, G + 2.7], [-0.75, -0.03, G + 2.7]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [1.5, 0], [1.5, 2.6], [0, 2.6]])
                for s in (-1, 1):                                     # coats of arms on the corner pillars
                    if k.lod == 0:
                        with k.use("stone"):
                            k.blobs([(s * 4.75, -0.05, G + 3.9, 0.3, 0.16, 0.5), (s * 4.75, -0.1, G + 4.55, 0.2, 0.18, 0.2), (s * 4.75, -0.05, G + 3.1, 0.14, 0.1, 0.35)], 0.09, tris=160)
        with k.use("rusticwhite"):
            for x, s in ((c - w / 2, -1), (c + w / 2, 1)):
                f = [[x, -0.2, G], [x, D, G], [x, D, top], [x, -0.2, top]]
                k.face(f if s > 0 else f[::-1])
        box = [(c - w / 2, -0.2), (c + w / 2, -0.2), (c + w / 2, D), (c - w / 2, D)]
        entablature(k, box, top + 0.85, closed=True)
        rail(k, [(c - w / 2 + 0.2, 0), (c + w / 2 - 0.2, 0), (c + w / 2 - 0.2, D - 0.2), (c - w / 2 + 0.2, D - 0.2)], 1.15, top + 0.85, post=3.4, w=0.4, closed=True, mat="stone")
        with k.use("roofgreen"):
            k.hip_roof([(c - w / 2 + 0.3, 0.1), (c + w / 2 - 0.3, 0.1), (c + w / 2 - 0.3, D - 0.3), (c - w / 2 + 0.3, D - 0.3)], 1.3, top + 0.7)
        for x in (c - w / 2 + 0.7, c + w / 2 - 0.7):
            for y in (0.4, D - 0.6):
                with k.use("stone"):
                    k.box(1.1, 1.1, 1.25, x, y, top + 0.85)
                with k.use("grey"):
                    if k.lod < 2:                                     # helmets and flags in cast stone
                        k.statue(1.9, "wings", x, y, top + 2.1, 0 if y < 2 else 180, tris=420)
        with k.use("stone"):                                          # balcony on brackets
            k.box(5.2, 1.5, 0.35, c, -0.95, G - 0.35, bottom=True)
            if k.lod == 0:
                for s in (-1, 1):
                    k.box(0.5, 1.2, 0.8, c + s * 2.1, -0.75, G - 1.15, bottom=True)
        rail(k, [(c - 2.5, -0.2), (c - 2.5, -1.6), (c + 2.5, -1.6), (c + 2.5, -0.2)], 0.95, G, post=9, w=0.3, mat="stone", real=True)
        for a, b in ((0.4, c - w / 2 - 0.4), (c + w / 2 + 0.4, L - 0.4)):
            pergola(k, a, b, 5.5, lambda u: G, step=3.0)
        spot(k, c - 5, -4, 1.0, 45, (c, 0, 9)); spot(k, c + 5, -4, 1.0, 45, (c, 0, 9)); k.lamp(c, 1.2, G + 0.6, 9)


def gloriette(k):
    """Stairs from the street, door between columns, loggia with four arches, four statues and two small copper domes; ramps on both sides that turn at their outer ends."""
    p, q = RAMPS
    with k.along(p, q) as L, k.at(L / 2):
        street, land, T = ground(62.0, 3.0), 2.05, TOP
        # stairs and landing
        n = 9
        with k.use("slabs"):
            with k.at(0, 0.6, street - 0.05):
                k.stairs(17.4, n, (land - street + 0.05) / n, 0.36) if k.lod < 2 else quad(k, [-8.7, 0, 0], [8.7, 0, 0], [8.7, 3.2, land - street], [-8.7, 3.2, land - street])
            k.flat([(-13.5, 3.84), (13.5, 3.84), (13.5, 8.4), (-13.5, 8.4)], land)
        for s in k.mirrored("x"):
            with k.use("stone"):
                k.box(0.9, 0.9, 2.4, 9.3, 0.4, street - 1.0); k.box(0.9, 0.9, 1.4, 9.3, 4.3, land - 0.4)
            slope_rail(k, (9.3, 0.8, street + 0.1), (9.3, 3.9, land), mat="stone", posts=(False, False))
        lower_walls(k, land, T)
        loggia(k, T)
        for s in k.mirrored("x"):
            ramps(k, land, T, 1)
        if k.lod < 2:
            fountain(k)


def lower_walls(k, land, T):
    """Lower storey of the gloriette: middle part with the door, brick sides with framed niches."""
    foot = -1.0
    zc = T - 0.9
    d = arched(0, land + 0.05, 2.3, 4.2, n=10, fill="door")
    with k.at(0, 7.5):
        with k.use("stone"):
            wall(k, 7.4, zc - foot, [d], x=-3.7, z=foot, depth=0.9, door="shop")
            for s in (-1, 1):
                f = [[s * 3.7, 0, foot], [s * 3.7, 0.9, foot], [s * 3.7, 0.9, zc], [s * 3.7, 0, zc]]
                k.face(f if s > 0 else f[::-1])
            frame(k, d, 0.4, 0.18, "stone", key=True)
            for s in (-1, 1):
                for x in (1.75, 3.35):
                    column(k, 3.2 if x < 2 else zc - land - 0.2, 0.2 if x < 2 else 0.26, s * x, -0.3, land + 0.1)
                if k.lod == 0:
                    k.box(0.8, 0.6, 0.25, s * 1.75, -0.2, land + 3.3, bottom=True)
        if k.lod == 0:
            with k.use("clay"):                                       # round reliefs of burnt clay
                for s in (-1, 1):
                    with k.at(s * 2.55, -0.03, land + 4.0, 0, 90):
                        k.cylinder(0.48, 0.1, n=14)
        entablature(k, [(-3.7, 0.9), (-3.7, 0), (3.7, 0), (3.7, 0.9)], T + 0.02, red=False)
    for s in k.mirrored("x"):
        with k.at(3.7, 8.4):
            w = 5.2
            o = arched(w / 2, land + 0.9, 1.0, 2.2, fill="blind", n=7)
            with k.use("yellowbrick"):
                k.wall(w, zc - foot, [], z=foot)
            if k.lod == 0:
                with k.use("glass"):
                    k.mesh([[w / 2 - 0.5, -0.03, land + 1.0], [w / 2 + 0.5, -0.03, land + 1.0], [w / 2 + 0.5, -0.03, land + 2.9], [w / 2 - 0.5, -0.03, land + 2.9]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [1, 0], [1, 1.9], [0, 1.9]])
                frame(k, rect(w / 2, land + 1.0, 1.0, 1.9), 0.24, 0.16, "stone", sill=0.2)
            hood(k, w / 2, land + 3.2, 1.9, 0.35, 0.2, "gable", "stone")
            for x in (0.35, w - 0.45):
                pilaster(k, x, foot, zc - foot, 0.7 if x < 1 else 0.9, 0.12, "stone", cap=False)
            entablature(k, [(0, 0), (w, 0), (w, 5.0)], T + 0.02, red=False)
            rail(k, [(0, -0.1), (w - 1.7, -0.1)], 0.9, T + 0.02, post=5, w=0.3, mat="stone", real=k.lod == 0)
        with k.use("yellowbrick"):
            k.face([[8.9, 8.4, foot], [8.9, 13.4, foot], [8.9, 13.4, zc], [8.9, 8.4, zc]])
        broad_pergola(k, 4.5, 8.8, 8.7, 13.0, T)
    with k.use("slabs"):
        k.flat([(-3.7, 7.5), (3.7, 7.5), (3.7, 8.4), (8.9, 8.4), (8.9, 14.2), (-8.9, 14.2), (-8.9, 8.4), (-3.7, 8.4)], T)


def loggia(k, T):
    """Upper storey: walls with four arches to both sides, eaves with red tiles, two square towers with domes of copper scales."""
    w, y0, y1, h = 9.0, 8.6, 12.6, 4.2
    ax = [(-3.0, 1.5), (-0.86, 1.45), (0.86, 1.45), (3.0, 1.5)]
    for y, yaw in ((y0, 0), (y1, 180)):
        with k.at(0, y, T, yaw):
            op = [arched(x, 0.0, b, 3.5, fill="open", n=8) for x, b in ax]
            with k.use("stone"):
                k.wall(w, h, op, x=-w / 2, depth=0.5)
                with k.at(0, 0.5, 0, 180):                            # its inner side
                    k.wall(w, h, op, x=-w / 2, depth=0.01)
            for o in op:
                frame(k, arched(float(o[0].centroid.x), 2.0, 1.48, 1.5, n=8), 0.16, 0.06, "stone", edge=False)
            if k.lod == 0:
                with k.use("clay"):
                    for x, b in ax:
                        slab(k, x, 3.42, 0.28, 0.14, 0.42)
                    for x in (-4.2, -1.95, 1.95, 4.2):
                        slab(k, x, 3.75, 0.9, 0.12, 0.18)
            for x in (-4.2, -1.95, 1.95, 4.2):
                pilaster(k, x, 0, h, 0.62, 0.1, "stone", cap=False)
            if yaw == 0:
                for a, b in ((-1.6, 1.6),):
                    rail(k, [(a, -0.9), (b, -0.9)], 0.9, 0, post=1.6, w=0.3, mat="stone", real=k.lod == 0)
                for x in (-4.15, -1.95, 1.95, 4.15):                  # the four statues on their pedestals
                    with k.use("stone"):
                        k.box(0.8, 0.8, 1.15, x, -0.75, -0.05)
                        if k.lod < 2:
                            k.box(0.95, 0.95, 0.12, x, -0.75, 1.1, bottom=True)
                            k.statue(2.05, "robe" if x < 0 else "standing", x, -0.75, 1.2, tris=700)
    with k.use("stone"):
        for x, s in ((-w / 2, -1), (w / 2, 1)):
            with k.at(x, (y0 + y1) / 2, T, 90 * s):
                k.wall(y1 - y0, h, [arched(0, 0, 1.9, 3.3, fill="open", n=8)], x=-(y1 - y0) / 2, depth=0.5)
                with k.at(0, 0.5, 0, 180):
                    k.wall(y1 - y0, h, [arched(0, 0, 1.9, 3.3, fill="open", n=8)], x=-(y1 - y0) / 2, depth=0.01)
        k.flat([(-w / 2, y0), (w / 2, y0), (w / 2, y1), (-w / 2, y1)], T + h + 0.55)
        k.face([[w / 2, y0, T + h - 0.1], [-w / 2, y0, T + h - 0.1], [-w / 2, y1, T + h - 0.1], [w / 2, y1, T + h - 0.1]])
    box = [(-w / 2, y0), (w / 2, y0), (w / 2, y1), (-w / 2, y1)]
    entablature(k, box, T + h + 0.8, closed=True)
    with k.use("redtile"):
        k.sweep([(0.55, 0.8), (0.72, 0.8), (0.72, 0.92), (-0.55, 1.2)] if k.lod < 2 else [(0.6, 0.8), (-0.5, 1.2)], box, closed=True, z=T + h)
    for s in (-1, 1):
        x, y = s * 2.97, (y0 + y1) / 2
        z = T + h + 0.85
        with k.use("stone"):
            k.box(2.8, 2.8, 0.75, x, y, z)
            if k.lod < 2:
                k.sweep([(0, 0), (0.12, 0.05), (0.12, 0.16), (0, 0.2)], [(x - 1.4, y - 1.4), (x + 1.4, y - 1.4), (x + 1.4, y + 1.4), (x - 1.4, y + 1.4)], closed=True, z=z + 0.6)
            for a in (-1.15, 1.15):
                for b in (-1.15, 1.15):
                    if k.lod == 0:
                        k.box(0.42, 0.42, 0.35, x + a, y + b, z + 0.75); k.lathe([(0.12, 0), (0.07, 0.1), (0.14, 0.3), (0.06, 0.45), (0.12, 0.65), (0.05, 0.85), (0.08, 1.0), (0, 1.15)], 7, x + a, y + b, z + 1.1)
        with k.use("scales"):
            k.lathe([(1.02, 0.7), (1.08, 0.95), (1.17, 1.3), (1.12, 1.75), (0.92, 2.2), (0.58, 2.58), (0.2, 2.78), (0.13, 2.85)][::1 if k.lod < 2 else 2] + [(0, 2.9)] * (k.lod == 2), (20, 14, 6)[k.lod], x, y, z, crease=70)
        with k.use("copper"):
            if k.lod < 2:
                k.lathe([(0.26, 2.78), (0.1, 3.0), (0.22, 3.2), (0.06, 3.45), (0.03, 4.4), (0, 4.45)], 8, x, y, z)
            if k.lod == 0:
                k.box(0.55, 0.03, 0.22, x + 0.2, y, z + 4.2, bottom=True)
    k.lamp(0, (y0 + y1) / 2, T + 3.2, 14)
    for x in (-7, 7):
        spot(k, x, 4.2, 4.2, 40, (0, 8.6, 11))


def ramps(k, land, T, s):
    """One side of the ramps, x towards the outer end: strip of lawn behind the fence, lower ramp going out, platform, upper ramp coming back, garden wall."""
    x0, x1, xe = 13.5, 45.0, 49.2
    zm, foot = T - 2.85, land - 2.7
    zl = lambda x: float(np.interp(x, [x0, x1], [land + 0.9, zm]))
    zu = lambda x: float(np.interp(x, [x0, x1], [T - 0.95, zm]))
    x_step0, x_step1 = 10.2, x0
    with k.use("cobble"):
        quad(k, [x0, 3.9, zl(x0)], [x1, 3.9, zl(x1)], [x1, 8.5, zl(x1)], [x0, 8.5, zl(x0)])
        quad(k, [x0, 8.9, zu(x0)], [x1, 8.9, zu(x1)], [x1, 13.4, zu(x1)], [x0, 13.4, zu(x0)])
        k.flat([(x1, 3.9), (xe, 3.9), (xe, 13.4), (x1, 13.4)], zm)
    with k.use("slabs"):                                              # steps at the beginning of both ramps
        for y0, y1, a, b in ((3.9, 8.4, land, zl(x0)), (8.9, 13.4, None, None)):
            if a is not None:
                with k.at(x_step0 + 1.2, (y0 + y1) / 2, a, 90 - 180):
                    k.stairs(y1 - y0, 6, (b - a) / 6, 0.35) if k.lod < 2 else None
            else:
                with k.at(x0, (y0 + y1) / 2, zu(x0), 90):
                    k.stairs(y1 - y0, 6, (T - zu(x0)) / 6, 0.4) if k.lod < 2 else None
        k.flat([(8.8, 8.9), (x0 - 2.4, 8.9), (x0 - 2.4, 14.2), (8.8, 14.2)], T)
    line = lambda y: [(x0 - 2.1, y), (x0, y), (x1, y), (xe, y)]
    # front wall of the lower ramp (seen from the street), wall between the ramps, garden wall behind
    stone_wall(k, line(3.9), [land, zl(x0), zm, zm], foot, 0.35, mat="yellowbrick", cope="stone", cope_h=0.18)
    stone_wall(k, [(8.8, 8.9)] + line(8.9), [T, T, zu(x0), zm, zm], land - 0.3, 0.4, mat="yellowbrick", cope="stone", cope_h=0.18)
    stone_wall(k, [(xe, 3.9), (xe, 13.9)], zm, foot, 0.35, mat="yellowbrick", cope="stone", cope_h=0.18)
    stone_wall(k, [(8.9, 13.5), (xe + 0.4, 13.5)], T, land, 0.5, mat="yellowbrick", cope="stone", cope_h=0.18)
    if k.lod == 0:
        with k.use("rusticwhite"):                                    # stone bands on the front wall
            for x in np.linspace(x0 + 0.4, xe - 0.4, 9):
                k.box(0.8, 0.2, zl(min(x, x1)) - 1.2, x, 3.85, 1.2, top=False)
    slope_rail(k, (x0, 4.1, zl(x0) + 0.15), (x1, 4.1, zm + 0.15), mat="stone", w=0.3); slope_rail(k, (x0, 9.1, zu(x0) + 0.15), (x1, 9.1, zm + 0.15), mat="stone", w=0.3)
    rail(k, [(x1, 4.1), (xe - 0.2, 4.1), (xe - 0.2, 13.3)], 0.95, zm + 0.15, post=3, w=0.3, mat="stone")
    rail(k, [(x0 - 0.2, 13.7), (xe, 13.7)], 0.9, T + 0.15, post=4.0, w=0.3, mat="stone")
    with k.use("gravel"):
        k.flat([(x0 - 2.4, 13.5), (xe + 0.4, 13.5), (xe + 0.4, 17.8), (x0 - 2.4, 17.8)], T)
        k.flat([(0, 14.2), (x0 - 2.4, 14.2), (x0 - 2.4, 17.8), (0, 17.8)], T)
    pergola(k, 9.8, 48.8, 15.4, lambda u: T)
    # iron fence on a low stone wall at the street
    g = lambda x: ground(62.3 + s * x, 3.8 - s * x * 0.1)
    with k.use("stone"):
        for a, b in zip(np.linspace(9.8, xe, 6)[:-1], np.linspace(9.8, xe, 6)[1:]):
            z = min(g(a), g(b))
            k.box(b - a, 0.4, 1.5, (a + b) / 2, 0.2, z - 1.0); k.box(0.6, 0.6, 3.1, b, 0.2, z - 1.0)
            with k.use("fence"), k.nocollide():
                for d in (1, -1):
                    f = [[a, 0.2 - 0.02 * d, z + 0.5], [b, 0.2 - 0.02 * d, z + 0.5], [b, 0.2 - 0.02 * d, z + 1.9], [a, 0.2 - 0.02 * d, z + 1.9]]
                    k.mesh(f, [[0, 1, 2], [0, 2, 3]] if d > 0 else [[2, 1, 0], [3, 2, 0]], uv=[[a, 0], [b, 0], [b, 1.4], [a, 1.4]])


def fountain(k):
    """Round basin with a bronze child on rocks in the garden behind the gloriette."""
    z = TOP
    with k.at(1.0, 24.0, z):
        with k.use("stone"):
            k.lathe([(5.0, -0.3), (5.0, 0.5), (4.5, 0.62), (4.3, 0.55), (4.2, 0.1)], 32, crease=50)
        with k.use("water"):
            k.flat([(4.3 * math.cos(t), 4.3 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]], 0.38)
        if k.lod < 2:
            with k.use("rock"):
                k.blobs([(0, 0, 0.4, 1.6, 1.4, 0.6), (0.3, 0.2, 0.9, 0.9, 0.8, 0.5), (-0.9, -0.5, 0.4, 0.8, 0.7, 0.4)], 0.16, 0.22, tris=420)
            with k.use("bronze"):
                k.statue(1.5, "seated", 0.1, 0.1, 1.3, tris=420)


def stairs_pavilion(k):
    """Pavilion with the winding stairs between street and garden: three arched doors, five arched windows, round lantern roof. No photograph of its front was found."""
    p, q = STAIRS
    with k.along(p, q) as L:
        G, foot, top, D = TOP, -1.5, TOP + 3.8, 9.5
        zf = max(ground(*p), ground(*q)) + 0.05
        doors = [arched(L / 2, zf, 3.4, 5.0, fill="door", n=10)] + [arched(L / 2 + s * 7.0, zf + 0.6, 2.4, 3.9, n=9) for s in (-1, 1)]
        with k.use("rusticwhite"):
            wall(k, L, G - 1.0 - foot, doors, z=foot, depth=0.6, glass="shop", door="shop")
        for o in doors:
            frame(k, o, 0.32, 0.14, "stone", key=True)
        ax = spread(1.0, L - 1.0, 5)
        win = [arched(x, G + 0.7, 1.9, 2.6, n=8) for x in ax]
        with k.use("yellowbrick"):
            wall(k, L, top - 0.85 - G + 0.2, win, z=G - 0.2, depth=0.4)
        for o in win:
            frame(k, o, 0.24, 0.06, "stone", sill=0.16, key=True, edge=False)
        for x in [0.55] + [(a + b) / 2 for a, b in zip(ax[:-1], ax[1:])] + [L - 0.55]:
            pilaster(k, x, G, top - 0.85 - G, 0.75, 0.2, "stone")
        box = [(0, D), (0, 0), (L, 0), (L, D)]
        entablature(k, box, G, red=True); entablature(k, box, top, closed=True)
        for a, b, n in (((L, 0), (L, D), 2), ((L, D), (0, D), 5), ((0, D), (0, 0), 2)):
            with k.along(a, b) as S:
                w = [arched(x, G + 0.7, 1.7, 2.6, n=8) for x in spread(0.6, S - 0.6, n)]
                with k.use("yellowbrick"):
                    wall(k, S, top - 0.85 - foot, w, z=foot, depth=0.35)
                for o in w:
                    frame(k, o, 0.22, 0.06, "stone", sill=0.16, edge=False)
        rail(k, [(0.2, 0.2), (L - 0.2, 0.2), (L - 0.2, D - 0.2), (0.2, D - 0.2)], 1.0, top, post=4.4, closed=True, mat="stone")
        with k.use("gravel"):
            k.flat([(0, 0), (L, 0), (L, D), (0, D)], top - 0.05)
        with k.use("stone"):
            k.lathe([(5.3, top - 0.1), (5.3, top + 1.6), (5.6, top + 1.75), (5.6, top + 2.0)], 24, L / 2, 6.4)
        with k.use("roofgreen"):
            k.lathe([(5.75, top + 2.0), (3.0, top + 3.1), (0.5, top + 3.6), (0, top + 3.65)], 24, L / 2, 6.4, crease=60)
        with k.use("yellowbrick"):
            k.lathe([(5.9, foot), (5.9, top)], 24, L / 2, 9.0, 0, 0, 180)
        k.lamp(L / 2, -1.2, zf + 4.4, 9)


def palaces(k):
    """The two palaces at the south end: base of big stone blocks, brick storeys with framed windows, railing on the northern one, chimneys."""
    P = [(-100.2, 40.6), (-60.5, 20.1)]
    foot, string, top = -1.5, 7.6, 16.0
    h1, h2 = 8.45, 12.6

    def storeys(L, ax, right, depth=0.35, garden_side=False):
        a = [rect(x, h1, 1.3, 2.9) for x in ax]
        b = [rect(x, h2, 1.15, 1.7) for x in ax]
        with k.use("darkbrick"):
            wall(k, L, top - 0.9 - string, a + b, z=string, depth=depth)
        for o in a:
            frame(k, o, 0.24, 0.06, "stone", sill=0.0, edge=False)
        for o in b:
            frame(k, o, 0.2, 0.06, "stone", sill=0.16, edge=False)
        for x in ax:
            hood(k, x, h1 + 3.2, 2.2, 0.34, 0.2, "gable" if right else "flat", "stone")
            if k.lod == 0:
                with k.use("stone"):
                    slab(k, x, string + 0.35, 1.5, 0.1, 0.45)
        with k.use("clay" if right else "stone"):
            if k.lod < 2:
                slab(k, L / 2, top - 1.6, L, 0.06, 0.66)
        with k.use("rusticwhite"):
            for x in (0.5, L - 0.5):
                if k.lod < 2:
                    slab(k, x, string, 1.0, 0.1, top - 0.9 - string, top=False, bottom=False)

    with k.along(*P) as L:
        half = L / 2
        for i in (0, 1):
            with k.at(i * half):
                n = 6 if i == 0 else 5
                ax = spread(1.0, half - 1.0, n)
                z = 0.3
                door = 2 if i == 0 else 3
                g = [arched(x, z, 2.0, 3.9, fill="door", n=8) if j == door else rect(x, z + 1.7, 1.5, 2.5) for j, x in enumerate(ax)]
                blind = [rect(x, z + 5.0, 1.1, 1.5, fill="blind") for j, x in enumerate(ax)]
                with k.use("ashlarwhite"):
                    wall(k, half, string - foot, g + blind, z=foot, depth=0.3, glass="shop")
                for j, o in enumerate(g):
                    frame(k, o, 0.4 if j == door else 0.18, 0.14, "stone", key=j == door)
                with k.use("stone"):
                    if k.lod < 2:
                        slab(k, half / 2, foot, half, 0.22, 0.7 + 1.5, bottom=False)
                storeys(half, ax, i == 1)
                for x in ax:
                    k.lamp(x, -0.5, string + 0.3, 1.6)
    ring = [(-100.2, 40.6), (-60.5, 20.1), (-56.0, 29.2), (-52.1, 27.2), (-50.9, 29.4), (-49.3, 28.6), (-44.4, 37.8), (-50.3, 40.7), (-44.3, 52.8), (-67.1, 62.4), (-86.9, 70.6)]
    for p, q in zip(ring[1:], ring[2:] + ring[:1]):
        with k.along(p, q) as L:
            with k.use("ashlarwhite"):
                k.wall(L, string - foot, z=foot)
            n = max(1, round(L / 3.9)) if L > 4 else 0
            storeys(L, spread(0.8, L - 0.8, n) if n else [], False)
    entablature(k, ring, string + 0.2, closed=True, red=False); entablature(k, ring, top, closed=True)
    d = np.array([-60.5, 20.1]) - np.array([-100.2, 40.6])
    d /= np.hypot(*d)
    m = (np.array(P[0]) + np.array(P[1])) / 2
    nrm = np.array([-d[1], d[0]])
    rail(k, [tuple(m + nrm * 0.2), tuple(np.array(P[1]) + nrm * 0.2 - d * 0.2), (-56.3, 28.9)], 1.5, top, post=4.4, w=0.42, mat="stone")
    poly = Polygon(ring).buffer(0.25, join_style="mitre")
    with k.use("roofgreen"):
        k.flat(poly, top - 0.02)
    with k.along(*P, top) as L, k.use("roofgreen"):
        k.hip_roof([(0.0, 0.0), (L * 0.5, 0.0), (L * 0.5, 30.5), (0.0, 30.5)], 2.0, 0.0)
        k.hip_roof([(L * 0.5 + 0.6, 1.2), (L - 1.0, 1.2), (L - 1.0, 8.0), (L * 0.5 + 0.6, 8.0)], 1.0, 0.0)
        k.hip_roof([(L * 0.5 + 0.6, 9.0), (L * 0.5 + 21.0, 9.0), (L * 0.5 + 21.0, 28.0), (L * 0.5 + 0.6, 28.0)], 1.6, 0.0)
        with k.use("darkbrick"):
            for x, y in ((3.5, 6.0), (12.0, 9.0), (19.5, 12.0), (7.0, 22.0), (17.0, 24.0)):
                if k.lod < 2:
                    k.box(1.8, 0.8, 2.6, x, y, 0.0)
    for x in (-92, -80, -68):
        y = float(np.interp(x, [-100.2, -60.5], [40.6, 20.1]))
        spot(k, x - 3, y - 7, 0.5, 60, (x, y, 9))


def kiosk(k):
    """Ybl kiosk: pump house of the palace as a small villa; arcade towards the north, chimney in the shape of a tower with a crown."""
    Z = -0.7                                                          # floor
    foot, belt, eave = -3.2, Z + 3.9, Z + 7.0
    CUTL = [(0, 0), (0.1, 0.05), (0.12, 0.25), (0.4, 0.42), (0.42, 0.6), (0, 0.66)]

    def block(poly, sides, gable=None, h=1.5):
        """Two storeys: axes per side; ground floor with arches, upper floor with straight windows."""
        for (p, q), n in zip(zip(poly, poly[1:] + poly[:1]), sides):
            if n is None:
                continue
            with k.along(p, q) as L:
                ax = spread(0.7, L - 0.7, n) if n else []
                g, u = [arched(x, Z + 0.5, 1.2, 2.7, n=7) for x in ax], [rect(x, belt + 0.75, 1.05, 1.55) for x in ax]
                with k.use("yellowbrick"):
                    wall(k, L, eave - foot, g + u, z=foot, depth=0.3)
                with k.use("stone"):
                    if k.lod < 2:
                        slab(k, L / 2, foot, L, 0.14, Z + 0.35 - foot, bottom=False)
                        for x in (0.42, L - 0.42):
                            slab(k, x, Z + 0.35, 0.84, 0.08, eave - Z - 0.35, top=False, bottom=False)
                for o in g:
                    frame(k, o, 0.3, 0.08, "stone", sill=0.14, key=True)
                for o in u:
                    frame(k, o, 0.22, 0.06, "stone", sill=0.12, edge=False)
        path = [tuple(p) for p in poly]
        with k.use("stone"):
            if k.lod < 2:
                k.sweep([(0, 0), (0.14, 0.05), (0.14, 0.24), (0, 0.3)], path, True, belt)
            k.sweep(CUTL if k.lod == 0 else [(0, 0.1), (0.42, 0.5), (0, 0.66)], path, True, eave - 0.05)

    ev = eave + 0.6
    A = [(-95.7, -16.8), (-82.9, -16.8), (-82.9, 1.9), (-95.7, 1.9)]
    block(A, (3, 1, 3, 1))
    with k.use("roofgreen"):
        k.hip_roof([(-96.1, -17.2), (-82.5, -17.2), (-82.5, 2.3), (-96.1, 2.3)], 1.9, ev)
        for q in ([(-96.1, -17.2), (-82.5, -17.2), (-82.5, 2.3), (-96.1, 2.3)], [(-83.4, -16.5), (-70.8, -16.5), (-70.8, 1.5), (-83.4, 1.5)]):
            k.face([[x, y, ev - 0.02] for x, y in q[::-1]])          # underside of the eaves
    S = [(-100.2, -12.6), (-95.6, -12.6), (-95.6, -2.1), (-100.2, -2.1)]
    block(S, (1, None, 1, 3))
    B = [(-83.0, -16.1), (-71.2, -16.1), (-71.2, 1.1), (-83.0, 1.1)]
    block(B, (4, 0, 4, None))

    def gable_end(x, y0, y1, d, rise=2.0, back=6.0):
        """Triangular gable on the end face x; d: direction in which it looks (-1 south, 1 north)."""
        with k.along(*(((x, y1), (x, y0)) if d < 0 else ((x, y0), (x, y1))), ev) as L:
            with k.use("stone"):
                k.face([[0, 0, 0], [L, 0, 0], [L / 2, 0, rise]])
                if k.lod < 2:
                    for s in (0, 1):
                        a, b = ((-0.45, -0.45, -0.05), (L / 2, -0.45, rise + 0.15)) if s == 0 else ((L / 2, -0.45, rise + 0.15), (L + 0.45, -0.45, -0.05))
                        k.beam(a, b, 0.5, 0.3)
            with k.use("roofgreen"):
                quad(k, [L + 0.5, -0.5, -0.1], [L + 0.5, back, -0.1], [L / 2, back, rise + 0.2], [L / 2, -0.5, rise + 0.2]); quad(k, [-0.5, back, -0.1], [-0.5, -0.5, -0.1], [L / 2, -0.5, rise + 0.2], [L / 2, back, rise + 0.2])
    gable_end(-100.2, -12.6, -2.1, -1)
    # cross roof over the two portals (street and river side) with gables
    with k.at(-76.0, 0):
        for y, yaw in ((1.1, 180), (-16.1, 0)):
            with k.at(0, y, 0, yaw):
                w = 6.6
                with k.use("stone"):
                    o = arched(0, Z + 0.4, 2.6, 4.2, fill="door", n=9)
                    with k.at(0, -0.9):
                        k.wall(w * 0.72, 5.6 + Z - foot, [arched(0, Z + 0.3, 2.9, 4.4, fill="open", n=9)], x=-w * 0.36, z=foot, depth=0.5) if k.lod < 2 else None
                        if k.lod == 0:
                            for s in (-1, 1):
                                column(k, 2.7, 0.2, s * 1.75, -0.2, Z + 0.35)
                                f = [[s * w * 0.36, 0, foot], [s * w * 0.36, 0.9, foot], [s * w * 0.36, 0.9, Z + 5.6], [s * w * 0.36, 0, Z + 5.6]]
                                k.face(f if s > 0 else f[::-1])
                            k.box(w * 0.78, 1.3, 0.45, 0, 0.3, Z + 5.6, bottom=True)
                    k.face([[-w / 2, -0.1, ev], [w / 2, -0.1, ev], [0, -0.1, ev + 1.7]])
                    if k.lod < 2:
                        k.beam((-w / 2 - 0.4, -0.35, ev - 0.05), (0, -0.35, ev + 1.85), 0.5, 0.28); k.beam((0, -0.35, ev + 1.85), (w / 2 + 0.4, -0.35, ev - 0.05), 0.5, 0.28)
                with k.use("dark"):
                    k.mesh([[-1.3, -0.04, Z + 0.4], [1.3, -0.04, Z + 0.4], [1.3, -0.04, Z + 3.4], [-1.3, -0.04, Z + 3.4]], [[0, 1, 2], [0, 2, 3]])
                with k.use("roofgreen"):
                    quad(k, [w / 2 + 0.45, -0.6, ev - 0.05], [w / 2 + 0.45, 8.6, ev - 0.05], [0, 8.6, ev + 1.9], [0, -0.6, ev + 1.9]); quad(k, [-w / 2 - 0.45, 8.6, ev - 0.05], [-w / 2 - 0.45, -0.6, ev - 0.05], [0, -0.6, ev + 1.9], [0, 8.6, ev + 1.9])
    with k.use("roofgreen"):
        k.hip_roof([(-83.4, -16.5), (-70.8, -16.5), (-70.8, 1.5), (-83.4, 1.5)], 1.2, ev)
    # arcade with columns: outline goes round the porch
    path = [(-71.2, -16.1), (-67.9, -16.1), (-67.9, -12.6), (-64.7, -12.6), (-64.7, -2.2), (-67.9, -2.2), (-67.9, 1.1), (-71.2, 1.1)]
    zt = Z + 5.4
    for p, q in zip(path[:-1], path[1:]):
        with k.along(p, q) as L:
            n = max(1, round(L / 3.4))
            op = [arched((i + 0.5) * L / n, Z + 0.9, L / n - 0.62, 3.7, fill="open", n=9) for i in range(n)]
            with k.use("stone"):
                k.wall(L, zt - Z - 0.9, [], z=Z + 0.9) if k.lod == 2 else None
                if k.lod < 2:
                    spring = Z + 4.6 - (L / n - 0.62) / 2
                    k.wall(L, zt - spring, [arched((i + 0.5) * L / n, spring - 1.0, L / n - 0.62, 1.0 + (L / n - 0.62) / 2, fill="open", n=10) for i in range(n)], z=spring, depth=0.42, back=0.0)
                    k.box(L, 0.42, 0.9 + Z - foot - 0.9, L / 2, 0.21, foot)
                    for i in range(n + 1):
                        x = i * L / n
                        column(k, spring - Z - 0.95, 0.19, x, 0.21, Z + 0.95)
                        k.box(0.55, 0.55, 0.95, x, 0.21, Z)
            if k.lod < 2:
                rail(k, [(0.3, 0.21), (L - 0.3, 0.21)], 0.9, Z, post=L / n, w=0.3, mat="stone", posts=False)
    with k.use("stone"):
        k.sweep(CUTL if k.lod == 0 else [(0, 0.1), (0.42, 0.5), (0, 0.66)], path, False, zt)
        k.flat([(-71.2, -16.1), (-67.9, -16.1), (-67.9, -12.6), (-64.7, -12.6), (-64.7, -2.2), (-67.9, -2.2), (-67.9, 1.1), (-71.2, 1.1)], Z)
        if k.lod < 2:                                                 # ceiling, and the inner side of the arches
            k.face([[x, y, zt - 0.02] for x, y in path[::-1]])
        if k.lod == 0:
            inner = [(-71.2, -15.68), (-68.32, -15.68), (-68.32, -12.18), (-65.12, -12.18), (-65.12, -2.62), (-68.32, -2.62), (-68.32, 0.68), (-71.2, 0.68)]
            for a, b, p, q in zip(path[:-1], path[1:], inner[:-1], inner[1:]):
                a, b, p, q = map(np.array, (a, b, p, q))
                L, l = np.linalg.norm(b - a), np.linalg.norm(q - p)
                n = max(1, round(L / 3.4))
                spring = Z + 4.6 - (L / n - 0.62) / 2
                with k.along(q, p):
                    k.wall(l, zt - spring, [arched(float((a + (b - a) * (i + 0.5) / n - q) @ (p - q)) / l, spring - 1.0, L / n - 0.62, 1.0 + (L / n - 0.62) / 2, fill="open", n=10) for i in range(n)], z=spring, depth=0.02, back=0.0)
    with k.use("roofgreen"):
        quad(k, [-64.3, -13.0, zt + 0.62], [-64.3, -1.8, zt + 0.62], [-71.2, -1.8, zt + 1.5], [-71.2, -13.0, zt + 1.5])
        k.face([[-71.2, -13.0, zt + 0.6], [-64.3, -13.0, zt + 0.6], [-71.2, -13.0, zt + 1.5]]); k.face([[-64.3, -1.8, zt + 0.6], [-71.2, -1.8, zt + 0.6], [-71.2, -1.8, zt + 1.5]])
        k.flat([(-71.2, -16.4), (-67.6, -16.4), (-67.6, 1.4), (-71.2, 1.4)], zt + 0.64)
    with k.along((-71.25, -12.6), (-71.25, -2.2)) as L:               # glazed doors behind the arcade
        with k.use("door"):
            for x in spread(0.2, L - 0.2, 3):
                k.mesh([[x - 1.0, -0.06, Z], [x + 1.0, -0.06, Z], [x + 1.0, -0.06, Z + 3.6], [x - 1.0, -0.06, Z + 3.6]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [2, 0], [2, 3.6], [0, 3.6]])
    k.lamp(-67.5, -7.4, Z + 3.8, 10)
    # chimney
    cx, cy = -81.5, -7.4
    with k.at(cx, cy, ev):
        with k.use("stone"):
            k.box(5.2, 5.2, 1.3)
            k.box(3.5, 3.5, 1.2, 0, 0, 2.0)
            for z, s in ((6.4, 3.05), (10.2, 2.75)):
                sq = [(-s / 2, -s / 2), (s / 2, -s / 2), (s / 2, s / 2), (-s / 2, s / 2)]
                k.sweep([(0, 0), (0.12, 0.05), (0.15, 0.3), (0.5, 0.45), (0.5, 0.6), (0, 0.7)] if k.lod == 0 else [(0, 0), (0.5, 0.45), (0, 0.7)], sq, True, z)
            k.box(2.85, 2.85, 0.5, 0, 0, 7.0); k.box(2.5, 2.5, 0.45, 0, 0, 10.8)
            if k.lod == 0:
                for a in (-1, 1):
                    for b in (-1, 1):
                        k.lathe([(0.24, 0), (0.24, 0.3), (0.16, 0.35), (0.05, 1.5), (0, 1.55)], 4, a * 2.35, b * 2.35, 2.3)
                        k.lathe([(0.09, 0), (0.15, 0.2), (0.06, 0.4), (0.12, 0.6), (0, 0.85)], 7, a * 1.15, b * 1.15, 11.2)
        rail(k, [(-2.35, -2.35), (2.35, -2.35), (2.35, 2.35), (-2.35, 2.35)], 1.0, 1.3, post=2.35, closed=True, mat="stone", w=0.3)
        for a in range(4):
            with k.at(0, 0, 0, a * 90):
                for w, z0, z1 in ((3.0, 3.2, 6.4), (2.5, 7.5, 10.2)):
                    with k.at(0, -w / 2):
                        with k.use("yellowbrick"):
                            k.wall(w, z1 - z0, x=-w / 2, z=z0)
                        if k.lod < 2:
                            with k.use("stone"):
                                for s in (-1, 1):
                                    slab(k, s * (w / 2 - 0.22), z0, 0.44, 0.06, z1 - z0, top=False, bottom=False)
                                if z0 < 5:
                                    frame(k, rect(0, z0 + 0.4, 0.8, 1.7), 0.18, 0.12, "stone", sill=0.12); hood(k, 0, z0 + 2.3, 1.4, 0.25, 0.14, "gable", "stone")
                                else:
                                    slab(k, 0, z0, 0.2, 0.06, 1.6, bottom=False)
                                    for s in (-1, 1):
                                        frame(k, arched(s * 0.45, z0 + 0.3, 0.66, 1.75, n=6), 0.1, 0.06, "stone", edge=False)
                    if k.lod == 0 and z0 < 5:
                        with k.use("dark"):
                            k.mesh([[-0.4, -w / 2 - 0.03, z0 + 0.4], [0.4, -w / 2 - 0.03, z0 + 0.4], [0.4, -w / 2 - 0.03, z0 + 2.1], [-0.4, -w / 2 - 0.03, z0 + 2.1]], [[0, 1, 2], [0, 2, 3]])
        with k.use("slate"):
            k.lathe([(1.02, 11.2), (1.06, 11.6), (0.95, 12.2), (0.72, 12.7), (0.62, 12.95)], (16, 12, 6)[k.lod], crease=70)
        with k.use("iron"):
            k.lathe([(0.78, 12.9), (0.62, 13.05), (0.62, 13.3), (0.7, 13.4)], 14)
            if k.lod == 0:
                for a in k.ring(10, 0.7):
                    k.box(0.16, 0.04, 0.35, 0, 0, 13.35)
    spot(k, -92, 8, 0.0, 45, (-88, 2, 5)); spot(k, -74, 8, 0.0, 45, (-76, 1, 6)); spot(k, cx, cy + 5, ev + 0.5, 35, (cx, cy, ev + 9)); spot(k, cx, cy - 5, ev + 0.5, 35, (cx, cy, ev + 9))


def garden_things(k):
    """Glass lift in the middle of the oval lawn, vases, benches, cone trees along the pergola."""
    if k.lod == 2:
        return
    G = garden(2.3)
    with k.at(2.3, 33.2, G):
        with k.use("liftglass"):
            k.lathe([(1.6, 0), (1.6, 4.4)], 20)
        with k.use("stone"):
            k.lathe([(1.66, 4.3), (1.66, 4.6), (0, 4.75)], 20)
    if k.lod == 0:
        with k.use("hedge"):
            for x in (-34, -26, -18, 20, 30, 88, 96, 104):
                y = 26.5 if x < 14 else 24.0 - x * 0.06
                k.lathe([(0.55, 0), (0.5, 0.35), (0, 1.7)], 7, x, y, garden(x))


def materials(k):
    common_materials(k)
    k.material("stone", "#d5cdb9", rough=0.82, pattern="ashlar", size=(1.2, 0.5), line=0.006, vary=0.12)
    k.material("rusticwhite", "#d9d2c0", rough=0.85, pattern="rustic", size=(1.1, 0.42), line=0.03, color2="#a39a86", vary=0.1)
    k.material("ashlarwhite", "#cfc6b1", rough=0.85, pattern="ashlar", size=(1.5, 0.55), line=0.02, color2="#9d947f", vary=0.14)
    k.material("yellowbrick", "#ad9b7b", rough=0.9, pattern="brick", size=(0.28, 0.085), line=0.014, color2="#cfc7b3", vary=0.22)
    k.material("darkbrick", "#8d7a5c", rough=0.9, pattern="brick", size=(0.28, 0.085), line=0.012, color2="#b5a88b", vary=0.18)
    k.material("clay", "#a2603f", rough=0.8, pattern="rustic", size=(0.42, 0.6), line=0.12, color2="#d5cdb9", vary=0.12)
    k.material("redtile", "#8f4a35", rough=0.85, pattern="tiles", size=(0.24, 0.34), color2="#5c2f22", vary=0.22)
    k.material("scales", "#749a8c", rough=0.65, metal=0.1, pattern="tiles", size=(0.3, 0.26), color2="#46695e", vary=0.12)
    k.material("copper", "#749a8c", rough=0.6, metal=0.15, vary=0.1)
    k.material("roofgreen", "#6d7a6c", rough=0.65, metal=0.15, pattern="seams", size=(0.6, 2.4), vary=0.1)
    k.material("slate", "#4a4e52", rough=0.7, pattern="tiles", size=(0.22, 0.24), vary=0.12)
    k.material("shop", "#1f2626", rough=0.08, kind="window", pattern="panes", size=(1.0, 1.6), color2="#4f4334", line=0.07, lit=0.8)
    k.material("fresco", "#b79f58", rough=0.8, vary=0.3)
    k.material("mural", "#4c3f33", rough=0.8, vary=0.3)
    k.material("coffer", "#c3b78f", rough=0.75, pattern="rustic", size=(0.6, 0.6), line=0.16, color2="#3b5566", vary=0.2)
    k.material("gravel", "#b9ad97", rough=0.95, vary=0.14)
    k.material("rock", "#b7a98c", rough=0.95, vary=0.25)
    k.material("grey", "#8f9390", rough=0.8, vary=0.15)
    k.material("dark", "#2a241e", rough=0.9)
    k.material("fence", "#1b1e1f", rough=0.5, metal=0.5, pattern="lattice", size=(0.15, 1.4), line=0.028)
    k.material("hedge", "#33502a", rough=1.0, vary=0.25)
    k.material("liftglass", "#9fc4c4", rough=0.08, kind="glass")


def south_arcade(k):
    arcade(k, *SOUTH, 11, SOUTH_TOP - 0.1)


def north_arcade(k):
    arcade(k, *NORTH, 11, TOP, depth=21.2, back=11.8)
    with k.use("gravel"):                                             # the terrace goes on behind the stairs pavilion
        k.flat([(111.3, 3.0), (135.4, 2.0), (135.4, 14.0), (111.3, 14.0)], TOP - 0.01)
    stone_wall(k, [(111.3, 13.6), (184.8, 13.6)], YARD + 0.75, TOP - 1.0, 0.6, mat="yellowbrick", cope="stone", step=8.0)


def build(k):
    materials(k)
    with k.at(0, 0, PALACES):
        palaces(k)
    south_arcade(k); niche(k); gloriette(k); stairs_pavilion(k); north_arcade(k); garden_things(k)
    with k.at(0, 0, 1.4):                                              # its floor lies half a metre above the road
        kiosk(k)


def slope(x, y):
    """The back part of the garden climbs from the terrace to the path above it."""
    t = float(np.clip((y - 35.0) / 15.0, 0, 1))
    return garden(x) + (float(site.ground(x, 51.0)) + SHIFT - garden(x)) * t


# the garden terrace as strips of 6 m; every pad is laid over those before it
PADS = [([(-42.0, 34.5), (-41.0, 55.0), (-66.0, 65.5), (-88.0, 74.0), (-86.0, 69.5), (-46.0, 52.0)], 7.3 + PALACES)]              # behind the palaces: below their first windows
STRIPS = [float(x) for x in np.arange(-42.0, 108.0, 6.0)]
PADS += [([(x, front_y(x) + 5.5), (x + 6.0, front_y(x + 6) + 5.5), (x + 6.0, front_y(x + 6) + 14.0), (x, front_y(x) + 14.0)], 0.8) for x in STRIPS if x > 12]     # under the ramps
PADS += [([(x, front_y(x) + (8.0 if x < 12 else 17.5)), (x + 6.0, front_y(x + 6) + (8.0 if x < 12 else 17.5)), (x + 6.0, 36.0), (x, 36.0)], garden(x + 3) - (0.12 if x < 12 else 0.02)) for x in STRIPS]
PADS += [([(x, y), (x + 6.0, y), (x + 6.0, y + 4.0), (x, y + 4.0)], slope(x + 3, y + 2)) for y in (36.0, 40.0, 44.0) for x in STRIPS]
PADS += [([(114.0, 14.0), (184.5, 14.0), (184.5, 19.0), (114.0, 19.0)], YARD - 0.03)]                                            # yard behind the wall of the north terrace
PADS += graded(site, GROUND, [(-102.0, -19.0), (-62.0, -19.0), (-62.0, 4.0), (-102.0, 4.0)], lambda x, y: 0.2, 6.0)                # round the kiosk
PADS += graded(site, GROUND, [(-101.6, 37.9), (-61.9, 17.4), (-60.5, 20.1), (-100.2, 40.6)], lambda x, y: 0.2 + PALACES, 3.0)         # pavement before the palaces
PADS += [([(x, front_y(x) - 3.5), (x + 6.0, front_y(x + 6) - 3.5), (x + 6.0, front_y(x + 6) + 4.5), (x, front_y(x) + 4.5)], street(x + 3)) for x in np.arange(-60.0, 186.0, 6.0)]     # pavement
CUT = [[(112.0, -2.0), (184.5, -2.0), (184.5, 13.4), (112.0, 13.4)]]
BOX = (-125, -45, 205, 75)
REPLACES = ["w250256587", "w250256590", "w250256594", "w375466378", "w375466379", "w429676478", "w429676480", "w697520204"]

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], eval(sys.argv[3]), size=eval(sys.argv[4]) if len(sys.argv) > 4 else (480, 320), lod=int(sys.argv[5]) if len(sys.argv) > 5 else 0, night=len(sys.argv) > 6)
        raise SystemExit
    publish("castle_garden_bazaar", build, E, N, FRONT, ground=GROUND, replaces=REPLACES, cut=CUT, pads=PADS, solid_level=1,
           info={"name": "Castle Garden Bazaar", "hu": "Várkert Bazár", "year": "1883, rebuilt 2014", "architect": "Miklós Ybl", "text": "Arcades, pavilions and garden terrace at the foot of the royal palace."})
