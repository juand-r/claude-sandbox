"""The day of every vehicle: its trips in order, how it turns round between them, and its type.

The timetable names the vehicle block of each trip, so the trips of one vehicle are known. (The HEV has no blocks: there
the train that came in first leaves first.) Between two trips the vehicle does one of these:
  - it leaves from where it stopped, with front and rear exchanged (most tram termini), or straight on,
  - it moves to the other platform: over the switches with a change of direction, round a loop, or round the block (buses).
    Such a movement is stored like a trip without passengers,
  - it leaves the picture, when the break is long or the next trip starts far away.
"""
import zlib
from collections import Counter, defaultdict

import numpy as np

import transit_extra
import transit_gtfs
import transit_paths
import transit_times
import transit_vehicles
from transit_base import MODE_BUS, MODE_COG, MODE_FUNICULAR, MODE_HEV, MODE_TRAM, MODE_TROLLEY, RAIL_MODES, arc_length, cached, point_at
from transit_turns import MAX_QUEUE, RAIL_REACH, ROAD_REACH, THROUGH, Ends, RailTurns, RoadTurns

DAY = 86400
MAX_WAIT = 40 * 60       # seconds; in a longer break the vehicle goes to its depot
UNLOAD = 15              # seconds between arriving and moving to the other platform
CHANGE_ENDS = 25         # seconds in which the driver walks to the other cab
READY = 5                # seconds between reaching the departure platform and leaving
MIN_TURN = 10            # seconds between two trips from the same place
MIN_HEV_TURN = 180
ONE_WAY_ROUND = {MODE_COG, MODE_FUNICULAR}  # the same end always looks uphill: going down these run backwards
DOWNHILL = 1             # direction of the cogwheel railway and the funicular
JITTER = 25              # seconds; departures are spread over this time after the printed minute, or all would leave at once
SHUNT_SPEED = {True: 15.0 / 3.6, False: 25.0 / 3.6}  # rails, streets
SQUEEZE = 0.55           # a movement may take this part of its normal time when the break is short
CLEARANCE = 15           # seconds after which the place of a leaving vehicle counts as free
MAX_LATE = 45            # seconds that a departure may be put off when the platform is not free earlier
MAX_HOLD = 240           # seconds that a tram may wait at the stops before, until a platform is free ...
HOLD_SHARE = 0.5, 0.3, 0.2  # ... and how it spreads this over the last stops
HOLD_STEP = 30           # seconds; few different waits keep the data small
SHORT_STOP = 60          # seconds; buses that stay this long at a terminus do not queue
SAME_PLACE = 2.0, 12.0   # metres sideways and along the track between the middles of two vehicles that need the same place
QUEUE_GAP = 1.8          # metres between buses that wait behind each other


# ---------------------------------------------------------------- trips and vehicles

def _trips(g, data, special):
    """Trips of the chosen patterns by vehicle: {run: [(start s, end s, pattern index, trip)]}, in order."""
    index = {p["id"]: i for i, p in enumerate(data["patterns"])}
    runs, loose = defaultdict(list), []
    for pid, trips in [(p["id"], p["trips"]) for p in g["patterns"]] + list(special.items()):
        i = index.get(pid)
        if i is None:
            continue
        for t in trips:
            item = (t[0], t[0] + int(t[5][-1] - t[5][0]), i, t)
            if t[2]:
                runs[t[2].rsplit("_", 1)[0]].append(item)
            else:
                loose.append(item)
    for v in runs.values():
        v.sort(key=lambda x: x[:3])
    return runs, loose


def _chain(loose, ends):
    """HEV: the train that arrived first leaves first. Trains are followed only inside the drawn area."""
    runs, waiting = {}, defaultdict(list)
    for item in sorted(loose, key=lambda x: x[:3]):
        start, end, i, _ = item
        p = ends.patterns[i]
        place = tuple(np.round(point_at(ends.path(i)["xy"], ends.path(i)["s"], [ends.end(i)])[0] / 400).astype(int))
        key = None
        if not p["enters"]:
            q = point_at(ends.path(i)["xy"], ends.path(i)["s"], [p["front"][0]])[0] / 400
            for c in list(waiting):
                if abs(c[0] - q[0]) < 1.2 and abs(c[1] - q[1]) < 1.2 and waiting[c] and waiting[c][0][0] + MIN_HEV_TURN <= start:
                    key = waiting[c].pop(0)[1]
                    break
        if key is None:
            key = f"{p['ref']}_{len(runs):04d}"
            runs[key] = []
        runs[key].append(item)
        if not p["leaves"]:
            waiting[place].append((end, key))
            waiting[place].sort()
    return runs


def load_all():
    g = transit_gtfs.load()
    data = transit_paths.load()
    special, stops = transit_extra.special_lines(data)
    data["stops"] = {**g["stops"], **stops}
    ends = Ends(data)
    runs, loose = _trips(g, data, special)
    runs.update(_chain(loose, ends))
    return g, data, ends, runs


# ---------------------------------------------------------------- the day in seconds

class Day:
    """Collects legs. A leg is a pattern driven once: a trip with passengers, or a movement between two platforms.

    patterns: dict(path, points = distances of the front at the ends of the sections, stops = stop id or None for each point,
                   side, entry = distance of the rear at the first stop or None, enters, leaves, line)
    profiles: (pattern, run seconds [n-1], dwell seconds [n-1])
    chains: vehicles as [(type, [(profile, start second)])]; a chain ends where the vehicle leaves the picture
    """

    def __init__(self, data, ends):
        self.data, self.ends = data, ends
        self.paths = data["paths"]              # one list for the timetable, for other tracks and for movements
        self.patterns, self.profiles, self.chains = [], [], []
        self.sections, self.limits = {}, {}
        self.profile_index, self.pattern_index, self.turns = {}, {}, {}
        self.longest = transit_vehicles.longest_by_line()
        self.rail, self.road = RailTurns(), RoadTurns()
        data["way_tags"].update(self.rail.net["tags"])
        self.vehicles, self.breaks = [], []
        self.places, self.cells = [], defaultdict(list)
        self.free = defaultdict(lambda: -1e9)   # standing place -> second from which it is free
        self.lines_up = defaultdict(list)       # place -> waiting buses [(departure, metres behind the stop, length)]
        self.tracks, self.variants, self.move_index, self.through = {}, {}, {}, None
        self.count = Counter()

    def limit(self, path, mode, length, walking=None):
        key = path, mode, length, walking
        if key not in self.limits:
            v = transit_times.speed_limits(self.paths[path], self.data["way_tags"], mode, length)
            self.limits[key] = np.minimum(v, walking) if walking else v
        return self.limits[key]

    def section(self, path, a, b, mode, length, from_moving=False, to_moving=False, walking=None):
        """Index-free lookup of the quickest run between two places: (seconds, knots in metres)."""
        key = path, round(a, 2), round(b, 2)
        if key not in self.sections:
            v = self.limit(path, mode, length, walking)
            self.sections[key] = transit_times.quickest_run(v, a, b, mode, from_moving, to_moving)
        return self.sections[key]

    def service(self, i):
        """Pattern of the timetable -> index in self.patterns."""
        if i in self.pattern_index:
            return self.pattern_index[i]
        p = self.data["patterns"][i]
        points, stops, side = list(p["front"]), list(p["stops"]), list(p["side"])
        length = p["length"]
        entry = self.ends.rear0.get(i)
        if entry is not None:
            points[0] = entry + length
        if p["enters"]:
            points.insert(0, p["clip_s"][0])
            stops.insert(0, None)
            side.insert(0, 0)
        if p["leaves"]:
            points.append(p["clip_s"][1])
            stops.append(None)
            side.append(0)
        n = len(points)
        quick = [self.section(p["path"], points[k], points[k + 1], p["mode"], length, k == 0 and p["enters"],
                              k == n - 2 and p["leaves"])[0] for k in range(n - 1)]
        self.pattern_index[i] = len(self.patterns)
        self.patterns.append(dict(path=p["path"], points=points, stops=stops, side=side, entry=entry, enters=p["enters"],
                                  leaves=p["leaves"], mode=p["mode"], ref=p["ref"], dir=p["dir"], head=p["head"],
                                  quick=np.array(quick), source=i, turned=p["mode"] in ONE_WAY_ROUND and p["dir"] == DOWNHILL))
        return self.pattern_index[i]

    def times(self, i, trip):
        """Printed times at the points of a pattern: arrive, depart in seconds from the first departure, and that departure."""
        p = self.data["patterns"][i]
        arr, dep = np.asarray(trip[4], float), np.asarray(trip[5], float)
        k = np.arange(p["first"], p["first"] + len(p["stops"]))
        a, d = list(arr[k]), list(dep[k])
        dist = p["dist"]

        def crossing(before, after, at):
            f = (at - dist[before]) / max(dist[after] - dist[before], 1.0)
            return dep[before] + float(np.clip(f, 0, 1)) * (arr[after] - dep[before])

        if p["enters"]:
            t = crossing(k[0] - 1, k[0], p["clip"][0])
            a.insert(0, t)
            d.insert(0, t)
        if p["leaves"]:
            t = crossing(k[-1], k[-1] + 1, p["clip"][1])
            a.append(t)
            d.append(t)
        a, d = np.array(a), np.array(d)
        return a - d[0], d - d[0], trip[0] - dep[0] + d[0]

    def profile(self, i, trip, hold=0):
        """(index of the profile, printed start, seconds from start to end). hold: longer waits before the last stop."""
        a, d, start = self.times(i, trip)
        pattern = self.service(i)
        key = pattern, a.tobytes(), d.tobytes(), hold
        if key not in self.profile_index:
            p = self.patterns[pattern]
            run, dwell = transit_times.seconds(p["quick"], a, d, p["mode"])
            share = np.array(HOLD_SHARE[:len(dwell) - 1])
            for back, x in enumerate(share / share.sum() if len(share) else ()):
                dwell[-2 - back] += hold * x
            self.profile_index[key] = self.add_profile(pattern, run, dwell)
        k = self.profile_index[key]
        return k, start, self.duration(k)

    def add_profile(self, pattern, run, dwell):
        """Rounds to whole seconds without letting the errors add up."""
        both = np.column_stack((run, dwell)).ravel()
        whole = np.diff(np.round(np.concatenate(([0.0], np.cumsum(both)))))
        whole[::2] = np.maximum(whole[::2], 1.0)
        self.profiles.append((pattern, whole[::2].astype(int), whole[1::2].astype(int)))
        return len(self.profiles) - 1

    def duration(self, k):
        return int(self.profiles[k][1].sum() + self.profiles[k][2].sum())

    def turn(self, i, j, length):
        """Ways from the end of pattern i to the start of pattern j, best first. A way is a list of movements (patterns).

        [[]] if the vehicle can leave from where it stands, [] if no way is known.
        """
        key = i, j, length
        if key in self.turns:
            return self.turns[key]
        p, q = self.data["patterns"][i], self.data["patterns"][j]
        rails = p["mode"] in RAIL_MODES
        how, along = self.ends.relation(i, j)
        there = self.ends.start(j, length)
        ways = None
        if how == "reverse" and abs(along - self.ends.rear0[j]) < 25.0:
            ways = [[]]
        elif how == "onward" and along - there > -25.0 and along - there < 12.0:
            ways = [[]] if abs(along - there) < 2.0 or along > there else [[(q["path"], along, there)]]
        if ways is None:
            a, b = self.ends.path(i), self.ends.path(j)
            near = np.hypot(*(point_at(a["xy"], a["s"], [self.ends.end(i)]) - point_at(b["xy"], b["s"], [there]))[0])
            ways = []
            if near < (RAIL_REACH if rails else ROAD_REACH / 2):
                found = (self.rail if rails else self.road).plans(a, self.ends.end(i), b, there, length)
                ways = [[(self._new_path(line, rails), f0, f1) for line, f0, f1 in moves] for moves in found]
        self.turns[key] = [[self.movement(path, f0, f1, j) for path, f0, f1 in moves] for moves in ways]
        return self.turns[key]

    def _new_path(self, line, rails):
        """Adds the line of a movement: rails give a list of directed edges, streets a finished polyline."""
        if rails:
            path = self.rail.path(line)
        else:
            path = dict(kind="road", edges=[], xy=line, s=arc_length(line), ways=[])
        self.paths.append(path)
        return len(self.paths) - 1

    def move_profile(self, pattern, seconds):
        key = pattern, round(seconds)
        if key not in self.profile_index:
            self.profile_index[key] = self.add_profile(pattern, np.array([float(round(seconds))]), np.array([0.0]))
        return self.profile_index[key]

    # ---- standing places at the termini

    def place(self, path, front, length):
        """Number of the standing place of a vehicle. Vehicles on the same track at nearly the same distance share a place."""
        p = point_at(path["xy"], path["s"], front - length / 2 + np.array([-2.0, 0.0, 2.0]))
        along = (p[2] - p[0]) / max(np.hypot(*(p[2] - p[0])), 1e-9)
        cell = int(p[1][0] // SAME_PLACE[1]), int(p[1][1] // SAME_PLACE[1])
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for k in self.cells.get((cell[0] + dx, cell[1] + dy), ()):
                    d = self.places[k] - p[1]
                    if abs(d[0] * along[1] - d[1] * along[0]) < SAME_PLACE[0] and abs(d @ along) < SAME_PLACE[1]:
                        return k
        self.cells[cell].append(len(self.places))
        self.places.append(p[1])
        return len(self.places) - 1

    def variant(self, i, head=None, tail=None, back=0.0):
        """Pattern i with another track at its first or last stop, or ended `back` metres earlier behind other buses."""
        if head is None and tail is None and not back:
            return i
        key = i, repr(head), repr(tail), back
        if key not in self.variants:
            p = self.data["patterns"][i]
            base, front, path = self.ends.path(i), np.array(p["front"], float), p["path"]
            clip = np.array(p["clip_s"], float)
            q = dict(p)
            if head or tail:
                first, y, rear = head or ([], 0, None)
                x, last, along = tail or (len(base["edges"]) - 1, [], None)
                edges = [*first, *base["edges"][y:x + 1], *last]
                shift = sum(self.rail.size(e) for e, _ in first) - sum(self.rail.size(e) for e, _ in base["edges"][:y])
                new = self.rail.path(edges)
                front, clip = front + shift, clip + shift
                if tail:
                    front[-1] = new["s"][-1] - self.rail.size(last[-1][0]) + along
                if head:
                    self.ends.rear0[len(self.data["patterns"])] = rear
                    front[0] = rear + p["length"]
                self.paths.append(new)
                path = len(self.paths) - 1
            front[-1] -= back
            if i in self.ends.rear0 and not head:
                self.ends.rear0[len(self.data["patterns"])] = self.ends.rear0[i]
            q.update(path=path, front=front, clip_s=tuple(clip))
            self.variants[key] = len(self.data["patterns"])
            self.data["patterns"].append(q)
        return self.variants[key]

    def _busy(self, edge):
        """True if a line runs through on this edge, far from its own termini."""
        if self.through is None:
            self.through = set()
            for p in self.data["patterns"]:
                if p["mode"] not in RAIL_MODES:
                    continue
                path, at = self.paths[p["path"]], 0.0
                near = THROUGH + (p["length"] if p["mode"] == MODE_HEV else 0.0)  # its platform tracks are that much longer
                lo = -1e9 if p["enters"] else p["front"][0] + near - p["length"]
                hi = 1e9 if p["leaves"] else p["front"][-1] - near
                for e, _ in path["edges"]:
                    size = self.rail.size(e)
                    if at + size > lo and at < hi:
                        self.through.add(e)
                    at += size
        return edge in self.through

    # ---- one vehicle after the other

    def add_vehicle(self, name, kind, trips):
        """First pass: the trips of a vehicle in seconds, and the breaks between them."""
        patterns = self.data["patterns"]
        legs = []
        for _, _, i, trip in trips:
            _, printed, seconds = self.profile(i, trip)
            begin = printed + zlib.crc32(trip[1].encode()) % (JITTER + 1)
            if legs and patterns[legs[-1]["i"]]["leaves"] is False and not patterns[i]["enters"]:
                begin = max(begin, legs[-1]["end"] + MIN_TURN)
            legs.append(dict(i=i, trip=trip, begin=begin, end=begin + seconds, head=None, tail=None, back=0.0, hold=0,
                             moves=[], cut=True))
        self.vehicles.append((kind, name, legs))
        for k, (a, b) in enumerate(zip(legs[:-1], legs[1:])):
            if not patterns[a["i"]]["leaves"] and not patterns[b["i"]]["enters"] and b["begin"] - a["end"] <= MAX_WAIT:
                self.breaks.append((a["end"], len(self.vehicles) - 1, k))

    def settle_breaks(self):
        """Second pass, in the order of arrival: every waiting vehicle gets a place that no other vehicle stands on."""
        for _, v, k in sorted(self.breaks):
            kind, _, legs = self.vehicles[v]
            a, b = legs[k], legs[k + 1]
            length = transit_vehicles.TYPES[kind]["length"]
            ways = self.turn(a["i"], b["i"], length)
            if not ways and self.data["patterns"][a["i"]]["mode"] in RAIL_MODES:
                result = self._same_track(a, b, length, on_b=False)
            elif not ways:
                result = "no known way"
            elif self.data["patterns"][a["i"]]["mode"] not in RAIL_MODES:
                result = self._queue(a, b, ways[0], length)
            elif ways[0]:
                result = self._over_switches(a, b, ways, length)
            else:
                result = self._same_track(a, b, length)
            a["cut"] = result in ("no known way", "no free place")
            self.count[result] += 1

    def _hold(self, a, seconds):
        """Makes a vehicle wait at the stop before, because its place at the terminus is not free yet."""
        a["hold"] = int(np.ceil(seconds / HOLD_STEP)) * HOLD_STEP
        a["end"] += a["hold"]

    def _same_track(self, a, b, length, on_b=True):
        """Trams and trains that turn back where they stopped: on their usual track, or on another one if that is taken.

        on_b: False if the usual tracks for arrival and departure differ. Then one of the two trips uses a crossover.
        """
        i, j = a["i"], b["i"]
        if (i, j) not in self.tracks:
            p, q = self.data["patterns"][i], self.data["patterns"][j]
            before = float(p["front"][-2]) if len(p["front"]) > 1 else 0.0
            after = float(q["front"][1]) if len(q["front"]) > 1 else 1e9
            others = self.rail.other_tracks(self.ends.path(i), self.ends.end(i), before, self.ends.path(j), after, self._busy, on_b)
            self.tracks[(i, j)] = [(None, None), *others] if on_b else others
        if not self.tracks[(i, j)]:
            return "no known way"
        best = None
        for tail, head in self.tracks[(i, j)]:
            w = self.variant(i, tail=tail)
            place = self.place(self.ends.path(w), self.ends.end(w), length)
            wait = self.free[place] - a["end"]
            if best is None or wait < best[0] - 1.0:
                best = wait, place, tail, head
            if wait <= 0:
                break
        wait, place, a["tail"], b["head"] = best
        if wait > 0:
            if wait > MAX_HOLD or a["end"] + wait + MIN_TURN > b["begin"] + MAX_LATE:
                a["tail"] = b["head"] = None
                return "no free place"
            self._hold(a, wait)
        self._put_off(b, a["end"] + MIN_TURN)
        self.free[place] = b["begin"] + CLEARANCE
        return "turns on another track" if a["tail"] else "turns on its track"

    @staticmethod
    def _put_off(b, earliest):
        late = earliest - b["begin"]
        if late > 0:
            b["begin"] += late
            b["end"] += late

    def _stops_of(self, a, b, moves, length):
        """Standing places: at the arrival, after each movement."""
        out = [self.place(self.ends.path(a["i"]), self.ends.end(a["i"]), length)]
        for m in moves:
            p = self.patterns[m]
            out.append(self.place(self.paths[p["path"]], p["points"][1], length))
        return out

    def _over_switches(self, a, b, ways, length):
        """Trams that change platforms. Each movement begins when the next place is free."""
        best = None
        for moves in ways:
            places = self._stops_of(a, b, moves, length)
            hold = max(0.0, self.free[places[0]] - a["end"])
            quick = [float(self.patterns[m]["quick"][0]) for m in moves]
            rests = [UNLOAD] + [CHANGE_ENDS] * (len(moves) - 1)
            t = a["end"] + hold
            f = min(1.0, (b["begin"] + MAX_LATE - t) / (sum(quick) + sum(rests) + READY))
            if hold > MAX_HOLD or f < SQUEEZE:
                continue
            plan = []
            for m, d, rest, there in zip(moves, quick, rests, places[1:]):
                go = max(t + rest * f, self.free[there] - d * f)
                plan.append((m, d * f, go))
                t = go + d * f
            waits = plan[0][2] - a["end"]
            if t + READY * f <= b["begin"] + MAX_LATE and (best is None or waits < best[0] - 1.0):
                best = waits, hold, places, plan, t + READY * f
        if best is None:
            return "no free place"
        _, hold, places, plan, ready = best
        if hold:
            self._hold(a, hold)
        for (m, d, go), here in zip(plan, places[:-1]):
            a["moves"].append((self.move_profile(m, d), go))
            self.free[here] = max(self.free[here], go + CLEARANCE)
        self._put_off(b, ready)
        self.free[places[-1]] = b["begin"] + CLEARANCE
        return f"{len(plan)} movements"

    # Buses. An entry of lines_up is (leaves at, metres behind the stop, length, there since).

    def _line_up(self, place, now):
        """(buses that are waiting at a place or have reserved it, metres behind the stop at which the next one stands)"""
        waiting = [w for w in self.lines_up[place] if w[0] > now]
        self.lines_up[place] = waiting
        return waiting, max((offset + size + QUEUE_GAP for _, offset, size, _ in waiting), default=0.0)

    def _queue(self, a, b, moves, length):
        """Buses wait one behind the other at the departure stop, or at the arrival stop as long as there is no room."""
        if not moves and b["begin"] - a["end"] <= SHORT_STOP:
            return "stays at its stop"
        places = self._stops_of(a, b, moves, length)
        return (self._wait_at_departure(a, b, moves, places, length) or moves and self._wait_at_arrival(a, b, moves, places, length)
                or "no free place")

    def _seconds(self, movement):
        return float(self.patterns[movement]["quick"][0])

    def _room(self, i):
        """Metres before the last stop of pattern i in which buses can wait behind each other."""
        front = self.data["patterns"][i]["front"]
        return min(MAX_QUEUE, front[-1] - front[-2] - 25.0)

    def _wait_at_departure(self, a, b, moves, places, length):
        waiting, offset = self._line_up(places[-1], a["end"])
        t = a["end"] + UNLOAD
        plan = []
        if moves:
            p = self.patterns[moves[0]]
            path, (start, end) = p["path"], p["points"]
            if offset > min(end - start - 3.0, MAX_QUEUE):
                return None
            m = self.movement(path, start, end - offset, b["i"])
            d = self._seconds(m)
            if not offset:
                d *= max(SQUEEZE, min(1.0, (b["begin"] + MAX_LATE - t - READY) / d))
            plan.append((m, d, t))
            t += d
        else:
            path, end = self.data["patterns"][a["i"]]["path"], self.ends.end(a["i"])
            if offset > self._room(a["i"]):
                return None
        if any(since > t for _, _, _, since in waiting):  # it would stand in the way of a bus that comes later
            return None
        since = t
        if offset:
            m = self.movement(path, end - offset, end, b["i"])
            go = max(t + READY, max(w[0] for w in waiting) + CLEARANCE / 2)
            plan.append((m, self._seconds(m), go))
            t = go + self._seconds(m)
        if t + READY > b["begin"] + MAX_LATE:
            return None
        if not moves:
            a["back"] = round(offset, 1)
        a["moves"] = [(self.move_profile(m, d), go) for m, d, go in plan]
        if plan:
            self._put_off(b, t + READY)
        self.lines_up[places[-1]].append((b["begin"], offset, length, since))
        return "waits behind others" if offset else "round the block" if moves else "stays at its stop"

    def _wait_at_arrival(self, a, b, moves, places, length):
        ahead, _ = self._line_up(places[-1], a["end"])
        here, offset = self._line_up(places[0], a["end"])
        p = self.patterns[moves[0]]
        path, (start, end) = p["path"], p["points"]
        if offset > min(self._room(a["i"]), start - length):
            return None
        m = self.movement(path, start - offset, end, b["i"])
        go = max([a["end"] + UNLOAD, *(w[0] + CLEARANCE / 2 for w in (*ahead, *here))])
        t = go + self._seconds(m)
        if t + READY > b["begin"] + MAX_LATE:
            return None
        a["back"] = round(offset, 1)
        a["moves"] = [(self.move_profile(m, self._seconds(m)), go)]
        self._put_off(b, t + READY)
        self.lines_up[places[0]].append((go, offset, length, a["end"]))
        self.lines_up[places[-1]].append((b["begin"], 0.0, length, t))
        return "waits at the arrival stop"

    def movement(self, path, f0, f1, j):
        """Pattern without passengers along a stretch of a path, before trips of pattern j."""
        key = path, round(f0, 1), round(f1, 1)
        if key not in self.move_index:
            q = self.data["patterns"][j]
            quick, _ = self.section(path, f0, f1, q["mode"], q["length"], walking=SHUNT_SPEED[q["mode"] in RAIL_MODES])
            self.move_index[key] = len(self.patterns)
            self.patterns.append(dict(path=path, points=[f0, f1], stops=[None, None], side=[0, 0], entry=None, enters=False,
                                      leaves=False, mode=q["mode"], ref=q["ref"], dir=q["dir"], head=q["head"],
                                      quick=np.array([quick]), source=None, turned=False))
        return self.move_index[key]

    def finish(self):
        """Third pass: legs with their final tracks and times."""
        for kind, name, legs in self.vehicles:
            chain = []
            for leg in legs:
                v = self.variant(leg["i"], leg["head"], leg["tail"], leg["back"])
                k, _, _ = self.profile(v, leg["trip"], leg["hold"])
                chain.append((k, leg["begin"]))
                chain.extend(leg["moves"])
                if leg["cut"]:
                    self.chains.append((kind, name, chain))
                    chain = []


def _rear_positions(ends, runs):
    """Where the rear stands at the first stop: where the front of the previous trips stood that arrived on the same track."""
    seen = defaultdict(Counter)
    for trips in runs.values():
        for (_, _, i, _), (_, _, j, _) in zip(trips[:-1], trips[1:]):
            if ends.patterns[i]["leaves"] or ends.patterns[j]["enters"]:
                continue
            how, along = ends.relation(i, j)
            if how == "reverse":
                seen[j][round(along, 2)] += 1
    ends.rear0 = {j: c.most_common(1)[0][0] for j, c in seen.items()}


def _duties(patterns, runs):
    """What transit_vehicles.choose needs to know about every vehicle: (mode, lines, low floor or None)."""
    out = {}
    for name, trips in runs.items():
        lines = sorted({(patterns[i]["mode"], patterns[i]["ref"]) for _, _, i, _ in trips})
        mode = lines[0][0]
        out[name] = mode, [ref for _, ref in lines], trips[0][3][3] if mode in (MODE_TRAM, MODE_TROLLEY, MODE_BUS) else None
    return out


def _renumber(rows, used):
    """(rows that are used, in the old order; old number -> new number)"""
    keep = sorted(used)
    return [rows[k] for k in keep], {k: i for i, k in enumerate(keep)}


def _driven_only(day):
    """Drops the paths, patterns and profiles that no vehicle drives in the end."""
    profiles, new = _renumber(day.profiles, {k for _, _, legs in day.chains for k, _ in legs})
    chains = [(kind, name, [(new[k], start) for k, start in legs]) for kind, name, legs in day.chains]
    patterns, new = _renumber(day.patterns, {p for p, _, _ in profiles})
    profiles = [(new[p], run, dwell) for p, run, dwell in profiles]
    paths, new = _renumber(day.paths, {p["path"] for p in patterns})
    patterns = [dict(p, path=new[p["path"]]) for p in patterns]
    sections = {(new[path], a, b): v for (path, a, b), v in day.sections.items() if path in new}
    return dict(paths=paths, patterns=patterns, profiles=profiles, chains=chains, sections=sections)


def build():
    g, data, ends, runs = load_all()
    _rear_positions(ends, runs)
    day = Day(data, ends)
    kinds = transit_vehicles.choose(_duties(data["patterns"], runs))
    for name in sorted(runs):
        day.add_vehicle(name, kinds[name], runs[name])
    day.settle_breaks()
    day.finish()
    print("  ", dict(day.count))
    return dict(_driven_only(day), way_tags=data["way_tags"], stops=data["stops"], count=dict(day.count))


def load(force=False):
    return cached("day", build, force)


if __name__ == "__main__":
    d = load(force=True)
    legs = sum(len(c[2]) for c in d["chains"])
    print(f"{len(d['paths'])} paths, {len(d['patterns'])} patterns, {len(d['profiles'])} profiles, {len(d['chains'])} chains, "
          f"{legs} legs, {len(d['sections'])} sections")
