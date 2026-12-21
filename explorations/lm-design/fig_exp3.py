"""Figures for the experiment 3 report. Usage: python fig_exp3.py

docs/figs/exp3_delta.png: test CE of each EXP3 run minus its paired full-softmax baseline (same seed), with
  the seed-to-seed gap of the baseline (0.014) shaded. Runs that have not finished are skipped.
docs/figs/exp3_share_buckets.png: per-frequency-bucket test CE change of the class-shared embedding runs
  against the baseline (from docs/analysis_freq_share.json).
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = os.path.join(HERE, "docs", "figs")
TEXT, GRID, MUTED = "#333333", "#e5e5e5", "#8a8a8a"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
SEED_GAP = 0.014  # |test CE seed 0 - seed 1| of the full baseline (5.645 vs 5.631)
BASE = {1: "s2_full_d128_500k_seed1", 0: "s2_full_d128_500k"}
# (run, label, seed of the run and its baseline); top to bottom in the figure
RUNS = [("e3_share_kmeans90_wdr1_500k_seed1", "shared emb., k-means classes, wd(r) 1", 1),
        ("e3_share_kmeans90_wdr1_500k_seed0", "same, seed 0 (own classes)", 0),
        ("e3_share_kmeans90_wdr0.1_500k_seed1", "shared emb., k-means classes, wd(r) 0.1", 1),
        ("e3_share_random90_wdr1_500k_seed1", "shared emb., random classes, wd(r) 1", 1),
        ("e3_vattn_flat_500k_seed1", "vocab attention, flat", 1),
        ("e3_vattn_2level_500k_seed1", "vocab attention, two-level", 1),
        ("e3_overlap_kmeans2x_500k_seed1", "overlapping classes (2 clusterings)", 1),
        ("e2_hier_kmeans_500k_seed1", "EXP2 ref.: hierarchy, one clustering", 1)]


def test_ce(run):
    p = os.path.join(HERE, "runs", run, "result.json")
    return json.load(open(p))["test_ce_fitted"] if os.path.exists(p) else None


def style(ax):
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=TEXT)


def fig_delta():
    rows = [(label, test_ce(r) - test_ce(BASE[s])) for r, label, s in RUNS if test_ce(r) is not None]
    fig, ax = plt.subplots(figsize=(7.5, 0.45 * len(rows) + 1.3), dpi=150)
    ax.axvspan(-SEED_GAP, SEED_GAP, color=GRID, zorder=0)
    ax.axvline(0, color=MUTED, lw=1)
    ys = list(range(len(rows)))[::-1]
    for y, (label, d) in zip(ys, rows):
        ax.plot([0, d], [y, y], color=BLUE, lw=2, solid_capstyle="round")
        ax.plot(d, y, "o", color=BLUE, ms=8, mec="white", mew=2, zorder=3)
        ax.annotate(f"{d:+.3f}", (d, y), xytext=(8 if d >= 0 else -8, 0), textcoords="offset points",
                    ha="left" if d >= 0 else "right", va="center", color=TEXT, fontsize=9)
    ax.set_yticks(ys, [r[0] for r in rows], color=TEXT, fontsize=9)
    lo = min(d for _, d in rows)
    hi = max(d for _, d in rows)
    ax.set_xlim(min(lo, -SEED_GAP) - 0.025, max(hi, SEED_GAP) + 0.025)
    ax.set_xlabel("test CE minus full-softmax baseline of the same seed\n(nats/token; lower is better)", color=TEXT)
    ax.set_title("EXP3, 0.5M tokens. Grey band: baseline seed-to-seed gap (0.014)", color=TEXT, fontsize=10)
    style(ax)
    fig.tight_layout()
    out = os.path.join(FIGS, "exp3_delta.png")
    fig.savefig(out)
    print(out)


def fig_share_buckets():
    d = json.load(open(os.path.join(HERE, "docs", "analysis_freq_share.json")))
    base = BASE[1]
    series = [("e3_share_kmeans90_wdr1_500k_seed1", "k-means classes, wd(r) 1", BLUE),
              ("e3_share_kmeans90_wdr0.1_500k_seed1", "k-means classes, wd(r) 0.1", AQUA),
              ("e3_share_random90_wdr1_500k_seed1", "random classes, wd(r) 1", ORANGE)]
    # counts 0 and 1-4 (1.3% of tokens together) are left out: their changes (+0.16 to +2.9 nats) would
    # flatten the scale; the report's table gives them
    rows = [r for r in d["rows"] if r["bucket"] not in ("0", "1-4")]
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=150)
    n, w = len(series), 0.26
    for i, (run, label, color) in enumerate(series):
        xs = [j + (i - (n - 1) / 2) * w for j in range(len(rows))]
        ax.bar(xs, [r[run] - r[base] for r in rows], width=w - 0.03, color=color, label=label)
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xticks(range(len(rows)),
                  [f"{r['bucket']}\n({100 * r['token_share']:.0f}% of tokens)" for r in rows], fontsize=9)
    ax.set_xlabel("times the target word occurs in the first 0.5M training tokens", color=TEXT)
    ax.set_ylabel("test CE change vs baseline (nats)", color=TEXT)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=TEXT)
    ax.legend(frameon=False, fontsize=9)
    ax.set_title("Class-shared embeddings vs baseline, by word frequency (seed 1; words seen < 5 times not shown)",
                 color=TEXT, fontsize=10)
    fig.tight_layout()
    out = os.path.join(FIGS, "exp3_share_buckets.png")
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    os.makedirs(FIGS, exist_ok=True)
    fig_delta()
    fig_share_buckets()
