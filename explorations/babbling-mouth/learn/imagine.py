"""Practice in the imagination: the plans are improved by gradient descent through the inner model (inner.py) and a listener.

Mind holds the plans as trainable numbers and repeats the way from sounds to movements of motor.py in a form that can be differentiated
(tests/test_mind.py compares the two). Called by: inner.py imagine ..."""
import math, os, sys, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as tf
import motor as m, talk
from inner import Inner, SCALE, SIDE, option, room, material, controls
from motor import v
from net import Listener

GL = np.array([m.PHONES[q % m.P] in m.GLIDING for q in range(2 * m.P)])
VEL = v.IDX["VEL"]
# where the parts of a packed plan live: rows are first target, second target, insistence, timing (see motor.pack)
AT = [np.where(GL[:, None], a, b) for a, b in ((np.arange(12), np.arange(12)), (np.arange(12, 24), np.arange(12)), (np.arange(24, 36), np.arange(12, 24)), (np.arange(36, 40), np.arange(24, 28)))]


class Mind(nn.Module):
    def __init__(self, pl, R=16):
        super().__init__(); x = np.zeros((2 * m.P, 40), np.float32)
        for q in range(2 * m.P): x[q, :m.size(q)] = m.pack(pl, q)
        g = np.random.default_rng(5 if pl.C is None else 6); C = pl.C or dict(before=np.zeros((m.P, 0)), after=np.zeros((m.P, 0)), time=np.zeros(0), own=np.zeros((2 * m.P, 0, 40))); n = max(0, R - len(C["time"]))
        C = dict(before=np.concatenate([C["before"], g.normal(0, .5, (m.P, n))], 1), after=np.concatenate([C["after"], g.normal(0, .5, (m.P, n))], 1), time=np.concatenate([C["time"], g.normal(0, .3, n)]), own=np.concatenate([C["own"], np.zeros((2 * m.P, n, 40))], 1))      # a larger bending table starts as the old one
        self.x = nn.Parameter(torch.tensor(x)); self.fade = nn.Parameter(torch.tensor(np.log(pl.F))); self.C = nn.ParameterDict({k: nn.Parameter(torch.tensor(np.asarray(C[k], np.float32))) for k in ("before", "after", "time", "own")})
        self.at = [torch.tensor(a) for a in AT]; self.ker = torch.tensor(m._KER, dtype=torch.float32)[None, None].repeat(m.NA, 1, 1); self.register_buffer("used", torch.tensor(np.arange(40)[None] < np.array([m.size(q) for q in range(2 * m.P)])[:, None], dtype=torch.float32))

    def plans(self):
        """-> motor.Plans"""
        q = m.Plans(); x = self.x.detach().numpy().astype(np.float64)
        for i in range(2 * m.P): t, w, d = m.unpack(x[i, :m.size(i)], i); q.T[i], q.W[i], q.D[i] = t[0], w[0], d[0]
        q.F = np.exp(self.fade.detach().numpy()).astype(np.float32); q.C = {k: p.detach().numpy().copy() for k, p in self.C.items()}; return q

    def forward(self, b, jitter=0.):
        """b: a batch from gather() -> movements [B, F, NA] and the packed plan of every sound [B, S, 40]. jitter: every plan is missed a little, by chance,
        so that only plans count which still work when they are not hit exactly"""
        h = torch.tanh(self.C["before"][b["prev"]] + self.C["after"][b["next"]] + b["dur"][..., None] * self.C["time"]); x = self.x[b["ix"]] + torch.einsum("bsr,bsrn->bsn", h, self.C["own"][b["ix"]])
        if jitter: x = x + jitter * torch.randn_like(x)
        t0, t1, w, d = (torch.gather(x, 2, a[b["ix"]]) for a in self.at); t1 = torch.where(b["held"][..., None] > 0, t0, t1); t0, t1, w, d = t0.clamp(-.05, 1.05), t1.clamp(-.05, 1.05), torch.exp(3 * w.clamp(-1.2, 1.2)) * b["real"][..., None], .05 * d.clamp(-1.2, 1.2)
        t, on, off = b["t"], b["on"], b["off"]; a_on, g_on = on + d[..., 0], on + d[..., 2]; a_off, g_off = torch.maximum(off + d[..., 1], a_on + .01), torch.maximum(off + d[..., 3], g_on + .01)
        away = lambda p, q: torch.relu(torch.maximum(p[..., None] - t, t - q[..., None])); out = torch.stack([away(a_on, a_off)] * m.GLO + [away(g_on, g_off)], -1)                      # [B, S, F, NA]
        k = w[:, :, None] * torch.exp(-out / torch.exp(self.fade)) + 1e-9 * b["real"][..., None, None]; goal = t0[:, :, None] + (t1 - t0)[:, :, None] * b["ramp"][..., None]; y = ((k * goal).sum(1) / k.sum(1)).transpose(1, 2)
        y = tf.conv1d(tf.pad(y, (6, 6), mode="replicate"), self.ker, groups=m.NA).transpose(1, 2); return torch.cat([y[:, :, :m.GLO], y[:, :, m.GLO:] + b["folds"][..., None]], 2), x


def gather(U):
    """Utterances (phones, bounds, pitch, pressure, extras of a song or None) -> padded tensors"""
    B, S, F = len(U), max(len(u[0]) for u in U), max(len(u[2]) for u in U); F += F % 2; z = lambda *s: np.zeros((B,) + s, np.float32); I = lambda: np.zeros((B, S), np.int64); ix, ph, pr, nx = I(), I(), I(), I(); du, on, off, real, sound = z(S), z(S), z(S), z(S), z(S); f0, pl, folds, held = z(F), z(F), z(F), z(S); mid = z(S, F // 2)
    on += 1e3; off += 1e3 + 1
    for i, (p, bo, f, lev, extra) in enumerate(U):
        n = len(p); ph[i, :n] = p; ix[i, :n] = m.plan_index(p); pr[i, 1:n] = p[:-1]; nx[i, :n - 1] = p[1:]; du[i, :n] = np.clip(np.log(np.maximum(np.diff(bo), .02) / .08), -1.2, 1.2); on[i, :n], off[i, :n] = bo[:-1], bo[1:]; real[i, :n] = 1; sound[i, :n] = p > 0
        f0[i] = np.r_[f, np.full(F - len(f), f[-1])]; pl[i, :len(f)] = m.breath(bo, list(p), len(f), lev) if extra is None else extra["lungs"]
        if extra is not None: folds[i, :len(f)] = extra["folds"]; held[i, :n] = extra["held"]
        for s in range(n):                                                      # the frames of 10 ms in the middle of the sound, as in hear.credit
            a, e = bo[s], bo[s + 1]; j0 = int(np.ceil((a + .25 * (e - a) - .005) / .01)); j1 = int(np.floor((a + .9 * (e - a) - .005) / .01)) + 1
            if j1 <= j0: j0 = int(round(((a + e) / 2 - .005) / .01)); j1 = j0 + 1
            j0, j1 = max(0, min(j0, F // 2 - 1)), max(1, min(j1, F // 2)); mid[i, s, j0:j1] = 1 / (j1 - j0)
    t = (np.arange(F, dtype=np.float32) + .5) / v.FPS; q = np.clip(((t - on[..., None]) / (off - on)[..., None] - .3) / .45, 0, 1); d = dict(ix=ix, ph=ph, prev=pr, next=nx, dur=du, on=on, off=off, real=real, sound=sound, f0=(np.log(np.maximum(f0, 40) / 120)) * SCALE[12], plu=pl * SCALE[13], mid=mid, folds=folds, held=held, t=t, ramp=q * q * (3 - 2 * q))
    return {k: torch.from_numpy(np.asarray(x, x.dtype if x.dtype == np.int64 else np.float32)) for k, x in d.items()}


def expect(net, c, b):
    """Movements -> the spectrum that the inner model expects [B, NMEL, F/2]"""
    x = torch.cat([(c - .5) * 2, b["f0"][..., None], b["plu"][..., None]], 2).transpose(1, 2); x = tf.pad(x, (SIDE, SIDE), mode="replicate")
    with torch.autocast("cpu", dtype=torch.bfloat16): y = net(x)
    return y.float()[:, :, SIDE // 2:-(SIDE // 2)]


def verdicts(ears, y, b, g, noise=(12, 30)):
    """The spectrum in a noisy room, judged by the listeners -> log probability of every intended sound [B, S], as in hear.Ear and hear.credit"""
    z = room(y, torch.empty(len(y)).uniform_(*noise, generator=g), g); K = []
    for e in ears:
        with torch.autocast("cpu", dtype=torch.bfloat16): o = e(z)
        p = torch.softmax(o.float(), 1); K.append(torch.log((p.gather(1, b["ph"][..., None].expand(-1, -1, p.shape[2])) * b["mid"]).sum(2) + 1e-6))
    return torch.stack(K).mean(0)


PALATE = 0.15                                                          # cost of a wide open soft palate, the same for all 40 sounds: between breaths, speakers keep it raised


def effort(x, b):
    """The cost of extreme postures, as in talk.vary, and of an open soft palate. The listeners hardly mind a vowel spoken through the nose, because no two English words differ by it.
    A person would mind. The cost does not say which sounds need the nose: those have to be worth it."""
    rest = torch.tensor(m.REST); T0, T1, W, D = (torch.gather(x, 2, torch.tensor(a)[b["ix"]]) for a in AT); out = lambda t: torch.relu((t - .5).abs() - .5).sum(2) * 4
    return talk.EFFORT * (1.5 * (((T0 - rest) ** 2).mean(2) + ((T1 - rest) ** 2).mean(2)) + .12 * torch.exp(3 * W).clamp(max=8).mean(2) + .3 * (D ** 2).mean(2)) + .5 * (out(T0) + out(T1)) + PALATE * (torch.relu(T0[..., VEL] - .1) + torch.relu(T1[..., VEL] - .1)) / 2


def load(model, listeners):
    d = torch.load(model, weights_only=False); net = Inner(d["width"]).eval(); net.load_state_dict(d["state"]); ears = []
    for f in listeners.split(","): d = torch.load(f, weights_only=False); e = Listener(d["ch"]).eval(); e.load_state_dict(d["state"]); ears.append(e)
    [p.requires_grad_(False) for n in [net] + ears for p in n.parameters()]; d = torch.load(model, weights_only=False); net.hours = d["hours"]; return net, ears


def check(model, listeners, plans, n, *opt):
    """Does the imagination know which variation will be understood better? n sentences, each spoken 16 times with every sound varied, judged by the same
    listeners once from the real sound and once from the imagined spectrum; with truth, the real sound is judged by those listeners instead. Printed: correlation over all sounds, and over the variations of the same sound."""
    from ears import logmel, to16k
    o = option(opt); net, ears = load(model, listeners); truth = __import__("hear").ears(o["truth"]) if "truth" in o else None; anat, _, draw = material(o); r = np.random.default_rng(12345); pl = m.Plans.load(plans); L = [np.eye(m.size(q)) for q in range(2 * m.P)]; A, B_, C_, D_ = [], [], [], []
    for _ in range(int(n)):
        ph, bo, f0, lev, extra = draw(r); ix, T, W, D, Z, _ = talk.vary(m, pl, L, ph, bo, float(o.get("sigma", .08)), r); c = controls(T, W, D, ph, bo, f0, lev, pl.F, extra); y = v.synth(c, anat, seeds=r.integers(1, 1 << 30, 16)); b = gather([(ph, bo, f0, lev, extra)]); F = b["mid"].shape[2]
        S = logmel(to16k(y))[:, :, :F]; S = tf.pad(S, (0, F - S.shape[2]), value=-18.42); X = torch.tensor(np.concatenate([c, np.repeat(c[:, -1:], 2 * F - c.shape[1], 1)], 1)[:, :, :m.NA]); b = {k: (x if k == "t" else x.expand(16, *x.shape[1:])) for k, x in b.items()}; g = torch.Generator()
        with torch.no_grad(): g.manual_seed(7); k0 = verdicts(ears, S, b, g).numpy()[:, ph > 0] if not truth else np.mean([e.listen(y, ph, bo, 20)[0] for e in truth], 0)[:, ph > 0]; g.manual_seed(7); k1 = verdicts(ears, expect(net, X, b), b, g).numpy()[:, ph > 0]
        A.append(k0.ravel()); B_.append(k1.ravel()); C_.append((k0 - k0.mean(0)).ravel()); D_.append((k1 - k1.mean(0)).ravel())
    A, B_, C_, D_ = map(np.concatenate, (A, B_, C_, D_)); print("real %.3f, imagined %.3f (geometric means); correlation over all sounds %.2f; between variations of the same sound %.2f (spread %.2f real, %.2f imagined)" % (np.exp(A.mean()), np.exp(B_.mean()), np.corrcoef(A, B_)[0, 1], np.corrcoef(C_, D_)[0, 1], C_.std(), D_.std()))


def main(model, listeners, start, out, minutes, threads, *opt):
    o = option(opt); torch.set_num_threads(int(threads)); minutes, rate, B, pull = float(minutes), float(o.get("rate", .003)), int(o.get("batch", 32)), float(o.get("pull", .02)); jitter = float(o.get("jitter", .04)); import json
    net, ears = load(model, listeners)
    *_, draw = material(o); r = np.random.default_rng(int(time.time()) % 99991); g = torch.Generator().manual_seed(1)
    pl = m.Plans.load(start); was = json.load(open(start))["info"]; mind = Mind(pl, int(o.get("bend", 16))); first = [p.detach().clone() for p in mind.parameters()]; adam = torch.optim.Adam(mind.parameters(), rate, betas=(.9, .99)); mean = [p.detach().clone() for p in mind.parameters()]; t0 = time.time(); step, pool, tally = 0, [], []
    x0, own0 = mind.x.detach().clone(), mind.C["own"].detach().clone()
    while (fr := (time.time() - t0) / 60 / minutes) < 1:
        if not pool:                                                               # sentences of similar length together
            U = [draw(r) for _ in range(8 * B)]; U.sort(key=lambda u: len(u[2])); pool = [U[i:i + B] for i in range(0, len(U), B)]; r.shuffle(pool)
        b = gather(pool.pop())
        for q in adam.param_groups: q["lr"] = rate * min(1, (step + 1) / 20) * .5 * (1 + math.cos(math.pi * fr)) + 1e-6
        c, x = mind(b, jitter); K = verdicts(ears, expect(net, c, b), b, g); n = b["sound"].sum(); good = (K * b["sound"]).sum() / n; stay = (((mind.x - x0) ** 2 * mind.used).sum() / mind.used.sum() + ((mind.C["own"] - own0) ** 2 * mind.used[:, None]).sum() / mind.used.sum()) / .01
        loss = -good + (effort(x, b) * b["real"]).sum() / n + pull * stay; adam.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(mind.parameters(), 1.); adam.step(); step += 1; tally.append(good.item())
        with torch.no_grad(): [a.mul_(.98).add_(p, alpha=.02) for a, p in zip(mean, mind.parameters())]
        if step % 20 == 0: print(f"[{(time.time() - t0) / 60:.1f} min] step {step}: imagined sentences understood {math.exp(np.mean(tally)):.3f}, moved {stay.item() ** .5 * .1:.3f}", flush=True); tally = []
    with torch.no_grad(): [p.copy_(a) for a, p in zip(mean, mind.parameters())]
    mind.plans().save(out, **{**was, "round": was.get("round", 0) + 1, "stage": "imagined sentences", "start": start, "model_hours": round(net.hours, 2), "imagined_minutes": round(was.get("imagined_minutes", 0) + minutes, 1), "imagined_sentences": was.get("imagined_sentences", 0) + step * B}); print(out)
