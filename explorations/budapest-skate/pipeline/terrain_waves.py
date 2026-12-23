"""Waves in the streets: how far does the ground, as the game shows it, lie above or below the ground 3 m before and behind?

Uses the final height of packlib.Terrain (grid, strips at bridges, levelled places of the landmarks), which surface.py and
pack_ground.py use too. The kerbs that surface.py adds are left out: they are wanted steps of 12 cm.
All streets, pavements, paths and cycle ways on the ground are looked at, every metre along their middle line and along two lines
beside it. Flights of steps and railways are left out.

BUDAPEST_BUILD in the environment chooses the folder with the terrain.
Usage: python terrain_waves.py [file for the places, .npy]
"""
import pickle
import sys

import numpy as np

import common
import packlib as P

REACH = 3  # m before and behind
STEP = 1.0  # m between two places
SIDE = 0.6  # share of the half width at which the lines beside the middle run
LIMITS = (0.15, 0.3, 0.5, 1.0)
CHUNK = 400_000
NEAR = 12.0  # m: places closer than this to a worse one are the same wave
SKIP = ("steps", "corridor", "platform")


def lines():
    """(points [n, 2], number of the line, way) along all ways that one can skate or walk on."""
    with open(common.BUILD / "terrain_cache" / "roads_z.pkl", "rb") as f:
        roads = pickle.load(f)
    xy, line, way, count = [], [], [], 0
    for i, r in roads.items():
        if r["tags"].get("highway", "steps") in SKIP:
            continue
        p = r["xyz"][:, :2]
        p = p[np.concatenate([[True], np.hypot(*np.diff(p, axis=0).T) > 0.02])]
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        if s[-1] < 2 * REACH + STEP:
            continue
        q = np.arange(0, s[-1], STEP)
        k = np.minimum(np.searchsorted(s, q, side="right") - 1, len(p) - 2)
        u = (p[k + 1] - p[k]) / (s[k + 1] - s[k])[:, None]
        c = np.column_stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])])
        for o in (-SIDE * r["half"], 0.0, SIDE * r["half"]) if r["half"] > 2 else (0.0,):
            xy.append(c + o * np.column_stack([-u[:, 1], u[:, 0]]))
            line.append(np.full(len(q), count))
            way.append(np.full(len(q), int(str(i).lstrip("w"))))
            count += 1
    return np.concatenate(xy), np.concatenate(line), np.concatenate(way)


def heights(terrain, xy):
    return np.concatenate([terrain.height(*xy[k:k + CHUNK].T) for k in range(0, len(xy), CHUNK)])


def waves(z, line):
    """(places in the middle, height above the mean of the places REACH before and behind, slope between those two)"""
    k = np.flatnonzero(line[2 * REACH:] == line[:-2 * REACH]) + REACH
    before, after = z[k - REACH], z[k + REACH]
    return k, z[k] - (before + after) / 2, np.abs(after - before) / (2 * REACH)


def worst(xy, w, n):
    """The n largest waves that are not close to each other."""
    out = []
    for k in np.argsort(-np.abs(w))[:20000]:
        if all(np.hypot(*(xy[k] - xy[o])) > NEAR for o in out):
            out.append(k)
            if len(out) == n:
                break
    return out


def main():
    xy, line, way = lines()
    terrain = P.Terrain()
    k, w, g = waves(heights(terrain, xy), line)
    xy, way = xy[k], way[k]
    inside = np.zeros(len(k), bool)
    import shapely
    core = common.core()
    shapely.prepare(core)
    inside = shapely.contains_xy(core, *xy.T)
    xy, way, w, g = xy[inside], way[inside], w[inside], g[inside]
    a = np.abs(w)
    print(f"{P.BUILD}: {len(a)} places in the core")
    print("  waves:", ", ".join(f"> {x} m: {(a > x).sum()} ({(a > x).mean():.3%})" for x in LIMITS), f"; worst {a.max():.2f} m")
    print("  slope in 6 m: 50 90 99 99.9 %:", (np.percentile(g, [50, 90, 99, 99.9]) * 100).round(1), f"; over 15 %: {(g > 0.15).mean():.2%}, over 30 %: {(g > 0.3).mean():.3%}")
    for q in worst(xy, w, 25):
        print(f"    x {xy[q, 0]:7.0f}  z {-xy[q, 1]:7.0f}  {w[q]:+.2f} m  way {way[q]}")
    if len(sys.argv) > 1:
        np.save(sys.argv[1], np.column_stack([xy, w, g, way]))


if __name__ == "__main__":
    main()
