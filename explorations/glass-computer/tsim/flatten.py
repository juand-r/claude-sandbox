"""Writes the transistor netlist of the schematic (docs/ARCHITECTURE.md, section 7.4).

    python tsim/flatten.py [program.json]     build/netlist.json -> build/schematic.tnet, .tnet.json

Every cell and every memory block is replaced by its transistors from hw/cells.py
and hw/macros.py. The program image decides which transistors the program and table
memories have. Without one they are empty.

Net numbers 0 .. n-1 are those of build/netlist.json. Nets inside cells and memory
blocks follow, named "<cell>.<node>" and "<block>.<node>".

There is no layout here, so capacitances are estimates: gates and diffusions from
the transistor sizes, wires from the size of the memory blocks and from the number
of connections. The netlist extracted from the layout has measured ones.
"""
import json
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "..", "build")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "hw")]
from cells import CELLS, GND, LG, VDD, fets  # noqa: E402
from macros import RAM_COLS, RAM_ROWS, ROM_ROWS, ram_block, rom_bank  # noqa: E402
from process import diffusion_ff, gate_ff, strength, wire_ff  # noqa: E402

MAGIC, VERSION = 0x54454E31, 1

# Drawn length of a source or drain region per transistor: half of the 6 lambda between
# two gates with a contact between them, half of the 3 lambda without a contact.
CONTACTED, STACKED = 3, 1.5

# Length of ordinary wires in lambda: a start, plus something for every connection.
WIRE_START, WIRE_PER_PIN = 100, 100
STACK_WIRE = 0                             # nets inside a transistor stack have no wire

# Wires of the memory blocks in lambda (cell sizes from the floorplan, section 5).
ROM_CELL, RAM_W, RAM_H, DECODER = 8, 26, 52, 200
ROM_WIRES = {"r": ("poly", 32 * ROM_CELL + DECODER), "bl": ("m2", ROM_ROWS * ROM_CELL),
             "at": ("m2", ROM_ROWS * ROM_CELL), "ac": ("m2", ROM_ROWS * ROM_CELL),
             "dis": ("m2", ROM_ROWS * ROM_CELL), "en": ("m1", 32 * ROM_CELL),
             "gbl": ("m3", 32 * ROM_CELL + DECODER)}


def ram_wires(rows, cols):
    wide, high = cols * RAM_W, rows * RAM_H
    return {"r": ("m1", DECODER), "rn": ("m1", 40), "wl": ("m3", wide), "bl": ("m2", high), "blb": ("m2", high),
            "at": ("m2", high), "ac": ("m2", high), "dis": ("m2", high), "q": ("m1", 40), "qb": ("m1", 40),
            "x": ("m1", 100), "ws": ("m3", 32 * RAM_W), "we": ("m3", 8 * RAM_W),
            "d": ("m3", wide), "dn": ("m3", wide), "rdl": ("m3", wide), "wa": ("m1", 0), "wb": ("m1", 0), "xa": ("m1", 0)}


class Flat:
    """Transistors and nets, collected piece by piece."""

    def __init__(self, names):
        assert names[0] == GND and names[1] == VDD, "nets 0 and 1 must be gnd and vdd"
        self.names = list(names)
        self.ids = {n: i for i, n in enumerate(names)}
        assert len(self.ids) == len(names), "two nets have the same name"
        self.fets = []                     # (kind, gate, source, drain, w, l)
        self.wire = {}                     # net -> fF, where the length is known
        self.pins = np.zeros(len(names), int)

    def net(self, name):
        if name not in self.ids:
            self.ids[name] = len(self.names)
            self.names.append(name)
        return self.ids[name]

    def add(self, prefix, transistors, pins):
        """Adds the transistors of one cell or block. pins: local name -> net number."""
        local = {GND: 0, VDD: 1, **pins}
        for f in transistors:
            for n in (f.g, f.s, f.d):
                if n not in local:
                    local[n] = self.net(f"{prefix}.{n}")
            self.fets.append((f.kind, local[f.g], local[f.s], local[f.d], f.w, f.l))
        return local

    def add_wires(self, local, lengths):
        for name, net in local.items():
            if net > 1:
                layer, length = lengths[re.match(r"\w+", name).group()]
                self.wire[net] = self.wire.get(net, 0) + wire_ff(layer, length)

    def arrays(self):
        kind, g, s, d, w, l = zip(*self.fets)
        a = {"type": np.array([k == "p" for k in kind], np.uint8),
             "strength": np.array([strength(k, x, y) for k, x, y in zip(kind, w, l)], np.uint8)}
        for name, column in (("gate", g), ("source", s), ("drain", d)):
            a[name] = np.array(column, np.int32)
        a["width"], a["length"] = np.array(w, np.uint16), np.array(l, np.uint16)
        a["cap"] = self.capacitance(a)
        return a

    def capacitance(self, a):
        n = len(self.names)
        cap = np.zeros(n)
        ends = np.concatenate([a["source"], a["drain"]])
        end_type, end_width = np.tile(a["type"], 2), np.tile(a["width"], 2)
        gates = np.bincount(a["gate"], minlength=n)
        touches = [np.bincount(ends[end_type == t], minlength=n) for t in (0, 1)]
        stack = (gates == 0) & ((touches[0] == 0) | (touches[1] == 0))
        for t, kind in enumerate("np"):
            of_kind = a["type"] == t
            size = gate_ff(kind, a["width"][of_kind].astype(float), a["length"][of_kind])
            np.add.at(cap, a["gate"][of_kind], size)
            at, w = ends[end_type == t], end_width[end_type == t].astype(float)
            long = np.where(stack[at], STACKED, CONTACTED)
            np.add.at(cap, at, diffusion_ff(kind, w * long, 2 * long, w))
        pins = np.zeros(n, int)
        pins[:len(self.pins)] = self.pins
        cap += wire_ff("m2", WIRE_START * (pins > 0) + WIRE_PER_PIN * pins)
        for net, ff in self.wire.items():
            cap[net] += ff
        return cap.astype(np.float32)


class Schematic:
    """Where the transistors of the parts come from. For the memory blocks also the names of
    the pins. tests/tsim/drawn.py has another one, which takes them from the drawings."""
    cell, ram, rom = staticmethod(fets), staticmethod(ram_block), staticmethod(rom_bank)


def flatten(netlist, rom=(), tables=(), parts=Schematic):
    """Returns (names, arrays) for a netlist as in section 7.2 and the two memory contents."""
    flat = Flat(netlist["nets"])
    transistors_of = {kind: parts.cell(CELLS[kind]) for kind in {c[1] for c in netlist["cells"]}}
    for name, kind, pins, *_ in netlist["cells"]:
        order = CELLS[kind].pins
        assert len(order) == len(pins), f"{name} ({kind}) has {len(pins)} pins instead of {len(order)}"
        flat.add(name, transistors_of[kind], dict(zip(order, pins)))
        np.add.at(flat.pins, pins, 1)
    for m in netlist["macros"]:
        name = m["name"]
        if m["kind"] == "ram":
            rows, cols = m.get("rows", RAM_ROWS), m.get("cols", RAM_COLS)      # the tests also use small ones
            transistors, order = parts.ram(rows, cols)
            lengths = ram_wires(rows, cols)
        else:
            memory, bank = (tables, name[3:]) if name.startswith("tab") else (rom, name[3:])
            start = int(bank) * ROM_ROWS
            words = list(memory[start:start + ROM_ROWS])
            transistors, order = parts.rom(words + [0] * (ROM_ROWS - len(words)))
            lengths = ROM_WIRES
        assert set(order) == set(m["pins"]), f"{name}: wrong pins {set(order) ^ set(m['pins'])}"
        flat.add_wires(flat.add(name, transistors, m["pins"]), lengths)
    return flat.names, flat.arrays()


def write(path, names, arrays, **more):
    """Writes <path> and <path>.json. `more` goes into the JSON next to the net names."""
    nets, transistors = len(names), len(arrays["type"])
    assert len(arrays["cap"]) == nets
    with open(path, "wb") as f:
        f.write(encode(arrays))
    with open(path + ".json", "w") as f:
        json.dump({"nets": list(names), **more}, f)
    return nets, transistors


def encode(arrays):
    out = struct.pack("<4I", MAGIC, VERSION, len(arrays["cap"]), len(arrays["type"]))
    out += arrays["type"].astype(np.uint8).tobytes() + arrays["strength"].astype(np.uint8).tobytes()
    out += bytes(-len(out) % 4)
    for name in ("gate", "source", "drain"):
        out += arrays[name].astype("<i4").tobytes()
    out += arrays["width"].astype("<u2").tobytes() + arrays["length"].astype("<u2").tobytes()
    return out + arrays["cap"].astype("<f4").tobytes()


def read(path):
    """Reads a transistor netlist back: (names, arrays)."""
    data = open(path, "rb").read()
    magic, version, nets, n = struct.unpack_from("<4I", data)
    assert (magic, version) == (MAGIC, VERSION), f"{path} is not a transistor netlist"
    at, arrays = 16, {}
    for name, kind, count in (("type", "u1", n), ("strength", "u1", n), ("gate", "<i4", n), ("source", "<i4", n),
                              ("drain", "<i4", n), ("width", "<u2", n), ("length", "<u2", n), ("cap", "<f4", nets)):
        at += -at % 4 if name == "gate" else 0
        arrays[name] = np.frombuffer(data, kind, count, at)
        at += arrays[name].nbytes
    assert at == len(data), f"{path} has {len(data) - at} bytes too many"
    return json.load(open(path + ".json"))["nets"], arrays


def main():
    netlist = json.load(open(os.path.join(BUILD, "netlist.json")))
    image = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {"rom": [], "tables": []}
    names, arrays = flatten(netlist, image["rom"], image["tables"])
    path = os.path.join(BUILD, "schematic.tnet")
    nets, transistors = write(path, names, arrays, ports=netlist["ports"])
    kinds = np.bincount(arrays["strength"], minlength=4)[1:]
    print(f"{path}: {transistors} transistors ({kinds[0]} weak, {kinds[1]} access, {kinds[2]} ordinary), {nets} nets, "
          f"{arrays['cap'].sum() / 1000:.0f} pF in all")


if __name__ == "__main__":
    main()
