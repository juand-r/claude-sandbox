"""Practice material for the singers: random words on random notes, timed and sung by the same rules as the chorale (choir.py).
The words and the tune are not those of the hymn."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../engine", HERE + "/../listener", HERE + "/../speak"]
import numpy as np
import choir, motor as m
from contexts import Material

SCALE = [0, 2, 4, 5, 7, 9, 11]                                       # practised in major scales


class Rehearsal:
    def __init__(self, part):
        self.part = part; self.anat, self.level, self.glo = choir.throat(part); notes = [t[2] for s in json.load(open(HERE + "/chorale.json"))["voices"][part] for t in s["tune"]]; self.low, self.high = min(notes) - 1, max(notes) + 1
        words, count = np.unique(Material().words, return_counts=True); words = [str(w) for w in words[count >= 3]]; D = json.load(open(HERE + "/../speak/lexicon.json")); self.onsets = {()}
        plain = lambda p: ["AX" if q == "AH0" else q.rstrip("012") for q in p.split()]
        for p in D.values():
            p = plain(p); k = next((i for i, q in enumerate(p) if q in m.VOWELS), 0); self.onsets.add(tuple(p[:k]))
        self.words = [(w, x) for w in words if w in D and (x := self.syllables(plain(D[w]))) and len(x) <= 3]; self.have = {}
        for i, (_, x) in enumerate(self.words):
            for q in {q for s in x for q in s}: self.have.setdefault(q, []).append(i)
        self.sounds = sorted(self.have)

    def syllables(self, p):
        """Cut a word before the longest cluster of consonants that can begin an English word"""
        V = [i for i, q in enumerate(p) if q in m.VOWELS]; cut = [0]
        for a, b in zip(V, V[1:]): cut.append(next(k for k in range(a + 1, b + 1) if tuple(p[k:b]) in self.onsets))
        return [p[a:b] for a, b in zip(cut, cut[1:] + [len(p)])] if V else []

    def phrase(self, r):
        """-> phones, bounds, pitch, lung pressure, extra: as inner.py wants it. Every sound of English gets its turn, the rare ones too"""
        W = [self.words[int(r.choice(self.have[str(r.choice(self.sounds))]))] for _ in range(4)]; syl = [s for _, x in W for s in x][:int(r.integers(3, 6))]; key = int(r.integers(12)); notes = [n for n in range(self.low, self.high + 1) if (n - key) % 12 in SCALE]; k = int(r.integers(len(notes))); beat, voice = 0., []
        for i, x in enumerate(syl):
            long = float(r.choice([.5, 1, 1, 1, 1, 2])); tune = []; parts = 2 if long >= 1 and r.uniform() < .25 else 1
            for j in range(parts): k = int(np.clip(k + r.choice([-3, -2, -1, -1, 0, 1, 1, 2, 3]), 0, len(notes) - 1)); tune.append([j * long / parts, long / parts, notes[k]])
            voice.append(dict(line=0, phones=x, beat=beat, beats=long, tune=tune, last=i == len(syl) - 1)); beat += long
        clock = lambda b, line: .45 + b * choir.BEAT; ph, bo, f0, lungs, folds = choir.perform(self.part, voice, clock(beat, 0) + choir.HOLD * choir.BEAT + .25, r, self.level * r.uniform(.9, 1.1), self.glo, clock=clock)
        return np.abs(ph), bo, f0, self.level, dict(lungs=lungs, folds=folds, held=ph < 0)
