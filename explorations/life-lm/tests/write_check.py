"""Cell-level check of the write path for the first few units of the machine.

Units 0..n-1 with real ROM loops read two cycles of frames from the read leg; full frames run
along the write leg. Each unit's latch outputs must delete exactly slot X_i (output P) or Y_i
(output O2) of the matching write-leg frame, X_i = 2N-2-2i, Y_i = 2N-1-2i. Checks the stream that
leaves the last hairpin glider by glider, and that every part outside the ROM loops is restored.
Usage: .venv/bin/python tests/write_check.py [n_units] [seed]
"""
import sys, os, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from machine import *
from hl import run_with_injections

N = 64
TAU0 = 3000


def main(n_units=2, seed=1, n_cycles=2):
    g = Geometry(N)
    H, P = g.H, P_SLOT
    rng = random.Random(seed)
    CP = g.trs['copy']
    rows = [[rng.choice((-1, 1)) for _ in range(N)] for _ in range(n_units)]
    Ts = [rng.randint(24, 40) for _ in range(n_units)]
    xs = [[rng.randint(0, 1) for _ in range(N)] for _ in range(n_cycles)]
    X = lambda j: 2 * N - 2 - 2 * j
    Y = lambda j: 2 * N - 1 - 2 * j
    static = set()
    injections = []
    for i in range(n_units):
        static |= g.body_cells(i, 64 - Ts[i], include_rom=False)
        static |= g.hairpin_cells(i)
        Lr = shift_loop(g.rom, i * T_BODY[0], i * T_BODY[1])
        static |= Lr['cells']
        sel = set(X(j) if rows[i][j] > 0 else Y(j) for j in range(N))
        unused = [s for s in range(2 * N) if s not in sel]
        copy0 = g.body_tr('copy', i, TAU0)[2]          # copy-lane tau of slot 0 at unit i (frame 0)
        injections += loop_injections(Lr, rom_back_taus(copy0, unused, H))
    static = frozenset(static)
    # inputs at t = 0
    free = []
    R0 = g.R0
    for c in range(n_cycles):
        for fr in range(2):
            f = 2 * c + fr
            for j in range(N):
                vx = xs[c][j] if fr == 0 else 1 - xs[c][j]
                for s, v in ((X(j), vx), (Y(j), 1 - vx)):
                    if v:
                        free.append(tr_delay(R0, TAU0 + f * H + s * P))
    Kin = g.trs['K']
    for f in range(2 * n_cycles):
        g2 = CP[2] + TAU0 + f * H + CLK_OFF
        free.append(tr_delay(Kin, g2 - g.trs['clk'][2]))
    tauP0 = CP[2] + TAU0 + CLK_OFF                      # unit 0's P (= G2 trajectory) for frame 0
    E0 = tauP0 + g.tb_write - (2 * N - 2) * P             # write-leg tau of slot 0 of write frame 0
    for f in range(2 * n_cycles):
        for s in range(2 * N):
            free.append(g.write_in(0, E0 + f * H + s * P))
    cells = set()
    for tr in free:
        gc = glider_at(tr, 0)
        assert not near(gc, static | cells, 3), ('input starts too close', tr)
        cells |= gc
    Tend = 2 * n_cycles * H + 12000 + n_units * D_WRITE
    out = run_with_injections(static, injections + [(0, frozenset(cells))], Tend)
    gs, rest = find_gliders(out, Tend)
    # expected stream after the last hairpin
    deleted = set()
    for c in range(n_cycles):
        for i in range(n_units):
            cnt = sum(xs[c][j] if rows[i][j] > 0 else 1 - xs[c][j] for j in range(N))
            fire = cnt >= Ts[i]
            for fr in range(2):
                set_now = fire if fr == 0 else not fire
                deleted.add((2 * c + fr, Y(i) if set_now else X(i)))
    last = n_units - 1
    exp = sorted(g.write_out(last, E0 + f * H + s * P) for f in range(2 * n_cycles) for s in range(2 * N)
                 if (f, s) not in deleted)
    lane_out = exp[0][1]
    got = sorted(t for t in gs if t[0] == (1, -1) and t[1] == lane_out)
    ok_stream = got == exp
    # static check outside the ROM loop boxes
    boxes = []
    for i in range(n_units):
        Lr = shift_loop(g.rom, i * T_BODY[0], i * T_BODY[1])
        boxes.append((urange(Lr['cells']), vrange(Lr['cells'])))
    def inbox(c):
        u, v = (c[0] - c[1]) / 2, (c[0] + c[1]) / 2
        return any(a[0] - 3 <= u <= a[1] + 3 and b[0] - 3 <= v <= b[1] + 3 for a, b in boxes)
    ok_static = frozenset(c for c in rest if not inbox(c)) == frozenset(c for c in static if not inbox(c))
    print('units', n_units, 'thresholds', Ts, 'deleted per frame', len(deleted) // (2 * n_cycles))
    print('write stream ok:', ok_stream, '(%d gliders)' % len(exp), ' static ok:', ok_static)
    if not ok_stream:
        ge, eg = set(got) - set(exp), set(exp) - set(got)
        print('  unexpected', sorted(ge)[:10]); print('  missing', sorted(eg)[:10])
    others = sorted(set((t[0], t[1]) for t in gs if not (t[0] == (1, -1) and t[1] == lane_out)))
    print('other glider lanes', others)
    return ok_stream and ok_static


if __name__ == '__main__':
    a = [int(v) for v in sys.argv[1:]]
    ok = main(*a)
    print('ALL OK' if ok else 'FAILURES')
