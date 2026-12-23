"""What share of the detections are real forts? An estimate that needs no human eye (exploratory).

Recorded forts are denser in fort-named townlands than in the townlands that touch them, by a
ratio D_real. False alarms do not know what a townland is called, so for them the ratio is 1.
If a share q of the detections is real, their ratio is D = q D_real + (1 - q), hence
q = (D - 1) / (D_real - 1).

Two choices of D_real are reported: all recorded rings, and only those that no map shows,
which were found late and are the better comparison for forts still unrecorded.
"""
import json

import numpy as np
import pandas as pd
import shapely
from shapely import STRtree

from analyze_names import neighbour_sets
from common import PRIVATE, RESULTS
from ground import Ground, counted_km2
from h3_detector import rate_ratio

MIN_KM2 = 0.02


def set_sums(idx, sets, fort, value):
    """Per matched set: total of `value` in the fort-named townland and in its controls."""
    s = pd.factorize(sets)[0]
    f = fort[idx]
    return (np.bincount(s[f], value[idx][f], minlength=s.max() + 1), np.bincount(s[~f], value[idx][~f], minlength=s.max() + 1))


def one_set_each(idx, sets, fort, seed=0):
    """A control that touches several fort-named townlands stays in one of their sets only."""
    o = np.random.default_rng(seed).permutation(len(idx))
    keep = np.zeros(len(idx), bool)
    first = np.unique(idx[o], return_index=True)[1]
    keep[o[first]] = True
    keep |= fort[idx]
    return idx[keep], sets[keep]


def log_ratio(n1, a1, n0, a0, w):
    """Conditional Poisson log rate ratio for each row of set weights w (Newton's method)."""
    tot, q = n1 + n0, a1 / np.maximum(a1 + a0, 1e-12)
    ok = (tot > 0) & (q > 0) & (q < 1)
    w, x, m, off = w[:, ok], n1[ok], tot[ok], np.log(q[ok] / (1 - q[ok]))
    X, b = w @ x, np.zeros(len(w))
    for _ in range(50):
        p = 1 / (1 + np.exp(-(b[:, None] + off)))
        b = np.clip(b + np.clip((X - (w * m * p).sum(1)) / np.maximum((w * m * p * (1 - p)).sum(1), 1e-9), -1, 1), -8, 8)
    return b


def share_real(found, real, n_boot=1000, seed=0):
    """found, real: (count named, km2 named, count controls, km2 controls) over the same sets."""
    n = len(found[0])
    rng = np.random.default_rng(seed)
    w = np.vstack([np.ones(n), rng.multinomial(n, np.full(n, 1 / n), size=n_boot)]).astype(float)
    d, r = np.exp(log_ratio(*found, w)), np.exp(log_ratio(*real, w))
    q = (d - 1) / (r - 1)
    lo_hi = lambda v: [float(x) for x in np.percentile(v[1:], [2.5, 97.5])]
    return {"density_ratio_detections": float(d[0]), "ci_detections": lo_hi(d), "density_ratio_recorded": float(r[0]),
            "ci_recorded": lo_hi(r), "share_real": float(q[0]), "ci_share_real": lo_hi(q)}


def main():
    g = Ground()
    t, free_km2 = g.t, counted_km2()
    pairs = np.load(__import__("common").DATA / "derived" / "neighbours.npy")
    idx, sets = neighbour_sets(t, pairs, free_km2 >= MIN_KM2)
    idx, sets = one_set_each(idx, sets, t.fort.values)
    count = lambda rows: np.bincount(rows, minlength=len(t)).astype(float)
    ring = g.reg[g.reg.ring & (g.reg.LOCATION_STATUS == "Located")]
    ring = ring[g.survey_at(ring.E, ring.N) > 0]
    town = g.townland_at(ring.E.values, ring.N.values)
    fort = t.fort.values
    area = lambda v: set_sums(idx, sets, fort, v)
    real = {"all recorded": town[town >= 0], "recorded, on no map": town[(town >= 0) & (ring.drawn.values == "off")]}
    v = pd.read_csv(PRIVATE / "vetted.csv")
    v = v[(v.group == "candidate") & v.score.notna()]
    out = {"sets": int(len(np.unique(sets)))}
    for name, c in {"all detections": v, "rated 50 or more by the raters": v[v.rating >= 50], "rated under 50": v[v.rating < 50],
                    "rated 70 or more": v[v.rating >= 70]}.items():
        n1, n0 = area(count(c.townland.values.astype(int)))
        a1, a0 = area(free_km2)
        out[name] = {"places": len(c), "in_fort_named": int(n1.sum()), "in_neighbours": int(n0.sum())}
        for k, rows in real.items():
            m1, m0 = area(count(rows))
            out[name][f"against {k}"] = share_real((n1, a1, n0, a0), (m1, a1, m0, a0))
    (RESULTS / "names_vote.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
