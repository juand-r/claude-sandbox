"""Write a trained FlyNet to web/brain.json for the page, and check the export.

The JSON holds, in base64, the gzipped FLYBRAIN binary. Its layout (little-endian):
8-byte magic "FLYBRAIN", uint32 header length, JSON header, then the arrays named in
header["arrays"], each starting at a multiple of 4 bytes, in the order listed. An
array's "encoding" is raw, planes (byte planes) or delta_planes (row-wise differences,
then byte planes); see below.

Weights are stored as float16. The script runs the exported (rounded) network in
numpy, the way the page's worker does, and compares it with the original.
usage: export_web.py CKPT [--out web/brain.json] [--meta extra.json]
"""
import argparse, json, os
import numpy as np, scipy.sparse as sp, torch
from brain import load
from model import FlyNet, CHARS, V, BOS, encode

ap = argparse.ArgumentParser()
ap.add_argument("ckpt")
ap.add_argument("--out", default="web/brain.json")
ap.add_argument("--meta", default="")
ap.add_argument("--no_pos", action="store_true", help="test export without results/positions.npz (positions all zero)")
args = ap.parse_args()

W, nr = load(5)
orn = np.flatnonzero((nr["class"] == "olfactory") & (nr.flow == "afferent"))
dn = np.flatnonzero(nr.super_class == "descending")
net = FlyNet(W, orn, dn, B=16, K=3)
d = net.load(args.ckpt)
w, _, a = net._weights()

# positions: frontal view of each neuron's mean synapse position (see positions.py)
if args.no_pos:
    P = {"xyz": np.zeros((net.n, 3)), "count": np.ones(net.n)}
else:
    P = np.load("results/positions.npz", allow_pickle=True)      # positions.py output, committed
xy = P["xyz"][:, :2].astype(np.float64)
have = P["count"] > 0
lo, hi = xy[have].min(0), xy[have].max(0)
q = np.zeros((net.n, 2), np.uint16)
q[have] = np.round((xy[have] - lo) / max((hi - lo).max(), 1e-9) * 65535).astype(np.uint16)
groups = ["optic lobe", "visual projection", "central brain", "sensory", "olfactory receptor", "descending", "other"]
sc, cls, flow = nr.super_class.fillna(""), nr["class"].fillna(""), nr.flow.fillna("")
g = np.full(net.n, groups.index("other"), np.uint8)
g[sc.isin(["optic", "visual_centrifugal"])] = groups.index("optic lobe")
g[sc == "visual_projection"] = groups.index("visual projection")
g[sc == "central"] = groups.index("central brain")
g[flow == "afferent"] = groups.index("sensory")
g[orn] = groups.index("olfactory receptor")
g[dn] = groups.index("descending")

arrays = {
    "ptr": net.ptr.astype(np.int32), "col": net.col.astype(np.int32), "w": w.astype(np.float16),
    "bias": net.p["bias"].numpy().astype(np.float32), "leak": a.astype(np.float32),
    "inputs": orn.astype(np.int32), "outputs": dn.astype(np.int32),
    "E": net.p["E"].numpy().astype(np.float32), "R": net.p["R"].numpy().astype(np.float32),
    "r0": net.p["r0"].numpy().astype(np.float32), "pos": q, "group": g, "has_pos": have.astype(np.uint8),
}
meta = {"n": net.n, "nnz": int(len(w)), "K": net.K, "chars": CHARS, "bos": BOS, "groups": groups,
        "step": int(d.get("step", 0)), "chars_seen": int(d.get("chars_seen", 0)), "arrays": [],
        "bounds_nm": [lo.tolist(), hi.tolist()]}
if args.meta:
    meta |= json.load(open(args.meta))
# Two arrays are stored rearranged so that gzip packs them well (the page undoes this):
#   col: within each row, differences from the previous index (first entry absolute), as uint32
#   col and w: split into byte planes (all first bytes, then all second bytes, ...)
def planes(a):
    return np.ascontiguousarray(np.ascontiguousarray(a).view(np.uint8).reshape(-1, a.itemsize).T).tobytes()


col_d = arrays["col"].astype(np.int64)
starts = net.ptr[:-1][net.ptr[:-1] < len(col_d)]
col_d[1:] = col_d[1:] - col_d[:-1]
col_d[starts] = arrays["col"][starts]
assert (col_d >= 0).all()
ENC = {"col": ("delta_planes", planes(col_d.astype(np.uint32))), "w": ("planes", planes(arrays["w"]))}
blob, off = [], 0
for k, v in arrays.items():
    enc, b = ENC.get(k, ("raw", np.ascontiguousarray(v).tobytes()))
    meta["arrays"].append({"name": k, "dtype": str(v.dtype), "length": int(v.size), "offset": off, "encoding": enc})
    pad = (-len(b)) % 4
    blob.append(b + b"\0" * pad)
    off += len(b) + pad
head = json.dumps(meta).encode()
head += b" " * ((-len(head) - 12) % 4)
raw = b"FLYBRAIN" + np.uint32(len(head)).tobytes() + head + b"".join(blob)
# JSON, so the artifact server serves it to every viewer: base64 of the gzipped bytes, in lines
import base64, gzip
z = base64.b64encode(gzip.compress(raw, 9)).decode()
CH = 65536
os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
with open(args.out, "w") as f:
    f.write('{"format": "flybrain-1: base64 of gzip of the FLYBRAIN binary (see export_web.py)",\n "parts": [\n')
    f.write(",\n".join(json.dumps(z[i:i + CH]) for i in range(0, len(z), CH)))
    f.write("\n]}\n")
print(f"wrote {args.out}: {os.path.getsize(args.out)/1e6:.1f} MB (binary {len(raw)/1e6:.1f} MB), step {meta['step']}")

# ---- check: the rounded network, run the way the worker runs it, against the original
def worker_like(text):
    """Single sequence, float32, float16 weights: the page's computation."""
    wq = arrays["w"].astype(np.float32)
    Wq = sp.csr_matrix((wq, net.col, net.ptr), shape=(net.n, net.n))
    x = np.zeros(net.n, np.float32)
    E, R, r0, b, lk = arrays["E"], arrays["R"], arrays["r0"], arrays["bias"], arrays["leak"]
    lps = []
    ids = np.concatenate([[BOS], encode(text)])
    for t in range(len(ids) - 1):
        inp = np.zeros(net.n, np.float32)
        inp[orn] = E[ids[t]]
        for _ in range(net.K):
            u = Wq @ x + b + inp
            r = np.maximum(u, 0)
            x = x + lk * (r / (1 + r) - x)
        o = x[dn]
        on = (o - o.mean()) / (o.std(ddof=1) + 1e-4)
        z = R @ on + r0
        z = z - z.max()
        lps.append(z[ids[t + 1]] - np.log(np.exp(z).sum()))
    return np.array(lps)


MAX_LOGP_DIFF = 1e-2        # natural log; 16-bit rounding gave 3e-3 at step 382 (PLAN.md)
assert np.isfinite(arrays["w"].astype(np.float32)).all(), "a connection strength overflowed float16"
text = "Once upon a time, there was a little dog."
mine = worker_like(text)
ref = net.run([np.concatenate([[BOS], encode(text)])])["logp"][0]
diff = np.abs(mine - ref).max()
print(f"bits/char original {-ref.mean()/np.log(2):.4f}, exported {-mine.mean()/np.log(2):.4f}, "
      f"max |difference in log p| {diff:.2e}")
assert diff < MAX_LOGP_DIFF, f"the exported network differs from the original by {diff:.2e} in log p"
json.dump({"text": text, "logp": mine.tolist(), "logp_original": ref.tolist()},
          open(os.path.join(os.path.dirname(args.out) or ".", "check.json"), "w"))
