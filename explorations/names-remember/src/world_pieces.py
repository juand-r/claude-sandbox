"""Exploratory: read place names with no dictionary. Which piece of a language's names means "hill", going by the land alone?

    python src/world_pieces.py find            # data/world/pieces/<code>.pkl: recurring pieces of names and their places
    python src/world_pieces.py read            # results/world_pieces.csv, results/world_pieces.json

A piece is a string that recurs at the beginning or end of the words of names, found from the names alone in the way
Zellig Harris found the limits of morphemes: the letter next to it varies. The dictionary is used only to mark the answers.
"""
import collections
import json
import pickle
import sys
import unicodedata

import numpy as np
import pandas as pd

from common import DATA, RESULTS
from world_lists import LANGUAGES, MEANINGS, MIN_PLACES, PREFIX
from world_names import closes, fold, matcher, tokens

W = DATA / "world"
SHORTEST, LONGEST = 3, 9
MOST_OF_ONE_NEIGHBOUR = 0.5             # a piece is dropped if one letter follows (or comes before) it more often than this


def strings(name, code, how):
    """Yields (piece, position, neighbouring letter)."""
    if how in ("last", "first", "token"):
        for t in tokens(name, code):
            yield t, "word", ""
            if how == "token":
                continue
            for n in range(max(SHORTEST, 4), min(LONGEST, len(t) - 1) + 1):
                yield t[:n], "begins", t[n]
            if how == "last":
                for n in range(SHORTEST, min(LONGEST, len(t) - 1) + 1):
                    yield t[-n:], "ends", t[-n - 1]
    elif how == "start":
        s = fold(name, code).strip().removeprefix(PREFIX.get(code, "")).strip()
        for n in range(2, min(LONGEST, len(s)) + 1):
            if closes(s, n) and all(unicodedata.category(c)[0] in "LM" for c in s[:n]):
                yield s[:n], "begins", s[n] if n < len(s) else ""
    else:
        s = "".join(c if unicodedata.category(c)[0] in "LM" else " " for c in fold(name, code))
        ends = [i for i in range(1, len(s) + 1) if closes(s, i)]
        starts = [0] + ends[:-1]
        for i, (a, b) in enumerate(zip(starts, ends)):
            if s[a] != " ":
                yield s[a:b], "inside", ""


def find():
    (W / "pieces").mkdir(exist_ok=True)
    for code, v in LANGUAGES.items():
        names = pd.read_parquet(W / "places" / f"{code}.parquet").name.values
        rows, near, hosts = collections.defaultdict(set), collections.defaultdict(collections.Counter), collections.defaultdict(set)
        for i, n in enumerate(names):
            for p, where, letter in strings(n, code, v[4]):
                rows[p].add(i)
                if where != "word":
                    near[p, where][letter] += 1
        keep = {}
        for p, r in rows.items():
            if len(r) < MIN_PLACES:
                continue
            bad = False
            for where in ("begins", "ends"):
                c = near.get((p, where))
                if c:
                    top, k = max(((a, b) for a, b in c.items() if a), key=lambda x: x[1], default=("", 0))
                    bad |= k / len(r) > MOST_OF_ONE_NEIGHBOUR
            if not bad:
                keep[p] = np.fromiter(r, int)
        # pieces with the very same places are one piece: keep the longest
        seen = {}
        for p in sorted(keep, key=lambda x: (-len(x), x)):
            seen.setdefault(keep[p].tobytes(), p)
        keep = {p: keep[p] for p in seen.values()}
        pickle.dump(keep, open(W / "pieces" / f"{code}.pkl", "wb"))
        print(code, len(names), "places,", len(rows), "strings,", len(keep), "pieces", flush=True)


def log_normal(x, mean, cov):
    d = x - mean
    return -0.5 * (np.einsum("ij,ij->i", d @ np.linalg.inv(cov), d) + np.linalg.slogdet(cov)[1])


def signatures_of_pieces():
    """One row per language and piece: mean rank of the 28 measures over its places, and the meaning the dictionary gives it."""
    from world_land import MEASURES
    words = json.loads((RESULTS / "world_forms.json").read_text())["words"]
    rows = []
    for code in LANGUAGES:
        r = np.load(W / "ranks" / f"{code}.npy")
        f = matcher(words[code], code)
        for p, places in pickle.load(open(W / "pieces" / f"{code}.pkl", "rb")).items():
            says = f(p)
            rows.append([code, p, len(places), next(iter(says)) if len(says) == 1 else "", *r[places].mean(0)])
    return pd.DataFrame(rows, columns=["lang", "piece", "places", "dictionary", *MEASURES])


def read():
    """For every language and meaning, rank all pieces of its names by how much better the land fits the meaning than any piece at all.

    What the land around the meanings looks like is learnt from the languages of other families, as in the main test."""
    from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
    from world_land import MEASURES
    from world_read import MIN_TRAINING_LANGUAGES, ORDER, arrays, load
    x, y, lang, family = arrays(load())
    d = signatures_of_pieces()
    v = d[MEASURES].values - 0.5
    fam = d.lang.map(lambda c: LANGUAGES[c][1]).values
    fit = np.full((len(d), len(ORDER)), -np.inf)
    for g in np.unique(fam):
        train = family != g
        can = np.flatnonzero(np.bincount(y[train], minlength=len(ORDER)) >= MIN_TRAINING_LANGUAGES)
        k = train & np.isin(y, can)
        lda = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=np.full(len(can), 1 / len(can))).fit(x[k], y[k])
        here, other = fam == g, fam != g
        any_piece = log_normal(v[here], v[other].mean(0), np.cov(v[other].T))
        for j, c in enumerate(lda.classes_):
            fit[here, c] = log_normal(v[here], lda.means_[j], lda.covariance_) - any_piece
    out = []
    for code, g in d.groupby("lang", sort=False):
        i = g.index.values
        for c, m in enumerate(ORDER):
            right = g.dictionary.values == m
            s = fit[i, c]
            if right.any() and np.isfinite(s).all():
                order = np.argsort(-s)
                out.append([code, m, len(g), int(right.sum()), int(np.flatnonzero(right[order])[0]) + 1, g.piece.values[order[0]],
                            float(s[order[0]]), " ".join(g.piece.values[order[:8]]), g.piece.values[order][right[order]][0]])
    t = pd.DataFrame(out, columns=["lang", "meaning", "pieces", "right_pieces", "rank_of_first_right", "best_piece", "score", "best_eight", "first_right"])
    t.to_csv(RESULTS / "world_pieces.csv", index=False)
    chance = (t.right_pieces / t.pieces)
    big = t.pieces >= 100
    res = {name: {"cases": int(k.sum()), "languages": int(t.lang[k].nunique()), "best_piece_right": int((t.rank_of_first_right[k] == 1).sum()),
                  "expected_by_chance": round(float(chance[k].sum()), 1), "right_among_first_five": int((t.rank_of_first_right[k] <= 5).sum()),
                  "expected_first_five": round(float((1 - (1 - chance[k]) ** 5).sum()), 1)}
           for name, k in (("all languages", big | ~big), ("languages with 100 pieces or more", big))}
    (RESULTS / "world_pieces.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"find": find, "read": read}[sys.argv[1]]()
