"""Text -> sound, with nothing but the learned plans, the rhythm model and the physics.

usage: say.py PLANS.json OUT.wav "Some text" [pitch Hz] [speed]"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../engine", HERE + "/../listener"]
import numpy as np
import motor as m
from motor import v
import text as tx
import prosody
from letters import Guess

LEAD, TAIL = 0.10, 0.25                       # silence before and after, seconds
PAUSE = {",": 0.17, ".": 0.42, "?": 0.42, "!": 0.42}
SPREAD = (1.12, 1.35)                         # a network trained on averages is too timid: widen durations and pitch
SHORTEST = 0.035
ADULT = next(b for b in json.load(open(HERE + "/../page/settings.json"))["bodies"] if b["id"] == "adult")      # the voice is defined once, for the page, the tests and the exam


class Speaker:
    def __init__(self, plans, rhythm=f"{HERE}/rhythm.json"):
        self.pl = plans if isinstance(plans, m.Plans) else m.Plans.load(plans)
        self.lex = tx.Lexicon(guess=Guess()); self.net = prosody.Net(rhythm); self.mean = self.net.info["mean_logdur"]

    def score(self, text, pitch=ADULT["pitch"], speed=ADULT["speed"], range_=1.0):
        """-> phones, bounds (s), pitch per frame (Hz), words, index of the word each phone belongs to"""
        words = [w for w in tx.transcribe(text, self.lex) if w["phones"]]
        if not words: raise ValueError("nothing to say")
        rows = prosody.flatten([(w["word"], w["phones"], w["brk"], w["func"]) for w in words]); y = self.net(prosody.features(rows))
        d = np.exp(self.mean + SPREAD[0] * (y[:, 0] - self.mean)) / speed; d = np.maximum(d, SHORTEST)
        phones, dur, where, pts = [0], [LEAD], [-1], []
        t = LEAD
        for i, r in enumerate(rows):
            for q in range(3): pts.append((t + d[i] * (2 * q + 1) / 6, y[i, 1 + q]))
            phones.append(r["p"]); dur.append(d[i]); where.append(r["word"]); t += d[i]
            if r["last"]:
                b = words[r["word"]]["brk"]
                if b and i < len(rows) - 1: phones.append(0); dur.append(PAUSE[b] / speed); where.append(-1); t += dur[-1]
        phones.append(0); dur.append(TAIL); where.append(-1); bounds = np.concatenate([[0], np.cumsum(dur)])
        frames = int(np.ceil(bounds[-1] * v.FPS)); tt = (np.arange(frames) + .5) / v.FPS
        f0 = np.interp(tt, [p[0] for p in pts], [p[1] for p in pts]); f0 = m.smooth(m.smooth(m.smooth(f0, 0), 0), 0)
        return np.array(phones), bounds, pitch * np.exp(SPREAD[1] * range_ * f0), words, np.array(where)

    def controls(self, text, pitch=ADULT["pitch"], speed=ADULT["speed"], range_=1.0, level=ADULT["breath"]):
        ph, bo, f0, words, where = self.score(text, pitch, speed, range_)
        return m.controls(self.pl, ph, bo, f0, level)[0]


def main():
    import soundfile as sf
    s = Speaker(sys.argv[1]); c = s.controls(sys.argv[3], *(float(x) for x in sys.argv[4:6])); y = v.synth(c)
    sf.write(sys.argv[2], y / np.abs(y).max() * 0.7, v.FS); print("%.2f s" % (len(y) / v.FS))


if __name__ == "__main__":
    main()
