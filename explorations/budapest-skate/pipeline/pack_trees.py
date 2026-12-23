"""Stage 2, trees: single trees and forests of each region -> BUILD/pack/trees/r_<rx>_<rn>.npz

  trp  i16 [n, 2]        x, z of single trees, in 2 cm from the centre of the region; along a curve that keeps neighbours together
  trh  u8 [n]            height in 0.2 m
  trr  u8 [n]            radius of the crown in 0.1 m
  trk  u8 [n]            species code (objects_species.py) + 128 when it stands in a tree pit in a paved street
  tfh  u8 [128 * 128]    forest: height of the canopy in cells of 8 m, in 0.5 m, 0 = no forest; row 0 in the north
  tfk  u8 [128 * 128]    forest: number of the mixture of species in the cell
  tfx  u8 [m, 16]        mixtures: up to eight pairs of species code and share (255 = all)

The height of the ground is not stored: the game takes it from the ground mesh, so that no tree floats (web/src/world/tree_field.js).
Forests are not stored tree by tree: the same file grows them from the coarse map, about 700 thousand trees for the Buda hills.
"""
import pickle

import numpy as np
import rasterio.features
import shapely
from rasterio.transform import from_origin

import objects_canopy
import objects_crowns
import packlib as P

CELLS = 128
CELL = P.REGION / CELLS                                            # 8 m
CANOPY_LOW = 2.5                                                   # metres; lower growth is grass or scrub
PIT = 128


def morton(i, j):
    """Interleaves the bits of two numbers below 65536: neighbours on this curve are mostly neighbours on the ground."""
    def spread(v):
        v = v.astype(np.uint32)
        for s, m in ((8, 0x00FF00FF), (4, 0x0F0F0F0F), (2, 0x33333333), (1, 0x55555555)):
            v = (v | v << s) & m
        return v
    return spread(i) | spread(j) << 1


def load():
    """The trees of the objects step."""
    d = P.load("objects.pkl")
    return d["tree"], d["forest"]


class Canopy:
    """Height of the canopy in the cells of a region, from the raster of the objects step."""
    PER_CELL = CELL / objects_canopy.PIXEL

    def __init__(self):
        self.e0, self.n1, rows, cols = objects_crowns.map_frame()
        self.map = np.memmap(objects_crowns.MAP_FILE, np.uint8, "r", shape=(rows, cols))

    def cells(self, rx, rn):
        n = round(P.REGION / objects_canopy.PIXEL)
        c, r = round((rx * P.REGION - self.e0) / objects_canopy.PIXEL), round((self.n1 - (rn + 1) * P.REGION) / objects_canopy.PIXEL)
        a = np.asarray(self.map[r:r + n, c:c + n], np.float32) / objects_crowns.STEPS_PER_METRE
        if a.shape != (n, n):
            raise ValueError(f"region {rx},{rn} lies outside the canopy map: {a.shape}")
        k = round(self.PER_CELL)
        return np.percentile(a.reshape(CELLS, k, CELLS, k).swapaxes(1, 2).reshape(CELLS, CELLS, k * k), 85, axis=2)


def single(tree, rx, rn):
    x, z = P.qx(tree["e"], rx), P.qz(tree["n"], rn)
    order = np.argsort(morton((x + 25600) >> 7, (z + 25600) >> 7), kind="stable")
    t = tree[order]
    kind = t["species"].astype(np.uint8) | np.where(t["pit"] > 0, PIT, 0).astype(np.uint8)
    if (t["species"] == 0).any() or (t["species"] >= PIT).any():
        raise ValueError("a tree without species")
    byte = lambda a, unit: np.clip(np.round(a / unit), 1, 255).astype(np.uint8)
    return {"trp": P.to_i16(np.column_stack([x[order], z[order]]), "trees"), "trh": byte(t["h"], 0.2), "trr": byte(t["r"], 0.1), "trk": kind}


def forest_cells(forest, index, mixes, canopy, rx, rn):
    height, kind = np.zeros((CELLS, CELLS), np.uint8), np.zeros((CELLS, CELLS), np.uint8)
    box = shapely.box(rx * P.REGION, rn * P.REGION, (rx + 1) * P.REGION, (rn + 1) * P.REGION)
    hit = [i for i in index.query(box) if forest[i]["poly"].intersects(box)]
    if hit:
        frame = from_origin(rx * P.REGION, (rn + 1) * P.REGION, CELL, CELL)
        inside = np.zeros((CELLS, CELLS), np.int32)
        for i in hit:
            m = rasterio.features.rasterize([forest[i]["poly"]], (CELLS, CELLS), transform=frame, all_touched=True).astype(bool)
            inside[m] = i + 1
        tall = canopy.cells(rx, rn)
        on = (inside > 0) & (tall > CANOPY_LOW)
        height[on] = np.clip(np.round(tall[on] * 2), 1, 255)
        kind[on] = np.array([mixes.index(tuple(f["mix"])) for f in forest])[inside[on] - 1]
    return {"tfh": height.ravel(), "tfk": kind.ravel()}


def mixture_table(mixes):
    t = np.zeros((len(mixes), 16), np.uint8)
    for i, m in enumerate(mixes):
        if len(m) > 8:
            raise ValueError("a mixture of more than eight species")
        for j, (code, share) in enumerate(m):
            t[i, j * 2: j * 2 + 2] = code, round(share * 255)
    return t


def main():
    tree, forest = load()
    out = P.part_dir("trees")
    mixes = sorted({tuple(f["mix"]) for f in forest})
    table, canopy = mixture_table(mixes), Canopy()
    index = shapely.STRtree([f["poly"] for f in forest])
    rx, rn = P.region_of(tree["e"], tree["n"])
    total = [0, 0]
    for x, n in P.regions():
        a = single(tree[(rx == x) & (rn == n)], x, n)
        a.update(forest_cells(forest, index, mixes, canopy, x, n), tfx=table.ravel())
        np.savez_compressed(out / f"r_{x}_{n}.npz", **a)
        total[0] += len(a["trh"])
        total[1] += int((a["tfh"] > 0).sum())
    print(f"{total[0]} single trees, {total[1] * CELL * CELL / 1e6:.1f} km2 of forest in {len(P.regions())} regions, {len(mixes)} mixtures")


if __name__ == "__main__":
    main()
