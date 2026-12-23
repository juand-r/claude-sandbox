"""The human recordings: which Harvard list does each one contain, and where does each sentence begin and end?
Both are found with wav2vec2, not with the judge. -> osr/lists.json, osr/cuts.json
usage: osr_lists.py lists | cuts"""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../speak", HERE + "/../learn"]
import numpy as np, soundfile as sf, jiwer
import final
from devscore import W2V
DAMAGED = ["OSR_us_000_0058_8k.wav"]                    # not a sound file on the server either (checked twice)
H = final.harvard(); T = [[final.norm(s) for s in l] for l in H]


def lists():
    asr = W2V(); out = {}; J = [" ".join(t) for t in T]
    for f in sorted(glob.glob(f"{final.DATA}/osr/*.wav")):
        if os.path.basename(f) in DAMAGED: continue
        x, fs = sf.read(f); y = final.full(x[:18 * fs], fs); h = asr([y.astype(np.float32)])[0]; w = set(h.split())
        s = [len(w & set(" ".join(t.split()[:45]).split())) / max(1, len(w)) for t in J]; k = int(np.argmax(s)); out[os.path.basename(f)] = k
        print(os.path.basename(f), "%.0f s" % (len(x) / fs), "list", k + 1, "overlap %.2f, next best %.2f" % (s[k], sorted(s)[-2]), flush=True)
    json.dump(out, open(f"{final.DATA}/osr/lists.json", "w")); print(len(set(out.values())), "different lists")


def cuts():
    """Line the ten known sentences up with the recording and cut half way between the last sound of one and the first of the next."""
    import torch, torchaudio
    asr = W2V(); abc = asr.p.tokenizer.get_vocab(); out = {}
    for f, k in final.recorded().items():
        x, fs = sf.read(f"{final.DATA}/osr/{f}"); y = final.full(x, fs); y = (y - y.mean()) / y.std(); ids, own = [], []
        for i, t in enumerate(T[k]):
            for c in t.upper().replace(" ", "|") + "|": ids.append(abc[c]); own.append(i)
        with torch.no_grad(), torch.autocast("cpu", dtype=torch.bfloat16): z = asr.n(torch.tensor(y[None], dtype=torch.float32)).logits
        lp = torch.log_softmax(z.float(), 2)
        path, sc = torchaudio.functional.forced_align(lp, torch.tensor([ids]), blank=0); spans = torchaudio.functional.merge_tokens(path[0], sc[0], blank=0); step = len(y) / lp.shape[1] / 16000
        first = [min(z.start for z, o, c in zip(spans, own, ids) if o == i and c != abc["|"]) * step for i in range(10)]; last = [max(z.end for z, o, c in zip(spans, own, ids) if o == i and c != abc["|"]) * step for i in range(10)]
        e = [max(0, first[0] - .3)] + [(last[i] + first[i + 1]) / 2 for i in range(9)] + [min(len(x) / fs, last[9] + .4)]; out[f] = [round(q, 3) for q in e]
        print(f, k + 1, "pauses", " ".join("%.2f" % (first[i + 1] - last[i]) for i in range(9)), "confidence %.2f" % float(sc.exp().mean()), flush=True)
    json.dump(out, open(f"{final.DATA}/osr/cuts.json", "w"))


if __name__ == "__main__":
    dict(lists=lists, cuts=cuts)[sys.argv[1]]()
