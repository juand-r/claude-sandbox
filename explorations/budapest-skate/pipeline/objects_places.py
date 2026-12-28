"""Shops, restaurants, offices and public houses on the walls they belong to; doors, kiosks and cafe tables.

Every place of OpenStreetMap gets a place on a wall:
  house   the one that contains its point, or the one next door if only that has its address
  wall    the nearest one that sees a street; the street of the address decides between walls about equally near (Fronts.wall_for)
  metre   that of the point; of a place drawn as an area the stretch of wall that its outline touches; of hotels, theatres and other houses that
          one enters through the main door the mapped entrance
  width   by kind, as far as the neighbours leave room
Nothing is pushed aside here: `from_` and `to` say where the place is after the map (equal for a point), and pack_shops.py gives it window axes there.
Places deep inside malls have no front and are left out, except cinemas, libraries and others that have their name at the door.
Result: BUILD/objects_cache/places.pkl with `shop`, `door`, `kiosk`, `table`.
"""
import collections
import functools
import pickle
import re
import sys
import time
import zlib

import numpy as np
import shapely
from scipy.spatial import cKDTree

import objects_furniture as F
import objects_osm as O
import objects_streets as T
from objects_fronts import ONLY_PATH, Fronts
from objects_kerbs import rays

OUT = O.CACHE / "places.pkl"

# kind: (usual width of the front in metres, importance on a map 0..100, tag values). The first match in this order counts.
KINDS = {
    "supermarket": (14, 34, "shop=supermarket shop=wholesale"),
    "mall": (24, 60, "shop=mall shop=department_store amenity=marketplace"),
    "convenience": (7, 14, "shop=convenience shop=kiosk shop=general shop=farm shop=frozen_food shop=dairy shop=health_food"),
    "bakery": (5, 16, "shop=bakery craft=bakery shop=pasta"),
    "pastry": (6.5, 24, "shop=pastry shop=confectionery craft=confectionery amenity=ice_cream shop=ice_cream"),
    "butcher": (5.5, 13, "shop=butcher shop=deli shop=cheese shop=seafood shop=spices"),
    "greengrocer": (5, 12, "shop=greengrocer"),
    "wine": (5, 13, "shop=wine shop=alcohol shop=beverages craft=winery craft=brewery craft=distillery"),
    "tobacco": (4.5, 12, "shop=tobacco shop=e-cigarette shop=hookah"),
    "florist": (4.5, 14, "shop=florist shop=garden_centre shop=agrarian"),
    "clothes": (7.5, 18, "shop=clothes shop=boutique shop=fashion shop=second_hand shop=baby_goods shop=charity shop=wedding shop=bridal"),
    "shoes": (6, 15, "shop=shoes shop=bag shop=leather shop=fashion_accessories"),
    "jewelry": (4.5, 14, "shop=jewelry shop=watches craft=jeweller craft=watchmaker craft=clockmaker"),
    "books": (6.5, 22, "shop=books shop=music shop=newsagent shop=comics shop=collector shop=video"),
    "gift": (5.5, 15, "shop=gift shop=souvenir shop=party shop=craft"),
    "antiques": (6, 18, "shop=antiques shop=art shop=frame tourism=gallery shop=auction_house"),
    "optician": (5.5, 14, "shop=optician shop=hearing_aids healthcare=optometrist healthcare=audiologist"),
    "drugstore": (9, 16, "shop=chemist shop=perfumery shop=cosmetics shop=nutrition_supplements shop=herbalist shop=soap"),
    "pharmacy": (7, 22, "amenity=pharmacy healthcare=pharmacy"),
    "medical_supply": (6, 11, "shop=medical_supply"),
    "hairdresser": (5, 11, "shop=hairdresser shop=hairdresser_supply"),
    "beauty": (4.5, 10, "shop=beauty shop=massage shop=tattoo shop=tanning leisure=tanning_salon leisure=sauna shop=wigs shop=erotic"),
    "electronics": (6.5, 14, "shop=electronics shop=mobile_phone shop=computer shop=hifi shop=telecommunication shop=appliance shop=electrical "
                             "shop=photo shop=camera shop=video_games craft=electronics_repair craft=photographer craft=photographic_laboratory shop=radiotechnics"),
    "furniture": (9, 14, "shop=furniture shop=interior_decoration shop=bed shop=carpet shop=curtain shop=lighting shop=kitchen shop=houseware "
                         "shop=bathroom_furnishing shop=household_linen shop=window_blind shop=fireplace craft=upholsterer"),
    "hardware": (7, 12, "shop=hardware shop=doityourself shop=paint shop=tool_hire shop=trade shop=locksmith shop=glaziery shop=flooring shop=tiles "
                        "shop=doors shop=building_materials shop=security shop=plumbing shop=tools craft=glaziery craft=window_construction "
                        "craft=joiner craft=carpenter craft=electrician craft=hvac craft=plumber craft=metal_construction craft=stonemason"),
    "bicycle": (7, 16, "shop=bicycle amenity=bicycle_rental_shop"),
    "car": (14, 14, "shop=car shop=motorcycle shop=boat shop=caravan amenity=car_rental"),
    "car_service": (9, 10, "shop=car_repair shop=tyres shop=car_parts shop=motorcycle_repair amenity=car_wash amenity=vehicle_inspection"),
    "sports": (7.5, 15, "shop=sports shop=outdoor shop=fishing shop=hunting shop=weapons shop=scuba_diving shop=swimming_pool shop=ski shop=fuel"),
    "toys": (6.5, 15, "shop=toys shop=model shop=games"),
    "pet": (5.5, 13, "shop=pet shop=pet_grooming amenity=veterinary"),
    "stationery": (5.5, 12, "shop=stationery shop=copyshop shop=printing shop=printer_ink"),
    "variety": (6.5, 12, "shop=variety_store shop=yes shop=discount shop=rental shop=musical_instrument shop=bag_repair"),
    "lottery": (3.5, 9, "shop=lottery shop=bookmaker amenity=gambling leisure=adult_gaming_centre leisure=amusement_arcade amenity=casino"),
    "travel": (5.5, 12, "shop=travel_agency shop=ticket office=travel_agent tourism=information_office"),
    "pawnbroker": (4.5, 10, "shop=pawnbroker shop=money_lender shop=gold_buyer"),
    "laundry": (5.5, 11, "shop=laundry shop=dry_cleaning"),
    "repair": (3.8, 10, "shop=tailor shop=shoe_repair shop=repair craft=key_cutter craft=tailor craft=shoemaker craft=dressmaker craft=shoemaker;locksmith "
                        "craft=locksmith craft=handicraft craft=leather craft=bookbinder craft=musical_instrument craft=grinder craft=pottery"),
    "funeral": (5.5, 8, "shop=funeral_directors"),
    "restaurant": (9, 26, "amenity=restaurant amenity=food_court amenity=biergarten"),
    "cafe": (6.5, 25, "amenity=cafe leisure=hackerspace"),
    "fast_food": (5.5, 19, "amenity=fast_food"),
    "pub": (7, 22, "amenity=pub"),
    "bar": (6.5, 22, "amenity=bar amenity=nightclub amenity=stripclub amenity=hookah_lounge amenity=lounge"),
    "bank": (10, 20, "amenity=bank"),
    "exchange": (3.5, 11, "amenity=bureau_de_change amenity=money_transfer"),
    "post_office": (9, 28, "amenity=post_office shop=outpost"),
    "theatre": (16, 58, "amenity=theatre amenity=concert_hall amenity=music_venue"),
    "cinema": (12, 50, "amenity=cinema club=cinema"),
    "museum": (14, 60, "tourism=museum tourism=aquarium"),
    "library": (10, 34, "amenity=library"),
    "arts_centre": (10, 36, "amenity=arts_centre amenity=events_venue amenity=conference_centre amenity=exhibition_centre amenity=studio"),
    "hotel": (13, 32, "tourism=hotel tourism=motel"),
    "hostel": (5.5, 18, "tourism=hostel tourism=guest_house tourism=apartment tourism=chalet"),
    "school": (12, 26, "amenity=school amenity=music_school amenity=language_school amenity=prep_school amenity=driving_school amenity=dancing_school "
                       "leisure=dance amenity=training"),
    "kindergarten": (9, 18, "amenity=kindergarten amenity=childcare"),
    "university": (18, 48, "amenity=university amenity=college amenity=research_institute office=research office=educational_institution"),
    "hospital": (16, 42, "amenity=hospital healthcare=hospital"),
    "doctor": (5, 14, "amenity=clinic amenity=doctors healthcare=clinic healthcare=doctor healthcare=centre healthcare=laboratory healthcare=physiotherapist "
                      "healthcare=alternative healthcare=yes healthcare=psychotherapist healthcare=blood_donation healthcare=sample_collection office=physician"),
    "dentist": (4.5, 12, "amenity=dentist healthcare=dentist"),
    "government": (14, 34, "office=government amenity=townhall amenity=courthouse office=quango office=administrative amenity=prison"),
    "police": (10, 34, "amenity=police amenity=fire_station office=security"),
    "embassy": (8, 24, "office=diplomatic amenity=embassy"),
    "church": (9, 40, "amenity=place_of_worship office=religion amenity=monastery"),
    "social": (8, 16, "amenity=social_facility amenity=community_centre amenity=social_centre amenity=nursing_home office=ngo office=association "
                      "office=foundation office=political_party office=charity club=social club=culture club=music club=board_games club=sport club=scout"),
    "gym": (8, 16, "leisure=fitness_centre leisure=sports_centre leisure=sports_hall leisure=bowling_alley leisure=indoor_play "
                   "leisure=trampoline_park leisure=ice_rink"),
    "bath": (18, 62, "amenity=public_bath leisure=water_park leisure=spa"),
    "office": (6.5, 9, "office=*"),
    "vacant": (6, 2, "shop=vacant disused:shop=*"),
    "other_shop": (6, 10, "shop=* craft=*"),
    "escape": (6, 14, "leisure=escape_game"),
    "coffee_tea": (5, 14, "shop=coffee shop=tea"),                  # packets, tins and cups to take home; who also serves is a cafe (SERVES)
    "sweets": (5, 16, "shop=chocolate"),
    "china": (5.5, 16, "shop=pottery shop=porcelain shop=ceramics"),
    "fabric": (6, 12, "shop=fabric shop=sewing shop=haberdashery shop=wool"),
}
KIND_CODE = {k: i for i, k in enumerate(KINDS)}
WIDTH = np.array([v[0] for v in KINDS.values()], float)
IMPORTANCE = np.array([v[1] for v in KINDS.values()])
FOOD = {KIND_CODE[k] for k in ("restaurant", "cafe", "fast_food", "pub", "bar", "pastry")}
# Mostly on upper floors or behind the house door: they get a plate beside the door and no shop window.
PLATE = {KIND_CODE[k] for k in ("doctor", "dentist", "office", "embassy", "hostel", "social")}
PLATE_WIDTH = 1.4
# One enters them through the main door of the house: their name belongs over it, and a mapped entrance says where they are.
AT_THE_DOOR = {KIND_CODE[k] for k in ("hotel", "hostel", "theatre", "cinema", "museum", "library", "arts_centre", "school", "kindergarten", "university", "hospital",
                                      "government", "police", "embassy", "church", "social", "bath")}
SHOP = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("width", "f4"), ("kind", "u1"), ("importance", "u1"), ("floor", "i1"),
                 ("plate", "u1"), ("tables", "u1"), ("source", "u1"), ("name", "O"), ("brand", "O"), ("building", "O"), ("edge", "i4"),
                 ("along", "f4"), ("from_", "f4"), ("to", "f4"), ("osm", "O")])

DOORS = {"main": 0, "yes": 1, "staircase": 1, "home": 1, "secondary": 1, "shop": 2, "service": 3, "exit": 3, "emergency": 3, "garage": 4,
         "parking": 4, "gate": 4}
DOOR_WIDTH = {0: 2.2, 1: 1.5, 2: 1.6, 3: 1.4, 4: 3.2}
DOOR = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("width", "f4"), ("kind", "u1"), ("building", "O"), ("edge", "i4"), ("along", "f4")])

KIOSK = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("width", "f4"), ("depth", "f4"), ("kind", "u1"), ("name", "O"), ("source", "u1")])
KIOSK_SIZE = {"florist": (3.0, 2.4), "tobacco": (2.8, 2.4), "books": (2.8, 2.2), "fast_food": (4.0, 2.4), "bar": (4.5, 2.6), "restaurant": (6.0, 3.0)}
KIOSK_DEFAULT = (3.2, 2.4)
KIOSK_KEYS = ("shop", "amenity", "craft", "tourism")   # an office or doctor in the open is a wrong point, not a kiosk
KIOSK_CLEAR = {"road": 1.9, "track": 1.9, "house": 1.6, "water": 1.6}

TABLE = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("seats", "u1"), ("umbrella", "u1"), ("color", "u1"), ("place", "i4")])
UMBRELLAS = ("cream", "dark_red", "dark_green", "white", "black", "yellow", "navy")
UMBRELLA_SHARE = (0.34, 0.16, 0.14, 0.14, 0.10, 0.07, 0.05)
TABLE_STEP = 1.75            # metres from table to table
WALK_FREE = 1.7              # metres of the pavement that stay free between tables and kerb
TERRACE_DEPTH = (1.3, 5.0)
SEATING = {"yes", "sidewalk", "street", "pedestrian_zone", "garden", "patio", "terrace", "parklet", "limited", "covered", "roof;sidewalk"}

HOUSE_REACH = 7.0            # a place in the open this near to a house belongs to it
NEXT_DOOR = 5.0              # a place this near to the house with its address belongs to that one
IN_FRONT = 20.0              # the same for a point in the open: mappers put it on the pavement or in the garden
IN_THE_YARD = 70.0           # so far from the middle of the street of its address may a place in a yard lie
BEHIND = 15.0                # a shop farther behind the wall on the street than this has no window there, only a plate at the door
NEAR_WALL, NEAR_WALL_HOME = 9.0, 25.0        # places deeper than this inside a crowded mall, or inside another crowded house, have no front of their own
CROWDED, LARGE = 6, 1400.0   # places in one house, square metres
WHOLE_HOUSE = 0.6            # an area that covers this share of its house is the whole house
TOUCH, TOUCHED = 1.2, 1.2    # an outline this near to a wall touches it; metres of the wall that it has to touch
DOOR_OF = 15.0               # metres along the wall within which a mapped entrance is that of a hotel or theatre whose point lies there
MIN_WIDTH = 2.3
MARGIN = 0.25


def tag_table():
    """(key, value) -> kind; value * stands for any other value."""
    out = {}
    for kind, (_, _, tags) in KINDS.items():
        for s in tags.split():
            k, v = s.split("=")
            out.setdefault((k, v), KIND_CODE[kind])
    return out


TAGS = tag_table()
# Closed, but the name still stands on the house, and people who know the city look for it.  The map has such places as disused:amenity and so on.
STILL_THERE = {"n735222199": "Ruszwurm, confectioner since 1827, closed since August 2025", "n735750293": "Mátyás Pince", "w46769968": "Hotel Gellért", "w46769969": "Gellért bath, closed until 2028",
               "r21078808": "market hall in Hold utca"}
# Famous places whose front is much wider than usual for their kind; the map has only a point or the door.  Metres along the wall, from knowledge of the city.  ALONE: nobody else has a shop in their house.
WIDE_FRONTS = {"n276510449": 24.0,         # Gerbeaud: the ground floor on Vörösmarty tér
               "n1217565779": 13.0,        # Centrál: from the corner of Irányi utca along Károlyi utca
               "n2157322694": 9.5,         # Művész: the three windows left of the gate
               "n735731334": 12.0,         # Bambi
               "w25227262": 24.0}          # Gundel
ALONE = {"n276510449", "w25227262"}
KEYS = ("shop", "amenity", "tourism", "healthcare", "craft", "leisure", "club", "office", "disused:shop")


# Places with a shop=* and an amenity=* as well: one sits or gets medicine there, and that is what one sees through the window, unless the shop is one of WITH_TABLES (a confectioner with a few tables).
SERVES = FOOD | {KIND_CODE["pharmacy"]}
WITH_TABLES = {KIND_CODE[k] for k in ("pastry", "bakery", "butcher", "wine", "books", "florist")}


# A few places carry a tag that their name contradicts (mappers choose from a short list, or the shop has changed): then the window would show another trade than the sign.
# (what the name says, kind, kinds that stay although the name says so).  What is closed stays closed.  Tried on all 25,799 tagged places of the map in December 2026: it changes 87.
NAMED = tuple((re.compile(words, re.I), kind, {kind, "vacant", *stay.split()}) for words, kind, stay in (
    (r"^nemzeti dohánybolt|\btrafik\b|^tobacco|dohánybolt$", "tobacco", "cafe bar pub restaurant"),
    (r"kutyakozmetik|kutyamos|^kutyi kozmetik|állatgyógy|állateledel", "pet", "pharmacy"),
    (r"gyógyszertár$|^patika$", "pharmacy", "medical_supply doctor hospital"),
    (r"\bpékség|pékáru bolt", "bakery", "cafe pastry convenience supermarket fast_food restaurant"),
    (r"\bbakery$", "bakery", "cafe pastry"),
    (r"^gelateria|gelateria$|fagyizó|fagylaltozó$|jégbüfé|cukrászda$", "pastry", "cafe bakery restaurant"),
    (r"édességbolt|csokol?i|csokoládé|chocolate|\bcandy", "sweets", "cafe restaurant bar pub museum electronics beauty gym wine lottery"),
    (r"söröző$|borozó$|& pub$|\bkocsma$", "pub", "bar restaurant"),
    (r"^(\w+ )?(caf[eé]|coffee|kávézó)( \w+)?$", "cafe", "restaurant bar pub pastry bakery coffee_tea florist fast_food library museum hotel theatre cinema arts_centre bicycle laundry social optician office"),
    (r"\bcaf[eé] brunch\b", "cafe", "restaurant bar"),
    (r"étterem$|vendéglő$", "restaurant", "cafe bar pub fast_food hotel hostel social pastry"),
    (r"\bgyros\b|\bpizza$", "fast_food", "restaurant cafe bar pub"),
    (r"társasjáték", "toys", "cafe social"),
    (r"\bbútor$|^bútor\b", "furniture", "antiques"),
    (r"^kulcs(?! ?patika|-soft)|^aranykulcs", "repair", "pharmacy"),
    (r"\bsport (outlet|bolt|shop)|^\w+ sport$|^horgászbolt", "sports", "clothes shoes bicycle gym social cafe pub bar restaurant school"),
    (r"bike\b|bicikli|kerékpár", "bicycle", "sports car car_service hotel hostel cafe bar pub social office"),
    (r"\bnyomda$|netprinter|^papír\b", "stationery", "office"),
    (r"^antikvárium|antikvárium$", "books", "antiques"),
    (r"^zsolnay|^herendi|^hollóházi|^ajka crystal|^goda kristály|^bokréta kerámia", "china", "restaurant cafe hotel museum beauty"),
    (r"antikvitás$|^régiség", "antiques", ""),
    (r"\bantik$", "antiques", "books furniture jewelry restaurant cafe pub bar"),
    (r"^illatszer", "drugstore", "convenience supermarket"),
    (r"\bgsm$|^mobiltelefon", "electronics", "office repair"),
    (r"\bingatlan$", "office", ""),
    (r"divat-?áru|\bdivat üzlet", "clothes", "shoes"),
    (r"^(úri |női |gyermek)?cipő(bolt)?\b(?! ?jav)|cipőbolt$|^lábbeli", "shoes", "repair sports clothes"),
))


def kind_of(t):
    """Kind of a place, or None: what its tags say, corrected where its name says something else."""
    c = tagged_kind(t)
    if c is not None:
        for words, kind, stay in NAMED:
            if words.search(t.get("name", "")):
                return c if list(KINDS)[c] in stay else KIND_CODE[kind]
    return c


def tagged_kind(t):
    serves = TAGS.get(("amenity", t.get("amenity")))
    if serves in SERVES and TAGS.get(("shop", t.get("shop"))) not in WITH_TABLES:
        return serves
    for wild in (False, True):
        for k in KEYS:
            if k in t and t[k] != "no":
                c = TAGS.get((k, "*" if wild else t[k].split(";")[0]))
                if c is not None:
                    return c
    return None


def floor_of(t):
    """Storey of a place: 0 ground floor. None when it is not said."""
    v = t.get("level", t.get("addr:floor"))
    if v is None:
        return None
    levels = [x for x in (T.number(p) for p in v.replace("-", " -").replace(";", " ").split()) if x is not None]
    if not levels:
        return None
    return 0 if any(-1 < x < 1 for x in levels) else int(np.clip(min(levels, key=abs), -5, 60))


def as_open(osm, t):
    """Tags of a place, as if it were open when its name is still there."""
    return {k.removeprefix("disused:"): v for k, v in t.items()} if osm in STILL_THERE else t


def gather(fronts):
    """All places with a kind: list of (position, area polygon or None, kind, tags, id in OpenStreetMap)."""
    out = []
    for i, e, n, t in O.load("points"):
        t = as_open(f"n{i}", t)
        k = kind_of(t)
        if k is not None:
            out.append((np.array([e, n]), None, k, t, f"n{i}"))
    for i, g, t in O.load("areas"):
        t = as_open(i, t)
        k = kind_of(t)
        if k is None or T.number(t.get("layer", "0").split(";")[0], 0) < 0 or t.get("location") == "underground":
            continue
        out.append((np.array(g.representative_point().coords[0]), g, k, t, i))
    missing = (STILL_THERE.keys() | WIDE_FRONTS.keys()) - {p[4] for p in out}
    if missing:
        raise RuntimeError(f"STILL_THERE, WIDE_FRONTS: the map has no such places any more: {missing}")
    print(f"{len(out)} places in the map")
    return out


def numbers_of(text):
    """House numbers that a text means: "8-10" is also 8 and 10."""
    text = text.lower().replace(" ", "").replace("\u2013", "-")
    return {text, *(x for x in text.replace("/", "-").split("-") if x)}


def houses_of_addresses(fronts):
    """(street, number) -> houses with this address."""
    out = collections.defaultdict(set)
    has = lambda t: "addr:housenumber" in t and "addr:street" in t
    points = [(e, n, t) for _, e, n, t in O.load("points") if has(t) and kind_of(t) is None]
    house, _ = fronts.house_at(np.array([p[:2] for p in points]), HOUSE_REACH)
    row = {x: k for k, x in enumerate(fronts.ids.tolist())}
    pairs = [(int(h), t) for h, (_, _, t) in zip(house, points) if h >= 0] + [(row[i], t) for i, _, t in O.load("areas") if has(t) and i in row]
    for h, t in pairs:
        for x in numbers_of(t["addr:housenumber"]):
            out[t["addr:street"], x].add(h)
    return out


def to_next_door(fronts, places, house, of):
    """of: houses_of_addresses().  Moves places whose point lies just beyond the party wall into the house with their address: that house stands at most NEXT_DOOR away, and the one in which the
    point lies has another number in the same street.  Places in the open belong to the house with their address if it stands at most IN_FRONT away, or if their outline touches it."""
    streets, moved = collections.defaultdict(set), 0
    for (street, _), hs in of.items():
        for h in hs:
            streets[h].add(street)
    for i, (q, g, _, t, _) in enumerate(places):
        street, h = t.get("addr:street"), int(house[i])
        if "addr:housenumber" not in t or h >= 0 and (g is not None or street not in streets[h]):
            continue
        right = sorted(set().union(*(of.get((street, x), set()) for x in numbers_of(t["addr:housenumber"]))))
        if not right or h in right:
            continue
        d = shapely.distance(fronts.polys[right], shapely.Point(q) if g is None else g)
        if d.min() < (NEXT_DOOR if h >= 0 else IN_FRONT if g is None else TOUCH):
            house[i] = right[int(d.argmin())]
            moved += 1
    print(f"{moved} places moved next door, to the house with their address")


def to_the_street(fronts, places, house, of):
    """A theatre, school or workshop in a yard has its name on the house before it, where one goes in.  Such a place has an address in a street that its own house does not see, only a yard or a path before its own wall, and
    another house on the straight way to that street that has the same number or none in the map.  Moves it to the wall of that house.  -> rows of the places far behind that wall"""
    sees = functools.lru_cache(None)(fronts.looks_at)
    number = collections.defaultdict(set)
    for (street, x), hs in of.items():
        for h in hs:
            number[h, street].add(x)
    moved, far = 0, set()
    for i in np.flatnonzero(house >= 0):
        q, g, kind, t, osm = places[i]
        street = t.get("addr:street")
        if street not in fronts.streets or len(sees(house[i], street)):
            continue
        s = fronts.wall_for(house[i], q, street)
        if s >= 0 and fronts.street[s] >= 0 and fronts.names[fronts.street[s]] != "":
            continue
        place = g if g is not None else shapely.Point(*q)
        way = shapely.shortest_line(place, fronts.streets[street])
        if way.length > IN_THE_YARD:
            continue
        mine = numbers_of(t["addr:housenumber"]) if "addr:housenumber" in t else set()
        before = [int(h) for h in fronts.index.query(way, predicate="intersects") if h != house[i] and len(sees(int(h), street))]
        before = [h for h in before if number[h, street] & mine] or [h for h in before if not (mine and number[h, street])]
        if g is not None:                                           # a villa behind another villa has a name of its own at its own door
            before = [h for h in before if fronts.polys[h].distance(g) < BEHIND]
        if not before:
            continue
        k = np.concatenate([sees(h, street) for h in before])
        s = int(k[np.hypot(*(fronts.xy[k] - shapely.get_coordinates(way)[-1]).T).argmin()])
        house[i] = fronts.house[s]
        places[i] = (fronts.xy[s].astype(float), None, kind, t, osm)
        moved += 1
        if place.distance(shapely.Point(*fronts.xy[s])) > BEHIND:
            far.add(int(i))
    print(f"{moved} places in yards: their name hangs on the house before them, {len(far)} of them far behind it")
    return far


def to_open_parts(fronts, places, house):
    """Large houses are drawn in parts, and a part between the others has no wall in the open.  Its places belong to the nearest part that has one."""
    closed, whole = np.diff(fronts.first) == 0, np.array([i.split("/")[0] for i in fronts.ids.tolist()])
    for i in np.flatnonzero(house >= 0):
        if closed[house[i]]:
            parts = np.flatnonzero((whole == whole[house[i]]) & ~closed)
            if len(parts):
                house[i] = parts[int(shapely.distance(fronts.polys[parts], shapely.Point(*places[i][0])).argmin())]


def main_house(fronts, g, d_max=25.0):
    """The house a mapped area stands for: itself, or the largest house on a plot, measured by its share inside. Houses with
    a wall that looks at a street go first: the largest part of a landmark may lie between its courtyards."""
    j = fronts.index.query(g, predicate="intersects")
    if len(j) == 0:
        return -1
    inside = shapely.area(shapely.intersection(fronts.polys[j], g))
    ok = inside > 0.5 * np.minimum(shapely.area(fronts.polys[j]), g.area)
    if not ok.any():
        return int(j[inside.argmax()]) if inside.max() > 5 else -1
    on_street = np.array([np.isfinite(fronts.dist[fronts.of(h)]).any() for h in j])
    best = ok & on_street if (ok & on_street).any() else ok
    return int(j[best][inside[best].argmax()])


def fix_doors(fronts, inside_zone):
    """Mapped entrances on the walls of the houses."""
    rows = [(e, n, DOORS[t["entrance"]]) for _, e, n, t in O.load("points") if t.get("entrance") in DOORS and T.number(t.get("level", "0"), 0) == 0]
    xy = np.array([r[:2] for r in rows])
    house, dist = fronts.house_at(xy, 1.5)
    ring = shapely.distance(shapely.get_exterior_ring(fronts.polys[np.maximum(house, 0)]), shapely.points(xy))
    out = []
    for i in np.flatnonzero((house >= 0) & (ring < 1.5)):
        s = fronts.choose(house[i], xy[i], far=0.0)
        if s < 0:
            continue
        w = DOOR_WIDTH[rows[i][2]]
        at, _ = fronts.on_wall(s, xy[i], w / 2)
        p, u = fronts.point(s, at), fronts.normal[s]
        if np.hypot(*(p - xy[i])) < 2.5:
            out.append((p[0], p[1], np.arctan2(u[1], u[0]), w, rows[i][2], fronts.ids[house[i]], fronts.edge[s], at))
    a = np.array(out, DOOR)
    a = a[inside_zone(a["e"], a["n"])]
    print(f"{len(a)} mapped doors of {len(rows)} on the walls", {k: int((a['kind'] == v).sum()) for k, v in (("main", 0), ("side", 1), ("shop", 2))})
    return a


def share_wall(x, least, want, rank, length):
    """Places on one wall: middles x, least and wanted widths. Returns (middle, width) for each; width 0 for those that find
    no room. The most important ones stay."""
    n = len(x)
    alive = np.ones(n, bool)
    room = length - 2 * MARGIN
    for i in np.argsort(rank, kind="stable"):
        if least[alive].sum() <= room or alive.sum() == 1:
            break
        alive[i] = False
    k = np.flatnonzero(alive)
    k = k[np.argsort(x[k], kind="stable")]
    m = np.minimum(least[k], room)
    shift = np.concatenate([[0], np.cumsum((m[:-1] + m[1:]) / 2)])
    y = np.clip(isotonic(x[k] - shift), MARGIN + m[0] / 2, length - MARGIN - m[-1] / 2 - shift[-1])
    c = y + shift
    free = np.diff(c) - (m[:-1] + m[1:]) / 2
    more = np.maximum(want[k] - m, 0) + 1e-6
    border = c[:-1] + m[:-1] / 2 + free * more[:-1] / (more[:-1] + more[1:])
    lo = np.maximum(c - want[k] / 2, np.concatenate([[MARGIN], border]))
    hi = np.minimum(c + want[k] / 2, np.concatenate([border, [length - MARGIN]]))
    middle, width = np.zeros(n), np.zeros(n)
    middle[k], width[k] = (lo + hi) / 2, np.maximum(hi - lo, 0)
    return middle, width


def isotonic(y):
    """Nearest rising sequence (pool adjacent violators)."""
    level, weight = [], []
    for v in y:
        level.append(float(v))
        weight.append(1)
        while len(level) > 1 and level[-2] > level[-1]:
            a, b = weight[-2], weight[-1]
            level[-2:] = [(level[-2] * a + level[-1] * b) / (a + b)]
            weight[-2:] = [a + b]
    return np.repeat(level, weight)


def brand_of(t):
    return t.get("brand", t.get("operator", "") if t.get("amenity") in ("bank", "post_office", "fuel") else "")


def fix_places(fronts, places, doors, inside_zone):
    """Shops on walls, and the places in the open that become kiosks."""
    xy = np.array([p[0] for p in places])
    house, _ = fronts.house_at(xy, HOUSE_REACH)
    for i, (_, g, *_) in enumerate(places):
        if g is not None:
            house[i] = main_house(fronts, g)
    of = houses_of_addresses(fronts)
    to_next_door(fronts, places, house, of)
    in_yard = to_the_street(fronts, places, house, of)
    to_open_parts(fronts, places, house)
    ok = inside_zone(xy[:, 0], xy[:, 1])
    crowd = np.bincount(house[(house >= 0) & ok], minlength=len(fronts.ids))
    size = shapely.area(fronts.polys)
    door_at = {}
    for i, d in enumerate(doors):
        door_at.setdefault((d["building"], int(d["edge"])), []).append(i)
    count = collections.Counter()
    rows, open_air, seen = [], [], set()
    order = sorted(np.flatnonzero(ok), key=lambda i: (places[i][1] is None, -IMPORTANCE[places[i][2]]))
    for i in order:
        q, g, kind, t, _ = places[i]
        name = t.get("name", t.get("brand", t.get("operator", "")))
        h = house[i]
        floor = None if g is not None and h >= 0 and g.area > WHOLE_HOUSE * size[h] else floor_of(t)          # level=6 of a whole mall says how many floors it has
        layer = T.number(t.get("layer", "0").split(";")[0], 0)
        if h < 0:
            if (floor or 0) < 0 or layer < 0 or t.get("location") == "underground":
                count["underground"] += 1
            elif g is None:
                open_air.append(i)
            continue
        if name and (h, name) in seen:
            count["twice"] += 1
            continue
        s, u0, u1 = place_on_wall(fronts, h, q, g, kind, t.get("addr:street"), size[h], doors, door_at)
        if s < 0:
            count["no_wall"] += 1
            continue
        crowded, mall = crowd[h] >= CROWDED, fronts.use[h] == "retail"
        depth = float(np.hypot(*(fronts.point(s, np.clip(q_on(fronts, s, q), u0, u1)) - q)))
        if g is None and crowded and size[h] > LARGE and depth > (NEAR_WALL if mall else NEAR_WALL_HOME) and kind not in AT_THE_DOOR:
            count["inside"] += 1
            continue
        if (floor or 0) <= -2 or floor is not None and floor >= 1 and kind not in FOOD | PLATE and crowded and mall:
            count["upstairs"] += 1
            continue
        if name:
            seen.add((h, name))
        plate = kind in PLATE and g is None or (floor or 0) >= 1 or i in in_yard and kind not in AT_THE_DOOR
        want = PLATE_WIDTH if plate else WIDTH[kind] if g is None else np.clip(1.1 * np.sqrt(min(g.area, size[h])), 0.7 * WIDTH[kind], 2.2 * WIDTH[kind])
        if g is not None and g.area <= WHOLE_HOUSE * size[h] and u1 > u0:
            want = np.clip(u1 - u0, MIN_WIDTH, 2.2 * WIDTH[kind])
        if places[i][4] in WIDE_FRONTS:
            want, ln = WIDE_FRONTS[places[i][4]], fronts.on_wall(s, q)[1]
            u0 = float(np.clip((u0 + u1 - want) / 2, 0.0, max(ln - want, 0.0)))
            u1 = min(u0 + want, ln)
        rows.append((s, u0, u1, float(want), kind, i, floor or 0, plate, name))
    print(f"{len(rows)} places on walls, {len(open_air)} in the open, left out:", dict(count))
    return pack_walls(fronts, places, rows, doors, door_at), open_air


def q_on(fronts, s, q):
    """Metre of the wall of a sample that is nearest to a point."""
    return fronts.on_wall(s, q)[0]


def place_on_wall(fronts, h, q, g, kind, street, size, doors, door_at):
    """Where a place is on the walls of its house: (sample, from, to in metres along the wall); sample -1 if there is no open wall.  From and to are equal where the map knows the
    very place; of an area they are the ends of the wall that it touches."""
    if g is not None and g.area > WHOLE_HOUSE * size:              # the whole house: at its main door when known, else anywhere on its best front
        s, door = main_front(fronts, h, street, doors, door_at)
        if s < 0:
            return s, 0.0, 0.0
        at, ln = fronts.on_wall(s, fronts.xy[s])
        return (s, door, door) if door is not None else (s, 0.0, ln)
    touched = stretch(fronts, h, g, street) if g is not None else None
    if touched:
        s, u0, u1 = touched
    else:
        s = fronts.wall_for(h, q, street)
        if s < 0:
            return s, 0.0, 0.0
        u0 = u1 = q_on(fronts, s, q)
    if kind in AT_THE_DOOR:                                         # the nearest entrance on this wall, a main one first
        near = [(doors["kind"][i], abs(doors["along"][i] - (u0 + u1) / 2), float(doors["along"][i])) for i in door_at.get((fronts.ids[h], int(fronts.edge[s])), ())
                if doors["kind"][i] <= 1 and u0 - DOOR_OF < doors["along"][i] < u1 + DOOR_OF]
        if near:
            u0 = u1 = min(near)[2]
    return s, u0, u1


def stretch(fronts, h, g, street):
    """The stretch of wall that the outline of a place touches: (sample, from, to), None if it lies inside of the house.  Of several walls the longest one that sees the street of the address."""
    k = fronts.of(h)
    if not len(k):
        return None
    cost = fronts.wall_cost(k, street)
    _, first = np.unique(fronts.edge[k], return_index=True)
    walls = shapely.linestrings(np.stack([fronts.a[k[first]], fronts.b[k[first]]], 1))
    best = None
    for f, part in zip(first, shapely.intersection(walls, shapely.buffer(g, TOUCH))):
        if part.length < TOUCHED:
            continue
        u = [fronts.on_wall(k[f], p)[0] for p in shapely.get_coordinates(part)]
        u0, u1 = min(u), max(u)
        on = np.flatnonzero((fronts.edge[k] == fronts.edge[k[f]]) & (fronts.at[k] > u0 - 1.5) & (fronts.at[k] < u1 + 1.5))
        if not len(on):
            continue
        value = min(u1 - u0, 12.0) - cost[on].min()
        if best is None or value > best[0]:
            best = value, int(k[on[(cost[on] + 0.01 * np.abs(fronts.at[k[on]] - (u0 + u1) / 2)).argmin()]]), u0, u1
    return best[1:] if best else None


def main_front(fronts, h, street, doors, door_at):
    """The front of a whole house: (sample, metre of the main door or None).  The main door on the wall that is least unlikely (Fronts.wall_cost) and nearest to a street, else the longest wall at the street."""
    k = fronts.of(h)
    if len(k) == 0:
        return -1, None
    cost, best = fronts.wall_cost(k, street), None
    for e in np.unique(fronts.edge[k]):
        on = np.flatnonzero(fronts.edge[k] == e)
        for i in door_at.get((fronts.ids[h], int(e)), ()):
            if doors["kind"][i] == 0:
                j = on[np.abs(fronts.at[k[on]] - doors["along"][i]).argmin()]
                key = (cost[j] + 0.1 * min(fronts.dist[k[j]], 80.0), abs(fronts.at[k[j]] - np.mean(fronts.at[k[on]])))
                if best is None or key < best[0]:
                    best = key, int(k[j]), float(doors["along"][i])
    if best:
        return best[1:]
    kk = k[cost <= cost.min() + ONLY_PATH]
    edges, n = np.unique(fronts.edge[kk], return_counts=True)
    near = np.array([fronts.dist[kk][fronts.edge[kk] == e].min() for e in edges])
    kk = kk[fronts.edge[kk] == edges[(n * 3.0 - 0.5 * np.minimum(near, 60)).argmax()]]
    return int(kk[len(kk) // 2]), None


def pack_walls(fronts, places, rows, doors, door_at):
    """The records of the places; width: as much as the neighbours on the same wall leave."""
    walls = {}
    for r in rows:
        walls.setdefault((int(fronts.house[r[0]]), int(fronts.edge[r[0]])), []).append(r)
    out = []
    for (h, e), rs in walls.items():
        ds = [doors[i] for i in door_at.get((fronts.ids[h], e), ()) if doors["kind"][i] in (0, 1, 4)]
        ln = fronts.on_wall(rs[0][0], fronts.xy[rs[0][0]])[1]
        x = np.array([(r[1] + r[2]) / 2 for r in rs] + [d["along"] for d in ds], float)
        want = np.array([r[3] for r in rs] + [d["width"] for d in ds], float)
        least = np.minimum(np.array([MIN_WIDTH] * len(rs) + [d["width"] for d in ds], float), want)
        rank = np.array([IMPORTANCE[r[4]] + 5 * bool(r[8]) for r in rs] + [200] * len(ds), float)
        _, width = share_wall(x, least, want, rank, ln)
        for r, at, w in zip(rs, x, width):
            s, u0, u1, _, kind, i, floor, plate, name = r
            t, m = places[i][3], float(np.clip(at, min(MARGIN, ln / 2), max(ln - MARGIN, ln / 2)))
            p, u = fronts.point(s, m), fronts.normal[s]
            boost = 8 * ("wikidata" in t) + 6 * ("wikipedia" in t)
            out.append((p[0], p[1], np.arctan2(u[1], u[0]), max(w, MIN_WIDTH / 2), kind, min(IMPORTANCE[kind] + boost, 100), np.clip(floor, -5, 60), plate,
                        t.get("outdoor_seating", "no") in SEATING, 0, name, brand_of(t), fronts.ids[h], e, m, u0, u1, places[i][4]))
    return np.array(out, SHOP)


def fix_kiosks(layers, places, open_air):
    """Places in the open: small huts that open towards the nearest way."""
    ways = [(p, t) for _, p, _, t in O.load("lines") if "highway" in t and not T.is_underground(t)]
    tree = shapely.STRtree([shapely.LineString(p) for p, _ in ways])
    names = list(KINDS)
    rows = []
    for i in open_air:
        q, _, kind, t, _ = places[i]
        if not any(k in t for k in KIOSK_KEYS) or kind in PLATE or names[kind] in (
                "car_service", "car", "museum", "school", "church", "theatre", "university", "hospital", "government", "bath", "gym", "vacant", "mall", "hotel"):
            continue
        w, d = KIOSK_SIZE.get(names[kind], KIOSK_DEFAULT)
        k = tree.nearest(shapely.Point(q))
        line = tree.geometries[k]
        to = np.array(line.interpolate(line.project(shapely.Point(q))).coords[0]) - q
        if np.hypot(*to) < 0.5:
            c = np.array(line.interpolate(line.project(shapely.Point(q)) + 1).coords[0]) - q
            to = np.array([-c[1], c[0]])
        rows.append((q[0], q[1], np.arctan2(to[1], to[0]), w, d, kind, t.get("name", ""), 0))
    a = np.array(rows, KIOSK)
    xy, free = T.settle(layers, np.column_stack([a["e"], a["n"]]), KIOSK_CLEAR)
    free &= np.hypot(xy[:, 0] - a["e"], xy[:, 1] - a["n"]) < 5
    free &= shapely.contains_xy(O.playable(), xy[:, 0], xy[:, 1])
    a["e"], a["n"] = xy.T
    a = a[free]
    keep = np.ones(len(a), bool)
    for i, j in cKDTree(np.column_stack([a["e"], a["n"]])).query_pairs(4.5):
        if keep[i] and keep[j]:
            keep[j] = False
    a = a[keep]
    print(f"{len(a)} kiosks, {int((~free).sum())} could not be placed")
    return a


def set_tables(layers, shops, doors, rng):
    """Tables on the pavement in front of places with seats outside, and in mapped seating areas."""
    ax = np.column_stack([np.cos(shops["dir"]), np.sin(shops["dir"])])
    base = np.column_stack([shops["e"], shops["n"]]).astype(float)
    has = np.flatnonzero((shops["tables"] > 0) & (np.abs(shops["floor"]) < 1))
    free = np.full(len(shops), 12.0)
    for name in ("drive", "track", "house", "water"):
        free[has] = np.minimum(free[has], rays(layers[name], base[has] + 0.5 * ax[has], ax[has], 12.0) + 0.5)
    rows = []
    for i in has:
        depth = min(free[i] - WALK_FREE, TERRACE_DEPTH[1])
        if depth < TERRACE_DEPTH[0]:
            continue
        u, v = ax[i], np.array([-ax[i, 1], ax[i, 0]])
        color = rng.choice(len(UMBRELLAS), p=UMBRELLA_SHARE)
        umbrella = depth > 1.8 and rng.random() < 0.75
        across = max(1, int(min(shops["width"][i] + 1.0, 11.0) // TABLE_STEP))
        for r in range(max(1, int(depth // TABLE_STEP))):
            for c in range(across):
                if across > 2 and c == across // 2 and r == 0:
                    continue    # the way to the door
                p = base[i] + u * (0.35 + TABLE_STEP * (r + 0.5)) + v * ((c - (across - 1) / 2) * TABLE_STEP)
                rows.append((p[0], p[1], np.arctan2(u[1], u[0]), 4 if depth > 1.8 else 2, umbrella and (r + c) % 2 == 0, color, i))
    seating = [g for _, g, t in O.load("areas") if t.get("leisure") == "outdoor_seating" and g.area < 1500]
    for g in seating:
        e0, n0, e1, n1 = g.bounds
        color = rng.choice(len(UMBRELLAS), p=UMBRELLA_SHARE)
        x, y = np.meshgrid(np.arange(e0 + 1, e1, 2.1), np.arange(n0 + 1, n1, 2.1))
        inside = shapely.contains_xy(shapely.buffer(g, -0.7), x.ravel(), y.ravel())
        rows += [(px, py, 0.0, 4, (k % 2) == 0, color, -1) for k, (px, py) in enumerate(zip(x.ravel()[inside], y.ravel()[inside]))]
    a = np.array(rows, TABLE)
    xy = np.column_stack([a["e"], a["n"]]).astype(float)
    ok = shapely.contains_xy(O.playable(), xy[:, 0], xy[:, 1])
    for name, clear in (("house", 0.35), ("drive", 0.9), ("track", 1.2), ("water", 0.6)):
        d, *_ = layers[name].nearest(xy, 2.0)
        ok &= d > clear
    ok &= cKDTree(F.posts()).query(xy)[0] > 0.85
    main = doors[doors["kind"] <= 1]
    ok &= cKDTree(np.column_stack([main["e"], main["n"]])).query(xy)[0] > 1.7
    a, xy = a[ok], xy[ok]
    keep = np.ones(len(a), bool)
    for i, j in sorted(cKDTree(xy).query_pairs(1.45)):
        if keep[i] and keep[j]:
            keep[j] = False
    a = a[keep]
    print(f"{len(a)} tables for {len(np.unique(a['place']))} places, {len(has)} have seats outside")
    return a


def build():
    t0 = time.time()
    rng = np.random.default_rng(zlib.crc32(b"tables"))
    layers, _ = T.load()
    fronts = Fronts()
    zone = O.playable()
    inside = lambda e, n: shapely.contains_xy(zone, e, n)
    doors = fix_doors(fronts, inside)
    places = gather(fronts)
    shops, open_air = fix_places(fronts, places, doors, inside)
    kiosks = fix_kiosks(layers, places, open_air)
    tables = set_tables(layers, shops, doors, rng)
    with open(OUT, "wb") as f:
        pickle.dump({"shop": shops, "door": doors, "kiosk": kiosks, "table": tables}, f, protocol=5)
    c = np.bincount(shops["kind"], minlength=len(KINDS))
    print({k: int(c[v]) for k, v in KIND_CODE.items() if c[v]})
    print("width of the fronts, percentiles 5 25 50 75 95:", np.round(np.percentile(shops["width"][shops["plate"] == 0], [5, 25, 50, 75, 95]), 1), f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    sys.exit(build())
