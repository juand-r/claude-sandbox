"""Practice: try variations of one phoneme's plan in many contexts, keep what the listeners understand best.

Search method: CMA-ES (Hansen), 16 variations per generation, judged on the real physics, never on a shortcut model.
usage: practice.py LISTENERS(comma separated) START(babble .npz or plans .json) OUT_DIR ROUNDS GENERATIONS WORKERS MODE [key=value ...]
  MODE   simple: single vowels and consonants beside a vowel; real: windows of real speech; mixed: both;
         phrase: one to three whole words, also scored on how well the words are read
  split=1    let the two versions of each consonant (before a vowel, elsewhere) learn separately
  only=T,D   practise only these phonemes;  sigma=0.1  size of the variations;  ctx=6  contexts per generation
  body=macaque   another body from page/settings.json"""
import sys, time, json, os, multiprocessing as mp
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

EFFORT, NEIGHBOUR, READ = 0.05, 0.35, 0.5


def score(ears, m, pl, p, vecs, ctxs, r, both=True, noisy=True):
    """Mean credit of every candidate over the contexts -> target, neighbours, words (all [C], higher is better)"""
    v = m.v; tgt, nb, rd = np.zeros(len(vecs)), np.zeros(len(vecs)), np.zeros(len(vecs)); reads = 0
    for c in ctxs:
        ph, bo, text = c if len(c) == 3 else (*c, None)
        frames = int(np.ceil(bo[-1] * v.FPS)); anat, tone = _S["body"]; f0 = tone * r.uniform(95, 150) * np.linspace(1.06, 0.92, frames)
        ctl = m.controls(pl, ph, bo, f0, level=r.uniform(7, 9.5), p=p, vecs=vecs, both=both)
        y = v.synth_many(ctl, anat, seeds=np.full(len(ctl), int(r.integers(1, 1 << 30)))); noise = r.uniform(12, 28) if noisy else 0
        ix = m.plan_index(ph); hit = (ix % m.P == p % m.P) if both else ix == p; other = ~hit & (ph > 0)
        for e in ears:
            k, read = e.credit(y, ph, bo, noise, text); t = k[:, hit].mean(1) / len(ears); tgt += t; nb += k[:, other].mean(1) / len(ears) if other.any() else t
            if read is not None: rd += read; reads += 1
    n = len(ctxs); return tgt / n, nb / n, rd / max(1, reads)


def effort(m, vecs, p):
    """Laziness: small cost for extreme positions and for insisting."""
    T, W, D = m.unpack(vecs, p)
    out = np.maximum(0, np.abs(vecs[:, :T.shape[-1]] - 0.5) - 0.5).sum(1) * 4
    return EFFORT * (((T - m.REST) ** 2).mean((1, 2)) * 3 + 0.12 * np.exp(W).clip(0, 8).mean(1) + (D / 0.05).__pow__(2).mean(1) * 0.3) + out


_S = {}


def _init(listeners, body="adult"):
    import torch
    torch.set_num_threads(1)
    import motor as m
    from hear import ears
    from contexts import Material
    _S.update(m=m, ears=ears(listeners, os.getpid()), mat=Material(), body=m.body(body))


def _plans(m, plans):
    pl = m.Plans(); pl.T, pl.W, pl.D = plans; return pl


def _pick(args):
    """Second look at the lucky accidents of babbling: which of them works again in fresh, simple contexts?"""
    p, plans, vecs, seed = args; m, r = _S["m"], np.random.default_rng(seed)
    t, _, _ = score(_S["ears"], m, _plans(m, plans), p, vecs, [_S["mat"].simple(r, p) for _ in range(8)], r)
    j = int(np.argmax(t - effort(m, vecs, p))); return p, vecs[j], float(t[j])


def _learn(args):
    import cma
    p, plans, gens, mode, sigma, seed, both, nctx = args; m, ears, mat, r = _S["m"], _S["ears"], _S["mat"], np.random.default_rng(seed)
    pl = _plans(m, plans); x0 = m.pack(pl, p); es = cma.CMAEvolutionStrategy(x0, sigma, dict(popsize=16, verbose=-9, seed=seed % 100000 + 1, CMA_diagonal=max(2, gens // 3)))
    kind = lambda: mat.phrase if mode == "phrase" else mat.simple if mode == "simple" or (mode == "mixed" and r.uniform() < 0.3) else mat.real
    draw = lambda n: [kind()(r, p, both) for _ in range(n)]
    total = lambda s, X: s[0] + NEIGHBOUR * s[1] + READ * s[2] - effort(m, X, p)
    for g in range(gens):
        X = np.array(es.ask()); es.tell(list(X), list(-total(score(ears, m, pl, p, X, draw(nctx), r, both), X)))
    # keep the new plan only if it beats the old one on fresh contexts; 16 lanes: 4 candidates, old and new, 4 noise seeds each would cost the same
    X = np.stack([x0, es.result.xfavorite, es.result.xbest]); s = score(ears, m, pl, p, X, draw(24), r, both); f = total(s, X); j = int(np.argmax(f))
    return p, X[j], float(s[0][j]), float(s[1][j]), float(s[2][j]), float(s[0][0]), j


def main():
    listeners, start, out, rounds, gens, workers, mode = sys.argv[1:8]; opt = dict(a.split("=") for a in sys.argv[8:])
    rounds, gens, workers = int(rounds), int(gens), int(workers); both = not int(opt.get("split", 0)); nctx = int(opt.get("ctx", 6))
    import motor as m
    P = m.PHONES; os.makedirs(out, exist_ok=True); rng = np.random.default_rng(int(time.time()) % 100000)
    todo = list(range(1, m.P)) + ([] if both else [m.P + p for p in range(1, m.P) if not m.ISV[p] and P[p] not in ("W", "Y", "HH")])
    if "only" in opt: todo = [q for q in todo if P[q % m.P] in opt["only"].split(",")]
    pool = mp.get_context("spawn").Pool(workers, _init, (listeners, opt.get("body", "adult"))); log = open(f"{out}/log.txt", "a"); say = lambda s: (print(s, flush=True), log.write(s + "\n"), log.flush()); t0 = time.time()
    if start.endswith(".json"):
        pl = m.Plans.load(start); k0 = json.load(open(start))["info"].get("round", 0)
    else:
        d = np.load(start); pl = m.Plans(); cands = {}
        for p in range(1, m.P):
            n = P[p]; T, W, D = d[f"T_{n}"], d[f"W_{n}"], d[f"D_{n}"]; parts = [T[:, 0], W / 3.0, D / 0.05]
            if n in m.GLIDING: parts.insert(1, T[:, 1])
            cands[p] = np.concatenate(parts, 1)[:32].astype(np.float64); pl.put(p, cands[p][0], True)
        pl.save(f"{out}/plans_00.json", round=0, stage="best accidents of babbling")
        for rep in range(2):
            for p, vec, t in pool.imap_unordered(_pick, [(p, (pl.T, pl.W, pl.D), cands[p], int(rng.integers(1 << 30))) for p in cands]): pl.put(p, vec, True)
        k0 = 1; pl.save(f"{out}/plans_01.json", round=1, stage="accidents that work twice"); say(f"[{(time.time()-t0)/60:.1f} min] picked starting plans")
    for k in range(k0 + 1, k0 + 1 + rounds):
        sigma = float(opt.get("sigma", 0.16 if k <= 3 else 0.10 if k <= 6 else 0.07)); res = {}
        jobs = [(p, (pl.T, pl.W, pl.D), gens, mode, sigma, int(rng.integers(1 << 30)), both, nctx) for p in todo]
        for p, *a in pool.imap_unordered(_learn, jobs): res[p] = a
        for p in res: pl.put(p, res[p][0], both)
        mean = lambda i: np.mean([res[p][i] for p in res]); pl.save(f"{out}/plans_{k:02d}.json", round=k, stage=mode, listeners=listeners, split=not both, credit={m.name(p): round(float(np.exp(res[p][1])), 3) for p in res})
        say(f"[{(time.time()-t0)/60:.1f} min] round {k} {mode}{'' if both else ' split'}: understood {np.mean([np.exp(res[p][1]) for p in res]):.3f} (before {np.mean([np.exp(res[p][4]) for p in res]):.3f}), neighbours {np.exp(mean(2)):.3f}, letters {np.exp(mean(3)):.3f}, {sum(res[p][5] > 0 for p in res)} of {len(res)} plans changed | " + " ".join(f"{m.name(p)}:{np.exp(res[p][1]):.2f}" for p in sorted(res)))


if __name__ == "__main__":
    main()
