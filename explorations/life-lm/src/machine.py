"""Whole-machine geometry: unit 0's parts, the write leg, and how units translate.

Coordinates: u = (x - y) / 2 grows toward NE, v = (x + y) / 2 toward SE (see unit.py).
Unit i is unit 0 translated by i*T_BODY and delayed by i*D_READ ticks, except for the write-leg
hairpin, which is translated by i*T_WRITE. The latch outputs P and O2 travel SE from the unit body to
the write leg; their path grows by (T_WRITE - T_BODY) = 31 SE steps per unit, which is just empty
space. With these numbers unit i writes bus slots X_i = 2N-2-2i and Y_i = 2N-1-2i (ARCHITECTURE.md).
"""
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
TB_WRITE = 8                    # bus tau - latch output tau at the write crossing (odd b: clean, scan)


def frame_len(N):
    return (2 * N + GUARD) * P_SLOT


class Geometry:
    """Unit 0's static parts and named trajectories (all taus for a read-leg slot-0 tau of 0)."""

    def __init__(s, N, v_write=1990):
        s.N = N
        s.H = frame_len(N)
        s.R0 = ((1, -1), 0, 0)
        s.front = build_front(s.R0)
        s.clock = build_clock(s.front['trs']['G2'])
        s.rom = build_rom(s.front, s.H)
        tr = dict(s.front['trs']); tr.update(s.clock['trs'])
        s.trs = tr
        # write leg: NE on an odd lane so that b = L_w - 82 is odd (wider annihilation window)
        Lw = 2 * v_write + 1
        s.Lw = Lw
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
    base = counter(6, preset=0)[0]
    off = (min(x for x, y in cc0) - min(x for x, y in base), min(y for x, y in cc0) - min(y for x, y in base))
    assert shift(base, *off) == cc0
    return shift(counter(6, preset=preset)[0], *off)
