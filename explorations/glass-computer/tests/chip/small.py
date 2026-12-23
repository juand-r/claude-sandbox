"""A small chip with everything that the real one has, for the tests: about 850 gates, two
program banks, two table banks, a RAM of 16 rows with one word each, supply rings and pads.

The netlist is the stand-in of pnr/standin.py. Its logic means nothing, but it is wired like the real one.
The drawings are the real ones: the gates, the ROM banks and the RAM generator of layout/.

    .venv/bin/python tests/chip/small.py FOLDER       writes the folder, like build/, and draws the chip
"""
import json
import os
import random
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path[:0] = [os.path.join(ROOT, d) for d in ("layout", "hw", "tsim", "pnr", "web")]
import chip                                                            # noqa: E402
import floorplan                                                       # noqa: E402
import place                                                           # noqa: E402
import ram                                                             # noqa: E402
import rom                                                             # noqa: E402
import route                                                           # noqa: E402
import standin                                                         # noqa: E402
import stdcells                                                        # noqa: E402
from macros import ROM_BITS, ROM_ROWS, ram_block, rom_bank                 # noqa: E402
from rules import ROW_H                                                # noqa: E402

BITS, BANKS, RAM_ROWS = 8, 2, 16
RAM_WORDS = 1                          # with two, an open read line would join two stacks to one from ground to ground
WORD, BYTES = 32, 4                    # bits and bytes of a word in the real RAM
FILLED = 24                            # words of each bank that have ones in them


def netlist():
    """The stand-in with 8 bits. The memories have 32. Their pins for bits 8 to 31 lead nowhere: each
    has a net of its own."""
    n = standin.netlist(bits=BITS, regs=3, banks=BANKS, ram_words=RAM_WORDS)
    for m in n["macros"]:
        few = m["pins"]
        if m["kind"] == "ram":
            m.update(rows=RAM_ROWS, cols=RAM_WORDS * WORD)
            few = {f"we[{BYTES * int(p[3:-1])}]" if p.startswith("we[") else p: net for p, net in few.items()}
            _, order = ram_block(RAM_ROWS, RAM_WORDS * WORD)
        else:
            _, order = rom_bank([0] * ROM_ROWS)
        m["pins"] = {}
        for pin in order:
            if pin not in few:
                few[pin] = len(n["nets"])
                n["nets"].append(f"{m['name']}.{pin}.open")
            m["pins"][pin] = few[pin]
    return n


def program(seed=5):
    """Banks with some random words each. The rest is empty, as in the real program."""
    r = random.Random(seed)
    banks = lambda count: [r.getrandbits(ROM_BITS) if k % ROM_ROWS < FILLED else 0 for k in range(count * ROM_ROWS)]
    return {"name": "random", "rom": banks(BANKS), "tables": banks(2)}


def write(folder):
    """Writes everything that layout/chip.py needs into the folder. Returns the path of the program."""
    abstract = {"row_h": ROW_H, "cells": stdcells.abstract(),
                "macros": {"rom": rom.abstract(), "ram": ram.abstract(RAM_ROWS, RAM_WORDS * WORD)}}
    abstract = json.loads(json.dumps(abstract))              # as the placer and the router get it, from a file
    n = netlist()
    for name, data in (("netlist", n), ("abstract", abstract), ("program", program()),
                       ("gates", {"netWord": [-1] * len(n["nets"]), "netBit": [0] * len(n["nets"])})):
        with open(os.path.join(folder, name + ".json"), "w") as f:
            json.dump(data, f)
    plan = floorplan.make(n, abstract)
    placed = place.place(n, abstract, plan, effort=0.05, log=lambda *a: None)
    routes, code = route.route(n, abstract, plan, placed, folder, quiet=True)
    assert code == 0, routes["stats"]
    for name, data in (("placement", placed), ("routes", routes)):
        with open(os.path.join(folder, name + ".json"), "w") as f:
            json.dump(data, f)
    return os.path.join(folder, "program.json")


if __name__ == "__main__":
    folder = sys.argv[1]
    os.makedirs(folder, exist_ok=True)
    chip.do_draw(folder, write(folder))
