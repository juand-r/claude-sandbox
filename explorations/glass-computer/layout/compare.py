"""Compares the transistors found in a drawing with those of the circuit, and names the drawn nets.

Both sides are lists of transistors: type, gate, source, drain, width, length. Nets are numbers.
The circuit has a name for every net. The drawing has names only at its pads, and nothing else
is needed:

1. networks(): transistors in series and side by side are taken together, because the drawing
   may have a stack in another order, and may split a wide transistor into fingers.
2. match(): a net is recognised by what is around it. Every net gets a colour, a number made of
   the colours of the nets that share a transistor with it and of the part it plays there. This is
   done a few times over, so that a colour speaks for a larger and larger surrounding. A
   colour that appears once in the drawing and once in the circuit is the same net. It gets a
   colour of its own, which helps to tell its neighbours apart, and so on from the pads inwards.
3. At last all transistors are compared one by one, by exact numbers. Two different things that have the
   same colour by chance can therefore lead to a false alarm, but never hide a difference.

check.lvs() does the same job in another way: KLayout finds the transistors, all names are written
into the drawing beforehand, and KLayout compares. Both must come to the same result.
"""
from collections import Counter, defaultdict
from typing import NamedTuple

import numpy as np
from numba import njit

FET, SERIES, PARALLEL = 0, 1, 2
ROUNDS = 4            # how far a net looks around before its colour is compared
UNKNOWN = -1


class Tree(NamedTuple):
    """A transistor, or several that sit between the same two nets."""
    op: int
    gate: int = 0          # these four are for a transistor
    width: int = 0
    length: int = 0
    at: int = 0            # its place in the list; the first one, if it has several fingers
    parts: tuple = ()      # these two for more: the parts, in a series from one end to the other
    between: tuple = ()    # and the nets between the parts of a series


# ---- 1. transistors taken together ----------------------------------------------------------

def fingers(fets):
    """Transistors that lie side by side with the same gate and length, as one with the sum of the widths.
    [(type, end, end, Tree)], the smaller end first."""
    low, high = np.minimum(fets["source"], fets["drain"]), np.maximum(fets["source"], fets["drain"])
    keys = np.stack([fets["type"], low, high, fets["gate"], fets["length"]], 1).astype(np.int64)
    keys, first, group = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    widths = np.bincount(group.ravel(), fets["width"]).astype(np.int64)
    return [(t, a, b, Tree(FET, g, w, l, at)) for (t, a, b, g, l), w, at in zip(keys.tolist(), widths.tolist(), first.tolist())]


def turned(tree):
    """The same tree, seen from its other end."""
    return tree if tree.op == FET else tree._replace(parts=tuple(turned(t) for t in tree.parts[::-1]), between=tree.between[::-1])


def networks(fets, outside):
    """[(type, end, end, Tree)]: the transistors, with everything taken together that lies between the same two nets.

    A net disappears into a series if it works no gate, is not in `outside`, and has exactly two things
    attached to it, both of one type. The smaller end comes first, and trees are seen from there."""
    beside = defaultdict(list)                       # (type, end, end) -> trees
    around = defaultdict(set)                        # net -> keys of what is attached

    def add(kind, a, b, tree):
        key = (kind, a, b) if a < b else (kind, b, a)
        beside[key].append(tree if a < b else turned(tree))
        around[a].add(key)
        around[b].add(key)

    def take(key, start):
        """Removes what is between two nets. Returns it as one tree, seen from `start`."""
        trees = beside.pop(key)
        for end in key[1:]:
            around[end].discard(key)
        tree = trees[0] if len(trees) == 1 else Tree(PARALLEL, parts=tuple(trees))
        return tree if start == key[1] else turned(tree)

    for f in fingers(fets):
        add(*f)
    fixed = outside | set(fets["gate"].tolist())
    todo = [n for n in around if n not in fixed]
    while todo:
        n = todo.pop()
        if len(around[n]) != 2:
            continue
        one, two = around[n]
        if one[0] != two[0]:
            continue
        a, b = one[1] + one[2] - n, two[1] + two[2] - n        # the other ends
        chain = [(t.parts, t.between) if t.op == SERIES else ((t,), ()) for t in (take(one, a), take(two, n))]
        add(one[0], a, b, Tree(SERIES, parts=chain[0][0] + chain[1][0], between=chain[0][1] + (n,) + chain[1][1]))
        todo += [end for end in (a, b) if end not in fixed]
    return [(*key, tree) for key, trees in beside.items() for tree in trees]


# ---- 2. colours ------------------------------------------------------------------------------

class Side(NamedTuple):
    """The networks of the drawing or of the circuit as arrays. A part comes before the whole it belongs to."""
    op: np.ndarray
    gate: np.ndarray
    whole: np.ndarray          # -1 for a tree that is not part of another
    kind: np.ndarray           # these three only for such trees
    a: np.ndarray
    b: np.ndarray

    @classmethod
    def of(cls, nets):
        rows = []

        def put(tree, kind, a, b):
            parts = [put(t, kind, a, b) for t in tree.parts]
            for p in parts:
                rows[p][2] = len(rows)
            rows.append([tree.op, tree.gate, -1, kind, a, b])
            return len(rows) - 1

        for kind, a, b, tree in nets:
            put(tree, kind, a, b)
        return cls(*np.array(rows, np.int64).reshape(-1, len(cls._fields)).T.copy())


@njit(cache=True)
def _mix(x):
    """Spreads a number over 64 bits (the last step of MurmurHash3)."""
    x = np.uint64(x)
    x ^= x >> np.uint64(33)
    x *= np.uint64(0xFF51AFD7ED558CCD)
    x ^= x >> np.uint64(33)
    x *= np.uint64(0xC4CEB9FE1A85EC53)
    return x ^ (x >> np.uint64(33))


@njit(cache=True)
def look_around(colour, op, gate, whole, kind, a, b):
    """The new colour of every net, from the old colours around it. Everything is added up, so the
    order of parts does not count."""
    n = len(op)
    value, place, new = np.zeros(n, np.uint64), np.zeros(n, np.uint64), colour.copy()
    for i in range(n):                               # from the transistors up: what is in a tree
        inside = colour[gate[i]] if op[i] == 0 else value[i]
        value[i] = _mix(inside + np.uint64(op[i] + 1))
        if whole[i] >= 0:
            value[whole[i]] += value[i]
    for i in range(n - 1, -1, -1):                   # and down again: where in the tree a transistor is
        if whole[i] >= 0:
            place[i] = _mix(place[whole[i]] + value[i])
        else:
            here = _mix(value[i] + np.uint64(kind[i] + 11))
            place[i] = here + _mix(colour[a[i]] + np.uint64(21)) + _mix(colour[b[i]] + np.uint64(21))
            new[a[i]] += _mix(here + _mix(colour[b[i]] + np.uint64(31)))
            new[b[i]] += _mix(here + _mix(colour[a[i]] + np.uint64(31)))
        if op[i] == 0:
            new[gate[i]] += _mix(place[i] + np.uint64(41))
    for i in range(len(new)):
        new[i] = _mix(new[i])
    return new


def _own(number):
    """The colour of a net that has been recognised, by its number in the circuit."""
    return np.array([_mix(n + 1) for n in number.tolist()], np.uint64)


def recognise(drawn, wanted, known, nets, used, expected):
    """The net of the circuit for every net of the drawing, or UNKNOWN.

    drawn, wanted   the two sides
    known           pairs of nets (drawn, wanted) to begin with
    nets, used      for each side: how many nets, and which ones have a transistor
    expected        {net of the circuit: drawn net}, asked only when several nets are equally good
    Returns (partner of each drawn net, how many nets were chosen among equals)."""
    partner = np.full(nets[0], UNKNOWN, np.int64)
    taken = np.zeros(nets[1], bool)
    colours = [np.zeros(n, np.uint64) for n in nets]         # own colours; 0 is not recognised yet
    choices = 0

    def found(d, w):
        partner[d], taken[w] = w, True
        colours[0][d] = colours[1][w] = _own(w)

    found(*np.array(known, np.int64).T)
    while True:
        left = [used[0][partner[used[0]] == UNKNOWN], used[1][~taken[used[1]]]]
        if not len(left[0]) or not len(left[1]):
            return partner, choices
        seen = []
        for side, own, still in zip((drawn, wanted), colours, left):
            c = own
            for _ in range(ROUNDS):
                c = np.where(own > 0, own, look_around(c, *side))
            seen.append(c[still])
        once = []
        for c, still in zip(seen, left):
            values, first, count = np.unique(c, return_index=True, return_counts=True)
            once.append((values[count == 1], still[first[count == 1]]))
        _, i, j = np.intersect1d(once[0][0], once[1][0], assume_unique=True, return_indices=True)
        if len(i):
            found(once[0][1][i], once[1][1][j])
            continue
        # Nothing new. If the rest looks the same on both sides, it contains things that can be exchanged
        # with each other. Then any of them will do, best the one that is where it should be.
        if len(seen[0]) != len(seen[1]) or (np.sort(seen[0]) != np.sort(seen[1])).any():
            return partner, choices
        values, count = np.unique(seen[0], return_counts=True)
        equal = [still[c == values[count.argmin()]] for c, still in zip(seen, left)]
        w = equal[1][0]
        d = expected.get(int(w))
        found(np.array([d]) if d in equal[0] else equal[0][:1], np.array([w]))
        choices += 1


# ---- 3. the exact comparison ---------------------------------------------------------------------

def plain(tree, number=None):
    """A tree as nested tuples that can be compared: with the numbers of the circuit, without the order in a stack."""
    if tree.op == FET:
        return FET, tree.gate if number is None else number[tree.gate], tree.width, tree.length
    return tree.op, tuple(sorted(plain(t, number) for t in tree.parts))


def inner(drawn, wanted, number):
    """Pairs of nets inside two stacks that are equal: the k-th from the same end belong together."""
    if drawn.op == SERIES:
        yield from zip(drawn.between, wanted.between)
    left = list(wanted.parts)
    for part in drawn.parts:
        if part.op != FET:
            other = next(t for t in left if plain(t) == plain(part, number))
            left.remove(other)
            yield from inner(part, other, number)


def leaves(tree):
    return [tree] if tree.op == FET else [t for part in tree.parts for t in leaves(part)]


class Match(NamedTuple):
    names: list                  # of every drawn net; "" if it was not recognised or has no transistor
    differences: list            # in words. Empty if the drawing is the circuit
    summary: str


def match(drawn, wanted, names, pads, boxes, places=None):
    """Compares the drawn transistors with the wanted ones.

    drawn, wanted   dicts of arrays: type, gate, source, drain, width, length
    names           of the nets of the circuit
    pads            {name: number of the drawn net}: gnd, vdd and all nets that lead out of the chip
    boxes           gate area of each drawn transistor, for messages
    places          {name: number of the drawn net where this one should be}. It decides only between nets
                    that could be exchanged without changing the circuit"""
    number = {n: i for i, n in enumerate(names)}
    known = [(net, number[name]) for name, net in pads.items()]
    sides, nets, used = [], [], []
    for fets, outside in ((drawn, {d for d, _ in known}), (wanted, {w for _, w in known})):
        reduced = networks(fets, outside)
        sides.append(reduced)
        ends = np.concatenate([fets[k] for k in ("gate", "source", "drain")])
        nets.append(int(ends.max()) + 1)
        used.append(np.unique([n for _, a, b, t in reduced for n in (a, b, *(leaf.gate for leaf in leaves(t)))]))
    if len({d for d, _ in known}) != len(known):
        return Match([], [f"pads are connected with each other: {pads}"], "")
    expected = {number[name]: net for name, net in (places or {}).items()}
    partner, choices = recognise(Side.of(sides[0]), Side.of(sides[1]), known, nets, used, expected)

    # Nets that were not recognised get numbers that the circuit does not have.
    strange = partner == UNKNOWN
    to = np.where(strange, -2 - np.arange(len(partner)), partner).tolist()

    def text(net):
        return names[net] if net >= 0 else f"net {-2 - net}"

    def words(kind, a, b, tree, place=""):
        gates = ", ".join(f"{text(g)} {w}/{l}" for _, g, w, l in tree)
        return f"{'np'[kind]} from {text(a)} to {text(b)}, gate {gates}{place}"

    def key(network, numbers):
        kind, a, b, tree = network
        a, b = (numbers[a], numbers[b]) if numbers else (a, b)
        return kind, min(a, b), max(a, b), plain(tree, numbers)

    there = defaultdict(list)
    for network in sides[1]:
        there[key(network, None)].append(network)
    differences, reordered = [], 0
    for network in sides[0]:
        k = key(network, to)
        if not there[k]:
            fets = [(FET, to[t.gate], t.width, t.length) for t in leaves(network[3])]
            differences.append("only drawn: " + words(*k[:3], fets, f", at {boxes[leaves(network[3])[0].at].tolist()}"))
            continue
        other = there[k].pop()
        tree = network[3] if to[network[1]] == other[1] else turned(network[3])
        for d, w in inner(tree, other[3], to):
            assert partner[d] == UNKNOWN, "a net inside a stack was used twice"
            partner[d] = w
        reordered += [to[t.gate] for t in leaves(tree)] != [t.gate for t in leaves(other[3])]
    for k, networks_left in there.items():
        for network in networks_left:
            differences.append("only in the circuit: " + words(*k[:3], [(FET, t.gate, t.width, t.length) for t in leaves(network[3])]))

    found = ["" if p == UNKNOWN else names[p] for p in partner.tolist()]
    if not differences:
        touched = np.unique(np.concatenate([drawn[k] for k in ("gate", "source", "drain")]))
        assert all(found[n] for n in touched.tolist()), "a net has no name although all transistors agree"
        assert max(Counter(filter(None, found)).values()) == 1, "two drawn nets have the same name"
    stacks = sum(t.op != FET for *_, t in sides[0])
    summary = (f"{len(drawn['type'])} drawn gate areas and {len(wanted['type'])} transistors of the circuit; "
               f"{len(sides[0])} and {len(sides[1])} after fingers and stacks are taken together ({stacks} stacks, {reordered} of them in another order); "
               f"{len(partner) - int(strange.sum())} nets recognised from {len(known)} pads, {choices} chosen among equals; {len(differences)} differences")
    return Match(found, differences, summary)
