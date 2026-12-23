"""Packs the day of all vehicles into one block of bytes for the browser, and reads it back.

The layout is described in docs/sources/transit.md. `Reader` below is the reference for how to read it: the browser code
has to do the same.
"""
import json
from collections import defaultdict

import numpy as np

import transit_gtfs
import transit_net
import transit_paths
import transit_runs
import transit_vehicles
from transit_base import MODE_CHILDREN, MODE_FUNICULAR, arc_length

CM = 100
MAX_STEP = 300 * CM      # longer straight pieces get points between, because differences are stored in 16 bits
FRACTION = 4096          # positions between two stops; 1/4096 of 500 m is 12 cm
NO_STOP = 65535
KNOTS = 16
DWELL_UNIT = 3           # seconds; the longest wait at a stop on the way is 9 minutes
START_UNIT = 2           # seconds
LINGER = 20              # seconds a vehicle is seen before its first and after its last trip
FLAG_ENTERS, FLAG_LEAVES, FLAG_EMPTY, FLAG_REAR, FLAG_TURNED = 1, 2, 4, 8, 16
SPECIAL_COLORS = {MODE_FUNICULAR: ("#7a3b1e", "#ffffff"), MODE_CHILDREN: ("#a8241d", "#ffffff")}  # no official line colour
LEVEL_BRIDGE, LEVEL_TUNNEL, LEVEL_COVERED = 1, 2, 3


class Table:
    """Gives every different value a number, in the order of first use."""

    def __init__(self):
        self.rows, self.index = [], {}

    def __call__(self, key, make=None):
        if key not in self.index:
            self.index[key] = len(self.rows)
            self.rows.append(make() if make else key)
        return self.index[key]


def _in_cm(xy):
    """Whole centimetres, with extra points so that no step is longer than MAX_STEP."""
    q = np.round(np.asarray(xy) * CM).astype(np.int64)
    out = [q[:1]]
    for a, b in zip(q[:-1], q[1:]):
        n = int(np.ceil(np.abs(b - a).max() / MAX_STEP))
        if n:
            out.append(np.round(a + (b - a) * (np.arange(1, n + 1) / n)[:, None]).astype(np.int64))
    return np.concatenate(out)


def _levels(path, way_tags):
    """Places where a path is on a bridge, in a tunnel or under a building: [(from cm, to cm, kind, layer)]."""
    rows = []
    for a, b, way in path["ways"]:
        t = way_tags[way]
        layer = int(float(t.get("layer", 0)))
        if t.get("bridge", "no") != "no":
            kind = LEVEL_BRIDGE
        elif t.get("tunnel") == "yes":
            kind = LEVEL_TUNNEL
        elif t.get("tunnel") == "building_passage" or t.get("covered") == "yes":
            kind = LEVEL_COVERED
        else:
            continue
        a, b = int(round(a * CM)), int(round(b * CM))
        if rows and rows[-1][2:] == [kind, layer] and a - rows[-1][1] < 50:
            rows[-1][1] = b
        else:
            rows.append([a, b, kind, layer])
    return rows


def _pieces(day):
    """Shared pieces of line. Rails are cut at their switches, so that every track is stored once."""
    pieces, paths = Table(), []
    edges = transit_net.rail_network()["edges"]
    for path in day["paths"]:
        if path["kind"] == "rail":
            row = [pieces(("rail", e), lambda e=e: _in_cm(transit_paths._simple_edge(edges[e]["xy"], transit_paths.TOL_RAIL)))
                   * 2 + (not f) for e, f in path["edges"]]
        else:
            row = [pieces(("road", id(path)), lambda: _in_cm(path["xy"])) * 2]
        paths.append(row)
    return pieces.rows, paths


def pack(day, routes):
    """(header, bytes)."""
    stops = day["stops"]
    pieces, path_pieces = _pieces(day)
    lines, heads, names, stop_rows = Table(), Table(), Table(), Table()
    arrays = {}

    starts = np.concatenate([p[:1] for p in pieces])
    deltas = np.concatenate([np.diff(p, axis=0) for p in pieces])
    arrays["piece_start"] = starts.astype("<i4").ravel()
    arrays["piece_first"] = np.cumsum([0] + [len(p) - 1 for p in pieces]).astype("<u4")
    arrays["delta"] = deltas.astype("<i2").ravel()
    arrays["path_first"] = np.cumsum([0] + [len(r) for r in path_pieces]).astype("<u4")
    arrays["path_piece"] = np.concatenate(path_pieces).astype("<u2")
    levels = [_levels(p, day["way_tags"]) for p in day["paths"]]
    arrays["level_first"] = np.cumsum([0] + [len(x) for x in levels]).astype("<u2")
    rows = np.array([r for x in levels for r in x], np.int64).reshape(-1, 4)
    arrays["level_from"], arrays["level_to"] = rows[:, 0].astype("<u4"), rows[:, 1].astype("<u4")
    arrays["level_kind"], arrays["level_layer"] = rows[:, 2].astype("u1"), rows[:, 3].astype("i1")

    knots = Table()
    cols = defaultdict(list)
    for p in day["patterns"]:
        color, text = SPECIAL_COLORS.get(p["mode"]) or routes[(p["mode"], p["ref"])]
        cols["pattern_path"].append(p["path"])
        cols["pattern_line"].append(lines((p["mode"], p["ref"]), lambda: dict(ref=p["ref"], mode=p["mode"], color=color, text=text)))
        cols["pattern_head"].append(heads(p["head"]))
        cols["pattern_flags"].append(FLAG_ENTERS * bool(p["enters"]) | FLAG_LEAVES * bool(p["leaves"]) |
                                     FLAG_EMPTY * (p["source"] is None) | FLAG_REAR * (p["entry"] is not None) |
                                     FLAG_TURNED * bool(p["turned"]))
        first = len(cols["point_dist"])
        cols["pattern_first"].append(first)
        for k, (d, stop, side) in enumerate(zip(p["points"], p["stops"], p["side"])):
            at = p["entry"] if k == 0 and p["entry"] is not None else d
            cols["point_dist"].append(int(round(at * CM)))
            cols["point_side"].append(side)
            cols["point_stop"].append(NO_STOP if stop is None else stop_rows(stop, lambda: _stop(stops[stop], names)))
            section = 0
            if k + 1 < len(p["points"]):
                a, b = p["points"][k], p["points"][k + 1]
                _, dist = day["sections"][(p["path"], round(a, 2), round(b, 2))]
                f = np.round(dist[1:-1] / dist[-1] * FRACTION).astype("<u2")
                section = knots(f.tobytes(), lambda: f)
            cols["point_section"].append(section)
    cols["pattern_first"].append(len(cols["point_dist"]))

    timings = {}  # equal rows of times are stored once
    for pattern, run, dwell in day["profiles"]:
        cols["profile_pattern"].append(pattern)
        key = run.tobytes(), dwell.tobytes()
        cols["profile_first"].append(timings.setdefault(key, len(cols["run"])))
        if timings[key] < len(cols["run"]):
            continue
        # Standing times are stored in units of DWELL_UNIT. What rounding takes or adds goes to the run before.
        even = np.round(dwell / DWELL_UNIT).astype(int) * DWELL_UNIT
        cols["run"].extend(np.maximum(run + dwell - even, 1))
        cols["dwell"].extend(even // DWELL_UNIT)

    kinds = Table()
    for kind, name, legs in day["chains"]:
        cols["chain_type"].append(kinds(kind))
        cols["chain_first"].append(len(cols["leg_profile"]))
        for k, start in legs:
            cols["leg_profile"].append(k)
            cols["leg_start"].append(int(np.ceil(start / START_UNIT)))
    cols["chain_first"].append(len(cols["leg_profile"]))

    types = dict(pattern_path="<u2", pattern_line="u1", pattern_head="<u2", pattern_flags="u1", pattern_first="<u4",
                 point_dist="<u4", point_side="i1", point_stop="<u2", point_section="<u2", profile_pattern="<u2",
                 profile_first="<u4", run="<u2", dwell="u1", chain_type="u1", chain_first="<u4", leg_profile="<u2",
                 leg_start="<u2")
    for name, dtype in types.items():
        v = np.asarray(cols[name], np.int64)
        info = np.iinfo(np.dtype(dtype))
        if v.min() < info.min or v.max() > info.max:
            raise ValueError(f"{name} does not fit into {dtype}: {v.min()} to {v.max()}")
        arrays[name] = v.astype(dtype)
    arrays["knots"] = np.concatenate(knots.rows)

    body, table = bytearray(), {}
    for name, v in arrays.items():
        body.extend(b"\0" * (-len(body) % 4))
        table[name] = [v.dtype.str.lstrip("<|"), len(body), len(v)]
        body.extend(v.tobytes())
    vehicle_types = [dict(transit_vehicles.TYPES[k], id=k) for k in kinds.rows]
    header = dict(version=1, units=dict(cm=CM, dwell=DWELL_UNIT, start=START_UNIT, linger=LINGER, knots=KNOTS, fraction=FRACTION),
                  arrays=table, lines=lines.rows, heads=heads.rows, names=names.rows, stops=stop_rows.rows, types=vehicle_types)
    return header, bytes(body)


def _stop(stop, names):
    return [names(stop["name"]), round(float(stop["e"]), 1), round(float(stop["n"]), 1)]


class Reader:
    """Reference for the browser: where is every vehicle at a given second of the day?"""

    def __init__(self, header, body):
        self.h = header
        self.a = {name: np.frombuffer(body, np.dtype("<" + kind), count, offset) for name, (kind, offset, count) in
                  header["arrays"].items()}
        self.cache = {}
        a, u = self.a, header["units"]
        sections = np.diff(a["pattern_first"].astype(int))[a["profile_pattern"]] - 1
        self.length = np.array([int(a["run"][x:x + n].sum()) + int(a["dwell"][x:x + n].sum()) * u["dwell"]
                                for x, n in zip(a["profile_first"].astype(int), sections)])

    def path(self, k):
        """(points in metres [n, 2], distances along)."""
        if k not in self.cache:
            a, parts = self.a, []
            for code in a["path_piece"][a["path_first"][k]:a["path_first"][k + 1]]:
                piece, back = code // 2, code % 2
                d = a["delta"][2 * a["piece_first"][piece]:2 * a["piece_first"][piece + 1]].reshape(-1, 2)
                p = np.concatenate((a["piece_start"][2 * piece:2 * piece + 2][None], d)).astype(np.int64).cumsum(0)
                p = p[::-1] if back else p
                parts.append(p if not parts else p[1:])
            xy = np.concatenate(parts) / self.h["units"]["cm"]
            self.cache[k] = xy, arc_length(xy)
        return self.cache[k]

    def front(self, profile, seconds, length):
        """Distance of the front along the path of a profile, seconds after its start; True if it stands at a stop."""
        a, u = self.a, self.h["units"]
        pattern = a["profile_pattern"][profile]
        first, last = int(a["pattern_first"][pattern]), int(a["pattern_first"][pattern + 1]) - 1
        flags = a["pattern_flags"][pattern]
        r = int(a["profile_first"][profile])
        t = seconds
        for k in range(first, last):
            x0 = a["point_dist"][k] / CM + (length if k == first and flags & FLAG_REAR else 0)
            x1 = a["point_dist"][k + 1] / CM
            run, stand = int(a["run"][r + k - first]), int(a["dwell"][r + k - first]) * u["dwell"]
            if t <= 0:
                return x0, True
            if t < run:
                s = int(a["point_section"][k]) * (u["knots"] - 1)
                f = np.concatenate(([0], a["knots"][s:s + u["knots"] - 1], [u["fraction"]])) / u["fraction"]
                comes, goes = k == first and flags & FLAG_ENTERS, k == last - 1 and flags & FLAG_LEAVES
                return x0 + (x1 - x0) * smooth(f, t / run * u["knots"], comes, goes), False
            t -= run
            if t <= stand:
                return x1, True
            t -= stand
        return a["point_dist"][last] / CM, True

    def vehicles(self, clock):
        """[(chain, type, line, front m, path, passengers on board, standing)] at a second of the day (0..86400)."""
        a, u, out = self.a, self.h["units"], []
        for c in range(len(a["chain_type"])):
            i, j = int(a["chain_first"][c]), int(a["chain_first"][c + 1])
            starts = a["leg_start"][i:j].astype(int) * u["start"]
            end = starts[-1] + self.length[a["leg_profile"][j - 1]]
            flags = lambda leg: a["pattern_flags"][a["profile_pattern"][a["leg_profile"][leg]]]
            t0 = starts[0] - (0 if flags(i) & FLAG_ENTERS else u["linger"])
            t1 = end + (0 if flags(j - 1) & FLAG_LEAVES else u["linger"])
            for t in (clock, clock + 86400):
                if not t0 <= t < t1:
                    continue
                k = max(0, int(np.searchsorted(starts, t, "right")) - 1)
                # After its end a leg gives way to the next one: the vehicle waits where that begins.
                if k + 1 < len(starts) and t >= starts[k] + self.length[a["leg_profile"][i + k]]:
                    k += 1
                leg = int(a["leg_profile"][i + k])
                kind = self.h["types"][a["chain_type"][c]]
                x, stands = self.front(leg, t - starts[k], kind["length"])
                p = a["profile_pattern"][leg]
                driving = starts[k] <= t < starts[k] + self.length[leg]
                out.append((c, kind["id"], self.h["lines"][a["pattern_line"][p]], x, int(a["pattern_path"][p]),
                            bool(driving and not a["pattern_flags"][p] & FLAG_EMPTY), stands))
        return out


def smooth(f, x, comes=False, goes=False):
    """Curve without overshoot through the values f at 0, 1, 2 ... (cubic pieces, slopes are harmonic means), at place x.

    comes, goes: True where the line crosses the border of the drawn area at the beginning or the end. There the vehicle is
    moving. At a stop it stands, so the slope is 0.
    """
    n = len(f) - 1
    i = min(int(x), n - 1)
    d = np.diff(f)

    def slope(k):
        if k == 0:
            return d[0] if comes else 0.0
        if k == n:
            return d[n - 1] if goes else 0.0
        a, b = d[k - 1], d[k]
        return 0.0 if a * b <= 0 else 2 * a * b / (a + b)

    t = x - i
    m0, m1 = slope(i), slope(i + 1)
    return f[i] + t * (m0 + t * (3 * d[i] - 2 * m0 - m1 + t * (m0 + m1 - 2 * d[i])))


def build():
    routes = {(r["mode"], r["ref"]): (r["color"], r["text_color"]) for r in transit_gtfs.load()["routes"].values()}
    return pack(transit_runs.load(), routes)


if __name__ == "__main__":
    header, body = build()
    text = json.dumps(header, ensure_ascii=False, separators=(",", ":"), default=float).encode()
    print(f"header {len(text) / 1e3:.0f} kB, body {len(body) / 1e3:.0f} kB")
    for name, (kind, offset, count) in header["arrays"].items():
        print(f"  {name:16s} {kind} {count:7d} {count * int(kind[1]) / 1e3:7.1f} kB")
