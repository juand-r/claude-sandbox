"""Checks the page's held-out test (web/index.html: mathKey, logicKey, heldOut) against tasks.py.

Generates sums and order puzzles from both splits with tasks.py, pulls the key functions out of
index.html into a small module, and runs them in Node. They must agree on the key, the answer,
the held-out status, the swapped twin's status, and on which problems the generator can make.
usage: python web/test_keys.py      (needs node)
"""
import json, os, re, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import tasks

HERE = os.path.dirname(os.path.abspath(__file__))
page = open(os.path.join(HERE, "index.html")).read()
code = page[page.index("// ---------------- held-out check"):page.index("const pick = ")]
code = code.replace("let NAMES = [], REL = [];", "")
for f in ("async function heldOut", "function mathKey", "function logicKey"):
    code = code.replace(f, "export " + f)
module = ("export let NAMES = [], REL = [];\n"
          "export function setVocab(n, r) { NAMES.splice(0, NAMES.length, ...n); REL.splice(0, REL.length, ...r); }\n" + code)

rng = np.random.default_rng(99)
rows = []
for _ in range(400):
    p, a = tasks.math_problem(rng, "test" if rng.random() < 0.5 else "train")
    x, op, y = re.fullmatch(r"(\d+)([-+*])(\d+)=", p).groups()
    x, y = int(x), int(y)
    rows.append({"p": p, "ans": a, "held": tasks.is_test(("math", np.str_(op), x, y)),
                 "twin_held": tasks.is_test(("math", np.str_(op), y, x))
                 if op in "+*" and x != y and tasks.math_generable(op, y, x) else None})
for _ in range(200):
    split = "test" if rng.random() < 0.5 else "train"
    p, a = tasks.logic_problem(rng, split)
    if "Who is" in p:
        rows.append({"p": p, "ans": a, "held": split == "test", "twin_held": None})

test = r"""
import { readFileSync } from "fs";
import { heldOut, mathKey, logicKey, setVocab } from "./keys.mjs";
const C = JSON.parse(readFileSync(new URL("./cases.json", import.meta.url)));
setVocab(C.names, C.rel);
for (const r of C.rows) {
  const info = mathKey(r.p) || logicKey(r.p);
  if (!info) throw new Error("no key for " + r.p);
  if (!info.made) throw new Error("generator problem marked as not made: " + r.p);
  if (info.ans !== r.ans) throw new Error(`answer ${info.ans} != ${r.ans} for ${r.p}`);
  if ((await heldOut(info.key)) !== r.held) throw new Error("held-out status differs for " + r.p);
  if ((r.twin_held === null) !== (info.twin === null)) throw new Error("twin existence differs for " + r.p);
  if (r.twin_held !== null && (await heldOut(info.twin)) !== r.twin_held) throw new Error("twin status differs for " + r.p);
}
for (const p of ["3-5=", "13*13=", "07+48=", "37+500=", "1000+1=", "Ann is taller than Bob. Bob is taller than Zed. Who is tallest? "]) {
  const info = mathKey(p) || logicKey(p);
  if (!info || info.made) throw new Error("should be marked as not made by the generator: " + p);
}
for (const p of ["99-99=", "999-0=", "100+999=", "12*12=", "0+0="]) if (!mathKey(p).made) throw new Error("should be made: " + p);
for (const p of ["814+49=", "426+42="]) if (mathKey(p).twin !== null) throw new Error("its twin cannot be made: " + p);
if (mathKey("49+81=").twin === null || mathKey("814+490=").twin === null) throw new Error("these twins can be made");
console.log(`ok: ${C.rows.length} generated problems agree with tasks.py; impossible and edge cases classified right`);
"""
with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "keys.mjs"), "w").write(module)
    open(os.path.join(d, "test.mjs"), "w").write(test)
    json.dump({"rows": rows, "names": tasks.NAMES, "rel": [list(r) for r in tasks.REL]}, open(os.path.join(d, "cases.json"), "w"))
    subprocess.run(["node", os.path.join(d, "test.mjs")], check=True)
