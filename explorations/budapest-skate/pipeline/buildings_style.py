"""Step 6 of the building model: use, period, style and year of every piece.

Order of trust: tags of the building, the land use around it, dated neighbours, and last the building history of the quarter
(buildings_quarters.py) together with the form of the footprint, the number of storeys and Urban Atlas.
Buildings with the same outline close to each other (twins, buildings_shape.py) get the same period.
Writes BUILD/buildings_cache/style.pkl: dict of arrays in the order of geom.pkl
  use, style (strings), year (known year or 0), period (E M S L N), sure (share of the best period, 1 when the year is known), levels (known or estimated),
  estate (index into ESTATES or -1), group (pieces with the same number are twins or sections of one row and look alike)
Test: python buildings_style.py test   (periods of dated buildings, estimated without their own date)
"""
import collections
import pickle
import re
import sys
import zlib

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import STRtree

import buildings_geom
import buildings_guess
import buildings_osm
import buildings_quarters as history
import buildings_shape
import buildings_sources
import facade_rules

OUT = buildings_osm.CACHE / "style.pkl"
PERIODS = history.PERIODS
LAST_YEAR = np.array([1919, 1945, 1960, 1990, 2100])
ESTATE_PERIOD = [int(np.searchsorted(LAST_YEAR, (first + last) // 2)) for _, _, first, last, *_ in history.ESTATES]
YEAR_KEYS = ("start_date", "construction_date", "building:start_date", "year_of_construction", "year_built")
SHED_AREA = 45.0
PALACE_AREA = 1500.0     # m2, a free-standing public building of the time before 1920 above this is a palace; of 13 others with more than 700 m2 photographs show none as a palace
VILLA_LEVELS, VILLA_AREA = 4.6, (120.0, 700.0)               # free-standing houses in the villa streets of the inner city: 12 of 13 on photographs
DWELLED = {"apartments", "house", "public", "hotel", "office", "retail"}
MALL_AREA = 1200.0       # m2, shops above this are malls or department stores
HALL_AREA, HALL_INRADIUS, HALL_HEIGHT = 450.0, 7.5, 9.5      # an untagged building larger, deeper and lower than this is no dwelling but a hall, a school or a shop
WIDE_HALL = 20.0         # m, inradius above which a building of up to three storeys is a hall whatever its use
FLATS_HOUSE, FLATS_HEIGHT = 4.5, 15.0      # storeys or metres above which a "house" is a block of flats
TERRACE_AREA = 30.0
FREE = 0.12              # share of the wall that touches neighbours below which a house counts as free-standing

USE = {
    "apartments": "apartments residential dormitory block flats barracks",
    "house": "house detached semidetached_house terrace bungalow villa farm cabin allotment_house static_caravan ger farmhouse houseboat semi",
    "garage": "garage garages carport parking",
    "industrial": "industrial warehouse factory manufacture storage_tank silo hangar works workshop storage digester brewery depot tank cooling_tower chimney",
    "retail": "retail supermarket commercial kiosk mall shop market market_hall store restaurant pub fuel gas_station bank cafe fast_food pavilion",
    "office": "office offices",
    "hotel": "hotel hostel motel guest_house",
    "church": "church cathedral chapel synagogue mosque monastery temple basilica religious convent shrine bell_tower presbytery parish",
    "public": "public school university college kindergarten hospital government civic museum library theatre fire_station police courthouse townhall childcare "
              "clinic castle palace community_centre research education gatehouse prison crematorium mortuary healthcare cinema concert_hall arts_centre embassy bath spa",
    "transport": "train_station transportation station signal_box tram_station metro_station ferry_terminal roundhouse bus_station",
    "sport": "sports_hall sports_centre stadium grandstand riding_hall pavilion_sport swimming_pool gym ice_rink sport boathouse tennis_hall changing_room bleachers",
    "other": "shed hut service greenhouse roof canopy ruins tower water_tower transformer_tower guardhouse container bridge toilets bunker barn stable sty cowshed "
             "farm_auxiliary conservatory pergola gazebo shelter tent outbuilding substation utility pumping_station collapsed air_shaft ventilation_shaft storage_shed",
}
USE_OF = {v: use for use, values in USE.items() for v in values.split()}
USE_OF_AMENITY = {"public": "school university college kindergarten hospital clinic police fire_station townhall theatre library arts_centre community_centre courthouse prison "
                            "social_facility public_bath museum childcare doctors nursing_home research_institute music_school post_office cinema",
                  "church": "place_of_worship monastery", "retail": "restaurant fast_food pub cafe bar fuel car_wash marketplace pharmacy bank nightclub",
                  "transport": "bus_station ferry_terminal", "garage": "parking"}
USE_OF_AMENITY = {v: use for use, values in USE_OF_AMENITY.items() for v in values.split()}
SMALL_THINGS = {"shed", "hut", "container", "guardhouse", "toilets", "carport", "garage", "service", "shelter", "gazebo", "outbuilding", "kiosk", "barn", "substation", "pergola", "canopy"}
# Names that builders and landlords give, and how much they add to the logarithm of "after 1990" (from the 818 named and dated buildings of the core).
NEW_NAMES = [(re.compile(r"lakópark|residence|rezidencia|metrodom|cordia|homes|társasház|office|business|garden|park$|green|point|corner", re.I), 4.0),
             (re.compile(r"irodaház|plaza|terrace|terasz|city|hotel|tower|center|központ$|ütem", re.I), 1.5)]
AREAS = {"school": ("amenity", {"school", "kindergarten", "university", "college", "childcare"}), "hospital": ("amenity", {"hospital", "clinic", "social_facility", "nursing_home"}),
         "sport": ("leisure", {"sports_centre", "stadium", "pitch", "water_park", "horse_riding", "golf_course", "swimming_area"}), "worship": ("amenity", {"place_of_worship", "monastery"}),
         "industrial": ("landuse", {"industrial", "farmyard", "landfill", "quarry"}), "retail": ("landuse", {"retail"}), "commercial": ("landuse", {"commercial"}),
         "railway": ("landuse", {"railway"}), "military": ("landuse", {"military"}), "garages": ("landuse", {"garages"}), "allotments": ("landuse", {"allotments", "orchard", "vineyard"}),
         "zoo": ("tourism", {"zoo", "theme_park"}), "cemetery": ("landuse", {"cemetery"}), "greenhouse": ("landuse", {"greenhouse_horticulture", "plant_nursery"}),
         "construction": ("landuse", {"construction"})}


# ---------------------------------------------------------------------------------------------- what is known

def year(tags):
    """Year in which the building was finished, 0 if it is not given exactly enough."""
    text = next((tags[k] for k in YEAR_KEYS if tags.get(k)), "")
    years = [int(x) for x in re.findall(r"(?<!\d)(1\d{3}|20[0-3]\d)(?!\d)", text)]
    if ".." in text and len(years) == 2:
        return years[1]
    if re.search(r"\d{3}0s", text):
        return int(re.search(r"(\d{3})0s", text)[1]) * 10 + 5
    return years[0] if years else 0


def in_areas(points):
    """For every point the set of kinds of areas (AREAS) it lies in, as a dict of masks."""
    land = buildings_osm.load()["landuse"]
    out = {}
    for kind, (key, values) in AREAS.items():
        g = np.array([x["geom"] for x in land if x["tags"].get(key) in values], dtype=object)
        m = np.zeros(len(points), bool)
        m[np.unique(STRtree(g).query(points, predicate="within")[0])] = True
        out[kind] = m
    return out


def noise(ids, salt):
    """Number between 0 and 1 that depends only on the id."""
    return np.array([zlib.crc32(f"{salt}{i}".encode()) for i in ids]) / 2 ** 32


def use_of(tags, s, height, levels, inside, k, kind, estate):
    """Use of one piece. kind: that of the quarter, estate: inside a housing estate."""
    area = s["area"][k]
    b = tags.get("building")
    if b in (None, "yes", "construction", "ruins"):
        b = tags.get("construction") if b == "construction" else tags.get("building:use") or tags.get("building:part") or b
    use = USE_OF.get(b)
    if use in ("other", "garage") and b != "roof" and area > 250:
        use = None                                             # a "service" or "shed" of this size is a hall
    if use == "public" and tags.get("amenity") == "place_of_worship":
        return "church"
    if use == "house" and (levels[k] > FLATS_HOUSE or height > FLATS_HEIGHT):
        return "apartments"
    if use:
        return "house" if use == "apartments" and b == "residential" and area < 260 and height < 9 else use
    for key, table in (("amenity", USE_OF_AMENITY), ("leisure", USE_OF), ("tourism", {"hotel": "hotel", "museum": "public", "gallery": "public", "hostel": "hotel"}), ("railway", USE_OF)):
        if tags.get(key) in table:
            return table[tags[key]]
    if tags.get("shop"):
        return "retail"
    if tags.get("healthcare"):
        return "public"
    if tags.get("office"):
        return "office"
    if tags.get("man_made") in ("works", "storage_tank", "silo", "chimney", "pumping_station", "water_works"):
        return "industrial"
    if tags.get("power") or tags.get("man_made"):
        return "other"
    if inside["garages"][k]:
        return "garage"
    if area < SHED_AREA and height < 6.5 and not (levels[k] >= 2) and "addr:housenumber" not in tags:
        return "garage" if 14 < area < 40 else "other"
    if inside["school"][k] or inside["hospital"][k]:
        return "public"
    if inside["worship"][k]:
        return "church" if tags.get("religion") else "public"
    if inside["zoo"][k]:
        return "public"
    if inside["sport"][k]:
        return "sport"
    if inside["industrial"][k] or inside["railway"][k]:
        return "industrial"
    if inside["retail"][k]:
        return "retail"
    if inside["commercial"][k]:
        return "office" if height > 9 else "industrial" if area > 300 else "retail"
    if inside["military"][k]:
        return "public"
    if inside["greenhouse"][k]:
        return "industrial"
    if area > HALL_AREA and s["inradius"][k] > HALL_INRADIUS and height < HALL_HEIGHT and kind != "b":
        return "public" if estate or kind in ("v", "h", "e") else "industrial"
    return "apartments" if height > 9.5 or area > 330 and height > 7.5 else "house"


# ---------------------------------------------------------------------------------------------- period

def estimated_levels(height, block):
    a, b = np.where(block, buildings_guess.OLD_BLOCK[0], buildings_guess.OTHER[0]), np.where(block, buildings_guess.OLD_BLOCK[1], buildings_guess.OTHER[1])
    return np.maximum((height - a) / b, 1)


# Share of houses of each period that have a certain form. Rough, but only the ratios within a line matter.
#                       E     M     S     L     N
FORM = {"yard":        (.34, .07, .05, .04, .12),       # courtyard closed on all sides
        "wings":       (.45, .22, .16, .10, .22),       # L, U or comb shape with neighbours
        "slab":        (.05, .12, .22, .45, .20),       # free-standing, long and regular, four storeys or more
        "tower":       (.01, .04, .05, .30, .22),       # free-standing, compact, seven storeys or more
        "plain":       (.15, .30, .35, .32, .24)}       # everything else
# E at 5 to 7 storeys is about half of the way from the dated houses of the map (.14, .035, .008) to what photographs show (142 of 174 houses with five storeys, 57 of 94 with six and 12 of 39
# with seven are from before 1920); old houses are photographed more often than plain ones, so not the whole way.
LEVELS = {1: (.20, .12, .10, .06, .04), 2: (.25, .28, .30, .16, .14), 3: (.26, .24, .28, .15, .20), 4: (.24, .18, .22, .16, .24), 5: (.18, .16, .14, .24, .16),
          6: (.06, .14, .06, .07, .13), 7: (.015, .10, .03, .05, .10), 8: (.002, .05, .02, .05, .07), 9: (.001, .02, .01, .05, .05), 10: (.0005, .01, .01, .12, .03)}
STOREY = {"mean": (4.9, 3.9, 3.8, 3.4, 3.5), "sd": (.85, .7, .7, .6, .6)}      # m, middle roof height divided by storeys
NEIGHBOUR = 2.5          # weight of a dated neighbour of the same size next door, compared with the knowledge about the quarter.  1.6, 2.5 and 4 do equally well (docs/another_city/scripts/style_test/readings.py)
# Share of the dated houses above 700 m2 whose wings are more than 20 m deep, for up to 3, 4-5, and 6 or more storeys.
DEEP = ((.49, .50, .44, .60, .76), (.29, .26, .20, .31, .65), (.35, .05, .30, .14, .70))
DEEP_AREA, DEEP_INRADIUS = 700.0, 10.0
DARK_INRADIUS, DARK = 12.5, (-3.0, -2.0, -1.5, 0, 0)          # flats 25 m deep without a courtyard: hardly any before 1960. Added to the logarithm
NOT_IN_2012, LOWER_IN_2012 = (0, 0, 0, 0, 3.4), (0, 0.5, 0, 1.2, 3.0)      # added to the logarithm, from the dated buildings above 9 m
TWIN_DATE = 3.0          # a dated twin, added to the logarithm
IN_ESTATE = 1.6          # schools, shops and surgeries inside a housing estate are mostly as old as the estate: added to the logarithm


def new_name(tags):
    """What the name says for "after 1990"."""
    if tags.get("building") == "construction":
        return NEW_NAMES[0][1]
    return max((weight for words, weight in NEW_NAMES if words.search(tags.get("name") or "")), default=0.0)


def periods(pieces, s, src, guess, levels, years, estate, use, seen):
    """Probability of each period for every piece. The year of a piece itself is not used, only those of its neighbours. seen: style of the pieces that are known from photographs, else None."""
    names = np.array([q["name"] for q in buildings_shape.quarters()] + [""])[s["quarter"]]
    prior = np.array([history.QUARTERS.get(n, history.DEFAULT)[0] for n in names], float) + 0.5
    prior /= prior.sum(1, keepdims=True)

    y = np.array(years)
    index = np.where(y > 0, np.searchsorted(LAST_YEAR, y), [PERIODS.index(PERIOD_OF[x]) if x in PERIOD_OF else 0 for x in seen])
    dated = np.flatnonzero(((y > 1800) | np.array([x in PERIOD_OF for x in seen])) & (s["area"] > 90))
    d, j = cKDTree(np.column_stack([s["e"], s["n"]])[dated]).query(np.column_stack([s["e"], s["n"]]), 13, workers=2)
    j = dated[j]
    w = np.exp(-d / 45) * np.exp(-np.log(s["area"][j] / s["area"][:, None]) ** 2 / 0.6) * (j != np.arange(len(y))[:, None])
    for p in range(5):
        prior[:, p] += NEIGHBOUR * (w * (index[j] == p)).sum(1)
    out = np.log(prior)

    free = s["contact"] < FREE
    regular = (s["fill"] > 0.8) & (s["inradius"] > 4) & (s["inradius"] < 9.5)
    form = np.where(s["yard"] > 15, "yard", np.where((s["fill"] < 0.75) & ~free & (s["area"] > 200), "wings",
                    np.where(regular & (s["contact"] < 0.4) & (s["length"] > 28) & (levels >= 4), "slab", np.where(free & (levels >= 7) & (s["length"] < 32), "tower", "plain"))))
    out += np.log(np.array([FORM[f] for f in form]))
    out += np.log(np.array([LEVELS[int(np.clip(round(v), 1, 10))] for v in levels]))
    have = np.isfinite(guess["levels"]) & (guess["levels"] >= 3) & (s["area"] > 100)
    ratio = guess["model"] / np.where(have, guess["levels"], 1)
    m, sd = np.array(STOREY["mean"]), np.array(STOREY["sd"])
    out += np.where(have[:, None], np.maximum(-0.5 * ((ratio[:, None] - m) / sd) ** 2, -4), 0)
    p = np.array(DEEP)[np.digitize(levels, (3.5, 5.5))]
    out += np.where((s["area"] > DEEP_AREA)[:, None], np.log(np.where((s["inradius"] > DEEP_INRADIUS)[:, None], p, 1 - p)), 0)
    dark = (s["inradius"] > DARK_INRADIUS) & (s["yard"] < 15) & np.isin(use, ["apartments", "house"])
    out += np.outer(dark, DARK)
    k = np.flatnonzero((estate >= 0) & (s["area"] > 250) & (s["contact"] < 0.3))
    out[k, [ESTATE_PERIOD[i] for i in estate[k]]] += IN_ESTATE

    share = src["ua_share"]
    height = np.where(np.isfinite(guess["laser"]), guess["laser"], guess["known"])
    new = (share < buildings_guess.NEW_SHARE) & (s["area"] > 200)          # Urban Atlas saw no building there in 2012 ...
    grown = ~new & (s["area"] > 150) & (height > 1.3 * src["ua_max"] + 3)    # ... or a much lower one
    out += np.outer(new, NOT_IN_2012) + np.outer(grown, LOWER_IN_2012)
    out[:, 4] += np.where(share > 0.5, -0.5, 0)
    flat = np.array([p["tags"].get("roof:shape") == "flat" for p in pieces])
    pitched = np.array([p["tags"].get("roof:shape") in ("gabled", "hipped", "half-hipped", "mansard", "gambrel") for p in pieces])
    out += np.outer(flat, np.log((.08, .7, .2, 1, 1))) + np.outer(pitched, np.log((1, .8, 1, .4, .5)))
    out[:, 4] += [new_name(p["tags"]) for p in pieces]
    a, b = buildings_shape.load_twins()
    group = buildings_shape.groups(a, b, len(y))
    count = np.bincount(group)
    out = np.column_stack([np.bincount(group, out[:, p]) / count for p in range(5)])[group]
    a, b = np.r_[a, b], np.r_[b, a]
    twin = np.column_stack([np.bincount(a, (y[b] > 0) & (index[b] == p), len(y)) for p in range(5)])
    out += TWIN_DATE * twin / np.maximum(twin.sum(1, keepdims=True), 1)
    out -= out.max(1, keepdims=True)
    out = np.exp(out)
    return out / out.sum(1, keepdims=True), names


# ---------------------------------------------------------------------------------------------- style

BY_PERIOD = {"E": "eclectic", "M": "modern30", "S": "socreal", "L": "slab60", "N": "new_res"}
PERIOD_OF = {**{style: p for p, style in BY_PERIOD.items()}, "secession": "E", "baroque": "E", "palace": "E", "panel": "L", "new_office": "N"}       # styles that tell the period
ART_NOUVEAU = re.compile("art_nouveau|secession|jugendstil", re.I)
# Share of secession among the houses from before 1920: up to four storeys, and higher.  Counted on photographs of 1,117 houses (none of the 156 that stay out of it): 71 of 732 low ones, 160 of 385 high ones.
SECESSION_SHARE, HIGH = (.10, .42), 4.5
# The same for quarters with ten low or seven high houses or more, or far from the average: (count + 10 average houses) / (number + 10).
SECESSION_SHARE_OF = {"Belső-Ferencváros": (.02, .42), "Belváros": (.04, .51), "Corvinnegyed": (.04, .32), "Csarnoknegyed": (.23, .51), "Erzsébetváros": (.06, .41), "Felhévíz": (.08, .24),
                      "Istvánmező": (.28, .60), "Krisztinaváros": (.15, .46), "Középső-Ferencváros": (.13, .34), "Ligettelek": (.25, .47), "Lipótváros": (.03, .46), "Lágymányos": (.09, .60),
                      "Naphegy": (.21, .47), "Palotanegyed": (.04, .24), "Szentimreváros": (.47, .58), "Terézváros": (.05, .17), "Tisztviselőtelep": (.15, .42), "Óhegy": (.20, .42), "Újlipótváros": (.09, .58)}
VERY_HIGH, SECESSION_BY_HEIGHT = 5.5, (.90, 1.28)                 # of the high ones those with five storeys have 0.9 times this share (86 of 250), those with more 1.28 times (74 of 135)
SECESSION_YEARS, SECESSION_SHARE_DATED = (1899, 1914), 0.54       # share among houses that are known to be from these years: 13 of 24


def secession_share(quarter, levels):
    """How many of the houses from before 1920 with so many storeys are secession, 0 to 1."""
    low, high = SECESSION_SHARE_OF.get(quarter, SECESSION_SHARE)
    return high * SECESSION_BY_HEIGHT[int(levels > VERY_HIGH)] if levels > HIGH else low


def style_of(k, use, period, tags, s, levels, year_, name, kind, inside, dice, brick, height):
    """Style code of one piece."""
    if "model:style" in tags:
        return tags["model:style"]
    area, free = s["area"][k], s["contact"][k] < FREE
    b, mast = tags.get("building"), buildings_geom.mast(tags)
    if mast in ("tower", "communications_tower"):
        old = 0 < year_ < 1900 or "historic" in tags or name == "Vár"
        return "baroque" if old else "church" if tags.get("tower:type") == "bell_tower" else "industrial_shed"
    if mast:
        return "industrial_brick" if mast in ("chimney", "water_tower") and tags.get("material") not in ("metal", "steel") else "industrial_shed"
    look = tags.get("building:architecture") or tags.get("architect:style") or ""
    if use == "church":
        return "church" if height > 7 or area > 90 else BY_PERIOD[period]
    if b in ("greenhouse", "conservatory") or inside["greenhouse"][k] and tags.get("building") == "yes" and area > 100:
        return "glasshouse"
    if use == "garage":
        return "box" if area > 700 else "shed"
    if b in SMALL_THINGS and area < 120 or use == "other" and area < 90:
        return "shed"
    if use == "industrial" or use == "other":
        if area < 60 and height < 5:
            return "shed"
        return "industrial_brick" if brick else "industrial_shed"
    if use == "transport":
        return ("palace" if area > 1500 else "eclectic") if period == "E" else "industrial_shed" if b == "roof" else BY_PERIOD[period] if period != "N" else "new_office"
    if use == "sport":
        return "box" if period != "E" else "palace"
    if s["inradius"][k] > WIDE_HALL and levels[k] < 3.6 and period != "E":
        return "box"
    if ART_NOUVEAU.search(look):
        return "secession"
    low = levels[k] < 2.6
    if use == "retail" and (low or height < 9) and not (period == "E" and not free):
        return "shed" if area < 40 else "box"
    if use == "retail" and area > MALL_AREA and period in "LN":
        return "box" if levels[k] < 5.5 else "new_office"
    early = 0 < year_ < 1800 or 0 < year_ < 1850 and levels[k] < 3.5
    old_row = use in DWELLED and not free and not year_ and levels[k] < history.OLD_LOW.get(name, 0) and (period == "E" or name in history.OLD_LOW_ALWAYS)
    if old_row or name == "Vár" and period == "E" and levels[k] < 3.7 or early:
        return "palace" if use == "public" and area > 900 else "baroque"
    if name in history.VILLA_BLOCKS and free and period in "EMS" and levels[k] < VILLA_LEVELS and VILLA_AREA[0] < area < VILLA_AREA[1] and use != "retail":
        return "villa"
    if use in ("public", "office", "hotel"):
        if free and kind == "v" and area < 600 and levels[k] < 3.6 and period in "EM":
            return "villa"
        if period == "E":
            return "palace" if use == "public" and free and area > PALACE_AREA else BY_PERIOD[period]
        return "new_office" if period == "N" else BY_PERIOD[period]
    if area < SHED_AREA and low and "addr:housenumber" not in tags:
        return "shed"
    if low and kind == "b" and period == "E" and not free:
        return "eclectic"                                      # low tenements between the high ones of Józsefváros and Ferencváros
    if low and area < 330 or use == "house" and levels[k] < 3.3:
        villa = free and area > 120 and period in "EM" and levels[k] > 1.6 and (kind == "v" or area > 200)
        return "villa" if villa else "house"
    if free and kind == "v" and period in "EM" and levels[k] < 3.6 and area < 700:
        return "villa"
    share = secession_share(name, levels[k]) if not year_ else SECESSION_SHARE_DATED if SECESSION_YEARS[0] <= year_ <= SECESSION_YEARS[1] else 0
    if period == "E" and dice < share:
        return "secession"
    return BY_PERIOD[period]


def in_estates(s, years):
    """Index of the housing estate in whose circle every piece lies, -1 outside. Dense blocks and buildings of another time are left out."""
    out, best = np.full(len(years), -1), np.full(len(years), np.inf)
    for i, (_, _, first, last, e, n, r) in enumerate(history.ESTATES):
        d = np.hypot(s["e"] - e, s["n"] - n) / r
        m = (s["cover150"] < 0.42) & (d < 1) & (d < best) & ((years == 0) | (years >= first - 4) & (years <= last + 4))
        out[m], best[m] = i, d[m]
    return out


def is_estate_block(s, levels, height, use):
    """Slabs, towers and rows of flats, the houses that an estate is made of."""
    like = (s["inradius"] > 3.8) & (s["inradius"] < 11.5) & (s["area"] > 110) & (levels >= 3.6) & (height > 10) & (s["yard"] < 15) & (s["fill"] > 0.5)
    like &= (levels > 6.5) | (s["length"] > 26) | (s["touching"] > 0)          # a small house with four storeys is no slab
    return like & np.isin(use, ["apartments", "house"])


def alike(style, s, year_):
    """Group numbers: twins of the same style, and touching pieces of the same style that are sections of a slab or houses of a terrace."""
    i, j, _ = buildings_shape.load_contacts()
    a, b = buildings_shape.load_twins()
    section = np.isin(style, ["panel", "slab60", "new_res", "new_office"]) | np.isin(style, ["house", "socreal"]) & (s["area"] > TERRACE_AREA)
    ratio = np.abs(np.log(s["area"][i] / s["area"][j]))
    row = section[i] & (ratio < np.where(np.isin(style[i], ["panel", "slab60"]), 1.1, 0.12))
    i, j = np.r_[i[row], a], np.r_[j[row], b]
    same = (style[i] == style[j]) & (np.abs(year_[i] - year_[j]) < 8)
    return buildings_shape.groups(i[same], j[same], len(style))


def seen_styles(pieces):
    """Style of every piece whose house was read from a photograph (facades_ref/seen_colours.txt), None for the others.  The photograph of one part speaks for all parts of a building."""
    seen = facade_rules.seen_houses()
    of = {p["parent"]: seen[i]["style"] for p in pieces for i in (p["parent"], p["id"]) if i in seen}
    return [of.get(p["parent"]) for p in pieces]


def build(pieces, s, src, guess, seen, own=True):
    """seen: seen_styles(pieces), evidence for the age of the houses around.  What a photograph shows goes before the rules; own=False leaves this out, to compare the rules with the photographs."""
    n = len(pieces)
    names = np.array([q["name"] for q in buildings_shape.quarters()] + [""])[s["quarter"]]
    kinds = np.array([history.QUARTERS.get(x, history.DEFAULT)[1] for x in names])
    block = np.isin(names, list(buildings_guess.INNER)) & (s["contact"] > buildings_guess.BLOCK_CONTACT)
    height = np.where(np.isfinite(guess["known"]), guess["known"], np.where(np.isfinite(guess["laser"]), guess["laser"], guess["model"]))
    known_levels = guess["levels"]
    levels = np.where(np.isfinite(known_levels), known_levels, estimated_levels(height, block))
    points = shapely.point_on_surface(np.array([p["poly"] for p in pieces], dtype=object))
    inside = in_areas(points)
    years = np.array([year(p["tags"]) for p in pieces])
    estate = in_estates(s, years)
    use = np.array([use_of(p["tags"], s, height[k], known_levels, inside, k, kinds[k], estate[k] >= 0) for k, p in enumerate(pieces)], dtype=object)
    prob, _ = periods(pieces, s, src, guess, levels, years, estate, use, seen)
    best = prob.argmax(1)
    estate = np.where(is_estate_block(s, levels, height, use), estate, -1)
    best[estate >= 0] = [ESTATE_PERIOD[i] for i in estate[estate >= 0]]
    known_year = years > 0
    best[known_year] = np.searchsorted(LAST_YEAR, years[known_year])
    sure = np.where(known_year, 1, prob[np.arange(n), best])
    period = np.array(list(PERIODS))[best]

    ids = [p["parent"] for p in pieces]
    dice = noise(ids, "secession")
    material = [p["tags"].get("building:material") for p in pieces]
    old_works = np.isin(names, list(history.OLD_INDUSTRY))
    brick = noise(ids, "brick") < np.where(np.isin(period, ["E", "M"]) & known_year, .85, np.where(old_works, .42, .12)) * np.where(s["inradius"] > 14, .3, 1)
    brick = np.array([m == "brick" or b and m in (None, "plaster", "stone") for m, b in zip(material, brick)])
    style = np.array([style_of(k, use[k], period[k], p["tags"], s, levels, years[k], names[k], kinds[k], inside, dice[k], brick[k], height[k]) for k, p in enumerate(pieces)], dtype=object)
    for k in np.flatnonzero(estate >= 0):
        style[k] = history.ESTATES[estate[k]][1]
    # free-standing slabs and towers of the period 1961-1990 outside the listed estates
    tall = (style == "slab60") & (s["contact"] < 0.4) & (use == "apartments") & (levels >= 8.5) & (s["cover150"] < 0.4)
    style[tall] = "panel"

    if own:
        style = np.array([look or guessed for look, guessed in zip(seen, style)], dtype=object)

    # All parts of one building look alike: the largest one decides.
    group = collections.defaultdict(list)
    for k, i in enumerate(ids):
        group[i].append(k)
    for members in group.values():
        if len(members) > 1:
            m = max(members, key=lambda k: s["area"][k] * height[k])
            for k in members:
                use[k], style[k], period[k], sure[k] = use[m], style[m], period[m], sure[m]
                years[k] = years[k] or years[m]
    return {"use": use, "style": style, "year": years, "period": period, "sure": sure, "levels": levels, "estate": estate, "group": alike(style, s, years)}


def test(pieces, s, src, guess):
    """How often is the period of a dated building in the core estimated rightly from everything but its own date?"""
    blind = [{**p, "tags": {k: v for k, v in p["tags"].items() if k not in YEAR_KEYS}} for p in pieces]
    years = np.array([year(p["tags"]) for p in pieces])
    dated = (years > 1700) & (s["area"] > 90) & np.array([p["zone"] == "core" for p in pieces])
    known = guess["levels"]
    levels = np.where(np.isfinite(known), known, estimated_levels(guess["model"], np.isin(np.array([q["name"] for q in buildings_shape.quarters()] + [""])[s["quarter"]], list(buildings_guess.INNER))))
    prob, _ = periods(blind, s, src, guess, levels, years, in_estates(s, np.zeros(len(years))), load()["use"], seen_styles(pieces))
    true, best = np.searchsorted(LAST_YEAR, years), prob.argmax(1)
    table = np.zeros((5, 5), int)
    np.add.at(table, (true[dated], best[dated]), 1)
    print("rows: true period, columns: estimate", *PERIODS)
    for name, row in zip(PERIODS, table):
        print(name, row)
    near = np.abs(true - best)[dated] <= 1
    print(f"{dated.sum()} dated buildings, right period {np.trace(table) / table.sum():.2f}, right or the one beside it {near.mean():.2f}")


def load():
    with open(OUT, "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    pieces, shape, sources, guess = buildings_geom.load(), buildings_shape.load(), buildings_sources.load(), buildings_guess.load()
    if sys.argv[1:] == ["test"]:
        sys.exit(test(pieces, shape, sources, guess))
    result = build(pieces, shape, sources, guess, seen_styles(pieces))
    with open(OUT, "wb") as f:
        pickle.dump(result, f, protocol=5)
    core = np.array([p["zone"] == "core" for p in pieces])
    for key in ("use", "style", "period"):
        print(key, collections.Counter(result[key][core]).most_common())
    print("known years in the core", (result["year"][core] > 0).sum())
