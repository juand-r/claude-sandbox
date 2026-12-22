"""No-brain baselines on validation text: n-grams and a linear readout of the last k letters."""
import torch, collections
from run import *
tr, va, _ = splits(text_ids(TEXT)); V = len(ALPHABET)
def ngram(order):
    cnt = [collections.defaultdict(lambda: np.zeros(V)) for _ in range(order)]
    for i in range(order, len(tr)):
        for k in range(order): cnt[k][tuple(tr[i - k:i])][tr[i]] += 1
    L = 0
    for i in range(order, len(va)):
        p = np.ones(V) / V
        for k in range(order):
            c = cnt[k].get(tuple(va[i - k:i]))
            if c is not None: u = (c > 0).sum(); p = (c + u * p) / (c.sum() + u)     # Witten-Bell
        L -= np.log2(p[va[i]])
    return L / (len(va) - order)
for o in (1, 2, 3, 4, 5, 6): print(f"{o}-gram {ngram(o):.3f}", flush=True)
def win(s, k, N=60000):
    s = s[:N]; X = np.zeros((len(s) - k, k * V), np.float32)
    for j in range(k): X[np.arange(len(X)), j * V + s[k - 1 - j:len(s) - 1 - j]] = 1
    return torch.from_numpy(X), torch.from_numpy(s[k:].copy())
for k in (1, 4, 8): print(f"last {k} letters, linear {fit(*win(tr, k), [win(va, k)])[0][0]:.3f}", flush=True)
