"""Requests for calibration text: training prompts (no_robots, GSM8K train), none of which is used in a test. Odd ones with reasoning.
usage: calib_qwen3.py N TOKENS SEED > requests    then: ember-qwen3 ... gen < requests > answers"""
import random, sys
import pyarrow.parquet as pq, glob
from tokenizers import Tokenizer
from paths import DATA, QWEN3
n, mx, seed = map(int, sys.argv[1:4]); D = DATA; t = Tokenizer.from_file(QWEN3 + "tokenizer.json")
chat = [m[0]["content"] for f in glob.glob(D + "no_robots/*train*") for m in pq.read_table(f)["messages"].to_pylist() if m[0]["role"] == "user"]
gsm = [q + "\nPlease reason step by step, and put your final answer within \\boxed{}." for f in glob.glob(D + "gsm8k/*train*") for q in pq.read_table(f)["question"].to_pylist()]
rng = random.Random(seed); ps = rng.sample([c for c in chat if len(c) < 3000], n * 2 // 3) + rng.sample(gsm, n - n * 2 // 3); rng.shuffle(ps)
for i, p in enumerate(ps): print(mx, *t.encode(f"<|im_start|>user\n{p}<|im_end|>\n<|im_start|>assistant\n" + ("" if i % 2 else "<think>\n\n</think>\n\n"), add_special_tokens=False).ids)
