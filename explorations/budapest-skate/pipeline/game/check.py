"""Checks every task against the map: free ground, reachable on wheels, possible with the speeds of the game, texts complete.

    python game/check.py [ids]      prints what is wrong and ends with an error when something is

Slopes are only noted: the terrain is remade while the tasks are written, and a hump in it is no fault of a task.
A house is solid in the game, also where the real one has a gateway.  Whether a place can be reached is found by flooding the free ground
around a task from its start, in cells of one metre.
"""
import re
import sys
from pathlib import Path

import cv2
import numpy as np
import shapely
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import places as P
import routes as R
import tasks as T
from author import EASY, ride

MARGIN = 80                                                        # metres of city around a task that a detour may use
NEAR_WAY = 25.0                                                    # targets are not farther than this from a street or path
STAIRS, STEEP, UPHILL = 0.60, 0.28, 0.20                           # share: down more than this is a wall; up more than this is one too; up more than this is too slow for a race
LEAN = 0.35                                                        # share: a way whose ground falls away to one side by more than this is at the edge of a slope
STATION = 15.0                                                     # metres that a train may run through houses
SHORT, LONG = 45, 300                                              # seconds for a player who only holds "forward" and does everything at the first try
TEXT = {"title": 34, "place": 44, "fact": 200, "text": 118}        # characters
KEYS = {"move", "jump", "grab", "trick", "grind", "sprint"}        # KEYS in web/src/game/missions.js
FAIR = (0.90, 1.12)                                                # time of a rival, as share of the time of a player who only holds "forward"; above 1.03 only where the way is full of things (xii1)
TOP = {"tram": 14, "long": 14, "metro": 14, "cog": 12, "funicular": 3, "car": 50}      # m/s, about what the real ones can do
SKIP = 3                                                           # gates that a shortcut may leave out, as in web/src/game/mission_steps.js
APART = 45.0                                                       # metres between the marks of two tasks


def flat(p):
    return p[0], -p[2]


def places(t):
    """Everything of a task that the player must get to: (what, e, n, reach)"""
    out = [("start", *flat(t["start"]), 2.0)]
    for i, s in enumerate(t["steps"], 1):
        for k, p in enumerate(s.get("gates", []), 1):
            out.append((f"step {i}, gate {k}", *flat(p), 2.5))
        for k, p in enumerate(s.get("spots", []), 1):
            out.append((f"step {i}, blot {k}", *flat(p), 1.5))
        for key in ("goal", "at", "from"):
            if s.get(key):
                out.append((f"step {i}, {key}", *flat(s[key]), 2.0))
        if s.get("area"):
            out.append((f"step {i}, middle of the circle", *flat(s["area"]), 12.0))
        for l in s.get("lines", []):
            for q in l:
                out.append((f"step {i}, line to slide on", *flat(q), 5.0))
    return out


def lines(t):
    for i, s in enumerate(t["steps"], 1):
        for key in ("path", "enemy"):
            if s.get(key):
                yield f"step {i}, {key}", np.array([flat(p) for p in s[key]]), s
        if s["kind"] == "race":
            yield f"step {i}, way of the rival", np.array([flat(p) for p in s["rival"]["path"]]), s


def solid():
    """Houses that stand on the ground: (outlines, tree, height of the lowest part).  The gates of a bridge are open."""
    polys, _, tree, b = P.houses()
    return polys, tree, np.array([99.0 if (x["landmark"] or "").endswith("bridge") else x["min_h"] for x in b])


def flood(t, box):
    """Label of every free cell of one metre around the task; the start has the label it is compared with."""
    e0, n0, e1, n1 = [round(v) for v in box]
    w, h = e1 - e0 + 1, n1 - n0 + 1
    free = np.ones((h, w), np.uint8)
    corners = lambda ring: [np.round((np.asarray(ring.coords) - (e0, n0)) * 16).astype(np.int32)]
    def fill(polys, value):
        for g in polys:
            for p in shapely.get_parts(g):
                if p.geom_type == "Polygon":
                    cv2.fillPoly(free, corners(p.exterior) + [c for r in p.interiors for c in corners(r)], value, shift=4)
    area = shapely.box(e0, n0, e1, n1)
    wet, tree = P.water()
    fill(wet[tree.query(area, predicate="intersects")], 0)
    polys, tree, low = solid()
    i = tree.query(area, predicate="intersects")
    fill(polys[i[low[i] < 2.5]], 0)
    for w_ in P.osm()["ways"].values():                            # bridges, also through their gates
        if w_["tags"].get("bridge") not in (None, "no") and R.usable(w_["tags"]) and len(w_["xy"]) > 1 and area.intersects(shapely.LineString(w_["xy"])):
            cv2.polylines(free, corners(shapely.LineString(w_["xy"])), False, 1, 7, shift=4)
    free = cv2.erode(free, np.ones((3, 3), np.uint8))              # a passage must be about two metres wide
    n, label = cv2.connectedComponents(free, connectivity=4)

    def at(e, n_, reach):
        """Labels of the free ground within `reach` metres"""
        r = int(np.ceil(reach)) + 1
        x, y = round(e) - e0, round(n_) - n0
        return set(np.unique(label[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1])) - {0}
    return at


def decks(area):
    """The bridges of an area, wide enough for their ends: the terrain does not know their height."""
    return shapely.union_all([shapely.LineString(w["xy"]).buffer(14.0) for w in P.osm()["ways"].values()
                              if w["tags"].get("bridge") not in (None, "no") and len(w["xy"]) > 1 and area.intersects(shapely.LineString(w["xy"]))])


def leaning(p, bridges, half=2.0):
    """Places of a way whose ground falls away to one side, the worst first: the map draws the way along a castle wall, and the terrain makes a slope of the wall."""
    d = np.gradient(p, axis=0)
    across = d[:, ::-1] * (-1, 1) / np.maximum(1e-6, np.hypot(*d.T))[:, None] * half
    a, b = p + across, p - across
    q = np.abs(np.asarray(P.height(a[:, 0], a[:, 1])) - np.asarray(P.height(b[:, 0], b[:, 1]))) / (2 * half)
    q[shapely.intersects_xy(bridges, p[:, 0], p[:, 1])] = 0.0
    return [(p[i], q[i]) for i in np.argsort(-q) if q[i] > LEAN]


def check(t, district, zones, tree):
    """-> (faults, notes)"""
    bad, notes, roof = [], [], t.get("roof")
    say = bad.append
    for k in ("title", "place", "fact"):
        if not t[k] or len(t[k]) > TEXT[k] or t[k] != t[k].strip() or "  " in t[k]:
            say(f"{k}: {len(t[k])} characters")
    if not t["fact"].endswith("."):
        say("fact: no full stop")
    for i, s in enumerate(t["steps"], 1):
        x = s["text"]
        if len(x) > TEXT["text"] or not re.search(r"[.?!]$", x) or "  " in x:
            say(f"step {i}: text of {len(x)} characters: {x}")
        if set(re.findall(r"\{(\w+)\}", x)) - KEYS:
            say(f"step {i}: unknown key in: {x}")

    todo = places(t)
    pts = np.array([p[1:3] for p in todo] + [p for _, l, _ in lines(t) for p in l])
    at = flood(t, (*(pts.min(0) - MARGIN), *(pts.max(0) + MARGIN)))
    home = at(*todo[0][1:3], 3.0)
    if not home:
        say("the start is not on free ground")
    for what, e, n, reach in todo:
        if not roof and not at(e, n, reach) & home:
            say(f"{what} ({e:.0f}, {n:.0f}) cannot be reached: {'in a house' if P.in_house(e, n) else 'in water' if P.in_water(e, n) else 'cut off'}")
        q = tree.query(shapely.Point(e, n), predicate="intersects")
        if len(q) and "line" not in what and "from" not in what:
            say(f"{what} ({e:.0f}, {n:.0f}) lies in a place of respect: {zones[q[0]][1]}")
        try:
            R.graph().nearest((e, n), NEAR_WAY + (30 if "middle" in what else 0))
        except ValueError:
            if not roof:
                say(f"{what} ({e:.0f}, {n:.0f}) is far from every way")
    if district is not None:
        inside = [district.distance(shapely.Point(p[1:3])) < 60 for p in todo]
        if not district.contains(shapely.Point(todo[0][1:3])) and district.distance(shapely.Point(todo[0][1:3])) > 40:
            say("the start lies in another district")
        if np.mean(inside) < 0.6:
            say(f"only {np.mean(inside):.0%} of the places lie in the district")

    for i, s in enumerate(t["steps"], 1):                          # circles for tricks must have room
        if s.get("area"):
            c = shapely.Point(flat(s["area"])).buffer(s["area"][3])
            taken = sum(c.intersection(zones[j][0]).area for j in tree.query(c, predicate="intersects")) / c.area
            if taken > 0.2:
                say(f"step {i}: {taken:.0%} of the circle is a place of respect")
    polys, htree, low = solid()
    for what, l, s in lines(t):
        g = shapely.LineString(l)
        j = [k for k in htree.query(g, predicate="intersects") if low[k] < 2.5]
        cross = sum(g.intersection(polys[k]).length for k in j)
        if cross > (STATION if "rival" in what else 1.0) and not roof:
            say(f"{what} goes {cross:.0f} m through houses")
        p = R.along(l, 10.0)
        h = np.asarray(P.height(p[:, 0], p[:, 1]))
        if len(h) > 3 and "rival" not in what:
            grade = (h[2:] - h[:-2]) / np.maximum(1, np.hypot(*(p[2:] - p[:-2]).T))
            grade[shapely.intersects_xy(decks(shapely.LineString(l)), p[1:-1, 0], p[1:-1, 1])] = 0.0
            if (grade.max() > STEEP or grade.min() < -STAIRS) and not roof:
                notes.append(f"{what} is steep: {grade.max():.0%} up, {-grade.min():.0%} down")
            if (s["kind"] == "race" or s.get("time")) and grade.max() > UPHILL:
                notes.append(f"{what} climbs {grade.max():.0%} against the clock")
            for (e, n), q in leaning(p, decks(shapely.LineString(l)))[:1] if not roof else []:
                notes.append(f"{what} lies on the side of a slope at {e:.0f}, {n:.0f}: {q:.0%} across")
    for i, s in enumerate(t["steps"], 1):
        way = np.array([flat(p) for p in s["path"]]) if s.get("path") else None
        if s.get("time") and s["time"] < ride(way, EASY) * 1.08:
            say(f"step {i}: {s['time']} s are too few")
        if s["kind"] == "race":
            q = s["rival"]["seconds"] / ride(way, EASY)
            if not FAIR[0] <= q <= FAIR[1]:
                say(f"step {i}: the rival needs {q:.2f} times as long as a slow player")
            if s["rival"]["speed"] > TOP[s["rival"]["vehicle"]]:
                say(f"step {i}: a {s['rival']['vehicle']} with {s['rival']['speed']} m/s")
        if s["kind"] == "go" and not (s.get("strict") or s.get("combo") or s.get("speed")):
            near = [j for j, q in enumerate(s["gates"][1:SKIP + 1], 2) if way is not None and np.hypot(q[0] - way[0][0], -q[2] - way[0][1]) < s.get("r", 5.5) + 4]
            if near:
                say(f"step {i}: gate {near[0]} lies where the step begins")
        if s["kind"] == "slide":
            n = sum(R.length([flat(p) for p in l]) for l in s["lines"])
            if n < s["metres"] * 1.5:
                say(f"step {i}: {n:.0f} m to slide on for {s['metres']} m")
        if s["kind"] == "collect" and s.get("need", 0) > len(s["spots"]):
            say(f"step {i}: more needed than there is")
    seconds = sum(T.easy(s, EASY) for s in t["steps"])
    if t["district"] and not SHORT <= seconds <= LONG:
        say(f"takes {seconds:.0f} s")
    return bad, notes


def zones_():
    import respect
    z = [(shapely.make_valid(g), n or k) for k, n, g in respect.collect()]
    return z, STRtree([x[0] for x in z])


def everything(only=()):
    """-> number of problems"""
    import districts
    out, all_ = districts.outlines(), T.build()
    zones, tree = zones_()
    count = 0
    for t in all_:
        if only and t["id"] not in only:
            continue
        bad, notes = check(t, out.get(t["district"]), zones, tree)
        for q in all_:
            d = np.hypot(q["start"][0] - t["start"][0], q["start"][2] - t["start"][2])
            if q["id"] < t["id"] and d < APART:
                bad.append(f"its mark is only {d:.0f} m from that of {q['id']}")
        count += len(bad)
        print(f"{t['id']:6}{t['title']:32}{'ok' if not bad else ''}", flush=True)
        for b in bad:
            print("       -", b)
        for b in notes:
            print("       note:", b)
    names = [k for k in out if sum(t["district"] == k for t in all_) != 3]
    if names and not only:
        count += 1
        print("not three tasks in", names)
    return count


if __name__ == "__main__":
    n = everything(sys.argv[1:])
    print(n, "problems")
    sys.exit(1 if n else 0)
