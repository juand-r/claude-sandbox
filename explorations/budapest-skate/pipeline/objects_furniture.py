"""Street and park furniture that is mapped as points in OpenStreetMap, plus a few things set out by rule.

Gates and speed humps are not here: the ground step writes them.

Each group of things becomes one record array with the same fields (ITEM): place, direction, kind, size in metres, count,
source (0 mapped, 1 by rule), deck (1 = stands on a bridge). `dir` is where the front looks, in radians, counter-clockwise
from east: for a bench the view of the people who sit on it, for a cash point the way out of the wall.
"""
import pickle
import re
import sys
import time

import numpy as np
import shapely
from scipy.spatial import cKDTree

import objects_area as A
import objects_kerbs as K
import objects_lamps as L
import objects_osm as O
import objects_species as S
import objects_streets as T
import objects_traffic
import objects_trees
import objects_wires
from ground_sources import flat_fountain
from objects_fronts import Fronts

OUT = O.CACHE / "furniture.pkl"

ITEM = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("kind", "u1"), ("size", "f4"), ("count", "u1"), ("source", "u1"),
                 ("deck", "u1")])
STATUE = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("h", "f4"), ("kind", "u1"), ("importance", "u1"), ("name", "O"),
                   ("material", "O"), ("source", "u1"), ("deck", "u1")])

KINDS = {
    "bench": ("back", "flat", "stone", "table"),
    "bin": ("bin", "dog", "ash"),
    "bollard": ("steel", "stone", "rising", "block", "planter", "jersey"),
    "bike_stand": ("hoops", "wall_loops", "rack", "shed"),
    "bike_share": ("station", "area"),
    "post_box": ("post_box",),
    "drinking_fountain": ("tap", "bubbler"),
    "fountain": ("basin", "jets"),
    "playground": ("structure", "slide", "swing", "springy", "seesaw", "sandpit", "climbing", "carousel", "playhouse",
                   "trampoline", "balance", "zipwire", "roof"),
    "fitness": ("station",),
    "table_tennis": ("table",),
    "flag": ("bare", "hungary", "europe", "city", "advert", "other"),
    "atm": ("atm",),
    "machine": ("parking_meter", "tickets", "drinks", "other"),
    "hydrant": ("pillar", "ground"),
    "cabinet": ("power", "gas", "telecom", "other"),
    "phone": ("box", "post"),
    "parcel_locker": ("foxpost", "gls", "mpl", "packeta", "easybox", "alza", "other"),
    "container": ("glass", "paper", "plastic", "clothes", "rubbish"),
    "mirror": ("mirror",),
    "clock": ("clock",),
    "column": ("column", "billboard", "poster_box", "totem", "board"),
    "power_pole": ("concrete", "wood", "steel", "tower"),
    "cycle_barrier": ("cycle_barrier",),
    "info": ("board", "map", "guidepost", "terminal"),
    "charger": ("charger",),
    "toilet": ("cabin",),
}
CODE = {g: {k: i for i, k in enumerate(v)} for g, v in KINDS.items()}
STATUE_KINDS = ("statue", "bust", "equestrian", "plaque", "stone", "relief", "cross", "stolperstein", "war_memorial",
                "sculpture", "obelisk", "shrine", "mural", "animal")
STATUE_CODE = {k: i for i, k in enumerate(STATUE_KINDS)}
STATUE_HEIGHT = {"statue": 3.2, "bust": 2.0, "equestrian": 5.5, "plaque": 1.0, "stone": 1.3, "relief": 1.6, "cross": 3.0,
                 "stolperstein": 0.1, "war_memorial": 3.6, "sculpture": 2.8, "obelisk": 5.0, "shrine": 2.4, "mural": 8.0,
                 "animal": 1.8}

COMPASS = {k: i * 22.5 for i, k in enumerate(("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W",
                                             "WNW", "NW", "NNW"))}
POLE_SHARED = 1.3         # metres between a lamp and the power pole that carries it
TRUNK_FREE = 0.6          # metres between a trunk and a thing
CASH_DEPTH = 9.0          # metres; cash points deeper inside a house cannot be seen from the street
WALL_REACH = 3.0          # things that belong to a wall are pushed onto a house front this near
MOVE_MAX = 3.0            # a mapped point is moved by at most this much to stand clear of roads and houses
BOLLARD_STEP = 2.0
BOLLARD_SHIFT = 1.5       # metres; mapped bollards less deep in a carriageway are set behind its kerb
BOLLARD_BACK = 0.25       # metres behind the kerb
ON_LINE = 0.7             # metres; a bollard this near to the line of a street closes it
BOLLARD_STREETS = 0.45    # share of inner streets with a no-parking side that get a row of bollards


def heading(t, key="direction"):
    """Direction tag (degrees or compass letters) as an angle counter-clockwise from east, None when there is none."""
    v = t.get(key)
    if not v:
        return None
    v = re.split("[;,-]", v.strip())[0].strip()
    deg = COMPASS.get(v.upper(), T.number(v))
    return None if deg is None else float(np.radians(90 - deg))


class Setter:
    """Collects the things of one group and places them clear of everything that is in the way."""

    def __init__(self, layers, decks):
        self.layers, self.decks = layers, decks
        with open(objects_trees.OUT, "rb") as f:
            tree = pickle.load(f)["tree"]
        self.trunks = cKDTree(np.column_stack([tree["e"], tree["n"]]))

    def look(self, xy, order=("path", "road")):
        """Unit vectors to the nearest edge of the first layer in `order` that is near, and a mask."""
        out, known = np.zeros((len(xy), 2)), np.zeros(len(xy), bool)
        for name, reach in order:
            d, foot, normal, _ = self.layers[name].nearest(xy, reach)
            use = np.isfinite(d) & ~known
            out[use] = np.where((d[use] >= 0)[:, None], -normal[use], normal[use])
            known |= use
        return out, known

    def put(self, xy, kind, size, count, direction, clear, source=0, move=MOVE_MAX):
        """direction: angle or nan; nan is filled by the caller beforehand."""
        xy = np.asarray(xy, float).reshape(-1, 2)
        spot, ok = T.settle(self.layers, xy, clear, reach=5.0)
        ok &= np.hypot(*(spot - xy).T) <= move
        ok &= ~self.layers["house"].inside(spot)      # pushed out of one house into the next, or mapped on a roof
        if len(spot):
            spot, _ = T.step_aside(self.layers, spot, np.nan_to_num(np.broadcast_to(direction, len(spot))) + np.pi / 2, self.trunks, TRUNK_FREE)
        ok &= shapely.contains_xy(O.playable(), spot[:, 0], spot[:, 1])
        out = np.zeros(len(xy), ITEM)
        out["e"], out["n"] = spot.T
        out["dir"], out["kind"], out["size"], out["count"], out["source"] = direction, kind, size, np.clip(count, 0, 255), source
        out["deck"] = self.decks.inside(spot)
        return out[ok]

    def on_wall(self, xy, depth, reach=WALL_REACH):
        """Pushes points onto the nearest house front. Returns spots, outward angles and a mask of those near a wall."""
        d, foot, normal, _ = self.layers["house"].nearest(xy, reach)
        near = np.isfinite(d)
        spot = np.where(near[:, None], foot + normal * (np.asarray(depth) / 2 + 0.03)[..., None], xy)
        return spot, np.arctan2(normal[:, 1], normal[:, 0]), near


CLEAR = {"road": 0.35, "track": 0.45, "house": 0.2, "water": 0.25}


def nodes(select):
    pts = [(e, n, t) for _, e, n, t in O.load("points") if select(t)]
    return np.array([(e, n) for e, n, _ in pts], float).reshape(-1, 2), [t for *_, t in pts]


def spots(select):
    """Points and the middles of areas with the wanted tags."""
    xy, tags = nodes(select)
    more = [(g.representative_point(), t) for _, g, t in O.load("areas") if select(t) and t.get("building", "no") == "no"]
    if more:
        xy = np.concatenate([xy, [(p.x, p.y) for p, _ in more]])
        tags = tags + [t for _, t in more]
    return xy, tags


def angles(v):
    return np.arctan2(v[:, 1], v[:, 0])


def fill_random(direction, known, xy):
    """Things whose direction nobody knows get one that looks random but is the same on every run."""
    h = np.floor(np.abs(np.sin(xy[:, 0] * 12.9898 + xy[:, 1] * 78.233)) * 43758.5453 % 1 * 16) / 16
    return np.where(known, direction, h * 2 * np.pi)


def benches(s):
    xy, tags = nodes(lambda t: t.get("amenity") == "bench")
    kind = np.array([CODE["bench"]["stone"] if t.get("material", "") in ("stone", "concrete") else
                     CODE["bench"]["flat"] if t.get("backrest") == "no" else CODE["bench"]["back"] for t in tags])
    size = np.array([np.clip(T.number(t.get("length"), 0.62 * T.number(t.get("seats"), 3)), 0.6, 12) for t in tags])
    # A bench looks to the path beside it; at a wall it looks away from the wall, at a road away from the road.
    v, known = s.look(xy, (("path", 5.0),))
    d_wall, _, wall, _ = s.layers["house"].nearest(xy, 2.5)
    at_wall = np.isfinite(d_wall)
    v[at_wall], known[at_wall] = wall[at_wall], True
    d_road, _, off, _ = s.layers["road"].nearest(xy, 4.0)
    at_road = np.isfinite(d_road) & ~known
    v[at_road], known[at_road] = off[at_road], True
    view, wet = s.look(xy, (("water", 40.0),))
    v[wet & ~known], known[wet & ~known] = view[wet & ~known], True
    direction = fill_random(angles(v), known, xy)
    tagged = [heading(t) for t in tags]
    direction = np.array([d if a is None else a for a, d in zip(tagged, direction)])
    out = [s.put(xy, kind, size, 1, direction, CLEAR | {"path": 0.45})]
    # Benches drawn as lines: along the line, looking to the path.
    lines = [(p, t) for _, p, _, t in O.load("lines") if t.get("amenity") == "bench" and "highway" not in t]
    mid = np.array([shapely.LineString(p).interpolate(0.5, normalized=True).coords[0] for p, _ in lines])
    along = np.array([p[-1] - p[0] for p, _ in lines])
    ln = np.hypot(*along.T)
    v, _ = s.look(mid, (("path", 6.0),))
    side = np.column_stack([-along[:, 1], along[:, 0]]) / np.maximum(ln, 0.1)[:, None]
    side = np.where(((side * v).sum(1) < 0)[:, None], -side, side)
    out.append(s.put(mid, CODE["bench"]["flat"], np.clip(ln, 0.6, 12), 1, angles(side), {"road": 0.3, "house": 0.1}))
    xy, tags = nodes(lambda t: t.get("leisure") == "picnic_table")
    v, known = s.look(xy, (("path", 8.0),))
    out.append(s.put(xy, CODE["bench"]["table"], 1.8, 1, fill_random(angles(v), known, xy), CLEAR | {"path": 0.9}))
    return np.concatenate(out)


def bins(s):
    xy, tags = nodes(lambda t: t.get("amenity") in ("waste_basket", "waste_disposal"))
    kind = [CODE["bin"]["dog" if "dog" in t.get("waste", "") else "ash" if t.get("waste") == "cigarettes" else "bin"] for t in tags]
    v, known = s.look(xy, (("path", 5.0), ("road", 5.0)))
    return s.put(xy, kind, 0.9, 1, fill_random(angles(v), known, xy), CLEAR | {"path": 0.25})


def toward_street(s, xy, tags):
    """For things beside a street: they look away from the carriageway, to the people on the pavement."""
    d, _, off, _ = s.layers["road"].nearest(xy, 8.0)
    known = np.isfinite(d)
    v, on_path = s.look(xy, (("path", 8.0),))
    out = fill_random(np.where(known, angles(off), angles(v)), known | on_path, xy)
    return np.array([d if (a := heading(t)) is None else a for t, d in zip(tags, out)])


def behind_kerb(s, ways, xy):
    """Mapped bollards near the edge of a carriageway go behind the kerb: they mark it, and the drawn road is a little wider than the
    real one. Bollards on the line of a street or path stay, because they close it, and so do those far out on the road.
    ways: search index of these lines."""
    xy = np.asarray(xy, float).reshape(-1, 2)
    d, foot, normal, _ = s.layers["road"].nearest(xy, BOLLARD_SHIFT)
    closing = np.zeros(len(xy), bool)
    closing[ways.query(shapely.points(xy), predicate="dwithin", distance=ON_LINE)[0]] = True
    move = (d < 0) & np.isfinite(d) & ~closing
    return np.where(move[:, None], foot + normal * BOLLARD_BACK, xy)


def bollards(s, ways, kerbs, places):
    c = CODE["bollard"]
    word = {"bollard": "steel", "block": "block", "jersey_barrier": "jersey", "planter": "planter"}
    xy, tags = spots(lambda t: t.get("barrier") in word or t.get("man_made") == "planter")
    kind = [c["planter"] if t.get("man_made") == "planter" else c["rising"] if t.get("bollard") == "rising" else
            c["stone"] if t.get("material") in ("stone", "concrete") and t["barrier"] == "bollard" else c[word[t["barrier"]]] for t in tags]
    lines = shapely.STRtree([shapely.LineString(p) for _, p, _, t in O.load("lines") if "highway" in t])
    out = [s.put(behind_kerb(s, lines, xy), kind, 0.9, 1, toward_street(s, xy, tags), {"house": 0.15, "track": 0.4})]
    for _, p, _, t in O.load("lines"):
        if t.get("barrier") == "bollard":
            q, _, _ = T.along(p, BOLLARD_STEP)
            out.append(s.put(behind_kerb(s, lines, q), c["steel"], 0.9, 1, 0.0, {"house": 0.15, "track": 0.4}))
    # By rule: rows along the kerb of inner streets where parking is forbidden on that side.
    mouth = K.distance_to_mouth(kerbs)
    middle = np.array([w[1][len(w[1]) // 2] for w in ways], float)
    inner = A.housing(middle, places.around) == A.PLACES["court"]
    chosen = np.zeros((len(ways), 2), bool)
    for i, (wid, _, _, t) in enumerate(ways):
        if inner[i] and T.road_class(t) in ("residential", "living_street", "unclassified", "tertiary") and not T.on_deck(t):
            if L.steady_share(t.get("name", str(wid)), "bollard") < BOLLARD_STREETS:
                chosen[i] = [T.parking_side(t, side)[0] == "no" for side in ("left", "right")]
    k = np.flatnonzero(kerbs["ok"] & chosen[kerbs["way"], (kerbs["side"] < 0).astype(int)] & (kerbs["wall"] > 1.5) & (kerbs["wall"] < 7)
                       & (mouth > 1.5) & (kerbs["median"] == 0))
    spot = kerbs["foot"][k] + kerbs["normal"][k] * 0.35
    crossing = shapely.STRtree(shapely.points(nodes(lambda t: t.get("highway") in ("crossing", "bus_stop"))[0]))
    i, _ = crossing.query(shapely.points(spot), predicate="dwithin", distance=7.0)
    free = np.ones(len(spot), bool)
    free[i] = False
    apart = K.Spread(6.0)
    free &= np.array([apart.offer(*q, 1.7) for q in spot], bool)
    row = s.put(spot[free], c["steel"], 0.9, 1, np.arctan2(kerbs["normal"][k][free, 1], kerbs["normal"][k][free, 0]),
                {"road": 0.3, "house": 0.3, "track": 0.5}, 1, 0.6)
    out.append(row)
    print(f"bollards: {len(row)} by rule")
    return np.concatenate(out)


def bikes(s):
    c = CODE["bike_stand"]
    xy, tags = spots(lambda t: t.get("amenity") == "bicycle_parking")
    kind = [c["wall_loops"] if t.get("bicycle_parking") == "wall_loops" else c["rack"] if t.get("bicycle_parking") in ("rack", "ground_slots")
            else c["shed"] if t.get("bicycle_parking") in ("shed", "lockers", "building") else c["hoops"] for t in tags]
    places = np.array([np.clip(T.number(t.get("capacity"), 6), 1, 80) for t in tags])
    stand = s.put(xy, kind, 0.8, np.ceil(places / 2), toward_street(s, xy, tags), CLEAR | {"path": 0.6})
    c = CODE["bike_share"]
    xy, tags = nodes(lambda t: t.get("amenity") == "bicycle_rental" and t.get("bicycle_rental") != "shop")
    share = s.put(xy, [c["area" if t.get("bicycle_rental") == "dropoff_point" else "station"] for t in tags], 0.8,
                  [np.clip(T.number(t.get("capacity"), 15), 4, 40) for t in tags], toward_street(s, xy, tags), CLEAR)
    return stand, share


def simple(s, group, select, kind_of, size, clear=None, areas=False, look=toward_street):
    xy, tags = (spots if areas else nodes)(select)
    c = CODE[group]
    return s.put(xy, [c[kind_of(t)] for t in tags], [size(t) if callable(size) else size for t in tags], 1, look(s, xy, tags),
                 clear or CLEAR)


def on_walls(s, group, select, kind_of, size, depth, only_wall=False):
    """Things that stand at a house front when one is near, else free with their front to the pavement."""
    xy, tags = nodes(select)
    c = CODE[group]
    spot, out, near = s.on_wall(xy, np.full(len(xy), depth))
    # A front onto a courtyard or passage is fine too, but a point deep inside a house has no wall to stand at.
    free = toward_street(s, xy, tags)
    keep = near | (not only_wall)
    kind = np.array([c[kind_of(t)] for t in tags])
    a = s.put(spot[near], kind[near], size, 1, out[near], {"road": 0.2, "track": 0.3}, move=1.5)
    rest = keep & ~near
    return np.concatenate([a, s.put(xy[rest], kind[rest], size, 1, free[rest], CLEAR)])


def cash_points(s):
    """Cash points are set into the street front of the bank or shop that they are mapped in. Those deep inside are left out."""
    fronts = Fronts()
    xy, tags = nodes(lambda t: t.get("amenity") == "atm")
    house, _ = fronts.house_at(xy, WALL_REACH)
    out = []
    for q, h, t in zip(xy, house, tags):
        i = fronts.choose(h, q, far=0.1) if h >= 0 else -1
        if i < 0 or t.get("indoor") == "yes" and t.get("access") != "yes" and t.get("opening_hours") != "24/7":
            continue
        at, _ = fronts.on_wall(i, q, 0.6)
        spot = fronts.point(i, at)
        if np.hypot(*(spot - q)) < CASH_DEPTH:
            out.append((*(spot + fronts.normal[i] * 0.05), angles(fronts.normal[i][None])[0]))
    a = np.array(out)
    keep = K.Spread(5.0)
    keep = np.array([keep.offer(x, y, 0.9) for x, y in a[:, :2]])
    wall = s.put(a[keep, :2], 0, 1.0, 1, a[keep, 2], {"road": 0.2}, move=0.5)
    alone = house < 0
    free = toward_street(s, xy[alone], [t for t, k in zip(tags, alone) if k])
    return np.concatenate([wall, s.put(xy[alone], 0, 1.0, 1, free, CLEAR)])


def parcel_brand(t):
    b = (t.get("brand", "") + t.get("operator", "")).lower()
    for word, k in (("foxpost", "foxpost"), ("gls", "gls"), ("mpl", "mpl"), ("posta", "mpl"), ("packeta", "packeta"), ("z-box", "packeta"),
                    ("easybox", "easybox"), ("sameday", "easybox"), ("alza", "alza")):
        if word in b:
            return k
    return "other"


def flag_kind(t):
    s = S.plain(" ".join(t.get(k, "") for k in ("flag:name", "country", "subject", "flag:type", "flag:wikidata")))
    if "hungar" in s or "magyar" in s or re.search(r"\bhu\b|\bhun\b|q81970", s):
        return "hungary"
    if "europ" in s or re.search(r"\beu\b|q122482", s):
        return "europe"
    if "budapest" in s or "varos" in s or "municipal" in s or "governmental" in s:
        return "city"
    return "advert" if "advertis" in s or "company" in s or t.get("operator") else "bare"


def containers(s):
    """Recycling points become a row of one container for each material."""
    c = CODE["container"]
    xy, tags = nodes(lambda t: t.get("amenity") == "recycling" and t.get("recycling_type") != "centre")
    rows, kinds, face = [], [], toward_street(s, xy, tags)
    for q, t, a in zip(xy, tags, face):
        have = [k for k, keys in (("glass", ("glass", "glass_bottles")), ("paper", ("paper", "cardboard", "paper_packaging")),
                                  ("plastic", ("plastic", "plastic_bottles", "plastic_packaging", "cans", "scrap_metal")),
                                  ("clothes", ("clothes", "shoes"))) if any(t.get(f"recycling:{x}") == "yes" for x in keys)]
        have = have or ["glass", "paper", "plastic"]
        side = np.array([-np.sin(a), np.cos(a)])
        for i, k in enumerate(have):
            rows.append((*(q + side * 1.75 * (i - (len(have) - 1) / 2)), a))
            kinds.append(c[k])
    rows = np.array(rows)
    out = s.put(rows[:, :2], kinds, 1.5, 1, rows[:, 2], CLEAR | {"road": 0.8, "house": 0.8})
    xy, tags = nodes(lambda t: t.get("amenity") == "waste_disposal")
    return np.concatenate([out, s.put(xy, c["rubbish"], 1.3, 1, toward_street(s, xy, tags), CLEAR | {"road": 0.6, "house": 0.6})])


PLAY = {"structure": "structure", "slide": "slide", "swing": "swing", "basketswing": "swing", "springy": "springy",
        "seesaw": "seesaw", "sandpit": "sandpit", "climbingframe": "climbing", "climbing": "climbing", "roundabout": "carousel",
        "playhouse": "playhouse", "trampoline": "trampoline", "balancebeam": "balance", "zipwire": "zipwire", "roof": "roof"}
PLAY_SIZE = {"structure": 5.0, "slide": 3.5, "swing": 3.5, "springy": 0.9, "seesaw": 3.0, "sandpit": 4.0, "climbing": 3.0,
             "carousel": 1.8, "playhouse": 1.8, "trampoline": 2.0, "balance": 3.0, "zipwire": 20.0, "roof": 4.0}
PLAY_SET = ("structure", "swing", "springy", "slide", "sandpit", "springy", "seesaw", "climbing", "carousel", "swing")


def playgrounds(s, rng):
    c = CODE["playground"]
    xy, tags = spots(lambda t: t.get("playground") in PLAY and t.get("leisure") != "playground")
    names = [PLAY[t["playground"]] for t in tags]
    out = [s.put(xy, [c[k] for k in names], [PLAY_SIZE[k] for k in names], 1, fill_random(np.zeros(len(xy)), np.zeros(len(xy), bool), xy),
                 {"road": 0.8, "house": 0.8, "water": 0.5})]
    # Playgrounds without mapped equipment get a usual set, spread over the ground.
    index = shapely.STRtree(shapely.points(xy))
    rows = []
    for wid, g, t in O.load("areas"):
        if t.get("leisure") != "playground" or t.get("playground") or g.area < 60:
            continue
        if len(index.query(g, predicate="contains")) >= 2:
            continue
        yard = g.buffer(-2.2)
        if yard.is_empty:
            yard = g.buffer(-1.0)
        want = int(np.clip(g.area / 80, 3, 10))
        e0, n0, e1, n1 = yard.bounds if not yard.is_empty else (0, 0, 0, 0)
        apart = K.Spread(6.0)
        shapely.prepare(yard)
        for x, y in rng.uniform((e0, n0), (e1, n1), (60 * want, 2)):
            if len(apart.grid) and sum(map(len, apart.grid.values())) >= want:
                break
            if shapely.contains_xy(yard, x, y) and apart.free(x, y, 5.0):
                k = PLAY_SET[sum(map(len, apart.grid.values()))]
                apart.add(x, y)
                rows.append((x, y, c[k], PLAY_SIZE[k], rng.random() * 2 * np.pi))
    a = np.array(rows)
    out.append(s.put(a[:, :2], a[:, 2], a[:, 3], 1, a[:, 4], {"road": 0.8, "house": 0.8, "water": 0.5, "path": 0.8}, 1))
    return np.concatenate(out)


def fountains(s):
    c = CODE["fountain"]
    rows, names = [], []
    drawn = [(g, t) for _, g, t in O.load("areas") if t.get("amenity") == "fountain"]
    index = shapely.STRtree([g for g, _ in drawn])
    for g, t in drawn:
        p = g.representative_point()
        rows.append((p.x, p.y, c["jets" if flat_fountain(t) else "basin"], 2 * np.sqrt(g.area / np.pi)))
        names.append(t.get("name", ""))
    for _, e, n, t in O.load("points"):
        if t.get("amenity") == "fountain" and t.get("fountain") != "drinking" and len(index.query(shapely.Point(e, n).buffer(3), "intersects")) == 0:
            rows.append((e, n, c["jets" if flat_fountain(t) else "basin"], np.clip(T.number(t.get("diameter"), 3.0), 0.8, 40)))
            names.append(t.get("name", ""))
    a = np.array(rows)
    dtype = np.dtype(ITEM.descr + [("name", "O")])
    out = np.zeros(len(a), dtype)
    out["e"], out["n"], out["kind"], out["size"], out["name"], out["count"] = a[:, 0], a[:, 1], a[:, 2], a[:, 3], names, 1
    return out[shapely.contains_xy(O.playable(), a[:, 0], a[:, 1])]


def statue_kind(t):
    m, art = t.get("memorial", ""), t.get("artwork_type", "")
    text = S.plain(" ".join(t.get(k, "") for k in ("name", "memorial", "artwork_type", "description", "inscription")))
    if t.get("historic") == "wayside_cross" or m == "cross" or t.get("man_made") == "cross":
        return "cross"
    if t.get("historic") == "wayside_shrine":
        return "shrine"
    if t.get("statue") in ("equestrian", "animal"):
        return t["statue"]
    if "lovasszobor" in text or "equestrian" in text or "lovas szob" in text:
        return "equestrian"
    if "stolperstein" in m or "botlatoko" in text:
        return "stolperstein"
    for word in ("plaque", "bust", "relief", "obelisk", "war_memorial", "mural"):
        if m == word or art == word:
            return word
    if m in ("stone", "stele") or art in ("stone", "stele"):
        return "stone"
    if art == "mosaic":
        return "mural"
    if m == "statue" or art == "statue" or "szobor" in text:
        return "statue"
    if "mellszobor" in text:
        return "bust"
    if "emlektabla" in text or "tabla" in text:
        return "plaque"
    return "sculpture" if art or m == "sculpture" else "stone"


def statues(s):
    def wanted(t):
        if t.get("indoor", "no") != "no" or min(T.number(t.get(k), 0) for k in ("level", "layer")) < 0 or t.get("location") == "underwater":
            return False
        return t.get("historic") in ("memorial", "monument", "wayside_cross", "wayside_shrine") or (
            t.get("tourism") == "artwork" and t.get("artwork_type") not in ("fountain", "graffiti")) or t.get("man_made") in ("obelisk", "cross")
    xy, tags = spots(wanted)
    kind = [statue_kind(t) for t in tags]
    flat = np.isin(kind, ["plaque", "relief", "mural"])
    spot, wall, near = s.on_wall(xy, np.full(len(xy), 0.06), 4.0)
    v, known = s.look(xy, (("path", 12.0), ("road", 25.0)))
    direction = fill_random(angles(v), known, xy)
    rows = []
    stumble = np.array([k == "stolperstein" for k in kind])       # small plates in the pavement in front of the door
    fixed, ok = T.settle(s.layers, xy, {"road": np.where(stumble, 0.15, 0.5), "track": 0.6, "house": np.where(stumble, 0.12, 0.4)}, reach=5.0)
    ok &= np.hypot(*(fixed - xy).T) < 4.0
    decks = s.decks.inside(fixed)
    for i, t in enumerate(tags):
        k = kind[i]
        if flat[i] and near[i]:
            q, a, good = spot[i], wall[i], True
        else:
            q, a, good = fixed[i], direction[i], ok[i]
        if not good or not O.playable().contains(shapely.Point(q)):
            continue
        tagged = heading(t)
        a = tagged if tagged is not None and not (flat[i] and near[i]) else a
        fame = 20 * ("wikidata" in t) + 40 * ("wikipedia" in t) + 25 * (t.get("tourism") == "attraction") + 15 * (t.get("historic") == "monument") \
            + 10 * ("name" in t) + 5 * ("artist_name" in t)
        h = np.clip(T.number(t.get("height"), STATUE_HEIGHT[k]), 0.1, 40)
        rows.append((*q, a, h, STATUE_CODE[k], min(fame, 100), t.get("name", t.get("inscription", ""))[:90], t.get("material", ""), 0, int(decks[i])))
    a = np.array(rows, STATUE)
    return a[~s.layers["house"].inside(np.column_stack([a["e"], a["n"]])) | (a["deck"] == 1)]


def columns(s, net_look):
    c = CODE["column"]
    xy, tags = nodes(lambda t: t.get("advertising") in ("column", "billboard", "poster_box", "totem", "board", "screen"))
    kind = np.array([c.get(t["advertising"], c["billboard"]) for t in tags])
    size = np.array([{0: 1.4, 1: 5.0, 2: 1.4, 3: 1.2, 4: 1.6}[int(k)] for k in kind])
    # Large boards look at the drivers: against the direction of the nearest traffic, a little turned to the road.
    face = net_look(xy)
    direction = np.array([f if (a := heading(t)) is None else a for t, f in zip(tags, face)])
    board = kind == c["billboard"]
    spot, wall, near = s.on_wall(xy, np.full(len(xy), 0.15), 1.6)
    flat = board & near
    direction[flat] = wall[flat]
    free = ~flat
    a = s.put(spot[flat], kind[flat], size[flat], 1, direction[flat], {"road": 0.3})
    margin = np.where(kind == c["column"], 0.75, 0.9)
    b = s.put(xy[free], kind[free], size[free], 1, direction[free],
              {"road": np.where(board, 1.4, margin)[free], "track": 0.8, "house": np.where(board, 0.6, 0.75)[free], "water": 0.3})
    return np.concatenate([a, b])


def posts(but=()):
    """Places of everything that stands in the street on a trunk or post: trees, lamps, lights, signs, masts, furniture."""
    d = {}
    for path in (objects_trees.OUT, objects_traffic.OUT, objects_wires.OUT, OUT):
        with open(path, "rb") as f:
            d |= pickle.load(f)
    with open(L.OUT, "rb") as f:
        lamp = pickle.load(f)
    d["lamp"] = lamp[~np.isin(lamp["kind"], [L.KINDS[k] for k in ("wire", "wall", "wall_lantern")])]
    flat = ("crossing", "span")
    return np.concatenate([np.column_stack([v["e"], v["n"]]) for k, v in d.items()
                           if isinstance(v, np.ndarray) and k not in flat and k not in but]).astype(float)


def build():
    t0 = time.time()
    layers, _ = T.load()
    ways, kerbs = K.load()
    places = A.Places(layers)
    s = Setter(layers, L.bridges(O.load("lines")))
    rng = np.random.default_rng(20261224)

    def face_traffic(xy):
        """Against the traffic on the nearest lane (drivers keep to the right)."""
        way, _, along = K.nearest_street(ways, xy, 40.0)
        _, foot, _, _ = layers["road"].nearest(xy, 40.0)
        left = np.column_stack([-along[:, 1], along[:, 0]])
        on_left = ((xy - foot) * left).sum(1) > 0
        travel = np.where(on_left[:, None], -along, along)
        return np.where(way >= 0, angles(-travel), 0.0)

    d = {"bench": benches(s), "bin": bins(s), "bollard": bollards(s, ways, kerbs, places)}
    d["bike_stand"], d["bike_share"] = bikes(s)
    d["post_box"] = simple(s, "post_box", lambda t: t.get("amenity") == "post_box", lambda t: "post_box", 1.3)
    d["drinking_fountain"] = simple(s, "drinking_fountain", lambda t: t.get("amenity") in ("drinking_water", "water_point") or
                                    t.get("fountain") == "drinking", lambda t: "bubbler" if t.get("fountain") in ("bubbler", "drinking") else "tap", 1.0)
    d["fountain"] = fountains(s)
    d["playground"] = playgrounds(s, rng)
    d["fitness"] = simple(s, "fitness", lambda t: t.get("leisure") == "fitness_station", lambda t: "station", 3.0, areas=True)
    d["table_tennis"] = simple(s, "table_tennis", lambda t: t.get("leisure") == "pitch" and "table_tennis" in t.get("sport", ""),
                               lambda t: "table", 2.7, {"road": 1.5, "house": 1.0, "track": 1.0}, areas=True)
    d["flag"] = simple(s, "flag", lambda t: t.get("man_made") == "flagpole", flag_kind, lambda t: np.clip(T.number(t.get("height"), 7), 2, 40),
                       {"road": 0.3})
    d["atm"] = cash_points(s)
    d["machine"] = on_walls_or_kerb(s)
    kind = lambda t: "ground" if t.get("fire_hydrant:type") == "underground" else "pillar"
    # Covers of underground hydrants may lie in the carriageway, pillars never stand there.
    d["hydrant"] = np.concatenate([simple(s, "hydrant", lambda t: t.get("emergency") == "fire_hydrant" and kind(t) == what and
                                          t.get("fire_hydrant:type") in ("pillar", "underground", None), kind, 0.9, clear)
                                   for what, clear in (("pillar", {"road": 0.3, "house": 0.15, "track": 0.4}), ("ground", {"house": 0.15, "track": 0.3}))])
    d["cabinet"] = on_walls(s, "cabinet", lambda t: t.get("man_made") == "street_cabinet",
                            lambda t: next((k for k in ("power", "gas", "telecom") if k in t.get("utility", "") + t.get("street_cabinet", "")), "other"),
                            1.0, 0.4)
    d["phone"] = simple(s, "phone", lambda t: t.get("amenity") == "telephone", lambda t: "box" if t.get("covered") == "booth" or t.get("booth") else "post", 2.1)
    d["parcel_locker"] = on_walls(s, "parcel_locker", lambda t: t.get("amenity") == "parcel_locker", parcel_brand, 3.2, 0.6)
    d["container"] = containers(s)
    d["mirror"] = simple(s, "mirror", lambda t: t.get("highway") == "traffic_mirror", lambda t: "mirror", 0.7, {"road": 0.3, "house": 0.1},
                         look=lambda s_, xy, tags: np.array([a if (h := heading(t)) is None else h for t, a in zip(tags, face_traffic(xy))]))
    d["clock"] = simple(s, "clock", lambda t: t.get("amenity") == "clock" and t.get("support") in (None, "pole", "pedestal", "billboard"),
                        lambda t: "clock", 4.0)
    d["column"] = columns(s, face_traffic)
    d["power_pole"] = simple(s, "power_pole", lambda t: t.get("power") in ("pole", "tower", "portal"),
                             lambda t: "tower" if t["power"] != "pole" else "wood" if t.get("material") == "wood" else
                             "steel" if t.get("material") in ("steel", "metal") else "concrete",
                             lambda t: 9.0 if t["power"] == "pole" else np.clip(T.number(t.get("height"), 30), 12, 60), {"road": 0.4, "house": 0.2})
    # A lamp that stands at a pole of the power line is fixed to it: the lamp brings its own post.
    with open(L.OUT, "rb") as f:
        lamp = pickle.load(f)
    lamp = lamp[np.isin(lamp["kind"], [L.KINDS["pole"], L.KINDS["mast"]])]
    far = cKDTree(np.column_stack([lamp["e"], lamp["n"]])).query(np.column_stack([d["power_pole"]["e"], d["power_pole"]["n"]]))[0]
    double = (far < POLE_SHARED) & (d["power_pole"]["kind"] != CODE["power_pole"]["tower"])
    d["power_pole"] = d["power_pole"][~double]
    print(f"{int(double.sum())} power poles carry a lamp and are drawn as lamp posts")
    d["cycle_barrier"] = simple(s, "cycle_barrier", lambda t: t.get("barrier") == "cycle_barrier", lambda t: "cycle_barrier", 1.5, {"house": 0.1})
    d["info"] = simple(s, "info", lambda t: t.get("information") in ("board", "map", "guidepost", "terminal"), lambda t: t["information"], 1.8)
    d["charger"] = simple(s, "charger", lambda t: t.get("amenity") == "charging_station", lambda t: "charger", 1.6, areas=True)
    toilets = nodes(lambda t: t.get("amenity") == "toilets")
    free = ~layers["house"].inside(toilets[0])
    d["toilet"] = s.put(toilets[0][free], 0, 2.4, 1, toward_street(s, toilets[0][free], [t for t, k in zip(toilets[1], free) if k]),
                        CLEAR | {"road": 1.2, "house": 1.0})
    d["statue"] = statues(s)
    middle = np.column_stack([d["fountain"]["e"], d["fountain"]["n"]])
    d["fountain"] = d["fountain"][~layers["house"].inside(middle) & ~layers["road"].inside(middle)]
    with open(OUT, "wb") as f:
        pickle.dump(d, f, protocol=5)
    for k, a in d.items():
        names = KINDS.get(k, STATUE_KINDS)
        print(f"{k:18}{len(a):6}", {names[i]: int(c) for i, c in enumerate(np.bincount(a["kind"])) if c})
    print(f"{sum(map(len, d.values()))} things, {time.time() - t0:.0f} s")


def on_walls_or_kerb(s):
    """Parking meters stand at the kerb, other machines at a wall when one is near."""
    c = CODE["machine"]
    kind = lambda t: {"parking_tickets": "parking_meter", "public_transport_tickets": "tickets", "drinks": "drinks", "coffee": "drinks",
                      "sweets": "drinks"}.get(t.get("vending"), "other")
    xy, tags = nodes(lambda t: t.get("amenity") == "vending_machine")
    meters = np.array([kind(t) == "parking_meter" for t in tags])
    a = s.put(xy[meters], c["parking_meter"], 1.6, 1, toward_street(s, xy[meters], [t for t, m in zip(tags, meters) if m]), CLEAR)
    b = on_walls(s, "machine", lambda t: t.get("amenity") == "vending_machine" and kind(t) != "parking_meter", kind, 1.8, 0.7)
    return np.concatenate([a, b])


if __name__ == "__main__":
    sys.exit(build())
