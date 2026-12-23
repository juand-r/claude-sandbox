"""The interface of engine T: files, clock cycles, and the WebAssembly build."""
import json
import os
import re
import struct
import subprocess

import numpy as np
import pytest
from bench import ROOT, Bench
from flatten import encode, flatten, read, write
from engine import u32p
from lockstep import HALF, PADS, Lockstep, load_json
from test_t_lockstep import case

NONE = 0xFFFFFFFF


def divider():
    """A flip-flop that changes with every clock, and a second one that follows key 0."""
    b = Bench()
    b.cell("BUF4", "ckbuf", "clk", "ck")
    b.cell("DFF", "half", "qn", "ck", "q", "qn")
    b.cell("DFF", "sync", "key[0]", "ck", "k", "kn")
    b.cell("NOR2", "off", "reset", "k", "z")
    for i in range(1, 6):
        b.cell("INV", f"unused{i}", f"key[{i}]", f"u[{i}]")
    t = b.engine(pins=PADS)
    assert t.inject({**{p: 0 for p in PADS}, "q": 0, "k": 0}) == 0
    return t


def test_clock_cycles():
    t = divider()
    t.log()
    for i in range(1, 9):
        key = i in (3, 4)
        t.lib.t_set_keys(int(key))
        assert t.cycle(20000, 20000) == 0
        assert t["q"] == i % 2 and t["clk"] == 0                  # one change per rising edge
        assert t["k"] == (i in (4, 5))                             # the pad of the cycle before
        events = t.events()
        assert events[0].tolist() == [0, t.ids["clk"], 1, NONE]
        pads = [e.tolist() for e in events if t.names[e[1]] == "key[0]"]
        assert pads == ([[2000, t.ids["key[0]"], int(key), NONE]] if i in (3, 5) else [])   # pads change 2 ns after the edge
        fall = next(k for k, e in enumerate(events) if t.names[e[1]] == "clk" and e[2] == 0)
        assert events[fall].tolist() == [20000, t.ids["clk"], 0, NONE]
        assert (np.diff(events[:, 0]) >= 0).all()
        causes = events[:, 3]
        assert all(c == NONE or c < k for k, c in enumerate(causes))
    info = t.info
    assert info["cycles"] == 8 and 0 < info["last_high"] < 20000 and 0 < info["last_low"] < 20000


def test_reset_pad():
    t = divider()
    assert t["z"] == 1
    t.lib.t_set_reset(1)
    assert t.cycle(20000, 20000) == 0 and t["z"] == 0


def test_too_fast_a_clock_is_noticed():
    t = divider()
    assert t.lib.t_run(5, 20000, 20000) == 5
    good = t.info["last_high"]
    assert t.cycle(good // 2, 20000) > 0 and t.info["late_high"] > 0
    t = divider()
    assert t.lib.t_run(5, good // 2, 20000) == 0


def test_log_that_is_too_small():
    t = divider()
    t.log(5)
    t.cycle(20000, 20000)
    assert t.lib.t_log_count() == 5 and t.problems()["log_lost"] > 0


def test_list_of_changes():
    """The list names every net that changes, in the order of the log. Only nets inside stacks
    are missing. It counts on when there is no room left, and it can be switched off."""
    t = divider()
    stacks, room = t.in_stack(), 15
    changed = np.zeros(room, np.uint32)
    t.log()
    t.lib.t_list_changes(changed.ctypes.data_as(u32p), room)
    most = 0
    for i in range(8):
        before = t.values()
        t.lib.t_set_keys(i & 1)
        assert t.cycle(20000, 20000) == 0
        logged = [n for _, n, _, _ in t.events().tolist() if not stacks[n]]
        count = t.lib.t_changes()
        assert count == len(logged) and t.lib.t_changes() == 0
        assert changed[:min(count, room)].tolist() == logged[:room]
        moved = np.flatnonzero((before != t.values()) & ~stacks)
        assert set(moved) <= set(logged)
        most = max(most, count)
    assert most > room
    t.lib.t_list_changes(None, 0)
    assert t.cycle(20000, 20000) == 0 and t.lib.t_changes() == 0


def test_second_netlist():
    """What was on its way in one netlist does not turn up in the next one."""
    def first_cycle():
        t = divider()
        t.log()
        assert t.lib.t_settle(20000) == 0                 # nothing left over
        assert t.cycle(20000, 20000) == 0
        return t, t.events().tolist()
    t, events = first_cycle()
    t.lib.t_cycle(100, 1)                                  # stopped in full flight
    assert t.info["late_low"] > 0
    assert first_cycle()[1] == events


def test_file_format(tmp_path):
    """Section 7.4 of the contract, byte by byte."""
    b = Bench()
    b.cell("NAND3", "u", "a", "b", "c", "y")
    b.cell("LOAD", "l", "y")
    names, arrays = flatten(b.netlist())
    path = str(tmp_path / "x.tnet")
    assert write(path, names, arrays, ports={"a": 2}) == (len(names), 7)
    raw = open(path, "rb").read()
    assert struct.unpack_from("<4I", raw) == (0x54454E31, 1, len(names), 7)
    assert len(raw) == 16 + 16 + 7 * (3 * 4 + 2 * 2) + 4 * len(names)      # two arrays of 7 bytes, padded to 16
    assert raw[16:23] == bytes(arrays["type"]) and sorted(raw[16:23]) == [0, 0, 0, 1, 1, 1, 1]
    assert sorted(raw[23:30]) == [1, 3, 3, 3, 3, 3, 3] and raw[30:32] == b"\0\0"
    gates = struct.unpack_from("<7i", raw, 32)
    assert sorted(names[g] for g in gates) == ["a", "a", "b", "b", "c", "c", "gnd"]
    back, again = read(path)
    assert back == names and json.load(open(path + ".json"))["ports"] == {"a": 2}
    for k, v in arrays.items():
        assert np.array_equal(v, again[k]), k
    with pytest.raises(AssertionError, match="not a transistor netlist"):
        open(path, "wb").write(b"x" * len(raw))
        read(path)


@pytest.mark.skipif(not os.path.exists(os.path.join(ROOT, "build", "gates.json")), reason="engine G is not built")
def test_wasm_and_native_are_the_same(tmp_path):
    """Every event of 40 cycles on the whole chip: same time, same net, same value, same cause."""
    image, events = case(0)
    names, arrays = flatten(load_json(os.path.join(ROOT, "build", "netlist.json")), image["rom"], image["tables"])
    both = Lockstep(names, arrays, image)
    both.run(events, 100, 101)
    t, cycles, logs = both.t, [], []
    state = t.values()
    assert t.inject(state) == 0
    t.log(1 << 17)
    for i in range(40):
        t.lib.t_set_keys(i)
        assert t.cycle(HALF, HALF) == 0
        n = t.lib.t_log_count()
        cycles.append({"keys": i, "count": n})
        logs.append(t.buffer[:3 * n].copy())
    (tmp_path / "chip.tnet").write_bytes(encode(arrays))
    (tmp_path / "state.bin").write_bytes(state.tobytes())
    (tmp_path / "events.bin").write_bytes(np.concatenate(logs).tobytes())
    (tmp_path / "run.json").write_text(json.dumps({"pins": [t.ids[p] for p in PADS], "cycles": cycles, "half": HALF}))
    run = subprocess.run(["node", os.path.join(ROOT, "tests", "tsim", "wasm.mjs"), os.path.join(ROOT, "build", "tsim.wasm"), str(tmp_path)],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    print("\nWebAssembly: " + run.stdout.strip())
    assert int(re.match(r"\d+", run.stdout).group()) == sum(c["count"] for c in cycles) > 20000
