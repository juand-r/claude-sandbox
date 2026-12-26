"""Geological Institute (Odon Lechner, 1896-1899): yellow walls with brick bands, blue Zsolnay roofs, the globe on four Atlas figures.

Run from pipeline/: python landmarks/geological_institute.py [preview]

Plan: OpenStreetMap outline (52.8 x 65 m with the court); the front with the two towers looks towards -y. z = 0 is 115.8 m above the sea, the ground at the door; it falls to -1.7 at the back.
Heights (metres) from photograph 01 (side wall, 50.5 m long, as the scale), compared with docs/landmarks.md: brick foot 6.1, string over the windows 17.6 (docs: eaves 17), small gables 21.4, ridge
23.4 (docs 23), great gables 25.0 (docs 24.6). From photograph 04, the towers as the scale: tower walls 22, their roofs 28.5, peak of the great roof 30, top of the globe 33.4.
Guessed: walls of the court (photograph 02 shows a part), the back.
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from shared_g10 import *                                            # noqa: E402,F401,F403
import shared_hidden                                                # noqa: E402
from shared_lights import lit_windows  # noqa: E402
from kit.kit import preview                                         # noqa: E402

LOW, FOOT, LINE = -3.0, 6.1, 17.6
COURT = [(16.0, 14.2), (15.9, 1.7), (13.1, 1.7), (13.1, -3.1), (16.6, -3.1), (16.5, -14.9), (5.6, -14.8), (5.6, -9.5), (3.6, -7.7), (-1.9, -7.7), (-3.9, -9.5), (-3.9, -14.6), (-16.2, -14.6), (-16.1, -2.9),
         (-13.0, -2.9), (-13.0, 2.2), (-16.4, 2.2), (-16.3, 14.4), (-3.0, 14.3), (-3.0, 12.4), (5.8, 12.3), (5.8, 14.3)]


def materials(k):
    m = k.material
    m("plaster", "#d3c9a6", rough=0.93, vary=0.07)
    m("brick", "#81726a", rough=0.92, pattern="brick", size=(0.27, 0.075), color2="#b5a084", vary=0.16, line=0.012)
    m("foot", "#9d8e79", rough=0.92, pattern="brick", size=(0.27, 0.075), color2="#cdb891", vary=0.16, line=0.012)                   # paler brick of the ground floor
    m("band", "#73645a", rough=0.9, vary=0.14)                                                                          # moulded brick
    m("ochre", "#74655a", rough=0.6, vary=0.14)                                                                         # glazed caps
    m("roof", "#5b7f9c", rough=0.4, pattern="diamond", size=(1.5, 1.9), color2="#40607f", color3="#8aa8b9", vary=0.14, line=0.10)
    m("ridge", "#54779a", rough=0.4, vary=0.12)
    m("blue", "#3f6294", rough=0.35, vary=0.14)                                                                         # ceramic flowers and fossils
    m("green", "#6b9a8c", rough=0.5, metal=0.1, vary=0.12)
    m("stone", "#b9b2a2", rough=0.9, pattern="ashlar", size=(1.5, 0.6), color2="#8d8676", vary=0.1)
    m("step", "#a9a493", rough=0.92, pattern="ashlar", size=(1.4, 0.16), color2="#7d786a", vary=0.12)
    m("window", "#37464d", rough=0.1, kind="window", pattern="panes", size=(0.55, 0.75), color2="#7fa39c", line=0.07, lit=0.4)
    m("lead", "#3c4146", rough=0.3, kind="window", pattern="panes", size=(0.3, 0.3), color2="#77736a", line=0.03, lit=0.3)
    m("door", "#4f9fa8", rough=0.6, pattern="planks", size=(0.3, 3.0), color2="#397a83")
    m("grille", "#4a5a58", rough=0.6, metal=0.3, pattern="lattice", size=(0.16, 0.5), line=0.03)
    m("court", "#aca394", rough=0.95, pattern="paving", size=(0.3, 0.2), color2="#857d6f", vary=0.12)
    m("globe", "#8fb0b4", rough=0.45, vary=0.05)
    m("land", "#8d6a45", rough=0.6, vary=0.1)
    m("lantern", "#ffe2a8", kind="light", strength=2.0)
    m("iron", "#2d302f", rough=0.5, metal=0.5)


def wavy(w, h, x=0.0, z=0.0):
    """Lechner's gable: an outline that climbs in soft steps."""
    half = [(0.5, 0.0), (0.5, 0.1), (0.42, 0.14), (0.385, 0.26), (0.33, 0.33), (0.29, 0.36), (0.255, 0.52), (0.2, 0.62), (0.15, 0.68), (0.115, 0.84), (0.06, 0.93), (0.0, 1.0)]
    return Polygon([(x + a * w, z + b * h) for a, b in half] + [(x - a * w, z + b * h) for a, b in half[-2::-1]])


def great_wavy(w, h, x=0.0, z=0.0):
    """Outline of the great gables: high shoulders at the posts, then up in soft steps (photograph 01)."""
    half = [(0.5, 0.0), (0.5, 0.38), (0.475, 0.41), (0.43, 0.49), (0.34, 0.54), (0.275, 0.64), (0.215, 0.79), (0.115, 0.86), (0.07, 0.95), (0.0, 1.0)]
    return Polygon([(x + a * w, z + b * h) for a, b in half] + [(x - a * w, z + b * h) for a, b in half[-2::-1]])


def small_top(k, x, w, z=LINE, t=0.45):
    """Parapet over one bay of the side walls: high at the posts, a dip, a small gable with a flower in the middle (photograph 01)."""
    half = [(0.5, 0.0), (0.5, 2.9), (0.465, 2.5), (0.435, 1.95), (0.38, 1.75), (0.16, 1.75), (0.15, 2.3), (0.105, 2.7), (0.08, 3.2), (0.035, 3.55), (0.0, 3.75)]
    if k.lod == 2:
        half = [(0.5, 0.0), (0.5, 1.75), (0.16, 1.75), (0.0, 3.75)]
    out = Polygon([(x + a * w, z + b) for a, b in half] + [(x - a * w, z + b) for a, b in half[-2::-1]])
    with k.use("plaster"):
        g4.slab(k, out, 0, t)
    if k.lod == 2:
        return
    with k.use("band"):
        g8.relief(k, out.difference(shapely.union_all([shapely.affinity.translate(out, 0, -0.27), shapely.box(x - w, z - 1, x + w, z + 1.4)])).buffer(0), 0.12)
        if k.lod == 0:
            for d in (-1, 1):                                       # the edge of the small gable runs on down to the string
                g8.relief(k, Polygon([(x + d * w * a, z + b) for a, b in ((0.16, 1.5), (0.135, 0.95), (0.095, 0.3), (0.125, 0.3), (0.165, 0.95), (0.19, 1.5))]).buffer(0), 0.1)
    flower(k, x, z + 1.75, 0.46, 6)
    flower(k, x, z + 2.95, 0.17)
    with k.use("blue"):
        g8.spike(k, 0.7, x, t / 2, z + 3.7, r=0.12)


def flower(k, x, z, r=0.42, leaves=5):
    if k.lod == 0:
        with k.use("blue"):
            g8.relief(k, Polygon(g4.foil(x, z, r, leaves, 3)).buffer(0), 0.09)


def surround(k, op, w=0.36):
    """Brick frame round a window, wider at the foot, with a pointed top like a folded cloth."""
    if k.lod:
        return
    p = op[0]
    x0, z0, x1, z1 = p.bounds
    c = (x0 + x1) / 2
    outer = p.buffer(w, join_style=2).union(Polygon([(c - 0.55, z1 + w * 0.6), (c + 0.55, z1 + w * 0.6), (c, z1 + w + 0.45)])).union(shapely.box(x0 - w - 0.12, z0 - 0.3, x1 + w + 0.12, z0 + 0.25))
    with k.use("band"):
        g8.relief(k, outer.difference(p).buffer(0), 0.12)


def gable(k, x, w, h, z=LINE, eye=False, t=0.5, back="plaster"):
    """Plaster gable with a brick edge; eye: round window with a brick ring."""
    out = (great_wavy if eye and w < 11 else wavy)(w, h, x, z)
    e = round_(x, z + h * 0.42, min(1.0, h * 0.14), n=14)[0]
    if k.lod == 2:
        out = Polygon([(x - w / 2, z), (x + w / 2, z), (x + w * 0.3, z + h * 0.45), (x, z + h), (x - w * 0.3, z + h * 0.45)])
    with k.use("plaster"):
        g4.slab(k, out, 0, t)
    if k.lod == 2:
        return
    with k.use("band"):
        g8.relief(k, out.difference(out.buffer(-0.3, join_style=2)).buffer(0), 0.14)
        if eye:
            g8.relief(k, e.buffer(0.34).difference(e), 0.16)
    if eye:
        flat_windows(k, [(e, "lead")], "lead", -0.03)
        for dx, dz in ((-0.24, 0.24), (0.24, 0.24), (0, 0.8), (-0.13, 0.52), (0.13, 0.52)):
            flower(k, x + dx * w, z + dz * h, 0.36)
    else:
        flower(k, x, z + h * 0.45, 0.42)
    with k.use("blue"):
        g8.spike(k, 1.0, x, t / 2, z + h - 0.05, r=0.13)


def post(k, x, z1, r=0.55, y=0.0):
    """Brick pilaster that ends in an eight-sided post with two glazed spikes."""
    with k.use("brick"):
        k.box(2 * r, 0.55, LINE + 0.9 - LOW, x, y - 0.1, LOW)
        if k.lod < 2:
            k.prism(ngon(8, r * 0.98, x, y + 0.05), LINE + 0.8, z1 - 1.0, top=False)
    if k.lod < 2:
        with k.use("band"):
            k.lathe([(r * 0.95, 0), (r * 1.25, 0.15), (r * 1.25, 0.35), (r * 0.95, 0.5)], 8, x, y + 0.05, z1 - 1.3)
            k.box(1.8 * r, 1.8 * r, 0.12, x, y + 0.05, z1 - 0.85, bottom=True)
        with k.use("blue"):                                         # a pair of glazed spikes
            for d in (-0.24, 0.24):
                k.lathe([(0.17, 0), (0.1, 0.12), (0.1, 0.95), (0.18, 1.05), (0.07, 1.25), (0.0, 1.75)], 5, x + d, y + 0.05, z1 - 0.75)


def bay(k, x, w, top="small", foot_windows=2, ground=0.0):
    """One bay of the walls between two posts, from the brick foot to its gable. Wall frame."""
    big = arched(x, 11.9, 2.5, 3.7, n=8)
    big = (big[0].intersection(shapely.box(x - 2, 0, x + 2, 15.4)).buffer(0), "window")
    sides = [arched(x + d, 11.9, 0.95, 2.7, n=4) for d in (-2.2, 2.2)]
    mid = [arched(x + d, 7.2, 1.35, 2.5, n=5) for d in ((-w * 0.22, w * 0.22) if w > 6 else (0,))]
    low = [segmental(x + d, 2.4, 1.5, 2.2, 0.35, n=4) for d in ((-w * 0.22, w * 0.22) if w > 6 else (0,))]
    x0, x1 = x - w / 2, x + w / 2
    top_ = [big, *sides] if w > 6 else [arched(x, 11.9, 1.5, 3.2, n=6)]
    for z0, z1, ops, mat in ((LOW, FOOT, low, "foot"), (FOOT, LINE, mid + top_, "plaster")):
        with k.use(mat):
            g8.wall(k, w, z1 - z0, [(shapely.affinity.translate(p, 0, 0), f) for p, f in ops] if k.lod < 2 else [], 0.32, x0, z0, glass="window")
    if k.lod == 2:
        with k.use("window"):
            k.face([(x - w * 0.25, -0.05, 12), (x + w * 0.25, -0.05, 12), (x + w * 0.25, -0.05, 15), (x - w * 0.25, -0.05, 15)])
    else:
        with k.at(0, 0.02, 0), k.use("grille"):
            for p, _ in low:
                g4.sheet(k, p, 0.0)
    if k.lod == 0:
        group = shapely.union_all([p for p, _ in top_] + ([shapely.box(x - 2.2, 11.9, x + 2.2, 12.4)] if w > 6 else []))
        frame_ = shapely.union_all([p.buffer(0.36, join_style=2) for p, _ in top_] + [Polygon([(x - 0.35, 15.6), (x + 0.35, 15.6), (x, 16.2)]), shapely.box(x - (3.0 if w > 6 else 1.3), 11.5, x + (3.0 if w > 6 else 1.3), 11.95)])
        with k.use("band"):
            for g in shapely.get_parts(frame_.difference(shapely.union_all([p for p, _ in top_])).buffer(0)):
                g8.relief(k, g, 0.12)
            for d in (-1, 1):                                       # curled brick bands from the frame to the posts
                g8.relief(k, Polygon([(x + d * w / 2, 13.2), (x + d * (w / 2 - 0.9), 13.2), (x + d * (w / 2 - 1.2), 12.8), (x + d * (w / 2 - 1.2), 12.55), (x + d * (w / 2 - 0.75), 12.95), (x + d * w / 2, 12.95)]), 0.08)
                g8.relief(k, Polygon([(x + d * w / 2, 16.9), (x + d * (w / 2 - 0.5), 16.9), (x + d * (w / 2 - 1.0), 16.2), (x + d * (w / 2 - 1.3), 15.7), (x + d * (w / 2 - 1.0), 15.6), (x + d * (w / 2 - 0.4), 16.55), (x + d * w / 2, 16.6)]), 0.08)
        for o in mid:
            surround(k, o)
        for d in (-w * 0.3, w * 0.3):
            flower(k, x + d, 15.9, 0.34)
        flower(k, x, 10.6, 0.36)
    with k.use("band"):
        k.box(w, 0.36, 0.42, x, 0.0, LINE - 0.3, bottom=True); k.box(w, 0.28, 0.3, x, 0.0, FOOT - 0.15, bottom=True)
    with k.use("stone"):
        k.box(w, 0.36, 1.1 + ground - LOW, x, 0.05, LOW)
    if top == "small":
        with k.use("plaster"):
            k.box(w, 0.45, 0.3, x, 0.22, LINE + 0.1)
        small_top(k, x, w)
    elif top == "great":
        gable(k, x, w, 7.4, LINE, True)
    elif top == "low":
        with k.use("plaster"):
            k.box(w, 0.45, 1.6, x, 0.22, LINE + 0.1)
        with k.use("band"):
            k.box(w, 0.6, 0.25, x, 0.22, LINE + 1.7, bottom=True)


def crockets(k, a, b, step=0.95, size=0.42):
    """Row of glazed teeth along a ridge or hip."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    with k.use("ridge"):
        if k.lod < 2:
            g4.ridge_roll(k, a, b, 0.17, "ridge")
        if k.lod == 0:
            n = max(1, round(np.linalg.norm(b - a) / step))
            with k.nocollide():
                for i in range(n):
                    p = a + (b - a) * (i + 0.5) / n
                    k.pyramid([(p[0] - 0.14, p[1] - 0.14), (p[0] + 0.14, p[1] - 0.14), (p[0] + 0.14, p[1] + 0.14), (p[0] - 0.14, p[1] + 0.14)], size + 0.15, p[2] + 0.02)


def range_roof(k, ring, z, h, inset):
    R0, R1 = hipped(k, ring, z, h, inset, 0.3, "roof")
    crockets(k, R0, R1)
    e = grown(ring, 0.3)
    if inset:
        for q, r in ((e[0], R0), (e[3], R0), (e[1], R1), (e[2], R1)):
            crockets(k, (*q, z), r, 1.3)
    return R0, R1


def peak(k, ring, z, tip, about=None, step=0.95):
    c = np.asarray(about if about is not None else centre(ring), float)
    with k.use("roof"):
        k.pyramid(ring, tip - z, z, apex=tuple(c))
    for q in ring:
        crockets(k, (*q, z), (*c, tip), step)
    return (*c, tip)


def atlas(k):
    """Kneeling figure that carries the globe on its neck; looks towards -y."""
    with k.use("green"):
        if k.lod == 2:
            return
        k.blobs([(0, 0, 0.62, 0.2, 0.15, 0.3), (0, -0.05, 1.0, 0.13, 0.14, 0.15), ("cap", -0.18, 0, 0.85, -0.42, 0.12, 1.2, 0.08, 0.06), ("cap", 0.18, 0, 0.85, 0.42, 0.12, 1.2, 0.08, 0.06), ("cap", -0.12, 0, 0.4, -0.2, -0.42, 0.3, 0.12, 0.09),
                 ("cap", -0.2, -0.42, 0.3, -0.2, -0.3, 0.0, 0.09, 0.07), ("cap", 0.12, 0, 0.4, 0.2, -0.3, 0.1, 0.12, 0.09), ("cap", 0.2, -0.3, 0.1, 0.2, 0.15, 0.03, 0.09, 0.07)], 0.05, tris=420 if k.lod == 0 else 90)


def globe(k, x, y, z):
    with k.at(x, y, z):
        with k.use("green"):
            k.lathe([(0.75, -0.6), (0.95, -0.2), (0.95, 0.0), (0.0, 0.05)], 8)
        for a in k.ring(4, 0.62, 45):
            atlas(k)
        n = 20 if k.lod == 0 else 12 if k.lod == 1 else 7
        with k.use("globe"):
            k.sphere(1.18, z=2.2, n=n)
        if k.lod < 2:                                               # continents as patches a little above the sea
            lands = [[(-10, 35), (10, 37), (32, 31), (43, 12), (51, 11), (40, -5), (35, -23), (20, -35), (12, -17), (8, 4), (-8, 5), (-17, 15)], [(-10, 37), (0, 45), (10, 55), (28, 70), (60, 68), (100, 75), (140, 72), (170, 66), (140, 50), (122, 38), (108, 12), (100, 5), (90, 22), (78, 8), (70, 22), (55, 26), (35, 34), (20, 38)],
                     [(-165, 65), (-120, 70), (-80, 70), (-60, 52), (-78, 35), (-82, 26), (-97, 26), (-88, 15), (-80, 8), (-105, 20), (-122, 38), (-130, 55)], [(-78, 8), (-60, 10), (-36, -6), (-42, -23), (-58, -38), (-68, -54), (-73, -38), (-70, -18), (-80, -3)], [(114, -22), (130, -12), (142, -12), (152, -26), (146, -38), (130, -32), (116, -34)]]
            r = 1.2
            with k.use("land"), k.nocollide():
                for land in lands:
                    g = Polygon(land).buffer(0)
                    step = 13 if k.lod == 0 else 26
                    for lo in range(-180, 180, step):
                        for la in range(-78, 78, step):
                            c = g.intersection(shapely.box(lo, la, lo + step, la + step))
                            for part in shapely.get_parts(c):
                                if part.geom_type == "Polygon" and part.area > 4:
                                    part = shapely.geometry.polygon.orient(part.simplify(1.5))
                                    pts = [(r * math.cos(math.radians(b)) * math.cos(math.radians(a)), r * math.cos(math.radians(b)) * math.sin(math.radians(a)), 2.2 + r * math.sin(math.radians(b))) for a, b in list(part.exterior.coords)[:-1]]
                                    if len(pts) >= 3:
                                        k.face(pts)


def tower(k, cx, cy, a=3.45, back=3.2):
    """Front tower: posts at the corners, a storey with three windows above the line of the main walls, little gable, steep roof. The walls below belong to the front."""
    ring = [(cx - a, cy - a), (cx + a, cy - a), (cx + a, cy + a), (cx - a, cy + a)]
    top = 22.0
    for i, L in enumerate(k.sides(ring)):
        ops = [arched(L / 2 + d, 19.4, 0.95, 1.9, n=5) for d in (-1.35, 0, 1.35)]
        with k.use("plaster"):
            g8.wall(k, L, top - LINE, ops if k.lod < 2 else [], 0.25, 0, LINE, glass="lead")
        with k.use("band"):
            k.box(L, 0.4, 0.4, L / 2, 0.0, top - 0.3, bottom=True)
            if k.lod == 0:
                g8.relief(k, shapely.union_all([p.buffer(0.2, join_style=2) for p, _ in ops]).difference(shapely.union_all([p for p, _ in ops])).buffer(0), 0.1)
        for d in (-1.35, 0, 1.35):
            flower(k, L / 2 + d, 18.6, 0.26, 3)
        gable(k, L / 2, L * 0.62, 2.6, top)
        with k.use("plaster"):
            k.box(L, 0.4, 0.8, L / 2, 0.2, top + 0.05)
    for x, y in ring:
        with k.use("brick"):
            k.box(1.5, 1.5, 22.0 - LOW, x, y, LOW)
            k.prism(ngon(8, 0.78, x, y), 22.0, 24.0, top=False)
            if k.lod < 2:
                k.prism(ngon(8, 0.5, x, y), 24.0, 25.2, top=False)
        if k.lod < 2:
            with k.use("band"):
                for q in ngon(8, 0.66, x, y)[::2]:
                    k.box(0.24, 0.24, 1.2, *q, 24.0)
                k.lathe([(0.8, 23.7), (1.0, 23.9), (1.0, 24.1), (0.7, 24.15)], 8, x, y); k.lathe([(0.7, 25.1), (0.98, 25.3), (0.98, 25.5), (0.7, 25.6)], 8, x, y)
            with k.use("ochre"):
                k.lathe([(0.85, 25.5), (0.75, 26.0), (0.4, 26.35), (0.2, 26.6), (0.26, 26.8), (0.0, 27.0)], 8, x, y, crease=40)
            with k.use("blue"):
                g8.spike(k, 1.1, x, y, 26.8, r=0.14)
        else:
            with k.use("ochre"):
                k.cone(0.9, 2.4, x, y, 24.0, 5)
    t = peak(k, grown(ring, -0.35), top + 0.3, 28.3)
    with k.use("green"):
        k.lathe([(0.25, 0), (0.15, 0.5), (0.4, 1.0), (0.3, 1.5), (0.05, 1.7)] if k.lod < 2 else [(0.3, 0), (0.05, 1.7)], 7, t[0], t[1], t[2] - 0.15)


def door(k):
    """Main door: blue leaves under a round arch with a brick frame, half-round stairs, two lanterns."""
    o = arched(0, 1.75, 2.6, 4.75, n=10)
    with k.use("door"):
        g4.sheet(k, o[0], -0.04)
    if k.lod < 2:
        with k.use("band"):
            fr = o[0].buffer(0.32, join_style=2).intersection(shapely.box(-9, 1.75, 9, 20))
            g8.relief(k, fr.difference(o[0]).buffer(0), 0.28)
        with k.use("lead"):
            g4.sheet(k, o[0].intersection(shapely.box(-3, 4.6, 3, 9)), -0.07)
        for s in (-2.35, 2.35):
            with k.use("iron"):
                k.box(0.08, 0.5, 0.08, s, -0.25, 5.0, bottom=True); k.box(0.36, 0.36, 0.08, s, -0.5, 4.95, bottom=True); k.box(0.36, 0.36, 0.08, s, -0.5, 4.4, bottom=True)
            with k.use("lantern"):
                k.box(0.26, 0.26, 0.46, s, -0.5, 4.48, top=False)
            k.lamp(s, -0.8, 4.6, 7)
    n = 11
    with k.use("step"):                                                   # half-round flight
        for i in range(n):
            r = 2.3 + 0.34 * (n - 1 - i)
            z = 1.75 * (i + 1) / n
            arc = [(r * math.cos(t), min(0.0, r * math.sin(t))) for t in np.linspace(math.pi, 2 * math.pi, 15 if k.lod == 0 else 7)]
            k.prism(arc, z - 1.75 / n if i else -1.0, z)


def court(k):
    for a, b in zip(COURT, COURT[1:] + COURT[:1]):
        with k.along(a, b) as L:
            with k.use("foot"):
                k.face([(0, 0, LOW), (L, 0, LOW), (L, 0, 3.2), (0, 0, 3.2)])
            with k.use("plaster"):
                k.face([(0, 0, 3.2), (L, 0, 3.2), (L, 0, 17.3), (0, 0, 17.3)])
            with k.use("band"):
                if k.lod < 2:
                    k.box(L, 0.3, 0.3, L / 2, 0, 17.0, bottom=True)
            if L > 2.5:
                flat_windows(k, [arched(x, z, 1.4, h, n=5) for x in g4.spread(L, max(1, round(L / 4)), 0.5) for z, h in ((0.2, 2.0), (6.6, 2.7), (11.6, 3.0))], "window")
    with k.use("court"):
        k.flat(ccw(COURT), -0.9)


def middle_front(k, x, w):
    """Wall between the towers (photographs 08 and 09): the name over the door, two small and two tall windows beside it, two groups of three windows above with the arms of the country
    between them. By the bricks beside them the door is 2.4 m wide and the letters 0.22 m high (0.27 here, to be legible); the small windows sit higher than in photograph 08, because the
    brick foot of this model is higher."""
    x0 = x - w / 2
    inner = [arched(x + d, 8.45, 1.1, 2.3, n=5) for d in (-1.5, 1.5)]
    outer = [arched(x + d, 6.75, 1.35, 2.9, n=5) for d in (-4.3, 4.3, -7.6, 7.6)]
    groups = [[arched(x + s * 4.3, 11.9, 2.4, 3.6, n=8), arched(x + s * 4.3 - 2.15, 11.9, 0.95, 2.6, n=4), arched(x + s * 4.3 + 2.15, 11.9, 0.95, 2.6, n=4)] for s in (-1, 1)]
    low = [segmental(x + d, 2.4, 1.5, 2.2, 0.35, n=4) for d in (-7.4, -4.2, 4.2, 7.4)]
    for z0, z1, ops, mat in ((LOW, FOOT, low, "foot"), (FOOT, LINE, inner + outer + groups[0] + groups[1], "plaster")):
        with k.use(mat):
            g8.wall(k, w, z1 - z0, ops if k.lod < 2 else [], 0.32, x0, z0, glass="window")
    if k.lod == 2:
        with k.use("window"):
            for s in (-1, 1):
                k.face([(x + s * 4.3 - 2.2, -0.05, 12), (x + s * 4.3 + 2.2, -0.05, 12), (x + s * 4.3 + 2.2, -0.05, 15), (x + s * 4.3 - 2.2, -0.05, 15)])
    else:
        with k.at(0, 0.02, 0), k.use("grille"):
            for p, _ in low:
                g4.sheet(k, p, 0.0)
    with k.use("band"):
        k.box(w, 0.36, 0.42, x, 0.0, LINE - 0.3, bottom=True)
        for s in (-1, 1):                                          # the string stops at the frame of the door
            k.box(w / 2 - 1.5, 0.28, 0.3, x + s * (w / 4 + 0.75), 0.0, FOOT - 0.15, bottom=True)
    with k.use("stone"):
        k.box(w, 0.36, 1.1 - LOW, x, 0.05, LOW)
    if k.lod:
        return
    for o in inner + outer:
        surround(k, o)
    with k.use("band"):
        for s, g in zip((-1, 1), groups):
            c = x + s * 4.3; holes = shapely.union_all([p for p, _ in g])
            f = shapely.union_all([p.buffer(0.36, join_style=2) for p, _ in g] + [Polygon([(c - 0.35, 15.5), (c + 0.35, 15.5), (c, 16.1)]), shapely.box(c - 3.0, 11.5, c + 3.0, 11.95)])
            for q in shapely.get_parts(f.difference(holes).buffer(0)):
                g8.relief(k, q, 0.12)
        for s in (-1, 1):                                          # brick strips beside the name, joined under the windows by a band that rises over the hammers
            g8.relief(k, shapely.box(x + s * 2.35 - 0.15, FOOT + 0.15, x + s * 2.35 + 0.15, 8.2), 0.1)
        g8.relief(k, Polygon([(x - 2.5, 8.15), (x - 0.75, 8.15), (x - 0.35, 8.5), (x, 8.75), (x + 0.35, 8.5), (x + 0.75, 8.15), (x + 2.5, 8.15), (x + 2.5, 8.42), (x + 0.85, 8.42), (x + 0.45, 8.75), (x, 9.05), (x - 0.45, 8.75), (x - 0.85, 8.42), (x - 2.5, 8.42)]), 0.1)
        g8.relief(k, shapely.box(x - 1.3, 14.55, x + 1.3, 14.8), 0.1)
    with k.use("blue"):
        for text, rad, turn in (("MAGYAR", 2.72, 0.47), ("ÁLLAMI", 2.72, -0.44), ("FÖLDTANI INTÉZET", 2.2, 0.0)):
            for q in g8.letters(text, 0.27):                       # bent over the arch of the door: centre of the circle at z = 5.05
                cx = (q.bounds[0] + q.bounds[2]) / 2
                g = shapely.affinity.rotate(shapely.affinity.translate(q, -cx, rad), math.degrees(turn - cx / rad), origin=(0, 0))
                g4.sheet(k, shapely.affinity.translate(g, x, 5.05), -0.05)
        for s in (-1, 1):                                          # crossed hammers between the two words
            g8.relief(k, shapely.affinity.translate(shapely.affinity.rotate(shapely.box(-0.035, -0.27, 0.035, 0.27).union(shapely.box(-0.15, 0.17, 0.15, 0.29)), s * 38, origin=(0, 0)), x, 7.95), 0.07)
        shield = Polygon([(-0.42, 0.45), (0.42, 0.45), (0.42, -0.15), (0.25, -0.45), (0, -0.6), (-0.25, -0.45), (-0.42, -0.15)])
        crown = Polygon([(-0.32, 0.5), (0.32, 0.5), (0.36, 0.72), (0.2, 0.88), (0.0, 0.94), (-0.2, 0.88), (-0.36, 0.72)])
        for q in (shield, crown):
            g8.relief(k, shapely.affinity.translate(q, x, 15.9), 0.16)
        for s in (-1, 1):                                          # branches beside the shield
            for i in range(6):
                t = i / 5; leaf = shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(0, 0).buffer(1, 2), 0.24, 0.085), s * (20 + 60 * (i % 2)), origin=(0, 0))
                g8.relief(k, shapely.affinity.translate(leaf, x + s * (0.6 + 0.95 * t), 15.45 + 0.75 * t), 0.09)
        g8.relief(k, shapely.box(x - 0.55, 13.75, x + 0.55, 14.2), 0.1)
    for d, z in ((-2.9, 11.0), (2.9, 11.0), (-1.75, 16.55), (1.75, 16.55), (-7.4, 16.5), (7.4, 16.5), (0.0, 10.0)):
        flower(k, x + d, z, 0.34)


def build(k):
    materials(k)
    # side walls: four bays with small gables, the front bay with a great one
    for p, q, flip in (((26.6, -26.4), (26.2, 24.1), False), ((-26.6, 24.0), (-26.1, -25.9), True)):
        with k.along(p, q) as L:
            s = L / 5
            for i in range(5):
                great = i == (4 if flip else 0)
                bay(k, s * (i + 0.5), s, "great" if great else "small", ground=-1.0)
            for i in range(6):
                if 0 < i < 5:
                    post(k, s * i, 23.6)
    # front: great gables at the corners, towers, middle with the door
    for p, q in (((-26.1, -25.9), (-15.4, -26.2)), ((17.65, -26.4), (26.6, -26.4))):
        with k.along(p, q) as L:
            bay(k, L / 2, L, "great")
    for p, q in (((-15.3, -26.2), (-15.5, -32.1)), ((17.7, -32.4), (17.6, -26.4))):
        with k.along(p, q) as L:
            bay(k, L / 2, L, "low")
    with k.along((-15.5, -32.1), (17.7, -32.4)) as L:
        bay(k, 3.6, 7.2, "none")
        bay(k, L - 3.6, 7.2, "none")
        with k.at(0, 0.9, 0):
            middle_front(k, L / 2, L - 14.4)
            with k.use("plaster"):
                k.box(L - 14.4, 0.4, 1.2, L / 2, 0.2, LINE + 0.05)
            gable(k, L / 2, 11.5, 7.0, LINE, True)
            with k.at(L / 2, 0, 0):
                door(k)
    for x, y in ((-26.35, -25.95), (26.6, -26.4), (26.2, 24.1), (-26.6, 24.0)):
        with k.use("brick"):
            k.box(1.75, 1.75, LINE + 0.7 - LOW, x, y, LOW)
            k.prism(ngon(8, 0.92, x, y), LINE + 0.7, 21.3, top=False)
        with k.use("ochre"):
            k.lathe([(0.95, 21.0), (1.2, 21.25), (1.2, 21.5), (0.95, 21.7), (0.8, 22.2), (0.35, 22.5), (0.42, 22.7), (0, 23.0)] if k.lod < 2 else [(1.0, 21.3), (0, 23.0)], 8, x, y, crease=40)
        if k.lod < 2:
            with k.use("blue"):
                g8.spike(k, 1.1, x, y, 22.8, r=0.13)
    # back wall with the round stair tower
    with k.along((26.2, 24.1), (6.9, 23.9)) as L:
        for i in range(2):
            bay(k, L * (i + 0.5) / 2, L / 2, "small", ground=-1.4)
        post(k, L / 2, 23.6)
    with k.along((-9.6, 23.8), (-26.6, 24.0)) as L:
        for i in range(2):
            bay(k, L * (i + 0.5) / 2, L / 2, "small", ground=-1.4)
        post(k, L / 2, 23.6)
    ring = [(6.9, 23.0), (6.8, 27.1), (-9.5, 27.4), (-9.6, 23.0)]
    for i, L in enumerate(k.sides(ring)):
        if i < 3:
            with k.use("brick"):
                k.face([(0, 0, LOW), (L, 0, LOW), (L, 0, 4.4), (0, 0, 4.4)])
            with k.use("plaster"):
                g8.wall(k, L, 20.0 - 4.4, [arched(x, z, 1.1, 2.3, n=5) for x in ((1.8, L - 1.8) if L > 8 else (L / 2,)) for z in (6.0, 10.4, 14.8)] if k.lod < 2 else [], 0.25, 0, 4.4, glass="window")
            with k.use("band"):
                k.box(L, 0.4, 0.4, L / 2, 0, 19.8, bottom=True)
    range_roof(k, [(6.8, 27.1), (-9.5, 27.4), (-9.6, 18.0), (6.9, 18.0)], 20.1, 4.2, 4.2)
    with k.at(-0.6, 28.4, 0):
        with k.use("brick"):
            drum(k, 4.0, LOW, 4.4, 16)
        with k.use("plaster"):
            drum(k, 3.95, 4.4, 20.6, 16, {i: [lambda L: arched(L / 2, 17.6, 0.7, 1.7, n=4), lambda L: arched(L / 2, 8.6, 0.7, 2.0, n=4)] for i in range(0, 9, 2)}, glass="window")
        with k.use("band"):
            for z in (4.3, 16.6, 20.3):
                k.lathe([(3.95, z), (4.15, z + 0.08), (4.15, z + 0.32), (3.95, z + 0.4)], 16)
        with k.use("roof"):
            k.lathe([(4.4, 20.5), (0, 26.0)], 16 if k.lod < 2 else 8, crease=20)
        with k.use("blue"):
            g8.spike(k, 1.8, z=25.8, r=0.2)
    court(k)
    # roofs over the four ranges
    z = LINE + 0.1
    range_roof(k, [(25.9, -25.8), (25.8, 23.6), (15.8, 23.6), (15.8, -25.8)], z, 5.7, 4.6)
    range_roof(k, [(-25.9, 23.6), (-25.6, -25.5), (-16.0, -25.5), (-16.0, 23.6)], z, 5.7, 4.6)
    range_roof(k, [(25.9, 23.6), (-25.9, 23.6), (-25.9, 13.9), (25.9, 13.9)], z, 5.7, 4.6)
    range_roof(k, [(-25.5, -25.6), (25.8, -25.8), (25.8, -15.0), (-25.5, -15.0)], z, 5.7, 4.6)
    base = [(-10.5, -30.6), (12.7, -30.6), (12.7, -9.0), (-10.5, -9.0)]
    tip = peak(k, base, z, 30.0, about=(1.1, -20.0), step=0.85)
    globe(k, tip[0], tip[1], tip[2] + 0.3)
    with k.at(0.85, -9.6, 0):                                              # half-round hall in the court with its cone
        with k.use("plaster"):
            k.prism([(-4.7, -4), (4.7, -4), (4.7, 0), (2.7, 1.9), (-2.7, 1.9), (-4.7, 0)], 17.0, 18.2, top=False)
        with k.use("roof"):
            k.lathe([(5.2, 18.0), (0, 24.0)], 14 if k.lod < 2 else 7, y=-2.6, crease=20)
    for x in (-15.5 + 3.5, 17.7 - 3.5):
        tower(k, x, -32.2 + 3.45)
    with k.use("brick"):                                                  # chimneys
        for x, y in ((21.2, -8.0), (-21.0, -8.0), (21.2, 8.0), (-21.0, 8.0), (10.0, 19.0)):
            k.box(1.2, 0.8, 3.0, x + 1.2, y, 21.2)
            if k.lod < 2:
                k.box(1.45, 1.05, 0.25, x + 1.2, y, 24.0, bottom=True)
    for x in (-12.0, 14.0):
        k.flood(x, -44, 0.6, 210, (0, 1))


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        export("geological_institute", shared_hidden.seen_only(lit_windows(build)), cut=[Polygon(COURT).buffer(0.2)])
