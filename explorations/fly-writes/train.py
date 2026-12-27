"""Train the fly's wiring (or a control wiring) on the mixture of tasks.

usage: train.py RUN_DIR [--wiring fly|degree|layered|counts|random] [--steps N] [--lr LR] [--hours H] ...

Logs go to RUN_DIR/log.jsonl, held-out evaluations to RUN_DIR/eval.jsonl and
RUN_DIR/samples.txt, checkpoints to RUN_DIR/ckpt.pt (latest) and RUN_DIR/ckpt_*.pt
(milestones). Restarting with the same RUN_DIR resumes from ckpt.pt. A resumed run sees the
same training batches as an uninterrupted one: the data streams are rebuilt from their
starting seeds and fast-forwarded past the steps already trained. Log lines written after the
checkpoint (by a run that was killed) are moved to RUN_DIR/*_after_ckpt.jsonl.
The learning rate warms up, stays flat, and decays linearly over the last
--decay fraction of --steps.
"""
import argparse, json, os, time
import numpy as np, torch
from brain import load
from model import FlyNet, BOS, encode
from run import rewire
import tasks, evaluate

ap = argparse.ArgumentParser()
ap.add_argument("run_dir")
ap.add_argument("--model", default="fly", help="fly (a wiring diagram) or gru (the ordinary control)")
ap.add_argument("--hidden", type=int, default=1000, help="GRU hidden size")
ap.add_argument("--freeze", default="", help="parameters not trained, comma separated, e.g. theta,bias,rho")
ap.add_argument("--wiring", default="fly")
ap.add_argument("--steps", type=int, default=15000)
ap.add_argument("--lr", type=float, default=3e-3)
ap.add_argument("--lr_io", type=float, default=1e-2, help="learning rate of the input embedding and the readout")
ap.add_argument("--lr_r0", type=float, default=3e-2, help="learning rate of the readout bias")
ap.add_argument("--lr_bias", type=float, default=None, help="learning rate of the neurons' biases (default: --lr)")
ap.add_argument("--lr_theta", type=float, default=None, help="learning rate of the log-strengths (default: --lr)")
ap.add_argument("--lr_rho", type=float, default=None, help="learning rate of the leaks' logits (default: --lr)")
ap.add_argument("--leak0", type=float, default=0.5, help="every neuron's starting leak per tick")
ap.add_argument("--bias0", type=float, default=0.0, help="every neuron's starting bias")
ap.add_argument("--leak_min", type=float, default=None,
                help="if set, starting leaks are drawn log-uniformly from [leak_min, leak0] (seeded by --seed)")
ap.add_argument("--eps", type=float, default=1e-8, help="Adam's eps")
ap.add_argument("--warmup", type=int, default=200)
ap.add_argument("--decay", type=float, default=0.2)
ap.add_argument("--B", type=int, default=32)
ap.add_argument("--L", type=int, default=80)
ap.add_argument("--K", type=int, default=3)
ap.add_argument("--gain", type=float, default=2.0)
ap.add_argument("--clip", type=float, default=1.0)
ap.add_argument("--min_syn", type=int, default=5)
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--hours", type=float, default=1e9, help="stop after this much wall-clock time")
ap.add_argument("--stop_at", type=int, default=0, help="pause at this step (the schedule still follows --steps); resume later")
ap.add_argument("--eval_every", type=int, default=500)
ap.add_argument("--tasks_every", type=int, default=1500)
ap.add_argument("--quick", action="store_true", help="no evaluation (for short tuning runs)")
ap.add_argument("--milestones", default="", help="steps at which to keep a checkpoint, comma separated")
args = ap.parse_args()
os.makedirs(args.run_dir, exist_ok=True)
J = lambda name: os.path.join(args.run_dir, name)


def log(name, rec):
    with open(J(name), "a") as f:
        f.write(json.dumps(rec) + "\n")


# ---------------------------------------------------------------- model and data
if args.model == "gru":
    from gru import GRUNet
    net = GRUNet(hidden=args.hidden, B=args.B, seed=args.seed, unigram=tasks.unigram())
    info = {}
else:
    W, nr = load(args.min_syn)
    orn = np.flatnonzero((nr["class"] == "olfactory") & (nr.flow == "afferent"))
    dn = np.flatnonzero(nr.super_class == "descending")
    W = rewire(W, args.wiring, args.seed, inputs=orn)
    net = FlyNet(W, orn, dn, gain=args.gain, B=args.B, K=args.K, seed=args.seed, unigram=tasks.unigram(),
                 leak0=args.leak0, bias0=args.bias0)
    if args.leak_min is not None:
        lo, hi = np.log(args.leak_min), np.log(args.leak0)
        leak = np.exp(np.random.default_rng(args.seed + 777).uniform(lo, hi, net.n))
        net.p["rho"] = torch.from_numpy(np.log(leak / (1 - leak)).astype(np.float32))
    info = {"n": net.n, "nnz": int(W.nnz), "inputs": len(orn), "outputs": len(dn)}
frozen = {k for k in args.freeze.split(",") if k}
assert frozen <= set(net.p), f"unknown parameters in --freeze: {frozen - set(net.p)}"
trained = lambda: [v for k, v in net.p.items() if k not in frozen]
LR_SCALE = {"E": args.lr_io / args.lr, "R": args.lr_io / args.lr, "r0": args.lr_r0 / args.lr}
for _k, _v in (("bias", args.lr_bias), ("theta", args.lr_theta), ("rho", args.lr_rho)):
    if _v is not None:
        LR_SCALE[_k] = _v / args.lr


def groups():
    return [{"params": [v], "name": k, "scale": LR_SCALE.get(k, 1.0) if args.model == "fly" else 1.0}
            for k, v in net.p.items() if k not in frozen]
if args.model == "fly" and frozen >= {"theta", "bias", "rho", "E"}:
    net.readout_only = True
opt = torch.optim.Adam(groups(), lr=args.lr, eps=args.eps)
step, chars_seen, t_used = 0, 0, 0.0
if os.path.exists(J("ckpt.pt")):
    d = net.load(J("ckpt.pt"))
    opt = torch.optim.Adam(groups(), lr=args.lr, eps=args.eps)
    opt.load_state_dict(d["opt"])
    step, chars_seen, t_used = d["step"], d["chars_seen"], d["t_used"]
    print(f"resumed at step {step}", flush=True)
    for name in ("log.jsonl", "eval.jsonl", "samples.jsonl"):     # lines from after the checkpoint
        if os.path.exists(J(name)):
            lines = open(J(name)).readlines()
            keep = [l for l in lines if json.loads(l)["step"] <= step]
            if len(keep) < len(lines):
                with open(J(name.replace(".jsonl", "_after_ckpt.jsonl")), "a") as f:
                    f.writelines(l for l in lines if json.loads(l)["step"] > step)
                open(J(name), "w").writelines(keep)
                print(f"{name}: moved {len(lines) - len(keep)} lines from after step {step} to "
                      f"{name.replace('.jsonl', '_after_ckpt.jsonl')}", flush=True)
else:
    json.dump(vars(args) | info | {"params": {k: int(v.numel()) for k, v in net.p.items()},
                                   "trained_params": sum(int(v.numel()) for v in trained())}, open(J("config.json"), "w"), indent=1)

train_stories = tasks.stories("train")
DOM = {d: i for i, d in enumerate(tasks.DOMAINS)}


class Lane:
    """One of the B parallel streams: its own documents, carried across chunks."""
    def __init__(self, b):
        self.mix = tasks.Mixture(args.seed * 1000 + b, train_stories[b::args.B])
        self.c, self.d = np.zeros(0, np.int64), np.zeros(0, np.int64)

    def take(self, n):
        while len(self.c) < n:
            dom, s = self.mix.next()
            e = np.concatenate([[BOS], encode(s)])
            self.c = np.concatenate([self.c, e])
            self.d = np.concatenate([self.d, np.full(len(e), DOM[dom])])
        out = self.c[:n].copy(), self.d[:n].copy()
        self.c, self.d = self.c[n - 1:], self.d[n - 1:]          # last character starts the next chunk
        return out


lanes = [Lane(b) for b in range(args.B)]
if step:                              # resumed: skip the batches already trained on
    t = time.time()
    for _ in range(step):
        for ln in lanes:
            ln.take(args.L + 1)
    print(f"data streams fast-forwarded {step} steps in {time.time() - t:.0f} s", flush=True)
docs = evaluate.heldout_docs()
milestones = {int(s) for s in args.milestones.split(",") if s}


def lr_at(s):
    w = min(1.0, (s + 1) / args.warmup)
    start = (1 - args.decay) * args.steps
    return args.lr * w * (1.0 if s < start else max(0.1, 1 - 0.9 * (s - start) / (args.decay * args.steps)))


def evaluate_now(full):
    t = time.time()
    if full:
        res, show = evaluate.full(net, docs)
        with open(J("samples.txt"), "a") as f:
            f.write(f"\n==================== step {step}, {chars_seen/1e6:.2f}M characters\n")
            for k in ("math", "logic"):
                f.write("".join(f"{p}{g!r}  (want {a})\n" for p, a, g in show[k][:12]))
            for p, ref, g in show["code"][:4]:
                f.write(f"{p}{g}\n   [reference]\n{ref}\n")
            for s in show["stories"]:
                f.write(s + "\n---\n")
        log("samples.jsonl", {"step": step, "chars": chars_seen, "show": show})
    else:
        res = {"bits": evaluate.bits_per_char(net, docs)}
    rec = {"step": step, "chars": chars_seen, "hours": t_used / 3600, **res, "eval_sec": round(time.time() - t, 1)}
    log("eval.jsonl", rec)
    print("EVAL", json.dumps(rec), flush=True)


def save(path):
    net.save(path, opt=opt.state_dict(), step=step, chars_seen=chars_seen, t_used=t_used, args=vars(args))


# ---------------------------------------------------------------- loop
CKPT_EVERY = 600                      # seconds between saves of ckpt.pt (the resume point after a crash)
t_last_ckpt = time.time()
if step == 0 and not args.quick:
    evaluate_now(full=False)
stop = min(args.steps, args.stop_at or args.steps)
while step < stop and t_used < args.hours * 3600:
    t0 = time.time()
    cs, ds = zip(*(ln.take(args.L + 1) for ln in lanes))
    chars, doms = np.stack(cs, 1), np.stack(ds, 1)
    for g in opt.param_groups:
        g["lr"] = lr_at(step) * g["scale"]
    loss = net.train_step(chars)
    gn = float(torch.sqrt(sum((p.grad.float() ** 2).sum() for p in trained())))
    if gn > args.clip:
        for p in trained():
            p.grad.mul_(args.clip / gn)
    opt.step()
    step += 1
    chars_seen += args.L * args.B
    t_used += time.time() - t0
    if step % 10 == 0 or step == 1:
        per = net.last_losses / np.log(2)
        dom = doms[1:]
        rec = {"step": step, "chars": chars_seen, "hours": round(t_used / 3600, 4), "lr": lr_at(step - 1),
               "bits": float(per.mean()), "grad": gn, "active": float(np.mean(np.asarray(net.state) > 0.01)),
               "sec": round(time.time() - t0, 2)}
        rec |= {d: float(per[dom == i].mean()) for d, i in DOM.items() if (dom == i).any()}
        log("log.jsonl", rec)
        if step % 50 == 0 or step == 1:
            print(json.dumps(rec), flush=True)
    if not np.isfinite(loss):
        raise RuntimeError(f"loss is {loss} at step {step}")
    if not args.quick and (step % args.eval_every == 0 or step == args.steps):
        evaluate_now(full=step % args.tasks_every == 0 or step == args.steps)
    if step in milestones:
        save(J(f"ckpt_{step}.pt"))
    if time.time() - t_last_ckpt > CKPT_EVERY or step == args.steps:
        save(J("ckpt.pt"))
        t_last_ckpt = time.time()
save(J("ckpt.pt"))
if not args.quick and step % args.eval_every != 0 and step != args.steps:
    evaluate_now(full=True)            # stopped by --hours
print("DONE", step, flush=True)
