"""The city from straight above, as data: colours of roofs, what courtyards are covered with.  Nothing of these pictures goes into the game as a picture.

Both by the Lechner Knowledge Center, CC BY 4.0 (docs/sources/aerial.md says where that is written and how to credit it):
  2016   40 cm for each pixel, packages of 6 x 4 km named after the sheets of the Hungarian grid (EOV)
  2025   2.5 m for each pixel, from the map service; too coarse for details, but it shows which roofs have changed since 2016

usage   ortho.py fetch                           loads what is missing into RAW/ortho (24 packages of about 300 MB and 30 pictures; 10 s between two requests, because robots.txt asks for it)
        ortho.py view <x> <z> <size> <out.png>   a square of <size> metres round a place of the game, with the outlines of the houses in yellow; 2016 on the left, 2025 on the right
import  crop(e0, n0, e1, n1, pixel=0.4, year=2016)   uint8 [row, column, rgb] in the coordinates of the pipeline (metres east, north); row 0 is the northern edge; black where there is no picture

High things lean in these pictures: the ground is in its right place, but a roof stands about a quarter of its height or less beside its outline, away from the point over which the aircraft was.
Coordinates: PROJ of common.py names no datum, so pyproj would shift nothing between it and the Hungarian grid, and everything would be 90 m off.  Always go through longitude and latitude.
"""
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import cv2
import numpy as np
import pyproj
import rasterio
import requests
from rasterio.transform import from_origin

import common

DIR = common.RAW / "ortho"
SITE = "https://inspire.lechnerkozpont.hu"
PACKAGES = f"{SITE}/inspire/hvd/ortho2016/manifest.json"
WMS = SITE + "/geoservices/orthoimagery_{year}/service"
PAUSE = 10.0                       # s between two requests, robots.txt of the site
EOV = 23700
FINE, COARSE = 0.4, 2.5            # m for each pixel of 2016, of the yearly service
WMS_PIXELS = 1600                  # side of one picture of the service (it allows 1773)
SHEET = (6000.0, 4000.0)           # m, one package
LOOSE = 1500.0                     # MB that must stay free on the disk
_to_eov = pyproj.Transformer.from_crs(4326, EOV, always_xy=True)
_last = [0.0]


def to_eov(e, n):
    """Metres east, north of the pipeline -> metres east, north of the Hungarian grid."""
    return _to_eov.transform(*common.to_lonlat(e, n))


def get(url, **kw):
    """One polite request."""
    time.sleep(max(0.0, _last[0] + PAUSE - time.time()))
    try:
        r = requests.get(url, headers={"User-Agent": common.USER_AGENT}, timeout=600, **kw)
        r.raise_for_status()
        return r
    finally:
        _last[0] = time.time()


def sheet(y, x):
    """Name of the sheet 1 : 10 000 with the point y (east), x (north) of the Hungarian grid: 48 x 32 km, then three times one of four quarters."""
    c, r = int((y - 384000) // 48000), int((x - 32000) // 32000)
    y0, x0, w, h, name = 384000 + 48000 * c, 32000 + 32000 * r, 48000, 32000, f"{r}{c}-"
    for _ in range(3):
        w, h = w / 2, h / 2
        east, north = y >= y0 + w, x >= x0 + h
        name += str((1 if north else 3) + east)
        y0, x0 = y0 + w * east, x0 + h * north
    return name


def corners():
    """Points on a grid of 100 m over the packed regions, in the Hungarian grid."""
    s = (np.arange(11) / 10)[:, None] * common.REGION
    e = np.concatenate([(rx * common.REGION + s + 0 * s.T).ravel() for rx, _ in common.regions()])
    n = np.concatenate([(rn * common.REGION + 0 * s + s.T).ravel() for _, rn in common.regions()])
    return to_eov(e, n)


def write(path, picture, left, top, pixel):
    """Picture in the Hungarian grid as a GeoTIFF of small JPEG tiles, so that a part of it can be read quickly."""
    part = path.with_suffix(".part")
    with rasterio.open(part, "w", driver="GTiff", width=picture.shape[1], height=picture.shape[0], count=3, dtype="uint8", crs=EOV, transform=from_origin(left, top, pixel, pixel),
                       tiled=True, blockxsize=512, blockysize=512, compress="JPEG", jpeg_quality=93, photometric="YCBCR") as d:
        d.write(np.moveaxis(picture, 2, 0))
    part.rename(path)


def fetch_2016():
    out = DIR / "2016"
    out.mkdir(parents=True, exist_ok=True)
    todo = sorted({sheet(y, x) for y, x in zip(*corners())} - {p.stem for p in out.glob("*.tif")})
    if not todo:
        return
    files = {f["name"].split("_")[0]: f["download_url"] for f in get(PACKAGES).json()["files"]}
    with ThreadPoolExecutor(1) as store:                           # one package is unpacked while the next is loaded
        jobs = []
        for name in todo:
            for j in [j for j in jobs if j.done()]:
                j.result()                                          # tells of an error at once
            free = shutil.disk_usage(DIR).free / 1e6
            if free < LOOSE + 1800:
                raise SystemExit(f"only {free:.0f} MB free on the disk")
            work = DIR / "work" / name                              # what comes from outside gets an empty folder of its own
            work.mkdir(parents=True, exist_ok=True)
            with get(files[name], stream=True) as r, open(work / "pack.7z", "wb") as f:
                for block in r.iter_content(1 << 20):
                    f.write(block)
            if jobs:
                jobs[-1].result()
            jobs.append(store.submit(unpack, name, work, out / f"{name}.tif"))
        jobs[-1].result()


def unpack(name, work, path):
    """The picture of a loaded package, stored so that parts of it can be read; the package is deleted."""
    import py7zr
    t = time.time()
    with py7zr.SevenZipFile(work / "pack.7z") as z:
        inside = [i for i in z.list() if i.filename.lower().endswith(".tif")]
        assert len(inside) == 1 and "/" not in inside[0].filename and inside[0].uncompressed < 1e9, f"{name}: {inside}"
        z.extract(path=work, targets=[inside[0].filename])
    with rasterio.open(work / inside[0].filename) as d:
        assert d.count >= 3 and abs(d.res[0] - FINE) < 1e-6, (name, d.profile)
        write(path, np.moveaxis(d.read([1, 2, 3]), 0, 2), d.bounds.left, d.bounds.top, FINE)
    for p in work.iterdir():
        p.unlink()
    work.rmdir()
    print(f"{time.strftime('%H:%M:%S')} {name}: stored in {time.time() - t:.0f} s, {path.stat().st_size / 1e6:.0f} MB", flush=True)


def fetch_coarse(year):
    out = DIR / str(year)
    out.mkdir(parents=True, exist_ok=True)
    y, x = corners()
    side = WMS_PIXELS * COARSE
    for i in range(int(y.min() // side), int(y.max() // side) + 1):
        for j in range(int(x.min() // side), int(x.max() // side) + 1):
            left, bottom = i * side, j * side
            path = out / f"{i}_{j}.tif"
            if path.exists() or not ((y >= left) & (y < left + side) & (x >= bottom) & (x < bottom + side)).any():
                continue
            r = get(WMS.format(year=year), params={"SERVICE": "WMS", "VERSION": "1.1.1", "REQUEST": "GetMap", "LAYERS": f"OI_{year}", "STYLES": "", "SRS": f"EPSG:{EOV}", "FORMAT": "image/png",
                                                  "BBOX": f"{left},{bottom},{left + side},{bottom + side}", "WIDTH": WMS_PIXELS, "HEIGHT": WMS_PIXELS})
            a = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)
            assert a is not None and a.shape[:2] == (WMS_PIXELS, WMS_PIXELS), (path, r.headers.get("content-type"), r.content[:300])
            write(path, a[:, :, ::-1], left, bottom + side, COARSE)
            print(f"{time.strftime('%H:%M:%S')} {year}: {path.name}, mean {a.mean():.0f}", flush=True)


@lru_cache(maxsize=2)
def pictures(year):
    """[(path, left, bottom, right, top)] of a year, in the Hungarian grid."""
    out = []
    for p in sorted((DIR / str(year)).glob("*.tif")):
        with rasterio.open(p) as d:
            out.append((p, *d.bounds))
    if not out:
        raise FileNotFoundError(f"no pictures of {year} in {DIR}; run: ortho.py fetch")
    return out


def crop(e0, n0, e1, n1, pixel=FINE, year=2016):
    w, h = round((e1 - e0) / pixel), round((n1 - n0) / pixel)
    step = 64                                                       # the two grids are straight against each other within a millimetre over so few pixels
    c, r = np.arange(0, w + step, step) + 0.5, np.arange(0, h + step, step) + 0.5
    C, R = np.meshgrid(c, r)
    y, x = to_eov(e0 + C * pixel, n1 - R * pixel)
    (i, f), (j, g) = (np.divmod(np.arange(n), step) for n in (w, h))
    f, g = f / step, g[:, None] / step

    def grid(v):                                                    # between the points of the coarse grid; warpAffine() would round to two pixels
        v = v[:, i] * (1 - f) + v[:, i + 1] * f
        return v[j] * (1 - g) + v[j + 1] * g

    out = np.zeros((h, w, 3), np.uint8)
    for path, left, bottom, right, top in pictures(year):
        if y.max() < left or y.min() > right or x.max() < bottom or x.min() > top:
            continue
        with rasterio.open(path) as d:
            res = d.res[0]
            col, row = grid((y - left) / res - 0.5).astype(np.float32), grid((top - x) / res - 0.5).astype(np.float32)
            inside = (col >= -0.5) & (col < d.width - 0.5) & (row >= -0.5) & (row < d.height - 0.5)
            if not inside.any():
                continue
            c0, c1 = max(0, int(col[inside].min()) - 2), min(d.width, int(col[inside].max()) + 4)
            r0, r1 = max(0, int(row[inside].min()) - 2), min(d.height, int(row[inside].max()) + 4)
            k = max(1, int(pixel / res / 1.2))                      # remap() takes single pixels: for a coarse picture it gets the means of k x k of them
            r1, c1 = min(d.height, r1 + (r0 - r1) % k), min(d.width, c1 + (c0 - c1) % k)
            r0, c0 = r0 - (r0 - r1) % k, c0 - (c0 - c1) % k          # at the edge of the sheet the window grows to the other side
            a = np.moveaxis(d.read(window=((r0, r1), (c0, c1)), out_shape=(d.count, (r1 - r0) // k, (c1 - c0) // k), resampling=rasterio.enums.Resampling.average), 0, 2)
            q = cv2.remap(a, (col - c0 + 0.5) / k - 0.5, (row - r0 + 0.5) / k - 0.5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            out[inside] = q[inside]
    return out


def view(x, z, size, path):
    """Picture for the eye."""
    import pickle
    import shapely
    box = shapely.box(x - size / 2, -z - size / 2, x + size / 2, -z + size / 2)
    pixel = size / 1000
    with open(common.BUILD / "buildings.pkl", "rb") as f:
        polys = np.array([b["poly"] for b in pickle.load(f)], object)
    near = polys[shapely.STRtree(polys).query(box)]
    sheets = []
    for year in (2016, 2025):
        a = crop(*box.bounds, pixel=pixel, year=year)[:, :, ::-1].copy()
        for g in near:
            for ring in [g.exterior, *g.interiors]:
                p = (np.array(ring.coords)[:, :2] - (box.bounds[0], box.bounds[3])) / (pixel, -pixel)
                cv2.polylines(a, [np.round(p * 8).astype(np.int32)], True, (0, 255, 255), 1, cv2.LINE_AA, 3)
        sheets.append(a)
    cv2.imwrite(path, np.hstack(sheets))


if __name__ == "__main__":
    if sys.argv[1:2] == ["fetch"]:
        fetch_coarse(2025)
        fetch_2016()
    elif sys.argv[1:2] == ["view"] and len(sys.argv) == 6:
        view(*map(float, sys.argv[2:5]), sys.argv[5])
    else:
        raise SystemExit(__doc__)
