"""Draws the charts of the report from the files in results/.

    .venv/bin/python docs/report/figures.py            all charts, as PDF files in docs/report/figures/
    .venv/bin/python docs/report/figures.py growth     one of them
"""
import json
import os
import sys

import matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt                                        # noqa: E402
from fontTools.ttLib import TTFont                                     # noqa: E402
from matplotlib import font_manager                                    # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
OUT = os.path.join(HERE, "figures")
FONTS = os.path.join(ROOT, "build", "fonts")

# The two inks of the page, darker for white paper (checked with the validator of the dataviz skill).
TEAL, AMBER = "#008f98", "#d97a1f"
INK, SECOND, GRID, PALE = "#1b1b1f", "#5b5b66", "#e4e4e8", "#d3d3d9"
WIDTH = 6.4                                                            # inches, the width of the text
SECOND_OF_MACHINE = 2 ** 20                                            # cycles
MICRO = 1e6 / SECOND_OF_MACHINE                                        # microseconds in a cycle


def use_fonts():
    """The font of the page. The web files are unpacked once into build/fonts."""
    os.makedirs(FONTS, exist_ok=True)
    for weight in (400, 600):
        target = os.path.join(FONTS, f"national-park-{weight}.ttf")
        if not os.path.exists(target):
            font = TTFont(os.path.join(ROOT, "web", "fonts", f"national-park-{weight}.woff2"))
            font.flavor = None
            font.save(target)
        font_manager.fontManager.addfont(target)
    name = font_manager.FontProperties(fname=os.path.join(FONTS, "national-park-400.ttf")).get_name()
    plt.rcParams.update({
        "font.family": name, "font.size": 9, "axes.edgecolor": PALE, "axes.linewidth": 0.6, "axes.labelcolor": SECOND,
        "xtick.color": SECOND, "ytick.color": SECOND, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "pdf.fonttype": 42,
        "xtick.major.size": 0, "ytick.major.size": 0, "xtick.minor.size": 0, "ytick.minor.size": 0,
    })


def result(name):
    with open(os.path.join(ROOT, "results", name)) as f:
        return json.load(f)


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, f"{name}.pdf"))
    plt.close(fig)
    print(f"figures/{name}.pdf")


def time_axis(ax, first, last, room=1):
    """A logarithmic axis in microseconds with names that a person would use. `room` widens the
    axis to the right, for the names of the lines."""
    names = [(1, "1 µs"), (10, "10 µs"), (100, "0.1 ms"), (1e3, "1 ms"), (1e4, "10 ms"), (1e5, "0.1 s"), (1e6, "1 s"), (1e7, "10 s")]
    ax.set_xscale("log")
    ax.set_xlim(first, last * room)
    shown = [(t, n) for t, n in names if first <= t <= last]
    ax.set_xticks([t for t, _ in shown], [n for _, n in shown])
    ax.minorticks_off()


def growth():
    """One key press is missing: how many wires, bits and pixels differ."""
    press = result("growth.nudge.json")["presses"][0]
    curve = press["fromRead"]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.9), layout="constrained")
    time = [c["after"] * MICRO for c in curve]
    end = max(time)
    time_axis(ax, 0.9, end, room=7)
    for key, colour, label in (("memory", SECOND, "bits of memory"), ("pixels", AMBER, "pixels"), ("peak", TEAL, "wires")):
        ax.plot(time, [c[key] for c in curve], color=colour, linewidth=1.6, solid_capstyle="round")
        ax.annotate(label, (end, curve[-1][key]), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8.5)
    ax.set_ylim(0, None)
    ax.yaxis.set_major_formatter(lambda n, _: f"{n:,.0f}")
    ax.set_xlabel("time after the program looked at the key")
    ax.set_ylabel("how many differ")
    save(fig, "growth")


CHARTS = {"growth": growth}

if __name__ == "__main__":
    use_fonts()
    for name in sys.argv[1:] or CHARTS:
        CHARTS[name]()
