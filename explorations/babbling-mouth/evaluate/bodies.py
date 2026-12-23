"""The learned plans in other throats (page/settings.json): does each voice hold its pitch, and is it still understood?

usage: bodies.py pitch PLANS.json                      pitch asked for against pitch obtained on held vowels
       bodies.py words PLANS.json N [moon|large]       word error rate on N development sentences -> evaluate/results/bodies.json"""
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


def words(plans, n, which="moon"):
    import torch, devscore as d
    from ears import to16k
    from say import Speaker
    items = json.load(open("/home/user/work/devset.json"))[:int(n)]; ref = [d.norm(u["text"]) for u in items]; asr = dict(moon=d.Moon, large=lambda: d.W2V("facebook/wav2vec2-large-960h-lv60-self"))[which](); out = {}
    for b in BODIES:
        sp = Speaker(plans); an = v.adult().copy(**b["anatomy"]); ys = d.speak_controls([sp.controls(u["text"] + ".", b["pitch"], b.get("speed", 1), b.get("range", 1), b["breath"]) for u in items], an)
        hyp = asr([to16k(y[None] / (np.abs(y).max() + 1e-6) * .5)[0].numpy() for y in ys]); w, lo, hi = d.interval(ref, hyp); out[b["id"]] = dict(wer=round(w, 3), low=round(lo, 3), high=round(hi, 3), n=len(ref), judge=which); print(b["name"], out[b["id"]], flush=True)
        for r, h in list(zip(ref, hyp))[:3]: print("  said :", r, "\n  heard:", h)
    os.makedirs(HERE + "/results", exist_ok=True); json.dump(dict(plans="/".join(plans.split("/")[-2:]), bodies=out), open(HERE + "/results/bodies.json", "w"), indent=1)


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
