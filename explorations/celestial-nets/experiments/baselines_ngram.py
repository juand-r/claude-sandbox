"""Character n-gram baselines on TinyShakespeare, same 90/10 split as train_lm.py.

Lidstone (additive) smoothing: P(c | h) = (count(h, c) + alpha) / (count(h) + alpha V).
For each order the smoothing constant is chosen from a small grid by validation loss, which
favours the baseline slightly (the language models get no such choice). Loss in nats per
character over every validation character that has a full history.

  python experiments/baselines_ngram.py
"""
import json
import math
from collections import Counter
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from orrery.data import load_shakespeare

RESULTS = Path(__file__).resolve().parent.parent / "results"
ALPHAS = [0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0]


def counts(train, n):
    ctx, full = Counter(), Counter()
    for i in range(n - 1, len(train)):
        h = train[i - n + 1:i]
        ctx[h] += 1
        full[h + train[i]] += 1
    return ctx, full


def ngram_loss(ctx, full, val, n, alpha, V):
    nll = 0.0
    for i in range(n - 1, len(val)):
        h = val[i - n + 1:i]
        nll -= math.log((full[h + val[i]] + alpha) / (ctx[h] + alpha * V))
    return nll / (len(val) - n + 1)


def main():
    text = load_shakespeare()
    split = int(0.9 * len(text))
    train, val = text[:split], text[split:]
    V = len(set(text))
    out = {}
    for n in range(1, 7):
        ctx, full = counts(train, n)
        losses = {a: ngram_loss(ctx, full, val, n, a, V) for a in ALPHAS}
        best = min(losses, key=losses.get)
        out[f"{n}-gram"] = {"val_loss": losses[best], "alpha": best}
        print(n, out[f"{n}-gram"], flush=True)
    d = RESULTS / "baselines_ngram_shakespeare"
    d.mkdir(parents=True, exist_ok=True)
    (d / "final.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
