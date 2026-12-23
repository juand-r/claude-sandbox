"""Small circuits for testing engine T, in the netlist format of section 7.2."""
import os
import random
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path[:0] = [os.path.join(ROOT, "tsim"), os.path.join(ROOT, "hw")]
from cells import CELLS  # noqa: E402
from engine import Engine  # noqa: E402
from flatten import Schematic, flatten  # noqa: E402


class Bench:
    def __init__(self):
        self.nets, self.ids, self.cells, self.macros = [], {}, [], []
        self.net("gnd"), self.net("vdd")

    def net(self, name):
        if name not in self.ids:
            self.ids[name] = len(self.nets)
            self.nets.append(name)
        return self.ids[name]

    def cell(self, kind, name, *nets):
        """Adds a cell; nets are names in the order of Cell.pins."""
        assert len(nets) == len(CELLS[kind].pins), (kind, nets)
        self.cells.append([name, kind, [self.net(n) for n in nets], "test", -1])

    def block(self, kind, name, pins, **size):
        """Adds a memory block. pins: local name -> net name."""
        self.macros.append({"name": name, "kind": kind, "pins": {p: self.net(n) for p, n in pins.items()}, **size})

    def netlist(self):
        return {"nets": self.nets, "cells": self.cells, "macros": self.macros}

    def engine(self, rom=(), tables=(), pins=None, parts=Schematic):
        return Engine(*flatten(self.netlist(), rom, tables, parts), pins=pins)


def bits(value, n):
    return [(value >> i) & 1 for i in range(n)]


def random_bits(seed):
    return random.Random(seed)


def both_ways(t, start, steps):
    """Runs steps(t) twice from the state `start`, with tables and masks and then with
    everything worked out from zero, and checks that every event is the same."""
    logs = []
    for reference in (0, 1):
        t.lib.t_reference(reference)
        assert t.inject(start) == 0
        t.log()
        logs.append(steps(t))
        assert not t.problems(), t.problems()
        t.log(0)
    t.lib.t_reference(0)
    assert len(logs[0]) == len(logs[1])
    for a, b in zip(*logs):
        assert a.tolist() == b.tolist()
    return logs[0]
