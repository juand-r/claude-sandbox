"""Babbling: move everything at random, listen to what comes out, and remember lucky accidents.

Each babble is a string of random motor plans. When the listener happens to hear a phoneme in one of the
segments, the plan that produced it is kept as a candidate for that phoneme.
usage: babble.py LISTENER.pt OUT.npz MINUTES SEED [BODY]       BODY: adult, child, giant or macaque (page/settings.json)
       babble.py merge OUT.npz A.npz B.npz ...      pool the accidents of several babblers"""
import sys, time
import numpy as np, torch
import motor as m
from motor import v, NA, GLO, P, PHONES
from hear import Ear
torch.set_num_threads(1)
KEEP = 40


def random_plans(r, C, S):
    T = r.uniform(0, 1, (C, S, 2, NA))
    glide = r.uniform(size=(C, S)) < 0.25
    T[:, :, 1] = np.where(glide[..., None], T[:, :, 1], T[:, :, 0])
    ix = v.IDX
    nose = r.uniform(size=(C, S, 1)) < 0.75; T[..., ix["VEL"]] = np.where(nose, 0, T[..., ix["VEL"]])
    seal = r.uniform(size=(C, S, 1)) < 0.5; T[..., ix["TCH"]] = np.where(seal, 0, T[..., ix["TCH"]])
    g = r.uniform(size=(C, S, 1)); T[..., GLO] = np.where(g < 0.65, r.normal(0.29, 0.03, (C, S, 1)), T[..., GLO])
    T = np.clip(T, 0, 1)
    W = r.uniform(-2.5, 2.5, (C, S, NA)); D = r.uniform(-0.04, 0.04, (C, S, 4))
    return T.astype(np.float32), W.astype(np.float32), D.astype(np.float32)


def babble(r, C=16, S=8, tone=1.0):
    """-> controls, plans, bounds; first and last segments are silence"""
    dur = np.concatenate([[0.12], np.exp(r.normal(np.log(0.12), 0.4, S)).clip(0.05, 0.3), [0.15]])
    bounds = np.concatenate([[0], np.cumsum(dur)])
    T, W, D = random_plans(r, C, S + 2)
    rest = m.Plans()
    for s in (0, S + 1):
        T[:, s], W[:, s], D[:, s] = rest.T[0], rest.W[0], 0
    frames = int(np.ceil(bounds[-1] * v.FPS)); c = np.empty((C, frames, v.NCTL), np.float32)
    c[:, :, :NA] = m.movements(T, W, D, bounds, frames)
    f0 = tone * r.uniform(95, 150, (C, 1)) * np.linspace(1.08, 0.9, frames)[None]
    c[:, :, v.IDX["F0"]] = f0; c[:, :, v.IDX["PLU"]] = m.breath(bounds, [0] + [1] * S + [0], frames)
    return c, (T, W, D), bounds


def segment_scores(lp, bounds):
    S = len(bounds) - 1; out = np.empty((len(lp), S, P), np.float32)
    for i in range(S):
        a, b = bounds[i], bounds[i + 1]; f0 = int(round((a + .25 * (b - a)) * 100)); f1 = max(f0 + 1, int(round((a + .9 * (b - a)) * 100)) + 1)
        out[:, i] = np.exp(lp[:, f0:f1]).mean(1)
    return out


def merge(out, *files):
    """The babblers worked side by side: the best of each phoneme together, and the shared history on a common clock."""
    ds = [np.load(f) for f in files]; new = {}
    for p in range(1, P):
        n = PHONES[p]; o = np.argsort(-np.concatenate([d[f"q_{n}"] for d in ds]))[:KEEP]
        for k in ["q", "t", "T", "W", "D", "dur"]: new[f"{k}_{n}"] = np.concatenate([d[f"{k}_{n}"] * (len(ds) if k == "t" else 1) for d in ds])[o]
    L = min(len(d["hist"]) for d in ds); h = np.stack([d["hist"][:L] for d in ds]); hist = np.concatenate([h[:, :, :1].sum(0), h[:, :, 1:].max(0)], 1)
    np.savez(out, hist=hist, sec=sum(float(d["sec"]) for d in ds), **new)
    print("together %.2f h;" % (hist[-1, 0] / 3600), " ".join(f"{PHONES[p]}:{new['q_' + PHONES[p]][0]:.2f}" for p in range(1, P)))


def main():
    if sys.argv[1] == "merge": return merge(*sys.argv[2:])
    ear = Ear(sys.argv[1], noise=20, seed=int(sys.argv[4])); out, minutes = sys.argv[2], float(sys.argv[3]); r = np.random.default_rng(int(sys.argv[4])); anat, tone = m.body(sys.argv[5] if len(sys.argv) > 5 else "adult")
    best = [[] for _ in range(P)]; hist = []; sec = 0.0; t0 = time.time()
    while time.time() - t0 < 60 * minutes:
        c, (T, W, D), b = babble(r, tone=tone); y = v.synth(c, anat, seeds=r.integers(1, 1 << 30, 16)); sec += y.size / v.FS
        s = segment_scores(ear.logp(y), b)[:, 1:-1]
        for p in range(1, P):
            j = np.unravel_index(np.argpartition(-s[:, :, p], 3, axis=None)[:3], s.shape[:2])
            for a, k in zip(*j):
                q = float(s[a, k, p])
                if len(best[p]) < KEEP or q > best[p][-1][0]:
                    best[p].append((q, sec, T[a, k + 1].copy(), W[a, k + 1].copy(), D[a, k + 1].copy(), float(b[k + 2] - b[k + 1])))
                    best[p].sort(key=lambda e: -e[0]); del best[p][KEEP:]
        hist.append([sec] + [best[p][0][0] for p in range(1, P)])
    np.savez(out, hist=np.array(hist, np.float32), sec=sec, **{f"{k}_{PHONES[p]}": np.array([e[i] for e in best[p]]) for p in range(1, P) for i, k in enumerate(["q", "t", "T", "W", "D", "dur"])})
    print("babbled %.2f h in %.1f min;" % (sec / 3600, (time.time() - t0) / 60), " ".join(f"{PHONES[p]}:{best[p][0][0]:.2f}" for p in range(1, P)))


if __name__ == "__main__":
    main()
