"""Where is there really LiDAR? A 40 m national grid of valid cover, and the covered share of every townland."""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rasterio.features
from rasterio.transform import from_origin

import grid
import names
from common import DATA, RESULTS, TILE

G = 40                                        # metres
LEFT, TOP, RIGHT, BOTTOM = 400000, 970000, 780000, 510000
SHAPE = ((TOP - BOTTOM) // G, (RIGHT - LEFT) // G)


def cell_mask(job):
    s, (e, n) = job
    ok = np.isfinite(grid.window(s, e, n + TILE, TILE, TILE))
    k = int(G / 2)
    return s, e, n, ok.reshape(TILE // G, k, TILE // G, k).mean((1, 3)) >= 0.5


def build():
    jobs = [(s, c) for s in grid.SURVEY_ORDER for c in sorted(grid.index()[s])]
    bits = np.zeros(SHAPE, "uint8")
    with ProcessPoolExecutor(4) as ex:
        for s, e, n, m in ex.map(cell_mask, jobs, chunksize=32):
            i, j = (TOP - n - TILE) // G, (e - LEFT) // G
            w = bits[i:i + TILE // G, j:j + TILE // G]
            w |= (m.astype("uint8") << grid.SURVEY_ORDER.index(s))
    t, _, _, geom = names.load()
    lab = rasterio.features.rasterize(((g, i + 1) for i, g in enumerate(geom)), SHAPE, fill=0,
                                      transform=from_origin(LEFT, TOP, G, G), dtype="int32")
    size = np.bincount(lab.ravel(), minlength=len(t) + 1)[1:]
    cov = {"lidar": np.bincount(lab[bits > 0], minlength=len(t) + 1)[1:] / np.maximum(size, 1)}
    for k, s in enumerate(grid.SURVEY_ORDER):
        cov[s] = np.bincount(lab[(bits >> k) & 1 > 0], minlength=len(t) + 1)[1:] / np.maximum(size, 1)
    np.savez_compressed(DATA / "derived" / "coverage.npz", bits=bits, **{f"tl_{k}": v.astype("float32") for k, v in cov.items()})
    land = lab > 0
    km2 = G * G / 1e6
    out = {"valid_km2_union_on_land": float((land & (bits > 0)).sum() * km2), "land_km2": float(land.sum() * km2),
           "valid_km2_by_survey": {s: float(((bits >> k) & 1 & land).sum() * km2) for k, s in enumerate(grid.SURVEY_ORDER)},
           "townlands_covered": {str(c): int((cov["lidar"] >= c).sum()) for c in (0.4, 0.6, 0.8)},
           "unexplained_fort_townlands_covered": {str(c): int(((cov["lidar"] >= c) & t.unexplained).sum()) for c in (0.4, 0.6, 0.8)}}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "coverage.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def load():
    z = np.load(DATA / "derived" / "coverage.npz")
    return z["bits"], {k[3:]: z[k] for k in z.files if k.startswith("tl_")}


if __name__ == "__main__":
    build()
