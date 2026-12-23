"""The transistors of the chip, taken out of the finished drawing.

    .venv/bin/python layout/extract.py PROGRAM.json     build/glass.oas -> build/extracted.tnet, .tnet.json, .npz

This program looks at the drawing as at a photograph. It shares no code with check.py and does
not use KLayout's extraction, so the two can be compared with each other.

1. Every layer is painted on a sheet with one point per square lambda. That is exact, because
   all corners are whole numbers. The sheet is then taken as a list of runs: painted points side by
   side in one row. Runs that touch are one piece.
2. Where poly lies over ndiff or pdiff is the gate of a transistor. It cuts the diffusion in two.
3. A contact or via joins the piece below it to the piece above it. Pieces that are joined are
   one net. Here the nets have only numbers.
4. The area and the edges of the pieces give the capacitance of each net, with the constants in
   tsim/process.py.
5. compare.py finds out which net of the circuit each drawn one is, from the names of the pads
   and from the way the transistors are connected. This also compares the two transistor by transistor.
6. Then every net must be found under its name wherever netlist.json and placement.json say it
   is: at every pin of every gate and memory, and inside them.

So the file extracted.tnet contains what is drawn: every transistor with its gate, source,
drain, width and length as drawn, one entry for each gate area. The names are all that comes from
the circuit. Section 7.4 of docs/ARCHITECTURE.md has the format. The strength of a transistor
is read off its size, by strength() in tsim/process.py:

    1 weak       a p transistor longer than 2 lambda
    2 access     an n transistor 4 lambda wide
    3 ordinary   every other

Gate areas side by side, with the same gate, source, drain and length, are fingers of one transistor. Each
finger has the strength that follows from the sum of their widths.

extracted.tnet.json also says where the transistors come from: "drawing", the SHA-256 of the file, and
"image_crc32", the program in its memories (as in section 7.6).

extracted.npz has more, for the tests of the page: the gate area of each transistor (x0, y0, x1, y1)
in the same order.
"""
import argparse
import os
import sys
import time
import zlib
from collections import defaultdict
from typing import NamedTuple

import klayout.db as kdb
import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
BUILD = os.path.join(ROOT, "build")
sys.path[:0] = [HERE, os.path.join(ROOT, "hw"), os.path.join(ROOT, "tsim")]
import flatten                                                         # noqa: E402
from chip import FILE, fingerprint, load, names                        # noqa: E402
from compare import match                                              # noqa: E402
from process import LAMBDA_UM, NEIGHBOURS, WIRE, diffusion_ff, gate_ff, strength      # noqa: E402
from rules import CUTS, GDS, LABEL_DATATYPE, LAYERS                    # noqa: E402

SOURCES = ("ndiff", "pdiff")                     # layers of sources and drains, for n and for p transistors
CONDUCTORS = SOURCES + ("ntap", "ptap", "poly", "m1", "m2", "m3", "m4", "m5")
N, P = 0, 1                                      # type of a transistor, as in section 7.4


class Wrong(Exception):
    """The drawing cannot be read as a list of transistors."""


# ---- reading the file -----------------------------------------------------------------

def read_boxes(path):
    """{layer: array of x0, y0, x1, y1}: every rectangle of the drawing, in lambda, and
    the names written on it: [(layer, x, y, text)] of the top cell."""
    layout = kdb.Layout()
    layout.read(path)
    top = layout.top_cell()
    index = {layer: layout.layer(*GDS[layer]) for layer in LAYERS}
    known = set(index.values()) | {layout.layer(n, d + LABEL_DATATYPE) for n, d in GDS.values()}
    extra = [i for i in layout.layer_indexes() if i not in known and not top.bbox_per_layer(i).empty()]
    assert not extra, f"layers that rules.py does not know: {[str(layout.get_info(i)) for i in extra]}"
    done = {}

    def flat(cell):
        """All rectangles of a cell and of the cells in it."""
        i = cell.cell_index()
        if i in done:
            return done[i]
        parts = {layer: [] for layer in LAYERS}
        for layer, k in index.items():
            own = []
            for s in cell.shapes(k).each():
                b = s.bbox()
                assert s.is_box() or (s.is_polygon() and s.polygon.is_box()), f"{layer} in {cell.name} is not a rectangle at {b}"
                own.append((b.left, b.bottom, b.right, b.top))
            if own:
                parts[layer].append(np.array(own, np.int32))
        at = defaultdict(list)                   # (child, how it is turned) -> where its origin goes
        for inst in cell.each_inst():
            o, x, y = (inst.trans * kdb.Point(*p) for p in ((0, 0), (1, 0), (0, 1)))
            turn = (x.x - o.x, y.x - o.x, x.y - o.y, y.y - o.y)
            i0, j0 = np.meshgrid(np.arange(max(1, inst.na)), np.arange(max(1, inst.nb)), indexing="ij")
            at[inst.cell_index, turn].append(np.stack([o.x + i0 * inst.a.x + j0 * inst.b.x, o.y + i0 * inst.a.y + j0 * inst.b.y], -1).reshape(-1, 2))
        for (child, (a, b, c, d)), origins in at.items():
            origins = np.concatenate(origins).astype(np.int32)
            for layer, r in flat(layout.cell(child)).items():
                if len(r):
                    x, y = r[:, 0::2], r[:, 1::2]
                    u, v = a * x + b * y, c * x + d * y
                    turned = np.stack([u.min(1), v.min(1), u.max(1), v.max(1)], 1)
                    parts[layer].append((origins[:, None, [0, 1, 0, 1]] + turned[None]).reshape(-1, 4))
        done[i] = {layer: np.concatenate(p).astype(np.int32) if p else np.zeros((0, 4), np.int32) for layer, p in parts.items()}
        return done[i]

    texts = []
    for layer in LAYERS:
        n, d = GDS[layer]
        texts += [(layer, s.text.x, s.text.y, s.text.string) for s in top.shapes(layout.layer(n, d + LABEL_DATATYPE)).each() if s.is_text()]
    return flat(top), texts


# ---- sheets of points --------------------------------------------------------------------

@njit(cache=True)
def paint(boxes, height, width):
    """1 where a rectangle lies. Point (x, y) is the square from x to x + 1 and from y to y + 1; sheets are indexed [y, x]."""
    sheet = np.zeros((height, width), np.uint8)
    for k in range(len(boxes)):
        x0, y0, x1, y1 = boxes[k]
        sheet[y0:y1, x0:x1] = 1
    return sheet


@njit(cache=True)
def _root(parent, i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


@njit(cache=True)
def _join(n, a, b):
    """Numbers 0 .. n-1 in groups, where a[k] and b[k] belong together. Returns the least number of each group."""
    parent = np.arange(n)
    for k in range(len(a)):
        i, j = _root(parent, a[k]), _root(parent, b[k])
        if i != j:
            parent[max(i, j)] = min(i, j)
    for i in range(n):
        parent[i] = _root(parent, i)
    return parent


@njit(cache=True)
def _overlaps(start, end, other_start, other_end):
    """For each interval how much of it the others cover. Both lists are in order, the others do not overlap."""
    out, first = np.zeros(len(start), np.int64), 0
    for k in range(len(start)):
        while first < len(other_end) and other_end[first] <= start[k]:
            first += 1
        i = first
        while i < len(other_start) and other_start[i] < end[k]:
            out[k] += min(end[k], other_end[i]) - max(start[k], other_start[i])
            i += 1
    return out


@njit(cache=True)
def _pieces(start, end, width):
    """The number of the piece each run belongs to, from 1, and how many pieces there are. A run hangs
    together with a run of the row below it if they share an edge. A common corner is not enough."""
    parent, first = np.arange(len(start)), 0
    for k in range(len(start)):
        while end[first] <= start[k] - width:
            first += 1
        i = first
        while start[i] < end[k] - width:
            a, b = _root(parent, i), _root(parent, k)
            parent[max(a, b)] = min(a, b)
            i += 1
    out, count = np.zeros(len(start), np.int64), 0
    for k in range(len(start)):
        root = _root(parent, k)
        if root == k:
            count += 1
            out[k] = count
        else:
            out[k] = out[root]
    return out, count


class Sheet:
    """The runs of a sheet. The point (x, y) has the position y * width + x; run k goes from start[k] up to end[k]."""

    def __init__(self, points):
        self.width = points.shape[1]
        flat = points.ravel()
        # The first and the last point of every row are empty, so no run goes on in the next row.
        change = np.flatnonzero(flat[1:] != flat[:-1]) + 1
        self.start, self.end = change[0::2], change[1::2]
        self.size = self.end - self.start

    def number(self):
        self.piece, self.count = _pieces(self.start, self.end, self.width)
        return self

    def at(self, x, y):
        """Number of the piece at each of these points, 0 where nothing is."""
        if not len(self.start):
            return np.zeros(len(x), np.int64)
        position = np.asarray(y, np.int64) * self.width + x
        k = np.searchsorted(self.start, position, "right") - 1
        return np.where((k >= 0) & (position < self.end[k]), self.piece[k], 0)

    def border(self, other):
        """For each run how much of its edge lies along the runs of another sheet."""
        s, e, w = self.start, self.end, self.width
        return sum(_overlaps(a, b, other.start, other.end) for a, b in ((s - 1, s), (e, e + 1), (s - w, e - w), (s + w, e + w)))

    def edge(self):
        """For each run how much of the edge of the piece it has."""
        return 2 + 2 * self.size - self.border(self)

    def total(self, per_run):
        """Sums per piece. Piece 1 comes first."""
        return np.bincount(self.piece, per_run, self.count + 1)[1:]

    def outlines(self):
        """For each piece the smallest rectangle around it."""
        y, x0 = np.divmod(self.start, self.width)
        out = np.empty((self.count + 1, 4), np.int64)
        out[:, :2], out[:, 2:] = 1 << 40, 0
        for column, value, best in ((0, x0, np.minimum), (1, y, np.minimum), (2, x0 + self.size, np.maximum), (3, y + 1, np.maximum)):
            best.at(out[:, column], self.piece, value)
        return out[1:]


# ---- the drawing as transistors and nets --------------------------------------------------

class Drawn(NamedTuple):
    """What is in the drawing. Nets are numbers."""
    type: np.ndarray             # of each transistor: N or P
    gate: np.ndarray             # net
    source: np.ndarray           # net at the left or lower side of the gate
    drain: np.ndarray            # net at the right or upper side
    width: np.ndarray            # in lambda
    length: np.ndarray
    box: np.ndarray              # x0, y0, x1, y1 of the gate area
    cap: np.ndarray              # of each net, fF. Net 0 is nothing
    seen: dict                   # layer -> net at each of the points that were asked for, 0 if nothing is there


def channels(boxes, size):
    """Gate areas: (type of each, x0, y0, x1, y1 of each, points of all of them)."""
    poly, over = paint(boxes["poly"], *size), np.zeros(size, np.uint8)
    kinds, found = [], []
    for kind, layer in enumerate(SOURCES):
        here = paint(boxes[layer], *size) & poly
        over |= here
        gates = Sheet(here).number()
        box = gates.outlines()
        odd = np.flatnonzero((box[:, 2] - box[:, 0]) * (box[:, 3] - box[:, 1]) != gates.total(gates.size))
        if len(odd):
            raise Wrong(f"{len(odd)} gates are not rectangles, the first at {box[odd[0]].tolist()}")
        kinds.append(np.full(len(box), kind, np.uint8))
        found.append(box)
    return np.concatenate(kinds), np.concatenate(found), over


def wire_ff(layer, area, edge):
    """Capacitance of a wire from its area and its edge, in lambda. The same numbers as process.wire_ff, for any shape."""
    plate, fringe, side = WIRE[layer]
    return (area * LAMBDA_UM * plate + edge * (fringe + NEIGHBOURS / 2 * side)) * LAMBDA_UM / 1000


def capacitance(layer, sheet, points, gates):
    """Of each piece of a layer, fF. What lies in a gate does not count here: gate_ff() has it."""
    if layer in SOURCES:                                      # the gates are cut out of the sheet already
        gated = sheet.border(gates)
        return diffusion_ff("np"[SOURCES.index(layer)], sheet.total(sheet.size), sheet.total(sheet.edge() - gated), sheet.total(gated))
    if layer == "poly":                                       # outside the gates
        field = Sheet(points)
        field.piece, field.count = sheet.piece[np.searchsorted(sheet.start, field.start, "right") - 1], sheet.count
        return wire_ff(layer, field.total(field.size), field.total(field.edge() - field.border(gates)))
    if layer in WIRE:
        return wire_ff(layer, sheet.total(sheet.size), sheet.total(sheet.edge()))
    return np.zeros(sheet.count)                              # taps are at a supply, their charge never moves


def extract(boxes, points=None):
    """Reads the drawing. boxes as from read_boxes(); points: {layer: (array of x, array of y)}."""
    size, points = sheet_size(boxes), points or {}
    kind, gate_box, over = channels(boxes, size)
    gates = Sheet(over)
    x0, y0, x1, y1 = gate_box.T
    mid_x, mid_y = (x0 + x1) // 2, (y0 + y1) // 2
    beside = {"left": (x0 - 1, mid_y), "right": (x1, mid_y), "below": (mid_x, y0 - 1), "above": (mid_x, y1)}
    cut_at = {cut: ((boxes[cut][:, 0] + boxes[cut][:, 2]) // 2, (boxes[cut][:, 1] + boxes[cut][:, 3]) // 2) for cut in CUTS}

    count, caps, seen = 1, [np.zeros(1)], {}                  # piece 0 is nothing
    below = {cut: np.zeros(len(x), np.int64) for cut, (x, _) in cut_at.items()}
    above, on_side = {}, {side: np.zeros(len(kind), np.int64) for side in beside}
    for layer in CONDUCTORS:
        drawn = paint(boxes[layer], *size)
        if layer in SOURCES:
            drawn &= 1 - over                                 # the channel does not conduct by itself
        sheet = Sheet(drawn).number()

        def found(at):
            """The piece at each point, with numbers that go on from layer to layer."""
            piece = sheet.at(*at)                             # noqa: B023
            return np.where(piece > 0, piece + count - 1, 0)  # noqa: B023

        for cut, (lower, upper) in CUTS.items():
            if layer in lower:
                here = found(cut_at[cut])
                if (here * below[cut] > 0).any():
                    raise Wrong(f"a {cut} stands on two layers")
                below[cut] += here
            if layer == upper:
                above[cut] = found(cut_at[cut])
        if layer in SOURCES:
            mine = kind == SOURCES.index(layer)
            for side, at in beside.items():
                on_side[side][mine] = found(at)[mine]
        if layer == "poly":
            gate = found((mid_x, mid_y))
        if layer in points:
            seen[layer] = found(points[layer])
        caps.append(capacitance(layer, sheet, drawn & (1 - over) if layer == "poly" else None, gates))
        count += sheet.count

    for cut, (x, y) in cut_at.items():
        loose = np.flatnonzero((below[cut] == 0) | (above[cut] == 0))
        if len(loose):
            raise Wrong(f"{len(loose)} {cut} end in nothing, the first at ({x[loose[0]]},{y[loose[0]]})")
    across, upright = (on_side["left"] > 0) & (on_side["right"] > 0), (on_side["below"] > 0) & (on_side["above"] > 0)
    odd = np.flatnonzero((across == upright) | (sum((s > 0).astype(int) for s in on_side.values()) != 2))
    if len(odd):
        raise Wrong(f"{len(odd)} gates do not have a source and a drain at opposite sides, the first at {gate_box[odd[0]].tolist()}")

    piece_net = _join(count, np.concatenate(list(below.values())), np.concatenate([above[c] for c in below]))
    source, drain = (np.where(across, on_side[a], on_side[b]) for a, b in (("left", "below"), ("right", "above")))
    width, length = np.where(across, y1 - y0, x1 - x0), np.where(across, x1 - x0, y1 - y0)
    used, net = np.unique(piece_net, return_inverse=True)     # nets numbered without holes; 0 stays 0
    cap = np.bincount(net, np.concatenate(caps), len(used))
    for t, name in ((N, "n"), (P, "p")):
        of_kind = kind == t
        cap += np.bincount(net[gate[of_kind]], gate_ff(name, width[of_kind], length[of_kind]), len(used))
    return Drawn(kind, net[gate], net[source], net[drain], width, length, gate_box, cap, {layer: net[s] for layer, s in seen.items()})


def sheet_size(boxes):
    """Height and width of a sheet with room for everything."""
    ends = [b[:, 2:].max(0) for b in boxes.values() if len(b)]
    x, y = np.max(ends, 0)
    assert all((b[:, :2] >= 1).all() for b in boxes.values()), "something lies on or outside the edge x = 0 or y = 0"
    return int(y) + 1, int(x) + 1


# ---- names ------------------------------------------------------------------------------------

def by_layer(places):
    """[(layer, x, y, name)] -> {layer: (array of x, array of y, names)}"""
    out = defaultdict(lambda: ([], [], []))
    for layer, *place in places:
        for column, value in zip(out[layer], place):
            column.append(value)
    return {layer: (np.array(x), np.array(y), name) for layer, (x, y, name) in out.items()}


def read_chip(path, places):
    """The transistors in the file, and what lies at its pads and at the places given as [(layer, x, y, name)].
    Returns (Drawn, {pad: net}, [(name, net, layer, x, y)])."""
    boxes, pads = read_boxes(path)
    asked = by_layer(places + pads)
    drawn = extract(boxes, {layer: (x, y) for layer, (x, y, _) in asked.items()})
    found = [(name, net, layer, x, y) for layer, (xs, ys, names_here) in asked.items()
             for name, net, x, y in zip(names_here, drawn.seen[layer].tolist(), xs.tolist(), ys.tolist())]
    at_pads = {(layer, x, y) for layer, x, y, _ in pads}
    return drawn, {name: net for name, net, *at in found if tuple(at) in at_pads}, found


def compare(path, netlist, placement, image, **_):
    """Reads the transistors of a chip file and compares them with the circuit.
    Returns (Drawn, name of each drawn net, differences in words, line with numbers)."""
    drawn, pads, found = read_chip(path, names(netlist, placement))
    assert set(pads) == {"gnd", "vdd", *netlist["ports"]}, f"the names at the pads are {sorted(pads)}"
    wanted_names, wanted = flatten.flatten(netlist, image["rom"], image["tables"])
    result = match(drawn._asdict(), wanted, wanted_names, pads, drawn.box, {name: net for name, net, *_ in found})
    differences = result.differences or misplaced(found, result.names)
    alone = len(drawn.cap) - 1 - len(np.unique(np.concatenate([drawn.gate, drawn.source, drawn.drain])))
    return drawn, result.names, differences, (f"{result.summary}; {len(found)} places with a name; "
                                              f"{alone} pieces of metal without a transistor, like the letters")


def misplaced(found, names):
    """Where a net is not under the name that it should have there."""
    return [f"{name} should be on {layer} at ({x},{y}), but there is {names[net] or f'net {net}' if net else 'nothing'}"
            for name, net, layer, x, y in found if net == 0 or names[net] != name]


# ---- the file for the simulator --------------------------------------------------------------

def whole_width(drawn):
    """For each gate area the width of the transistor that it belongs to, with all its fingers."""
    ends = np.minimum(drawn.source, drawn.drain), np.maximum(drawn.source, drawn.drain)
    keys = np.stack([drawn.type, *ends, drawn.gate, drawn.length], 1).astype(np.int64)
    belongs = np.unique(keys, axis=0, return_inverse=True)[1].ravel()
    return np.bincount(belongs, drawn.width)[belongs].astype(np.int64)


def simulator_file(drawn, names):
    """(names, arrays) as tsim/flatten.py writes them. Metal without a transistor, like the letters, is left out.

    Nets 0 and 1 are gnd and vdd, the others follow in the order of their numbers in the drawing."""
    works = np.unique(np.concatenate([drawn.gate, drawn.source, drawn.drain])).tolist()
    supplies = [names.index("gnd"), names.index("vdd")]
    order = np.array(supplies + [i for i in works if i not in supplies])
    new = np.full(len(names), -1, np.int64)
    new[order] = np.arange(len(order))
    sizes = zip(drawn.type.tolist(), whole_width(drawn).tolist(), drawn.length.tolist())
    arrays = {"type": drawn.type, "strength": np.array([strength("np"[t], w, l) for t, w, l in sizes], np.uint8),
              "gate": new[drawn.gate].astype(np.int32), "source": new[drawn.source].astype(np.int32), "drain": new[drawn.drain].astype(np.int32),
              "width": drawn.width.astype(np.uint16), "length": drawn.length.astype(np.uint16), "cap": drawn.cap[order].astype(np.float32)}
    return [names[i] for i in order.tolist()], arrays


def image_crc(image):
    """One number for a program and its tables, the same as in recorded runs."""
    return zlib.crc32(np.array(image["rom"] + image["tables"], "<u4").tobytes())


def main(folder, program):
    start = time.time()

    def say(text):
        print(f"{time.time() - start:5.0f} s: {text}", flush=True)

    parts = load(folder, program)
    drawing = os.path.join(folder, FILE)
    drawn, names_drawn, differences, summary = compare(drawing, **parts)
    say(summary)
    for line in differences[:40]:
        print("  ", line)
    if differences:
        return 1
    found_names, arrays = simulator_file(drawn, names_drawn)
    path = os.path.join(folder, "extracted.tnet")
    netlist = parts["netlist"]
    ports = {p: found_names.index(netlist["nets"][n]) for p, n in netlist["ports"].items()}
    nets, transistors = flatten.write(path, found_names, arrays, ports=ports, drawing=fingerprint(drawing), image_crc32=image_crc(parts["image"]))
    np.savez_compressed(os.path.join(folder, "extracted.npz"), box=drawn.box)
    kinds = np.bincount(arrays["strength"], minlength=4)[1:]
    say(f"{path}: {transistors} transistors ({kinds[0]} weak, {kinds[1]} access, {kinds[2]} ordinary), {nets} nets, "
        f"{arrays['cap'][2:].sum() / 1000:.0f} pF without the supplies")
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("program")
    p.add_argument("--build", default=BUILD)
    a = p.parse_args()
    sys.exit(main(a.build, a.program))
