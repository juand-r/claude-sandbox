"""Tree decoding must give the same tokens as plain decoding, on standard prompts and in 12 languages.
usage: test_exact.py PER_SET TOKENS [engine options for both runs]     (plain decoding is slow: about 25 ms per token)"""
import json, os, subprocess, sys
from paths import LFM3, THREADS
HERE = os.path.dirname(os.path.abspath(__file__)); M = LFM3; per, n, opts = int(sys.argv[1]), sys.argv[2], sys.argv[3:]
seen, req = {}, []
for p in json.load(open(HERE + "/../results/speed_prompts.json")):
    seen[p["set"]] = seen.get(p["set"], 0) + 1
    if seen[p["set"]] <= per: req.append((p["set"], " ".join(map(str, [n] + p["ids"]))))
ml = subprocess.run([sys.executable, HERE + "/make_multilingual_prompts.py", "test", n], capture_output=True, text=True, check=True, cwd=HERE).stdout.splitlines()
req += [("languages", l) for l in ml[: 2 * 12 : 2 if per < 5 else 1]]
def run(nodes):
    cmd = [HERE + "/../build/ember", "-m", M + "LFM3-1.7B-QAD-Q4_0.gguf", "-t", THREADS, "-d", M + "LFM3-1.7B-DFlash2-Q4_0.gguf", *opts, "--nodes", str(nodes), "gen"]
    return [json.loads(l)["out"] for l in subprocess.run(cmd, input="\n".join(r for _, r in req) + "\n", capture_output=True, text=True, check=True).stdout.splitlines()]
a, b = run(0), run(15); bad = [(s, next(i for i, (x, y) in enumerate(zip(p, q)) if x != y)) for (s, _), p, q in zip(req, a, b) if p != q]
print(f"{len(req)} prompts, {sum(map(len, a))} tokens:", "all identical" if not bad else f"{len(bad)} DIFFERENT (set, first difference): {bad}"); sys.exit(bool(bad))
