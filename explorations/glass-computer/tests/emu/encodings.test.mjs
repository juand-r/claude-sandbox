// The instruction decoder against the table in the RISC-V specification, and
// against three other programs: LLVM, QEMU and GNU objdump.

import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { decode, INSTRUCTIONS } from "../../emu/machine.mjs";
import { disassemble, encode } from "../../emu/disasm.mjs";
import { SPEC, decodeBySpec } from "./spec.mjs";
import { Random } from "./random.mjs";
import { assemble } from "./asm.mjs";
import { allIllegalOnQemu } from "./qemu.mjs";

const hex = v => "0x" + (v >>> 0).toString(16).padStart(8, "0");
const OPCODE_FENCE = 0x0F, OPCODE_SYSTEM = 0x73, OPCODE_OP_IMM = 0x13;
const OPCODES_VECTOR = [0x07, 0x27, 0x57];                     // LOAD-FP, STORE-FP, OP-V
const HIGH_REGISTERS = 0x01080800;                             // bit 4 of rs2, rs1 and rd

/** Random words, a given number for each instruction, registers up to x31. */
function wordsPerInstruction(random, count) {
  return SPEC.flatMap(({ bits, mask }) => Array.from({ length: count }, () => ((random.word() & ~mask) | bits) >>> 0));
}

/** For each of the 2^17 combinations of opcode, funct3 and funct7: a few words
 *  with random other bits, at least one of them with all registers below 16. */
function* everyCombination(random) {
  for (let k = 0; k < 2 ** 17; k++) {
    const fixed = (k & 0x7F) | (k >> 7 & 7) << 12 | k >> 10 << 25, free = 0x01FF8F80;
    yield ((random.word() & free & ~HIGH_REGISTERS) | fixed) >>> 0;
    yield ((random.word() & free) | fixed) >>> 0;
  }
}

test("the instruction table has the same fixed bits as the specification", () => {
  assert.equal(SPEC.length, 41);
  assert.deepEqual(INSTRUCTIONS.map(i => i.name).sort(), SPEC.map(row => row.name).sort());
  for (const row of SPEC) {
    const ours = INSTRUCTIONS.find(i => i.name === row.name);
    assert.deepEqual([hex(ours.bits), hex(ours.mask)], [hex(row.bits), hex(row.mask)], row.name);
  }
});

/** Compares our decoder with the specification on one word. */
function assertSameDecoding(word) {
  const ours = decode(word), theirs = decodeBySpec(word);
  if (theirs === null) {
    assert.equal(ours, null, `${hex(word)} is illegal`);
    return false;
  }
  assert.ok(ours, `${hex(word)} is ${theirs.name}`);
  const { name, rd, rs1, rs2, imm } = ours;
  // Not deepEqual on every word: this runs half a million times.
  if (name !== theirs.name || rd !== theirs.rd || rs1 !== theirs.rs1 || rs2 !== theirs.rs2 || imm !== theirs.imm) {
    assert.deepEqual({ name, rd, rs1, rs2, imm }, theirs, hex(word));
  }
  return true;
}

test("fields and immediates are decoded as in the specification", () => {
  const random = new Random(1);
  let legal = 0, words = 0;
  for (const word of wordsPerInstruction(random, 3000)) {
    legal += assertSameDecoding(word) ? 1 : 0;
    words++;
  }
  // Every single variable bit on its own.
  for (const { bits, mask } of SPEC) {
    for (let b = 0; b < 32; b++) {
      if (!(mask >>> b & 1)) assertSameDecoding((bits | 1 << b) >>> 0);
    }
  }
  console.log(`${words} words, ${legal} of them legal in RV32E`);
});

/** Everything that looks like ecall. */
const systemWords = Array.from({ length: 4096 }, (_, funct12) => (funct12 << 20 | OPCODE_SYSTEM) >>> 0);

test("exactly the instructions of the specification are legal", () => {
  let legal = 0;
  const words = [...everyCombination(new Random(2)), ...systemWords];
  for (const word of words) legal += assertSameDecoding(word) ? 1 : 0;
  console.log(`${words.length} words, ${legal} legal`);
});

test("QEMU as a plain RV32I processor refuses every word that we refuse", () => {
  const illegal = [...everyCombination(new Random(7)), ...systemWords].filter(word => decode(word) === null);
  const words = illegal.filter(word => {
    // QEMU 8.2.2 executes the vector instructions that move whole registers even
    // when it is told to have no vectors. LLVM, below, checks these three opcodes.
    if (OPCODES_VECTOR.includes(word & 0x7F)) return false;
    // RV32I has registers x16 to x31. Words that are illegal here for that reason only are fine there.
    return decode((word & ~HIGH_REGISTERS) >>> 0) === null;
  });
  if (!allIllegalOnQemu(words)) {
    let first = 0, end = words.length;                         // the first accepted word is in this range
    while (end - first > 1) {
      const middle = first + end >> 1;
      if (allIllegalOnQemu(words.slice(first, middle))) first = middle;
      else end = middle;
    }
    assert.fail(`QEMU executes ${hex(words[first])}`);
  }
  assert.ok(words.length > 200000);
  console.log(`QEMU: ${words.length} words refused, ${illegal.length - words.length} illegal words left out`);
});

test("LLVM's RV32E disassembler accepts the same words", () => {
  const words = [...everyCombination(new Random(3))].filter(word => {
    const opcode = word & 0x7F;
    if ((opcode & 3) !== 3) return false;                      // LLVM would read a 16 bit instruction
    // LLVM allows shift distances above 31, which only RV64 has. QEMU refuses
    // them, in the test above.
    if (opcode === OPCODE_OP_IMM && (word >>> 12 & 3) === 1 && word >>> 25 & 1) return false;
    // The specification wants every FENCE accepted, LLVM knows only the usual
    // ones. LLVM also knows control registers and supervisor instructions.
    return opcode !== OPCODE_FENCE && opcode !== OPCODE_SYSTEM;
  });
  const input = words.map(word => [0, 8, 16, 24].map(s => "0x" + (word >>> s & 0xFF).toString(16)).join(" ")).join("\n");
  const { stderr, status } = spawnSync("llvm-mc", ["--disassemble", "-triple=riscv32", "-mattr=+e"], { input, encoding: "utf8", maxBuffer: 1e9 });
  assert.equal(status, 0);
  const refused = new Set([...stderr.matchAll(/^<stdin>:(\d+):\d+: warning: invalid instruction encoding/gm)].map(m => Number(m[1]) - 1));
  let legal = 0;
  words.forEach((word, i) => {
    assert.equal(decode(word) === null, refused.has(i), `${hex(word)}: ours says ${disassemble(word, 0)}`);
    if (decode(word) !== null) legal++;
  });
  assert.ok(legal > 1000);
  console.log(`LLVM: ${words.length} words, ${legal} legal`);
});

test("the disassembler writes what objdump writes", () => {
  const random = new Random(4);
  const words = wordsPerInstruction(random, 400).filter(word => decode(word) !== null && (word & 0x7F) !== OPCODE_FENCE);
  // Hardly any random fence is one that objdump knows. These are all of them.
  for (let sets = 0; sets < 256; sets++) words.push((sets << 20 | OPCODE_FENCE) >>> 0);
  words.push(0x8330000F);                                      // fence.tso
  const folder = mkdtempSync(join(tmpdir(), "glass-objdump-"));
  const file = join(folder, "words.bin");
  writeFileSync(file, Buffer.from(Uint32Array.from(words).buffer));
  const listing = execFileSync("riscv64-unknown-elf-objdump", ["-D", "-b", "binary", "-m", "riscv:rv32", "-M", "no-aliases", file], { encoding: "utf8", maxBuffer: 1e9 });
  rmSync(folder, { recursive: true });
  const lines = [...listing.matchAll(/^ *([0-9a-f]+):\t([0-9a-f]{8}) +\t(.*)$/gm)];
  assert.equal(lines.length, words.length);
  lines.forEach(([, address, word, text], i) => {
    assert.deepEqual([parseInt(address, 16), parseInt(word, 16)], [4 * i, words[i]]);
    // Differences in style: spaces, shift distances in hexadecimal, empty
    // fence sets as "unknown", and remarks after #.
    const theirs = text.replace(/ #.*/, "").replace("\t", " ").replaceAll(",", ", ").replaceAll("unknown", "0")
      .replace(/^(s(?:ll|rl|ra)i .*, )(0x\w+)$/, (_, start, distance) => start + Number(distance));
    assert.equal(disassemble(words[i], 4 * i), theirs);
  });
  console.log(`${words.length} lines`);
});

test("a fence with reserved settings is shown as the ordinary fence that it acts as", () => {
  // "Base implementations shall treat all such reserved configurations as FENCE
  // instructions (with fm=0000)" (chapter RV32I).
  assert.equal(disassemble(0x8320000F, 0), "fence rw, r");     // the mode of fence.tso with other sets
  assert.equal(disassemble(0x1330000F, 0), "fence rw, rw");
  assert.equal(disassemble(0x0F58880F, 0), "fence iorw, ow");  // with register numbers
});

test("illegal words are shown as data", () => {
  assert.equal(disassemble(0, 0), ".word 0x00000000");
  assert.equal(disassemble(0x02A50533, 0), ".word 0x02a50533");
});

test("encode is the inverse of decode and refuses what does not fit", () => {
  for (const word of wordsPerInstruction(new Random(5), 500)) {
    const d = decode(word);
    if (d === null || d.name === "fence") continue;            // the fields of fence are not operands
    const operands = Object.fromEntries(["rd", "rs1", "rs2", "imm"].filter(f => d[f] !== -1 || f === "imm").map(f => [f, d[f]]));
    assert.equal(hex(encode(d.name, operands)), hex(word), disassemble(word, 0));
  }
  const refused = [
    ["addi", { rd: 1, rs1: 1, imm: 2048 }], ["addi", { rd: 1, rs1: 1, imm: -2049 }], ["addi", { rd: 16, rs1: 1, imm: 0 }],
    ["add", { rd: 1, rs1: 2, rs2: 16 }], ["add", { rd: 1, rs1: 2, rs2: 3, imm: 4 }], ["slli", { rd: 1, rs1: 1, imm: 32 }],
    ["beq", { rs1: 1, rs2: 1, imm: 4096 }], ["beq", { rs1: 1, rs2: 1, imm: 3 }], ["jal", { rd: 1, imm: 2 ** 20 }],
    ["lui", { rd: 1, imm: 0x1001 }], ["sw", { rd: 1, rs1: 1, rs2: 1 }], ["mul", { rd: 1, rs1: 1, rs2: 1 }],
  ];
  for (const [name, operands] of refused) assert.throws(() => encode(name, operands), `${name} ${JSON.stringify(operands)}`);
});

test("operands that are left out are zero", () => {
  for (const { name, bits } of SPEC) assert.equal(hex(encode(name)), hex(bits), name);
});

test("the text can be assembled again", () => {
  for (const word of wordsPerInstruction(new Random(6), 200)) {
    const d = decode(word);
    if (d === null || d.name === "fence") continue;
    assert.equal(hex(assemble(disassemble(word, 0))[0]), hex(word), disassemble(word, 0));
  }
});
