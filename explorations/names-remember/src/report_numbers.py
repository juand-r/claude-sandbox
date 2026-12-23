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
    ratio("HtwoBoth", c["air photo, geophysics, excavation or lidar, and none of those"])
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
        c = result("h3_checks")["golf"]
        fair = c["without golf"]
        put("GolfLand", 100 * c["share_of_land"], 1); pct("GolfHits", c["share_of_all_detections_on_golf_land"])
        put("GolfNamed", c["named_detections_on_golf"]); put("GolfControl", c["control_detections_on_golf"])
        put("NetFairNamedN", fair["named"]); put("NetFairControlN", fair["control"]); put("NetFairEst", fair["rate_ratio"], 2)
        put("NetFairLo", fair["lo"], 2); put("NetFairHi", fair["hi"], 2); pct("NetFairMoved", fair["p_label_moved"])
    if h4:
        r, known = next(iter(h4.values())), h4["hidden known rings"]
        ratio("Eye", r)
        put("EyeNamedN", r["named_positive"]); put("EyeControlN", r["control_positive"]); put("EyePermP", r["p_permutation"], 3)
        pct("EyeNamed", r["named_positive"] / r["named"], 1); pct("EyeControl", r["control_positive"] / r["controls"], 1)
        put("KnownRings", known["rings"]); pct("KnownUp", known["seen_upstanding"]); pct("KnownGone", known["seen_said_gone"])
        strict = h4["exploratory: mean confidence 70 or more"]
        ratio("EyeHard", strict); ratio("EyeLoose", h4["exploratory: mean confidence 20 or more"])
        put("EyeStrictNamed", strict["named_positive"]); put("EyeStrictControl", strict["control_positive"])
        b = result("h4_bound")
        fair = result("h4_golf")
        ratio("EyeFair", fair["without golf"]); put("EyeFairNamedN", fair["without golf"]["named_positive"]); put("EyeFairControlN", fair["without golf"]["control_positive"])
        put("VetNet", fair["network finds"]); pct("VetNetShare", fair["network finds rated 50 or more"] / fair["network finds"])
        put("VetEye", fair["raters' spots only"]); put("VetEyeKept", fair["raters' spots rated 50 or more"])
        put("BoundExpected", b["expected_if_all_hide_one"]); pct("BoundUpper", b["share_upper_95"])


def world():
    from world_lists import LANGUAGES, MEANINGS
    d = pd.read_csv(RESULTS / "world_signatures.csv")
    put("WorldLanguages", len(LANGUAGES)); put("WorldFamilies", len({v[1] for v in LANGUAGES.values()})); put("WorldMeanings", len(MEANINGS))
    put("WorldPlaces", sum(len(pd.read_parquet(DATA / "world" / "places" / f"{c}.parquet", columns=["lon"])) for c in LANGUAGES)); put("WorldCases", len(d))
    h = result("h6")
    if not h:
        return
    m, n = h["main"], h["shuffled"]
    put("WorldTested", m["cases"]); put("WorldTestedLanguages", m["languages"]); pct("WorldFirst", m["first"]); pct("WorldThree", m["first_three"])
    pct("WorldMeanLanguage", m["mean_over_languages"]); pct("WorldShufFirst", n["first_mean"], 1); pct("WorldShufMax", n["first_max"], 1)
    pct("WorldShufThree", n["first_three_mean"], 1); put("WorldP", f"= {n['p_first']:.4f}"); pct("WorldTerrain", h["terrain_only"]["first"]); pct("WorldCover", h["cover_only"]["first"])
    pct("WorldSame", h["same_family_allowed"]["first"])
    q = pd.read_csv(RESULTS / "h6_cases.csv").query("test and family != 'Indo-European'")
    put("WorldOtherCases", len(q)); pct("WorldOtherFirst", (q.place_of_truth == 1).mean()); pct("WorldOtherThree", (q.place_of_truth <= 3).mean())
    far = q[~q.family.isin(["Uralic", "Turkic", "Basque", "Kartvelian"])]
    put("WorldFarCases", len(far)); pct("WorldFarFirst", (far.place_of_truth == 1).mean()); pct("WorldFarThree", (far.place_of_truth <= 3).mean())
    k = result("h6_checks")
    lo, hi = k["interval for the share of first places, languages resampled"]
    pct("WorldLo", lo); pct("WorldHi", hi); pct("CheckRandom", k["random places, same numbers"]["first"]); pct("CheckSmall", k["25 places for every word"]["first"])
    e = next(iter(result("h6_explore").values()))
    pct("FarFirst", e["first"]); pct("FarThree", e["first_three"]); pct("FarShuf", e["shuffled_mean"], 1); pct("FarShufMax", e["shuffled_max"], 1); put("FarTeachers", e["training_languages_median"])
    b = result("world_pieces")["all languages"]
    put("PieceCases", b["cases"]); put("PieceBest", b["best_piece_right"]); put("PieceBestChance", b["expected_by_chance"], 0)
    put("PieceFive", b["right_among_first_five"]); put("PieceFiveChance", b["expected_first_five"], 0)


def vetting():
    v = result("vetting")
    if v:
        for g in ("candidate", "recorded", "random"):
            put("Vet" + g.title(), v["n"][g]); pct("Vet" + g.title() + "Share", v["share_rated_50_or_more"][g], 1 if g == "random" else 0)
        put("VetKept", v["n"]["candidate"] * v["share_rated_50_or_more"]["candidate"])
    t = result("third_look")
    if t:
        r = t["planned: mean rating 50 or more"]
        ratio("Third", {**r, "p_one_sided": r["p_label_moved"]}, "rate_ratio"); put("ThirdNamedN", r["named"]); put("ThirdControlN", r["control"])
    h = result("h5b")
    if h:
        for g, k in (("real", "Real"), ("block", "Block"), ("random", "Random")):
            put("Again" + k + "Hits", " and ".join(map(str, h[g]["hits"])) if len(h[g]["hits"]) == 2 else ", ".join(map(str, h[g]["hits"]))); put("Again" + k + "Mean", h[g]["mean_hits"], 1); put("Again" + k + "P", f"= {h[g]['p']:.2f}")


def main():
    for part in (register_and_names, comparisons, words, lidar, blind, world, vetting):
        part()
    f = ROOT / "report" / "numbers.tex"
    f.write_text("% written by src/report_numbers.py; do not edit\n" + "".join(f"\\newcommand{{\\n{k}}}{{{v}}}\n" for k, v in OUT.items()))
    print(len(OUT), "numbers in", f)


if __name__ == "__main__":
    main()
