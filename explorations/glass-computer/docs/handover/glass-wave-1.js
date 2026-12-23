export const meta = {
  name: 'glass-wave-1',
  description: 'Build the parts of the see-through computer side by side: emulator, circuit and its proof, compiler and game, transistor simulator, router, page renderer',
  phases: [
    { title: 'Build', detail: 'emulator, circuit, compiler, transistor simulator, router, page' },
    { title: 'Second step', detail: 'formal proof after the circuit; the game after the compiler' },
  ],
}

const ROOT = '/home/user/claude-sandbox/explorations/glass-computer'
const INTRO = `You are building one part of a larger project in ${ROOT}. Read docs/ARCHITECTURE.md (the contract) and docs/WORKING_RULES.md (how we work) completely before anything else, then hw/cells.py and hw/macros.py. Other workers are building the other parts at the same time in the same folder, so write only in the folders named in your task, and expect files from others to appear while you work. Work until your part is finished and verified; this is a long, serious piece of work, not a sketch. If the contract is ambiguous or wrong, choose the sensible reading, write it down in your report, and carry on.`

const REPORT = {
  type: 'object',
  properties: {
    summary: { type: 'string', description: 'what exists now, in a few plain sentences' },
    files: { type: 'array', items: { type: 'string' } },
    how_to_run: { type: 'array', items: { type: 'string' }, description: 'exact commands that rebuild and test this part' },
    checks: { type: 'array', items: { type: 'string' }, description: 'each check you ran, what it would catch, and the numbers it printed' },
    not_done: { type: 'array', items: { type: 'string' }, description: 'unfinished, unverified or known wrong' },
    contract_notes: { type: 'array', items: { type: 'string' }, description: 'ambiguities, choices you made, changes you ask for in the contract or in other parts' },
  },
  required: ['summary', 'files', 'how_to_run', 'checks', 'not_done', 'contract_notes'],
}

const emu = `${INTRO}

YOUR PART: engine E, the instruction-level emulator. Folder: emu/ and tests/emu/. Others are waiting for emu/machine.mjs, so get a correct first version on disk within your first ten minutes and refine after that.

1. emu/machine.mjs, an ES module without dependencies that runs in node and in the browser:
   export class Machine { constructor({rom, tables}); powerUp(); setReset(on); setKeys(bits); run(n) -> cycles run (stops early only when halted); step(); snapshot(); restore(s); stateHash(); fields pc, time, toneP, toneC, spk, k1, k2, halted, fault, regs (Int32Array 16), ram (Uint32Array 1536) with byte and halfword views on the same buffer }.
   Semantics exactly as in section 2 of the contract, cycle by cycle, including sleep, faults, key synchroniser delay, tone generator and power-up pattern (7.5). Sleep must be skipped in closed form. Decode instructions once into a table (the program memory can change when a new program is loaded: provide load({rom, tables})).
   Speed matters: at least 40 million instructions per second in node on a normal loop.
   Also provide a traced variant for the why engine: runTraced(n, trace), where trace is an object with typed arrays you define and document; for each executed instruction it records at least: cycle, pc, value written to rd, memory address, value loaded or stored, and for each of the two source registers and each loaded byte the sequence number of the instruction that last wrote it (or a negative number meaning "before this trace began"). Keep the untraced path free of tracing cost.
2. emu/disasm.mjs: disassemble(word, address) -> standard RISC-V assembly text with ABI register names, and encode helpers if you need them. Used on the page.
3. emu/crc.mjs: the CRC-32 used in recorded runs (7.6), and emu/runs.mjs: play a recorded run file on a Machine and check its final state.
4. Verification. Get the RISC-V unprivileged specification (for example from the riscv-isa-manual releases or docs.riscv.org) and check every encoding against it, not against memory. Then: (a) the official tests from github.com/riscv-software-src/riscv-tests (codeload.github.com works through the proxy), rv32ui set, adapted to 16 registers and to our memory map; say exactly what you had to adapt and which tests cannot apply; (b) a differential test against qemu-riscv32 with many random programs that use only x0 to x15, all RV32E instructions, loads and stores of all sizes, branches and jumps, comparing all registers and memory; (c) directed tests for everything QEMU cannot check: sleep and ticks, faults (one test per fault condition), key delay, tone, reset, power-up pattern.
5. emu/README.md: half a page on the interface and the trace format.`

const hw = `${INTRO}

YOUR PART: the circuit. Folder: hw/ (you may extend it, but do not change hw/cells.py or hw/macros.py without a compelling reason, and report it if you do) and tests/hw/. This is the heart of the project.

1. A small netlist library in Python (hw/netlist.py): nets, buses (lists of nets, lowest bit first), cells from hw/cells.py, units and bit numbers for every cell, macros for the memory blocks, names and descriptions. Vector helpers create one cell per bit.
2. The processor and everything around it (hw/glass.py or a few files by unit), exactly the machine in section 2 of the contract, structured as in section 3: all units, bus names and rules there. No constants on cell inputs. Buffer trees for large fan-out. Ripple-carry adders built from XOR2 and NAND2 cells. A shifter of five two-way stages (rotate right plus mask is a good way to get all three shifts). One-hot selects with AOI22 and NAND. Register file from REGBIT cells, LOADs, read inverters, LAT cells for write data, register number and write enable. Address lines of the program memory gated per bank. Aim for a circuit a curious person can follow, around 2500 to 3500 cells.
3. build/netlist.json in the format of section 7.2, with a title and one or two plain-English sentences for each unit and a short description for each bus (these texts are shown on the page to people who know nothing about chips; write them well).
4. Engine G: generate build/gates.c from the netlist automatically. Pack bits of a bus into 32-bit words and turn each group of like cells into word operations; the wiring between words (shifts, broadcast, bit picking) must be derived from the netlist, never written by hand, so that the C code is a compiled form of the netlist and nothing else. Loops through ripple carries: iterate to a fixed point, starting from a good guess such as the carries computed with an ordinary addition, and always check that every gate equation in the loop holds. Interface as in section 7.3. Compile natively and to build/gates.wasm (clang --target=wasm32, -O2 or -O3, no libc). Target: at least 1.5 million cycles per second in node for a program that never sleeps, more if you can (packing scalar control gates together, skipping units whose inputs did not change).
5. A plain scalar evaluator of the netlist (native code via numba or generated C is fine, but written independently of the word-packing code: one net, one value, cells evaluated from hw/cells.py expressions), used only for checking.
6. hw/verilog.py: write build/glass_netlist.v, a flat structural Verilog of the netlist with a module per cell type, memory blocks as black boxes or behavioural models, for the formal proof done by someone else after you. Check it with iverilog on a short program against engine G.
7. Verification: (a) G against the scalar evaluator, every net, every cycle, at least 20,000 cycles of random programs that reach every instruction type; (b) G against engine E (emu/machine.mjs, being written now by someone else; its interface is in this repository as soon as it exists, and section 2 of the contract defines it) in lockstep in node over many random programs, all architectural state after every cycle, including faults, sleep, keys, tone and reset; (c) coverage: list the nets that never toggled during your tests and explain or remove them; (d) mutation check: change random single cells in a copy of the netlist and confirm that the tests notice; report the detection rate.
8. hw/README.md: how the circuit is organised, how G is generated, how to rebuild, cell and transistor counts by unit.`

const formal = (prev) => `${INTRO}

YOUR PART: a formal proof that the circuit is right. Folder: formal/ (create it). The circuit in hw/ has just been finished by someone else. Their report: ${JSON.stringify(prev)}

1. Write formal/spec.v: a behavioural Verilog description of one clock cycle of the machine (next pc, register write enable, register number and value, memory address, byte enables, store data, memory selects, next time, tone, spk, key and halt state) directly from section 2 of docs/ARCHITECTURE.md and the RISC-V unprivileged specification. Work from the specification only. Do not look at hw/glass*.py or any circuit source until the spec is finished, so that the two descriptions are independent.
2. Prove with yosys and a SAT solver (yosys sat, or export to CNF or AIGER for cadical) that build/glass_netlist.v computes exactly the same next state and memory interface as the spec, for every instruction word, every register value, every memory read value and every state. Cut the design at the state elements and at the memory blocks (instruction word, register read values, RAM and table read data become free inputs). Prove separately, or by an exhaustive argument with a check, that the register file cells, decoders and the select logic of the memory blocks pick the right word (for example: for every address exactly the right row and bank line is high). State precisely which assumptions remain.
3. Show that the proof can fail: apply at least 30 random single-cell mutations to the netlist and report how many the proof rejects; look at the survivors and say whether each is harmless.
4. Keep each run short; split the outputs into independent proofs run one or two at a time.
5. formal/README.md: what is proved, what is assumed, how to run, times.
If the proof finds a difference, work out which side is wrong. If the circuit is wrong, do not patch hw/ yourself unless the fix is small and certain: in that case make it, rerun the tests in tests/hw, and describe it exactly in the report.`

const lang = `${INTRO}

YOUR PART: the language Pane and its compiler. Folders: lang/, tests/lang/ and the file docs/LANGUAGE.md. The next person will write the game with your compiler, and the page will run your compiler in the browser and print your debug information on the chip, so both the messages and the debug information matter.

1. docs/LANGUAGE.md: the full language, about two pages, with examples, based on section 8 of the contract. Decide the open details sensibly (signedness of arrays, evaluation order, what happens on overflow, shift counts, division by zero as in RISC-V M semantics), and write them down.
2. lang/pane.mjs (one module, or a few small ones): lexer with indentation, parser, checker with clear one-line error messages that name the line and say what to do, code generator for RV32E, assembler, debug information exactly as in section 7.1. export function compile(source, {name}) -> image or throws PaneError with {line, message}. No dependencies; runs in node and in browsers. lang/cli.mjs compiles a file to build/<name>.json and can print a listing.
   Code quality: the listing is printed on the chip next to the source, so short and natural code matters. Keep local variables in registers where possible, use immediate forms, compare-and-branch directly, address globals relative to gp, turn multiplication and division by constants into shifts and adds where that is exact. Leaf functions should not touch the stack when they need not. The program memory holds 4096 instructions.
   Debug information: every instruction gets its line, statement and role; every local variable gets its location; comments become the doc texts. Section 10 of the contract explains what the why engine needs: for each statement which variable or array it writes and which statement controls it.
3. A checked mode (option) that adds bounds checks on every array access and stops the machine (ebreak) with the line findable from the pc, for use in tests.
4. An interpreter for the syntax tree (tests/lang/interp.mjs), written as a direct reading of docs/LANGUAGE.md and sharing only the parser with the compiler.
5. Verification: at least 3000 random programs (nested control flow, function calls with several arguments, recursion, arrays of all kinds, all operators including edge values such as -2147483648 / -1, shifts by large counts, deep expressions that run out of registers) run through both the interpreter and the compiler plus engine E (emu/machine.mjs, written by someone else right now, will appear soon; interface in section 2 and in emu/README.md), comparing all globals, arrays and results. Directed tests for error messages and debug information. A few readable sample programs in lang/examples/ (each under 60 lines), among them one that draws something moving on the screen.`

const game = (prev) => `${INTRO}

YOUR PART: the game. Folders: game/ and tests/game/. The compiler has just been finished by someone else. Their report: ${JSON.stringify(prev)}. Read docs/LANGUAGE.md.

Write game/blocks.pane, a falling-blocks game for the 128 x 144 screen with four colours per pixel (dark, teal, amber, white; see the contract). It will be played by people in a browser at 64 ticks per second, and its source will be printed on the chip and read by curious people who do not program. It must be a pleasure in both ways.

Game: board of 10 columns by 18 rows of 8 x 8 pixel squares on the left (80 pixels), a side panel of 48 pixels with score, lines, level and the next piece. The seven pieces, told apart by colour and by the pattern of their squares (you have three non-dark colours, so use solid, striped, dotted, framed and shaded squares: make them handsome). Left, right, soft drop, turn, hard drop, start/pause. Key repeat that feels right. Fair random numbers (a shuffled bag of seven), seeded from the moment the player presses start. Lines flash before they disappear. Levels get faster. Title screen, pause, game over with a clear way to start again. Short sounds through TONE for move, turn, land, line, level, game over: pleasant, never shrill, never stuck on. No trade names anywhere: do not call it Tetris. Give it a short name of its own.
At power-up the RAM is random noise: the program's first act is to clear the screen, top to bottom, slowly enough to be seen (about a third of a second).

Program style: small functions with plain names, one idea per statement, a short comment on every variable, table and function and on every line that is not self-evident, in words a twelve-year-old follows. These comments are shown when people ask why a pixel is lit, so write comments that explain the reason ("the player pressed left"). Keep positions and state in named variables (piece column, piece row, piece kind, turns) and keep the cause chain clean: the key handling statement that moves the piece should be a plain "column = column - 1" style assignment under an if that tests the key.
Budget: at most 2600 instructions of the 4096, tables at most 2 KB; an ordinary tick with a moving piece should need well under 6000 cycles, and no tick with a line clear may delay the next tick by more than a few ticks.

Tests and tools:
- tests/game/play.mjs: run the game on engine E with scripted keys, dump the screen to PNG (write a small encoder or use pillow) in the page's colours: teal (70,200,190), amber (240,160,60), both = near white, dark = (18,20,24), each pixel drawn as 4 x 4. Look at the pictures yourself and improve the graphics until title, play, pause and game over look good.
- game/autopilot.mjs: a module (node and browser) that looks at the RAM of a machine through the addresses in the debug information and decides key presses like a decent, human-speed player. It is used as the demo player on the page and for long tests. It presses keys only through the key pads.
- Recorded runs in the format of section 7.6: at least a short one (about 1.5 million cycles) with human-like play, one long one (about 60 million cycles) of autopilot play with several line clears and a level change, and one that ends in game over and restarts.
- Tests: rules (pieces never overlap, lines clear properly, score adds up) checked against an independent model of the board in JavaScript driven by the same events; the checked build (array bounds) survives 200 million cycles of random keys and autopilot play without a stop; worst-case cycles per tick measured and reported; the sound stops.`

const tsim = `${INTRO}

YOUR PART: engine T, the transistor-level simulator. Folders: tsim/ and tests/tsim/. In the end it will run on the transistors extracted from the chip layout (about 430,000) and must agree with the gate-level simulator on every named net in every cycle; in the page it produces the slow-motion waves.

1. tsim/flatten.py: from build/netlist.json (being written now by someone else, section 7.2) plus hw/cells.py and hw/macros.py and a program image, write the schematic transistor netlist build/schematic.tnet in the format of 7.4, with estimated capacitances (gate, drain and a wire estimate). Until the real netlist exists, build test netlists yourself (ring of cells, adders, a register bit array, a small RAM and a small ROM bank).
2. tsim/tsim.c: an event-driven switch-level simulator with timing, in plain C that compiles natively and to WebAssembly without libc. Model: nets with values 0, 1 (and an explicit unknown for errors), transistors as switches with strengths (weak pull-up, access, ordinary) in the manner of Bryant's switch-level model: the strongest path to a supply wins, a tie between 0 and 1 of equal strength is an error that must be reported, an isolated net keeps its value. When a gate net changes, the connected group of nets around the affected channels is re-evaluated through conducting transistors only. New values take effect after a delay computed from resistance times capacitance (RC along the path, in the manner of IRSIM); a pending change is cancelled when it is re-evaluated to no change. Pick resistance and capacitance constants for a 0.25 to 0.3 micrometre process from a citable source and name it. Every event keeps: time in picoseconds, net, new value, and which event caused it.
   Interface (also WASM exports): load a netlist from memory; set all net values from a list (state injection) and settle internal nodes consistently; drive clock, reset and key pins; run one full clock cycle with given high and low phase lengths and return the time of the last event in each phase; run n cycles; read net values; optional event log for one cycle in a buffer the page can read.
   Performance matters: bit-packed or byte arrays, no allocation while running, adjacency in flat arrays. Aim for at least 5,000 cycles per second on the whole chip natively, more if you can. Think about the big shared lines (RAM columns with 192 cells, ROM columns with 256): only conducting neighbours may cost time.
3. tsim/lockstep: a native test program (C, or C called from Python) that runs T next to engine G (build/gates.c, being written now) on a program image and a recorded key log and compares every named net at the settled point of every cycle, and the RAM and register cells; reports the first difference with names. Start from any snapshot of G by state injection, so that a long run can be split into segments checked independently.
4. Verification now, before the real chip exists: every cell of hw/cells.py for all input combinations; flip-flop and latch sequences; ripple adder against arithmetic; RAM and ROM blocks from hw/macros.py at full size with random reads and writes against an array model; X and fight detection by deliberately broken netlists. When build/netlist.json and build/gates.c appear (check from time to time), do the full lockstep on random programs and, when it exists, on the game. Measure and report speed and the critical path (the longest settle time seen, and which nets).
5. tsim/README.md: the model, its limits in plain words, the interface, how to run.`

const pnr = `${INTRO}

YOUR PART: placement and routing. Folder: pnr/ and tests/pnr/. Input: build/netlist.json (7.2, being written now), build/abstract.json (7.8, being written by the layout people), and a floorplan. Output: positions of every standard cell and macro, and the wires that connect every net.

1. pnr/floorplan.py: the floorplan of section 5 of the contract as data: RAM on the left (macro "ram", about 6656 wide plus decoder), on the right the two rows of eight ROM banks with a strip of standard-cell rows between them for unit romsel, below them the processor, then tables and the small units. Compute positions from the real sizes in abstract.json; origins on multiples of 8. Keep channels between blocks where many wires run. Pads on the die edge.
2. pnr/place.py: standard cells in rows (height row_h, alternate rows flipped, widths multiples of 8). The datapath is structured: a cell with bit = i goes to the row of bit i (32 rows, bit 31 on top), and the units form vertical bands in the order of the table in section 3 (you may reorder bands and tune widths to shorten wires). The register file is an array: 15 columns (x1 to x15) of REGBIT cells, one per row, aligned so that its word and read-select lines are straight vertical wires. Control cells (bit = -1) go into extra rows above and below and into free space near their loads. Then improve positions inside the bands and in the control rows by simulated annealing on wire length. Fill gaps and keep the supply rails continuous. The result should look orderly: this picture is what people will see.
3. pnr/route.cpp (called from pnr/route.py): a grid router on the grid of section 5 with layers m2 (vertical), m3 (horizontal), m4 (vertical), m5 (horizontal, not over the RAM), vias between them, negotiated congestion with rip-up and reroute until no two nets share a grid point or a via conflict. Wires are 4 wide on a pitch of 8, so grid-legal means rule-legal, except for things you must handle: vias and line ends next to each other, minimum lengths, pins blocked by neighbouring pins' vias, macro blockages. Multi-pin nets as trees. Power: rails of the rows and the macros connected by vertical straps on m4 and horizontal ones on m5 or by a ring; make the supply connected everywhere.
4. pnr/check.py: an independent check of the result: every net connected (flood fill over shapes on the grid), no two nets touching, no wire on blocked areas, all pins reached. pnr/draw.py: a picture (PNG) of placement coloured by unit and of the routing, so that you and others can look at it. Look at it yourself and improve.
5. Output: build/placement.json ({"cells": {name: [x, y, orientation]}, "macros": {...}, "pads": {...}, "die": [w, h]}) and build/routes.json (per net: rectangles (layer, x0, y0, x1, y1) and vias), plus build/floorplan.json.
Until the real inputs exist, write a generator for a realistic stand-in (about 3000 cells with the same structure and macros with pins) and get everything working on it; switch to the real files as soon as they appear (look from time to time), and tune on them. The real cells and macros may not all be ready when you finish; in that case report what is missing and leave commands that will work when they arrive.
6. pnr/README.md: method, how to run, quality numbers (wire length, vias, overflow, row use).`

const web = `${INTRO}

YOUR PART: the page. Folder: web/ (and web/tests/). You build the renderer, camera, labels, controls and page structure on stand-in data now; real layout, circuit and game replace the stand-ins over the next hours, so keep the data loading in one module with the formats of section 7.7, 7.3 and 7.1. Engine E, the compiler and engine G appear in emu/, lang/ and build/ while you work; use them as soon as they exist, with a small Pane program if the game is not there yet.

The experience, in order of importance:
1. The first second: the whole chip fills the window, as if under a microscope, and on its left part a game is being played by a demo player, in glowing teal and amber. The rest of the chip glitters with real activity. One line of text says what this is and that any key takes over. It must look like something people have never seen, and beautiful: think of real die photographs, optics and fine instruments, not of neon dashboards. Choose the palette and the type with care (labels like those on instruments, a good monospace for code). One fixed dark palette for both themes is right here.
2. Zooming with wheel, pinch, double click and buttons is perfectly smooth, centred on the pointer, with a little inertia, over a range of about 1 to 3000. Dragging pans. Nothing pops: layers, labels and detail fade in and out. Seen whole, upper metal and the glowing screen dominate; going in, a pixel turns out to be two stripes, the stripes turn transparent and show the memory cell below; in the program memory the function names appear, then the source lines, then assembly text next to the bits, then the single transistors; in the processor first the names of the units with their live values in plain words ("adder: 17 + (-1) = 16"), then wires, then gates with their names and symbols, then transistors with channels that visibly open and close.
3. Time slows down as you zoom in, as described in section 9 of the contract, with a readout such as "1 second here is 0.4 microseconds on the chip" and a scale bar. A control to pause, step one instruction, and override the speed.
4. Pointing at or tapping anything (wire, gate, transistor, memory cell, pixel, instruction row) names it, says in one plain sentence what it is, shows its value now, and highlights the whole net.
5. Playing: arrow keys and space on a keyboard, on-screen buttons on touch devices. Keys must not scroll the page. Sound from the speaker pin, off until the first user gesture, with a mute button.
Leave clean places for features that come later: a panel for "why" answers and for the program source with editing, a button that starts a guided dive (camera path along recorded stops), playback of timed events from engine T for slow motion.

Technical shape: plain ES modules in web/src/ (data, sim, camera, renderer, labels, inspector, ui, main), WebGL2 with instanced rectangles sorted by layer and tile, live net values in a texture so that colours change without touching geometry, the memory blocks drawn from templates by instancing visible cells only, and from textures when far away (average colours correctly, no shimmer). web/build.mjs bundles everything into one self-contained dist/index.html (inline script, inline base64 data, WebAssembly inline; no eval). Development build with separate files is fine too. Frame cost on an ordinary laptop GPU must stay under about 8 ms at every zoom; here there is only a software renderer, so measure draw calls, instances and overdraw instead and keep them bounded (state your bounds). Works at 360 px width, respects prefers-reduced-motion, keyboard focus visible, no horizontal scroll. Errors are shown on the page, never swallowed.
Implement the camera path of van Wijk and Nuij (2003), "Smooth and efficient zooming and panning", for flights between places; get the formulas from the paper (see docs/prior_work/zoom-interfaces.md when it exists), not from memory.
Stand-in data: a generator in web/standin/ that produces chip.json, chip.bin and random but plausible activity with the sizes given in the contract (die about 12000 x 11400, about 3000 cells, about 200,000 wire and cell rectangles, 16 ROM banks, RAM of 192 x 256 cells with templates you draw yourself by hand following section 4 and hw/macros.py).
Check your work by taking screenshots with Playwright at about ten zoom levels and places, at 1400 x 900 and at 390 x 844, and look at every one of them critically; iterate until each looks finished. Keep the final set in web/tests/shots/ as PNG of reasonable size (only the last set). Write tests for camera mathematics (round trips, path end points), picking, and that the page loads without errors.
web/README.md: structure, data flow, how to build, how to add a feature.`

phase('Build')
const run = (key, prompt, phaseName) => agent(prompt, { label: key, phase: phaseName || 'Build', schema: REPORT })

const [e, h, l, t, p, w] = await parallel([
  () => run('emulator', emu),
  () => run('circuit', hw).then(async r => ({ circuit: r, proof: r ? await run('formal proof', formal(r), 'Second step') : null })),
  () => run('compiler', lang).then(async r => ({ compiler: r, game: r ? await run('game', game(r), 'Second step') : null })),
  () => run('transistor simulator', tsim),
  () => run('place and route', pnr),
  () => run('page', web),
])
return { emulator: e, ...h, ...l, tsim: t, pnr: p, web: w }
