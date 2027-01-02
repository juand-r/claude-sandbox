"""Which words of the exam went wrong, and do they share sounds? After the exam, for the report.
For every sound: of the words that contain it, how many did the judge get wrong, beside the same number for all words.
usage: failures.py [RESULTS/heard_SYSTEM_MODEL.json REFERENCE.json]    default: mouth, medium.en      -> evaluate/results/failures.json"""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../speak", HERE + "/../engine", HERE + "/../listener"]
import jiwer, numpy as np
import final

D = json.load(open(HERE + "/../speak/lexicon.json")); heard, ref = (json.load(open(f)) for f in (sys.argv[1:3] or ["/home/user/work/exam/heard_mouth_medium.en.json", "/home/user/work/exam/reference.json"]))
words, pairs, kinds = [], [], collections.Counter()
for k in sorted(ref):
    o = jiwer.process_words(final.norm(ref[k]), final.norm(heard[k])); a, b = o.references[0], o.hypotheses[0]
    for c in o.alignments[0]:
        kinds[c.type] += max(c.ref_end_idx - c.ref_start_idx, c.hyp_end_idx - c.hyp_start_idx)
        words += [(w, c.type == "equal") for w in a[c.ref_start_idx:c.ref_end_idx]]
        if c.type != "equal": pairs.append((" ".join(a[c.ref_start_idx:c.ref_end_idx]), " ".join(b[c.hyp_start_idx:c.hyp_end_idx])))
all_ = 1 - np.mean([ok for _, ok in words]); rows = []
for s in sorted({p.rstrip("012") for v in D.values() for p in v.split()}):
    q = [ok for w, ok in words if w in D and s in [p.rstrip("012") for p in D[w].split()]]
    if len(q) >= 15: p = 1 - np.mean(q); rows.append((s, len(q), round(float(p), 3), round(float((p - all_) / np.sqrt(all_ * (1 - all_) / len(q))), 1)))
rows.sort(key=lambda r: -r[2]); print("words wrong or missing: %.1f%% of %d;" % (100 * all_, len(words)), dict(kinds))
print("sound, words with it, share wrong, standard errors above the average:", *rows[:10], "...", *rows[-5:], sep="\n  "); print("\n".join(f"  {a or '(nothing)'} -> {b or '(nothing)'}" for a, b in pairs))
json.dump(dict(words=len(words), wrong=float(all_), kinds=dict(kinds), sounds=rows, pairs=pairs), open(HERE + "/results/failures.json", "w"), indent=1)
