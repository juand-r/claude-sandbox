"""Stage 2: overhead wires of trams, trolleybuses and railways, and the wires on which lamps hang, for the near files (web/src/world/wires.js).

From BUILD/rails.pkl["overhead"] (docs/sources/transit.md) and the lamps of BUILD/objects.pkl.  The map gives where a wire is held; the parts that hold it are made here:
suspensions, insulators, clamps, the cantilevers and lattice portals of the railway, droppers, frogs and crossings of the trolleybus wires.

Arrays:  ww  u16 [n, 8]   x0, z0 (signed, 2 cm from the centre of the region), y0 (cm above the sea), x1, z1, y1, kind | sag << 8 (sag in the middle, cm), share of the sky
         wires (tiles)    16 x [first record, sagging lines, straight lines, rods, lowest, highest (cm above the sea)]; the records of a tile lie in this order
Kinds: LINE below are drawn as strips that face the camera, ROD as round bars.  Their thickness and colour stand in KINDS of wires.js.

    python pack_wires.py [k/n]           after pack_ground.py, pack_buildings.py and pack_sky.py: wires end at the walls as they are drawn;
                                         after pack_transit.py times (web/data/transit.bin): the wires hang above the rails on which the trams run
"""
import json
import sys
import zlib

import numpy as np
import shapely
import shapely.ops
from scipy.spatial import cKDTree

import common
import container
import decks
import masts_places
import objects_osm
import packlib as P
from surface import Surface, shared
from transit_rails import ARM, BEAM, CARRIER, CONTACT, SPAN_WIRE, WIRE

LINE = {"contact": 0, "carrier": 1, "dropper": 2, "rope": 3, "feeder": 4, "lamp": 5}
ROD = {"tube": 16, "pipe": 17, "insulator": 18, "bead": 19, "clamp": 20, "chord": 21, "lace": 22, "arm": 23}
KIND = {**LINE, **ROD}
DELTA_REACH, DELTA_DROP = 2.3, 0.55                                # tram: two ropes run from the cross wire to the contact wire, metres along it and down
TROLLEY_DROP = 0.42                                                # cross wire above the contact wires of a trolleybus
PAIR = 0.3                                                         # half the distance between its two wires
BEND, OFF_PATH, REACH_OUT = 14.0, 0.35, 20.0                       # trolleybus wires follow the way of the bus where they would leave it by more than this many metres, with a hanger each time it has turned by
                                                                   # so many degrees; metres within which something is looked for that pulls the hanger outwards
JOIN = 9.0                                                         # metres along the other lane where the wires of a branch reach those of the main line
FEEDER_SHARE = 0.10                                                # cross wires that carry a feeding cable as well
LAMP_WIRE = 8.10                                                   # metres above the ground: the bar on which the lamp hangs (WIRE in props/lamps.py + 7.5)
LAMP_BAR = 0.95                                                    # half its length
NEAR_RAIL = 0.7                                                    # metres in plan between a wire and the track of a vehicle to which it belongs
SLAB = (-1.0, 0.7)                                                 # ropes and bars between so far below and above the upper side of a bridge would stick in it: left out
BURIED = 0.6                                                       # a contact wire that finds no room under a low bridge runs so far below its upper side: hidden, instead of over the road
LOOK = 4.0                                                         # metres between two looks at the altitude of the rail
WRONG = 0.3                                                        # price of a place that is on a bridge where the map says ground, or the other way round, in metres of climbing
OVERHEAD = 3.0                                                     # a deck this far above the rail is a bridge that the wire passes under
STEEPEST = {"tram": 0.09, "cog": 0.22, "hev": 0.06, "rail": 0.05, "trolley": 0.13}                    # slopes of the wires; where the ground jumps, because the terrain does not know an embankment, the step becomes a ramp
RAIL_LIFT = 0.0                                                    # metres by which the altitudes of the vehicles lie above those of terrain and decks
SAME_WIRE, TIE = 0.12, 40.0                                        # an end this near to another wire hangs on it; metres over which the difference in altitude is spread
UNDER_BRIDGE, DEEPEST, STEEP = 1.5, 1.4, 0.05                       # contact wire below the upper side of a bridge that passes over it, but at most so far below its usual height; slope of the wire on both sides
CARRY = {k: v[2] for k, v in WIRE.items()}                         # carrying cable above the contact wire at a support
TAGGED, SHORTEST = 14.0, 45.0                                       # a trolleybus lane has wires where a street of the map with trolley_wire=yes lies this near; shorter pieces with or without are taken for a crossing
ANCHOR = (4.0, 35.0)                                                # metres from the end of a wire to the mast or the wall that takes its pull
LONG_ARM = 6.5                                                     # a tram or trolleybus wire farther from its mast than this is pulled by a rope, not held by a tube
LONG_CANTILEVER = 8.5                                              # beyond this there is no such arm (34 of 5,561 in the data): the wire passes free
IN_DECK = 0.6                                                      # the top of a mast below a bridge lies this far under the upper side of the bridge
LOOSE = 60.0                                                       # metres of wire that may be cut off at its end to let it end at a support
LONGEST = 60.0                                                     # longer straight pieces are cut, because a piece may reach only 40 m out of its tile (OVER in wires.js); no sagging one is longer than 78 m
SAME = 0.55                                                        # a support and the corner of its wire may lie this far apart: the zigzag of a track that runs the other way is on its other side
SAME_MAST = 2.0                                                    # masts nearer together than this are one
SHALLOW = 0.30                                                     # sine of the angle below which the parts of a crossing would lie on top of each other: left out
OWN_WIRES = {"arpad_bridge"}                                       # models that bring contact wires of their own
NO_POLES = {"rakoczi_bridge"}                                      # models without anything that could hold the wires: there the masts between the tracks and their arms stand as the data has them
# Bridges where the tram wires hang on ropes from one side to the other (photographs in RAW/ref/landmarks): centre and direction (degrees from east to north) of the model, half the distance
# of the posts, their places along the bridge.  Numbers from landmarks/petofi_bridge.py (street lamps) and landmarks/liberty_bridge.py (lamps on the girders, gates).
ROPE_BRIDGES = {
    "petofi_bridge": ((1758.68, -2109.46), 90 - 145.2 + 90, (-19.3, -3.4), 0.78, 10.35, [36.0 * k for k in range(-7, 8)]),
    "liberty_bridge": ((1109.12, -1352.91), 90 - 142.7 + 90, (0.0, 0.0), 0.0, 6.75, [-166.9, -136.4, -88.8, -40.55, -1.05, 38.45, 86.7, 134.3, 164.8]),
}


def rnd(e, n, salt):
    """Number 0..1 that depends only on the place."""
    return zlib.crc32(f"{e:.1f},{n:.1f},{salt}".encode()) / 2 ** 32


def unit(v):
    return v / max(np.hypot(*v), 1e-9)


def vehicle_tracks():
    """The way of all vehicles with the altitudes that pack_transit.py gave them.  -> {kind: tree of places 2 m apart, places, unit vectors along the way, altitude, metres that it rises on one metre}"""
    meta, a = container.read(common.DATA / "transit.bin")
    t = P.load("transit.pkl")
    head = t["header"]
    ways = lambda h: {k: v for k, v in json.loads(json.dumps(h)).items() if k != "types"}        # pack_transit.py takes the vehicles from their models; the ways must be the same
    if ways(head) != ways(meta["header"]):
        raise ValueError("web/data/transit.bin was made from another transit.pkl: run pack_transit.py times")
    kinds = {"i4": "<i4", "u4": "<u4", "i2": "<i2", "u2": "<u2", "u1": "u1", "i1": "i1"}
    b = {k: np.frombuffer(t["body"], kinds[x], n, at) for k, (x, at, n) in head["arrays"].items()}
    start, delta, first, z, z_first = b["piece_start"].reshape(-1, 2), b["delta"].reshape(-1, 2).astype(np.int64), b["piece_first"], a["z"].reshape(-1) / 100, a["z_first"]
    modes = {}
    for path, line in zip(b["pattern_path"].tolist(), b["pattern_line"].tolist()):
        for k in b["path_piece"][b["path_first"][path]:b["path_first"][path + 1]]:
            modes.setdefault(int(k) >> 1, set()).add(head["lines"][line]["mode"])
    out = {}
    for k, names in modes.items():
        p = np.concatenate([[start[k]], start[k] + np.cumsum(delta[first[k]:first[k + 1]], axis=0)]) / head["units"]["cm"]
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        if s[-1] < 0.1:
            continue
        w = np.linspace(0, s[-1], int(s[-1] / 2) + 2)
        q, h = np.column_stack([np.interp(w, s, p[:, 0]), np.interp(w, s, p[:, 1])]), z[z_first[k]:z_first[k + 1]]              # the altitudes stand at equal steps
        h = np.interp(w, np.linspace(0, s[-1], len(h)), h)
        g = np.gradient(q, axis=0)
        n = np.maximum(np.hypot(*g.T), 1e-6)
        for name in names:
            out.setdefault(name, []).append(np.column_stack([q, g / n[:, None], h, np.gradient(h) / n]))
    out = {k: np.concatenate(v) for k, v in out.items()}
    return {k: (cKDTree(v[:, :2]), v[:, :2], v[:, 2:4], v[:, 4], v[:, 5]) for k, v in out.items()}


class Net:
    """All contact wires with the altitude of each of their corners, and the supports."""

    def __init__(self):
        r = P.load("rails.pkl")
        o = r["overhead"]
        self.kinds, self.masts = list(o["kinds"]), o["masts"]
        self.cross = self.shared_masts(o["cross"].copy())
        self.masts = masts_places.settle(o["masts"], self.kinds)
        self.cross = masts_places.follow(self.cross, o["masts"], self.masts)
        self.bridges(r["tracks"])
        single = [(w["kind"], w["xyz"][:, :2]) for w in o["wires"] if w["what"] == CONTACT and w["kind"] != "trolley"]
        pairs = [w["xyz"][:, :2] for w in o["wires"] if w["what"] == CONTACT and w["kind"] == "trolley"]
        lanes = [(pairs[i], pairs[i + 1]) for i in range(0, len(pairs), 2)]                # right and left wire of a lane
        single, self.ropes = self.rope_bridges(self.snapped(single))
        lanes = self.with_wires(lanes)
        lanes, self.bends = self.curved(lanes)
        lanes, self.frogs = self.joined(lanes)
        # corners of all wires in one table
        xy, kind, last, self.wires = [], [], [], []
        for k, p in single + [("trolley", w) for lane in lanes for w in lane]:
            first = self.wires[-1][2] if self.wires else 0
            self.wires.append((k, first, first + len(p)))
            xy.append(p), kind.append(np.full(len(p), self.kinds.index(k))), last.append(np.arange(len(p)) == len(p) - 1)
        self.xy, self.kind, self.last = np.concatenate(xy), np.concatenate(kind), np.concatenate(last)
        self.first = np.concatenate([[True], self.last[:-1]])
        self.follow()
        # places where they are held: one corner for trams and railways, two for trolleybuses
        t = self.kinds.index("trolley")
        one = np.flatnonzero(self.kind != t)
        self.one, self.one_tree = one, cKDTree(self.xy[one])
        two = [(np.arange(a[1], a[2]), np.arange(b[1], b[2])) for a, b in zip(self.wires[len(single)::2], self.wires[len(single) + 1::2])]
        self.two = np.concatenate([np.column_stack(x) for x in two])
        self.two_tree = cKDTree(self.xy[self.two].mean(1))
        self.y[self.two] = self.y[self.two].mean(1)[:, None]
        self.corner_tree = cKDTree(self.xy)
        self.mast_tree = cKDTree(np.column_stack([self.masts["e"], self.masts["n"]]))

    def shared_masts(self, cross):
        """Two masts side by side, from two supports that the data made one by one: everything is tied to the first of them."""
        p = np.column_stack([self.masts["e"], self.masts["n"]])
        tree, to = cKDTree(p), np.arange(len(p))
        for a, b in sorted(tree.query_pairs(SAME_MAST)):           # a < b
            to[b] = to[a]
        for e, n in (("e0", "n0"), ("e1", "n1")):
            d, i = tree.query(np.column_stack([cross[e], cross[n]]))
            i = np.where(d < 0.1, to[i], -1)
            cross[e], cross[n] = np.where(i >= 0, p[i, 0], cross[e]), np.where(i >= 0, p[i, 1], cross[n])
        return cross

    def rope_bridges(self, wires):
        """Corners in the wires below the ropes of ROPE_BRIDGES.  -> wires, ropes as chains() gives them"""
        wires, ropes = [(k, p) for k, p in wires], []
        for (e, n), yaw, o, more, half, places in ROPE_BRIDGES.values():
            turned = lambda a, x, y: np.array([np.cos(np.radians(a)) * x - np.sin(np.radians(a)) * y, np.sin(np.radians(a)) * x + np.cos(np.radians(a)) * y])
            u, v, c = turned(yaw + more, 1, 0), turned(yaw + more, 0, 1), np.array([e, n]) + turned(yaw, *o)
            for x in places:
                a, b, nodes = c + u * x - v * half, c + u * x + v * half, []
                for i, (k, p) in enumerate(wires):
                    if k != "tram" or np.hypot(*(p - c).T).min() > 400:
                        continue
                    s, w = (p - c) @ u - x, (p - c) @ v
                    for j in np.flatnonzero(s[:-1] * s[1:] < 0):
                        t = s[j] / (s[j] - s[j + 1])
                        if abs(w[j] + (w[j + 1] - w[j]) * t) < half - 1 and abs((p[j + 1] - p[j]) @ u) > 0.9 * np.hypot(*(p[j + 1] - p[j])):
                            q = p[j] + (p[j + 1] - p[j]) * t
                            nodes.append(((q - a) @ v, q))
                            wires[i] = (k, np.vstack([p[:j + 1], q, p[j + 1:]]))
                            break
                if nodes:
                    nodes = [q for _, q in sorted(nodes, key=lambda y: y[0])]
                    up = WIRE["tram"][0] + DELTA_DROP
                    ropes.append(("tram", np.array([a, *nodes, b]), np.array([up + 0.35, *[up] * len(nodes), up + 0.35]), True))
        print(f"{len(ropes)} ropes across bridges")
        return wires, ropes

    # ---- altitude of the rail ----
    def bridges(self, tracks):
        """Lines of the tracks and trolleybus lanes that lie on a bridge."""
        t = P.load("transit.pkl")
        lines, kind = [], []
        for x in tracks:
            if x["bridge"] and x["kind"] in self.kinds:
                lines.append(shapely.LineString(x["xy"])), kind.append(self.kinds.index(x["kind"]))
        for i in {p["path"] for p in t["patterns"] if p["mode"] == "trolley"}:
            x = t["paths"][i]
            g = shapely.LineString(x["xy"])
            for a, b, what, _ in x["levels"]:
                if what == 1:
                    lines.append(shapely.ops.substring(g, a, b)), kind.append(self.kinds.index("trolley"))
        self.bridge, self.bridge_kind = shapely.STRtree(lines), np.array(kind)

    def flagged(self, xy, kind, way):
        """Does the map say that the track with the direction `way` is on a bridge here?  Not the track of a line that crosses this bridge below."""
        out = np.zeros(len(xy), bool)
        i, j = self.bridge.query(shapely.points(xy), predicate="dwithin", distance=1.2)
        same = self.bridge_kind[j] == kind[i]
        i, j = i[same], j[same]
        g = self.bridge.geometries[j]
        t = shapely.line_locate_point(g, shapely.points(xy[i]))
        d = shapely.get_coordinates(shapely.line_interpolate_point(g, np.minimum(t + 1, shapely.length(g)))) - shapely.get_coordinates(shapely.line_interpolate_point(g, np.maximum(t - 1, 0)))
        along = np.abs((d * way[i]).sum(1)) / np.maximum(np.hypot(*d.T) * np.hypot(*way[i].T), 1e-9)
        out[i[along > 0.9]] = True
        return out

    def altitudes(self, xy):
        """-> [n, 4]: the altitude of the ground and of up to three decks at each place, the highest first; NaN where there is none"""
        found = np.full((len(xy), 3), np.nan)
        i, k = shared()["tree"].query(shapely.points(xy), predicate="dwithin", distance=1.5)
        for d in np.unique(k):
            j = i[k == d]
            free = np.isnan(found[j]).argmax(1)
            found[j, free] = decks.height(shared()["decks"][d]["lines"], xy[j, 0], xy[j, 1])
        return np.column_stack([shared()["terrain"].height(xy[:, 0], xy[:, 1]), -np.sort(-found, axis=1)])

    def follow(self):
        """Altitude of the rail under every wire: on the ground or on one of the decks, chosen so that the way is as smooth as it can be.  (The map does not flag every short bridge, and the
        deck of a model begins before the bridge of the map.)  -> self.y: of the contact wire at the corners; self.on: is the corner on a bridge"""
        n = len(self.xy)
        step = np.where(self.last, 0, np.ceil(np.hypot(*(np.roll(self.xy, -1, 0) - self.xy).T) / LOOK)).astype(int)
        first = np.concatenate([[0], np.cumsum(np.maximum(step, 1))])                                          # place of each corner in the row of samples; the last corner of a wire has one
        at = np.repeat(np.arange(n), np.maximum(step, 1))
        share = (np.arange(first[-1]) - first[at]) / np.maximum(step[at], 1)
        way = np.where(self.last[:, None], self.xy - np.roll(self.xy, 1, 0), np.roll(self.xy, -1, 0) - self.xy)
        xy, kind = self.xy[at] + np.where(self.last[at, None], 0, way[at]) * share[:, None], self.kind[at]
        z = self.altitudes(xy)
        flag = self.flagged(xy, kind, way[at])
        prior = np.where(flag[:, None], [WRONG, 0, WRONG / 4, WRONG / 4], [0, WRONG, WRONG, WRONG])
        known = np.zeros(len(xy), bool)                            # a vehicle runs here: its altitude is right by definition, else the pantograph would miss the wire
        tracks, u = vehicle_tracks(), way[at] / np.maximum(np.hypot(*way[at].T), 1e-9)[:, None]
        for m, name in enumerate(self.kinds):
            if name in tracks:
                tree, place, along, high, rise = tracks[name]
                i = np.flatnonzero(kind == m)
                d, j = tree.query(xy[i], 6, distance_upper_bound=NEAR_RAIL)                                    # some of the nearest, because of a track that crosses here
                for c in range(d.shape[1])[::-1]:
                    ok = np.flatnonzero(np.isfinite(d[:, c]))
                    ok = ok[np.abs((along[j[ok, c]] * u[i[ok]]).sum(1)) > 0.9]
                    k = j[ok, c]
                    z[i[ok]] = np.nan
                    z[i[ok], 0] = high[k] + rise[k] * ((xy[i[ok]] - place[k]) * along[k]).sum(1) - RAIL_LIFT
                    known[i[ok]] = True
        prior[known] = 0
        rail, on = z[:, 0].copy(), np.zeros(len(xy), bool)
        for k, a, b in self.wires:
            i = np.arange(first[a], first[b - 1] + 1)
            y = z[i]
            if np.isfinite(y[:, 1]).any():
                cost, back = np.where(np.isfinite(y), prior[i], np.inf), np.zeros(y.shape, int)
                y0 = np.nan_to_num(y)
                for m in range(1, len(i)):
                    t = cost[m - 1][None] + np.minimum(np.abs(y0[m][:, None] - y0[m - 1][None]), 6.0)
                    back[m] = t.argmin(1)
                    cost[m] += t.min(1)
                pick = np.zeros(len(i), int)
                pick[-1] = cost[-1].argmin()
                for m in range(len(i) - 1, 0, -1):
                    pick[m - 1] = back[m][pick[m]]
                rail[i], on[i] = y[np.arange(len(i)), pick], pick > 0
            s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(xy[i], axis=0).T))]) * STEEPEST[k]
            w = rail[i]
            up = np.maximum(np.maximum.accumulate(w + s) - s, np.maximum.accumulate((w - s)[::-1])[::-1] + s)                # the lowest line above it that is nowhere too steep, and the highest below
            lo = np.minimum(np.minimum.accumulate(w - s) + s, np.minimum.accumulate((w + s)[::-1])[::-1] - s)
            rail[i] = np.where(known[i], w, (up + lo) / 2)
        self.y = rail[first[:-1]] + np.array([WIRE[k][0] for k in self.kinds])[self.kind]
        deck = self.altitudes(self.xy)
        self.on = on[first[:-1]] | known[first[:-1]] & (np.nanmin(np.abs(np.where(np.isfinite(deck[:, 1:]), deck[:, 1:], np.inf) - rail[first[:-1], None]), axis=1) < 0.5) & (rail[first[:-1]] > deck[:, 0] + 0.7)
        print(f"{known.mean() * 100:.0f} % of the wires hang above the track of a vehicle")
        self.tied()

    def tied(self):
        """A wire that ends on another one gets its altitude there; the two wires of a trolleybus lane hang equally high."""
        segment = np.flatnonzero(~self.last)
        lines = shapely.linestrings(np.stack([self.xy[segment], self.xy[segment + 1]], 1))
        tree, own, n, most = shapely.STRtree(lines), np.repeat(np.arange(len(self.wires)), [b - a for _, a, b in self.wires]), 0, 0.0
        for k, (_, a, b) in enumerate(self.wires):
            for c, step in ((a, 1), (b - 1, -1)):
                q, best = shapely.Point(self.xy[c]), None
                for j in tree.query(q, predicate="dwithin", distance=SAME_WIRE):
                    i = segment[j]
                    if own[i] < k or own[i] > k and self.first[i] + self.last[i + 1] == 0:                        # of two ends that meet, the later one gives way
                        t = shapely.line_locate_point(lines[j], q) / max(shapely.length(lines[j]), 1e-6)
                        d = self.y[i] + (self.y[i + 1] - self.y[i]) * t - self.y[c]
                        best = d if best is None or abs(d) < abs(best) else best
                if best is None or not 0.01 < abs(best) < 2.0:     # more than that: one passes above the other
                    continue
                i = np.arange(a, b)
                way = np.abs(np.concatenate([[0], np.cumsum(np.hypot(*np.diff(self.xy[a:b], axis=0).T))]))
                self.y[i] += best * np.clip(1 - np.abs(way - way[c - a]) / TIE, 0, 1)
                n, most = n + 1, max(most, abs(best))
        print(f"{n} ends of wires moved to the altitude of the wire on which they hang, at most by {most:.2f} m")

    def on_bridge(self, xy):
        """Is the wire that is held at these places on a bridge?"""
        d, i = self.corner_tree.query(xy)
        return self.on[i] & (d < SAME)

    def altitude(self, q):
        """Altitude of the wire nearest to the place q."""
        i = self.corner_tree.query(q, 12)[1]
        i = np.unique(np.concatenate([i[~self.last[i]], i[~self.first[i]] - 1]))
        a, d = self.xy[i], self.xy[i + 1] - self.xy[i]
        t = np.clip(((q - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
        k = np.hypot(*(a + d * t[:, None] - q).T).argmin()
        return self.y[i[k]] + (self.y[i[k] + 1] - self.y[i[k]]) * t[k]

    def with_wires(self, lanes):
        """The buses of some lines drive a part of their way on batteries.  Only the streets that the map gives a wire get one."""
        streets = [shapely.LineString(w[1]) for w in objects_osm.load("lines") if "highway" in w[3] and w[3].get("trolley_wire") == "yes"]
        tree, out, total, kept = shapely.STRtree(streets), [], 0.0, 0.0
        for a, b in lanes:
            c = (a + b) / 2
            ln, way = np.hypot(*np.diff(c, axis=0).T), np.diff(c, axis=0)
            mid = (c[1:] + c[:-1]) / 2
            has = np.zeros(len(mid), bool)
            for i, j in zip(*tree.query(shapely.points(mid), predicate="dwithin", distance=TAGGED)):
                g = streets[j]
                s = shapely.line_locate_point(g, shapely.Point(mid[i]))
                p, q = shapely.get_coordinates(shapely.line_interpolate_point(g, [max(s - 2, 0), min(s + 2, g.length)]))
                has[i] |= abs(unit(q - p) @ unit(way[i])) > 0.75
            for value in (False, True):                            # first close short gaps, then drop short pieces
                edge = np.flatnonzero(np.diff(np.concatenate([[0], (has == value).astype(int), [0]])))
                for i, j in zip(edge[::2], edge[1::2]):
                    inner = i > 0 and j < len(has)
                    if ln[i:j].sum() < SHORTEST and (inner or value) and not (value and len(has) == j - i):
                        has[i:j] = not value
            edge = np.flatnonzero(np.diff(np.concatenate([[0], has.astype(int), [0]])))
            for i, j in zip(edge[::2], edge[1::2]):
                out.append((a[i:j + 1], b[i:j + 1]))
            total, kept = total + ln.sum(), kept + ln[has].sum()
        print(f"{kept / 1000:.1f} of {total / 1000:.1f} km of trolleybus lanes have wires")
        return out

    def curved(self, lanes):
        """In a turn the supports of the data stand far apart, and the wires would cut the corner with an angle that no trolley shoe can pass.  More corners on the way of the bus, so that
        the wire turns a little at each.  -> lanes, [place of a hanger, direction outwards]"""
        t = P.load("transit.pkl")
        ways = [shapely.LineString(t["paths"][i]["xy"]) for i in sorted({p["path"] for p in t["patterns"] if p["mode"] == "trolley"})]
        tree, out, bends = shapely.STRtree(ways), [], []
        side = lambda u: np.array([u[1], -u[0]]) * PAIR
        for a, b in lanes:
            c, pa, pb = (a + b) / 2, [a[0]], [b[0]]
            for i in range(len(c) - 1):
                chord, best = np.hypot(*(c[i + 1] - c[i])), None
                ends = shapely.points(c[i:i + 2])
                for j in set(tree.query(ends[0], predicate="dwithin", distance=1.0)) & set(tree.query(ends[1], predicate="dwithin", distance=1.0)) if chord > 4 else ():
                    s0, s1 = shapely.line_locate_point(ways[j], ends)
                    if 0 < s1 - s0 < 2 * chord:
                        s = np.linspace(s0, s1, max(int((s1 - s0) / 0.5), 2) + 1)
                        q = shapely.get_coordinates(shapely.line_interpolate_point(ways[j], s))
                        u = unit(c[i + 1] - c[i])
                        off = np.abs((q - c[i]) @ np.array([-u[1], u[0]])).max()
                        if off > OFF_PATH and (best is None or off < best[0]):
                            best = (off, q)
                if best:
                    q = best[1]
                    d = np.gradient(q, axis=0)
                    turn = np.degrees(np.unwrap(np.arctan2(d[:, 1], d[:, 0])))
                    sum_ = np.concatenate([[0], np.cumsum(np.abs(np.diff(turn)))])
                    n = max(int(round(sum_[-1] / BEND)), 1)
                    for x in (np.arange(n) + 0.5) / n * sum_[-1]:
                        k = min(max(np.searchsorted(sum_, x), 2), len(q) - 3)
                        u = unit(q[k + 1] - q[k - 1])
                        if min(np.hypot(*(q[k] - (pa[-1] + pb[-1]) / 2)), np.hypot(*(q[k] - c[i + 1]))) < 1.2:
                            continue
                        pa.append(q[k] + side(u)), pb.append(q[k] - side(u))
                        left = turn[min(k + 3, len(q) - 1)] - turn[max(k - 3, 0)] > 0
                        bends.append((q[k], (side(u) if left else -side(u)) / PAIR))
                pa.append(a[i + 1]), pb.append(b[i + 1])
            pa, pb = np.array(pa), np.array(pb)
            m = (pa + pb) / 2                                      # the supports in a turn: the two wires side by side again
            d = np.array([unit(v) for v in np.diff(m, axis=0)])
            d = np.array([unit(v) for v in np.vstack([d[:1], d[1:] + d[:-1], d[-1:]])])
            r = np.column_stack([d[:, 1], -d[:, 0]]) * PAIR
            out.append((m + r, m - r))
        print(f"{len(bends)} hangers more in the turns of trolleybus wires")
        return out, bends

    # ---- bridges above the wires ----
    def press_down(self, segments, which, share, level, cap):
        """cap: highest altitude of the wire at the places (which segment, share of it) with the usual altitude `level`.  Lowers the wire there and in a gentle slope on both sides.
        Changes self.y and self.lower (metres below the usual altitude) at the corners.  -> {segment: [(share, altitude, metres below)]}"""
        length = np.hypot(*np.diff(self.xy, axis=0).T)
        way = np.concatenate([[0], np.cumsum(np.where(self.last[:-1], 1e6, length))])                                                # metres along all wires, with a wide gap between two
        first, n = segments[which, 0], len(self.xy)
        at = np.concatenate([np.arange(n), first + share])         # corners and places in the order of the wires
        way = np.concatenate([way, way[first] + share * length[first]]) * STEEP
        down = np.concatenate([np.zeros(n), np.maximum(level - cap, 0)])
        o = np.argsort(at, kind="stable")
        d, w = down[o], way[o]
        down[o] = np.maximum(np.maximum.accumulate(d + w) - w, np.maximum.accumulate((d - w)[::-1])[::-1] + w)
        self.lower, down = down[:n], down[n:]
        self.y = self.y - self.lower
        out = {}
        for k in np.flatnonzero(down > 0.02):
            out.setdefault(which[k], []).append((share[k], level[k] - down[k], down[k]))
        return out

    # ---- ends ----
    def snapped(self, wires):
        """The wire of a branch ends on the wire of the main track (each has its own zigzag)."""
        lines = np.array([shapely.LineString(p) for _, p in wires], object)
        tree, out, n = shapely.STRtree(lines), [], 0
        for i, (k, p) in enumerate(wires):
            p = p.copy()
            for end in (0, -1):
                q = shapely.Point(p[end])
                near = [j for j in tree.query(q, predicate="dwithin", distance=0.7) if j != i and wires[j][0] == k]
                if near:
                    j = min(near, key=lambda j: shapely.distance(lines[j], q))
                    p[end] = shapely.get_coordinates(shapely.line_interpolate_point(lines[j], shapely.line_locate_point(lines[j], q)))[0]
                    n += 1
            out.append((k, p))
        print(f"{n} ends of wires tied to another wire")
        return out

    def joined(self, lanes):
        """Where a lane of trolleybuses leaves or meets another one, its two wires go on to those of the other.  -> lanes, [frog: place, direction]"""
        mid = np.array([shapely.LineString((a + b) / 2) for a, b in lanes], object)
        tree, out, frogs = shapely.STRtree(mid), [[a, b] for a, b in lanes], []
        for i, (a, b) in enumerate(lanes):
            c = (a + b) / 2
            for end, sign in ((0, -1), (-1, 1)):
                p, way = c[end], unit(c[1] - c[0] if end == 0 else c[-1] - c[-2])              # way: direction of travel
                best = None
                for j in tree.query(shapely.Point(p), predicate="dwithin", distance=5.0):
                    g = mid[j]
                    s = shapely.line_locate_point(g, shapely.Point(p))
                    for reach in (JOIN, 1.5 * JOIN):
                        at = s + sign * reach
                        if not 0.5 < at < g.length - 0.5 or i == j and abs(at - (0 if end == 0 else g.length)) < 30:
                            continue
                        q, r = shapely.get_coordinates(shapely.line_interpolate_point(g, [at - 0.4, at + 0.4]))
                        t, target = unit(r - q), (q + r) / 2
                        turn = unit(target - p) @ (sign * way)
                        if t @ way > 0.5 and turn > 0.8 and (best is None or turn > best[0]):
                            best = (turn, target, np.array([t[1], -t[0]]) * PAIR, t)
                if best:
                    _, target, right, t = best
                    for w, side in ((0, 1), (1, -1)):
                        q = target + right * side
                        out[i][w] = np.vstack([q, out[i][w]] if end == 0 else [out[i][w], q])
                        frogs.append((q, t))
        print(f"{len(lanes)} lanes of trolleybus wires, {len(frogs) // 2} ends joined to another lane")
        return out, frogs

    # ---- supports ----
    def held(self, p):
        """Corner of the contact wire of a tram or a railway at a support, or None."""
        d, i = self.one_tree.query(p)
        return self.one[i] if d < SAME else None

    def along(self, i, reach):
        """Points on the wire `reach` metres before and behind corner i: [(e, n, y)]"""
        out = []
        for j, end in ((i - 1, self.first[i]), (i + 1, self.last[i])):
            if not end:
                t = min(reach / max(np.hypot(*(self.xy[j] - self.xy[i])), 1e-6), 0.46)
                out.append((*(self.xy[i] + (self.xy[j] - self.xy[i]) * t), self.y[i] + (self.y[j] - self.y[i]) * t))
        return out


def chains(cross, kinds):
    """Records of `cross` put together: -> wires across the street [(kind, points, heights, anchor at both ends)], arms [record], beams [record], hangers below beams [record]"""
    wires, k = [], 0
    c = cross
    long = np.hypot(c["e1"] - c["e0"], c["n1"] - c["n0"]) > 0.05
    while k < len(c):
        if c["what"][k] != SPAN_WIRE:
            k += 1
            continue
        j = k + 1
        while j < len(c) and c["what"][j] == SPAN_WIRE and c["e0"][j] == c["e1"][j - 1] and c["n0"][j] == c["n1"][j - 1]:
            j += 1
        p = np.array([[c["e0"][i], c["n0"][i]] for i in range(k, j)] + [[c["e1"][j - 1], c["n1"][j - 1]]])
        h = np.array([c["h0"][i] for i in range(k, j)] + [c["h1"][j - 1]])
        wires.append((kinds[c["kind"][k]], p, h, j - k > 1))
        k = j
    return wires, c[(c["what"] == ARM) & long], c[c["what"] == BEAM], c[(c["what"] == ARM) & ~long]


class Walls:
    """The walls of the houses as they are drawn: where an anchor sits and how high it can be."""

    def __init__(self):
        self.have = {}

    def region(self, rx, rn):
        if (rx, rn) not in self.have:
            f, w = P.PACK / "buildings" / f"r_{rx}_{rn}.npz", None
            if f.exists():                                         # regions at the border of the city have no file
                with np.load(f) as d:
                    w = d["wl"].astype(float)
                w = np.column_stack([w[:, 0] * P.XY_UNIT + (rx + 0.5) * P.REGION, (rn + 0.5) * P.REGION - w[:, 1] * P.XY_UNIT, w[:, 2] * P.XY_UNIT + (rx + 0.5) * P.REGION, (rn + 0.5) * P.REGION - w[:, 3] * P.XY_UNIT, w[:, 5] % 65536 * P.Y_UNIT])
                w = (shapely.STRtree(shapely.linestrings(w[:, :4].reshape(-1, 2, 2))), w)
            self.have[rx, rn] = w
        return self.have[rx, rn]

    def anchor(self, p, out):
        """The wall near an anchor p, seen from the street in the direction out.  -> (place on the wall, altitude of its top) or None"""
        x = self.region(*(int(v) for v in P.region_of(*p)))
        if x is None:
            return None
        tree, w = x
        way = shapely.LineString([p - out * 4.0, p + out * 3.0])
        best = None
        for i in tree.query(way, predicate="intersects"):
            q = shapely.get_coordinates(shapely.intersection(way, tree.geometries[i]))[0]
            s = (q - p) @ out
            if best is None or s < best[0]:
                best = (s, q, i)
        if best is None:
            return None
        s, q, i = best
        same = tree.query(shapely.Point(q), predicate="dwithin", distance=0.05)                # a wall can be drawn in several pieces, one above the other
        return q, float(w[same, 4].max())


    def ahead(self, a, b, y):
        """First wall between a and b that is higher than y.  -> its place or None"""
        way, best = shapely.LineString([a, b]), None
        for r in {tuple(int(v) for v in P.region_of(*p)) for p in (a, b)}:
            x = self.region(*r)
            for i in x[0].query(way, predicate="intersects") if x else ():
                q = shapely.get_coordinates(shapely.intersection(way, x[0].geometries[i]))[0]
                if x[1][i, 4] > y + 0.4 and (best is None or np.hypot(*(q - a)) < np.hypot(*(best - a))):
                    best = q
        return best


class Region:
    """Collects the records of one region."""

    def __init__(self, net, walls, rx, rn):
        self.net, self.walls, self.s, self.rows = net, walls, Surface(rx, rn), []

    def add(self, kind, a, b, sag=0.0):
        """a, b: (e, n, altitude)"""
        n = 1 if sag else int(np.hypot(b[0] - a[0], b[1] - a[1]) // LONGEST) + 1
        p = np.linspace(a, b, n + 1)
        self.rows += [(*p[i], *p[i + 1], KIND[kind], sag) for i in range(n)]

    def bead(self, kind, a, b, at, length, sag=0.0):
        """A short piece on the line from a to b, `at` metres from a (negative: from b)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        full = np.linalg.norm(b - a)
        if full < abs(at) + length:
            return
        s0 = at if at >= 0 else full + at - length
        t = np.array([s0, s0 + length]) / full
        p = a + (b - a) * t[:, None]
        p[:, 2] -= 4 * sag * t * (1 - t)
        self.add(kind, p[0], p[1])

    def anchor(self, p, inner, y, low):
        """Outer end of a wire across the street: at a mast or a wall, wanted at altitude y, not below `low`.  -> point"""
        d, i = self.net.mast_tree.query(p)
        out = unit(p - inner)
        if d < 0.1:
            top = self.s.height([p[0]], [p[1]])[0] + self.net.masts["height"][i]
            on = self.s.on_deck(np.array([p[0]]), np.array([p[1]]))[0]
            if np.isfinite(on) and abs(on - low) < 8:              # the mast stands on a bridge
                top = on + self.net.masts["height"][i]
            return (*p, max(min(y, top - 0.25), low))
        w = self.walls.anchor(np.asarray(p), out)
        if w is None:
            return (*p, y)
        q, top = w
        high = min(y, top - 0.6)
        if high < low:                                             # a low house: a pole on its roof carries the wire
            high = low
            self.add("tube", (*(q + out * 0.35), top - 0.8), (*(q + out * 0.35), low + 0.35))
            q = q + out * 0.35
        else:                                                      # rosette and hook
            self.add("clamp", (*(q + out * 0.05), high), (*(q - out * 0.14), high))
        return (*q, high)

    # ---- one support ----
    def hang(self, node, i, direction):
        """Contact wire i of a tram or railway below the point `node` of a cross wire or an arm."""
        net, w = self.net, (*self.net.xy[i], self.net.y[i])
        gap = node[2] - w[2]
        self.add("bead", (node[0], node[1], node[2] - 0.03), (node[0], node[1], node[2] - 0.17))
        ends = net.along(i, DELTA_REACH * min(gap / DELTA_DROP, 1.0))
        for q in ends:
            self.add("dropper", (node[0], node[1], node[2] - 0.15), q)
            t = unit(np.array(q[:2]) - net.xy[i]) * 0.09
            self.add("clamp", (q[0] - t[0], q[1] - t[1], q[2] + 0.02), (q[0] + t[0], q[1] + t[1], q[2] + 0.02))
        if not ends:
            self.add("dropper", (node[0], node[1], node[2] - 0.15), w)

    def pair(self, node, k, legs):
        """The two wires of a trolleybus lane below the point `node` of a cross wire or an arm, which runs from there to the places `legs`: [((e, n, y), sag)]."""
        net = self.net
        for i in net.two[k]:
            e, n, y = *net.xy[i], net.y[i]
            side, top = net.xy[i] - np.array(node[:2]), np.array(node)
            leg, sag = max(legs, key=lambda q: unit(np.array(q[0][:2]) - top[:2]) @ side)                          # the hanger is clamped to the part of the cross wire on its own side
            way = np.array(leg) - top
            if way[:2] @ side > 0:
                t = min(1.25 * np.hypot(*side) / np.linalg.norm(way), 0.5)
                top = top + way * t - (0, 0, 4 * sag * t * (1 - t))
            self.add("clamp", (*top[:2], top[2] - 0.01), (e + (top[0] - e) * 0.3, n + (top[1] - n) * 0.3, y + 0.10))
            j = i + 1 if not net.last[i] else i - 1
            t = unit(net.xy[j] - net.xy[i]) * 0.17
            self.add("clamp", (e - t[0], n - t[1], y + 0.02), (e + t[0], n + t[1], y + 0.02))
            self.add("arm", (e, n, y + 0.02), (e + (top[0] - e) * 0.4, n + (top[1] - n) * 0.4, y + 0.14))

    def rope(self, a, b, sag, kind="rope"):
        self.add(kind, a, b, sag)

    def span(self, kind, p, h, both):
        """A wire across the street with everything that hangs on it."""
        net, z = self.net, WIRE[kind][0]
        trolley = kind == "trolley"
        inner = range(1, len(p) - 1) if both else [len(p) - 1]
        found = []
        for m in inner:
            if trolley:
                d, k = net.two_tree.query(p[m])
                found.append((k, net.y[net.two[k]].mean(), net.xy[net.two[k]].mean(0)) if d < SAME else None)
            else:
                i = net.held(p[m])
                found.append((i, net.y[i], net.xy[i]) if i is not None else None)
        if any(f is None for f in found):
            return False
        drop = TROLLEY_DROP if trolley else DELTA_DROP
        nodes = [(*f[2], f[1] + drop) for f in found]
        ends = []
        for end in ((0, -1) if both else (0,)):
            m = nodes[0] if end == 0 else nodes[-1]
            ends.append(self.anchor(p[end], p[inner[0] if end == 0 else inner[-1]], m[2] - drop + h[end] - z, m[2] + 0.02))
        row = [ends[0], *nodes] + ([ends[1]] if both else [])
        sag_of = lambda a, b, outer: (0.012 if outer else 0.006) * np.linalg.norm(np.subtract(b, a))
        for k, (a, b) in enumerate(zip(row[:-1], row[1:])):
            outer_a, outer_b = k == 0, both and k == len(row) - 2
            ln = np.linalg.norm(np.subtract(b, a))
            if ln < 0.02:
                continue
            sag = sag_of(a, b, outer_a or outer_b)
            self.rope(a, b, sag)
            if outer_a:
                self.bead("bead", a, b, 0.8, 0.16, sag)
                self.bead("bead", a, b, -0.75, 0.16, sag)
            if outer_b:
                self.bead("bead", a, b, -0.8, 0.16, sag)
                self.bead("bead", a, b, 0.75, 0.16, sag)
            if not outer_a and not outer_b and ln > 1.4:
                self.bead("bead", a, b, ln / 2 - 0.08, 0.16, sag)
        across = unit(p[-1] - p[0])
        for m, (node, f) in enumerate(zip(nodes, found), 1):
            if trolley:
                self.pair(node, f[0], [(q, sag_of(q, node, o)) for q, o in ((row[m - 1], m == 1), *([(row[m + 1], m == len(row) - 2)] if m + 1 < len(row) else []))])
            else:
                self.hang(node, f[0], across)
        if both and kind == "tram" and rnd(*p[0], 3) < FEEDER_SHARE:                         # the feeding cable follows the cross wire in loose loops
            a, b = np.array(ends[0]), np.array(nodes[0])
            ln = np.linalg.norm(b - a)
            for k in range(m := max(int(ln / 3.2), 1)):
                q, r = (a + (b - a) * t for t in (k / m, (k + 1) / m))
                self.add("feeder", q, r, 0.10 + 0.10 * rnd(*q[:2], 5))
            i = found[0][0]
            for q in net.along(i, 1.2)[:1]:
                self.add("feeder", (*b[:2], b[2]), q, 0.0)
        return True

    def arm(self, kind, m, w, h0):
        """An arm from the mast m over the wire w."""
        net, z = self.net, WIRE[kind][0]
        if not CARRY[kind] and np.hypot(*(w - m)) > LONG_ARM:
            return self.span(kind, np.array([m, w]), [h0, z], False)
        trolley = kind == "trolley"
        if trolley:
            d, k = net.two_tree.query(w)
            if d > SAME:
                return False
            y, w = net.y[net.two[k]].mean(), net.xy[net.two[k]].mean(0)
        else:
            i = net.held(w)
            if i is None:
                return False
            y, w = net.y[i], net.xy[i]
        u, ln = unit(w - m), np.hypot(*(w - m))
        mast = net.mast_tree.query(m)[1]
        ground = self.s.height([m[0]], [m[1]])[0]
        on = self.s.on_deck(np.array([m[0]]), np.array([m[1]]))[0]
        if np.isfinite(on) and abs(on + z - y) < 2:
            ground = on
        top = ground + net.masts["height"][mast]
        at = lambda s, h: (*(m + u * s), h)
        if CARRY[kind] and ln > LONG_CANTILEVER:
            return True
        if CARRY[kind]:
            return self.cantilever(i, m, w, u, ln, y, CARRY[kind], top)
        foot = min(y + h0 - z, top - 0.5)
        end = y + (TROLLEY_DROP if trolley else 0.45)
        over = ln + (0.55 if trolley else 0.30)
        slope = (end - foot) / ln
        self.add("tube", at(0, foot), at(over, foot + slope * over))
        self.bead("insulator", at(0, foot), at(over, foot + slope * over), 0.22, 0.26)
        s = max(0.72 * ln, min(ln - 0.5, 1.2))
        high = min(foot + 0.95, top - 0.12)
        if s > 0.8:
            self.add("rope", at(0.05, high), at(s, foot + slope * s))
            self.bead("bead", at(0.05, high), at(s, foot + slope * s), 0.5, 0.16)
        node = (*w, end)
        self.pair(node, k, [(at(0, foot), 0), (at(over, foot + slope * over), 0)]) if trolley else self.hang(node, i, u)
        return True

    def cantilever(self, i, m, w, u, ln, y, carry, top):
        """Arm of the railway: a slanted tube and a tie hold the carrying cable, a level tube and a light arm keep the contact wire in its place."""
        at = lambda s, h: (*(m + u * s), h)
        up = min(y + carry + 0.12, top - 0.15)
        low, high = at(0.15, y + 0.25), at(0.15, up)
        c = at(ln, y + carry - 0.04)
        self.add("tube", low, c), self.add("pipe", high, c)
        self.bead("insulator", low, c, 0.15, 0.42), self.bead("insulator", high, c, 0.15, 0.36)
        t = 0.34
        r0 = np.array(low) + (np.array(c) - np.array(low)) * t
        out = 0.7 if rnd(*w, 2) < 0.5 else -0.55
        r1 = at(max(ln + out, 0.6), y + 0.50)
        self.add("pipe", tuple(r0), r1)
        self.add("arm", (r1[0], r1[1], r1[2]), (*w, y + 0.02))
        self.add("dropper", c, r1)
        self.add("clamp", (*(w - u * 0.06), y + 0.02), (*(w + u * 0.06), y + 0.02))
        return True

    def portal(self, a, b, hang):
        """Lattice beam across several tracks.  hang: records of the wires below it"""
        net = self.net
        found = [(np.array([q["e0"], q["n0"]]), net.held(np.array([q["e0"], q["n0"]]))) for q in hang]
        found = [(net.xy[i], i) for _, i in found if i is not None]
        if not found:
            return False
        z = WIRE[net.kinds[net.kind[found[0][1]]]][0]
        carry = CARRY[net.kinds[net.kind[found[0][1]]]]
        level = max(net.y[i] for _, i in found) + 1.9
        u, ln = unit(b - a), np.hypot(*(b - a))
        at = lambda s, h: (*(a + u * s), h)
        side = np.array([-u[1], u[0]]) * 0.16
        for v in (side, -side):
            self.add("chord", (*(a + v), level), (*(b + v), level)), self.add("chord", (*(a + v), level - 0.42), (*(b + v), level - 0.42))
        n = max(int(ln / 1.05), 2)
        for k in range(n):                                         # laces, alternating on both sides
            v = side if k % 4 < 2 else -side
            q, r = a + u * ln * k / n + v, a + u * ln * (k + 1) / n + v
            self.add("lace", (*q, level - 0.42 * (k % 2)), (*r, level - 0.42 * ((k + 1) % 2)))
        for p, i in found:
            y = net.y[i]
            s = (p - a) @ u
            self.add("insulator", at(s, level - 0.45), at(s, y + carry + 0.02))
            q = s + (0.95 if s + 0.95 < ln - 0.3 else -0.95)
            self.add("pipe", at(q, level - 0.42), at(q, y + 0.38))
            self.add("arm", at(q, y + 0.42), (*p, y + 0.02))
        return True

    def end(self, c, j):
        """The end c of a wire that comes from the corner j: it is pulled on to a mast or a wall ahead, through insulators.  -> is there one?"""
        net, p, y = self.net, self.net.xy[c], self.net.y[c]
        way = unit(p - net.xy[j])
        to = np.column_stack([net.masts["e"], net.masts["n"]])
        i = np.array(net.mast_tree.query_ball_point(p, ANCHOR[1]), int)
        i = i[net.mast_use[i] > 0]
        ln = np.hypot(*(to[i] - p).T)
        turn = ((to[i] - p) @ way) / np.maximum(ln, 1e-6)
        good = (ln > ANCHOR[0]) & (turn > 0.7)
        best = None
        for k in np.argsort(np.where(good, ln * (2 - turn), np.inf))[:good.sum()]:
            if self.walls.ahead(p, to[i[k]], y) is None:
                ground = self.s.height(*to[i[k], :, None])[0]
                top = max(ground, np.nan_to_num(self.s.on_deck(*to[i[k], :, None])[0], nan=ground) if net.mast_use[i[k]] == 2 else ground) + net.masts["height"][i[k]]
                if top > y + 0.2:
                    best = (*to[i[k]], min(y + 0.35, top - 0.15))
                    break
        if best is None:
            q = self.walls.ahead(p + way * 1.0, p + way * ANCHOR[1], y)
            if q is None or np.hypot(*(q - p)) < ANCHOR[0]:
                return False
            best = (*q, y + 0.35)
            self.add("clamp", (*(q + way * 0.05), y + 0.35), (*(q - way * 0.14), y + 0.35))
        carry = CARRY[net.kinds[net.kind[c]]]
        for h, kind in ((0.0, "contact"), (carry, "carrier")) if carry else ((0.0, "contact"),):
            a, b = np.array([*p, y + h]), np.array([*best[:2], best[2] + h])
            u = (b - a) / np.linalg.norm(b - a)
            self.add(kind, a, a + u * 1.6)
            self.add("insulator" if carry else "bead", a + u * 1.6, a + u * 1.95)
            ln = np.linalg.norm(b - a) - 1.95
            self.rope(a + u * 1.95, b, 0.004 * ln)
            self.bead("bead", a + u * 1.95, b, -0.9, 0.16, 0.004 * ln)
        return True

    def bend(self, q, out):
        """A hanger in a turn of trolleybus wires: a bar holds both wires, a rope pulls it outwards to a mast or a wall, if there is one."""
        net = self.net
        y = net.altitude(q)
        self.add("arm", (*(q - out * PAIR * 1.2), y + 0.10), (*(q + out * PAIR * 1.2), y + 0.10))
        for v in (-PAIR, PAIR):
            w, u = q + out * v, np.array([-out[1], out[0]]) * 0.16
            self.add("clamp", (*(w - u), y + 0.02), (*(w + u), y + 0.02)), self.add("dropper", (*w, y + 0.02), (*w, y + 0.10))
        best = None
        i = np.array(net.mast_tree.query_ball_point(q, REACH_OUT), int)
        i = i[net.mast_use[i] > 0]
        to = np.column_stack([net.masts["e"], net.masts["n"]])[i] - q
        ln = np.hypot(*to.T)
        good = (ln > 1.5) & (to @ out > 0.6 * ln)
        if good.any():
            k = np.where(good, ln, np.inf).argmin()
            top = self.s.height(*(q + to[k])[:, None])[0] + net.masts["height"][i[k]]
            if self.walls.ahead(q, q + to[k], y) is None:
                best = (*(q + to[k]), min(y + 0.3 + 0.05 * ln[k], top - 0.2))
        if best is None:
            w = self.walls.ahead(q + out * 0.5, q + out * REACH_OUT, y + 1.0)
            if w is None:
                return
            best = (*w, y + 0.3 + 0.05 * np.hypot(*(w - q)))
            self.add("clamp", (*(w + out * 0.05), best[2]), (*(w - out * 0.14), best[2]))
        a = (*(q + out * PAIR * 1.2), y + 0.10)
        ln = np.linalg.norm(np.subtract(best, a))
        self.rope(a, best, 0.004 * ln)
        self.bead("bead", a, best, 0.5, 0.16, 0.004 * ln), self.bead("bead", a, best, -0.7, 0.16, 0.004 * ln)

    # ---- contact wires ----
    def contact(self, i, j, inner):
        """Piece of wire between the corners i and j.  inner: places between them where a bridge presses it down, [(share, altitude, metres below its usual height)]"""
        net = self.net
        carry = CARRY[net.kinds[net.kind[i]]]
        a, b = np.array((*net.xy[i], net.y[i])), np.array((*net.xy[j], net.y[j]))
        ln = np.hypot(*(b - a)[:2])
        if len(inner) or max(net.lower[i], net.lower[j]) > 0.02:
            pts = [(*a, net.lower[i]), *[(*(a + (b - a) * t)[:2], y, d) for t, y, d in inner], (*b, net.lower[j])]
            for p, q in zip(pts[:-1], pts[1:]):
                self.add("contact", p[:3], q[:3])
                if carry:                                          # the carrying cable comes down more, until both lie close together
                    self.add("carrier", *((*v[:2], v[2] + np.clip(carry - 2.5 * v[3], 0.3, carry)) for v in (p, q)))
                    self.add("dropper", (*q[:2], q[2] + np.clip(carry - 2.5 * q[3], 0.3, carry)), q[:3])
            return
        self.add("contact", a, b)
        if not carry or ln < 3:
            return
        sag = np.clip(0.75 * (ln / 62.0) ** 2, 0.02, 0.85)
        up = np.array([0, 0, carry])
        self.add("carrier", a + up, b + up, sag)
        n = max(int(round(ln / 6.5)), 1)
        for k in range(n):
            t = (k + 0.5) / n
            p = a + (b - a) * t
            self.add("dropper", p + up - [0, 0, 4 * sag * t * (1 - t)], p)

    def lamp(self, e, n, a, b):
        """The wire of a lamp, from wall to wall."""
        y = self.s.height([e], [n])[0] + LAMP_WIRE
        c = np.array([e, n])
        for q in (a, b):
            u = unit(q - c)
            if np.hypot(*(q - c)) < LAMP_BAR + 0.5:
                continue
            end = self.anchor(q, c, y + 0.06 * np.hypot(*(q - c)), y + 0.1)
            start = (*(c + u * LAMP_BAR), y)
            ln = np.linalg.norm(np.subtract(end, start))
            self.rope(start, end, 0.010 * ln, "lamp")
            self.bead("bead", start, end, 0.35, 0.12, 0.010 * ln), self.bead("bead", start, end, -0.6, 0.12, 0.010 * ln)

    def crossings(self, segments):
        """Where two contact wires of trolleybuses cross, or one of a tram: the insulated runners of the crossing."""
        net = self.net
        t = net.kinds.index("trolley")
        lines = shapely.linestrings(np.stack([net.xy[segments[:, 0]], net.xy[segments[:, 1]]], 1))
        kind = net.kind[segments[:, 0]]
        i, j = shapely.STRtree(lines).query(lines, predicate="crosses")
        good = (i < j) & ((kind[i] == t) | (kind[j] == t))
        done = []
        for i, j in zip(i[good], j[good]):
            q = shapely.get_coordinates(shapely.intersection(lines[i], lines[j]))[0]
            u, v = (unit(net.xy[segments[k, 1]] - net.xy[segments[k, 0]]) for k in (i, j))
            if abs(u[0] * v[1] - u[1] * v[0]) < SHALLOW or any(np.hypot(*(q - p)) < 0.5 for p in done):
                continue
            done.append(q)
            for k in (i, j):
                a, b = segments[k]
                d, y = unit(net.xy[b] - net.xy[a]), net.y[a] + (net.y[b] - net.y[a]) * np.hypot(*(q - net.xy[a])) / max(np.hypot(*(net.xy[b] - net.xy[a])), 1e-6)
                half = 0.55 if kind[k] == t else 0.35
                self.add("clamp", (*(q - d * half), y + 0.015), (*(q + d * half), y + 0.015))
                if kind[k] == t:                                   # the insulators sit at the ends of the runners
                    for s in (-1, 1):
                        self.add("bead", (*(q + d * half * s), y + 0.03), (*(q + d * (half + 0.32) * s), y + 0.03))

    def in_slab(self, r):
        """Which records lie wholly inside the slab of a bridge?"""
        inside = np.zeros((3, len(r)), bool)
        for k, t in enumerate((0.0, 0.5, 1.0)):
            p = r[:, :3] + (r[:, 3:6] - r[:, :3]) * t
            i, j = self.s.deck_tree.query(shapely.points(p[:, :2]), predicate="intersects")
            for d in np.unique(j):
                m = i[j == d]
                h = p[m, 2] - decks.height(self.s.decks[d]["lines"], p[m, 0], p[m, 1])
                inside[k, m] |= (h > SLAB[0]) & (h < SLAB[1])
        return inside.all(0) & (r[:, 6] != KIND["contact"])

    def table(self, rx, rn):
        """-> ww, tiles"""
        r = np.array(self.rows, float).reshape(-1, 8)
        r = r[~self.in_slab(r)]
        if not len(r):
            return np.zeros((0, 8), np.uint16), [[0, 0, 0, 0, 0, 0]] * 16
        with np.load(P.PACK / "sky" / f"r_{rx}_{rn}.npz") as f:
            sky = f["sky"].reshape(256, 256)
        e, n, kind = (r[:, 0] + r[:, 3]) / 2, (r[:, 1] + r[:, 4]) / 2, r[:, 6].astype(int)
        i, j = np.clip(((e - rx * P.REGION) / 4).astype(int), 0, 255), np.clip((((rn + 1) * P.REGION - n) / 4).astype(int), 0, 255)
        sag = np.clip(np.round(r[:, 7] * 100), 0, 255).astype(int)
        group = np.where(kind >= 16, 2, np.where(sag > 0, 0, 1))
        tile = P.tile_of(e, n, rx, rn)
        signed = lambda v: P.to_i16(v, "wires").view(np.uint16)
        ww = np.column_stack([signed(P.qx(r[:, 0], rx)), signed(P.qz(r[:, 1], rn)), P.to_u16(P.qy(r[:, 2]), "wires"), signed(P.qx(r[:, 3], rx)), signed(P.qz(r[:, 4], rn)), P.to_u16(P.qy(r[:, 5]), "wires"),
                              kind | sag << 8, sky[j, i]]).astype(np.uint16)
        order = np.lexsort((ww[:, 0], kind, group, tile))
        ww, tile, group = ww[order], tile[order], group[order]
        tiles = []
        for t in range(16):
            a, b = np.searchsorted(tile, [t, t + 1])
            y = ww[a:b][:, [2, 5]]
            tiles.append([int(a), *(int((group[a:b] == g).sum()) for g in range(3)), int(y.min()) if b > a else 0, int(y.max()) if b > a else 0])
        return ww, tiles


class Supports:
    """Everything that holds a wire and is drawn here, without what belongs to the models of the bridges."""

    def __init__(self, net):
        wires, arms, self.beams, hangers = chains(net.cross, net.kinds)
        own = shapely.STRtree([d["outline"] for d in shared()["decks"] if d["own"] and d["own"] not in NO_POLES])
        of_model = lambda xy: np.isin(np.arange(len(xy)), own.query(shapely.points(xy), predicate="intersects")[0]) & net.on_bridge(xy)
        middle = np.array([p[len(p) // 2] for _, p, _, _ in wires])
        gone = of_model(middle)
        foot = np.column_stack([arms["e1"], arms["n1"]])
        bare = of_model(foot)
        self.wires, self.middle, self.arms = [w for w, g in zip(wires, gone) if not g] + net.ropes, np.vstack([middle[~gone], [p[len(p) // 2] for _, p, _, _ in net.ropes]]), arms[~bare]
        tree = shapely.STRtree(shapely.linestrings(np.stack([np.column_stack([self.beams["e0"], self.beams["n0"]]), np.column_stack([self.beams["e1"], self.beams["n1"]])], 1)))
        self.hang = [[] for _ in self.beams]
        for a, b in zip(*tree.query(shapely.points(hangers["e0"], hangers["n0"]), predicate="dwithin", distance=0.3)):
            self.hang[b].append(hangers[a])
        print(f"{gone.sum()} wires across and {bare.sum()} arms left to the models of the bridges")

    def loose(self, net):
        """Pieces of contact wire that stick out beyond their last support, at the end of a line.  -> numbers of their first corners"""
        held = [q for _, p, _, both in self.wires for q in (p[1:-1] if both else p[1:])] + [(a["e1"], a["n1"]) for a in self.arms] + [(h["e0"], h["n0"]) for x in self.hang for h in x]
        held = cKDTree(np.array(held)).query(np.concatenate([net.xy, net.xy[net.two].mean(1)]))[0] < SAME
        held, two = held[:len(net.xy)], held[len(net.xy):]
        held[net.two] |= two[:, None]
        lines = shapely.STRtree([shapely.LineString(net.xy[a:b]) for _, a, b in net.wires])
        out = []
        for k, (_, a, b) in enumerate(net.wires):
            for c, step in ((a, 1), (b - 1, -1)):
                if len(lines.query(shapely.Point(net.xy[c]), predicate="dwithin", distance=0.25)) > 1:          # it ends at another wire
                    continue
                way = 0.0
                loose = []
                while not held[c] and a <= c + step < b and way < LOOSE:
                    loose.append(min(c, c + step))
                    way += np.hypot(*(net.xy[c + step] - net.xy[c]))
                    c += step
                out += loose if held[c] else []
        return np.array(out, int)


def masts_in_use(net=None, s=None):
    """What the masts of rails.pkl do, also for pack_props.py.  -> use, height
    use     0: nothing, because it stands on a bridge with masts of its own or in a street without a trolleybus wire; 1: it holds a wire over a street, 2: over a bridge, so it stands on the bridge
    height  metres; less than in rails.pkl for a mast below a bridge, which would else come through it"""
    net = net or Net()
    s, t = s or Supports(net), net.kinds.index("trolley")
    rows = [(*q, *p[1], net.kinds.index(k)) for k, p, _, both in s.wires for q in ((p[0], p[-1]) if both else (p[0],))]            # mast, wire, kind
    rows += [(a["e0"], a["n0"], a["e1"], a["n1"], a["kind"]) for a in s.arms]
    for b, hang in zip(s.beams, s.hang):
        w = hang[0] if hang else None
        rows += [(*q, *((w["e0"], w["n0"]) if hang else q), b["kind"]) for q in ((b["e0"], b["n0"]), (b["e1"], b["n1"]))]
    r = np.array(rows, float)
    kind = r[:, 4].astype(int)
    beam = np.arange(len(r)) >= len(r) - 2 * len(s.beams)
    has = beam | (np.where(kind == t, net.two_tree.query(r[:, 2:4])[0], net.one_tree.query(r[:, 2:4])[0]) < SAME)
    r, kind = r[has], kind[has]
    d, i = cKDTree(r[:, :2]).query(np.column_stack([net.masts["e"], net.masts["n"]]))
    use = np.where(d < 0.1, 1 + net.on_bridge(r[:, 2:4])[i], 0)
    m, x = net.masts, Surface.__new__(Surface)
    x.decks, x.deck_tree = shared()["decks"], shared()["tree"]
    room = x.on_deck(m["e"].astype(float), m["n"].astype(float), above=0.0) - shared()["terrain"].height(m["e"], m["n"]) - IN_DECK
    below = np.isin(np.arange(len(m)), x.deck_tree.query(shapely.points(m["e"], m["n"]), predicate="intersects")[0])                 # on_deck also answers beside a bridge
    return use, np.where((use == 1) & below & (room > 2.5), np.fmin(room, m["height"]), m["height"])


def main():
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n = map(int, sys.argv[1].split("/"))
        todo = todo[k::n]
    net, walls = Net(), Walls()
    lamp = P.load("objects.pkl")["lamp"]
    lamp = lamp[(lamp["kind"] == 5) & (lamp["deck"] == 0)]
    deck = shared()["decks"]
    own_wires = shapely.STRtree([shapely.buffer(d["outline"], 1.0) for d in deck if d["own"] in OWN_WIRES])
    on_model = lambda xy, tree: np.isin(np.arange(len(xy)), tree.query(shapely.points(xy), predicate="intersects")[0])

    sup = Supports(net)
    net.masts = net.masts.copy()
    net.mast_use, net.masts["height"] = masts_in_use(net, sup)
    loose = sup.loose(net)
    print(f"{len(loose)} loose pieces at the ends of wires left out, {np.hypot(*(net.xy[loose + 1] - net.xy[loose]).T).sum():.0f} m")
    net.last[loose], net.first[loose + 1] = True, True             # the wire is cut there
    segments = np.flatnonzero(~net.last)
    segments = np.column_stack([segments, segments + 1])
    mid = (net.xy[segments[:, 0]] + net.xy[segments[:, 1]]) / 2
    keep = ~(net.on[segments].any(1) & on_model(mid, own_wires))
    segments, mid = segments[keep], mid[keep]
    # ends that hang on no other wire
    count = np.bincount(segments.ravel(), minlength=len(net.xy))
    lines = shapely.linestrings(net.xy[segments])
    tree = shapely.STRtree(lines)
    ends = [(c, a + b - c) for a, b in segments for c in (a, b) if count[c] == 1 and len(tree.query(shapely.Point(net.xy[c]), predicate="dwithin", distance=0.25)) == 1]
    ends = np.array(ends)
    # bridges above the wires: one look every 4 m
    count = np.maximum((np.hypot(*(net.xy[segments[:, 0]] - net.xy[segments[:, 1]]).T) / 4).astype(int), 1)
    which = np.repeat(np.arange(len(segments)), count)
    share = np.concatenate([(np.arange(c) + 0.5) / c for c in count])
    q = net.xy[segments[which, 0]] * (1 - share)[:, None] + net.xy[segments[which, 1]] * share[:, None]
    level = net.y[segments[which, 0]] * (1 - share) + net.y[segments[which, 1]] * share
    above = net.altitudes(q)[:, 1:]
    above[~(above > (level - np.array([WIRE[k][0] for k in net.kinds])[net.kind[segments[which, 0]]] + OVERHEAD)[:, None])] = np.inf
    above = above.min(1)
    inner = net.press_down(segments, which, share, level, np.maximum(above - UNDER_BRIDGE, np.minimum(level - DEEPEST, above - BURIED)))

    centre = lambda x: np.column_stack([(x["e0"] + x["e1"]) / 2, (x["n0"] + x["n1"]) / 2])
    region = lambda xy: np.column_stack(P.region_of(xy[:, 0], xy[:, 1]))
    at = {"segment": region(mid), "wire": region(sup.middle), "arm": region(centre(sup.arms)), "beam": region(centre(sup.beams)), "lamp": region(np.column_stack([lamp["e"], lamp["n"]])),
          "end": region(net.xy[ends[:, 0]]), "bend": region(np.array([q for q, _ in net.bends])), "frog": region(np.array([q for q, _ in net.frogs]))}
    out, total, lost, free = P.part_dir("wires"), 0, 0, 0
    for x, y in todo:
        here = {k: np.flatnonzero((v == (x, y)).all(1)) for k, v in at.items()}
        r = Region(net, walls, x, y)
        for k in here["segment"]:
            r.contact(*segments[k], inner.get(k, []))
        for k in here["wire"]:
            lost += not r.span(*sup.wires[k])
        for k in here["arm"]:
            a = sup.arms[k]
            lost += not r.arm(net.kinds[a["kind"]], np.array([a["e0"], a["n0"]]), np.array([a["e1"], a["n1"]]), a["h0"])
        for k in here["beam"]:
            b = sup.beams[k]
            lost += not r.portal(np.array([b["e0"], b["n0"]]), np.array([b["e1"], b["n1"]]), sup.hang[k])
        for k in here["end"]:
            free += not r.end(*ends[k])
        for k in here["lamp"]:
            r.lamp(float(lamp["e"][k]), float(lamp["n"][k]), lamp["a"][k].astype(float), lamp["b"][k].astype(float))
        for k in here["bend"]:
            r.bend(*net.bends[k])
        for k in here["frog"]:
            q, t = net.frogs[k]
            h = net.altitude(q) + 0.02
            r.add("clamp", (*(q - t * 0.45), h), (*(q + t * 0.45), h))
        if len(here["segment"]):
            r.crossings(segments[here["segment"]])
        ww, tiles = r.table(x, y)
        np.savez(out / f"r_{x}_{y}.npz", ww=ww, tiles=np.array(tiles, np.int32))
        total += len(ww)
        print(f"wires {x},{y}: {len(ww)}", flush=True)
    print(f"wires: {total} pieces in {len(todo)} regions; {lost} supports without a wire near them left out; {len(ends)} ends of wires in the city, {free} of those here with nothing to pull them")


if __name__ == "__main__":
    main()
