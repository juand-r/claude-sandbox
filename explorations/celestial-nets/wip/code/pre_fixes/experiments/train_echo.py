"""Train the fully physical MNIST classifier with gradients measured by echo flights.

The model is orrery.newtonian.NewtonianComputer(readout="moons", interacting=True) with the
body masses fixed. Inference is one flight of the trained system; the class is the moon
that ends highest. Two ways to get the training gradient (--grad):
  echo      every step runs the same physics three times in float64: the forward flight
            and two echo flights from the time-reversed final state (orrery/echo.py). Only
            the read-out (a function of the final state) is differentiated directly; nothing
            is back-propagated through the simulation.
  autograd  backpropagation through the float32 simulation, as train_newtonian.py.
Unless --no_compile, the model (autograd and evaluation) and the echo's force function are
compiled with torch.compile. Everything else is train_newtonian.py: data split, batch, Adam,
learning rates, warm-up and cosine schedule, clipping, checkpoints, evaluation and the
fields of final.json (plus: grad, echo_step, train_step_s, grad_check).

At the first step both gradients are computed on the first batch, and their relative
differences (per parameter and over all parameters) go into the log (record at step 0)
and final.json["grad_check"]:
  echo_vs_autograd        the two training gradients: echo on this model, autograd in float32
  echo_vs_autograd64      echo and autograd both on a float64 copy (the echo's own accuracy)
  autograd_vs_autograd64  float32 against float64 autograd (the float32 rounding, for scale)
The autograd gradients of the check are eager and summed over chunks of the batch (memory).

Example:
  python experiments/train_echo.py --name echo_mnist_h64 --grad echo --probes 64 --epochs 4
"""
import argparse
import copy
import json
import math
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from orrery import echo
from orrery.newtonian import NewtonianComputer
from ckpt import save_ckpt, load_ckpt, open_log
from train_newtonian import RESULTS, load, evaluate, energy_error

# as in train_newtonian.py
LOG_EVERY = 20             # steps between log records
WARMUP_MAX = 100           # warm-up steps: min(WARMUP_MAX, total // WARMUP_DIV)
WARMUP_DIV = 10
EPOCH_SEED_STRIDE = 1000   # the permutation of epoch e is seeded with STRIDE * seed + e
CHECK_CHUNK = 32           # images per autograd pass in the gradient check


def get_args():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--grad", required=True, choices=["echo", "autograd"])
    p.add_argument("--echo_step", type=float, default=None,
                   help="largest injected change of a coordinate or momentum (default: orrery.echo.default_step)")
    # the rest as in train_newtonian.py
    p.add_argument("--dataset", default="mnist", choices=["mnist", "fashion"])
    p.add_argument("--side", type=int, default=28, help="28, or 14 for 2x2 average pooling")
    p.add_argument("--probes", type=int, default=64)
    p.add_argument("--steps", type=int, default=30)
    p.add_argument("--dt", type=float, default=0.1)
    p.add_argument("--eps", type=float, default=1.0)
    p.add_argument("--moons_per_class", type=int, default=1,
                   help="class score = height of the centre of mass of this many moons")
    p.add_argument("--epochs", type=float, default=3)
    p.add_argument("--batch", type=int, default=128)
    p.add_argument("--lr_phys", type=float, default=0.03, help="for positions/velocities")
    p.add_argument("--lr_log", type=float, default=0.01, help="for log-Upsilon, log-kappa")
    p.add_argument("--clip", type=float, default=1.0)
    p.add_argument("--train_subset", type=int, default=0, help="0 = all")
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--eval_every", type=int, default=200)
    p.add_argument("--no_compile", action="store_true")
    p.add_argument("--ckpt_every", type=int, default=100)
    return p.parse_args()


def epoch_perm(seed, epoch, n):
    return torch.randperm(n, generator=torch.Generator().manual_seed(EPOCH_SEED_STRIDE * seed + epoch))


def trainable(model):
    return {n: p for n, p in model.named_parameters() if p.requires_grad}


def autograd_gradients(model, x, y, chunk=CHECK_CHUNK):
    """Gradients of the mean cross-entropy by backpropagation through the simulation."""
    params = trainable(model)
    total = {n: torch.zeros_like(p) for n, p in params.items()}
    for i in range(0, len(x), chunk):
        loss = F.cross_entropy(model(x[i:i + chunk]), y[i:i + chunk], reduction="sum") / len(x)
        for n, g in zip(params, torch.autograd.grad(loss, list(params.values()))):
            total[n] += g
    return total


def rel_diff(a: dict, ref: dict) -> dict:
    """|a - ref| / |ref| for each parameter and for all of them as one vector."""
    out = {n: ((a[n].double() - ref[n].double()).norm() / ref[n].double().norm()).item() for n in ref}
    flat = lambda d: torch.cat([d[n].double().flatten() for n in ref])
    out["all"] = ((flat(a) - flat(ref)).norm() / flat(ref).norm()).item()
    return out


def grad_check(model, x, y, echo_step, force_fn):
    model64 = copy.deepcopy(model).double()
    auto = autograd_gradients(model, x, y)
    auto64 = autograd_gradients(model64, x.double(), y)
    echo_train = echo.newtonian_echo(model, x, y, echo_step, force_fn=force_fn)[2]
    echo64 = echo.newtonian_echo(model64, x.double(), y, echo_step, force_fn=force_fn)[2]
    return {"echo_vs_autograd": rel_diff(echo_train, auto), "echo_vs_autograd64": rel_diff(echo64, auto64),
            "autograd_vs_autograd64": rel_diff(auto, auto64)}


def set_grads(model, grads):
    params = trainable(model)
    if set(grads) != set(params):
        raise ValueError(f"echo gradients for {sorted(grads)}, trainable parameters {sorted(params)}")
    for n, p in params.items():
        p.grad = grads[n]


def main():
    args = get_args()
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    out = RESULTS / args.name
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps(vars(args), indent=2))
    xtr, ytr, xva, yva, xte, yte = load(args)
    # fixed number of sources = largest nonzero-pixel count in any split (static shapes)
    n_sources = max(int((x > 0).flatten(1).sum(1).max()) for x in (xtr, xva, xte))
    model = NewtonianComputer(side=args.side, n_probes=args.probes, n_steps=args.steps, dt=args.dt,
                              eps=args.eps, interacting=True, readout="moons", n_sources=n_sources,
                              seed=args.seed, moons_per_class=args.moons_per_class)
    model.log_mass.requires_grad_(False)          # fixed masses: the system is Hamiltonian
    fwd = model if args.no_compile else torch.compile(model)
    force_fn = echo.forces if args.no_compile else torch.compile(echo.forces)
    echo_step = echo.default_step(torch.float64) if args.echo_step is None else args.echo_step
    groups = {"phys": [], "log": []}
    for name, prm in trainable(model).items():
        groups["log" if "log_" in name else "phys"].append(prm)
    lrs = {"phys": args.lr_phys, "log": args.lr_log}
    opt = torch.optim.Adam([{"params": v, "lr": lrs[k]} for k, v in groups.items() if v])
    for gr_ in opt.param_groups:
        gr_["base_lr"] = gr_["lr"]
    n_params = sum(p.numel() for p in model.parameters())
    total = int(args.epochs * len(xtr) / args.batch)
    warmup = min(WARMUP_MAX, total // WARMUP_DIV)
    print(f"params {n_params}  train {len(xtr)}  steps {total}  grad {args.grad}", flush=True)
    start, extra = load_ckpt(out / "ckpt.pt", {"model": model}, opt)
    log = open_log(out / "log.jsonl", start)
    if start == 0:                                # document the agreement of the two gradients
        idx = epoch_perm(args.seed, 0, len(xtr))[: args.batch]
        extra["grad_check"] = grad_check(model, xtr[idx], ytr[idx], echo_step, force_fn)
        log.write(json.dumps({"step": 0, "grad_check": extra["grad_check"]}) + "\n")
        log.flush()
        print(json.dumps(extra["grad_check"]), flush=True)
    t0, step = time.time() - extra.get("elapsed", 0.0), start
    best_val = extra.get("best_val", 0.0)
    step_time = extra.get("step_time", 0.0)       # wall-clock in training steps only (no evaluation)
    since_log, time_since_log = 0, 0.0
    spe = len(xtr) // args.batch                  # full batches per epoch
    while step < total:
        epoch, k0 = divmod(step, spe)
        perm = epoch_perm(args.seed, epoch, len(xtr))
        for i in range(k0 * args.batch, spe * args.batch, args.batch):
            if step >= total:
                break
            frac = step / total
            scale = min(1.0, (step + 1) / warmup) * 0.5 * (1 + math.cos(math.pi * frac))
            for gr_ in opt.param_groups:
                gr_["lr"] = gr_["base_lr"] * scale
            idx = perm[i:i + args.batch]
            ts = time.time()
            if args.grad == "autograd":
                logits = fwd(xtr[idx])
                loss = F.cross_entropy(logits, ytr[idx])
                opt.zero_grad()
                loss.backward()
            else:
                loss, logits, grads = echo.newtonian_echo(model, xtr[idx], ytr[idx], echo_step, force_fn=force_fn)
                opt.zero_grad()
                set_grads(model, grads)
            gnorm = torch.nn.utils.clip_grad_norm_(model.parameters(), args.clip).item()
            opt.step()
            dt_step = time.time() - ts
            step_time += dt_step
            since_log, time_since_log = since_log + 1, time_since_log + dt_step
            step += 1
            if step % LOG_EVERY == 0:
                acc = (logits.argmax(-1) == ytr[idx]).float().mean().item()
                rec = {"step": step, "loss": loss.item(), "acc": acc, "gnorm": gnorm,
                       "upsilon": model.log_upsilon.exp().item(), "time": time.time() - t0,
                       "step_s": time_since_log / since_log}
                since_log, time_since_log = 0, 0.0
                if step % args.eval_every == 0 or step == total:
                    rec["val_acc"], rec["val_loss"] = evaluate(fwd, xva, yva)
                    if rec["val_acc"] > best_val:
                        best_val = rec["val_acc"]
                    torch.save(model.state_dict(), out / "model.pt")
                log.write(json.dumps(rec) + "\n")
                log.flush()
                print(json.dumps(rec), flush=True)
            if step % args.ckpt_every == 0:
                save_ckpt(out / "ckpt.pt", step, {"model": model}, opt,
                          {"elapsed": time.time() - t0, "best_val": best_val, "step_time": step_time,
                           "grad_check": extra["grad_check"]})
    torch.save(model.state_dict(), out / "model.pt")
    val_acc, val_loss = evaluate(fwd, xva, yva)
    test_acc, test_loss = evaluate(fwd, xte, yte)
    fine_acc, _ = evaluate(model, xte, yte, n_steps=4 * args.steps, dt=args.dt / 4)  # eager
    final = {"name": args.name, "params": n_params, "n_sources": n_sources, "val_acc": val_acc, "test_acc": test_acc,
             "test_loss": test_loss, "test_acc_dt_over_4": fine_acc,
             "energy_rel_error": energy_error(model, xte), "train_time_s": time.time() - t0,
             "upsilon": model.log_upsilon.exp().item(),
             "grad": args.grad, "echo_step": echo_step if args.grad == "echo" else None,
             "train_step_s": step_time / total, "grad_check": extra["grad_check"]}
    (out / "final.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final, indent=2), flush=True)


if __name__ == "__main__":
    main()
