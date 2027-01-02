"""The learning curve: word error rate of saved plans, in the order of practice, all on the same development sentences, with the same
learned rhythm and melody and the same voice settings: only the movements differ. The judge is Moonshine, which never took part in practice.

usage: curve.py N PLANS.json[=label] [PLANS.json[=label] ...]     -> evaluate/results/curve.jsonl; plans that are already in it with the same N are not judged again
       curve.py N human      recordings of people reading the same sentences -> evaluate/results/curve_human.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../engine", HERE + "/../listener", HERE + "/../speak"]
import numpy as np
import devscore as d
from ears import to16k
from say import Speaker

OUT = HERE + "/results/curve.jsonl"


wave = lambda ys: [to16k(y[None] / (np.abs(y).max() + 1e-6) * .5)[0].numpy() for y in ys]


def human(n):
    import heard
    items = json.load(open("/home/user/work/devset.json"))[:n]; ref = [d.norm(u["text"]) for u in items]; hyp = d.Moon()(wave(heard.people(items))); w, lo, hi = d.interval(ref, hyp); r = dict(n=n, wer=round(float(w), 4), low=round(float(lo), 4), high=round(float(hi), 4), all_right=float(np.mean([a == b for a, b in zip(ref, hyp)]))); print(r); json.dump(r, open(HERE + "/results/curve_human.json", "w"))


def main():
    n = int(sys.argv[1]); old = {r["plans"]: r for r in map(json.loads, open(OUT))} if os.path.exists(OUT) else {}; items = json.load(open("/home/user/work/devset.json"))[:n]; ref = [d.norm(u["text"]) for u in items]; asr = None; rows = []
    for a in sys.argv[2:]:
        f, _, label = a.partition("="); name = "/".join(f.split("/")[-2:]); info = json.load(open(f))["info"]
        if name in old and old[name]["n"] == n: rows.append({**old[name], "label": label}); continue
        asr = asr or d.Moon(); sp = Speaker(f); ys = d.speak_controls([sp.controls(u["text"] + ".") for u in items]); w, lo, hi = d.interval(ref, asr(wave(ys)))
        rows.append(dict(plans=name, n=n, stage=info["stage"], hours=info.get("total_spoken_hours", 0) + info.get("model_hours", 0), minutes=info.get("total_minutes", 0), wer=round(w, 4), low=round(lo, 4), high=round(hi, 4), label=label)); print(rows[-1], flush=True)
    seen = {r["plans"] for r in rows}; rows = sorted(rows + [r for k, r in old.items() if k not in seen], key=lambda r: r["hours"]); open(OUT, "w").write("".join(json.dumps(r) + "\n" for r in rows))


if __name__ == "__main__":
    human(int(sys.argv[1])) if sys.argv[2] == "human" else main()
