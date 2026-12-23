"""Third engine: run the saved machine (machine.rle written by src/run_lm.py) in Golly's bgolly.

    .venv/bin/python tests/golly_check.py data/out/run128 1000000 10000000
    .venv/bin/python tests/golly_check.py data/out/run128 109182976 --step 65536

For each generation count G:
  1. bgolly (Golly 3.3, HashLife) runs machine.rle for G generations and writes the result;
  2. lifelib runs the same file for G generations; the two cell sets must be identical;
  3. the gliders on the return path's SW leg in Golly's result are decoded into frames; every frame that
     lies wholly on the leg is turned into a network state and compared with the exact network.

Without --step, both engines jump G generations at once, which needs a lot of memory for large G. With
--step S, both advance in steps of S generations (S a power of two: bgolly is very slow with other step
sizes), and the populations the two engines report after every step must also be equal.

Neither machine.rle nor bgolly's output carries a position line, so both files give cells relative to
their bounding box. machine.rle's top-left is meta.json's bounding_box[0:2]; Golly's result is placed by
matching the top-left corners of the two results' bounding boxes. (Most of the pattern is still lifes at
fixed places, so a wrong placement or a wrong generation cannot give identical sets.)
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from lifekit import parse_rle
from hl import to_pattern, from_pattern
from compiler import Compiled
from lm import LM


def placed(cells, like):
    """`cells` translated so that its bounding box's top-left corner matches that of `like`."""
    a, b = np.array(sorted(cells)), np.array(sorted(like))
    dx, dy = b.min(0) - a.min(0)
    return frozenset((x + dx, y + dy) for x, y in cells), (int(dx), int(dy))


def bgolly(rle, G, out, mem_mb, step=None):
    """Run machine.rle for G generations in bgolly and write the result to `out`. With `step`, bgolly advances
    in steps of `step` generations and prints the population after each. Returns (seconds, {generation:
    population}); the dict is empty without `step`."""
    cmd = ['bgolly', '-a', 'HashLife', '-M', str(mem_mb)] + ([] if step else ['-q', '-q']) + \
          ['-m', str(G), '-i', str(step or G), '-o', out, rle]
    if step:
        cmd = [shutil.which('stdbuf'), '-oL'] + cmd          # one population line at a time, for progress
    t = time.time()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
    pops = {}
    for line in proc.stdout:
        m = re.fullmatch(r'([\d,]+): ([\d,]+)', line.strip())
        if not m:
            print('  bgolly: ' + line.rstrip(), flush=True)
            continue
        g, n = (int(v.replace(',', '')) for v in m.groups())
        pops[g] = n
        if len(pops) % 10 == 0:
            print('  bgolly: generation %d, %d cells, %.0f s' % (g, n, time.time() - t), flush=True)
    if proc.wait() != 0:
        raise subprocess.CalledProcessError(proc.returncode, cmd)
    return time.time() - t, pops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('gens', nargs='+', type=int)
    ap.add_argument('--step', type=int, default=None,
                    help='advance both engines in steps of this many generations (a power of two) and compare '
                         'their populations after every step')
    a = ap.parse_args()
    run, gens, step = a.run, a.gens, a.step
    if step:
        assert step & (step - 1) == 0, 'the step must be a power of two'
        assert all(G % step == 0 for G in gens), 'every G must be a multiple of the step'
    meta = json.load(open(os.path.join(run, 'meta.json')))
    rle = os.path.join(run, 'machine.rle')
    bx, by = meta['bounding_box'][:2]
    cells0 = frozenset((x + bx, y + by) for x, y in parse_rle(open(rle).read()))
    assert len(cells0) == meta['population'], (len(cells0), meta['population'])
    print('machine.rle: %d cells (matches meta.json), t_snap = %d' % (len(cells0), meta['t_snap']), flush=True)
    lm = LM(meta['model'])
    C = Compiled(lm.W, lm.theta, lambda m: [x for _, x, _ in lm.prompts[:m]])
    assert (C.N, C.m, C.t_snap) == (meta['N'], meta['m'], meta['t_snap'])
    H = C.g.H
    ref = C.reference(max(gens) // (C.L * H) + 3)
    p0 = to_pattern(cells0)
    tmp = tempfile.mkdtemp(prefix='golly_')
    ok_all = True
    for G in gens:
        out = os.path.join(tmp, 'g%d.rle' % G)
        dt, pops_g = bgolly(rle, G, out, int(os.environ.get('GOLLY_MEMORY_MB', 3000)), step)
        assert 'CXRLE' not in open(out).read(2000), 'bgolly wrote a position line; use it'
        cg = parse_rle(open(out).read())
        t = time.time()
        if step:
            p, pops_l = p0, {0: p0.population}
            for n in range(1, G // step + 1):
                p = p[step]
                pops_l[n * step] = p.population
            bad = sorted(g for g in pops_l if pops_g.get(g) != pops_l[g])
            print('G = %d in %d steps of %d: populations equal after every step: %s (bgolly reported %d, '
                  'lifelib %d%s)' % (G, G // step, step, not bad and len(pops_g) == len(pops_l), len(pops_g),
                                     len(pops_l), '; first difference at generation %d' % bad[0] if bad else ''),
                  flush=True)
            ok_all &= not bad and len(pops_g) == len(pops_l)
        else:
            p = p0[G]
        S_l = from_pattern(p)
        S_g, shift = placed(cg, S_l)
        same = S_g == S_l
        print('G = %d: bgolly %d cells (%.0f s), lifelib %d cells (%.0f s), identical: %s (placement %s)'
              % (G, len(S_g), dt, len(S_l), time.time() - t, same, shift), flush=True)
        assert S_g != placed(cells0, S_g)[0], 'bgolly returned the pattern unchanged' 
        if not same:
            ok_all = False
            print('  only in Golly: %d, only in lifelib: %d' % (len(S_g - S_l), len(S_l - S_g)))
            continue
        # decode the frames that lie wholly on the SW leg in Golly's result
        tt = C.t_snap + G
        reg = C.sw_region(to_pattern(S_g), tt)
        frames = {}
        for f, slot in C.decode_window(reg, tt):
            frames.setdefault(f, set()).add(slot)
        inner = [f for f in sorted(frames) if min(frames) < f < max(frames)]
        states = C.states_from_frames({f: frames[f] for f in inner})
        for f in inner:
            k, r = divmod(f, C.L)
            c = r // 2
            eq = bool(np.array_equal(states[f], ref[c][k]))
            ok_all &= eq
            print('  frame %d (computation %d, step %d%s): equals the exact network: %s'
                  % (f, c, k, ', character %r' % lm.char(states[f]) if k > 0 else '', eq), flush=True)
        assert inner, 'no whole frame on the SW leg'
    print('ALL OK' if ok_all else 'MISMATCH')
    sys.exit(0 if ok_all else 1)


if __name__ == '__main__':
    main()
