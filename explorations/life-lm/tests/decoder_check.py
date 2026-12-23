"""The decoder must notice a single wrong glider.

    .venv/bin/python tests/decoder_check.py

Runs the 8-unit random machine, reads the output leg at ten successive frame periods, checks that every frame wholly on
the leg decodes to the reference state, and then breaks one glider at a time in each of these frames:
  removed      the pair check must refuse the frame;
  swapped      the glider moves to the other slot of its unit's pair; the decoded state must differ from the
               reference in exactly that unit;
  off the grid the glider is 4 generations late (one cell back on its lane); the decoder must refuse it.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
from compiler import Compiled
from machine import P_SLOT
from parts import find_gliders, glider_at
from machine_check import random_net

N, STEPS, LATE = 8, 4, 4        # units, steps run before sampling, generations late
PERIODS = 10                       # sampled at this many successive frame periods


def refused(fn):
    """True if fn() raises an AssertionError."""
    try:
        fn()
    except AssertionError:
        return True
    return False


def main():
    W, theta, rng = random_net(N, 0)
    C = Compiled(W, theta, lambda m: rng.integers(0, 2, size=(m, N)))
    p, t = C.assemble(), C.t_snap
    ref = C.reference(STEPS + 2)
    lane, tau0 = C.sw_leg()[0][:2], C.sw_leg()[0][2] + C.E0
    start = C.t_snap + (STEPS - 1) * C.L * C.g.H
    p, t = p[start - t], start
    n = dict(A=0, B=0, removed=0, swapped=0, off_grid=0)
    for _ in range(PERIODS):
        leg = C.sw_region(p, t)
        frames = {}
        for tr in find_gliders(leg, t)[0]:
            if tr[:2] == lane:
                f, r = divmod(tr[2] - tau0, C.g.H)
                frames.setdefault(f, []).append((r // P_SLOT, tr))
        for f in [f for f in sorted(frames) if min(frames) < f < max(frames)]:
            state = lambda cells: C.states_from_frames({f: {s for g, s in C.decode_window(cells, t) if g == f}})[f]
            good = state(leg)
            k, r = divmod(f, C.L)
            assert np.array_equal(good, ref[r // 2][k]), 'the unchanged frame %d does not match' % f
            n['AB'[f % 2]] += 1
            for s, tr in frames[f]:
                j = (2 * N - 2 - s) // 2 if s % 2 == 0 else (2 * N - 1 - s) // 2     # slot X_j is even, Y_j is odd
                cells = leg - glider_at(tr, t)
                assert refused(lambda: state(cells)), 'frame %d slot %d: a missing glider went unnoticed' % (f, s)
                n['removed'] += 1
                other = (tr[0], tr[1], tr[2] + (P_SLOT if s % 2 == 0 else -P_SLOT))    # Y_j is the slot after X_j
                diff = np.flatnonzero(state(cells | glider_at(other, t)) != good)
                assert list(diff) == [j], 'frame %d slot %d: swapped glider gave units %s' % (f, s, diff)
                n['swapped'] += 1
                late = (tr[0], tr[1], tr[2] + LATE)
                assert refused(lambda: state(cells | glider_at(late, t))), 'frame %d slot %d: off-grid glider accepted' % (f, s)
                n['off_grid'] += 1
        p, t = p[C.g.H], t + C.g.H
    assert n['A'] and n['B'], 'no whole A frame or no whole B frame was on the leg'
    print('%d A frames and %d B frames, all equal to the reference when unchanged' % (n['A'], n['B']))
    print('%d gliders removed: every one refused; %d swapped: every one read as exactly one wrong unit; '
          '%d moved off the grid: every one refused' % (n['removed'], n['swapped'], n['off_grid']))
    print('ALL OK')


if __name__ == '__main__':
    main()
