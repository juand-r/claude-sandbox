"""Writes build/fets.json: which transistors every cell and every memory block is made of.

    .venv/bin/python why/fets.py

why/wires.mjs builds the whole chip from this file, build/netlist.json and the
program, transistor by transistor. Nothing here is written by hand: the cells
come from hw/cells.py, the blocks from hw/macros.py, the strengths of the
transistors from tsim/process.py.

Format. A part is a small circuit that occurs many times:

    { "pins":  ["A", "B", "Y"],                  nets that it shares with others
      "nodes": ["Y.n1"],                         nets of its own
      "fets":  [[p, strength, gate, source, drain], ...] }

p is 1 for a p transistor. Strength is 1 for a weak pull-up, 2 for a narrow
transistor, 3 for an ordinary one; the stronger wins. Nets are numbered 0 gnd,
1 vdd, then the pins, then the nodes. The transistors stand in the order of
hw/cells.py.

    "cells":  { type: part, with "inputs", "outputs" and "seq" as in hw/cells.py }
    "blocks": { "rom" or "ram": { "rows", "cols", "row": part, "col": part, "bit": part } }

A block has one part "row" for every row, one part "col" for every column and one
part "bit" where they cross. `at` of a row or column part lists the pins of every
one of them, as names of pins of the block. The pins of "bit" are nodes of its row
and its column. In a "rom" a bit is there only where the program has a one.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "hw"), os.path.join(HERE, "..", "tsim")]
from cells import CELLS, GND, VDD, fets  # noqa: E402
from macros import RAM_COLS, RAM_ROWS, ROM_BITS, ROM_ROWS, ram_block, rom_bank  # noqa: E402
from process import strength  # noqa: E402

OUT = os.path.join(HERE, "..", "build", "fets.json")


def part(transistors, pins):
    """transistors: a list of hw/cells.Fet. Nets that are not pins become nodes."""
    numbers = {name: i for i, name in enumerate([GND, VDD, *pins])}
    rows = []
    for f in transistors:
        for name in (f.g, f.s, f.d):
            numbers.setdefault(name, len(numbers))
        rows.append([int(f.kind == "p"), strength(f.kind, f.w, f.l), numbers[f.g], numbers[f.s], numbers[f.d]])
    return {"pins": list(pins), "nodes": list(numbers)[2 + len(pins):], "fets": rows}


def split(name):
    """'q[3][17]' -> ('q', [3, 17])"""
    return name.split("[")[0], [int(i) for i in re.findall(r"\[(\d+)\]", name)]


# Lines inside the blocks that belong to a row. All others belong to a column, and
# names with two numbers to the place where a row and a column cross.
ROW_LINES = {"r", "rn", "wl"}


def place(f, block_pins):
    """The row, column or crossing that a transistor of a block belongs to."""
    own = [split(n) for n in (f.g, f.s, f.d) if n not in block_pins and n not in (GND, VDD)]
    crossing = [i for _, i in own if len(i) == 2]
    if crossing:
        return "bit", *crossing[0]
    rows = {i[0] for base, i in own if base in ROW_LINES}
    cols = {i[0] for base, i in own if base not in ROW_LINES}
    if rows and cols:
        return "bit", *rows, *cols
    return ("row", *rows) if rows else ("col", *cols)


def block(transistors, block_pins, rows, cols):
    """Cuts a memory block into its parts and checks that equal parts are equal."""
    groups = {}
    for f in transistors:
        groups.setdefault(place(f, set(block_pins)), []).append(f)
    out = {"rows": rows, "cols": cols}
    for kind, count in (("row", rows), ("col", cols)):
        same, at = None, []
        for i in range(count):
            outside = []                                     # pins of the block, one entry for every use
            local = []
            for f in groups.pop((kind, i)):
                names = []
                for n in (f.g, f.s, f.d):
                    if n in block_pins:
                        if n not in outside:
                            outside.append(n)
                        n = f"pin{outside.index(n)}"
                    elif n not in (GND, VDD):
                        base, number = split(n)
                        assert number == [i], f"{n} in {kind} {i}"
                        n = base
                    names.append(n)
                local.append(type(f)(f.kind, *names, f.w, f.l))
            made = part(local, [f"pin{k}" for k in range(len(outside))])
            assert same in (None, made), f"{kind} {i} is different from the others"
            same = made
            at.append(outside)
        out[kind] = {**same, "at": at}
    same = None
    for (kind, r, c), found in groups.items():
        assert kind == "bit"
        local = []
        for f in found:
            names = []
            for n in (f.g, f.s, f.d):
                if n not in (GND, VDD):
                    base, number = split(n)
                    assert number == ([r, c] if len(number) == 2 else [r] if base in ROW_LINES else [c]), f"{n} at {r}, {c}"
                    n = base
                names.append(n)
            local.append(type(f)(f.kind, *names, f.w, f.l))
        lines = [n for n in out["row"]["nodes"] + out["col"]["nodes"] if any(n in (f.g, f.s, f.d) for f in local)]
        made = part(local, lines)
        assert same in (None, made), f"the crossing {r}, {c} is different from the others"
        same = made
    assert len(groups) == rows * cols
    out["bit"] = same
    return out


def main():
    cells = {name: {**part(fets(c), c.pins), "inputs": len(c.inputs), "outputs": len(c.outputs), "seq": c.seq}
             for name, c in CELLS.items()}
    every_bit = [2 ** ROM_BITS - 1] * ROM_ROWS
    blocks = {"rom": block(*rom_bank(every_bit), ROM_ROWS, ROM_BITS), "ram": block(*ram_block(), RAM_ROWS, RAM_COLS)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump({"cells": cells, "blocks": blocks}, f, separators=(",", ":"))
    print(f"{os.path.normpath(OUT)}: {len(cells)} cells, {len(blocks)} blocks, {os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    main()
