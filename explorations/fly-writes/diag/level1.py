"""Does a network's answer depend on the parts of the problem that decide it? (27 December)

Scores the "Level 1, reads the problem" criteria fixed in docs/diagnosis.md from the greedy
answers in results/analysis/answers_<run>.json and the matching breakdown_<run>.json:

  sums       first digit >= 55%, length >= 80%, and on two-digit + two-digit additions a fit
             answer = alpha*a + beta*b + c with alpha, beta >= 0.5 and R2 >= 0.8
  syllogisms accuracy >= 52% and P(Yes | "All ...") - P(Yes | "No ...") >= 0.3
  code       body matches the signature in >= 60 of 64, first operator matches the comment's
             first operation in >= 40 of the prompts that name one
  puzzles    (reported, not required) the answer names someone from the prompt

Usage: python diag/level1.py fly_6000 gru_2000 ...
"""
import json
import re
import sys

import numpy as np

DIR = "results/analysis"
OPW = {"add": "+", "subtract": "-", "multiply": "*"}


def sums(math):
    rows = []
    for p, want, got in math:
        a, op, b = re.match(r"(\d+)([+\-*])(\d+)=$", p).groups()
        g = re.match(r"-?\d+", got.strip())
        rows.append((int(a), op, int(b), int(g[0]) if g else None))
    add2 = [r for r in rows if r[1] == "+" and 10 <= r[0] < 100 and 10 <= r[2] < 100]
    ok = [r for r in add2 if r[3] is not None]
    X = np.array([[r[0], r[2], 1] for r in ok], float)
    y = np.array([r[3] for r in ok], float)
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    r2 = 1 - ((y - X @ coef) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return {"n_add2": len(add2), "n_numeric": len(ok), "alpha": coef[0], "beta": coef[1], "R2": r2,
            "distinct": len(set(y))}


def syllogisms(logic):
    syl = [(p.split()[0], w, g.strip()) for p, w, g in logic if p.startswith(("All ", "No "))]
    yes = lambda kind: np.mean([g == "Yes" for k, w, g in syl if k == kind])
    return {"n": len(syl), "acc": np.mean([g == w for k, w, g in syl]), "dep": yes("All") - yes("No")}


def order(logic):
    rows = [(p, w, g.strip()) for p, w, g in logic if not p.startswith(("All ", "No "))]
    names = lambda p: set(re.findall(r"\b[A-Z][a-z]+\b", p)) - {"Who", "Is", "All", "No"}
    return {"n": len(rows), "named_from_prompt": np.mean([g in names(p) for p, w, g in rows]),
            "exact": np.mean([g == w for p, w, g in rows])}


def code(items):
    form = opm = nop = 0
    for p, w, g in items:
        g = g.strip("\x02")
        uses_ab = bool(re.search(r"\b[ab]\b", g))
        form += (("xs" in g and not uses_ab) if "def f(xs)" in p else (uses_ab and "xs" not in g))
        words = re.findall(r"\b(add|subtract|multiply)\b", p.split("\n")[0])
        if words:
            nop += 1
            ops = re.findall(r"[+\-*]", g)
            opm += bool(ops) and ops[0] == OPW[words[0]]
    return {"n": len(items), "form": form, "n_op": nop, "op_match": opm}


def score(run):
    ans = json.load(open(f"{DIR}/answers_{run}.json"))
    bk = json.load(open(f"{DIR}/breakdown_{run}.json"))
    s, y, o, c = sums(ans["math"]), syllogisms(ans["logic"]), order(ans["logic"]), code(ans["code"])
    first, length = bk["sums"]["all"]["first"], bk["sums"]["all"]["len"]
    passes = {
        "sums": first >= 0.55 and length >= 0.80 and s["alpha"] >= 0.5 and s["beta"] >= 0.5 and s["R2"] >= 0.8,
        "syllogisms": y["acc"] >= 0.52 and y["dep"] >= 0.3,
        "code": c["form"] >= 60 and c["op_match"] >= 40,
    }
    print(f"{run:14s} sums: first {first:.3f} len {length:.3f} alpha {s['alpha']:.2f} beta {s['beta']:.2f} "
          f"R2 {s['R2']:.2f} distinct {s['distinct']}/{s['n_numeric']} of {s['n_add2']}  "
          f"| syl: acc {y['acc']:.3f} dep {y['dep']:+.2f} (n {y['n']})  "
          f"| code: form {c['form']}/{c['n']} op {c['op_match']}/{c['n_op']}  "
          f"| order: named {o['named_from_prompt']:.3f} exact {o['exact']:.3f}  "
          f"| PASS {[k for k, v in passes.items() if v]}")
    return {"run": run, "sums": s | {"first": first, "len": length}, "syllogisms": y, "order": o, "code": c,
            "passes": passes}


if __name__ == "__main__":
    out = [score(r) for r in sys.argv[1:]]
    json.dump(out, open(f"{DIR}/level1_latest.json", "w"), indent=1, default=float)
