"""Shoes on the Danube Bank (Can Togay and Gyula Pauer, 2005): sixty pairs of iron shoes on the edge of the quay, in memory of the people shot into the river here in the
winter of 1944-45.

    python landmarks/shoes_danube.py                      writes web/data/landmarks/shoes_danube.bin and .json

Frame: x along the quay, -y = the river (compass 262 degrees), z = 0 is the top of the edge stone, 102.0 m above the sea. The edge of the quay is at y = -5.1.

Sources. Sixty pairs and the stone bench 40 m long and 0.7 m high behind them: Wikipedia. Shapes of the shoes, edge stone of about 1.3 m, paving: photographs 01 to 07.
The height of the quay is that of the city's ground 3 m behind the edge.
Guessed: the exact place of every pair, the distance of the bench.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shared_lipotvaros import PAVEMENT, quads, stamp, write  # noqa: E402

E, N, FRONT, GROUND = 345.85, 675.04, 262.0, 102.0

EDGE, STONE, BACK = -5.1, 1.32, 2.5                                  # edge of the quay, depth of the edge stone, end of the floor that belongs to the model
HALF = 32.0                                                          # half length of the piece of quay
ROW = 20.5                                                           # half length of the row of shoes
WATER = -6.3                                                         # foot of the quay wall
PAIRS = 60

# Shoes. Each: length, width, height of the shaft at the heel and at the throat, height of the heel, share of the length that is open, sole that stands out.
SHOES = {
    "boot": (0.31, 0.112, 0.165, 0.150, 0.028, 0.36, True),
    "workboot": (0.32, 0.12, 0.135, 0.120, 0.030, 0.36, True),
    "low": (0.30, 0.105, 0.075, 0.078, 0.024, 0.50, True),
    "slipper": (0.29, 0.10, 0.062, 0.050, 0.018, 0.55, False),
    "pump": (0.25, 0.082, 0.062, 0.040, 0.058, 0.58, False),
    "laced": (0.255, 0.085, 0.074, 0.082, 0.050, 0.46, False),
    "anklet": (0.25, 0.086, 0.125, 0.112, 0.046, 0.38, False),
    "child": (0.185, 0.074, 0.085, 0.078, 0.016, 0.38, True),
}


def materials(k):
    m = k.material
    m("iron", "#3d332c", 0.62, 0.35, vary=0.35)
    m("rust", "#5c3a28", 0.75, 0.25, vary=0.35)
    m("black", "#33343a", 0.5, 0.45, vary=0.25)
    m("hollow", "#1a1715", 0.95)
    m("edge", "#cfc2ad", 0.92, vary=0.14)
    m("joint", "#8a8072", 0.95)
    m("quay", "#a39b8c", 0.93, pattern="ashlar", size=(1.4, 0.6), color2="#6f695e", vary=0.2, line=0.03)
    m("setts", "#8f877b", 0.92, pattern="ashlar", size=(0.42, 0.27), color2="#5a544c", vary=0.26, line=0.025)
    m("bench", "#b5ab9a", 0.9, pattern="ashlar", size=(2.0, 0.5), color2="#8b8374", vary=0.12, line=0.012)
    m("red", "#a8241f", 0.35)
    m("wax", "#e8dfc8", 0.6)
    m("flower", "#d8d2c4", 0.8, vary=0.5)
    m("leaf", "#4c5a34", 0.9, vary=0.3)
    m("flame", "#ffb050", 0.4, kind="light", lit=1.0)


# ---- shoes -------------------------------------------------------------------------------------------------------------------------------

def shoe(k, kind, mat, side):
    """One shoe on z = 0, heel at the origin, toe towards -y. side: 1 right, -1 left (the toe turns a little to the middle)."""
    length, width, back, throat, heel, opening, welt = SHOES[kind]
    if k.lod == 2:
        with k.use(mat):
            k.box(width * 0.85, length, 0.07, 0, -length / 2)
        return
    # stations from heel to toe: share of the length, half width, height of the sole, height of the top, half width of the top
    sole = [heel, heel, heel * 0.55, heel * 0.1 + 0.004, 0.004, 0.012]
    ts = [0.0, 0.09, opening * 0.55 + 0.05, opening + 0.08, 0.84, 1.0]
    half = [0.17, 0.36, 0.35, 0.44, 0.45, 0.16]
    top = [back, back, (back + throat) / 2 - 0.006, throat, 0.052, 0.030]
    lid = [0.13, 0.28, 0.27, 0.2, 0.2, 0.08]
    turn = [0.0, 0.0, 0.0, 0.0, -0.06, -0.13]                        # share of the width by which the toe turns
    rings = []
    for t, h, s, z, l, b in zip(ts, half, sole, top, lid, turn):
        y, c = -t * length, b * width * side
        w, u = h * width, l * width
        rings.append([(c - w, y, s), (c + w, y, s), (c + w * 1.04, y, s + z * 0.45), (c + u, y, s + z), (c - u, y, s + z), (c - w * 1.04, y, s + z * 0.45)])
    r = np.array(rings)
    if k.lod == 1:
        r = r[[0, 2, 3, 5]]
    n = len(r)
    skin, dark = [], []
    last = 2 if k.lod else 3                                          # stations before this one are open at the top
    for i in range(n - 1):
        a, b = r[i], r[i + 1]
        for j in range(6):
            if j == 3 and i < last - (1 if k.lod else 0):
                continue
            q = (j + 1) % 6
            skin.append([a[j], a[q], b[q], b[j]])
    if k.lod == 0:
        deep = 0.62                                                   # the inside: a floor below the edge and two sides
        for i in range(last):
            a, b = r[i], r[i + 1]
            low = lambda p: [p[0] * 0.9, p[1], p[2] - (p[2] - 0.004) * deep * 0.8]
            dark += [[low(a[4]), low(a[3]), low(b[3]), low(b[4])][::-1], [a[3], low(a[3]), low(b[3]), b[3]], [low(a[4]), a[4], b[4], low(b[4])]]
        a, b = r[0], r[last]
        in_ = lambda p: [p[0], p[1] - 0.012, p[2]]
        dark += [[in_(low(a[4])), in_(low(a[3])), a[3], a[4]], [low(b[3]), low(b[4]), b[4], b[3]]]
    else:
        dark += [[r[0][4], r[0][3], r[1][3], r[1][4]][::-1]]
    with k.use(mat):
        quads(k, skin)
        k.mesh(np.concatenate([r[0], r[-1]]), [(5, 1, 0), (5, 2, 1), (5, 3, 2), (5, 4, 3), (6, 7, 11), (11, 7, 8), (11, 8, 10), (10, 8, 9)])
        plan = [(-0.17, 0.0), (0.17, 0.0), (0.33, 0.08), (0.31, 0.25), (-0.31, 0.25), (-0.33, 0.08)]
        k.prism([(a * width, -t * length) for a, t in plan], 0, heel + 0.004, top=False)
        if k.lod == 0 and welt:                                       # thick sole that stands out
            pts = [(c * width, -t * length) for t, c in ((0.36, 0.34), (0.62, 0.53), (0.84, 0.53), (1.0, 0.24), (1.02, 0.0))]
            c = -0.05 * width * side
            k.prism([(x + c, y) for x, y in pts] + [(-x + c, y) for x, y in pts[-2::-1]], 0.001, 0.02)
        if k.lod == 0 and kind in ("boot", "low", "laced", "workboot"):   # tongue and laces
            z = r[last][3][2]
            y = r[last][3][1]
            quads(k, [[(-0.02, y - 0.01, z - 0.01), (0.02, y - 0.01, z - 0.01), (0.028, y + 0.05, z + 0.035), (-0.028, y + 0.05, z + 0.035)]])
            for d in (0.02, 0.045):
                k.box(0.055, 0.012, 0.012, 0.004 * side, y - d, z - 0.012 - d * 0.32)
    with k.use("hollow"), k.nocollide():
        quads(k, dark)


def pairs():
    """-> [(kind, material, [(x, y, yaw, roll, side), ...]), ...]: the pairs in irregular distances; most look to the river."""
    rng = np.random.default_rng(1944)
    kinds = ["boot", "low", "pump", "laced", "low", "workboot", "anklet", "child", "slipper", "boot", "laced", "low"]
    out = []
    for i in range(PAIRS):
        kind = kinds[int(rng.integers(len(kinds)))]
        mat = ["iron", "rust", "black"][int(rng.choice(3, p=[0.45, 0.25, 0.3]))]
        length, width = SHOES[kind][:2]
        x = -ROW + 2 * ROW * (i + 0.5) / PAIRS + rng.uniform(-0.13, 0.13)
        y = EDGE + length + rng.choice([rng.uniform(0.06, 0.2), rng.uniform(0.2, 0.5), rng.uniform(0.5, 0.8)], p=[0.45, 0.4, 0.15])
        yaw = rng.normal(0, 14) if rng.random() < 0.8 else rng.uniform(-80, 80)
        gap = width * rng.uniform(1.05, 1.6)
        feet = []
        for side in (-1, 1):
            dx, dy = side * gap / 2 + rng.uniform(-0.015, 0.015), rng.uniform(-0.05, 0.06)
            a = math.radians(yaw)
            tipped = 78.0 * side if kind != "child" and rng.random() < 0.05 else 0.0
            feet.append((x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a), yaw + rng.normal(0, 9), tipped, side))
        out.append((kind, mat, feet))
    return out


# ---- quay --------------------------------------------------------------------------------------------------------------------------------

def quay(k):
    """Edge stone in blocks with a worn front, the wall down to the river, a strip of paving."""
    rng = np.random.default_rng(7)
    x, blocks = -HALF, []
    while x < HALF - 0.8:
        w = min(rng.uniform(1.5, 2.6), HALF - x)
        blocks.append((x, HALF if HALF - x - w < 0.8 else x + w))
        x = blocks[-1][1]
    with k.use("setts"):
        k.box(2 * HALF, BACK - EDGE - STONE, 0.5, 0, (EDGE + STONE + BACK) / 2, -0.51)
    with k.use("quay"), k.at(-HALF, EDGE + 0.06, WATER):
        k.wall(2 * HALF, -WATER - 0.3)
    if k.lod == 2:
        with k.use("edge"):
            k.box(2 * HALF, STONE, 0.45, 0, EDGE + STONE / 2, -0.45)
        return
    with k.use("joint"):
        k.box(2 * HALF, STONE, 0.4, 0, EDGE + STONE / 2 + 0.02, -0.42)
    with k.use("edge"):
        for a, b in blocks:
            n = 5 if k.lod == 0 else 1
            xs = np.linspace(a + 0.008, b - 0.008, n + 1)
            front = EDGE + rng.uniform(-0.012, 0.012) + np.where(rng.random(n + 1) < 0.2, rng.uniform(0.03, 0.09, n + 1), rng.uniform(0, 0.02, n + 1))
            z = rng.uniform(-0.008, 0.008) + 0.01
            slope, rows = [], []
            for i in range(n):                                        # front, worn edge, top
                p, q = (xs[i], front[i]), (xs[i + 1], front[i + 1])
                rows += [[(p[0], p[1], -0.42), (q[0], q[1], -0.42), (q[0], q[1], z - 0.05), (p[0], p[1], z - 0.05)], [(p[0], p[1], z - 0.05), (q[0], q[1], z - 0.05), (q[0], q[1] + 0.045, z), (p[0], p[1] + 0.045, z)],
                         [(p[0], p[1] + 0.045, z), (q[0], q[1] + 0.045, z), (q[0], EDGE + STONE, z), (p[0], EDGE + STONE, z)]]
            quads(k, rows)


def bench(k):
    """Low stone bench along the whole row."""
    with k.use("bench"):
        y = BACK - 0.9
        k.box(40.0, 0.5, 0.58, 0, y)
        k.box(40.1, 0.62, 0.12, 0, y, 0.58, bottom=True)


def tokens(k):
    """What visitors leave between the shoes: candles in red glasses, a few flowers, pebbles. The lights at night are small."""
    rng = np.random.default_rng(12)
    for i in range(22):
        x, y = rng.uniform(-ROW, ROW), EDGE + rng.uniform(0.45, 1.05)
        lit = i % 2 == 0
        if k.lod < 2:
            with k.nocollide():
                with k.use("red" if i % 3 else "wax"):
                    k.lathe([(0.03, 0), (0.038, 0.09), (0.034, 0.09), (0.03, 0.03)] if k.lod == 0 else [(0.03, 0), (0.036, 0.09)], 8 if k.lod == 0 else 5, x, y, 0.005, crease=50)
                with k.use("flame"):
                    k.lathe([(0.022, 0.05), (0.0, 0.085)], 5, x, y, 0.005, crease=60)
        if lit:
            k.lamp(x, y, 0.16, 0.35)
    if k.lod:
        return
    for i in range(9):                                                # roses laid on the stone: stalk, blossom, two leaves
        with k.at(rng.uniform(-ROW, ROW), EDGE + rng.uniform(0.4, 1.0), 0.02, yaw=rng.uniform(0, 360)), k.nocollide():
            with k.use("leaf"):
                k.box(0.34, 0.008, 0.008)
                for s in (-1, 1):
                    quads(k, [[(0.02, 0, 0.01), (0.07, 0.035 * s, 0.014), (0.13, 0, 0.012), (0.07, 0, 0.01)][::-s]])
            with k.use("red" if i % 2 else "flower"):
                k.sphere(0.03, 0.19, 0, 0.012, n=6, squash=0.8)


def build(k):
    materials(k)
    k.mat = k.names["edge"]
    quay(k)
    bench(k)
    for kind, mat, feet in pairs():
        for x, y, yaw, roll, side in feet:
            with k.at(x, y, 0.012 + (0.04 if roll else 0), yaw=yaw, roll=roll):
                stamp(k, shoe, kind, mat, side)
    tokens(k)


VIEWS = {"row": ((-8.6, -3.3, 1.5), (-4.5, -4.6, 0.05), 60), "near": ((-1.6, -3.2, 0.75), (-0.6, -4.8, 0.05), 60), "close": ((-1.55, -3.75, 0.62), (-1.05, -4.72, 0.05), 62), "river": ((-6, -14, 1.0), (-1, -5, -0.6), 60)}


def main(argv):
    write("shoes_danube", build, e=E, n=N, front=FRONT, ground=GROUND, pads=[([(-HALF, EDGE - 0.5), (HALF, EDGE - 0.5), (HALF, BACK), (-HALF, BACK)], -0.03 - PAVEMENT)],               # up to the water: the terrain rises above the edge stone in places
          info={"name": "Shoes on the Danube Bank", "local": "Cipők a Duna-parton", "year": 2005, "by": "Can Togay, Gyula Pauer"})


if __name__ == "__main__":
    main(sys.argv[1:])
