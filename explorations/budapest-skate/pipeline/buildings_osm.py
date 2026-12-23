"""Step 1 of the building model: read buildings and their surroundings from OpenStreetMap.

Writes BUILD/buildings_cache/osm.pkl, a dict of plain lists:
  buildings  outlines (building=*) and parts (building:part=*), with all tags, in local metres; also chimneys, tanks and towers that
             have no building tag (STRUCTURES), mapped as outline or as point. They get their man_made value as building tag.
  landuse    polygons that tell what kind of quarter a building stands in
  quarters   polygons of the named quarters (varosresz, admin_level 10 and 11)
  places     points with a place name (housing estates and so on)
  roads      road centre lines with class and name
  addresses  points with addr:housenumber
"""
import pickle
import sys

import numpy as np
import osmium
import shapely
import shapely.wkb

import common

CACHE = common.BUILD / "buildings_cache"
OUT = CACHE / "osm.pkl"

# Tag values that say "there is no building here".
NOT_A_BUILDING = {"no", "demolished", "razed", "removed", "proposed"}
# Area tags that describe the surroundings.
AREA_KEYS = ("landuse", "leisure", "natural", "amenity", "historic", "man_made", "railway", "tourism", "place", "aeroway",
             "power", "military")
ROAD_CLASSES = {"motorway", "trunk", "primary", "secondary", "tertiary", "residential", "living_street", "unclassified",
                "pedestrian", "service", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}
RAILS = {"rail", "tram", "light_rail"}
# man_made values that stand like a building, with the diameter in metres of the round footprint drawn for a point.
STRUCTURES = {"chimney": 4.0, "water_tower": 7.0, "storage_tank": 8.0, "silo": 6.0, "gasometer": 20.0}
METAL_CHIMNEY = 2.5
TOWERS = {"bell_tower", "observation"}      # man_made=tower only counts with one of these types or with a height


def _osm_id(area):
    return ("w" if area.from_way() else "r") + str(area.orig_id())


def is_structure(tags):
    """Chimney, tank or tower that nobody gave a building tag."""
    kind = tags.get("man_made")
    if "building" in tags or "building:part" in tags or tags.get("location") == "roof" or "playground" in tags or tags.get("tower:construction") == "lattice":
        return False
    return kind in STRUCTURES or kind == "tower" and (tags.get("tower:type") in TOWERS or "height" in tags)


def disc(e, n, tags):
    """Footprint of a structure that is mapped as a point, None if it is too thin to be drawn."""
    kind = tags["man_made"]
    if kind not in STRUCTURES or "diameter" in tags:
        return None
    d = METAL_CHIMNEY if kind == "chimney" and tags.get("material") in ("metal", "steel") else STRUCTURES[kind]
    return shapely.buffer(shapely.Point(e, n), d / 2, quad_segs=2)


def read(path=common.OSM):
    """One pass over the file for areas, one for lines and points."""
    wkb = osmium.geom.WKBFactory()
    reach = common.core().union(common.outer())
    shapely.prepare(reach)
    keys = osmium.filter.KeyFilter("building", "building:part", "boundary", *AREA_KEYS)
    raw_b, raw_l, raw_q, failed = [], [], [], 0
    for o in osmium.FileProcessor(str(path)).with_areas(keys).with_filter(keys):
        if not o.is_area():
            continue
        tags = dict(o.tags)
        try:
            g = wkb.create_multipolygon(o)
        except osmium.InvalidLocationError:   # member nodes outside the extract
            failed += 1
            continue
        if tags.get("boundary") == "administrative" and tags.get("admin_level") in ("10", "11"):
            raw_q.append((tags.get("name"), g, tags))
        kind = "building" if "building" in tags else "part" if "building:part" in tags else None
        if not kind and is_structure(tags):
            kind, tags = "building", {**tags, "building": tags["man_made"]}
        if kind:
            raw_b.append((_osm_id(o), kind, g, tags))
        if any(k in tags for k in AREA_KEYS):
            raw_l.append((_osm_id(o), g, tags))
    print(f"areas: {len(raw_b)} buildings and parts, {len(raw_l)} land use, {failed} incomplete")

    def localise(rows, col):
        g = common.geom_to_local(shapely.from_wkb([r[col] for r in rows]))
        keep = shapely.intersects(reach, g)
        return g, keep

    g, keep = localise(raw_b, 2)
    buildings = [{"id": r[0], "kind": r[1], "geom": gg, "tags": r[3]} for r, gg, k in zip(raw_b, g, keep) if k]
    g, keep = localise(raw_l, 1)
    landuse = [{"id": r[0], "geom": gg, "tags": r[2]} for r, gg, k in zip(raw_l, g, keep) if k]

    g, keep = localise(raw_q, 1)
    quarters = [{"name": r[0], "geom": gg, "tags": r[2]} for r, gg, k in zip(raw_q, g, keep) if k]

    roads, addresses, places = [], [], []
    kf = osmium.filter.KeyFilter("highway", "addr:housenumber", "railway", "place", "man_made")
    for o in osmium.FileProcessor(str(path)).with_locations().with_filter(kf):
        if o.is_way() and (o.tags.get("highway") in ROAD_CLASSES or o.tags.get("railway") in RAILS):
            xy = [(n.lon, n.lat) for n in o.nodes if n.location.valid()]
            if len(xy) > 1:
                roads.append((o.tags.get("highway") or o.tags.get("railway"), o.tags.get("name"), xy, dict(o.tags)))
        elif o.is_node() and "addr:housenumber" in o.tags:
            addresses.append((o.lon, o.lat, o.tags.get("addr:street"), o.tags.get("addr:housenumber"), dict(o.tags)))
        elif o.is_node() and "place" in o.tags and "name" in o.tags:
            places.append({"kind": o.tags["place"], "name": o.tags["name"], "at": common.to_local(o.lon, o.lat)})
        if o.is_node() and is_structure(dict(o.tags)):
            tags = dict(o.tags)
            g = disc(*common.to_local(o.lon, o.lat), tags)
            if g is not None and reach.contains(g.centroid):
                buildings.append({"id": f"n{o.id}", "kind": "building", "geom": g, "tags": {**tags, "building": tags["man_made"]}})
    lines = common.geom_to_local(np.array([shapely.LineString(r[2]) for r in roads], dtype=object))
    keep = shapely.intersects(reach, lines)
    roads = [{"class": r[0], "name": r[1], "geom": ln, "tags": r[3]} for r, ln, k in zip(roads, lines, keep) if k]
    e, n = common.to_local(np.array([a[0] for a in addresses]), np.array([a[1] for a in addresses]))
    keep = shapely.contains_xy(reach, e, n)
    addresses = [{"e": float(x), "n": float(y), "street": a[2], "number": a[3], "tags": a[4]}
                 for a, x, y, k in zip(addresses, e, n, keep) if k]
    return {"buildings": buildings, "landuse": landuse, "quarters": quarters, "places": places, "roads": roads, "addresses": addresses}


def load():
    with open(OUT, "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    data = read()
    with open(OUT, "wb") as f:
        pickle.dump(data, f, protocol=5)
    print({k: len(v) for k, v in data.items()}, file=sys.stderr)
