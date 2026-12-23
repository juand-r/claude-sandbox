# Working notes for the formal proof

Plan and log. The finished description is in `README.md`.

## Plan

- [x] `spec.v` from the contract (section 2) and the RISC-V manual, before any circuit
      source is opened
- [x] run the official RISC-V tests on the specification itself
- [x] read the circuit, decide where to cut it
- [x] proof pipeline: yosys reads both sides, one yes/no question per group of outputs,
      cadical answers, ABC answers again
- [x] the processor (everything between the memories)
- [x] register file: word lines, read lines. No separate proof needed, it is in `theorem.v`
- [x] memory blocks: row, bank and word selection, from the transistor lists of `hw/macros.py`
- [x] clocks: every storage cell gets the clock it should; glitches and races (`wiring.py`)
- [x] mutations: show that the proof can fail, and look at every survivor
- [x] the complete netlist in step with the specification, as a check on the cutting
- [x] README with statement, assumptions, times

## Log

Sources used for the specification: `docs/ARCHITECTURE.md` section 2, and the RISC-V
Instruction Set Manual, Volume I, release 20250508 (repository riscv/riscv-isa-manual,
tag 20250508, files `src/rv32.adoc`, `src/rv32e.adoc`, `src/rv-32-64g.adoc` and the
immediate figures). Release 20240411 has the same table of RV32I instructions.

04:15 UTC, 23 December 2026: `spec.v` finished and frozen before any circuit file was opened
(seen until then: the two documents in `docs/`, `hw/cells.py`, `hw/macros.py` and the
summary that the builder of the circuit wrote for the others). The module `glass_spec` has
SHA-256 `ec135d710b064718a7acbffc8eaa013c5fa9cf9f934c8b8fdf73c31328543e88`
(`sed -n '/glass_spec (/,/^endmodule/p' spec.v | sha256sum`). Any later change is listed here.

Places where the contract leaves something open, and how it was read:

- Byte order in RAM and tables is not stated. Read as little-endian.
- KEYS and TONE are 6 and 16 bits; the other bits of the word are read as zero.
- `halted = halted or stop` and `fault = fault or bad` are taken literally, also in states
  that no program can reach (halted, not at fault, and standing on an illegal word).

### First results

Before 04:54 UTC. All of `theorem.v` proved by cadical in half a minute, without splitting anything
into cases. ABC (`iprove`), a second prover with its own encoding, agrees on the second half
of the cycle in 41 s.

What went differently from the plan, and why:

- First version: the two read ports got "the register that is open" as a free word, and a
  separate claim said which register is open. Refuted: for `lui` the circuit opens no
  register at port a, so that the adder adds zero. That is right, my claim was too strong.
  Now both sides get all 480 register bits. The statement is shorter and the solver does
  not mind.
- "Address lines of a block that is off are all low" is not true for the RAM while the clock
  is high: there only `dis` holds the rows shut. That is enough, so the claim is now "at most
  one row is open".
- The net `stall` is not exactly "wfi and no tick" as in the contract: it is also high for the
  illegal words 0x10500070, 0x10500071 and 0x10500072. The machine stops with a fault there
  all the same, so no state is wrong. Engine G has a short cut for sleeping that looks at
  `stall`; tried on the three words, it is not misled, because it looks for a halt first.
- yosys puts an undefined bit (x) into a branch of the specification that is never used
  (spk and tone_c while reset is high). Undefined bits are dangerous in a proof, because a
  tool may choose their value. They are now turned into free inputs, so the proof holds for
  any choice.
- Second prover: ABC first said "satisfiable" for claims that cadical had proved. ABC was
  asked the wrong question. `cone NAME` drops the inversion of an output, `cone -O NUMBER`
  does not. The same mistake the other way round would report an output that is always 1 as
  proved, so `test_proof.py` now asks both provers about outputs with known answers.
- Register bit: `storage.v` first showed the old bit on the read lines while the new one is
  being written. The transistors show the new one. No claim depends on it, but now the read
  ports show anything at all during a write (an input of its own), which is stronger and
  needs no argument.
- `wiring.py` first demanded a single path from the clock to every line that makes storage
  change. The latch enables have two, on purpose: they open late and shut at once. What
  matters is that all paths push the same way, so that is the check now.

### Races

The builder's report says that the latches of the register file shut before new data come.
Counting the gates on the shortest and longest path by hand gave wrong numbers twice: once
because a NOR gate falls as soon as one input rises, so its slow input does not matter, and
once because some data paths are blocked by a select line. `wiring.py` now follows all nets
gate by gate after an edge, with the data unknown. That needs no judgement about paths.

### Memory blocks

- A latch made of four NAND gates can flicker when it opens. The first version of the check on
  storage cells called that an error. It is harmless, because all word lines are low then. The
  check now demands one final state, and no movement at all while a cell has to hold.
- `theorem.v` promised less than `blocks.py` had tried in three places: opposite data lines only
  for the bytes that are written, no claim about `dis` of the RAM while the clock is high, and
  storage cells tried only with one input changing at a time. All three are closed now, and all
  still true.
- The first version of "a closed RAM keeps its bits" did not find a row that `dis` does not
  close. One open row alone is only a read, so no bit is lost. The check now also looks at the
  row lines. `test_proof.py` has the case.

### Names of the bits

The AIGER file of yosys counts the bits of a vector from 0, also if the vector is declared as
`x[511:32]`. The first version of the reader took these numbers as they were. No proof depends
on it, but a counterexample would have named the wrong register. The comparison with iverilog
found it. `test_prove_reports_a_broken_circuit` now checks the name of the register.

### Wires with fixed names

At first only `go`, `stall` and `tick` were claimed. The page says in words what all the wires
with fixed names show, so they are all claimed now, as far as an instruction uses them. One
claim was refuted at first: `memrdata` is zero when nothing is read, but during a store it was
not. The reason was `storage.v`, which let the read lines of the RAM show anything during a
store. The transistors pull a read line only through a word select line, so `storage.v` now says
that, and `blocks.py` checks it.

### Mutations

A trial run with 40 changes: 38 rejected, 2 survivors, both in the upper bits of an adder for
the program counter. Reading the netlist said "harmless", but reading is not a proof, so
`mutate.py` now asks the solver when the changed cell gives another value at all. For all
survivors so far the answer is "only while no instruction is carried out".

The full run, seed 1, 400 changes: 394 rejected (389 by random states, 5 by the solver), 6
survivors, all of the same kind. The list is in `README.md`. Adding the claims about wires with
fixed names changed nothing here: the same six survive with and without them.

One change that only the solver had rejected (`memctl.zero[20]`, input B always 0) was also made
directly in a copy of the netlist and given to `prove.py`. Same verdict, and the counterexample
fits: a store to 0x22085d, where the changed gate does not see bit 21.

### State at the end

Proved netlist: `build/glass_netlist.v` of 04:04 UTC, 23 December 2026, SHA-256
`89ea052c16a1f4389a54413da764718544729348a17d581833819ca10f99acce`. `prove.py` prints this
number, so it is easy to see whether the circuit has changed since. After any change in `hw/`
the proof has to be run again.

`glass_spec` in `spec.v` is still the frozen text (see the top of this log). Nothing in `hw/` was
changed for the proof.

Ideas that were not followed:

- All single changes of one kind, for example every input of every cell tied to 0 and to 1,
  instead of a random sample. That would take a few hours of one core.
- A proof with delays: the longest path in each half, and the four races, with the
  capacitances of the real layout.
