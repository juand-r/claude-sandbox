"""Another look at the lucky accidents of babbling.

Practice improves a movement in small steps, so a sound whose first accident was a poor one can get stuck. For every sound that is still
badly understood, this program goes back to the memory of babbling and tries all remembered accidents again, now inside real words, and
also tries the movements that currently serve for the other sounds. It keeps a new movement only if it beats the practised one on fresh words.

usage: relook.py LISTENERS START.json OUT.json WORKERS BABBLE.npz[,BABBLE.npz ...] [below=0.35] [state=IN.npz,OUT.npz] [only=K,G_]
  below   look only at sounds understood worse than this (as noted in START.json during practice)
  body    adult, child, giant or macaque
  state   the shape of the variations, reset for the sounds that got a new movement"""
import json, multiprocessing as mp, os, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import numpy as np
import talk
from talk import EFFORT, LANES, NEIGHBOUR, _S, _init

ROUNDS = [(3, 45), (6, 15), (16, 3)]             # words per candidate, how many candidates go on to the next round
CHECK = 24                                       # fresh phrases for the final comparison with the practised plan
READ, LONGEST = 0.7, 1.7


def try_out(pl, q, vecs, seed):
    """One phrase that contains plan q, spoken with the practised plan (lane 0) and up to 15 candidates -> verdict of each"""
    m, r = _S["m"], np.random.default_rng(seed); v = m.v; ph, bo, where, words = talk.sentence(r, m, q, 1.15, LONGEST); F = int(np.ceil(bo[-1] * v.FPS)); n = 1 + len(vecs)
    anat, tone = _S["body"]; f0 = tone * r.uniform(95, 150) * np.exp(-.22 * np.linspace(0, 1, F)); T, W, D = (np.repeat(x[None], n, 0) for x in pl.string(ph, bo)); t, w, d = m.unpack(vecs, q); hit = np.where(m.plan_index(ph) == q)[0]
    for s in hit: T[1:, s], W[1:, s], D[1:, s] = t, w, d
    y = v.synth(m.controls_from(T, W, D, ph, bo, f0, r.uniform(7, 9.5), pl.F), anat, seeds=np.full(n, int(r.integers(1, 1 << 30)))); noise = r.uniform(12, 30)
    span = [(x, bo[np.where(where == i)[0][0]], bo[np.where(where == i)[0][-1] + 1]) for i, x in enumerate(words)]; E = _S["ears"]; E = [E[0], E[1 + int(r.integers(len(E) - 1))]]; K, R = [], []
    for e in E:
        k, rd = e.listen(y, ph, bo, noise, span)
        if k is not None: K.append(k)
        if rd is not None: R.append(rd)
    K = np.mean(K, 0); R = np.mean(R, 0); real = ph > 0; u = np.zeros(n)
    for s in hit:
        near = [j for j in (s - 1, s + 1) if real[j]]; u += K[:, s] + (NEIGHBOUR * K[:, near].mean(1) if near else 0) + READ * R[:, where[s]]
        u -= EFFORT * (((T[:, s] - m.REST) ** 2).mean((1, 2)) * 3 + .12 * np.exp(W[:, s]).clip(0, 8).mean(1) + ((D[:, s] / .05) ** 2).mean(1) * .3)
    return u / len(hit), K[:, hit].mean(1)


def look(job):
    """All candidates for one plan: three rounds of elimination, then a fair comparison with the practised plan"""
    q, arrays, vecs, src, seed = job; m = _S["m"]; pl = m.Plans(); pl.T, pl.W, pl.D, pl.F, pl.C = arrays; r = np.random.default_rng(seed); alive = np.arange(len(vecs))
    for words, keep in ROUNDS:
        S = r.integers(1 << 60, size=words); u = np.zeros(len(alive))
        for a in range(0, len(alive), LANES - 1):
            part = alive[a:a + LANES - 1]
            for s in S: u[a:a + len(part)] += try_out(pl, q, vecs[part], int(s))[0][1:]
        alive = alive[np.argsort(-u)[:keep]]
    U, K = zip(*[try_out(pl, q, vecs[alive], int(s)) for s in r.integers(1 << 60, size=CHECK)]); U, K = np.array(U), np.array(K); j = int(U[:, 1:].mean(0).argmax()); gain = U[:, 1 + j] - U[:, 0]
    return q, vecs[alive[j]], src[alive[j]], float(gain.mean()), float(gain.std(ddof=1) / np.sqrt(CHECK)), float(np.exp(K[:, 0].mean())), float(np.exp(K[:, 1 + j].mean()))


def main():
    listeners, start, out, workers, files = sys.argv[1:6]; o = dict(a.split("=") for a in sys.argv[6:]); import motor as m
    pl = m.Plans.load(start); info = json.load(open(start))["info"]; credit = info["credit"]; name = {m.name(q): q for q in range(2 * m.P)}; babbles = [np.load(f) for f in files.split(",")]; t0 = time.time()
    todo = sorted((q for q in range(2 * m.P) if m.name(q) in (o["only"].split(",") if "only" in o else credit) and ("only" in o or credit[m.name(q)] < float(o.get("below", .35)))), key=lambda q: credit.get(m.name(q), 0))
    jobs = []
    for q in todo:
        n = m.PHONES[q % m.P]; glide = n in m.GLIDING; V, src = [], []
        for i, d in enumerate(babbles):
            T, W, D = d[f"T_{n}"], d[f"W_{n}"], d[f"D_{n}"]; V.append(np.concatenate([T[:, 0]] + ([T[:, 1]] if glide else []) + [W / 3.0, D / .05], 1)); src += [f"accident {k + 1} of babbler {i + 1}" for k in range(len(T))]
        for q2 in name.values():
            if m.name(q2) in credit and q2 != q: V.append(np.concatenate([pl.T[q2, 0]] + ([pl.T[q2, 1]] if glide else []) + [pl.W[q2] / 3.0, pl.D[q2] / .05])[None]); src.append(f"movement of {m.name(q2)}")
        jobs.append((q, (pl.T, pl.W, pl.D, pl.F, pl.C), np.concatenate(V).astype(np.float64), src, int(np.random.default_rng(q).integers(1 << 30))))
    pool = mp.get_context("spawn").Pool(int(workers), _init, (listeners, o.get("body", "adult"))); new = pl.copy(); new.C = pl.C and {k: x.copy() for k, x in pl.C.items()}; changed = []; print(f"{len(jobs)} sounds, {len(jobs[0][3])} candidates each: " + " ".join(m.name(j[0]) for j in jobs), flush=True)
    for q, vec, src, gain, se, before, after in pool.imap_unordered(look, jobs):
        take = gain > 2 * se
        if take:
            t, w, d = m.unpack(vec, q); new.T[q], new.W[q], new.D[q] = t[0], w[0], d[0]; changed.append(q)
            if new.C is not None: new.C["own"][q] = 0
        print(f"[{(time.time() - t0) / 60:.1f} min] {m.name(q):4s} understood {before:.2f} -> {after:.2f}, verdict {gain:+.2f} +- {se:.2f}: {'new: ' + src if take else 'keeps its movement'}", flush=True)
    new.save(out, **{**info, "relook": [m.name(q) for q in changed], "start": start})
    if "state" in o:
        a, b = o["state"].split(","); L = dict(np.load(a))
        for q in changed: L[f"L{q}"] = np.eye(m.size(q))
        np.savez(b, **L)
    print(f"{len(changed)} of {len(jobs)} sounds have a new movement", flush=True); pool.terminate()


if __name__ == "__main__":
    main()
