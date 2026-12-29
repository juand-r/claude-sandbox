"""Districts of a city out of an OpenStreetMap extract, for common.districts().   python make_districts.py <extract.osm.pbf> <admin_level> <districts.pkl>"""
import pickle
import sys

import osmium
import shapely
import shapely.wkb

source, level, out = sys.argv[1:4]
wkb, found = osmium.geom.WKBFactory(), []


class Districts(osmium.SimpleHandler):
    def area(self, a):
        if a.tags.get("boundary") == "administrative" and a.tags.get("admin_level") == level:
            found.append((a.tags.get("name"), shapely.wkb.loads(wkb.create_multipolygon(a), hex=True)))


Districts().apply_file(source, locations=True)
if not found:
    raise ValueError(f"no boundary with admin_level={level} is complete in {source}")
with open(out, "wb") as f:
    pickle.dump([(name, g.wkb) for name, g in found], f)
print(len(found), "districts:", ", ".join(str(name) for name, _ in found))
