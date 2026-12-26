"""Street lamps that the models of the big bridges bring with them: the lit glasses of a model (materials of the kind "light", without the strings of bulbs) that hang
3 to 14 m above its roadway.  pack_lamps.py makes light of them; pack_props.py leaves out the lamps of the city on these bridges.

    python bridge_lamps.py          lists them"""
import json

import numpy as np
import shapely
from scipy.cluster.hierarchy import fcluster, linkage

import common
import container
import decks
from kit.kit import KINDS

LOW, HIGH = 3.0, 14.0           # metres above the roadway
TOGETHER = 4.0                  # glasses of one lamp
FEW = 4                         # a model with fewer lamps does not light its roadway


def glasses(name):
    """e, n, altitude of the corners of all lit glasses of a model."""
    path = common.DATA / "landmarks" / name
    j = json.loads(path.with_suffix(".json").read_text())
    _, a = container.read(path.with_suffix(".bin"))
    v = np.ascontiguousarray(a["v0"])
    lit = [i for i, p in enumerate(j["palette"]) if p["kind"] == KINDS.index("light") and p["name"] != "bulb"]
    p, w = v[np.isin(v[:, 6].view(np.uint16) & 255, lit), :3] * j["unit"], np.radians(j["place"]["yaw"])
    x = j["place"]["x"] + p[:, 0] * np.cos(w) + p[:, 2] * np.sin(w)
    z = j["place"]["z"] - p[:, 0] * np.sin(w) + p[:, 2] * np.cos(w)
    return np.column_stack([x, -z, j["place"]["y"] + p[:, 1]])


def lamps():
    """-> lamps [n, 4]: e, n, altitude of the roadway, height above it; outlines of the bridges that have their own lamps; their names"""
    out, area, names = [], [], []
    own = {}
    for d in decks.load():
        if d["own"]:
            own.setdefault(d["own"], []).append(d)
    for name, parts in sorted(own.items()):
        g = glasses(name)
        found = []
        for d in parts:
            q = g[shapely.dwithin(d["outline"], shapely.points(g[:, 0], g[:, 1]), 2.5)] if len(g) else g
            if len(q) > 1:
                up = q[:, 2] - decks.height(d["lines"], q[:, 0], q[:, 1])
                q, up = q[(up > LOW) & (up < HIGH)], up[(up > LOW) & (up < HIGH)]
            if len(q) > 1:
                k = fcluster(linkage(q[:, :2], "average"), TOGETHER, "distance")
                for i in np.unique(k):
                    e, n = q[k == i, :2].mean(0)
                    base = decks.height(d["lines"], e, n)[0]
                    found.append((e, n, base, up[k == i].mean()))
        if len(found) >= FEW:
            out += found
            area += [d["outline"] for d in parts]
            names.append((name, len(found)))
    return np.array(out).reshape(-1, 4), area, names


if __name__ == "__main__":
    a, _, names = lamps()
    print(names, "heights", np.round(np.percentile(a[:, 3], [0, 50, 100]), 1))
