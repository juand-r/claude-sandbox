"""What does the attention over the vocabulary do, layer by layer?

For a vocabulary-attention run (EXP3), on the first N_STATS test tokens, per layer:
  - entropy of the attention over words, and exp(mean entropy) as an effective number of words attended;
  - attention mass on the current input word and on the next (target) word;
  - how often the target is the single most attended word;
  - context dependence: H(mean attention) - mean H(attention), the mutual information (nats) between the
    position and the attended word. It is 0 if every position attends the same way.
Then an ablation on the first N_ABL test tokens: drop one layer's vocabulary-attention output (the sublayer
returns x unchanged) and measure test CE at the run's fitted scale. A small change means that layer's
vocabulary attention is barely used.
For the two-level variant it also reports the entropy of the class step.
Finally it prints the top attended words at a few example positions.

Usage: python analyze_vattn.py RUN   (writes runs/RUN/vattn_analysis.json)
"""
import json
import os
import sys

import torch
import torch.nn.functional as F
from tokenizers import Tokenizer

from analyze_hier import load_model
from train import load, windows

HERE = os.path.dirname(os.path.abspath(__file__))
N_STATS = 8192
N_ABL = 65536
N_EXAMPLES = 4
TOP = 6


def blocks_forward(model, idx, skip=None, record=None):
    """Same as LM.hidden, but can skip one layer's vocabulary attention and record each layer's log attention."""
    T = idx.shape[1]
    x = model.emb(idx) + model.pos(torch.arange(T))
    E = model.emb.weight
    cls = (model.vattn_class_of, model.vattn_class_size) if model.c.vattn == "2level" else (None, None)
    for i, b in enumerate(model.blocks):
        B_, T_, D = x.shape
        q, k, v = b.qkv(b.ln1(x)).view(B_, T_, 3, b.n_head, D // b.n_head).permute(2, 0, 3, 1, 4)
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        x = x + b.proj(a.transpose(1, 2).reshape(B_, T_, D))
        if record is not None:
            record.append(b.vattn.log_attention(x, E, *cls))
        if i != skip:
            x = b.vattn(x, E, *cls)
        x = x + b.mlp(b.ln2(x))
    return model.ln_f(x)


@torch.no_grad()
def test_ce(model, scale, skip=None):
    tot, n = 0.0, 0
    for x, y in windows(load("test")[:N_ABL + 1], model.c.ctx):
        lp = model.logits(blocks_forward(model, x, skip=skip), scale).log_softmax(-1)
        tot += -lp.gather(-1, y.unsqueeze(-1)).sum().item()
        n += y.numel()
    return tot / n


@torch.no_grad()
def main(run):
    model, res = load_model(run)
    assert model.c.vattn, f"{run} has no vocabulary attention"
    s = res["scale_fitted"]
    tok = Tokenizer.from_file(os.path.join(HERE, "data", "tokenizer.json"))
    L = model.c.n_layer
    sums = [dict(ent=0.0, mass_in=0.0, mass_tgt=0.0, top1_tgt=0.0, cls_ent=0.0) for _ in range(L)]
    pbar = [torch.zeros(model.c.vocab_size) for _ in range(L)]  # summed attention over positions
    n = 0
    examples = []
    for x, y in windows(load("test")[:N_STATS + 1], model.c.ctx):
        rec = []
        h = blocks_forward(model, x, record=rec)
        assert torch.allclose(h, model.hidden(x), atol=1e-5), "blocks_forward does not match LM.hidden"
        for l, la in enumerate(rec):
            p = la.exp()
            sums[l]["ent"] += -(p * la).sum(-1).sum().item()
            sums[l]["mass_in"] += p.gather(-1, x.unsqueeze(-1)).sum().item()
            sums[l]["mass_tgt"] += p.gather(-1, y.unsqueeze(-1)).sum().item()
            sums[l]["top1_tgt"] += (la.argmax(-1) == y).sum().item()
            pbar[l] += p.sum((0, 1))
            if model.c.vattn == "2level":  # class step: summed attention per class
                pc = torch.zeros(*p.shape[:2], model.c.vattn_classes).index_add_(-1, model.vattn_class_of, p)
                sums[l]["cls_ent"] += -(pc * pc.clamp_min(1e-30).log()).sum(-1).sum().item()
        n += y.numel()
        if not examples:
            for t in (20, 50, 80, 110)[:N_EXAMPLES]:
                ex = {"context_tail": tok.decode(x[0, max(0, t - 12):t + 1].tolist()),
                      "target": tok.decode([y[0, t].item()])}
                for l, la in enumerate(rec):
                    top = la[0, t].topk(TOP)
                    ex[f"layer{l}"] = [(tok.decode([w]), round(pw, 3)) for w, pw in
                                       zip(top.indices.tolist(), top.values.exp().tolist())]
                examples.append(ex)
    stats = []
    for l in range(L):
        d = {k: v / n for k, v in sums[l].items()}
        d["eff_words"] = float(torch.tensor(d["ent"]).exp())
        m = pbar[l] / n
        d["context_mi"] = -(m * m.clamp_min(1e-30).log()).sum().item() - d["ent"]
        if model.c.vattn != "2level":
            d.pop("cls_ent")
        stats.append(d)
    base = test_ce(model, s)
    abl = [test_ce(model, s, skip=l) - base for l in range(L)]
    out = {"run": run, "n_stats_tokens": n, "n_ablation_tokens": N_ABL, "test_ce_first_tokens": base,
           "per_layer": stats, "ablation_delta_ce": abl, "examples": examples}
    json.dump(out, open(os.path.join(HERE, "runs", run, "vattn_analysis.json"), "w"), indent=1)
    print(f"test CE on first {N_ABL} tokens: {base:.4f}")
    print("| layer | entropy (nats) | effective words | mass on input word | mass on target | target is top-1 |"
          + (" class entropy |" if model.c.vattn == "2level" else "") + " context MI | CE change when ablated |")
    print("|---|---|---|---|---|---|" + ("---|" if model.c.vattn == "2level" else "") + "---|---|")
    for l, d in enumerate(stats):
        extra = f" {d['cls_ent']:.3f} |" if "cls_ent" in d else ""
        print(f"| {l} | {d['ent']:.3f} | {d['eff_words']:.1f} | {d['mass_in']:.4f} | {d['mass_tgt']:.4f} | "
              f"{d['top1_tgt']:.4f} |{extra} {d['context_mi']:.3f} | {abl[l]:+.4f} |")
    for ex in examples:
        print(json.dumps(ex, ensure_ascii=False))


if __name__ == "__main__":
    assert len(sys.argv) == 2, __doc__
    main(sys.argv[1])
