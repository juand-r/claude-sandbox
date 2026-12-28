"""Landing stages on the Danube.  python landing_stages.py  -> BUILD/pack/landing_stages.pkl, before decks.py

One table says where the pontoon of every stage lies and how one gets onto it.  All steps that build something there read it:

    decks.py          leaves out the footbridges of the map that lie where a gangway stands (they came out as slabs of concrete that dived into the quay)
    pack_traffic.py   pontoons, gangways, ships
    pack_lines.py, pack_props.py, pack_trees.py, pack_lamps.py      keep the way to the gangway free: way_free()

What the map knows: the pontoon (man_made=pier, floating=yes) as a line or an outline, and for most of them the gangway as a footbridge that ends in the river.  It draws the land end of these
footbridges up to 14 m behind the edge of the quay, on the level.  Here the gangway begins where the ground breaks off: at the point of the bank that one sees from the pontoon highest above
the horizon.  On a quay that is its edge, on a natural bank its crest.  So a gangway never cuts into the ground.

The river lies at its low level in the game, 5 to 6 m below the lower quays, and gangways are as steep then as they are really: up to STEEP.  Where the map leaves too little room for that the
pontoon moves away from the bank.
"""
import pickle

import numpy as np
import shapely

import common
import ground_decks
import ground_osm
import ground_slopes
import packlib as P

OUT = P.PACK / "landing_stages.pkl"
PONTOONS = {"boat_pontoon_short": (18.0, 5.0), "boat_pontoon": (30.0, 6.0)}      # length, width as in vehicles/boat_all.py; a stage takes the one that needs less stretching
ENTRANCE = {"boat_pontoon_short": 4.6, "boat_pontoon": 7.7}        # metres from the bow to the middle of the opening in the railing on the side of the land
DECK = 0.95                                                        # deck above the water
GANGWAYS = (9, 12, 15, 18, 22, 27)                                 # lengths of the models boat_gangway_<length>, for the same reason
WIDTH = 2.0                                                        # with its trusses
LAP = 0.5                                                          # metres of the gangway that lie on the pontoon
REST = 0.25                                                        # ... and on the quay
SHORTEST, LONGEST = 3.0, 28.0                                      # metres
STEEP = 0.36                                                       # rise over run
MOVE = 9.0                                                         # metres that a pontoon may move away from the bank for that
ALONG = 8.0                                                        # ... and along it, so that its entrance lies at the gangway of the map
REACH = 8.0                                                        # metres behind the edge of the water in which the crest of the bank is looked for; to the land end of the map where that is further
INLAND = 6.0                                                       # metres of the quay in front of a gangway that stay free
JETTY = 0.6                                                        # cosine: a pier that points at the river is no pontoon to lie along
LEAST = 11.0                                                       # metres: shorter piers are for rowing boats
LIFT = 0.12                                                        # usual height of the ground beside carriageways over the terrain


def crossing(river, p, d, far=60.0):
    """Metres from a point in the river to its edge in a direction, or None"""
    line = shapely.LineString([p, p + d * far])
    dry = shapely.difference(line, river)
    return None if dry.is_empty else float(shapely.distance(shapely.Point(p), dry))


def crest(height, foot, y, d, near, reach):
    """Where a gangway from `foot` (altitude y) in the direction d lands: -> metres from the foot, altitude.  near: metres to the edge of the water; reach: metres behind it"""
    s = np.arange(near + REST, near + reach + 0.05, 0.1)
    h = height(*(foot + s[:, None] * d).T) + LIFT
    k = int(np.argmax((h - y) / s))
    return float(s[k]), float(h[k])


def rectangle(m, u, length, width):
    side = np.array([u[1], -u[0]])
    return shapely.Polygon([m + u * a * length / 2 + side * b * width / 2 for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))])


def footbridges():
    """{id: (line from the river to the land, does the land end lie on the ground?)}: ways of the map that lead over the edge of the river and end there"""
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


class Bank:
    """Heights of the land beside the river, with the quays filled up (ground_slopes.Quays)."""
    def __init__(self):
        self.terrain, self.quays = P.Terrain(), {}

    def __call__(self, e, n):
        out, r = np.empty(len(e)), np.column_stack([e // P.REGION, n // P.REGION]).astype(int)
        for key in {tuple(x) for x in r.tolist()}:
            if key not in self.quays:
                self.quays[key] = ground_slopes.Quays(self.terrain, *key)
            on = (r == key).all(1)
            out[on] = self.quays[key].height(e[on], n[on])
        return out


def pontoon(g, river):
    """-> middle, direction along it with the land on its left, length; None: too short, on land, or a jetty"""
    if g.geom_type == "LineString":
        c = shapely.get_coordinates(g)
        sides = (c[-1] - c[0])[None]
    else:
        sides = np.diff(shapely.get_coordinates(shapely.minimum_rotated_rectangle(g))[:3], axis=0)
    size = np.hypot(*sides.T)
    k = int(np.argmax(size))
    m = np.array(g.centroid.coords[0])
    if size[k] < LEAST or not shapely.contains_xy(river, *m):
        return None
    u = sides[k] / size[k]
    shore = np.array(shapely.shortest_line(shapely.Point(m), river.boundary).coords[1]) - m
    if abs(shore @ u) > JETTY * np.hypot(*shore):
        return None
    left = np.array([-u[1], u[0]])
    return m, u if left @ shore > 0 else -u, float(size[k])


def fitted(models, length):
    """The model that needs the least stretching: -> name or length of it, scale"""
    k = min(models, key=lambda m: abs(np.log(length / (models[m][0] if isinstance(models, dict) else m))))
    return k, length / (models[k][0] if isinstance(models, dict) else k)


def stage(i, g, t, ways, river, bank, taken):
    """One entry of the table, or None"""
    found = pontoon(g, river)
    if found is None:
        return None
    m, u, size = found
    v = np.array([-u[1], u[0]])                                    # towards the land
    model, scale = fitted(PONTOONS, size)
    scale = float(np.clip(scale, 0.9, 1.1))
    L, W = (x * scale for x in PONTOONS[model])
    door = L / 2 - ENTRANCE[model] * scale                         # from the middle towards the bow
    y = float(bank.terrain.water_level(*m))
    near = [w for w in ways if shapely.distance(shapely.Point(ways[w][0]), g) < 3.0]
    if near:
        m = m + u * np.clip((ways[near[0]][0] - m) @ u - door, -ALONG, ALONG)
    gangway = None
    for _ in range(3):                                             # the pontoon moves until the gangway has room
        foot = m + u * door + v * (W / 2 - LAP)
        edge = crossing(river, foot, v)
        if edge is None:
            break
        inland = max([REACH] + [float(shapely.distance(river, shapely.Point(ways[w][-1]))) for w in near])
        run, top = crest(bank, foot, y + DECK * scale, v, edge, min(inland, 16.0))
        rise = top - (y + DECK * scale)
        gangway = (foot, foot + v * run, top)
        want = np.clip(run, max(rise / STEEP, SHORTEST), LONGEST)
        if abs(want - run) < 0.2:
            break
        m = m - v * np.clip(want - run, -MOVE if want > run else -99, MOVE)
    box = rectangle(m, u, L, W)
    if not shapely.within(box, river) or any(shapely.intersects(box, x) for x in taken):
        return None
    out = {"id": i, "name": t.get("name", ""), "model": model, "scale": scale, "m": m, "u": u, "y": y, "size": (L, W), "ways": near, "gangway": None}
    if gangway is not None:
        foot, head, top = gangway
        run, rise = float(np.hypot(*(head - foot))), top - (y + DECK * scale)
        length = float(np.hypot(run, rise))
        if run <= LONGEST + 6 and length / GANGWAYS[0] > 0.6:
            k, stretch = fitted(GANGWAYS, length)
            out["gangway"] = {"model": f"boat_gangway_{k}", "scale": stretch, "foot": np.array([*foot, y + DECK * scale]), "head": np.array([*head, top]), "slope": rise / run}
    return out


def build():
    river, ways, bank = ground_slopes.shore()[0], footbridges(), Bank()
    shapely.prepare(river)
    core = common.packed()
    osm = ground_osm.load("line", "area")
    piers = [(i, g, t) for k in ("line", "area") for i, g, t in osm[k] if t.get("man_made") == "pier" and t.get("floating") == "yes" and g.distance(river) < 5 and shapely.intersects(core, g)]
    out, taken = [], []
    for i, g, t in sorted(piers, key=lambda q: (-q[1].centroid.y, q[0])):
        s = stage(i, g, t, ways, river, bank, taken)
        if s:
            out.append(s)
            taken.append(rectangle(s["m"], s["u"], *s["size"]))
    return out, ways


def main():
    out, ways = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "wb") as f:
        pickle.dump(out, f, protocol=5)
    led = [s for s in out if s["gangway"]]
    slope = np.array([s["gangway"]["slope"] for s in led])
    print(f"{len(out)} pontoons, {len(led)} with a gangway, slopes {slope.min():.2f} to {slope.max():.2f}, {(slope > STEEP + 0.02).sum()} steeper than {STEEP}; "
          f"{sum(len(s['ways']) for s in out)} of {len(ways)} footbridges of the map belong to them")


def load():
    with open(OUT, "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    main()
