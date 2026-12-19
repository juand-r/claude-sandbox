"""Validation learning curves for runs matching a prefix, one panel per data budget.

Usage: python plot_curves.py s2_ docs/figs/s2_curves.png
Plots the early-stopping metric (validation CE with refitted scale) against training tokens seen.
Width-128 cosine-head runs with seed 0 only; other widths, heads and seeds are left to the tables.
"""
import glob
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from summarize import condition

HERE = os.path.dirname(os.path.abspath(__file__))
# Fixed colour per condition (colour follows the entity), default categorical palette slots in order.
COLORS = {"full": "#257de0", "ball": "#f47230", "ballfix16": "#00b894", "ball_reg": "#f2a600",
          "reg": "#ee7fac", "full_reg": "#008a17", "dot": "#6a4ce2"}
TEXT, GRID = "#333333", "#e5e5e5"


def main(prefix, out):
    runs = {}
    for d in sorted(glob.glob(os.path.join(HERE, "runs", prefix + "*"))):
        res = os.path.join(d, "result.json")
        log = os.path.join(d, "log.jsonl")
        if not os.path.exists(log) or os.path.getsize(log) == 0:
            continue
        lines = [json.loads(l) for l in open(log)]
        if not os.path.exists(res):  # run in progress
            continue
        a = json.load(open(res))["args"]
        if a["d_model"] != 128 or a["seed"] != 0:
            continue
        runs.setdefault(a["budget"], {})[condition(a)] = (a, lines)
    budgets = sorted(runs)
    if not budgets:
        sys.exit("no finished runs")
    fig, axes = plt.subplots(1, len(budgets), figsize=(5.2 * len(budgets), 4), squeeze=False, sharey=True)
    for ax, b in zip(axes[0], budgets):
        for cond, (a, lines) in sorted(runs[b].items()):
            tok = [r["step"] * a["batch"] * a["ctx"] / 1e6 for r in lines]
            ce = [r["val_es"] for r in lines]
            c = COLORS.get(cond, "#888888")
            ax.plot(tok, ce, color=c, lw=2, label=cond)
            ax.annotate(cond, (tok[-1], ce[-1]), xytext=(4, 0), textcoords="offset points", color=TEXT,
                        fontsize=8, va="center")
        ax.set_title(f"training budget {b / 1e6:g}M tokens", color=TEXT, fontsize=10)
        ax.set_xlabel("training tokens seen (millions)", color=TEXT)
        ax.grid(color=GRID, lw=0.8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0][0].set_ylabel("validation CE, nats/token (refitted scale)", color=TEXT)
    axes[0][-1].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.savefig(out, dpi=200)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
