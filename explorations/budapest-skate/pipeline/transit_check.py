"""Checks of transit.pkl against sources that the pipeline does not use, and of the browser decoder against Reader.

The JavaScript that the browser needs stands in docs/sources/transit.md. This file takes it from there and runs it in node,
so the text in the documentation is the text that was tested.
"""
import json
import pickle
import re
import subprocess
from collections import Counter, defaultdict

import numpy as np
import shapely

import transit_gtfs
import transit_osm
import transit_pack
import transit_paths
import transit_road
import transit_vehicles
from common import REPO, to_local
from transit_base import BUILD, CACHE, MODE_BUS, MODE_COG, MODE_HEV, MODE_TRAM, MODE_TROLLEY, arc_length, point_at, project
from transit_rails import rail_kind
from transit_web import HU_WIKI, api

DOC = REPO / "docs" / "sources" / "transit.md"
NODE = "/opt/node22/bin/node"
PUBLISHED_NETWORK = 149.0     # km, hu.wikipedia "Budapest villamosvonal-hálózata" 29623846; shared track counted once
PUBLISHED_LINES = {("60", MODE_COG): 3.7, ("H7", MODE_HEV): 6.7, ("Gyermekvasút", "children"): 11.2}  # km
CLOCKS = ("08:00", "14:00", "23:30")
MAX_BYTES = 1.5e6             # before compression
PARALLEL = 14.0               # metres to each side in which another track belongs to the same street
SAMPLE = 5.0                  # metres between the points at which the direction of a bus is compared with the map
REACH_ROAD = 7.0              # metres; a bus at the kerb is so far from the line on the map
MAX_HALT = 1.5                # metres in the second before a stop or after a start; braking at 1.3 m/s2 needs 0.65 m
EDGE = 60.0                   # metres from the border of the drawn area in which lines may be cut
MAX_MISSING = 0.006           # share of the departures; lines 114, 168E and H8 leave the drawn area and come back
NEAR_CUT = 100.0              # metres; a stop so near to the end of the drawn part belongs to it
SQUARE = 170.0                # metres; the article gives the middle of a square, the stop may lie at its edge
KNOWN = {  # Hungarian Wikipedia article with coordinates -> name of the stop in the timetable
    "Oktogon": "Oktogon", "Blaha Lujza tér": "Blaha Lujza tér", "Nyugati tér": "Nyugati pályaudvar", "Széll Kálmán tér": "Széll Kálmán tér",
    "Móricz Zsigmond körtér": "Móricz Zsigmond körtér", "Kálvin tér": "Kálvin tér", "Fővám tér": "Fővám tér",
    "Jászai Mari tér": "Jászai Mari tér", "Boráros tér": "Boráros tér", "Örs vezér tere": "Örs vezér tere", "Batthyány tér": "Batthyány tér",
    "Szent Gellért tér": "Szent Gellért tér", "Bosnyák tér": "Bosnyák tér", "Orczy tér": "Orczy tér", "Clark Ádám tér": "Clark Ádám tér",
    "Döbrentei tér": "Döbrentei tér", "Szentlélek tér": "Szentlélek tér", "Flórián tér": "Flórián tér", "Vigadó tér": "Vigadó tér",
    "Mester utca (Budapest)": "Mester utca", "Hősök tere (Budapest)": "Hősök tere", "Baross tér (Budapest)": "Keleti pályaudvar",
    "Lehel tér": "Lehel tér", "Kossuth Lajos tér (Budapest)": "Kossuth Lajos tér", "Astoria (Budapest)": "Astoria",
    "Erzsébet híd": None, "Farkasréti temető": "Farkasréti temető", "Széchenyi-hegy": "Széchenyi-hegy", "Hűvösvölgy": "Hűvösvölgy",
}

HARNESS = r"""
const fs = require("fs"), h = JSON.parse(fs.readFileSync(process.argv[2])), b = fs.readFileSync(process.argv[3]);
const T = new Transit(h, b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), out = {};
const ask = JSON.parse(fs.readFileSync(process.argv[4]));
out.same = ask.map(t => T.vehicles(t).map(v => [v.chain, v.front, v.path, v.trip ? 1 : 0, v.stands ? 1 : 0]));
let t0 = process.cpuUsage(); for (let t = 28800; t < 28900; t += 0.5) T.vehicles(t); out.ms = process.cpuUsage(t0).user / 1000 / 200;  // time of the processor, not of the clock
// continuity: the middle of every vehicle, second by second. halt: the longest way in the second before a stop or after a start
out.jumps = []; out.speed = {}; out.halt = [0]; let old = new Map();
for (const [from, to] of [[27000, 27900], [46800, 47400], [79200, 79800]]) { old.clear(); for (let t = from; t < to; t++) {
  const now = new Map();
  for (const v of T.vehicles(t)) { const L = h.types[v.type].length, p = T.at(v.path, v.front - L / 2), line = h.lines[v.line];
    now.set(v.chain, [p.x, p.y, v.path, v.stands, old.has(v.chain)]); const o = old.get(v.chain); if (!o) continue;
    const d = Math.hypot(p.x - o[0], p.y - o[1]);
    if (o[4] && o[2] === v.path && o[3] !== v.stands && d > out.halt[0]) out.halt = [d, line.mode, line.ref, t];  // o[4]: it does not come in just now
    if (d > (o[2] === v.path ? 23 : 3)) out.jumps.push([line.mode, line.ref, +d.toFixed(1), t, o[2] === v.path ? "same leg" : "change of leg"]);
    else if (o[2] === v.path) { const s = out.speed[line.mode] ??= [0, 0, 0, ""]; s[0]++; if (d > 0.05) { s[1]++; if (d * 3.6 > s[2]) { s[2] = d * 3.6; s[3] = line.ref; } } } }
  old = now; } }
// vehicles that stand or drive inside each other (not on bridges and in tunnels, where one may pass above the other)
out.moments = 0; out.inside = [];
for (let t = 6 * 3600; t < 24 * 3600; t += 600) { const grid = new Map(), seen = new Set();
  for (const v of T.vehicles(t)) { out.moments++; const L = h.types[v.type].length;
    for (let q = 0.8; q < L; q += 2.5) { const p = T.at(v.path, v.front - q); if (T.level(v.path, v.front - q)) continue;
      const cx = Math.floor(p.x / 2), cy = Math.floor(p.y / 2);
      for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const o of grid.get((cx + i) + "," + (cy + j)) || []) {
        if (o.v === v || Math.hypot(o.x - p.x, o.y - p.y) > 1.5) continue; const key = o.v.chain + "," + v.chain; if (seen.has(key)) continue; seen.add(key);
        out.inside.push([h.lines[o.v.line].mode, h.lines[v.line].mode, h.lines[o.v.line].ref, h.lines[v.line].ref, o.v.stands && v.stands ? "both stand" : "moving", Math.round(p.x), Math.round(p.y), t]); }
      const k = cx + "," + cy; if (!grid.has(k)) grid.set(k, []); grid.get(k).push({v, x: p.x, y: p.y}); } } }
console.log(JSON.stringify(out));
"""


def browser(data, clocks):
    """Runs the decoder from the documentation in node: its answers at the given seconds, speed, jumps and overlaps."""
    code = re.search(r"```js\n(.*?)```", DOC.read_text(encoding="utf8"), re.S).group(1)
    folder = CACHE / "node"
    folder.mkdir(exist_ok=True)
    (folder / "test.js").write_text(code + HARNESS, encoding="utf8")
    (folder / "header.json").write_text(json.dumps(data["header"], ensure_ascii=False, default=float), encoding="utf8")
    (folder / "body.bin").write_bytes(data["body"])
    (folder / "ask.json").write_text(json.dumps([int(c) for c in clocks]))
    r = subprocess.run([NODE, "test.js", "header.json", "body.bin", "ask.json"], cwd=folder, capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise RuntimeError(r.stderr[-2000:])
    return json.loads(r.stdout)


def network_length():
    """Kilometres of tram route on the map, in all of Budapest: parallel tracks of one street count once."""
    lines = [shapely.LineString(w["xy"]) for w in transit_osm.rails()["ways"].values()
             if rail_kind(w["tags"]) == "tram" and w["tags"].get("railway") == "tram" and "service" not in w["tags"]]
    tree = shapely.STRtree(lines)
    total = 0.0
    for k, line in enumerate(lines):
        n = max(1, int(line.length / 10))
        at = (np.arange(n) + 0.5) * line.length / n
        p = shapely.get_coordinates(shapely.line_interpolate_point(line, at))
        a = shapely.get_coordinates(shapely.line_interpolate_point(line, np.maximum(at - 1, 0)))
        b = shapely.get_coordinates(shapely.line_interpolate_point(line, np.minimum(at + 1, line.length)))
        t = (b - a) / np.maximum(np.hypot(*(b - a).T), 1e-9)[:, None]
        nrm = np.column_stack((-t[:, 1], t[:, 0]))
        cuts = shapely.linestrings(np.stack((p - nrm * PARALLEL, p + nrm * PARALLEL), 1))
        i, j = tree.query(cuts, "intersects")
        other = j != k
        i, j = i[other], j[other]
        # only tracks that run in the same line count, not those that cross
        d = np.array([_direction(lines[q], p[c]) for c, q in zip(i, j)]).reshape(-1, 2)
        same = np.abs((d * t[i]).sum(1)) > 0.9
        beside = np.bincount(i[same], minlength=n)
        total += (line.length / n / (1 + beside)).sum()
    return total / 1000


def _direction(line, p):
    xy = shapely.get_coordinates(line)
    s = arc_length(xy)
    q = float(project(xy, s, p)[0][0])
    a, b = point_at(xy, s, [max(q - 1, 0), min(q + 1, s[-1])])
    return (b - a) / max(np.hypot(*(b - a)), 1e-9)


def line_lengths(data):
    """Longest pattern of a line between its first and last stop, in km."""
    out = defaultdict(float)
    for p in data["patterns"]:
        if p["with_passengers"]:
            out[(p["line"], p["mode"])] = max(out[(p["line"], p["mode"])], (p["points"][-1] - p["points"][0]) / 1000)
    return out


def on_routes():
    """Share of the length of the rail lines that lies on their route in OSM: (any direction, the same direction, worst lines).

    The matching does not use these routes for trams. For the HEV lines it does.
    """
    osm, data = transit_osm.rails(), transit_paths.load()
    routes = defaultdict(list)
    for r in osm["routes"]:
        ways = [i for kind, i, role in r["members"] if kind == "w" and "platform" not in role and i in osm["ways"]]
        if len(ways) > 1 and r["tags"]["route"] not in ("bus", "trolleybus", "subway"):
            routes[r["tags"].get("ref")].append(ways)
    longest = {}
    for p in data["patterns"]:
        key = p["ref"], p["dir"]
        if p["mode"] in (MODE_TRAM, MODE_COG, MODE_HEV):
            if key not in longest or np.ptp(p["front"]) > np.ptp(longest[key]["front"]):
                longest[key] = p
    total, worst = np.zeros(3), []
    for (ref, direction), p in longest.items():
        path, a, b = data["paths"][p["path"]], p["front"][0], p["front"][-1]
        start, end = point_at(path["xy"], path["s"], [a, b])
        same = set()
        for ways in routes[ref]:
            first, last = (osm["ways"][i]["xy"].mean(0) for i in (ways[0], ways[-1]))
            if (last - first) @ (end - start) > 0:
                same.update(ways)
        every = {i for ways in routes[ref] for i in ways}
        length = np.zeros(3)
        for x, y, way in path["ways"]:
            length += max(min(y, b) - max(x, a), 0.0) * np.array([1, way in every, way in same])
        total += length
        worst.append((round(length[2] / length[0], 2), ref, direction))
    return total[1] / total[0], total[2] / total[0], sorted(worst)[:5]


def lost_ends():
    """Trips per day that miss their first or last stop although it lies in the drawn area: (by mistake, for a good reason).

    A good reason: the line leaves the area and comes back. We draw only its longest part, so its other end is far away.
    """
    g, region = transit_gtfs.load(), transit_paths.area()
    full = {(p["id"], p["route"]): p for p in g["patterns"]}
    mistakes, returns = Counter(), Counter()
    for p in transit_paths.load()["patterns"]:
        whole = full[(p["id"], p["route"])]
        for k, beyond in ((0, p["clip"][0] - p["dist"][0]), (-1, p["dist"][-1] - p["clip"][1])):
            stop = g["stops"][whole["stops"][k]]
            if p["stops"][k] != whole["stops"][k] and region.contains(shapely.Point(stop["e"], stop["n"])):
                (returns if beyond > NEAR_CUT else mistakes)[(p["ref"], stop["name"])] += len(whole["trips"])
    return mistakes, returns


def departures(data, reader, inside):
    """Every departure in the browser data against the timetable: (differences in s, {line: missing}, {line: too many}).

    This looks at the two ends of the whole pipeline only. It counts the stops in the drawn area; at the last stop the arrival.
    """
    g = transit_gtfs.load()
    drawn = {(p["mode"], p["line"]) for p in data["patterns"]}
    plan, ours = defaultdict(list), defaultdict(list)
    for p in g["patterns"]:
        r = g["routes"][p["route"]]
        if (r["mode"], r["ref"]) in drawn:
            for *_, arrive, depart in p["trips"]:
                for k, stop in enumerate(p["stops"]):
                    if stop in inside:
                        plan[(r["mode"], r["ref"], stop)].append(int(arrive[k] if k == len(p["stops"]) - 1 else depart[k]))
    a, u = reader.a, reader.h["units"]
    for leg, profile in enumerate(a["leg_profile"]):
        pattern = a["profile_pattern"][profile]
        p = data["patterns"][pattern]
        if p["with_passengers"] and p["mode"] in (MODE_TRAM, MODE_COG, MODE_HEV, MODE_TROLLEY, MODE_BUS):
            x, n = int(a["profile_first"][profile]), len(p["points"]) - 1
            run, dwell = a["run"][x:x + n].astype(int), a["dwell"][x:x + n].astype(int) * u["dwell"]
            t = int(a["leg_start"][leg]) * u["start"] + np.concatenate(([0], np.cumsum(run + dwell)))
            t[-1] -= dwell[-1]
            for stop, when in zip(p["stops"], t):
                if stop in inside:
                    ours[(p["mode"], p["line"], stop)].append(int(when))
    diff, missing, extra = [], Counter(), Counter()
    for key in plan.keys() | ours.keys():
        x, y = np.sort(plan[key]), np.sort(ours[key])
        if len(x) == len(y):
            diff.append(y - x)
        else:
            (missing if len(x) > len(y) else extra)[key[1]] += abs(len(x) - len(y))
    return np.concatenate(diff), dict(missing), dict(extra)


def known_stops(data):
    """Distance from squares and stations with coordinates in Wikipedia to the nearest stop of that name on our lines."""
    titles = [t for t, stop in KNOWN.items() if stop]
    found = {}
    for k in range(0, len(titles), 25):
        q = api(HU_WIKI, action="query", prop="coordinates", titles="|".join(titles[k:k + 25]), redirects="1", colimit="50")["query"]
        back = {x["to"]: x["from"] for key in ("normalized", "redirects") for x in q.get(key, [])}
        for page in q["pages"]:
            title = page["title"]
            title = back.get(title, title)
            if page.get("coordinates") and title in KNOWN:
                found[title] = to_local(page["coordinates"][0]["lon"], page["coordinates"][0]["lat"])
    rows = []
    for title, (e, n) in found.items():
        best = None
        for p in data["patterns"]:
            for d, stop in zip(p["points"], p["stops"]):
                if stop is not None and data["stops"][stop]["name"].startswith(KNOWN[title]):
                    path = data["paths"][p["path"]]
                    x = point_at(path["xy"], path["s"], [d])[0]
                    r = float(np.hypot(x[0] - e, x[1] - n))
                    if best is None or r < best:
                        best = r
        rows.append((title, best))
    return rows


def vanishing(data, reader):
    """Trips per day on which a vehicle appears or vanishes while it drives: (within EDGE of the border of the area, elsewhere)."""
    border, a = transit_paths.area().boundary, reader.a
    trips = np.bincount(a["profile_pattern"][a["leg_profile"]], minlength=len(data["patterns"]))
    at_border, elsewhere = 0, Counter()
    for p, flags, n in zip(data["patterns"], a["pattern_flags"], trips):
        path = data["paths"][p["path"]]
        for flag, q in ((transit_pack.FLAG_ENTERS, p["points"][0]), (transit_pack.FLAG_LEAVES, p["points"][-1])):
            if flags & flag:
                if border.distance(shapely.Point(point_at(path["xy"], path["s"], [q])[0])) < EDGE:
                    at_border += int(n)
                else:
                    elsewhere[(p["mode"], p["line"])] += int(n)
    return at_border, elsewhere


def against_traffic(data, reader):
    """Kilometres that buses drive in a day, how many of them against a one-way street, and where: [(km, line, trip?, e, n)].

    Compares points on the finished paths with the streets of the raw map. A point counts only if no street within REACH_ROAD
    metres that runs along the path may be driven in this direction.
    """
    line, legal = [], []
    for way in transit_osm.roads().values():
        xy = way["xy"]
        line.append(np.column_stack((xy[:-1], xy[1:])))
        legal.append(np.tile([not transit_road.wrong_way(way["tags"], True), not transit_road.wrong_way(way["tags"], False)], (len(xy) - 1, 1)))
    line, legal = np.concatenate(line), np.concatenate(legal)
    tree = shapely.STRtree(shapely.linestrings(line.reshape(-1, 2, 2)))
    axis = line[:, 2:] - line[:, :2]
    axis /= np.maximum(np.hypot(*axis.T), 1e-9)[:, None]
    a = reader.a
    legs = np.bincount(a["profile_pattern"][a["leg_profile"]], minlength=len(data["patterns"]))
    total, wrong, places = 0.0, 0.0, []
    for p, n in zip(data["patterns"], legs):
        path = data["paths"][p["path"]]
        q = np.arange(p["points"][0], p["points"][-1], SAMPLE)
        if path["kind"] != "road" or not n or not len(q):
            continue
        at = point_at(path["xy"], path["s"], q)
        u = point_at(path["xy"], path["s"], np.minimum(q + 1.0, path["s"][-1])) - point_at(path["xy"], path["s"], np.maximum(q - 1.0, 0.0))
        u /= np.maximum(np.hypot(*u.T), 1e-9)[:, None]
        i, k = tree.query(shapely.points(at), predicate="dwithin", distance=REACH_ROAD)
        cos = (u[i] * axis[k]).sum(1)
        along = np.abs(cos) > 0.8
        fine = along & np.where(cos > 0, legal[k, 0], legal[k, 1])
        bad = np.bincount(i[along], minlength=len(q)).astype(bool) & ~np.bincount(i[fine], minlength=len(q)).astype(bool)
        total += len(q) * SAMPLE * n / 1000
        wrong += bad.sum() * SAMPLE * n / 1000
        if bad.sum() >= 2:
            places.append((round(float(bad.sum() * SAMPLE * n / 1000), 2), p["line"], p["with_passengers"], *at[bad][0].round().tolist()))
    return total, wrong, sorted(places, reverse=True)


def in_area():
    """Stop ids of the timetable that lie in the drawn area."""
    region = transit_paths.area()
    shapely.prepare(region)
    return {i for i, s in transit_gtfs.load()["stops"].items() if region.contains(shapely.Point(s["e"], s["n"]))}


def in_timetable(clock, data, inside):
    """Vehicles that are on a trip between two stops in the drawn area, from the timetable alone: by mode, for our lines."""
    g = transit_gtfs.load()
    ours = {(p["mode"], p["line"]) for p in data["patterns"]}
    c = Counter()
    for p in g["patterns"]:
        r = g["routes"][p["route"]]
        at = [k for k, stop in enumerate(p["stops"]) if stop in inside]
        if (r["mode"], r["ref"]) in ours and at:
            for *_, arrive, depart in p["trips"]:
                c[r["mode"]] += any(depart[at[0]] <= x < arrive[at[-1]] for x in (clock, clock + 86400))
    return c


def main():
    with open(BUILD / "transit.pkl", "rb") as f:
        data = pickle.load(f)
    text = json.dumps(data["header"], ensure_ascii=False, separators=(",", ":"), default=float).encode()
    size = len(text) + len(data["body"])
    print(f"  browser data: {size / 1e6:.3f} MB")
    assert size < MAX_BYTES, "too large for the browser"

    reader = transit_pack.Reader(data["header"], data["body"])
    clocks = [int(c[:2]) * 3600 + int(c[3:]) * 60 for c in CLOCKS] + [0, 1800, 86400]
    js = browser(data, clocks)
    worst = 0.0
    for clock, rows in zip(clocks, js["same"]):
        ours = sorted(reader.vehicles(clock), key=lambda v: v[0])
        rows.sort(key=lambda r: r[0])
        assert [r[0] for r in rows] == [v[0] for v in ours], f"other vehicles in the browser at {clock}"
        assert [r[2] for r in rows] == [v[4] for v in ours]
        worst = max([worst] + [abs(r[1] - v[3]) for r, v in zip(rows, ours)])
    print(f"  browser decoder: same vehicles as Reader, largest difference {worst * 1000:.1f} mm, {js['ms']:.2f} ms for all vehicles once")
    assert worst < 0.02

    at_border, elsewhere = vanishing(data, reader)
    print(f"  vehicles appear or vanish while driving: {at_border} times at the border of the drawn area, elsewhere {dict(elsewhere)}")
    assert not elsewhere
    inside = in_area()
    diff, missing, extra = departures(data, reader, inside)
    low, mid, high = np.percentile(diff, [1, 50, 99])
    print(f"  departures in the browser data: {len(diff)} compared with the timetable, {mid:.0f} s after the printed minute "
          f"(1 % before {low:.0f}, 99 % before {high:.0f}, all {diff.min()} to {diff.max()}); missing {missing}, too many {extra}")
    assert not extra and sum(missing.values()) < MAX_MISSING * len(diff)

    for name, clock in zip(CLOCKS, clocks):
        v = reader.vehicles(clock)
        seen, trip = Counter(x[2]["mode"] for x in v), Counter(x[2]["mode"] for x in v if x[5])
        plan = in_timetable(clock, data, inside)
        print(f"  {name}: " + ", ".join(f"{m} {seen[m]} seen, {trip[m]} on a trip (timetable {plan[m]})" for m in sorted(seen)))
        out = Counter()
        for x in v:
            stock, cars = transit_vehicles.STOCK.get(x[1], (x[1], 1))
            out[(stock, transit_vehicles.TYPES[x[1]]["fleet"])] += cars
        over = {stock: f"{n} of {fleet}" for (stock, fleet), n in out.items() if fleet and n > fleet}
        print(f"    fleet: {sum(1 for _, fleet in out if fleet)} types within the number owned" if not over else f"    too many out: {over}")
        assert abs(trip[MODE_TRAM] - plan[MODE_TRAM]) < 0.15 * plan[MODE_TRAM]
        assert abs(trip[MODE_TROLLEY] - plan[MODE_TROLLEY]) < 0.2 * plan[MODE_TROLLEY]
    jumps = Counter((j[0], j[4]) for j in js["jumps"])
    print(f"  jumps in 35 minutes: {dict(jumps)}, largest {sorted(js['jumps'], key=lambda j: -j[2])[:4]}")
    print(f"  longest way in the second before a stop or after a start: {js['halt'][0]:.2f} m (line {js['halt'][2]})")
    assert js["halt"][0] < MAX_HALT
    print("  " + ", ".join(f"{m}: stands {1 - v[1] / v[0]:.0%} of the time, at most {v[2]:.0f} km/h (line {v[3]})" for m, v in js["speed"].items()))
    inside = Counter((*sorted(x[:2]), x[4]) for x in js["inside"])
    print(f"  vehicles inside each other: {len(js['inside'])} pairs in {js['moments']} vehicle moments: {dict(inside)}")

    km = network_length()
    print(f"  tram network: {km:.1f} km of route on the map, published {PUBLISHED_NETWORK}")
    assert abs(km / PUBLISHED_NETWORK - 1) < 0.05
    ours = line_lengths(data)
    for (line, mode), published in PUBLISHED_LINES.items():
        have = max([v for (ref, m), v in ours.items() if m == mode and ref.startswith(line)], default=0.0)
        print(f"  line {line}: {have:.2f} km, published {published}")
        assert abs(have / published - 1) < 0.05, line
    mistakes, returns = lost_ends()
    print(f"  trips that miss a terminus inside the drawn area: {sum(mistakes.values())} {dict(mistakes)}, "
          f"and {sum(returns.values())} of lines that leave the area and return: {dict(returns)}")
    assert not mistakes
    line, direction, worst = on_routes()
    print(f"  rail lines on their route in OSM: {line:.1%} of the length, {direction:.1%} in the same direction, worst {worst}")
    assert direction > 0.97
    total, wrong, places = against_traffic(data, reader)
    print(f"  buses and trolleybuses: {total:.0f} km a day, {wrong:.1f} km against a one-way street, most at {places[:3]}")
    assert wrong < 0.001 * total
    rows = known_stops(data)
    print("  known places: " + ", ".join(f"{t} {'no stop' if d is None else f'{d:.0f} m'}" for t, d in rows))
    near = [d for _, d in rows if d is not None]
    assert len(near) >= 20 and np.mean(np.array(near) < SQUARE) > 0.9
    return js


if __name__ == "__main__":
    main()
