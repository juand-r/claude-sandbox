"""Collect the measured results for the page into web/results.json.

Numbers come only from the runs' eval.jsonl and samples.jsonl files; the sentences
around them are written here. Controls are compared at the same step (MATCHED).
usage: web_results.py [--matched 2000]
"""
import argparse, json, os
import numpy as np
import tasks, evaluate
from model import BOS, encode

ap = argparse.ArgumentParser()
ap.add_argument("--matched", type=int, default=2000)
args = ap.parse_args()
DOMAINS = [("story", "Stories"), ("math", "Sums"), ("code", "Python code"), ("logic", "Logic puzzles")]
TASKS = [("math", "Sums, e.g. 22+49="), ("logic", "Logic puzzles, e.g. who is tallest?"), ("code_correct", "Python functions that work")]


def evals(run):
    path = f"runs/{run}/eval.jsonl"
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def full_at(run, step=None):
    """The full evaluation at a given step (or the last full one)."""
    rs = [r for r in evals(run) if "math" in r and (step is None or r["step"] == step)]
    return rs[-1] if rs else None


def pct(v):
    return f"{100 * v:.1f}%" if v < 0.1 else f"{100 * v:.0f}%"


def unigram_bits():
    q = tasks.unigram()
    docs = evaluate.heldout_docs()
    out = {}
    for d, ds in docs.items():
        ids = np.concatenate([np.concatenate([encode(s), [BOS]]) for s in ds])
        out[d] = float(-np.log2(q[ids]).mean())
    return out


models = []
fly_last = full_at("fly")
if fly_last and fly_last["step"] != args.matched:
    models.append({"label": f"Fly wiring, {fly_last['step']:,} steps", "me": True, "run": "fly", **fly_last})
for run, label in [("fly", "Fly wiring"), ("degree", "Shuffled wiring"), ("layered", "Shuffled wiring, distances kept"),
                   ("frozen", "Fly wiring, strengths frozen"), ("gru", "Ordinary network (GRU)")]:
    r = full_at(run, args.matched)
    if r:
        models.append({"label": label + (f", {args.matched:,} steps" if run == "fly" else ""), "me": run == "fly" and not models,
                       "run": run, **r})
models.append({"label": "Letter frequencies only", "me": False, "run": "unigram", "bits": unigram_bits()})
for m in models:
    m.pop("eval_sec", None)

best = models[0]
# samples come from the saved held-out answers of the model shown first (analysis.py answers);
# the fly's first training run predates samples.jsonl, so this is the one source for every step
show = json.load(open(f"results/analysis/answers_fly_{best['step']}.json"))
assert show["step"] == best["step"], (show["step"], best["step"])
samples = [{"label": "A story it wrote (the prompt is the first few words)", "text": s} for s in show["stories"][:2]]
samples.append({"label": "Sums, greedy answers",
                "text": "\n".join(f"{p}{g}   {'right' if g == a else 'wrong, ' + a}" for p, a, g in show["math"][:8])})
samples.append({"label": "Logic puzzles, greedy answers",
                "text": "\n".join(f"{p}{g}   {'right' if g == a else 'wrong, ' + a}" for p, a, g in show["logic"][:6])})
for p, ref, g in show["code"][:2]:
    samples.append({"label": "A function it wrote (the comment and first line are the prompt)", "text": p + g.rstrip("\x02")})

chars = best.get("chars", 0)
res = {
    "title": "What it learned",
    "lede": (f"Measured on held-out stories and problems after {best.get('step', 0):,} training steps "
             f"({chars / 1e6:.1f} million characters). The controls were trained the same way for {args.matched:,} steps."),
    "figures": [
        {"value": f"{best['bits']['story']:.2f}", "label": "bits per character on held-out stories"},
        {"value": pct(best.get("math", 0)), "label": "of held-out sums answered exactly"},
        {"value": pct(best.get("logic", 0)), "label": "of held-out logic puzzles answered exactly"},
        {"value": pct(best.get("code_correct", 0)), "label": "of held-out functions that run correctly"},
    ] if "math" in best else [],
    "domains": [{"key": k, "label": l} for k, l in DOMAINS],
    "tasks": [{"key": k, "label": l} for k, l in TASKS],
    "models": models,
    "samples": samples,
    "controls": ("Controls: the shuffled wiring keeps every neuron's number of inputs and outputs and the signs, "
                 "but connects them at random, which also brings the output neurons much closer to the input; "
                 "the second shuffle keeps, in addition, every neuron's distance from the input; "
                 "the frozen fly keeps its initial strengths and trains only the readout; "
                 "the GRU is an ordinary recurrent network with about as many trained numbers as the fly brain."),
    "bits_note": (f"Every trained network below had {args.matched:,} steps on the same data; the last row predicts from "
                  "letter frequencies alone." if best["step"] == args.matched else
                  f"The first row is the fly network after {best['step']:,} steps. Every other trained network below, the fly "
                  f"network's second row included, had {args.matched:,} steps on the same data; the last row predicts from "
                  "letter frequencies alone."),
    "trained": f"Trained for {best.get('step', 0):,} steps ({chars / 1e6:.1f} million characters) on four processor cores.",
    "footer": "Code, training logs and a full report with the methods and caveats accompany this page.",
    "vocab": {"names": tasks.NAMES, "rel": [list(r) for r in tasks.REL]},
}
json.dump(res, open("web/results.json", "w"), indent=1)
print(json.dumps({m["label"]: m["bits"] for m in models}, indent=1))
