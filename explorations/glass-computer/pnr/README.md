# Placement and routing

This folder decides where every logic gate, memory block and bond pad stands on the
chip, and draws the wires that connect them.

Input: `build/netlist.json` (which gates exist and what is connected) and
`build/abstract.json` (how large the drawn cells are and where their pins lie).
Output: `build/floorplan.json`, `build/placement.json` and `build/routes.json`.

## Running it

    pnr/build.sh                  everything, in build/. One to two minutes
    pnr/build.sh FOLDER           the same in another folder that has the two input files
    .venv/bin/python -m pytest -q tests/pnr

`build.sh` works on copies in a folder of its own. The results move to `build/` together at the
end, and only if the check found nothing, because other programs read them. The same inputs
give the same results, byte for byte.

If the drawing of a cell or memory changes, run it again. Until then `python pnr/check.py`
reports every via that has lost its pin.

Single steps, each with `--build FOLDER` if it is not `build/`:

| command | what it does |
|---|---|
| `python pnr/floorplan.py` | positions of memories, rows, supply straps, pads |
| `python pnr/place.py [--effort F] [--seed N]` | positions of the gates. Effort 0.3 is quick, 1 is the default |
| `python pnr/route.py` | wires. Exit code 1 if two nets still share a place; it then lists them |
| `python pnr/check.py` | independent check. Prints every problem, exit code 1 if there is one |
| `python pnr/draw.py [--what place\|route\|both] [--window x0,y0,x1,y1] [--size N] [--out F]` | a picture |
| `python pnr/standin.py FOLDER [--small]` | invented input files, for trying things out and for the tests |

## Files

| file | contents |
|---|---|
| `floorplan.py` | section 5 of the contract as data, computed from the real sizes |
| `place.py` | the placer |
| `supply.py` | the supply wires: rails, straps, rings |
| `route.py` | builds the routing grid, calls the router, writes the wires |
| `route.cpp` | the router |
| `check.py` | the check. Shares no code with the files above |
| `draw.py` | pictures |
| `standin.py` | a stand-in for the two input files |

## How it works

**Floorplan.** The RAM stands on the left. The right side is cut into eight columns, each as
wide as a ROM bank plus a gap. From top to bottom: eight ROM banks, a strip with their
address gates, eight more banks, the decoder, the datapath with a few rows of control
gates above and below. The bottom has the same columns, so that the supply straps in the gaps
run straight from top to bottom. In the first column stands the RAM control, beside the pins
of the RAM. The next two hold the tables, with their address gates above them. Timer, tone
and keys share the rest. They hang below the datapath, and each has its few control gates at
its left. The lower right corner stays empty; `layout/chip.py` writes the name of the chip there.

A ROM bank has all signal pins at one short edge. The upper banks have them at the bottom and
the lower banks at the top, so that both face the address gates between them. The tables have
them at the top, facing the datapath. In every bank row 0 is at the top.

**Datapath.** Bit i of every word stands in row i, bit 31 at the top. Gates that do the same
job for different bits stand above each other in a column. The placer keeps the columns
straight and only changes their order, by simulated annealing. The order of the units is
fixed in `floorplan.py`. It is the one with the shortest wires that annealing whole units has
found: the units that talk to the RAM are next to it, the program counter is in the middle,
and the registers are at the outer edge. In the order of section 3 of the contract the
registers would be in the middle. Then all wires between the program counter and the results
have to cross them, and the wires get 12 % longer.

**Free gates.** Everything without a bit number moves freely in its area, again by simulated
annealing. No overlap is ever allowed, so every step is a legal placement. The gates
that serve one ROM bank form a tile. All sixteen banks get the same tile, mirrored for
the lower row, and a move shifts all sixteen copies at once. The two tables share another tile.

Columns and free gates take turns, three times. In the first turn the columns pay no attention
to the free gates, because these have no place yet.

**Wires.** Metal 2 and 4 run up and down, metal 3 and 5 left and right, on tracks 8 apart. The
router first lets all nets take their best way, even through each other. Then it makes
shared places more expensive, round after round, until every net but one has left
(negotiated congestion, as in the PathFinder router for programmable chips). At the end
each net is taken out once more and put back on the best way that is still free.

The price of a shared place is its history times the present pressure. The two must be
multiplied. If they are added, a high pressure drowns the history, and two nets can fight for
one place for fifty rounds, although one of them could leave by pushing a third net aside.

Two kinds of wires are not left to the router:

- The lines of the register file. They are drawn first, on the same tracks in every cell.
- The supply. Every row has metal 1 rails. A pair of metal 4 straps in each gap between
  the ROM banks joins the rails. Two rings, ground inside, supply outside, enclose
  everything and are fed from two pads. The supply pins of the memories are connected by
  the router. Each has a wire of its own to a strap or ring, so that no thin wire carries the
  current of several pins.

No signal runs over a memory. The page shows the screen and the program there.

**Check.** `check.py` reads only the input files, the design rules and the results. It paints
every layer onto a raster with one point per lambda, so shorts, distances and wires over
closed areas are found by looking at the picture and not by trusting the grid. It then
groups all shapes of a net that touch and tests that every pin belongs to one group.

It knows the cells and memories only by their abstracts. `layout/chip.py check` looks at the
true shapes: it puts the chip together from the output of this folder, applies the design
rules to all of it, and compares the transistors it finds with the circuit.

## Numbers

The real chip: 3,698 gates, 18 ROM banks and the RAM, with the cells and memories of `layout/` as
they were on 23 December 2026. `pnr/build.sh` prints these numbers. One lambda is 0.15 micrometres.

| | |
|---|---|
| die | 12,960 x 11,312 lambda, 1.94 x 1.70 mm |
| rows of gates | 79. Gates cover 53 % of their length, and 77 % in the 32 rows of the datapath |
| nets with wires | 3,279, with 14,167 pins |
| places shared by two nets (overflow) | 7,153 after the first round, 0 after the 14th |
| wire length | 3,342,288 lambda, 0.50 m |
| on m2, m3, m4, m5 | 911,416, 1,326,848, 881,624, 222,400 |
| vias | 28,192: v1 13,035, v2 12,159, v3 2,151, v4 847 |
| length estimated by the placer | 3,078,624. That is half the outline of the pins, summed over all nets |

The wire length includes the lines of the register file and the wires to the supply pins of the
memories, but not rails, straps and rings. The signal wires are 7 % longer than the placer's estimate.
For a net with two pins that estimate is the shortest possible way between the middles of the pins.
For a net with many pins even the shortest tree is usually longer than the estimate, so the 7 % are
not all detours.

What the wire length depends on:

| change | wires | measured on |
|---|---|---|
| registers at the outer edge instead of in the middle | 10 % shorter | finished wires |
| gates of the tables above the tables instead of beside them, small units with their own control gates | 5 % shorter | finished wires, with invented gate widths |
| other seeds (five tried) | within 0.5 % | the placer's estimate |
| four times the time for annealing | 0.8 % shorter | the placer's estimate, one run |

## Formats

`placement.json`

    { "cells":  {name: [x, y, orientation]},      lower left corner; orientation: 1 mirrored in x, 2 flipped in y, 3 both
      "macros": {name: [x, y, orientation]},        2 on a ROM bank or table: the form with the pins at the
                                                    top (see layout/rom.py). Its rows are not turned over
      "pads":   {name: [x, y, w, h]},
      "die":    [w, h], "row_h": 80,
      "units":  {unit: [x, y, w, h]},             for labels and camera: the larger part of the unit
      "fill":   [[x, y, w, orientation], ...] }   gaps in the rows, for filler cells

`routes.json`

    { "nets":  {net name: {"rects": [[layer, x0, y0, x1, y1], ...],
                           "vias":  [["v1", x, y], ...]}},      centre of a 2 x 2 cut
      "stats": {"length": {layer: lambda}, "vias": {cut: count}, "nets": n, "shared": [...]} }

The nets `vdd` and `gnd` hold the whole supply, including the metal 1 rails over the whole
length of the rows. The bond pads are in the list too, as plates of metal 5. A via `v1` on a signal net lands on a cell pin, whose metal 1 belongs to
the cell and is not listed here.

`floorplan.json` holds macros, rows with their free areas, blocks, straps, ring and pads, as
`floorplan.make` returns them.

## What the abstract must provide

- The ROM bank in its form with the pins at the bottom. Turned over (y to height minus y),
  the same pins must fit the form with the pins at the top. So its height is a multiple of 8.
- Supply pins of the memories, named `vdd` and `gnd`, each a list of grid points. Every
  point is connected separately.
- Pins of the memories at the rim, or with a straight way to the rim along their layer.
- Pins of REGBIT that allow straight lines: `WL`, `RA`, `RB` on three different x, the
  other four on four different y and not above or below the first three.
