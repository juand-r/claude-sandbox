"""Validation curves for the experiment 2 report. Usage: python fig_exp2.py

Writes docs/figs/exp2_hier.png. Metric on every curve: CE on the first 65,536 validation tokens at a
scale (full softmax) or temperature (hierarchy) refitted at each evaluation, i.e. the early-stopping
metric. Runs that do not exist yet are skipped. The old-protocol hierarchy run and the entmax run are
left out: their logged metric is not this one. The gated hierarchy is left out because its curve lies
above the plotted range (6.4-6.9 nats at steps 100-1000).
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = os.path.join(HERE, "docs", "figs")
TEXT, GRID = "#333333", "#e5e5e5"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"
# fixed color per run, in categorical order; a run keeps its color whether or not the others exist
RUNS = [("s2_full_d128_500k_seed1", "full softmax", BLUE),
        ("e2_hier_freq_500k_seed1", "hierarchy, frequency bins", ORANGE),
        ("e2_hier_kmeans_500k_seed1", "hierarchy, k-means classes", AQUA),
        ("e2_hier_dynamic_500k_seed1", "hierarchy, dynamic classes", MAGENTA),
        ("e2_full_cls_kmeans_lam1_500k_seed1", "full softmax + class loss", GREEN)]


def main():
    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=150)
    for run, label, color in RUNS:
        p = os.path.join(HERE, "runs", run, "log.jsonl")
        if not os.path.exists(p):
            continue
        rows = [json.loads(l) for l in open(p)]
        if not rows:
            continue
        x, y = [r["step"] for r in rows], [r["val_es"] for r in rows]
        ax.plot(x, y, color=color, lw=2, label=label)
        i = min(range(len(y)), key=y.__getitem__)
        ax.plot(x[i], y[i], "o", color=color, ms=8, mec="white", mew=2, zorder=3)
    ax.set_ylim(5.45, 6.1)
    ax.set_xlabel("training step (batch of 32 x 128 tokens; 0.5M training tokens = 122 steps per epoch)", color=TEXT)
    ax.set_ylabel("validation CE, nats/token (refitted)", color=TEXT)
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=TEXT)
    ax.legend(frameon=False, fontsize=9)
    ax.set_title("Hierarchical heads vs full softmax, 0.5M tokens, seed 1 (dot = best step)", color=TEXT, fontsize=10)
    fig.tight_layout()
    os.makedirs(FIGS, exist_ok=True)
    out = os.path.join(FIGS, "exp2_hier.png")
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
