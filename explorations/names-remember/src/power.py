"""What could the registered tests detect? Simulated before any result was seen."""
import json

import numpy as np
import pandas as pd

from common import PRIVATE, RESULTS
from ground import counted_km2
from h3_detector import rate_ratio
from h4_raters import permutation_p


def main(n_sim=300):
    k = pd.read_csv(PRIVATE / "blind_key.csv")
    k = k[k.group != "known"].reset_index(drop=True)
    area = counted_km2()[k.townland.values]
    named, sets = (k.group == "named").values, pd.factorize(k.set)[0]
    rng = np.random.default_rng(0)
    out = {"named_km2": float(area[named].sum()), "control_km2": float(area[~named].sum()), "H3": {}, "H4": {}}
    add = lambda v, m: np.bincount(sets[m], v[m], minlength=sets.max() + 1)
    for rr in (1.0, 1.5, 2.0, 2.5, 3.0):
        hits = 0
        for _ in range(n_sim):
            local = rng.lognormal(-0.18, 0.6, sets.max() + 1)[sets]
            n = rng.poisson(0.10 * local * area * np.where(named, rr, 1))
            hits += rate_ratio(add(n, named).astype(int), add(area, named), add(n, ~named).astype(int), add(area, ~named))[1] < 0.05
        out["H3"][str(rr)] = hits / n_sim
    for base in (0.02, 0.04, 0.08):
        for o in (1.0, 2.0, 3.0):
            hits = 0
            for _ in range(n_sim):
                odds = base / (1 - base) * rng.lognormal(-0.18, 0.6, sets.max() + 1)[sets] * np.where(named, o, 1)
                hits += permutation_p((rng.random(len(k)) < odds / (1 + odds)).astype(int), named.astype(int), sets, n=400) < 0.05
            out["H4"][f"control rate {base}, odds ratio {o}"] = hits / n_sim
    (RESULTS / "power.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
