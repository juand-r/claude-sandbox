"""Static circuit parts, extracted from the Life Lexicon diagrams, with measured input/output glider trajectories.

A glider trajectory is (d, L, tau):
  d   = (dx, dy) direction, each ±1 (y grows downwards)
  L   = lane: x - y if dx == dy else x + y, of the bounding-box corner of the phase-0 glider
  tau = t - 4 * dx * x  for the phase-0 glider with corner at (x, y) at time t
Two gliders with equal (d, L, tau) are the same glider. Everything else in the project is built on this triple.
"""
import json, os, re
from lifekit import *

LEX = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "lexicon_parts.json")))


def lane(d, x, y):
    return x - y if d[0] == d[1] else x + y


def traj(d, x, y, t=0):
    return (d, lane(d, x, y), t - 4 * d[0] * x)


def glider_at(tr, t):
    """Cells at time t of the glider with trajectory tr."""
    d, L, tau = tr
    # phase-0 instants are t0 with (t0 - tau) divisible by 4
    p = (t - tau) % 4
    x = (t - p - tau) // 4 * d[0]
    y = x - L if d[0] == d[1] else L - x
    return glider(d, x, y, p)


def glider_pos(tr, t):
    d, L, tau = tr
    p = (t - tau) % 4
    x = (t - p - tau) // 4 * d[0]
    return (x, x - L if d[0] == d[1] else L - x)


def find_gliders(cells, t):
    """All free gliders in the cell set at time t as trajectories, plus the remaining cells."""
    out = []
    rest = set()
    for o in census(cells):
        if o[0] == "G":
            d = o[1]
            for p in range(4):
                n = _phase[(d, p)]
                if n[0] == _n(o[3]):
                    x = o[2][0] - n[1][0]; y = o[2][1] - n[1][1]
                    out.append(traj(d, x, y, t - p))
                    break
        else:
            rest |= o[3]
    return out, frozenset(rest)


def _n(c):
    x0 = min(x for x, _ in c); y0 = min(y for _, y in c)
    return frozenset((x - x0, y - y0) for x, y in c)


_phase = {}
for _d in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
    for _p in range(4):
        _c = glider(_d, 0, 0, _p)
        _phase[(_d, _p)] = (_n(_c), (min(x for x, _ in _c), min(y for _, y in _c)))


def tr_transform(tr, m):
    """Trajectory under a lattice symmetry m (matrix tuple)."""
    g = glider_at(tr, 0)
    h = transform(g, m)
    # find the trajectory by matching at t = 0..3
    for t in range(4):
        gs, _ = find_gliders(run(h, t), t)
        if gs:
            return gs[0]
    raise ValueError


def tr_shift(tr, ax, ay):
    d, L, tau = tr
    return (d, L + (ax - ay if d[0] == d[1] else ax + ay), tau - 4 * d[0] * ax)


def split_static(p):
    """Split a diagram into stable 8-connected objects and the rest (signals, ghost markers)."""
    stat = set(); act = []
    for c in clusters(p, 1):
        if run(c, 2) == c and run(c, 1) == c:
            stat |= c
        else:
            act.append(c)
    return frozenset(stat), act


def diagrams(name):
    out = []; cur = []
    for l in LEX[name].split("\n"):
        if re.fullmatch(r"[.O]+", l) and len(l) > 4:
            cur.append(l)
        else:
            if cur:
                out.append("\n".join(cur)); cur = []
    if cur:
        out.append("\n".join(cur))
    return out


HERSCHEL = parse_plain("O..\nO.O\nOOO\n..O")


def signals(cells, t):
    """(gliders as trajectories, other spaceships as (kind, dir, corner), remaining cells)."""
    gs, rest = find_gliders(cells, t)
    ships = []; other = set()
    for o in census(rest):
        if o[0] in ("LWSS", "MWSS", "HWSS"):
            ships.append((o[0], o[1], o[2]))
        else:
            other |= o[3]
    return gs, ships, frozenset(other)
