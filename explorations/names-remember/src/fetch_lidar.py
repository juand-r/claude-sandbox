"""Download the open Irish LiDAR terrain tiles and convert them to a common 2 m grid.

Each output is a GeoTIFF of int32 centimetres in ITM, one per source tile, cut to
the tile's published footprint. Resumable. Every tile ends up in
data/lidar/index.csv with its valid fraction or its error; nothing is skipped
silently.

    python src/fetch_lidar.py TII NASC OPW      # chosen surveys, default all
"""
import csv
import json
import math
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.windows import from_bounds

from common import (CELL, DATA, ITM, LIDAR_SERVICE, NODATA_CM, SURVEYS,
                    arcgis_features, request)

OUT = DATA / "lidar"
WORKERS = 4       # concurrent connections to the GSI server


def coverage(survey):
    f = OUT / f"coverage_{survey}.json"
    if not f.exists():
        name, layer = SURVEYS[survey]
        feats = arcgis_features(LIDAR_SERVICE.format(name, layer), page=1000)
        f.write_text(json.dumps(feats))
    return json.loads(f.read_text())


def dtm_member(names):
    """Pick the bare-earth raster among archive members; never the surface model."""
    tifs = [n for n in names if n.lower().endswith((".tif", ".tiff", ".asc"))]
    dtm = [n for n in tifs if "dtm" in n.lower()]
    if len(dtm) == 1:
        return dtm[0]
    plain = [n for n in tifs if "dsm" not in n.lower()]
    if len(plain) == 1:
        return plain[0]
    grids = [n for n in names if n.lower().endswith("hdr.adf") and "dtm" in n.lower()]      # older ESRI grid folders
    if not tifs and len(grids) == 1:
        return grids[0]
    raise ValueError(f"cannot choose terrain raster among {tifs or names[:6]}")


def read_2m(path, bounds):
    """Mean height on the 2 m grid inside bounds, NaN where there is no data."""
    left, bottom, right, top = bounds
    n_cols, n_rows = round((right - left) / CELL), round((top - bottom) / CELL)
    with rasterio.open(path) as r:
        win = from_bounds(left, bottom, right, top, r.transform)
        z = r.read(1, window=win, out_shape=(n_rows, n_cols), boundless=True, masked=True,
                   resampling=Resampling.average if r.res[0] < CELL * 0.99 else Resampling.nearest)
    z = z.astype("float64").filled(np.nan)
    z[(z <= -50) | (z > 1100) | (z == 0)] = np.nan
    return z


def one(job):
    survey, name, url, bounds = job
    dst = OUT / survey / f"{name}.tif"
    t0 = time.time()
    with tempfile.TemporaryDirectory(dir=DATA / "tmp") as td:
        arc = Path(td) / url.rsplit("/", 1)[-1]
        for k in range(3):
            try:
                with request(url, 120) as resp, open(arc, "wb") as fh:
                    while chunk := resp.read(1 << 20):
                        fh.write(chunk)
                break
            except Exception:
                if k == 2:
                    raise
                time.sleep(3 * (k + 1))
        size = arc.stat().st_size
        if arc.suffix == ".7z":
            subprocess.run(["7z", "x", "-y", f"-o{td}/x", str(arc)], check=True, stdout=subprocess.DEVNULL)
            files = [str(p) for p in Path(td, "x").rglob("*") if p.is_file()]
            path = dtm_member(files)
        else:
            import zipfile
            with zipfile.ZipFile(arc) as zf:
                path = f"/vsizip/{arc}/{dtm_member(zf.namelist())}"
        z = read_2m(path, bounds)
    ok = np.isfinite(z)
    cm = np.where(ok, np.round(np.nan_to_num(z) * 100), NODATA_CM).astype("int32")
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_suffix(".part.tif")
    with rasterio.open(part, "w", driver="GTiff", height=cm.shape[0], width=cm.shape[1], count=1,
                       dtype="int32", crs=ITM, transform=from_origin(bounds[0], bounds[3], CELL, CELL),
                       nodata=NODATA_CM, compress="deflate", predictor=2, zlevel=6) as w:
        w.write(cm, 1)
    part.rename(dst)
    return survey, name, *bounds, round(float(ok.mean()), 4), size, round(time.time() - t0, 1), ""


def jobs(surveys):
    for s in surveys:
        for f in coverage(s):
            xs, ys = zip(*f["geometry"]["rings"][0])
            b = [CELL * round(v / CELL) for v in (min(xs), min(ys), max(xs), max(ys))]
            url = f["attributes"]["DATA_URL"]
            yield s, url.rsplit("/", 1)[-1].rsplit(".", 1)[0], url, tuple(b)


def main():
    surveys = sys.argv[1:] or list(SURVEYS)
    OUT.mkdir(parents=True, exist_ok=True)
    (DATA / "tmp").mkdir(parents=True, exist_ok=True)
    index = OUT / "index.csv"
    done = set()
    if index.exists():
        done = {(r["survey"], r["name"]) for r in csv.DictReader(open(index)) if not r["error"]}
    todo = [j for j in jobs(surveys) if (j[0], j[1]) not in done]
    print(f"{len(todo)} tiles to fetch, {len(done)} already done", flush=True)
    new = not index.exists()
    t0 = time.time()
    with open(index, "a", newline="") as fh, ProcessPoolExecutor(WORKERS) as ex:
        w = csv.writer(fh)
        if new:
            w.writerow("survey name left bottom right top valid bytes seconds error".split())
        futs = {ex.submit(one, j): j for j in todo}
        bad = 0
        for i, fu in enumerate(as_completed(futs), 1):
            j = futs[fu]
            try:
                row = fu.result()
            except Exception as e:
                bad += 1
                row = (j[0], j[1], *j[3], "", "", "", repr(e)[:300])
                print("FAILED", j[0], j[1], repr(e)[:200], flush=True)
            w.writerow(row)
            fh.flush()
            if i % 100 == 0 or i == len(todo):
                el = time.time() - t0
                print(f"{i}/{len(todo)} failed {bad} {el:.0f}s eta {el / i * (len(todo) - i) / 60:.0f} min", flush=True)
    if bad:
        sys.exit(f"{bad} tiles failed, see {index}")


if __name__ == "__main__":
    main()
