"""Do the tests notice bugs? Plants one bug at a time in a copy of engine T and runs the tests.

    python tests/tsim/mutation.py [NUMBER ...]

Without numbers all bugs of the list are planted, one after the other. Each should make
a test fail. Prints the first test that did, and ends with an error if a bug was missed.
Takes up to two minutes for each bug, so it is not part of the test suite.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COPIED = ["tsim", "hw", "emu", os.path.join("tests", "tsim"), os.path.join("tests", "hw")]
GENERATED = ["netlist.json", "gates.json", "gates.c"]
TESTS = [f"tests/tsim/test_t_{name}.py" for name in ("networks", "cells", "errors", "interface", "timing", "memory", "lockstep")]
PATIENCE = 1200                                # seconds; a bug may well make the engine run for ever

T, L = "tsim/tsim.c", "tsim/lockstep.c"
BUGS = [                                       # file, what is wrong, text, text with the bug
    (T, "a weaker path is not hidden",
     "return x && x >= to->best ? raise(&to->reach[v], x) : 0;", "return x ? raise(&to->reach[v], x) : 0;"),
    (T, "a path is as strong as its strongest transistor",
     "again |= raise(&node[l->a].best, min(node[l->b].best, l->s));", "again |= raise(&node[l->a].best, node[l->b].best);"),
    (T, "a path that only perhaps conducts can change a value",
     "if (!x->best && value(x->net) != x->value) x->value = UNKNOWN;", ""),
    (T, "of several paths the first one found counts",
     "|| y->r + l->r[x->value] >= x->r) return 0;", "|| x->r != ~0u) return 0;"),
    (T, "transistors side by side do not add up",
     "x->g[supply] += c->g[supply];", "x->g[supply] = c->g[supply];"),
    (T, "a fight is not seen",
     "else if (x->reach[0] && x->reach[1]) x->value = UNKNOWN;", "else if (0) x->value = UNKNOWN;"),
    (T, "a floating net is not reported",
     "if (net[n].kind <= LINE) report(FLOATS, n);", ""),
    (T, "a change of a stage is not taken back",
     "  } else if (p->pend != NOTHING) drop(o);\n", "  }\n"),
    (T, "a change of a line is not taken back",
     "if (p->kind <= LINE && p->pend != NOTHING) drop(n);", ""),
    (T, "the later of two arrival times counts",
     "if (p->pend == v && (i32)(now + delay - p->time) >= 0) return;", "if (p->pend == v && (i32)(now + delay - p->time) < 0) return;"),
    (T, "changes of one picosecond come in the order in which they were found",
     "for (; j >= gap && b[j - gap] > n; j -= gap)", "for (; 0 && j >= gap && b[j - gap] > n; j -= gap)"),
    (T, "a change that was put off in its own picosecond comes at once",
     "if (v == NOTHING || p->time != now) continue;", "if (v == NOTHING) continue;"),
    (T, "tables forget the capacitance inside a stack",
     "for (u32 k = 1; k < 4; k++) rc +=", "for (u32 k = 1; k < 1; k++) rc +="),
    (T, "tables are used although an inner net is unknown",
     "| r->bad | p->s.innerx)", "| r->bad)"),
    (T, "unknown inputs are counted, but not taken off again",
     "+ (v == UNKNOWN ? ROWS : 0) - (old == UNKNOWN ? ROWS : 0)", "+ (v == UNKNOWN ? ROWS : 0)"),
    (T, "after a transistor opens only one of its two nets is looked at",
     "if (t->kind == BETWEEN) { todo[n++] = t->a; todo[n++] = t->b; }", "if (t->kind == BETWEEN) todo[n++] = t->a;"),
    (T, "in shared lines p transistors work like n transistors",
     "toggle(t, v ^ t->p);", "toggle(t, v);"),
    (T, "a line loses its neighbours above 32",
     "    u32 words = p->wide ? w[-1] : 1;", "    u32 words = 1;"),
    (T, "the shortcut for low lines ignores a change on its way",
     "p->val == LOW && p->pend == NOTHING && !connected(p)", "p->val == LOW && !connected(p)"),
    (T, "the shortcut for low lines ignores neighbours",
     "p->pend == NOTHING && !connected(p) &&", "p->pend == NOTHING &&"),
    (T, "an n transistor passes a 1 as well as a 0",
     "{{8840, 19960}, {58920, 21950}}", "{{8840, 8840}, {21950, 21950}}"),
    (T, "the cause of a change is not kept",
     "if (log_buf) cause[n] = event;", "if (log_buf) cause[n] = 0;"),
    (T, "the pads change with the clock",
     "#define PAD_DELAY 2000u", "#define PAD_DELAY 1u"),
    (T, "changes that come too late are not counted",
     "info[LATE_HIGH] = npend;", "info[LATE_HIGH] = 0;"),
    (T, "a state that does not stay as it was set is accepted",
     "  info[MOVED] = npend;", "  info[MOVED] = 0;"),
    (T, "the list of changes leaves out falling nets",
     "  if (change_buf) {", "  if (change_buf && v) {"),
    (L, "the registers are taken after the clock edge",
     "  memcpy(plan.truth + plan.regs_at, g_regs(), REGS * sizeof(u32));\n  g_step(1);",
     "  g_step(1);\n  memcpy(plan.truth + plan.regs_at, g_regs(), REGS * sizeof(u32));"),
    (L, "only the first half of the nets is compared",
     "for (u32 n = 0; n < plan.nets; n++) bad |= wrong(n);", "for (u32 n = 0; n < plan.nets / 2; n++) bad |= wrong(n);"),
    (L, "nets that change in T are not compared at once",
     "bad |= update() | look_at_changes();", "bad |= update(); look_at_changes();"),
    (L, "nets that change in G are not compared at once",
     "bad |= update() | look_at_changes();", "update(); bad |= look_at_changes();"),
    (L, "problems reported by T are ignored",
     "u32 bad = t_cycle(high, low);", "u32 bad = 0 * t_cycle(high, low);"),
    ("tsim/lockstep.py", "of a sample only the first piece is compared",
     "for first, end in pieces:", "for first, end in [pieces[0], (1 << 60, pieces[-1][1])]:"),
    ("tsim/lockstep.py", "a recording of another program is accepted",
     'assert run.get("image_crc32", image_crc(image)) == image_crc(image)', "assert run"),
    ("tsim/lockstep.py", "the state at the end of a recording is not looked at",
     'assert found == run["final"]', "assert found"),
    ("tsim/lockstep.py", "the message names the wrong origin of a difference",
     "began = ~np.isin(", "began = np.isin("),
    ("tsim/flatten.py", "the banks of the program memory are in the wrong order",
     "start = int(bank) * ROM_ROWS", "start = (int(bank) ^ 1) * ROM_ROWS"),
    ("tsim/flatten.py", "the strength is not written to the file",
     'arrays["strength"].astype(np.uint8).tobytes()', 'np.full(len(arrays["type"]), 3, np.uint8).tobytes()'),
    ("tsim/process.py", "weak pull-ups are as strong as other transistors",
     'if kind == "p" and l > 2:', 'if kind == "p" and l > 9:'),
]


def run(folder):
    """Builds and tests the copy. Returns the first test that fails, or None."""
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    subprocess.run(["sh", "tsim/build.sh"], cwd=folder, check=True, capture_output=True)
    try:
        out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *TESTS],
                             cwd=folder, env=env, capture_output=True, text=True, timeout=PATIENCE)
    except subprocess.TimeoutExpired:
        return "runs for ever"
    if out.returncode == 0:
        return None
    failed = re.search(r"^(?:FAILED|ERROR) tests/tsim/(\S+)", out.stdout, re.M)
    return failed.group(1) if failed else f"pytest ended with {out.returncode}: {out.stdout[-200:]}"


def main(numbers):
    chosen = [(k, BUGS[k]) for k in numbers or range(len(BUGS))]
    missed = 0
    with tempfile.TemporaryDirectory() as original:       # a copy, so that the project may change meanwhile
        for folder in COPIED:
            shutil.copytree(os.path.join(ROOT, folder), os.path.join(original, folder), ignore=shutil.ignore_patterns("__pycache__"))
        os.mkdir(os.path.join(original, "build"))
        for name in GENERATED:
            shutil.copy(os.path.join(ROOT, "build", name), os.path.join(original, "build", name))
        for _, (path, what, text, _) in chosen:
            with open(os.path.join(original, path)) as f:
                assert f.read().count(text) == 1, f"{what}: the text to change is not in {path}, or more than once"
        for k, (path, what, text, wrong) in chosen:
            with tempfile.TemporaryDirectory() as folder:
                shutil.copytree(original, folder, dirs_exist_ok=True)
                with open(os.path.join(original, path)) as f:
                    source = f.read()
                with open(os.path.join(folder, path), "w") as f:
                    f.write(source.replace(text, wrong))
                begin = time.time()
                found = run(folder)
            missed += found is None
            print(f"{k:2d} {'caught' if found else 'MISSED'}  {what}  | {found or 'all tests pass'} | {time.time() - begin:.0f} s", flush=True)
    print(f"{len(chosen) - missed} of {len(chosen)} bugs caught")
    return missed


if __name__ == "__main__":
    sys.exit(bool(main([int(a) for a in sys.argv[1:]])))
