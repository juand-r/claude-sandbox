"""A single missing glider anywhere in the machine must make the frame check fail.

    .venv/bin/python tests/fault_check.py          # about a minute

The 8-unit random machine is assembled from 161 gliders: the ROM gliders of the units (their weights), the gliders of
the boot frames and of the bus source, and the clock glider. This test leaves out one of them at a time, runs the
faulty machine for STEPS network steps, and applies the check of src/run_lm.py to the frames on the output leg: every
glider on the slot grid, exactly one glider per pair, every state equal to the exact network, no frame missing. The
check must pass for the complete machine and fail for each of the 161 faulty ones.
"""
import collections, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
from compiler import Compiled, _run_injections
from hl import to_pattern
from machine_check import random_net

N, STEPS = 8, 4


def first_fault(C, p, ref):
    """Run the machine p and check its frames in time order. Returns (frames checked, None) if all are right, else
    (frames checked before the fault, reason)."""
    H, t = C.g.H, C.t_snap
    frames, done, first = {}, 0, None
    while t < C.t_snap + (STEPS + 1) * C.L * H:
        try:
            seen = C.decode_window(C.sw_region(p, t), t)
        except AssertionError:
            return done, 'a glider off the slot grid'
        for f, q in seen:
            frames.setdefault(f, set()).add(q)
        if first is None:
            first = min(frames) + 1                  # the earliest frame may have partly left the leg already
        while first + done < max(frames) - 2:
            f = first + done
            if f not in frames:
                return done, 'a missing frame'
            try:
                x = C.states_from_frames({f: frames[f]})[f]
            except AssertionError:
                return done, 'a pair without exactly one glider'
            k, r = divmod(f, C.L)
            if not np.array_equal(x, ref[r // 2][k]):
                return done, 'a wrong state'
            done += 1
        p, t = p[2 * H], t + 2 * H
    return done, None


def main():
    W, theta, rng = random_net(N, 0)
    C = Compiled(W, theta, lambda m: rng.integers(0, 2, size=(m, N)))
    ref = C.reference(STEPS + 2)
    n_rom = sum(len(g) for _, g in C.groups)
    main_ids = {id(z) for z in C.main_injections}
    assemble = lambda inj: _run_injections(to_pattern(C.static), inj, C.t_snap)
    done, why = first_fault(C, assemble(C.injections), ref)
    print('complete machine (%d gliders, %d of them ROM gliders): %d frames checked, %s'
          % (len(C.injections), n_rom, done, why or 'all right'), flush=True)
    assert why is None and done > C.L
    found = collections.defaultdict(collections.Counter)
    latest = collections.Counter()
    missed = []
    for i, z in enumerate(C.injections):
        kind = 'main' if id(z) in main_ids else 'ROM'
        done_i, why = first_fault(C, assemble(C.injections[:i] + C.injections[i + 1:]), ref)
        if why is None:
            missed.append((kind, i))
        else:
            found[kind][why] += 1
            latest[kind] = max(latest[kind], done_i)
        if (i + 1) % 20 == 0:
            print('  %d of %d done' % (i + 1, len(C.injections)), flush=True)
    for kind, name in (('ROM', 'ROM gliders (weights)'), ('main', 'boot frames, bus source, clock')):
        print('%s: %d left out in turn, %d noticed %s; the latest after %d correct frames'
              % (name, sum(found[kind].values()) + sum(m[0] == kind for m in missed), sum(found[kind].values()),
                 dict(found[kind]), latest[kind]))
    print('ALL OK' if not missed else 'NOT NOTICED: %s' % missed)
    sys.exit(1 if missed else 0)


if __name__ == '__main__':
    main()
