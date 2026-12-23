"""Development sentences: LibriSpeech dev-clean, spoken with the human reader's own timing and pitch median.
These are used to steer the work. The final test uses other sentences and another recogniser.
usage: devset.py -> /home/user/work/devset.json"""
import json, sys
sys.path.insert(0, "listener")
from ears import phone_id
meta = json.load(open("/home/user/work/feat/dev-clean.0.meta.json")); out = []
for u in meta:
    T = u["n"] / 100
    if not (2.5 < T < 6.0) or any(p in ("spn",) for _, _, p in u["phones"]): continue
    ph, bo = [], [0.0]
    for a, b, p in u["phones"]:
        i = phone_id(p)
        if i == 0 and ph and ph[-1] == 0: bo[-1] = b; continue
        ph.append(i); bo.append(b)
    if ph[0] != 0: ph.insert(0, 0); bo = [0.0] + [t + 0.1 for t in bo]
    if ph[-1] != 0: ph.append(0); bo.append(bo[-1] + 0.15)
    out.append(dict(id=u["id"], text=" ".join(w for _, _, w in u["words"] if w).lower(), phones=ph, bounds=[round(x, 3) for x in bo]))
import random; random.Random(3).shuffle(out)
json.dump(out[:200], open("/home/user/work/devset.json", "w")); print(len(out), out[0])
