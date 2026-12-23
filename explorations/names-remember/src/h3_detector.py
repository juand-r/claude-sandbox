"""H3 of the pre-registration: does the detector fire more often in unexplained fort-named
townlands than in their matched controls?

One survey is used per place (the finest that covers it), so overlapping surveys
cannot give a place two chances. Land within 75 m of a register entry or inside a
register zone counts for nothing, neither as area nor as detections. The threshold
comes from control-type townlands that are in no matched set.
"""
import json

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import binom

import grid
from common import DATA, PRIVATE, RESULTS
from ground import Ground, counted_km2

RATE = 0.10            # detections per km2 on control-type land


def rate_ratio(n_named, a_named, n_ctrl, a_ctrl):
    """Conditional Poisson rate ratio over sets: estimate and one-sided p for ratio above 1."""
    tot = n_named + n_ctrl
    use = (tot > 0) & (a_named > 0) & (a_ctrl > 0)
    x, m, q = n_named[use].sum(), tot[use], a_named[use] / (a_named[use] + a_ctrl[use])

    def score(b):
        r = np.exp(b)
        return x - (m * r * q / (r * q + 1 - q)).sum()
    if x == 0:
        return 0.0, 1.0
    if x == m.sum():
        return np.inf, float(np.prod(q ** m))
    est = float(np.exp(brentq(score, -12, 12)))
    dist = np.ones(1)                      # exact null distribution of the named count
    for mi, qi in zip(m, q):
        dist = np.convolve(dist, binom.pmf(np.arange(mi + 1), mi, qi))
    return est, float(min(1.0, dist[int(x):].sum()))


def bootstrap(n_named, a_named, n_ctrl, a_ctrl, n=2000, seed=0):
    """95% interval from resampling sets; all resamples are solved together by Newton's method."""
    rng = np.random.default_rng(seed)
    tot = n_named + n_ctrl
    q = a_named / np.maximum(a_named + a_ctrl, 1e-12)
    ok = (tot > 0) & (q > 0) & (q < 1)
    w = rng.multinomial(len(tot), np.full(len(tot), 1 / len(tot)), size=n)[:, ok].astype(float)
    x, m, off = n_named[ok], tot[ok], np.log(q[ok] / (1 - q[ok]))
    X, M = w @ x, w @ m
    b = np.zeros(n)
    for _ in range(60):
        p = 1 / (1 + np.exp(-(b[:, None] + off)))
        step = (X - (w * m * p).sum(1)) / np.maximum((w * m * p * (1 - p)).sum(1), 1e-9)
        b = np.clip(b + np.clip(step, -1, 1), -12, 12)
    r = np.where(X == 0, 0.0, np.where(X == M, np.inf, np.exp(b)))
    return np.percentile(r, [2.5, 97.5])


def detections(g):
    """Out-of-fold peaks on land that counts, each taken from the one survey used at that place."""
    d = pd.concat([pd.read_pickle(p) for p in sorted((DATA / "detector").glob("scan*.pkl"))], ignore_index=True)
    own = d.survey.map({s: k + 1 for k, s in enumerate(grid.SURVEY_ORDER)}).values
    d = d[g.survey_at(d.E, d.N) == own]
    d = d[g.unrecorded(d.E.values, d.N.values)].copy()
    d["townland"] = g.townland_at(d.E.values, d.N.values)
    return d[d.townland >= 0].sort_values("score", ascending=False, ignore_index=True)


def main():
    g = Ground()
    t, area = g.t, counted_km2()
    d = detections(g)
    key = pd.read_csv(PRIVATE / "blind_key.csv")
    key = key[key.group != "known"]
    kind = ~t.fort.values & ~t.ambiguous.values & (t.rings_near.values == 0)
    kind[key.townland.values] = False
    k2 = area[kind].sum()
    s = d[kind[d.townland.values]].score.values
    threshold = float(s[int(round(RATE * k2)) - 1])
    n = np.bincount(d[d.score >= threshold].townland, minlength=len(t))
    k = key.assign(n=n[key.townland.values], a=area[key.townland.values])
    w = k.pivot_table(index="set", columns="group", values=["n", "a"], aggfunc="sum", fill_value=0)
    args = [w[(v, c)].values.astype(int if v == "n" else float) for c in ("named", "control") for v in ("n", "a")]
    rr, p = rate_ratio(*args)
    lo, hi = bootstrap(*args)
    out = {"threshold": threshold, "threshold_land_km2": float(k2), "sets": len(w), "named_detections": int(args[0].sum()),
           "named_km2": float(args[1].sum()), "control_detections": int(args[2].sum()), "control_km2": float(args[3].sum()),
           "rate_ratio": rr, "lo": float(lo), "hi": float(hi), "p_one_sided": p}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "h3.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
