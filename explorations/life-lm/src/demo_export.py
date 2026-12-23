"""Data for the in-browser counter demo (web/counter.js): the six semi-Snark stages of a unit's counter, each
in its two states, an eater that absorbs the overflow glider (in the machine the overflow sets the latch),
and the input glider. Writes web/counter.json.

It also checks the demo's procedure with the dense stepper and writes the results to web/counter_check.json,
which tests/demo_check.js compares with the browser code run under node:
  - the demo grid is the box BOX; after every generation, cells within MARGIN of its edge are deleted (so
    gliders that leave, such as the overflow, vanish);
  - an input glider is added at a fixed spot every GAP generations (the machine's slots are 115 apart);
  - after the last glider and SETTLE more generations, the counter must read (preset + n) mod 64, with every
    stage cleanly in one of its two states;
  - the overflow is detected from the pattern: a small PROBE box on the overflow lane, between the last stage
    and the eater; an overflow is counted when a cell appears in it after QUIET empty generations. The number
    counted must be floor((preset + n) / 64).
A carry takes about 106 generations per stage, so while gliders keep coming the stages are seldom all at rest;
the machine never reads the count, only the final carry.

    .venv/bin/python src/demo_export.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from circuit import counter, eater, CC, CC_S1, _apply
from parts import glider_at, glider_pos
from lifekit import run

K = 6
BOX = (-48, -64, 168, 84)        # x0, y0, x1, y1 (exclusive) of the demo grid
MARGIN = 2
GAP = 120                        # generations between injected gliders
SETTLE = 800                     # a full 6-stage carry settles in under 600 generations
CHECKS = [(0, (1, 2, 3, 4, 8, 63, 64, 65, 70)), (21, (1, 22, 42, 43, 44, 50)), (63, (1, 2, 64, 65))]
PROBE_CHECKS = [(0, 70), (21, 42), (21, 43), (63, 65)]
QUIET = 20
WEB = os.path.join(os.path.dirname(__file__), '..', 'web')


def stage_states():
    _, tin, out, stages = counter(K, preset=0)
    st = [(sorted(_apply(CC.cells, sym, sh)), sorted(_apply(CC_S1, sym, sh))) for sym, sh in stages]
    return st, tin, out


def overflow_eater(st, out, gap=8):
    """eater1 on the overflow lane, `gap` projection units past the last stage; it must sit inside the box."""
    d = out[0]
    pmax = max(d[0] * x + d[1] * y for s in st for state in s for x, y in state)
    for k in range(-400, 400):
        e = eater(out, k)
        if min(d[0] * x + d[1] * y for x, y in e) > pmax + gap:
            x0, y0, x1, y1 = BOX
            assert all(x0 + MARGIN + 4 <= x < x1 - MARGIN - 4 and y0 + MARGIN + 4 <= y < y1 - MARGIN - 4
                       for x, y in e), 'eater outside the box'
            return sorted(e)
    raise ValueError('eater placement failed')


def input_glider(tin, gap=14):
    """The input glider, `gap` projection units before stage 0's nearest cell."""
    d = tin[0]
    pmin = min(d[0] * x + d[1] * y for x, y in _apply(CC.cells, 'id', (0, 0)))
    gx, gy = glider_pos(tin, 0)
    t = 4 * ((pmin - gap - (d[0] * gx + d[1] * gy)) // 2)
    return sorted(glider_at(tin, t))


def probe_box(st, out, eat):
    """x0, y0, x1, y1 (exclusive): the overflow glider's bounding box, grown by 1, where it is halfway between
    the last stage and the eater. No stage or eater cell may lie in it."""
    d = out[0]
    pmax = max(d[0] * x + d[1] * y for s in st for state in s for x, y in state)
    pe = min(d[0] * x + d[1] * y for x, y in eat)
    for t in range(-4000, 4000):
        c = glider_at(out, t)
        if abs(sum(d[0] * x + d[1] * y for x, y in c) / len(c) - (pmax + pe) / 2) < 1:
            xs, ys = [x for x, y in c], [y for x, y in c]
            box = (min(xs) - 1, min(ys) - 1, max(xs) + 2, max(ys) + 2)
            static = {tuple(p) for s in st for state in s for p in state} | set(map(tuple, eat))
            assert not [p for p in static if box[0] <= p[0] < box[2] and box[1] <= p[1] < box[3]]
            return box
    raise ValueError('probe placement failed')


def cells_for(st, value):
    c = set()
    for m, (s0, s1) in enumerate(st):
        c |= set(map(tuple, s1 if (value >> m) & 1 else s0))
    return c


def stage_bits(cells, st):
    """Per stage: 0 or 1 if its cells match that state, None while it is changing."""
    bits = []
    for s0, s1 in st:
        a, b = set(map(tuple, s0)), set(map(tuple, s1))
        on0, on1 = a - b, b - a
        if on0 <= cells and not on1 & cells:
            bits.append(0)
        elif on1 <= cells and not on0 & cells:
            bits.append(1)
        else:
            bits.append(None)
    return bits


def value(cells, st):
    bits = stage_bits(cells, st)
    return None if None in bits else sum(b << m for m, b in enumerate(bits))


def step(cells):
    x0, y0, x1, y1 = BOX
    nxt = run(frozenset(cells), 1)
    return {(x, y) for x, y in nxt if x0 + MARGIN <= x < x1 - MARGIN and y0 + MARGIN <= y < y1 - MARGIN}


def count_overflows(st, eat, glider, probe, preset, n):
    """Inject n gliders GAP apart, settle, and count the overflows seen at the probe."""
    cells = cells_for(st, preset) | set(map(tuple, eat))
    count, quiet = 0, QUIET
    for t in range(n * GAP + SETTLE):
        if t % GAP == 0 and t // GAP < n:
            cells |= set(map(tuple, glider))
        cells = step(cells)
        hit = any(probe[0] <= x < probe[2] and probe[1] <= y < probe[3] for x, y in cells)
        if hit and quiet >= QUIET:
            count += 1
        quiet = 0 if hit else quiet + 1
    return count


def check(st, eat, glider, preset, ns):
    """One continuous run; at each n in ns, a copy is left to settle and read."""
    eat = set(map(tuple, eat))
    cells, out = cells_for(st, preset) | eat, []
    for n in range(1, max(ns) + 1):
        cells |= set(map(tuple, glider))
        if n in ns:
            c = set(cells)
            for _ in range(SETTLE):
                c = step(c)
            v = value(c, st)
            assert v == (preset + n) % 2 ** K and c == cells_for(st, v) | eat, (preset, n, v)
            out.append(dict(preset=preset, n=n, value=v, cells=sorted(c)))
        for _ in range(GAP):
            cells = step(cells)
    return out


def main():
    st, tin, out = stage_states()
    glider = input_glider(tin)
    eat = overflow_eater(st, out)
    probe = probe_box(st, out, eat)
    os.makedirs(WEB, exist_ok=True)
    json.dump(dict(box=BOX, margin=MARGIN, gap=GAP, settle=SETTLE, k=K, glider=glider, stages=st, eater=eat,
                   probe=probe, quiet=QUIET),
              open(os.path.join(WEB, 'counter.json'), 'w'))
    results = []
    for preset, ns in CHECKS:
        results += check(st, eat, glider, preset, ns)
        print('preset %d: settled values correct after %s gliders' % (preset, ', '.join(map(str, ns))))
    overflows = []
    for preset, n in PROBE_CHECKS:
        c = count_overflows(st, eat, glider, probe, preset, n)
        assert c == (preset + n) // 2 ** K, (preset, n, c)
        overflows.append(dict(preset=preset, n=n, overflows=c))
        print('preset %d, %d gliders: %d overflow(s) seen at the probe, as expected' % (preset, n, c))
    json.dump(dict(settled=results, overflows=overflows), open(os.path.join(WEB, 'counter_check.json'), 'w'))
    print('wrote web/counter.json and web/counter_check.json (%d checkpoints)' % len(results))


if __name__ == '__main__':
    main()
