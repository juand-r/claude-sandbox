"""Compares build/glass_netlist.v, simulated with iverilog, with engine G: every
net in every cycle from the reset on.

    python tests/hw/check_verilog.py [SEED PROGRAMS CYCLES]

In Verilog all flip-flops start with an unknown value (x). So this also shows that
two cycles of reset bring the machine into a known state from any state. A second
step reads the file with yosys, memory blocks as black boxes, and counts the cells.
"""
import collections
import os
import re
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hw")]
from native import STATE, Gates  # noqa: E402
from netlist import BUILD, load  # noqa: E402
from programs import cases  # noqa: E402
from verilog import escaped  # noqa: E402

NETLIST = os.path.join(BUILD, "glass_netlist.v")
RESET_CYCLES = 2


def bits_of(name, value, d):
    """Statements that force a value into a state word."""
    out = []
    for c in d["cells"]:
        m = re.fullmatch(re.escape(name) + r"(?:\[(\d+)\])?", c[0])
        if m and c[1] == "DFF":
            out.append(f"chip.{escaped(c[0] + '.cell')}.Q = {value >> int(m[1] or 0) & 1};")
    return out


def testbench(case, d, folder, ram, regs):
    """Runs the case and writes the values of all nets, once per cycle."""
    def dump(name, words):
        path = os.path.join(folder, name)
        with open(path, "w") as f:
            f.write("\n".join(f"{w:08x}" for w in words))
        return path
    rom, tables = case["rom"] + [0] * (4096 - len(case["rom"])), case["tables"] + [0] * (512 - len(case["tables"]))
    lines = []
    for m in d["macros"]:
        words = ram if m["name"] == "ram" else (rom if m["name"].startswith("rom") else tables)[256 * int(m["name"][3:]):][:256]
        lines.append(f'$readmemh("{dump(m["name"], words)}", chip.{escaped(m["name"])}.mem);')
    lines += [f"chip.{escaped(f'regs.x{r}[{i}].cell')}.q = {regs[r] >> i & 1};" for r in range(1, 16) for i in range(32)]
    events = []
    for cycle, change in case["events"]:
        todo = [f"{pad} = {change[pad]};" for pad in ("reset", "keys") if pad in change]
        for name, value in change.get("state", {}).items():
            todo += bits_of(name, value, d)
        events.append(f"if (cycle == {cycle}) begin {' '.join(todo)} end")
    pads = ", ".join([".clk(clk)", ".reset(reset)"] + [f".{escaped(f'key[{i}]')}(keys[{i}])" for i in range(6)])
    nets = ", ".join("chip." + escaped(n) for n in d["nets"][2:])
    return f"""module test;
  reg clk, reset;
  reg [5:0] keys;
  integer cycle, out;
  glass chip({pads});
  initial begin
    out = $fopen("{os.path.join(folder, 'nets.txt')}");
    {chr(10).join('    ' + s for s in lines).strip()}
    clk = 1; reset = 0; keys = 0;
    for (cycle = 0; cycle < {case['cycles']}; cycle = cycle + 1) begin
      #1;                                  // just after the rising edge
      {chr(10).join('      ' + s for s in events).strip()}
      #10 clk = 0;
      #10 $fdisplay(out, "%b", {{{nets}}});
      clk = 1;
    end
    $fclose(out);
  end
endmodule
"""


def compare(case, d, g):
    """Number of cycles compared."""
    with tempfile.TemporaryDirectory() as folder:
        g.power_up()
        g.load(case["rom"], case["tables"])
        bench = os.path.join(folder, "test.v")
        with open(bench, "w") as f:
            f.write(testbench(case, d, folder, g.ram.tolist(), g.regs.tolist()))
        program = os.path.join(folder, "test.vvp")
        subprocess.run(["iverilog", "-g2005", "-s", "test", "-o", program, bench, NETLIST], check=True)
        subprocess.run(["vvp", "-n", program], check=True)
        with open(os.path.join(folder, "nets.txt")) as f:
            rows = f.read().split()
    if len(rows) != case["cycles"]:
        raise SystemExit(f"{case['name']}: iverilog wrote {len(rows)} cycles")
    with_value = g.net_word >= 0
    events = list(case["events"])
    for cycle, row in enumerate(rows):
        while events and events[0][0] == cycle:
            change = events.pop(0)[1]
            if "reset" in change:
                g.set_reset(change["reset"])
            if "keys" in change:
                g.set_keys(change["keys"])
            g.force(change.get("state", {}))
        g.step(1)
        if cycle < RESET_CYCLES:
            continue
        simulated = np.concatenate([[0, 1], np.frombuffer(row.encode(), np.uint8) - ord("0")])      # x and z become large numbers
        bad = np.flatnonzero((simulated != g.nets()) & with_value)
        if len(bad):
            raise SystemExit(f"{case['name']} cycle {cycle}: {len(bad)} nets differ, among them "
                             + ", ".join(f"{d['nets'][n]} (Verilog {row[n - 2]}, engine G {g.nets()[n]})" for n in bad[:12]))
    return len(rows) - RESET_CYCLES


def count_cells(d):
    """yosys must find the same number of cells of every type."""
    text = subprocess.run(["yosys", "-p", f"read_verilog -DGLASS_BLACKBOX {NETLIST}; hierarchy -check -top glass; stat glass"], check=True, capture_output=True, text=True).stdout
    found = {m[1]: int(m[2]) for m in re.finditer(r"^     (\w+) +(\d+)$", text[text.rindex("Number of cells"):], re.M)}
    wanted = collections.Counter(c[1] for c in d["cells"]) + collections.Counter(m["kind"].upper() for m in d["macros"])
    if found != wanted:
        raise SystemExit(f"yosys finds {found}, the netlist has {dict(wanted)}")
    return sum(found.values())


def main(seed=1, programs=3, cycles=400):
    d, g, start, total = load(), Gates(), time.time(), 0
    for case in cases(seed, programs, 0, cycles):
        if case["name"].startswith("program"):
            total += compare(case, d, g)
    print(f"iverilog: {programs} programs, {total} cycles after reset, {int((g.net_word >= 0).sum())} nets in each, no difference, {time.time() - start:.0f} s")
    print(f"yosys: {count_cells(d)} cells and memory blocks, as many of every type as in the netlist")


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
