"""Which plans are better? The same development sentences in the learned rhythm, judged by the three practice listeners, compared sound by sound.
Much finer than counting wrong words, but the judges are the teachers: confirm with devscore.py, whose judge is independent.

usage: compare.py N PLANS.json [PLANS.json ...] [skip=100 body=adult | song=Alto]      N sentences after the first `skip`; the first plans are the reference
Printed: geometric mean of the probability given to the intended sound (three listeners together, then each alone); difference to the reference in log units"""
import json, os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../speak", HERE + "/../engine", HERE + "/../listener"]
import numpy as np
import devscore as d, hear, heard, motor as m
from say import Speaker


def songs(part, n):
    """n sung phrases of random words (sing/rehearse.py) -> anatomy, phrases, a function that gives the controls of a phrase"""
    import inner
    sys.path.insert(0, HERE + "/../sing"); from rehearse import Rehearsal
    R, r = Rehearsal(part), np.random.default_rng(77); return R.anat, [R.phrase(r) for _ in range(n)], lambda pl, s: inner.controls(*(x[None] for x in pl.string(s[0], s[1])), *s[:4], pl.F, s[4])[0]


def sentences(o, U):
    B = {b["id"]: b for k in ("bodies", "lab") for b in json.load(open(HERE + "/../page/settings.json"))[k]}[o.get("body", "adult")]; sp = Speaker(m.Plans())
    return m.body(B["id"])[0], [sp.score(u["text"] + ".", B["pitch"], B["speed"]) for u in U], lambda pl, s: m.controls(pl, *s[:3], B["breath"])[0]


if __name__ == "__main__":
    o = dict(a.split("=") for a in sys.argv[2:] if "=" in a); files = [a for a in sys.argv[2:] if "=" not in a]; k = int(o.get("skip", 100)); W = "/home/user/work/models/"; ears = [hear.ears(W + f) for f in ("listener_a.pt", "big.pt", "big2.pt")]; U = json.load(open("/home/user/work/devset.json"))[k:k + int(sys.argv[1])]
    anat, S, act = songs(o["song"], int(sys.argv[1])) if "song" in o else sentences(o, U); ref = None
    for f in files:
        pl = m.Plans.load(f); ys = d.speak_controls([act(pl, s) for s in S], anat); X = []
        for s, y in zip(S, ys): q = np.stack([heard.listen(e, y, s[1])[np.arange(len(s[0])), s[0]] for e in ears] ); X.append(np.log(np.r_[q.mean(0)[None], q][:, s[0] > 0] + 1e-6))
        X = np.concatenate(X, 1); ref = X[0] if ref is None else ref; g = X[0] - ref; a = np.exp(X.mean(1)); print("%.4f  (%.3f %.3f %.3f)  %+.4f +- %.4f  %s" % (*a, g.mean(), g.std() / np.sqrt(len(g)), "/".join(f.split("/")[-2:])), flush=True)
