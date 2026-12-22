"""Tokens per round for several versions of the main model, with the same drafter: 40 mixed prompts and 40 GSM8K questions, at most 160 tokens each.
usage: acceptance_qwen3.py TARGET.gguf [TARGET.gguf ...]      (the differences are paired by prompt, against the first file)"""
import json, os, statistics as st, subprocess, sys
from tokenizers import Tokenizer
from chat import Chat
from paths import DATA, QWEN3, REPO, THREADS
q = Tokenizer.from_file(QWEN3 + "tokenizer.json"); c = Chat()
def prompt(t): return q.encode("<|im_start|>user\n" + c.decode(t["ids"], False).split("<|im_start|>user\n")[1].split("<|im_end|>")[0] + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n", add_special_tokens=False).ids
sets = {"mixed": [p["ids"] for p in json.load(open(REPO + "results/speed_prompts_qwen3.json"))[:40]], "GSM8K": [prompt(json.loads(l)) for l in open(DATA + "eval/gsm8k.jsonl").readlines()[:40]]}
for name, ps in sets.items():
    first = None
    for m in sys.argv[1:]:
        cmd = [REPO + "build/ember-qwen3", "-m", m, "-d", QWEN3 + "draft_n4.gguf", "--sketch", DATA + "qwen3_sketch.bin", "-t", THREADS, "gen"]
        x = [json.loads(l) for l in subprocess.run(cmd, input="".join(" ".join(map(str, [160] + p)) + "\n" for p in ps), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=True).stdout.splitlines()]
        r = [(a["n"] - 1) / a["passes"] for a in x]; first = first or r; d = [a - b for a, b in zip(r, first)]
        print(f"{name:6s} {os.path.basename(m):20s} {sum(a['n'] - 1 for a in x) / sum(a['passes'] for a in x):.2f} tokens per round" + (f"; per prompt {st.mean(d):+.2f} (standard error {st.stdev(d) / len(d) ** .5:.2f}) against the first" if r is not first else ""), flush=True)
