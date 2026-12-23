"""Validation loss of trained language models as a function of position in the window.

The prediction at window position i (counted from 0) conditions on i + 1 characters. A model
that uses only the current character has the same loss at every position; a model that uses
more history improves with position. This script evaluates each named run on the training
script's validation windows (same split, seed 1234 and number of windows as train_lm.py) and
writes results/<name>/loss_by_position.json: the mean loss at each position, and the overall
mean, which must equal the run's final validation loss (checked here to 1e-4).

  python experiments/loss_by_position.py lm_softmax lm_grav_rv lm_newtonian
"""
import argparse
import json
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from orrery.data import load_shakespeare
from train_lm import build, get_args

VAL_SEED = 1234         # train_lm.py's validation windows
TOL = 1e-4              # allowed difference from the run's recorded final validation loss


def run_args(cfg):
    """The run's arguments: train_lm.py's current defaults, overridden by the saved config.
    Runs made before an option existed lack it in config.json; every option added later
    defaults to the earlier behaviour, and the check against the recorded loss confirms it."""
    saved, sys.argv = sys.argv, ["train_lm.py", "--name", cfg["name"]]
    defaults = vars(get_args())
    sys.argv = saved
    return argparse.Namespace(**{**defaults, **cfg})


@torch.no_grad()
def loss_by_position(model, cfg, data):
    val = data[int(0.9 * len(data)):]
    g = torch.Generator().manual_seed(VAL_SEED)
    starts = torch.randint(0, len(val) - cfg["ctx"] - 1, (cfg["eval_batches"], cfg["batch"]), generator=g)
    per_pos = torch.zeros(cfg["ctx"], dtype=torch.float64)
    batch_means = []
    for row in starts:
        x = torch.stack([val[s:s + cfg["ctx"]] for s in row])
        y = torch.stack([val[s + 1:s + 1 + cfg["ctx"]] for s in row])
        nll = F.cross_entropy(model(x).transpose(1, 2), y, reduction="none")      # (B, ctx)
        per_pos += nll.double().mean(0)
        batch_means.append(nll.mean().item())
    return (per_pos / len(starts)).tolist(), sum(batch_means) / len(batch_means)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("names", nargs="+")
    p.add_argument("--threads", type=int, default=1)
    args = p.parse_args()
    torch.set_num_threads(args.threads)
    text = load_shakespeare()
    chars = sorted(set(text))
    stoi = {c: i for i, c in enumerate(chars)}
    data = torch.tensor([stoi[c] for c in text], dtype=torch.long)
    for name in args.names:
        run = ROOT / "results" / name
        cfg = json.loads((run / "config.json").read_text())
        final = json.loads((run / "final.json").read_text())
        cfg = vars(run_args(cfg))
        model = build(argparse.Namespace(**cfg), len(chars))
        model.load_state_dict(torch.load(run / "model.pt"))
        model.eval()
        per_pos, mean = loss_by_position(model, cfg, data)
        diff = abs(mean - final["final_val_loss"])
        assert diff < TOL, f"{name}: mean {mean:.6f} differs from final_val_loss {final['final_val_loss']:.6f}"
        out = {"name": name, "ctx": cfg["ctx"], "loss_by_position": per_pos, "mean": mean,
               "final_val_loss": final["final_val_loss"]}
        (run / "loss_by_position.json").write_text(json.dumps(out, indent=2))
        print(f"{name}: mean {mean:.4f} (recorded {final['final_val_loss']:.4f}); position 0 {per_pos[0]:.3f}, "
              f"3 {per_pos[3]:.3f}, 15 {per_pos[15]:.3f}, 63 {per_pos[63]:.3f}, last {per_pos[-1]:.3f}", flush=True)


if __name__ == "__main__":
    main()
