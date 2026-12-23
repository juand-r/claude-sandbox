"""How well do raters see recorded forts, and which picture style is better? Uses calibration townlands only.

    python src/calibrate.py RUN_ID
"""
import json
import sys

import numpy as np
import pandas as pd
import shapely

import names
import ratings as R
from common import PRIVATE, RESULTS


def main(run_id):
    marks, seen = R.from_journal(R.journal_of(run_id))
    im = pd.read_csv(PRIVATE / "cal_map.csv")
    key = pd.read_csv(PRIVATE / "cal_key.csv").set_index("code").townland
    t, _, reg, geom = names.load()
    m = R.merge_parts(R.to_ground(marks, im))
    m = m[shapely.contains_xy(shapely.buffer(geom[key[m.code].values], 15), m.E.values, m.N.values)]
    reg = reg[reg.LOCATION_STATUS == "Located"]
    pt = shapely.points(reg.E.values, reg.N.values)
    rows = []
    for c, i in key.items():
        k = np.flatnonzero(shapely.contains(geom[i], pt) & reg.ring.values)
        rows += [(c, reg.E.values[j], reg.N.values[j], bool(reg.gone.values[j]), reg.drawn.values[j]) for j in k]
    truth = pd.DataFrame(rows, columns=["code", "E", "N", "gone", "drawn"])
    out = {}
    for style in sorted({r[0] for r in seen.rater}):
        for name, places, n in [(r, m[m.rater == r], 1) for r in sorted(set(seen.rater)) if r[0] == style] + \
                               [(style + " both agree", R.agreed(m[m.rater.str[0] == style]), 2)]:
            img = set(seen[seen.rater == name].image) if n == 1 else set.intersection(*[set(g.image) for r, g in seen.groupby("rater") if r[0] == style])
            tr = truth[truth.code.isin({x.rstrip("abcdefghijkl") for x in img})]
            for floor in (20, 50):
                p = places[places.confidence >= floor].reset_index(drop=True)
                i, d = R.compare(p, tr)
                near = shapely.STRtree(pt).query(shapely.points(p.E.values, p.N.values), predicate="dwithin", distance=75)[0] if len(p) else []
                out[f"{name} conf>={floor}"] = {
                    "images": len(img), "rings": len(tr), "seen upstanding": round(float((i[~tr.gone.values] >= 0).mean()), 3),
                    "seen said-gone": round(float((i[tr.gone.values] >= 0).mean()), 3) if tr.gone.any() else None,
                    "median offset m": round(float(np.median(d[i >= 0])), 1) if (i >= 0).any() else None,
                    "marks": len(p), "marks not at any register entry": int(len(p) - len(set(near)))}
    d = pd.DataFrame(out).T
    print(d.to_string())
    d.to_json(RESULTS / "calibration.json", orient="index", indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
