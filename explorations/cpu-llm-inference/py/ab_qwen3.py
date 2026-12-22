"""Compare builds or options of ember-qwen3: runs the variants in turn (the speed of a shared machine drifts) on 10 prompts x 128 tokens.
Prints medians over the rounds, tokens per round, and whether the text is the same as with the first variant.
usage: ab_qwen3.py ROUNDS "label|binary|options" ...
e.g.   ab_qwen3.py 5 "before|/tmp/before|" "after|build/ember-qwen3|" "31 nodes|build/ember-qwen3|--nodes 31"      (threads: EMBER_THREADS, or -t in the options)"""
import json, statistics as st, subprocess, sys
from paths import DATA, QWEN3, REPO, THREADS
P = json.load(open(REPO + "results/speed_prompts_qwen3.json"))[2:50:5]; req = "".join(" ".join(map(str, [128] + p["ids"])) + "\n" for p in P)
variants = [v.split("|") for v in sys.argv[2:]]; R, text = {v[0]: [] for v in variants}, {}; assert len(R) == len(variants), "labels must differ"
for r in range(int(sys.argv[1])):
    for label, binary, options in variants if r % 2 == 0 else variants[::-1]:
        cmd = [binary, "-m", QWEN3 + "target_gptq.gguf", "-d", QWEN3 + "draft_n4.gguf", "--sketch", DATA + "qwen3_sketch.bin", "-t", THREADS, *options.split(), "gen"]
        x = [json.loads(l) for l in subprocess.run(cmd, input=req, stdout=subprocess.PIPE, text=True, check=True).stdout.splitlines()]
        n, k, s = sum(a["n"] - 1 for a in x), sum(a["passes"] for a in x), sum(a["decode_s"] for a in x); R[label].append((n / s, s / k * 1e3, n / k))
        out = [a["out"] for a in x]; assert text.setdefault(label, out) == out, f"{label}: the text changed from one round to the next"
first = text[variants[0][0]]; print(f"{'':24s} tok/s (lowest to highest)   ms per round   tokens per round   same text as the first")
for label, v in R.items():
    speed, ms, per_round = zip(*v); print(f"{label:24s} {st.median(speed):5.0f} ({min(speed):.0f} to {max(speed):.0f}){'':12s}{st.median(ms):8.2f}{per_round[0]:19.2f}{sum(a == b for a, b in zip(first, text[label])):13d} of {len(first)}")
