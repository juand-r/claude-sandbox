"""Fit a low-rank sketch of the RARE rows of the output head. The frequent ("hot") tokens are scored in full; for the others
logits E_c h ~ A (B h), A [cold, R], B [R, H], minimizing the mean squared logit error over recorded hidden states h.
With C = mean(h h^T) = L L^T and U the leading right singular vectors of E_c L: A = E_c L U, B = U^T L^-1.
usage: fit_sketch.py [--qwen3] target.gguf counts.npy HOT OUT.bin|- R states.bin|states.pt:FRACTION ...
Every file (every source in a .pt file) of recorded states counts equally. FRACTION: the leading part used for fitting; the rest of the file is the test set."""
import sys, numpy as np
from gguf import GGUFReader, quants
QWEN = "--qwen3" in sys.argv and not sys.argv.remove("--qwen3")
gg, counts, HOT, out, R = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]); H, V, S0, S1 = (2048, 128000, 124893, 124910) if QWEN is False else (1024, 151936, 151643, 151669); C = np.zeros((H, H)); tests = []; WT = 0.5 if QWEN else 0  # Qwen3: errors of token id t count (t + 3000)^-0.5, because low ids are more frequent
for a in sys.argv[6:]:
    path, frac = a.rsplit(":", 1)
    if path.endswith(".pt"): import torch; parts = [(k, v.numpy()) for k, v in torch.load(path).items()]   # {source: states}, from hidden_qwen3.py
    else: rec = np.memmap(path, dtype=np.dtype([("kind", "<i4"), ("id", "<i4"), ("h", "<f2", H)]), mode="r"); parts = [(path, np.array(rec["h"][rec["kind"] == 0]))]
    for name, h in parts: cut = int(len(h) * float(frac)); x = h[:cut].astype(np.float32); C += (x.T @ x).astype(np.float64) / cut; tests.append((name, h[cut:])); del x
t = next(t for t in GGUFReader(gg).tensors if t.name == "token_embd.weight"); E = quants.dequantize(t.data, t.tensor_type).astype(np.float32).reshape(V, H)
f = np.zeros(V); c = np.load(counts); f[:len(c)] = c; f[S0:S1] = np.inf   # same rule as Engine::hot_tokens
order = np.argsort(-f, kind="stable"); first = 16384 if QWEN else 0  # Qwen3: the drafter only looks at the first 16,384, so these come first
hot = np.concatenate([np.sort(order[:first]), np.sort(order[first : HOT // 32 * 32])]); is_hot = np.zeros(V, bool); is_hot[hot] = True; cold = np.flatnonzero(~is_hot); Ec = E[cold]
C += np.eye(H) * np.trace(C) / H * 1e-4
L = np.linalg.cholesky(C); X = Ec * ((cold + 3000.0) ** -WT)[:, None].astype(np.float32); G = (X.T @ X).astype(np.float64); w, U = np.linalg.eigh(L.T @ G @ L); U = U[:, np.argsort(w)[::-1]]; Li = np.linalg.inv(L)
def q4(a):  # Q4_0's rule per block of 32
    b = a.reshape(len(a), -1, 32); i = np.abs(b).argmax(-1)[..., None]; d = np.take_along_axis(b, i, -1) / -8; d[d == 0] = 1; return (np.clip(np.round(b / d), -8, 7) * d).reshape(a.shape)
ranks = sorted({64, 128, 192, 256, 384, 512, R}); SL = (8, 16, 32)
def factors(r): return (U[:, :r].T @ Li).astype(np.float32), Ec @ (L @ U[:, :r]).astype(np.float32)   # B, A
F = [(B, q4(A)) for B, A in map(factors, ranks)]
for path, x in tests:
    if not len(x): continue
    wrong = np.zeros((len(ranks), len(SL)), int); n_cold = 0
    for i in range(0, len(x), 500):   # chunks, to limit memory
        y = x[i : i + 500].astype(np.float32); full = y @ Ec.T; wc = full.max(1) > (y @ E[hot].T).max(1); n_cold += wc.sum(); top = full.argmax(1)
        for k, (B, A) in enumerate(F):
            sk = (y @ B.T) @ A.T; rank = (sk > np.take_along_axis(sk, top[:, None], 1)).sum(1); wrong[k] += [((rank >= m) & wc).sum() for m in SL]
    print(f"{path}: {len(x)} held-out positions, winner is one of the {len(cold)} rare tokens in {n_cold} ({n_cold / len(x) * 100:.2f}%)")
    for r, w in zip(ranks, wrong): print(f"  rank {r}: {len(cold) * r * 4.25 / 8 / 1e6:.1f} MB; wrong tokens with shortlist {'/'.join(map(str, SL))}: {'/'.join(map(str, w))}")
if out != "-":
    with open(out, "wb") as g: np.array([R, H, len(hot)], np.int32).tofile(g); hot.astype("<i4").tofile(g); (U[:, :R].T @ Li).astype("<f4").tofile(g); (L @ U[:, :R]).T.astype("<f4").tofile(g)  # A = E_c P^T, computed by the engine
