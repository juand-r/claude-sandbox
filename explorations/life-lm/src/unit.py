"""Layout of one neuron unit (see docs/ARCHITECTURE.md, v3).

Coordinates: u = (x - y)/2 grows to the NE, v = (x + y)/2 grows to the SE (in diagonal steps).
A NE-going glider on lane L = x + y has v = L/2; a SE-going glider on lane L = x - y has u = L/2.

Unit 0 is built from the read-leg input trajectory R0 = ((1,-1), 0, 0) (NE-going, v = 0) and the
clock-line input trajectory K0 (NE-going, NW of the read leg). Every placement below is relative to
those two trajectories, so unit i is unit 0 translated by i*T and delayed by i*D_r.

Signal path inside the unit:
  read tap (splitter) --back--> SW --S_c--> SE copy --(AND crossing with ROM stream)--> counter
  counter overflow (SE) --J1--> NE --J2--> SE --> latch G1
  clock tap (splitter) --back--> SW --S_k--> SE (crosses the read leg) --> latch G2
  latch P and O2 (SE) --> write leg;  latch O1 (NE) --> eater;  ROM survivors (NE) --> eater
"""
from circuit import *

NE, NW, SE, SW = (1, -1), (-1, -1), (1, 1), (-1, 1)


def uv(x, y):
    return (x - y) / 2, (x + y) / 2


def urange(cells):
    us = [(x - y) / 2 for x, y in cells]
    return min(us), max(us)


def vrange(cells):
    vs = [(x + y) / 2 for x, y in cells]
    return min(vs), max(vs)


def near(a, b, dist=4):
    """True if some cell of a is within Chebyshev distance `dist` of some cell of b."""
    b = set(b)
    return any((x + i, y + j) in b for x, y in a for i in range(-dist, dist + 1) for j in range(-dist, dist + 1))


def hairpin(tin, want_dtau, ke=30, gap=12, margin=8):
    """Write-leg element on NE-going tin: splitter, forward output eaten, back output turned SE then NE.
    S1's slide fixes the tau shift (= want_dtau); S2 is placed `gap` after S1 and so that the
    continuation lane clears every part by `margin` lanes. Returns dict(cells, out, parts)."""
    c0, f, b = split(tin, 0)
    ce = eater(f, ke)
    for k1 in range(-100, 400):
        c1, t1 = turn(b, SE, k1)
        if turn(t1, NE, 0)[1][2] - tin[2] != want_dtau:
            continue
        assert not near(c1, c0 | ce), 'hairpin: S1 too close to splitter/eater'
        kmin = slide_for_gap(lambda k: turn(t1, NE, k), c1, t1, gap)
        lmax = max(max(lane(NE, x, y) for x, y in c0 | ce | c1), tin[1])
        for k2 in range(kmin, kmin + 400):
            c2, t2 = turn(t1, NE, k2)
            if t2[1] >= lmax + margin and not near(c2, c0 | c1 | ce):
                return dict(cells=c0 | ce | c1 | c2, out=t2, parts=[c0, ce, c1, c2])
    raise ValueError('no hairpin found')


class Placed:
    """A part placed by (sym, shift): cells plus named trajectories in placed coordinates.
    Each trajectory's tau is the one that goes with the reference input's timing."""

    def __init__(s, cells, trs):
        s.cells, s.trs = frozenset(cells), dict(trs)


def place_part(cells, trs, sym, ref, target, k=0):
    """Transform cells and named trajectories by SYM[sym]; translate so that trajectory `ref`
    lies on target's lane, slid k diagonal steps downstream; retime everything to target's tau."""
    m = SYM[sym]
    t0 = tr_transform(trs[ref], m)
    d = t0[0]
    assert d == target[0], (d, target[0])
    # (ax, ay) changes the lane by ax + ay (NE/SW lanes) or ax - ay (SE/NW lanes); both = target - L
    ax, ay = target[1] - t0[1] + k * d[0], k * d[1]
    c = shift(transform(cells, m), ax, ay)
    out = {}
    for nm, tr in trs.items():
        out[nm] = tr_shift(tr_transform(tr, m), ax, ay)
    assert out[ref][1] == target[1], (out[ref], target)
    dt = target[2] - out[ref][2]
    return Placed(c, {nm: tr_delay(tr, dt) for nm, tr in out.items()})


def _latch_trs():
    """Named latch trajectories (native frame). O1 belongs to the timing of G1; P and O2 to G2."""
    S = LATCH_HOME
    G1 = upstream(S, LATCH_SET_TR, gap=40)
    G2 = upstream(S, LATCH_READ_TR, gap=40)
    oS, SB = feed(S, [G1], T=900)
    oP, rP = feed(S, [G2], T=900)
    oR, rR = feed(SB, [G2], T=900)
    assert len(oS) == len(oP) == len(oR) == 1 and rP == S and rR == S
    return dict(G1=G1, O1=oS[0], G2=G2, P=oP[0], O2=oR[0]), SB


LATCH_TRS, LATCH_SETSTATE = _latch_trs()




def place_after(make, prev_cells, direction_cells_gap, start=-300, stop=600):
    """Smallest slide k (from start) such that make(k)'s cells are not near prev_cells."""
    for k in range(start, stop):
        r = make(k)
        if not near(r[0] if isinstance(r, tuple) else r.cells, prev_cells, direction_cells_gap):
            return k, r
    raise ValueError('no slide found')


def build_front(R0, v_and=40, gap=10, clock_clear=10, k=6):
    """Read tap, copy Snark, counter of k stages (after the AND crossing at v = v_and), overflow jog,
    latch, O1 eater. Returns dict of parts (cells) and trajectories. The ROM stream lane is NE-going
    on lane 2*v_and; the clock must arrive SE-going on trs['G2'] (lane fixed, timing free)."""
    ksize = k            # counter stages; k is reused below as a slide index
    parts, trs = {}, {}
    c_tap, R1, bk = split(R0, 0)
    parts['tap'] = c_tap
    trs['R1'], trs['copy_sw'] = R1, bk
    c_Sc, CP = turn_after(c_tap, bk, SE, gap)
    parts['S_c'] = c_Sc
    trs['copy'] = CP
    trs['rom'] = ((1, -1), 2 * v_and, 0)          # lane only; timing set by the ROM loop
    assert vrange(c_Sc)[1] + 6 <= v_and, 'AND crossing too close to the copy Snark'
    # counter: first stage at least 8 steps past the crossing
    cc, ctin, cout, _ = counter(k)
    ctr = lambda k: place_part(cc, dict(tin=ctin, out=cout), 'id', 'tin', CP, k)
    k = -200
    while vrange(ctr(k).cells)[0] < v_and + 8:
        k += 1
    C = ctr(k)
    parts['counter'] = C.cells
    trs['ctr_in'] = C.trs['tin']
    trs['ovf'] = C.trs['out']          # lane only (timing measured later)
    # overflow jog: SE -> NE (J1), NE -> SE (J2). The native latch reads on the lane 18 SW of G1,
    # so the clock passes J2 on its SW side at 18 lanes (safe for every Snark variant, measured).
    if trs['ovf'][0] == SE:              # even k: the overflow leaves SE; jog it NE first
        c_J1, j1 = turn_after(C.cells, trs['ovf'], NE, gap)
        parts['J1'] = c_J1
    else:                                # odd k: it already leaves NE
        c_J1, j1 = frozenset(), trs['ovf']
    # the clock copy runs SE past the tap, the copy Snark, the counter and J1: clear all of them
    umax = max(urange(c)[1] for c in (c_tap, c_Sc, C.cells) + ((c_J1,) if c_J1 else ()))
    for kk in range(-100, 400):
        c_J2, j2 = turn(j1, SE, kk)
        if near(c_J2, c_J1 | C.cells, 4):
            continue
        if (j2[1] - 18) / 2 >= umax + clock_clear:
            break
    parts['J2'] = c_J2
    # native latch (G2 lane = G1 lane - 18), placed after J2
    lat = lambda k: place_part(LATCH_HOME, LATCH_TRS, 'id', 'G1', j2, k)
    k = -100
    while near(lat(k).cells, c_J2 | c_J1 | C.cells, 6) or vrange(lat(k).cells)[0] < vrange(c_J2)[1] + 4:
        k += 1
    Lt = lat(k)
    parts['latch'] = Lt.cells
    for nm in ('G1', 'G2', 'P', 'O2', 'O1'):
        trs[nm] = Lt.trs[nm]
    parts['e_O1'] = _eater_at(trs['O1'], urange(Lt.cells)[1] + 4)
    # ROM survivors' eater, NE of the crossing
    parts['e_rom'] = _eater_at(trs['rom'], CP[1] / 2 + 14)
    return dict(parts=parts, trs=trs, k=ksize)


def _eater_at(tr, u_at):
    """Eater on NE- or SW-going trajectory tr, placed so it starts near u = u_at."""
    best = None
    for k in range(-400, 400):
        e = eater(tr, k)
        lo, hi = urange(e)
        if (tr[0] == NE and lo >= u_at) or (tr[0] == SW and hi <= u_at):
            return e
    raise ValueError('eater placement failed')


def build_clock(G2, L_K=-60, gap=10):
    """Clock tap on the clock line (NE-going on lane L_K, NW of the read leg) and the Snark S_k that
    turns its back output onto the latch read lane G2 (SE-going). The parity of L_K is adjusted if
    needed. Returns dict(parts, trs) with trs['K'] (clock-line input), trs['K1'] (continuation),
    trs['clk'] (the clock copy on G2's lane, timed for trs['K'])."""
    for LK in (L_K, L_K - 1):
        K = ((1, -1), LK, 0)
        c_t0, f0, b0 = split(K, 0)
        hit = None
        for k in range(-400, 400):
            c_s, o = turn(b0, SE, k)
            if o[1] == G2[1]:
                hit = (k, c_s)
                break
        if hit:
            break
    assert hit, 'no clock Snark position for this lane'
    c_s = hit[1]
    # slide the tap along K until S_k is at least `gap` downstream (SW) of the tap
    for kt in range(-400, 400):
        c_t, f, b = split(K, kt)
        if near(c_t, c_s, 6):
            continue
        dproj = min(y - x for x, y in c_s) - max(y - x for x, y in c_t)   # SW projection gap
        if dproj >= gap:
            break
    # S_k's output for this tap's back output timing
    c_s2, clk = None, None
    for k in range(-400, 400):
        cs, o = turn(b, SE, k)
        if o[1] == G2[1] and cs == c_s:
            c_s2, clk = cs, o
            break
    assert clk is not None
    return dict(parts=dict(ktap=c_t, S_k=c_s2), trs=dict(K=K, K1=f, clk=clk))


def loop_of_period(start, Hper, a=6, c=64, side='L', mirror=False):
    """Splitter + 4 Snark loop (loop2) whose period is exactly Hper, by searching the long side b.
    Period grows by 8 per diagonal step of b (2 projection units)."""
    L = loop2(start, a, 300, c, side, mirror)
    assert L is not None
    p0 = L['period']
    assert (Hper - p0) % 8 == 0, ('period residue mismatch', Hper % 8, p0 % 8)
    b = 300 + 2 * (Hper - p0) // 8
    for db in (0, -1, 1, -2, 2):
        L = loop2(start, a, b + db, c, side, mirror)
        if L is not None and L['period'] == Hper:
            return L
    raise ValueError('could not hit period %d' % Hper)


def shift_loop(L, ax, ay):
    """Translate a loop dict (cells, parts, start, back) by (ax, ay)."""
    return dict(cells=shift(L['cells'], ax, ay), period=L['period'],
                back=tr_shift(L['back'], ax, ay), start=tr_shift(L['start'], ax, ay),
                parts=[shift(p, ax, ay) for p in L['parts']])


def just_upstream(cells, tr, gap=6):
    """Retime trajectory tr (by multiples of 4 ticks, either sign) so that at t = 0 its glider is
    exactly `gap` (projection units, +-1) before the first cell of `cells` along tr's direction.
    Unlike upstream(), this also pulls a glider forward when it starts too far upstream."""
    d = tr[0]
    pmin = min(d[0] * x + d[1] * y for x, y in cells)
    gx, gy = glider_pos(tr, 0)
    need = d[0] * gx + d[1] * gy - (pmin - gap)
    return tr_delay(tr, 4 * ((need + 1) // 2))


def loop_injections(L, back_taus):
    """Injection schedule that fills loop L so that, from t = 0 on, its back output emits gliders with
    the given taus (mod period). Returns [(t_s, cells)] with t_s in (-period, 0]: at time t_s the glider
    is placed just upstream of the loop's splitter. Gliders must be >= 115 ticks apart."""
    Pd = L['period']
    st = just_upstream(L['parts'][0], L['start'], 6)
    out = []
    for tb in back_taus:
        phi = L['start'][2] + (tb - L['back'][2])        # start-trajectory tau of the loop glider
        t_s = (phi - st[2]) % Pd
        if t_s > 0:
            t_s -= Pd
        out.append((t_s, glider_at(tr_delay(st, t_s), t_s)))
    out.sort(key=lambda z: z[0])
    return out


TB_ROM = 3      # ROM tau - copy tau at the AND crossing: a clean annihilation for an even NE lane (scan)


def build_rom(front, Hper, clear=12, a=6, c=64):
    """ROM loop for a unit: period Hper, splitter on a SW-going side whose back output runs NE on the
    ROM lane (2 v_and) through the AND crossing. Placed so its NE edge is `clear` steps SW of the
    counter and copy Snark. Returns the loop dict (cells, parts, start, back, period)."""
    rom_lane = front['trs']['rom'][1]
    L = loop_of_period(((-1, 1), rom_lane + 48, 0), Hper, a=a, c=c)
    assert L['back'][0] == (1, -1) and L['back'][1] == rom_lane, L['back']
    umin_front = min(urange(front['parts'][n])[0] for n in ('S_c', 'counter'))
    d = int(urange(L['cells'])[1] - (umin_front - clear)) + 1
    L = shift_loop(L, -d, d)                     # slide SW along the start lane
    assert urange(L['cells'])[1] <= umin_front - clear
    return L


def rom_back_taus(copy_tau_slot0, unused_slots, Hper, P=115):
    """Back-output taus (mod Hper) that delete the given slots of every frame."""
    return [(copy_tau_slot0 + s * P + TB_ROM) % Hper for s in unused_slots]


def loop_injection_abs(L, back_tau):
    """(t_s, cells): put a glider just upstream of loop L's splitter at time t_s so that its FIRST
    back-output emission has exactly tau back_tau (no reduction mod the period)."""
    st = just_upstream(L["parts"][0], L["start"], 6)
    phi = L['start'][2] + (back_tau - L['back'][2])
    t_s = phi - st[2]
    return t_s, glider_at(tr_delay(st, t_s), t_s)
