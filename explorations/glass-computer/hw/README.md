# The circuit

The processor of the Glass chip and everything around it, as a list of 3698 logic
gates and other small cells, and the tools that simulate and check this list.
`docs/ARCHITECTURE.md` is the contract: section 2 says what the machine does,
section 3 how the circuit is divided, section 7 what the files look like.

| file | what |
|---|---|
| `cells.py` | the cell library: what each cell does, and its transistors |
| `macros.py` | the transistors of the memory blocks |
| `netlist.py` | a small library for building netlists, and the rules that a netlist must obey |
| `datapath.py` | the units that work on 32 bit words, one row of gates per bit |
| `control.py` | decoder, program counter, clock counter, tone generator, keys |
| `memories.py` | address checks, and the lines into the memory blocks |
| `glass.py` | connects the units, checks the rules, writes `build/netlist.json` |
| `gates.py`, `gates_frame.c` | make engine G from the netlist |
| `gates_forced.py`, `gates_forced.c` | make a variant of engine G for a broken chip, in which any gate output can be held at 0 or 1 |
| `forced.mjs` | the broken chip as a JavaScript class |
| `scalar.py` | a second, slow and simple simulator, only for checking engine G |
| `verilog.py` | writes the netlist as Verilog, for iverilog and yosys |

## Rebuild and test

    hw/build.sh                                       about 5 seconds; makes everything below
    .venv/bin/python -m pytest tests/hw               about a minute and a half
    node tests/hw/speed.mjs                           speed of engine G
    .venv/bin/python tests/hw/mutation.py state 3 400      do the tests notice small mistakes? 12 minutes
    .venv/bin/python tests/hw/mutation.py nets 2 250       the same for the comparison net by net, 5 minutes

`build.sh` writes `netlist.json`, `gates.c`, `gates.json`, `gates.so`, `gates.wasm`
and `glass_netlist.v` into `build/`. They belong together: the numbers of nets and
words change when the circuit changes.

## How the circuit is organised

### One instruction

Every instruction takes one clock cycle, and in that cycle one wave runs through
the whole circuit.

1. `romsel` opens one row of the program memory. The row is the instruction, `ir`.
2. `decode` finds out what kind of instruction it is and switches on select lines.
   At the same time `regs` puts two registers on its read lines, and `imm` collects
   the number inside the instruction.
3. `opsel` chooses the second operand. Then `adder`, `logic` and `shifter` all work,
   whether they are asked or not. `target` and `pcinc` work out where the program
   could go next, `compare` whether a branch is taken.
4. For a load or a store the sum is an address. `memctl` checks it and opens a row
   of the RAM, or `tabsel` a row of the table memory. `loadalign` and `storealign`
   put bytes and half words into the right place.
5. `result` lets one answer through. `pc` chooses the next address.
6. At the end of the cycle the program counter, the counters and one register take
   their new values.

The longest chain of cells runs from the program counter to the bit lines of the
registers and has 113 links, two of them memory blocks. 62 links are the carry that
walks through the adder. `hw/glass.py` works these numbers out.

### The clock

There is one clock. It is high in the first half of a cycle and low in the second.

- Flip-flops take their new value when the clock rises. That begins the next cycle.
- Registers are written while the clock is high. Latches hold the answer, the
  register number and the permission to write from the cycle before. When the clock
  falls, the register closes first, and only a little later the latches open again.
  Three buffers in a row (`regs.late1` to `late3`) make this delay.
- The RAM opens a row only while the clock is low. By then the address and the
  write lines are steady. While the clock is high all rows are closed, and the
  column lines have time to recover from the last access. The data of a load
  therefore arrives in the second half of the cycle.

The value of a net in a cycle always means the value at the very end of the low
half.

### Choices that make it easier to read

- A gate has the same name as the net it drives. `sum[5]` is an XOR gate and its
  output. The letters `_n` at the end mean the opposite: `go_n` is low when `go` is
  high.
- One select line for each choice. Where one of several words is chosen, exactly
  one select line is high (or none), an AOI22 gate lets the chosen word through,
  and a NAND gate joins the groups. Nothing is encoded twice.
- A net that drives more than 12 gate inputs has a buffer, and a buffer drives at
  most 16. Strong copies are separate nets, for example `pc.take_step[0]` and `[1]`.
- The adder is a row of 32 equal columns: two XOR gates and three NAND gates each.
  To subtract, `opsel.addend` flips every bit of the second operand and
  `decode.subtract` is the first carry. A carry gate belongs to the column that
  makes it, so `adder.carry[5]` has bit number 4.
- `lui` has no way of its own to the answer. It is register 0 plus a number. The
  decoder just forces the number of the first register to 0.
- The shifter only turns words to the right. A move to the left by n is a turn to
  the right by 32 minus n. A mask then blanks the bits that came round.
- Registers and memory blocks answer on shared lines. A line is held high by a weak
  transistor, and whoever is selected pulls it low for a one. The nets are called
  `line`, and an inverter or a NAND gate behind them turns the bits round again.
- The row number of the program memory goes only to the bank that is read. This
  costs 512 cells in `romsel`, but the other 15 banks stay quiet.

### Size

Cells and transistors by unit, without the memory blocks. `hw/glass.py` prints this
table with the types of cells.

| unit | cells | transistors |
|---|---|---|
| pc | 137 | 1514 |
| pcinc | 57 | 516 |
| target | 144 | 1050 |
| imm | 50 | 406 |
| regs | 836 | 7034 |
| opsel | 68 | 808 |
| adder | 160 | 1152 |
| compare | 30 | 172 |
| logic | 96 | 768 |
| shifter | 310 | 3268 |
| result | 175 | 1426 |
| loadalign | 129 | 1104 |
| storealign | 102 | 864 |
| decode | 132 | 710 |
| memctl | 180 | 852 |
| timer | 130 | 1622 |
| tone | 152 | 1604 |
| keys | 26 | 402 |
| romsel | 680 | 4304 |
| tabsel | 104 | 476 |
| all | 3698 | 30052 |

The RAM has another 300160 transistors. Each of the 18 banks of program and table
memory has 2624, and one more for every one bit stored in it.

## Engine G, the fast simulator

`gates.py` turns the netlist into C. The generated function `cycle` contains nothing
that was written by hand: no operation and no connection of the processor. The frame
around it, `gates_frame.c`, has the memory blocks and the interface.

1. Gates of one type that drive the same bus become one operation on a 32 bit word.
   The 32 choosers behind `opb` become one statement. The names of the nets say
   which bit is which.
2. The connections are looked up in the netlist, pin by pin. Where all gates of a
   group get their input from the same bus, moved by the same distance, a shift does
   it. Where one net feeds many gates, its bit is copied to all their places. For
   example, this is the first row of switches in the shifter:

       shifter_after1 = ~~((rs1 & ~-((opb >> 0) & 1u)) | (((rs1 >> 1) | (rs1 << 31)) & -((opb >> 0) & 1u))) & 0xffffffffu;

   The word is turned by one place if bit 0 of `opb` is one. `>> 1` and `<< 31`
   were found by looking at the wires.
3. Nets that are constant while the clock is low are worked out beforehand: the
   clock and its copies, and the latches, which are open.
4. The statements are put in an order in which each one comes after those it needs.
   If two groups need each other, there are two possibilities. Either only parts of
   them do; then the groups are split by the way they are wired. Or it is a carry
   that walks from bit to bit.
5. For a carry the C code makes a guess with one ordinary addition. Then it evaluates
   all gates of the chain with this guess, again and again, until no carry changes.
   The loop ends only when every gate of the chain agrees with its inputs, so the
   result comes from the gates and not from the guess. Two tests look at this. One puts
   in a guess that is nearly always wrong and gets the same results. The other makes the
   engine stop if the real guess is ever wrong, and it never is.
6. The gates between the latches and the registers are evaluated a second time with
   the clock high, because that is when a register is written.

The generator stops with an error if it meets something it cannot describe: a loop
that is no carry chain, a flip-flop whose clock pin does not follow the clock, a RAM
that is not shut while the clock is high. The simulator itself stops (a trap) if the
circuit opens two rows of the RAM or tells a bit to become one and zero at once.

What this engine does not know is time. All gates settle at once. Races and delays
are the business of engine T (`tsim/`), which works with transistors.

`g_run` writes the words of all buses only in the last cycle of a run, and in the
cycle that halts the machine. In the other cycles the C compiler leaves out what the
next state does not need. `g_step(n)`, which is not in the contract, runs exactly n
cycles, also when the machine has halted, and writes all words in each of them.

There is one place where engine G does not follow the gates. While the machine sleeps
and the keys have settled, only the time and the tone generator change, and `g_run`
moves them ahead by a formula. The tests compare this with engine E, and with
`g_step`, which has no such short cut: all state and all words must be the same.

In node, programs that never sleep run at 7.7 to 8.6 million cycles per second of
processor time, and at 4.0 to 4.3 million if all words are written in every cycle
(`tests/hw/speed.mjs`). The contract asks for 1.5 million.

`gates.json` has `buses`, a list of `{"name", "word"}`, and for every net `netWord`
and `netBit`. A net that belongs to several buses is listed with the first one.

## The variant for a broken chip

`build/gates_forced.wasm` is made from the same netlist by the same generator. It has
the interface of engine G and in addition:

| export | what |
|---|---|
| `g_held()`, `g_level()` | two arrays of `forceWords` words. Bit i of `held[w]` says that net i of word w is held, bit i of `level[w]` at which value |
| `g_clash()`, `g_no_clash()` | 1 after a clash (see below), and the call that clears it |
| `g_may_skip(on)` | allows the short cut through the time asleep |

`build/gates_forced.json` has the same tables as `gates.json` and one more: `force`
gives `[word, bit, inverted]` for every net, or null. To hold net n at value v, set the
bit in `held`, and set it in `level` to v XOR `inverted`. `inverted` belongs to the second
output of a flip-flop or latch. The two outputs hold each other, so holding one at 1 is
the same as holding the other at 0.

3312 nets can be held. The other 60 are the clock and its copies, which this engine does
not simulate, and nets that never move while the clock is low.

There are three differences to the normal engine:

1. No gate is left out. The normal generator drops buffers, and gates that do the same
   as another one. Here each of them can break by itself.
2. A broken chip can open two rows of the RAM at once, or pull a bit both ways. What
   happens then is a matter of currents, and this engine knows none. It notes a clash,
   and `g_run` stops. In the program and table memories several open rows are no clash:
   every one bit pulls its line low, so the word read is the OR of the open rows. That
   ignores that the drawn memory might need more time.
3. The short cut through the time asleep is off unless `g_may_skip(1)` was called, and
   it is taken only after a cycle in which nothing but the counters moved, by exactly what
   the formula says. It is right as long as no gate of the units timer, tone and keys is
   held. For those leave it off. `counting` in `gates_forced.json` lists their nets.

`forced.mjs` wraps all this for JavaScript, for the page and for `experiments/`.

`tests/hw/check_forced.py` compares this engine with `scalar.py`: with nothing held, and
with one random gate held, where the plain evaluator gets a changed netlist in which
everything that reads this gate is connected to a fixed value. It also compares sleeping
programs with a broken gate with and without the short cut.

## Checks

All of these are in `tests/hw/`.

| file | compares | finds |
|---|---|---|
| `test_netlist.py` | the netlist with the rules and names of the contract | inputs tied to a supply, nets with two drivers or too many gates, loops, missing names |
| the same file | `g_run` with `g_step`: all state and all words | mistakes in the frame of engine G |
| `check_scalar.py` | engine G with `scalar.py`: every net, every cycle, and all state | mistakes of the generator |
| `check_forced.py` | the variant for a broken chip with `scalar.py`: every net, every cycle, and all state, with one gate held | mistakes of the variant |
| `lockstep.mjs` | engine G with engine E: all state after every cycle | mistakes in the circuit |
| `images.test.mjs` | the same, for the official RISC-V tests and for compiled programs | the same |
| `check_verilog.py` | the Verilog, run by iverilog, with engine G: every net, every cycle | mistakes in the Verilog, and state that a reset does not clear |
| `mutation.py` | the tests with small mistakes put into the circuit on purpose | holes in the tests |
| `prove.py` | a changed circuit with the right one, for all states at once | whether a mistake that no test noticed is harmless |

`scalar.py` shares no code with the generator. It keeps one value per net, works out
the cells one by one from the expressions in `cells.py`, and treats flip-flops as the
six cross-coupled gates they are made of. The clock really goes up and down.

`programs.py` makes the test cases, of five kinds:

1. programs that mostly make sense, with loops, jumps, sleep and a fault now and then;
2. unrelated instructions, each with a random state made for it;
3. every instruction with each single bit and each pair of bits of its word inverted;
4. every load and store at the first and last word of each memory and at each device, at
   the words just outside, and at every address that differs from these in one bit;
5. a machine that only sleeps, while keys, tones, resets and the clock counter change
   around it. This is for the short cut in `g_run`.

The third and the fourth kind leave nothing to luck. The third is there because of a
mistake that these tests found. The decoder did not look at bit 30 of the system
instructions, so the illegal word 0x50500073 put the machine to sleep. Random cases met
it only by chance. The fourth is there because no random case stored a byte in the tone
register any more after a small change in the tests.

The comparison with engine E also checks its own reach. It sorts all cycles by what
happened in them: which instruction, a branch taken or not, which memory, a fault or not.
The list must be exactly the one that follows from the contract. For example, `lw KEYS`
and `lb KEYS, fault` must occur, and `lw KEYS, fault` must not.

### Do the tests reach every gate?

In the cases of `check_scalar.py` every one of the 3372 nets was both high and low.
53 of them have the same value at the end of every cycle: the clock, its copies, and
the lines that open only while the clock is high to write a register. They were seen
to change in the first half of the cycle.

### Do the tests notice a small mistake?

`mutation.py` puts one mistake into a copy of the circuit, many times over: another
type of gate, two inputs exchanged, or one input connected to another net. Then the
tests run on the changed circuit.

| what is compared | mistakes | noticed | harmless | missed |
|---|---|---|---|---|
| the state after every cycle, with engine E (`state 3 400`) | 400 | 381 | 19 | 0 |
| every net, with engine G (`nets 2 250`) | 250 | 244 | 6 | 0 |

A mistake that no test notices is either harmless or shows a hole in the tests.
`prove.py` decides which. It writes one clock cycle of both circuits as a formula. All
state, all pads and all words in the memories are unknowns. The program cadical then
looks for values with which the two circuits do something different. If there are
none, the change is harmless. The harmless changes above are of these kinds:

- The new connection is another copy of the same signal (13 of 25).
- It is about bits 14 and up of an address made from the program counter. They matter
  only when the program counter is outside the program memory. That is a fault, and
  then the address is not used (7).
- It is about the lines into a bank of the program memory while all rows of that bank
  are held closed (3).
- It makes a difference only for values that never come together, because exactly one
  select line is high, or because `loaded` is zero when nothing is loaded (2).

This check did find a hole. With one input of `romsel.ac12_n[1]` connected to
`halted_n`, a second row of bank 12 opens once the program has stopped at an `ecall`
in this bank. No test had looked at a stopped machine in every bank. Now the random
states include machines that have stopped.
