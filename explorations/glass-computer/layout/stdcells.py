"""The standard cells: from a plan to shapes, and the abstract for placer and router.

    cell_shapes("NAND2")  -> (width, shapes)      shapes as in shapes.py
    abstract()            -> {"NAND2": {"w", "pins", "m2"}, ...}

    python layout/stdcells.py                     checks every cell and writes the key
                                                  "cells" of build/abstract.json
    python layout/stdcells.py pictures FOLDER     the same, and a picture of every cell

A cell is drawn from a plan (stdcells_plans.py), which says no more than a stick
diagram does: the order of sources, gates and drains in the two rows, the paths
of the metal wires, and where the contacts are. Everything else follows from the
frame, which is the same for every cell (see layout/README.md):

    y = 76 to 84   vdd rail, over a strip of n-well contacts
    y = 58 to 74   PMOS row, contacts at 62 and 70
    y = 20 to 52   five tracks, 8 apart, for metal 1 and for contacts on gates
    y =  6 to 14   NMOS row, contacts at 10
    y = -4 to  4   gnd rail, over a strip of substrate contacts

    x = 8, 16, ...     gates
    x = 4, 12, ...     sources and drains; these are also the router's columns

No two rectangles of a cell overlap in the same layer; they only touch. So a page
may draw them half transparent.
"""
import functools
import json
import os
import sys
from collections import defaultdict

import klayout.db as kdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "hw")]
from cells import CELLS, GND, LG, VDD, WN, WP, fets                              # noqa: E402
from check import drc, lvs                                                       # noqa: E402
from rules import CONT_SIZE, GATE_END, GRID, LAYERS, METAL_SPACE, ROW_H, WIRE     # noqa: E402
from shapes import finger, rect, render, square, stack, wire                     # noqa: E402
from stdcells_plans import PLANS, Plan                                           # noqa: E402

ABSTRACT = os.path.join(HERE, "..", "build", "abstract.json")

HALF = GRID // 2
RAIL = 4                                   # half the height of a supply rail
ROW = {"n": (6, 14), "p": (58, 74)}        # bottom and top of the transistors of each row
N_CONT, P_CONT, P_CONT_2 = 10, 70, 62      # contacts of the sources: every one, and a second one where there is room
WELL = (48, ROW_H + 6)                     # bottom and top of the n-well
WELL_SIDE = 4                              # the n-well reaches this far into the neighbours
assert ROW["n"][1] - ROW["n"][0] == WN and ROW["p"][1] - ROW["p"][0] == WP

# Cells without transistors that close the gaps in a row: rails, taps and well go on.
FILLS = {f"FILL{w}": Plan(w=w) for w in (GRID, 2 * GRID)}


# ---- from a plan to shapes --------------------------------------------------------

def points(text):
    """'4,10 12,10' -> [(4, 10), (12, 10)]"""
    return [tuple(map(int, p.split(","))) for p in text.split()]


def frame(w):
    """What every cell has: the rails with a strip of taps under each, and the n-well."""
    out = [rect("nwell", -WELL_SIDE, WELL[0], w + WELL_SIDE, WELL[1])]
    for tap, y, node in (("ptap", 0, GND), ("ntap", ROW_H, VDD)):
        out += [rect("m1", 0, y - RAIL, w, y + RAIL, node), rect(tap, 0, y - WIRE // 2, w, y + WIRE // 2, node)]
        out += [square("cont", x, y, CONT_SIZE, node) for x in range(HALF, w, GRID)]
    return out


def transistors(plan):
    """[(kind, x, y0, y1, gate, left, right, l)]: those of the two rows, and the unusual ones."""
    out = list(plan.fets)
    for kind, row in (("n", plan.n), ("p", plan.p)):
        words = row.split()
        for i, gate in enumerate(words[1::2]):
            if gate != "-":
                out.append((kind, GRID * (i + 1), *ROW[kind], gate, words[2 * i], words[2 * i + 2], LG))
    return out


def supply(plan):
    """Sources to the rails, and one piece of diffusion across a gap between equal nodes."""
    out = []
    for kind, row, node in (("n", plan.n, GND), ("p", plan.p, VDD)):
        words = row.split()
        for i, name in enumerate(words[::2]):
            x = HALF + GRID * i
            if name == node and kind == "n":
                out += stack("ndiff", "m1", x, N_CONT, node) + [rect("m1", x - 2, 0, x + 2, N_CONT + 2, node)]
            elif name == node:
                near = METAL_SPACE["m1"]
                box = rect("m1", x - 2 - near, P_CONT_2 - 2 - near, x + 2 + near, P_CONT_2 + 2 + near)
                room = not any(overlap(box, s) for n, paths in plan.m1.items() if n != node for s in metal("m1", paths, n))
                for y in (P_CONT, P_CONT_2)[:1 + room]:
                    out += stack("pdiff", "m1", x, y, node) + [rect("m1", x - 2, y - 2, x + 2, ROW_H, node)]
            if i and words[2 * i - 1] == "-" and words[2 * i - 2] == name:
                out.append(rect(kind + "diff", x - GRID - 2, ROW[kind][0], x + 2, ROW[kind][1], name))
    return out


def overlap(a, b):
    return a[0] == b[0] and a[1] < b[3] and b[1] < a[3] and a[2] < b[4] and b[2] < a[4]


def metal(layer, paths, node):
    return [s for p in paths for s in wire(layer, points(p), node)]


def gates_and_contacts(plan, fingers):
    """Contacts with their pads, and the poly that joins gates to each other and to their contacts.

    A gate column is one straight piece of poly. It reaches from its lowest to its
    highest transistor, contact or bar.
    """
    out, heights = [], defaultdict(list)                   # (x of a column, node) -> heights its poly must reach
    for kind, x, y0, y1, gate, _, _, l in fingers:
        if l == LG:                                        # a longer gate is not a column: it draws its own poly
            heights[x, gate] += [y0 - GATE_END, y1 + GATE_END]
    for node, bars in plan.bars.items():
        for (x0, y), (x1, _) in map(points, bars):
            out.append(rect("poly", x0 - LG // 2, y - 2, x1 + LG // 2, y + 2, node))
            for x in (x0, x1):
                heights[x, node].append(y)
    for node, text in plan.cont.items():
        columns = [x for x, n in heights if n == node]
        for x, y in points(text):
            row = [k for k in "np" if ROW[k][0] < y < ROW[k][1]]
            out += stack(row[0] + "diff" if row else "poly", "m1", x, y, node)
            if not row and columns:                        # on poly: joined to the nearest column of its node
                column = min(columns, key=lambda c: abs(c - x))
                heights[column, node].append(y)
                out.append(rect("poly", min(x - 2, column - 1), y - 2, max(x + 2, column + 1), y + 2, node))
    return out + [rect("poly", x - LG // 2, min(ys), x + LG // 2, max(ys), n) for (x, n), ys in heights.items()]


def disjoint(shapes):
    """The same area in rectangles that do not overlap, as few as cutting one way or the other gives."""
    groups = defaultdict(kdb.Region)
    for layer, x0, y0, x1, y1, node in shapes:
        groups[layer, node].insert(kdb.Box(x0, y0, x1, y1))
    out = []
    for (layer, node), region in groups.items():
        for piece in region.merged().each():
            cuts = [kdb.Region(piece).decompose_trapezoids_to_region(way)
                    for way in (kdb.Polygon.TD_htrapezoids, kdb.Polygon.TD_vtrapezoids)]
            for p in min(cuts, key=lambda c: c.count()).each():
                b = p.bbox()
                assert p.is_box(), f"{layer} of {node} is not made of rectangles"
                out.append(rect(layer, b.left, b.bottom, b.right, b.top, node))
    return sorted(out, key=lambda s: (LAYERS.index(s[0]), str(s[5]), s[1:5]))


@functools.cache
def _drawn(name):
    plan = PLANS.get(name) or FILLS[name]
    fingers = transistors(plan)
    out = frame(plan.w) + supply(plan) + gates_and_contacts(plan, fingers)
    for kind, x, y0, y1, gate, left, right, l in fingers:
        out += finger(kind, x, y0, y1, gate, left, right, l)
    for node, paths in plan.m1.items():
        out += metal("m1", paths, node)
    for node, paths in plan.m2.items():
        out += metal("m2", paths, node)
        for x, y in (p for path in paths for p in (points(path)[0], points(path)[-1])):
            out += stack("m1", "m2", x, y, node)
    return plan.w, tuple(disjoint(out))


def cell_shapes(name):
    """(width, shapes) of a cell of hw/cells.py or of a fill cell, lower left corner at (0, 0)."""
    w, shapes = _drawn(name)
    return w, list(shapes)


NAMES = [*CELLS, *FILLS]


# ---- the abstract -----------------------------------------------------------------

def landings(name, pin):
    """Points of the routing grid where a via from metal 1 to metal 2 may land on the pin.

    The 4 x 4 pad of the via must lie on metal 1 of the pin, and its metal 2 must
    keep its distance from metal 2 inside the cell.
    """
    w, shapes = cell_shapes(name)
    region = lambda layer, node=None: kdb.Region([kdb.Box(*s[1:5]) for s in shapes if s[0] == layer and node in (None, s[5])])
    metal1, metal2 = region("m1", pin).merged(), region("m2").sized(METAL_SPACE["m2"])
    out = []
    for x in range(HALF, w, GRID):
        for y in range(HALF, ROW_H, GRID):
            pad = kdb.Region(kdb.Box(x - WIRE // 2, y - WIRE // 2, x + WIRE // 2, y + WIRE // 2))
            if (pad - metal1).is_empty() and (pad & metal2).is_empty():
                out.append([x, y])
    return out


def choose(pins):
    """One landing point for each pin, all in different columns, so that every pin can be reached at once.

    pins: name -> points. Returns name -> point, or None if there is no such choice.
    """
    columns = {}                                           # x -> pin

    def seat(pin, tried):
        for x in sorted({x for x, _ in pins[pin]} - tried):
            tried.add(x)
            if x not in columns or seat(columns[x], tried):
                columns[x] = pin
                return True
        return False

    if not all(seat(p, set()) for p in pins):
        return None
    middle = ROW_H // 2
    return {p: min((q for q in pins[p] if q[0] == x), key=lambda q: abs(q[1] - middle)) for x, p in columns.items()}


def abstract():
    out = {}
    for name in NAMES:
        w, shapes = cell_shapes(name)
        pins = CELLS[name].pins if name in CELLS else ()
        out[name] = {"w": w, "pins": {p: landings(name, p) for p in pins}, "m2": [list(s[1:5]) for s in shapes if s[0] == "m2"]}
    return out


# ---- command line -----------------------------------------------------------------

def problems(name):
    """Everything that is wrong with one cell by itself, as text."""
    _, shapes = cell_shapes(name)
    out = [str(v) for v in drc(shapes)]
    if name in CELLS:
        report = lvs(shapes, fets(CELLS[name]), CELLS[name].pins)
        out += [] if report.ok else [str(report)]
    return out


def main():
    cells, bad = abstract(), 0
    print("cell     width  transistors  rectangles  landing point chosen for each pin (and how many there are)")
    for name, a in cells.items():
        _, shapes = cell_shapes(name)
        found = problems(name)
        chosen = choose(a["pins"])
        if chosen is None:
            found.append("the pins cannot all be reached in different columns")
        count = len(fets(CELLS[name])) if name in CELLS else 0
        text = "  ".join(f"{p} {chosen[p][0]},{chosen[p][1]} ({len(a['pins'][p])})" for p in a["pins"]) if chosen else ""
        print(f"{name:8s} {a['w']:4d} {count:8d} {len(shapes):12d}    {text}" + ("    metal 2 inside" if a["m2"] else ""))
        for line in found:
            print("   ", line)
        bad += bool(found)
        if len(sys.argv) > 2 and sys.argv[1] == "pictures":
            os.makedirs(sys.argv[2], exist_ok=True)
            render(shapes, os.path.join(sys.argv[2], f"{name}.png"))
    if bad:
        sys.exit(f"{bad} cells are wrong; build/abstract.json was not touched")
    known = {}
    if os.path.exists(ABSTRACT):
        with open(ABSTRACT) as f:
            known = json.load(f)
    known.update(row_h=ROW_H, cells=cells)
    os.makedirs(os.path.dirname(ABSTRACT), exist_ok=True)
    fresh = f"{ABSTRACT}.{os.getpid()}"
    with open(fresh, "w") as f:
        json.dump(known, f, separators=(",", ":"))
    os.replace(fresh, ABSTRACT)                            # in one step: others read this file
    print(f"key cells of build/abstract.json written: {len(cells)} cells, no violations, all equal to hw/cells.py")


if __name__ == "__main__":
    main()
