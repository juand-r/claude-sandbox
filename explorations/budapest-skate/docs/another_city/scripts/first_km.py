"""The first square kilometre of another city, out of its OpenStreetMap extract alone: real outlines of houses, streets, parks and water, simple rules for all else, flat ground.

    python first_km.py <extract.osm.pbf> <longitude> <latitude> <empty folder>        (run it in pipeline/, with the Python of the virtual environment)

The point becomes the middle of region 0,0.  The folder gets build/ (tables of stage 1 and packed parts) and data/ (what the game loads); nothing else is written.  To look at it:

    DATA_DIR=<folder>/data node tools/shot.mjs out.png --at "512,+1.7,-512" --look "0,5" --hour 14 --query "parts=City,RoomSheet,Solid,Probe"

Needs the compiled helpers in BUILD/bin and the textures in web/data/tex (materials.py).  It is a stand-in: heights are guessed from the number of storeys, all roofs are flat.
"""
import os
import pickle
import sys
import time
from pathlib import Path

import mapbox_earcut
import numpy as np
import osmium
import pyproj
import shapely
import shapely.wkb

SOURCE, LON, LAT, OUT = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), Path(sys.argv[4]).resolve()
BUILD, DATA = OUT / "build", OUT / "data"
os.environ["BUDAPEST_BUILD"], os.environ["BUDAPEST_REGIONS"] = str(BUILD), "0,0"
sys.path.insert(0, os.getcwd())
import common  # noqa: E402

common.DATA, common.OSM, common.PROJ = DATA, Path(SOURCE), f"+proj=tmerc +lat_0={LAT} +lon_0={LON} +k=1 +x_0=512 +y_0=512 +ellps=WGS84"
common._fwd = pyproj.Transformer.from_crs(4326, common.PROJ, always_xy=True)
common._inv = pyproj.Transformer.from_crs(common.PROJ, 4326, always_xy=True)

SIZE, AROUND, STOREY, GROUND = 1024, 150, 3.5, 105.0       # metres: the region, what is read around it, a storey, height of the flat ground
WIDTH = {"motorway": 12, "trunk": 12, "primary": 12, "secondary": 10, "tertiary": 8, "residential": 6.5, "unclassified": 6.5, "living_street": 5, "service": 4, "pedestrian": 6}
PAVEMENT = 2.5                                              # metres on each side of a street
GREEN = {("leisure", "park"), ("leisure", "garden"), ("landuse", "grass"), ("landuse", "forest"), ("natural", "wood"), ("natural", "grassland"), ("natural", "scrub")}
REGION, NO_RIVER = shapely.box(0, 0, SIZE, SIZE), shapely.box(-9e4, -9e4, -8.9e4, -8.9e4)


class Map(osmium.SimpleHandler):
    """The areas and streets of the window, in metres."""

    def __init__(self):
        super().__init__()
        self.wkb, self.areas, self.streets = osmium.geom.WKBFactory(), [], []
        (w, s), (e, n) = common.to_lonlat(-AROUND, -AROUND), common.to_lonlat(SIZE + AROUND, SIZE + AROUND)
        self.box = w, s, e, n

    def near(self, nodes):
        w, s, e, n = self.box
        return any(w < p.lon < e and s < p.lat < n for p in nodes if p.location.valid())

    def way(self, o):
        if o.tags.get("highway", "").removesuffix("_link") in WIDTH and "tunnel" not in o.tags and "bridge" not in o.tags and o.tags.get("area") != "yes" and len(o.nodes) > 1 and self.near(o.nodes):
            self.streets.append((common.geom_to_local(shapely.wkb.loads(self.wkb.create_linestring(o), hex=True)), o.tags["highway"].removesuffix("_link")))

    def area(self, o):
        t = o.tags
        if ("building" in t or t.get("natural") == "water" or any(t.get(k) == v for k, v in GREEN)) and any(self.near(r) for r in o.outer_rings()):
            g = common.geom_to_local(shapely.wkb.loads(self.wkb.create_multipolygon(o), hex=True))
            self.areas.append((("w" if o.from_way() else "r") + str(o.orig_id()), g, dict(t)))


def number(text):
    try:
        return float(str(text).split(";")[0].replace(",", ".").replace("m", ""))
    except ValueError:
        return None


def houses(areas, streets):
    """buildings, walls and roofs in the formats of docs/CONTRACT.md"""
    found = []
    for name, g, t in areas:
        if t.get("building", "no") == "no":
            continue
        for k, p in enumerate(shapely.get_parts(g)):
            p = shapely.geometry.polygon.orient(p.simplify(0.1))
            if p.is_valid and p.area > 8 and p.within(REGION):
                levels = max(1, int(number(t.get("building:levels")) or (3 if p.area > 80 else 1)))
                found.append((f"{name}/{k}", p, levels, number(t.get("height")) or levels * STOREY + 1.0, t))
    tree, buildings, walls, roofs = shapely.STRtree([f[1] for f in found]), [], {}, {}
    for i, (key, p, levels, eave, t) in enumerate(found):
        buildings.append({"id": key, "poly": p, "zone": "core", "eave": eave, "min_h": 0, "h_src": "model", "levels": levels, "roof": "flat", "roof_h": 0.0, "roof_mat": "bitumen",
                          "style": "eclectic" if 3 <= levels <= 6 else "house" if levels < 3 else "slab60", "year": None, "color": None, "roof_color": None, "use": "apartments",
                          "name": t.get("name"), "street": t.get("addr:street"), "number": t.get("addr:housenumber"), "landmark": None, "look": {}, "quarter": None, "mast": None})
        rings = [np.asarray(p.exterior.coords)[:-1]] + [np.asarray(q.coords)[:-1] for q in p.interiors]
        v = np.concatenate(rings)
        f = mapbox_earcut.triangulate_float64(v, np.cumsum([len(q) for q in rings]).astype(np.uint32)).reshape(-1, 3)
        roofs[key] = {"v": np.column_stack([v, np.full(len(v), eave)]).astype(np.float32), "f": f.astype(np.uint16), "kind": np.full(len(f), 2, np.uint8)}
        rows = []
        for q in rings:
            for a, z in zip(q, np.roll(q, -1, 0)):           # the open air lies on the right of a -> z
                d = z - a
                if np.hypot(*d) < 0.05:
                    continue
                m = shapely.Point((a + z) / 2 + np.array([d[1], -d[0]]) / np.hypot(*d) * 0.2)
                low = max((found[j][3] for j in tree.query(m, predicate="within") if j != i), default=0.0)
                if low < eave - 0.3:                         # above a lower neighbour the wall is blank
                    rows.append((*a, *z, low, eave, 2 if low else 0 if m.distance(streets) < 4 else 1))
        walls[key] = rows
    return buildings, walls, roofs


def ground(areas, streets, buildings):
    """The partition of the region: every place belongs to one surface."""
    built = shapely.union_all([b["poly"] for b in buildings])
    union = lambda want: shapely.union_all([g for _, g, t in areas if want(t)])
    walk_only = shapely.union_all([g.buffer(WIDTH[k] / 2 + 1) for g, k in streets if k == "pedestrian"])
    road = shapely.union_all([g.buffer(WIDTH[k] / 2, quad_segs=4) for g, k in streets if k != "pedestrian"]) - built
    walk = shapely.union_all([g.buffer(WIDTH[k] / 2 + PAVEMENT, quad_segs=4) for g, k in streets if k not in ("pedestrian", "service")] + [walk_only]) - built - road
    water = union(lambda t: t.get("natural") == "water") - built - road - walk
    grass = union(lambda t: any(t.get(k) == v for k, v in GREEN)) - built - road - walk - water
    shapes = {"road": road, "sidewalk": walk, "water": water, "grass": grass, "yard": REGION - built - road - walk - water - grass}
    poly = {k: [p for p in shapely.get_parts(shapely.intersection(g, REGION)) if p.geom_type == "Polygon" and p.area > 0.05] for k, g in shapes.items()}
    looks = {"road": ("asphalt", 0.0), "sidewalk": ("paving_stones", 0.12), "water": ("water", 0.12), "grass": ("grass", 0.12), "yard": ("unknown", 0.12)}
    edge = shapely.intersection(shapely.union_all(poly["road"]).boundary, shapely.union_all(poly["sidewalk"]).buffer(0.01))
    lines = [g for g in shapely.get_parts(shapely.line_merge(shapely.union_all([x for x in shapely.get_parts(edge) if "Line" in x.geom_type]))) if g.length > 0.5]
    kerb = [{"line": np.asarray(g.coords), "h": np.full(len(g.coords), 0.12, np.float32), "kind": "kerb"} for g in lines]
    part = {"poly": {k: v for k, v in poly.items() if v}, "attr": {k: [looks[k]] * len(v) for k, v in poly.items() if v}, "poly_outside": {}, "attr_outside": {}, "info": {}, "kerb": kerb}
    return part | {k: [] for k in ("marking", "rail", "fence", "wall", "railing", "steps", "gate", "hump")} | {"bay": np.zeros((0, 6))}


def save(name, value):
    f = BUILD / name
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "wb") as out:
        pickle.dump(value, out)


def main():
    t0 = time.time()
    town = Map()
    town.apply_file(SOURCE, locations=True)
    streets = shapely.union_all([g.buffer(WIDTH[k] / 2 + PAVEMENT) for g, k in town.streets])
    buildings, walls, roofs = houses(town.areas, streets)
    print(f"{len(buildings)} houses, {sum(map(len, walls.values()))} walls, {len(town.streets)} streets, {time.time() - t0:.0f} s", flush=True)
    for name, value in (("buildings.pkl", buildings), ("walls.pkl", walls), ("roofs.pkl", roofs), ("ground_cache/part/0_0.pkl", ground(town.areas, town.streets, buildings)),
                        ("pack/pillars.pkl", np.zeros((0, 7))), ("pack/roof_posts.pkl", {}), ("pack/decks.pkl", []),
                        ("terrain_cache/open_water.pkl", [(NO_RIVER, {}, "none")])):
        save(name, value)
    save("buildings_cache/style.pkl", {"group": np.arange(len(buildings))})                       # every house is a building of its own
    np.savez(BUILD / "buildings_cache/contacts.npz", i=np.zeros(0, int), j=np.zeros(0, int), length=np.zeros(0))
    np.savez(BUILD / "terrain.npz", h=np.full((3073, 3329), GROUND, np.float32), water=np.full((3073, 3329), np.nan, np.float32))
    DATA.mkdir(parents=True, exist_ok=True)
    for link, to in ((BUILD / "bin", common.SHARED / "bin"), (DATA / "tex", common.REPO / "web/data/tex")):
        if not link.exists():
            link.symlink_to(to)

    import objects_places
    save("objects.pkl", {"shop": np.zeros(0, objects_places.SHOP), "door": np.zeros(0, objects_places.DOOR), "meta": {"codes": {"shop": {"kind": dict(enumerate(objects_places.KINDS))}}}})
    import facade_rules
    import facade_table
    import ground_slopes
    import pack
    import pack_buildings
    import pack_ground
    import pack_names
    import pack_pieces
    import pack_shops
    import pack_sky
    from modules import base
    ground_slopes.shore = lambda: (NO_RIVER, shapely.LineString())          # without a river there are no quays
    pack_buildings.replaced = lambda: set()                  # no landmark takes the place of a house
    facade_rules.streets_in_sight = lambda ids: [("", False)] * len(ids)     # which street a house looks at is found by objects_fronts.py
    pack_names.inventions = lambda place: pack_names.R.UNMAPPED             # invented shops: no fine streets, no quarters for visitors
    sys.argv = ["pack"]
    for step in (facade_table, pack_sky, pack_ground, pack_buildings):
        step.main()
        print(f"{step.__name__} done, {time.time() - t0:.0f} s", flush=True)
    table = np.load(BUILD / "pack/buildings/r_0_0.npz")["bt"]
    used = set(table[:, [facade_table.FIELDS[p][0] for p in facade_table.PIECES]].reshape(-1).tolist())
    made = {m.name: m for m in base.load()}
    names = {n for n, k in pack_pieces.layers().items() if k in used} & set(made)
    for n in sorted(names):
        base.bake(made[n])
    pack_pieces.main(DATA / "pieces", names)
    print(f"{len(names)} pieces of house fronts done, {time.time() - t0:.0f} s", flush=True)
    pack_shops.main()
    sys.argv = ["pack", "all", str(DATA / "city")]
    pack.main()
    print(f"all done, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
