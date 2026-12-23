"""A small netlist library: nets, buses, cells, and helpers that make a row of
gates, one per bit.

A net is a number, its position in Netlist.nets. A Bus maps bit numbers to nets,
so a bit keeps its number when only a part of a word is used. Gates are made
through a Unit, which is one block of the chip. Every gate drives a net of its
own and has the same name as that net.

    u = c.unit("adder", "Adder", "Adds two numbers ...")
    half = u.make("XOR2", ".half", "sum of the two bits without the carry", a, b)

makes 32 cells `adder.half[0]` to `adder.half[31]` when a and b are 32 bits wide.
A name that starts with a dot belongs to the unit; the buses with fixed names in
docs/ARCHITECTURE.md (`pc`, `ir`, `sum`, ...) are written without one.

Every group of nets has a description in plain English. The page shows it.
"""
import json
import os
from collections import Counter, defaultdict

from cells import CELLS, fets

GND, VDD = 0, 1                # net numbers of the two supplies
BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build")

# Fan-out limits. An ordinary gate may drive 12 gate inputs, a cell with four
# times the transistors 16. The second pair counts transistor width instead of
# pins (one unit is the input of an inverter), per unit of drive.
MAX_PINS = {False: 12, True: 16}
MAX_LOAD_PER_DRIVE = 12
STRONG = {"INV4": 4, "BUF4": 4}
UNIT_INPUT = 24                # gate width of an inverter input: 8 + 16


class Bus(dict):
    """Bit number -> net."""

    def part(self, low, high):
        """Bits low to high, both included, under their old numbers."""
        return Bus({i: self[i] for i in range(low, high + 1)})

    def moved(self, by):
        """The same nets, each under its old bit number plus `by`."""
        return Bus({i + by: n for i, n in self.items()})


def codes(true, opposite, numbers):
    """Inputs for a decoder. One bus per address bit: gate number r gets the true
    line where bit k of r is one and the opposite line where it is zero, so all
    inputs of gate r are high when the address equals r."""
    return [Bus({r: (true if (r >> pos) & 1 else opposite)[k] for r in numbers})
            for pos, k in enumerate(sorted(true))]


class Netlist:
    def __init__(self):
        self.nets = ["gnd", "vdd"]
        self.number = {"gnd": GND, "vdd": VDD}
        self.cells = []        # (name, type, nets in the order of Cell.pins, unit, bit)
        self.macros = []
        self.ports = {}
        self.buses = []
        self.units = []

    def net(self, name):
        if name in self.number:
            raise ValueError(f"two nets are called {name}")
        self.number[name] = len(self.nets)
        self.nets.append(name)
        return self.number[name]

    def port(self, name):
        self.ports[name] = self.net(name)
        return self.ports[name]

    def bus(self, name, nets, unit, desc):
        """Describe a group of nets. nets is a Bus or a single net."""
        if not desc:
            raise ValueError(f"{name} has no description")
        if any(b["name"] == name for b in self.buses):
            raise ValueError(f"two buses are called {name}")
        nets = nets if isinstance(nets, Bus) else Bus({0: nets})
        width = max(nets) + 1
        self.buses.append({"name": name, "width": width, "unit": unit, "desc": desc,
                           "nets": [nets.get(i, GND) for i in range(width)]})

    def macro(self, name, kind, pins):
        self.macros.append({"name": name, "kind": kind, "pins": pins})

    def unit(self, name, title, desc):
        self.units.append({"id": name, "title": title, "desc": desc})
        return Unit(self, name)

    # ------------------------------------------------------------------ output

    def as_dict(self):
        return {"nets": self.nets, "cells": [list(c) for c in self.cells], "macros": self.macros,
                "ports": self.ports, "buses": self.buses, "units": self.units}

    def write(self, path):
        with open(path, "w") as f:
            f.write(dumps(self.as_dict()))


class Unit:
    """Makes the cells of one block of the chip."""

    def __init__(self, netlist, name):
        self.c, self.name = netlist, name

    def _full(self, name):
        return self.name + name if name.startswith(".") else name

    def wire(self, name, desc):
        """A single net that something else will drive."""
        n = self.c.net(self._full(name))
        self.c.bus(self._full(name), n, self.name, desc)
        return n

    def wires(self, name, bits, desc, known={}):
        """A bus that something else will drive. `known` gives bits of the bus that
        are nets made earlier."""
        full = self._full(name)
        bus = Bus({i: self.c.net(f"{full}[{i}]") for i in bits})
        whole = Bus(sorted({**known, **bus}.items()))
        self.c.bus(full, whole, self.name, desc)
        return whole

    def state(self, name, bits, desc):
        """Output nets of flip-flops that will be made later, and their opposites.
        A single flip-flop if bits is None."""
        def nets(name, desc):
            return self.wire(name, desc) if bits is None else self.wires(name, bits, desc)
        return nets(name, desc), nets(name + "_n", "opposite of " + self._full(name))

    def alias(self, name, nets, desc):
        """A second name for nets that exist already."""
        self.c.bus(self._full(name), nets, self.name, desc)
        return nets

    def place(self, kind, name, nets, bit=-1):
        """One cell with an explicit name and all its nets in pin order."""
        if len(nets) != len(CELLS[kind].pins):
            raise ValueError(f"{name}: {kind} has {len(CELLS[kind].pins)} pins, got {len(nets)}")
        self.c.cells.append((self._full(name), kind, list(nets), self.name, bit))

    def drive(self, kind, out, *inputs, row=0, bit=None):
        """Gates that drive nets made before with wire or wires.

        One gate if `out` is a single net, else one per bit of `out`; an input
        that is a single net then goes to every gate. A gate for bit i belongs to
        row i + row of the datapath, or to `bit` if that is given.
        """
        outs = out if isinstance(out, tuple) else (out,)
        if isinstance(outs[0], Bus):
            for i in outs[0]:
                pins = [x[i] if isinstance(x, Bus) else x for x in inputs] + [o[i] for o in outs]
                self.place(kind, self.c.nets[outs[0][i]], pins, i + row if bit is None else bit)
        else:
            self.place(kind, self.c.nets[outs[0]], [*inputs, *outs], -1 if bit is None else bit)
        return out

    def make(self, kind, name, desc, *inputs, row=0, bit=None):
        """Like drive, but makes the output nets too, and returns them. Cells with
        an opposite output (flip-flops and latches) return two buses."""
        rows = [x for x in inputs if isinstance(x, Bus)]
        if any(set(x) != set(rows[0]) for x in rows):
            raise ValueError(f"{name}: the inputs have different bits")

        def new(name, desc):
            return self.wires(name, sorted(rows[0]), desc) if rows else self.wire(name, desc)
        out = new(name, desc)
        if len(CELLS[kind].outputs) == 2:
            out = (out, new(name + "_n", "opposite of " + self._full(name)))
        return self.drive(kind, out, *inputs, row=row, bit=bit)

    def copies(self, name, desc, net, bits, each=16, kind="BUF4"):
        """Strong copies of a net that has many gates to drive, one copy for every
        `each` of them. Returns a bus that gives every bit its copy."""
        bits = list(bits)
        count = -(-len(bits) // each)
        copy = self.make(kind, name, desc, Bus({k: net for k in range(count)}), bit=-1)
        return Bus({b: copy[k // each] for k, b in enumerate(bits)})

    def shared(self, name, bits, desc):
        """Shared lines: a weak pull-up holds each one high until a cell or a
        memory block pulls it low."""
        lines = self.wires(name, bits, desc)
        for i, n in lines.items():
            self.place("LOAD", f"{name}_load[{i}]", [n], i)
        return lines


def dumps(d):
    """JSON with one list entry per line, so that a person can read it."""
    def items(v):
        return "[\n" + ",\n".join(json.dumps(x) for x in v) + "\n]"
    return "{" + ",\n".join(f'"{k}": {items(v) if isinstance(v, list) else json.dumps(v)}' for k, v in d.items()) + "}\n"


def load(path=os.path.join(BUILD, "netlist.json")):
    with open(path) as f:
        return json.load(f)


# ---------------------------------------------------------------------- checks

def pin_load():
    """Load of every cell pin in units of an inverter input."""
    out = {}
    for kind, cell in CELLS.items():
        widths = Counter()
        for f in fets(cell):
            widths[f.g] += f.w
        out[kind] = {p: widths[p] / UNIT_INPUT for p in cell.inputs}
    return out


def links(d):
    """What the combinational cells and the memory blocks need and what they drive:
    ("cell" or "macro", number) -> (input nets, output nets). Flip-flops are left out,
    signals start and end there. Latches are open when values are settled."""
    out = {}
    for k, (name, kind, nets, _, _) in enumerate(d["cells"]):
        cell = CELLS[kind]
        if kind in ("LOAD", "DFF"):
            continue
        pins = dict(zip(cell.pins, nets))
        inputs = [pins["RA"], pins["RB"]] if kind == "REGBIT" else [pins["D"]] if kind == "LAT" else [pins[p] for p in cell.inputs]
        out["cell", k] = (inputs, [pins[p] for p in cell.outputs + cell.inout])
    for k, m in enumerate(d["macros"]):
        lines = "gbl" if m["kind"] == "rom" else "rdl"
        out["macro", k] = ([n for p, n in m["pins"].items() if not p.startswith(lines)],
                           [n for p, n in m["pins"].items() if p.startswith(lines)])
    return out


def order(d):
    """Combinational cells and memory blocks in an order in which every one comes
    after its inputs. Raises if there is a loop."""
    drivers, uses, waiting = links(d), defaultdict(list), {}
    pending = Counter()        # how many drivers of a net have not been placed yet
    for inputs, outputs in drivers.values():
        for n in outputs:
            pending[n] += 1
    for key, (inputs, _) in drivers.items():
        blocked = {n for n in inputs if pending[n]}
        waiting[key] = len(blocked)
        for n in blocked:
            uses[n].append(key)
    ready, done = [k for k, w in waiting.items() if w == 0], []
    while ready:
        key = ready.pop()
        done.append(key)
        for n in drivers[key][1]:
            pending[n] -= 1
            if pending[n] == 0:
                for user in uses[n]:
                    waiting[user] -= 1
                    if waiting[user] == 0:
                        ready.append(user)
    if len(done) != len(drivers):
        stuck = [d["cells"][k[1]][0] if k[0] == "cell" else d["macros"][k[1]]["name"] for k, w in waiting.items() if w]
        raise ValueError(f"loop through {len(stuck)} cells, among them {stuck[:8]}")
    return done


def longest_chain(d):
    """The longest way of a signal in one clock cycle: names of the cells and memory
    blocks that it goes through."""
    needs, chain = links(d), defaultdict(list)         # net -> longest chain that ends there
    for what, k in order(d):
        inputs, outputs = needs[what, k]
        name = d["cells"][k][0] if what == "cell" else d["macros"][k]["name"]
        here = max((chain[n] for n in inputs), key=len, default=[]) + [name]
        for n in outputs:
            chain[n] = max(chain[n], here, key=len)
    return max(chain.values(), key=len)


def problems(d):
    """Everything that breaks a rule of docs/ARCHITECTURE.md, as a list of texts."""
    out, names = [], d["nets"]
    driver, pulls, loads = defaultdict(list), defaultdict(list), defaultdict(list)
    holders = Counter()
    weight = pin_load()
    for port, n in d["ports"].items():
        if port not in ("spk", "halted", "fault"):
            driver[n].append("pad " + port)
        else:
            loads[n].append(("pad", 1))
    for name, kind, nets, unit, bit in d["cells"]:
        cell = CELLS[kind]
        for pin, n in zip(cell.pins, nets):
            if n in (GND, VDD):
                out.append(f"{name}.{pin} is tied to a supply")
            if pin in cell.inputs:
                loads[n].append((kind, weight[kind][pin]))
            elif pin in cell.outputs:
                driver[n].append((name, kind))
            elif kind == "LOAD":
                holders[n] += 1
            else:
                pulls[n].append(name)
    for m in d["macros"]:
        for pin, n in m["pins"].items():
            if pin.startswith(("gbl", "rdl")):
                pulls[n].append(m["name"])
            else:
                loads[n].append(("macro", 0))

    for n in range(2, len(names)):
        if pulls[n] or holders[n]:
            if holders[n] != 1 or not pulls[n] or driver[n]:
                out.append(f"shared line {names[n]}: {holders[n]} pull-ups, {len(pulls[n])} cells pull, {len(driver[n])} drivers")
        elif len(driver[n]) != 1:
            out.append(f"{names[n]} has {len(driver[n])} drivers")
        if not loads[n] and not names[n].split("[")[0].endswith("_n"):
            out.append(f"{names[n]} drives nothing")
        kind = driver[n][0][1] if driver[n] and isinstance(driver[n][0], tuple) else None
        if kind is None:
            continue           # pads and shared lines have no ordinary driver
        strong = kind in STRONG
        # A register bit loads its select lines with one small transistor per
        # port; only the width counts there. Memory pins are left out: their
        # lines have their own drivers.
        pins = [k for k, _ in loads[n] if k not in ("REGBIT", "macro", "pad")]
        width = sum(w for _, w in loads[n]) / STRONG.get(kind, 1)
        if len(pins) > MAX_PINS[strong] or width > MAX_LOAD_PER_DRIVE:
            out.append(f"{names[n]} ({kind}) drives {len(pins)} pins, {width:.1f} units of load per unit of drive")

    count = Counter(names)
    out += [f"two nets are called {n}" for n, k in count.items() if k > 1]
    count = Counter(c[0] for c in d["cells"])
    out += [f"two cells are called {n}" for n, k in count.items() if k > 1]
    units = {u["id"] for u in d["units"]}
    out += [f"{c[0]} belongs to no unit" for c in d["cells"] if c[3] not in units]
    described = {n for b in d["buses"] for n in b["nets"]}
    out += [f"{names[n]} is in no bus" for n in range(2, len(names)) if n not in described]
    order(d)                   # raises when there is a loop
    return out


def transistors(kind):
    return len(fets(CELLS[kind]))


def report(d):
    """Cell and transistor counts by unit."""
    by_unit = defaultdict(Counter)
    for _, kind, _, unit, _ in d["cells"]:
        by_unit[unit][kind] += 1
    lines = [f"{'unit':12s} {'cells':>6s} {'transistors':>12s}   cells by type"]
    for u in d["units"]:
        kinds = by_unit[u["id"]]
        lines.append(f"{u['id']:12s} {sum(kinds.values()):6d} {sum(transistors(k) * n for k, n in kinds.items()):12d}   "
                     + ", ".join(f"{n} {k}" for k, n in kinds.most_common()))
    total = Counter(c[1] for c in d["cells"])
    lines.append(f"{'all':12s} {sum(total.values()):6d} {sum(transistors(k) * n for k, n in total.items()):12d}")
    return "\n".join(lines)
