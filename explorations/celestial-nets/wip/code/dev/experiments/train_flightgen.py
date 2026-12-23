"""Train the single-flight generator (orrery/flight_gen.py) by conditional IMLE.

Conditional implicit maximum likelihood estimation (IMLE: Li and Malik 2018, arXiv 1809.09087;
the conditional form: Li, Zhang and Malik, ICCV 2019, arXiv 1811.12373): for each real
training image x with label y, draw m noise samples for class y, generate the m candidates
(one flight each) without gradients, pick the candidate nearest to x in pixel L2, regenerate
it from the same noise with gradients and minimise its squared distance to x (averaged over
pixels and the batch, i.e. the MSE). Every training image thereby pulls the nearest of the
generator's samples towards itself, so no real digit is left without a sample near it.
The candidates are ranked with model.forward_fast (the same photograph evaluated in separable
form, about 14 times faster, equal up to float rounding); the gradient pass uses the model's
own forward(), and a check asserts that it reproduces the selected candidate.

Optimisation: Adam with two parameter groups (launch positions and velocities in pixel units;
log-scale parameters: masses, noise scales, camera), linear warm-up then cosine decay (the
schedule of train_flow.py), gradient-norm clipping.

Data: images in [-1, 1] as in train_flow.py. The last N_VAL = 5,000 training images are held
out (note: train_flow.py itself trains on all 60,000). They are used only for monitoring: the
nearest-candidate MSE of the first --n_val of them, with fixed noise (val_nn_mse).

Evaluation at the end: the protocol of experiments/eval_flow.py (evaluate() below, built from
eval_cnn's functions and eval_flow's constants). The evaluation CNN is loaded only there,
after training; it plays no part in training. Saves config.json, log.jsonl (with ckpt.pt for
resuming), model.pt, samples_grid.npy and final.json in results/<name>/.

Examples:
  python experiments/train_flightgen.py --name flightgen_mnist
  python experiments/train_flightgen.py --name flightgen_mnist_T0 --sim_steps 0   # no-flight control
"""
import argparse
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
from orrery.flight_gen import FlightGenerator
from train_flow import load_data
from eval_flow import SAMPLE_BATCH, CNN_BATCH, GRID_SEED
from eval_cnn import load_eval_cnn, cnn_features, frechet_distance, balanced_split
from ckpt import save_ckpt, load_ckpt, open_log

RESULTS = ROOT / "results"
N_VAL = 5000              # last training images held out (monitoring only)
VAL_NOISE_SEED = 12345    # fixed noise for the validation nearest-candidate MSE
CANDIDATE_CHUNK = 256     # flights per no-grad forward pass (fastest of 128-2048 on 1 thread)
SELECTION_REL_TOL = 1e-3  # selected candidate (separable photograph) vs its regeneration (photograph)
N_CLASSES = 10
# Noise seeds of the evaluation: EVAL_SEED + i, so that it never reuses noise that training saw.
# Training seeds stay far below 2**40: main() below seeds the global generator with --seed, and
# train_machine.py (whose painter is evaluated here too) seeds step s with 1_000_003 * seed + s,
# below 2**40 for seeds and steps below a million.
EVAL_SEED = 2 ** 40


def get_args(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--dataset", default="mnist", choices=["mnist", "fashion"])
    p.add_argument("--stars", type=int, default=128, help="number of stars (massless)")
    p.add_argument("--bodies", type=int, default=8, help="number of heavy bodies")
    p.add_argument("--sim_steps", type=int, default=30, help="leapfrog steps; 0 = no-flight control")
    p.add_argument("--sim_dt", type=float, default=0.1, help="leapfrog step size")
    p.add_argument("--eps", type=float, default=1.0, help="Plummer softening length")
    p.add_argument("--m", type=int, default=16, help="IMLE candidates per training image")
    p.add_argument("--steps", type=int, default=4000)
    p.add_argument("--batch", type=int, default=64)
    p.add_argument("--lr_phys", type=float, default=0.03, help="launch positions and velocities")
    p.add_argument("--lr_log", type=float, default=0.01, help="log masses, log noise scales, camera")
    p.add_argument("--warmup", type=int, default=200)
    p.add_argument("--clip", type=float, default=1.0, help="gradient-norm clipping threshold")
    p.add_argument("--n_val", type=int, default=500, help="held-out images for val_nn_mse")
    p.add_argument("--val_every", type=int, default=500)
    p.add_argument("--log_every", type=int, default=50)
    p.add_argument("--n_eval", type=int, default=2000)
    p.add_argument("--threads", type=int, default=1)
    p.add_argument("--ckpt_every", type=int, default=250)
    p.add_argument("--seed", type=int, default=0)
    return p.parse_args(argv)


def build_model(args):
    return FlightGenerator(side=28, n_stars=args.stars, n_bodies=args.bodies, n_steps=args.sim_steps,
                           dt=args.sim_dt, eps=args.eps, n_classes=N_CLASSES, seed=args.seed)


def param_groups(model, args):
    """Launch conditions (pixel units) and log-scale parameters get separate learning rates,
    as in train_flow.py's newtonian architecture."""
    phys = [model.Q, model.V, model.A, model.W]
    logs = [p for n, p in model.named_parameters() if n.startswith("log_")]
    assert len(phys) + len(logs) == len(list(model.parameters())), "a parameter is in no group"
    groups = [{"params": phys, "lr": args.lr_phys}, {"params": logs, "lr": args.lr_log}]
    for g in groups:
        g["base_lr"] = g["lr"]
    return groups


@torch.no_grad()
def nearest_noise(model, x, y, xi_pool):
    """The IMLE selection. x: (B, 1, H, W) real images, y: (B,) labels, xi_pool: (B, m, 2, K, 3)
    candidate noise for each image. Generates the B m candidates (image b, candidate j is row
    b m + j) and returns, per image, the noise of the nearest candidate in pixel L2 (B, 2, K, 3),
    its squared distance (B,) and the mean squared distance over the m candidates (B,).
    Candidates are photographed with model.forward_fast (same images up to float rounding)."""
    B, m = xi_pool.shape[:2]
    xi_flat = xi_pool.flatten(0, 1)
    y_flat = y.repeat_interleave(m)
    img_of_row = torch.arange(B).repeat_interleave(m)
    x_flat = x.flatten(1)
    d = torch.cat([
        ((model.forward_fast(y_flat[i:i + CANDIDATE_CHUNK], xi_flat[i:i + CANDIDATE_CHUNK]).flatten(1)
          - x_flat[img_of_row[i:i + CANDIDATE_CHUNK]]) ** 2).sum(-1)
        for i in range(0, B * m, CANDIDATE_CHUNK)]).view(B, m)
    best = d.argmin(1)
    rows = torch.arange(B)
    return xi_pool[rows, best], d[rows, best], d.mean(1)


def validation_mse(model, xva, yva, m):
    """Nearest-candidate and mean-candidate MSE per pixel on held-out images, fixed noise."""
    g = torch.Generator().manual_seed(VAL_NOISE_SEED)
    xi_pool = model.draw_noise(len(xva) * m, g).view(len(xva), m, *model.noise_shape)
    _, d_best, d_mean = nearest_noise(model, xva, yva, xi_pool)
    pixels = xva[0].numel()
    return d_best.mean().item() / pixels, d_mean.mean().item() / pixels


def evaluate(model, xte, yte, n_eval, dataset):
    """The protocol of experiments/eval_flow.py evaluate(), with one flight per sample in
    place of the flow sampler: n_eval class-balanced samples generated in batches of
    SAMPLE_BATCH (the batch starting at sample i uses noise seed EVAL_SEED + i), their class
    accuracy under the evaluation CNN, CNN-FD to a random class-balanced set of real test
    images and the distance between two such real sets (the floor), and a 10 x 10 grid (classes
    0-9 repeated, noise seed EVAL_SEED + GRID_SEED). The offset EVAL_SEED makes the evaluation's
    noise independent of the noise of every training step."""
    assert n_eval % N_CLASSES == 0, "n_eval must be a multiple of the number of classes"
    cnn = load_eval_cnn(dataset)
    y_eval = torch.arange(N_CLASSES).repeat_interleave(n_eval // N_CLASSES)
    t1 = time.time()
    xs = torch.cat([model.sample(y_eval[i:i + SAMPLE_BATCH], seed=EVAL_SEED + i)
                    for i in range(0, len(y_eval), SAMPLE_BATCH)])
    sample_time = time.time() - t1
    with torch.no_grad():
        pred = torch.cat([cnn(xs[i:i + CNN_BATCH]).argmax(-1) for i in range(0, len(xs), CNN_BATCH)])
    cond_acc = (pred == y_eval).float().mean().item()
    ref_a, ref_b = balanced_split(yte.numpy(), n_eval // N_CLASSES)
    f_ref = cnn_features(cnn, xte[ref_a])
    fd = frechet_distance(cnn_features(cnn, xs), f_ref)
    fd_floor = frechet_distance(cnn_features(cnn, xte[ref_b]), f_ref)
    grid = model.sample(torch.arange(N_CLASSES).repeat(10), seed=EVAL_SEED + GRID_SEED).numpy()
    metrics = {"cond_class_acc": cond_acc, "cnn_fd": fd, "cnn_fd_real_floor": fd_floor,
               "sim_steps": model.n_steps, "sample_time_s": sample_time}
    return metrics, grid


def physics_summary(model):
    """Learned physical scalars worth watching (masses, noise scales, camera)."""
    with torch.no_grad():
        return {"mass_mean": model.masses().mean().item(),
                "sigma_q_mean": model.log_sigma_q.exp().mean().item(),
                "sigma_v_mean": model.log_sigma_v.exp().mean().item(),
                "b": model.log_b.exp().item(), "s": model.log_s.exp().item(),
                "s_z": model.log_sz.exp().item()}


def main(argv=None):
    args = get_args(argv)
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    out = RESULTS / args.name
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps(vars(args), indent=2))
    xtr, ytr, xte, yte = load_data(args.dataset)
    xva, yva = xtr[-N_VAL:][:args.n_val], ytr[-N_VAL:][:args.n_val]
    xtr, ytr = xtr[:-N_VAL], ytr[:-N_VAL]
    model = build_model(args)
    n_params = sum(p.numel() for p in model.parameters())
    opt = torch.optim.Adam(param_groups(model, args))
    print(f"params {n_params}", flush=True)
    start, extra = load_ckpt(out / "ckpt.pt", {"model": model}, opt)
    log = open_log(out / "log.jsonl", start)
    t0 = time.time() - extra.get("elapsed", 0.0)
    loss_ema, cand_ema = extra.get("loss_ema"), extra.get("cand_ema")
    step_time = extra.get("step_time", 0.0)          # seconds spent in training steps 1..start
    pixels = xtr[0].numel()
    for step in range(start + 1, args.steps + 1):
        t_step = time.time()
        sched = min(1.0, step / args.warmup) * 0.5 * (1 + math.cos(math.pi * step / args.steps))
        for g in opt.param_groups:
            g["lr"] = g["base_lr"] * sched
        idx = torch.randint(0, len(xtr), (args.batch,))
        x, y = xtr[idx], ytr[idx]
        xi_pool = model.draw_noise(args.batch * args.m).view(args.batch, args.m, *model.noise_shape)
        xi, d_best, d_mean = nearest_noise(model, x, y, xi_pool)
        loss = F.mse_loss(model(y, xi), x)
        # the regenerated image must be the selected candidate (same noise, same weights; the
        # two photographs differ only by float rounding)
        best_mse = d_best.mean().item() / pixels
        assert math.isclose(loss.item(), best_mse, rel_tol=SELECTION_REL_TOL), (loss.item(), best_mse)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), args.clip)
        opt.step()
        step_time += time.time() - t_step
        cand_mse = d_mean.mean().item() / pixels
        loss_ema = loss.item() if loss_ema is None else 0.99 * loss_ema + 0.01 * loss.item()
        cand_ema = cand_mse if cand_ema is None else 0.99 * cand_ema + 0.01 * cand_mse
        if step % args.log_every == 0 or step % args.val_every == 0 or step == args.steps:
            rec = {"step": step, "loss_ema": loss_ema, "cand_mse_ema": cand_ema,
                   "lr_phys": args.lr_phys * sched, "time": time.time() - t0,
                   "time_per_step_s": step_time / step,
                   **physics_summary(model)}
            if step % args.val_every == 0 or step == args.steps:
                rec["val_nn_mse"], rec["val_cand_mse"] = validation_mse(model, xva, yva, args.m)
            log.write(json.dumps(rec) + "\n")
            log.flush()
            print(json.dumps(rec), flush=True)
        if step % args.ckpt_every == 0:
            save_ckpt(out / "ckpt.pt", step, {"model": model}, opt,
                      {"elapsed": time.time() - t0, "loss_ema": loss_ema, "cand_ema": cand_ema,
                       "step_time": step_time})
    train_time = time.time() - t0
    torch.save(model.state_dict(), out / "model.pt")
    val_nn, val_cand = validation_mse(model, xva, yva, args.m)
    metrics, grid = evaluate(model, xte, yte, args.n_eval, args.dataset)
    np.save(out / "samples_grid.npy", grid)
    final = {"name": args.name, "params": n_params, "final_loss_ema": loss_ema,
             "final_cand_mse_ema": cand_ema, "val_nn_mse": val_nn, "val_cand_mse": val_cand,
             **metrics, **physics_summary(model), "train_time_s": train_time,
             "time_per_step_s": step_time / args.steps}
    (out / "final.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final, indent=2), flush=True)


if __name__ == "__main__":
    main()
