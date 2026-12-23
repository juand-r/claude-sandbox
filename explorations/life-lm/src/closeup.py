"""Close-up animation of one unit of the machine at cell resolution.

    .venv/bin/python src/closeup.py --model data/runs/best_N128_F64 --unit 40 --out data/out/closeup

Picks a frame in which the unit fires late (its counter overflows among the last data slots of a frame
A), and renders the unit every 4 ticks from a few slots before the overflow until after the clock has
read the latch. Each image shows the cells (static parts grey, everything that moves amber), labels for
the parts, and two values read from the cells themselves: the counter value (the block positions of
the 6 semi-Snarks) and the latch state (block or boat). Writes PNGs and an MP4 (ffmpeg).
"""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
from compiler import Compiled
from lm import LM
from machine import P_SLOT, T_BODY, counter_cells
from circuit import counter, CC, CC_S1, _apply
from unit import LATCH_HOME, LATCH_SETSTATE
from lifekit import shift
from render import BG, STATIC, GLIDER, TEXT, font

TPF = 4                                  # ticks per video frame (gliders keep their phase)
WIN = (-80, -112, 316, 292)              # x0, y0, w, h relative to the unit's offset (unit 0's frame)
PX = 3
CELLS_AT = (40, 60)                      # where the cells' image sits on the 1920 x 1080 canvas
# labels: (text, x, y) in cells, relative to the unit (unit 0's frame); text drawn with its left end at x
LABELS = [('read splitter', 30, -2), ('copy turn', -74, 50), ('counter (6 stages)', 40, 118),
          ('latch', 218, 92), ('clock splitter', 74, -96), ('clock turn', 50, -56), ('ROM crossing', -38, 82),
          ('bus in', -78, 64), ('bus out', 112, -108), ('clock in', -78, 4), ('ROM loop', -70, 168),
          ('to write leg', 176, 168)]
LABEL_COLOUR = (150, 160, 175)


def stage_cells(g, i, preset):
    """For each counter stage m: (cells in state 0, cells in state 1), placed for unit i."""
    k = g.k
    cc0 = counter_cells(g.front, 0)
    base, _, _, stages = counter(k, preset=0)
    off = (min(x for x, y in cc0) - min(x for x, y in base), min(y for x, y in cc0) - min(y for x, y in base))
    ox, oy = off[0] + i * T_BODY[0], off[1] + i * T_BODY[1]
    return [(shift(_apply(CC.cells, sym, sh), ox, oy), shift(_apply(CC_S1, sym, sh), ox, oy))
            for sym, sh in stages]


def latch_cells(g, i):
    L0 = g.front['parts']['latch']
    off = (min(x for x, y in L0) - min(x for x, y in LATCH_HOME), min(y for x, y in L0) - min(y for x, y in LATCH_HOME))
    assert shift(LATCH_HOME, *off) == L0
    home = shift(LATCH_HOME, off[0] + i * T_BODY[0], off[1] + i * T_BODY[1])
    st = shift(LATCH_SETSTATE, off[0] + i * T_BODY[0], off[1] + i * T_BODY[1])
    return home, st


def read_bits(cells, pairs):
    """For each (state-0 cells, state-1 cells) pair: 0 or 1 if exactly one of them is fully present
    and the other's private cells are absent, else None (in transition)."""
    out = []
    for c0, c1 in pairs:
        only0, only1 = c0 - c1, c1 - c0
        has0 = c0 <= cells and not (only1 & cells)
        has1 = c1 <= cells and not (only0 & cells)
        out.append(0 if has0 and not has1 else 1 if has1 and not has0 else None)
    return out


def overflow_slot(C, i, x):
    """Slot (0..2N-1, time order) of the T_i-th counted glider of unit i in a frame A carrying x, or None."""
    hits = []
    for j in range(C.N):
        if C.W[i, j] > 0 and x[j] == 1:
            hits.append(C.X(j))
        elif C.W[i, j] < 0 and x[j] == 0:
            hits.append(C.Y(j))
    hits.sort()
    T = int(C.T[i])
    return hits[T - 1] if len(hits) >= T else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default='data/runs/best_N128_F64')
    ap.add_argument('--unit', type=int, default=40)
    ap.add_argument('--out', default='data/out/closeup')
    ap.add_argument('--slots-before', type=int, default=6)
    ap.add_argument('--after', type=int, default=1400, help='ticks after the clock reaches the latch')
    ap.add_argument('--max-frames', type=int, default=None, help='stop after this many images (tests)')
    ap.add_argument('--skip', type=int, default=0, help='start this many video frames later (tests)')
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'png'), exist_ok=True)
    lm = LM(a.model)
    C = Compiled(lm.W, lm.theta, lambda m: [x for _, x, _ in lm.prompts[:m]])
    g, N, H = C.g, C.N, C.g.H
    ref = C.reference(4)
    # the unit nearest to --unit that fires in some frame A (computation c, step k -> frame L k + 2c);
    # among its firing frames, the one where the counter overflows latest
    best = None
    for U in sorted(range(N), key=lambda i: (abs(i - a.unit), i)):
        for k in range(1, 4):
            for c in range(C.m):
                s = overflow_slot(C, U, ref[c][k])
                if s is not None and (best is None or s > best[0]):
                    best = (s, c, k)
        if best is not None:
            break
    s_ovf, c, k = best
    f = C.L * k + 2 * c
    print('unit %d fires in frame %d (computation %d, step %d) at slot %d of %d'
          % (U, f, c, k, s_ovf, 2 * N), flush=True)
    tau_r = lambda s: C.E0 + C.D_wr + f * H + s * P_SLOT          # read-leg tau at unit 0
    ox, oy = U * T_BODY[0], U * T_BODY[1]
    # time the copy of slot s crosses the ROM lane (copy is SE: t = tau + 4 x; crossing near x = 7)
    t_cross = lambda s: g.body_tr('copy', U, tau_r(s))[2] + 4 * (7 + ox)
    t0 = t_cross(max(0, s_ovf - a.slots_before)) - 300
    t_clock = t_cross(0) + int(C.clk_off) + 4 * (190 - 7)        # clock at the latch (x ~ 190)
    t1 = t_clock + a.after
    t0 -= (t0 - C.t_snap) % TPF
    t0 += a.skip * TPF
    p = C.assemble()
    t = C.t_snap
    while t + 2 * H <= t0:          # frame-pair steps: one big HashLife jump needs far more memory
        p = p[2 * H]
        t += 2 * H
    p = p[t0 - t]
    pairs = stage_cells(g, U, 2 ** g.k - int(C.T[U]))
    home, st = latch_cells(g, U)
    x0, y0, w, h = WIN[0] + ox, WIN[1] + oy, WIN[2], WIN[3]
    inside = lambda cc: x0 <= cc[0] < x0 + w and y0 <= cc[1] < y0 + h
    static = {cc for cc in C.static if inside(cc)}             # every part at rest, all units
    static |= set().union(*(a_ | b_ for a_, b_ in pairs)) | home | st
    fnt, fnt_s = font(22), font(20)
    meta = dict(unit=U, frame=f, computation=c, step=k, overflow_slot=int(s_ovf), T=int(C.T[U]),
                fires=bool(ref[c][k + 1][U]), t0=int(t0), t1=int(t1), ticks_per_frame=TPF, window=[x0, y0, w, h])
    json.dump(meta, open(os.path.join(a.out, 'meta.json'), 'w'), indent=1)
    V_last, latch_last = None, None
    n = 0
    t = t0
    while t <= t1 and (a.max_frames is None or n < a.max_frames):
        q = p[x0:x0 + w, y0:y0 + h]
        cells = frozenset(map(tuple, q.coords().tolist())) if q.population else frozenset()
        bits = read_bits(cells, pairs)
        if None not in bits:
            V_last = sum(b << m for m, b in enumerate(bits))
        lb = read_bits(cells, [(home, st)])[0]
        if lb is not None:
            latch_last = 'set' if lb else 'home'
        img = np.zeros((h * PX, w * PX, 3), dtype=np.uint8)
        img[:] = BG
        if cells:
            arr = np.array(sorted(cells))
            mv = np.array([cc not in static for cc in map(tuple, arr.tolist())])
            for sel, col in ((~mv, STATIC), (mv, GLIDER)):
                for xx, yy in arr[sel]:
                    X, Y = (xx - x0) * PX, (yy - y0) * PX
                    img[Y:Y + PX - 1, X:X + PX - 1] = col
        im = Image.fromarray(img)
        canvas = Image.new('RGB', (1920, 1080), BG)
        canvas.paste(im, CELLS_AT)
        d = ImageDraw.Draw(canvas)
        for txt, lx, ly in LABELS:
            d.text((CELLS_AT[0] + (lx - WIN[0]) * PX, CELLS_AT[1] + (ly - WIN[1]) * PX), txt, fill=LABEL_COLOUR, font=fnt_s)
        px0 = CELLS_AT[0] + w * PX + 60
        if t < t_cross(s_ovf) + 150:
            phase = 'counting the inputs'
        elif t < t_clock - 150:
            phase = 'overflow: the carry sets the latch'
        else:
            phase = 'the clock reads the latch'
        slot_now = (t - t_cross(0)) / P_SLOT
        lines = ['One unit of the machine (unit %d of %d)' % (U, N),
                 '',
                 'generation  %d' % t,
                 'frame %d: computation %d, step %d' % (f, c, k),
                 'bus slot  %s' % ('%d of %d' % (int(np.floor(slot_now)), 2 * N) if 0 <= slot_now < 2 * N else '-'),
                 '',
                 'counter  %s' % ('-' if V_last is None else '%s = %d' % (format(V_last, '0%db' % g.k), V_last)),
                 'overflow at %d' % 2 ** g.k,
                 'threshold  T = %d, preset %d' % (int(C.T[U]), 2 ** g.k - int(C.T[U])),
                 'latch  %s' % ({'home': 'home (boat)', 'set': 'set (block)'}.get(latch_last, '-')),
                 '',
                 'now: %s' % phase,
                 '',
                 'grey: still lifes at rest',
                 'amber: gliders and parts in action',
                 '',
                 'Gliders on the bus arrive from the lower left.',
                 'The splitter copies each one; the copy passes the',
                 'ROM stream (which deletes unused inputs) and',
                 'enters the counter. The counter overflows after',
                 'T counted gliders and sets the latch; the clock',
                 'reads the latch at the end of the frame and the',
                 'result leaves toward the write leg (lower right).']
        for r, line in enumerate(lines):
            d.text((px0, 70 + 34 * r), line, fill=TEXT, font=fnt)
        canvas.save(os.path.join(a.out, 'png', '%05d.png' % n))
        n += 1
        p = p[TPF]
        t += TPF
    print('%d images' % n, flush=True)
    if a.max_frames is not None:
        return
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i',
                    os.path.join(a.out, 'png', '%05d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-crf', '20', os.path.join(a.out, 'closeup.mp4')], check=True)
    print('wrote', os.path.join(a.out, 'closeup.mp4'))


if __name__ == '__main__':
    main()
