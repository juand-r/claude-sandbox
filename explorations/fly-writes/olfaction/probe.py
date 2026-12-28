"""How much odor-class information is in each layer, fitted properly (27 December).

FlyNet's own readout training on the Wang et al. task reached only 22% from KCs (results/olfaction/
grid2.log). This separates two causes: the representation (do the rates carry the class?) and the
training (does FlyNet's readout and optimiser extract it?). For a fixed set of Wang trials we
collect features and fit a softmax regression with L-BFGS to convergence (z-scored features; the
validation set picks the L2 penalty), then report test accuracy.

Features:
  glomeruli   the 53 receptor values themselves (the input)
  ORN, PN, KC, MBON   FlyNet rates after K ticks, FlyWire wiring, language-model settings
  textbook    a standard random-expansion model (Litwin-Kumar et al. 2017 style): n_kc units, each
              summing `claws` randomly chosen glomeruli with weight 1, minus a threshold set per
              trial so that a fraction `coding` of units is active (a stand-in for APL feedback
              inhibition), then ReLU.

Other key=value settings go to odor_task (e.g. g_kc=8 g_apl=8 fit_kc=1 drive_scale=2.5 drive_offset=0.08).

Usage: python olfaction/probe.py [n_train=10000] [coding=0.1] [claws=6] [kc_bias=0] [...]
"""
import json
import os
import sys

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import odor_task as ot                       # noqa: E402

OUT = os.path.join(HERE, "..", "results", "olfaction")


def fit(Xtr, ytr, evals, n_cls, l2s=(1e-5, 1e-4, 1e-3, 1e-2)):
    """Softmax regression by L-BFGS; the first evaluation set picks the penalty. Returns accuracies."""
    m, sd = Xtr.mean(0), Xtr.std(0)
    keep = sd > 1e-6
    z = lambda X: torch.from_numpy((X[:, keep] - m[keep]) / sd[keep])
    Z, ytr_t = z(Xtr), torch.from_numpy(ytr)
    E = [(z(X), y) for X, y in evals]
    best = None
    for l2 in l2s:
        A = torch.zeros(Z.shape[1], n_cls, requires_grad=True)
        c = torch.zeros(n_cls, requires_grad=True)
        opt = torch.optim.LBFGS([A, c], max_iter=300, history_size=20, line_search_fn="strong_wolfe")

        def f():
            opt.zero_grad()
            loss = torch.nn.functional.cross_entropy(Z @ A + c, ytr_t) + l2 * (A ** 2).sum()
            loss.backward()
            return loss
        opt.step(f)
        with torch.no_grad():
            acc = [float(((X @ A + c).argmax(1).numpy() == y).mean()) for X, y in E]
        if best is None or acc[0] > best[0]:
            best = acc + [l2]
    return {"val": best[0], "test": best[1], "l2": best[2], "features_used": int(keep.sum())}


def textbook(V, n_kc, claws, coding, rng):
    """Random expansion of glomerulus vectors V [n, G] with per-trial threshold at the coding level."""
    J = np.zeros((V.shape[1], n_kc), np.float32)
    for k in range(n_kc):
        J[rng.choice(V.shape[1], claws, replace=False), k] = 1.0
    H = V @ J
    th = np.quantile(H, 1 - coding, axis=1, keepdims=True)
    return np.maximum(H - th, 0)


def main(n_train=10000, coding=0.1, claws=6, n_val=2048, n_test=4096, **over):
    """over: odor_task settings (kc_bias, g_kc, g_apl, fit_kc, drive_scale, drive_offset, wiring, seed)."""
    cfg = dict(ot.DEFAULTS) | {"data": "wang", "noise": 0.0, "conc": 1.0} | over
    net, G, _, stage = ot.build(cfg)
    n_cls = int(cfg["n_classes"])
    protos = np.random.default_rng(777).random((2 * n_cls, G.max() + 1)).astype(np.float32)
    if int(cfg["fit_kc"]):
        cfg["kc_bias"] = ot.fit_kc_bias(net, G, cfg, stage, protos)
    kc_bias = cfg["kc_bias"]
    rng = np.random.default_rng(4242)
    sets = []
    for n in (n_train, n_val, n_test):
        v = rng.random((n, G.max() + 1)).astype(np.float32)
        y = (((v[:, None, :] - protos[None]) ** 2).sum(-1).argmin(1) // 2)
        sets.append((v, y))
    feats = {k: [] for k in ("glomeruli", "ORN", "PN", "KC", "MBON", "textbook")}
    trng = np.random.default_rng(99)
    J_seed = trng.integers(1 << 30)
    for v, y in sets:
        d = (cfg["drive_scale"] * np.where(G[None] >= 0, v[:, np.maximum(G, 0)], 0.0) + cfg["drive_offset"]).astype(np.float32)
        R = np.concatenate([ot.forward(net, d[s:s + net.B]).T for s in range(0, len(d), net.B)])
        feats["glomeruli"].append(v)
        for k, st in (("ORN", "olfactory"), ("PN", "ALPN"), ("KC", "Kenyon_Cell"), ("MBON", "MBON")):
            feats[k].append(R[:, stage == st])
        feats["textbook"].append(textbook(v, int((stage == "Kenyon_Cell").sum()), claws, coding, np.random.default_rng(J_seed)))
    res = {"n_train": n_train, "n_classes": n_cls, "kc_bias": kc_bias, "coding": coding, "claws": claws,
           "cfg": {k: cfg[k] for k in over} | {"kc_bias": kc_bias}, "fits": {}}
    kc_te = feats["KC"][2]
    res["flywire_kc_share_active"] = float((kc_te > 0.01).mean())
    res["flywire_olf_kc_share_above_1e-3"] = float((kc_te[:, net.olf_kc[stage == "Kenyon_Cell"]] > 1e-3).mean())
    print(f"FlyWire KC share active (rate > 0.01): {res['flywire_kc_share_active']:.3f}", flush=True)
    for k, (tr, va, te) in feats.items():
        r = fit(tr, sets[0][1], [(va, sets[1][1]), (te, sets[2][1])], n_cls)
        res["fits"][k] = r
        print(f"{k:10s} test {r['test']:.3f}  val {r['val']:.3f}  l2 {r['l2']:g}  features {r['features_used']}", flush=True)
    os.makedirs(OUT, exist_ok=True)
    tag = "_".join(f"{k}{v}" for k, v in sorted(over.items()))
    json.dump(res, open(os.path.join(OUT, f"probe_n{n_train}_coding{coding}_{tag}.json"), "w"), indent=1)


if __name__ == "__main__":
    kw = {k: (v if k == "wiring" else float(v)) for k, v in (a.split("=") for a in sys.argv[1:])}
    for k in ("n_train", "claws"):
        if k in kw:
            kw[k] = int(kw[k])
    main(**kw)
