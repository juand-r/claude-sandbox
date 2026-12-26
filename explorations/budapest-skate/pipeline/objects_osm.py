"""Read from OpenStreetMap everything the objects step needs, once, into a cache of plain Python objects.

Result: BUILD/objects_cache/osm_{points,lines,areas}.pkl, all in local metres, cut to the packed regions plus a margin.
  points: list of (node id, e, n, tags)
  lines:  list of (way id, coordinates [k, 2], node ids, tags)
  areas:  list of (id such as "w123" or "r456", shapely geometry, tags)
"""
import gc
import pickle
import sys
import time
from functools import lru_cache

import numpy as np
import osmium
import shapely

import common as C

CACHE = C.BUILD / "objects_cache"
MARGIN = 400.0  # metres around the packed regions that are read, so that streets on the border are complete

POINT_KEYS = {"natural", "amenity", "shop", "tourism", "leisure", "highway", "barrier", "man_made", "historic",
              "emergency", "power", "public_transport", "railway", "advertising", "office", "craft", "healthcare",
              "place", "addr:housenumber", "entrance", "playground", "memorial", "artwork_type", "traffic_sign",
              "traffic_calming", "club", "aerialway"}
LINE_KEYS = {"highway", "railway", "barrier", "waterway", "aerialway"}
AREA_KEYS = {"building", "building:part", "landuse", "natural", "leisure", "amenity", "man_made", "area:highway", "place",
             "tourism", "historic", "shop", "office", "craft", "healthcare", "public_transport", "highway", "railway",
             "cemetery", "playground", "water", "waterway", "bridge:support", "golf", "addr:housenumber", "power",
             "healthcare"}
AREA_LINE_ONLY = {"barrier"}


@lru_cache(maxsize=1)
def playable():
    """Where things are placed: all packed regions, because one can skate everywhere in them.  Prepared for quick tests."""
    shapely.prepare(C.packed())
    return C.packed()


def bbox_filter():
    """Quick rectangle test in lon/lat that contains the packed regions plus margin."""
    e0, n0, e1, n1 = playable().bounds
    lon, lat = zip(*[C.to_lonlat(e, n) for e in (e0 - MARGIN, e1 + MARGIN) for n in (n0 - MARGIN, n1 + MARGIN)])
    return min(lon), min(lat), max(lon), max(lat)


def tags_of(o):
    return {t.k: t.v for t in o.tags}


def read():
    zone = playable().buffer(MARGIN)
    shapely.prepare(zone)
    lon0, lat0, lon1, lat1 = bbox_filter()
    points, lines, areas = [], [], []
    wkb = osmium.geom.WKBFactory()
    broken = 0

    fp = osmium.FileProcessor(str(C.OSM)).with_locations().with_areas()
    for o in fp:
        if not len(o.tags):
            continue
        if o.is_node():
            if lon0 < o.lon < lon1 and lat0 < o.lat < lat1:
                t = tags_of(o)
                if POINT_KEYS & t.keys():
                    points.append((o.id, o.lon, o.lat, t))
        elif o.is_way():
            t = tags_of(o)
            is_line = bool(LINE_KEYS & t.keys()) or t.get("natural") == "tree_row" or t.get("power") in (
                "line", "minor_line") or "advertising" in t or t.get("amenity") == "bench"
            if not is_line:
                continue
            xy, ids = [], []
            for nd in o.nodes:
                if nd.location.valid():
                    xy.append((nd.location.lon, nd.location.lat))
                    ids.append(nd.ref)
            if len(xy) >= 2:
                lines.append((o.id, np.array(xy), np.array(ids, dtype=np.int64), t))
        elif o.is_area():
            t = tags_of(o)
            if not AREA_KEYS & t.keys():
                continue
            try:
                raw = wkb.create_multipolygon(o)
            except RuntimeError:  # osmium could not build a ring: counted and reported below
                broken += 1
                continue
            areas.append((("w" if o.from_way() else "r") + str(o.orig_id()), raw, t))
    print(f"read {len(points)} points, {len(lines)} lines, {len(areas)} areas, {broken} areas with broken rings")

    ll = np.array([(p[1], p[2]) for p in points])
    e, n = C.to_local(ll[:, 0], ll[:, 1])
    keep = shapely.contains_xy(zone, e, n)
    points = [(p[0], float(x), float(y), p[3]) for p, x, y, k in zip(points, e, n, keep) if k]

    out = []
    for wid, xy, ids, t in lines:
        p = np.column_stack(C.to_local(xy[:, 0], xy[:, 1]))
        if zone.intersects(shapely.LineString(p)):
            out.append((wid, p, ids, t))
    lines = out

    geoms = shapely.from_wkb([a[1] for a in areas])
    geoms = C.geom_to_local(geoms)
    bad = ~shapely.is_valid(geoms)
    geoms[bad] = shapely.make_valid(geoms[bad])
    keep = shapely.intersects(zone, geoms)
    areas = [(a[0], g, a[2]) for a, g, k in zip(areas, geoms, keep) if k]
    print(f"kept {len(points)} points, {len(lines)} lines, {len(areas)} areas ({int(bad.sum())} repaired)")
    return points, lines, areas


def build():
    CACHE.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for name, data in zip(("points", "lines", "areas"), read()):
        tmp = CACHE / f"osm_{name}.tmp"
        with open(tmp, "wb") as f:
            pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.rename(CACHE / f"osm_{name}.pkl")
    print(f"OSM read in {time.time() - t0:.0f} s")


def load(name):
    """name: points, lines or areas. Builds the cache when the OSM file is newer."""
    path = CACHE / f"osm_{name}.pkl"
    if not path.exists() or path.stat().st_mtime < C.OSM.stat().st_mtime:
        build()
    gc.disable()  # unpickling half a million small objects is much faster without the collector
    try:
        with open(path, "rb") as f:
            return pickle.load(f)
    finally:
        gc.enable()


if __name__ == "__main__":
    sys.exit(build())
