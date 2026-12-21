"""Fit a low-rank sketch of the RARE rows of the output head. The frequent ("hot") tokens are scored in full; for the others
logits E_c h ~ A (B h), A [cold, R], B [R, H], minimizing the mean squared logit error over recorded hidden states h.
With C = mean(h h^T) = L L^T, the best rank-R factors come from the SVD of E_c L.
usage: fit_sketch.py hidden.bin target.gguf counts.npy HOT OUT.bin R      (reports misses on the last third of the records)"""
import sys, numpy as np
from gguf import GGUFReader, quants
hid, gg, counts, HOT, out, R = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], int(sys.argv[6]); H, V = 2048, 128000
rec = np.memmap(hid, dtype=np.dtype([("kind", "<i4"), ("id", "<i4"), ("h", "<f2", H)]), mode="r"); rec = np.array(rec[rec["kind"] == 0])
cut = len(rec) * 2 // 3; tr, te = rec[:cut], rec[cut:]
t = next(t for t in GGUFReader(gg).tensors if t.name == "token_embd.weight"); E = quants.dequantize(t.data, t.tensor_type).astype(np.float32).reshape(V, H)
f = np.zeros(V); c = np.load(counts); f[:len(c)] = c; f[124893:124910] = np.inf   # same rule as Engine::hot_tokens
hot = np.sort(np.argsort(-f, kind="stable")[: HOT // 32 * 32]); is_hot = np.zeros(V, bool); is_hot[hot] = True; cold = np.flatnonzero(~is_hot); Ec = E[cold]
h = tr["h"].astype(np.float32); C = (h.T @ h).astype(np.float64) / len(h); C += np.eye(H) * np.trace(C) / H * 1e-4
L = np.linalg.cholesky(C); G = (Ec.T @ Ec).astype(np.float64); w, U = np.linalg.eigh(L.T @ G @ L); U = U[:, np.argsort(w)[::-1]]; Li = np.linalg.inv(L)
def q4(a):  # Q4_0's rule per block of 32
    b = a.reshape(len(a), -1, 32); i = np.abs(b).argmax(-1)[..., None]; d = np.take_along_axis(b, i, -1) / -8; d[d == 0] = 1; return (np.clip(np.round(b / d), -8, 7) * d).reshape(a.shape)
x = te["h"].astype(np.float32); full_c = x @ Ec.T; best_hot = (x @ E[hot].T).max(1); winner_cold = full_c.max(1) > best_hot
print(f"hot {len(hot)}, cold {len(cold)}; held-out positions {len(x)}, winner is a cold token in {winner_cold.sum()} ({winner_cold.mean() * 100:.2f}%)")
for r in sorted({128, 256, 384, R}):
    B = (U[:, :r].T @ L.T).astype(np.float32); A = Ec @ (Li.T @ U[:, :r]).astype(np.float32); sk = (x @ B.T) @ q4(A).T; top = full_c.argmax(1)
    rank = (sk > np.take_along_axis(sk, top[:, None], 1)).sum(1)
    print(f"rank {r}: {len(cold) * r * 4.25 / 8 / 1e6:.1f} MB; wrong tokens overall with shortlist 8/16/32: " + "/".join(f"{((rank >= m) & winner_cold).sum()}" for m in (8, 16, 32)) + f" of {len(x)}")
    if r == R:
        with open(out, "wb") as g: np.array([R, H, len(hot)], np.int32).tofile(g); hot.astype("<i4").tofile(g); B.astype("<f4").tofile(g); (Li.T @ U[:, :r]).T.astype("<f4").tofile(g)  # A = E_c P^T, computed by the engine
