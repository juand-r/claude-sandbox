"""Checks on the wiring that the proof in prove.py rests on.

    .venv/bin/python formal/wiring.py        about a second

1. build/glass_netlist.v, which is proved, has the same cells and connections as
   build/netlist.json, from which the chip is drawn.
2. Every net has one driver. The exceptions are the shared lines: one weak pull-up, and
   otherwise only cells and memory blocks that pull down.
3. In each half of the clock cycle there is an order in which all values can be worked out
   one after the other, also through the storage that cut.py takes out. Without this,
   "what the signals settle to" would not be well defined, and cutting would hide it.
4. The lines that make storage change (clock pins, latch enables, word lines, the RAM's
   write enables) move at most once at an edge of the clock, however long each gate takes.
   So they have no glitches. This holds because every path from the clock to such a line
   pushes it the same way, and because nothing else that moves at this edge reaches it.

What is left are four races between a line that has to be quick and one that has to be
slow. They depend on real delays, so nothing here can prove them. The program counts the
gates on both sides.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from functools import cache
from graphlib import TopologicalSorter
from itertools import product

from cut import BUILD, HERE, INSTANCE, pins_of

sys.path.insert(0, str(HERE.parent / "hw"))
from cells import CELLS, logic  # noqa: E402

LOW, HIGH = "clock low", "clock high"
CLOCK, OTHER = "clk", "other"
REST, MOVED = "rest", "moved"
OUTPUT_PORTS = ("spk", "halted", "fault")
BLOCKS = {"rom": "gbl", "ram": "rdl"}        # memory blocks and the pins that they drive
SELECT = {"BA": "RA", "BB": "RB"}            # the pin of a register bit that puts it on a read line


class Circuit:
    """parts: name -> (type, {pin: net}). Pins of memory blocks are at[0], at[1], ..."""

    def __init__(self, parts, nets, ports):
        self.parts, self.ports = parts, ports
        self.nets = dict.fromkeys(["gnd", "vdd", *nets])          # a set, but with an order that is always the same
        self.drivers = defaultdict(list)                          # net -> (type, pin, pins) of what drives it
        for kind, pins in parts.values():
            for pin, net in pins.items():
                if net not in self.nets:
                    raise ValueError(f"{pin} of a {kind} is connected to {net}, which does not exist")
                if drives(kind, pin):
                    self.drivers[net].append((kind, pin, pins))


def drives(kind, pin):
    """Whether the pin puts a value on its net."""
    if kind in BLOCKS:
        return pin.startswith(BLOCKS[kind])
    return pin in CELLS[kind].outputs + CELLS[kind].inout


def from_json(path):
    data = json.loads(path.read_text())
    nets = data["nets"]
    named = [(name, kind, dict(zip(CELLS[kind].pins, [nets[n] for n in pins]))) for name, kind, pins, _, _ in data["cells"]]
    named += [(m["name"], m["kind"], {pin: nets[n] for pin, n in m["pins"].items()}) for m in data["macros"]]
    parts = {name: (kind, pins) for name, kind, pins in named}
    if len(parts) != len(named) or len(set(nets)) != len(nets):
        raise ValueError("a name is used twice in netlist.json")
    if any(port != nets[n] for port, n in data["ports"].items()):
        raise ValueError("a pad and its net have different names")
    return Circuit(parts, nets, set(data["ports"]))


def from_verilog(text):
    body = text[text.index("module glass("):]
    declared = re.findall(r"^  (input|output|wire|wand) \\(\S+) ;$", body, re.M)
    parts = {}
    for line in body.splitlines():
        instance = INSTANCE.fullmatch(line)
        if not instance:
            continue
        kind, name, pins = instance.groups()
        single = kind in CELLS
        connections = {}
        for pin, nets in pins_of(pins).items():
            if single or pin in ("dis", "en"):
                (connections[pin],) = nets
            else:
                connections.update({f"{pin}[{i}]": net for i, net in enumerate(reversed(nets))})
        name = name.removesuffix(".cell") if single else name
        if name in parts:
            raise ValueError(f"{name} exists twice")
        parts[name] = (kind if single else kind.lower(), connections)
    return Circuit(parts, [n for _, n in declared], {n for d, n in declared if d in ("input", "output")})


# ------------------------------------------------------------------ the checks
def check_same(circuit, other):
    different = [n for n in circuit.parts.keys() | other.parts.keys() if circuit.parts.get(n) != other.parts.get(n)]
    if different or circuit.ports != other.ports:
        raise ValueError(f"glass_netlist.v is not the circuit of netlist.json: {different[:5]}")
    return f"{len(circuit.parts)} cells and blocks, {sum(len(p) for _, p in circuit.parts.values())} connections"


def check_drivers(circuit):
    shared = 0
    for net in circuit.nets:
        kinds = Counter(kind for kind, _, _ in circuit.drivers[net])
        pulls_down = kinds.keys() & {"REGBIT", *BLOCKS}
        if net in circuit.ports and net not in OUTPUT_PORTS or net in ("gnd", "vdd"):
            good = not kinds
        elif kinds["LOAD"]:
            shared += 1
            good = kinds["LOAD"] == 1 and pulls_down and kinds.keys() == {"LOAD"} | pulls_down
        else:
            good = sum(kinds.values()) == 1 and not pulls_down
        if not good:
            raise ValueError(f"{net} has the drivers {dict(kinds)}")
    return f"{len(circuit.nets)} nets, {shared} of them shared lines with one pull-up each"


def used(circuit, half, kind, output):
    """The pins that the settled value of an output depends on, in this half of the cycle.

    Two facts come from the claims in theorem.v: with the clock high the latches are shut,
    and with the clock low all word lines are low, whatever else happens. So a latch passes
    its input on only in one half, and a register bit in the other.
    """
    if kind == "DFF":
        return ("CK",)
    if kind == "LAT":
        return ("D", "G") if half == LOW else ("G",)
    if kind == "REGBIT":
        return (SELECT[output],) if half == LOW else (SELECT[output], "WL", "W", "WN")
    if kind == "ram":
        return tuple(pin for pin in RAM_PINS if not drives(kind, pin))
    if kind == "rom":
        return tuple(pin for pin in ROM_PINS if not drives(kind, pin))
    return CELLS[kind].inputs


def bits(name, width):
    return [f"{name}[{i}]" for i in range(width)]


ROM_PINS = [*bits("at", 8), *bits("ac", 8), "dis", "en", *bits("gbl", 32)]
RAM_PINS = [*bits("at", 8), *bits("ac", 8), "dis", *bits("ws", 8), *bits("we", 32), *bits("d", 32), *bits("dn", 32),
            *bits("rdl", 32)]


def order(circuit, half):
    """All nets, each after those that its value depends on. An error if there is a loop."""
    before = {net: dict.fromkeys(pins[p] for kind, output, pins in circuit.drivers[net] for p in used(circuit, half, kind, output))
              for net in circuit.nets}
    return list(TopologicalSorter(before).static_order())


def check_order(circuit):
    return f"no loop in either half, {len(order(circuit, LOW))} and {len(order(circuit, HIGH))} nets in order"


@cache
def direction(kind, output, pin):
    """What the output of a gate can do when this input rises: {1} only rise, {-1} only
    fall, {1, -1} either, depending on the other inputs."""
    cell = CELLS[kind]
    others = [p for p in cell.inputs if p != pin]
    moves = set()
    for values in product((0, 1), repeat=len(others)):
        low, high = (logic(cell, {**dict(zip(others, values)), pin: v})[output] for v in (0, 1))
        moves.add(high - low)
    return moves - {0}


def movements(circuit, half):
    """net -> what can still move it after the edge that begins this half: a set of
    1 (follows the clock), -1 (goes the other way) and OTHER.

    At the falling edge the latches open, so their outputs move; the flip-flops and the
    register bits rest. At the rising edge the flip-flops and one register move, and then
    all the logic; the latches hold.
    """
    moving = {LOW: ("LAT",), HIGH: ("DFF", "REGBIT")}[half]
    out = {}
    for net in order(circuit, half):
        moves = {1} if net == CLOCK else set()
        for kind, output, pins in circuit.drivers[net]:
            if kind in ("DFF", "LAT"):
                moves |= {OTHER} if kind in moving else set()
            elif kind in ("REGBIT", *BLOCKS):
                if kind in moving or any(out[pins[p]] for p in used(circuit, half, kind, output)):
                    moves.add(OTHER)
            else:
                for pin in CELLS[kind].inputs:
                    for move in out[pins[pin]]:
                        moves |= {OTHER} if move == OTHER else {move * d for d in direction(kind, output, pin)}
        out[net] = moves
    return out


def is_control(kind, pin):
    """Pins that make storage change."""
    return (kind, pin) in (("DFF", "CK"), ("LAT", "G"), ("REGBIT", "WL"), ("ram", "dis")) \
        or kind == "ram" and pin.startswith("we")


def check_control_lines(circuit):
    """The RAM can be written while the clock is low, the registers while it is high."""
    once, rest = set(), set()
    for half in (LOW, HIGH):
        moves = movements(circuit, half)
        written = {LOW: "ram", HIGH: "REGBIT"}[half]
        for name, (kind, pins) in circuit.parts.items():
            for pin, net in pins.items():
                if drives(kind, pin) or kind not in ("DFF", "LAT", written):
                    continue
                if is_control(kind, pin):
                    good = moves[net] in ({1}, {-1})
                    once.add((name, pin))
                elif kind == written and pin not in ("RA", "RB"):
                    good = not moves[net]
                    rest.add((name, pin))
                else:
                    continue
                if not good:
                    raise ValueError(f"{half}: {name}.{pin} can be moved by {moves[net] or 'nothing'}")
    return f"{len(once)} pins move once at an edge, {len(rest)} pins with address and data rest"


# ----------------------------------------------------------------------- races
@cache
def forced(kind, output, symbols):
    """The output of a gate if its known inputs alone decide it, otherwise None."""
    cell = CELLS[kind]
    choices = [(v,) if v in (0, 1) else (0, 1) for v in symbols]
    results = {logic(cell, dict(zip(cell.inputs, values)))[output] for values in product(*choices)}
    return results.pop() if len(results) == 1 else None


def after_edge(circuit, half):
    """What is known about every net 0, 1, 2, ... gates after the edge that begins this half,
    until nothing moves any more. 0 and 1 are known values, REST is a value that has not
    changed since before the edge, MOVED can be anything. The state and all data are unknown,
    so this covers every cycle of every program."""
    before = {net: REST for net in circuit.nets}
    before |= {CLOCK: {LOW: 1, HIGH: 0}[half], "gnd": 0, "vdd": 1}
    for net in order(circuit, HIGH if half == LOW else LOW):
        for kind, output, pins in circuit.drivers[net]:
            if kind in CELLS and CELLS[kind].stages and not CELLS[kind].seq:
                value = forced(kind, output, tuple(before[pins[p]] for p in CELLS[kind].inputs))
                before[net] = REST if value is None else value

    def next_symbol(net, now):
        symbols = set()
        for kind, output, pins in circuit.drivers[net]:
            resting = {p: now[pins[p]] == before[pins[p]] for p in pins}
            if kind == "LOAD":
                continue
            if kind == "DFF":                                     # takes D when its clock has risen
                symbol = MOVED if half == HIGH and not resting["CK"] else REST
            elif kind == "LAT":                                   # holds when shut
                symbol = now[net] if now[pins["G"]] == 0 else REST if resting["D"] and resting["G"] else MOVED
            elif kind == "REGBIT":
                symbol = REST if resting[SELECT[output]] and (half == LOW or now[pins["WL"]] == 0) else MOVED
            elif kind in BLOCKS:
                symbol = REST if all(resting[p] for p in used(circuit, half, kind, output)) else MOVED
            else:
                inputs = CELLS[kind].inputs
                symbol = forced(kind, output, tuple(now[pins[p]] for p in inputs))
                if symbol is None:
                    symbol = before[net] if all(resting[p] for p in inputs) else MOVED
            symbols.add(symbol)
        return MOVED if MOVED in symbols else symbols.pop()

    history = [{**before, CLOCK: 1 - before[CLOCK]}]
    while len(history) == 1 or history[-1] != history[-2]:
        now = history[-1]
        history.append({net: next_symbol(net, now) if circuit.drivers[net] else now[net] for net in circuit.nets})
    return before, history


def check_races(circuit):
    """Four races: what has to come first and the gates until it surely has, what must not
    come before and the gates until it may. An error if one is lost when all gates take the
    same time."""
    def nets(kind, *names):
        return [n for k, p in circuit.parts.values() if k == kind for pin, n in p.items() if pin.split("[")[0] in names]

    runs = {half: after_edge(circuit, half) for half in (LOW, HIGH)}

    def settled(half, watched, value):
        _, history = runs[half]
        return max((t + 1 for t, now in enumerate(history) if any(now[n] != value for n in watched)), default=0)

    def moved(half, watched):
        before, history = runs[half]
        return min(t for t, now in enumerate(history) if any(now[n] != before[n] for n in watched))

    out = [
        ("falling", "all word lines of the registers are low", settled(LOW, nets("REGBIT", "WL"), 0),
         "a latch passes new data to them", moved(LOW, nets("REGBIT", "W", "WN"))),
        ("rising", "all latches are shut", settled(HIGH, nets("LAT", "G"), 0),
         "a latch gets new data", moved(HIGH, nets("LAT", "D"))),
        # The row has to be shut as well: with two rows open, one could overwrite the other.
        ("rising", "the RAM is shut", max(settled(HIGH, nets("ram", "we"), 0), settled(HIGH, nets("ram", "dis"), 1)),
         "it gets a new address or new data", moved(HIGH, nets("ram", "at", "ac", "d", "dn"))),
        ("rising", "all flip-flops have their clock", settled(HIGH, nets("DFF", "CK"), 1),
         "a flip-flop gets new data", moved(HIGH, nets("DFF", "D"))),
    ]
    lines = [f"{edge} edge: {first} after {most}, {then} after {fewest}" for edge, first, most, then, fewest in out]
    lost = [line for line, race in zip(lines, out) if race[2] >= race[4]]
    if lost:
        raise ValueError(f"lost race, counted in gates: {lost}")
    return "\n".join(["counted in gates", *(f"  {line}" for line in lines)])


CHECKS = {"drivers": check_drivers, "order": check_order, "lines that make storage change": check_control_lines,
          "races": check_races}


def check_wiring(text, drawn=None):
    """text: a netlist in Verilog. drawn: the file netlist.json that has to be the same circuit."""
    circuit = from_verilog(text)
    if drawn:
        print(f"same circuit as {drawn.name}: {check_same(circuit, from_json(drawn))}")
    for name, check in CHECKS.items():
        print(f"{name}: {check(circuit)}")


if __name__ == "__main__":
    check_wiring((BUILD / "glass_netlist.v").read_text(), BUILD / "netlist.json")
