"""How many buildings of each style stand on main streets, side streets and in the outer districts (read from the building model).

main: address on one of the MAIN streets.  outer: at most two storeys, or more than 4.5 km from Deák tér.  side: the rest.
Writes zones.json: style -> {main, side, outer, total, levels, eave percentiles}.
"""
import json
import pickle
import sys
from collections import defaultdict

import numpy as np

import commons as C

BUILD = C.HERE.parents[2] / "budapest-build"
MAIN = {"Andrássy út", "Szent István körút", "Teréz körút", "Erzsébet körút", "József körút", "Ferenc körút", "Rákóczi út", "Kossuth Lajos utca", "Váci utca", "Károly körút", "Múzeum körút",
        "Vámház körút", "Bajcsy-Zsilinszky út", "Belgrád rakpart", "Bem rakpart", "Üllői út", "Baross utca", "Bartók Béla út", "Margit körút", "Krisztina körút", "Pozsonyi út", "Váci út", "Fő utca",
        "Kálvin tér", "Blaha Lujza tér", "Oktogon", "Thököly út", "Dózsa György út", "Attila út", "Király utca", "Lajos utca", "Bécsi út", "Fehérvári út", "Karinthy Frigyes út", "Móricz Zsigmond körtér"}
CENTRE = (1050.0, 10.0)       # Deák tér in the local frame, m
FAR = 4500.0


def zone(b):
    if b.get("street") in MAIN and b["levels"] > 2:
        return "main"
    return "outer" if b["levels"] <= 2 or np.hypot(b["e"] - CENTRE[0], b["n"] - CENTRE[1]) > FAR else "side"


def main():
    with open(BUILD / "buildings.pkl", "rb") as f:
        data = pickle.load(f)
    rows = data if isinstance(data, list) else list(data.values())
    print(type(data), len(rows), {k: (v if not hasattr(v, "geom_type") else v.geom_type) for k, v in rows[0].items()})
    out = defaultdict(lambda: defaultdict(list))
    for b in rows:
        if b["zone"] != "core":
            continue
        if "e" not in b:
            c = b["poly"].centroid
            b = dict(b, e=c.x, n=c.y)
        out[b["style"]][zone(b)].append((b["levels"], b["eave"]))
    res = {}
    for s, z in sorted(out.items(), key=lambda kv: -sum(map(len, kv[1].values()))):
        n = {k: len(z.get(k, [])) for k in ("main", "side", "outer")}
        a = np.array([x for v in z.values() for x in v], float)
        res[s] = dict(n, total=len(a), levels=np.percentile(a[:, 0], [10, 50, 90]).tolist(), eave=np.percentile(a[:, 1], [10, 50, 90]).round(1).tolist())
        print(s, res[s])
    (C.HERE / "zones.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    sys.path.insert(0, str(C.HERE / "scripts"))
    main()
