"""Collect the numbers of the report from logs and result files into report/numbers.tex, so that none is typed by hand.
usage: collect.py"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); R = HERE + "/../evaluate/results"; LOGS = "/home/user/work/logs"; out = {}
last = lambda f, pat: re.findall(pat, open(f"{LOGS}/{f}").read())[-1]
out["EARA"] = "%.0f" % (100 * float(last("listener_a.log", r"final dev accuracy ([\d.]+)"))); out["EARB"], out["EARC"] = ("%.0f" % (100 * float(last(f, r"final accuracy ([\d.]+)"))) for f in ("big.log", "big2.log"))
if os.path.exists(R + "/exam.json"):
    for k, e in json.load(open(R + "/exam.json"))["results"].items(): out["EX" + re.sub("[^A-Za-z]", "", k)] = "%.0f" % (100 * e["wer"])
# the learning curve: \\CUaccidents and so on, words wrong in percent
curve = {r["plans"]: r for r in map(json.loads, open(R + "/curve.jsonl"))}; pct = lambda x: ("%.0f" if x >= .1 else "%.1f") % (100 * x); steps = {k: r for k, r in curve.items() if r["stage"] == "imagined sentences"}; final = max(steps.values(), key=lambda r: r["hours"])
for name, r in dict(Accidents=curve["p_main/plans_01.json"], Syllables=curve["p_talk/plans_04.json"], Early=curve["p_sent/plans_08.json"], Aloud=curve["p_sent2/plans_14.json"], ImagineA=curve["inner/im1.json"], ImagineB=curve["inner/im2.json"], Final=final, Human=json.load(open(R + "/curve_human.json"))).items():
    out["CU" + name], out["CU" + name + "Lo"], out["CU" + name + "Hi"] = pct(r["wer"]), pct(r["low"]), pct(r["high"])
    if "hours" in r: out["HR" + name] = "%.0f" % r["hours"]
open(HERE + "/numbers.tex", "w").write("% written by collect.py\n" + "".join("\\newcommand{\\%s}{%s}\n" % kv for kv in out.items())); print(out)
