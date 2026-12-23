"""Rhythm and melody: how long each phoneme lasts and how high the voice is, learned from one human reader.

A small convolutional network reads the phoneme string with stress, word and phrase information and gives, for
each phoneme, a duration and three pitch values. It outputs numbers only, never sound.
usage: prosody.py train ALIGN_GLOB OUT.json MINUTES"""
import glob, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../listener"]
import numpy as np
from ears import PHONES, PID, phone_id

VOW = set("AA AE AH AO AW AX AY EH ER EY IH IY OW OY UH UW".split())
NF = len(PHONES) + 26


def flatten(words):
    """words: list of (word, phones, brk, func) -> per-phoneme rows used by the network, and phrase bookkeeping."""
    rows = []; ph_start = 0; phrases = []
    for i, w in enumerate(words):
        if w[2] or i == len(words) - 1:
            phrases.append((ph_start, i, w[2] or ".")); ph_start = i + 1
    syl = [max(1, sum(p[-1].isdigit() for p in w[1])) for w in words]; total = sum(syl)
    done = 0
    for a, b, brk in phrases:
        n = sum(syl[a:b + 1]); s = 0
        for i in range(a, b + 1):
            _, phones, _, func = words[i]; k = 0; nv = syl[i]
            for j, p in enumerate(phones):
                v = p[-1].isdigit(); st = int(p[-1]) if v else 0
                rows.append(dict(p=phone_id(p), v=v, st=st, func=func, first=j == 0, last=j == len(phones) - 1, nsyl=nv, k=min(k, nv - 1),
                                 fromstart=s + min(k, nv - 1), toend=n - 1 - s - min(k, nv - 1), brk=brk, frac=(done + s) / max(1, total), n=n, word=i, lastword=i == b, final=b == len(words) - 1))
                if v: k += 1
            s += nv
        done += n
    return rows


def features(rows):
    X = np.zeros((len(rows), NF), np.float32); o = len(PHONES)
    for t, r in enumerate(rows):
        X[t, r["p"]] = 1
        X[t, o:o + 26] = [r["v"], r["st"] == 1, r["st"] == 2, r["v"] and r["st"] == 0, r["func"], r["first"], r["last"], r["nsyl"] == 1, r["nsyl"] == 2, r["nsyl"] >= 3,
                          r["k"] == 0, r["k"] == r["nsyl"] - 1, r["fromstart"] == 0, r["fromstart"] == 1, min(r["fromstart"], 12) / 12, r["toend"] == 0, r["toend"] == 1, min(r["toend"], 12) / 12,
                          r["brk"] == ",", r["brk"] == ".", r["brk"] == "?", r["brk"] == "!", r["frac"], r["lastword"], r["final"], min(r["n"], 20) / 20]
    return X


class Net:
    """Forward pass in plain numpy; the page has the same few lines in JavaScript."""
    def __init__(self, path):
        d = json.load(open(path)); self.L = [(np.array(l["w"], np.float32).reshape(l["shape"]), np.array(l["b"], np.float32)) for l in d["layers"]]; self.info = d["info"]

    def __call__(self, X):
        x = X.T
        for i, (W, b) in enumerate(self.L):
            k = W.shape[2]; h = np.pad(x, ((0, 0), (k // 2, k // 2)))
            y = sum(W[:, :, j] @ h[:, j:j + x.shape[1]] for j in range(k)) + b[:, None]
            if i < len(self.L) - 1:
                y = np.maximum(y, 0); y = y + x if 0 < i else y
            x = y
        return x.T                                            # log duration, three log pitch values relative to the median


def load(globpat):
    data = []; spk = []
    for f in sorted(glob.glob(globpat)):
        for u in json.load(open(f)):
            if u["score"] < -1.6: continue
            rows = flatten([(w, p, b, f_) for w, p, b, f_ in u["words"]]); by = {(s[0], s[1]): s for s in u["segs"]}
            y = np.full((len(rows), 4), np.nan, np.float32); t = 0; pauses = []
            for i, (w, p, b, fn) in enumerate(u["words"]):
                for j in range(len(p)):
                    s = by.get((i, j))
                    if s:
                        y[t, 0] = math.log((s[3] - s[2]) / 100); y[t, 1:] = [math.log(q) if q else np.nan for q in s[4]]
                    t += 1
                if (i, -1) in by and i < len(u["words"]) - 1: pauses.append((b, by[(i, -1)][3] - by[(i, -1)][2]))
                elif i < len(u["words"]) - 1: pauses.append((b, 0))
            data.append((features(rows), y, pauses))
    med = float(np.nanmedian(np.concatenate([d[1][:, 1:].ravel() for d in data])))
    for d in data: d[1][:, 1:] -= med
    return data, med


def train(pat, out, minutes):
    import time, torch, torch.nn as nn
    torch.manual_seed(0); data, med = load(pat); rng = np.random.default_rng(0); rng.shuffle(data); dev, tr = data[:200], data[200:]
    p = [x for d in data for x in d[2]]; print(len(data), "sentences; median pitch %.0f Hz;" % math.exp(med), "pause after comma: median %.2f s, share %.2f; after plain word: share %.3f" % (
        np.median([q for b, q in p if b == "," and q > 4]) / 100, np.mean([q > 4 for b, q in p if b == ","]), np.mean([q > 8 for b, q in p if b == ""])), flush=True)
    C = 128; layers = nn.ModuleList([nn.Conv1d(NF, C, 5, padding=2)] + [nn.Conv1d(C, C, 5, padding=2) for _ in range(3)] + [nn.Conv1d(C, 4, 1)]); drop = nn.Dropout(0.15)

    def fwd(x):
        for i, l in enumerate(layers):
            y = l(x)
            if i < len(layers) - 1: y = torch.relu(y); y = drop(y + x if i > 0 else y)
            x = y
        return x
    opt = torch.optim.AdamW(layers.parameters(), 2e-3, weight_decay=0.02); t0 = time.time(); step = 0

    def pack(ds):
        T = max(len(d[0]) for d in ds); X = np.zeros((len(ds), NF, T), np.float32); Y = np.full((len(ds), 4, T), np.nan, np.float32)
        for i, d in enumerate(ds): X[i, :, :len(d[0])] = d[0].T; Y[i, :, :len(d[0])] = d[1].T
        return torch.from_numpy(X), torch.from_numpy(Y)

    def loss(ds):
        X, Y = pack(ds); Z = fwd(X); m = ~torch.isnan(Y); e = torch.where(m, (Z - torch.nan_to_num(Y)).abs(), torch.zeros(())); return e.sum((0, 2)) / m.sum((0, 2)), Z, Y
    while time.time() - t0 < 60 * minutes:
        for g in opt.param_groups: g["lr"] = 2e-3 * (0.5 + 0.5 * math.cos(math.pi * min(1, (time.time() - t0) / 60 / minutes))) + 1e-5
        l, _, _ = loss([tr[i] for i in rng.integers(0, len(tr), 32)]); (l[0] + 1.5 * l[1:].sum()).backward(); opt.step(); opt.zero_grad(); step += 1
        if step % 500 == 0:
            layers.eval(); drop.eval()
            with torch.no_grad(): l, Z, Y = loss(dev)
            m = ~torch.isnan(Y); r = [float(np.corrcoef(Z[:, k][m[:, k]], Y[:, k][m[:, k]])[0, 1]) for k in range(4)]; sd = [float(Z[:, k][m[:, k]].std() / Y[:, k][m[:, k]].std()) for k in range(4)]
            print(step, "error (log units)", np.round(l.numpy(), 3), "correlation", np.round(r, 2), "spread kept", np.round(sd, 2), flush=True); drop.train()
    mean = float(np.nanmean(np.concatenate([d[1][:, 0] for d in tr])))
    json.dump(dict(info=dict(median_pitch=math.exp(med), spread=sd, mean_logdur=mean), layers=[dict(shape=list(l.weight.shape), w=[round(float(x), 4) for x in l.weight.detach().numpy().ravel()], b=[round(float(x), 4) for x in l.bias.detach().numpy()]) for l in layers]), open(out, "w"))
    print("saved", os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    train(sys.argv[2], sys.argv[3], float(sys.argv[4]))
