"""Acceptance check of the intermediate files (docs/CONTRACT.md).  python check_stage1.py [terrain buildings roofs ground objects transit]

Prints one line per test and ends with an error if any test fails.  Known heights and places come from outside the pipeline."""
import pickle
import sys

import numpy as np
import shapely

import common as C

ISLAND = C.to_local(19.0474, 47.5270)                              # middle of Margaret Island; common.core() left it out until 23 Dec 00:08 UTC, so data made before that may miss it
bad = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + (f": {detail}" if detail != "" else ""), flush=True)
    if not ok:
        bad.append(name)


def load(name):
    with open(C.BUILD / name, "rb") as f:
        return pickle.load(f)


def terrain():
    with np.load(C.BUILD / "terrain.npz") as d:
        h, w = d["h"], d["water"]
    check("terrain shape", h.shape == (3073, 3329) and h.dtype == np.float32, f"{h.shape} {h.dtype}")
    check("terrain has no gaps", bool(np.isfinite(h).all()))
    at = lambda lon, lat: (lambda e, n: float(h[round((n + 10240) / 8), round((e + 11264) / 8)]))(*C.to_local(lon, lat))
    # published heights: Gellert Hill 235, Janos Hill 527, Castle Hill about 160-170, Heroes' Square about 106-110, island about 100-104
    for name, lon, lat, lo, hi in (("Gellert Hill", 19.0470, 47.4869, 222, 238), ("Janos Hill", 18.9592, 47.5183, 515, 530), ("Castle, Trinity Square", 19.0338, 47.5018, 155, 172),
                                   ("Heroes' Square", 19.0777, 47.5150, 103, 114), ("Margaret Island", 19.0474, 47.5270, 98, 106), ("Kalvin ter", 19.0615, 47.4896, 99, 108)):
        z = at(lon, lat)
        check(f"height of {name}", lo <= z <= hi, f"{z:.1f} m, expected {lo}..{hi}")
    z = at(19.0436, 47.4990)                                        # Danube at the Chain Bridge
    check("river bed under the Chain Bridge", 88 <= z <= 96, f"{z:.1f} m")
    j, i = round((C.to_local(19.0436, 47.4990)[1] + 10240) / 8), round((C.to_local(19.0436, 47.4990)[0] + 11264) / 8)
    check("river surface there", 95 <= w[j, i] <= 98.5, f"{w[j, i]:.2f} m")


def buildings():
    b = load("buildings.pkl")
    core = [x for x in b if x["zone"] == "core"]
    check("number of buildings in the packed regions", 115000 <= len(core) <= 150000, len(core))
    ids = [x["id"] for x in b]
    check("ids are unique", len(set(ids)) == len(ids), f"{len(ids)} buildings")
    check("polygons are valid", all(x["poly"].is_valid and x["poly"].geom_type == "Polygon" for x in b))
    p = shapely.Point(*ISLAND)
    isl = [x for x in b if x["poly"].distance(p) < 700 and 0 < x["poly"].centroid.y - 2000 < 2600 and C.core().contains(x["poly"].centroid)]
    check("buildings on Margaret Island are core", len(isl) > 15 and all(x["zone"] == "core" for x in isl), f"{len(isl)} buildings, {sum(x['zone'] != 'core' for x in isl)} not core")
    wrong = [x["id"] for x in b if (x["zone"] == "core") != C.packed().contains(x["poly"].centroid)]
    check("zones agree with common.packed()", len(wrong) < 60, f"{len(wrong)} differ")
    e = np.array([x["eave"] for x in core]); lv = np.array([x["levels"] for x in core])
    # only chimneys and radio masts are taller than the MOL tower (the FOTAV chimney in Obuda has 200 m)
    tall = [x for x in core if x["eave"] > 130]
    odd = [x["id"] for x in tall if not any(w in (x["name"] or "").lower() for w in ("kémény", "adótorony"))]
    check("eave heights", 1.5 <= e.min() and not odd and e.max() < 205, f"{e.min():.1f}..{e.max():.1f}, median {np.median(e):.1f}; above 130 m: {[x['name'] for x in tall]}")
    check("height per storey", 2.3 < np.median(e / lv) < 4.8, f"{np.median(e / lv):.2f} m")
    d = {n: g for n, g in C.districts()}
    vii = [x for x in core if d["VII. kerület"].contains(x["poly"].centroid) and x["poly"].area > 250]
    check("District VII is mostly 4 to 6 storeys", 3.5 <= np.median([x["levels"] for x in vii]) <= 6, f"median {np.median([x['levels'] for x in vii])}")
    from collections import Counter
    print("     styles", Counter(x["style"] for x in core).most_common()); print("     roofs", Counter(x["roof"] for x in core).most_common()); print("     heights from", Counter(x["h_src"] for x in core).most_common())


def roofs():
    b, r, w = load("buildings.pkl"), load("roofs.pkl"), load("walls.pkl")
    core = [x for x in b if x["zone"] == "core"]
    miss = [x["id"] for x in core if x["id"] not in r]
    check("every core building has a roof", len(miss) == 0, f"{len(miss)} without, e.g. {miss[:3]}")
    s = np.random.default_rng(1).choice(len(core), 4000, replace=False)
    err = up = 0
    for i in s:
        x = core[i]; m = r.get(x["id"])
        if m is None:
            continue
        v, f, k = m["v"].astype(float), m["f"].astype(int), m["kind"]
        q = v[f][:, :, :2]; a = ((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])) / 2
        err += abs(a[(k == 0) | (k == 2)].sum() / x["poly"].area - 1) > 0.05
        up += (a < -0.01).any()
    check("roofs cover their footprints", err < 40, f"{err} of 4000 differ by more than 5 %")
    check("roof faces look up", up < 40, f"{up} of 4000 have faces that look down")
    n = np.array([len(w.get(x["id"], [])) for x in core])
    check("walls exist", (n == 0).mean() < 0.02, f"{(n == 0).sum()} buildings without a visible wall; {n.sum()} walls")


def ground():
    g = load("ground.pkl")
    poly = {k: v for k, v in g.items() if isinstance(v, list) and len(v) and (isinstance(v[0], shapely.Geometry) or isinstance(v[0], tuple) and isinstance(v[0][0], shapely.Geometry) and v[0][0].geom_type == "Polygon")}
    geo, cls = [], []
    for k, v in poly.items():
        for p in v:
            p = p[0] if isinstance(p, tuple) else p
            if p.geom_type == "Polygon":
                geo.append(p); cls.append(k)
    geo, cls = np.array(geo), np.array(cls)
    t = shapely.STRtree(geo)
    b = [x["poly"] for x in load("buildings.pkl") if not x["min_h"]]
    tb = shapely.STRtree(b)
    rng = np.random.default_rng(3)
    x0, y0, x1, y1 = C.core().bounds
    p = np.column_stack([rng.uniform(x0, x1, 60000), rng.uniform(y0, y1, 60000)]); pt = shapely.points(p); pt = pt[shapely.contains(C.core(), pt)]
    n = np.bincount(t.query(pt, predicate="within")[0], minlength=len(pt)); h = np.bincount(tb.query(pt, predicate="within")[0], minlength=len(pt)) > 0
    check("ground has no gaps", ((n == 0) & ~h).mean() < 0.0005, f"{((n == 0) & ~h).sum()} of {len(pt)} random points uncovered")
    check("ground has no overlaps", (n > 1).mean() < 0.0005, f"{(n > 1).sum()} points covered twice")
    from collections import Counter
    area = Counter()
    for k, a in zip(cls, shapely.area(geo)):
        area[k] += a / 1e6
    print("     km2", {k: round(v, 2) for k, v in area.most_common()})
    i = t.query(shapely.Point(*ISLAND).buffer(250), predicate="intersects")
    check("Margaret Island has paths and lawns", bool({"grass", "forest", "garden"} & set(cls[i])) and bool({"path", "road", "sidewalk"} & set(cls[i])), sorted(set(cls[i])))


def objects():
    o = load("objects.pkl")
    print("     ", {k: len(v) for k, v in o.items() if hasattr(v, "__len__")})
    t = o["tree"]
    check("trees", len(t) > 150000, len(t))
    check("trees on Margaret Island", (np.hypot(t["e"] - ISLAND[0], t["n"] - ISLAND[1]) < 300).sum() > 500, int((np.hypot(t["e"] - ISLAND[0], t["n"] - ISLAND[1]) < 300).sum()))
    b = load("buildings.pkl"); tb = shapely.STRtree([x["poly"].buffer(-0.3) for x in b if not x["min_h"]])
    pt = shapely.points(t["e"], t["n"])
    inside = len(np.unique(tb.query(pt, predicate="within")[0]))
    check("no trees inside buildings", inside < len(t) * 0.002, inside)


def transit():
    d = load("transit.pkl")
    print("     ", type(d), list(d)[:20] if isinstance(d, dict) else len(d))


if __name__ == "__main__":
    which = sys.argv[1:] or ["terrain", "buildings", "roofs", "ground", "objects", "transit"]
    for w in which:
        print(w); globals()[w]()
    if bad:
        sys.exit(f"{len(bad)} failed: " + "; ".join(bad))
