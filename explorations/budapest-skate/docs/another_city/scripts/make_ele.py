"""Everything on the map with a height above the sea, for terrain_known.py and terrain_check.py.   python make_ele.py   (in pipeline/)"""
import pickle
import sys

import osmium

from common import BUILD, OSM

out, rows = sys.argv[1] if len(sys.argv) > 1 else BUILD / "terrain_cache" / "osm_ele.pkl", []


class Heights(osmium.SimpleHandler):
    def node(self, o):
        if "ele" in o.tags:
            rows.append((f"n{o.id}", o.location.lon, o.location.lat, dict(o.tags)))

    def way(self, o):
        if "ele" in o.tags:
            p = [(n.lon, n.lat) for n in o.nodes]
            rows.append((f"w{o.id}", sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p), dict(o.tags)))


Heights().apply_file(str(OSM), locations=True)
with open(out, "wb") as f:
    pickle.dump(rows, f)
print(len(rows), "places with a height")
