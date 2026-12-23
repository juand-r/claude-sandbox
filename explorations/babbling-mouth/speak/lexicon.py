"""Build lexicon.json: CMUdict, but for common words the pronunciation people actually used in LibriSpeech."""
import glob, json, re, collections
D = {}
for line in open("/home/user/work/data/cmudict.dict"):
    line = line.split("#")[0].split(); w, ph = line[0], line[1:]
    if re.fullmatch(r"[a-z']+", w): D.setdefault(w, " ".join(ph))
used = collections.defaultdict(collections.Counter)
for f in glob.glob("/home/user/work/feat/train-clean-100.*.meta.json"):
    for u in json.load(open(f)):
        ph = u["phones"]; j = 0
        for a, b, w in u["words"]:
            if not w: continue
            while j < len(ph) and ph[j][0] < a - 0.005: j += 1
            k = j; seq = []
            while k < len(ph) and ph[k][1] <= b + 0.005: seq.append(ph[k][2]); k += 1
            j = k
            if seq and "spn" not in seq and "" not in seq and "sil" not in seq: used[w.lower()][" ".join(seq)] += 1
changed = 0
for w, c in used.items():
    (best, n), tot = c.most_common(1)[0], sum(c.values())
    if tot >= 20 and w in D and best != D[w] and n / tot > 0.5: D[w] = best; changed += 1
# a few very common words, set by hand to their usual unstressed form
D.update({"and": "AH0 N D", "from": "F R AH1 M", "your": "Y AO1 R", "our": "AW1 ER0", "for": "F AO1 R", "because": "B IH0 K AO1 Z", "tomorrow": "T AH0 M AA1 R OW0"})
json.dump(D, open("lexicon.json", "w"), separators=(",", ":")); print(len(D), "words;", changed, "changed to the common spoken form")
for w in "to and the a of for was can that you your our are have from were tomorrow because been".split(): print(w, "=", D[w], end="; ")
