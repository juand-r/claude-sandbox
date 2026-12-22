"""Same tasks and output format as eval_llamacpp.py, for this engine. usage: eval_ember.py TASKS.jsonl N MAX_TOKENS OUT.jsonl [engine options]"""
import json, os, subprocess, sys
from paths import DATA, LFM3, THREADS
HERE = os.path.dirname(os.path.abspath(__file__)); M = LFM3
tasks, n, mx, out, opts = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:]
todo = [json.loads(l) for l in open(tasks)][:n]; pick = "pick" in todo[0]
req = "".join(" ".join(map(str, ([len(t["pick"])] + t["pick"] if pick else [mx]) + t["ids"])) + "\n" for t in todo)
cmd = [HERE + "/../build/ember", "-m", M + "LFM3-1.7B-QAD-Q4_0.gguf", "-t", THREADS, "--sketch", DATA + "sketch3.bin", "--ctx", "8192"]
if not pick: cmd += ["-d", M + "LFM3-1.7B-DFlash2-Q4_0.gguf"]
p = subprocess.Popen(cmd + opts + ["pick" if pick else "gen"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
res, err = p.communicate(req)
if p.returncode: sys.exit(err)
rows = [json.loads(l) for l in res.splitlines()]; assert len(rows) == len(todo)
with open(out, "w") as f:
    for t, r in zip(todo, rows): f.write(json.dumps({"id": t["id"], **({"out": [t["pick"][r["pick"]]]} if pick else r)}) + "\n")
if not pick: print(f"{sum(r['n'] - 1 for r in rows) / sum(r['decode_s'] for r in rows):.1f} tok/s, {sum(r['n'] for r in rows)} tokens")
