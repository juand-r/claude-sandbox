"""Speed of ember-qwen3 with different numbers of threads, in turn, on 10 prompts x 128 tokens, and where the time of a round goes.
Per phase it fits time = a + b / T; a is the part that more cores do not shorten. Stops with an error if the text depends on the thread count.
Phases: target = the 28 layers of the model, head = its output layer, inject = accepted tokens' features into the drafter, draft_block = the
drafter, draft_tree = choice of the tree, commit = clearing rejected tokens from the cache.
usage: scaling.py ROUNDS 1,2,4,8,16 OUT.json [engine options]"""
import hashlib, json, subprocess, sys
import numpy as np
from paths import DATA, QWEN3, REPO
P = json.load(open(REPO + "results/speed_prompts_qwen3.json"))[2:50:5]; req = "".join(" ".join(map(str, [128] + p["ids"])) + "\n" for p in P)
rounds, TS = int(sys.argv[1]), [int(x) for x in sys.argv[2].split(",")]; R, texts = {t: [] for t in TS}, {}
for r in range(rounds):
    for t in TS if r % 2 == 0 else TS[::-1]:
        cmd = [REPO + "build/ember-qwen3", "-m", QWEN3 + "target_gptq.gguf", "-d", QWEN3 + "draft_n4.gguf", "--sketch", DATA + "qwen3_sketch.bin", "-t", str(t), *sys.argv[4:], "gen"]
        x = [json.loads(l) for l in subprocess.run(cmd, input=req, capture_output=True, text=True, check=True).stdout.splitlines()]; k = sum(a["passes"] for a in x)
        n, s = sum(a["n"] - 1 for a in x), sum(a["decode_s"] for a in x); texts.setdefault(hashlib.md5(json.dumps([a["out"] for a in x]).encode()).hexdigest()[:12], set()).add(t)
        R[t].append({"tok_s": n / s, "round_ms": s / k * 1e3, "tokens_per_round": n / k, **{p: sum(a["phases_ms_per_pass"][p] * a["passes"] for a in x) / k for p in x[0]["phases_ms_per_pass"]}})
phases = list(R[TS[0]][0])[3:]; med = {t: {k: float(np.median([a[k] for a in R[t]])) for k in R[t][0]} for t in TS}; json.dump({"runs": R, "median": med, "text": {k: sorted(v) for k, v in texts.items()}}, open(sys.argv[3], "w"), indent=1)
print("threads   tok/s (lowest to highest)   ms per round   " + "".join(f"{p:>12s}" for p in phases))
for t in TS: v = [a["tok_s"] for a in R[t]]; print(f"{t:7d} {med[t]['tok_s']:7.1f} ({min(v):.0f} to {max(v):.0f}){'':12s}{med[t]['round_ms']:8.2f}      " + "".join(f"{med[t][p]:12.2f}" for p in phases))
if len(TS) > 1:
    fit = {p: np.polyfit([1 / t for t in TS], [med[t][p] for t in TS], 1) for p in ["round_ms"] + phases}
    for i, name in ((1, "a, ms"), (0, "b, ms")): print(f"{name:35s}{fit['round_ms'][i]:13.2f}      " + "".join(f"{fit[p][i]:12.2f}" for p in phases))
print(f"{med[TS[0]]['tokens_per_round']:.2f} tokens per round; md5 of the text: {', '.join(texts)}")
if len(texts) > 1: sys.exit(f"the text depends on the number of threads: {texts}")
