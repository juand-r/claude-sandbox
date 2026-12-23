"""A made-up practice problem with a known answer, to choose the settings of talk.py in seconds instead of hours.

Every plan has a best posture that shifts with the sound before and the sound after. A verdict falls with the squared distance from it,
suffers from the errors of both neighbours, and carries noise. There is no physics and no listener here.
usage: toy.py SIGMA BENDRATE BENDSIZE NOISE UTTERANCES PAIRS [STEP]     PAIRS: 0 independent tries, 1 opposite pairs, 2 opposite pairs drawn anew for every sound
STEP: which part of the way to the recommended plan is taken at each update (1 = all of it)
Printed: the score of the momentary plans during the last 100 utterances, and of the running average of the plans, without noise"""
import sys
import numpy as np, torch
import motor as m, talk
from contexts import Material

torch.set_num_threads(1); sigma, rate, R, noise, N, pairs = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]); part = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0; r = np.random.default_rng(0); Q = 2 * m.P; n = [m.size(q) for q in range(Q)]
lay = np.array([np.arange(40) if n[q] == 40 else np.r_[np.arange(12), np.arange(12), np.arange(12, 28)] for q in range(Q)])         # one layout for all plans: two targets, insistence, timing
found = Material().exact; used = [q for q in range(1, Q) if q != m.P and not (q > m.P and m.ISV[q - m.P]) and len(found[q]) >= 20]; put = lambda a: np.take_along_axis(a, lay, 1)
start = np.full((Q, 40), .5); start[:, 12:28] = 0; start[:, 24:40] = np.where(np.array(n)[:, None] == 40, 0, start[:, 24:40]); best = start + r.normal(0, .15, (Q, 40)); f, g = r.normal(size=(2, m.P, 4)); UL, UR = r.normal(0, .05, (2, Q, 4, 40)); w40 = np.r_[np.full(24, 6.), np.full(16, 1.)]


def world(ix, A, noise=noise):
    ph = ix % m.P; goal = best[ix] + np.einsum("sk,skn->sn", f[np.append(0, ph[:-1])], UL[ix]) + np.einsum("sk,skn->sn", g[np.append(ph[1:], 0)], UR[ix])
    d = ((np.take_along_axis(A, lay[ix][None].repeat(len(A), 0), 2) - np.take_along_axis(goal, lay[ix], 1)) ** 2 * w40).sum(-1); z = d[:, :1] * 0; return -d - .4 * np.c_[z, d[:, :-1]] - .4 * np.c_[d[:, 1:], z] + r.normal(0, noise, d.shape)


def string(): ix = r.choice(used, int(r.integers(12, 28))); ix[0] = 0; return ix


mean = lambda F: np.mean([world(ix, F(ix)[None])[0].mean() for ix in (string() for _ in range(300))]); print("before practice %.2f, best possible without bending %.2f" % (mean(lambda ix: start[ix]), mean(lambda ix: best[ix])))
X = start.copy(); avg = X.copy(); table = None; L = [np.eye(k) for k in n]; acc, val, pushed = {}, [], []; w = talk.weights(15); mu = 1 / (w ** 2).sum()
net = {k: torch.nn.Parameter(torch.tensor(x.astype(np.float32))) for k, x in dict(before=r.normal(0, .5, (m.P, R)), after=r.normal(0, .5, (m.P, R)), own=np.zeros((Q, R, 40))).items()}; adam = torch.optim.AdamW([dict(params=[net["own"]], weight_decay=.02), dict(params=[net["before"], net["after"]], weight_decay=0)], rate)
for t in range(N):
    ix = string(); S = len(ix); ph = ix % m.P; C = {k: x.detach().numpy() for k, x in net.items()}; h = np.tanh(C["before"][np.append(0, ph[:-1])] + C["after"][np.append(ph[1:], 0)]); A = (X[ix] + np.einsum("sr,srn->sn", h, C["own"][ix]))[None].repeat(16, 0); Z = []
    for s, q in enumerate(ix):
        z = r.normal(size=(16, n[q])); z[0] = 0; j = 1 + (r.permutation(15) if pairs == 2 else np.arange(15))
        if pairs: z[j[7:14]] = -z[j[:7]]
        Z.append(z); A[:, s, :n[q]] += sigma * z @ L[q].T
    K = world(ix, A); val.append(K[0].mean()); nb = np.c_[K[:, :1] * 0, K[:, :-1]] + np.c_[K[:, 1:], K[:, :1] * 0]; nb[:, 1:-1] /= 2; U = K + talk.NEIGHBOUR * nb; steps = []
    for s, q in enumerate(ix): z = Z[s][1 + np.argsort(-U[1:, s])]; a = acc.setdefault(q, [0, 0, 0]); a[0] += 1; a[1] = a[1] + w @ z; a[2] = a[2] + (z * w[:, None]).T @ z; steps.append(np.pad(L[q] @ (w @ z), (0, 40 - n[q])))
    pushed.append((ix, steps))
    if t % 16 == 15:
        for q, (c, g_, G) in list(acc.items()):
            if c < 5: continue
            g_, G = g_ / c, G / c; X[q][:n[q]] += part * sigma * L[q] @ g_; me = mu * c; cm = min(.4, 2 * (me - 2 + 1 / me) / ((n[q] + 2) ** 2 + me)); V = L[q] @ ((1 - cm) * np.eye(n[q]) + cm * G) @ L[q].T; L[q] = np.linalg.cholesky(V * n[q] / np.trace(V)); del acc[q]
        cat = lambda F: torch.tensor(np.concatenate([F(i) for i, _ in pushed])); hid = torch.tanh(net["before"][cat(lambda i: np.append(0, i[:-1] % m.P))] + net["after"][cat(lambda i: np.append(i[1:] % m.P, 0))]); own = cat(lambda i: i); st = torch.tensor(np.concatenate([np.array(q) for _, q in pushed]), dtype=torch.float32)
        J = (torch.einsum("sr,srn->sn", hid, net["own"][own]) * st).sum() / len(own); adam.zero_grad(); (-J).backward(); adam.step(); pushed = []
        avg += .05 * (X - avg); now = {k: x.detach().numpy().copy() for k, x in net.items()}; table = now if table is None else {k: .95 * table[k] + .05 * now[k] for k in now}


def final(ix):
    ph = ix % m.P; return avg[ix] + np.einsum("sr,srn->sn", np.tanh(table["before"][np.append(0, ph[:-1])] + table["after"][np.append(ph[1:], 0)]), table["own"][ix])


print(f"sigma {sigma}, table {R} at rate {rate}, noise {noise}, pairs {pairs}, step {part}: after {N} utterances {np.mean(val[-100:]):.2f}; averaged plans {np.mean([world(ix, final(ix)[None], 0)[0].mean() for ix in (string() for _ in range(300))]):.2f}")
