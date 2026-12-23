"""The transistors of the chip, taken out of the finished drawing.

    .venv/bin/python layout/extract.py PROGRAM.json     build/glass.oas -> build/extracted.tnet, .tnet.json, .npz

This program looks at the drawing as at a photograph. It shares no code with check.py and does
not use KLayout's extraction, so the two can be compared with each other.

1. Every layer is painted on a sheet with one point per square lambda. That is exact, because
   all corners are whole numbers. Points that hang together are one piece.
2. Where poly lies over ndiff or pdiff is the gate of a transistor. It cuts the diffusion in two.
3. A contact or via joins the piece below it to the piece above it. Pieces that are joined are
   one net. Here the nets have only numbers.
4. The area and the edges of the pieces, counted point by point, give the capacitance of each
   net, with the constants in tsim/process.py.
5. compare.py finds out which transistor of the circuit each drawn one is, from nothing but the
   way they are connected. It gives the nets their names. No name is read from the drawing.

So the file extracted.tnet contains what is drawn: every transistor with its gate, source,
drain, width and length as drawn, one entry for each gate area. The names are all that comes from
the circuit. Section 7.4 of docs/ARCHITECTURE.md has the format. The strength of a transistor
is read off its size, by strength() in tsim/process.py:

    1 weak       a p transistor longer than 2 lambda
    2 access     an n transistor 4 lambda wide
    3 ordinary   every other

extracted.npz has more, for the tests of the page: the gate area of each transistor (x0, y0, x1, y1)
in the same order.
"""
import argparse
import json
import os
import sys
import time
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
from compare import Circuit, match                                     # noqa: E402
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
def number(sheet):
    """Numbers the pieces of a sheet from 1. Points that touch only at a corner do not hang together.
    Returns (sheet with the numbers, how many pieces)."""
    height, width = sheet.shape
    out = np.zeros((height, width), np.int32)
    parent = np.zeros(1 << 16, np.int32)
    n = 1
    for y in range(height):
        x = 0
        while x < width:
            if not sheet[y, x]:
                x += 1
                continue
            start, mine = x, 0
            while x < width and sheet[y, x]:
                if y and out[y - 1, x]:
                    above = _root(parent, out[y - 1, x])
                    if mine == 0:
                        mine = above
                    elif mine != above:
                        parent[max(mine, above)] = min(mine, above)
                        mine = min(mine, above)
                x += 1
            if mine == 0:
                if n == len(parent):
                    parent = np.concatenate((parent, np.zeros(n, np.int32)))
                mine = n
                parent[n] = n
                n += 1
            out[y, start:x] = mine
    final, count = np.zeros(n, np.int32), 0
    for i in range(1, n):
        if parent[i] == i:
            count += 1
            final[i] = count
        else:
            final[i] = final[_root(parent, i)]
    for y in range(height):
        for x in range(width):
            if out[y, x]:
                out[y, x] = final[out[y, x]]
    return out, count


@njit(cache=True)
def outlines(numbers, count):
    """For each piece the smallest rectangle around it, and how many points it has: arrays (count + 1, 4) and (count + 1)."""
    box = np.zeros((count + 1, 4), np.int32)
    box[:, 0], box[:, 1] = 1 << 30, 1 << 30
    points = np.zeros(count + 1, np.int64)
    for y in range(numbers.shape[0]):
        for x in range(numbers.shape[1]):
            i = numbers[y, x]
            if i:
                points[i] += 1
                b = box[i]
                b[0], b[1], b[2], b[3] = min(b[0], x), min(b[1], y), max(b[2], x + 1), max(b[3], y + 1)
    return box, points


@njit(cache=True)
def measure(numbers, count, gates):
    """Area of each piece in square lambda, its outer edge, and its edge along gates, in lambda.

    What lies in a gate does not count: neither the poly over the channel nor its border.
    """
    height, width = numbers.shape
    area, edge, gated = np.zeros(count + 1, np.int64), np.zeros(count + 1, np.int64), np.zeros(count + 1, np.int64)
    for y in range(height):
        for x in range(width):
            i = numbers[y, x]
            if not i or gates[y, x]:
                continue
            area[i] += 1
            for u, v in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if u < 0 or v < 0 or u >= width or v >= height:
                    edge[i] += 1
                elif not numbers[v, u]:
                    if gates[v, u]:
                        gated[i] += 1
                    else:
                        edge[i] += 1
    return area, edge, gated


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
    cap: np.ndarray              # of each net, fF
    net_of: dict                 # layer -> net of each piece, by the numbers of number(); 0 stands for nothing
    first: np.ndarray            # of each net: layer (number in CONDUCTORS), x, y of one point, for messages


def channels(boxes, size):
    """Gate areas: (type, x0, y0, x1, y1 as arrays, sheet with all of them)."""
    poly, over = paint(boxes["poly"], *size), np.zeros(size, np.uint8)
    kinds, found = [], []
    for kind, layer in ((N, "ndiff"), (P, "pdiff")):
        here = paint(boxes[layer], *size) & poly
        over |= here
        box, points = outlines(*number(here))
        box, points = box[1:], points[1:]
        odd = np.flatnonzero((box[:, 2] - box[:, 0]) * (box[:, 3] - box[:, 1]) != points)
        if len(odd):
            raise Wrong(f"{len(odd)} gates are not rectangles, the first at {box[odd[0]].tolist()}")
        kinds.append(np.full(len(box), kind, np.uint8))
        found.append(box)
    return np.concatenate(kinds), np.concatenate(found), over


def wire_ff(layer, area, edge):
    """Capacitance of a wire from its area and its edge, in lambda. The same numbers as process.wire_ff, for any shape."""
    plate, fringe, side = WIRE[layer]
    return (area * LAMBDA_UM * plate + edge * (fringe + NEIGHBOURS / 2 * side)) * LAMBDA_UM / 1000


def extract(boxes, size):
    """Reads the drawing. boxes as from read_boxes(); size: height and width of the sheet."""
    kind, gate_box, over = channels(boxes, size)
    x0, y0, x1, y1 = gate_box.T
    mid_x, mid_y = (x0 + x1) // 2, (y0 + y1) // 2
    beside = {"left": (mid_y, x0 - 1), "right": (mid_y, x1), "below": (y0 - 1, mid_x), "above": (y1, mid_x)}
    cut_at = {cut: ((boxes[cut][:, 1] + boxes[cut][:, 3]) // 2, (boxes[cut][:, 0] + boxes[cut][:, 2]) // 2) for cut in CUTS}

    count, firsts, caps = 1, [np.zeros((1, 3), np.int32)], [np.zeros(1)]     # piece 0 is nothing
    base, below = {}, {cut: np.zeros(len(at[0]), np.int64) for cut, at in cut_at.items()}
    above, on_side = {}, {side: np.zeros(len(kind), np.int64) for side in beside}
    for layer in CONDUCTORS:
        sheet = paint(boxes[layer], *size)
        if layer in SOURCES:
            sheet &= 1 - over                                 # the channel does not conduct by itself
        numbers, n = number(sheet)
        del sheet
        base[layer] = count, n
        found = lambda at: np.where(numbers[at] > 0, numbers[at].astype(np.int64) + count - 1, 0)      # noqa: B023
        for cut, (lower, upper) in CUTS.items():
            here = found(cut_at[cut])
            if layer in lower:
                if (here * below[cut] > 0).any():
                    raise Wrong(f"a {cut} stands on two layers")
                below[cut] += here
            if layer == upper:
                above[cut] = here
        if layer in SOURCES:
            mine = kind == SOURCES.index(layer)
            for side, at in beside.items():
                on_side[side][mine] = found(at)[mine]
        if layer == "poly":
            gate = found((mid_y, mid_x))
        area, edge, gated = (a[1:] for a in measure(numbers, n, over))
        if layer in SOURCES:
            caps.append(diffusion_ff("np"[SOURCES.index(layer)], area, edge, gated))
        else:
            caps.append(wire_ff(layer, area, edge) if layer in WIRE else np.zeros(n))      # taps are at a supply, their charge never moves
        box = outlines(numbers, n)[0][1:]
        firsts.append(np.stack([np.full(n, CONDUCTORS.index(layer)), box[:, 0], box[:, 1]], 1).astype(np.int32))
        count += n
        del numbers

    for cut, (row, column) in cut_at.items():
        loose = np.flatnonzero((below[cut] == 0) | (above[cut] == 0))
        if len(loose):
            raise Wrong(f"{len(loose)} {cut} end in nothing, the first at ({column[loose[0]]},{row[loose[0]]})")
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
    return Drawn(kind, net[gate], net[source], net[drain], width, length, gate_box, cap,
                 {layer: np.concatenate(([0], net[a:a + n])) for layer, (a, n) in base.items()}, np.concatenate(firsts)[used])


def sheet_size(boxes, *more):
    """Height and width of a sheet with room for everything."""
    ends = [b[:, 2:].max(0) for b in boxes.values() if len(b)]
    x, y = np.max(ends, 0)
    assert all((b[:, :2] >= 1).all() for b in boxes.values()), "something lies on or outside the edge x = 0 or y = 0"
    return int(y) + 1, int(x) + 1


# ---- the file for the simulator --------------------------------------------------------------

def simulator_file(drawn, names):
    """(names, arrays) as tsim/flatten.py writes them. Pieces of metal without a transistor (letters) are left out.

    Nets 0 and 1 are gnd and vdd, the others follow in the order in which they appear in the drawing."""
    works = np.unique(np.concatenate([drawn.gate, drawn.source, drawn.drain]))
    supplies = [int(np.flatnonzero(names == s)[0]) for s in ("gnd", "vdd")]
    order = np.array(supplies + [i for i in works.tolist() if i not in supplies])
    new = np.full(len(names), -1, np.int64)
    new[order] = np.arange(len(order))
    kinds = ["np"[t] for t in drawn.type.tolist()]
    arrays = {"type": drawn.type, "strength": np.array([strength(k, w, l) for k, w, l in zip(kinds, drawn.width.tolist(), drawn.length.tolist())], np.uint8),
              "gate": new[drawn.gate].astype(np.int32), "source": new[drawn.source].astype(np.int32), "drain": new[drawn.drain].astype(np.int32),
              "width": drawn.width.astype(np.uint16), "length": drawn.length.astype(np.uint16), "cap": drawn.cap[order].astype(np.float32)}
    return [str(names[i]) for i in order], arrays


def wanted_circuit(folder, program):
    """The transistors of the schematic, with the program: names and arrays."""
    with open(os.path.join(folder, "netlist.json")) as f:
        netlist = json.load(f)
    with open(program) as f:
        image = json.load(f)
    return netlist, *flatten.flatten(netlist, image["rom"], image["tables"])


def main(folder, program):
    start = time.time()
    say = lambda text: print(f"{time.time() - start:5.0f} s: {text}", flush=True)
    boxes, texts = read_boxes(os.path.join(folder, "glass.oas"))
    say(f"{sum(map(len, boxes.values()))} rectangles read")
    drawn = extract(boxes, sheet_size(boxes))
    say(f"{len(drawn.type)} gate areas, {len(drawn.cap) - 1} nets")
    netlist, wanted_names, wanted = wanted_circuit(folder, program)
    result = match(Circuit.of(drawn._asdict(), len(drawn.cap)), Circuit.of(wanted, len(wanted_names)), wanted_names, drawn)
    say(result.summary)
    for line in result.differences[:40]:
        print("  ", line)
    if result.differences:
        return 1
    names, arrays = simulator_file(drawn, result.names)
    path = os.path.join(folder, "extracted.tnet")
    nets, transistors = flatten.write(path, names, arrays, ports={p: names.index(netlist["nets"][n]) for p, n in netlist["ports"].items()})
    np.savez_compressed(os.path.join(folder, "extracted.npz"), box=drawn.box)
    kinds = np.bincount(arrays["strength"], minlength=4)[1:]
    say(f"{path}: {transistors} transistors ({kinds[0]} weak, {kinds[1]} access, {kinds[2]} ordinary), {nets} nets, {arrays['cap'][2:].sum() / 1000:.0f} pF without the supplies")
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("program")
    p.add_argument("--build", default=BUILD)
    a = p.parse_args()
    sys.exit(main(a.build, a.program))
