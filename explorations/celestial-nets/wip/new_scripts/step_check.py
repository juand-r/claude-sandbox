"""Does a trained writer compute with gravity or with the error of its time step? Fly the same
trained numbers for the same time with 1, 2, 4, 8 times as many steps, and compare the loss, the
highest swarm and the conservation of energy. Writes results/<name>/step_check.json.

  python experiments/step_check.py --name writer_main

The first writer (results/_dev_w_base, 8 steps of 0.25) left out the pulls between moons: for it,
use the code of commit 2620600 and give --n_massive 160 (its bodies other than moons).
"""
import argparse
import json
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "experiments")]
import train_machine as tm
from export_machine import load_machine

BATCH, N_ENERGY = 250, 100


def energy(q, v, m, eps, n_massive):
    """Kinetic plus softened potential energy; pairs of light bodies (index >= n_massive) do not interact."""
    pair = m[:, :, None] * m[:, None] / (torch.cdist(q, q) ** 2 + eps ** 2).sqrt()
    pair[:, n_massive:, n_massive:] = 0
    return 0.5 * (m * (v ** 2).sum(-1)).sum(-1) - pair.triu(1).sum((1, 2))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--n", type=int, default=1000, help="validation positions")
    p.add_argument("--n_massive", type=int, default=None)
    p.add_argument("--factors", type=int, nargs="*", default=[1, 2, 4, 8])
    args = p.parse_args()
    torch.set_num_threads(1)
    machine, task = load_machine(args.name)
    machine.double().grad = "echo"                       # its forward pass is the C simulator
    ends = torch.randint(machine.window, len(task.val), (args.n,), generator=torch.Generator().manual_seed(2 ** 41))
    x, y = task.windows(task.val, ends)
    rows, best = [], {}
    with torch.no_grad():
        q0, v0, m = machine.launch(x[:N_ENERGY])
        e0 = energy(q0, v0, m, machine.eps, args.n_massive or m.shape[1])
        for k in args.factors:
            flight = {"n_steps": k * machine.n_steps, "dt": machine.dt / k}
            scores = torch.cat([machine(x[i:i + BATCH], **flight) for i in range(0, args.n, BATCH)])
            q, v = machine.final_state(x[:N_ENERGY], **flight)
            err = ((energy(q, v, m, machine.eps, args.n_massive or m.shape[1]) - e0) / e0).abs()
            best[k] = scores.argmax(-1)
            rows.append({"steps": flight["n_steps"], "dt": flight["dt"], "loss": F.cross_entropy(scores, y).item(),
                         "energy_error_median": err.median().item(), "energy_error_max": err.max().item()})
        for k, row in zip(args.factors, rows):
            row["same_answer_as_finest"] = (best[k] == best[args.factors[-1]]).double().mean().item()
    (tm.RESULTS / args.name / "step_check.json").write_text(json.dumps({"n": args.n, "n_energy": N_ENERGY, "rows": rows}, indent=2))
    for row in rows:
        print(json.dumps(row))


if __name__ == "__main__":
    main()
