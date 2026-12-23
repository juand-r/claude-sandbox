"""Train one of the three machines of orrery/machines.py: reader, painter or writer.

  python experiments/train_machine.py --name reader_echo --machine reader --grad echo
  python experiments/train_machine.py --name writer_bp --machine writer --grad autograd

--grad chooses how the gradient is found: "autograd" backpropagates through the flight (in
single precision, PyTorch), "echo" flies the system again from its time-reversed final state
(in double precision, on the C simulator; orrery/flight.py). Evaluations always fly on the C
simulator. Everything else is the same for both: the data and noise
of step s depend only on (--seed, s), so two runs that differ only in --grad see the same
batches, and a resumed run continues exactly. Before step 1 both gradients are computed on
the same CHECK_BATCH examples and their relative difference is logged. (Only a few examples:
backpropagation stores every step of every flight, 7.4 GB for the reader's full batch.)

Tasks:
  reader   MNIST or Fashion-MNIST classification, cross-entropy on the swarms' heights. Split
           and epochs as in train_newtonian.py; the test set is used once, at the end, also
           with a four times smaller time step.
  painter  Class-conditional digit generation by conditional IMLE (Li and Malik 2018), as in
           train_flightgen.py: of m samples for a real image's class, the nearest one is pulled
           towards the image. Evaluated like the other generators (eval_cnn.py).
  writer   Next-character prediction on TinyShakespeare (90/10 split as in train_lm.py). The
           final loss is the average over every validation character with a full window of
           history, as for the n-gram baselines.

Writes results/<name>/{config.json, log.jsonl, model.pt, final.json} and samples.
"""
import argparse
import contextlib
import copy
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from orrery.data import load_shakespeare
from orrery.machines import DigitPainter, DigitReader, TextWriter
from ckpt import save_ckpt, load_ckpt, open_log

RESULTS = ROOT / "results"
CHECK_BATCH = 8              # examples in the comparison of the two gradients before step 1
EVAL_BATCH = 500             # flights per forward pass in evaluations
SAMPLE_PROMPT, SAMPLE_CHARS, SAMPLE_TEMPERATURE = "ROMEO:", 600, 0.8


def get_args(argv=None):
    p = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("--name", required=True)
    p.add_argument("--machine", required=True, choices=list(TASKS))
    p.add_argument("--grad", default="autograd", choices=["autograd", "echo"])
    p.add_argument("--steps", type=int, default=None, help="training steps (default: the task's)")
    p.add_argument("--batch", type=int, default=None, help="batch size (default: the task's)")
    p.add_argument("--lr", type=float, default=0.03, help="positions and velocities")
    p.add_argument("--lr_log", type=float, default=0.01, help="logarithms: masses, noise scales, units")
    p.add_argument("--warmup", type=int, default=100)
    p.add_argument("--clip", type=float, default=1.0)
    p.add_argument("--sim_steps", type=int, default=None, help="leapfrog steps; 0 = no flight (control)")
    p.add_argument("--dt", type=float, default=None)
    p.add_argument("--eps", type=float, default=None)
    p.add_argument("--dataset", default="mnist", choices=["mnist", "fashion"], help="reader, painter")
    p.add_argument("--side", type=int, default=28, help="reader: 28, or 14 for 2x2 average pooling")
    p.add_argument("--moons", type=int, default=None, help="reader, writer: moons per swarm")
    p.add_argument("--stars", type=int, default=None, help="painter")
    p.add_argument("--heavy", type=int, default=None, help="painter: number of heavy bodies")
    p.add_argument("--candidates", type=int, default=16, help="painter: IMLE samples per real image")
    p.add_argument("--n_eval", type=int, default=2000, help="painter: samples in the final evaluation")
    p.add_argument("--window", type=int, default=None, help="writer: characters of history")
    p.add_argument("--K", type=int, default=None, help="writer: bodies per character")
    p.add_argument("--hidden", type=int, default=None, help="writer: bodies independent of the text")
    p.add_argument("--body_mass", type=float, default=None, help="writer: initial mass per body")
    p.add_argument("--eval_every", type=int, default=250)
    p.add_argument("--log_every", type=int, default=25)
    p.add_argument("--ckpt_every", type=int, default=100)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args(argv)
    task = TASKS[args.machine]
    args.steps = task.STEPS if args.steps is None else args.steps
    args.batch = task.BATCH if args.batch is None else args.batch
    return args


def given(args, **names):
    """Constructor arguments for the options that were given; the rest keep the model's defaults."""
    kw = {k: getattr(args, opt) for k, opt in names.items() if getattr(args, opt) is not None}
    return dict(kw, grad=args.grad, seed=args.seed)


def step_generator(args, step):
    """The random numbers of a step depend only on the run's seed and the step."""
    return torch.Generator().manual_seed(1_000_003 * args.seed + step)


@contextlib.contextmanager
def flights_only(machine):
    """Forward flights without gradients, on the C simulator (the echo's forward pass)."""
    grad, machine.grad = machine.grad, "echo"
    with torch.no_grad():
        yield
    machine.grad = grad


class ReaderTask:
    STEPS, BATCH = 1718, 128          # 4 epochs of 55,000 images

    def __init__(self, args):
        from train_newtonian import load
        self.args = args
        self.xtr, self.ytr, self.xva, self.yva, self.xte, self.yte = load(argparse.Namespace(
            dataset=args.dataset, side=args.side, train_subset=0))

    def build(self):
        a = self.args
        return DigitReader(side=a.side, **given(a, moons="moons", n_steps="sim_steps", dt="dt", eps="eps"))

    def loss(self, machine, step):
        per_epoch = len(self.xtr) // self.args.batch
        epoch, k = divmod(step - 1, per_epoch)
        perm = torch.randperm(len(self.xtr), generator=torch.Generator().manual_seed(1000 * self.args.seed + epoch))
        idx = perm[k * self.args.batch:(k + 1) * self.args.batch]
        scores = machine(self.xtr[idx])
        return F.cross_entropy(scores, self.ytr[idx]), {
            "acc": (scores.argmax(-1) == self.ytr[idx]).float().mean().item(),
            "upsilon": machine.log_upsilon.exp().item(), "kappa": machine.log_kappa.exp().item()}

    @staticmethod
    def accuracy(machine, x, y, **flight):
        scores = torch.cat([machine(x[i:i + EVAL_BATCH], **flight) for i in range(0, len(x), EVAL_BATCH)])
        return (scores.argmax(-1) == y).float().mean().item(), F.cross_entropy(scores, y).item()

    def validate(self, machine):
        acc, loss = self.accuracy(machine, self.xva, self.yva)
        return {"val_acc": acc, "val_loss": loss}

    def finish(self, machine, out):
        test_acc, test_loss = self.accuracy(machine, self.xte, self.yte)
        fine, _ = self.accuracy(machine, self.xte, self.yte, n_steps=4 * machine.n_steps, dt=machine.dt / 4)
        return {"test_acc": test_acc, "test_loss": test_loss, "test_acc_dt_over_4": fine}


class PainterTask:
    STEPS, BATCH = 4000, 64

    def __init__(self, args):
        from train_flightgen import N_VAL, load_data
        self.args = args
        x, y, self.xte, self.yte = load_data(args.dataset)
        self.xtr, self.ytr = x[:-N_VAL], y[:-N_VAL]
        self.xva, self.yva = x[-N_VAL:][:EVAL_BATCH], y[-N_VAL:][:EVAL_BATCH]

    def build(self):
        a = self.args
        return DigitPainter(**given(a, stars="stars", heavy="heavy", n_steps="sim_steps", dt="dt", eps="eps"))

    def nearest(self, machine, x, y, xi):
        """xi: (B, m, 2, K, 3). The noise of the sample nearest to each image, and the squared
        distances per pixel of the nearest and of the average sample."""
        B, m = xi.shape[:2]
        rows = torch.arange(B).repeat_interleave(m)
        d = torch.cat([((machine(y[r], n) - x[r]) ** 2).flatten(1).mean(1)
                       for r, n in zip(rows.split(EVAL_BATCH), xi.flatten(0, 1).split(EVAL_BATCH))]).view(B, m)
        best = d.argmin(1)
        return xi[torch.arange(B), best], d.min(1).values.mean().item(), d.mean().item()

    def loss(self, machine, step):
        a, g = self.args, step_generator(self.args, step)
        idx = torch.randint(0, len(self.xtr), (a.batch,), generator=g)
        x, y = self.xtr[idx], self.ytr[idx]
        xi = machine.draw_noise(a.batch * a.candidates, g).unflatten(0, (a.batch, a.candidates))
        with flights_only(machine):
            xi, best, average = self.nearest(machine, x, y, xi)
        loss = F.mse_loss(machine(y, xi), x)
        assert math.isclose(loss.item(), best, rel_tol=1e-3), (loss.item(), best)
        return loss, {"average_sample_mse": average}

    def validate(self, machine):
        g = torch.Generator().manual_seed(12345)
        n, m = len(self.xva), self.args.candidates
        _, best, average = self.nearest(machine, self.xva, self.yva, machine.draw_noise(n * m, g).unflatten(0, (n, m)))
        return {"val_nearest_mse": best, "val_average_mse": average}

    def finish(self, machine, out):
        from train_flightgen import evaluate
        metrics, grid = evaluate(machine, self.xte, self.yte, self.args.n_eval, self.args.dataset)
        np.save(out / "samples_grid.npy", grid)
        return metrics


class WriterTask:
    STEPS, BATCH = 4000, 256
    N_MONITOR = 4000                  # validation positions used while training

    def __init__(self, args):
        self.args = args
        text = load_shakespeare()
        self.chars = sorted(set(text))
        data = torch.tensor([self.chars.index(c) for c in text])
        cut = int(0.9 * len(data))
        self.train, self.val = data[:cut], data[cut:]

    def build(self):
        a = self.args
        m = TextWriter(len(self.chars), **given(a, window="window", K="K", hidden="hidden", moons="moons",
                                                n_steps="sim_steps", dt="dt", eps="eps", body_mass="body_mass"))
        self.window = m.window
        return m

    def windows(self, data, ends):
        """Histories of the characters at positions ends, and those characters."""
        offsets = torch.arange(-self.window, 0)
        return data[ends[:, None] + offsets], data[ends]

    def loss(self, machine, step):
        ends = torch.randint(self.window, len(self.train), (self.args.batch,), generator=step_generator(self.args, step))
        x, y = self.windows(self.train, ends)
        return F.cross_entropy(machine(x), y), {"kappa": machine.log_kappa.exp().item()}

    def average_loss(self, machine, ends, **flight):
        total = 0.0
        for e in ends.split(EVAL_BATCH):
            x, y = self.windows(self.val, e)
            total += F.cross_entropy(machine(x, **flight), y, reduction="sum").item()
        return total / len(ends)

    def validate(self, machine):
        g = torch.Generator().manual_seed(12345)
        ends = torch.randint(self.window, len(self.val), (self.N_MONITOR,), generator=g)
        return {"val_loss_monitor": self.average_loss(machine, ends)}

    def finish(self, machine, out):
        every = torch.arange(self.window, len(self.val))
        prompt = torch.tensor([[self.chars.index(c) for c in SAMPLE_PROMPT]])
        ids = machine.generate(prompt, SAMPLE_CHARS, pad=self.chars.index("\n"), temperature=SAMPLE_TEMPERATURE,
                               generator=torch.Generator().manual_seed(0))
        (out / "sample.txt").write_text("".join(self.chars[i] for i in ids[0].tolist()))
        subset = every[::10]
        return {"val_loss": self.average_loss(machine, every), "val_predictions": len(every),
                "val_loss_tenth": self.average_loss(machine, subset),
                "val_loss_tenth_dt_over_4": self.average_loss(machine, subset, n_steps=4 * machine.n_steps,
                                                              dt=machine.dt / 4)}


TASKS = {"reader": ReaderTask, "painter": PainterTask, "writer": WriterTask}


def gradient_agreement(machine, task):
    """Relative difference between the echo's and backpropagation's gradient on a small batch."""
    task = copy.copy(task)
    task.args = argparse.Namespace(**{**vars(task.args), "batch": CHECK_BATCH})
    grads, chosen = {}, machine.grad
    for how in ("autograd", "echo"):
        machine.grad = how
        machine.zero_grad(set_to_none=True)
        task.loss(machine, 1)[0].backward()
        grads[how] = torch.cat([p.grad.flatten().double() for p in machine.parameters() if p.grad is not None])
    machine.grad = chosen
    machine.zero_grad(set_to_none=True)
    a, e = grads["autograd"], grads["echo"]
    return ((a - e).norm() / a.norm()).item()


def main(argv=None):
    args = get_args(argv)
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    out = RESULTS / args.name
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps(vars(args), indent=2))
    task = TASKS[args.machine](args)
    machine = task.build()
    logs = [p for n, p in machine.named_parameters() if n.startswith("log_")]
    launch = [p for n, p in machine.named_parameters() if not n.startswith("log_")]
    groups = [{"params": launch, "lr": args.lr, "peak": args.lr}, {"params": logs, "lr": args.lr_log, "peak": args.lr_log}]
    opt = torch.optim.Adam(groups)
    n_params = sum(p.numel() for p in machine.parameters())
    start, extra = load_ckpt(out / "ckpt.pt", {"machine": machine}, opt)
    log = open_log(out / "log.jsonl", start)
    t0 = time.time() - extra.get("elapsed", 0.0)
    agreement = extra.get("agreement")
    if agreement is None and machine.n_steps > 0:
        agreement = gradient_agreement(machine, task)
    print(f"{args.machine}: {n_params} trained numbers; echo vs backpropagation before step 1: {agreement}", flush=True)
    ema = extra.get("ema")
    for step in range(start + 1, args.steps + 1):
        scale = min(1.0, step / args.warmup) * 0.5 * (1 + math.cos(math.pi * (step - 1) / args.steps))
        for group in opt.param_groups:
            group["lr"] = group["peak"] * scale
        loss, info = task.loss(machine, step)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        gnorm = torch.nn.utils.clip_grad_norm_(machine.parameters(), args.clip).item()
        opt.step()
        if not math.isfinite(gnorm):
            raise FloatingPointError(f"non-finite gradient at step {step}")
        ema = loss.item() if ema is None else 0.98 * ema + 0.02 * loss.item()
        if step % args.log_every == 0 or step % args.eval_every == 0 or step == args.steps:
            rec = {"step": step, "loss": loss.item(), "loss_ema": ema, "gnorm": gnorm, **info, "time": time.time() - t0}
            if step % args.eval_every == 0 or step == args.steps:
                with flights_only(machine):
                    rec.update(task.validate(machine))
                torch.save(machine.state_dict(), out / "model.pt")
            log.write(json.dumps(rec) + "\n")
            log.flush()
            print(json.dumps(rec), flush=True)
        if step % args.ckpt_every == 0:
            save_ckpt(out / "ckpt.pt", step, {"machine": machine}, opt,
                      {"elapsed": time.time() - t0, "ema": ema, "agreement": agreement})
    train_time = time.time() - t0
    torch.save(machine.state_dict(), out / "model.pt")
    with flights_only(machine):
        final = {"name": args.name, "machine": args.machine, "grad": args.grad, "params": n_params,
                 "echo_vs_autograd_before_step_1": agreement, "train_time_s": train_time,
                 **task.validate(machine), **task.finish(machine, out)}
    (out / "final.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final, indent=2), flush=True)


if __name__ == "__main__":
    main()
