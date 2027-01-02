"""Corrections by hand for single buildings: what is known about them and what OpenStreetMap and the rules get wrong.

TAGS: id of an outline or of a piece -> tags that are added to those of OSM before anything is estimated (None takes a tag away). The keys are
those of OSM. "model:style" is the only one of our own: it sets the style code directly. Every group says how the facts are known.
FIXES: id of an outline or of a piece -> values that replace those of the finished model.
Houses that were designed with their photograph open get its storeys here too (facade_designs.py).
"""

import facade_designs

HALL = {"building": "industrial", "model:style": "industrial_brick"}
FLATS, OFFICE, BOX = {"model:style": "new_res"}, {"model:style": "new_office"}, {"model:style": "box"}

TAGS = {
    # Railway works of 1886, now the studios of the Opera (opera.hu, "Eiffel"), and the diesel hall beside them.
    "w254600693": {**HALL, "start_date": "1886"}, "w254600760": {"building": "industrial", "model:style": "industrial_shed"},
    # Halls of a bus terminus: the map calls them shelters of a stop and building=yes; they have a roof on posts and no walls.
    "w772766884": {"building": "roof"}, "w772766885": {"building": "roof"},
    # MVM Dome: highest point 40.5 m (schell.eu, reference page of the arena). The roof is a flat dome.
    "w1013593495": {"height": "40.5", "roof:shape": "dome", "roof:height": "9", "model:style": "box"},
    # Old buildings that a modern name or use hides.
    "w24051069": {"start_date": "1918", "model:style": "palace"},                   # Adria palace of 1918, now a hotel
    "r6888243": {"start_date": "1897", "model:style": "palace"},                    # Statistical Office
    "w1251095752": {"model:style": "palace", "roof:shape": "hipped"},              # palace of Archduke Joseph, being rebuilt after the old one
    "w254219896": HALL,                                                              # Ganz works
    "w31875354": {"model:style": "slab60"},                                          # hall of residence of the 1970s
    "w681986337": {"model:style": "slab60"},                                         # tower of the medical university, 1970s
    "w114465303": {"model:style": "slab60"}, "w114465304": {"model:style": "slab60"},      # pension office of the 1970s
    # Old houses in the Castle (Tarnok utca 12 to 16) and in Obuda (Fo ter 3 is the town hall of about 1900). General knowledge.
    "w323479223": {"model:style": "baroque"}, "w323479219": {"model:style": "baroque", "roof:shape": "gabled"}, "w323479222": {"model:style": "baroque", "roof:shape": "gabled"},
    "r3387927": {"model:style": "eclectic", "roof:shape": "hipped"}, "w252574713": {"model:style": "baroque"}, "w252574717": {"model:style": "baroque"},
    # New offices, shops and hotels, general knowledge of the city and the names of the buildings.
    "w589649368": OFFICE, "w589649367": OFFICE, "r11998615": OFFICE, "w302655442": OFFICE, "w250892710": OFFICE, "w1214642410": OFFICE, "r3834969": OFFICE, "w304203286": OFFICE, "w259003519": OFFICE,
    "w308551954": {**OFFICE, "start_date": "2011"}, "w234727985": {**OFFICE, "start_date": "1990"}, "w50847962": OFFICE, "r3360097": OFFICE, "w519696082": OFFICE, "w1239463322": OFFICE,
    "w209570447": OFFICE, "w356631244": OFFICE, "w354762143": OFFICE, "w129283768": OFFICE, "w268362233": OFFICE, "r1667500": OFFICE, "w131694234": OFFICE, "w600818312": OFFICE,
    "w183325352": OFFICE, "w1113536209": OFFICE, "w1255349546": OFFICE, "w158956047": OFFICE, "r17564396": OFFICE, "w1441843120": OFFICE, "w393189133": {**OFFICE, "building:levels": "8"},
    "w129389241": BOX, "w536754677": BOX, "w185156235": BOX, "w26836958": BOX, "w1426371705": BOX,
    # New blocks of flats without a date, some still being built. Storeys of Parkville: the neighbouring blocks of the same quarter.
    "w1117174526": FLATS, "w1425537981": FLATS, "w1425537972": FLATS, "w287627023": FLATS, "w797587914": FLATS, "w775040054": FLATS, "w223661603": FLATS, "w191640651": FLATS, "w293113235": FLATS,
    "w1232246531": FLATS, "w132049741": FLATS, "w1356646178": FLATS, "w1448276527": FLATS, "w1356646176": FLATS, "w261043896": FLATS, "w1178573080": FLATS, "w1156699401": FLATS, "w1156699020": FLATS,
    "r7262402": FLATS, "r3457906": FLATS, "w539708577": {**FLATS, "building:levels": "8"}, "w1337342361": {**FLATS, "building:levels": "8"}, "w1163868528": {"construction": "apartments", **FLATS}}

FIXES = {
    # Two houses of the experimental estate of 1931, where all houses have two storeys.
    "w491732442": {"eave": 6.2, "levels": 2}, "w491732443": {"eave": 6.2, "levels": 2},
    # The shaft of the radio tower ends under its platform in OSM (100 m). The platform (100 to 120 m) is drawn around it, so the shaft must fill the hole.
    "w188139144/w188139147": {"eave": 120.0},
    # Castle Hill.  General knowledge: the Red Cross house (Disz ter 1) and the High Command (Disz ter 17) were rebuilt after 2020 as they stood about 1900; the others are old
    # houses about whose style the map says nothing, in streets where nearly all are baroque.  Real houses of the 1960s and 1970s there have a year on the map and stay as they are.
    "r165911": {"style": "palace", "levels": 4}, "r17222009": {"style": "palace", "levels": 3},
    "w250072961": {"style": "baroque", "levels": 2}, "w250066961": {"style": "baroque", "levels": 3}, "w250067621": {"style": "baroque", "levels": 3}, "w323820001": {"style": "baroque", "levels": 3},
    "w323476583": {"style": "baroque", "levels": 3}, "w250070600": {"style": "baroque", "levels": 3}, "w250066083": {"style": "baroque", "levels": 3}, "w313357010": {"style": "baroque"},
    # Houses beside a landmark, measured in photographs with the landmark as the scale: Andrassy ut 37 and 41 (2023, left and right of number 39; the map knows only four storeys) and
    # Rumbach Sebestyen utca 9 (2025, right of the synagogue).  Rakoczi ut 16 (2017): ledge under its set-back top floor, one metre under the slab of number 18.
    "r1791828": {"eave": 21.8}, "r1783332": {"eave": 22.0}, "r3483716": {"eave": 13.1, "levels": 3}, "w259308692": {"eave": 25.7, "levels": 7},
    "r3515367": {"eave": 24.0},                                                      # Rakoczi ut 19, right of the Urania, measured beside it
}


def complain(what, unused):
    if unused:
        raise ValueError(f"{what} for buildings that do not exist: {sorted(unused)}")


def patch(pieces):
    """Put TAGS on the pieces. Height and roof of an outline do not go to its parts, which have their own."""
    unused = set(TAGS)
    for p in pieces:
        for key in {p["parent"], p["id"]} & TAGS.keys():
            unused.discard(key)
            merged = lambda old: {k: v for k, v in {**old, **TAGS[key]}.items() if v is not None}
            p["tags"] = merged(p["tags"])
            if p["piece"] != "part" or key == p["id"]:
                p["own"] = merged(p["own"])
    complain("tags", unused)
    return pieces


def apply(buildings, parents):
    """Write FIXES into the finished list."""
    unused = set(FIXES)
    for b, parent in zip(buildings, parents):
        for key in {parent, b["id"]} & FIXES.keys():
            b.update(FIXES[key])
            unused.discard(key)
    complain("corrections", unused)
    for b in buildings:                                             # storeys counted on a photograph by whoever designed the house
        if b["id"] in facade_designs.designs():
            b["eave"], b["levels"] = facade_designs.raised(facade_designs.designs()[b["id"]], b)
