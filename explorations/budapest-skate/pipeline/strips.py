"""Exact heights along streets, for the places that the 8 m grid of the terrain cannot show: beside walls and quays, on steep hills, at bridges.

    s = Strips(path, slope); s.apply(e, n, h)      # changes the heights h (from the grid) of the points near a strip

The file is BUILD/terrain_strips.pkl, made by terrain_strips.py: list of {"line": [k, 2] east and north, "z": [k], "half": half width of the way,
"id", "what", "fade": (metres at the start, metres at the end), "wide": [k, 2] metres of pavement on the left and on the right (may be missing),
"wall": [k, 2] True where a wall ends that pavement (may be missing)}.
A strip counts fully within its half width and on its pavements and fades out over `slope` metres beside them and past its ends. An end that lies in the middle of a street fades out before the end, over the length in "fade" (0: not).
A pavement at a wall is level up to TO_WALL before the wall and says nothing behind it: the ground jumps there, and the mesh gets two lines along the wall (feet()).
Where strips overlap, each point takes a mean in which the strip whose middle is near counts most. So the ground has no steps anywhere.
A way that passes under a bridge ("under") keeps its full width: the end of the bridge beside it must not reach into it.
But where the bridge ends inside the assumed width of the way below, the middle of the road on the bridge ("approach") wins over its first metres,
because decks.py takes the height of the end of the bridge from the ground there.
"""
import pickle

import numpy as np
import shapely

PIECE = 40.0        # m: a way that turns back meets itself again, so it is cut into pieces that are mixed like different ways
NEAR = 0.5          # share of the half width within which a point counts as being in the middle of the way
SHARP = 4           # how fast the say of a strip falls with the distance from its middle
UNDER = 100         # how many times the say of others a way under a bridge has
ABUTMENT = 10_000  # the same for the middle of a road where it leaves a bridge ...
ABUTMENT_LENGTH = 8.0  # m: ... over this length, falling to nothing in its second half
SHORT, STEEP = 8.0, 0.3  # m, rise over run: see stub()
TO_WALL = 0.3         # m between the end of a level pavement and the middle of the wall behind it: half the thickness of the wall and a little more
CHUNK = 200_000


def stub(x):
    """A few metres of a way that would be steeper than any street: one of its ends has a wrong height, and the strip would only dig a hole there or pile up a mound."""
    p = np.asarray(x["line"], float)[:, :2]
    length = np.hypot(*np.diff(p, axis=0).T).sum()
    return x["what"] == "street" and length < SHORT and np.ptp(x["z"]) > STEEP * length


class Strips:
    def __init__(self, path, slope):
        with open(path, "rb") as f:
            s = [x for x in pickle.load(f) if len(x["line"]) > 1 and not stub(x)]
        self.use(s, slope)

    @classmethod
    def of(cls, strips, slope):
        out = cls.__new__(cls)
        out.use(strips, slope)
        return out

    def use(self, s, slope):
        cat = lambda f: np.concatenate([f(x) for x in s])
        self.a, self.b = cat(lambda x: x["line"][:-1]), cat(lambda x: x["line"][1:])
        self.za, self.zb = cat(lambda x: np.asarray(x["z"], float)[:-1]), cat(lambda x: np.asarray(x["z"], float)[1:])
        self.half = cat(lambda x: np.full(len(x["line"]) - 1, float(x["half"])))
        wide = [np.asarray(x.get("wide", np.zeros((len(x["line"]), 2))), float) for x in s]
        self.wa, self.wb = np.concatenate([w[:-1] for w in wide]), np.concatenate([w[1:] for w in wide])
        wall = [np.asarray(x.get("wall", np.zeros((len(x["line"]), 2))), bool) for x in s]
        self.fa, self.fb = (np.where(np.concatenate([w[part] for w in wall]), TO_WALL, slope) for part in (slice(None, -1), slice(1, None)))      # metres over which the strip fades out beside its pavement
        self.under = cat(lambda x: np.full(len(x["line"]) - 1, x["what"] == "under"))
        self.approach = cat(lambda x: np.full(len(x["line"]) - 1, x["what"] == "approach"))
        self.length = np.maximum(np.hypot(*(self.b - self.a).T), 1e-6)
        way = np.repeat(np.arange(len(s)), [len(x["line"]) - 1 for x in s])
        end = np.cumsum(self.length)
        start = (end - self.length)[np.searchsorted(way, np.arange(len(s)))]
        start_at = end - self.length - start[way]  # of each segment, from the start of its strip
        piece = ((start_at + self.length / 2) // PIECE).astype(int)
        self.first = np.concatenate([[True], (way[1:] != way[:-1]) | (piece[1:] != piece[:-1])])
        self.last = np.concatenate([self.first[1:], [True]])
        self.piece = np.cumsum(self.first)
        self.at, whole = start_at, (end[np.searchsorted(way, np.arange(len(s)), side="right") - 1] - start)[way]
        fade = np.array([x.get("fade", (0, 0)) for x in s], float)[way]
        self.to_end, self.fade = whole - start_at, np.maximum(fade, 1e-6)
        self.slope = slope
        r = (self.half + np.maximum(self.wa, self.wb).max(1) + slope)[:, None]
        lo, hi = np.minimum(self.a, self.b) - r, np.maximum(self.a, self.b) + r
        self.tree = shapely.STRtree(shapely.box(lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1]))

    def at_walls(self, box):
        """The pavements that end at a wall, near a box: (lines at both sides of the wall, between which the ground jumps; outlines of the level ground before them)"""
        k = self.tree.query(box, predicate="intersects")
        left = np.column_stack([self.a[k, 1] - self.b[k, 1], self.b[k, 0] - self.a[k, 0]]) / self.length[k][:, None]
        lines, level = [np.zeros((0, 2, 2))], [np.zeros((0, 4, 2))]
        for side, sign in enumerate((1, -1)):
            held = (self.fa[k, side] == TO_WALL) & (self.fb[k, side] == TO_WALL)
            i, n = k[held], sign * left[held]
            beside = lambda more: np.stack([self.a[i] + n * (self.half[i] + self.wa[i, side] + more)[:, None], self.b[i] + n * (self.half[i] + self.wb[i, side] + more)[:, None]], 1)
            foot = beside(0)
            lines += [foot, beside(2 * TO_WALL)]
            level.append(np.stack([self.a[i], self.b[i], foot[:, 1], foot[:, 0]], 1))
        return shapely.linestrings(np.concatenate(lines)), shapely.polygons(np.concatenate(level))

    def apply(self, e, n, h):
        for k in range(0, len(e), CHUNK):
            part = slice(k, k + CHUNK)
            self._apply(e[part], n[part], h[part])

    def _apply(self, e, n, h):
        p, k = self.tree.query(shapely.points(e, n))
        d, length = (self.b[k] - self.a[k]) / self.length[k][:, None], self.length[k]
        q = np.column_stack([e[p], n[p]]) - self.a[k]
        along, side = (q * d).sum(1), q[:, 1] * d[:, 0] - q[:, 0] * d[:, 1]                # side: to the left
        hand, t = (side < 0).astype(int), np.clip(along / length, 0, 1)
        wide, side = self.wa[k, hand] * (1 - t) + self.wb[k, hand] * t, np.abs(side)
        before, after = np.maximum(-along, 0), np.maximum(along - length, 0)
        over = np.where(self.first[k], before, 0) + np.where(self.last[k], after, 0)      # past the end of the piece
        bend = np.where(self.first[k], 0, before) + np.where(self.last[k], 0, after)      # past the end of a segment in the middle
        off = np.hypot(side, bend)
        w = np.clip(1 - (off - self.half[k] - wide) / (self.fa[k, hand] * (1 - t) + self.fb[k, hand] * t), 0, 1) * np.clip(1 - over / self.slope, 0, 1)
        i = np.flatnonzero(w > 0)
        i = i[np.lexsort((np.hypot(off[i], over[i]), self.piece[k[i]], p[i]))]
        if not len(i):
            return
        i = i[np.concatenate([[True], (p[i[1:]] != p[i[:-1]]) | (self.piece[k[i[1:]]] != self.piece[k[i[:-1]]])])]      # the nearest segment of each piece
        p, k, off, over, bend, along, length, w = (x[i] for x in (p, k, off, over, bend, along, length, w))
        q = np.clip(along, 0, length)
        w *= np.minimum(1, (self.at[k] + q + 1e-6) / self.fade[k, 0]) * np.minimum(1, (self.to_end[k] - q + 1e-6) / self.fade[k, 1])
        t = np.where(over > 0, along, np.clip(along, 0, length)) / length                 # the slope goes on past the end
        limit = self.slope / np.maximum(length, self.slope)
        z = self.za[k] + (self.zb[k] - self.za[k]) * np.clip(t, -limit, 1 + limit)
        half = self.half[k]
        say = w ** 2 * half * (half / np.maximum(np.hypot(off, over), NEAR * half)) ** SHARP
        say = np.where(self.under[k], say * (1 + UNDER * w ** 12), say)                   # inside its width only: w falls below 1 outside
        near_end = np.clip(2 * (1 - (self.at[k] + q) / ABUTMENT_LENGTH), 0, 1)
        middle = np.clip(1 - off / half, 0, 1) ** 4
        say = np.where(self.approach[k], say * (1 + ABUTMENT * w ** 40 * middle * near_end), say)      # w ** 40: not in front of the end of the bridge
        total, mean, most = np.bincount(p, say, len(h)), np.bincount(p, say * z, len(h)), np.zeros(len(h))
        np.maximum.at(most, p, w)
        on = np.flatnonzero(total)
        h[on] += (mean[on] / total[on] - h[on]) * most[on]
