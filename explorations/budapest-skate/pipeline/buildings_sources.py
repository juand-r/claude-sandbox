"""Step 3 of the building model: what the outside sources say about the height of every piece.

Writes BUILD/buildings_cache/sources.npz: one float32 array per column, in the order of geom.pkl.
  ua_share, ua_mean, ua_p50, ua_max, ua_core   Urban Atlas 2012 (share of cells with a height; class middles in metres)
  ua_ctx40, ua_ctx120                          the same, averaged over the surroundings
  glo_mean, glo_max                            Copernicus GLO-30 surface minus bare ground (only for comparison)
  wsf                                          World Settlement Footprint 3D
  eub_h, eub_f, eub_overlap                    EUBUCCO height and floors
  bfp_h, gba_h                                 3D-GloBFP and GlobalBuildingAtlas (the latter only for comparison)
"""
import subprocess

import duckdb
import numpy as np
import pyproj
import rasterio
import rasterio.features
import shapely
from rasterio.transform import from_origin
from scipy import ndimage
from shapely import STRtree

import buildings_fetch
import buildings_geom
import buildings_osm
import common

OUT = buildings_osm.CACHE / "sources.npz"
GROUND = common.RAW / "terrain" / "gedtm30_window.tif"

# Middle of each height class of the Urban Atlas service (0 = no building).
UA_MIDDLE = np.array([0, 3, 5, 7, 9, 12.5, 17.5, 25, 45, 80, 120], np.float32)
BLOCK, CELL = 2048, 2.0      # the city is sampled in blocks of 2048 m on a 2 m grid


class Raster:
    """A raster in its own projection that can be sampled at local coordinates."""

    def __init__(self, array, left, top, dx, dy, crs):
        self.a, self.left, self.top, self.dx, self.dy = array, left, top, dx, dy
        self.t = pyproj.Transformer.from_crs(common.PROJ, crs, always_xy=True)

    def _cell(self, e, n):
        x, y = self.t.transform(e, n)
        return (x - self.left) / self.dx, (self.top - y) / self.dy

    def nearest(self, e, n):
        i, j = self._cell(e, n)
        i, j = np.floor(i).astype(int), np.floor(j).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < self.a.shape[1]) & (j < self.a.shape[0])
        out = np.zeros(len(i), self.a.dtype)
        out[ok] = self.a[j[ok], i[ok]]
        return out

    def bilinear(self, e, n):
        i, j = self._cell(e, n)
        return ndimage.map_coordinates(self.a, [j - 0.5, i - 0.5], order=1, mode="nearest")


def urban_atlas():
    with rasterio.open(buildings_fetch.urban_atlas()) as r:
        a = r.read(1)
        a[a > 10] = 0
        return Raster(a, r.bounds.left, r.bounds.top, *r.res, 3035)


def urban_atlas_context(ua, metres):
    """Mean height of the built cells within a circle-like window."""
    h = UA_MIDDLE[ua.a]
    s = metres / ua.dx / 2
    top, low = ndimage.gaussian_filter(h, s), ndimage.gaussian_filter((ua.a > 0).astype(np.float32), s)
    return Raster(np.where(low > 0.01, top / np.maximum(low, 0.01), 0).astype(np.float32), ua.left, ua.top, ua.dx, ua.dy, 3035)


def surface_minus_ground():
    """GLO-30 minus GEDTM30. Both use the same cells of one arc second, so no resampling is needed."""
    west, east = (rasterio.open(p) for p in buildings_fetch.glo30())
    dsm = np.maximum(west.read(1), east.read(1))          # each window is filled with 0 outside its tile
    with rasterio.open(GROUND) as r:                      # downloaded by terrain_dem.py; its values are metres although the file declares a scale
        w = r.window(*west.bounds).round_offsets().round_lengths()
        ground = r.read(1, window=w)
        assert ground.shape == dsm.shape and abs(r.window_bounds(w)[0] - west.bounds.left) < 1e-6
    return Raster((dsm - ground).astype(np.float32), west.bounds.left, west.bounds.top, *west.res, 4326)


def wsf3d():
    with rasterio.open(buildings_fetch.wsf3d()) as r:
        a = r.read(1).astype(np.float32)
        a[a < 0] = 0
        return Raster(a * 0.1, r.bounds.left, r.bounds.top, *r.res, 4326)


def label_blocks(polys):
    """Yield (piece number, e, n, on the edge?) for all 2 m cells inside pieces, block by block."""
    tree = STRtree(polys)
    x0, y0, x1, y1 = shapely.total_bounds(polys)
    size = int(BLOCK / CELL)
    for by in np.arange(np.floor(y0 / BLOCK), np.floor(y1 / BLOCK) + 1) * BLOCK:
        for bx in np.arange(np.floor(x0 / BLOCK), np.floor(x1 / BLOCK) + 1) * BLOCK:
            hit = tree.query(shapely.box(bx, by, bx + BLOCK, by + BLOCK))
            if not len(hit):
                continue
            lab = rasterio.features.rasterize(((polys[k], int(k) + 1) for k in hit), (size, size), transform=from_origin(bx, by + BLOCK, CELL, CELL), dtype=np.int32)
            j, i = np.nonzero(lab)
            if len(i):
                inner = ndimage.minimum_filter(lab, 3) == ndimage.maximum_filter(lab, 3)
                yield lab[j, i] - 1, bx + CELL * (i + .5), by + BLOCK - CELL * (j + .5), inner[j, i]


def _match(polys, other, value):
    """Overlap-weighted mean of another data set's values for each piece, and the covered share."""
    good = np.isfinite(value)
    other, value = shapely.buffer(other[good], 0), value[good]      # buffer(0) repairs self-touching outlines
    i, j = STRtree(other).query(polys, predicate="intersects")
    w = shapely.area(shapely.intersection(polys[i], other[j]))
    total = np.bincount(i, w, len(polys))
    mean = np.bincount(i, w * value[j], len(polys)) / np.where(total > 0, total, np.nan)
    share = total / shapely.area(polys)
    return np.where(share > 0.3, mean, np.nan).astype(np.float32), share.astype(np.float32)


def _parquet(path, columns):
    c = duckdb.connect()
    c.sql("INSTALL spatial; LOAD spatial")
    d = c.sql(f"SELECT {columns} FROM '{path}'").fetchnumpy()
    return shapely.from_wkb(np.array([bytes(b) for b in d["wkb"]], dtype=object)), d


def eubucco(polys):
    g, d = _parquet(buildings_fetch.eubucco(), "ST_AsWKB(geometry) wkb, CAST(height AS DOUBLE) h, CAST(floors AS DOUBLE) f")
    t = pyproj.Transformer.from_crs(3035, common.PROJ, always_xy=True)
    g = shapely.transform(g, lambda a: np.column_stack(t.transform(a[:, 0], a[:, 1])))
    h, share = _match(polys, g, np.ma.filled(d["h"], np.nan).astype(float))
    f, _ = _match(polys, g, np.ma.filled(d["f"], np.nan).astype(float))
    return h, f, share


def globfp_shapes():
    """Polygons and heights of 3D-GloBFP in the area, read with ogr2ogr so that no extra package is needed."""
    shapes, heights = [], []
    box = [str(v) for v in (buildings_fetch.LON0, buildings_fetch.LAT0, buildings_fetch.LON1, buildings_fetch.LAT1)]
    for shp in buildings_fetch.globfp():
        out = buildings_osm.CACHE / f"globfp_{shp.parent.name}.csv"
        if not out.exists():
            subprocess.run(["ogr2ogr", "-f", "CSV", "-spat", *box, "-select", "Height", "-lco", "GEOMETRY=AS_WKT", str(out), str(shp)], check=True)
        d = duckdb.connect().sql(f"SELECT * FROM read_csv('{out}', header=true, columns={{'wkt': 'VARCHAR', 'h': 'DOUBLE'}})").fetchnumpy()
        shapes.append(common.geom_to_local(shapely.from_wkt(d["wkt"].astype(object))))
        heights.append(np.ma.filled(d["h"], np.nan).astype(float))
    return np.concatenate(shapes), np.concatenate(heights)


def gba(polys):
    g, d = _parquet(buildings_fetch.gba(), "wkb, height")
    return _match(polys, common.geom_to_local(g), np.ma.filled(d["height"], np.nan).astype(float))[0]


def build(polys):
    n = len(polys)
    ua = urban_atlas()
    ctx = {f"ua_ctx{m}": urban_atlas_context(ua, m) for m in (40, 120)}
    glo, wsf = surface_minus_ground(), wsf3d()
    acc = {k: np.zeros(n) for k in ("cells", "ua_n", "ua_sum", "in_n", "in_sum", "glo_sum", "wsf_sum", *ctx)}
    hist = np.zeros((n, len(UA_MIDDLE)), np.int32)
    glo_max = np.full(n, -np.inf)
    for k, e, nn, inner in label_blocks(polys):
        c = ua.nearest(e, nn)
        h = UA_MIDDLE[c]
        acc["cells"] += np.bincount(k, minlength=n)
        np.add.at(hist, (k, c), 1)
        acc["ua_n"] += np.bincount(k, c > 0, n)
        acc["ua_sum"] += np.bincount(k, h, n)
        acc["in_n"] += np.bincount(k, inner & (c > 0), n)
        acc["in_sum"] += np.bincount(k, h * inner, n)
        z = glo.bilinear(e, nn)
        acc["glo_sum"] += np.bincount(k, z, n)
        np.maximum.at(glo_max, k, z)
        acc["wsf_sum"] += np.bincount(k, wsf.bilinear(e, nn), n)
        for name, r in ctx.items():
            acc[name] += np.bincount(k, r.bilinear(e, nn), n)
    cells = np.maximum(acc["cells"], 1)
    print(f"{(acc['cells'] == 0).sum()} pieces without a sample cell")
    built = hist[:, 1:]
    order = built.cumsum(1)
    half = (order >= np.maximum(order[:, -1:] / 2, 1)).argmax(1) + 1
    out = {
        "cells": acc["cells"], "ua_share": acc["ua_n"] / cells,
        "ua_mean": np.where(acc["ua_n"] > 0, acc["ua_sum"] / np.maximum(acc["ua_n"], 1), np.nan),
        "ua_core": np.where(acc["in_n"] > 0, acc["in_sum"] / np.maximum(acc["in_n"], 1), np.nan),
        "ua_p50": np.where(acc["ua_n"] > 0, UA_MIDDLE[half], np.nan),
        "ua_max": np.where(acc["ua_n"] > 0, UA_MIDDLE[len(UA_MIDDLE) - 1 - (hist[:, ::-1] > 0).argmax(1)], np.nan),
        "glo_mean": np.where(acc["cells"] > 0, acc["glo_sum"] / cells, np.nan), "glo_max": np.where(np.isfinite(glo_max), glo_max, np.nan),
        "wsf": acc["wsf_sum"] / cells, **{k: acc[k] / cells for k in ctx}}
    out["eub_h"], out["eub_f"], out["eub_overlap"] = eubucco(polys)
    out["bfp_h"], _ = _match(polys, *globfp_shapes())
    out["gba_h"] = gba(polys)
    return {k: np.asarray(v, np.float32) for k, v in out.items()}


def load():
    z = np.load(OUT)
    return {k: z[k] for k in z.files}


if __name__ == "__main__":
    pieces = buildings_geom.load()
    result = build(np.array([p["poly"] for p in pieces], dtype=object))
    np.savez_compressed(OUT, **result)
    for k, v in result.items():
        print(f"{k:12s} known {np.isfinite(v).mean():.2f}  median {np.nanmedian(v):.2f}  95% {np.nanpercentile(v, 95):.2f}")
