"""Budapest Zoo: main gate and elephant house (Kornel Neuschloss-Knusli, 1912), Great Rock (1912), palm house with the aquarium (1912).

Run from pipeline/: python landmarks/zoo.py [preview]

Plan: OpenStreetMap outlines. Origin at the gate, which looks towards -y; z = 0 is 106.2 m above the sea.
Heights (metres), from photographs 01, 07, 09 and 10 with the plan and people (1.7 m) as the scale, compared with docs/landmarks.md: gate arch 11.0, foot of its roof 13.0, tip 21;
walls beside it 5.8 with the open parapet; minaret 31 (docs 31); large dome of the elephant house 17.5; Great Rock 34 above the ground (docs), modelled to 33; palm house 15, chimney 20.
Guessed: back sides of the elephant house, exact places of its three smaller domes, shape of the rock behind (photographs show the front and one side), glass roofs of the palm house.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from shared_g10 import *                                            # noqa: E402,F401,F403
import shared_5 as g5                                               # noqa: E402
import shared_g9 as S                                               # noqa: E402
import shared_hidden                                                # noqa: E402
from shared_lights import lit_windows  # noqa: E402
from kit.kit import preview                                         # noqa: E402

LOW = -1.5
ROCK = [(166.1, 25.8), (164.4, 23.6), (169.4, 14.5), (167.0, 11.8), (160.5, 10.7), (156.9, 6.9), (154.8, 2.7), (154.9, -3.1), (155.8, -7.1), (162.5, -13.2), (163.7, -20.8), (169.3, -20.8), (186.7, -14.0),
        (195.6, -13.1), (198.7, -13.8), (200.7, -19.1), (200.8, -23.6), (197.5, -30.4), (196.6, -34.6), (199.4, -40.7), (198.2, -42.7), (207.1, -47.6), (206.7, -53.0), (212.9, -54.0), (218.9, -53.3),
        (224.7, -50.9), (228.3, -46.5), (230.6, -38.0), (233.2, -31.3), (237.7, -26.4), (242.9, -23.1), (246.3, -19.0), (247.2, -13.0), (243.1, -6.6), (244.4, -4.8), (219.7, 11.8), (213.1, 15.2),
        (201.6, 17.7), (190.6, 17.4), (180.5, 16.1), (170.7, 23.4)]


def materials(k):
    m = k.material
    m("stone", "#c4beb0", rough=0.92, pattern="ashlar", size=(1.1, 0.55), color2="#a09a8c", vary=0.09, line=0.012)
    m("smooth", "#cbc5b8", rough=0.9, vary=0.1)
    m("plaster", "#c9bfbd", rough=0.93, vary=0.07)                                                                       # pale pink-grey walls beside the gate
    m("white", "#dad6cb", rough=0.92, vary=0.07)
    m("foot", "#a5917a", rough=0.95, pattern="rustic", size=(0.8, 0.5), color2="#766654", vary=0.2, line=0.03)
    m("brown", "#a37a4f", rough=0.92, pattern="ashlar", size=(1.0, 0.6), color2="#7a5834", vary=0.18, line=0.02)
    m("mosaic", "#4d7770", rough=0.45, pattern="scales", size=(0.4, 0.4), color2="#5f7f9c", color3="#7f8a55", vary=0.3)
    m("mosaicblue", "#6f8dae", rough=0.45, pattern="tiles", size=(0.12, 0.12), color2="#557396", vary=0.25, line=0.008)
    m("mosaicgreen", "#47714f", rough=0.45, pattern="scales", size=(0.34, 0.34), color2="#7d9468", color3="#33553f", vary=0.3)
    m("leaves", "#4f7a58", rough=0.45, vary=0.3)
    m("crest", "#8fb0c4", rough=0.5, vary=0.06)
    m("red", "#a33a2c", rough=0.5, vary=0.06)
    m("orange", "#c07038", rough=0.45, vary=0.15)
    m("tileblue", "#4c93a0", rough=0.35, pattern="scales", size=(0.42, 0.42), color2="#2f6672", vary=0.16)
    m("tilegreen", "#3f8274", rough=0.35, pattern="scales", size=(0.36, 0.36), color2="#28594f", vary=0.15)
    m("tilewhite", "#d3d3c8", rough=0.4, pattern="tiles", size=(0.45, 0.5), color2="#9fa8a4", vary=0.08)
    m("blueband", "#33508a", rough=0.4, vary=0.12)
    m("ochre", "#c79a4c", rough=0.6, vary=0.12)
    m("gold", "#c9a045", rough=0.35, metal=0.7)
    m("green", "#2f6a55", rough=0.45, metal=0.1, vary=0.18)                                                              # glazed heads
    m("iron", "#2f4a3c", rough=0.5, metal=0.4)
    m("grille", "#2f4a3c", rough=0.5, metal=0.4, pattern="lattice", size=(0.28, 0.28), line=0.045)
    m("wood", "#4b3526", rough=0.8, pattern="planks", size=(0.18, 3.0), color2="#33241a", vary=0.15)
    m("dark", "#26231f", rough=1.0)
    m("window", "#33414a", rough=0.1, kind="window", pattern="panes", size=(0.4, 0.5), color2="#6b6455", line=0.05, lit=0.35)
    m("rock", "#8e8a7e", rough=1.0, vary=0.22)
    m("rock2", "#77746a", rough=1.0, vary=0.22)
    m("brick", "#98533d", rough=0.92, pattern="brick", size=(0.26, 0.078), color2="#b7a592", vary=0.14, line=0.012)
    m("houseglass", "#8fa6a4", rough=0.15, kind="window", pattern="panes", size=(0.62, 1.1), color2="#d5d8d0", line=0.06, lit=0.3)
    m("frame", "#cfd2c9", rough=0.6, metal=0.2, vary=0.08)
    m("lantern", "#ffe0a4", kind="light", strength=2.2)
    m("letters", "#e9e6da", rough=0.6)


# ---- gate -----------------------------------------------------------------------------------------------------------------------------------
def elephant(k):
    """Carved elephant that looks towards +x, on its rounded block, measured on photograph 06 with a length of 4.6 m: body between the legs closed by a wall, trunk rolled up; 3.5 m high with the block."""
    with k.use("smooth"), k.at(scale=1.15):
        k.prism([(-2.0, -0.55), (-1.6, -0.95), (1.6, -0.95), (2.0, -0.55), (2.0, 0.55), (1.6, 0.95), (-1.6, 0.95), (-2.0, 0.55)], -0.6, 0.42)
        if k.lod == 2:
            k.box(3.0, 1.3, 2.2, -0.4, 0, 0.42); k.box(1.0, 1.0, 1.9, 1.4, 0, 0.9)
            return
        with k.at(0, 0, 0.42):
            f = S.Fig(0.16)
            f.ell((-1.32, 0, 1.80), (0.66, 0.66, 0.80)); f.ell((-0.50, 0, 1.86), (1.20, 0.68, 0.70)); f.ell((0.55, 0, 1.95), (0.55, 0.62, 0.68)); f.ell((1.40, 0, 2.05), (0.52, 0.50, 0.60)); f.ell((1.30, 0, 2.38), (0.36, 0.38, 0.28))
            for y in (-0.36, 0.36):
                f.cap((-1.36, y, 1.45), (-1.28, y, 0.16), 0.42, 0.28); f.cap((0.66, y, 1.45), (0.83, y, 0.16), 0.38, 0.27)
            f.chain([(1.62, 0, 1.95, 0.40), (1.80, 0, 1.62, 0.27), (1.86, 0, 1.25, 0.21), (1.76, 0, 0.92, 0.20), (1.48, 0, 0.74, 0.18), (1.20, 0, 0.84, 0.16), (1.10, 0, 1.08, 0.14), (1.26, 0, 1.24, 0.12), (1.44, 0, 1.12, 0.10), (1.36, 0, 0.98, 0.08)], k=0.05)
            f.group(0.05, crease=0.03); f.box((-0.25, 0, 0.60), (1.0, 0.36, 0.75)); f.box((1.28, 0, 0.30), (0.25, 0.22, 0.34))      # wall between the legs, support of the trunk
            f.group(0.05, crease=0.03)
            for y in (-1, 1):                                              # ears with the folded edge, short tusks, brows
                f.ell((0.72, y * 0.60, 2.12), (0.40, 0.10, 0.48), roll=-8); f.ell((1.02, y * 0.56, 2.02), (0.20, 0.12, 0.40), roll=14)
                f.cap((1.60, y * 0.32, 1.50), (1.80, y * 0.34, 1.12), 0.09, 0.06); f.ell((1.72, y * 0.36, 2.04), (0.12, 0.07, 0.07))
            f.solid(3.6, 1.3, 2.5, 0, 0, 0); f.draw(k, tris=2000, res=0.04, lod=(1, 0.2, 0.05))


def polar_bear(k):
    """Polar bear that sits upright on its block and stretches its head towards -y; 2.2 m with the block."""
    with k.use("smooth"):
        if k.lod == 2:
            k.box(0.8, 1.4, 1.1, 0, 0.2)
            return
        k.box(0.95, 1.5, 0.5, 0, 0.05, bottom=True)
        k.blobs([("cap", 0, 0.3, 0.95, 0, -0.05, 1.75, 0.42, 0.3), (0.27, 0.2, 0.8, 0.2, 0.42, 0.32), (-0.27, 0.2, 0.8, 0.2, 0.42, 0.32), ("cap", 0.2, -0.22, 1.5, 0.2, -0.5, 0.56, 0.17, 0.13), ("cap", -0.2, -0.22, 1.5, -0.2, -0.5, 0.56, 0.17, 0.13),
                 ("cap", 0, -0.1, 1.8, 0, -0.58, 1.98, 0.27, 0.21), ("cap", 0, -0.62, 1.98, 0, -1.02, 1.95, 0.17, 0.1), (0.15, -0.45, 2.17, 0.06, 0.05, 0.07), (-0.15, -0.45, 2.17, 0.06, 0.05, 0.07)], 0.08, tris=460 if k.lod == 0 else 90)


def gate_arch(x, z, w, h):
    """Outline of the horseshoe-like pointed arch of the gate, wide in the middle."""
    half = [(w / 2, z), (w / 2 * 1.02, z + h * 0.18), (w / 2 * 0.97, z + h * 0.37), (w / 2 * 0.84, z + h * 0.57), (w / 2 * 0.61, z + h * 0.76), (w / 2 * 0.32, z + h * 0.905)]
    return [(x + a, b) for a, b in half] + [(x, z + h)] + [(x - a, b) for a, b in half[::-1]]


def arch_rim(k, pts, y0, y1):
    """Inside faces of an arch given by gate_arch, without its open foot."""
    for a, b in zip(pts[:-1], pts[1:]):
        k.face([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])])


def mosaic(k, band):
    """Glazed picture round the arch: green plants below, blue sky above, orange fruit, a white stork at the top."""
    teeth = lambda z: [(-9 + 0.45 * i, z + (0.35 if i % 2 else -0.35)) for i in range(41)]
    low = teeth(5.4)
    for mat, zone in (("mosaicgreen", [(9, 0), *low[::-1], (-9, 0)]), ("mosaicblue", [*low, (9, 30), (-9, 30)])):
        with k.use(mat):
            g8.relief(k, band.intersection(Polygon(zone).buffer(0)), 0.06)
    if k.lod:
        return
    rng, inner = np.random.default_rng(3), band.buffer(-0.12)
    with k.use("leaves"):                                                  # bushes with leaves on the blue ground, two fans of palm on each side
        for x, z in [(x, z) for x, z in rng.uniform((-6, 5.0), (6, 9.6), (420, 2)) if inner.contains(shapely.Point(x, z))][:120]:
            a = rng.uniform(0, math.pi); u, w = np.array((math.cos(a), math.sin(a))) * 0.24, np.array((-math.sin(a), math.cos(a))) * 0.09
            c = np.array((x, z)); k.face([(q[0], -0.07, q[1]) for q in (c - u, c + w * -1, c + u, c + w)])
        for x, z in ((-2.55, 9.95), (2.55, 9.95), (-3.55, 8.9), (3.55, 8.9)):
            for a in np.linspace(-0.4, math.pi + 0.4, 9):
                u, w = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a))) * 0.05
                c = np.array((x, z)); k.face([(q[0], -0.072, q[1]) for q in (c, c + u * 0.34 - w, c + u * 0.62, c + u * 0.34 + w)])
    with k.use("orange"):
        spots = [(x, z) for x, z in rng.uniform((-6, 4.4), (6, 9.0), (260, 2)) if inner.contains(shapely.Point(x, z))]
        for x, z in spots[:60]:
            k.face([(x + 0.09 * math.cos(a), -0.075, z + 0.09 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 5, endpoint=False)])
    top = band.bounds[3]
    with k.use("white"):
        for wing in ([(-0.95, -0.35), (0.1, -0.95), (0.25, -0.75), (-0.2, -0.5)], [(0.1, -0.95), (0.95, -0.6), (0.6, -0.5), (0.2, -0.72)], [(-0.5, -1.0), (0.1, -0.95), (0.2, -0.75), (-0.1, -0.8)]):
            k.face([(x, -0.08, top + z) for x, z in wing])


def arms(k):
    """Arms of the city over the gates: stepped light blue field, red shield with the crown, two golden lions; below it the board with the name (photograph 01). Wall frame of the gate, 1.6 m wide."""
    with k.at(0, 2.95, 0):
        with k.use("crest"):
            g8.relief(k, shapely.union_all([shapely.box(-w / 2, z, w / 2, 6.6) for w, z in ((0.9, 4.75), (1.9, 4.75), (0.0, 0))][:2]).intersection(shapely.box(-0.95, 4.75, 0.95, 6.1)).union(shapely.box(-0.45, 6.0, 0.45, 6.55)), 0.12)
        with k.use("smooth"):
            g8.relief(k, shapely.box(-1.3, 4.5, 1.3, 4.75), 0.2)
        with k.at(0, -0.12, 0):
            with k.use("red"):
                g8.relief(k, Polygon([(-0.3, 5.85), (0.3, 5.85), (0.3, 5.35), (0.16, 5.1), (0, 5.0), (-0.16, 5.1), (-0.3, 5.35)]), 0.06)
            with k.use("ochre"):
                g8.relief(k, Polygon([(-0.24, 5.92), (0.24, 5.92), (0.3, 6.15), (0.15, 6.3), (0, 6.38), (-0.15, 6.3), (-0.3, 6.15)]), 0.06)
                g8.relief(k, shapely.box(-0.16, 5.32, 0.16, 5.62), 0.09)
                lion = [(0.84, 4.86), (0.74, 4.86), (0.70, 5.10), (0.60, 5.05), (0.55, 4.86), (0.45, 4.86), (0.50, 5.18), (0.46, 5.40), (0.33, 5.42), (0.33, 5.52), (0.47, 5.54), (0.34, 5.70), (0.40, 5.76), (0.52, 5.68), (0.50, 5.86), (0.60, 5.98), (0.72, 5.88), (0.74, 5.62), (0.72, 5.30), (0.82, 5.18), (0.90, 5.45), (0.93, 5.35)]
                for m in (-1, 1):
                    g8.relief(k, Polygon([(m * x, z) for x, z in lion]).buffer(0), 0.05)
        with k.use("letters"):
            k.box(2.3, 0.08, 0.48, 0, -0.35, 3.92, bottom=True)
        with k.use("dark"):
            for q in g8.letters("ÁLLATKERT", 0.22):
                g4.sheet(k, shapely.affinity.translate(q, 0, 4.03), -0.40)


def gate(k):
    x0, x1, y0, y1 = -5.6, 7.6, -0.6, 6.6                              # block of the gate; axis at x = 1.35
    c = 1.35
    W, H = 7.4, 8.4
    big = gate_arch(0, 2.9, W, H - 0.9)
    outer = gate_arch(0, 2.9, W + 5.2, H + 1.4)
    low = shapely.box(-2.3, LOW, 2.3, 3.2)
    with k.at(c, y0, 0):
        shape = Polygon(outer).union(shapely.box(-(W + 5.2) / 2, LOW, (W + 5.2) / 2, 3.0)).buffer(0)
        hole = Polygon(big).union(shapely.box(-W / 2, 2.0, W / 2, 3.0)).union(low).buffer(0)
        if k.lod == 2:
            with k.use("stone"):
                g4.slab(k, shape.simplify(0.4), 0, y1 - y0)
            with k.use("dark"):
                g4.sheet(k, hole.simplify(0.3), -0.05)
        else:
            with k.use("stone"):
                g4.slab(k, shape.difference(hole), 0, 1.2)
            with k.at(0, y1 - y0, 0, yaw=180), k.use("stone"):
                g4.slab(k, shape.difference(hole), 0, 1.2)
            for s in (-1, 1):                                          # sides
                with k.use("stone"):
                    k.box(3.0, y1 - y0 - 2.2, 7.6 - LOW, s * 4.75, (y1 - y0) / 2, LOW)
            # band of glazed pictures round the arch, stepped ribs below it
            band = Polygon(gate_arch(0, 3.6, W + 3.6, H + 0.1)).difference(Polygon(gate_arch(0, 3.0, W + 1.0, H - 0.55))).intersection(shapely.box(-9, 4.2, 9, 20)).buffer(0)
            mosaic(k, band)
            with k.use("smooth"):
                g8.relief(k, Polygon(gate_arch(0, 3.0, W + 1.0, H - 0.55)).difference(Polygon(big)).intersection(shapely.box(-9, 3.6, 9, 20)).buffer(0), 0.28)
                for i, d in enumerate((0.0, 1.0, 2.0, 3.0)):             # vault in four steps
                    f = 1 - 0.09 * (i + 1)
                    ring = Polygon(gate_arch(0, 2.95, W * (f + 0.09), (H - 0.9) * (f + 0.09))).difference(Polygon(gate_arch(0, 2.95, W * f, (H - 0.9) * f))).buffer(0)
                    g4.sheet(k, ring, 1.2 + d * 0.5)
                    arch_rim(k, gate_arch(0, 2.95, W * f, (H - 0.9) * f), 1.2 + d * 0.5, 1.7 + d * 0.5)
                f = 0.64
                inner = Polygon(gate_arch(0, 2.95, W * f, (H - 0.9) * f))
                pointed = Polygon(g4.lancet(0, 4.6, 3.6, 3.9, 0.85, 5))
                stairs_ = shapely.union_all([shapely.box(-2.3 + 0.36 * i, 2.9 + 0.42 * i, 2.3 - 0.36 * i, 3.4 + 0.42 * i) for i in range(4)])
                g4.sheet(k, inner.difference(pointed).difference(stairs_), 3.2)
            with k.use("dark"):
                g4.sheet(k, pointed.difference(stairs_).buffer(0), 3.6)
            with k.use("grille"):                                      # iron gates, open in the middle
                for s in (-1, 1):
                    k.face([(s * 2.3, 3.0, 0.1), (s * 1.0, 3.0, 0.1), (s * 1.0, 3.0, 2.9), (s * 2.3, 3.0, 2.9)][::-s])
            with k.use("smooth"):
                for s in (-1, 1):                                       # short pillars that carry the arch
                    for i in range(3):
                        k.box(0.42, 0.6, 0.55, s * (3.4 + 0.8 * i), -0.25, 3.0)
                    k.box(3.2, 1.0, 0.45, s * 4.4, -0.15, 3.55, bottom=True); k.box(3.0, 0.8, 0.35, s * 4.4, -0.1, 2.65, bottom=True)
            if k.lod == 0:
                arms(k)
                with k.use("smooth"):
                    b = gate_arch(0, 2.95, W + 0.6, H - 0.65)
                    for (ax, az), (bx, bz) in zip(b[:-1], b[1:]):         # small heads along the arch
                        if az > 4 and bz > 4:
                            k.sphere(0.2, (ax + bx) / 2, -0.4, (az + bz) / 2, 6)
        # stepped top that leads to the roof
        mid = (y1 - y0) / 2
        with k.at(0, mid, 0):
            with k.use("smooth"):
                k.box(9.6, 6.6, 1.5, z=9.3, bottom=True); k.box(8.2, 6.8, 1.0, z=10.8, bottom=True); k.lathe([(3.9, 11.8), (3.9, 12.3), (3.2, 12.3)], 16)
            with k.use("tileblue"):
                k.lathe([(2.95, 12.2), (2.85, 14.4)], 16)
            with k.use("smooth"):
                k.lathe([(2.85, 14.3), (3.05, 14.45), (3.0, 14.65)], 16)
            with k.use("tilewhite"):
                prof = [(2.95, 14.6), (2.35, 15.9), (1.6, 17.6), (0.95, 19.0)]
                k.lathe(prof if k.lod < 2 else [prof[0], prof[-1]], 12, crease=20)
            with k.use("tilegreen"):
                if k.lod < 2:
                    p = np.array(prof)
                    p = p * [math.cos(math.pi / 12), 1] + [0.02, 0]      # ribs in the middle of the twelve faces: on their edges they would hide the corners from the light and turn the faces black
                    for i in range(12):
                        a = 2 * math.pi * (i + 0.5) / 12
                        k._strip(np.column_stack([p[:, 0] * math.cos(a), p[:, 0] * math.sin(a), p[:, 1]]), (-math.sin(a), math.cos(a), 0), 0.22, 0.09, center=(0, 0, 12))
                k.lathe([(1.0, 18.9), (1.1, 19.05), (0.75, 19.3), (0.45, 19.8), (0.5, 20.0), (0.2, 20.4), (0.12, 21.2), (0, 21.5)], 10, crease=35)
            for a in k.ring(8, 3.5, 22.5):
                with k.at(0, 0, 12.2):
                    polar_bear(k)
    for x, m in ((c - 4.6, 1), (c + 4.6, -1)):
        with k.at(x, -2.3, 0.0):
            with k.at(yaw=0 if m > 0 else 180):
                elephant(k)
    k.lamp(c, 1.5, 6.5, 26)
    for x in (c - 6, c + 6):
        k.flood(x, -8, 0.4, 240, (c - x, 10))


def curved_wall(k, pts, mat, doors):
    """Wall with the open parapet; pts from left to right seen from the street, outside on the right of the path. doors: openings in every part."""
    top = 4.7
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        with k.along(a, b) as L:
            ops = [rect(L / 2, 0.0, min(2.2, L - 0.9), 2.9, "blind")] if doors and L > 2.0 else []
            with k.use(mat):
                g8.wall(k, L, top - LOW, ops if k.lod < 2 else [], 0.6, 0, LOW)
            if k.lod < 2:
                for o in ops:
                    with k.at(0, 0.3, 0), k.use("grille"):
                        g4.sheet(k, o[0])
                    with k.at(0, 0.58, 0), k.use("dark"):
                        g4.sheet(k, o[0])
                if doors and k.lod == 0:
                    with k.use("foot"):
                        w = (L - min(2.2, L - 0.9)) / 2
                        g8.block(k, 0, w, LOW, 1.0, 0.08); g8.block(k, L - w, L, LOW, 1.0, 0.08)
            with k.use("smooth"):
                k.box(L, 0.4, 0.14, L / 2, 0.1, top, bottom=True)
                k.box(L, 0.34, 0.2, L / 2, 0.1, top + 0.9, bottom=True)
                if k.lod < 2:
                    n = max(2, round(L / 0.85))
                    for j in range(n):
                        k.box(0.22, 0.28, 0.8, L * (j + 0.5) / n, 0.1, top + 0.12, top=False)
                else:
                    k.box(L, 0.1, 0.8, L / 2, 0.1, top + 0.1)
            if k.lod == 0 and i % 2 == 0:                                # dark beam ends on the parapet
                with k.use("iron"):
                    for d in (-0.18, 0.18):
                        k.box(0.12, 1.3, 0.14, L / 2 + d, 0.0, top + 1.2, bottom=True); k.box(0.12, 0.12, 0.8, L / 2 + d, -0.25, top + 0.45)


def side_house(k, x0, x1, y0, y1, turret=False):
    """Low white houses at the ends of the wall: rough stone foot, brick edge with little battlements, window group with brick arches."""
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    top = 5.6
    with k.use("foot"):
        k.prism(grown(ring, 0.12), LOW, 1.1)
    for i, L in enumerate(k.sides(ring)):
        group = [arched(L * 0.62 + d, 1.9, 0.62, 1.7, n=5) for d in (-1.35, -0.45, 0.45, 1.35)] if L > 8 else [arched(L / 2, 1.9, 0.8, 1.7, n=5)]
        with k.use("white"):
            g8.wall(k, L, top - 1.1, group if k.lod < 2 and i != 2 else [], 0.3, 0, 1.1, glass="window")
        if k.lod < 2:
            if k.lod == 0 and i != 2:
                with k.use("brick"):
                    for o in group:
                        g8.frame(k, o, 0.22, 0.08)
                if L > 8:
                    flat_windows(k, [round_(L * 0.2, 2.9, 0.55, n=14)], "dark"); g8.dressed(k, round_(L * 0.2, 2.9, 0.55, n=14), "smooth", 0.2, 0.1, sill_d=0)
        with k.use("brick"):
            k.box(L, 0.45, 0.7, L / 2, 0.15, top - 0.1, bottom=True)
            merlons(k, [(0, -0.05), (L, -0.05)], top + 0.6, 0.6, 0.5, 1.6, 0.4)
    with k.use("dark"):
        k.flat(ring, top + 0.2)


# ---- elephant house -------------------------------------------------------------------------------------------------------------------------
def tiled_dome(k, r, z, h, base, n=20, tip=0.0, square=False, mat="tileblue"):
    """Low dome on a ring with dark blue and ochre stripes and small windows."""
    with k.use("ochre"):
        k.lathe([(r * 0.97, z - base), (r * 0.97, z)], n if k.lod < 2 else 8)
    if k.lod < 2:
        with k.use("blueband"):
            for a, b in ((0.18, 0.36), (0.62, 0.8)):
                k.lathe([(r * 0.98, z - base + base * a), (r * 1.0, z - base + base * a), (r * 1.0, z - base + base * b), (r * 0.98, z - base + base * b)], n)
        if k.lod == 0:
            for a in k.ring(8, r * 0.985):
                flat_windows(k, [arched(0, z - base * 0.85, 0.5, base * 0.7, n=4)], "dark")
        with k.use("blueband"):
            k.lathe([(r * 1.0, z - 0.1), (r * 1.06, z), (r * 1.05, z + 0.18), (r, z + 0.2)], n)
    m = 6 if k.lod < 2 else 3
    pr = [(r * 1.02 * math.cos(t), z + 0.15 + h * math.sin(t)) for t in np.linspace(0, math.pi / 2, m + 1)]
    pr[-1] = (0.0, pr[-1][1])
    with k.use(mat):
        k.lathe(pr, n if k.lod < 2 else 8, crease=60)
    if tip:
        with k.use("blueband"):
            k.lathe([(r * 0.34, z + h * 0.93), (r * 0.16, z + h * 1.12), (0.05, z + h * 1.35)], 8)
        with k.use("gold"):
            k.lathe([(0.05, z + h * 1.3), (0.2, z + h * 1.42), (0.05, z + h * 1.55), (0, z + h * 1.35 + tip)], 6)


def elephant_house(k):
    ring = [(187.2, -105.6), (185.7, -118.5), (183.7, -120.4), (183.7, -123.5), (186.0, -126.0), (190.2, -124.4), (204.6, -125.6), (207.5, -128.6), (211.5, -129.3), (214.8, -126.8), (215.9, -121.9), (218.3, -121.1),
            (220.8, -117.5), (218.3, -113.7), (215.5, -112.2), (215.5, -110.4), (204.8, -109.5), (204.5, -107.3)]
    with k.use("foot"):
        k.prism(grown(ring, 0.15), LOW, 1.9)
    for i, L in enumerate(k.sides(ring)):
        ops = [rect(x, 3.1, 0.7, 1.5) for x in g4.spread(L, max(1, round(L / 1.9)), 0.6)] if L > 2.4 and i != 5 else []
        with k.use("white"):
            g8.wall(k, L, 7.2 - 1.9, ops if k.lod < 2 else [], 0.3, 0, 1.9, glass="window")
        with k.use("smooth"):
            k.box(L + 0.1, 0.5, 0.35, L / 2, 0.15, 7.1, bottom=True)
    with k.use("brown"):
        k.flat(ring, 7.3)
    with k.along((190.2, -124.4), (204.6, -125.6)) as L:                  # main door under the elephant head
        m = L / 2
        with k.at(m, -1.4, 0):
            gab = Polygon([(-5.6, LOW), (5.6, LOW), (5.6, 5.6), (1.0, 10.2), (-1.0, 10.2), (-5.6, 5.6)])
            door = arched(0, 0.2, 4.6, 5.0, n=9)[0]
            with k.use("white"):
                if k.lod < 2:
                    g4.slab(k, gab.difference(door.union(shapely.box(-2.3, LOW, 2.3, 0.3))), 0, 1.6)
                else:
                    g4.slab(k, gab, 0, 1.6)
            with k.use("dark"):
                g4.sheet(k, arched(0, LOW, 4.6, 5.0 + 0.2 - LOW, n=9)[0], 1.2 if k.lod < 2 else -0.05)
            if k.lod < 2:
                with k.use("brown"):
                    g8.relief(k, arched(0, 0.2, 7.0, 6.2, n=9)[0].difference(door).intersection(shapely.box(-9, 0.2, 9, 20)), 0.25)
                with k.use("mosaic"):
                    g8.relief(k, arched(0, 0.2, 5.4, 5.4, n=9)[0].difference(door).intersection(shapely.box(-9, 2.9, 9, 20)), 0.32)
                with k.use("wood"):
                    k.box(4.6, 0.2, 3.1, 0, 1.1, 0.0)
                with k.use("smooth"):
                    for s in k.mirrored("x"):
                        k.beam((5.7, -0.1, 5.7), (0.9, -0.1, 10.4), 1.0, 0.45)
                        k.box(1.1, 1.2, 1.7, 5.4, 0.1, 4.4, bottom=True)
                with k.use("green"), k.at(0, -0.45, 6.0):
                    k.blobs([(0, 0, 0.75, 0.55, 0.4, 0.62), ("cap", 0, -0.3, 0.5, 0, -0.45, -0.7, 0.24, 0.13), (-0.75, 0.12, 0.75, 0.36, 0.1, 0.55), (0.75, 0.12, 0.75, 0.36, 0.1, 0.55), ("cap", -0.28, -0.3, 0.35, -0.36, -0.55, -0.25, 0.08, 0.05), ("cap", 0.28, -0.3, 0.35, 0.36, -0.55, -0.25, 0.08, 0.05)], 0.07, tris=700 if k.lod == 0 else 120)
                flat_windows(k, [rect(-0.28, 8.3, 0.3, 1.0), rect(0.28, 8.3, 0.3, 1.0)], "dark")
            with k.use("brown"):
                k.face([(-5.6, 0, 5.6), (-1.0, 0, 10.2), (-1.0, 9.0, 10.2), (-5.6, 9.0, 5.6)]); k.face([(5.6, 0, 5.6), (5.6, 9.0, 5.6), (1.0, 9.0, 10.2), (1.0, 0, 10.2)]); k.face([(-1.0, 0, 10.2), (1.0, 0, 10.2), (1.0, 9, 10.2), (-1, 9, 10.2)])
    # stepped stone block under the large dome
    cx, cy = 197.6, -114.6
    with k.at(cx, cy, 0, yaw=-4):
        with k.use("brown"):
            k.box(14.5, 14.5, 1.9, z=7.0); g8.skirt(k, ngon(8, 8.0), 8.7, ngon(8, 6.7), 10.9); k.flat(ngon(8, 6.7), 10.9)
        tiled_dome(k, 6.1, 12.4, 4.2, 1.6, 24, tip=1.4)
    for x, y, r, z, h in ((187.6, -122.6, 2.9, 10.2, 2.5), (210.6, -124.4, 3.9, 10.6, 3.4), (216.4, -117.0, 3.0, 9.4, 2.4)):
        with k.at(x, y, 0):
            with k.use("white"):
                k.prism(ngon(12, r * 1.05), 0, 9.0 if r < 3.5 else 9.2, top=False)
            with k.use("smooth"):
                k.lathe([(r * 1.12, 7.6), (r * 1.2, 8.0), (r * 1.0, z - 1.2)], 12)
            tiled_dome(k, r, z, h, 1.2, 16, tip=0.6 if r > 3 else 0.0)
            if k.lod == 0:
                with k.use("green"):                                      # glazed animal heads on the corner blocks
                    for a in k.ring(8, r * 1.12):
                        k.blobs([(0, 0, 8.7, 0.26, 0.36, 0.28), (0, -0.36, 8.6, 0.17, 0.24, 0.16), (0, -0.5, 8.85, 0.06, 0.07, 0.2)], 0.1, tris=70)
    with k.at(208.9, -117.2, 0):                                          # minaret
        with k.use("white"):
            g8.skirt(k, ngon(8, 2.0), 0, ngon(8, 1.45), 20.4)
            if k.lod < 2:
                for z in (11, 14.5, 18):
                    with k.at(0, -1.74 + (z / 20.4) * 0.5, 0):
                        flat_windows(k, [rect(0, z, 0.35, 0.9)], "dark", -0.1)
        with k.use("wood"):
            g8.skirt(k, ngon(8, 1.45), 19.0, ngon(8, 2.35), 20.9)
            k.prism(ngon(8, 2.45), 20.9, 21.15, bottom=True)
            if k.lod < 2:
                for q in ngon(8, 2.25):
                    k.box(0.2, 0.2, 2.9, *q, 21.1)
                for L in k.sides(ngon(8, 2.3)):
                    k.box(L, 0.1, 0.12, L / 2, 0.05, 22.1, bottom=True); k.box(L, 0.12, 0.45, L / 2, 0.05, 23.5, bottom=True)
                    if k.lod == 0:
                        for i in range(6):
                            k.box(0.07, 0.06, 0.9, L * (i + 0.5) / 6, 0.05, 21.15, top=False)
            else:
                k.prism(ngon(8, 2.2), 21.1, 24.0, top=False)
            k.pyramid(ngon(8, 3.1), 1.5, 23.9); k.face([(*q, 23.9) for q in ngon(8, 3.1)][::-1])
        with k.use("white"):
            k.lathe([(1.15, 21.1), (1.15, 25.9)], 10)
            k.lathe([(1.2, 25.7), (1.3, 25.9), (1.2, 26.1)], 10)
        with k.use("tilegreen"):
            k.lathe([(1.35, 26.0), (0.9, 27.0), (0.12, 30.2)], 10 if k.lod < 2 else 6, crease=20)
        with k.use("gold"):
            k.lathe([(0.12, 30.1), (0.24, 30.35), (0.05, 30.6), (0.05, 31.0), (0, 31.3)], 6)
    k.lamp(197.4, -128.0, 5.2, 14)
    k.flood(190, -136, 1.6, 220, (10, 21))
    k.flood(214, -138, 1.2, 220, (-5, 21))


# ---- Great Rock -----------------------------------------------------------------------------------------------------------------------------
def rock_height(x, y, inside, dist):
    """Height of the rock over the ground: steep foot, three groups of peaks, the highest at the back of the southern arm."""
    peaks = ((204.0, -3.0, 32.0, 9.0), (196.0, 2.0, 25.0, 9.0), (212.0, 2.5, 24.0, 9.0), (216.0, -14.0, 20.0, 11.0), (221.0, -30.0, 14.0, 10.0), (214.0, -42.0, 10.5, 9.0), (184.0, 2.0, 17.0, 10.0), (171.0, -3.0, 13.0, 9.0), (232.0, -10.0, 13.0, 9.0),
             (163.0, 2.0, 8.0, 6.0))
    h = 0.0
    for px, py, top, r in peaks:
        d = math.hypot(x - px, y - py) / r
        h = max(h, top * math.exp(-0.55 * d ** 1.7))
    return min(h, 3.2 + 3.6 * dist)


def great_rock(k):
    """Artificial rock of concrete on a hollow frame, about 30 m above its foot; steep fluted faces."""
    step = {0: 1.6, 1: 3.2, 2: 7.0}[k.lod]
    ring = Polygon(ROCK)
    pts = []
    n = max(12, round(ring.exterior.length / step))
    for i in range(n):
        q = ring.exterior.interpolate(i / n, normalized=True)
        pts.append((q.x, q.y))
    outline = Polygon(pts)
    edge_n = len(pts)
    rng = np.random.default_rng(4)
    x0, y0, x1, y1 = ring.bounds
    for j, y in enumerate(np.arange(y0, y1, step * 0.87)):
        for x in np.arange(x0 + (j % 2) * step / 2, x1, step):
            q = (x + rng.uniform(-0.25, 0.25) * step, y + rng.uniform(-0.25, 0.25) * step)
            if outline.buffer(-step * 0.45).contains(shapely.Point(q)):
                pts.append(q)
    P = np.array(pts)
    from scipy.spatial import Delaunay
    tri = Delaunay(P).simplices
    cen = P[tri].mean(1)
    ok = shapely.contains_xy(outline, cen[:, 0], cen[:, 1])
    tri = tri[ok]
    a = P[tri]
    u, w = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]
    area = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]
    tri = np.where(area[:, None] < 0, tri[:, ::-1], tri)[np.abs(area) > 1e-4]
    line = outline.exterior
    z = np.zeros(len(P))
    p3 = np.column_stack([P, np.zeros(len(P))])
    big, small = g5.noise3(p3 / 7.0, 3), g5.noise3(p3 / 2.6, 5)
    for i, (x, y) in enumerate(P):
        d = line.distance(shapely.Point(x, y))
        h = rock_height(x, y, True, d)
        crack = abs(big[i] - 0.0)
        z[i] = 1.2 + (h * (1 + 0.32 * big[i]) + 2.6 * small[i] * min(1, h / 6) - 9.0 * max(0, 0.22 - crack) * min(1, h / 9) if i >= edge_n else 0.6 + 1.6 * abs(small[i]))
        if i >= edge_n:                                                  # ledges: heights gather on steps, so the faces stand upright between them
            s = 4.6
            t = z[i] / s
            f = t - math.floor(t)
            z[i] = s * (math.floor(t) + (f * f * (3 - 2 * f)) * 0.75 + 0.25 * f)
    v = np.column_stack([P, z])
    nrm = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-9)[:, None]
    dark = (np.sin(cen[ok][:, 0][: len(tri)] * 0.21) * np.sin(cen[ok][:, 1][: len(tri)] * 0.27) > 0.35) if len(tri) == ok.sum() else np.zeros(len(tri), bool)
    for mat, sel in (("rock", ~dark), ("rock2", dark)):
        t = tri[sel]
        w = v[t].reshape(-1, 3)
        nn = np.repeat(nrm[sel], 3, axis=0)
        tan = np.cross([0, 0, 1.0], nn)
        tan /= np.maximum(np.linalg.norm(tan, axis=1), 1e-6)[:, None]
        with k.use(mat):
            k.mesh(w, np.arange(len(w)).reshape(-1, 3), uv=np.column_stack([(w * tan).sum(1), w[:, 2]]))
    with k.use("rock"):                                                    # foot down into the ground
        for i in range(edge_n):
            j = (i + 1) % edge_n
            p, q = v[i], v[j]
            if shapely.LinearRing(P[:edge_n]).is_ccw:
                k.face([(p[0], p[1], LOW), (q[0], q[1], LOW), tuple(q), tuple(p)])
            else:
                k.face([(q[0], q[1], LOW), (p[0], p[1], LOW), tuple(p), tuple(q)])
    if k.lod < 2:
        for i, (x, y, r) in enumerate(((197, -20, 1.8), (192, -18, 1.4), (178, -20, 1.6), (194, -30, 2.0), (203, -52, 1.5), (152.5, -8, 1.7), (232, -44, 1.6), (246, -26, 1.8), (238, 3, 1.6), (208, 19, 1.5))):
            with k.use("rock2" if i % 2 else "rock"):
                g5.boulder(k, x, y, 1.6, r * 1.2, r, r * 0.9, seed=i, n=9 if k.lod == 0 else 6)
    k.flood(188, -30, 2.0, 260, (15, 26))


# ---- palm house -----------------------------------------------------------------------------------------------------------------------------
def glass_hall(k, w, d, eaves, rise, foot=1.0, curved=False, lantern=True, z=-2.2):
    """Glass hall, w wide and d deep, the ridge along y; the frame stands in the middle of its floor. Curved: roof like a barrel."""
    r = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    with k.use("brick"):
        k.prism(r, z - 1.5, z + foot, top=False)
    with k.use("houseglass"):
        k.prism(r, z + foot, z + eaves, top=False)
    n = 6 if curved and k.lod < 2 else 4 if curved else 1
    prof = [(w / 2 * math.cos(t), z + eaves + rise * math.sin(t)) for t in np.linspace(0, math.pi / 2, n + 1)] if curved else [(w / 2, z + eaves), (0, z + eaves + rise)]
    prof[-1] = (0.0, prof[-1][1])
    with k.use("houseglass"):
        for (a, za), (b, zb) in zip(prof[:-1], prof[1:]):
            k.face([(a, -d / 2, za), (a, d / 2, za), (b, d / 2, zb), (b, -d / 2, zb)]); k.face([(-a, d / 2, za), (-a, -d / 2, za), (-b, -d / 2, zb), (-b, d / 2, zb)])
        gable = prof + [(-a, b) for a, b in prof[-2::-1]]
        k.face([(a, -d / 2, b) for a, b in gable]); k.face([(-a, d / 2, b) for a, b in gable])
    if k.lod < 2:
        with k.use("frame"):
            for y in np.linspace(-d / 2, d / 2, max(2, round(d / 3.2)) + 1):       # ribs
                pts = [(w / 2, z + foot), *prof]
                for (a, za), (b, zb) in zip(pts[:-1], pts[1:]):
                    for s in (-1, 1):
                        k.beam((s * a * 1.005, y, za), (s * b * 1.005, y, zb), 0.16, 0.16, caps=False)
            for x in (-w / 2, w / 2):
                k.box(0.3, d, 0.25, x, 0, z + eaves - 0.1, bottom=True)
            for y in (-d / 2, d / 2):
                k.box(w, 0.25, 0.25, 0, y, z + eaves - 0.1, bottom=True)
    if lantern:
        with k.use("houseglass"):
            k.box(w * 0.22, d * 0.8, 1.1, 0, 0, z + eaves + rise - 0.6)
        with k.use("frame"):
            k.box(w * 0.26, d * 0.83, 0.2, 0, 0, z + eaves + rise + 0.5, bottom=True)


def palm_house(k):
    """Three high halls side by side, linked by a cross hall; the aquarium lies under them, its round entrance on the right."""
    with k.at(-169.2, 114.6, 0, yaw=21.8):                                   # plan of the map in the axes of the house
        for x, w, eaves, rise in ((-11.7, 10.2, 5.2, 3.6), (-0.2, 6.8, 5.0, 2.8), (12.4, 8.9, 5.2, 3.4)):
            for y in (-18.3, 18.0):
                with k.at(x, y, 0):
                    glass_hall(k, w, 17.6, eaves, rise, lantern=False)
        with k.at(-3.2, -0.5, 0, yaw=90):                                      # great cross hall with the barrel roof
            glass_hall(k, 18.0, 39.6, 8.2, 6.6, curved=True)
        with k.at(18.6, -0.5, 0):
            with k.use("foot"):
                k.box(5.0, 14.0, 3.4, 0, 0, -3.0)
            with k.use("smooth"):
                k.box(5.3, 14.3, 0.3, 0, 0, 0.4, bottom=True)
        with k.at(20.6, 0.4, 0):                                               # round pavilion of the aquarium
            with k.use("foot"):
                k.lathe([(6.0, -3.6), (6.0, 1.2)], 16)
            with k.use("smooth"):
                k.lathe([(6.0, 1.0), (6.3, 1.2), (6.3, 1.5), (4.8, 1.5)], 16); k.lathe([(5.1, 5.2), (5.6, 5.5), (5.7, 6.4), (5.2, 6.6), (4.0, 7.3), (0, 7.9)], 16)
            with k.use("window"):
                k.lathe([(4.6, 1.5), (4.6, 5.3)], 16)
            if k.lod < 2:
                with k.use("smooth"):
                    for a in k.ring(12, 4.9):
                        k.cylinder(0.3, 3.8, z=1.45, n=8)
            with k.at(yaw=60), k.at(0, -6.0, 0):                                 # door with the arch of rough stones
                with k.use("smooth"):
                    g8.relief(k, arched(0, -2.4, 4.0, 3.3, n=8)[0].difference(arched(0, -2.4, 2.8, 2.7, n=8)[0]), 0.3)
                with k.use("wood"):
                    g4.sheet(k, arched(0, -2.4, 2.8, 2.7, n=8)[0], -0.08)
        with k.at(6.6, 12.0, 0), k.use("brick"):                                 # chimney
            k.lathe([(1.35, -3), (0.95, 16.4), (1.15, 16.6), (1.15, 17.0), (0.9, 17.1), (0.85, 17.8), (0, 17.8)], 10 if k.lod < 2 else 6)


def build(k):
    materials(k)
    gate(k)
    curved_wall(k, [(-9.0, 0.0), (-6.4, 1.0), (-4.9, 1.4)], "plaster", True)
    curved_wall(k, [(-11.2, -4.2), (-10.6, -1.8), (-9.0, 0.0)], "plaster", True)
    curved_wall(k, [(7.6, 1.6), (9.4, 1.0), (11.9, -0.9)], "plaster", True)
    curved_wall(k, [(11.9, -0.9), (12.8, -2.5), (13.2, -4.2)], "plaster", True)
    side_house(k, -26.0, -9.8, -6.6, -1.8)
    side_house(k, 12.0, 28.5, -6.6, -2.2)
    with k.at(-24.6, -2.6, 0):                                                # eight-sided room at the left end
        with k.use("white"):
            k.prism(ngon(8, 4.1), LOW, 6.6, top=False)
        spire(k, ngon(8, 4.1), 6.6, 3.0, 0.5, flare=0, mat="tilegreen")
    elephant_house(k)
    great_rock(k)
    palm_house(k)


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        export("zoo", shared_hidden.seen_only(lit_windows(build, (0, 1, 2))))
