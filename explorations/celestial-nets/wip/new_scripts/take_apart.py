"""Take a trained machine apart: change one thing at a time in its flight or its read-out, without
training again, and measure what the answer loses. Writes results/<name>/take_apart.json.

Reader (test images):
  time         accuracy if the heights are read after k steps instead of at the end
  moons        accuracy if only k random moons per swarm are read (mean of DRAWS draws)
  highest_moon accuracy if the answer is the swarm of the single highest moon
  released     accuracy if the pixels are bodies at rest that fall towards each other during the
               flight, instead of being pinned (the machine was trained with pinned pixels)
  energy       relative energy error of the moons' flights, |E_T - E_0| / |E_0|, per moon
Painter (evaluation network of experiments/eval_cnn.py):
  no_chance    class accuracy of the ten pictures drawn with all random numbers zero
  no_flight    class accuracy if the stars are photographed where they are launched
  variety      mean distance between two pictures of a class, samples and real test digits
Writer (validation positions):
  history      loss if only the newest k characters are the true ones and the older ones are
               replaced by characters drawn at random from the validation text
  energy       relative energy error of the flights

  python experiments/take_apart.py --name reader_main --n 2000
"""
import argparse
import json
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
import train_machine as tm
from export_machine import load_machine
from orrery.flight import fly
from orrery.machines import swarm_heights

BATCH = 250
DRAWS = 5
LIGHT = 1e-9          # mass of a body that must feel the others without pulling on them


def batches(n):
    return [slice(i, min(i + BATCH, n)) for i in range(0, n, BATCH)]


def accuracy(scores, y):
    return (scores.argmax(-1) == y).float().mean().item()


def reader(machine, task, n):
    x, y = task.xte[:n], task.yte[:n]
    K = machine.n_classes
    q = torch.cat([machine.final_state(x[b])[0] for b in batches(n)])
    z = q[..., 2].reshape(n, K, -1)                       # heights (images, swarms, moons)
    out = {"n_images": n, "accuracy": accuracy(z.mean(-1), y)}

    out["time"] = {k: accuracy(torch.cat([machine(x[b], n_steps=k) for b in batches(n)]), y)
                   for k in range(0, machine.n_steps + 1, 3)}

    g, moons = torch.Generator().manual_seed(0), z.shape[-1]
    out["moons"] = {}
    for k in (1, 3, 10, 30, 100):
        if k > moons:
            break
        accs = []
        for _ in range(DRAWS):
            pick = torch.rand(K, moons, generator=g).argsort(-1)[:, :k]
            accs.append(accuracy(z.gather(2, pick.expand(n, -1, -1)).mean(-1), y))
        out["moons"][k] = sum(accs) / DRAWS
    out["highest_moon"] = accuracy(z.max(-1).values, y)

    scores, shrink = [], []
    for b in batches(n):
        src, msrc = machine.ink(x[b])
        B, P = msrc.shape
        q0 = torch.cat([src, machine.q0.expand(B, -1, -1)], 1)
        v0 = torch.cat([torch.zeros_like(src), machine.v0.expand(B, -1, -1)], 1)
        m = torch.cat([msrc.clamp_min(LIGHT), torch.full((B, len(machine.q0)), LIGHT)], 1)
        qT, _ = fly(q0, v0, m, eps=machine.eps, dt=machine.dt, n_steps=machine.n_steps, n_massive=P, grad="echo")
        scores.append(swarm_heights(qT[:, P:], K))
        centre = lambda p: (p * msrc[..., None]).sum(1, keepdim=True) / msrc.sum(1)[:, None, None]
        radius = lambda p: (((p - centre(p)) ** 2).sum(-1) * msrc).sum(1).div(msrc.sum(1)).sqrt()
        shrink.append(torch.stack([radius(src), radius(qT[:, :P])], 1))
    out["released"] = {"accuracy": accuracy(torch.cat(scores), y),
                       "ink_radius_before_after": torch.cat(shrink).mean(0).tolist()}

    src, msrc = machine.ink(x[:BATCH])
    q0, v0 = machine.q0.expand(len(src), -1, -1), machine.v0.expand(len(src), -1, -1)
    qT, vT = machine.final_state(x[:BATCH])

    def energy(p, v):
        r2 = ((p[:, :, None] - src[:, None]) ** 2).sum(-1) + machine.eps ** 2
        return 0.5 * (v ** 2).sum(-1) - (msrc[:, None] / r2.sqrt()).sum(-1)

    e0, eT = energy(q0, v0), energy(qT, vT)
    err = ((eT - e0) / e0).abs().flatten()
    out["energy"] = {"median": err.median().item(), "99_percent": err.quantile(0.99).item(), "max": err.max().item()}
    return out


def painter(machine, task, n):
    from eval_cnn import load_eval_cnn
    from train_flightgen import N_CLASSES
    cnn = load_eval_cnn(task.args.dataset)
    y = torch.arange(N_CLASSES).repeat_interleave(n // N_CLASSES)
    g = torch.Generator().manual_seed(2 ** 41)
    xi = machine.draw_launch(y, g)
    draw = lambda y, xi, **k: torch.cat([machine(y[b], xi[b], **k) for b in batches(len(y))])
    judge = lambda pics, y: accuracy(torch.cat([cnn(pics[b]) for b in batches(len(y))]), y)
    pics = draw(y, xi)
    ten = torch.arange(N_CLASSES)
    out = {"n_samples": n, "class_accuracy": judge(pics, y),
           "no_chance": judge(draw(ten, torch.zeros(N_CLASSES, *machine.noise_shape)), ten),
           "no_flight": judge(draw(ten, torch.zeros(N_CLASSES, *machine.noise_shape), n_steps=0), ten)}

    def variety(images):
        flat = images.flatten(1)
        d = torch.cdist(flat, flat)
        return (d.sum() / (len(flat) * (len(flat) - 1))).item()

    rows = []
    for c in range(N_CLASSES):
        real = task.xte[task.yte == c][:n // N_CLASSES]
        rows.append({"class": c, "samples": variety(pics[y == c]), "real": variety(real)})
    out["variety"] = {"per_class": rows, "mean_ratio": sum(r["samples"] / r["real"] for r in rows) / N_CLASSES}
    return out


def writer(machine, task, n):
    g = torch.Generator().manual_seed(2 ** 41)
    ends = torch.randint(machine.window, len(task.val), (n,), generator=g)
    x, y = task.windows(task.val, ends)
    noise = task.val[torch.randint(len(task.val), x.shape, generator=g)]
    loss = lambda idx: F.cross_entropy(torch.cat([machine(idx[b]) for b in batches(n)]), y).item()
    out = {"n_positions": n, "loss": loss(x), "history": {}}
    for k in (0, 1, 2, 3, 4, 6, 8, 12, 16):
        keep = torch.arange(machine.window) >= machine.window - k
        out["history"][k] = loss(torch.where(keep, x, noise))

    q0, v0, m = machine.launch(x[:BATCH])
    qT, vT = machine.final_state(x[:BATCH])

    def energy(p, v):
        r2 = torch.cdist(p, p) ** 2 + machine.eps ** 2
        pair = m[:, :, None] * m[:, None] / r2.sqrt()
        return 0.5 * (m * (v ** 2).sum(-1)).sum(-1) - pair.triu(1).sum((1, 2))

    err = ((energy(qT, vT) - energy(q0, v0)) / energy(q0, v0)).abs()
    out["energy"] = {"median": err.median().item(), "max": err.max().item()}
    out["largest_mass"] = m.max().item()
    return out


PARTS = {"reader": reader, "painter": painter, "writer": writer}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--n", type=int, default=2000, help="images, samples or positions")
    p.add_argument("--threads", type=int, default=1)
    args = p.parse_args()
    torch.set_num_threads(args.threads)
    machine, task = load_machine(args.name)
    machine.grad = "echo"                                 # its forward pass is the C simulator
    t = time.time()
    with torch.no_grad():
        out = PARTS[task.args.machine](machine, task, args.n)
    (tm.RESULTS / args.name / "take_apart.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2), f"\n{time.time() - t:.1f} s")


if __name__ == "__main__":
    main()
