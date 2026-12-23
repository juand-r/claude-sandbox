"""Practice material: short strings of phonemes with the timing of real people (LibriSpeech alignments, no audio)."""
import glob, json, os
import numpy as np
import motor as m
from ears import phone_id, PHONES, PID

CACHE = "/home/user/work/contexts.npz"


def build(feat_dir="/home/user/work/feat", limit=9000):
    """Flat arrays of phones and durations over many utterances; -1 marks utterance borders or unknown sounds."""
    ph, du, st = [], [], []
    n = 0
    for f in sorted(glob.glob(f"{feat_dir}/train-clean-100.*.meta.json")):
        for u in json.load(open(f))[::3]:
            ph.append(-1); du.append(0); st.append(0)
            for a, b, p in u["phones"]:
                ph.append(phone_id(p)); du.append(b - a); st.append(int(p[-1]) if p[-1:].isdigit() else 0)
            n += 1
            if n >= limit:
                break
    np.savez(CACHE, ph=np.array(ph, np.int8), du=np.array(du, np.float32), st=np.array(st, np.int8))


class Material:
    def __init__(self):
        d = np.load(CACHE); self.ph, self.du = d["ph"].astype(int), d["du"]
        self.where = {p: np.where(self.ph == p)[0] for p in range(len(PHONES))}
        self.typical = np.array([np.median(self.du[self.where[p]]) if len(self.where[p]) else 0.1 for p in range(len(PHONES))])

    def simple(self, r, p):
        """One or two steps from isolation: vowel alone, or consonant beside a vowel."""
        V = [PID[x] for x in ("AA", "IY", "UW", "EH", "AE", "AH", "OW", "IH")]
        d = lambda q, k=1.3: float(np.clip(self.typical[q] * k * np.exp(r.normal(0, 0.15)), 0.06, 0.28))
        if PHONES[p] in m.VOWELS:
            seq = [p] if r.uniform() < 0.5 else [PID[r.choice(["HH", "D", "B", "M", "S"])], p]
        else:
            a, b = r.choice(V), r.choice(V); k = r.uniform()
            seq = [a, p, b] if k < 0.5 else ([p, b] if k < 0.8 else [a, p])
        return self._wrap(seq, [d(q) for q in seq])

    def real(self, r, p, span=2, longest=0.95):
        """A window of real speech around an occurrence of p."""
        while True:
            i = int(r.choice(self.where[p])); a, b = i - int(r.integers(1, span + 1)), i + int(r.integers(1, span + 1))
            a = max(a, 0); b = min(b, len(self.ph) - 1)
            w = self.ph[a:b + 1]; d = self.du[a:b + 1]
            if (w < 0).any() or d.sum() > longest or d[i - a] < 0.03:
                continue
            if (w[1:-1] == 0).any():
                continue
            seq, dur = list(w), [float(np.clip(x, 0.03, 0.30)) for x in d]
            if seq[0] == 0: seq, dur = seq[1:], dur[1:]
            if seq[-1] == 0: seq, dur = seq[:-1], dur[:-1]
            return self._wrap(seq, dur)

    @staticmethod
    def _wrap(seq, dur):
        dur = np.concatenate([[0.09], dur, [0.10]])
        return np.array([0] + list(seq) + [0]), np.concatenate([[0], np.cumsum(dur)])


if __name__ == "__main__":
    build(); M = Material(); print(len(M.ph), {PHONES[p]: len(w) for p, w in M.where.items()})
