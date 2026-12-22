"""Figures of docs/report.md, from the files in results/. usage: figures.py"""
import json, os, re, statistics as st
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/.."); BLUE, ORANGE, GRAY, INK, SOFT = "#257de0", "#f47230", "#b5b5b5", "#191919", "#666666"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#cccccc", "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 200})

# 1. time per pass against tokens in the pass
P = [(int(a), float(b)) for a, b in re.findall(r"^\s*(\d+) tokens.*median ([\d.]+) ms", open("results/pass_time.txt").read(), re.M)]
fig, ax = plt.subplots(figsize=(6, 2.9)); x, y = zip(*P)
for part in ([p for p in P if p[0] <= 16], [p for p in P if p[0] > 16]): ax.plot(*zip(*part), color=BLUE, lw=2, marker="o", ms=5)
for n in (1, 16, 17, 32): v = dict(P)[n]; ax.annotate(f"{v:.1f}", (n, v), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5)
ax.set_ylim(0, 40); ax.set_xlim(0, 33); ax.set_xticks([1, 4, 8, 12, 16, 20, 24, 28, 32]); ax.grid(axis="y", color="#eeeeee", lw=.8); ax.set_axisbelow(True)
ax.set_xlabel("Tokens in the pass"); ax.set_ylabel("Milliseconds per pass"); fig.tight_layout(); fig.savefig("docs/fig_pass_time.png"); plt.close(fig)

# 2. final speed comparison, by set of prompts
if os.path.exists("results/final_speed.json"):
    D = json.load(open("results/final_speed.json"))["rows"]; speed = lambda R: sum(r["n"] - 1 for r in R) / sum(r["s"] for r in R)
    sets = [("math500", "Maths\n(MATH-500)"), ("gsm8k", "Word problems\n(GSM8K)"), ("humaneval", "Code\n(HumanEval)"), ("mbpp", "Code\n(MBPP)"), ("mtbench", "Chat\n(MT-Bench)")]
    cfg = [("llama.cpp plain", GRAY, "llama.cpp"), ("llama.cpp DFlash2, 7 drafted", ORANGE, "llama.cpp with drafts"), ("ember tree", BLUE, "ember")]
    fig, ax = plt.subplots(figsize=(6.2, 3.1)); w = .26
    for k, (name, col, lab) in enumerate(cfg):
        v = [speed([r for r in D if r["config"] == name and r["set"] == s]) for s, _ in sets]
        ax.bar([i + (k - 1) * (w + .02) for i in range(5)], v, w, color=col, label=lab)
        for i, a in enumerate(v): ax.annotate(f"{a:.0f}", (i + (k - 1) * (w + .02), a), textcoords="offset points", xytext=(0, 3), ha="center", fontsize=8)
    ax.set_xticks(range(5)); ax.set_xticklabels([l for _, l in sets]); ax.tick_params(axis="x", length=0); ax.set_ylabel("Tokens per second"); ax.grid(axis="y", color="#eeeeee", lw=.8); ax.set_axisbelow(True)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(.5, 1.16), fontsize=8.5); fig.tight_layout(); fig.savefig("docs/fig_speed.png"); plt.close(fig)

# 3. time per round against the length of the context
if os.path.exists("results/context.json"):
    D = json.load(open("results/context.json")); fig, ax = plt.subplots(figsize=(6, 2.9))
    for name, col, lab in (("fp16", ORANGE, "attention in 16-bit floating point"), ("int8", BLUE, "attention in integers")):
        v = [(int(n), st.median(m)) for n, m in D[name].items()]; ax.plot(*zip(*v), color=col, lw=2, marker="o", ms=5, label=lab)
        for i in (0, -1) if name == "int8" else (-1,): ax.annotate(f"{v[i][1]:.0f}", v[i], textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5)
    ax.set_ylim(0, 65); ax.set_xlim(0, 7400); ax.set_xlabel("Tokens of context"); ax.set_ylabel("Milliseconds per round"); ax.grid(axis="y", color="#eeeeee", lw=.8); ax.set_axisbelow(True); ax.legend(frameon=False, loc="lower right", fontsize=8.5)
    fig.tight_layout(); fig.savefig("docs/fig_context.png"); plt.close(fig)
