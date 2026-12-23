"""Cell-level check of one unit's front end (no ROM loop: the ROM stream is synthesised).

Feeds two cycles of bus frames on the read leg, a synthetic ROM stream that deletes the unused
slots, and clock gliders on the clock line; checks the latch outputs P and O2 against the threshold
rule, and that every static part (counter preset, latch) is restored. Run:
    .venv/bin/python tests/unit_front_check.py [seed]
"""
import sys, os, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from unit import *
from hl import hl_run

N, G, P = 64, 7, 115
S = 2 * N + G
H = S * P
TB_ROM = 3                     # ROM tau - copy tau at the AND crossing (S_even member, see NOTES)
CLK_OFF = 127 * P + 687        # clock G2 tau relative to the bus tau of slot 0 of the frame (+245 copy)


def slot_X(j): return 2 * N - 2 - 2 * j
def slot_Y(j): return 2 * N - 1 - 2 * j


def run_check(seed, n_cycles=2):
    rng = random.Random(seed)
    R0 = ((1, -1), 0, 0)
    F = build_front(R0)
    Kc = build_clock(F['trs']['G2'])
    w = [rng.choice((-1, 1)) for _ in range(N)]            # dense row, F = 64 nonzeros
    T = rng.randint(20, 44)                                  # hardware threshold on the frame-A count
    V0 = 64 - T
    # rebuild the counter with preset V0 at the same place
    cc0 = F['parts']['counter']
    ccV = counter(6, preset=V0)[0]
    cc_base = counter(6, preset=0)[0]
    off = (min(x for x, y in cc0) - min(x for x, y in cc_base), min(y for x, y in cc0) - min(y for x, y in cc_base))
    assert shift(cc_base, *off) == cc0
    parts = dict(F['parts']); parts.update(Kc['parts'])
    parts['counter'] = shift(ccV, *off)
    static = frozenset().union(*parts.values())
    sel = set(slot_X(j) if w[j] > 0 else slot_Y(j) for j in range(N))
    xs = [[rng.randint(0, 1) for _ in range(N)] for _ in range(n_cycles)]
    tau0 = 3000                # first slot passes the tap well after t = 0
    bus, rom, clk = [], [], []
    expect = []
    CP = F['trs']['copy']
    for c in range(n_cycles):
        for fr in range(2):
            f = 2 * c + fr
            vals = {}
            for j in range(N):
                xa = xs[c][j]
                vals[slot_X(j)] = xa if fr == 0 else 1 - xa
                vals[slot_Y(j)] = 1 - xa if fr == 0 else xa
            for s in range(2 * N):
                t_s = tau0 + f * H + s * P
                if vals[s]:
                    bus.append(tr_delay(R0, t_s))
                if s not in sel:
                    rom.append(((1, -1), F['trs']['rom'][1], CP[2] + t_s + TB_ROM))
            clk.append(tr_delay(Kc['trs']['clk'], 0))   # placeholder, timed below
        cnt = sum(xs[c][j] if w[j] > 0 else 1 - xs[c][j] for j in range(N))
        fire = cnt >= T
        expect.append((fire, cnt))
    # clock gliders: G2 tau = CP-copy tau of slot 0 + CLK_OFF ; express on the clock line K
    clkK = []
    for f in range(2 * n_cycles):
        want = CP[2] + tau0 + f * H + CLK_OFF          # tau on G2 lane
        clkK.append(tr_delay(Kc['trs']['K'], want - Kc['trs']['clk'][2]))
    # place every input glider upstream of all static cells, at its own time
    cells = set(static)
    def put(tr):
        g = glider_at(tr, 0)
        assert not near(g, cells, 3), ('input glider starts too close to the circuit', tr)
        cells.update(g)
    for tr in bus + rom + clkK:
        put(tr)
    Tend = 2 * n_cycles * H + 6000
    out = hl_run(frozenset(cells), Tend)
    gs, rest = find_gliders(out, Tend)
    # expected latch outputs
    Pt, O2t = F['trs']['P'], F['trs']['O2']
    exp = []
    for c, (fire, cnt) in enumerate(expect):
        for fr in range(2):
            f = 2 * c + fr
            g2 = CP[2] + tau0 + f * H + CLK_OFF
            set_now = fire if fr == 0 else not fire
            if set_now:
                exp.append(('O2', tr_delay(O2t, g2 - F['trs']['G2'][2])))
            else:
                exp.append(('P', tr_delay(Pt, g2 - F['trs']['G2'][2])))
    got_out = sorted(g for g in gs if g[0] == (1, 1) and g[1] in (Pt[1], O2t[1]))
    exp_out = sorted(t for _, t in exp)
    ok_out = got_out == exp_out
    ok_rest = rest == static
    others = [g for g in gs if not (g[0] == (1, 1) and g[1] in (Pt[1], O2t[1]))]
    lanes = sorted(set((g[0], g[1]) for g in others))
    print('seed', seed, 'T', T, 'counts', [e[1] for e in expect], 'fires', [e[0] for e in expect])
    print('  outputs ok:', ok_out, ' static restored:', ok_rest, ' other glider lanes:', lanes)
    if not ok_out:
        print('  got', got_out); print('  exp', exp_out)
    return ok_out and ok_rest


if __name__ == '__main__':
    seeds = [int(a) for a in sys.argv[1:]] or [1]
    res = [run_check(s) for s in seeds]
    print('ALL OK' if all(res) else 'FAILURES')
