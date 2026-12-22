"""Train a binary threshold RNN that the Life hardware can run exactly.

Units: n_char*2 char-bit units (each char bit in an excitatory and an inhibitory copy) + hidden units.
Update: x(t+1) = step(W x(t) - theta); W_ij in {0, s_j}; each row has exactly F nonzeros.
Teacher forcing: the char-bit units are clamped to the true character; their pre-activations are
trained (BCE) to predict the next character's bits. Hidden units are binary (straight-through).
"""
import argparse, math, os, time, json
import numpy as np, torch, torch.nn as nn, torch.nn.functional as Fn

ALPHA = "\n ,.abcdefghijklmnopqrstuvwxyz"


def load(path, maxchars=None):
    s = open(path).read()
    if maxchars: s = s[:maxchars]
    idx = {c: i for i, c in enumerate(ALPHA)}
    return np.array([idx[c] for c in s if c in idx], dtype=np.int64)


class STEStep(torch.autograd.Function):
    @staticmethod
    def forward(ctx, a, tau):
        ctx.save_for_backward(a); ctx.tau = tau
        return (a >= 0).to(a.dtype)

    @staticmethod
    def backward(ctx, g):
        a, = ctx.saved_tensors
        s = torch.sigmoid(a / ctx.tau)
        return g * s * (1 - s) / ctx.tau, None


class BinRNN(nn.Module):
    def __init__(self, n_units, n_bits, F, frac_exc, dale=True, seed=0):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        self.n, self.nb, self.F = n_units, n_bits, F
        nh = n_units - 2 * n_bits
        # unit order: [char bits E (nb)] [char bits I (nb)] [hidden]
        sign = torch.ones(n_units)
        sign[n_bits:2 * n_bits] = -1
        ne = int(round(frac_exc * nh))
        hs = torch.ones(nh); hs[ne:] = -1
        sign[2 * n_bits:] = hs
        if not dale: sign[:] = 0
        self.register_buffer("sign", sign)
        self.dale = dale
        self.A = nn.Parameter(torch.randn(n_units, n_units, generator=g) * 0.5)   # latent magnitudes (or signed if not dale)
        self.theta = nn.Parameter(torch.zeros(n_units))
        self.h0 = nn.Parameter(torch.randn(nh, generator=g) * 0.1)

    def weights(self):
        """Hard ternary weights (forward) with straight-through gradient to A."""
        A = self.A
        if self.dale:
            mag = A.abs()
            top = torch.topk(mag, self.F, dim=1).indices
            mask = torch.zeros_like(A).scatter_(1, top, 1.0)
            Wh = mask * self.sign[None, :]
            Ws = torch.tanh(A).abs() * self.sign[None, :]      # soft surrogate
        else:
            mag = A.abs()
            top = torch.topk(mag, self.F, dim=1).indices
            mask = torch.zeros_like(A).scatter_(1, top, 1.0)
            Wh = mask * torch.sign(A)
            Ws = torch.tanh(A)
        return Ws + (Wh - Ws).detach()

    def forward(self, chars, tau=1.0, hard_theta=False):
        """chars: (B, T) int. Returns per-step char-bit logits (B, T-1, nb) for predicting chars[:,1:]."""
        B, T = chars.shape
        bits = ((chars[..., None] >> torch.arange(self.nb)) & 1).float()      # (B,T,nb)
        W = self.weights()
        th = self.theta
        if hard_theta:
            th = th + (torch.round(th) - th).detach()
        nh = self.n - 2 * self.nb
        h = STEStep.apply(self.h0, 1.0).expand(B, nh)
        outs = []
        for t in range(T - 1):
            x = torch.cat([bits[:, t], bits[:, t], h], 1)   # both sign copies hold the bit value
            a = x @ W.t() - th
            outs.append(a[:, :self.nb])
            h = STEStep.apply(a[:, 2 * self.nb:], tau)
        return torch.stack(outs, 1)


def evaluate_greedy(model, length=400, first="o"):
    """Free-running generation with exact integer arithmetic (the hardware semantics)."""
    W = model.weights().detach().round().long()
    th = torch.round(model.theta.detach()).long()
    nb = model.nb
    c = ALPHA.index(first)
    h = (model.h0.detach() >= 0).long()
    out = first
    for t in range(length):
        bits = torch.tensor([(c >> k) & 1 for k in range(nb)])
        x = torch.cat([bits, bits, h])
        a = W @ x - th
        nxt = (a >= 0).long()
        c = int(sum(int(nxt[k]) << k for k in range(nb)))
        h = nxt[2 * nb:]
        out += ALPHA[c] if c < len(ALPHA) else "#"
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/open_k1000.txt")
    ap.add_argument("--units", type=int, default=128)
    ap.add_argument("--F", type=int, default=64)
    ap.add_argument("--exc", type=float, default=0.5)
    ap.add_argument("--nodale", action="store_true")
    ap.add_argument("--steps", type=int, default=6000)
    ap.add_argument("--bs", type=int, default=128)
    ap.add_argument("--T", type=int, default=96)
    ap.add_argument("--lr", type=float, default=3e-3)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--out", default="data/model.pt")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    torch.manual_seed(a.seed)
    d = load(a.data)
    nv = len(d) // 20
    dtr, dva = torch.from_numpy(d[nv:]), torch.from_numpy(d[:nv])
    m = BinRNN(a.units, 5, a.F, a.exc, dale=not a.nodale, seed=a.seed)
    opt = torch.optim.Adam(m.parameters(), lr=a.lr)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=a.steps, pct_start=0.05)
    t0 = time.time()
    log = []
    for step in range(a.steps + 1):
        if step % 500 == 0 or step == a.steps:
            with torch.no_grad():
                ix = torch.randint(0, len(dva) - a.T * 4, (64,), generator=torch.Generator().manual_seed(1))
                xb = torch.stack([dva[i:i + a.T * 4] for i in ix])
                lg = m(xb, hard_theta=True)
                tgt = ((xb[:, 1:, None] >> torch.arange(5)) & 1).float()
                bce = Fn.binary_cross_entropy_with_logits(lg * 4.0, tgt).item()
                acc = ((lg >= 0).float() == tgt).all(-1).float().mean().item()
            s = evaluate_greedy(m, 300)
            print(f"step {step} t={time.time()-t0:.0f}s val_bitbce(x4)={bce:.3f} char_acc={acc:.3f}\n  {s[:300]!r}", flush=True)
            log.append(dict(step=step, bce=bce, acc=acc, sample=s))
        if step == a.steps: break
        ix = torch.randint(0, len(dtr) - a.T, (a.bs,))
        xb = torch.stack([dtr[i:i + a.T] for i in ix])
        tau = 1.0
        lg = m(xb, tau=tau, hard_theta=step > a.steps // 2)
        tgt = ((xb[:, 1:, None] >> torch.arange(5)) & 1).float()
        loss = Fn.binary_cross_entropy_with_logits(lg * 0.5, tgt)
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    torch.save(dict(state=m.state_dict(), args=vars(a), log=log), a.out)


if __name__ == "__main__":
    main()
