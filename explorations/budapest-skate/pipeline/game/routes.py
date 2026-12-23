"""Ways through the city for skates: a graph of the streets and paths of OpenStreetMap.

    import routes as R
    R.route([(e, n), (e, n), ...])   -> points of the shortest way through these places, on streets and paths, [k, 2]

Tunnels, private ground and closed ways are left out.  Steps count: down is allowed, up is slow.
"""
import heapq
import pickle
from functools import lru_cache

import numpy as np
import shapely
from shapely.strtree import STRtree

import places as P

COST = {"pedestrian": 1.0, "footway": 1.1, "path": 1.25, "cycleway": 1.0, "living_street": 1.0, "residential": 1.0, "service": 1.1, "unclassified": 1.0, "tertiary": 1.0,
        "tertiary_link": 1.0, "secondary": 1.05, "secondary_link": 1.05, "primary": 1.1, "primary_link": 1.1, "track": 1.6, "steps": 1.5, "road": 1.0, "bridleway": 1.4}
ROUGH = {"sett": 1.1, "cobblestone": 1.3, "unhewn_cobblestone": 1.4, "gravel": 1.6, "fine_gravel": 1.5, "ground": 1.8, "dirt": 1.8, "grass": 2.5, "sand": 3.0, "woodchips": 2.0}
UP_STEPS = 4.0


def usable(t):
    if t.get("highway") not in COST or t.get("area") == "yes":
        return False
    if t.get("tunnel") not in (None, "no") or t.get("indoor") == "yes" or t.get("covered") == "corridor" or t.get("conveying"):
        return False                                               # also no passages through houses: the houses of the game are solid
    if t.get("layer", "0").lstrip("+").startswith("-"):
        return False
    access = t.get("foot", t.get("access", "yes"))
    return access not in ("no", "private", "customers", "permit", "residents")


class Graph:
    def __init__(self):
        self.at, self.next, seg, ref = {}, {}, [], []
        for k, w in P.osm()["ways"].items():
            t = w["tags"]
            if not usable(t):
                continue
            c = COST[t["highway"]] * ROUGH.get(t.get("surface"), 1.0)
            nodes, xy = w["nodes"], w["xy"]
            for i in range(len(nodes)):
                self.at[nodes[i]] = (float(xy[i][0]), float(xy[i][1]))
            for i in range(len(nodes) - 1):
                a, b = nodes[i], nodes[i + 1]
                l = float(np.hypot(*(np.array(xy[i]) - xy[i + 1])))
                up = down = l * c
                if t["highway"] == "steps":
                    incline = t.get("incline", "")
                    up *= UP_STEPS if incline != "down" else 1.0
                    down *= UP_STEPS if incline == "down" else 1.0
                self.next.setdefault(a, []).append((b, up, k))
                self.next.setdefault(b, []).append((a, down, k))
                seg.append(shapely.LineString([xy[i], xy[i + 1]]))
                ref.append((a, b, k))
        self.tree, self.seg, self.ref = STRtree(seg), seg, ref

    def nearest(self, p, reach=60.0):
        """Nearest place on a way: (a, b, way, point)"""
        q = shapely.Point(p)
        i = self.tree.query_nearest(q, max_distance=reach, all_matches=False)
        if not len(i):
            raise ValueError(f"no way within {reach} m of {p}")
        s = self.seg[i[0]]
        c = s.interpolate(s.project(q))
        return (*self.ref[i[0]], (c.x, c.y))

    def path(self, p, q):
        """Shortest way between two places: list of points"""
        a0, b0, w0, pa = self.nearest(p)
        a1, b1, w1, pb = self.nearest(q)
        if (a0, b0) == (a1, b1):
            return [pa, pb]
        d = lambda u, v: float(np.hypot(u[0] - v[0], u[1] - v[1]))
        best, came, heap = {}, {}, []
        for x in (a0, b0):
            best[x] = d(pa, self.at[x])
            heapq.heappush(heap, (best[x], x))
        goal = {x: d(self.at[x], pb) for x in (a1, b1)}
        end, far = None, 1e18
        while heap:
            c, u = heapq.heappop(heap)
            if c > best[u] or c >= far:
                if c >= far:
                    break
                continue
            if u in goal and c + goal[u] < far:
                far, end = c + goal[u], u
            for v, l, _ in self.next[u]:
                if c + l < best.get(v, 1e18):
                    best[v] = c + l
                    came[v] = u
                    heapq.heappush(heap, (c + l, v))
        if end is None:
            raise ValueError(f"no way from {p} to {q}")
        out = [end]
        while out[-1] in came:
            out.append(came[out[-1]])
        return [pa] + [self.at[x] for x in out[::-1]] + [pb]


@lru_cache(maxsize=1)
def graph():
    """Building takes half a minute, so the graph is stored next to the extract of the map."""
    path, src = P.HERE / "graph.pkl", P.HERE / "osm.pkl"
    if path.exists() and path.stat().st_mtime > src.stat().st_mtime:
        g = Graph.__new__(Graph)
        g.at, g.next, g.ref, xy = pickle.loads(path.read_bytes())
        g.seg = shapely.linestrings(xy)
        g.tree = STRtree(g.seg)
        return g
    g = Graph()
    path.write_bytes(pickle.dumps((g.at, g.next, g.ref, np.array([s.coords for s in g.seg]))))
    return g


def tidy(points, tol=0.6):
    """Without doubled points and without dead ends that are walked in and out again (a stop that lies a little off the way makes one)."""
    out = [points[0]]
    for p in points[1:]:
        if len(out) > 1 and np.hypot(p[0] - out[-2][0], p[1] - out[-2][1]) < 0.5:
            out.pop()
        elif np.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 0.5:
            out.append(p)
    return np.array(shapely.LineString(out).simplify(tol).coords) if len(out) > 1 else np.array(out * 2)


def route(stops):
    """Through all stops, following streets.  A stop given as ("straight", (e, n)) is reached in a straight line."""
    g, pts, last = graph(), [], None
    for s in stops:
        if s[0] == "straight":
            pts.append(s[1])
            last = s[1]
            continue
        pts += g.path(last, s) if last is not None else [g.nearest(s)[3]]
        last = s
    return tidy(pts)


def length(line):
    return float(np.hypot(*np.diff(np.asarray(line), axis=0).T).sum())


def along(line, step):
    """Points on a line every `step` metres (about): [k, 2], first and last included."""
    s = shapely.LineString(line)
    k = max(1, round(s.length / step))
    return np.array([s.interpolate(i / k, normalized=True).coords[0] for i in range(k + 1)])


def rails(relation, a, b):
    """The tracks of a tram, cogwheel or underground line (number of its route on the map) from the place nearest to a to the one nearest to b."""
    ways, r = P.osm()["ways"], P.osm()["routes"][relation]
    at, nxt = {}, {}
    for k in r["ways"]:
        w = ways.get(k)
        if w is None or "railway" not in w["tags"] or w["tags"]["railway"] in ("platform", "stop"):
            continue
        for x, p in zip(w["nodes"], w["xy"]):
            at[x] = (float(p[0]), float(p[1]))
        for x, y in zip(w["nodes"][:-1], w["nodes"][1:]):
            l = float(np.hypot(at[x][0] - at[y][0], at[x][1] - at[y][1]))
            nxt.setdefault(x, []).append((y, l))
            nxt.setdefault(y, []).append((x, l))
    near = lambda p: min(nxt, key=lambda x: (at[x][0] - p[0]) ** 2 + (at[x][1] - p[1]) ** 2)
    s, e = near(a), near(b)
    best, came, heap = {s: 0.0}, {}, [(0.0, s)]
    while heap:
        c, u = heapq.heappop(heap)
        if u == e:
            break
        for v, l in nxt[u]:
            if c + l < best.get(v, 1e18):
                best[v], came[v] = c + l, u
                heapq.heappush(heap, (c + l, v))
    if e not in best:
        raise ValueError(f"the tracks of route {relation} do not join {a} and {b}")
    out = [e]
    while out[-1] in came:
        out.append(came[out[-1]])
    return tidy([at[x] for x in out[::-1]], 0.3)
