"""Heights along the ways, wherever the 8 m grid cannot show them: at bridges, beside walls and quays, on steep hills.

"approach": the last metres of every way before a place where a bridge meets the ground, starting at that place.
"under": every way that passes under a bridge, on both sides of the crossing.
"street": every other stretch of a way on which the grid is not level with the way or makes waves in it.
The heights are those of terrain_roads.py, which have no waves. strips.py blends the strips into the grid.

Usage: python terrain_strips.py
Result: terrain_strips.pkl: list of {"line": [k, 2] east and north, "z": [k], "half": half width, "id": way, "what": see above,
"fade": metres over which its ends fade out, see strips.py}
"""
import os
import pickle

import numpy as np
import shapely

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
ROUNDS = 4  # a strip also moves the ways beside it, so they are looked at again
STRAIGHT = 0.5  # cosine of the sharpest turn that a strip follows from one way to the next


def key(p):
    return round(float(p[0]), 1), round(float(p[1]), 1)


class Ways:
    """The ways of the street network, which can be followed from one to the next."""

    def __init__(self):
        with open(OUT_CACHE / "roads_z.pkl", "rb") as f:
            self.ways = {i: r for i, r in pickle.load(f).items() if r["tags"].get("railway") != "abandoned"}  # no way today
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


def strip(net, i, p, what, fade=(0.0, 0.0)):
    keep = np.concatenate([[True], np.hypot(*np.diff(p[:, :2], axis=0).T) > 0.05])
    p = p[keep]
    return {"line": p[:, :2], "z": p[:, 2], "half": net.ways[i]["half"], "id": i, "what": what, "fade": fade} if len(p) > 1 else None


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
        half = np.array([net.ways[i]["half"] for i in self.ids])[self.way][:, None] * SIDE
        across = np.column_stack([-u[:, 1], u[:, 0]]) * half
        self.places = [self.mid[:, :2], self.mid[:, :2] + across, self.mid[:, :2] - across]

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

    def stretches(self, net, wrong):
        """Strips for all stretches that are marked."""
        for j in np.unique(self.way[wrong]):
            part = slice(self.first[j], self.first[j + 1] if j + 1 < len(self.first) else len(self.way))
            s, bad = self.at[part], wrong[part]
            b = s[bad]
            cut = np.flatnonzero(np.diff(b) > GAP + 2 * GROW)
            for lo, hi in zip(b[np.concatenate([[0], cut + 1])] - GROW, b[np.concatenate([cut, [len(b) - 1]])] + GROW):
                x = net.ways[self.ids[j]]["xyz"]
                t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(x[:, :2], axis=0).T))])
                lo, hi = max(lo, 0.0), min(hi, t[-1])
                q = np.concatenate([[lo], t[(t > lo) & (t < hi)], [hi]])
                p = np.column_stack([np.interp(q, t, x[:, c]) for c in range(3)])
                yield strip(net, self.ids[j], p, "street", (FADE * (lo > 0), FADE * (hi < t[-1])))


def blended(strips):
    """The final height, without the levelled places of the landmarks."""
    s = Strips.of(strips, SLOPE)

    def ground(e, n):
        h = np.array(height(e, n), float)
        s.apply(e, n, h)
        return h
    return ground


def main():
    net = Ways()
    with open(DECKS, "rb") as f:
        ways = [w for d in pickle.load(f)["deck"] for w in d["way"]]
    ends = {key(np.asarray(w["line"])[k]) for w in ways for k, on in zip((0, -1), w["on_ground"]) if on}
    bridges = np.array([shapely.LineString(w["line"]) for w in ways])
    at_bridges = [s for s in [*approaches(net, ends), *under(net, crossings(net, bridges, ends))] if s]
    samples = Samples(net)
    wrong, out = samples.wrong(height), at_bridges
    print(f"{len(wrong)} places along the ways, the grid is wrong at {wrong.sum()}", flush=True)
    for k in range(ROUNDS):
        out = at_bridges + [s for s in samples.stretches(net, wrong) if s]
        left = samples.wrong(blended(out))
        print(f"  round {k + 1}: {len(out)} strips, {sum(np.hypot(*np.diff(s['line'], axis=0).T).sum() for s in out) / 1000:.0f} km; still wrong at {left.sum()} places, "
              f"{(left & ~wrong).sum()} of them without a strip", flush=True)
        wrong |= left
    tmp = OUT.with_suffix(".new")
    with open(tmp, "wb") as f:
        pickle.dump(out, f)
    os.replace(tmp, OUT)
    report(net, at_bridges, len(ends), len({p for p in ends if p in net.at}))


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
