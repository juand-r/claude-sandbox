"""When during the flight does the digit become readable?

For a trained Level 0 classifier, record the probes' positions and velocities at times
t = 0, 0.5, ..., T along the flight (exact leapfrog states: the flight is run in chunks, and
kick-drift-kick chunks compose exactly). At each time, fit a fresh multinomial logistic
regression to the 6H numbers on a subset of the training images and measure test accuracy.
At t = 0 every image gives the same state (chance accuracy); for small t the displacement is
about a t^2 / 2, linear in the image, so the read-out is close to a linear model of the image.

  python experiments/probe_over_time.py --name nc_mnist_h64_free
"""
import argparse
import json
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments"))
from orrery import gravity as gr
from orrery.data import load_mnist
from plot_newtonian import load_model


@torch.no_grad()
def states(model, x, chunk, n_chunks, batch=500):
    """(n_chunks + 1, N, 6H) features [q, v] at t = 0, chunk*dt, ..., n_chunks*chunk*dt."""
    out = []
    for i in range(0, len(x), batch):
        src, msrc = model.sources(x[i:i + batch])
        B = src.shape[0]
        q, v = model.q0.expand(B, -1, -1), model.v0.expand(B, -1, -1)
        accel = model.accel_fn(src, msrc)
        snaps = [torch.cat([q, v], -1).flatten(1)]
        for _ in range(n_chunks):
            q, v = gr.leapfrog(q, v, accel, model.dt, chunk)
            snaps.append(torch.cat([q, v], -1).flatten(1))
        out.append(torch.stack(snaps))
    return torch.cat(out, 1)


def fit_logreg(xtr, ytr, xte, yte, l2=1e-4, steps=300):
    """Multinomial logistic regression on standardised features (full-batch L-BFGS)."""
    mu, sd = xtr.mean(0), xtr.std(0).clamp_min(1e-6)
    xtr, xte = (xtr - mu) / sd, (xte - mu) / sd
    W = torch.zeros(xtr.shape[1], 10, requires_grad=True)
    b = torch.zeros(10, requires_grad=True)
    opt = torch.optim.LBFGS([W, b], max_iter=steps, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        loss = F.cross_entropy(xtr @ W + b, ytr) + l2 * (W ** 2).sum()
        loss.backward()
        return loss
    opt.step(closure)
    with torch.no_grad():
        return ((xte @ W + b).argmax(-1) == yte).float().mean().item()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", default="nc_mnist_h64_free")
    p.add_argument("--n_train", type=int, default=10000)
    p.add_argument("--chunk", type=int, default=5, help="leapfrog steps between snapshots")
    p.add_argument("--threads", type=int, default=1)
    args = p.parse_args()
    torch.set_num_threads(args.threads)
    model, cfg = load_model(args.name)
    xtr, ytr, xte, yte = load_mnist(cfg["dataset"])
    xtr = torch.tensor(xtr[:args.n_train], dtype=torch.float32) / 255.0
    ytr = torch.tensor(ytr[:args.n_train], dtype=torch.long)
    xte = torch.tensor(xte, dtype=torch.float32) / 255.0
    yte = torch.tensor(yte, dtype=torch.long)
    n_chunks = cfg["steps"] // args.chunk
    s_tr, s_te = states(model, xtr, args.chunk, n_chunks), states(model, xte, args.chunk, n_chunks)
    with torch.no_grad():               # the chunked flight must end where the model's own flight ends
        ref = model.features(xte[:500])
    err = (s_te[-1, :500] - ref).abs().max().item()
    print(f"chunked vs single flight, max abs difference at t = T: {err:.2e}", flush=True)
    assert err < 1e-4, err
    rows = []
    for k in range(n_chunks + 1):
        t = k * args.chunk * cfg["dt"]
        acc = fit_logreg(s_tr[k], ytr, s_te[k], yte)
        rows.append({"t": round(t, 6), "test_acc": acc})
        print(json.dumps(rows[-1]), flush=True)
    out = {"name": args.name, "n_train": args.n_train, "rows": rows,
           "note": "fresh logistic regression at each time on the trained model's probe states"}
    (ROOT / "results" / args.name / "probe_over_time.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
