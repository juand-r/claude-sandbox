"""Fit a smooth bare-earth surface through the laser ground points.

The surface is  h = prior + r.  The prior is GEDTM30 (smoothed in the plain, where its bumps are houses and trees).
r is the most likely error of the prior, given the laser points: a random field with a given size and range (kriging,
written as a sparse system so that it can be solved for ten million grid nodes: with K = tau (kappa^2 - Laplace), the
field solves (K'K + A'WA) r = A'W d, where A reads the grid at the points, W are their weights and d their heights).

Many laser points are not on the ground (roofs, parked trucks, dense crowns). Each point therefore has a probability to
be ground. It is computed from its distance to the surface, the surface is fitted again, and so on. Points above
the surface are suspected much more easily than points below it.

Usage: python terrain_base.py 1|2       round 2 uses the ground points of terrain_laser.py 2
Result: BUILD/terrain_cache/base_<round>.npz (h and its expected error err) and the points with their probability in
ground_obs_<round>.npz
"""
import sys
import time
from dataclasses import dataclass

import numpy as np
from affine import Affine
from scipy import ndimage

from terrain import CELL, E0, N0, NX, NY, bilinear
from terrain_dem import CACHE, model_grid
from terrain_lines import all_edges
from terrain_masks import EXTRA, FINE, FX, FY, burn, masks
from terrain_solver import Points, field

LEVELS = (8, 4, 2, 1)  # grid spacings in units of CELL, coarse to fine
CG_STEPS = {8: 200, 4: 250, 2: 250, 1: 250}  # steps of the iterative solver
# Spread of the ground points around the surface during the rounds of one level: wide first, then tight.
SPREADS = {8: (4.0, 2.5, 1.8), 4: (1.5, 1.0), 2: (0.8, 0.6), 1: (0.5,)}
FIRST_SPREAD = 2.5
LASER_ERROR = 0.25  # m, height error of one pass on flat ground
LASER_SHIFT = 4.0  # m, position error of the beam; on a slope it becomes a height error
UP_RANGE, DOWN_RANGE = 25.0, 12.0  # m, heights over which wrong points are spread above and below the ground
# The first guess: in blocks of 128 m the height below which one point in six lies.
BLOCK, BLOCK_SHARE, BLOCK_MIN = 128.0, 0.17, 12
FILL = 0.05  # weight of the wider surroundings in a block without points
ERROR_BY_DISTANCE = (0.25, 1.45, 90.0)  # m: error at a laser point, far from all, and the distance scale between
NEAR_WATER, NEAR_QUAY = 12.0, 32.0  # m: the satellite model is not used this close to water
# A laser point this close to open water (m), and no higher than this above the water that the same pass saw nearby, is taken
# for water. Within 12 m of the shore two thirds of the lowest points were the river itself.
SHORE, ABOVE_WATER, WATER_REACH = 24.0, 2.0, 400.0
MIN_LAND = 0.1  # share of land below which the share of buildings on it means nothing
QUAY_LAND = 103.5  # m: usual height of the streets just behind the quays of the Danube
# The banks between these two values of n have hardly any laser points (none north of 200), and the satellite model blurs the
# houses into them.
# So the ground there is limited to what the passes farther up and down the river saw: lower quays 101.4 to 102.3 m, upper
# quay streets 103.4 to 105.7 m. Behind the quays the limit rises, slowly in Pest and fast below Castle Hill.
UNSEEN_BANK = (-800.0, 2000.0)
QUAY_LIMITS = ((18.0, 102.0), (45.0, 105.5))  # (distance from the river, highest ground), both in m
RISE_BEHIND = {"pest": 0.02, "buda": 0.5}
MOUND = 3.0  # m: between houses in the plain the satellite model may stand this far above the low end of the laser points
GRID = Affine(CELL, 0, E0 - CELL / 2, 0, CELL, N0 - CELL / 2)
# Shares of buildings between which the satellite model gives way to the lower envelope. Held-out laser points on streets,
# more than 50 m from other points: below 16 % the satellite model is better (spread 1.15 m against 1.64), above it worse.
BUILT_UP = (0.14, 0.24)


@dataclass
class Prior:
    """Size (standard deviation, m) and range (m) of the error of the prior surface."""
    sd_plain: float = 1.5
    range_plain: float = 500.0
    sd_hills: float = 2.5
    sd_houses: float = 3.0  # added in proportion to the share of ground that is built over
    range_hills: float = 220.0
    smooth_plain: float = 60.0  # m, Gauss filter of the prior surface
    smooth_hills: float = 8.0
    slope_plain: float = 0.03  # slopes at the 150 m scale below this are "plain" ...
    slope_hills: float = 0.08  # ... and above this "hills"


def load_obs(rnd):
    """Ground points averaged over each terrain cell and pass: (e, n, z, count, start probability, pass)."""
    d = np.load(CACHE / f"laser_ground_{rnd}.npz")
    e, n, z, c, p = d["e"], d["n"], d["z"].astype(np.float64), d["count"], d["pass_id"].astype(np.int64)
    i = np.floor((e - E0) / CELL).astype(np.int64)
    j = np.floor((n - N0) / CELL).astype(np.int64)
    key = (j * NX + i) * 1000 + p
    _, inv = np.unique(key, return_inverse=True)
    w = np.bincount(inv, c)
    mean = [np.bincount(inv, c * v) / w for v in (e, n, z)]
    pid = np.zeros(len(w), np.int64)
    pid[inv] = p
    build = masks()["building"]
    dist = ndimage.distance_transform_edt(~build).astype(np.float32) * FINE
    a = np.clip(np.rint((mean[1] - N0) / FINE).astype(int), 0, FY - 1)
    b = np.clip(np.rint((mean[0] - E0) / FINE).astype(int), 0, FX - 1)
    dd = dist[a, b]
    # The laser spot is 11 m wide and may lie 5 m aside, so points close to a house can be its roof.
    start = np.where(dd < 6, 0.4, np.where(dd < 12, 0.75, 0.92))
    out = dict(e=mean[0], n=mean[1], z=mean[2], count=w, start=start, pid=pid)
    keep = (dd > 0) & ~seen_water(out, np.floor(a * FINE / CELL).astype(int), np.floor(b * FINE / CELL).astype(int))
    return {k: v[keep] for k, v in out.items()}


def seen_water(obs, j, i):
    """True for points beside open water that lie at the level at which the same pass saw the water itself."""
    k = int(CELL / FINE)
    shore = ndimage.distance_transform_edt(~masks()["water"][::k, ::k])[np.minimum(j, NY - 1), np.minimum(i, NX - 1)] * CELL < SHORE
    with np.load(CACHE / "laser_water.npz") as d:
        water = {k: d[k] for k in ("e", "n", "z", "pass_id")}
    out = np.zeros(len(shore), bool)
    for pid in np.unique(obs["pid"][shore]):
        mine, w = np.flatnonzero(shore & (obs["pid"] == pid)), water["pass_id"] == pid
        if not w.any():
            continue
        order = np.argsort(water["n"][w])  # a pass runs from north to south, so the northing says where along it
        north, z = water["n"][w][order], water["z"][w][order]
        lo, hi = [np.searchsorted(north, obs["n"][mine] + s * WATER_REACH) for s in (-1, 1)]
        for q, a, b in zip(mine, lo, hi):
            out[q] = b > a and obs["z"][q] < np.median(z[a:b]) + ABOVE_WATER
    return out


def lower_envelope(obs, v):
    """Low end of the values v of the points in each block, as a smooth surface on the terrain grid.

    Blocks that saw only roofs are outvoted by their neighbours, gaps are filled from the wider surroundings.
    """
    k = int(BLOCK / CELL)
    ny, nx = NY // k + 1, NX // k + 1
    b = ((obs["n"] - N0) / BLOCK).astype(int) * nx + ((obs["e"] - E0) / BLOCK).astype(int)
    order = np.lexsort((v, b))
    blocks, first, count = np.unique(b[order], return_index=True, return_counts=True)
    good = count >= BLOCK_MIN
    low = np.full(ny * nx, np.nan)
    low[blocks[good]] = v[order][(first + BLOCK_SHARE * count).astype(int)[good]]
    pad = np.pad(low.reshape(ny, nx), 2, constant_values=np.nan)
    win = np.lib.stride_tricks.sliding_window_view(pad, (5, 5)).reshape(ny, nx, 25)
    have = np.isfinite(win).sum(2) >= 3
    med = np.zeros((ny, nx))
    med[have] = np.nanmedian(win[have], axis=1)
    full = np.full((ny, nx), med[have].mean())
    for sigma in (16, 8, 4, 2, 1):
        w = ndimage.gaussian_filter(have.astype(float), sigma)
        full = (ndimage.gaussian_filter(med * have, sigma) + FILL * full) / (w + FILL)
    y, x = np.meshgrid(np.arange(NY) / k - 0.5, np.arange(NX) / k - 0.5, indexing="ij")
    return ndimage.map_coordinates(full, [y, x], order=3, mode="nearest").astype(np.float32)


def buda_side():
    """1 west of the Danube, 0 east of it, on the terrain grid."""
    line = np.array(EXTRA["river_km"]["points"])[:, 1:]
    line = line[np.argsort(line[:, 1])]
    bank = np.interp(N0 + CELL * np.arange(NY), line[:, 1], line[:, 0])
    return (E0 + CELL * np.arange(NX) < bank[:, None]).astype(np.float32)


def hilliness(guess, prior):
    """0 in the plain, 1 in the hills, from the slope at the scale of 150 m. All hills lie west of the river.

    East of it only the big houses look like hills in the satellite model, the Parliament most of all."""
    s = ndimage.gaussian_filter(guess, 100 / CELL)
    gy, gx = np.gradient(s, CELL)
    slope = np.hypot(gx, gy)
    t = np.clip((slope - prior.slope_plain) / (prior.slope_hills - prior.slope_plain), 0, 1)
    return ndimage.gaussian_filter(t.astype(np.float32), 100 / CELL) * buda_side()


def built_share():
    """Share of the land covered by buildings within about 200 m, on the terrain grid."""
    k, m = int(CELL / FINE), masks()
    house, land = [ndimage.gaussian_filter(x.astype(np.float32), 80 / FINE)[::k, ::k] for x in (m["building"], ~m["water"])]
    return house / np.maximum(land, MIN_LAND)


def without_water(h):
    """The satellite model with its water replaced by what the land beside it suggests.

    The pixels of 30 m mix river and quay. Next to a quay wall they are dropped too, or the bank would come out too low.
    Below Gellert Hill the land beside the quay is a rock face, so there the model itself sets the upper limit.
    """
    k = int(CELL / FINE)
    wet = masks()["water"][::k, ::k]
    quay = burn([g for g, kind in all_edges()[0] if kind == "quay"], GRID, wet.shape, touched=True)
    beside = ndimage.distance_transform_edt(~quay) * CELL < NEAR_QUAY
    drop = (ndimage.distance_transform_edt(~wet) * CELL < NEAR_WATER) | beside
    land = (~drop).astype(np.float32)
    full = np.full(h.shape, h[~drop].mean(), np.float32)
    for sigma in (64, 32, 16, 8, 4, 2):
        w = ndimage.gaussian_filter(land, sigma)
        full = (ndimage.gaussian_filter(h * land, sigma) + FILL * full) / (w + FILL)
    full = np.where(beside, np.minimum(full, np.maximum(h, QUAY_LAND)), full)
    return np.where(drop, full, h)


def limit_bank(h):
    """The surface with the banks that the laser hardly saw cut down to the usual height of the quays."""
    k = int(CELL / FINE)
    lakes, _ = ndimage.label(masks()["water"][::k, ::k])
    river = lakes == np.bincount(lakes[lakes > 0]).argmax()
    away = ndimage.distance_transform_edt(~river) * CELL
    (low_width, low), (width, high) = QUAY_LIMITS
    rise = np.where(buda_side() > 0.5, RISE_BEHIND["buda"], RISE_BEHIND["pest"])
    limit = np.where(away <= low_width, low, high + rise * np.maximum(away - width, 0))
    n = N0 + CELL * np.arange(h.shape[0])
    limit[(n < UNSEEN_BANK[0]) | (n > UNSEEN_BANK[1])] = np.inf
    return np.minimum(h, limit)


def prior_surface(prior):
    raw = without_water(model_grid("gedtm30"))
    t = hilliness(raw, prior)
    plain = ndimage.gaussian_filter(raw, prior.smooth_plain / CELL)
    hills = ndimage.gaussian_filter(raw, prior.smooth_hills / CELL)
    return plain * (1 - t) + hills * t, t


def ground_probability(err, spread, start):
    """Chance that a point is ground, given its height above the surface and its chance before looking."""
    ground = start * np.exp(-0.5 * (err / spread) ** 2) / (spread * np.sqrt(2 * np.pi))
    above = (1 - start) * 0.85 / UP_RANGE * (err > -spread)
    below = (1 - start) * 0.15 / DOWN_RANGE + 1e-4
    return ground / (ground + above + below)


def fit(obs, prior=Prior(), levels=LEVELS, verbose=True):
    """Fit the surface. Returns (h on the grid of the last level, probability of each point to be ground)."""
    base, t = prior_surface(prior)
    built = built_share()
    slope = np.hypot(*np.gradient(ndimage.gaussian_filter(base, 2), CELL))
    err2 = LASER_ERROR ** 2 + (LASER_SHIFT * bilinear(slope, obs["e"], obs["n"])) ** 2
    floor = lower_envelope(obs, obs["z"])
    base = base - (1 - t) * np.clip(built / BUILT_UP[0], 0, 1) * np.maximum(base - floor - MOUND, 0)
    # In the town the satellite model stands on the roofs. There the first guess is the low end of the laser points:
    # directly in the plain, as a correction of the model in the hills. It may only lower the model: at the foot of a hill the
    # points of the slope would lift the streets below.
    low = lower_envelope(obs, obs["z"] - bilinear(base, obs["e"], obs["n"]))
    town = np.clip((built - BUILT_UP[0]) / (BUILT_UP[1] - BUILT_UP[0]), 0, 1)
    base = base + town * np.minimum(t * low + (1 - t) * (floor - base), 0)
    low = low * (1 - town)
    d = obs["z"] - bilinear(base, obs["e"], obs["n"])
    # Trust in a point grows with the number of its photons, up to about 30.
    trust = np.minimum(obs["count"] / 30, 1.0) ** 0.5
    r, before = None, None
    prob = ground_probability(d - bilinear(low, obs["e"], obs["n"]), np.hypot(FIRST_SPREAD, np.sqrt(err2)), obs["start"])
    for lev in levels:
        t0, cell = time.time(), CELL * lev
        tl = t[::lev, ::lev].astype(np.float64)
        ny, nx = tl.shape
        sd = prior.sd_plain * (1 - tl) + prior.sd_hills * tl + prior.sd_houses * built[::lev, ::lev]
        rng = prior.range_plain * (1 - tl) + prior.range_hills * tl
        kappa2 = 8.0 / rng ** 2
        tau = 1 / np.sqrt(4 * np.pi * kappa2) / sd
        r = np.zeros((ny, nx)) if r is None else refine(r, ny, nx, before // lev)
        points = Points((obs["e"] - E0) / cell, (obs["n"] - N0) / cell, (ny, nx))
        for spread in SPREADS[lev]:
            here = np.hypot(spread, np.sqrt(err2))
            if r.any():
                prob = ground_probability(d - points.read(r), here, obs["start"])
            w = prob * trust / (err2 + (0.15 * spread) ** 2)
            r, left = field(r, cell, kappa2, tau ** 2, points, w, d, CG_STEPS[lev])
            if verbose:
                e = (d - points.read(r))[prob > 0.5]
                print(f"  {cell:.0f} m grid, spread {spread} m: residual {left:.1e}, ground share {np.mean(prob > .5):.2f}, "
                      f"rms of ground points {np.sqrt(np.mean(e ** 2)):.2f} m, {time.time() - t0:.0f} s", flush=True)
        before = lev
    return base[::levels[-1], ::levels[-1]] + r, prob


def expected_error(obs, prob):
    """Usual error of the surface in m. It grows with the distance to the next laser point, as measured by
    `terrain_check.py holdout`, and is larger between houses."""
    seen = np.zeros((NY, NX), bool)
    good = prob > 0.5
    seen[np.rint((obs["n"][good] - N0) / CELL).astype(int), np.rint((obs["e"][good] - E0) / CELL).astype(int)] = True
    d = ndimage.distance_transform_edt(~seen) * CELL
    near, far, reach = ERROR_BY_DISTANCE
    return (near + (far - near) * (1 - np.exp(-d / reach))) * (1 + 2 * built_share())


def refine(r, ny, nx, k):
    """Bring a coarse node grid to a grid that is k times finer, cubic."""
    y, x = np.meshgrid(np.arange(ny) / k, np.arange(nx) / k, indexing="ij")
    return ndimage.map_coordinates(r, [y, x], order=3, mode="nearest")


def main():
    rnd = int(sys.argv[1])
    obs = load_obs(rnd)
    print(f"{len(obs['z'])} cells with laser ground, {len(np.unique(obs['pid']))} passes")
    h, prob = fit(obs)
    h = limit_bank(h)
    np.savez_compressed(CACHE / f"base_{rnd}.npz", h=h.astype(np.float32), err=expected_error(obs, prob).astype(np.float32))
    np.savez_compressed(CACHE / f"ground_obs_{rnd}.npz", prob=prob.astype(np.float32), **obs)


if __name__ == "__main__":
    main()
