"""Engine G for a broken chip: every gate output can be held at 0 or 1.

    python hw/gates_forced.py     writes build/gates_forced.c, .json, .wasm, .so

The same netlist and the same generator as hw/gates.py, with these differences:

- no gate is left out, not even a buffer or one that does the same as another,
  because each can break by itself;
- after every group of gates two masks are applied, `held` and `level`;
- where a broken chip would do something that depends on currents (two open rows of
  the RAM, a bit pulled both ways), the engine notes a clash and stops.

It takes more time per cycle than the normal engine and is used only for world B with
a broken gate (docs/WHY.md, section 9) and for tests/lesions/.

gates_forced.json: `force`: for every net [word, bit, inverted], or null when it cannot
be held. `inverted` is for the second output QN of flip-flops and latches: holding it
at 1 is the same as holding Q at 0, because the two hold each other. Cannot be held:
the clock and its copies, and nets that move only while the clock is high.
`counting`: the nets for which the short cut through the time asleep is not allowed,
because that short cut computes what these gates do.
"""
import json
import os

from cells import CELLS
from gates import BUILD, HERE, Phase, Writer, compile_c, source, split_name, tables
from netlist import load

STORING = ("DFF", "LAT")
COUNTING_UNITS = ("timer", "tone", "keys")      # the short cut through the time asleep stands for their gates


class ForcedPhase(Phase):
    """No net stands for another, so that each can be held by itself."""

    def __init__(self, d, clock):
        super().__init__(d, clock)
        for _, type_, nets, _, _ in d["cells"]:
            if type_ == "LAT":
                pins = dict(zip(CELLS["LAT"].pins, nets))
                if pins["Q"] in self.copy_of:            # open: Q follows D, and QN is always the opposite of Q
                    self.gates[pins["Q"]] = ("BUF4", [pins["D"]])
                    self.gates[pins["QN"]] = ("INV", [pins["Q"]])
        self.copy_of = {}

    def root(self, net):
        return net

    def add_gate(self, type_, output, inputs):
        super().add_gate(type_, output, inputs)
        if output in self.copy_of:
            del self.copy_of[output]
            self.gates[output] = ("INV" if type_ == "INV4" else type_, inputs)


def force_table(d):
    """(names of the words, [word, bit, inverted] or None for every net)."""
    low = ForcedPhase(d, 0)
    own, opposite = [], {}
    for _, type_, nets, _, _ in d["cells"]:
        pins = dict(zip(CELLS[type_].pins, nets))
        if type_ in STORING:
            own.append(pins["Q"])
            opposite[pins["QN"]] = pins["Q"]
        elif type_ != "REGBIT":
            own.append(nets[-1])
    own = [n for n in own if n not in low.constant]
    names = sorted({split_name(d["nets"][n])[0] for n in own})
    word = {name: k for k, name in enumerate(names)}
    table = [None] * len(d["nets"])
    for n in own:
        base, bit = split_name(d["nets"][n])
        table[n] = [word[base], bit, 0]
    for n, q in opposite.items():
        table[n] = [*table[q][:2], 1]
    return names, table


def counting_nets(d):
    """The outputs of all gates that the short cut through the time asleep stands for."""
    return sorted({n for _, type_, nets, unit, _ in d["cells"] if unit in COUNTING_UNITS
                   for p, n in zip(CELLS[type_].pins, nets) if p in CELLS[type_].outputs})


def forced_writer(names):
    word = {name: k for k, name in enumerate(names)}

    class ForcedWriter(Writer):
        def hold(self, text, base, shift, mask):
            if base not in word:
                return text
            k = word[base]
            def part(array):
                return f"{array}[{k}]" if shift == 0 else f"{array}[{k}] >> {shift}"
            return f"((({text}) & ~({part('held')})) | ({part('level')})) & {mask:#x}u"

        def load(self, name):
            return self.hold(super().load(name), name, 0, 0xFFFFFFFF)

        def value(self, g):
            return self.hold(super().value(g), g.base, g.shift, g.mask)
    return ForcedWriter


def forced_source(d):
    names, _ = force_table(d)
    with open(os.path.join(HERE, "gates_forced.c")) as f:
        head, tail = f.read().split("/*FRAME*/\n")
    return head.replace("/*FORCE_WORDS*/0", str(len(names))) + source(d, ForcedPhase, forced_writer(names)) + tail


def main():
    d = load()
    names, table = force_table(d)
    c_file = os.path.join(BUILD, "gates_forced.c")
    with open(c_file, "w") as f:
        f.write(forced_source(d))
    with open(os.path.join(BUILD, "gates_forced.json"), "w") as f:
        json.dump({**tables(d), "forceWords": len(names), "force": table, "counting": counting_nets(d)}, f)
    compile_c(c_file, BUILD, "gates_forced")
    outputs = sum(1 for t in table if t)
    print(f"{outputs} nets can be held, {len(d['nets']) - 2 - outputs} cannot")


if __name__ == "__main__":
    main()
