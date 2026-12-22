"""Score answers. usage: score.py gsm8k|ifeval|arc A.jsonl [B.jsonl]   With two files: paired comparison on the common items."""
import json, math, os, re, sys
os.environ.setdefault("NLTK_DATA", DATA + "nltk")
from chat import EOS, Chat
from paths import DATA
def ifeval_checker():  # the official checker from lm-eval, loaded without the rest of that package (which needs `datasets`)
    import importlib.util, types
    root = importlib.util.find_spec("lm_eval").submodule_search_locations[0]
    for name, path in (("lm_eval", root), ("lm_eval.tasks", root + "/tasks")): m = types.ModuleType(name); m.__path__ = [path]; sys.modules[name] = m
    import langdetect; langdetect.DetectorFactory.seed = 0  # its language guess is random otherwise
    from lm_eval.tasks.ifeval import utils
    return utils
kind, files = sys.argv[1], sys.argv[2:]; c = Chat(); IF = ifeval_checker() if sys.argv[1] == "ifeval" else None
tasks = {t["id"]: t for t in map(json.loads, open(f"{DATA}eval/{kind}.jsonl"))}

def number(s):
    s = re.sub(r"\\text\{[^}]*\}|\\(?:,|!|;| )|[$,%\s]|\\%|\\\$|°", "", s); m = re.findall(r"-?\d+(?:\.\d+)?", s); return float(m[-1]) if m else None
def boxed(s):
    i = s.rfind("\\boxed{")
    if i < 0: return None
    d, j = 1, i + 7
    while j < len(s) and d: d += {"{": 1, "}": -1}.get(s[j], 0); j += 1
    return s[i + 7 : j - 1]
def think(t): return not c.decode(t["ids"][-4:], False).endswith("</think>")   # the prompt leaves the reasoning open
def correct(t, r):
    if kind == "arc": return t["letters"][t["pick"].index(r["out"][0])] == t["answer"]
    out = r["out"]; finished = out[-1] == EOS; raw = c.decode(out, False).replace("<|im_end|>", "")
    text = raw.split("</think>")[-1] if "</think>" in raw else "" if think(t) or raw.lstrip().startswith("<think>") else raw   # what follows the reasoning
    if kind == "gsm8k": b = boxed(text); v = number(b) if b else None; return finished and v is not None and abs(v - float(t["answer"])) < 1e-6
    return finished and IF.test_instruction_following_strict(IF.InputExample(t["key"], t["instruction_id_list"], t["prompt"], t["kwargs"]), text.strip()).follow_all_instructions

res = []
for f in files:
    rows = [json.loads(l) for l in open(f)]; ok = {r["id"]: bool(correct(tasks[r["id"]], r)) for r in rows}; res.append(ok); p, n = sum(ok.values()) / len(ok), len(ok)
    print(f"{os.path.basename(f):28s} {100 * p:5.1f}% of {n} (standard error {100 * math.sqrt(p * (1 - p) / n):.1f})  mean answer {sum(len(r['out']) for r in rows) / n:.0f} tokens, unfinished {sum(r['out'][-1] != EOS for r in rows) if kind != 'arc' else 0}")
if len(res) == 2:
    ids = [i for i in res[0] if i in res[1]]; d = [res[1][i] - res[0][i] for i in ids]; m = sum(d) / len(d)
    se = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1) / len(d))
    print(f"{len(ids)} common items: {100 * sum(res[0][i] for i in ids) / len(ids):.1f}% -> {100 * sum(res[1][i] for i in ids) / len(ids):.1f}%, difference {100 * m:+.1f} points, standard error {100 * se:.1f}; only first right {d.count(-1)}, only second right {d.count(1)}")
