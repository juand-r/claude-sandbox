"""How far from its true place does the sign of each shop, restaurant, hotel ... of the map hang?

    python shops_check.py [--list n] [--names DIR]        for the regions of BUDAPEST_REGIONS, else the whole city; DIR: another folder with r_*.npz of pack_names.py, to compare an older packing

It reads the packed signs (pack/names) as the game gets them, looks for the name of each place on them, and measures along the wall to the place after the map (`from_` .. `to` of the shops in objects.pkl, which come
straight from the point or outline in OpenStreetMap, objects_places.py).  Places on upper floors have their plate at the door of the house and are counted on their own.
"""
import argparse
import collections

import numpy as np
from pathlib import Path

import names_rules as R
import pack_names as N
import packlib as P

REACH = 60.0                                                        # metres in which the sign of a place is looked for
NEAR, FAR = 1.5, 3.0
ON_SHOPS = (R.PANEL, R.LIGHTBOX, R.LETTERS, R.WOOD, R.AWNING, R.VALANCE, R.BLADE, R.CROSS, R.PLATE)


def signs(regions, folder):
    """word -> [(e, n)] of all signs of shops"""
    out, words = collections.defaultdict(list), {i: w for w, i in N.words().items()}
    for r in regions:
        f = folder / f"r_{r[0]}_{r[1]}.npz"
        with np.load(f) as d:
            a = d["nm"].astype(np.int64)
        u = a & 65535
        x, z = ((a[:, k] + (u[:, 4] >> 8 * k & 255) / 256) * P.XY_UNIT for k in (0, 1))
        e, n = (r[0] + 0.5) * P.REGION + x, (r[1] + 0.5) * P.REGION - z
        for i in np.flatnonzero(np.isin(u[:, 7] & 15, ON_SHOPS)):
            for w in {words[int(u[i, 8])], words[int(u[i, 9])]} - {""}:
                out[w].append((e[i], n[i]))
    return {w: np.array(v) for w, v in out.items()}


def measure(regions, folder):
    """-> list of (metres along the wall, NaN: no sign, row of the shop, class)"""
    s, kinds, texts = N.objects()["shop"], N.code("shop"), N.shop_names()
    hung, home = signs(regions, folder), N.homes(s["building"])
    mine = np.flatnonzero((home[:, None] == np.array(regions)[None]).all(2).any(1))
    out = []
    for k in mine:
        name, word = texts[k]
        if not name or not R.KINDS[kinds[s["kind"][k]]][1]:
            continue
        r = np.radians(s["dir"][k])
        t = np.array([-np.cos(r), np.sin(r)])                       # along the wall, to the right of somebody who looks at it
        q = hung.get(name, np.zeros((0, 2))) - (s["e"][k], s["n"][k])
        q = q[np.hypot(*q.T) < REACH]
        u = q @ t + s["along"][k]
        off = np.abs(q @ np.array([np.sin(r), np.cos(r)]))
        d = np.where(off < 1.5, np.maximum(np.maximum(s["from_"][k] - u, u - s["to"][k]), 0), np.hypot(*q.T) if len(q) else 0)
        out.append((float(d.min()) if len(d) else np.nan, int(k), "upper floor" if s["floor"][k] >= 1 else "plate" if s["plate"][k] else "front"))
    return out


def report(rows, most=0):
    s, kinds = N.objects()["shop"], N.code("shop")
    d, group = np.array([r[0] for r in rows]), np.array([r[2] for r in rows])
    for what, m in (("all but upper floors", group != "upper floor"), ("front", group == "front"), ("plate", group == "plate"), ("upper floor", group == "upper floor")):
        v = d[m]
        has = v[~np.isnan(v)]
        if len(has):
            print(f"{what}: {len(v)} places with a name, {len(v) - len(has)} without a sign; of the signs {(has <= NEAR).mean():.1%} within {NEAR} m, {(has <= FAR).mean():.1%} within {FAR} m, "
                  f"{(has > 6).mean():.1%} beyond 6 m, {(has > 10).mean():.1%} beyond 10 m; median {np.median(has):.2f} m")
    if most:
        bad = sorted((r for r in rows if r[2] != "upper floor" and not r[0] <= FAR), key=lambda r: -r[0] if r[0] == r[0] else -1e9)
        for a, k, what in bad[:most]:
            print(f"  {a:5.1f} m  {s['name'][k]} ({kinds[s['kind'][k]]}, {what}, floor {s['floor'][k]}) {s['osm'][k]}  x {s['e'][k]:.1f} z {-s['n'][k]:.1f}  {s['building'][k]}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--list", type=int, default=0)
    a.add_argument("--names", type=Path, default=P.PACK / "names")
    a = a.parse_args()
    report(measure(P.regions(), a.names), a.list)
