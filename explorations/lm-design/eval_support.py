"""Score an entmax or sparsemax model as "its own support + crude fallback", a proper distribution.

A model trained with an entmax-family loss puts exactly zero probability on most words. Its test
cross-entropy is infinite whenever the target falls outside the support. To give a finite, comparable
number we use the same fallback as eval_fallback.py, with the model's own support as the set:
  S      = {w : p_alpha(w) > 0},  p_alpha = entmax_alpha(z / t),  z = the model's logits
  q(w)   = (1 - eps) * p_alpha(w)                 if w in S
  q(w)   = eps * u(w) / (1 - u(S))                 otherwise
u is the add-one unigram distribution of the run's training prefix. The support size varies by position.

Two scalars are fitted on the first N_FIT validation tokens:
  t    = temperature on the logits (t = 1 is the trained scale). It changes both the support and the
         probabilities inside it. Golden-section search on log t of the total fallback CE (we assume it
         is unimodal there; this is not proven).
  eps  = miss rate at that t (the closed-form optimum of the CE in eps for fixed t).
Results are reported both at the fitted t and at t = 1.

Usage: python eval_support.py RUN [RUN ...]   (prints a markdown table, writes runs/<RUN>/support.json)
"""
import json
import math
import os
import sys

import torch
import torch.nn.functional as F
from entmax import entmax15, sparsemax

from eval_fallback import load_run, unigram
from lm import SPARSE_TOPK
from train import load, windows

HERE = os.path.dirname(os.path.abspath(__file__))
N_FIT = 16_384  # as the early-stopping scale fit in train.py
LOG_T_RANGE = (-2.0, 2.0)
GOLDEN_ITERS = 13  # log t bracket about 0.01 wide
CHUNK = 4096  # positions per entmax call, to bound memory
MAPS = {"entmax15": entmax15, "sparsemax": sparsemax}


@torch.no_grad()
def hidden_rows(model, data):
    """Normalized hidden vectors and targets for every position of `data`, (N, d) and (N,)."""
    hs, ys = [], []
    for x, y in windows(data, model.c.ctx):
        hs.append(F.normalize(model.hidden(x), dim=-1).flatten(0, 1))
        ys.append(y.flatten())
    return torch.cat(hs), torch.cat(ys)


@torch.no_grad()
def support_terms(model, h, y, u, t, mapping):
    """Per position: hit (target in support), log p(y) on hits, miss cost, support size."""
    s = model.log_scale.exp().item() / t
    w = F.normalize(model.emb.weight, dim=-1)
    parts = [terms_from_logits(s * (h[i:i + CHUNK] @ w.T), y[i:i + CHUNK], u, mapping)
             for i in range(0, len(y), CHUNK)]
    return tuple(torch.cat(x) for x in zip(*parts))


def terms_from_logits(z, y, u, mapping):
    """hit, log p(y) (0 where missed), miss cost -log u(y) + log(1 - u(S)), and support size."""
    p = mapping(z, dim=-1, k=min(SPARSE_TOPK, z.shape[-1]))
    supp = p > 0
    py = p.gather(-1, y.unsqueeze(-1)).squeeze(-1)
    hit = py > 0
    lp = torch.where(hit, py, torch.ones_like(py)).log()
    mc = -u[y].log() + torch.log1p(-(u * supp).sum(-1))
    return hit, lp, mc, supp.sum(-1)


def full_logq(z, u, eps, mapping):
    """log q over the whole vocabulary (for tests on small vocabularies)."""
    p = mapping(z, dim=-1, k=min(SPARSE_TOPK, z.shape[-1]))
    supp = p > 0
    u_out = (u * ~supp).sum(-1, keepdim=True)
    return torch.where(supp, math.log(1 - eps) + p.log(), math.log(eps) + u.log() - u_out.log())


def fallback_ce(hit, lp, mc, eps):
    """Mean -log q(y) for a given eps."""
    if eps <= 0 or eps >= 1:
        raise RuntimeError(f"eps={eps}: the fallback needs 0 < eps < 1")
    per = torch.where(hit, -math.log(1 - eps) - lp, -math.log(eps) + mc)
    return per.mean().item()


def ce_at(model, h, y, u, t, mapping):
    hit, lp, mc, _ = support_terms(model, h, y, u, t, mapping)
    eps = 1 - hit.float().mean().item()
    return fallback_ce(hit, lp, mc, eps), eps


def fit_temperature(model, h, y, u, mapping):
    lo, hi = LOG_T_RANGE
    g = (math.sqrt(5) - 1) / 2
    f = lambda lt: ce_at(model, h, y, u, math.exp(lt), mapping)[0]
    a, b = hi - g * (hi - lo), lo + g * (hi - lo)
    fa, fb = f(a), f(b)
    for _ in range(GOLDEN_ITERS):
        if fa < fb:
            hi, b, fb = b, a, fa
            a = hi - g * (hi - lo)
            fa = f(a)
        else:
            lo, a, fa = a, b, fb
            b = lo + g * (hi - lo)
            fb = f(b)
    lt = (lo + hi) / 2
    if min(abs(lt - LOG_T_RANGE[0]), abs(lt - LOG_T_RANGE[1])) < 1e-2:
        raise RuntimeError(f"temperature {math.exp(lt):.3g} hit the search bound")
    t = math.exp(lt)
    return t, ce_at(model, h, y, u, t, mapping)[1]


@torch.no_grad()
def evaluate(name):
    model, res = load_run(name)
    loss = res["args"]["loss"]
    if loss not in MAPS:
        raise ValueError(f"{name}: loss {loss} is not an entmax-family loss")
    mapping = MAPS[loss]
    u = unigram(res["args"]["budget"], model.c.vocab_size)
    hf, yf = hidden_rows(model, load("val")[:N_FIT])
    t_fit, eps_fit = fit_temperature(model, hf, yf, u, mapping)
    eps_1 = ce_at(model, hf, yf, u, 1.0, mapping)[1]
    ht, yt = hidden_rows(model, load("test"))
    rows = []
    for label, t, eps in (("t=1 (trained scale)", 1.0, eps_1), ("t fitted on val", t_fit, eps_fit)):
        hit, lp, mc, size = support_terms(model, ht, yt, u, t, mapping)
        rows.append({"setting": label, "t": t, "eps_fit": eps, "test_recall": hit.float().mean().item(),
                     "support_mean": size.float().mean().item(), "support_median": size.float().median().item(),
                     "support_p90": size.float().quantile(0.9).item(),
                     "test_ce_in": (-lp[hit]).mean().item(), "test_ce_out": mc[~hit].mean().item(),
                     "test_ce_fallback": fallback_ce(hit, lp, mc, eps)})
    out = {"run": name, "loss": loss, "test_ce_softmax_refit": res["test_ce_fitted"], "rows": rows}
    json.dump(out, open(os.path.join(HERE, "runs", name, "support.json"), "w"), indent=1)
    return out


def main(names):
    print("| run | setting | t | recall | support mean / median / p90 | CE in support (hits) | "
          "CE of fallback (misses) | support + fallback CE | softmax-refit CE |")
    print("|" + "---|" * 9)
    for n in names:
        o = evaluate(n)
        for r in o["rows"]:
            print(f"| {n} | {r['setting']} | {r['t']:.3f} | {r['test_recall']:.3f} | "
                  f"{r['support_mean']:.1f} / {r['support_median']:.0f} / {r['support_p90']:.0f} | "
                  f"{r['test_ce_in']:.3f} | {r['test_ce_out']:.3f} | {r['test_ce_fallback']:.3f} | "
                  f"{o['test_ce_softmax_refit']:.3f} |", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
