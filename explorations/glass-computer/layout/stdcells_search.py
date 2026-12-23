"""Finds the plans of the standard cells (stdcells_plans.py).

    python layout/stdcells_search.py NAND2 AOI22      prints the best plan of each cell

Drawing a cell means answering two questions, and both are answered by search.

1. In which order do the gates stand? Neighbouring transistors share a source or
   drain when it is the same node. orders() lists every order with a given number of
   gaps, for both rows at once, because each gate runs through both. A cell gets the
   smallest number of gaps with which its wires fit.

2. How do the wires run? They are in metal 1, on a grid of 4 across and 8 up. The
   poly of a gate joins its two transistors and may have a contact on any track.
   Model writes this as a logic formula, and the SAT solver cadical finds wires or
   proves that there are none. improve() then makes them shorter: it takes up one,
   two or three nodes at a time and asks for a cheaper way for them, with all others
   in place. When all nodes were free at once, the result is the best there is.

   Two nodes may not touch, every node must hang together, and every pin must have
   its landing points for the router in a column that no other pin of the cell uses.

Plans count in lambda. In here a place is (k, r): column x = 4 k, so k is odd over
sources and drains and even over gates, and row HEIGHTS[r].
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
from typing import NamedTuple

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "hw")]
from cells import CELLS, GND, VDD, WN, WP, _dual, _network          # noqa: E402
from rules import GRID                                               # noqa: E402
from stdcells_plans import Plan                                      # noqa: E402

GAP = "-"                                      # in place of a gate: no transistor here
HEIGHTS = (10, 20, 28, 36, 44, 52, 62, 70)     # contacts of the n row, five tracks, contacts of the p row
ROWS = range(len(HEIGHTS))
N_ROW, TRACKS, P_ROWS = 0, range(1, 6), (6, 7)
MIDDLE = 3                                     # the track in the middle
FREE_AT_ONCE = 3                               # improve() reroutes so many nodes together,
ALL_AT_ONCE = 6                                # or all of them if the cell has no more than this
DETOUR = 4                                     # places they may go beyond their outermost ends
GIVE_UP = 1.03                                 # improve() stops early if the cost is so much above the best known

# What a wiring costs. Short and straight wires first, then few contacts.
COST = {"metal": 2,            # a place on the grid, and a step up to the next track
        "over gate": 3,        # a step up on top of a gate, which it would hide
        "bend": 4,
        "poly contact": 8,     # poly conducts badly, and a contact costs room
        "bar": 4,              # poly between two gates of one node
        "single": 5,           # a drain of the p row with one contact; a second one costs two "metal"
        "single vdd": 1,
        "off centre": 1}       # per track between the middle and a contact; twice that for a pin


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


class Wire(NamedTuple):
    """The wiring of one node. Frozen, in one Model, it is an obstacle for others."""
    places: frozenset           # (k, r): metal is here
    ups: frozenset              # (k, r): and goes on to (k, r + 1). Sideways it always goes on.
    sources: tuple              # (j, r): contact to the source or drain in column j
    contacts: tuple             # (i, k, r): contact to gate i, at place (k, r)
    bars: tuple                 # (i, j, r): poly from gate i to gate j
    pin: tuple                  # places of the landing points, in a line
    column: int                 # the k that is kept for this pin alone; 0 if the node is no pin


class Model:
    """The wiring of some nodes of one order, as a formula; `others` are in place already.

    A node is a tree in a graph. The points of the graph are places on metal 1,
    the poly of a gate ("gate", i), a piece of diffusion ("n" or "p", its columns)
    and the pin itself ("pin",). Its edges are wires and contacts; each has a
    variable that says whether it is used.
    """

    def __init__(self, cell, order, landing, sideways, nodes=None, others={}):
        self.cell, self.f = cell, Formula()
        self.gates = [None] + [None if c[0] == GAP else c[0] for c in order] + [None]       # by column 1, 2, ...
        self.n = [order[0][1]] + [c[2] for c in order]                                      # by column 0, 1, ...
        self.p = [order[0][3]] + [c[4] for c in order]
        self.last = 2 * len(order) + 1                                                      # largest k
        self.edges = defaultdict(list)                  # node -> [(point, point, variable)]
        self.costs = []                                 # [(cost, literal)]
        self.find_ends()
        if nodes is not None:
            self.ends = {node: self.ends[node] for node in nodes}
        self.lay_metal(others, self.window() if others else range(1, self.last + 1))
        self.connect_gates()
        self.connect_diffusion()
        self.place_pins(landing, sideways, others)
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

    def window(self):
        """Columns from the first to the last end of the nodes, and a little more. When few nodes
        are rerouted among others, this is enough, and saves much time."""
        ks = [2 * i + (kind != "gate") for ends in self.ends.values() for kind, *at in ends for i in at]
        return range(max(1, min(ks) - DETOUR), min(self.last, max(ks) + DETOUR) + 1)

    def edge(self, node, a, b, *needs):
        e = self.f.new()
        self.edges[node].append((a, b, e))
        for x in needs:
            self.f.add(-e, x)
        return e

    def lay_metal(self, others, columns):
        """Who owns which place. Side by side, different nodes would touch."""
        f = self.f
        near = lambda places: {(k + d, r) for k, r in places for d in (-1, 0, 1)}
        closed = near([(2 * j + 1, N_ROW) for j, node in enumerate(self.n) if node == GND]
                      + [(2 * j + 1, P_ROWS[1]) for j, node in enumerate(self.p) if node == VDD]
                      + [p for w in others.values() for p in w.places])
        self.second = {}                                                 # a vdd source has its second contact
        for j, node in enumerate(self.p):
            if node == VDD and (2 * j + 1, P_ROWS[0]) not in near([p for w in others.values() for p in w.places]):
                self.second[2 * j + 1] = f.new()
                self.costs.append((COST["single vdd"], -self.second[2 * j + 1]))
        self.own, owners = {}, defaultdict(list)
        for node in self.ends:
            for k, r in itertools.product(columns, ROWS):
                if (k, r) not in closed:
                    x = self.own[node, k, r] = f.new()
                    owners[k, r].append(x)
                    for q in (k - 1, k, k + 1):
                        if r == P_ROWS[0] and q in self.second:
                            f.add(-x, -self.second[q])
        taken, across, up = {}, {}, {}                                   # wire at (k, r), to (k + 1, r), to (k, r + 1)
        for place, xs in owners.items():
            t = taken[place] = f.new()
            f.one_at_most(xs)
            for x in xs:
                f.add(-x, t)
            f.add(-t, *xs)
        for k, r in taken:
            if (k + 1, r) in taken:
                across[k, r] = f.new()
                f.add(-taken[k, r], -taken[k + 1, r], across[k, r])
            if (k, r + 1) in taken:
                up[k, r] = f.new()
        self.ups = {}
        for (node, k, r), x in self.own.items():
            for q in (k - 1, k + 1):
                if (q, r) in taken:                                      # what is beside a node belongs to it
                    f.add(-x, -taken[q, r], self.own[node, q, r])
            if (k + 1, r) in taken:
                self.edge(node, (k, r), (k + 1, r), x, self.own[node, k + 1, r])
            if (k, r + 1) in taken:
                self.ups[node, k, r] = self.edge(node, (k, r), (k, r + 1), x, self.own[node, k, r + 1], up[k, r])
        self.costs += [(COST["metal"], x) for x in taken.values()]
        self.costs += [(COST["metal"] + COST["over gate"] * (k % 2 == 0), x) for (k, r), x in up.items()]
        for k, r in taken:
            bend = f.new()
            for a, b in itertools.product(((k - 1, r), (k, r)), ((k, r - 1), (k, r))):
                if a in across and b in up:
                    f.add(-across[a], -up[b], bend)
            self.costs.append((COST["bend"], bend))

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
                c = self.contact[i, k, r] = self.edge(node, ("gate", i), (k, r), self.own[node, k, r], *needs)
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
                for j in end[1:] if end[0] in ("n", "p") else ():
                    for r in (N_ROW,) if end[0] == "n" else P_ROWS:
                        if (node, 2 * j + 1, r) in self.own:
                            self.source[j, r] = self.edge(node, end, (2 * j + 1, r), self.own[node, 2 * j + 1, r])
                    if end[0] == "p":
                        single = self.f.new()
                        low, high = (self.source.get((j, r)) for r in P_ROWS)
                        for c in (low, high):
                            self.f.add(single, *([c] if c else []))
                        if low and high:                # two contacts are joined in metal too
                            self.f.add(-low, -high, self.ups[node, 2 * j + 1, P_ROWS[0]])
                        self.costs.append((COST["single"], single))

    def place_pins(self, landing, sideways, others):
        """`landing` grid points in a line for each pin, and a column for each pin alone."""
        f, columns = self.f, defaultdict(list)
        self.pin, self.column = {}, {}
        for q in [q for q in self.cell.pins if q in self.ends]:
            mine = {k: f.new() for k in range(1, self.last + 1, 2) if k not in [w.column for w in others.values()]}
            f.exactly_one(mine.values())
            for k, x in mine.items():
                self.column[q, k] = x
                columns[k].append(x)
            choices = []
            for k, r in itertools.product(range(1, self.last + 1, 2), TRACKS):
                lines = [tuple((k, r + a) for a in range(landing))]
                if sideways and landing > 1:
                    lines.append(tuple((k + a, r) for a in range(2 * landing - 1)))
                for line in lines:
                    if any((q, *place) not in self.own for place in line) or line[-1][1] not in TRACKS:
                        continue
                    here = self.pin[q, line] = f.new()
                    choices.append(here)
                    f.add(-here, *[mine[a] for a, _ in line if a in mine])
                    for (a, b), after in zip(line, line[1:] + (None,)):
                        f.add(-here, self.own[q, a, b])
                        if after == (a, b + 1):
                            f.add(-here, self.ups[q, a, b])
                    self.edge(q, ("pin",), line[0], here)
                    self.costs.append((COST["off centre"] * off_centre(line), here))
            f.exactly_one(choices)
        for xs in columns.values():
            f.one_at_most(xs)

    def hang_together(self):
        """From the first end of a node to each other end there is a path over edges in use."""
        f = self.f
        for node, (root, *goals) in self.ends.items():
            for goal in goals:
                into, out = defaultdict(list), defaultdict(list)
                for a, b, e in self.edges[node]:
                    there, back = f.new(), f.new()
                    f.add(-there, e)
                    f.add(-back, e)
                    out[a].append(there), into[b].append(there)
                    out[b].append(back), into[a].append(back)
                for point in [root, goal, *(p for p in out if p not in (root, goal))]:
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

    def solve(self, conflicts, bound=None):
        """{node: Wire}, False if there is no wiring that costs at most `bound`, None if the search was cut short."""
        if bound is not None:
            self.f.sum_at_most(self.costs, bound)
        true = self.f.solve(conflicts)
        if not true:
            return true
        chosen = lambda table, mine: tuple(sorted(key for key, x in table.items() if x in true and mine(key)))
        out = {}
        for node in self.ends:
            of_node = lambda key: key[0] == node
            out[node] = Wire(frozenset((k, r) for _, k, r in chosen(self.own, of_node)),
                             frozenset((k, r) for _, k, r in chosen(self.ups, of_node)),
                             chosen(self.source, lambda key: (self.n if key[1] == N_ROW else self.p)[key[0]] == node),
                             chosen(self.contact, lambda key: self.gates[key[0]] == node),
                             chosen(self.bar, lambda key: self.gates[key[0]] == node),
                             next((line for _, line in chosen(self.pin, of_node)), ()),
                             next((k for _, k in chosen(self.column, of_node)), 0))
        return out


def off_centre(line):
    """How many tracks a line of landing points is away from the middle, times two."""
    return abs(line[0][1] + line[-1][1] - 2 * MIDDLE)


def price(order, wires):
    """What a wiring costs: the same sum as Model.costs, from the result."""
    total = 0
    for w in wires.values():
        total += COST["metal"] * (len(w.places) + len(w.ups)) + COST["over gate"] * sum(k % 2 == 0 for k, _ in w.ups)
        for k, r in w.places:
            sideways = (k - 1, r) in w.places or (k + 1, r) in w.places
            total += COST["bend"] * (sideways and ((k, r) in w.ups or (k, r - 1) in w.ups))
        total += sum(COST["poly contact"] + COST["off centre"] * abs(r - MIDDLE) for _, _, r in w.contacts)
        total += sum(COST["bar"] + COST["off centre"] * abs(r - MIDDLE) for _, _, r in w.bars)
        total += COST["off centre"] * (off_centre(w.pin) if w.pin else 0)
    drains = [order[0][3]] + [c[4] for c in order]
    metal = {place: node for node, w in wires.items() for place in w.places}
    for j, node in enumerate(drains):
        if node == VDD:
            total += COST["single vdd"] * any((k, P_ROWS[0]) in metal for k in (2 * j, 2 * j + 1, 2 * j + 2))
        elif node in wires:
            total += COST["single"] * (sum((j, r) in wires[node].sources for r in P_ROWS) < 2)
    return total


def apart(spans):
    """Do these stretches of the cell fall into two groups that are not in each other's way?"""
    reach = math.inf
    for first, last in sorted(spans):
        if reach + 2 < first:
            return True
        reach = last if reach == math.inf else max(reach, last)
    return False


def improve(cell, order, landing, sideways, wires, conflicts, below=math.inf, say=lambda text: None):
    """Reroutes few nodes at a time as long as that helps. Returns (cost, wires, whether nothing cheaper exists).

    A wiring that is still far more expensive than `below` when no two nodes can be
    improved is given up.
    """
    nodes = tuple(wires)
    window = {n: (min(k for k, _ in wires[n].places), max(k for k, _ in wires[n].places)) for n in nodes}
    size, tried = 1, {}                                  # what was free, and the rest -> whether nothing cheaper is proven
    while size <= min(FREE_AT_ONCE, len(nodes)) or (size == FREE_AT_ONCE + 1 and len(nodes) <= ALL_AT_ONCE):
        better = False
        for some in itertools.combinations(nodes, size) if size <= FREE_AT_ONCE else [nodes]:
            if size <= FREE_AT_ONCE and apart([window[n] for n in some]):
                continue
            others = {n: w for n, w in wires.items() if n not in some}
            state = some, tuple(sorted((n, w.places, w.column) for n, w in others.items()))
            if state in tried:
                continue
            while True:
                cost, fixed = price(order, wires), price(order, others)
                found = Model(cell, order, landing, sideways, some, others).solve(conflicts, cost - fixed - 1)
                if not found:
                    break
                wires, better = {**others, **found}, True
                assert price(order, wires) < cost, "price() and Model.costs do not agree"
                for n in some:
                    window[n] = min(k for k, _ in wires[n].places), max(k for k, _ in wires[n].places)
            tried[state] = found is False
        cost = price(order, wires)
        say(f"    {size if size <= FREE_AT_ONCE else 'all'} at once: cost {cost}")
        if size == 2 and cost > GIVE_UP * below:
            break
        size = 1 if better and size > 1 else size + 1
    return cost, wires, tried.get((nodes, ()), False)


# ---- from wires to a plan ---------------------------------------------------------

def plan_of(cell, order, wires):
    wires = {n: wires[n] for n in [*cell.pins, *sorted(set(wires) - set(cell.pins))]}
    gates = [None] + [c[0] for c in order]
    at = lambda k, r: f"{4 * k},{HEIGHTS[r]}"
    row = lambda first, k: " ".join([order[0][first]] + [f"{c[0]} {c[k]}" for c in order])
    cont = {n: " ".join([at(2 * j + 1, r) for j, r in w.sources] + [at(k, r) for _, k, r in w.contacts]) for n, w in wires.items()}
    bars = {n: [f"{at(2 * i, r)} {at(2 * j, r)}" for i, j, r in w.bars] for n, w in wires.items() if w.bars}
    return Plan(GRID * (len(order) + 1), row(1, 2), row(3, 4), {n: lines(w) for n, w in wires.items() if len(w.places) > 1}, cont, bars)


def lines(w):
    """The metal of a node as few long lines."""
    near = defaultdict(set)
    for k, r in w.places:
        for other in [(k + 1, r)] * ((k + 1, r) in w.places) + [(k, r + 1)] * ((k, r) in w.ups):
            near[k, r].add(other), near[other].add((k, r))
    out = []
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
        out.append(" ".join(f"{4 * k},{HEIGHTS[r]}" for k, r in line))
    return out


def show(name, cost, plan):
    """The plan as text for stdcells_plans.py."""
    head = f'    "{name}": Plan('
    fields = [[f"{plan.w}", f'"{plan.n}"', f'"{plan.p}"']]
    for field in ("m1", "cont", "bars"):
        entries = [f"{json.dumps(node)}: {json.dumps(value)}" for node, value in getattr(plan, field).items()]
        if entries:
            fields.append([f"{field}={{{entries[0]}", *entries[1:]])
            fields[-1][-1] += "}"
    lines = []
    for parts in fields:
        lines.append(parts[0])
        inside = " " * (parts[0].find("{") + 1)              # entries stand below each other
        for part in parts[1:]:
            if len(head + lines[-1] + part) > 118:
                lines[-1] += ","
                lines.append(inside + part)
            else:
                lines[-1] += ", " + part
        lines[-1] += ","
    return head + ("\n" + " " * len(head)).join(lines).rstrip(",") + f"),   # cost {cost}"


def search(name, landing=3, sideways=False, gaps=None, some=slice(None), conflicts=300000, tell=print, say=lambda text: None):
    """The cheapest plan of a cell: (cost, plan), or (inf, None).

    Tries the smallest number of gaps with which the wires fit, or `gaps`. Orders
    with little spread come first; `some` says which of them to look at.
    """
    cell, start, least, plan = CELLS[name], time.time(), math.inf, None
    columns = len(_rows(cell)["n"][0])                   # there is room for one gap less
    for gaps in range(columns) if gaps is None else [gaps]:
        found, first = sorted(orders(cell, gaps), key=lambda o: (spread(o), str(o))), {}
        for order in found:
            first.setdefault(pattern(order, cell.pins), order)
        different = list(first.values())
        chosen, can, unknown = range(len(different))[some], 0, 0
        tell(f"{name}: {len(found)} orders with {gaps} gaps, {len(different)} different ones, {len(chosen)} to try")
        for i in chosen:
            order = different[i]
            wires = Model(cell, order, landing, sideways).solve(conflicts)
            unknown += wires is None
            if wires:
                can += 1
                say(f"  order {i}, spread {spread(order)}: {' '.join(c[0] for c in order)}")
                cost, wires, proven = improve(cell, order, landing, sideways, wires, conflicts, least, say)
                if cost < least:
                    least, plan = cost, plan_of(cell, order, wires)
                    tell(f"  order {i}: cost {cost}{', nothing cheaper for this order' if proven else ''}, {time.time() - start:.0f} s")
                    tell(show(name, cost, plan))
        tell(f"  {can} of these orders can be wired, {unknown} undecided, {time.time() - start:.0f} s")
        if plan:
            break
    return least, plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cells", nargs="+")
    ap.add_argument("--landing", type=int, default=3, help="landing points in a line for each pin")
    ap.add_argument("--sideways", action="store_true", help="the line may be horizontal")
    ap.add_argument("--gaps", type=int, help="search only orders with so many gaps; otherwise the least that can be wired")
    ap.add_argument("--orders", type=int, nargs=3, default=(None, None, None), metavar=("FROM", "TO", "STEP"),
                    help="which orders to look at; those with the least spread come first")
    ap.add_argument("--conflicts", type=int, default=300000, help="effort for each run of the solver")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    tell = lambda text: print(text, flush=True)
    for name in a.cells:
        search(name, a.landing, a.sideways, a.gaps, slice(*a.orders), a.conflicts, tell, tell if a.verbose else lambda text: None)


if __name__ == "__main__":
    main()
