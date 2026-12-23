"""Generates engine G, the fast gate-level simulator, from build/netlist.json.

    python hw/gates.py          writes build/gates.c, gates.json, gates.wasm, gates.so

The C code is a compiled form of the netlist and nothing else. How it works:

- The nets of a bus become the bits of one 32 bit variable, and all gates of one
  type that drive the bus become one operation on such variables. Net names give
  the bit numbers: `adder.carry[5]` is bit 5 of adder.carry.
- Where the inputs of these gates come from is looked up in the netlist, net by
  net, and written as shifts, masks and copies of single bits.
- In a ripple carry chain every bit waits for its neighbour, so on whole words
  the gates form a loop. The loop starts from a guess made with an addition and
  repeats until none of its gates changes. For a circuit without loops in its
  gates there is only one such solution, so a wrong guess costs time, never
  correctness.
- The clock is low when values are settled. For the writing of the registers,
  which happens while the clock is high, the gates between the write latches and
  the registers are evaluated a second time with the clock high.

The frame around the generated function is hw/gates_frame.c.
"""
import itertools
import json
import os
import re
import subprocess
import sys
from collections import defaultdict

from cells import CELLS, logic
from netlist import BUILD, load, order

HERE = os.path.dirname(os.path.abspath(__file__))
FULL = 0xFFFFFFFF
# The state of the machine: buses whose nets are flip-flops, in the order of
# struct State in the frame.
STATE = ["pc", "time", "tone_p", "tone_c", "spk", "k1", "k2", "halted", "fault"]


def split_name(name):
    """'adder.carry[5]' -> ('adder.carry', 5); a name without a number is bit 0."""
    m = re.fullmatch(r"(.*)\[(\d+)\]", name)
    return (m[1], int(m[2])) if m else (name, 0)


def identifier(name):
    return re.sub(r"\W", "_", name)


class Gates:
    """A set of gates of one type whose outputs are bits of one bus. It becomes one
    statement. A single gate is computed in bit 0 whatever its place in the bus."""

    def __init__(self, base, kind, members):
        self.base, self.kind, self.members = base, kind, members       # members: [(bit, net, input nets)]
        self.shift = members[0][0] if len(members) == 1 else 0
        self.var = None

    @property
    def mask(self):
        return sum(1 << (bit - self.shift) for bit, _, _ in self.members)


class Lines:
    """The shared lines of a register file port or a memory block."""

    def __init__(self, base, members):
        self.base, self.kind, self.members, self.shift, self.var = base, "lines", members, 0, None

    @property
    def mask(self):
        return sum(1 << bit for bit, _, _ in self.members)


class Phase:
    """The netlist while the clock has one level. Nets that are then constant and
    nets that are copies of others are removed, the rest is put into groups."""

    def __init__(self, d, clock):
        self.d, self.names = d, d["nets"]
        self.constant = {0: 0, 1: 1, d["ports"]["clk"]: clock}
        self.copy_of = {}      # net -> the net whose value it always has
        self.gates = {}        # net -> (type, input nets) for gates that are left
        self.pulls = defaultdict(list)       # shared line -> [("REGBIT", select net, register name, bit) or ("rom"/"ram", block, bit)]
        self.held = {}         # latch outputs while the latches are closed: net -> net that has the value (low phase numbering)
        self.flops, self.registers, seen = [], [], {}
        for kind, k in order(d):
            if kind == "macro":
                m = d["macros"][k]
                out = "gbl" if m["kind"] == "rom" else "rdl"
                for pin, n in m["pins"].items():
                    if pin.startswith(out):
                        self.pulls[n].append((m["kind"], m["name"], split_name(pin)[1]))
                continue
            name, type_, nets, _, _ = d["cells"][k]
            pins = dict(zip(CELLS[type_].pins, nets))
            if type_ == "REGBIT":
                register, bit = split_name(name)
                self.registers.append((register, bit, pins))
                for port in "AB":
                    self.pulls[pins["B" + port]].append(("REGBIT", pins["R" + port], register, bit))
            elif type_ == "LAT":
                gate = self.constant.get(self.root(pins["G"]))
                if gate is None:
                    raise ValueError(f"{name}: the latch is not driven by the clock alone")
                if gate != 1 - clock:
                    raise ValueError(f"{name}: the latch must be open while the clock is low")
                if gate:
                    self.copy_of[pins["Q"]] = self.root(pins["D"])
                    self.add_gate("INV", pins["QN"], [pins["D"]], seen)
                else:
                    self.held[pins["Q"]] = self.held[pins["QN"]] = name
            else:
                self.add_gate(type_, nets[-1], nets[:-1], seen)
        for name, type_, nets, _, _ in d["cells"]:
            if type_ == "DFF":
                pins = dict(zip(CELLS[type_].pins, nets))
                if self.constant.get(self.root(pins["CK"])) != clock:
                    raise ValueError(f"{name}: the clock pin must follow the clock")
                self.flops.append((name, pins))

    def root(self, net):
        while net in self.copy_of:
            net = self.copy_of[net]
        return net

    def add_gate(self, type_, output, inputs, seen):
        inputs = [self.root(n) for n in inputs]
        # What the output can be, given the inputs that are constant.
        names = CELLS[type_].inputs
        known = {p: self.constant[n] for p, n in zip(names, inputs) if n in self.constant}
        free = [p for p in names if p not in known]
        values = {logic(CELLS[type_], {**known, **dict(zip(free, bits))})[CELLS[type_].outputs[0]]
                  for bits in itertools.product((0, 1), repeat=len(free))}
        if len(values) == 1:
            self.constant[output] = values.pop()
        elif type_ == "BUF4":
            self.copy_of[output] = inputs[0]
        elif (type_, *inputs) in seen:
            self.copy_of[output] = seen[(type_, *inputs)]
        else:
            seen[(type_, *inputs)] = output
            self.gates[output] = ("INV" if type_ == "INV4" else type_, inputs)


def expression(expr, pins):
    """C text for an expression of hw/cells.py, given C texts for its names."""
    if isinstance(expr, str):
        return pins[expr]
    op, *args = expr
    return "(" + (" & " if op == "and" else " | ").join(expression(a, pins) for a in args) + ")"


class Writer:
    """Writes the statements for one phase."""

    def __init__(self, phase, sources):
        self.phase = phase
        self.place = {}        # net -> (variable, bit)
        self.valid = {}        # variable -> mask of the bits it has; all others are zero
        self.source_nets = sources
        for net, (var, bit) in sources.items():
            self.place[net] = (var, bit)
            self.valid[var] = self.valid.get(var, 0) | 1 << bit

    # ---- wiring

    def word(self, wanted):
        """C text for a word made of nets. wanted: [(bit of the word, net)]."""
        constant, uses, shifts = 0, defaultdict(int), defaultdict(int)
        for bit, net in wanted:
            net = self.phase.root(net)
            if net in self.phase.constant:
                constant |= self.phase.constant[net] << bit
            else:
                uses[self.place[net]] |= 1 << bit
        for (var, bit), mask in uses.items():
            if mask & (mask - 1) == 0:                  # used once: a shift
                shifts[(var, mask.bit_length() - 1 - bit)] |= mask
        terms = []
        for (var, shift), mask in shifts.items():
            moved = self.valid[var] << shift & FULL if shift >= 0 else self.valid[var] >> -shift
            text = var if shift == 0 else f"({var} << {shift})" if shift > 0 else f"({var} >> {-shift})"
            terms.append(text if moved & ~mask == 0 else f"({text} & {mask:#x}u)")
        for (var, bit), mask in uses.items():
            if mask & (mask - 1):                       # used many times: a copy in every place
                one = var if self.valid[var] == 1 else f"({var} >> {bit})" if self.valid[var] >> bit == 1 else f"(({var} >> {bit}) & 1u)"
                terms.append(f"-{one}" if mask == FULL else f"(-{one} & {mask:#x}u)")
        if constant or not terms:
            terms.append(f"{constant:#x}u")
        return terms[0] if len(terms) == 1 else "(" + " | ".join(terms) + ")"

    # ---- one group of gates

    def value(self, g):
        """C text for the outputs of a group of gates."""
        if g.kind == "lines":
            return self.lines(g)
        cell = CELLS[g.kind]
        pins = {p: self.word([(bit - g.shift, inputs[k]) for bit, _, inputs in g.members]) for k, p in enumerate(cell.inputs)}
        for output, expr in cell.stages:
            pins[output] = "~" + expression(expr, pins)
        return f"{pins[cell.outputs[0]]} & {g.mask:#x}u"

    def lines(self, g):
        """A shared line is low when something pulls it low."""
        blocks, cells = set(), defaultdict(int)
        for bit, _, pulls in g.members:
            for pull in pulls:
                if pull[0] == "REGBIT":
                    _, select, register, from_bit = pull
                    cells[(self.phase.root(select), register, bit - from_bit)] |= 1 << bit
                else:
                    if pull[2] != bit:
                        raise ValueError(f"{g.base}[{bit}] is connected to line {pull[2]} of {pull[1]}")
                    blocks.add(pull[1])
        terms = [self.block_read(m) for m in self.phase.d["macros"] if m["name"] in blocks]
        # Usual case: every register is connected bit by bit to the lines, and its
        # select line stands in the place of its number. Then a loop over the
        # select lines that are high does it. Otherwise one term per connection.
        selects = {self.place.get(s, (None, None))[0] for s, _, _ in cells}
        if cells and len(selects) == 1 and None not in selects and all(
                shift == 0 and mask == FULL and self.place[s][1] == self.register_number(r) for (s, r, shift), mask in cells.items()):
            terms.append(f"selected({selects.pop()})")
        else:
            for (s, r, shift), mask in cells.items():
                source = f"regs[{self.register_number(r)}]"
                moved = source if shift == 0 else f"({source} << {shift})" if shift > 0 else f"({source} >> {-shift})"
                terms.append(f"({moved} & {self.word([(b, s) for b in range(32) if mask >> b & 1])})")
        return f"~({' | '.join(terms)}) & {g.mask:#x}u"

    @staticmethod
    def register_number(name):
        return int(re.fullmatch(r"regs\.x(\d+)", name)[1])

    def pins_word(self, macro, pin):
        found = [(split_name(p)[1], n) for p, n in macro["pins"].items() if split_name(p)[0] == pin]
        return self.word(found)

    def block_read(self, m):
        p = {pin: self.pins_word(m, pin) for pin in ("at", "ac", "dis", "en", "ws")}
        if m["kind"] == "ram":
            return f"ram_pull({p['at']}, {p['ac']}, {p['dis']}, {p['ws']})"
        array, bank = ("rom" if m["name"].startswith("rom") else "tables"), int(re.search(r"\d+$", m["name"])[0])
        return f"bank_pull({array} + {bank} * BANK_WORDS, {p['at']}, {p['ac']}, {p['dis']}, {p['en']})"

    # ---- groups, their order, and loops

    def inputs(self, g):
        """Nets that a group needs."""
        if g.kind != "lines":
            return {self.phase.root(n) for _, _, inputs in g.members for n in inputs}
        nets = set()
        for _, _, pulls in g.members:
            for pull in pulls:
                if pull[0] == "REGBIT":
                    nets.add(pull[1])
                else:
                    m = next(m for m in self.phase.d["macros"] if m["name"] == pull[1])
                    nets.update(n for p, n in m["pins"].items() if split_name(p)[0] in ("at", "ac", "dis", "en", "ws"))
        return {self.phase.root(n) for n in nets}

    def groups_for(self, targets):
        """Groups for all gates that the target nets depend on."""
        need, todo = set(), [self.phase.root(n) for n in targets]
        members = defaultdict(list)
        while todo:
            n = todo.pop()
            if n in need or n in self.phase.constant or n in self.source_nets:
                continue
            need.add(n)
            base, bit = split_name(self.phase.names[n])
            if n in self.phase.gates:
                kind, inputs = self.phase.gates[n]
                members[(base, kind)].append((bit, n, inputs))
                todo += [self.phase.root(i) for i in inputs]
            elif n in self.phase.pulls:
                members[(base, "lines")].append((bit, n, self.phase.pulls[n]))
                todo += self.inputs(Lines(base, [(bit, n, self.phase.pulls[n])]))
            else:
                raise ValueError(f"{self.phase.names[n]} has no value while the clock is {self.phase.constant[self.phase.d['ports']['clk']]}")
        return [Lines(base, sorted(m)) if kind == "lines" else Gates(base, kind, sorted(m)) for (base, kind), m in members.items()]

    def components(self, groups):
        """Tarjan's algorithm: sets of groups that depend on each other, in an order
        in which every set comes after the ones it needs."""
        owner = {n: g for g in groups for _, n, _ in g.members}
        after = {g: sorted({owner[n] for n in self.inputs(g) if n in owner}, key=lambda h: (h.base, h.kind, h.members[0][0])) for g in groups}
        index, low, stack, out = {}, {}, [], []

        def visit(g):
            index[g] = low[g] = len(index)
            stack.append(g)
            for h in after[g]:
                if h not in index:
                    visit(h)
                    low[g] = min(low[g], low[h])
                elif h in stack:
                    low[g] = min(low[g], index[h])
            if low[g] == index[g]:
                part = []
                while not part or part[-1] is not g:
                    part.append(stack.pop())
                out.append(part[::-1])
        for g in groups:
            if g not in index:
                visit(g)
        return out, after

    def signature(self, g, inputs, bit):
        """How a gate is wired: for each pin the bus it comes from, and how far
        the bit moves. A net without a bit number counts as itself."""
        out = []
        for n in inputs:
            base, source = split_name(self.phase.names[self.phase.root(n)])
            out.append((base, bit - source) if "[" in self.phase.names[self.phase.root(n)] else (base, None))
        return tuple(out)

    def chain(self, part, after):
        """Is this loop a ripple chain? Then one of its groups is the carry: without
        it there is no loop, and each carry depends only on the one to its right.
        Returns that group and the others in order, or None."""
        for carry in part:
            rest = [g for g in part if g is not carry]
            ordered, left = [], list(rest)
            while left:
                free = [g for g in left if not any(h in left for h in after[g])]
                if not free:
                    break
                ordered += free
                left = [g for g in left if g not in free]
            if left or carry.kind == "lines" or carry.members[0][0] == 0:
                continue
            inside = {n: inputs for g in part if g.kind != "lines" for _, n, inputs in g.members}
            bit_of = {n: bit for bit, n, _ in carry.members}

            def behind(net):
                """Bits of the carry that a net depends on, without looking through them."""
                if net in bit_of:
                    return {bit_of[net]}
                return set().union(*[behind(self.phase.root(i)) for i in inside.get(net, ())])
            if all(set().union(*[behind(self.phase.root(i)) for i in inputs]) <= {bit - 1} for bit, _, inputs in carry.members):
                return carry, ordered
        return None

    def name_variables(self, groups):
        kinds = defaultdict(int)
        for g in groups:
            kinds[g.base] += 1
        for k, g in enumerate(groups):
            g.var = identifier(g.base) + (f"_{g.kind.lower()}_{g.members[0][0]}" if kinds[g.base] > 1 else "")
            self.valid[g.var] = g.mask
            for bit, n, _ in g.members:
                self.place[n] = (g.var, bit - g.shift)

    def statements(self, targets):
        """C statements that compute all target nets."""
        groups = self.groups_for(targets)
        while True:
            parts, after = self.components(groups)
            loops = [p for p in parts if len(p) > 1 or p[0] in after[p[0]]]
            bad = [p for p in loops if not self.chain(p, after)]
            if not bad:
                break
            # A loop that is no ripple chain is an accident of the grouping: one
            # part of a bus depends on another part. Split by the wiring.
            split = []
            for g in groups:
                if any(g in p for p in bad) and g.kind != "lines":
                    parts_of = defaultdict(list)
                    for bit, n, inputs in g.members:
                        parts_of[self.signature(g, inputs, bit)].append((bit, n, inputs))
                    split += [Gates(g.base, g.kind, m) for m in parts_of.values()]
                else:
                    split.append(g)
            if len(split) == len(groups):
                raise ValueError("a loop that is not a ripple chain: " + ", ".join(g.base for g in bad[0]))
            groups = split
        self.name_variables(groups)
        out = []
        for part in parts:
            if part in loops:
                out += self.chain_statements(*self.chain(part, after))
            else:
                out.append(f"uint32_t {part[0].var} = {self.value(part[0])};")
        return out

    def chain_statements(self, carry, body):
        def once(given, result):
            return ["{", f"    const uint32_t {carry.var} = {given};",
                    *[f"    const uint32_t {g.var} = {self.value(g)};" for g in body],
                    f"    {result} = {self.value(carry)};", "}"]
        v = carry.var
        return [f"uint32_t {', '.join([v, *[g.var for g in body]])};          /* ripple chain */",
                "{", f"    uint32_t {v}_g, {v}_p;",
                *["    " + s for s in once("0u", f"{v}_g") + once(f"{carry.mask:#x}u", f"{v}_p")],
                f"    {v} = carries({v}_g, {v}_p) & {carry.mask:#x}u;", "}",
                "for (;;) {", *[f"    {g.var} = {self.value(g)};" for g in body],
                f"    uint32_t next = {self.value(carry)};", f"    if (next == {v}) break;", f"    {v} = next;", "}"]


def state_nets(phase):
    """Where the outputs of the flip-flops are kept: net -> (C text, bit)."""
    out = {}
    for name, pins in phase.flops:
        bus, bit = split_name(phase.names[pins["Q"]])
        if bus not in STATE:
            raise ValueError(f"the flip-flop {name} is not part of the state of the machine")
        out[pins["Q"]] = (identifier(bus), bit)
    return out


def generate(d):
    """The body of the function `cycle`."""
    low, high = Phase(d, 0), Phase(d, 1)
    ports = d["ports"]
    sources = state_nets(low)
    sources[ports["reset"]] = ("pad_reset", 0)
    sources.update({ports[f"key[{i}]"]: ("pad_key", i) for i in range(6)})

    # The clock is low: everything settles.
    w = Writer(low, sources)
    ram = next(m for m in d["macros"] if m["kind"] == "ram")
    seen = {}
    for name, pins in low.flops:
        low.add_gate("INV", pins["QN"], [pins["Q"]], seen)
    everything = [n for b in d["buses"] for n in b["nets"]]
    lines = [f"const uint32_t {identifier(s)} = s->{identifier(s)};" for s in STATE]
    lines += w.statements(everything + list(ram["pins"].values()))
    lines += ["", "if (out) {"]
    lines += [f"    out[{k}] = {w.word(list(enumerate(b['nets'])))};" + f"          /* {b['name']} */" for k, b in enumerate(d["buses"])]
    lines += ["}", "if (!commit) return RAN;", ""]

    # What the flip-flops take at the clock edge.
    following = defaultdict(list)
    for name, pins in low.flops:
        bus, bit = split_name(low.names[pins["Q"]])
        following[bus].append((bit, pins["D"]))
    if set(following) != set(STATE):
        raise ValueError(f"flip-flops are missing for {set(STATE) - set(following)}")
    lines += [f"const uint32_t next_{identifier(s)} = {w.word(sorted(following[s]))};" for s in STATE]
    lines += ["if (next_halted && !out) return HALTS;"]
    p = {pin: w.pins_word(ram, pin) for pin in ("at", "ac", "dis", "we", "d", "dn")}
    lines += [f"ram_write({p['at']}, {p['ac']}, {p['dis']}, {p['we']}, {p['d']}, {p['dn']});", ""]

    # The clock is high: the latches hold what they had, one word line opens.
    shut = Phase(d, 1)
    held = {}
    for n in shut.held:
        bus, bit = split_name(shut.names[n])
        held[n] = ("held_" + identifier(bus), bit)
    h = Writer(shut, held)
    by_bus = defaultdict(list)
    for n, (var, bit) in held.items():
        by_bus[var].append((bit, n))
    for m in d["macros"]:
        if m["kind"] == "ram":
            off = [shut.constant.get(shut.root(n)) for q, n in m["pins"].items() if split_name(q)[0] == "we"]
            if shut.constant.get(shut.root(m["pins"]["dis"])) != 1 or set(off) != {0}:
                raise ValueError("the RAM must be shut while the clock is high")
    write = defaultdict(list)
    for register, bit, pins in shut.registers:
        write[(shut.root(pins["WL"]), register)].append((bit, pins["W"], pins["WN"]))
    targets = [n for (s, _), bits in write.items() for n in [s, *[x for _, a, b in bits for x in (a, b)]]]
    inner = h.statements(targets)
    lines.append("{")
    lines += [f"    const uint32_t {var} = {w.word(sorted(bits))};" for var, bits in by_bus.items() if var in " ".join(inner)]
    lines += ["    " + s for s in inner]
    for (select, register), bits in write.items():
        mask = sum(1 << b for b, _, _ in bits)
        one = h.word([(b, n) for b, n, _ in bits])
        zero = h.word([(b, n) for b, _, n in bits])
        lines.append(f"    write_register({h.word([(0, select)])}, {w.register_number(register)}, {one}, {zero}, {mask:#x}u);")
    lines.append("}")
    lines += [f"s->{identifier(s)} = next_{identifier(s)};" for s in STATE]
    lines.append(f"return {w.word([(0, next(b for b in d['buses'] if b['name'] == 'stall')['nets'][0])])} ? SLEPT : RAN;")
    return lines


def tables(d):
    """gates.json: the word of every bus, and the word and bit of every net."""
    word, bit = [-1] * len(d["nets"]), [-1] * len(d["nets"])
    for k, b in enumerate(d["buses"]):
        for i, n in enumerate(b["nets"]):
            if n > 1 and word[n] < 0:
                word[n], bit[n] = k, i
    return {"words": len(d["buses"]), "buses": [{"name": b["name"], "word": k} for k, b in enumerate(d["buses"])], "netWord": word, "netBit": bit}


def source(d):
    with open(os.path.join(HERE, "gates_frame.c")) as f:
        frame = f.read()
    body = "\n".join("    " + s if s else "" for s in generate(d))
    text = frame.replace("/*WORDS*/0", str(len(d["buses"]))).replace("/*GENERATED*/", body)
    return "/* Generated by hw/gates.py. Do not edit. */\n" + text


def compile_c(c_file, folder, name, wasm=True, native=True, optimise="-O3"):
    exports = [f"-Wl,--export={f}" for f in re.findall(r"^EXPORT .*?(g_\w+)\(", open(c_file).read(), re.M)]
    # Values that only the words need are unused in the version without them.
    common = ["clang", optimise, "-fvisibility=hidden", "-Wall", "-Wno-unused-variable", "-Wno-unused-function", c_file]
    if native:
        subprocess.run([*common, "-shared", "-fPIC", "-o", os.path.join(folder, name + ".so")], check=True)
    if wasm:
        subprocess.run([*common, "--target=wasm32", "-nostdlib", "-Wl,--no-entry", "-Wl,--strip-all", *exports, "-o", os.path.join(folder, name + ".wasm")], check=True)


def main():
    d = load()
    c_file = os.path.join(BUILD, "gates.c")
    with open(c_file, "w") as f:
        f.write(source(d))
    with open(os.path.join(BUILD, "gates.json"), "w") as f:
        json.dump(tables(d), f)
    compile_c(c_file, BUILD, "gates")


if __name__ == "__main__":
    sys.setrecursionlimit(10000)
    main()
