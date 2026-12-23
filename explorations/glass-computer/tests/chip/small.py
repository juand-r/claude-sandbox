"""A small chip with everything that the real one has, for the tests: about a thousand gates, four
program banks, two table banks, a RAM of 16 rows with two words, supply rings and pads.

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
import route                                                           # noqa: E402
import standin                                                         # noqa: E402
from macros import ROM_BITS, ROM_ROWS                                  # noqa: E402

BITS, BANKS, RAM_ROWS, RAM_WORDS = 8, 4, 16, 2
WORD, BYTES = 32, 4                    # bits and bytes of a word in the real RAM
FILLED = 24                            # words of each bank that have ones in them


def netlist():
    """The stand-in with 8 bits. The memories have 32, so their pins k, k + 8, k + 16 and k + 24 share a wire."""
    n = standin.netlist(bits=BITS, regs=3, banks=BANKS, ram_words=RAM_WORDS)
    for m in n["macros"]:
        old = m["pins"]
        wide = {"gbl": ROM_BITS} if m["kind"] == "rom" else {"d": WORD, "dn": WORD, "rdl": WORD, "we": RAM_WORDS * BYTES}
        for pin, width in wide.items():
            narrow = sum(1 for p in old if p.startswith(pin + "["))
            m["pins"].update({f"{pin}[{k}]": old[f"{pin}[{k % narrow}]"] for k in range(width)})
        if m["kind"] == "ram":
            m.update(rows=RAM_ROWS, cols=RAM_WORDS * WORD)
    return n


def program(seed=5):
    """Banks with some random words each. The rest is empty, as in the real program."""
    r = random.Random(seed)
    banks = lambda count: [r.getrandbits(ROM_BITS) if k % ROM_ROWS < FILLED else 0 for k in range(count * ROM_ROWS)]
    return {"name": "random", "rom": banks(BANKS), "tables": banks(2)}


def write(folder):
    """Writes everything that layout/chip.py needs into the folder. Returns the path of the program."""
    with open(os.path.join(ROOT, "build", "abstract.json")) as f:
        real = json.load(f)
    abstract = {**real, "macros": {"rom": real["macros"]["rom"], "ram": ram.abstract(RAM_ROWS, RAM_WORDS * WORD)}}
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
