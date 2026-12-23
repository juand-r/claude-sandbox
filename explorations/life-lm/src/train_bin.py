"""Train the Life machine's binary threshold RNN (exact semantics: src/exact_model.py).

Forward pass during training IS the exact integer model:
  W = sign(A) on the top-F entries of |A| in each row, 0 elsewhere (ternary, exactly F nonzeros per row);
  theta = round(theta_latent), then clamped so that T = theta + I lies in [1, F];
  binary units, fire iff u = W x - theta + 0.5 > 0 (i.e. W x >= theta); units 0..4 teacher-forced.
Backward pass: straight-through (identity) for A and theta; sigmoid'(u/tau)/tau for the hidden units.
Loss: BCE of s_out * u on units 0..4 against the bits of the next character.
Training is stateful truncated BPTT: B parallel streams through the training text, T steps per update,
the (binary) hidden state carried over between updates.

Diagnostic modes (not exportable): --wq float (unconstrained float W and theta), --unit sigmoid (continuous units).

--feedback mixed (training only; evaluation stays teacher-forced): the character units fed in at each step are the
copies the network computed at the previous step, except that for a bit whose majority over the R copies is wrong
all R copies get the true bit. This is free running with the network's own mistakes corrected; it shows training
the disagreeing copies that free running feeds back (docs/PLAN.md item 15).
"""
import argparse, json, math, os, sys, time
import numpy as np, torch, torch.nn.functional as Fn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exact_model import ALPHA, NB, load_split, load_model, ExactModel

NL = ALPHA.index("\n")
SEL_CHARS = 300_000        # held-out tail of the training split for checkpoint selection (--sel tail)


class Recurrence(torch.autograd.Function):
    """u_t = pre_t + h(t) Wh^T,  h(t+1) = f(u_t[:, nc:]) for t = 0..T-1 (units 0..nc-1 are the char units).
    f = exact step (u > 0) with surrogate derivative sigmoid'(u/tau)/tau in the backward pass, or (diagnostic)
    f = sigmoid(u/tau), whose exact derivative is the same formula. Optional Gaussian noise is added to the
    hidden pre-activations before f (forward and backward use the noisy value).
    Returns u of units 0..nc-1 (B, T, nc) and h(T)."""
    @staticmethod
    def forward(ctx, pre, Wh, h, tau, noise, sigmoid_units, nc):
        B, T, N = pre.shape
        U = torch.empty_like(pre)
        H = torch.empty(B, T, Wh.shape[1])
        WhT = Wh.t().contiguous()
        for t in range(T):
            H[:, t] = h
            u = torch.addmm(pre[:, t], h, WhT)
            if noise > 0:
                u[:, nc:] += noise * torch.randn(B, N - nc)
            U[:, t] = u
            h = torch.sigmoid(u[:, nc:] / tau) if sigmoid_units else (u[:, nc:] > 0).to(u.dtype)
        ctx.save_for_backward(U, H, Wh)
        ctx.tau, ctx.nc = tau, nc
        return U[:, :, :nc].clone(), h

    @staticmethod
    def backward(ctx, g_out, g_h):
        U, H, Wh = ctx.saved_tensors
        B, T, N = U.shape
        nc = ctx.nc
        s = torch.sigmoid(U[:, :, nc:] / ctx.tau)
        D = s * (1 - s) / ctx.tau                      # dh(t+1)/du_t (surrogate for the step)
        gU = torch.zeros_like(U)
        gU[:, :, :nc] = g_out
        gh = torch.zeros(B, N - nc) if g_h is None else g_h
        for t in range(T - 1, -1, -1):
            gU[:, t, nc:] = gh * D[:, t]
            gh = gU[:, t] @ Wh
        gWh = gU.reshape(-1, N).t() @ H.reshape(-1, N - nc)
        return gU, gWh, gh, None, None, None, None


class RecurrenceK(torch.autograd.Function):
    """General recurrence over the full state x(s) = [char units, hidden units], s = 0..K*T-1, with K network steps
    per character: u_s = bias + x(s) W^T, and every unit of x(s+1) is step(u_s), except that at the steps where a
    character is read (s + 1 a multiple of K) the char units are replaced by the input:
      feedback 'true':  the true character's bits (teacher forcing);
      feedback 'mixed': the computed copies, except for bits whose majority is wrong, which get the true bit.
    At the other steps the char units are computed like hidden units and fed back as they are; this is what the
    machine does in free running. Fed-in char units carry no gradient. The surrogate derivative
    sigmoid'(u/tau)/tau is used for every computed unit. With K = 1 and feedback 'true' this is Recurrence.
    xtrue (B, T, nc): the true char units of characters 0..T-1. Returns u of the char units at the steps that
    predict characters 1..T, (B, T, nc), and the hidden units of x(K*T)."""
    @staticmethod
    def forward(ctx, bias, W, h, xtrue, tau, noise, nc, R, K, mixed):
        B, T, _ = xtrue.shape
        N, S = W.shape[0], K * T
        U = torch.empty(B, S, N)
        X = torch.empty(B, S, N)
        WT = W.t().contiguous()
        x = torch.cat([xtrue[:, 0], h], 1)
        for t in range(S):
            X[:, t] = x
            u = torch.addmm(bias, x, WT)
            if noise > 0:
                u[:, nc:] += noise * torch.randn(B, N - nc)
            U[:, t] = u
            x = (u > 0).to(u.dtype)
            if (t + 1) % K == 0 and t + 1 < S:
                true = xtrue[:, (t + 1) // K]
                if mixed:
                    comp = x[:, :nc].reshape(B, R, NB)
                    majority = (2 * comp.sum(1) > R).to(u.dtype)
                    right = (majority == true.reshape(B, R, NB)[:, 0]).unsqueeze(1)
                    x[:, :nc] = torch.where(right, comp, true.reshape(B, R, NB)).reshape(B, nc)
                else:
                    x[:, :nc] = true
        ctx.save_for_backward(U, X, W)
        ctx.tau, ctx.nc, ctx.K = tau, nc, K
        return U[:, K - 1::K, :nc].clone(), x[:, nc:]

    @staticmethod
    def backward(ctx, g_out, g_h):
        U, X, W = ctx.saved_tensors
        B, S, N = U.shape
        nc, K = ctx.nc, ctx.K
        sg = torch.sigmoid(U / ctx.tau)
        D = sg * (1 - sg) / ctx.tau                     # dx(s+1)/du_s for computed units (surrogate)
        gU = torch.zeros_like(U)
        gU[:, K - 1::K, :nc] = g_out
        gx = torch.zeros(B, N)                          # dL/dx(s+1), excluding the path through u_{s+1} added below
        if g_h is not None:
            gx[:, nc:] = g_h
        for t in range(S - 1, -1, -1):
            if (t + 1) % K == 0:
                gx[:, :nc] = 0                          # char units of x(t+1) were fed in, not computed
            gU[:, t] += gx * D[:, t]
            gx = gU[:, t] @ W
        gW = gU.reshape(-1, N).t() @ X.reshape(-1, N)
        return gU.sum((0, 1)), gW, gx[:, nc:], None, None, None, None, None, None, None


class Net(torch.nn.Module):
    def __init__(s, N, F, code, wq="ternary", unit="step", seed=0, init_scale=1.0, R=1, K=1):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        assert R % 2 == 1, "R copies per char bit: odd, so that the majority is defined"
        s.N, s.F, s.wq, s.unit, s.R, s.nc, s.K = N, F, wq, unit, R, NB * R, K
        s.code = list(code)
        scale = init_scale if wq == "ternary" else 1 / math.sqrt(N)
        s.A = torch.nn.Parameter(torch.randn(N, N, generator=g) * scale)
        s.theta = torch.nn.Parameter(torch.zeros(N))
        bits = torch.tensor([[(c >> k) & 1 for k in range(NB)] for c in code], dtype=torch.float32)
        s.register_buffer("bits", bits)                      # (30, NB)
        # state of the char units: copy j of bit k is unit j*NB + k (units 0..4 = copy 0)
        s.register_buffer("xbits", bits.repeat(1, R), persistent=False)   # (30, NB*R)
        s.register_buffer("h0", torch.zeros(N - s.nc))       # set by choose_h0 before export
        s.lam = 1.0                                           # blend factor for wq == 'blend'

    def hard(s):
        """(W, theta) used in the forward pass: exact integers (as floats) for wq == 'ternary';
        float latents for 'float'; for 'blend' latent + lam * (exact - latent), i.e. exact when lam == 1.
        The gradient goes to the latents unchanged (straight-through)."""
        if s.wq == "float":
            return s.A, s.theta
        A = s.A
        top = torch.topk(A.abs(), s.F, dim=1).indices
        mask = torch.zeros_like(A).scatter_(1, top, 1.0)
        Wq = mask * torch.where(A >= 0, 1.0, -1.0)
        I = (Wq < 0).sum(1).to(A.dtype)
        th = torch.clamp(torch.round(s.theta) + I, 1, s.F) - I
        lam = s.lam if s.wq == "blend" else 1.0
        return A + lam * (Wq - A).detach(), s.theta + lam * (th - s.theta).detach()

    def exact(s):
        return s.unit == "step" and (s.wq == "ternary" or (s.wq == "blend" and s.lam == 1.0))

    def run(s, chars, h, tau=1.0, noise=0.0, feedback="true"):
        """chars (B, T+1) alphabet indices, h (B, N-nc) hidden state at the time of chars[:, 0].
        Returns u of the char units (B, T, nc), predicting chars[:, 1:], and the final hidden state.
        feedback: 'true' (teacher forcing) or 'mixed' (see the module docstring)."""
        W, theta = s.hard()
        assert feedback in ("true", "mixed"), feedback
        if feedback == "mixed" or s.K > 1:
            assert s.unit == "step", "K > 1 and mixed feedback are implemented for step units only"
            return RecurrenceK.apply(0.5 - theta, W, h, s.xbits[chars[:, :-1]], tau, noise, s.nc, s.R, s.K,
                                     feedback == "mixed")
        pre = s.xbits[chars[:, :-1]] @ W[:, :s.nc].t() - theta + 0.5   # (B, T, N): char-unit part + threshold
        return Recurrence.apply(pre, W[:, s.nc:], h, tau, noise, s.unit == "sigmoid", s.nc)

    def decode(s, u):
        """Predicted bits (..., NB) from char-unit pre-activations (..., nc): majority over the R copies."""
        votes = (u > 0).float().reshape(*u.shape[:-1], s.R, NB).sum(-2)
        return (2 * votes > s.R).float()

    @torch.no_grad()
    def tf_eval(s, chars, h, chunk=8192):
        """Teacher-forced eval of one batch of streams chars (B, L+1) from state h.
        Returns per-position correctness (B, L) bool and the final state."""
        res = []
        for i in range(0, chars.shape[1] - 1, chunk):
            c = chars[:, i:i + chunk + 1]
            u, h = s.run(c, h)
            res.append((s.decode(u) == s.bits[c[:, 1:]]).all(-1))
        return torch.cat(res, 1), h

    @torch.no_grad()
    def choose_h0(s, train, n=20000):
        """h0 := the hidden state at the last '\\n' of the first n training chars, running from zeros."""
        c = torch.from_numpy(train[:n])
        last = int(np.nonzero(train[:n] == NL)[0][-1])
        _, h = s.run(c[None, :last + 1], torch.zeros(1, s.N - s.nc))   # state at the time of chars[last]
        s.h0.copy_(h[0])

    @torch.no_grad()
    def export(s):
        assert s.exact()
        W, theta = s.hard()
        return dict(W=W.round().to(torch.int8).numpy(), theta=theta.round().to(torch.int32).numpy(),
                    h0=s.h0.round().to(torch.uint8).numpy(), code=np.array(s.code, dtype=np.int64), R=s.R, K=s.K)


def fast_eval(m, val, nseq=64, L=4096, burn=128):
    """Monitoring only: nseq val chunks of L chars from h0, first `burn` predictions not counted."""
    starts = np.linspace(0, len(val) - L - 2, nseq).astype(np.int64)
    c = torch.from_numpy(np.stack([val[i:i + L + 1] for i in starts]))
    ok, _ = m.tf_eval(c, m.h0.expand(nseq, -1).clone())
    return ok[:, burn:].float().mean().item()


def full_eval(m, val):
    """The reported metric: one continuous teacher-forced stream over the whole val split from x(0) = ['\\n', h0]."""
    c = torch.from_numpy(np.concatenate([[NL], val]))[None]
    ok, _ = m.tf_eval(c, m.h0[None].clone())
    return int(ok.sum()), ok.shape[1]


def swap(m, ema):
    """Exchange the model's latents with the EMA copies (calling it twice restores)."""
    for k, v in ema.items():
        p = getattr(m, k).data
        tmp = p.clone()
        p.copy_(v)
        v.copy_(tmp)


def project_float(st, F, scale):
    """Float-weight checkpoint -> ternary latents. Per row, A and the pre-activation are divided by
    alpha = mean |A| over the row's top-F entries (a positive row scale does not change the step); the forward
    pass then uses sign(A) on the top-F. u = A x - theta + 0.5 ~ alpha (W x - theta') + 0.5 gives
    theta' = (theta - 0.5) / alpha + 0.5. The latents are scaled by `scale` (sets the flip speed under Adam)."""
    A, th = st["A"], st["theta"]
    alpha = torch.topk(A.abs(), F, dim=1).values.mean(1)
    st = dict(st)
    st["A"] = A / alpha[:, None] * scale
    st["theta"] = (th - 0.5) / alpha + 0.5
    return st


def parse_code(spec):
    if spec == "default":
        return list(range(len(ALPHA)))
    if spec.endswith(".json"):
        return json.load(open(spec))["code"]
    return [int(v) for v in spec.split(",")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/open_k1000.txt")
    ap.add_argument("--N", type=int, default=128)
    ap.add_argument("--R", type=int, default=1, help="copies of each char bit (units j*5+k, odd; majority decode)")
    ap.add_argument("--F", type=int, default=64)
    ap.add_argument("--code", default="default", help="'default', comma list of 30 codes, or a .json with 'code'")
    ap.add_argument("--wq", default="ternary", choices=["ternary", "float", "blend"])
    ap.add_argument("--blend", default="0,0.3", help="blend factor ramps 0 -> 1 between these fractions of steps")
    ap.add_argument("--unit", default="step", choices=["step", "sigmoid"])
    ap.add_argument("--steps", type=int, default=20000)
    ap.add_argument("--bs", type=int, default=128)
    ap.add_argument("--T", type=int, default=128)
    ap.add_argument("--lr", type=float, default=3e-3)
    ap.add_argument("--lr_theta", type=float, default=3.0, help="theta lr = lr * this")
    ap.add_argument("--warmup", type=int, default=300)
    ap.add_argument("--tau", type=float, default=2.0, help="surrogate width for hidden units")
    ap.add_argument("--noise", type=float, default=0.0, help="std of noise added to hidden pre-activations")
    ap.add_argument("--s_out", type=float, default=0.5, help="logit = s_out * u for the char units")
    ap.add_argument("--clip", type=float, default=1.0)
    ap.add_argument("--init_scale", type=float, default=1.0, help="std of the latent A at init (ternary)")
    ap.add_argument("--eval_every", type=int, default=1000)
    ap.add_argument("--init", default="", help="start from this .pt (latents)")
    ap.add_argument("--sel", default="val", choices=["val", "tail"],
                    help="checkpoint selection on the val split or on the last SEL_CHARS training chars (held out)")
    ap.add_argument("--ema", type=float, default=0.0, help="if > 0: EMA decay of the latents; evaluate/save the EMA")
    ap.add_argument("--K", type=int, default=1, help="network steps per character (the machine runs K per character)")
    ap.add_argument("--feedback", default="true", choices=["true", "mixed"],
                    help="character units fed in during training (evaluation is always teacher-forced)")
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--name", required=True)
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    torch.manual_seed(a.seed)
    rng = np.random.default_rng(a.seed)
    out = f"data/runs/{a.name}"
    train, val = load_split(a.data)
    if a.sel == "tail":        # select checkpoints on held-out training text, so the val split stays unused
        train, sel = train[:-SEL_CHARS], train[-SEL_CHARS:]
    else:
        sel = val
    code = parse_code(a.code)
    m = Net(a.N, a.F, code, a.wq, a.unit, a.seed, a.init_scale, a.R, a.K)
    if a.init:
        ck = torch.load(a.init)
        st = ck["state"]
        if ck["args"]["wq"] == "float" and a.wq in ("ternary", "blend"):
            st = project_float(st, a.F, a.init_scale)
        assert torch.equal(st["bits"], m.bits), "--code differs from the code table of the --init checkpoint"
        m.load_state_dict(st)
    opt = torch.optim.Adam([dict(params=[m.A], lr=a.lr), dict(params=[m.theta], lr=a.lr * a.lr_theta)])
    base = [g["lr"] for g in opt.param_groups]
    dtr = torch.from_numpy(train)
    Ltr = len(train)
    pos = torch.from_numpy(rng.integers(0, Ltr, a.bs))
    ar = torch.arange(a.T + 1)
    h = torch.zeros(a.bs, a.N - m.nc)
    log, t0, best = [], time.time(), -1.0
    ema = {k: getattr(m, k).detach().clone() for k in ("A", "theta")} if a.ema else {}
    print(" ".join(sys.argv), flush=True)
    b0, b1 = (float(v) * a.steps for v in a.blend.split(","))
    for step in range(a.steps + 1):
        m.lam = min(1.0, max(0.0, (step - b0) / max(1.0, b1 - b0))) if a.wq == "blend" else 1.0
        if step % a.eval_every == 0 or step == a.steps:
            m.choose_h0(train)
            acc = raw_acc = fast_eval(m, sel)
            use_ema = False
            if ema:                                    # also evaluate the EMA latents; keep whichever is better
                swap(m, ema)
                m.choose_h0(train)
                acc = fast_eval(m, sel)
                use_ema = acc > raw_acc
                if not use_ema:
                    swap(m, ema)
                    m.choose_h0(train)
                    acc = raw_acc
            rec = dict(step=step, t=round(time.time() - t0), fast_acc=round(acc, 4), raw_acc=round(raw_acc, 4),
                       use_ema=use_ema, lam=round(m.lam, 3))
            if m.exact():
                em = m.export()
                rec["sample"] = ExactModel(**em).generate(160)
            print(json.dumps(rec), flush=True)
            log.append(rec)
            exportable = a.unit == "step" and a.wq in ("ternary", "blend")
            if acc > best and (m.exact() or not exportable):
                best = acc
                torch.save(dict(state=m.state_dict(), args=vars(a), step=step, fast_acc=acc), out + ".pt")
            if use_ema:
                swap(m, ema)
        if step == a.steps:
            break
        f = min(1.0, (step + 1) / a.warmup) * 0.5 * (1 + math.cos(math.pi * step / a.steps))
        for g, b in zip(opt.param_groups, base):
            g["lr"] = b * max(f, 0.02)
        chars = dtr[(pos[:, None] + ar) % Ltr]
        pos = (pos + a.T) % Ltr
        u, h = m.run(chars, h, a.tau, a.noise, a.feedback)
        h = h.detach()
        loss = Fn.binary_cross_entropy_with_logits(a.s_out * u, m.xbits[chars[:, 1:]])
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(), a.clip)
        opt.step()
        for k, v in ema.items():
            v.mul_(a.ema).add_(getattr(m, k).detach(), alpha=1 - a.ema)
        if step % 100 == 0:
            tacc = (m.decode(u) == m.bits[chars[:, 1:]]).all(-1).float().mean().item()
            print(f"step {step} loss {loss.item():.4f} train_acc {tacc:.4f} t={time.time() - t0:.0f}s", flush=True)
    # final: best checkpoint (by fast eval), exact export, full-val eval in torch and in exact_model.py
    ck = torch.load(out + ".pt")
    m.load_state_dict(ck["state"])
    m.choose_h0(train)
    res = dict(cmd=" ".join(sys.argv), args=vars(a), best_step=ck["step"], fast_acc=ck["fast_acc"], log=log)
    m.lam = 1.0
    if m.exact():
        ok, n = full_eval(m, val)
        em = m.export()
        np.savez(out + ".npz", **{k: np.asarray(em[k]).astype(dt) for k, dt in
                                  [("W", np.int8), ("theta", np.int32), ("h0", np.uint8), ("code", np.int64),
                                   ("R", np.int64), ("K", np.int64)]})
        ex = load_model(out + ".npz")
        ok2, okbits = ex.teacher_forced(val)
        print(f"full val: torch {ok}/{n} = {ok / n:.4f}; exact_model {ok2}/{len(val)} = {ok2 / len(val):.4f}")
        assert ok == ok2 and n == len(val), "training-time hard model and exported model disagree"
        res.update(val_acc=ok / n, val_correct=ok, val_chars=n, val_bit_acc=okbits / (NB * n),
                   clamped=ex.n_clamped, sample=ex.generate(300))
        print(repr(res["sample"]))
    json.dump(res, open(out + ".json", "w"), indent=1)


if __name__ == "__main__":
    main()
