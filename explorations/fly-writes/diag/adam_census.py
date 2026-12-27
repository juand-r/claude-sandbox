"""Census of the Adam state saved in a checkpoint (diagnosis experiment 1, 27 December).

For each trained parameter group: the share of elements whose second moment is exactly 0
(they never received a gradient), quantiles of sqrt(v) (the RMS of the clipped gradient over
roughly the last 1,000 steps) against Adam's eps, quantiles of |m|/sqrt(v) (how consistent the
gradient's sign is), and each group's share of the total squared gradient norm (which group
sets the clip). Also the share of neurons whose state is exactly 0 in the checkpoint's batch.

Usage: python diag/adam_census.py runs/fly/ckpt_6000.pt [more checkpoints]
"""
import sys
import numpy as np
import torch

Q = [0.01, 0.1, 0.5, 0.9, 0.99]


def census(path):
    d = torch.load(path, weights_only=False)
    o = d["opt"]
    names = [g["name"] for g in o["param_groups"]]
    eps = o["param_groups"][0]["eps"]
    print(f"\n== {path}: step {d['step']}, eps {eps:g}")
    tot = {n: float(o["state"][i]["exp_avg_sq"].double().sum()) for i, n in enumerate(names)}
    T = sum(tot.values())
    for i, n in enumerate(names):
        v = o["state"][i]["exp_avg_sq"].double().flatten().numpy()
        m = o["state"][i]["exp_avg"].double().flatten().numpy()
        rms = np.sqrt(v)
        live = v > 0
        snr = np.abs(m[live]) / rms[live]
        print(f"{n:6s} n={v.size:>9,}  never a gradient {np.mean(~live):6.1%}  share of squared norm {tot[n] / T:6.1%}")
        print(f"       sqrt(v) quantiles {', '.join(f'{x:.1e}' for x in np.quantile(rms, Q))};"
              f"  share below eps {np.mean(rms < eps):6.1%}, below 10 eps {np.mean(rms < 10 * eps):6.1%}")
        print(f"       |m|/sqrt(v) quantiles (elements with a gradient) {', '.join(f'{x:.2f}' for x in np.quantile(snr, Q))}")
    s = d["state"]
    print(f"state: share of neurons exactly 0 in every stream {np.mean((s == 0).all(1)):.1%}; "
          f"in the median stream {np.median((s == 0).mean(0)):.1%}")


for p in sys.argv[1:]:
    census(p)
