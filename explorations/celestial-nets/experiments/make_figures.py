"""All report figures, built from the JSON and NPY files in results/. Figures whose inputs
are missing are skipped with a printed message (the script runs on partial results).

  python experiments/make_figures.py            -> docs/figures/*.png

Style: light background, fixed categorical colour order (validated palette from the
dataviz reference), 2 px lines, recessive axes, direct labels where there are few series.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
OUT = ROOT / "docs" / "figures"

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 2,
    "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def load(name, file="final.json"):
    p = RES / name / file
    return json.loads(p.read_text()) if p.exists() else None


def jsonl(name, file="log.jsonl"):
    p = RES / name / file
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else None


def need(*items):
    """Return True if every named input exists; otherwise print what is missing."""
    missing = [i for i in items if i[1] is None]
    for name, _ in missing:
        print(f"  missing input: {name}")
    return not missing


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name)
    plt.close(fig)
    print(f"  wrote docs/figures/{name}")


# ---------------------------------------------------------------- Level 0 classifier
def fig_level0_scaling():
    print("fig_level0_scaling")
    runs = {H: load(f"nc_mnist_h{H}_free") for H in (16, 32, 64, 128)}
    runs = {H: r for H, r in runs.items() if r is not None}
    base = load("baselines_pixels_mnist")
    if not need(("Level 0 probe-count runs", runs or None), ("baselines_pixels_mnist", base)):
        return
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    H = sorted(runs)
    acc = [100 * runs[h]["test_acc"] for h in H]
    ax.plot(H, acc, color=SERIES[0], marker="o", markersize=6)
    for h, a in zip(H, acc):
        ax.annotate(f"{a:.1f}%", (h, a), textcoords="offset points", xytext=(0, 7), ha="center", color=INK, fontsize=8)
    refs = [("tiny CNN (2,202 params)", 100 * base["tiny_cnn"]["test_acc"]),
            ("logistic regression (7,850)", 100 * base["logreg"]["test_acc"]),
            ("MLP 784-5-10 (3,985)", 100 * base["mlp_5"]["test_acc"])]
    for extra, label in [("nc_mnist_h64_field", "64 probes, no motion"), ("nc_mnist_h64_reservoir", "64 untrained probes")]:
        r = load(extra)
        if r is not None:
            refs.append((label, 100 * r["test_acc"]))
    for label, a in refs:
        ax.axhline(a, color=INK2, linewidth=0.8, linestyle=(0, (3, 3)))
        ax.text(H[-1] * 1.12, a, f"{label}: {a:.1f}%", va="center", fontsize=7.5, color=INK2)
    ax.set_xscale("log", base=2)
    ax.set_xticks(H, [str(h) for h in H])
    ax.set_xlabel("number of probes (test particles)")
    ax.set_ylabel("MNIST test accuracy (%)")
    ax.set_title("Newtonian computer: accuracy against probe count", loc="left", fontsize=10, color=INK)
    save(fig, "level0_scaling.png")


def fig_level0_curves():
    print("fig_level0_curves")
    names = [("nc_mnist_h64_free", "test particles"), ("nc_mnist_h64_inter", "interacting probes"),
             ("nc_mnist_h64_moons", "moons read-out (fully physical)"), ("nc_mnist_h64_field", "no motion (control)")]
    logs = [(label, jsonl(n)) for n, label in names]
    logs = [(l, g) for l, g in logs if g]
    if not need(("Level 0 training logs", logs or None)):
        return
    fig, ax = plt.subplots(figsize=(5.2, 3.2))
    for k, (label, g) in enumerate(logs):
        pts = [(r["step"], 100 * r["val_acc"]) for r in g if "val_acc" in r]
        if pts:
            s, a = zip(*pts)
            ax.plot(s, a, color=SERIES[k], label=label)
    ax.set_xlabel("training step (batch 128)")
    ax.set_ylabel("validation accuracy (%)")
    ax.legend(fontsize=8)
    ax.set_title("Level 0 training curves (64 probes, MNIST)", loc="left", fontsize=10, color=INK)
    save(fig, "level0_curves.png")


def fig_level0_dynamics():
    print("fig_level0_dynamics")
    an = load("nc_mnist_h64_free", "analysis.json")
    if not need(("nc_mnist_h64_free/analysis.json", an)):
        return
    fig, ax = plt.subplots(figsize=(4.6, 3.2))
    rows = an["launch_precision"]
    sig = [r["sigma"] for r in rows if r["sigma"] > 0]
    acc = [100 * r["acc_mean"] for r in rows if r["sigma"] > 0]
    ax.plot(sig, acc, color=SERIES[0], marker="o", markersize=6)
    ax.axhline(100 * an["test_acc"], color=INK2, linewidth=0.8, linestyle=(0, (3, 3)))
    ax.text(sig[0], 100 * an["test_acc"] + 0.6, "no launch error", fontsize=8, color=INK2)
    ax.set_xscale("log")
    ax.set_xlabel("launch position error, standard deviation (pixels)")
    ax.set_ylabel("MNIST test accuracy (%)")
    ax.set_title("How precisely must the probes be launched?", loc="left", fontsize=10, color=INK)
    save(fig, "level0_launch_precision.png")


# ---------------------------------------------------------------- language models
LM_RUNS = [("lm_softmax", "softmax attention"), ("lm_grav_rv", "gravity, restricted + values"),
           ("lm_grav_nbody", "gravity, N-body"), ("lm_grav_restr", "gravity, restricted"),
           ("lm_hamiltonian", "Hamiltonian (Level 1)"), ("lm_grav_rv_norm", "gravity, normalised"),
           ("lm_newtonian", "Newtonian (Level 0)")]


def fig_lm_curves():
    print("fig_lm_curves")
    logs = [(label, jsonl(n)) for n, label in LM_RUNS]
    logs = [(k, l, g) for k, (l, g) in enumerate(logs) if g]
    ng = load("baselines_ngram_shakespeare")
    if not need(("LM logs", logs or None), ("baselines_ngram_shakespeare", ng)):
        return
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    for k, label, g in logs:
        pts = [(r["step"], r["val_loss"]) for r in g if "val_loss" in r]
        if pts:
            s, v = zip(*pts)
            ax.plot(s, v, color=SERIES[k], label=f"{label}: {v[-1]:.3f}")
    best = min(ng.values(), key=lambda r: r["val_loss"])
    for n in ("3-gram", "5-gram"):
        v = ng[n]["val_loss"]
        ax.axhline(v, color=INK2, linewidth=0.8, linestyle=(0, (3, 3)))
        ax.text(ax.get_xlim()[1], v, f" {n} {v:.3f}", va="center", fontsize=7.5, color=INK2)
    ax.set_ylim(1.35, 2.6)
    ax.set_xlabel("training step (32 sequences of 128 characters)")
    ax.set_ylabel("validation loss (nats per character)")
    ax.legend(fontsize=7.5, loc="upper right")
    ax.set_title("Character-level language models on TinyShakespeare", loc="left", fontsize=10, color=INK)
    save(fig, "lm_curves.png")


# ---------------------------------------------------------------- generators
FLOW_RUNS = [("flow_mnist_softmax", "softmax attention"), ("flow_mnist_grav_rv", "gravity (Level 2)"),
             ("flow_mnist_hamiltonian", "Hamiltonian (Level 1)"), ("flow_mnist_newtonian", "Newtonian (Level 0)")]


def fig_generators():
    print("fig_generators")
    runs = [(n, label, RES / n / "samples_grid.npy", load(n)) for n, label in FLOW_RUNS]
    runs = [r for r in runs if r[2].exists() and r[3] is not None]
    if not need(("generator sample grids", runs or None)):
        return
    fig, axes = plt.subplots(1, len(runs), figsize=(2.6 * len(runs), 3.0))
    axes = np.atleast_1d(axes)
    for ax, (n, label, path, fin) in zip(axes, runs):
        x = np.load(path)[:, 0]                                 # (100, 28, 28), rows = classes 0..9 repeated
        grid = x.reshape(10, 10, 28, 28).transpose(1, 2, 0, 3).reshape(280, 280)   # column = class
        ax.imshow(grid, cmap="gray_r", vmin=-1, vmax=1)
        ax.set_xticks([]), ax.set_yticks([]), ax.grid(False)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(f"{label}\nclass acc {100 * fin['cond_class_acc']:.1f}%, CNN-FD {fin['cnn_fd']:.1f}",
                     fontsize=8, color=INK)
    save(fig, "generator_samples.png")


# ---------------------------------------------------------------- engineering
def fig_engineering():
    print("fig_engineering")
    rev, pm = load("bench_reversible"), load("bench_pm")
    if rev is not None:
        fig, ax = plt.subplots(figsize=(4.6, 3.2))
        for k, (flag, label) in enumerate([(False, "ordinary backprop"), (True, "time-reversal backprop")]):
            rows = sorted([r for r in rev if r["reversible"] == flag], key=lambda r: r["depth"])
            ax.plot([r["depth"] for r in rows], [r["peak_mb"] for r in rows], color=SERIES[k], marker="o",
                    markersize=6, label=label)
        ax.set_xscale("log", base=2)
        ax.set_xlabel("number of layers (Hamiltonian LM)")
        ax.set_ylabel("peak memory of one training step (MB)")
        ax.legend(fontsize=8)
        ax.set_title("Memory: ordinary vs time-reversal backpropagation", loc="left", fontsize=10, color=INK)
        save(fig, "reversible_memory.png")
    else:
        print("  missing input: bench_reversible")
    if pm is not None:
        fig, ax = plt.subplots(figsize=(4.6, 3.2))
        for k, (key, label) in enumerate([("direct_s", "direct sum, O(N^2)"), ("pm32_s", "particle mesh, 32^3 grid"),
                                          ("pm64_s", "particle mesh, 64^3 grid")]):
            rows = [r for r in pm if r[key] is not None]
            ax.plot([r["N"] for r in rows], [r[key] for r in rows], color=SERIES[k], marker="o", markersize=6, label=label)
        ax.set_xscale("log"), ax.set_yscale("log")
        ax.set_xlabel("number of bodies")
        ax.set_ylabel("time for all forces (s)")
        ax.legend(fontsize=8)
        ax.set_title("Cost of gravity: direct sum vs particle mesh", loc="left", fontsize=10, color=INK)
        save(fig, "pm_scaling.png")
    else:
        print("  missing input: bench_pm")


if __name__ == "__main__":
    for f in (fig_level0_scaling, fig_level0_curves, fig_level0_dynamics, fig_lm_curves, fig_generators,
              fig_engineering):
        f()
