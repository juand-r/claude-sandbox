"""Checks of H6 made after the result was known: does the number of places per word give the meaning away?

    python src/h6_checks.py      # -> results/h6_checks.json

random places: every case is replaced by as many random places of its language, so only its size can help the reader.
25 places: every case is represented by 25 of its places, so its size cannot help.
interval: whole languages are resampled.
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from common import DATA, RESULTS
from world_lists import DEVELOPMENT, LANGUAGES, MIN_PLACES
from world_read import arrays, load, places_of_truth, read

W, DRAWS, SEED = DATA / "world", 20, 11


def draws(kind):
    d = load()
    _, y, lang, family = arrays(d)
    test = ~d.lang.isin(DEVELOPMENT).values
    m = pd.read_parquet(W / "match.parquet")
    rows = {k: g.row.values for k, g in m.groupby(["lang", "meaning"])}
    ranks = {c: np.load(W / "ranks" / f"{c}.npy") for c in LANGUAGES}
    rng, out = np.random.default_rng([SEED, kind == "random"]), []
    for _ in range(DRAWS):
        x = np.array([ranks[c][rng.choice(len(ranks[c]), n, replace=False) if kind == "random" else rng.choice(rows[c, q], MIN_PLACES, replace=False)].mean(0)
                      for c, q, n in zip(d.lang, d.meaning, d.places)]) - 0.5
        r = places_of_truth(read(x, y, lang, family), y)[test]
        out.append([(r == 1).mean(), (r <= 3).mean()])
    out = np.array(out)
    return {"draws": DRAWS, "first": out[:, 0].mean(), "first_three": out[:, 1].mean(), "first_lowest": out[:, 0].min(), "first_highest": out[:, 0].max()}


def main():
    with ProcessPoolExecutor(2) as ex:
        out = dict(zip(("random places, same numbers", "25 places for every word"), ex.map(draws, ("random", "own"))))
    c = pd.read_csv(RESULTS / "h6_cases.csv").query("test")
    g = c.groupby("lang").place_of_truth.agg(first=lambda s: (s == 1).sum(), n="size").values
    w = np.random.default_rng(SEED).multinomial(len(g), np.full(len(g), 1 / len(g)), size=10_000)
    b = (w @ g[:, 0]) / (w @ g[:, 1])
    out["interval for the share of first places, languages resampled"] = list(np.percentile(b, [2.5, 97.5]))
    (RESULTS / "h6_checks.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
