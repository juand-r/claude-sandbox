"""Independent-engine check: build and run a small machine with two unrelated Life engines and
compare every cell.

Engine 1 is lifelib's HashLife (src/hl.py). Engine 2 is the dense bit-sliced stepper in
src/lifekit.cpp, written for this project. Both start from the same static parts and the same list
of glider injections (from the compiler); the assembly and the run are done separately in each
engine, and the full cell sets are compared at t_snap and then every 2 frames.

The dense stepper treats cells outside its field as dead, so each call pads the field by more than
the number of generations it runs (light-cone bound: nothing outside can matter), which makes its
result exact for any pattern.
Usage: .venv/bin/python tests/engine_check.py [N] [F] [seed] [network steps]
"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from compiler import Compiled
from lifekit import run
from hl import from_pattern
from machine_check import random_net

CHUNK = 512


def run_exact(cells, gens):
    """Dense stepper, exact: chunks of at most CHUNK generations, padded by chunk + 4."""
    while gens > 0:
        g = min(gens, CHUNK)
        cells = run(cells, g, pad=g + 4)
        gens -= g
    return cells


def dense_assemble(C):
    inj = C.injections
    t = inj[0][0]
    cells = frozenset(C.static)
    k = 0
    while k < len(inj):
        ti = inj[k][0]
        cells = run_exact(cells, ti - t)
        t = ti
        batch = set()
        while k < len(inj) and inj[k][0] == ti:
            batch |= inj[k][1]
            k += 1
        assert not (cells & batch), 'injection overlaps live cells at t=%d' % ti
        cells = cells | batch
    return run_exact(cells, C.t_snap - t)


def main(N=8, F=8, seed=0, steps=3):
    W, theta, rng = random_net(N, seed, F)
    C = Compiled(W, theta, lambda m: rng.integers(0, 2, size=(m, N)))
    t0 = time.time()
    p = C.assemble(verbose=False)
    t1 = time.time()
    d = dense_assemble(C)
    t2 = time.time()
    same = from_pattern(p) == d
    print('N = %d, F = %d: assembly at t_snap = %d: HashLife %.1f s, dense %.1f s, identical: %s (%d cells)'
          % (N, F, C.t_snap, t1 - t0, t2 - t1, same, len(d)))
    ok = same
    dt = 2 * C.g.H
    n_chk = steps * C.L // 2
    for c in range(1, n_chk + 1):
        p = p[dt]
        d = run_exact(d, dt)
        same = from_pattern(p) == d
        ok &= same
        if not same or c % 5 == 0 or c == n_chk:
            print('  t = t_snap + %d: identical %s, population %d' % (c * dt, same, len(d)))
    print('checkpoints: %d (every %d ticks), dense run %.1f s' % (n_chk, dt, time.time() - t2))
    print('ALL IDENTICAL' if ok else 'MISMATCH')
    return ok


if __name__ == '__main__':
    a = [int(v) for v in sys.argv[1:]]
    sys.exit(0 if main(*a) else 1)
