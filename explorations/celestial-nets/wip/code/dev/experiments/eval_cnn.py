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


def eval_cnn_path(dataset="mnist"):
    """Where main() saves the evaluation CNN of a dataset."""
    return RESULTS / f"eval_cnn_{dataset}" / "model.pt"


def load_eval_cnn(dataset="mnist"):
    model = EvalCNN()
    model.load_state_dict(torch.load(eval_cnn_path(dataset)))
    return model.eval()


@torch.no_grad()
def cnn_features(model, x, batch=500):
    return torch.cat([model.features(x[i:i + batch]) for i in range(0, len(x), batch)]).double().numpy()


def frechet_distance(f1: np.ndarray, f2: np.ndarray) -> float:
    """|mu1 - mu2|^2 + tr(S1 + S2 - 2 (S1 S2)^(1/2)).

    tr (S1 S2)^(1/2) is computed as the sum of square roots of the eigenvalues of the
    symmetric PSD matrix S1^(1/2) S2 S1^(1/2), which has the same spectrum as S1 S2. This is
    exact and stays stable when the covariances are singular (dead ReLU features), where
    scipy.linalg.sqrtm(S1 @ S2) is not.
    """
    mu1, mu2 = f1.mean(0), f2.mean(0)
    s1, s2 = np.cov(f1, rowvar=False), np.cov(f2, rowvar=False)
    w, V = np.linalg.eigh(s1)
    r1 = (V * np.sqrt(np.clip(w, 0, None))) @ V.T
    lam = np.linalg.eigvalsh(r1 @ s2 @ r1)
    tr_covmean = np.sqrt(np.clip(lam, 0, None)).sum()
    return float(((mu1 - mu2) ** 2).sum() + np.trace(s1) + np.trace(s2) - 2 * tr_covmean)


def balanced_split(y: np.ndarray, n_per_class: int, seed: int = 0):
    """Two disjoint index sets, each with n_per_class random examples of every class (so every
    class needs at least 2 * n_per_class examples).

    The first 5000 MNIST test images differ in style from the last 5000 (the half-vs-half
    distance below is far above sampling noise), so references must be random subsets.
    """
    rng = np.random.default_rng(seed)
    a, b = [], []
    for c in np.unique(y):
        if (y == c).sum() < 2 * n_per_class:
            raise ValueError(f"class {c} has {(y == c).sum()} examples, fewer than the 2 * {n_per_class} needed")
        idx = rng.permutation(np.where(y == c)[0])
        a.append(idx[:n_per_class])
        b.append(idx[n_per_class:2 * n_per_class])
    return np.concatenate(a), np.concatenate(b)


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
    a, b = balanced_split(yte.numpy(), 200)
    fd_floor = frechet_distance(f[a], f[b])
    (out / "final.json").write_text(json.dumps({"test_acc": acc, "fd_test_first_vs_last_5000": fd_real,
                                                "fd_floor_balanced_2000_vs_2000": fd_floor}, indent=2))
    print(f"eval CNN {args.dataset}: test acc {acc:.4f}; CNN-FD first vs last 5000 {fd_real:.3f}; "
          f"two random balanced sets of 2000: {fd_floor:.3f}")


if __name__ == "__main__":
    main()
