"""Small-field Life toolkit: run patterns, read RLE, recognise gliders, ships and common still lifes.

A pattern is a frozenset of (x, y) cells; y grows downwards (south). Coordinates are plain integers.
"""
import ctypes, os, re
import numpy as np

_lib = ctypes.CDLL(os.path.join(os.path.dirname(__file__), "liblifekit.so"))
_lib.life_run.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]


def run(cells, gens, pad=None):
    """Evolve a cell set. The field is padded so nothing can reach the border."""
    if not cells or gens == 0:
        return frozenset(cells)
    pad = gens // 2 + 4 if pad is None else pad
    a = np.fromiter((c for xy in cells for c in xy), dtype=np.int64).reshape(-1, 2)
    x0, y0 = a.min(0) - pad
    x1, y1 = a.max(0) + pad
    words = int((x1 - x0) // 64 + 1)
    rows = int(y1 - y0 + 1)
    bits = np.zeros((rows, words * 64), np.uint8)
    bits[a[:, 1] - y0, a[:, 0] - x0] = 1
    g = np.packbits(bits, axis=1, bitorder="little").view(np.uint64).copy()
    _lib.life_run(g.ctypes.data, words, rows, gens)
    b = np.unpackbits(g.view(np.uint8), axis=1, bitorder="little")
    ys, xs = np.nonzero(b)
    return frozenset(zip((xs + x0).tolist(), (ys + y0).tolist()))


def shift(cells, dx, dy):
    return frozenset((x + dx, y + dy) for x, y in cells)


def transform(cells, m):
    """m = (a, b, c, d): (x, y) -> (a x + b y, c x + d y)."""
    a, b, c, d = m
    return frozenset((a * x + b * y, c * x + d * y) for x, y in cells)


# the eight lattice symmetries
SYM = {"id": (1, 0, 0, 1), "r90": (0, -1, 1, 0), "r180": (-1, 0, 0, -1), "r270": (0, 1, -1, 0),
       "fx": (-1, 0, 0, 1), "fy": (1, 0, 0, -1), "d1": (0, 1, 1, 0), "d2": (0, -1, -1, 0)}


def parse_plain(txt):
    """'.O' diagram -> cells."""
    return frozenset((x, y) for y, l in enumerate(txt.strip("\n").split("\n")) for x, c in enumerate(l) if c in "O*")


def parse_rle(txt):
    """RLE -> cells. Dead cells are 'b' or '.', live cells 'o' or 'A' (Golly's multistate letters, which
    lifelib writes). Any other state letter raises an error."""
    body = "".join(l for l in txt.split("\n") if not l.startswith("#") and not re.match(r"\s*x\s*=", l))
    x = y = 0
    n = ""
    out = set()
    for ch in body:
        if ch.isdigit():
            n += ch
            continue
        k = int(n) if n else 1
        if ch in "bo.A$!":
            n = ""
        if ch in "b.":
            x += k
        elif ch in "oA":
            out.update((x + i, y) for i in range(k))
            x += k
        elif ch == "$":
            y += k
            x = 0
        elif ch == "!":
            break
        elif ch.isalpha():
            raise ValueError("unsupported RLE state letter %r" % ch)
    return frozenset(out)


def to_rle(cells, comment=""):
    x0 = min(x for x, _ in cells); y0 = min(y for _, y in cells)
    rows = {}
    for x, y in cells:
        rows.setdefault(y - y0, []).append(x - x0)
    w = max(x for x, _ in cells) - x0 + 1; h = max(rows) + 1
    toks = []
    last = 0
    for y in sorted(rows):
        if y > last:
            toks.append((y - last, "$")); last = y
        px = 0
        xs = sorted(rows[y]); i = 0
        while i < len(xs):
            j = i
            while j + 1 < len(xs) and xs[j + 1] == xs[j] + 1:
                j += 1
            if xs[i] > px:
                toks.append((xs[i] - px, "b"))
            toks.append((j - i + 1, "o")); px = xs[j] + 1; i = j + 1
    s = "".join((str(k) if k > 1 else "") + c for k, c in toks) + "!"
    lines = [s[i:i + 70] for i in range(0, len(s), 70)]
    head = "".join("#C %s\n" % l for l in comment.split("\n") if l)
    return head + "x = %d, y = %d, rule = B3/S23\n" % (w, h) + "\n".join(lines) + "\n"


def show(cells, box=None):
    if not cells:
        return "(empty)"
    x0, y0, x1, y1 = box or (min(x for x, _ in cells), min(y for _, y in cells), max(x for x, _ in cells), max(y for _, y in cells))
    return "\n".join("".join("O" if (x, y) in cells else "." for x in range(x0, x1 + 1)) for y in range(y0, y1 + 1))


# ---- object recognition -------------------------------------------------------------------------------------
_BASE = {
    "block": "OO\nOO", "blinker": "OOO", "beehive": ".OO.\nO..O\n.OO.", "loaf": ".OO.\nO..O\n.O.O\n..O.",
    "boat": "OO.\nO.O\n.O.", "tub": ".O.\nO.O\n.O.", "ship": "OO.\nO.O\n.OO", "pond": ".OO.\nO..O\nO..O\n.OO.",
    "barge": ".O..\nO.O.\n.O.O\n..O.", "longboat": "OO..\nO.O.\n.O.O\n..O.", "eater": "OO..\nO.O.\n..O.\n..OO",
    "mango": ".OO..\nO..O.\n.O..O\n..OO.", "toad": ".OOO\nOOO.", "aircraft": "OO..\nO..O\n..OO", "snake": "OO.O\nO.OO",
}
_SHIPS = {"G": ".O.\n..O\nOOO", "LWSS": ".O..O\nO....\nO...O\nOOOO.", "MWSS": "...O..\n.O...O\nO.....\nO....O\nOOOOO.",
          "HWSS": "...OO..\n.O....O\nO......\nO.....O\nOOOOOO."}


def _norm(c):
    x0 = min(x for x, _ in c); y0 = min(y for _, y in c)
    return frozenset((x - x0, y - y0) for x, y in c), (x0, y0)


KNOWN = {}   # normalised cells -> (name, phase info)
SHAPE = {}   # (name, dir, phase) -> cells, with the phase-0 cell set normalised to origin


def _build():
    for n, d in _BASE.items():
        p = parse_plain(d)
        for q in ([p, run(p, 1)] if n in ("blinker", "toad") else [p]):
            for m in SYM.values():
                KNOWN[_norm(transform(q, m))[0]] = (n, None, None)
    for n, d in _SHIPS.items():
        p0 = parse_plain(d)
        for m in SYM.values():
            q = _norm(transform(p0, m))[0]
            r = run(q, 4)
            dx = min(x for x, _ in r); dy = min(y for _, y in r)
            dirn = (dx, dy)
            for t in range(4):
                k = run(q, t)
                nk, off = _norm(k)
                if nk not in KNOWN:
                    KNOWN[nk] = (n, dirn, None)
            SHAPE.setdefault((n, dirn), q)


_build()


def clusters(cells, r=2):
    left = set(cells)
    out = []
    while left:
        s = left.pop()
        comp = {s}; st = [s]
        while st:
            x, y = st.pop()
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    c = (x + dx, y + dy)
                    if c in left:
                        left.remove(c); comp.add(c); st.append(c)
        out.append(frozenset(comp))
    return out


def census(cells):
    """List of (name, dir, (x0, y0), cells); unknown clusters are '?n'."""
    out = []
    for c in clusters(cells):
        n, off = _norm(c)
        k = KNOWN.get(n)
        if k is None:      # maybe two objects closer than 3 cells apart
            sub = clusters(c, 1)
            if len(sub) > 1 and all(_norm(s)[0] in KNOWN for s in sub):
                for s in sub:
                    a, o = _norm(s); out.append((KNOWN[a][0], KNOWN[a][1], o, s))
                continue
            out.append(("?%d" % len(c), None, off, c))
        else:
            out.append((k[0], k[1], off, c))
    return out


def glider(d, x=0, y=0, phase=0):
    """Glider moving in direction d=(±1,±1); phase 0 has its bounding box corner at (x, y)."""
    g = SHAPE[("G", d)]
    return shift(run(g, phase), x, y)


def ship(kind, d, x=0, y=0, phase=0):
    return shift(run(SHAPE[(kind, d)], phase), x, y)
