"""Class-conditional image generation by flow matching (rectified flow) with a
gravitational (or softmax) transformer as the velocity network.

Training: x0 ~ N(0, I), x1 = image in [-1, 1], t ~ logit-normal, x_t = (1 - t) x0 + t x1,
regress v(x_t, t, y) onto x1 - x0. Labels are dropped with probability p_uncond so the
same network also gives the unconditional velocity (classifier-free guidance).
Sampling: Euler integration of dx/dt = v from t = 0 to 1 with an EMA copy of the weights.
Evaluation (see eval_cnn.py): accuracy of a separate MNIST CNN on conditional samples,
and the Frechet distance in that CNN's feature space (CNN-FD; not standard FID).

Example:
  python experiments/train_flow.py --name flow_softmax --mixer softmax
"""
import argparse
import copy
import json
import math
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from orrery.data import load_mnist
from orrery.transformer import FlowNet
from orrery.hamiltonian import HamiltonianFlowNet
from eval_cnn import load_eval_cnn, cnn_features, frechet_distance, balanced_split

RESULTS = Path(__file__).resolve().parent.parent / "results"


def get_args():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--dataset", default="mnist", choices=["mnist", "fashion"])
    p.add_argument("--patch", type=int, default=4)
    p.add_argument("--d", type=int, default=128)
    p.add_argument("--layers", type=int, default=6)
    p.add_argument("--heads", type=int, default=4)
    p.add_argument("--arch", default="transformer", choices=["transformer", "hamiltonian"])
    p.add_argument("--n_sheets", type=int, default=None, help="hamiltonian arch: sheets per layer (default 8d)")
    p.add_argument("--mixer", default="softmax", choices=["softmax", "grav"])
    p.add_argument("--mode", default="nbody", choices=["nbody", "restricted"])
    p.add_argument("--d_head", type=int, default=3)
    p.add_argument("--d_value", type=int, default=0)
    p.add_argument("--normalize", action="store_true")
    p.add_argument("--eps", type=float, default=1.0)
    p.add_argument("--mlp", default="gelu", choices=["gelu", "sheets", "none"])
    p.add_argument("--order", type=int, default=1)
    p.add_argument("--steps", type=int, default=8000)
    p.add_argument("--batch", type=int, default=128)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--warmup", type=int, default=200)
    p.add_argument("--ema", type=float, default=0.999)
    p.add_argument("--p_uncond", type=float, default=0.1)
    p.add_argument("--sample_steps", type=int, default=50)
    p.add_argument("--cfg", type=float, default=2.0, help="guidance weight w: v_u + w (v_c - v_u)")
    p.add_argument("--n_eval", type=int, default=2000)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--seed", type=int, default=0)
    return p.parse_args()


@torch.no_grad()
def sample(model, y, steps, cfg, null_class=10, seed=0):
    """Euler integration of the learned flow with classifier-free guidance."""
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(len(y), 1, 28, 28, generator=g)
    null = torch.full_like(y, null_class)
    for k in range(steps):
        t = torch.full((len(y),), k / steps)
        vc = model(x, t, y)
        if cfg == 1.0:
            v = vc
        else:
            vu = model(x, t, null)
            v = vu + cfg * (vc - vu)
        x = x + v / steps
    return x.clamp(-1, 1)


def main():
    args = get_args()
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    out = RESULTS / args.name
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps(vars(args), indent=2))
    xtr, ytr, xte, yte = load_mnist(args.dataset)
    prep = lambda x: torch.tensor(x, dtype=torch.float32)[:, None] / 127.5 - 1.0
    xtr, xte = prep(xtr), prep(xte)
    ytr, yte = torch.tensor(ytr, dtype=torch.long), torch.tensor(yte, dtype=torch.long)
    kw = {}
    if args.mixer == "grav":
        kw = dict(mode=args.mode, d_head=args.d_head, d_value=args.d_value,
                  normalize=args.normalize, eps=args.eps)
    if args.arch == "hamiltonian":
        model = HamiltonianFlowNet(img_size=28, patch=args.patch, channels=1, n_classes=10, d=args.d,
                                   n_layers=args.layers, n_heads=args.heads, n_sheets=args.n_sheets,
                                   d_head=args.d_head, eps=args.eps)
    else:
        model = FlowNet(img_size=28, patch=args.patch, channels=1, n_classes=10, d=args.d,
                        n_layers=args.layers, n_heads=args.heads, mixer=args.mixer, mixer_kw=kw,
                        mlp=args.mlp, order=args.order)
    ema = copy.deepcopy(model).requires_grad_(False)
    fwd = torch.compile(model)
    n_params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)
    print(f"params {n_params}", flush=True)
    log = open(out / "log.jsonl", "w")
    t0, ema_loss = time.time(), None
    for step in range(1, args.steps + 1):
        lr = args.lr * min(1.0, step / args.warmup) * 0.5 * (1 + math.cos(math.pi * step / args.steps))
        for g in opt.param_groups:
            g["lr"] = lr
        idx = torch.randint(0, len(xtr), (args.batch,))
        x1, y = xtr[idx], ytr[idx].clone()
        y[torch.rand(args.batch) < args.p_uncond] = 10
        x0 = torch.randn_like(x1)
        t = torch.sigmoid(torch.randn(args.batch))
        xt = (1 - t)[:, None, None, None] * x0 + t[:, None, None, None] * x1
        loss = F.mse_loss(fwd(xt, t, y), x1 - x0)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        with torch.no_grad():
            for pe, pm in zip(ema.parameters(), model.parameters()):
                pe.lerp_(pm, 1 - args.ema)
        ema_loss = loss.item() if ema_loss is None else 0.99 * ema_loss + 0.01 * loss.item()
        if step % 200 == 0 or step == args.steps:
            rec = {"step": step, "loss_ema": ema_loss, "lr": lr, "time": time.time() - t0}
            log.write(json.dumps(rec) + "\n")
            log.flush()
            print(json.dumps(rec), flush=True)
        if step % 2000 == 0 or step == args.steps:
            torch.save(ema.state_dict(), out / "ema.pt")
    train_time = time.time() - t0

    # evaluation with the EMA weights
    cnn = load_eval_cnn(args.dataset)
    y_eval = torch.arange(10).repeat_interleave(args.n_eval // 10)
    t1 = time.time()
    xs = torch.cat([sample(ema, y_eval[i:i + 200], args.sample_steps, args.cfg, seed=i)
                    for i in range(0, len(y_eval), 200)])
    sample_time = time.time() - t1
    with torch.no_grad():
        pred = torch.cat([cnn(xs[i:i + 500]).argmax(-1) for i in range(0, len(xs), 500)])
    cond_acc = (pred == y_eval).float().mean().item()
    # reference: a random class-balanced set of real test images (same size and class mix as
    # the samples); the floor is the distance between two such disjoint real sets
    ref_a, ref_b = balanced_split(yte.numpy(), args.n_eval // 10)
    f_ref = cnn_features(cnn, xte[ref_a])
    fd = frechet_distance(cnn_features(cnn, xs), f_ref)
    fd_floor = frechet_distance(cnn_features(cnn, xte[ref_b]), f_ref)
    np.save(out / "samples_grid.npy", sample(ema, torch.arange(10).repeat(10), args.sample_steps,
                                              args.cfg, seed=999).numpy())
    final = {"name": args.name, "params": n_params, "final_loss_ema": ema_loss,
             "cond_class_acc": cond_acc, "cnn_fd": fd, "cnn_fd_real_floor": fd_floor, "cfg": args.cfg,
             "sample_steps": args.sample_steps, "train_time_s": train_time,
             "sample_time_s": sample_time}
    (out / "final.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final, indent=2), flush=True)


if __name__ == "__main__":
    main()
