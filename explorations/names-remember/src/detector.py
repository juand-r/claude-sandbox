"""Ring detector: a small convolutional network that sees only relief.

    python src/detector.py patches          # cut training patches from the LiDAR
    python src/detector.py train FOLD       # train with fold FOLD held out
    python src/detector.py scan FOLD        # score every cell of the held-out fold

Folds are 20 km blocks, so every place is scored by a model that has seen
nothing within its block.
"""
import sys
import time

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree

import grid
from common import CELL, DATA, TILE

DET = DATA / "detector"
FOLDS = 4
BLOCK = 20000           # metres
PATCH = 64              # pixels, 128 m
JITTER = 8              # extra margin so patches can be shifted in training
STRIDE = 4              # the network halves resolution twice
MARGIN = 48             # pixels of context around a scanned cell
NEG_PER_POS = 3
CLEAR_M = 120           # background patches keep this far from any register entry


def fold_of(e, n):
    """Fold of the 20 km block that holds a point; blocks that share a side are in different folds."""
    a, b = np.floor(np.asarray(e) / BLOCK).astype(int), np.floor(np.asarray(n) / BLOCK).astype(int)
    return (a + 2 * b) % FOLDS


def half_precision():
    """bfloat16 on the CPU's matrix units; about twice as fast here."""
    return torch.autocast("cpu", dtype=torch.bfloat16)


class RingNet(nn.Module):
    """Fully convolutional; receptive field about 140 m; one logit per 8 m."""

    def __init__(self, c=(20, 40, 72)):
        super().__init__()
        def conv(i, o, d=1):
            return nn.Sequential(nn.Conv2d(i, o, 3, padding=d, dilation=d, bias=False), nn.BatchNorm2d(o), nn.ReLU(True))
        self.body = nn.Sequential(
            conv(4, c[0]), conv(c[0], c[0]), nn.MaxPool2d(2),
            conv(c[0], c[1]), conv(c[1], c[1]), nn.MaxPool2d(2),
            conv(c[1], c[2]), conv(c[2], c[2], 2), conv(c[2], c[2], 3))
        self.head = nn.Conv2d(c[2], 1, 1)

    def forward(self, x):
        return self.head(self.body(x))[:, 0]


def cut(survey, e, n, half):
    """Features of a square patch centred on (e, n), or None if mostly empty."""
    w = 2 * half * CELL
    left, top = CELL * np.floor((e - w / 2) / CELL), CELL * np.ceil((n + w / 2) / CELL)
    z = grid.window(survey, left - 40, top + 40, w + 80, w + 80)
    ok = np.isfinite(z)
    c = z.shape[0] // 2
    if ok[20:-20, 20:-20].mean() < 0.9 or not ok[c - 8:c + 8, c - 8:c + 8].all():
        return None
    return grid.features(z)[:, 20:-20, 20:-20].astype("float16")


def patches():
    reg = pd.read_pickle(DATA / "derived" / "register.pkl").reset_index(drop=True)
    ring = reg[reg.ring & (reg.LOCATION_STATUS == "Located")]
    known = cKDTree(reg[["E", "N"]].values)
    rng = np.random.default_rng(0)
    half = PATCH // 2 + JITTER
    rows, feats = [], []
    t0 = time.time()
    by_cell = {}
    for i, e, n in zip(ring.index, ring.E, ring.N):
        by_cell.setdefault((int(e // TILE) * TILE, int(n // TILE) * TILE), []).append((i, e, n))
    for s in grid.SURVEY_ORDER:
        for cell in sorted(grid.index()[s]):
            pos = by_cell.get(cell, [])
            got = 0
            for i, e, n in pos:
                f = cut(s, e, n, half)
                if f is not None:
                    feats.append(f); rows.append((s, e, n, 1, i)); got += not reg.gone.values[i]
            want = max(1, NEG_PER_POS * got) if rng.random() < 0.6 or got else 0
            for _ in range(want * 3):
                if want == 0:
                    break
                e, n = cell[0] + rng.random() * TILE, cell[1] + rng.random() * TILE
                if known.query((e, n))[0] < CLEAR_M:
                    continue
                f = cut(s, e, n, half)
                if f is not None:
                    feats.append(f); rows.append((s, e, n, 0, -1)); want -= 1
    d = pd.DataFrame(rows, columns=["survey", "E", "N", "y", "register_row"])
    d["fold"] = fold_of(d.E, d.N)
    d["gone"] = [i >= 0 and bool(reg.gone.values[i]) for i in d.register_row]
    DET.mkdir(parents=True, exist_ok=True)
    d.to_pickle(DET / "patches.pkl")
    np.save(DET / "patches.npy", np.stack(feats))
    print(d.groupby(["survey", "y"]).size().unstack().to_string(), "\n", d.groupby(["fold", "y"]).size().unstack().to_string(),
          f"\n{time.time() - t0:.0f}s")


def augment(x, rng):
    """Random shift, flips and quarter turns."""
    a, b = rng.integers(0, 2 * JITTER + 1, 2)
    x = x[:, :, a:a + PATCH, b:b + PATCH]
    if rng.random() < 0.5:
        x = x.flip(3)
    return torch.rot90(x, int(rng.integers(4)), (2, 3))


def centre_logit(net, x):
    """Best logit within 8 m of the patch centre, since register points are not exact."""
    o = net(x)
    c = o.shape[1] // 2
    return o[:, c - 1:c + 1, c - 1:c + 1].amax((1, 2))


def average_precision(y, p):
    o = np.argsort(-p)
    tp = np.cumsum(y[o])
    return float((tp / np.arange(1, len(y) + 1) * y[o]).sum() / max(1, y.sum()))


def train(fold, epochs=10, batch=128, threads=None):
    if threads:
        torch.set_num_threads(threads)
    torch.manual_seed(fold)
    rng = np.random.default_rng(fold)
    d = pd.read_pickle(DET / "patches.pkl")
    X = np.load(DET / "patches.npy", mmap_mode="r")
    tr, va = np.flatnonzero(d.fold != fold), np.flatnonzero(d.fold == fold)
    y = d.y.values.astype("float32")
    net = RingNet().to(memory_format=torch.channels_last)
    opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-3)
    steps = epochs * (len(tr) // batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 4e-3, total_steps=steps)
    # Forts that the register calls levelled or invisible are never used as examples. A few more
    # have been dug away since; those the network finds no trace of after two epochs are dropped too.
    keep = ~d.gone.values
    t0, k = time.time(), 0
    c0 = JITTER
    def score(ix):
        net.eval()
        with torch.no_grad(), half_precision():
            out = [centre_logit(net, torch.from_numpy(np.asarray(X[i][:, :, c0:c0 + PATCH, c0:c0 + PATCH], "float32"))).float().sigmoid().numpy()
                   for i in np.array_split(ix, max(1, len(ix) // 512))]
        net.train()
        return np.concatenate(out)
    for ep in range(epochs):
        ix = rng.permutation(tr[keep[tr]])
        tot = 0.0
        for a in range(0, len(ix) - batch + 1, batch):
            if k >= steps:
                break
            i = np.sort(ix[a:a + batch])
            x = augment(torch.from_numpy(np.asarray(X[i], "float32")), rng).to(memory_format=torch.channels_last)
            with half_precision():
                logit = centre_logit(net, x)
            loss = F.binary_cross_entropy_with_logits(logit.float(), torch.from_numpy(y[i]))
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
            tot += loss.item(); k += 1
        if ep == 1:
            p = score(tr)
            faint = tr[(y[tr] == 1) & keep[tr] & (p < 0.05)]
            print(f"fold {fold}: dropped {len(faint)} of {int((y[tr] * keep[tr]).sum())} upstanding rings with no visible relief", flush=True)
            keep[faint] = False
        if ep in (0, 1, epochs // 2, epochs - 1):
            va = va[~d.gone.values[va]]
            p = score(va)
            print(f"fold {fold} epoch {ep} loss {tot / max(1, len(ix) // batch):.3f} held-out AP {average_precision(y[va], p):.3f} {time.time() - t0:.0f}s", flush=True)
    torch.save(net.state_dict(), DET / f"net{fold}.pt")


def peaks(prob, ok, radius_m=28, floor=0.05):
    """Local maxima of the score map, as (row, col, score) on the 8 m grid."""
    r = int(radius_m / (CELL * STRIDE))
    m = (prob == maximum_filter(prob, 2 * r + 1)) & (prob > floor) & ok
    i, j = np.nonzero(m)
    return i, j, prob[i, j]


def scan(fold, threads=None, limit=None):
    if threads:
        torch.set_num_threads(threads)
    net = RingNet().to(memory_format=torch.channels_last)
    net.load_state_dict(torch.load(DET / f"net{fold}.pt"))
    net.eval()
    t0, part = time.time(), DET / f"scan{fold}.part.pkl"
    done, rows, area = pd.read_pickle(part) if part.exists() else (0, [], [])          # a stopped scan goes on where it was saved
    cells = [(s, c) for s in grid.SURVEY_ORDER for c in sorted(grid.index()[s]) if fold_of(*c) == fold]
    for k, (s, (e, n)) in enumerate(cells[:limit]):
        if k < done:
            continue
        if k % 200 == 0 and k > done:
            pd.to_pickle((k, rows, area), part)
            print(f"fold {fold} {k}/{len(cells)} {time.time() - t0:.0f}s", flush=True)
        m = MARGIN * CELL
        z = grid.window(s, e - m, n + TILE + m, TILE + 2 * m, TILE + 2 * m)
        ok = np.isfinite(z)[MARGIN:-MARGIN, MARGIN:-MARGIN]
        area.append((s, e, n, ok.sum() * CELL ** 2 / 1e6))
        if ok.mean() < 0.005:
            continue
        with torch.no_grad(), half_precision():
            x = torch.from_numpy(grid.features(z))[None].to(memory_format=torch.channels_last)
            p = net(x)[0].float().sigmoid().numpy()
        g = MARGIN // STRIDE
        p = p[g:-g, g:-g]
        okc = ok.reshape(p.shape[0], STRIDE, p.shape[1], STRIDE).all((1, 3))
        i, j, v = peaks(p, okc)
        rows += [(s, e + (b + 0.5) * STRIDE * CELL, n + TILE - (a + 0.5) * STRIDE * CELL, float(q)) for a, b, q in zip(i, j, v)]
    d = pd.DataFrame(rows, columns=["survey", "E", "N", "score"])
    d["fold"] = fold
    d.to_pickle(DET / f"scan{fold}.pkl")
    pd.DataFrame(area, columns=["survey", "E0", "N0", "km2"]).to_pickle(DET / f"area{fold}.pkl")
    part.unlink(missing_ok=True)
    print(f"fold {fold}: {len(d)} peaks, {sum(a[3] for a in area):.0f} km2 (surveys counted separately), {time.time() - t0:.0f}s")


if __name__ == "__main__":
    cmd, rest = sys.argv[1], [int(v) for v in sys.argv[2:]]
    {"patches": patches, "train": train, "scan": scan}[cmd](*rest[:1], **({"threads": rest[1]} if len(rest) > 1 else {}))
