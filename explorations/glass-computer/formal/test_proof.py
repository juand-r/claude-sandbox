"""Tests of the proof tools, and of the steps that lie between the proof and the chip.

    .venv/bin/python -m pytest formal -q -s -p no:cacheprovider

- Do the two provers give the right answer when it is known?
- Does yosys, and the reader in prove.py, understand Verilog as iverilog does?
- Do the checks in wiring.py and blocks.py fail when something is broken?
- Does the whole netlist, with its storage and memory blocks and with a moving clock, run
  programs in step with the specification? The proof only knows the two halves of a cycle.
"""
import random
import re
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "tests/hw")]
import blocks  # noqa: E402
import programs  # noqa: E402
import wiring  # noqa: E402
from cells import CELLS  # noqa: E402
from cut import BUILD, OUT, cut, named_buses  # noqa: E402
from macros import ROM_ROWS  # noqa: E402
from aig import Graph, Reduced, abc_proves, can_be_one, translate  # noqa: E402

NETLIST = BUILD / "glass_netlist.v"


# -------------------------------------------------------------------- provers
KNOWN = """
module known(input wire a, b, output wire never, never_inverted, constant_one, constant_one_inverted, sometimes);
    wire p = a & b, q = a & ~b, r = ~a & b, s = ~a & ~b;
    assign never                 = p & q;             // the node that drives an output can
    assign never_inverted        = ~(p | q | r | s);  // stand for the output or for its opposite
    assign constant_one          = ~(p & r);
    assign constant_one_inverted = p | q | r | s;
    assign sometimes             = ~p;
endmodule
"""


def test_provers_on_known_answers(tmp_path):
    (tmp_path / "known.v").write_text(KNOWN)
    path = translate(["known"], [tmp_path / "known.v"])["known"]
    graph = Graph(path)
    for name in graph.outputs:
        never = name.startswith("never")
        assert (can_be_one(Reduced(graph), [name]) is None) == never, name
        assert abc_proves(path, graph, name) == never, name


# ---------------------------------------------------------------- translation
PORT = re.compile(r"^\s*(input|output)\s+(?:wire|reg)?\s*(?:\[(\d+):(\d+)\])?\s*(\\\S+|\w+)", re.M)


def ports_of(text, module):
    """[(direction, name, lowest bit, highest bit)]; the last two are None for a single bit."""
    text = text[re.search(rf"^module {module}\b", text, re.M).start():]
    text = text[:text.index("endmodule")]
    return [(d, name, low and int(low), high and int(high)) for d, high, low, name in PORT.findall(text)]


def width(port):
    return 1 if port[2] in (None, "") else port[3] - port[2] + 1


def simulate(folder, module, files, ports, vectors):
    """Outputs of a circuit without storage, from iverilog: a number per case and port."""
    wires, position = [], {"input": 0, "output": 0}
    for port in ports:
        name = {"input": "in", "output": "out"}[port[0]]
        wires.append(f".{port[1]} ({name}[{position[port[0]]} +: {width(port)}])")
        position[port[0]] += width(port)
    rows = []
    for vector in vectors:
        row = shift = 0
        for port in ports:
            if port[0] == "input":
                row |= vector[port[1]] << shift
                shift += width(port)
        rows.append(f"{row:x}")
    (folder / "in.hex").write_text("\n".join(rows))
    (folder / "bench.v").write_text(f"""module bench;
  reg [{position['input'] - 1}:0] in, vectors [0:{len(vectors) - 1}];
  wire [{position['output'] - 1}:0] out;
  integer i;
  {module} dut ({', '.join(wires)});
  initial begin
    $readmemh("{folder / 'in.hex'}", vectors);
    for (i = 0; i < {len(vectors)}; i = i + 1) begin in = vectors[i]; #1 $display("%h", out); end
  end
endmodule
""")
    subprocess.run(["iverilog", "-g2005", "-s", "bench", "-o", folder / "bench.vvp", folder / "bench.v", *files], check=True)
    lines = subprocess.run(["vvp", "-n", folder / "bench.vvp"], check=True, capture_output=True, text=True).stdout.split()
    out = []
    for line in lines:
        value, row = int(line, 16), {}                            # an x or z is an error here
        for port in ports:
            if port[0] == "output":
                row[port[1]] = value & (1 << width(port)) - 1
                value >>= width(port)
        out.append(row)
    assert len(out) == len(vectors)
    return out


def bit_names(port):
    name = port[1].lstrip("\\")
    return [name] if width(port) == 1 else [f"{name}[{i}]" for i in range(port[2], port[3] + 1)]


def random_vectors(rng, ports, count):
    """Random states with a real instruction most of the time, so that things happen."""
    vectors = []
    for _ in range(count):
        word, name, rs1, rs2, imm = programs.random_instruction(rng)
        state = programs.fuzz_state(rng, 4 * rng.randrange(4096), word, name, rs1, rs2, imm)
        registers = sum(value << 32 * (r - 1) for r, value in enumerate(state["regs"]) if r)
        likely = {"reset": 0, "ir": word, "rom_word": sum(word << 32 * bank for bank in range(16)),
                  "pc": state["pc"], "pc_held": state["pc"] >> 2, "now": state["time"], "time_held": state["time"],
                  "halted": 0, "halted_held": 0, "rs1": state["regs"][rs1], "rs2": state["regs"][rs2],
                  "regs_x_held": registers, "regs_x_shown": registers}
        vectors.append({port[1]: likely[port[1]] if port[1] in likely and rng.random() < 0.95 else rng.getrandbits(width(port))
                        for port in ports if port[0] == "input"})
    return vectors


@pytest.mark.parametrize("module", ["glass_cut", "glass_spec"])
def test_yosys_and_iverilog_read_the_same(module, tmp_path):
    """glass_cut is the circuit without storage. Every output, for random inputs."""
    OUT.mkdir(exist_ok=True)
    (OUT / "glass_cut.v").write_text(cut(NETLIST.read_text(), named_buses()))
    files = {"glass_cut": [HERE / "storage.v", OUT / "glass_cut.v"], "glass_spec": [HERE / "spec.v"]}[module]
    ports = ports_of(files[-1].read_text(), module)
    count, rng = 3000, random.Random(module)
    vectors = random_vectors(rng, ports, count)
    simulated = simulate(tmp_path, module, files, ports, vectors)

    graph = Graph(translate([module], files)[module])
    values = {name: rng.getrandbits(count) for name in graph.inputs if name.startswith("undefined")} | {None: (1 << count) - 1}
    for port in ports:
        if port[0] == "input":
            for i, name in enumerate(bit_names(port)):
                values[name] = sum((v[port[1]] >> i & 1) << c for c, v in enumerate(vectors))
    assert values.keys() - {None} == graph.inputs.keys()
    ours, outputs, moving = graph.evaluate(values, graph.outputs), 0, 0
    for port in ports:
        if port[0] == "output":
            for i, name in enumerate(bit_names(port)):
                theirs = sum((row[port[1]] >> i & 1) << c for c, row in enumerate(simulated))
                assert ours[name] == theirs, f"{name}, case {((ours[name] ^ theirs) & -(ours[name] ^ theirs)).bit_length() - 1}"
                outputs, moving = outputs + 1, moving + (0 < theirs < (1 << count) - 1)
    assert outputs == len(graph.outputs)
    print(f"\n{module}: {count} cases, {outputs} output bits the same, {moving} of them both 0 and 1 at times")


# ---------------------------------------------------------------- wiring.py
def broken(old, new):
    """The netlist with one change. old is a regular expression that fits once."""
    text, count = re.subn(old, new, NETLIST.read_text())
    assert count == 1, old
    return wiring.from_verilog(text)


@pytest.mark.parametrize("check, old, new", [
    # two drivers: the output of an AND joins the net of a register bit's neighbour
    ("drivers", r"(BUF4 \\regs\.late2\.cell \(.*)\.Y\(\\regs\.late2 \)", r"\1.Y(\\regs.late1 )"),
    # a shared line without its pull-up
    ("drivers", r"  LOAD .*\\regs\.line_a\[3\] .*\n", ""),
    # a ring of buffers
    ("order", r"(BUF4 \\regs\.late1\.cell \()\.A\(\\regs\.ck \)", r"\1.A(\\regs.late3 )"),
    # a latch enable that goes up and down again at an edge
    ("control_lines", r"NOR2 (\\regs\.both_low\.cell)", r"XOR2 \1"),
    # latches that open while the word lines are still high
    ("races", r"(NOR2 \\regs\.both_low\.cell \(.*)\\regs\.late3 ", r"\1\\regs.ck "),
])
def test_broken_wiring_is_found(check, old, new):
    checks = {"drivers": wiring.check_drivers, "order": wiring.check_order,
              "control_lines": wiring.check_control_lines, "races": wiring.check_races}
    circuit = wiring.from_verilog(NETLIST.read_text())
    checks[check](circuit)
    with pytest.raises(ValueError):
        checks[check](broken(old, new))


# ---------------------------------------------------------------- blocks.py
@pytest.fixture(scope="module")
def stubs():
    return {name: Graph(path) for name, path in translate(["DFF", "LAT", "REGBIT", "ROM", "RAM"], [HERE / "storage.v"]).items()}


def without(gate, *nodes):
    """Leaves out the one transistor with this gate between these nodes."""
    def change(transistors):
        out = [f for f in transistors if not (f.g == gate and {f.s, f.d} == set(nodes))]
        assert len(out) == len(transistors) - 1
        return out
    return change


def other_gate(gate, nodes, new):
    """Connects the gate of the one transistor between these nodes to another node."""
    def change(transistors):
        out = [replace(f, g=new) if f.g == gate and {f.s, f.d} == set(nodes) else f for f in transistors]
        assert sum(a != b for a, b in zip(out, transistors)) == 1
        return out
    return change


@pytest.mark.parametrize("change", [
    without("at[0]", "gnd", "r[4]"),                              # addresses 4 and 5 open row 4
    other_gate("ac[7]", ("gnd", "r[200]"), "at[7]"),              # row 200 never opens
    without("r[9]", "gnd", "bl[0]"),                              # one bit of the contents
    other_gate("en", ("bl[3]", "gbl[3]"), "vdd"),                 # a bank that is never off
])
def test_broken_rom_bank_is_found(change, stubs):
    words = [random.Random(row).getrandbits(32) | 1 for row in range(ROM_ROWS)]
    blocks.check_rom_bank(words, stubs["ROM"])
    with pytest.raises(ValueError):
        blocks.check_rom_bank(words, stubs["ROM"], change)


@pytest.mark.parametrize("found_by, change", [
    ("reads", without("at[1]", "gnd", "r[0]")),                   # address 2 opens two rows
    ("reads", other_gate("ws[3]", ("rdl[5]", "xa[101]"), "ws[4]")),   # a column that listens to the wrong word
    ("writes", without("wl[1]", "blb[77]", "qb[1][77]")),         # a cell that cannot be set to one
    ("writes", other_gate("we[9]", ("blb[75]", "wa[75]"), "we[8]")),  # a column in the wrong byte
])
def test_broken_ram_is_found(found_by, change, stubs):
    ram, rng = blocks.Ram(change), np.random.default_rng(1)
    with pytest.raises(ValueError):
        if found_by == "reads":
            blocks.check_ram_reads(ram, stubs["RAM"], rng)
        else:
            blocks.check_ram_writes(ram, rng, True)


@pytest.mark.parametrize("name, stage, expression", [
    ("DFF", "n3", ("and", "n2", "CK")),                           # takes D also while the clock is high
    ("DFF", "Q", ("and", "n3", "QN")),
    ("LAT", "rb", ("and", "sb")),                                 # forgets when it shuts
])
def test_broken_storage_cell_is_found(name, stage, expression, stubs, monkeypatch):
    stages = tuple((out, expression if out == stage else e) for out, e in CELLS[name].stages)
    assert stages != CELLS[name].stages
    monkeypatch.setitem(CELLS, name, replace(CELLS[name], stages=stages))
    with pytest.raises((ValueError, KeyError)):
        blocks.check_storage_cells(stubs)


# ------------------------------------------------------------- the whole chip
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
      #10 if (cycle >= 2) begin       // a reset takes two cycles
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


def run_side_by_side(folder, case, netlist):
    rng = random.Random(case["name"])
    for name, words, length in (("rom", case["rom"], 4096), ("tables", case["tables"], 512), ("ram", [rng.getrandbits(32) for _ in range(1536)], 1536)):
        (folder / f"{name}.hex").write_text("\n".join(f"{w:x}" for w in words + [0] * (length - len(words))))
    (folder / "bench.v").write_text(bench(case, [0] + [rng.getrandbits(32) for _ in range(15)]))
    subprocess.run(["iverilog", "-g2005", "-s", "bench", "-o", folder / "bench.vvp", folder / "bench.v", HERE / "spec.v", netlist], check=True)
    return subprocess.run(["vvp", "-n", "bench.vvp"], cwd=folder, check=True, capture_output=True, text=True).stdout.splitlines()


def test_whole_chip_in_step_with_the_specification(tmp_path):
    cycles = 0
    for case in programs.cases(seed=31, programs=12, fuzzes=0, cycles=600):
        if case["name"].startswith("program"):
            *messages, end = run_side_by_side(tmp_path, case, NETLIST)
            assert not messages, f"{case['name']}: {messages}"
            cycles += int(end.split()[0])
    print(f"\nwhole chip: {cycles} cycles, all state the same in each")
    assert cycles == 12 * (600 - 2)
