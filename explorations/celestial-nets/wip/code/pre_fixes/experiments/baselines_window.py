"""Ordinary models that see exactly what the writer sees: the last 16 characters.

  logistic    log-linear model: score of the next character = sum over the 16 places of a table
              entry (place, character, next character). The best any additive rule can do.
  mlp         one hidden layer (tanh) on the concatenated character embeddings, as in Bengio et
              al. (2003), at a chosen number of trained numbers.

Same split and same validation average as experiments/train_machine.py --machine writer: every
validation character with a full window of history. Loss in nats per character.

  python experiments/baselines_window.py --model logistic
  python experiments/baselines_window.py --model mlp --embed 8 --hidden 28
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from orrery.data import load_shakespeare

WINDOW = 16


class Logistic(nn.Module):
    def __init__(self, vocab, embed=None, hidden=None):
        super().__init__()
        self.tables = nn.Embedding(WINDOW * vocab, vocab)
        nn.init.zeros_(self.tables.weight)
        self.bias = nn.Parameter(torch.zeros(vocab))
        self.register_buffer("place", vocab * torch.arange(WINDOW))

    def forward(self, idx):
        return self.tables(idx + self.place).sum(1) + self.bias


class MLP(nn.Module):
    def __init__(self, vocab, embed, hidden):
        super().__init__()
        self.net = nn.Sequential(nn.Embedding(vocab, embed), nn.Flatten(1), nn.Linear(WINDOW * embed, hidden),
                                 nn.Tanh(), nn.Linear(hidden, vocab))

    def forward(self, idx):
        return self.net(idx)


MODELS = {"logistic": Logistic, "mlp": MLP}


def main():
    p = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("--model", required=True, choices=list(MODELS))
    p.add_argument("--embed", type=int, default=8)
    p.add_argument("--hidden", type=int, default=28)
    p.add_argument("--steps", type=int, default=8000)
    p.add_argument("--batch", type=int, default=512)
    p.add_argument("--lr", type=float, default=3e-3)
    p.add_argument("--threads", type=int, default=1)
    args = p.parse_args()
    torch.manual_seed(0)
    torch.set_num_threads(args.threads)
    text = load_shakespeare()
    chars = sorted(set(text))
    data = torch.tensor([chars.index(c) for c in text])
    cut = int(0.9 * len(data))
    train, val = data[:cut].unfold(0, WINDOW + 1, 1), data[cut:].unfold(0, WINDOW + 1, 1)
    model = MODELS[args.model](len(chars), args.embed, args.hidden)
    n_params = sum(q.numel() for q in model.parameters())
    opt = torch.optim.Adam(model.parameters(), lr=args.lr)
    t0 = time.time()
    for step in range(args.steps):
        for group in opt.param_groups:
            group["lr"] = args.lr * 0.5 * (1 + math.cos(math.pi * step / args.steps))
        w = train[torch.randint(0, len(train), (args.batch,))]
        loss = F.cross_entropy(model(w[:, :-1]), w[:, -1])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()

    @torch.no_grad()
    def average(windows):
        return sum(F.cross_entropy(model(w[:, :-1]), w[:, -1], reduction="sum").item()
                   for w in windows.split(8192)) / len(windows)

    name = args.model if args.model == "logistic" else f"mlp_e{args.embed}_h{args.hidden}"
    out = ROOT / "results" / f"baseline_window_{name}"
    out.mkdir(parents=True, exist_ok=True)
    final = {**vars(args), "params": n_params, "val_loss": average(val), "val_predictions": len(val),
             "train_loss": average(train[:100000]), "time_s": time.time() - t0}
    (out / "final.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final), flush=True)


if __name__ == "__main__":
    main()
