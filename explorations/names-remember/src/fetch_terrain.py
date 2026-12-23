"""Fetch the open Copernicus 30 m terrain model and ESA WorldCover 2021 for Ireland.

    python src/fetch_terrain.py
"""
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

from common import DATA, request

OUT = DATA / "terrain"
DEM = "https://copernicus-dem-30m.s3.amazonaws.com/{0}/{0}.tif"
COVER = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/{0}.tif"


def wanted():
    for lat in range(51, 56):
        for lon in range(6, 12):
            n = f"Copernicus_DSM_COG_10_N{lat}_00_W{lon:03d}_00_DEM"
            yield "dem", n, DEM.format(n)
    for lat in (51, 54):
        for lon in (6, 9, 12):
            n = f"ESA_WorldCover_10m_2021_v200_N{lat}W{lon:03d}_Map"
            yield "cover", n, COVER.format(n)


def get(job):
    kind, name, url = job
    f = OUT / kind / f"{name}.tif"
    if f.exists():
        return name, "have"
    f.parent.mkdir(parents=True, exist_ok=True)
    try:
        with request(url, 120) as r, open(f.with_suffix(".part"), "wb") as fh:
            shutil.copyfileobj(r, fh, 1 << 20)
    except Exception as e:
        if getattr(e, "code", None) in (403, 404):
            return name, "no such tile (open sea)"      # both stores omit tiles without land
        raise
    f.with_suffix(".part").rename(f)
    return name, f"{f.stat().st_size / 1e6:.0f} MB"


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as ex:
        res = list(ex.map(get, wanted()))
    for r in res:
        print(*r)
    print(sum("MB" in r[1] or r[1] == "have" for r in res), "tiles present")
