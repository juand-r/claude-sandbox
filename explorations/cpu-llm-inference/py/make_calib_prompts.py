"""Prompts for fitting (not for evaluation): no_robots train and GSM8K train. usage: make_calib_prompts.py N MAX_TOKENS SEED > requests"""
import random, sys
import pyarrow.parquet as pq
from chat import Chat
from paths import DATA
n, mx, seed = map(int, sys.argv[1:4]); D = DATA
chat = [m[:1] if m[0]["role"] == "user" else m[:2] for m in pq.read_table(D + "no_robots/train.parquet")["messages"].to_pylist()]
math = [[{"role": "user", "content": q}] for q in pq.read_table(D + "gsm8k/train.parquet")["question"].to_pylist()]
r = random.Random(seed); c = Chat(); out = []
for i in range(n):
    ids = c.encode(r.choice(chat if i % 3 else math))
    if len(ids) < 1500: out.append(" ".join(map(str, [mx] + ids)))
print("\n".join(out))
