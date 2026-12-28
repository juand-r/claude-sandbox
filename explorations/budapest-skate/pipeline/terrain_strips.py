"""Heights along the ways, wherever the 8 m grid cannot show them: at bridges, beside walls and quays, on steep hills.

"approach": the last metres of every way before a place where a bridge meets the ground, starting at that place.
"under": every way that passes under a bridge, on both sides of the crossing.
"street": every other stretch of a way on which the grid is not level with the way or makes waves in it, or where the ground does not
follow the street on its pavement: there the strip is as wide as the pavement too (terrain_beside.py).
The heights are those of terrain_roads.py, which have no waves. strips.py blends the strips into the grid.

A level pavement moves the edge of a slope, and that can bend another way beside it.  So the strips are made twice, without and with pavements, and
where a way or a pavement has a new wave the pavements around it stay as they were.

Usage: python terrain_strips.py          about 10 minutes
Result: terrain_strips.pkl: list of {"line": [k, 2] east and north, "z": [k], "half": half width, "id": way, "what": see above,
"fade": metres over which its ends fade out, "wide": [k, 2] metres of pavement on the left and on the right, "wall": [k, 2] True where these end at a wall, both only where there are any; see strips.py}
"""
import os
import pickle

import numpy as np
import scipy.ndimage
import shapely
from scipy.spatial import cKDTree

import terrain_beside
from ground_decks import DECKS
from strips import Strips
from terrain import OUT as FOLDER, OUT_CACHE, height

OUT = FOLDER / "terrain_strips.pkl"
APPROACH, UNDER = 16.0, 12.0  # m, least length of a strip before a bridge, and on each side of a crossing
LONGEST = 80.0  # m: if a strip has not met the grid by then, a "street" goes on from there
SAME = 0.15  # m between strip and grid
STEP = 3.0  # m between the points of a strip
AT_END = 0.5  # m: this close to a place where the bridge meets the ground a way does not pass under it
# Where the grid is left for a "street", all in m:
SAMPLE = 2.0  # between the places looked at
WAVE_REACH = 4.0  # before and behind a place: how far the grid lies above or below the mean of these two
WAVE, OFF, OFF_SIDE = 0.06, 0.10, 0.25  # wave, middle of the way against the grid, the same at SIDE times the half width
SIDE = 0.7
GROW, GAP = 10.0, 24.0  # a stretch goes on this far, and shorter gaps are closed
FADE = 10.0  # over which a strip that ends in the middle of a way gives way to the grid
SLOPE = 3.0  # width of the blend beside a strip, as in packlib.Terrain
ROUNDS, PAVED_ROUNDS, MORE_ROUNDS = 4, 5, 2  # a strip also moves the ways beside it, so they are looked at again: without pavements, with them, after some were given up
TRIES = 4  # to find the pavements that make waves in other ways
WALK = 1.5  # m beside the carriageway, where one walks
WORSE = np.array([0.25] * 3 + [0.40] * 2)  # a wave so high is a new one if it is also higher by so much than without pavements: on the way (middle and sides) ...
WORSE_BY = np.array([0.15] * 3 + [0.25] * 2)  # ... and on the pavements beside it, where the end of a level piece cannot be hidden.  terrain_paved.py evens out the lower ones
GROSS = 0.6  # m: a pavement on which the grid lies so far off its street stays level, whatever wave its end makes
CLEAR = 12.0  # around it the pavements stay as they were
STRAIGHT = 0.5  # cosine of the sharpest turn that a strip follows from one way to the next


NOWHERE = np.zeros((0, 2))


def near(p, places):
    """[n] True for points that lie within CLEAR of one of the places"""
    return np.isfinite(cKDTree(places).query(p[:, :2], distance_upper_bound=CLEAR)[0]) if len(places) else np.zeros(len(p), bool)


def key(p):
    return round(float(p[0]), 1), round(float(p[1]), 1)


class Ways:
    """The ways of the street network, which can be followed from one to the next."""

    def __init__(self, pavements, avoid=NOWHERE):
        """pavements: are they made level with their streets?  avoid: [n, 2] places around which they are not"""
        with open(OUT_CACHE / "roads_z.pkl", "rb") as f:
            self.ways = {i: r for i, r in pickle.load(f).items() if r["tags"].get("railway") != "abandoned"}  # no way today
        self.pavements, self.avoid = pavements, avoid
        if pavements:
            self.edges = terrain_beside.tie(self.ways, lambda p: near(p, avoid))
        self.at = {}
        for i, r in self.ways.items():
            r["rail"] = "railway" in r["tags"]
            for k, p in enumerate(r["xyz"]):
                self.at.setdefault(key(p), []).append((i, k))

    def onward(self, i, heading, p):
        """The way that leads straight on from the end p of way i: (way, index, direction) or None."""
        best, out = STRAIGHT, None
        for j, k in self.at[key(p)]:
            x = self.ways[j]["xyz"]
            if j == i or self.ways[j]["rail"] != self.ways[i]["rail"]:
                continue
            for d in (-1, 1):
                if 0 <= k + d < len(x):
                    v = x[k + d, :2] - x[k, :2]
                    c = v @ heading / max(np.hypot(*v), 1e-6)
                    if c > best:
                        best, out = c, (j, k, d)
        return out

    def follow(self, i, k, d, start, least):
        """Points from start along way i, first to its point k, then in direction d, until the grid is met."""
        out, gone, seen = [np.asarray(start, float)], 0.0, {i}
        while gone < LONGEST:
            x = self.ways[i]["xyz"]
            if not 0 <= k < len(x):
                heading = out[-1][:2] - out[-2][:2] if len(out) > 1 else np.zeros(2)
                go = self.onward(i, heading / max(np.hypot(*heading), 1e-6), out[-1])
                if go is None or go[0] in seen:
                    break  # the street ends here
                i, k, d = go[0], go[1] + go[2], go[2]
                seen.add(i)
                continue
            q, p = x[k], out[-1]
            length = np.hypot(*(q - p)[:2])
            for t in np.arange(1, max(int(np.ceil(length / STEP)), 1) + 1) / max(int(np.ceil(length / STEP)), 1):
                out.append(p + (q - p) * t)
                if gone + t * length >= least and abs(height(*out[-1][:2]) - out[-1][2]) < SAME:
                    return np.array(out)
            gone += length
            k += d
        return np.array(out)


def strip(net, i, p, what, fade=(0.0, 0.0), wide=None, wall=None):
    keep = np.concatenate([[True], np.hypot(*np.diff(p[:, :2], axis=0).T) > 0.05])
    p = p[keep]
    out = {"line": p[:, :2], "z": p[:, 2], "half": net.ways[i]["half"], "id": i, "what": what, "fade": fade}
    if wide is not None and wide.any():
        out["wide"] = wide[keep]
        if wall.any():
            out["wall"] = wall[keep]
    return out if len(p) > 1 else None


def approaches(net, ends):
    for p in ends:
        for i, k in net.at.get(key(p), []):
            for d in (-1, 1):
                if 0 <= k + d < len(net.ways[i]["xyz"]):
                    yield strip(net, i, net.follow(i, k + d, d, net.ways[i]["xyz"][k], APPROACH), "approach")


def crossings(net, bridges, ends):
    """Way -> distances along it at which it passes under a bridge."""
    ids = list(net.ways)
    lines = np.array([shapely.LineString(net.ways[i]["xyz"][:, :2]) for i in ids])
    tree = shapely.STRtree(lines)
    ground = shapely.STRtree(shapely.points(np.array(sorted(ends))))
    out = {}
    for b, k in zip(*tree.query(bridges, predicate="intersects")):
        for p in shapely.get_parts(shapely.intersection(bridges[b], lines[k])):
            p = shapely.centroid(p)
            if len(ground.query(p, predicate="dwithin", distance=AT_END)) == 0:
                out.setdefault(ids[k], []).append(float(shapely.line_locate_point(lines[k], p)))
    return out


def under(net, places):
    for i, at in places.items():
        x = net.ways[i]["xyz"]
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(x[:, :2], axis=0).T))])
        at = np.sort(at)
        for group in np.split(at, np.flatnonzero(np.diff(at) > 2 * UNDER) + 1):
            lo, hi = group[0], group[-1]
            q = np.unique(np.concatenate([[lo, hi], s[(s > lo) & (s < hi)], np.arange(lo, hi, STEP)]))
            mid = np.column_stack([np.interp(q, s, x[:, c]) for c in range(3)])
            left = net.follow(i, int(np.searchsorted(s, lo, side="left")) - 1, -1, mid[0], UNDER)
            right = net.follow(i, int(np.searchsorted(s, hi, side="right")), 1, mid[-1], UNDER)
            yield strip(net, i, np.vstack([left[::-1], mid, right]), "under")


class Samples:
    """Places every SAMPLE metres along all ways: in the middle and at both sides."""

    def __init__(self, net):
        self.ids = list(net.ways)
        way, at, mid, u = [], [], [], []
        for j, i in enumerate(self.ids):
            x = net.ways[i]["xyz"]
            s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(x[:, :2], axis=0).T))])
            q = np.linspace(0, s[-1], max(int(np.ceil(s[-1] / SAMPLE)), 1) + 1)
            p = np.column_stack([np.interp(q, s, x[:, c]) for c in range(3)])
            d = np.gradient(p[:, :2], axis=0)
            way.append(np.full(len(q), j)), at.append(q), mid.append(p), u.append(d / np.maximum(np.hypot(*d.T), 1e-6)[:, None])
        self.way, self.at, self.mid, u = (np.concatenate(v) for v in (way, at, mid, u))
        self.first = np.searchsorted(self.way, np.arange(len(self.ids)))
        self.half, self.left = np.array([net.ways[i]["half"] for i in self.ids])[self.way], np.column_stack([-u[:, 1], u[:, 0]])
        self.street = np.array([terrain_beside.is_street(net.ways[i]["tags"]) for i in self.ids])[self.way]
        self.wide, self.wall = np.zeros((len(self.way), 2)), np.zeros((len(self.way), 2), bool)
        if net.pavements:
            self.wide, self.wall = terrain_beside.widths(self, self.street, net.edges)
            self.wide[near(self.mid, net.avoid)[:, None] & ~self.gross()] = 0
        across = self.left * self.half[:, None] * SIDE
        self.places = [self.mid[:, :2], self.mid[:, :2] + across, self.mid[:, :2] - across]

    def gross(self):
        """[places, 2] True where the grid is so wrong at the outer edge of the pavement that the wave at the end of a level piece is the smaller fault"""
        edge = [self.mid[:, :2] + sign * (self.half + self.wide[:, k])[:, None] * self.left for k, sign in enumerate((1, -1))]
        return np.column_stack([np.abs(height(*p.T) - self.mid[:, 2]) > GROSS for p in edge])

    def wrong(self, ground):
        """True where the ground does not follow the way."""
        z = ground(*self.places[0].T)
        out = np.abs(z - self.mid[:, 2]) > OFF
        k = int(WAVE_REACH / SAMPLE)
        same = np.flatnonzero(self.way[2 * k:] == self.way[:-2 * k]) + k
        out[same] |= np.abs(z[same] - (z[same - k] + z[same + k]) / 2 - self.mid[same, 2] + (self.mid[same - k, 2] + self.mid[same + k, 2]) / 2) > WAVE
        for p in self.places[1:]:
            out |= np.abs(ground(*p.T) - self.mid[:, 2]) > OFF_SIDE
        return out

    def waves(self, ground):
        """[places, 5] how far the ground lies above or below the mean of the ground WAVE_REACH before and behind: in the middle and at both sides of the way, and
        for streets on both pavements"""
        k = int(WAVE_REACH / SAMPLE)
        beside = self.left * (self.half + WALK)[:, None]
        z = np.column_stack([ground(*p.T) for p in (*self.places, self.mid[:, :2] + beside, self.mid[:, :2] - beside)]).astype(np.float32)
        z[~self.street, 3:] = 0
        same = np.flatnonzero(self.way[2 * k:] == self.way[:-2 * k]) + k
        out = np.zeros(z.shape, np.float32)
        out[same] = np.abs(z[same] - (z[same - k] + z[same + k]) / 2)
        return out

    def stretches(self, net, wrong, pavement):
        """Strips for all stretches that are marked.  pavement: [places, 2] marks of the pavements on the left and on the right"""
        for j in np.unique(self.way[wrong | pavement.any(1)]):
            part = slice(self.first[j], self.first[j + 1] if j + 1 < len(self.first) else len(self.way))
            s, bad = self.at[part], wrong[part] | pavement[part].any(1)
            b = s[bad]
            wide = np.zeros((len(s), 2))
            for k in np.flatnonzero(pavement[part].any(0)):
                on = scipy.ndimage.binary_dilation(pavement[part][:, k], iterations=int(GROW / SAMPLE))
                wide[:, k] = terrain_beside.tapered(s, np.where(on, self.wide[part][:, k], 0))
            cut = np.flatnonzero(np.diff(b) > GAP + 2 * GROW)
            for lo, hi in zip(b[np.concatenate([[0], cut + 1])] - GROW, b[np.concatenate([cut, [len(b) - 1]])] + GROW):
                x = net.ways[self.ids[j]]["xyz"]
                t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(x[:, :2], axis=0).T))])
                lo, hi = max(lo, 0.0), min(hi, t[-1])
                wall = self.wall[part] & (wide > 0)
                bend = np.zeros(len(s), bool)  # where the width changes, or a wall begins or ends, the strip needs a point
                bend[1:-1] = (np.abs(wide[2:] - 2 * wide[1:-1] + wide[:-2]) > 0.05).any(1) | (wall[1:-1] != wall[2:]).any(1) | (wall[1:-1] != wall[:-2]).any(1)
                q = np.unique(np.concatenate([[lo], t[(t > lo) & (t < hi)], s[bend & (s > lo) & (s < hi)], [hi]]))
                p = np.column_stack([np.interp(q, t, x[:, c]) for c in range(3)])
                yield strip(net, self.ids[j], p, "street", (FADE * (lo > 0), FADE * (hi < t[-1])), np.column_stack([np.interp(q, s, wide[:, k]) for k in (0, 1)]),
                            np.column_stack([np.interp(q, s, wall[:, k].astype(float)) for k in (0, 1)]) > 0.99)


def blended(strips):
    """The final height, without the levelled places of the landmarks."""
    s = Strips.of(strips, SLOPE)

    def ground(e, n):
        h = np.array(height(e, n), float)
        s.apply(e, n, h)
        return h
    return ground


class Network:
    """All strips for one state of the ways."""

    def __init__(self, bridges, ends, pavements, avoid=NOWHERE):
        self.net = net = Ways(pavements, avoid)
        self.at_bridges = [s for s in [*approaches(net, ends), *under(net, crossings(net, bridges, ends))] if s]
        self.samples = Samples(net)
        self.wrong, self.strips = self.samples.wrong(height), self.at_bridges
        self.pavement = np.zeros(self.samples.wide.shape, bool)  # looked for when the first strips lie: beside a slope the grid alone is wrong nearly everywhere

    def go_on(self, wrong, pavement, plain_wrong):
        """Begin with the marks of an earlier try, but around the places to avoid with those of the network without pavements."""
        self.wrong = np.where(near(self.samples.mid, self.net.avoid), plain_wrong, wrong)
        self.pavement = pavement & (self.samples.wide > 0)

    def solve(self, rounds):
        for k in range(rounds):
            self.strips = self.at_bridges + [s for s in self.samples.stretches(self.net, self.wrong, self.pavement) if s]
            self.ground = blended(self.strips)
            left, off = self.samples.wrong(self.ground), terrain_beside.faults(self.samples, self.samples.wide, self.ground)
            print(f"  round {k + 1}: {len(self.strips)} strips, {sum(np.hypot(*np.diff(s['line'], axis=0).T).sum() for s in self.strips) / 1000:.0f} km; still wrong at {left.sum()} places, "
                  f"{(left & ~self.wrong).sum()} of them without a strip; pavements wrong at {off.sum()} places, {(off & ~self.pavement).sum()} of them new", flush=True)
            if k + 1 < rounds:
                self.wrong |= left
                self.pavement |= off
        return self.samples.waves(self.ground)


def main():
    with open(DECKS, "rb") as f:
        ways = [w for d in pickle.load(f)["deck"] for w in d["way"]]
    ends = {key(np.asarray(w["line"])[k]) for w in ways for k, on in zip((0, -1), w["on_ground"]) if on}
    bridges = np.array([shapely.LineString(w["line"]) for w in ways])
    now = Network(bridges, ends, pavements=False)
    print(f"{len(now.wrong)} places along the ways, the grid is wrong at {now.wrong.sum()}; without pavements:", flush=True)
    waves, plain_wrong, avoid = now.solve(ROUNDS), now.wrong, NOWHERE
    for k in range(TRIES):
        marks = now.wrong, now.pavement
        now = None  # one network at a time: each takes a gigabyte
        now = Network(bridges, ends, True, avoid)
        if k:
            now.go_on(*marks, plain_wrong)
        w = now.solve(MORE_ROUNDS if k else PAVED_ROUNDS)
        new = (w > WORSE) & (w > waves + WORSE_BY)
        print(f"  try {k + 1}: new waves at {new[:, :3].any(1).sum()} places on ways and {new[:, 3:].any(1).sum()} on pavements; pavements left as they were around {len(avoid)}", flush=True)
        new = new.any(1)
        avoid = np.vstack([avoid, now.samples.mid[new, :2]])
    tmp = OUT.with_suffix(".new")
    with open(tmp, "wb") as f:
        pickle.dump(now.strips, f)
    os.replace(tmp, OUT)
    report(now.net, now.at_bridges, len(ends), len({p for p in ends if p in now.net.at}))


def report(net, strips, ends, known):
    print(f"{ends} places where bridges meet the ground, {known} of them in the street network")
    for what in ("approach", "under"):
        p = [s for s in strips if s["what"] == what]
        length = np.array([np.hypot(*np.diff(s["line"], axis=0).T).sum() for s in p])
        last = np.array([s["z"][-1] - height(*s["line"][-1]) for s in p])
        off = np.concatenate([s["z"] - height(*s["line"].T) for s in p])
        for rail in (False, True):
            g = np.concatenate([np.abs(np.diff(s["z"])) / np.maximum(np.hypot(*np.diff(s["line"], axis=0).T), 0.5)
                                for s in p if net.ways[s["id"]]["rail"] == rail] or [np.zeros(1)])
            print(f"  {what}, {'railways' if rail else 'streets and paths'}: slope at 50 90 95 99 %: {(np.percentile(g, [50, 90, 95, 99]) * 100).round(1)}")
        print(f"  {what}: {len(p)} strips, length median {np.median(length):.0f} m, longest {length.max():.0f} m; strip minus grid: "
              f"5 % {np.percentile(off, 5):.1f}, 95 % {np.percentile(off, 95):.1f} m; at the far end {np.mean(np.abs(last) < 0.2):.1%} within 0.2 m")


if __name__ == "__main__":
    main()
