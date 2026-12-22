"""Quality tests. usage: eval_data.py gsm8k|ifeval|arc N OFFSET > tasks.jsonl   (fixed random order, seed 0; prompts as token ids)
GSM8K: with the reasoning phase. IFEval: without it, so that enough prompts fit in the time available. ARC: no generation, letters are compared."""
import json, random, sys
import pyarrow.parquet as pq
from chat import Chat
from paths import DATA
kind, n, off = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); D = DATA; c = Chat()
if kind == "gsm8k":
    rows = pq.read_table(D + "gsm8k/test.parquet").to_pylist()
    items = [(r["question"] + "\n\nPlease reason step by step, and put your final answer within \\boxed{}.", True, {"answer": r["answer"].split("####")[1].strip().replace(",", "")}) for r in rows]
elif kind == "ifeval":
    items = [(r["prompt"], False, {"key": r["key"], "instruction_id_list": r["instruction_id_list"], "kwargs": r["kwargs"], "prompt": r["prompt"]}) for r in map(json.loads, open(D + "ifeval/input.jsonl"))]
else:
    items = []
    for r in pq.read_table(D + "arc/test.parquet").to_pylist():
        L = "ABCDE"[: len(r["choices"]["text"])]; ans = L[list(r["choices"]["label"]).index(r["answerKey"])]
        items.append((r["question"] + "\n" + "\n".join(f"{a}. {t}" for a, t in zip(L, r["choices"]["text"])) + "\nAnswer with the letter of the correct option only.", False, {"answer": ans, "letters": L}))
idx = list(range(len(items))); random.Random(0).shuffle(idx)
for i in idx[off : off + n]:
    q, think, meta = items[i]; ids = c.encode([{"role": "user", "content": q}], thinking=think)
    if kind == "arc":  # the answer is started for the model; the letters' probabilities are compared
        ids += c.tok.encode("The correct answer is", add_special_tokens=False).ids; meta["pick"] = [c.tok.encode(" " + a, add_special_tokens=False).ids for a in meta["letters"]]
        assert all(len(p) == 1 for p in meta["pick"]); meta["pick"] = [p[0] for p in meta["pick"]]
    print(json.dumps({"id": f"{kind}-{i}", "ids": ids, **meta}))
