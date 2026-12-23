"""Last step: the 8 m grid of the contract, with walls, quays, water and level streets.

The smooth surface of terrain_base.py blurs every edge over 30-50 m, because the satellites did. Here a correction is added to
it. The correction bends like a thin elastic plate that is cut along the mapped walls, quays and cliffs. It is pulled

- to zero, strongly where laser points are near, weakly between houses, hardly at all next to a wall
- to the heights of the streets, at points spread over their whole width, so that streets come out level from side to side
- to the laser points again
- to the bed of the river and of the lakes

An 8 m grid cannot show a wall, only a steep slope one cell wide. The streets pull hardest, so this slope falls under houses and into the
river beside a quay, as far as there is room. Where a way still differs from the grid, terrain_strips.py gives it its exact heights.

Usage: python terrain_grid.py
Result: BUILD/terrain.npz (h, water) and BUILD/terrain_far.npz (h), see docs/CONTRACT.md
"""
import os
import pickle
import time

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree

from ground_decks import DECKS
from terrain import CELL, E0, FAR_CELL, FAR_E0, FAR_N, FAR_N0, N0, NX, NY, OUT_CACHE, TERRAIN, TERRAIN_FAR, bilinear
from terrain_base import GRID, ground_probability
from terrain_dem import resample
from terrain_lines import CUTS, SMOOTH_ERROR, all_edges, edges_in, wall_zone
from terrain_masks import burn
from terrain_solver import Points, plate
from terrain_water import window

REACH = 9.5  # m: a street that lies higher or lower than the smooth surface takes its surroundings along this far
STIFF = (REACH / CELL) ** 4
STEPS = (120, 200)  # of the iterative solver, before and after the second look at the laser points
LASER_WEIGHT = 0.5  # of the laser points in a cell, compared with the smooth surface at a laser point
LASER_ERROR, LASER_SHIFT = 0.25, 4.0  # m: error of the height and of the place of a laser point
LASER_SPREAD = 0.8  # m: usual distance of a true ground point from the surface
CUT_DISTANCE = 6.0  # m: laser points closer to a wall than this may belong to its other side
SPACING = 4.0  # m between the points that spread the height of a street over its width
WEIGHT = {"street": 8.0, "rail": 4.0, "path": 2.0, "steps": 0.5}  # of each such point
# Where a street reaches a bridge, the way below may lie 7 m lower only one cell away. The street keeps its height there.
BRIDGE_END, END_FACTOR = 14.0, 4.0  # m before the bridge, times the usual weight
WATER_WEIGHT, FREE = 20.0, 0.003
BESIDE_QUAY = 12.0  # m: here the bed gives way, so that the quay is level up to its edge
# The laser measured 101.7 to 102.0 m on the lower quays from Arpad hid to Rakoczi hid. The strip beside a quay wall is
# pulled to that height, more softly than to a street.
QUAY_TOP, QUAY_STRIP, QUAY_WEIGHT = 101.8, 14.0, 0.15


def grid_cuts(lines):
    """Which links between neighbouring nodes are crossed by a line. Returns (east links, north links)."""
    cx, cy = np.zeros((NY, NX - 1), bool), np.zeros((NY - 1, NX), bool)
    for line in lines:
        p = (shapely.get_coordinates(line) - [E0, N0]) / CELL + 1e-4  # never exactly on a node
        for (x0, y0), (x1, y1) in zip(p[:-1], p[1:]):
            lo, hi = sorted((y0, y1))
            j = np.arange(max(0, int(np.ceil(lo))), min(NY - 1, int(np.floor(hi))) + 1)
            if len(j):
                i = np.floor(x0 + (x1 - x0) * (j - y0) / (y1 - y0)).astype(int)
                m = (i >= 0) & (i < NX - 1)
                cx[j[m], i[m]] = True
            lo, hi = sorted((x0, x1))
            i = np.arange(max(0, int(np.ceil(lo))), min(NX - 1, int(np.floor(hi))) + 1)
            if len(i):
                j = np.floor(y0 + (y1 - y0) * (i - x0) / (x1 - x0)).astype(int)
                m = (j >= 0) & (j < NY - 1)
                cy[j[m], i[m]] = True
    return cx, cy


def bends(cx, cy):
    """Where the second differences exist: 1, or 0 where they reach across a cut. So a wall is a free edge of the plate."""
    xx, yy, xy = [np.zeros((NY, NX), np.float32) for _ in range(3)]
    xx[:, 1:-1] = ~(cx[:, 1:] | cx[:, :-1])
    yy[1:-1] = ~(cy[1:] | cy[:-1])
    xy[:-1, :-1] = ~(cx[1:] | cx[:-1] | cy[:, 1:] | cy[:, :-1])
    return xx, yy, xy


def bent(h, wx, wy, wq):
    """D' W D h: the force with which a plate keeps the shape h."""
    out = np.zeros(h.shape, np.float32)
    a = wx[:, 1:-1] * (h[:, 2:] - 2 * h[:, 1:-1] + h[:, :-2])
    out[:, 2:] += a
    out[:, :-2] += a
    out[:, 1:-1] -= 2 * a
    a = wy[1:-1] * (h[2:] - 2 * h[1:-1] + h[:-2])
    out[2:] += a
    out[:-2] += a
    out[1:-1] -= 2 * a
    a = 2 * wq[:-1, :-1] * (h[1:, 1:] - h[1:, :-1] - h[:-1, 1:] + h[:-1, :-1])
    out[1:, 1:] += a
    out[:-1, :-1] += a
    out[1:, :-1] -= a
    out[:-1, 1:] -= a
    return out


def all_water():
    """(level of the water, depth of the bed) on the grid, worked out in blocks."""
    level, depth = np.full((NY, NX), np.nan, np.float32), np.zeros((NY, NX), np.float32)
    e, n = E0 + CELL * np.arange(NX), N0 + CELL * np.arange(NY)
    for j in range(0, NY, 512):
        for i in range(0, NX, 512):
            s = (slice(j, j + 512), slice(i, i + 512))
            box = shapely.box(e[s[1]][0] - 60, n[s[0]][0] - 60, e[s[1]][-1] + 60, n[s[0]][-1] + 60)
            level[s], depth[s] = window(e[s[1]], n[s[0]], CELL, [g for g, k in edges_in(box) if k == "quay"])
    return level, depth


def distance(mask):
    return ndimage.distance_transform_edt(~mask).astype(np.float32) * CELL


def bridge_ends():
    """The places where bridges meet the ground, as a search tree."""
    with open(DECKS, "rb") as f:
        ways = [w for d in pickle.load(f)["deck"] for w in d["way"]]
    return cKDTree([w["line"][k][:2] for w in ways for k, on in zip((0, -1), w["on_ground"]) if on])


def street_points():
    """Points spread over the streets with the height of their middle line: (e, n, z, weight)."""
    with open(OUT_CACHE / "roads_z.pkl", "rb") as f:
        roads = pickle.load(f)
    bridges = bridge_ends()
    out = []
    for r in roads.values():
        p, half = r["xyz"], r["half"]
        kind = r["tags"].get("highway") or "rail"
        kind = kind if kind in ("rail", "steps") else ("street" if half >= 2.5 else "path")
        d = np.hypot(*np.diff(p[:, :2], axis=0).T)
        s = np.concatenate([[0], np.cumsum(d)])
        q = np.arange(SPACING / 2, s[-1], SPACING) if s[-1] > SPACING else np.array([s[-1] / 2])
        k = np.minimum(np.searchsorted(s, q, side="right") - 1, len(d) - 1)
        u = np.diff(p[:, :2], axis=0)[k] / np.maximum(d[k], 0.01)[:, None]
        mid = np.column_stack([np.interp(q, s, p[:, c]) for c in range(3)])
        weight = np.full(len(q), WEIGHT[kind])
        at_bridge = bridges.query(p[[0, -1], :2])[0] < 0.5
        weight[(at_bridge[0] & (q < BRIDGE_END)) | (at_bridge[1] & (q > s[-1] - BRIDGE_END))] *= END_FACTOR
        for o in np.linspace(-half, half, 2 * int(np.ceil(half / SPACING)) + 1):
            out.append(np.column_stack([mid[:, 0] - u[:, 1] * o, mid[:, 1] + u[:, 0] * o, mid[:, 2], weight]))
    p = np.concatenate(out)
    lo, hi = np.array([E0, N0]) + 2 * CELL, np.array([E0 + CELL * (NX - 3), N0 + CELL * (NY - 3)])
    return p[((p[:, :2] > lo) & (p[:, :2] < hi)).all(1)].T


def to_points(e, n):
    return Points((e - E0) / CELL, (n - N0) / CELL, (NY, NX))


def near_grid():
    """The 8 m grid: (h, level of the water)."""
    t0 = time.time()

    def say(what):
        print(f"  {time.time() - t0:5.0f} s  {what}", flush=True)

    with np.load(OUT_CACHE / "base_3.npz") as d:
        smooth, far = d["h"].astype(np.float32), d["err"]
    edges = all_edges()[0]
    masks = bends(*grid_cuts([g for g, k in edges if k in CUTS]))
    zone, err = wall_zone(edges, GRID, smooth.shape)
    say("walls")
    level, depth = all_water()
    wet = np.isfinite(level)
    quay = distance(burn([g for g, k in edges if k == "quay"], GRID, wet.shape, touched=True))
    say("water")
    pull = (SMOOTH_ERROR ** 2 / (SMOOTH_ERROR ** 2 + err ** 2 + far ** 2)).astype(np.float32)
    aim = smooth.copy()
    strip = ~wet & (quay < QUAY_STRIP) & (distance(wet) < QUAY_STRIP)
    aim[strip], pull[strip] = QUAY_TOP, QUAY_WEIGHT
    aim[wet], pull[wet] = (level - depth)[wet], WATER_WEIGHT
    free = wet & (quay < BESIDE_QUAY)
    aim[free], pull[free] = QUAY_TOP, FREE
    # The correction starts flat. Next to walls and in water it must also take back the bends of the smooth surface.
    loose = np.where(wet, 1, zone).astype(np.float32)
    rhs = pull * (aim - smooth) - STIFF * bent(smooth, *(m * loose for m in masks))
    say("pulls")
    matrix = np.zeros((5, NY, NX), np.float32)
    e, n, z, w = street_points()
    p = to_points(e, n)
    on_water = wet[np.rint((n - N0) / CELL).astype(int), np.rint((e - E0) / CELL).astype(int)]
    p.gather(np.where(on_water & (z < QUAY_TOP - 3), 0, w), z - p.read(smooth), matrix, rhs)  # no landing stages
    say(f"{len(z)} street points")
    with np.load(OUT_CACHE / "ground_obs_3.npz") as d:
        o = {k: d[k] for k in d.files}
    walls = shapely.STRtree([g for g, k in edges if k in CUTS])
    clear = np.ones(len(o["z"]), bool)
    clear[np.unique(walls.query(shapely.points(o["e"], o["n"]), predicate="dwithin", distance=CUT_DISTANCE)[0])] = False
    o = {k: v[clear] for k, v in o.items()}
    p = to_points(o["e"], o["n"])
    gy, gx = np.gradient(ndimage.gaussian_filter(smooth, 1), CELL)
    err2 = LASER_ERROR ** 2 + LASER_SHIFT ** 2 * p.read(gx ** 2 + gy ** 2)
    faith = LASER_WEIGHT * np.minimum(o["count"] / 30, 1) ** 0.5 * LASER_ERROR ** 2 / err2
    v, prob, d = o["z"] - p.read(smooth), o["prob"], np.zeros_like(smooth)
    for steps in STEPS:
        system, right = matrix.copy(), rhs.copy()
        p.gather(faith * prob, v, system, right)
        d, left = plate(*masks, pull, STIFF, system, right, d, steps)
        prob = ground_probability(v - p.read(d), np.hypot(LASER_SPREAD, np.sqrt(err2)), o["start"])
        say(f"solved, remaining error {left:.1e}")
    return level_to_edge(smooth + d, wet, free), level


def level_to_edge(h, wet, edge):
    """Gives the nodes in the water beside a quay the height of the nearest land.

    The land in a cell at the quay is a mean of nodes on both sides of the wall. If those in the water lie in the river bed, the quay
    dips by metres at every second node, and streets on it get waves."""
    near = ndimage.distance_transform_edt(wet, return_distances=False, return_indices=True)
    out = h.copy()
    out[edge] = h[tuple(near)][edge]
    return out


def far_grid(h, water):
    """The coarse grid for the horizon: GEDTM30, inside the city our own surface with the level of the water."""
    far = resample("gedtm30", FAR_E0, FAR_N0, FAR_CELL, FAR_N, FAR_N).astype(np.float64)
    top = np.where(np.isfinite(water), water, h)
    smooth = ndimage.uniform_filter(top, int(FAR_CELL / CELL))
    e, n = FAR_E0 + FAR_CELL * np.arange(FAR_N), FAR_N0 + FAR_CELL * np.arange(FAR_N)
    ee, nn = np.meshgrid(e, n)
    x1, y1 = E0 + CELL * (NX - 1), N0 + CELL * (NY - 1)
    inside = (ee > E0) & (nn > N0) & (ee < x1) & (nn < y1)
    ours = far.copy()
    ours[inside] = bilinear(smooth, ee[inside], nn[inside])
    # Blend over 500 m at the rim of the near grid.
    rim = np.minimum.reduce([ee - E0, x1 - ee, nn - N0, y1 - nn])
    t = np.clip(rim / 500.0, 0, 1)
    return (far * (1 - t) + ours * t).astype(np.float32)


def save(path, **arrays):
    """Write in one move, so that others never read half a file."""
    tmp = path.with_name(path.stem + "_new.npz")
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, path)


def main():
    h, water = near_grid()
    if not np.isfinite(h).all():
        raise ValueError("the terrain has gaps")
    save(TERRAIN, h=h.round(3), water=water.round(3))
    far = far_grid(h, water)
    save(TERRAIN_FAR, h=far.round(2))
    print(f"terrain {h.shape}, {h.min():.1f} to {h.max():.1f} m, water {np.isfinite(water).mean() * 100:.1f} % of the grid; "
          f"far grid {far.shape}, {far.min():.1f} to {far.max():.1f} m")


if __name__ == "__main__":
    main()
