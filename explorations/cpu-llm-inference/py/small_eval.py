"""small_eval.py MODEL.gguf LABEL N : GSM8K and IFEval answers from a small model through its own chat template, in the format of score.py"""
import json, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "/home/user/claude-sandbox/explorations/cpu-llm-inference/py")
from chat import Chat, EOS
model, label, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); E = "/home/user/data/eval/"; P = 8091; c = Chat(); http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
srv = subprocess.Popen(["/home/user/ggml-org/llama.cpp/build/bin/llama-server", "-m", model, "-t", "4", "-np", "8", "-c", "32768", "--jinja", "--port", str(P), "--host", "127.0.0.1"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def user(t): return c.decode(t["ids"], False).split("<|im_start|>user\n")[1].split("<|im_end|>")[0]
def ask(a):
    kind, t = a; b = {"messages": [{"role": "user", "content": user(t)}], "temperature": 0, "repeat_penalty": 1, "max_tokens": 1024, "chat_template_kwargs": {"enable_thinking": False}}
    r = json.loads(http.open(urllib.request.Request(f"http://127.0.0.1:{P}/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=900).read()); m = r["choices"][0]
    text = m["message"]["content"] or ""; return kind, t["id"], c.tok.encode("</think>" + text, add_special_tokens=False).ids + ([EOS] if m["finish_reason"] == "stop" else [])
try:
    for _ in range(300):
        time.sleep(.3)
        try: http.open(f"http://127.0.0.1:{P}/health", timeout=2); break
        except OSError: continue
    todo = [(k, json.loads(l)) for k in ("gsm8k", "ifeval") for l in open(E + k + ".jsonl").readlines()[:n]]; t0 = time.time()
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(ask, todo))
    for k in ("gsm8k", "ifeval"): open(f"/tmp/claude-0/s/366850771026/scratchpad/sm_{label}_{k}.jsonl", "w").writelines(json.dumps({"id": i, "out": o}) + "\n" for kk, i, o in res if kk == k)
    print(label, f"{time.time() - t0:.0f} s, {sum(len(o) for _, _, o in res)} tokens")
finally: srv.terminate(); srv.wait()
