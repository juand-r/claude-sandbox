"""HashLife (lifelib) runner for cell sets. One lifetree per process."""
import numpy as np
import lifelib

_SESS = lifelib.load_rules('b3s23')
_LT = _SESS.lifetree(memory=8000)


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
