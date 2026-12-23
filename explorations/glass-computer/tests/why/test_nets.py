"""The values that why/wires.mjs gives for the nets of the chip, against engine T.

    .venv/bin/python -m pytest -q -s tests/why/test_nets.py

Engine T knows nothing but the transistors of the schematic. It runs a few clock
cycles by itself, and then every net of the chip is compared: those between the
gates, the nodes inside the gates, the lines and all cells of the memories. So this
says that what the page colours is what the transistors do.

Nodes between two transistors that are cut off from everything keep an old charge.
wires.mjs calls them FLOATING and gives no value. The test makes sure that this is
said only of nodes that really are cut off in engine T at that moment.
"""
import json
import os
import random
import re
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path[:0] = [os.path.join(ROOT, "tsim"), os.path.join(ROOT, "hw"), os.path.join(ROOT, "tests", "hw")]
import programs  # noqa: E402
from cells import CELLS  # noqa: E402
from flatten import flatten  # noqa: E402
from lockstep import Lockstep, load_json  # noqa: E402

FLOATING = 2
AHEAD = 3                      # cycles that engine T runs by itself before the comparison
CYCLES = 600                   # length of a random program


def random_cases(seeds, looks):
    for seed in seeds:
        rng = random.Random(f"nets {seed}")
        c = programs.random_program(rng, f"nets {seed}", CYCLES)
        # Engine T cannot jump to another state in the middle of a run.
        events = [[cycle, {k: v for k, v in change.items() if k != "state"}] for cycle, change in c["events"]]
        yield {"rom": c["rom"], "tables": c["tables"], "events": events, "look": sorted(rng.sample(range(AHEAD + 1, CYCLES), looks))}


def in_javascript(cases, folder):
    """The cases with everything filled in, the names of the nets, and the values:
    one array per case, [cycle, 0 settled or 1 after the edge, net]."""
    given, out = os.path.join(folder, "cases.json"), os.path.join(folder, "nets")
    with open(given, "w") as f:
        json.dump(list(cases), f)
    subprocess.run(["node", os.path.join(ROOT, "tests", "why", "dump_nets.mjs"), given, out], check=True)
    found, data = load_json(out + ".json"), np.fromfile(out + ".bin", np.uint8)
    size, at = len(found["names"]), 0
    for c in found["cases"]:
        n = 2 * size * len(c["look"])
        c["values"] = data[at:at + n].reshape(-1, 2, size)
        at += n
    assert at == len(data)
    return found["cases"], found["names"]


class Transistors:
    """Engine T for one program, next to engine G, which brings it to the wanted cycle."""

    def __init__(self, case):
        self.netlist = load_json(os.path.join(ROOT, "build", "netlist.json"))
        names, self.arrays = flatten(self.netlist, case["rom"], case["tables"])
        self.both = Lockstep(names, self.arrays, case, self.netlist)
        self.names = names
        self.todo = list(case["events"])
        self.both.set_pads(0, 0)

    def pads(self):
        while self.todo and self.todo[0][0] == self.both.cycle:
            self.both.set_pads(**self.todo.pop(0)[1])

    def settled(self, cycle):
        """Every net at the end of a cycle. T takes over from G a few cycles before."""
        both = self.both
        while both.cycle < cycle - AHEAD:
            self.pads()
            both.alone(min(cycle - AHEAD, self.todo[0][0] if self.todo else cycle) - both.cycle)
        self.pads()
        both.start()
        while both.cycle <= cycle:
            self.pads()
            both.both(1)
        return both.t.values()

    def after_edge(self):
        """The clock goes high, and everything settles. Also brings G back in step."""
        self.both.t.drive("clk", 1)
        self.both.t.settle()
        return self.both.t.values()

    def cut_off(self, values):
        """Nets without a conducting path to a supply or a pad, worked out from the values of T."""
        a, pads = self.arrays, [n for port, n in self.netlist["ports"].items() if re.match(r"clk|reset|key", port)]
        on = values[a["gate"]] != a["type"]
        ends = np.stack([a["source"][on], a["drain"][on]])
        held = np.zeros(len(self.names), bool)
        held[[0, 1, *pads]] = True
        while True:
            more = held[ends[0]] | held[ends[1]]
            before = held.sum()
            held[ends[0][more]] = held[ends[1][more]] = True
            if held.sum() == before:
                return ~held


def after_edge_names(netlist):
    """Nets that keep the value they have just after the edge while the rest of the chip
    moves on: the clock and its copies, all outputs of flip-flops, latches and register
    lines, and what the clock locks inside the flip-flops."""
    pins = {name: dict(zip(CELLS[kind].pins, nets)) for name, kind, nets, _, _ in netlist["cells"]}
    clocked, names = {netlist["ports"]["clk"]}, ["clk"]
    size = 0
    while size != len(clocked):
        size = len(clocked)
        for name, kind, _, _, _ in netlist["cells"]:
            cell = CELLS[kind]
            if any(pins[name][p] in clocked for p in cell.inputs) and not cell.seq:
                clocked.update(pins[name][p] for p in cell.outputs)
    for name, kind, _, _, _ in netlist["cells"]:
        if kind == "DFF":
            names += [f"{name}.n2", f"{name}.n3"]
        if kind == "LAT":
            names += [f"{name}.sb", f"{name}.rb"]
        if kind == "REGBIT":
            names += [f"{name}.q", f"{name}.qb"]
        if kind in ("DFF", "LAT"):
            clocked.update(pins[name][p] for p in ("Q", "QN"))
    return names + [netlist["nets"][n] for n in clocked if n != netlist["ports"]["clk"]]


# With this seed somebody starts the real game after half a second.
GAMES = {name: {"pane": pane, "seconds": 4, "seed": 3} for name, pane in [("small game", "tests/why/squares.pane"), ("real game", "game/blocks.pane")]}


@pytest.mark.parametrize("what", ["random programs 0", "random programs 1", "random programs 2", *GAMES])
def test_every_net(what, tmp_path):
    looks = 60
    wanted = [{**GAMES[what], "awake": looks}] if what in GAMES else random_cases([int(what[-1])], looks)
    (case,), names = in_javascript(wanted, tmp_path)
    t = Transistors(case)
    ours = {n: i for i, n in enumerate(names)}
    assert set(ours) == set(t.names) and len(names) == len(t.names), "not the same nets"
    order = np.array([ours[n] for n in t.names])
    later = np.array([t.both.t.ids[n] for n in after_edge_names(t.netlist)])
    floating = 0
    for cycle, (settled, after) in zip(case["look"], case["values"]):
        found, mine = t.settled(cycle), settled[order]
        different = np.flatnonzero((found != mine) & (mine != FLOATING))
        assert not len(different), f"cycle {cycle}: {[(t.names[n], int(found[n]), int(mine[n])) for n in different[:10]]}"
        assert np.array_equal(mine == FLOATING, t.cut_off(found)), f"cycle {cycle}: not the same nodes are cut off"
        floating += (mine == FLOATING).sum()
        found = t.after_edge()[later]
        different = np.flatnonzero(found != after[order][later])
        assert not len(different), f"after cycle {cycle}: {[t.names[later[n]] for n in different[:10]]}"
    cycles = len(case["look"])
    print(f"\n{what}: {len(names)} nets in {cycles} cycles, all equal; {floating / cycles:.0f} of them cut off on average. "
          f"{len(later)} nets after the clock edge, all equal")
