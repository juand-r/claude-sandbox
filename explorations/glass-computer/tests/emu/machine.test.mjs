// What QEMU and the official tests cannot check: the cycle rules of section 2 of
// docs/ARCHITECTURE.md, each with a small program and the expected result
// worked out by hand.

import test from "node:test";
import assert from "node:assert/strict";
import * as emulator from "../../emu/machine.mjs";
import { crc32 } from "../../emu/crc.mjs";
import { assemble } from "./asm.mjs";

const { Machine } = emulator;
const TICK = 16384;
const RAM = 0x20000, TABLE = 0x10000;
const A0 = 10, A1 = 11, A2 = 12, A3 = 13;
const STATE_FIELDS = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"];

/** A machine with this program, after two cycles of reset. */
function boot(source, tables = []) {
  const machine = new Machine({ rom: assemble(source), tables });
  machine.setReset(1);
  machine.run(2);
  machine.setReset(0);
  return machine;
}

const hex = v => "0x" + (v >>> 0).toString(16);

// ------------------------------------------------------------ power and reset

test("power-up pattern (7.5)", () => {
  // The numbers come from a separate Python program: xorshift32 written out
  // with explicit 32 bit masks, and zlib.crc32.
  const machine = new Machine({ rom: [], tables: [] });
  assert.deepEqual([...machine.ram.slice(0, 4)], [0x510C4619, 0xE02E553E, 0x7BB98F3A, 0x183A8B5]);
  assert.equal(machine.ram[1535], 0x384DB6CF);
  assert.equal(machine.regs[0], 0);
  assert.equal(machine.regs[1] >>> 0, 0x5C162125);
  assert.equal(machine.regs[15] >>> 0, 0x22C2FB7E);
  assert.equal(crc32(machine.ram), 0x1A695C47);
  assert.equal(machine.stateHash(), 0x69ABAF3B);
  // Power-up again after a run gives the same state.
  machine.load({ rom: assemble("li a0, 0x20000\nsw a0, 0(a0)\nli a1, 0x40008\nsw a0, 0(a1)\necall"), tables: [] });
  machine.setKeys(63);
  machine.run(100);
  assert.notEqual(machine.stateHash(), 0x69ABAF3B);
  machine.powerUp();
  assert.equal(machine.stateHash(), 0x69ABAF3B);
  assert.equal(machine.cycle, 0);
  assert.equal(machine.keys, 0);
});

test("reset clears the state but not registers and RAM", () => {
  const source = `
    li a0, 0x20000
    li a1, 0x40008
    li a2, 100
    sw a2, 0(a1)
  loop:
    addi a2, a2, 1
    sw a2, 0(a0)
    j loop`;
  const machine = boot(source);
  machine.setKeys(5);
  machine.run(1001);
  const regs = [...machine.regs], ram = crc32(machine.ram);
  assert.ok(machine.toneP === 100 && machine.time === 1001 && machine.k2 === 5 && machine.pc !== 0);
  machine.setReset(1);
  assert.equal(machine.run(0), 0);
  assert.equal(machine.time, 1001, "nothing happens before the clock edge");
  assert.equal(machine.run(1), 1);
  for (const field of STATE_FIELDS) assert.equal(machine[field], 0, field);
  assert.equal(machine.run(50), 50);
  assert.equal(machine.time, 0, "time stands still in reset");
  assert.deepEqual([...machine.regs], regs);
  assert.equal(crc32(machine.ram), ram);
  machine.setReset(0);
  machine.run(1);
  assert.equal(machine.time, 1);
  assert.equal(machine.pc, 4);
});

test("reset restarts a halted machine", () => {
  for (const last of ["ecall", ".word 0"]) {
    const machine = boot(`addi a0, a0, 1\n${last}`);
    assert.equal(machine.run(100), 2);
    const count = machine.regs[A0];
    machine.setReset(1);
    machine.step();
    assert.equal(machine.halted + machine.fault, 0);
    machine.setReset(0);
    assert.equal(machine.run(100), 2);
    assert.equal(machine.regs[A0], count + 1);
  }
});

// ------------------------------------------------------------- how things stop

test("ecall and ebreak stop the machine without a fault", () => {
  for (const name of ["ecall", "ebreak"]) {
    const machine = boot(`li a0, 1\n${name}\nli a0, 2`);
    assert.equal(machine.run(1000), 2, "the cycle that stops the machine is counted");
    assert.deepEqual([machine.halted, machine.fault, machine.pc, machine.regs[A0], machine.time], [1, 0, 4, 1, 2]);
    assert.equal(machine.run(1000), 0, "a halted machine does not run");
    assert.equal(machine.time, 2);
  }
});

test("time, tone and keys go on after a halt", () => {
  // TONE = 2 is stored in cycle 3, the edge that ends cycle 4 (the ecall) starts
  // the tone, and the speaker changes every three cycles from then on.
  const machine = boot("li a0, 0x40008\nli a1, 2\nsw a1, 0(a0)\necall");
  machine.run(100);
  assert.deepEqual([machine.time, machine.spk], [5, 1]);
  machine.setKeys(9);
  const spk = [];
  for (let i = 0; i < 9; i++) {
    machine.step();
    spk.push(machine.spk);
  }
  assert.equal(machine.time, 14);
  assert.equal(machine.k2, 9);
  assert.equal(spk.join(""), "110001110");
  assert.deepEqual([machine.halted, machine.pc], [1, 16]);
});

/** The program must run up to its last instruction, and that must be a fault
 *  without any other effect. */
function assertFault(source, what) {
  const words = assemble(source);
  const machine = boot(source, new Array(512).fill(0x01020304));
  const last = 4 * (words.length - 1);
  machine.run(words.length - 1);
  assert.deepEqual([machine.halted, machine.pc], [0, last], `${what}: the program must reach its last instruction`);
  const regs = [...machine.regs], ram = crc32(machine.ram), { time, toneP } = machine;
  assert.equal(machine.run(10), 1, `${what}: must stop in one cycle`);
  assert.deepEqual([machine.halted, machine.fault, hex(machine.pc)], [1, 1, hex(last)], what);
  assert.deepEqual([...machine.regs], regs, `${what}: registers must not change`);
  assert.equal(crc32(machine.ram), ram, `${what}: RAM must not change`);
  assert.deepEqual([machine.time, machine.toneP], [time + 1, toneP], what);
}

function assertLegal(source, what) {
  const machine = boot(source + "\necall", new Array(512).fill(0x81828384));
  machine.run(100);
  assert.deepEqual([machine.halted, machine.fault], [1, 0], `${what}: must not be a fault, stopped at ${hex(machine.pc)}`);
  return machine;
}

test("fault: illegal instructions", () => {
  const words = {
    "all zeros": 0x00000000,
    "all ones": 0xFFFFFFFF,
    "a compressed instruction": 0x00000001,
    "mul a0, a0, a0": 0x02A50533,
    "divu a0, a0, a0": 0x02A55533,
    "csrrw a0, mstatus, a0": 0x30051573,
    "csrrs a0, cycle, x0": 0xC0002573,
    "fence.i": 0x0000100F,
    "mret": 0x30200073,
    "ecall with rd = 1": 0x000000F3,
    "ecall with rs1 = 1": 0x00008073,
    "wfi with rd = 1": 0x105000F3,
    "the word after ebreak": 0x00200073,
    "lwu a0, 0(a0)": 0x00056503,
    "ld a0, 0(a0)": 0x00053503,
    "load with width 7": 0x00057503,
    "sd a0, 0(a0)": 0x00A53023,
    "store with width 4": 0x00A54023,
    "branch with condition 2": 0x00A52463,
    "branch with condition 3": 0x00A53463,
    "jalr with funct3 = 1": 0x00051067,
    "slli by 32": 0x02051513,
    "srli by 32": 0x02055513,
    "srai by 32": 0x42055513,
    "slli with bit 30": 0x40151513,
    "add with bit 26": 0x04A50533,
    "sll with bit 30": 0x40A51533,
    "and with bit 30": 0x40A57533,
    "amoadd.w": 0x00A5252F,
    "flw": 0x00052507,
  };
  for (const [what, word] of Object.entries(words)) assertFault(`li a0, 0x20000\n.word ${word}`, what);
});

test("fault: a register above x15, in every field that is used", () => {
  const RD = 16 << 7, RS1 = 16 << 15, RS2 = 16 << 20;
  const forms = {
    "add a0, a1, a2": [0x00C58533, RD, RS1, RS2],
    "addi a0, a1, 5": [0x00558513, RD, RS1],
    "slli a0, a1, 3": [0x00359513, RD, RS1],
    "lui a0, 1": [0x00001537, RD],
    "auipc a0, 1": [0x00001517, RD],
    "jal a0, 0": [0x0000056F, RD],
    "jalr a0, 0(zero)": [0x00000567, RD, RS1],
    "lw a0, 0(a1)": [0x0005A503, RD, RS1],
    "sw a0, 0(a1)": [0x00A5A023, RS1, RS2],
    "beq a0, a1, 0": [0x00B50063, RS1, RS2],
  };
  for (const [what, [word, ...bits]] of Object.entries(forms)) {
    assertLegal(`li a1, 0x20000\nli a2, 0\nj over\n.word ${word}\nover:`, what);
    const machine = boot(`li a1, 0x20000\nli a2, 0\n.word ${word}`);
    machine.run(3);
    assert.equal(machine.fault, 0, `${what} must be legal`);
    for (const bit of bits) assertFault(`li a1, 0x20000\nli a2, 0\n.word ${word | bit}`, `${what} with bits ${hex(bit)}`);
  }
  // The same bits are no register in these instructions, so they are fine.
  assertLegal("srai a0, a1, 16", "shift distance 16");
  assertLegal("addi a0, a1, 256", "immediate with bit 4 of the rs2 field");
  assertLegal(".word 0x0FF8080F", "fence with rs1 = 16 and rd = 16");
});

test("fault: no program memory at the address", () => {
  // Off the end: word 4095 is the last one.
  const rom = new Array(4096).fill(assemble("nop")[0]);
  const machine = new Machine({ rom, tables: [] });
  assert.equal(machine.run(100000), 4097);
  assert.deepEqual([machine.halted, machine.fault, hex(machine.pc)], [1, 1, "0x4000"]);
  // By a jump. The jump itself is good, so its link register is written.
  for (const target of [0x4000, 0x8000, TABLE, RAM, 0x40000, 0x7FFFFFFC, 0x80000000, 0xFFFFFFFC]) {
    const far = boot(`li a0, ${target}\njalr ra, 0(a0)`);
    const cycles = far.run(100);
    assert.deepEqual([far.halted, far.fault, hex(far.pc), far.regs[1]], [1, 1, hex(target), 4 * (cycles - 1)], hex(target));
  }
  const back = boot("jal ra, -4");
  back.run(100);
  assert.deepEqual([back.fault, hex(back.pc), back.regs[1]], [1, "0xfffffffc", 4]);
  // Address 0x4000 must not show what is at address 0, here a wfi or an ecall.
  for (const first of ["wfi", "ecall"]) {
    const alias = boot(`${first}\nli a0, 0x4000\njalr zero, 0(a0)`);
    alias.pc = 4;
    assert.equal(alias.run(100), 3, "stops at once and does not sleep");
    assert.deepEqual([alias.halted, alias.fault, hex(alias.pc)], [1, 1, "0x4000"]);
  }
});

const LOADS = { lb: 1, lbu: 1, lh: 2, lhu: 2, lw: 4 }, STORES = { sb: 1, sh: 2, sw: 4 };

/** An instruction that loads from or stores to this address. */
const access = (name, address) => `li a1, ${address}\nli a2, 0x55AA\n${name} ${name in LOADS ? "a0" : "a2"}, 0(a1)`;

test("loads and stores: every size at both ends of every region, and just outside", () => {
  const regions = [
    // First and last address, whether loads and stores work, and whether only words do.
    { name: "program", first: 0x00000, last: 0x03FFF, load: false, store: false },
    { name: "gap", first: 0x04000, last: 0x0FFFF, load: false, store: false },
    { name: "table", first: 0x10000, last: 0x107FF, load: true, store: false },
    { name: "gap", first: 0x10800, last: 0x1FFFF, load: false, store: false },
    { name: "RAM", first: 0x20000, last: 0x217FF, load: true, store: true },
    { name: "gap", first: 0x21800, last: 0x3FFFF, load: false, store: false },
    { name: "KEYS", first: 0x40000, last: 0x40003, load: true, store: false, wordsOnly: true },
    { name: "TIME", first: 0x40004, last: 0x40007, load: true, store: false, wordsOnly: true },
    { name: "TONE", first: 0x40008, last: 0x4000B, load: true, store: true, wordsOnly: true },
    { name: "hole", first: 0x4000C, last: 0x4000F, load: false, store: false },
    { name: "above", first: 0x40010, last: 0xFFFFFFFF, load: false, store: false },
  ];
  let legal = 0, faults = 0;
  for (const { name: region, first, last, load, store, wordsOnly = false } of regions) {
    const addresses = new Set();
    for (let i = 0; i < 8; i++) {
      if (first + i <= last) addresses.add(first + i);
      if (last - i >= first) addresses.add(last - i);
    }
    for (const address of addresses) {
      for (const [name, size] of Object.entries({ ...LOADS, ...STORES })) {
        const possible = (name in LOADS ? load : store) && address % size === 0 && (size === 4 || !wordsOnly);
        const what = `${name} at ${hex(address)} (${region})`;
        if (possible) assertLegal(access(name, address), what);
        else assertFault(access(name, address), what);
        if (possible) legal++;
        else faults++;
      }
    }
  }
  // Also where bit 31 or a higher address bit could be forgotten.
  for (const address of [0x80020000, 0x60000, 0xA0000, 0x120000, 0x50000, 0x90000, 0xC0000, 0x80040000, 0x30000]) {
    for (const name of ["lw", "sw"]) assertFault(access(name, address), `${name} at ${hex(address)}`);
    faults += 2;
  }
  console.log(`${legal} legal accesses, ${faults} faults`);
});

test("a load into x0 is thrown away but can still fault", () => {
  const machine = assertLegal("li a1, 0x20000\nlw zero, 0(a1)\nadd a0, zero, zero", "lw zero");
  assert.deepEqual([machine.regs[0], machine.regs[A0]], [0, 0]);
  assertFault("lw zero, 0(zero)", "lw zero from program memory");
});

test("address arithmetic wraps around at 32 bits", () => {
  const machine = assertLegal("li a1, 0xFFFFF900\nlui a2, 0x20\nadd a1, a1, a2\nli a0, 0x1234\nsw a0, 0x700(a1)\nlw a3, 0(a2)", "wrap");
  assert.equal(machine.ram[0], 0x1234);
  assert.equal(machine.regs[A3], 0x1234);
});

test("fault: a jump or taken branch to an address that is not a multiple of four", () => {
  assertFault("jal ra, 6", "jal");
  assertFault("li a0, 10\njalr ra, 0(a0)", "jalr to 10");
  assertFault("li a0, 8\njalr ra, 3(a0)", "jalr to 11, which becomes 10");
  assertFault("li a0, 0x4002\njalr ra, 0(a0)", "jalr outside the program and misaligned: the jump is at fault");
  const taken = { beq: [5, 5], bne: [5, 6], blt: [-1, 0], bge: [0, -1], bltu: [0, -1], bgeu: [-1, 0] };
  for (const [name, [a, b]] of Object.entries(taken)) {
    assertFault(`li a0, ${a}\nli a1, ${b}\n${name} a0, a1, 14`, `${name}, taken`);
    // The opposite case: not taken, so the odd distance does not matter.
    const [c, d] = name === "beq" ? [5, 6] : name === "bne" ? [5, 5] : [b, a];
    const machine = boot(`li a0, ${c}\nli a1, ${d}\n${name} a0, a1, 14\necall`);
    machine.run(100);
    assert.deepEqual([machine.fault, machine.pc], [0, 12], `${name}, not taken`);
  }
});

test("jalr clears the lowest bit of the address and may use one register twice", () => {
  const machine = boot("li ra, 13\njalr ra, 0(ra)\nebreak\necall");
  machine.run(100);
  assert.deepEqual([machine.fault, machine.pc, machine.regs[1]], [0, 12, 8]);
});

test("x0 stays zero", () => {
  const machine = assertLegal(`
    addi zero, zero, 5
    lui zero, 0x12345
    auipc zero, 1
    jal zero, 0x10
    add a0, zero, zero`, "writes to x0");
  assert.deepEqual([machine.regs[0], machine.regs[A0]], [0, 0]);
});

// ------------------------------------------------------------------- the clock

test("TIME counts cycles since reset and wraps around", () => {
  const machine = boot("li a1, 0x40004\nloop:\nlw a0, 0(a1)\nlw a2, 0(a1)\nj loop");
  machine.run(4);
  assert.deepEqual([machine.regs[A0], machine.regs[A2]], [2, 3], "li takes two instructions, so the first lw runs at time 2");
  machine.time = 0xFFFFFFFE;                      // pc is at the jump
  machine.run(3);
  assert.deepEqual([machine.regs[A0], machine.regs[A2] >>> 0, machine.time], [-1, 0, 1]);
});

test("wfi sleeps until the tick, and a tick comes every 16384 cycles", () => {
  const source = `
    li a1, 0x40004
    wfi
    lw a0, 0(a1)
    wfi
    lw a2, 0(a1)
    ecall`;
  const machine = boot(source);
  machine.run(1e6);
  // The first wfi goes on in the cycle with time = 16383, so lw reads 16384.
  assert.deepEqual([machine.regs[A0], machine.regs[A2]], [TICK, 2 * TICK]);
  assert.equal(machine.time, 2 * TICK + 2);
  assert.equal(machine.fault, 0);
});

test("wfi in the cycle of the tick does not wait, one cycle later it waits for the next", () => {
  for (const [time, expected] of [[TICK - 2, TICK], [TICK - 1, TICK], [TICK, 2 * TICK], [0, TICK], [2 ** 32 - 1, 0], [2 ** 32 - 3, 0]]) {
    const machine = boot("wfi\necall");
    machine.time = time;
    const cycles = machine.run(1e6);
    assert.equal((time + cycles - 1) % 2 ** 32, expected, `wfi reached at time ${time}`);
    assert.equal(machine.pc, 4);
  }
});

test("a run may end while asleep, at any point", () => {
  for (const pieces of [[1, 1, 1], [100, 16282, 1], [16383, 1], [16384], [5, 0, 16378, 1]]) {
    const machine = boot("wfi\nnop\necall");
    let done = 0;
    for (const n of pieces) {
      assert.equal(machine.run(n), n);
      done += n;
      assert.deepEqual([machine.time, machine.pc, machine.halted], [done, done >= TICK ? 4 : 0, 0], `pieces ${pieces}`);
    }
  }
});

test("four and a half hours in one run, asleep", () => {
  const cycles = 2 ** 34 + 5;                     // time wraps around four times
  const machine = boot("li a0, 0\nrest:\nwfi\naddi a0, a0, 1\nj rest");
  assert.equal(machine.run(cycles), cycles);
  assert.deepEqual([machine.time, machine.cycle, machine.regs[A0], hex(machine.pc)], [5, cycles + 2, 2 ** 34 / TICK, "0x4"]);
});

test("a tick is not remembered", () => {
  const machine = boot(`
    li a0, 0x40000
    li a1, 20000
  busy:
    addi a1, a1, -1
    bne a1, zero, busy
    wfi
    lw a2, 4(a0)
    ecall`);
  machine.run(1e6);
  assert.equal(machine.regs[A2], 3 * TICK, "the loop ends at about 40000, after the tick at 32767");
});

// ----------------------------------------------------------- keys and the tone

test("a key reaches the program two cycles after the pad", () => {
  // KEYS is read in cycles 1 to 6. The pads change before cycle 1 and before cycle 4.
  const machine = boot("li a1, 0x40000\nlw a2, 0(a1)\nlw a3, 0(a1)\nlw a4, 0(a1)\nlw a5, 0(a1)\nlw t0, 0(a1)\nlw t1, 0(a1)\necall");
  machine.run(1);
  machine.setKeys(42);
  const seen = [];
  for (const r of [A2, A3, 14, 15, 5, 6]) {
    machine.run(1);
    seen.push(machine.regs[r]);
    if (machine.time === 4) machine.setKeys(1);
  }
  assert.deepEqual(seen, [0, 0, 42, 42, 42, 1]);
});

test("a key is seen at the same time, however the run is cut into pieces", () => {
  // KEYS is read in cycles 1 to 6, and the pads change before cycle 1.
  const source = "li a1, 0x40000\nlw a2, 0(a1)\nlw a3, 0(a1)\nlw a4, 0(a1)\nlw a5, 0(a1)\nlw t0, 0(a1)\nlw t1, 0(a1)\necall";
  for (let first = 0; first <= 6; first++) {
    for (let second = 0; first + second <= 6; second++) {
      const machine = boot(source);
      machine.run(1);
      machine.setKeys(42);
      for (const n of [first, second, 100]) machine.run(n);
      assert.equal(machine.halted, 1);
      assert.deepEqual([A2, A3, 14, 15, 5, 6].map(r => machine.regs[r]), [0, 0, 42, 42, 42, 42], `pieces ${first}, ${second}, rest`);
    }
  }
});

test("key pads outside six bits are refused", () => {
  const machine = boot("nop");
  for (const bits of [-1, 64, 1.5, undefined, "3"]) assert.throws(() => machine.setKeys(bits), RangeError);
});

/** Times at which the speaker changes, seen by single steps. */
function toggles(machine, cycles) {
  const times = [];
  let last = machine.spk;
  for (let i = 0; i < cycles; i++) {
    machine.step();
    if (machine.spk !== last) times.push(machine.time);
    last = machine.spk;
  }
  return times;
}

test("the speaker changes every TONE + 1 cycles", () => {
  for (const period of [1, 2, 3, 100, 16383]) {
    const machine = boot(`li a0, 0x40008\nli a1, ${period}\nsw a1, 0(a0)\nrest:\nwfi\nj rest`);
    while (machine.toneP === 0) machine.step();
    // The store happened in cycle time - 1. The counter was at zero, so the next edge starts the tone.
    const first = machine.time + 1;
    const times = toggles(machine, 6 * (period + 1));
    assert.deepEqual(times, [0, 1, 2, 3, 4, 5].map(i => first + i * (period + 1)), `TONE = ${period}`);
  }
});

test("a new tone starts when the old half period is over, and 0 is silence", () => {
  const source = `
    li a0, 0x40008
    li a1, 9
    sw a1, 0(a0)
    nop
    nop
    nop
    li a1, 1
    sw a1, 0(a0)
    lw a2, 0(a0)
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    sw zero, 0(a0)
    lw a3, 0(a0)
  rest:
    j rest`;
  const machine = boot(source);
  // li a0 takes two instructions. TONE = 9 is stored in cycle 3 and first used
  // by the edge that ends cycle 4: the speaker goes high at time 5 and stays for
  // ten cycles. TONE = 1 is stored in cycle 8 and used from time 15 on, every
  // two cycles. TONE = 0 is stored in cycle 19, when the speaker is low, and at
  // time 21, when the next half period would begin, it stays low.
  assert.deepEqual(toggles(machine, 60), [5, 15, 17, 19]);
  assert.equal(machine.spk, 0);
  assert.deepEqual([machine.regs[A2], machine.regs[A3]], [1, 0]);
});

test("TONE keeps 16 bits", () => {
  const machine = assertLegal("li a0, 0x40008\nli a1, 0xABCD1234\nsw a1, 0(a0)\nlw a2, 0(a0)", "TONE");
  assert.equal(machine.regs[A2], 0x1234);
  assert.equal(machine.toneP, 0x1234);
});

// ------------------------------------------------------------ using the machine

test("run says how many cycles it ran and refuses nonsense", () => {
  const machine = boot("loop:\nli a0, 1\nj loop");
  assert.equal(machine.run(0), 0);
  assert.equal(machine.run(12345), 12345);
  assert.equal(machine.cycle, 12347, "cycle counts from power-up, with the two cycles of reset");
  for (const n of [-1, 0.5, NaN, undefined, Infinity]) assert.throws(() => machine.run(n), RangeError);
});

test("load replaces program and tables, and missing words are zero", () => {
  const machine = boot("li a0, 1\nli a1, 2\nli a2, 3\necall", [1, 2, 3]);
  machine.load({ rom: assemble("li a0, 0x10000\nlw a1, 0(a0)\nlw a2, 8(a0)"), tables: [7] });
  machine.run(100);
  assert.deepEqual([machine.regs[A1], machine.regs[A2]], [7, 0]);
  assert.deepEqual([machine.fault, machine.pc], [1, 12], "word 3 was ecall in the old program and is now zero, which is illegal");
  assert.throws(() => machine.load({ rom: new Array(4097).fill(0), tables: [] }), RangeError);
  assert.throws(() => machine.load({ rom: [], tables: new Array(513).fill(0) }), RangeError);
  for (const word of [-1, 2 ** 32, 1.5, NaN, undefined]) assert.throws(() => machine.load({ rom: [word], tables: [] }), RangeError);
});

test("tables are read as bytes, halfwords and words, lowest byte first", () => {
  const machine = assertLegal("li a5, 0x107FC\nlb a0, 3(a5)\nlbu a1, 2(a5)\nlh a2, 2(a5)\nlhu a3, 0(a5)\nlw a4, 0(a5)", "table");
  assert.deepEqual([10, 11, 12, 13, 14].map(r => hex(machine.regs[r])), ["0xffffff81", "0x82", "0xffff8182", "0x8384", "0x81828384"]);
});

test("the byte and halfword views show the same RAM", () => {
  const machine = assertLegal("li a0, 0x20010\nli a1, 0x89ABCDEF\nsw a1, 0(a0)\nsb a1, 5(a0)\nsh a1, 6(a0)", "stores");
  assert.equal(machine.ram[4], 0x89ABCDEF);
  assert.deepEqual([...machine.ram8.slice(16, 20)], [0xEF, 0xCD, 0xAB, 0x89]);
  assert.deepEqual([...machine.ram16.slice(8, 10)], [0xCDEF, 0x89AB]);
  assert.deepEqual([machine.ram8[21], machine.ram16[11]], [0xEF, 0xCDEF]);
  assert.equal(machine.ram.length, 1536);
  assert.equal(machine.ram.buffer.byteLength, 6144);
});

const BUSY = `
    li a0, 0x40000
    li a3, 0x20000
    li a4, 0
  loop:
    lw a1, 0(a0)
    lw a2, 4(a0)
    add a4, a4, a1
    xor a4, a4, a2
    andi a5, a4, 0x3FC
    add a5, a5, a3
    sw a4, 0(a5)
    sw a2, 8(a0)
    andi t0, a2, 0x70
    bne t0, zero, loop
    wfi
    j loop`;

test("snapshot and restore: the same future again", () => {
  const machine = boot(BUSY);
  machine.setKeys(3);
  machine.run(50001);
  machine.setKeys(12);                            // must be part of the snapshot
  const snapshot = machine.snapshot();
  const present = machine.stateHash();
  machine.run(1);
  machine.run(70000);
  const future = machine.stateHash(), { cycle } = machine;
  machine.setKeys(0);
  machine.setReset(1);
  machine.run(3);
  machine.setReset(0);
  machine.restore(snapshot);
  assert.equal(machine.stateHash(), present);
  machine.run(70001);
  assert.equal(machine.stateHash(), future);
  assert.equal(machine.cycle, cycle);
  // The snapshot is a copy, and can be used in another machine.
  const other = new Machine({ rom: assemble(BUSY), tables: [] });
  other.restore(snapshot);
  assert.equal(other.stateHash(), present);
  other.run(70001);
  assert.equal(other.stateHash(), future);
});

test("a snapshot holds the whole state, whatever machine it is restored to", () => {
  // Three machines in which every state field differs from its value in at least one of the others.
  const running = boot("li a0, 0x40008\nli a1, 77\nsw a1, 0(a0)\nrest:\nj rest");
  running.setKeys(33);
  running.run(1);
  running.setKeys(12);
  running.run(20);
  running.setKeys(9);
  running.run(1);
  const stopped = boot("nop\necall"), faulted = boot("nop\nnop\n.word 0");
  stopped.run(10);
  faulted.run(10);
  faulted.setReset(1);
  for (const from of [running, stopped, faulted]) {
    for (const to of [running, stopped, faulted]) {
      const old = to.snapshot(), snapshot = from.snapshot();
      to.restore(snapshot);
      assert.deepEqual(to.snapshot(), snapshot);
      assert.equal(to.stateHash(), from.stateHash());
      for (const field of [...STATE_FIELDS, "reset", "keys", "cycle"]) assert.equal(to[field], snapshot[field], field);
      to.restore(old);
    }
  }
  assert.deepEqual([running, stopped, faulted].map(m => [m.halted, m.fault, m.reset]), [[0, 0, 0], [1, 0, 0], [1, 1, 1]]);
});

test("the state hash covers every part of the state, in the documented order", () => {
  const machine = boot(BUSY);
  machine.setKeys(21);
  machine.run(123456);
  const hash = machine.stateHash();
  const { pc, time, toneP, toneC, spk, k1, k2, halted, fault } = machine;
  const words = [pc, time, toneP, toneC, spk, k1, k2, halted, fault, ...machine.regs, ...machine.ram];
  assert.equal(crc32(Uint32Array.from(words)), hash);
  for (const field of STATE_FIELDS) {
    machine[field] += 1;
    assert.notEqual(machine.stateHash(), hash, field);
    machine[field] -= 1;
  }
  for (let r = 0; r < 16; r++) {
    machine.regs[r] ^= 1;
    assert.notEqual(machine.stateHash(), hash, `x${r}`);
    machine.regs[r] ^= 1;
  }
  for (const i of [0, 1000, 1535]) {
    machine.ram[i] ^= 0x80000000;
    assert.notEqual(machine.stateHash(), hash, `RAM word ${i}`);
    machine.ram[i] ^= 0x80000000;
  }
  assert.equal(machine.stateHash(), hash);
});

test("the constants that other parts import", () => {
  const { ROM_WORDS, TABLE_BASE, TABLE_WORDS, TABLE_BYTES, RAM_BASE, RAM_WORDS, RAM_BYTES, SCREEN_BYTES, KEYS, TIME, TONE, TICK_CYCLES } = emulator;
  assert.deepEqual([ROM_WORDS, TABLE_BASE, TABLE_WORDS, TABLE_BYTES], [4096, 0x10000, 512, 2048]);
  assert.deepEqual([RAM_BASE, RAM_WORDS, RAM_BYTES, SCREEN_BYTES], [0x20000, 1536, 6144, 144 * 32]);
  assert.deepEqual([KEYS, TIME, TONE, TICK_CYCLES], [0x40000, 0x40004, 0x40008, 16384]);
});
