"""Train one model for the ball-loss pilot and evaluate it with full-softmax cross-entropy.

Protocol (same for every run):
- Training data: the first `--budget` tokens of data/train.bin. Each step samples random windows from it
  (so several epochs happen at small budgets).
- Every `--eval_every` steps: early-stopping metric on the first EARLY_STOP_TOKENS of validation.
  Cosine head: full-softmax CE with the scale refitted on the first SCALE_FIT_TOKENS of validation
  (same for every loss; needed because the ball loss drives the learned scale down, see
  docs/EXP1_ball_loss_plan.md). Dot head: plain full-softmax CE.
  Training stops after `--patience` evaluations without improvement, or at `--max_steps`.
- The best checkpoint is evaluated on full validation and test:
    ce_learned  full-softmax CE with the model's own scale (not defined for `reg`)
    ce_fitted   full-softmax CE with the scale refitted on validation (cos head only)
  Results go to runs/<name>/result.json; the training log to runs/<name>/log.jsonl.

Usage example:
  python train.py --loss ball --k 64 --budget 4000000 --d_model 256 --n_layer 4 --name ball_k64_d256_4M
"""
import argparse
import copy
import json
import math
import os
import time

import numpy as np
import torch
import torch.nn.functional as F

from lm import LM, Config, compute_loss, LOSSES, HEADS

HERE = os.path.dirname(os.path.abspath(__file__))
EARLY_STOP_TOKENS = 65_536
SCALE_FIT_TOKENS = 16_384  # early stopping refits the scale on this many validation tokens
EVAL_BATCH = 64
SCALE_MIN, SCALE_MAX = 1e-2, 1e3
MAX_FIT_ITERS = 60


def load(name):
    return torch.from_numpy(np.fromfile(os.path.join(HERE, "data", f"{name}.bin"), dtype=np.uint16).astype(np.int64))


def sample_batch(data, batch, ctx, gen):
    starts = torch.randint(0, len(data) - ctx - 1, (batch,), generator=gen)
    x = torch.stack([data[s:s + ctx] for s in starts])
    y = torch.stack([data[s + 1:s + ctx + 1] for s in starts])
    return x, y


def windows(data, ctx):
    """Non-overlapping (x, y) windows covering `data`, in batches."""
    n = (len(data) - 1) // ctx
    x = data[:n * ctx].view(n, ctx)
    y = data[1:n * ctx + 1].view(n, ctx)
    for i in range(0, n, EVAL_BATCH):
        yield x[i:i + EVAL_BATCH], y[i:i + EVAL_BATCH]


@torch.no_grad()
def eval_ce(model, data, scale=None):
    """Mean full-softmax CE (nats/token) over non-overlapping windows."""
    model.eval()
    tot, n = 0.0, 0
    dev = model.logit_bias.device
    for x, y in windows(data, model.c.ctx):
        x, y = x.to(dev), y.to(dev)
        logits = model.logits(model.hidden(x), scale)
        tot += F.cross_entropy(logits.flatten(0, 1), y.flatten(), reduction="sum").item()
        n += y.numel()
    model.train()
    return tot / n


def _grad_hess(hs, ys, E, s, b):
    """Mean first and second derivative in s of CE(s) = mean[logsumexp(s c + b) - s c_t - b_t], c = h . E^T.

    CE'(s) = mean[E_p c - c_t] and CE''(s) = mean[Var_p c], where p = softmax(s c + b).
    """
    g = hss = 0.0
    n = 0
    for h, y in zip(hs, ys):
        c = h @ E.T
        p = (s * c + b).softmax(-1)
        m1 = (p * c).sum(-1)
        m2 = (p * c * c).sum(-1)
        g += (m1 - c.gather(-1, y.unsqueeze(-1)).squeeze(-1)).sum().item()
        hss += (m2 - m1 * m1).sum().item()
        n += y.numel()
    return g / n, hss / n


def _fit_scale(hs, ys, E, s0, tol, b=None):
    """Minimize the convex CE(s) over s in [SCALE_MIN, SCALE_MAX] by safeguarded Newton.

    hs: list of (N_i, d) unit vectors; ys: list of (N_i,) targets; E: (V, d) unit vectors.
    Keeps a bracket [lo, hi] with CE'(lo) < 0 < CE'(hi); a Newton step that leaves the bracket is
    replaced by the geometric midpoint. Stops when the bracket or the step is below tol * s.
    """
    b = torch.zeros(len(E), device=E.device) if b is None else b
    s = min(max(float(s0), SCALE_MIN), SCALE_MAX)
    g, h = _grad_hess(hs, ys, E, s, b)
    lo, hi = SCALE_MIN, SCALE_MAX
    if g < 0:  # minimum is above s: find an upper end
        lo, t = s, s
        while True:
            t = min(2 * t, SCALE_MAX)
            gt, ht = _grad_hess(hs, ys, E, t, b)
            if gt >= 0:
                hi = t
                break
            lo, s, g, h = t, t, gt, ht
            if t == SCALE_MAX:
                return SCALE_MAX
    else:  # minimum is below s: find a lower end
        hi, t = s, s
        while True:
            t = max(t / 2, SCALE_MIN)
            gt, ht = _grad_hess(hs, ys, E, t, b)
            if gt <= 0:
                lo = t
                break
            hi, s, g, h = t, t, gt, ht
            if t == SCALE_MIN:
                return SCALE_MIN
    for _ in range(MAX_FIT_ITERS):
        newton = s - g / h if h > 0 else float("nan")
        s_new = newton if lo < newton < hi else math.sqrt(lo * hi)
        if abs(s_new - s) < tol * s or (hi - lo) < tol * s:
            return s_new
        s = s_new
        g, h = _grad_hess(hs, ys, E, s, b)
        if g < 0:
            lo = s
        else:
            hi = s
    raise RuntimeError(f"scale fit did not converge: s={s}, bracket=({lo}, {hi})")


@torch.no_grad()
def fit_scale(model, data, s0, tol=1e-3):
    """Scale s minimizing full-softmax CE of s * cos(h, e) on `data` (see _fit_scale)."""
    model.eval()
    E = F.normalize(model.emb.weight, dim=-1)
    hs, ys = [], []
    dev = model.logit_bias.device
    for x, y in windows(data, model.c.ctx):
        hs.append(F.normalize(model.hidden(x.to(dev)), dim=-1).flatten(0, 1))
        ys.append(y.to(dev).flatten())
    s = _fit_scale(hs, ys, E, s0, tol, model.logit_bias)
    model.train()
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--loss", choices=LOSSES, required=True)
    ap.add_argument("--head", choices=HEADS, default="cos")
    ap.add_argument("--k", type=int, default=64)
    ap.add_argument("--lam", type=float, default=1.0)
    ap.add_argument("--budget", type=int, required=True, help="number of training tokens")
    ap.add_argument("--d_model", type=int, default=256)
    ap.add_argument("--n_layer", type=int, default=4)
    ap.add_argument("--n_head", type=int, default=4)
    ap.add_argument("--ctx", type=int, default=128)
    ap.add_argument("--dropout", type=float, default=0.1)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--wd", type=float, default=0.1)
    ap.add_argument("--scale_lr_mult", type=float, default=10.0, help="learning-rate multiplier for log_scale")
    ap.add_argument("--init_scale", type=float, default=10.0)
    ap.add_argument("--fix_scale", action="store_true", help="freeze the cos-head scale at --init_scale")
    ap.add_argument("--unigram_bias", action="store_true",
                    help="fixed logit offset = log add-one unigram probabilities of the training budget")
    ap.add_argument("--warmup", type=int, default=200)
    ap.add_argument("--max_steps", type=int, default=20_000)
    ap.add_argument("--eval_every", type=int, default=250)
    ap.add_argument("--patience", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    a = ap.parse_args()
    assert a.head == "cos" or a.loss == "full", "the dot head is only a reference for the full loss"

    torch.set_num_threads(a.threads)
    torch.manual_seed(a.seed)
    gen = torch.Generator().manual_seed(a.seed)
    out = os.path.join(HERE, "runs", a.name)
    os.makedirs(out, exist_ok=True)

    train = load("train")
    assert a.budget <= len(train), (a.budget, len(train))
    train = train[:a.budget]
    val, test = load("val"), load("test")
    val_es = val[:EARLY_STOP_TOKENS]

    cfg = Config(ctx=a.ctx, d_model=a.d_model, n_layer=a.n_layer, n_head=a.n_head, dropout=a.dropout, head=a.head,
                 init_log_scale=math.log(a.init_scale))
    model = LM(cfg)
    if a.unigram_bias:
        counts = torch.bincount(train, minlength=cfg.vocab_size).double() + 1.0
        model.logit_bias.copy_((counts / counts.sum()).log().float())
    model.to(a.device)
    if a.fix_scale:
        assert a.head == "cos"
        model.log_scale.requires_grad_(False)
    decay = [p for n, p in model.named_parameters() if p.dim() >= 2]
    no_decay = [p for n, p in model.named_parameters() if p.dim() < 2 and n != "log_scale"]
    groups = [{"params": decay, "weight_decay": a.wd}, {"params": no_decay, "weight_decay": 0.0}]
    if not a.fix_scale:
        groups.append({"params": [model.log_scale], "weight_decay": 0.0, "lr": a.lr * a.scale_lr_mult})
    opt = torch.optim.AdamW(groups, lr=a.lr, betas=(0.9, 0.95))
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / a.warmup))

    fitted = [a.init_scale]  # last fitted scale, warm start for the next fit

    def es_metric():
        """Returns (metric, extra log fields)."""
        if a.head == "dot":
            return eval_ce(model, val_es), {}
        fitted[0] = fit_scale(model, val_es[:SCALE_FIT_TOKENS], fitted[0], tol=1e-2)
        extra = {"scale_fitted": fitted[0]}
        if a.loss != "reg":
            extra["val_es_learned_scale"] = eval_ce(model, val_es)
        return eval_ce(model, val_es, fitted[0]), extra

    log = open(os.path.join(out, "log.jsonl"), "w")
    best, best_state, best_step, bad = math.inf, None, 0, 0
    t0 = time.time()
    tokens_per_step = a.batch * a.ctx
    for step in range(1, a.max_steps + 1):
        x, y = sample_batch(train, a.batch, a.ctx, gen)
        x, y = x.to(a.device), y.to(a.device)
        loss, diag = compute_loss(model, x, y, a.loss, a.k, a.lam)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step % a.eval_every == 0:
            m, extra = es_metric()
            rec = {"step": step, "epochs": step * tokens_per_step / a.budget, "train_loss": loss.item(),
                   "val_es": m, "scale": model.log_scale.exp().item(), "time": time.time() - t0, **extra, **diag}
            log.write(json.dumps(rec) + "\n")
            log.flush()
            print(json.dumps(rec), flush=True)
            if m < best:
                best, best_state, best_step, bad = m, copy.deepcopy(model.state_dict()), step, 0
            else:
                bad += 1
                if bad >= a.patience:
                    break
    stopped = step
    model.load_state_dict(best_state)

    res = {"args": vars(a), "n_params_nonemb": model.n_params(), "n_params_total": model.n_params(False),
           "best_step": best_step, "stopped_step": stopped, "best_epochs": best_step * tokens_per_step / a.budget,
           "train_time_s": time.time() - t0}
    if a.head == "cos":
        s_fit = fit_scale(model, val, model.log_scale.exp().item())
        res["scale_learned"] = model.log_scale.exp().item()
        res["scale_fitted"] = s_fit
        res["val_ce_fitted"] = eval_ce(model, val, s_fit)
        res["test_ce_fitted"] = eval_ce(model, test, s_fit)
    if a.loss != "reg":
        res["val_ce_learned"] = eval_ce(model, val)
        res["test_ce_learned"] = eval_ce(model, test)
    with torch.no_grad():
        E = F.normalize(model.emb.weight, dim=-1)
        idx = torch.randperm(len(E), generator=gen)[:2048].to(a.device)
        c = E[idx] @ E[idx].T
        res["emb_mean_pairwise_cos"] = ((c.sum() - c.diag().sum()) / (len(idx) * (len(idx) - 1))).item()
    torch.save({"config": vars(cfg), "state_dict": model.state_dict()}, os.path.join(out, "ckpt_best.pt"))
    json.dump(res, open(os.path.join(out, "result.json"), "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
