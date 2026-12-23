"""Measurements of the land for every townland: terrain, land cover, coast, monuments.

Writes data/derived/land.pkl (one row per townland) and the national rasters it used.
"""
import sys

import numpy as np
import pandas as pd
import rasterio
import rasterio.features
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, uniform_filter

import coverage
import names
from common import DATA, ITM

G = 30                       # metres
L, T = coverage.LEFT, coverage.TOP
SHAPE = ((T - coverage.BOTTOM) // G, (coverage.RIGHT - L) // G)
TR = from_origin(L, T, G, G)
COVER = {"trees": 10, "grass": 30, "crops": 40, "built": 50, "bare": 60, "water": 80, "wetland": 90}


def mosaic(kind, resampling, dtype):
    out = np.zeros(SHAPE, dtype)
    for p in sorted((DATA / "terrain" / kind).glob("*.tif")):
        with rasterio.open(p) as r:
            part = np.zeros(SHAPE, dtype)
            reproject(rasterio.band(r, 1), part, dst_transform=TR, dst_crs=ITM, resampling=resampling, num_threads=4)
        out = np.where(part != 0, part, out)
    return out


def rasters():
    f = DATA / "derived" / "land_rasters.npz"
    if not f.exists():
        np.savez(f, dem=mosaic("dem", Resampling.bilinear, "float32"), cover=mosaic("cover", Resampling.nearest, "uint8"))
    z = np.load(f)
    return z["dem"], z["cover"]


def coast_km(t, geom, dem, k=4):
    """Distance of each townland's centre from the sea or a tidal river, on a 120 m grid.

    Sea is the one large connected area at height 0 outside the townlands, so that lakes and
    Northern Ireland, which are not in the townland map either, do not count as sea.
    """
    dem = dem[::k, ::k]
    tr = from_origin(L, T, G * k, G * k)
    land = rasterio.features.rasterize(((g, 1) for g in geom), dem.shape, transform=tr, dtype="uint8") > 0
    part, _ = label(~land & (dem <= 0))
    size = np.bincount(part.ravel()); size[0] = 0
    away = distance_transform_edt(part != size.argmax()) * G * k / 1000
    i = ((T - t.cy.values) / (G * k)).astype(int).clip(0, dem.shape[0] - 1)
    j = ((t.cx.values - L) / (G * k)).astype(int).clip(0, dem.shape[1] - 1)
    return away[i, j]


def fix_coast():
    """The first version took lakes and Northern Ireland for sea; replace that column, keep the old one."""
    f = DATA / "derived" / "land.pkl"
    d = pd.read_pickle(f)
    if "coast_km_first" in d:
        raise SystemExit("already replaced")
    t, _, _, geom = names.load()
    d["coast_km_first"] = d.coast_km
    d["coast_km"] = coast_km(t, geom, rasters()[0])
    d.to_pickle(f)
    print(d[["coast_km_first", "coast_km"]].describe().round(1).to_string())


def build():
    t, _, _, geom = names.load()
    dem, cover = rasters()
    n = len(t)
    lab = rasterio.features.rasterize(((g, i + 1) for i, g in enumerate(geom)), SHAPE, transform=TR, dtype="int32")
    near = rasterio.features.rasterize(((g.buffer(150), i + 1) for i, g in enumerate(geom)), SHAPE, transform=TR, dtype="int32")
    size = np.maximum(np.bincount(lab.ravel(), minlength=n + 1)[1:], 1)
    mean = lambda a: np.bincount(lab.ravel(), a.ravel().astype("float64"), minlength=n + 1)[1:] / size
    gy, gx = np.gradient(dem, G)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    d = pd.DataFrame({"height": mean(dem), "slope": mean(slope)})
    # a circle would be nicer than a square window, but the difference is small at this scale
    for name, m in (("rel500", 500), ("rel2000", 2000)):
        w = int(2 * m / G) | 1
        d[name] = mean(dem - uniform_filter(dem, w))
    lo, hi = np.full(n + 1, np.inf), np.full(n + 1, -np.inf)
    np.minimum.at(lo, lab.ravel(), dem.ravel()); np.maximum.at(hi, lab.ravel(), dem.ravel())
    d["range"] = np.where(np.isfinite(hi - lo), hi - lo, 0)[1:]      # one islet is smaller than a grid cell
    curv = gaussian_filter(dem, 8) - dem                     # positive in valleys, negative on crests
    d["hollow"] = mean(np.clip(curv, 0, None))
    d["crest"] = mean(np.clip(-curv, 0, None))
    d["flat"] = mean(slope < 1.0)
    for c, v in COVER.items():
        d[c] = mean(cover == v)
    d["water_near"] = np.bincount(near[cover == 80], minlength=n + 1)[1:] / np.maximum(np.bincount(near.ravel(), minlength=n + 1)[1:], 1)
    d["coast_km"] = coast_km(t, geom, dem)
    d["log_area"] = np.log(t.ha.values)
    per = np.array([g.length for g in geom])
    d["compact"] = 4 * np.pi * t.ha.values * 1e4 / per ** 2
    d.to_pickle(DATA / "derived" / "land.pkl")
    print(d.describe().T[["mean", "std", "min", "max"]].round(2).to_string())


if __name__ == "__main__":
    fix_coast() if sys.argv[1:] == ["fix-coast"] else build()
