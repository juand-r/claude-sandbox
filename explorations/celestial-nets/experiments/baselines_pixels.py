"""Reference classifiers on raw pixels for the Level 0 comparison.

  logreg:      linear map 784 -> 10 (7,850 parameters)
  mlp_<h>:     784 -> h -> 10 with ReLU, sized to match a Newtonian computer's parameter count
  tiny_cnn:    conv 5x5 (4 maps) - pool - conv 5x5 (8 maps) - pool - linear; 2,202 parameters,
               fewer than the 64-probe Newtonian computer: the comparison it does not win

Same split as train_newtonian.py (last 5000 training images = validation).
Usage: python experiments/baselines_pixels.py --dataset mnist --hidden 5 10
"""
import argparse
import json
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from orrery.data import load_mnist

RESULTS = Path(__file__).resolve().parent.parent / "results"


def train_eval(model, xtr, ytr, xva, yva, xte, yte, epochs=10, lr=1e-3):
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs * (len(xtr) // 128))
    for _ in range(epochs):
        perm = torch.randperm(len(xtr))
        for i in range(0, len(xtr) - 127, 128):
            idx = perm[i:i + 128]
            loss = F.cross_entropy(model(xtr[idx]), ytr[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
    with torch.no_grad():
        acc = lambda x, y: (model(x).argmax(-1) == y).float().mean().item()
        return acc(xva, yva), acc(xte, yte)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", default="mnist")
    p.add_argument("--hidden", type=int, nargs="*", default=[5])
    p.add_argument("--threads", type=int, default=1)
    p.add_argument("--cnn", action="store_true", help="also train the tiny CNN")
    args = p.parse_args()
    torch.set_num_threads(args.threads)
    torch.manual_seed(0)
    xtr, ytr, xte, yte = load_mnist(args.dataset)
    f = lambda x: torch.tensor(x, dtype=torch.float32).flatten(1) / 255.0
    xtr, xte = f(xtr), f(xte)
    ytr, yte = torch.tensor(ytr, dtype=torch.long), torch.tensor(yte, dtype=torch.long)
    xva, yva, xtr, ytr = xtr[-5000:], ytr[-5000:], xtr[:-5000], ytr[:-5000]
    results = {}
    models = {"logreg": nn.Linear(784, 10)}
    for h in args.hidden:
        models[f"mlp_{h}"] = nn.Sequential(nn.Linear(784, h), nn.ReLU(), nn.Linear(h, 10))
    if args.cnn:
        models["tiny_cnn"] = nn.Sequential(
            nn.Unflatten(1, (1, 28, 28)),
            nn.Conv2d(1, 4, 5), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(4, 8, 5), nn.ReLU(), nn.MaxPool2d(2),
            nn.Flatten(), nn.Linear(8 * 4 * 4, 10))
    for name, model in models.items():
        va, te = train_eval(model, xtr, ytr, xva, yva, xte, yte)
        results[name] = {"params": sum(p.numel() for p in model.parameters()), "val_acc": va, "test_acc": te}
        print(name, results[name], flush=True)
    out = RESULTS / f"baselines_pixels_{args.dataset}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "final.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
