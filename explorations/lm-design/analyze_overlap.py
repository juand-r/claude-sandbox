"""How does the overlapping hierarchy (two k-means clusterings, every word in one class of each) use its two routes?

In e3_overlap_kmeans2x, codes 0..V-1 put word w in a class of clustering A, codes V..2V-1 in a class of
clustering B, and p(w) = p_A(w) + p_B(w). On the test set, at the fitted temperature, this reports:
  - the mass the class step gives to clustering A's classes (mean over positions);
  - the share of the target's probability that comes through route A, p_A(y) / p(y) (mean, and the
    fraction of positions where it is above 0.9 or below 0.1, i.e. one route dominates);
  - the test CE of each route alone, -log p_A(y) and -log p_B(y).

Usage: python analyze_overlap.py RUN   (writes runs/RUN/overlap_analysis.json)
"""
import json
import os
import sys

import torch
import torch.nn.functional as F

from analyze_hier import load_model
from lm import two_level_log_softmax
from train import load, windows

HERE = os.path.dirname(os.path.abspath(__file__))
N_TOK = 65536


@torch.no_grad()
def main(run):
    model, res = load_model(run)
    V, t = model.c.vocab_size, res["temperature_fitted"]
    assert model.c.n_codes == 2 * V, "expects exactly two codes per word"
    assert torch.equal(model.code_word, torch.cat([torch.arange(V), torch.arange(V)])), "unexpected code layout"
    half = model.c.n_classes // 2
    assert bool((model.code_class[:V] < half).all() and (model.code_class[V:] >= half).all())
    sums = dict(mass_A=0.0, share_A=0.0, A_dom=0.0, B_dom=0.0, ce_A=0.0, ce_B=0.0, ce=0.0)
    n = 0
    for x, y in windows(load("test")[:N_TOK + 1], model.c.ctx):
        h = model.hidden(x)
        hn = F.normalize(h, dim=-1)
        cl = t * model.cls_log_scale.exp() * (hn @ F.normalize(model.cls_emb.weight, dim=-1).T)
        wl = t * model.log_scale.exp() * (hn @ F.normalize(model.emb.weight, dim=-1).T)
        lp_code = two_level_log_softmax(cl, wl[..., model.code_word], model.code_class, model.class_size)
        lpA = lp_code[..., :V].gather(-1, y.unsqueeze(-1)).squeeze(-1)
        lpB = lp_code[..., V:].gather(-1, y.unsqueeze(-1)).squeeze(-1)
        lp = torch.logaddexp(lpA, lpB)
        assert torch.allclose(lp, model.hier_logp(h, t).gather(-1, y.unsqueeze(-1)).squeeze(-1), atol=1e-4)
        share = (lpA - lp).exp()
        sums["mass_A"] += cl.log_softmax(-1)[..., :half].exp().sum(-1).sum().item()
        sums["share_A"] += share.sum().item()
        sums["A_dom"] += (share > 0.9).sum().item()
        sums["B_dom"] += (share < 0.1).sum().item()
        sums["ce_A"] += -lpA.sum().item()
        sums["ce_B"] += -lpB.sum().item()
        sums["ce"] += -lp.sum().item()
        n += y.numel()
    out = {k: v / n for k, v in sums.items()}
    out.update(run=run, n_tokens=n, temperature=t)
    json.dump(out, open(os.path.join(HERE, "runs", run, "overlap_analysis.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    assert len(sys.argv) == 2, __doc__
    main(sys.argv[1])
