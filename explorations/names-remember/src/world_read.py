"""H6: can a reader that has only seen the land around words of other language families tell what a word means?

    python src/world_read.py signatures        # -> results/world_signatures.csv
    python src/world_read.py develop           # the three development languages only, for checking the program
    python src/world_read.py null K PER_PART   # one part of the shuffled runs -> data/world/null<K>.npy
    python src/world_read.py test              # -> results/h6.json, results/h6_cases.csv
    python src/world_read.py explore           # not planned in advance: far languages only, by number of places -> results/h6_explore.json
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

from common import DATA, RESULTS
from world_land import MEASURES, TERRAIN
from world_lists import DEVELOPMENT, LANGUAGES, MEANINGS, MIN_PLACES

W = DATA / "world"
MIN_TRAINING_LANGUAGES = 3
SHUFFLES = 10_000
SEED = 20261223
ORDER = list(MEANINGS)


def signatures():
    m = pd.read_parquet(W / "match.parquet")
    rows = []
    for code in LANGUAGES:
        r = np.load(W / "ranks" / f"{code}.npy")
        q = m[m.lang == code]
        for meaning, g in q.groupby("meaning"):
            if len(g) >= MIN_PLACES:
                rows.append([code, meaning, len(g), *r[g.row.values].mean(0)])
    d = pd.DataFrame(rows, columns=["lang", "meaning", "places", *MEASURES])
    d.to_csv(RESULTS / "world_signatures.csv", index=False, float_format="%.5f")
    print(len(d), "cases")


def load():
    d = pd.read_csv(RESULTS / "world_signatures.csv")
    d["family"] = d.lang.map(lambda c: LANGUAGES[c][1])
    return d


def read(x, y, lang, family, same_family=False, near=None):
    """Probability of every meaning for every case, from readers trained on other families (or, if asked, on all other languages).

    near: optional table (language by language, True if close together); close languages are then left out of the training too."""
    out = np.zeros((len(x), len(ORDER)))
    group = lang if same_family or near is not None else family
    for g in np.unique(group):
        test, train = group == g, group != g
        if near is not None:
            train = (family != family[test][0]) & ~near.loc[g, lang].values
        n = np.bincount(y[train], minlength=len(ORDER))
        can = np.flatnonzero(n >= MIN_TRAINING_LANGUAGES)
        k = train & np.isin(y, can)
        lda = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=np.full(len(can), 1 / len(can)))
        lda.fit(x[k], y[k])
        out[np.ix_(test, lda.classes_)] = lda.predict_proba(x[test])
    return out


def places_of_truth(p, y):
    """1 if the true meaning is ranked first, 2 if second, and so on; a meaning that cannot be answered counts as last."""
    t = p[np.arange(len(y)), y]
    return np.where(t > 0, (p > t[:, None]).sum(1) + 1, len(ORDER))


def arrays(d, measures=MEASURES):
    return d[measures].values - 0.5, d.meaning.map(ORDER.index).values, d.lang.values, d.family.values


def develop():
    d = load()
    p = read(*arrays(d))
    d["rank"] = places_of_truth(p, d.meaning.map(ORDER.index).values)
    d["answer"] = [ORDER[i] for i in p.argmax(1)]
    k = d.lang.isin(DEVELOPMENT)
    print(d[k][["lang", "meaning", "places", "answer", "rank"]].to_string(index=False))


def null(part, per_part):
    """Shuffle the meanings within every language, train again, count first and top-three places among the test cases."""
    d = load()
    x, y, lang, family = arrays(d)
    test = ~d.lang.isin(DEVELOPMENT).values
    rng = np.random.default_rng([SEED, part])
    out = np.empty((per_part, 2))
    for i in range(per_part):
        s = y.copy()
        for c in np.unique(lang):
            k = np.flatnonzero(lang == c)
            s[k] = s[rng.permutation(k)]
        r = places_of_truth(read(x, s, lang, family), s)[test]
        out[i] = (r == 1).mean(), (r <= 3).mean()
        if i % 100 == 0:
            print(part, i, flush=True)
    np.save(W / f"null{part}.npy", out)


def summary(d, r, test):
    k = test
    by_lang = pd.Series(r[k] == 1).groupby(d.lang.values[k]).mean()
    return {"cases": int(k.sum()), "first": float((r[k] == 1).mean()), "first_three": float((r[k] <= 3).mean()),
            "mean_over_languages": float(by_lang.mean()), "languages": int(len(by_lang))}


def test():
    d = load()
    x, y, lang, family = arrays(d)
    k = ~d.lang.isin(DEVELOPMENT).values
    p = read(x, y, lang, family)
    r = places_of_truth(p, y)
    out = {"main": summary(d, r, k)}
    n = np.concatenate([np.load(f) for f in sorted(W.glob("null[0-9]*.npy"))])
    assert len(n) >= SHUFFLES, len(n)
    n = n[:SHUFFLES]
    out["shuffled"] = {"runs": len(n), "first_mean": float(n[:, 0].mean()), "first_max": float(n[:, 0].max()),
                       "first_three_mean": float(n[:, 1].mean()), "first_three_max": float(n[:, 1].max()),
                       "p_first": float((1 + (n[:, 0] >= out["main"]["first"] - 1e-12).sum()) / (1 + len(n))),
                       "p_first_three": float((1 + (n[:, 1] >= out["main"]["first_three"] - 1e-12).sum()) / (1 + len(n)))}
    cover = [m for m in MEASURES if m not in TERRAIN]
    for name, ms in (("terrain_only", TERRAIN), ("cover_only", cover)):
        out[name] = summary(d, places_of_truth(read(*arrays(d, ms)), y), k)
    out["same_family_allowed"] = summary(d, places_of_truth(read(x, y, lang, family, same_family=True), y), k)
    q = d[["lang", "family", "meaning", "places"]].copy()
    q["place_of_truth"], q["answer"], q["sure"] = r, [ORDER[i] for i in p.argmax(1)], p.max(1).round(3)
    q["second"], q["third"] = ([ORDER[i] for i in np.argsort(-p, 1)[:, j]] for j in (1, 2))
    q["test"] = k
    q.to_csv(RESULTS / "h6_cases.csv", index=False)
    t = q[k]
    out["by_meaning"] = {m: {"cases": len(g), "first": float((g.place_of_truth == 1).mean()), "first_three": float((g.place_of_truth <= 3).mean())}
                         for m, g in t.groupby("meaning")}
    out["by_language"] = {LANGUAGES[c][0]: {"cases": len(g), "first": int((g.place_of_truth == 1).sum()), "first_three": int((g.place_of_truth <= 3).sum())}
                          for c, g in t.groupby("lang")}
    (RESULTS / "h6.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({a: b for a, b in out.items() if not a.startswith("by_")}, indent=1))


FAR_KM = 3000


def centres():
    """Unit vector to the middle of every language's places."""
    out = {}
    for c in LANGUAGES:
        p = np.radians(pd.read_parquet(W / "places" / f"{c}.parquet")[["lon", "lat"]].values)
        v = np.stack([np.cos(p[:, 1]) * np.cos(p[:, 0]), np.cos(p[:, 1]) * np.sin(p[:, 0]), np.sin(p[:, 1])], 1).mean(0)
        out[c] = v / np.linalg.norm(v)
    return pd.DataFrame(out).T


def far_shuffles(job):
    """First-place shares with meanings shuffled within languages, for readers that learn only from far, unrelated languages."""
    seed, n, near = job
    d = load()
    x, y, lang, family = arrays(d)
    k, rng, out = ~d.lang.isin(DEVELOPMENT).values, np.random.default_rng([SEED + 1, seed]), []
    for _ in range(n):
        s = y.copy()
        for c in np.unique(lang):
            i = np.flatnonzero(lang == c)
            s[i] = s[rng.permutation(i)]
        out.append((places_of_truth(read(x, s, lang, family, near=near), s)[k] == 1).mean())
    return out


def explore(shuffles=200):
    d = load()
    x, y, lang, family = arrays(d)
    k = ~d.lang.isin(DEVELOPMENT).values
    v = centres()
    near = pd.DataFrame(6371 * np.arccos(np.clip(v.values @ v.values.T, -1, 1)) < FAR_KM, v.index, v.index)
    r = places_of_truth(read(x, y, lang, family, near=near), y)
    print(summary(d, r, k), flush=True)
    with ProcessPoolExecutor(4) as ex:
        null = np.concatenate(list(ex.map(far_shuffles, [(i, shuffles // 4, near) for i in range(4)])))
    kin = {c: v[1] for c, v in LANGUAGES.items()}
    teachers = [sum(kin[q] != kin[c] and not near.loc[c, q] for q in np.unique(lang)) for c in np.unique(lang[k])]
    out = {f"unrelated and more than {FAR_KM} km away": summary(d, r, k) | {
        "shuffled_mean": float(np.mean(null)), "shuffled_max": float(np.max(null)), "shuffles": shuffles,
        "training_languages_median": float(np.median(teachers))}}
    q = pd.read_csv(RESULTS / "h6_cases.csv")
    q = q[q.test]
    out["by_places"] = {name: {"cases": len(g), "first": float((g.place_of_truth == 1).mean())}
                        for name, g in q.groupby(pd.cut(q.places, [0, 50, 200, 1000, 1e9], labels=["25 to 50", "51 to 200", "201 to 1,000", "more than 1,000"]), observed=True)}
    out["by_family"] = {f: {"cases": len(g), "first": int((g.place_of_truth == 1).sum()), "first_three": int((g.place_of_truth <= 3).sum())} for f, g in q.groupby("family")}
    (RESULTS / "h6_explore.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    a = sys.argv[1:]
    {"signatures": signatures, "develop": develop, "test": test, "explore": explore}[a[0]]() if a[0] != "null" else null(int(a[1]), int(a[2]))
