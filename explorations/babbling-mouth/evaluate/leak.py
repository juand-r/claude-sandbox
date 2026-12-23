"""Is any exam sentence part of the material used for learning? Looks for shared strings of five words."""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../speak"]
import numpy as np, final
exam = [final.norm(s).split() for l in final.harvard() for s in l]; five = {tuple(s[i:i + 5]): " ".join(s) for s in exam for i in range(len(s) - 4)}
libri = [str(w) for w in np.load("/home/user/work/contexts.npz")["words"]]
lj = [w for l in open("/home/user/work/data/LJSpeech-1.1/metadata.csv", encoding="utf8") for w in final.norm(l.rstrip("\n").split("|")[2]).split()]
for name, ws in (("LibriSpeech practice text", libri), ("LJ Speech", lj)):
    hit = {five[t] for t in (tuple(ws[i:i + 5]) for i in range(len(ws) - 4)) if t in five}
    known = set(ws); new = {w for s in exam for w in s} - known; print(f"{name}: {len(ws)} words; exam sentences sharing five words in a row: {len(hit)} of {len(exam)}", sorted(hit)[:5], f"; exam words that never occur in it: {len(new)}")
