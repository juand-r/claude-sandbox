"""Small toolkit for Conway's Life: patterns as cell sets, RLE, and a dense engine.

Conventions: x grows right, y grows down (as in RLE). A pattern is a numpy
array of shape (n, 2) of live (x, y) cells, or a set of (x, y) tuples.
"""
import ctypes, os, re, subprocess
import numpy as np

_here = os.path.dirname(os.path.abspath(__file__))
_lib = ctypes.CDLL(os.path.join(_here, "lifecore.so"))
_lib.lc_new.restype = ctypes.c_void_p
_lib.lc_new.argtypes = [ctypes.c_long, ctypes.c_long]
for f in ("lc_free", "lc_words"):
    getattr(_lib, f).argtypes = [ctypes.c_void_p]
_lib.lc_words.restype = ctypes.c_long
for f in ("lc_set", "lc_get"):
    getattr(_lib, f).argtypes = [ctypes.c_void_p, np.ctypeslib.ndpointer(np.uint64, flags="C")]
_lib.lc_step.argtypes = [ctypes.c_void_p, ctypes.c_long]


class Dense:
    """A w x h rectangle with dead boundary. origin = coordinates of its corner."""

    def __init__(self, w, h, origin=(0, 0)):
        self.w, self.h, self.ox, self.oy = w, h, origin[0], origin[1]
        self.g = _lib.lc_new(w, h)
        self.words = _lib.lc_words(self.g)
        self.gen = 0

    def __del__(self):
        if getattr(self, "g", None):
            _lib.lc_free(self.g)
            self.g = None

    def set_cells(self, cells):
        c = np.asarray(cells, dtype=np.int64).reshape(-1, 2) - (self.ox, self.oy)
        if len(c) and (c.min() < 0 or (c[:, 0] >= self.w).any() or (c[:, 1] >= self.h).any()):
            raise ValueError("cells outside the rectangle")
        buf = np.zeros((self.h, self.words), dtype=np.uint64)
        np.bitwise_or.at(buf, (c[:, 1], c[:, 0] >> 6), np.uint64(1) << (c[:, 0] & 63).astype(np.uint64))
        _lib.lc_set(self.g, buf)

    def bits(self):
        buf = np.empty((self.h, self.words), dtype=np.uint64)
        _lib.lc_get(self.g, buf)
        return buf

    def array(self):
        b = self.bits()
        return np.unpackbits(b.view(np.uint8), axis=1, bitorder="little")[:, : self.w]

    def cells(self):
        y, x = np.nonzero(self.array())
        return np.stack([x + self.ox, y + self.oy], axis=1)

    def step(self, n=1):
        _lib.lc_step(self.g, n)
        self.gen += n
        return self


def parse_rle(text):
    """RLE -> array of (x, y), top-left of the pattern box at (0, 0)."""
    body = "".join(l for l in text.splitlines() if not l.startswith("#") and not l.strip().startswith("x"))
    x = y = 0
    out = []
    for n, c in re.findall(r"(\d*)([bo$!])", body):
        n = int(n) if n else 1
        if c == "b": x += n
        elif c == "o": out += [(x + i, y) for i in range(n)]; x += n
        elif c == "$": y += n; x = 0
        else: break
    return np.array(out, dtype=np.int64).reshape(-1, 2)


def parse_ascii(text, live="O"):
    rows = [l for l in text.strip("\n").splitlines()]
    return np.array([(x, y) for y, l in enumerate(rows) for x, c in enumerate(l) if c in live], dtype=np.int64).reshape(-1, 2)


def to_rle(cells, comment=()):
    c = np.asarray(sorted(map(tuple, np.asarray(cells).tolist()), key=lambda p: (p[1], p[0])), dtype=np.int64).reshape(-1, 2)
    x0, y0 = c.min(axis=0)
    w, h = c.max(axis=0) - (x0, y0) + 1
    runs = []
    def add(n, ch):
        if n > 0: runs.append(f"{n if n > 1 else ''}{ch}")
    cy, cx = 0, 0
    i = 0
    while i < len(c):
        x, y = c[i] - (x0, y0)
        if y > cy: add(y - cy, "$"); cy, cx = y, 0
        add(x - cx, "b")
        n = 1
        while i + n < len(c) and c[i + n][1] == c[i][1] and c[i + n][0] == c[i][0] + n: n += 1
        add(n, "o"); cx = x + n; i += n
    lines, cur = [], ""
    for r in runs + ["!"]:
        if len(cur) + len(r) > 70: lines.append(cur); cur = ""
        cur += r
    return "".join(f"#C {l}\n" for l in comment) + f"x = {w}, y = {h}, rule = B3/S23\n" + "\n".join(lines + [cur]) + "\n"


def show(cells, pad=1):
    c = np.asarray(cells).reshape(-1, 2)
    if not len(c): return "(empty)"
    x0, y0 = c.min(axis=0) - pad
    x1, y1 = c.max(axis=0) + pad
    s = set(map(tuple, c.tolist()))
    return f"origin ({x0},{y0})\n" + "\n".join("".join("O" if (x, y) in s else "." for x in range(x0, x1 + 1)) for y in range(y0, y1 + 1))


# the eight symmetries of the square, as 2x2 integer matrices acting on (x, y)
SYM = {
    "id": ((1, 0), (0, 1)), "r90": ((0, -1), (1, 0)), "r180": ((-1, 0), (0, -1)), "r270": ((0, 1), (-1, 0)),
    "fx": ((-1, 0), (0, 1)), "fy": ((1, 0), (0, -1)), "t": ((0, 1), (1, 0)), "at": ((0, -1), (-1, 0)),
}


def xform(cells, sym="id", dx=0, dy=0):
    m = np.array(SYM[sym])
    return np.asarray(cells).reshape(-1, 2) @ m.T + (dx, dy)


def evolve(cells, gens, pad=None):
    """Exact evolution of a finite pattern (rectangle padded so nothing reaches the edge)."""
    c = np.asarray(cells).reshape(-1, 2)
    if not len(c): return c
    pad = gens // 2 + 4 if pad is None else pad      # nothing travels faster than c/2 outward from debris fronts
    x0, y0 = c.min(axis=0) - pad
    x1, y1 = c.max(axis=0) + pad
    d = Dense(int(x1 - x0 + 1), int(y1 - y0 + 1), (int(x0), int(y0)))
    d.set_cells(c)
    return d.step(gens).cells()


def bgolly(cells, gens, tmp):
    """The same evolution by Golly's HashLife, as an independent referee.

    bgolly does not save absolute positions, so a block far to the upper left
    is added as an anchor and removed again.
    """
    a, b = os.path.join(tmp, "in.rle"), os.path.join(tmp, "out.rle")
    c = np.asarray(cells).reshape(-1, 2)
    anchor = c.min(axis=0) - (gens + 50)
    block = anchor + np.array([(0, 0), (1, 0), (0, 1), (1, 1)])
    open(a, "w").write(to_rle(np.concatenate([block, c])))
    if os.path.exists(b): os.remove(b)
    subprocess.run(["bgolly", "-q", "-q", "-a", "HashLife", "-m", str(gens), "-o", b, a], check=True, capture_output=True)
    r = parse_rle(open(b).read()) + anchor
    keep = ~((r[:, 0] <= anchor[0] + 1) & (r[:, 1] <= anchor[1] + 1))
    assert (~keep).sum() == 4
    return r[keep]
