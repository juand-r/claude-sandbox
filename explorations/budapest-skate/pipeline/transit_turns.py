"""Termini: where trips begin and end, the way from the arrival to the departure platform, and other free tracks.

Rails: a tram drives over the switches, the driver changes ends, it drives back. Streets: a bus goes round the block.
"""
import numpy as np
import shapely
from scipy.spatial import cKDTree

import transit_net
import transit_paths
import transit_road
from transit_base import MODE_COG, MODE_HEV, MODE_TRAM, RAIL_MODES, arc_length, drop_repeats, follow, load_pickle, point_at, project, simplify_max

SAME_TRACK = {True: 1.2, False: 3.0}  # metres sideways between arrival and departure: rails, streets
RAIL_REACH = 450.0       # metres searched for switches
ROAD_REACH = 1300.0      # metres; longer ways round the block are not driven in the picture
AGAINST = 50.0           # cost of a metre against a one-way street or round a roundabout the wrong way: only if there is no other way
MIN_BUS_RADIUS = 2.8     # metres; the tightest turning loop
TIGHT_SMOOTH = 3.0, 2    # length of smoothing and number of attempts for such loops, see round_corners
MAX_QUEUE = 64.0         # metres in which buses wait behind each other
CLEAR = 16.0, 32.0, 48.0, 1.0  # metres between the rear and the switch when the driver changes ends
NARROW, NARROW_COST = 1.0, 100.0  # so near to the switch only if there is no other place
SIDE_BY_SIDE = 2.4       # metres between the centre lines of two vehicles that can pass each other
MAX_WAYS = 4
DETOUR = 110.0           # metres that another turning track may cost more than the best one
OTHER_TRACK = (2.4, 20.0)  # metres sideways to another track of the same terminus; 17 m at Lehel tér
THROUGH = 80.0           # metres; a line that passes further than this from its own ends needs the track for itself


# ---------------------------------------------------------------- where trips begin and end

class Ends:
    """Position of the front at the start and at the end of every pattern."""

    def __init__(self, data):
        self.paths, self.patterns = data["paths"], data["patterns"]
        self.rear0 = {}

    def path(self, i):
        return self.paths[self.patterns[i]["path"]]

    def end(self, i):
        return float(self.patterns[i]["front"][-1])

    def start(self, i, length):
        """Front at the first stop for a vehicle of this length."""
        return self.rear0[i] + length if i in self.rear0 else float(self.patterns[i]["front"][0])

    def relation(self, i, j):
        """How the end of pattern i lies on pattern j: ('reverse' | 'onward' | None, distance along the path of j)."""
        a, b = self.path(i), self.path(j)
        q = self.end(i)
        p = point_at(a["xy"], a["s"], [q, q - 3.0])
        limit = self.patterns[j]["front"][0] + 90.0
        k = int(np.searchsorted(b["s"], limit)) + 1
        along, off = project(b["xy"][:k], b["s"][:k], p)
        away = np.hypot(*(point_at(b["xy"], b["s"], along[:1])[0] - p[0]))
        rails = self.patterns[i]["mode"] in RAIL_MODES
        backwards = along[1] > along[0]
        if away > SAME_TRACK[rails] or along[0] > limit - 1.0 or (backwards and not rails):
            return None, 0.0
        return ("reverse" if backwards else "onward"), float(along[0])


# ---------------------------------------------------------------- movements between platforms

class RailTurns:
    """Finds the way over the switches from the arrival to the departure platform."""

    def __init__(self):
        self.net = transit_net.rail_network()
        self.m = transit_paths.rail_matcher(self.net)
        self.simple = {}
        self.points = None

    def geometry(self, edges):
        parts = []
        for e, f in edges:
            if e not in self.simple:
                self.simple[e] = transit_paths._simple_edge(self.net["edges"][e]["xy"], transit_paths.TOL_RAIL)
            parts.append(self.simple[e] if f else self.simple[e][::-1])
        return drop_repeats(np.concatenate(parts), 1e-4)

    def size(self, edge):
        self.geometry([(edge, True)])
        return arc_length(self.simple[edge])[-1]

    def locate(self, path, q):
        """(index of the edge, distance along it) of a place on a path."""
        for i, (e, _) in enumerate(path["edges"]):
            length = self.size(e)
            if q <= length or i == len(path["edges"]) - 1:
                return i, min(q, length)
            q -= length

    def plans(self, a, qa, b, qb, length):
        """Ways from place qa on path a to place qb on path b, shortest first: lists of movements (edges, front from, front to).

        The ways differ in the track on which the vehicle stands while the driver changes ends.
        """
        ia, sa = self.locate(a, qa)
        ib, sb = self.locate(b, qb)
        ka, kb = a["edges"][ia], b["edges"][ib]
        rest = self.size(ka[0]) - sa
        onward = self.m._routes(ka, RAIL_REACH)
        begin = self._tail(a["edges"][:ia + 1], sa, length + 15)
        f_begin = sum(self.size(e) for e, _ in begin[:-1]) + sa

        # distance from the front at a to the beginning of an edge; negative for edges that lie behind the front
        ahead = {k: (rest + ln, [ka, *way]) for k, (_, ln, way) in onward.items()}
        d = -sa
        for j in range(ia, -1, -1):
            ahead[a["edges"][j]] = (d, None)
            if j == 0 or -d > length + 120:
                break
            d -= self.size(a["edges"][j - 1][0])

        found = []  # (cost, movements)
        if kb in onward:  # a loop, or simply further along the same track
            cost = rest + onward[kb][1] + sb
            found.append((cost, [([*begin, *onward[kb][2], kb], f_begin, f_begin + cost)]))

        # Drive on until the rear is past a point from where the way back leads to b, change ends, drive back.
        # behind: edge -> (that point as distance along the edge, distance from it to the front at b, edges between)
        back = (kb[0], not kb[1])
        behind = {k: (0.0, sb + ln, list(way)) for k, (_, ln, way) in self.m._routes(back, RAIL_REACH).items()}
        behind[back] = (self.size(kb[0]) - sb, 0.0, [])
        for x in sorted(ahead.keys() & behind.keys()):
            dist_a, way = ahead[x]
            point, dist_b, between = behind[x]
            to_point = dist_a + point
            first = [x] if dist_a >= 0 else list(a["edges"][next(j for j in range(ia, -1, -1) if a["edges"][j] == x):ia + 1])
            for clear in (0.0,) if x == back else CLEAR:
                # The track from the beginning of x onwards has to hold the whole vehicle.
                move = max(0.0, to_point + length + clear)
                need = move - dist_a
                chain, _ = self.m.extend(first, need + 3.0 - sum(self.size(e) for e, _ in first), at_end=True)
                room = sum(self.size(e) for e, _ in chain)
                if room < need:
                    continue
                second = move - length - to_point + dist_b
                moves = []
                if second > 0.5:
                    flip = [(e, not f) for e, f in reversed(chain)]
                    to_b = flip + [(e, not f) for e, f in reversed(between)] + ([kb] if x != back else [])
                    moves.append((to_b, room - need + length, room - need + length + second))
                if move > 0.5:
                    line = begin + (way[1:] if way else [])
                    moves.insert(0, (line + [k for k in chain if k not in line], f_begin, f_begin + move))
                found.append((move + second + 40.0 + (NARROW_COST if clear == NARROW else 0.0), moves))
        return self._different(sorted(found, key=lambda x: x[0]), length)

    def _different(self, found, length):
        """The largest set of ways on which vehicles that stand on the turning tracks do not block each other."""
        if not found or len(found[0][1]) != 2:
            return [found[0][1]] if found else []
        rows = []  # (cost, movements, standing vehicle, its way out)
        for cost, moves in found:
            if len(moves) == 2 and cost < found[0][0] + DETOUR:
                edges, f0, f1 = moves[1]
                xy = self.geometry(edges)
                line = dict(xy=xy, s=arc_length(xy))
                rows.append((cost, moves, shapely.LineString(_part(line, f0 - length, f0)), shapely.LineString(_part(line, f0, f1))))
        fits = [[p[2].distance(q[2]) >= SIDE_BY_SIDE and p[2].distance(q[3]) >= SIDE_BY_SIDE and q[2].distance(p[3]) >= SIDE_BY_SIDE
                 for q in rows] for p in rows]
        best = []
        for seed in range(len(rows)):
            chosen = [seed]
            for k in range(len(rows)):
                if len(chosen) < MAX_WAYS and all(fits[k][c] for c in chosen):
                    chosen.append(k)
            if len(chosen) > len(best):
                best = sorted(chosen)
        return [rows[k][1] for k in best]

    def _tail(self, edges, s, need):
        """The last edges of a path that hold `need` metres before distance s of the last one."""
        out, have = [edges[-1]], s
        for k in reversed(edges[:-1]):
            if have >= need:
                break
            out.insert(0, k)
            have += self.size(k[0])
        return out


    # ---- other tracks of the same terminus

    def _near(self, p, heading):
        """[(sideways distance, edge, forward, distance along)] of tracks beside p that run in the given direction."""
        if self.points is None:
            rows = [(e, q) for e in self.m.ids for q in np.arange(0.0, self.size(e), 5.0)]
            xy = [point_at(self.simple[e], arc_length(self.simple[e]), [q])[0] for e, q in rows]
            self.points = [e for e, _ in rows], cKDTree(np.array(xy))
        edges, tree = self.points
        out = []
        for e in {edges[k] for k in tree.query_ball_point(p, OTHER_TRACK[1] + 5.0)}:
            line = self.simple[e]
            s = arc_length(line)
            along, _ = project(line, s, p)
            q = float(along[0])
            here = point_at(line, s, [max(q - 1.0, 0), min(q + 1.0, s[-1]), q])
            d = (here[1] - here[0]) / max(np.hypot(*(here[1] - here[0])), 1e-9)
            away = here[2] - p
            sideways = abs(away[0] * heading[1] - away[1] * heading[0])
            if abs(d @ heading) < 0.96 or not OTHER_TRACK[0] < sideways < OTHER_TRACK[1] or abs(away @ heading) > 25.0:
                continue
            forward = bool(d @ heading > 0)
            q = min(max(q, 0.5), s[-1] - 0.5)
            out.append((round(float(sideways), 1), int(e), forward, q if forward else s[-1] - q))
        return sorted(out)

    def other_tracks(self, a, qa, before, b, after, busy, on_b=True):
        """Other tracks on which a vehicle that arrives on path a can turn back onto path b.

        on_b: False if path b does not begin where path a ends. Then the track of path a itself is a choice as well: the
        vehicle stays there and crosses over to b when it leaves.

        before: distance on a that must not change (the stop before); after: the same on b (the stop after).
        busy(edge) tells whether other lines run through on that edge.
        Returns [(tail, head)]. tail = (x, edges, q): after edge x of a, run over these edges and stop q metres along the last.
        head = (edges, y, rear): begin on these edges with the rear at this distance and go on with edge y of b.
        tail is None if the vehicle stays on the track of a.
        """
        p = point_at(a["xy"], a["s"], [qa, max(qa - 5.0, 0)])
        heading = (p[0] - p[1]) / max(np.hypot(*(p[0] - p[1])), 1e-9)
        ends_a = np.cumsum([self.size(e) for e, _ in a["edges"]])
        starts_b = np.concatenate(([0.0], np.cumsum([self.size(e) for e, _ in b["edges"]])))
        out = []
        choices = [(e, f, q, False) for _, e, f, q in self._near(p[0], heading) if not busy(e) and (e, f) not in a["edges"]]
        if not on_b:
            i, q = self.locate(a, qa)
            choices.insert(0, (*a["edges"][i], q, True))
        for e, forward, q, stays in choices:
            goal, back = (e, forward), (e, not forward)
            tail = head = None
            for x in reversed(range(len(a["edges"]))):
                if stays or ends_a[x] < before + 5.0:
                    break
                hit = self.m._routes(a["edges"][x], RAIL_REACH).get(goal) if ends_a[x] <= qa else None
                if hit:
                    tail = x, [*hit[2], goal], float(q)
                    break
            onward = self.m._routes(back, RAIL_REACH)
            for y, k in enumerate(b["edges"]):
                if starts_b[y] > after - 5.0:
                    break
                if k in onward:
                    head = [back, *onward[k][2]], y, float(self.size(e) - q)
                    break
            if (tail or stays) and head:
                out.append((tail, head))
        return out

    def path(self, edges):
        xy = self.geometry(edges)
        return dict(kind="rail", edges=edges, xy=xy, s=arc_length(xy), ways=transit_paths._ways_along(self.net, edges))


class RoadTurns:
    """Finds the way round the block for buses."""

    def __init__(self):
        self.net = load_pickle("road_net")
        self.m = transit_paths.road_matcher(self.net, AGAINST)

    def _locate(self, edges, p):
        best = None
        for k in edges:
            xy = self.m.oriented(k)
            s, off = project(xy, arc_length(xy), p)
            if best is None or abs(off[0]) < best[0] - 0.01:
                best = (abs(off[0]), k, float(s[0]))
        return best[1], best[2]

    def plans(self, a, qa, b, qb, length):
        """The way round the block as a list with one movement [(line, front from, front to)], or an empty list."""
        pa, pb = point_at(a["xy"], a["s"], [qa])[0], point_at(b["xy"], b["s"], [qb])[0]
        ka, sa = self._locate(a["edges"][-3:], pa)
        kb, sb = self._locate(b["edges"][:3], pb)
        rest = self.m.length[ka[0]] - sa
        if ka == kb and sb > sa:
            between, cost = None, sb - sa
        else:
            hit = self.m._routes(ka, ROAD_REACH).get(kb)
            if hit is None or rest + hit[1] + sb > ROAD_REACH:
                return []
            between, cost = hit[2], rest + hit[1] + sb
        edges = [ka] if between is None else [ka, *between, kb]
        middle = self.m.polyline(edges)
        end = sa + cost
        # In a tight loop a bus uses the whole street, and in the tightest ones it turns as sharply as it can.
        lane = transit_road.lane_path(self.net, edges, self.m)
        for line, smooth in ((lane, None), (middle, None), (middle, TIGHT_SMOOTH)):
            xy, f0, f1, radius = self._join(a, qa, b, qb, length, middle, line, sa, end, smooth)
            if f1 - f0 > 0.5 and radius > MIN_BUS_RADIUS:
                return [[(xy, f0, f1)]]
        return []

    @staticmethod
    def _join(a, qa, b, qb, length, middle, lane, sa, end, smooth):
        """Line from the arrival over the lane to the departure, the front at its beginning and at its end, smallest radius."""
        ms, ls = arc_length(middle), arc_length(lane)
        grid = np.arange(0, ls[-1], 1.0)
        along = follow(middle, ms, point_at(lane, ls, grid), reach=60.0)
        keep = grid[(along > sa + 12.0) & (along < end - 12.0)]
        head = _part(a, max(0.0, qa - length - 8.0 - MAX_QUEUE), qa + 1.0)
        tail = _part(b, max(0.0, qb - 1.0), min(qb + 6.0, b["s"][-1]))
        middle_part = [point_at(lane, ls, keep)] if len(keep) else []
        raw = drop_repeats(np.concatenate([head, *middle_part, tail]), 0.05)
        dense = transit_road.round_corners(raw) if smooth is None else transit_road.round_corners(raw, None, *smooth)
        radius = float(transit_road.curvature_radius(dense).min())
        xy = np.round(dense, 2)
        xy = xy[simplify_max(xy, transit_paths.TOL_ROAD)]
        s = arc_length(xy)
        f0 = float(follow(xy, s, head, reach=60.0)[-1]) - 1.0
        return xy, f0, float(s[-1] - (min(qb + 6.0, b["s"][-1]) - qb)), radius


def _part(path, q0, q1):
    s = path["s"]
    return point_at(path["xy"], s, np.concatenate(([q0], s[(s > q0) & (s < q1)], [q1])))
