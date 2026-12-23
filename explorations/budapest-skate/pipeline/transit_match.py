"""Map matching: finds the chain of network edges that a timetable shape follows.

A network is a dict with `edges` (each with `xy`, a polyline [n, 2]) and `links` ((edge, end) -> [(edge, end)], where a vehicle
that leaves over this end can go on), as built by transit_net.py for rails and transit_road.py for streets.

The method is the usual hidden Markov model: every observed point has a few candidate places on nearby edges, and the best
chain of candidates is the one that is close to the points and whose length along the network equals the length along the shape.
"""
import heapq
from collections import defaultdict

import numpy as np
import shapely

from transit_base import arc_length, drop_repeats, point_at, project, resample


class Matcher:
    """Matches shapes to one network. All tuning values are in metres."""

    def __init__(self, net, usable, radius, sigma, beta, extra_cost=None, spacing=25.0, max_candidates=14):
        """usable(edge index, forward) -> bool; extra_cost(edge index, forward) -> cost per metre of using the edge."""
        self.edges = net["edges"]
        self.links = net["links"]
        self.length = np.array([arc_length(e["xy"])[-1] for e in self.edges])
        self.s = {}
        self.radius, self.sigma, self.beta = radius, sigma, beta
        self.spacing, self.max_candidates = spacing, max_candidates
        self.allowed = {(i, f) for i in range(len(self.edges)) for f in (True, False) if usable(i, f)}
        self.extra = {k: extra_cost(*k) for k in self.allowed} if extra_cost else defaultdict(float)
        self.ids = np.array(sorted({i for i, _ in self.allowed}))
        self.tree = shapely.STRtree([shapely.LineString(self.edges[i]["xy"]) for i in self.ids])
        self.reach = {}

    def next(self, edge, forward):
        """Directed edges that follow a directed edge."""
        return [(e, end == 0) for e, end in self.links.get((edge, 1 if forward else 0), ()) if (e, end == 0) in self.allowed]

    def _routes(self, start, limit):
        """Directed edge -> (cost, length from the end of `start` to its beginning, the edges between)."""
        hit = self.reach.get(start)
        if hit is not None and hit[0] >= limit:
            return hit[1]
        best = {}
        heap = [(0.0, 0.0, k, ()) for k in self.next(*start)]
        heapq.heapify(heap)
        while heap:
            cost, length, k, between = heapq.heappop(heap)
            if k in best:
                continue
            best[k] = (cost, length, between)
            onward = length + self.length[k[0]]
            if onward <= limit:
                for m in self.next(*k):
                    if m not in best:
                        heapq.heappush(heap, (cost + self.length[k[0]] * (1 + self.extra[k]), onward, m, between + (k,)))
        self.reach[start] = (limit, best)
        return best

    def _candidates(self, p):
        """[(directed edge, distance along it, distance of p from it)] for one observed point."""
        pt = shapely.Point(p)
        radius = self.radius
        found = self.tree.query(pt, predicate="dwithin", distance=radius)
        while not len(found):
            radius *= 2
            if radius > 16 * self.radius:
                raise ValueError(f"no track or street within {radius / 2:.0f} m of ({p[0]:.0f}, {p[1]:.0f})")
            found = self.tree.query(pt, predicate="dwithin", distance=radius)
        out = []
        for k in found:
            i = int(self.ids[k])
            if i not in self.s:
                self.s[i] = arc_length(self.edges[i]["xy"])
            s, off = project(self.edges[i]["xy"], self.s[i], p)
            out.append((abs(off[0]), i, s[0]))
        out.sort()
        return [((i, f), s if f else self.length[i] - s, d) for d, i, s in out[:self.max_candidates] for f in (True, False)
                if (i, f) in self.allowed]

    def match(self, shape):
        """Returns [(edge, forward)], distance of the start along the first edge, distance of the end along the last edge."""
        obs = resample(drop_repeats(shape, 0.05), self.spacing)
        gap = np.hypot(*np.diff(obs, axis=0).T)
        layers = [self._candidates(p) for p in obs]
        cost = [self._emission(c[2]) for c in layers[0]]
        back = []
        for i in range(1, len(obs)):
            limit = 2.5 * gap[i - 1] + 80.0
            new, ptr = [], []
            routes = [self._routes(c[0], limit) if np.isfinite(cost[a]) else {} for a, c in enumerate(layers[i - 1])]
            for k, s, d in layers[i]:
                best, arg = np.inf, None
                for a, (k0, s0, _) in enumerate(layers[i - 1]):
                    if not np.isfinite(cost[a]):
                        continue
                    if k0 == k and s >= s0 - 1.0:
                        t = self._transition(s - s0, 0.0, gap[i - 1]) + (s - s0) * self.extra[k] / self.beta
                        via = None
                    elif k in routes[a]:
                        c, length, between = routes[a][k]
                        first = self.length[k0[0]] - s0
                        t = self._transition(first + length + s, c - length, gap[i - 1]) \
                            + (first * self.extra[k0] + s * self.extra[k]) / self.beta
                        via = between
                    else:
                        continue
                    if cost[a] + t < best:
                        best, arg = cost[a] + t, (a, via)
                new.append(best + self._emission(d))
                ptr.append(arg)
            if not np.isfinite(min(new)):
                raise ValueError(f"no route between ({obs[i - 1][0]:.0f}, {obs[i - 1][1]:.0f}) and ({obs[i][0]:.0f}, {obs[i][1]:.0f})")
            back.append(ptr)
            cost = new

        j = int(np.argmin(cost))
        self.last_cost = cost[j]
        end_s = layers[-1][j][1]
        path = [layers[-1][j][0]]
        for i in range(len(back) - 1, -1, -1):
            a, via = back[i][j]
            if via is not None:
                path += [*reversed(via), layers[i][a][0]]
            j = a
        path.reverse()
        return path, layers[0][j][1], end_s

    def _emission(self, d):
        x = d / self.sigma
        return x * x / 2 if x < 3 else 3 * x - 4.5  # square near the line, linear far away: one bad point must not decide

    def _transition(self, route, penalty, straight):
        return (abs(route - straight) + penalty) / self.beta

    def extend(self, path, metres, at_end):
        """Go on straight from one end of a path for at least `metres`, or to the end of the track."""
        path = list(path)
        done = 0.0
        while done < metres:
            e, f = path[-1] if at_end else path[0]
            if at_end:
                options = self.next(e, f)
            else:  # an edge that leads to the start is one that follows it backwards
                options = [(e2, not f2) for e2, f2 in self.next_any(e, not f) if (e2, not f2) in self.allowed]
            options = [o for o in options if o not in path[-4:] + path[:4]]
            if not options:
                break
            here = self.heading(path[-1] if at_end else path[0], at_end)
            best = min(options, key=lambda o: (abs(_angle(self.heading(o, not at_end) - here)) + 20 * self.extra[o]))
            path = path + [best] if at_end else [best] + path
            done += self.length[best[0]]
        return path, done

    def next_any(self, edge, forward):
        return [(e, end == 0) for e, end in self.links.get((edge, 1 if forward else 0), ())]

    def heading(self, k, at_end, base=4.0):
        """Direction of travel, degrees, at the end or the start of a directed edge."""
        xy = self.oriented(k)
        s = arc_length(xy)
        a, b = (s[-1] - min(base, s[-1]), s[-1]) if at_end else (0.0, min(base, s[-1]))
        d = np.diff(point_at(xy, s, [a, b]), axis=0)[0]
        return np.degrees(np.arctan2(d[1], d[0]))

    def oriented(self, k):
        xy = self.edges[k[0]]["xy"]
        return xy if k[1] else xy[::-1]

    def polyline(self, path):
        """Joined geometry of a path of directed edges."""
        parts = [self.oriented(k) for k in path]
        return drop_repeats(np.concatenate([parts[0]] + [p[1:] for p in parts[1:]]))


def _angle(d):
    return (d + 180.0) % 360.0 - 180.0


def shape_distance(xy, shape, step=10.0):
    """How far a timetable shape is from a matched line: distances of points every `step` metres."""
    line = shapely.LineString(xy)
    return shapely.distance(line, shapely.points(resample(drop_repeats(shape, 0.05), step)))
