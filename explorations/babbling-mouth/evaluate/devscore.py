"""Word error rate of the current motor plans on development sentences.
usage: devscore.py PLANS.json[,PLANS.json] [N sentences] [recogniser: moon|large|w2v] [key=value ...]
  timing=own|human   rhythm and melody of the learned model, or durations of the human reader (default own)
  speed= pitch= range= level= (the adult of page/settings.json if not given) wavs=DIR show=4
  log=0              do not add the result to evaluate/results/dev.jsonl (the source of the learning curve)
moon and large (wav2vec2-large) are never used in practice; w2v (wav2vec2-base) is part of the second listener."""
import json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../learn", HERE + "/../engine", HERE + "/../listener"]
import numpy as np, torch, jiwer, soundfile as sf
import transformers; transformers.logging.set_verbosity_error(); transformers.logging.disable_progress_bar()
import motor as m
from motor import v


def pitch(bounds, phones, frames, top=128, r=None):
    """A plain falling line with a small rise on each vowel; the learned pitch model replaces this later."""
    t = (np.arange(frames) + .5) / v.FPS; T = bounds[-1]; f = np.log(top) - 0.28 * t / T
    for i, p in enumerate(phones):
        if m.PHONES[p] in m.VOWELS and p != m.PID["AX"]:
            c = (bounds[i] + bounds[i + 1]) / 2; f = f + 0.05 * np.exp(-((t - c) / 0.06) ** 2)
    return np.exp(m.smooth(f, 0))


def speak_controls(cs, anat=None):
    """Synthesise control tracks of any length, 16 at a time, grouped by length."""
    order = np.argsort([len(c) for c in cs]); out = [None] * len(cs)
    for k in range(0, len(order), v.LANES):
        g = order[k:k + v.LANES]; F = max(len(cs[i]) for i in g)
        pad = np.stack([np.concatenate([cs[i], np.repeat(cs[i][-1:], F - len(cs[i]), 0)]) for i in g]); y = v.synth(pad, anat)
        for i, a in zip(g, y): out[i] = a[:len(cs[i]) * v.FRAME]
    return out


def speak(pl, items, anat=None):
    return speak_controls([m.controls(pl, np.array(u["phones"]), np.array(u["bounds"]), pitch(np.array(u["bounds"]), u["phones"], int(np.ceil(u["bounds"][-1] * v.FPS))))[0] for u in items], anat)


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z' ]", " ", s.lower())).strip()


class W2V:
    def __init__(self, name="facebook/wav2vec2-base-960h"):
        from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
        self.p = Wav2Vec2Processor.from_pretrained(name); self.n = Wav2Vec2ForCTC.from_pretrained(name).eval()

    def __call__(self, xs):
        out = []
        for x in xs:
            i = self.p(x, sampling_rate=16000, return_tensors="pt").input_values
            with torch.no_grad(), torch.autocast("cpu", dtype=torch.bfloat16): z = self.n(i).logits
            out.append(norm(self.p.batch_decode(z.float().argmax(-1))[0]))
        return out


class Moon:
    def __init__(self, name="UsefulSensors/moonshine-base"):
        from transformers import AutoProcessor, MoonshineForConditionalGeneration
        self.p = AutoProcessor.from_pretrained(name); self.n = MoonshineForConditionalGeneration.from_pretrained(name).eval()

    def __call__(self, xs):
        out = []
        for x in xs:
            i = self.p(x, sampling_rate=16000, return_tensors="pt")
            with torch.no_grad(): g = self.n.generate(**i, max_new_tokens=int(len(x) / 16000 * 6.5) + 4, max_length=None)
            out.append(norm(self.p.decode(g[0], skip_special_tokens=True)))
        return out


def interval(ref, hyp, n=1000):
    """Word error rate with a 95% interval from resampling the sentences"""
    e = np.array([(w.substitutions + w.deletions + w.insertions, len(r.split())) for r, h in zip(ref, hyp) for w in [jiwer.process_words(r, h)]]); r = np.random.default_rng(0); k = r.integers(0, len(e), (n, len(e)))
    b = e[k, 0].sum(1) / e[k, 1].sum(1); return e[:, 0].sum() / e[:, 1].sum(), *np.percentile(b, [2.5, 97.5])


def main():
    from ears import to16k
    files = sys.argv[1].split(","); n = int(sys.argv[2]) if len(sys.argv) > 2 else 40; which = sys.argv[3] if len(sys.argv) > 3 else "moon"; o = dict(a.split("=") for a in sys.argv[4:])
    items = json.load(open("/home/user/work/devset.json"))[:n]; asr = dict(w2v=W2V, moon=Moon, large=lambda: W2V("facebook/wav2vec2-large-960h-lv60-self"))[which](); ref = [norm(u["text"]) for u in items]
    for f in files:
        t0 = time.time(); pl = m.Plans.load(f)
        if o.get("timing", "own") == "human": ys = speak(pl, items)
        else:
            sys.path.insert(0, HERE + "/../speak"); from say import Speaker
            sp = Speaker(pl); ys = speak_controls([sp.controls(u["text"] + ".", **{k.replace("range", "range_"): float(o[k]) for k in ("pitch", "speed", "range", "level") if k in o}) for u in items])
        t1 = time.time(); xs = [to16k(y[None] / (np.abs(y).max() + 1e-6) * 0.5)[0].numpy() for y in ys]
        if "wavs" in o:
            os.makedirs(o["wavs"], exist_ok=True); [sf.write(f"{o['wavs']}/{u['id']}.wav", y / (np.abs(y).max() + 1e-6) * 0.7, v.FS) for u, y in zip(items, ys)]
        hyp = asr(xs)
        w, lo, hi = interval(ref, hyp); c = jiwer.cer(ref, hyp); name = "/".join(f.split("/")[-2:])
        print(f"{name} {which} {' '.join(sys.argv[4:])}: word error rate {w:.3f} ({lo:.3f} to {hi:.3f}), letter error rate {c:.3f} on {n} sentences ({t1 - t0:.0f} s to speak, {time.time() - t1:.0f} s to recognise)", flush=True)
        if o.get("log") != "0":
            os.makedirs(HERE + "/results", exist_ok=True); info = {k: x for k, x in json.load(open(f))["info"].items() if k in ("round", "stage", "minutes", "spoken_hours", "total_minutes", "total_spoken_hours")}
            with open(HERE + "/results/dev.jsonl", "a") as g: g.write(json.dumps(dict(time=time.strftime("%m-%d %H:%M", time.gmtime()), plans=name, judge=which, n=n, settings={k: x for k, x in o.items() if k not in ("show", "wavs", "log")}, wer=round(w, 4), low=round(lo, 4), high=round(hi, 4), cer=round(c, 4), info=info)) + "\n")
        for r, h in list(zip(ref, hyp))[:int(o.get("show", 4))]: print("  said :", r, "\n  heard:", h, flush=True)


if __name__ == "__main__":
    main()
