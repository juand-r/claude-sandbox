"""Train one of the three machines of orrery/machines.py: reader, painter or writer.

  python experiments/train_machine.py --name reader_echo --machine reader --grad echo
  python experiments/train_machine.py --name writer_bp --machine writer --grad autograd

--grad chooses how the gradient is found: "autograd" backpropagates through the flight (in
single precision, PyTorch), "echo" flies the system again from its time-reversed final state
(on the C simulator, in the precision chosen by --precision; orrery/flight.py). Evaluations
fly on the C simulator: validation in the precision of --precision, the final evaluation in
double precision. Everything else is the same for both: the data and noise
of step s depend only on (--seed, s), so two runs that differ only in --grad see the same
batches, and a resumed run continues exactly (the checkpoint keeps the run's options, and a
run started again under the same name with other options is refused). The noise of the
painter's evaluations uses seeds that training never uses. Before step 1 both gradients are
computed on the same CHECK_BATCH examples and their relative difference is logged. (Only a few
examples: backpropagation stores every step of every flight, 7.4 GB for the reader's full
batch.) With --grad echo and --echoes 2 every log record also holds the largest arrival ratio
of the echoes since the previous record (orrery/flight.py, echo_check()).

Protocol: model.pt and all final numbers are those of the last training step; the validation
data are only monitored while training (nothing is chosen by them during a run). Choices
between settings are made on validation data: pilot runs use --no_final, and only the chosen
runs see the test set, in the final evaluation.

Tasks:
  reader   MNIST or Fashion-MNIST classification, cross-entropy on the swarms' heights. Split
           and epochs as in train_newtonian.py; the test set is used once, at the end, also
           with a four times smaller time step.
  painter  Class-conditional digit generation by conditional IMLE (implicit maximum likelihood
           estimation: Li and Malik 2018, arXiv 1809.09087; the conditional form used here: Li,
           Zhang and Malik, ICCV 2019, arXiv 1811.12373), as in train_flightgen.py: of m samples
           for a real image's class, the nearest one is pulled towards the image. Evaluated like
           the other generators (eval_cnn.py).
  writer   Next-character prediction on TinyShakespeare (90/10 split as in train_lm.py). The
           final loss is the average over every validation character with a full window of
           history, as for the n-gram baselines.

Writes results/<name>/{config.json, log.jsonl, model.pt, final.json} and samples; config.json
also holds the physics the machine was built with ("machine_settings").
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
from orrery import flight
from orrery.data import load_shakespeare
from orrery.machines import DigitPainter, DigitReader, TextWriter
from ckpt import save_ckpt, load_ckpt, open_log

RESULTS = ROOT / "results"
STEP_TOLERANCE = 0.02        # nats or accuracy: a larger change at a 4x finer step is reported loudly
CHECK_BATCH = 8              # examples in the comparison of the two gradients before step 1
EVAL_BATCH = 500             # flights per forward pass in evaluations
PRECISION = {"single": torch.float32, "double": torch.float64}
SAMPLE_PROMPT, SAMPLE_CHARS, SAMPLE_TEMPERATURE = "ROMEO:", 600, 0.8


def get_args(argv=None):
    p = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument("--name", required=True)
    p.add_argument("--machine", required=True, choices=list(TASKS))
    p.add_argument("--grad", default="autograd", choices=["autograd", "echo"])
    p.add_argument("--echoes", type=int, default=2, choices=[1, 2], help="flights per echo")
    p.add_argument("--precision", default="single", choices=list(PRECISION), help="of the echo's flights in training")
    p.add_argument("--steps", type=int, default=None, help="training steps (default: the task's)")
    p.add_argument("--batch", type=int, default=None, help="batch size (default: the task's)")
    p.add_argument("--optimizer", default="adam", choices=["adam", "plain"],
                   help="plain: gradient descent, every launch number moves by -lr times its gradient")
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
    p.add_argument("--objective", default="launches", choices=["launches", "nearest"], help="painter: see PainterTask")
    p.add_argument("--candidates", type=int, default=16, help="painter: random launches per real digit")
    p.add_argument("--moves", type=int, default=1, help="painter: corrections of a guessed launch per visit")
    p.add_argument("--n_eval", type=int, default=2000, help="painter: samples in the final evaluation")
    p.add_argument("--window", type=int, default=None, help="writer: characters of history")
    p.add_argument("--K", type=int, default=None, help="writer: bodies per character")
    p.add_argument("--hidden", type=int, default=None, help="writer: bodies independent of the text")
    p.add_argument("--body_mass", type=float, default=None, help="writer: initial mass per body")
    p.add_argument("--moon_mass", type=float, default=None, help="writer: mass per moon")
    p.add_argument("--own_shapes", type=int, default=None, help="writer: newest characters with their own table")
    p.add_argument("--shape_spread", type=float, default=None, help="writer: initial size of a constellation")
    p.add_argument("--slot_radius", type=float, default=None, help="writer: initial distance of the newest character")
    p.add_argument("--eval_every", type=int, default=250)
    p.add_argument("--no_final", action="store_true", help="pilots: stop after training, without the final evaluation")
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


def epoch_batch(args, n, step):
    """Indices of the training examples of a step: a new random order in every epoch."""
    per_epoch = n // args.batch
    epoch, k = divmod(step - 1, per_epoch)
    perm = torch.randperm(n, generator=torch.Generator().manual_seed(1000 * args.seed + epoch))
    return perm[k * args.batch:(k + 1) * args.batch]


@contextlib.contextmanager
def gradients_by(machine, how):
    """machine.grad = how inside the block; the previous value comes back afterwards, also after
    an error."""
    before, machine.grad = machine.grad, how
    try:
        yield
    finally:
        machine.grad = before


@contextlib.contextmanager
def flights_only(machine):
    """Forward flights without gradients, on the C simulator (the echo's forward pass)."""
    with gradients_by(machine, "echo"), torch.no_grad():
        yield


def finite(what, x):
    """x (a tensor, an array or a number), after checking that every entry is finite."""
    if not bool(torch.isfinite(torch.as_tensor(x)).all()):
        raise FloatingPointError(f"{what} is not finite")
    return x


def finer(machine, k=4):
    """Flight settings with a k times smaller time step and the same duration. A machine computes
    by its motion, and not by the errors of the integrator, only if its answers survive this."""
    return {"n_steps": k * machine.n_steps, "dt": machine.dt / k}


class Task:
    """What the training loop needs from a task: data, build(), sizes(), loss(), validate(), finish()."""
    state = {}                        # tensors of the task that a checkpoint must keep

    def after_step(self, step):
        pass


class ReaderTask(Task):
    STEPS, BATCH = 1718, 128          # 4 epochs of 55,000 images

    def __init__(self, args):
        from train_newtonian import load
        self.args = args
        self.xtr, self.ytr, self.xva, self.yva, self.xte, self.yte = load(argparse.Namespace(
            dataset=args.dataset, side=args.side, train_subset=0))

    def build(self):
        a = self.args
        return DigitReader(side=a.side, **given(a, moons="moons", n_steps="sim_steps", dt="dt", eps="eps"))

    @staticmethod
    def sizes(machine):
        return {"side": machine.side, "n_classes": machine.n_classes, "moons": len(machine.q0) // machine.n_classes}

    def loss(self, machine, step):
        idx = epoch_batch(self.args, len(self.xtr), step)
        scores = machine(self.xtr[idx])
        return F.cross_entropy(scores, self.ytr[idx]), {
            "acc": (scores.argmax(-1) == self.ytr[idx]).float().mean().item(),
            "upsilon": machine.log_upsilon.exp().item(), "kappa": machine.log_kappa.exp().item()}

    @staticmethod
    def accuracy(machine, x, y, **flight):
        scores = torch.cat([machine(x[i:i + EVAL_BATCH], **flight) for i in range(0, len(x), EVAL_BATCH)])
        finite("a score of the reader", scores)
        loss = finite("the reader's loss", F.cross_entropy(scores, y).item())
        return (scores.argmax(-1) == y).float().mean().item(), loss

    def validate(self, machine):
        acc, loss = self.accuracy(machine, self.xva, self.yva)
        return {"val_acc": acc, "val_loss": loss}

    def finish(self, machine, out):
        test_acc, test_loss = self.accuracy(machine, self.xte, self.yte)
        fine, _ = self.accuracy(machine, self.xte, self.yte, **finer(machine))
        return {"test_acc": test_acc, "test_loss": test_loss, "test_acc_dt_over_4": fine}


class PainterTask(Task):
    """Two ways to train, both with the squared error between a photograph and a real digit.

    nearest    for each real digit draw some random launches and pull the nearest photograph
               towards it (conditional IMLE).
    launches   every real digit keeps its own guess of the launch that would draw it, at first
               the nearest of some random launches. Flying a guess and its echo gives the
               gradient of the error with respect to the guess and to the trained numbers. The
               guess moves by --moves steps of Langevin dynamics on its posterior (prior:
               standard normal; error per pixel: normal with the running mean squared error as
               variance), so it becomes a sample of the launches that explain the digit; the
               trained numbers move once (alternating back-propagation). New digits are
               launched from normal distributions fitted to the guesses of each class.
    """
    STEPS, BATCH = 4000, 64
    LANGEVIN_STEP = 0.5            # in units of the inverse curvature of the posterior
    MEMORY = 0.98                  # running averages (error variance, curvature)
    N_VAL_SAMPLES = 1000

    def __init__(self, args):
        from eval_cnn import eval_cnn_path
        from train_flightgen import N_VAL, load_data
        cnn = eval_cnn_path(args.dataset)
        if not cnn.exists():           # needed by validate() and finish(): fail before training
            raise FileNotFoundError(f"the painter is evaluated with the CNN {cnn}, which does not exist; "
                                    f"train it with: python experiments/eval_cnn.py --dataset {args.dataset}")
        self.args = args
        x, y, self.xte, self.yte = load_data(args.dataset)
        self.xtr, self.ytr = x[:-N_VAL], y[:-N_VAL]
        self.xva, self.yva = x[-N_VAL:], y[-N_VAL:]
        self.state = {}

    def build(self):
        a = self.args
        machine = DigitPainter(**given(a, stars="stars", heavy="heavy", n_steps="sim_steps", dt="dt", eps="eps"))
        if a.objective == "launches":
            # the running averages start high, so the first moves are small
            self.state = {"guesses": torch.zeros(len(self.xtr), *machine.noise_shape),
                          "curvature": torch.full(machine.noise_shape, 1000.0), "error": torch.tensor(1.0)}
        return machine

    @staticmethod
    def sizes(machine):
        return {"stars": machine.stars, "heavy": machine.heavy, "n_classes": len(machine.Q)}

    def nearest(self, machine, x, y, xi):
        """xi: (B, m, 2, K, 3). The noise of the sample nearest to each image, and the squared
        distances per pixel of the nearest and of the average sample."""
        B, m = xi.shape[:2]
        rows = torch.arange(B).repeat_interleave(m)
        d = []
        for r, n in zip(rows.split(EVAL_BATCH), xi.flatten(0, 1).split(EVAL_BATCH)):
            photographs = finite("a photograph of the painter", machine(y[r], n))
            d.append(((photographs - x[r]) ** 2).flatten(1).mean(1))
        d = torch.cat(d).view(B, m)
        best = d.argmin(1)
        return xi[torch.arange(B), best], d.min(1).values.mean().item(), d.mean().item()

    def loss(self, machine, step):
        a, g = self.args, step_generator(self.args, step)
        idx = epoch_batch(a, len(self.xtr), step)
        x, y = self.xtr[idx], self.ytr[idx]
        first_visit = step <= len(self.xtr) // a.batch
        if a.objective == "nearest" or first_visit:
            xi = machine.draw_noise(a.batch * a.candidates, g).unflatten(0, (a.batch, a.candidates))
            with flights_only(machine):
                xi, best, average = self.nearest(machine, x, y, xi)
        if a.objective == "nearest":
            loss = F.mse_loss(machine(y, xi), x)
            assert math.isclose(loss.item(), best, rel_tol=1e-3), (loss.item(), best)
            return loss, {"average_sample_mse": average}
        if not first_visit:
            xi = self.state["guesses"][idx]
        for _ in range(a.moves - 1):
            xi.requires_grad_()
            mse = F.mse_loss(machine(y, xi), x)
            xi = self.move(xi, torch.autograd.grad(mse, xi)[0], mse, g)
        xi.requires_grad_()
        loss = F.mse_loss(machine(y, xi), x)
        self.flown = idx, xi, loss, g
        return loss, {"guess_rms": xi.detach().square().mean().sqrt().item()}

    @torch.no_grad()
    def move(self, xi, gradient, mse, g):
        """One Langevin step of the guesses xi, given the gradient of mse with respect to them."""
        s = self.state
        s["error"].lerp_(mse, 1 - self.MEMORY)
        # U = |photograph - digit|^2 / (2 error) + |xi|^2 / 2; mse averages over batch and pixels
        slope = gradient * (len(xi) * self.xtr[0].numel() / (2 * s["error"])) + xi
        s["curvature"].lerp_(slope.square().mean(0), 1 - self.MEMORY)
        h = self.LANGEVIN_STEP / s["curvature"].clamp_min(1.0)
        return xi - 0.5 * h * slope + h.sqrt() * torch.randn(xi.shape, generator=g)

    def after_step(self, step):
        if self.args.objective == "launches":
            idx, xi, loss, g = self.flown
            self.state["guesses"][idx] = self.move(xi, xi.grad, loss, g)

    def fit_launches(self, machine):
        if self.args.objective == "launches":
            machine.set_launch_distribution(self.ytr, self.state["guesses"])

    def validate(self, machine):
        """Against the 5,000 held-out training digits: distance to the nearest of `candidates`
        samples (first 500 digits), and the measures of the final evaluation. The noise seeds of
        validate() and finish() are offset by train_flightgen.EVAL_SEED, so that they are never
        those of a training step (step_generator)."""
        from train_flightgen import EVAL_SEED, evaluate
        self.fit_launches(machine)
        x, y, m = self.xva[:EVAL_BATCH], self.yva[:EVAL_BATCH], self.args.candidates
        xi = machine.draw_launch(y.repeat_interleave(m), torch.Generator().manual_seed(EVAL_SEED + 12345))
        _, best, average = self.nearest(machine, x, y, xi.unflatten(0, (len(x), m)))
        metrics, _ = evaluate(machine, self.xva, self.yva, self.N_VAL_SAMPLES, self.args.dataset)
        return {"val_nearest_mse": best, "val_average_mse": average,
                **{f"val_{k}": metrics[k] for k in ("cond_class_acc", "cnn_fd", "cnn_fd_real_floor")}}

    def finish(self, machine, out):
        from train_flightgen import EVAL_SEED, evaluate
        metrics, grid = evaluate(machine, self.xte, self.yte, self.args.n_eval, self.args.dataset)
        finite("the painter's grid of samples", grid)
        for k, value in metrics.items():
            finite(f"{k} of the painter's samples", value)
        np.save(out / "samples_grid.npy", grid)
        # the same launches photographed after a flight with a 4x finer time step
        y = torch.arange(EVAL_BATCH) % len(machine.Q)
        xi = machine.draw_launch(y, torch.Generator().manual_seed(EVAL_SEED + 54321))
        coarse = finite("a photograph of the painter", machine(y, xi))
        fine = finite("a photograph of the painter at a 4x finer step", machine(y, xi, **finer(machine)))
        metrics["rms_pixel_change_dt_over_4"] = (coarse - fine).square().mean().sqrt().item()
        metrics["rms_pixel_contrast"] = coarse.std().item()
        return metrics


class WriterTask(Task):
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
                                                n_steps="sim_steps", dt="dt", eps="eps", body_mass="body_mass",
                                                moon_mass="moon_mass", own_shapes="own_shapes",
                                                shape_spread="shape_spread", slot_radius="slot_radius"))
        self.window = m.window
        return m

    @staticmethod
    def sizes(machine):
        return {"vocab": machine.vocab, "window": machine.window, "K": machine.K, "hidden": machine.hidden,
                "moons": len(machine.O) // machine.vocab, "own_shapes": machine.own, "first_moon": machine.first_moon}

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
            scores = finite("a score of the writer", machine(x, **flight))
            total += F.cross_entropy(scores, y, reduction="sum").item()
        return finite("the writer's loss", total / len(ends))

    def validate(self, machine):
        g = torch.Generator().manual_seed(12345)
        ends = torch.randint(self.window, len(self.val), (self.N_MONITOR,), generator=g)
        coarse, fine = self.average_loss(machine, ends), self.average_loss(machine, ends, **finer(machine))
        if abs(fine - coarse) > STEP_TOLERANCE:
            print(f"STEP WARNING: validation loss {coarse:.4f} at the training step, {fine:.4f} at a 4x finer step",
                  flush=True)
        return {"val_loss_monitor": coarse, "val_loss_monitor_fine": fine}

    def finish(self, machine, out):
        every = torch.arange(self.window, len(self.val))
        prompt = torch.tensor([[self.chars.index(c) for c in SAMPLE_PROMPT]])
        ids = machine.generate(prompt, SAMPLE_CHARS, pad=self.chars.index("\n"), temperature=SAMPLE_TEMPERATURE,
                               generator=torch.Generator().manual_seed(0))
        (out / "sample.txt").write_text("".join(self.chars[i] for i in ids[0].tolist()))
        return {"val_loss": self.average_loss(machine, every), "val_predictions": len(every),
                "val_loss_dt_over_4": self.average_loss(machine, every, **finer(machine))}


TASKS = {"reader": ReaderTask, "painter": PainterTask, "writer": WriterTask}


def gradient_agreement(machine, task):
    """Relative difference between the echo's and backpropagation's gradient on a small batch:
    "all" for the whole gradient vector, "worst" for the parameter tensor with the largest
    relative difference, named by "worst_name". The worst tensor matters because "all" can hide
    the flight's error: in the painter about 98% of the squared gradient norm belongs to three
    camera numbers that both modes compute with the same PyTorch code."""
    task = copy.copy(task)
    task.args = argparse.Namespace(**{**vars(task.args), "batch": CHECK_BATCH})
    grads = {}
    for how in ("autograd", "echo"):
        with gradients_by(machine, how):
            machine.zero_grad(set_to_none=True)
            task.loss(machine, 1)[0].backward()
            grads[how] = {n: p.grad.flatten().double() for n, p in machine.named_parameters() if p.grad is not None}
    machine.zero_grad(set_to_none=True)
    a, e = grads["autograd"], grads["echo"]
    if a.keys() != e.keys():
        raise RuntimeError(f"the two modes give gradients for different parameters: {sorted(a.keys() ^ e.keys())}")
    whole = lambda g: torch.cat(list(g.values()))
    differences = {}
    for name in a:
        d = (a[name] - e[name]).norm()
        differences[name] = (d / a[name].norm()).item() if d > 0 else 0.0
    worst = max(differences, key=differences.get)
    return {"all": ((whole(a) - whole(e)).norm() / whole(a).norm()).item(),
            "worst": differences[worst], "worst_name": worst}


def options_of(args):
    """The options that define a run: all but --threads. Saved in every checkpoint."""
    return {k: v for k, v in vars(args).items() if k != "threads"}


def check_resume(path, args):
    """If the run already has a checkpoint, raise unless it was written with the same options."""
    if not path.exists():
        return
    saved = torch.load(path, weights_only=False)["extra"].get("options")
    if saved is None:
        raise ValueError(f"{path} holds no options (an older version of this script wrote it), so resuming it "
                         "cannot be checked: choose a new --name")
    now = options_of(args)
    changed = {k: (saved.get(k), now.get(k)) for k in sorted(saved.keys() | now.keys()) if saved.get(k) != now.get(k)}
    if changed:
        raise ValueError(f"{path} belongs to a run with other options, (saved, now): {changed}; "
                         "resume with the saved options, or choose a new --name")


def machine_settings(machine, task):
    """The physics the machine was built with, and its sizes."""
    return {"eps": machine.eps, "dt": machine.dt, "n_steps": machine.n_steps, "echoes": machine.echoes,
            "precision": str(machine.precision), "engine": machine.engine, **task.sizes(machine)}


def main(argv=None):
    args = get_args(argv)
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    out = RESULTS / args.name
    out.mkdir(parents=True, exist_ok=True)
    check_resume(out / "ckpt.pt", args)
    task = TASKS[args.machine](args)
    machine = task.build()
    machine.echoes, machine.precision = args.echoes, PRECISION[args.precision]
    config = {**vars(args), "machine_settings": machine_settings(machine, task)}
    (out / "config.json").write_text(json.dumps(config, indent=2))
    logs = [p for n, p in machine.named_parameters() if n.startswith("log_")]
    launch = [p for n, p in machine.named_parameters() if not n.startswith("log_")]
    groups = [{"params": launch, "lr": args.lr, "peak": args.lr}, {"params": logs, "lr": args.lr_log, "peak": args.lr_log}]
    opt = torch.optim.Adam(groups) if args.optimizer == "adam" else torch.optim.SGD(groups)
    n_params = sum(p.numel() for p in machine.parameters())
    start, extra = load_ckpt(out / "ckpt.pt", {"machine": machine}, opt)
    task.state = extra.get("task", task.state)
    log = open_log(out / "log.jsonl", start)
    t0 = time.time() - extra.get("elapsed", 0.0)
    agreement = extra.get("agreement")
    if agreement is None and machine.n_steps > 0:
        agreement = gradient_agreement(machine, task)
    print(f"{args.machine}: {n_params} trained numbers; echo vs backpropagation before step 1: {agreement}", flush=True)
    ema = extra.get("ema")
    watch_echo = args.grad == "echo" and args.echoes == 2
    flight.reset_echo_check()                                  # the check covers training steps only
    for step in range(start + 1, args.steps + 1):
        scale = min(1.0, step / max(1, args.warmup)) * 0.5 * (1 + math.cos(math.pi * (step - 1) / args.steps))
        for group in opt.param_groups:
            group["lr"] = group["peak"] * scale
        loss, info = task.loss(machine, step)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        gnorm = torch.nn.utils.clip_grad_norm_(machine.parameters(), args.clip).item()
        opt.step()
        task.after_step(step)
        if not math.isfinite(gnorm):
            raise FloatingPointError(f"non-finite gradient at step {step}")
        ema = loss.item() if ema is None else 0.98 * ema + 0.02 * loss.item()
        if step % args.log_every == 0 or step % args.eval_every == 0 or step == args.steps:
            rec = {"step": step, "loss": loss.item(), "loss_ema": ema, "gnorm": gnorm, **info, "time": time.time() - t0}
            if watch_echo:
                rec["echo_check"] = flight.echo_check()
                flight.reset_echo_check()
                if not rec["echo_check"] <= flight.ECHO_CHECK_LIMIT:
                    print(f"ECHO WARNING: step {step}: echo arrival ratio {rec['echo_check']:.2e} above "
                          f"{flight.ECHO_CHECK_LIMIT:g}, gradients may be wrong by more than 1e-3", flush=True)
            if step % args.eval_every == 0 or step == args.steps:
                with flights_only(machine):
                    rec.update(task.validate(machine))
                torch.save(machine.state_dict(), out / "model.pt")
            log.write(json.dumps(rec) + "\n")
            log.flush()
            print(json.dumps(rec), flush=True)
        if step % args.ckpt_every == 0:
            save_ckpt(out / "ckpt.pt", step, {"machine": machine}, opt,
                      {"elapsed": time.time() - t0, "ema": ema, "agreement": agreement, "task": task.state,
                       "options": options_of(args)})
    train_time = time.time() - t0
    torch.save(machine.state_dict(), out / "model.pt")
    if args.no_final:
        return
    agreement_after = gradient_agreement(machine, task) if machine.n_steps > 0 else None
    machine.precision = torch.float64
    with flights_only(machine):
        final = {"name": args.name, "machine": args.machine, "grad": args.grad, "params": n_params,
                 "echo_vs_autograd_before_step_1": agreement, "echo_vs_autograd_after_training": agreement_after,
                 "train_time_s": train_time,
                 **task.validate(machine), **task.finish(machine, out)}
    (out / "final.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final, indent=2), flush=True)


if __name__ == "__main__":
    main()
