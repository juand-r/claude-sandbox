"""Heights from the ICESat-2 satellite laser: a check that does not depend on OpenStreetMap, on articles or on photographs.

Reads  RAW/terrain/icesat2/*.npz (all photons of every satellite pass over the city, stored by terrain_laser_fetch.py), the terrain of the game
Writes BUILD/landmarks/photons.npy   e, n, metres above sea level, pass, beam: every photon near a landmark
       BUILD/landmarks/laser.json    key -> {"photons", "passes", "middle", "high", "top"}: heights above the level in front of the main facade, which
                                     is z = 0 of the model; "sea": the same three heights above sea level, they do not depend on the terrain
Usage: laser.py                 all of it
       laser.py bridge <key>    list of the heights on a bridge, for reading the level of the roadway
A beam is only 11 m wide and passes are far apart, so many landmarks were never hit. The position is good to a few metres.
"""
import json
import sys

import numpy as np
import shapely

import levels
from geometry import Frame, common
from sites import SITES
from terrain_dem import geoid

PASSES = common.RAW / "terrain" / "icesat2"
PHOTONS = common.BUILD / "landmarks" / "photons.npy"
OUT = common.BUILD / "landmarks" / "laser.json"
AROUND = 25.0                    # metres around the footprints
ROOF = (2.5, 130.0)              # heights above the ground that count as part of a building
ENOUGH = 8                       # photons
DECK = 100.5                     # metres above sea level: above this a photon on a bridge is not water


def collect():
    zone = shapely.union_all([Frame(k).main.buffer(AROUND) for k in SITES])
    shapely.prepare(zone)
    rows = []
    for number, path in enumerate(sorted(PASSES.glob("*.npz"))):
        d = np.load(path)
        if not len(d["h"]):
            continue
        e, n = (np.asarray(v) for v in common.to_local(d["lon"], d["lat"]))
        i = np.flatnonzero(shapely.contains_xy(zone, e, n))
        if len(i):
            z = d["h"][i] - geoid(d["lon"][i], d["lat"][i])
            rows.append(np.column_stack([e[i], n[i], z, np.full(len(i), number), d["beam"][i]]))
    return np.vstack(rows)


def summary(photons):
    """Counts from the front and not from the terrain under the building: there the terrain is too high, because it still holds a part of the building."""
    terrain = levels.bare()
    out = {}
    for key in SITES:
        f = Frame(key)
        if not f.main.area or key.endswith("bridge"):
            continue
        q = photons[shapely.contains_xy(f.main, photons[:, 0], photons[:, 1])]
        ground = levels.heights(f, terrain)["front"]
        h = q[:, 2] - ground
        roof = (h > ROOF[0]) & (h < ROOF[1])
        if roof.sum() < ENOUGH:
            continue
        three = np.percentile(h[roof], [50, 90, 100])
        middle, high, top = (round(float(v), 1) for v in three)
        out[key] = {"photons": int(roof.sum()), "passes": len(np.unique(q[roof, 3])), "middle": middle, "high": high, "top": top,
                    "sea": [round(float(v) + ground, 1) for v in three]}
    return out


def bridge(key, photons):
    f = Frame(key)
    q = photons[shapely.contains_xy(f.main.buffer(3), photons[:, 0], photons[:, 1])]
    q = q[q[:, 2] > DECK]
    x = f.local(q[:, :2])[:, 0]
    for number, beam in sorted(set(map(tuple, q[:, 3:5].tolist()))):
        m = (q[:, 3] == number) & (q[:, 4] == beam)
        print("x %.0f to %.0f: " % (x[m].min(), x[m].max()), " ".join("%.1f" % z for z in np.sort(q[m, 2])))


if __name__ == "__main__":
    if sys.argv[1:2] == ["bridge"]:
        bridge(sys.argv[2], np.load(PHOTONS))
    else:
        PHOTONS.parent.mkdir(parents=True, exist_ok=True)
        np.save(PHOTONS, collect())
        result = summary(np.load(PHOTONS))
        OUT.write_text(json.dumps(result, indent=1))
        print(len(result), "landmarks hit by the laser")
