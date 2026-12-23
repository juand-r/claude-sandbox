"""H4 again without golf land (check made after the review). -> results/h4_golf.json"""
import json

import pandas as pd

import h4_raters
from common import PRIVATE, RESULTS
from ground import Ground, counted_km2, golf, on
from ratings import MIN_CONFIDENCE

a = pd.read_csv(PRIVATE / "h4_places.csv")
a = a[~on(golf(), a.E.values, a.N.values)]
r = h4_raters.compare(Ground(), pd.read_csv(PRIVATE / "blind_key.csv"), a, MIN_CONFIDENCE, counted_km2(without_golf=True))
v = pd.read_csv(PRIVATE / "vetted.csv").query("group == 'candidate'")
net = v.found_by != "raters"
out = {"without golf": r, "network finds": int(net.sum()), "network finds rated 50 or more": int((v.rating[net] >= 50).sum()),
       "raters' spots only": int((~net).sum()), "raters' spots rated 50 or more": int((v.rating[~net] >= 50).sum())}
(RESULTS / "h4_golf.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
