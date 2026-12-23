"""Tests of the specification itself (spec.v). The circuit plays no part here.

A proof against a wrong specification is worth nothing. So spec.v is compared line by
line with the instruction table of the RISC-V manual, and run as a machine: on the
official RISC-V tests, and in step with engine E on random programs.
"""
import json
import re
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LISTING = ROOT / "tests/emu/rv32i-listing.txt"      # the manual's table, unchanged
IMAGES = ROOT / "build/riscv-tests"                 # node tests/emu/riscv-tests/build.mjs

USES = {"R": "rd rs1 rs2", "I": "rd rs1", "S": "rs1 rs2", "B": "rs1 rs2", "U": "rd", "J": "rd", "SYS": ""}


def field_width(text):
    """Bits taken by one field of the manual's table, for example imm[12|10:5]."""
    fixed = {"rd": 5, "rs1": 5, "rs2": 5, "shamt": 5, "fm": 4, "pred": 4, "succ": 4}
    if text in fixed:
        return fixed[text]
    ranges = re.fullmatch(r"imm\[(.*)\]", text).group(1).split("|")
    return sum(int(r.split(":")[0]) - int(r.split(":")[-1]) + 1 for r in ranges)


def manual():
    """name -> (32 characters 0, 1 or ?; set of field names)."""
    out = {}
    for line in LISTING.read_text().splitlines():
        if "+^|" not in line:
            continue
        fields, name = line.replace("\\|", "/").split("<|")
        fields = [f.strip().replace("/", "|") for f in re.split(r"\d+\+\^\|", fields)[1:]]
        bits = "".join(f if set(f) <= set("01") else "?" * field_width(f) for f in fields)
        assert len(bits) == 32, line
        out[name] = bits, set(fields)
    return out


def specification():
    """The same from spec.v: name -> (pattern, set of register fields it uses)."""
    text = (HERE / "spec.v").read_text()
    lines = re.findall(r"32'b([01?_]+):\s*\{op, uses\} = \{(\w+),\s*(\w+)\}", text)
    letters = dict(re.findall(r"\b([RISBUJ]|SYS) = 3'b(\d+)", text))
    for letter, names in USES.items():
        assert letters[letter] == "".join(str(int(r in names.split())) for r in ("rd", "rs1", "rs2"))
    out = {name: (bits.replace("_", ""), set(USES[letter].split())) for bits, name, letter in lines}
    assert len(out) == len(lines)
    return out


def test_decoder_is_the_table_of_the_manual():
    theirs, ours = manual(), specification()
    # Two special cases of FENCE have lines of their own in the manual.
    for name in ("FENCE.TSO", "PAUSE"):
        bits, _ = theirs.pop(name)
        assert all(f in ("?", b) for f, b in zip(theirs["FENCE"][0], bits))
    assert sorted(ours) == sorted(theirs) and len(ours) == 41
    for name, (bits, fields) in theirs.items():
        registers = fields & {"rd", "rs1", "rs2"}
        if name == "FENCE":
            registers = set()         # "base implementations shall ignore these fields"
        assert ours[name] == (bits, registers), name


@pytest.fixture(scope="session")
def simulator(tmp_path_factory):
    out = tmp_path_factory.mktemp("spec") / "spec.vvp"
    subprocess.run(["iverilog", "-g2005", "-Wall", "-o", out, HERE / "spec_tb.v", HERE / "spec.v"], check=True)
    return out


ROM_WORDS, TABLE_WORDS, RAM_WORDS = 4096, 512, 1536


def junk(count, seed):
    """Start values, so that nothing hides behind zeros."""
    return [(i * 0x9E3779B9 ^ seed * 0x5A5A5A5B) & 0xFFFFFFFF for i in range(1, count + 1)]


def simulate(simulator, folder, image, inputs, *flags, regs=None, ram=None):
    """Run spec.v. inputs has one (reset, keys) per cycle. Returns the printed lines."""
    def hex_file(name, words, length, digits=8):
        path = folder / f"{name}.hex"
        words = [w & 0xFFFFFFFF for w in words] + [0] * (length - len(words))
        path.write_text("".join(f"{w:0{digits}x}\n" for w in words))
        return f"+{name}={path}"

    args = [hex_file("rom", image["rom"], ROM_WORDS), hex_file("tables", image["tables"], TABLE_WORDS),
            hex_file("ram", ram or junk(RAM_WORDS, 1), RAM_WORDS), hex_file("regs", regs or junk(16, 2), 16),
            hex_file("inputs", [r << 6 | k for r, k in inputs], len(inputs), 2), f"+cycles={len(inputs)}"]
    run = subprocess.run(["vvp", "-n", simulator, *args, *flags], check=True, capture_output=True, text=True)
    return run.stdout.splitlines()


def state(line):
    names = "cycle pc time tone_p tone_c spk k1 k2 halted fault".split()
    words = line.split()
    out = dict(zip(names, [int(words[0])] + [int(w, 16) for w in words[1:10]]))
    out["x"] = [0] + [int(w, 16) for w in words[10:]]
    return out


def official_tests():
    images = sorted(IMAGES.glob("*.json"))
    assert len(images) == 41, f"{IMAGES}: build the images with node tests/emu/riscv-tests/build.mjs"
    return images


@pytest.mark.parametrize("path", official_tests(), ids=lambda p: p.stem)
def test_official_riscv_test(simulator, tmp_path, path):
    """The test program halts with a0 = 0 and gp = 1 when all its cases are right."""
    inputs = [(1, 0)] * 2 + [(0, 0)] * 20000
    end = state(simulate(simulator, tmp_path, json.loads(path.read_text()), inputs, "+untilhalt")[-1])
    assert end["halted"] == 1 and end["fault"] == 0, end
    assert end["x"][10] == 0 and end["x"][3] == 1, f"test {end['x'][3] >> 1} failed"
