"""Turn a trained model into a Game of Life machine that Golly can run, with a Golly script that reads its text.

    .venv/bin/python src/make_golly.py data/runs/best_N128_F64.npz golly/b14

The output folder gets:
  machine.rle       the machine at generation 0 (the pattern after assembly, as src/run_lm.py builds it)
  machine_data.lua  what the reader needs: where and when bus slots pass, the weights, thresholds, starting
                    states, prompts and the character code
  life_lm.lua       the reader (a copy of src/life_lm.lua)
  README.txt        how to run it in Golly
  meta.json         the same facts for Python

The model is an .npz as src/train_bin.py writes it: W, theta, h0, code, R and K (network steps per
character; 1 if absent). It is loaded with exact_model.py, and the machine runs exactly that integer model.
The compiler builds only networks of a certain form; check() names every rule a model breaks.
"""
import argparse, json, os, shutil, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exact_model import ALPHA, NB, load_model
from train_bin_export import PROMPTS, N_CONT
from compiler import Compiled, CLK_WINDOW
from machine import P_SLOT
from lifekit import glider

READER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'life_lm.lua')
MARGIN = 8           # probe boxes stay this many diagonal steps inside the SW leg's ends


def check(m):
    """Rules a model must meet for the compiler (besides those load_model already asserts)."""
    allowed_F = sorted(2 ** k for k in CLK_WINDOW)
    problems = []
    if m.F not in allowed_F:
        problems.append(f'every unit must have exactly F nonzero weights with F in {allowed_F}; this model has F = {m.F}')
    if m.N % 4:
        problems.append(f'the number of units must be a multiple of 4; this model has N = {m.N}')
    if m.nc >= m.N:
        problems.append(f'the {m.nc} character units leave no hidden units (N = {m.N})')
    return problems


def lua(v, indent=''):
    """A Lua literal for ints, bools, ASCII strings, lists (1-based arrays) and dicts (int or name keys)."""
    if isinstance(v, (bool, np.bool_)):
        return 'true' if v else 'false'
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, str):
        assert all(c == '\n' or 32 <= ord(c) < 127 for c in v), repr(v)
        return '"' + v.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
    if isinstance(v, (list, tuple)):
        if all(isinstance(x, (int, np.integer)) for x in v):
            return '{' + ', '.join(str(int(x)) for x in v) + '}'
        inner = indent + '  '
        return '{\n' + ''.join(inner + lua(x, inner) + ',\n' for x in v) + indent + '}'
    if isinstance(v, dict):
        inner = indent + '  '
        keys = [f'[{k}]' if isinstance(k, (int, np.integer)) else k for k in v]
        return '{\n' + ''.join(f'{inner}{k} = {lua(x, inner)},\n' for k, x in zip(keys, v.values())) + indent + '}'
    raise TypeError(type(v))


def glider_boxes(d):
    """For each phase p: the 9 cells of the 3 x 3 box of glider(d, 0, 0, p) as (dx, dy, 1 if live else 0)."""
    out = []
    for p in range(4):
        cells = set(glider(d, 0, 0, p))
        xs, ys = [c[0] for c in cells], [c[1] for c in cells]
        assert len(cells) == 5 and max(xs) - min(xs) == 2 and max(ys) - min(ys) == 2
        out.append([(x, y, int((x, y) in cells)) for y in range(min(ys), min(ys) + 3) for x in range(min(xs), min(xs) + 3)])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model', help='.npz written by src/train_bin.py')
    ap.add_argument('out', help='output folder (created)')
    ap.add_argument('--prompts', default=None, help='file with one prompt per line (default: the 12 built-in ones)')
    a = ap.parse_args()

    m = load_model(a.model)
    problems = check(m)
    if problems:
        sys.exit('this model cannot be built:\n  ' + '\n  '.join(problems))
    prompts = PROMPTS if a.prompts is None else [l.rstrip('\n') for l in open(a.prompts) if l.strip()]
    for p in prompts:
        bad = sorted(set(p) - set(ALPHA))
        assert not bad, f'prompt {p!r} has characters outside the alphabet: {bad}'
    theta = m.T - m.I              # thresholds for x(t+1) = [W x >= theta], as clamped by the integer model
    print(f'model {a.model}: N = {m.N}, F = {m.F}, R = {m.R}, K = {m.K}, {m.n_clamped} thresholds clamped', flush=True)

    t0 = time.time()

    def boot(n):
        assert len(prompts) >= n, f'the machine runs {n} stories at once and needs {n} prompts; got {len(prompts)}'
        return [m.prompt_state(p) for p in prompts[:n]]

    C = Compiled(m.W, theta, boot)
    print(f'compiled in {time.time() - t0:.0f} s: L = {C.L}, {C.m} stories at once', flush=True)
    p = C.assemble()
    os.makedirs(a.out, exist_ok=True)
    p.save(os.path.join(a.out, 'machine.rle'))
    bb = [int(v) for v in p.bounding_box]
    print(f'assembled: population {p.population}, bounding box {bb}, {time.time() - t0:.0f} s', flush=True)

    # the SW leg of the return path, where the reader looks (as Compiled.decode_window does)
    oB, uC, uB = C.sw_leg()
    d, lane, tau0 = oB
    assert d == (-1, 1), d                            # life_lm.lua assumes a SW-moving bus here
    assert lane % 2 == 0
    x_lo = int(np.ceil(uC + MARGIN + lane // 2))     # on this leg u = x - lane/2
    x_hi = int(np.floor(uB - MARGIN + lane // 2))
    dwell = 4 * (x_hi - x_lo)                         # generations a glider spends inside the probed stretch
    sample_exp = int(np.floor(np.log2(dwell - 8)))
    assert 2 ** sample_exp > 4 * P_SLOT, 'the probed stretch is too short'
    H, NG = C.g.H, 2 * C.N + 7
    assert H == NG * P_SLOT
    D = dict(
        model=os.path.basename(a.model), N=C.N, R=m.R, K=m.K, NB=NB, L=C.L, m=C.m, H=H, P=P_SLOT, NG=NG,
        t_snap=int(C.t_snap), base=int(tau0 + C.E0), lane=int(lane), x_lo=x_lo, x_hi=x_hi, sample_exp=sample_exp,
        bbox=bb, population=int(p.population),
        X=[C.X(j) for j in range(C.N)], Y=[C.Y(j) for j in range(C.N)],
        plus=[[j + 1 for j in np.flatnonzero(m.W[i] == 1)] for i in range(C.N)],
        minus=[[j + 1 for j in np.flatnonzero(m.W[i] == -1)] for i in range(C.N)],
        theta=[int(v) for v in theta],
        boot=[[int(v) for v in x] for x in C.boot], prompts=list(prompts[:C.m]),
        symbol={int(c): ALPHA[i] for i, c in enumerate(m.code)},
        shapes=glider_boxes(d),
    )
    with open(os.path.join(a.out, 'machine_data.lua'), 'w') as f:
        f.write('-- written by src/make_golly.py for life_lm.lua; unit and slot numbers in X, Y are 0-based,\n'
                '-- the unit lists in plus and minus are 1-based (Lua arrays)\nreturn ' + lua(D) + '\n')
    shutil.copy(READER, os.path.join(a.out, 'life_lm.lua'))
    gens_per_char = m.K * C.L * H
    meta = {k: v for k, v in D.items() if k not in ('plus', 'minus', 'theta', 'boot', 'shapes', 'X', 'Y')}
    meta.update(model_path=a.model, gens_per_char=gens_per_char, clk_off=int(C.clk_off), D_wr=int(C.D_wr),
                expected=[m.run_free(m.prompt_state(q), N_CONT) for q in prompts[:C.m]])
    json.dump(meta, open(os.path.join(a.out, 'meta.json'), 'w'), indent=1)
    with open(os.path.join(a.out, 'README.txt'), 'w') as f:
        f.write(f"""life-lm in Golly
================

machine.rle is a Game of Life pattern ({bb[2]:,} x {bb[3]:,} cells, {p.population:,} live cells) that runs a
{C.N}-unit binary threshold network trained to write text one character at a time. It writes {C.m} stories at
once, each starting from its own prompt. Every story gets one new character every {gens_per_char:,} generations.

To run it:
  1. Open machine.rle in Golly (File > Open Pattern). Leave it at generation 0.
  2. Run life_lm.lua (File > Run Script, or drag it onto Golly's window). It asks how many characters each
     story should get. Press Escape to stop early.

The script sets the algorithm to HashLife and steps the pattern {2 ** sample_exp:,} generations at a time. After each
step it reads the bus, checks every frame against the network computed from the weights in machine_data.lua,
and stops with an error if a frame differs. The status bar shows the latest story; the text goes to
golly_text.txt in this folder.

Speed depends on HashLife's memory. In Golly's Preferences (Control), a maximum memory of a few GB for the
hash-based algorithms helps.

The first characters of each story, as the network computes them (the machine must write the same):
""")
        for q, e in zip(prompts[:C.m], meta['expected']):
            f.write(f'  [{q}]{e[:40]}'.replace('\n', '\\n') + '\n')
    print(f'wrote {a.out}: machine.rle, machine_data.lua, life_lm.lua, README.txt, meta.json; {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
