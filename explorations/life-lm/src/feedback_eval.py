"""Compare models trained with teacher forcing and with 'mixed' feedback (docs/PLAN.md item 15).

    .venv/bin/python src/feedback_eval.py data/runs/b14_n128_f64_code_R5.npz data/runs/f1_n128_f64_code_R5_mixed.npz ...

For each exported model (.npz), with the integer model of src/exact_model.py:
  tf      next-character accuracy on the validation split under teacher forcing (the report's metric);
  mixed   the same, but the character units fed back are the computed copies, except that a bit whose majority is
          wrong gets the true bit in all its copies (the input that --feedback mixed trains on);
and for the free-running continuations (300 characters after each of the 12 prompts of train_bin_export.py):
  words   share of the words (runs of letters) that occur somewhere in the corpus;
  ce      cross-entropy in bits per character under a character trigram model of the training split
          (add-one smoothing); lower means more like the corpus. The reference line gives the same two numbers
          for the first 12 x 300 characters of the validation split;
  hash    share of free-running characters that are '#', a code that is not in the table (ce skips trigrams with one);
  split   share of free-running states in which the copies of some character bit disagree;
  cycles  characters until the free-running state repeats, and the cycle lengths (x(0) and the 12 prompts).
A model with K network steps per character (src/train_bin.py --K) runs K steps per character throughout; only
every K-th state is read, compared, mixed or checked for repeats.
"""
import re, sys
import numpy as np
from exact_model import ALPHA, NB, load_split, load_model
from train_bin_export import PROMPTS, N_CONT

CORPUS = "data/open_k1000.txt"
A = len(ALPHA)


def tf_and_mixed(m, val):
    """Accuracy under teacher forcing and under mixed feedback, each one continuous stream from x(0)."""
    res = []
    for mixed in (False, True):
        x = m.x0()
        ok = 0
        for c in val:
            for _ in range(m.K):
                x = m.step(x)
            maj = m.bits_of(x)
            right = maj == m.bits[c]
            ok += right.all()
            if mixed:
                copies = x[:m.nc].reshape(m.R, NB)
                x[:m.nc] = np.where(right[None, :], copies, m.bits[c][None, :]).reshape(-1)
            else:
                x[:m.nc] = m.xbits[c]
        res.append(ok / len(val))
    return res


class Trigram:
    def __init__(self, chars):
        idx = chars[:-2] * A * A + chars[1:-1] * A + chars[2:]
        self.n3 = np.bincount(idx, minlength=A ** 3).reshape(A, A, A).astype(np.float64)
        self.n2 = self.n3.sum(2)

    def bits_per_char(self, text):
        """Mean over the trigrams of text that contain no '#' (a code outside the table)."""
        c = np.array([ALPHA.index(ch) if ch != "#" else -1 for ch in text])
        ok = (c[:-2] >= 0) & (c[1:-1] >= 0) & (c[2:] >= 0)
        a, b, d = c[:-2][ok], c[1:-1][ok], c[2:][ok]
        p = (self.n3[a, b, d] + 1) / (self.n2[a, b] + A)
        return float(-np.log2(p).mean())


def word_share(texts, vocab):
    words = [w for t in texts for w in re.findall("[a-z]+", t)]
    return sum(w in vocab for w in words) / len(words), len(words)


def free_running(m):
    texts, split, n = [], 0, 0
    for p in PROMPTS:
        x = m.prompt_state(p)
        out = []
        for _ in range(N_CONT):
            for _ in range(m.K):
                x = m.step(x)
            b = x[:m.nc].reshape(m.R, NB)
            split += (b.min(0) != b.max(0)).any()
            n += 1
            out.append(m.char_of(x))
        texts.append("".join(out))
    return texts, split / n


def cycles(m, limit=200_000):
    res = []
    for p in [""] + PROMPTS:
        x = m.prompt_state(p)
        seen, t = {}, 0
        while x.tobytes() not in seen:
            assert t < limit, "no repeated state found"
            seen[x.tobytes()] = t
            for _ in range(m.K):
                x = m.step(x)
            t += 1
        res.append((seen[x.tobytes()], t - seen[x.tobytes()]))
    return max(a for a, _ in res), sorted(set(b for _, b in res))


def main():
    train, val = load_split(CORPUS)
    vocab = set(re.findall("[a-z]+", open(CORPUS).read()))
    tri = Trigram(train)
    ref = "".join(ALPHA[c] for c in val[:len(PROMPTS) * N_CONT])
    ws, nw = word_share([ref], vocab)
    print(f"reference (validation text, {len(ref)} characters): words {ws:.3f} of {nw}, ce {tri.bits_per_char(ref):.3f}")
    for path in sys.argv[1:]:
        m = load_model(path)
        tf, mx = tf_and_mixed(m, val)
        texts, split = free_running(m)
        ws, nw = word_share(texts, vocab)
        ce = np.mean([tri.bits_per_char(t) for t in texts])
        hashes = sum(t.count("#") for t in texts) / sum(len(t) for t in texts)
        entry, lengths = cycles(m)
        print(f"{path} (K = {m.K}): tf {tf:.4f}, mixed {mx:.4f}; free running: words {ws:.3f} of {nw}, ce {ce:.3f}, "
              f"hash {hashes:.3f}, split {split:.3f}, cycle entered by step {entry}, lengths {lengths}")
        print(f"  after {PROMPTS[0]!r}: {texts[0][:100]!r}", flush=True)


if __name__ == "__main__":
    main()
