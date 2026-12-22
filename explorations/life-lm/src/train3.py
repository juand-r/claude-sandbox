"""Binary threshold RNN, the exact model the Life machine runs.

State s(t) in {-1,+1}^N. Units 0..4 are the character bits (bit k of the char code); the rest are hidden.
Update (all units at once):   s_i(t+1) = +1  iff  sum_j W_ij s_j(t) >= tau_i,   else -1.
W_ij in {-1,0,+1} with exactly F nonzeros per row (F = N gives dense +-1); tau_i integer.
Training: teacher forcing (char bits clamped to the data), straight-through estimator for the sign.
"""
import argparse, math, time, json
import numpy as np, torch, torch.nn as nn, torch.nn.functional as Fn

ALPHA = "\n ,.abcdefghijklmnopqrstuvwxyz"
NB = 5


def load(path):
    s = open(path).read()
    idx = {c: i for i, c in enumerate(ALPHA)}
    return np.array([idx[c] for c in s if c in idx], dtype=np.int64)


def pm_bits(c):
    """char codes (...,) -> (..., NB) in {-1,+1}"""
    return (((c[..., None] >> torch.arange(NB)) & 1) * 2 - 1).float()


class SignSTE(torch.autograd.Function):
    @staticmethod
    def forward(ctx, a, width):
        ctx.save_for_backward(a); ctx.width = width
        return torch.where(a >= 0, 1.0, -1.0)

    @staticmethod
    def backward(ctx, g):
        a, = ctx.saved_tensors
        return g * (a.abs() <= ctx.width).float() / ctx.width, None


class Net(nn.Module):
    def __init__(s, N, F, seed=0):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        s.N, s.F = N, F
        s.Wf = nn.Parameter(torch.randn(N, N, generator=g) * 0.1)
        s.tau = nn.Parameter(torch.zeros(N))
        s.h0 = nn.Parameter(torch.randn(N - NB, generator=g) * 0.1)

    def hardW(s):
        """forward: ternary with exactly F nonzeros per row; backward: identity to Wf (STE)."""
        if s.F == s.N:
            Wh = torch.where(s.Wf >= 0, 1.0, -1.0)
        else:
            top = torch.topk(s.Wf.abs(), s.F, dim=1).indices
            M = torch.zeros_like(s.Wf).scatter_(1, top, 1.0)
            Wh = M * torch.where(s.Wf >= 0, 1.0, -1.0)
        return s.Wf + (Wh - s.Wf).detach()

    def hardtau(s):
        """integer threshold with the parity rule: sum of F terms of +-1 has the parity of F,
        so only thresholds of that parity matter; we round to the nearest such integer."""
        t = s.tau * math.sqrt(s.F)
        tq = 2 * torch.round((t - s.F) / 2) + s.F
        return t + (tq - t).detach()

    def forward(s, chars, burn=0, width=1.0):
        B, T = chars.shape
        cb = pm_bits(chars)
        W = s.hardW(); tau = s.hardtau()
        sc = 1.0 / math.sqrt(s.F)
        h = SignSTE.apply(s.h0, 1.0).expand(B, -1)
        logits = []
        for t in range(T - 1):
            x = torch.cat([cb[:, t], h], 1)
            a = (x @ W.t() - tau) * sc          # scaled pre-activation; sign(a) is the hardware decision
            if t >= burn:
                logits.append(a[:, :NB])
            h = SignSTE.apply(a[:, NB:], width)
        return torch.stack(logits, 1)

    @torch.no_grad()
    def export(s):
        W = s.hardW().round().long(); tau = s.hardtau().round().long()
        h0 = torch.where(s.h0 >= 0, 1, -1).long()
        return W, tau, h0


def run_exact(W, tau, h0, first, n):
    """Free-running greedy generation with the exact integer semantics."""
    c = ALPHA.index(first); h = h0.clone(); out = first; codes = [c]
    for _ in range(n):
        x = torch.cat([pm_bits(torch.tensor(c)).long(), h])
        nxt = torch.where(W @ x >= tau, 1, -1)
        c = int(sum(int(nxt[k] > 0) << k for k in range(NB))); h = nxt[NB:]
        out += ALPHA[c] if c < len(ALPHA) else "#"; codes.append(c)
    return out


@torch.no_grad()
def tf_accuracy(W, tau, h0, data, T=512, nseq=64, burn=64):
    """Teacher-forced exact accuracy: fraction of steps where all 5 predicted bits are right."""
    g = torch.Generator().manual_seed(1)
    ix = torch.randint(0, len(data) - T, (nseq,), generator=g)
    xb = torch.stack([data[i:i + T] for i in ix]); cb = pm_bits(xb)
    h = h0.expand(nseq, -1).float(); Wf = W.float(); tf = tau.float(); ok = tot = 0
    for t in range(T - 1):
        x = torch.cat([cb[:, t], h], 1); a = x @ Wf.t() - tf
        pred = torch.where(a[:, :NB] >= 0, 1.0, -1.0)
        if t >= burn:
            ok += (pred == cb[:, t + 1]).all(-1).sum().item(); tot += nseq
        h = torch.where(a[:, NB:] >= 0, 1.0, -1.0)
    return ok / tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/open_k1000.txt")
    ap.add_argument("--N", type=int, default=128)
    ap.add_argument("--F", type=int, default=128)
    ap.add_argument("--steps", type=int, default=20000)
    ap.add_argument("--bs", type=int, default=128)
    ap.add_argument("--T", type=int, default=128)
    ap.add_argument("--burn", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--lscale", type=float, default=3.0, help="logit = lscale * scaled pre-activation")
    ap.add_argument("--width", type=float, default=1.0)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    torch.set_num_threads(a.threads); torch.manual_seed(a.seed)
    d = torch.from_numpy(load(a.data)); nv = len(d) // 20
    dtr, dva = d[nv:], d[:nv]
    m = Net(a.N, a.F, seed=a.seed)
    opt = torch.optim.Adam(m.parameters(), lr=a.lr)
    t0 = time.time(); best = 0
    for step in range(a.steps + 1):
        f = step / a.steps
        for gr in opt.param_groups:
            gr["lr"] = a.lr * 0.5 * (1 + math.cos(math.pi * f)) + 1e-5
        if step % 1000 == 0 or step == a.steps:
            W, tau, h0 = m.export()
            acc = tf_accuracy(W, tau, h0, dva)
            print(f"step {step} t={time.time()-t0:.0f}s exact_tf_acc={acc:.4f}", flush=True)
            print("   ", repr(run_exact(W, tau, h0, "\n", 300)), flush=True)
            if acc > best:
                best = acc
                torch.save(dict(W=W, tau=tau, h0=h0, args=vars(a), step=step, acc=acc, state=m.state_dict()), a.out)
        if step == a.steps: break
        ix = torch.randint(0, len(dtr) - a.T, (a.bs,))
        xb = torch.stack([dtr[i:i + a.T] for i in ix])
        lg = m(xb, burn=a.burn, width=a.width)
        tgt = (pm_bits(xb[:, a.burn + 1:]) + 1) / 2
        loss = Fn.binary_cross_entropy_with_logits(lg * a.lscale, tgt)
        opt.zero_grad(); loss.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
        opt.step()
        with torch.no_grad():
            m.Wf.clamp_(-1, 1)


if __name__ == "__main__":
    main()
