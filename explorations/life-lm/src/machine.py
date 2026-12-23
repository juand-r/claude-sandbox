"""Whole-machine geometry: unit 0's parts, the write leg, and how units translate.

Coordinates: u = (x - y) / 2 grows toward NE, v = (x + y) / 2 toward SE (see unit.py).
Unit i is unit 0 translated by i*T_BODY and delayed by i*D_READ ticks, except for the write-leg
hairpin, which is translated by i*T_WRITE. The latch outputs P and O2 travel SE from the unit body to
the write leg; their path grows by (T_WRITE - T_BODY) = 31 SE steps per unit, which is just empty
space. With these numbers unit i writes bus slots X_i = 2N-2-2i and Y_i = 2N-1-2i (ARCHITECTURE.md).
"""
import math
from unit import *

P_SLOT = 115                # slot length (ticks)
GUARD = 7                   # empty guard slots per frame
U_STEP = 200                # NE steps between units
DRIFT_READ = 11             # SE steps per unit of the read leg and clock line (splitter lane +22)
DRIFT_WRITE = 42            # SE steps per unit of the write leg (hairpin lane +84)
T_BODY = (U_STEP + DRIFT_READ, -U_STEP + DRIFT_READ)
T_WRITE = (U_STEP + DRIFT_WRITE, -U_STEP + DRIFT_WRITE)
HAIRPIN_DTAU = 37 + 2 * P_SLOT          # 267: the write leg runs 2 slots behind the read leg per unit
D_READ = 4 * T_BODY[0] + 37             # delay of unit i+1 relative to unit i (read leg, clock line)
D_WRITE = 4 * T_WRITE[0] + HAIRPIN_DTAU  # same for the write leg
assert D_WRITE - D_READ - 4 * (DRIFT_WRITE - DRIFT_READ) == 2 * P_SLOT

CLK_OFF = 127 * P_SLOT + 500    # clock (G2) tau minus the copy tau of the frame's slot 0 (window: tests)
TB_EVEN, TB_ODD = 3, 8          # bus tau - latch output tau at the write crossing, for even / odd
                                # b = (write lane) - (output lane); both clean in the annihilation scan


def frame_len(N):
    return (2 * N + GUARD) * P_SLOT


class Geometry:
    """Unit 0's static parts and named trajectories (all taus for a read-leg slot-0 tau of 0)."""

    def __init__(s, N, k=6, write_clear=38.5):
        s.N, s.k = N, k
        s.H = frame_len(N)
        s.R0 = ((1, -1), 0, 0)
        s.front = build_front(s.R0, k=k)
        s.clock = build_clock(s.front['trs']['G2'])
        s.rom = build_rom(s.front, s.H)
        v_write = int(vrange(s.rom['cells'])[1] + write_clear)   # 1990 for N = 64
        tr = dict(s.front['trs']); tr.update(s.clock['trs'])
        s.trs = tr
        # write leg: NE on an EVEN lane. Splitters and Snarks preserve lane parity, and the bus must
        # return to the read leg on lane 0, so the write leg's lane is even too (b = Lw - 82 even).
        Lw = 2 * v_write
        s.Lw = Lw
        assert (tr['P'][1] - tr['O2'][1]) % 2 == 0
        s.tb_write = TB_EVEN if (Lw - tr['P'][1]) % 2 == 0 else TB_ODD
        hp = hairpin(((1, -1), 0, 0), HAIRPIN_DTAU)
        hp_trs = dict(i=((1, -1), 0, 0), o=hp['out'])
        umin_needed = max(tr['P'][1], tr['O2'][1]) / 2 + 12
        k = -Lw - 600                      # slide along the lane until the hairpin clears P and O2
        assert urange(place_part(hp['cells'], hp_trs, 'id', 'i', ((1, -1), Lw, 0), k).cells)[0] < umin_needed
        while urange(place_part(hp['cells'], hp_trs, 'id', 'i', ((1, -1), Lw, 0), k).cells)[0] < umin_needed:
            k += 1
        s.hp = place_part(hp['cells'], hp_trs, 'id', 'i', ((1, -1), Lw, 0), k)
        s.hp_parts = [place_part(c, hp_trs, 'id', 'i', ((1, -1), Lw, 0), k).cells for c in hp['parts']]
        assert s.hp.trs['o'][1] == Lw + 2 * DRIFT_WRITE, s.hp.trs['o']
        s.body_parts = dict(s.front['parts']); s.body_parts.update(s.clock['parts'])
        s.body_parts['rom_loop'] = s.rom['cells']
        s.check_clearances()

    def check_clearances(s):
        """No two parts of unit 0, or of unit 0 and unit 1, closer than 6 cells."""
        p0 = dict(s.body_parts); p0['hairpin'] = s.hp.cells
        p1 = {n + "'": shift(c, *T_BODY) for n, c in s.body_parts.items()}
        p1["hairpin'"] = shift(s.hp.cells, *T_WRITE)
        allp = dict(p0); allp.update(p1)
        names = sorted(allp)
        for a in range(len(names)):
            for b in range(a + 1, len(names)):
                na, nb = names[a], names[b]
                if (na in p0 and nb in p0):
                    continue          # unit-0 internal spacing was checked when the parts were placed
                if na in p1 and nb in p1:
                    continue
                assert not near(allp[na], allp[nb], 6), ('parts too close', na, nb)

    def body_cells(s, i, preset, include_rom=True):
        parts = dict(s.body_parts)
        parts['counter'] = counter_cells(s.front, preset)
        if not include_rom:
            del parts['rom_loop']
        c = frozenset().union(*parts.values())
        return shift(c, i * T_BODY[0], i * T_BODY[1])

    def hairpin_cells(s, i):
        return shift(s.hp.cells, i * T_WRITE[0], i * T_WRITE[1])

    # ---- trajectories of unit i, for read-leg tau tau_r of slot 0 of a frame at unit 0's tap ----
    def body_tr(s, name, i, tau_r=0):
        tr = tr_shift(s.trs[name], i * T_BODY[0], i * T_BODY[1])
        return tr_delay(tr, tau_r + i * D_READ)

    def write_in(s, i, tau_w=0):
        """Write-leg trajectory entering unit i's crossing (unit 0's carries tau tau_w)."""
        tr = tr_shift(((1, -1), s.Lw, 0), i * T_WRITE[0], i * T_WRITE[1])
        return tr_delay(tr, tau_w + i * D_WRITE)

    def write_out(s, i, tau_w=0):
        return tr_delay(tr_shift(s.hp.trs['o'], i * T_WRITE[0], i * T_WRITE[1]), tau_w + i * D_WRITE)


def counter_cells(front, preset):
    """Counter cells with the given preset at the position build_front chose."""
    cc0 = front['parts']['counter']
    k = front['k']
    assert 0 <= preset < 2 ** k
    base = counter(k, preset=0)[0]
    off = (min(x for x, y in cc0) - min(x for x, y in base), min(y for x, y in cc0) - min(y for x, y in base))
    assert shift(base, *off) == cc0
    return shift(counter(k, preset=preset)[0], *off)


def slide_loop_to(L, umax=None, umin=None):
    """Slide a loop along its SW/NE start lane (u changes, v does not) so that its cells end at
    u <= umax (or start at u >= umin)."""
    lo, hi = urange(L['cells'])
    if umax is not None:
        d = int(math.ceil(hi - umax))
    else:
        d = -int(math.floor(lo - umin))
    return shift_loop(L, -d, d)


def build_sources(g, clear=12):
    """Bus source loop (back output = unit 0's write-in lane) and clock source loop (back output =
    unit 0's clock line), both of period H. The bus source sits SE of the write leg, SW of unit 0's
    crossing; the clock source is mirrored so that its body lies NW of the clock line."""
    Lw = g.Lw
    src = loop_of_period(((-1, 1), Lw + 48, 0), g.H)
    assert src['back'][:2] == ((1, -1), Lw), src['back']
    src = slide_loop_to(src, umax=min(g.trs['P'][1], g.trs['O2'][1]) / 2 - clear)
    LK = g.trs['K'][1]
    clk = loop_of_period(((-1, 1), LK - 46, 0), g.H, side='R', mirror=True)
    assert clk['back'][:2] == ((1, -1), LK), clk['back']
    clk = slide_loop_to(clk, umax=urange(g.clock['parts']['ktap'])[0] - clear)
    return src, clk


def turn_to(target, dout, lane):
    """Snark on target's lane turning it to dout, slid so that the output is on `lane`.
    Returns (cells, out_tr) or None if the lane has the wrong parity."""
    o0 = turn(target, dout, 0)[1][1]
    o1 = turn(target, dout, 1)[1][1]
    slope = o1 - o0
    assert slope in (2, -2), slope
    if (lane - o0) % 2:
        return None
    c, o = turn(target, dout, (lane - o0) // slope)
    assert o[1] == lane
    return c, o


def _eater_beyond(tr, cells, margin=8):
    """Eater on NE-going trajectory tr, placed just NE of all of `cells`."""
    t0 = just_upstream(cells, tr, 0)
    for k in range(0, 2000):
        e = eater(t0, k)
        if urange(e)[0] > urange(cells)[1] + margin:
            return e
    raise ValueError('eater placement failed')


def build_return(g, n_units, v_ret, u_t, clear=20):
    """Bus return path from the last hairpin to unit 0's read tap:
    NE -> NW (Snark A, just past the last unit), NW leg to v = v_ret, NW -> SW (Snark B), SW leg to
    u = u_t, SW -> SE (Snark C), SE leg, SE -> NE (Snark D) onto unit 0's read lane (lane 0).
    Also eats the read leg and the clock line after the last unit.
    Returns dict(cells, parts, inp, out, dtau) for a write-in tau of 0 at unit 0."""
    last = n_units - 1
    inp = g.write_out(last, 0)
    r_end = g.body_tr('R1', last)
    k_end = g.body_tr('K1', last)
    body_last = g.body_cells(last, 0)
    e_r = eater(r_end, 0)
    e_k = eater(k_end, 0)
    e_r = _eater_beyond(r_end, body_last)        # eaters just NE of the last unit's body
    e_k = _eater_beyond(k_end, body_last)
    u_far = max(urange(e_r)[1], urange(e_k)[1], urange(g.hairpin_cells(last))[1]) + clear
    # Snark A: NE -> NW with its NW output on the SE lane-coordinate 2*u (NW lanes are x - y)
    lane_A = 2 * int(math.ceil(u_far))
    r = turn_to(inp, (-1, -1), lane_A) or turn_to(inp, (-1, -1), lane_A + 1)
    cA, oA = r
    found = None
    for lB in (2 * v_ret, 2 * v_ret - 1):          # lane parities are fixed by the previous Snark
        rB = turn_to(oA, (-1, 1), lB)
        if rB is None:
            continue
        for lC in (2 * u_t, 2 * u_t - 1):
            rC = turn_to(rB[1], (1, 1), lC)
            if rC is None:
                continue
            rD = turn_to(rC[1], (1, -1), g.R0[1])
            if rD is not None:
                found = (rB, rC, rD)
                break
        if found:
            break
    assert found, 'no lane parities reach the read lane'
    (cB, oB), (cC, oC), (cD, oD) = found
    parts = dict(e_read=e_r, e_clock=e_k, A=cA, B=cB, C=cC, D=cD)
    cells = frozenset().union(*parts.values())
    return dict(cells=cells, parts=parts, inp=inp, out=oD, dtau=oD[2] - inp[2], legs=(oA, oB, oC))
