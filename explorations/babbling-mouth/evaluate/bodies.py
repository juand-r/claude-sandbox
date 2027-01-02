"""The learned plans in other throats (page/settings.json): does each voice hold its pitch, and is it still understood?

usage: bodies.py pitch PLANS.json                      pitch asked for against pitch obtained on held vowels
       bodies.py words N BODY=PLANS.json ...          word error rate on N development sentences -> evaluate/results/bodies.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../engine", HERE + "/../listener", HERE + "/../speak"]
import numpy as np
import motor as m
from motor import v

S = json.load(open(HERE + "/../page/settings.json")); BODIES = S["bodies"]; ALL = {b["id"]: b for b in S["bodies"] + S["lab"]}


def f0_of(y, guess, fs=v.FS):
    """Pitch by autocorrelation, within half an octave of the guess"""
    y = y - y.mean(); lags = np.arange(int(fs / guess / 1.42), int(fs / guess * 1.42) + 1); r = np.array([np.dot(y[:-k], y[k:]) / np.sqrt(np.dot(y[:-k], y[:-k]) * np.dot(y[k:], y[k:]) + 1e-12) for k in lags]); j = r.argmax(); return fs / lags[j], r[j]


def pitch(plans):
    pl = m.Plans.load(plans); vowels = [p for p in m.PHONES[1:] if p in m.VOWELS and p not in m.GLIDING]
    for b in BODIES:
        c = np.concatenate([m.controls(pl, np.array([0, m.PID[p], 0]), np.array([0, .1, .8, 1.0]), float(b["pitch"]), float(b["breath"])) for p in vowels]); an = v.adult().copy(**b["anatomy"]); y = v.synth_many(c, [an] * len(c), seeds=np.arange(len(c)))
        g = [f0_of(q[int(.35 * v.FS):int(.65 * v.FS)], b["pitch"]) for q in y]; print(f"{b['name']}: asked {b['pitch']} Hz;", " ".join(f"{p.lower()} {f:.0f}" + ("" if r > .8 else f"(?{r:.2f})") for p, (f, r) in zip(vowels, g)), "| level", " ".join("%.0f" % (20 * np.log10(np.sqrt((q ** 2).mean()) + 1e-9)) for q in y))


def words(n, *jobs):
    """Each job is BODY=PLANS.json. The same development sentences in the learned rhythm; the judge is Moonshine, which took no part in practice"""
    import devscore as d
    from curve import wave
    from say import Speaker
    items = json.load(open("/home/user/work/devset.json"))[:int(n)]; ref = [d.norm(u["text"]) for u in items]; asr = d.Moon(); f = HERE + "/results/bodies.json"; out = json.load(open(f)) if os.path.exists(f) else {}
    for job in jobs:
        name, plans = job.split("="); b = ALL[name]; sp = Speaker(plans); ys = d.speak_controls([sp.controls(u["text"] + ".", b["pitch"], b["speed"], b.get("range", 1), b["breath"]) for u in items], m.body(name)[0]); hyp = asr(wave(ys)); w, lo, hi = d.interval(ref, hyp)
        key = name + " " + "/".join(plans.split("/")[-2:]); out[key] = dict(body=name, plans="/".join(plans.split("/")[-2:]), stage=json.load(open(plans))["info"]["stage"], n=int(n), wer=round(float(w), 4), low=round(float(lo), 4), high=round(float(hi), 4), all_right=float(np.mean([a == b_ for a, b_ in zip(ref, hyp)])))
        print(key, out[key], flush=True); [print("  said :", r, "\n  heard:", h) for r, h in list(zip(ref, hyp))[:2]]; json.dump(out, open(f, "w"), indent=1)


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
