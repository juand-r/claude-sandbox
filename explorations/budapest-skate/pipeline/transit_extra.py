"""What the BKK timetable does not tell: the funicular, the Children's Railway, metro stations with their entrances, and
suburban trains that stand at the platforms of the main-line stations."""
import zlib
from collections import defaultdict

import numpy as np
import osmium
import shapely
from osmium.filter import KeyFilter

import transit_gtfs
import transit_net
import transit_osm
import transit_vehicles
from common import OSM, core, to_local
from transit_base import MODE_CHILDREN, MODE_FUNICULAR, arc_length, cached, point_at, project
from transit_match import Matcher
from transit_paths import TOL_RAIL, _simple_edge

# ---------------------------------------------------------------- timetables

# Timetable CTSt2 of the Children's Railway, valid on Wednesday 13 January 2027.
# Source: https://gyermekvasut.hu/menetrend/ctst2/ read on 23 December 2026.
CHILDREN_UP = ["Hűvösvölgy", "Hárshegy", "Szépjuhászné", "Jánoshegy", "Virágvölgy", "Csillebérc", "Normafa", "Széchenyihegy"]
CHILDREN_TRAINS = {
    147: "9:10 9:18 9:25 9:33 9:40 9:45 9:48 9:51", 247: "10:00 10:08 10:15 10:25 10:31 10:35 10:38 10:41",
    145: "11:00 11:08 11:15 11:25 11:32 11:37 11:40 11:43", 245: "12:05 12:13 12:20 12:30 12:36 12:40 12:43 12:46",
    143: "13:20 13:30 13:37 13:45 13:51 13:55 13:58 14:01", 243: "14:10 14:18 14:25 14:35 14:41 14:45 14:48 14:51",
    141: "15:15 15:23 15:30 15:40 15:46 15:50 15:53 15:56",
    142: "10:05 10:08 10:12 10:17 10:26 10:33 10:39 10:47", 242: "11:00 11:03 11:06 11:10 11:24 11:31 11:37 11:45",
    144: "12:05 12:08 12:12 12:17 12:29 12:36 12:42 12:50", 244: "12:58 13:01 13:04 13:09 13:16 13:23 13:31 13:39",
    146: "14:10 14:13 14:17 14:22 14:34 14:41 14:47 14:55", 246: "15:15 15:18 15:22 15:27 15:39 15:46 15:52 16:00",
    148: "16:15 16:18 16:21 16:25 16:39 16:46 16:52 17:00",
}  # odd numbers run up from Hűvösvölgy; the first digit names the set of cars

# The funicular runs from 8 to 22 h (OSM way 983734960 and hu.wikipedia "Budavári sikló"), a ride takes 95 s and there is one
# every 10 minutes (OSM relations 16111079-16111082). The two cars hang on one cable, so they always run together.
FUNICULAR_HOURS = (8 * 3600, 22 * 3600)
FUNICULAR_INTERVAL = 600
FUNICULAR_RIDE = 95
FUNICULAR_STOPS = ("Clark Ádám tér", "Szent György tér")
CAR_TO_BUFFER = 1.0      # metres between a standing funicular car and the end of its track

SAME_TRACK_COST = 0.6    # makes trains in the two directions use different tracks in the passing stations
CHILDREN_REF, FUNICULAR_REF = "Gyermekvasút", "Sikló"


def _seconds(text):
    h, m = text.split(":")
    return int(h) * 3600 + int(m) * 60


def _line(net, kinds, extra):
    return Matcher(net, lambda i, f: net["tags"][net["edges"][i]["spans"][0][0]]["railway"] in kinds, radius=5.0, sigma=1.0,
                   beta=4.0, extra_cost=extra)


def _path(net, edges):
    """A path in the form of transit_paths.py from a list of directed edges."""
    xy = Matcher.polyline(_Oriented(net), edges)
    ways, s0 = [], 0.0
    for e, f in edges:
        length = arc_length(_simple_edge(net["edges"][e]["xy"], TOL_RAIL))[-1]
        for way, a, b, _ in net["edges"][e]["spans"]:
            ways.append((s0 + (a if f else length - b), s0 + (b if f else length - a), way))
        s0 += length
    return dict(kind="rail", edges=list(edges), xy=xy, s=arc_length(xy), ways=sorted(ways))


class _Oriented:
    def __init__(self, net):
        self.net = net

    def oriented(self, k):
        xy = _simple_edge(self.net["edges"][k[0]]["xy"], TOL_RAIL)
        return xy if k[1] else xy[::-1]


def _pattern(pid, mode, ref, direction, head, path, stops, front, length):
    front = np.asarray(front, float)
    return dict(id=pid, route=ref, mode=mode, ref=ref, dir=direction, head=head, path=path, stops=stops, first=0, pole_s=front,
                pole_off=np.zeros(len(front)), front=front, side=np.ones(len(front), np.int8), platform=[None] * len(front),
                length=length, enters=False, leaves=False, clip_s=(0.0, float(front[-1])), dist=front, clip=(0.0, front[-1]))


def _children(net, osm, data, stops):
    """Paths, patterns and trips of the Children's Railway."""
    named = defaultdict(list)
    for n in osm["nodes"].values():
        if n["tags"].get("railway") == "stop" and n["tags"].get("name") in CHILDREN_UP:
            named[n["tags"]["name"]].append(n["xy"])
    length = transit_vehicles.TYPES["children"]["length"]
    trips, used = defaultdict(list), set()
    for direction, names in enumerate((CHILDREN_UP, CHILDREN_UP[::-1])):
        m = _line(net, {"narrow_gauge"}, lambda i, f: SAME_TRACK_COST if (i, not f) in used else 0.0)
        ends = [m._candidates(named[name][0])[:2] for name in (names[0], names[-1])]
        best = None
        for start, _, _ in ends[0]:
            for goal, _, _ in ends[1]:
                hit = m._routes(start, 14000.0).get(goal)
                if hit and (best is None or hit[0] < best[0]):
                    best = hit[0], [start, *hit[2], goal]
        edges, _ = m.extend(best[1], 2 * length, at_end=True)
        edges, _ = m.extend(edges, 2 * length, at_end=False)
        used.update(edges)
        path = _path(net, edges)
        front, here = [], length + 1.0
        for k, name in enumerate(names):
            found = []
            for p in named[name]:
                along, off = project(path["xy"], path["s"], p)
                if abs(off[0]) < 1.0:
                    found.append(float(along[0]))
            if not found:
                raise ValueError(f"Children's Railway: no stop {name} on the path of direction {direction}")
            front.append(max(here, min(max(found) + length / 4, path["s"][-1] - 2.0)))
            here = front[-1] + 100.0
            sid = f"GYV{direction}{k}"
            e, n = point_at(path["xy"], path["s"], [front[-1]])[0]
            stops[sid] = dict(name=name, e=float(e), n=float(n), code=None, kind=0, parent=None)
        data["paths"].append(path)
        pid = f"GYV{direction}"
        data["patterns"].append(_pattern(pid, MODE_CHILDREN, CHILDREN_REF, direction, names[-1], len(data["paths"]) - 1,
                                         [f"GYV{direction}{k}" for k in range(len(names))], front, length))
        for number, text in CHILDREN_TRAINS.items():
            if number % 2 == 1 - direction:
                t = np.array([_seconds(x) for x in text.split()])
                trips[pid].append((int(t[0]), f"gyv_{number}", f"GYV{number // 100}_0", False, t, t))
    return trips


def _funicular(net, data, stops):
    """Two cars on two tracks, hauled by one cable."""
    length = transit_vehicles.TYPES["siklo"]["length"]
    edges = [i for i, e in enumerate(net["edges"]) if net["tags"][e["spans"][0][0]]["railway"] == "funicular"]
    ends = defaultdict(list)
    for i in edges:
        for k in (0, -1):
            ends[tuple(np.round(net["edges"][i]["xy"][k], 1))].append((i, k == 0))
    trips = defaultdict(list)
    bottom = sorted((p for p, v in ends.items() if len(v) == 1), key=lambda p: -p[0])[:2]  # the lower ends lie further east
    for car, p in enumerate(sorted(bottom, key=lambda p: -p[1])):
        chain = [ends[p][0]]
        while True:
            e, f = chain[-1]
            far = tuple(np.round(net["edges"][e]["xy"][-1 if f else 0], 1))
            onward = [k for k in ends[far] if k[0] != e]
            if not onward:
                break
            chain.append(onward[0])
        for direction in (0, 1):  # 0 = up
            path = _path(net, chain if direction == 0 else [(e, not f) for e, f in reversed(chain)])
            data["paths"].append(path)
            pid = f"SIKLO{car}{direction}"
            front = [CAR_TO_BUFFER + length, path["s"][-1] - CAR_TO_BUFFER]
            names = FUNICULAR_STOPS if direction == 0 else FUNICULAR_STOPS[::-1]
            ids = [f"{pid}{k}" for k in (0, 1)]
            for sid, name, q in zip(ids, names, front):
                e, n = point_at(path["xy"], path["s"], [q])[0]
                stops[sid] = dict(name=name, e=float(e), n=float(n), code=None, kind=0, parent=None)
            data["patterns"].append(_pattern(pid, MODE_FUNICULAR, FUNICULAR_REF, direction, names[-1], len(data["paths"]) - 1,
                                             ids, front, length))
            rides = np.arange(FUNICULAR_HOURS[0], FUNICULAR_HOURS[1] + 1, FUNICULAR_INTERVAL)
            for k, t in enumerate(rides):
                if (k + car) % 2 == direction:
                    at = np.array([t, t + FUNICULAR_RIDE])
                    # The same trip name for both cars gives both the same second of departure.
                    trips[pid].append((int(t), f"siklo_{t}", f"SIKLO{car}_0", False, at, at))
    return trips


def special_lines(data):
    """Adds paths and patterns to the result of transit_paths.py. Returns {pattern id: trips} and the new stops."""
    net, osm = transit_net.rail_network(), transit_osm.rails()
    stops = {}
    trips = {**_children(net, osm, data, stops), **_funicular(net, data, stops)}
    tags = {way: net["tags"][way] for p in data["paths"] if p["kind"] == "rail" for _, _, way in p["ways"]}
    data["way_tags"].update(tags)
    return trips, stops


# ---------------------------------------------------------------- metro

NEAR_STATION = 260.0     # metres between an entrance and the middle of its station


def _stairs():
    """{entrance node: unit vector along the stairs or passage that begins there}."""
    ids = {n["id"] for n in transit_osm.rails()["nodes"].values() if n["tags"].get("railway") == "subway_entrance"}
    out = {}
    for w in osmium.FileProcessor(str(OSM), osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(KeyFilter("highway")):
        if not w.is_way() or w.tags["highway"] not in ("steps", "footway", "corridor", "elevator"):
            continue
        refs = [n.ref for n in w.nodes]
        for end, k in ((0, 1), (len(refs) - 1, -1)):
            node = refs[end]
            if node not in ids or len(refs) < 2:
                continue
            t = w.tags
            below = t.get("tunnel") == "yes" or t.get("layer", "0").startswith("-") or t.get("level", "0").startswith("-")
            incline = t.get("incline")
            goes_down = incline == ("down" if end == 0 else "up")
            score = 2 * (t["highway"] == "steps") + below + 2 * goes_down
            a, b = w.nodes[end], w.nodes[end + k]
            d = np.array(to_local(b.lon, b.lat)) - np.array(to_local(a.lon, a.lat))
            size = np.hypot(*d)
            if size > 0.2 and score > out.get(node, (0, None))[0]:
                out[node] = score, (d / size).tolist()
    return {k: v[1] for k, v in out.items()}


def metro():
    """dict(lines, stations, entrances) of M1 to M4."""
    g = transit_gtfs.load()
    colors, found = {}, defaultdict(lambda: dict(lines=set(), at=[]))
    for m in g["metro"]:
        s = g["stops"][m["stop"]]
        colors[m["ref"]] = m["color"]
        found[s["name"]]["lines"].add(m["ref"])
        found[s["name"]]["at"].append((s["e"], s["n"]))
    stations = [dict(name=name, lines=sorted(v["lines"]), e=float(np.mean(v["at"], 0)[0]), n=float(np.mean(v["at"], 0)[1]))
                for name, v in found.items()]
    at = np.array([(s["e"], s["n"]) for s in stations])
    stairs = cached("metro_stairs", _stairs)
    entrances = []
    for n in transit_osm.rails()["nodes"].values():
        t = n["tags"]
        if t.get("railway") != "subway_entrance":
            continue
        d = np.hypot(*(at - n["xy"]).T)
        k = int(d.argmin())
        if d[k] > NEAR_STATION:
            raise ValueError(f"metro entrance {n['id']} is {d[k]:.0f} m from the nearest station")
        entrances.append(dict(
            id=n["id"], e=float(n["xy"][0]), n=float(n["xy"][1]), station=stations[k]["name"], letter=t.get("ref"),
            lines=t["route_ref"].split(";") if "route_ref" in t else stations[k]["lines"],
            kind="lift" if t.get("highway") == "elevator" or t.get("elevator") == "yes" else "stairs",
            step_free=t.get("wheelchair"), level=t.get("level", "0"), direction=stairs.get(n["id"])))
    return dict(lines=colors, stations=stations, entrances=entrances)


# ---------------------------------------------------------------- trains at the main-line stations

PLATFORM_GAP = 1.0       # metres; from the side of the train to the platform edge
PLATFORM_REACH = 2.6     # metres from the middle of the track into the platform
MIN_PLATFORM = 80.0
SHARE_TERMINUS, SHARE_THROUGH = 0.6, 0.2  # share of platform tracks with a train; an estimate
BUFFER_GAP = 6.0


def standing_trains():
    """Suburban trains at rest beside platforms: [dict(type, xy from rear to front, station)]."""
    net, osm = transit_net.rail_network(), transit_osm.rails()
    middle = core()
    shapely.prepare(middle)
    shapes = []
    for p in osm["platforms"]:
        t = p["tags"]
        if t.get("railway") != "platform" and t.get("train") != "yes":
            continue
        if t.get("tram") == "yes" or t.get("light_rail") == "yes" or t.get("subway") == "yes" or len(p["xy"]) < 2:
            continue
        shapes.append(shapely.Polygon(p["xy"]) if p["area"] and len(p["xy"]) > 3 else shapely.LineString(p["xy"]).buffer(1.5))
    tree = shapely.STRtree(shapes)
    stations = [(n["tags"].get("name"), n["xy"]) for n in osm["nodes"].values()
                if n["tags"].get("railway") in ("station", "halt") and n["tags"].get("name") and n["tags"].get("station") != "subway"]
    where = np.array([xy for _, xy in stations])
    out = []
    for i, e in enumerate(net["edges"]):
        t = net["tags"][e["spans"][0][0]]
        s = arc_length(e["xy"])
        if t["railway"] != "rail" or t.get("service") in ("yard", "spur") or s[-1] < MIN_PLATFORM:
            continue
        q = np.arange(0.0, s[-1], 4.0)
        p = point_at(e["xy"], s, q)
        if not middle.contains(shapely.Point(p[len(p) // 2])):
            continue
        d = np.gradient(p, axis=0)
        n = np.column_stack((-d[:, 1], d[:, 0])) / np.maximum(np.hypot(*d.T), 1e-9)[:, None]
        beside = np.zeros(len(q), bool)
        for side in (1, -1):
            beside[tree.query(shapely.points(p + side * PLATFORM_REACH * n), "intersects")[0]] = True
        marks = np.flatnonzero(np.diff(np.concatenate(([0], beside, [0]))))
        if not len(marks):
            continue
        a, b = max(zip(marks[::2], marks[1::2]), key=lambda r: r[1] - r[0])
        qa, qb = q[a], q[b - 1]
        if qb - qa < MIN_PLATFORM:
            continue
        dead = [k for k in (0, 1) if not net["links"].get((i, k))]
        share = SHARE_TERMINUS if dead else SHARE_THROUGH
        dice = zlib.crc32(f"train{t.get('railway:track_ref', '')}{round(p[a][0])}{round(p[a][1])}".encode()) / 2 ** 32
        if dice > share:
            continue
        fits = [k for k in ("kiss", "flirt") if transit_vehicles.TYPES[k]["length"] < qb - qa + 4.0]
        kind = fits[int(dice / share * 97) % len(fits)] if fits else None
        if kind is None:
            continue
        length = transit_vehicles.TYPES[kind]["length"]
        if dead:
            front = BUFFER_GAP if dead[0] == 0 else s[-1] - BUFFER_GAP
            ends = (front + length, front) if dead[0] == 0 else (front - length, front)
        else:
            ends = ((qa + qb - length) / 2, (qa + qb + length) / 2)
        lo, hi = min(ends), max(ends)
        if lo < 0 or hi > s[-1]:
            continue
        xy = point_at(e["xy"], s, np.concatenate(([lo], s[(s > lo) & (s < hi)], [hi])))
        xy = _simple_edge(xy if ends[0] < ends[1] else xy[::-1], TOL_RAIL)
        k = int(np.hypot(*(where - xy[len(xy) // 2]).T).argmin())
        out.append(dict(type=kind, xy=xy, station=stations[k][0]))
    return out


if __name__ == "__main__":
    m = metro()
    print(len(m["stations"]), "metro stations,", len(m["entrances"]), "entrances,",
          sum(x["direction"] is not None for x in m["entrances"]), "with the direction of the stairs")
    trains = standing_trains()
    count = defaultdict(int)
    for x in trains:
        count[(x["station"], x["type"])] += 1
    print(len(trains), "standing trains", dict(count))
