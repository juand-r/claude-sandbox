"""Stage A of the olfactory model (27 December): class gains and thresholds against physiology.

Model. The olfactory submatrix of the language model's wiring (odor_task.subnetwork), run with
FlyNet's forward kernel: u_i = sum_j w_ij x_j + b_i (+ receptor drive for ORNs), y = r/(1+r) with
r = max(u, 0), x <- x + 0.5 (y - x), `ticks` ticks from rest. Strengths are the language model's,
|w_ij| = 2 count_ij / (total input count of i), times a gain per postsynaptic class; signs from
predicted transmitters. Biases are per class (threshold = -bias). Only class-level numbers are set.

Receptor drive: u_ORN gets `scale` x (absolute rate in spikes/s).
  door    DoOR consensus value v (0-1) mapped to 8 + 250 (v - sfr)/(1 - sfr) spikes/s, clipped at
          0, where sfr is that unit's spontaneous-rate value in the matrix. Glomeruli without data
          and missing entries are at 8 spikes/s, the resting rate. The 8 and 250 follow the
          synthesis (docs/olfaction_lit.md 5.3); the linear map is my assumption.
  hallem  Hallem and Carlson 2006 columns inside DoOR: spontaneous row + response, clipped at 0.
          Assumed spikes/s and change from spontaneous; not confirmed from the paper, and 3 of 24
          receptors have a response below minus their spontaneous rate. Other glomeruli at 8.

Checks, with targets from docs/olfaction_lit.md section 5.7 (sources named there):
  kc_active      mean share of olfactory KCs (KCab-p and KCg-d excluded) with rate > EPS per odor;
                 0.06 +/- 0.05 (Turner et al. 2008). The KC bias is fitted to hit 0.06.
  kc_lifetime    mean share of odors a KC responds to; 0.06 +/- 0.12
  kc_silent      share of KCs responding to no odor; small (33% was a failure in Kennedy 2019)
  apl_off_ratio  kc_active with APL output removed, divided by kc_active; about 2 (Lin et al. 2014)
  sep_kc_gt_orn  share of odor pairs whose angular separation 1 - cos is larger in KC rates than in
                 ORN responses (glomerulus means of the change from blank, glomeruli with data);
                 24/28 = 0.86 (Turner et al. 2008, Fig. 5, 1 - cos as there). A pair with a silent
                 KC vector counts as not separated.
  pn_broader     share of glomeruli whose uniglomerular PNs have lower lifetime sparseness than
                 their ORNs (rectified change from blank); 1.0, 7 of 7 (Bhandawat et al. 2007)
  ln_disinhibit  share of responding (PN, odor) pairs whose response grows with LN output removed;
                 most: 18/20 and 13/20 odors in two glomeruli (Olsen and Wilson 2008)
  pc1_orn/pc1_pn first principal component's share of variance of glomerulus responses across
                 odors; 0.54 and 0.51 (Bhandawat et al. 2007)

KC thresholds: percell=0 one bias for all KCs, fitted so TARGET_KC are active; percell=1 per-cell
fixed point with APL on (overshoots; kept for the record); percell=2 per-cell thresholds with APL
removed so each KC fires for 2 x TARGET_KC of odors, then the APL gain fitted so TARGET_KC are
active (Kennedy 2019's procedure; apl_off_ratio is then 2 by construction).

Usage: python olfaction/calib.py [data=door] [g_kc=2] [g_apl=2] [scale=0.01] [ticks=20] [percell=0]
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import odor_task as ot                       # noqa: E402
from anatomy import glom_of_orn, glom_of_upn  # noqa: E402
from model import FlyNet                     # noqa: E402

DOOR = ot.DOOR
OUT = os.path.join(HERE, "..", "results", "olfaction")
EPS = 1e-3                 # a KC "responds" if its rate exceeds this (rates are 0 below threshold)
REST = 8.0                 # spikes/s for receptors without data
DOOR_MAX = 250.0           # spikes/s above rest at DoOR value 1
TARGET_KC = 0.06
PN_RESP = 0.01             # a PN-odor pair counts as responding if its change from blank exceeds this
NON_OLF_KC = ("KCab-p", "KCg-d")


def door_rates(gloms):
    """[n_odors, len(gloms)] spikes/s from the DoOR consensus; odors measured on >= half the glomeruli."""
    resp = pd.read_csv(os.path.join(DOOR, "door_response_matrix.csv"), sep=";", index_col=0)
    sfr = resp.loc["SFR"]
    resp = resp.drop(index="SFR")
    m = pd.read_csv(os.path.join(DOOR, "door_mappings.csv"), sep=";")
    m = m[m.receptor.isin(resp.columns) & m.glomerulus.isin(gloms)]
    cols = {}
    for rec, g in zip(m.receptor, m.glomerulus):
        cols.setdefault(g, []).append(rec)
    rate = pd.DataFrame({g: (REST + DOOR_MAX * (resp[r] - sfr[r]) / (1 - sfr[r])).mean(axis=1) for g, r in cols.items()})
    rate = rate[rate.notna().sum(axis=1) >= 0.5 * len(cols)]
    full = pd.DataFrame(REST, index=rate.index, columns=gloms)
    full[rate.columns] = rate.fillna(REST)
    blank = pd.Series(REST, index=gloms)
    return full.clip(lower=0), blank, sorted(cols)


def hallem_rates(gloms):
    """[110, len(gloms)] spikes/s from the Hallem.2006.EN columns; other glomeruli at REST."""
    m = pd.read_csv(os.path.join(DOOR, "door_mappings.csv"), sep=";")
    m = m[m.glomerulus.isin(gloms)]
    cols, sfr = {}, {}
    for rec, g in zip(m.receptor, m.glomerulus):
        f = os.path.join(DOOR, f"{rec}.csv")
        if not os.path.exists(f):
            continue
        t = pd.read_csv(f, sep=";")                    # data rows carry an extra leading row number: pandas uses it as index
        if "Hallem.2006.EN" not in t.columns:
            continue
        assert g not in cols, f"two Hallem receptors map to {g}"
        is_sfr = t["Name"] == "sfr"
        sfr[g] = float(t.loc[is_sfr, "Hallem.2006.EN"].iloc[0])
        v = t.loc[~is_sfr].dropna(subset=["Hallem.2006.EN"])
        cols[g] = pd.Series(v["Hallem.2006.EN"].astype(float).to_numpy(), index=v["InChIKey"])
    rate = pd.DataFrame({g: sfr[g] + v for g, v in cols.items()})
    assert rate.notna().all().all() and len(rate) == 110, rate.shape
    full = pd.DataFrame(REST, index=rate.index, columns=gloms)
    full[rate.columns] = rate
    blank = pd.Series(REST, index=gloms)
    blank[list(sfr)] = pd.Series(sfr)
    return full.clip(lower=0), blank, sorted(cols)


class Model:
    """FlyNet on the olfactory submatrix with class gains, class biases and output lesions."""

    def __init__(self, g, b, ticks, wiring="fly", seed=0, ln_inh=0):
        Ws, o, stage, inputs = ot.subnetwork(wiring, seed, ln_inh=ln_inh)
        self.o, self.stage, self.inputs = o, stage, inputs
        self.net = FlyNet(Ws, inputs, np.flatnonzero(stage == "Kenyon_Cell"), gain=2.0, B=32, K=ticks, seed=seed)
        self.row = np.repeat(np.arange(self.net.n), np.diff(self.net.ptr))
        self.theta0 = self.net.p["theta"].clone()
        self.sign0 = self.net.sign.copy()
        self.set(g, b)

    def set(self, g, b, lesion=()):
        """g, b: {stage: gain or bias}; unnamed stages keep gain 2 and bias 0. lesion: stages whose output is removed."""
        shift = np.zeros(self.net.n, np.float32)
        bias = np.zeros(self.net.n, np.float32)
        for st, v in g.items():
            shift[self.stage == st] = np.log(v / 2.0)
        for st, v in b.items():
            if np.ndim(v):
                bias[self.stage == st] = v           # a per-cell vector
            else:
                bias[self.stage == st] = float(v)
        self.net.p["theta"] = self.theta0 + torch.from_numpy(shift[self.row])
        self.net.p["bias"] = torch.from_numpy(bias)
        self.net.sign = self.sign0.copy()
        for st in lesion:
            self.net.sign[np.isin(self.net.col, np.flatnonzero(self.stage == st))] = 0.0

    def input_sum(self, r):
        """sum_j w_ij x_j for rates r [n_odors, n]: each neuron's input before its bias."""
        import scipy.sparse as sp
        w, _, _ = self.net._weights()
        W = sp.csr_matrix((w, self.net.col, self.net.ptr), shape=(self.net.n, self.net.n))
        return np.asarray(W @ r.T).T

    def rates(self, drive):
        """drive [n_odors, n_inputs] (already scaled). Returns [n_odors, n] rates and the last-tick change."""
        out, ch = [], 0.0
        for s in range(0, len(drive), self.net.B):
            r, c = ot.forward(self.net, np.ascontiguousarray(drive[s:s + self.net.B]), return_change=True)
            out.append(r.T)
            ch = max(ch, c)
        return np.concatenate(out), ch


def tr_sparseness(R, axis):
    """Treves-Rolls sparseness of non-negative responses along `axis` (1 = sparse, 0 = uniform)."""
    n = R.shape[axis]
    m1, m2 = R.mean(axis), (R ** 2).mean(axis)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (1 - m1 ** 2 / m2) / (1 - 1 / n)


def ang_sep(A):
    """1 - cos between rows of A, for all pairs i < j (nan where a row is all zero)."""
    nrm = np.linalg.norm(A, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        C = (A @ A.T) / np.outer(nrm, nrm)
    return 1 - C[np.triu_indices(len(A), 1)]


def pc1_share(X):
    Xc = X - X.mean(0)
    s = np.linalg.svd(Xc, compute_uv=False) ** 2
    return float(s[0] / s.sum())


def main(data="door", g_kc=2.0, g_apl=2.0, scale=0.01, ticks=20, percell=0, wiring="fly", seed=0, ln_inh=0):
    model = Model({}, {}, int(ticks), wiring, seed, ln_inh)
    o, stage, inputs = model.o, model.stage, model.inputs
    orn_glom = np.array([glom_of_orn(t) for t in o.primary_type.to_numpy()[inputs]], dtype=object)
    gloms = sorted(set(g for g in orn_glom if g))
    R, blank, with_data = (door_rates if data == "door" else hallem_rates)(gloms)
    col = {g: i for i, g in enumerate(gloms)}
    idx = np.array([col.get(g, -1) for g in orn_glom])
    def to_drive(table):
        X = np.asarray(table, np.float32).reshape(-1, len(gloms))
        D = np.where(idx[None] >= 0, X[:, np.maximum(idx, 0)], REST)
        return (scale * D).astype(np.float32)
    D, Db = to_drive(R), to_drive(blank)
    kc = (stage == "Kenyon_Cell") & ~np.isin(o.primary_type.to_numpy(), NON_OLF_KC)
    is_kc = stage == "Kenyon_Cell"
    pn_glom = np.array([glom_of_upn(t) if s == "ALPN" else None for t, s in zip(o.primary_type, stage)], dtype=object)
    g = {"Kenyon_Cell": g_kc, "APL": g_apl}

    def kc_active(b_kc, lesion=()):
        model.set(g, {"Kenyon_Cell": b_kc}, lesion)
        r, _ = model.rates(D)
        return float((r[:, kc] > EPS).mean())

    lo, hi = -5.0, 0.0                              # bisection on the KC bias for the sparseness target
    assert kc_active(hi) > TARGET_KC, "KCs already sparser than the target at bias 0"
    for _ in range(18):
        mid = (lo + hi) / 2
        if kc_active(mid) > TARGET_KC:
            hi = mid
        else:
            lo = mid
    b_kc = (lo + hi) / 2
    b = {"Kenyon_Cell": b_kc}
    if int(percell) == 1:                            # per-cell thresholds, APL on: each KC fires for TARGET_KC of odors
        bv = np.full(int(is_kc.sum()), b_kc, np.float32)   # (a fixed point that overshoots: kept for the record)
        for it in range(8):
            model.set(g, {"Kenyon_Cell": bv})
            r, _ = model.rates(D)
            u = model.input_sum(r)[:, is_kc]         # each KC's input before its bias, per odor
            bv = (-np.quantile(u, 1 - TARGET_KC, axis=0)).astype(np.float32)
        b = {"Kenyon_Cell": bv}
    elif int(percell) == 2:                          # Kennedy 2019 style: per-cell thresholds with APL removed so
        bv = np.full(int(is_kc.sum()), b_kc, np.float32)   # each KC fires for 2 x TARGET_KC of odors, then the APL
        for it in range(4):                          # gain is set so that TARGET_KC of KCs are active with APL
            model.set(g, {"Kenyon_Cell": bv}, ("APL",))
            r, _ = model.rates(D)
            u = model.input_sum(r)[:, is_kc]
            bv = (-np.quantile(u, 1 - 2 * TARGET_KC, axis=0)).astype(np.float32)
        b = {"Kenyon_Cell": bv}
        lo, hi = np.log(0.1), np.log(1e4)
        for _ in range(16):
            mid = (lo + hi) / 2
            g["APL"] = float(np.exp(mid))
            model.set(g, b)
            r, _ = model.rates(D)
            if (r[:, kc] > EPS).mean() > TARGET_KC:
                lo = mid
            else:
                hi = mid
        g["APL"] = float(np.exp((lo + hi) / 2))
    model.set(g, b)
    r, change = model.rates(D)
    rb, _ = model.rates(Db)
    model.set(g, b, ("APL",))
    r_apl, _ = model.rates(D)
    model.set(g, b, ("ALLN",))
    r_ln, _ = model.rates(D)
    rb_ln, _ = model.rates(Db)

    on = r[:, kc] > EPS
    res = {"settings": {"data": data, "g_kc": g_kc, "g_apl": g_apl, "scale": scale, "ticks": ticks,
                        "percell": int(percell), "wiring": wiring, "seed": seed, "ln_inh": int(ln_inh)}, "g_apl_used": g["APL"],
           "n_odors": len(D), "glomeruli_with_data": len(with_data), "kc_bias": b_kc if not int(percell) else
           {"mean": float(b["Kenyon_Cell"].mean()), "q10": float(np.quantile(b["Kenyon_Cell"], .1)), "q90": float(np.quantile(b["Kenyon_Cell"], .9))},
           "max_change_last_tick": change}
    res["kc_active"] = float(on.mean())
    res["kc_active_q10_q90"] = [float(np.quantile(on.mean(1), q)) for q in (0.1, 0.9)]
    res["kc_lifetime"] = float(on.mean(0).mean())
    res["kc_silent"] = float((~on.any(0)).mean())
    res["apl_off_ratio"] = float((r_apl[:, kc] > EPS).mean() / max(on.mean(), 1e-9))
    # antennal lobe, per glomerulus with data and at least one uniglomerular PN
    dr, dr_ln = r - rb[0], r_ln - rb_ln[0]
    orn_all = np.stack([dr[:, inputs[orn_glom == gl]].mean(1) for gl in with_data], 1)
    d_orn, d_kc = ang_sep(orn_all), ang_sep(r[:, kc])
    res["sep_kc_gt_orn"] = float(np.mean(np.nan_to_num(d_kc, nan=-1) > d_orn))
    res["sep_pairs_with_silent_kc_vector"] = float(np.isnan(d_kc).mean())
    res["sep_mean_orn_kc"] = [float(np.nanmean(d_orn)), float(np.nanmean(d_kc))]
    orn_g, pn_g, pn_g_ln, names = [], [], [], []
    for gl in with_data:
        pm = pn_glom == gl
        if not pm.any():
            continue
        om = np.zeros(model.net.n, bool)
        om[inputs[orn_glom == gl]] = True
        orn_g.append(dr[:, om].mean(1))
        pn_g.append(dr[:, pm].mean(1))
        pn_g_ln.append(dr_ln[:, pm].mean(1))
        names.append(gl)
    orn_g, pn_g, pn_g_ln = (np.array(x).T for x in (orn_g, pn_g, pn_g_ln))      # [odors, glomeruli]
    s_orn = tr_sparseness(np.maximum(orn_g, 0), 0)
    s_pn = tr_sparseness(np.maximum(pn_g, 0), 0)
    ok = np.isfinite(s_orn) & np.isfinite(s_pn)
    res["pn_broader"] = float(np.mean(s_pn[ok] < s_orn[ok]))
    res["pn_broader_glomeruli"] = int(ok.sum())
    resp = np.abs(pn_g) > PN_RESP
    res["ln_disinhibit"] = float(np.mean(pn_g_ln[resp] > pn_g[resp])) if resp.any() else None
    res["pn_pairs_responding"] = float(resp.mean())
    res["pc1_orn"], res["pc1_pn"] = pc1_share(orn_g), pc1_share(pn_g)
    res["pn_share_responding"] = float((np.abs(dr[:, stage == "ALPN"]) > PN_RESP).mean())
    print(json.dumps(res), flush=True)
    os.makedirs(OUT, exist_ok=True)
    tag = "_".join(f"{k}{v}" for k, v in res["settings"].items())
    json.dump(res, open(os.path.join(OUT, f"calib_{tag}.json"), "w"), indent=1)
    return res


if __name__ == "__main__":
    kw = {}
    for a in sys.argv[1:]:
        k, v = a.split("=")
        kw[k] = v if k in ("data", "wiring") else float(v)
    for k in ("ticks", "percell", "seed", "ln_inh"):
        if k in kw:
            kw[k] = int(kw[k])
    main(**kw)
