"""Step 8 of the building model: final storeys and height of the eave.

Order of trust: height in OSM, storeys in OSM (with the storey height of the style), laser of ICESat-2, storeys of a twin (a building
with the same outline close by), model (buildings_guess.py). Heights from the model are evened out between neighbours that share a
wall. The laser also corrects the storey height of buildings whose storeys are known, within the limits of a real storey.
"""
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import cg

import buildings_geom
import buildings_shape

# Ground floor, upper storeys, and plinth with cornice or parapet, in metres. Compared with the laser in buildings_check.py.
STOREYS = {"eclectic": (4.9, 4.1, 1.3), "secession": (4.8, 3.9, 1.2), "baroque": (3.9, 3.6, 0.7), "palace": (5.0, 4.4, 1.3), "modern30": (3.7, 3.2, 1.0), "socreal": (3.7, 3.05, 0.8),
           "slab60": (3.1, 2.95, 1.0), "panel": (2.9, 2.95, 0.4), "new_res": (3.2, 3.0, 0.4), "new_office": (4.2, 3.7, 0.9), "villa": (3.3, 2.9, 0.4), "house": (3.1, 2.7, 0.3),
           "parking": (3.1, 2.9, 1.0), "industrial_brick": (4.8, 4.0, 0.5), "industrial_shed": (4.6, 3.6, 0.4), "shed": (2.4, 2.4, 0.1), "church": (6.0, 4.0, 1.0), "box": (4.2, 4.0, 0.4), "glasshouse": (3.2, 3.0, 0.1)}
LIMITS = (0.80, 1.25)        # eave from the laser, compared with the eave from the storeys, that still means the same number of storeys
WRONG_TAG = 1.6              # above this the tag does not mean this building (a shop drawn in a tower, for instance)
SURE_PHOTONS = 10
HALLS = {"box", "industrial_shed", "industrial_brick", "church", "glasshouse"}      # one storey can be any height
HALL_MAX = 14.0              # m, highest eave of a hall that nobody has measured
MIN_EAVE = {"house": 2.6}
MIN_EAVE_OTHER = 2.8
SHED = (2.0, 2.9)            # m, eaves of garages and huts without a tag; the laser may say up to SHED_MAX
SHED_MAX = 4.2
CHURCH_LEVELS = 4            # storeys of a church above this mean its tower
MID = {"flat": 0, "gabled": .5, "hipped": .38, "half-hipped": .44, "mansard": .75, "pyramidal": .33, "skillion": .5, "dome": .7, "onion": .4, "round": .7, "saw": .5}  # middle height of a roof / its height
CANOPY = {"roof": 4.6, "canopy": 4.2, "carport": 2.6}      # m, top of roofs that stand on columns
SMALL_CANOPY = (60.0, 3.0)     # m2, m: a roof smaller than this shelters an entrance, a stall or a bench; 4.6 m is the height of a filling station
CANOPY_THICK = 0.45
MAST = {"chimney": 30.0, "water_tower": 28.0, "storage_tank": 9.0, "tank": 9.0, "silo": 16.0, "gasometer": 20.0, "tower": 15.0, "communications_tower": 40.0, "cooling_tower": 18.0, "digester": 14.0}
MODEL_WEIGHT, KNOWN_WEIGHT, NEIGHBOUR_WEIGHT = 1.0, 6.0, 0.8
LOW_STOREY = 2.5             # m, a height tag that leaves less than this per storey was meant for the eave, not for the ridge
NO_STOREY = 2.3              # m, a height tag of a whole building that leaves less than this per storey is wrong: the storeys are easier to count
LOWEST = 1.8                 # m, of any eave
MIN_ROOF = 1.0
DOUBT = 0.72                 # a doubtful tag (buildings_geom.tags_of_rest) counts if the model reaches this share of it
TWIN_LIMITS = (0.62, 1.6)    # height of a twin compared with the model that is still believed
TEN = (9.5, 10.5)            # panel blocks with "10 storeys" have ten storeys above the ground floor: the laser sees the same height for 10 and 11


def eave_of_levels(style, levels):
    a = np.array([STOREYS[x] for x in style])
    return a[:, 0] + (levels - 1) * a[:, 1] + a[:, 2]


def levels_of_eave(style, eave):
    a = np.array([STOREYS[x] for x in style])
    return np.maximum(np.round((eave - a[:, 2] - a[:, 0]) / a[:, 1]) + 1, 1)


def even_out(height, known, s, style, weight):
    """Bring the middle heights of neighbours with a common wall closer together. Known heights hardly move."""
    i, j, length = buildings_shape.load_contacts()
    big = (s["area"] > 70) & ~np.isin(style, ["shed", "church", "glasshouse"])
    k = big[i] & big[j]
    i, j, length = i[k], j[k], length[k]
    alike = np.exp(-np.abs(np.log(s["area"][i] / s["area"][j])) / 1.5)
    w = weight * np.minimum(length / 12, 1) * alike
    n = len(height)
    a = coo_matrix((np.r_[w, w], (np.r_[i, j], np.r_[j, i])), shape=(n, n)).tocsr()
    own = np.where(known, KNOWN_WEIGHT, MODEL_WEIGHT)
    x, info = cg(diags(own + np.asarray(a.sum(1)).ravel()) - a, own * height, x0=height, rtol=1e-6)
    if info:
        raise RuntimeError(f"heights of neighbours: no solution ({info})")
    return x


def same_in_group(group, value, given, spread):
    """Median of the given values in the group of every piece, NaN where there are none or where they differ by more than spread."""
    k = np.flatnonzero(given)
    k = k[np.lexsort((value[k], group[k]))]
    g, first, count = np.unique(group[k], return_index=True, return_counts=True)
    low, high = value[k[first]], value[k[first + count - 1]]
    middle = np.where(high - low <= spread, value[k[first + (count - 1) // 2]], np.nan)
    out = np.full(group.max() + 1, np.nan)
    out[g] = middle
    return out[group]


def from_tag(own, roof_h, levels, whole, nominal):
    """Eave and height of the roof from the height tag, which should mean the ridge but often means the eave. None without a usable tag.

    nominal: eave that the storeys give in this style, 0 where they say little (one storey, halls). With it the tag means whatever comes
    nearer to the storeys. Checked with the laser on the 13 houses that this rule changes and the laser has seen: mean error 4.3 m before, 2.0 m now.
    """
    top = buildings_geom.metres(own, "height")
    if top is None or not LOWEST <= top < 250 or whole and levels >= 2 and top < NO_STOREY * levels:
        return None
    if "roof:height" in own:
        return max(top - roof_h, 0.35 * top), roof_h
    if nominal:
        off = lambda eave: abs(np.log(max(eave, LOWEST) / nominal))
        return (top if off(top) < off(top - roof_h) else top - roof_h), roof_h
    need = LOW_STOREY * levels + 0.3 if np.isfinite(levels) else 0.55 * top
    if top - roof_h >= need:
        return top - roof_h, roof_h
    if top - MIN_ROOF >= need:
        return need, top - need
    return top, roof_h


def canopy(kind, area):
    """Upper edge of a roof without walls whose height nobody has told."""
    return min(CANOPY[kind], SMALL_CANOPY[1]) if area < SMALL_CANOPY[0] else CANOPY[kind]


def doubtful_levels(p):
    """Storeys in the tags of a piece whose tags are in doubt."""
    return (buildings_geom.levels(p["own"]) or np.nan) if "_doubt" in p["own"] else np.nan


def final(pieces, s, guess, laser, look, shape, roof_h, dice, weight=NEIGHBOUR_WEIGHT):
    """-> eave, height of the roof, levels, min_h, source of the height (arrays). dice: a number between 0 and 1 for every piece."""
    n, group = len(pieces), look["group"]
    style = np.where((look["use"] == "garage") & (look["style"] != "shed"), "parking", look["style"])          # low storeys, not those of a shop
    mid = np.array([MID[x] for x in shape]) * roof_h
    roof_h = roof_h.copy()
    lev = guess["levels"].astype(float)
    lev[(style == "panel") & (lev > TEN[0]) & (lev < TEN[1])] = 11
    lev[(style == "church") & (lev > CHURCH_LEVELS)] = np.nan
    measured, model = guess["laser"].astype(float), guess["model"].astype(float)
    good = np.isfinite(measured)
    nominal = lambda v: eave_of_levels(style, np.where(np.isfinite(v), v, 1))

    # storeys that are not the piece's own tag: doubtful tags and twins, both only if the model does not contradict
    doubt = np.array([doubtful_levels(p) for p in pieces])
    borrowed = np.where(model >= DOUBT * (nominal(doubt) + mid), doubt, np.nan)
    twin = same_in_group(group, lev, np.isfinite(lev), 0.6)
    ratio = (nominal(twin) + mid) / model
    twin[(ratio < TWIN_LIMITS[0]) | (ratio > TWIN_LIMITS[1]) | good] = np.nan
    borrowed = np.where(np.isfinite(borrowed), borrowed, twin)
    borrowed[np.isfinite(lev)] = np.nan
    has, lent = np.isfinite(lev), np.isfinite(borrowed)
    lev = np.where(lent, borrowed, lev)

    eave, source = np.full(n, np.nan), np.full(n, "", dtype=object)
    told = has | lent
    eave[told], source[told] = nominal(lev)[told], "osm_levels"
    source[lent] = "model"
    ratio = (measured - mid) / nominal(lev)
    hall = np.isin(style, list(HALLS))
    fine = told & (ratio > LIMITS[0]) & ((ratio < LIMITS[1]) | hall & (lev <= 2))
    wrong = told & ~fine & (ratio > WRONG_TAG) & (laser["n"] >= SURE_PHOTONS)
    eave[fine | wrong], source[fine | wrong] = (measured - mid)[fine | wrong], "icesat2"

    # nothing told: laser, else the model, evened out along the row and equal among twins
    h = np.where(told, nominal(lev) + mid, np.where(good, measured, model))
    h = even_out(h, told | good, s, style, weight)
    free = ~told
    alike = same_in_group(group, h, free & ~good, np.inf)
    h = np.where(free & ~good & np.isfinite(alike), alike, h)
    eave[free] = np.where(good, measured, h)[free] - mid[free]
    source[free] = np.where(good, "icesat2", "model")[free]
    high = has & hall & (lev <= 2) & ~good & (model - mid > 1.5 * nominal(lev)) & (s["area"] > 400)
    eave[high], source[high] = (model - mid)[high], "model"
    guessed = hall & (source == "model")
    eave[guessed] = np.minimum(eave[guessed], HALL_MAX)

    eave = np.maximum(eave, np.array([MIN_EAVE.get(x, MIN_EAVE_OTHER) for x in style]))
    levels = np.where(told & ~wrong, np.maximum(np.round(lev), 1), levels_of_eave(style, eave))
    shed = (style == "shed") & ~(lev > 1)
    levels[shed] = 1
    low = SHED[0] + (SHED[1] - SHED[0]) * dice
    seen = shed & good & (measured - mid > SHED[0]) & (measured - mid < SHED_MAX)
    eave[shed] = np.where(seen, measured - mid, low)[shed]
    source[shed & ~seen] = "model"

    min_h = np.zeros(n)
    by_storeys = np.where((lev >= 2) & ~hall, nominal(lev), 0.0)
    for k, p in enumerate(pieces):
        own, kind = p["own"], p["tags"].get("building:part") or p["tags"].get("building")
        tag = from_tag(own, roof_h[k], lev[k], p["piece"] != "part", by_storeys[k]) if "_doubt" not in own or lent[k] else None
        if tag:
            (eave[k], roof_h[k]), source[k] = tag, "osm_height"
            eave[k] = max(eave[k], LOWEST)
            if not told[k]:
                levels[k] = 1 if shed[k] else levels_of_eave(style[k:k + 1], eave[k:k + 1])[0]
        mast = buildings_geom.mast(p["tags"])
        if mast:
            levels[k] = 1
            if not tag and not (good[k] and s["area"][k] > 60):
                eave[k], source[k] = MAST[mast] * (0.8 + 0.4 * dice[k]), "model"
        z0 = buildings_geom.metres(own, "min_height")
        if z0 is None:
            ml = buildings_geom.number(own.get("building:min_level") or own.get("min_level") or "")
            z0 = eave_of_levels(style[k:k + 1], np.array([ml]))[0] if ml else 0.0
        if kind in CANOPY:
            if not tag:
                eave[k] = eave[k] if told[k] and lev[k] >= 2 else canopy(kind, s["area"][k])
                source[k] = "osm_levels" if has[k] else "model"
            eave[k] = max(eave[k], 2.2)
            z0 = z0 or eave[k] - CANOPY_THICK
            levels[k] = 1
        min_h[k] = z0 if 0 < z0 < eave[k] - 0.2 else 0.0
    return eave, roof_h, levels.astype(int), min_h, source
