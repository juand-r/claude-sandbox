"""What the scripts of the rules share: the extract of the map, places by name, heights, houses and water.  Points are (e, n) in metres."""
import json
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
MAIN = Path("/home/user/claude-sandbox/explorations/budapest-skate/web/data")
if not (common.DATA / "landmarks").exists():                       # a git worktree: the data are not in git, all worktrees share those of the main checkout
    common.DATA = MAIN


@lru_cache(maxsize=1)
def osm():
    with open(HERE / "osm.pkl", "rb") as f:
        return pickle.load(f)


# ---- heights ----
@lru_cache(maxsize=1)
def _terrain():
    import packlib
    return packlib.Terrain()


def height(e, n):
    """Altitude of the ground as it is packed, with the exact ways at bridges and the levelled places of the landmarks."""
    return _terrain().height(e, n)


@lru_cache(maxsize=1)
def _decks():
    import decks
    d = decks.load()                                               # the deck of a bridge with a model goes on beyond the outline in the map, down to the street
    return d, STRtree([shapely.union_all([x["outline"], *[shapely.LineString(l[:, :2]).buffer(6.0) for l in x["lines"]]]) if x["own"] else x["outline"] for x in d])


def deck(e, n):
    """Altitude of the highest bridge over a point, or None."""
    import decks
    all_, tree = _decks()
    top = [float(decks.height(all_[k]["lines"], [e], [n])[0]) for k in tree.query(shapely.Point(e, n), predicate="intersects")]
    return max(top, default=None)


@lru_cache(maxsize=None)
def _solid(name):
    """The body of a landmark that the game collides with: triangles [k, 3, 3] of east, north, altitude"""
    import container
    d = common.DATA / "landmarks"
    meta, (_, a) = json.loads((d / f"{name}.json").read_text()), container.read(d / f"{name}.bin")
    p, v, yaw = meta["place"], a["cv"].reshape(-1, 3) * meta["unit"], np.radians(meta["place"]["yaw"])
    x, z = v[:, 0] * np.cos(yaw) + v[:, 2] * np.sin(yaw), -v[:, 0] * np.sin(yaw) + v[:, 2] * np.cos(yaw)          # as yawQuat() in world/models.js turns it
    return np.stack([x + p["x"], -(z + p["z"]), v[:, 1] + p["y"]], 1)[a["ci"].reshape(-1, 3).astype(int)]


def on_landmark(name, e, n):
    """Altitude of the highest surface of a landmark at a point, or None."""
    t = _solid(name)
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    with np.errstate(divide="ignore", invalid="ignore"):
        u = ((e - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (n - a[:, 1])) / d
        w = ((b[:, 0] - a[:, 0]) * (n - a[:, 1]) - (e - a[:, 0]) * (b[:, 1] - a[:, 1])) / d
        hit = (np.abs(d) > 1e-6) & (u >= 0) & (w >= 0) & (u + w <= 1)
        h = (a[:, 2] + u * (b[:, 2] - a[:, 2]) + w * (c[:, 2] - a[:, 2]))[hit]
    return float(h.max()) if len(h) else None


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
