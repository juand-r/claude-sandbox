"""Turn rater marks into places on the ground, find agreement, and compare with the register."""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

SAME_M = 25           # marks this close are the same place
MIN_CONFIDENCE = 50   # mean confidence needed (PREREGISTRATION.md, H4)


def from_journal(journal):
    """All marks and all rated images of one rating run. One label = one folder, e.g. rate:r1_2."""
    label, marks, seen = {}, [], []
    done = {}
    for line in open(journal):
        r = json.loads(line)
        if r["type"] == "started":
            label[r["agentId"]] = r["label"]
        elif r["type"] == "result" and r.get("result"):
            done[label[r["agentId"]]] = r["result"]          # a repeated folder replaces the earlier try
    for lab, res in done.items():
        rater = lab.split(":")[1].split("_")[0]
        for x in res["ratings"]:
            image = re.sub(r"^\d+_|\.png$", "", x["image"].split("/")[-1])
            seen.append((rater, image))
            marks += [(rater, image, m["x"], m["y"], m["diameter"], m["confidence"], m["shape"]) for m in x["marks"]]
    return (pd.DataFrame(marks, columns=["rater", "image", "x", "y", "diameter", "confidence", "shape"]),
            pd.DataFrame(seen, columns=["rater", "image"]).drop_duplicates())


def to_ground(marks, image_map):
    m = marks.merge(image_map, on="image", validate="many_to_one")
    m["E"], m["N"] = m.left + m.x, m.top - m.y        # rulers are in metres from the picture's corner
    return m


def merge_parts(m):
    """A rater who marks one ring on two overlapping parts of a townland has marked it once."""
    keep = []
    for _, g in m.sort_values("confidence", ascending=False).groupby(["rater", "code"], sort=False):
        got = []
        for i, e, n in zip(g.index, g.E, g.N):
            if all(np.hypot(e - a, n - b) > SAME_M for a, b in got):
                got.append((e, n)); keep.append(i)
    return m.loc[keep]


def agreed(m, need=2):
    """Places marked by at least `need` raters: position, mean confidence, number of raters."""
    out = []
    for code, g in m.groupby("code"):
        g = g.sort_values("confidence", ascending=False)
        E, N, R, C, D = (g[k].values for k in ("E", "N", "rater", "confidence", "diameter"))
        free = np.ones(len(g), bool)
        for i in range(len(g)):
            if not free[i]:
                continue
            d = np.hypot(E - E[i], N - N[i])
            members = [i]
            for r in set(R) - {R[i]}:
                c = np.flatnonzero(free & (R == r) & (d <= SAME_M))
                if len(c):
                    members.append(c[np.argmin(d[c])])
            free[members] = False
            if len(members) >= need:
                out.append((code, E[members].mean(), N[members].mean(), C[members].mean(), len(members), np.median(D[members])))
    return pd.DataFrame(out, columns=["code", "E", "N", "confidence", "raters", "diameter"])


def compare(places, truth, radius=40):
    """For each true ring: the nearest place within `radius` metres (index, distance) or -1."""
    if not len(places):
        return np.full(len(truth), -1), np.full(len(truth), np.inf)
    d, i = cKDTree(places[["E", "N"]].values).query(truth[["E", "N"]].values, distance_upper_bound=radius)
    return np.where(np.isfinite(d), i, -1), d


def journal_of(run_id):
    return next(Path("/root/.claude/projects").glob(f"*/*/subagents/workflows/{run_id}/journal.jsonl"))
