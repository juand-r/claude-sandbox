"""A small CNN used only to evaluate generated images (not part of any gravitational model).

Trained on MNIST or Fashion-MNIST with pixels scaled to [-1, 1] (the generator's range).
Provides:
  * classifier accuracy of conditional samples (is a generated "7" classified as 7?)
  * a Frechet distance between CNN features of generated and real test images
    ("CNN-FD"). This is a FID-like proxy computed with this CNN, not the standard
    Inception FID; numbers are only comparable within this project.

Usage: python experiments/eval_cnn.py --dataset mnist   (trains and saves the CNN)
"""
import argparse
import json
from pathlib import Path

import numpy as np
import scipy.linalg
import torch
import torch.nn as nn
import torch.nn.functional as F

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from orrery.data import load_mnist

RESULTS = Path(__file__).resolve().parent.parent / "results"


class EvalCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.c1 = nn.Conv2d(1, 32, 3, padding=1)
        self.c2 = nn.Conv2d(32, 64, 3, padding=1)
        self.fc1 = nn.Linear(64 * 7 * 7, 128)
        self.fc2 = nn.Linear(128, 10)

    def features(self, x):
        x = F.max_pool2d(F.relu(self.c1(x)), 2)
        x = F.max_pool2d(F.relu(self.c2(x)), 2)
        return F.relu(self.fc1(x.flatten(1)))

    def forward(self, x):
        return self.fc2(self.features(x))


def load_eval_cnn(dataset="mnist"):
    model = EvalCNN()
    model.load_state_dict(torch.load(RESULTS / f"eval_cnn_{dataset}" / "model.pt"))
    return model.eval()


@torch.no_grad()
def cnn_features(model, x, batch=500):
    return torch.cat([model.features(x[i:i + batch]) for i in range(0, len(x), batch)]).double().numpy()


def frechet_distance(f1: np.ndarray, f2: np.ndarray) -> float:
    mu1, mu2 = f1.mean(0), f2.mean(0)
    s1, s2 = np.cov(f1, rowvar=False), np.cov(f2, rowvar=False)
    covmean = scipy.linalg.sqrtm(s1 @ s2)
    if np.iscomplexobj(covmean):
        covmean = covmean.real
    return float(((mu1 - mu2) ** 2).sum() + np.trace(s1 + s2 - 2 * covmean))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", default="mnist")
    p.add_argument("--epochs", type=int, default=3)
    args = p.parse_args()
    torch.manual_seed(0)
    xtr, ytr, xte, yte = load_mnist(args.dataset)
    prep = lambda x: torch.tensor(x, dtype=torch.float32)[:, None] / 127.5 - 1.0
    xtr, xte = prep(xtr), prep(xte)
    ytr, yte = torch.tensor(ytr, dtype=torch.long), torch.tensor(yte, dtype=torch.long)
    model = EvalCNN()
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    for epoch in range(args.epochs):
        perm = torch.randperm(len(xtr))
        for i in range(0, len(xtr), 128):
            idx = perm[i:i + 128]
            loss = F.cross_entropy(model(xtr[idx]), ytr[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
    model.eval()
    with torch.no_grad():
        acc = sum((model(xte[i:i + 1000]).argmax(-1) == yte[i:i + 1000]).sum().item()
                  for i in range(0, len(xte), 1000)) / len(xte)
    out = RESULTS / f"eval_cnn_{args.dataset}"
    out.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), out / "model.pt")
    # reference: Frechet distance between two halves of the real test set
    f = cnn_features(model, xte)
    fd_real = frechet_distance(f[:5000], f[5000:])
    (out / "final.json").write_text(json.dumps({"test_acc": acc, "fd_test_half_vs_half": fd_real}, indent=2))
    print(f"eval CNN {args.dataset}: test acc {acc:.4f}; CNN-FD between test halves {fd_real:.3f}")


if __name__ == "__main__":
    main()
