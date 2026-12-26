"""Stage 2: the public transport for the game (web/src/world/transit.js).

    python pack_transit.py            both files
    python pack_transit.py times      web/data/transit.bin: BUILD/transit.pkl["header"] and ["body"] (docs/sources/transit.md) and the altitudes along all paths. About a minute. Again whenever the heights of the ground change
    python pack_transit.py library    web/data/vehicles/library.bin: levels 1 and 2 of all vehicles in one mesh. A few seconds. Again whenever a vehicle changes

Altitudes: every piece of a path has samples at equal steps of about STEP metres, from its first point to its last. On the ground they are those of surface.py, on a bridge those of its
deck, in a tunnel a straight line between its ends. A path is a chain of pieces, so its altitudes are the chain of theirs.
"""
import json
import pickle
import sys
from collections import Counter

import numpy as np
import shapely
from scipy.ndimage import median_filter

import common
import container
import packlib as P
import transit_vehicles

STEP = 8.0                                                         # metres between two altitudes
BRIDGE, TUNNEL = 1, 2                                              # kinds of level in transit.pkl
JUMP = 0.30                                                        # metres: what lies this far from the median of its neighbours is a hole or a spike, not the road
WRONG = 0.3                                                        # price of a sample that is on a bridge where the map says ground, or the other way round, in metres of climbing
STRAIGHT = 2000                                                    # metres: no road line runs straight for so long
STEEPEST = {"tram": 0.09, "hev": 0.06, "cog": 0.22, "children": 0.12, "funicular": 0.6, "bus": 0.16, "trolley": 0.13}      # gradients of each mode. The Children's Railway has 3 percent in truth and
# the cogwheel railway 11, but the ground beside them has no cuttings and dams, and a train that is buried is worse than a steep one
KINDS = {"i4": "<i4", "u4": "<u4", "i2": "<i2", "u2": "<u2", "u1": "u1", "i1": "i1"}


def arrays_of(header, body):
    return {k: np.frombuffer(body, KINDS[t], n, at) for k, (t, at, n) in header["arrays"].items()}


class Pieces:
    """The pieces of all paths, with places for the altitudes: x, y, z, kind of level for each sample; first[k]..first[k + 1] are those of piece k."""

    def __init__(self, a, cm):
        first, start, delta = a["piece_first"], a["piece_start"].reshape(-1, 2), a["delta"].reshape(-1, 2).astype(np.int64)
        xy, at, self.length = [], [0], []
        for k in range(len(start)):
            p = np.concatenate([[start[k]], start[k] + np.cumsum(delta[first[k]:first[k + 1]], axis=0)]) / cm
            s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
            t = np.linspace(0, s[-1], max(1, round(s[-1] / STEP)) + 1)
            xy.append(np.column_stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]))
            at.append(at[-1] + len(t))
            self.length.append(s[-1])
        self.xy, self.first, self.length = np.concatenate(xy), np.array(at), np.array(self.length)
        self.kind, self.z = np.zeros(len(self.xy), np.int8), np.full(len(self.xy), np.nan)

    def samples(self, item):
        """Numbers of the samples of one entry of path_piece, in the direction of the path."""
        k = item >> 1
        i = np.arange(self.first[k], self.first[k + 1])
        return i[::-1] if item & 1 else i


def candidates(q, chains, levels):
    """Marks q.kind and finds the altitudes that each place could have: q.ground, and q.deck, the two highest bridges there (NaN: none). chains: for each path the entries of path_piece;
    levels: for each path [(from, to, kind)] in metres."""
    from surface import Surface, shared
    for chain, level in zip(chains, levels):
        s = 0.0
        for item in chain:
            i, l = q.samples(item), q.length[item >> 1]
            at = s + np.linspace(0, l, len(i))
            for a, b, kind in level:
                q.kind[i[(at >= a) & (at <= b)]] = kind
            s += l
    e, n = q.xy.T
    q.ground = shared()["terrain"].height(e, n)                    # everywhere; inside the drawn regions the exact surface follows
    q.deck = np.full((len(e), 2), np.nan)
    parts = {tuple(map(int, f.stem.split("_"))) for f in (P.BUILD / "ground_cache" / "part").glob("*.pkl")}
    rx, rn = P.region_of(e, n)
    for k, r in enumerate(sorted(set(zip(rx.tolist(), rn.tolist())) & parts)):
        i = np.flatnonzero((rx == r[0]) & (rn == r[1]))
        q.ground[i] = Surface(*r).height(e[i], n[i])
        if k % 40 == 0:
            print(f"  region {r}: {len(i)} places", flush=True)
    decks = shared()["decks"]
    i, k = shared()["tree"].query(shapely.points(e, n), predicate="dwithin", distance=1.5)
    found = np.full((len(e), 6), np.nan)
    for d in np.unique(k):
        j = i[k == d]
        free = np.isnan(found[j]).argmax(1)
        found[j, free] = heights_of(decks[d]["lines"], e[j], n[j])
    q.deck = -np.sort(-found, axis=1)[:, :2]                       # NaN come last
    print(f"{len(e)} altitudes on {q.length.sum() / 1000:.0f} km, {int((q.kind == BRIDGE).sum())} on bridges ({int(((q.kind == BRIDGE) & np.isnan(q.deck[:, 0])).sum())} where the map has no deck), "
          f"{int((q.kind == TUNNEL).sum())} in tunnels")


def heights_of(lines, e, n):
    import decks
    return decks.height(lines, e, n)


def funicular(q, chains):
    """The funicular runs on the track of its own model, which cuts a trough into the hill."""
    sys.path.insert(0, str(common.REPO / "pipeline" / "landmarks"))
    import siklo_tunnel as M
    for chain in chains:
        for item in chain:
            i = q.samples(item)
            y = M.site.to_local(*q.xy[i].T)[1]
            q.ground[i], q.deck[i], q.kind[i] = M.GROUND + M.tz(y), np.nan, 0


def follow(q, chains, modes):
    """Chooses among the candidates, so that each path runs as smoothly as it can: the map does not flag every short bridge, and near crossings of bridges the height of a deck has spikes.
    modes: the kind of vehicle of each path, for the steepest gradient. Where the ground itself jumps (an embankment that the terrain does not know), the difference is spread over a ramp."""
    done = np.zeros(len(q.xy), bool)
    changed, by = [], {}
    for chain, name in zip(chains, modes):
        limit = STEEPEST[name]
        i = np.concatenate([q.samples(c) for c in chain])          # where two pieces meet there are two samples in one place
        s = np.concatenate([np.linspace(at, at + q.length[c >> 1], len(q.samples(c))) for c, at in zip(chain, np.concatenate([[0], np.cumsum(q.length[chain >> 1])]))])
        kind = q.kind[i]
        z = np.column_stack([q.ground[i], q.deck[i]])
        z[done[i]] = np.nan
        z[done[i], 0] = q.z[i[done[i]]]
        prior = np.where(kind[:, None] == BRIDGE, [WRONG, 0, WRONG / 4], [0, WRONG, WRONG])
        prior[done[i]] = 0
        z[(kind == TUNNEL) & ~done[i]] = np.nan
        have = np.flatnonzero(np.isfinite(z).any(1))
        if len(have) < 2:
            raise ValueError("a path that lies wholly in a tunnel")
        y, cost = z[have], np.where(np.isfinite(z[have]), prior[have], np.inf)
        back = np.zeros(y.shape, int)
        for k in range(1, len(have)):
            t = cost[k - 1][None] + np.minimum(np.abs(np.nan_to_num(y[k][:, None]) - np.nan_to_num(y[k - 1][None])), 6.0)
            back[k] = t.argmin(1)
            cost[k] += t.min(1)
        pick = np.zeros(len(have), int)
        pick[-1] = cost[-1].argmin()
        for k in range(len(have) - 1, 0, -1):
            pick[k - 1] = back[k][pick[k]]
        w = np.interp(np.arange(len(i)), have, y[np.arange(len(have)), pick])
        raw = w.copy()
        w = median_filter(w, 5, mode="nearest")
        w = np.where(np.abs(raw - w) < JUMP, raw, w)
        up = np.maximum.accumulate(w + limit * s) - limit * s      # the lowest line above w that is nowhere steeper than the limit: first downhill, then uphill
        up = np.maximum(up, (np.maximum.accumulate((w - limit * s)[::-1])[::-1] + limit * s))
        lo = np.minimum.accumulate(w - limit * s) + limit * s
        lo = np.minimum(lo, np.minimum.accumulate((w + limit * s)[::-1])[::-1] - limit * s)
        new = np.where(done[i], q.z[i], (up + lo) / 2)
        changed.append(np.abs(new - raw)[~done[i]])
        by.setdefault(name, []).append(changed[-1])
        q.z[i] = new
        done[i] = True
    c = np.concatenate(changed)
    print(f"{int((c > 0.05).sum())} altitudes moved by more than 5 cm, {int((c > 0.5).sum())} by more than 50 cm, most by {c.max():.1f} m; "
          + ", ".join(f"{k} {int((np.concatenate(v) > 0.5).sum())}" for k, v in by.items()))


def steepness(q, chains, kinds):
    for kind in sorted(set(kinds)):
        g = []
        for chain, k in zip(chains, kinds):
            for c in chain if k == kind else ():
                i = q.samples(c)
                g.append(np.abs(np.diff(q.z[i])) / (q.length[c >> 1] / (len(i) - 1)))
        g = np.concatenate(g) * 100
        print(f"  {kind}: gradients in percent: median {np.median(g):.1f}, 99 of 100 below {np.percentile(g, 99):.1f}, steepest {g.max():.1f}")


def unknown_ways(q, chains, modes):
    """Paths of buses and trolleybuses that the timetable draws as one straight line through the city: only the ends are known.  The longest true straight of a road line is 1.4 km."""
    found = []
    for k, (c, m) in enumerate(zip(chains, modes)):
        if m not in ("bus", "trolley"):
            continue
        xy = np.concatenate([q.xy[q.samples(int(i))] for i in c])
        xy = xy[np.concatenate([[True], np.hypot(*np.diff(xy, axis=0).T) > 0.5])]
        n = round(STRAIGHT / STEP)
        for i in range(0, len(xy) - n, n // 4):
            a, d = xy[i], xy[i + n] - xy[i]
            off = np.abs((xy[i:i + n] - a) @ np.array([-d[1], d[0]])) / max(np.hypot(*d), 1)
            if off.max() < 1.5 and np.hypot(*d) > 0.9 * STRAIGHT:
                found.append(k)
                break
    return found


def times():
    d = P.load("transit.pkl")
    header, a, cm = d["header"], arrays_of(d["header"], d["body"]), d["header"]["units"]["cm"]
    q = Pieces(a, cm)
    split = lambda first, items: [items[i:j] for i, j in zip(first[:-1], first[1:])]
    chains = split(a["path_first"], a["path_piece"].astype(int))
    levels = split(a["level_first"], np.column_stack([a["level_from"] / cm, a["level_to"] / cm, a["level_kind"]]))
    candidates(q, chains, levels)
    mode = {}
    for p, l in zip(a["pattern_path"].tolist(), a["pattern_line"].tolist()):
        mode[p] = header["lines"][l]["mode"]
    modes = [mode[k] for k in range(len(chains))]
    funicular(q, [c for c, m in zip(chains, modes) if m == "funicular"])
    follow(q, chains, modes)
    steepness(q, chains, modes)
    unknown = unknown_ways(q, chains, modes)
    for k in unknown:
        refs = {header["lines"][l]["ref"] for p, l in zip(a["pattern_path"].tolist(), a["pattern_line"].tolist()) if p == k}
        print(f"path {k} of line {', '.join(sorted(refs))} is a straight line through the city: its vehicles are not shown")
    z = np.round(q.z * 100).astype(np.int64)
    if z.min() < 0 or z.max() > 65535:
        raise ValueError(f"altitudes from {q.z.min()} to {q.z.max()} m do not fit")
    # the bytes of the body: of each array first all low bytes, then all next bytes ... : the file becomes a fifth smaller
    out = []
    for k, (t, at, n) in header["arrays"].items():
        wide = np.dtype(KINDS[t]).itemsize
        out.append(np.frombuffer(d["body"], np.uint8, n * wide, at).reshape(n, wide).T.reshape(-1))
    header = {**header, "types": [dict(transit_vehicles.TYPES[t["id"]], id=t["id"]) for t in header["types"]]}                                # the vehicles as they are now: transit.pkl may be older
    path = common.DATA / "transit.bin"
    size, _ = container.write(path, {"header": header, "unknown": unknown, "bytes": len(d["body"]), "feed": {k: str(v) for k, v in d["feed"].items()}},
                              {"body": np.concatenate(out), "z": (z.astype(np.uint16)[:, None], "steps"), "z_first": q.first.astype(np.uint32)})
    print(f"{path.name}: {size / 1e6:.2f} MB, of it {len(z)} altitudes")


def library():
    folder = common.DATA / "vehicles"
    types, names = {}, []
    for f in sorted(folder.glob("*.json")):
        d = json.loads(f.read_text())
        if "bodies" in d and not f.stem.startswith("boat"):
            types[f.stem] = d
            names += [b["model"] for b in d["bodies"] if b["model"] not in names]
    names += ["bus_wheel_front", "bus_wheel_rear"]
    models, v, f, nv, nf = {}, [], [], 0, 0
    for name in names:
        meta, a = container.read(folder / f"{name}.bin")
        levels = []
        for i in (1, 2):
            w, t = a[f"v{i}"].reshape(-1, 8), a[f"i{i}"].reshape(-1).astype(np.uint32)
            levels.append([nf, len(t)])
            v.append(w), f.append(t + nv)
            nv, nf = nv + len(w), nf + len(t)
        models[name] = {"palette": meta["palette"], "unit": meta["unit"], "min": meta["min"], "max": meta["max"], "levels": levels, "info": meta["info"]}
    size, _ = container.write(folder / "library.bin", {"types": types, "models": models}, {"v": (np.concatenate(v), "delta"), "i": np.concatenate(f)})
    wanted = Counter(t["id"] for t in P.load("transit.pkl")["header"]["types"])
    print(f"library.bin: {len(types)} types, {len(models)} bodies, {nv} corners, {nf // 3} triangles, {size / 1e6:.2f} MB")
    if set(wanted) - set(types):
        print("no model for: " + ", ".join(sorted(set(wanted) - set(types))))


if __name__ == "__main__":
    what = sys.argv[1:] or ["times", "library"]
    for w in what:
        {"times": times, "library": library}[w]()
