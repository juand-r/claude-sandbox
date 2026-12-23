"""Are word signatures a property of the word? Match each word's signature in one half of the country to the other half."""
import json

import numpy as np
import pandas as pd

import lexicon
import names
from common import DATA, RESULTS
from learn_words import GROUPS
from signatures import TEXT, monument_table, neighbours, signature


def vectors(rows_by_word, words, resid, sd, has, exp):
    s = pd.DataFrame({w: signature(np.array(rows_by_word[w]), resid, sd, has, exp) for w in words}).T
    for g in GROUPS:
        s[g] = np.log(s[g].astype(float))
    return s.astype(float)


def match(a, b):
    """For each word in a, the rank of the same word among all words of b by correlation of scaled signatures."""
    scale = np.sqrt((a.var() + b.var()) / 2)
    x, y = (a - a.mean()) / scale, (b - b.mean()) / scale
    x, y = x.div(np.linalg.norm(x, axis=1), axis=0), y.div(np.linalg.norm(y, axis=1), axis=0)
    c = x.values @ y.values.T
    return (c >= np.diag(c)[:, None]).sum(1), c


def main():
    t, _, d, geom = names.load()
    nb = neighbours(t)
    land = pd.read_pickle(DATA / "derived" / "land.pkl")
    k = np.maximum(np.asarray(nb.sum(1)).ravel(), 1)
    resid = pd.DataFrame({c: land[c].values - (nb @ land[c].values) / k for c in TEXT})
    sd = resid.std()
    has, exp = monument_table(t, d, geom, nb)
    m = lexicon.members(t.GAEILGE)
    words = list(m)
    out = {}
    every = np.concatenate([np.array(r) for r in m.values()])
    for name, side in (("west and east", t.cx.values < np.median(t.cx.values[every])),
                       ("south and north", t.cy.values < np.median(t.cy.values[every]))):
        half = [{w: [r for r in m[w] if side[r] == s] for w in words} for s in (True, False)]
        use = [w for w in words if min(len(h[w]) for h in half) >= 30]
        a, b = (vectors(h, use, resid, sd, has, exp) for h in half)
        r1, c = match(a, b)
        r2, _ = match(b, a)
        rank = np.r_[r1, r2]
        rng = np.random.default_rng(0)
        null = [np.mean([(c[p, np.arange(len(use))] >= c.max(0)).mean()]) for p in (rng.permutation(len(use)) for _ in range(2000))]
        meaning = np.array([lexicon.WORDS[w][2] for w in use])
        top = np.array(use)[c.argmax(1)]
        out[name] = {"words": len(use), "right_first": float((rank == 1).mean()), "right_in_top_5": float((rank <= 5).mean()),
                     "chance_first": 1 / len(use), "p": float((1 + (np.array(null) >= (r2 == 1).mean()).sum()) / 2001),
                     "class_right": float(np.mean([lexicon.WORDS[x][2] == y for x, y in zip(top, meaning)])),
                     "class_chance": float(np.mean([(meaning == y).mean() for y in meaning])),
                     "matches": {w: str(x) for w, x in zip(use, top)}}
        print(name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out[name].items()})
    (RESULTS / "signature_halves.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
