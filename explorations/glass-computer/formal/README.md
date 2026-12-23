# Proof that the circuit is right

The processor in `build/glass_netlist.v` is made of 3698 cells (gates, flip-flops, register
bits) and 19 memory blocks. This folder proves that in every clock cycle it does what
section 2 of `docs/ARCHITECTURE.md` and the RISC-V manual demand. A test tries some programs.
The proof covers every instruction word, every content of the registers and memories and
every state of the machine, also the states that no program ever reaches.

**Result.** All 2400 claims are proved, by two solvers that work independently of each other.
No fault was found in the circuit. The proof is about ones and zeros after all signals have
settled. What it takes for granted is listed under [What is assumed](#what-is-assumed).

## How to run

From the project folder. Needed are yosys, yosys-abc, cadical, iverilog and node, and numba,
numpy and pytest in `.venv`. The circuit, `build/glass_netlist.v` and `build/netlist.json`,
comes from `hw/build.sh`. The tests of the specification also use `build/riscv-tests/`, which
`node tests/emu/riscv-tests/build.mjs` makes.

| command | what it does | time |
|---|---|---|
| `.venv/bin/python formal/prove.py` | the proof | 1.5 to 2.5 min |
| `.venv/bin/python formal/prove.py --abc` | the proof, and everything again with a second solver | 3 to 6 min |
| `.venv/bin/python formal/blocks.py` | cells and memory blocks, from their transistors | 1.5 to 2.5 min |
| `.venv/bin/python -m pytest formal -q -s -p no:cacheprovider` | tests of the specification and of the proof tools | 5 min |
| `.venv/bin/python formal/mutate.py 1 400` | 400 random changes of the circuit: does the proof notice? | 7 to 9 min |
| `.venv/bin/python formal/whole_chip.py 1 10 600` | the whole netlist in step with the specification | 40 s |

The times are for one core of a machine that was busy with other work at the time (load
about 20 on 4 cores). The computing time of the proof itself is 45 s.

`prove.py` ends with a line like `2400 claims proved, none wrong, 128 s`. If a claim is not
true, it prints a state and an instruction for which the circuit does something else, and
ends with an error. `--only registers` proves only the claims with `registers` in their name.

## What is proved

### The question

`spec.v` describes one clock cycle as a calculation: the state goes in, the next state comes
out. It was written from the two texts alone, before any file of the circuit was opened, so
that a misunderstanding in the circuit is not simply repeated.

`theorem.v` puts this specification next to the circuit and gives both the same inputs. Every
output of `theorem.v` with a name that begins with `wrong_` is a claim: it would be 1 if the
circuit did something else than the specification. The question for the solver is whether any
input can make such an output 1. The answer is no for all of them. That is the proof.

### Two halves of a cycle

    clock  ____            ____________
               |          |            |
               |__________|            |_____
               second half    first half
               of cycle n   of cycle n + 1

A cycle begins when the clock rises. The circuit uses both halves of it. In the second half the
clock is low, the result of the instruction goes into 37 latches, and a store writes the RAM.
When the clock rises again, the flip-flops take their new values. In the first half of the
next cycle the clock is high, and what is in the latches is written into its register. So
there are two theorems, one for each half:

| clock low (`clock_low`) | claims |
|---|---|
| exactly the right row of program memory is open, and the right row of the tables and the right word of the RAM if one is needed | 349 |
| flip-flops get the right next value: program counter, clock counter, tone, speaker, keys, halted, fault | 111 |
| latches get the right register number and value | 47 |
| the right bytes of the RAM are written, with the right value | 81 |
| nothing else changes: no clock pin rises, no register is written, no block has two rows open | 645 |
| the pads show speaker, halted and fault | 3 |
| the wires with fixed names in section 3 of the architecture (`result`, `sum`, `taken` ...) show what their names say | 487 |

| clock high (`clock_high`) | claims |
|---|---|
| the register with the latched number takes the latched value, all other register bits stay | 480 |
| nothing else changes: latches shut, RAM closed and not written, at most one row open in the other blocks | 197 |

### Why this is enough for whole programs

Suppose that circuit and specification hold the same state when the clock goes low in some
cycle. By the first table the flip-flops, the latches and the RAM then get exactly what the
specification says, and nothing else changes. When the clock rises, the flip-flops take their
values. By the second table the register write of the specification then happens, and nothing
else. So both hold the same state when the clock goes low again, one cycle later, and in every
cycle after that.

It has to begin somewhere. One cycle with `reset` high brings the program counter, the counters
and the flags to zero in both, whatever they were before. Registers and RAM keep whatever they
hold at that moment, and the specification starts with the same.

### What is cut out, and how the pieces are checked

The solver sees only gates. The things that hold bits are cut out by `cut.py`: what they hold
becomes a free input, what they are told to do becomes an output. Three further checks close
the cuts.

**The wiring** (`wiring.py`, part of every run of `prove.py`). The Verilog netlist has the same
cells and the same 14167 connections as `netlist.json`, from which the chip is drawn. Every
net has one driver. The exceptions are 160 shared lines, which have one weak pull-up each and
otherwise only cells that pull down. There is no loop of gates in either half, so "after all
signals have settled" has a meaning. The 659 pins that
make storage change (clocks, latch enables, word lines, RAM write enables) move at most once
at an edge of the clock, whatever the delays of the gates are, so they have no glitches.

**The cells and memory blocks** (`blocks.py`). Each is worked out from its transistor list and
compared with the lines of Verilog that the proof uses for it:

- all 14 types of gates with all input values;
- flip-flop, latch and register bit in all states, with all orders in which their inner nodes
  can move after a change of an input. While a cell has to hold, its data pins may do anything;
- a program memory bank with all 256 addresses: exactly the right row line is high, and every
  bit of every row is read correctly as 0 and as 1;
- the RAM with its 300160 transistors: the right row line and the right word for all 256 row
  addresses (rows 192 to 255 do not exist and read as zero), and each of the 49152 cells with
  every combination of old bit, new bit and write enable. While the RAM is closed, no cell
  changes, whatever the other pins do.

**The whole chip** (`whole_chip.py` and `test_proof.py`). The complete netlist, not cut, runs
random programs with resets and key presses, in step with the specification. This is a test
and not a proof. It would show a mistake in the argument that joins the pieces.

## What is assumed

About the chip:

1. **Time to settle.** In each half of the clock cycle all signals reach their final values
   before the half ends. For the first half this means above all that address and data for the
   RAM are ready when the clock falls. This proof knows nothing of delays.
2. **Four races.** At an edge of the clock, the lines that close a piece of storage have to get
   there before the new data. This is about delays too, but a slower clock does not help, so
   it deserves a look of its own in the timing of the real layout. Counted in gates, all four
   are won:

   | edge | must come first | gates | must not come before | gates |
   |---|---|---|---|---|
   | rising | all latches are shut | 3 | a latch gets new data | 4 |
   | rising | the flip-flops have their clock | 1 | a flip-flop gets new data | 3 |
   | rising | the RAM is shut | 5 | it gets a new address or new data | 8 |
   | falling | all word lines of the registers are low | 5 | a latch passes new data to them | 8 |

   The first one is the tightest. The new data that come after four gates are bit 2 of the
   return address of `jal` and `jalr`, in the latch `regs.data[2]`.
3. **Strength.** A weak pull-up loses against any path to ground, a RAM cell does not flip
   when it is read, and a write overpowers it. `blocks.py` takes this from the kind and length
   of each transistor. Only a calculation with currents can show it.
4. **Pads.** `reset` and the keys change only between cycles, as section 2 of the architecture
   says. A real key does not know about cycles. The two flip-flops behind each key are there
   for that, but what a flip-flop does when its input changes at the wrong moment is not part
   of this proof.
5. **Contents and layout.** Program word 256 b + r is in row r of bank b (tables the same), and
   the drawn chip is the circuit in `netlist.json`. This folder does not check either.

About the tools: that yosys reads Verilog as it is meant, that the solvers do not err, and
that the programs in this folder are right. To lower this risk, every claim is proved by two
solvers, cadical and ABC, each with its own translation of the AND gates into clauses. What
both have in common is that yosys turns the Verilog into AND gates. So yosys is compared with
iverilog, an unrelated program: both give the same 2670 output bits of the cut circuit for
1000 random states, and the same 234 bits of the specification for 3000. Every counterexample
is worked out again before it is shown.

What a wire shows is claimed only for the wires with fixed names, and only while an
instruction is carried out that uses the wire. All other wires matter only through what they do
to the state.

## Can the proof fail?

A proof that accepts everything looks the same as one that is right. So `mutate.py` changes one
random cell at a time and asks again. A change is another type of cell, an input tied to 0 or 1,
an input connected to another wire, or two pins exchanged.

Of 400 changes (seed 1) the proof rejects 394. For 389 of them, 4096 random states are enough
to show a claim that is not true any more. For the other 5 only the solver finds one. An
example is a gate in the address check that no longer sees bit 21 of the address: it takes a
store to 0x22085d for a store to the RAM.

A second, smaller run (seed 2, 40 changes) has no survivor.

Six changes survive:

| cell | change |
|---|---|
| `pcplus4[16]` | input B connected to `regs.ck` |
| `pcinc.carry[17]` | input A connected to `romsel.row_upper_n[0]` |
| `pcinc.carry[19]` | input A connected to `decode.pc_zero[14]` |
| `target.both_n[17]` | input B connected to `romsel.line[12]` |
| `target.both_n[22]` | input A always 0 |
| `target.both_n[26]` | input B always 1 |

All six are harmless, and for the same reason. They sit in the two adders that work out the
next address, in bits 16 to 26. While an instruction is carried out, the program counter is
below 0x4000, because beyond that the machine stops with a fault. So these bits of the
program counter are zero, no carry gets that far, and the changed gate gives the same
value as the right one. That is not only an argument: for each of the six the solver has proved
that the two values are the same whenever an instruction is carried out. When none is, the
program counter keeps its value and nobody looks at the two adders. Each of the six changed
chips also runs random programs in step with the specification.

This says something about ones and zeros only. The first of the six, for example, hangs one more
gate on a clock line, and nothing here looks at that.

`test_proof.py` breaks other things on purpose and expects that they are found: the wiring
(a missing pull-up, two drivers, a loop, a glitch, a lost race), transistors in both kinds of
memory, the storage cells, and one register line, for which `prove.py` has to name the right
register.

## Is the specification itself right?

A proof against a wrong specification is worth nothing. `test_spec.py` runs `spec.v` as a
machine, without the circuit:

- its instruction table is the same as the one in the RISC-V manual, bit for bit, plus `wfi`;
- it passes the 41 official RISC-V tests for these instructions;
- it runs random programs and random states in step with engine E, the emulator that others
  wrote for this project: 103608 cycles, 34542 of them with a fault.

Where the architecture leaves something open, the specification reads it like this: bytes in
memory are in little-endian order, and the unused upper bits of KEYS and TONE read as zero.

## What came out besides

None of these is a fault of the machine.

- The wire `stall` is not exactly "`wfi` and no tick". It is also high for three illegal words
  that differ from `wfi` only in their last two bits (0x10500070, 0x10500071, 0x10500072). The
  machine stops with a fault there all the same.
- For `lui` no register is put on the wires `rs1`, so that the adder adds zero. What `rs1` shows
  is only claimed for instructions that use it.
- `hw/macros.py` says that the address lines of a memory block are held low while the block is
  off. For the RAM that is so only in cycles that do not use it. In the first half of a load or
  a store, `dis` alone keeps its rows shut. `blocks.py` shows that this is enough.

## Files

| file | what |
|---|---|
| `spec.v` | the specification: `glass_spec` is one cycle, `glass_machine` a whole machine made of it |
| `theorem.v` | the claims |
| `storage.v` | flip-flop, latch, register bit and memory blocks with the storage taken out |
| `cut.py` | puts them into the netlist |
| `aig.py` | Verilog to AND gates and inverters, and the questions to the solvers |
| `prove.py` | the proof |
| `wiring.py`, `blocks.py`, `whole_chip.py`, `mutate.py` | the checks described above |
| `test_spec.py`, `spec_tb.v`, `engine_e.mjs` | tests of the specification |
| `test_proof.py` | tests of the proof tools |
| `NOTES.md` | what was tried and what went wrong on the way |

Everything that the programs write goes to `build/formal/`.
