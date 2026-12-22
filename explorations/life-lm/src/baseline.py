"""Float reference models on the same data: GRU with softmax output, and a tanh RNN with factored 5-bit output."""
import argparse, time, torch, torch.nn as nn, torch.nn.functional as Fn
from train2 import load, ALPHA, charbits, NB
ap = argparse.ArgumentParser(); ap.add_argument("--kind", default="gru"); ap.add_argument("--n", type=int, default=128)
ap.add_argument("--steps", type=int, default=4000); ap.add_argument("--data", default="../data/open_k1000.txt"); ap.add_argument("--threads", type=int, default=1)
a = ap.parse_args(); torch.set_num_threads(a.threads); torch.manual_seed(0)
d = torch.from_numpy(load(a.data)); nv = len(d) // 20; dtr, dva = d[nv:], d[:nv]
V = len(ALPHA)
emb = nn.Embedding(V, 32)
rnn = nn.GRU(32, a.n, batch_first=True) if a.kind == "gru" else nn.RNN(32, a.n, batch_first=True)
head = nn.Linear(a.n, V if a.kind == "gru" else NB)
ps = list(emb.parameters()) + list(rnn.parameters()) + list(head.parameters())
opt = torch.optim.Adam(ps, lr=3e-3)
for step in range(a.steps + 1):
    ix = torch.randint(0, len(dtr) - 97, (128,)); xb = torch.stack([dtr[i:i + 97] for i in ix])
    y, _ = rnn(emb(xb[:, :-1])); lg = head(y)
    if a.kind == "gru": loss = Fn.cross_entropy(lg.reshape(-1, V), xb[:, 1:].reshape(-1))
    else: loss = Fn.binary_cross_entropy_with_logits(lg, charbits(xb[:, 1:]))
    opt.zero_grad(); loss.backward(); opt.step()
    if step % 1000 == 0:
        with torch.no_grad():
            g = torch.Generator().manual_seed(1); ix = torch.randint(0, len(dva) - 385, (64,), generator=g)
            xb = torch.stack([dva[i:i + 385] for i in ix]); y, _ = rnn(emb(xb[:, :-1])); lg = head(y)
            if a.kind == "gru":
                acc = (lg.argmax(-1) == xb[:, 1:]).float().mean().item(); ce = Fn.cross_entropy(lg.reshape(-1, V), xb[:, 1:].reshape(-1)).item() / 0.6931
            else:
                acc = ((lg >= 0).float() == charbits(xb[:, 1:])).all(-1).float().mean().item(); ce = 0
            # greedy sample
            c = torch.tensor([[ALPHA.index("o")]]); h = None; s = "o"
            for _ in range(200):
                y, h = rnn(emb(c), h); l = head(y)[0, -1]
                k = int(l.argmax()) if a.kind == "gru" else int(sum(int(l[i] >= 0) << i for i in range(NB)))
                s += ALPHA[k] if k < V else "#"; c = torch.tensor([[min(k, V - 1)]])
        print(f"{a.kind} step {step} acc={acc:.3f} bpc={ce:.3f}  {s!r}", flush=True)
