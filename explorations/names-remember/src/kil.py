"""KIL can be cill (church) or coill (wood). What does the land say about the KIL names with no official Irish form? (exploratory)"""
import json

import numpy as np

import lexicon
import names
from common import RESULTS
from signatures import monument_table, neighbours


def main(n_boot=4000):
    t, _, d, geom = names.load()
    has, exp = monument_table(t, d, geom, neighbours(t))
    has, exp = (x["church or church site"].values.astype(float) for x in (has, exp))
    kil = t.ENGLISH.fillna("").str.upper().str.match(r"^KILL?(?!EEN)").values
    m = lexicon.members(t.GAEILGE)
    is_ = {w: np.isin(np.arange(len(t)), m[w]) for w in ("cill", "coill")}
    sets = {"church (cill)": kil & is_["cill"] & ~is_["coill"], "wood (coill)": kil & is_["coill"] & ~is_["cill"], "no Irish form": kil & (t.GAEILGE == "").values}
    rng = np.random.default_rng(0)
    out, boot = {}, {}
    for k, s in sets.items():
        i = np.flatnonzero(s)
        out[k] = {"townlands": len(i), "with_church": float(has[i].mean()), "expected": float(exp[i].mean()), "excess": float((has[i] - exp[i]).mean())}
        b = rng.integers(0, len(i), (n_boot, len(i)))
        boot[k] = (has[i] - exp[i])[b].mean(1)
    c, w, u = (np.r_[out[k]["excess"], boot[k]] for k in sets)
    q = (u - w) / (c - w)
    out["share of the unsettled names that are churches"] = {"estimate": float(q[0]), "ci": [float(x) for x in np.percentile(q[1:], [2.5, 97.5])]}
    (RESULTS / "kil.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
