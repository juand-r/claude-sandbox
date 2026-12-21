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

Experiment 2 additions: hierarchical head (--n_classes, --classes), sparse output losses, loss switch
(--switch_step), random extra candidates (--n_random). Hierarchical runs early-stop on CE at the learned
scales; at the end one temperature multiplying both levels' logits is fitted on validation (ce_fitted).
Every evaluation writes runs/<name>/ckpt_last.pt; rerunning the same command resumes from it.

Usage example:
  python train.py --loss ball --k 64 --budget 4000000 --d_model 256 --n_layer 4 --name ball_k64_d256_4M
"""
import argparse
import copy
import dataclasses
import json
import math
import os
import time

import numpy as np
import torch
import torch.nn.functional as F

from classes import freq_classes, kmeans_classes, nearest_classes, shortlist_classes
from lm import LM, Config, compute_loss, LOSSES, HEADS, HIER_LOSSES

HERE = os.path.dirname(os.path.abspath(__file__))
EARLY_STOP_TOKENS = 65_536
SCALE_FIT_TOKENS = 16_384  # early stopping refits the scale on this many validation tokens
EVAL_BATCH = 64
SCALE_MIN, SCALE_MAX = 1e-2, 1e3
MAX_FIT_ITERS = 60
LOG_T_RANGE = (-2.0, 2.0)  # temperature multiplier search range (natural log) for the hierarchical head
GOLDEN_ITERS = 25  # log-t bracket shrinks to 4 * 0.618^25, about 2e-5
ES_GOLDEN_ITERS = 13  # early stopping: brackets log t to about 0.01 (the cosine head's scale uses tol 1e-2)
TEMP_FIT_TOKENS = 65_536  # the temperature is fitted on this many validation tokens
CLASS_SCHEMES = ("freq", "shortlist", "kmeans", "kmeans2x", "dynamic")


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
        if model.c.n_classes > 0:  # `scale` is then a temperature multiplier on both levels
            lp = model.hier_logp(model.hidden(x), 1.0 if scale is None else scale)
            tot -= lp.gather(-1, y.unsqueeze(-1)).sum().item()
        else:
            logits = model.logits(model.hidden(x), scale)
            tot += F.cross_entropy(logits.flatten(0, 1), y.flatten(), reduction="sum").item()
        n += y.numel()
    model.train()
    return tot / n


@torch.no_grad()
def fit_temperature(model, data, iters=None):
    """Hierarchical head: temperature t (multiplying both levels' logits) minimizing CE on `data`.

    CE(t) is convex in t (each level's log-softmax is concave in a common multiplier of its logits),
    so golden-section search on log t is valid. Hidden states are cached once.
    """
    model.eval()
    dev = model.logit_bias.device
    hs, ys = [], []
    for x, y in windows(data, model.c.ctx):
        hs.append(model.hidden(x.to(dev)))
        ys.append(y.to(dev))

    def ce(log_t):
        t = math.exp(log_t)
        return -sum(model.hier_logp(h, t).gather(-1, y.unsqueeze(-1)).sum().item()
                    for h, y in zip(hs, ys)) / sum(y.numel() for y in ys)

    lo, hi = LOG_T_RANGE
    g = (math.sqrt(5) - 1) / 2
    a, b = hi - g * (hi - lo), lo + g * (hi - lo)
    fa, fb = ce(a), ce(b)
    for _ in range(GOLDEN_ITERS if iters is None else iters):
        if fa < fb:
            hi, b, fb = b, a, fa
            a = hi - g * (hi - lo)
            fa = ce(a)
        else:
            lo, a, fa = a, b, fb
            b = lo + g * (hi - lo)
            fb = ce(b)
    log_t = (lo + hi) / 2
    if min(log_t - LOG_T_RANGE[0], LOG_T_RANGE[1] - log_t) <= hi - lo:  # final bracket touches a bound
        raise RuntimeError(f"temperature {math.exp(log_t):.3g} hit the search bound")
    model.train()
    return math.exp(log_t)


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


@torch.no_grad()
def start_self_sharing(model, n_classes, seed):
    """--share_classes self: cluster the model's current word vectors (spherical k-means) and rewrite each as
    class vector + residual, the class vector being the plain mean of its words' vectors. The word vectors
    are unchanged by the rewrite. Returns fields for the log."""
    emb = model.emb
    assert not emb.cls.any(), "class vectors must still be zero"
    E = emb.res.detach().clone()
    class_of, _ = kmeans_classes(E, n_classes, seed=seed)
    size = torch.bincount(class_of, minlength=n_classes)
    mean = torch.zeros_like(emb.cls).index_add_(0, class_of, E) / size.clamp_min(1).unsqueeze(-1).to(E.dtype)
    emb.set_classes(class_of)
    emb.cls.copy_(mean)
    emb.res.sub_(mean[class_of])
    assert torch.allclose(emb.weight, E, atol=1e-6), "rewrite changed the word vectors"
    return {"share_n_nonempty": int((size > 0).sum()), "share_largest": int(size.max())}


def build_parser():
    """Command-line options of train.py (also used by make_writeup_tables.py to recover defaults)."""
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
    ap.add_argument("--n_classes", type=int, default=0, help="hierarchical head: number of classes")
    ap.add_argument("--classes", choices=CLASS_SCHEMES, help="hierarchical head: how words are assigned to classes")
    ap.add_argument("--class_source", help="kmeans classes: run whose ckpt_best.pt embeddings are clustered")
    ap.add_argument("--share_classes", choices=("kmeans", "kmeans_shuffled", "self"),
                    help="word vectors = class vector + residual; classes from k-means on --class_source "
                         "(kmeans_shuffled: same class sizes, words assigned at random; self: plain embedding "
                         "until --share_at, then k-means on the model's own embeddings)")
    ap.add_argument("--share_at", type=int, default=0, help="--share_classes self: step at which sharing starts")
    ap.add_argument("--share_mode", choices=("learn", "frozen", "none"), default="learn",
                    help="--share_classes self, after --share_at: learn = class vectors set to the class means and "
                         "trained; frozen = set to the class means and kept fixed; none = no classes (class "
                         "vectors stay zero), only the embedding weight decay changes to --wd_res")
    ap.add_argument("--n_share_classes", type=int, default=0)
    ap.add_argument("--wd_res", type=float, help="weight decay on the word residuals (default: --wd)")
    ap.add_argument("--vattn", choices=("flat", "2level"), help="attention over the vocabulary in every block")
    ap.add_argument("--vattn_classes", type=int, default=0, help="2level: number of k-means classes (--class_source)")
    ap.add_argument("--n_short", type=int, default=0,
                    help="shortlist classes: number of frequent words that get a class each (the rest are binned)")
    ap.add_argument("--reassign_every", type=int, default=100, help="dynamic classes: steps between reassignments")
    ap.add_argument("--n_random", type=int, default=0, help="ball_rand: random extra candidates per position")
    ap.add_argument("--switch_step", type=int, default=0, help="if > 0, train with --loss_before until this step")
    ap.add_argument("--loss_before", choices=LOSSES, default="full")
    ap.add_argument("--crash_at", type=int, default=0, help="test hook: exit abruptly after this step")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    return ap


def main():
    a = build_parser().parse_args()
    assert a.head == "cos" or a.loss == "full", "the dot head is only a reference for the full loss"
    hier = a.loss in HIER_LOSSES
    aux = a.loss == "full_cls"  # full softmax plus a class-marginal auxiliary loss; the head stays flat
    assert (hier or aux) == (a.n_classes > 0) == (a.classes is not None), "hier/full_cls need --n_classes, --classes"
    assert not aux or a.classes in ("freq", "kmeans"), "full_cls supports freq and kmeans classes"
    assert (a.share_classes is None) == (a.n_share_classes == 0), "--share_classes needs --n_share_classes"
    assert (a.vattn == "2level") == (a.vattn_classes > 0), "2level vocabulary attention needs --vattn_classes"
    self_share = a.share_classes == "self"
    assert self_share == (a.share_at > 0), "--share_classes self needs --share_at > 0 (and only it)"
    assert self_share or a.share_mode == "learn", "--share_mode applies to --share_classes self"
    uses_kmeans = a.classes in ("kmeans", "kmeans2x") or a.share_classes in ("kmeans", "kmeans_shuffled") \
        or a.vattn == "2level"
    assert uses_kmeans == (a.class_source is not None), "--class_source is needed exactly when k-means is used"
    assert a.classes != "kmeans2x" or (a.n_classes % 2 == 0 and a.loss == "hier"), "kmeans2x: even n_classes, hier"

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
                 init_log_scale=math.log(a.init_scale), n_classes=a.n_classes if hier else 0,
                 n_codes=2 * 8192 if a.classes == "kmeans2x" else 0, n_share_classes=a.n_share_classes,
                 vattn=a.vattn or "", vattn_classes=a.vattn_classes)
    assert cfg.vocab_size == 8192
    if self_share:
        # Same initial weights and random state as the plain model of this seed: build the plain model, put
        # its embedding into the residual (class vectors zero), then restore the RNG state the plain build
        # left. Until --share_at the run then matches the plain baseline exactly.
        plain = LM(dataclasses.replace(cfg, n_share_classes=0))
        rng_after_plain = torch.get_rng_state()
        model = LM(cfg)
        sd = plain.state_dict()
        sd["emb.res"] = sd.pop("emb.weight")
        sd["emb.cls"] = torch.zeros_like(model.emb.cls)
        sd["emb.class_of"] = torch.zeros_like(model.emb.class_of)
        model.load_state_dict(sd)
        torch.set_rng_state(rng_after_plain)
        del plain, sd
    else:
        model = LM(cfg)
    src_emb = None
    if a.class_source is not None:
        src_emb = torch.load(os.path.join(HERE, "runs", a.class_source, "ckpt_best.pt"),
                             map_location="cpu")["state_dict"]["emb.weight"]
    if a.share_classes in ("kmeans", "kmeans_shuffled"):
        share_of, _ = kmeans_classes(src_emb, a.n_share_classes, seed=a.seed)
        if a.share_classes == "kmeans_shuffled":  # same class sizes, random membership
            share_of = share_of[torch.randperm(len(share_of), generator=torch.Generator().manual_seed(a.seed))]
        model.emb.set_classes(share_of)
    if a.vattn == "2level":
        model.set_vattn_classes(kmeans_classes(src_emb, a.vattn_classes, seed=a.seed)[0])
    class_of = cent = None
    if a.classes == "freq":
        class_of = freq_classes(torch.bincount(train, minlength=cfg.vocab_size), a.n_classes)
    elif a.classes == "shortlist":
        assert 0 < a.n_short < a.n_classes, "shortlist classes need 0 < --n_short < --n_classes"
        class_of = shortlist_classes(torch.bincount(train, minlength=cfg.vocab_size), a.n_short, a.n_classes - a.n_short)
    elif a.classes == "kmeans":
        class_of, cent = kmeans_classes(src_emb, a.n_classes, seed=a.seed)
    elif a.classes == "kmeans2x":  # overlapping: each word in one class of each of two clusterings
        half = a.n_classes // 2
        c1, cent1 = kmeans_classes(src_emb, half, seed=a.seed)
        c2, cent2 = kmeans_classes(src_emb, half, seed=a.seed + 1)
        model.set_codes(torch.cat([torch.arange(8192), torch.arange(8192)]), torch.cat([c1, c2 + half]))
        with torch.no_grad():
            model.cls_emb.weight.copy_(torch.cat([cent1, cent2]) * model.cls_emb.weight.norm(dim=-1, keepdim=True))
    elif a.classes == "dynamic":
        class_of = nearest_classes(model.emb.weight.detach(), model.cls_emb.weight.detach())
    if aux:
        model.aux_class_of, model.aux_n_classes = class_of, a.n_classes  # used only by the loss; not saved
    elif hier and a.classes != "kmeans2x":
        model.set_classes(class_of)
        if cent is not None:
            with torch.no_grad():
                model.cls_emb.weight.copy_(cent * model.cls_emb.weight.norm(dim=-1, keepdim=True))
    if a.unigram_bias:
        counts = torch.bincount(train, minlength=cfg.vocab_size).double() + 1.0
        model.logit_bias.copy_((counts / counts.sum()).log().float())
    model.to(a.device)
    if a.fix_scale:
        assert a.head == "cos"
        model.log_scale.requires_grad_(False)
    wd_res = a.wd if a.wd_res is None else a.wd_res
    decay = [p for n, p in model.named_parameters() if p.dim() >= 2 and n != "emb.res"]
    scales = ("log_scale", "cls_log_scale")
    no_decay = [p for n, p in model.named_parameters() if p.dim() < 2 and n not in scales]
    groups = [{"params": decay, "weight_decay": a.wd}, {"params": no_decay, "weight_decay": 0.0}]
    if a.share_classes is not None:  # self: the plain decay until --share_at, then wd_res
        res_group = len(groups)
        groups.append({"params": [model.emb.res], "weight_decay": a.wd if self_share else wd_res})
    if not a.fix_scale:
        groups.append({"params": [model.log_scale], "weight_decay": 0.0, "lr": a.lr * a.scale_lr_mult})
    if hier:
        groups.append({"params": [model.cls_log_scale], "weight_decay": 0.0, "lr": a.lr * a.scale_lr_mult})
    opt = torch.optim.AdamW(groups, lr=a.lr, betas=(0.9, 0.95))
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / a.warmup))

    fitted = [a.init_scale]  # last fitted scale, warm start for the next fit

    def es_metric():
        """Returns (metric, extra log fields)."""
        if a.head == "dot":
            return eval_ce(model, val_es), {}
        if hier:  # same protocol as the cosine head: refit one scalar on a slice, then score at it
            fitted[0] = fit_temperature(model, val_es[:SCALE_FIT_TOKENS], iters=ES_GOLDEN_ITERS)
            return eval_ce(model, val_es, fitted[0]), {"temperature_fitted": fitted[0],
                                                       "val_es_learned_scale": eval_ce(model, val_es)}
        fitted[0] = fit_scale(model, val_es[:SCALE_FIT_TOKENS], fitted[0], tol=1e-2)
        extra = {"scale_fitted": fitted[0]}
        if a.loss != "reg":
            extra["val_es_learned_scale"] = eval_ce(model, val_es)
        return eval_ce(model, val_es, fitted[0]), extra

    best, best_state, best_step, bad = math.inf, None, 0, 0
    start, t_prev = 1, 0.0
    last_path, log_path = os.path.join(out, "ckpt_last.pt"), os.path.join(out, "log.jsonl")
    if os.path.exists(last_path):  # resume after an interruption
        ck = torch.load(last_path, map_location=a.device, weights_only=False)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        sched.load_state_dict(ck["sched"])
        gen.set_state(ck["gen"])
        torch.set_rng_state(ck["rng"])
        best, best_state, best_step, bad = ck["best"], ck["best_state"], ck["best_step"], ck["bad"]
        fitted[0], start, t_prev = ck["fitted"], ck["step"] + 1, ck["time"]
        lines = [l for l in open(log_path) if json.loads(l)["step"] <= ck["step"]]
        open(log_path, "w").writelines(lines)  # drop lines written after the checkpoint
        print(f"resumed from step {ck['step']}", flush=True)
    log = open(log_path, "a")
    t0 = time.time() - t_prev
    tokens_per_step = a.batch * a.ctx
    step = start - 1
    for step in range(start, a.max_steps + 1):
        x, y = sample_batch(train, a.batch, a.ctx, gen)
        x, y = x.to(a.device), y.to(a.device)
        loss_name = a.loss_before if step <= a.switch_step else a.loss
        loss, diag = compute_loss(model, x, y, loss_name, a.k, a.lam, a.n_random)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        if self_share and (step <= a.share_at or a.share_mode != "learn"):
            model.emb.cls.grad = None  # class vectors not trained (AdamW skips them)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if self_share and step == a.share_at:
            if a.share_mode != "none":
                diag.update(start_self_sharing(model, a.n_share_classes, a.seed))
            opt.param_groups[res_group]["weight_decay"] = wd_res
        if a.classes == "dynamic" and step % a.reassign_every == 0:
            model.set_classes(nearest_classes(model.emb.weight.detach(), model.cls_emb.weight.detach()))
            diag["n_nonempty_classes"] = int((model.class_size > 0).sum())
            diag["largest_class"] = int(model.class_size.max())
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
            torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(),
                        "gen": gen.get_state(), "rng": torch.get_rng_state(), "best": best,
                        "best_state": best_state, "best_step": best_step, "bad": bad, "fitted": fitted[0],
                        "step": step, "time": time.time() - t0}, last_path)
            if bad >= a.patience:
                break
        if step == a.crash_at:
            os._exit(1)
    stopped = step
    model.load_state_dict(best_state)

    res = {"args": vars(a), "n_params_nonemb": model.n_params(), "n_params_total": model.n_params(False),
           "best_step": best_step, "stopped_step": stopped, "best_epochs": best_step * tokens_per_step / a.budget,
           "train_time_s": time.time() - t0}
    if hier:
        t_fit = fit_temperature(model, val[:TEMP_FIT_TOKENS])
        res["temperature_fitted"] = t_fit
        res["val_ce_fitted"] = eval_ce(model, val, t_fit)
        res["test_ce_fitted"] = eval_ce(model, test, t_fit)
        res["n_nonempty_classes"] = int((model.class_size > 0).sum())
        res["largest_class"] = int(model.class_size.max())
    elif a.head == "cos":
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
    os.remove(last_path)  # the run is complete; a rerun must not resume from it
    print(json.dumps(res))


if __name__ == "__main__":
    main()
