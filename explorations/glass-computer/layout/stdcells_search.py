"""Finds the plans of the standard cells (stdcells_plans.py).

    python layout/stdcells_search.py NAND2 AOI22      prints the best plan of each cell

Drawing a cell means answering two questions, and both are answered by search.

1. In which order do the gates stand? Neighbouring transistors share a source or
   drain when it is the same node. orders() lists every order with a given number of
   gaps, for both rows at once, because each gate runs through both. A cell gets the
   smallest number of gaps with which its wires fit.

2. How do the wires run? The wires are in metal 1 on a grid of 4 across and 8 up;
   the poly of a gate joins its two transistors and may have a contact on any track.
   Model writes this as a logic formula, and the SAT solver cadical looks for wires
   whose cost stays below a bound. The bound is lowered until there is no solution:
   then the last one found is the best there is for this order.

   Two nodes may not touch, every node must hang together, and every pin must have
   its landing points for the router in a column that no other pin of the cell uses.

If metal 1 is not enough, `straps` allows vertical wires in metal 2. The solver then
says how few are needed.

Everything is counted in lambda in the plans. In here a place is (k, r): column
x = 4 k, so k is odd over sources and drains and even over gates, and row HEIGHTS[r].
"""
import argparse
import itertools
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "hw")]
from cells import CELLS, GND, VDD, WN, WP, _dual, _network          # noqa: E402
from stdcells_plans import Plan                                      # noqa: E402

GAP = "-"                                      # in place of a gate: no transistor here
HEIGHTS = (10, 20, 28, 36, 44, 52, 62, 70)     # contacts of the n row, five tracks, contacts of the p row
ROWS = range(len(HEIGHTS))
N_ROW, TRACKS, P_ROWS = 0, range(1, 6), (6, 7)
MIDDLE = 3                                     # the track in the middle

# What a wiring costs. Short and straight wires first, then few contacts.
COST = {"metal": 2,            # a place on the grid, and a step up to the next track
        "over gate": 3,        # a step up on top of a gate, which it would hide
        "bend": 4,
        "poly contact": 6,     # poly conducts badly, and a contact costs room
        "bar": 4,              # poly between two gates of one node
        "single": 4,           # a drain of the p row with one contact instead of two
        "single vdd": 1,
        "off centre": 1}       # per track between the middle and a contact or pin


# ---- 1. orders of the gates -------------------------------------------------------

def _series_orders(e):
    """An expression in all forms that differ only in the order of transistors in series."""
    if isinstance(e, str):
        return [e]
    op, *args = e
    out = []
    for parts in itertools.product(*[_series_orders(a) for a in args]):
        out += [(op, *p) for p in (itertools.permutations(parts) if op == "and" else [parts])]
    return out


def _rows(cell):
    """For each row: all lists of transistors (gate, node, node) that the cell may be built of."""
    out = {}
    for kind, rail, width in (("n", GND, WN), ("p", VDD, WP)):
        stages = []
        for output, e in cell.stages:
            copies, forms = cell.fingers.get(output, 1), {}
            for form in _series_orders(e if kind == "n" else _dual(e)):
                fets = []
                for c in range(copies):                 # inner nodes are named as in cells.stage_fets
                    count, tag = itertools.count(1), f"{output}.{kind}" + (f"{c}_" if copies > 1 else "")
                    _network(form, output, rail, kind, width, lambda: f"{tag}{next(count)}", fets)
                forms.setdefault(tuple(sorted((f.g, *sorted((f.s, f.d))) for f in fets)), [(f.g, f.s, f.d) for f in fets])
            stages.append(list(forms.values()))
        out[kind] = [sum(choice, []) for choice in itertools.product(*stages)]
    return out


def _gaps_needed(fets, used, at):
    """Least number of gaps in the rest of a row, seen as a graph whose edges are the unused
    transistors: it must be covered by trails, and one of them may start at the node `at`."""
    parent, degree = {}, defaultdict(int)

    def find(a):
        while parent[a] != a:
            a = parent[a]
        return a

    for u, (_, a, b) in zip(used, fets):
        if not u:
            for v in (a, b):
                degree[v] += 1
                parent.setdefault(v, v)
            parent[find(a)] = find(b)
    odd = defaultdict(int)
    for v in parent:
        odd[find(v)] += degree[v] % 2
    trails = sum(max(1, n // 2) for n in odd.values())
    starts_here = at is None or (at in parent and (degree[at] % 2 or odd[find(at)] == 0))
    return trails - 1 if trails and starts_here else trails


def orders(cell, gaps):
    """All orders with exactly `gaps` gaps, as lists of columns (gate, n left, n right, p left, p right).

    A gap may also stand where the nodes would fit without it: it gives room for wires.
    Of an order and its mirror image only one is listed.
    """
    rows, found = _rows(cell), {}
    for n_fets, p_fets in itertools.product(rows["n"], rows["p"]):
        size = len(n_fets)
        used, columns, known = {"n": [False] * size, "p": [False] * size}, [], {}

        def possible(kind, fets, at, gaps):
            key = kind, at, tuple(used[kind])
            if key not in known:
                known[key] = _gaps_needed(fets, used[kind], at)
            return known[key] <= gaps

        def extend(n_at, p_at, left, gaps):
            if not left:
                order = tuple(columns)
                if not gaps and tuple((g, b, a, d, c) for g, a, b, c, d in reversed(order)) not in found:
                    found[order] = True
                return
            tried = set()
            for i, j in itertools.product(range(size), repeat=2):
                if used["n"][i] or used["p"][j] or n_fets[i][0] != p_fets[j][0]:
                    continue
                for (a, b), (c, d) in itertools.product((n_fets[i][1:], n_fets[i][:0:-1]), (p_fets[j][1:], p_fets[j][:0:-1])):
                    column = n_fets[i][0], a, b, c, d
                    if column in tried:
                        continue
                    tried.add(column)
                    used["n"][i] = used["p"][j] = True
                    fits = not columns or (a == n_at and c == p_at)
                    for gap in [0] * fits + [1] * (gaps > 0 and bool(columns)):
                        if possible("n", n_fets, b, gaps - gap) and possible("p", p_fets, d, gaps - gap):
                            columns.extend([(GAP, n_at, a, p_at, c), column] if gap else [column])
                            extend(b, d, left - 1, gaps - gap)
                            del columns[-1 - gap:]
                    used["n"][i] = used["p"][j] = False

        extend(None, None, size, gaps)
    return list(found)


def pattern(order, pins):
    """The same for two orders that differ only in the names of nodes, or by a mirror image."""
    def rename(order):
        names = {GND: GND, VDD: VDD, GAP: GAP}
        return tuple(tuple(names.setdefault(n, f"{n in pins} {len(names)}") for n in (a, c, g, b, d)) for g, a, b, c, d in order)
    return min(rename(order), rename([(g, b, a, d, c) for g, a, b, c, d in reversed(order)]))


def spread(order):
    """Sum over the nodes of the distance between their outermost places: a quick guess of the wire length."""
    ends = defaultdict(list)
    for i, (g, a, b, c, d) in enumerate(order, 1):
        ends[g].append(2 * i)
        for node, k in ((a, 2 * i - 1), (c, 2 * i - 1), (b, 2 * i + 1), (d, 2 * i + 1)):
            ends[node].append(k)
    return sum(max(ks) - min(ks) for node, ks in ends.items() if node not in (GND, VDD, GAP))


# ---- 2. wires ---------------------------------------------------------------------

class Formula:
    """A logic formula: clauses over variables 1, 2, ...; -v means not v."""

    def __init__(self):
        self.count, self.clauses = 0, []

    def new(self):
        self.count += 1
        return self.count

    def add(self, *clause):
        self.clauses.append(clause)

    def one_at_most(self, xs):
        xs = list(xs)
        while len(xs) > 5:                              # split long lists with helper variables
            t = self.new()
            self.one_at_most(xs[:4] + [t])
            xs = [-t] + xs[4:]
        for a, b in itertools.combinations(xs, 2):
            self.add(-a, -b)

    def exactly_one(self, xs):
        self.add(*xs)
        self.one_at_most(xs)

    def sum_at_most(self, terms, bound):
        """The weights w of the true literals x in terms = [(w, x)] add up to at most `bound`."""
        before = {}                                     # j -> variable: the sum so far is at least j
        for w, x in terms:
            if w > bound:
                self.add(-x)
                continue
            if bound - w + 1 in before:
                self.add(-x, -before[bound - w + 1])
            after = {}
            for j in range(1, bound + 1):
                if j in before or j <= w or j - w in before:
                    v = after[j] = self.new()
                    if j in before:
                        self.add(-before[j], v)
                    if j <= w:
                        self.add(-x, v)
                    elif j - w in before:
                        self.add(-x, -before[j - w], v)
            before = after

    def solve(self, conflicts):
        """A set of true variables, False if there is no solution, None if the search was cut short."""
        with tempfile.NamedTemporaryFile("w", suffix=".cnf") as f:
            f.write(f"p cnf {self.count} {len(self.clauses)}\n")
            f.writelines(" ".join(map(str, c)) + " 0\n" for c in self.clauses)
            f.flush()
            done = subprocess.run(["cadical", "-q", "-c", str(conflicts), f.name], capture_output=True, text=True)
        assert done.returncode in (0, 10, 20), done.stdout + done.stderr
        if done.returncode != 10:
            return False if done.returncode == 20 else None
        return {int(v) for line in done.stdout.splitlines() if line[0] == "v" for v in line[2:].split() if int(v) > 0}


class Model:
    """The wiring of one order as a formula.

    A node is a tree in a graph. The points of the graph are places on metal 1
    ("m1", k, r) and metal 2 ("m2", k, r), the poly of a gate ("gate", i), a piece
    of diffusion ("n" or "p", its columns) and the pin itself ("pin",). Its edges
    are wires, contacts and vias; each has a variable that says whether it is used.
    """

    def __init__(self, cell, order, landing, sideways, straps):
        self.cell, self.order, self.f = cell, order, Formula()
        self.gates = [None] + [None if c[0] == GAP else c[0] for c in order] + [None]       # by column 1, 2, ...
        self.n = [order[0][1]] + [c[2] for c in order]                                      # by column 0, 1, ...
        self.p = [order[0][3]] + [c[4] for c in order]
        self.last = 2 * len(order) + 1                                                      # largest k
        self.edges = defaultdict(list)                  # node -> [(point, point, variable)]
        self.costs = []                                 # [(cost, literal)]
        self.find_ends()
        self.lay_metal()
        if straps:
            self.lay_straps(straps)
        self.connect_gates()
        self.connect_diffusion()
        self.place_pins(landing, sideways, straps)
        self.hang_together()

    def find_ends(self):
        """What each node has to reach. A node with one end only needs no wire."""
        ends = defaultdict(list)
        for kind, nodes in (("n", self.n), ("p", self.p)):
            pieces = [[0]]
            for j in range(1, len(nodes)):
                if self.gates[j] is None and nodes[j] == nodes[j - 1]:
                    pieces[-1].append(j)                # the diffusion goes on under the gap
                else:
                    pieces.append([j])
            for piece in pieces:
                ends[nodes[piece[0]]].append((kind, *piece))
        for i, g in enumerate(self.gates):
            if g:
                ends[g].append(("gate", i))
        for q in self.cell.pins:
            ends[q].append(("pin",))
        self.ends = {node: e for node, e in sorted(ends.items()) if len(e) > 1 and node not in (GND, VDD)}

    def lay_metal(self):
        """Who owns which place on metal 1. Side by side, different nodes would touch."""
        f = self.f
        gnd = {2 * j + 1 for j, node in enumerate(self.n) if node == GND}
        vdd = {2 * j + 1 for j, node in enumerate(self.p) if node == VDD}
        self.second = {k: f.new() for k in sorted(vdd)}                  # a vdd source has its second contact
        self.costs += [(COST["single vdd"], -x) for x in self.second.values()]
        self.own, owners = {}, defaultdict(list)
        for node in self.ends:
            for k, r in itertools.product(range(1, self.last + 1), ROWS):
                near = {k - 1, k, k + 1}
                if (r == N_ROW and near & gnd) or (r == P_ROWS[1] and near & vdd):
                    continue
                x = self.own[node, k, r] = f.new()
                owners[k, r].append(x)
                if r == P_ROWS[0]:
                    for q in near & vdd:
                        f.add(-x, -self.second[q])
        self.taken = {}
        for place, xs in owners.items():
            t = self.taken[place] = f.new()
            f.one_at_most(xs)
            f.add(-t, *xs)
            for x in xs:
                f.add(-x, t)
        self.up, across = {}, {}                                         # wire from (k, r) to (k, r + 1), to (k + 1, r)
        for (k, r), t in self.taken.items():
            if (k + 1, r) in self.taken:
                a = across[k, r] = f.new()
                f.add(-t, -self.taken[k + 1, r], a)
            if (k, r + 1) in self.taken:
                self.up[k, r] = f.new()
        self.wire_up = {}
        for (node, k, r), x in self.own.items():
            for q in (k - 1, k + 1):
                if (q, r) in self.taken:
                    f.add(-x, -self.taken[q, r], self.own[node, q, r])
            if (node, k + 1, r) in self.own:
                e = self.edge(node, ("m1", k, r), ("m1", k + 1, r))
                f.add(-e, x)
                f.add(-e, self.own[node, k + 1, r])
            if (node, k, r + 1) in self.own:
                e = self.wire_up[node, k, r] = self.edge(node, ("m1", k, r), ("m1", k, r + 1))
                for y in (x, self.own[node, k, r + 1], self.up[k, r]):
                    f.add(-e, y)
        self.costs += [(COST["metal"], x) for x in self.taken.values()]
        self.costs += [(COST["metal"] + COST["over gate"] * (k % 2 == 0), x) for (k, r), x in self.up.items()]
        for k, r in self.taken:
            bend = f.new()
            for a in ((k - 1, r), (k, r)):
                for b in ((k, r - 1), (k, r)):
                    if a in across and b in self.up:
                        f.add(-across[a], -self.up[b], bend)
            self.costs.append((COST["bend"], bend))

    def edge(self, node, a, b):
        e = self.f.new()
        self.edges[node].append((a, b, e))
        return e

    def lay_straps(self, straps):
        """Vertical metal 2 in the router's columns, with at most two vias for each strap."""
        f = self.f
        self.own2, self.via, self.strap = {}, {}, {}
        self.taken2 = {}
        for k, r in itertools.product(range(1, self.last + 1, 2), ROWS):
            xs = [self.own2.setdefault((node, k, r), f.new()) for node in self.ends]
            t = self.taken2[k, r] = f.new()
            f.one_at_most(xs)
            for x in xs:
                f.add(-x, t)
            if (k, r) in self.taken:
                self.via[k, r] = f.new()
        for (node, k, r), x in self.own2.items():
            if (node, k, r) in self.own:
                e = self.edge(node, ("m1", k, r), ("m2", k, r))
                for y in (x, self.own[node, k, r], self.via[k, r]):
                    f.add(-e, y)
            if r + 1 in ROWS:
                e = self.strap[node, k, r] = self.edge(node, ("m2", k, r), ("m2", k, r + 1))
                f.add(-e, x)
                f.add(-e, self.own2[node, k, r + 1])
        self.costs += [(COST["metal"], x) for x in self.taken2.values()]
        f.sum_at_most([(1, x) for x in self.via.values()], 2 * straps)

    def connect_gates(self):
        """Contacts on poly, and bars of poly between neighbouring gates of one node.

        A contact sits on its gate. Next to a gap or the end of the cell it may also
        stand beside the gate, and on a bar anywhere between the two gates. Everywhere
        else the next gate is too close (rule 5.5.b).
        """
        f = self.f
        self.contact, self.bar, on_track = {}, {}, defaultdict(list)
        columns = [i for i, g in enumerate(self.gates) if g]

        def contact(i, k, r, *needs):
            node = self.gates[i]
            if (node, k, r) in self.own:
                c = self.contact[i, k, r] = self.edge(node, ("gate", i), ("m1", k, r))
                for x in (self.own[node, k, r], *needs):
                    f.add(-c, x)
                for q, other in on_track[r]:
                    if abs(q - k) < 2:                  # their pads would touch
                        f.add(-c, -other)
                on_track[r].append((k, c))
                self.costs.append((COST["poly contact"] + COST["off centre"] * abs(r - MIDDLE), c))

        for i, after in zip(columns, columns[1:] + [len(self.gates) + 1]):
            if self.gates[i] not in self.ends:
                continue
            before = max([q for q in columns if q < i], default=-2)
            bars = {}
            if after < len(self.gates) and self.gates[after] == self.gates[i]:
                for r in TRACKS:
                    bars[r] = self.bar[i, after, r] = self.edge(self.gates[i], ("gate", i), ("gate", after))
                    self.costs.append((COST["bar"] + COST["off centre"] * abs(r - MIDDLE), bars[r]))
                f.one_at_most(bars.values())
            for r in TRACKS:
                contact(i, 2 * i, r)
                if after - i > 1:
                    for k in (2 * i + 1, 2 * i + 2):
                        contact(i, k, r)
                elif bars:
                    contact(i, 2 * i + 1, r, bars[r])
                if i - before > 1:
                    for k in (2 * i - 1, 2 * i - 2):
                        contact(i, k, r)

    def connect_diffusion(self):
        self.source = {}
        for node, ends in self.ends.items():
            for end in ends:
                if end[0] in "np":
                    for j in end[1:]:
                        for r in (N_ROW,) if end[0] == "n" else P_ROWS:
                            if (node, 2 * j + 1, r) in self.own:
                                c = self.source[j, r] = self.edge(node, end, ("m1", 2 * j + 1, r))
                                self.f.add(-c, self.own[node, 2 * j + 1, r])
                        if end[0] == "p":
                            single = self.f.new()
                            low, high = (self.source.get((j, r)) for r in P_ROWS)
                            for c in (low, high):
                                self.f.add(single, *([c] if c else []))
                            if low and high:            # two contacts are joined in metal too
                                self.f.add(-low, -high, self.wire_up[node, 2 * j + 1, P_ROWS[0]])
                            self.costs.append((COST["single"], single))

    def place_pins(self, landing, sideways, straps):
        """`landing` grid points in a line for each pin, and a column for each pin alone."""
        f, columns = self.f, defaultdict(list)
        self.pin = {}
        for q in self.cell.pins:
            mine = {k: f.new() for k in range(1, self.last + 1, 2)}
            f.exactly_one(mine.values())
            for k, x in mine.items():
                columns[k].append(x)
            choices = []
            for k, r in itertools.product(mine, TRACKS):
                lines = [([(k, r + a) for a in range(landing)], [k])]
                if sideways and landing > 1:
                    lines.append(([(k + a, r) for a in range(2 * landing - 1)], [k + 2 * a for a in range(landing)]))
                for places, ks in lines:
                    if places[-1][0] > self.last or places[-1][1] not in TRACKS:
                        continue
                    here = self.pin[q, places[0], places[-1]] = f.new()
                    choices.append(here)
                    f.add(-here, *[mine[c] for c in ks])
                    for a, b in places:
                        f.add(-here, self.own[q, a, b])
                        if straps and (a, b) in self.taken2:
                            f.add(-here, -self.taken2[a, b])
                    for (a, b), (_, c) in zip(places, places[1:]):
                        if c != b:
                            f.add(-here, self.wire_up[q, a, b])
                    f.add(-self.edge(q, ("pin",), ("m1", *places[0])), here)
                    off = abs(places[0][1] + places[-1][1] - 2 * MIDDLE) // 2
                    if off:
                        self.costs.append((COST["off centre"] * off, here))
            f.exactly_one(choices)
        for xs in columns.values():
            f.one_at_most(xs)

    def hang_together(self):
        """From the first end of a node to each other end there is a path over edges in use."""
        f = self.f
        for node, (root, *others) in self.ends.items():
            for goal in others:
                into, out = defaultdict(list), defaultdict(list)
                for a, b, e in self.edges[node]:
                    there, back = f.new(), f.new()
                    f.add(-there, e)
                    f.add(-back, e)
                    out[a].append(there), into[b].append(there)
                    out[b].append(back), into[a].append(back)
                for point in out:
                    if point in (root, goal):
                        ways, closed = (out, into) if point == root else (into, out)
                        f.exactly_one(ways[point])
                        for x in closed[point]:
                            f.add(-x)
                    else:                                                # what comes in goes out
                        for ways, onward in ((into, out), (out, into)):
                            f.one_at_most(ways[point])
                            for x in ways[point]:
                                f.add(-x, *onward[point])

    def cost(self, true):
        return sum(c for c, x in self.costs if (x in true if x > 0 else -x not in true))

    # ---- from a solution to a plan

    def plan(self, true):
        at = lambda k, r: f"{4 * k},{HEIGHTS[r]}"
        contacts, bars, straps = defaultdict(list), defaultdict(list), defaultdict(list)
        for (j, r), c in sorted(self.source.items(), key=lambda s: (s[0][1], s[0][0])):
            if c in true:
                contacts[(self.p if r in P_ROWS else self.n)[j]].append(at(2 * j + 1, r))
        for (i, k, r), c in sorted(self.contact.items()):
            if c in true:
                contacts[self.gates[i]].append(at(k, r))
        for (i, after, r), b in self.bar.items():
            if b in true:
                bars[self.gates[i]].append(f"{at(2 * i, r)} {at(2 * after, r)}")
        for node in self.ends:
            for k in range(1, self.last + 1, 2):
                rs = [r for r in ROWS if self.wires2(node, k, r, true)]
                while rs:
                    end = next(r for r in rs if r + 1 not in rs)
                    straps[node].append(f"{at(k, rs[0])} {at(k, end + 1)}")
                    rs = [r for r in rs if r > end]
        words = lambda nodes: " ".join(w for j, node in enumerate(nodes) for w in ([node] if not j else [self.gates[j] or GAP, node]))
        return Plan(4 * (self.last + 1), words(self.n), words(self.p), self.paths(true),
                    {n: " ".join(c) for n, c in sorted(contacts.items())}, dict(bars), dict(straps))

    def wires2(self, node, k, r, true):
        return hasattr(self, "strap") and self.strap.get((node, k, r)) in true

    def paths(self, true):
        """The metal 1 of every node as few long lines."""
        out = {}
        for node in self.ends:
            near = defaultdict(set)
            for (n, k, r), x in self.own.items():
                if n == node and x in true:
                    if self.own.get((n, k + 1, r)) in true:
                        near[k, r].add((k + 1, r)), near[k + 1, r].add((k, r))
                    if self.wire_up.get((n, k, r)) in true:
                        near[k, r].add((k, r + 1)), near[k, r + 1].add((k, r))
            lines = []
            while near:
                here = min(near, key=lambda p: (len(near[p]) % 2 == 0, p[1], p[0]))
                line, way = [here], None
                while near.get(here):
                    step = lambda q: (q[0] - here[0], q[1] - here[1])
                    after = min(near[here], key=lambda q: (step(q) != way, q))
                    if step(after) == way:
                        line.pop()
                    way = step(after)
                    near[here].discard(after), near[after].discard(here)
                    here = after
                    line.append(here)
                near = {p: q for p, q in near.items() if q}
                lines.append(" ".join(f"{4 * k},{HEIGHTS[r]}" for k, r in line))
            if lines:
                out[node] = lines
        return out


def wire_up(cell, order, landing, sideways, straps, conflicts, below=math.inf, say=lambda text: None):
    """The cheapest wiring of one order: (cost, plan, whether it is proven to be the cheapest).

    None if there is no wiring that costs less than `below`, or none was found.
    """
    cost, plan, floor, bound = math.inf, None, 0, None   # no wiring costs less than `floor`
    while floor < cost:
        model = Model(cell, order, landing, sideways, straps)
        if bound is not None:                            # the first question is only: can it be wired?
            model.f.sum_at_most(model.costs, bound)
        start = time.time()
        true = model.f.solve(conflicts)
        if true:
            cost, plan = model.cost(true), model.plan(true)
        say(f"    cost at most {bound}: {cost if true else 'none' if true is False else 'gave up'}, {time.time() - start:.1f} s")
        if not true:
            if cost >= below:
                return None
            if true is None:
                return cost, plan, False
            floor = bound + 1
        if cost >= below:                                # the second: for less than the best so far?
            bound = below - 1
        else:
            bound = (floor + cost - 1) // 2 if floor else cost * 4 // 5
    return cost, plan, True


def show(name, cost, plan):
    """The plan as text for stdcells_plans.py."""
    parts = [f"{field}={json.dumps(value)}" for field, value in plan._asdict().items() if value and field not in ("w", "n", "p")]
    head = f'    "{name}": Plan('
    return (",\n" + " " * len(head)).join([f'{head}{plan.w}, "{plan.n}", "{plan.p}"', *parts]) + f"),   # cost {cost}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cells", nargs="+")
    ap.add_argument("--landing", type=int, default=3, help="landing points in a line for each pin")
    ap.add_argument("--sideways", action="store_true", help="the line may be horizontal")
    ap.add_argument("--straps", type=int, default=0, help="metal 2 wires allowed")
    ap.add_argument("--orders", type=int, default=10**9, help="look only at so many orders with the least spread")
    ap.add_argument("--conflicts", type=int, default=300000, help="effort for each run of the solver")
    ap.add_argument("--gaps", type=int, help="search only orders with so many gaps; otherwise the least that can be wired")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    say = (lambda text: print(text, flush=True)) if a.verbose else (lambda text: None)
    for name in a.cells:
        cell, start, best = CELLS[name], time.time(), (math.inf, None)
        for gaps in itertools.count() if a.gaps is None else [a.gaps]:
            found = sorted(orders(cell, gaps), key=lambda o: (spread(o), str(o)))
            different = list({pattern(o, cell.pins): o for o in reversed(found)}.values())[::-1]
            print(f"{name}: {len(found)} orders with {gaps} gaps, {len(different)} different ones", flush=True)
            for o in different[:a.orders]:
                got = wire_up(cell, o, a.landing, a.sideways, a.straps, a.conflicts, best[0], say)
                if got:
                    best = got[:2]
                    print(f"  cost {best[0]}{'' if got[2] else ' (perhaps not the least)'}, {time.time() - start:.0f} s", flush=True)
            if best[1]:
                break
        print(show(name, *best) if best[1] else "    no wiring found", flush=True)


if __name__ == "__main__":
    main()
