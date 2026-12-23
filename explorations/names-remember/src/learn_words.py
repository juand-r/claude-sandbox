"""Which letter strings in townland names go with which monuments? No dictionary is used.

For each kind of monument a baseline predicts, for every townland, the chance of
having one from its area and from how common that monument is nearby. A letter
string is interesting if townlands containing it have many more (or fewer) of the
monument than the baseline expects. Strings are picked greedily: after each pick,
the townlands containing it are set aside, so the next pick has to explain
something new. This is how sequence motifs are found in genetics.
"""
import json
from collections import Counter, defaultdict

import numpy as np
import pandas as pd
import shapely
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from shapely import STRtree

import names
from common import RESULTS

GROUPS = {
    "ringfort or enclosure": names.RING_CLASS.pattern,
    "church or church site": r"^(Church|Ecclesiastical)",
    "monastery or friary": r"^Religious house",
    "holy well": r"^Ritual site - holy well",
    "castle": r"^(Castle|Bawn|Fortified house)",
    "megalithic tomb": r"^Megalithic",
    "standing stone": r"^(Standing stone|Stone row|Stone circle)",
    "cairn": r"^Cairn",
    "barrow or mound": r"^(Barrow|Mound|Tumulus|Ring-ditch)",
    "souterrain": r"^Souterrain",
    "children's burial ground": r"^Children",
    "crannog": r"^Crannog",
    "mill": r"^(Water mill|Mill|Windmill)",
    "bridge": r"^Bridge",
    "wayside or high cross": r"^(Cross|High cross|Wayside cross)",
    "ancient road": r"^Road",
}
NEAR_KM = 8
MIN_TOWNLANDS = 20
PICKS = 6
Z_MIN = 6.0          # far beyond chance for about 300,000 string and monument pairs


def strings(name, lo=3, hi=9):
    """All letter strings of 3 to 9 letters inside the words of a name; ^ marks a word start."""
    out = set()
    for w in "".join(c if c.isalpha() else " " for c in name.upper()).split():
        w = "^" + w
        for a in range(len(w)):
            for b in range(a + lo + (w[a] == "^"), min(len(w), a + hi + 1) + 1):
                out.add(w[a:b])
    return out


def baseline(has, area, density):
    """P(monument) = 1 - exp(-exp(a + b log area + c log density)), fitted by maximum likelihood."""
    X = np.column_stack([np.ones(len(area)), np.log(area), np.log(density)])
    X[:, 1:] -= X[:, 1:].mean(0)

    def nll(b):
        rate = np.exp(np.clip(X @ b, -20, 4))
        p = np.clip(-np.expm1(-rate), 1e-9, 1 - 1e-9)
        d = np.where(has, rate * (1 - p) / p, -rate)
        return -(np.where(has, np.log(p), np.log1p(-p))).sum(), -(X * d[:, None]).sum(0)
    r = minimize(nll, [np.log(-np.log1p(-has.mean())), 1, 1], jac=True, method="BFGS")
    return -np.expm1(-np.exp(X @ r.x))


def main():
    t, _, d, geom = names.load()
    d = d[d.LOCATION_STATUS == "Located"]
    tree = STRtree(geom)
    centres = cKDTree(t[["cx", "cy"]].values)
    near = centres.query_ball_point(t[["cx", "cy"]].values, NEAR_KM * 1000)
    rows, cols = np.concatenate([np.full(len(v), i) for i, v in enumerate(near)]), np.concatenate(near)
    from scipy.sparse import csr_matrix
    nb = csr_matrix((np.ones(len(rows), "float32"), (rows, cols)), shape=(len(t), len(t)))
    land = nb @ t.ha.values

    where = defaultdict(list)
    for i, n in enumerate(t.ENGLISH.fillna("")):
        for s in strings(n):
            where[s].append(i)
    where = {s: np.array(v) for s, v in where.items() if len(v) >= MIN_TOWNLANDS}
    keys = np.array(sorted(where))
    inc = csr_matrix((np.ones(sum(len(where[k]) for k in keys), "float32"),
                      (np.repeat(np.arange(len(keys)), [len(where[k]) for k in keys]), np.concatenate([where[k] for k in keys]))),
                     shape=(len(keys), len(t)))
    print(len(keys), "letter strings,", len(GROUPS), "kinds of monument")
    irish = [set(names.plain(g).split()) for g in t.GAEILGE]
    total = Counter(w for s in irish for w in s)
    n_irish = sum(bool(s) for s in irish)

    out = {}
    for g, pat in GROUPS.items():
        q = d[d.MONUMENT_CLASS.fillna("").str.match(pat)]
        i, _ = tree.query(shapely.points(q.E.values, q.N.values), predicate="within")[::-1]
        count = np.bincount(i, minlength=len(t))
        has = count > 0
        dens = (nb @ count - count + 0.5) / (land - t.ha.values + 50)
        p = baseline(has, t.ha.values, dens)
        res = {"townlands_with": int(has.sum()), "more": [], "fewer": []}
        for sign, key in ((1, "more"), (-1, "fewer")):
            live = np.ones(len(t), "float32")
            for _ in range(PICKS):
                o, e, v = inc @ (has * live), inc @ (p * live), inc @ (p * (1 - p) * live)
                z = sign * (o - e) / np.sqrt(np.maximum(v, 1.0))
                b = int(np.argmax(z))
                if z[b] < Z_MIN:
                    break
                members = where[keys[b]][live[where[keys[b]]] > 0]
                words = Counter(w for m in members for w in irish[m])
                known = sum(bool(irish[m]) for m in members)
                ll = {w: c * np.log(c * n_irish / (max(known, 1) * total[w])) for w, c in words.items() if c >= 3}
                best = max(ll, key=ll.get) if ll else ""
                res[key].append({"string": keys[b], "townlands": int(len(members)), "with_monument": int(o[b]),
                                 "expected": round(float(e[b]), 2), "ratio": round(float(o[b] / e[b]), 4), "z": round(float(z[b]), 1),
                                 "irish_word": best, "examples": t.ENGLISH.iloc[members[:3]].tolist()})
                live[where[keys[b]]] = 0
        out[g] = res
        show = lambda L: "; ".join(f"{r['string']} x{r['ratio']:.2f} ({r['irish_word']})" for r in L)
        print(f"{g:26s} MORE {show(res['more'])}\n{'':26s} FEWER {show(res['fewer'])}", flush=True)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "learned_words.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
