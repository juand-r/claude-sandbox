"""The whole chip as one drawing, build/glass.oas, and its checks.

    .venv/bin/python layout/chip.py draw PROGRAM.json      puts the chip together and writes the file
    .venv/bin/python layout/chip.py check PROGRAM.json     reads the file: design rules, and comparison with the circuit
    .venv/bin/python layout/chip.py picture OUT.png [X0 Y0 X1 Y1]     a picture of the file, or of a part of it

PROGRAM.json is the compiled program (section 7.1 of docs/ARCHITECTURE.md). Its bits are
transistors in the memories, so another program is another chip.

What is put together, all from build/ (--build FOLDER takes another folder):

    placement.json     where each cell, memory and pad stands (pnr/place.py)
    routes.json        all wires, the supply and the pads (pnr/route.py)
    netlist.json       which cells there are, and the names of their nets (hw/glass.py)
    the drawings       stdcells.py, rom.py, ram.py

The drawing is a tree of KLayout cells. The top cell holds one copy of every gate, filler,
memory bank and the RAM, and the cell "wires", which is flat and holds everything that is
there only once. There are no net names in the file, only the names of the pads. The check
writes the other names in before it compares, see names().
"""
import argparse
import hashlib
import json
import os
import resource
import sys
import time

import klayout.db as kdb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
BUILD = os.path.join(ROOT, "build")
sys.path[:0] = [HERE, os.path.join(ROOT, "hw"), os.path.join(ROOT, "tsim")]
import ram                                                             # noqa: E402
import rom                                                             # noqa: E402
from cells import CELLS, GND, VDD, Fet                                 # noqa: E402
from check import drc, lvs                                             # noqa: E402
from flatten import flatten                                            # noqa: E402
from macros import ROM_ROWS                                            # noqa: E402
from rules import CONT_SIZE, LABEL_DATATYPE, LAYERS                    # noqa: E402
from shapes import draw, label, layer_info, new_layout, place, render, square     # noqa: E402
from stdcells import FILLS, cell_shapes                                # noqa: E402

MIRROR, FLIP = 1, 2                    # bits of an orientation in placement.json
PINS_AT = {0: "bottom", FLIP: "top"}   # the two forms of a ROM bank. In both, row 0 is at the top
TOP = "GLASS"
FILE = "glass.oas"


def load(folder, program):
    """Everything the chip is made of, as a dict."""
    out = {}
    for key, path in (("netlist", "netlist.json"), ("placement", "placement.json"), ("routes", "routes.json"), ("image", program)):
        with open(os.path.join(folder, path) if key != "image" else path) as f:
            out[key] = json.load(f)
    return out


# ---- putting it together ------------------------------------------------------------

def bank_words(image, name):
    """The 256 words of the bank romK or tabK. What the program does not fill is empty: no transistors."""
    memory = image["tables" if name.startswith("tab") else "rom"]
    start = int(name[3:]) * ROM_ROWS
    words = memory[start:start + ROM_ROWS]
    return words + [0] * (ROM_ROWS - len(words))


def fillers(width):
    """Cells that together close a gap of this width, the wide ones first."""
    out = []
    for name, plan in sorted(FILLS.items(), key=lambda f: -f[1].w):
        out += [(name, plan.w)] * (width // plan.w)
        width %= plan.w
    assert width == 0, f"no filler for the last {width} lambda of a gap"
    return out


def wire_shapes(routes):
    """Rectangles of the routed wires, of the supply and of the pads. Nets do not matter here."""
    out = set()
    for shapes in routes["nets"].values():
        out |= {tuple(r) for r in shapes["rects"]}
        out |= {square(cut, x, y, CONT_SIZE)[:5] for cut, x, y in shapes["vias"]}
    return [(*s, None) for s in sorted(out)]


def draw_chip(layout, netlist, placement, routes, image):
    """The chip as a new KLayout cell."""
    top, tiles = draw(layout, TOP, []), {}
    row_h = placement["row_h"]

    def gate(kind):
        """The drawing of a gate or filler, made when it is needed first."""
        if kind not in tiles:
            w, shapes = cell_shapes(kind)
            tiles[kind] = draw(layout, kind, shapes), w
        return tiles[kind]

    for name, kind, _, _, _ in netlist["cells"]:
        x, y, turn = placement["cells"][name]
        tile, w = gate(kind)
        place(top, tile, x, y, w, row_h, bool(turn & MIRROR), bool(turn & FLIP))
    for x, y, width, turn in placement["fill"]:
        for kind, w in fillers(width):
            place(top, gate(kind)[0], x, y, w, row_h, flipped=bool(turn & FLIP))
            x += w
    for m in netlist["macros"]:
        name = m["name"]
        x, y, turn = placement["macros"][name]
        if m["kind"] == "ram":
            assert turn == 0, "the RAM is drawn in one position only"
            block = ram.draw_ram(layout, name, m.get("rows", ram.RAM_ROWS), m.get("cols", ram.RAM_COLS))
        else:
            block = rom.draw_rom(layout, name, bank_words(image, name), PINS_AT[turn])
        place(top, block, x, y)
    place(top, draw(layout, "wires", wire_shapes(routes)), 0, 0)

    # The names inside the parts are those of the parts. On the chip only the pads have names.
    for layer in LAYERS:
        layout.clear_layer(layout.layer(layer_info(layer, label=True)))
    for name, (x, y, w, h) in placement["pads"].items():
        label(top, "m5", x + w // 2, y + h // 2, name)
    return top


# ---- names --------------------------------------------------------------------------

NAMED_ON = ("m1", "poly", "ndiff", "pdiff")        # where a node of a gate gets its name, best first


def cell_names(kind):
    """[(node, layer, x, y)]: one point on every node of a gate, except the supplies."""
    best = {}
    for layer, x0, y0, x1, y1, node in cell_shapes(kind)[1]:
        if node not in (None, GND, VDD) and layer in NAMED_ON:
            rank = NAMED_ON.index(layer)
            if node not in best or rank < best[node][0]:
                best[node] = rank, layer, (x0 + x1) // 2, (y0 + y1) // 2
    return [(node, *at) for node, (_, *at) in best.items()]


def names(netlist, placement):
    """[(layer, x, y, name)]: which net is where, according to netlist and placement.

    Every pin of every gate and memory is named by itself. If a wire is cut, the two pieces
    therefore claim the same name, and if two wires touch, one piece has two names. The nodes
    inside the parts are called "<cell>.<node>" and "<memory>.<node>", as in tsim/flatten.py.
    """
    out, nets, points = [], netlist["nets"], {}
    row_h = placement["row_h"]
    for name, kind, pins, _, _ in netlist["cells"]:
        if kind not in points:
            points[kind] = cell_shapes(kind)[0], cell_names(kind)
        w, nodes = points[kind]
        x, y, turn = placement["cells"][name]
        net = dict(zip(CELLS[kind].pins, (nets[p] for p in pins)))
        for node, layer, px, py in nodes:
            out.append((layer, x + (w - px if turn & MIRROR else px), y + (row_h - py if turn & FLIP else py),
                        net.get(node, f"{name}.{node}")))
    for m in netlist["macros"]:
        name = m["name"]
        x, y, turn = placement["macros"][name]
        net = {GND: GND, VDD: VDD, **{pin: nets[n] for pin, n in m["pins"].items()}}
        if m["kind"] == "ram":
            inside = ram.ram_names(m.get("rows", ram.RAM_ROWS), m.get("cols", ram.RAM_COLS))
        else:
            inside = rom.inner_labels() + [(*p, pin) for pin, at in rom.pins(PINS_AT[turn]).items() for p in at]
        out += [(layer, x + px, y + py, net.get(node, f"{name}.{node}")) for layer, px, py, node in inside]
    return out


def circuit(netlist, image):
    """The transistors that must be there, as a list of Fet: every gate and memory taken apart, with the program."""
    nets, a = flatten(netlist, image["rom"], image["tables"])
    kinds = ["np"[t] for t in a["type"].tolist()]
    ends = ([nets[n] for n in a[k].tolist()] for k in ("gate", "source", "drain"))
    return [Fet(*f) for f in zip(kinds, *ends, a["width"].tolist(), a["length"].tolist())]


def pads(netlist):
    return sorted(netlist["ports"])


# ---- the file -----------------------------------------------------------------------

def save(top, path):
    """Writes OASIS, which is a fraction of the size of GDS here, with the strongest compression."""
    options = kdb.SaveLayoutOptions()
    options.set_format_from_filename(path)
    options.oasis_compression_level = 10
    options.oasis_write_cblocks = True
    top.layout().write(path, options)


def read(path):
    """The top cell of a chip file."""
    layout = new_layout()
    layout.read(path)
    top = layout.top_cell()
    top._keep = layout                     # KLayout deletes a layout when only its cells are still in use
    return top


def fingerprint(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---- command line -------------------------------------------------------------------

def report(start, text):
    memory = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6             # Linux counts in kilobytes
    print(f"{time.time() - start:5.0f} s, {memory:.1f} GB: {text}", flush=True)


def do_draw(folder, program):
    start, parts = time.time(), load(folder, program)
    top = draw_chip(new_layout(), **parts)
    path = os.path.join(folder, FILE)
    save(top, path)
    b = top.bbox()
    report(start, f"{path}: {b.width()} x {b.height()} lambda, {sum(1 for _ in top.each_inst())} parts, {os.path.getsize(path)} bytes")


def do_check(folder, program):
    """Design rules and comparison. Writes what was found, and of which file, to glass.check.json."""
    start, parts = time.time(), load(folder, program)
    path = os.path.join(folder, FILE)
    top = read(path)
    violations = drc(top)
    report(start, f"{len(violations)} design rule violations")
    for v in violations[:100]:
        print("  ", v)
    wanted = circuit(parts["netlist"], parts["image"])
    for n in names(parts["netlist"], parts["placement"]):
        label(top, *n)
    result = lvs(top, wanted, pads(parts["netlist"]))
    report(start, str(result)[:8000])
    ok = result.ok and not violations
    with open(os.path.join(folder, "glass.check.json"), "w") as f:
        json.dump({"file": fingerprint(path), "ok": ok, "violations": [str(v) for v in violations], "differences": result.differences[:1000],
                   "gates_drawn": len(result.extraction.fets), "transistors_in_the_circuit": len(wanted), "nodes": len(result.extraction.nodes)}, f, indent=1)
    return ok


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("draw", "check", "picture"))
    p.add_argument("argument", nargs="+")
    p.add_argument("--build", default=BUILD)
    a = p.parse_args()
    if a.command == "picture":
        box = tuple(map(int, a.argument[1:])) or None
        render(read(os.path.join(a.build, FILE)), a.argument[0], box, names=False)
        return 0
    return 0 if {"draw": do_draw, "check": do_check}[a.command](a.build, a.argument[0]) in (None, True) else 1


if __name__ == "__main__":
    sys.exit(main())
