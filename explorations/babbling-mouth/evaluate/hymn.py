"""Are the words of the hymn understood? Every part alone (four singers, no echo) and the whole choir, line by line, judged by Moonshine.
usage: hymn.py CHOIR_DIR        -> evaluate/results/choir.json (word error rates)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../engine", HERE + "/../listener", HERE + "/../speak"]
import jiwer, numpy as np, soundfile as sf
import devscore as d
from ears import to16k

D = sys.argv[1]; L = json.load(open(D + "/choir.json"))["lines"]; T = [s["t"] for s in L]; judge = d.Moon(); out = {}
want = [d.norm(s["text"].replace("heav'nly", "heavenly").replace("pow'r", "power")) for s in L]
for n in ("soprano", "alto", "tenor", "bass", "choir"):
    x, fs = sf.read(f"{D}/{n}.wav"); x = x.mean(1) if x.ndim == 2 else x; seg = [x[max(0, int((a - .35) * fs)):int((b - .15) * fs)] for a, b in zip(T, T[1:] + [len(x) / fs])]
    heard = judge([to16k((y / np.abs(y).max() * .5).astype(np.float32)[None])[0].numpy() for y in seg]); out[n] = round(float(jiwer.wer(want, [d.norm(q) for q in heard])), 3); print(n, out[n], heard)
json.dump(out, open(HERE + "/results/choir.json", "w"), indent=1)
