"""Find the ground in the ICESat-2 photons.

Each beam is a line of laser shots, 0.7 m apart. The photons come back from roofs, trees and the ground, with some noise.
For every 2 m along a beam this script looks for the lowest height at which photons are dense. In a street this is
the street, in a wood the forest floor, on a large building the roof. Roofs are sorted out later, when all passes are
compared with each other (terrain_base.py).

The heights are searched relative to a first guess of the terrain, so that a slope does not blur them:
round 1 uses GEDTM30, round 2 the terrain that came out of round 1.

Usage: python terrain_laser.py 1|2
Result: BUILD/terrain_cache/laser_ground_<round>.npz (e, n, z, count, weak, pass_id) and laser_water.npz
"""
import sys

import numpy as np
import rasterio
from scipy import ndimage

from common import BUILD, RAW, to_local
from terrain import CELL, E0, N0, NX, NY, bilinear
from terrain_dem import CACHE, geoid, model_grid
from terrain_masks import mask_at

LASER = RAW / "terrain" / "icesat2"
STEP = 2.0  # m along the beam
DZ = 0.2  # m, height bins
LOW, HIGH = -30.0, 60.0  # search range around the first guess
BOX_S = 7  # bins: photons are counted in boxes 14 m long ...
BOX_Z = 4  # ... and 0.8 m high
MIN_COUNT = 4.0
# A layer counts only if it holds this share of the strongest layer at the same place. Bright surfaces have faint
# ghosts a few metres below them, made inside the instrument.
MIN_SHARE = 0.12
CLIMB = 5  # bins: from the first dense bin upwards to the peak of the layer
CENTRE = 3  # bins on both sides of the peak that define its mean height
NOISE_BAND = 200  # bins along the beam over which the noise is averaged


def ground_line(s, r):
    """Lowest dense layer along one beam. s: metres along the beam, r: height above the first guess.

    Returns (index of the 2 m bin, height above the guess, photons in the box)."""
    ns = int(s.max() / STEP) + 1
    nz = int((HIGH - LOW) / DZ)
    k = ((r - LOW) / DZ).astype(int)
    ok = (k >= 0) & (k < nz)
    hist = np.zeros((ns, nz), np.float32)
    np.add.at(hist, ((s[ok] / STEP).astype(int), k[ok]), 1)
    count = ndimage.uniform_filter(hist, (BOX_S, BOX_Z), mode="constant") * BOX_S * BOX_Z
    strongest = count.max(axis=1)
    # Noise: mean photon density well below the strongest layer.
    peak = count.argmax(axis=1)
    below = np.arange(nz)[None, :] < (peak - int(4 / DZ))[:, None]
    dens = ndimage.uniform_filter1d((hist * below).sum(1), NOISE_BAND, mode="nearest") / np.maximum(
        ndimage.uniform_filter1d(below.sum(1).astype(np.float32), NOISE_BAND, mode="nearest"), 1)
    noise = dens * BOX_S * BOX_Z
    need = np.maximum(np.maximum(MIN_COUNT, MIN_SHARE * strongest), 1 + noise + 4 * np.sqrt(noise))
    dense = count >= need[:, None]
    first = dense.argmax(axis=1)
    found = dense.any(axis=1)
    j = np.nonzero(found)[0]
    f = first[j]
    window = np.minimum(f[:, None] + np.arange(CLIMB + 1), nz - 1)
    top = window[np.arange(len(j)), count[j[:, None], window].argmax(axis=1)]
    # Mean height of the photons near the peak, taken over the length of the box.
    smooth = ndimage.uniform_filter1d(hist, BOX_S, axis=0, mode="constant") * BOX_S
    near = np.clip(top[:, None] + np.arange(-CENTRE, CENTRE + 1), 0, nz - 1)
    w = smooth[j[:, None], near]
    z = (w * (near + 0.5)).sum(1) / np.maximum(w.sum(1), 1e-6) * DZ + LOW
    return j, z, count[j, top]


def place(s, x, j):
    """Mean coordinate x of the photons around the 2 m bins j."""
    k = (s / STEP).astype(int)
    num = ndimage.uniform_filter1d(np.bincount(k, x - x[0]), BOX_S, mode="constant")
    cnt = ndimage.uniform_filter1d(np.bincount(k).astype(np.float64), BOX_S, mode="constant")
    return num[j] / cnt[j] + x[0]


def passes():
    """Photon files with data. A pass over midnight is listed under both days, the copy is left out."""
    seen = set()
    for f in sorted(LASER.glob("atl03_*.npz")):
        d = np.load(f)
        if len(d["h"]) == 0:
            continue
        key = (f.name.split("_")[1], len(d["h"]), float(d["h"][0]), float(d["lat"][-1]))
        if key not in seen:
            seen.add(key)
            yield f, d


def main():
    rnd = int(sys.argv[1])
    if rnd == 1:
        guess = model_grid("gedtm30", smooth_m=60.0)
    else:
        guess = np.load(CACHE / f"base_{rnd - 1}.npz")["h"]
    limits = (E0 + CELL, N0 + CELL, E0 + CELL * (NX - 2), N0 + CELL * (NY - 2))
    out, water = [], []
    files = []
    for pid, (f, d) in enumerate(passes()):
        files.append(f)
        e, n = to_local(d["lon"], d["lat"])
        inside = (e > limits[0]) & (n > limits[1]) & (e < limits[2]) & (n < limits[3])
        z = d["h"] - geoid(d["lon"], d["lat"])
        for b in range(6):
            m = inside & (d["beam"] == b)
            if m.sum() < 50:
                continue
            em, nm, zm = e[m], n[m], z[m]
            # Direction of the beam, for the distance along it.
            fit = np.polyfit(nm, em, 1)
            u = np.array([fit[0], 1.0]) / np.hypot(fit[0], 1.0)
            s = em * u[0] + nm * u[1]
            s0 = s.min()
            wet = mask_at("water", em, nm)
            if wet.sum() > 20:
                water.append(np.column_stack([em[wet], nm[wet], zm[wet], np.full(wet.sum(), pid)]))
            land = ~wet
            if land.sum() < 50:
                continue
            j, r, c = ground_line(s[land] - s0, (zm - bilinear(guess, em, nm))[land])
            # Back to the map. The beam wanders up to 11 m from a straight line, so take the photons' own places.
            ej, nj = place(s[land] - s0, em[land], j), place(s[land] - s0, nm[land], j)
            zj = r + bilinear(guess, ej, nj)
            strong = m.sum() > 0 and c.mean() > 12
            out.append(np.column_stack([ej, nj, zj, c, np.full(len(j), not strong), np.full(len(j), pid)]))
    a = np.concatenate(out)
    a = a[~mask_at("bridge", a[:, 0], a[:, 1]) & ~mask_at("water", a[:, 0], a[:, 1])]
    np.savez_compressed(CACHE / f"laser_ground_{rnd}.npz", e=a[:, 0], n=a[:, 1], z=a[:, 2].astype(np.float32),
                        count=a[:, 3].astype(np.float32), weak=a[:, 4].astype(bool), pass_id=a[:, 5].astype(np.int16),
                        files=np.array([f.name for f in files]))
    w = np.concatenate(water)
    np.savez_compressed(CACHE / "laser_water.npz", e=w[:, 0], n=w[:, 1], z=w[:, 2].astype(np.float32),
                        pass_id=w[:, 3].astype(np.int16), files=np.array([f.name for f in files]))
    print(f"{len(a)} ground points, {len(w)} water photons from {len(files)} passes")


if __name__ == "__main__":
    main()
