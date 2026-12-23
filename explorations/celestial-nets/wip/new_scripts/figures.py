"""Figures of docs/report.md: the four machines, drawn from the trained models and the measurements
in results/. Fails loudly if an input is missing.

  python experiments/figures.py --reader reader_main --painter painter_main --writer writer_main
  python experiments/figures.py --only xor

Style: light background, one accent colour per figure where only one thing matters, otherwise a
fixed colour order (validated for colour-blind readers), direct labels.
"""
import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "experiments"), str(ROOT / "examples")]
import xor
from export_machine import load_machine
from orrery.flight import fly

RES, OUT = ROOT / "results", ROOT / "docs" / "figures"
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID, PALE = "#191919", "#666666", "#e6e6e6", "#c4c4c4"
plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "lines.linewidth": 2, "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight",
    "axes.titlesize": 9, "axes.titlecolor": INK,
})


def read(name, file):
    return json.loads((RES / name / file).read_text())


def log(name):
    return [json.loads(l) for l in (RES / name / "log.jsonl").read_text().splitlines()]


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name)
    plt.close(fig)
    print(f"wrote docs/figures/{name}")


def bare(ax):
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)


def fig_xor(args):
    """Side view of the four flights of the moon trained from launch 0."""
    _, z, (q0, v0, upsilon, _) = xor.train(0)
    n = len(xor.BITS)
    paths = torch.stack([fly(q0.detach().expand(n, 1, 3), v0.detach().expand(n, 1, 3), torch.ones(1), xor.STARS,
                             xor.BITS * upsilon.detach(), eps=xor.EPS, dt=xor.DT, n_steps=k, n_massive=0)[0][:, 0]
                         for k in range(xor.N_STEPS + 1)])                      # (time, input, 3)
    assert torch.allclose(paths[-1, :, 2], z, atol=1e-6)
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.8), sharey=True, sharex=True)
    for i, ax in enumerate(axes):
        up = z[i] > 0
        ax.axhline(0, color=INK2, linewidth=0.8)
        ax.plot(paths[:, i, 0], paths[:, i, 2], color=BLUE if up else ORANGE)
        ax.plot(*paths[0, i, [0, 2]], "o", color="white", markeredgecolor=INK, markersize=5)
        ax.plot(*paths[-1, i, [0, 2]], "o", color=BLUE if up else ORANGE, markeredgecolor="white", markersize=8)
        for s, on in zip(xor.STARS, xor.BITS[i]):
            ax.plot(s[0], s[2], marker="*", markersize=12, color=YELLOW if on else "white",
                    markeredgecolor=INK if on else PALE, markeredgewidth=0.8)
        ax.set_title(f"input {int(xor.BITS[i, 0])}{int(xor.BITS[i, 1])}, answer {int(up)}")
        ax.set_xlabel("x")
    axes[0].set_ylabel("height z")
    save(fig, "xor.png")


def fig_reader(args):
    """One test digit: the moons before, during and after the flight, and the race of the swarms."""
    machine, task = load_machine(args.reader)
    machine.grad = "echo"
    i = args.digit
    x, y = task.xte[i:i + 1], int(task.yte[i])
    with torch.no_grad():
        q = torch.stack([machine.final_state(x, n_steps=k)[0][0] for k in range(machine.n_steps + 1)])
    heights = q[..., 2].reshape(len(q), machine.n_classes, -1).mean(-1).numpy()
    first = int(heights[-1].argmax())
    swarm = torch.arange(q.shape[1]) // (q.shape[1] // machine.n_classes)
    fig = plt.figure(figsize=(7.2, 5.0))
    grid = fig.add_gridspec(2, 3, height_ratios=[1.1, 1], hspace=0.38)
    reach = q[..., :2].abs().quantile(0.98).item()
    for j, k in enumerate((0, machine.n_steps // 2, machine.n_steps)):
        ax = fig.add_subplot(grid[0, j], projection="3d")
        light = x.reshape(-1)
        on = light > 0
        ax.scatter(*machine.sites[on].T, s=5 * light[on], color=INK, linewidths=0, depthshade=False)
        for who, colour, size, alpha in ((swarm != first, PALE, 2, 0.6), (swarm == first, BLUE, 6, 1.0)):
            p = q[k][who]
            ax.scatter(p[:, 0], p[:, 1], p[:, 2], s=size, color=colour, alpha=alpha, linewidths=0, depthshade=False)
        ax.set_xlim(-reach, reach); ax.set_ylim(-reach, reach); ax.set_zlim(-reach / 2, reach / 2)
        ax.set_box_aspect((2, 2, 1), zoom=1.9)
        ax.view_init(elev=38, azim=-90)
        ax.set_axis_off()
        ax.set_title(f"step {k}", y=0.98)
    ax = fig.add_subplot(grid[1, :])
    for c in range(machine.n_classes):
        ax.plot(heights[:, c], color=BLUE if c == first else PALE, linewidth=2.4 if c == first else 1.3,
                zorder=3 if c == first else 2)
    # labels at the right end, pushed apart where swarms finish close together
    order, gap = np.argsort(heights[-1]), 0.085 * np.ptp(heights)
    at = heights[-1][order].copy()
    for _ in range(500):
        for a in range(1, len(at)):
            overlap = gap - (at[a] - at[a - 1])
            if overlap > 0:
                at[a - 1:a + 1] += [-overlap / 2, overlap / 2]
    for c, h in zip(order, at):
        ax.text(machine.n_steps + 0.35, h, str(c), va="center", color=INK if c == first else INK2,
                fontweight="bold" if c == first else "normal")
    ax.set_xlabel("step of the flight"); ax.set_ylabel("height of the swarm (pixels)")
    ax.set_xlim(0, machine.n_steps + 1)
    print(f"reader figure: test image {i}, label {y}, answer {first}")
    save(fig, "reader_flight.png")


def fig_reader_parts(args):
    parts = read(args.reader, "take_apart.json")
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.6), sharey=True)
    steps = [int(k) for k in parts["time"]]
    a.plot(steps, [100 * v for v in parts["time"].values()], color=BLUE, marker="o", markersize=4)
    a.set_xlabel("step at which the heights are read"); a.set_ylabel("accuracy (%)")
    k = [int(k) for k in parts["moons"]]
    b.plot(k, [100 * v for v in parts["moons"].values()], color=BLUE, marker="o", markersize=4)
    b.set_xscale("log"); b.set_xticks(k, [str(i) for i in k]); b.minorticks_off()
    b.set_xlabel("moons read per swarm")
    a.set_ylim(0, 102)
    for ax, x1 in ((a, steps[-1]), (b, k[-1])):
        ax.axhline(10, color=INK2, linewidth=0.8)
        ax.text(x1, 8.5, "guessing", color=INK2, fontsize=8, ha="right", va="top")
    save(fig, "reader_parts.png")


def picture(ax, img):
    ax.imshow(img, cmap="gray_r", vmin=-1, vmax=1, interpolation="nearest")
    bare(ax)


def fig_painter(args):
    """Launch, flight and photograph for three classes."""
    machine, _ = load_machine(args.painter)
    machine.grad = "echo"
    y = torch.tensor([2, 5, 8])
    xi = machine.draw_launch(y, torch.Generator().manual_seed(3))
    with torch.no_grad():
        q = torch.stack([machine.final_state(y, xi, n_steps=k)[0] for k in range(machine.n_steps + 1)])
        pics = machine(y, xi)[:, 0]
    H = machine.heavy
    fig, axes = plt.subplots(len(y), 3, figsize=(6.0, 6.2), gridspec_kw={"wspace": 0.08, "hspace": 0.08})
    for r in range(len(y)):
        a, b, c = axes[r]
        for ax in (a, b):
            ax.set_xlim(-14, 14); ax.set_ylim(-14, 14); ax.set_aspect("equal"); bare(ax)
        a.scatter(*q[0, r, H:, :2].T, s=5, color=INK, linewidths=0)
        a.scatter(*q[0, r, :H, :2].T, s=40, color=ORANGE, linewidths=0)
        b.plot(q[:, r, H:, 0], q[:, r, H:, 1], color=PALE, linewidth=0.6)
        b.plot(q[:, r, :H, 0], q[:, r, :H, 1], color=ORANGE, linewidth=1.6)
        b.scatter(*q[-1, r, H:, :2].T, s=5, color=INK, linewidths=0, zorder=3)
        picture(c, pics[r])
        a.text(-14, 11.5, f"class {int(y[r])}", color=INK2)
    for ax, t in zip(axes[0], ("launch", "flight", "photograph")):
        ax.set_title(t)
    save(fig, "painter_flight.png")


def fig_samples(args):
    """Samples of the painter: rows are independent draws, columns the ten classes."""
    names = [(args.painter, "with the flight")] + ([(args.no_flight, "trained without a flight")] if args.no_flight else [])
    fig, axes = plt.subplots(1, len(names), figsize=(3.7 * len(names), 3.8), squeeze=False)
    for ax, (n, title) in zip(axes[0], names):
        g = np.load(RES / n / "samples_grid.npy")[:, 0]                      # (100, 28, 28), classes 0 to 9 repeated
        picture(ax, np.block([[g[10 * r + c] for c in range(10)] for r in range(10)]))
        ax.set_title(title)
    save(fig, "painter_samples.png")


def fig_writer(args):
    rows = [r for r in log(args.writer) if "val_loss_monitor" in r]
    parts = read(args.writer, "take_apart.json")
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.9))
    a.plot([r["step"] for r in rows], [r["val_loss_monitor_fine"] for r in rows], color=BLUE)
    a.set_xlabel("training step"); a.set_ylabel("validation loss (nats per character)")
    ngrams = read("baselines_ngram_shakespeare", "final.json")
    for n in (2, 3):
        level = ngrams[f"{n}-gram"]["val_loss"]
        a.axhline(level, color=INK2, linewidth=0.8)
        a.text(rows[-1]["step"], level, f"table of {n}-character sequences", color=INK2, fontsize=8, va="bottom", ha="right")
    k = [int(k) for k in parts["history"]][1:]
    b.plot(k, [parts["history"][str(i)] for i in k], color=BLUE, marker="o", markersize=4)
    b.set_xlabel("newest characters left as they were"); b.set_xticks([1, 2, 4, 8, 12, 16])
    b.set_ylabel("loss (nats per character)")
    fig.tight_layout()
    save(fig, "writer.png")


FIGURES = {"xor": fig_xor, "reader": fig_reader, "reader_parts": fig_reader_parts, "painter": fig_painter,
           "samples": fig_samples, "writer": fig_writer}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--reader", default="reader_main")
    p.add_argument("--painter", default="painter_main")
    p.add_argument("--writer", default="writer_main")
    p.add_argument("--no_flight", default="", help="run of a painter trained with --sim_steps 0")
    p.add_argument("--digit", type=int, default=0, help="test image of the reader's figure")
    p.add_argument("--only", nargs="*", choices=list(FIGURES))
    args = p.parse_args()
    torch.set_num_threads(1)
    for name in args.only or FIGURES:
        FIGURES[name](args)


if __name__ == "__main__":
    main()
