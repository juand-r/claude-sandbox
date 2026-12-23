"""Is the result of H3 carried by a few townlands, by the kind of ground, or by any name at all? Checks made after seeing it.

    python src/h3_checks.py        # -> results/h3_checks.json
"""
import json

import numpy as np
import pandas as pd

import h3_detector as H
import ratings as R
from common import PRIVATE, RESULTS
from ground import Ground, counted_km2, golf, on
from matched import odds_ratio


def swap_p(k, n=20000, seed=0):
    """Give the name to a random townland of its set, with a chance in proportion to its land, and count detections again."""
    rng = np.random.default_rng(seed)
    total = np.zeros(n)
    for _, g in k.groupby("set"):
        if g.n.sum():
            total += rng.choice(g.n.values, n, p=g.a.values / g.a.sum())
    seen = k.n[k.named == 1].sum()
    return float((1 + (total >= seen).sum()) / (1 + n)), float(total.mean())


def table(key, count, area):
    k = key[key.group != "known"].copy()
    k["n"], k["a"], k["named"] = count[k.townland.values], area[k.townland.values], (k.group == "named").astype(int)
    return k


def compare(k):
    w = k.pivot_table(index="set", columns="named", values=["n", "a"], aggfunc="sum", fill_value=0)
    args = [w[(v, c)].values.astype(int if v == "n" else float) for c in (1, 0) for v in ("n", "a")]
    rr, p = H.rate_ratio(*args)
    lo, hi = H.bootstrap(*args)
    return {"rate_ratio": rr, "lo": float(lo), "hi": float(hi), "p_poisson": p, "named": int(args[0].sum()), "control": int(args[2].sum()),
            "named_km2": float(args[1].sum()), "control_km2": float(args[3].sum())}


def main():
    g, area = Ground(), counted_km2()
    d = H.detections(g)
    key = pd.read_csv(PRIVATE / "blind_key.csv")
    thr = json.loads((RESULTS / "h3.json").read_text())["threshold"]
    hit = d[d.score >= thr]
    count = np.bincount(hit.townland, minlength=len(g.t))
    k = table(key, count, area)
    out = {"as registered": compare(k)}
    for name in ("named", "control"):
        c = k[k.group == name].n
        out[f"detections per {name} townland"] = {int(a): int(b) for a, b in c.value_counts().sort_index().items()}
    out["named label moved at random within sets"] = dict(zip(("p", "expected_named_detections"), swap_p(k)))
    y = (k.n > 0).astype(int)
    r = odds_ratio(y, np.c_[k.named, np.log(np.maximum(k.a, .01))], k.set.values, n_boot=2000)
    out["any detection in the townland"] = {**r, "named_share": float(y[k.named == 1].mean()), "control_share": float(y[k.named == 0].mean())}
    one = k.assign(n=np.minimum(k.n, 1))
    out["at most one detection per townland"] = compare(one)
    out["by threshold"] = {f"{t:g}": compare(table(key, np.bincount(d[d.score >= t].townland, minlength=len(g.t)), area))
                           for t in (0.5, 0.8, 0.9, 0.95, 0.98, 0.99, thr, 0.998, 0.999)}
    m = pd.read_csv(PRIVATE / "h4_places.csv")
    b = hit[hit.townland.isin(k.townland)]
    near = [int(((np.hypot(m.E - e, m.N - n) <= 40) & (m.confidence >= R.MIN_CONFIDENCE)).any()) for e, n in zip(b.E, b.N)]
    any_mark = [int((np.hypot(m.E - e, m.N - n) <= 40).any()) for e, n in zip(b.E, b.N)]
    named = b.townland.isin(k[k.named == 1].townland).values
    out["detections the raters agreed on"] = {"named": int(np.sum(np.array(near)[named])), "control": int(np.sum(np.array(near)[~named])),
                                              "named, any confidence": int(np.sum(np.array(any_mark)[named])), "control, any confidence": int(np.sum(np.array(any_mark)[~named]))}
    out["by survey"] = {s: [int((named & (b.survey.values == s)).sum()), int((~named & (b.survey.values == s)).sum())] for s in b.survey.unique()}
    # the same test without golf courses, whose greens the network takes for forts: threshold set again by the same rule
    greens = on(golf(), hit.E.values, hit.N.values)
    in_test = hit.townland.isin(k.townland).values
    named_all = hit.townland.isin(k[k.named == 1].townland).values
    d2, area2 = d[~on(golf(), d.E.values, d.N.values)], counted_km2(without_golf=True)
    kind = ~g.t.fort.values & ~g.t.ambiguous.values & (g.t.rings_near.values == 0)
    kind[key[key.group != "known"].townland.values] = False
    s = d2[kind[d2.townland.values]].score.values
    thr2 = float(s[int(round(H.RATE * area2[kind].sum())) - 1])
    k2 = table(key, np.bincount(d2[d2.score >= thr2].townland, minlength=len(g.t)), area2)
    y = (k2.n > 0).astype(int)
    r = odds_ratio(y, np.c_[k2.named, np.log(np.maximum(k2.a, .01))], k2.set.values, n_boot=2000)
    out["golf"] = {"share_of_all_detections_on_golf_land": float(greens.mean()), "share_of_land": float(1 - area2.sum() / area.sum()),
                   "named_detections_on_golf": int((greens & named_all).sum()), "control_detections_on_golf": int((greens & in_test & ~named_all).sum()),
                   "without golf": {**compare(k2), "threshold": thr2, "p_label_moved": swap_p(k2)[0]},
                   "without golf, any detection": {**r, "named_share": float(y[k2.named == 1].mean()), "control_share": float(y[k2.named == 0].mean())}}
    (RESULTS / "h3_checks.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({a: b for a, b in out.items() if a in ("as registered", "golf", "any detection in the townland")}, indent=1))


if __name__ == "__main__":
    main()
