"""Position of every neuron: the mean location of its synapses (inputs and outputs).

Reads the FlyWire synapse table (Zenodo 10676866, flywire_synapses_783.feather,
~130 million rows) in record batches, keeping only the columns needed. Writes
data/positions.npz: xyz [n, 3] in nanometres (FlyWire space), synapse counts, and the
neuropil holding most of each neuron's synapses. Row i is neuron i of data/neurons.pkl.
The output is committed as results/positions.npz (an identical copy), which plots.py and
export_web.py read, so they need neither the synapse table nor this script.
"""
import sys
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.ipc as ipc

SRC = "data/synapses/flywire_synapses_783.feather"
nr = pd.read_pickle("data/neurons.pkl")
ids = nr.root_id.to_numpy(np.int64)
order = np.argsort(ids)
sorted_ids = ids[order]
n = len(ids)


def index_of(root):
    j = np.clip(np.searchsorted(sorted_ids, root), 0, n - 1)
    ok = sorted_ids[j] == root
    return order[j], ok


f = ipc.open_file(pa.memory_map(SRC, "r"))
names = f.schema.names
print("columns:", names, flush=True)
pos = {side: [c for c in names if c.startswith(side + "_pt_position")] for side in ("pre", "post")}
assert all(len(v) == 3 for v in pos.values()), pos
S = np.zeros((n, 3))
C = np.zeros(n)
neuropils = {}
NP = np.zeros((n, 200), np.int32)                     # synapse count per neuron and neuropil index
rows = 0
for b in range(f.num_record_batches):
    t = f.get_batch(b)
    npl = t.column("neuropil").to_numpy(zero_copy_only=False) if "neuropil" in names else None
    if npl is not None:
        codes, uniq = pd.factorize(npl)
        gidx = np.array([neuropils.setdefault(u, len(neuropils)) for u in uniq], np.int64)
        g = gidx[codes]
    for side in ("pre", "post"):
        i, ok = index_of(t.column(f"{side}_pt_root_id").to_numpy())
        xyz = np.stack([t.column(c).to_numpy() for c in sorted(pos[side])], 1).astype(np.float64)
        for k in range(3):
            S[:, k] += np.bincount(i[ok], weights=xyz[ok, k], minlength=n)
        C += np.bincount(i[ok], minlength=n)
        if npl is not None:
            NP += np.bincount(i[ok] * NP.shape[1] + g[ok], minlength=NP.size).reshape(NP.shape).astype(np.int32)
    rows += t.num_rows
    if b % 50 == 0:
        print(f"batch {b}/{f.num_record_batches}, {rows/1e6:.1f}M rows", flush=True)
xyz = S / np.maximum(C, 1)[:, None]
names_np = np.array(sorted(neuropils, key=neuropils.get))
main = names_np[NP[:, : len(names_np)].argmax(1)]
np.savez_compressed("data/positions.npz", xyz=xyz.astype(np.float32), count=C.astype(np.int64), neuropil=main,
                    columns=np.array(sorted(pos["pre"]) + sorted(pos["post"])))
print(f"done: {rows} rows; neurons with no synapse {int((C == 0).sum())}; xyz range {xyz[C>0].min(0)} {xyz[C>0].max(0)}")
