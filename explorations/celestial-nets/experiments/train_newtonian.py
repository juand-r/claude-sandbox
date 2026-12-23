"""Train a Level 0 Newtonian computer (orrery.newtonian) on MNIST or Fashion-MNIST.

Protocol: the last 5000 training images are a validation set used for monitoring and
hyperparameter choices; the test set is evaluated once at the end. Final evaluation
also re-runs the trained system with a 4x finer time step (same total time) to check
that the computation is the physics and not an artifact of the discretization.

Example:
  python experiments/train_newtonian.py --name nc_mnist_h64 --dataset mnist --probes 64 --epochs 4
"""
import argparse
import json
import math
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from orrery.data import load_mnist
from orrery.newtonian import NewtonianComputer
from ckpt import save_ckpt, load_ckpt, open_log

RESULTS = Path(__file__).resolve().parent.parent / "results"
N_VAL = 5000


def get_args():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--dataset", default="mnist", choices=["mnist", "fashion"])
    p.add_argument("--side", type=int, default=28, help="28, or 14 for 2x2 average pooling")
    p.add_argument("--probes", type=int, default=64)
    p.add_argument("--steps", type=int, default=30)
    p.add_argument("--dt", type=float, default=0.1)
    p.add_argument("--eps", type=float, default=1.0)
    p.add_argument("--interacting", action="store_true")
    p.add_argument("--learn_sites", action="store_true")
    p.add_argument("--readout", default="linear", choices=["linear", "moons", "field"])
    p.add_argument("--moons_per_class", type=int, default=1,
                   help="moons read-out: class score = height of the centre of mass of this many moons")
    p.add_argument("--freeze_bodies", action="store_true",
                   help="reservoir control: bodies keep their random initial conditions; only the readout is trained")
    p.add_argument("--epochs", type=float, default=3)
    p.add_argument("--batch", type=int, default=128)
    p.add_argument("--lr_phys", type=float, default=0.03, help="for positions/velocities")
    p.add_argument("--lr_log", type=float, default=0.01, help="for log-masses, log-Upsilon")
    p.add_argument("--lr_readout", type=float, default=3e-3)
    p.add_argument("--clip", type=float, default=1.0)
    p.add_argument("--train_subset", type=int, default=0, help="0 = all")
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--eval_every", type=int, default=200)
    p.add_argument("--no_compile", action="store_true")
    p.add_argument("--ckpt_every", type=int, default=100)
    p.add_argument("--eval_only", action="store_true",
                   help="skip training: run the final evaluation on results/<name>/model.pt")
    return p.parse_args()


def load(args):
    xtr, ytr, xte, yte = load_mnist(args.dataset)
    def prep(x):
        x = torch.tensor(x, dtype=torch.float32) / 255.0
        if args.side == 14:
            x = F.avg_pool2d(x[:, None], 2)[:, 0]
        return x
    xtr, xte = prep(xtr), prep(xte)
    ytr, yte = torch.tensor(ytr, dtype=torch.long), torch.tensor(yte, dtype=torch.long)
    xva, yva = xtr[-N_VAL:], ytr[-N_VAL:]
    xtr, ytr = xtr[:-N_VAL], ytr[:-N_VAL]
    if args.train_subset:
        xtr, ytr = xtr[: args.train_subset], ytr[: args.train_subset]
    return xtr, ytr, xva, yva, xte, yte


@torch.no_grad()
def evaluate(model, x, y, batch=500, **sim_kwargs):
    model.eval()
    correct, loss = 0, 0.0
    for i in range(0, len(x), batch):
        logits = model(x[i:i + batch], **sim_kwargs)
        loss += F.cross_entropy(logits, y[i:i + batch], reduction="sum").item()
        correct += (logits.argmax(-1) == y[i:i + batch]).sum().item()
    model.train()
    return correct / len(x), loss / len(x)


@torch.no_grad()
def energy_error(model, x, n=500):
    """Relative energy change |E_T - E_0| / |E_0| per image, for the trained system."""
    x = x[:n]
    src_q0 = model.q0.expand(len(x), -1, -1)
    src_v0 = model.v0.expand(len(x), -1, -1)
    E0 = model.energy(x, src_q0, src_v0)
    q, v = model.simulate(x)
    E1 = model.energy(x, q, v)
    rel = ((E1 - E0).abs() / E0.abs().clamp_min(1e-8))
    return {"median": rel.median().item(), "p95": rel.quantile(0.95).item(), "max": rel.max().item()}


def main():
    args = get_args()
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    out = RESULTS / args.name
    out.mkdir(parents=True, exist_ok=True)
    if not args.eval_only:              # keep the training config of the run being evaluated
        (out / "config.json").write_text(json.dumps(vars(args), indent=2))
    xtr, ytr, xva, yva, xte, yte = load(args)
    # fixed number of sources = largest nonzero-pixel count in any split (static shapes)
    n_sources = max(int((x > 0).flatten(1).sum(1).max()) for x in (xtr, xva, xte))
    model = NewtonianComputer(side=args.side, n_probes=args.probes, n_steps=args.steps, dt=args.dt,
                              eps=args.eps, interacting=args.interacting, learn_sites=args.learn_sites,
                              readout=args.readout, n_sources=n_sources, seed=args.seed,
                              moons_per_class=args.moons_per_class)
    fwd = model if args.no_compile else torch.compile(model)
    if args.freeze_bodies:
        for name, prm in model.named_parameters():
            if not name.startswith("readout"):
                prm.requires_grad_(False)
    groups = {"phys": [], "log": [], "readout": []}
    for name, prm in model.named_parameters():
        if not prm.requires_grad:
            continue
        key = "readout" if name.startswith("readout") else ("log" if "log_" in name else "phys")
        groups[key].append(prm)
    lrs = {"phys": args.lr_phys, "log": args.lr_log, "readout": args.lr_readout}
    opt = torch.optim.Adam([{"params": v, "lr": lrs[k]} for k, v in groups.items() if v])
    for gr_ in opt.param_groups:
        gr_["base_lr"] = gr_["lr"]
    n_params = sum(p.numel() for p in model.parameters())
    total = int(args.epochs * len(xtr) / args.batch)
    warmup = min(100, total // 10)
    print(f"params {n_params}  train {len(xtr)}  steps {total}", flush=True)
    if args.eval_only:
        model.load_state_dict(torch.load(out / "model.pt"))
        start, extra = total, {"note": "eval_only on model.pt"}
        log = None
    else:
        start, extra = load_ckpt(out / "ckpt.pt", {"model": model}, opt)
        log = open_log(out / "log.jsonl", start)
    t0, step = time.time() - extra.get("elapsed", 0.0), start
    best_val = extra.get("best_val", 0.0)
    spe = len(xtr) // args.batch                     # full batches per epoch
    while step < total:
        # the permutation of epoch e depends only on (seed, e), so a resumed run sees the same data
        epoch, k0 = divmod(step, spe)
        perm = torch.randperm(len(xtr), generator=torch.Generator().manual_seed(1000 * args.seed + epoch))
        for i in range(k0 * args.batch, spe * args.batch, args.batch):
            if step >= total:
                break
            frac = step / total
            scale = min(1.0, (step + 1) / warmup) * 0.5 * (1 + math.cos(math.pi * frac))
            for gr_ in opt.param_groups:
                gr_["lr"] = gr_["base_lr"] * scale
            idx = perm[i:i + args.batch]
            logits = fwd(xtr[idx])
            loss = F.cross_entropy(logits, ytr[idx])
            opt.zero_grad()
            loss.backward()
            gnorm = torch.nn.utils.clip_grad_norm_(model.parameters(), args.clip).item()
            opt.step()
            step += 1
            if step % 20 == 0:
                acc = (logits.argmax(-1) == ytr[idx]).float().mean().item()
                rec = {"step": step, "loss": loss.item(), "acc": acc, "gnorm": gnorm,
                       "upsilon": model.log_upsilon.exp().item(), "time": time.time() - t0}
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
                          {"elapsed": time.time() - t0, "best_val": best_val})
    if not args.eval_only:
        torch.save(model.state_dict(), out / "model.pt")
    val_acc, val_loss = evaluate(fwd, xva, yva)
    test_acc, test_loss = evaluate(fwd, xte, yte)
    fine_acc, _ = evaluate(model, xte, yte, n_steps=4 * args.steps, dt=args.dt / 4)  # eager
    final = {"name": args.name, "params": n_params, "n_sources": n_sources, "val_acc": val_acc, "test_acc": test_acc,
             "test_loss": test_loss, "test_acc_dt_over_4": fine_acc,
             "energy_rel_error": energy_error(model, xte), "train_time_s": time.time() - t0,
             "upsilon": model.log_upsilon.exp().item()}
    if args.eval_only:
        final["note"] = "final evaluation of model.pt without (further) training (--eval_only)"
    (out / "final.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final, indent=2), flush=True)


if __name__ == "__main__":
    main()
