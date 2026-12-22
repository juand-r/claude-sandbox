"""Answers of Qwen3-0.6B from ember-qwen3 to the GSM8K and IFEval prompts, written in the token format of score.py.
usage: eval_qwen3.py KIND N think|direct OUT.jsonl MAX_TOKENS [engine options ...]"""
import json, subprocess, sys
from tokenizers import Tokenizer
from chat import Chat, EOS
from paths import DATA, QWEN3, THREADS
kind, n, mode, out, cap = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], int(sys.argv[5]); Q = QWEN3; c = Chat(); q = Tokenizer.from_file(Q + "tokenizer.json"); END = 151645
tasks = [json.loads(l) for l in open(f"{DATA}eval/{kind}.jsonl").readlines()[:n]]
def prompt(t):
    u = c.decode(t["ids"], False).split("<|im_start|>user\n")[1].split("<|im_end|>")[0]
    return q.encode(f"<|im_start|>user\n{u}<|im_end|>\n<|im_start|>assistant\n" + ("" if mode == "think" else "<think>\n\n</think>\n\n"), add_special_tokens=False).ids
cmd = ["build/ember-qwen3", "-m", Q + "target_gptq.gguf", "-d", Q + "draft_n4.gguf", "--nodes", "15", "--sketch", DATA + "qwen3_sketch.bin", "-t", THREADS, *sys.argv[6:], "gen"]
r = subprocess.run(cmd, input="".join(" ".join(map(str, [cap] + prompt(t))) + "\n" for t in tasks), capture_output=True, text=True, check=True); R = [json.loads(l) for l in r.stdout.splitlines()]; assert len(R) == n
with open(out, "w") as f:
    for t, x in zip(tasks, R):
        end = x["out"][-1] == END; text = q.decode([i for i in x["out"] if i != END], skip_special_tokens=False)
        f.write(json.dumps({"id": t["id"], "out": c.tok.encode(("" if mode == "think" else "</think>") + text, add_special_tokens=False).ids + ([EOS] if end else []), "n": x["n"], "passes": x["passes"], "decode_s": x["decode_s"]}) + "\n")
print(f"{kind} {mode}: {sum(x['n'] for x in R)} tokens, {sum(x['n'] - 1 for x in R) / sum(x['passes'] for x in R):.2f} per pass, {sum(x['n'] - 1 for x in R) / sum(x['decode_s'] for x in R):.0f} tok/s while decoding")
