"""How often each token of Qwen3's vocabulary occurs in training text (chat, code, mathematics, wikitext) and in the model's own calibration
answers, each source weighted equally; ties (tokens never seen) are broken by token id, because the ids follow the order in which the
tokenizer's training found them useful. Also writes text samples of every source for fitting the output-layer sketch.
usage: token_counts.py answers.jsonl COUNTS.npy SAMPLES.pt"""
import glob, json, random, sys, numpy as np, pyarrow.parquet as pq, torch
from tokenizers import Tokenizer
from paths import DATA, QWEN3
t = Tokenizer.from_file(QWEN3 + "tokenizer.json"); D = DATA; C = D + "corpora/"; rng = random.Random(3)
chat = lambda q, a: f"<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n{a}<|im_end|>"
def pairs(ms): return [chat(a["content"], b["content"]) for m in ms for a, b in zip(m, m[1:]) if a["role"] == "user"]
gsm = pq.read_table(D + "gsm8k/train.parquet"); src = {
    "no_robots": pairs(pq.read_table(D + "no_robots/train.parquet")["messages"].to_pylist()),
    "ultrachat": pairs(pq.read_table(C + "ultrachat.parquet")["messages"].to_pylist()[:6000]),
    "gsm8k": [chat(q, a) for q, a in zip(gsm["question"].to_pylist(), gsm["answer"].to_pylist())],
    "code": [chat(x["instruction"] + "\n" + x["input"], "```\n" + x["output"] + "\n```") for x in json.load(open(C + "code.json"))],
    "math": [chat(q, a) for f in sorted(glob.glob(C + "math_*.parquet")) for r in [pq.read_table(f)] for q, a in zip(r["problem"].to_pylist(), r["solution"].to_pylist())]}
c = np.zeros(151936); sample = {}
def add(name, ids): k = np.bincount(np.concatenate(ids), minlength=len(c)); c[:] += k / k.sum() * 1e7; print(f"{name}: {int(k.sum())} tokens, {int((k > 0).sum())} different", flush=True)
for name, texts in src.items():
    ids = [np.array(e.ids) for i in range(0, len(texts), 1000) for e in t.encode_batch(texts[i : i + 1000], add_special_tokens=False)]; add(name, ids); sample[name] = [x[:448].tolist() for x in rng.sample([x for x in ids if len(x) > 60], 60)]
add("own answers", [np.array(json.loads(l)["out"]) for l in open(sys.argv[1])]); c += (len(c) - np.arange(len(c))) / len(c) * 0.5; np.save(sys.argv[2], c); torch.save(sample, sys.argv[3])
