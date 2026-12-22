"""Interleaved A/B timing of engine builds or options on this noisy machine.
usage: [SETS=k] ab.py REPS NTOK "label|binary|options" ...   (k shared prompts from each of the five sets, default 1; medians over repetitions)"""
import json, os, statistics as st, subprocess, sys
from paths import LFM3, ROOT, THREADS
M = LFM3
BASE = ["-m", M + "LFM3-1.7B-QAD-Q4_0.gguf", "-t", THREADS, "-d", M + "LFM3-1.7B-DFlash2-Q4_0.gguf", "--freq", ROOT + "liquid4all/lfm3-metal/token_freq_mix.npy", "--ctx", "4096"]
reps, ntok = int(sys.argv[1]), sys.argv[2]
p = json.load(open(os.path.join(os.path.dirname(__file__), "../results/speed_prompts.json")))
req = "".join(" ".join(map(str, [ntok] + p[i]["ids"])) + "\n" for j in range(int(os.environ.get("SETS", 1))) for i in range(j, 50, 10))
runs = {}
for rep in range(reps):
    for spec in sys.argv[3:]:
        label, exe, opts = spec.split("|")
        out = subprocess.run([exe] + BASE + opts.split() + ["gen"], input=req, capture_output=True, text=True, check=True).stdout
        rows = [json.loads(l) for l in out.splitlines()]
        n, t, k = sum(r["n"] - 1 for r in rows), sum(r["decode_s"] for r in rows), sum(r["passes"] for r in rows)
        ph = {a: sum(r["phases_ms_per_pass"][a] * r["passes"] for r in rows) / k for a in rows[0]["phases_ms_per_pass"]}
        runs.setdefault(label, []).append((n / t, n / k, t / k * 1e3, ph))
for label, r in runs.items():
    print(f"{label:16s} {st.median(x[0] for x in r):6.1f} tok/s (min {min(x[0] for x in r):.1f}, max {max(x[0] for x in r):.1f})  {r[0][1]:.2f} tok/pass  {st.median(x[2] for x in r):.2f} ms/pass  "
          + " ".join(f"{a}={st.median(x[3][a] for x in r):.2f}" for a in r[0][3]))
