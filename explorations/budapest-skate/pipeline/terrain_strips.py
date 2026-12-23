"""Heights along the ways at bridges, which the 8 m grid cannot show: the embankment and the street that passes under it.

"approach": the last metres of every way before a place where a bridge meets the ground, starting at that place.
"under": every way that passes under a bridge, on both sides of the crossing.
The heights are those of terrain_roads.py. A strip goes on along the street until its height is that of the grid, so that
no step is left at its end.

Usage: python terrain_strips.py
Result: BUILD/terrain_strips.pkl: list of {"line": [k, 2] east and north, "z": [k], "half": half width, "id": way, "what": see above}
"""
import os
import pickle

import numpy as np
import shapely

from common import BUILD
from ground_decks import DECKS
from terrain import height
from terrain_dem import CACHE

OUT = BUILD / "terrain_strips.pkl"
APPROACH, UNDER = 16.0, 12.0  # m, least length of a strip before a bridge, and on each side of a crossing
LONGEST = 80.0  # m: a strip that has not met the grid by then is bent to it ...
BEND = 24.0  # ... over its last metres
SAME = 0.15  # m between strip and grid
STEP = 3.0  # m between the points of a strip
AT_END = 0.5  # m: this close to a place where the bridge meets the ground a way does not pass under it
STRAIGHT = 0.5  # cosine of the sharpest turn that a strip follows from one way to the next


def key(p):
    return round(float(p[0]), 1), round(float(p[1]), 1)


class Ways:
    """The ways of the street network, which can be followed from one to the next."""

    def __init__(self):
        with open(CACHE / "roads_z.pkl", "rb") as f:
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
                    return np.array(out), True  # the street ends here
                i, k, d = go[0], go[1] + go[2], go[2]
                seen.add(i)
                continue
            q, p = x[k], out[-1]
            length = np.hypot(*(q - p)[:2])
            for t in np.arange(1, max(int(np.ceil(length / STEP)), 1) + 1) / max(int(np.ceil(length / STEP)), 1):
                out.append(p + (q - p) * t)
                if gone + t * length >= least and abs(height(*out[-1][:2]) - out[-1][2]) < SAME:
                    return np.array(out), True
            gone += length
            k += d
        return np.array(out), False


def to_grid(p):
    """Bend the far end of a strip to the grid."""
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))])
    t = np.clip((s - s[-1]) / BEND + 1, 0, 1)
    p = p.copy()
    p[:, 2] += t * (height(p[-1, 0], p[-1, 1]) - p[-1, 2])
    return p


def side(net, i, k, d, start, least):
    p, met = net.follow(i, k, d, start, least)
    return p if met else to_grid(p)


def strip(net, i, p, what):
    keep = np.concatenate([[True], np.hypot(*np.diff(p[:, :2], axis=0).T) > 0.05])
    p = p[keep]
    return {"line": p[:, :2], "z": p[:, 2], "half": net.ways[i]["half"], "id": i, "what": what} if len(p) > 1 else None


def approaches(net, ends):
    for p in ends:
        for i, k in net.at.get(key(p), []):
            for d in (-1, 1):
                if 0 <= k + d < len(net.ways[i]["xyz"]):
                    yield strip(net, i, side(net, i, k + d, d, net.ways[i]["xyz"][k], APPROACH), "approach")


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
            left = side(net, i, int(np.searchsorted(s, lo, side="left")) - 1, -1, mid[0], UNDER)
            right = side(net, i, int(np.searchsorted(s, hi, side="right")), 1, mid[-1], UNDER)
            yield strip(net, i, np.vstack([left[::-1], mid, right]), "under")


def main():
    net = Ways()
    with open(DECKS, "rb") as f:
        ways = [w for d in pickle.load(f)["deck"] for w in d["way"]]
    ends = {key(np.asarray(w["line"])[k]) for w in ways for k, on in zip((0, -1), w["on_ground"]) if on}
    bridges = np.array([shapely.LineString(w["line"]) for w in ways])
    out = [s for s in [*approaches(net, ends), *under(net, crossings(net, bridges, ends))] if s]
    tmp = OUT.with_suffix(".new")
    with open(tmp, "wb") as f:
        pickle.dump(out, f)
    os.replace(tmp, OUT)
    report(net, out, len(ends), len({p for p in ends if p in net.at}))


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
