"""Circuit parts as (cells, input trajectory) pairs, placement by lattice symmetry + translation,
and measurement of input/output behaviour by direct simulation (nothing is assumed).

Trajectory tr = (d, L, tau): direction d=(dx,dy) in {+-1}^2 (y grows downward), lane L, and
tau = t - 4*dx*x, where (x, y) is the corner of the phase-0 glider at time t (see parts.py)."""
from parts import *


def tr_delay(tr, dt):
    """Same lane, dt ticks later."""
    d, L, tau = tr
    return (d, L, tau + dt)


def time_at(tr, x):
    """Time at which the glider on trajectory tr has phase-0 corner at column x (x on the lane)."""
    d, L, tau = tr
    return tau + 4 * d[0] * x


class Part:
    def __init__(s, name, cells, tin, sym="id", shift=(0, 0)):
        s.name, s.cells, s.tin = name, frozenset(cells), tin
        s.sym, s.shift = sym, shift

    def placed(s, sym, ax, ay):
        """New part = transform by SYM[sym] (about the origin) then translate by (ax, ay)."""
        m = SYM[sym]
        c = shift(transform(s.cells, m), ax, ay)
        t = tr_shift(tr_transform(s.tin, m), ax, ay)
        return Part(s.name, c, t, sym, (ax, ay))


def align(part, sym, target, k=0):
    """Place `part` (transformed by sym) so that its input lane equals target's lane.
    k slides the part along the lane by k diagonal steps (k>0 moves it downstream)."""
    m = SYM[sym]
    t0 = tr_transform(part.tin, m)
    d, L, _ = t0
    dt, Lt, _ = target
    assert d == dt, (d, dt)
    dl = Lt - L
    # a shift (ax, ay) changes the lane by ax-ay (dx==dy) or ax+ay; pick ay=0
    ax, ay = dl, 0
    ax += k * d[0]; ay += k * d[1]
    return part.placed(sym, ax, ay)


def feed(static, trs, T=None, pad=None):
    """Run static cells plus input gliders (trajectories, taken at t=0) for T ticks;
    return (output trajectories, remaining cells)."""
    c = set(static)
    for tr in trs:
        g = glider_at(tr, 0)
        assert not (g & set(static)), "input glider overlaps part at t=0"
        c |= g
    if T is None:
        T = 600
    f = run(frozenset(c), T, pad=pad)
    return find_gliders(f, T)


# ---------------------------------------------------------------- counter (ripple chain of CC semi-Snarks)
def _cc_semisnark():
    p = parse_plain(diagrams('CC semi-Snark')[0])
    _, rest = find_gliders(p, 0)
    part = Part('CCss', rest, ((1, 1), 6, -23))
    # state 1: after one input glider the block at (10,10) has moved to (9,8)
    _, s1 = feed(part.cells, [tr_delay(part.tin, 40)], T=400)
    assert run(s1, 2) == s1 and len(s1) == len(part.cells)
    return part, s1


CC, CC_S1 = _cc_semisnark()
CC_OUT = ((1, -1), 7, 5)          # output trajectory (for the stage's own tin), measured: delay 28


def _apply(cells, sym, sh):
    return shift(transform(cells, SYM[sym]), *sh)


def counter(k, gap=8, preset=0):
    """k-stage ripple counter. Stage m alternates orientation id / fy so the chain zigzags east.
    preset: initial count V0 in [0, 2^k); stage m starts in state bit m of V0.
    Returns (cells, input trajectory, output trajectory of the overflow for the stage-0 tin)."""
    stages = []   # (sym, shift)
    sym, sh = 'id', (0, 0)
    stages.append((sym, sh))
    out = CC_OUT
    for m in range(1, k):
        sym = 'fy' if m % 2 else 'id'
        t0 = tr_transform(CC.tin, SYM[sym])
        d, L, _ = t0
        dl = out[1] - L
        # gap measured as in the tested 3-stage chain: shift (dl + kk*d0, kk*d1) with kk chosen by scan
        prev_cells = _apply(CC.cells, *stages[-1])
        best = None
        for kk in range(-60, 60):
            c = _apply(CC.cells, sym, (dl + kk * d[0], kk * d[1]))
            if not any((x + a, y + b) in prev_cells for x, y in c for a in range(-3, 4) for b in range(-3, 4)):
                if best is None or abs(kk - gap) < abs(best - gap):
                    best = kk
        sh = (dl + best * d[0], best * d[1])
        stages.append((sym, sh))
        out = tr_shift(tr_transform(CC_OUT, SYM[sym]), *sh)
    cells = set()
    for m, (sym, sh) in enumerate(stages):
        cells |= _apply(CC_S1 if (preset >> m) & 1 else CC.cells, sym, sh)
    return frozenset(cells), CC.tin, out, stages


# ---------------------------------------------------------------- generic placed parts with one in, one out
import json as _json
_SN = _json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "snarks.json")))
SNARKS = [(frozenset(map(tuple, v['cells'])), (tuple(v['tin'][0]), v['tin'][1], v['tin'][2]),
           (tuple(v['tout'][0]), v['tout'][1], v['tout'][2])) for k, v in sorted(_SN.items())]


def place_io(cells, tin, tout, sym, target, k=0):
    """Place a static part with measured (tin -> tout) so that its input lane is target's lane,
    slid k diagonal steps downstream. Returns (cells, output trajectory for the target input timing)."""
    m = SYM[sym]
    t0 = tr_transform(tin, m)
    o0 = tr_transform(tout, m)
    d, L, _ = t0
    assert d == target[0]
    ax, ay = target[1] - L + k * d[0], k * d[1]
    if d[0] != d[1]:   # lane = x + y: shift (ax, ay) changes lane by ax + ay
        ax, ay = target[1] - L + k * d[0], k * d[1]
        # lane change = ax + ay = target-L + k*(d0+d1) = target-L since d0 = -d1
    c = shift(transform(cells, m), ax, ay)
    tin_p = tr_shift(t0, ax, ay)
    out_p = tr_shift(o0, ax, ay)
    assert tin_p[1] == target[1], (tin_p, target)
    dt = target[2] - tin_p[2]
    return c, tr_delay(out_p, dt)


def turn(target, dout, k=0, variants=None):
    """Snark on target's lane (slid k steps) turning it to direction dout. Returns (cells, out_tr).
    variants: Snark variant indices to try, in order (default: all)."""
    for vi in (variants if variants is not None else range(len(SNARKS))):
        cells, tin, tout = SNARKS[vi]
        for sym in SYM:
            m = SYM[sym]
            if tr_transform(tin, m)[0] == target[0] and tr_transform(tout, m)[0] == dout:
                return place_io(cells, tin, tout, sym, target, k)
    raise ValueError("no snark for %s -> %s" % (target[0], dout))


def check_io(cells, tin_tr, expect, T=None):
    """Simulate one glider through cells; assert the output is exactly `expect` and cells restored."""
    o, r = feed(cells, [tin_tr], T=T or 800, pad=None)
    return o == [expect] and r == frozenset(cells), o


def upstream(cells, tr, gap=12):
    """Delay trajectory tr (whole multiples of 4 ticks) so that at t=0 the glider is at least `gap`
    (in projection units d.(x,y)) before every cell of `cells`."""
    d = tr[0]
    pmin = min(d[0] * x + d[1] * y for x, y in cells)
    gx, gy = glider_pos(tr, 0)
    p0 = d[0] * gx + d[1] * gy
    need = p0 - (pmin - gap)
    if need <= 0:
        return tr
    return tr_delay(tr, 4 * ((need + 1) // 2))


from lifekit import _BASE as _LKB
EATER = parse_plain(_LKB['eater'])
_EATER_CANON = {(1, 1): ('id', -8, -8), (1, -1): ('r270', -6, 8), (-1, 1): ('r90', -6, 8), (-1, -1): ('r180', -8, -8)}


def eater(tr, k=0):
    """eater1 that absorbs the glider on trajectory tr; placed about 20+k steps downstream of its t=0 position."""
    d = tr[0]
    sym, ax, ay = _EATER_CANON[d]
    gx, gy = glider_pos(tr, 0)
    return shift(transform(EATER, SYM[sym]), gx + (20 + k) * d[0] + ax, gy + (20 + k) * d[1] + ay)


def place_multi(cells, tin, touts, sym, target, k=0):
    """Like place_io but for a part with several outputs. Returns (cells, [out trajectories])."""
    m = SYM[sym]
    t0 = tr_transform(tin, m)
    d, L, _ = t0
    assert d == target[0]
    ax, ay = target[1] - L + k * d[0], k * d[1]
    c = shift(transform(cells, m), ax, ay)
    tin_p = tr_shift(t0, ax, ay)
    assert tin_p[1] == target[1], (tin_p, target)
    dt = target[2] - tin_p[2]
    return c, [tr_delay(tr_shift(tr_transform(o, m), ax, ay), dt) for o in touts]


def _splitter():
    p = parse_plain(diagrams('splitter')[0])
    gs, S = find_gliders(p, 0)
    tin = gs[-1]
    o, r = feed(S, [upstream(S, tin, 8)], T=800)
    assert r == S and len(o) == 2
    # outputs for the input exactly at tin (time-shift back)
    dt = upstream(S, tin, 8)[2] - tin[2]
    fwd = [q for q in o if q[0] == tin[0]][0]
    back = [q for q in o if q[0] != tin[0]][0]
    return S, tin, tr_delay(fwd, -dt), tr_delay(back, -dt)


SPLIT_CELLS, SPLIT_TIN, SPLIT_FWD, SPLIT_BACK = _splitter()


def split(target, k=0, mirror=False):
    """Splitter on target's lane. Returns (cells, forward_tr, backward_tr).
    The native splitter shifts the forward lane by +22 and the backward lane by +48 (to its right);
    mirror=True uses the reflected splitter (shifts to the left)."""
    d = target[0]
    for sym in SYM:
        m = SYM[sym]
        det = m[0] * m[3] - m[1] * m[2]
        if (det < 0) != mirror:
            continue
        if tr_transform(SPLIT_TIN, m)[0] == d:
            c, (f, b) = place_multi(SPLIT_CELLS, SPLIT_TIN, [SPLIT_FWD, SPLIT_BACK], sym, target, k)
            return c, f, b
    raise ValueError(d)


LEFT = {(1, -1): (-1, -1), (-1, -1): (-1, 1), (-1, 1): (1, 1), (1, 1): (1, -1)}     # counterclockwise on screen
RIGHT = {v: k for k, v in LEFT.items()}


def loop(start, ks, k1, k2, k3, side='L', mirror=False):
    """Glider loop: splitter on `start` (slide ks), then four Snark turns (same side).
    Snark 4 is slid to close the loop onto start's lane, if possible.
    Returns dict(cells, period, back=backward output trajectory for a glider at `start`,
    parts=[...]) or None if the loop cannot be closed with these slides."""
    T = LEFT if side == 'L' else RIGHT
    c0, f, b = split(start, ks, mirror)
    c1, t1 = turn(f, T[f[0]], k1)
    c2, t2 = turn(t1, T[t1[0]], k2)
    c3, t3 = turn(t2, T[t2[0]], k3)
    # find k4 so that the 4th turn lands on start's lane
    for k4 in range(-400, 400):
        c4, t4 = turn(t3, T[t3[0]], k4)
        if t4[0] == start[0] and t4[1] == start[1]:
            cells = c0 | c1 | c2 | c3 | c4
            return dict(cells=cells, period=t4[2] - start[2], back=b, start=start,
                        slides=(ks, k1, k2, k3, k4))
    return None


def check_loop(L, cycles=3, extra_gliders=()):
    """Inject one glider at L['start'] (moved upstream so it does not overlap), run `cycles` periods,
    and check: loop cells intact, exactly the expected backward outputs, glider still circulating."""
    cells, P = L['cells'], L['period']
    st = upstream(L['parts'][0], L['start'], 6)       # just before the splitter; must be after S4
    g = glider_at(st, 0)
    assert not any((x + a, y + b) in cells for x, y in g for a in range(-2, 3) for b in range(-2, 3)), \
        "no room for the glider between S4 and the splitter"
    dt = st[2] - L['start'][2]
    T = cycles * P + 200
    o, r = feed(cells, [st], T=T, pad=T // 4 + 100)
    exp_out = [tr_delay(L['back'], dt + j * P) for j in range(cycles + 1)]
    return o, r, exp_out


def _proj(cells, d):
    return [d[0] * x + d[1] * y for x, y in cells]


def slide_for_gap(make, prev_cells, tr, gap):
    """Find the slide k so that the part made by make(k) starts `gap` projection units after
    the furthest cell of prev_cells along tr's direction. make(k) -> (cells, ...)."""
    d = tr[0]
    pmax = max(_proj(prev_cells, d))
    c0 = make(0)[0]
    pmin = min(_proj(c0, d))
    return -(-(pmax + gap - pmin) // 2)      # ceil


def turn_after(prev_cells, tr, dout, gap):
    k = slide_for_gap(lambda k: turn(tr, dout, k), prev_cells, tr, gap)
    return turn(tr, dout, k)


def loop2(start, a, b, c, side='L', mirror=False):
    """Loop with side gaps a (splitter->S1), b (S1->S2), c (S2->S3); S4 closes the loop."""
    T = LEFT if side == 'L' else RIGHT
    c0, f, bk = split(start, 0, mirror)
    c1, t1 = turn_after(c0, f, T[f[0]], a)
    c2, t2 = turn_after(c1, t1, T[t1[0]], b)
    c3, t3 = turn_after(c2, t2, T[t2[0]], c)
    for k4 in range(-2000, 2000):
        c4, t4 = turn(t3, T[t3[0]], k4)
        if t4[0] == start[0] and t4[1] == start[1]:
            return dict(cells=c0 | c1 | c2 | c3 | c4, period=t4[2] - start[2], back=bk, start=start,
                        parts=[c0, c1, c2, c3, c4])
    return None


def verify_loop(L, cycles=3):
    """Strict check: after exactly `cycles` periods the pattern is the loop + the same glider at the
    same place, plus the expected backward outputs (and nothing else)."""
    cells, P = L['cells'], L['period']
    st = upstream(L['parts'][0], L['start'], 6)
    dt = st[2] - L['start'][2]
    T = cycles * P
    f = run(cells | glider_at(st, 0), T, pad=T // 4 + 100)
    gs, rest = find_gliders(f, T)
    exp = sorted([tr_delay(st, T)] + [tr_delay(L["back"], dt + j * P) for j in range(cycles)
                         if time_free(L['back'], dt + j * P, T)])
    return rest == cells and sorted(gs) == exp, gs, exp


def time_free(tr, dt, T):
    """True if the backward-output glider emitted for delay dt already exists at time T (rough: tau+dt < T-40)."""
    return tr[2] + dt < T - 40


# ---------------------------------------------------------------- latch: Callahan's bistable switch
def _bistable():
    import json as _j, re as _re
    L = _j.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "lexicon_parts.json")))
    txt = L.get('bistable switch')
    assert txt is not None, "bistable switch missing from lexicon_parts.json"
    lines = [l for l in txt.split('\n') if _re.fullmatch(r'[.O]+', l) and len(l) > 20]
    gs, S = find_gliders(parse_plain('\n'.join(lines)), 0)
    g2, g1 = sorted(gs, key=lambda t: t[1])     # lane -4 (read), lane 14 (set)
    assert g2[1] == -4 and g1[1] == 14
    return S, g1, g2


LATCH_HOME, LATCH_SET_TR, LATCH_READ_TR = _bistable()   # SE gliders; set lane 14, read lane -4 (native)
