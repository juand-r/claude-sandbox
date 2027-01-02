"""How often the rules give a house the style that a reader saw, when its own photograph does not count.  2 January 2027; runs in the folder pipeline/ with a finished building model:

    python ../docs/another_city/scripts/style_test/readings.py [weights of a neighbour, 1.6 2.5 4]

1. Five rounds over the houses read from photographs (seen_colours.txt, houses_described.txt) without the 156 of the test: each fifth is judged with the other four as evidence for the age of the neighbours.
   Change rules and weights only after these numbers.
2. The 156 houses (lab0.txt, without the bad photographs and without those that were used earlier), once, with the weight that did best.
"""
import collections, json, pathlib, subprocess, sys
import numpy as np
sys.path.insert(0, ".")
import buildings_geom, buildings_guess, buildings_shape, buildings_sources, buildings_style as BS, facade_rules as R

HERE = pathlib.Path(__file__).resolve().parent
FIRST = "558fdd1b:explorations/budapest-skate/pipeline/facades_ref/seen_colours.txt"            # the houses that were known before the test was made
ORDER, BAD = json.loads((HERE / "order.json").read_text()), {i for f in ("bad_test.json", "bad_dev.json") for i in json.loads((HERE / f).read_text())}


def labels(name):
    out = {}
    for line in (HERE / name).read_text().splitlines():
        first, *letters = line.split() or [0]
        for k, x in enumerate(letters, int(first)):
            if x != "x":
                out.setdefault(ORDER[k][0], R.SEEN_STYLE[x[0]])
    return out


def main(weights):
    model = pieces, shape, sources, guess = buildings_geom.load(), buildings_shape.load(), buildings_sources.load(), buildings_guess.load()
    before = {x.split("|")[0] for x in subprocess.run(["git", "show", FIRST], capture_output=True, text=True, check=True).stdout.splitlines()[1:]}
    used, parent, place = labels("lab1.txt"), [p["parent"] for p in pieces], {}
    for k, p in enumerate(pieces):
        for i in {p["parent"], p["id"]}:
            if i not in place or shape["area"][k] > shape["area"][place[i]]:
                place[i] = k
    test = {i: s for i, s in labels("lab0.txt").items() if i not in BAD | before and i not in used and i in place}
    held = {parent[place[i]] for i in test}
    evidence = {i: x["style"] for i, x in R.seen_houses().items() if i in place and parent[place[i]] not in held}
    lots = dict(zip(sorted({parent[place[i]] for i in evidence}), np.random.default_rng(1).integers(0, 5, len(evidence))))          # parts of one building stay together

    def judge(known, weight):
        R.seen_houses, BS.NEIGHBOUR = lambda: {i: {"style": s} for i, s in known.items()}, weight
        return BS.build(*model, BS.seen_styles(pieces), own=False)

    right = collections.Counter()
    for weight in weights:
        for part in range(5):
            out = judge({i: s for i, s in evidence.items() if lots[parent[place[i]]] != part}, weight)
            right[weight] += sum(out["style"][place[i]] == s for i, s in evidence.items() if lots[parent[place[i]]] == part)
        print(f"neighbours count {weight}: {right[weight]} of {len(evidence)}", flush=True)
    best = max(weights, key=right.get)
    out = judge(evidence, best)
    print(f"the houses of the test, neighbours count {best}: {sum(out['style'][place[i]] == s for i, s in test.items())} of {len(test)}")


if __name__ == "__main__":
    main([float(x) for x in sys.argv[1:]] or [BS.NEIGHBOUR])
