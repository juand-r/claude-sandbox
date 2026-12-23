"""How good are the delays of engine T? The same transistor netlists on ngspice.

    python tests/tsim/spice.py cmos25_level49.txt

The argument is the SPICE model of a 0.25 um process that belongs to the book
J. Rabaey, A. Chandrakasan, B. Nikolic, Digital Integrated Circuits, 2nd ed.:
https://icbook.eecs.berkeley.edu/sites/icbook.eecs.berkeley.edu/files/cmos25_level49.txt
It is not ours, so it is not in this repository, and this comparison is not part of
the test suite. Needs ngspice. Takes about a minute.

Compared are the times at which nets pass half the supply. SPICE gets the sizes of
the transistors, their source and drain regions as flatten.py assumes them, and the
wires as capacitors. Everything else is its own business: currents, gate and
junction capacitances, coupling from gate to drain, slopes.
"""
import itertools
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter

import numpy as np
from bench import CELLS, Bench, random_bits
from cells import GND, LG, VDD, W_ACCESS, W_DRIVE, fets, logic
from engine import Engine
from flatten import CONTACTED, STACKED, Flat, flatten, ram_wires
from macros import RAM_COLS, RAM_ROWS, ram_block
from process import LAMBDA_UM, SUPPLY, diffusion_ff
from test_t_timing import MOSIS_STAGE_PS

LENGTH_OFFSET = 0.03           # um. XL in the model, which ngspice ignores
STEP = 2                       # ps between two points of the simulation
RAMP = 50                      # ps, edges at the inputs
OHMS = {"n": (8840, 19960), "p": (58920, 21950)}                     # as in tsim.c
NO_REGIONS = "ad=0 pd=0 as=0 ps=0"                                   # said explicitly, because ngspice makes some up otherwise


def model(path):
    """The typical transistors, without the frame of libraries around them."""
    text = open(path).read().replace("\r", "")
    typical = re.search(r"\.LIB TT\n(.*?)\.lib '<ModelFile>' MOS", text, re.S).group(1)
    return typical + re.search(r"\n\.LIB MOS\n(.*?)\n\.ENDL MOS", text, re.S).group(1)


def simulate(lines, watch, end, step=STEP):
    """Runs a circuit. Returns the times in ps and one row of voltages for each net in `watch`."""
    with tempfile.TemporaryDirectory() as folder:
        circuit, out = os.path.join(folder, "c.cir"), os.path.join(folder, "out")
        with open(circuit, "w") as f:
            f.write("\n".join(["* engine T against SPICE", *lines, ".options temp=25 reltol=0.002 method=gear", f".tran {step}p {end}p uic", ".control",
                               "set wr_singlescale", "run", f"wrdata {out} " + " ".join(f"v({n})" for n in watch), "quit", ".endc", ".end"]) + "\n")
        run = subprocess.run(["ngspice", "-b", circuit], capture_output=True, text=True, cwd=folder)       # it writes a log where it runs
        assert os.path.exists(out), run.stdout + run.stderr
        data = np.loadtxt(out)
    return data[:, 0] * 1e12, data[:, 1:].T


def crossings(t, v):
    """[(time, 1 if rising)] at half the supply."""
    above = v > SUPPLY / 2
    k = np.flatnonzero(above[1:] != above[:-1])
    return [(t[i] + (SUPPLY / 2 - v[i]) / (v[i + 1] - v[i]) * (t[i + 1] - t[i]), int(above[i + 1])) for i in k]


def transistor(kind, name, drain, gate, source, w, l, regions=NO_REGIONS):
    return f"m{name} {drain} {gate} {source} {'vdd' if kind == 'p' else '0'} {kind}mos w={w * LAMBDA_UM:.3f}u l={l * LAMBDA_UM + LENGTH_OFFSET:.3f}u {regions}"


def flat_cells(bench, wires=True):
    flat = Flat(bench.nets)
    for name, kind, pins, *_ in bench.cells:
        flat.add(name, fets(CELLS[kind]), dict(zip(CELLS[kind].pins, pins)))
        if wires:
            np.add.at(flat.pins, pins, 1)
    return flat


class Circuit:
    """A small circuit for both: engine T and SPICE."""

    def __init__(self, flat, models, constant=False):
        """constant: SPICE gets the capacitances of T for source and drain regions, instead of
        working out how they change with the voltage."""
        self.constant = constant
        self.models, self.names, self.arrays = models, flat.names, flat.arrays()
        flat.pins[:], flat.wire = 0, {}
        self.wire = self.arrays["cap"] - flat.arrays()["cap"]        # what is left without the wires belongs to the transistors
        self.t = Engine(self.names, self.arrays)
        self.stack = self.t.in_stack()

    def lines(self, sources):
        """sources: net -> its (time, value) points."""
        a, node = self.arrays, ["0", "vdd"] + [f"n{i}" for i in range(2, len(self.names))]
        out = [self.models, f"vdd vdd 0 {SUPPLY}"]
        for i in range(len(a["type"])):
            kind, ends = "np"[a["type"][i]], (a["drain"][i], a["source"][i])
            w, long = a["width"][i], [STACKED if self.stack[n] else CONTACTED for n in ends]
            if self.constant:
                regions = NO_REGIONS
                out += [f"c{i}{e} {node[n]} 0 {diffusion_ff(kind, w * x, 2 * x, 0):.4f}f" for e, n, x in zip("ds", ends, long)]
            else:
                regions = " ".join(f"a{e}={w * x * LAMBDA_UM ** 2:.4f}p p{e}={(w + 2 * x) * LAMBDA_UM:.4f}u" for e, x in zip("ds", long))
            out.append(transistor(kind, i, node[ends[0]], node[a["gate"][i]], node[ends[1]], a["width"][i], a["length"][i], regions))
        out += [f"c{i} {node[i]} 0 {self.wire[i]:.4f}f" for i in range(2, len(node)) if self.wire[i] > 0]
        for net, points in sources.items():
            out.append(f"v{net} {node[self.t.ids[net]]} 0 pwl(" + " ".join(f"{at}p {SUPPLY * v}" for at, v in points) + ")")
        given = {self.t.ids[net] for net in sources}
        return out + [f".ic v({node[i]})={SUPPLY * self.t.lib.t_value(i)}" for i in range(2, len(node)) if i not in given]

    def compare(self, start, moves, watch, gap=2000, step=STEP):
        """Changes one input after the other, `gap` ps apart. Returns {(move, net): (time in T,
        time in SPICE)} for every net in `watch` that changes once, then the times of the
        simulation and the voltages of these nets."""
        t = self.t
        assert t.inject(start) == 0
        # Only nets that no transistor drives get a voltage source. The others start at their value and are free.
        points = {net: [(0, v)] for net, v in start.items() if t.lib.t_drive(t.ids[net], v) == 0}
        for k, (net, v) in enumerate(moves):
            at, before = (k + 1) * gap, points[net][-1][1]
            points[net] += [(at - RAMP // 2, before), (at + RAMP // 2, v)]
        time, volts = simulate(self.lines(points), [f"n{t.ids[n]}" for n in watch], (len(moves) + 1) * gap, step)
        t.log()
        found = {}
        for k, (net, v) in enumerate(moves):
            t.drive(net, v)
            t.settle()
            events = [(t.names[e[1]], int(e[2]), int(e[0])) for e in t.events()]
            for net, u in zip(watch, volts):
                mine = [e[1:] for e in events if e[0] == net]
                spice = [(up, at - (k + 1) * gap) for at, up in crossings(time, u) if 0 <= at - (k + 1) * gap < gap]
                if len(mine) == len(spice) == 1 and mine[0][0] == spice[0][0]:
                    found[k, net] = mine[0][1], spice[0][1]
        return found, time, dict(zip(watch, volts))


def resistance(models, value, lines, ours):
    """Turns transistors on that connect `out`, with a large capacitor, to a supply. Returns the time
    until half the supply is reached, divided by the capacitance. `ours`: what T has for it."""
    farads = 200                                                     # fF
    time, (volts,) = simulate([models, f"vdd vdd 0 {SUPPLY}", f"vr r 0 {SUPPLY * value}", *lines, f"c1 out 0 {farads}f", f".ic v(out)={SUPPLY * (1 - value)}"],
                              ["out"], 4 * ours * farads / 1000, ours * farads / 1e6)
    theirs = (crossings(time, volts)[0][0] - 10.5) / farads * 1000
    return f"T {ours:6.0f} ohm, SPICE {theirs:6.0f}, ratio {ours / theirs:.2f}"


def step_on(kind):
    """Voltage of net g: the transistor of this kind is turned on at 10.5 ps."""
    on, off = (SUPPLY, 0) if kind == "n" else (0, SUPPLY)
    return f"vg g 0 pwl(0 {off} 10p {off} 11p {on})"


def transistors(models, netlist):
    """The resistance of single transistors, and of the two through which a memory cell pulls its line low."""
    _, a = flatten(netlist, [0x0F0F0F0F] * 4096, [0x0F0F0F0F] * 512)
    sizes = Counter(zip(["np"[t] for t in a["type"]], a["width"].tolist(), a["length"].tolist()))
    for (kind, w, l), count in sizes.most_common():
        for value in ((0, 1) if kind == "n" else (1,)):
            lines = [step_on(kind), transistor(kind, 1, "r", "g", "out", w, l)]
            print(f"  {kind} {w:2d} x {l} lambda, {count:6d} on the chip, passes {value}: " + resistance(models, value, lines, OHMS[kind][value] * l / w))
    pair = [step_on("n"), transistor("n", 1, "middle", "g", "out", W_ACCESS, LG), transistor("n", 2, "r", "vdd", "middle", W_DRIVE, LG), ".ic v(middle)=0"]
    print("  access transistor and pull-down in series, passing 0:  " + resistance(models, 0, pair, OHMS["n"][0] * LG * (1 / W_ACCESS + 1 / W_DRIVE)))


def gates(models):
    """Every static cell behind two inverters, with two inverters as load: from its input to its output."""
    everything = []
    for cell in CELLS.values():
        if cell.seq or not cell.stages:
            continue
        b, out = Bench(), cell.outputs[0]
        for p in cell.inputs:
            b.cell("INV", f"first{p}", f"in{p}", f"m{p}")
            b.cell("INV", f"second{p}", f"m{p}", p)
        b.cell(cell.name, "u", *cell.pins)
        for k in range(2):
            b.cell("INV", f"load{k}", out, f"z{k}")
        state = {p: 0 for p in cell.inputs}
        start, moves, tested = {f"in{p}": 0 for p in cell.inputs}, [], []

        def move(p, v):
            moves.append((f"in{p}", v))
            state[p] = v
        for values in itertools.product((0, 1), repeat=len(cell.inputs)):
            for p in cell.inputs:
                want = dict(zip(cell.inputs, values))
                if logic(cell, want)[out] == logic(cell, {**want, p: 1 - want[p]})[out]:
                    continue
                for q in cell.inputs:
                    if state[q] != want[q]:
                        move(q, want[q])
                move(p, 1 - state[p])
                tested.append((len(moves) - 1, p))
        found, *_ = Circuit(flat_cells(b), models).compare(start, moves, [*cell.inputs, out])
        delays = np.array([np.subtract(found[k, out], found[k, p]) for k, p in tested if (k, out) in found and (k, p) in found])
        assert len(delays) == len(tested), (cell.name, len(delays), len(tested))
        everything.append(delays)
        ratio = delays[:, 0] / delays[:, 1]
        print(f"  {cell.name:6s} {len(delays):3d} changes: T {delays[:, 0].mean():4.0f} ps, SPICE {delays[:, 1].mean():4.0f} ps, "
              f"ratio {ratio.mean():.2f} ({ratio.min():.2f} to {ratio.max():.2f})")
    d = np.concatenate(everything)
    print(f"  all {len(d)} changes: ratio {(d[:, 0] / d[:, 1]).mean():.2f} ({(d[:, 0] / d[:, 1]).min():.2f} to {(d[:, 0] / d[:, 1]).max():.2f})")


def ram_column(models, constant=False):
    """One column of the RAM with all its cells. A row is opened: the cell pulls one of the
    two lines low. The row is closed: the weak pull-up brings the line back. Then a cell is
    overwritten. Also shows by how much the stronger transistor wins, which T takes for granted."""
    own = re.compile(r"(bl|blb|x|wa|wb|q\[\d+\]|qb\[\d+\])\[0\]")
    column = [f for f in ram_block(RAM_ROWS, 32)[0] if own.fullmatch(f.s) or own.fullmatch(f.d)]
    inputs = [f"wl[{r}]" for r in range(RAM_ROWS)] + ["we[0]", "d[0]", "dn[0]"]
    flat = Flat([GND, VDD, *inputs])
    local = flat.add("ram", column, {n: i + 2 for i, n in enumerate(inputs)})
    flat.add_wires({n: i for n, i in local.items() if n not in inputs}, ram_wires(RAM_ROWS, RAM_COLS))
    r = random_bits(1)
    bits = [r.randrange(2) for _ in range(RAM_ROWS)]
    zero, one, gap = bits.index(0), bits.index(1), 40000
    start = {**{n: 0 for n in inputs}, **{f"ram.q[{i}][0]": b for i, b in enumerate(bits)}}
    moves = [(f"wl[{zero}]", 1), (f"wl[{zero}]", 0), (f"wl[{one}]", 1), (f"wl[{one}]", 0),
             ("dn[0]", 1), (f"wl[{one}]", 1), ("we[0]", 1), ("we[0]", 0), (f"wl[{one}]", 0)]
    words = ["read a 0", "close", "read a 1", "close", "", "open for writing", "write a 0", "end of the write", "close"]
    line, other, inverse, kept, low_side, written = watch = [
        "ram.bl[0]", "ram.blb[0]", "ram.x[0]", f"ram.q[{zero}][0]", f"ram.qb[{one}][0]", f"ram.q[{one}][0]"]
    found, time, volts = Circuit(flat, models, constant).compare(start, moves, watch, gap, 50)
    for (k, net), (ours, theirs) in found.items():
        print(f"  {words[k]}: {net} after {ours} ps in T, {theirs:.0f} ps in SPICE, ratio {ours / theirs:.2f}")
    during = [(time >= (k + 1) * gap) & (time < (k + 2) * gap) for k in range(len(moves))]
    print(f"  a cell pulls its line down to {volts[line][during[0]][-1]:.2f} V. Its own low side rises to at most "
          f"{max(volts[kept][during[0]].max(), volts[low_side][during[2]].max()):.2f} V when it is read")
    assert volts[kept][-1] < 0.1 and volts[written][during[3]][-1] > SUPPLY - 0.1, "reading has changed a cell"
    assert volts[written][-1] < 0.1 and (6, written) in found, "the write did not work"


def ring(models, wires, stages=31):
    b, end = Bench(), 12000
    b.cell("NAND2", "i0", f"n[{stages - 1}]", "on", "n[0]")
    for i in range(1, stages):
        b.cell("INV", f"i{i}", f"n[{i - 1}]", f"n[{i}]")
    c = Circuit(flat_cells(b, wires), models)
    assert c.t.inject({"on": 0}) == 0
    time, (volts,) = simulate(c.lines({"on": [(0, 0), (100, 0), (150, 1)]}), [f"n{c.t.ids['n[7]']}"], end)
    c.t.log()
    c.t.drive("on", 1)
    c.t.lib.t_settle(end)
    mine = [e[0] for e in c.t.events() if c.t.names[e[1]] == "n[7]" and e[2]]
    spice = [at for at, up in crossings(time, volts) if up]
    ours, theirs = ((x[-1] - x[1]) / (len(x) - 2) / (2 * stages) for x in (mine, spice))
    print(f"  {'with' if wires else 'without'} wires: T {ours:.0f} ps per stage, SPICE {theirs:.0f} ps, ratio {ours / theirs:.2f}")


def main(path):
    from lockstep import load_json
    from test_t_lockstep import ROOT
    models = model(path)
    print("Single transistors, resistance:")
    transistors(models, load_json(os.path.join(ROOT, "build", "netlist.json")))
    print("Static cells, delay:")
    gates(models)
    print("RAM column:")
    ram_column(models)
    print("The same, if in SPICE the capacitance of sources and drains did not change with the voltage either:")
    ram_column(models, constant=True)
    print(f"Ring of 31 inverters (MOSIS measured {MOSIS_STAGE_PS:.0f} ps per stage on silicon):")
    ring(models, False)
    ring(models, True)


if __name__ == "__main__":
    main(sys.argv[1])
