"""Stage 2, light of the street lamps: web/data/far/lamps.bin.

Arrays
  lamp   [n, 6] u16   one record for each light (a mast with two arms has two), sorted by region
         0 x, 1 z     half metres from the corner of the box grid (as in far.bin), z to the south
         2            fraction of x (low byte) and z (high byte) in 1/512 m
         3            altitude of the light, decimetres
         4            height above the ground in decimetres (low byte), kind (high byte, see KINDS in objects_lamps.py)
         5            light in units of 100 lumen (low byte), tint (high byte: 0 sodium, 1 warm LED, 2 neutral LED)
  night  [ny, nx] u8  mean light on the ground on the 16 m grid of far.bin, sqrt(lux / 80) * 255
Header: cells [rx, rn, first, count]
"""
import numpy as np

import shapely
from scipy.spatial import cKDTree

import bridge_lamps
import common
import container
import packlib as P
import in_landmarks
import transit_room
from pack_far import CORNER
from surface import deck_height

# lumens of one light, by kind: from usual lamps of that kind (sodium 70-150 W, LED 30-90 W), not measured
LUMEN = {0: 7000, 1: 9000, 2: 3800, 3: 2600, 4: 2200, 5: 6500, 6: 2800, 7: 4200, 8: 4500, 9: 24000, 10: 500, 11: 7000, 12: 4500}
LANTERNS = (0, 3, 12)               # kinds whose number of lanterns ("lights") counts: the large candelabra carries several close together, which are one light here with the lumens of all; a mast has one,
                                # but for the strong ones that objects_by_hand.py sets
# Crossings with signals are lit about twice as brightly as the streets that lead to them (EN 13201: classes C2 to C3 against M3 to M4), so that nobody is overlooked in the middle
CROSSING, SIGNALS, BRIGHTER = 40.0, 6, 2.0                         # metres round a lamp, signals in that circle, factor for its lumens
STREET = (0, 1, 2, 5, 7, 12)                                           # kinds that light a roadway; a large candelabra has three lanterns already
SQRT80 = np.sqrt(80.0)
BRIDGE = (0, 7000, 1)           # kind, lumen and tint of the lamps that the models of the bridges bring


def lights(o):
    """One row for each light: e, n, height above its ground, kind, lumen, tint, on a bridge."""
    ang = np.radians(o["dir"].astype(float))
    ax, an = np.sin(ang), np.cos(ang)
    two = o["kind"] == 1
    out = []
    for part, side in ((o, 1.0), (o[two], -1.0)):
        k = slice(None) if side > 0 else two
        out.append(np.column_stack([part["e"] + side * ax[k] * part["arm"], part["n"] + side * an[k] * part["arm"], part["h"], part["kind"],
                                    np.vectorize(LUMEN.get)(part["kind"]) * np.where(np.isin(part["kind"], LANTERNS), part["lights"], 1), part["tint"], part["deck"]]))
    return np.concatenate(out).astype(float)


def at_crossings(a, signals):
    """The lights with more lumens at large crossings."""
    count = cKDTree(np.column_stack([signals["e"], signals["n"]])).query_ball_point(a[:, :2], CROSSING, return_length=True)
    near = (count >= SIGNALS) & np.isin(a[:, 3], STREET)
    a = a.copy()
    a[near, 4] *= BRIGHTER
    print(f"{near.sum()} lights at crossings with signals are {BRIGHTER:g} times brighter")
    return a


def main():
    objects = P.load("objects.pkl")
    o = transit_room.lamps(objects)                                # the same places as the posts of pack_props.py
    t = P.Terrain()
    foot = t.height(o["e"], o["n"])
    buried = (o["deck"] == 0) & in_landmarks.inside(o["e"], o["n"], foot, foot + o["h"])          # pack_props.py leaves out the posts of the same places
    print(f"{buried.sum()} lamps left out because they would stand inside a landmark")
    a = at_crossings(lights(o[~buried]), objects["signal"])
    more, area, _ = bridge_lamps.lamps()
    on = np.flatnonzero(a[:, 6] > 0)
    gone = np.zeros(len(a), bool)
    gone[on[np.unique(shapely.STRtree(area).query(shapely.points(a[on, 0], a[on, 1]), predicate="dwithin", distance=2.0)[0])]] = True
    own = np.column_stack([more[:, :2], more[:, 3], np.tile(BRIDGE, (len(more), 1)), more[:, 2]])       # the last column: altitude of the roadway, NaN on the ground
    a[:, 6] = np.nan
    on = on[~gone[on]]
    a[on, 6] = deck_height(a[on, 0], a[on, 1])
    a = np.concatenate([a[~gone], own])
    print(f"{gone.sum()} lamps of the city on bridges replaced by {len(own)} of the models, {len(on)} others stand on bridges")
    rx, rn = np.floor(a[:, 0] / P.REGION).astype(int), np.floor(a[:, 1] / P.REGION).astype(int)
    order = np.lexsort((rx, rn))
    a, rx, rn = a[order], rx[order], rn[order]
    ground = np.where(np.isfinite(a[:, 6]), a[:, 6], t.height(a[:, 0], a[:, 1]))
    x, z = a[:, 0] - CORNER[0], CORNER[1] - a[:, 1]
    if x.min() < 0 or z.min() < 0 or max(x.max(), z.max()) >= 32767:
        raise ValueError("A lamp lies outside the box grid")
    fx, fz = np.floor((x % 0.5) * 512).clip(0, 255), np.floor((z % 0.5) * 512).clip(0, 255)
    rec = np.column_stack([np.floor(x * 2), np.floor(z * 2), fx + 256 * fz, np.round((ground + a[:, 2]) * 10), np.round(a[:, 2] * 10).clip(0, 255) + 256 * a[:, 3],
                           np.round(a[:, 4] / 100).clip(0, 255) + 256 * a[:, 5]]).astype(np.uint16)
    key = np.stack([rx, rn], 1)
    first = np.flatnonzero(np.r_[True, (key[1:] != key[:-1]).any(1)])
    count = np.diff(np.r_[first, len(key)])
    cells = [[int(key[f][0]), int(key[f][1]), int(f), int(c)] for f, c in zip(first, count)]
    # light on the 16 m grid: about 62 percent of the lumens of a lamp reach the street around it
    ny, nx = (t.h.shape[0] + 1) // 2, (t.h.shape[1] + 1) // 2
    u, v = (a[:, 0] - t.E0) / 16, (a[:, 1] - t.N0) / 16
    lux = np.zeros((ny, nx))
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    ok = (i >= 0) & (j >= 0) & (i + 1 < nx) & (j + 1 < ny)
    for di, dj, w in ((0, 0, (1 - u % 1) * (1 - v % 1)), (1, 0, (u % 1) * (1 - v % 1)), (0, 1, (1 - u % 1) * (v % 1)), (1, 1, (u % 1) * (v % 1))):
        np.add.at(lux, (j[ok] + dj, i[ok] + di), (w * a[:, 4] * 0.62 / 256)[ok])
    night = np.round(np.sqrt(np.clip(lux, 0, 80)) / SQRT80 * 255).astype(np.uint8)
    out = common.DATA / "far" / "lamps.bin"
    out.parent.mkdir(parents=True, exist_ok=True)
    container.write(out, {"kind": "lamps", "cells": cells, "nx": nx, "ny": ny}, {"lamp": (rec, "delta"), "night": night})
    print(f"lamps.bin: {len(rec)} lights in {len(cells)} regions, {out.stat().st_size / 1e6:.2f} MB; street cells have {np.median(lux[lux > 1]):.1f} lux (median), {np.percentile(lux[lux > 1], 95):.0f} (95 %)")


if __name__ == "__main__":
    main()
