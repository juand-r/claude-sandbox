"""Export a trained Level 0 star-field generator (NewtonianFlow, "stars" read-out) for the web
page, plus a reference sample from a fixed noise image so the JS port can be checked.

  python experiments/export_flow.py --name flow_mnist_newtonian
writes results/<name>/export.json
"""
import argparse
import json
from pathlib import Path

import torch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from orrery.newtonian_flow import NewtonianFlow
from orrery.flow import sample

RESULTS = Path(__file__).resolve().parent.parent / "results"


def load_flow(name):
    cfg = json.loads((RESULTS / name / "config.json").read_text())
    assert cfg["arch"] == "newtonian" and cfg["readout"] == "stars", "only the star-field generator is exported"
    model = NewtonianFlow(side=28, n_probes=cfg["probes"], n_steps=cfg["sim_steps"], dt=cfg["sim_dt"],
                          eps=cfg["eps"], readout="stars", seed=cfg["seed"])
    model.load_state_dict(torch.load(RESULTS / name / "ema.pt"))
    return model.eval(), cfg


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--page_steps", type=int, default=25, help="Euler steps the page uses")
    args = p.parse_args()
    model, cfg = load_flow(args.name)
    r = lambda t: [round(float(v), 5) for v in t.flatten()]
    out = {"side": 28, "n_probes": cfg["probes"], "n_steps": cfg["sim_steps"], "dt": cfg["sim_dt"],
           "eps": cfg["eps"], "beta": model.beta, "log_upsilon": r(model.log_upsilon.detach()),
           "Q": r(model.Q.detach()), "R": r(model.R.detach()), "V": r(model.V.detach()),
           "S": r(model.Sv.detach()), "log_b": float(model.log_b), "log_s": float(model.log_s),
           "log_sz": float(model.log_sz), "cfg": cfg["cfg"], "page_steps": args.page_steps}
    # reference: class 3, the page's step count, from the noise the sampler draws with seed 0
    y = torch.tensor([3])
    g = torch.Generator().manual_seed(0)
    noise = torch.randn(1, 1, 28, 28, generator=g)
    ref = sample(model, y, args.page_steps, cfg["cfg"], seed=0)
    out["reference"] = {"class": 3, "noise": r(noise), "image": r(ref)}
    (RESULTS / args.name / "export.json").write_text(json.dumps(out, separators=(",", ":")))
    print("wrote", RESULTS / args.name / "export.json")


if __name__ == "__main__":
    main()
