"""Collect the numbers of the report from logs and result files into report/numbers.tex, so that none is typed by hand.
usage: collect.py"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); R = HERE + "/../evaluate/results"; LOGS = "/home/user/work/logs"; out = {}
last = lambda f, pat: re.findall(pat, open(f"{LOGS}/{f}").read())[-1]
out["EARA"] = "%.0f" % (100 * float(last("listener_a.log", r"final dev accuracy ([\d.]+)"))); out["EARB"], out["EARC"] = ("%.0f" % (100 * float(last(f, r"final accuracy ([\d.]+)"))) for f in ("big.log", "big2.log"))
if os.path.exists(R + "/exam.json"):
    one = lambda x: "%.1f" % (100 * x); E = json.load(open(R + "/exam.json")); tag = lambda k: re.sub("[^A-Za-z]", "", k.replace("_8k", "Phone").replace("medium.en", "M").replace("small.en", "S"))
    for k, e in E["results"].items(): out["EX" + tag(k)], out["EX" + tag(k) + "Lo"], out["EX" + tag(k) + "Hi"], out["EX" + tag(k) + "Right"], out["EX" + tag(k) + "Noisy"], out["EX" + tag(k) + "Clean"] = one(e["wer"]), one(e["low"]), one(e["high"]), "%.0f" % (100 * e["all_right"]), one(e["lists_1_to_5"]), one(e["other_lists"])
    for k, d in E["differences"].items(): q = "DI" + tag(k.replace(" minus ", "V")); out[q], out[q + "Lo"], out[q + "Hi"] = (("%.1f" % (100 * d[z])).replace("-", "$-$") for z in ("mean", "low", "high"))
# the learning curve: \\CUaccidents and so on, words wrong in percent
curve = {r["plans"]: r for r in map(json.loads, open(R + "/curve.jsonl"))}; pct = lambda x: ("%.0f" if x >= .1 else "%.1f") % (100 * x); steps = {k: r for k, r in curve.items() if r["stage"] == "imagined sentences"}; final = curve[json.load(open(HERE + "/../page/settings.json"))["stages"][-1]["curve"]]
for name, r in dict(Accidents=curve["p_main/plans_01.json"], Syllables=curve["p_talk/plans_04.json"], Early=curve["p_sent/plans_08.json"], Aloud=curve["p_long/plans_16.json"], ImagineA=curve["inner/im1.json"], ImagineB=curve["inner/im2.json"], Final=final, Human=json.load(open(R + "/curve_human.json"))).items():
    out["CU" + name], out["CU" + name + "Lo"], out["CU" + name + "Hi"] = pct(r["wer"]), pct(r["low"]), pct(r["high"])
    if "hours" in r: out["HR" + name] = "%.0f" % r["hours"]
# can the throat reach the vowels at all; and what it found
reach = json.load(open(R + "/reach.json")); out["REACHWORST"] = "%.0f" % max(abs(x) for o in reach.values() for x in o["off_percent"])
if os.path.exists(R + "/failures.json"):
    F = json.load(open(R + "/failures.json"))
    for who, name in (("mouth", "FAIL"), ("human_8k", "FAILhuman")):
        k = next(r for r in F[who]["sounds"] if r[0] == "K"); out[name + "K"], out[name + "ALL"], out[name + "KN"] = "%.0f" % (100 * k[2]), "%.1f" % (100 * F[who]["wrong"]), str(k[1])
    n = F["mouth"]["kinds"]; out["FAILSUB"], out["FAILDEL"], out["FAILINS"] = (str(n.get(k, 0)) for k in ("substitute", "delete", "insert")); out["FAILSUM"] = str(sum(v for k, v in n.items() if k != "equal"))
found = json.load(open(R + "/place.json"))["consonants"]; out["PLACE"], out["NOSE"], out["VOICED"], out["CONSONANTS"] = (str(sum(q[z] for q in found.values())) for z in ("same_place", "same_nose", "same_voice", "same_place")); out["CONSONANTS"] = str(len(found))
for name, f in (("VOWIN", "vowels"), ("VOWFIRST", "vowels_first")): V = json.load(open(f"{R}/{f}.json"))["vowels"]; out[name] = str(sum(q["inside"] for q in V.values())); out[name + "OWN"] = str(sum(q["nearest"] == k for k, q in V.items()))
V = json.load(open(R + "/vowels.json"))["vowels"]; out["NOSEAA"] = "%.1f" % V["AA"]["nose_cm2"]
for k, q in json.load(open(R + "/onset_human.json"))["stops"].items(): out["ONhuman" + k] = "%.0f" % q["median"]
for k, q in json.load(open(R + "/vot.json"))["stops"].items(): out["ONmouth" + k] = ("%.0f" % q["median"]).replace("-", "$-$"); out["ONcases" + k] = str(len(q["ms"]))
for k, q in json.load(open(R + "/bodies.json")).items(): out["BO" + q["body"]], out["BO" + q["body"] + "Lo"], out["BO" + q["body"] + "Hi"] = pct(q["wer"]), pct(q["low"]), pct(q["high"])
for n, q in json.load(open(R + "/choir.json")).items(): out["CH" + n] = "%.0f" % (100 * q)
open(HERE + "/numbers.tex", "w").write("% written by collect.py\n" + "".join("\\newcommand{\\%s}{%s}\n" % kv for kv in out.items())); print(out)
