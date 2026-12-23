# Architecture

This document is the contract between the parts of the project. If you need to
change something here, change it here first and say so in `docs/NOTES.md`.

## 1. What we are building

One web page that shows one complete computer. The whole computer is a single
silicon chip, about two millimetres wide. The chip has a screen, and the screen
is not a separate device: each picture element sits directly on top of the two
memory cells that hold it. A falling-blocks game runs on the chip and can be
played.

You can zoom from the whole chip down to one transistor without a cut. On the
way you pass the program (each instruction is one row of the program memory,
with its source line printed over it), the machine code (each one bit is a
transistor, each zero bit a gap), the processor, its registers and adder, the
logic gates, and the transistors. Everything you see is live.

Time zooms with space. Seen whole, the chip runs at about one million
instructions per second. As you go in, time slows down, until you can watch one
instruction move through the gates as a wave.

You can pause, click a pixel and ask why it is lit. The page finds the store
that wrote it, the source line, the values that line used and where they came
from, and so on back to a key you pressed. Each claimed cause is checked by
running the machine again without it. The whole screen can be coloured by the key
press responsible for each pixel, and one key press can be taken out of the past to
see two worlds, with and without it, on the same chip. This, and not the zoom, is
the heart of the project (`docs/WHY.md`, `docs/prior_work.md`).

### Names used everywhere

| name | meaning |
|---|---|
| Glass | the chip and the whole computer |
| Pane | the small language the game is written in (`.pane` files) |
| engine G | gate-level simulator. Evaluates every gate once per clock cycle. Fast (over 1 MHz in a browser) |
| engine T | transistor-level simulator. Every transistor is a switch, with delays. Slow, used for slow motion and for checking |
| engine E | instruction-level emulator in JavaScript. Used as reference, for replay and for the why questions |

## 2. The machine as the programmer sees it

Instruction set: RV32E, that is the RISC-V base integer set with 16 registers
(x0 to x15), version of the ratified unprivileged specification. One instruction
takes one clock cycle. No interrupts, no control registers.

- `fence` (opcode 0001111, funct3 000) does nothing.
- `ecall` (0x00000073) and `ebreak` (0x00100073) stop the machine.
- `wfi` (0x10500073) sleeps: the machine repeats this instruction until the next
  tick, then goes on. A tick comes every 16384 cycles.
- Everything else outside RV32E is illegal and stops the machine with the fault
  flag set. That includes a register number above 15 in a register field that
  the instruction really uses.

### Memory map (byte addresses, data side)

| address | size | what |
|---|---|---|
| 0x00000 to 0x03FFF | 16 KB | program memory, 4096 instructions. Only the instruction fetch can read it. A load or store here is a fault |
| 0x10000 to 0x107FF | 2 KB | table memory, read only, 512 words: constant data |
| 0x20000 to 0x217FF | 6 KB | RAM, 1536 words. The first 4608 bytes are the screen |
| 0x40000 | word | KEYS, read only. bit 0 left, 1 right, 2 down, 3 turn, 4 drop, 5 start |
| 0x40004 | word | TIME, read only: number of clock cycles since reset |
| 0x40008 | word | TONE, read and write, 16 bits: half period of the speaker square wave minus one, in cycles; 0 is silence |

Faults (all stop the machine, set the fault flag, and leave the program counter
on the faulting instruction; the instruction has no effect): illegal
instruction; fetch from an address of 0x4000 or above; load or store outside the
table; store to table memory, KEYS or TIME; misaligned load or store; any access
to 0x4000C to 0x4000F; a load or store to the I/O registers that is not a full
word; a taken branch or jump to an address that is not a multiple of four.

RAM and registers hold random bits at power-up. Programs must initialise what
they use. Simulators start them from a fixed pseudo-random pattern (section 7.5)
so that runs can be repeated.

### Screen

128 x 144 pixels, two bits per pixel. Row y starts at 0x20000 + 32*y. Pixel x is
in word x // 16 of the row, bits 2*(x % 16) (called plane A) and 2*(x % 16) + 1
(plane B). Plane A lights a teal stripe over the left half of the pixel, plane B
an amber stripe over the right half. Both together look white, neither is dark.
So a halfword 0x5555 is eight teal pixels, 0xAAAA eight amber, 0xFFFF eight white.

### What happens in one cycle, exactly

State: pc, x1 to x15, ram, time (32 bits), tone_p, tone_c (16 bits each), spk,
k1, k2 (6 bits each), halted, fault.

    ir     = rom[pc[13:2]]
    tick   = (time[13:0] == 0x3FFF)
    stall  = is_wfi and not tick
    bad    = any fault condition above
    stop   = bad or is_ecall or is_ebreak
    go     = not reset and not halted and not stall and not stop
    KEYS reads k2, TIME reads time, TONE reads tone_p

    second half of the cycle (clock low):
      if go and the instruction is a store to RAM: write the bytes

    at the rising clock edge that ends the cycle:
      if reset:
        pc = 0; time = 0; tone_p = tone_c = 0; spk = 0; k1 = k2 = 0; halted = fault = 0
        (registers and RAM keep their contents)
      else:
        time = time + 1                       (always, also when halted)
        k2 = k1; k1 = key pads
        if tone_c == 0: tone_c = tone_p; spk = (not spk) and (tone_p != 0)
        else:           tone_c = tone_c - 1
        if go and the instruction is a store to TONE: tone_p = rs2[15:0]
        if go: pc = next pc; if the instruction writes rd and rd != 0: x[rd] = result
        halted = halted or stop
        fault  = fault or bad

(tone_c and spk use the old tone_p.) Reset is held for at least two cycles at
power-up. Key pads change only between cycles.

Nominal clock: 1,048,576 Hz, so a tick is 1/64 second.

## 3. The circuit

Single cycle: everything between two rising clock edges is one long wave through
combinational logic, from the program counter to the next program counter.

Clocking: one clock. After the rising edge the clock is high and the logic
settles. When it goes low, RAM writes happen. At the next rising edge the
flip-flops and registers take their new values.

**Settled values.** Whenever a file, a test or the page talks about "the value of
a net in cycle n", it means the value after everything has settled with the
clock low, just before the rising edge that ends cycle n.

Rules for the logic:
- Only the cells in `hw/cells.py`. No constants as cell inputs: simplify instead.
- Structure over cleverness. The page has to explain this circuit. Ripple-carry
  adders (the carry visibly walks from bit to bit), a shifter of five stages of
  two-way choosers, one-hot select lines with AND-OR selection.
- Every gate belongs to a unit (table below), and every gate that handles bit i
  of a word carries `bit = i`. Control logic has `bit = -1`.
- A net that drives more than about 12 gate inputs is buffered with BUF4 or
  INV4 cells, as a tree when needed. Buffered copies are separate nets.
- Every bus has a short plain-English description.

Units, in the intended left-to-right order of the datapath:

| unit | contents |
|---|---|
| pc | program counter flip-flops (bits 31 to 2) and the choice of the next pc |
| pcinc | pc + 4 |
| target | pc + immediate, for branches, jumps and auipc |
| imm | immediate generator |
| regs | register file: REGBIT array, LOADs, read inverters, write latches and drivers |
| opsel | second operand: register or immediate |
| adder | adder and subtractor, also used for load and store addresses |
| compare | equal and less-than results from the adder |
| logic | and, or, xor |
| shifter | right rotator of five stages plus mask, does all three shifts |
| result | selects the result of the instruction, value to write back |
| loadalign | picks bytes or halfwords out of a loaded word and extends the sign |
| storealign | replicates bytes and halfwords for stores, byte enables |
| decode | instruction decoder and control (bit = -1) |
| memctl | address checks, block selects, RAM and table address lines |
| timer | TIME counter and tick |
| tone | tone generator |
| keys | key synchronisers |
| romsel | program memory: bank select, gated address lines, output inverters |
| tabsel | table memory: the same |

Register file. Bits x1 to x15 are REGBIT cells. Register x0 has no cells, so a
read of x0 pulls nothing low and gives zero. Write: LAT cells hold the write
data, the register number and the write enable; they are open while the clock is
low. While the clock is high the word line of the chosen register opens. The
effect is the same as edge-triggered writing at the rising edge.

RAM writes: write enables are gated with clock low.

Buses with fixed names (settled values must be available under these names):
`pc` (32 wide, bits 0 and 1 are constant zero and have no net), `ir`, `imm`,
`rs1`, `rs2`, `opb`, `sum`, `result` (value written back), `target`, `pcplus4`,
`nextpc`, `memrdata` (word from the data side before alignment), `loaded` (after
alignment), `storedata` (after alignment), `time`, and scalars `go`, `stall`,
`halted`, `fault`, `tick`, `spk`, `taken`, `regwrite`, `memwrite`, `memread`.

## 4. The memory blocks

Transistor schematics are in `hw/macros.py`. All three memories work the same
way: a select line goes high, and the selected transistors pull column wires low
against a weak pull-up.

- Program memory: 16 banks (`rom0` to `rom15`) of 256 rows. Bank = pc[13:10],
  row = pc[9:2]. Row 0 is at the top, so the program reads downwards like a page.
  Bit 0 is at the left. Address lines are driven only in the bank being read.
- Table memory: 2 banks (`tab0`, `tab1`) of the same kind. Bank = addr[10], row =
  addr[9:2]. Enabled only by loads from table memory. All outputs are zero when
  disabled.
- RAM: 192 rows of 256 cells. Row = addr[12:5], word = addr[4:2]. Column c holds
  bit c % 32 of word c // 32. Rows 0 to 143 are the screen, rows 144 to 191 are
  working memory. All outputs are zero when disabled.

## 5. The chip

### Layers and grid

All coordinates are integers in lambda; 1 lambda = 0.15 micrometres. The origin
is the lower left corner of the die, y points up. Layers from bottom to top:

`nwell, ndiff, pdiff, ntap, ptap, poly, cont, m1, v1, m2, v2, m3, v3, m4, v4, m5`

`ndiff` and `pdiff` are source/drain regions of NMOS and PMOS transistors,
`ntap` is the n-well contact region, `ptap` the substrate contact region.
`layout/rules.py` holds the design rules (modelled on the MOSIS scalable rules,
see `docs/prior_work/layout-facts.md`) and the GDS layer numbers.

Routing grid: tracks at x = 4 + 8i and y = 4 + 8j, wires 4 wide, vias 2 x 2 with
4 x 4 pads. m1 is used inside cells, m2 and m4 run vertically, m3 and m5
horizontally.

Standard cells: height ROW_H (80 unless `layout/rules.py` says otherwise), widths
multiples of 8, GND rail (m1) centred on the bottom edge, VDD rail on the top
edge, alternate rows flipped so that rails are shared. Every pin has an m1 shape
that covers at least one grid point where a via to m2 may land.

### Floorplan (sizes are estimates, `build/floorplan.json` has the real ones)

    +--------------------+---------------------------+
    |                    |  rom0 ... rom7            |
    |  screen            |  (strip with select logic)|
    |  144 rows of RAM   |  rom8 ... rom15           |
    |                    +---------------------------+
    |                    |  processor: 32 rows, one  |
    |--------------------|  per bit, bit 31 at top;  |
    |  working memory    |  control rows above       |
    |  48 rows of RAM    |                           |
    |  column circuits   |  tables, timer, tone, keys|
    +--------------------+---------------------------+

RAM cell: 26 wide, 52 high, so a pixel (two cells) is a 52 x 52 square and the
screen is 6656 x 7488 lambda, about 1.0 x 1.1 mm. In the 144 screen rows each
cell carries an m5 plate connected to its storage node q: that is the stripe of
the pixel. Left cell of a pair: plane A. Right cell: plane B.

ROM cell: 8 x 8, one row per instruction.

Pads on the die edge: clk, reset, key[0..5], spk, halted, fault, vdd, gnd.

## 6. Who checks whom

1. `tests/test_cells.py`: each cell's transistors compute its logic.
2. E against QEMU and the official RISC-V tests.
3. G against E: same state after every cycle, on random programs and the game.
4. G's fast code against a plain scalar evaluation of the netlist: every net.
5. Formal: the netlist's next-state function equals a behavioural description
   written independently from the specification, for all inputs (SAT).
6. Compiler: random Pane programs, compiled code against an interpreter.
7. Layout: design rules (KLayout), layout against schematic (KLayout).
8. T, running on the transistors extracted from the layout, against G: every
   named net in every cycle, on the game.
9. The page: same state hash after a recorded game as the native build.
10. Why answers: each claimed cause is removed and the machine re-run.

## 7. Files and formats

### 7.1 Program image: `build/<program>.json` (written by the Pane compiler)

    { "name": "blocks",
      "rom":    [u32, ...],      up to 4096 instruction words, address 0 first
      "tables": [u32, ...],      up to 512 words of table memory
      "asm":    ["addi sp, sp, -16", ...],   text per instruction word
      "debug":  {
        "source": "full source text",
        "line":   [n, ...],      source line per instruction (1-based, 0 = runtime)
        "stmt":   [id, ...],     statement per instruction (-1 = none)
        "role":   ["value"|"address"|"test"|"jump"|"call"|"frame"|"loop", ...],
        "functions": [{"name","start","end","line","params":[..],"doc"}],
        "globals":   [{"name","addr","elem":1|2|4,"signed":bool,"count","line","doc"}],
        "tables":    [{"name","addr","elem","count","line","doc"}],
        "constants": [{"name","value","line","doc"}],
        "locals":    [{"fn","name","line","doc","reg":n or null,"stack":offset or null,"from":index,"to":index}],
        "stmts":     [{"id","fn","kind","line","text","doc","target":name or null,"parent":id or -1}]
      } }

Function ranges are instruction indices, end exclusive. `kind` is one of assign,
store, if, elif, else, while, for, return, call, break, continue, init. `parent`
is the innermost if, elif, else, while or for that controls the statement. `doc`
is the comment attached to the declaration or line, without the `#`.

### 7.2 Gate netlist: `build/netlist.json` (written by `hw/`)

    { "nets":   ["name", ...],                      index = net id; "gnd" and "vdd" are 0 and 1
      "cells":  [["name","TYPE",[net ids in the order of Cell.pins],"unit",bit], ...],
      "macros": [{"name":"ram","kind":"ram","pins":{"at[0]":id, ...}},
                 {"name":"rom0","kind":"rom","pins":{...}}, ...],
      "ports":  {"clk":id,"reset":id,"key[0]":id, ..., "spk":id,"halted":id,"fault":id},
      "buses":  [{"name","width","nets":[ids, lowest bit first],"unit","desc"}],
      "units":  [{"id","title","desc"}] }

Net names look like `adder.carry[5]`. Nets inside the memory blocks are named
`ram.wl[17]`, `ram.bl[3]`, `ram.q[r][c]`, `rom5.r[12]`, `rom5.bl[3]`, with the
local names of `hw/macros.py` after the dot; nets inside cells are
`<cell name>.<node>`.

### 7.3 Engine G: `build/gates.c`, `build/gates.wasm`, `build/gates.json`

C interface (also the WASM exports). Memory is exported as `memory`.

    void     g_power_up(void);           random pattern in RAM and registers (7.5), other state zero
    void     g_set_reset(uint32_t on);
    void     g_set_keys(uint32_t bits);
    uint32_t g_run(uint32_t n);          run n cycles; returns the number run (stops early only when halted)
    void     g_settle(void);             recompute all nets for the present state without a clock edge
    uint32_t *g_words(void);             settled value of every bus, one 32-bit word per bus
    uint32_t *g_rom(void);  uint32_t *g_tables(void);   4096 and 512 words, writable
    uint32_t *g_ram(void);               1536 words
    uint32_t *g_regs(void);              16 words, [0] always 0
    uint32_t *g_state(void);             pc, time, tone_p, tone_c, spk, k1, k2, halted, fault

`gates.json` lists for every bus the index of its word, and for every net the
word and bit that hold its value (`netWord`, `netBit`, -1 when the net is inside
a memory block). g_run must be exact also while asleep; it may use a short cut
when only the counters change.

### 7.4 Transistor netlist: `build/<name>.tnet` (binary) and `build/<name>.tnet.json`

Little-endian. Header: magic u32 0x54454E31, version 1, number of nets, number of
transistors. Then per transistor arrays, each of the full length, in this order:
type u8 (0 = n, 1 = p), strength u8 (1 weak, 2 access, 3 ordinary), pad to 4
bytes, gate i32, source i32, drain i32, width u16, length u16, then per net:
capacitance f32 in femtofarads. Nets 0 and 1 are gnd and vdd. The JSON has the
net names.

Every net that works a gate must have the name it has in the circuit (`<net>`, `<cell>.<node>`
or `<block>.<node>`). Nets inside a stack of transistors may have any name. The strength
follows from the size alone, `strength()` in `tsim/process.py`; every finger of a wide
transistor has the strength of the whole.

### 7.5 Power-up pattern

xorshift32 with seed 0x9E3779B9: `x ^= x << 13; x ^= x >> 17; x ^= x << 5` (32
bits), one step per value, the value after the step is used. First the 1536 RAM
words in address order, then x1 to x15.

### 7.6 Recorded runs: `tests/runs/<name>.json`

    { "program": "blocks", "image_crc32", "about": "what happens in it",
      "cycles": n, "keys": [[cycle, bits], ...],
      "final": {"pc","time","regs":[16],"ram_crc32","screen_crc32","halted","fault"} }

A run is good only for the program with which it was recorded: `image_crc32` is the CRC-32 of
its program words followed by its table words. A machine that halts before the last cycle is an error.

Reset is on for cycles 0 and 1 and released before cycle 2. `[c, bits]` means the
pads are set to `bits` before cycle c starts. Cycle 0 is the first cycle after
g_power_up. Because time is cleared by reset, time = cycle - 2 after release.

### 7.7 Layout data for the page: `build/chip.json` and `build/chip.bin`

    { "lambda_um": 0.15, "die": {"w","h"}, "row_h": 80,
      "layers": [...],
      "nets": ["name", ...],                 may be a subset, own numbering
      "netG": [[word, bit] or null, ...],    where engine G keeps the value
      "netT": [id in the transistor netlist or -1, ...],
      "rects": {"m1": {"offset","count"}, ...},
      "cells": {"types": ["INV",...], "offset","count", "names": [...]},
      "transistors": {"offset","count"},
      "units": [{"id","title","desc","x","y","w","h"}],
      "macros": [{"name","kind","x","y","w","h","flipy", ...}],
      "templates": {"ram_cell": {"w","h","rects":[["layer",x0,y0,x1,y1,"role"],...]}, ...},
      "pads": [{"name","net","x","y","w","h"}] }

`rects` cover standard cells and all routing. Binary, little-endian, per layer:
x0, y0, x1, y1 as i16, then net u16 (separate arrays, coordinates first). Cells:
x, y i16, type u8, orientation u8 (bit 0 mirrored in x, bit 1 flipped in y).
Transistors: x0, y0, x1, y1 of the gate area i16, kind u8, pad, gate net u16.
The arrays inside the memory blocks are not listed; they are drawn from the
templates and the `macros` entries.

### 7.8 Shapes and abstracts for the layout tools

Every layout generator in `layout/` returns shapes as tuples
`(layer, x0, y0, x1, y1, node)`: integer rectangles in lambda, with the name of
the electrical node they belong to (names as in `hw/cells.py` and
`hw/macros.py`; None for wells). Transistors are not listed: they are where poly
crosses ndiff or pdiff.

`build/abstract.json` is what the placer and router need to know:

    { "row_h": 80,
      "cells":  {"INV": {"w": 16,
                         "pins": {"A": [[4,28],[4,36]], ...},
                         "m2":   [[x0,y0,x1,y1], ...]}, ...},
      "macros": {"rom": {"w","h","pins": {"at[0]": [["m2",x,y], ...], ...},
                         "blocked": {"m1": [[x0,y0,x1,y1], ...], "m2": [...], ...}},
                 "ram": {...}} }

Cell pins: grid points, relative to the lower left corner of the unflipped cell,
where a via from m1 to m2 may land. `m2`: metal 2 used inside the cell. Macro
pins: grid points and the layer on which the router may connect. Macro origins
are placed on multiples of 8. Blocked rectangles may not be used by the router.

## 8. The language Pane

Made to be read by people who do not program, because it is printed on the chip.
Python-like: blocks by indentation, one statement per line, `#` comments.
Everything is a 32-bit signed integer.

    const COLS = 10
    var px                       # column of the falling piece
    var board bytes[180]         # colour of each settled square
    table shapes halves = 0x0F00, 0x2222        # constant data, table memory

    fun fits(x, y):
        for i in 0..4:           # 0, 1, 2, 3
            if board[y * COLS + x + i] != 0:
                return 0
        return 1

Statements: assignment (`=`, `+=`, `-=`), array store, `if / elif / else`,
`while`, `for i in a..b`, `return`, `break`, `continue`, call. Operators: `+ - *
/ %`, `& | ^ ~ << >>` (arithmetic right shift) and `>>>` (logical), comparisons,
`and or not` with short circuit. `*` by a constant becomes shifts and adds,
otherwise a small runtime routine; `/` and `%` a runtime routine (truncate toward
zero as in RISC-V). Array element kinds: `bytes`, `halves` (unsigned), `words`.
Built in: `screen` (halves, 2304 of them, at 0x20000), `KEYS`, `TIME` (read),
`TONE` (assign), `sleep()`, `halt()`. Locals are declared by first assignment.

Compiler in JavaScript (ES modules, no dependencies), runs in node and in the
page, because the page lets people edit the program. Full description in
`docs/LANGUAGE.md`.

## 9. The page

One HTML file, no network access needed except optional fonts. Plain modules in
`web/src/`, put together by `web/build.mjs`. WebGL2 for the chip, a 2D canvas on
top for text. Works with mouse, touch and keyboard, at 360 px width too.
Everything of the page's own is served inline; the page must run inside a
sandboxed frame without downloads, alerts or remote requests.

Time and zoom: the page has one number z, CSS pixels per lambda. The default time
rate falls smoothly from 1,048,576 cycles per second (z below 0.3) to a few
instructions per second where the program text is readable, to one instruction in
several seconds at gate and transistor level. The viewer can override it. While
the chip sleeps in slow motion, the page skips ahead to the next instruction.

Above roughly 30 cycles per second engine G drives the picture and nets show
their average over samples taken during the frame. Below that, engine T computes
each cycle as a sequence of timed events and the page plays them back.

Engine E runs in step in the background, checks G's state after every frame, and
keeps the snapshots needed for going back in time and for the why questions.

## 10. Why questions

See `docs/WHY.md` (written with the engine). The short version: E re-runs a
stretch of history from a snapshot and records, for every instruction, which
earlier instructions produced its inputs. Statements, not instructions, are the
unit of explanation. Each step of an answer has a place on the chip and a cycle
in time, so the camera can go there. Each step is checked by re-running with that
step removed.
