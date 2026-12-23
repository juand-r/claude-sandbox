"""Engine T on transistors taken out of the drawings of the cells and memory blocks.

The checks are those of test_t_cells.py and test_t_memory.py. There the transistors come
from the schematic. Here they come from the shapes, through the extraction of
layout/check.py. The whole chip in this form is checked by hand, see drawn.py.
"""
import pytest
from bench import CELLS
from drawn import Drawn
from test_t_cells import COMBINATIONAL, check_every_change, check_flip_flop, check_latch, check_register_bit, single
from test_t_memory import check_ram, check_rom, ram


@pytest.mark.parametrize("cell", COMBINATIONAL, ids=lambda c: c.name)
def test_drawn_gates(cell):
    check_every_change(cell, single(cell, Drawn))


def test_drawn_flip_flop():
    check_flip_flop(single(CELLS["DFF"], Drawn))


def test_drawn_latch():
    check_latch(single(CELLS["LAT"], Drawn))


def test_drawn_register_bit():
    check_register_bit(Drawn)


@pytest.mark.parametrize("rows, cols", [(8, 32), (4, 256)])
def test_drawn_ram(rows, cols):
    check_ram(ram(rows, cols, Drawn), rows, cols, 300)


def test_drawn_rom():
    check_rom(Drawn)
