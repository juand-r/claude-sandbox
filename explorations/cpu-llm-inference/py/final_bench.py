"""Final speed comparison: one stream, greedy, the same prompts (token ids) for every engine, 4 threads.
Each round takes one prompt from each of the five sets and runs every configuration on them, in random order, because the speed of this shared
machine drifts by 10-25% over minutes. Speed = (tokens - 1) / time after the first token; prompt processing is reported separately.
usage: final_bench.py ROUNDS TOKENS OUT.json [name ...]      (names: see CONFIGS; default all)"""
import json, os, random, statistics as st, subprocess, sys, time, urllib.request
from paths import DATA, LFM3, LLAMA, THREADS
HERE = os.path.dirname(os.path.abspath(__file__)); M = LFM3; Q, DF = M + "LFM3-1.7B-QAD-Q4_0.gguf", M + "LFM3-1.7B-DFlash2-Q4_0.gguf"; DS = M + "LFM3-1.7B-DSpark-Q4_0.gguf"
SERVER = LLAMA + "llama-server"; PORT = 8097; SK = ["--sketch", DATA + "sketch3.bin"]
CONFIGS = {
    "llama.cpp plain": ["llama", "-m", Q],
    "llama.cpp DFlash2, 7 drafted": ["llama", "-m", Q, "-md", DF, "--spec-type", "draft-dflash2", "--spec-draft-n-max", "7"],
    "llama.cpp DSpark, 4 drafted": ["llama", "-m", Q, "-md", DS, "--spec-type", "draft-dspark", "--spec-draft-n-max", "4"],
    "ember plain": ["ember", "-m", Q, "-d", DF, *SK, "--nodes", "0"],
    "ember tree": ["ember", "-m", Q, "-d", DF, *SK],
    "ember tree, slack 1": ["ember", "-m", Q, "-d", DF, *SK, "--slack", "1"],
    "ember tree, penalty 1.1": ["ember", "-m", Q, "-d", DF, *SK, "--repeat-penalty", "1.1"],
}
rounds, ntok, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; names = sys.argv[4:] or list(CONFIGS); http = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def ember(args, ps):
    req = "".join(" ".join(map(str, [ntok] + p["ids"])) + "\n" for p in ps)
    r = subprocess.run([HERE + "/../build/ember", *args, "-t", THREADS, "gen"], input=req, capture_output=True, text=True, check=True).stdout
    return [{"n": x["n"], "s": x["decode_s"], "prefill_s": x["prefill_s"], "passes": x["passes"], "out": x["out"]} for x in map(json.loads, r.splitlines())]
def llama(args, ps):
    log = open("/tmp/final_bench_server.log", "w"); srv = subprocess.Popen([SERVER, "--port", str(PORT), "--host", "127.0.0.1", "-np", "1", "-c", "8192", "-t", THREADS, *args], stdout=log, stderr=log)
    try:
        for _ in range(600):
            time.sleep(.2)
            if srv.poll() is not None: sys.exit("llama-server exited, see /tmp/final_bench_server.log")
            try: http.open(f"http://127.0.0.1:{PORT}/health", timeout=2); break
            except OSError: continue
        else: sys.exit("llama-server did not start")
        res = []
        for p in ps:
            r = urllib.request.Request(f"http://127.0.0.1:{PORT}/completion", json.dumps({"prompt": p["ids"], "n_predict": ntok, "temperature": 0, "repeat_penalty": 1, "cache_prompt": False, "return_tokens": True}).encode(), {"Content-Type": "application/json"})
            x = json.loads(http.open(r, timeout=600).read()); t = x["timings"]
            res.append({"n": t["predicted_n"], "s": t["predicted_ms"] / 1e3, "prefill_s": t["prompt_ms"] / 1e3, "out": x["tokens"]})
        return res
    finally: srv.terminate(); srv.wait()

sets = {}
for p in json.load(open(HERE + "/../results/speed_prompts.json")): sets.setdefault(p["set"], []).append(p)
rng = random.Random(1); cpu = next(l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")); rows = []
for r in range(rounds):
    ps = [s[r % len(s)] for s in sets.values()]; order = names[:]; rng.shuffle(order)
    for name in order:
        kind, *args = CONFIGS[name]
        for p, x in zip(ps, (ember if kind == "ember" else llama)(args, ps)): rows.append({"round": r, "config": name, "id": p["id"], "set": p["set"], "prompt": len(p["ids"]), **x})
    json.dump({"cpu": cpu, "threads": 4, "tokens": ntok, "configs": {n: CONFIGS[n] for n in names}, "rows": rows}, open(out, "w"))
    print(f"round {r + 1}: " + ", ".join(f"{n} {sum(x['n'] - 1 for x in rows if x['config'] == n and x['round'] == r) / sum(x['s'] for x in rows if x['config'] == n and x['round'] == r):.1f}" for n in names), flush=True)
speed = lambda rs: sum(x["n"] - 1 for x in rs) / sum(x["s"] for x in rs)
print(f"{'':32s} tok/s   per round min / median / max   prompt tok/s   by set")
for n in names:
    R = [x for x in rows if x["config"] == n]; per = [speed([x for x in R if x["round"] == r]) for r in range(rounds)]
    print(f"{n:32s} {speed(R):6.1f}  {min(per):6.1f} {st.median(per):6.1f} {max(per):6.1f}   {sum(x['prompt'] for x in R) / sum(x['prefill_s'] for x in R):7.0f}      " + " ".join(f"{s} {speed([x for x in R if x['set'] == s]):.0f}" for s in sets) + (f"   tokens per pass {sum(x['n'] - 1 for x in R) / sum(x['passes'] for x in R):.2f}" if "passes" in R[0] else ""))
