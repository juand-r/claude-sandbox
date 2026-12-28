"""How far from its true place does the sign of each shop, restaurant, hotel ... of the map hang?

    python shops_check.py [--list n] [--names DIR]        for the regions of BUDAPEST_REGIONS, else the whole city; DIR: another folder with r_*.npz of pack_names.py, to compare an older packing
                                                          n: list so many of the places without a sign or with one too far away, and of the signs that cover each other

It reads the packed signs (pack/names) as the game gets them, looks for the name of each place on them, and measures along the wall from the middle of the sign to the place after the map (`from_` .. `to` of the shops in
objects.pkl, which come straight from the point or outline in OpenStreetMap, objects_places.py).  A wide shop at a corner has its point near one end of its sign: so it also counts how many places lie behind their sign.
Places on upper floors have their plate at the door of the house and are counted on their own.
Then it counts the flat signs with a text that cover another one with a text, and the doors of houses with a sign in front of them.
"""
import argparse
import collections
from pathlib import Path

import numpy as np

import names_rules as R
import names_walls as W
import pack_names as N
import packlib as P
import places_own as O

REACH = 60.0                                                        # metres in which the sign of a place is looked for
NEAR, FAR = 1.5, 3.0
FLAT = (R.PANEL, R.LIGHTBOX, R.LETTERS, R.WOOD, R.PLATE, R.OVAL)     # signs that hang flat on a wall
ON_SHOPS = (*FLAT, R.AWNING, R.VALANCE, R.BLADE, R.CROSS)
COVERED = 0.1                                                       # share of the smaller one of two signs that the other may cover
DOOR_LEAF, INTO_DOOR = 2.0, 0.1                                     # metres above the step that stay free in front of a door (the arch over it may have an awning), and by how much a sign may reach into it


def read(r, folder):
    """The signs of a region: dict of arrays e, n, y (metres), turn (radians, direction of the face as a compass bearing), w, h, form, out and the numbers of their three texts."""
    with np.load(folder / f"r_{r[0]}_{r[1]}.npz") as d:
        a = d["nm"].astype(np.int64)
    u = a & 65535
    x, z = ((a[:, k] + (u[:, 4] >> 8 * k & 255) / 256) * P.XY_UNIT for k in (0, 1))
    return {"e": (r[0] + 0.5) * P.REGION + x, "n": (r[1] + 0.5) * P.REGION - z, "y": u[:, 2] / 100, "turn": u[:, 3] / 65536 * 2 * np.pi, "w": u[:, 5] / 100, "h": u[:, 6] / 100, "form": u[:, 7] & 15, "out": (u[:, 12] & 255) / 100,
            "text": u[:, 8], "sub": u[:, 9]}


def signs(regions, folder):
    """word -> [(e, n, width)] of all signs of shops"""
    out, words = collections.defaultdict(list), {i: w for w, i in N.words().items()}
    for r in regions:
        a = read(r, folder)
        for i in np.flatnonzero(np.isin(a["form"], ON_SHOPS)):
            for w in {words[int(a["text"][i])], words[int(a["sub"][i])]} - {""}:
                out[w].append((a["e"][i], a["n"][i], 0 if a["form"][i] in (R.BLADE, R.CROSS) else a["w"][i]))
    return {w: np.array(v) for w, v in out.items()}


def covered(regions, folder):
    """Pairs of flat signs with a text on the same wall that cover each other: [(share of the smaller one, text, text, e, n)], and how many flat signs with a text there are."""
    out, many, words = [], 0, {i: w for w, i in N.words().items()}
    for r in regions:
        a = read(r, folder)
        k = np.flatnonzero(np.isin(a["form"], FLAT) & (a["text"] > 0))
        a, many = {f: v[k] for f, v in a.items()}, many + len(k)
        cell = collections.defaultdict(list)
        for i in range(len(k)):
            cell[int(a["e"][i] // 12), int(a["n"][i] // 12)].append(i)
        for i in range(len(k)):
            c = int(a["e"][i] // 12), int(a["n"][i] // 12)
            face = np.array([np.sin(a["turn"][i]), np.cos(a["turn"][i])])
            for j in (j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in cell.get((c[0] + dx, c[1] + dy), ()) if j > i):
                d = np.array([a["e"][j] - a["e"][i], a["n"][j] - a["n"][i]])
                if np.cos(a["turn"][i] - a["turn"][j]) < 0.995 or abs(d @ face) > 0.5:
                    continue
                along, up = abs(d @ (face[1], -face[0])), abs(a["y"][i] - a["y"][j])
                wide, high = (min(a[s][i], a[s][j], (a[s][i] + a[s][j]) / 2 - v) for s, v in (("w", along), ("h", up)))
                share = wide * high / min(a["w"][i] * a["h"][i], a["w"][j] * a["h"][j]) if wide > 0 and high > 0 else 0
                if share > COVERED:
                    out.append((share, words[int(a["text"][i])], words[int(a["text"][j])], a["e"][i], a["n"][i]))
    return out, many


def doors(regions, folder):
    """Doors of houses behind a flat sign: [(text, e, n)], and how many doors there are."""
    out, many, words = [], 0, {i: w for w, i in N.words().items()}
    for r in regions:
        a = read(r, folder)
        k = np.flatnonzero(np.isin(a["form"], FLAT))
        a = {f: v[k] for f, v in a.items()}
        at = np.stack([a["e"], a["n"]], 1)
        region = W.Region(r, W.read_fronts(r)["sf"])
        for i in np.flatnonzero(region.cells[:, 0]):
            wall = W.Wall(region, i)
            here = [j for j in range(wall.n) if wall.cells[j][0].startswith(N.DOORS)] if wall.bottom < 1 else []
            many += len(here)
            if not here or not len(k):
                continue
            q = at - wall.a
            u, off = q @ wall.t, q @ wall.normal
            on = np.flatnonzero((np.abs(off) < 0.6) & (u > 0) & (u < wall.length) & (np.cos(a["turn"] - np.arctan2(*wall.normal)) > 0.99))
            for j in here:
                half, step = wall.cells[j][3] * wall.scale(j)[0], wall.house.ground + wall.lift[j]
                for s in on:
                    side = min(u[s] + a["w"][s] / 2, wall.middle(j) + half) - max(u[s] - a["w"][s] / 2, wall.middle(j) - half)
                    up = min(a["y"][s] + a["h"][s] / 2, step + DOOR_LEAF) - max(a["y"][s] - a["h"][s] / 2, step)
                    if side > INTO_DOOR and up > INTO_DOOR:
                        out.append((words[int(a["text"][s])] or words[int(a["sub"][s])], *at[s]))
    return out, many


def measure(regions, folder):
    """-> list of (metres along the wall, NaN: no sign, row of the shop, class, metres from the place to the nearer end of the sign, 0: it lies behind the sign)"""
    s, kinds, texts = N.objects()["shop"], N.code("shop"), N.shop_names()
    hung, home = signs(regions, folder), N.homes(s["building"])
    mine = np.flatnonzero((home[:, None] == np.array(regions)[None]).all(2).any(1))
    out = []
    for k in mine:
        name, word = texts[k]
        if not name or not R.KINDS[kinds[s["kind"][k]]][1]:
            continue
        own = O.place(s["osm"][k])
        if own:
            name = own["signs"][0]["text"]                          # what somebody saw on its signs may be shorter than the name in the map
        r = np.radians(s["dir"][k])
        t = np.array([-np.cos(r), np.sin(r)])                       # along the wall, to the right of somebody who looks at it
        q = hung.get(name, np.zeros((0, 3))) - (s["e"][k], s["n"][k], 0)
        q = q[np.hypot(*q[:, :2].T) < REACH]
        q, half = q[:, :2], q[:, 2] / 2
        u = q @ t + s["along"][k]
        off = np.abs(q @ np.array([np.sin(r), np.cos(r)]))
        d = np.where(off < 1.5, np.maximum(np.maximum(s["from_"][k] - u, u - s["to"][k]), 0), np.hypot(*q.T) if len(q) else 0)
        out.append((float(d.min()) if len(d) else np.nan, int(k), "upper floor" if s["floor"][k] >= 1 else "plate" if s["plate"][k] else "front", float(np.maximum(d - half, 0).min()) if len(d) else np.nan))
    return out


def report(rows, most=0):
    s, kinds = N.objects()["shop"], N.code("shop")
    d, group, end = np.array([r[0] for r in rows]), np.array([r[2] for r in rows]), np.array([r[3] for r in rows])
    for what, m in (("all but upper floors", group != "upper floor"), ("front", group == "front"), ("plate", group == "plate"), ("upper floor", group == "upper floor")):
        v = d[m]
        has = v[~np.isnan(v)]
        if len(has):
            print(f"{what}: {len(v)} places with a name, {len(v) - len(has)} without a sign; of the signs {(has <= NEAR).mean():.1%} within {NEAR} m, {(has <= FAR).mean():.1%} within {FAR} m, "
                  f"{(has > 6).mean():.1%} beyond 6 m, {(has > 10).mean():.1%} beyond 10 m; median {np.median(has):.2f} m; {(end[m][~np.isnan(v)] < 0.5).mean():.1%} of the places lie behind their sign or less than 0.5 m beside it")
    if most:
        bad = sorted((r for r in rows if r[2] != "upper floor" and not r[0] <= FAR), key=lambda r: -r[0] if r[0] == r[0] else -1e9)
        for a, k, what, b in bad[:most]:
            print(f"  {a:5.1f} m, {b:4.1f} m to its end  {s['name'][k]} ({kinds[s['kind'][k]]}, {what}, floor {s['floor'][k]}) {s['osm'][k]}  x {s['e'][k]:.1f} z {-s['n'][k]:.1f}  {s['building'][k]}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--list", type=int, default=0)
    a.add_argument("--names", type=Path, default=P.PACK / "names")
    a = a.parse_args()
    report(measure(P.regions(), a.names), a.list)
    pairs, many = covered(P.regions(), a.names)
    print(f"{many} flat signs with a text, {len(pairs)} pairs of them cover each other by more than {COVERED:.0%}")
    for share, s, t, e, n in sorted(pairs, reverse=True)[:a.list]:
        print(f"  {share:4.0%}  {s} | {t}  x {e:.1f} z {-n:.1f}")
    behind, many = doors(P.regions(), a.names)
    print(f"{many} doors, {len(behind)} of them behind a sign")
    for s, e, n in behind[:a.list]:
        print(f"  {s}  x {e:.1f} z {-n:.1f}")
