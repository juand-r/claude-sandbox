"""Compile a binary threshold network into a Game of Life pattern.

Network: x_i(t+1) = [ sum_j W_ij x_j(t) >= theta_i ], W_ij in {-1, 0, +1}, exactly F = 2^k nonzeros
per row (k = counter stages), N units (a multiple of 4). The machine runs m = L/2 independent copies ("computations") of the network,
interleaved on the bus (L = bus latency in frames, even). Computation c starts from boot state
X0[c]. See docs/ARCHITECTURE.md for the design and machine.py for the geometry.

Building the t = 0 pattern: all static parts are placed; then an assembly simulation injects
gliders one at a time (ROM loop fills, the boot frames as if emitted by the bus source, the bus
source's own gliders for frame L, the clock glider for frame 0) and runs until every injection is
done. The pattern at that time, t_snap, is the machine.
"""
import math
import numpy as np
from machine import *
from hl import to_pattern, from_pattern

# Clock read window per counter size k: allowed copy-lane tau of the clock, in ticks after the copy tau
# of the frame's last data slot. Measured with worst-case inputs by tests/clock_window.py on a 20-tick
# grid (k = 3 at N = 8, k = 5 at N = 64, k = 6 at N = 64 and N = 128; 2026-12-23).
CLK_WINDOW = {3: (240, 680), 5: (300, 680), 6: (320, 680)}


def _leg_offenders(S, U, V, tr, a, b, dist):
    """Static cells (array S with rotated coordinates U, V) other than those of parts a and b that lie
    within `dist` of the path of a glider on trajectory tr, between the centres of a and b."""
    d = tr[0]
    along_u = d[0] != d[1]                        # NE / SW travel along u at fixed v; SE / NW along v
    cells = set().union(*(glider_at(tr, t) for t in range(4)))
    perp = [(x + y) / 2 if along_u else (x - y) / 2 for x, y in cells]
    p0, p1 = min(perp) - dist, max(perp) + dist
    rng = urange if along_u else vrange
    qa, qb = sum(rng(a)) / 2, sum(rng(b)) / 2
    q0, q1 = min(qa, qb), max(qa, qb)
    P_, Q_ = (V, U) if along_u else (U, V)
    m = (P_ >= p0) & (P_ <= p1) & (Q_ >= q0) & (Q_ <= q1)
    return [c for c in map(tuple, S[m].tolist()) if c not in a and c not in b]


def _part_offenders(S, part, dist):
    """Static cells not in `part` within Chebyshev distance `dist` of one of its cells."""
    xs = [c[0] for c in part]
    ys = [c[1] for c in part]
    m = ((S[:, 0] >= min(xs) - dist) & (S[:, 0] <= max(xs) + dist)
         & (S[:, 1] >= min(ys) - dist) & (S[:, 1] <= max(ys) + dist))
    out = []
    for x, y in map(tuple, S[m].tolist()):
        if (x, y) in part:
            continue
        if any((x + dx, y + dy) in part for dx in range(-dist, dist + 1) for dy in range(-dist, dist + 1)):
            out.append((x, y))
    return out


def _run_injections(p, inj, t_end, verbose=False, t0=None, t_start=None):
    """Advance lifelib pattern p from t_start (default: the first injection's time) to t_end,
    adding each injection (time, cells) at its time. Injections must be sorted by time and must not
    overlap live cells."""
    import time
    t = inj[0][0] if t_start is None else t_start
    k = 0
    next_report = len(inj) // 10
    while k < len(inj):
        if verbose and k >= next_report > 0:
            print('  assembly: %d / %d injections, t = %d, %.0f s' % (k, len(inj), t, time.time() - t0),
                  flush=True)
            next_report += len(inj) // 10
        ti = inj[k][0]
        assert ti >= t, (ti, t)
        if ti > t:
            p = p[ti - t]
            t = ti
        batch = set()
        while k < len(inj) and inj[k][0] == ti:
            batch |= inj[k][1]
            k += 1
        q = to_pattern(frozenset(batch))
        assert (p & q).population == 0, 'injection overlaps live cells at t=%d' % ti
        p = p + q
    assert t_end >= t
    return p[t_end - t] if t_end > t else p


class Compiled:
    def __init__(s, W, theta, boot, L=None, phase=1000, margin=80, ret_clear=36, ret_u_clear=23):
        W = np.asarray(W, dtype=int)
        N = W.shape[0]
        assert W.shape == (N, N) and set(np.unique(W)) <= {-1, 0, 1}
        F = int((W[0] != 0).sum())
        k = int(round(math.log2(F)))
        assert 2 ** k == F and all((W != 0).sum(1) == F), 'every row needs exactly F = 2^k nonzeros'
        assert k in CLK_WINDOW, 'clock window not measured for k = %d' % k
        s.F, s.k = F, k
        s.W, s.theta, s.N = W, np.asarray(theta, dtype=int), N
        s.T = s.theta + (W == -1).sum(1)              # hardware threshold on the frame-A count
        assert s.T.min() >= 1 and s.T.max() <= F, ('thresholds out of range', s.T.min(), s.T.max())
        g = Geometry(N, k)
        s.g, H, P = g, g.H, P_SLOT
        s.src, s.clk = build_sources(g)
        # ---- timing: D_wr (write-in tau 0 at unit 0 -> read tau at unit 0) and the clock offset
        CP = g.trs['copy']
        # return path: SW leg NW of the clock source, SE leg SW of it (-1975 and -45 for N = 64)
        v_ret0 = int(vrange(s.clk['cells'])[0] - ret_clear)
        u_t = int(math.floor(urange(s.clk['cells'])[0] - ret_u_clear))
        R = build_return(g, N, v_ret0, u_t)
        D0 = R['out'][2]
        w0, w1 = CLK_WINDOW[k]
        lo = (2 * N - 1) * P + w0 + margin              # clock window with margins
        hi = (2 * N - 1) * P + w1 - margin
        rhs = lambda L: L * H + (2 * N - 2) * P - CP[2] - g.tb_write   # D_wr + CLK = rhs(L)
        if L is None:
            L = 2
            while rhs(L) - lo < D0:
                L += 2
        n = max(0, -(-(rhs(L) - hi - D0) // 8))         # extra return steps (8 ticks each)
        R = build_return(g, N, v_ret0 - n, u_t)
        s.R, s.L, s.m = R, L, L // 2
        s.D_wr = R['out'][2]
        s.clk_off = rhs(L) - s.D_wr
        assert lo <= s.clk_off <= hi, (s.clk_off, lo, hi)
        if callable(boot):
            boot = boot(s.m)
        assert len(boot) == s.m, 'need %d boot states (one per computation)' % s.m
        s.boot = np.asarray(boot, dtype=int)
        # ---- global phase: frame 0 slot 0 passes the boot injection point at about t = phase
        s.u_inj = (urange(s.src['cells'])[1] + g.trs['P'][1] / 2) / 2      # between source and crossing
        x_inj = s.u_inj + g.Lw / 2
        s.E0 = phase - 4 * int(math.ceil(x_inj))
        s.build()

    # ---------------------------------------------------------------- bus bookkeeping
    def X(s, j): return 2 * s.N - 2 - 2 * j
    def Y(s, j): return 2 * s.N - 1 - 2 * j

    def frame_bits(s, x, kind):
        """Slots present in a frame carrying state x: kind 'A' has X_j = x_j, 'B' the complement."""
        out = []
        for j in range(s.N):
            vx = x[j] if kind == 'A' else 1 - x[j]
            out.append(s.X(j) if vx else s.Y(j))
        return sorted(out)

    def write_tau(s, f, slot):
        return s.E0 + f * s.g.H + slot * P_SLOT

    # ---------------------------------------------------------------- build
    def build(s):
        g, N, H = s.g, s.N, s.g.H
        static = set()
        inj = []
        s.groups = []          # per unit: (ROM loop + ROM eater cells, their fill injections)
        CP = g.trs['copy']
        for i in range(N):
            static |= g.body_cells(i, s.F - int(s.T[i]), include_rom=False)
            static |= g.hairpin_cells(i)
            Lr = shift_loop(g.rom, i * T_BODY[0], i * T_BODY[1])
            static |= Lr['cells']
            e_rom = shift(g.front['parts']['e_rom'], i * T_BODY[0], i * T_BODY[1])
            group_inj = []
            sel = set()
            for j in range(N):
                if s.W[i, j] > 0:
                    sel.add(s.X(j))
                elif s.W[i, j] < 0:
                    sel.add(s.Y(j))
            unused = [q for q in range(2 * N) if q not in sel]
            copy0 = g.body_tr('copy', i, s.E0 + s.D_wr)[2]       # copy tau of frame 0 slot 0, unit i
            for t_s, cells in loop_injections(Lr, rom_back_taus(copy0, unused, H)):
                inj.append((t_s + H, cells))                     # fill during (0, H]
                group_inj.append((t_s + H, cells))
            s.groups.append((Lr['cells'] | e_rom, group_inj))
        static |= s.src['cells'] | s.clk['cells'] | s.R['cells']
        s.static = frozenset(static)
        s.main_static = s.static - frozenset().union(*(c for c, _ in s.groups))
        n_group = sum(len(gi) for _, gi in s.groups)
        # boot frames, injected on the write-in lane between the source loop and unit 0's crossing
        for f in range(s.L):
            c, kind = f // 2, 'AB'[f % 2]
            for q in s.frame_bits(s.boot[c], kind):
                tr = g.write_in(0, s.write_tau(f, q))
                t = tr[2] + 4 * int(math.ceil(s.u_inj + g.Lw / 2))
                inj.append((t, glider_at(tr, t)))
        # the bus source's gliders: first emission = frame L
        for q in range(2 * N):
            inj.append(loop_injection_abs(s.src, s.write_tau(s.L, q)))
        # the clock source's glider: first emission = the clock of frame 0 at unit 0
        tauK0 = CP[2] + s.write_tau(0, 0) + s.D_wr + s.clk_off - g.trs['clk'][2]
        inj.append(loop_injection_abs(s.clk, tauK0))
        s.injections = sorted(inj, key=lambda z: z[0])
        s.main_injections = sorted(inj[n_group:], key=lambda z: z[0])
        assert len(s.main_injections) + n_group == len(inj)
        s.t_merge = max(t for _, gi in s.groups for t, _ in gi) + 1
        s.t_snap = s.injections[-1][0] + 200
        assert s.t_snap > s.t_merge
        s.check_layout()

    # ---------------------------------------------------------------- layout checks
    def check_layout(s, dist=3, part_clear=5):
        """Every glider path between two parts (write leg, return path, read leg, clock line) must
        keep `dist` cells away from all other static cells, and each global part (sources, return
        Snarks, end eaters) must keep `part_clear` cells away from all other static cells.
        The paths inside a unit are covered by tests/unit_check.py and tests/clock_window.py."""
        g, N = s.g, s.N
        S = np.array(sorted(s.static), dtype=np.int64)
        U = (S[:, 0] - S[:, 1]) / 2
        V = (S[:, 0] + S[:, 1]) / 2
        tap = lambda i: shift(g.front['parts']['tap'], i * T_BODY[0], i * T_BODY[1])
        ktap = lambda i: shift(g.clock['parts']['ktap'], i * T_BODY[0], i * T_BODY[1])
        hp, Rp = g.hairpin_cells, s.R['parts']
        legs = [('write-in', g.write_in(0, 0), s.src['cells'], hp(0))]
        legs += [('write %d' % i, g.write_out(i, 0), hp(i), hp(i + 1)) for i in range(N - 1)]
        legs += [('to A', s.R['inp'], hp(N - 1), Rp['A']),
                 ('A-B', s.R['legs'][0], Rp['A'], Rp['B']),
                 ('B-C', s.R['legs'][1], Rp['B'], Rp['C']),
                 ('C-D', s.R['legs'][2], Rp['C'], Rp['D']),
                 ('D-read', s.R['out'], Rp['D'], tap(0)),
                 ('clock-in', g.trs['K'], s.clk['cells'], ktap(0))]
        legs += [('read %d' % i, g.body_tr('R1', i), tap(i), tap(i + 1)) for i in range(N - 1)]
        legs += [('clock %d' % i, g.body_tr('K1', i), ktap(i), ktap(i + 1)) for i in range(N - 1)]
        legs += [('read end', g.body_tr('R1', N - 1), tap(N - 1), Rp['e_read']),
                 ('clock end', g.body_tr('K1', N - 1), ktap(N - 1), Rp['e_clock'])]
        for name, tr, a, b in legs:
            bad = _leg_offenders(S, U, V, tr, a, b, dist)
            assert not bad, 'glider path "%s" passes %d static cells, e.g. %s' % (name, len(bad), bad[:3])
        glob = dict(source=s.src['cells'], clock_source=s.clk['cells'], **Rp)
        for name, part in glob.items():
            bad = _part_offenders(S, part, part_clear)
            assert not bad, 'part "%s" is within %d cells of %d other static cells, e.g. %s' % (
                name, part_clear, len(bad), bad[:3])
        s.n_legs_checked = len(legs)
        s.legs = legs                       # kept for figures: (name, trajectory, from part, to part)

    def assemble(s, verbose=True, method='groups'):
        """Run the assembly simulation; returns the lifelib pattern at t_snap.
        method 'plain': one simulation of the whole machine with every injection.
        method 'groups': each unit's ROM loop (with its ROM eater) is filled in its own small
        simulation up to t_merge and then added to the main simulation, which holds everything
        else. Exact as long as nothing reaches a ROM loop or its stream before t_merge (the copies
        of frame 0 arrive much later); tests/assembly_check.py compares the two methods."""
        import time
        t0 = time.time()
        if method == 'plain':
            p = _run_injections(to_pattern(s.static), s.injections, s.t_snap, verbose, t0)
        else:
            assert method == 'groups'
            sub = None
            for cells, gi in s.groups:
                q = _run_injections(to_pattern(cells), sorted(gi, key=lambda z: z[0]), s.t_merge)
                if sub is not None:
                    assert (sub & q).population == 0
                sub = q if sub is None else sub + q
            if verbose:
                print('  %d ROM loops filled separately, %.1f s' % (len(s.groups), time.time() - t0), flush=True)
            before = [z for z in s.main_injections if z[0] <= s.t_merge]
            after = [z for z in s.main_injections if z[0] > s.t_merge]
            p = _run_injections(to_pattern(s.main_static), before, s.t_merge, verbose, t0,
                                t_start=min(before[0][0], s.t_merge) if before else s.t_merge)
            assert (p & sub).population == 0, 'ROM groups overlap the main pattern at t_merge'
            p = _run_injections(p + sub, after, s.t_snap, verbose, t0, t_start=s.t_merge)
        if verbose:
            print('assembled (%s): %d injections, t_snap = %d, population %d, %.1f s'
                  % (method, len(s.injections), s.t_snap, p.population, time.time() - t0), flush=True)
        return p

    # ---------------------------------------------------------------- decoding
    def sw_leg(s):
        """The return path's SW leg (trajectory for write-in tau 0) and its u range."""
        oB = s.R['legs'][1]
        uB = urange(s.R['parts']['B'])[0] - 4
        uC = urange(s.R['parts']['C'])[1] + 4
        return oB, uC, uB

    def decode_window(s, cells, t):
        """Gliders on the SW leg at time t -> {(frame, slot)}. Asserts every glider is on the grid."""
        oB, uC, uB = s.sw_leg()
        gs, _ = find_gliders(cells, t)
        out = set()
        for tr in gs:
            if tr[:2] != oB[:2]:
                continue
            d = tr[2] - oB[2] - s.E0
            f, r = divmod(d, s.g.H)
            assert r % P_SLOT == 0 and r // P_SLOT < 2 * s.N, ('off-grid bus glider', tr)
            out.add((f, r // P_SLOT))
        return out

    def sw_region(s, p, t):
        """Cells of pattern p (at time t) inside a band around the SW leg."""
        oB, uC, uB = s.sw_leg()
        v0 = oB[1] / 2
        c = p.coords()
        if len(c) == 0:
            return frozenset()
        u = (c[:, 0] - c[:, 1]) / 2
        v = (c[:, 0] + c[:, 1]) / 2
        m = (np.abs(v - v0) <= 6) & (u > uC) & (u < uB)
        return frozenset(map(tuple, c[m].tolist()))

    def states_from_frames(s, frames):
        """{frame: set(slots)} -> {frame: x (array)} with the complement check per unit."""
        out = {}
        for f, slots in frames.items():
            kind = 'AB'[f % 2]
            x = np.zeros(s.N, dtype=int)
            for j in range(s.N):
                hx, hy = s.X(j) in slots, s.Y(j) in slots
                assert hx != hy, ('frame %d unit %d: X and Y both %s' % (f, j, hx))
                x[j] = hx if kind == 'A' else (not hx)
            out[f] = x
        return out

    def reference(s, steps):
        """Exact network trajectories: ref[c][k] = state of computation c after k steps."""
        ref = []
        for c in range(s.m):
            x = s.boot[c].copy()
            tr = [x]
            for _ in range(steps):
                x = (s.W @ x >= s.theta).astype(int)
                tr.append(x)
            ref.append(tr)
        return ref
