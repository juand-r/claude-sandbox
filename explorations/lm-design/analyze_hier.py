"""Where does a hierarchical head lose (or gain) against the full softmax?

Any distribution over words splits exactly, for a fixed word-to-class map, as
  -log p(y) = -log p(class(y)) - log p(y | class(y)),   p(c) = sum of p(w) over w in c.
For a hierarchy run, both terms come straight from its two levels. For the full-softmax baseline, the
same classes are imposed afterwards: p(c) is the summed softmax mass of the class's words.
Comparing the two terms on the test set tells whether the hierarchy is worse at choosing the class
or at choosing the word inside it. Both models are scored at their refitted scale or temperature.

Usage: python analyze_hier.py HIER_RUN [HIER_RUN ...]   (baseline: s2_full_d128_500k_seed1)
Writes runs/<HIER_RUN>/hier_split.json and prints a markdown table.
"""
import json
import os
import sys

import torch

from lm import LM, Config
from train import load, windows

HERE = os.path.dirname(os.path.abspath(__file__))
BASELINE = "s2_full_d128_500k_seed1"


def load_model(run):
    d = os.path.join(HERE, "runs", run)
    ck = torch.load(os.path.join(d, "ckpt_best.pt"), map_location="cpu")
    model = LM(Config(**ck["config"]))
    model.load_state_dict(ck["state_dict"])  # includes the class map buffers for hierarchy runs
    model.eval()
    return model, json.load(open(os.path.join(d, "result.json")))


@torch.no_grad()
def class_split(logp, y, class_of, n_classes):
    """Summed -log p(class(y)) and -log p(y | class(y)) for log-probs logp (N, V)."""
    idx = class_of.expand_as(logp)
    m = torch.full((len(y), n_classes), float("-inf")).scatter_reduce(-1, idx, logp, reduce="amax")
    m = torch.where(torch.isinf(m), torch.zeros_like(m), m)
    lp_c = m + torch.zeros_like(m).scatter_add(-1, idx, (logp - m.gather(-1, idx)).exp()).log()
    c_y = class_of[y]
    nll_c = -lp_c.gather(-1, c_y.unsqueeze(-1)).squeeze(-1)
    nll_w = -logp.gather(-1, y.unsqueeze(-1)).squeeze(-1) - nll_c
    return nll_c.sum().item(), nll_w.sum().item(), (lp_c.argmax(-1) == c_y).sum().item()


@torch.no_grad()
def split(run):
    hm, hres = load_model(run)
    fm, fres = load_model(BASELINE)
    t, s = hres["temperature_fitted"], fres["scale_fitted"]
    class_of, C = hm.class_of, hm.c.n_classes
    acc = {"hier": [0.0, 0.0, 0], "full": [0.0, 0.0, 0]}
    n = 0
    for x, y in windows(load("test"), hm.c.ctx):
        y = y.flatten()
        lp_h = hm.hier_logp(hm.hidden(x), t).flatten(0, 1)
        lp_f = fm.logits(fm.hidden(x), s).log_softmax(-1).flatten(0, 1)
        for key, lp in (("hier", lp_h), ("full", lp_f)):
            a, b, c = class_split(lp, y, class_of, C)
            acc[key][0] += a
            acc[key][1] += b
            acc[key][2] += c
        n += len(y)
    out = {"run": run, "baseline": BASELINE, "n_tokens": n}
    for key, (a, b, c) in acc.items():
        out[key] = {"class_ce": a / n, "within_class_ce": b / n, "total_ce": (a + b) / n, "class_acc": c / n}
    json.dump(out, open(os.path.join(HERE, "runs", run, "hier_split.json"), "w"), indent=1)
    return out


def main(runs):
    print("| hierarchy run | model scored | class CE | within-class CE | total test CE | top class correct |")
    print("|" + "---|" * 6)
    for r in runs:
        o = split(r)
        for key in ("hier", "full"):
            v = o[key]
            name = "hierarchy" if key == "hier" else "full softmax, same classes imposed"
            print(f"| {r} | {name} | {v['class_ce']:.3f} | {v['within_class_ce']:.3f} | {v['total_ce']:.3f} | "
                  f"{v['class_acc']:.3f} |", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
