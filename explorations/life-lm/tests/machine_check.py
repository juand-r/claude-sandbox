"""Whole-machine check: compile a random dense +-1 network, assemble the Life pattern, run it with
HashLife, decode every frame that passes the return path's SW leg, and compare with the exact
integer network. Usage: .venv/bin/python tests/machine_check.py [steps] [seed]
"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
from compiler import Compiled


def random_net(N, seed, F=None):
    """Random ternary network with exactly F nonzeros (+-1) per row (F = N: dense) and thresholds
    that keep the hardware threshold T in [1, F]."""
    rng = np.random.default_rng(seed)
    F = N if F is None else F
    W = np.zeros((N, N), dtype=int)
    for i in range(N):
        cols = rng.choice(N, size=F, replace=False)
        W[i, cols] = rng.choice([-1, 1], size=F)
    neg = (W == -1).sum(1)
    sd = max(1, int(np.sqrt(F) / 2))
    theta = np.clip(rng.integers(-sd, sd + 1, size=N), 1 - neg, F - neg)
    return W, theta, rng


def main(steps=3, seed=0, N=64, F=None):
    W, theta, rng = random_net(N, seed, F)
    C = Compiled(W, theta, lambda m: rng.integers(0, 2, size=(m, N)))
    print('N = %d, F = %d, latency L = %d frames, %d computations' % (N, C.F, C.L, C.m))
    t0 = time.time()
    p = C.assemble()
    print('machine at t_snap: population %d, bounding box %s' % (p.population, p.bounding_box), flush=True)
    t = C.t_snap
    H = C.g.H
    frames = {}
    dt = 2 * H
    t_end = C.t_snap + (steps + 1) * C.L * H
    while t < t_end:
        reg = C.sw_region(p, t)
        for f, q in C.decode_window(reg, t):
            frames.setdefault(f, set()).add(q)
        p = p[dt]
        t += dt
    print('ran to t = %d (%.1f s), population %d' % (t, time.time() - t0, p.population))
    fr_complete = {f: q for f, q in frames.items() if f >= C.L // 3 and f < max(frames) - 2}
    states = C.states_from_frames(fr_complete)
    ref = C.reference(steps + 2)
    n_ok = n_bad = 0
    for f, x in sorted(states.items()):
        k, r = divmod(f, C.L)
        c = r // 2
        ok = np.array_equal(x, ref[c][k])
        n_ok += ok
        n_bad += not ok
        if not ok:
            print('  MISMATCH frame %d (computation %d, step %d): %d units differ'
                  % (f, c, k, int((x != ref[c][k]).sum())))
    print('frames decoded: %d, match reference: %d, mismatches: %d' % (len(states), n_ok, n_bad))
    on = [ref[f % C.L // 2][f // C.L].mean() for f in states]
    print('units on in the checked frames: mean %.2f (min %.2f, max %.2f)' % (np.mean(on), min(on), max(on)))
    print('frame range', min(states), max(states))
    return n_bad == 0 and n_ok > 0


if __name__ == '__main__':
    a = [int(v) for v in sys.argv[1:]]
    ok = main(*a)
    print('ALL OK' if ok else 'FAILURES')
