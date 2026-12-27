"""Anatomy of the FlyWire olfactory pathway, for checking against the literature (27 December).

Reads data/olfaction/ (made by olfaction/extract.py) and prints, per side where it applies:
  - counts of receptor neurons (ORNs) and their glomerulus types, projection neurons (PNs,
    uniglomerular vs multiglomerular by name), local neurons, Kenyon cells (KCs) by class, APL,
    MBONs, DANs;
  - ORN-to-PN convergence: the share of each ORN type's synapses onto PNs that go to
    uniglomerular PNs of its own glomerulus;
  - PN-to-KC sampling: distinct PN inputs per KC at several synapse thresholds, and the share
    of PN-to-KC synapses in connections below 5 synapses (dropped by the language model's cutoff);
  - the KC-APL loop: synapses in each direction and the share of KCs on each side of it.
Writes results/olfaction/anatomy.json.

Usage: python olfaction/anatomy.py
"""
import json
import os
import re

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "..", "data", "olfaction")
OUT = os.path.join(HERE, "..", "results", "olfaction")


def glom_of_orn(t):
    return t[4:] if isinstance(t, str) and t.startswith("ORN_") else None


def glom_of_upn(t):
    """'DA1_lPN' -> 'DA1'; multiglomerular ('M_...') and untyped PNs -> None."""
    if not isinstance(t, str) or t.startswith("M_"):
        return None
    m = re.match(r"^([A-Z0-9a-z]+?)_(?:[a-z]*)PN", t)
    return m.group(1) if m else None


def main():
    nr = pd.read_pickle(os.path.join(IN, "neurons.pkl"))
    c = pd.read_pickle(os.path.join(IN, "connections.pkl"))
    st = dict(zip(nr.root_id, nr.stage))
    typ = dict(zip(nr.root_id, nr.primary_type))
    c["pre_stage"], c["post_stage"] = c.pre_root_id.map(st), c.post_root_id.map(st)
    out = {}

    # counts
    counts = nr.groupby(["stage", "side"]).size().unstack(fill_value=0)
    out["counts"] = counts.to_dict()
    orn = nr[nr.stage == "olfactory"].copy()
    orn["glom"] = orn.primary_type.map(glom_of_orn)
    pn = nr[nr.stage == "ALPN"].copy()
    pn["glom"] = pn.primary_type.map(glom_of_upn)
    kc = nr[nr.stage == "Kenyon_Cell"]
    out["orn_types"] = int(orn.glom.nunique())
    out["upn"] = {"uniglomerular": int(pn.glom.notna().sum()), "glomeruli_with_upn": int(pn.glom.nunique()),
                  "other": int(pn.glom.isna().sum())}
    out["orn_gloms_without_upn"] = sorted(set(orn.glom.dropna()) - set(pn.glom.dropna()))
    out["kc_classes"] = kc.groupby(["primary_type", "side"]).size().unstack(fill_value=0).to_dict()
    print("counts by stage and side:\n", counts)
    print(f"ORN glomerulus types {out['orn_types']}; uniglomerular PNs {out['upn']}")
    print("ORN types with no uniglomerular PN of the same name:", out["orn_gloms_without_upn"])

    # ORN -> PN convergence
    og = dict(zip(orn.root_id, orn.glom))
    pg = dict(zip(pn.root_id, pn.glom))
    e = c[(c.pre_stage == "olfactory") & (c.post_stage == "ALPN")].copy()
    e["og"], e["pg"] = e.pre_root_id.map(og), e.post_root_id.map(pg)
    same = e[e.og == e.pg].syn.sum() / e.syn.sum()
    out["orn_to_pn_same_glomerulus_share"] = float(same)
    orn_out = c[c.pre_stage == "olfactory"].groupby("post_stage").syn.sum()
    out["orn_output_by_target"] = (orn_out / orn_out.sum()).round(4).to_dict()
    print(f"ORN->PN synapses onto uniglomerular PNs of the same glomerulus: {same:.3f}")
    print("ORN output synapses by target stage:", out["orn_output_by_target"])

    # PN -> KC sampling
    e = c[(c.pre_stage == "ALPN") & (c.post_stage == "Kenyon_Cell")]
    kc_in = c[c.post_stage == "Kenyon_Cell"].groupby("pre_stage").syn.sum()
    out["kc_input_by_source"] = (kc_in / kc_in.sum()).round(4).to_dict()
    out["pn_kc_synapses_below_5"] = float(e[e.syn < 5].syn.sum() / e.syn.sum())
    per = {}
    for thr in (1, 3, 5):
        n = e[e.syn >= thr].groupby("post_root_id").size().reindex(kc.root_id, fill_value=0)
        per[thr] = {"median": float(n.median()), "mean": float(n.mean()), "q10": float(n.quantile(0.1)),
                    "q90": float(n.quantile(0.9)), "zero_share": float((n == 0).mean())}
    out["pn_inputs_per_kc"] = per
    by_class = {}
    for k, g in kc.groupby("primary_type"):
        n = e[e.syn >= 3].groupby("post_root_id").size().reindex(g.root_id, fill_value=0)
        by_class[k] = {"n": len(g), "median_pn_inputs_ge3": float(n.median()), "zero_share": float((n == 0).mean())}
    out["pn_inputs_per_kc_by_class_ge3"] = by_class
    print("KC input synapses by source stage:", out["kc_input_by_source"])
    print(f"PN->KC synapses in connections below 5 synapses: {out['pn_kc_synapses_below_5']:.3f}")
    print("distinct PN inputs per KC (all classes), by synapse threshold:", json.dumps(per))
    print("by KC class (threshold 3):", json.dumps(by_class))

    # KC-APL loop
    apl = set(nr[nr.stage == "APL"].root_id)
    k2a = c[(c.pre_stage == "Kenyon_Cell") & c.post_root_id.isin(apl)]
    a2k = c[c.pre_root_id.isin(apl) & (c.post_stage == "Kenyon_Cell")]
    out["kc_apl"] = {"kc_to_apl_synapses": int(k2a.syn.sum()), "apl_to_kc_synapses": int(a2k.syn.sum()),
                     "kc_share_to_apl_ge1": float(k2a.pre_root_id.nunique() / len(kc)),
                     "kc_share_from_apl_ge1": float(a2k.post_root_id.nunique() / len(kc)),
                     "kc_to_apl_synapses_below_5": float(k2a[k2a.syn < 5].syn.sum() / max(k2a.syn.sum(), 1)),
                     "apl_to_kc_synapses_below_5": float(a2k[a2k.syn < 5].syn.sum() / max(a2k.syn.sum(), 1)),
                     "apl_nt": nr[nr.stage == "APL"].nt_type.tolist()}
    print("KC-APL loop:", out["kc_apl"])

    # KC -> MBON
    e = c[(c.pre_stage == "Kenyon_Cell") & (c.post_stage == "MBON")]
    out["kc_to_mbon"] = {"synapses": int(e.syn.sum()), "kc_share_ge1": float(e.pre_root_id.nunique() / len(kc)),
                         "below_5": float(e[e.syn < 5].syn.sum() / e.syn.sum())}
    print("KC->MBON:", out["kc_to_mbon"])
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "anatomy.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
