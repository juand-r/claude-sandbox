"""Building model of Budapest: BUILD/buildings.pkl, walls.pkl and roofs.pkl as described in docs/CONTRACT.md. How it works: docs/sources/buildings.md

python buildings.py              run all steps (about half an hour on a free machine; downloads and the photons of the laser are kept)
python buildings.py from style   run the steps from the named one on ("from assemble" for buildings.pkl, walls and roofs only)
python buildings.py first        all steps, but without what the aerial photographs say about the roofs: the programs that read them need buildings.pkl first. Their order is in roofs_table.py
python buildings.py test         error of the finished heights and storeys for buildings whose own height was hidden (needs "python buildings_guess.py test" before)
"""
import collections
import pickle
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import shapely
from shapely import STRtree

import buildings_byhand
import buildings_geom
import buildings_guess
import buildings_height
import buildings_landmarks
import buildings_laser
import buildings_osm
import buildings_roof
import buildings_shape
import buildings_style
import common
import roofs_table

OUT = common.BUILD / "buildings.pkl"
OVERRULED = common.BUILD / "roofs_overruled.tsv"                                               # tags of roofs that were not believed
STEPS = ["fetch", "osm", "extra", "geom", "sources", "laser", "shape", "guess", "style"]       # each is a script buildings_<step>.py, then follow assemble() below and
SURFACES = ["walls", "roofs"]                                                                    # these two, which read buildings.pkl
TENEMENTS = {"eclectic", "secession", "baroque", "modern30"}
ADDRESS_REACH = 3.0      # m, an address point this far outside still belongs to a building


def addresses(pieces):
    """Street and house number: tags of the building, else the address points in it."""
    street = [p["tags"].get("addr:street") or p["tags"].get("addr:place") for p in pieces]
    number = [p["tags"].get("addr:housenumber") for p in pieces]
    points = [a for a in buildings_osm.load()["addresses"] if a["street"] and a["number"]]
    polys = np.array([p["poly"] for p in pieces], dtype=object)
    a, b = STRtree(polys).query_nearest(shapely.points([(q["e"], q["n"]) for q in points]), max_distance=ADDRESS_REACH, all_matches=False)
    first = lambda q: int(re.match(r"\d*", q["number"])[0] or 10 ** 6)
    found = collections.defaultdict(list)
    for i, k in zip(a, b):
        found[k].append(points[i])
    for k, q in found.items():
        if number[k] is None:
            best = min(q, key=first)
            street[k], number[k] = best["street"], best["number"]
    return street, number


def roof_shapes(pieces, s, look, dice, seen):
    """Shape of every roof. Twins and sections of one row get the same: the most frequent tagged shape, else the one of the first. seen: roofs_table.Seen, None in the first run."""
    shape, tagged = np.empty(len(pieces), object), np.zeros(len(pieces), bool)
    for k, p in enumerate(pieces):
        shape[k], tagged[k] = buildings_roof.shape_of(p["tags"], p["own"], look["style"][k], p["piece"], k, s, look["period"][k], dice[k], seen)
    votes = collections.defaultdict(collections.Counter)
    for k in np.flatnonzero(tagged):
        votes[look["group"][k]][shape[k]] += 1
    first = {g: shape[k] for k, g in reversed(list(enumerate(look["group"]))) if not tagged[k]}
    for k in np.flatnonzero(~tagged):
        if pieces[k]["piece"] != "part":
            g = look["group"][k]
            tag = votes[g].most_common(1)[0][0] if g in votes else None
            other = tag and seen and seen.knows(k) and (tag == "flat") != (seen.shape(k) == "flat")          # the tag of a twin counts for less than the photograph
            shape[k] = first[g] if other or not tag else tag
    return shape


def roll(pieces, look):
    """Dice for everything that nobody knows. Twins share the id that throws them."""
    one = {g: pieces[k]["id"] for k, g in reversed(list(enumerate(look["group"])))}
    return {x: buildings_style.noise([one[g] for g in look["group"]], x) for x in ("shape", "height", "material")}


def roof_heights(pieces, s, look, shape, dice):
    return np.array([buildings_roof.height_of(p["tags"], p["own"], shape[k], look["style"][k], k, s, dice[k]) for k, p in enumerate(pieces)])


def load_guess(pieces, s):
    """Result of the height model. The storeys are read from the tags again, so that a correction by hand counts without a new model."""
    guess = buildings_guess.load()
    guess["levels"], guess["known"] = buildings_guess.known_heights(pieces, s)
    return guess


def assemble(first):
    """first: the aerial photographs have not been read yet."""
    pieces, s = buildings_geom.load(), buildings_shape.load()
    seen = None if first else roofs_table.Seen([p["id"] for p in pieces])
    guess = load_guess(pieces, s)
    laser, look = buildings_laser.load(), buildings_style.load()
    style, use, dice = look["style"], look["use"], roll(pieces, look)
    shape = roof_shapes(pieces, s, look, dice["shape"], seen)
    eave, roof_h, levels, min_h, source = buildings_height.final(pieces, s, guess, laser, look, shape, roof_heights(pieces, s, look, shape, dice["height"]), dice["height"])
    # a roof is not much higher than the walls that carry it, unless the tags say so
    for k, p in enumerate(pieces):
        if "roof:height" not in p["own"] and shape[k] not in ("dome", "onion", "flat") and style[k] != "church":
            roof_h[k] = min(roof_h[k], 0.95 * (eave[k] - min_h[k]) + 0.6)

    landmark = buildings_landmarks.keys(pieces)
    street, number = addresses(pieces)
    centre = shapely.centroid(np.array([p["poly"] for p in pieces], dtype=object))
    core = shapely.contains(common.packed(), centre)               # one can skate to the far side of every packed region, so its houses need walls and roofs too
    out = []
    for k, p in enumerate(pieces):
        t = p["tags"]
        material, roof_colour = buildings_roof.material_of(t, p["own"], shape[k], style[k], dice["material"][k], s["area"][k], seen, k)
        mast = buildings_geom.mast(t)
        wall = buildings_roof.colour(t.get("building:colour") or t.get("building:color")) or (buildings_roof.mast_colour(t) if mast else None)
        out.append({"id": p["id"], "poly": p["poly"], "zone": "core" if core[k] else "outer", "eave": round(float(eave[k]), 2), "min_h": round(float(min_h[k]), 2), "h_src": source[k],
                    "levels": int(levels[k]), "roof": shape[k], "roof_h": round(float(roof_h[k]), 2), "roof_mat": material, "style": style[k], "year": int(look["year"][k]) or None,
                    "color": wall, "roof_color": roof_colour, "use": use[k], "name": t.get("name"),
                    "street": street[k], "number": number[k], "landmark": landmark[k], "mast": mast})
    buildings_byhand.apply(out, [p["parent"] for p in pieces])
    if seen:
        OVERRULED.write_text("id\ttag\tit says\tthe photograph shows\n" + "".join("\t".join(x) + "\n" for x in seen.overruled))
        print(f"{len(seen.overruled)} tags of roofs are plainly contradicted by the aerial photograph: {OVERRULED}")
    return out


def test():
    """Finish the heights as if some of the known ones were unknown, and compare."""
    pieces, s = buildings_geom.load(), buildings_shape.load()
    guess = load_guess(pieces, s)
    laser, look = buildings_laser.load(), buildings_style.load()
    core, dice = np.array([p["zone"] == "core" for p in pieces]), roll(pieces, look)
    shape = roof_shapes(pieces, s, look, dice["shape"], roofs_table.Seen([p["id"] for p in pieces]))
    roof = roof_heights(pieces, s, look, shape, dice["height"])
    middle = np.array([buildings_height.MID[x] for x in shape])
    i, j, length = buildings_shape.load_contacts()
    blind = {**guess, "model": guess["cross"], "laser": np.full(len(pieces), np.nan)}
    big = s["area"] > 60
    block = (length > 5) & np.isin(look["style"][i], list(TENEMENTS)) & np.isin(look["style"][j], list(TENEMENTS)) & (np.minimum(s["area"][i], s["area"][j]) > 200)
    for weight in (0.0, buildings_height.NEIGHBOUR_WEIGHT, 2.0):
        print(f"--- weight of the neighbours {weight}")
        eave, high, *_ = buildings_height.final(pieces, s, blind, laser, look, shape, roof, dice["height"], weight)
        h, truth, free = eave + middle * high, guess["laser"], np.isnan(guess["known"])
        for name, m in (("core", core), ("core, > 200 m2", core & (s["area"] > 200)), ("core, 60-200 m2", core & big & (s["area"] <= 200)), ("core, < 60 m2", core & ~big), ("outer ring", ~core)):
            buildings_guess.report("height against laser, no OSM height, " + name, h, truth, m & free)
        buildings_guess.report("height against laser, OSM storeys, core", h, truth, core & ~free)
        # hide the storeys of every tenth building
        hidden = np.isfinite(guess["levels"]) & (buildings_style.noise([p["id"] for p in pieces], "hide") < 0.1)
        part = {**guess, "levels": np.where(hidden, np.nan, guess["levels"]), "model": np.where(hidden, guess["cross"], guess["model"]), "laser": np.where(hidden, np.nan, guess["laser"])}
        eave, high, levels, *_ = buildings_height.final(pieces, s, part, laser, look, shape, roof, dice["height"], weight)
        for name, m in (("core, > 60 m2", core & big), ("core, > 200 m2, 3 storeys or more", core & (s["area"] > 200) & (guess["levels"] >= 3))):
            m = m & hidden & ["height" not in p["own"] for p in pieces]
            d = np.abs(levels - guess["levels"])[m]
            print(f"hidden storeys, {name}: n {m.sum()}, exact {(d == 0).mean():.2f}, at most one off {(d <= 1).mean():.2f}, at most two off {(d <= 2).mean():.2f}")
        d = np.abs(eave[i] - eave[j])
        known = np.isfinite(guess["levels"])
        for name, m in (("both storeys known", known[i] & known[j]), ("both from the model", ~(known[i] | known[j]) & np.isnan(guess["laser"][i]) & np.isnan(guess["laser"][j]))):
            m = m & block & core[i]
            print(f"eaves of tenements that share a wall, {name}: n {m.sum()}, median difference {np.median(d[m]):.2f} m, 90% {np.percentile(d[m], 90):.2f} m")


def run(step):
    t = time.time()
    subprocess.run([sys.executable, str(Path(__file__).with_name(f"buildings_{step}.py"))], check=True)
    print(f"--- {step}: {time.time() - t:.0f} s", flush=True)


def main():
    steps, first = STEPS, sys.argv[1:] == ["first"]
    if sys.argv[1:] == ["test"]:
        sys.exit(test())
    if len(sys.argv) == 3 and sys.argv[1] == "from":
        steps = [] if sys.argv[2] == "assemble" else STEPS[STEPS.index(sys.argv[2]):]
    elif len(sys.argv) != 1 and not first:
        sys.exit(__doc__)
    for step in steps:
        run(step)
    result = assemble(first)
    part = OUT.with_suffix(".part")
    with open(part, "wb") as f:
        pickle.dump(result, f, protocol=5)
    part.rename(OUT)
    print(f"{len(result)} buildings, {OUT.stat().st_size / 1e6:.0f} MB")
    core = [b for b in result if b["zone"] == "core"]
    for key in ("h_src", "roof", "roof_mat", "style", "use"):
        print(key, collections.Counter(b[key] for b in core).most_common(), flush=True)
    for step in SURFACES:
        run(step)


if __name__ == "__main__":
    main()
