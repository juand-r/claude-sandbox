"""Download the outside data that the objects step needs (only what is missing). See docs/sources/objects.md.

Run: python pipeline/objects_fetch.py
"""
import math
import sys

import numpy as np
import rasterio
from rasterio.windows import Window

import common as C

# Canopy height at about 0.8 m, whole metres (Meta and WRI, version 2, CC BY 4.0). One file for each zoom 10 tile.
CANOPY_URL = ("/vsicurl/https://dataforgood-fb-data.s3.amazonaws.com/forests/v2/global/"
              "dinov3_global_chm_v2_ml3/chm/{key}.tif")
CANOPY_DIR = C.RAW / "canopy"
CANOPY_ZOOM = 10
CANOPY_MARGIN = 600.0  # metres around the core
BLOCK = 512
STRIP = 4 * BLOCK


def quadkey(x, y, zoom):
    return "".join(str(((x >> i) & 1) + 2 * ((y >> i) & 1)) for i in range(zoom - 1, -1, -1))


def mercator(lon, lat):
    r = 6378137.0
    return math.radians(lon) * r, math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * r


def canopy_bounds():
    """West, south, east, north of the area to fetch, in web mercator metres."""
    e0, n0, e1, n1 = C.core().bounds
    m = CANOPY_MARGIN
    corners = [C.to_lonlat(e, n) for e in (e0 - m, e1 + m) for n in (n0 - m, n1 + m)]
    pts = [mercator(*c) for c in corners]
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


def fetch_canopy():
    west, south, east, north = canopy_bounds()
    size = 2 * math.pi * 6378137.0 / 2 ** CANOPY_ZOOM
    half = math.pi * 6378137.0
    CANOPY_DIR.mkdir(exist_ok=True)
    for ty in range(int((half - north) / size), int((half - south) / size) + 1):
        for tx in range(int((west + half) / size), int((east + half) / size) + 1):
            key = quadkey(tx, ty, CANOPY_ZOOM)
            out = CANOPY_DIR / f"{key}.tif"
            if out.exists():
                print("have", out)
                continue
            clip_canopy(key, (west, south, east, north), out)


def clip_canopy(key, bounds, out):
    """Copy the part of one remote tile that lies in the bounds, strip by strip."""
    west, south, east, north = bounds
    part = out.with_suffix(".part.tif")
    with rasterio.open(CANOPY_URL.format(key=key)) as src:
        t = src.transform
        c0 = max(0, int((west - t.c) / t.a) // BLOCK * BLOCK)
        c1 = min(src.width, -(-int((east - t.c) / t.a) // BLOCK) * BLOCK)
        r0 = max(0, int((north - t.f) / t.e) // BLOCK * BLOCK)
        r1 = min(src.height, -(-int((south - t.f) / t.e) // BLOCK) * BLOCK)
        profile = dict(driver="GTiff", dtype="uint8", count=1, width=c1 - c0, height=r1 - r0, crs=src.crs,
                       transform=src.window_transform(Window(c0, r0, c1 - c0, r1 - r0)), tiled=True,
                       blockxsize=BLOCK, blockysize=BLOCK, compress="deflate")
        with rasterio.open(part, "w", **profile) as dst:
            for r in range(r0, r1, STRIP):
                h = min(STRIP, r1 - r)
                dst.write(src.read(1, window=Window(c0, r, c1 - c0, h)), 1, window=Window(0, r - r0, c1 - c0, h))
                print(key, f"{(r - r0 + h) / (r1 - r0):.0%}", flush=True)
    part.rename(out)


def main():
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MULTIRANGE="YES", GDAL_CACHEMAX=128,
                      GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="3", GDAL_HTTP_USERAGENT=C.USER_AGENT):
        fetch_canopy()


if __name__ == "__main__":
    sys.exit(main())
