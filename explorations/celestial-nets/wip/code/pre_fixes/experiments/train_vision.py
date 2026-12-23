"""Patch-based image classifiers (ViT-style) with softmax or gravitational token mixing.

Protocol: last 5000 training images = validation (monitoring); test evaluated once at the end.
CIFAR-10 uses random crop (pad 4) and horizontal flip; MNIST/Fashion use no augmentation.

Example:
  python experiments/train_vision.py --name vit_cifar_softmax --dataset cifar10 --mixer softmax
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
from orrery.data import load_mnist, load_cifar10
from orrery.transformer import PatchClassifier
from ckpt import save_ckpt, load_ckpt, open_log

RESULTS = Path(__file__).resolve().parent.parent / "results"
N_VAL = 5000


def get_args():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--dataset", default="mnist", choices=["mnist", "fashion", "cifar10"])
    p.add_argument("--patch", type=int, default=4)
    p.add_argument("--d", type=int, default=128)
    p.add_argument("--layers", type=int, default=4)
    p.add_argument("--heads", type=int, default=4)
    p.add_argument("--mixer", default="softmax", choices=["softmax", "grav"])
    p.add_argument("--mode", default="nbody", choices=["nbody", "restricted"])
    p.add_argument("--d_head", type=int, default=3)
    p.add_argument("--d_value", type=int, default=0)
    p.add_argument("--normalize", action="store_true")
    p.add_argument("--eps", type=float, default=1.0)
    p.add_argument("--mlp", default="gelu", choices=["gelu", "sheets", "none"])
    p.add_argument("--order", type=int, default=1)
    p.add_argument("--epochs", type=float, default=10)
    p.add_argument("--batch", type=int, default=128)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--wd", type=float, default=0.05)
    p.add_argument("--warmup", type=int, default=200)
    p.add_argument("--clip", type=float, default=1.0)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--ckpt_every", type=int, default=200)
    return p.parse_args()


def load(name):
    if name == "cifar10":
        xtr, ytr, xte, yte = load_cifar10()
        to_t = lambda x: torch.tensor(x, dtype=torch.float32).permute(0, 3, 1, 2) / 255.0
    else:
        xtr, ytr, xte, yte = load_mnist(name)
        to_t = lambda x: torch.tensor(x, dtype=torch.float32)[:, None] / 255.0
    xtr, xte = to_t(xtr), to_t(xte)
    mean = xtr.mean((0, 2, 3), keepdim=True)
    std = xtr.std((0, 2, 3), keepdim=True)
    xtr, xte = (xtr - mean) / std, (xte - mean) / std
    ytr, yte = torch.tensor(ytr, dtype=torch.long), torch.tensor(yte, dtype=torch.long)
    return xtr[:-N_VAL], ytr[:-N_VAL], xtr[-N_VAL:], ytr[-N_VAL:], xte, yte


def augment(x):
    """Random crop with 4-pixel zero padding and random horizontal flip (CIFAR)."""
    B, C, H, W = x.shape
    xp = F.pad(x, (4, 4, 4, 4))
    i = torch.randint(0, 9, (B,))
    j = torch.randint(0, 9, (B,))
    rows = (i[:, None] + torch.arange(H)[None])                      # (B, H)
    cols = (j[:, None] + torch.arange(W)[None])                      # (B, W)
    out = xp[torch.arange(B)[:, None, None, None], torch.arange(C)[None, :, None, None],
             rows[:, None, :, None], cols[:, None, None, :]]
    flip = torch.rand(B) < 0.5
    out[flip] = out[flip].flip(-1)
    return out


@torch.no_grad()
def evaluate(model, x, y, batch=500):
    model.eval()
    correct = 0
    for i in range(0, len(x), batch):
        correct += (model(x[i:i + batch]).argmax(-1) == y[i:i + batch]).sum().item()
    model.train()
    return correct / len(x)


def main():
    args = get_args()
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    out = RESULTS / args.name
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps(vars(args), indent=2))
    xtr, ytr, xva, yva, xte, yte = load(args.dataset)
    C, S = xtr.shape[1], xtr.shape[2]
    kw = {}
    if args.mixer == "grav":
        kw = dict(mode=args.mode, d_head=args.d_head, d_value=args.d_value,
                  normalize=args.normalize, eps=args.eps)
    model = PatchClassifier(img_size=S, patch=args.patch, channels=C, n_classes=10, d=args.d,
                            n_layers=args.layers, n_heads=args.heads, mixer=args.mixer,
                            mixer_kw=kw, mlp=args.mlp, order=args.order)
    fwd = torch.compile(model)
    n_params = sum(p.numel() for p in model.parameters())
    decay = [p for p in model.parameters() if p.dim() >= 2]
    no_decay = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": args.wd},
                             {"params": no_decay, "weight_decay": 0.0}], lr=args.lr)
    steps_per_epoch = len(xtr) // args.batch
    total = int(args.epochs * steps_per_epoch)
    print(f"params {n_params}  steps {total}", flush=True)
    start, extra = load_ckpt(out / "ckpt.pt", {"model": model}, opt)
    log = open_log(out / "log.jsonl", start)
    t0, step = time.time() - extra.get("elapsed", 0.0), start
    while step < total:
        # the permutation of epoch e depends only on (seed, e), so a resumed run sees the same data
        epoch, k0 = divmod(step, steps_per_epoch)
        perm = torch.randperm(len(xtr), generator=torch.Generator().manual_seed(1000 * args.seed + epoch))
        for k in range(k0, steps_per_epoch):
            if step >= total:
                break
            lr = args.lr * min(1.0, (step + 1) / args.warmup) * 0.5 * (1 + math.cos(math.pi * step / total))
            for g in opt.param_groups:
                g["lr"] = lr
            idx = perm[k * args.batch:(k + 1) * args.batch]
            x = xtr[idx]
            if args.dataset == "cifar10":
                x = augment(x)
            loss = F.cross_entropy(fwd(x), ytr[idx])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), args.clip)
            opt.step()
            step += 1
            if step % steps_per_epoch == 0 or step == total:
                rec = {"step": step, "epoch": step / steps_per_epoch, "loss": loss.item(),
                       "val_acc": evaluate(fwd, xva, yva), "time": time.time() - t0}
                log.write(json.dumps(rec) + "\n")
                log.flush()
                print(json.dumps(rec), flush=True)
                torch.save(model.state_dict(), out / "model.pt")
            if step % args.ckpt_every == 0:
                save_ckpt(out / "ckpt.pt", step, {"model": model}, opt, {"elapsed": time.time() - t0})
    final = {"name": args.name, "params": n_params, "val_acc": evaluate(fwd, xva, yva),
             "test_acc": evaluate(fwd, xte, yte), "train_time_s": time.time() - t0}
    (out / "final.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final, indent=2), flush=True)


if __name__ == "__main__":
    main()
