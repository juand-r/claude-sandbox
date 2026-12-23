"""Step 2 of the ground partition: how green is the ground, seen by Sentinel-2.

OpenStreetMap leaves many courtyards, plots and factory yards without any land cover. The vegetation index
(NDVI) of cloud-free Sentinel-2 pictures tells which of them are green. Two averages are made:
  leaf_on   May to August: trees and grass are green
  leaf_off  late February to mid March: trees are bare, so the index shows the grass (or the paving) under them
Result: RAW/ground/ndvi.npz with float32 grids of 10 m (index [row, col], row 0 is the southern edge).
"""
import os

import numpy as np
import rasterio
import rasterio.warp
import requests
from rasterio.transform import from_origin
from rasterio.windows import from_bounds

from common import PROJ, RAW, USER_AGENT, core

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")      # one request less for each file
os.environ.setdefault("GDAL_HTTP_USERAGENT", USER_AGENT)

OUT = RAW / "ground" / "ndvi.npz"
STAC = "https://earth-search.aws.element84.com/v1/collections/sentinel-2-c1-l2a/items/"
SCENES = {
    "leaf_on": ["S2C_T34TCT_20250615T095047_L2A", "S2C_T34TCT_20250622T094050_L2A", "S2C_T34TCT_20250702T094650_L2A",
                "S2B_T34TCT_20260503T094150_L2A", "S2B_T34TCT_20260526T095022_L2A", "S2A_T34TCT_20260629T094441_L2A"],
    "leaf_off": ["S2C_T34TCT_20260227T094032_L2A", "S2B_T34TCT_20260307T095026_L2A", "S2A_T34TCT_20260314T095049_L2A"],
}
CELL = 10.0
MARGIN = 2000.0


def _grid():
    e0, n0, e1, n1 = core().bounds
    e0, n0 = (np.floor((v - MARGIN) / CELL) * CELL for v in (e0, n0))
    e1, n1 = (np.ceil((v + MARGIN) / CELL) * CELL for v in (e1, n1))
    return e0, n0, int((e1 - e0) / CELL), int((n1 - n0) / CELL)


def _band(href, scale, offset):
    """One band of one scene, resampled to the local grid, as reflectance (NaN where the scene has no data)."""
    e0, n0, nx, ny = _grid()
    dst_transform = from_origin(e0, n0 + ny * CELL, CELL, CELL)
    with rasterio.open("/vsicurl/" + href) as src:
        bounds = rasterio.warp.transform_bounds(PROJ, src.crs, e0, n0, e0 + nx * CELL, n0 + ny * CELL)
        win = from_bounds(*bounds, src.transform).round_offsets().round_lengths()
        win = win.intersection(rasterio.windows.Window(0, 0, src.width, src.height))
        a = src.read(1, window=win).astype(np.float32)
        a[a == (src.nodata or 0)] = np.nan
        out = np.full((ny, nx), np.nan, np.float32)
        rasterio.warp.reproject(a, out, src_transform=src.window_transform(win), src_crs=src.crs, src_nodata=np.nan,
                                dst_transform=dst_transform, dst_crs=PROJ, dst_nodata=np.nan,
                                resampling=rasterio.warp.Resampling.bilinear)
    return out[::-1] * scale + offset


def build():
    e0, n0, nx, ny = _grid()
    result = {"e0": e0, "n0": n0, "cell": CELL}
    for season, scenes in SCENES.items():
        stack = []
        for name in scenes:
            item = requests.get(STAC + name, headers={"User-Agent": USER_AGENT}, timeout=60)
            item.raise_for_status()
            assets = item.json()["assets"]
            band = {}
            for key in ("red", "nir"):
                info = assets[key]["raster:bands"][0]
                band[key] = _band(assets[key]["href"], info.get("scale", 1e-4), info.get("offset", 0.0))
            ndvi = (band["nir"] - band["red"]) / np.maximum(band["nir"] + band["red"], 0.02)
            print(name, "mean NDVI %.3f" % np.nanmean(ndvi), "missing %.3f" % np.mean(np.isnan(ndvi)))
            stack.append(np.clip(ndvi, -1, 1))
        result[season] = np.nanmedian(np.stack(stack), 0).astype(np.float32)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, **result)


def load():
    if not OUT.exists():
        build()
    with np.load(OUT) as z:
        return {k: z[k] for k in z.files}


def sample(grid, name, e, n):
    """Bilinear value of one of the averages at (e, n)."""
    a = grid[name]
    x = np.clip((np.asarray(e) - float(grid["e0"])) / float(grid["cell"]) - 0.5, 0, a.shape[1] - 1.001)
    y = np.clip((np.asarray(n) - float(grid["n0"])) / float(grid["cell"]) - 0.5, 0, a.shape[0] - 1.001)
    i, j = x.astype(int), y.astype(int)
    fx, fy = x - i, y - j
    return (a[j, i] * (1 - fx) * (1 - fy) + a[j, i + 1] * fx * (1 - fy)
            + a[j + 1, i] * (1 - fx) * fy + a[j + 1, i + 1] * fx * fy)


if __name__ == "__main__":
    build()
