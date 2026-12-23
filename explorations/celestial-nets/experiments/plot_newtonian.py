"""Figures for a trained Level 0 Newtonian computer, and a JSON export for the web page.

  python experiments/plot_newtonian.py --name nc_mnist_h64_free
writes results/<name>/trajectories.png (top and side views of the probes' flights over
three test digits) and results/<name>/export.json (everything needed to re-run the
system in JavaScript: physics constants, initial conditions, masses, readout).
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from orrery.data import load_mnist
from orrery.newtonian import NewtonianComputer

RESULTS = Path(__file__).resolve().parent.parent / "results"


def load_model(name):
    cfg = json.loads((RESULTS / name / "config.json").read_text())
    model = NewtonianComputer(side=cfg["side"], n_probes=cfg["probes"], n_steps=cfg["steps"], dt=cfg["dt"],
                              eps=cfg["eps"], interacting=cfg["interacting"], learn_sites=cfg["learn_sites"],
                              readout=cfg["readout"], seed=cfg["seed"],
                              moons_per_class=cfg.get("moons_per_class", 1))
    model.load_state_dict(torch.load(RESULTS / name / "model.pt"))
    return model.eval(), cfg


def plot(model, cfg, x, y, out):
    with torch.no_grad():
        _, _, traj = model.simulate(x, trajectory=True)              # (T+1, B, H, 3)
        probs = model(x).softmax(-1)
    traj = traj.numpy()
    side = cfg["side"]
    half = side / 2
    fig, axes = plt.subplots(2, len(x), figsize=(4.2 * len(x), 7.6),
                             gridspec_kw={"height_ratios": [1, 0.55]})
    for k in range(len(x)):
        ax = axes[0, k]
        ax.imshow(x[k].numpy(), cmap="Greys", extent=(-half, half, -half, half), alpha=0.85)
        for h in range(model.n_bodies):
            ax.plot(traj[:, k, h, 0], traj[:, k, h, 1], lw=0.8, color="#d62d20", alpha=0.7)
            ax.plot(traj[0, k, h, 0], traj[0, k, h, 1], "o", ms=2.2, color="#1f3a93")
        ax.set_xlim(-half - 4, half + 4)
        ax.set_ylim(-half - 4, half + 4)
        ax.set_title(f"label {y[k].item()}, predicted {probs[k].argmax().item()} "
                     f"(p = {probs[k].max().item():.2f})", fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
        ax2 = axes[1, k]
        ax2.axhline(0, color="black", lw=2)
        for h in range(model.n_bodies):
            ax2.plot(traj[:, k, h, 0], traj[:, k, h, 2], lw=0.8, color="#d62d20", alpha=0.7)
        ax2.set_xlim(-half - 4, half + 4)
        ax2.set_xlabel("x (pixels)")
        ax2.set_ylabel("height z")
    axes[0, 0].text(-half - 3.5, half + 2.2, "top view: blue dots = launch points, red = flights",
                    fontsize=8)
    axes[1, 0].text(-half - 3.5, axes[1, 0].get_ylim()[1] * 0.85, "side view: the digit lies in the plane z = 0",
                    fontsize=8)
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    plt.close(fig)


def export(model, cfg, out):
    sd = {k: v.detach().numpy().round(6).tolist() for k, v in model.state_dict().items()}
    data = {"side": cfg["side"], "n_probes": model.n_probes, "n_bodies": model.n_bodies,
            "n_steps": cfg["steps"], "dt": cfg["dt"], "eps": cfg["eps"], "G": 1.0,
            "interacting": cfg["interacting"], "readout": cfg["readout"],
            "upsilon": float(model.log_upsilon.exp()), "q0": sd["q0"], "v0": sd["v0"]}
    if cfg["interacting"]:
        data["masses"] = model.log_mass.exp().detach().numpy().round(6).tolist()
    if cfg["readout"] == "linear":
        data["W"], data["b"] = sd["readout.weight"], sd["readout.bias"]
    elif cfg["readout"] == "moons":
        data["kappa"] = float(model.log_kappa.exp())
    if cfg["learn_sites"]:
        data["sites"] = sd["sites"]
    Path(out).write_text(json.dumps(data))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--dataset", default=None)
    args = p.parse_args()
    model, cfg = load_model(args.name)
    _, _, xte, yte = load_mnist(args.dataset or cfg["dataset"])
    x = torch.tensor(xte[:3], dtype=torch.float32) / 255.0
    y = torch.tensor(yte[:3], dtype=torch.long)
    plot(model, cfg, x, y, RESULTS / args.name / "trajectories.png")
    export(model, cfg, RESULTS / args.name / "export.json")
    print("wrote", RESULTS / args.name / "trajectories.png")


if __name__ == "__main__":
    main()
