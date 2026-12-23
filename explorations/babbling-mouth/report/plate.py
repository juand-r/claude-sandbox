"""The postures it found, drawn as in a phonetics textbook. usage: plate.py PLANS.json OUT.png
Vowels are taken from the middle of a long vowel, consonants from the middle of the consonant between two "ah"."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../learn"]
import numpy as np
import motor as m
SHOW = [("IY", "i", "see"), ("EH", "ɛ", "bed"), ("AE", "æ", "cat"), ("AA", "ɑ", "father"), ("AO", "ɔ", "saw"), ("UW", "u", "too"), ("ER", "ɝ", "her"),
        ("B", "b", "bee"), ("D", "d", "do"), ("G", "ɡ", "go"), ("M", "m", "me"), ("N", "n", "no"), ("NG", "ŋ", "sing"), ("L", "l", "low"),
        ("F", "f", "fee"), ("TH", "θ", "thin"), ("S", "s", "so"), ("SH", "ʃ", "she"), ("HH", "h", "he"), ("W", "w", "we"), ("R", "ɹ", "red")]


def posture(pl, name):
    p, a = m.PID[name], m.PID["AA"]
    ph, bo = ([0, p, 0], [0, .1, .35, .5]) if m.ISV[p] else ([0, a, p, a, 0], [0, .1, .28, .40, .60, .75]) if name != "NG" else ([0, a, p, 0], [0, .1, .3, .48, .6])
    i = ph.index(p); c = m.controls(pl, np.array(ph), np.array(bo), 120.0)[0]; t = (bo[i] + bo[i + 1]) / 2; return [round(float(x), 4) for x in c[int(t * m.v.FPS)]]


if __name__ == "__main__":
    pl = m.Plans.load(sys.argv[1]); json.dump([dict(ipa=i, word=w, ctl=posture(pl, n), voiced=n not in ("F", "TH", "S", "SH", "HH")) for n, i, w in SHOW], open(HERE + "/plate.json", "w"))
    subprocess.run(["node", HERE + "/shoot.mjs", "/report/plate.html", os.path.abspath(sys.argv[2]), "1540", "840"], check=True); os.remove(HERE + "/plate.json")
