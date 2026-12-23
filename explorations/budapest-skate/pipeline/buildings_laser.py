"""Step 4 of the building model: roof heights measured by the ICESat-2 laser.

terrain_laser_fetch.py (owner: terrain) stores the photons of every satellite pass in RAW/terrain/icesat2. A beam gives about one photon
for each metre along its line. Here the photons are moved to where they fit the footprints best (the satellite is a few metres off), the
ground beside the houses is found in the same beam, and the photons above each footprint give the height of its roof over that ground.

Writes BUILD/buildings_cache/laser_photons.npz (all photons above buildings; made again when there are new passes, or after deleting it)
and BUILD/buildings_cache/laser.npz, one value per piece in the order of geom.pkl:
  n (roof photons), low (photons that reached the ground inside the outline), passes (with at least MIN_PASS roof photons)
  h10, h50, h90 (percentiles of the roof photons, metres above the ground), peak (share of them in the densest 4 m), spread (between passes, m)
  day (of the last pass used, days since 2018-01-01)
  good (1 where the measurement can be trusted, see summarise)
"""
import datetime
import re
import sys

import numpy as np
import rasterio
import rasterio.features
import shapely
from rasterio.transform import from_origin
from scipy import ndimage
from shapely import STRtree

import buildings_geom
import buildings_osm
import buildings_sources
import common

PASSES = common.RAW / "terrain" / "icesat2"
OUT = buildings_osm.CACHE / "laser.npz"
PHOTONS = buildings_osm.CACHE / "laser_photons.npz"

CELL = 2.0
ORIGIN = (-12288.0, -11264.0)      # lower left corner of the footprint mask
SHAPE = (13824, 14848)             # rows, columns
REACH, STEP = 12, 2                # search range of the shift in metres, first step
GROUND_BIN = 0.25                  # m, bins for the height of the ground
WINDOWS = (35.0, 70.0, 140.0)      # half length along the beam in which the ground is looked for, first that has enough photons
MIN_GROUND = 6                     # photons in the ground layer
ROOF_MIN = 1.8                     # photons lower than this above the ground belong to yards and streets
ROOF_MAX = 130.0
INSIDE = 0.7                       # m, roof photons must lie at least this far inside the outline
MIN_PASS = 4                       # roof photons that make a pass count for a piece
CHANGED = 3.0                      # m, passes that differ by more saw different buildings: only the last one counts
PEAK_WIDTH = 4.0                   # m
MIN_PHOTONS, MIN_PEAK, MAX_LOW = 5, 0.5, 0.45      # limits for "good"


class Ground:
    """GEDTM30, only as a first guess of the shape of the terrain."""

    def __init__(self):
        with rasterio.open(buildings_sources.GROUND) as r:
            self.r = buildings_sources.Raster(r.read(1), r.bounds.left, r.bounds.top, *r.res, 4326)

    def __call__(self, e, n):
        return self.r.bilinear(e, n)


def footprint_mask(polys):
    top = ORIGIN[1] + SHAPE[0] * CELL
    return rasterio.features.rasterize(((p, 1) for p in polys), SHAPE, transform=from_origin(ORIGIN[0], top, CELL, CELL), dtype=np.uint8)


def at(mask, e, n):
    i = ((e - ORIGIN[0]) / CELL).astype(int)
    j = (SHAPE[0] - 1 - (n - ORIGIN[1]) / CELL).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < SHAPE[1]) & (j < SHAPE[0])
    out = np.zeros(len(e), mask.dtype)
    out[ok] = mask[j[ok], i[ok]]
    return out


def ground_offset(s, r, open_ground):
    """Height of the ground layer (relative to the guess) under each photon of one beam; NaN where it cannot be found.

    s: metres along the beam, sorted; r: height above the guess; open_ground: photon does not lie on a footprint."""
    grid = np.arange(s[0], s[-1] + 10, 10.0)
    level = np.full(len(grid), np.nan)
    so, ro = s[open_ground], r[open_ground]
    for k, c in enumerate(grid):
        for half in WINDOWS:
            a, b = np.searchsorted(so, (c - half, c + half))
            v = ro[a:b]
            if len(v) < MIN_GROUND:
                continue
            h = np.bincount(((np.clip(v, -40, 60) + 40) / GROUND_BIN).astype(int), minlength=402).astype(float)
            h = np.convolve(h, np.ones(4), "same")            # layers one metre thick
            need = max(MIN_GROUND, 0.25 * h.max())
            dense = np.flatnonzero(h >= need)
            if len(dense):
                f = dense[0]
                f += h[f:f + 6].argmax()                      # up to the middle of the lowest dense layer
                z = f * GROUND_BIN - 40
                near = v[np.abs(v - z) < 0.8]
                level[k] = np.median(near) if len(near) else z
                break
    good = np.isfinite(level)
    if good.sum() < 3:
        return np.full(len(s), np.nan)
    smooth = ndimage.median_filter(np.interp(grid, grid[good], level[good]), 5)
    out = np.interp(s, grid, smooth)
    # no value where the nearest found ground is too far away
    gap = np.abs(grid[good][np.clip(np.searchsorted(grid[good], s), 0, good.sum() - 1)] - s)
    return np.where(gap < 150, out, np.nan)


def best_shift(mask, e, n, h):
    """Shift (de, dn) of a pass that puts high photons on footprints and low ones beside them."""
    high, low = (h > 4) & (h < 60), np.abs(h) < 1.0
    if high.sum() < 200 or low.sum() < 200:
        return 0.0, 0.0, 0.0

    def score(de, dn):
        return at(mask, e[high] + de, n[high] + dn).mean() - at(mask, e[low] + de, n[low] + dn).mean()

    best = max((score(a, b), -np.hypot(a, b), a, b) for a in range(-REACH, REACH + 1, STEP) for b in range(-REACH, REACH + 1, STEP))
    best = max((score(best[2] + a, best[3] + b), 0, best[2] + a, best[3] + b) for a in (-1, 0, 1) for b in (-1, 0, 1))
    return float(best[2]), float(best[3]), float(best[0] - score(0, 0))


def day(path):
    """Day of a pass, counted from 1 January 2018."""
    date = re.search(r"_(\d{4}-\d\d-\d\d)", path.name)[1]
    return (datetime.date.fromisoformat(date) - datetime.date(2018, 1, 1)).days


def passes():
    """Files of all passes. A pass around midnight is stored under both days; the second copy is skipped."""
    out = []
    for f in sorted(PASSES.glob("atl03_*.npz")):
        if out and out[-1].name[:10] == f.name[:10] and day(f) - day(out[-1]) == 1:
            continue
        out.append(f)
    return out


def read_pass(path, guess):
    z = np.load(path)
    if len(z["h"]) < 500:
        return None
    e, n = common.to_local(z["lon"], z["lat"])
    r = z["h"].astype(float) - guess(e, n)
    r -= np.median(r)                                         # removes most of the geoid height, about 44 m
    return e, n, r, z["beam"].astype(int)


def measure(polys):
    """East, north, height above the ground and day of every photon above a building. Takes some minutes."""
    guess, mask = Ground(), footprint_mask(polys)
    rows = []
    for f in passes():
        p = read_pass(f, guess)
        if p is None:
            continue
        e, n, r, beam = p
        above = np.full(len(e), np.nan)
        de = dn = 0.0
        for turn in range(2):                                 # the ground needs the mask, the shift needs the ground
            for b in np.unique(beam):
                k = np.flatnonzero(beam == b)
                if len(k) < 300:
                    continue
                s = n[k] - n[k].min()                         # the tracks run almost north-south
                o = np.argsort(s)
                k, s = k[o], s[o]
                above[k] = r[k] - ground_offset(s, r[k], at(mask, e[k] + de, n[k] + dn) == 0)
            if turn == 0:
                de, dn, gain = best_shift(mask, e, n, above)
        over = np.flatnonzero((above > -3) & (above < ROOF_MAX) & (at(mask, e + de, n + dn) > 0))
        rows.append(np.column_stack([e[over] + de, n[over] + dn, above[over], np.full(len(over), day(f))]))
        print(f"{f.stem[6:]}: {len(e)} photons, shift {de:+.0f} {dn:+.0f} m (gain {gain:.3f}), {len(over)} above buildings", flush=True)
    return np.concatenate(rows).astype(np.float32)


def photons(polys):
    """measure() with a copy on disk. The copy does not depend on small changes of the footprints, only on the list of passes."""
    names = [f.name for f in passes()]
    if PHOTONS.exists():
        z = np.load(PHOTONS)
        if z["passes"].tolist() == names:
            return z["photons"]
    out = measure(polys)
    np.savez_compressed(PHOTONS, photons=out, passes=names)
    return out


def assign(p, polys):
    """Rows of piece, height, day for the photons that lie inside a piece."""
    q, piece = STRtree(shapely.buffer(polys, -INSIDE)).query(shapely.points(p[:, 0], p[:, 1]), predicate="within")
    return np.column_stack([piece, p[q, 2], p[q, 3]])


def densest(v):
    """Share of the sorted heights v that lie in the best window of PEAK_WIDTH."""
    return (np.searchsorted(v, v + PEAK_WIDTH, "right") - np.arange(len(v))).max() / len(v)


def summarise(rows, n):
    """One line per piece over all passes."""
    piece, h, when = rows[:, 0].astype(int), rows[:, 1], rows[:, 2]
    o = np.lexsort((h, piece))
    piece, h, when = piece[o], h[o], when[o]
    out = {k: np.full(n, np.nan, np.float32) for k in ("h10", "h50", "h90", "peak", "spread", "day")}
    out |= {k: np.zeros(n, np.float32) for k in ("n", "low", "passes", "good")}
    start = np.searchsorted(piece, np.arange(n + 1))
    for k in np.flatnonzero(np.diff(start)):
        v, d = h[start[k]:start[k + 1]], when[start[k]:start[k + 1]]
        roof = v > ROOF_MIN
        days = [q for q in np.unique(d) if (roof & (d == q)).sum() >= MIN_PASS]
        mid = [np.median(v[roof & (d == q)]) for q in days]
        if len(days) > 1:
            out["spread"][k] = np.std(mid, ddof=1)
            same = [q for q, m in zip(days, mid) if abs(m - mid[-1]) <= CHANGED]
            use = np.isin(d, same)
        else:
            use = np.ones(len(v), bool)
        r = v[use & roof]
        out["n"][k], out["low"][k], out["passes"][k] = len(r), (use & ~roof).sum(), len(days)
        out["day"][k] = d[use].max()
        if len(r):
            out["h10"][k], out["h50"][k], out["h90"][k] = np.percentile(r, (10, 50, 90))
            out["peak"][k] = densest(r)
            out["good"][k] = len(r) >= MIN_PHOTONS and out["peak"][k] >= MIN_PEAK and out["low"][k] <= MAX_LOW * (len(r) + out["low"][k])
    return out


def load():
    z = np.load(OUT)
    return {k: z[k] for k in z.files}


if __name__ == "__main__":
    shapes = np.array([p["poly"] for p in buildings_geom.load()], dtype=object)
    result = summarise(assign(photons(shapes), shapes), len(shapes))
    np.savez_compressed(OUT, **result)
    good = result["good"] > 0
    print(f"{(result['n'] > 0).sum()} pieces touched, {good.sum()} measured well, {(good & (result['passes'] > 1)).sum()} of them in more than one pass; "
          f"spread between passes: median {np.nanmedian(result['spread'][good]):.2f} m, 90% {np.nanpercentile(result['spread'][good], 90):.2f} m", file=sys.stderr)
