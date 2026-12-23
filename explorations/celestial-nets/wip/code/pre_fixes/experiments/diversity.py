"""Variety among generated digits of the same class, compared with real digits.

A generator that ignored its input noise would draw the same image for every sample of a
class. This script measures, for each class, the mean pixel distance between pairs of samples
in a run's samples_grid.npy (10 samples per class, classes in the order 0..9 repeated), and the
same quantity for 10 random real test images of that class (scaled to [-1, 1] as in training).
The ratio generated / real is reported per class and on average; a ratio near 0 means a
template, a ratio near 1 means as much variety as real digits (in this crude pixel measure).

  python experiments/diversity.py --name flow_mnist_newtonian
"""
import argparse
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from orrery.data import load_mnist

N_PER_CLASS = 10
REAL_SEED = 0


def mean_pair_distance(imgs):
    """Mean Euclidean distance over all pairs of images (each flattened)."""
    flat = imgs.reshape(len(imgs), -1)
    return float(np.mean([np.linalg.norm(flat[i] - flat[j]) for i, j in combinations(range(len(flat)), 2)]))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    args = p.parse_args()
    run = ROOT / "results" / args.name
    gen = np.load(run / "samples_grid.npy")[:, 0]                      # (100, 28, 28), classes 0..9 repeated
    assert gen.shape == (10 * N_PER_CLASS, 28, 28), gen.shape
    labels = np.tile(np.arange(10), N_PER_CLASS)
    _, _, xte, yte = load_mnist("mnist")
    rng = np.random.default_rng(REAL_SEED)
    rows = []
    for c in range(10):
        real_idx = rng.choice(np.flatnonzero(yte == c), N_PER_CLASS, replace=False)
        real = xte[real_idx].astype(np.float64) / 127.5 - 1.0
        d_gen, d_real = mean_pair_distance(gen[labels == c]), mean_pair_distance(real)
        rows.append({"class": c, "generated": d_gen, "real": d_real, "ratio": d_gen / d_real})
    out = {"name": args.name, "per_class": rows,
           "mean_ratio": float(np.mean([r["ratio"] for r in rows])),
           "note": f"mean pairwise pixel distance within a class, {N_PER_CLASS} images each; real images "
                   f"drawn with seed {REAL_SEED}"}
    (run / "diversity.json").write_text(json.dumps(out, indent=2))
    for r in rows:
        print(f"class {r['class']}: generated {r['generated']:.2f}  real {r['real']:.2f}  ratio {r['ratio']:.2f}")
    print(f"mean ratio {out['mean_ratio']:.2f}")


if __name__ == "__main__":
    main()
