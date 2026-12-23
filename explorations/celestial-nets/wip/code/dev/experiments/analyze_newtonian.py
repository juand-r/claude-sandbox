"""Dynamics analysis of a trained Level 0 Newtonian computer.

1. Finite-time Lyapunov exponents (FTLE). For test-particle probes each probe is an
   independent 6-dimensional system in the static field of the digit, so the tangent map
   d(final state)/d(initial state) is block diagonal with one 6x6 block per probe. Six
   forward-mode JVPs (one per phase-space coordinate, applied to all probes at once)
   give every block. FTLE = log(largest singular value) / T, T = n_steps * dt.
   (Only meaningful for the non-interacting model; for interacting probes the blocks
   ignore the coupling and the script reports the full-Jacobian norm instead.)
2. Launch precision: test accuracy when every probe's launch position gets independent
   Gaussian errors of standard deviation sigma (pixel units).
3. Probe importance: accuracy drop when one probe's six measured numbers are replaced by
   their mean over the test set.
4. Accuracy on the first and the last 5000 test images separately.

  python experiments/analyze_newtonian.py --name nc_mnist_h64_free
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from orrery.data import load_mnist
from orrery import gravity as gr
from plot_newtonian import load_model

RESULTS = Path(__file__).resolve().parent.parent / "results"


def flow_fn(model, img):
    """(q0, v0) -> (qT, vT) for the given images, as a pure function for torch.func."""
    src, msrc = model.sources(img)
    accel = model.accel_fn(src, msrc)
    def f(q0, v0):
        return gr.leapfrog(q0, v0, accel, model.dt, model.n_steps)
    return f


@torch.no_grad()
def ftle(model, img):
    B, H = img.shape[0], model.n_bodies
    q0 = model.q0.detach().expand(B, -1, -1).contiguous()
    v0 = model.v0.detach().expand(B, -1, -1).contiguous()
    f = flow_fn(model, img)
    J = torch.zeros(B, H, 6, 6)
    for k in range(6):
        tq, tv = torch.zeros_like(q0), torch.zeros_like(v0)
        (tq if k < 3 else tv)[..., k % 3] = 1.0
        _, (dq, dv) = torch.func.jvp(f, (q0, v0), (tq, tv))
        J[..., :, k] = torch.cat([dq, dv], -1)          # column k of every probe's block
    smax = torch.linalg.matrix_norm(J, ord=2)            # (B, H)
    T = model.n_steps * model.dt
    return (smax.log() / T)


@torch.no_grad()
def accuracy(model, x, y, batch=500):
    return sum((model(x[i:i + batch]).argmax(-1) == y[i:i + batch]).sum().item()
               for i in range(0, len(x), batch)) / len(x)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--n_ftle", type=int, default=200)
    p.add_argument("--threads", type=int, default=2)
    args = p.parse_args()
    torch.set_num_threads(args.threads)
    torch.manual_seed(0)
    model, cfg = load_model(args.name)
    _, _, xte, yte = load_mnist(cfg["dataset"])
    x = torch.tensor(xte, dtype=torch.float32) / 255.0
    if cfg["side"] == 14:
        x = F.avg_pool2d(x[:, None], 2)[:, 0]
    y = torch.tensor(yte, dtype=torch.long)
    out = {"name": args.name}

    lam = ftle(model, x[: args.n_ftle])
    out["ftle"] = {"median": lam.median().item(), "p90": lam.quantile(0.9).item(), "max": lam.max().item(),
                   "T": model.n_steps * model.dt,
                   "median_growth_factor": float(np.exp(lam.median().item() * model.n_steps * model.dt)),
                   "note": "block-diagonal (per probe) tangent map; exact for test particles"}
    print("FTLE", out["ftle"], flush=True)

    base = accuracy(model, x, y)
    out["test_acc"] = base
    # the two halves of the MNIST test set come from different writer populations
    out["test_acc_first_5000"] = accuracy(model, x[:5000], y[:5000])
    out["test_acc_last_5000"] = accuracy(model, x[5000:], y[5000:])
    print("halves", out["test_acc_first_5000"], out["test_acc_last_5000"], flush=True)
    q0 = model.q0.detach().clone()
    rows = []
    for sigma in [0.0, 0.01, 0.03, 0.1, 0.3, 1.0]:
        accs = []
        for rep in range(3):
            with torch.no_grad():
                model.q0.copy_(q0 + sigma * torch.randn_like(q0))
            accs.append(accuracy(model, x, y))
        with torch.no_grad():
            model.q0.copy_(q0)
        rows.append({"sigma": sigma, "acc_mean": float(np.mean(accs)), "acc_min": float(np.min(accs))})
        print("launch error", rows[-1], flush=True)
    out["launch_precision"] = rows

    if model.readout_kind == "linear":
        with torch.no_grad():
            feats = torch.cat([model.features(x[i:i + 500]) for i in range(0, len(x), 500)])
            H = model.n_probes
            f3 = feats.view(len(x), H, 6)
            mean = f3.mean(0)
            drops = []
            for h in range(H):
                g = f3.clone()
                g[:, h] = mean[h]
                acc_h = (model.readout(g.view(len(x), -1)).argmax(-1) == y).float().mean().item()
                drops.append(base - acc_h)
        order = np.argsort(drops)[::-1]
        out["probe_importance"] = {"top10": [{"probe": int(h), "acc_drop": float(drops[h])} for h in order[:10]],
                                   "median_drop": float(np.median(drops)),
                                   "n_probes_with_drop_over_0.1pct": int(sum(d > 0.001 for d in drops))}
        print("importance", out["probe_importance"], flush=True)
    (RESULTS / args.name / "analysis.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
