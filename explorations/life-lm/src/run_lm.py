"""Compile the trained language model into a Life pattern, run it, and read the text it writes.

    .venv/bin/python src/run_lm.py --model data/runs/best_N128_F64 --steps 40 --out data/out/run1

The machine runs m = L/2 computations side by side; computation c starts from the state the network
is in after reading prompt c (the first m prompts of the export, in the export's order). Every 2 frames
the gliders on the return path's SW leg are decoded into frames, frames into network states (with the
check that X and Y slots are complementary), and states into characters (majority over the R copies).
Each state is compared with the exact network; any difference stops the run.

Outputs in --out:
  machine.rle          the pattern at t_snap (the machine; run it in any Life program)
  meta.json            geometry, timing, prompts, sizes
  text.jsonl           one line per network step decoded from the pattern: computation, step, frame,
                       time, character, agreement with the exact network
  frames/NNNNN.png     (with --images) overview image of the whole machine at each sample time
  samples.jsonl        (with --images) time, population and number of moving cells of each image
"""
import argparse, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from compiler import Compiled
from lm import LM
from machine import P_SLOT
from render import coords_of, Overview, uv_box


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default='data/runs/best_N128_F64')
    ap.add_argument('--steps', type=int, default=40, help='network steps per computation to run')
    ap.add_argument('--out', default='data/out/run1')
    ap.add_argument('--images', action='store_true')
    ap.add_argument('--width', type=int, default=1600)
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'frames') if a.images else a.out, exist_ok=True)
    lm = LM(a.model)
    t0 = time.time()
    C = Compiled(lm.W, lm.theta, lambda m: [x for _, x, _ in lm.prompts[:m]])
    prompts = [p for p, _, _ in lm.prompts[:C.m]]
    print('N = %d, F = %d, R = %d, L = %d, %d computations, compiled in %.0f s'
          % (C.N, C.F, lm.R, C.L, C.m, time.time() - t0), flush=True)
    p = C.assemble()
    t = C.t_snap
    p.save(os.path.join(a.out, 'machine.rle'))
    bb = p.bounding_box
    meta = dict(model=a.model, N=C.N, F=C.F, R=lm.R, K=lm.K, L=C.L, m=C.m, H=C.g.H, P=P_SLOT, t_snap=C.t_snap,
                population=p.population, bounding_box=bb, prompts=prompts,
                ticks_per_char=lm.K * C.L * C.g.H, ticks_per_step=C.L * C.g.H, clk_off=int(C.clk_off),
                D_wr=int(C.D_wr))
    json.dump(meta, open(os.path.join(a.out, 'meta.json'), 'w'), indent=1)
    print('machine: population %d, bounding box %s, saved' % (p.population, bb), flush=True)
    # exact reference
    ref = C.reference(a.steps + 2)
    # sampling
    H = C.g.H
    dt = 2 * H
    t_end = C.t_snap + (a.steps + 1) * C.L * H
    frames = {}
    done = set()
    out = open(os.path.join(a.out, 'text.jsonl'), 'w')
    ov = None
    samples = open(os.path.join(a.out, 'samples.jsonl'), 'w')
    f_first = None          # the earliest frame seen at the first sample may have partly left the SW leg
    n = 0
    t_run = time.time()
    while t < t_end:
        reg = C.sw_region(p, t)
        for f, q in C.decode_window(reg, t):
            frames.setdefault(f, set()).add(q)
        if f_first is None:
            f_first = min(frames)
        # a frame is complete once its last slot has left the SW leg (2 frames back is safe)
        complete = sorted(f for f in frames if f not in done and f_first < f < max(frames) - 2)
        for f in complete:
            x = C.states_from_frames({f: frames[f]})[f]
            k, r = divmod(f, C.L)
            c, half = divmod(r, 2)
            ok = bool(np.array_equal(x, ref[c][k]))
            if half == 0:
                rec = dict(computation=c, step=k, frame=f, t=int(t), char=lm.char(x) if k > 0 and k % lm.K == 0 else None,
                           exact=ok)
                out.write(json.dumps(rec) + '\n')
                out.flush()
            assert ok, 'frame %d differs from the exact network' % f
            done.add(f)
        if a.images:
            c_ = coords_of(p)
            if ov is None:
                st = np.array(sorted(C.static), dtype=np.int64)
                ov = Overview(st, uv_box(st), a.width)
            img, n_moving = ov.frame(c_)
            img.save(os.path.join(a.out, 'frames', '%05d.png' % n))
            samples.write(json.dumps(dict(n=n, t=int(t), population=len(c_), moving=int(n_moving))) + '\n')
            samples.flush()
        n += 1
        p = p[dt]
        t += dt
        if n % 10 == 0:
            print('t = %d (%.1f%%), %d frames checked, %.0f ticks/s'
                  % (t, 100 * (t - C.t_snap) / (t_end - C.t_snap), len(done),
                     (t - C.t_snap) / (time.time() - t_run)), flush=True)
    out.close()
    assert sorted(done) == list(range(min(done), max(done) + 1)), 'a frame is missing between the checked ones'
    texts = {}
    for line in open(os.path.join(a.out, 'text.jsonl')):
        r = json.loads(line)
        if r['char'] is not None:
            texts.setdefault(r['computation'], []).append((r['step'], r['char']))
    for c in range(C.m):
        s = ''.join(ch for _, ch in sorted(texts.get(c, [])))
        print('%-36r | %s' % (prompts[c], s.replace('\n', '\\n')))
    print('done: %d frames (%d to %d) checked against the exact network, all equal' % (len(done), min(done), max(done)))


if __name__ == '__main__':
    main()
