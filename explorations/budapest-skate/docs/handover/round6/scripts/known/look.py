import sys; sys.path.insert(0,'.')
import packlib as P
ids = sys.argv[1:]
for b in P.load("buildings.pkl"):
    if b["id"].split("/")[0] in ids or b["id"] in ids:
        print({k: (v if not hasattr(v, "wkt") else round(v.area)) for k, v in b.items() if k not in ("wkb",)})
