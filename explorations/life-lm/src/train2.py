"""Binary threshold RNN for the Life machine, trained by annealed relaxation.

Hardware semantics (exact, integer):
  x(t+1)_i = [ sum_j W_ij x(t)_j >= theta_i ],  W_ij in {0, s_j},  s_j = +1 (excitatory) / -1 (inhibitory),
  exactly F nonzeros per row; units 0..nb-1 and nb..2nb-1 are the char bits (E and I copies).
Training: x -> sigmoid(a / tau) with tau annealed; weights W = s_j * sigmoid(A_ij / tw) relaxed masks,
annealed and finally projected to the top-F per row. Phase 3 fine-tunes with straight-through hard steps.
"""
import argparse, math, time, json
import numpy as np, torch, torch.nn as nn, torch.nn.functional as Fn

ALPHA = "\n ,.abcdefghijklmnopqrstuvwxyz"
NB = 5


def load(path):
    s = open(path).read()
    idx = {c: i for i, c in enumerate(ALPHA)}
    return np.array([idx[c] for c in s if c in idx], dtype=np.int64)


def charbits(c):
    return ((c[..., None] >> torch.arange(NB)) & 1).float()


class Model(nn.Module):
    def __init__(s, n, F, exc, dale=True, seed=0):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        s.n, s.F, s.dale = n, F, dale
        nh = n - 2 * NB
        sign = torch.ones(n); sign[NB:2 * NB] = -1
        ne = int(round(exc * nh)); hs = torch.ones(nh); hs[ne:] = -1; sign[2 * NB:] = hs
        s.register_buffer("sign", sign)
        s.A = nn.Parameter(torch.randn(n, n, generator=g) * 1.0 - (0.0 if F > n // 2 else 1.0))
        s.theta = nn.Parameter(torch.zeros(n))
        s.h0 = nn.Parameter(torch.zeros(nh))

    def W(s, mode, tw=1.0):
        if mode == "soft":
            m = torch.sigmoid(s.A / tw)
        else:   # hard top-F with straight-through to the soft mask
            soft = torch.sigmoid(s.A / tw)
            top = torch.topk(s.A, s.F, dim=1).indices
            hard = torch.zeros_like(s.A).scatter_(1, top, 1.0)
            m = soft + (hard - soft).detach()
        return m * s.sign[None, :]

    def run(s, chars, tau, wmode, tw, hard_units=False, hard_theta=False):
        B, T = chars.shape
        bits = charbits(chars)
        W = s.W(wmode, tw)
        th = s.theta
        if hard_theta:
            th = th + (torch.round(th) - th).detach()
        nh = s.n - 2 * NB
        if hard_units:
            h = (s.h0 >= 0).float().expand(B, nh)
        else:
            h = torch.sigmoid(s.h0 / tau).expand(B, nh)
        outs = []
        for t in range(T - 1):
            x = torch.cat([bits[:, t], bits[:, t], h], 1)
            a = x @ W.t() - th
            outs.append(a[:, :NB])
            ah = a[:, 2 * NB:]
            if hard_units:
                soft = torch.sigmoid(ah / tau)
                h = soft + ((ah >= 0).float() - soft).detach()
            else:
                h = torch.sigmoid(ah / tau)
        return torch.stack(outs, 1)

    def export(s):
        top = torch.topk(s.A, s.F, dim=1).indices
        M = torch.zeros_like(s.A).scatter_(1, top, 1.0)
        W = (M * s.sign[None, :]).round().long()
        th = torch.round(s.theta).long()
        h0 = (s.h0 >= 0).long()
        return W, th, h0


def generate(W, th, h0, first, n):
    c = ALPHA.index(first); h = h0.clone(); out = first
    for _ in range(n):
        b = torch.tensor([(c >> k) & 1 for k in range(NB)])
        x = torch.cat([b, b, h])
        nxt = ((W @ x - th) >= 0).long()
        c = int(sum(int(nxt[k]) << k for k in range(NB))); h = nxt[2 * NB:]
        out += ALPHA[c] if c < len(ALPHA) else "#"
    return out


def hard_eval(model, data, T=384, nseq=64):
    W, th, h0 = model.export()
    g = torch.Generator().manual_seed(1)
    ix = torch.randint(0, len(data) - T, (nseq,), generator=g)
    xb = torch.stack([data[i:i + T] for i in ix])
    bits = charbits(xb)
    h = h0.expand(nseq, -1).float(); Wf = W.float(); thf = th.float()
    ok = 0; tot = 0
    for t in range(T - 1):
        x = torch.cat([bits[:, t], bits[:, t], h], 1)
        a = x @ Wf.t() - thf
        pred = (a[:, :NB] >= 0).float()
        ok += (pred == bits[:, t + 1]).all(-1).sum().item(); tot += nseq
        h = (a[:, 2 * NB:] >= 0).float()
    return ok / tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/open_k1000.txt")
    ap.add_argument("--n", type=int, default=128)
    ap.add_argument("--F", type=int, default=64)
    ap.add_argument("--exc", type=float, default=0.5)
    ap.add_argument("--steps", type=int, default=9000)
    ap.add_argument("--bs", type=int, default=128)
    ap.add_argument("--T", type=int, default=96)
    ap.add_argument("--lr", type=float, default=1e-2)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--out", default="data/model2.pt")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    torch.set_num_threads(a.threads); torch.manual_seed(a.seed)
    d = torch.from_numpy(load(a.data)); nv = len(d) // 20
    dtr, dva = d[nv:], d[:nv]
    m = Model(a.n, a.F, a.exc, seed=a.seed)
    opt = torch.optim.Adam(m.parameters(), lr=a.lr)
    S = a.steps; p1, p2 = int(0.45 * S), int(0.8 * S)
    t0 = time.time()
    for step in range(S + 1):
        # schedule: phase 1 soft units + soft weights; phase 2 anneal; phase 3 hard (STE)
        f = step / S
        if step < p1:
            tau = 4.0 * (0.25 ** (step / p1)) + 0.5; tw = 1.0; wmode = "soft"; hu = False
        elif step < p2:
            r = (step - p1) / (p2 - p1)
            tau = 1.5 * (1 - r) + 0.5 * r; tw = 1.0 * (1 - r) + 0.2 * r; wmode = "hard"; hu = False
        else:
            tau = 0.5; tw = 0.2; wmode = "hard"; hu = True
        for gr in opt.param_groups:
            gr["lr"] = a.lr * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * f)))
        ix = torch.randint(0, len(dtr) - a.T, (a.bs,))
        xb = torch.stack([dtr[i:i + a.T] for i in ix])
        lg = m.run(xb, tau, wmode, tw, hard_units=hu, hard_theta=step >= p2)
        tgt = charbits(xb[:, 1:])
        loss = Fn.binary_cross_entropy_with_logits(lg / max(tau, 0.5), tgt)
        # sparsity pressure in the soft phase: masks should sum to about F per row
        if wmode == "soft":
            loss = loss + 1e-3 * ((torch.sigmoid(m.A).sum(1) - a.F) ** 2).mean() / a.F
        opt.zero_grad(); loss.backward(); opt.step()
        if step % 750 == 0 or step == S:
            acc = hard_eval(m, dva)
            W, th, h0 = m.export()
            print(f"step {step} t={time.time()-t0:.0f}s tau={tau:.2f} loss={loss.item():.3f} HARD char_acc={acc:.3f}", flush=True)
            print("   ", repr(generate(W, th, h0, "o", 240)), flush=True)
    W, th, h0 = m.export()
    torch.save(dict(state=m.state_dict(), args=vars(a), W=W, theta=th, h0=h0), a.out)


if __name__ == "__main__":
    main()
