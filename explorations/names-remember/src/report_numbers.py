"""Every number quoted in the report, taken from the data and result files: report/numbers.tex."""
import json

import numpy as np
import pandas as pd

import lexicon
import names
from common import DATA, RESULTS, ROOT

OUT = {}


def put(name, value, dp=0):
    """Numbers become text with thousands separators; strings go in as they are."""
    assert name.isalpha() and name not in OUT, name
    OUT[name] = value if isinstance(value, str) else f"{value:,.{dp}f}"


def pct(name, share, dp=0):
    put(name, 100 * share, dp)


def ratio(prefix, r, est="or"):
    """Estimate, interval and p-value of one comparison."""
    put(prefix + "Est", r[est], 2); put(prefix + "Lo", r["lo"], 2); put(prefix + "Hi", r["hi"], 2)
    p = r["p_one_sided"]
    put(prefix + "P", "< 0.0001" if p < 1e-4 else f"= {p:.4f}" if p < 0.01 else f"= {p:.3f}")


def result(name):
    f = RESULTS / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else None


def register_and_names():
    t, _, d, _ = names.load()
    ring = d[d.ring & (d.LOCATION_STATUS == "Located")]
    put("Townlands", len(t)); put("Irish", int((t.GAEILGE != "").sum())); put("MedianHa", t.ha.median())
    put("Records", len(d)); put("Rings", len(ring)); pct("RingsGone", ring.gone.mean())
    kind = d.MONUMENT_CLASS.fillna("")
    put("Ringforts", int(kind.str.startswith("Ringfort").sum())); put("Enclosures", int(kind.str.startswith("Enclosure").sum()))
    f = t[t.fort]
    put("Fort", len(f)); put("FortEmpty", int((f.rings == 0).sum())); put("Unexplained", int(t.unexplained.sum()))
    put("Clusters", t[t.unexplained].cluster.nunique()); put("Ambiguous", int(t.ambiguous.sum()))
    for w in names.FORT_WORDS:
        put("Fort" + w.title(), int((f.word == w).sum()))
    off = ring[ring.drawn == "off"]
    put("LateRings", len(off)); pct("LateGone", off.gone.mean()); pct("MapGone", ring[ring.drawn == "on"].gone.mean())


def comparisons():
    n = result("names")
    for key, p in (("H1_any_ring_record (descriptive)", "Hone"), ("H2_found_after_maps (pre-registered)", "Htwo")):
        r = n[key]
        ratio(p, r); pct(p + "Named", r["named_rate"], 1); pct(p + "Near", r["neighbour_rate"], 1)
        put(p + "NamedN", r["named"]); put(p + "NearN", r["neighbours"]); put(p + "Sets", r["informative_sets"])
    for w, r in n["by_word (exploratory)"].items():
        ratio("Hone" + w.title(), r["H1"]); ratio("Htwo" + w.title(), r["H2"])
    c = result("h2_checks")
    put("LateByName", c["mention a name"]); put("LateByAir", c["mention air photo, geophysics, excavation or lidar"])
    ratio("HtwoNoName", c["without records that mention a name"])
    ratio("HtwoAir", c["only air photo, geophysics, excavation or lidar, no name mentioned"])
    put("LateBySurvey", c["mention an old survey, name book or local tradition"])
    ratio("HtwoStrict", c["no name, old survey, name book or local tradition mentioned"])


def words():
    put("WordsTested", len(pd.read_csv(RESULTS / "word_signatures.csv")))
    for w, r in result("memory").items():
        pct("Has" + w.title(), r["share"]); pct("Exp" + w.title(), r["expected"]); put("Num" + w.title(), r["townlands"])
    h = result("h5")
    if h:
        for g, p in (("real", "Match"), ("shuffled", "Shuf")):
            r = h[g]
            put(p + "Mean", r["mean_hits"], 1); put(p + "Chance", r["chance_hits"], 1); put(p + "Class", r["mean_class_hits"], 1)
            put(p + "ClassChance", r["chance_class_hits"], 1); put(p + "Hits", ", ".join(map(str, r["hits"])))
            put(p + "P", "< 0.0001" if r["p"] < 1e-4 else f"= {r['p']:.3f}")
            put(p + "ClassP", "< 0.0001" if r["p_class"] < 1e-4 else f"= {r['p_class']:.3f}")


def lidar():
    c = result("coverage")
    put("ScanKm", c["valid_km2_union_on_land"]); pct("ScanShare", c["valid_km2_union_on_land"] / c["land_km2"])
    put("Covered", c["unexplained_fort_townlands_covered"]["0.6"])
    k = np.load(DATA / "derived" / "counted_km2.npy")
    put("CountKm", k.sum())
    i = pd.read_csv(DATA / "lidar" / "index.csv")
    put("Tiles", int((i.valid > 0).sum())); put("TilesListed", len(i.drop_duplicates(["survey", "name"])))


def blind():
    b = result("h4_sample")
    for g, k in (("named", "Named"), ("control", "Control"), ("known", "Known")):
        put("Blind" + k, b["townlands"][g])
    put("BlindPictures", b["pictures"]); put("BlindAll", sum(b["townlands"].values()))
    h3, h4 = result("h3"), result("h4")
    if h3:
        ratio("Net", h3, "rate_ratio")
        put("NetNamedN", h3["named_detections"]); put("NetControlN", h3["control_detections"])
        put("NetNamedKm", h3["named_km2"]); put("NetControlKm", h3["control_km2"])
    if h4:
        r, known = next(iter(h4.values())), h4["hidden known rings"]
        ratio("Eye", r)
        put("EyeNamedN", r["named_positive"]); put("EyeControlN", r["control_positive"]); put("EyePermP", r["p_permutation"], 3)
        pct("EyeNamed", r["named_positive"] / r["named"], 1); pct("EyeControl", r["control_positive"] / r["controls"], 1)
        put("KnownRings", known["rings"]); pct("KnownUp", known["seen_upstanding"]); pct("KnownGone", known["seen_said_gone"])
        strict = h4["exploratory: mean confidence 70 or more"]
        put("EyeStrictNamed", strict["named_positive"]); put("EyeStrictControl", strict["control_positive"])
        b = result("h4_bound")
        put("BoundExpected", b["expected_if_all_hide_one"]); pct("BoundUpper", b["share_upper_95"])


def main():
    for part in (register_and_names, comparisons, words, lidar, blind):
        part()
    f = ROOT / "report" / "numbers.tex"
    f.write_text("% written by src/report_numbers.py; do not edit\n" + "".join(f"\\newcommand{{\\n{k}}}{{{v}}}\n" for k, v in OUT.items()))
    print(len(OUT), "numbers in", f)


if __name__ == "__main__":
    main()
