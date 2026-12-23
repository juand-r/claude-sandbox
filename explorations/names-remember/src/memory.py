"""How often is the thing in the name still there, or at least on record? One row per word (descriptive)."""
import json

import numpy as np
import pandas as pd

import lexicon
import names
from common import DATA, RESULTS
from signatures import monument_table, neighbours

# word -> the record or the land cover that would show the thing itself
THING = {"lios": "ringfort or enclosure", "rath": "ringfort or enclosure", "raithin": "ringfort or enclosure", "dun": "ringfort or enclosure",
         "cill": "church or church site", "teampall": "church or church site", "gleib": "church or church site", "tobar": "holy well",
         "caislean": "castle", "muileann": "mill", "crois": "wayside or high cross",
         "loch": "water_near", "coill": "trees", "doire": "trees", "garran": "trees"}


def main():
    t, _, d, geom = names.load()
    nb = neighbours(t)
    land = pd.read_pickle(DATA / "derived" / "land.pkl")
    k = np.maximum(np.asarray(nb.sum(1)).ravel(), 1)
    has, exp = monument_table(t, d, geom, nb)
    out = {}
    for w, r in lexicon.members(t.GAEILGE).items():
        if w not in THING:
            continue
        r, c = np.array(r), THING[w]
        if c in has:
            row = {"townlands": len(r), "thing": c, "share": float(has[c].values[r].mean()), "expected": float(exp[c].values[r].mean())}
        else:
            v = land[c].values
            row = {"townlands": len(r), "thing": c, "share": float(v[r].mean()), "expected": float(((nb @ v) / k)[r].mean())}
            if c == "water_near":
                row |= {"with_any_water": float((v[r] > 0).mean()), "with_any_water_expected": float((((nb @ (v > 0).astype(float)) / k)[r]).mean())}
        out[w] = row | {"meaning": lexicon.WORDS[w][1]}
        print(f"{w:10s} {row['townlands']:5d} {c:24s} {row['share']:.3f} expected {row['expected']:.3f}  x{row['share'] / row['expected']:.2f}", {a: round(b, 3) for a, b in row.items() if "any" in a})
    (RESULTS / "memory.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
