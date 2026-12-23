"""Export a trained machine (experiments/train_machine.py) for the web page.

Writes results/<name>/export.json: every trained number as base64 float32, the flight's settings,
and a few reference inputs with the final scores or photographs computed here in float64. The
page computes in float64 from the same float32 numbers, so web/verify_page.py can demand
agreement to rounding error.

  python experiments/export_machine.py --name reader_main
  python experiments/export_machine.py --xor          (trains examples/xor.py and saves it as results/xor)
"""
import argparse
import base64
import json
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT / "examples"))
import train_machine as tm
import xor

N_REFERENCE = 5
REFERENCE_TEXTS = ["ROMEO:\nWhat say you", "the king of England", "I will not go to th"]


def b64(t):
    return base64.b64encode(t.detach().to(torch.float32).contiguous().numpy().tobytes()).decode()


def load_machine(name):
    """The trained machine of results/<name>, its task and its training options."""
    cfg = json.loads((tm.RESULTS / name / "config.json").read_text())
    args = tm.get_args(["--name", name, "--machine", cfg["machine"]])
    vars(args).update({k: v for k, v in cfg.items() if k in vars(args)})
    task = tm.TASKS[args.machine](args)
    machine = task.build()
    machine.load_state_dict(torch.load(tm.RESULTS / name / "model.pt"))
    return machine, task


def reader_fields(m, task):
    x = task.xte[:N_REFERENCE]
    pixels = (x * 255).round().to(torch.uint8)
    return {"side": m.side, "classes": m.n_classes, "moons": len(m.q0) // m.n_classes, "q0": b64(m.q0), "v0": b64(m.v0),
            "upsilon": m.log_upsilon.exp().item(), "kappa": m.log_kappa.exp().item(),
            "reference": {"pixels": base64.b64encode(pixels.numpy().tobytes()).decode(),
                          "labels": task.yte[:N_REFERENCE].tolist(),
                          "scores": m.double()(pixels.double() / 255).tolist()}}


def painter_fields(m, task):
    fields = {"side": m.side, "classes": len(m.Q), "stars": m.stars, "heavy": m.heavy,
              **{k: b64(getattr(m, k)) for k in ("Q", "V", "A", "W", "noise_mean", "noise_scale")},
              "sigma_q": b64(m.log_sigma_q.exp()), "sigma_v": b64(m.log_sigma_v.exp()), "mass": b64(m.log_mass.exp()),
              "star_mass": m.star_mass[0].item(), "b": m.log_b.exp().item(), "s": m.log_s.exp().item(),
              "sz": m.log_sz.exp().item()}
    y = torch.arange(N_REFERENCE)
    z = m.draw_noise(N_REFERENCE, torch.Generator().manual_seed(0)).double()
    m = m.double()
    xi = (m.noise_mean[y] + (m.noise_scale[y] @ z.flatten(1).unsqueeze(-1)).squeeze(-1)).view_as(z)
    fields["reference"] = {"y": y.tolist(), "z": z.flatten(1).tolist(), "photographs": m(y, xi).flatten(1).tolist()}
    return fields


def writer_fields(m, task):
    fields = {"chars": "".join(task.chars), "window": m.window, "K": m.K, "hidden": m.hidden,
              "moons": len(m.O) // m.vocab, "table": m.table.tolist(), "moon_mass": m.moon_mass[0].item(),
              "kappa": m.log_kappa.exp().item(), **{k: b64(getattr(m, k)) for k in ("Q", "V", "P", "U", "Hq", "Hv", "O", "W")},
              "M": b64(m.log_M.exp()), "Hm": b64(m.log_Hm.exp())}
    idx = torch.tensor([[task.chars.index(c) for c in t[-m.window:]] for t in REFERENCE_TEXTS])
    fields["reference"] = {"texts": [t[-m.window:] for t in REFERENCE_TEXTS], "scores": m.double()(idx).tolist()}
    return fields


def export_xor():
    _, z, (q, v, upsilon, _) = xor.train(seed=0)
    assert ((z > 0) == (xor.XOR > 0.5)).all(), "seed 0 no longer learns XOR"
    out = {"machine": "xor", "q": q.flatten().tolist(), "v": v.flatten().tolist(), "upsilon": upsilon.item(),
           "eps": xor.EPS, "dt": xor.DT, "steps": xor.N_STEPS, "reference": z.tolist()}
    path = tm.RESULTS / "xor" / "export.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))
    print(f"{path}: heights {[round(x, 3) for x in z.tolist()]}")


FIELDS = {"reader": reader_fields, "painter": painter_fields, "writer": writer_fields}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name")
    p.add_argument("--xor", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(1)
    export_xor() if args.xor else export(args.name)


@torch.no_grad()
def export(name):
    machine, task = load_machine(name)
    out = {"name": name, "machine": task.args.machine, "eps": machine.eps, "dt": machine.dt,
           "steps": machine.n_steps, **FIELDS[task.args.machine](machine, task)}
    path = tm.RESULTS / name / "export.json"
    path.write_text(json.dumps(out))
    print(f"{path}: {path.stat().st_size / 1000:.0f} kB")


if __name__ == "__main__":
    main()
