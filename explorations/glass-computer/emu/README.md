# Engine E, the emulator

Runs programs of the Glass computer one instruction at a time and gives the state
of `docs/ARCHITECTURE.md`, section 2, after every clock cycle. ES modules without
dependencies, for node and the browser.

    import { Machine, Trace } from "./machine.mjs";
    const machine = new Machine(image);       // { rom, tables }, see 7.1; the power is on
    machine.setReset(1); machine.run(2); machine.setReset(0);
    machine.setKeys(1);                       // left, from the next cycle on
    machine.run(1048576);                     // one second; returns the cycles run

| member | meaning |
|---|---|
| `run(n)` | n cycles. Less only if the machine halts; the cycle that halts it counts. 0 if it had halted |
| `step()` | exactly one cycle, also after a halt, when time and tone go on |
| `powerUp()`, `load(image)` | power off and on; new program, state unchanged |
| `snapshot()`, `restore(s)` | all state and inputs, but not the program |
| `stateHash()` | CRC-32 of the whole state. The same for engine G: `crc32(ram, crc32(regs, crc32(state)))` |
| `pc time toneP toneC spk k1 k2 halted fault` | the state, all numbers |
| `regs` | x0 to x15, signed |
| `ram`, `ram16`, `ram8` | the RAM as unsigned words, halfwords, bytes; `ramS32`, `ramS16`, `ramS8` signed |
| `cycle` | cycles since power-up, the numbering of 7.6 |

State may be written between runs, for example to undo the effect of one
instruction. `decode(word)` gives name, registers and immediate. `disasm.mjs` has
`disassemble(word, address)` and `encode(name, operands)`, `crc.mjs` the CRC-32,
and `runs.mjs` plays, checks and makes the recorded runs of 7.6.

## Traces

`machine.runTraced(n, trace)` runs like `run(n)` and fills in `trace = new
Trace(capacity)`. It stops when the trace is full. Call it again to go on, or
`trace.clear()` to begin anew. Entry i, below `trace.count`, is the i-th completed
instruction. Cycles asleep or in reset have no entry, nor has the instruction that
stops the machine.

| array | entry i |
|---|---|
| `cycle`, `pc` | when and where |
| `result` | value written to rd, 0 if none |
| `address`, `value` | of a load or store, else 0. `value` is what was loaded, after sign extension, or the stored bits |
| `from1`, `from2` | entry that last wrote register rs1 and rs2 |
| `fromByte[4 * i + b]` | entry that last wrote byte b of what was loaded |

A negative number in the last three is not an entry: `BEFORE` (-1) written before
the trace began, `NONE` (-2) nothing there (x0, unused field, TONE after a reset),
`FROM_TABLE` (-3), `FROM_KEYS` (-4), `FROM_TIME` (-5). After the run
`lastReg[r]`, `lastByte[b]` (byte b of the RAM) and `lastTone` say in the same way
who wrote each of them last.

## Tests

    node --test --test-concurrency=1 tests/emu/*.test.mjs      about a minute
    node tests/emu/speed.mjs                                   instructions per second
    node tests/emu/mutation.mjs machine                        do the tests notice small changes to machine.mjs?

They need `qemu-riscv32`, `llvm-mc`, `riscv64-unknown-elf-gcc` and `google-chrome`. The
first run downloads the official RISC-V tests into `build/riscv-tests/`; `node
tests/emu/riscv-tests/build.mjs` builds only these. The recorded games in `tests/runs/`
are played too, and need the program in `build/` with which they were recorded. The
mutation check takes about an hour for `machine`, a few minutes for `disasm`, `crc` and
`runs`.
