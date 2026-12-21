"""Test CE by training frequency of the target word, for several full-softmax (cosine-head) runs.

Buckets are by the number of times the target word occurs in the first 0.5M training tokens (the
small budget), so the same word falls in the same bucket for every model. Each model is scored at its
refitted scale (result.json scale_fitted). Prints, per bucket: share of test tokens, mean CE per model,
and each bucket's share of the total CE of the first model.

Usage: python analyze_freq.py RUN [RUN ...]   (writes docs/analysis_freq.json)
"""
import json
import os
import sys

import torch
import torch.nn.functional as F

from analyze_hier import load_model
from train import load, windows

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET_BUDGET = 500_000
EDGES = (0, 1, 5, 20, 100, 1000)  # bucket i holds counts in [EDGES[i], EDGES[i+1]); the last is open


def bucket_names():
    names = []
    for i, lo in enumerate(EDGES):
        hi = EDGES[i + 1] if i + 1 < len(EDGES) else None
        names.append("0" if (lo, hi) == (0, 1) else (f"{lo}-{hi - 1}" if hi else f">={lo}"))
    return names


@torch.no_grad()
def per_token_ce(run):
    model, res = load_model(run)
    s = res["scale_fitted"]
    out = []
    for x, y in windows(load("test"), model.c.ctx):
        lp = model.logits(model.hidden(x), s).log_softmax(-1)
        out.append(-lp.gather(-1, y.unsqueeze(-1)).squeeze(-1).flatten())
    return torch.cat(out)


def main(runs):
    counts = torch.bincount(load("train")[:BUCKET_BUDGET], minlength=8192)
    ys = torch.cat([y.flatten() for _, y in windows(load("test"), 128)])
    b = torch.bucketize(counts[ys], torch.tensor(EDGES[1:]), right=True)
    ces = {r: per_token_ce(r) for r in runs}
    names = bucket_names()
    rows = []
    for i, name in enumerate(names):
        m = b == i
        row = {"bucket": name, "token_share": m.float().mean().item()}
        for r in runs:
            row[r] = ces[r][m].mean().item() if m.any() else float("nan")
        row["share_of_total_ce_" + runs[0]] = (ces[runs[0]][m].sum() / ces[runs[0]].sum()).item()
        rows.append(row)
    total = {r: ces[r].mean().item() for r in runs}
    json.dump({"bucket_budget": BUCKET_BUDGET, "rows": rows, "total": total},
              open(os.path.join(HERE, "docs", "analysis_freq.json"), "w"), indent=1)
    print("| count in first 0.5M tokens | share of test tokens | " + " | ".join(runs) +
          f" | share of total CE ({runs[0]}) |")
    print("|" + "---|" * (len(runs) + 3))
    for row in rows:
        print(f"| {row['bucket']} | {row['token_share']:.3f} | " + " | ".join(f"{row[r]:.3f}" for r in runs) +
              f" | {row['share_of_total_ce_' + runs[0]]:.3f} |")
    print("| all | 1 | " + " | ".join(f"{total[r]:.3f}" for r in runs) + " | 1 |")


if __name__ == "__main__":
    torch.set_num_threads(1)
    main(sys.argv[1:])
