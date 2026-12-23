"""How far back does gravity carry information in the Level 0 language model?

The trained model's bodies feel the bodies of their own and of every earlier character. This
script switches off the pull of characters more than k places back, for several k, and
evaluates the validation loss on the training script's validation windows (seed 1234). If the
loss at a small k is the same as at the full reach, characters further back contribute
nothing to the trained model's predictions.

Writes results/<name>/lm_reach.json. The full-reach value must equal the run's recorded
final validation loss (checked to 1e-4).

  python experiments/lm_reach.py --name lm_newtonian
"""
import argparse
import json
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from export_lm import load_lm, val_loss

REACHES = [0, 1, 2, 3, 4, 6, 8, 12, 16, 32]     # characters back; the full window is added
TOL = 1e-4


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--threads", type=int, default=1)
    args = p.parse_args()
    torch.set_num_threads(args.threads)
    model, cfg, chars = load_lm(args.name)
    recorded = json.loads((ROOT / "results" / args.name / "final.json").read_text())["final_val_loss"]
    full = model.mask.clone()
    n = full.shape[0]
    tok = torch.arange(n) // cfg["K"]
    back = tok[:, None] - tok[None, :]              # how many places back body b's character is from body a's
    rows = []
    for k in REACHES + [cfg["ctx"] - 1]:
        model.mask.copy_(full * (back <= k).float())
        loss = val_loss(model, cfg, chars)
        rows.append({"reach": k, "val_loss": loss})
        print(f"reach {k:3d}: {loss:.4f}", flush=True)
    model.mask.copy_(full)
    assert abs(rows[-1]["val_loss"] - recorded) < TOL, (rows[-1]["val_loss"], recorded)
    out = {"name": args.name, "ctx": cfg["ctx"], "rows": rows, "recorded_final_val_loss": recorded}
    (ROOT / "results" / args.name / "lm_reach.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
