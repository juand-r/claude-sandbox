"""Which characters does the Level 0 language model make heavy?

In the Level 0 language model (orrery/newtonian_lm.py) every character type is a
constellation of K bodies with trained masses. A constellation's total mass sets how strongly
it pulls on the bodies of later characters, seen from a distance. This script lists the total
mass and the size (root-mean-square distance of the bodies from their centre of mass) of each
character's constellation and writes results/<name>/lm_masses.json.

  python experiments/lm_masses.py --name lm_newtonian
"""
import argparse
import json
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from export_lm import load_lm
from orrery.newtonian_lm import INIT_MASS

N_SHOW = 10


def show(c):
    return {"\n": "newline", " ": "space"}.get(c, c)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--results", default=str(ROOT / "results"))
    args = p.parse_args()
    model, cfg, chars = load_lm(args.name, Path(args.results))
    with torch.no_grad():
        m = model.log_M.exp()                                     # (V, K)
        total = m.sum(1)
        com = (m.unsqueeze(-1) * model.Q).sum(1) / total.unsqueeze(-1)
        size = (m * ((model.Q - com.unsqueeze(1)) ** 2).sum(-1)).sum(1).div(total).sqrt()
    rows = sorted(({"char": show(c), "total_mass": total[i].item(), "size": size[i].item()}
                   for i, c in enumerate(chars)), key=lambda r: -r["total_mass"])
    out = {"name": args.name, "K": cfg["K"], "initial_total_mass": INIT_MASS * cfg["K"], "rows": rows}
    (Path(args.results) / args.name / "lm_masses.json").write_text(json.dumps(out, indent=2))
    print(f"initial total mass per character: {out['initial_total_mass']:.2f}")
    print("heaviest:", ", ".join(f"{r['char']} {r['total_mass']:.2f}" for r in rows[:N_SHOW]))
    print("lightest:", ", ".join(f"{r['char']} {r['total_mass']:.2f}" for r in rows[-N_SHOW:]))


if __name__ == "__main__":
    main()
