"""What kind of place a point lies in: inner city court, villa garden, housing estate, park, cemetery, river bank ...

Taken from the land use of OpenStreetMap and from the size, height and density of the houses around the point.
Used for the choice of tree species, lamps, bollards and other things that differ from quarter to quarter.
"""
from functools import lru_cache

import numpy as np
import rasterio.features
import scipy.ndimage as ndi
import shapely
from rasterio.transform import from_origin

import common as C
import objects_osm as O
import objects_species as S
import objects_streets as T

PLACES = {k: i for i, k in enumerate(("street", "park", "villa", "house", "estate", "court", "cemetery", "waste", "river",
                                      "farm", "forest"))}
STREET_REACH = 4.5        # metres, a tree this near to a carriageway is a street tree
RIVER_REACH = 35.0
COURT_SHARE = 0.42        # share of built ground from which on a place counts as inner city

# Streets on the plateau of the Castle; the quarter is the hull around them.
CASTLE_STREETS = {"Úri utca", "Országház utca", "Fortuna utca", "Táncsics Mihály utca", "Tárnok utca", "Dísz tér",
                  "Szentháromság tér", "Szentháromság utca", "Tóth Árpád sétány", "Szent György tér", "Színház utca",
                  "Bécsi kapu tér", "Kapisztrán tér", "Hess András tér", "Móra Ferenc utca", "Anna utca", "Nőegylet utca",
                  "Dárda utca", "Petermann bíró utca", "Kard utca", "Fortuna köz", "Balta köz"}
CASTLE_CENTRE, CASTLE_REACH = (-460, 456), 900.0     # streets of the same name elsewhere are left out
CASTLE_RIM = 30.0
PALACE, PALACE_REACH = (30, -200), 190.0             # the former royal palace, which has no streets of its own
VILLA_DISTRICTS = ("I.", "II.", "XII.", "XI.")

def area_place(t):
    """Kind of place an area tag stands for, or None."""
    use, leisure, natural, amenity = (t.get(k) for k in ("landuse", "leisure", "natural", "amenity"))
    if use == "cemetery" or amenity == "grave_yard":
        return "cemetery"
    if use == "forest" or natural == "wood":
        return "forest"
    if use in ("allotments", "orchard", "farmland", "vineyard", "plant_nursery", "farmyard"):
        return "farm"
    if use in ("industrial", "railway", "brownfield", "construction", "quarry", "landfill", "garages", "depot", "military") \
            or natural in ("scrub", "heath"):
        return "waste"
    if leisure in ("park", "garden", "playground", "dog_park") or use in (
            "grass", "village_green", "recreation_ground", "flowerbed", "meadow") or natural in (
            "grassland", "shrubbery", "tree_group") or amenity in (
            "school", "kindergarten", "university", "hospital", "college") or t.get("tourism") == "zoo":
        return "park"
    return None


class Surroundings:
    """Share of built ground, size of the houses and number of storeys around any point."""
    CELL = 8.0
    WINDOW = 13  # cells: about 100 m

    def __init__(self):
        e0, n0, e1, n1 = O.playable().buffer(O.MARGIN).bounds
        self.e0, self.n1 = e0, n1
        shape = int((n1 - n0) / self.CELL) + 1, int((e1 - e0) / self.CELL) + 1
        tr = from_origin(e0, n1, self.CELL, self.CELL)
        size, levels, small = [], [], []
        for _, g, t in O.load("areas"):
            if t.get("building", "no") in ("no", "roof", "construction", "proposed"):
                continue
            size.append((g, float(np.log(max(g.area, 10)))))
            lv = T.number(t.get("building:levels"))
            if lv and lv < 40:
                levels.append((g, float(lv)))
            if g.area < 40:
                small.append(g)

        def burn(items, value=None):
            if not items:
                return np.zeros(shape, np.float32)
            it = items if value is None else [(g, value) for g in items]
            return rasterio.features.rasterize(it, out_shape=shape, transform=tr, dtype="float32", all_touched=False)
        built = burn([g for g, _ in size], 1.0)
        known = burn([g for g, _ in levels], 1.0)

        def mean(a, w):
            return ndi.uniform_filter(a, self.WINDOW) / np.maximum(ndi.uniform_filter(w, self.WINDOW), 1e-3)
        self.share = ndi.uniform_filter(built, self.WINDOW)
        self.size = np.exp(mean(burn(size), built))
        self.levels = np.where(ndi.uniform_filter(known, self.WINDOW) > 0.02, mean(burn(levels), known), 0)

    def at(self, xy):
        c = np.clip(((xy[:, 0] - self.e0) / self.CELL).astype(int), 0, self.share.shape[1] - 1)
        r = np.clip(((self.n1 - xy[:, 1]) / self.CELL).astype(int), 0, self.share.shape[0] - 1)
        return self.share[r, c], self.size[r, c], self.levels[r, c]


def housing(xy, around):
    """court, estate, villa or house for points in built-up ground."""
    share, size, levels = around.at(xy)
    hills = shapely.union_all([g for name, g in C.districts() if name.split()[0] in VILLA_DISTRICTS])
    shapely.prepare(hills)
    in_hills = shapely.contains_xy(hills, xy[:, 0], xy[:, 1])
    out = np.full(len(xy), PLACES["house"], np.uint8)
    out[in_hills] = PLACES["villa"]
    out[(size > 420) & (share < COURT_SHARE) | (levels >= 4.5) & (share < 0.36)] = PLACES["estate"]
    out[(share >= COURT_SHARE) & (size > 180)] = PLACES["court"]
    return out


@lru_cache(maxsize=1)
def castle():
    """The Castle quarter on the plateau, where lamps and paving are historic."""
    near = shapely.Point(CASTLE_CENTRE).buffer(CASTLE_REACH)
    lines = [shapely.LineString(p) for _, p, _, t in O.load("lines") if t.get("name") in CASTLE_STREETS and "highway" in t]
    zone = shapely.concave_hull(shapely.union_all([g for g in lines if near.contains(g)]), ratio=0.3).buffer(CASTLE_RIM)
    zone = zone.union(shapely.Point(PALACE).buffer(PALACE_REACH))
    shapely.prepare(zone)
    return zone


class Places:
    """Looks up the kind of place, the great park and the street of any point."""

    def __init__(self, layers):
        self.layers = layers
        geoms, kinds, area, parks = [], [], [], []
        water = []
        for _, g, t in O.load("areas"):
            k = area_place(t)
            if k:
                geoms.append(g)
                kinds.append(PLACES[k])
                area.append(g.area)
                parks.append((t.get("leisure") == "park") * g.area)
            if t.get("natural") == "water" and g.area > 30_000:
                water.append(g)
        self.geoms, self.kinds, self.area, self.park = np.array(geoms), np.array(kinds), np.array(area), np.array(parks)
        self.index = shapely.STRtree(self.geoms)
        self.great = {}
        for _, g, t in O.load("areas"):
            if t.get("name") in S.GREAT_PARKS and t.get("natural") != "water":
                key = S.GREAT_PARKS[t["name"]]
                self.great[key] = shapely.union(self.great[key], g) if key in self.great else g
        # The slopes of Gellert hegy carry no name in the map; the hill is inside this circle.
        hill = shapely.Point(430, -1130).buffer(560)
        self.great["Gellért-hegy"] = shapely.union(self.great.get("Gellért-hegy", hill), hill)
        self.water = shapely.union_all(water)
        self.around = Surroundings()
        streets = [(p, t["name"]) for _, p, _, t in O.load("lines")
                   if "name" in t and T.road_class(t) in T.CAR_CLASSES + ("pedestrian",) and t["highway"] != "service"
                   and not T.is_underground(t)]
        self.street_names = np.array([n for _, n in streets])
        self.street_lines = shapely.STRtree([shapely.LineString(p) for p, _ in streets])

    def street(self, xy, reach=30.0):
        """Name of the nearest named street, '' when there is none within reach."""
        out = np.full(len(xy), "", dtype=object)
        i, j = self.street_lines.query_nearest(shapely.points(xy), max_distance=reach, all_matches=False)
        out[i] = self.street_names[j]
        return out

    def kind(self, xy, road_distance):
        """(code of the place, name of the great park or '')"""
        n = len(xy)
        points = shapely.points(xy)
        i, j = self.index.query(points, predicate="intersects")
        order = np.lexsort((self.area[j],))[::-1]  # large first, so that the smallest polygon wins
        smallest = np.full(n, -1)
        smallest[i[order]] = j[order]
        out = housing(xy, self.around)
        built = out.copy()
        known = smallest >= 0
        out[known] = self.kinds[smallest[known]]
        # A lawn between blocks of flats is an estate, a lawn in a real park is a park.
        in_park = np.zeros(n, bool)
        big = self.park[j] > 3000
        in_park[i[big]] = True
        lawn = (out == PLACES["park"]) & ~in_park & (built == PLACES["estate"])
        out[lawn] = PLACES["estate"]
        in_cemetery = np.zeros(n, bool)
        in_cemetery[i[self.kinds[j] == PLACES["cemetery"]]] = True
        out[in_cemetery] = PLACES["cemetery"]
        park = np.full(n, "", dtype=object)
        for key, g in self.great.items():
            shapely.prepare(g)
            park[shapely.contains_xy(g, xy[:, 0], xy[:, 1])] = key
        shapely.prepare(self.water)
        near = shapely.dwithin(points, self.water, RIVER_REACH)
        out[near & (road_distance > 6) & (built != PLACES["court"]) & (park == "") & ~in_cemetery] = PLACES["river"]
        street = (road_distance < STREET_REACH) & ~np.isin(out, [PLACES["forest"], PLACES["cemetery"], PLACES["farm"]]) & (
            (park == "") | (road_distance < 2.0))
        out[street] = PLACES["street"]
        return out, park
