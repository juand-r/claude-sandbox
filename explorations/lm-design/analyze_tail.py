"""Where does a trained model put its probability? Tail-mass analysis for experiment 1.

For each run given, loads runs/<name>/ckpt_best.pt and, on the first N_TOKENS validation tokens,
at the scale refitted on validation (result.json "scale_fitted"; the dot head has no scale), reports:
  mass_top64   mean probability on the 64 highest-scoring words
  mass_tail    1 - mass_top64
  p_target     mean probability of the target
  rank_median  median rank of the target (0 = top)
  in_top64     fraction of positions with the target in the top 64
  ce           full-softmax CE (check against result.json)
  loss_p50/p90 median and 90th percentile of the per-token loss -log p(target)
Usage: python analyze_tail.py s2_full_d128_500k s2_ball_d128_500k ...
"""
import json
import os
import sys

import numpy as np
import torch
import torch.nn.functional as F

from lm import LM, Config
from train import load, windows

HERE = os.path.dirname(os.path.abspath(__file__))
N_TOKENS = 65_536
TOP = 64


@torch.no_grad()
def analyze(name):
    d = os.path.join(HERE, "runs", name)
    ck = torch.load(os.path.join(d, "ckpt_best.pt"), map_location="cpu")
    res = json.load(open(os.path.join(d, "result.json")))
    model = LM(Config(**ck["config"]))
    model.load_state_dict(ck["state_dict"])
    model.eval()
    scale = res.get("scale_fitted")  # None for the dot head
    val = load("val")[:N_TOKENS]
    mass_top, p_t, ranks, ce = [], [], [], []
    for x, y in windows(val, model.c.ctx):
        logp = model.logits(model.hidden(x), scale).log_softmax(-1).flatten(0, 1)
        y = y.flatten()
        lp_t = logp.gather(-1, y.unsqueeze(-1)).squeeze(-1)
        mass_top.append(logp.topk(TOP, dim=-1).values.exp().sum(-1))
        p_t.append(lp_t.exp())
        ranks.append((logp > lp_t.unsqueeze(-1)).sum(-1))
        ce.append(-lp_t)
    mass_top, p_t, ranks, ce = (torch.cat(t) for t in (mass_top, p_t, ranks, ce))
    return {"run": name, "scale": scale, "ce": ce.mean().item(), "mass_top64": mass_top.mean().item(),
            "mass_tail": 1 - mass_top.mean().item(), "p_target": p_t.mean().item(),
            "rank_median": float(np.median(ranks.numpy())), "in_top64": (ranks < TOP).float().mean().item(),
            "loss_p50": float(np.percentile(ce.numpy(), 50)), "loss_p90": float(np.percentile(ce.numpy(), 90)),
            "losses": ce.numpy()}


def main(names):
    print("| run | scale | CE | mass in top 64 | mass outside top 64 | mean p(target) | median target rank | "
          "target in top 64 | median loss | 90th pct loss |")
    print("|" + "---|" * 10)
    for n in names:
        r = analyze(n)
        sc = "-" if r["scale"] is None else f"{r['scale']:.1f}"
        print(f"| {n} | {sc} | {r['ce']:.3f} | {r['mass_top64']:.3f} | {r['mass_tail']:.3f} | {r['p_target']:.3f} | "
              f"{r['rank_median']:.0f} | {r['in_top64']:.3f} | {r['loss_p50']:.2f} | {r['loss_p90']:.2f} |", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
