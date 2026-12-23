"""Figures of the report. Each function draws one file in report/fig/ from result files.

    python src/figures.py            # all that have their data
    python src/figures.py maps ...   # only the named ones
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import coverage
import names
from common import DATA, RESULTS, ROOT

FIG = ROOT / "report" / "fig"
BLUE, ORANGE, AQUA, GREY, INK, QUIET, LINE = "#257de0", "#f47230", "#00b894", "#b9b4ae", "#191919", "#666666", "#dddad6"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Nimbus Sans", "Liberation Sans", "Arial", "DejaVu Sans"], "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": LINE, "axes.labelcolor": QUIET,
                     "xtick.color": QUIET, "ytick.color": INK, "text.color": INK, "axes.linewidth": .8, "savefig.dpi": 300,
                     "legend.frameon": False, "figure.dpi": 110})


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", pad_inches=.03)
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", pad_inches=.03, dpi=130)
    plt.close(fig)


def maps():
    """Where the fort names are, where they lack a fort, and where there are open scans."""
    t, _, _, _ = names.load()
    bits, _ = coverage.load()
    fig, ax = plt.subplots(1, 2, figsize=(7.1, 4.6), gridspec_kw={"wspace": .02})
    x, y = t.cx / 1000, t.cy / 1000
    ax[0].scatter(x, y, s=.12, c="#d9d5d0", lw=0, rasterized=True)
    a, b = t.fort & ~t.unexplained, t.unexplained
    ax[0].scatter(x[a], y[a], s=2.2, c=BLUE, lw=0, label=f"fort in the name, fort on the register ({a.sum():,})", rasterized=True)
    ax[0].scatter(x[b], y[b], s=4.5, c=ORANGE, lw=0, label=f"fort in the name, none on the register ({b.sum():,})", rasterized=True)
    ax[1].scatter(x, y, s=.12, c="#d9d5d0", lw=0, rasterized=True)
    k = 25                                   # 1 km cells: share with valid heights
    have = (bits > 0)[:bits.shape[0] // k * k, :bits.shape[1] // k * k]
    share = have.reshape(have.shape[0] // k, k, have.shape[1] // k, k).mean((1, 3))
    share = np.ma.masked_less(share, .05)
    cm = matplotlib.colors.LinearSegmentedColormap.from_list("s", ["#cfe2f8", BLUE, "#123f73"])
    left, top = coverage.LEFT / 1000, coverage.TOP / 1000
    im = ax[1].imshow(share, extent=(left, left + share.shape[1], top - share.shape[0], top), cmap=cm, vmin=0, vmax=1, interpolation="nearest", zorder=3)
    for q in ax:
        q.set_aspect("equal"); q.axis("off"); q.set_xlim(415, 738); q.set_ylim(515, 970)
    ax[0].legend(loc="upper center", bbox_to_anchor=(.5, .03), fontsize=8, handletextpad=.2, markerscale=2.2, borderpad=0)
    cb = fig.colorbar(im, ax=ax[1], orientation="horizontal", fraction=.028, pad=-.02, shrink=.5, ticks=[0, .5, 1])
    cb.ax.set_xticklabels(["0", "50%", "100%"]); cb.outline.set_visible(False)
    cb.set_label("share of each square kilometre with open laser data", fontsize=8)
    save(fig, "maps")


def tests():
    """All comparisons between fort-named townlands and others on one scale."""
    n, c = (json.loads((RESULTS / f"{f}.json").read_text()) for f in ("names", "h2_checks"))
    rows = [("Any fort on the register", "described, not a planned test", n["H1_any_ring_record (descriptive)"], "or", False),
            ("Fort found after the maps", "planned (H2)", n["H2_found_after_maps (pre-registered)"], "or", True),
            ("  without finds that lean on old\n  surveys or local tradition", "check, not planned", c["no name, old survey, name book or local tradition mentioned"], "or", False)]
    if (RESULTS / "h3.json").exists():
        rows.append(("Blind: rings found by the network", "planned (H3)", json.loads((RESULTS / "h3.json").read_text()), "rate_ratio", True))
        rows.append(("  without golf courses", "check, not planned", json.loads((RESULTS / "h3_checks.json").read_text())["golf"]["without golf"], "rate_ratio", False))
    if (RESULTS / "h4.json").exists():
        rows.append(("Blind: rings seen by the raters", "planned (H4)", next(iter(json.loads((RESULTS / "h4.json").read_text()).values())), "or", True))
    if (RESULTS / "third_look.json").exists():
        rows.append(("Blind: network finds that raters\n  judge to be rings", "exploratory", json.loads((RESULTS / "third_look.json").read_text())["planned: mean rating 50 or more"], "rate_ratio", False))
    fig, ax = plt.subplots(figsize=(6.6, .52 * len(rows) + .7))
    for i, (name, kind, r, est, planned) in enumerate(rows):
        lo = max(r["lo"], .25)
        ax.plot([lo, r["hi"]], [-i, -i], color=BLUE if planned else GREY, lw=2, solid_capstyle="round")
        ax.plot(r[est], -i, "o", ms=8, color=BLUE if planned else GREY, mec="white", mew=1.5)
        ax.text(4.75, -i, f"{r[est]:.2f}  ({r['lo']:.2f} to {r['hi']:.2f})", va="center", fontsize=8.5)
        ax.text(.235, -i, name, va="center", ha="right", fontsize=9)
    ax.axvline(1, color=QUIET, lw=1.2, ls=(0, (5, 3)), zorder=0)
    ax.set_xscale("log"); ax.set_xlim(.25, 4.5); ax.set_ylim(-len(rows) + .4, .6)
    ax.set_xticks([.25, .5, 1, 2, 4]); ax.set_xticklabels(["¼", "½", "1", "2", "4"]); ax.minorticks_off(); ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("times as likely in fort-named townlands as in the comparison group (odds or rate ratio)", fontsize=8.5)
    ax.plot([], [], "o-", color=BLUE, ms=6, label="planned in advance"); ax.plot([], [], "o-", color=GREY, ms=6, label="not planned")
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2, fontsize=8, borderpad=0)
    save(fig, "tests")


def words():
    """How many of the five blind readers gave each word its right meaning."""
    from atlas_data import SHOWN
    import lexicon
    h = json.loads((RESULTS / "h5.json").read_text())["real"]["times_right"]
    kinds = sorted({v[2] for v in lexicon.WORDS.values()}, key=lambda k: -np.mean([h[w] for w in h if lexicon.WORDS[w][2] == k]))
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 5.2), gridspec_kw={"wspace": .55})
    cols, height = [[], [], []], [0, 0, 0]
    for k in sorted(kinds, key=lambda k: -sum(lexicon.WORDS[w][2] == k for w in h)):
        j = int(np.argmin(height)); ws = sorted((w for w in h if lexicon.WORDS[w][2] == k), key=lambda w: (-h[w], w))
        cols[j].append((k, ws)); height[j] += len(ws) + 1.6
    for ax, col in zip(axes, cols):
        y = 0
        for k, ws in col:
            ax.text(-9.2, -y, k, fontweight="bold", fontsize=9, va="center"); y += 1
            for w in ws:
                ax.text(-9.2, -y, SHOWN.get(w, w), va="center", fontsize=8.5)
                ax.text(-5.4, -y, lexicon.WORDS[w][1], va="center", fontsize=7.2, color=QUIET)
                ax.scatter(np.arange(5) * .8 + 1.2, [-y] * 5, s=26, c=[BLUE if q < h[w] else "white" for q in range(5)], edgecolors=[BLUE if q < h[w] else "#cfcac4" for q in range(5)], lw=.9)
                y += 1
            y += .6
        ax.set_xlim(-9.3, 5); ax.set_ylim(-max(height), .8); ax.axis("off")
    save(fig, "words")


def network():
    """Known rings found against places flagged on land without a register entry."""
    c = pd.DataFrame(json.loads((RESULTS / "scan.json").read_text())["curve"])
    fig, ax = plt.subplots(figsize=(4.6, 3.1))
    for col, colour, name in (("recall_upstanding", BLUE, "forts still standing"), ("recall_said_gone", ORANGE, "forts the register calls gone")):
        ax.plot(c.per_km2_unrecorded_land, c[col], color=colour, lw=2)
        ax.text(c.per_km2_unrecorded_land.iloc[0] * 1.06, c[col].iloc[0], name, va="center", fontsize=8.5)
    ax.set_xscale("log"); ax.set_ylim(0, 1); ax.grid(axis="y", color=LINE, lw=.7); ax.set_axisbelow(True)
    ax.set_yticks([0, .25, .5, .75, 1]); ax.set_yticklabels(["0", "25%", "50%", "75%", "100%"])
    ax.set_xticks([.1, .3, 1, 3, 10, 30, 100]); ax.set_xticklabels(["0.1", "0.3", "1", "3", "10", "30", "100"]); ax.minorticks_off()
    ax.set_xlabel("places flagged per km² of land without a register entry"); ax.set_ylabel("recorded forts found")
    save(fig, "network")


def world():
    """Every language against every meaning: did the reader name the meaning first, among its first three, or miss it?"""
    from world_lists import DEVELOPMENT, LANGUAGES, MEANINGS
    c = pd.read_csv(RESULTS / "h6_cases.csv")
    t = c[c.test]
    right = t.groupby("meaning").apply(lambda g: (g.place_of_truth == 1).mean(), include_groups=False)
    cols = sorted(MEANINGS, key=lambda m: -right.get(m, -1))
    size = pd.Series({k: v[1] for k, v in LANGUAGES.items() if k not in DEVELOPMENT}).value_counts()
    rows = sorted((k for k in LANGUAGES if k not in DEVELOPMENT), key=lambda k: (-size[LANGUAGES[k][1]], LANGUAGES[k][1], LANGUAGES[k][0]))
    fig, ax = plt.subplots(figsize=(6.9, 9.1))
    y, at, last = 0, {}, None
    for k in rows + DEVELOPMENT:
        fam = "used to build it" if k in DEVELOPMENT else LANGUAGES[k][1]
        if fam != last:
            y += .45 if last else 0
            ax.text(-9.4, -y, fam, va="center", fontsize=6.6, color=QUIET)
            last = fam
        at[k] = y
        ax.text(-.8, -y, LANGUAGES[k][0], va="center", ha="right", fontsize=7.6)
        y += 1
    x = c.meaning.map(cols.index).values
    v = -c.lang.map(at).values.astype(float)
    first, three = (c.place_of_truth == 1).values, ((c.place_of_truth > 1) & (c.place_of_truth <= 3)).values
    ax.scatter(x[first], v[first], s=30, c=BLUE, lw=0, label="right at the first answer")
    ax.scatter(x[three], v[three], s=30, c="#b5d2f6", lw=0, label="among the first three")
    miss = ~first & ~three
    ax.scatter(x[miss], v[miss], s=24, facecolors="white", edgecolors="#c9c4be", lw=.8, label="missed")
    for i, m in enumerate(cols):
        ax.text(i, 1.0, m, rotation=60, ha="left", va="bottom", fontsize=7.6, rotation_mode="anchor")
    ax.set_xlim(-9.5, len(cols) + 1.2); ax.set_ylim(-y + .3, 5.6); ax.axis("off")
    ax.legend(loc="upper left", bbox_to_anchor=(0, 1.0), fontsize=7.8, handletextpad=.1, borderpad=0, labelspacing=.35)
    save(fig, "world")


def shuffled():
    """The share right at the first answer, real against 10,000 runs with shuffled meanings."""
    n = np.concatenate([np.load(f) for f in sorted((DATA / "world").glob("null[0-9]*.npy"))])[:, 0]
    h = json.loads((RESULTS / "h6.json").read_text())
    fig, ax = plt.subplots(figsize=(4.8, 1.9))
    k = h["main"]["cases"]
    ax.bar(np.arange(0, round(n.max() * k) + 1) / k, np.bincount(np.round(n * k).astype(int)), width=.8 / k, color=GREY)
    top = ax.get_ylim()[1]
    ax.plot([h["main"]["first"]] * 2, [0, top * .72], color=BLUE, lw=2.4, solid_capstyle="round")
    ax.text(h["main"]["first"], top * .77, "real meanings", ha="center", fontsize=8.5)
    ax.text(n.mean(), top * 1.02, "shuffled meanings", ha="center", fontsize=8.5)
    ax.set_xlim(0, max(h["main"]["first"], n.max()) * 1.12); ax.set_yticks([]); ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_xlabel("share of words whose meaning was the reader's first answer", fontsize=8.5)
    save(fig, "shuffled")


GROUPS = {"high ground": (ORANGE, ["hill or mountain", "ridge", "mountain pass", "stone or rock", "castle or fort"]),
          "water and shore": (BLUE, ["river or stream", "ford", "bridge", "mill", "lake", "marsh", "island", "cape", "bay", "beach or shore", "harbour"])}


def meanings():
    """All words of the 55 languages placed by the land around them: the two directions in which the mean signatures of the meanings differ most."""
    from world_read import MEASURES, load
    d = load()
    x = d[MEASURES].values - .5
    c = pd.DataFrame(x).groupby(d.meaning.values).mean()
    mid = c.values.mean(0)
    _, sv, v = np.linalg.svd(c.values - mid, full_matrices=False)
    v = v[:2] * np.sign([v[0][MEASURES.index("above_3km")], v[1][MEASURES.index("built_500m")]])[:, None]
    p, q = (x - mid) @ v.T, (c.values - mid) @ v.T
    print("share of the differences between meanings shown:", (sv[:2] ** 2).sum() / (sv ** 2).sum())
    colour = {m: k for k, ms in GROUPS.values() for m in ms}
    fig, ax = plt.subplots(figsize=(6.9, 5.4))
    ax.scatter(p[:, 0], p[:, 1], s=9, c=[colour.get(m, GREY) for m in d.meaning], lw=0, alpha=.45)
    for m, (a, b) in zip(c.index, q):
        ax.plot(a, b, "o", ms=6, color=colour.get(m, "#8a857f"), mec="white", mew=1)
        ax.annotate(m, (a, b), xytext=(5, 3), textcoords="offset points", fontsize=8, path_effects=[matplotlib.patheffects.withStroke(linewidth=2.2, foreground="white")])
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel("stands above the land around"); ax.set_ylabel("built up")
    for name, (k, _) in GROUPS.items():
        ax.plot([], [], "o", color=k, ms=5, label=name)
    ax.plot([], [], "o", color=GREY, ms=5, label="other"); ax.legend(fontsize=8, loc="best", handletextpad=.1)
    save(fig, "meanings")


def main(which):
    need = {"maps": None, "tests": "h2_checks", "words": "h5", "network": "scan", "world": "h6", "shuffled": "h6", "meanings": "h6"}
    for name in which or [k for k, v in need.items() if v is None or (RESULTS / f"{v}.json").exists()]:
        globals()[name]()
        print("drew", name)


if __name__ == "__main__":
    main(sys.argv[1:])
