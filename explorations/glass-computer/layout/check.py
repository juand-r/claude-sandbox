"""Checks on a drawing: design rules, transistor extraction, layout against schematic.

    drc(what)                 -> list of violations, empty when clean
    extract(what)             -> the transistors and nodes that are really there
    lvs(what, fets, pins)     -> report: does the drawing contain exactly these transistors?

`what` is a list of shapes (see shapes.py) or a KLayout cell, which may contain
arrays of other cells. All three work on the hierarchy: a RAM of 49152 cells is
checked as one cell and its neighbourhoods, not as two million rectangles.

Command line, for a cell in a GDS file:  python layout/check.py file.gds [cell]
"""
import itertools
import os
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from typing import NamedTuple

import klayout.db as kdb

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hw"))
import rules as R                                                      # noqa: E402
from cells import GND, VDD                                             # noqa: E402
from shapes import as_cell, layer_info                                 # noqa: E402


# ---- design rules ---------------------------------------------------------------

class Violation(NamedTuple):
    rule: str                  # number in rules.py
    text: str
    x0: int                    # where: a box in lambda
    y0: int
    x1: int
    y1: int

    def __str__(self):
        return f"{self.rule:8s} {self.text}   at ({self.x0},{self.y0})-({self.x1},{self.y1})"


def _layers(cell, store):
    """Every layer of the cell as a hierarchical region."""
    ly = cell.layout()
    index = {name: ly.layer(layer_info(name)) for name in R.LAYERS}      # first, because this may add layers
    return {name: kdb.Region(cell.begin_shapes_rec(i), store) for name, i in index.items()}


def _gaps(region, d):
    """Gaps narrower than d in one layer, between two pieces or inside one.

    KLayout also reports the two inner corners of a jog, measuring through the
    shape itself. A real gap is empty and touches both edges, so ask for that.
    Pieces that touch only at a corner leave no gap; the width check finds them.
    """
    pairs = region.space_check(d)
    empty = pairs.extents() - region
    return empty.interacting(pairs.first_edges()).interacting(pairs.second_edges())


def _closer(a, b, d):
    """Places where a is closer than d to b. Touching counts, overlapping does not."""
    return a.separation_check(b, d, shielded=False)


def _closer_to_other_piece(a, layer, d):
    """Places where a, which lies on one piece of `layer`, is closer than d to another piece of it.

    The box spanned by such a place touches two separate pieces. The boxes must
    not be merged with each other first, or two innocent ones could look guilty.
    """
    boxes = _closer(a, layer, d).extents()
    boxes.merged_semantics = False
    return boxes.interacting(layer.merged(), 2)


def _missing(inner, outer, d):
    """The area by which `outer` fails to surround `inner` by d on every side."""
    return inner.sized(d) - outer


def _wrong_size(cuts, size):
    boxes = cuts.rectangles()
    return cuts.non_rectangles() + boxes.with_bbox_width(size, True) + boxes.with_bbox_height(size, True)


def _checks(L):
    """Yield (rule, places) for every rule in rules.py. L: layer name -> region."""
    poly, cont, nwell = L["poly"], L["cont"], L["nwell"]
    ndiff, pdiff, ntap, ptap = (L[k] for k in R.DIFFUSIONS)
    taps = ntap + ptap
    diff = (ndiff + pdiff + taps).merged()

    # Wells and diffusions.
    yield R.WELL_WIDTH, nwell.width_check(R.WELL_WIDTH)
    yield R.WELL_SPACE, _gaps(nwell, R.WELL_SPACE)
    for k in R.DIFFUSIONS:
        yield R.DIFF_WIDTH, L[k].width_check(R.DIFF_WIDTH)
        yield R.DIFF_SPACE, _gaps(L[k], R.DIFF_SPACE)
    for rule, inside, outside in ((R.WELL_TO_DIFF, pdiff, ndiff), (R.WELL_TO_TAP, ntap, ptap)):
        yield rule, _missing(inside, nwell, rule)
        yield rule, _closer(outside, nwell, rule)
        yield rule, outside & nwell
    for a, b in ((ndiff, ptap), (pdiff, ntap)):
        yield R.IMPLANT_SPACE, a.separation_check(
            b, R.IMPLANT_SPACE, shielded=False, zero_distance_mode=kdb.Region.NeverIncludeZeroDistance)
    for i, a in enumerate(R.DIFFUSIONS):
        for b in R.DIFFUSIONS[:i]:
            yield R.IMPLANTS, L[a] & L[b]

    # Poly and gates.
    yield R.POLY_WIDTH, poly.width_check(R.POLY_WIDTH)
    yield R.POLY_SPACE, _gaps(poly, R.POLY_SPACE)
    yield R.POLY_TO_DIFF, _closer(poly, diff, R.POLY_TO_DIFF)
    yield R.TAP_CLEAR, poly & taps
    gates = (poly & ndiff) + (poly & pdiff)
    yield R.GATE_TO_TAP, _closer(gates, taps, R.GATE_TO_TAP)
    for d in (ndiff, pdiff):
        gate = poly & d
        ends, sides = gate.edges() & d.edges(), gate.edges() & poly.edges()
        yield R.GATE_END, ends.extended_out(R.GATE_END) - poly
        yield R.GATE_SIDE, sides.extended_out(R.GATE_SIDE) - d
        yield R.GATE_SHAPE, gate.non_rectangles()
        yield R.GATE_SHAPE, gate.rectangles() - gate.rectangles().interacting((d - poly).merged(), 2, 2)

    # Contacts.
    yield R.CONT_SIZE, _wrong_size(cont, R.CONT_SIZE)
    yield R.CONT_SPACE, _gaps(cont, R.CONT_SPACE)
    yield R.CONT_IN_M1, _missing(cont, L["m1"], R.CONT_IN_M1)
    yield R.CONT_LANDING, cont.not_overlapping(diff + poly)
    for i, a in enumerate(R.DIFFUSIONS + ("poly",)):
        for b in R.DIFFUSIONS[:i]:
            yield R.CONT_LANDING, cont.overlapping(L[a]).overlapping(L[b])
    on_poly, on_diff = cont.overlapping(poly), cont.overlapping(diff)
    yield R.CONT_IN_POLY, _missing(on_poly, poly, R.CONT_IN_POLY)
    for k in R.DIFFUSIONS:
        yield R.CONT_IN_DIFF, _missing(cont.overlapping(L[k]), L[k], R.CONT_IN_DIFF)
    yield R.POLYCONT_TO_POLY, _closer_to_other_piece(on_poly, poly, R.POLYCONT_TO_POLY)
    yield R.POLYCONT_TO_DIFF, _closer(on_poly, diff, R.POLYCONT_TO_DIFF)
    yield R.POLYCONTS_TO_DIFF, _closer(on_poly & poly.interacting(cont, 2), diff, R.POLYCONTS_TO_DIFF)
    yield R.DIFFCONT_TO_GATE, _closer(on_diff, gates, R.DIFFCONT_TO_GATE)
    yield R.DIFFCONT_TO_DIFF, _closer_to_other_piece(on_diff, diff, R.DIFFCONT_TO_DIFF)
    source_drain = (diff - poly).merged()
    yield R.DIFFCONTS_TO_POLY, _closer(on_diff & source_drain.interacting(cont, 2), poly - diff, R.DIFFCONTS_TO_POLY)
    yield R.DIFFCONT_TO_POLYCONT, _closer(on_diff, on_poly, R.DIFFCONT_TO_POLYCONT)

    # Metals and vias.
    for m in R.METALS:
        yield R.METAL_WIDTH[m], L[m].width_check(R.METAL_WIDTH[m])
        yield R.METAL_SPACE[m], _gaps(L[m], R.METAL_SPACE[m])
        wide = L[m].sized(-R.WIDE // 2).sized(R.WIDE // 2)               # what is left is wider than WIDE
        yield R.WIDE_SPACE[m], _closer_to_other_piece(wide, L[m], R.WIDE_SPACE[m])
    for v in R.VIA_SIZE:
        (below,), above = R.CUTS[v]
        yield R.VIA_SIZE[v], _wrong_size(L[v], R.VIA_SIZE[v])
        yield R.VIA_SPACE[v], _gaps(L[v], R.VIA_SPACE[v])
        yield R.VIA_BELOW[v], _missing(L[v], L[below], R.VIA_BELOW[v])
        yield R.VIA_ABOVE[v], _missing(L[v], L[above], R.VIA_ABOVE[v])


def drc(what, limit=1000):
    """All design rule violations, at most `limit` places per check.

    If a check finds more places than that, one extra entry says how many.
    """
    cell = as_cell(what)
    store = kdb.DeepShapeStore()
    out = []
    for rule, found in _checks(_layers(cell, store)):
        if found.is_empty():
            continue
        for i, place in enumerate(found.each()):
            if i == limit:
                out.append(Violation(rule.number, f"... {found.count()} places in all: {rule.text}", *[0] * 4))
                break
            b = place.bbox()
            out.append(Violation(rule.number, rule.text, b.left, b.bottom, b.right, b.top))
    return sorted(set(out))


# ---- extraction -----------------------------------------------------------------

class Transistor(NamedTuple):
    """One gate as drawn. The first six fields are those of Fet in hw/cells.py."""
    kind: str
    g: str
    s: str
    d: str
    w: int
    l: int
    x0: int                    # the gate area
    y0: int
    x1: int
    y1: int


@dataclass
class Extraction:
    fets: list                 # of Transistor, one per gate (parallel fingers are separate)
    nodes: list                # names of all nodes at the top level; "$1", "$2" ... have no label
    problems: list             # sentences: shorts, opens, lost names, broken gates, wells and taps
    joined: dict               # name -> number of pieces, where `join` hid that there are several
    l2n: kdb.LayoutToNetlist   # KLayout's database, for questions this class does not answer
    regions: dict              # layer -> region in l2n; ndiff and pdiff without the gates


def _own_labels_only(cell):
    """The cell, or a copy in which the cells inside it have lost their labels.

    A cell names its nodes in its own words ("A", "Y", "q"). Inside another cell
    those words mean nothing, so only the labels of the cell being checked count.
    """
    if cell.child_cells() == 0:
        return cell
    ly = cell.layout().dup()
    copy = ly.cell(cell.name)
    copy._keep = ly
    index = [ly.layer(layer_info(name, label=True)) for name in R.LAYERS]
    for child in copy.called_cells():
        for i in index:
            ly.cell(child).shapes(i).clear()
    return copy


def _connectivity(cell):
    """Run KLayout's extraction. Returns (l2n, regions, labels, gates).

    Wells and the substrate are deliberately not wires here. If they were, a
    source that is joined to its supply only through a well would look connected.
    """
    ly = cell.layout()
    index = {name: (ly.layer(layer_info(name)), ly.layer(layer_info(name, label=True))) for name in R.LAYERS}
    l2n = kdb.LayoutToNetlist(kdb.RecursiveShapeIterator(ly, cell, []))
    regions = {name: l2n.make_layer(i, name) for name, (i, _) in index.items()}
    labels = {name: l2n.make_text_layer(j, name + " names") for name, (_, j) in index.items()}
    poly, gates = regions["poly"], {}
    for kind in "np":
        d = kind + "diff"
        gates[kind], regions[d] = regions[d] & poly, regions[d] - poly
        l2n.register(gates[kind], kind + " gates")
        l2n.register(regions[d], kind + " sources and drains")
        l2n.extract_devices(kdb.DeviceExtractorMOS3Transistor(kind), {
            "SD": regions[d], "G": gates[kind], "tS": regions[d], "tD": regions[d], "tG": poly})
    for name in R.LAYERS:
        if name != "nwell":
            l2n.connect(regions[name])
            l2n.connect(regions[name], labels[name])
    for cut, (belows, above) in R.CUTS.items():
        for below in belows:
            l2n.connect(regions[below], regions[cut])
        l2n.connect(regions[cut], regions[above])
    l2n.extract_netlist()
    return l2n, regions, labels, gates


def _lam(um):
    """Micrometres to lambda; anything drawn by us is a whole number."""
    v = round(um / R.LAMBDA_UM)
    assert abs(um / R.LAMBDA_UM - v) < 1e-3, f"{um} um is not a whole number of lambda"
    return v


def _expand(l2n, top, poly):
    """All transistors of a circuit and of the circuits inside it.

    Returns (list of (kind, g, s, d, w, l, x0, y0, x1, y1), names) with nodes as
    numbers, and names: node number -> label for the nodes of `top` (a label may
    be missing, "").
    """
    plans, gate_boxes = {}, {}
    poly_index = l2n.layer_of(poly)

    def gate_box(d):
        """The gate of a device. KLayout keeps the shape in a cell of its own, relative to d.trans."""
        i = d.device_abstract.cell_index()
        if i not in gate_boxes:
            gate_boxes[i] = l2n.internal_layout().cell(i).bbox(poly_index)
        b, at = gate_boxes[i], d.trans.disp
        x, y = _lam(at.x), _lam(at.y)
        return b.left + x, b.bottom + y, b.right + x, b.top + y

    def plan(circuit):
        """What a circuit contains, read from KLayout once however often it is used."""
        key = circuit.cell_index
        if key not in plans:
            devices = [(d.device_class().name, *[d.net_for_terminal(t).cluster_id for t in "GSD"],
                        _lam(d.parameter("W")), _lam(d.parameter("L")), *gate_box(d)) for d in circuit.each_device()]
            inside = []
            for sub in circuit.each_subcircuit():
                child = sub.circuit_ref()
                pins = [(child.net_for_pin(p.id()).cluster_id, sub.net_for_pin(p.id()).cluster_id)
                        for p in child.each_pin()]
                o, ex, ey = (sub.trans * kdb.DPoint(x, y) for x, y in ((0, 0), (1, 0), (0, 1)))
                inside.append((child, pins, (round(ex.x - o.x), round(ey.x - o.x), _lam(o.x),
                                             round(ex.y - o.y), round(ey.y - o.y), _lam(o.y))))
            plans[key] = devices, inside
        return plans[key]

    out, count = [], itertools.count()
    nodes, names = {}, {}
    for net in top.each_net():
        nodes[net.cluster_id] = i = next(count)
        names[i] = net.name

    def walk(circuit, nodes, at):
        a, b, tx, c, d, ty = at
        devices, inside = plan(circuit)
        for kind, *terminals, w, l, x0, y0, x1, y1 in devices:
            for t in terminals:
                if t not in nodes:
                    nodes[t] = next(count)
            xs, ys = sorted((a * x0 + b * y0 + tx, a * x1 + b * y1 + tx)), sorted((c * x0 + d * y0 + ty, c * x1 + d * y1 + ty))
            out.append((kind, *[nodes[t] for t in terminals], w, l, xs[0], ys[0], xs[1], ys[1]))
        for child, pins, (a2, b2, tx2, c2, d2, ty2) in inside:
            for _, outer in pins:
                if outer not in nodes:
                    nodes[outer] = next(count)
            walk(child, {inner: nodes[outer] for inner, outer in pins},
                 (a * a2 + b * c2, a * b2 + b * d2, a * tx2 + b * ty2 + tx,
                  c * a2 + d * c2, c * b2 + d * d2, c * tx2 + d * ty2 + ty))

    walk(top, nodes, (1, 0, 0, 0, 1, 0))
    return out, names


def _box(b):
    return f"({b.left},{b.bottom})-({b.right},{b.top})"


def _labels(node):
    """The labels on a node: two or more if it is a short, none if it is unnamed."""
    return [] if node[0] == "$" else re.sub(r"\[piece \d+\]$", "", node).split(",")


def extract(what, join=(), taps=True):
    """The transistors and nodes that are really in the drawing.

    join  names whose separate pieces count as one node, because something
          outside this drawing connects them ("gnd" of a cell that is one tile
          of an array). Use it knowingly: it hides breaks in those nodes.
    taps  False for a tile that gets its well and substrate taps from outside.
    """
    cell = _own_labels_only(as_cell(what))
    l2n, regions, labels, gates = _connectivity(cell)
    problems = []
    for e in l2n.each_log_entry():
        problems.append(f"broken gate: {e.message} at {_box(e.geometry.bbox().to_itype(R.LAMBDA_UM))} in cell {e.cell_name}")
    for layer, texts in labels.items():
        for t in texts.not_interacting(regions[layer]).each():
            problems.append(f"lost name: {t.string} on {layer} at ({t.x},{t.y}) names no {layer} shape "
                            "(a named diffusion must not run under a gate)" if layer in ("ndiff", "pdiff") else
                            f"lost name: {t.string} on {layer} at ({t.x},{t.y}) names no {layer} shape")

    top = l2n.netlist().circuit_by_name(cell.name)       # None if nothing conducts
    raw, label_of = _expand(l2n, top, regions["poly"]) if top else ([], {})
    nets = {i: net for i, net in enumerate(top.each_net())} if top else {}

    def place(i):
        """Where a node is, for messages: one box per layer."""
        found = ((name, l2n.shapes_of_net(nets[i], regions[name], True)) for name in reversed(R.LAYERS)
                 if name != "nwell" and name not in R.CUTS)
        return ", ".join(f"{name} {_box(r.bbox())}" for name, r in found if not r.is_empty())

    pieces = defaultdict(list)
    for i, text in label_of.items():
        for name in filter(None, text.split(",")):
            pieces[name].append(i)
        if "," in text:
            problems.append(f"short: {' and '.join(text.split(','))} are connected: {place(i)}")
    name_of = {i: text or f"${i}" for i, text in label_of.items()}
    joined = {name: len(where) for name, where in pieces.items() if len(where) > 1 and name in join}
    for name, where in pieces.items():
        if len(where) > 1 and name not in join:
            problems.append(f"open: {name} is in {len(where)} separate pieces: "
                            + "; ".join(f"[{k}] {place(i)}" for k, i in enumerate(where, 1)))
            for k, i in enumerate(where, 1):
                name_of[i] = f"{name_of[i]}[piece {k}]"

    fets = []
    for kind, g, s, d, *rest in raw:
        g, s, d = (name_of.get(i, f"${i}") for i in (g, s, d))
        if d == (GND if kind == "n" else VDD):         # call the supply side the source
            s, d = d, s
        fets.append(Transistor(kind, g, s, d, *rest))

    if taps:
        problems += _wells(l2n, regions, gates, {rail: [nets[i] for i in pieces[rail]] for rail in (GND, VDD)})
    return Extraction(fets, list(dict.fromkeys(name_of[i] for i in label_of)), problems, joined, l2n, regions)


def _wells(l2n, regions, gates, rails):
    """Every n-well tied to vdd, the substrate to gnd, by taps that are wired in metal."""
    out = []
    nwell = regions["nwell"].merged()

    def on_rail(rail, layer):
        found = kdb.Region()
        for net in rails[rail]:
            found += l2n.shapes_of_net(net, regions[layer], True)
        return found.merged()

    def report(region, text):
        for p in region.each():
            out.append(f"{text} at {_box(p.bbox())}")

    report(gates["p"] - nwell, "p transistor outside an n-well")
    report(gates["n"] & nwell, "n transistor inside an n-well")
    flat = {k: kdb.Region([p for p in regions[k].merged().each()]) for k in ("nwell", "ntap", "ptap", "ndiff", "pdiff")}
    for tap, rail, diff in (("ntap", VDD, "pdiff"), ("ptap", GND, "ndiff")):
        good = on_rail(rail, tap)
        report(flat[tap] - good, f"{tap} not connected to {rail} in metal")
        report(flat[tap].not_interacting(regions["cont"]), f"{tap} without a contact")
        report(flat[diff].interacting(flat[tap]) - on_rail(rail, diff), f"{diff} that is not {rail} touches a {tap}")
        if tap == "ntap":
            report(flat["nwell"].not_interacting(good), "n-well without a tap to vdd")
        elif good.is_empty() and not gates["n"].is_empty():
            out.append("substrate has no tap to gnd")
    return out


# ---- layout against schematic -----------------------------------------------------
#
# Two drawings of the same circuit may differ in ways that do not matter
# electrically: a wide transistor drawn as several parallel fingers, and the
# order of transistors in series. So both sides are first reduced to networks.
# A network is a tree between two nodes, all of one kind (n or p):
#     ("fet", gate, w, l)      one transistor, parallel fingers added up
#     ("series", (trees...))   in series; the order is forgotten
#     ("parallel", (trees...)) side by side, inside a series
# Series members are joined only at a node that has no other connection: not a
# pin, not a gate, exactly two things attached. Everywhere else the order counts.

def _shape(tree):
    """A tree without its widths: what must agree for two fingers to be merged."""
    return (tree[0], tree[1], tree[3]) if tree[0] == "fet" else (tree[0], tuple(_shape(t) for t in tree[1]))


def _widths(tree):
    return [tree[2]] if tree[0] == "fet" else [w for t in tree[1] for w in _widths(t)]


def _add(a, b):
    """Two parallel fingers of the same shape as one."""
    if a[0] == "fet":
        return ("fet", a[1], a[2] + b[2], a[3])
    return (a[0], tuple(_add(x, y) for x, y in zip(a[1], b[1])))


def _beside(a, b):
    """Two trees between the same two nodes. Fingers with equal ratios of widths merge."""
    trees = list(a[1] if a[0] == "parallel" else (a,))
    for new in b[1] if b[0] == "parallel" else (b,):
        for i, old in enumerate(trees):
            if _shape(old) == _shape(new):
                ratios = {Fraction(x, y) for x, y in zip(_widths(old), _widths(new))}
                if len(ratios) == 1:
                    trees[i] = _add(old, new)
                    break
        else:
            trees.append(new)
    return trees[0] if len(trees) == 1 else ("parallel", tuple(sorted(trees)))


def _in_series(a, b):
    return ("series", tuple(sorted((a[1] if a[0] == "series" else (a,)) + (b[1] if b[0] == "series" else (b,)))))


def _networks(fets, pins):
    """Reduce transistors to a sorted list of (kind, end, end, tree)."""
    keep = set(pins) | {VDD, GND} | {f.g for f in fets}
    between = {}                           # (kind, end, end) -> tree
    at = defaultdict(set)                  # node -> keys of what is attached to it

    def attach(kind, a, b, tree):
        key = (kind, *sorted((a, b)))
        between[key] = _beside(between[key], tree) if key in between else tree
        at[a].add(key)
        at[b].add(key)
        return key

    for f in fets:
        attach(f.kind, f.s, f.d, ("fet", f.g, f.w, f.l))
    todo = [n for n in at if n not in keep]
    while todo:
        n = todo.pop()
        keys = list(at[n])
        if len(keys) != 2 or keys[0][0] != keys[1][0] or any(a == b for _, a, b in keys):
            continue
        ends = [a if b == n else b for _, a, b in keys]
        for key in keys:
            for end in key[1:]:
                at[end].discard(key)
        trees = [between.pop(key) for key in keys]
        attach(keys[0][0], *ends, _in_series(*trees))
        todo += [e for e in ends if e not in keep]
    out = []
    for (kind, a, b), tree in between.items():
        out += [(kind, a, b, t) for t in (tree[1] if tree[0] == "parallel" else (tree,))]
    return sorted(out)


def _device_class(name, terminals, twins=(), sizes=()):
    c = kdb.DeviceClass()
    c.name = name
    for t in terminals:
        c.add_terminal(kdb.DeviceTerminalDefinition(t, ""))
    if twins:                              # two terminals that may be exchanged
        ids = {t.name: t.id() for t in c.terminal_definitions()}
        c.equivalent_terminal_id(ids[twins[1]], ids[twins[0]])
    for p in sizes:
        c.add_parameter(kdb.DeviceParameterDefinition(p, "", 0.0, True))
    return c


def _graph(networks, pins):
    """The networks as a KLayout netlist. Returns (netlist, circuit, node name -> net).

    A plain transistor is a device between two nodes. A series stack becomes a
    star: a node of its own (the hub), to which its two ends and its members are
    attached. The star says who is in the stack but not in which order. A group
    of parallel members inside a stack is a hub attached to the hub.
    """
    netlist, circuit = kdb.Netlist(), kdb.Circuit()
    circuit.name = "CELL"
    netlist.add(circuit)
    classes = {}
    for kind in "np":
        for c in (_device_class(kind, "GAB", "AB", "WL"), _device_class(kind + " stack", "ABH", "AB"),
                  _device_class(kind + " member", "GH", (), "WL"), _device_class(kind + " group", "HK")):
            netlist.add(c)
            classes[c.name] = c
    nets = {}

    def net(name):
        if name not in nets:
            nets[name] = circuit.create_net(name)
        return nets[name]

    def device(cls, sizes=(), **terminals):
        d = circuit.create_device(classes[cls])
        for t, n in terminals.items():
            d.connect_terminal(t, n)
        for p, v in zip("WL", sizes):
            d.set_parameter(p, v)

    def member(kind, tree, hub):
        if tree[0] == "fet":
            device(kind + " member", tree[2:], G=net(tree[1]), H=hub)
        else:
            inner = circuit.create_net()
            device(kind + " group", H=hub, K=inner)
            for t in tree[1]:
                member(kind, t, inner)

    for kind, a, b, tree in networks:
        if tree[0] == "fet":
            device(kind, tree[2:], G=net(tree[1]), A=net(a), B=net(b))
        else:
            hub = circuit.create_net()
            device(kind + " stack", A=net(a), B=net(b), H=hub)
            for t in tree[1]:
                member(kind, t, hub)
    for p in pins:
        circuit.connect_pin(circuit.create_pin(p), net(p))
    return netlist, circuit, nets


class _Pairs(kdb.GenericNetlistCompareLogger):
    """Remembers which node of the layout KLayout paired with which of the schematic."""

    def __init__(self):
        super().__init__()
        self.pairs = {}

    def match_nets(self, a, b):
        if a and b and a.name and b.name:
            self.pairs[a.name] = b.name


def _compare(layout, schematic, pins):
    """KLayout's netlist comparison of two lists of networks. Returns (equal, pairs)."""
    (na, ca, nets_a), (nb, cb, nets_b) = _graph(layout, pins), _graph(schematic, pins)
    logger = _Pairs()
    comparer = kdb.NetlistComparer(logger)
    comparer.max_depth, comparer.max_branch_complexity = 50, 1000
    for name in sorted(nets_a.keys() & nets_b.keys()):
        comparer.same_nets(ca, cb, nets_a[name], nets_b[name], True)       # a label is a promise
    return comparer.compare(na, nb), logger.pairs


def _words(network, sizes=True):
    """One network in words."""
    kind, a, b, tree = network

    def say(t):
        if t[0] == "fet":
            return t[1] + (f" {t[2]}/{t[3]}" if sizes else "")
        return "(" + (" in series with " if t[0] == "series" else " beside ").join(say(x) for x in t[1]) + ")"

    return f"{kind} transistor{'' if tree[0] == 'fet' else 's'}, gate {say(tree)}, from {a} to {b}"


def _differences(layout, schematic, fets):
    """Sentences for everything that is on one side only."""
    extra, absent = Counter(layout) - Counter(schematic), Counter(schematic) - Counter(layout)
    out = []

    def gates(network):
        kind, a, b, tree = network
        names = set()
        todo = [tree]
        while todo:
            t = todo.pop()
            if t[0] == "fet":
                names.add(t[1])
            else:
                todo += t[1]
        found = [f"({f.x0},{f.y0})-({f.x1},{f.y1})" for f in fets
                 if f.kind == kind and f.g in names and ({f.s, f.d} & {a, b})]
        return " at " + " ".join(found[:6]) + (" ..." if len(found) > 6 else "") if found else ""

    by_words = defaultdict(list)           # the same but for sizes: one message instead of two
    for n in absent.elements():
        by_words[_words(n, sizes=False)].append(n)
    for n in sorted(extra.elements()):
        same = by_words[_words(n, sizes=False)]
        if same:
            out.append(f"wrong size: {_words(n)}{gates(n)}; the schematic has {_words(same.pop())}")
        else:
            out.append(f"only in the layout: {_words(n)}{gates(n)}")
    return out + [f"only in the schematic: {_words(n)}" for left in by_words.values() for n in left]


@dataclass
class Report:
    summary: str
    differences: list          # sentences; empty when layout and schematic agree
    extraction: Extraction

    @property
    def ok(self):
        return not self.differences

    def __str__(self):
        shown = self.differences[:40]
        more = len(self.differences) - len(shown)
        return "\n".join([("LVS clean: " if self.ok else f"LVS FAILS, {len(self.differences)} differences: ") + self.summary]
                         + ["  " + d for d in shown] + ([f"  ... and {more} more"] if more else []))


def lvs(what, fets, pins, join=(), taps=True):
    """Compare a drawing with a list of Fet from hw/cells.py or hw/macros.py.

    pins  names of the pins; each must be a label in the drawing.
    join, taps  as in extract().

    Sizes must agree. Parallel fingers may be merged, transistors in series may
    be in any order (see above), and every label must be the name the schematic
    uses for that node. Shorts, opens, lost names and wells without taps count
    as differences too.
    """
    ex = extract(what, join, taps)
    out = list(ex.problems)
    schematic_nodes = {n for f in fets for n in (f.g, f.s, f.d)} | set(pins) | {VDD, GND}
    drawn_names = {name for n in ex.nodes for name in _labels(n)}
    out += [f"pin {p} is not in the drawing" for p in pins if p not in drawn_names]
    out += [f"unknown name: {n} is not a node of the schematic" for n in sorted(drawn_names - schematic_nodes)]

    drawn, wanted = _networks(ex.fets, pins), _networks(fets, pins)
    equal, pairs = _compare(drawn, wanted, pins)
    if equal:
        # The pairing KLayout found must turn one list into the other. This does
        # not trust the comparer, and it settles the names of unlabelled nodes.
        new = lambda n: pairs.get(n, n)                                 # noqa: E731
        renamed = _networks([f._replace(g=new(f.g), s=new(f.s), d=new(f.d)) for f in ex.fets], pins)
        assert renamed == wanted, "KLayout calls the netlists equal, the direct comparison does not"
        out += [f"wrong name: the node called {a} in the drawing is {b} in the schematic"
                for a, b in sorted(pairs.items()) if a != b and a[0] != "$" and "[piece" not in a]
    else:
        found = _differences(drawn, wanted, ex.fets)
        out += found or ["KLayout's comparison fails although the transistors agree by name"]
    count = Counter(f.kind for f in ex.fets)
    summary = (f"{count['n']} n and {count['p']} p gates drawn, {len(fets)} transistors in the schematic, "
               f"{len(ex.nodes)} nodes, pins {' '.join(pins[:12])}{' ...' if len(pins) > 12 else ''}")
    for name, n in ex.joined.items():
        summary += f"; {name} is in {n} pieces here, joined as the caller asked"
    return Report(summary, out, ex)


# ---- command line ---------------------------------------------------------------

def main():
    layout = kdb.Layout()
    layout.read(sys.argv[1])
    cell = layout.cell(sys.argv[2]) if len(sys.argv) > 2 else layout.top_cell()
    assert cell is not None, f"no cell {sys.argv[2]} in {sys.argv[1]}"
    violations, ex = drc(cell), extract(cell)
    print(f"{cell.name}: {len(violations)} design rule violations, {len(ex.problems)} problems, {len(ex.fets)} transistors")
    for line in violations + ex.problems + ex.fets[:50]:
        print(" ", line)
    sys.exit(bool(violations or ex.problems))


if __name__ == "__main__":
    main()
