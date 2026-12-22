"""Talk to the model. usage: ask.py [--no-think] [engine options, e.g. --slack 0.5]      (type a question, get an answer; Ctrl-D ends)
The environment variable SKETCH names the sketch of the output layer; empty (SKETCH=) runs without one, slower."""
import json, os, subprocess, sys
from chat import Chat
from paths import DATA, LFM3, THREADS
HERE = os.path.dirname(os.path.abspath(__file__)); M = os.environ.get("LFM3_DIR", LFM3) + "/"; SKETCH = os.environ.get("SKETCH", DATA + "sketch3.bin")
opts = sys.argv[1:]; think = "--no-think" not in opts; opts = [o for o in opts if o != "--no-think"] + ([] if think else ["--ban", "124901"])  # 124901: <think>
p = subprocess.Popen([HERE + "/../build/ember", "-m", M + "LFM3-1.7B-QAD-Q4_0.gguf", "-t", THREADS, "-d", M + "LFM3-1.7B-DFlash2-Q4_0.gguf", *(["--sketch", SKETCH] if SKETCH else []), *opts, "gen"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
c, msgs = Chat(), []
while True:
    try: q = input("\n> ")
    except EOFError: break
    msgs.append({"role": "user", "content": q}); ids = c.encode(msgs, thinking=think)
    p.stdin.write(" ".join(map(str, [4000] + ids)) + "\n"); p.stdin.flush(); line = p.stdout.readline()
    if not line: sys.exit("the engine stopped")
    r = json.loads(line); text = c.decode(r["out"], False).replace("<|im_end|>", ""); print(text)
    print(f"[{r['n']} tokens, {(r['n'] - 1) / r['decode_s']:.0f} tokens/s; prompt of {len(ids)} tokens in {r['prefill_s']:.2f} s]")
    msgs.append({"role": "assistant", "content": text.split("</think>")[-1].strip()})
p.stdin.close(); p.wait()
