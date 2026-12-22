"""Greedy answers from llama-server, several requests in parallel; appends to OUT and skips what is already there.
usage: eval_llamacpp.py MODEL.gguf TASKS.jsonl N MAX_TOKENS OUT.jsonl [PARALLEL [BANNED_TOKEN]]"""
import json, os, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from paths import LLAMA, THREADS
SERVER = LLAMA + "llama-server"; PORT = 8099
model, tasks, n, mx, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; par = int(sys.argv[6]) if len(sys.argv) > 6 else 8; ban = int(sys.argv[7]) if len(sys.argv) > 7 else None
todo = [json.loads(l) for l in open(tasks)][:n]
done = {json.loads(l)["id"] for l in open(out)} if os.path.exists(out) else set(); todo = [t for t in todo if t["id"] not in done]
def post(path, body, timeout=7200):
    r = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=timeout).read())
def ask(t):
    body = {"prompt": t["ids"], "n_predict": mx, "temperature": 0, "repeat_penalty": 1, "cache_prompt": False, "return_tokens": True}
    if ban is not None: body["logit_bias"] = [[ban, False]]
    if "pick" in t: body |= {"n_predict": 1, "grammar": "root ::= " + " | ".join(f'" {a}"' for a in t["letters"])}  # best letter only
    return post("/completion", body)
log = open(out + ".server.log", "w")
srv = subprocess.Popen([SERVER, "-m", model, "-t", THREADS, "-np", str(par), "-c", str(par * 4096), "--port", str(PORT), "--host", "127.0.0.1"], stdout=log, stderr=log)
try:
    for _ in range(300):
        time.sleep(0.5)
        if srv.poll() is not None: raise SystemExit("server exited, see " + out + ".server.log")
        try:
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{PORT}/health", timeout=2); break
        except OSError: continue
    else: raise SystemExit("server did not start")
    t0, tok = time.time(), 0
    with open(out, "a") as f, ThreadPoolExecutor(par) as ex:
        for i, (t, r) in enumerate(zip(todo, ex.map(ask, todo))):
            f.write(json.dumps({"id": t["id"], "out": r["tokens"]}) + "\n"); f.flush(); tok += len(r["tokens"])
            if i % 20 == 19: print(f"{i + 1}/{len(todo)}  {tok / (time.time() - t0):.1f} tok/s overall", flush=True)
finally:
    srv.terminate(); srv.wait()
