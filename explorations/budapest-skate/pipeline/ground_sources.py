"""Step 5 of the ground partition: everything becomes polygons with a class, a surface, a level and a priority.

The planar partition is made later, region by region: every point of the ground gets the class of the polygon with
the highest priority that covers it. This step only prepares these polygons and writes them by region.
Result: BUILD/ground_cache/src/<rx>_<rn>.pkl.
"""
import pickle
import sys

import numpy as np
import shapely

import ground_green
import ground_net
import ground_osm
import ground_roads
from common import BUILD, REGION, regions
from ground_net import CACHE, GREEN, number, round_corners
from ground_roads import DENSE, RANK, TRAM_HALF, disc, highway_class, strip
from ground_sides import GATE_HALF

SRC = CACHE / "src"
PAD = 45.0      # polygons this far outside a region are written with it

CLASSES = ["yard", "grass", "forest", "scrub", "water", "road", "sidewalk", "plaza", "setts", "path", "ballast",
           "tram_paved", "tram_grass", "dirt", "sand", "pitch", "parking", "concrete", "court", "playground", "rock",
           "garden", "cemetery", "bridge_deck", "stairs"]
CODE = {c: i for i, c in enumerate(CLASSES)}

# Height of a surface over the carriageway, metres. A kerb stands wherever two neighbours differ.
LOW, RAISED, TRAM_BED, BUS_PLATFORM, TRAM_PLATFORM, RAIL_PLATFORM = 0.0, 0.12, 0.06, 0.18, 0.30, 0.55

SETT = {"sett", "cobblestone", "unhewn_cobblestone", "cobblestone:flattened"}
SLABS = {"paving_stones", "bricks", "tiles", "stone", "plates", "paving_stones:30", "paving_stones:20"}
CONCRETE = {"concrete", "concrete:plates", "concrete:lanes", "grass_paver", "wood", "metal", "metal_grid", "plastic",
            "wooden_cube", "rubber", "acrylic"}
GRAVEL = {"gravel", "fine_gravel", "compacted", "pebblestone", "unpaved", "stepping_stones", "chipseal", "woodchips"}
EARTH = {"ground", "dirt", "earth", "mud", "rock", "grass", "scrub"}
GATE_SURFACES = ("concrete", "paving_stones", "asphalt", "concrete", "paving_stones")      # drives through the grass before the gates of single houses


def carriageway_class(surface):
    """(class, surface, paved) of a road from its surface tag."""
    s = surface or "asphalt"
    if s in SETT:
        return "setts", s, True
    if s in SLABS:
        return "plaza", s, True
    if s in CONCRETE:
        return "concrete", s, True
    if s in GRAVEL:
        return "path", s, False
    if s == "sand":
        return "sand", s, False
    if s in EARTH:
        return "dirt", s, False
    return "road", "asphalt", True


def footway_class(t, default):
    """(class, surface) of a footpath; `default` when it has no surface tag."""
    s = t.get("surface") or default
    if t.get("footway") == "sidewalk" and s in EARTH:
        return "path", "compacted"                                  # what the map calls a pavement of dirt is a walk trodden hard, light as sand (the quay below Széchenyi rakpart), not mud
    if s in SETT:
        return "setts", s
    if s in ("wood", "metal", "metal_grid"):
        return "concrete", s
    if s in GRAVEL or s in ("tartan", "rubber", "artificial_turf", "clay"):
        return "path", s
    if s == "sand":
        return "sand", s
    if s in EARTH:
        return "dirt", s
    return "sidewalk", s


# priorities: the higher one is seen
P_HOUSE, P_STEPS, P_ISLAND, P_PLATFORM, P_ROAD, P_CROSSING, P_BED = 1000, 98, 96, 94, 90, 86, 84
P_PARKING, P_POOL, P_PLAZA, P_PAVEMENT, P_WALK, P_SERVICE, P_WATER, P_FOOT = 83, 82, 81, 80, 79, 76, 73, 72
P_AREA, P_BACK, P_VERGE, P_BARE = 60, 40, 30, 10

BUILT_ON = {"industrial": "industry", "commercial": "industry", "retail": "industry", "railway": "railway",
            "garages": "industry", "construction": "bare", "brownfield": "bare", "landfill": "bare",
            "quarry": "bare", "military": "public", "education": "public", "religious": "public",
            "institutional": "public", "residential": None, "farmland": "field", "farmyard": "field",
            "plant_nursery": "field", "greenhouse_horticulture": "field", "orchard": "field", "vineyard": "field"}
PUBLIC = {"school", "kindergarten", "university", "college", "hospital", "clinic", "social_facility",
          "community_centre", "townhall", "police", "fire_station", "childcare"}


def flat_fountain(t):
    """Jets straight out of the pavement, without a basin: one walks through them."""
    return t.get("fountain") == "splash_pad" or "interaktív" in t.get("name", "")


def area_source(t, area):
    """(class, surface, level, priority) of a mapped area, or ('zone', name), or None when it says nothing."""
    if t.get("location") in ("underground", "indoor", "roof", "rooftop") or t.get("indoor", "no") != "no":
        return None
    if number(t.get("layer", "0"), 0) < 0 and t.get("natural") != "water" or t.get("tunnel", "no") != "no":
        return None
    if "level" in t and t["level"] not in ("0", "0;1", "-1;0", "0;-1") and t.get("leisure") != "park":
        return None
    small = 9.0 * (1 - np.log10(np.clip(area, 1, 1e7)) / 7)      # of two nested areas the smaller one is seen
    surface = t.get("surface")
    hw, land, lei, nat, am = (t.get(k) for k in ("highway", "landuse", "leisure", "natural", "amenity"))
    mm, ah, pt, rw = (t.get(k) for k in ("man_made", "area:highway", "public_transport", "railway"))

    if ah == "traffic_island":
        return "sidewalk", surface or "concrete", RAISED, P_ISLAND
    if ah == "prohibited" or mm == "bridge":
        return None
    if "platform" in (hw, pt, rw):
        rail = rw == "platform" or t.get("train") == "yes"
        tram = t.get("tram") == "yes"
        lift = TRAM_PLATFORM if tram or (rail and t.get("tram")) else RAIL_PLATFORM if rail else BUS_PLATFORM
        return "sidewalk", surface or "asphalt", lift, P_PLATFORM
    if hw == "steps" or ah == "steps":
        return "stairs", surface or "stone", RAISED, P_STEPS
    if hw in ("pedestrian", "footway", "path") or ah in ("pedestrian", "footway", "path"):
        c, s = footway_class(t, "paving_stones")
        return ("plaza" if c == "sidewalk" else c), s, RAISED, P_PLAZA
    if hw in ("service", "residential", "living_street") or ah in ("service", "residential"):
        c, s, paved = carriageway_class(surface)
        return c, s, LOW if paved else RAISED, P_SERVICE
    if am == "parking" or am == "parking_space":
        if t.get("parking") in ("underground", "multi-storey", "rooftop", "sheds", "carports"):
            return None
        c, s, paved = carriageway_class(surface)
        lift = LOW if paved and t.get("parking") != "on_kerb" else RAISED
        return ("parking" if paved else c), s, lift, P_PARKING + (0.5 if am == "parking_space" else 0)
    if am == "fountain" and flat_fountain(t):
        return "plaza", surface or "paving_stones", RAISED, P_POOL
    if am == "fountain" or lei == "swimming_pool":
        return "water", "fountain" if am == "fountain" else "pool", RAISED, P_POOL
    if nat == "water" or land in ("basin", "reservoir") or t.get("waterway") in ("riverbank", "dock"):
        return "water", t.get("water", "water"), RAISED, P_WATER + small / 20
    if mm == "pier":
        return "concrete", surface or "wood", RAISED, P_WATER + 0.9
    if lei == "pitch":
        return "pitch", surface or t.get("sport", "unknown").split(";")[0], RAISED, P_AREA + small
    if lei == "track":
        return "pitch", surface or "tartan", RAISED, P_AREA + small
    if lei in ("playground", "fitness_station") or am == "traffic_park":
        return "playground", surface or "unknown", RAISED, P_AREA + small
    if t.get("playground") == "sandpit" or nat in ("sand", "beach"):
        return "sand", "sand", RAISED, P_AREA + small
    if lei == "dog_park":
        return "grass", "dog_park", RAISED, P_AREA + small
    if land in ("grass", "village_green", "recreation_ground", "greenfield", "winter_sports") or nat == "grassland":
        return "grass", "grass", RAISED, P_AREA + small
    if land == "meadow" or nat in ("heath", "wetland"):
        return "grass", "meadow", RAISED, P_AREA + small
    if land == "flowerbed" or lei == "garden" or mm == "planter":
        return "garden", "flowerbed" if lei != "garden" else "garden", RAISED, P_AREA + small
    if nat in ("scrub", "shrubbery"):
        return "scrub", nat, RAISED, P_AREA + small
    if land == "forest" or nat == "wood":
        return "forest", t.get("leaf_type", "forest"), RAISED, P_AREA + small
    if nat in ("bare_rock", "scree", "shingle"):
        return "rock", nat, RAISED, P_AREA + small
    if nat == "mud":
        return "dirt", "mud", RAISED, P_AREA + small
    if land == "cemetery" or am == "grave_yard":
        return "cemetery", "cemetery", RAISED, P_BACK + small
    if land == "allotments":
        return "yard", "allotments", RAISED, P_BACK + small
    if t.get("golf") in ("fairway", "tee", "green", "rough"):
        return "grass", "golf", RAISED, P_AREA + small
    if t.get("golf") == "bunker":
        return "sand", "sand", RAISED, P_AREA + small
    if t.get("aeroway") in ("runway", "taxiway", "apron", "helipad"):
        c, s, _ = carriageway_class(surface or "asphalt")
        return (c if c != "dirt" else "grass"), s, RAISED, P_AREA + small
    if mm == "courtyard":
        return "court", surface or "unknown", RAISED, P_AREA + small
    if mm == "reservoir_covered":
        return "grass", "grass", RAISED, P_AREA + small
    if lei in ("park", "nature_reserve", "common"):
        return "zone", "park"
    if t.get("place") == "square":
        return "zone", "square"
    if land in BUILT_ON:
        return ("zone", BUILT_ON[land]) if BUILT_ON[land] else None
    if am in PUBLIC or lei in ("sports_centre", "stadium", "water_park"):
        return "zone", "public"
    if am == "fuel" or lei in ("ice_rink",):
        return "zone", "industry"
    return None


class Sources:
    """Growing table of polygons."""

    def __init__(self):
        self.g, self.cls, self.surf, self.lift, self.prio, self.use, self.ref = [], [], [], [], [], [], []

    def add(self, g, cls, surf, lift, prio, use, ref):
        if g is None or shapely.is_empty(g):
            return
        self.g.append(g)
        self.cls.append(CODE[cls])
        self.surf.append(surf)
        self.lift.append(lift)
        self.prio.append(prio)
        self.use.append(use)
        self.ref.append(ref)


def carve_table(blocks, polys, greens):
    """block index -> union of the lawns that only touch it from the side.

    Lawns are drawn from aerial pictures, so their edge is better than a computed kerb. A lawn that the centre
    line runs through is only a background and does not cut the street.
    """
    tree = shapely.STRtree(greens)
    i, j = tree.query(polys, predicate="intersects")
    lines = np.array([shapely.linestrings(b["p"]) for b in blocks], dtype=object)
    inside = shapely.length(shapely.intersection(lines[i], greens[j])) / np.maximum(shapely.length(lines[i]), 0.1)
    keep = inside < 0.12
    table = {}
    for a, b in zip(i[keep], j[keep]):
        table.setdefault(int(a), []).append(int(b))
    return {a: shapely.union_all(greens[v]) for a, v in table.items()}


def foot_width(t):
    w = number(t.get("width"))
    if w and 0.8 <= w <= 20:
        return w
    if t["highway"] == "cycleway":
        if t.get("segregated") == "yes" or t.get("foot") in ("yes", "designated"):
            return 3.6
        return 1.6 if t.get("oneway") == "yes" else 2.3
    if t["highway"] == "path":
        return 1.2
    if t.get("footway") == "sidewalk":
        return 2.0
    if t.get("bicycle") == "designated":
        return 3.0
    return 1.9 if t.get("surface") in (None, "asphalt", "paving_stones", "concrete", "sett", "paved") else 1.5


def steps_width(t):
    w = number(t.get("width"))
    return w if w and 0.8 <= w <= 40 else 2.4


def add_streets(src, roads, greens):
    streets = [b for b in roads["blocks"] if b["kind"] in ("street", "service", "driveway", "aisle", "track")
               and b["storey"] == "ground"]
    full = np.array([strip(b["p"], b["n"], -b["kR"], b["kL"]) for b in streets], dtype=object)
    cut = carve_table(streets, full, greens)
    n_cut = 0
    node_half = {}
    for i, b in enumerate(streets):
        t, g = b["tags"], full[i]
        cls, surf, paved = carriageway_class(t.get("surface") or ("dirt" if b["kind"] == "track" else None))
        street = b["kind"] == "street"
        if i in cut:
            core = strip(b["p"], b["n"], -np.minimum(b["kR"], 1.4), np.minimum(b["kL"], 1.4))
            g = shapely.union(shapely.difference(g, cut[i]), core)
            n_cut += 1
        lift = LOW if paved else RAISED
        prio = P_ROAD if street else P_SERVICE
        use = b["kind"]
        # where two streets cross the paving is that of the greater one, and asphalt when they are equal
        above = 0.1 * RANK.get(highway_class(t), 0) + 0.05 * (cls == "road") if street else 0
        src.add(g, cls, surf, lift, prio + above, use, b["id"])
        for end in (0, -1):
            key = tuple(ground_net.node_key(b["raw"][end])[0].tolist())
            node_half.setdefault((key, prio), []).append((min(b["kL"][end], b["kR"][end]), b["p"][end], cls, surf, lift,
                                                          use, b["id"]))
        if not street:
            continue
        for side, sign in (("L", 1), ("R", -1)):
            k, p, q = b["k" + side], b["p" + side], b["q" + side]
            psurf = t.get(f"sidewalk:{'left' if side == 'L' else 'right'}:surface") or t.get("sidewalk:both:surface")
            pc, ps = footway_class({"surface": psurf}, "asphalt")
            inner = b["g" + side]
            pave = strip(b["p"], b["n"], sign * (k - 0.3 if inner is None else np.where(inner > k, inner, k - 0.3)), sign * p)
            if pave is not None and i in cut:
                pave = shapely.difference(pave, cut[i])
            src.add(pave, pc, ps, RAISED, P_PAVEMENT, "pavement", b["id"])
            if inner is not None:                        # grass between the kerb and the pavement
                green = strip(b["p"], b["n"], sign * (k - 0.3), sign * np.where(inner > k, inner + 0.05, np.nan))
                src.add(green, "grass", "verge", RAISED, P_VERGE, "verge", b["id"])
                for line in b["gates" + side]:
                    gc, gs = footway_class({"surface": GATE_SURFACES[int(abs(line).sum()) % len(GATE_SURFACES)]}, "asphalt")
                    src.add(shapely.buffer(shapely.linestrings(line), GATE_HALF, cap_style="flat"), gc, gs, RAISED, P_PAVEMENT, "pavement", b["id"])
            if b["side" + side] in ("fence", "guess"):
                a = np.where(np.isfinite(p), p, k) - 0.05
                verge = strip(b["p"], b["n"], sign * a, sign * np.where(q > a + 0.1, q, np.nan))
                town = np.median(ground_net.density(*b["p"].T)) > DENSE
                src.add(verge, "sidewalk" if town else "grass", "asphalt" if town else "verge", RAISED, P_VERGE, "verge",
                        b["id"])
    for (key, prio), arms in node_half.items():          # round joints between blocks
        if len(arms) < 2:
            continue
        r, p, cls, surf, lift, use, ref = sorted(arms, key=lambda x: -x[0])[1]
        src.add(disc(p, max(r, 0.5)), cls, surf, lift, prio - 0.1, use, ref)
    for g, surface in roads["corners"]:
        cls, surf, paved = carriageway_class(surface)
        src.add(g, cls, surf, LOW if paved else RAISED, P_ROAD - 0.2, "corner", "corner")
    print("carriageways", len(streets), "of which cut by lawns", n_cut)


def add_walks(src, roads):
    """Pedestrian streets that are only a line in OSM: paved from front to front, or between the lawns."""
    for b in roads["blocks"]:
        if b["kind"] != "walk" or b["storey"] != "ground":
            continue
        t = b["tags"]
        half = (number(t.get("width")) or 5.0) / 2
        off = {}
        for side in "LR":
            house = np.minimum(b[f"bld{side}_d"], b[f"fence{side}_d"])
            green = np.where((b[f"green{side}_d"] > 1.0) & ~b["in_green"], b[f"green{side}_d"], np.inf)
            d = np.full(len(b["p"]), half)
            near_green, near_house = green < 9, house < 12
            d = np.where(near_green, green, d)
            d = np.where(near_house & (house < green), house + 0.6, d)
            off[side] = d
        cls, surf = footway_class(t, "paving_stones")
        g = strip(b["p"], b["n"], -off["R"], off["L"])
        src.add(g, "plaza" if cls == "sidewalk" else cls, surf, RAISED, P_WALK, "walk", b["id"])


def add_paths(src, roads):
    for b in roads["blocks"]:
        if b["kind"] not in ("foot", "cycle", "steps") or b["storey"] != "ground":
            continue
        t = b["tags"]
        n = len(b["p"])
        if b["kind"] == "steps":
            w = steps_width(t) / 2
            src.add(strip(b["p"], b["n"], np.full(n, -w), np.full(n, w)), "stairs", t.get("surface", "concrete"), RAISED,
                    P_STEPS, "steps", b["id"])
            continue
        crossing = "crossing" in (t.get("footway"), t.get("cycleway"), t.get("path"))
        w = foot_width(t) / 2
        cls, surf = footway_class(t, "ground" if t["highway"] == "path" else "asphalt")
        if crossing:
            w, prio, use = max(w, 1.6), P_CROSSING, "crossing"
        elif t.get("footway") == "sidewalk":
            prio, use = P_PAVEMENT - 0.5, "pavement"
        elif b["kind"] == "cycle":
            prio, use = P_FOOT + 0.5, "cycle"
        else:
            prio, use = P_FOOT + (0 if cls != "dirt" else -0.5), "foot"
        line = shapely.linestrings(b["p"])
        g = shapely.buffer(line, w, cap_style="round", quad_segs=4)
        src.add(g, cls, surf, RAISED, prio, use, b["id"])
        lane = (b["bldL_d"] < 7) & (b["bldR_d"] < 7)
        if lane.mean() > 0.5 and not crossing and t.get("access") != "private" and \
                np.median(ground_net.density(*b["p"].T)) > DENSE:
            src.add(strip(b["p"], b["n"], np.where(lane, -b["bldR_d"] - 0.6, np.nan),
                          np.where(lane, b["bldL_d"] + 0.6, np.nan)), cls, surf, RAISED, P_FOOT - 1, "foot", b["id"])


def tram_class(track, streets_tree, half, lawns_tree, squares_tree, ndvi):
    """Class of the bed of a tram or HEV track at points along it: tram_paved, tram_grass or ballast."""
    pts = track
    p = shapely.points(pts)
    # streets near the point: carriageway on the track itself, or on both sides of it
    i, j = streets_tree.query(p, predicate="dwithin", distance=11.0)
    lines = streets_tree.geometries[j]
    near = shapely.get_coordinates(shapely.line_interpolate_point(lines, shapely.line_locate_point(lines, p[i])))
    d = np.hypot(*(near - pts[i]).T)
    on_road = np.zeros(len(pts), bool)
    np.logical_or.at(on_road, i, d < half[j])
    tan = np.gradient(pts, axis=0) if len(pts) > 1 else np.array([[1.0, 0.0]])
    side = np.sign(tan[i, 0] * (near - pts[i])[:, 1] - tan[i, 1] * (near - pts[i])[:, 0])
    left, right = np.zeros(len(pts), bool), np.zeros(len(pts), bool)
    np.logical_or.at(left, i, side > 0)
    np.logical_or.at(right, i, side < 0)
    lawn = np.zeros(len(pts), bool)
    lawn[lawns_tree.query(p, predicate="within")[0]] = True
    green = ground_green.sample(ndvi, "leaf_off", pts[:, 0], pts[:, 1])
    k = np.ones(max(1, min(7, len(pts))))
    green = np.convolve(green, k / len(k), "same") / np.convolve(np.ones(len(pts)), k / len(k), "same")
    square = np.zeros(len(pts), bool)
    square[squares_tree.query(p, predicate="within")[0]] = True
    k9 = np.ones(max(1, min(25, len(pts))))
    around = np.convolve(ground_net.density(pts[:, 0], pts[:, 1]), k9, "same") / np.convolve(np.ones(len(pts)), k9, "same")
    out = np.where(on_road | (left & right) | square | (around > 0.8 * DENSE), 0, 2)
    out[(green > 0.32) & ~on_road & ~square] = 1
    out[lawn & ~on_road] = 1
    for i in range(1, len(out)):                    # no patches shorter than 25 m
        if out[i] != out[i - 1] and (out[i:i + 5] != out[i]).any() and not on_road[i:i + 5].any():
            out[i] = out[i - 1]
    return out


BEDS = [("tram_paved", "asphalt", TRAM_BED), ("tram_grass", "grass", RAISED), ("ballast", "ballast", RAISED)]


def add_tracks(src, osm, roads, ndvi):
    streets = [b for b in roads["blocks"] if b["kind"] == "street" and b["storey"] == "ground"]
    tree = shapely.STRtree(np.array([shapely.linestrings(b["p"]) for b in streets], dtype=object))
    half = np.array([float(np.median(np.minimum(b["kL"], b["kR"]))) for b in streets])
    lawns = shapely.STRtree(np.array([g for _, g, t in osm["area"] if t.get("landuse") in ("grass", "flowerbed")
                                      or t.get("natural") == "grassland"], dtype=object))
    squares = shapely.STRtree(np.array([g for _, g, t in osm["area"] if t.get("place") == "square"
                                        or "pedestrian" in (t.get("highway"), t.get("area:highway"))], dtype=object))
    tracks = []
    for oid, g, t in osm["rail"]:
        kind = t["railway"]
        if kind not in ("tram", "light_rail", "rail", "narrow_gauge", "funicular", "disused") \
                or t.get("tunnel", "no") == "yes" or number(t.get("layer", "0").split(";")[0], 0) < 0:
            continue
        if kind == "disused" and t.get("gauge") is None and t.get("disused:railway") not in ("rail", "tram"):
            continue
        deck = ground_net.rail_on_deck(t) and oid not in roads["level"]
        c = round_corners(shapely.get_coordinates(g), 0.12)
        p, _ = ground_net.densify(c, 5.0)
        in_street = kind in ("tram", "light_rail") or t.get("embedded_rails") or t.get("embedded")
        bed = tram_class(p, tree, half, lawns, squares, ndvi) if in_street else np.full(len(p), 2)
        if kind == "light_rail":
            bed[bed == 1] = 2                      # the HEV runs on ballast
        if t.get("service") == "yard" and kind == "tram":
            bed[:] = np.where(bed == 1, 1, 0)      # depots are paved
        tracks.append({"id": oid, "tags": t, "kind": kind, "p": p, "bed": bed, "deck": deck})
        if deck:
            continue
        n = ground_net.tangents(p)
        n = np.column_stack((-n[:, 1], n[:, 0]))
        w = TRAM_HALF if kind in ("tram", "light_rail") else 1.3 if t.get("gauge") == "760" else 1.9
        for code, (cls, surf, lift) in enumerate(BEDS):
            m = bed == code
            if not m.any():
                continue
            on = m | np.concatenate((m[1:], [False]))  # a class reaches to the next point
            g1 = strip(p, n, np.where(on, -w, np.nan), np.where(on, w, np.nan))
            src.add(g1, cls, surf, lift, P_BED + (0.3 if code == 0 else 0), "bed", oid)
    return tracks


def add_areas(src, osm):
    zones = []
    parks = shapely.STRtree(np.array([g for _, g, t in osm["area"] if t.get("leisure") == "park"], dtype=object))
    for oid, g, t in osm["area"]:
        s = area_source(t, g.area)
        if s is None:
            continue
        if t.get("landuse") == "construction" and len(parks.query(shapely.point_on_surface(g), predicate="within")):
            continue                         # a park under repair is shown as a park
        if s[0] == "zone":
            zones.append((s[1], g))
        else:
            src.add(g, *s, "area", oid)
    return zones


def add_platform_lines(src, osm):
    for oid, g, t in osm["highway"] + osm["rail"]:
        if t.get("highway") != "platform" and t.get("railway") != "platform":
            continue
        if t.get("tunnel", "no") != "no" or number(t.get("layer", "0").split(";")[0], 0) < 0 or t.get("bridge"):
            continue
        s = area_source({**t, "public_transport": "platform"}, 50)
        if s:
            w = number(t.get("width")) or 2.4
            src.add(shapely.buffer(g, w / 2, cap_style="flat"), *s, "area", oid)


HOVER = 0.5             # parts of a house that begin higher than this leave the ground free
GROUND_KIND = {"house": "house", "garage": "house", "apartments": "flats", "office": "industry", "retail": "industry",
               "industrial": "industry", "hotel": "industry", "transport": "industry", "public": "public",
               "church": "public", "sport": "public"}


def houses_of():
    """Footprints of the houses that will be drawn (BUILD/buildings.pkl), with a rough type for the ground around them.

    The same polygons as in the buildings step are used, so walls and pavement meet without a gap.
    """
    with open(BUILD / "buildings.pkl", "rb") as f:
        houses = pickle.load(f)
    out = []
    for b in houses:
        if b["min_h"] >= HOVER:
            continue
        g = b["poly"]
        small = g.area < 230 and b["levels"] <= 3
        kind = GROUND_KIND.get(b["use"], "house" if small else "flats")
        out.append((b["id"], g, "house" if kind == "flats" and small else kind))
    return out


def build():
    osm = ground_osm.load("highway", "rail", "area")
    roads = ground_roads.load()
    ndvi = ground_green.load()
    greens = np.array([g for _, g, t in osm["area"] if any(t.get(k) == v for k, v in GREEN if v != "park")
                       or t.get("leisure") in ("playground", "pitch")], dtype=object)
    src = Sources()
    add_streets(src, roads, greens)
    add_walks(src, roads)
    add_paths(src, roads)
    tracks = add_tracks(src, osm, roads, ndvi)
    zones = add_areas(src, osm)
    add_platform_lines(src, osm)
    del osm, roads                                               # more than a gigabyte that is not needed any more
    houses = houses_of()
    g = shapely.make_valid(np.array(src.g, dtype=object))
    print(f"{len(g)} source polygons, {len(houses)} houses, {len(zones)} zones, {len(tracks)} tracks")
    table = {"cls": np.array(src.cls, np.uint8), "surf": np.array(src.surf, object), "lift": np.array(src.lift, float),
             "prio": np.array(src.prio, float), "use": np.array(src.use, object), "ref": np.array(src.ref, object)}
    with open(CACHE / "tracks.pkl", "wb") as f:
        pickle.dump(tracks, f, protocol=5)
    split(g, table, houses, zones)


def split(g, table, houses, zones):
    SRC.mkdir(exist_ok=True)
    tree = shapely.STRtree(g)
    hg = np.array([h[1] for h in houses], dtype=object)
    htree = shapely.STRtree(hg)
    zg = shapely.make_valid(np.array([z[1] for z in zones], dtype=object))
    ztree = shapely.STRtree(zg)
    for rx, rn in regions():
        box = shapely.box(rx * REGION - PAD, rn * REGION - PAD, (rx + 1) * REGION + PAD, (rn + 1) * REGION + PAD)
        i = np.sort(tree.query(box, predicate="intersects"))
        h = np.sort(htree.query(box, predicate="intersects"))
        z = np.sort(ztree.query(box, predicate="intersects"))
        out = {"g": g[i], **{k: v[i] for k, v in table.items()},
               "house": hg[h], "house_id": [houses[k][0] for k in h], "house_kind": [houses[k][2] for k in h],
               "zone": [(zones[k][0], zg[k]) for k in z]}
        write(SRC / f"{rx}_{rn}.pkl", out)


def write(path, data):
    """Leave the file alone when nothing changed, and never leave half a file."""
    data = pickle.dumps(data, protocol=5)
    if not path.exists() or path.read_bytes() != data:
        half = path.with_suffix(".half")
        half.write_bytes(data)
        half.rename(path)


def load_region(rx, rn):
    with open(SRC / f"{rx}_{rn}.pkl", "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    sys.setrecursionlimit(10000)
    build()
