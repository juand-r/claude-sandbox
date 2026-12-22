"""Signed synapse-count matrix W[post, pre] from the FlyWire tables."""
import numpy as np, pandas as pd, scipy.sparse as sp
D = "data/"
cl = pd.read_csv(D + "fafb_classification.csv.gz")
nt = pd.read_csv(D + "fafb_neurotransmitter_types.csv.gz")[["root_id", "nt_type"]]
cl = cl.merge(nt, on="root_id", how="left", validate="one_to_one")
e = pd.read_csv(D + "fafb_connections.csv.gz", usecols=["pre_root_id", "post_root_id", "syn_count"])
raw_rows, raw_syn = len(e), int(e.syn_count.sum())
ix = pd.Series(np.arange(len(cl)), index=cl.root_id)
pre, post = e.pre_root_id.map(ix), e.post_root_id.map(ix)
ok = pre.notna() & post.notna()
n = len(cl)
C = sp.coo_matrix((e.syn_count[ok].astype(np.float32), (post[ok].astype(int), pre[ok].astype(int))), shape=(n, n)).tocsr()
# GABA and glutamate inhibit in the fly brain; the others are treated as excitatory
sign = np.where(cl.nt_type.isin(["GABA", "GLUT"]), -1, 1).astype(np.float32)
W = (C @ sp.diags(sign)).tocsr().astype(np.float32)
sp.save_npz(D + "W.npz", W)
cl.to_pickle(D + "neurons.pkl")
print("neurons", n, "| table rows", raw_rows, "synapses", raw_syn)
print("kept rows", int(ok.sum()), "synapses", int(C.sum(dtype=np.float64)), "| connected pairs", C.nnz)
print("pairs with >=5 synapses", int((C.data >= 5).sum()), "| inhibitory neurons %.3f" % (sign < 0).mean())
print("transmitter labels:", cl.nt_type.value_counts(dropna=False).to_dict())
print("neurons without inputs", int((C.getnnz(1) == 0).sum()), "without outputs", int((C.getnnz(0) == 0).sum()))
