"""Small words to write tasks with: places on the map become steps with world coordinates (x = e, y, z = -n) and with fair times.

A step is a dictionary as game/mission_steps.js reads it.  Lines follow the streets of the map (routes.py) unless they are given as free points.
"""
from contextlib import contextmanager

import numpy as np

import places as P
import routes as R

# How fast one gets along: a player who only holds "forward", and one who knows the game (docs/reference.md, 8.3)
EASY, GOOD = 8.5, 13.0
PUSH, BRAKE, GRIP = 3.0, 6.0, 14.0                                 # m/s2: getting faster, slowing down, sideways in a curve
RIVAL = 1.6                                                        # m/s2: how fast a tram gains and loses speed
FASTEST = 40.0                                                     # m/s of a rival, or m/s2 sideways: more is not believable


# The way over a bridge: both ends of the deck and its height in the middle (metres above the sea, about).  The game looks for the real
# surface near every place; here it only has to be clear that the deck is meant and not the river.
BRIDGES = {"Szabadság híd": ((976, -1455), (1243, -1252), 109.0)}
_over = []


@contextmanager
def over(name):
    """Places inside of this lie on the bridge as long as they are between its ends."""
    _over.append(BRIDGES[name])
    yield
    _over.pop()


def ground(e, n):
    h = float(P.height(e, n))
    if _over:
        a, b, top = _over[-1]
        d = np.subtract(b, a)
        t = float(np.dot(np.subtract((e, n), a), d) / np.dot(d, d))
        if 0 < t < 1:
            ends = [float(P.height(*q)) for q in (np.subtract(a, d * 0.03), np.add(b, d * 0.03))]
            h = ends[0] + (ends[1] - ends[0]) * t + (top - sum(ends) / 2) * 4 * t * (1 - t)
    return round(h, 1)


def spot(e, n, toward=None, up=0.0):
    """[x, y, z] or, with a direction, [x, y, z, yaw]"""
    out = [round(e, 1), round(ground(e, n) + up, 1), round(-n, 1)]
    if toward is not None:
        out.append(round(float(np.arctan2(toward[0] - e, toward[1] - n)), 2))
    return out


def free(e, n):
    """The nearest place on a street or path: for things that stand on or beside a house."""
    return R.graph().nearest((e, n))[3]


def on_paths(park, points):
    """The nearest places on the paths inside a park (its name on the map): things that shall not end up on the street beside it."""
    import shapely
    area = P.one(park, kinds=("areas",))[3].buffer(-1.5)
    ways = [shapely.LineString(w["xy"]) for w in P.osm()["ways"].values() if R.usable(w["tags"]) and w["tags"]["highway"] != "steps" and len(w["xy"]) > 1]
    ways = shapely.union_all([w.intersection(area) for w in ways if w.intersects(area)])
    out = []
    for p in points:
        q = ways.interpolate(ways.project(shapely.Point(p)))
        out.append((q.x, q.y))
    return out


def shore(keys, room, begin, end=None, clip=None, clockwise=True):
    """The way round a lake (numbers of its areas on the map), `room` metres from the water, from the place nearest to `begin` to the one nearest to `end`."""
    import shapely
    g = shapely.union_all([P.osm()["areas"][k]["geom"] for k in keys]).buffer(1.5).buffer(-1.5)          # a lake drawn in two pieces
    if clip:
        g = max(shapely.get_parts(g.intersection(shapely.box(*clip))), key=lambda x: x.area)
    ring = shapely.Polygon(g.buffer(6).buffer(room - 6).exterior).exterior.simplify(0.8)
    ring = shapely.reverse(ring) if ring.is_ccw == clockwise else ring
    c = np.array(ring.coords[:-1])
    i = int(np.argmin(np.hypot(*(c - begin).T)))
    c = np.vstack([np.roll(c, -i, axis=0), c[i:i + 1]])
    if end is not None:
        c = c[:int(np.argmin(np.hypot(*(c - end).T))) + 1]
    return c


def world(line, up=0.0):
    return [spot(e, n, up=up) for e, n in line]


def cut(line, a, b):
    """The part of a line between a and b metres."""
    import shapely
    from shapely.ops import substring
    return np.array(substring(shapely.LineString(line), a, b).coords)


def at(line, s):
    """Point and direction after s metres; negative: from the end."""
    import shapely
    g = shapely.LineString(line)
    s = g.length + s if s < 0 else s
    p, q = g.interpolate(max(0, min(s, g.length - 1))), g.interpolate(min(g.length, s + 4))
    if s >= g.length - 1:
        p, q = g.interpolate(g.length), g.interpolate(g.length)
        b = g.interpolate(g.length - 4)
        return (p.x, p.y), (p.x * 2 - b.x, p.y * 2 - b.y)
    return (p.x, p.y), (q.x, q.y)


def weave(line, every, side):
    """A line that swings `side` metres to the left and to the right of another one.  -> (line, metres along it where it is farthest out)"""
    n = R.length(line)
    k = max(2, round(n / every))
    out = [at(line, 0)[0]]
    for i in range(k):
        p, q = at(line, n * (i + 0.5) / k)
        d = np.array(q) - p
        d = d / np.hypot(*d) * side * (1 if i % 2 else -1)
        out.append((p[0] + d[1], p[1] - d[0]))
    out.append(at(line, n)[0])
    out = np.array(out)
    return out, [R.length(out[:i + 2]) for i in range(k)]


def brink(line, reach, side=1, every=10, drop=0.4, room=2.0, least=30):
    """Lines along the end of the level ground beside a way, at most `reach` metres to its left (side 1) or right (-1).  The map has one line for the wall of
    the castle, but the terrain makes a slope of it: that line lies three to six metres below the people who walk behind the wall.
    Left out: places where less than `room` metres are level, and pieces shorter than `least` metres."""
    n = R.length(line)
    steps = np.arange(0, n, every)
    way, wide = [], []
    for s in steps:
        p, q = (np.array(x) for x in at(line, s))
        across = (q - p)[::-1] * (-side, side) / np.hypot(*(q - p))
        level = [d for d in np.arange(0.5, reach + 0.1, 0.5) if ground(*(p + across * d)) < ground(*p) - drop]
        way.append((p, across))
        wide.append(level[0] - 0.5 if level else reach)
    wide = np.array(wide)
    calm = np.array([np.median(wide[max(0, i - 1):i + 2]) for i in range(len(wide))])          # single bumps do not bend the line
    calm = np.minimum([calm[max(0, i - 2):i + 3].mean() for i in range(len(calm))], wide)
    calm = np.array([calm[max(0, i - 1):i + 2].mean() for i in range(len(calm))])
    out, piece = [], []
    for (p, across), d in zip(way, calm):
        if d >= room:
            piece.append(tuple(p + across * d))
        if d < room or p is way[-1][0]:
            if len(piece) > 1 and R.length(piece) >= least:
                out.append(R.tidy(piece))
            piece = []
    return out


def on(line, s, up=0.0):
    p, q = at(line, s)
    return spot(*p, toward=q, up=up)


def ride(line, base):
    """Seconds for a line, starting from rest, with hills and curves."""
    p = R.along(line, 8.0)
    d = np.hypot(*np.diff(p, axis=0).T)
    h = P.height(p[:, 0], p[:, 1])
    h = np.convolve(np.pad(h, 2, mode="edge"), np.ones(5) / 5, "valid")
    grade = np.diff(h) / np.maximum(d, 0.1)
    top = np.where(grade > 0, np.maximum(2.5, base * (1 - 3.3 * grade)), base + (21 - base) * np.minimum(1, -grade / 0.1))
    v = np.minimum(top, np.sqrt(GRIP / np.maximum(bend(p, 8.0, 1), 1e-4))[:-1]).clip(3.5)
    for i in range(len(v) - 2, -1, -1):
        v[i] = min(v[i], np.sqrt(v[i + 1] ** 2 + 2 * BRAKE * d[i]))
    now, t = 0.0, 0.0
    for i in range(len(v)):
        new = min(v[i], np.sqrt(now ** 2 + 2 * PUSH * d[i]))
        t += d[i] / max(1.0, (now + new) / 2)
        now = new
    return float(t)


# ---- steps ----
def go(text, line, every=70, first=None, gates=None, clock=False, slack=1.12, r=None, up=None, **kw):
    """Along a line, a gate every so many metres.  clock: a limit that a player who only holds "forward" can just keep."""
    n = R.length(line)
    marks = gates or [*np.arange(first or every, n - every * 0.6, every), n]
    s = {"kind": "go", "text": text, "path": world(line), "gates": [on(line, m) for m in marks], **kw}
    if clock:
        s["time"] = round(ride(line, EASY) * slack + 4)
        s["from"] = on(line, 0)
    if s.get("combo"):
        s["from"] = on(line, 0)
    if r:
        s["r"] = r
    if up:
        s["up"] = up
    return s


def tricks(text, e, n, r, **want):
    extra = {k: want.pop(k) for k in ("time",) if k in want}
    return {"kind": "tricks", "text": text, "area": [*spot(e, n), r], "want": want, **extra}


def slide(text, lines, metres, edge="rail", rail=False, up=0.9, **kw):
    """lines lie on the ground; the game looks for the real ground there and puts the edge `up` metres above it."""
    return {"kind": "slide", "text": text, "lines": [world(l) for l in lines], "up": up, "metres": metres, "edge": edge, **({"rail": True} if rail else {}), **kw}


def collect(text, points, need=None, path=None, **kw):
    if path is not None:
        kw["path"] = world(path)
    return {"kind": "collect", "text": text, "spots": [spot(*p) for p in points], **({"need": need} if need else {}), **kw}


def bend(p, step, reach=3):
    """1 / radius at points that lie `step` metres apart, measured over `reach` steps to both sides: the map draws curves with corners."""
    n, out = len(p), np.zeros(len(p))
    for i in range(reach, n - reach):
        a, b = p[i] - p[i - reach], p[i + reach] - p[i]
        out[i] = abs((np.arctan2(*b) - np.arctan2(*a) + np.pi) % (2 * np.pi) - np.pi) / (reach * step)
    return out


def limits(line, top, grip, push=RIVAL, step=5.0):
    """Highest speed of a rival every `step` metres when it slows down for curves (the same rule as in game/mission_steps.js)."""
    p = R.along(line, step)
    v = np.full(len(p), float(top))
    if grip:
        v = np.minimum(v, np.sqrt(grip / np.maximum(bend(p, step), 1e-4)))
        for i in range(len(v) - 2, -1, -1):
            v[i] = min(v[i], np.sqrt(v[i + 1] ** 2 + 2 * push * step))
    return v


def run(line, top, wait, stops, grip=0, push=None):
    """Seconds that a rival needs for its line: a copy of Race.run in game/mission_steps.js."""
    n, v, s, t, dt, push = R.length(line), 0.0, 0.0, 0.0, 1 / 30, push or RIVAL
    lim, stops = limits(line, top, grip, push), [list(x) for x in stops]
    while s < n and t < 1200:
        t += dt
        if wait > 0:
            wait -= dt
            continue
        room = (stops[0][0] if stops else 1e9) - s
        if room < 0.5 and v < 0.6:
            v, wait = 0.0, stops.pop(0)[1]
            continue
        v = min(lim[min(len(lim) - 1, int(s / n * (len(lim) - 1)))], v + push * dt, np.sqrt(max(0.2, 2 * push * max(0.0, room - 0.3))))
        s += v * dt
    return t


def race(text, rival, line, name, vehicle, seconds=None, stops=(), wait=1.5, goal=None, fair=0.97, top=None, push=None, **kw):
    """rival: its line.  line: the way of the player.  It gets the speed with which it needs `seconds`, or `fair` times as long as a player who only holds "forward".
    With `top` (its highest speed) it brakes for curves, and what is worked out is how well it holds the road."""
    seconds = seconds or ride(line, EASY) * fair
    need = lambda x: run(rival, top or x, wait, stops, x if top else 0, push)
    lo, hi = 0.3, FASTEST
    if need(hi) > seconds + 1:
        raise ValueError(f"{name} cannot do {R.length(rival):.0f} m in {seconds:.0f} s, only in {need(hi):.0f}")
    for _ in range(18):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if need(mid) > seconds else (lo, mid)
    grip = round(hi, 2) if top else 0
    r = {"path": world(rival), "speed": top or round(hi, 2), "name": name, "vehicle": vehicle, "wait": wait, "seconds": round(seconds)}
    if stops:
        r["stops"] = [[round(float(a)), b] for a, b in stops]
    if grip:
        r["grip"] = grip
    if push:
        r["push"] = push
    return {"kind": "race", "want": "beat", "text": text, "rival": r, "path": world(line), "goal": goal or on(line, R.length(line)), "from": on(line, 0), **kw}


def paint(text, line, width, **kw):
    return {"kind": "paint", "text": text, "path": world(line), "width": width, **kw}


def enemy(text, line):
    return {"kind": "enemy", "text": text, "enemy": world(line)}


def find(text, e, n, near, r=6, **kw):
    return {"kind": "find", "text": text, "at": spot(e, n), "near": [*spot(near[0], near[1]), near[2]], "r": r, **kw}
