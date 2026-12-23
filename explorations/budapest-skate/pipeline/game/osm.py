"""Take from OpenStreetMap what the rules of the game need: streets and paths to route on, tracks, areas and named places.

Result: BUILD/game/osm.pkl, a dict with

- `ways`:  {id: {"tags", "nodes": [node ids], "xy": float64 [n, 2] in (e, n)}} for streets, paths, tracks, walls and fences
- `areas`: {id: {"tags", "geom": shapely geometry in (e, n)}} for buildings, water, squares, parks, places of worship, cemeteries, memorials
- `nodes`: {id: {"tags", "xy": (e, n)}} for everything that has a name or is a memorial, a work of art, a gate or a stop
- `routes`: {id: {"tags", "ways": [way ids]}} for lines of trams and railways

Usage: python game/osm.py        (about two minutes, 1.3 GB)
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import osmium
import shapely
import shapely.wkb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import BUILD, OSM, core, geom_to_local, to_local

OUT = BUILD / "game" / "osm.pkl"
WAY = ("highway", "railway", "barrier", "waterway", "man_made")
NODE = ("historic", "tourism", "artwork_type", "amenity", "leisure", "railway", "barrier", "natural", "man_made", "shop", "entrance", "memorial")
MARGIN = 200.0                                    # metres around the core in which things are kept


def wanted_area(t):
    if "building" in t or "building:part" in t:
        return True
    if t.get("natural") in ("water", "bare_rock", "wetland") or t.get("waterway") in ("riverbank", "dock"):
        return True
    if t.get("landuse") in ("cemetery", "religious", "railway", "industrial", "military", "construction", "brownfield", "recreation_ground"):
        return True
    if any(k in t for k in ("historic", "leisure", "tourism", "place", "memorial", "area:highway")):
        return True
    if t.get("amenity") in ("place_of_worship", "grave_yard", "marketplace", "monastery", "crematorium", "school", "kindergarten", "hospital", "prison", "university",
                            "parking", "fountain"):
        return True
    return "highway" in t or t.get("man_made") in ("bridge", "pier", "tower") or t.get("railway") in ("platform", "station") or "cemetery" in t


class Collector(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.ways, self.areas, self.nodes, self.routes = {}, {}, {}, {}
        self.wkb = osmium.geom.WKBFactory()

    def node(self, n):
        t = n.tags
        if "name" in t or any(k in t for k in NODE):
            self.nodes[n.id] = {"tags": dict(t), "xy": (n.location.lon, n.location.lat)}

    def way(self, w):
        if any(k in w.tags for k in WAY) and len(w.nodes) > 1:
            self.ways[w.id] = {"tags": dict(w.tags), "nodes": [n.ref for n in w.nodes], "xy": np.array([(n.lon, n.lat) for n in w.nodes])}

    def relation(self, r):
        if r.tags.get("type") == "route" and r.tags.get("route") in ("tram", "light_rail", "subway", "railway", "funicular", "train", "bicycle", "foot"):
            self.routes[r.id] = {"tags": dict(r.tags), "ways": [m.ref for m in r.members if m.type == "w"]}

    def area(self, a):
        if wanted_area(a.tags):
            g = shapely.wkb.loads(self.wkb.create_multipolygon(a), hex=True)
            self.areas[("w" if a.from_way() else "r") + str(a.orig_id())] = {"tags": dict(a.tags), "geom": g}


def main():
    c = Collector()
    c.apply_file(str(OSM), locations=True, idx="flex_mem")
    near = core().buffer(MARGIN)
    shapely.prepare(near)

    def keep(table, geoms):
        inside = shapely.intersects(near, geoms)
        return {k: v for (k, v), ok in zip(table.items(), inside) if ok}

    xy = [np.column_stack(to_local(w["xy"][:, 0], w["xy"][:, 1])) for w in c.ways.values()]
    for w, p in zip(c.ways.values(), xy):
        w["xy"] = p
    ways = keep(c.ways, [shapely.LineString(p) for p in xy])
    for v, g in zip(c.areas.values(), geom_to_local([a["geom"] for a in c.areas.values()])):
        v["geom"] = shapely.make_valid(g) if not g.is_valid else g
    areas = keep(c.areas, [a["geom"] for a in c.areas.values()])
    e, n = to_local(*np.array([v["xy"] for v in c.nodes.values()]).T)
    for v, x, y in zip(c.nodes.values(), e, n):
        v["xy"] = (float(x), float(y))
    nodes = keep(c.nodes, shapely.points(e, n))
    out = {"ways": ways, "areas": areas, "nodes": nodes, "routes": c.routes}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "wb") as f:
        pickle.dump(out, f, protocol=5)
    print({k: len(v) for k, v in out.items()})


if __name__ == "__main__":
    main()
