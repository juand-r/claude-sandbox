"""Addresses, street name plates, named streets, place names for the map and the entrances of the underground.

Result: BUILD/objects_cache/names.pkl with
  address     house numbers, on the wall that looks out on the named street
  nameplate   street name plates at the corners: on walls, on lamp posts, or on posts of their own
  street_name one entry for each named street: its lines, class and length
  place_name  districts, quarters, squares, hills, bridges, islands, parks, stations and sights with an importance
  metro_door  stairs and lifts of the underground
"""
import collections
import pickle
import sys
import time

import numpy as np
import shapely
from scipy.spatial import cKDTree

import common as C
import objects_lamps as L
import objects_osm as O
import objects_places as P
import objects_species as S
import objects_streets as T
from objects_fronts import OTHER_STREET, Fronts
from objects_kerbs import Spread

OUT = O.CACHE / "names.pkl"

ADDRESS = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("street", "O"), ("number", "O"), ("wall", "u1"), ("building", "O"),
                    ("edge", "i4"), ("along", "f4")])
ADDRESS_REACH = 14.0        # metres from the point of the address to its house
BESIDE_DOOR = 1.4           # metres from the middle of a house door to the number plate

MOUNTS = {"wall": 0, "lamp": 1, "post": 2}
PLATE = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("name", "O"), ("district", "u1"), ("mount", "u1"), ("building", "O"),
                  ("edge", "i4"), ("along", "f4")])
CORNER_REACH = 24.0         # metres from the middle of a junction to the wall that carries the plate
CORNER_WALL = 11.0          # walls farther than this from the middle of their street stand in a garden: plates go on a post
PLATE_APART = 9.0           # metres between two plates of the same street
LAMP_REACH = 16.0
FROM_CORNER = 1.0

NAME_KINDS = ("district", "quarter", "neighbourhood", "square", "hill", "bridge", "island", "water", "stream", "station", "metro", "park", "cemetery",
              "skatepark", "sight", "museum", "theatre", "church", "bath", "stadium", "market", "mall", "university", "hospital", "castle", "tower",
              "viewpoint", "zoo", "cave")
NAME_CODE = {k: i for i, k in enumerate(NAME_KINDS)}
NAME = np.dtype([("e", "f4"), ("n", "f4"), ("radius", "f4"), ("kind", "u1"), ("importance", "u1"), ("height", "f4"), ("name", "O"), ("name_en", "O"),
                 ("osm", "O")])
SQUARE_ENDINGS = (" tér", " tere", " körönd", "oktogon", " liget", " park")
PLAIN_SKATEPARK, SKATEPARK = {"", "pool", "medium", "skate park"}, "Gördeszkapark"    # places without a name of their own
JOIN = 250.0                # metres; entries of the same name nearer than this are one place
STREET_JOIN = 120.0         # metres between parts of one street
# Names as people say them, for sights whose full name is too long for a map.
SHORT = {"Budavári Nagyboldogasszony-templom": "Mátyás-templom", "Magyar Állami Operaház": "Operaház", "Széchenyi Gyógyfürdő és Uszoda": "Széchenyi fürdő",
         "Szent Gellért Gyógyfürdő és Uszoda": "Gellért fürdő", "Rudas Gyógyfürdő és Uszoda": "Rudas fürdő", "Központi Vásárcsarnok": "Nagyvásárcsarnok",
         "Szent István-bazilika": "Szent István-bazilika", "Magyar Nemzeti Múzeum": "Nemzeti Múzeum", "Művészetek Palotája": "Müpa",
         "Szépművészeti múzeum": "Szépművészeti Múzeum", "Szent Lukács Gyógyfürdő és Uszoda": "Lukács fürdő", "Fővárosi Állat- és Növénykert": "Állatkert"}
# What everybody knows comes first on the map, whatever the tags say.
FAMOUS = {"Országház": 100, "Budavári Palota": 98, "Széchenyi lánchíd": 97, "Halászbástya": 96, "Mátyás-templom": 95, "Szent István-bazilika": 95,
          "Hősök tere": 95, "Margit-sziget": 94, "Gellért-hegy": 93, "Városliget": 92, "Vajdahunyad vára": 88, "Dohány utcai zsinagóga": 88, "Operaház": 88, "Széchenyi fürdő": 88, "Nagyvásárcsarnok": 87, "Citadella": 87, "Keleti pályaudvar": 84,
          "Budapest-Keleti": 84, "Budapest-Nyugati": 84, "Budapest-Déli": 74, "Oktogon": 84, "Erzsébet híd": 86, "Szabadság híd": 88, "Margit híd": 84,
          "Petőfi híd": 72, "Rákóczi híd": 72, "Árpád híd": 74, "Gellért fürdő": 85, "Nemzeti Múzeum": 82, "Müpa": 74, "Nemzeti Színház": 74,
          "Deák Ferenc tér": 82, "Vörösmarty tér": 82, "Blaha Lujza tér": 78, "Széll Kálmán tér": 78, "Kossuth Lajos tér": 80, "Szabadság tér": 80,
          "Széchenyi István tér": 74, "Clark Ádám tér": 78, "Móricz Zsigmond körtér": 74, "Kálvin tér": 76, "Szentháromság tér": 78, "János-hegy": 78,
          "Erzsébet-kilátó": 80, "Népliget": 72, "Óbudai-sziget": 70, "Szépművészeti Múzeum": 80, "Műcsarnok": 74, "Puskás Aréna": 78, "Állatkert": 76,
          "Terror Háza Múzeum": 72, "Aquincum": 66, "Budapesti Történeti Múzeum": 70, "Magyar Zene Háza": 74, "Néprajzi Múzeum": 74, "Tabán": 72,
          "Rudas fürdő": 78, "Lukács fürdő": 70, "Fő tér": 62, "Boráros tér": 64, "Örs vezér tere": 62}
BASE = {"district": 72, "quarter": 58, "neighbourhood": 38, "square": 34, "hill": 40, "bridge": 26, "island": 54, "water": 34, "stream": 18, "station": 46,
        "metro": 48, "park": 28, "cemetery": 40, "skatepark": 46, "sight": 38, "museum": 46, "theatre": 44, "church": 28, "bath": 52, "stadium": 46,
        "market": 38, "mall": 44, "university": 30, "hospital": 28, "castle": 50, "tower": 40, "viewpoint": 32, "zoo": 60, "cave": 26}

METRO = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("kind", "u1"), ("station", "O"), ("lines", "O"), ("exit", "O"), ("building", "u1")])
METRO_REACH = 330.0
# Stations inside the core, in the order of the lines.
METRO_LINES = {
    "M1": "Vörösmarty tér, Deák Ferenc tér, Bajcsy-Zsilinszky út, Opera, Oktogon, Vörösmarty utca, Kodály körönd, Bajza utca, Hősök tere, Széchenyi fürdő, "
          "Mexikói út",
    "M2": "Déli pályaudvar, Széll Kálmán tér, Batthyány tér, Kossuth Lajos tér, Deák Ferenc tér, Astoria, Blaha Lujza tér, Keleti pályaudvar, "
          "Puskás Ferenc Stadion, Pillangó utca, Örs vezér tere",
    "M3": "Újpest-központ, Újpest-városkapu, Gyöngyösi utca, Forgách utca, Göncz Árpád városközpont, Dózsa György út, Lehel tér, Nyugati pályaudvar, Arany János utca, Deák Ferenc tér, "
          "Ferenciek tere, Kálvin tér, Corvin-negyed, Semmelweis Klinikák, Nagyvárad tér, Népliget, Ecseri út, Pöttyös utca, Határ út, Kőbánya-Kispest",
    "M4": "Kelenföld vasútállomás, Bikás park, Újbuda-központ, Móricz Zsigmond körtér, Szent Gellért tér – Műegyetem, Fővám tér, Kálvin tér, Rákóczi tér, "
          "II. János Pál pápa tér, Keleti pályaudvar"}


def arrays(rows, dtype):
    return np.array(rows, dtype) if rows else np.zeros(0, dtype)


# ------------------------------------------------------------------ addresses

def addresses(fronts):
    rows = [(np.array([e, n]), None, t) for _, e, n, t in O.load("points") if "addr:housenumber" in t]
    rows += [(np.array(g.representative_point().coords[0]), g, t) for _, g, t in O.load("areas") if "addr:housenumber" in t and "addr:street" in t]
    xy = np.array([r[0] for r in rows])
    core = O.playable()
    ok = shapely.contains_xy(core, xy[:, 0], xy[:, 1])
    house, _ = fronts.house_at(xy, ADDRESS_REACH)
    doors = collections.defaultdict(list)
    with open(P.OUT, "rb") as f:
        for d in pickle.load(f)["door"]:
            if d["kind"] <= 1:
                doors[d["building"], int(d["edge"])].append(float(d["along"]))
    out, seen, loose = [], set(), 0
    for i in np.flatnonzero(ok):
        q, g, t = rows[i]
        street, number = t.get("addr:street", t.get("addr:place", "")), t["addr:housenumber"]
        if not street or (street, number, int(q[0] // 60), int(q[1] // 60)) in seen:
            continue
        seen.add((street, number, int(q[0] // 60), int(q[1] // 60)))
        h = house[i]
        s = fronts.wall_for(h, q, street, OTHER_STREET) if h >= 0 else -1
        if s < 0:
            loose += 1
            out.append((q[0], q[1], 0.0, street, number, 0, "", -1, 0.0))
            continue
        at, ln = fronts.on_wall(s, q, 0.5)
        near = doors.get((fronts.ids[h], int(fronts.edge[s])), ())
        for d in sorted(near, key=lambda d: abs(d - at))[:1]:
            if g is not None or abs(d - at) < 6:
                at = float(np.clip(d + (BESIDE_DOOR if d + BESIDE_DOOR < ln - 0.2 else -BESIDE_DOOR), 0.2, max(ln - 0.2, 0.2)))
        p, u = fronts.point(s, at), fronts.normal[s]
        out.append((p[0], p[1], np.arctan2(u[1], u[0]), street, number, 1, fronts.ids[h], fronts.edge[s], at))
    a = arrays(out, ADDRESS)
    named = a["wall"] == 1
    print(f"{len(a)} addresses of {int(ok.sum())}, {int(named.sum())} on walls, {loose} without a house")
    return a


# ------------------------------------------------------------------ street name plates

def named_ways():
    out = []
    for wid, p, ids, t in O.load("lines"):
        cls = T.road_class(t)
        if "name" in t and (cls in T.CAR_CLASSES and cls != "motorway" or cls == "pedestrian") and not T.is_underground(t) and not T.on_deck(t):
            out.append((wid, p, ids, t))
    return out


def district_numbers(xy):
    """Number of the district at each point (0 none)."""
    roman = {"I.": 1, "II.": 2, "III.": 3, "IV.": 4, "V.": 5, "VI.": 6, "VII.": 7, "VIII.": 8, "IX.": 9, "X.": 10, "XI.": 11, "XII.": 12, "XIII.": 13,
             "XIV.": 14, "XV.": 15, "XVI.": 16, "XVII.": 17, "XVIII.": 18, "XIX.": 19, "XX.": 20, "XXI.": 21, "XXII.": 22, "XXIII.": 23}
    out = np.zeros(len(xy), np.uint8)
    for name, g in C.districts():
        shapely.prepare(g)
        out[shapely.contains_xy(g, xy[:, 0], xy[:, 1])] = roman.get(name.split()[0], 0)
    return out


def corner_arms(ways):
    """Junctions of streets with different names: node -> (position, {name: [directions away from the node]}, half width)."""
    at, arms, half = {}, collections.defaultdict(lambda: collections.defaultdict(list)), {}
    for _, p, ids, t in ways:
        for k, node in enumerate(ids):
            at[node] = p[k]
            half[node] = max(half.get(node, 0), T.kerb_width(t) / 2 if T.road_class(t) in T.CAR_CLASSES else 2.5)
            for j in (k - 1, k + 1):
                if 0 <= j < len(ids):
                    d = p[j] - p[k]
                    ln = np.hypot(*d)
                    if ln > 0.01:
                        arms[node][t["name"]].append(d / ln)
    return {k: (at[k], v, half[k]) for k, v in arms.items() if len(v) >= 2}


def nameplates(layers, fronts, ways):
    corners = corner_arms(ways)
    seen = fronts.dist <= CORNER_WALL + 1.0
    sample = np.flatnonzero(seen)
    tree = cKDTree(fronts.xy[sample])
    names = fronts.names
    used = collections.defaultdict(lambda: Spread(PLATE_APART))
    with open(L.OUT, "rb") as f:
        lamp = pickle.load(f)
    lamp = lamp[np.isin(lamp["kind"], [L.KINDS[k] for k in ("mast", "double_mast", "pole", "candelabra")])]
    lxy = np.column_stack([lamp["e"], lamp["n"]]).astype(float)
    lamps = cKDTree(lxy)
    rows, free = [], []
    core = O.playable()
    for q, streets, half in corners.values():
        if not shapely.contains_xy(core, *q):
            continue
        near = sample[tree.query_ball_point(q, CORNER_REACH)]
        for name, arms in streets.items():
            mine = near[names[fronts.street[near]] == name] if len(near) else near
            placed = False
            for u in arms:
                left = np.array([-u[1], u[0]])
                rel = fronts.xy[mine] - q
                for side in (1, -1):
                    k = np.flatnonzero((rel @ u > 0) & (side * (rel @ left) > 0) & (np.abs(fronts.normal[mine] @ u) < 0.5))
                    if len(k) == 0:
                        continue
                    s = mine[k[np.hypot(*rel[k].T).argmin()]]
                    # The end of the wall that is nearer to the corner.
                    a, b = fronts.a[s], fronts.b[s]
                    ln = np.hypot(*(b - a))
                    inset = min(FROM_CORNER, ln / 2)
                    at = inset if np.hypot(*(a - q)) < np.hypot(*(b - q)) else ln - inset
                    p = fronts.point(s, at)
                    if not used[name].offer(p[0], p[1], PLATE_APART):
                        placed = True
                        continue
                    placed = True
                    nrm = fronts.normal[s]
                    rows.append((p[0], p[1], np.arctan2(nrm[1], nrm[0]), name, 0, MOUNTS["wall"], fronts.ids[fronts.house[s]], fronts.edge[s], at))
            if not placed:
                free.append((q, name, arms[0], half))
    on_wall = len(rows)
    # Garden suburbs: both plates of a corner on a lamp post near it, else on a post of their own.
    by_corner = collections.defaultdict(list)
    for q, name, u, half in free:
        by_corner[tuple(q)].append((name, u, half))
    want, keys = [], []
    for q, plates in by_corner.items():
        q = np.array(q)
        d, j = lamps.query(q)
        if d < LAMP_REACH:
            want.append(lxy[j])
            keys.append((q, plates, MOUNTS["lamp"]))
            continue
        half = max(p[2] for p in plates)
        u = plates[0][1]
        v = plates[1][1] if len(plates) > 1 else np.array([-u[1], u[0]])
        diag = u + v if np.hypot(*(u + v)) > 0.5 else np.array([-u[1], u[0]]) + 0.2 * u
        want.append(q + diag / np.hypot(*diag) * (1.414 * half + 1.6))
        keys.append((q, plates, MOUNTS["post"]))
    xy = np.array(want)
    post = np.array([k[2] for k in keys]) == MOUNTS["post"]
    ok = np.ones(len(xy), bool)
    xy[post], ok[post] = T.settle(layers, xy[post], {"drive": 0.6, "house": 0.4, "track": 1.0, "water": 0.5, "path": 0.1})
    for p, good, (q, plates, mount) in zip(xy, ok, keys):
        for name, u, _ in plates:
            if not good or np.hypot(*(p - q)) > 30 or not used[name].offer(p[0], p[1], 3 * PLATE_APART):
                continue
            nrm = np.array([-u[1], u[0]])
            if (q - p) @ nrm < 0:
                nrm = -nrm
            rows.append((p[0], p[1], np.arctan2(nrm[1], nrm[0]), name, 0, mount, "", -1, 0.0))
    a = arrays(rows, PLATE)
    a["district"] = district_numbers(np.column_stack([a["e"], a["n"]]).astype(float))
    known = a["district"] > 0  # every plate names its district, and districts.pkl does not have those in the south and east that only touch the packed regions
    print(f"{int((~known).sum())} plates in unknown districts left out")
    a = a[known]
    print(f"{len(a)} street name plates at {len(corners)} corners: {on_wall} on walls,", {k: int((a['mount'] == v).sum()) for k, v in MOUNTS.items()})
    return a


# ------------------------------------------------------------------ names of streets

CLASS_WEIGHT = {"motorway": 30, "trunk": 60, "primary": 62, "secondary": 52, "tertiary": 40, "pedestrian": 44, "unclassified": 26, "residential": 24,
                "living_street": 24, "service": 12, "busway": 10, "road": 12}
KNOWN_STREETS = {"Andrássy út": 92, "Váci utca": 86, "Ráday utca": 60, "Nagymező utca": 62, "Király utca": 68, "Kazinczy utca": 60, "Rákóczi út": 80, "Üllői út": 74,
                 "Váci út": 72, "Bajcsy-Zsilinszky út": 76, "Kossuth Lajos utca": 68, "Szent István körút": 78, "Teréz körút": 80, "Erzsébet körút": 80,
                 "József körút": 78, "Ferenc körút": 74, "Károly körút": 74, "Múzeum körút": 74, "Vámház körút": 72, "Margit körút": 74, "Bartók Béla út": 72,
                 "Fő utca": 66, "Úri utca": 62, "Tóth Árpád sétány": 62, "Bem rakpart": 66, "Dohány utca": 58, "Falk Miksa utca": 58, "Pozsonyi út": 60, "Thököly út": 64,
                 "Hungária körút": 70, "Kerepesi út": 62, "Budaörsi út": 62, "Hegyalja út": 62, "Alkotás utca": 62, "Bécsi út": 62, "Szentendrei út": 62, "Stefánia út": 60,
                 "Dózsa György út": 68, "Városligeti fasor": 60, "Carl Lutz rakpart": 58, "Jane Haining rakpart": 60, "Belgrád rakpart": 64, "Széchenyi rakpart": 60}


def street_names(ways):
    """One entry for each street; the same name in two parts of the city gives two."""
    groups = collections.defaultdict(list)
    for _, p, _, t in ways:
        groups[t["name"]].append((p, T.road_class(t)))
    core = O.playable()
    out = []
    for name, parts in groups.items():
        lines = np.array([shapely.LineString(p) for p, _ in parts])
        tree = shapely.STRtree(lines)
        i, j = tree.query(lines, predicate="dwithin", distance=STREET_JOIN)
        label = np.arange(len(lines))
        while True:
            low = label.copy()
            np.minimum.at(low, i, label[j])
            if (low == label).all():
                break
            label = low
        first = len(out)
        for g in np.unique(label):
            k = np.flatnonzero(label == g)
            whole = shapely.line_merge(shapely.union_all(lines[k]))
            whole = shapely.intersection(whole, core)
            ln = whole.length
            if ln < 5:
                continue
            by = collections.Counter()
            for x in k:
                by[parts[x][1]] += lines[x].length
            cls = by.most_common(1)[0][0]
            pieces = [shapely.get_coordinates(shapely.simplify(q, 1.0)).astype(np.float32) for q in shapely.get_parts(whole) if q.geom_type == "LineString"]
            w = CLASS_WEIGHT[cls] + 8 * np.log10(max(ln, 30) / 300)
            out.append({"name": name, "class": cls, "length": round(float(ln)), "importance": int(np.clip(round(w), 1, 100)), "lines": pieces})
        if name in KNOWN_STREETS and len(out) > first:
            main = max(out[first:], key=lambda s: (s["importance"], s["length"]))
            for s in out[first:]:
                if min(shapely.distance(shapely.LineString(a), shapely.LineString(b)) for a in s["lines"] for b in main["lines"]) < 4 * STREET_JOIN:
                    s["importance"] = KNOWN_STREETS[name]
    out.sort(key=lambda s: -s["importance"])
    print(f"{len(out)} named streets, {sum(s['length'] for s in out) / 1000:.0f} km, {sum(len(p) for s in out for p in s['lines'])} points")
    return out


# ------------------------------------------------------------------ names of places

def place_kind(t, is_area):
    """Kind of a named place on the map, or None."""
    place, lei, am, tour, his = (t.get(k) for k in ("place", "leisure", "amenity", "tourism", "historic"))
    if place == "borough":
        return "district"
    if place in ("suburb", "quarter"):
        return "quarter"
    if place in ("neighbourhood", "locality", "hamlet"):
        return "neighbourhood"
    if place in ("island", "islet"):
        return "island"
    if t.get("natural") == "peak":
        return "hill"
    if t.get("natural") == "cave_entrance":
        return "cave"
    if t.get("man_made") == "bridge":
        return "bridge" if is_area else None
    if t.get("natural") == "water" or t.get("waterway") == "riverbank":
        return "water"
    if t.get("station") == "subway" or t.get("subway") == "yes" and t.get("public_transport") == "station":
        return "metro"
    if t.get("railway") in ("station", "halt"):
        return "station"
    sport = t.get("sport", "")
    if "skateboard" in sport or "roller_skating" in sport and lei == "pitch":
        return "skatepark"
    if tour == "zoo":
        return "zoo"
    if tour in ("museum", "aquarium"):
        return "museum"
    if am == "theatre" or am == "arts_centre" and "wikidata" in t:
        return "theatre"
    if am == "public_bath" or lei == "water_park":
        return "bath"
    if lei == "stadium":
        return "stadium"
    if am == "marketplace":
        return "market"
    if t.get("shop") in ("mall", "department_store"):
        return "mall"
    if am == "university" and is_area:
        return "university"
    if am == "hospital" and is_area:
        return "hospital"
    if his in ("castle", "fort", "city_gate"):
        return "castle"
    if place == "square" or is_area and "pedestrian" in (t.get("highway"), t.get("area:highway")) and t.get("name", "").lower().endswith(SQUARE_ENDINGS):
        return "square"
    if t.get("landuse") == "cemetery":
        return "cemetery"
    if lei in ("park", "nature_reserve") or t.get("landuse") == "forest" and "wikidata" in t:
        return "park"
    if am == "place_of_worship" and ("wikidata" in t or is_area):
        return "church"
    if is_area and (t.get("man_made") in ("tower", "observatory", "water_tower", "lighthouse") or t.get("building") == "tower" and his):
        return "tower"
    if tour == "attraction" or his in ("monument", "building", "church", "aqueduct", "archaeological_site") and "wikidata" in t:
        return "sight"
    if tour == "viewpoint":
        return "viewpoint"
    return None


def promote(rows, known, skip):
    """Well-known names get their importance. Of several places with the name only the strongest one, and what lies near it."""
    best = {}
    for r in rows:
        if r[0] in known and r[2] not in skip and (r[0] not in best or r[3] > best[r[0]][3]):
            best[r[0]] = r
    centre = {k: (r[4], r[5], r[6]) for k, r in best.items()}
    for r in rows:
        if r[0] in centre and r[2] not in skip and np.hypot(r[4] - centre[r[0]][0], r[5] - centre[r[0]][1]) < JOIN + centre[r[0]][2]:
            r[3] = known[r[0]]


def place_names(ways):
    rows = []          # name, english name, kind, importance, e, n, radius, height, osm id, area
    core = O.playable()

    def add(name, t, kind, e, n, area, oid):
        if not name or not shapely.contains_xy(core, e, n):
            return
        name = SHORT.get(name, name)
        w = BASE[kind] + (8 if "wikidata" in t else 0) + (4 if "wikipedia" in t else 0)
        if kind in ("park", "water", "square", "cemetery"):
            w += 6 * np.log10(max(area, 300) / 10_000)
        if kind == "hill":
            w += (T.number(t.get("ele"), 200) - 250) / 20
        if kind == "sight" and t.get("tourism") == "attraction":
            w += 8
        rows.append([name, t.get("name:en", ""), kind, float(np.clip(w, 1, 100)), e, n, float(np.sqrt(max(area, 0) / np.pi)), T.number(t.get("ele"), 0.0), oid, area])

    for oid, g, t in O.load("areas"):
        kind = place_kind(t, True)
        if kind == "skatepark" and t.get("name", "").lower() in PLAIN_SKATEPARK:
            t = t | {"name": SKATEPARK}
        if kind and "name" in t and kind != "district":
            c = shapely.intersection(g, core).centroid if kind in ("water", "island") else g.centroid
            if not c.is_empty:
                add(t["name"], t, kind, c.x, c.y, g.area, oid)
    for oid, e, n, t in O.load("points"):
        kind = place_kind(t, False)
        if kind == "skatepark" and t.get("name", "").lower() in PLAIN_SKATEPARK:
            t = t | {"name": SKATEPARK}
        if kind and "name" in t:
            add(t["name"], t, kind, e, n, 0.0, f"n{oid}")
    # Most squares are only the name of the streets around them.
    squares = collections.defaultdict(list)
    for wid, p, _, t in ways:
        if t["name"].lower().endswith(SQUARE_ENDINGS[:4]):
            squares[t["name"]].append((shapely.LineString(p), t, wid))
    for name, parts in squares.items():
        lines = np.array([x[0] for x in parts])
        zone = shapely.union_all(shapely.buffer(lines, 60))
        for z in shapely.get_parts(zone):
            k = [i for i, ln in enumerate(lines) if z.intersects(ln)]
            whole = shapely.union_all(lines[k])
            hull = whole.convex_hull
            main = max(CLASS_WEIGHT[T.road_class(parts[i][1])] for i in k)
            t = {kk: v for i in k for kk, v in parts[i][1].items() if kk in ("wikidata", "wikipedia", "name:en")}
            add(name, t, "square", hull.centroid.x, hull.centroid.y, max(hull.area, 400.0) * (1 + main / 40), f"w{parts[k[0]][2]}")
    for _, p, _, t in O.load("lines"):
        if t.get("waterway") in ("river", "stream", "canal") and "name" in t and not T.is_underground(t):
            q = p[len(p) // 2]
            if t["waterway"] == "river":
                add(t["name"], t, "water", *q, 2e5, "")
            else:
                add(t["name"], t, "stream", *q, 0.0, "")
    promote(rows, {k: v for k, v in FAMOUS.items()}, skip=("metro", "station"))
    promote(rows, {k: v for k, v in FAMOUS.items() if k.startswith("Budapest-")}, skip=())
    # One entry for each place: the same name near by is the same place, unless it is a station beside a square.
    rows.sort(key=lambda r: -r[3])
    groups = {"metro": 1, "station": 1, "stream": 2, "water": 2}
    near = collections.defaultdict(list)
    out = []
    for r in rows:
        key = (r[0], groups.get(r[2], 0))
        reach = 2500.0 if r[2] in ("stream", "water") else 70.0 if r[2] == "skatepark" else JOIN + r[6]
        if any(np.hypot(r[4] - x, r[5] - y) < reach for x, y in near[key]):
            continue
        near[key].append((r[4], r[5]))
        out.append((r[4], r[5], max(r[6], 15.0), NAME_CODE[r[2]], round(r[3]), r[7], r[0], r[1], str(r[8])))
    a = arrays(out, NAME)
    print(f"{len(a)} place names:", {k: int((a["kind"] == v).sum()) for k, v in NAME_CODE.items() if (a["kind"] == v).any()})
    missing = [k for k in FAMOUS if k not in set(a["name"])]
    print("well-known names that the map does not have:", missing)
    return a


# ------------------------------------------------------------------ underground

def metro_doors(layers):
    """Entrances of the underground: the way the stairs lead down, taken from the steps that begin at the node."""
    steps = collections.defaultdict(list)
    for _, p, ids, t in O.load("lines"):
        if t.get("highway") in ("steps", "footway", "corridor", "elevator"):
            for k in (0, -1):
                q = p[1] - p[0] if k == 0 else p[-2] - p[-1]
                steps[ids[k]].append((q / max(np.hypot(*q), 1e-6), t))
    core = O.playable()
    lines_of = collections.defaultdict(list)
    for line, names in METRO_LINES.items():
        for name in names.split(", "):
            lines_of[name].append(line)
    stations = [(e, n, t["name"]) for _, e, n, t in O.load("points") if t.get("station") == "subway" and "name" in t]
    near = cKDTree([s[:2] for s in stations])
    unknown = {s[2] for s in stations} - set(lines_of)
    if unknown:
        raise ValueError(f"Stations without a line in METRO_LINES: {unknown}")
    nodes = [(i, e, n, t) for i, e, n, t in O.load("points") if t.get("railway") == "subway_entrance" and shapely.contains_xy(core, e, n)]
    inside = layers["house"].inside([(e, n) for _, e, n, _ in nodes])
    rows = []
    for (i, e, n, t), covered in zip(nodes, inside):
        ways = steps.get(i, [])
        down = [d for d, w in ways if w.get("tunnel", "no") != "no" or T.number(w.get("layer", "0").split(";")[0], 0) < 0 or w.get("highway") == "steps"]
        d = down[0] if down else ways[0][0] if ways else np.zeros(2)
        lift = t.get("elevator") == "yes" or t.get("highway") == "elevator"
        away, j = near.query((e, n))
        name = stations[j][2] if away < METRO_REACH else ""
        lines = t["route_ref"].split(";") if "route_ref" in t else lines_of.get(name, [])
        rows.append((e, n, np.arctan2(d[1], d[0]) if d.any() else np.nan, 1 if lift else 0, name, " ".join(sorted(lines)), t.get("ref", ""), covered))
    a = arrays(rows, METRO)
    print(f"{len(a)} entrances of the underground, {int(np.isnan(a['dir']).sum())} without a direction, {int(a['building'].sum())} inside houses, "
          f"{int((a['station'] == '').sum())} without a station")
    return a


def build():
    t0 = time.time()
    layers, _ = T.load()
    fronts = Fronts()
    ways = named_ways()
    out = {"address": addresses(fronts)}
    print(f"{time.time() - t0:.0f} s", flush=True)
    out["nameplate"] = nameplates(layers, fronts, ways)
    print(f"{time.time() - t0:.0f} s", flush=True)
    out["street_name"], out["place_name"], out["metro_door"] = street_names(ways), place_names(ways), metro_doors(layers)
    with open(OUT, "wb") as f:
        pickle.dump(out, f, protocol=5)
    print(f"{OUT.name}: {OUT.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    sys.exit(build())
