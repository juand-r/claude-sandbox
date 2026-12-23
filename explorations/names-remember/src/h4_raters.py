"""H4 of the pre-registration: do blind raters see more rings in unexplained fort-named townlands?

    python src/h4_raters.py freeze RUN_ID [RUN_ID ...]   # ratings and agreed places, before any join with names
    python src/h4_raters.py test                         # the comparison
    python src/h4_raters.py bound                        # exploratory: what the result rules out -> results/h4_bound.json
"""
import hashlib
import json
import sys

import numpy as np
import pandas as pd
import shapely

import ratings as R
from common import PRIVATE, RESULTS
from ground import Ground, counted_km2
from matched import odds_ratio

EDGE_M = 15           # townland outlines are simplified, so allow this much


def freeze(runs):
    """Collect the marks of all runs, write them once, and print a fingerprint for the log."""
    parts = [R.from_journal(R.journal_of(r)) for r in runs]
    marks, seen = pd.concat([p[0] for p in parts]), pd.concat([p[1] for p in parts])
    im = pd.read_csv(PRIVATE / "blind_map.csv")
    count = seen.groupby("image").rater.nunique().reindex(im.image, fill_value=0)
    if (count != 3).any():
        sys.exit(f"{(count != 3).sum()} images do not have three ratings: {count[count != 3].index[:10].tolist()}")
    f = PRIVATE / "blind_ratings.csv"
    if f.exists():
        sys.exit(f"{f} exists; ratings are frozen once")
    marks.sort_values(["rater", "image", "x"]).to_csv(f, index=False)
    digest = hashlib.sha256(f.read_bytes()).hexdigest()
    (RESULTS / "h4_frozen.json").write_text(json.dumps({"marks": len(marks), "images": len(im), "sha256": digest}, indent=1))
    print(len(marks), "marks on", len(im), "images; sha256", digest)


def townland_marks(g, key, need=2):
    """Agreed places that lie in their townland and away from everything in the register."""
    m = pd.read_csv(PRIVATE / "blind_ratings.csv")
    m = R.merge_parts(R.to_ground(m, pd.read_csv(PRIVATE / "blind_map.csv")))
    a = R.agreed(m, need)
    a["townland"] = a.code.map(key.set_index("code").townland)
    a = a[shapely.dwithin(g.geom[a.townland.values], shapely.points(a.E.values, a.N.values), EDGE_M)].copy()
    a["unrecorded"] = g.unrecorded(a.E.values, a.N.values)
    return a.reset_index(drop=True)


def permutation_p(y, named, sets, n=20000, seed=0):
    """Exact-style check: move the 'named' label at random within each matched set."""
    rng = np.random.default_rng(seed)
    s = pd.factorize(sets)[0]
    size, hits = np.bincount(s), np.bincount(s, y)
    observed = (y * named).sum()
    p = hits / size
    sim = (rng.random((n, len(size))) < p).sum(1)
    return float((1 + (sim >= observed).sum()) / (1 + n))


def compare(g, key, places, min_conf, area):
    k = key[key.group != "known"].copy()
    hit = places[(places.confidence >= min_conf) & places.unrecorded]
    k["y"] = k.code.isin(set(hit.code)).astype(int)
    k["named"] = (k.group == "named").astype(int)
    k["a"] = np.log(np.maximum(area[k.townland.values], 0.01))
    r = odds_ratio(k.y, k[["named", "a"]].values, k.set.values, n_boot=2000)
    n = k.groupby("named").y.agg(["sum", "count"])
    return r | {"named_positive": int(n.loc[1, "sum"]), "named": int(n.loc[1, "count"]), "control_positive": int(n.loc[0, "sum"]),
                "controls": int(n.loc[0, "count"]), "p_permutation": permutation_p(k.y.values, k.named.values, k.set.values)}


def test():
    g, area = Ground(), counted_km2()
    key = pd.read_csv(PRIVATE / "blind_key.csv")
    a = townland_marks(g, key)
    a.to_csv(PRIVATE / "h4_places.csv", index=False)
    out = {"primary: two of three raters, mean confidence 50 or more": compare(g, key, a, R.MIN_CONFIDENCE, area),
           "exploratory: mean confidence 20 or more": compare(g, key, a, 20, area),
           "exploratory: mean confidence 70 or more": compare(g, key, a, 70, area)}
    # hidden known cases: what share of recorded rings do the raters see?
    kn = key[key.group == "known"]
    reg = g.reg[g.reg.ring & (g.reg.LOCATION_STATUS == "Located")]
    i, j = shapely.STRtree(shapely.points(reg.E.values, reg.N.values)).query(g.geom[kn.townland.values], predicate="contains")
    truth = reg.iloc[j][["E", "N", "gone"]].reset_index(drop=True)
    truth = truth[g.survey_at(truth.E, truth.N) > 0]
    b = a[a.confidence >= R.MIN_CONFIDENCE].reset_index(drop=True)
    seen = R.compare(b, truth)[0] >= 0
    out["hidden known rings"] = {"rings": len(truth), "seen_upstanding": float(seen[~truth.gone.values].mean()),
                                 "upstanding": int((~truth.gone).sum()), "seen_said_gone": float(seen[truth.gone.values].mean())}
    (RESULTS / "h4.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def bound(n=400_000, seed=0):
    """Largest share of the unexplained names that could hide a fort as visible as the recorded ones said to be gone.

    Uniform priors on three shares: named townlands with a ring, controls with a ring, recorded gone rings seen.
    If a share f of the named townlands holds such a fort, P(ring | named) = 1 - (1 - P(ring | control)) (1 - f v)."""
    r = json.loads((RESULTS / "h4.json").read_text())
    m, k = r["primary: two of three raters, mean confidence 50 or more"], r["hidden known rings"]
    gone = k["rings"] - k["upstanding"]
    seen = round(gone * k["seen_said_gone"])
    rng = np.random.default_rng(seed)
    named, control, v = (rng.beta(a + 1, b - a + 1, n) for a, b in
                         ((m["named_positive"], m["named"]), (m["control_positive"], m["controls"]), (seen, gone)))
    f = (1 - (1 - named) / (1 - control)) / v
    c, s = m["control_positive"] / m["controls"], seen / gone
    out = {"gone_rings": gone, "gone_rings_seen": seen, "expected_if_all_hide_one": m["named"] * (1 - (1 - c) * (1 - s)),
           "observed": m["named_positive"], "share_median": float(np.median(f)), "share_upper_95": float(np.quantile(f, 0.95)),
           "share_upper_975": float(np.quantile(f, 0.975))}
    (RESULTS / "h4_bound.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"freeze": lambda: freeze(sys.argv[2:]), "test": test, "bound": bound}[sys.argv[1]]()
