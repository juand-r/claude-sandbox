"""Outlines of the landmarks in their own local frame (the frame of pipeline/kit: x right, y into the depth, main front towards -y)."""
import math
import pickle
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common
from sites import SITES

OSM = common.BUILD / "landmarks" / "osm.pkl"
PART_EDGE = 4.0            # a building part belongs to a landmark when its middle lies within this distance of the footprint


@lru_cache(maxsize=1)
def osm():
    """{"areas": [...], "lines": [...], "points": [...], "streets": [...]} from step 1."""
    with open(OSM, "rb") as f:
        return pickle.load(f)


@lru_cache(maxsize=1)
def by_id():
    out = {}
    for kind in ("areas", "lines", "points"):
        for item in osm()[kind]:
            out.setdefault(item["id"], item)
    return out


@lru_cache(maxsize=None)
def tree(kind):
    return shapely.STRtree([item["geom"] for item in osm()[kind]])


def near(kind, geom, predicate="intersects"):
    return [osm()[kind][i] for i in tree(kind).query(geom, predicate)]


class Frame:
    """Origin = middle of the smallest rectangle around the main footprints; front = compass bearing of the outward normal of the main facade."""

    def __init__(self, key):
        self.site = SITES[key]
        self.main = shapely.union_all([by_id()[i]["geom"] for i in self.site["main"]])
        middle = shapely.minimum_rotated_rectangle(self.main).centroid
        self.origin = np.array([middle.x, middle.y])
        self.front = self.site["front"]
        a = math.radians(self.front)
        self.x = np.array([-math.cos(a), math.sin(a)])
        self.y = np.array([-math.sin(a), -math.cos(a)])

    def local(self, points):
        d = np.asarray(points, float)[..., :2] - self.origin
        return np.stack([d @ self.x, d @ self.y], -1)

    def box(self, geom):
        """x0, y0, x1, y1 of a geometry in the local frame."""
        q = self.local(shapely.get_coordinates(geom))
        return [round(float(v), 1) for v in (*q.min(0), *q.max(0))]

    def parts(self):
        """OSM building parts that lie in the main footprint, highest first."""
        if not self.main.area:
            return []
        zone = shapely.buffer(self.main, PART_EDGE)
        found = [p for p in near("areas", zone) if "building:part" in p["tags"] and zone.contains(p["geom"].representative_point())]
        return sorted(found, key=lambda p: -metres(p["tags"].get("height")))


def metres(text):
    """Height tag -> metres; 0 when there is none."""
    return float(text.replace(",", ".").replace("m", "").split()[0]) if text else 0.0
