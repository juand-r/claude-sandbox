"""Vetting: three blind raters look at every candidate, mixed with recorded forts and random spots.

    python src/vet.py sample THRESHOLD OUT_FOLDER   # draw the sample, make the sheets, print the batches
    python src/vet.py collect RUN_ID [RUN_ID ...]   # private/vetted.csv and results/vetting.json
    python src/vet.py names                         # third blind look at the names (Amendment 6) -> results/third_look.json
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

import ratings as R
import vet_sheets
from common import DATA, PRIVATE, RESULTS, ROOT
from ground import Ground, counted_km2, golf, on
from grid import SURVEY_ORDER

RATERS = 3
IN_TEST = 0.95         # lower threshold for detections in the townlands of the blind test
SHEETS_PER_BATCH = 30
SAME_M = 40            # a rater's mark and a detection this close are one place
LETTERS = np.array(list("ACDEFGHJKLMNPQRTUVWXY"))


def codes(n, rng):
    """n different codes such as K7F2."""
    out = set()
    while len(out) < n:
        a, b = rng.choice(LETTERS, 2)
        out.add(f"{a}{rng.integers(2, 10)}{b}{rng.integers(2, 10)}")
    return list(rng.permutation(sorted(out)))


def candidates(threshold):
    """Detections off golf land, at or above the threshold (in the townlands of the blind test: at or above IN_TEST),
    plus places that at least two blind raters marked in the H4 test."""
    c = pd.read_csv(PRIVATE / "candidates_raw.csv")
    key = pd.read_csv(PRIVATE / "blind_key.csv")
    c["in_test"] = c.townland.isin(key[key.group != "known"].townland)
    c = c[(c.score >= threshold) | c.in_test & (c.score >= IN_TEST)]
    c = c[~on(golf(), c.E.values, c.N.values)][["E", "N", "survey", "score", "townland", "in_test"]].copy()
    c["found_by"] = "network"
    h = pd.read_csv(PRIVATE / "h4_places.csv")
    h = h[h.unrecorded & (h.confidence >= R.MIN_CONFIDENCE)]
    d, i = cKDTree(c[["E", "N"]].values).query(h[["E", "N"]].values)
    both = np.unique(i[d <= SAME_M])
    c.iloc[both, c.columns.get_loc("found_by")] = "network and raters"
    extra = h[d > SAME_M]
    return pd.concat([c, pd.DataFrame({"E": extra.E, "N": extra.N, "townland": extra.townland, "score": np.nan, "in_test": True, "found_by": "raters"})],
                     ignore_index=True)


def recorded(threshold, scores, n, rng):
    """Recorded rings that the network found, drawn so that their scores are spread like those of the candidates."""
    r = pd.read_pickle(DATA / "detector" / "rings_scored.pkl")
    r = r[r.best_score >= threshold].reset_index(drop=True)
    edges = np.unique(np.quantile(scores, np.linspace(0, 1, 11)))
    want = np.histogram(scores, edges)[0] / len(scores)
    b = np.clip(np.digitize(r.best_score, edges) - 1, 0, len(want) - 1)
    p = want[b] / np.maximum(np.bincount(b, minlength=len(want))[b], 1)
    return r.iloc[rng.choice(len(r), min(n, len(r)), replace=False, p=p / p.sum())]


def random_spots(g, n, rng):
    """Random points on land that counts, at least 60 m from any detection."""
    km2 = counted_km2()
    peaks = pd.read_csv(PRIVATE / "candidates_raw.csv")
    tree = cKDTree(peaks[["E", "N"]].values)
    out = []
    while len(out) < n:
        k = rng.choice(len(km2), p=km2 / km2.sum())
        a, b, c, d = g.geom[k].bounds
        e, m = rng.uniform(a, c), rng.uniform(b, d)
        if g.townland_at([e], [m])[0] == k and g.survey_at([e], [m])[0] and g.unrecorded([e], [m])[0] and tree.query((e, m))[0] > 60:
            out.append((e, m, k))
    return pd.DataFrame(out, columns=["E", "N", "townland"])


def sample(threshold, folder):
    g, rng = Ground(), np.random.default_rng(11)
    c = candidates(threshold).assign(group="candidate")
    n = max(150, len(c) // 6)
    k = recorded(IN_TEST, c.score.dropna().values, n, rng)[["E", "N", "best_score", "gone", "SMRS"]].rename(columns={"best_score": "score"}).assign(group="recorded")
    z = random_spots(g, n, rng).assign(group="random")
    a = pd.concat([c, k, z], ignore_index=True)
    best = g.survey_at(a.E, a.N)
    a["survey"] = [s if isinstance(s, str) else SURVEY_ORDER[max(b, 1) - 1] for s, b in zip(a.survey, best)]
    a["code"] = codes(len(a), rng)
    a.to_csv(PRIVATE / "vet_key.csv", index=False)
    text = (ROOT / "docs" / "vet_protocol.md").read_text().split("\n---\n")[1].strip() + "\n"
    b = vet_sheets.build(a, folder, RATERS, SHEETS_PER_BATCH, text, seed=21)
    print(json.dumps(b))
    print(a.group.value_counts().to_dict(), len(b), "folders", file=sys.stderr)


def from_journals(runs):
    rows = []
    for run in runs:
        label, done = {}, {}
        for line in open(R.journal_of(run)):
            r = json.loads(line)
            if r["type"] == "started":
                label[r["agentId"]] = r["label"]
            elif r["type"] == "result" and r.get("result"):
                done[label[r["agentId"]]] = r["result"]
        for lab, res in done.items():
            rater = lab.split(":")[1].split("_")[0]
            rows += [(rater, x["code"].strip().upper(), x["score"], x["kind"], x["diameter"]) for x in res["places"]]
    return pd.DataFrame(rows, columns=["rater", "code", "rating", "kind", "diameter"]).drop_duplicates(["rater", "code"])


def collect(runs):
    k = pd.read_csv(PRIVATE / "vet_key.csv")
    r = from_journals(runs)
    r = r[r.code.isin(k.code)]
    w = r.pivot(index="code", columns="rater", values="rating")
    g = r.groupby("code")
    out = k.set_index("code").join(pd.DataFrame({
        "raters": g.size(), "rating": g.rating.mean(), "rating_low": g.rating.min(), "kind": g.kind.agg(lambda s: s.value_counts().index[0]),
        "diameter": g.diameter.median()})).reset_index()
    out.to_csv(PRIVATE / "vetted.csv", index=False)
    s = {"places": len(out), "with_three_ratings": int((out.raters == 3).sum()),
         "correlation_between_raters": w.corr().round(3).to_dict(),
         "share_rated_50_or_more": out.assign(y=out.rating >= 50).groupby("group").y.mean().round(4).to_dict(),
         "share_rated_70_or_more": out.assign(y=out.rating >= 70).groupby("group").y.mean().round(4).to_dict(),
         "n": out.group.value_counts().to_dict(),
         "recorded_said_gone_rated_50": float((out[(out.group == "recorded") & (out.gone == True)].rating >= 50).mean())}
    (RESULTS / "vetting.json").write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))
    print(out.groupby(["group", "kind"]).size().unstack(0).fillna(0).astype(int).to_string())


def names_look():
    """Rings by the raters' judgement among all detections of IN_TEST or more, fort-named townlands against controls."""
    from h3_checks import compare, swap_p, table
    v = pd.read_csv(PRIVATE / "vetted.csv")
    v = v[(v.group == "candidate") & (v.score >= IN_TEST) & v.in_test.astype(bool)]
    g, area, key = Ground(), counted_km2(without_golf=True), pd.read_csv(PRIVATE / "blind_key.csv")
    out = {}
    for name, cut in (("planned: mean rating 50 or more", 50), ("not planned: 30 or more", 30), ("not planned: 70 or more", 70)):
        k = table(key, np.bincount(v[v.rating >= cut].townland.astype(int), minlength=len(g.t)), area)
        out[name] = {**compare(k), "p_label_moved": swap_p(k)[0], "named_townlands_with_one": int((k[k.named == 1].n > 0).sum()),
                     "control_townlands_with_one": int((k[k.named == 0].n > 0).sum())}
    (RESULTS / "third_look.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    sample(float(a[1]), a[2]) if a[0] == "sample" else collect(a[1:]) if a[0] == "collect" else names_look()
