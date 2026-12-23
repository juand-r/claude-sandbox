"""Camera places on named streets, for pictures.

    python where.py "Andrássy út" [share] [--side 6] [--up 1.7] [--to E,N]    a point at `share` (0..1) of the street, `side` metres to the right of its middle, both directions
    python where.py --near E,N [radius]                            named streets around a point
Prints JSON for tools/shot.mjs: at = "x,+height,z", look = "yaw,pitch"  (yaw 0 = north, clockwise).
"""
import argparse
import json
import pickle

import numpy as np
import shapely
from shapely.ops import linemerge

from common import BUILD


def ways():
    with open(BUILD / "map_cache" / "osm.pkl", "rb") as f:
        return [(g, t) for g, t in pickle.load(f)["way"] if t.get("name") and t.get("highway") and t.get("tunnel", "no") == "no"]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("name", nargs="?"), a.add_argument("share", nargs="?", type=float, default=0.5)
    a.add_argument("--side", type=float, default=0.0), a.add_argument("--up", type=float, default=1.7), a.add_argument("--near"), a.add_argument("--to", default="600,0", metavar="E,N"), a.add_argument("--radius", type=float, default=250)
    o = a.parse_args()
    if o.near:
        p = shapely.Point(*map(float, o.near.split(",")))
        seen = {}
        for g, t in ways():
            d = g.distance(p)
            if d < o.radius and d < seen.get(t["name"], (1e9,))[0]:
                seen[t["name"]] = (round(d), t["highway"])
        for k, v in sorted(seen.items(), key=lambda x: x[1]):
            print(k, *v)
        return
    lines = [g for g, t in ways() if t["name"] == o.name and t["highway"] not in ("footway", "cycleway", "steps", "path")]
    if not lines:
        raise SystemExit(f"no street called {o.name}")
    line = linemerge(shapely.union_all(lines))
    # several streets can have the same name: the one nearest to the centre of the city (or to --to) wins, short pieces do not count
    parts, c = shapely.get_parts(line), shapely.Point(*map(float, o.to.split(",")))
    line = min((g for g in parts if g.length >= 0.3 * max(x.length for x in parts if x.distance(c) < min(y.distance(c) for y in parts) + 1500)), key=lambda g: g.distance(c))
    s = o.share * line.length
    p, q = np.array(line.interpolate(max(s - 4, 0)).coords[0]), np.array(line.interpolate(min(s + 4, line.length)).coords[0])
    d = (q - p) / np.hypot(*(q - p))
    c = (p + q) / 2 + o.side * np.array([d[1], -d[0]])
    yaw = np.degrees(np.arctan2(d[0], d[1])) % 360
    print(f"{o.name}: {line.length:.0f} m, point at e {c[0]:.1f}, n {c[1]:.1f}")
    for w in (yaw, (yaw + 180) % 360):
        print(json.dumps({"at": f"{c[0]:.1f},+{o.up},{-c[1]:.1f}", "look": f"{w:.0f},3"}))


if __name__ == "__main__":
    main()
