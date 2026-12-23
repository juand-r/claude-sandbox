"""Training documents and held-out tests: stories, arithmetic, code, logic.

Every generated problem has a key. A fixed hash of the key puts one problem in ten
into the test split; training never draws from it. Stories come from TinyStories
(GPT-4 version): training from the train file, tests from the separate valid file.

Each document is a string; the stream adds BOS before each one (model.BOS).
"""
import hashlib, os, re, signal
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TS = os.path.join(HERE, "data", "tinystories")
FIX = {"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'", "\u2013": "-", "\u2014": "-", "\u2026": "...",
       "\u00e9": "e", "\u00f1": "n", "\x92": "'", "\x93": '"', "\x94": '"'}


def is_test(key):
    return hashlib.sha1(repr(key).encode()).digest()[0] % 10 == 0


# ---------------------------------------------------------------- stories
def stories(which):
    """Clean ASCII stories. which: 'train' (first 80 MB of the train file) or 'test' (valid file)."""
    path = os.path.join(TS, "train_head.txt" if which == "train" else "valid.txt")
    parts = open(path, encoding="utf-8", errors="replace").read().split("<|endoftext|>")[1:-1]   # drop cut fragments
    out = []
    for p in parts:
        for a, b in FIX.items():
            p = p.replace(a, b)
        p = re.sub(r"[ \t]+", " ", p.strip())
        if p and all(31 < ord(c) < 127 or c == "\n" for c in p):
            out.append(p)
    return out


# ---------------------------------------------------------------- arithmetic
def math_problem(rng, split):
    """'37+48=85'. Returns (prompt, answer)."""
    while True:
        op = rng.choice(["+", "+", "-", "*"])
        if op == "*":
            a, b = int(rng.integers(0, 13)), int(rng.integers(0, 13))
        elif rng.random() < 0.75:
            a, b = int(rng.integers(0, 100)), int(rng.integers(0, 100))
        else:
            a, b = int(rng.integers(100, 1000)), int(rng.integers(0, 1000))
        if op == "-" and b > a:
            a, b = b, a
        if is_test(("math", op, a, b)) == (split == "test"):
            return f"{a}{op}{b}=", str(eval(f"{a}{op}{b}"))


def math_generable(op, a, b):
    """Whether math_problem can produce the sum a op b at all (in either split)."""
    if op == "*":
        return a < 13 and b < 13
    if op == "-" and b > a:
        return False
    return (a < 100 and b < 100) or (100 <= a < 1000 and b < 1000)


def math_doc(rng, split="train"):
    return "\n".join(p + s for p, s in (math_problem(rng, split) for _ in range(int(rng.integers(4, 9)))))


# ---------------------------------------------------------------- code
OPS = [("add b", "+", "b"), ("add a", "+", "a"), ("subtract b", "-", "b"), ("subtract a", "-", "a"),
       ("multiply by b", "*", "b"), ("multiply by a", "*", "a")] + \
      [(f"add {k}", "+", str(k)) for k in range(1, 10)] + [(f"subtract {k}", "-", str(k)) for k in range(1, 10)] + \
      [(f"multiply by {k}", "*", str(k)) for k in range(2, 10)]
SIMPLE = {
    "return the larger of a and b": "def f(a, b):\n    if a > b:\n        return a\n    return b",
    "return the smaller of a and b": "def f(a, b):\n    if a < b:\n        return a\n    return b",
    "return the sum of the numbers in xs": "def f(xs):\n    t = 0\n    for x in xs:\n        t += x\n    return t",
    "return the product of the numbers in xs": "def f(xs):\n    t = 1\n    for x in xs:\n        t *= x\n    return t",
    "return the largest number in xs": "def f(xs):\n    m = xs[0]\n    for x in xs:\n        if x > m:\n            m = x\n    return m",
    "return the smallest number in xs": "def f(xs):\n    m = xs[0]\n    for x in xs:\n        if x < m:\n            m = x\n    return m",
}
for k in range(1, 10):
    SIMPLE[f"count the numbers in xs greater than {k}"] = f"def f(xs):\n    c = 0\n    for x in xs:\n        if x > {k}:\n            c += 1\n    return c"
    SIMPLE[f"count the numbers in xs less than {k}"] = f"def f(xs):\n    c = 0\n    for x in xs:\n        if x < {k}:\n            c += 1\n    return c"
for k in range(2, 10):
    SIMPLE[f"return True if a is divisible by {k}"] = f"def f(a):\n    return a % {k} == 0"
    SIMPLE[f"add {k} to every number in xs"] = f"def f(xs):\n    return [x + {k} for x in xs]"
    SIMPLE[f"multiply every number in xs by {k}"] = f"def f(xs):\n    return [x * {k} for x in xs]"


def code_problem(rng, split):
    """Returns (prompt, body): prompt = comment + def line, body = the indented lines."""
    while True:
        if rng.random() < 0.6:
            start = rng.choice(["a", "b"])
            ops = [OPS[i] for i in rng.choice(len(OPS), size=int(rng.integers(1, 3)), replace=False)]
            spec = f"take {start}, " + ", then ".join(o[0] for o in ops)
            e, low = start, True                  # low: e is a sum or difference at top level
            for _, sym, arg in ops:
                if sym == "*":
                    e = f"({e}) * {arg}" if not low or ("+" in e or "-" in e) else f"{e} * {arg}"
                    low = False
                else:
                    e = f"{e} {sym} {arg}"
                    low = True
            src = f"def f(a, b):\n    return {e}"
        else:
            spec = rng.choice(sorted(SIMPLE))
            src = SIMPLE[spec]
        if is_test(("code", spec)) == (split == "test"):
            head, body = src.split("\n", 1)
            return f"# {spec}\n{head}\n", body


def code_doc(rng, split="train"):
    p, b = code_problem(rng, split)
    return p + b


def code_inputs(src, rng, n=20):
    args = re.match(r"def f\((.*)\):", src.split("\n")[1]).group(1)
    if args == "xs":
        return [(list(map(int, rng.integers(-9, 10, int(rng.integers(1, 7))))),) for _ in range(n)]
    if args == "a":
        return [(int(rng.integers(-50, 51)),) for _ in range(n)]
    return [(int(rng.integers(-20, 21)), int(rng.integers(-20, 21))) for _ in range(n)]


def run_code(src, inputs):
    """Outputs of f on each input, or None if the source does not define a working f.

    The source is model output, so it runs with no builtins and a tight size limit;
    it can only be one of the small function shapes the training set contains."""
    if len(src) > 400 or any(w in src for w in ("import", "__", "open", "exec", "eval", "while", "lambda")):
        return None
    env = {}
    old = signal.signal(signal.SIGALRM, _timeout)
    signal.setitimer(signal.ITIMER_REAL, 1.0)                  # a list that grows while looped over, etc.
    try:
        exec(compile(src, "<fly>", "exec"), {"__builtins__": {}}, env)
        f = env["f"]
        return [f(*x) for x in inputs]
    except Exception:
        return None
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


class _Timeout(Exception):
    pass


def _timeout(*_):
    raise _Timeout()


# ---------------------------------------------------------------- logic
NAMES = ["Ann", "Bob", "Cal", "Dan", "Eve", "Fay", "Gus", "Hal", "Ivy", "Jo", "Kim", "Lee", "Max", "Ned", "Ola",
         "Pam", "Ray", "Sue", "Tom", "Uma", "Vic", "Wes", "Zoe", "Amy", "Ben"]
REL = [("taller", "tallest", "shortest"), ("older", "oldest", "youngest"), ("faster", "fastest", "slowest"),
       ("heavier", "heaviest", "lightest")]
WORDS = ["zib", "mox", "lun", "tep", "gar", "fip", "wug", "dax", "blick", "nork", "pim", "sorp"]


def logic_problem(rng, split):
    """Two kinds, equally often. Returns (prompt, answer)."""
    while True:
        if rng.random() < 0.5:                   # order: chain two comparisons
            x, y, z = (str(s) for s in rng.choice(NAMES, 3, replace=False))
            r = REL[int(rng.integers(len(REL)))]
            facts = [f"{x} is {r[0]} than {y}.", f"{y} is {r[0]} than {z}."]
            rng.shuffle(facts)
            top = rng.random() < 0.5
            q, ans = (r[1], x) if top else (r[2], z)
            key = ("order", x, y, z)
            prompt = f"{facts[0]} {facts[1]} Who is {q}? "
        else:                                    # syllogism with a category that may not match
            p, c = (str(s) for s in rng.choice(WORDS, 2, replace=False))
            who = str(rng.choice(NAMES))
            q = str(rng.choice(["All", "No"]))
            same = rng.random() < 0.6
            cat = p if same else str(rng.choice([w for w in WORDS if w not in (p, c)]))
            ans = ("Yes" if q == "All" else "No") if same else "Unknown"
            key = ("syll", p, c, who)
            prompt = f"{q} {p}s are {c}. {who} is a {cat}. Is {who} {c}? "
        if is_test(key) == (split == "test"):
            return prompt, ans


def logic_doc(rng, split="train"):
    return "\n".join(p + a for p, a in (logic_problem(rng, split) for _ in range(int(rng.integers(2, 5)))))


# ---------------------------------------------------------------- the mixture
FRACTIONS = {"story": 0.5, "math": 0.2, "code": 0.15, "logic": 0.15}     # share of training characters
MAKERS = {"math": math_doc, "code": code_doc, "logic": logic_doc}
DOMAINS = list(FRACTIONS)


class Mixture:
    """Infinite stream of training documents with the character shares above."""

    def __init__(self, seed, story_list):
        self.rng = np.random.default_rng(seed)
        self.stories = story_list
        self.order = self.rng.permutation(len(story_list))
        self.pos = 0
        mean_len = {"story": np.mean([len(s) for s in story_list[:2000]])}
        for d, f in MAKERS.items():
            mean_len[d] = np.mean([len(f(np.random.default_rng(i))) for i in range(300)])
        w = np.array([FRACTIONS[d] / mean_len[d] for d in DOMAINS])
        self.p = w / w.sum()
        self.mean_len = mean_len

    def next(self):
        d = DOMAINS[self.rng.choice(len(DOMAINS), p=self.p)]
        if d == "story":
            s = self.stories[self.order[self.pos % len(self.order)]]
            self.pos += 1
            return d, s
        return d, MAKERS[d](self.rng)


def unigram(n_docs=4000, seed=0):
    """Character frequencies of the training mixture (to start the readout bias)."""
    from model import encode, V, BOS
    m = Mixture(seed, stories("train")[:3000])
    c = np.ones(V)
    for _ in range(n_docs):
        d, s = m.next()
        np.add.at(c, np.concatenate([[BOS], encode(s)]), 1)
    return c / c.sum()
