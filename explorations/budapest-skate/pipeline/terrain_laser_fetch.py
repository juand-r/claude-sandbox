"""Download ICESat-2 laser heights over Budapest from NASA's OpenAltimetry service.

ICESat-2 is a satellite that measures heights with a green laser. Every 91 days it repeats each of its ground
tracks with six beams. The service needs no login. Two products are used:

- ATL08: ground height for every 100 m along a beam (made by NASA, good over open land and forest).
- ATL03: the single photons, one laser shot every 0.7 m. From these terrain_laser.py finds the ground between houses.

Everything is cached in RAW/terrain/icesat2, one file for each pass, so a rerun downloads nothing.

Usage: python terrain_laser_fetch.py atl08|atl03 [seconds]     (stops after the given time, run again to continue)
"""
import io
import json
import sys
import time

import numpy as np
import requests

from common import RAW, USER_AGENT

API = "https://openaltimetry.earthdatacloud.nasa.gov/data/api"
CACHE = RAW / "terrain" / "icesat2"
# Longitude and latitude limits: the core with about 3 km around it.
WEST, SOUTH, EAST, NORTH = 18.885, 47.405, 19.265, 47.635
# Reference tracks that cross the area, and their neighbours. The satellite is often pointed a few kilometres
# aside, so a neighbour can also see the city.
TRACKS = [381, 541, 983, 1326, 38, 99, 442, 480, 823, 884, 1044, 1265]
BEAMS = ["gt1l", "gt1r", "gt2l", "gt2r", "gt3l", "gt3r"]
# The service thins out answers that hold too many photons. Slices of latitude keep each answer below its limit.
LAT_SLICES = 4
PAUSE_S = 0.3
TIMEOUT_S = 120
RETRIES = 4
NO_VALUE = 1e30  # missing numbers arrive as 3.4e38

session = requests.Session()
session.headers["User-Agent"] = USER_AGENT


def get(path, **params):
    """GET with a few patient retries. Raises if the service keeps failing."""
    for attempt in range(RETRIES):
        try:
            r = session.get(f"{API}{path}", params=params, timeout=TIMEOUT_S)
            if r.status_code == 200:
                time.sleep(PAUSE_S)
                return r.text
            problem = f"HTTP {r.status_code}: {r.text[:200]}"
        except requests.RequestException as err:
            problem = repr(err)
        print(f"  attempt {attempt + 1} failed ({problem}), waiting", flush=True)
        time.sleep(5 * 2 ** attempt)
    raise RuntimeError(f"{path} {params}: {problem}")


def dates(product, track):
    """All days on which the satellite flew this track, cached."""
    f = CACHE / f"dates_{product}_{track}.json"
    if not f.exists():
        f.write_text(get(f"/v2/icesat2/collections/{product}/tracks/{track}/dates"))
    d = json.loads(f.read_text())
    return d["dates"]


def fetch_atl08(track, date, out):
    text = get("/icesat2/atl08", date=date, minx=WEST, miny=SOUTH, maxx=EAST, maxy=NORTH, trackId=track,
               outputFormat="csv")
    rows = []
    for line in text.splitlines():
        p = line.split(",")
        if len(p) < 11 or not p[0].strip().isdigit():
            continue  # header or comment
        rows.append((float(p[2]), float(p[3]), float(p[4]), float(p[5]), float(p[6]), BEAMS.index(p[9].strip())))
    a = np.array(rows, dtype=np.float64).reshape(-1, 6)
    a[a > NO_VALUE] = np.nan
    np.savez_compressed(out, lon=a[:, 0], lat=a[:, 1], h=a[:, 2].astype(np.float32), err=a[:, 3].astype(np.float32),
                        canopy=a[:, 4].astype(np.float32), beam=a[:, 5].astype(np.int8))
    return len(a)


def fetch_atl03(track, date, out):
    parts, strides = [], []
    edges = np.linspace(SOUTH, NORTH, LAT_SLICES + 1)
    for lo, hi in zip(edges[:-1], edges[1:]):
        text = get("/icesat2/atl03", date=date, minx=WEST, miny=round(lo, 5), maxx=EAST, maxy=round(hi, 5),
                   trackId=track, photonConfidence="low,medium,high", outputFormat="csv")
        lines = text.splitlines()
        skip = 0
        for line in lines[:10]:
            if line.startswith("#"):
                skip += 1
                if "subsample_stride" in line:
                    strides.append(int(line.split("=")[1].split()[0].strip("(")))
        body = lines[skip + 1:]
        if not body:
            continue
        beam = np.array([BEAMS.index(b.split(",", 1)[0]) for b in body], dtype=np.int8)
        num = np.loadtxt(io.StringIO("\n".join(b.split(",", 1)[1] for b in body)), delimiter=",", ndmin=2)
        parts.append((beam, num))
    beam = np.concatenate([p[0] for p in parts]) if parts else np.zeros(0, np.int8)
    num = np.concatenate([p[1] for p in parts]) if parts else np.zeros((0, 4))
    np.savez_compressed(out, beam=beam, lat=num[:, 0], lon=num[:, 1], h=num[:, 2].astype(np.float32),
                        conf=num[:, 3].astype(np.int8), stride=np.array(strides or [1]))
    return len(num)


def passes(product):
    for track in TRACKS:
        for date in dates(product, track):
            yield track, date


def main():
    product = sys.argv[1]
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else np.inf
    fetch = {"atl08": fetch_atl08, "atl03": fetch_atl03}[product]
    CACHE.mkdir(parents=True, exist_ok=True)
    t0, left = time.time(), 0
    for track, date in passes(product):
        out = CACHE / f"{product}_{track:04d}_{date}.npz"
        if out.exists():
            continue
        # Photons are only worth fetching where the ground product shows that the laser came through the clouds.
        # (Two passes are missing from the ground product altogether. Their photons are fetched.)
        if product == "atl03" and date in dates("atl08", track):
            land = CACHE / f"atl08_{track:04d}_{date}.npz"
            if not land.exists():
                left += 1  # run "atl08" first
                continue
            if len(np.load(land)["h"]) == 0:
                continue
        if time.time() - t0 > limit:
            left += 1
            continue
        n = fetch(track, date, out)
        print(f"{product} track {track} {date}: {n} rows, {time.time() - t0:.0f} s", flush=True)
    print(f"{left} passes left" if left else "complete")


if __name__ == "__main__":
    main()
