"""Read the LiDAR tiles as 2 km cells on the common 2 m grid, with margins, and derive relief features."""
import csv
from collections import defaultdict
from functools import lru_cache

import numpy as np
import rasterio
from scipy.ndimage import gaussian_filter

from common import CELL, DATA, NODATA_CM, TILE

N = int(TILE / CELL)          # pixels per cell side
SURVEY_ORDER = ["GSI", "GSI2", "WH", "CORK", "OPW", "NASC", "TII"]   # finest first


@lru_cache(None)
def index():
    """survey -> {(E0, N0): [(path, left, bottom, right, top), ...]} for tiles that hold data."""
    out = {s: defaultdict(list) for s in SURVEY_ORDER}
    for r in csv.DictReader(open(DATA / "lidar" / "index.csv")):
        if r["error"] or float(r["valid"]) == 0:
            continue
        l, b, rr, t = (float(r[k]) for k in ("left", "bottom", "right", "top"))
        p = DATA / "lidar" / r["survey"] / f"{r['name']}.tif"
        for e in range(int(l // TILE) * TILE, int(np.ceil(rr / TILE)) * TILE, TILE):
            for n in range(int(b // TILE) * TILE, int(np.ceil(t / TILE)) * TILE, TILE):
                out[r["survey"]][(e, n)].append((p, l, b, rr, t))
    return out


@lru_cache(64)
def raster(path):
    with rasterio.open(path) as r:
        z = r.read(1)
    return np.where(z == NODATA_CM, np.nan, z / 100).astype("float32")


def window(survey, left, top, width, height):
    """Heights for any rectangle (metres, snapped to the grid), NaN where the survey has nothing."""
    nx, ny = round(width / CELL), round(height / CELL)
    out = np.full((ny, nx), np.nan, "float32")
    right, bottom = left + width, top - height
    seen = set()
    for e in range(int(left // TILE) * TILE, int(np.ceil(right / TILE)) * TILE, TILE):
        for n in range(int(bottom // TILE) * TILE, int(np.ceil(top / TILE)) * TILE, TILE):
            for item in index()[survey].get((e, n), ()):
                if item[0] in seen:
                    continue
                seen.add(item[0])
                p, l, b, r, t = item
                x0, x1 = max(l, left), min(r, right)
                y0, y1 = max(b, bottom), min(t, top)
                if x1 <= x0 or y1 <= y0:
                    continue
                z = raster(p)
                sub = z[round((t - y1) / CELL):round((t - y0) / CELL), round((x0 - l) / CELL):round((x1 - l) / CELL)]
                i, j = round((top - y1) / CELL), round((x0 - left) / CELL)
                tgt = out[i:i + sub.shape[0], j:j + sub.shape[1]]
                np.copyto(tgt, sub, where=np.isfinite(sub))
    return out


def smooth(z, ok, metres):
    """Gaussian mean that ignores missing cells."""
    s = metres / CELL
    w = gaussian_filter(ok.astype("float32"), s)
    return gaussian_filter(np.where(ok, z, 0).astype("float32"), s) / np.maximum(w, 1e-3)


def features(z):
    """Relief channels for the detector: fine relief, broad relief, slope, valid mask."""
    ok = np.isfinite(z)
    base = np.nanmean(z) if ok.any() else 0.0
    z = np.where(ok, z - base, 0).astype("float32")
    fine, broad = smooth(z, ok, 12), smooth(z, ok, 40)
    zf = np.where(ok, z, broad)
    gy, gx = np.gradient(gaussian_filter(zf, 0.7), CELL)
    f = np.stack([np.clip((zf - fine) / 0.5, -4, 4), np.clip((zf - broad) / 1.5, -4, 4),
                  np.clip(np.hypot(gx, gy) * 3, 0, 4), ok.astype("float32")]).astype("float32")
    f[:3] *= ok
    return f
