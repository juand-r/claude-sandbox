"""Checks of the terrain against things that were not used to make it.

  python terrain_check.py holdout    fit the smooth surface without some satellite passes and compare it with them
  python terrain_check.py known      heights known from maps: peaks and survey points in OpenStreetMap
  python terrain_check.py rtk        points surveyed with precise satellite receivers, stored in OpenStreetMap
  python terrain_check.py streets    slopes along and across all streets, and the worst places
  python terrain_check.py all        the last three

All print tables, nothing here changes the terrain.
"""
import pickle
import sys

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree

from common import core, to_local
from terrain import CELL, OUT_CACHE, bilinear, height
from terrain_base import Prior, built_share, fit, hilliness, load_obs
from terrain_dem import CACHE, model_grid
from terrain_masks import mask_at, osm

HOLD = 6  # every sixth pass is left out
PEAK_REACH = 24.0  # m: the summit may lie this far from its mark
SPACING = 4.0  # m between the samples along a street
SPAN = 8.0  # m over which a slope is measured
STREETS = ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
           "pedestrian", "service", "cycleway", "footway", "path", "track", "steps", "tram", "rail", "light_rail")
STEEP = {"primary": 11, "secondary": 13, "tertiary": 17, "unclassified": 22, "residential": 28, "living_street": 28,
         "pedestrian": 25, "tram": 11, "rail": 5, "light_rail": 8}  # %: steeper than this is suspicious


def spread(d):
    """Median, half width of the middle 68 %, and the 5 % and 95 % points."""
    q = np.percentile(d, [5, 16, 50, 84, 95])
    return f"{q[2]:6.2f} {(q[3] - q[1]) / 2:6.2f} {q[0]:7.2f} {q[4]:6.2f}"


def holdout(prior=Prior(), rnd=2, levels=(8, 4, 2), first=2):
    obs = load_obs(rnd)
    passes = np.unique(obs["pid"])
    out = np.isin(obs["pid"], passes[first::HOLD])
    train = {k: v[~out] for k, v in obs.items()}
    h, prob = fit(train, prior, levels, verbose=False)
    raw = model_grid("gedtm30")
    built = built_share()
    hill = hilliness(raw, prior)
    # Points on open ground (12 m from houses) with many photons.
    t = out & (obs["start"] > 0.9) & (obs["count"] > 25)
    e, n, z = obs["e"][t], obs["n"][t], obs["z"][t]
    near, _ = cKDTree(np.column_stack([train["e"], train["n"]])[prob > 0.5]).query(np.column_stack([e, n]))
    b, s = bilinear(built, e, n), bilinear(hill, e, n)
    models = {"this surface": z - bilinear(h, e, n, cell=CELL * levels[-1]),
              "GEDTM30": z - bilinear(raw, e, n), "GLO-30": z - bilinear(model_grid("glo30"), e, n)}
    print(f"{out.sum()} points of {len(passes[first::HOLD])} passes left out, {t.sum()} of them on open ground. "
          f"Laser minus surface: median, half of the middle 68 %, 5 %, 95 % (m)")
    groups = [("all", np.ones(len(z), bool))]
    groups += [(f"plain, houses {lo:.0%}-{hi:.0%}", (s < 0.3) & (b >= lo) & (b < hi)) for lo, hi in ((0, .06), (.06, .16), (.16, .25), (.25, 1))]
    groups += [(f"hills, houses {lo:.0%}-{hi:.0%}", (s > 0.7) & (b >= lo) & (b < hi)) for lo, hi in ((0, .06), (.06, .16), (.16, 1))]
    groups += [(f"next laser point {lo}-{hi} m away", (near >= lo) & (near < hi)) for lo, hi in ((0, 30), (30, 80), (80, 150), (150, 300))]
    for name, m in groups:
        if m.sum() > 30:
            print(f"  {name:34s} {m.sum():6d}  " + "   ".join(f"{k}: {spread(v[m])}" for k, v in models.items()))


def spot_heights():
    """Objects with a height tag in the core: (points, heights, tags)."""
    with open(CACHE / "osm_ele.pkl", "rb") as f:
        rows = pickle.load(f)
    p, z, t = [], [], []
    for i, lon, lat, tags in rows:
        try:
            v = float(tags["ele"].replace(",", ".").replace("m", ""))
        except (KeyError, ValueError):
            continue  # not a number: no use as a height
        p.append(to_local(lon, lat))
        z.append(v)
        t.append(tags)
    p = np.array(p)
    m = shapely.contains_xy(core().buffer(500), p)
    return p[m], np.array(z)[m], [x for x, ok in zip(t, m) if ok]


def surveyed(t):
    return "accuracy" in t or t.get("source") == "RTK"


def known():
    p, z, t = spot_heights()
    models = {"terrain": None, "GEDTM30": model_grid("gedtm30"), "GLO-30": model_grid("glo30")}

    def read(name, e, n):
        return height(e, n) if name == "terrain" else bilinear(models[name], e, n)

    ring = np.array([(r * np.cos(a), r * np.sin(a)) for r in (0, 8, 16, PEAK_REACH) for a in np.arange(0, 2 * np.pi, np.pi / 6)])
    groups = {"peaks (highest within 24 m)": [k for k, x in enumerate(t) if x.get("natural") == "peak"],
              "survey points": [k for k, x in enumerate(t) if x.get("man_made") == "survey_point" and not surveyed(x)],
              "saddles": [k for k, x in enumerate(t) if x.get("natural") == "saddle"],
              "cave entrances": [k for k, x in enumerate(t) if x.get("natural") == "cave_entrance"]}
    for title, idx in groups.items():
        if not idx:
            continue
        peak = title.startswith("peaks")
        print(f"{title}: {len(idx)} places. Terrain minus the known height (m)")
        rows = {}
        for m in models:
            v = np.array([read(m, p[k, 0] + ring[:, 0], p[k, 1] + ring[:, 1]).max() if peak else read(m, *p[k]) for k in idx], float)
            rows[m] = v - z[idx]
            print(f"  {m:8s} median {np.median(rows[m]):6.2f}, median size {np.median(np.abs(rows[m])):5.2f}, worst {rows[m][np.abs(rows[m]).argmax()]:7.2f}")
        if peak:
            for j in np.argsort(-z[idx]):
                k = idx[j]
                print(f"    {t[k].get('name', '?')[:26]:26s} {z[k]:6.1f}   " + "  ".join(f"{m} {r[j]:+6.2f}" for m, r in rows.items()))


def rtk():
    """The points share one offset (their height system or antenna height), so only the scatter is judged."""
    p, z, t = spot_heights()
    k = np.array([surveyed(x) for x in t]) & ~mask_at("building", *p.T)
    p, z = p[k], z[k]
    print(f"{len(z)} surveyed points. Model minus point: common offset, then what is left (half of the middle 68 %, worst)")
    for name, v in (("terrain", height(*p.T)), ("GEDTM30", bilinear(model_grid("gedtm30"), *p.T)), ("GLO-30", bilinear(model_grid("glo30"), *p.T))):
        d = v - z
        r = d - np.median(d)
        q = np.percentile(r, [16, 84])
        print(f"  {name:8s} offset {np.median(d):6.2f}   scatter {(q[1] - q[0]) / 2:5.2f}   median size {np.median(np.abs(r)):5.2f}   worst {r[np.abs(r).argmax()]:6.2f}")


def samples():
    """Points every 4 m on the ways on the ground in the core: (points, direction, class index, way index, ids)."""
    with open(OUT_CACHE / "roads_z.pkl", "rb") as f:
        roads = pickle.load(f)
    area = core()
    shapely.prepare(area)
    P, D, C, W, ids = [], [], [], [], []
    for i, r in roads.items():
        k = (r["tags"].get("highway") or r["tags"].get("railway")).replace("_link", "")
        if k not in STREETS:
            continue
        x = r["xyz"][:, :2]
        d = np.hypot(*np.diff(x, axis=0).T)
        s = np.concatenate([[0], np.cumsum(d)])
        if s[-1] < SPAN:
            continue
        q = np.arange(SPAN / 2, s[-1] - SPAN / 2 + 0.01, SPACING)
        a, b = [np.column_stack([np.interp(q + o, s, x[:, c]) for c in (0, 1)]) for o in (-SPAN / 2, SPAN / 2)]
        P.append((a + b) / 2)
        D.append(b - a)
        C.append(np.full(len(q), STREETS.index(k)))
        W.append(np.full(len(q), len(ids)))
        ids.append((i, k, r["tags"].get("name", "")))
    P, D, C, W = map(np.concatenate, (P, D, C, W))
    m = shapely.contains_xy(area, P)
    return P[m], D[m], C[m], W[m], ids


def streets(show=40):
    p, d, c, w, ids = samples()
    length = np.maximum(np.hypot(*d.T), 1.0)
    u = d / length[:, None]
    side = np.column_stack([-u[:, 1], u[:, 0]]) * 3.0
    along = (height(*(p + d / 2).T) - height(*(p - d / 2).T)) / length * 100
    across = (height(*(p + side).T) - height(*(p - side).T)) / 6.0 * 100
    kink = (height(*(p + u * 8).T) + height(*(p - u * 8).T) - 2 * height(*p.T)) / 8.0 * 100
    print("Slopes in per cent of the final 8 m surface, sampled every 4 m on the middle line (absolute values)")
    print(f"  {'class':14s} {'km':>6s} | along: median  90 %  99 % 99.9 %   max | across: median  90 %  99 % | change of slope in 8 m: 99 % 99.9 %")
    for k, name in enumerate(STREETS):
        m = c == k
        if m.sum() < 50:
            continue
        a, x, y = np.abs(along[m]), np.abs(across[m]), np.abs(kink[m])
        qa, qx, qy = np.percentile(a, [50, 90, 99, 99.9]), np.percentile(x, [50, 90, 99]), np.percentile(y, [99, 99.9])
        print(f"  {name:14s} {m.sum() * SPACING / 1000:6.0f} | {qa[0]:13.1f} {qa[1]:5.1f} {qa[2]:5.1f} {qa[3]:6.1f} {a.max():5.0f} | "
              f"{qx[0]:14.1f} {qx[1]:5.1f} {qx[2]:5.1f} | {qy[0]:28.1f} {qy[1]:6.1f}")
    limit = np.array([STEEP.get(k, 1e9) for k in STREETS])[c]
    bad = np.flatnonzero(np.abs(along) > limit)
    print(f"{len(bad)} samples ({len(bad) * SPACING / 1000:.1f} km) are steeper than is usual for their class. Worst places:")
    left, n = bad[np.argsort(-np.abs(along[bad]) / limit[bad])], 0
    while len(left) and n < show:
        k = left[0]
        i, kind, name = ids[w[k]]
        print(f"  {kind:12s} {name[:28]:28s} {i:12s} at {p[k, 0]:7.0f} {p[k, 1]:7.0f}  {along[k]:6.1f} %  height {float(height(*p[k])):6.1f}")
        left = left[np.hypot(*(p[left] - p[k]).T) > 60]
        n += 1
    return p, along, c


if __name__ == "__main__":
    what = {"holdout": [holdout], "known": [known], "rtk": [rtk], "streets": [streets], "all": [known, rtk, streets]}
    for f in what[sys.argv[1]]:
        f()
