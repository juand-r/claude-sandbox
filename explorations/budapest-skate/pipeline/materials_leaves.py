"""Leaf atlas: single leaves and small twigs of the trees of Budapest, drawn from their outlines and veins.

The CC0 libraries have no scans of these species, so shapes are given here as half outlines (base at 0, 0, tip near 0, 1), mirrored with small deviations.
A leaf is made once in its own frame (outline, veins, bulges between the veins, colour), then turned, sized and laid on the atlas, one over the other.
"""
import cv2
import numpy as np

from materials_lib import blur, hexa, mix, noise, ramp, rough_noise, shrink

CELL, GRID, OVER = 256, 4, 3                                       # texels of a cell, cells along a side, oversampling while drawing
FRAME = 640                                                        # texels of the frame in which a single blade is made
SPAN = 1.5                                                         # width of that frame in leaf lengths; the base lies at the middle, a quarter of a length above the lower edge
ORDER = ("lime", "plane", "chestnut", "maple", "oak", "robinia", "pine")

# half outline; teeth along each side, their size; veins: angle of the side veins, number of pairs, or tips of the lobes; green; length of the stalk
SHAPES = {
    "lime": dict(edge=[(0, .03), (.09, -.05), (.26, -.06), (.42, .05), (.50, .24), (.48, .44), (.38, .62), (.23, .78), (.10, .90), (.03, .97), (0, 1.05)], smooth=True, teeth=(24, .016),
                 pairs=8, rise=.62, green="#4f7430", stalk=.38),
    "plane": dict(edge=[(0, 0), (.12, -.03), (.26, .01), (.40, -.03), (.41, .09), (.53, .14), (.51, .23), (.66, .37), (.52, .42), (.45, .49), (.32, .50), (.30, .60), (.36, .69), (.23, .74),
                        (.18, .85), (.08, .88), (0, 1.02)], smooth=False, teeth=(0, 0), lobes=[(.66, .37), (.40, -.03)], pairs=5, rise=.8, green="#5f7c3a", stalk=.42),
    "leaflet": dict(edge=[(0, 0), (.02, .06), (.06, .2), (.13, .42), (.19, .62), (.20, .74), (.155, .86), (.06, .94), (.02, .99), (0, 1.03)], smooth=True, teeth=(22, .010),
                    pairs=14, rise=.55, green="#446a2b", stalk=0),
    "maple": dict(edge=[(0, .03), (.07, -.035), (.18, -.06), (.32, -.09), (.48, -.06), (.41, .035), (.37, .105), (.49, .13), (.44, .21), (.55, .29), (.53, .37), (.71, .53), (.55, .51), (.46, .55),
                        (.36, .49), (.24, .46), (.23, .58), (.32, .69), (.20, .71), (.15, .80), (.06, .81), (0, 1.0)], smooth=False, teeth=(0, 0), lobes=[(.71, .53), (.48, -.06)], pairs=5, rise=.8,
                  green="#4b7630", stalk=.50),
    "oak": dict(edge=[(0, 0), (.05, -.015), (.085, .02), (.07, .09), (.13, .15), (.20, .21), (.15, .28), (.13, .32), (.22, .39), (.29, .46), (.22, .53), (.18, .56), (.27, .63), (.33, .71), (.25, .77),
                      (.20, .79), (.25, .85), (.24, .92), (.15, .95), (.09, 1.0), (0, 1.01)], smooth=True, teeth=(0, 0), pairs=6, rise=.75, green="#47682b", stalk=.06),
    "oval": dict(edge=[(0, 0), (.09, .04), (.19, .17), (.235, .42), (.21, .70), (.13, .92), (.05, .985), (0, .97)], smooth=True, teeth=(0, 0), pairs=8, rise=.6, green="#5b7f3c", stalk=.05),
}
STEM = hexa("#5b4a36")
DEEPER = np.array([0.64, 0.56, 0.76], np.float32)                  # takes the greens above, chosen on a screen, to what grown leaves return: about a tenth of the green light


def _curve(p, smooth, steps=14):
    """Points along a line through p, rounded (Catmull-Rom) or straight."""
    p = np.asarray(p, np.float32)
    if not smooth:
        return np.concatenate([np.linspace(a, b, steps, endpoint=False) for a, b in zip(p[:-1], p[1:])] + [p[-1:]])
    q = np.vstack([p[0], p, p[-1]])
    t = np.linspace(0, 1, steps, endpoint=False)[:, None]
    parts = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(q[:-3], q[1:-2], q[2:-1], q[3:])]
    return np.concatenate(parts + [p[-1:]])


def _half(shape, r):
    """One side of the outline with its teeth and small deviations."""
    c = _curve(np.asarray(shape["edge"]) * (1, 1) + np.concatenate([[(0, 0)], r.normal(0, 0.010, (len(shape["edge"]) - 2, 2)), [(0, 0)]]), shape["smooth"])
    count, size = shape["teeth"]
    if count:
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
        fine = np.linspace(0, s[-1], count * 8)
        c = np.stack([np.interp(fine, s, c[:, k]) for k in (0, 1)], 1)
        d = np.gradient(c, axis=0)
        out = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.hypot(*d.T), 1e-6)[:, None]
        saw = np.mod(fine / s[-1] * count, 1.0)                    # rises slowly, falls quickly: teeth that point to the tip
        c = c + out * (size * (saw - 0.4) * ramp(np.arange(len(c)), 4, 20) * ramp(len(c) - np.arange(len(c)), 1, 10))[:, None]
    return c


def _pixels(p):
    """Leaf frame -> texels (picture rows run down)."""
    p = np.asarray(p, np.float32)
    return np.stack([(p[:, 0] / SPAN + 0.5) * FRAME, FRAME - (p[:, 1] + 0.25) / SPAN * FRAME], 1)


def _lines(lines, n=FRAME):
    """Distance in texels to the nearest line."""
    a = np.full((n, n), 255, np.uint8)
    for p in lines:
        cv2.polylines(a, [np.int32(np.round(_pixels(p) * 16))], False, 0, 1, cv2.LINE_8, 4)
    return cv2.distanceTransform(a, cv2.DIST_L2, 5)


def blade(kind, seed):
    """Premultiplied colour, height in texels of the frame, mask of one leaf."""
    shape, r = SHAPES[kind], np.random.default_rng(seed)
    right, left = _half(shape, r), _half(shape, r) * (-1, 1)
    outline = np.concatenate([right, left[::-1]])
    mask = np.zeros((FRAME, FRAME), np.uint8)
    cv2.fillPoly(mask, [np.int32(np.round(_pixels(outline) * 16))], 255, cv2.LINE_AA, 4)
    mask = mask.astype(np.float32) / 255
    tip = shape["edge"][-1][1]
    main = [np.array([(0, -0.1), (0.004, 0.0), (0.0, tip)])]
    axes = [(np.zeros(2), np.array([0.0, tip]), shape["pairs"], 0.50)]
    for x, y in shape.get("lobes", []):
        for side in (1, -1):
            end = np.array([x * side, y], np.float32) * 0.97
            main.append(np.array([(0, 0.0), end * 0.5 + (0, 0.01), end]))
            axes.append((np.zeros(2), end, 3, 0.30))
    side_veins = []
    for a, b, count, reach in axes:
        d = b - a
        length = np.hypot(*d)
        d = d / length
        for k in range(count):
            t = (k + 0.6) / (count + 0.5)
            for side in (1, -1):
                w = np.array([d[1], -d[0]]) * side
                size = reach * length * (0.55 + 0.45 * np.sin(np.pi * min(t + 0.25, 1)))
                p0 = a + d * length * (t * 0.92 + 0.012 * side)
                rise = shape["rise"] * r.uniform(0.9, 1.1)
                side_veins.append(np.array([p0 + (w * s + d * rise * s * (0.75 + 0.45 * s)) * size for s in np.linspace(0, 1, 7)]))
    dm, ds = _lines(main), _lines(side_veins)
    grain, cloud = rough_noise(seed + 1, 40, 300, 0.2, n=FRAME), noise(seed + 2, 5, 5, FRAME)
    net = np.abs(rough_noise(seed + 3, 40, 110, 0.0, n=FRAME))     # the finest veins
    green = hexa(shape["green"]) * DEEPER
    c = green * np.exp(0.13 * cloud + 0.05 * grain + 0.05 * net)[..., None] * (0.86 + 0.20 * ramp(ds, 0, 16))[..., None]
    pale = mix(green, hexa("#c3cb8a") * DEEPER, 0.62)
    c = mix(c, pale, 0.42 * np.exp(-(ds / 1.9) ** 2))
    c = mix(c, pale, 0.85 * np.exp(-(dm / 2.9) ** 2))
    height = 5.0 * (1 - np.exp(-ds / 11)) + 7.0 * (1 - np.exp(-dm / 16)) + 7.0 * cloud + 0.35 * net
    return np.dstack([c * mask[..., None], mask]).astype(np.float32), height.astype(np.float32)


class Cell:
    """A square of the atlas at the drawing size.  Later leaves lie on earlier ones and shade them a little."""

    def __init__(self):
        n = self.n = CELL * OVER
        self.colour, self.normal, self.alpha = np.zeros((n, n, 3), np.float32), np.zeros((n, n, 2), np.float32), np.zeros((n, n), np.float32)

    def leaf(self, made, x, y, length, degrees, bright=1.0, squeeze=1.0, shade=0.45):
        """x, y: place of the base, y up, both 0..1 of the cell; length in cells; degrees: 0 = tip upwards, positive to the left; squeeze: seen from the side."""
        rgba, height = made
        n, a = self.n, np.radians(degrees)
        k = length * n * SPAN / FRAME
        across, up = np.array([np.cos(a), -np.sin(a)]) * k * squeeze, np.array([-np.sin(a), -np.cos(a)]) * k      # one texel of the frame, in texels of the cell
        base = _pixels([(0, 0)])[0]
        M = np.array([[across[0], -up[0], 0], [across[1], -up[1], 0]], np.float64)
        M[:, 2] = np.array([x * n, (1 - y) * n]) - M[:, :2] @ base
        warp = lambda q, mode=cv2.BORDER_CONSTANT: cv2.warpAffine(q, M, (n, n), flags=cv2.INTER_AREA if k < 0.5 else cv2.INTER_LINEAR, borderMode=mode)
        p, h = warp(rgba), warp(height, cv2.BORDER_REPLICATE) * k
        m = np.clip(p[..., 3], 0, 1)
        hs = blur(h, 1.0)
        gy, gx = np.gradient(hs)
        lean = 0.35 * np.sin(np.radians(degrees * 1.7 + 40 * bright))                            # every leaf hangs a little differently
        slope = np.dstack([-gx + 0.25 * lean, gy + 0.20])
        slope /= np.sqrt(1 + (slope ** 2).sum(-1, keepdims=True))
        dark = np.roll(blur(m, 0.012 * n), (int(0.010 * n), int(-0.006 * n)), (0, 1)) * shade * (1 - m)
        self.colour *= (1 - dark)[..., None]
        self.colour = self.colour * (1 - m[..., None]) + p[..., :3] * bright
        self.normal = self.normal * (1 - m[..., None]) + slope * m[..., None]
        self.alpha = self.alpha * (1 - m) + m

    def stick(self, points, first, last, colour=STEM):
        """A round twig through points (0..1, y up), thickness in cells at both ends."""
        c = _curve(points, True, 24) * (self.n, -self.n) + (0, self.n)
        wide = np.linspace(first, last, len(c)) * self.n / 2
        lo, hi = np.clip(np.floor(c.min(0) - wide.max() - 2), 0, self.n).astype(int), np.clip(np.ceil(c.max(0) + wide.max() + 2), 0, self.n).astype(int)
        if (hi <= lo).any():
            return
        box = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        y, x = np.mgrid[box].astype(np.float32)
        best = np.full(x.shape, 9.0, np.float32)                   # distance to the middle line in radii, and the way to it
        qx, qy, w = np.zeros_like(best), np.zeros_like(best), np.ones_like(best)
        for a, b, size in zip(c[:-1], c[1:], wide):
            d = b - a
            t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / max(d @ d, 1e-6), 0, 1)
            px, py = x - a[0] - t * d[0], y - a[1] - t * d[1]
            r = np.hypot(px, py) / size
            near = r < best
            best[near], qx[near], qy[near], w[near] = r[near], px[near], py[near], size
        m = np.clip((1 - best) * w + 0.5, 0, 1)[..., None]
        round_ = np.sqrt(np.clip(1 - best ** 2, 0, 1))
        self.colour[box] = mix(self.colour[box], colour * (0.75 + 0.25 * round_)[..., None], m)
        self.normal[box] = mix(self.normal[box], np.dstack([qx, -qy]) / w[..., None] * 0.85, m)
        self.alpha[box] = np.maximum(self.alpha[box], m[..., 0])

    def leaf_on_stalk(self, made, kind, p, size, degrees, **look):
        """A leaf whose stalk starts at p."""
        a = np.radians(degrees + 90)
        q = np.asarray(p) + SHAPES[kind]["stalk"] * size * np.array([np.cos(a), np.sin(a)])
        self.stick([p, (p + q) / 2 + (0, 0.02 * size), q], 0.022 * size ** 0.5, 0.016 * size ** 0.5, hexa("#8a8f55") * DEEPER)
        self.leaf(made, *q, size, degrees, **look)


def _many(kind, seed, count=4):
    return [blade(kind, seed + 10 * k) for k in range(count)]


def _fan(cell, made, r, x, y, size, degrees):
    """Leaf of a horse chestnut: seven leaflets from one point."""
    for a, s in ((112, .52), (-112, .52), (73, .78), (-73, .78), (37, .94), (-37, .94), (0, 1.0)):
        cell.leaf(made[r.integers(len(made))], x, y, size * s, degrees + a + r.normal(0, 4), np.exp(r.normal(0, .09)), r.uniform(.86, 1), 0.3)


def _feather(cell, made, r, x, y, size, degrees, pairs=7):
    """Leaf of a robinia: pairs of leaflets along a stalk, one at the end.  size: length of the whole."""
    a = np.radians(degrees + 90)
    d = np.array([np.cos(a), np.sin(a)])
    w = np.array([-d[1], d[0]])
    bend = r.normal(0, 0.10)
    at = lambda t: np.array([x, y]) + size * (d * t + w * bend * t * t)
    cell.stick([at(0), at(.4), at(.8)], .010 * size / .8, .005 * size / .8, hexa("#6d7b45") * DEEPER)
    for k in range(pairs):
        t = .16 + .62 * k / (pairs - 1)
        for side in (1, -1):
            p = at(t + .012 * side)
            cell.leaf(made[r.integers(len(made))], *p, size * .245 * (1 - .25 * abs(k / (pairs - 1) - .45)), degrees + np.degrees(2 * bend * t) + side * r.uniform(58, 74), np.exp(r.normal(0, .10)), r.uniform(.80, 1), .25)
    cell.leaf(made[0], *at(.80), size * .22, degrees + np.degrees(2 * bend), 1.0, 1.0, .25)


def _needles(cell, r, points, count, length):
    """Pairs of pine needles around a shoot."""
    c = _curve(points, True, 40)
    for k in range(count):
        t = k / count
        i = min(int(t * (len(c) - 2)), len(c) - 2)
        d = c[i + 1] - c[i]
        a = np.arctan2(d[1], d[0]) + (1 if k % 2 else -1) * r.uniform(.25, .95) * (1 - .55 * t)
        size = length * r.uniform(.8, 1.1)
        colour = mix(hexa("#3d5a30"), hexa("#71874a"), r.random()) * DEEPER * np.exp(r.normal(0, .12))
        for off in (-.035, .035):
            e = c[i] + size * np.array([np.cos(a + off), np.sin(a + off)])
            m = c[i] + size * .5 * np.array([np.cos(a + off * 2.5), np.sin(a + off * 2.5)])
            cell.stick([c[i], m, e], .0085, .0045, colour)


def single(kind, seed):
    cell, r = Cell(), np.random.default_rng(seed)
    if kind == "chestnut":
        cell.stick([(.5, .03), (.505, .2), (.5, .36)], .014, .012, hexa("#7d8a4f") * DEEPER)
        _fan(cell, _many("leaflet", seed), r, .5, .36, .59, 0)
    elif kind == "robinia":
        cell.stick([(.5, .02), (.5, .06), (.5, .10)], .014, .012, hexa("#6d7b45") * DEEPER)
        _feather(cell, _many("oval", seed), r, .5, .03, .93, 0)
    elif kind == "pine":
        _needles(cell, r, [(.5, .04), (.5, .12), (.5, .22)], 14, .74)
        cell.stick([(.5, .02), (.5, .12), (.5, .22)], .030, .018)
    else:
        stalk = SHAPES[kind]["stalk"]
        size = min(.94 / (1.05 + stalk), .94 / (2 * max(p[0] for p in SHAPES[kind]["edge"])))
        cell.leaf_on_stalk(blade(kind, seed), kind, np.array([.5, .02]), size, 0)
    return cell


def twig(kind, seed):
    """A shoot of this year with its leaves: in turn on both sides, or in pairs (maple, horse chestnut)."""
    cell, r = Cell(), np.random.default_rng(seed)
    shoot = [(.47, .0), (.50, .2), (.48, .4), (.51, .60)]
    along = _curve(shoot, True, 40)
    at = lambda t: along[int(t * (len(along) - 1))]
    if kind == "pine":
        _needles(cell, r, [(.47, .0), (.50, .25), (.49, .5), (.52, .70)], 95, .27)
        cell.stick([(.47, .0), (.50, .25), (.49, .5), (.52, .70)], .026, .012)
        return cell
    cell.stick(shoot, .022, .009)
    if kind == "bare":
        for t, side in ((.18, 1), (.34, -1), (.5, 1), (.66, -1), (.82, 1)):
            p = at(t)
            q = p + (side * .15 * (1.2 - t), .20 * (1.2 - t))
            cell.stick([p, (p + q) / 2 + (side * .015, 0), q], .010, .005)
            cell.stick([q, q + (side * .004, .012), q + (side * .006, .024)], .013, .005, hexa("#6e4a34"))
        cell.stick([along[-1], along[-1] + (.002, .012), along[-1] + (.003, .03)], .017, .006, hexa("#6e4a34"))
        return cell
    if kind == "chestnut":
        made = _many("leaflet", seed)
        for t, turn, size in ((.42, 62, .33), (.42, -62, .33), (1, 0, .36)):
            p = at(t)
            a = np.radians(turn + 90)
            q = p + .12 * np.array([np.cos(a), np.sin(a)]) if turn else p + (0, -.05)
            cell.stick([p, (p + q) / 2 + (0, .006), q], .009, .007, hexa("#7d8a4f") * DEEPER)
            _fan(cell, made, r, *q, size, turn * .7)
        return cell
    if kind == "robinia":
        made = _many("oval", seed)
        for t, turn, size in ((.24, 66, .46), (.40, -62, .48), (.58, 50, .48), (.76, -42, .44), (1, 8, .38)):
            _feather(cell, made, r, *at(t), size, turn, 6)
        return cell
    made = _many(kind, seed)
    size = {"lime": .31, "plane": .30, "maple": .30, "oak": .35}[kind]
    if kind == "maple":
        spots = [(.42, 74, .95), (.42, -74, .95), (.74, 54, .95), (.74, -54, .95), (1, 24, .75), (1, -24, .75), (1, 0, .88)]
    else:
        spots = [(.34, 76, 1), (.47, -74, 1.05), (.60, 64, 1.05), (.72, -60, 1), (.84, 46, .95), (.94, -34, .85), (1, 5, .85)]
    for t, turn, k in spots:
        cell.leaf_on_stalk(made[r.integers(len(made))], kind, at(t), size * k, turn + r.normal(0, 7), bright=np.exp(r.normal(0, .12)), squeeze=r.uniform(.72, 1))
    return cell


def atlas(seed=501):
    """Colour (linear) [1024, 1024, 3], alpha, normal x, y (y up).  Rows from the top: seven single leaves, a bare twig; then seven twigs with leaves; one cell is empty."""
    cells = [single(k, seed + 31 * i) for i, k in enumerate(ORDER)] + [twig("bare", seed + 300)] + [twig(k, seed + 400 + 31 * i) for i, k in enumerate(ORDER)] + [Cell()]
    side = CELL * GRID
    colour, alpha, normal = np.zeros((side, side, 3), np.float32), np.zeros((side, side), np.float32), np.zeros((side, side, 2), np.float32)
    for i, c in enumerate(cells):
        box = np.s_[i // GRID * CELL:(i // GRID + 1) * CELL, i % GRID * CELL:(i % GRID + 1) * CELL]
        a = shrink(c.alpha, CELL)
        w = np.maximum(a, 1e-4)[..., None]
        frame = np.zeros_like(a)
        frame[2:-2, 2:-2] = 1                                      # an empty rim, so that neighbours do not mix in smaller mipmaps
        colour[box], normal[box], alpha[box] = shrink(c.colour * c.alpha[..., None], CELL) / w, shrink(c.normal * c.alpha[..., None], CELL) / w, a * frame
    solid = (alpha > 0.5).astype(np.float32)
    for wide in (2, 5, 14, 40):                                    # colour of the leaves spreads into the empty space: no dark seams at the edges
        k = blur(solid, wide)
        spread = blur(colour * solid[..., None], wide) / np.maximum(k, 1e-3)[..., None]
        fill = (solid < 0.5) & (k > 0.02)
        colour[fill], solid[fill] = spread[fill], 1.0
    colour[solid < 0.5] = hexa(SHAPES["lime"]["green"]) * DEEPER
    return np.clip(colour, 0, 1), np.clip(alpha, 0, 1), normal
