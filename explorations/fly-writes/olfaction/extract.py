"""Extract the olfactory pathway of FlyWire (FAFB v783) and print its anatomy (27 December).

Neurons kept: olfactory receptor neurons (class "olfactory"), antennal-lobe projection, local,
input and output neurons (ALPN, ALLN, ALIN, ALON), Kenyon cells, APL, MBONs, DANs, MBINs and
lateral-horn neurons (LHLN, LHCENT). Connections between them are taken from the full table
data/fafb_connections.csv.gz with every synapse count (no 5-synapse cutoff), summed over
neuropils, and saved to data/olfaction/ (not committed; rebuilt by this script).

Usage: python olfaction/extract.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
OUT = os.path.join(DATA, "olfaction")
CLASSES = ["olfactory", "ALPN", "ALLN", "ALIN", "ALON", "Kenyon_Cell", "MBON", "DAN", "MBIN", "LHLN", "LHCENT"]


def neurons():
    nr = pd.read_pickle(os.path.join(DATA, "neurons.pkl"))
    ct = pd.read_csv(os.path.join(DATA, "fafb_cell_types.csv.gz"))
    nr = nr.merge(ct[["root_id", "primary_type"]], on="root_id", how="left")
    keep = nr["class"].isin(CLASSES) | (nr.primary_type == "APL")
    nr = nr[keep].copy()
    nr["stage"] = nr["class"].where(nr.primary_type != "APL", "APL")
    return nr.reset_index(drop=True)


def connections(ids):
    ids = set(int(i) for i in ids)
    parts = []
    for ch in pd.read_csv(os.path.join(DATA, "fafb_connections.csv.gz"), chunksize=2_000_000,
                          usecols=["pre_root_id", "post_root_id", "syn_count", "nt_type"]):
        m = ch.pre_root_id.isin(ids) & ch.post_root_id.isin(ids)
        parts.append(ch[m])
        print(".", end="", flush=True)
    print()
    c = pd.concat(parts)
    return c.groupby(["pre_root_id", "post_root_id"], as_index=False).agg(syn=("syn_count", "sum"), nt=("nt_type", "first"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    nr = neurons()
    print(nr.stage.value_counts().to_dict())
    c = connections(nr.root_id)
    nr.to_pickle(os.path.join(OUT, "neurons.pkl"))
    c.to_pickle(os.path.join(OUT, "connections.pkl"))
    print(f"{len(nr)} neurons, {len(c)} connections, {int(c.syn.sum())} synapses saved to {OUT}")
