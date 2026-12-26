"""Stage 2, the distance: every building as one to six boxes, the terrain on a 16 m grid, and the hills on the horizon.

Writes web/data/far/far.bin, which is loaded before the first picture, and web/data/far/small.bin with the boxes up to 10 m, which follows later:
  box   [n, 8] u16   x, z (0.5 m from CORNER) | half length, half width (u8, 0.5 m) | direction (u8, 180/256 degrees), wall height (u8, 0.5 m) | base (dm above sea level) |
                     roof height (u8, 0.25 m), roof kind (0 flat, 1 gable, 2 hip) + 4 * windows (u8) | wall colour, roof colour (rgb565)
                     sorted by region and by class of size (SIZES), largest first, neighbours beside each other within a class: that packs better
  cells              rx, rn, first box, boxes larger than each of SIZES, all counted inside its own file: {"big": [...], "small": [...]}
  h     [ny, nx] u16 dm above sea level on a 16 m grid, row 0 in the south; open water has the height of its surface
  hills [251, 251] u16  the same on a 240 m grid, 60 km x 60 km around the origin
The colours of the ground come from pack_albedo.py.
"""
import json

import numpy as np
import shapely
from PIL import Image

import common
import container
import facade_table
import farboxes
import packlib as P
from pack_buildings import replaced

CORNER = (-13312.0, 16384.0)                                       # e of x = 0, n of z = 0 (z grows to the south)
SIZES = [40.0, 25.0, 16.0, 10.0, 6.0, 0.0]                         # metres; the last one means all
STEP, HILL_STEP = 16.0, 240.0
BIG = 4                                                            # classes of SIZES that are in far.bin, the others are in small.bin
COLOURS = 128                                                      # different ones for walls and for roofs: nobody can tell more apart from afar, and it saves a megabyte
LONGEST = 127.0                                                    # half length that fits into a byte


def rgb565(c):
    c = np.clip(np.round(c), 0, 255).astype(int)
    return (c[:, 0] >> 3) << 11 | (c[:, 1] >> 2) << 5 | c[:, 2] >> 3


def few(c):
    """-> the nearest of COLOURS colours that suit all of c, as rgb565"""
    c = np.clip(np.round(c), 0, 255).astype(np.uint8)
    return rgb565(np.asarray(Image.fromarray(c[None]).quantize(COLOURS, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB"))[0])


def split_long(i, r):
    """Boxes longer or wider than a byte can say are cut in two until they fit."""
    while (r[:, 2] > LONGEST).any() or (r[:, 3] > LONGEST).any():
        for ax in (2, 3):
            big = r[:, ax] > LONGEST
            if not big.any():
                continue
            d = r[big, 4] + (0 if ax == 2 else np.pi / 2)
            a, b = r[big].copy(), r[big].copy()
            half = r[big, ax] / 2
            for q, s in ((a, 1), (b, -1)):
                q[:, 0] += s * half * np.cos(d); q[:, 1] += s * half * np.sin(d); q[:, ax] = half
            i, r = np.concatenate([i[~big], i[big], i[big]]), np.concatenate([r[~big], a, b])
    return i, r


def curve(e, n):
    """Number of a place along a line that visits neighbours one after the other (Z order, 2 m)."""
    u, v, out = ((e - CORNER[0]) / 2).astype(np.int64), ((CORNER[1] - n) / 2).astype(np.int64), 0
    for k in range(16):
        out |= (u >> k & 1) << 2 * k | (v >> k & 1) << 2 * k + 1
    return out


def boxes(terrain):
    gone = replaced()
    b = [x for x in P.load("buildings.pkl") if x["id"] not in gone and x["id"].split("/")[0] not in gone]
    polys = np.array([x["poly"] for x in b], dtype=object)
    i, r = split_long(*farboxes.rectangles(polys))
    c = shapely.centroid(polys)
    ce, cn = shapely.get_x(c), shapely.get_y(c)
    get = lambda k: np.array([x[k] for x in b])
    ground = terrain.height(ce, cn) + 0.12
    eave, min_h, roof_h, levels = get("eave").astype(float), get("min_h").astype(float), get("roof_h").astype(float), get("levels").astype(int)
    shape = get("roof")
    kind = np.where(np.isin(shape, ["flat", "saw"]), 0, np.where(np.isin(shape, ["gabled", "half-hipped", "skillion", "round"]), 1, 2))
    roof_h = np.where(kind == 0, 0, roof_h)
    q = farboxes.corners(r)
    low = terrain.height(q[:, :, 0], q[:, :, 1]).min(1) - 0.6
    base = np.where(min_h[i] > 0.5, ground[i] + min_h[i], np.minimum(low, ground[i]))
    top = ground[i] + eave[i]
    table = np.concatenate([facade_table.table(b[k:k + 20000], ground[k:k + 20000], terrain) for k in range(0, len(b), 20000)])
    col = lambda name: table[:, facade_table.FIELDS[name][0]:][:, :3].astype(float)
    size = np.sqrt(np.maximum(r[:, 2] * 2, r[:, 3] * 2) * np.maximum(top - base + roof_h[i], 1))      # side of a square with the area of the longest wall
    rx, rn = P.region_of(ce[i], cn[i])
    kind_of_size = np.searchsorted(-np.array(SIZES), -size, side="right").clip(max=len(SIZES) - 1)                # 0: larger than SIZES[0]
    order = np.lexsort([curve(r[:, 0], r[:, 1]), kind_of_size, rn, rx, kind_of_size >= BIG])
    i, r, base, top, kind_of_size, rx, rn = (a[order] for a in (i, r, base, top, kind_of_size, rx, rn))
    use = get("use")
    windows = np.where(np.isin(use, ["garage", "industrial"]) | (get("style") == "shed"), 0, 1)
    u8 = lambda a, unit: np.clip(np.round(a / unit), 0, 255).astype(int)
    direction = np.round((r[:, 4] % np.pi) / np.pi * 256).astype(int) & 255
    rec = np.column_stack([
        np.round((r[:, 0] - CORNER[0]) * 2), np.round((CORNER[1] - r[:, 1]) * 2), np.maximum(u8(r[:, 2], 0.5), 1) | np.maximum(u8(r[:, 3], 0.5), 1) << 8, direction | u8(top - base, 0.5) << 8,
        np.round(base * 10), u8(roof_h[i], 0.25) | (kind[i] | windows[i] << 2) << 8, few(col("wall"))[i], few(col("roof"))[i]]).astype(np.int64)
    P.to_u16(rec, "far boxes")
    parts, rec = {}, rec.astype(np.uint16).view(np.int16)
    for name, there, classes in (("big", kind_of_size < BIG, range(BIG)), ("small", kind_of_size >= BIG, range(BIG, len(SIZES)))):
        key, k = (rx.astype(np.int64) * 100000 + rn)[there], kind_of_size[there]
        start = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
        cells = [[int(rx[there][s]), int(rn[there][s]), int(s)] + [int((k[s:e] <= c).sum()) for c in classes] for s, e in zip(start, np.r_[start[1:], len(key)])]
        parts[name] = rec[there], cells
        print(f"{name}: {there.sum()} boxes in {len(cells)} cells")
    print(f"{len(b)} buildings; walls up to {(top - base).max():.0f} m")
    return parts


def main():
    terrain = P.Terrain()
    parts = boxes(terrain)
    h = np.where(np.isfinite(terrain.water), terrain.water, terrain.h)[::2, ::2]
    with np.load(P.BUILD / "terrain_far.npz") as d:
        hills = d["h"][::2, ::2]
    out = common.DATA / "far"
    out.mkdir(parents=True, exist_ok=True)
    dm = lambda a: P.to_u16(np.round(a * 10), "height")
    meta = {"corner": [CORNER[0], -CORNER[1]], "sizes": SIZES, "step": STEP, "origin": [terrain.E0, terrain.N0], "nx": h.shape[1], "ny": h.shape[0],
            "hills": {"step": HILL_STEP, "n": hills.shape[0]}, "cells": {k: c for k, (_, c) in parts.items()}, "boxes": {k: len(b) for k, (b, _) in parts.items()}}
    size, raw = container.write(out / "far.bin", meta, {"box": (parts["big"][0], "delta"), "h": (slope(dm(h)), "delta"), "hills": (slope(dm(hills)), "delta")})
    later, _ = container.write(out / "small.bin", {}, {"box": (parts["small"][0], "delta")})
    print(f"far.bin {size / 1e6:.2f} MB, raw {raw / 1e6:.1f} MB, small.bin {later / 1e6:.2f} MB")


def slope(a):
    """Differences to the left neighbour, column 0 to the row below; the container then stores differences between rows.  Undone in web/src/world/far.js."""
    b = a.astype(np.int32)
    d = np.diff(b, axis=1, prepend=0)
    return np.where(d > 32767, d - 65536, d).astype(np.int16)


if __name__ == "__main__":
    main()
