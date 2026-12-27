"""Figures for the report, from the run logs. Writes docs/fig/*.pdf (and .png).

usage: plots.py [curves] [train_curves] [grid] [tasks] [brain] [distance] [latest] [latest_quality] [ablation_fly_2000]
       (default: the first eight)
"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "docs/fig"
os.makedirs(OUT, exist_ok=True)
# categorical slots 1-4 of the validated reference palette (light), in fixed order
RUNS = [("fly", "fly wiring", "#257de0"), ("degree", "degree-preserving shuffle", "#f47230"),
        ("frozen", "fly wiring, readout only", "#00b894"), ("gru", "GRU", "#f2a600"),
        ("layered", "layered shuffle", "#ee7fac")]           # labels as in the report's tables
INK, MUTE, GRID = "#191919", "#666666", "#e7e7e7"
MATCHED_CHARS = 2000 * 80 * 32 / 1e6          # step 2,000 x characters per step (80 per stream, 32 streams), millions
DOMAINS = [("story", "stories"), ("math", "sums"), ("code", "Python code"), ("logic", "logic puzzles")]
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": MUTE, "xtick.color": MUTE,
                     "ytick.color": MUTE, "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans"})


def jl(path):
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(f"{OUT}/{name}.{ext}", bbox_inches="tight", dpi=200)
    plt.close(fig)
    print("wrote", name)


def curves():
    """Held-out bits per character against characters seen, one panel per domain. The y axes are zoomed to
    the curves (they do not start at 0); the letter-frequency baseline is in the matched table, not here."""
    fig, axs = plt.subplots(1, 4, figsize=(10, 2.6))
    for ax, (d, title) in zip(axs, DOMAINS):
        for run, label, c in RUNS:
            r = [x for x in jl(f"runs/{run}/eval.jsonl") if x["step"] > 0]
            if not r:
                continue
            ax.plot([e["chars"] / 1e6 for e in r], [e["bits"][d] for e in r], color=c, lw=2, label=label)
        ax.axvline(MATCHED_CHARS, color="#c2c2c2", lw=0.8, zorder=0)      # where the matched comparison is made
        ax.set_title(title, color=INK, fontsize=10, loc="left")
        ax.set_xlabel("million characters trained")
        ax.grid(axis="y", color=GRID, lw=0.6)
    axs[0].set_ylabel("bits per character (held out)")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=len(h), frameon=False, bbox_to_anchor=(0.5, 1.08))
    save(fig, "curves")


def before_resume(rows):
    """The logged steps up to the first resume. A resumed run repeats steps it had already logged
    (it restarts from its last checkpoint) and reads a differently seeded stream from then on."""
    out, last = [], -1
    for x in rows:
        if x["step"] <= last:
            break
        out.append(x)
        last = x["step"]
    return out


def train_curves(window=5):
    """Training bits per character on the same batches: every network reads the same stream (same seed),
    so the numbers are paired across networks. In the first 2,000 steps no training story repeats (each
    of the 32 streams reads its own share of the stories in order), so for stories these are also
    out-of-sample; generated problems can repeat. Mean over `window` logged steps (10 steps apart), per
    kind of text. A resume now replays the same stream (train.py) and moves stale log lines aside;
before_resume still cuts a log at any step that goes backwards, which only an older resume left."""
    fig, axs = plt.subplots(1, 4, figsize=(10, 2.6))
    for ax, (d, title) in zip(axs, DOMAINS):
        for run, label, c in RUNS:
            r = [x for x in before_resume(jl(f"runs/{run}/log.jsonl")) if "sec" in x and d in x and x["step"] <= 2000]
            if len(r) < window:
                continue
            y = np.convolve([x[d] for x in r], np.ones(window) / window, mode="valid")
            ax.plot([x["step"] for x in r][window - 1:], y, color=c, lw=1.5, label=label)
        ax.set_title(title, color=INK, fontsize=10, loc="left")
        ax.set_xlabel("training step")
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_ylim(top=min(ax.get_ylim()[1], 5.5))
    axs[0].set_ylabel("bits per character\n(training batches)")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=len(h), frameon=False, bbox_to_anchor=(0.5, 1.08))
    save(fig, "train_curves")


def grid():
    """The first experiment: frozen reservoir, linear readout, King James text."""
    rows = jl("results/grid.jsonl")         # copy of ./results.jsonl, the grid's live output (as in report_numbers.py)
    keys = [("fly", "fly\nwiring"), ("degree", "partners\nshuffled"), ("counts", "strengths\nshuffled"), ("random", "random\ngraph")]
    colors = ["#257de0", "#9a9a9a", "#9a9a9a", "#9a9a9a"]              # the fly highlighted; controls named on the axis
    fig, axs = plt.subplots(1, 2, figsize=(8.5, 2.8), sharey=True)
    for ax, leak in zip(axs, (0.5, 0.8)):
        for j, (ro, hatch, lab) in enumerate([("descending", None, "readout: 1,303 descending neurons"),
                                              ("wide", "////", "readout: 4,000 random neurons")]):
            vals = []
            for w, _ in keys:
                v = [r["val"] for r in rows if r["wiring"] == w and r["readout"] == ro and r["gain"] == 3.0 and r["leak"] == leak]
                vals.append(v[-1] if v else np.nan)
            xs = np.arange(len(keys)) + (j - 0.5) * 0.38
            ax.bar(xs, vals, width=0.36, color=colors, hatch=hatch,
                   edgecolor="white", lw=0.6, label=lab)
            for x, v in zip(xs, vals):
                if np.isfinite(v):
                    ax.text(x, v + 0.03, f"{v:.2f}", ha="center", fontsize=7, color=INK)
        ax.set_xticks(range(len(keys)), [k[1] for k in keys])
        ax.set_title(f"leak {leak}", color=INK, fontsize=10, loc="left")
        for k, (w, _) in enumerate(keys):
            if not any(r["wiring"] == w and r["gain"] == 3.0 and r["leak"] == leak for r in rows):
                ax.text(k, 0.15, "not run", ha="center", fontsize=7.5, color=MUTE)
        ax.set_ylim(0, 3.5)
        ax.grid(axis="y", color=GRID, lw=0.6)
    axs[0].set_ylabel("bits per letter (validation)")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.1))
    save(fig, "grid")


def task_bars(step):
    """Exact answers at a matched step, per model."""
    items = [("math", "sums"), ("logic", "logic puzzles"), ("code_runs", "code that runs"), ("code_correct", "code that is correct")]
    fig, ax = plt.subplots(figsize=(8, 2.6))
    for j, (run, label, c) in enumerate(RUNS):
        r = [x for x in jl(f"runs/{run}/eval.jsonl") if x["step"] == step and "math" in x]
        if not r:
            continue
        v = [100 * r[-1][k] for k, _ in items]
        w = 0.8 / len(RUNS)
        xs = np.arange(len(items)) + (j - (len(RUNS) - 1) / 2) * w
        ax.bar(xs, v, width=0.9 * w, color=c, edgecolor="white", lw=0.6, label=label)
        for x, y in zip(xs, v):
            ax.text(x, y + 1, f"{y:.0f}", ha="center", fontsize=7, color=INK)
    ax.set_xticks(range(len(items)), [i[1] for i in items])
    ax.set_ylabel(f"% of held-out problems\n(step {step:,})")
    ax.set_ylim(0, 105)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.legend(frameon=False, ncol=len(RUNS), loc="upper center", bbox_to_anchor=(0.5, 1.18))
    save(fig, f"tasks_{step}")


def distance():
    """Descending neurons within k synapses of an olfactory receptor neuron, real and shuffled graphs."""
    A = "results/analysis"
    fly, deg, lay = (json.load(open(f"{A}/graph_{w}_s0.json")) for w in ("fly", "degree", "layered"))
    assert [h["descending"] for h in fly["hops"]] == [h["descending"] for h in lay["hops"]], "layered must keep distances"
    fig, ax = plt.subplots(figsize=(4.6, 2.8))
    for g, label, c, at, va in [(fly, "fly wiring, and the shuffle\nthat keeps distances (identical)", "#257de0", (3.2, 700), "top"),
                                (deg, "degree-preserving shuffle", "#f47230", (3.0, 1290), "bottom")]:
        k = [0] + [h["within"] for h in g["hops"]]
        n = [0] + [h["descending"] for h in g["hops"]]
        ax.plot(k, n, color=c, lw=2, marker="o", ms=4)
        ax.text(*at, label, fontsize=7.5, color=INK, va=va)
    ax.axvspan(-0.2, 2.2, color="#f3f3f3", zorder=0)
    ax.text(0.05, 1150, "reached while one\ncharacter is held\n(three ticks)", fontsize=7.5, color=MUTE, va="top")
    ax.set_xlim(-0.2, 6.2)
    ax.set_ylim(0, 1400)
    ax.set_xlabel("synapses from the nearest olfactory receptor neuron")
    ax.set_ylabel("descending neurons reached\n(of 1,303)")
    ax.grid(axis="y", color=GRID, lw=0.6)
    save(fig, "distance")


def latest(step=2000):
    """Extra bits on the next prediction when one earlier character is replaced (analysis.py latest),
    against how many characters ago it was read; one line per network that has the analysis."""
    have = [(w, label, c, json.load(open(f"results/analysis/latest_{w}_{step}.json")))
            for w, label, c in RUNS if os.path.exists(f"results/analysis/latest_{w}_{step}.json")]
    assert have, "no latest_* files"
    fig, ax = plt.subplots(figsize=(4.6, 2.8))
    for w, label, c, r in have:
        ax.fill_between(r["k"], r["lo"], r["hi"], color=c, alpha=0.15, lw=0)
        ax.plot(r["k"], r["cost_bits"], color=c, lw=2, marker="o", ms=4, label=label)
    ax.set_xlabel("characters since the replaced one was read (0: the readout right after it)")
    ax.set_ylabel("extra bits on the next\ncharacter")
    ax.set_xticks(have[0][3]["k"])
    ax.set_ylim(bottom=min(0, min(min(r["lo"]) for *_, r in have)))
    ax.axhline(0, color="#c2c2c2", lw=0.8, zorder=0)
    ax.grid(axis="y", color=GRID, lw=0.6)
    if len(have) > 1:
        ax.legend(frameon=False, fontsize=7.5)
    save(fig, "latest")


# every latest-character profile measured: (run directory, step, network key in RUNS, label)
LATEST_PROFILES = [("fly", 2000, "fly", "fly, 2,000"), ("fly_s1", 500, "fly", "fly, 500"),
                   ("degree", 2000, "degree", "degree, 2,000"), ("degree_s1", 500, "degree", "degree, 500"),
                   ("layered", 2000, "layered", "layered, 2,000")]


def latest_quality():
    """The cost of a wrong latest character (readout 0) and its share of the summed cost, against
    held-out story bits, for every profile measured: filled markers run 1 at step 2,000, open
    markers run 2 at step 500."""
    colour = {w: c for w, _, c in RUNS}
    pts = []
    for run, step, w, label in LATEST_PROFILES:
        la = json.load(open(f"results/analysis/latest_{run}_{step}.json"))
        ev = [e for e in jl(f"runs/{run}/eval.jsonl") if e["step"] == step]
        assert ev, f"no evaluation of {run} at step {step}"
        c = la["cost_bits"]
        pts.append((ev[-1]["bits"]["story"], c[0], c[0] / sum(c), w, step, label))
    # label offsets in points, per panel, chosen by eye so that labels do not collide
    offset = [{"layered, 2,000": (-8, -12, "right")}, {"degree, 2,000": (6, -11, "left")}]
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 2.9), gridspec_kw={"wspace": 0.42})
    for i, (ax, j, ylab) in enumerate([(axes[0], 1, "extra bits at readout 0"), (axes[1], 2, "share of the cost at readout 0")]):
        for p in pts:
            filled = p[4] == 2000
            ax.plot(p[0], p[j], "o", ms=8, color=colour[p[3]], mfc=colour[p[3]] if filled else "white", mew=2)
            dx, dy, ha = offset[i].get(p[5], (6, 4, "left"))
            ax.annotate(p[5], (p[0], p[j]), xytext=(dx, dy), textcoords="offset points", fontsize=7, color=INK, ha=ha)
        ax.set_xlabel("held-out bits per character, stories\n(lower is better)")
        ax.set_ylabel(ylab)
        ax.grid(color=GRID, lw=0.6)
        ax.set_xlim(2.15, 3.65)
    save(fig, "latest_quality")


def ablation(tag):
    """Increase in held-out bits per character when one group of neurons is silenced."""
    res = json.load(open(f"results/analysis/ablate_{tag}.json"))
    base = res.pop("none")
    doms = [d for d, _ in DOMAINS]
    names = sorted(res, key=lambda k: np.mean([res[k][d] - base[d] for d in doms]))
    fig, ax = plt.subplots(figsize=(7, 0.32 * len(names) + 0.8))
    y = np.arange(len(names))
    v = [np.mean([res[k][d] - base[d] for d in doms]) for k in names]
    ax.barh(y, v, color=["#9a9a9a" if k.startswith("random") else "#257de0" for k in names], height=0.6)
    for yy, vv in zip(y, v):
        ax.text(vv, yy, f" {vv:+.2f}", va="center", fontsize=7.5, color=INK)
    ax.set_yticks(y, [f"{k} ({res[k]['neurons']:,})" for k in names], fontsize=8)
    ax.set_xlabel("increase in bits per character when silenced (mean of the four kinds of text)")
    ax.axvline(0, color="#c2c2c2", lw=0.8)
    ax.grid(axis="x", color=GRID, lw=0.6)
    save(fig, f"ablation_{tag}")


def brain():
    """Neuron positions (frontal view) coloured by group, with inputs and outputs marked."""
    import pandas as pd
    P = np.load("results/positions.npz", allow_pickle=True)      # positions.py output, committed
    nr = pd.read_pickle("data/neurons.pkl")
    xy = P["xyz"][:, :2] / 1000                                   # micrometres
    have = P["count"] > 0                                         # 280 neurons have no synapse position
    sc = nr.super_class.fillna("")
    orn = ((nr["class"] == "olfactory") & (nr.flow == "afferent")).to_numpy()
    dn = (sc == "descending").to_numpy()
    print(f"brain: not drawn for want of a position: {int((~have).sum())} neurons, "
          f"{int((orn & ~have).sum())} inputs, {int((dn & ~have).sum())} outputs")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.scatter(xy[have, 0], xy[have, 1], s=0.05, c="#b0b0b0", lw=0, rasterized=True)
    for m, c, label in [(orn, "#257de0", f"inputs: {orn.sum():,} olfactory receptor neurons"),
                        (dn, "#ec4647", f"outputs: {dn.sum():,} descending neurons")]:
        ax.scatter(xy[m & have, 0], xy[m & have, 1], s=1.2, c=c, lw=0, rasterized=True, label=label)
    ax.invert_yaxis()
    ax.set_aspect("equal")
    ax.axis("off")
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.12), ncol=2, markerscale=6)
    save(fig, "brain")


if __name__ == "__main__":
    what = sys.argv[1:] or ["curves", "train_curves", "grid", "tasks", "brain", "distance", "latest", "latest_quality"]
    for w in what:
        if w == "tasks":
            task_bars(2000)
        elif w.startswith("ablation_"):
            ablation(w[len("ablation_"):])
        else:
            globals()[w]()
