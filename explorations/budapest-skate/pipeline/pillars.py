"""Pillars of bridges.  python pillars.py  -> BUILD/pack/pillars.pkl, read by pack_ground.py

The map does not know pillars.  Under every bridge without a landmark model they are put about every 24 m where there is room below, never on a road, a track or a path.
Each pillar: (e, n, direction of the bridge in radians, half length along it, half width across it, top, foot).
"""
import pickle

import numpy as np
import shapely

import decks as D
import packlib as P
from surface import Surface

OUT = P.PACK / "pillars.pkl"
SPACING, ACROSS = 24.0, 5.5                                        # metres between pillars along the bridge and side by side
ROOM = 3.0                                                         # metres between the ground and the underside
KEEP_FREE = {"road", "setts", "ballast", "tram_paved", "tram_grass", "path", "stairs", "water", "sidewalk"}
TRIES = (0, 2, -2, 4, -4, 6, -6, 8, -8)


def candidates(d):
    """Places along the ways of a bridge, with the shifts that are tried when one is not free: -> e, n, direction [k, len(TRIES)]"""
    out = []
    for c in d["lines"]:
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))])
        if s[-1] < 10:
            continue
        for at in np.arange(SPACING / 2, s[-1], SPACING):
            t = np.clip(at + np.array(TRIES), 0, s[-1])
            i = np.clip(np.searchsorted(s, t, "right") - 1, 0, len(s) - 2)
            q = (c[i + 1] - c[i])[:, :2]
            out.append(np.column_stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1]), np.arctan2(q[:, 1], q[:, 0])]))
    return out


def main():
    surfaces, out, regions = {}, [], set(map(tuple, P.regions()))
    for d in D.load():
        if d["own"]:
            continue
        thin = d["thick"] < 0.6
        half = (0.22, 0.22) if thin else (0.45, 0.45) if d["thick"] < 1 else (0.55, 0.9)
        inner = shapely.buffer(d["outline"], -(max(half) + (0.2 if thin else 0.6)))
        if inner.is_empty:
            inner = shapely.buffer(d["outline"], -max(half))
        done = np.zeros((0, 3))
        for c in candidates(d):
            e, n, a = c.T
            top = D.height(d["lines"], e, n) - d["thick"]
            reg = P.region_of(e[:1], n[:1])
            key = (int(reg[0][0]), int(reg[1][0]))
            if key not in regions:                                 # the end of a bridge that leaves the map of the game
                continue
            if key not in surfaces:
                surfaces[key] = Surface(*key)
            s = surfaces[key]
            foot = s.terrain.height(e, n)
            box = shapely.points(e, n)
            hit = np.zeros(len(e), bool)
            i, k = s.tree.query(box, predicate="dwithin", distance=max(half) + 0.5)
            hit[i[np.isin(s.cls[k], list(KEEP_FREE))]] = True
            free = shapely.intersects(inner, box) & ~hit & (top - foot > ROOM)
            for j in np.flatnonzero(free):
                r = done[:, :2] - c[j, :2]
                along, across = np.abs(r @ [np.cos(a[j]), np.sin(a[j])]), np.abs(r @ [-np.sin(a[j]), np.cos(a[j])])
                if not ((along < SPACING * 0.7) & (across < ACROSS)).any():
                    done = np.vstack([done, c[j]])
                    out.append((e[j], n[j], a[j], *half, top[j] + 0.1, foot[j] - 0.5))
                    break
    with open(OUT, "wb") as f:
        pickle.dump(np.array(out), f)
    print(f"{len(out)} pillars, up to {max(p[5] - p[6] for p in out):.1f} m high")


if __name__ == "__main__":
    main()
