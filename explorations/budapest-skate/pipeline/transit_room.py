"""Room for the public transport: no parked car, table or post stands where a tram or a bus drives, and none on the way to a landing stage of the boats (landing_stages.py).

    python transit_room.py            what stands in the way at present (reads objects.pkl and transit.pkl, writes nothing)

pack_props.py calls clear(copies), and pack_traffic.py leaves the same parked cars out when it asks how much room they leave for the lanes.  The parked cars of the map and the lines of the buses come from different sources: in narrow streets the cars reach into the way of the bus.
Cars and loose things are left out there; posts are moved to the edge of the free space.  Masts, wires and stops belong to the lines and stay.
"""
import sys

import numpy as np
import shapely

import landing_stages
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
POST_KINDS = {"lamp_mast", "lamp_mast_old", "lamp_double", "lamp_high", "lamp_pole", "lamp_park", "lamp_park_globe", "lamp_candelabra", "lamp_candelabra_large", "lamp_four_arms", "signal_pedestrian", "signal_vehicle", "signal_arm", "signal_tram", "bollard", "bollard_iron",
              "bollard_stone", "hydrant", "meter", "guidepost", "post_box", "clock", "mirror", "flag_pole", "power_wood", "power_concrete"} | {n for n, (f, _, _) in K.KINDS.items() if f == "signs"}


def ways():
    """All paths as short straight pieces: ends [n, 4] (east, north), half width of the widest vehicle there, True on a bridge.  Pieces in tunnels are left out."""
    from pack_transit import Pieces, arrays_of, unknown_ways
    d = P.load("transit.pkl")
    header, a, cm = d["header"], arrays_of(d["header"], d["body"]), d["header"]["units"]["cm"]
    first, start, delta = a["piece_first"], a["piece_start"].reshape(-1, 2), a["delta"].reshape(-1, 2).astype(np.int64)
    points = [np.concatenate([[start[k]], start[k] + np.cumsum(delta[first[k]:first[k + 1]], axis=0)]) / cm for k in range(len(start))]
    half, level = [0.0] * len(points), [np.zeros(len(p) - 1, np.int8) for p in points]
    mode = {p: header["lines"][l]["mode"] for p, l in zip(a["pattern_path"].tolist(), a["pattern_line"].tolist())}
    chains = [a["path_piece"][i:j].astype(int) for i, j in zip(a["path_first"][:-1], a["path_first"][1:])]
    unknown = set(unknown_ways(Pieces(a, cm), chains, [mode[k] for k in range(len(chains))]))
    for path, name in mode.items():
        if path in unknown:                                        # a line through the houses: nothing drives there
            continue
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


class Room:
    """The space that trams and buses need."""

    def __init__(self):
        self.ends, self.wide, self.bridge = ways()
        self.tree = shapely.STRtree(shapely.linestrings(self.ends.reshape(-1, 2, 2)))

    def deep(self, xy, deck, size):
        """How deep each thing stands in the way, and the way out, to the side of the path.  size: half width across a path whose direction (compass, radians) it is given, or a number."""
        ends = self.ends
        i, k = self.tree.query(shapely.points(xy), predicate="dwithin", distance=4.0)
        same = (deck[i] > 0) == self.bridge[k]
        i, k = i[same], k[same]
        a, b, p = ends[k, :2], ends[k, 2:], xy[i]
        u = b - a
        l = np.hypot(*u.T)
        u = u / l[:, None]
        along = np.clip(((p - a) * u).sum(1), 0, l)
        out = p - a - u * along[:, None]
        off = np.hypot(*out.T)
        side = np.where(off[:, None] > 0.02, out / np.maximum(off, 1e-6)[:, None], np.column_stack([u[:, 1], -u[:, 0]]))
        deep = self.wide[k] + MARGIN + (size(i, np.arctan2(u[:, 0], u[:, 1])) if callable(size) else size) - off
        worst, way = np.zeros(len(xy)), np.zeros((len(xy), 2))
        order = np.argsort(deep)
        worst[i[order]], way[i[order]] = np.maximum(deep[order], 0), side[order]
        return worst, way

    def cars(self, xy, deck, direction):
        """True for parked cars that stand in the way.  direction: compass, degrees"""
        def across(i, way):
            turn = np.radians(direction[i]) - way
            return np.abs(np.cos(turn)) * CAR[0] + np.abs(np.sin(turn)) * CAR[1]

        return self.deep(xy, deck, across)[0] > 0

    def aside(self, xy, deck):
        """Posts -> their places at the edge of the free space, True for those that find none within MOST"""
        here = xy.copy()
        for _ in range(4):                                         # out of one way, perhaps into another one
            deep, way = self.deep(here, deck, POST)
            here += way * (deep + 0.02 * (deep > 0))[:, None]
        deep, _ = self.deep(here, deck, POST)
        return here, (deep > 0.02) | (np.hypot(*(here - xy).T) > MOST)


def clear(c):
    """c: copies as pack_props.collect() makes them: east, north, direction, kind, tint, scale, 1 = on a bridge, ...  -> the same without what stands in the way"""
    room = Room()
    names = np.array(list(K.KINDS))
    group = np.array([1 if K.KINDS[n][0] == "cars" else 2 if n in LOOSE_KINDS else 3 if n in POST_KINDS else 0 for n in names])
    g = group[c[:, 3].astype(int)]
    drop, out = np.zeros(len(c), bool), c.copy()

    cars, loose = np.flatnonzero(g == 1), np.flatnonzero(g == 2)
    drop[cars] = room.cars(c[cars, :2], c[cars, 6], c[cars, 2])
    drop[loose] = room.deep(c[loose, :2], c[loose, 6], LOOSE)[0] > 0
    posts = np.flatnonzero(g == 3)
    out[posts, :2], drop[posts] = room.aside(c[posts, :2], c[posts, 6])
    quay = (c[:, 6] == 0) & landing_stages.in_the_way(*out[:, :2].T, np.where(g == 1, CAR[1], np.where(g == 2, LOOSE, POST)))
    print(f"room for the ways to the landing stages: {(quay & ~drop).sum()} things left out")
    drop |= quay
    moved = (np.hypot(*(out - c)[:, :2].T) > 0) & ~drop
    count = lambda m: ", ".join(f"{n} {k}" for n, k in sorted(zip(*np.unique(names[c[m, 3].astype(int)], return_counts=True)), key=lambda x: -x[1])[:12])
    print(f"room for trams and buses: {int((drop & (g == 1)).sum())} parked cars of {int((g == 1).sum())} and {int((drop & (g > 1)).sum())} other things left out ({count(drop & (g > 1))}); {int(moved.sum())} posts moved aside ({count(moved)})")
    return out[~drop]


def lamps(o):
    """The lamps of objects.pkl at the places where clear() leaves their posts, for the light (pack_lamps.py)."""
    lamp, word = o["lamp"].copy(), o["meta"]["codes"]["lamp"]["kind"]
    label = [word[k] for k in range(len(word))]
    post = np.array([all(n in POST_KINDS for n in K.FROM.get(("lamp", w), [""])) for w in label])[lamp["kind"]]
    here, bad = Room().aside(np.column_stack([lamp["e"], lamp["n"]])[post].astype(float), lamp["deck"][post])
    lamp["e"][post], lamp["n"][post] = here.T
    keep = np.ones(len(lamp), bool)
    keep[np.flatnonzero(post)[bad]] = False
    keep &= (lamp["deck"] > 0) | ~landing_stages.in_the_way(lamp["e"], lamp["n"], POST)
    return lamp[keep]


if __name__ == "__main__":
    import pack_props
    copies = pack_props.collect(P.load("objects.pkl"))
    left = clear(copies)
    if len(sys.argv) > 1:                                          # places of what was left out near a point: python transit_room.py east,north
        e, n = map(float, sys.argv[1].split(","))
        near = lambda m: {(round(x, 2), round(y, 2), int(k)) for x, y, k in m[np.hypot(m[:, 0] - e, m[:, 1] - n) < 150][:, [0, 1, 3]]}
        for x, y, k in sorted(near(copies) - near(left)):
            print(list(K.KINDS)[k], x, y)
