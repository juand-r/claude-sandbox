"""Memorial of National Unity in Alkotmany utca, opposite the main door of Parliament (Tamas Wachsler, 2020).

    python landmarks/national_unity_memorial.py           writes web/data/landmarks/national_unity_memorial.bin and .json

A smooth ramp goes down between two dark granite walls with the names of 12,537 places. At its foot stands a block split in two; behind it, in a small open chamber, burns
a flame in a bowl of stones. From above, the chamber is a star shaped gap between large dark slabs.

Frame: -y = Kossuth ter (compass 260.9 degrees), +y = down the ramp, z = 0 is 106.0 m above the sea (the pavement at the start of the ramp). The street falls by 0.64 m
towards +y.

Sources. Ramp 4 m wide: Wikipedia. Outline 6.4 x 119 m: OpenStreetMap w844980636. Depth 4.7 m and block 4.5 m high: photographs 05 and 06, with the width of the ramp as scale.
Guessed: the length of the ramp (99 m) and of the chamber (10 m), the plan of the star.
"""
import math
import sys
from pathlib import Path

import shapely
from shapely.geometry import LineString, Polygon, box as B

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import rect  # noqa: E402
from shared_lipotvaros import poly_face, quads, stamp, write  # noqa: E402

E, N, FRONT, GROUND = 652.23, 1038.38, 260.9, 106.0

HALF, WALL = 2.0, 0.65                                               # half width of the ramp, thickness of its walls
START, LEVEL, FOOT, END = -55.0, -51.0, 44.0, 54.0                   # the walls begin; the ramp begins to fall; its foot; back wall of the chamber
DEPTH = 4.7                                                          # floor of the chamber below z = 0
STREET = ((-60.0, 0.0), (60.0, -0.64))                               # height of the pavement along y, from the terrain
STEP = 7.0                                                           # the tops of the walls follow the street in level lengths
STAR = [(0.15, 45.3), (0.75, 47.3), (2.05, 46.4), (1.35, 48.6), (2.3, 50.4), (0.8, 49.9), (0.1, 52.6), (-0.6, 50.1), (-2.2, 51.3), (-1.3, 48.9), (-2.1, 46.9), (-0.7, 47.5)]
SLABS = (4.1, 44.0, 55.4)                                            # half width, start and end of the field of dark slabs over the chamber
COBBLES = 63.5                                                       # the field of rough cobbles ends here


def street(y):
    (y0, z0), (y1, z1) = STREET
    return z0 + (z1 - z0) * (min(max(y, y0), y1) - y0) / (y1 - y0)


def floor(y):
    """Floor of the ramp."""
    return -DEPTH * min(max((y - LEVEL) / (FOOT - LEVEL), 0.0), 1.0)


def materials(k):
    m = k.material
    m("wall", "#3a3937", 0.55, pattern="brick", size=(0.62, 0.075), color2="#22211f", color3="#4a4845", vary=0.16, line=0.008)
    m("cap", "#454442", 0.45, pattern="ashlar", size=(1.5, 0.7), color2="#2b2a29", vary=0.08, line=0.008)
    m("name", "#54524e", 0.5, vary=0.2)
    m("floor", "#aaa294", 0.75, pattern="paving", size=(0.3, 0.15), color2="#878072", vary=0.12, line=0.008)
    m("slab", "#3f3f41", 0.35, vary=0.08)
    m("letters", "#b9b5ab", 0.6)
    m("block", "#8f8b84", 0.9, vary=0.14)
    m("crack", "#2c2a28", 0.95)
    m("cobble", "#4a4a4c", 0.85, pattern="paving", size=(0.2, 0.2), color2="#262628", vary=0.35, line=0.03)
    m("paving", "#b5aea1", 0.85, pattern="paving", size=(0.9, 0.6), color2="#8f897d", vary=0.1, line=0.01)
    m("hedge", "#46583a", 0.95, vary=0.3)
    m("stones", "#6b6a68", 0.95, vary=0.4)
    m("metal", "#a7a9aa", 0.4, 0.8)
    m("lamp", "#fff0d8", 0.4, kind="light", lit=0.8)
    m("fire", "#ff9a3c", 0.5, kind="light", lit=1.0)


# ---- parts -------------------------------------------------------------------------------------------------------------------------------

def tops():
    """Level lengths of a wall: (from y, to y, height of the top)."""
    n = round((FOOT + 1.2 - START) / STEP)
    ys = [START + (FOOT + 1.2 - START) * i / n for i in range(n + 1)]
    return [(a, b, street(a) + 0.58) for a, b in zip(ys[:-1], ys[1:])]


def ramp_wall(k):
    """The wall on the right side of somebody who goes down (x > 0): inner face, top, face to the hedge."""
    x0, x1 = HALF, HALF + WALL
    if k.lod == 2:
        with k.use("wall"):
            quads(k, [[(x0, FOOT, floor(FOOT)), (x0, START, 0), (x0, START, 0.58), (x0, FOOT, street(FOOT) + 0.58)], [(x1, START, -0.4), (x1, FOOT, -1), (x1, FOOT, street(FOOT) + 0.58), (x1, START, 0.58)],
                      [(x0, START, 0.58), (x1, START, 0.58), (x1, FOOT, street(FOOT) + 0.58), (x0, FOOT, street(FOOT) + 0.58)], [(x0, START, -0.4), (x1, START, -0.4), (x1, START, 0.58), (x0, START, 0.58)]])
        return
    last = None
    for a, b, z in tops():
        with k.use("wall"):
            # the inner face, seen from the ramp: a quadrilateral that grows with the depth
            with k.along((x0, b), (x0, a)) as L:
                poly_face(k, Polygon([(0, floor(b) - 0.05), (L, floor(a) - 0.05), (L, z), (0, z)]), 0, uv0=(b, 0))
            k.face([(x1, a, street(a) - 0.6), (x1, b, street(b) - 0.6), (x1, b, z), (x1, a, z)])
            if last is None:
                k.face([(x0, a, -0.5), (x1, a, -0.5), (x1, a, z), (x0, a, z)])
            elif last > z:                                            # small step where the next length lies lower
                k.face([(x1, a, z), (x0, a, z), (x0, a, last), (x1, a, last)])
        with k.use("cap"):
            k.face([(x0, a, z), (x1, a, z), (x1, b, z), (x0, b, z)])
        last = z
    with k.use("wall"):
        k.face([(x1, FOOT + 1.2, -0.7), (x0, FOOT + 1.2, -0.7), (x0, FOOT + 1.2, last), (x1, FOOT + 1.2, last)])


def names(k, seed):
    """Plates with names of places, a finger thick: a few large ones and many small ones."""
    rng = __import__("numpy").random.default_rng(seed)
    y = LEVEL + 14.0
    with k.use("name"), k.nocollide():
        while y < FOOT - 0.5:
            low, high = floor(y), street(y) + 0.45
            n = int((high - low) * 2.2)
            for i in range(n):
                big = rng.random() < 0.16
                w, h = (rng.uniform(0.8, 1.3), 0.15) if big else (rng.uniform(0.25, 0.6), 0.075)
                yy, z = y + rng.uniform(0, 1.2), low + 0.3 + (high - low - 0.6) * (i + rng.random()) / n
                z = round(z / 0.075) * 0.075
                with k.along((HALF, yy + w / 2), (HALF, yy - w / 2)) as L:
                    k.box(L, 0.05, h, L / 2, 0, z, bottom=True)
            y += 1.25


def star_block(k):
    """The split block at the foot: two slabs 4.5 m high with cracks and a gap of 15 cm; the passages beside it are open."""
    y0, y1, h = FOOT + 0.15, FOOT + 1.0, 4.5
    for s in (-1, 1):
        a, b = sorted((s * 0.075, s * 1.5))
        with k.use("block"):
            k.prism([(a, y0), (b, y0 + (0.05 if s > 0 else 0)), (b, y1), (a, y1 - 0.08)], -DEPTH, h)
    if k.lod == 0:
        with k.use("crack"), k.nocollide():
            for line in ([(-1.5, 1.25), (-0.5, 1.3), (-0.42, 2.0), (-0.075, 2.12)][::-1], [(-1.5, 3.95), (-0.85, 3.8), (-0.075, 4.15)], [(0.075, 3.35), (0.8, 3.7), (1.5, 3.95)], [(0.075, 2.7), (0.6, 2.62), (1.5, 2.58)], [(-0.6, 1.0), (-0.075, 0.8)]):
                poly_face(k, LineString(line).buffer(0.018, cap_style="flat"), y0 - 0.004 if line[0][0] < 0 else y0 - 0.004) if False else _crack(k, line, y0)


def _crack(k, line, y0):
    with k.at(y=y0 - 0.006, z=-DEPTH):
        poly_face(k, LineString(line).buffer(0.02, cap_style="flat"), 0.0)


def chamber(k):
    """Walls behind the block, bowl with the flame, the slabs of the street over it with the star shaped gap."""
    x, top = HALF, street(FOOT)
    back = [(x, FOOT - 0.1), (x, END), (-x, END), (-x, FOOT - 0.1)]
    with k.use("wall"):
        for a, b in zip(back[:-1], back[1:]):
            with k.along(b, a) as L:
                k.flat if False else k.wall(L, DEPTH + top, z=-DEPTH)
    star = Polygon(STAR)
    w, y0, y1 = SLABS
    cover = B(-w, y0 + 1.2, w, y1).difference(star)
    zt, t = top + 0.42, 0.3                                          # the slabs lie a step above the street
    cracks = [((0.75, 47.3), (4.2, 45.0)), ((2.3, 50.4), (4.2, 51.5)), ((0.1, 52.6), (0.5, 55.5)), ((-2.2, 51.3), (-4.2, 53.4)), ((-2.1, 46.9), (-4.2, 46.2))]
    joints = shapely.union_all([LineString(c).buffer(0.05 if k.lod == 0 else 0.0, cap_style="square") for c in cracks]) if k.lod == 0 else Polygon()
    for p in shapely.get_parts(cover.difference(joints)):
        p = shapely.geometry.polygon.orient(p)
        with k.use("slab"):
            k.flat(p, zt)
            k.flat(p, zt - t, up=False)
            ring = list(p.exterior.coords)
            quads(k, [[(*a, zt - t), (*b, zt - t), (*b, zt), (*a, zt)] for a, b in zip(ring[:-1], ring[1:])])
    if k.lod == 0:                                                    # the bed under the joints
        with k.use("crack"):
            for c in cracks:
                k.flat(LineString(c).buffer(0.09, cap_style="flat").difference(star), zt - 0.12)
    with k.use("slab"):                                               # kerb round the field: the outside of the raised slabs down to the street
        for a, b in (((-w, y1), (-w, y0 + 1.2)), ((w, y0 + 1.2), (w, y1)), ((w, y1), (-w, y1))):
            with k.along(b, a) as L:
                k.wall(L, 0.75, z=top - 0.6)
    if k.lod == 2:
        return
    with k.at(0, FOOT + 4.2, -DEPTH):
        with k.use("slab"):
            k.lathe([(0.42, 0), (0.42, 0.75), (0.62, 0.95), (0.62, 1.02), (0.5, 1.0)], 20 if k.lod == 0 else 8, crease=40)
        with k.use("stones"):
            k.disk(0.5, 1.0) if hasattr(k, "disk") else k.flat([(0.5 * math.cos(i * math.pi / 6), 0.5 * math.sin(i * math.pi / 6)) for i in range(12)], 1.0)
            if k.lod == 0:
                for i in range(22):
                    r, a = 0.44 * math.sqrt((i + 0.5) / 22), i * 2.4
                    if r > 0.13:
                        with k.at(r * math.cos(a), r * math.sin(a), 0.98, yaw=i * 47, roll=i * 31 % 40 - 20):
                            k.box(0.13, 0.1, 0.09)
        with k.use("fire"), k.nocollide():
            k.lathe([(0.03, 1.0), (0.1, 1.08), (0.08, 1.2), (0.0, 1.42)], 8, crease=60)
        k.lamp(0, 0, 1.5, 10)


def forecourt(k):
    """The engraved slab in the pavement in front of the ramp, and the floor between the walls."""
    ys = [START] + ([LEVEL, FOOT] if k.lod else [LEVEL] + [LEVEL + (FOOT - LEVEL) * i / 12 for i in range(1, 13)]) + [END]
    with k.use("floor"):
        for a, b in zip(ys[:-1], ys[1:]):
            k.face([(-HALF, a, floor(a)), (HALF, a, floor(a)), (HALF, b, floor(b)), (-HALF, b, floor(b))])
    with k.use("slab"):
        k.box(4.4, 2.5, 0.06, 0, START - 3.6, -0.05)
    if k.lod == 0:
        with k.use("letters"), k.nocollide():                          # the inscription: seven lines and the year, as rows of short strokes
            rng = __import__("numpy").random.default_rng(5)
            for i, (n, half) in enumerate(((26, 1.35), (22, 1.25), (32, 1.75), (34, 1.85), (33, 1.8), (22, 1.2), (24, 1.45), (5, 0.3))):
                y = START - 2.62 - i * 0.27
                for j in range(n):
                    x = -half + 2 * half * (j + 0.5) / n
                    if rng.random() < 0.86:
                        w = half / n * rng.uniform(0.9, 1.4)
                        k.flat(B(x - w / 2, y - 0.075, x + w / 2, y + 0.075).difference(B(x - w / 2 + 0.022, y - 0.05, x + w / 2 - (0.022 if j % 3 else -0.1), y + 0.05)), 0.014)


def beds(k):
    """Hedges in low granite frames beside the wall (x > 0)."""
    x0, x1 = HALF + WALL, HALF + WALL + 2.2
    for i in range(6):
        a, b = START + 1.0 + i * 16.3, START + 1.0 + (i + 1) * 16.3 - (0.0 if i < 5 else 0.6)
        z = street((a + b) / 2)
        with k.use("cap"):
            if k.lod < 2:
                k.box(0.16, b - a, 0.55, x1 - 0.08, (a + b) / 2, z - 0.4)
            if i == 0:
                k.box(x1 - x0, 0.16, 0.55, (x0 + x1) / 2, a + 0.08, z - 0.4)
        n = {0: 9, 1: 3, 2: 1}[k.lod]
        with k.use("hedge"):
            for j in range(n):
                ya, yb = a + 0.2 + (b - a - 0.3) * j / n, a + 0.2 + (b - a - 0.3) * (j + 1) / n
                h = 0.62 + 0.07 * math.sin(j * 2.3 + i)
                k.box(x1 - x0 - 0.3, yb - ya + 0.02, h, (x0 + x1) / 2 - 0.04 + 0.05 * math.sin(j * 5.1 + i), (ya + yb) / 2, z - 0.05)


def small_lights(k):
    """Lights low in the walls on alternate sides, and the spot lamps on the ends of the walls."""
    n = 14
    for i in range(n):
        y, s = LEVEL + 3 + (FOOT - LEVEL - 6) * i / (n - 1), 1 if i % 2 else -1
        z = floor(y) + 0.45
        if k.lod < 2:
            with k.at(s * HALF, y, z, yaw=90 if s > 0 else -90), k.use("lamp"), k.nocollide():
                k.box(0.3, 0.03, 0.07, 0, 0, 0, bottom=True)
        k.lamp(s * (HALF - 0.35), y, z + 0.05, 2.2)
    if k.lod < 2:
        for s in (-1, 1):
            for z in (-0.35, -0.95):
                with k.at(s * (HALF - 0.12), FOOT + 0.35, street(FOOT) + z, pitch=-90):
                    with k.use("metal"):
                        k.lathe([(0.05, -0.12), (0.12, -0.06), (0.13, 0.1), (0.0, 0.1)][::1], 10, crease=40)


def field(k):
    """Rough dark cobbles behind the slabs (photograph 10)."""
    w, _, y0 = SLABS
    z = street(60)
    with k.use("cobble"):
        k.box(2 * w, COBBLES - y0, 0.3, 0, (y0 + COBBLES) / 2, z - 0.22)
        if k.lod == 0:
            rng = __import__("numpy").random.default_rng(3)
            for i in range(13):
                for j in range(13):
                    if rng.random() < 0.75:
                        with k.at(-w + 2 * w * (i + 0.5) / 13, y0 + (COBBLES - y0) * (j + 0.5) / 13, z + 0.05, yaw=rng.uniform(-8, 8), pitch=rng.uniform(-7, 7), roll=rng.uniform(-7, 7)):
                            k.box(0.56, 0.54, 0.07)


def build(k):
    materials(k)
    k.mat = k.names["wall"]
    forecourt(k)
    for s in k.mirrored("x"):
        ramp_wall(k)
        beds(k)
        if k.lod == 0:
            names(k, 11)
    star_block(k)
    chamber(k)
    small_lights(k)
    field(k)


VIEWS = {"start": ((0.6, -66, 1.6), (0, -40, 0.0), 55), "foot": ((0.3, 33, -2.6), (0, 45, -2.4), 70), "up": ((0.4, 40, -3.0), (0, -20, 1.2), 60), "air": ((14, 66, 9), (0, 44, -1), 60), "all": ((26, -78, 26), (0, 0, -2), 60)}


def main(argv):
    hole = [(-HALF - 0.3, START + 0.2), (HALF + 0.3, START + 0.2), (HALF + 0.3, FOOT + 1.0), (SLABS[0] - 0.2, FOOT + 1.4), (SLABS[0] - 0.2, SLABS[2] - 0.2), (-SLABS[0] + 0.2, SLABS[2] - 0.2), (-SLABS[0] + 0.2, FOOT + 1.4), (-HALF - 0.3, FOOT + 1.0)]
    write("national_unity_memorial", build, e=E, n=N, front=FRONT, ground=GROUND, cut=[hole], solid_level=0,
          info={"name": "Memorial of National Unity", "local": "Összetartozás Emlékhelye", "year": 2020, "by": "Tamás Wachsler"})


if __name__ == "__main__":
    main(sys.argv[1:])
