"""Data for the interactive page: one line per townland, small enough to load in a browser.

Everything here can be derived from public data by anyone. No detection, rating or candidate
site goes into it.

    python src/atlas_data.py         # data/atlas/townlands.csv, columns.json and page.json
    python src/atlas_data.py page    # page.json only
"""
import csv
import json
import sys

import numpy as np
import pandas as pd

import lexicon
import names
from common import DATA, RESULTS
from learn_words import GROUPS
from signatures import TEXT, monument_table, neighbours

OUT = DATA / "atlas"
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
LAND = {        # the page shows these; names as a reader would say them
    "height": "height above the sea", "slope": "steepness", "rel2000": "height above the country around",
    "hollow": "hollows and valley floors", "crest": "crests and hilltops", "flat": "level ground",
    "trees": "tree cover today", "crops": "crops today", "built": "built-up land today",
    "water": "open water inside", "water_near": "open water inside or beside", "coast_km": "distance from the sea",
    "log_area": "size of the townland",
}
# accents as in the glossary of the Placenames Database of Ireland; the other words have none
SHOWN = {"cnocan": "cnocán", "oilean": "oileán", "moin": "móin", "ath": "áth", "tra": "trá", "garran": "garrán",
         "pairc": "páirc", "goirtin": "goirtín", "garrai": "garraí", "min": "mín", "coimin": "coimín", "rath": "ráth",
         "raithin": "ráithín", "dun": "dún", "gleib": "gléib", "grainseach": "gráinseach", "caislean": "caisleán",
         "graig": "gráig", "bothar": "bóthar"}
P_LO, P_HI = 1e-4, 0.999      # expected chances are stored on a log scale between these
SD_MAX = 3.05                 # land differences are stored between -3 and +3 standard deviations, step 0.1


def code_p(p):
    """0..61 on a log scale."""
    x = (np.log(np.clip(p, P_LO, P_HI)) - np.log(P_LO)) / (np.log(P_HI) - np.log(P_LO))
    return np.rint(x * 61).astype(int)


def decode_p(k):
    return np.exp(np.log(P_LO) + np.asarray(k) / 61 * (np.log(P_HI) - np.log(P_LO)))


def code_sd(z):
    return np.rint(np.clip(z, -3, 3) * 10).astype(int) + 30


def letters(table):
    d = np.array(list(DIGITS))
    return ["".join(r) for r in d[table]]


def tests():
    """The comparisons of fort-named townlands with others: [what, planned, share named, share others, ratio, low, high]."""
    def read(f):
        return json.loads((RESULTS / f"{f}.json").read_text()) if (RESULTS / f"{f}.json").exists() else None
    n, c, h3, h4 = (read(f) for f in ("names", "h2_checks", "h3", "h4"))
    rows = []
    for what, planned, r in (("Any fort on the register", False, n["H1_any_ring_record (descriptive)"]),
                             ("A fort found after the old maps were drawn", True, n["H2_found_after_maps (pre-registered)"]),
                             ("The same, without finds that lean on old surveys or local tradition", False,
                              c["no name, old survey, name book or local tradition mentioned"])):
        rows.append([what, planned, r["named_rate"], r["neighbour_rate"], r["or"], r["lo"], r["hi"]])
    if h4:
        r = next(iter(h4.values()))
        rows.append(["No recorded fort: a ring seen by the blind raters", True, r["named_positive"] / r["named"], r["control_positive"] / r["controls"], r["or"], r["lo"], r["hi"]])
    if h3:
        rows.append(["No recorded fort: rings flagged by the network, per km²", True, h3["named_detections"] / h3["named_km2"],
                     h3["control_detections"] / h3["control_km2"], h3["rate_ratio"], h3["lo"], h3["hi"]])
        r = read("h3_checks")["golf"]["without golf"]
        rows.append(["The same without golf courses, whose greens look like forts, per km²", False, r["named"] / r["named_km2"], r["control"] / r["control_km2"],
                     r["rate_ratio"], r["lo"], r["hi"]])
    t = read("third_look")
    if t:
        r = t["planned: mean rating 50 or more"]
        rows.append(["Third blind look: network finds that raters judge to be rings, per km²", False, r["named"] / r["named_km2"], r["control"] / r["control_km2"],
                     r["rate_ratio"], r["lo"], r["hi"]])
    return rows


def page():
    """page.json: column names, the words of the matching test, and the results the page quotes."""
    c = json.loads((OUT / "columns.json").read_text())
    tested = set(pd.read_csv(RESULTS / "word_signatures.csv", index_col=0).index)
    c["words"] = [{"word": w, "show": SHOWN.get(w, w), "forms": f.split(), "meaning": m, "kind": k, "tested": w in tested}
                  for w, (f, m, k) in lexicon.WORDS.items()]
    if (RESULTS / "h5.json").exists():
        right = json.loads((RESULTS / "h5.json").read_text())["real"]["times_right"]
        for w in c["words"]:
            if w["word"] in right:
                w["right"] = right[w["word"]]
    c["tests"] = tests()
    (OUT / "page.json").write_text(json.dumps(c, ensure_ascii=False))


def main():
    t, _, d, geom = names.load()
    nb = neighbours(t)
    land = pd.read_pickle(DATA / "derived" / "land.pkl")
    k = np.maximum(np.asarray(nb.sum(1)).ravel(), 1)
    sd = {}
    z = np.empty((len(t), len(LAND)))
    for j, c in enumerate(LAND):
        r = land[c].values - (nb @ land[c].values) / k
        sd[c] = r.std()
        z[:, j] = r / sd[c]
    has, exp = monument_table(t, d, geom, nb)
    bits = (has[list(GROUPS)].values * (1 << np.arange(len(GROUPS)))).sum(1)
    counties = sorted(t.COUNTY.unique())
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "townlands.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["english", "irish", "county", "x", "y", "monuments", "expected", "land"])
        w.writerows(zip(t.ENGLISH.fillna(""), t.GAEILGE, t.COUNTY.map({c: i for i, c in enumerate(counties)}),
                        (t.cx / 100).round().astype(int), (t.cy / 100).round().astype(int), [f"{b:x}" for b in bits],
                        letters(code_p(exp[list(GROUPS)].values)), letters(code_sd(z))))
    (OUT / "columns.json").write_text(json.dumps({
        "counties": [c.title() for c in counties], "monuments": list(GROUPS), "land": list(LAND.values()), "land_keys": list(LAND),
        "land_sd": {c: float(v) for c, v in sd.items()}, "digits": DIGITS, "p_lo": P_LO, "p_hi": P_HI}, indent=1, ensure_ascii=False))
    page()
    e = decode_p(code_p(exp[list(GROUPS)].values))
    print("rounding of expected counts, worst over kinds:", float(np.abs(e.sum(0) / exp[list(GROUPS)].values.sum(0) - 1).max()))
    print((OUT / "townlands.csv").stat().st_size / 1e6, "MB")


if __name__ == "__main__":
    page() if sys.argv[1:] == ["page"] else main()
