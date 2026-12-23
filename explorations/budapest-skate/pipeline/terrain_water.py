"""Level of the Danube and of the lakes, and the shape of their beds.

The laser satellite saw the river on a dozen days between 2018 and 2026. The level changed by three metres from day
to day, but the fall along the river was the same within a few centimetres. That measured fall is used here, moved to the
level NORMAL at Vigado ter. Every lake has a level of its own: measured by the laser where it was hit, otherwise
taken from the height of its shore.

Usage: python terrain_water.py      writes BUILD/terrain_cache/water_levels.json and prints it
"""
import json
from functools import lru_cache

import numpy as np
import shapely
from affine import Affine
from scipy import ndimage

from terrain import CELL, E0, N0, NX, NY, bilinear
from terrain_dem import CACHE
from terrain_masks import EXTRA, burn, masks, river_and_lakes, FINE, FX, FY

NORMAL_KM, NORMAL = 1646.5, 96.5  # the level at the gauge of Vigado ter: 153 cm there, usual for the last years
FALL_KM = np.array([1634.0, 1636.0, 1638.0, 1640.0, 1642.5, 1646.5, 1650.0, 1654.0, 1657.0, 1661.0])
SAME_LEVEL = 40.0  # m: other water this close to the river is part of it
RIVER_DEPTH, RIVER_EXTRA, EXTRA_WITHIN = 3.2, 1.8, 90.0  # m: depth near the shore, more in the middle, distance
LAKE_DEPTH = 1.5
BANK = 14.0  # m: distance in which a natural bank goes down to the full depth
LAKE_BANK = 7.0
SHORE_DROP = 0.4  # m: water of a lake lies this much below the low parts of its shore


@lru_cache(maxsize=1)
def axis():
    """Middle of the river: (line, distance along it, river kilometre) at the points of the decree."""
    p = np.array(EXTRA["river_km"]["points"])
    line = shapely.LineString(p[:, 1:])
    return line, shapely.line_locate_point(line, shapely.points(p[:, 1:])), p[:, 0]


def river_km(e, n):
    line, s, km = axis()
    return np.interp(shapely.line_locate_point(line, shapely.points(e, n)), s, km)


def surface_height(z, half=0.3):
    """Height of a water surface from its photons: the densest 30 cm. None if too few agree."""
    h, edge = np.histogram(z, np.arange(z.min() - 0.5, z.max() + 0.6, 0.1))
    mid = edge[np.convolve(h, np.ones(3), "same").argmax()] + 0.05
    near = z[np.abs(z - mid) < half]
    return (np.median(near), len(near)) if len(near) > max(12, 0.3 * len(z)) else None


@lru_cache(maxsize=1)
def water_photons():
    """Photons at least 20 m inside open water and away from bridges: (points, heights, passes)."""
    with np.load(CACHE / "laser_water.npz") as d:
        e, n, z, p = d["e"], d["n"], d["z"].astype(np.float64), d["pass_id"]
    m = masks()
    open_water = ndimage.distance_transform_edt(m["water"]) * FINE
    near_bridge = ndimage.binary_dilation(m["bridge"], iterations=4)
    j, i = np.rint((n - N0) / FINE).astype(int), np.rint((e - E0) / FINE).astype(int)
    ok = (open_water[j, i] > 8) & ~near_bridge[j, i]
    return np.column_stack([e, n])[ok], z[ok], p[ok]


def river_parts():
    """Ids of the water polygons that share the level of the main river."""
    w = river_and_lakes()
    main = shapely.union_all([g for g, t, i in w if t.get("name") == "Duna"])
    parts = {i for g, t, i in w if t.get("name") == "Duna"}
    grown = True
    while grown:
        new = {i for g, t, i in w if i not in parts and t.get("name") != "Ráckevei-Duna-észak"
               and (t.get("water") in ("river", "harbour", "stream", "canal")) and g.distance(main) < SAME_LEVEL}
        grown = bool(new)
        parts |= new
        main = shapely.union_all([main] + [g for g, t, i in w if i in new])
    return parts, main


def measure_fall(main):
    """Level at each FALL_KM for the normal state of the river, and the passes that it comes from."""
    xy, z, p = water_photons()
    shapely.prepare(main)
    m = shapely.contains_xy(main, xy[:, 0], xy[:, 1])
    xy, z, p = xy[m], z[m], p[m]
    km = river_km(xy[:, 0], xy[:, 1])
    rows = []
    for k in np.unique(p):
        for c in np.arange(FALL_KM[0], FALL_KM[-1], 0.5):
            s = (p == k) & (km >= c) & (km < c + 0.5)
            found = surface_height(z[s]) if s.sum() > 40 else None
            if found and found[1] > 40:
                rows.append((k, km[s].mean(), found[0]))
    r = np.array(rows)
    passes = np.unique(r[:, 0])
    # Unknowns: the shape of the fall at FALL_KM (0 at the gauge) and the level of each pass.
    A = np.zeros((len(r), len(FALL_KM) + len(passes)))
    k = np.clip(np.searchsorted(FALL_KM, r[:, 1]) - 1, 0, len(FALL_KM) - 2)
    f = (r[:, 1] - FALL_KM[k]) / (FALL_KM[k + 1] - FALL_KM[k])
    A[np.arange(len(r)), k], A[np.arange(len(r)), k + 1] = 1 - f, f
    A[np.arange(len(r)), len(FALL_KM) + np.searchsorted(passes, r[:, 0])] = 1
    smooth = np.zeros((len(FALL_KM) - 2, A.shape[1]))
    for q in range(len(FALL_KM) - 2):
        a, b = FALL_KM[q + 1] - FALL_KM[q], FALL_KM[q + 2] - FALL_KM[q + 1]
        smooth[q, q:q + 3] = 0.3 * np.array([1 / a, -1 / a - 1 / b, 1 / b])
    fix = np.zeros((1, A.shape[1]))
    fix[0, np.searchsorted(FALL_KM, NORMAL_KM)] = 1e3
    w = np.ones(len(r))
    for _ in range(20):
        M = np.vstack([A * w[:, None], smooth, fix])
        x = np.linalg.lstsq(M, np.concatenate([r[:, 2] * w, np.zeros(len(smooth) + 1)]), rcond=None)[0]
        err = r[:, 2] - A @ x
        w = 1 / np.sqrt(1 + (err / 0.04) ** 2)
    at_gauge = x[len(FALL_KM):]
    print(f"Danube: {len(passes)} passes, level at Vigado ter {np.sort(at_gauge).round(2)}, median {np.median(at_gauge):.2f}, "
          f"middle error of the common fall {np.median(np.abs(err)) * 100:.1f} cm")
    return NORMAL + x[:len(FALL_KM)]


def still_level(g, tree, z, p, base):
    """Level of a lake: (metres, where from)."""
    k = tree.query(g.buffer(-5), predicate="contains")
    found = [surface_height(z[k][p[k] == q]) for q in np.unique(p[k]) if (p[k] == q).sum() >= 20]
    found = [f[0] for f in found if f]
    if found:
        return float(np.median(found)), f"laser, {len(found)} passes"
    ring = g.buffer(6).exterior if g.geom_type == "Polygon" else shapely.union_all([q.buffer(6).exterior for q in g.geoms])
    c = shapely.get_coordinates(shapely.segmentize(ring, 5.0))
    inside = (c[:, 0] > E0) & (c[:, 1] > N0) & (c[:, 0] < E0 + (NX - 1) * CELL) & (c[:, 1] < N0 + (NY - 1) * CELL)
    if inside.mean() < 0.5:
        return None, "outside the grid"
    return float(np.percentile(bilinear(base, *c[inside].T), 15) - SHORE_DROP), "shore"


def measure(base):
    """All water levels. base: the smooth bare-earth surface, for the shores of lakes without laser points."""
    parts, main = river_parts()
    fall = measure_fall(main)
    xy, z, p = water_photons()
    tree = shapely.STRtree(shapely.points(xy))
    still = {}
    for g, t, i in river_and_lakes():
        if i not in parts:
            level, how = still_level(g, tree, z, p, base)
            if level is not None:
                still[i] = {"level": round(level, 2), "from": how, "name": t.get("name", ""), "area": round(g.area)}
    return {"river_km": FALL_KM.tolist(), "river": fall.round(3).tolist(), "river_parts": sorted(parts), "still": still}


@lru_cache(maxsize=1)
def levels():
    return json.loads((CACHE / "water_levels.json").read_text())


@lru_cache(maxsize=1)
def _bodies():
    g = [(g, i) for g, t, i in river_and_lakes() if i in levels()["river_parts"] or i in levels()["still"]]
    return g, shapely.STRtree([x for x, _ in g])


def window(e, n, step, quay=()):
    """Water in a window of nodes at e (columns) and n (rows): (level, depth of the bed), NaN and 0 outside water.

    quay: lines where the bed is deep at once.
    """
    pic = Affine(step, 0, e[0] - step / 2, 0, step, n[0] - step / 2)
    shape = (len(n), len(e))
    pad = 120.0
    box = shapely.box(e[0] - pad, n[0] - pad, e[-1] + pad, n[-1] + pad)
    level, depth = np.full(shape, np.nan), np.zeros(shape)
    bodies, tree = _bodies()
    hits = [bodies[k] for k in tree.query(box, predicate="intersects")]
    if not hits:
        return level, depth
    # Distances to the shore need the surroundings of the window.
    m = int(np.ceil(pad / step))
    big = (len(n) + 2 * m, len(e) + 2 * m)
    big_pic = Affine(step, 0, pic.c - m * step, 0, step, pic.f - m * step)
    cut = (slice(m, m + len(n)), slice(m, m + len(e)))
    river = [g for g, i in hits if i in levels()["river_parts"]]
    if river:
        wet = burn(river, big_pic, big)
        d = ndimage.distance_transform_edt(wet) * step if not wet.all() else np.full(big, 1e3)
        walls = burn(quay, big_pic, big, touched=True)
        dq = ndimage.distance_transform_edt(~walls) * step if walls.any() else np.full(big, 1e3)
        full = RIVER_DEPTH + RIVER_EXTRA * np.clip((d - BANK) / EXTRA_WITHIN, 0, 1)
        # A natural bank slopes down, a quay wall does not.
        slope = np.where(dq < BANK + step, 1.0, np.clip(d / BANK, 0, 1))
        w = wet[cut]
        # The river falls 1 cm in 100 m: its level is computed every 64 m and interpolated.
        k = max(1, int(64 / step))
        ee, nn = np.meshgrid(np.append(e[::k], e[-1]), np.append(n[::k], n[-1]))
        coarse = np.interp(river_km(ee, nn), levels()["river_km"], levels()["river"])
        x = np.interp(e, np.append(e[::k], e[-1]), np.arange(coarse.shape[1]))
        y = np.interp(n, np.append(n[::k], n[-1]), np.arange(coarse.shape[0]))
        yy, xx = np.meshgrid(y, x, indexing="ij")
        level[w] = ndimage.map_coordinates(coarse, [yy, xx], order=1)[w]
        depth[w] = (full * slope)[cut][w]
    for g, i in hits:
        if i in levels()["still"]:
            wet = burn([g], big_pic, big)
            d = ndimage.distance_transform_edt(wet)[cut] * step
            w = wet[cut]
            level[w] = levels()["still"][i]["level"]
            depth[w] = LAKE_DEPTH * np.clip(d / LAKE_BANK, 0, 1)[w]
    return level, depth


def main():
    out = measure(np.load(CACHE / "base_2.npz")["h"])
    (CACHE / "water_levels.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print("level of the river by kilometre:", *(f"{k:.1f}: {v:.2f}" for k, v in zip(out["river_km"], out["river"])))
    for i, s in sorted(out["still"].items(), key=lambda x: -x[1]["area"])[:25]:
        print(f"{i:14s} {s['area']:8d} m2  {s['level']:7.2f} m  {s['from']:18s} {s['name']}")


if __name__ == "__main__":
    main()
