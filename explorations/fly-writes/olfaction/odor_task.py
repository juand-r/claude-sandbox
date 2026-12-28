"""Odor identification by the FlyWire olfactory pathway, trained with the language model's code (27 December).

The network is the olfactory submatrix of the language model's wiring (data/W.npz, 5-synapse
cutoff, signs from transmitters): receptor neurons (ORNs), antennal lobe, mushroom body with APL,
MBONs, DANs, lateral horn. The neuron model, the kernels and the training step are FlyNet's,
unchanged. One trial = one "character": an odor is presented to the ORNs for K ticks from rest,
and the readout of the output neurons (Kenyon cells by default) must name the odor.

Odors: the `n_odors` DoOR odors measured on the most of the 47 FlyWire glomeruli that have data.
Each ORN is driven by its glomerulus's DoOR consensus response (missing values 0). A trial
draws a concentration factor c (log-uniform in [1/conc, conc]) and noise:
    drive = drive_scale * max(0, c * r_odor * (1 + noise * N(0,1)) + noise_add * N(0,1)),
independently per ORN (so ORNs of one glomerulus differ, as single receptor neurons do).
The receptor drive is fixed data, never trained.

data=wang instead uses the task of Wang et al. 2021 (Neuron): each odor is a random vector of
receptor activations, Uniform(0, 1) per glomerulus (here the 53 FlyWire ORN types; ORNs of one
glomerulus share the value); 2 * n_classes random prototypes, two per class; an odor's class is
that of its nearest prototype. Every training trial is a new odor; the test set is fixed. Their
paper uses 50 receptors and 100 classes; our readout holds at most 96 classes.

Settings (key=value on the command line):
  mode      readout (only the readout trains: the brain as a fixed reservoir) or full (theta,
            bias and rho train too, with the language model's optimiser settings)
  out       KC, MBON or PN: which neurons the readout sees
  kc_bias   starting bias of Kenyon cells only (0 in the language model)
  g_kc, g_apl  class gains of KCs and APL (strengths into them sum to the gain; 2 in the language model)
  fit_kc    1: before training, set the KC bias by bisection so 6% of olfactory KCs respond
            (rate > 1e-3) on 512 trials from the task's own input distribution (as calib.py)
  drive_offset  added to every receptor drive (Wang task in spikes: scale 2.5, offset 0.08 means
            8 + 250 v spikes/s times 0.01, the calibration's units)
  apl       1, or 0 to silence APL's output
  wiring    fly; degree (degree-preserving shuffle of the whole submatrix, run.rewire); or pnkc
            (degree-preserving shuffle of the PN-to-KC block only, the Caron et al. 2013 null)
  steps, K, n_odors, noise, noise_add, conc, drive_scale, seed, lr, lr_io, lr_r0, eps
Writes results/olfaction/odor_<tag>.json with test accuracy, training curve and KC sparseness.

Usage: python olfaction/odor_task.py mode=readout out=KC kc_bias=0
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import scipy.sparse as sp
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from brain import load                       # noqa: E402
from model import FlyNet, readout            # noqa: E402
from run import rewire                       # noqa: E402

DOOR = os.path.join(HERE, "..", "data", "olfaction", "door_dl", "DoOR.data-master", "data")
OUT = os.path.join(HERE, "..", "results", "olfaction")
DEFAULTS = dict(data="door", n_classes=96, mode="readout", out="KC", kc_bias=0.0, g_kc=2.0, g_apl=2.0, fit_kc=0,
                drive_offset=0.0, apl=1, wiring="fly", steps=1000, K=8, n_odors=90,
                noise=0.3, noise_add=0.02, conc=2.0, drive_scale=1.0, seed=0, lr=3e-3, lr_io=1e-2, lr_r0=3e-2,
                eps=1e-8, clip=1.0, B=32, n_test=1024, gain=2.0)
OUTSTAGE = {"KC": "Kenyon_Cell", "MBON": "MBON", "PN": "ALPN"}
NON_OLF_KC = ("KCab-p", "KCg-d")       # KC types with almost no PN input (olfaction/anatomy.py)


def odor_table(glom_of_input, n_odors):
    """[n_odors, n_inputs] mean receptor response per odor; odors ranked by glomeruli measured."""
    resp = pd.read_csv(os.path.join(DOOR, "door_response_matrix.csv"), sep=";", index_col=0).drop(index="SFR")
    m = pd.read_csv(os.path.join(DOOR, "door_mappings.csv"), sep=";")
    m = m[m.receptor.isin(resp.columns) & m.glomerulus.notna()]
    by_glom = {}
    for rec, g in zip(m.receptor, m.glomerulus):
        by_glom.setdefault(g, []).append(rec)
    gloms = sorted(set(g for g in glom_of_input if g) & set(by_glom))
    G = pd.DataFrame({g: resp[by_glom[g]].mean(axis=1) for g in gloms})
    G = G.loc[G.notna().sum(axis=1).sort_values(ascending=False, kind="stable").index[:n_odors]].fillna(0.0)
    X = np.zeros((len(G), len(glom_of_input)), np.float32)
    for j, g in enumerate(glom_of_input):
        if g in G:
            X[:, j] = G[g].to_numpy()
    return X, list(G.index)


def subnetwork(wiring="fly", seed=0, cutoff=5, ln_inh=0):
    """The olfactory submatrix of the language model's wiring, its neuron table, stages and ORN indices.
    ln_inh=1: local neurons (ALLN) with no transmitter label are made inhibitory (the language model's
    sign rule makes every unlabelled neuron excitatory; 150 of 427 ALLNs are unlabelled)."""
    W, nr = load(cutoff)
    o = pd.read_pickle(os.path.join(HERE, "..", "data", "olfaction", "neurons.pkl"))
    sub = pd.Series(np.arange(len(nr)), index=nr.root_id)[o.root_id].to_numpy()
    stage = o.stage.to_numpy()
    Ws = W[sub][:, sub].tocsr()
    if int(ln_inh):
        flip = np.where((stage == "ALLN") & o.nt_type.isna().to_numpy(), -1.0, 1.0).astype(np.float32)
        Ws = (Ws @ sp.diags(flip)).tocsr()
    inputs = np.flatnonzero(stage == "olfactory")
    if wiring == "pnkc":                          # shuffle presynaptic PNs among PN->KC edges; sign follows the new PN
        C = Ws.tocoo()
        sgn = np.ones(Ws.shape[0], np.float32)
        sgn[C.col[C.data < 0]] = -1
        m = (stage[C.row] == "Kenyon_Cell") & (stage[C.col] == "ALPN")
        col = C.col.copy()
        col[m] = np.random.default_rng(1000 + int(seed)).permutation(col[m])
        Ws = sp.coo_matrix((np.abs(C.data) * sgn[col], (C.row, col)), shape=Ws.shape).tocsr()
    elif wiring != "fly":
        Ws = rewire(Ws, wiring, int(seed), inputs=inputs)
    return Ws, o.reset_index(drop=True), stage, inputs


def build(cfg):
    Ws, o, stage, inputs = subnetwork(cfg["wiring"], cfg["seed"])
    if not int(cfg["apl"]):
        keep = ~np.isin(Ws.tocoo().col, np.flatnonzero(stage == "APL"))
        C = Ws.tocoo()
        Ws = type(C)((C.data[keep], (C.row[keep], C.col[keep])), shape=Ws.shape).tocsr()
    glom = [t[4:] if isinstance(t, str) and t.startswith("ORN_") else None for t in o.primary_type.to_numpy()[inputs]]
    if cfg["data"] == "wang":
        gl = sorted(set(g for g in glom if g))
        X = np.array([gl.index(g) if g else -1 for g in glom])          # glomerulus index of each ORN (-1: untyped)
        odors = gl
    else:
        X, odors = odor_table(glom, int(cfg["n_odors"]))
    outs = np.flatnonzero(stage == OUTSTAGE[cfg["out"]])
    net = FlyNet(Ws, inputs, outs, gain=cfg["gain"], B=int(cfg["B"]), K=int(cfg["K"]), seed=int(cfg["seed"]))
    bias = net.p["bias"].numpy()
    bias[stage == "Kenyon_Cell"] = cfg["kc_bias"]
    net.p["bias"] = torch.from_numpy(bias.copy())
    row = np.repeat(np.arange(net.n), np.diff(net.ptr))
    shift = np.zeros(net.n, np.float32)
    shift[stage == "Kenyon_Cell"] = np.log(cfg["g_kc"] / cfg["gain"])
    shift[stage == "APL"] = np.log(cfg["g_apl"] / cfg["gain"])
    net.p["theta"] = net.p["theta"] + torch.from_numpy(shift[row])
    net.olf_kc = (stage == "Kenyon_Cell") & ~np.isin(o.primary_type.to_numpy(), NON_OLF_KC)
    return net, X, odors, stage


def fit_kc_bias(net, X, cfg, stage, protos, target=0.06, n=512):
    """Bisection on the (uniform) KC bias so `target` of olfactory KCs respond on task trials."""
    _, drives = trials(X, n, np.random.default_rng(555), cfg, protos)
    def active(b):
        bias = net.p["bias"].numpy().copy()
        bias[stage == "Kenyon_Cell"] = b
        net.p["bias"] = torch.from_numpy(bias)
        R = np.concatenate([forward(net, drives[s:s + net.B]).T for s in range(0, n, net.B)])
        return float((R[:, net.olf_kc] > 1e-3).mean())
    lo, hi = -10.0, 0.0
    assert active(hi) > target
    for _ in range(18):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if active(mid) <= target else (lo, mid)     # too sparse: raise the bias
    b = (lo + hi) / 2
    print(f"fitted KC bias {b:.4f}: {active(b):.4f} of olfactory KCs active", flush=True)
    return b


def wang_trials(G, n, rng, cfg, protos):
    """Wang et al. 2021 odors: random per-glomerulus activations; class of the nearest prototype."""
    v = rng.random((n, G.max() + 1)).astype(np.float32)
    cls = (((v[:, None, :] - protos[None]) ** 2).sum(-1).argmin(1) // 2)
    d = np.where(G[None] >= 0, v[:, np.maximum(G, 0)], 0.0)
    d = d * (1 + cfg["noise"] * rng.standard_normal(d.shape))
    return cls, (cfg["drive_scale"] * np.maximum(d, 0) + cfg["drive_offset"]).astype(np.float32)


def trials(X, n, rng, cfg, protos=None):
    """n trials: odor ids (or classes) and their [n, n_inputs] receptor drives."""
    if cfg["data"] == "wang":
        return wang_trials(X, n, rng, cfg, protos)
    ids = rng.integers(0, len(X), n)
    c = np.exp(rng.uniform(-np.log(cfg["conc"]), np.log(cfg["conc"]), n))[:, None]
    d = c * X[ids] * (1 + cfg["noise"] * rng.standard_normal(X[ids].shape)) + cfg["noise_add"] * rng.standard_normal(X[ids].shape)
    return ids, (cfg["drive_scale"] * np.maximum(d, 0)).astype(np.float32)


def forward(net, drives, return_change=False):
    """Rates of all neurons after K ticks from rest, for up to B trials. Returns [n, len(drives)];
    with return_change, also the largest absolute change of any rate in the last tick."""
    B = net.B
    E = np.zeros((B + 1, drives.shape[1]), np.float32)
    E[1:len(drives) + 1] = drives
    cidx = (np.arange(1, B + 1) * E.shape[1]).astype(np.int32)
    w, _, a = net._weights()
    cur, nxt = np.zeros((net.n, B), np.float32), np.empty((net.n, B), np.float32)
    for _ in range(net.K):
        net._tick(w, a, E, cidx, cur, nxt)
        cur, nxt = nxt, cur
    if return_change:
        return cur[:, :len(drives)], float(np.abs(cur - nxt)[:, :len(drives)].max())
    return cur[:, :len(drives)]


def evaluate(net, X, cfg, stage, protos=None):
    rng = np.random.default_rng(12345)
    ids, drives = trials(X, int(cfg["n_test"]), rng, cfg, protos)
    n_cls = int(cfg["n_classes"]) if cfg["data"] == "wang" else len(X)
    correct, kc_on, kc_on3, rates_kc = 0, [], [], []
    for s in range(0, len(ids), net.B):
        r = forward(net, drives[s:s + net.B])
        with torch.no_grad():
            logits = readout(torch.from_numpy(r[net.outputs].T.copy()), net.p["R"], net.p["r0"]).numpy()
        pred = logits[:, 1:n_cls + 1].argmax(1)                    # classes 1..n_cls
        correct += int((pred == ids[s:s + net.B]).sum())
        k = r[stage == "Kenyon_Cell"]
        kc_on.append((k > 0.01).mean(0))
        kc_on3.append((r[net.olf_kc] > 1e-3).mean(0))
        rates_kc.append(k.T)
    rk = np.concatenate(rates_kc)
    sp = 1 - (rk.mean(1) ** 2) / np.maximum((rk ** 2).mean(1), 1e-30)          # Treves-Rolls population sparseness
    on = np.concatenate(kc_on)
    return {"accuracy": correct / len(ids), "chance": 1 / n_cls, "kc_share_active_mean": float(on.mean()),
            "kc_share_active_q10_q90": [float(np.quantile(on, 0.1)), float(np.quantile(on, 0.9))],
            "olf_kc_share_above_1e-3": float(np.concatenate(kc_on3).mean()),
            "kc_population_sparseness_treves_rolls_mean": float(sp.mean())}


def main(cfg):
    torch.manual_seed(int(cfg["seed"]))
    net, X, odors, stage = build(cfg)
    rng = np.random.default_rng(int(cfg["seed"]))
    protos = None
    if cfg["data"] == "wang":
        assert 2 * int(cfg["n_classes"]) and int(cfg["n_classes"]) <= 96
        protos = np.random.default_rng(777).random((2 * int(cfg["n_classes"]), X.max() + 1)).astype(np.float32)
    readout_only = cfg["mode"] == "readout"
    net.readout_only = readout_only
    trained = ["R", "r0"] if readout_only else ["theta", "bias", "rho", "R", "r0"]
    scale = {"R": cfg["lr_io"] / cfg["lr"], "r0": cfg["lr_r0"] / cfg["lr"]}
    if int(cfg["fit_kc"]):                          # before the optimiser: fitting replaces the bias tensor
        cfg["kc_bias"] = fit_kc_bias(net, X, cfg, stage, protos)
    opt = torch.optim.Adam([{"params": [net.p[k]], "name": k, "scale": scale.get(k, 1.0)} for k in trained],
                           lr=cfg["lr"], eps=cfg["eps"])
    res = {"cfg": cfg, "odors": odors, "start": evaluate(net, X, cfg, stage, protos), "curve": []}
    print("start", json.dumps(res["start"]), flush=True)
    t0 = time.time()
    for step in range(1, int(cfg["steps"]) + 1):
        ids, drives = trials(X, net.B, rng, cfg, protos)
        E = np.zeros((net.B + 1, drives.shape[1]), np.float32)
        E[1:] = drives
        net.p["E"] = torch.from_numpy(E)
        chars = np.stack([np.arange(1, net.B + 1), ids + 1])          # input: trial row; target: odor class
        net.state = np.zeros_like(net.state)
        for g in opt.param_groups:
            g["lr"] = cfg["lr"] * g["scale"] * min(1.0, step / 100)
        loss = net.train_step(chars)
        params = [net.p[k] for k in trained]
        gn = float(torch.sqrt(sum((p.grad.float() ** 2).sum() for p in params)))
        if gn > cfg["clip"]:
            for p in params:
                p.grad.mul_(cfg["clip"] / gn)
        opt.step()
        if step % 100 == 0 or step == int(cfg["steps"]):
            ev = evaluate(net, X, cfg, stage, protos)
            ev |= {"step": step, "train_loss_nats": loss, "grad": gn, "sec": round(time.time() - t0, 1)}
            res["curve"].append(ev)
            print(json.dumps(ev), flush=True)
    res["final"] = res["curve"][-1]
    os.makedirs(OUT, exist_ok=True)
    keys = ["data", "mode", "out", "kc_bias", "g_kc", "g_apl", "fit_kc", "apl", "wiring", "steps", "noise", "lr_io", "eps", "seed"]
    tag = "_".join(f"{k}{cfg[k]}" for k in keys)
    json.dump(res, open(os.path.join(OUT, f"odor_{tag}.json"), "w"), indent=1)


if __name__ == "__main__":
    cfg = dict(DEFAULTS)
    for kv in sys.argv[1:]:
        k, v = kv.split("=")
        assert k in cfg, f"unknown setting {k}"
        cfg[k] = v if isinstance(DEFAULTS[k], str) else type(DEFAULTS[k])(float(v))
    main(cfg)
