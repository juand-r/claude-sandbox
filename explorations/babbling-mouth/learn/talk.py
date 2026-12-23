"""Practice by talking: whole utterances in which every sound is varied at the same time.

An utterance is spoken 16 times. Each time, every sound in it is made with a slightly different motor plan. The listeners
say how well each sound and each word came across, so each variation gets its own local verdict. After a batch of
utterances the verdicts on each plan are pooled and the plan moves toward the variations that were understood best
(an evolution strategy with the covariance update of CMA-ES). This is many times cheaper than practising one sound at a
time (practice.py), because one utterance teaches something about every sound it contains.

usage: talk.py LISTENERS START.json OUT_DIR MINUTES WORKERS STAGE [key=value ...]
  STAGE  syllables: strings of random syllables;  sentences: pieces of LibriSpeech transcripts, 3 to 9 words
  sigma=0.12,0.04  size of the variations at the start and at the end      batch=16  utterances between updates
  timing=human|own  durations of the original reader, or of the learned rhythm model     slow=1.15  stretch of human durations
  read=0.7  weight of the words being readable      save=10  minutes between saved plans
  turns=1  the first listener judges every utterance, the others take turns
  body=adult  or child, giant, macaque (page/settings.json): whose throat practises
  average=0.95  memory of the running average that is saved, per update
  step=1  part of the way to the recommended plan that is taken at each update; smaller steps suffer less from chance
  state=FILE.npz  go on with the shape of the variations that an earlier run saved (each run saves OUT_DIR/state.npz)
  bend=16,0.01  let the plans also learn how to bend toward their neighbours: size of the table, rate of learning"""
import json, multiprocessing as mp, os, queue, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../speak"]
import numpy as np

NEIGHBOUR, EFFORT, LANES = 0.35, 0.05, 16
LUNGS, PITCH = (7.5, 11), (88, 132)                       # pressure in cm of water; pitch in Hz of an adult reading with the learned melody
_S = {}


def syllables(r, m):
    """Five syllables of the kinds CV, VC and CVC with ordinary durations -> phones, bounds, no words"""
    cons = [p for p in range(1, m.P) if not m.ISV[p]]; vow = [p for p in range(1, m.P) if m.ISV[p]]; no_start, no_end = [m.PID["NG"]], [m.PID[x] for x in ("HH", "W", "Y")]
    typ = _S["mat"].typical; d = lambda p, k: float(np.clip(typ[p] * k * np.exp(r.normal(0, .15)), .055, .28)); ph, du = [0], [.09]
    for i in range(5):
        kind = r.integers(3); on = [r.choice([p for p in cons if p not in no_start])] if kind != 1 else []; co = [r.choice([p for p in cons if p not in no_end])] if kind != 0 else []
        syl = on + [r.choice(vow)] + co; ph += syl; du += [d(p, 1.3) for p in syl]; ph.append(0); du.append(.10 if i < 4 else .12)
    return np.array(ph), np.concatenate([[0], np.cumsum(du)]), None, None


def sentence(r, m, q, slow, longest=3.6):
    """3 to 9 words of real text around an occurrence of plan q, with the reader's own durations, a little slower"""
    M = _S["mat"]; spots = M.exact[q]
    while True:
        i = int(r.choice(spots)); k = M.wd[i]; n = int(r.integers(3, 10)); lo = k - int(r.integers(0, n)); hi = lo + n - 1; a = b = i
        while a > 0 and M.ph[a - 1] >= 0 and (M.wd[a - 1] >= lo or M.ph[a - 1] == 0): a -= 1
        while b < len(M.ph) - 1 and M.ph[b + 1] >= 0 and (0 <= M.wd[b + 1] <= hi or M.ph[b + 1] == 0): b += 1
        while M.ph[a] == 0: a += 1
        while M.ph[b] == 0: b -= 1
        ph = M.ph[a:b + 1]; du = np.where(ph > 0, np.clip(M.du[a:b + 1] * slow, .035, .32), np.clip(M.du[a:b + 1], .03, .30)); wd = M.wd[a:b + 1]
        if k < 0 or du.sum() > longest or len(ph) < 4 or (wd[ph > 0] < 0).any(): continue
        ph = np.concatenate([[0], ph, [0]]); bo = np.concatenate([[0], np.cumsum(np.concatenate([[.10], du, [.14]]))]); where = np.concatenate([[-1], np.where(ph[1:-1] > 0, wd - wd[0], -1), [-1]])
        return ph, bo, where, [str(w) for w in M.words[wd[0]:wd[-1] + 1]]


def _init(listeners, body="adult"):
    import torch; torch.set_num_threads(1)
    import motor as m
    from hear import ears
    from contexts import Material
    _S.update(m=m, ears=ears(listeners, os.getpid()), mat=Material(), body=m.body(body))


def vary(m, pl, L, ph, bo, sigma, r, n=LANES):
    """Every sound of the string gets its own random variation in each of n tries; try 0 is the plan as it is."""
    ix = m.plan_index(ph); S = len(ph); h = None if pl.C is None else m.neighbourhood(pl.C, ph, bo); T = np.empty((n, S, 2, m.NA), np.float32); W = np.empty((n, S, m.NA), np.float32); D = np.empty((n, S, 4), np.float32); Z, cost = [], np.zeros((n, S))
    for s, q in enumerate(ix):
        x = m.pack(pl, q) + (0 if h is None else h[s] @ pl.C["own"][q][:, :m.size(q)]); z = r.normal(size=(n, len(x))); z[0] = 0
        j = 1 + r.permutation(n - 1); k = (n - 1) // 2; z[j[k:2 * k]] = -z[j[:k]]                                                   # variations come in opposite pairs, paired anew for every sound
        vec = x + sigma * z @ L[q].T; T[:, s], W[:, s], D[:, s] = m.unpack(vec, q); Z.append(z)
        out = np.maximum(0, np.abs(vec[:, :2 * m.NA if m.PHONES[q % m.P] in m.GLIDING else m.NA] - .5) - .5).sum(1) * 4
        cost[:, s] = EFFORT * (((T[:, s] - m.REST) ** 2).mean((1, 2)) * 3 + .12 * np.exp(W[:, s]).clip(0, 8).mean(1) + ((D[:, s] / .05) ** 2).mean(1) * .3) + out
    return ix, T, W, D, Z, cost


def weights(n):
    w = np.maximum(0, np.log(n / 2 + .5) - np.log(np.arange(1, n + 1))); return w / w.sum()


def utter(job):
    """One utterance, 16 variations -> for each plan in it: count, pooled direction, pooled square; and scores of try 0"""
    plans, L, sigma, seed, stage, q, opt = job; m, r = _S["m"], np.random.default_rng(seed); anat, tone = _S["body"]; v = m.v; pl = m.Plans(); pl.T, pl.W, pl.D, pl.F, pl.C = plans
    if stage == "syllables": ph, bo, where, words = syllables(r, m)
    elif opt["timing"] == "own": ph, bo, f0, where, words = own(r, m, q)
    else: ph, bo, where, words = sentence(r, m, q, opt["slow"])
    F = int(np.ceil(bo[-1] * v.FPS)); t = np.linspace(0, 1, F)
    if stage == "syllables" or opt["timing"] != "own": f0 = tone * r.uniform(95, 150) * np.exp(-.22 * t + .05 * np.sin(2 * np.pi * (t * bo[-1] * r.uniform(.6, 1.4) + r.uniform())))
    ix, T, W, D, Z, cost = vary(m, pl, L, ph, bo, sigma, r); zh = r.normal(size=(LANES, m.NA)); zh[0] = 0; fade = pl.F * np.exp(opt["habit"] * zh)
    c = m.controls_from(T, W, D, ph, bo, f0, r.uniform(*LUNGS), fade); y = v.synth(c, anat, seeds=np.full(LANES, int(r.integers(1, 1 << 30)))); noise = r.uniform(12, 30); K, R = [], []
    span = None if where is None else [(w, bo[np.where(where == i)[0][0]], bo[np.where(where == i)[0][-1] + 1]) for i, w in enumerate(words)]
    E = _S["ears"]; E = [E[0], E[1 + int(r.integers(len(E) - 1))]] if opt["turns"] else E      # the first listener always, the others take turns
    for e in E:
        k, rd = e.listen(y, ph, bo, noise, span)
        if k is not None: K.append(k)
        if rd is not None: R.append(rd)
    K = np.mean(K, 0); real = ph > 0; S = len(ph); nb = np.zeros((LANES, S)); cnt = np.zeros(S)
    for d in (-1, 1):
        j = np.arange(S) + d; ok = (j >= 0) & (j < S); ok[ok] = real[j[ok]]; nb[:, ok] += K[:, j[ok]]; cnt[ok] += 1
    U = K + NEIGHBOUR * nb / np.maximum(cnt, 1) - cost; read = None
    if R:
        read = np.mean(R, 0); has = where >= 0; U[:, has] += opt["read"] * read[:, where[has]]
    w = weights(LANES - 1); out = {}; steps = []
    for s in range(S):
        o = 1 + np.argsort(-U[1:, s]); z = Z[s][o]; steps.append((L[ix[s]] @ (w @ z)).astype(np.float32)); a = out.setdefault(int(ix[s]), [0, 0, 0, 0.0]); a[0] += 1; a[1] = a[1] + w @ z; a[2] = a[2] + (z * w[:, None]).T @ z; a[3] += float(K[0, s])
    whole = K[:, real].mean(1) + (0 if read is None else opt["read"] * read.mean(1)); zs = zh[1 + np.argsort(-whole[1:])]
    return out, w @ zs, float(K[0][real].mean()), None if read is None else float(read[0].mean()), (ph, bo, ix, steps)


def own(r, m, q):
    """The same kind of text with the rhythm and melody of the learned model, as in real use"""
    if "sp" not in _S:
        from say import Speaker
        _S["sp"] = Speaker(m.Plans())
    M, sp = _S["mat"], _S["sp"]
    while True:
        i = int(r.choice(M.exact[q])); k = M.wd[i]; n = int(r.integers(3, 10)); lo = max(0, k - int(r.integers(0, n))); ws = [str(w) for w in M.words[lo:lo + n]]
        if k < 0: continue
        ph, bo, f0, words, where = sp.score(" ".join(ws) + ".", pitch=_S["body"][1] * r.uniform(*PITCH), speed=r.uniform(.78, 1.05))
        if bo[-1] < 4.2 and len(words) == len(ws): return ph, bo, f0, where, [w["word"] for w in words]


def main():
    listeners, start, out, minutes, workers, stage = sys.argv[1:7]; o = dict(a.split("=") for a in sys.argv[7:]); minutes = float(minutes); workers = int(workers)
    s0, s1 = map(float, o.get("sigma", "0.12,0.04").split(",")); batch = int(o.get("batch", 16)); save = float(o.get("save", 10)); need = int(o.get("need", 5)); part = float(o.get("step", 1)); opt = dict(timing=o.get("timing", "human"), slow=float(o.get("slow", 1.15)), read=float(o.get("read", .7)), habit=float(o.get("habit", .10)), turns=o.get("turns") == "1")
    import motor as m
    os.makedirs(out, exist_ok=True); pl = m.Plans.load(start); was = json.load(open(start))["info"]; k0 = was.get("round", 0); r = np.random.default_rng(int(time.time()) % 1000003)
    if "bend" in o:
        import torch
        R, rate = int(o["bend"].split(",")[0]), float(o["bend"].split(",")[1]); g0 = np.random.default_rng(5)
        if pl.C is None: pl.C = dict(before=g0.normal(0, .5, (m.P, R)).astype(np.float32), after=g0.normal(0, .5, (m.P, R)).astype(np.float32), time=g0.normal(0, .3, R).astype(np.float32), own=np.zeros((2 * m.P, R, 40), np.float32))
        net = {k: torch.nn.Parameter(torch.tensor(x)) for k, x in pl.C.items()}; adam = torch.optim.AdamW([dict(params=[net["own"]], weight_decay=.02), dict(params=[net["before"], net["after"], net["time"]], weight_decay=0)], rate)
    n = [m.size(q) for q in range(2 * m.P)]; L = [np.eye(k) for k in n] if "state" not in o else (lambda d: [d[f"L{q}"] for q in range(2 * m.P)])(np.load(o["state"])); acc = {}; hab = []; used = [q for q in range(1, 2 * m.P) if q != m.P and not (q > m.P and m.ISV[q - m.P])]
    from contexts import Material
    found = Material().exact; used = [q for q in used if len(found[q]) >= 20]
    pool = mp.get_context("spawn").Pool(workers, _init, (listeners, o.get("body", "adult"))); log = open(f"{out}/log.txt", "a"); t0 = time.time(); gen = 0; last = t0; tally = []; credit = {}; spoken = 0.0; k = k0; moves = 0
    say = lambda s: (print(s, flush=True), log.write(s + "\n"), log.flush()); say(f"--- {stage} from {start}, listeners {listeners}, {opt}, sigma {s0} to {s1}, batch {batch}, step {part}, average {o.get('average', 0.95)}, {workers} workers")

    # what is saved is a running average over the last few minutes: single updates are noisy, their average is less so
    avg = pl.copy(); avg.C = pl.C and {k_: x.copy() for k_, x in pl.C.items()}; keep = float(o.get("average", 0.95))

    def write():
        np.savez(f"{out}/state.npz", **{f"L{q}": x for q, x in enumerate(L)})
        avg.save(f"{out}/plans_{k:02d}.json", round=k, stage=f"talk: {stage}", body=o.get("body", "adult"), listeners=listeners, minutes=round((time.time() - t0) / 60, 1), spoken_hours=round(spoken * LANES / 3600, 2), start=start, total_minutes=round(was.get("total_minutes", 0) + (time.time() - t0) / 60, 1), total_spoken_hours=round(was.get("total_spoken_hours", 0) + spoken * LANES / 3600, 2), credit={m.name(q): round(float(np.exp(np.mean(c[-30:]))), 3) for q, c in credit.items()})
    # two utterances always wait in line, so that no worker stands idle while the others finish; a verdict may then belong to plans one update old
    sigma = s0; back = queue.SimpleQueue()
    launch = lambda: pool.apply_async(utter, (((pl.T.copy(), pl.W.copy(), pl.D.copy(), pl.F, pl.C), list(L), sigma, int(r.integers(1 << 60)), stage, int(r.choice(used)), opt),), callback=back.put, error_callback=back.put)
    for _ in range(workers + 2): launch()
    while True:
        fr = (time.time() - t0) / 60 / minutes
        if fr >= 1: break
        sigma = s0 * (s1 / s0) ** fr; pushed = []
        for _ in range(batch):
            got = back.get(); launch()
            if isinstance(got, BaseException): raise got
            res, h, kr, rd, sound = got
            for q, a in res.items():
                b = acc.setdefault(q, [0, 0, 0]); b[0] += a[0]; b[1] = b[1] + a[1]; b[2] = b[2] + a[2]; credit.setdefault(q, []).append(a[3] / a[0])
            hab.append(h); tally.append((kr, rd)); spoken += sound[1][-1]; pushed.append(sound)
        mu = 1 / (weights(LANES - 1) ** 2).sum()
        for q, (c, g, G) in list(acc.items()):
            if c < need: continue
            g, G = g / c, G / c; x = m.pack(pl, q) + part * sigma * L[q] @ g; me = mu * c; cm = min(.4, 2 * (me - 2 + 1 / me) / ((n[q] + 2) ** 2 + me)); C = L[q] @ ((1 - cm) * np.eye(n[q]) + cm * G) @ L[q].T; L[q] = np.linalg.cholesky(C * n[q] / np.trace(C)); moves += 1
            t, w, d = m.unpack(x, q); pl.T[q], pl.W[q], pl.D[q] = t[0], w[0], d[0]; del acc[q]
        if len(hab) >= 48: pl.F = np.clip(pl.F * np.exp(.5 * part * opt["habit"] * np.mean(hab, 0)), .006, .12).astype(np.float32); hab = []
        if "bend" in o:                                                # chain rule: the direction that helped each sound where it stood teaches the table
            for g in adam.param_groups: g["lr"] = rate * min(1, (gen + 1) / 20) * (1 - fr) + 1e-6
            prev, nxt, dur, own, step = [], [], [], [], []
            for ph, bo, ix, st in pushed:
                prev += list(np.append(0, ph[:-1])); nxt += list(np.append(ph[1:], 0)); dur += list(np.clip(np.log(np.maximum(np.diff(bo), .02) / .08), -1.2, 1.2)); own += list(ix); step += [np.pad(x, (0, 40 - len(x))) for x in st]
            hid = torch.tanh(net["before"][torch.tensor(prev)] + net["after"][torch.tensor(nxt)] + torch.tensor(np.array(dur), dtype=torch.float32)[:, None] * net["time"])
            gain = (torch.einsum("sr,srn->sn", hid, net["own"][torch.tensor(own)]) * torch.tensor(np.array(step))).sum() / len(own); adam.zero_grad(); (-gain).backward(); adam.step(); pl.C = {k: x.detach().numpy().copy() for k, x in net.items()}
        for a, b in ((avg.T, pl.T), (avg.W, pl.W), (avg.D, pl.D), (avg.F, pl.F)): a *= keep; a += (1 - keep) * b
        if pl.C is not None: avg.C = {k_: (1 - keep) * x + keep * (avg.C[k_] if avg.C else x) for k_, x in pl.C.items()}
        gen += 1
        if gen % 10 == 0:
            a = np.array([x[0] for x in tally]); b = [x[1] for x in tally if x[1] is not None]; say(f"[{(time.time() - t0) / 60:.1f} min] batch {gen}: sounds understood {np.exp(a.mean()):.3f}" + (f", letters read {np.exp(np.mean(b)):.3f}" if b else "") + f" | spoken {spoken * LANES / 3600:.2f} h, {moves} plan updates, variation {sigma:.3f}"); tally = []
        if time.time() - last > 60 * save: k += 1; write(); last = time.time()
    k += 1; write(); say("weakest: " + " ".join(f"{m.name(q)}:{np.exp(np.mean(c[-30:])):.2f}" for q, c in sorted(credit.items(), key=lambda e: np.mean(e[1][-30:]))[:16])); say("reach of the articulators " + " ".join("%.0f" % (1000 * x) for x in pl.F) + " ms"); pool.terminate()


if __name__ == "__main__":
    main()
