export const meta = {
  name: 'glass-assembly',
  description: 'Join all drawings into one chip, check it (design rules, circuit comparison), extract its transistors, and let them play the game against the gate engine',
  phases: [
    { title: 'Assemble', detail: 'one drawing of the whole chip, rules, comparison, extraction, page data' },
    { title: 'Check', detail: 'a second extraction with its own code; extracted transistors play whole games' },
    { title: 'Repair', detail: 'fix what was found and run everything again' },
  ],
}

const ROOT = '/home/user/claude-sandbox/explorations/glass-computer'
const REPORT = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    how_to_run: { type: 'array', items: { type: 'string' } },
    checks: { type: 'array', items: { type: 'string', description: 'what was checked, what it would catch, the numbers printed' } },
    numbers: { type: 'string', description: 'sizes, transistor counts, wire lengths, times, memory' },
    not_done: { type: 'array', items: { type: 'string' } },
    problems_in_other_parts: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'files', 'how_to_run', 'checks', 'numbers', 'not_done', 'problems_in_other_parts'],
}

const COMMON = `
You work on the project in ${ROOT} (cd there first): a complete small computer on one simulated chip, drawn down to the last
transistor. A page shows the chip while it runs a game. The promise of the project is that the transistors on the page are the ones that
were checked: they come out of the drawing, and they play the game. Your part makes this promise true or shows that it is not.

Read first, completely: docs/WORKING_RULES.md, docs/ARCHITECTURE.md, layout/README.md, pnr/README.md, hw/README.md, tsim/README.md if they exist,
hw/cells.py, hw/macros.py, and the heads of layout/*.py, pnr/*.py, web/export.py, tsim/*.py. An earlier attempt may have left files: look first.
Other workers are active in the same folder (page in web/, why/, game/). Do not edit files outside the folders named in your part; report instead.
The machine has 4 cores shared by several workers: use one core for long jobs, run them in the background with a log, and never more than two
at once. The machine may be restarted at any time: write results to files in the project or in your scratch folder as you go.
If build/ files are missing or older than their sources, rebuild them with the documented commands. Your final report is data for the lead: exact, with the
numbers you saw, plain about what is missing.

WHAT THE AUTHORS OF THE PARTS LEFT FOR YOU
- Rules and checkers: layout/rules.py, shapes.py, check.py. Known mistake: render() in layout/shapes.py destroys the layout of the cell it is given. Repair:
  copy = cell.layout().dup(); view.show_layout(copy, False); view.active_cellview().cell = copy.cell(cell.name)
- RAM with the screen: layout/ram.py, 6864 x 10784 lambda, ram_shapes(rows, cols), draw_ram(layout, name, rows, cols); pins at the right edge, x = 6860. The check at full size is
  ".venv/bin/python layout/ram.py check", 4 to 6 minutes, 2.2 GB. It has passed.
- Program and table memory: layout/rom.py, a bank is 464 x 2144, rom_shapes(words, 'bottom' or 'top'), draw_rom(...). Orientation 2 in the placement means the form with the pins at the top: draw that form, never
  turn the drawn cell. Standard cells stay 8 away from a bank. Metal 1 to 3 are closed above it, metal 4 and 5 are free.
- Standard cells: layout/stdcells.py, all 22 cells without violations and equal to hw/cells.py since 04:28. Their author still makes some of them smaller; the abstract in build/abstract.json always fits the drawings.
- All layout programs read, change and write build/abstract.json. Never run two of them at the same time.
- Placement and routing (pnr/): a trial with the real netlist, the real RAM and invented gates ended clean (3698 cells, 14167 pins, 3279 nets). Its author is still making the router sturdier. Do not edit pnr/ while its files still
  change; look at their times first. If you need a stable version, work with a copy in your scratch folder.
- tsim/flatten.py builds the transistor netlist from the circuit. It assumes the word line of the RAM in metal 3 (104.9 fF); in the drawing it is poly, 166 fF and about 10 kilo-ohm. The drawn capacitances are
  bl 208, blb 205, rdl 141, q 4.5, qb 2.4, r 6.8, rn 3.5, x 1.5 fF.
- build/cmos25_level49.txt is a foundry model file. It must never go into git or into the page.
- The game (game/blocks.pane, compiled to build/blocks.json) is being written now and will change for some hours. Everything must be repeatable with one command for a new program.
`

phase('Assemble')
const assembled = await agent(`${COMMON}
YOUR PART: the whole chip as one drawing. You own layout/chip.py, layout/build.sh, tests/chip/ (create it) and the generated files named below. Once their authors have
finished you may also make small corrections in pnr/ and web/export.py; keep their tests passing.

1. layout/chip.py joins everything: the drawn standard cells at the places in build/placement.json, filler cells in all gaps (wells, rails and taps must be continuous),
   the sixteen program banks and two table banks with the real bits of the compiled game (build/blocks.json from game/blocks.pane; build it with the documented
   command; if the game does not exist yet use the largest example program and make the program an argument), the RAM, all routed wires, supply and pads. Tiled KLayout cells for
   the arrays, one flat cell for the wires. Write build/glass.gds or .oas, whichever is smaller, and say its size.
2. If placement or routing with the real cell drawings gives problems, solve them: that is part of the job. The complete run of pnr with the final abstract and the final
   build/netlist.json must end with zero shared places and a clean pnr/check.py.
3. Design rules over the whole chip with layout/check.py: zero violations, no waivers. If one cannot be avoided, explain it and tell the exact place.
4. Comparison of the whole drawing with the circuit: the transistor netlist extracted from the drawing against the one built from build/netlist.json, hw/cells.py and hw/macros.py
   (with the program bits), over all transistors of the chip, including widths and lengths, and with every named net matched to its name. Report counts.
5. Extraction for the simulator: build/extracted.tnet and .json in the format of ARCHITECTURE 7.4, made ONLY from the drawing (geometry) plus the names found by the comparison. Net
   capacitances from the drawn areas and edges with the constants in tsim/process.py. No other information may flow from the schematic into this file.
   The strengths in the format must follow from drawn widths and lengths, with the rule written down.
6. Page data: web/export.py with the real cell drawings gives build/chip.json and build/chip.bin. Write a test that puts the page data together again (rects, cells, templates,
   arrays) and compares it with the drawing layer by layer, so that the page shows exactly the checked chip. Transistor by transistor: every transistor on the page has its
   gate net and place from the extracted netlist.
7. Decoration, as on real chips and only if everything else is clean: the word GLASS and the year 2026 in letters of metal 5 in a free place near the edge, made of
   rectangles that obey the rules, touching nothing.
8. layout/build.sh runs the whole chain from the sources to the checked chip and stops at the first problem. tests/chip/ holds tests that can fail: damage the drawing on purpose
   (a cut wire, a bridge between neighbours, a missing contact, a wrong program bit, a cell moved by one track) and show that each is found by the rules, the comparison, or the page data
   test, on a part small enough to run in about a minute.
Make a picture of the whole chip and of three places at higher zoom in your scratch folder, look at them, and tell the paths.`, { label: 'whole chip', phase: 'Assemble', schema: REPORT })

phase('Check')
const checks = await parallel([
  () => agent(`${COMMON}
YOUR PART: an independent second opinion on the drawing. You own tests/chip/second_opinion.py (and helper files beside it). The assembler's report is below; do not trust it.
Read the chip drawing file (GDS or OASIS) with KLayout as a plain file reader only: take flat rectangles or polygons per layer and nothing else. Then with your own code, without
layout/check.py, layout/chip.py or KLayout's extraction:
- find transistors (poly over diffusion), their width and length, and the nets, by your own connectivity (rasters, sweep lines or union-find over touching shapes, contacts and vias);
- build the reference circuit yourself from build/netlist.json, hw/cells.py, hw/macros.py and the program bits;
- compare both over the whole chip. A good way without names: start from the pads, vdd and gnd, and match outwards by structure, or refine colours of both graphs until they agree; at the end every
  transistor and every net of the drawing must have exactly one partner. Say how symmetric parts were handled.
- compare the result with build/extracted.tnet, transistor by transistor.
Also check by your own code a few things that a design rule check does not see: every n-well connected to vdd and the substrate to gnd near every transistor, no floating gate, no net without a
driver, no wire connected to nothing, width of the supply wires, and a rough estimate of the voltage drop at the farthest cell, with its assumptions. Tell what you find, small or large.
Assembler's report: ${JSON.stringify(assembled)}`, { label: 'second opinion', phase: 'Check', schema: REPORT }),
  () => agent(`${COMMON}
YOUR PART: let the extracted transistors play the game. You own tests/chip/play.py and docs/transistor_run.md. Engine T (tsim/) takes build/extracted.tnet, made from the drawing alone. Run it in step with
engine G (tsim/lockstep.py shows how) on whole recorded games: tests/runs/*.json, or games made with the autopilot in game/. Compare every net that has a value in G in every cycle that is
not asleep, and the whole RAM and register state at every tick. Split long games into segments that start from states of engine E or G and run them independently, one or two at a time, in the background, with
a log per segment, so that a restart loses little. The segments must join without a hole: the end state of each equals the start state of the next.
Aim: at least one complete game from power-up to game over including title and a new start, plus as many more minutes of play as two hours of computing allow. Also random programs from
tests/hw or tests/lang, for the instructions that the game does not use.
Measure the settling time of every cycle in the simulator's own units: the slowest, which path it is, and what clock rate the chip would reach by this model. Compare with the 477 ns of half a clock. Say
how rough the model is.
Show that the comparison can fail: damage the extracted netlist (remove one transistor, swap two gates, short two nets) in at least thirty random ways and count how many are noticed within the first seconds of
the game, and explain the ones that are not.
Write docs/transistor_run.md: what was run, how many cycles, how many comparisons, what differed, and what the test does not show. If something differs, find the cause down to the place in the
drawing or in the simulator, and report it.
Assembler's report: ${JSON.stringify(assembled)}`, { label: 'transistors play', phase: 'Check', schema: REPORT }),
])

phase('Repair')
const repaired = await agent(`${COMMON}
YOUR PART: you own layout/, pnr/, tests/chip/, web/export.py and build/ files made by them now. Two independent checks of the assembled chip are below. Confirm each problem yourself, fix it at its root, and run
the whole chain again with layout/build.sh: placement, routing, design rules, comparison, extraction, page data, second opinion, and a sample of the transistor run that is long enough to be convincing after a
change. If the game program has changed since the chip was made, rebuild the chip with the present program. If nothing needed repair, say so and only run the chain once more from clean sources
in a scratch folder to prove that it can be repeated. Finish with a table of facts for the report: die size, transistor counts by part (n, p), number of gates, nets, contacts and vias, wire length per layer,
design rule result, comparison result, second opinion result, cycles run on extracted transistors.
Assembler: ${JSON.stringify(assembled)}
Second opinion: ${JSON.stringify(checks[0])}
Transistors play: ${JSON.stringify(checks[1])}`, { label: 'repair and rerun', phase: 'Repair', schema: REPORT })

return { assembled, checks, repaired }
