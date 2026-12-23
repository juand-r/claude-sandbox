"""Does a change of the circuit matter? Proves that two netlists do the same in every
possible clock cycle, or finds a cycle in which they do not. mutation.py uses it for
the changes that no test has noticed.

Both circuits are written as one formula. Its unknowns are all that a cycle can start
from: flip-flops, register bits, pads, and the words in the memories. The formula says
that some flip-flop, register bit or memory block is told something different by the
two circuits. If the solver cadical finds no values that make it true, there are none,
and by induction the two circuits never differ in any run.

A row of a memory is one unknown word, the same for both circuits. This is right as
long as both open the same row, and that is one of the things that are compared. It
is also compared first: if a memory block is told the same by both circuits, all that
comes after it can be one formula again, and the rest of the proof is easy.
"""
import os
import re
import subprocess
import sys
from collections import defaultdict
from functools import reduce

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "hw")]
from cells import CELLS  # noqa: E402

sys.setrecursionlimit(10000)                   # nets_of() walks along the longest chain of cells
SATISFIABLE, UNSATISFIABLE = 10, 20            # exit codes of a SAT solver


class Logic:
    """A formula of AND gates and inverters. A value is twice the number of a node,
    plus one if it is inverted. Node 0 is the constant: 0 is false and 1 is true.
    The same gate is never made twice, so the equal parts of two circuits are one."""

    def __init__(self):
        self.gates, self.number = [None], {}   # node -> (a, b), None for an unknown

    def _node(self, key, gate):
        if key not in self.number:
            self.number[key] = len(self.gates)
            self.gates.append(gate)
        return 2 * self.number[key]

    def unknown(self, name):
        return self._node(name, None)

    def both(self, a, b):
        a, b = min(a, b), max(a, b)
        if a == 0 or a ^ b == 1:
            return 0
        return b if a == 1 or a == b else self._node((a, b), (a, b))

    def all(self, values):
        return reduce(self.both, values, 1)

    def any(self, values):
        return 1 ^ self.all(v ^ 1 for v in values)

    def choose(self, select, a, b):
        """a when select is true, otherwise b."""
        return self.any([self.both(select, a), self.both(select ^ 1, b)])

    def differ(self, a, b):
        return self.choose(a, b ^ 1, b)

    def nodes(self, values):
        """All nodes that the values depend on."""
        found, todo = {0}, [v >> 1 for v in values]
        while todo:
            n = todo.pop()
            if n not in found:
                found.add(n)
                todo += [v >> 1 for v in self.gates[n] or ()]
        return sorted(found - {0})

    def solve(self, wanted):
        """Values of the unknowns that make all wanted values true, or None if there
        are none."""
        if 0 in wanted:
            return None
        wanted = [w for w in wanted if w != 1]
        nodes = self.nodes(wanted)
        place = {n: k for k, n in enumerate(nodes, 1)}

        def literal(value):
            return -place[value >> 1] if value & 1 else place[value >> 1]
        clauses = [[literal(w)] for w in wanted]
        for n in nodes:
            if self.gates[n]:
                y, a, b = place[n], *map(literal, self.gates[n])
                clauses += [[-y, a], [-y, b], [y, -a, -b]]
        text = "".join(" ".join(map(str, c)) + " 0\n" for c in clauses)
        done = subprocess.run(["cadical", "-q"], input=f"p cnf {len(nodes)} {len(clauses)}\n{text}", capture_output=True, text=True)
        if done.returncode == UNSATISFIABLE:
            return None
        if done.returncode != SATISFIABLE:
            raise RuntimeError(f"cadical ended with {done.returncode}: {done.stderr[-500:]}")
        true = {int(x) for line in done.stdout.splitlines() if line[0] == "v" for x in line[1:].split()}
        return {name: int(place[n] in true) for name, n in self.number.items() if self.gates[n] is None and n in place}


def formula(logic, expr, v):
    """An expression of hw/cells.py as a value."""
    if isinstance(expr, str):
        return v[expr]
    op, *args = expr
    return {"and": logic.all, "or": logic.any}[op]([formula(logic, a, v) for a in args])


def nets_of(d, logic, clock, flops, latched, tag, check=lambda block, orders: orders):
    """A function net -> value, for a circuit that has settled with the clock at one
    level. flops and latched are what the flip-flops hold and what a closed latch
    holds. tag marks the unknowns: new ones for each half of the cycle. check gets
    what a memory block is told before it is used, and returns it, maybe simplified."""
    known = {0: 0, 1: 1}
    for port, n in d["ports"].items():
        if port == "clk":
            known[n] = clock
        elif port == "reset" or port.startswith("key["):
            known[n] = logic.unknown(tag + port)
    driver, pulled = {}, defaultdict(list)     # pulled: shared line -> [(select, unknown bit)]
    for name, type_, nets, _, _ in d["cells"]:
        cell, pins = CELLS[type_], dict(zip(CELLS[type_].pins, nets))
        if type_ == "DFF":
            known[pins["Q"]], known[pins["QN"]] = flops[name], flops[name] ^ 1
        elif type_ == "REGBIT":
            for port in "AB":
                pulled[pins["B" + port]].append((lambda n=pins["R" + port]: value(n), logic.unknown(tag + name)))
        for o in cell.outputs:
            driver[pins[o]] = (name, cell, pins)
    for m in d["macros"]:
        reads = [("", "read")] if m["kind"] == "rom" else [(f" word {w}", f"read[{w}]") for w in range(8)]
        for pin, n in m["pins"].items():
            if pin.startswith(("gbl", "rdl")):
                for word, read in reads:
                    pulled[n].append((lambda m=m, read=read: orders(m)[read], logic.unknown(f"{tag}{m['name']}{word}{pin[3:]}")))
    done = {}

    def orders(m):
        if m["name"] not in done:
            done[m["name"]] = check(m["name"], block_orders(m, logic, value))
        return done[m["name"]]

    def value(n):
        if n in known:
            return known[n]
        if n in pulled:
            known[n] = 1 ^ logic.any([logic.both(select(), bit) for select, bit in pulled[n]])
            return known[n]
        name, cell, pins = driver[n]
        v = {p: value(pins[p]) for p in cell.inputs}
        if cell.seq == "latch":
            v["Q"] = logic.choose(v["G"], v["D"], latched[name])
            v["QN"] = v["Q"] ^ 1
        else:
            for o, e in cell.stages:
                v[o] = 1 ^ formula(logic, e, v)
        for o in cell.outputs:
            known[pins[o]] = v[o]
        return known[n]
    value.orders = orders
    return value


def block_orders(m, logic, value):
    """What a memory block is told to do. The address and the data count only where
    something is read or written."""
    pin = {p: value(n) for p, n in m["pins"].items() if not p.startswith(("gbl", "rdl"))}
    # With both lines of an address bit high, every row is ruled out.
    possible = logic.all([pin["dis"] ^ 1] + [logic.both(pin[f"at[{k}]"], pin[f"ac[{k}]"]) ^ 1 for k in range(8)])
    if m["kind"] == "rom":
        out = {"read": logic.both(possible, pin["en"])}
    else:
        out = {f"read[{w}]": logic.both(possible, pin[f"ws[{w}]"]) for w in range(8)}
        out.update({f"write[{i}]": logic.both(possible, pin[f"we[{i}]"]) for i in range(32)})
    active = logic.any(list(out.values()))
    if m["kind"] == "ram":
        for i in range(32):
            for bit in range(8 * (i % 4), 8 * (i % 4) + 8):
                for line in ("d", "dn"):
                    out[f"{line}[{bit}] for write[{i}]"] = logic.both(out[f"write[{i}]"], pin[f"{line}[{bit}]"])
    out.update({f"{line}[{k}]": logic.both(active, pin[f"{line}[{k}]"]) for line in ("at", "ac") for k in range(8)})
    return out


def one_cycle(d, logic, *check):
    """All that a circuit does in one clock cycle, as a dict from a text to a value:
    what every flip-flop and register bit takes, what every memory block is told, and
    the clock pins. Also returns the function net -> value for the settled nets."""
    cells = {seq: [(name, dict(zip(CELLS[t].pins, nets))) for name, t, nets, _, _ in d["cells"] if CELLS[t].seq == seq] for seq in ("dff", "latch", "regbit")}
    low = nets_of(d, logic, 0, {name: logic.unknown(name) for name, _ in cells["dff"]}, {name: logic.unknown("before " + name) for name, _ in cells["latch"]}, "", *check)
    following = {name: low(pins["D"]) for name, pins in cells["dff"]}
    high = nets_of(d, logic, 1, following, {name: low(pins["Q"]) for name, pins in cells["latch"]}, "next ")
    out = {f"{name} takes": v for name, v in following.items()}
    for half, value in (("low", low), ("high", high)):
        out.update({f"{name}.CK, clock {half}": value(pins["CK"]) for name, pins in cells["dff"]})
        for name, pins in cells["regbit"]:
            write = value(pins["WL"])
            out.update({f"{name} write, clock {half}": write, f"{name} one, clock {half}": logic.both(write, value(pins["W"])),
                        f"{name} zero, clock {half}": logic.both(write, value(pins["WN"]))})
        for m in d["macros"]:
            # What the other memories show while the clock is high is stored nowhere.
            if half == "low" or m["kind"] == "ram":
                out.update({f"{m['name']} {what}, clock {half}": v for what, v in value.orders(m).items()})
    return out, low


def can_occur(d, logic, value):
    """True for every state that the right circuit can be in after a reset, and
    while the reset is on for all states. A machine that has halted stands on the
    instruction that stopped it, and `fault` says whether that was a mistake."""
    halted, fault, bad, stop, reset = (value(d["nets"].index(n)) for n in ("halted", "fault", "decode.bad", "decode.stop", "reset"))
    return logic.any([reset, logic.all([logic.both(fault, halted ^ 1) ^ 1, logic.both(halted, stop ^ 1) ^ 1,
                                        logic.both(halted, logic.differ(fault, bad)) ^ 1])])


def word(found, name, width=32):
    return sum(found.get(f"{name}[{i}]", 0) << i for i in range(width))


def difference(right, changed, all_nets=False):
    """None if the changed circuit does the same as the right one in every state that
    can occur. Otherwise a text with one state in which it does not. With all_nets,
    all settled values must be the same too."""
    logic = Logic()
    a, low_a = one_cycle(right, logic)
    possible = can_occur(right, logic, low_a)
    blocks = {m["name"]: low_a.orders(m) for m in right["macros"]}

    def check(block, orders):
        """If the block is always told the same as in the right circuit, the formula of
        the right circuit is as good."""
        old = blocks[block]
        return orders if logic.solve([logic.any([logic.differ(v, old[what]) for what, v in orders.items()]), possible]) else old
    b, low_b = one_cycle(changed, logic, check)
    if all_nets:
        for n in range(2, len(right["nets"])):
            a[right["nets"][n]], b[right["nets"][n]] = low_a(n), low_b(n)
    if a.keys() != b.keys():
        raise ValueError("the two circuits have different cells")
    wrong = {what: logic.differ(a[what], b[what]) for what in a if a[what] != b[what]}
    found = logic.solve([logic.any(list(wrong.values())), possible])
    if found is None:
        return None
    pc = word(found, "pc")
    bank = f"rom{pc >> 10 & 15}"
    ones = [name for name in ("reset", "halted", "fault") if found.get(name)]
    return f"pc = 0x{pc:x}, instruction 0x{word(found, bank):08x}{''.join(', ' + n for n in ones)}; one of {len(wrong)} may differ: {', '.join(list(wrong)[:4])}"


def check_can_occur(d):
    """can_occur() is itself a claim. Proof by induction: what a halted machine
    stands on depends only on things that do not change while it is halted."""
    logic = Logic()
    out, value = one_cycle(d, logic)
    number = d["nets"].index
    halted, fault, bad, stop, reset = (value(number(n)) for n in ("halted", "fault", "decode.bad", "decode.stop", "reset"))
    # `bad` and `stop` are made from the program counter, the registers and the program.
    names = {n: name for name, n in logic.number.items() if logic.gates[n] is None}
    sources = {re.sub(r"\[\d+\]$", "", names[n]) for n in logic.nodes([bad, stop]) if n in names}
    if not all(re.fullmatch(r"pc|rom\d+|regs\.x\d+", s) for s in sources):
        raise ValueError(f"decode.bad or decode.stop depends on {sorted(sources)}")
    then_halted, then_fault = out["halted takes"], out["fault takes"]
    moves = logic.any([logic.differ(value(nets[0]), logic.unknown(name)) for name, t, nets, _, _ in d["cells"] if t == "DFF" and name.startswith("pc[")]
                      + [v for what, v in out.items() if " write, clock high" in what])
    broken = logic.any([logic.both(then_halted, moves), logic.both(then_halted, stop ^ 1), logic.both(then_fault, then_halted ^ 1),
                        logic.both(then_halted, logic.differ(then_fault, bad))])
    if logic.solve([broken, can_occur(d, logic, value), reset ^ 1]) is not None:
        raise ValueError("a halted machine can get into a state that can_occur() rules out")
    if logic.solve([reset, logic.any([then_halted, then_fault])]) is not None:
        raise ValueError("a reset does not clear halted and fault")
