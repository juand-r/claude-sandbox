"""Collect from OpenStreetMap everything that says something about the shape of the ground.

Result: BUILD/terrain_cache/osm.pkl, a dict of lists of (geometry in local metres, tags, id):

- `line`: roads, paths, steps, rails, walls, cliffs, embankments, dykes, quays, rivers and streams
- `water`: water surfaces, `building`: building outlines, `area`: other surfaces that matter (squares, piers, bridges,
  quarries, tracks), `point`: spot heights

Usage: python terrain_osm.py
"""
import pickle

import osmium
import shapely
import shapely.wkb

from common import BUILD, OSM, geom_to_local

OUT = BUILD / "terrain_cache" / "osm.pkl"
KEEP = ("highway railway waterway natural barrier man_made bridge tunnel layer embankment cutting incline step_count "
        "width lanes name surface ele level location covered historic landuse leisure amenity building building:levels "
        "height water intermittent place service area handrail ramp est_width description fence_type material "
        "wall usage gauge public_transport tidal seasonal access oneway ref level:ref floating pontoon boat").split()
LINE_NATURAL = {"cliff", "ridge", "arete", "earth_bank", "coastline", "gully"}
LINE_MAN_MADE = {"embankment", "dyke", "quay", "cutline", "pier", "groyne", "breakwater"}
AREA_LEISURE = {"track", "pitch", "marina", "slipway", "swimming_pool", "ice_rink", "stadium"}
AREA_MAN_MADE = {"bridge", "pier", "quay", "embankment", "dyke", "breakwater", "reservoir_covered", "groyne"}


def short(tags):
    return {k: tags[k] for k in KEEP if k in tags}


class Collector(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.out = {k: [] for k in ("line", "water", "building", "area", "point")}
        self.wkb = osmium.geom.WKBFactory()

    def node(self, n):
        if "ele" in n.tags:
            self.out["point"].append((shapely.Point(n.location.lon, n.location.lat), dict(n.tags), f"n{n.id}"))

    def way(self, w):
        t = w.tags
        wanted = ("highway" in t or "railway" in t or "waterway" in t or "embankment" in t or "cutting" in t
                  or t.get("natural") in LINE_NATURAL or t.get("man_made") in LINE_MAN_MADE
                  or t.get("barrier") in ("retaining_wall", "city_wall", "wall", "kerb", "handrail", "guard_rail",
                                          "fence", "ditch"))
        if wanted and len(w.nodes) > 1:
            self.out["line"].append((shapely.LineString([(n.lon, n.lat) for n in w.nodes]), short(t), f"w{w.id}"))

    def area(self, a):
        t = a.tags
        if t.get("natural") == "water" or t.get("waterway") in ("riverbank", "dock") or t.get("landuse") in (
                "reservoir", "basin"):
            kind = "water"
        elif "building" in t or "building:part" in t:
            kind = "building"
        elif (t.get("leisure") in AREA_LEISURE or t.get("man_made") in AREA_MAN_MADE or t.get("landuse") == "quarry"
              or t.get("natural") in ("bare_rock", "scree", "rock", "shingle", "sand", "wetland", "beach")
              or t.get("place") in ("island", "islet", "square") or "bridge:support" in t
              or ("highway" in t and t.get("area") != "no")):
            kind = "area"
        else:
            return
        g = shapely.wkb.loads(self.wkb.create_multipolygon(a), hex=True)
        self.out[kind].append((g, short(t), f"{'w' if a.from_way() else 'r'}{a.orig_id()}"))


def main():
    c = Collector()
    c.apply_file(str(OSM), locations=True, idx="flex_mem")
    for kind, rows in c.out.items():
        geoms = geom_to_local([r[0] for r in rows])
        c.out[kind] = [(g, r[1], r[2]) for g, r in zip(geoms, rows)]
        print(kind, len(rows))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "wb") as f:
        pickle.dump(c.out, f)


if __name__ == "__main__":
    main()
