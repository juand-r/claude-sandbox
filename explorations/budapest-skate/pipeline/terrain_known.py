"""Heights that are known from elsewhere: put into the smooth surface before the streets are laid on it.

The smooth surface of terrain_base.py is blurred where no laser pass is near: at the foot of the Castle hill and on hilltops. Here it is
bent to heights that are known (terrain_extra.json, "levels", each with its evidence, and the summits in OpenStreetMap). The bend fades
out over the range given there, and it leaves the surface alone at good laser points and along the lines of "hold" (kriging; the
curve is exp(-distance / range), because a Gauss curve swings far beyond the points). Then mounds
that rest on laser points on roofs are taken off ("mounds"), and the wrong laser points are dropped ("mounds", "roofs").

Usage: python terrain_known.py
Result: terrain_cache/base_3.npz and ground_obs_3.npz, like the files of round 2 of terrain_base.py
"""
import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist

from common import to_local
from terrain import CELL, E0, N0, NX, NY, OUT_CACHE, bilinear
from terrain_base import ERROR_BY_DISTANCE
from terrain_dem import CACHE, model_grid
from terrain_masks import EXTRA

SAMPLE = 15.0  # m between the points taken from the line of a level
SIZE = 5.0  # m, usual error of the surface where it is corrected
LASER_ERROR = 0.3  # m
LASER_THIN = 20.0  # m between the laser points used
FAR = 5.0  # ranges after which a correction has faded out
ROUND = 1.2  # nodes: a correction is smoothed this much, or it would come to a point at each known height
# Summits: OpenStreetMap gives the height of the top, but its mark can lie beside it.
PEAK_REACH, PEAK_RANGE, PEAK_ERROR = 24.0, 90.0, 0.7  # m
PEAK_LASER = 25.0  # m: a laser point this close to the top is better evidence than the map
PEAK_LEAST = 1.0  # m: smaller differences are left alone
CANOPY = 4.0  # m: a top this much higher than the satellites saw trees and houses there is an error of the map
MOUND = 1.5  # m above the surroundings: laser points of a mound that are dropped


def level_points(level, xy):
    """(which points xy lie within "reach" of the line of a level, the height of the line at the nearest place)"""
    line = np.array(level["line"], float)
    if len(line) == 1:
        return np.hypot(*(xy - line[0, :2]).T) < level["reach"], np.full(len(xy), line[0, 2])
    g, p = shapely.LineString(line[:, :2]), shapely.points(xy)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line[:, :2], axis=0).T))])
    return shapely.distance(g, p) < level["reach"], np.interp(shapely.line_locate_point(g, p), s, line[:, 2])


def samples(level):
    """Points along the line of a level: [n, 3]"""
    line = np.array(level["line"], float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line[:, :2], axis=0).T))])
    q = np.unique(np.concatenate([s, np.arange(0, s[-1], SAMPLE)]))
    return np.column_stack([np.interp(q, s, line[:, k]) for k in range(3)])


def summits(h, laser):
    """Tops of hills in OpenStreetMap that our surface cuts off: [(e, n, height)]"""
    import pickle
    with open(CACHE / "osm_ele.pkl", "rb") as f:
        rows = [(x, *to_local(lon, lat)) for _, lon, lat, x in pickle.load(f) if x.get("natural") == "peak" and x.get("name") not in EXTRA["peaks_left_out"]]
    seen = model_grid("glo30")
    a = np.arange(0, 2 * np.pi, np.pi / 8)
    ring = np.vstack([[0, 0], *[np.column_stack([r * np.cos(a), r * np.sin(a)]) for r in (8, 16, PEAK_REACH)]])
    out = []
    for t, e, n in rows:
        x, y = (np.array([e, n]) + ring).T
        if not ((x > E0 + 400) & (x < E0 + CELL * NX - 400) & (y > N0 + 400) & (y < N0 + CELL * NY - 400)).all():
            continue
        z, ours = float(t["ele"].replace(",", ".")), bilinear(h, x, y)
        k = ours.argmax()
        lack, top = z - ours[k], bilinear(seen, x, y).max()
        near = laser.query([x[k], y[k]])[0]
        use = lack > PEAK_LEAST and near > PEAK_LASER and z < top + CANOPY
        if abs(lack) > PEAK_LEAST:
            print(f"  {'raised' if use else 'left  '} {t.get('name', 'no name'):22s} ({x[k]:6.0f}, {y[k]:6.0f}) map {z:.0f}, ours {ours[k]:.1f}, satellites {top:.1f}, laser {near:.0f} m away")
        if use:
            out.append((x[k], y[k], z))
    return out


def bend(h, err, points, error, reach, laser):
    """Bend h (in place) to the points [n, 3] and lower its expected error there. laser: [n, 3] points that hold it."""
    far = FAR * reach
    lo, hi = points[:, :2].min(0) - far, points[:, :2].max(0) + far
    i0, j0 = np.maximum(((lo - [E0, N0]) / CELL).astype(int), 0)
    i1, j1 = np.minimum(((hi - [E0, N0]) / CELL).astype(int) + 1, [NX - 1, NY - 1])
    held = laser[((laser[:, :2] > lo) & (laser[:, :2] < hi)).all(1)]
    _, first = np.unique(np.floor(held[:, :2] / LASER_THIN), axis=0, return_index=True)
    held = held[first]
    held = held[cKDTree(points[:, :2]).query(held[:, :2])[0] > min(reach / 3, 12.0)] if len(held) else held  # beside a level the level counts
    xy = np.vstack([points[:, :2], held[:, :2]])
    r = np.concatenate([points[:, 2], held[:, 2]]) - bilinear(h, *xy.T)
    r[len(points):] = np.clip(r[len(points):], -1, 1)
    noise = np.concatenate([np.full(len(points), error), np.full(len(held), LASER_ERROR)])
    c = np.linalg.solve(SIZE ** 2 * np.exp(-cdist(xy, xy) / reach) + np.diag(noise ** 2), r)
    e, n = E0 + CELL * np.arange(i0, i1 + 1), N0 + CELL * np.arange(j0, j1 + 1)
    nodes = np.stack(np.meshgrid(e, n), -1).reshape(-1, 2)
    change = np.concatenate([SIZE ** 2 * np.exp(-cdist(q, xy) / reach) @ c for q in np.array_split(nodes, len(nodes) // 4000 + 1)])
    part = (slice(j0, j1 + 1), slice(i0, i1 + 1))
    h[part] += ndimage.gaussian_filter(change.reshape(len(n), len(e)), ROUND).astype(h.dtype)
    d = cKDTree(points[:, :2]).query(nodes)[0].reshape(len(n), len(e))
    small, large, scale = ERROR_BY_DISTANCE
    err[part] = np.minimum(err[part], error + (large - small) * (1 - np.exp(-d / scale)) + 3 * np.maximum(d / reach - 1, 0))


def take_off(h, mound):
    """Lower a mound (in place) to a surface stretched over it from the ground around. Returns that surface and the area."""
    (e, n), r = mound["at"], mound["radius"]
    i, j, k = int((e - E0) / CELL), int((n - N0) / CELL), int(r / CELL) + 3
    part = (slice(j - k, j + k + 1), slice(i - k, i + k + 1))
    y, x = np.mgrid[part]
    inside = np.hypot(E0 + CELL * x - e, N0 + CELL * y - n) < r
    f = h[part].astype(float)
    f[inside] = f[~inside].mean()
    for _ in range(40 * k):
        f[inside] = ndimage.uniform_filter(f, 3, mode="nearest")[inside]
    before = h[part].max()
    h[part] = np.where(inside, np.minimum(h[part], f), h[part])
    print(f"  mound {mound['name']}: top {before:.1f} m lowered to {h[part][inside].max():.1f} m")
    return lambda a, b: (np.hypot(a - e, b - n) < r), lambda a, b: bilinear(h, a, b)


def main():
    with np.load(CACHE / "base_2.npz") as d:
        h, err = d["h"].copy(), d["err"].copy()
    with np.load(CACHE / "ground_obs_2.npz") as d:
        obs = {k: d[k] for k in d.files}
    keep = np.ones(len(obs["z"]), bool)
    for mound in EXTRA["mounds"]:
        inside, ground = take_off(h, mound)
        k = np.flatnonzero(inside(obs["e"], obs["n"]))
        keep[k[obs["z"][k] > ground(obs["e"][k], obs["n"][k]) + MOUND]] = False
    for roof in EXTRA["roofs"]:
        e0, n0, e1, n1 = roof["box"]
        k = (obs["e"] > e0) & (obs["e"] < e1) & (obs["n"] > n0) & (obs["n"] < n1)
        if not k.any():
            raise ValueError(f"no laser point in {roof}")
        keep &= ~k
    print(f"  {(~keep).sum()} laser points dropped")
    obs = {k: v[keep] for k, v in obs.items()}
    good = obs["prob"] > 0.6
    laser = np.column_stack([obs["e"], obs["n"], obs["z"]])[good]
    before = h.copy()
    tops = np.array(summits(h, cKDTree(laser[:, :2])))
    # Tops that stand close together are bent in one go.
    from scipy.sparse.csgraph import connected_components
    group = connected_components(cKDTree(tops[:, :2]).sparse_distance_matrix(cKDTree(tops[:, :2]), 4 * PEAK_RANGE))[1]
    for g in range(group.max() + 1):
        bend(h, err, tops[group == g], PEAK_ERROR, PEAK_RANGE, laser)
    for name in dict.fromkeys(x["group"] for x in EXTRA["levels"]):
        some = [x for x in EXTRA["levels"] if x["group"] == name]
        points = np.vstack([samples(x) for x in some])
        keep = [samples({"line": [[*p, 0] for p in x["line"]]}) for x in EXTRA["hold"]]
        keep = np.vstack([np.column_stack([k[:, :2], bilinear(before, *k[:, :2].T)]) for k in keep])
        bend(h, err, points, min(x["error"] for x in some), some[0]["range"], np.vstack([laser, keep]))
        print(f"  {name}: {len(points)} points, middle change {np.median(points[:, 2] - bilinear(before, *points[:, :2].T)):+.1f} m, "
              f"left {np.abs(points[:, 2] - bilinear(h, *points[:, :2].T)).max():.1f} m")
    change = h - before
    print(f"smooth surface changed by more than 0.5 m on {(np.abs(change) > 0.5).sum() * CELL ** 2 / 1e6:.2f} km2, {change.min():+.1f} to {change.max():+.1f} m")
    OUT_CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT_CACHE / "base_3.npz", h=h, err=err)
    np.savez_compressed(OUT_CACHE / "ground_obs_3.npz", **obs)


if __name__ == "__main__":
    main()
