"""Does the proof notice a mistake in the circuit? Changes one random cell at a time.

    .venv/bin/python formal/mutate.py [SEED COUNT]

A change is one of: another type of cell with the same pins; an input tied to 0 or 1; an
input connected to another wire; two pins exchanged. Changes that make a loop of gates are
not tried, wiring.py finds those. The pull-ups of shared lines are left out too: for a proof
with only 0 and 1 a line without one looks the same, and wiring.py checks that each has one.

All changes of a run sit in one circuit. Every changed cell stands next to the right one,
and an extra input, "mutant", has the number of the one that is connected in its place; 0
means that all is right. So yosys has to translate the circuit only once.

A change is rejected if some claim of theorem.v is not true any more. Random states show
this for most. Only if they do not, the solver has to look for a state, or to prove that
there is none. Then the change has survived: the changed circuit also does what the
specification says, or the claims have a hole. Survivors are listed with all details.
"""
import random
import re
import sys
import time
from itertools import combinations, product

from aig import FALSE, Graph, Reduced, can_be_one, translate
from cut import BUILD, HERE, INSTANCE, OUT, cut, named_buses
from wiring import CHECKS, LOW, check_order, drives, from_verilog, order, used

sys.path[:0] = [str(HERE.parent / "tests/hw"), str(HERE.parent / "hw")]
import programs  # noqa: E402
from cells import CELLS, logic  # noqa: E402

MODULES = ("clock_low", "clock_high")
# Types with the same pins. INV and INV4 have the same function and are never exchanged.
FAMILIES = [("INV", "BUF4"), ("INV4", "BUF4"), ("NAND2", "NOR2", "AND2", "OR2", "XOR2", "XNOR2"), ("NAND3", "NOR3"),
            ("NAND4", "AOI22")]
CONSTANTS = {"gnd": "1'b0", "vdd": "1'b1"}
NUMBER_BITS = 12                             # of the input "mutant"
RANDOM_STATES = 4096


# ------------------------------------------------------------------ one change
def instance(kind, name, pins):
    """A cell as a line of the netlist."""
    nets = ", ".join(f".{pin}({CONSTANTS.get(net) or chr(92) + net + ' '})" for pin, net in pins.items())
    return f"  {kind} \\{name}.cell ({nets});"


def same_function(kind, a, b):
    """Whether a gate does the same with two of its inputs exchanged."""
    cell = CELLS[kind]
    if cell.seq:
        return False
    for values in product((0, 1), repeat=len(cell.inputs)):
        given = dict(zip(cell.inputs, values))
        if logic(cell, given) != logic(cell, {**given, a: given[b], b: given[a]}):
            return False
    return True


class Changer:
    def __init__(self, text):
        self.text, self.circuit = text, from_verilog(text)
        self.place = {net: i for i, net in enumerate(order(self.circuit, LOW))}
        self.nets = list(self.place)
        self.cells = [name for name, (kind, _) in self.circuit.parts.items() if kind in CELLS and kind != "LOAD"]

    def fits(self, kind, old, new):
        """No output comes before an input that it depends on, so there is no loop."""
        outputs = [pin for pin in old if drives(kind, pin)]
        return kind == "DFF" or all(self.place[new[p]] < self.place[new[out]] for out in outputs
                                    for p in used(self.circuit, LOW, kind, out))

    def options(self, rng, name):
        """Ways to change a cell: a list of (description, type, pins) for each way."""
        kind, pins = self.circuit.parts[name]
        inputs = CELLS[kind].inputs
        types = [(f"{kind} becomes {other}", other, pins) for family in FAMILIES if kind in family
                 for other in family if other not in (kind, {"INV": "INV4", "INV4": "INV"}.get(kind))]
        tied = [(f"{pin} is always {value}", kind, {**pins, pin: net}) for pin in inputs for value, net in enumerate(CONSTANTS)]
        pairs = [(a, b) for a, b in combinations(inputs, 2) if not same_function(kind, a, b)]
        pairs += [("Q", "QN")] if "QN" in pins else []
        exchanged = [(f"{a} and {b} exchanged", kind, {**pins, a: pins[b], b: pins[a]}) for a, b in pairs if pins[a] != pins[b]]
        moved = []
        for _ in range(20):
            pin, net = rng.choice(inputs), rng.choice(self.nets)
            if net not in (*CONSTANTS, pins[pin]):
                moved.append((f"{pin} connected to {net} instead of {pins[pin]}", kind, {**pins, pin: net}))
        return [good for way in (types, tied, exchanged, moved) if (good := [o for o in way if self.fits(kind, pins, o[2])])]

    def random_changes(self, rng, count):
        """[(cell, description, old line, new line)], each for another cell."""
        out = []
        for name in rng.sample(self.cells, count):
            kind, pins = self.circuit.parts[name]
            what, new_kind, new_pins = rng.choice(rng.choice(self.options(rng, name)))
            old = instance(kind, name, pins)
            if self.text.count(old + "\n") != 1:
                raise ValueError(f"{old} is not a line of the netlist")
            out.append((name, what, old, instance(new_kind, name, new_pins)))
        return out

    def changed(self, changes):
        text = self.text
        for _, _, old, new in changes:
            text = text.replace(old + "\n", new + "\n")
        return text


# ----------------------------------------------------- all changes in a circuit
def side_by_side(number, good, bad):
    """Verilog for a right and a changed cell, of which one is connected. good, bad: the lines
    in glass_cut.v, with the extra ports of storage cells."""
    out, sources = [], {}                     # sources: connection -> [right driver, changed driver]
    for which, line in enumerate((good, bad)):
        kind, name, pins = INSTANCE.fullmatch(line).groups()
        inner = []
        for pin, connection in re.findall(r"\.(\w+)\(([^()]*)\)", pins):
            is_output = drives(kind, pin) if pin in CELLS[kind].pins else pin not in ("held", "shown")
            if is_output:
                wire = f"mutant{number}_{which}_{pin}"
                sources.setdefault(connection, [None, None])[which] = wire
                out.append(f"  wire {wire};")
                connection = wire
            inner.append(f".{pin}({connection})")
        out.append(f"  {kind} \\{name}{'.changed' * which} ({', '.join(inner)});")
    for connection, (right, changed) in sources.items():
        out.append(f"  assign {connection} = mutant == {number} ? {changed} : {right};")
    return "\n".join(out)


def with_all(changer, changes):
    """glass_cut.v and theorem.v with the input "mutant"."""
    good, bad = (cut(text, named_buses()).splitlines() for text in (changer.text, changer.changed(changes)))
    numbers = {name: k for k, (name, *_) in enumerate(changes, 1)}
    lines, found = [], 0
    for a, b in zip(good, bad, strict=True):
        if a == b:
            lines.append(a)
        else:
            name = INSTANCE.fullmatch(a)[2].removesuffix(".cell")
            lines.append(side_by_side(numbers[name], a, b))
            found += 1
    if found != len(changes):
        raise ValueError(f"{len(changes)} changes, but {found} lines differ")

    def insert(text, before, addition, count):
        if text.count(before) != count:
            raise ValueError(f"{before} is there {text.count(before)} times")
        return text.replace(before, before + addition)

    circuit = insert("\n".join(lines) + "\n", "module glass_cut(", "mutant, ", 1)
    circuit = insert(circuit, "  input \\clk ;\n", f"  input [{NUMBER_BITS - 1}:0] mutant;\n", 1)
    theorem = (HERE / "theorem.v").read_text()
    for module in MODULES:
        theorem = insert(theorem, f"module {module} (", f"\n    input wire [{NUMBER_BITS - 1}:0] mutant,", 1)
    return circuit, insert(theorem, "glass_cut circuit (", ".mutant(mutant), ", len(MODULES))


# --------------------------------------------------------------- random states
def random_inputs(rng, ports, count):
    """Values for the input ports of a circuit or of a module of theorem.v: a dict per case,
    port -> number. Most of the time a real instruction in a state that suits it."""
    out = []
    for _ in range(count):
        word, name, rs1, rs2, imm = programs.random_instruction(rng)
        if rng.random() < 0.2:
            word ^= 1 << rng.randrange(32)
        state = programs.fuzz_state(rng, 4 * rng.randrange(programs.ROM_WORDS), word, name, rs1, rs2, imm)
        registers = sum(value << 32 * r for r, value in enumerate(state["regs"]))
        likely = {"reset": 0, "ir": word, "rom_word": sum(word << 32 * bank for bank in range(16)), "pc": state["pc"],
                  "now": state["time"], "halted": 0, "x": registers, "regs_x": registers, "shown": registers,
                  "rs1": state["regs"][rs1], "rs2": state["regs"][rs2]}
        case = {}
        for port in ports:
            if port.direction == "input":
                name = re.sub("_(held|shown)$", "", port.name).replace("time", "now")
                value = likely[name] if name in likely and rng.random() < 0.95 else rng.getrandbits(port.high + 1)
                case[port.name] = value >> port.low & (2 << port.high - port.low) - 1
        out.append(case)
    return out


def to_columns(graph, cases):
    """The same as Graph.evaluate takes it: input bit -> a word with a bit per case."""
    columns = {None: (1 << len(cases)) - 1}
    for port in graph.ports:
        if port.direction == "input":
            for i, bit in port.bits().items():
                text = "".join("1" if case[port.name] >> i - port.low & 1 else "0" for case in reversed(cases))
                columns[bit] = int(text, 2)
    rng = random.Random(len(cases))
    return columns | {name: rng.getrandbits(len(cases)) for name in graph.inputs if name not in columns}


# --------------------------------------------------------------------- verdict
def number_bits(number):
    return {f"mutant[{i}]": number >> i & 1 for i in range(NUMBER_BITS)}


def verdict(graphs, columns, number):
    """Who rejects a change, and which claims are wrong. (None, None) if it survives."""
    for module, graph in graphs.items():
        every = columns[module][None]
        values = columns[module] | {n: every * bit for n, bit in number_bits(number).items()}
        claims = graph.claims()
        for name, value in graph.evaluate(values, [bit for group in claims for bit in graph.group(group)]).items():
            if value:
                return "random states", name.split("[")[0]
    for graph in graphs.values():
        reduced = Reduced(graph, number_bits(number))
        for group in graph.claims():
            names = graph.group(group)
            if any(reduced.output(n) != FALSE for n in names) and can_be_one(reduced, names):
                return "solver", group
    return None, None


def main(seed=1, count=400):
    rng, start = random.Random(f"mutate {seed}"), time.time()
    changer = Changer((BUILD / "glass_netlist.v").read_text())
    changes = changer.random_changes(rng, count)
    circuit, theorem = with_all(changer, changes)
    OUT.mkdir(exist_ok=True)
    files = [HERE / "storage.v", OUT / "mutants_cut.v", HERE / "spec.v", OUT / "mutants_theorem.v"]
    files[1].write_text(circuit)
    files[3].write_text(theorem)
    graphs = {module: Graph(path) for module, path in translate(MODULES, files).items()}
    columns = {module: to_columns(graph, random_inputs(rng, graph.ports, RANDOM_STATES)) for module, graph in graphs.items()}
    print(f"{count} changes in one circuit, {time.time() - start:.0f} s", flush=True)
    if verdict(graphs, columns, 0) != (None, None):
        raise RuntimeError("the circuit without a change is rejected")
    print(f"without a change all claims are true, {time.time() - start:.0f} s", flush=True)

    survivors, by = [], {"random states": 0, "solver": 0}
    with open(OUT / "mutants.txt", "w") as log:
        for number, change in enumerate(changes, 1):
            who, claims = verdict(graphs, columns, number)
            print(f"{number:4d}  {change[0]}: {change[1]}  ->  {f'{claims} is wrong, found by {who}' if who else 'SURVIVES'}", file=log, flush=True)
            if who:
                by[who] += 1
            else:
                survivors.append(change)
    print(f"{sum(by.values())} of {count} changes rejected, {by['random states']} with {RANDOM_STATES} random states and "
          f"{by['solver']} by the solver. {len(survivors)} survive. {time.time() - start:.0f} s")
    for change in survivors:
        found = []
        circuit = from_verilog(changer.changed([change]))
        for name, check in CHECKS.items():
            try:
                check(circuit)
            except ValueError as error:       # here an error is the result
                found.append(f"{name}: {error}")
        print(f"  {change[0]}: {change[1]}\n     {change[2].strip()}\n     wiring.py: {found or 'nothing'}")


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
