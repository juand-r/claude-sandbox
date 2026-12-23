"""Which Harvard list does each human recording contain? Found with wav2vec2 (not with the judge). -> osr/lists.json"""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../speak", HERE + "/../learn"]
import numpy as np, soundfile as sf, jiwer
import final
from devscore import W2V
H = final.harvard(); T = [" ".join(final.norm(s) for s in l) for l in H]; asr = W2V(); out = {}
for f in sorted(glob.glob(f"{final.DATA}/osr/*.wav")):
    x, fs = sf.read(f); y = final.full(x[:18 * fs], fs); h = asr([y.astype(np.float32)])[0]; w = set(h.split())
    s = [len(w & set(" ".join(t.split()[:45]).split())) / max(1, len(w)) for t in T]; k = int(np.argmax(s)); out[os.path.basename(f)] = k
    print(os.path.basename(f), "%.0f s" % (len(x) / fs), "list", k + 1, "overlap %.2f, next best %.2f" % (s[k], sorted(s)[-2]), flush=True)
json.dump(out, open(f"{final.DATA}/osr/lists.json", "w")); print(len(set(out.values())), "different lists")
