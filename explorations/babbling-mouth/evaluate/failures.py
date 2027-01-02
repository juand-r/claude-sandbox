"""Which words of the exam went wrong, and do they share sounds? After the exam, for the report. Judge: Whisper medium.
For every sound: of the words that contain it, how many did the judge get wrong, beside the same number for all words. The same for the recordings of people and for eSpeak.
Also prints how the sentences end whose last sound is "k".
usage: failures.py [FOLDER OF THE EXAM]      -> evaluate/results/failures.json"""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../speak", HERE + "/../engine", HERE + "/../listener"]
import jiwer, numpy as np
import final

DIR = sys.argv[1] if len(sys.argv) > 1 else "/home/user/work/exam"; D = json.load(open(HERE + "/../speak/lexicon.json")); ref = json.load(open(DIR + "/reference.json")); sounds = lambda w: [p.rstrip("012") for p in D[w].split()] if w in D else []


def analyse(heard, least=15):
    """least: sounds that occur in fewer words are left out"""
    words, pairs, kinds = [], [], collections.Counter()
    for k in sorted(ref):
        o = jiwer.process_words(final.norm(ref[k]), final.norm(heard[k])); a, b = o.references[0], o.hypotheses[0]
        for c in o.alignments[0]:
            kinds[c.type] += max(c.ref_end_idx - c.ref_start_idx, c.hyp_end_idx - c.hyp_start_idx); words += [(w, c.type == "equal") for w in a[c.ref_start_idx:c.ref_end_idx]]
            if c.type != "equal": pairs.append((k, " ".join(a[c.ref_start_idx:c.ref_end_idx]), " ".join(b[c.hyp_start_idx:c.hyp_end_idx])))
    mean = 1 - np.mean([ok for _, ok in words]); rows = []
    for s in sorted({p for w, _ in words for p in sounds(w)}):
        q = [ok for w, ok in words if s in sounds(w)]
        if len(q) >= least: p = 1 - np.mean(q); rows.append((s, len(q), float(p), float((p - mean) / np.sqrt(mean * (1 - mean) / len(q)))))
    return dict(words=len(words), wrong=float(mean), kinds=dict(kinds), sounds=sorted(rows, key=lambda r: -r[2]), pairs=pairs)


H = {s: json.load(open(f"{DIR}/heard_{s}_medium.en.json")) for s in ("mouth", "human_8k", "espeak")}; out = {s: analyse(h) for s, h in H.items()}
for s, o in out.items():
    print(f"== {s}: {100 * o['wrong']:.1f}% of {o['words']} words wrong or missing;", o["kinds"], "\n   sound, words with it, % wrong, standard errors above the average:", *["%s %d %.1f %+.1f;" % (a, n, 100 * p, z) for a, n, p, z in o["sounds"][:6]])
print("sentences whose last sound is k:"); [print("  ", k, ref[k].split()[-1], "|", *[h[k].split()[-2:] for h in H.values()]) for k in sorted(ref) if sounds(final.norm(ref[k]).split()[-1])[-1:] == ["K"]]
json.dump(out, open(HERE + "/results/failures.json", "w"), indent=1)
