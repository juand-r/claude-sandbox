"""What the scripts of the rules share: the extract of the map, places by name, heights, houses and water.  Points are (e, n) in metres."""
import pickle
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common
from common import BUILD

HERE = BUILD / "game"
MAIN = Path("/home/user/claude-sandbox/explorations/budapest-skate/pipeline")   # terrain.py lives there until the branches are merged


@lru_cache(maxsize=1)
def osm():
    with open(HERE / "osm.pkl", "rb") as f:
        return pickle.load(f)


# ---- heights ----
@lru_cache(maxsize=1)
def _terrain():
    done = BUILD / "terrain.npz"
    if done.exists():
        with np.load(done) as z:
            return z["h"], "terrain.npz"
    with np.load(BUILD / "terrain_cache" / "base_1.npz") as z:     # first round of the terrain, before the laser corrections
        return z["h"], "base_1.npz (provisional)"


def height(e, n):
    sys.path.insert(0, str(MAIN))
    import terrain
    return terrain.bilinear(_terrain()[0], e, n)


# ---- houses and water ----
@lru_cache(maxsize=1)
def houses():
    """(polygons, height of the eaves, tree)"""
    with open(BUILD / "buildings.pkl", "rb") as f:
        b = [x for x in pickle.load(f) if x["zone"] == "core"]
    polys = np.array([shapely.from_wkb(x["poly"]) if isinstance(x["poly"], bytes) else x["poly"] for x in b])
    return polys, np.array([x["eave"] + x["roof_h"] for x in b]), STRtree(polys), b


def in_house(e, n, room=0.0):
    """Highest roof above the ground at a point, 0 when no house stands within `room` metres."""
    polys, h, tree, _ = houses()
    i = tree.query(shapely.Point(e, n).buffer(room) if room else shapely.Point(e, n), predicate="intersects")
    return float(h[i].max()) if len(i) else 0.0


@lru_cache(maxsize=1)
def water():
    g = [a["geom"] for a in osm()["areas"].values() if a["tags"].get("natural") == "water" or a["tags"].get("waterway") == "riverbank"]
    g = np.array([x for x in g if x.area > 60])
    return g, STRtree(g)


def in_water(e, n):
    g, tree = water()
    return len(tree.query(shapely.Point(e, n), predicate="intersects")) > 0


# ---- by name ----
def named(name, kinds=("areas", "nodes", "ways"), **tags):
    """Everything with this name: list of (kind, id, tags, geometry)."""
    out = []
    for kind in kinds:
        for k, x in osm()[kind].items():
            t = x["tags"]
            if name is not None and name not in (t.get("name"), t.get("name:hu"), t.get("alt_name"), t.get("official_name"), t.get("old_name")):
                continue
            if any(t.get(a) != b if b is not True else a not in t for a, b in tags.items()):
                continue
            g = x["geom"] if kind == "areas" else shapely.Point(x["xy"]) if kind == "nodes" else shapely.LineString(x["xy"]) if len(x["xy"]) > 1 else None
            if g is not None:
                out.append((kind, k, t, g))
    return out


def one(name, near=None, kinds=("areas", "nodes", "ways"), **tags):
    """The thing with this name, the largest or the one nearest to `near`; an error when there is none."""
    found = named(name, kinds, **tags)
    if not found:
        raise KeyError(f"no {name!r} {tags} on the map")
    if near is not None:
        return min(found, key=lambda x: x[3].distance(shapely.Point(near)))
    return max(found, key=lambda x: (x[3].area, x[3].length))


def point(name, near=None, **kw):
    c = one(name, near, **kw)[3].centroid
    return c.x, c.y
