"""One condition: wiring x hyperparameters -> validation bits per letter. Appends to results.jsonl.
usage: run.py WIRING GAIN LEAK SEED N_LETTERS [final]     (test text is scored only with 'final')"""
import sys, json, time, torch
from brain import *
TICKS, B, BURN = 3, 128, 30
TEXT = HERE + "/../life-lm/train/data/pg10.txt"

def hops_from(W, inputs):
    """Synapses from the nearest input neuron to every neuron: 0 for the inputs, -1 if unreachable."""
    A = (W != 0).astype(np.float32).tocsr()                       # A[i, j] = 1: a connection from j to i
    d = np.full(W.shape[0], -1); d[inputs] = 0
    front = np.zeros(W.shape[0], np.float32); front[inputs] = 1; k = 0
    while front.any():
        k += 1; new = (A @ front > 0) & (d < 0); d[new] = k; front = new.astype(np.float32)
    return d

def rewire(W, kind, seed, inputs=None):
    """Controls. A synapse's sign always belongs to its presynaptic neuron."""
    if kind == "fly": return W
    r = np.random.default_rng(1000 + seed); C = W.tocoo(); n = W.shape[0]
    sgn = np.ones(n, np.float32); sgn[C.col[C.data < 0]] = -1
    post, pre, cnt = C.row.copy(), C.col.copy(), np.abs(C.data)
    if kind == "degree": pre = r.permutation(pre)                 # same in- and out-degrees, new partners
    elif kind == "layered":                                       # as degree, but a source is replaced only by one
        assert inputs is not None, "layered needs the input neurons"   # as far from the inputs: all distances kept
        layer = hops_from(W, inputs)[pre]
        for v in np.unique(layer):
            m = np.flatnonzero(layer == v); pre[m] = pre[m][r.permutation(len(m))]
    elif kind == "counts": cnt = r.permutation(cnt)               # true partners, shuffled synapse counts
    elif kind == "random": post, pre = r.integers(0, n, len(cnt)), r.integers(0, n, len(cnt))
    else: raise ValueError(kind)
    return sp.coo_matrix((cnt * sgn[pre], (post, pre)), shape=W.shape).tocsr()

def splits(ids):
    a, b = int(.9 * len(ids)), int(.95 * len(ids)); return ids[:a], ids[a:b], ids[b:]

def states(b, ids, cols, B):
    T = len(ids) // B; s = ids[:T * B].reshape(B, T).T; b.reset(B)
    X = np.empty((T - 1 - BURN, B, len(cols)), np.float32)
    for t in range(T - 1):
        for _ in range(TICKS): b.step(s[t])
        if t >= BURN: X[t - BURN] = b.x[cols].T
    return torch.from_numpy(X.reshape(-1, len(cols))), torch.from_numpy(s[BURN + 1:].reshape(-1).copy())

def fit(Xtr, ytr, evals, l2s=(1e-6, 1e-5, 1e-4)):
    """Softmax regression; the first evaluation set picks the penalty."""
    m, sd = Xtr.mean(0), Xtr.std(0); keep = sd > 1e-6; z = lambda X: (X[:, keep] - m[keep]) / sd[keep]
    Z = z(Xtr); E = [(z(X), y) for X, y in evals]; best = None
    A = torch.zeros(Z.shape[1], len(ALPHABET), requires_grad=True); c = torch.zeros(len(ALPHABET), requires_grad=True)
    ce = torch.nn.functional.cross_entropy
    for l2 in sorted(l2s, reverse=True):
        opt = torch.optim.LBFGS([A, c], max_iter=120, history_size=10, line_search_fn="strong_wolfe")
        def f():
            opt.zero_grad(); l = ce(Z @ A + c, ytr) + l2 * (A ** 2).sum(); l.backward(); return l
        opt.step(f)
        with torch.no_grad(): r = [ce(X @ A + c, y).item() / np.log(2) for X, y in E]
        if best is None or r[0] < best[0]: best = r + [l2]
    return best, int(keep.sum())

if __name__ == "__main__":
    kind, gain, leak, seed, N = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    final = "final" in sys.argv; t0 = time.time()
    tr, va, te = splits(text_ids(TEXT)); W, nr = load(5)
    orn = np.flatnonzero((nr["class"] == "olfactory") & (nr.flow == "afferent")); dn = np.flatnonzero(nr.super_class == "descending")
    b = Brain(rewire(W, kind, seed), orn, gain=gain, leak=leak, seed=seed)
    wide = np.sort(np.random.default_rng(7).choice(np.setdiff1d(np.arange(b.n), orn), 4000, replace=False))   # same neurons in every condition
    both = np.concatenate([dn, wide]); parts = {"descending": slice(0, len(dn)), "wide": slice(len(dn), None)}
    Xtr, ytr = states(b, tr[:N], both, B); ev = [states(b, va, both, B)] + ([states(b, te, both, B)] if final else [])
    for name, sl in parts.items():
        r, live = fit(Xtr[:, sl], ytr, [(X[:, sl], y) for X, y in ev])
        rec = dict(wiring=kind, readout=name, gain=gain, leak=leak, seed=seed, letters=len(ytr), live=live, val=r[0], l2=r[-1], sec=round(time.time() - t0))
        if final: rec["test"] = r[1]
        print(json.dumps(rec), flush=True); open(HERE + "/results.jsonl", "a").write(json.dumps(rec) + "\n")
