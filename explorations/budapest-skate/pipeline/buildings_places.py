"""Known places against the building model.  python buildings_places.py

Every line of PLACES is something that people who know Budapest agree on: which style a street, an estate or a single house has and how
many storeys. The table was written from general knowledge of the city before the result was looked at, not from the model.
A line passes if at least SHARE of the buildings found (above MIN_AREA) have one of the styles and the median of the storeys lies in the range.
In streets every building counts the same. In circles each counts with its floor area, because an estate is a few long blocks among many
garages, schools and family houses. A single house with parts counts with its highest part.
"""
import pickle
import sys

import numpy as np

import common

SHARE, MIN_AREA = 0.6, 120.0
OLD = "eclectic secession palace baroque"
# name, how to find it, styles, storeys (from, to). Streets by address, circles as (east, north, radius), single houses by OSM id.
PLACES = [
    ("Andrássy út", "Andrássy út", "eclectic secession palace", (3, 5)), ("Teréz körút", "Teréz körút", "eclectic secession palace", (4, 6)),
    ("Erzsébet körút", "Erzsébet körút", "eclectic secession palace", (4, 6)), ("József körút", "József körút", "eclectic secession palace", (4, 6)),
    ("Ferenc körút", "Ferenc körút", "eclectic secession palace", (4, 6)), ("Szent István körút", "Szent István körút", "eclectic secession palace", (4, 6)),
    ("Rákóczi út", "Rákóczi út", "eclectic secession palace", (4, 6)), ("Bajcsy-Zsilinszky út", "Bajcsy-Zsilinszky út", "eclectic secession palace", (4, 6)),
    ("Falk Miksa utca", "Falk Miksa utca", "eclectic secession palace", (5, 7)), ("Ráday utca", "Ráday utca", OLD, (3, 5)),
    ("Dob utca", "Dob utca", OLD, (3, 5)), ("Népszínház utca", "Népszínház utca", OLD, (3, 5)), ("Bródy Sándor utca", "Bródy Sándor utca", OLD, (3, 5)),
    ("Bartók Béla út", "Bartók Béla út", "eclectic secession modern30 palace", (5, 7)),
    ("Pozsonyi út", "Pozsonyi út", "modern30", (6, 9)), ("Szent István park", "Szent István park", "modern30", (6, 9)), ("Katona József utca", "Katona József utca", "modern30 eclectic", (5, 7)),
    ("Hollán Ernő utca", "Hollán Ernő utca", "modern30 eclectic", (5, 7)), ("Radnóti Miklós utca", "Radnóti Miklós utca", "modern30", (5, 7)),
    ("Madách Imre tér", "Madách Imre tér", "modern30", (6, 9)), ("Napraforgó utca, experimental estate of 1931", "Napraforgó utca", "modern30 villa house", (2, 3)),
    ("Úri utca, Castle", "Úri utca", "baroque", (2, 3)), ("Országház utca, Castle", "Országház utca", "baroque", (2, 3)), ("Tárnok utca, Castle", "Tárnok utca", "baroque", (2, 3)),
    ("Fortuna utca, Castle", "Fortuna utca", "baroque", (2, 3)), ("Fő tér, old Óbuda", "Fő tér", OLD, (1, 3)), ("Mókus utca, old Óbuda", (240, 4400, 120), OLD + " house panel slab60", (1, 11)),
    ("Flórián tér, Óbuda centre", (-60, 5010, 320), "panel", (9, 12)), ("Faluház", "w40664437", "panel", (9, 12)), ("Békásmegyer estate", (1330, 11130, 700), "panel", (4, 11)),
    ("Kaszásdűlő estate", (200, 6420, 330), "panel", (4, 12)), ("Etele út, Kelenföld estate", (-560, -3700, 450), "panel", (9, 12)), ("Őrmező estate", (-1880, -4060, 400), "panel", (9, 12)),
    ("Gazdagrét estate", (-3130, -3130, 500), "panel", (6, 12)), ("Füredi utca estate", (7850, 1350, 420), "panel", (6, 12)), ("Újhegy estate", (9250, -3230, 500), "panel", (9, 12)),
    ("Kőbánya centre, Körösi Csoma sétány", (6950, -1500, 260), "panel", (5, 12)), ("Gyakorló utca estate", (7850, 480, 380), "panel", (4, 12)), ("Vizafogó estate", (1600, 3850, 350), "panel", (9, 12)),
    ("Gyöngyösi utca estate", (3270, 5560, 380), "panel", (4, 12)), ("József Attila estate", (5626, -3650, 550), "slab60 socreal", (4, 6)), ("Lágymányos estate of the 1950s", (1000, -2350, 200), "socreal slab60 modern30", (5, 8)),
    ("Törökvész út, villas", "Törökvész út", "villa house new_res slab60 modern30", (2, 4)), ("Orló utca, villas", "Orló utca", "villa house new_res slab60 modern30", (2, 3)),
    ("Lepke utca, villas", "Lepke utca", "villa house new_res slab60 modern30", (2, 4)), ("Pasaréti út", "Pasaréti út", "villa house modern30 new_res slab60", (2, 4)),
    ("Infopark", (1500, -3034, 230), "new_office", (5, 9)), ("Millennium City Center, Lechner Ödön fasor", (2306, -2661, 250), "new_office new_res", (6, 9)),
    ("Duna Tower", "w159555865", "new_office", (15, 18)), ("Europe Tower", "w155440036", "new_office", (15, 18)), ("Agora Tower", "w689388449", "new_office", (5, 17)),
    ("Schönherz hall of residence", "w776062316", "slab60 panel", (18, 23)), ("Semmelweis University tower", "w681986337", "slab60", (18, 25)), ("Nyugdíjfolyósító", "w114465303", "slab60", (3, 21)),
    ("Corvin department store, Blaha Lujza tér", (2255, -45, 45), OLD + " modern30 new_office", (4, 7)), ("Westend", "w24000485", "box new_office", (2, 7)), ("Árkád", "w76136941", "box new_office", (1, 5)),
    ("Kútvölgyi hospital", "w1550304128", "modern30", (9, 11)),
]


def weighted_median(value, weight):
    o = np.argsort(value)
    c = np.cumsum(np.asarray(weight)[o])
    return np.asarray(value)[o][np.searchsorted(c, c[-1] / 2)]


def find(model, how):
    if isinstance(how, tuple):
        e, n, r = how
        return [b for b in model if (b["poly"].centroid.x - e) ** 2 + (b["poly"].centroid.y - n) ** 2 < r * r and b["use"] not in ("garage", "church", "other", "retail", "public", "sport")]
    if how[0] in "wr" and how[1:].isdigit():
        return [b for b in model if b["id"].split("/")[0] == how]
    return [b for b in model if b["street"] == how and b["use"] != "church"]


if __name__ == "__main__":
    with open(common.BUILD / "buildings.pkl", "rb") as f:
        core = [b for b in pickle.load(f) if b["zone"] == "core"]
    failed = 0
    for name, how, styles, (low, high) in PLACES:
        b = [x for x in find(core, how) if x["poly"].area > MIN_AREA]
        if not b:
            raise ValueError(f"nothing found for {name}")
        if isinstance(how, str) and how[0] in "wr" and how[1:].isdigit():
            b = [max(b, key=lambda x: x["eave"])]
        weight = [x["poly"].area * x["levels"] if isinstance(how, tuple) else 1 for x in b]
        share, storeys = np.average([x["style"] in styles.split() for x in b], weights=weight), weighted_median([x["levels"] for x in b], weight)
        good = share >= SHARE and low <= storeys <= high
        failed += not good
        found = sorted({x["style"] for x in b}, key=lambda s: -sum(w for x, w in zip(b, weight) if x["style"] == s))
        print(f"{'ok   ' if good else 'WRONG'} {name:45s} {len(b):4d} buildings, {share:4.0%} {styles}; storeys {storeys:g} (expected {low}-{high}); eave {weighted_median([x['eave'] for x in b], weight):.1f} m; found: {', '.join(found[:4])}")
    print(f"{len(PLACES) - failed} of {len(PLACES)} places as expected")
    sys.exit(failed > 0.1 * len(PLACES))
