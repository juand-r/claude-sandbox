"""Choose the townlands for the blind test exactly as PREREGISTRATION.md says.

Writes private/blind_key.csv (code -> townland, group, set). The raters never see it.
"""
import sys

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

import coverage
import names
from common import PRIVATE

MAX_KM, CONTROLS, AREA_FACTOR = 15, 3, 2.0
KNOWN = 120        # townlands with a recorded ringfort, to measure what raters can see
CALIBRATE = 7      # known-ringfort townlands whose row number ends in this digit are for calibration only


def choose(t, cov, minimum):
    named = np.flatnonzero(t.unexplained.values & (cov >= minimum))
    pool = np.flatnonzero(~t.fort.values & ~t.ambiguous.values & (t.rings_near.values == 0) & (cov >= minimum))
    tree = cKDTree(t[["cx", "cy"]].values[pool])
    used, rows = set(), []
    order = np.random.default_rng(1).permutation(named)      # random order, so no county gets first pick
    for s in order:
        d, j = tree.query(t[["cx", "cy"]].values[s], k=min(400, len(pool)), distance_upper_bound=MAX_KM * 1000)
        got = []
        for q in pool[j[np.isfinite(d)]]:
            r = t.ha.values[q] / t.ha.values[s]
            if q not in used and 1 / AREA_FACTOR <= r <= AREA_FACTOR:
                got.append(q); used.add(q)
                if len(got) == CONTROLS:
                    break
        rows.append((s, "named", s))
        rows += [(q, "control", s) for q in got]
    return pd.DataFrame(rows, columns=["townland", "group", "set"])


def known_townlands(t, cov, minimum):
    return np.flatnonzero((t.rings_on.values > 0) & (cov >= minimum) & (t.ha.values < 250))


def calibration(n=48):
    """Known-ringfort townlands for choosing the picture style. They can never be named, control or known cases."""
    t, _, _, _ = names.load()
    k = known_townlands(t, coverage.load()[1]["lidar"], 0.9)
    k = np.random.default_rng(3).choice(k[k % 10 == CALIBRATE], n, replace=False)
    pd.DataFrame({"townland": k, "group": "calibration", "set": -1, "code": [f"C{100 + i}" for i in range(n)]}).to_csv(
        PRIVATE / "cal_key.csv", index=False)
    print(n, "calibration townlands")


def main():
    t, _, _, _ = names.load()
    cov = coverage.load()[1]["lidar"]
    minimum = 0.6
    if (t.unexplained.values & (cov >= minimum)).sum() < 100:
        minimum = 0.4
    k = choose(t, cov, minimum)
    rng = np.random.default_rng(2)
    fort = known_townlands(t, cov, minimum)
    fort = fort[fort % 10 != CALIBRATE]
    k = pd.concat([k, pd.DataFrame({"townland": rng.choice(fort, KNOWN, replace=False), "group": "known", "set": -1})])
    code = rng.permutation(np.arange(1000, 10000))[:len(k)]
    k["code"] = [f"T{c}" for c in code]
    k = k.sort_values("code").reset_index(drop=True)
    PRIVATE.mkdir(exist_ok=True)
    k.to_csv(PRIVATE / "blind_key.csv", index=False)
    n = k[k.group != "known"].groupby("set").size()
    print("coverage minimum", minimum, "|", k.group.value_counts().to_dict(), "| controls per named", (n - 1).value_counts().to_dict())


if __name__ == "__main__":
    calibration() if sys.argv[1:] == ["calibration"] else main()
