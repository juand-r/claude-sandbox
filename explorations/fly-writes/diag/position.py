"""Position control (27 December): are held-out answers worse right after a reset?

Every held-out prompt in evaluate.full starts right after BOS, but most training problems follow
an earlier problem and a newline. This scores the same 256 sums and 256 puzzles (same seeds as
evaluate.full) twice: as evaluated, and with one solved training-split problem of the same kind
and a newline in front. Forward passes only.

Usage: python diag/position.py RUN_DIR CKPT
Writes results/analysis/position_<run>_<step>.json
"""
import json
import sys

import numpy as np

sys.path.insert(0, ".")
import evaluate
import tasks
from analysis import OUT, build, name_of


def score(net, maker, seed, n_new, prefix_seed, n=256):
    rng = np.random.default_rng(seed)
    probs = [maker(rng, "test") for _ in range(n)]
    prng = np.random.default_rng(prefix_seed)
    prefixes = ["".join(maker(prng, "train")) + "\n" for _ in range(n)]
    out = {}
    for name, prompts in (("after_reset", [p for p, _ in probs]),
                          ("after_one_problem", [q + p for q, (p, _) in zip(prefixes, probs)])):
        got = [g.rstrip("\n\x02") for g in evaluate.answer(net, prompts, n_new, "\n\x02")]
        out[name] = {"exact": float(np.mean([g == a for g, (_, a) in zip(got, probs)])),
                     "rows": [(p, a, g) for p, (_, a), g in zip(prompts, probs, got)]}
    return out


if __name__ == "__main__":
    run, ckpt = sys.argv[1:3]
    net, _, _, d = build(run, ckpt)
    res = {"math": score(net, tasks.math_problem, 11, 6, 101), "logic": score(net, tasks.logic_problem, 12, 10, 102)}
    for k, v in res.items():
        print(k, {name: round(x["exact"], 3) for name, x in v.items()})
    json.dump(res, open(f"{OUT}/position_{name_of(run, d)}.json", "w"))
