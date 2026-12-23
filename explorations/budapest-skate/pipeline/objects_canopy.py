"""Canopy height rasters in local coordinates, cut by region from RAW/canopy (see objects_fetch.py)."""
from functools import lru_cache

import numpy as np
import rasterio
import rasterio.merge
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject

import common as C

CANOPY_DIR = C.RAW / "canopy"
PIXEL = 0.8  # metres, about the native ground resolution at this latitude


@lru_cache(maxsize=1)
def sources():
    files = sorted(CANOPY_DIR.glob("[0-9]*[0-9].tif"))
    if len(files) != 4:
        raise FileNotFoundError(f"{CANOPY_DIR} must hold 4 canopy tiles, found {len(files)}: run objects_fetch.py")
    return [rasterio.open(f) for f in files]


def window(e0, n0, e1, n1, pixel=PIXEL, resampling=Resampling.bilinear):
    """Canopy height in metres, float32 [rows, cols], row 0 is the NORTH edge, for a rectangle in local metres."""
    cols, rows = round((e1 - e0) / pixel), round((n1 - n0) / pixel)
    out = np.zeros((rows, cols), np.float32)
    transform = from_origin(e0, n1, pixel, pixel)
    for src in sources():
        part = np.full((rows, cols), -1, np.float32)
        reproject(rasterio.band(src, 1), part, dst_transform=transform, dst_crs=C.PROJ, dst_nodata=-1,
                  src_nodata=None, init_dest_nodata=True, resampling=resampling, num_threads=2)
        out = np.maximum(out, part)
    return out


def sample(img, e0, n1, e, n, pixel=PIXEL):
    """Values of a window image at points (nearest pixel), NaN outside."""
    c = np.floor((np.asarray(e) - e0) / pixel).astype(int)
    r = np.floor((n1 - np.asarray(n)) / pixel).astype(int)
    ok = (c >= 0) & (r >= 0) & (c < img.shape[1]) & (r < img.shape[0])
    v = np.full(len(c), np.nan, np.float32)
    v[ok] = img[r[ok], c[ok]]
    return v
