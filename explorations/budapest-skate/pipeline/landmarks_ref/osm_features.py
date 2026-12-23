"""Step 1 of the landmark reference: pull from OpenStreetMap everything a landmark can consist of.

Reads  RAW/bp.osm.pbf
Writes BUILD/landmarks/osm.pkl: {"areas": [...], "lines": [...], "points": [...], "streets": [...]}
  every item: {"id": "w123" | "r45" | "n6", "tags": {...}, "geom": shapely geometry in local metres}
  "streets" are the named streets and the tracks, for orientation on the plans
Only features inside the core district bounds that carry one of KEYS are kept.
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import osmium
import shapely
import shapely.wkb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common

OUT = common.BUILD / "landmarks" / "osm.pkl"
# An object is kept when it has at least one of these tags.
KEYS = ("building", "building:part", "man_made", "historic", "tourism", "memorial", "bridge", "leisure", "amenity",
        "railway", "aerialway", "attraction", "artwork_type", "shop", "office", "wikidata", "barrier", "landuse",
        "natural", "waterway", "place")
# Lines are many; only those that can belong to a landmark.
LINE_KEYS = ("bridge", "man_made", "historic", "barrier", "tunnel", "aerialway", "attraction", "wikidata")
TRACKS = ("tram", "rail", "light_rail", "funicular")
MARGIN = 0.02  # degrees around the core


class Collector(osmium.SimpleHandler):
    def __init__(self, bounds):
        super().__init__()
        self.b = bounds
        self.wkb = osmium.geom.WKBFactory()
        self.areas, self.lines, self.points, self.streets = [], [], [], []

    def _inside(self, lon, lat):
        w, s, e, n = self.b
        return w <= lon <= e and s <= lat <= n

    def node(self, n):
        if n.tags and any(k in n.tags for k in KEYS) and self._inside(n.location.lon, n.location.lat):
            self.points.append(("n%d" % n.id, dict(n.tags), shapely.Point(n.location.lon, n.location.lat)))

    def _keep_line(self, w, into):
        pts = [(p.lon, p.lat) for p in w.nodes if p.location.valid()]
        if len(pts) > 1 and any(self._inside(*p) for p in pts):
            into.append(("w%d" % w.id, dict(w.tags), shapely.LineString(pts)))

    def way(self, w):
        if ("highway" in w.tags and "name" in w.tags) or w.tags.get("railway") in TRACKS:
            self._keep_line(w, self.streets)
        if w.is_closed() and "bridge" not in w.tags and "barrier" not in w.tags:
            return
        if not any(k in w.tags for k in LINE_KEYS):
            return
        self._keep_line(w, self.lines)

    def area(self, a):
        if not any(k in a.tags for k in KEYS):
            return
        g = shapely.wkb.loads(self.wkb.create_multipolygon(a), hex=True)
        c = g.representative_point()
        if self._inside(c.x, c.y):
            self.areas.append((("w" if a.from_way() else "r") + str(a.orig_id()), dict(a.tags), g))


def main():
    core_ll = shapely.transform(common.core(), lambda a: np.column_stack(common.to_lonlat(a[:, 0], a[:, 1])))
    w, s, e, n = core_ll.bounds
    h = Collector((w - MARGIN, s - MARGIN, e + MARGIN, n + MARGIN))
    h.apply_file(str(common.OSM), locations=True)
    out = {}
    for kind in ("areas", "lines", "points", "streets"):
        items = getattr(h, kind)
        geoms = [common.geom_to_local(g) for _, _, g in items]
        out[kind] = [{"id": i, "tags": t, "geom": g} for (i, t, _), g in zip(items, geoms)]
        print(kind, len(out[kind]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    part = OUT.with_suffix(".part")          # renamed at the end, so that another step never reads half a file
    with open(part, "wb") as f:
        pickle.dump(out, f, protocol=5)
    part.replace(OUT)
    print("wrote", OUT, OUT.stat().st_size // 1_000_000, "MB")


if __name__ == "__main__":
    main()
