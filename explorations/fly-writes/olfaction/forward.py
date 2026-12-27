"""Real odors through the olfactory part of the language model's network, untrained (27 December).

The question: with the language model's own neuron equations, kernel (FlyNet, flycore.cpp) and
starting settings (strengths proportional to synapse counts, summing to `gain` per neuron; bias
0; leak 0.5 per tick; the 5-synapse cutoff of data/W.npz), what do receptor neurons, projection
neurons and Kenyon cells do when the receptors are driven by measured odor responses?

The network is the olfactory submatrix of W: receptor neurons (ORNs), antennal-lobe neurons
(PNs, LNs and the rest), Kenyon cells, APL, MBONs, DANs and lateral-horn neurons, with every
connection among them. Inputs go to the ORNs only. Each odor drives each ORN by the DoOR
consensus response of its glomerulus (0-1; ORNs of glomeruli without data get 0), times `drive`.
An odor is held for `ticks` ticks from a zero state, and the rates at the last tick are reported.

Reported per stage: the share of neurons above `thr`, and for KCs the population sparseness
(share of KCs above thr, per odor) and how often each KC responds across odors (lifetime).

Odors are kept if measured on at least `cover` of the glomeruli with data; missing entries are 0.

Usage: python olfaction/forward.py [gain=2] [drive=1] [ticks=12] [thr=0.01] [apl=1] [bias=0] [cover=0.5]
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from brain import load                       # noqa: E402
from model import FlyNet                     # noqa: E402

DOOR = os.path.join(HERE, "..", "data", "olfaction", "door_dl", "DoOR.data-master", "data")
OUT = os.path.join(HERE, "..", "results", "olfaction")
STAGES = ["olfactory", "ALPN", "ALLN", "Kenyon_Cell", "APL", "MBON", "LHLN"]


def odor_matrix(glom_of_input, cover):
    """[n_odors, n_inputs] drive from the DoOR consensus matrix, and the odor names used."""
    resp = pd.read_csv(os.path.join(DOOR, "door_response_matrix.csv"), sep=";", index_col=0)
    resp = resp.drop(index="SFR")
    m = pd.read_csv(os.path.join(DOOR, "door_mappings.csv"), sep=";")
    m = m[m.receptor.isin(resp.columns) & m.glomerulus.notna()]
    by_glom = {}
    for rec, g in zip(m.receptor, m.glomerulus):
        by_glom.setdefault(g, []).append(rec)
    gloms = sorted(set(g for g in glom_of_input if g) & set(by_glom))
    G = pd.DataFrame({g: resp[by_glom[g]].mean(axis=1) for g in gloms})   # mean if several receptors map to one glomerulus
    keep = G.notna().sum(axis=1) >= cover * len(gloms)                   # odors measured on enough glomeruli
    G = G[keep].fillna(0.0)
    X = np.zeros((len(G), len(glom_of_input)), np.float32)
    for j, g in enumerate(glom_of_input):
        if g in G:
            X[:, j] = G[g].to_numpy()
    return X, list(G.index), gloms


def main(gain=2.0, drive=1.0, ticks=12, thr=0.01, apl=1.0, bias=0.0, cover=0.5):
    W, nr = load(5)
    o = pd.read_pickle(os.path.join(HERE, "..", "data", "olfaction", "neurons.pkl"))
    idx = pd.Series(np.arange(len(nr)), index=nr.root_id)
    sub = idx[o.root_id].to_numpy()
    stage = o.stage.to_numpy()
    Ws = W[sub][:, sub].tocsr()
    if not apl:                                   # silence APL's output
        a = np.flatnonzero(stage == "APL")
        Ws = Ws.tolil()
        Ws[:, a] = 0
        Ws = Ws.tocsr()
        Ws.eliminate_zeros()
    inputs = np.flatnonzero(stage == "olfactory")
    glom = [t[4:] if isinstance(t, str) and t.startswith("ORN_") else None for t in o.primary_type.to_numpy()[inputs]]
    X, odors, gloms = odor_matrix(glom, cover)
    B = 16
    net = FlyNet(Ws, inputs, np.flatnonzero(stage == "Kenyon_Cell"), gain=gain, B=B, K=1, seed=0, bias0=bias)
    E = np.ascontiguousarray(drive * X, dtype=np.float32)
    w, _, a = net._weights()
    rates = np.zeros((len(odors), net.n), np.float32)
    for s in range(0, len(odors), B):
        ids = np.arange(s, min(s + B, len(odors)))
        cidx = np.zeros(B, np.int32)
        cidx[: len(ids)] = ids * E.shape[1]
        cur, nxt = np.zeros((net.n, B), np.float32), np.empty((net.n, B), np.float32)
        for _ in range(ticks):
            net._tick(w, a, E, cidx, cur, nxt)
            cur, nxt = nxt, cur
        rates[ids] = cur[:, : len(ids)].T
    res = {"settings": {"gain": gain, "drive": drive, "ticks": ticks, "thr": thr, "apl": apl, "bias": bias, "cover": cover},
           "n_odors": len(odors), "glomeruli_with_data": len(gloms), "stages": {}}
    for st in STAGES:
        m = stage == st
        r = rates[:, m]
        on = r > thr
        res["stages"][st] = {"n": int(m.sum()), "share_above_thr_mean": float(on.mean()),
                             "share_above_thr_q10_q90": [float(np.quantile(on.mean(1), q)) for q in (0.1, 0.9)],
                             "never_above_thr": float((~on.any(0)).mean()),
                             "mean_rate": float(r.mean()), "max_rate": float(r.max())}
    kc = rates[:, stage == "Kenyon_Cell"]
    pn = rates[:, stage == "ALPN"]
    orn = rates[:, inputs]
    corr = lambda Z: float(np.nanmean(np.corrcoef(Z)[np.triu_indices(len(Z), 1)]))
    res["mean_odor_pair_correlation"] = {"ORN": corr(orn), "PN": corr(pn), "KC": corr(kc)}
    print(json.dumps(res["settings"]), f"{len(odors)} odors, {len(gloms)} glomeruli with data")
    for st, v in res["stages"].items():
        print(f"  {st:12s} n={v['n']:5d}  share>thr {v['share_above_thr_mean']:.3f} "
              f"(10-90% over odors {v['share_above_thr_q10_q90'][0]:.3f}-{v['share_above_thr_q10_q90'][1]:.3f})  "
              f"never {v['never_above_thr']:.3f}  mean {v['mean_rate']:.4f}  max {v['max_rate']:.3f}")
    print("  mean correlation between odor pairs:", {k: round(v, 3) for k, v in res["mean_odor_pair_correlation"].items()})
    os.makedirs(OUT, exist_ok=True)
    tag = "_".join(f"{k}{v}" for k, v in res["settings"].items())
    json.dump(res, open(os.path.join(OUT, f"forward_{tag}.json"), "w"), indent=1)
    return res


if __name__ == "__main__":
    kw = {k: float(v) for k, v in (a.split("=") for a in sys.argv[1:])}
    if "ticks" in kw:
        kw["ticks"] = int(kw["ticks"])
    main(**kw)
