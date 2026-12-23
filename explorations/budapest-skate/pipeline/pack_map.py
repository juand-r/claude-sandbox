"""The town map of the interface, from OpenStreetMap (sources: docs/sources/map.md).

    python pack_map.py [--again]      writes web/data/map/streets.bin and web/data/map/map.bin
    DATA_DIR=... python pack_map.py   writes to another folder (as in tools/serve.mjs)

streets.bin   the street network with its names, water and green: for the small map in the corner, the signs that appear when one
              enters a street, the search, and the snapping of a chosen place to the nearest street.  Loaded soon after the start.
map.bin       everything else on the large map: house blocks, lines in the water, hachures, railways, districts, places.
              Loaded when the large map is opened for the first time.

The look is that of an engraved town map: filled house blocks, lines along the shores, hachures on the hills.  So this script
prepares shapes and leaves colours and widths to web/src/ui/map_draw.js.

Coordinates in the files are those of the game: x metres east, z metres south.  A line is its first point and then steps of one
signed byte in the unit of its layer; long steps are cut into pieces.  The reader is web/src/ui/map_data.js.
"""
import os
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import osmium
import shapely
from scipy import ndimage
from shapely.ops import polylabel

import container
from common import BUILD, CORE_DISTRICTS, DATA, OSM, core, districts, geom_to_local, to_lonlat

OUT = Path(os.environ.get("DATA_DIR", DATA)) / "map"
CACHE = BUILD / "map_cache"
MARGIN = 2500.0  # metres around the core in which rivers, woods and main roads go on, so that the map does not end with a cut

# ---- what the map shows ----
# class of a street: 0 motorway, 1 main road, 2 secondary, 3 collector, 4 street, 5 for walkers, 6 path, 7 stairs
CLASS = {"motorway": 0, "trunk": 0, "primary": 1, "secondary": 2, "tertiary": 3, "residential": 4, "unclassified": 4, "living_street": 4,
         "pedestrian": 5, "footway": 6, "path": 6, "track": 6, "cycleway": 6, "bridleway": 6, "steps": 7, "service": 6}
BRIDGE, TUNNEL = 16, 32

WOOD = {("landuse", "forest"), ("natural", "wood"), ("natural", "scrub")}
PARK = {("leisure", "park"), ("leisure", "garden"), ("leisure", "golf_course"), ("landuse", "grass"), ("landuse", "meadow"), ("landuse", "village_green"),
        ("landuse", "recreation_ground"), ("landuse", "orchard"), ("landuse", "vineyard"), ("natural", "grassland"), ("natural", "heath"), ("landuse", "farmland"), ("landuse", "allotments")}
GRAVE = {("landuse", "cemetery"), ("amenity", "grave_yard")}
WATER = {("natural", "water"), ("waterway", "riverbank"), ("landuse", "basin"), ("landuse", "reservoir")}
TOWN = {("landuse", v) for v in ("residential", "commercial", "retail", "industrial", "education", "religious", "construction", "brownfield", "garages", "military", "institutional")} | {
        ("amenity", v) for v in ("school", "university", "hospital", "kindergarten", "college")}

# Streets whose sign appears when one skates into them.  Every name must exist in the data.
KNOWN = """Andrássy út|Váci utca|Rákóczi út|Szent István körút|Teréz körút|Erzsébet körút|József körút|Ferenc körút|Károly körút|Múzeum körút|Vámház körút|
Bajcsy-Zsilinszky út|Váci út|Üllői út|Dózsa György út|Krisztina körút|Margit körút|Alkotás utca|Attila út|Fő utca|Bem rakpart|Clark Ádám tér|Hunyadi János út|
Szent György tér|Dísz tér|Tárnok utca|Úri utca|Fortuna utca|Szentháromság tér|Tóth Árpád sétány|Lovas út|Kossuth Lajos tér|Szabadság tér|Deák Ferenc tér|Erzsébet tér|
Vörösmarty tér|Széchenyi István tér|Szent István tér|Zrínyi utca|Október 6. utca|Ferenciek tere|Március 15. tér|Belgrád rakpart|Id. Antall József rakpart|Szent Gellért rakpart|
Szent Gellért tér|Fővám tér|Kálvin tér|Ráday utca|Blaha Lujza tér|Baross tér|Kerepesi út|Thököly út|Hungária körút|Könyves Kálmán körút|Róbert Károly körút|Hősök tere|
Kós Károly sétány|Olof Palme sétány|Ajtósi Dürer sor|Stefánia út|Városligeti fasor|Király utca|Dob utca|Kazinczy utca|Dohány utca|Wesselényi utca|Nagymező utca|Oktogon|
Kodály körönd|Nyugati tér|Pozsonyi út|Újpesti rakpart|Jászai Mari tér|Móricz Zsigmond körtér|Bartók Béla út|Fehérvári út|Villányi út|Budaörsi út|Hegyalja út|
Citadella sétány|Kelenhegyi út|Budakeszi út|Szilágyi Erzsébet fasor|Széll Kálmán tér|Pasaréti út|Hűvösvölgyi út|Bécsi út|Szentendrei út|Szépvölgyi út|Flórián tér|Fő tér|
Lajos utca|Árpád fejedelem útja|Zugligeti út|Soroksári út|Mester utca|Haller utca|Orczy út|Kőbányai út|Jászberényi út|Kőrösi Csoma Sándor út|Örs vezér tere|
Nagy Lajos király útja|Bosnyák tér|Mexikói út|Erzsébet királyné útja|Falk Miksa utca|Dunakorzó|Batthyány tér|Donáti utca|Naphegy utca|Mikszáth Kálmán tér|Bródy Sándor utca|
Rákóczi tér|Liszt Ferenc tér|Istenhegyi út|Eötvös út|Németvölgyi út|Törökvész út|Egry József utca|Műegyetem rakpart|Goldmann György tér|Régi posta utca|
Széchenyi rakpart|Carl Lutz rakpart|Lehel tér|Kolosy tér|Kárpát utca|Kelenföldi út|Albertirsai út|Hermina út""".replace("\n", "").split("|")

# Places with a rank: 1 is written on the map of the whole city, 2 on the map of a district.  Everything else has rank 3.
RANK = {1: """Országház|Budavári Palota|Szent István-bazilika|Hősök tere|Margit-sziget|Gellért-hegy|Városliget|Óbudai-sziget|Keleti pályaudvar|Nyugati pályaudvar|Népliget|Normafa|
Aquincumi Múzeum|Széchenyi lánchíd|Árpád híd|Rákóczi híd|Puskás Aréna|Hármashatár-hegy|Erzsébet-kilátó|Fiumei úti sírkert|Margit híd""",
        2: """Mátyás-templom|Halászbástya|Citadella|Magyar Állami Operaház|Széchenyi Gyógyfürdő és Uszoda|Vajdahunyad vára|Déli pályaudvar|Szent Gellért Gyógyfürdő és Uszoda|Központi Vásárcsarnok|
Dohány utcai zsinagóga|Magyar Nemzeti Múzeum|Iparművészeti Múzeum|Szépművészeti múzeum|Műcsarnok|Néprajzi Múzeum|Fővárosi Állat- és Növénykert|Rudas Gyógyfürdő és Uszoda|Király fürdő|
Gül Baba türbéje|Vígszínház|Magyar Tudományos Akadémia|Gresham-palota|Művészetek Palotája|Nemzeti Színház|Groupama Aréna|Farkasréti temető|Erzsébet híd|Szabadság híd|
Petőfi híd|Budavári Sikló|Sas-hegy|Széchenyi-hegy|Margitszigeti Víztorony|Aquincumi katonai amfiteátrum|Aquincumi polgárvárosi amfiteátrum|New York-palota|Kis-Sváb-hegy|K-híd|
Rózsadomb|Kelenföld|Lágymányos|Újlipótváros|Pasarét|Krisztinaváros|Víziváros|Békásmegyer|Óbuda|Újpesti vasúti híd|Szabadság-szobor|Libegő|Zeneakadémia""",
        }
RANK = {n.strip(): r for r, s in RANK.items() for n in s.replace("\n", "").split("|")}
CALLED = {"Budavári Nagyboldogasszony-templom": "Mátyás-templom"}  # what everybody says instead of the official name

# Kinds of places, in the order of their codes; web/src/ui/map_data.js uses the same order.
KINDS = ["sight", "museum", "bath", "station", "bridge", "hill", "island", "park", "church", "stage", "sport", "square", "quarter", "market", "school", "view"]


def kind_of(t):
    """Code of a place from its tags, or None for things that a visitor does not look for."""
    g = t.get
    if g("man_made") == "bridge":
        return "bridge"
    if g("place") in ("island", "islet"):
        return "island"
    if g("natural") in ("peak", "hill"):
        return "hill"
    if g("place") == "square":
        return "square"
    if g("place") in ("suburb", "neighbourhood", "quarter", "locality"):
        return "quarter"
    if g("amenity") == "public_bath" or "bath:type" in t or g("leisure") == "water_park" or "Gyógyfürdő" in t["name"]:
        return "bath"
    if g("railway") in ("station", "halt") or g("building") == "train_station" or g("aerialway") == "station":
        return "station"
    if g("tourism") in ("museum", "gallery"):
        return "museum" if g("tourism") == "museum" else None
    if g("tourism") == "viewpoint" or "kilátó" in t["name"]:
        return "view"
    if g("amenity") in ("theatre", "arts_centre", "concert_hall") or g("building") == "opera_house":
        return "stage"
    if g("amenity") == "marketplace" or g("shop") == "mall":
        return "market"
    if g("leisure") in ("stadium", "ice_rink") or g("building") == "stadium":
        return "sport"
    if g("amenity") == "place_of_worship" and g("building", "yes") != "no" and "building" in t:
        return "church"
    if g("landuse") == "cemetery" or g("leisure") in ("park", "nature_reserve"):
        return "park"
    if g("amenity") == "university" and "building" not in t:
        return "school"
    if g("tourism") in ("attraction", "zoo", "aquarium", "theme_park") or g("historic") in ("castle", "monument", "fort", "ruins", "city_gate", "monastery", "aqueduct"):
        return "sight"
    return None


# ---- reading ----
KEYS = ("highway", "railway", "building", "building:part", "natural", "water", "waterway", "landuse", "leisure", "place", "tourism", "historic", "amenity", "man_made", "aerialway", "shop")
KEEP = {*KEYS, "name", "name:en", "alt_name", "short_name", "loc_name", "bridge", "tunnel", "service", "usage", "wikidata", "wikipedia", "area", "layer", "bath:type"}


def window():
    e0, n0, e1, n1 = core().bounds
    return shapely.box(e0 - MARGIN, n0 - MARGIN, e1 + MARGIN, n1 + MARGIN)


def read():
    """One pass over the extract: {'node' 'way' 'area': [(geometry in metres east and north, tags)]}."""
    f = CACHE / "osm.pkl"
    if f.exists() and f.stat().st_mtime > OSM.stat().st_mtime and "--again" not in sys.argv:
        return pickle.loads(f.read_bytes())
    win = window()
    e0, n0, e1, n1 = win.bounds
    lon, lat = to_lonlat(np.array([e0, e1, e0, e1]), np.array([n0, n0, n1, n1]))
    box = lon.min(), lon.max(), lat.min(), lat.max()
    wkb, raw, broken = osmium.geom.WKBFactory(), {k: ([], []) for k in ("node", "way", "area")}, 0
    for o in osmium.FileProcessor(str(OSM)).with_areas():
        t = {k: v for k, v in o.tags if k in KEEP}
        if not any(k in t for k in KEYS):
            continue
        if o.is_node():
            if "name" not in t or not (box[0] < o.location.lon < box[1] and box[2] < o.location.lat < box[3]):
                continue
            where, g = "node", wkb.create_point(o)
        elif o.is_way():
            if len(o.nodes) < 2 or not ("highway" in t or "railway" in t or "aerialway" in t):
                continue
            where, g = "way", wkb.create_linestring(o)
        elif o.is_area():
            try:
                where, g = "area", wkb.create_multipolygon(o)
            except RuntimeError:
                broken += 1
                continue
        else:
            continue
        raw[where][0].append(bytes.fromhex(g))
        raw[where][1].append(t)
    out = {}
    for k, (g, t) in raw.items():
        g = geom_to_local(shapely.from_wkb(g))
        out[k] = [(g[i], t[i]) for i in np.flatnonzero(shapely.intersects(win, g))]
    print("read", {k: len(v) for k, v in out.items()}, "areas that could not be built:", broken)
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_bytes(pickle.dumps(out, protocol=5))
    return out


# ---- lines as bytes ----
def steps(xy, unit):
    """Points (east, north) in metres -> first point (x, z) in metres and steps [k, 2] of one byte each in `unit`."""
    p = np.round(np.c_[xy[:, 0], -xy[:, 1]] / unit).astype(np.int64)
    d = np.diff(p, axis=0)
    d = d[np.any(d != 0, axis=1)]
    k = np.maximum(1, np.ceil(np.abs(d).max(1, initial=0) / 127).astype(int)) if len(d) else np.zeros(0, int)
    if np.any(k > 1):  # cut long steps so that the pieces add up exactly
        at = np.repeat(np.arange(len(d)), k)
        i = np.arange(len(at)) - np.repeat(np.r_[0, np.cumsum(k)[:-1]], k)
        f = lambda j: np.round(d[at] * (j / k[at])[:, None]).astype(np.int64)
        d = f(i + 1) - f(i)
    return p[0] * unit, d


def pack(prefix, lines, unit):
    """Named arrays of a layer: <prefix>n steps per line, <prefix>p first points, <prefix>x and <prefix>z steps."""
    first, step = zip(*(steps(np.asarray(l), unit) for l in lines)) if lines else ((), ())
    n = np.array([len(s) for s in step], np.int64)
    if n.max(initial=0) > 65535 or np.abs(np.array(first)).max(initial=0) > 32767:
        raise ValueError(f"{prefix}: out of range")
    s = np.concatenate(step).astype(np.int8) if lines else np.zeros((0, 2), np.int8)
    return {f"{prefix}n": n.astype(np.uint16), f"{prefix}p": (np.array(first, np.int16).reshape(-1, 2), "delta"), f"{prefix}x": s[:, 0], f"{prefix}z": s[:, 1]}


def rings(geometry, least=0.0):
    """Outer and inner rings of all polygons; the map fills them with the even-odd rule, so holes need no mark."""
    out = []
    for p in polygons(geometry):
        if p.area < least:
            continue
        out.append(shapely.get_coordinates(p.exterior))
        out += [shapely.get_coordinates(r) for r in p.interiors if shapely.Polygon(r).area >= least / 2]
    return out


def polygons(g):
    return [p for p in shapely.get_parts(shapely.get_parts(np.atleast_1d(g))) if p.geom_type == "Polygon" and not p.is_empty]


def lines_of(g):
    return [l for l in shapely.get_parts(shapely.get_parts(np.atleast_1d(g))) if l.geom_type in ("LineString", "LinearRing") and not l.is_empty]


def in_order(lines):
    """Neighbours follow each other (along a Hilbert-like zigzag of 1 km cells), so that first points compress well and tiles are compact."""
    c = np.array([np.asarray(l)[0] for l in lines])
    cell = np.floor(c / 1024).astype(int)
    row = cell[:, 1]
    return sorted(range(len(lines)), key=lambda i: (row[i], cell[i, 0] * (1 if row[i] % 2 == 0 else -1), c[i, 0]))


# ---- streets ----
def streets(osm, home, near, green):
    """Merged lines with class and name, and the list of named streets."""
    by = defaultdict(list)
    for g, t in osm["way"]:
        c = CLASS.get(t.get("highway", "").replace("_link", ""))
        if c is None or not near.intersects(g):
            continue
        name = t.get("name")
        if t["highway"].endswith("_link"):
            name = None
        if c == 6 and not name and (t["highway"] == "service" or g.length < 60 or not green.intersects(g.interpolate(0.5, normalized=True))):
            continue
        if c == 7 and not name and g.length < 25:
            continue
        flag = (BRIDGE if t.get("bridge", "no") != "no" else 0) | (TUNNEL if t.get("tunnel", "no") != "no" else 0)
        if not home.intersects(g) and (c > 2 or c == 6):  # beyond the border only main roads
            continue
        by[(name, c | flag)].append(g)
    for g, t in osm["area"]:  # a square is an area: its outline stands for it
        if "name" in t and (t.get("place") == "square" or t.get("highway") == "pedestrian") and home.intersects(g):
            by[(t["name"], 5)] += [p.exterior for p in polygons(g)]
    lines = []
    for (name, c), gs in by.items():
        for l in lines_of(shapely.simplify(shapely.line_merge(shapely.union_all(gs)), 1.4 if c & 15 < 6 else 3.0)):
            if l.length > (12 if name else 30):
                lines.append([name, c, l])

    # one name can stand for several streets: pieces more than 300 m apart are different ones
    named = defaultdict(list)
    for i, (name, c, l) in enumerate(lines):
        if name and home.intersects(l):
            named[name].append(i)
    entries, of_line = [], np.zeros(len(lines), int)
    core_d = [(n.split()[0].rstrip("."), g) for n, g in districts() if n.split()[0] in CORE_DISTRICTS]
    core_d.sort(key=lambda d: ROMAN.index(d[0]))
    for name, idx in named.items():
        gs = np.array([lines[i][2] for i in idx])
        groups = polygons(shapely.union_all(shapely.buffer(gs, 150, quad_segs=2)))
        for area in groups:
            mine = [i for i, g in zip(idx, gs) if area.intersects(g)]
            total = sum(lines[i][2].length for i in mine)
            if total < 25:
                continue
            best = max(mine, key=lambda i: lines[i][2].length * (0.2 if lines[i][1] & TUNNEL else 1) * (0.5 if lines[i][1] & BRIDGE else 1))
            l = lines[best][2]
            p, q = l.interpolate(l.length / 2), l.interpolate(min(l.length, l.length / 2 + 12))
            whole = shapely.union_all([lines[i][2] for i in mine])
            mask = sum(1 << k for k, (_, g) in enumerate(core_d) if g.intersection(whole).length > 15)
            if not mask:
                continue
            for i in mine:
                of_line[i] = len(entries) + 1
            entries.append(dict(name=name, x=p.x, z=-p.y, yaw=np.arctan2(q.x - p.x, q.y - p.y), mask=mask, length=total))
    missing = [n for n in KNOWN if n not in named]
    if missing:
        raise ValueError(f"well-known streets that are not in the data: {missing}")
    # in alphabetical order: names then compress better, and the search shows equal matches in a sensible order
    order = sorted(range(len(entries)), key=lambda i: entries[i]["name"])
    new = np.zeros(len(entries) + 1, int)
    new[np.array(order) + 1] = np.arange(1, len(entries) + 1)
    entries = [entries[i] for i in order]
    keep = in_order([shapely.get_coordinates(l) for _, _, l in lines])
    xy = [shapely.get_coordinates(lines[i][2]) for i in keep]
    arrays = pack("l", xy, 1)
    arrays |= {"lc": np.array([lines[i][1] for i in keep], np.uint8), "ls": np.array([new[of_line[i]] for i in keep], np.uint16),
               "sp": np.array([[round(e["x"]), round(e["z"])] for e in entries], np.int16), "sa": np.array([round(e["yaw"] / (2 * np.pi) * 256) % 256 for e in entries], np.uint8),
               "sd": np.array([e["mask"] for e in entries], np.uint16), "sl": np.array([min(65535, round(e["length"])) for e in entries], np.uint16),
               "sk": np.array([e["name"] in KNOWN for e in entries], np.uint8)}
    print(f"streets: {len(entries)} names, {len(xy)} lines, {sum(map(len, xy))} points, {sum(l.length for _, _, l in lines) / 1000:.0f} km, by class {np.bincount(arrays['lc'] & 15)}")
    return {"names": "\n".join(e["name"] for e in entries), "classes": list(dict.fromkeys(CLASS)), "source": "© OpenStreetMap contributors, ODbL"}, arrays


ROMAN = ["I", "II", "III", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV"]


# ---- areas ----
def areas(osm, tags, shape, least):
    g = [g for g, t in osm["area"] if any(t.get(k) == v for k, v in tags) and g.area >= least * 0.3]
    return shapely.intersection(shapely.union_all(shapely.make_valid(np.array(g, dtype=object))), shape)


def blocks(osm, home):
    """House blocks: footprints joined where less than 16 m apart, cut by the streets, courtyards filled.  Takes some minutes, so it is kept."""
    kept = CACHE / "blocks.pkl"
    if kept.exists() and kept.stat().st_mtime > (CACHE / "osm.pkl").stat().st_mtime:
        return pickle.loads(kept.read_bytes())
    feet = [g for g, t in osm["area"] if ("building" in t or "building:part" in t) and g.area > 25]
    feet = shapely.make_valid(np.array(feet, dtype=object))
    feet = feet[shapely.intersects(home, feet)]
    cut = [g.buffer({0: 9, 1: 8, 2: 7, 3: 6}.get(CLASS[t["highway"]], 4.5), cap_style="flat") for g, t in osm["way"]
           if CLASS.get(t.get("highway"), 9) < 6 and t.get("tunnel", "no") == "no"]
    tree, roads, out, size = shapely.STRtree(feet), shapely.STRtree(cut), [], 1024.0
    c = shapely.centroid(feet)
    cell = np.floor(shapely.get_coordinates(c) / size).astype(int)
    for i, j in sorted(set(map(tuple, cell))):
        box = shapely.box(i * size, j * size, (i + 1) * size, (j + 1) * size)
        near = feet[tree.query(box.buffer(30))]
        joined = shapely.union_all(shapely.buffer(near, 8, join_style="mitre", mitre_limit=2)).buffer(-8.5, join_style="mitre", mitre_limit=2)
        joined = shapely.difference(joined, shapely.union_all(np.array(cut, dtype=object)[roads.query(box.buffer(30))]))
        for p in polygons(shapely.intersection(joined, box)):
            out.append(p)
    # the cells cut through blocks: join them again along the cuts
    whole = shapely.union_all(np.array(out, dtype=object), grid_size=0.05)
    whole = whole.buffer(0.3, join_style="mitre").buffer(-0.3, join_style="mitre")
    full = [shapely.Polygon(p.exterior, [r for r in p.interiors if shapely.Polygon(r).area > 1800]) for p in polygons(whole)]
    clean = [p.buffer(1.5, join_style="mitre").buffer(-3, join_style="mitre").buffer(1.5, join_style="mitre") for p in full]  # without spikes
    out = np.array([s for s in shapely.simplify(np.array(clean, dtype=object), 1.6) if not s.is_empty], dtype=object)
    kept.write_bytes(pickle.dumps(out, protocol=5))
    return out


# ---- hills ----
def hachures(home):
    """Strokes that run downhill from one height line to the next, closer and heavier where it is steep.  hp and hd: foot and way, hs: 0 gentle .. 2 steep."""
    from skimage.measure import find_contours

    step, cell, e0, n0 = 13.0, 16.0, -11264.0, -10240.0  # metres; the terrain has 8 m cells (docs/CONTRACT.md), every second one is enough
    with np.load(BUILD / "terrain.npz") as z:
        h = ndimage.gaussian_filter(z["h"], 4.0)[::2, ::2]
    gy, gx = np.gradient(h, cell)
    at = lambda a, p: ndimage.map_coordinates(a, [(p[:, 1] - n0) / cell, (p[:, 0] - e0) / cell], order=1, mode="nearest")
    area, out = home.buffer(1200), []
    for level in np.arange(118, 530, step):
        for c in find_contours(h, level):
            p = np.c_[e0 + c[:, 1] * cell, n0 + c[:, 0] * cell]
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
            if d[-1] < 160:
                continue
            u = np.arange(0, d[-1], 9.0)
            q = np.c_[np.interp(u, d, p[:, 0]), np.interp(u, d, p[:, 1])]
            slope = np.hypot(at(gx, q), at(gy, q))
            take, last = [], -1e9  # 40 m apart on gentle slopes, 19 m on steep ones
            for i in range(len(u)):
                if slope[i] > 0.075 and u[i] - last > np.interp(slope[i], [0.08, 0.4], [40, 19]):
                    take.append(i)
                    last = u[i]
            if not take:
                continue
            a = q[take]
            b, live = a.copy(), np.ones(len(a), bool)
            for _ in range(9):
                g = np.c_[at(gx, b), at(gy, b)]
                s = np.hypot(*g.T)
                live &= (s > 0.05) & (at(h, b) > level - step * 0.86)
                b = b - np.where(live, 12.0 / np.maximum(s, 1e-6), 0)[:, None] * g
            lead = 0.10 * (b - a)
            for s, x, y in zip(slope[take], a + lead, b):
                if np.hypot(*(y - x)) > 14:
                    out.append((x[0], -x[1], y[0] - x[0], x[1] - y[1], s))
    v = np.array(out)
    v = v[shapely.intersects_xy(area, v[:, 0], -v[:, 1])]
    print(f"hachures: {len(v)}")
    return {"hp": (np.round(v[:, :2]).astype(np.int16), "delta"), "hd": np.clip(np.round(v[:, 2:4]), -127, 127).astype(np.int8).T.copy(), "hs": np.digitize(v[:, 4], [0.15, 0.28]).astype(np.uint8)}


# ---- names ----
def places(osm, home):
    """Everything with a name that a visitor looks for: [name, other names, kind, rank, x, z, reach]."""
    found = {}
    for where in ("area", "node", "way"):
        for g, t in osm[where]:
            if "name" not in t or (where == "way" and "aerialway" not in t):
                continue
            t = {**t, "name": CALLED[t["name"]], "alt_name": t["name"]} if t["name"] in CALLED else t
            k = kind_of(t) or ("sight" if t["name"] in RANK else None)
            if k is None or not home.intersects(g):
                continue
            c = g.representative_point() if where != "node" else g
            size = g.area if where == "area" else 0
            if k == "park" and size < 6000 and t["name"] not in RANK:
                continue
            other = [t[a] for a in ("name:en", "short_name", "loc_name", "alt_name") if a in t]
            also = list(dict.fromkeys(x.strip() for o in other for x in o.split(";") if x.strip() and x.strip() != t["name"]))
            key = t["name"]
            twin = next((p for p in found.get(key, []) if abs(p["x"] - c.x) + abs(p["z"] + c.y) < 700), None)
            famous = "wikipedia" in t or "wikidata" in t
            if twin:
                twin["also"] = list(dict.fromkeys(twin["also"] + also))
                twin["famous"] |= famous
                if size > twin["size"]:
                    twin.update(x=c.x, z=-c.y, size=size, kind=k if twin["kind"] in ("square", "quarter", "park") and k not in ("quarter",) else twin["kind"])
                continue
            found.setdefault(key, []).append(dict(name=key, also=also, kind=k, x=c.x, z=-c.y, size=size, famous=famous))
    out = [p for ps in found.values() for p in ps]
    missing = [n for n in RANK if n not in found]
    if missing:
        raise ValueError(f"places with a rank that are not in the data: {missing}")
    for p in out:
        best = max(found[p["name"]], key=lambda q: q["size"] + 1e6 * q["famous"])
        p["rank"] = RANK.get(p["name"], 3) if p is best else 3
        if p["rank"] == 3 and not p["famous"] and p["kind"] not in ("bridge", "hill", "island", "station", "bath", "quarter", "square"):
            p["rank"] = 4  # found by the search, written only on the closest map
    out.sort(key=lambda p: (p["rank"], -p["size"], p["name"]))
    print("places:", len(out), {k: sum(p["kind"] == k for p in out) for k in KINDS}, "ranks", np.bincount([p["rank"] for p in out]))
    return out


# ---- everything together ----
def main():
    osm, home = read(), core()
    near = shapely.intersection(window(), home.buffer(MARGIN))
    for g in (home, near):
        shapely.prepare(g)
    water = areas(osm, WATER, window(), 1500)
    green = {"w": areas(osm, WOOD, near, 6000), "g": areas(osm, PARK, near, 2500), "y": areas(osm, GRAVE, near, 2500)}
    walkers = shapely.union_all([green["w"], green["g"], green["y"]])
    shapely.prepare(walkers)
    OUT.mkdir(parents=True, exist_ok=True)
    meta, arrays = streets(osm, home, near, walkers)

    smooth = lambda g, d: shapely.simplify(g.buffer(d, quad_segs=2).buffer(-2 * d, quad_segs=2).buffer(d, quad_segs=2), d * 0.8)
    town = smooth(areas(osm, TOWN, home, 3000).buffer(6), 9)
    house = blocks(osm, home)
    house = house[shapely.area(house) > 420]
    river = smooth(water, 2.5)
    big = shapely.union_all([p for p in polygons(river) if p.area > 60000])
    lining = []
    for d in (8, 19, 33, 50, 71, 97):
        lining += lines_of(shapely.simplify(big.buffer(-d, quad_segs=3).boundary, 1.5 + d / 14))
    rail = [g for g, t in osm["way"] if t.get("railway") in ("rail", "light_rail", "narrow_gauge") and "service" not in t and t.get("tunnel", "no") == "no" and near.intersects(g)]
    tram = [g for g, t in osm["way"] if t.get("railway") == "tram" and "service" not in t and home.intersects(g)]
    layers, units = {}, {}

    def add(name, coords, unit, to=layers):
        coords = [c for c in coords if len(c) > 1]
        to.update(pack(name, [coords[i] for i in in_order(coords)], unit))
        units[name] = unit
        print(f"{name}: {len(coords)} lines, {sum(map(len, coords))} points")

    add("r", rings(river, 1500), 1, arrays)
    add("w", rings(smooth(green["w"], 5), 6000), 2, arrays)
    add("g", rings(smooth(shapely.difference(green["g"], green["w"]), 3), 2500), 2, arrays)
    add("y", rings(smooth(green["y"], 3), 2500), 2, arrays)
    print("streets.bin", container.write(OUT / "streets.bin", meta | {"units": dict(units)}, arrays))
    units.clear()
    add("t", rings(town, 6000), 2)
    add("b", [shapely.get_coordinates(r) for p in polygons(house) for r in (p.exterior, *p.interiors)], 1)
    add("s", [shapely.get_coordinates(l) for l in lining], 2)
    add("k", [shapely.get_coordinates(l) for l in lines_of(shapely.simplify(shapely.line_merge(shapely.union_all(rail)), 2.5)) if l.length > 60], 2)
    add("m", [shapely.get_coordinates(l) for l in lines_of(shapely.simplify(shapely.line_merge(shapely.union_all(tram)), 2.0)) if l.length > 40], 2)
    layers.update(hachures(home))

    d = sorted(((n.split()[0].rstrip("."), g) for n, g in districts() if n.split()[0] in CORE_DISTRICTS), key=lambda x: ROMAN.index(x[0]))
    flat = shapely.coverage_simplify(np.array([g for _, g in d], dtype=object), 5.0)
    outer = [max(polygons(g), key=lambda p: p.area) for g in flat]
    layers.update(pack("d", [shapely.get_coordinates(p.exterior) for p in outer], 1))  # in the order of ROMAN
    units["d"] = 1
    spot = [polylabel(p, 20) for p in outer]

    ps = places(osm, home)
    layers |= {"pp": np.array([[round(p["x"]), round(p["z"])] for p in ps], np.int16), "pk": np.array([KINDS.index(p["kind"]) for p in ps], np.uint8), "pr": np.array([p["rank"] for p in ps], np.uint8)}
    meta = {"districts": [{"roman": r, "x": round(q.x), "z": round(-q.y)} for (r, _), q in zip(d, spot)], "kinds": KINDS,
            "places": "\n".join(p["name"] for p in ps), "also": "\n".join(";".join(p["also"]) for p in ps), "units": units,
            "source": "© OpenStreetMap contributors, ODbL"}
    size = container.write(OUT / "map.bin", meta, layers)
    print("map.bin", size, "together", sum(f.stat().st_size for f in OUT.glob("*.bin")))


if __name__ == "__main__":
    main()
