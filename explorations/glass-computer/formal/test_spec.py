"""Tests of the specification itself (spec.v). The circuit plays no part here.

A proof against a wrong specification is worth nothing. So spec.v is compared line by
line with the instruction table of the RISC-V manual, and run as a machine: on the
official RISC-V tests, and in step with engine E on random programs.
"""
import json
import random
import re
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "tests/hw")]
import programs  # noqa: E402
from aig import Graph, translate  # noqa: E402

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


# ------------------------------------------------------------- against engine E
RAM_BYTES = 4 * RAM_WORDS
STATE_BITS = {"pc": 32, "now": 32, "tone_p": 16, "tone_c": 16, "spk": 1, "k1": 6, "k2": 6, "halted": 1, "fault": 1}
STATE_WORDS = len(STATE_BITS) + 16 + 1                # state, registers, CRC of the RAM
WORDS_READ = ("ir", "rs1", "rs2", "table_word", "ram_word")


def to_bits(name, width, numbers):
    """A number per case -> a word per bit of the port, as Graph.evaluate takes it."""
    numbers = np.asarray(numbers, np.uint32)
    words = [int.from_bytes(np.packbits((numbers >> i & 1).astype(np.uint8), bitorder="little").tobytes(), "little")
             for i in range(width)]
    return {name: words[0]} if width == 1 else {f"{name}[{i}]": word for i, word in enumerate(words)}


def from_bits(graph, values, name, count):
    """The way back: the value of an output in every case."""
    total = np.zeros(count, np.uint32)
    for bit in graph.group(name):
        packed = np.frombuffer(values[bit].to_bytes((count + 7) // 8, "little"), np.uint8)
        index = int(bit[len(name) + 1:-1] or 0) if bit != name else 0
        total |= np.unpackbits(packed, bitorder="little", count=count).astype(np.uint32) << np.uint32(index)
    return total


def check_steps(spec, case, ram, record):
    """Every cycle of a case on its own: the state before it goes into the specification,
    and what comes out has to be the state that engine E has after it."""
    count = case["cycles"]
    pads, before, after = record[:, :2], record[:, 2:2 + STATE_WORDS], record[:, 2 + STATE_WORDS:]
    registers = before[:, len(STATE_BITS):-1]
    inputs = {None: (1 << count) - 1, **to_bits("reset", 1, pads[:, 0]), **to_bits("key", 6, pads[:, 1])}
    inputs |= {n: random.Random(n).getrandbits(count) for n in spec.inputs if n.startswith("undefined")}   # must not matter
    for i, (name, width) in enumerate(STATE_BITS.items()):
        inputs |= to_bits(name, width, before[:, i])
    words = dict.fromkeys(WORDS_READ, np.zeros(count, np.uint32))

    def outputs(*names):
        values = spec.evaluate(inputs | {k: v for n, w in words.items() for k, v in to_bits(n, 32, w).items()},
                               [bit for name in names for bit in spec.group(name)])
        return [from_bits(spec, values, name, count) for name in names]

    # First the numbers of the words that are read, then with these words everything else.
    rom, tables = (np.array(case[n] + [0] * (length - len(case[n])), np.uint32) for n, length in (("rom", ROM_WORDS), ("tables", TABLE_WORDS)))
    words["ir"] = rom[outputs("rom_index")[0]]
    rs1, rs2 = outputs("rs1_number", "rs2_number")
    rows = np.arange(count)
    words["rs1"], words["rs2"] = registers[rows, rs1 & 15], registers[rows, rs2 & 15]      # numbers above 15 must not matter
    table_index, ram_index, write, data = outputs("table_index", "ram_index", "ram_write", "ram_data")
    words["table_word"] = tables[table_index]
    ram, read, checksums = ram.copy(), np.zeros(count, np.uint32), np.zeros(count, np.uint32)
    ram_bytes = ram.view(np.uint8)
    for k in rows:
        index = ram_index[k]
        read[k] = ram[index] if index < RAM_WORDS else 0
        for byte in range(4):
            if write[k] >> byte & 1:
                ram_bytes[4 * index + byte] = data[k] >> 8 * byte & 0xFF
        checksums[k] = zlib.crc32(ram_bytes)
    words["ram_word"] = read

    assert np.array_equal(checksums, after[:, -1]), "RAM"
    for i, name in enumerate(STATE_BITS):
        ours = outputs(f"next_{name}")[0]
        bad = np.flatnonzero(ours != after[:, i])
        assert not len(bad), f"{case['name']}, cycle {bad[0]}: {name} is {ours[bad[0]]:x}, engine E has {after[bad[0], i]:x}"
    writes, number, value = outputs("reg_write", "reg_number", "reg_value")
    expected = registers.copy()
    expected[rows[writes == 1], number[writes == 1]] = value[writes == 1]
    bad = np.flatnonzero((expected != after[:, len(STATE_BITS):-1]).any(1))
    assert not len(bad), f"{case['name']}, cycle {bad[0]}: registers"
    return outputs("go", "stall", "bad", "ram_read", "table_read")


def test_in_step_with_engine_e(tmp_path):
    """Engine E was written by someone else from the same contract. The cases: every
    instruction with one or two bits of its word inverted, loads and stores at the edges of
    every memory, random instructions in random states, a sleeper, and random programs."""
    cases = list(programs.cases(seed=20, programs=40, fuzzes=12, cycles=600))
    (tmp_path / "cases.json").write_text(json.dumps(cases))
    subprocess.run(["node", HERE / "engine_e.mjs", tmp_path / "cases.json", tmp_path / "out"], check=True)
    out = np.fromfile(tmp_path / "out", np.uint32)
    spec = Graph(translate(["glass_spec"], [HERE / "spec.v"], tmp_path)["glass_spec"])
    reached, position = np.zeros(5, int), 0
    for case in cases:
        ram, position = out[position:position + RAM_WORDS], position + RAM_WORDS
        size = case["cycles"] * (2 + 2 * STATE_WORDS)
        record, position = out[position:position + size].reshape(case["cycles"], -1), position + size
        reached += [int(x.sum()) for x in check_steps(spec, case, ram, record)]
    assert position == len(out)
    print(f"\n{sum(c['cycles'] for c in cases)} cycles; go, stall, bad, loads from RAM and tables: {reached}")
    assert (reached > 1000).all()
