"""Practice material: strings of phonemes with the timing of real people (LibriSpeech alignments; text and times, no sound)."""
import glob, json, sys
import numpy as np
import motor as m
from ears import phone_id, PHONES, PID

CACHE = "/home/user/work/contexts.npz"


def build(feat_dir="/home/user/work/feat", limit=9000):
    """Flat arrays over many utterances. ph -1 marks utterance borders and unknown sounds; w is the number of the word."""
    ph, du, wd, words = [], [], [], []
    n = 0
    for f in sorted(glob.glob(f"{feat_dir}/train-clean-100.*.meta.json")):
        for u in json.load(open(f))[::3]:
            ph.append(-1); du.append(0); wd.append(-1); W = [x for x in u["words"] if x[2]]; j = 0
            for a, b, p in u["phones"]:
                while j < len(W) and W[j][1] <= a + 0.004: j += 1
                inside = j < len(W) and W[j][0] <= a + 0.004
                ph.append(phone_id(p)); du.append(b - a); wd.append(len(words) + j if inside else -1)
            words += [x[2].lower() for x in W]; n += 1
            if n >= limit: break
    np.savez(CACHE, ph=np.array(ph, np.int8), du=np.array(du, np.float32), wd=np.array(wd, np.int32), words=np.array(words))


class Material:
    def __init__(self):
        d = np.load(CACHE); self.ph, self.du, self.wd, self.words = d["ph"].astype(int), d["du"], d["wd"], d["words"]
        ix = np.where(self.ph >= 0, m.plan_index(np.maximum(self.ph, 0)), -1)
        self.exact = {q: np.where(ix == q)[0] for q in range(2 * m.P)}
        self.where = {p: np.where(self.ph == p)[0] for p in range(m.P)}
        self.typical = np.array([np.median(self.du[self.where[p]]) if len(self.where[p]) else 0.1 for p in range(m.P)])

    def simple(self, r, q, both=True):
        """One or two steps from isolation: vowel alone, or consonant beside a vowel."""
        V = [PID[x] for x in ("AA", "IY", "UW", "EH", "AE", "AH", "OW", "IH")]; p = q % m.P
        d = lambda x, k=1.3: float(np.clip(self.typical[x] * k * np.exp(r.normal(0, 0.15)), 0.06, 0.28))
        if m.ISV[p]:
            seq = [p] if r.uniform() < 0.5 else [PID[r.choice(["HH", "D", "B", "M", "S"])], p]
        else:
            a, b = r.choice(V), r.choice(V); k = r.uniform() * (0.8 if not both and q < m.P else 1) if both or q < m.P else 1
            seq = [a, p, b] if k < 0.5 else ([p, b] if k < 0.8 else [a, p])
        return self._wrap(seq, [d(x) for x in seq])

    def real(self, r, q, both=True, span=2, longest=0.95):
        """A window of real speech around an occurrence of the phoneme."""
        spots = self.where[q % m.P] if both else self.exact[q]
        while True:
            i = int(r.choice(spots)); a, b = i - int(r.integers(1, span + 1)), i + int(r.integers(1, span + 1))
            a = max(a, 0); b = min(b, len(self.ph) - 1)
            w = self.ph[a:b + 1]; d = self.du[a:b + 1]
            if (w < 0).any() or d.sum() > longest or d[i - a] < 0.03: continue
            if (w[1:-1] == 0).any(): continue
            if not both and b == i and self.ph[min(i + 1, len(self.ph) - 1)] > 0 and m.ISV[self.ph[min(i + 1, len(self.ph) - 1)]]: continue   # the cut would change which plan is used
            seq, dur = list(w), [float(np.clip(x, 0.03, 0.30)) for x in d]
            if seq[0] == 0: seq, dur = seq[1:], dur[1:]
            if seq[-1] == 0: seq, dur = seq[:-1], dur[:-1]
            return self._wrap(seq, dur)

    def phrase(self, r, q, both=True, longest=1.5):
        """One to three whole words around an occurrence -> phones, bounds, text"""
        spots = self.where[q % m.P] if both else self.exact[q]
        while True:
            i = int(r.choice(spots)); k = self.wd[i]
            if k < 0: continue
            lo, hi = k - int(r.integers(0, 2)), k + int(r.integers(0, 2)); a = b = i
            while a > 0 and self.wd[a - 1] >= lo and self.ph[a - 1] > 0: a -= 1
            while b < len(self.ph) - 1 and lo <= self.wd[b + 1] <= hi and self.ph[b + 1] > 0: b += 1
            if self.du[a:b + 1].sum() > longest or b - a < 1: continue
            ph, bo = self._wrap(list(self.ph[a:b + 1]), [float(np.clip(x, 0.03, 0.30)) for x in self.du[a:b + 1]])
            return ph, bo, " ".join(self.words[j] for j in range(self.wd[a], self.wd[b] + 1))

    @staticmethod
    def _wrap(seq, dur):
        dur = np.concatenate([[0.09], dur, [0.10]])
        return np.array([0] + list(seq) + [0]), np.concatenate([[0], np.cumsum(dur)])


if __name__ == "__main__":
    build(); M = Material(); r = np.random.default_rng(0); print(len(M.ph), "phones,", len(M.words), "words", {m.name(q): len(w) for q, w in M.exact.items() if len(w)})
    for q in (PID["T"], PID["T"] + m.P, PID["AY"]):
        for _ in range(3): ph, bo, tx = M.phrase(r, q, both=False); print(m.name(q), tx, "|", " ".join(m.name(x) for x in m.plan_index(ph)), "%.2f s" % bo[-1])
        for _ in range(2): ph, bo = M.real(r, q, both=False); print("  window", " ".join(m.name(x) for x in m.plan_index(ph)))
