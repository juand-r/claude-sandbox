"""Step 5 of the building model: first estimate of the roof height of every piece.

The height meant here is the middle height of the roof above the ground, as the laser of ICESat-2 sees it.
Known heights are the laser itself, OSM heights and OSM storeys. Where there are none, a model of boosted decision trees
estimates the height from Urban Atlas, WSF3D, the form of the footprint, its surroundings, the known heights around it and those of
buildings with the same outline (twins). Buildings that Urban Atlas did not see in 2012 have a model of their own, because the
old heights at their place would mislead it.

Writes BUILD/buildings_cache/guess.npz (arrays in the order of geom.pkl):
  levels   storeys from OSM, NaN where unknown or doubtful
  known    height that follows from OSM alone, NaN where unknown
  model    height from the model, for every piece and without its own known height
  laser    height measured by the laser, NaN where there is none or where it is not believable
  cross    (after "test") the same from models trained without the square of 600 m around the piece and without the laser of its neighbours
"""
import sys

import numpy as np
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingRegressor

import buildings_geom
import buildings_laser
import buildings_osm
import buildings_shape
import buildings_sources

OUT = buildings_osm.CACHE / "guess.npz"
INNER = {"Belváros", "Lipótváros", "Terézváros", "Erzsébetváros", "Palotanegyed", "Népszínháznegyed", "Csarnoknegyed", "Magdolnanegyed", "Corvinnegyed",
         "Belső-Ferencváros", "Középső-Ferencváros", "Orczynegyed", "Víziváros", "Vár", "Losoncinegyed", "Tabán"}
BLOCK_CONTACT = 0.12     # share of the walls that touches neighbours in a closed block
OLD_BLOCK = (6.4, 3.6)   # m, middle roof height of an old house in a closed block: a + b * storeys (fitted to the laser)
OTHER = (2.4, 2.8)       # m, the same for all other buildings
KINDS = ("house", "detached", "semidetached_house", "terrace", "apartments", "residential", "yes", "garage", "garages", "shed", "service", "industrial",
         "warehouse", "retail", "commercial", "office", "school", "kindergarten", "hospital", "church", "roof", "hut", "hotel", "public", "university",
         "dormitory", "construction", "greenhouse", "sports_hall", "cabin", "supermarket", "transformer_tower")
NEAR = 24                # known buildings that are looked at around each piece
# Rough year in which an OSM object with a given number was drawn. Outlines drawn late are often new buildings.
WAY_YEAR = ([0, 150e6, 255e6, 320e6, 385e6, 465e6, 550e6, 660e6, 760e6, 890e6, 1010e6, 1130e6, 1235e6, 1345e6, 1460e6], [2005, 2012, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026])
RELATION_YEAR = ([0, 2e6, 3.4e6, 4.5e6, 5.8e6, 6.8e6, 7.9e6, 9.2e6, 10.5e6, 12.1e6, 13.6e6, 15.1e6, 16.9e6, 18.5e6, 20.3e6], WAY_YEAR[1])
FOLDS, BLOCK = 5, 600.0  # hold-out test: squares of this size are left out together
NEW_SHARE, NEW_AREA = 0.15, 150.0       # Urban Atlas saw no building on more than this share of the outline: built after 2012; smallest m2
MANY_PHOTONS, SOME_PHOTONS, TOO_LOW, TOO_HIGH = 100, 12, 0.55, 1.7       # see believable()
OLD_SOURCES = 5          # the first five columns of features() are heights of Urban Atlas


def tag_levels(p):
    """Storeys of a piece: its own tag, for a part without one nothing (the outline speaks for the highest part only)."""
    v = buildings_geom.levels(p["own"])
    return v if v and v >= 1 and speaks(p) else np.nan


def speaks(p):
    """False where height and storeys in the tags are doubtful (buildings_geom.tags_of_rest) or not those of a house."""
    return "_doubt" not in p["own"] and not buildings_geom.mast(p["tags"])


def known_heights(pieces, shape):
    """Storeys and middle roof height that follow from OSM."""
    lev = np.array([tag_levels(p) for p in pieces])
    names = np.array([q["name"] for q in buildings_shape.quarters()] + [""])
    old = np.isin(names[shape["quarter"]], list(INNER)) & (shape["contact"] > BLOCK_CONTACT)
    h = np.where(old, OLD_BLOCK[0] + OLD_BLOCK[1] * lev, OTHER[0] + OTHER[1] * lev)
    top = np.array([buildings_geom.metres(p["own"], "height") or np.nan if speaks(p) else np.nan for p in pieces])
    h = np.where(np.isfinite(top) & (top >= 2), top * 0.93, h)
    return lev, h


def around(shape, known, laser=None):
    """Known heights near every piece: weighted means of the nearest ones, the same for those of similar size, distance to the nearest,
    mean of the houses that share a wall, mean of the twins."""
    h = known.copy()
    if laser is not None:
        h = np.where(np.isfinite(laser), laser, h)
    src = np.flatnonzero(np.isfinite(h) & (shape["area"] > 40))
    pts = np.column_stack([shape["e"], shape["n"]])
    d, j = cKDTree(pts[src]).query(pts, NEAR + 1, workers=2)
    j = src[j]
    self_ = j == np.arange(len(pts))[:, None]
    ratio = np.abs(np.log(shape["area"][j] / shape["area"][:, None]))
    out = []
    for w in (1 / (d + 10) ** 2, 1 / (d + 25) ** 2 * np.exp(-ratio ** 2 / 0.5)):
        w = np.where(self_, 0, w)
        out.append((w * h[j]).sum(1) / w.sum(1))
    dd = np.where(self_, np.inf, d)
    out.append(np.minimum(dd.min(1), 500))
    i, k, length = buildings_shape.load_contacts()
    out.append(mean_of_partners(h, i, k, length))
    i, k = buildings_shape.load_twins()
    out.append(mean_of_partners(h, i, k, np.ones(len(i))))
    return out


def mean_of_partners(h, i, k, weight):
    """Weighted mean of the known heights of the partners in the pairs i, k for every piece, NaN without any."""
    ok_i, ok_k, n = np.isfinite(h[i]), np.isfinite(h[k]), len(h)
    num = np.bincount(k[ok_i], (h[i] * weight)[ok_i], n) + np.bincount(i[ok_k], (h[k] * weight)[ok_k], n)
    den = np.bincount(k[ok_i], weight[ok_i], n) + np.bincount(i[ok_k], weight[ok_k], n)
    return np.divide(num, den, out=np.full(n, np.nan), where=den > 0)


def drawn(pieces):
    """Rough year in which the outline of every piece was first drawn; NaN for outlines that are not from OSM."""
    out = np.full(len(pieces), np.nan)
    for k, p in enumerate(pieces):
        i = p["parent"]
        if i[0] in "wr" and i[1:].isdigit():
            out[k] = np.interp(int(i[1:]), *(WAY_YEAR if i[0] == "w" else RELATION_YEAR))
    return out


def features(pieces, shape, sources, known, laser=None):
    kind = np.array([KINDS.index(b) if (b := p["tags"].get("building") or p["tags"].get("building:part")) in KINDS else len(KINDS) for p in pieces], float)
    cols = [sources[k] for k in ("ua_share", "ua_mean", "ua_core", "ua_p50", "ua_max", "wsf", "ua_ctx40", "ua_ctx120")]
    cols += [np.log(shape[k] + 1) for k in ("area", "length", "width", "yard", "row_area")]
    cols += [shape[k] for k in ("inradius", "fill", "contact", "touching", "cover50", "cover150", "count50", "road", "e", "n")]
    cols += [np.hypot(shape["e"] - 1200, shape["n"] + 200), kind, np.array([buildings_geom.number(p["tags"].get("roof:levels")) or 0 for p in pieces]), drawn(pieces)]
    return np.column_stack(cols + around(shape, known, laser)).astype(np.float32)


def model():
    return HistGradientBoostingRegressor(loss="absolute_error", max_iter=350, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=15,
                                         l2_regularization=1.0, random_state=0)


def model_new():
    return HistGradientBoostingRegressor(max_iter=150, learning_rate=0.05, max_leaf_nodes=12, min_samples_leaf=8, l2_regularization=2.0, random_state=0)


def is_new(sources, shape):
    return (sources["ua_share"] < NEW_SHARE) & (shape["area"] > NEW_AREA)


def fit_predict(x, y, w, use, new, x_all, where):
    """Fit both models on the pieces `use` and predict the pieces `where` from the features x_all."""
    out = np.full(len(y), np.nan)
    out[where] = model().fit(x[use], y[use], w[use]).predict(x_all[where])
    a, b = use & new, where & new
    out[b] = np.exp(model_new().fit(x[a][:, OLD_SOURCES:], np.log(y[a])).predict(x_all[b][:, OLD_SOURCES:]))
    return out


def believable(laser, model, n, peak, spread):
    """False where the laser hit something else than the house: a yard, a crane, a cloud. Judged by the model and the number of photons."""
    many = n >= MANY_PHOTONS
    low = (laser < TOO_LOW * model) & (model > 9) & ~(many & (peak > 0.8))
    high = (laser > TOO_HIGH * model + 6) & ~(many | (n >= SOME_PHOTONS) & ~(spread > 6))
    return ~low & ~high


def training(known, laser):
    """Target and weight: the laser first, then OSM. The laser on pieces that OSM knows nothing about counts most, because the model is made for them."""
    y = np.where(np.isfinite(laser), laser, known)
    w = np.where(np.isfinite(laser), np.where(np.isfinite(known), 1.5, 3.0), 1.0)
    return y, w


def cross(x, known, laser, shape, new):
    """Height of every piece from a model that was not trained on the square of the city around it. It does see the OSM heights of the
    neighbours there, as in real use, but no laser."""
    y, w = training(known, laser)
    use = np.isfinite(y)
    fold = (np.floor(shape["e"] / BLOCK).astype(int) * 7 + np.floor(shape["n"] / BLOCK).astype(int) * 13) % FOLDS
    pred = np.full(len(y), np.nan)
    for f in range(FOLDS):
        pred[fold == f] = fit_predict(x, y, w, use & (fold != f), new, x, fold == f)[fold == f]
    return pred


def report(name, pred, truth, m):
    m = m & np.isfinite(pred) & np.isfinite(truth)
    r = np.abs(pred[m] - truth[m])
    print(f"{name:52s} n {m.sum():5d}  bias {np.median(pred[m] - truth[m]):+5.2f}  median {np.median(r):5.2f}  90% {np.percentile(r, 90):5.2f}  mean {r.mean():5.2f}", file=sys.stderr)


def load():
    z = np.load(OUT)
    return {k: z[k] for k in z.files}


if __name__ == "__main__":
    pieces, shape, sources, las = buildings_geom.load(), buildings_shape.load(), buildings_sources.load(), buildings_laser.load()
    levels, known = known_heights(pieces, shape)
    laser = np.where(las["good"] > 0, las["h50"], np.nan)
    x, new = features(pieces, shape, sources, known), is_new(sources, shape)
    extra = {}
    if "test" in sys.argv:
        p = cross(x, known, laser, shape, new)
        extra["cross"] = p.astype(np.float32)
        core = np.array([q["zone"] == "core" for q in pieces])
        free = ~np.isfinite(known)
        for name, m in (("no OSM height, all", free), ("no OSM height, core", free & core), ("no OSM height, core, > 200 m2", free & core & (shape["area"] > 200)),
                        ("no OSM height, core, 60-200 m2", free & core & (shape["area"] > 60) & (shape["area"] <= 200)), ("no OSM height, core, < 60 m2", free & core & (shape["area"] <= 60)),
                        ("OSM storeys, core", ~free & core)):
            report("model against laser: " + name, p, laser, m)
        report("model against laser: no OSM height, core, built after 2012", p, laser, free & core & new)
        report("model against OSM storeys: built after 2012, > 300 m2, core", p, known, new & core & (shape["area"] > 300))
        report("twins against laser: no OSM height, all", x[:, -1], laser, free)
        report("model against laser: the same pieces", p, laser, free & np.isfinite(x[:, -1]))
        report("OSM storeys against laser, core", known, laser, core)
        report("Urban Atlas mean against laser, no OSM height, core", sources["ua_mean"], laser, free & core)
        report("model against OSM storeys, core, > 60 m2", p, known, core & (shape["area"] > 60))
    everywhere = np.ones(len(pieces), bool)
    y, w = training(known, laser)
    first = fit_predict(x, y, w, np.isfinite(y), new, x, everywhere)
    trusted = believable(laser, first, las["n"], las["peak"], las["spread"])
    print(f"laser heights that the first model does not believe: {(np.isfinite(laser) & ~trusted).sum()} of {np.isfinite(laser).sum()}")
    laser = np.where(trusted, laser, np.nan)
    y, w = training(known, laser)
    guess = fit_predict(x, y, w, np.isfinite(y), new, features(pieces, shape, sources, known, laser), everywhere)
    extra["laser"] = laser.astype(np.float32)
    np.savez_compressed(OUT, levels=levels.astype(np.float32), known=known.astype(np.float32), model=guess.astype(np.float32), **extra)
    print("model heights, percentiles 5 25 50 75 95 99:", np.percentile(guess, (5, 25, 50, 75, 95, 99)).round(1))
