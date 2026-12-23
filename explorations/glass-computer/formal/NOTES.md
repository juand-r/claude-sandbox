# Working notes for the formal proof

Plan and log. The finished description is in `README.md`.

## Plan

- [x] `spec.v` from the contract (section 2) and the RISC-V manual, before any circuit
      source is opened
- [x] run the official RISC-V tests on the specification itself
- [ ] read the circuit, decide where to cut it
- [ ] proof pipeline: yosys reads both sides, one yes/no question per group of outputs,
      cadical answers
- [ ] the processor (everything between the memories)
- [ ] register file: word lines, read lines
- [ ] memory blocks: row, bank and word selection, from the transistor lists of `hw/macros.py`
- [ ] clocks: every storage cell gets the clock it should
- [ ] mutations: show that the proof can fail
- [ ] README with statement, assumptions, times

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

05:10 UTC. All of `theorem.v` proved by cadical in half a minute, without splitting anything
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
