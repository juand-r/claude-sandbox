"""Figures for the experiment 1 report. Usage: python fig_exp1.py 2000000

Writes docs/figs/exp1_<budget>_{main,ksweep,fullvariants}.png from runs/*/log.jsonl (seed 0, width 128).
All curves: early-stopping metric = CE on the first 65,536 validation tokens, scale refitted.
"""
import glob
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from summarize import condition
from train import EARLY_STOP_TOKENS, load

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = os.path.join(HERE, "docs", "figs")
TEXT, GRID, REF = "#333333", "#e5e5e5", "#888888"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")


def curves(budget):
    """condition -> (tokens seen in millions, val CE) for seed-0, width-128 runs at this budget."""
    out = {}
    for d in sorted(glob.glob(os.path.join(HERE, "runs", "s*"))):
        log, res = os.path.join(d, "log.jsonl"), os.path.join(d, "result.json")
        if not (os.path.exists(log) and os.path.exists(res)):
            continue
        a = json.load(open(res))["args"]
        if a["budget"] != budget or a["d_model"] != 128 or a["seed"] != 0:
            continue
        rows = [json.loads(l) for l in open(log)]
        out[condition(a)] = (np.array([r["step"] * a["batch"] * a["ctx"] / 1e6 for r in rows]),
                             np.array([r["val_es"] for r in rows]))
    return out


def unigram_ce(budget):
    """Add-one unigram CE on the early-stopping validation slice, estimated from the training prefix."""
    tr = load("train")[:budget].numpy()
    va = load("val")[:EARLY_STOP_TOKENS].numpy()
    c = np.bincount(tr, minlength=8192).astype(np.float64) + 1.0
    return float(-np.log(c / c.sum())[va].mean())


def label_ends(ax, items, min_gap):
    """Direct labels at line ends, nudged apart vertically. items: (x_end, y_end, text)."""
    items = sorted(items, key=lambda t: t[1])
    ys = []
    for _, y, _ in items:
        ys.append(max(y, ys[-1] + min_gap) if ys else y)
    for (x, _, text), y in zip(items, ys):
        ax.annotate(text, (x, y), xytext=(6, 0), textcoords="offset points", color=TEXT, fontsize=8, va="center")


def style(ax, title, ylabel):
    ax.set_title(title, color=TEXT, fontsize=10, loc="left")
    ax.set_xlabel("training tokens seen (millions)", color=TEXT)
    ax.set_ylabel(ylabel, color=TEXT)
    ax.grid(color=GRID, lw=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=TEXT)


def plot_lines(ax, cur, series, ylim):
    ends = []
    for cond, color, label in series:
        if cond not in cur:
            continue
        x, y = cur[cond]
        ax.plot(x, y, color=color, lw=2)
        ends.append((x[-1], y[-1], label))
    label_ends(ax, ends, min_gap=0.045 * (ylim[1] - ylim[0]))
    ax.set_ylim(*ylim)


def save(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print("wrote", path)


def main(budget):
    cur = curves(budget)
    tag = f"{budget // 1000}k"
    ylabel = "validation CE, nats/token"
    uni = unigram_ce(budget)

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.axhline(uni, color=REF, lw=1, ls="--")
    ax.annotate(f"unigram model ({uni:.2f})", (0.6, uni), xytext=(2, -11), textcoords="offset points", color=REF,
                fontsize=8)
    plot_lines(ax, cur, [("full", BLUE, "full"), ("ball", ORANGE, "ball (k=64)"), ("ballfix16", AQUA, "ballfix16"),
                         ("ball_reg", YELLOW, "ball_reg"), ("reg", MAGENTA, "reg (collapses)")], (4.5, 9.1))
    style(ax, f"Ball losses vs ordinary cross-entropy, {budget / 1e6:g}M-token budget", ylabel)
    save(fig, f"exp1_{tag}_main.png")

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    plot_lines(ax, cur, [("full", BLUE, "full (all 8,192 words)"), ("ball", ORANGE, "ball, k=64"),
                         ("ball_k256", VIOLET, "ball, k=256"), ("ball_k1024", RED, "ball, k=1024")], (4.5, 8.0))
    style(ax, f"Ball size: the gap shrinks as k grows, {budget / 1e6:g}M-token budget", ylabel)
    save(fig, f"exp1_{tag}_ksweep.png")

    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.axhline(0, color=REF, lw=1)
    ends = []
    pairs = [(f"s2_full_d128_{tag}{sfx}", f"s3_full_reg_lam1_d128_{tag}{sfx}", f"full_reg, lam=1{lab}", GREEN)
             for sfx, lab in [("", ", seed 0"), ("_seed1", ", seed 1"), ("_seed2", ", seed 2")]]
    pairs += [(f"s2_full_d128_{tag}", f"s3_full_reg_lam0.1_d128_{tag}", "full_reg, lam=0.1", VIOLET),
              (f"s2_full_d128_{tag}", f"s3_full_ub_d128_{tag}", "full_ub", RED)]
    for base, other, label, color in pairs:
        A, B = run_log(base), run_log(other)
        if A is None or B is None:
            continue
        (args, A), (_, B) = A, B
        steps = sorted(set(A) & set(B))
        dx = np.array(steps) * args["batch"] * args["ctx"] / 1e6
        dy = np.array([B[s_] - A[s_] for s_ in steps])
        ax.plot(dx, dy, color=color, lw=1.5)
        ends.append((dx[-1], dy[-1], label))
    label_ends(ax, ends, min_gap=0.009)
    ax.set_ylim(-0.12, 0.12)
    style(ax, f"Variants minus plain cross-entropy (same seed), {budget / 1e6:g}M tokens",
          "difference in validation CE (below 0 = better)")
    save(fig, f"exp1_{tag}_fullvariants.png")


def run_log(name):
    """(args, {step: validation CE}) for a finished run, or None if the run is missing or unfinished."""
    d = os.path.join(HERE, "runs", name)
    if not os.path.exists(os.path.join(d, "result.json")):
        return None
    args = json.load(open(os.path.join(d, "result.json")))["args"]
    return args, {json.loads(l)["step"]: json.loads(l)["val_es"] for l in open(os.path.join(d, "log.jsonl"))}


if __name__ == "__main__":
    main(int(sys.argv[1]))
