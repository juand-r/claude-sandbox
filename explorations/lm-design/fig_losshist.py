"""Histogram of per-token loss -log p(target) for two runs (validation slice, refitted scale).

Usage: python fig_losshist.py RUN_A LABEL_A RUN_B LABEL_B OUT.png
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analyze_tail import analyze

TEXT, GRID, REF = "#333333", "#e5e5e5", "#888888"
COLORS = ["#257de0", "#f47230"]  # default categorical slots 1 and 2


def main(run_a, label_a, run_b, label_b, out):
    bins = np.linspace(0, 16, 81)
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    for (run, label), c in zip([(run_a, label_a), (run_b, label_b)], COLORS):
        r = analyze(run)
        ax.hist(r["losses"], bins=bins, histtype="step", lw=2, color=c, density=True)
        ax.axvline(r["loss_p50"], color=c, lw=1, ls=":")
        peak = np.histogram(r["losses"], bins=bins, density=True)[0].max()
        ax.annotate(f"{label}: CE {r['ce']:.2f}, median {r['loss_p50']:.2f}", (r["loss_p50"], peak),
                    xytext=(6, 4), textcoords="offset points", color=TEXT, fontsize=8)
    ax.axvline(np.log(8192), color=REF, lw=1, ls="--")
    ax.annotate("uniform guess (9.01)", (np.log(8192), 1.0), xytext=(6, 0), textcoords="offset points", color=REF,
                fontsize=8)
    ax.set_xlabel("per-token loss, -log p(target) in nats", color=TEXT)
    ax.set_ylabel("density", color=TEXT)
    ax.set_title("Per-token loss, 0.5M-token budget (dotted lines: medians)", color=TEXT, fontsize=10, loc="left")
    ax.grid(color=GRID, lw=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    print("wrote", out)


if __name__ == "__main__":
    main(*sys.argv[1:6])
