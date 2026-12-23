"""Evaluate a class-conditional flow-matching generator.

evaluate() is the evaluation that train_flow.py runs after training: n_eval class-balanced
samples (generated in batches of 200 with noise seeds 0, 200, 400, ...), their class accuracy
under the separate evaluation CNN, and the Frechet distance in that CNN's feature space
(CNN-FD) to a random class-balanced set of real test images, with the distance between two
such real sets as the floor. It also returns a 10 x 10 grid of samples (classes 0-9 repeated,
noise seed 999).

Run as a script, it evaluates a finished run's EMA weights (results/<name>/ema.pt) at another
guidance weight and writes results/<name>/eval_w<weight>.json and samples_grid_w<weight>.npy:

  python experiments/eval_flow.py --name flow_mnist_newtonian --cfg 1
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from orrery.flow import sample
from eval_cnn import load_eval_cnn, cnn_features, frechet_distance, balanced_split

SAMPLE_BATCH = 200      # samples generated per call; batch i uses noise seed i
CNN_BATCH = 500
GRID_SEED = 999


def evaluate(model, xte, yte, n_eval, sample_steps, cfg, dataset):
    cnn = load_eval_cnn(dataset)
    y_eval = torch.arange(10).repeat_interleave(n_eval // 10)
    t1 = time.time()
    model_c = torch.compile(model)          # sampling is many forward passes: compile them too
    xs = torch.cat([sample(model_c, y_eval[i:i + SAMPLE_BATCH], sample_steps, cfg, seed=i)
                    for i in range(0, len(y_eval), SAMPLE_BATCH)])
    sample_time = time.time() - t1
    with torch.no_grad():
        pred = torch.cat([cnn(xs[i:i + CNN_BATCH]).argmax(-1) for i in range(0, len(xs), CNN_BATCH)])
    cond_acc = (pred == y_eval).float().mean().item()
    # reference: a random class-balanced set of real test images (same size and class mix as
    # the samples); the floor is the distance between two such disjoint real sets
    ref_a, ref_b = balanced_split(yte.numpy(), n_eval // 10)
    f_ref = cnn_features(cnn, xte[ref_a])
    fd = frechet_distance(cnn_features(cnn, xs), f_ref)
    fd_floor = frechet_distance(cnn_features(cnn, xte[ref_b]), f_ref)
    grid = sample(model_c, torch.arange(10).repeat(10), sample_steps, cfg, seed=GRID_SEED).numpy()
    metrics = {"cond_class_acc": cond_acc, "cnn_fd": fd, "cnn_fd_real_floor": fd_floor, "cfg": cfg,
               "sample_steps": sample_steps, "sample_time_s": sample_time}
    return metrics, grid


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--cfg", type=float, required=True, help="guidance weight w: v_u + w (v_c - v_u)")
    p.add_argument("--threads", type=int, default=2)
    args = p.parse_args()
    torch.set_num_threads(args.threads)
    from train_flow import build_model, load_data     # here, not at the top: train_flow imports this module
    run = ROOT / "results" / args.name
    # ema.pt is also written during training (every 2,000 steps); final.json only at the end
    assert (run / "final.json").exists(), f"{args.name} has not finished training"
    cfg = json.loads((run / "config.json").read_text())
    model = build_model(argparse.Namespace(**cfg))
    model.load_state_dict(torch.load(run / "ema.pt"))
    model.eval().requires_grad_(False)
    _, _, xte, yte = load_data(cfg["dataset"])
    metrics, grid = evaluate(model, xte, yte, cfg["n_eval"], cfg["sample_steps"], args.cfg, cfg["dataset"])
    tag = f"{args.cfg:g}"
    np.save(run / f"samples_grid_w{tag}.npy", grid)
    out = {"name": args.name, "n_eval": cfg["n_eval"], **metrics}
    (run / f"eval_w{tag}.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
