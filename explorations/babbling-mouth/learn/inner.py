"""An inner model: the mouth learns to predict how its own movements will sound, and then practises in its imagination.

Practice aloud (talk.py) sees only whether one variation was better than another. The inner model is a network that turns movements into the sound
spectrum that the small listener hears. It learns from the mouth's own sounds. Because the model and the listener are both networks, one can compute
in which direction every plan has to move to be understood better, for many imagined sentences at once. This is the "distal teacher" of Jordan and Rumelhart (1992).
No sound of the final voice comes from this network: it only gives advice, and the advice is tested aloud, with the real physics.

usage: inner.py listen PLANS.json OUT_DIR MINUTES SEED [sigma=0.02,0.25 body=adult teachers=big.pt,big2.pt song=Alto]     speak varied sentences, keep movements and spectra,
                                                      and what the large listeners heard if they are given (one core)
       inner.py learn DIR[,DIR] MODEL.pt MINUTES THREADS [from=MODEL.pt width=384]     learn to predict the spectra
       inner.py standin DIR[,DIR] LISTENER.pt OUT.pt MINUTES THREADS [rate=0.001]     a copy of the small listener learns to answer like the large ones when the mouth speaks;
                                                      it hears spectra, so it can stand in for them in the imagination
       inner.py imagine MODEL.pt LISTENER.pt[,LISTENER.pt] PLANS.json OUT.json MINUTES THREADS [rate=0.003 batch=32 pull=0.02 bend=16 jitter=0.04]     practise in the imagination
       inner.py check MODEL.pt LISTENER.pt PLANS.json SENTENCES [sigma=0.08 truth=big.pt,big2.pt]     does the imagination know which variation will be understood better?"""
import glob, json, math, os, sys, time, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../speak"]
import numpy as np, torch, torch.nn as nn
import motor as m, talk
from ears import logmel, to16k, NMEL
from motor import v

SIDE = 32                                      # frames of 5 ms added on both sides of an utterance; the network looks 160 ms to each side
QUIET = math.log(1e-8)                         # the lowest value of logmel
CENTRE = np.array([.5] * 12 + [0, 0], np.float32); SCALE = np.array([2.] * 12 + [1.5, .12], np.float32)
option = lambda a: dict(x.split("=") for x in a)


def features(c):
    """Controls [..., NCTL] -> network input: positions around 0, pitch as a logarithm, pressure"""
    c = np.array(c, np.float32); c[..., v.IDX["F0"]] = np.log(np.maximum(c[..., v.IDX["F0"]], 40) / 120); return ((c - CENTRE) * SCALE).astype(np.float32)


def material(o):
    """What is practised: sentences in the learned rhythm in one of the bodies (body=), or phrases sung by one part of the choir (song=).
    -> anatomy, natural pitch relative to the adult, and a function that gives phones, bounds, pitch, lung pressure and, for songs, extras (rehearse.py)"""
    if "song" in o: sys.path.insert(0, HERE + "/../sing"); from rehearse import Rehearsal; R = Rehearsal(o["song"]); return R.anat, 1., R.phrase
    from contexts import Material
    body = m.body(o.get("body", "adult")); talk._S.update(m=m, mat=Material(), body=body); used = [q for q in range(1, 2 * m.P) if q != m.P and len(talk._S["mat"].exact[q]) >= 20]
    return *body, lambda r: (*talk.own(r, m, int(r.choice(used)))[:3], r.uniform(*talk.LUNGS), None)


def controls(T, W, D, ph, bo, f0, lungs, fade, extra=None):
    """motor.controls_from, and what a song adds: its own lung pressure and opening of the folds, and diphthongs that are held before they move"""
    if extra is None: return m.controls_from(T, W, D, ph, bo, f0, lungs, fade)
    T = T.copy(); T[:, extra["held"], 1] = T[:, extra["held"], 0]; c = m.controls_from(T, W, D, ph, bo, f0, lungs, fade); c[:, :, m.GLO] += extra["folds"]; c[:, :, v.IDX["PLU"]] = extra["lungs"]; return c


def listen(plans, out, minutes, seed, *opt):
    """Sentences in the learned rhythm, each spoken 16 times with every sound varied, as in talk.py but with small and large variations"""
    o = option(opt); lo, hi = map(float, o.get("sigma", "0.02,0.25").split(",")); r = np.random.default_rng(int(seed)); pl = m.Plans.load(plans); anat, tone, draw = material(o); os.makedirs(out, exist_ok=True); torch.set_num_threads(1); L = [np.eye(m.size(q)) for q in range(2 * m.P)]; t0 = time.time(); X, Y, N, k = [], [], [], 0; Pr, Lev = [], []
    if "teachers" in o: import hear; E = [hear.BigEar(f, int(seed), letters=False) for f in o["teachers"].split(",")]

    def write():
        nonlocal X, Y, N, k, Pr, Lev
        np.save(f"{out}/{seed}_{k}_x.npy", np.concatenate(X).astype(np.float16)); np.save(f"{out}/{seed}_{k}_y.npy", np.concatenate(Y).astype(np.float16)); np.save(f"{out}/{seed}_{k}_n.npy", np.array(N)); print(f"[{(time.time() - t0) / 60:.1f} min] part {k}: {sum(map(len, Y)) / 360000:.2f} h", flush=True); X, Y, N = [], [], []
        if Pr: np.save(f"{out}/{seed}_{k}_p.npy", np.concatenate(Pr).astype(np.float16)); np.save(f"{out}/{seed}_{k}_l.npy", np.array(Lev)); Pr, Lev = [], []
        k += 1
    while time.time() - t0 < 60 * float(minutes):
        sigma = lo * (hi / lo) ** r.uniform(); ph, bo, f0, lungs, extra = draw(r)
        if "song" not in o and r.uniform() < .25:                              # a quarter of the sentences with the timing of a human reader and a simple falling melody
            ph, bo, *_ = talk.sentence(r, m, int(r.integers(1, m.P)), 1.15); t = np.linspace(0, 1, int(np.ceil(bo[-1] * v.FPS))); f0 = tone * r.uniform(85, 150) * np.exp(-.25 * t)
        ix, T, W, D, Z, _ = talk.vary(m, pl, L, ph, bo, sigma, r); fade = pl.F * np.exp(.15 * r.normal(size=(16, m.NA))); c = controls(T, W, D, ph, bo, f0, lungs, fade, extra)
        y = v.synth(c, anat, seeds=r.integers(1, 1 << 30, 16)); F = c.shape[1] // 2; S = logmel(to16k(y))[:, :, :F].transpose(1, 2).numpy()
        for a, b in zip(features(c[:, :2 * F]), S): X.append(a); Y.append(b); N.append(F)                                  # one frame of sound for two frames of movement
        if "teachers" in o:                                                    # the two take turns; 20 ms frames, as many as fit: F // 2 for each utterance
            lev = float(r.uniform(12, 30)); lp, _ = E[int(r.integers(len(E)))].run(y, lev, False); lp = np.concatenate([lp, np.repeat(lp[:, -1:], 4, 1)], 1)[:, :F // 2]; assert lp.shape[1] == F // 2; Pr += list(lp); Lev += [lev] * 16
        if sum(map(len, Y)) > 360000: write()
    if Y: write()


class Block(nn.Module):
    def __init__(self, c, d):
        super().__init__(); self.b1, self.c1, self.b2, self.c2 = nn.BatchNorm1d(c), nn.Conv1d(c, c, 3, padding=d, dilation=d), nn.BatchNorm1d(c), nn.Conv1d(c, c, 1)

    def forward(self, x): return x + self.c2(torch.relu(self.b2(self.c1(torch.relu(self.b1(x))))))


class Inner(nn.Module):
    """Movements [B, NCTL, 2F] at 200 a second -> log-mel spectrum [B, NMEL, F] at 100 a second"""
    def __init__(self, c=384, dil=(1, 2, 1, 2, 1, 4, 1, 2)):
        super().__init__(); self.width = c; self.front = nn.Sequential(nn.Conv1d(v.NCTL, 256, 1), nn.ReLU(), nn.Conv1d(256, 256, 1), nn.ReLU(), nn.Conv1d(256, c, 6, stride=2, padding=2)); self.body = nn.Sequential(*[Block(c, d) for d in dil]); self.out = nn.Sequential(nn.BatchNorm1d(c), nn.ReLU(), nn.Conv1d(c, NMEL, 1))
        nn.init.constant_(self.out[2].bias, -8.)

    def forward(self, x): return self.out(self.body(self.front(x)))


def loudness(y):
    """The level of the loud frames, per band, as in hear.Ear: y [B, NMEL, F] -> [B, 1, 1]"""
    e = torch.logsumexp(y, 1); return (e.topk(max(1, e.shape[1] // 5), 1).values.mean(1) - math.log(NMEL))[:, None, None]


class Heap:
    """All kept utterances; crops are drawn at random, and the silence around an utterance belongs to it"""
    def __init__(self, dirs, last=None):
        P = [f[:-6] for d in dirs.split(",") for f in sorted(glob.glob(d + "/*_x.npy"))]; self.X, self.Y = [np.load(p + "_x.npy", mmap_mode="r") for p in P], [np.load(p + "_y.npy", mmap_mode="r") for p in P]; self.U = []
        g = []                                                                     # one sentence in forty is kept for testing, chosen by its name, so that it stays the same whatever else is in the heap
        for k, p in enumerate(P): n = np.load(p + "_n.npy"); e = np.cumsum(n); self.U += [(k, int(b - a), int(a)) for a, b in zip(n, e)]; short = "/".join(p.split("/")[-3:]); g += [zlib.crc32(f"{short} {i // 16}".encode()) % 40 == 0 for i in range(len(n))]
        self.U = np.array(self.U); g = np.array(g); self.test, self.train = np.where(g)[0], np.where(~g)[0]; self.folders = {}
        for p, y in zip(P, self.Y): d = "/".join(p.split("/")[-3:-1]); self.folders[d] = self.folders.get(d, 0) + len(y) / 360000                                       # hours in every folder
        print(f"{len(self.U)} utterances, {sum(self.folders.values()):.1f} h; {len(self.test)} kept for testing", flush=True)

    def one(self, u, T, r):
        k, a, F = self.U[u]; H = SIDE // 2; s = int(r.integers(-H, max(1, F + H - T + 1))); i = np.clip(np.arange(2 * s, 2 * (s + T)), 0, 2 * F - 1); x = self.X[k][2 * a + i[0]:2 * a + i[-1] + 1][i - i[0]]; y = np.full((T, NMEL), QUIET, np.float32); lo, hi = max(0, s), min(F, s + T); y[lo - s:hi - s] = self.Y[k][a + lo:a + hi]; return x, y

    def batch(self, ids, T, r): q = [self.one(u, T, r) for u in ids]; return tuple(torch.from_numpy(np.stack(z).astype(np.float32)).transpose(1, 2) for z in zip(*q))


def room(y, decibel, g=None):
    """The same spectrum in a room that is not silent, brought to the listener's level, as in hear.Ear. decibel [B]: how far the noise is below the voice"""
    from net import normalise
    tilt = torch.linspace(1., -1., y.shape[1])[None, :, None]; return normalise(torch.logaddexp(y, loudness(y) - decibel[:, None, None] * .2303 + tilt + .4 * torch.randn(y.shape, generator=g)))


def misfit(p, y):
    """Mean error of the spectrum in units of 10 dB, where the listener could hear it: 36 dB below the voice the room is louder; the edges of a crop are not judged"""
    fl = loudness(y) - 36 * .2303; e = (torch.logaddexp(p, fl) - torch.logaddexp(y, fl))[:, :, SIDE // 2:-SIDE // 2] / 2.303; return e.abs().mean(), e


def learn(dirs, path, minutes, threads, *opt):
    o = option(opt); torch.set_num_threads(int(threads)); H = Heap(dirs); net = Inner(int(o.get("width", 384))); r = np.random.default_rng(int(time.time()) % 99991); minutes = float(minutes); top = 2e-3; heard = dict(H.folders)
    if "from" in o: d = torch.load(o["from"], weights_only=False); net = Inner(d["width"]); net.load_state_dict(d["state"]); top = 7e-4; heard = {**d["heard"], **heard}        # everything that this network has ever learned from
    print(sum(p.numel() for p in net.parameters()), "weights", flush=True); adam = torch.optim.AdamW(net.parameters(), top, weight_decay=.01); rt = np.random.default_rng(0); test = [H.batch(rt.choice(H.test, 64), 160, rt) for _ in range(6)]; t0 = time.time(); step, run = 0, 0.

    def check():
        net.eval(); E = []
        with torch.no_grad(), torch.autocast("cpu", dtype=torch.bfloat16): E = [misfit(net(x).float(), y)[1] for x, y in test]
        net.train(); e = torch.cat(E); return 10 * e.abs().mean().item(), 1 - (e ** 2).mean().item() / spread
    Q = torch.cat([torch.logaddexp(y, loudness(y) - 36 * .2303)[:, :, SIDE // 2:-SIDE // 2] / 2.303 for _, y in test]); spread = Q.var(0).mean().item()
    while (fr := (time.time() - t0) / 60 / minutes) < 1:
        for g in adam.param_groups: g["lr"] = top * min(1, (step + 1) / 200) * .5 * (1 + math.cos(math.pi * fr)) + 1e-6
        x, y = H.batch(r.choice(H.train, 48), 160, r)
        with torch.autocast("cpu", dtype=torch.bfloat16): p = net(x)
        l, _ = misfit(p.float(), y); adam.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.); adam.step(); run = .98 * run + .02 * l.item(); step += 1
        if step % 200 == 0: e, c = check(); print(f"[{(time.time() - t0) / 60:.1f} min] step {step}, {step * 48 * 160 / 360000:.1f} h, training error {10 * run / (1 - .98 ** step):.2f} dB; new sentences {e:.2f} dB, {100 * c:.1f}% of the variance explained", flush=True); torch.save(dict(state=net.state_dict(), width=net.width, heard=heard, hours=sum(heard.values())), path)
    torch.save(dict(state=net.state_dict(), width=net.width, heard=heard, hours=sum(heard.values())), path)


class Lessons(Heap):
    """Crops of 1.6 s with what a large listener heard in them, every 20 ms"""
    def __init__(self, dirs):
        super().__init__(dirs); P = [f[:-6] for d in dirs.split(",") for f in sorted(glob.glob(d + "/*_x.npy"))]; self.P, self.lev, self.at = [np.load(p + "_p.npy", mmap_mode="r") for p in P], np.concatenate([np.load(p + "_l.npy") for p in P]), np.concatenate([np.r_[0, np.cumsum(np.load(p + "_n.npy") // 2)[:-1]] for p in P])

    def pull(self, ids, r, T=160):
        Y, Q, M = np.full((len(ids), T, NMEL), QUIET, np.float32), np.zeros((len(ids), T // 2, m.P), np.float32), np.zeros((len(ids), T // 2), np.float32)
        for i, u in enumerate(ids): k, a, F = self.U[u]; s = 2 * int(r.integers(0, max(1, (F - T) // 2 + 1))); n = min(T, F - s); Y[i, :n] = self.Y[k][a + s:a + s + n]; h = min(T // 2, F // 2 - s // 2); b = self.at[u] + s // 2; Q[i, :h] = self.P[k][b:b + h]; M[i, :h] = 1
        return torch.from_numpy(Y).transpose(1, 2), torch.from_numpy(Q), torch.from_numpy(M), torch.tensor(self.lev[ids], dtype=torch.float32)


def standin(dirs, listener, out, minutes, threads, *opt):
    from net import Listener
    o = option(opt); torch.set_num_threads(int(threads)); H = Lessons(dirs); d = torch.load(listener, weights_only=False); net = Listener(d["ch"]); net.load_state_dict(d["state"]); top = float(o.get("rate", 1e-3)); adam = torch.optim.AdamW(net.parameters(), top, weight_decay=.01); r = np.random.default_rng(int(time.time()) % 99991); rt = np.random.default_rng(0); test = [H.pull(rt.choice(H.test, 64), rt) for _ in range(6)]; t0 = time.time(); minutes = float(minutes); step = 0

    def gap(y, q, k, lev, g=None):
        with torch.autocast("cpu", dtype=torch.bfloat16): z = net(room(y, lev, g))
        z = z.float(); z = .25 * z[:, :, ::2] + .75 * z[:, :, 1::2]; q = torch.log_softmax(q, 2); s = torch.log_softmax(z, 1).transpose(1, 2); return ((q.exp() * (q - s)).sum(2) * k).sum() / k.sum(), ((q.argmax(2) == s.argmax(2)) * k).sum() / k.sum()      # the first of the large listeners' frames is centred at 12.5 ms

    def check():
        net.eval(); g = torch.Generator().manual_seed(3)
        with torch.no_grad(): e = [gap(*t, g) for t in test]
        net.train(); return np.mean([a.item() for a, _ in e]), np.mean([b.item() for _, b in e])
    print("before: distance %.3f, same answer %.3f" % check(), flush=True)
    while (fr := (time.time() - t0) / 60 / minutes) < 1:
        for p in adam.param_groups: p["lr"] = top * min(1, (step + 1) / 100) * .5 * (1 + math.cos(math.pi * fr)) + 1e-6
        l, _ = gap(*H.pull(r.choice(H.train, 64), r)); adam.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 2.); adam.step(); step += 1
        if step % 200 == 0: print(f"[{(time.time() - t0) / 60:.1f} min] step {step}: distance %.3f, same answer %.3f" % check(), flush=True); torch.save(dict(state=net.state_dict(), ch=d["ch"], step=step), out)
    print("after: distance %.3f, same answer %.3f" % check(), flush=True); torch.save(dict(state=net.state_dict(), ch=d["ch"], step=step), out)


if __name__ == "__main__":
    dict(listen=listen, learn=learn, standin=standin, imagine=lambda *a: __import__("imagine").main(*a), check=lambda *a: __import__("imagine").check(*a))[sys.argv[1]](*sys.argv[2:])
