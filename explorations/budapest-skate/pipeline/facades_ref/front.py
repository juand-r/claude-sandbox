"""Length of the street front of a building, from its OpenStreetMap outline.

usage: front.py "Andrássy út" 9 [number ...]
"""
import pickle
import sys
from functools import lru_cache

import numpy as np
import shapely

import commons as C
import houses as H

MERGE = np.radians(9)          # sides that turn less than this are one front


@lru_cache(maxsize=1)
def streets():
    with open(C.CACHE / "osm_streets.pkl", "rb") as f:
        return pickle.load(f)


@lru_cache(maxsize=1)
def index():
    return H.osm_index()


@lru_cache(maxsize=1)
def by_id():
    with open(C.CACHE / "osm_houses.pkl", "rb") as f:
        return {h["id"]: h for h in pickle.load(f)}


def sides(poly):
    """Outer sides as (p0, p1) with nearly straight neighbours merged."""
    ring = np.array(poly.exterior.coords)[:-1]
    if not poly.exterior.is_ccw:
        ring = ring[::-1]
    d = np.roll(ring, -1, 0) - ring
    keep = np.hypot(*d.T) > 0.05
    ring, d = ring[keep], d[keep]
    a = np.arctan2(d[:, 1], d[:, 0])
    turn = np.abs((a - np.roll(a, 1) + np.pi) % (2 * np.pi) - np.pi)
    corners = np.flatnonzero(turn > MERGE)
    if len(corners) < 2:
        return []
    return [(ring[i], ring[j]) for i, j in zip(corners, np.roll(corners, -1))]


def fronts(h, street, max_dist=45.0):
    """Sides of building h that look at the street: list of (length, distance to the axis, p0, p1), longest first."""
    poly = max(shapely.get_parts(h["geom"]), key=lambda g: g.area)
    lines = shapely.MultiLineString([l for l in streets()[street]])
    out = []
    for p0, p1 in sides(poly):
        length = np.hypot(*(p1 - p0))
        if length < 4:
            continue
        mid = (p0 + p1) / 2
        q = np.array(shapely.shortest_line(shapely.Point(mid), lines).coords[-1])
        to = q - mid
        dist = np.hypot(*to)
        n = np.array([p1[1] - p0[1], p0[0] - p1[0]]) / length       # outward normal of a counter-clockwise ring
        if dist < max_dist and n @ to / (dist + 1e-9) > 0.8:
            out.append((length, dist, p0, p1))
    return sorted(out, key=lambda t: -t[0])


def main():
    street = sys.argv[1]
    for n in sys.argv[2:]:
        h = H.match((street, n), index())
        if h is None:
            print(street, n, "not in OpenStreetMap")
            continue
        print(street, n, h["id"], "levels", h["tags"].get("building:levels"), "height", h["tags"].get("height"),
              "fronts", [(round(f[0], 1), round(f[1], 1)) for f in fronts(h, street)])


if __name__ == "__main__":
    main()
