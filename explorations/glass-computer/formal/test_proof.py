"""Tests of the proof tools, and of the steps that lie between the proof and the chip.

    .venv/bin/python -m pytest formal -q -s -p no:cacheprovider

- Do the two provers give the right answer when it is known?
- Does yosys, and the reader in aig.py, understand Verilog as iverilog does?
- Do prove.py, wiring.py and blocks.py fail when something is broken?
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
sys.path.insert(0, str(HERE))
import blocks  # noqa: E402
import whole_chip  # noqa: E402
import wiring  # noqa: E402
from aig import Graph, Reduced, abc_proves, can_be_one, translate  # noqa: E402
from cells import CELLS  # noqa: E402
from cut import BUILD, cut, named_buses  # noqa: E402
from macros import ROM_ROWS  # noqa: E402
from mutate import random_inputs, to_columns  # noqa: E402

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
    path = translate(["known"], [tmp_path / "known.v"], tmp_path)["known"]
    graph = Graph(path)
    for name in graph.outputs:
        never = name.startswith("never")
        assert (can_be_one(Reduced(graph), [name]) is None) == never, name
        assert abc_proves(path, graph, name) == never, name


# ---------------------------------------------------------------- translation
def simulate(folder, module, graph, files, cases):
    """The outputs of a circuit without storage from iverilog, as Graph.evaluate gives them:
    bit -> a word with a bit per case."""
    wires, rows, width = [], [0] * len(cases), {"input": 0, "output": 0}
    for port in graph.ports:
        size, place = port.high - port.low + 1, width[port.direction]
        wires.append(f".\\{port.name} ({port.direction}s[{place} +: {size}])")
        width[port.direction] += size
        if port.direction == "input":
            rows = [row | case[port.name] << place for row, case in zip(rows, cases)]
    (folder / "inputs.hex").write_text("\n".join(f"{row:x}" for row in rows))
    (folder / "bench.v").write_text(f"""module bench;
  reg [{width['input'] - 1}:0] inputs, all [0:{len(cases) - 1}];
  wire [{width['output'] - 1}:0] outputs;
  integer i;
  {module} dut ({', '.join(wires)});
  initial begin
    $readmemh("{folder / 'inputs.hex'}", all);
    for (i = 0; i < {len(cases)}; i = i + 1) begin inputs = all[i]; #1 $display("%b", outputs); end
  end
endmodule
""")
    subprocess.run(["iverilog", "-g2005", "-s", "bench", "-o", folder / "bench.vvp", folder / "bench.v", *files], check=True)
    lines = subprocess.run(["vvp", "-n", folder / "bench.vvp"], check=True, capture_output=True, text=True).stdout.split()
    assert len(lines) == len(cases)
    columns = ["".join(column) for column in zip(*reversed(lines))][::-1]
    bits = [bit for port in graph.ports if port.direction == "output" for bit in port.bits().values()]
    return {bit: int(column, 2) for bit, column in zip(bits, columns, strict=True)}      # an x or z is an error


@pytest.mark.parametrize("module, count", [("glass_cut", 1000), ("glass_spec", 3000)])
def test_yosys_and_iverilog_read_the_same(module, count, tmp_path):
    """glass_cut is the circuit without storage. Every output, for random states."""
    (tmp_path / "glass_cut.v").write_text(cut(NETLIST.read_text(), named_buses()))
    files = {"glass_cut": [HERE / "storage.v", tmp_path / "glass_cut.v"], "glass_spec": [HERE / "spec.v"]}[module]
    graph = Graph(translate([module], files, tmp_path)[module])
    cases = random_inputs(random.Random(module), graph.ports, count)
    ours = graph.evaluate(to_columns(graph, cases), graph.outputs)
    theirs = simulate(tmp_path, module, graph, files, cases)
    assert ours.keys() == theirs.keys()
    assert not [name for name in ours if ours[name] != theirs[name]]
    moving = sum(0 < value < (1 << count) - 1 for value in ours.values())
    print(f"\n{module}: {count} cases, {len(ours)} output bits the same, {moving} of them both 0 and 1 at times")
    assert moving > 0.8 * len(ours)


def test_prove_reports_a_broken_circuit(tmp_path):
    """Register 7 is written when register 6 should be. prove.py has to say so."""
    text, count = re.subn(r"(BUF4 \\regs\.write\[7\]\.cell .*\\regs\.write_early)\[7\]", r"\1[6]", NETLIST.read_text())
    assert count == 1
    (tmp_path / "broken.v").write_text(text)
    run = subprocess.run([sys.executable, HERE / "prove.py", "--netlist", tmp_path / "broken.v", "--only", "registers",
                          "--folder", tmp_path], capture_output=True, text=True)
    assert run.returncode == 1, run.stdout + run.stderr
    assert "NOT TRUE: ['wrong_registers']" in run.stdout
    bits = [int(n) for n in re.findall(r"wrong_registers\[(\d+)\]", run.stdout)]
    number = int(re.search(r"^ *number = 0x(\w)$", run.stdout, re.M)[1], 16)
    assert {bit // 32 for bit in bits} == {7} and number in (6, 7), run.stdout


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


def test_another_circuit_than_the_drawn_one_is_found():
    drawn = wiring.from_json(BUILD / "netlist.json")
    wiring.check_same(wiring.from_verilog(NETLIST.read_text()), drawn)
    other = broken(r"(NAND2 \\target\.both_n\[17\]\.cell \(\.A\(\\pc)\[17\]", r"\1[18]")
    with pytest.raises(ValueError, match="target.both_n"):
        wiring.check_same(other, drawn)


# ---------------------------------------------------------------- blocks.py
@pytest.fixture(scope="module")
def stubs(tmp_path_factory):
    return blocks.storage_modules(tmp_path_factory.mktemp("storage"))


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
    ("holds", without("dis", "gnd", "r[7]")),                     # a row that dis does not close
    ("reads", without("at[1]", "gnd", "r[0]")),                   # address 2 opens two rows
    ("reads", other_gate("ws[3]", ("rdl[5]", "xa[101]"), "ws[4]")),   # a column that listens to the wrong word
    ("writes", without("wl[1]", "blb[77]", "qb[1][77]")),         # a cell that cannot be set to one
    ("writes", other_gate("we[9]", ("blb[75]", "wa[75]"), "we[8]")),  # a column in the wrong byte
    ("writes", other_gate("ws[3]", ("rdl[5]", "xa[101]"), "we[12]")),  # a read line that shows what is written
])
def test_broken_ram_is_found(found_by, change, stubs):
    ram, rng = blocks.Ram(change), np.random.default_rng(1)
    with pytest.raises(ValueError):
        if found_by == "holds":
            blocks.check_ram_holds(ram, rng)
        elif found_by == "reads":
            blocks.check_ram_reads(ram, stubs["RAM"], rng)
        else:
            blocks.check_ram_writes(ram, stubs["RAM"], rng, True)


@pytest.mark.parametrize("name, stage, expression", [
    ("DFF", "n3", ("and", "n2", "CK")),                           # takes D also while the clock is high
    ("DFF", "Q", ("and", "n3", "QN")),
    ("LAT", "rb", ("and", "sb")),                                 # forgets when it shuts
])
def test_broken_storage_cell_is_found(name, stage, expression, stubs, monkeypatch):
    stages = tuple((out, expression if out == stage else e) for out, e in CELLS[name].stages)
    assert stages != CELLS[name].stages
    monkeypatch.setitem(CELLS, name, replace(CELLS[name], stages=stages))
    with pytest.raises(ValueError):
        blocks.check_storage_cells(stubs)


@pytest.mark.parametrize("name", ["LAT", "REGBIT"])
def test_open_storage_cell_does_not_keep_its_bit(name):
    """The check that a closed cell keeps its bit, on cells that are open."""
    cell, (node, lets_in, data_pins) = blocks.Explorer(name), blocks.STORAGE[name]
    states = [s for s in cell.stable() if s[cell.names.index(lets_in)]]
    assert states
    for state in states:
        with pytest.raises(ValueError, match="unknown"):
            cell.keeps(state, node, data_pins)


# ------------------------------------------------------------- the whole chip
def test_whole_chip_in_step_with_the_specification():
    cycles = whole_chip.run(NETLIST, 31, 12, 600)
    print(f"\nwhole chip: {cycles} cycles, all state the same in each")


def test_whole_chip_is_not_the_same_after_a_change(tmp_path):
    """Register 7, bit 3 takes what is meant for bit 4."""
    line = re.search(r"  REGBIT \\regs\.x7\[3\]\.cell .*", NETLIST.read_text())[0]
    broken_line = line.replace("regs.new[3] ", "regs.new[4] ").replace("regs.new_n[3] ", "regs.new_n[4] ")
    (tmp_path / "broken.v").write_text(NETLIST.read_text().replace(line, broken_line))
    with pytest.raises(whole_chip.Difference):
        whole_chip.run(tmp_path / "broken.v", 31, 12, 600)
