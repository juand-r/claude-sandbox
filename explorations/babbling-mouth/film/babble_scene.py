"""A few seconds of random babble for the page and the film, with what the listener makes of each noise.
The movements are stored 50 times a second and joined by straight lines.
usage: babble_scene.py LISTENER.pt OUT.json SEED [strings]     (the seed is chosen by me from a handful, see NOTES.md)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../learn", HERE + "/../engine", HERE + "/../listener"]
import numpy as np
import babble as b, motor as m
from motor import v
from hear import Ear

ear = Ear(sys.argv[1], noise=20); r = np.random.default_rng(int(sys.argv[3])); n = int(sys.argv[4]) if len(sys.argv) > 4 else 3; C, marks, t0 = [], [], 0.0
for _ in range(n):
    c, _, bo = b.babble(r, C=16); y = v.synth(c, seeds=np.arange(1, 17)); s = b.segment_scores(ear.logp(y), bo)[0]; C.append(c[0])
    marks += [dict(t0=round(t0 + bo[i], 3), t1=round(t0 + bo[i + 1], 3), phone=m.PHONES[int(s[i, 1:].argmax()) + 1], sure=round(float(s[i, 1:].max()), 3)) for i in range(1, len(bo) - 2)]; t0 += len(c[0]) / v.FPS
c = np.concatenate(C)[::4]; c[:, :12] = np.round(c[:, :12], 3); c[:, 12:] = np.round(c[:, 12:], 1); json.dump(dict(controls=[round(float(x), 3) for x in c.ravel()], frames=len(c), marks=marks), open(sys.argv[2], "w"), separators=(",", ":")); print(f"{t0:.1f} s:", " ".join(f"{k['phone']}{k['sure']:.2f}" for k in marks))
