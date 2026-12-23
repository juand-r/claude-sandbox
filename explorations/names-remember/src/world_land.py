"""The land around every place of the test across languages (H6).

    python src/world_land.py measure K N   # blocks K, K+N, K+2N, ... -> data/world/land/<block>.npz; resumes
    python src/world_land.py ranks         # -> data/world/ranks/<language>.npy

Places are taken in blocks of 3 by 3 degrees, the tiles of ESA WorldCover. Terrain is the Copernicus 90 m model,
read tile by tile over the network and not kept.
"""
import http.client
import io
import json
import sys
import time
import urllib.error
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import rasterio

from common import DATA, request
from world_lists import LANGUAGES

W = DATA / "world"
LAND = W / "land"
DEM = "https://copernicus-dem-90m.s3.eu-central-1.amazonaws.com/{0}/{0}.tif"
COVER = "/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{}_Map.tif"
COVER_LEVEL = 2                                             # overview shrunk 8 times: 4500 cells for 3 degrees, about 74 m
COVER_CELLS = 4500
GDAL = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_USERAGENT="placename-lidar-research/0.1 (non-commercial research script)",
            GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2")
M_PER_DEG = 111_195.0
N = 1200                                                    # rows per degree in the terrain model
MARGIN = 100                                                # cells around a block: more than 8 km

TERRAIN = ["height", "above_300m", "above_1km", "above_3km", "above_8km", "slope_300m", "rough_1km", "rough_3km",
           "over_low_1km", "under_high_1km", "over_low_3km", "under_high_3km"]
KINDS = {"trees": [10], "grass": [20, 30], "crops": [40], "built": [50], "bare": [60, 70, 100], "wetland": [90, 95], "water": [80], "sea": []}
MEASURES = TERRAIN + [f"{k}_{r}" for r in ("500m", "2km") for k in KINDS]
NEIGHBOURS = 100


def dem_name(lat, lon):
    return f"Copernicus_DSM_COG_30_{'N' if lat >= 0 else 'S'}{abs(lat):02d}_00_{'E' if lon >= 0 else 'W'}{abs(lon):03d}_00_DEM"


def read_dem(name):
    for wait in (2, 5, 15, None):
        try:
            with request(DEM.format(name), 60) as r:
                raw = r.read()
            with rasterio.open(io.BytesIO(raw)) as d:
                return d.read(1)
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError, rasterio.errors.RasterioIOError):
            if wait is None:
                raise
            time.sleep(wait)


def terrain_grid(lat0, lon0, cells, pool, known):
    """Heights on a grid of 3 seconds north to south for the block and its margin; sea and missing tiles are 0.
    The first row and column of a tile are centred on its northern and western edge.

    cells: the one-degree cells that matter. The grid step east to west is that of the block's own latitude."""
    step = 1 if abs(lat0 + 1.5) < 50 else 2 if abs(lat0 + 1.5) < 70 else 4        # in 3-second cells
    H, V = 3 * N // step, 3 * N
    mx = MARGIN
    g = np.zeros((V + 2 * MARGIN, H + 2 * mx), np.float32)
    names = {c: dem_name(c[0], (c[1] + 180) % 360 - 180) for c in cells}
    want = {c: n for c, n in names.items() if n in known}
    for (la, lo), a in zip(want, pool.map(read_dem, want.values())):
        cols = np.minimum(np.round(np.arange(N // step) * a.shape[1] / (N // step)).astype(int), a.shape[1] - 1)
        a = a[:, cols]
        r0, c0 = MARGIN + (lat0 + 2 - la) * N, mx + (lo - lon0) * (N // step)
        r1, c1 = max(r0, 0), max(c0, 0)
        r2, c2 = min(r0 + N, g.shape[0]), min(c0 + N // step, g.shape[1])
        if r2 > r1 and c2 > c1:
            g[r1:r2, c1:c2] = a[r1 - r0:r2 - r0, c1 - c0:c2 - c0]
    return g, step


class Boxes:
    """Sums over rectangles of a grid from its running sums."""
    def __init__(self, a):
        self.s = np.zeros((a.shape[0] + 1, a.shape[1] + 1), np.int32 if a.dtype == bool else np.float64)
        s = self.s[1:, 1:]
        np.cumsum(a, 1, dtype=self.s.dtype, out=s)
        for i in range(1, len(s)):
            s[i] += s[i - 1]
        self.shape = a.shape

    def mean(self, r, c, ry, rx):
        r1, r2 = np.clip(r - ry, 0, self.shape[0]), np.clip(r + ry + 1, 0, self.shape[0])
        c1, c2 = np.clip(c - rx, 0, self.shape[1]), np.clip(c + rx + 1, 0, self.shape[1])
        s = self.s
        return (s[r2, c2] - s[r1, c2] - s[r2, c1] + s[r1, c1]) / ((r2 - r1) * (c2 - c1))


def crop(r, c, shape, ry, rx):
    """The part of a grid within reach of the given cells, and the cells counted from its corner."""
    r1, c1 = max(r.min() - ry, 0), max(c.min() - rx, 0)
    part = np.s_[r1:min(r.max() + ry + 1, shape[0]), c1:min(c.max() + rx + 1, shape[1])]
    return part, r - r1, c - c1


def cells_in(metres, dy, dx):
    return max(1, round(metres / dy)), max(1, round(metres / dx))


def extremes(g, r, c, ry, rx, chunk=3000):
    """Lowest and highest value of the window around each cell."""
    lo, hi = np.empty(len(r), np.float32), np.empty(len(r), np.float32)
    dr, dc = np.arange(-ry, ry + 1), np.arange(-rx, rx + 1)
    for i in range(0, len(r), chunk):
        rr = np.clip(r[i:i + chunk, None] + dr, 0, g.shape[0] - 1)[:, :, None]
        cc = np.clip(c[i:i + chunk, None] + dc, 0, g.shape[1] - 1)[:, None, :]
        w = g[rr, cc].reshape(len(rr), -1)
        lo[i:i + chunk], hi[i:i + chunk] = w.min(1), w.max(1)
    return lo, hi


def terrain_measures(g, step, lat0, lon0, lat, lon):
    dy = M_PER_DEG / N
    dx = dy * step * np.cos(np.radians(lat0 + 1.5))
    r, c = np.round((lat0 + 3 - lat) * N).astype(int) + MARGIN, np.round((lon - lon0) * N / step).astype(int) + MARGIN
    part, r, c = crop(r, c, g.shape, *(k + 2 for k in cells_in(8000, dy, dx)))
    g = g[part]
    base = float(g[r, c].mean())
    z = Boxes(g - base)
    zz = Boxes((g - base) ** 2)
    gy, gx = np.gradient(g, dy, dx)
    slope = Boxes(np.hypot(gy, gx))
    h = g[r, c] - base
    out = {"height": h + base, "slope_300m": slope.mean(r, c, *cells_in(300, dy, dx))}
    for m, n in ((300, "300m"), (1000, "1km"), (3000, "3km"), (8000, "8km")):
        k = cells_in(m, dy, dx)
        mean = z.mean(r, c, *k)
        out[f"above_{n}"] = h - mean
        if n in ("1km", "3km"):
            out[f"rough_{n}"] = np.sqrt(np.maximum(zz.mean(r, c, *k) - mean ** 2, 0))
            lo, hi = extremes(g, r, c, *k)
            out[f"over_low_{n}"], out[f"under_high_{n}"] = g[r, c] - lo, hi - g[r, c]
    return out


def cover_measures(cover, g, step, lat0, lon0, lat, lon):
    """Shares of each kind of cover. Water is sea where the terrain model has height 0; so is ground outside the map."""
    n = cover.shape[0]
    dy = 3 * M_PER_DEG / n
    dx = dy * np.cos(np.radians(lat0 + 1.5))
    r = np.clip(np.floor((lat0 + 3 - lat) * n / 3).astype(int), 0, n - 1)
    c = np.clip(np.floor((lon - lon0) * n / 3).astype(int), 0, n - 1)
    part, r, c = crop(r, c, cover.shape, *cells_in(2000, dy, dx))
    rows = MARGIN + np.round((np.arange(n)[part[0]] + 0.5) * 3 * N / n).astype(int)
    cols = MARGIN + np.round((np.arange(n)[part[1]] + 0.5) * 3 * N / step / n).astype(int)
    cover = cover[part]
    sea = (g[np.ix_(rows, cols)] == 0) & ((cover == 80) | (cover == 0))
    kind = np.zeros(256, np.uint8)                          # 0: none of the kinds
    for i, codes in enumerate(KINDS.values(), 1):
        kind[codes] = i
    kind = kind[cover]
    kind[sea] = list(KINDS).index("sea") + 1
    out = {}
    for i, k in enumerate(KINDS, 1):
        b = Boxes(kind == i)
        for m, name in ((500, "500m"), (2000, "2km")):
            out[f"{k}_{name}"] = b.mean(r, c, *cells_in(m, dy, dx))
    return out


def all_places():
    d = [pd.read_parquet(W / "places" / f"{c}.parquet")[["lon", "lat"]].assign(lang=c) for c in LANGUAGES]
    d = pd.concat([x.assign(row=np.arange(len(x))) for x in d], ignore_index=True)
    d["la"], d["lo"] = (np.floor(d.lat / 3) * 3).astype(int), (np.floor(d.lon / 3) * 3).astype(int)
    return d


def measure(k, n):
    LAND.mkdir(exist_ok=True)
    known = set((W / "dem_tiles.txt").read_text().split())
    covers = {f["properties"]["ll_tile"] for f in json.loads((W / "worldcover_grid.geojson").read_text())["features"]}
    groups = sorted(all_places().groupby(["la", "lo"]), key=lambda x: -len(x[1]))[k::n]
    t = time.time()
    with rasterio.Env(**GDAL), ThreadPoolExecutor(8) as pool:
        for i, ((la, lo), d) in enumerate(groups):
            f = LAND / f"{la}_{lo}.npz"
            if f.exists():
                continue
            lat, lon = d.lat.values, d.lon.values
            my = MARGIN / N
            mx = my * (1 if abs(la + 1.5) < 50 else 2 if abs(la + 1.5) < 70 else 4)
            cells = {(int(a), int(b)) for y in (-my, 0, my) for x in (-mx, 0, mx)
                     for a, b in set(zip(np.floor(lat + y).astype(int), np.floor(lon + x).astype(int)))}
            g, step = terrain_grid(la, lo, cells, pool, known)
            out = terrain_measures(g, step, la, lo, lat, lon)
            name = f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}"
            if name in covers:
                with rasterio.open(COVER.format(name), overview_level=COVER_LEVEL) as o:
                    cover = o.read(1)
            else:                                          # small islands far out at sea are not on the map
                print(f"no land cover tile for {name}, {len(d)} places", flush=True)
                cover = np.zeros((COVER_CELLS, COVER_CELLS), np.uint8)
            out |= cover_measures(cover, g, step, la, lo, lat, lon)
            x = np.stack([out[m] for m in MEASURES], 1).astype(np.float32)
            assert np.isfinite(x).all(), name
            np.savez(f.with_suffix(".tmp.npz"), lang=d.lang.values.astype("U2"), row=d.row.values, x=x)
            f.with_suffix(".tmp.npz").rename(f)
            if i % 10 == 0:
                print(f"{i}/{len(groups)} blocks, {name}, {len(d)} places, {time.time() - t:.0f} s", flush=True)
    print("done", flush=True)


def rank_among(x, near):
    """Rank of each row among its neighbours in every column, 0 to 1, ties in the middle."""
    out = np.empty(x.shape, np.float32)
    for i in range(0, len(x), 4000):
        a, b = x[i:i + 4000, None, :], x[near[i:i + 4000]]
        out[i:i + 4000] = ((b < a).sum(1) + 0.5 * (b == a).sum(1)) / near.shape[1]
    return out


def ranks():
    from scipy.spatial import cKDTree
    (W / "ranks").mkdir(exist_ok=True)
    parts = [np.load(f) for f in sorted(LAND.glob("*.npz")) if ".tmp" not in f.name]
    lang, row, x = (np.concatenate([p[k] for p in parts]) for k in ("lang", "row", "x"))
    for code in LANGUAGES:
        d = pd.read_parquet(W / "places" / f"{code}.parquet")
        k = lang == code
        assert k.sum() == len(d), (code, k.sum(), len(d))
        v = np.empty((len(d), len(MEASURES)), np.float32)
        v[row[k]] = x[k]
        la, lo = np.radians(d.lat.values), np.radians(d.lon.values)
        p = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]
        near = cKDTree(p).query(p, k=NEIGHBOURS + 1, workers=4)[1]
        me = near == np.arange(len(d))[:, None]                             # leave the place itself out
        me[~me.any(1), -1] = True                                           # many places at one spot: drop the farthest
        near = near[~me].reshape(len(d), NEIGHBOURS)
        np.save(W / "ranks" / f"{code}.npy", rank_among(v, near))
        print(code, len(d), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "measure":
        measure(int(sys.argv[2]), int(sys.argv[3]))
    else:
        ranks()
