"""Footprints that OpenStreetMap lacks: Microsoft's machine-made outlines (from Overture Maps), kept only where two other sources agree.

About half of Microsoft's outlines without an OSM building are pools, terraces, lorries or houses that are gone. An outline is kept if
at least half of it lies on cells that the Urban Atlas of 2012 measured as buildings and if no trees stand on it (Meta canopy height,
RAW/canopy, fetched by the owner of the objects). Test: python buildings_extra.py test
Output: BUILD/buildings_cache/extra.pkl, pieces in the form buildings_geom.py uses.
"""
import pickle
import sys

import duckdb
import numpy as np
import pyproj
import rasterio
import shapely
import shapely.affinity
from shapely import STRtree

import buildings_fetch
import buildings_osm
import common

OUT = buildings_osm.CACHE / "extra.pkl"
CANOPY = [common.RAW / "canopy" / f"{q}.tif" for q in ("1202310303", "1202310312", "1202310321", "1202310330")]
MIN_AREA, MAX_AREA = 12.0, 400.0     # larger halls that no mapper has drawn have most likely been pulled down since
MIN_BUILT, MAX_CANOPY = 0.5, 2.0     # share of Urban Atlas building cells, mean canopy height in metres
GAP = 0.5                            # distance to OSM buildings
SHED_AREA = 45.0
# Areas in which such an outline is not a house.
EXCLUDE = {"landuse": {"construction", "brownfield", "railway", "cemetery", "basin", "landfill", "greenfield"},
           "leisure": {"swimming_pool", "pitch", "track", "playground", "water_park", "marina"}, "natural": {"water", "wetland"},
           "amenity": {"parking", "grave_yard", "fountain"}, "railway": {"platform"}}


def outlines():
    c = duckdb.connect()
    rows = c.sql(f"SELECT id, wkb FROM '{buildings_fetch.overture()}' WHERE sources[1].dataset LIKE 'Microsoft%'").fetchall()
    g = common.geom_to_local(shapely.from_wkb([r[1] for r in rows]))
    core = common.core()
    shapely.prepare(core)
    keep = shapely.contains(core, shapely.centroid(g)) & (shapely.get_type_id(g) == 3)
    return np.array([r[0] for r in rows])[keep], g[keep]


class Evidence:
    """Share of built cells and mean canopy height inside polygons."""

    def __init__(self):
        with rasterio.open(buildings_fetch.urban_atlas()) as r:
            self.ua, self.ua_box = r.read(1), r.bounds
        self.to_ua = pyproj.Transformer.from_crs(common.PROJ, 3035, always_xy=True)
        self.to_canopy = pyproj.Transformer.from_crs(common.PROJ, 3857, always_xy=True)
        self.canopy = []
        for f in CANOPY:
            with rasterio.open(f) as r:
                self.canopy.append((r.bounds, r.res, r.read(1)))

    def points(self, x, y):
        a, b = self.to_ua.transform(x, y)
        built = self.ua[((self.ua_box.top - b) / 10).astype(int), ((a - self.ua_box.left) / 10).astype(int)] <= 10
        a, b = self.to_canopy.transform(x, y)
        tree = np.zeros(len(x))
        for box, res, img in self.canopy:
            m = (a >= box.left) & (a < box.right) & (b > box.bottom) & (b <= box.top)
            tree[m] = img[((box.top - b[m]) / res[1]).astype(int), ((a[m] - box.left) / res[0]).astype(int)]
        return built, tree

    def polygons(self, polys, side=5):
        """Means over a side x side pattern of points in the turned bounding box."""
        corner = shapely.get_coordinates(shapely.oriented_envelope(polys)).reshape(-1, 5, 2)
        s = (np.arange(side) + 0.5) / side
        idx, xy = [], []
        for u in s:
            for v in s:
                p = corner[:, 0] + (corner[:, 1] - corner[:, 0]) * u + (corner[:, 3] - corner[:, 0]) * v
                inside = np.flatnonzero(shapely.contains_xy(polys, p[:, 0], p[:, 1]))
                idx.append(inside)
                xy.append(p[inside])
        idx, xy = np.concatenate(idx), np.concatenate(xy)
        built, tree = self.points(xy[:, 0], xy[:, 1])
        n = np.maximum(np.bincount(idx, minlength=len(polys)), 1)
        return np.bincount(idx, built, len(polys)) / n, np.bincount(idx, tree, len(polys)) / n


def build():
    ids, g = outlines()
    data = buildings_osm.load()
    osm = np.array([b["geom"] for b in data["buildings"]], dtype=object)
    built, tree = Evidence().polygons(g)
    area = shapely.area(g)
    ok = (area >= MIN_AREA) & (area <= MAX_AREA) & (built >= MIN_BUILT) & (tree < MAX_CANOPY)
    near, _ = STRtree(osm).query(g, predicate="dwithin", distance=GAP)
    ok[near] = False
    bad = np.array([a["geom"] for a in data["landuse"] if any(a["tags"].get(k) in v for k, v in EXCLUDE.items())], dtype=object)
    hit, _ = STRtree(bad).query(shapely.centroid(g), predicate="within")
    ok[hit] = False
    print(f"{len(g)} outlines without an OSM building in the core, {ok.sum()} kept")
    return [{"id": f"ms{i}", "geom": q, "tags": t, "own": t, "parent": f"ms{i}", "piece": "outline"}
            for i, q, a in zip(ids[ok], g[ok], area[ok]) for t in [{"building": "shed" if a < SHED_AREA else "yes", "source": "microsoft"}]]


def test():
    """How sure are the kept outlines? Same filter on OSM buildings (all real) and on outlines pushed aside to free ground (none real)."""
    _, g = outlines()
    core = common.core()
    shapely.prepare(core)
    osm = np.array([b["geom"] for b in buildings_osm.load()["buildings"] if b["kind"] == "building"], dtype=object)
    osm = osm[shapely.contains(core, shapely.centroid(osm))]
    rng = np.random.default_rng(1)
    turn, away = rng.uniform(0, 2 * np.pi, len(g)), np.sqrt(shapely.area(g)) + rng.uniform(4, 12, len(g))
    free = np.array([shapely.affinity.translate(p, d * np.cos(t), d * np.sin(t)) for p, t, d in zip(g, turn, away)], dtype=object)
    hit, _ = STRtree(np.concatenate([osm, g])).query(free, predicate="intersects")
    free = np.delete(free, np.unique(hit))
    ev = Evidence()

    def rate(polys, lo, hi):
        a = shapely.area(polys)
        p = polys[(a >= lo) & (a < hi)]
        built, tree = ev.polygons(p)
        return ((built >= MIN_BUILT) & (tree < MAX_CANOPY)).mean(), len(p)

    for lo, hi in ((12, 20), (20, 40), (40, 80), (80, 200), (200, 400)):
        ms, n = rate(g, lo, hi)
        real, gone = rate(osm, lo, hi)[0], rate(free, lo, hi)[0]
        share = np.clip((ms - gone) / (real - gone), 0, 1)
        print(f"{lo}-{hi} m2: {n} outlines, pass rate {ms:.2f}, OSM buildings {real:.2f}, free ground {gone:.2f}; "
              f"real among the kept: {min(1, share * real / ms):.2f}")


def load():
    with open(OUT, "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        test()
    else:
        with open(OUT, "wb") as f:
            pickle.dump(build(), f)
