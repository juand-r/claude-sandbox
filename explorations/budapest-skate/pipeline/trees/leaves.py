"""Paints the leaves of the trees by code: single leaves by species, then twigs with leaves, then small branches.

A picture has four planes: alpha, shade (brightness of the leaf, 1 = normal), and the x and y part of the normal.
Images are drawn four times larger than needed and scaled down, so that edges and thin twigs keep their true coverage.
"""
import cv2
import numpy as np

R = 512                                                            # size of the picture of one leaf
PLANES = 4                                                         # alpha, shade, nx, ny
PI = np.pi
INSET = 0.95                                                       # a leaf leaves a small margin free in its picture


def _grid(n=R):
    """Leaf space: x across -0.5..0.5, y along the leaf 0..1 (0 at the stalk, at the bottom of the picture)."""
    c = (np.arange(n) + 0.5) / n
    x, y = np.meshgrid(c - 0.5, 1 - c)
    return x.astype(np.float32), y.astype(np.float32)


def _poly(points, n=R):
    img = np.zeros((n, n), np.uint8)
    p = np.column_stack([(points[:, 0] * INSET + 0.5) * n, (0.5 - (points[:, 1] - 0.5) * INSET) * n])
    cv2.fillPoly(img, [np.round(p * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return img.astype(np.float32) / 255


def _lines(lines, width, n=R):
    img = np.zeros((n, n), np.uint8)
    for a in lines:
        p = np.column_stack([(a[:, 0] * INSET + 0.5) * n, (0.5 - (a[:, 1] - 0.5) * INSET) * n])
        cv2.polylines(img, [np.round(p * 16).astype(np.int32)], False, 255, max(1, int(round(width * n))), cv2.LINE_AA, 4)
    return img.astype(np.float32) / 255


def _noise(rnd, n, cells):
    a = rnd.random((cells + 3, cells + 3)).astype(np.float32)
    return cv2.resize(a, (n, n), interpolation=cv2.INTER_CUBIC)


def _finish(alpha, veins, fold, curl, rnd, vein_light=0.22):
    """Height of the blade (fold along the midrib, curl of the rim, sunken veins) -> normal; brightness from veins and blotches."""
    x, y = _grid()
    soft = cv2.GaussianBlur(veins, (0, 0), 3.0)
    h = -np.abs(x) * fold - curl * (y - 0.5) ** 2 + 0.02 * _noise(rnd, R, 5) - 0.006 * soft
    gy, gx = np.gradient(cv2.GaussianBlur(h, (0, 0), 2.0), 1.0 / R)
    shade = 1 + vein_light * np.clip(veins * 0.6 + soft * 0.6, 0, 1) + 0.16 * (_noise(rnd, R, 6) - 0.5) + 0.10 * (_noise(rnd, R, 24) - 0.5)
    rim = cv2.GaussianBlur(alpha, (0, 0), 7.0)
    shade *= 0.86 + 0.14 * np.clip(rim * 1.6 - 0.4, 0, 1)
    k = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    return np.dstack([alpha, shade, -gx * k, gy * k]).astype(np.float32)


# ---- outlines ----
def simple(rnd, width, peak=0.4, round_=0.9, tip=0.0, teeth=0, tooth=0.0, heart=0.0, lobes=0, lobe=0.0, veins=7, fold=0.35, curl=0.25, skew=0.0):
    """A leaf with one blade. width / length, place of the widest point, roundness, drawn-out tip, teeth, heart-shaped base, lobes (oak)."""
    t = np.linspace(0, 1, 420)
    k = np.log(0.5) / np.log(peak)
    w = np.sin(PI * t ** k) ** round_
    w *= 1 - tip * np.clip((t - 0.72) / 0.28, 0, 1) ** 0.6 * 0.75
    if lobes:
        w *= 1 - lobe * (0.5 - 0.5 * np.cos(2 * PI * lobes * t ** 0.9)) * np.clip(t * 4, 0, 1)
    saw = tooth * ((t * teeth) % 1.0) * np.clip(np.minimum(t * 8, (1 - t) * 8), 0, 1) if teeth else 0
    hw = 0.5 * width * (w + saw)
    y = t.copy()
    if heart:                                                      # the base reaches back beside the stalk
        y = np.where(t < 0.3, t - heart * np.sin(PI * np.clip(t / 0.3, 0, 1)) ** 1.0 * (1 - t / 0.3) * 1.6, t)
        y = (y - y.min()) / (1 - y.min())
    left = np.column_stack([-hw * (1 + skew), y])
    right = np.column_stack([hw * (1 - skew), y])
    alpha = _poly(np.vstack([left, right[::-1]]))
    lines = [np.array([[0, 0.0], [0, 0.97]])]
    for i in range(veins):
        y0 = 0.05 + 0.8 * i / veins
        for s in (-1, 1):
            q = np.linspace(0, 1, 9)
            lines.append(np.column_stack([s * 0.55 * width * q, y0 + (0.26 * q + 0.10 * q ** 2)]))
    v = np.maximum(_lines(lines[:1], 0.012), 0.75 * _lines(lines[1:], 0.006)) * alpha
    return _finish(alpha, v, fold, curl, rnd)


# Half outline of lobed leaves around the end of the stalk: (degrees from the tip, distance).
MAPLE = ((0, 1.0), (7, 0.80), (12, 0.86), (15, 0.66), (22, 0.55), (27, 0.47), (33, 0.62), (37, 0.80), (40, 0.74), (48, 0.96), (54, 0.76), (60, 0.82), (64, 0.62),
         (72, 0.49), (81, 0.55), (87, 0.68), (90, 0.61), (101, 0.72), (110, 0.52), (124, 0.42), (150, 0.31), (175, 0.20))
PLANE = ((0, 1.0), (9, 0.78), (13, 0.80), (18, 0.64), (26, 0.56), (32, 0.66), (36, 0.70), (39, 0.68), (47, 0.95), (56, 0.74), (60, 0.76), (67, 0.60),
         (76, 0.55), (83, 0.60), (87, 0.63), (91, 0.60), (102, 0.68), (113, 0.51), (134, 0.40), (160, 0.33), (176, 0.20))


def palmate(rnd, half, fold=0.3, curl=0.3):
    """Lobed like a maple or plane leaf: main veins leave the stalk like fingers."""
    cy, size = 0.27, 0.70
    h = np.array(half, float)
    r = h[:, 1] * (1 + rnd.normal(0, 0.03, len(h)))
    a = np.radians(np.concatenate([-h[::-1, 0], h[1:, 0]]))
    r = np.concatenate([r[::-1], h[1:, 1] * (1 + rnd.normal(0, 0.03, len(h) - 1))]) * size
    alpha = _poly(np.column_stack([np.sin(a) * r * 0.98, cy + np.cos(a) * r]))
    ang, ln = np.radians(np.array([0, -48, 48, -101, 101.0])), np.array([1, 0.93, 0.93, 0.66, 0.66]) * size
    main = [np.array([[0, cy], [np.sin(t) * l * 0.95, cy + np.cos(t) * l * 0.95]]) for t, l in zip(ang, ln)]
    side = []
    for m, t in zip(main, ang):
        for q in np.linspace(0.2, 0.85, 6):
            p = m[0] + (m[1] - m[0]) * q
            for s in (-1, 1):
                d = t + s * 0.75
                side.append(np.array([p, p + np.array([np.sin(d), np.cos(d)]) * 0.17 * (1.1 - q)]))
    stalk = _lines([np.array([[0, 0.02], [0, cy]])], 0.014)
    v = np.maximum(_lines(main, 0.011), 0.6 * _lines(side, 0.006)) * alpha
    return _finish(np.maximum(alpha, stalk), v, fold, curl, rnd)


class Canvas:
    """Pictures are laid over each other from back to front; what lies above throws a soft shade on what lies below."""

    def __init__(self, n):
        self.n = n
        self.a = np.zeros((n, n), np.float32)
        self.s = np.zeros((n, n), np.float32)
        self.x = np.zeros((n, n), np.float32)
        self.y = np.zeros((n, n), np.float32)
        self.wood = np.zeros((n, n), np.float32)

    def stamp(self, img, at, angle, size, tilt=(0.0, 0.0), bright=1.0, shadow=0.35, wood=None, pivot=(0.5, 1.0)):
        """at: place of the stalk (x 0..1, y 0..1 upwards); angle: direction of the leaf, radians from up, clockwise; size: share of the canvas."""
        n, m = self.n, img.shape[0]
        want = size * n
        while m > want * 2 and m > 16:
            img = cv2.resize(img, (m // 2, m // 2), interpolation=cv2.INTER_AREA)
            if wood is not None:
                wood = cv2.resize(wood, (m // 2, m // 2), interpolation=cv2.INTER_AREA)
            m //= 2
        k, c, s = want / m, np.cos(angle), np.sin(angle)
        fx, fy = np.cos(tilt[0]), np.cos(tilt[1])
        A = np.array([[c * fx, -s * fy], [s * fx, c * fy]]) * k    # picture axes: x right, y down
        o = np.array([at[0] * n, (1 - at[1]) * n]) - A @ np.array([pivot[0] * m, pivot[1] * m])
        M = np.column_stack([A, o])
        corners = (A @ np.array([[0, m, m, 0], [0, 0, m, m]])).T + o
        x0, y0 = np.floor(corners.min(0)).astype(int) - 2
        x1, y1 = np.ceil(corners.max(0)).astype(int) + 2
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, n), min(y1, n)
        if x1 <= x0 or y1 <= y0:
            return
        M[:, 2] -= (x0, y0)
        w = cv2.warpAffine(img, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
        a = w[..., 0]
        wd = cv2.warpAffine(wood, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR) if wood is not None else 0.0
        norm = 1 / np.maximum(a, 1e-3)
        sh, nx, ny = w[..., 1] * norm, w[..., 2] * norm, w[..., 3] * norm
        nz = np.sqrt(np.maximum(1 - nx ** 2 - ny ** 2, 0.05))
        tx, ty = tilt                                              # turn the normal with the leaf
        nx, nz = nx * np.cos(tx) + nz * np.sin(tx), nz * np.cos(tx) - nx * np.sin(tx)
        ny, nz = ny * np.cos(ty) + nz * np.sin(ty), nz * np.cos(ty) - ny * np.sin(ty)
        wx, wy = nx * c + ny * s, -nx * s + ny * c
        S = np.s_[y0:y1, x0:x1]
        if shadow:
            r = max(1.0, want * 0.05)
            dark = cv2.GaussianBlur(a, (0, 0), r)
            self.s[S] *= 1 - shadow * dark
        i = 1 - a
        self.s[S] = self.s[S] * i + sh * bright * a
        self.x[S] = self.x[S] * i + wx * a
        self.y[S] = self.y[S] * i + wy * a
        self.wood[S] = self.wood[S] * i + wd * a
        self.a[S] = self.a[S] * i + a

    def line(self, p, r0, r1, bright=1.0):
        """A twig: points in canvas coordinates 0..1, radius at both ends as a share of the canvas."""
        n, k = self.n, len(p) - 1
        for i in range(k):
            r = r0 + (r1 - r0) * (i + 0.5) / k
            w = max(1, int(round(2 * r * n)))
            q = [np.array([a[0] * n, (1 - a[1]) * n]) for a in (p[i], p[i + 1])]
            x0, y0 = np.maximum(np.floor(np.minimum(*q)).astype(int) - w - 2, 0)
            x1, y1 = np.minimum(np.ceil(np.maximum(*q)).astype(int) + w + 2, n)
            if x1 <= x0 or y1 <= y0:
                continue
            m = np.zeros((y1 - y0, x1 - x0), np.uint8)
            u, v = [tuple(int(z) for z in np.round((a - (x0, y0)) * 16)) for a in q]
            cv2.line(m, u, v, 255, w, cv2.LINE_AA, 4)
            S = np.s_[y0:y1, x0:x1]
            a = m.astype(np.float32) / 255 * min(1.0, 2 * r * n)   # a twig thinner than a pixel covers less
            d = np.array(p[i + 1]) - np.array(p[i])
            d = d / max(np.hypot(*d), 1e-6)
            jj, ii = np.mgrid[y0:y1, x0:x1]
            off = np.clip(((ii / n - p[i][0]) * d[1] - (1 - jj / n - p[i][1]) * d[0]) / max(r, 1e-6), -1, 1).astype(np.float32)
            j = 1 - a
            self.s[S] = self.s[S] * j + bright * a * (0.85 + 0.15 * off * d[1])
            self.x[S] = self.x[S] * j + off * d[1] * 0.9 * a
            self.y[S] = self.y[S] * j - off * d[0] * 0.9 * a
            self.wood[S] = self.wood[S] * j + a
            self.a[S] = self.a[S] * j + a

    def image(self):
        return np.dstack([self.a, self.s, self.x, self.y])

    def small(self, size):
        f = lambda v: cv2.resize(v, (size, size), interpolation=cv2.INTER_AREA)
        return f(self.image()), f(self.wood)


# ---- the leaf of each species: (picture, length in metres) ----
def compound(rnd, pairs, leaflet, ratio, droop=0.25, end=True, n=512):
    """Feather leaf: leaflets in pairs along a stalk."""
    c = Canvas(n)
    c.line([(0.5, 0.0), (0.5, 0.86)], 0.005, 0.003, 1.15)
    ys = np.linspace(0.24, 0.80, pairs)
    for i, y in enumerate(ys):
        size = ratio * (0.82 + 0.18 * np.sin(PI * (i + 1) / (pairs + 1)))
        for s in (-1, 1):
            c.stamp(leaflet, (0.5 + s * 0.004, y), s * (1.12 + rnd.normal(0, 0.07) - 0.25 * i / pairs), size, (rnd.normal(0, droop), rnd.normal(0, droop)), rnd.uniform(0.9, 1.1), 0.25)
    if end:
        c.stamp(leaflet, (0.5, 0.84), rnd.normal(0, 0.1), min(ratio, 0.2), (0, 0), 1.0, 0.2)
    c.wood[:] = 0
    return c.image()


def fan(rnd, leaflet, n=512):
    """Horse chestnut: seven leaflets like the fingers of a hand."""
    c = Canvas(n)
    c.line([(0.5, 0.0), (0.5, 0.33)], 0.007, 0.006, 1.1)
    for a, l in ((-1.95, 0.36), (1.95, 0.36), (-1.25, 0.50), (1.25, 0.50), (-0.62, 0.60), (0.62, 0.60), (0.0, 0.64)):
        c.stamp(leaflet, (0.5, 0.33), a + rnd.normal(0, 0.05), l, (rnd.normal(0, 0.15), rnd.uniform(0.0, 0.45)), rnd.uniform(0.92, 1.08), 0.3)
    c.wood[:] = 0
    return c.image()


def leaf(kind, rnd):
    if kind == "hackberry":
        return simple(rnd, 0.52, 0.34, 0.85, 0.55, 22, 0.10, 0.05, veins=6, skew=0.10)
    if kind == "lime":
        return simple(rnd, 0.92, 0.36, 0.72, 0.55, 30, 0.07, 0.16, veins=7, skew=0.06)
    if kind == "plane":
        return palmate(rnd, PLANE)
    if kind == "chestnut":
        return fan(rnd, simple(rnd, 0.40, 0.66, 1.0, 0.45, 26, 0.06, veins=12))
    if kind == "maple":
        return palmate(rnd, MAPLE)
    if kind == "ash":
        return compound(rnd, 5, simple(rnd, 0.36, 0.42, 1.0, 0.5, 18, 0.06), 0.34)
    if kind == "robinia":
        return compound(rnd, 8, simple(rnd, 0.50, 0.50, 0.75, 0.0, veins=4), 0.19)
    if kind == "poplar":
        return simple(rnd, 0.95, 0.30, 0.70, 0.75, 18, 0.07, veins=6, fold=0.2)
    if kind == "willow":
        return simple(rnd, 0.17, 0.42, 1.0, 0.8, 0, 0.0, veins=10, fold=0.5, curl=0.5)
    if kind == "oak":
        return simple(rnd, 0.62, 0.62, 0.75, 0.0, lobes=5, lobe=0.40, veins=6)
    if kind == "beech":
        return simple(rnd, 0.62, 0.46, 0.85, 0.30, 0, 0.0, veins=9, fold=0.3)
    if kind == "birch":
        return simple(rnd, 0.78, 0.30, 0.85, 0.6, 16, 0.14, veins=6)
    if kind == "small":
        return simple(rnd, 0.55, 0.52, 0.85, 0.35, 28, 0.06, veins=7)
    raise ValueError(kind)
