"""Run the Golly reader (life_lm.lua) in the real Golly GUI, under a virtual display, on a folder made by
src/make_golly.py, and check what it writes.

    .venv/bin/python tests/golly_reader_check.py golly/b14 --chars 2
    .venv/bin/python tests/golly_reader_check.py golly/b14 --chars 2 --fault

The folder is copied to a new scratch directory first; Golly (/usr/games/golly, started with xvfb-run) opens
machine.rle there and runs life_lm.lua with the number of characters set, so the script asks nothing. The test
waits for the DONE or FAILED line of golly_text.txt, then stops Golly.

Without --fault the reader must finish, and every story must equal its prompt plus the first --chars characters
that src/exact_model.py generates from it. With --fault one threshold in the copy's machine_data.lua is changed so
that the network the script computes differs from the machine at story 1, step 1, unit u; the reader must stop
with "frame 12 (story 1, step 1, frame A) differs from the network: unit u".
"""
import argparse, json, os, re, shutil, signal, subprocess, sys, tempfile, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from exact_model import load_model

GOLLY = '/usr/games/golly'
SCRATCH = os.environ.get('LIFE_SCRATCH', '/tmp/claude-0/s/680989421131/scratchpad')


def plant_fault(folder, m, prompts):
    """Change theta of the first unit whose step-1 value in story 1 then flips; return that unit (0-based)."""
    x = m.prompt_state(prompts[0])
    s = (m.W == 1).astype(int) @ x - (m.W == -1).astype(int) @ x
    theta = m.T - m.I
    fires = s >= theta
    i = 0
    new = s[i] + 1 if fires[i] else s[i]                # the opposite decision for unit i
    path = os.path.join(folder, 'machine_data.lua')
    txt = open(path).read()
    old_line = '  theta = {' + ', '.join(str(int(v)) for v in theta) + '},\n'
    assert txt.count(old_line) == 1, 'theta line not found'
    theta2 = theta.copy()
    theta2[i] = new
    txt = txt.replace(old_line, '  theta = {' + ', '.join(str(int(v)) for v in theta2) + '},\n')
    open(path, 'w').write(txt)
    return i


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('--chars', type=int, default=2)
    ap.add_argument('--fault', action='store_true')
    ap.add_argument('--timeout', type=float, default=3600, help='seconds')
    a = ap.parse_args()
    meta = json.load(open(os.path.join(a.folder, 'meta.json')))
    m = load_model(meta['model_path'])
    work = tempfile.mkdtemp(prefix='golly_reader_', dir=SCRATCH)
    run_dir = os.path.join(work, 'machine')
    shutil.copytree(a.folder, run_dir)
    for f in ('golly_text.txt',):
        if os.path.exists(os.path.join(run_dir, f)):
            os.remove(os.path.join(run_dir, f))
    unit = plant_fault(run_dir, m, meta['prompts']) if a.fault else None
    wrapper = os.path.join(work, 'run.lua')
    with open(wrapper, 'w') as f:
        f.write(f'local g = golly()\ng.open("{run_dir}/machine.rle")\nLIFE_LM_CHARS = {a.chars}\n'
                f'dofile("{run_dir}/life_lm.lua")\n')
    text_path = os.path.join(run_dir, 'golly_text.txt')
    print(f'{work}: Golly runs {a.folder} for {a.chars} characters per story{" with a planted fault" if a.fault else ""}',
          flush=True)
    log = open(os.path.join(work, 'golly.log'), 'w')
    proc = subprocess.Popen(['xvfb-run', '-a', GOLLY, wrapper], stdout=log, stderr=subprocess.STDOUT,
                            start_new_session=True)
    t0 = t_print = time.time()
    try:
        while True:
            time.sleep(10)
            txt = open(text_path).read() if os.path.exists(text_path) else ''
            if 'DONE:' in txt or 'FAILED:' in txt:
                break
            assert proc.poll() is None, f'Golly exited ({proc.returncode}) without DONE or FAILED; see {log.name}'
            assert time.time() - t0 < a.timeout, 'timed out'
            if time.time() - t_print > 600 and txt.count('\n') > 2:      # a progress line every 10 minutes
                print(f'  {time.time() - t0:.0f} s: {txt.splitlines()[2]}', flush=True)
                t_print = time.time()
    finally:
        os.killpg(proc.pid, signal.SIGTERM)
    print(txt)
    if a.fault:
        want = f'FAILED: frame 12 (story 1, step 1, frame A) differs from the network: unit {unit} '
        assert want in txt, f'expected the line starting {want!r}'
        print(f'golly_reader_check: the planted fault (unit {unit}) stopped the reader at frame 12: OK')
        return
    assert 'DONE:' in txt and 'FAILED' not in txt
    stories = re.findall(r'^\d+\. \[(.*)\](.*)$', txt, re.M)
    assert len(stories) == len(meta['prompts']), len(stories)
    for (p, cont), q in zip(stories, meta['prompts']):
        cont = cont.replace('\\n', '\n')
        want = m.run_free(m.prompt_state(q), a.chars)
        assert p.replace('\\n', '\n') == q and cont == want, (q, cont, want)
    print(f'golly_reader_check: {len(stories)} stories of {a.chars} characters, each equal to the integer model: OK')


if __name__ == '__main__':
    main()
