"""The untrained network's activity regime under different starting settings (27 December).

Forward passes only, from the starting parameters train.py would use (seed 0). For each setting:
  - the share of neurons with a mean rate above 0 and above 0.01, by synapses from the input
    neurons (1-6; "far" = more than 6 or unreached);
  - descending (output) neurons with a mean rate above 0.01;
  - memory: replace one character (position 60) in 8 held-out stories and measure how far the
    whole state moves, ||x' - x|| / ||x||, after each of the next 10 characters; and the same
    for the descending (output) neurons alone.

Usage: python diag/regime.py "gain=2" "gain=3,bias0=0.02" "leak_min=0.03" ...
Each argument is a comma-separated list of overrides of the defaults below.
"""
import json
import sys

import numpy as np
import torch

sys.path.insert(0, ".")
import evaluate
import tasks
from brain import load
from run import rewire
from model import BOS, FlyNet, encode

DEFAULTS = {"gain": 2.0, "bias0": 0.0, "leak0": 0.5, "leak_min": None, "wiring": "fly", "fast_io": 0.0}
POS, AFTER, N_STORIES, CHARS = 60, 10, 8, 120


def hops_from(W, inputs, max_hops=6):
    A = (W != 0).astype(np.float32).tocsr()
    hop = np.full(A.shape[0], max_hops + 1)
    hop[inputs] = 0
    frontier = np.zeros(A.shape[0], np.float32)
    frontier[inputs] = 1
    for k in range(1, max_hops + 1):
        new = (A @ frontier > 0) & (hop > max_hops)
        hop[new] = k
        frontier = new.astype(np.float32)
    return hop


def build(cfg, W, orn, dn, uni, hop):
    net = FlyNet(W, orn, dn, gain=cfg["gain"], B=16, K=3, seed=0, unigram=uni,
                 leak0=cfg["leak0"], bias0=cfg["bias0"])
    if cfg["leak_min"] is not None:               # as in train.py
        lo, hi = np.log(cfg["leak_min"]), np.log(cfg["leak0"])
        leak = np.exp(np.random.default_rng(0 + 777).uniform(lo, hi, net.n))
        if cfg["fast_io"]:                         # inputs, the neurons one synapse from them, and the outputs keep leak0
            fast = hop <= 1
            fast[dn] = True
            leak[fast] = cfg["leak0"]
        net.p["rho"] = torch.from_numpy(np.log(leak / (1 - leak)).astype(np.float32))
    return net


def measure(net, stories):
    """Mean rate per neuron over all characters, and the state distance after the replaced character."""
    alt = []
    for s in stories:
        c = "x" if s[POS] != "x" else "q"
        alt.append(s[:POS] + c + s[POS + 1:])
    seqs = [np.concatenate([[BOS], encode(s)]) for s in stories + alt]          # 16 = B
    w, _, a = net._weights()
    E = np.ascontiguousarray(net.p["E"].numpy())
    cur, nxt = np.zeros((net.n, net.B), np.float32), np.empty((net.n, net.B), np.float32)
    feed = np.stack(seqs, 1)
    total = np.zeros(net.n)
    dist, dist_dn = [], []
    for t in range(feed.shape[0]):
        cidx = (feed[t] * E.shape[1]).astype(np.int32)
        for _ in range(net.K):
            net._tick(w, a, E, cidx, cur, nxt)
            cur, nxt = nxt, cur
        total += cur[:, :N_STORIES].sum(1)
        k = t - (POS + 1)                          # characters since the replaced one (seqs start with BOS)
        if 0 <= k <= AFTER:
            x, y = cur[:, :N_STORIES], cur[:, N_STORIES:]
            rel = lambda u, v: float(np.median(np.linalg.norm(v - u, axis=0) / (np.linalg.norm(u, axis=0) + 1e-12)))
            dist.append(rel(x, y))
            dist_dn.append(rel(x[net.outputs], y[net.outputs]))
    return total / (feed.shape[0] * N_STORIES), dist, dist_dn


if __name__ == "__main__":
    W0, nr = load(5)
    orn = np.flatnonzero(((nr["class"] == "olfactory") & (nr.flow == "afferent")).to_numpy())
    dn = np.flatnonzero((nr.super_class == "descending").to_numpy())
    te = tasks.stories("test")
    stories = [s[:CHARS] for s in te if len(s) >= CHARS][:N_STORIES]
    uni = tasks.unigram()
    out = []
    for arg in sys.argv[1:]:
        cfg = dict(DEFAULTS)
        for kv in filter(None, arg.split(",")):
            k, v = kv.split("=")
            cfg[k] = v if k == "wiring" else float(v)
        W = rewire(W0.copy(), cfg["wiring"], 0, inputs=orn)
        hop = hops_from(W, orn)
        net = build(cfg, W, orn, dn, uni, hop)
        mean, dist, dist_dn = measure(net, stories)
        by_hop = {int(h): {"n": int((hop == h).sum()), "alive": float((mean[hop == h] > 0).mean()),
                           "above_0.01": float((mean[hop == h] > 0.01).mean()),
                           "median_rate_alive": float(np.median(mean[(hop == h) & (mean > 0)])) if ((hop == h) & (mean > 0)).any() else 0.0}
                  for h in range(1, 8)}
        rec = {"cfg": cfg, "alive": float((mean > 0).mean()), "dn_above_0.01": int((mean[dn] > 0.01).sum()),
               "dn_alive": int((mean[dn] > 0).sum()), "by_hop": by_hop, "memory": dist, "memory_dn": dist_dn}
        out.append(rec)
        print(arg, f"alive {rec['alive']:.3f}  DN alive {rec['dn_alive']}  DN>0.01 {rec['dn_above_0.01']}")
        print("   alive by hop 1-6, far:", " ".join(f"{by_hop[h]['alive']:.2f}" for h in range(1, 8)),
              " median rate:", " ".join(f"{by_hop[h]['median_rate_alive']:.0e}" for h in range(1, 8)))
        print("   state moved by the replaced character, k = 0..10:", " ".join(f"{d:.3f}" for d in dist))
        print("   output neurons only,                k = 0..10:", " ".join(f"{d:.3f}" for d in dist_dn), flush=True)
    json.dump(out, open("results/analysis/regime_latest.json", "w"), indent=1)
