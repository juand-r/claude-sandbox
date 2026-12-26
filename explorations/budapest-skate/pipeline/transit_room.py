"""Room for the public transport: no parked car, table or post stands where a tram or a bus drives.

    python transit_room.py            what stands in the way at present (reads objects.pkl and transit.pkl, writes nothing)

pack_props.py calls clear(copies).  The parked cars of the map and the lines of the buses come from different sources: in narrow streets the cars reach into the way of the bus.
Cars and loose things are left out there; posts are moved to the edge of the free space.  Masts, wires and stops belong to the lines and stay.
"""
import sys

import numpy as np
import shapely

import packlib as P
import prop_kinds as K

HALF = {"tram": 1.2, "hev": 1.3, "cog": 1.3, "children": 1.2, "funicular": 1.15, "bus": 1.28, "trolley": 1.28}                # half width of the vehicles, metres
MARGIN = 0.12                                                      # metres of air beside a vehicle
CAR = (0.9, 2.2)                                                   # half width and half length of a parked car
LOOSE, POST = 0.4, 0.12                                            # half width of a table or a bin, and of a post
MOST = 1.7                                                         # metres: so far a post may be moved at most
LEVEL = {"bridge": 1, "tunnel": 2}
LOOSE_KINDS = {"table_two", "table_four", "parasol", "bench", "bench_modern", "bench_flat", "picnic_table", "bin", "bin_dog", "bin_ash", "planter", "planter_round", "bike", "bubi", "scooter", "bike_hoop", "bubi_sign", "container_dome", "container_box",
               "cycle_barrier", "block", "jersey", "billboard", "poster", "totem", "column", "column_lit", "stall", "vending", "locker", "skip"}
POST_KINDS = {"lamp_mast", "lamp_mast_old", "lamp_double", "lamp_high", "lamp_pole", "lamp_park", "lamp_park_globe", "lamp_candelabra", "lamp_candelabra_large", "signal_pedestrian", "signal_vehicle", "signal_arm", "signal_tram", "bollard", "bollard_iron",
              "bollard_stone", "hydrant", "meter", "guidepost", "post_box", "clock", "mirror", "flag_pole", "power_wood", "power_concrete"} | {n for n, (f, _, _) in K.KINDS.items() if f == "signs"}


def ways():
    """All paths as short straight pieces: ends [n, 4] (east, north), half width of the widest vehicle there, True on a bridge.  Pieces in tunnels are left out."""
    from pack_transit import arrays_of
    d = P.load("transit.pkl")
    header, a, cm = d["header"], arrays_of(d["header"], d["body"]), d["header"]["units"]["cm"]
    first, start, delta = a["piece_first"], a["piece_start"].reshape(-1, 2), a["delta"].reshape(-1, 2).astype(np.int64)
    points = [np.concatenate([[start[k]], start[k] + np.cumsum(delta[first[k]:first[k + 1]], axis=0)]) / cm for k in range(len(start))]
    half, level = [0.0] * len(points), [np.zeros(len(p) - 1, np.int8) for p in points]
    mode = {p: header["lines"][l]["mode"] for p, l in zip(a["pattern_path"].tolist(), a["pattern_line"].tolist())}
    for path, name in mode.items():
        s = 0.0
        for item in a["path_piece"][a["path_first"][path]:a["path_first"][path + 1]].astype(int):
            k, back = item >> 1, item & 1
            half[k] = max(half[k], HALF[name])
            step = np.hypot(*np.diff(points[k], axis=0).T)
            at = np.cumsum(step) - step / 2
            total = step.sum()
            at = s + (total - at if back else at)
            for i in range(a["level_first"][path], a["level_first"][path + 1]):
                level[k][(at * cm >= a["level_from"][i]) & (at * cm <= a["level_to"][i])] = a["level_kind"][i]
            s += total
    ends = np.concatenate([np.column_stack([p[:-1], p[1:]]) for p in points])
    wide = np.concatenate([np.full(len(l), h) for l, h in zip(level, half)])
    level = np.concatenate(level)
    use = (level != LEVEL["tunnel"]) & (wide > 0)
    return ends[use], wide[use], level[use] == LEVEL["bridge"]


def clear(c):
    """c: copies as pack_props.collect() makes them: east, north, direction, kind, tint, scale, 1 = on a bridge, ...  -> the same without what stands in the way"""
    ends, wide, bridge = ways()
    tree = shapely.STRtree(shapely.linestrings(ends.reshape(-1, 2, 2)))
    names = np.array(list(K.KINDS))
    group = np.zeros(len(names), int)
    for i, n in enumerate(names):
        group[i] = 1 if K.KINDS[n][0] == "cars" else 2 if n in LOOSE_KINDS else 3 if n in POST_KINDS else 0
    g = group[c[:, 3].astype(int)]
    drop, moved = np.zeros(len(c), bool), np.zeros(len(c), bool)
    here = c[:, :2].copy()

    def nearest(todo):                                             # -> for each of todo how deep it stands in the way, and the way out (to the side of the path)
        i, k = tree.query(shapely.points(here[todo]), predicate="dwithin", distance=4.0)
        i, k = i[(c[todo[i], 6] > 0) == bridge[k]], k[(c[todo[i], 6] > 0) == bridge[k]]
        a, b, p = ends[k, :2], ends[k, 2:], here[todo[i]]
        u = b - a
        l = np.hypot(*u.T)
        u = u / l[:, None]
        along = np.clip(((p - a) * u).sum(1), 0, l)
        out = p - a - u * along[:, None]
        off = np.hypot(*out.T)
        side = np.where(off[:, None] > 0.02, out / np.maximum(off, 1e-6)[:, None], np.column_stack([u[:, 1], -u[:, 0]]))
        turn = np.radians(c[todo[i], 2]) - np.arctan2(u[:, 0], u[:, 1])
        size = np.select([g[todo[i]] == 1, g[todo[i]] == 2], [np.abs(np.cos(turn)) * CAR[0] + np.abs(np.sin(turn)) * CAR[1], LOOSE], POST)
        deep = wide[k] + MARGIN + size - off
        worst, way = np.zeros(len(todo)), np.zeros((len(todo), 2))
        order = np.argsort(deep)
        worst[i[order]], way[i[order]] = np.maximum(deep[order], 0), side[order]
        return worst, way

    todo = np.flatnonzero(g > 0)
    deep, _ = nearest(todo)
    drop[todo[(deep > 0) & (g[todo] < 3)]] = True
    posts = todo[(deep > 0) & (g[todo] == 3)]
    old = here[posts].copy()
    for _ in range(4):                                             # out of one way, perhaps into another one
        deep, way = nearest(posts)
        here[posts] += way * (deep + 0.02 * (deep > 0))[:, None]
    deep, _ = nearest(posts)
    far = np.hypot(*(here[posts] - old).T)
    bad = (deep > 0.02) | (far > MOST)
    drop[posts[bad]] = True
    moved[posts[~bad]] = True
    count = lambda m: ", ".join(f"{n} {k}" for n, k in sorted(zip(*np.unique(names[c[m, 3].astype(int)], return_counts=True)), key=lambda x: -x[1])[:12])
    print(f"room for trams and buses: {int((drop & (g == 1)).sum())} parked cars of {int((g == 1).sum())} and {int((drop & (g > 1)).sum())} other things left out ({count(drop & (g > 1))}); {int(moved.sum())} posts moved aside ({count(moved)})")
    out = c.copy()
    out[:, :2] = here
    return out[~drop]


if __name__ == "__main__":
    import pack_props
    copies = pack_props.collect(P.load("objects.pkl"))
    left = clear(copies)
    if len(sys.argv) > 1:                                          # places of what was left out near a point: python transit_room.py east,north
        e, n = map(float, sys.argv[1].split(","))
        near = lambda m: {(round(x, 2), round(y, 2), int(k)) for x, y, k in m[np.hypot(m[:, 0] - e, m[:, 1] - n) < 150][:, [0, 1, 3]]}
        for x, y, k in sorted(near(copies) - near(left)):
            print(list(K.KINDS)[k], x, y)
