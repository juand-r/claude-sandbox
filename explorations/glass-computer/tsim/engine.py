"""Engine T from Python, for tests and for looking around.

    names, arrays = flatten.flatten(netlist, rom, tables)
    t = Engine(names, arrays)
    t.inject({"q": 1})          the rest is worked out
    t.drive("a", 1); t.settle()
    t["y"]

There is one engine per process: loading a second netlist replaces the first.
"""
import ctypes
import os
import re

import numpy as np

import flatten

LIBRARY = os.path.join(flatten.BUILD, "tsim.so")
SOURCE = os.path.join(flatten.HERE, "tsim.c")
u32, u8p, u32p = ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint32)
ERRORS = ["", "not a transistor netlist", "a net number or a capacitance is out of range", "a transistor has an impossible size",
          "a transistor joins gnd and vdd", "not enough memory", "too many transistors on one net"]
INFO = [w.strip().lower() for w in re.search(r"enum \{ (LAST_HIGH.*?), INFO_WORDS", open(SOURCE).read(), re.S).group(1).split(",")]
NEVER = 0xFFFFFFFF


def library(path=LIBRARY):
    """The functions t_... of tsim.c in a shared library."""
    lib = ctypes.CDLL(path)
    for name, result, *args in (
            ("size", u32, u8p), ("load", u32, u8p, u8p, u32), ("pins", u32, u32p), ("inject", u32, u8p),
            ("drive", u32, u32, u32), ("settle", u32, u32), ("wait", None, u32), ("set_reset", None, u32), ("set_keys", None, u32),
            ("cycle", u32, u32, u32), ("run", u32, u32, u32, u32), ("value", u32, u32), ("values", u8p),
            ("info", u32p), ("log", None, u32p, u32), ("log_count", u32), ("watch", None, u32),
            ("watched", u32p), ("watched_count", u32), ("reference", None, u32)):
        f = getattr(lib, "t_" + name)
        f.restype, f.argtypes = result, args
    return lib


class Engine:
    def __init__(self, names, arrays, pins=None, lib=None):
        """pins: names of clock, reset and key pads, needed only for cycle()."""
        self.lib = lib or library()
        self.names, self.ids = names, {n: i for i, n in enumerate(names)}
        self.arrays = arrays
        self.file = np.frombuffer(flatten.encode(arrays), np.uint8).copy()
        size = self.lib.t_size(self.pointer(self.file))
        assert size, ERRORS[1]
        self.memory = np.zeros(size, np.uint8)
        self.check(self.lib.t_load(self.pointer(self.file), self.pointer(self.memory), size))
        if pins:
            ids = np.array([self.ids[p] for p in pins], np.uint32)
            assert self.lib.t_pins(ids.ctypes.data_as(u32p)) == 0, "clock, reset or key pad is driven by a transistor"

    @staticmethod
    def pointer(a):
        return a.ctypes.data_as(u8p)

    @staticmethod
    def check(error):
        if error:
            raise ValueError(ERRORS[error])

    def inject(self, known, rest=2):
        """known: net name -> value, or one byte per net. Returns how many nets were guessed or moved."""
        if isinstance(known, dict):
            state = np.full(len(self.names), rest, np.uint8)
            for n, v in known.items():
                state[self.ids[n]] = v
        else:
            state = np.asarray(known, np.uint8).copy()
        return self.lib.t_inject(self.pointer(state))

    def drive(self, name, value):
        assert self.lib.t_drive(self.ids[name], value) == 0, f"{name} cannot be driven from outside"

    def settle(self, limit=10_000_000):
        t = self.lib.t_settle(limit)
        assert t != NEVER, "does not settle"
        return t

    def wait(self, ps):
        self.lib.t_wait(ps)

    def cycle(self, high, low):
        return self.lib.t_cycle(high, low)

    def __getitem__(self, name):
        return self.lib.t_value(self.ids[name])

    def word(self, pattern, bits):
        """Reads a bus: word("s[%d]", 32)."""
        return sum(self[pattern % i] << i for i in range(bits))

    def values(self):
        return np.ctypeslib.as_array(self.lib.t_values(), (len(self.names),)).copy()

    def in_stack(self):
        """For every net: works no gate and only one type of transistor touches it."""
        a, n = self.arrays, len(self.names)
        touched = [np.isin(np.arange(n), np.concatenate([a["source"][a["type"] == t], a["drain"][a["type"] == t]])) for t in (0, 1)]
        return ~np.isin(np.arange(n), a["gate"]) & ~(touched[0] & touched[1])

    @property
    def info(self):
        return dict(zip(INFO, self.lib.t_info()[:len(INFO)]))

    def problems(self):
        i = self.info
        return {k: i[k] for k in ("fights", "floats", "unstable", "long_delays", "log_lost") if i[k]}

    def log(self, entries=1 << 20):
        """Switches the event log on (or off with 0)."""
        self.buffer = np.zeros(3 * max(entries, 1), np.uint32)
        self.lib.t_log(self.buffer.ctypes.data_as(u32p), entries)

    def events(self):
        """Events since the last settle() or cycle(): rows of time, net, value, cause."""
        e = self.buffer[:3 * self.lib.t_log_count()].reshape(-1, 3)
        return np.stack([e[:, 0], e[:, 1] & 0x3FFFFFFF, e[:, 1] >> 30, e[:, 2]], 1).astype(np.int64)
