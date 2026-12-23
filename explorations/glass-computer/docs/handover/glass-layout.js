export const meta = {
  name: 'glass-layout',
  description: 'Draw the chip: design rules and checkers first, then standard cells, program memory and RAM side by side',
  phases: [
    { title: 'Rules and checkers', detail: 'design rules, DRC, extraction, comparison with the schematic' },
    { title: 'Drawing', detail: 'standard cells, ROM bank, RAM block' },
  ],
}

const ROOT = '/home/user/claude-sandbox/explorations/glass-computer'
const INTRO = `You are building one part of a larger project in ${ROOT}. Read docs/ARCHITECTURE.md (the contract, especially sections 3, 4, 5, 7.4 and 7.8) and docs/WORKING_RULES.md completely before anything else, then hw/cells.py and hw/macros.py. Other workers are building other parts at the same time, so write only in the folders and files named in your task. Work until your part is finished and verified.`

const REPORT = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    how_to_run: { type: 'array', items: { type: 'string' } },
    checks: { type: 'array', items: { type: 'string' }, description: 'each check you ran, what it would catch, and the numbers it printed' },
    not_done: { type: 'array', items: { type: 'string' } },
    contract_notes: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'files', 'how_to_run', 'checks', 'not_done', 'contract_notes'],
}

phase('Rules and checkers')
const base = await agent(`${INTRO}

YOUR PART: the ground under all layout work. Three other people will draw cells and memory blocks with your tools as soon as you are done, so aim to have a solid version in about 20 minutes. Files: layout/rules.py, layout/shapes.py, layout/check.py, layout/README.md, tests/layout/test_check.py.

1. layout/rules.py: layer list with GDS numbers and the design rules as named values in lambda. Base them on the MOSIS scalable CMOS rules (SUBM variant where they differ). A colleague is collecting them with sources in docs/prior_work/layout-facts.md right now; use that file if it is there, otherwise look the rules up yourself (search for the MOSIS SCMOS design rule tables), name the source of each value, and compare with that file when it appears. We draw with integer lambda only: 2 x 2 contacts and vias in 4 x 4 pads (the MOSIS alternative contact rules allow an overlap of 1 with larger distances elsewhere; adopt that set consistently). All wires sit on a grid of 8 with width 4, so rules for m1 to m5 must be satisfied by width 4 and spacing 4; via and contact sizes are uniform. ROW_H = 80 unless you find that cells such as the flip-flop cannot be drawn well in it; decide now, after a paper check with the flip-flop, the XOR2 and the REGBIT cell, because placement depends on it.
2. layout/shapes.py: helpers for the shape tuples of section 7.8 (translate, mirror, flip, contact and via stacks, a transistor finger), writing a list of shapes to a KLayout cell and to GDS with node labels, and a renderer to PNG (KLayout's LayoutView or pillow) so that people can look at what they draw.
3. layout/check.py: (a) drc(shapes or cell) -> list of violations with rule name and place, for every rule in rules.py, using klayout.db region operations (width, space, separation, enclosing, exact cut sizes, gate extension, active extension, well enclosure, gate made only by poly over diffusion, no unconnected contacts); hierarchical so that a RAM of 49152 cells is possible; (b) extract(shapes or cell) -> transistor list with kind, gate, source, drain net, W and L, and net names from labels, using KLayout's netlist extraction (LayoutToNetlist with its MOS extractor); (c) lvs(shapes or cell, fets, pins) -> report: compares the extraction with a list of Fet from hw/cells.py or hw/macros.py as a graph with KLayout's netlist comparer (sizes included, series transistors may be permuted only where electrically equivalent, parallel fingers may be merged), and says plainly what differs. Handle parallel fingers and wells and taps correctly: every n-well must be tied to vdd, the substrate to gnd.
4. Tests that show each rule firing: for every rule a small drawing that violates only that rule and a drawing that just satisfies it. For LVS: an inverter and a NAND2 drawn by hand that pass, and copies with a swapped wire, a missing contact, a wrong width, which must fail.
5. layout/README.md: how to draw a cell and check it, with a worked example.
Return a report that lets the others start at once.`, { label: 'rules and checkers', phase: 'Rules and checkers', schema: REPORT })

if (!base) throw new Error('the rules and checkers did not come back; nothing can be drawn')

phase('Drawing')
const NEXT = `${INTRO}\n\nThe rules and checkers are ready. Report of the person who built them: ${JSON.stringify(base)}\nRead layout/README.md and layout/rules.py. If you find an error in the rules or checkers, tell in your report what it is; fix it only if the fix is small, certain, covered by a new test in tests/layout/test_check.py, and does not change the meaning of a rule for the others who are drawing at this moment.`

const [cells, rom, ram] = await parallel([
  () => agent(`${NEXT}

YOUR PART: the standard cells. Files: layout/stdcells.py (and helper modules named layout/stdcells_*.py), tests/layout/test_stdcells.py, build/abstract.json key "cells".
Draw every cell in hw/cells.py (all of them, including DFF, LAT, REGBIT, LOAD, BUF4, INV4) plus FILL cells of width 8 and 16 and, if needed, a TAP cell. Uniform fabric: poly gates vertical on a pitch of 8, one NMOS row near the bottom rail and one PMOS row near the top rail (wider), diffusion shared between neighbouring gates where the circuit allows, m1 for wiring inside, m2 only where unavoidable (report it in the abstract; the router needs m2 to reach the pins). Substrate and well contacts under the rails in every cell where they fit. Neighbouring cells must abut without spacing violations in any combination and in both orientations of the row (test this with random rows of cells, two rows sharing a rail).
You may write a generator that orders the transistors (Euler paths) and routes the inside of the cell on the grid by search, or draw by hand in code; a generator that solves all cells is worth it, because 20 cells of up to 26 transistors must be compact and tidy: people will look at them at great magnification. REGBIT is tiled 32 high and 15 wide: its WL, RA and RB pins should line up vertically between rows and W, WN, BA and BB horizontally within a row, so that the router can connect them with straight wires.
Every pin needs at least one, better two or three, grid points where a via to m2 can land without blocking the other pins; all pins of a cell must be reachable at the same time (check this: choose one landing point per pin such that no two are closer than one grid step in the same column with conflicting m2, and report the choices).
Checks for every cell: DRC clean, LVS equal to fets(cell) in hw/cells.py, and pictures that you look at. Write build/abstract.json (merge with keys written by others: read, update your key, write). Export function cell_shapes(name) -> (width, shapes).`, { label: 'standard cells', phase: 'Drawing', schema: REPORT }),
  () => agent(`${NEXT}

YOUR PART: the program memory bank. Files: layout/rom.py, tests/layout/test_rom.py, build/abstract.json key "macros.rom".
Draw the block rom_bank(words) of hw/macros.py: 256 rows and 32 columns of 8 x 8 lambda cells, row 0 at the top, bit 0 at the left, plus the row decoder plane at its left (a NOR plane of the same fabric: address lines at[k], ac[k] and dis run vertically, row lines horizontally), the row pull-ups, the column pull-ups and the pass transistors to gbl[k]. The picture matters: one row is one instruction; a one bit is a transistor and a zero is a visible gap. The place of every bit must be exactly regular, because the page draws program text over the rows and draws the bits itself from two templates (one, zero), which you also export.
Design hints: pairs of rows can share a ground diffusion line and pairs of rows can share column contacts, so the cell may alternate between two mirrored forms with a period of 16; poly row lines need straps or a contact to metal where they come from the decoder; column lines vertical in m1 (the router then connects at the edge in m2); ground lines must be tied to gnd often enough. All pins (at, ac, dis, en, gbl) come out on one short edge (bottom in the drawn orientation; the block is also used flipped upside down with row 0 still at the top, so provide both forms: pins at the bottom edge and pins at the top edge) on grid points in m2.
Checks: DRC clean and LVS equal to rom_bank(words) for random contents, all zeros, all ones, and a real program when build/ has one; a picture you look at; the block abuts its neighbours at the spacing you state. Provide rom_shapes(words, pins_at) -> (w, h, shapes), the tile templates ("rom_one", "rom_zero" and their mirrored forms, decoder tiles, pull-up) with roles for the page (section 7.7: layer, rectangle, role such as "row", "bl", "gnd"), and the positions (x of bit k, y of row r) as functions and in the abstract. Keep generation fast (seconds) and use KLayout hierarchy for checking.`, { label: 'program memory', phase: 'Drawing', schema: REPORT }),
  () => agent(`${NEXT}

YOUR PART: the RAM, which is also the screen. Files: layout/ram.py, tests/layout/test_ram.py, build/abstract.json key "macros.ram".
Draw the block ram_block() of hw/macros.py: 192 rows by 256 columns of six-transistor cells, each cell exactly 26 wide and 52 high, so that two cells side by side make a square pixel; row 0 at the top, column 0 at the left. Word line horizontal, bl and blb vertical (m2 suggested), supplies on m1 or m3 and shared with neighbours by mirroring where useful (mirroring in x and y is normal; then the templates come in mirrored forms). In rows 0 to 143 every cell carries a plate on m5 (about 22 x 48, spacing at least 4) connected by a via stack to its node q; rows 144 to 191 have no plate. If 26 x 52 proves impossible within the rules, find the smallest size with height = 2 x width and even width, and say so clearly, because the whole floorplan follows from it.
Around the array: the row decoder on the right side (NOR plane with at[k], ac[k], dis; each row has 52 lambda of height, so there is room for the two inverters that drive the word line), the column circuits below the array (loads, write transistors, read inverters, word selection; 26 lambda per column) with horizontal lines for d[k], dn[k], rdl[k], we[i], ws[w], and all pins on grid points on the right edge or the bottom edge, near the lower right corner where the processor is. The horizontal data lines are 96 wires: think about which layers and how tall the column block gets (up to about 900 lambda is fine).
Checks: DRC clean and LVS equal to ram_block() at full size (49152 cells; use hierarchy, and develop on a small instance such as 8 rows by 32 columns); an ngspice check of one cell with its column circuits: read a 0, read a 1 without disturbing the cell, write both values, with public MOSIS-style level 49 or level 3 model parameters for a 0.25 or 0.35 micrometre process whose source you name (if you cannot find a model file, use a clearly labelled level 1 model with textbook parameters); pictures of a cell, of two pixels with plates, of the corner of the block, which you look at. Provide ram_shapes(rows, cols) -> (w, h, shapes) with fast generation, the templates for the page ("ram_cell" and mirrored forms, "ram_plate", column circuit, decoder row) with roles (q, qb, wl, bl, blb, vdd, gnd, plate), and the positions of row r and column c in the abstract.`, { label: 'RAM and screen', phase: 'Drawing', schema: REPORT }),
])
return { base, cells, rom, ram }
