"""Named streets of the core -> cache/osm_streets.pkl: name -> list of shapely lines in local metres.

Used to find which side of a building faces the street of its address.
"""
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import osmium
import shapely

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, "/home/user/claude-sandbox/explorations/budapest-skate/pipeline")
import common                                          # noqa: E402

SKIP = {"footway", "steps", "cycleway", "service", "path"}


class Reader(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.lines = defaultdict(list)

    def way(self, w):
        if "highway" in w.tags and "name" in w.tags and w.tags["highway"] not in SKIP and len(w.nodes) > 1:
            pts = [(n.location.lon, n.location.lat) for n in w.nodes if n.location.valid()]
            if len(pts) > 1:
                self.lines[w.tags["name"]].append(common.geom_to_local(shapely.LineString(pts)))


if __name__ == "__main__":
    r = Reader()
    r.apply_file(str(common.OSM), locations=True)
    with open(HERE / "cache" / "osm_streets.pkl", "wb") as f:
        pickle.dump(dict(r.lines), f)
    print(len(r.lines), "names")
