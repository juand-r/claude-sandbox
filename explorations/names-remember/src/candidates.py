"""From detector scores to a national list of candidate rings that the register does not have.

    python src/candidates.py          # results/scan.json, private/candidates.csv
"""
import json

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

import coverage
import grid
import names
from common import DATA, PRIVATE, RESULTS
from h3_detector import G, at, national_masks

SAME_M = 25            # peaks of different surveys this close are one place
FOUND_M = 25           # a known ring counts as found if a peak lies this close


def load_scans():
    d = pd.concat([pd.read_pickle(p) for p in sorted((DATA / "detector").glob("scan*.pkl"))], ignore_index=True)
    return d.sort_values("score", ascending=False, ignore_index=True)


def merge_surveys(d):
    """One row per place: best score, position of the best peak, and how many surveys saw it."""
    xy = d[["E", "N"]].values
    near = cKDTree(xy).query_ball_point(xy, SAME_M)
    taken = np.zeros(len(d), bool)
    keep, seen, second = [], [], []
    s, sv = d.score.values, d.survey.values
    for i in range(len(d)):                    # rows are sorted by score
        if taken[i]:
            continue
        j = np.array(near[i])
        j = j[~taken[j]]
        taken[j] = True
        best = {}
        for k in j:
            best[sv[k]] = max(best.get(sv[k], 0), s[k])
        v = sorted(best.values(), reverse=True)
        keep.append(i); seen.append(len(v)); second.append(v[1] if len(v) > 1 else 0.0)
    out = d.iloc[keep].copy()
    out["surveys_with_peak"], out["second_score"] = seen, second
    return out.reset_index(drop=True)


def recall_curve(places, rings, free, km2, thresholds):
    """Share of known rings found, and places per km2 on land without register entries, for each threshold."""
    dist, idx = cKDTree(rings[["E", "N"]].values).query(places[["E", "N"]].values)
    best = np.zeros(len(rings))
    ok = dist <= FOUND_M
    np.maximum.at(best, idx[ok], places.score.values[ok])
    rows = []
    for t in thresholds:
        rows.append({"threshold": float(t), "recall_upstanding": float((best[~rings.gone.values] >= t).mean()),
                     "recall_said_gone": float((best[rings.gone.values] >= t).mean()),
                     "per_km2_unrecorded_land": float((places.score.values[free] >= t).sum() / km2),
                     "places_unrecorded_land": int((places.score.values[free] >= t).sum())})
    return pd.DataFrame(rows), best


def main():
    t, _, reg, geom = names.load()
    label, best_survey, counts = national_masks(t, reg, geom)
    km2 = counts.sum() * G * G / 1e6
    p = merge_surveys(load_scans())
    i, j = at(p.E, p.N)
    inside = (i >= 0) & (i < counts.shape[0]) & (j >= 0) & (j < counts.shape[1])
    p, i, j = p[inside].reset_index(drop=True), i[inside], j[inside]
    p["townland"], free = label[i, j] - 1, counts[i, j]
    rings = reg[reg.ring & (reg.LOCATION_STATUS == "Located")]
    a, b = at(rings.E, rings.N)
    rings = rings[best_survey[a, b] > 0].reset_index(drop=True)
    curve, best = recall_curve(p, rings, free, km2, np.r_[0.05:0.95:0.05, 0.95, 0.97, 0.98, 0.99])
    print(f"{km2:.0f} km2 of scanned land away from register entries; {len(rings)} located ring records on scanned land")
    print(curve.round(3).to_string(index=False))
    rings.assign(best_score=best)[["E", "N", "gone", "drawn", "MONUMENT_CLASS", "SMRS", "best_score"]].to_pickle(DATA / "detector" / "rings_scored.pkl")
    c = p[free & (p.score >= 0.3)].reset_index(drop=True)
    c["place_id"] = [f"P{k:05d}" for k in range(len(c))]
    c.to_csv(PRIVATE / "candidates_raw.csv", index=False)
    (RESULTS / "scan.json").write_text(json.dumps({"km2_unrecorded_land": float(km2), "rings_on_scanned_land": len(rings),
                                                   "curve": curve.round(4).to_dict("records")}, indent=1))


if __name__ == "__main__":
    main()
