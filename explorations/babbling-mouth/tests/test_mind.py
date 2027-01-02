"""The differentiable copy of the movement rules (learn/imagine.py) must agree with the original (learn/motor.py).
Run: python tests/test_mind.py PLANS.json"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [ROOT + "/" + d for d in ("learn", "speak", "engine", "listener")]
import numpy as np, torch
import motor as m, imagine, inner, say
from motor import v

TEXTS = ["Nobody showed me how to move my tongue.", "A joyful boy, a choice of cheese, and eight brown cows out there.", "Yes.", "The vision of the judge was measured, bold and huge."]


def test_movements(plans):
    sp = say.Speaker(plans); U = [(s := sp.score(t, 118., 1.))[:3] + (9., None) for t in TEXTS]; mind = imagine.Mind(sp.pl); b = imagine.gather(U); c, _ = mind(b); c = c.detach().numpy()
    for i, (ph, bo, f0, lev, _) in enumerate(U):
        w = m.controls(sp.pl, ph, bo, f0, lev)[0]; n = len(w); e = np.abs(c[i, :n - 8, :m.NA] - w[:n - 8, :m.NA]).max(); f = inner.features(w); g = np.c_[b["f0"][i, :n].numpy(), b["plu"][i, :n].numpy()]; print("  %-50s largest difference %.1e, pitch and pressure %.1e" % (TEXTS[i][:50], e, np.abs(f[:, 12:] - g).max())); assert e < 1e-3 and np.abs(f[:, 12:] - g).max() < 1e-3


def test_song(plans):
    """The same for sung phrases: held diphthongs, the breath of a line, folds more open"""
    sys.path.insert(0, ROOT + "/sing"); from rehearse import Rehearsal
    R, r, pl = Rehearsal("Alto"), np.random.default_rng(3), m.Plans.load(plans); U = [R.phrase(r) for _ in range(6)]; b = imagine.gather(U); c, _ = imagine.Mind(pl)(b); c = c.detach().numpy()
    for i, (ph, bo, f0, lev, extra) in enumerate(U):
        T, W, D = (x[None] for x in pl.string(ph, bo)); w = inner.controls(T, W, D, ph, bo, f0, lev, pl.F, extra)[0]; n = len(w); e = np.abs(c[i, :n - 8, :m.NA] - w[:n - 8, :m.NA]).max(); f = inner.features(w); g = np.c_[b["f0"][i, :n].numpy(), b["plu"][i, :n].numpy()]
        print("  %-60s %.1f s, %3.0f to %3.0f Hz, largest difference %.1e" % (" ".join(m.PHONES[q] for q in ph)[:60], bo[-1], f0.min(), f0.max(), e)); assert e < 1e-3 and np.abs(f[:, 12:] - g).max() < 1e-3


def test_way_back(plans):
    """plans -> Mind -> plans changes nothing"""
    a = m.Plans.load(plans); b = imagine.Mind(a).plans(); e = max(np.abs(getattr(a, k) - getattr(b, k))[np.r_[0:len(a.T)] if k != "F" else slice(None)].max() for k in "TWDF"); print("  largest difference %.1e" % e); assert e < 1e-4


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): print(n); f(sys.argv[1]); print("  pass")
