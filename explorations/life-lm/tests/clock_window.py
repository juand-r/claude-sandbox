"""Measure the clock read window of one unit for a given frame size N and counter size k.

The clock glider (latch read) must come after the latest possible latch set of a frame (overflow on
the frame's last data slot, 2N-1) and before the earliest possible set of the next frame (overflow
on slot 0). For each offset (ticks after slot 2N-1, in copy-lane tau) this runs both worst cases
for two cycles in Life (synthetic ROM stream, HashLife) and reports which offsets give exactly the
right latch outputs. Usage: .venv/bin/python tests/clock_window.py N k [lo hi step]
"""
import sys, os, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from multiprocessing import Pool
from machine import *
from hl import hl_run

TAU0 = 3000


def run_case(geo, w, T, xs, off):
    N, H, P = geo.N, geo.H, P_SLOT
    X = lambda j: 2 * N - 2 - 2 * j
    Y = lambda j: 2 * N - 1 - 2 * j
    F = geo.front
    CP = geo.trs['copy']
    parts = dict(F['parts']); parts.update(geo.clock['parts'])
    parts['counter'] = counter_cells(F, 2 ** geo.k - T)
    static = frozenset().union(*parts.values())
    sel = set()
    for j in range(N):
        if w[j] > 0: sel.add(X(j))
        elif w[j] < 0: sel.add(Y(j))
    unused = [s for s in range(2 * N) if s not in sel]
    free = set()
    gl = []
    exp = []
    for c, x in enumerate(xs):
        cnt = sum(x[j] if w[j] > 0 else 1 - x[j] for j in range(N) if w[j] != 0)
        for fr in range(2):
            f = 2 * c + fr
            for j in range(N):
                vx = x[j] if fr == 0 else 1 - x[j]
                for s, v in ((X(j), vx), (Y(j), 1 - vx)):
                    if v:
                        gl.append(tr_delay(geo.R0, TAU0 + f * H + s * P))
            for s in unused:
                gl.append(((1, -1), F['trs']['rom'][1], CP[2] + TAU0 + f * H + s * P + TB_ROM))
            g2 = CP[2] + TAU0 + f * H + (2 * N - 1) * P + off
            gl.append(tr_delay(geo.trs['K'], g2 - geo.trs['clk'][2]))
            set_now = (cnt >= T) if fr == 0 else not (cnt >= T)
            out = geo.trs['O2'] if set_now else geo.trs['P']
            exp.append(tr_delay(out, g2 - geo.trs['G2'][2]))
    for tr in gl:
        gc = glider_at(tr, 0)
        assert not near(gc, static | free, 3), tr
        free |= gc
    Tend = 2 * len(xs) * H + 6000
    gs, rest = find_gliders(hl_run(static | free, Tend), Tend)
    lanes = (geo.trs['P'][1], geo.trs['O2'][1])
    got = sorted(t for t in gs if t[0] == (1, 1) and t[1] in lanes)
    return got == sorted(exp) and rest == static


def worst_cases(N, F, seed):
    rng = random.Random(seed)
    out = []
    for kind in ('late', 'early'):
        w = [0] * N
        support = rng.sample(range(N), F)
        for j in support:
            w[j] = rng.choice((-1, 1))
        jj = 0 if kind == 'late' else N - 1
        if w[jj] == 0:                    # make sure the critical input is in the row
            drop = next(j for j in support if j != jj)
            w[drop] = 0
        w[jj] = -1 if kind == 'late' else 1
        x = [rng.randint(0, 1) for _ in range(N)]
        x[jj] = 0
        cnt = sum(x[j] if w[j] > 0 else 1 - x[j] for j in range(N) if w[j] != 0)
        T = cnt if kind == 'late' else cnt + 1
        if not 1 <= T <= F:
            continue
        out.append((kind, w, T, [x, [rng.randint(0, 1) for _ in range(N)]]))
    return out


_GEO = None


def job(args):
    N, k, off = args
    global _GEO
    if _GEO is None or (_GEO.N, _GEO.k) != (N, k):
        _GEO = Geometry(N, k)
    res = {}
    for seed in (1, 2, 3):
        for kind, w, T, xs in worst_cases(N, 2 ** k, seed):
            res.setdefault(kind, True)
            res[kind] &= run_case(_GEO, w, T, xs, off)
    return off, res


if __name__ == '__main__':
    N, k = int(sys.argv[1]), int(sys.argv[2])
    lo, hi, step = (int(v) for v in sys.argv[3:6]) if len(sys.argv) > 5 else (0, 1000, 20)
    with Pool(4) as pool:
        out = pool.map(job, [(N, k, off) for off in range(lo, hi + 1, step)])
    good = [off for off, r in out if r and all(r.values())]
    for off, r in out:
        print(off, ' '.join('%s:%s' % (kk, 'ok' if v else '--') for kk, v in sorted(r.items())))
    # longest run of consecutive good offsets
    best, cur = [], []
    for off, r in out:
        if r and all(r.values()):
            cur.append(off)
            if len(cur) > len(best):
                best = list(cur)
        else:
            cur = []
    print('N=%d k=%d window (longest clean run): %s..%s' % (N, k, best[0] if best else None, best[-1] if best else None))
