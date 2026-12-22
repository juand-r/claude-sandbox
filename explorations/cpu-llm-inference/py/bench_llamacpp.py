"""Speed of llama.cpp's server on the shared prompts (greedy, one stream).
usage: bench_llamacpp.py LABEL N_PER_SET MAX_TOKENS -- server args..."""
import json, subprocess, sys, time, urllib.request
from paths import LLAMA, THREADS
BIN = LLAMA + "llama-server"
label, per, max_new = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
args = sys.argv[sys.argv.index("--") + 1:]
PORT = 8098  # not the port of eval_llamacpp.py, which may be paused in the background
log = open(f"/tmp/server_{label}.log", "w")
srv = subprocess.Popen([BIN, "--port", str(PORT), "-np", "1", "-c", "8192", "-t", THREADS, *args], stdout=log, stderr=log)
def post(path, body):
    r = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=300))
try:
    for _ in range(120):
        if srv.poll() is not None: sys.exit(f"server died, see {log.name}")
        try: urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=1); break
        except Exception: time.sleep(0.5)
    prompts, seen, rows = json.load(open("results/speed_prompts.json")), {}, []
    for p in prompts:
        seen[p["set"]] = seen.get(p["set"], 0) + 1
        if seen[p["set"]] > per: continue
        r = post("/completion", {"prompt": p["ids"], "n_predict": max_new, "temperature": 0, "repeat_penalty": 1, "cache_prompt": False, "return_tokens": True})
        t = r["timings"]
        rows.append({"id": p["id"], "set": p["set"], "n": t["predicted_n"], "ms": t["predicted_ms"], "pp_tps": t["prompt_per_second"],
                     "draft_n": t.get("draft_n"), "accepted": t.get("draft_n_accepted"), "tokens": r.get("tokens")})
    tot = lambda rs: sum(r["n"] for r in rs) / sum(r["ms"] for r in rs) * 1e3
    per_set = {s: round(tot([r for r in rows if r["set"] == s]), 1) for s in seen}
    print(f"{label}: {tot(rows):.1f} tok/s overall", per_set, "accepted/drafted",
          sum(r["accepted"] or 0 for r in rows), sum(r["draft_n"] or 0 for r in rows), "tokens", sum(r["n"] for r in rows))
    json.dump({"label": label, "args": args, "tok_s": tot(rows), "per_set": per_set, "rows": rows}, open(f"results/llamacpp_{label}.json", "w"))
finally:
    srv.terminate(); srv.wait()
