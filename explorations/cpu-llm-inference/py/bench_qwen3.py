"""Speed of Qwen3-0.6B in several settings on the same prompts, in turn (blocks of 5 prompts), so that the machine's good and bad moments
hit all of them. At most 256 greedy tokens per prompt; generation stops at the end of the answer.
usage: bench_qwen3.py N_PROMPTS OUT.json"""
import json, subprocess, sys, time, urllib.request
from paths import DATA, LLAMA, QWEN3, THREADS
Q = QWEN3; P = json.load(open("results/speed_prompts_qwen3.json")); n = int(sys.argv[1]); P = [P[i * len(P) // n] for i in range(n)]; PORT = 8093; http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
E = ["build/ember-qwen3", "-m", Q + "target_gptq.gguf", "-d", Q + "draft_n4.gguf", "--sketch", DATA + "qwen3_sketch.bin", "-t", THREADS]
def ember(*opt):
    def f(ps): r = subprocess.run([*E, *opt, "gen"], input="".join(" ".join(map(str, [256] + p["ids"])) + "\n" for p in ps), capture_output=True, text=True, check=True); return [{k: x[k] for k in ("n", "passes", "decode_s", "out")} for x in map(json.loads, r.stdout.splitlines())]
    return f
def llama(gguf):
    def f(ps):
        s = subprocess.Popen([LLAMA + "llama-server", "-m", Q + gguf, "-t", THREADS, "-np", "1", "-c", "4096", "--port", str(PORT), "--host", "127.0.0.1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); res = []
        try:
            for _ in range(200):
                time.sleep(.3)
                try: http.open(f"http://127.0.0.1:{PORT}/health", timeout=2); break
                except OSError: continue
            for p in ps:
                b = {"prompt": p["ids"], "n_predict": 256, "temperature": 0, "repeat_penalty": 1, "cache_prompt": False, "return_tokens": True}
                r = json.loads(http.open(urllib.request.Request(f"http://127.0.0.1:{PORT}/completion", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=600).read()); t = r["timings"]; res.append({"n": t["predicted_n"], "passes": t["predicted_n"], "decode_s": t["predicted_ms"] / 1e3, "out": r["tokens"]})
        finally: s.terminate(); s.wait()
        return res
    return f
V = {"ember, 15 nodes": ember("--nodes", "15"), "ember, 15 nodes, slack 1": ember("--nodes", "15", "--slack", "1"), "ember, one token per pass": ember("--nodes", "0"), "llama.cpp, Q4_0": llama("q4_0.gguf")}; R = {k: [] for k in V}
for i in range(0, n, 5):
    for k, f in V.items(): R[k] += f(P[i : i + 5])
json.dump(R, open(sys.argv[2], "w")); base = R["ember, one token per pass"]
for k, r in R.items():
    T = sum(x["decode_s"] for x in r); s = sorted((x["n"] - 1) / x["decode_s"] for x in r); print(f"{k:28s} {sum(x['n'] - 1 for x in r) / T:6.1f} tok/s; per prompt {s[0]:.0f} to {s[-1]:.0f}, median {s[len(s) // 2]:.0f}; {sum(x['n'] - 1 for x in r) / sum(x['passes'] for x in r):.2f} tokens per pass; same text as plain ember: {sum(x['out'] == y['out'] for x, y in zip(r, base))}/{n}")
