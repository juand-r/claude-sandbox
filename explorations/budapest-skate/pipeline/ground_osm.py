"""Step 1 of the ground partition: pull everything the ground needs out of the OSM extract.

Result: BUILD/ground_cache/osm/<layer>.pkl, lists of (osm id, geometry in local metres, tags):
  highway   lines with highway=*           rail      lines with railway=*
  barrier   lines and rings with barrier=* or natural=cliff, man_made=embankment
  building  polygons with building=* or building:part=*
  area      all other tagged polygons (landuse, leisure, natural, amenity, highway areas, platforms ...)
  line      other lines the ground uses (tree rows, waterways, platform edges, tunnels of the metro ...)
  node      points with tags (crossings, signals, stops, entrances, bollards, gates ...)
Ids are "n1", "w1", "r1" for nodes, ways and relations.
"""
import pickle
import sys

import numpy as np
import osmium
import shapely

from common import BUILD, OSM, core, geom_to_local, to_lonlat

CACHE = BUILD / "ground_cache"
OSM_CACHE = CACHE / "osm"
LONG_RING = 100                     # corners
LAYERS = ("highway", "rail", "barrier", "building", "area", "line", "node")

# Objects are kept when they touch the core grown by this much, so that streets at the border are complete.
MARGIN = 1500.0

AREA_KEYS = ("landuse", "leisure", "natural", "amenity", "area:highway", "place", "man_made", "tourism", "historic",
             "waterway", "water", "golf", "aeroway", "public_transport", "power", "military", "craft", "shop",
             "playground", "attraction", "sport", "embankment", "surface")
LINE_KEYS = ("waterway", "natural", "man_made", "power", "leisure", "attraction", "golf", "playground", "aeroway",
             "demolished:building")
NODE_KEYS = ("highway", "railway", "barrier", "entrance", "crossing", "traffic_calming", "kerb", "amenity", "natural",
             "public_transport", "traffic_sign", "man_made")
# Tag keys that take space and never matter for the ground.
DROP_PREFIX = ("addr:", "contact:", "name:", "source", "note", "fixme", "ref:", "wiki", "payment:", "operator",
               "opening_hours", "website", "phone", "email", "architect", "check_date", "old_name", "alt_name",
               "description", "railway:etcs", "railway:lzb", "railway:pzb", "railway:evm", "brand", "mapillary")


def _tags(o):
    return {k: v for k, v in o.tags if not k.startswith(DROP_PREFIX)}


def _line_layer(t):
    """Which list a non-polygon way goes into, or None."""
    if "highway" in t:
        return "highway"
    if "railway" in t:
        return "rail"
    if "barrier" in t or t.get("natural") == "cliff" or t.get("man_made") == "embankment":
        return "barrier"
    if any(k in t for k in LINE_KEYS):
        return "line"
    return None


def _area_layer(t):
    if t.get("building", "no") != "no" or t.get("building:part", "no") != "no":
        return "building"
    if t.get("highway") or t.get("railway"):
        return "area"
    if any(k in t for k in AREA_KEYS):
        return "area"
    return None


def _wanted_as_area(t):
    """Closed ways with these tags are lines, not surfaces, unless area=yes says so."""
    if t.get("area") == "yes" or t.get("type") == "multipolygon":
        return True
    if t.get("area") == "no":
        return False
    if "building" in t or "building:part" in t:
        return True
    if "highway" in t:
        return t["highway"] in ("platform", "services", "rest_area") or "area:highway" in t
    if "railway" in t:
        return t["railway"] in ("platform", "station", "depot", "turntable", "traverser", "workshop", "loading_ramp")
    if "barrier" in t:
        return any(k in t for k in ("landuse", "leisure", "amenity"))
    return True


def extract():
    window = core().buffer(MARGIN)
    e0, n0, e1, n1 = window.bounds
    lon, lat = to_lonlat(np.array([e0, e1, e0, e1]), np.array([n0, n0, n1, n1]))
    lo0, lo1, la0, la1 = lon.min(), lon.max(), lat.min(), lat.max()
    wkb = osmium.geom.WKBFactory()
    raw = {k: ([], [], []) for k in LAYERS}

    def add(layer, oid, geom, tags):
        ids, geoms, tt = raw[layer]
        ids.append(oid)
        geoms.append(geom)
        tt.append(tags)

    skipped = 0
    fp = osmium.FileProcessor(str(OSM)).with_areas()
    for o in fp:
        if not o.tags:
            continue
        if o.is_node():
            if not any(k in o.tags for k in NODE_KEYS):
                continue
            x, y = o.location.lon, o.location.lat
            if lo0 < x < lo1 and la0 < y < la1:
                add("node", f"n{o.id}", bytes.fromhex(wkb.create_point(o)), _tags(o))
        elif o.is_way():
            p = o.nodes[0].location
            if not (lo0 < p.lon < lo1 and la0 < p.lat < la1) or len(o.nodes) < 2:
                continue
            t = _tags(o)
            layer = _line_layer(t)
            if layer is None:
                continue
            if o.is_closed() and _wanted_as_area(t) and layer != "barrier":
                continue
            add(layer, f"w{o.id}", bytes.fromhex(wkb.create_linestring(o)), t)
        elif o.is_area():
            t = _tags(o)
            layer = _area_layer(t)
            if layer is None or (o.from_way() and not _wanted_as_area(t)):
                continue
            ring = next(iter(o.outer_rings()))
            p = ring[0].location
            # small closed ways far away are skipped here to save time; relations and long outlines can begin far outside
            # the window and still reach into it, like the Danube, so they are cut by their shape below
            pad = 0.03
            if o.from_way() and len(ring) < LONG_RING and not (
                    lo0 - pad < p.lon < lo1 + pad and la0 - pad < p.lat < la1 + pad):
                continue
            try:
                g = bytes.fromhex(wkb.create_multipolygon(o))
            except RuntimeError as err:
                skipped += 1
                print("broken area", o.orig_id(), err, file=sys.stderr)
                continue
            add(layer, f"{'w' if o.from_way() else 'r'}{o.orig_id()}", g, t)

    shapely.prepare(window)
    OSM_CACHE.mkdir(parents=True, exist_ok=True)
    for layer, (ids, geoms, tags) in raw.items():
        g = geom_to_local(shapely.from_wkb(geoms))
        keep = np.flatnonzero(shapely.intersects(window, g))
        with open(OSM_CACHE / f"{layer}.pkl", "wb") as f:
            pickle.dump([(ids[i], g[i], tags[i]) for i in keep], f, protocol=5)
        print(f"{layer}: {len(ids)} read, {len(keep)} kept")
    print("areas that could not be built:", skipped)


def load(*layers):
    """Dict with the wanted layers."""
    last = OSM_CACHE / f"{LAYERS[-1]}.pkl"
    if not last.exists() or last.stat().st_mtime < OSM.stat().st_mtime:
        extract()
    out = {}
    for layer in layers:
        with open(OSM_CACHE / f"{layer}.pkl", "rb") as f:
            out[layer] = pickle.load(f)
    return out


if __name__ == "__main__":
    extract()
