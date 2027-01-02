"""Covering, colour and form of every roof from the aerial photographs.  python roofs_seen.py   (about 8 minutes; the order of the steps is in docs/sources/aerial.md)

The photograph of 2016 shows four pixels for each square metre of a roof.  roofs_look.py has found the pixels of each roof, roofs_features.py describes them.  Here it is decided what they mean:

1  flat or pitched     boosted trees learn it from the roofs whose form is in the map and from those read by eye (roofs_read.tsv).  Tags that the photograph plainly contradicts are left out of the lesson.
2  gabled, hipped ...  the same, learned from the tagged roofs that slope.  It counts only where it is sure (SURE).
3  covering            learned from the roofs read by eye.  A flat roof has no tiles, and one that slopes has no gravel.  The covering and the roofs of the neighbours have a say in step 1 as well.
4  colour              the mean of the pixels, on a roof with two coverings of those that have the tint of the one that was chosen, in the light of the photograph.  roofs_table.py makes of it the colour of the
                       clean material, which the shader of the roofs then ages.
5  since 2016          a roof that has another colour in the photograph of 2025 (roofs_later.py) gets that one.
6  the rest            a house without enough pixels (too small, under trees, built later) gets form, covering and colour of a house of the same style and about the same size in the neighbourhood, drawn by a dice: so
                       the shares of each quarter are those that were seen there.

Writes BUILD/roofs_seen.npz, arrays in the order of buildings.pkl; buildings.py reads it with roofs_table.py:
  id [n]
  flat [n]               how likely the roof is flat, 0 to 1; twins and sections of one row have the same
  shape [n]              gabled, hipped ... where that is sure, else empty
  on_flat, on_slope [n]  the covering if the roof is flat, and if it slopes: numbers in packlib.ROOF_MATS
  light [n, 3]           colour in the light of the photograph, neutral, linear
  warm [n]               share of the pixels with the colour of clay, NaN where the photograph shows nothing
  source [n]             number in SOURCES
  plain [n]              enough is seen to contradict a tag
"""
import sys
import time
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

import buildings_geom
import buildings_height
import buildings_roof
import buildings_shape
import buildings_style
import landmark_colours as C
import packlib as P
import roofs_features as F
import roofs_later as R
import roofs_table as T

OUT, READINGS = T.TABLE, Path(__file__).with_name("roofs_read.tsv")
SOURCES = ["nothing", "photograph of 2016", "photograph of 2025", "a neighbour"]
ENOUGH, MUCH, OPEN = 12, 100, 0.6      # pixels from which a roof counts as seen; pixels and seen share from which it may contradict a tag
LIES = -1.0                            # how well the outline lies on edges (roofs_look.py), from which there is a roof.  Of the roofs read by eye 5 % lie worse, of the places without a house 60 %
BLOCK, FOLDS = 1024.0, 4               # m, squares that are left out together when the program is tested on what it has not learned
SURE = 0.7                             # likelihood from which the kind of a pitched roof counts
SPLIT = {1: (1.0,), 2: (0.65, 0.35), 3: (0.55, 0.28, 0.17), 4: (0.5, 0.25, 0.15, 0.1)}         # weights of the coverings of a roof of which the eye could not tell which it has
OUTLINE = ("area", "inradius", "ratio", "fill", "yard", "contact", "cover50", "corners", "height")
OF_COVERING = ("L50", "a50", "b50", "L10", "L90", "sL", "sa", "sb", "warm", "green", "blue", "white", "grey", "rough", "gable_fits", "gable_gain", "hip_fits", "hip_gain", "area", "inradius", "height", "flat")
LIKE = {"eclectic": 0, "secession": 0, "palace": 0, "baroque": 0, "church": 0, "modern30": 1, "socreal": 1, "slab60": 2, "panel": 2, "new_res": 2, "new_office": 2, "villa": 3, "house": 3, "shed": 4, "box": 5,
        "industrial_shed": 5, "industrial_brick": 5, "glasshouse": 5}              # styles whose roofs are alike
ON_FLAT = {"white": "bitumen", "metal_green": "bitumen"}                             # what a word of the readings means on a flat roof: sheets of white plastic and of green felt are laid like felt
ON_SLOPE = {"white": "metal_grey", "concrete": "tile_grey", "gravel": "tile_grey"}   # and on one that slopes
TINTS = (("tile_red", "tile_brown", "metal_red"), ("metal_green", "grass"))           # coverings of clay colour, and green ones; all others are grey or white: the order of roofs_features.colours()
FEWEST = 0.15                                                                        # share of the pixels from which a tint counts
NEVER_FLAT, NEVER_SLOPE = buildings_roof.TILED, ("gravel", "concrete", "grass")
PITCHED = ("gabled", "hipped", "half-hipped", "mansard", "pyramidal", "skillion")
DOZEN, AROUND, CHANGED = 12, 40, 2.5                      # since 2016: pixels of 2025 from which a colour counts; roofs around one that show how the light of the two pictures differs there; a roof has changed if its
                                                         # colour is so many times farther from the expected one than usual, and brighter.  Of 24 such roofs 22 had a new covering; a darker colour mostly means a shadow or a tree
LEAF, DEEP = 0.05, 50.0                # share of green above the mean of the colours, and brightness, beyond which a colour of 2025 is that of a tree or a shadow
ALIKE = 15                             # roofs of the same colour that say what covers a changed one
NEIGHBOURS = 12                        # seen houses of the same style around one that have a say in its form: whole streets of villas were built with flat roofs
NEAR, TWICE, DONORS = 300.0, 0.7, 12   # m; difference of the logarithm of the area (twice as large) that counts like so many metres; seen houses from which an unseen one draws its roof

def readings():
    """The roofs read by eye: list of (id, part, form, coverings)."""
    rows = [line.split("\t") for line in READINGS.read_text().splitlines() if line and not line.startswith("#")][1:]
    return [(i, part, form, c.split("|")) for i, part, form, c in rows]


def tagged_shape(p):
    """Form of the roof as the map has it, None without a tag."""
    return buildings_roof.SHAPE_OF_TAG.get(p["own"].get("roof:shape") or (p["tags"].get("roof:shape") if p["piece"] != "part" else None))


def houses():
    """What is known without the photograph: one dict of arrays in the order of buildings.pkl."""
    b, pieces, s, look = P.load("buildings.pkl"), buildings_geom.load(), buildings_shape.load(), buildings_style.load()
    if [x["id"] for x in b] != [p["id"] for p in pieces]:
        raise SystemExit("buildings.pkl was made from other pieces than buildings_cache holds: run buildings.py again")
    centre = shapely.centroid(np.array([x["poly"] for x in b], object))
    # the height in the middle of the roof does not depend on the form that buildings.py gave the roof before, the eave does
    middle = np.array([x["eave"] + buildings_height.MID[x["roof"]] * x["roof_h"] - x["min_h"] for x in b])
    return dict(id=np.array([x["id"] for x in b]), style=np.array([x["style"] for x in b]), landmark=np.array([bool(x["landmark"]) for x in b]), mast=np.array([bool(x["mast"]) for x in b]),
                core=np.array([x["zone"] == "core" for x in b]), e=shapely.get_x(centre), n=shapely.get_y(centre), group=look["group"], tag=np.array([tagged_shape(p) or "" for p in pieces]), turned=np.radians(s["angle"]),
                area=np.log(s["area"]), inradius=s["inradius"], ratio=s["length"] / np.maximum(s["width"], 1), fill=s["fill"], yard=s["yard"], contact=s["contact"], cover50=s["cover50"], corners=s["corners"], height=middle)


def trees(**more):
    return HistGradientBoostingClassifier(**{**dict(max_iter=200, learning_rate=0.07, max_leaf_nodes=12, min_samples_leaf=30, l2_regularization=1.0, random_state=0), **more})


def squares(H, k):
    return (np.floor(H["e"][k] / BLOCK) * 1000 + np.floor(H["n"][k] / BLOCK)).astype(int)


def crossed(X, y, squares_, make):
    """What a model says about each row without having seen its square."""
    out = None
    for a, b in GroupKFold(FOLDS).split(X, groups=squares_):
        p = make().fit(X[a], y[a]).predict_proba(X[b])
        out = np.zeros((len(y), p.shape[1])) if out is None else out
        out[b] = p
    return out


def flatness(H, f):
    """How likely each roof is flat [n], learned from the tags of the others, NaN where nothing is seen.  What is said of a tagged roof comes from a model that has not seen it."""
    names = [k for k in f if k not in ("shares", "colours", "two")]
    styles = {s: i for i, s in enumerate(sorted(set(H["style"])))}
    X = np.column_stack([f[k] for k in names] + [H[k] for k in OUTLINE] + [[styles[s] for s in H["style"]]]).astype(np.float32)
    known = np.flatnonzero((H["tag"] != "") & (f["pixels"] >= ENOUGH) & ~H["landmark"] & ~H["mast"])
    flat = H["tag"][known] == "flat"
    p = crossed(X[known], flat, squares(H, known), trees)[:, 1]
    good = np.where(flat, p, 1 - p) >= T.CONTRADICTS
    out = trees().fit(X[known[good]], flat[good]).predict_proba(X)[:, 1]
    out[known] = p
    print(f"flat or pitched: {len(known)} tagged roofs, {((p > 0.5) == flat).mean():.1%} as the map has it when their square was not learned; {(~good).sum()} tags plainly contradicted", flush=True)
    out[f["pixels"] < ENOUGH] = np.nan
    return out, X


def kinds_of_slope(H, f, X, flat):
    """gabled, hipped ... where it is sure, else empty."""
    known = np.flatnonzero(np.isin(H["tag"], PITCHED) & (f["pixels"] >= ENOUGH) & ~H["landmark"] & (flat < 0.5))
    y = H["tag"][known]
    p = crossed(X[known], y, squares(H, known), lambda: trees(max_iter=120))
    names = np.unique(y)
    sure, right = p.max(1) >= SURE, names[p.argmax(1)] == y
    print(f"kind of slope: {len(known)} tagged roofs, {right.mean():.1%} right; {sure.mean():.0%} are sure, {right[sure].mean():.1%} of them right", flush=True)
    q = trees(max_iter=120).fit(X[known], y).predict_proba(X)
    return np.where((f["pixels"] >= ENOUGH) & (q.max(1) >= SURE), names[q.argmax(1)], "")


class Coverings:
    """Learns the coverings from the roofs read by eye, and with them corrects what the tags teach about flat and pitched: a white roof is rarely a pitched one, a red one rarely flat."""

    def __init__(self, H, f, flat, read):
        """read: list of (number of the house, form, coverings)"""
        self.X = np.nan_to_num(np.column_stack([{**H, **f, "flat": flat}[k] for k in OF_COVERING] + [np.array([LIKE[s] for s in H["style"]]) == i for i in range(max(LIKE.values()) + 1)]).astype(np.float32))
        sure = [(k, form, [w for w in words if w != "none"]) for k, form, words in read if words[0] not in ("none", "unknown")]
        self.flat, self.read = flat, [r for r in sure if f["pixels"][r[0]] >= ENOUGH]
        self.names = np.unique([c for r in self.read for c in r[2]])
        self.like, self.around, self.square = self.X[:, len(OF_COVERING):], around(H, flat), squares(H, np.arange(len(flat)))

    def learn(self, read):
        rows = [(k, c, w) for k, _, cs in read for c, w in zip(cs, SPLIT[len(cs)])]
        return ExtraTreesClassifier(500, min_samples_leaf=2, max_features=0.3, random_state=0).fit(self.X[[r[0] for r in rows]], [r[1] for r in rows], sample_weight=[r[2] for r in rows])

    def say(self, model, k):
        """Likelihood of each of self.names for the houses k."""
        out = np.zeros((len(k), len(self.names)))
        out[:, np.searchsorted(self.names, model.classes_)] = model.predict_proba(self.X[k])
        return out

    def crossed(self, folds=8):
        """What is said about each roof read by eye by a model that has not seen it."""
        out, turn = np.zeros((len(self.read), len(self.names))), np.random.default_rng(3).permutation(len(self.read))
        for i in range(folds):
            hidden = set(turn[i::folds].tolist())
            model = self.learn([r for j, r in enumerate(self.read) if j not in hidden])
            hidden = sorted(hidden)
            out[hidden] = self.say(model, [self.read[j][0] for j in hidden])
        return out

    def evidence(self, k, p):
        some = lambda *names: p[:, np.isin(self.names, names)].sum(1)
        return np.column_stack([odds(self.flat[k]), self.around[k], some("bitumen", "concrete", "gravel", "white", "grass"), some("tile_red", "tile_brown", "metal_red"), some("tile_grey", "slate", "metal_grey", "metal_green"), self.like[k]])

    def all(self, seen):
        """For the houses seen (numbers): likelihood of each covering, and that the roof is flat with the covering considered."""
        p = self.crossed()
        words = [r[2] for r in self.read]
        top = self.names[p.argmax(1)]
        known = [i for i, r in enumerate(self.read) if r[1] != "unknown"]
        house, is_flat = np.array([self.read[i][0] for i in known]), np.array([self.read[i][1] == "flat" for i in known])
        make = lambda: LogisticRegression(alpha=3.0, max_iter=5000)
        X = self.evidence(house, p[known])
        level = make().fit(X, is_flat)
        right = (crossed(X, is_flat, self.square[house], make)[:, 1] > 0.5) == is_flat
        print(f"flat or pitched with the covering and the neighbours considered: {right.mean():.1%} of {len(known)} roofs read by eye when they were not learned; {right[is_flat].mean():.1%} of the flat ones, {right[~is_flat].mean():.1%} of the others")
        alone = (crossed(np.delete(X, 1, 1), is_flat, self.square[house], make)[:, 1] > 0.5) == is_flat
        print(f"DEV without the neighbours: {alone.mean():.1%}; {alone[is_flat].mean():.1%} of the flat ones, {alone[~is_flat].mean():.1%} of the others; weights {level.coef_[0].round(2)}")
        print(f"covering: {len(words)} roofs read by eye, {np.mean([t == w[0] for t, w in zip(top, words)]):.1%} get the first word, {np.mean([t in w for t, w in zip(top, words)]):.1%} one of the words when they were not learned", flush=True)
        q = self.say(self.learn(self.read), seen)
        return q, level.predict_proba(self.evidence(seen, q))[:, 1]


def odds(p):
    p = np.clip(p, 0.01, 0.99)
    return np.log(p / (1 - p))


def around(H, flat):
    """How flat the next NEIGHBOURS seen houses of the same style are [n]: mean logarithm of the odds."""
    out, here = np.zeros(len(flat)), np.column_stack([H["e"], H["n"]])
    for style in np.unique(H["style"]):
        every = np.flatnonzero(H["style"] == style)
        known = every[np.isfinite(flat[every])]
        if len(known) > NEIGHBOURS:
            near = known[cKDTree(here[known]).query(here[every], NEIGHBOURS + 1)[1]]
            others = near != every[:, None]
            out[every] = (odds(flat[near]) * others).sum(1) / others.sum(1)
    return out


def best(names, p, means, never):
    """Number in packlib.ROOF_MATS of the likeliest covering.  means: what a word of the readings stands for here; never: what does not occur here."""
    total = np.zeros((len(p), len(P.ROOF_MATS)))
    for i, name in enumerate(names):
        total[:, P.ROOF_MATS.index(means.get(name, name))] += p[:, i]
    total[:, [P.ROOF_MATS.index(x) for x in never]] = 0
    return total.argmax(1)


def tone(f, covering):
    """Colour of each roof [n, 3].  covering: numbers in packlib.ROOF_MATS."""
    rows, warm, green = np.arange(len(covering)), *(np.isin(covering, [P.ROOF_MATS.index(x) for x in names]) for names in TINTS)
    group = np.select([warm, green], [0, 1], 2)
    group = np.where(f["shares"][rows, group] >= FEWEST, group, f["shares"].argmax(1))
    return f["colours"][rows, np.where(f["two"], group, 3)]


def together(group, value, weight):
    """Mean of each group, NaN for groups without weight, for each of its members."""
    ok = weight > 0
    total, w = (np.bincount(group[ok], x[ok], group.max() + 1) for x in (value * weight, weight))
    return (total / np.where(w > 0, w, np.nan))[group]


def neighbour(H, seen, have, dice):
    """For each house whose form or colour is not known the number of a seen house of the same style, about as large and nearby, drawn by a dice; -1 for the others.  Twins draw the same."""
    out = np.full(len(have), -1)
    need = ~have | ~seen
    place = lambda k: np.column_stack([H["e"][k] / NEAR, H["n"][k] / NEAR, H["area"][k] / TWICE])
    for style in np.unique(H["style"]):
        a, b = np.flatnonzero((H["style"] == style) & seen), np.flatnonzero((H["style"] == style) & need)
        if len(b):
            near = cKDTree(place(a)).query(place(b), min(DONORS, len(a)))[1].reshape(len(b), -1)
            out[b] = a[near[np.arange(len(b)), (dice[b] * near.shape[1]).astype(int)]]
    first = np.full(H["group"].max() + 1, -1)
    missing = np.flatnonzero(need)[::-1]
    first[H["group"][missing]] = out[missing]
    return np.where(need, first[H["group"]], -1)


def since(H, later, lies):
    """The roofs that have another colour in 2025 than in 2016, or that were not there yet: their numbers and their colour in 2025 [k, 3] as the photograph of 2016 would show it.  lies [n]: a roof was there in 2016.

    The two pictures agree badly in brightness (correlation 0.3) and fairly in tint (0.7), so only great changes can be told."""
    k = np.flatnonzero(later["count"] >= DOZEN)
    new, old = later["rgb"][k], later["same"][k]
    steps = np.linspace(0, 1, 26)
    line = []
    for c in range(3):                                          # most roofs are the same as before: the middle of many roofs of one tone tells how the other picture shows this tone
        bins = np.clip(np.searchsorted(np.quantile(old[lies[k], c], steps), old[:, c]) - 1, 0, len(steps) - 2)
        pairs = np.array([(np.median(old[(bins == b) & lies[k], c]), np.median(new[(bins == b) & lies[k], c])) for b in range(len(steps) - 1)])
        line.append((np.maximum.accumulate(pairs[:, 0]) + 1e-3 * np.arange(len(pairs)), np.maximum.accumulate(pairs[:, 1]) + 1e-3 * np.arange(len(pairs))))
    rest = new - np.column_stack([np.interp(old[:, c], *line[c]) for c in range(3)])
    here = np.column_stack([H["e"][k], H["n"][k]])
    sure = np.flatnonzero(lies[k])
    light = np.median(rest[sure][cKDTree(here[sure]).query(here, AROUND)[1]], axis=1)
    rest -= light
    ways = np.column_stack([rest.mean(1), rest[:, 0] - rest[:, 2], rest[:, 1] - (rest[:, 0] + rest[:, 2]) / 2])          # brightness, red against blue, green against both
    usual = 1.4826 * np.median(np.abs(ways[sure]), axis=0)
    other = (np.linalg.norm(ways / usual, axis=1) > CHANGED * np.sqrt(3)) & (ways[:, 0] > 0)
    tones = [np.quantile(x[sure], steps, axis=0) for x in (new - light, old)]                      # the same share of all roofs is darker than a tone in the one picture and than its counterpart in the other
    colour = np.column_stack([np.interp(new[:, c] - light[:, c], tones[0][:, c], tones[1][:, c]) for c in range(3)])
    roof = ((3 * colour[:, 1] - colour.sum(1)) / colour.sum(1) < LEAF) & (colour @ F.GREY > DEEP)
    take = (other | ~lies[k]) & roof
    print(f"since 2016: {len(k)} roofs have {DOZEN} pixels in the photograph of 2025; {(other & lies[k] & roof).sum()} have another colour ({(other & lies[k] & roof & H['core'][k]).sum()} in the regions of the game), {(~lies[k] & roof).sum()} were "
          f"not there; the usual difference is {usual.round(1)} (brightness, red against blue, green)", flush=True)
    return k[take], colour[take]


def main():
    t = time.time()
    H = houses()
    n = len(H["id"])
    number = {i: k for k, i in enumerate(H["id"])}
    read = readings()
    lost = [r[0] for r in read if r[0] not in number]
    print(f"{n} houses, {len(read)} roofs read by eye, {len(lost)} of them are no longer in the map {lost[:10]}; {time.time() - t:.0f} s", flush=True)
    f = F.features(n, H["turned"])
    lies = f["fit"] >= LIES
    seen = (f["pixels"] >= ENOUGH) & lies
    print(f"{seen.sum()} roofs are seen in the photograph, {seen[H['core']].mean():.1%} of those in the regions of the game; {f['two'][seen].mean():.1%} have two coverings; {time.time() - t:.0f} s", flush=True)
    flat, X = flatness(H, f)
    shape = kinds_of_slope(H, f, X, flat)
    print(f"{time.time() - t:.0f} s", flush=True)
    c = Coverings(H, f, flat, [(number[i], form, cover) for i, part, form, cover in read if part != "test" and i in number])
    k = np.flatnonzero(seen)
    p, flat[k] = c.all(k)
    source, warm = seen.astype(np.uint8), np.where(seen, f["warm"], np.nan)
    on_flat, on_slope = np.zeros(n, np.uint8), np.zeros(n, np.uint8)
    on_flat[k], on_slope[k] = best(c.names, p, ON_FLAT, NEVER_FLAT), best(c.names, p, ON_SLOPE, NEVER_SLOPE)
    flat = together(H["group"], np.nan_to_num(flat), np.where(seen, np.minimum(f["pixels"], MUCH), 0))
    light = tone(f, np.where(flat > 0.5, on_flat, on_slope))

    with np.load(R.OUT) as z:
        new, colour = since(H, {name: z[name] for name in z.files}, lies)
    linear = C.to_linear(F.neutral(colour) / 255)
    lab, kind = C.lab(linear), np.array([LIKE[s] for s in H["style"]])
    for i in np.unique(kind[new]):                              # what covers a roof of this colour on other houses of this kind
        a, b = np.flatnonzero(seen & (kind == i)), np.flatnonzero(kind[new] == i)
        near = a[cKDTree(np.column_stack([f["L50"][a], f["a50"][a], f["b50"][a]])).query(lab[b], ALIKE)[1]]
        for cover in (on_flat, on_slope):
            cover[new[b]] = [np.bincount(x).argmax() for x in cover[near]]
    light[new], warm[new], source[new], shape[new] = linear, F.kinds(lab) == F.KINDS.index("warm"), SOURCES.index("photograph of 2025"), np.where(lies[new], shape[new], "")

    have = source > 0
    other = neighbour(H, seen, have, buildings_style.noise(H["id"], "roof"))
    b = np.flatnonzero(np.isnan(flat))
    flat[b] = flat[other[b]]                                    # also a house built after 2016, whose colour is known, takes its form from a neighbour
    b = np.flatnonzero(~have)
    a = other[b]
    on_flat[b], on_slope[b], light[b], shape[b], source[b] = on_flat[a], on_slope[a], light[a], shape[a], SOURCES.index("a neighbour")
    plain = seen & (source == 1) & (f["pixels"] >= MUCH) & (f["seen"] >= OPEN)
    np.savez_compressed(OUT, id=H["id"], flat=flat.astype(np.float32), shape=shape, on_flat=on_flat, on_slope=on_slope, light=light.astype(np.float32), warm=warm.astype(np.float32), source=source, plain=plain)
    for where, m in (("all", np.ones(n, bool)), ("regions of the game", H["core"])):
        print(f"{where}: {', '.join(f'{(source[m] == i).sum()} from {s}' for i, s in enumerate(SOURCES))}; flat {(flat[m] > 0.5).mean():.1%}")
    print(f"{OUT}: {OUT.stat().st_size / 1e6:.1f} MB; {time.time() - t:.0f} s")


if __name__ == "__main__":
    sys.exit(main())
