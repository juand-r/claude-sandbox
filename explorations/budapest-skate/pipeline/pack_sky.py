"""Stage 2, light: how much of the sky is visible from the street, on a 4 m grid.

For each point 1.5 m above the ground the horizon is searched in 16 directions up to 240 m. The result is the share of the sky's light
(weighted with the cosine) that reaches a horizontal surface: 1 on an open field, about 0.3 in a narrow street.

Array:  sky [256, 256] u8, row 0 = north edge, value 255 = whole sky.
"""
import sys

import numpy as np
import rasterio.features
import scipy.ndimage as nd
import shapely
from rasterio.transform import from_origin

import packlib as P

CELL, N = 4.0, 256
FINE = 2                                                           # heights are rastered at 2 m
REACH = 240.0
DIRS = 16
STEPS = np.array([3, 5, 8, 12, 17, 23, 30, 38, 48, 60, 75, 95, 120, 150, 190, 240.0])


def main():
    out_dir = P.part_dir("sky")
    terrain = P.Terrain()
    b = [x for x in P.load("buildings.pkl") if x["min_h"] < 3]
    polys = np.array([x["poly"] for x in b], object)
    pt = shapely.point_on_surface(polys)
    top = terrain.height(shapely.get_x(pt), shapely.get_y(pt)) + np.array([x["eave"] + 0.45 * x["roof_h"] for x in b])
    tree = shapely.STRtree(polys)
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n_ = map(int, sys.argv[1].split("/"))
        todo = todo[k::n_]
    pad = int(REACH / CELL * FINE) + 4
    size = N * FINE + 2 * pad
    cell = CELL / FINE
    for rx, rn in todo:
        e0, n1 = rx * P.REGION - pad * cell, (rn + 1) * P.REGION + pad * cell
        box = shapely.box(e0, n1 - size * cell, e0 + size * cell, n1)
        near = tree.query(box, predicate="intersects")
        e = e0 + (np.arange(size) + 0.5) * cell
        n = n1 - (np.arange(size) + 0.5) * cell
        ee, nn = np.meshgrid(e, n)
        ground = terrain.height(ee, nn).astype(np.float32)
        surf = ground.copy()
        if len(near):
            order = near[np.argsort(top[near])]                    # the highest is drawn last
            r = rasterio.features.rasterize(((polys[i], top[i]) for i in order), out_shape=(size, size), transform=from_origin(e0, n1, cell, cell), fill=-1e4, dtype="float32")
            surf = np.maximum(surf, r)
            built = r > ground + 1.5
        else:
            built = np.zeros((size, size), bool)
        eye = ground + 1.5
        vis = np.zeros((size, size), np.float32)
        jj, ii = np.mgrid[pad:size - pad, pad:size - pad]
        eye_in = eye[pad:-pad, pad:-pad]
        acc = np.zeros(eye_in.shape, np.float32)
        for d in range(DIRS):
            a = 2 * np.pi * (d + 0.5) / DIRS
            best = np.zeros(eye_in.shape, np.float32)
            for s in STEPS:
                di, dj = int(round(np.cos(a) * s / cell)), int(round(np.sin(a) * s / cell))
                rise = (surf[pad + dj:size - pad + dj, pad + di:size - pad + di] - eye_in) / np.float32(np.hypot(di, dj) * cell)
                np.maximum(best, rise, out=best)
            acc += 1 / (1 + best * best)                           # cos^2 of the horizon angle
        vis = acc / DIRS
        out = ~built[pad:-pad, pad:-pad]
        # average over the outdoor part of each 4 m cell; cells inside buildings take the nearest outdoor value
        w = out.reshape(N, FINE, N, FINE).sum((1, 3)).astype(np.float32)
        s = (vis * out).reshape(N, FINE, N, FINE).sum((1, 3))
        val = np.where(w > 0, s / np.maximum(w, 1), 0)
        if (w > 0).any():
            near_idx = nd.distance_transform_edt(w == 0, return_distances=False, return_indices=True)
            val = val[tuple(near_idx)]
        np.savez(out_dir / f"r_{rx}_{rn}.npz", sky=np.round(np.clip(val, 0, 1) * 255).astype(np.uint8))
        print(f"sky {rx},{rn}: mean {val.mean():.2f}, darkest {val.min():.2f}", flush=True)


if __name__ == "__main__":
    main()
