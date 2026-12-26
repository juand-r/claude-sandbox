"""Shelters of stops that the map draws as small houses (building=yes) instead of roofs.  objects_traffic.py keeps things out of houses and so left their ready-made shelter out as well,
and what stood there was a shed with four walls.  Here they get the ready-made one; the shed goes (buildings_geom.stop_shelters()).  Called by objects_by_hand.py."""
import numpy as np
import shapely

import buildings_geom
import buildings_osm
import common
from objects_traffic import SHELTER, SHELTER_KINDS, shelter_box

NOT_TRAFFIC = ("service", "pedestrian", "rail")                    # an open side does not look for these
STANDS = 2.5                                                       # m, a shelter so near to the place is this one
ROW = 8.1                                                          # m, room for one ready-made shelter of 8 m: a long outline gets a row of them


def places(outlines, roads):
    """outlines: polygons; roads: lines of carriageways and tram tracks -> rows of east, north, open side (radians from east), length, width"""
    tree, rows = shapely.STRtree(roads), []
    for g in outlines:
        middle, along, length, width = shelter_box(g)
        side = np.array([-along[1], along[0]])
        ways = [roads[tree.nearest(shapely.Point(middle + s * side * (width / 2 + 1)))].distance(shapely.Point(middle + s * side * (width / 2 + 1))) for s in (1, -1)]
        front = side if ways[0] <= ways[1] else -side
        n = max(1, int(length / ROW))
        for k in range(n):
            e, north = middle + along * ((k + 0.5) / n - 0.5) * length
            rows.append((e, north, np.arctan2(front[1], front[0]), length / n, width))
    return rows


def add(shelters, finished):
    """finished: directions are compass bearings already, as in masts() of objects_by_hand.py"""
    pieces = buildings_geom.load()
    small = buildings_geom.stop_shelters(pieces)
    packed = common.packed()
    outlines = [p["poly"] for p in pieces if p["id"] in small and p["tags"].get("building") not in buildings_geom.HOVERING and packed.contains(p["poly"].centroid)]
    roads = [shapely.LineString(r["geom"]) for r in buildings_osm.load()["roads"] if r["class"] not in NOT_TRAFFIC]
    new = [(e, n, (90 - np.degrees(a)) % 360 if finished else a, length, width, SHELTER_KINDS["glass"], 0, 0) for e, n, a, length, width in places(outlines, roads)
           if not (np.hypot(shelters["e"] - e, shelters["n"] - n) < STANDS).any()]
    print(f"shelter: {len(new)} new for {len(outlines)} shelters of stops that the map draws as houses")
    return np.concatenate([shelters, np.array(new, SHELTER)])
