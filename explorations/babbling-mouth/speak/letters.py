"""Guess the pronunciation of words that are not in the dictionary, learned from the dictionary itself.

1. Line up letters with phonemes (each letter makes 0, 1 or 2 phonemes) by counting and re-counting.
2. A small convolutional network reads the letters and names the phonemes, with stress, for each letter.
usage: letters.py OUT.json MINUTES"""
import base64, collections, json, math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ABC = " abcdefghijklmnopqrstuvwxyz'"


def line_up(words, rounds=4):
    """words: [(letters, [phones])] -> list of per-letter chunks"""
    P = collections.defaultdict(lambda: 1e-4)
    def dp(w, ph, cost):
        n, k = len(w), len(ph); best = [[(-1e18, 0)] * (k + 1) for _ in range(n + 1)]; best[0][0] = (0.0, 0)
        for i in range(n):
            for j in range(k + 1):
                s = best[i][j][0]
                if s < -1e17: continue
                for d in (0, 1, 2):
                    if j + d <= k:
                        q = s + cost(w[i], tuple(ph[j:j + d]))
                        if q > best[i + 1][j + d][0]: best[i + 1][j + d] = (q, d)
        if best[n][k][0] < -1e17: return None
        out, j = [], k
        for i in range(n, 0, -1): d = best[i][j][1]; out.append(tuple(ph[j - d:j])); j -= d
        return out[::-1]
    r = np.random.default_rng(0); sub = [words[i] for i in r.permutation(len(words))[:25000]]
    strip = lambda c: tuple(q.rstrip("012") for q in c)
    # first guess: letters and phonemes that occur in the same words
    co, cl, cp = collections.Counter(), collections.Counter(), collections.Counter()
    for w, ph in sub:
        for a in set(w): cl[a] += 1
        for q in set(strip(ph)): cp[q] += 1
        for a in set(w):
            for q in set(strip(ph)): co[a, q] += 1
    N = len(sub)
    first = lambda a, c: -2.0 if not c else sum(math.log((co[a, q] * N + 1) / (cl[a] * cp[q] + 1)) for q in strip(c)) - (3.0 if len(c) == 2 else 0)
    cost = first
    for it in range(rounds):
        n, tot = collections.Counter(), collections.Counter()
        for w, ph in sub:
            al = dp(w, ph, cost)
            if al:
                for a, c in zip(w, al): n[a, strip(c)] += 1; tot[a] += 1
        cost = lambda a, c, n=n, tot=tot: math.log((n[a, strip(c)] + 0.02) / (tot[a] + 1))
    return [(w, ph, dp(w, ph, cost)) for w, ph in words]


def main():
    import torch, torch.nn as nn
    torch.set_num_threads(1); torch.manual_seed(0); out, minutes = sys.argv[1], float(sys.argv[2])
    D = json.load(open(f"{HERE}/lexicon.json")); words = [(w, p.split()) for w, p in D.items() if all(c in ABC[1:] for c in w) and len(w) > 1]
    t0 = time.time(); al = [a for a in line_up(words) if a[2]]; print(len(words), "words,", len(al), "lined up in %.0f s" % (time.time() - t0), al[5], flush=True)
    chunks = collections.Counter(" ".join(c) for _, _, cs in al for c in cs); CH = [c for c, n in chunks.items() if n >= 8]; cid = {c: i for i, c in enumerate(CH)}
    al = [a for a in al if all(" ".join(c) in cid for c in a[2])]; print(len(CH), "chunk types,", len(al), "words kept", flush=True)
    r = np.random.default_rng(1); r.shuffle(al); dev, tr = al[:3000], al[3000:]
    C = 144; K = 5; emb = nn.Conv1d(len(ABC), C, K, padding=K // 2); mid = nn.ModuleList([nn.Conv1d(C, C, K, padding=K // 2) for _ in range(4)]); top = nn.Conv1d(C, len(CH), 1); drop = nn.Dropout(0.1)
    params = [*emb.parameters(), *mid.parameters(), *top.parameters()]; opt = torch.optim.AdamW(params, 2e-3, weight_decay=0.01)
    def batch(ws):
        L = max(len(w[0]) for w in ws); X = np.zeros((len(ws), len(ABC), L), np.float32); Y = np.full((len(ws), L), -1)
        for i, (w, _, cs) in enumerate(ws):
            for j, a in enumerate(w): X[i, ABC.index(a), j] = 1; Y[i, j] = cid[" ".join(cs[j])]
        return torch.from_numpy(X), torch.from_numpy(Y)
    def f(x):
        h = torch.relu(emb(x))
        for m in mid: h = h + torch.relu(m(drop(h)))
        return top(drop(h))
    t0 = time.time(); step = 0
    while time.time() - t0 < 60 * minutes:
        for g in opt.param_groups: g["lr"] = 2.5e-3 * (0.5 + 0.5 * math.cos(math.pi * min(1, (time.time() - t0) / 60 / minutes))) + 1e-5
        X, Y = batch([tr[i] for i in r.integers(0, len(tr), 128)]); l = nn.functional.cross_entropy(f(X), Y, ignore_index=-1); l.backward(); opt.step(); opt.zero_grad(); step += 1
        if step % 1000 == 0 or time.time() - t0 >= 60 * minutes:
            drop.eval()
            with torch.no_grad(): X, Y = batch(dev); z = f(X).argmax(1).numpy()
            drop.train(); full = nostress = 0
            for i, (w, ph, _) in enumerate(dev):
                g = " ".join(CH[z[i, j]] for j in range(len(w))).split(); full += g == list(ph); nostress += [q.rstrip("012") for q in g] == [q.rstrip("012") for q in ph]
            print(step, "loss %.3f; new words fully right %.3f, right apart from stress %.3f" % (float(l), full / len(dev), nostress / len(dev)), flush=True)
    def q8(t): a = t.detach().numpy(); s = float(np.abs(a).max() / 127); return dict(shape=list(a.shape), scale=s, data=base64.b64encode(np.round(a / s).astype(np.int8).tobytes()).decode())
    json.dump(dict(abc=ABC, chunks=CH, layers=[dict(w=q8(m.weight), b=[round(float(x), 4) for x in m.bias]) for m in [emb, *mid, top]]), open(out, "w")); print("saved", os.path.getsize(out) // 1024, "KB")


class Guess:
    """Forward pass in numpy, as in the page."""
    def __init__(self, path=f"{HERE}/letters.json"):
        d = json.load(open(path)); self.abc, self.chunks = d["abc"], d["chunks"]
        self.L = [(np.frombuffer(base64.b64decode(l["w"]["data"]), np.int8).reshape(l["w"]["shape"]).astype(np.float32) * l["w"]["scale"], np.array(l["b"], np.float32)) for l in d["layers"]]

    def __call__(self, word):
        x = np.zeros((len(self.abc), len(word)), np.float32)
        for j, c in enumerate(word): x[self.abc.index(c), j] = 1
        for i, (W, b) in enumerate(self.L):
            k = W.shape[2]; h = np.pad(x, ((0, 0), (k // 2, k // 2))); y = sum(W[:, :, j] @ h[:, j:j + x.shape[1]] for j in range(k)) + b[:, None]
            if i < len(self.L) - 1: y = np.maximum(y, 0); y = y + x if i else y
            x = y
        return " ".join(self.chunks[i] for i in x.argmax(0)).split()


if __name__ == "__main__":
    main()
