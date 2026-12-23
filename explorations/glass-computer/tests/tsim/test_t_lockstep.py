"""Engine T against engine G on the whole chip (needs build/netlist.json, gates.c and gates.json).

The programs come from tests/hw/programs.py. Every net of the chip that works a gate
is compared in every cycle, see tsim/lockstep.c."""
import json
import os
import random
import re
import subprocess
import sys

import numpy as np
import pytest
from bench import ROOT
from engine import Engine
from flatten import flatten
from lockstep import PADS, Difference, Lockstep, load_json, main, sample

sys.path.insert(0, os.path.join(ROOT, "tests", "hw"))
import programs  # noqa: E402

pytestmark = pytest.mark.skipif(not os.path.exists(os.path.join(ROOT, "build", "gates.json")), reason="engine G is not built")
CYCLES = 600


@pytest.fixture(scope="module")
def netlist():
    return load_json(os.path.join(ROOT, "build", "netlist.json"))


def case(seed):
    c = programs.random_program(random.Random(f"tsim {seed}"), f"tsim {seed}", CYCLES)
    return c, c["events"]


def sweep():
    """A program that writes every RAM word twice, the second time inverted, reads it back
    each time, and then reads every word of the table memory. Returns the image, the
    events and the number of cycles."""
    at, end, value, got = 1, 2, 3, 4
    e = programs.encode
    code = [e("lui", at, imm=programs.RAM >> 12), e("lui", end, imm=(programs.RAM >> 12) + 2), e("addi", end, end, imm=programs.RAM_BYTES - 0x2000)]
    loop = [e("add", value, value, at),                      # another pattern in every word
            e("sw", 0, at, value), e("lw", got, at), e("xori", value, value, imm=-1),
            e("sw", 0, at, value), e("lw", got, at), e("addi", at, at, imm=4)]
    code += loop + [e("bne", 0, at, end, -4 * len(loop))]
    code += [e("lui", at, imm=programs.TABLES >> 12), e("lui", end, imm=(programs.TABLES >> 12) + 1), e("addi", end, end, imm=programs.TABLE_BYTES - 0x1000)]
    code += [e("lw", got, at), e("addi", at, at, imm=4), e("bne", 0, at, end, -8), programs.EBREAK]
    r = random.Random("tsim sweep")
    image = {"rom": code, "tables": [r.getrandbits(32) for _ in range(programs.TABLE_WORDS)]}
    cycles = 2 + 3 + programs.RAM_BYTES // 4 * 8 + 3 + programs.TABLE_WORDS * 3 + 1
    return image, [[0, {"reset": 1}], [2, {"reset": 0}]], cycles


def engines(netlist, image, change=None):
    names, arrays = flatten(netlist, image["rom"], image["tables"])
    if change:
        change({n: i for i, n in enumerate(names)}, arrays)
    return Lockstep(names, arrays, image, netlist)


def report(name, both):
    s = both.stats
    print(f"\n{name}: {s.cycles} cycles, longest settling time {s.high} ps with the clock high, {s.low} ps low\n{both.coverage()}")


@pytest.mark.parametrize("seed", range(6))
def test_random_programs(netlist, seed):
    """Cycles 0 and 2 run on G alone, and T takes over: at the start, and where the clock counter jumps."""
    image, events = case(seed)
    both = engines(netlist, image)
    both.run(events, 1, CYCLES)
    assert both.stats.cycles == CYCLES - 2
    report(f"program {seed}", both)


def test_whole_memories(netlist):
    """Every RAM cell takes both values and is read, every word of the tables is read."""
    image, events, cycles = sweep()
    both = engines(netlist, image)
    both.run(events, 1, cycles)
    assert both.word("halted") == 0 and both.word("ir") == programs.EBREAK     # it got there, just now
    report("whole memories", both)
    seen = dict(zip(both.compared, both.seen()))
    assert all(v == 3 for n, v in seen.items() if re.match(r"(ram|tab\d)\.", n))


def test_forced_states(netlist):
    """Single instructions, legal and nearly legal, each in a random state of the whole machine.
    T must find nothing to change in the state in which G settles, and then runs one cycle."""
    count = 1000
    image = programs.fuzz(random.Random("tsim fuzz"), "tsim fuzz")
    both = engines(netlist, image)
    both.run([[2 * k, change] for k, change in image["events"][:count]], 1, 2 * count)
    assert both.stats.cycles == count
    report("forced states", both)


@pytest.mark.parametrize("seed", [0, 1])
def test_other_delays(netlist, seed):
    """The capacitance of every net is off by a factor of its own, between 1/2 and 2. The
    chip must still work: it may not depend on the delays we happen to estimate."""
    factors = 2 ** np.random.default_rng(seed).uniform(-1, 1, 200000)

    def vary(ids, a):
        a["cap"] = a["cap"] * factors[:len(a["cap"])].astype(np.float32)
    image, events = case(seed)
    both = engines(netlist, image, vary)
    both.run(events, 1, CYCLES)
    report(f"other delays {seed}", both)


def like_a_layout(names, arrays, r):
    """The same circuit as an extraction from drawn shapes would give it: nets and transistors
    in another order, source and drain changed about, wide transistors drawn as two fingers,
    some stacks drawn as two narrow ones side by side, no names inside stacks, and other
    capacitances."""
    names, cap, works = list(names), arrays["cap"].tolist(), set(arrays["gate"].tolist())
    fields = [k for k in arrays if k != "cap"]                 # type, strength, gate, source, drain, width, length
    assert fields == ["type", "strength", "gate", "source", "drain", "width", "length"]
    fets = list(zip(*(arrays[k].tolist() for k in fields)))
    widths = {}
    for _, _, _, a, b, w, _ in fets:
        widths.setdefault(a, []).append(w)
        widths.setdefault(b, []).append(w)
    twin = {}                                                  # net inside a stack -> the same place in the second stack
    for n, around in widths.items():
        if n > 1 and n not in works and len(around) == 2:
            names[n] = ""
            if min(around) >= 8 and r.random() < 0.3:
                twin[n] = len(names)
                names.append("")
                cap.append(cap[n])
    drawn = []
    for kind, strength, gate, a, b, w, l in fets:
        parts = [(a, b, w)]
        if w >= 16 or a in twin or b in twin:
            parts = [(a, b, w // 2), (twin.get(a, a), twin.get(b, b), w - w // 2)]
        for one, other, width in parts:
            drawn.append((kind, strength, gate, *r.sample((one, other), 2), width, l))
    r.shuffle(drawn)
    order = list(range(2, len(names)))
    r.shuffle(order)
    order = [0, 1, *order]                                     # which old net gets number k
    place = np.argsort(order)
    out = {k: np.array(v, arrays[k].dtype) for k, v in zip(fields, zip(*drawn))}
    for k in ("gate", "source", "drain"):
        out[k] = place[out[k]].astype(arrays[k].dtype)
    out["cap"] = np.array([cap[n] * r.uniform(0.7, 1.4) for n in order], arrays["cap"].dtype)
    return [names[n] or f"${k}" for k, n in enumerate(order)], out


def test_netlist_from_a_layout(netlist):
    """Nothing depends on the order of the file, on names inside stacks, or on how a transistor
    is drawn. Only the nets that work a gate need the names of the schematic."""
    image, events = case(0)
    names, arrays = flatten(netlist, image["rom"], image["tables"])
    other_names, other = like_a_layout(names, arrays, random.Random("tsim layout"))
    assert len(other["type"]) > len(arrays["type"]) + 1000 and len(other_names) > len(names) + 100
    both = Lockstep(other_names, other, image, netlist)
    both.run(events, 1, CYCLES)
    assert both.stats.cycles == CYCLES - 2
    print(f"\n{len(names)} nets and {len(arrays['type'])} transistors became {len(other_names)} and {len(other['type'])}")
    report("as from a layout", both)


def test_pieces(netlist):
    """A run that starts in the middle, from the state of G, meets the same values, and
    the same times: nothing that matters is missing from the state."""
    image, events = case(1)
    both = engines(netlist, image)
    both.run(events, 1, 400)
    whole = both.t.values()
    both.run(events, 250, 400)
    assert both.stats.cycles == 150
    different = np.flatnonzero(both.t.values() != whole)
    assert both.t.in_stack()[different].all()


RECORD = """
import { readFileSync, writeFileSync } from "node:fs";
import { crc32 } from "./emu/crc.mjs";
import { Machine } from "./emu/machine.mjs";
import { record } from "./emu/runs.mjs";
const [program, out, cycles] = process.argv.slice(1), image = JSON.parse(readFileSync(program, "utf8"));
const image_crc32 = crc32(new Uint32Array(image.tables), crc32(new Uint32Array(image.rom)));
writeFileSync(out, JSON.stringify({ image_crc32, ...record(new Machine(image), { cycles: Number(cycles), keys: [] }) }));
"""


def test_recorded_run(tmp_path, monkeypatch, capsys):
    """The command line with a recording from the emulator: it must end in the recorded state.
    Another state and another program are refused."""
    image, _, cycles = sweep()
    program, run = tmp_path / "sweep.json", tmp_path / "run.json"
    program.write_text(json.dumps(image))
    subprocess.run(["node", "--input-type=module", "-e", RECORD, program, run, str(cycles)], cwd=ROOT, check=True)
    recording = load_json(run)
    monkeypatch.setattr(sys, "argv", ["lockstep.py", str(program), "--run", str(run), "--part", "9/9"])

    def play(**change):
        run.write_text(json.dumps({**recording, **change}))
        main()
    play()
    assert "The state after the last cycle is the recorded one" in capsys.readouterr().out
    monkeypatch.setattr("lockstep.TICK", 1000)
    monkeypatch.setattr(sys, "argv", ["lockstep.py", str(program), "--run", str(run), "--every", "5"])
    play()
    out, chosen = capsys.readouterr().out, set().union(*(range(max(a, 1), b) for a, b in sample(1, cycles, 5)))
    assert f"no difference in {len(chosen)} cycles" in out and 3000 < len(chosen) < 5000
    assert "The state after the last cycle is the recorded one" in out
    with pytest.raises(AssertionError, match="another program"):
        play(image_crc32=recording["image_crc32"] ^ 1)
    with pytest.raises(AssertionError, match="the recording ends with"):
        play(final={**recording["final"], "ram_crc32": recording["final"]["ram_crc32"] ^ 1})


def test_slowest_cycles(netlist):
    """The replay of the slowest cycles ends at the times and nets that the whole run
    reported, and does not touch what was counted there."""
    image, events = case(0)
    both = engines(netlist, image)
    both.run(events, 1, 300)
    stats = both.stats
    for phase in ("high", "low"):
        cycle, path = both.slowest(stats, events, 1, phase)
        assert cycle == getattr(stats, phase + "_cycle")
        time, net, _ = path[-1]
        assert (time, net) == (getattr(stats, phase), both.t.names[getattr(stats, phase + "_net")])
        assert path[0][:2] == (0, "clk") and all(a[0] <= b[0] for a, b in zip(path, path[1:]))
    assert stats.cycles == 298


# ---- does it notice? Every fault below must be found, and found in the right place.

def fails(both, events, end=CYCLES):
    with pytest.raises(Difference) as e:
        both.run(events, 1, end)
    return str(e.value)


@pytest.mark.parametrize("what,index,bit,name", [("regs", 9, 13, "regs.x9[13].q"), ("ram", 700, 21, "ram.q[87][149]")])
def test_flipped_memory_bit_in_g(netlist, what, index, bit, name):
    image, events = case(2)
    both = engines(netlist, image)
    both.run(events, 1, 100)
    getattr(both, what)[index] ^= 1 << bit
    with pytest.raises(Difference, match=name.replace("[", r"\[")):
        both.both(1)


@pytest.mark.parametrize("engine", ["t", "g"])
def test_pad_changes_in_one_engine_only(netlist, engine):
    """This must be noticed in the same cycle. Nothing else is wrong yet, so it takes both
    halves of the comparison: nets that have changed in T, and nets that have changed in G."""
    image, events = case(2)
    both = engines(netlist, image)
    both.run(events, 1, 100)
    both.set_pads(keys=0)
    both.both(5)
    getattr(both.lib, engine + "_set_keys")(1)
    with pytest.raises(Difference, match=r"cycle 105: (.|\n)*key\[0\]: T has %d, G has %d" % (engine == "t", engine == "g")):
        both.both(10)


def test_wrong_instruction_bit(netlist):
    image, events = case(3)
    other = {**image, "rom": list(image["rom"])}
    other["rom"][0] ^= 1 << 30
    names, arrays = flatten(netlist, other["rom"], other["tables"])
    message = fails(Lockstep(names, arrays, image, netlist), events)
    began = re.findall(r"(\S+): .* with equal inputs", message)
    assert "rom0.bl[30]" in began and len(began) <= 2 and "ir[30]" in message


def test_swapped_inputs(netlist):
    """Two transistors of the adder have each other's gate connection: bits 4 and 5 of the sum get the wrong carry."""
    def swap(ids, a):
        one, two = (np.flatnonzero(a["gate"] == ids[f"adder.carry[{i}]"])[0] for i in (4, 5))
        a["gate"][[one, two]] = a["gate"][[two, one]]
    image, events = case(4)
    assert re.search(r"sum\[[45]\]", fails(engines(netlist, image, swap), events))


@pytest.mark.parametrize("node", ["ram.q[87][149]", "regs.x9[13].q", "result[7]", "rom0.r[0]"])
def test_missing_transistor(netlist, node):
    """The first n transistor that pulls this net low is gone."""
    def cut(ids, a):
        t = np.flatnonzero((a["type"] == 0) & (a["drain"] == ids[node]))[0]
        a["source"][t] = a["drain"][t]
    image, events = case(5)
    fails(engines(netlist, image, cut), events)


def test_shortcut_finds_the_same(netlist):
    """Most of the time only nets that have just changed are compared. On broken netlists
    this must end in the same cycle and with the same words as comparing all nets after
    every cycle. The faults: a transistor of the logic is missing, or works by another net."""
    image, events = case(6)
    both = engines(netlist, image)
    names, good = both.t.names, both.t.arrays
    r = random.Random("tsim faults")
    logic = [n for n, name in enumerate(names) if n > 1 and not re.match(r"(ram|rom\d|tab\d)\.", name)]
    candidates = np.flatnonzero(np.isin(good["gate"], logic) & np.isin(good["drain"], logic))
    found = []
    for k in range(24):
        broken = {key: a.copy() for key, a in good.items()}
        t = r.choice(candidates)
        if k % 2:
            broken["gate"][t] = r.choice(logic)
        else:
            broken["source"][t] = broken["drain"][t]
        both.t = Engine(names, broken, PADS, both.lib)
        ends = []
        for both.all_after in (1, 100):
            try:
                both.run(events, 1, CYCLES)
                ends.append("no difference")
            except Difference as e:
                ends.append(str(e))
        assert ends[0] == ends[1]
        found.append(ends[0] != "no difference")
    print(f"\n{sum(found)} of {len(found)} faults noticed")
    assert sum(found) > len(found) / 3
