"""Checks of BUILD/ground.pkl. Prints the numbers that docs/sources/ground.md reports.

    ground_check.py partition    gaps, overlaps, validity, thin polygons, against the outlines of the houses
    ground_check.py width        computed road widths against width tags that were kept out of the calculation
    ground_check.py cover        classes against ESA WorldCover 2021, a land cover map made from satellite pictures
"""
import os
import pickle
import sys

import numpy as np
import rasterio
import rasterio.warp
import shapely

import ground
import ground_net
import ground_roads
import ground_sources
from common import PROJ, RAW, REGION, core, regions
from ground_partition import MIN_WIDTH, misfits, overlap_area

WORLDCOVER = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
              "ESA_WorldCover_10m_2021_v200_N45E018_Map.tif")
COVER_CACHE = RAW / "ground" / "worldcover.npz"
CELL = 10.0
SEALED = {"road", "sidewalk", "plaza", "setts", "tram_paved", "parking", "concrete", "court", "stairs", "ballast"}
GREEN = {"yard", "grass", "forest", "scrub", "garden", "cemetery", "tram_grass"}


def region_numbers(rx, rn):
    """Area and faults of the partition of one region. Houses come from the same outlines that the region was made with."""
    r = ground.region(rx, rn)
    c = core()
    shapely.prepare(c)
    square = shapely.box(rx * REGION, rn * REGION, (rx + 1) * REGION, (rn + 1) * REGION)
    box = square if shapely.contains_properly(c, square) else shapely.intersection(square, c)
    polys = np.array([g for v in r["poly"].values() for g in v], object)
    everything = np.append(polys, np.array([g for v in r["poly_outside"].values() for g in v], object))
    houses = shapely.intersection(ground_sources.load_region(rx, rn)["house"], box)
    free = box.area - shapely.union_all(houses[~shapely.is_empty(houses)]).area
    bad = misfits(everything)
    return {"polygons": len(polys), "corners": int(shapely.get_num_coordinates(polys).sum()),
            "invalid": int((~shapely.is_valid(everything)).sum()),
            "overlap": overlap_area(everything[bad]) if len(bad) else 0.0,
            "thin": int(shapely.is_empty(shapely.buffer(polys, -MIN_WIDTH / 2 + 0.01)).sum()),
            "ground": float(shapely.area(polys).sum()), "free": float(free),
            "area": {k: float(shapely.area(np.array(v, object)).sum()) for k, v in r["poly"].items()}}


def partition(numbers=None):
    """`numbers`: results of region_numbers for all regions, when they were computed before."""
    numbers = numbers or [region_numbers(*r) for r in regions()]
    total = {k: sum(n[k] for n in numbers) for k in ("polygons", "corners", "invalid", "overlap", "thin", "ground", "free")}
    off = [n["ground"] - n["free"] for n in numbers]
    print({k: round(v, 3) for k, v in total.items()})
    print(f"ground {total['ground']:.0f} m2, core without houses {total['free']:.0f} m2, difference {sum(off):.0f} m2 "
          f"({100 * sum(off) / total['free']:.4f} %), sum of the differences of all regions {sum(map(abs, off)):.0f} m2, "
          f"largest in one region {max(map(abs, off)):.1f} m2")
    area = {}
    for n in numbers:
        for k, v in n["area"].items():
            area[k] = area.get(k, 0.0) + v
    print("hectares:", {k: round(v / 1e4, 1) for k, v in sorted(area.items(), key=lambda x: -x[1])})


def width():
    net = ground_roads.Net()
    rows = []
    for b in net.blocks:
        if b["kind"] != "street" or b["length"] < 25:
            continue
        w, how = ground_roads.block_width(net, b)
        if how == "tag":
            guess, source = ground_roads.block_width(net, b, use_tag=False)
            rows.append((w, guess, source, b["length"], b["id"]))
    w, guess = np.array([r[0] for r in rows]), np.array([r[1] for r in rows])
    e = guess - w
    print(f"{len(rows)} blocks with a width tag: median error {np.median(e):+.2f} m, median absolute error "
          f"{np.median(np.abs(e)):.2f} m, 80 % within {np.percentile(np.abs(e), 80):.2f} m, correlation "
          f"{np.corrcoef(w, guess)[0, 1]:.2f}; a constant width would have {np.median(np.abs(w - np.median(w))):.2f} m")
    for s in sorted({r[2] for r in rows}):
        m = np.array([r[2] == s for r in rows])
        print(f"  {s:15s} {m.sum():5d} blocks, median error {np.median(e[m]):+.2f}, absolute {np.median(np.abs(e[m])):.2f} m")


def _worldcover(e0, n0, nx, ny):
    if not COVER_CACHE.exists():
        os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
        os.environ.setdefault("GDAL_HTTP_USERAGENT", "budapest-game-data/1.0")
        dst = rasterio.transform.from_origin(e0, n0 + ny * CELL, CELL, CELL)
        with rasterio.open("/vsicurl/" + WORLDCOVER) as src:
            b = rasterio.warp.transform_bounds(PROJ, src.crs, e0, n0, e0 + nx * CELL, n0 + ny * CELL)
            win = rasterio.windows.from_bounds(*b, src.transform).round_offsets().round_lengths()
            a = src.read(1, window=win)
            out = np.zeros((ny, nx), np.uint8)
            rasterio.warp.reproject(a, out, src_transform=src.window_transform(win), src_crs=src.crs, dst_transform=dst,
                                    dst_crs=PROJ, resampling=rasterio.warp.Resampling.nearest)
        np.savez_compressed(COVER_CACHE, cover=out[::-1])
    with np.load(COVER_CACHE) as z:
        return z["cover"]


def cover():
    e0, n0, e1, n1 = (np.floor(v / CELL) * CELL for v in core().bounds)
    nx, ny = int((e1 - e0) / CELL) + 1, int((n1 - n0) / CELL) + 1
    wc = _worldcover(e0, n0, nx, ny)
    table = {}
    for rx, rn in regions():
        r = ground.region(rx, rn)
        x = np.arange(max(np.ceil((rx * REGION - e0) / CELL - 0.5), 0), min((rx + 1) * REGION - e0, nx * CELL) / CELL - 0.5)
        y = np.arange(max(np.ceil((rn * REGION - n0) / CELL - 0.5), 0), min((rn + 1) * REGION - n0, ny * CELL) / CELL - 0.5)
        i, j = (v.ravel().astype(int) for v in np.meshgrid(x, y))
        pts = shapely.points(e0 + (i + 0.5) * CELL, n0 + (j + 0.5) * CELL)
        names = [k for k, v in r["poly"].items() for _ in v]
        polys = np.array([g for v in r["poly"].values() for g in v], object)
        a, b = shapely.STRtree(polys).query(pts, predicate="within")
        cls = np.full(len(pts), "house", object)
        cls[a] = np.array(names, object)[b]
        inside = shapely.contains(core(), pts)
        for c, w in zip(cls[inside], wc[j[inside], i[inside]]):
            table[c, int(w)] = table.get((c, int(w)), 0) + 1
    names = {10: "trees", 20: "shrubs", 30: "grass", 40: "crops", 50: "built", 60: "bare", 80: "water", 90: "wetland"}
    classes = sorted({k[0] for k in table}, key=lambda c: -sum(v for k, v in table.items() if k[0] == c))
    print("share of each class (rows) by WorldCover class, in percent")
    print(" " * 12 + "".join(f"{n:>9s}" for n in names.values()) + "       n")
    for c in classes:
        n = sum(v for k, v in table.items() if k[0] == c)
        print(f"{c:12s}" + "".join(f"{100 * table.get((c, w), 0) / n:9.0f}" for w in names) + f"{n:8d}")

    def count(cs, ws):
        return sum(v for (c, w), v in table.items() if c in cs and w in ws)

    every = set(classes)
    water = count({"water"}, {80})
    print(f"water: {100 * water / max(count({'water'}, set(names)), 1):.1f} % of ours is water there, "
          f"{100 * water / max(count(every, {80}), 1):.1f} % of theirs is water here")
    sealed, green = SEALED | {"house"}, GREEN
    plants, built = {10, 20, 30, 40, 90}, {50, 60}
    ok = count(sealed, built) + count(green, plants)
    print(f"sealed or green: the two maps agree on {100 * ok / count(sealed | green, plants | built):.1f} % of the points")


if __name__ == "__main__":
    for name in sys.argv[1:] or ["partition", "width", "cover"]:
        {"partition": partition, "width": width, "cover": cover}[name]()
