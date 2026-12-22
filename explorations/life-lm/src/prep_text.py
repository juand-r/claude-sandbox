"""Turn TinyStories into a small-alphabet, small-vocabulary corpus of story openings.

Lower case; letters, space, '.', ','; newline marks the end of a text. For every story we keep the longest
opening run of sentences that contain no direct speech and only words from the K most frequent ones.

usage: prep_text.py K MAX_SENTENCES OUT
"""
import collections, re, sys
from multiprocessing import Pool

SRC = "data/ts_train_part.txt"
OK = re.compile(r"[a-z ,]+")
WORD = re.compile(r"[a-z]+")


def norm(s):
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = s.lower().replace("!", ".").replace("?", ".").replace(";", ",").replace(":", ",").replace("-", " ")
    return " ".join(s.split())


def count(chunk):
    c = collections.Counter()
    for x in chunk[::4]:
        c.update(WORD.findall(x.lower()))
    return c


def opening(args):
    chunk, vocab, maxs, mins = args
    out = []
    for x in chunk:
        keep = []
        for sen in norm(x[:1500]).split(". "):
            sen = sen.rstrip(".").strip(" ,")
            if not OK.fullmatch(sen) or any(w not in vocab for w in WORD.findall(sen)):
                break
            keep.append(sen)
            if len(keep) == maxs:
                break
        if len(keep) >= mins:
            out.append(". ".join(keep) + ".")
    return out


if __name__ == "__main__":
    K, maxs, dst = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    st = open(SRC, encoding="utf-8", errors="ignore").read().split("<|endoftext|>")[1:-1]
    ch = [st[i::16] for i in range(16)]
    with Pool(4) as p:
        cnt = sum(p.map(count, ch), collections.Counter())
        vocab = set(w for w, _ in cnt.most_common(K))
        res = sum(p.map(opening, [(c, vocab, maxs, 2) for c in ch]), [])
    open(dst, "w").write("\n".join(res) + "\n")
    n = sum(map(len, res))
    print(dst, "K", K, "texts", len(res), "chars", n, "mean", n // max(1, len(res)), "distinct", len(set(res)))
