"""The differentiable copy of the movement rules (learn/imagine.py) must agree with the original (learn/motor.py).
Run: python tests/test_mind.py PLANS.json"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [ROOT + "/" + d for d in ("learn", "speak", "engine", "listener")]
import numpy as np, torch
import motor as m, imagine, inner, say
from motor import v

TEXTS = ["Nobody showed me how to move my tongue.", "A joyful boy, a choice of cheese, and eight brown cows out there.", "Yes.", "The vision of the judge was measured, bold and huge."]


def test_movements(plans):
    sp = say.Speaker(plans); U = [(s := sp.score(t, 118., 1.))[:3] + (9.,) for t in TEXTS]; mind = imagine.Mind(sp.pl); b = imagine.gather(U); c, _ = mind(b); c = c.detach().numpy()
    for i, (ph, bo, f0, lev) in enumerate(U):
        w = m.controls(sp.pl, ph, bo, f0, lev)[0]; n = len(w); e = np.abs(c[i, :n - 8, :m.NA] - w[:n - 8, :m.NA]).max(); f = inner.features(w); g = np.c_[b["f0"][i, :n].numpy(), b["plu"][i, :n].numpy()]; print("  %-50s largest difference %.1e, pitch and pressure %.1e" % (TEXTS[i][:50], e, np.abs(f[:, 12:] - g).max())); assert e < 1e-3 and np.abs(f[:, 12:] - g).max() < 1e-3


def test_way_back(plans):
    """plans -> Mind -> plans changes nothing"""
    a = m.Plans.load(plans); b = imagine.Mind(a).plans(); e = max(np.abs(getattr(a, k) - getattr(b, k))[np.r_[0:len(a.T)] if k != "F" else slice(None)].max() for k in "TWDF"); print("  largest difference %.1e" % e); assert e < 1e-4


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): print(n); f(sys.argv[1]); print("  pass")
