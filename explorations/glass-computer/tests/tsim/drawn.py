"""The transistors that are really in the drawings (folder layout/), for engine T.

    python tests/tsim/drawn.py PROGRAM.json [CYCLES]

Puts the whole chip together from drawn cells and drawn memory blocks and runs it next to
engine G, see tsim/lockstep.py. Only the wires between the cells and blocks still come
from the netlist, and the capacitances are the estimates of flatten.py.
Takes some minutes and about 2 GB of memory, most of it for the RAM.
"""
import functools
import os
import sys
import time

from bench import ROOT

sys.path.insert(0, os.path.join(ROOT, "layout"))
from check import extract  # noqa: E402
from macros import ram_block, rom_bank  # noqa: E402
from ram import draw_ram  # noqa: E402
from rom import draw_rom  # noqa: E402
from shapes import new_layout  # noqa: E402
from stdcells import cell_shapes  # noqa: E402


def transistors(drawing):
    found = extract(drawing)
    assert not found.problems, found.problems[:3]
    return found.fets


@functools.cache                           # the empty banks are all alike
def bank(words):
    return transistors(draw_rom(new_layout(), "bank", list(words)))


class Drawn:
    """For flatten(), instead of flatten.Schematic."""

    @staticmethod
    def cell(c):
        return transistors(cell_shapes(c.name)[1])

    @staticmethod
    def ram(rows, cols):
        return transistors(draw_ram(new_layout(), rows=rows, cols=cols)), ram_block(rows, cols)[1]

    @staticmethod
    def rom(words):
        return bank(tuple(words)), rom_bank(words)[1]


def main(program, cycles=20000):
    from flatten import flatten
    from lockstep import Lockstep, load_json, recorded
    netlist, image, begin = load_json(os.path.join(ROOT, "build", "netlist.json")), load_json(program), time.time()
    names, arrays = flatten(netlist, image["rom"], image["tables"], Drawn)
    schematic = flatten(netlist, image["rom"], image["tables"])[1]
    print(f"{len(arrays['type'])} transistors from the drawings, {len(schematic['type'])} in the schematic. {time.time() - begin:.0f} s", flush=True)
    both = Lockstep(names, arrays, image, netlist)
    both.run(recorded({"keys": []}), 1, cycles)
    s = both.stats
    print(f"no difference in {s.cycles} cycles, settled after at most {s.high / 1000:.2f} ns with the clock high and {s.low / 1000:.2f} ns low\n{both.coverage()}")


if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:]))
