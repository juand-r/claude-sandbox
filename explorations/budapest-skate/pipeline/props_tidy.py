"""Last look at the things in the streets before they are packed: nothing stands in something else, on a zebra crossing or inside a house.

pack_props.py calls Tidy.region() for each region, after transit_room.clear().  The things come from many sources that do not know each other: the map, rules, rails.pkl.
What is large or fixed stays; what is small steps aside, and what finds no place within MOST metres is left out.  Lamps and masts never move here, because the light
(pack_lamps.py) and the wires (pack_wires.py) belong to their places.

The regions are done one by one: what lies within MARGIN beyond the border is seen, but only its own region moves it or leaves it out.
"""
import collections

import numpy as np
import shapely

import common
import container
import packlib as P
import prop_kinds as K

HEAD = 1.9                                                         # metres above the ground: what is higher is in nobody's way
AIR = 0.12                                                         # metres that stay free between two things that were moved apart
MOST = 1.6                                                         # metres: so far a thing may step aside
MARGIN = 8.0                                                       # metres
ROUNDS = 3                                                         # who steps aside may meet the next one
STEPS = (0.35, 0.7, 1.1, MOST)                                     # metres tried one after the other
ZEBRA_CAR = 0.6                                                    # metres in front of and behind a crossing that parked cars leave free
# On walls, on roofs, in the air or flat on the ground: they are in nobody's way.  Play grounds are planned as a whole, and their things may touch each other.
APART_FROM_ALL = {"lamp_wire", "lamp_wall", "lamp_wall_lantern", "atm", "plaque", "stolperstein", "bike_wall_loop", "roof_ac"}
FAMILIES_LEFT = {"attic", "play"}
# Who stays where it is: the lower number.  Everything not named here has the rank USUAL.
RANK = {**{k: 0 for k in K.KINDS if k.startswith(("lamp_", "mast_", "power_"))}, **{k: 1 for k in ("metro_stairs", "metro_stairs_bars", "metro_stairs_oval", "metro_lift", "shelter", "shelter_long", "kiosk_green", "kiosk_modern", "transformer", "toilet", "stall", "phone_box", "equestrian", "fountain_large", "fountain_small")},
        **{k: 2 for k in ("signal_arm", "signal_vehicle", "signal_tram", "signal_pedestrian", "stop_bus", "stop_tram", "stop_trolley", "stop_hev", "metro_sign", "clock")}, "hydrant": 3,
        **{k: 6 for k in ("table_four", "table_two", "parasol", "bench", "bench_modern", "bench_flat", "bench_stone", "picnic_table")}, **{k: 7 for k in ("bin", "bin_dog", "bin_ash", "planter", "planter_round")},
        **{k: 8 for k in ("bollard", "bollard_iron", "bollard_stone", "block")}, **{k: 9 for k in ("bike_hoop", "bike", "bubi", "scooter")}}
USUAL, CAR = 4, 10
SEVERAL = {"bollard", "bollard_iron", "bollard_stone", "bike_hoop", "bike", "bubi", "scooter", "table_four", "table_two", "parasol"}             # come in rows: a gap in the row looks better than one that stands beside it
TOGETHER = [{"bike", "bike_hoop"}, {"bubi", "bubi"}, {"bike", "bike"}, {"bike_hoop", "bike_hoop"}, {"parasol", "table_four"}, {"parasol", "table_two"}, {"table_four", "table_four"}, {"table_two", "table_two"}, {"table_four", "table_two"},
            {"metro_sign", "metro_stairs"}, {"metro_sign", "metro_stairs_bars"}, {"metro_sign", "metro_stairs_oval"}, {"shelter", "stop_tram"}, {"shelter_long", "stop_tram"}, {"shelter", "stop_bus"}, {"shelter_long", "stop_bus"}, {"container_dome", "container_dome"}, {"container_box", "container_box"},
            {"fountain_small", "statue_standing"}, {"fountain_small", "statue_robe"}, {"fountain_small", "statue_seated"}, {"fountain_small", "statue_heroic"}, {"fountain_large", "statue_seated"}, {"fountain_large", "statue_standing"},
            {"fountain_large", "statue_robe"}, {"fountain_large", "statue_heroic"}, {"locker", "locker"}, {"locker", "vending"}]            # belong together: they may touch
HOLLOW = {"bike_hoop", "bike", "bubi", "metro_stairs", "metro_stairs_bars", "metro_stairs_oval", "metro_sign", "bench", "bench_modern", "bin", "bollard"}                                 # left out where there is no ground: they stand inside a house


def feet():
    """What each kind takes up below HEAD, from its collision mesh: [kinds, 4] least and greatest x and y in the frame of the kit; NaN for kinds that are in nobody's way."""
    meta, a = container.read(common.DATA / "props" / "library.bin")
    out = np.full((len(K.KINDS), 4), np.nan)
    for k in meta["kinds"]:
        name = k["name"]
        if not k["solid"] or name in APART_FROM_ALL or K.KINDS[name][0] in FAMILIES_LEFT:
            continue
        first, n = k["solid"][:2]
        v = a["cv"][first:first + n] * k["unit"]                   # x, height, -y
        v = v[v[:, 1] < HEAD]
        if len(v):
            out[K.NUMBER[name]] = v[:, 0].min(), -v[:, 2].max(), v[:, 0].max(), -v[:, 2].min()
    return out


def outlines(c, foot, more=0.0):
    """Rectangles on the ground, one for each copy.  c: copies as in pack_props.py; the front of a model, its -y, looks along its direction."""
    f, a = foot[c[:, 3].astype(int)] * c[:, 5:6], np.radians(c[:, 2])
    front, x = np.column_stack([np.sin(a), np.cos(a)]), np.column_stack([-np.cos(a), np.sin(a)])
    at = lambda i, j: c[:, :2] + x * (f[:, i] + (more if i > 1 else -more))[:, None] - front * (f[:, j] + (more if j > 1 else -more))[:, None]
    return shapely.polygons(np.stack([at(0, 1), at(2, 1), at(2, 3), at(0, 3)], 1))


def zebras(o):
    """The striped crossings: end points a and b on the two sides of the road, width."""
    z = o["crossing"]
    label = o["meta"]["codes"]["crossing"]["kind"]
    z = z[(z["kind"] == next(k for k, v in label.items() if v == "zebra")) & (np.hypot(*(z["b"] - z["a"]).T) > 1)]
    return z["a"].astype(float), z["b"].astype(float), z["width"].astype(float)


class Crossings:
    def __init__(self, o):
        self.a, self.b, self.width = zebras(o)
        self.lines = shapely.linestrings(np.stack([self.a, self.b], 1))
        self.areas = shapely.buffer(self.lines, self.width / 2, cap_style="flat")
        self.tree = shapely.STRtree(self.areas)

    def aside(self, xy, room=0.35):
        """Posts that stand in the way of people on a crossing -> beside it, along the road."""
        out = xy.copy()
        i, k = self.tree.query(shapely.points(xy), predicate="intersects")
        u = self.b[k] - self.a[k]
        u = np.column_stack([-u[:, 1], u[:, 0]]) / np.hypot(*u.T)[:, None]                                                                       # along the road
        off = ((xy[i] - self.a[k]) * u).sum(1)
        out[i] += u * (np.where(off < 0, -1, 1) * (self.width[k] / 2 + room) - off)[:, None]
        return out


class Tidy:
    """All that is the same for every region, and the counts."""

    def __init__(self, o):
        self.names, self.rank = np.array(list(K.KINDS)), np.full(len(K.KINDS), USUAL)
        for k, v in RANK.items():
            self.rank[K.NUMBER[k]] = v
        self.rank[[i for i, n in enumerate(self.names) if K.KINDS[n][0] == "cars"]] = CAR
        self.foot, self.cross = feet(), Crossings(o)
        self.wide = shapely.STRtree(shapely.buffer(self.cross.lines, self.cross.width / 2 + ZEBRA_CAR, cap_style="flat"))
        self.together = np.zeros((len(self.names), len(self.names)), bool)
        for p in TOGETHER:
            a, b = (K.NUMBER[k] for k in (list(p) * 2)[:2])
            self.together[a, b] = self.together[b, a] = True
        self.several, self.hollow = np.isin(np.arange(len(self.names)), [K.NUMBER[k] for k in SEVERAL]), np.isin(np.arange(len(self.names)), [K.NUMBER[k] for k in HOLLOW])
        self.why, self.aside, self.from_crossings, self.touching = collections.Counter(), 0, 0, collections.Counter()

    def region(self, c, own, grounds):
        """c: copies of a region and of MARGIN round it, as in pack_props.py; own: True for those of the region; grounds(e, n) -> number of the ground polygon, -1 inside a house.
        -> the copies of the region without what stands in something else"""
        names, foot, cross = self.names, self.foot, self.cross
        c, kind = c.copy(), c[:, 3].astype(int)
        rank, there, several = self.rank[kind], np.isfinite(foot[kind, 0]), self.several[kind]
        drop, moved = np.zeros(len(c), bool), np.zeros(len(c), bool)

        def leave_out(i, reason):
            i = np.unique(i)
            i = i[~drop[i] & own[i]]
            self.why.update((reason, str(names[k])) for k in kind[i])
            drop[i] = True

        i = np.flatnonzero(self.hollow[kind] & (c[:, 6] == 0) & own)
        leave_out(i[grounds(c[i, 0], c[i, 1]) < 0], "inside a house")
        cars = np.flatnonzero(rank == CAR)
        leave_out(cars[np.unique(self.wide.query(outlines(c[cars], foot), predicate="intersects")[0])], "on a crossing")
        i = np.flatnonzero(there & (rank > 1) & (rank < CAR) & (c[:, 6] == 0))
        before = c[i, :2].copy()
        c[i, :2] = cross.aside(before)
        self.from_crossings += int(((np.hypot(*(c[i, :2] - before).T) > 0) & own[i]).sum())

        def meetings():
            which = np.flatnonzero(there & ~drop)
            box = outlines(c[which], foot)
            a, b = shapely.STRtree(box).query(box, predicate="intersects")
            a, b = which[a], which[b]
            ok = (a < b) & (c[a, 6] == c[b, 6]) & ~self.together[kind[a], kind[b]] & ~((rank[a] == 0) & (rank[b] == 0)) & ~((rank[a] == CAR) & (rank[b] == CAR))
            return a[ok], b[ok]

        for turn in range(ROUNDS):
            a, b = meetings()
            swap = rank[a] > rank[b]                               # the lower rank stays; of two equal ones the first
            stays, goes = np.where(swap, b, a), np.where(swap, a, b)
            leave_out(goes[(rank[goes] == CAR) | several[goes] | (kind[goes] == kind[stays]) | (turn == ROUNDS - 1)], "in another thing")
            goes = np.unique(goes[~drop[goes] & ~drop[stays] & own[goes]])
            if not len(goes):
                break
            still = np.flatnonzero(there & ~drop)
            tree = shapely.STRtree(outlines(c[still], foot))
            angle = np.radians(c[goes, 2])
            front = np.column_stack([np.sin(angle), np.cos(angle)])
            side = np.column_stack([front[:, 1], -front[:, 0]])
            home, floor, found = c[goes, :2].copy(), grounds(c[goes, 0], c[goes, 1]), np.zeros(len(goes), bool)
            for step in STEPS:
                for way in (front, -front, side, -side):           # signs look against the traffic: along their front the distance to the kerb stays
                    todo = np.flatnonzero(~found)
                    if not len(todo):
                        break
                    q = c[goes[todo]].copy()
                    q[:, :2] = home[todo] + way[todo] * step
                    free = grounds(q[:, 0], q[:, 1]) == floor[todo]
                    i, j = tree.query(outlines(q, foot, AIR), predicate="intersects")
                    free[i[still[j] != goes[todo][i]]] = False
                    free[cross.tree.query(shapely.points(q[:, :2]), predicate="intersects")[0]] = False
                    c[goes[todo[free]], :2] = q[free, :2]
                    found[todo[free]] = True
            moved[goes[found]] = True
            leave_out(goes[~found], "in another thing")
        self.aside += int((moved & ~drop).sum())
        a, b = meetings()
        self.touching.update(tuple(sorted((str(names[i]), str(names[j])))) for i, j in zip(kind[a], kind[b]))
        return c[own & ~drop]

    def report(self):
        print(f"tidy: {self.from_crossings} things moved from crossings, {self.aside} stepped aside, {sum(self.why.values())} left out: " + ", ".join(f"{n} {k} {r}" for (r, k), n in self.why.most_common(16)))
        print(f"tidy: {sum(self.touching.values())} pairs still touch: " + ", ".join(f"{a} and {b} {n}" for (a, b), n in self.touching.most_common(6)))
