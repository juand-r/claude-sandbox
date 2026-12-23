"""HashLife (lifelib) runner for cell sets. One lifetree per process."""
import os
import numpy as np
import lifelib

_SESS = lifelib.load_rules('b3s23')
_LT = _SESS.lifetree(memory=int(os.environ.get('LIFE_MEMORY_MB', 8000)))   # MB before lifelib frees memory


def to_pattern(cells):
    p = _LT.pattern()
    if cells:
        a = np.array(sorted(cells), dtype=np.int64)
        p[a] = np.ones(len(a), dtype=np.uint64)
    return p


def from_pattern(p):
    c = p.coords()
    return frozenset(map(tuple, c.tolist()))


def hl_run(cells, T):
    """Cells after T generations (exact, unbounded plane)."""
    return from_pattern(to_pattern(cells)[T])


def run_with_injections(static, injections, t_end):
    """Start from `static` at time min(t_inj); add each injection's cells at its time; return the cell
    set at t_end. injections: [(t, cells)], any order. Asserts each injection lands on empty cells."""
    inj = sorted(injections, key=lambda z: z[0])
    t = inj[0][0] if inj else t_end
    p = to_pattern(static)
    for ti, cells in inj:
        if ti > t:
            p = p[ti - t]
            t = ti
        q = to_pattern(cells)
        assert (p & q).population == 0, ('injection overlaps live cells at t=%d' % ti)
        p = p + q
    if t_end > t:
        p = p[t_end - t]
    return from_pattern(p)
