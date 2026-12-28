"""Landing stages on the Danube.  python landing_stages.py  -> BUILD/pack/landing_stages.pkl, after pack_ground.py

One table says where the pontoon of every stage lies, how one gets onto it, and which ships lie at the quays for good: pack_traffic.py puts them there, and pack_lines.py, pack_props.py,
pack_trees.py and pack_lamps.py keep the way to the gangways free (in_the_way(), without_ways()).  Three rules need only the map and no table:

    footbridges()     footbridges that end in the river.  decks.py leaves them out: they came out as slabs of concrete that dived into the quay; the gangways stand for them
    floats()          outlines of pontoons.  For pack_ground.load_part() they are water: they came out as blocks of concrete as high as the land
    SHIPS, AFLOAT     ships that the map calls houses.  pack_buildings.py leaves them out

What the map knows: the pontoon (man_made=pier) as a line or an outline, and for most of them the gangway as a footbridge that ends in the river.  It draws the land end of these footbridges
up to 14 m behind the edge of the quay, on the level.  Here the gangway begins where the ground breaks off: at the point of the bank that stands highest above the horizon when one looks from
the pontoon.  On a quay that is its edge, on a natural bank its crest.  So a gangway never cuts into the ground.  The heights are those of the packed ground, on which one stands in the game.

The river lies at its low level in the game, 5 to 6 m below the lower quays, and gangways are as steep then as they really are: up to STEEP.  Where the map leaves too little room for that the
pontoon, and the ship beside it, moves away from the bank.
"""
import functools
import pickle

import numpy as np
import shapely

import common
import ground_decks
import ground_osm
import ground_slopes
import packlib as P

OUT = P.PACK / "landing_stages.pkl"
HULLS = {"boat_hotel": (110.0, 11.4), "boat_restaurant": (58.0, 8.6), "boat_tour": (36.0, 6.4), "boat_bkk": (27.0, 5.6), "boat_motor": (6.4, 2.3), "boat_police": (11.5, 3.6)}      # length, width
SHIPS = {"w25366511": "boat_restaurant",     # Kossuth museum ship             the ships of the map: they never leave
         "w25366836": "boat_restaurant",     # Spoon
         "w25367031": "boat_restaurant",     # Boatanic
         "w58503209": "boat_restaurant",     # A38
         "w821632606": "boat_restaurant",    # Kassa
         "w336756615": "boat_restaurant",    # Fortuna, below Margaret Island
         "w626751286": "boat_restaurant",    # Grand Jules Boat Hotel
         "w584378904": "boat_restaurant",    # Vogue
         "w1446365425": "boat_restaurant",   # Stopper, a house of 4 m for the map
         "w1153259919": "boat_restaurant",   # Zsofia, a house for the map
         "w270031626": "boat_restaurant",    # Ujpest harbour
         "w681795445": "boat_bkk"}           # Klaris, an office ship
PONTOON_AREAS = {"w343473473"}                                     # Kaloztanya at Csepel: a pontoon without the word floating
AFLOAT = {"w172966675"}                                            # the hall beside the A38, a house for the map: the pontoon of the A38 lies there
PONTOONS = {"boat_pontoon_short": (18.0, 5.0), "boat_pontoon": (30.0, 6.0)}      # length, width as in vehicles/boat_all.py; a stage takes the one that needs less stretching
ENTRANCE = {"boat_pontoon_short": 4.6, "boat_pontoon": 7.7}        # metres from the bow to the middle of the opening in the railing on the side of the land
STRETCH = (0.9, 1.1)                                               # of a pontoon; people stand on it
DECK = 0.95                                                        # deck above the water
GANGWAYS = (9, 12, 15, 18, 22, 27)                                 # lengths of the models boat_gangway_<length>, for the same reason
LAP, REST = 0.5, 1.2                                               # metres of the gangway that lie on the pontoon, and at most on the land behind the crest
PLATE, PLATE_END = 0.8, 0.05                                       # metres that the plate at its land end reaches further, and the least by which it leads down (vehicles/boat_all.py)
SLANT, SIDEWAYS = 0.5, 1.2                                         # rise over run of the ground behind it: on the average along the way; at the steepest place in any direction, more would be a wall
CUT, OVER = 0.04, 0.05                                             # metres by which it may cut into the ground there; and by which its end lies above the ground: a plate leads down (vehicles/boat_all.py)
SHORTEST, LONGEST = 3.0, 28.0                                      # metres
STEEP = 0.36                                                       # rise over run
ALONG = 8.0                                                        # metres that a pontoon may move along the bank, so that its entrance lies at the gangway of the map
REACH, FURTHEST = 8.0, 16.0                                        # metres behind the edge of the water in which the crest of the bank is looked for; to the land end of the map where that is further
JETTY = 0.6                                                        # cosine: a pier that points at the river is no pontoon to lie along
LEAST, SMALL = 11.0, 5.0                                           # metres: shorter piers are for rowing boats, unless a gangway leads there
APART = 0.35                                                       # metres between hulls
NEAR, RAIL = 40.0, 0.2                                             # metres from the river to stairs that count; from the middle of a handrail to its sides, with some room
STATUE = 1.5                                                       # metres from the middle of a statue or a fountain to the edge of its base
ACROSS = 0.5                                                       # sine of the angle from which on a line crosses a way and does not run along it
INLAND, WAY = 6.5, 2.8                                             # length and width of the piece of quay in front of a gangway that stays free
HALF = 0.9                                                         # half the width of a gangway
BOARD, ABROAD = 0.5, (-4300, 3200)                                 # metres from the land end of a gangway to the posts of the sign over the way (boat_board); it stands at the long pontoons, where
                                                                   # ships from abroad land, between the railway bridge in the south and Margaret Island (metres to the north of the origin)
SHIFTS = [0.0] + [x for k in range(1, 13) for x in (k * 1.5, k * -1.5)]      # metres along the bank at which a better place is looked for, while a house stands in the way or the ground has steps
KERB, BESIDE = 0.2, 0.6                                            # metres: the highest step on the way; width to each side of the middle in which one looks for it


def landward(u):
    """The side of the land, for the bow of a pontoon in the direction u: on its right.  The models have the opening in their railing there, and the ships on their left (vehicles/boat_all.py)."""
    return np.array([u[1], -u[0]])


def rectangle(m, u, length, width):
    v = landward(u)
    return shapely.Polygon([m + u * a * length / 2 + v * b * width / 2 for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))])


def fitted(sizes, length):
    """The size that needs the least stretching: -> its key, scale"""
    k = min(sizes, key=lambda m: abs(np.log(length / sizes[m])))
    return k, length / sizes[k]


class Bank:
    """The river, and the packed ground beside it."""
    def __init__(self):
        self.terrain, self.river, self.ground = P.Terrain(), ground_slopes.shore()[0], {}
        shapely.prepare(self.river)

    def triangles(self, rx, rn):
        """[n, 3, 3] east, north, altitude: the earth of a region without water, walls and bridges"""
        if (rx, rn) not in self.ground:
            from pack_ground_check import mesh                     # it imports pack_ground, which needs floats()
            t, code, kind, _ = mesh(rx, rn)
            t = t[(kind == 0) & (code != P.GROUND_CODE["water"])] / 100
            self.ground[rx, rn] = np.stack([t[:, :, 0] + (rx + 0.5) * P.REGION, (rn + 0.5) * P.REGION - t[:, :, 1], t[:, :, 2]], 2)
        return self.ground[rx, rn]

    def height(self, p):
        """Altitudes of the ground at points [n, 2] near each other; NaN where there is none"""
        low, high, out = p.min(0) - 0.1, p.max(0) + 0.1, np.full(len(p), np.nan)
        for rx, rn in {(int(e // P.REGION), int(n // P.REGION)) for e in (low[0], high[0]) for n in (low[1], high[1])} & set(common.regions()):
            t = self.triangles(rx, rn)
            t = t[((t[:, :, :2].max(1) > low) & (t[:, :, :2].min(1) < high)).all(1)]
            a, u, v = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
            area = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
            a, u, v, area = (x[np.abs(area) > 1e-9] for x in (a, u, v, area))
            q = p[:, None] - a[None, :, :2]
            s, w = (q[..., 0] * v[:, 1] - q[..., 1] * v[:, 0]) / area, (u[:, 0] * q[..., 1] - u[:, 1] * q[..., 0]) / area
            h = np.where((s > -1e-6) & (w > -1e-6) & (s + w < 1 + 1e-6), a[:, 2] + s * u[:, 2] + w * v[:, 2], np.nan)
            out = np.fmax(out, np.fmax.reduce(h, axis=1, initial=np.nan))
        return out

    def across(self, p, d, half):
        """Heights along three lines: points p [n, 2] in the direction d, and `half` metres to both sides -> [3, n]"""
        side = np.array([-d[1], d[0]])
        return self.height(np.concatenate([p + side * k * half for k in (-1, 0, 1)])).reshape(3, -1)

    def crossing(self, p, d, far=60.0):
        """Metres from a point in the river to its edge in a direction, or None"""
        dry = shapely.difference(shapely.LineString([p, p + d * far]), self.river)
        return None if dry.is_empty else float(shapely.distance(shapely.Point(p), dry))

    def crest(self, foot, y, d, reach):
        """Where a gangway from `foot` (altitude y) in the direction d lands: -> metres from the foot, altitude; None where no land is near.  reach: metres behind the edge of the water"""
        near = self.crossing(foot, d)
        if near is None:
            return None
        s = np.arange(max(near - 1, 0.1), near + reach + REST + 0.05, 0.1)
        h = self.across(foot + s[:, None] * d, d, HALF).max(0)
        rise = np.where(s < near + reach, (h - y) / s, np.nan)
        if np.isnan(rise).all():
            return None
        k = j = int(np.nanargmax(rise))
        while j + 1 < len(s) and s[j + 1] < s[k] + REST and (h[k:j + 2] <= y + (h[j + 1] - y) / s[j + 1] * s[k:j + 2] + CUT).all():
            j += 1
        return float(s[j]), float(h[j]) + OVER


def trouble(bank, houses, gangway):
    """How bad the first metres on the land are: 0 when no house stands there and nobody has to climb, up to about 10"""
    foot, head, top = gangway
    d = (head - foot) / np.hypot(*(head - foot))
    if len(houses.query(shapely.buffer(shapely.LineString([head - d, head + d * INLAND]), WAY / 2, cap_style="flat"), predicate="intersects")):
        return 10.0
    h = bank.across(head + np.arange(PLATE, INLAND, 0.1)[:, None] * d, d, BESIDE)
    if np.isnan(h).any():
        return 10.0
    steps, slope = np.abs(np.diff(h, axis=1)).max(), np.hypot(np.abs(h[:, 5:] - h[:, :-5]).max(0) / 0.5, np.abs(h[0] - h[2])[2:-3] / (2 * BESIDE)).max()
    return max(steps - KERB, 0) + max(top - PLATE_END - h[:, 0].min() - KERB, 0) + max(np.ptp(h, axis=1).max() - INLAND * SLANT, 0) + max(slope - SIDEWAYS, 0)


def footbridges():
    """{id: line from the river to the land}: ways of the map that lead over the edge of the river and end there"""
    river, out = ground_slopes.shore()[0], {}
    shapely.prepare(river)
    for d in ground_decks.load()["deck"]:
        if any(w["kind"] not in ("foot", "steps", "cycle") for w in d["way"]) or len(d["way"]) > 3:
            continue
        for w in d["way"]:
            c = np.asarray(w["line"], float)[:, :2]
            wet = shapely.contains_xy(river, c[[0, -1], 0], c[[0, -1], 1])
            if wet.sum() == 1:
                out[w["id"]] = c if wet[0] else c[::-1]
    return out


@functools.lru_cache(maxsize=1)
def floats():
    """Outlines of the pontoons that the map draws as areas"""
    return shapely.STRtree([g for i, g, t in ground_osm.load("area")["area"] if t.get("man_made") == "pier" and (t.get("floating") == "yes" or i in PONTOON_AREAS)])


def is_float(g):
    """True for a polygon of the ground that is a pontoon"""
    return bool(len(floats().query(g.representative_point(), predicate="within")))


def axis(g, bank, m):
    """Direction along a pier or a ship with the land on its right, and its length"""
    c = shapely.get_coordinates(g if g.geom_type == "LineString" else shapely.minimum_rotated_rectangle(g))
    sides = (c[-1] - c[0])[None] if g.geom_type == "LineString" else np.diff(c[:3], axis=0)
    size = np.hypot(*sides.T)
    u = sides[int(np.argmax(size))] / size.max()
    return u if landward(u) @ ashore(bank, m) > 0 else -u, float(size.max())


def ashore(bank, m):
    """Vector to the nearest place on the edge of the river"""
    return np.array(shapely.shortest_line(shapely.Point(m), bank.river.boundary).coords[1]) - m


def stage(bank, m, u, size, ways, least=0.0, shift=0.0):
    """Pontoon and gangway.  m: middle of the pontoon of the map, u: along it, size: its length; ways: footbridges that end there; least: metres by which it lies further out than on the map.
    shift: metres along the bank.  -> dict(model, scale, m, u, y, size, moved, gangway)"""
    model, scale = fitted({k: v[0] for k, v in PONTOONS.items()}, size)
    scale = float(np.clip(scale, *STRETCH))
    L, W = (x * scale for x in PONTOONS[model])
    v, door = landward(u), L / 2 - ENTRANCE[model] * scale         # towards the land; from the middle to the entrance, towards the bow
    y = float(bank.terrain.water_level(*m))
    if ways:
        room = max(size - L, 0) / 2 + ALONG
        m = m + u * np.clip((ways[0][0] - m) @ u - door, -room, room)
    m = m + u * shift
    m, moved, gangway = m - v * least, least, None
    reach = min(max([REACH] + [float(shapely.distance(bank.river, shapely.Point(w[-1]))) for w in ways]), FURTHEST)
    for _ in range(4):                                             # the pontoon moves until the gangway has room
        foot = m + u * door + v * (W / 2 - LAP)
        found = bank.crest(foot, y + DECK * scale, v, reach)
        if found is None:
            break
        run, top = found
        gangway = foot, foot + v * run, top
        out = np.clip(run, max((top - y - DECK * scale) / STEEP, SHORTEST), LONGEST) - run
        if abs(out) < 0.1 or out < 0 and moved <= least:           # nearer to the land than the map says only when the gangway would be too long
            if out > -0.1 or run <= LONGEST:
                break
        m, moved = m - v * out, moved + out
    s = {"model": model, "scale": scale, "m": m, "u": u, "y": y, "size": (L, W), "moved": moved, "gangway": None}
    if gangway is not None:
        foot, head, top = gangway
        run, rise = float(np.hypot(*(head - foot))), top - y - DECK * scale
        k, stretch = fitted({n: float(n) for n in GANGWAYS}, float(np.hypot(run, rise)))
        s["gangway"] = {"model": f"boat_gangway_{k}", "scale": stretch, "foot": np.array([*foot, y + DECK * scale]), "head": np.array([*head, top]), "slope": rise / run}
    return s


def outline(s):
    return rectangle(s["m"], s["u"], *s["size"])


def middle(g):
    """The way over a gangway, from the pontoon to INLAND metres behind its end on the land, as a line"""
    a, b = g["foot"][:2], g["head"][:2]
    return shapely.LineString([a, b + (b - a) / np.hypot(*(b - a)) * INLAND])


def lane(g):
    """The same as an outline WAY wide"""
    return shapely.buffer(middle(g), WAY / 2, cap_style="flat")


def rails(river):
    """[polygon]: the sides of the stairs near the river, where handrails and walls stand.  A way may lead up the middle of a flight but not through its side."""
    from pack_ground import load_part                              # it asks this module for the pontoons
    out = []
    for r in P.regions():
        for x in load_part(*r)["steps"]:
            c = shapely.linestrings(np.asarray(x["line"], float)[:, :2])
            if x["storey"] == "ground" and shapely.dwithin(c, river, NEAR):
                out += [shapely.buffer(shapely.offset_curve(c, k * x["width"] / 2), RAIL) for k in (-1, 1)]
    return out


def build():
    """-> stages, ships, number of footbridges"""
    bank, ways, core = Bank(), footbridges(), common.packed()
    river = bank.river
    osm = ground_osm.load("line", "area", "building")
    big = np.vstack([np.column_stack([x["e"], x["n"]]) for x in (P.load("objects.pkl")[k] for k in ("statue", "fountain"))]).astype(float)
    houses = shapely.STRtree([*(g for i, g, _ in osm["building"] if i not in SHIPS and i not in AFLOAT), *shapely.buffer(shapely.points(big), STATUE), *rails(river)])
    piers = [(i, g, t) for k in ("line", "area") for i, g, t in osm[k] if t.get("man_made") == "pier" and g.distance(river) < 5]
    end = {w: shapely.Point(c[0]) for w, c in ways.items()}
    out, taken, lanes, left = [], [], [], dict(ways)

    def add(i, name, m, u, size, own):
        best, least = None, np.inf
        for shift in SHIFTS:
            s = stage(bank, m, u, size, [ways[w] for w in own], shift=shift)
            box, g = outline(s), s["gangway"]
            if g is None or not shapely.within(box, river) or not shapely.within(box, core) or any(shapely.intersects(box, x) for x in taken + lanes):
                continue
            if any(shapely.intersects(lane(g), x) for x in taken + lanes):
                continue
            bad = trouble(bank, houses, (g["foot"][:2], g["head"][:2], g["head"][2]))
            if bad < least - 0.02:
                best, least = {"id": i, "name": name, "ways": own, "shift": shift, **s}, bad
            if bad == 0:
                break
        if best is None:
            return
        if least > 0:
            print(f"{i} {name} at {best['m'].round().tolist()}: no good place on the land, {least:.2f}")
        out.append(best), taken.append(outline(best)), lanes.append(lane(best["gangway"]))
        for w in own:
            left.pop(w)

    # 1. the piers of the map: floating ones, and all to which a footbridge leads
    for i, g, t in sorted(piers, key=lambda q: (-q[1].centroid.y, q[0])):
        own = [w for w in left if shapely.distance(end[w], g) < 3.0]
        m = np.array(g.centroid.coords[0])
        if not own and t.get("floating") != "yes" or not shapely.contains_xy(river, *m):
            continue
        u, size = axis(g, bank, m)
        shore = ashore(bank, m)
        if size < (SMALL if own else LEAST) or abs(shore @ u) > JETTY * np.hypot(*shore) or not own and np.hypot(*shore) > LONGEST:
            continue                                               # the last: fingers of a yacht harbour
        add(i, t.get("name", ""), m, u, size, own)
    # 2. the ships of the map: a pontoon between ship and quay at each of their footbridges
    ships = []
    for i, g, t in osm["building"]:
        if i not in SHIPS:
            continue
        m = shapely.get_coordinates(shapely.minimum_rotated_rectangle(g))[:4].mean(0)
        u, size = axis(g, bank, m)
        L, W = HULLS[SHIPS[i]]
        scale = float(np.clip(size / L, 0.75, 1.3))
        L, W = L * scale, W * scale
        for w in sorted(w for w in left if shapely.distance(end[w], g) < 6.0):
            at = ways[w][0]
            add(i + "/" + w, t.get("name", ""), m + u * ((at - m) @ u) + landward(u) * (W + PONTOONS["boat_pontoon_short"][1]) / 2, u, PONTOONS["boat_pontoon_short"][0], [w])
        for _ in range(12):                                        # further out until it lies clear of all pontoons
            if not any(shapely.distance(rectangle(m, u, L, W), x) < APART for x in taken):
                break
            m = m - landward(u) * 1.0
        if any(shapely.intersects(rectangle(m, u, L, W), x) for x in taken) or not shapely.within(rectangle(m, u, L, W), river):
            raise ValueError(f"no room for the ship {i} {t.get('name', '')} at {m.round().tolist()}")
        taken.append(rectangle(m, u, L, W))
        bow = u if u[1] > 0 else -u                                # upstream
        ships.append({"id": i, "name": t.get("name", ""), "model": SHIPS[i], "scale": scale, "m": m, "u": bow, "y": float(bank.terrain.water_level(*m))})
    # 3. a footbridge that ends in the river where the map knows neither pontoon nor ship
    for w in sorted(left):
        at = ways[w][0]
        d = ashore(bank, at)
        u = np.array([-d[1], d[0]]) / np.hypot(*d)
        add(w, "", at - d / np.hypot(*d) * PONTOONS["boat_pontoon_short"][1] / 2, u, PONTOONS["boat_pontoon_short"][0], [w])
    out_of = [w for w in left if shapely.contains_xy(core, *ways[w][0])]
    if out_of:
        print("footbridges without a stage:", {w: ways[w][0].round().tolist() for w in out_of})
    return out, ships, len(ways)


def main():
    stages, ships, n = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "wb") as f:
        pickle.dump({"stages": stages, "ships": ships}, f, protocol=5)
    led = [s for s in stages if s["gangway"]]
    slope, moved = np.array([s["gangway"]["slope"] for s in led]), np.array([s["moved"] for s in stages])
    print(f"{len(stages)} pontoons, {len(led)} with a gangway, slopes {slope.min():.2f} to {slope.max():.2f}; {(np.abs(moved) > 0.5).sum()} moved by up to {np.abs(moved).max():.1f} m; "
          f"{sum(s['shift'] != 0 for s in stages)} along the bank for a better place on the land; "
          f"{sum(len(s['ways']) for s in stages)} of {n} footbridges of the map belong to them; {len(ships)} ships")


@functools.lru_cache(maxsize=1)
def load():
    """-> {"stages": [...], "ships": [...]}"""
    with open(OUT, "rb") as f:
        return pickle.load(f)


@functools.lru_cache(maxsize=1)
def middles():
    """The ways that stay free, as lines"""
    return shapely.STRtree(np.array([middle(s["gangway"]) for s in load()["stages"]], object))


@functools.lru_cache(maxsize=1)
def ways_in():
    """The same as outlines WAY wide"""
    return shapely.STRtree(np.array([lane(s["gangway"]) for s in load()["stages"]], object))


def crossed(c):
    """True for a line [n, 2], such as a flight of steps, that such a way crosses: what stands along its sides would be in the way.  A way that runs along the line does it no harm."""
    line, tree = shapely.linestrings(np.asarray(c, float)[:, :2]), middles()
    d = np.asarray(c, float)[-1, :2] - np.asarray(c, float)[0, :2]
    for j in tree.query(line, predicate="dwithin", distance=WAY / 2):
        w = np.diff(shapely.get_coordinates(tree.geometries[j]), axis=0)[0]
        if abs(w[0] * d[1] - w[1] * d[0]) > ACROSS * np.hypot(*w) * np.hypot(*d):
            return True
    return False


def in_the_way(e, n, half=0.0):
    """True for the points that lie on the way to a pontoon, or nearer to it than `half` metres (a number, or one for each point)"""
    e = np.asarray(e, float)
    hit = np.zeros(len(e), bool)
    hit[ways_in().query(shapely.points(e, np.asarray(n, float)), predicate="dwithin", distance=half if np.isscalar(half) else np.asarray(half, float))[0]] = True
    return hit


def without_ways(c, least=0.3):
    """The parts of a line [n, 2] beside the ways to the pontoons"""
    line, tree = shapely.linestrings(np.asarray(c, float)[:, :2]), ways_in()
    j = tree.query(line, predicate="intersects")
    if not len(j):
        return [c]
    return [shapely.get_coordinates(g) for g in shapely.get_parts(shapely.difference(line, shapely.union_all(tree.geometries[j]))) if g.length > least]


if __name__ == "__main__":
    main()
