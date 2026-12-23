"""Character-level language modelling on TinyShakespeare (90/10 train/val split, as nanoGPT).

All models see the same number of tokens (steps * batch * ctx). Validation loss is
estimated on a fixed set of val windows, at every position of each window. Loss is in nats
per character.

The Level 0 model (--arch newtonian, orrery/newtonian_lm.py) has two read-outs (--readout):
a linear map of the final state (the original), or moons, whose final heights are the scores.
Flying moons at every position is about 8 times the cost of the constellations, so with the
moons read-out the training loss uses only --loss_positions positions of each window (default
8), drawn at random each step, one subset for the whole batch; the training loss is then an
unbiased estimate of the all-positions loss. Validation always uses all positions.

Example:
  python experiments/train_lm.py --name lm_softmax --mixer softmax --heads 4
  python experiments/train_lm.py --name lm_grav --mixer grav --mode restricted --heads 8 --d_value 13
  python experiments/train_lm.py --name lm_moons --arch newtonian --readout moons --ctx 64 --eps 0.5 --lr 1e-2 --min_lr 1e-3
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
from orrery.data import load_shakespeare
from orrery.transformer import CharLM
from orrery.hamiltonian import HamiltonianLM
from orrery.newtonian_lm import NewtonianLM, READOUTS
from ckpt import save_ckpt, load_ckpt, open_log

RESULTS = Path(__file__).resolve().parent.parent / "results"
MOON_LOSS_POSITIONS = 8     # default --loss_positions with the moons read-out


def get_args():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--d", type=int, default=128)
    p.add_argument("--layers", type=int, default=4)
    p.add_argument("--heads", type=int, default=4)
    p.add_argument("--ctx", type=int, default=128)
    p.add_argument("--arch", default="transformer", choices=["transformer", "hamiltonian", "newtonian"])
    p.add_argument("--K", type=int, default=8, help="newtonian arch: bodies per token")
    p.add_argument("--sim_steps", type=int, default=8, help="newtonian arch: leapfrog steps")
    p.add_argument("--dt", type=float, default=0.25, help="newtonian arch: leapfrog step size")
    p.add_argument("--readout", default="linear", choices=READOUTS,
                   help="newtonian arch: scores from a linear map of the final state, or the final heights of moons")
    p.add_argument("--loss_positions", type=int, default=None,
                   help="newtonian arch: positions per window in the training loss, drawn at random each step "
                        f"(default {MOON_LOSS_POSITIONS} with --readout moons, all with --readout linear)")
    p.add_argument("--n_sheets", type=int, default=None, help="hamiltonian arch: sheets per layer (default 8d)")
    p.add_argument("--G", type=float, default=0.05, help="hamiltonian arch: initial G")
    p.add_argument("--mixer", default="softmax", choices=["softmax", "grav"])
    p.add_argument("--mode", default="nbody", choices=["nbody", "restricted"])
    p.add_argument("--d_head", type=int, default=3)
    p.add_argument("--d_value", type=int, default=0)
    p.add_argument("--normalize", action="store_true")
    p.add_argument("--law", default="newton3d", choices=["newton3d", "gauss"])
    p.add_argument("--eps", type=float, default=1.0)
    p.add_argument("--mlp", default="gelu", choices=["gelu", "sheets", "none"])
    p.add_argument("--order", type=int, default=1)
    p.add_argument("--steps", type=int, default=3000)
    p.add_argument("--batch", type=int, default=32)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--min_lr", type=float, default=1e-4)
    p.add_argument("--wd", type=float, default=0.1)
    p.add_argument("--warmup", type=int, default=100)
    p.add_argument("--clip", type=float, default=1.0)
    p.add_argument("--eval_every", type=int, default=250)
    p.add_argument("--ckpt_every", type=int, default=250)
    p.add_argument("--eval_batches", type=int, default=40)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args()
    if args.arch != "newtonian" and (args.readout != "linear" or args.loss_positions is not None):
        p.error("--readout and --loss_positions apply to --arch newtonian only")
    if args.arch == "newtonian" and args.loss_positions is None:
        args.loss_positions = MOON_LOSS_POSITIONS if args.readout == "moons" else args.ctx
    if args.loss_positions is not None and not 1 <= args.loss_positions <= args.ctx:
        p.error(f"--loss_positions must be between 1 and --ctx ({args.ctx})")
    return args


def build(args, vocab):
    if args.arch == "newtonian":
        return NewtonianLM(vocab, ctx_len=args.ctx, K=args.K, n_steps=args.sim_steps, dt=args.dt, eps=args.eps,
                           readout=args.readout)
    if args.arch == "hamiltonian":
        return HamiltonianLM(vocab, d=args.d, n_layers=args.layers, n_heads=args.heads, ctx_len=args.ctx,
                             n_sheets=args.n_sheets, d_head=args.d_head, eps=args.eps, G=args.G)
    kw = {}
    if args.mixer == "grav":
        kw = dict(mode=args.mode, d_head=args.d_head, d_value=args.d_value,
                  normalize=args.normalize, eps=args.eps, law=args.law)
    return CharLM(vocab, d=args.d, n_layers=args.layers, n_heads=args.heads, ctx_len=args.ctx,
                  mixer=args.mixer, mixer_kw=kw, mlp=args.mlp, order=args.order)


def main():
    args = get_args()
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    out = RESULTS / args.name
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps(vars(args), indent=2))

    text = load_shakespeare()
    chars = sorted(set(text))
    stoi = {c: i for i, c in enumerate(chars)}
    data = torch.tensor([stoi[c] for c in text], dtype=torch.long)
    n = int(0.9 * len(data))
    train, val = data[:n], data[n:]
    g = torch.Generator().manual_seed(1234)
    val_starts = torch.randint(0, len(val) - args.ctx - 1, (args.eval_batches, args.batch), generator=g)

    def batch(split_data, starts):
        x = torch.stack([split_data[s:s + args.ctx] for s in starts])
        y = torch.stack([split_data[s + 1:s + 1 + args.ctx] for s in starts])
        return x, y

    @torch.no_grad()
    def val_loss():
        model.eval()
        tot = 0.0
        for starts in val_starts:
            x, y = batch(val, starts)
            tot += F.cross_entropy(fwd(x).flatten(0, 1), y.flatten()).item()
        model.train()
        return tot / len(val_starts)

    model = build(args, len(chars))
    fwd = torch.compile(model)
    n_params = sum(p.numel() for p in model.parameters())
    # no weight decay for the Newtonian LM: decay would pull every body towards the origin
    decay = [p for p in model.parameters() if p.dim() >= 2 and args.arch != "newtonian"]
    no_decay = [p for p in model.parameters() if p.dim() < 2 or args.arch == "newtonian"]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": args.wd},
                             {"params": no_decay, "weight_decay": 0.0}], lr=args.lr, betas=(0.9, 0.99))
    print(f"params {n_params}", flush=True)
    start, extra = load_ckpt(out / "ckpt.pt", {"model": model}, opt)
    log = open_log(out / "log.jsonl", start)
    t0 = time.time() - extra.get("elapsed", 0.0)
    best, ema, vl = extra.get("best", float("inf")), extra.get("ema"), extra.get("vl")
    # NewtonianLM with --loss_positions < --ctx: the loss uses a random subset of positions per step
    subset = args.loss_positions is not None and args.loss_positions < args.ctx
    for step in range(start + 1, args.steps + 1):
        if step < args.warmup:
            lr = args.lr * step / args.warmup
        else:
            frac = (step - args.warmup) / max(1, args.steps - args.warmup)
            lr = args.min_lr + 0.5 * (args.lr - args.min_lr) * (1 + math.cos(math.pi * frac))
        for gr_ in opt.param_groups:
            gr_["lr"] = lr
        x, y = batch(train, torch.randint(0, len(train) - args.ctx - 1, (args.batch,)))
        if subset:
            pos = torch.randperm(args.ctx)[:args.loss_positions]
            loss = F.cross_entropy(fwd(x, pos).flatten(0, 1), y[:, pos].flatten())
        else:
            loss = F.cross_entropy(fwd(x).flatten(0, 1), y.flatten())
        opt.zero_grad(set_to_none=True)
        loss.backward()
        gnorm = torch.nn.utils.clip_grad_norm_(model.parameters(), args.clip).item()
        opt.step()
        ema = loss.item() if ema is None else 0.98 * ema + 0.02 * loss.item()
        if step % args.eval_every == 0 or step == args.steps:
            vl = val_loss()
            best = min(best, vl)
            rec = {"step": step, "train_loss_ema": ema, "val_loss": vl, "gnorm": gnorm, "lr": lr,
                   "time": time.time() - t0}
            log.write(json.dumps(rec) + "\n")
            log.flush()
            print(json.dumps(rec), flush=True)
            torch.save(model.state_dict(), out / "model.pt")
        if step % args.ckpt_every == 0:
            save_ckpt(out / "ckpt.pt", step, {"model": model}, opt,
                      {"elapsed": time.time() - t0, "best": best, "ema": ema, "vl": vl})
    torch.manual_seed(0)
    prompt = torch.tensor([[stoi[c] for c in "ROMEO:\n"]])
    sample = model.generate(prompt, 600, temperature=0.8, top_k=20)[0]
    sample_text = "".join(chars[i] for i in sample.tolist())
    (out / "sample.txt").write_text(sample_text)
    final = {"name": args.name, "params": n_params, "final_val_loss": vl, "best_val_loss": best,
             "train_time_s": time.time() - t0, "tokens_seen": args.steps * args.batch * args.ctx}
    (out / "final.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final, indent=2), flush=True)
    print(sample_text, flush=True)


if __name__ == "__main__":
    main()
