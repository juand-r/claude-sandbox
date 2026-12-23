"""The satellite elevation models: download, height system, resampling to the terrain grid.

- GEDTM30 v1.2: global bare-earth model, 30 m, made from satellite models and laser heights by machine learning.
- Copernicus GLO-30: global surface model, 30 m, with houses and trees.
- EGM2008: the geoid, turns heights above the ellipsoid (laser, GPS) into heights above sea level. In Budapest it differs
  from the Hungarian height system (EOMA, "above the Baltic") by 2-5 cm only.
"""
import subprocess
from functools import lru_cache

import numpy as np
import rasterio
from scipy import ndimage

from common import BUILD, RAW, USER_AGENT, to_lonlat
from terrain import CELL, E0, N0, NX, NY

DIR = RAW / "terrain"
CACHE = BUILD / "terrain_cache"
WINDOW = (18.55, 47.15, 19.53, 47.85)  # west, south, east, north: 60 km around the city
GLO = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N47_00_E0{0}_00_DEM/" \
      "Copernicus_DSM_COG_10_N47_00_E0{0}_00_DEM.tif"
SOURCES = {
    "gedtm30": ["https://s3.opengeohub.org/global/dtm/v1.2/"
                "gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v1.2.tif"],
    "glo30": [GLO.format(18), GLO.format(19)],
    "egm2008": ["https://cdn.proj.org/us_nga_egm08_25.tif"],
}
# GEDTM30 declares a scale of 0.1, but its numbers are already metres (checked: Janos-hegy reads about 520).


def path(name):
    return DIR / f"{name}_window.tif"


def fetch():
    """Cut the window out of each online file. Files that are there are kept."""
    DIR.mkdir(parents=True, exist_ok=True)
    env = {"GDAL_HTTP_USERAGENT": USER_AGENT, "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
           "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif"}
    w, s, e, n = WINDOW
    if any(not path(k).exists() for k in SOURCES):
        for name, urls in SOURCES.items():
            if path(name).exists():
                continue
            vrt = DIR / f"{name}.vrt"
            opts = [x for k, v in env.items() for x in ("--config", k, v)]
            subprocess.run(["gdalbuildvrt", "-q", *opts, str(vrt), *("/vsicurl/" + u for u in urls)], check=True)
            subprocess.run(["gdal_translate", "-q", *opts, "-projwin", str(w), str(n), str(e), str(s),
                            "-co", "COMPRESS=DEFLATE", str(vrt), str(path(name))], check=True)


@lru_cache(maxsize=4)
def _load(name):
    with rasterio.open(path(name)) as d:
        a = d.read(1).astype(np.float32)
        if d.nodata is not None and np.any(a == d.nodata):
            raise ValueError(f"{name} has gaps in the window")
        return a, ~d.transform


def sample(name, lon, lat, order=1):
    """Value of an elevation file at longitude and latitude."""
    a, t = _load(name)
    c, r = t * (np.asarray(lon, dtype=np.float64), np.asarray(lat, dtype=np.float64))
    return ndimage.map_coordinates(a, [np.atleast_1d(r) - 0.5, np.atleast_1d(c) - 0.5], order=order, mode="nearest")


def geoid(lon, lat):
    """Height of sea level above the ellipsoid."""
    return sample("egm2008", lon, lat)


def resample(name, e0, n0, cell, nx, ny):
    """A model on a node grid in local metres, cubic."""
    out = np.empty((ny, nx), np.float32)
    e = e0 + cell * np.arange(nx)
    for j0 in range(0, ny, 256):
        n = n0 + cell * np.arange(j0, min(j0 + 256, ny))
        lon, lat = to_lonlat(*np.meshgrid(e, n))
        out[j0:j0 + 256] = sample(name, lon.ravel(), lat.ravel(), order=3).reshape(lon.shape)
    return out


def model_grid(name, smooth_m=0.0):
    """A satellite model on the terrain grid, cached. smooth_m: standard deviation of a Gauss filter in metres."""
    f = CACHE / f"{name}_8m.npy"
    if not f.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        np.save(f, resample(name, E0, N0, CELL, NX, NY))
    h = np.load(f)
    return ndimage.gaussian_filter(h, smooth_m / CELL, mode="nearest") if smooth_m else h


if __name__ == "__main__":
    fetch()
    for k in ("gedtm30", "glo30"):
        g = model_grid(k)
        print(k, g.shape, g.min(), g.max())
