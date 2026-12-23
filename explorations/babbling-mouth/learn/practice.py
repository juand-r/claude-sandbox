"""Practice: try variations of one phoneme's plan in many contexts, keep what the listener understands best.

Search method: CMA-ES (Hansen), 16 variations per generation, judged on the real physics, never on a shortcut model.
usage: practice.py LISTENER.pt START(babble .npz or plans .json) OUT_DIR ROUNDS GENERATIONS WORKERS MODE [only phones]"""
import sys, time, json, os, multiprocessing as mp
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

NCTX = 6
EFFORT = 0.05


def score(ear, m, pl, p, vecs, ctxs, r, noisy=True):
    """Mean credit of every candidate over the contexts. Returns target credit and neighbour credit."""
    from hear import credit
    v = m.v
    tgt, nb = np.zeros(len(vecs)), np.zeros(len(vecs))
    for ph, bo in ctxs:
        frames = int(np.ceil(bo[-1] * v.FPS)); f0 = r.uniform(95, 150) * np.linspace(1.06, 0.92, frames)
        c = m.controls(pl, ph, bo, f0, level=r.uniform(7, 9.5), p=p, vecs=vecs)
        y = v.synth_many(c, seeds=np.full(len(c), int(r.integers(1, 1 << 30))))
        k = credit(ear.logp(y, noise=r.uniform(12, 28) if noisy else 0), ph, bo)
        hit = ph == p; other = (ph != p) & (ph > 0)
        tgt += k[:, hit].mean(1); nb += k[:, other].mean(1) if other.any() else k[:, hit].mean(1)
    return tgt / len(ctxs), nb / len(ctxs)


def effort(m, vecs, p):
    """Laziness: small cost for extreme positions and for insisting."""
    T, W, D = m.unpack(vecs, p)
    out = np.maximum(0, np.abs(vecs[:, :T.shape[-1]] - 0.5) - 0.5).sum(1) * 4
    return EFFORT * (((T - m.REST) ** 2).mean((1, 2)) * 3 + 0.12 * np.exp(W).clip(0, 8).mean(1) + (D / 0.05).__pow__(2).mean(1) * 0.3) + out


_S = {}


def _init(listener):
    import torch
    torch.set_num_threads(1)
    import motor as m
    from hear import Ear
    from contexts import Material
    _S.update(m=m, ear=Ear(listener, seed=os.getpid()), mat=Material())


def _pick(args):
    """Second look at the lucky accidents of babbling: which of them works again in fresh, simple contexts?"""
    p, plans, vecs, seed = args
    m, r = _S["m"], np.random.default_rng(seed)
    pl = m.Plans(); pl.T, pl.W, pl.D = plans
    ctx = [_S["mat"].simple(r, p) for _ in range(8)]
    t, n = score(_S["ear"], m, pl, p, vecs, ctx, r)
    j = int(np.argmax(t - effort(m, vecs, p)))
    return p, vecs[j], float(t[j])


def _learn(args):
    import cma
    p, plans, gens, mode, sigma, seed = args
    m, ear, mat, r = _S["m"], _S["ear"], _S["mat"], np.random.default_rng(seed)
    pl = m.Plans(); pl.T, pl.W, pl.D = plans
    x0 = m.pack(pl, p)
    es = cma.CMAEvolutionStrategy(x0, sigma, dict(popsize=16, verbose=-9, seed=seed % 100000 + 1, CMA_diagonal=gens // 3))
    draw = lambda: [(mat.simple if (mode == "simple" or (mode == "mixed" and r.uniform() < 0.3)) else mat.real)(r, p) for _ in range(NCTX)]
    for g in range(gens):
        X = np.array(es.ask()); t, n = score(ear, m, pl, p, X, draw(), r)
        es.tell(list(X), list(-(t + 0.35 * n) + effort(m, X, p)))
    # keep the new plan only if it beats the old one on fresh contexts
    X = np.stack([x0, es.result.xfavorite]); ctx = [c for _ in range(4) for c in draw()]
    t, n = score(ear, m, pl, p, X, ctx, r); f = t + 0.35 * n - effort(m, X, p)
    j = int(f[1] > f[0])
    return p, X[j], float(t[j]), float(n[j]), float(t[0])


def main():
    listener, start, out, rounds, gens, workers, mode = sys.argv[1:8]
    rounds, gens, workers = int(rounds), int(gens), int(workers)
    import motor as m
    P = m.PHONES; os.makedirs(out, exist_ok=True); rng = np.random.default_rng(int(time.time()) % 100000)
    only = [P.index(q) for q in sys.argv[8].split(",")] if len(sys.argv) > 8 else list(range(1, len(P)))
    pool = mp.get_context("spawn").Pool(workers, _init, (listener,))
    log = open(f"{out}/log.txt", "a"); say = lambda s: (print(s, flush=True), log.write(s + "\n"), log.flush())
    t0 = time.time()

    def put(pl, p, vec):
        T, W, D = m.unpack(vec, p); pl.T[p], pl.W[p], pl.D[p] = T[0], W[0], D[0]

    if start.endswith(".json"):
        pl = m.Plans.load(start); k0 = json.load(open(start))["info"].get("round", 0)
    else:
        d = np.load(start); pl = m.Plans(); cands = {}
        for p in range(1, len(P)):
            n = P[p]; T, W, D = d[f"T_{n}"], d[f"W_{n}"], d[f"D_{n}"]
            parts = [T[:, 0], W / 3.0, D / 0.05]
            if n in m.GLIDING: parts.insert(1, T[:, 1])
            cands[p] = np.concatenate(parts, 1)[:32].astype(np.float64); put(pl, p, cands[p][0])
        pl.save(f"{out}/plans_00.json", round=0, stage="best accidents of babbling")
        for rep in range(2):
            for p, vec, t in pool.imap_unordered(_pick, [(p, (pl.T, pl.W, pl.D), cands[p], int(rng.integers(1 << 30))) for p in cands]):
                put(pl, p, vec)
        k0 = 1; pl.save(f"{out}/plans_01.json", round=1, stage="accidents that work twice")
        say(f"[{(time.time()-t0)/60:.1f} min] picked starting plans")
    for k in range(k0 + 1, k0 + 1 + rounds):
        sigma = 0.16 if k - k0 <= 2 else 0.10 if k - k0 <= 5 else 0.07
        jobs = [(p, (pl.T, pl.W, pl.D), gens, mode, sigma, int(rng.integers(1 << 30))) for p in only]
        res = {}
        for p, vec, t, n, told in pool.imap_unordered(_learn, jobs):
            res[p] = (vec, t, n, told)
        for p in res: put(pl, p, res[p][0])
        pl.save(f"{out}/plans_{k:02d}.json", round=k, stage=mode, credit={P[p]: round(float(np.exp(res[p][1])), 3) for p in res})
        say(f"[{(time.time()-t0)/60:.1f} min] round {k} {mode}: understood {np.mean([np.exp(res[p][1]) for p in res]):.3f} (before {np.mean([np.exp(res[p][3]) for p in res]):.3f}) | "
            + " ".join(f"{P[p]}:{np.exp(res[p][1]):.2f}" for p in sorted(res)))


if __name__ == "__main__":
    main()
