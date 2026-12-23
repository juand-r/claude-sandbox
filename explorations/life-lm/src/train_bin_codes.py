"""Search for a 5-bit code table that suits the model class, using a cheap counting proxy.

In the exact model the next character's bit k is [w_k . bits(c_t) + b_k(h_t) >= 0]: the current character c_t
enters only linearly, with ternary weights w_k, while the hidden state h_t (computed from c_{t-1}, ...) can only
shift the threshold. Proxy: replace h_t by the context ctx = (c_{t-2}, c_{t-1}); for every bit pick the ternary
w_k (of 3^5) and, for every context, the best cutoff, each maximizing that bit's training accuracy; the proxy
score is the fraction of characters with all 5 bits right. Local search (swaps / moves to unused codes).

usage: python src/train_bin_codes.py --data data/open_k1000.txt --iters 1500 --out data/runs/code_opt.json
"""
import argparse, itertools, json, sys, time
import numpy as np
from exact_model import ALPHA, NB, load_split

V = len(ALPHA)
WS = np.array(list(itertools.product((-1, 0, 1), repeat=NB)))        # (243, NB) all ternary weight vectors


def counts(d):
    """n[ctx, c_t, c_{t+1}] with ctx = c_{t-2} * V + c_{t-1}."""
    ctx = d[:-3] * V + d[1:-2]
    n = np.zeros((V * V, V, V), dtype=np.float64)
    np.add.at(n, (ctx, d[2:-1], d[3:]), 1.0)
    return n


def score(code, n):
    """Proxy accuracy of a code table (see module doc). code: (V,) ints in 0..31."""
    bits = (code[:, None] >> np.arange(NB)) & 1                          # (V, NB)
    nl = 2 * NB + 1
    levels = WS @ bits.T + NB                                             # (243, V) score level 0..2*NB
    OH = (levels[:, :, None] == np.arange(nl)).astype(np.float64)        # (243, V, nl)
    pred = np.zeros((n.shape[0], V, NB), dtype=bool)                      # predicted bit per (ctx, c_t)
    for k in range(NB):
        b = bits[:, k].astype(bool)                                       # bit k of each next char
        L1 = n[:, :, b].sum(2) @ OH                                       # (243, ctx, nl) counts, next bit 1
        L0 = n[:, :, ~b].sum(2) @ OH
        # predict 1 iff level >= cut, cut = 0..nl (nl = never): correct = sum_{lvl>=cut} n1 + sum_{lvl<cut} n0
        c1 = np.concatenate([np.cumsum(L1[:, :, ::-1], 2)[:, :, ::-1], np.zeros(L1.shape[:2] + (1,))], 2)
        c0 = np.concatenate([np.zeros(L0.shape[:2] + (1,)), np.cumsum(L0, 2)], 2)
        tot = c1 + c0                                                     # (243, ctx, nl + 1)
        wi = tot.max(2).sum(1).argmax()
        cut = tot[wi].argmax(1)                                           # (ctx,)
        pred[:, :, k] = levels[wi][None, :] >= cut[:, None]
    pcode = (pred * (1 << np.arange(NB))).sum(-1)                         # (ctx, c_t) predicted code
    ok = pcode[:, :, None] == code[None, None, :]                         # (ctx, c_t, c_{t+1})
    return float((n * ok).sum() / n.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/open_k1000.txt")
    ap.add_argument("--iters", type=int, default=1500)
    ap.add_argument("--nchars", type=int, default=4_000_000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    train, _ = load_split(a.data)
    n = counts(train[:a.nchars])
    code = np.arange(V)
    cur = score(code, n)
    print(f"default code: proxy {cur:.4f}", flush=True)
    best, t0 = cur, time.time()
    for it in range(a.iters):
        new = code.copy()
        i = rng.integers(V)
        free = sorted(set(range(2 ** NB)) - set(code.tolist()))
        if rng.random() < 0.15:
            new[i] = free[rng.integers(len(free))]                        # move to an unused code
        else:
            j = rng.integers(V)
            new[i], new[j] = new[j], new[i]                               # swap two symbols
        s = score(new, n)
        if s >= cur:
            code, cur = new, s
        if it % 50 == 0:
            print(f"it {it} proxy {cur:.4f} t={time.time() - t0:.0f}s", flush=True)
    print("final proxy", cur, "code", code.tolist())
    json.dump(dict(cmd=" ".join(sys.argv), code=code.tolist(), proxy=cur, proxy_default=score(np.arange(V), n),
                   table={ALPHA[i]: int(code[i]) for i in range(V)}), open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
