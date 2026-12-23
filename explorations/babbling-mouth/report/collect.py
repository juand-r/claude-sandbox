"""Collect the numbers of the report from logs and result files into report/numbers.tex, so that none is typed by hand.
usage: collect.py"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); R = HERE + "/../evaluate/results"; LOGS = "/home/user/work/logs"; out = {}
last = lambda f, pat: re.findall(pat, open(f"{LOGS}/{f}").read())[-1]
out["EARA"] = "%.0f" % (100 * float(last("listener_a.log", r"final dev accuracy ([\d.]+)"))); out["EARB"], out["EARC"] = ("%.0f" % (100 * float(last(f, r"final accuracy ([\d.]+)"))) for f in ("big.log", "big2.log"))
if os.path.exists(R + "/exam.json"):
    for k, e in json.load(open(R + "/exam.json"))["results"].items(): out["EX" + re.sub("[^A-Za-z]", "", k)] = "%.0f" % (100 * e["wer"])
open(HERE + "/numbers.tex", "w").write("% written by collect.py\n" + "".join("\\newcommand{\\%s}{%s}\n" % kv for kv in out.items())); print(out)
