"""Runs the complete netlist in step with the specification, in iverilog.

    .venv/bin/python formal/whole_chip.py [SEED PROGRAMS CYCLES]

The proof knows the two halves of a clock cycle and the parts that were cut out. Here nothing
is cut: build/glass_netlist.v with its registers and memory blocks, a clock that goes up and
down, resets, key presses and random programs from tests/hw/programs.py. All registers and
counters are compared after every cycle, the RAM every 64 cycles.
"""
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from cut import BUILD, HERE

sys.path.insert(0, str(HERE.parent / "tests/hw"))
import programs  # noqa: E402

RAM_WORDS = 1536
RESET_CYCLES = 2                             # so many are needed to get from any state to a known one


class Difference(Exception):
    pass


def bench(case, start_registers):
    """The netlist and the specification side by side. After each cycle, with the clock low,
    all state is compared; the RAM every 64 cycles and at the end."""
    vectors = {"pc": (31, 2), "time": (31, 0), "tone_p": (15, 0), "tone_c": (15, 0), "k1": (5, 0), "k2": (5, 0)}
    names = {"time": "now"}
    ours = [f"chip.\\{v}[{i}] " for v, (high, low) in vectors.items() for i in range(high, low - 1, -1)]
    theirs = [f"spec.{names.get(v, v)}[{high}:{low}]" for v, (high, low) in vectors.items()]
    ours += [f"chip.\\regs.x{r}[{i}].cell .q" for r in range(1, 16) for i in range(31, -1, -1)]
    theirs += [f"spec.x[{r}]" for r in range(1, 16)]
    load = [f"chip.\\regs.x{r}[{i}].cell .q = {start_registers[r] >> i & 1};" for r in range(1, 16) for i in range(32)]
    load += [f"spec.x[{r}] = {start_registers[r]};" for r in range(16)]
    load += [f"for (i = 0; i < 256; i = i + 1) chip.\\{block}{n} .mem[i] = spec.{memory}[256 * {n} + i];"
             for block, memory, count in (("rom", "rom", 16), ("tab", "tables", 2)) for n in range(count)]
    events = []
    for cycle, change in case["events"]:
        todo = [f"{pad} = {change[pad]};" for pad in ("reset", "keys") if pad in change]
        for name, value in change.get("state", {}).items():
            assert name == "time"                                 # the only state that programs.py sets in a program
            todo += [f"chip.\\time[{i}].cell .Q = {value >> i & 1};" for i in range(32)] + [f"spec.now = 32'd{value};"]
        events.append(f"if (cycle == {cycle}) begin {' '.join(todo)} end")
    keys = ", ".join(f".\\key[{i}] (keys[{i}])" for i in range(6))
    line = "\n      ".join
    return f"""module bench;
  reg clk, reset, bad;
  reg [5:0] keys;
  integer cycle, i, compared;
  wire [2:0] pads_c, pads_s;
  glass chip(.\\clk (clk), .\\reset (reset), {keys}, .\\spk (pads_c[2]), .\\halted (pads_c[1]), .\\fault (pads_c[0]));
  glass_machine spec(.clk(clk), .reset(reset), .key(keys), .spk(pads_s[2]), .halted(pads_s[1]), .fault(pads_s[0]));
  initial begin
    clk = 1; reset = 0; keys = 0; bad = 0; compared = 0;
    #1 $readmemh("rom.hex", spec.rom); $readmemh("tables.hex", spec.tables); $readmemh("ram.hex", spec.ram);
    for (i = 0; i < 1536; i = i + 1) chip.ram.mem[i] = spec.ram[i];
      {line(load)}
    for (cycle = 0; cycle < {case['cycles']} && !bad; cycle = cycle + 1) begin
      {line(events)}
      #10 clk = 0;
      #10 if (cycle >= {RESET_CYCLES}) begin
        compared = compared + 1;
        bad = {{pads_c, {', '.join(ours)}}} !== {{pads_s, {', '.join(theirs)}}};
        if (bad) $display("cycle %0d: state differs, pc %h", cycle, spec.pc);
      end
      if (cycle % 64 == 63 || cycle == {case['cycles'] - 1})
        for (i = 0; i < 1536; i = i + 1)
          if (chip.ram.mem[i] !== spec.ram[i]) begin bad = 1; $display("cycle %0d: RAM word %0d differs", cycle, i); end
      clk = 1;
      #1;
    end
    $display("%0d cycles", compared);
    $finish(0);
  end
endmodule
"""


def run(netlist, seed, count, cycles):
    """Number of cycles compared. A Difference if there is any."""
    total = 0
    for case in programs.cases(seed, count, 0, cycles):
        if not case["name"].startswith("program"):
            continue
        rng = random.Random(case["name"])
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            for memory, words, length in (("rom", case["rom"], programs.ROM_WORDS), ("tables", case["tables"], programs.TABLE_WORDS),
                                          ("ram", [rng.getrandbits(32) for _ in range(RAM_WORDS)], RAM_WORDS)):
                (folder / f"{memory}.hex").write_text("\n".join(f"{w:x}" for w in words + [0] * (length - len(words))))
            (folder / "bench.v").write_text(bench(case, [0] + [rng.getrandbits(32) for _ in range(15)]))
            subprocess.run(["iverilog", "-g2005", "-s", "bench", "-o", folder / "bench.vvp", folder / "bench.v", HERE / "spec.v",
                            netlist], check=True)
            *messages, end = subprocess.run(["vvp", "-n", "bench.vvp"], cwd=folder, check=True, capture_output=True,
                                            text=True).stdout.splitlines()
        if messages:
            raise Difference(f"{case['name']}: {messages[0]}")
        if end != f"{cycles - RESET_CYCLES} cycles":
            raise RuntimeError(f"{case['name']} ended early: {end}")
        total += cycles - RESET_CYCLES
    return total


if __name__ == "__main__":
    seed, count, cycles = map(int, sys.argv[1:] or (1, 10, 600))
    print(f"{run(BUILD / 'glass_netlist.v', seed, count, cycles)} cycles of {count} programs, all state the same in each")
