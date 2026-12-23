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
    ax.text(sig[0], 100 * an["test_acc"] + 0.12, "no launch error", fontsize=7.5, color=INK2, va="bottom")
    field = load("nc_mnist_h64_field")
    if field is not None:      # reference: the same probes, not moving at all
        ax.axhline(100 * field["test_acc"], color=INK2, linewidth=0.8, linestyle=(0, (1, 2)))
        ax.text(sig[0], 100 * field["test_acc"] + 0.15, "probes held still (field read-out)",
                fontsize=7.5, color=INK2, va="bottom")
    ax.set_xscale("log")
    ax.set_ylim(top=100 * an["test_acc"] + 0.8)
    ax.set_xlabel("launch position error, standard deviation (pixels)")
    ax.set_ylabel("MNIST test accuracy (%)")
    ax.set_title("How precisely must the probes be launched?", loc="left", fontsize=10, color=INK)
    save(fig, "level0_launch_precision.png")


def fig_level0_orbits():
    """The same trained probes falling through two different digits (top and side views)."""
    print("fig_level0_orbits")
    if not (RES / "nc_mnist_h64_free" / "model.pt").exists():
        print("  missing input: nc_mnist_h64_free/model.pt")
        return
    import sys
    import torch
    sys.path.insert(0, str(ROOT / "experiments"))
    sys.path.insert(0, str(ROOT))
    from plot_newtonian import load_model
    from orrery.data import load_mnist
    model, cfg = load_model("nc_mnist_h64_free")
    _, _, xte, yte = load_mnist("mnist")
    first = {c: int(np.flatnonzero(yte == c)[0]) for c in (1, 0)}     # first test image of each class
    x = torch.tensor(xte[[first[1], first[0]]], dtype=torch.float32) / 255.0
    with torch.no_grad():
        _, _, traj = model.simulate(x, trajectory=True)              # (steps + 1, B, H, 3)
        probs = model(x).softmax(-1)
    traj = traj.numpy()
    half = cfg["side"] / 2
    lim = (-half - 5, half + 5)
    fig, axes = plt.subplots(2, 2, figsize=(7.0, 6.0), gridspec_kw={"height_ratios": [1, 0.5]})
    axes[1, 1].sharey(axes[1, 0])
    for k, c in enumerate((1, 0)):
        ax = axes[0, k]
        ax.imshow(x[k].numpy(), cmap="Greys", extent=(-half, half, -half, half), alpha=0.55,
                  vmin=0, vmax=1.4)
        for h in range(model.n_probes):
            ax.plot(traj[:, k, h, 0], traj[:, k, h, 1], lw=0.9, color=SERIES[0], alpha=0.75)
        ax.plot(traj[0, k, :, 0], traj[0, k, :, 1], "o", ms=3.5, mfc="white", mec=INK2, mew=0.8,
                label="launch (trained, same for every image)")
        ax.plot(traj[-1, k, :, 0], traj[-1, k, :, 1], "o", ms=3.5, color=SERIES[0], mec="white",
                mew=0.5, label="landing, after 30 steps")
        ax.set_xlim(*lim)
        ax.set_ylim(*lim)
        ax.set_aspect("equal")
        ax.grid(False)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        pred = int(probs[k].argmax())
        ax.set_title(f"first test image of a {c}: read as {pred} (p = {probs[k, pred]:.3f})",
                     loc="left", fontsize=9, color=INK)
        ax2 = axes[1, k]
        ax2.axhline(0, color=INK, lw=2.5)
        for h in range(model.n_probes):
            ax2.plot(traj[:, k, h, 0], traj[:, k, h, 2], lw=0.9, color=SERIES[0], alpha=0.75)
        ax2.plot(traj[-1, k, :, 0], traj[-1, k, :, 2], "o", ms=3, color=SERIES[0], mec="white", mew=0.5)
        ax2.set_xlim(*lim)
        ax2.grid(False)
        ax2.set_xlabel("x (pixels)")
        if k == 0:
            ax2.set_ylabel("height z (pixels)")
    axes[0, 0].legend(loc="lower left", bbox_to_anchor=(0.0, -0.02), fontsize=7.5, handletextpad=0.3)
    fig.tight_layout()
    save(fig, "level0_orbits.png")


def spread_labels(ys, min_gap):
    """Label positions near ys (same order) with at least min_gap between neighbours."""
    order = np.argsort(ys)
    out = np.array(ys, dtype=float)
    for a, b in zip(order[:-1], order[1:]):
        if out[b] - out[a] < min_gap:
            out[b] = out[a] + min_gap
    shift = (np.mean(out) - np.mean(ys))          # keep the labels centred on the lines
    return out - shift


def fig_moons_classifier(name="nc_mnist_h64_moons", digits=(3, 7), require_final=True):
    """The fully physical classifier: probes and ten moons fall through a digit; the class is
    the moon that ends highest. Left: top view of the paths. Right: the moons' heights."""
    print("fig_moons_classifier")
    if require_final and not (RES / name / "final.json").exists():
        print(f"  missing input: {name}/final.json")
        return
    import sys
    import torch
    sys.path.insert(0, str(ROOT / "experiments"))
    sys.path.insert(0, str(ROOT))
    from plot_newtonian import load_model
    from orrery.data import load_mnist
    model, cfg = load_model(name)
    _, _, xte, yte = load_mnist("mnist")
    first = [int(np.flatnonzero(yte == c)[0]) for c in digits]
    x = torch.tensor(xte[first], dtype=torch.float32) / 255.0
    with torch.no_grad():
        _, _, traj = model.simulate(x, trajectory=True)              # (steps + 1, B, bodies, 3)
        probs = model(x).softmax(-1)
    traj = traj.numpy()
    H = model.n_probes
    t = np.arange(traj.shape[0]) * cfg["dt"]
    half = cfg["side"] / 2
    lim = (-half - 6, half + 6)
    fig, axes = plt.subplots(len(digits), 2, figsize=(7.4, 3.5 * len(digits)),
                             gridspec_kw={"width_ratios": [1, 1.2]})
    for k, c in enumerate(digits):
        pred = int(probs[k].argmax())
        ax = axes[k, 0]
        ax.imshow(x[k].numpy(), cmap="Greys", extent=(-half, half, -half, half), alpha=0.55,
                  vmin=0, vmax=1.4)
        for h in range(H):
            ax.plot(traj[:, k, h, 0], traj[:, k, h, 1], lw=0.7, color=SERIES[0], alpha=0.35)
        for j in range(10):
            win = j == pred
            ax.plot(traj[:, k, H + j, 0], traj[:, k, H + j, 1], lw=2.0 if win else 1.1,
                    color=SERIES[1] if win else INK2, zorder=3 if win else 2)
            ax.plot(*traj[-1, k, H + j, :2], "o", ms=4.5 if win else 3.5,
                    color=SERIES[1] if win else INK2, mec="white", mew=0.6, zorder=4)
        ax.set_xlim(*lim)
        ax.set_ylim(*lim)
        ax.set_aspect("equal")
        ax.grid(False)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(f"first test image of a {c}, seen from above", loc="left", fontsize=9, color=INK)
        ax2 = axes[k, 1]
        z_end = traj[-1, k, H:, 2]
        span = traj[:, k, H:, 2].max() - traj[:, k, H:, 2].min()
        lab = spread_labels(z_end, 0.075 * span)        # about one label height at this size
        for j in range(10):
            win = j == pred
            ax2.plot(t, traj[:, k, H + j, 2], lw=2.2 if win else 1.2,
                     color=SERIES[1] if win else "#b4b4b4", zorder=3 if win else 2)
            ax2.text(t[-1] + 0.06, lab[j], str(j), va="center", fontsize=8.5,
                     color=INK if win else INK2, fontweight="bold" if win else "normal")
        ax2.set_xlim(t[0], t[-1] + 0.3)
        ax2.set_xlabel("time")
        ax2.set_ylabel("moon height z")
        ax2.set_title(f"highest moon at the end: {pred} (probability {probs[k, pred]:.2f})",
                      loc="left", fontsize=9, color=INK)
    fig.tight_layout()
    save(fig, "moons_classifier.png")


def fig_level0_flight_time():
    """Accuracy against flight time, two ways: (a) a fresh linear read-out fitted to the trained
    T = 3 model's probe states at time t (probe_over_time.json); (b) separate models trained for
    flight time T (T = 0 is the field read-out: the probes do not move)."""
    print("fig_level0_flight_time")
    pot = load("nc_mnist_h64_free", "probe_over_time.json")
    base = load("baselines_pixels_mnist")
    if not need(("nc_mnist_h64_free/probe_over_time.json", pot), ("baselines_pixels_mnist", base)):
        return
    runs = [(0, "nc_mnist_h64_field"), (1, "nc_mnist_h64_T1"), (2, "nc_mnist_h64_T2"), (3, "nc_mnist_h64_free")]
    trained = [(T, load(n)) for T, n in runs]
    trained = [(T, 100 * r["test_acc"]) for T, r in trained if r is not None]
    fig, ax = plt.subplots(figsize=(5.6, 3.5))
    for key, label in (("logreg", "logistic regression on pixels"), ("mlp_100", "784-100-10 network")):
        acc = 100 * base[key]["test_acc"]
        ax.hlines(acc, -0.15, 3.12, color=INK2, linewidth=0.8, linestyle=(0, (3, 3)))
        ax.text(3.18, acc, label, fontsize=7.5, color=INK2, va="center")
    t = [r["t"] for r in pot["rows"]][1:]           # t = 0 is chance (11%): off the scale
    a = [100 * r["test_acc"] for r in pot["rows"]][1:]
    ax.plot(t, a, color=SERIES[0], marker="o", markersize=6, mec="white", mew=1,
            label="one trained system (T = 3), read out at time t")
    if trained:
        T, acc = zip(*trained)
        ax.plot(T, acc, color=SERIES[1], marker="s", markersize=6, mec="white", mew=1,
                linestyle="-" if len(trained) >= 3 else "none",   # no line through missing runs
                label="separate systems trained for flight time T")
    ax.set_xlim(-0.15, 4.6)
    ax.set_xticks([0, 0.5, 1, 1.5, 2, 2.5, 3])
    ax.set_xlabel("flight time (time units; 10 leapfrog steps each)")
    ax.set_ylabel("MNIST test accuracy (%)")
    ax.legend(loc="upper left", fontsize=7.5)
    ax.set_ylim(top=98.2)
    ax.set_title("Reading the digit takes time", loc="left", fontsize=10, color=INK)
    save(fig, "level0_flight_time.png")


# ---------------------------------------------------------------- language models
LM_RUNS = [("lm_softmax", "softmax attention"), ("lm_grav_rv", "gravity, restricted + values"),
           ("lm_grav_nbody", "gravity, N-body"), ("lm_grav_restr", "gravity, restricted"),
           ("lm_hamiltonian", "Hamiltonian (Level 1)"), ("lm_grav_rv_norm", "gravity, normalised"),
           ("lm_grav_rv_gauss", "gravity, Gauss law"),
           ("lm_newtonian", "Newtonian (Level 0; 64-character windows)")]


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


# Positions are binned by history h = position + 1, in bins that double in width.
HISTORY_BINS = [(1, 1), (2, 2), (3, 3), (4, 4), (5, 8), (9, 16), (17, 32), (33, 64), (65, 128)]


def binned_history(loss_by_position):
    """Mean loss in each history bin that fits in the window; x at the bin's geometric centre."""
    xs, ys = [], []
    for a, b in HISTORY_BINS:
        if b <= len(loss_by_position):
            xs.append(np.sqrt(a * b))
            ys.append(float(np.mean(loss_by_position[a - 1:b])))
    return xs, ys


def fig_lm_history():
    """Validation loss against the number of characters the prediction can condition on,
    for every language model with a loss_by_position.json, and the n-gram count models."""
    print("fig_lm_history")
    ng = load("baselines_ngram_shakespeare")
    runs = [(k, label, load(n, "loss_by_position.json")) for k, (n, label) in enumerate(LM_RUNS)]
    runs = [(k, label, r) for k, label, r in runs if r]
    if not need(("loss_by_position.json files", runs or None), ("baselines_ngram_shakespeare", ng)):
        return
    fig, ax = plt.subplots(figsize=(6.2, 4.3))
    k_level0 = next(k for k, (n, _) in enumerate(LM_RUNS) if n == "lm_newtonian")
    for k, label, r in runs:
        xs, ys = binned_history(r["loss_by_position"])
        ax.plot(xs, ys, color=SERIES[k], marker="o", markersize=3.5,
                label=label.replace("; 64-character windows", ""))
    t0 = load("lm_newtonian_T0", "loss_by_position.json")
    if t0:
        xs, ys = binned_history(t0["loss_by_position"])
        ax.plot(xs, ys, color=SERIES[k_level0], linestyle=(0, (4, 2)), marker="o", markersize=3.5,
                markerfacecolor="white", label="Newtonian (Level 0), bodies held still")
    hist = [n - 1 for n in range(2, 7)]
    ax.plot(hist, [ng[f"{n}-gram"]["val_loss"] for n in range(2, 7)], color=INK2, linewidth=1.2,
            linestyle=(0, (3, 2)), marker="s", markersize=3.5, label="n-gram counts (history n - 1)")
    ax.set_xscale("log", base=2)
    ax.set_xticks([1, 2, 4, 8, 16, 32, 64, 128])
    ax.set_xticklabels(["1", "2", "4", "8", "16", "32", "64", "128"])
    ax.set_xlabel("characters of history (position in the window + 1)")
    ax.set_ylabel("validation loss (nats per character)")
    ax.legend(fontsize=7.5, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, borderaxespad=0.2)
    ax.set_title("How much of the past each model uses", loc="left", fontsize=10, color=INK, pad=56)
    save(fig, "lm_history.png")


# ---------------------------------------------------------------- generators
FLOW_RUNS = [("flow_mnist_softmax", "softmax attention"), ("flow_mnist_grav_rv", "gravity (Level 2)"),
             ("flow_mnist_hamiltonian", "Hamiltonian (Level 1)"), ("flow_mnist_newtonian", "Newtonian (Level 0)")]


def fig_generator_process(digit=3, seed=0, steps=20):
    """How the star generator draws a digit: the image x_t (top) and the photograph of the stars
    that fell through it (bottom), at six moments of the flow. Same sampler as train_flow.py."""
    print("fig_generator_process")
    name = next((n for n in ("flow_mnist_newtonian", "pilot_flow_stars") if (RES / n / "final.json").exists()), None)
    if name is None:
        print("  missing input: flow_mnist_newtonian or pilot_flow_stars")
        return
    import sys
    import torch
    sys.path.insert(0, str(ROOT / "experiments"))
    sys.path.insert(0, str(ROOT))
    from export_flow import load_flow
    model, cfg = load_flow(name)
    w = cfg["cfg"]
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(1, 1, 28, 28, generator=g)
    yc, yn = torch.tensor([digit]), torch.tensor([10])
    show = [0, 4, 8, 12, 16, 19]
    frames = []
    with torch.no_grad():
        for k in range(steps):
            t = torch.full((1,), k / steps)
            q, _ = model.simulate(x, t, yc)
            photo_c = model.photograph(q)
            photo_u = model(x, t, yn)
            v = ((photo_u - x) + w * (photo_c - photo_u)) / (1 - t)[:, None, None, None]
            if k in show:
                frames.append((k / steps, x[0, 0].clone(), photo_c[0, 0], q[0]))
            x = x + v / steps
    final = x.clamp(-1, 1)[0, 0]
    half = 14
    fig, axes = plt.subplots(2, len(show) + 1, figsize=(1.45 * (len(show) + 1), 3.3))
    for j, (t, xt, ph, q) in enumerate(frames):
        axes[0, j].imshow(xt.clamp(-1, 1).numpy(), cmap="Greys", vmin=-1, vmax=1, extent=(-half, half, -half, half))
        axes[0, j].set_title(f"t = {t:.2f}", fontsize=8, color=INK)
        axes[1, j].imshow(ph.numpy(), cmap="Greys", vmin=-1, vmax=1.6, extent=(-half, half, -half, half))
        axes[1, j].plot(q[:, 0].numpy(), q[:, 1].numpy(), "o", ms=1.6, color=SERIES[0])
    axes[0, -1].imshow(final.numpy(), cmap="Greys", vmin=-1, vmax=1, extent=(-half, half, -half, half))
    axes[0, -1].set_title("result", fontsize=8, color=INK)
    axes[1, -1].axis("off")
    for ax in axes.flat:
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        ax.set_xlim(-half, half)
        ax.set_ylim(-half, half)
        for sp in ax.spines.values():
            sp.set_visible(False)
    axes[0, 0].set_ylabel("image", fontsize=8, color=INK)
    axes[1, 0].set_ylabel("stars and\ntheir photograph", fontsize=8, color=INK)
    fig.suptitle(f"Drawing a {digit}: each step moves the image toward the photograph of stars that fell through it",
                 x=0.02, ha="left", fontsize=9, color=INK)
    fig.tight_layout()
    save(fig, "generator_process.png")
    print(f"  (model: {name})")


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


LM_EXCERPT_START = 1000        # characters into the validation text (fixed, for reproducibility)


def fig_lm_constellations(name="lm_newtonian", results=RES):
    """The Level 0 language model at work: the last 64 characters of a validation excerpt as
    bodies at the end of their flight (seen from above), the newest constellation's paths,
    and the model's top next-character probabilities."""
    print("fig_lm_constellations")
    if not (results / name / "model.pt").exists():
        print(f"  missing input: {name}/model.pt")
        return
    import sys
    import torch
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "experiments"))
    from export_lm import load_lm
    from orrery import gravity as gr
    from orrery.data import load_shakespeare
    model, cfg, chars = load_lm(name, results)
    stoi = {c: i for i, c in enumerate(chars)}
    text = load_shakespeare()
    val = text[int(0.9 * len(text)):]
    excerpt = val[LM_EXCERPT_START:LM_EXCERPT_START + model.ctx_len]
    idx = torch.tensor([[stoi[c] for c in excerpt]])
    N, K = idx.shape[1], model.K
    P, U = model.P[:N], model.U[:N]
    with torch.no_grad():
        q = (model.Q[idx] + P[None, :, None, :]).reshape(1, N * K, 3)
        v = (model.V[idx] + U[None, :, None, :]).reshape(1, N * K, 3)
        m = model.log_M.exp()[idx].reshape(1, N * K)
        mask = model.mask[: N * K, : N * K]
        q1, v1, snaps = gr.leapfrog(q, v, lambda x: gr.cross_accel(x, x, m, 1.0, model.eps, mask),
                                    model.dt, model.n_steps, trajectory=True)
        p_next = model(idx)[0, -1].softmax(-1)
    snaps = snaps[:, 0].numpy()                       # (n_steps + 1, N*K, 3)
    fig = plt.figure(figsize=(7.2, 2.0))
    ax = fig.add_axes([0.0, 0.02, 0.80, 0.82])
    px = P[:, 0].detach().numpy()
    ax.scatter(snaps[-1, :-K, 0], snaps[-1, :-K, 1], s=3, color=INK2, linewidths=0)
    for k in range(K):
        path = snaps[:, (N - 1) * K + k]
        ax.plot(path[:, 0], path[:, 1], color=SERIES[0], linewidth=1.0)
        ax.scatter(path[-1, 0], path[-1, 1], s=12, color=SERIES[0], zorder=3)
    show = lambda c: {"\n": "\u21b5", " ": "\u2423"}.get(c, c)
    ytxt = snaps[:, :, 1].min() - 1.0
    for i, c in enumerate(excerpt):
        ax.text(px[i], ytxt, show(c), ha="center", va="top", fontsize=6.5, family="monospace",
                color=SERIES[0] if i == N - 1 else INK)
    ax.set_xlim(px.min() - 2, px.max() + 2)
    ax.set_ylim(ytxt - 2.0, snaps[:, :, 1].max() + 0.6)
    ax.set_aspect("equal", adjustable="datalim")
    ax.axis("off")
    fig.text(0.01, 0.95, "The last 64 characters as bodies at the end of their flight, seen from above; "
             "the newest character's constellation and its paths in blue", fontsize=8.5, color=INK, va="top")
    bx = fig.add_axes([0.86, 0.10, 0.12, 0.62])
    top = p_next.topk(5)
    labels = [show(chars[i]) for i in top.indices.tolist()]
    bx.barh(range(5)[::-1], top.values.numpy(), color=[SERIES[0]] + [INK2] * 4, height=0.6)
    bx.set_yticks(range(5)[::-1]), bx.set_yticklabels(labels, family="monospace", fontsize=8)
    bx.set_xlim(0, 1), bx.set_xticks([0, 0.5, 1])
    bx.tick_params(axis="x", labelsize=7)
    bx.grid(axis="y", visible=False)
    bx.set_title("next character", loc="left", fontsize=8.5, color=INK)
    save(fig, "lm_constellations.png")
    print(f"  excerpt ends with {excerpt[-20:]!r}; most likely next: {labels[0]!r} ({top.values[0]:.2f})")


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
    for f in (fig_level0_orbits, fig_moons_classifier, fig_level0_flight_time, fig_level0_scaling, fig_level0_curves, fig_level0_dynamics, fig_lm_curves,
              fig_lm_history, fig_generator_process, fig_generators, fig_lm_constellations, fig_engineering):
        f()
