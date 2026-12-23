# Layout: drawing cells and checking them

Three files are the ground for everything drawn on the chip.

| file | what it does |
|---|---|
| `rules.py` | layers, GDS numbers, design rules as named lengths with their MOSIS numbers |
| `shapes.py` | making, moving and turning rectangles; cells inside cells; GDS files; pictures |
| `check.py` | `drc` (design rules), `extract` (which transistors are there), `lvs` (are they the right ones) |

`python layout/rules.py` prints all rules. The tests are in
`tests/layout/test_check.py`: `.venv/bin/python -m pytest -q tests/layout/test_check.py`
takes about half a minute.

The parts of the chip are drawn by `stdcells.py`, `rom.py` and `ram.py`. Four more files make
one drawing of it and take the transistors out again. They are explained in the next section.

| file | what it does |
|---|---|
| `chip.py` | puts the whole chip together, `build/glass.oas`, and checks it |
| `extract.py` | reads the transistors out of `build/glass.oas` and writes `build/extracted.tnet` |
| `compare.py` | compares a list of drawn transistors with the circuit and finds the names of the nets |
| `build.sh` | the whole chain, from the sources to the checked chip |

## The whole chip

    layout/build.sh                         everything, with the game
    layout/build.sh PROGRAM.pane            everything, with another program
    layout/build.sh PROGRAM.pane program    only what a new program changes; cells and wires stay

The promise of this project is that the transistors on the page are the ones that were checked.
So the drawing is made once and is then read again by everything that follows:

    placement.json, routes.json, program  ->  chip.py draw   ->  glass.oas
    glass.oas  ->  chip.py check     design rules, and KLayout compares it with the circuit
    glass.oas  ->  extract.py        extracted.tnet, which engine T runs in the checks and on the page
    chip.json  ->  tests/chip/page_data.py     compares what the page draws with glass.oas

**The drawing.** The top cell holds one copy of each gate, filler and memory, where
`placement.json` puts it, and one flat cell with all wires. A filler is a gate without
transistors. It continues the wells and the supply rails through the gaps. The bits of the
program are transistors in the memories. The word GLASS and the year stand on metal 5 near the
edge. `chip.py` looks for the free place that is nearest to the lower right corner, so that they
stay 16 lambda away from all other metal of this layer. They are connected to nothing.

**Two comparisons.** Both look at every transistor, with its width and length. They share the drawing
and the circuit, but nothing between.

| | `chip.py check` | `extract.py` |
|---|---|---|
| finds the transistors with | KLayout | counting painted points, see its first lines |
| knows of the names | all of them, written into the drawing before | those of the 13 pads |
| compares with | KLayout's NetlistComparer | `compare.py` |
| then looks at | | the name at every pin of every gate and memory |

The second one finds the name of a net from the way it is connected. Nothing else flows from the
circuit into `extracted.tnet`. A few nets could be exchanged with each other and the circuit would be
the same, for example two bits of the instruction that are 1 in every instruction. There the
place decides.

**Strength.** Engine T wants to know how strong a transistor is. That is read off its drawn size
(`strength()` in `tsim/process.py`): a p transistor longer than 2 lambda is weak (1), an n transistor
4 wide opens the way to a memory cell (2), every other is ordinary (3). If a transistor is drawn as
several fingers, the sum of their widths counts.

**Capacitance.** Each net has the capacitance of its drawn metal and poly, by area and edge, of its
sources and drains, and of the gates that it works. The constants and their sources are in
`tsim/process.py`. Half of the sides of all wires are taken to have a neighbour.

**The page.** `tests/chip/page_data.py` loads `chip.json` and `chip.bin` with the page's own programs, puts
all rectangles and all tiles together again, and compares every layer point by point with `glass.oas`. Every
rectangle must lie on the net that the page gives it, and every transistor must be where the drawing has it,
with the same net at its gate. It also makes sure that `glass.oas` is the file that passed the check, and that
the page simulates the transistors that were extracted from it. Before the page is published, this looks
into the finished file as well:

    .venv/bin/python tests/chip/page_data.py build/blocks.json --page dist/index.html

**Tests.** `.venv/bin/python -m pytest -q tests/chip` builds a small chip, 851 gates with real memories,
in the same way, and damages it. The list of damages is at the top of `tests/chip/test_chip.py`. It takes
a little more than a minute on a quiet core.

## Shapes

A drawing is a list of rectangles `(layer, x0, y0, x1, y1, node)`. Coordinates
are integers in lambda. `node` is the name of the electrical node, exactly as in
the schematic (`hw/cells.py`, `hw/macros.py`), including inner nodes such as
`Y.n1`. An inner node may also be left without a name (None); then the check
finds out which one it is. A wrong name is an error, a missing one is not,
except on pins.

You do not list transistors. They are where poly crosses ndiff or pdiff. Draw
source, channel and drain as three rectangles, the channel with node None;
`finger()` does that. A named rectangle that runs under a gate would claim that
source and drain are one node, and the check reports it as a lost name.

## Example: an inverter

Run it from the project folder with `PYTHONPATH=layout:hw .venv/bin/python <file>`.

```python
from cells import CELLS, GND, VDD, fets
from check import drc, lvs
from shapes import finger, flip, mirror, rect, render, stack, write_gds

W, H = 16, 80
s = []

# Supplies: a rail on the bottom and top edge, a tap under each, the n-well.
s += [rect("m1", 0, -4, W, 4, GND), rect("m1", 0, 76, W, 84, VDD)]
s += stack("ptap", "m1", 4, 0, GND) + stack("ntap", "m1", 4, 80, VDD)
s += [rect("nwell", -4, 48, W + 4, 86)]

# Two transistors with their gates centred on x = 8: gate A, source left, drain right.
s += finger("n", 8, 6, 14, "A", GND, "Y")              # from y = 6 to 14, so W = 8
s += finger("p", 8, 58, 74, "A", VDD, "Y")             # W = 16

# Sources to the rails. A contact with its pads is a stack.
s += stack("ndiff", "m1", 4, 10, GND) + [rect("m1", 2, 4, 6, 12, GND)]
s += stack("pdiff", "m1", 4, 62, VDD) + stack("pdiff", "m1", 4, 70, VDD) + [rect("m1", 2, 60, 6, 76, VDD)]

# Drains together: the output Y.
s += stack("ndiff", "m1", 12, 10, "Y") + stack("pdiff", "m1", 12, 62, "Y") + stack("pdiff", "m1", 12, 70, "Y")
s += [rect("m1", 10, 8, 14, 72, "Y")]

# Gates together, and a contact up to m1 for the input A.
s += [rect("poly", 7, 16, 9, 56, "A"), rect("poly", 6, 34, 9, 38, "A")]
s += stack("poly", "m1", 4, 36, "A") + [rect("m1", 2, 26, 6, 46, "A")]

for violation in drc(s):
    print(violation)
print(lvs(s, fets(CELLS["INV"]), CELLS["INV"].pins))

# The same cell with a mirrored neighbour, and flipped ones above and below.
print(len(drc(s + mirror(s, 2 * W) + flip(s, 2 * H) + flip(s, 0))), "violations among neighbours")

render(s, "inv.png")                                   # look at it
write_gds(s, "inv.gds")
```

It prints

    LVS clean: 1 n and 1 p gates drawn, 2 transistors in the schematic, 4 nodes, pins A Y
    0 violations among neighbours

A file can be checked too: `.venv/bin/python layout/check.py inv.gds [cell]`
runs the design rules and lists the transistors. It ends with an error code if
something is wrong.

## Reading the messages

Without the contact at (12, 10) the report is

    LVS FAILS, 5 differences: 1 n and 1 p gates drawn, 2 transistors in the schematic, 5 nodes, pins A Y
      open: Y is in 2 separate pieces: [1] m1 (10,8)-(14,72), pdiff (9,58)-(14,74); [2] ndiff (9,6)-(14,14)
      only in the layout: n transistor, gate A 8/2, from Y[piece 2] to gnd at (7,6)-(9,14)
      ...

Start with the first lines. An open or a short causes the lines after it. Sizes
are W/L. Boxes are (x0,y0)-(x1,y1), so `render(s, "part.png", box=(0, 0, 20, 20))`
shows the place.

What counts as the same circuit: parallel fingers are added up, and the order of
transistors in series is free as long as the node between them has no other
connection. Sizes must agree exactly. Taps are checked as well: each must reach
its supply in metal, and every n-well needs one.

## The frame of a standard cell

ROW_H is 80. Every cell uses the same heights, so that any two cells can stand
side by side.

| what | y |
|---|---|
| gnd rail, m1, 8 high | -4 to 4 |
| ptap pads under it | -2 to 2 |
| NMOS, 8 wide | 6 to 14, contacts at 10 |
| free tracks for m1 and poly contacts | 20, 28, 36, 44, 52 |
| n-well | 48 to 86, and 4 beyond the cell on the left and right |
| PMOS, 16 wide | 58 to 74, contacts at 62 and 70 |
| ntap pads under the vdd rail | 78 to 82 |
| vdd rail, m1, 8 high | 76 to 84 |

In x, gates are centred on multiples of 8 and contacts on 4 + 8i. Keep m1, m2,
poly and diffusion at least 2 away from the left and right edge of the cell, and
contacts at least 3 away. Then every cell is legal next to every other one. Only
the rails and the well run across the edge.

Is 80 high enough? This was decided on paper, before any large cell was drawn:

- The space between the transistors holds five horizontal m1 tracks. A gate runs
  through all of them in poly, so it can have its contact on any track. Drains
  can cross them in m2.
- Flip-flop: one row of 13 gates in the order D n3 n4 n2 n1 CK CK n2 n4 n3 Q QN n2,
  about 130 wide. Counted by program for this order, no vertical cut is crossed
  by more than four nodes, so five tracks are enough.
- XOR2: gates in the order A, A, an, bn, B, B, at most three nodes across any
  cut, 64 to 72 wide with its two inverters.
- REGBIT: eight NMOS in one row and two weak PMOS, 64 to 72 wide. This one was
  only sketched.

The flip-flop is the tight one. If it cannot be drawn, say so before anything is
placed, because every row depends on this number.

## Cells inside cells

```
ly = new_layout()
bit = draw(ly, "BIT", shapes)
top = draw(ly, "RAM", [])                              # an empty cell to fill
place(top, bit, 0, 0, nx=256, ny=96, dx=26, dy=104)    # an array
label(top, "m1", 4, 30, "q[0][0]")                     # names a node of the parent
```

`drc`, `extract` and `lvs` take such a cell as well as a list of shapes. They
work on the hierarchy. An array as large as the RAM, 49152 cells with 294912
transistors, took 44 s for `drc` and 97 s for `lvs`, which needed 2.1 GB (one
core, on a busy machine). A single cell takes a few hundredths of a second.

- Only the labels of the cell being checked count. Inside an array, the "q" of a
  memory cell says nothing, so name the nodes in the parent with `label()`.
- Unnamed nodes are matched by how they are connected. In a large array, name
  at least the word and bit lines. That is faster, and the messages are readable.
- Parent shapes may complete a transistor of a child, for example a word line
  drawn over a row of cells.

A tile of an array is not complete by itself. Two switches help to check it
alone:

- `join=("gnd", "vdd")` treats separate pieces with these names as one node. The
  report says so. It hides real breaks in those nodes.
- `taps=False` leaves out the checks of wells and taps.

So use them on tiles only, and check the finished array or block without them.

## Rules that surprise

All of these were confirmed with `drc`.

- Touching metal is joined metal. A pad that touches a foreign wire breaks no
  design rule; it is a short, and only `lvs` sees it. Always run both.
- With gates 8 apart, a poly contact halfway between two of them is illegal. Put
  it on the gate itself (centre at 8i), and bring a pin to its track in m1.
- Wires 4 wide on tracks 8 apart are legal on every metal, also with cuts next
  to each other, and so is a stack from diffusion to m5.
- A contact keeps 5 from any other piece of poly (if it is on poly) or of
  diffusion (if it is on diffusion). Contacts at pitch 8 satisfy this exactly,
  at pitch 7 they do not.
- Two contacts on one source or drain: their centres must be 4 from the ends of
  the diffusion. A single contact may be 3 from the end.
- A tap either touches a source or stays 4 away from it. A gate stays 3 away
  from any tap.
- Metal wider than 10 in both directions needs 6 of space to other metal of the
  same layer, and 8 on m5. Rails 8 high are not wide, but a rail with a big
  plate on it is.
- m5 on a pixel cell of 26 x 52: one plate can be at most 18 x 44. Two bars of
  9 x 48 with 4 between them are legal too, and cover more.

## What is not checked

- Antenna and density rules, and how far a transistor may be from a tap.
- Whether pins lie on routing tracks, and whether a via fits on them.
- `drc` lists at most 1000 places for each check and then says how many there are.
