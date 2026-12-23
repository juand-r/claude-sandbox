"""Engine G as a native library, for the tests in Python."""
import ctypes
import json
import os

import numpy as np

STATE = ["pc", "time", "tone_p", "tone_c", "spk", "k1", "k2", "halted", "fault"]
BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build")


class Gates:
    """The functions g_... of docs/ARCHITECTURE.md, section 7.3, with the memories
    as numpy arrays that share the engine's memory."""

    def __init__(self, folder=BUILD, name="gates"):
        self.lib = ctypes.CDLL(os.path.join(folder, name + ".so"))
        with open(os.path.join(folder, name + ".json")) as f:
            table = json.load(f)
        self.bus = {b["name"]: b["word"] for b in table["buses"]}
        self.net_word, self.net_bit = np.array(table["netWord"]), np.array(table["netBit"])
        self.words = self._array("g_words", table["words"])
        self.rom, self.tables = self._array("g_rom", 4096), self._array("g_tables", 512)
        self.ram, self.regs, self.state = self._array("g_ram", 1536), self._array("g_regs", 16), self._array("g_state", len(STATE))
        for f in ("g_run", "g_step", "g_set_reset", "g_set_keys"):
            getattr(self.lib, f).argtypes = [ctypes.c_uint32]
        self.lib.g_run.restype = ctypes.c_uint32
        self.power_up, self.settle = self.lib.g_power_up, self.lib.g_settle
        self.run, self.step, self.set_reset, self.set_keys = self.lib.g_run, self.lib.g_step, self.lib.g_set_reset, self.lib.g_set_keys

    def _array(self, function, length):
        f = getattr(self.lib, function)
        f.restype = ctypes.POINTER(ctypes.c_uint32)
        return np.ctypeslib.as_array(f(), (length,))

    def nets(self):
        """The value of every net, as one byte each. The supplies and nets that have
        no value here (net_word is -1) read as zero."""
        return ((self.words[self.net_word] >> np.maximum(self.net_bit, 0) & 1) * (self.net_word >= 0)).astype(np.uint8)

    def load(self, rom, tables):
        for memory, words in ((self.rom, rom), (self.tables, tables)):
            memory[:] = 0
            memory[:len(words)] = words

    def force(self, state):
        for name, value in state.items():
            if name == "regs":
                self.regs[:] = value
            else:
                self.state[STATE.index(name)] = value
