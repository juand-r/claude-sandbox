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
