"""Recompute the small facts that docs/paper/main.tex quotes about the trained model, its texts, the corpus and the
long run. Nothing here simulates Life: everything is read from the saved run (data/out/run128), the model
(data/runs/best_N128_F64), the corpus (data/open_k1000.txt) and the log of the run.

  .venv/bin/python tests/paper_facts.py              # Sections 3, 4 and 7-9: model, texts, corpus, run (about 30 s)
  .venv/bin/python tests/paper_facts.py --snapshot   # also Section 5: what is on the bus of the saved pattern (1-2 min)

The output is kept in data/out/paper_facts.log.
"""
import itertools, json, os, re, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
from lm import LM

RUN = os.path.join(ROOT, 'data/out/run128')
MODEL = os.path.join(ROOT, 'data/runs/best_N128_F64')
CORPUS = os.path.join(ROOT, 'data/open_k1000.txt')
WRITTEN = 300            # characters per text in the paper's figure (computation 0 wrote one more)
SETTLED = 2_000_000      # generation from which the population is called settled
MIN_OVERLAP = 100        # two texts "merge" if they agree over at least this many characters to the end


def trajectory(lm, x, steps):
    """[x(0), x(1), ..., x(steps)] of the free-running network."""
    out = [x]
    for _ in range(steps):
        out.append(lm.step(out[-1]))
    return out


def state_cycle(lm, x, limit=5000):
    """(step at which the free-running network first enters its cycle, length of the cycle)."""
    seen = {}
    for t in range(limit):
        k = x.tobytes()
        if k in seen:
            return seen[k], t - seen[k]
        seen[k] = t
        x = lm.step(x)
    raise RuntimeError('no cycle within %d steps' % limit)


def repeats_from(s, period):
    """1-based position from which every character of s equals the one a period later."""
    i = len(s) - period
    while i > 0 and s[i - 1] == s[i - 1 + period]:
        i -= 1
    return i + 1


def merge(a, b):
    """Earliest 1-based position in a from which a equals a shifted copy of b to the end: (position, shift) or None."""
    best = None
    for d in range(-len(a), len(a) + 1):
        lo, hi = max(0, -d), min(len(a), len(b) - d)
        i = hi
        while i > lo and a[i - 1] == b[i - 1 + d]:
            i -= 1
        if hi - i >= MIN_OVERLAP and (best is None or i + 1 < best[0]):
            best = (i + 1, d)
    return best


def model_facts(lm):
    W = lm.W.astype(int)
    T = lm.theta + (W == -1).sum(1)
    print('== Model (Section 3)')
    print('N = %d, nonzero weights per row %d..%d, in all %d; hardware thresholds T %d..%d'
          % (lm.N, (W != 0).sum(1).min(), (W != 0).sum(1).max(), (W != 0).sum(), T.min(), T.max()))


def baseline_facts():
    """Lookup tables of the most frequent next character, counted on the training split and scored on the validation
    split: the same split and the same scoring as the model's accuracy (the first validation character is predicted
    from a newline, as in src/exact_model.py)."""
    print('\n== Lookup-table baselines (Section 3)')
    s = open(CORPUS).read()
    n_val = len(s) // 20
    alpha = sorted(set(s))
    idx = {c: i for i, c in enumerate(alpha)}
    K, nl = len(alpha), idx['\n']
    A = np.array([idx[c] for c in s], dtype=np.int64)
    V, T = A[:n_val], A[n_val:]
    c1 = np.zeros((K, K), dtype=np.int64)
    np.add.at(c1, (T[:-1], T[1:]), 1)
    c2 = np.zeros((K, K, K), dtype=np.int64)
    np.add.at(c2, (T[:-2], T[1:-1], T[2:]), 1)
    p1 = np.concatenate([[nl], V[:-1]])               # the character before each validation character
    p2 = np.concatenate([[nl, nl], V[:-2]])           # the one before that
    r1, r2 = (c1.argmax(1)[p1] == V).sum(), (c2.argmax(2)[p2, p1] == V).sum()
    print('%d validation characters; most frequent next character after the last one: %d right (%.1f%%); '
          'after the last two: %d right (%.1f%%)' % (n_val, r1, 100 * r1 / n_val, r2, 100 * r2 / n_val))


def text_facts(lm, texts):
    print('\n== Texts and states of the long run (Sections 7 and 8)')
    states, trajs = [], []
    for c, (prompt, x, _) in enumerate(lm.prompts[:len(texts)]):
        traj = trajectory(lm, x, len(texts[c]))
        assert ''.join(lm.char(s) for s in traj[1:]) == texts[c], 'computation %d differs from the model' % c
        states += traj[1:]
        trajs.append(traj)
        start, length = state_cycle(lm, x)
        s = texts[c][:WRITTEN]
        r = repeats_from(s, length)
        print('text %d %-37r %d characters, equal to the model; state cycle of length %d entered at step %d; '
              'text repeats from its character %d (%d with the prompt)'
              % (c + 1, prompt, len(texts[c]), length, start, r, r + len(prompt)))
    # The bus carries the states in the order (step t, computation c), the starting states (t = 0) first.
    seen, first_old, last_new = set(), None, 0
    for t in range(max(map(len, trajs))):
        for c, traj in enumerate(trajs):
            if t >= len(traj):
                continue
            k = traj[t].tobytes()
            if k in seen:
                first_old = first_old or (t, c)
            elif t > 0:
                last_new = t
            seen.add(k)
    print('first state that the run has carried before: step %d of computation %d' % first_old)
    print('last step at which some computation is in a state that is new to the run: %d' % last_new)
    S = np.array(states)
    print('%d computed states, %d of them distinct' % (len(S), len({s.tobytes() for s in S})))
    print('units on at a step: %.1f%% of all, %.1f%% of the hidden ones' % (100 * S.mean(), 100 * S[:, 5 * lm.R:].mean()))
    print('units that are on at some step and off at another: %d of %d'
          % (((S.min(0) == 0) & (S.max(0) == 1)).sum(), lm.N))
    copies = S[:, :5 * lm.R].reshape(len(S), lm.R, 5)            # unit 5 j + k is copy j of character bit k
    split = (copies.min(1) != copies.max(1)).any(1)
    print('states in which the copies of at least one character bit disagree: %d of %d (%.1f%%)'
          % (split.sum(), len(S), 100 * split.mean()))
    for a, b in itertools.permutations(range(len(texts)), 2):
        m = merge(texts[a][:WRITTEN], texts[b][:WRITTEN])
        if m:
            print('text %d agrees with text %d, shifted by %d, from its character %d on' % (a + 1, b + 1, m[1], m[0]))


def cycle_facts(lm):
    print('\n== Cycles of the free-running model (Section 8)')
    starts = [('x(0)', lm.x0)] + [(repr(p), x) for p, x, _ in lm.prompts]
    res = [(name,) + state_cycle(lm, x) for name, x in starts]
    for name, start, length in res:
        print('%-40s enters a cycle of length %d at step %d' % (name, length, start))
    print('%d starts: latest entry at step %d; lengths %s'
          % (len(res), max(r[1] for r in res), sorted({r[2] for r in res})))


def corpus_facts(lm, texts):
    print('\n== What follows the prompts in the corpus (Section 8)')
    corpus = open(CORPUS).read()
    for c in range(len(texts)):
        prompt = lm.prompts[c][0]
        words = {}
        for m in re.finditer('(?<![a-z])' + re.escape(prompt), corpus):
            nxt = re.match(r'[ ,.\n]*[a-z]*', corpus[m.end():m.end() + 40]).group()
            words[nxt] = words.get(nxt, 0) + 1
        top = sorted(words.items(), key=lambda kv: -kv[1])[:3]
        print('%-37r %6d times; most often followed by %s; the machine wrote %r'
              % (prompt, sum(words.values()), ', '.join('%r (%d)' % kv for kv in top), texts[c][:16]))
    there = len(re.findall('(?<![a-z])once upon a time, there was a', corpus))
    print("'once upon a time, there was a' occurs %d times" % there)


def population_facts():
    print('\n== Population of the pattern (Section 7)')
    rows = [json.loads(l) for l in open(RUN + '/samples.jsonl')]
    t = np.array([r['t'] for r in rows]); pop = np.array([r['population'] for r in rows])
    mov = np.array([r['moving'] for r in rows])
    print('at the end of assembly (generation %d): %d cells, %d of them moving; %d generations later: %d, %d moving'
          % (t[0], pop[0], mov[0], t[2] - t[0], pop[2], mov[2]))
    m = t >= SETTLED
    slope = np.polyfit(t[m].astype(float) - t[m][0], pop[m], 1)[0]
    span = t[m][-1] - t[m][0]
    print('from generation %d to %d: %d samples, %d..%d cells, standard deviation %.0f; least-squares line changes by '
          '%.1f cells' % (t[m][0], t[m][-1], m.sum(), pop[m].min(), pop[m].max(), pop[m].std(), slope * span))


def speed_facts(ticks_per_char):
    """The log prints t and the mean rate since the start of the run; elapsed time = generations / mean rate."""
    print('\n== Speed of the long run (Sections 1 and 8)')
    t0 = json.load(open(RUN + '/meta.json'))['t_snap']
    rows = [(int(m[1]) - t0, int(m[3])) for m in
            re.finditer(r'^t = (\d+) \([\d.]+%\), (\d+) frames checked, (\d+) ticks/s', open(RUN + '.log').read(), re.M)]
    g = np.array([r[0] for r in rows]); el = g / np.array([r[1] for r in rows])
    inst = np.diff(g) / np.diff(el); step = g[1:] / ticks_per_char
    print('first %d generations: %.0f generations/s; up to the last progress line: %d generations in %.1f min'
          % (g[0], g[0] / el[0], g[-1], el[-1] / 60))
    k20 = int(np.flatnonzero(g == 20 * ticks_per_char)[0])
    print('first 20 steps of the computations (%d generations): %.0f s' % (g[k20], el[k20]))
    early = step <= 22
    print('generations/s between progress lines, by the step at which the interval ends: '
          + ', '.join('%.1f: %.0f' % (s_, r_) for s_, r_ in zip(step[early], inst[early])))
    a, b = (int(np.flatnonzero(np.isclose(g / ticks_per_char, v, atol=0.01))[0]) for v in (35 / 3, 50 / 3))
    print('from step %.1f to step %.1f: %.0f generations/s' % (g[a] / ticks_per_char, g[b] / ticks_per_char,
                                                              (g[b] - g[a]) / (el[b] - el[a])))
    late = step > 203
    print('from step 203 of the computations on: median %.0f generations/s (%d intervals)' % (np.median(inst[late]), late.sum()))


def figure_unit_facts(lm):
    """The unit figure: unit 64 in frame 40, the A frame of step 3 of computation 2."""
    print('\n== The unit in the figure (Section 4)')
    i, slot, N, W = 64, 241, lm.N, lm.W
    x = trajectory(lm, lm.prompts[2][1], 3)[-1]
    T = int(lm.theta[i] + (W[i] == -1).sum())
    hits = sorted([2 * N - 2 - 2 * j for j in range(N) if W[i, j] == 1 and x[j]] +
                  [2 * N - 1 - 2 * j for j in range(N) if W[i, j] == -1 and not x[j]])
    preset = lm.F - T
    print('unit %d: T = %d, preset %d, %d gliders counted in frame 40, so it %s; count after slot %d: %d; overflows at '
          'slot %d' % (i, T, preset, len(hits), 'fires' if len(hits) >= T else 'stays off', slot,
                       preset + sum(h <= slot for h in hits), hits[T - 1]))


def snapshot_facts(lm):
    """What is on the bus of the saved pattern, by finding its gliders; no simulation."""
    print('\n== The saved pattern (Section 5)')
    import gzip
    from compiler import Compiled
    from lifekit import parse_rle
    from parts import find_gliders
    meta = json.load(open(RUN + '/meta.json'))
    ox, oy = meta['bounding_box'][:2]
    with gzip.open(RUN + '/machine.rle.gz', 'rt') as f:
        cells = frozenset((x + ox, y + oy) for x, y in parse_rle(f.read()))
    C = Compiled(lm.W, lm.theta, lambda m: [x for _, x, _ in lm.prompts[:m]])
    assert C.t_snap == meta['t_snap'] and len(cells) == meta['population']
    oB, uC, uB = C.sw_leg()
    print('the output leg (Snark 2 to Snark 3 in the report; B to C in the code) is %.2f frame periods long'
          % (4 * (uB - uC) / C.g.H))
    c = np.array(sorted(cells))
    u = (c[:, 0] - c[:, 1]) / 2; v = (c[:, 0] + c[:, 1]) / 2
    leg = c[(np.abs(v - oB[1] / 2) <= 6) & (u > uC) & (u < uB)]
    frames = {}
    for f, s in C.decode_window(frozenset(map(tuple, leg.tolist())), C.t_snap):
        frames.setdefault(f, set()).add(s)
    print('gliders of each frame on that leg at generation %d: %s' % (C.t_snap, {f: len(s) for f, s in sorted(frames.items())}))
    lanes = {}
    for (origin, heading, tau) in find_gliders(cells, C.t_snap)[0]:
        lanes.setdefault((tuple(origin), heading), []).append(tau)
    reached = []
    for i in range(C.N):
        origin, heading, tau = C.g.body_tr('copy', i, C.E0 + C.D_wr)
        if any(x >= tau - 1 for x in lanes.get((tuple(origin), heading), [])):
            reached.append(i)
    print('units with a copied bus glider on its way in: %d, numbers %d..%d' % (len(reached), min(reached), max(reached)))


if __name__ == '__main__':
    lm = LM(MODEL)
    meta = json.load(open(RUN + '/meta.json'))
    texts = {}
    for line in open(RUN + '/text.jsonl'):
        r = json.loads(line)
        if r['char'] is not None:
            texts.setdefault(r['computation'], []).append(r['char'])
    texts = [''.join(texts[c]) for c in range(meta['m'])]
    model_facts(lm)
    baseline_facts()
    figure_unit_facts(lm)
    text_facts(lm, texts)
    cycle_facts(lm)
    corpus_facts(lm, texts)
    population_facts()
    speed_facts(meta['ticks_per_char'])
    if '--snapshot' in sys.argv[1:]:
        snapshot_facts(lm)
