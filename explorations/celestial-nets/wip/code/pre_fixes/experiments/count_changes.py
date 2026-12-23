"""Count test images whose predicted class changes when the time step is divided by four.

For each named Level 0 classifier run, predicts the 10,000 MNIST test images twice: with the
trained integration (n steps of dt) and with 4n steps of dt/4 (same flight time). Writes
results/<name>/count_changes.json with both accuracies and the number of changed predictions.
(This is the script behind Section 4.3; it first ran from a scratch directory at 02:45 UTC and
was moved here unchanged except for the output location.)

  python experiments/count_changes.py nc_mnist_h64_free nc_mnist_h64_inter
"""
import json
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from orrery.data import load_mnist
from plot_newtonian import load_model

BATCH = 500


def main():
    torch.set_num_threads(1)
    for name in sys.argv[1:]:
        model, cfg = load_model(name)
        _, _, xte, yte = load_mnist(cfg["dataset"])
        x = torch.tensor(xte, dtype=torch.float32) / 255.0
        y = torch.tensor(yte)
        p1, p4 = [], []
        with torch.no_grad():
            for i in range(0, len(x), BATCH):
                p1.append(model(x[i:i + BATCH]).argmax(-1))
                p4.append(model(x[i:i + BATCH], n_steps=4 * cfg["steps"], dt=cfg["dt"] / 4).argmax(-1))
        p1, p4 = torch.cat(p1), torch.cat(p4)
        out = {"acc_dt": (p1 == y).float().mean().item(), "acc_dt4": (p4 == y).float().mean().item(),
               "n_changed": int((p1 != p4).sum())}
        (ROOT / "results" / name / "count_changes.json").write_text(json.dumps(out, indent=2))
        print(name, out, flush=True)


if __name__ == "__main__":
    main()
