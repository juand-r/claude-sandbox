"""Where can the skater go, and which upright surfaces does he meet there?  Shared by kit/solids.py, which makes the collision meshes, and by tests/landmark_solids.py, which checks them.

    r = Reach(streets, seen)               # triangles [n, 3, 3] of the city's ground and of a model, both in the frame of the kit (z up, metres)
    p, k = r.near(triangles)               # points on the steep ones of the triangles that are not far from a floor, numbers of their triangles
    r.beside(p, 0.25, 1.6)                 # numbers of those that stand between 0.25 and 1.6 m above a floor beside them
    r.alone(p, q, 0.35, 0.25, 1.6)         # numbers of those of them that have no point q within 0.35 m

Floors are the streets and the level surfaces of the model.  A floor counts when it hangs together with the streets round the model: steps and jumps of up to 1.8 m (the highest
jump, docs/SKATING.md), through openings at least 1.7 m high and not blocked by a wall higher than a jump.  Only numpy is needed.
"""
import math

import numpy as np

JUMP, HEAD, OPENING = 1.8, 1.7, 1.4                                # metres: highest step, lowest passage, lowest opening above a step
CELL, SLOT = 0.25, 0.15                                            # metres: grid of the floors, steps of height
PER = 48                                                           # sample points for each square metre
LEVEL = 0.7                                                        # share of the upward direction in the normal of a floor: up to 45 degrees
BROAD = 0.2                                                        # metres: a level triangle narrower than this is the top of a rail or a joint, not a floor
BIN = 2.0                                                          # metres: squares by which over() finds points and triangles that belong together
UPPER = 10.0                                                       # metres above the highest street beside the model: floors higher than this are left out
MARGIN = 6.0                                                       # metres of street round the model


# ---- floors ----------------------------------------------------------------------------------------------------------------------------------
def upright(t):
    """Share of the upward direction in the normal of each triangle, 0 for a wall."""
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    return n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)


class Grid:
    def __init__(self, lo, hi):
        self.lo = lo
        self.nx, self.ny = (np.ceil((hi - lo) / CELL).astype(int) + 1).tolist()

    def cell(self, xy):
        i = np.floor((xy - self.lo) / CELL).astype(np.int64)
        return np.where(((i >= 0) & (i < (self.nx, self.ny))).all(1), i[:, 0] * self.ny + i[:, 1], -1)

    def cover(self, t):
        """Heights of the triangles above the middle of each cell -> cell, height."""
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        i0 = np.clip(np.ceil((t[:, :, :2].min(1) - self.lo) / CELL - 0.5).astype(int), 0, (self.nx, self.ny))
        i1 = np.clip(np.floor((t[:, :, :2].max(1) - self.lo) / CELL - 0.5).astype(int) + 1, 0, (self.nx, self.ny))
        n = np.maximum(i1 - i0, 0)
        many = n[:, 0] * n[:, 1]
        cells, heights = [], []
        u, v = b - a, c - a
        d = u[:, 0] * v[:, 1] - v[:, 0] * u[:, 1]
        order = np.flatnonzero((many > 0) & (np.abs(d) > 1e-12))
        e = np.where(np.abs(d) > 1e-12, d, 1)
        sx, sy, wx, wy = v[:, 1] / e, -v[:, 0] / e, -u[:, 1] / e, u[:, 0] / e                                  # a point is a + s u + w v, seen from above
        s0, w0 = ((self.lo[0] + CELL / 2 - a[:, 0]) * x + (self.lo[1] + CELL / 2 - a[:, 1]) * y for x, y in ((sx, sy), (wx, wy)))
        for part in np.array_split(order, max(1, int(many.sum() // 4_000_000))):
            k = np.repeat(part, many[part])
            r = np.arange(len(k)) - np.repeat(np.cumsum(many[part]) - many[part], many[part])
            ix, iy = np.divmod(r, n[k, 1])
            ix, iy = ix + i0[k, 0], iy + i0[k, 1]
            s, w = s0[k] + CELL * (ix * sx[k] + iy * sy[k]), w0[k] + CELL * (ix * wx[k] + iy * wy[k])
            ok = np.flatnonzero((s >= -1e-6) & (w >= -1e-6) & (s + w <= 1 + 1e-6))
            k = k[ok]
            cells.append(ix[ok] * self.ny + iy[ok])
            heights.append(a[k, 2] + s[ok] * u[k, 2] + w[ok] * v[k, 2])
        return (np.concatenate(cells), np.concatenate(heights)) if cells else (np.zeros(0, np.int64), np.zeros(0))


class Floors:
    """Heights of the floors in each cell, sorted by cell and height; surfaces less than 0.3 m apart are one floor (the higher one)."""

    def __init__(self, grid, cell, z, start):
        o = np.lexsort((z, cell))
        cell, z, start = cell[o], z[o], start[o]
        last = np.ones(len(cell), bool)
        last[:-1] = (cell[1:] != cell[:-1]) | (z[1:] - z[:-1] > 0.3)
        group = np.concatenate([[0], np.cumsum(last)[:-1]]) if len(cell) else np.zeros(0, int)
        self.grid, self.cell, self.z = grid, cell[last], z[last]
        self.start = np.bincount(group, start, len(self.cell)) > 0 if len(cell) else start
        self.first = np.searchsorted(self.cell, np.arange(grid.nx * grid.ny + 1))

    def above(self, cell, z, lo, hi):
        """For points: is there a floor of theirs between lo and hi below them? -> number of the point, number of the floor, for each such pair"""
        ok = np.flatnonzero(cell >= 0)
        n = self.first[cell[ok] + 1] - self.first[cell[ok]]
        k = np.repeat(ok, n)
        f = np.repeat(self.first[cell[ok]], n) + np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n)
        d = z[k] - self.z[f]
        ok = (d >= lo) & (d <= hi)
        return k[ok], f[ok]

    def reach(self, blocked, jump):
        """Floors that hang together with the streets at the border by steps of up to `jump` metres."""
        g, n = self.grid, len(self.cell)
        ix, iy = self.cell // g.ny, self.cell % g.ny
        free = np.flatnonzero(~blocked)
        roof = np.append(np.where(self.cell[1:] == self.cell[:-1], self.z[1:], np.inf), np.inf)               # the next floor above in the same cell
        pairs = []
        for dx, dy in ((1, 0), (0, 1)):
            to = np.where((ix[free] + dx < g.nx) & (iy[free] + dy < g.ny), self.cell[free] + dx * g.ny + dy, -1)
            k, f = self.above(to, self.z[free], -jump, jump)
            low, high = np.where(self.z[free[k]] < self.z[f], free[k], f), np.maximum(self.z[free[k]], self.z[f])
            ok = ~blocked[f] & (roof[low] - high > OPENING)                                                  # nobody drops through the floor beside him to the one below
            pairs.append(np.column_stack([free[k[ok]], f[ok]]))
        e, label = np.concatenate(pairs), np.arange(n)
        while len(e):                                              # every group takes the smallest number that it touches
            a, b = label[e[:, 0]], label[e[:, 1]]
            low = np.minimum(a, b)
            np.minimum.at(label, a, low)
            np.minimum.at(label, b, low)
            while (label != label[label]).any():
                label = label[label]
            e = e[label[e[:, 0]] != label[e[:, 1]]]
        edge = (ix < 4) | (iy < 4) | (ix >= g.nx - 5) | (iy >= g.ny - 5)
        good = np.zeros(n, bool)
        good[label[edge & self.start & ~blocked]] = True
        return good[label] & ~blocked

    def range(self):
        """Lowest and highest floor of the cells within half a metre of each cell."""
        g = self.grid
        lo, hi = np.full((g.nx, g.ny), np.inf), np.full((g.nx, g.ny), -np.inf)
        some = self.first[1:] > self.first[:-1]
        lo.reshape(-1)[some], hi.reshape(-1)[some] = self.z[self.first[:-1][some]], self.z[self.first[1:][some] - 1]
        for a, least in ((lo, np.minimum), (hi, np.maximum)):
            for _ in range(2):
                b = a.copy()
                least(a[1:], b[:-1], out=a[1:]); least(a[:-1], b[1:], out=a[:-1])
                b = a.copy()
                least(a[:, 1:], b[:, :-1], out=a[:, 1:]); least(a[:, :-1], b[:, 1:], out=a[:, :-1])
        return lo.reshape(-1), hi.reshape(-1)


# ---- walls -----------------------------------------------------------------------------------------------------------------------------------
def sample(t, rng):
    """Points spread over the triangles -> points, number of the triangle"""
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
    n = np.floor(np.cumsum(area * PER) + rng.random()).astype(int)
    k = np.repeat(np.arange(len(t)), np.diff(np.concatenate([[0], n])))
    r = rng.random((len(k), 2))
    r = np.where((r.sum(1) > 1)[:, None], 1 - r, r)
    return t[k, 0] + r[:, :1] * (t[k, 1] - t[k, 0]) + r[:, 1:] * (t[k, 2] - t[k, 0]), k


def tall(grid, p, least):
    """Points that belong to an upright piece at least `least` metres high (gaps of one step of height do not count)."""
    slot = np.floor(p[:, 2] / SLOT).astype(np.int64)
    if not len(p):
        return np.zeros(0, bool)
    low, many = slot.min(), int(np.ptp(slot)) + 1
    key, inv = np.unique(grid.cell(p[:, :2]) * many + slot - low, return_inverse=True)
    key = np.column_stack([key // many, key % many])
    new = np.concatenate([[True], (key[1:, 0] != key[:-1, 0]) | (key[1:, 1] - key[:-1, 1] > 2)])
    run = np.cumsum(new) - 1
    first = np.flatnonzero(new)
    last = np.concatenate([first[1:] - 1, [len(key) - 1]])
    return (key[last, 1] - key[first, 1] + 1 >= math.ceil(least / SLOT))[run][inv.reshape(-1)]


FINE, TABLE = 3.5, 23                                              # radius in cells within which missing() looks; bits of the table for a quick look
BALL = [(i, j, k) for i in range(-3, 4) for j in range(-3, 4) for k in range(-3, 4) if i * i + j * j + k * k <= FINE ** 2]
BALL.sort(key=lambda q: q[0] ** 2 + q[1] ** 2 + q[2] ** 2)


def missing(p, of, near):
    """Quick look: which of the points p have no point of `of` within `near` metres?  Finds all of these, and some that have one farther than a third of `near`; apart() is exact."""
    if not len(p) or not len(of):
        return np.ones(len(p), bool)
    cell, size = near / (FINE + 3 ** 0.5), np.array([1 << 18, 1 << 18, 1 << 14])
    lo = np.floor(p.min(0) / cell).astype(np.int64) - 8
    code = lambda q: (q[:, 0] * size[1] + q[:, 1]) * size[2] + q[:, 2]
    v, w = np.floor(of / cell).astype(np.int64) - lo, np.floor(p / cell).astype(np.int64) - lo
    if (w >= size - 8).any():
        raise ValueError("missing: the model is too large for the grid")
    have = np.unique(code(v[((v >= 0) & (v < size)).all(1)]))
    base, inv = np.unique(code(w), return_inverse=True)
    short = lambda c: (c.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(64 - TABLE)
    table = np.zeros(1 << TABLE, bool)                             # a quick look first: most cells are not in `have`
    table[short(have)] = True
    gone = np.arange(len(base))
    for o in BALL if len(have) else []:
        want = base[gone] + (o[0] * int(size[1]) + o[1]) * int(size[2]) + o[2]
        maybe = np.flatnonzero(table[short(want)])
        there = np.zeros(len(gone), bool)
        there[maybe] = have[np.minimum(np.searchsorted(have, want[maybe]), len(have) - 1)] == want[maybe]
        gone = gone[~there]
    out = np.zeros(len(base), bool)
    out[gone] = True
    return out[inv.reshape(-1)]


def apart(p, of, near):
    """Which of the points p have no point of `of` within `near` metres.  Exact, for what missing() has found."""
    if not len(p) or not len(of):
        return np.ones(len(p), bool)
    lo = p.min(0) - 2 * near
    size = np.ceil((p.max(0) + 2 * near - lo) / near).astype(np.int64) + 1
    code = lambda c: (c[:, 0] * size[1] + c[:, 1]) * size[2] + c[:, 2]
    of = of[((of > lo) & (of < p.max(0) + 2 * near)).all(1)]
    v = code(np.floor((of - lo) / near).astype(np.int64))
    order = np.argsort(v)
    v, of, c, gone = v[order], of[order], np.floor((p - lo) / near).astype(np.int64), np.arange(len(p))
    for step in sorted(np.ndindex(3, 3, 3), key=lambda o: sum((i - 1) ** 2 for i in o)):
        want = code(c[gone] + step - 1)
        first, last = np.searchsorted(v, want), np.searchsorted(v, want, side="right")
        n = last - first
        k = np.repeat(np.arange(len(gone)), n)
        j = np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n) + np.repeat(first, n)
        there = np.zeros(len(gone), bool)
        there[k[((p[gone[k]] - of[j]) ** 2).sum(1) < near ** 2]] = True
        gone = gone[~there]
    out = np.zeros(len(p), bool)
    out[gone] = True
    return out


def width(t):
    """The smallest height of each triangle: how broad it is at its broadest."""
    e = t[:, [1, 2, 0]] - t
    return np.linalg.norm(np.cross(e[:, 0], e[:, 1]), axis=1) / np.maximum(np.linalg.norm(e, axis=2).max(1), 1e-9)


def over(p, t, side):
    """Pairs of points p and triangles t that lie less than `side` metres from each other, seen from above -> numbers of the points, numbers of the triangles"""
    lo = p.min(0)[:2]
    nx, ny = np.floor((p.max(0)[:2] - lo) / BIN).astype(int) + 1
    spread = lambda n: (k := np.repeat(np.arange(len(n)), n), np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n))    # n[i] times i, and 0, 1, ... n[i] - 1
    at = np.floor((p[:, :2] - lo) / BIN).astype(int) @ [ny, 1]
    order, many = np.argsort(at), np.bincount(at, minlength=nx * ny)
    first = np.cumsum(many) - many
    i0 = np.clip(np.floor((t[:, :, :2].min(1) - side - lo) / BIN).astype(int), 0, (nx, ny))
    n = np.maximum(np.clip(np.floor((t[:, :, :2].max(1) + side - lo) / BIN).astype(int) + 1, 0, (nx, ny)) - i0, 0)
    k, j = spread(n[:, 0] * n[:, 1])                               # triangle, bin
    c = (i0[k, 0] + j // np.maximum(n[k, 1], 1)) * ny + i0[k, 1] + j % np.maximum(n[k, 1], 1)
    k, c = k[many[c] > 0], c[many[c] > 0]
    r, j = spread(many[c])
    i, k = order[first[c[r]] + j], k[r]                            # point, triangle
    q, inside, near = t[k][:, :, :2] - p[i, None, :2], np.ones(len(i), bool), np.zeros(len(i), bool)
    turn = np.sign((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]))
    for a, b in ((q[:, 0], q[:, 1]), (q[:, 1], q[:, 2]), (q[:, 2], q[:, 0])):
        d = b - a
        inside &= (a[:, 0] * d[:, 1] - a[:, 1] * d[:, 0]) * turn >= 0
        u = np.clip(-(a * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0, 1)[:, None]
        near |= ((a + u * d) ** 2).sum(1) < side ** 2
    ok = inside | near
    return i[ok], k[ok]


class Reach:
    def __init__(self, streets, seen, rough=0.0):
        """streets, seen: triangles [n, 3, 3] of the ground of the city and of everything that one sees of the model; rough: metres by which the ground may lie higher or lower in the game"""
        self.seen, self.rough, self.rng = seen, rough, np.random.default_rng(1)
        lo, hi = seen.reshape(-1, 3).min(0)[:2] - MARGIN, seen.reshape(-1, 3).max(0)[:2] + MARGIN
        self.grid = Grid(lo, hi)
        streets, up = streets[upright(streets) > 0.5], upright(seen)
        c0, z0 = self.grid.cover(streets)
        if not len(c0):
            raise ValueError("no street round the model")
        c1, z1 = self.grid.cover(seen[(up > LEVEL) & (seen[:, :, 2].min(1) < z0.max() + UPPER)])
        self.floors = f = Floors(self.grid, np.concatenate([c0, c1]), np.concatenate([z0, z1]), np.concatenate([np.ones(len(c0), bool), np.zeros(len(c1), bool)]))
        self.range = f.range()
        self.wall, self.of = self.near(seen)
        # a floor is blocked where something stands on it that is higher than a jump, or where one cannot stand upright
        keep = f.reach(self._blocked(), JUMP + rough)
        f.cell, f.z, f.start = f.cell[keep], f.z[keep], f.start[keep]
        f.first = np.searchsorted(f.cell, np.arange(self.grid.nx * self.grid.ny + 1))
        self.range = f.range()
        close = self._close(self.wall)
        self.wall, self.of = self.wall[close], self.of[close]       # points on the steep surfaces of `seen`, numbers of their triangles

    def near(self, t):
        """Points on the steep ones of the triangles t that are not far from a floor -> points, numbers of their triangles"""
        steep = np.flatnonzero((np.abs(upright(t)) < LEVEL) & (t[:, :, 2].min(1) < self.floors.z.max() + 2 * JUMP) & (t[:, :, 2].max(1) > self.floors.z.min()))
        p, k = sample(t[steep], self.rng)
        ok = np.flatnonzero(self._close(p))
        return p[ok], steep[k[ok]]

    def lying(self, t, high):
        """Points on those of the triangles t that are floors which can be reached (within `high` metres above or below one in the same cell) -> points, numbers of their triangles"""
        flat = np.flatnonzero((upright(t) > LEVEL) & (width(t) > BROAD))
        p, k = sample(t[flat], self.rng)
        on = np.unique(self.floors.above(self.grid.cell(p[:, :2]), p[:, 2], -high, high)[0])
        return p[on], flat[k[on]]

    def beside(self, p, lo, hi):
        """Numbers of the points that stand between lo and hi above a floor beside them (in a neighbouring cell; what is farther may lie hidden behind a wall)."""
        g, rest = self.grid, np.arange(len(p))
        cell = g.cell(p[:, :2])
        ix, iy, found = cell // g.ny, cell % g.ny, []
        for dx, dy in sorted(((i, j) for i in range(-1, 2) for j in range(-1, 2)), key=lambda q: q[0] ** 2 + q[1] ** 2):
            jx, jy = ix[rest] + dx, iy[rest] + dy
            k, e = self.floors.above(np.where((jx >= 0) & (jx < g.nx) & (jy >= 0) & (jy < g.ny), jx * g.ny + jy, -1), p[rest, 2], lo - self.rough, hi + self.rough)
            up, near = p[rest[k], 2] - self.floors.z[e], np.zeros(len(rest), bool)
            near[k[self.floors.start[e] | (up >= lo) & (up <= hi)]] = True
            found.append(rest[near])
            rest = rest[~near]
        return np.sort(np.concatenate(found))

    def alone(self, p, of, near, lo, hi):
        """Numbers of the points p between lo and hi above a floor beside them that have no point of `of` within `near` metres."""
        i = np.flatnonzero(missing(p, of, near))
        i = i[self.beside(p[i], lo, hi)]
        return i[apart(p[i], of, near)]

    def carried(self, p, t, side, high):
        """Which of the points p have one of the level triangles t within `side` metres beside them (seen from above) and `high` metres above or below them?"""
        t = t[np.abs(upright(t)) > LEVEL]
        cell, z = self.grid.cover(t)
        out = np.zeros(len(p), bool)
        out[Floors(self.grid, cell, z, np.zeros(len(cell), bool)).above(self.grid.cell(p[:, :2]), p[:, 2], -high, high)[0]] = True      # a quick look: most have one in the middle of their cell
        rest = np.flatnonzero(~out)
        if len(rest):
            i, k = over(p[rest], t, side)
            n = np.cross(t[k, 1] - t[k, 0], t[k, 2] - t[k, 0])
            z = t[k, 0, 2] - ((p[rest[i], :2] - t[k, 0, :2]) * n[:, :2]).sum(1) / n[:, 2]
            out[rest[i[np.abs(p[rest[i], 2] - z) < high]]] = True
        return out

    def _close(self, p):
        c = self.grid.cell(p[:, :2])
        lo, hi = self.range
        return (c >= 0) & (p[:, 2] > lo[c] - 0.2 - self.rough) & (p[:, 2] < hi[c] + JUMP + 0.2 + self.rough)

    def _blocked(self):
        f, c = self.floors, self.grid.cell(self.wall[:, :2])
        hit = np.zeros(len(f.cell), bool)
        low, high = hit.copy(), hit.copy()
        low[f.above(c, self.wall[:, 2], 0.9, 1.4)[1]] = True
        high[f.above(c, self.wall[:, 2], 1.4 + self.rough, JUMP + 0.2 + self.rough)[1]] = True
        same = np.concatenate([f.cell[1:] == f.cell[:-1], [False]])                                          # the next floor above in the same cell
        roof = same & (np.concatenate([f.z[1:], [0]]) - f.z < HEAD)
        return low & high | roof

    def tall(self, p, least):
        """Which points belong to an upright piece at least `least` metres high?"""
        return tall(self.grid, p, least)
