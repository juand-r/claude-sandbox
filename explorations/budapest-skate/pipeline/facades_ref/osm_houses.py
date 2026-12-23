"""Buildings of the core with address, levels, colours and footprint from OpenStreetMap -> cache/osm_houses.pkl.

Used to match photographs to buildings and to give photographs a scale (length of the street front).
Addresses come from the building itself and from address points inside it.
"""
import pickle
import sys
from pathlib import Path

import osmium
import shapely
import shapely.wkb

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, "/home/user/claude-sandbox/explorations/budapest-skate/pipeline")
import common                                          # noqa: E402

KEEP = ("addr:street", "addr:housenumber", "addr:place", "building", "building:levels", "roof:levels", "height",
        "building:colour", "building:material", "roof:shape", "roof:colour", "roof:material", "start_date",
        "building:architecture", "architect", "name", "heritage", "wikidata", "wikimedia_commons", "wikipedia",
        "amenity", "shop", "tourism", "office")


class Reader(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.wkb = osmium.geom.WKBFactory()
        self.houses, self.points = [], []

    def area(self, a):
        if "building" not in a.tags or a.tags["building"] == "no":
            return
        try:
            g = shapely.wkb.loads(self.wkb.create_multipolygon(a), hex=True)
        except osmium.InvalidLocationError:
            return
        self.houses.append(dict(id=("w" if a.from_way() else "r") + str(a.orig_id()), geom=g,
                                tags={k: a.tags[k] for k in KEEP if k in a.tags}))

    def node(self, n):
        if "addr:housenumber" in n.tags and "addr:street" in n.tags:
            self.points.append((n.location.lon, n.location.lat, n.tags["addr:street"], n.tags["addr:housenumber"]))


def main():
    r = Reader()
    r.apply_file(str(common.OSM), locations=True)
    core = common.core()
    shapely.prepare(core)
    houses = []
    for h in r.houses:
        h["geom"] = common.geom_to_local(h["geom"])
        if core.intersects(h["geom"].representative_point()):
            h["addresses"] = []
            if "addr:street" in h["tags"] and "addr:housenumber" in h["tags"]:
                h["addresses"].append((h["tags"]["addr:street"], h["tags"]["addr:housenumber"]))
            houses.append(h)
    tree = shapely.STRtree([h["geom"] for h in houses])
    pts = shapely.points([common.to_local(p[0], p[1]) for p in r.points])
    ip, ih = tree.query(pts, predicate="within")
    for p, h in zip(ip, ih):
        a = r.points[p][2:]
        if a not in houses[h]["addresses"]:
            houses[h]["addresses"].append(a)
    with open(HERE / "cache" / "osm_houses.pkl", "wb") as f:
        pickle.dump(houses, f)
    print(len(r.houses), "buildings read,", len(houses), "in the core,", sum(bool(h["addresses"]) for h in houses),
          "with an address,", sum("building:levels" in h["tags"] for h in houses), "with levels,",
          sum("building:colour" in h["tags"] for h in houses), "with a colour")


if __name__ == "__main__":
    main()
