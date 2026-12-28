"""Stage 2, trees: single trees and forests of each region -> BUILD/pack/trees/r_<rx>_<rn>.npz

  trp  i16 [n, 2]        x, z of single trees, in 2 cm from the centre of the region; along a curve that keeps neighbours together
  trh  u8 [n]            height in 0.2 m
  trr  u8 [n]            radius of the crown in 0.1 m
  trk  u8 [n]            species code (objects_species.py) + 128 when it stands in a tree pit in a paved street; 41 and 42 are pieces of hedges
  trd  u8 [hedges]       direction of each piece of hedge, 256ths of a full turn from east over north, in the order of the pieces in trk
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

import in_landmarks
import landing_stages
import objects_canopy
import objects_crowns
import packlib as P
from pack_ground import load_part
from pack_lines import off_low_decks

CELLS = 128
CELL = P.REGION / CELLS                                            # 8 m
CANOPY_LOW = 2.5                                                   # metres; lower growth is grass or scrub
PIT = 128
HEDGE, BOX = 41, 42                                                # codes of pipeline/trees/species.py: leafy and evergreen hedge
PIECE = 1.9                                                        # metres of hedge in one piece; the shape is 2 m long
GUESSED = 0.15                                                     # share of the guessed fences between gardens that are grown over
TRUNK = 0.4                                                        # metres between the middle of a trunk and the way to a landing stage
ROOM = 0.45                                                        # a tree beside a landmark is cut back, but not to less than this share of its crown
SHORTEST = 6.0                                                     # metres; shorter ones stay fences
SOFT = ("grass", "garden", "yard", "scrub", "forest", "dirt", "sand", "cemetery")      # ground without pits: trees between kerb and pavement mostly stand in a strip of grass (ground_sides.py)


def morton(i, j):
    """Interleaves the bits of two numbers below 65536: neighbours on this curve are mostly neighbours on the ground."""
    def spread(v):
        v = v.astype(np.uint32)
        for s, m in ((8, 0x00FF00FF), (4, 0x0F0F0F0F), (2, 0x33333333), (1, 0x55555555)):
            v = (v | v << s) & m
        return v
    return spread(i) | spread(j) << 1


def load():
    """Trees and forests of the objects step; fences and hedges of the ground step by region.  Only trees that stand in paving keep their pit."""
    d, fence = P.load("objects.pkl"), {}
    tree = d["tree"]
    before, (rx, rn) = np.count_nonzero(tree["pit"]), P.region_of(tree["e"], tree["n"])
    for r in P.regions():
        part = load_part(*r)
        fence[r] = off_low_decks(part["fence"])
        k = np.flatnonzero((rx == r[0]) & (rn == r[1]) & (tree["pit"] > 0))
        soft = shapely.STRtree([g for tail in ("", "_outside") for c in SOFT for g in part.get("poly" + tail, {}).get(c, [])])
        tree["pit"][k[soft.query(shapely.points(tree["e"][k], tree["n"][k]), predicate="intersects")[0]]] = 0
    print(f"{before} trees beside a street, {np.count_nonzero(tree['pit'])} of them in a pit in the paving")
    return tree, d["forest"], fence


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


def hedges(fences):
    """Pieces of hedge [n, 6]: e, n, height, half length, code, direction.  Mapped hedges, and some of the fences between gardens whose place is a guess."""
    out = []
    for f in ({**f, "line": c} for f in fences for c in landing_stages.without_ways(f["line"])):
        line = shapely.LineString(f["line"])
        lot = (int(abs(line.coords[0][0]) * 7 + abs(line.coords[0][1]) * 13) * 2654435761 % 2 ** 32) / 2 ** 32       # the same number on every run
        if f["kind"] == "hedge":
            high = f["h"]
        elif f["material"] == "guess" and lot < GUESSED and line.length > SHORTEST:
            high = 1.2 + 6 * lot
        else:
            continue
        k = max(1, round(line.length / PIECE))
        at = (np.arange(k) + 0.5) / k * line.length
        p, a, b = (shapely.get_coordinates(shapely.line_interpolate_point(line, np.clip(at + d, 0, line.length))) for d in (0, -0.4, 0.4))
        turn = np.arctan2(b[:, 1] - a[:, 1], b[:, 0] - a[:, 0])
        code = BOX if lot * 1e4 % 1 < 0.35 else HEDGE
        out.append(np.column_stack([p, np.full(k, high), np.full(k, max(line.length / k / 2, 0.5) * 1.06), np.full(k, code), np.round(turn * 128 / np.pi) % 256]))
    return np.concatenate(out) if out else np.zeros((0, 6))


def single(tree, hedge, rx, rn):
    if (tree["species"] == 0).any() or (tree["species"] >= HEDGE).any():
        raise ValueError("a tree without species")
    e, n, high, wide = (np.concatenate([tree[k], hedge[:, i]]) for i, k in enumerate(("e", "n", "h", "r")))
    kind = np.concatenate([tree["species"] | np.where(tree["pit"] > 0, PIT, 0), hedge[:, 4]]).astype(np.uint8)
    turn = np.concatenate([np.zeros(len(tree)), hedge[:, 5]]).astype(np.uint8)
    x, z = P.qx(e, rx), P.qz(n, rn)
    order = np.argsort(morton((x + 25600) >> 7, (z + 25600) >> 7), kind="stable")
    byte = lambda a, unit: np.clip(np.round(a[order] / unit), 1, 255).astype(np.uint8)
    kind = kind[order]
    return {"trp": P.to_i16(np.column_stack([x[order], z[order]]), "trees"), "trh": byte(high, 0.2), "trr": byte(wide, 0.1), "trk": kind, "trd": turn[order][kind % PIT >= HEDGE]}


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
        ways = [w for w in landing_stages.ways_in().geometries if w.intersects(box)]                  # nothing grows on the way to a landing stage
        bare = rasterio.features.rasterize(ways, (CELLS, CELLS), transform=frame, all_touched=True).astype(bool) if ways else False
        on = (inside > 0) & (tall > CANOPY_LOW) & ~np.asarray(bare)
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
    tree, forest, fence = load()
    out = P.part_dir("trees")
    mixes = sorted({tuple(f["mix"]) for f in forest})
    table, canopy = mixture_table(mixes), Canopy()
    index = shapely.STRtree([f["poly"] for f in forest])
    foot = P.Terrain().height(tree["e"], tree["n"])
    buried = in_landmarks.inside(tree["e"], tree["n"], foot, foot + in_landmarks.CROWN * tree["h"])
    free = in_landmarks.room(tree["e"], tree["n"], foot, tree["h"], tree["r"])
    print(f"{buried.sum()} trees left out because they would stand inside a landmark, {(~buried & (free < ROOM)).sum()} because one goes through their crowns; {(~buried & (free >= ROOM) & (free < 1)).sum()} cut back")
    tree["r"] *= free
    tree = tree[~buried & (free >= ROOM) & ~landing_stages.in_the_way(tree["e"], tree["n"], TRUNK)]
    rx, rn = P.region_of(tree["e"], tree["n"])
    total = [0, 0, 0]
    for x, n in P.regions():
        a = single(tree[(rx == x) & (rn == n)], hedges(fence[x, n]), x, n)
        a.update(forest_cells(forest, index, mixes, canopy, x, n), tfx=table.ravel())
        np.savez_compressed(out / f"r_{x}_{n}.npz", **a)
        total[0] += len(a["trh"]) - len(a["trd"])
        total[1] += int((a["tfh"] > 0).sum())
        total[2] += len(a["trd"])
    print(f"{total[0]} single trees, {total[2] * PIECE / 1000:.0f} km of hedges, {total[1] * CELL * CELL / 1e6:.1f} km2 of forest in {len(P.regions())} regions, {len(mixes)} mixtures")


if __name__ == "__main__":
    main()
