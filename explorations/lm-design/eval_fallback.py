"""Score a model as "small plausible set + crude fallback", a proper distribution over all words.

For a trained checkpoint and a set size k, at each position:
  S      = the model's own k highest-scoring words (chosen without looking at the target)
  p(w)   = (1 - eps) * softmax_S(s * cos(h, e_w))           if w in S
  p(w)   = eps * u(w) / (1 - u(S))                           otherwise
where u is the add-one unigram distribution of the run's training prefix (the same one the
unigram baseline and --unigram_bias use). This never gives zero probability, so test
cross-entropy is finite and comparable across models.

Two scalars per (model, k) are fitted on the first N_FIT validation tokens:
  eps  = fraction of positions whose target is outside S (closed-form optimum of the CE in eps)
  s    = in-set scale, minimizing the in-set CE on positions whose target is in S (convex in s;
         golden-section search on log s)
CE then decomposes exactly as
  CE = H_b(recall) + recall * CE_in + (1 - recall) * CE_out
with H_b the binary entropy of the hit/miss decision (when eps equals the miss rate),
CE_in the in-set CE on hits, and CE_out = -log u(y) + log(1 - u(S)) on misses.
On test, eps and s are the values fitted on validation, so the hit/miss term is
-(recall * log(1 - eps) + (1 - recall) * log eps) rather than exactly H_b(recall).

Only for cosine-head runs without a logit bias (the set must not depend on the scale).
Usage: python eval_fallback.py RUN [RUN ...]   (prints a markdown table, writes runs/<RUN>/fallback.json)
"""
import json
import math
import os
import sys

import torch
import torch.nn.functional as F

from lm import LM, Config
from train import load, windows

HERE = os.path.dirname(os.path.abspath(__file__))
KS = (64, 256, 1024)
N_FIT = 65_536
LOG_S_RANGE = (math.log(0.5), math.log(500.0))
GOLDEN_ITERS = 80


def load_run(name):
    d = os.path.join(HERE, "runs", name)
    ck = torch.load(os.path.join(d, "ckpt_best.pt"), map_location="cpu")
    res = json.load(open(os.path.join(d, "result.json")))
    cfg = Config(**ck["config"])
    if cfg.head != "cos":
        raise ValueError(f"{name}: needs the cosine head")
    model = LM(cfg)
    model.load_state_dict(ck["state_dict"])
    if model.logit_bias.abs().max() > 0:
        raise ValueError(f"{name}: has a logit bias; the set would depend on the scale")
    model.eval()
    return model, res


def unigram(budget, vocab):
    train = load("train")[:budget]
    counts = torch.bincount(train, minlength=vocab).double() + 1.0
    return (counts / counts.sum()).float()


@torch.no_grad()
def cosines(model, x):
    """Cosine between each position's hidden vector and every word embedding, (positions, vocab)."""
    h = F.normalize(model.hidden(x), dim=-1).flatten(0, 1)
    return h @ F.normalize(model.emb.weight, dim=-1).T


def token_terms(c, y, u, k):
    """For set size k: hit mask, in-set cosines, target cosine, and miss cost -log u(y) + log(1 - u(S))."""
    vals, ids = c.topk(k, dim=-1)
    hit = (ids == y.unsqueeze(-1)).any(-1)
    ct = c.gather(-1, y.unsqueeze(-1)).squeeze(-1)
    miss_cost = -u[y].log() + torch.log1p(-u[ids].sum(-1))
    return hit, vals, ct, miss_cost


def token_loss(hit, vals, ct, miss_cost, s, eps):
    """Per-token -log p(y) under the set + fallback distribution."""
    in_set = -math.log(1 - eps) + torch.logsumexp(s * vals, dim=-1) - s * ct
    return torch.where(hit, in_set, -math.log(eps) + miss_cost)


def full_logp(c, u, k, s, eps):
    """The whole set + fallback distribution, log p over the vocabulary (for tests on small vocabularies)."""
    vals, ids = c.topk(k, dim=-1)
    in_s = torch.zeros_like(c, dtype=torch.bool).scatter(-1, ids, True)
    lp_in = math.log(1 - eps) + (s * c) - torch.logsumexp(s * vals, dim=-1, keepdim=True)
    u_out = (u * ~in_s).sum(-1, keepdim=True)
    lp_out = math.log(eps) + u.log() - u_out.log()
    return torch.where(in_s, lp_in, lp_out)


def in_set_ce(vals, ct, s):
    return (torch.logsumexp(s * vals, dim=-1) - s * ct).mean().item()


def fit_scale(vals, ct):
    """Golden-section search for the in-set scale on hits (CE is convex in s, hence unimodal in log s)."""
    lo, hi = LOG_S_RANGE
    g = (math.sqrt(5) - 1) / 2
    a, b = hi - g * (hi - lo), lo + g * (hi - lo)
    fa, fb = in_set_ce(vals, ct, math.exp(a)), in_set_ce(vals, ct, math.exp(b))
    for _ in range(GOLDEN_ITERS):
        if fa < fb:
            hi, b, fb = b, a, fa
            a = hi - g * (hi - lo)
            fa = in_set_ce(vals, ct, math.exp(a))
        else:
            lo, a, fa = a, b, fb
            b = lo + g * (hi - lo)
            fb = in_set_ce(vals, ct, math.exp(b))
    s = math.exp((lo + hi) / 2)
    if min(abs(math.log(s) - LOG_S_RANGE[0]), abs(math.log(s) - LOG_S_RANGE[1])) < 1e-3:
        raise RuntimeError(f"in-set scale {s:.3g} hit the search bound")
    return s


@torch.no_grad()
def fit(model, u):
    """eps and in-set scale for each k, on the first N_FIT validation tokens."""
    hits = {k: [] for k in KS}
    vals = {k: [] for k in KS}
    cts = {k: [] for k in KS}
    for x, y in windows(load("val")[:N_FIT], model.c.ctx):
        c, y = cosines(model, x), y.flatten()
        for k in KS:
            h, v, ct, _ = token_terms(c, y, u, k)
            hits[k].append(h)
            vals[k].append(v[h])
            cts[k].append(ct[h])
    out = {}
    for k in KS:
        h = torch.cat(hits[k])
        out[k] = {"eps": 1 - h.float().mean().item(), "s": fit_scale(torch.cat(vals[k]), torch.cat(cts[k]))}
    return out


@torch.no_grad()
def evaluate(name):
    model, res = load_run(name)
    u = unigram(res["args"]["budget"], model.c.vocab_size)
    params = fit(model, u)
    acc = {k: {"n": 0, "hits": 0, "loss": 0.0, "in": 0.0, "out": 0.0} for k in KS}
    for x, y in windows(load("test"), model.c.ctx):
        c, y = cosines(model, x), y.flatten()
        for k in KS:
            h, v, ct, mc = token_terms(c, y, u, k)
            p = params[k]
            a = acc[k]
            a["n"] += len(y)
            a["hits"] += h.sum().item()
            a["loss"] += token_loss(h, v, ct, mc, p["s"], p["eps"]).sum().item()
            a["in"] += (torch.logsumexp(p["s"] * v[h], -1) - p["s"] * ct[h]).sum().item()
            a["out"] += mc[~h].sum().item()
    rows = []
    for k in KS:
        a, p = acc[k], params[k]
        rows.append({"k": k, "eps_fit": p["eps"], "scale_in_set": p["s"], "test_recall": a["hits"] / a["n"],
                     "test_ce_in": a["in"] / a["hits"], "test_ce_out": a["out"] / (a["n"] - a["hits"]),
                     "test_ce_fallback": a["loss"] / a["n"]})
    out = {"run": name, "test_ce_full_softmax": res["test_ce_fitted"], "rows": rows}
    json.dump(out, open(os.path.join(HERE, "runs", name, "fallback.json"), "w"), indent=1)
    return out


def main(names):
    print("| run | full-softmax CE | k | recall | CE inside set (hits) | CE of fallback (misses) | "
          "set + fallback CE |")
    print("|" + "---|" * 7)
    for n in names:
        o = evaluate(n)
        for r in o["rows"]:
            print(f"| {n} | {o['test_ce_full_softmax']:.3f} | {r['k']} | {r['test_recall']:.3f} | "
                  f"{r['test_ce_in']:.3f} | {r['test_ce_out']:.3f} | {r['test_ce_fallback']:.3f} |", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
