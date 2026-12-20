"""Embedding geometry of trained models (experiment 1): does the regression term change what the
hidden state and the embeddings look like?

For each run: on the first N_TOKENS validation tokens,
  cos_target   mean cos(h, e_target): how close the final hidden state is to the next word's embedding
  cos_top1     mean cos(h, e_w) for the highest-scoring word w
and over the embedding table,
  emb_mean_cos mean pairwise cosine between word embeddings (2,048 random words)
and the 5 nearest neighbours (by cosine) of some probe words.
Usage: python analyze_geometry.py RUN [RUN ...]
"""
import os
import sys

import torch
import torch.nn.functional as F
from tokenizers import Tokenizer

from lm import LM, Config
from train import load, windows

HERE = os.path.dirname(os.path.abspath(__file__))
N_TOKENS = 65_536
PROBES = [" king", " January", " river", " played", " three", " French", " quickly", " album"]


def load_model(name):
    ck = torch.load(os.path.join(HERE, "runs", name, "ckpt_best.pt"), map_location="cpu")
    m = LM(Config(**ck["config"]))
    m.load_state_dict(ck["state_dict"])
    return m.eval()


@torch.no_grad()
def geometry(name, tok):
    m = load_model(name)
    E = F.normalize(m.emb.weight, dim=-1)
    cos_t, cos_1 = [], []
    for x, y in windows(load("val")[:N_TOKENS], m.c.ctx):
        h = F.normalize(m.hidden(x), dim=-1).flatten(0, 1)
        top1 = m.logits(m.hidden(x)).flatten(0, 1).argmax(-1)
        cos_t.append((h * E[y.flatten()]).sum(-1))
        cos_1.append((h * E[top1]).sum(-1))
    g = torch.Generator().manual_seed(0)
    idx = torch.randperm(len(E), generator=g)[:2048]
    c = E[idx] @ E[idx].T
    emb_mean = ((c.sum() - c.diag().sum()) / (len(idx) * (len(idx) - 1))).item()
    nbrs = {}
    for p in PROBES:
        ids = tok.encode(p).ids
        if len(ids) != 1:  # probe is not a single token
            continue
        sims = E @ E[ids[0]]
        top = sims.topk(6).indices.tolist()[1:]
        nbrs[p.strip()] = [tok.decode([t]).strip() for t in top]
    return {"run": name, "cos_target": torch.cat(cos_t).mean().item(), "cos_top1": torch.cat(cos_1).mean().item(),
            "emb_mean_cos": emb_mean, "neighbours": nbrs}


def main(names):
    tok = Tokenizer.from_file(os.path.join(HERE, "data", "tokenizer.json"))
    results = [geometry(n, tok) for n in names]
    print("| run | mean cos(h, e_target) | mean cos(h, e_top1) | embedding mean pairwise cos |")
    print("|---|---|---|---|")
    for r in results:
        print(f"| {r['run']} | {r['cos_target']:.3f} | {r['cos_top1']:.3f} | {r['emb_mean_cos']:.3f} |")
    print()
    for r in results:
        print(r["run"])
        for p, ns in r["neighbours"].items():
            print(f"  {p}: {', '.join(ns)}")


if __name__ == "__main__":
    main(sys.argv[1:])
