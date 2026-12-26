"""Twigs with and without leaves, painted from the single leaves of leaves.py.

One picture ("layer") has 2 x 2 cells: three twigs seen from close by (A, B, C) and one small branch for the far view.  In every
cell the wood enters in the middle of the lower edge and grows upwards.  The bare twigs of a style have the same wood as the
leafy ones, so a crown can lose its leaves one twig after the other.

Encoding (rgba8): r = brightness: below 0.2 wood, 0.3 .. 1 leaf; g, b = normal across and along the twig; a = coverage.
"""
import cv2
import numpy as np

import leaves as L

CELL, SCALE = 256, 4
N = CELL * SCALE
FAR = 2.4                                                          # a far cell shows a piece this many times larger
TINT, DEEP = 0.99, 0.38                                            # brightness of the near cells that a far cell is painted with, and how much the upper ones are brighter than the lower ones.  In the mean a far
                                                                   # cell must be as bright as the near ones (tests/test_tree_shapes.py), or a tree gets darker where the light mesh takes over
WOOD_MAX, LEAF_MIN = 0.2, 0.3

# leaf kind: (length of a leaf, side of a cell in metres, style of the twig, leaves for each metre of shoot, bunched at the tips 0..1)
KINDS = {
    "hackberry": (0.085, 0.62, "fine", 34, 0.0), "lime": (0.092, 0.62, "fine", 30, 0.0), "plane": (0.175, 0.90, "medium", 17, 0.2),
    "chestnut": (0.29, 1.00, "coarse", 11, 0.7), "maple": (0.135, 0.76, "medium", 20, 0.3), "ash": (0.25, 0.86, "coarse", 15, 0.6),
    "robinia": (0.20, 0.76, "medium", 18, 0.1), "poplar": (0.078, 0.62, "fine", 32, 0.1), "willow": (0.115, 0.90, "hanging", 34, 0.0),
    "oak": (0.115, 0.66, "medium", 26, 0.6), "beech": (0.080, 0.62, "fine", 32, 0.0), "birch": (0.052, 0.62, "hanging", 34, 0.0),
    "small": (0.068, 0.54, "fine", 38, 0.2),
}
STYLES = {  # side shoots, their angle, length, radius of the stem (m), radius of the tips, zigzag, second order, side of the cell (m)
    "fine": (9, 0.80, 0.42, 0.0045, 0.0011, 0.030, 1.0, 0.62), "medium": (7, 0.78, 0.44, 0.0060, 0.0018, 0.020, 0.55, 0.80),
    "coarse": (5, 0.72, 0.42, 0.0085, 0.0034, 0.010, 0.0, 0.95), "hanging": (0, 0, 0, 0.0030, 0.0010, 0.012, 0.0, 0.80),
}


def _curve(rnd, p, angle, length, bend, zig, n=9):
    """Points of a shoot. angle from up, clockwise; bend: turn towards up over its length."""
    out, a, s = [np.array(p, float)], angle, 1
    for i in range(n):
        a += (0 - a) * bend / n + rnd.normal(0, 0.04)
        out.append(out[-1] + np.array([np.sin(a + s * zig * 6), np.cos(a + s * zig * 6)]) * length / n)
        s = -s
    return np.array(out)


def skeleton(style, variant):
    """Shoots of a twig: list of (points, radius at the start, at the end, order); lengths as shares of the cell."""
    rnd = np.random.default_rng([7, variant, len(style)])
    m, ang, ln, r0, r1, zig, second, side = STYLES[style]
    r0, r1 = r0 / side, r1 / side
    if style == "hanging":
        out = []
        for i in range(6 + variant):
            x = 0.5 + 0.36 * (i / (5 + variant) * 2 - 1) + rnd.normal(0, 0.02)
            top = rnd.uniform(0.70, 0.96)
            p = np.array([[x + (0.5 - x) * 0.35 * (1 - t) ** 3 + 0.02 * np.sin(5 * t + i), 0.0 + t * top] for t in np.linspace(0, 1, 12)])
            out.append((p, r0 * 0.8, r1, 1))
        return out
    stem = _curve(rnd, (0.5, 0.0), rnd.normal(0, 0.05), 0.88, 0.0, zig, 14)
    out = [(stem, r0, r1 * 1.3, 0)]
    s = rnd.choice([-1, 1])
    opposite = style == "coarse"
    for i in range(m):
        t = 0.10 + 0.76 * i / m + rnd.normal(0, 0.012)
        k = t * (len(stem) - 1)
        p = stem[int(k)] + (stem[int(k) + 1] - stem[int(k)]) * (k % 1)
        for q in ((-1, 1) if opposite else (s,)):
            l = ln * (1 - 0.62 * t) * rnd.uniform(0.75, 1.1)
            c = _curve(rnd, p, q * ang * rnd.uniform(0.85, 1.15), l, 0.45, zig)
            out.append((c, r0 * (0.62 - 0.25 * t), r1, 1))
            if rnd.random() < second * (1.1 - t):
                for u, v in ((0.35, -q), (0.6, q)):
                    e = c[int(u * (len(c) - 1))]
                    d = c[int(u * (len(c) - 1)) + 1] - e
                    out.append((_curve(rnd, e, np.arctan2(d[0], d[1]) + v * 0.7, l * 0.42, 0.3, zig, 5), r1 * 1.3, r1 * 0.9, 2))
        s = -s
    return out


def bare(style, variant, buds=True):
    c = L.Canvas(N)
    for p, a, b, order in skeleton(style, variant):
        c.line(p, a, b, 1.0 - 0.1 * order)
        if buds:
            tip = p[-1]
            d = p[-1] - p[-2]
            d = d / np.hypot(*d)
            c.line([tip - d * b, tip + d * b * 5], b * 1.6, b * 0.8, 0.85)
    return c


def leafy(kind, variant, leaf_pictures):
    length, side, style, density, bunch = KINDS[kind]
    rnd = np.random.default_rng([11, variant, len(kind), ord(kind[0])])
    c = L.Canvas(N)
    sk = skeleton(style, variant)
    size = length / side
    sites = []
    for p, _, _, order in sk:
        seg = np.hypot(*np.diff(p, axis=0).T)
        total = seg.sum()
        n = max(2, int(round(total * side * density)))
        lo = 0.45 if order == 0 else 0.12
        s = 1
        for i in range(n):
            t = lo + (1 - lo) * (i + 0.6) / n
            t = 1 - (1 - t) * (1 - bunch * 0.75)
            k = min(t, 0.999) * (len(p) - 1)
            e = p[int(k)] + (p[int(k) + 1] - p[int(k)]) * (k % 1)
            d = p[int(k) + 1] - p[int(k)]
            a = np.arctan2(d[0], d[1])
            wide = 0.45 if style == "hanging" else 0.95
            sites.append((e, a + s * wide * rnd.uniform(0.6, 1.3) + rnd.normal(0, 0.12)))
            s = -s
        d = p[-1] - p[-2]
        sites.append((p[-1], np.arctan2(d[0], d[1]) + rnd.normal(0, 0.2)))
    order = rnd.permutation(len(sites))
    back = len(sites) // 3
    edge = 0.015
    for j, i in enumerate(order):
        if j == back:
            for p, a, b, o in sk:
                c.line(p, a, b, 0.95 - 0.1 * o)
        e, a = sites[i]
        z = j / len(sites)                                         # 0 behind .. 1 in front
        s = size * rnd.uniform(0.72, 1.12)
        for _ in range(6):                                         # nothing may be cut off by the edge of the cell
            tip = e + s * np.array([np.sin(a), np.cos(a)])
            if edge < tip[0] < 1 - edge and tip[1] < 1 - edge and tip[1] > 0.02:
                break
            s *= 0.82
        tilt = (rnd.normal(0, 0.45), np.clip(rnd.normal(0.25, 0.4), -0.9, 1.0))
        c.stamp(leaf_pictures[rnd.integers(len(leaf_pictures))], e, a, s, tilt, 0.70 + 0.38 * z + rnd.normal(0, 0.07), 0.30)
    return c


def needles(kind, variant):
    """Pine, spruce and arborvitae: needles are drawn as single lines."""
    rnd = np.random.default_rng([13, variant, len(kind)])
    c = L.Canvas(N)

    def lines(p, length, spread, step, width, bright, r):
        seg = np.hypot(*np.diff(p, axis=0).T)
        at = np.concatenate([[0], np.cumsum(seg)])
        for t in np.arange(0.04, at[-1], step):
            i = min(np.searchsorted(at, t) - 1, len(p) - 2)
            e = p[i] + (p[i + 1] - p[i]) * (t - at[i]) / seg[i]
            a = np.arctan2(*(p[i + 1] - p[i]))
            for s in (-1, 1):
                b = a + s * spread * rnd.uniform(0.35, 1.15)
                l = length * rnd.uniform(0.75, 1.1) * min(1.0, 0.55 + (at[-1] - t) / at[-1])
                q = e + l * np.array([np.sin(b), np.cos(b)])
                k = np.array([(e + q) / 2 + rnd.normal(0, 0.004, 2)])
                c.line(np.vstack([[e], k, [q]]), width, width * 0.5, bright * rnd.uniform(0.7, 1.15))

    if kind == "pine":
        shoots = [((0.5, 0.0), rnd.normal(0, 0.06), 0.72)] + [((0.5, y), s * rnd.uniform(0.65, 0.95), rnd.uniform(0.30, 0.42)) for y, s in ((0.14, -1), (0.18, 1), (0.36, -1), (0.42, 1))]
        for (p, a, l) in shoots:
            q = _curve(rnd, p, a, l, 0.5, 0.0)
            wood = c.wood.copy()
            c.line(q, 0.0055, 0.0035, 0.8)
            keep = c.wood.copy()
            lines(q, 0.185, 0.75, 0.0075, 0.0013, 0.85, 0)
            lines(q[-3:], 0.17, 0.42, 0.0045, 0.0013, 1.05, 0)
            c.wood = np.maximum(wood, keep) * (c.wood > 2) + 0
    elif kind == "spruce":
        main = _curve(rnd, (0.5, 0.0), 0.0, 0.93, 0.0, 0.0, 12)
        shoots = [(main, 0.006)]
        for i in range(11):
            t = 0.04 + 0.80 * i / 11
            e = main[int(t * 12)]
            for s in (-1, 1):
                q = _curve(rnd, e + (0, 0.03 * s), s * rnd.uniform(0.85, 1.05), 0.46 * (1 - 0.80 * t) * rnd.uniform(0.85, 1.1), 0.25, 0.0)
                shoots.append((q, 0.0035))
                for u in (0.4, 0.65):
                    f = q[int(u * 9)]
                    shoots.append((_curve(rnd, f, s * 0.35, 0.10 * (1.3 - t), 0.0, 0.0, 4), 0.0025))
        for q, r in shoots:
            c.line(q, r, r * 0.6, 0.8)
        for q, r in shoots:
            lines(q, 0.030, 0.95, 0.0055, 0.0016, 0.95, 0)
    elif kind == "thuja":
        def spray(p, a, l, r, depth):
            q = _curve(rnd, p, a, l, 0.25, 0.0, 6)
            c.line(q, r, r * 0.7, rnd.uniform(0.7, 1.1))
            if depth:
                m = 7 if depth > 1 else 5
                for i in range(m):
                    e = q[min(int((0.15 + 0.8 * i / m) * 6), 5)]
                    s = 1 if i % 2 else -1
                    spray(e, a + s * rnd.uniform(0.45, 0.75), l * 0.46 * (1.05 - 0.5 * i / m), r * 0.85, depth - 1)
        for x, a in ((0.5, 0.0), (0.5, -0.42), (0.5, 0.42), (0.5, -0.8), (0.5, 0.8)):
            spray((x, 0.02), a + rnd.normal(0, 0.05), 0.80 - 0.32 * abs(a), 0.0085, 3)
    c.wood[:] = 0
    return c


def far(stamp, wood_only, style, seed, count=15):
    """A branch made of near cells, seen from farther away."""
    rnd = np.random.default_rng([17, seed])
    c = L.Canvas(N)
    side = STYLES[style][7] * FAR
    stem = _curve(rnd, (0.5, 0.0), rnd.normal(0, 0.05), 0.72, 0.0, 0.006, 10)
    shoots = [(stem, 0.013 / side, 0.004 / side)]
    s = 1
    for i in range(7):
        t = 0.08 + 0.80 * i / 7
        e = stem[int(t * 10)]
        shoots.append((_curve(rnd, e, s * rnd.uniform(0.75, 1.05), 0.36 * (1 - 0.55 * t) * rnd.uniform(0.8, 1.1), 0.4, 0.01), 0.007 / side, 0.003 / side))
        s = -s
    for p, a, b in shoots:
        c.line(p, a, b, 0.9)
    size = 1 / FAR
    places = []
    for p, _, _ in shoots:
        for t in ((0.30, 0.62, 1.0) if len(p) > 10 else (0.55, 1.0)):
            i = min(int(t * (len(p) - 1)), len(p) - 2)
            d = p[i + 1] - p[i]
            places.append((p[i] + d * (1.0 if t == 1.0 else 0.0), np.arctan2(d[0], d[1])))
    for j, i in enumerate(rnd.permutation(len(places))):
        e, a = places[i]
        img, wood = stamp[rnd.integers(len(stamp))]
        k = size * rnd.uniform(0.8, 1.08)
        for _ in range(8):
            tip = e + k * np.array([np.sin(a), np.cos(a)])
            side_ = 0.42 * k
            if side_ < tip[0] < 1 - side_ and tip[1] < 0.985:
                break
            k *= 0.88
        c.stamp(img, e, a + rnd.normal(0, 0.2), k, (rnd.normal(0, 0.35), rnd.uniform(0, 0.7)), TINT + DEEP * (j / len(places) - 0.5), 0.22, wood)
    return c


def encode(canvas, size=CELL):
    """Canvas -> float picture [size, size, 4] in 0..1: brightness, normal x, normal y, coverage."""
    img, wood = canvas.small(size)
    a = img[..., 0]
    k = 1 / np.maximum(a, 1e-3)
    shade, nx, ny, w = img[..., 1] * k, img[..., 2] * k, img[..., 3] * k, wood * k
    leaf = LEAF_MIN + (1 - LEAF_MIN) * np.clip(shade, 0, 1.6) / 1.6
    bark = WOOD_MAX * np.clip(shade, 0, 1.2) / 1.2
    r = np.where(w > 0.5, bark, leaf)
    out = np.dstack([r, np.clip(nx, -1, 1) * 0.5 + 0.5, np.clip(ny, -1, 1) * 0.5 + 0.5, a])
    return bleed(out)


def bleed(img):
    """Give empty pixels the colour of the nearest painted ones, so that filtering brings in no dark or bright rims."""
    a = img[..., 3]
    solid = a > 0.35
    if not solid.any():
        raise ValueError("nothing was painted")
    from scipy.ndimage import distance_transform_edt
    at = distance_transform_edt(~solid, return_distances=False, return_indices=True)
    out = img[at[0], at[1]].copy()
    out[..., 3] = a
    return out


def layer(cells):
    """Three near cells and the far one -> [512, 512, 4]; row 0 is the top of the picture, cell A lower left, B lower right, C upper left."""
    a, b, c, f = cells
    return np.vstack([np.hstack([c, f]), np.hstack([a, b])])


def leaf_layer(kind):
    rnd = np.random.default_rng([19, len(kind), ord(kind[0]), ord(kind[-1])])
    if kind in KINDS:
        pics = [L.leaf(kind, rnd) for _ in range(4)]
        near = [leafy(kind, v, pics) for v in range(3)]
        style = KINDS[kind][2]
    else:
        near = [needles(kind, v) for v in range(3)]
        style = "medium"
    stamps = [(c.image(), c.wood) for c in near]
    if style == "hanging":
        f = far_hanging(stamps, 3)
    else:
        f = far(stamps, False, style, len(kind))
    return layer([encode(c) for c in near] + [encode(f)])


def bare_layer(style):
    near = [bare(style, v) for v in range(3)]
    stamps = [(c.image(), c.wood) for c in near]
    f = far_hanging(stamps, 3) if style == "hanging" else far(stamps, True, style, len(style))
    return layer([encode(c) for c in near] + [encode(f)])


def far_hanging(stamp, seed):
    """Curtain of long shoots: near cells one below the other."""
    rnd = np.random.default_rng([23, seed])
    c = L.Canvas(N)
    k = 1 / FAR
    for col in range(5):
        x = 0.21 + 0.145 * col
        for row in range(3 if col % 2 else 2):
            img, wood = stamp[rnd.integers(len(stamp))]
            c.stamp(img, (x + rnd.normal(0, 0.02), 0.01 + row * 0.27 + rnd.uniform(0, 0.05)), rnd.normal(0, 0.05), k * rnd.uniform(0.85, 0.98), (rnd.normal(0, 0.3), 0.0), 1.03 + DEEP * (rnd.random() - 0.5), 0.15, wood)
    return c
