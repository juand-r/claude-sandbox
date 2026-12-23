"""Do all descriptions of the circuit agree? Engine G, the plain evaluator, the
Verilog and engine E, on random programs. About a minute and a half.

The mutation check (mutation.py) takes longer and is run by hand.
"""
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "hw")]
import check_scalar  # noqa: E402
import check_verilog  # noqa: E402
import gates  # noqa: E402
import prove  # noqa: E402
from cells import CELLS  # noqa: E402
from native import Gates  # noqa: E402
from netlist import load  # noqa: E402
from programs import cases  # noqa: E402
from scalar import Scalar  # noqa: E402

# Nets that hold the same value at the end of every cycle: the clock and its
# copies, and what is only open while the clock is high.
CLOCK = r"(clk|(pc|timer|tone|keys|decode|regs)\.ck|memctl\.clock_low|regs\.(late\d|both_low|open|shut_early|shut|write_early|write))(\[\d+\])?"


def rewired(part, pin, net):
    """The circuit with one pin of a cell or memory block connected to another net."""
    d = load()
    n = d["nets"].index(net)
    for m in d["macros"]:
        if m["name"] == part:
            m["pins"][pin] = n
    for name, type_, nets, _, _ in d["cells"]:
        if name == part:
            nets[CELLS[type_].pins.index(pin)] = n
    assert d != load(), "nothing was changed"
    return d


def node(*args):
    done = subprocess.run(["node", *args], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    return done.stdout


def test_every_net_against_the_plain_evaluator():
    """Finds mistakes of the generator hw/gates.py. Also coverage: every net must
    have been both high and low."""
    cycles, settled, any_time = check_scalar.main(1, 40, 2, 400)
    assert cycles > 40000
    assert [n for n in settled if not re.fullmatch(CLOCK, n)] == []
    assert any_time == []


@pytest.mark.parametrize("part, pin, net, message", [
    ("adder.half[3]", "A", "sum[3]", "a loop of gates"),
    ("regs.data[0]", "D", "regs.data_n[0]", "does not settle"),
    ("ram", "ac[0]", "memctl.at[0]", "exactly one open row"),
    ("ram", "dis", "halted", "exactly one open row"),
    ("ram", "dn[0]", "storealign.line[0]", "a RAM bit is told"),
    ("regs.x1[0]", "WN", "regs.new[0]", "a register bit is told"),
    ("pc[2]", "CK", "gnd", "state differs"),
    ("logic.and[7]", "A", "opb[7]", "nets differ"),
])
def test_the_plain_evaluator_raises_the_alarm(part, pin, net, message):
    """One wrong connection for every way in which the comparison can fail."""
    with pytest.raises((ValueError, RuntimeError, check_scalar.Mismatch), match=message):
        s, g = Scalar(rewired(part, pin, net)), Gates()
        for case in cases(1, 2, 1, 400):
            check_scalar.run_case(case, g, s, *check_scalar.nothing_seen(s))


@pytest.mark.parametrize("part, pin, net, harmless", [
    ("shifter.after16[0]", "S", "shifter.turn16[1]", True),       # another copy of the same signal
    ("pcinc.carry[20]", "A", "pc[23]", True),                     # matters only for addresses that are a fault anyway
    ("rom3", "en", "romsel.ac10_n[0]", True),                     # all rows are held closed
    ("shifter.after16[0]", "S", "shifter.turn8[0]", False),
    ("pcinc.carry[13]", "A", "pc[23]", False),
    ("rom3", "en", "halted", False),
    ("romsel.ac12_n[1]", "B", "halted_n", False),                 # matters only after an ecall in this bank
    ("regs.write[7]", "A", "regs.both_low", False),
    ("fault", "CK", "clk", True),
    ("fault", "CK", "pc.go_n", False),
])
def test_the_prover(part, pin, net, harmless):
    """prove.py decides which changes of the mutation check are harmless. If it said so
    too easily, holes in the tests would stay hidden."""
    found = prove.difference(load(), rewired(part, pin, net))
    assert (found is None) == harmless, found


def test_what_the_prover_takes_for_granted():
    prove.check_can_occur(load())


def test_against_engine_e():
    """Finds mistakes in the circuit, and in engine E."""
    out = node(os.path.join(HERE, "lockstep.mjs"), "1", "200", "4", "600")
    print(out)
    reached = {line[11:] for line in out.splitlines() if re.match(r" *\d+  ", line)}
    for what in ("halted", "in reset", "wfi asleep", "wfi with tick", "fault: illegal instruction", "fault: fetch above the program memory",
                 "ecall, stops", "ebreak, stops", "fence", "jal, fault", "jalr, fault", "beq taken, fault", "lw KEYS", "lw TIME", "lw TONE", "sw TONE",
                 "lw 0x4000C, fault", "sw 0x4000C, fault", "sw KEYS, fault", "sw TIME, fault", "sb TONE, fault", "lb KEYS, fault", "sw tables, fault",
                 "lw misaligned, fault", "sh misaligned, fault", "sb RAM", "sh RAM", "sw RAM", "lbu tables", "lhu tables"):
        assert what in reached, f"no case of: {what}"


def test_wrong_guess_for_the_carries(tmp_path):
    """Engine G guesses the carries of an adder and then evaluates the gates until
    nothing changes. With a guess that is nearly always wrong the result must be the
    same: it comes from the gates, not from the guess."""
    with open(os.path.join(gates.BUILD, "gates.c")) as f:
        text = f.read()
    guess = "return (g + p) ^ g ^ p;"
    assert text.count(guess) == 1
    changed = str(tmp_path / "gates.c")
    with open(changed, "w") as f:
        f.write(text.replace(guess, "return 0;"))
    gates.compile_c(changed, str(tmp_path), "gates", native=False)
    node(os.path.join(HERE, "lockstep.mjs"), "2", "40", "2", "600", str(tmp_path))


def test_real_programs():
    """The official RISC-V tests and the recorded runs on engine G."""
    print(node("--test", "--test-reporter=tap", os.path.join(HERE, "images.test.mjs"))[-300:])


def test_verilog():
    """Finds mistakes in hw/verilog.py, and state that a reset does not clear."""
    check_verilog.main(1, 3, 400)
