"""How well do the landmark models stand on the ground?   python landmark_fit.py [name ...]
For each model: its zero level against the bare ground at its origin, and for every pad (levelled piece of ground) the height of the step
between it and the bare ground 4 m outside: 5 %, middle and 95 % of the points round it.  Steps are right where the model has a wall or stairs there."""
import json
import sys

import numpy as np
import shapely

import common
import packlib as P

t, rows = P.Terrain(pads=False), []
for f in sorted((common.DATA / "landmarks").glob("*.json")):
    if sys.argv[1:] and f.stem not in sys.argv[1:]:
        continue
    m = json.loads(f.read_text())
    pl = m.get("place")
    if not pl:
        continue
    worst = []
    for poly, z in m.get("pads", []):
        p = shapely.get_coordinates(shapely.segmentize(shapely.Polygon(poly[0] if isinstance(poly[0][0], list) else poly).buffer(4).boundary, 4))
        d = z - t.height(p[:, 0], p[:, 1])
        worst.append((np.percentile(d, 5), np.median(d), np.percentile(d, 95)))
    here = float(t.height(np.array([pl["x"]]), np.array([-pl["z"]]))[0])
    a = max((max(abs(w[0]), abs(w[2])) for w in worst), default=0)
    rows.append((max(a, 0), f.stem, pl["y"] - here, worst))
for a, n, d, w in sorted(rows, key=lambda r: -r[0] - abs(r[2]) * .01):
    print(f"{n:26s} place.y - terrain {d:+6.2f}   pads: " + "  ".join(f"[{x[0]:+.1f} {x[1]:+.1f} {x[2]:+.1f}]" for x in w[:7]) + (f" ... {len(w)}" if len(w) > 7 else ""))
