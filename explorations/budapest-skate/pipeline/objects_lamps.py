"""Street lamps: the mapped ones, and more along the streets where the map has gaps.

OpenStreetMap has nearly all lamps of district XI and few elsewhere. Gaps are filled with the spacing that is usual for
the class of the street. The kind of lamp follows from the place:
  inner streets between house fronts    lamps on wires from wall to wall
  main roads                            steel masts, with two arms on the strip between two carriageways
  Castle, Andrassy ut, quays, squares   cast-iron candelabra, in the Castle lanterns on the walls
  garden districts                      concrete or wooden poles with a short arm
  parks and promenades                  low lamps on top of a post
"""
import hashlib
import pickle
import sys
import time

import numpy as np
import shapely
from scipy.spatial import cKDTree

import objects_area as A
import objects_kerbs as K
import objects_osm as O
import objects_species as S
import objects_streets as T
import objects_trees

OUT = O.CACHE / "lamps.pkl"

KINDS = {"mast": 0, "double_mast": 1, "candelabra": 2, "large_candelabra": 3, "wall_lantern": 4, "wire": 5, "park": 6,
         "pole": 7, "wall": 8, "high_mast": 9, "low": 10, "ornate_mast": 11, "four_arms": 12}
#            height of the light, length of the arm (metres), number of lights
SHAPE = {0: (9.0, 1.6, 1), 1: (10.0, 1.6, 2), 2: (4.6, 0.0, 1), 3: (6.5, 0.7, 3), 4: (4.0, 0.7, 1), 5: (7.5, 0.0, 1),
         6: (4.2, 0.0, 1), 7: (7.5, 1.4, 1), 8: (5.5, 0.8, 1), 9: (20.0, 0.0, 6), 10: (0.9, 0.0, 1), 11: (9.0, 1.6, 1), 12: (8.45, 0.0, 4)}
LAMP = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("h", "f4"), ("arm", "f4"), ("kind", "u1"), ("lights", "u1"),
                 ("tint", "u1"), ("source", "u1"), ("deck", "u1"), ("a", "f4", 2), ("b", "f4", 2)])
TINTS = {"sodium": 0, "led_warm": 1, "led_neutral": 2}
LED_SHARE = 0.45          # share of streets that have been changed from yellow sodium light to white light

SPACING = {"motorway": 34, "trunk": 32, "primary": 31, "secondary": 31, "tertiary": 31, "unclassified": 34, "residential": 32,
           "living_street": 30, "busway": 32, "service": 34, "road": 34}
WIRE_SPACING, GARDEN_SPACING, WALL_SPACING, PATH_SPACING, CANDELABRA_SPACING = 30.0, 36.0, 24.0, 27.0, 26.0
TWO_SIDES = 10.5          # metres, wider streets have lamps on both sides
BIG = ("motorway", "trunk", "primary", "secondary")
KERB_OFFSET = 0.6         # metres from the kerb to the middle of the mast
WIRE_WALLS = 10.0         # both house fronts stand this near to the kerb where lamps hang on wires
WIRE_SPAN = (7.0, 30.0)
RAIL_DECK_HALF = 5.0      # half width of a railway bridge beside the middle of a track, masts included
SAME = 0.72               # a lamp nearer than this share of the spacing already lights the place
TIDY_MOVE = 2.5           # metres by which the last look may move a lamp
PATH_ROAD_REACH = 11.0    # paths this near to a street are lit by the street's lamps

# Streets and squares with historic lamps (plain names).
HISTORIC = {
    "andrassy ut", "vaci utca", "kossuth lajos ter", "szabadsag ter", "jozsef nador ter", "vorosmarty ter", "vigado ter",
    "belgrad rakpart", "jane haining rakpart", "szechenyi istvan ter", "szent istvan ter", "hosok tere", "clark adam ter",
    "dobrentei ter", "ybl miklos ter", "bem rakpart", "varkert rakpart", "zrinyi utca", "raday utca", "liszt ferenc ter",
    "kodaly korond", "deak ferenc utca", "feher hajo utca", "marcius 15. ter", "ferenciek tere", "kossuth lajos utca",
    "szabad sajto ut", "oktogon", "lanchid utca", "szechenyi lanchid", "margit hid", "szabadsag hid", "egyetem ter",
    "karolyi utca", "kecskemeti utca", "erzsebet ter", "duna korzo", "dunakorzo", "olimpia park", "fo utca", "corvin ter",
    "szent gellert ter", "marx ter", "nagymezo utca", "opera", "vamhaz korut", "karoly korut",
}
LARGE = {"kossuth lajos ter", "hosok tere", "margit hid", "clark adam ter", "szechenyi istvan ter", "kossuth lajos utca",
         "szabad sajto ut", "andrassy ut", "oktogon"}


def steady_share(text, salt=""):
    """The same number in 0..1 for the same text on every run."""
    return int(hashlib.sha1((salt + text).encode()).hexdigest()[:8], 16) / 2 ** 32


def tint_of(name, t):
    lamp = t.get("lamp_type", "")
    if lamp in ("sodium", "led", "mercury"):
        return TINTS["sodium"] if lamp == "sodium" else TINTS["led_neutral"]
    x = steady_share(name, "tint")
    return TINTS["led_neutral"] if x < 0.6 * LED_SHARE else TINTS["led_warm"] if x < LED_SHARE else TINTS["sodium"]


def bridges(ways):
    """Decks of road, railway and foot bridges as one layer."""
    half = lambda t: T.kerb_width(t) / 2 + 3.0 if T.road_class(t) in T.CAR_CLASSES else RAIL_DECK_HALF if "railway" in t else 2.0
    decks = [shapely.LineString(p).buffer(half(t), cap_style="flat") for _, p, _, t in ways if T.on_deck(t)]
    return T.Layer(decks)


class Lamps:
    def __init__(self, layers):
        self.layers = layers
        self.rows, self.near = [], K.Spread(24.0)

    def add(self, x, y, direction, kind, source, name="", deck=0, a=None, b=None, t=None):
        t = t or {}
        h, arm, lights = SHAPE[kind]
        h = T.number(t.get("height"), h)
        lights = int(T.number(t.get("light:count"), lights))
        self.near.add(x, y)
        a = (x, y) if a is None else a
        b = (x, y) if b is None else b
        self.rows.append((x, y, direction, np.clip(h, 0.5, 40), arm, kind, np.clip(lights, 1, 12), tint_of(name, t), source, deck,
                          a, b))


def angle(v):
    return np.arctan2(v[..., 1], v[..., 0])


def wire_ends(layers, xy, across):
    """Points on the two house fronts between which a lamp hangs, and a mask where both exist."""
    reach = WIRE_SPAN[1]
    left, right = K.rays(layers["house"], xy, across, reach), K.rays(layers["house"], xy, -across, reach)
    span = left + right
    ok = np.isfinite(span) & (span > WIRE_SPAN[0]) & (span < WIRE_SPAN[1])
    left, right = np.where(ok, left, 0), np.where(ok, right, 0)
    return xy + across * left[:, None], xy - across * right[:, None], ok


def kind_of_place(name, cls, place, d_road, castle):
    """Kind of a lamp from where it stands, when the tags do not say more."""
    p = S.plain(name)
    if castle:
        return KINDS["candelabra"]
    if p in HISTORIC:
        return KINDS["large_candelabra"] if p in LARGE else KINDS["candelabra"]
    if d_road > 5.0:
        return KINDS["park"]
    if cls in BIG:
        return KINDS["mast"]
    if place in (A.PLACES["villa"], A.PLACES["house"]):
        return KINDS["pole"]
    return KINDS["mast"]


def mapped(lamps, ways, places, decks):
    layers = lamps.layers
    pts = [(e, n, t) for _, e, n, t in O.load("points") if t.get("highway") == "street_lamp"]
    xy = np.array([(e, n) for e, n, _ in pts])
    inside = shapely.contains_xy(O.playable(), xy[:, 0], xy[:, 1])
    pts, xy = [p for p, k in zip(pts, inside) if k], xy[inside]
    way, d_way, along = K.nearest_street(ways, xy, 30.0)
    d_road, _, normal, _ = layers["road"].nearest(xy, 30.0)
    place = A.housing(xy, places.around)
    in_castle = shapely.contains_xy(A.castle(), xy[:, 0], xy[:, 1])
    across = np.column_stack([-along[:, 1], along[:, 0]])
    a, b, spans = wire_ends(layers, xy, across)
    kinds = np.zeros(len(xy), int)
    for i, (_, _, t) in enumerate(pts):
        support, mount = t.get("support", ""), t.get("lamp_mount", "")
        street = ways[way[i]][3] if way[i] >= 0 else {}
        k = kind_of_place(street.get("name", ""), T.road_class(street), place[i], d_road[i], in_castle[i])
        if support in ("wire", "ceiling") or mount == "suspended":
            k = KINDS["wire"]
        elif "wall" in support or mount == "wall":
            k = KINDS["wall_lantern"] if in_castle[i] else KINDS["wall"]
        elif mount == "high_mast":
            k = KINDS["high_mast"]
        elif mount == "ground" or T.number(t.get("height"), 9) < 1.3:
            k = KINDS["low"]
        elif d_road[i] < -1.0 and spans[i] and place[i] == A.PLACES["court"]:
            k = KINDS["wire"]
        elif mount in ("bent_mast", "angled_mast") and k == KINDS["park"]:
            k = KINDS["mast"]
        if k == KINDS["mast"] and T.number(t.get("light:count"), 1) >= 2:
            k = KINDS["double_mast"]
        if k == KINDS["wire"] and not spans[i]:
            k = KINDS["mast"]
        kinds[i] = k
    # Lamps on masts keep clear of carriageways, houses and tracks; lamps on wires stay where they hang.
    stands = kinds != KINDS["wire"]
    on_wall = np.isin(kinds, [KINDS["wall"], KINDS["wall_lantern"]])
    spot, ok = T.settle(layers, xy, {"road": np.where(stands & ~on_wall, 0.45, -9), "house": np.where(stands, np.where(on_wall, 0.05, 0.25), -9),
                                     "track": np.where(stands, 0.5, -9)}, reach=8.0)
    good = ~stands | (ok & (np.hypot(*(spot - xy).T) < 6.0))
    spot = np.where(stands[:, None], spot, xy)
    d_road, _, normal, _ = layers["road"].nearest(spot, 30.0)
    d_house, _, off_wall, _ = layers["house"].nearest(spot, 10.0)
    direction = np.where(on_wall, angle(off_wall), np.where(stands, angle(-normal), angle(along)))
    on_deck = decks.inside(spot)
    for i in np.flatnonzero(good):
        t = pts[i][2]
        d = T.number(t.get("direction"))
        # Compass degrees in the map: 0 north, clockwise.
        turn = np.radians(90 - d) if d is not None else direction[i]
        name = ways[way[i]][3].get("name", "") if way[i] >= 0 else ""
        hangs = kinds[i] == KINDS["wire"]
        lamps.add(*spot[i], turn, kinds[i], 0, name, int(on_deck[i]), a[i] if hangs else None, b[i] if hangs else None, t)
    print(f"{int(good.sum())} of {len(xy)} mapped lamps kept, {int((np.hypot(*(spot - xy).T)[good] > 0.5).sum())} moved by more "
          f"than 0.5 m, {int((kinds[good] == KINDS['wire']).sum())} hang on wires")


def fill_streets(lamps, ways, k, places):
    layers = lamps.layers
    start = np.flatnonzero(np.r_[True, (k["way"][1:] != k["way"][:-1]) | (k["side"][1:] != k["side"][:-1])])
    end = np.r_[start[1:], len(k["way"])]
    block = {(int(k["way"][a]), int(k["side"][a])): (a, b) for a, b in zip(start, end)}
    mid = np.array([w[1][len(w[1]) // 2] for w in ways], float)
    place = A.housing(mid, places.around)
    rank = {c: i for i, c in enumerate(T.CAR_CLASSES)}
    order = sorted(range(len(ways)), key=lambda w: (rank[T.road_class(ways[w][3])], ways[w][0]))
    playable = O.playable()
    wires = []
    for w in order:
        _, p, _, t = ways[w]
        if t.get("lit") == "no" or (w, 1) not in block:
            continue
        cls, name = T.road_class(t), t.get("name", "")
        plain = S.plain(name)
        half, deck = T.kerb_width(t) / 2, int(T.on_deck(t))
        spacing = SPACING[cls]
        (a1, b1), (a2, b2) = block[w, 1], block[w, -1]
        castle = A.castle().contains(shapely.Point(mid[w]))
        walls = [np.median(k["wall"][a:b][k["ok"][a:b]]) if k["ok"][a:b].any() else np.inf for a, b in ((a1, b1), (a2, b2))]
        median = np.median(k["median"][a1:b1]) if cls in BIG or cls == "tertiary" else 0
        historic = plain in HISTORIC
        if castle:
            narrow = max(walls) < 5
            kind, spacing = (KINDS["wall_lantern"], WALL_SPACING) if narrow else (KINDS["candelabra"], CANDELABRA_SPACING)
        elif historic:
            kind, spacing = KINDS["large_candelabra"] if plain in LARGE else KINDS["candelabra"], CANDELABRA_SPACING
        elif place[w] == A.PLACES["court"] and max(walls) < WIRE_WALLS and cls not in ("motorway", "trunk", "primary") and not deck \
                and 2 * half + sum(walls) < WIRE_SPAN[1]:
            wires.append(w)
            continue
        elif cls in BIG or cls in ("tertiary", "busway") or place[w] in (A.PLACES["estate"], A.PLACES["court"]):
            kind = KINDS["mast"]
        else:
            kind, spacing = KINDS["pole"], GARDEN_SPACING
        if median and not historic:
            sides = [(1, KINDS["double_mast"] if kind == KINDS["mast"] else kind)] if 1.2 < median < 7 else [(-1, kind)]
        elif (2 * half > TWO_SIDES or (deck and cls != "service")) and not K.is_oneway(t):
            sides = [(1, kind), (-1, kind)]
        elif K.is_oneway(t):
            sides = [(-1, kind)]
        else:
            sides = [(1 if steady_share(name or str(ways[w][0]), "side") < 0.5 else -1, kind)]
        for side, what in sides:
            a, b = block[w, side]
            both = len(sides) == 2
            for i in range(a, b):
                if not k["ok"][i]:
                    continue
                on_wall = what == KINDS["wall_lantern"]
                if on_wall and not k["wall"][i] < 6:
                    continue
                away = 0.0 if on_wall else min(KERB_OFFSET, max(0.35, k["wall"][i] - 0.4))
                if what == KINDS["double_mast"] and 1.2 < k["median"][i] < 7:
                    away = k["median"][i] / 2
                x, y = k["foot"][i] + k["normal"][i] * (k["wall"][i] - 0.05 if on_wall else away)
                # On two-sided streets the lamps on the other side do not count.
                limit = min(SAME * spacing, 2 * half * 0.9) if both else SAME * spacing
                if both and not lamps.near.free(x, y, limit):
                    continue
                if not both and not lamps.near.free(x, y, limit):
                    continue
                if both and not own_side_free(lamps, x, y, k["d"][i], SAME * spacing):
                    continue
                if not playable.contains(shapely.Point(x, y)):
                    continue
                lamps.add(x, y, float(angle(k["normal"][i] if on_wall else -k["normal"][i])), what, 1, name, deck)
    return wires


def own_side_free(lamps, x, y, along, distance):
    """No lamp within the distance along the street and 4 m across it."""
    s = lamps.near
    i, j = int(x // s.cell), int(y // s.cell)
    r = int(np.ceil(distance / s.cell))
    for a in range(i - r, i + r + 1):
        for b in range(j - r, j + r + 1):
            for px, py in s.grid.get((a, b), ()):
                u, v = px - x, py - y
                if abs(u * along[0] + v * along[1]) < distance and abs(v * along[0] - u * along[1]) < 4.0:
                    return False
    return True


def fill_wires(lamps, ways, which):
    """Lamps on wires over inner streets, in the middle between the house fronts."""
    layers = lamps.layers
    playable = O.playable()
    centre, along, name = [], [], []
    for w in which:
        c, d, _ = T.along(ways[w][1], 2.0, 1.0)
        centre.append(c)
        along.append(d)
        name += [ways[w][3].get("name", "")] * len(c)
    c, d = np.concatenate(centre), np.concatenate(along)
    across = np.column_stack([-d[:, 1], d[:, 0]])
    a, b, ok = wire_ends(layers, c, across)
    mid = (a + b) / 2
    # The wire must cross the street at a right angle to both fronts, else it is a corner or a gap.
    ok &= shapely.contains_xy(playable, mid[:, 0], mid[:, 1])
    count = 0
    for i in np.flatnonzero(ok):
        if lamps.near.free(*mid[i], SAME * WIRE_SPACING):
            lamps.add(*mid[i], float(angle(d[i])), KINDS["wire"], 1, name[i], 0, a[i], b[i])
            count += 1
    print(f"{count} lamps on wires added in {len(which)} street pieces")


def fill_paths(lamps, places):
    """Lit paths in parks and squares, and pedestrian streets."""
    layers = lamps.layers
    playable = O.playable()
    count = 0
    pieces = []
    for wid, p, _, t in O.load("lines"):
        h = t.get("highway")
        street = h == "pedestrian" and t.get("area") != "yes"
        if not (street or (h in ("footway", "path", "cycleway", "steps") and t.get("lit") == "yes")) or T.is_underground(t):
            continue
        if t.get("footway") in ("sidewalk", "crossing", "traffic_island") or t.get("lit") == "no" or t.get("indoor") == "yes":
            continue
        pieces.append((wid, p, t, street))
    for wid, p, t, street in pieces:
        name = t.get("name", "")
        historic = S.plain(name) in HISTORIC
        half = min(T.number(t.get("width"), 3.0 if not street else 4.0), 8.0) / 2
        c, d, _ = T.along(p, 3.0, 1.5)
        side = 1 if wid % 2 else -1
        across = np.column_stack([-d[:, 1], d[:, 0]]) * side
        xy = c + across * (half + 0.5)
        if street:
            a, b, spans = wire_ends(layers, c, across)
        d_road, *_ = layers["road"].nearest(xy, PATH_ROAD_REACH + 1)
        blocked = layers["house"].inside(xy) | layers["water"].inside(xy) | layers["track"].inside(xy) | layers["path"].inside(xy)
        near_wall, *_ = layers["house"].nearest(xy, 0.5)
        castle = shapely.contains_xy(A.castle(), xy[:, 0], xy[:, 1])
        inside = shapely.contains_xy(playable, xy[:, 0], xy[:, 1])
        for i in range(len(xy)):
            if not inside[i] or (d_road[i] < PATH_ROAD_REACH and not street) or d_road[i] < 0.6:
                continue
            spacing = CANDELABRA_SPACING if historic or castle[i] else PATH_SPACING
            wire = street and spans[i] and not historic and not castle[i]
            x, y = (a[i] + b[i]) / 2 if wire else xy[i]
            if (blocked[i] or near_wall[i] < 0.3) and not wire:
                continue
            if not lamps.near.free(x, y, SAME * spacing):
                continue
            kind = KINDS["wire"] if wire else KINDS["candelabra"] if historic or castle[i] else KINDS["park"]
            lamps.add(x, y, float(angle(d[i] if wire else -across[i])), kind, 1, name, int(T.on_deck(t)),
                      a[i] if wire else None, b[i] if wire else None)
            count += 1
    print(f"{count} lamps added along paths and pedestrian streets")


def tidy(out, layers):
    """Last look at lamps that stand on the ground: clear of houses, roads and tracks, and not inside a trunk."""
    stands = ~np.isin(out["kind"], [KINDS[k] for k in ("wire", "wall", "wall_lantern")]) & (out["deck"] == 0)
    i = np.flatnonzero(stands & (out["source"] == 1))
    xy = np.column_stack([out["e"], out["n"]]).astype(float)
    spot, ok = T.settle(layers, xy[i], {"road": 0.35, "house": 0.25, "track": 0.45, "water": 0.3})
    ok &= np.hypot(*(spot - xy[i]).T) < TIDY_MOVE
    xy[i] = spot
    keep = np.ones(len(out), bool)
    keep[i[~ok]] = False
    wet = np.flatnonzero(stands & (out["source"] == 0) & layers["water"].inside(xy))   # mapped on piers, ships and in ponds
    keep[wet] = False
    with open(objects_trees.OUT, "rb") as f:
        tree = pickle.load(f)["tree"]
    i = np.flatnonzero(stands & keep)
    xy[i], moved = T.step_aside(layers, xy[i], out["dir"][i] + np.pi / 2, cKDTree(np.column_stack([tree["e"], tree["n"]])))
    out["e"], out["n"] = xy.T
    for k in ("a", "b"):
        out[k][stands] = xy[stands]
    print(f"{int((~ok).sum())} lamps by rule had no free place, {len(wet)} mapped ones stand in water, {moved} stepped aside from a trunk")
    return out[keep]


def build():
    t0 = time.time()
    layers, _ = T.load()
    ways, kerbs = K.load()
    places = A.Places(layers)
    decks = bridges(O.load("lines"))
    lamps = Lamps(layers)
    mapped(lamps, ways, places, decks)
    before = len(lamps.rows)
    wires = fill_streets(lamps, ways, kerbs, places)
    print(f"{len(lamps.rows) - before} lamps added along streets, {time.time() - t0:.0f} s", flush=True)
    fill_wires(lamps, ways, wires)
    fill_paths(lamps, places)
    out = tidy(np.array(lamps.rows, LAMP), layers)
    with open(OUT, "wb") as f:
        pickle.dump(out, f, protocol=5)
    print(f"{len(out)} lamps:", {k: int((out['kind'] == v).sum()) for k, v in KINDS.items()}, f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    sys.exit(build())
