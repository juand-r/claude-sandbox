"""H2 of the pre-registration, and the descriptive comparison of fort names with their neighbours."""
import json

import numpy as np
import pandas as pd

import names
from common import RESULTS
from matched import odds_ratio


def neighbour_sets(t, pairs, eligible):
    """One matched set per eligible fort-named townland: itself plus eligible touching controls."""
    both = np.concatenate([pairs, pairs[:, ::-1]])
    fort, control = t.fort.values & eligible, ~t.fort.values & ~t.ambiguous.values & eligible
    both = both[fort[both[:, 0]] & control[both[:, 1]]]
    named = np.unique(both[:, 0])
    idx = np.concatenate([named, both[:, 1]])
    sets = np.concatenate([named, both[:, 0]])
    return idx, sets


def compare(t, pairs, eligible, outcome, n_boot=1000):
    idx, sets = neighbour_sets(t, pairs, eligible)
    y, f, a = outcome[idx], t.fort.values[idx], np.log(t.ha.values[idx])
    r = odds_ratio(y, np.column_stack([f, a]), sets, n_boot)
    r |= {"named": int(f.sum()), "named_rate": float(y[f].mean()),
          "neighbours": int(len(np.unique(idx[~f]))), "neighbour_rate": float(outcome[np.unique(idx[~f])].mean())}
    return r


def main():
    t, pairs, _, _ = names.load()
    every = np.ones(len(t), bool)
    maps_blank = (t.rings_on == 0).values & (t.rings_unknown == 0).values
    res = {
        "H1_any_ring_record (descriptive)": compare(t, pairs, every, (t.rings > 0).values),
        "H2_found_after_maps (pre-registered)": compare(t, pairs, maps_blank, (t.rings_off > 0).values),
    }
    by = {}
    for w in names.FORT_WORDS:
        q = t.copy()
        q["ambiguous"] |= q.fort & (q.word != w)
        q["fort"] &= q.word == w
        by[w] = {"H1": compare(q, pairs, every, (t.rings > 0).values, 300),
                 "H2": compare(q, pairs, maps_blank, (t.rings_off > 0).values, 300)}
    res["by_word (exploratory)"] = by
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "names.json").write_text(json.dumps(res, indent=1))
    for k in list(res)[:2]:
        print(k, {a: round(b, 4) if isinstance(b, float) else b for a, b in res[k].items()})
    for w, r in by.items():
        for h in r:
            q = r[h]
            print(f"{w:8s}{h}  OR {q['or']:.2f} [{q['lo']:.2f}, {q['hi']:.2f}]  named {q['named_rate']:.3f} (n={q['named']})  neighbours {q['neighbour_rate']:.3f}")


if __name__ == "__main__":
    main()
