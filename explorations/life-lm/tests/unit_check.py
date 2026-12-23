"""Cell-level check of one unit (read tap, ROM, AND crossing, counter, latch, clock path).

Feeds two cycles of bus frames on the read leg and one clock glider per frame on the clock line,
with a random dense +-1 weight row and threshold. The ROM is either synthesised (gliders injected
far SW on the ROM lane) or the real ROM loop of period H, filled by injection during (-H, 0].
Checks that the latch outputs P / O2 follow the threshold rule exactly and that every static part
outside the ROM loop (counter preset, latch, splitters, Snarks, eaters) is restored. With the real
ROM loop, the loop's own cells are not compared (rest_matches). Usage:
    .venv/bin/python tests/unit_check.py [--rom synth|loop] seed [seed ...]
"""
import sys, os, random, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from unit import *
from hl import hl_run, run_with_injections

N, G, P = 64, 7, 115
S = 2 * N + G
H = S * P
CLK_OFF = 127 * P + 687        # clock G2 tau relative to the copy tau of slot 0 of the frame
TAU0 = 3000                    # bus tau of slot 0 of frame 0 at the read tap


def slot_X(j): return 2 * N - 2 - 2 * j
def slot_Y(j): return 2 * N - 1 - 2 * j


def counter_at(front, preset):
    """Counter cells with the given preset, at the position build_front chose for preset 0."""
    cc0 = front['parts']['counter']
    base = counter(6, preset=0)[0]
    off = (min(x for x, y in cc0) - min(x for x, y in base), min(y for x, y in cc0) - min(y for x, y in base))
    assert shift(base, *off) == cc0
    return shift(counter(6, preset=preset)[0], *off)


def random_case(seed, n_cycles=2):
    """Random dense +-1 row, hardware threshold T and inputs for n_cycles."""
    rng = random.Random(seed)
    w = [rng.choice((-1, 1)) for _ in range(N)]
    T = rng.randint(20, 44)
    xs = [[rng.randint(0, 1) for _ in range(N)] for _ in range(n_cycles)]
    return w, T, xs


def run_check(seed, rom_mode, n_cycles=2, clk_off=CLK_OFF, quiet=False):
    w, T, xs = random_case(seed, n_cycles)
    return run_case(w, T, xs, rom_mode, clk_off, quiet, label='seed %d' % seed)


def run_case(w, T, xs, rom_mode, clk_off=CLK_OFF, quiet=False, label=''):
    n_cycles = len(xs)
    R0 = ((1, -1), 0, 0)
    F = build_front(R0)
    Kc = build_clock(F['trs']['G2'])
    CP = F['trs']['copy']
    parts = dict(F['parts']); parts.update(Kc['parts'])
    parts['counter'] = counter_at(F, 64 - T)
    sel = set(slot_X(j) if w[j] > 0 else slot_Y(j) for j in range(N))
    unused = [s for s in range(2 * N) if s not in sel]
    injections = []
    if rom_mode == 'loop':
        Lr = build_rom(F, H)
        parts['rom_loop'] = Lr['cells']
        taus = rom_back_taus(CP[2] + TAU0, unused, H)
        injections += loop_injections(Lr, taus)
    static = frozenset().union(*parts.values())
    bus, rom, expect = [], [], []
    for c in range(n_cycles):
        for fr in range(2):
            f = 2 * c + fr
            for j in range(N):
                xa = xs[c][j]
                vx = xa if fr == 0 else 1 - xa
                for s, v in ((slot_X(j), vx), (slot_Y(j), 1 - vx)):
                    if v:
                        bus.append(tr_delay(R0, TAU0 + f * H + s * P))
            if rom_mode == 'synth':
                for s in unused:
                    rom.append(((1, -1), F['trs']['rom'][1], CP[2] + TAU0 + f * H + s * P + TB_ROM))
        cnt = sum(xs[c][j] if w[j] > 0 else 1 - xs[c][j] for j in range(N))
        expect.append((cnt >= T, cnt))
    clk = [tr_delay(Kc['trs']['K'], CP[2] + TAU0 + f * H + clk_off - Kc['trs']['clk'][2])
           for f in range(2 * n_cycles)]
    free = set()
    for tr in bus + rom + clk:
        g = glider_at(tr, 0)
        assert not near(g, static | free, 3), ('input glider starts too close to the circuit', tr)
        free |= g
    Tend = 2 * n_cycles * H + 6000
    if injections:      # loop fill during (-H, 0]; the free input gliders are positioned for t = 0
        out = run_with_injections(static, injections + [(0, frozenset(free))], Tend)
    else:
        out = hl_run(static | free, Tend)
    gs, rest = find_gliders(out, Tend)
    Pt, O2t, G2t = F['trs']['P'], F['trs']['O2'], F['trs']['G2']
    exp_out = []
    for c, (fire, cnt) in enumerate(expect):
        for fr in range(2):
            g2 = CP[2] + TAU0 + (2 * c + fr) * H + clk_off
            set_now = fire if fr == 0 else not fire
            exp_out.append(tr_delay(O2t if set_now else Pt, g2 - G2t[2]))
    is_out = lambda g: g[0] == (1, 1) and g[1] in (Pt[1], O2t[1])
    got_out = sorted(g for g in gs if is_out(g))
    ok_out = got_out == sorted(exp_out)
    if rom_mode == 'loop':
        # the loop's gliders are part of `rest` at Tend; compare loop cells after a whole number of periods
        ok_rest = rest_matches(rest, static, Lr, Tend)
    else:
        ok_rest = rest == static
    lanes = sorted(set((g[0], g[1]) for g in gs if not is_out(g)))
    if quiet:
        return ok_out and ok_rest
    print(label, 'rom', rom_mode, 'T', T, 'counts', [e[1] for e in expect], 'fires', [e[0] for e in expect])
    print('  outputs ok:', ok_out, ' static restored:', ok_rest, ' other glider lanes:', lanes)
    if not ok_out:
        print('  got', got_out)
        print('  exp', sorted(exp_out))
    return ok_out and ok_rest


def rest_matches(rest, static, Lr, Tend):
    """With a filled loop, 'rest' = static cells plus the loop's gliders (find_gliders only extracts
    gliders that are free; those inside Snarks show up as debris). Checks only that rest minus the
    loop's bounding box equals static minus it. The state inside the box (the loop's splitter, Snarks
    and gliders) is not checked here; the whole-machine runs exercise the loops."""
    ux0, ux1 = urange(Lr['cells'])
    vy0, vy1 = vrange(Lr['cells'])
    inbox = lambda c: ux0 - 3 <= (c[0] - c[1]) / 2 <= ux1 + 3 and vy0 - 3 <= (c[0] + c[1]) / 2 <= vy1 + 3
    outside_ok = frozenset(c for c in rest if not inbox(c)) == frozenset(c for c in static if not inbox(c))
    return outside_ok


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--rom', default='synth', choices=['synth', 'loop'])
    ap.add_argument('seeds', nargs='*', type=int, default=[1])
    a = ap.parse_args()
    res = [run_check(s, a.rom) for s in a.seeds]
    print('ALL OK' if all(res) else 'FAILURES')


def count_A(w, x):
    return sum(x[j] if w[j] > 0 else 1 - x[j] for j in range(N))


def worst_cases(seed):
    """Inputs that put a latch set as late as possible in frame A (overflow on slot 2N-1) or as early
    as possible in frame B (overflow on slot 0). Two cycles each; the second cycle is random."""
    rng = random.Random(seed)
    cases = []
    # late set: slot 2N-1 = Y_0 selected (w0 = -1) and present in frame A (x0 = 0); T = count
    w = [rng.choice((-1, 1)) for _ in range(N)]; w[0] = -1
    x = [rng.randint(0, 1) for _ in range(N)]; x[0] = 0
    T = count_A(w, x)
    cases.append(('late-set', w, T, [x, [rng.randint(0, 1) for _ in range(N)]]))
    # early set: slot 0 = X_{N-1} selected (w = +1), absent in A, present in B; count_A = T - 1
    w = [rng.choice((-1, 1)) for _ in range(N)]; w[N - 1] = 1
    x = [rng.randint(0, 1) for _ in range(N)]; x[N - 1] = 0
    T = count_A(w, x) + 1
    cases.append(('early-set', w, T, [x, [rng.randint(0, 1) for _ in range(N)]]))
    return cases
