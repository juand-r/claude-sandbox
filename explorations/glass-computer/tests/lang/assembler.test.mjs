// The words in the program memory and the instructions printed next to them, both
// checked with the GNU assembler: it has to turn every printed line into the same word.
// Needs riscv64-unknown-elf-as and riscv64-unknown-elf-objcopy.

import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { compile } from "../../lang/pane.mjs";
import { encode, text } from "../../lang/target.mjs";
import { randomProgram } from "./programs.mjs";

function assemble(lines) {
  const folder = mkdtempSync(join(tmpdir(), "pane-")), file = name => join(folder, name);
  try {
    writeFileSync(file("a.s"), lines.join("\n") + "\n");
    execFileSync("riscv64-unknown-elf-as", ["-march=rv32e", "-mabi=ilp32e", "-mno-relax", file("a.s"), "-o", file("a.o")]);
    execFileSync("riscv64-unknown-elf-objcopy", ["-O", "binary", "-j", ".text", file("a.o"), file("a.bin")]);
    const bytes = readFileSync(file("a.bin"));
    return Array.from({ length: bytes.length / 4 }, (_, i) => bytes.readUInt32LE(4 * i));
  } finally {
    rmSync(folder, { recursive: true });
  }
}

function compareWords(words, expected, lines) {
  assert.equal(words.length, expected.length);
  words.forEach((word, i) => assert.equal(word.toString(16), expected[i].toString(16), lines[i]));
}

test("every kind of instruction with random registers and numbers", t => {
  let state = 7;
  const below = n => (state = Math.imul(state, 48271) >>> 0) % n;
  const pick = list => list[below(list.length)];
  const small = () => pick([0, 1, -1, 2047, -2048, below(4096) - 2048]);
  const registers = () => ({ rd: below(16), rs1: below(16), rs2: below(16) });
  const near = () => 2 * pick([2, -2, 2047, -2048, below(4096) - 2048]);       // half the reach of a branch is 2048 half-words
  const far = () => 2 * pick([2, -2, 2 ** 19 - 1, -(2 ** 19), below(2 ** 20) - 2 ** 19]);
  const kinds = [
    ...["add", "sub", "sll", "slt", "sltu", "xor", "srl", "sra", "or", "and"].map(op => () => ({ op, ...registers() })),
    ...["addi", "slti", "sltiu", "xori", "ori", "andi"].map(op => () => ({ op, rd: below(16), rs1: below(16), imm: small() })),
    ...["slli", "srli", "srai"].map(op => () => ({ op, rd: below(16), rs1: below(16), imm: below(32) })),
    ...["lb", "lh", "lw", "lbu", "lhu"].map(op => () => ({ op, rd: below(16), rs1: below(16), imm: small() })),
    ...["sb", "sh", "sw"].map(op => () => ({ op, rs1: below(16), rs2: below(16), imm: small() })),
    ...["beq", "bne", "blt", "bge", "bltu", "bgeu"].map(op => () => ({ op, rs1: below(16), rs2: below(16), imm: near() })),
    () => ({ op: "lui", rd: below(16), imm: pick([0, 1, 0xFFFFF, below(2 ** 20)]) }),
    () => ({ op: "jal", rd: pick([0, 1, 5]), imm: far() }),
    () => ({ op: "jalr", rd: 0, rs1: pick([1, 5]), imm: 0 }),
    ...["ecall", "ebreak", "wfi"].map(op => () => ({ op })),
  ];
  const instructions = kinds.flatMap(make => Array.from({ length: 60 }, make));
  const lines = instructions.map(ins => text(ins, ins.imm < 0 ? `.${ins.imm}` : `.+${ins.imm}`));
  compareWords(instructions.map(encode), assemble(lines), lines);
  t.diagnostic(`${instructions.length} instructions of ${kinds.length} kinds`);
});

test("whole programs, with the addresses in jumps and the names in calls", t => {
  const folder = new URL("../../lang/examples/", import.meta.url);
  const sources = [
    ...readdirSync(folder).map(file => readFileSync(new URL(file, folder), "utf8")),
    ...Array.from({ length: 150 }, (_, seed) => randomProgram(20_000 + seed, { large: seed % 10 === 0 }).source),
  ];
  let count = 0;
  for (const [n, source] of sources.entries()) {
    const { rom, asm, debug } = compile(source, { checked: n % 2 === 1 });
    const lines = asm.flatMap((line, i) => {
      const names = debug.functions.filter(f => f.start === i).map(f => `${f.name}:`);
      const isJump = /^(b\w+|j) /.test(line);
      return [...names, `at_${(4 * i).toString(16)}:`, isJump ? line.replace(/0x([0-9a-f]+)$/, "at_$1") : line];
    });
    compareWords(rom, assemble(lines), asm);
    count += rom.length;
  }
  t.diagnostic(`${sources.length} programs, ${count} instructions`);
});

test("numbers that do not fit into an instruction are refused, not cut off", () => {
  const wrong = [
    { op: "addi", rd: 1, rs1: 1, imm: 2048 }, { op: "addi", rd: 1, rs1: 1, imm: -2049 }, { op: "addi", rd: 16, rs1: 1, imm: 0 },
    { op: "add", rd: 1, rs1: 1 }, { op: "slli", rd: 1, rs1: 1, imm: 32 }, { op: "sw", rs1: 1, rs2: 1, imm: 1.5 },
    { op: "beq", rs1: 1, rs2: 1, imm: 4096 }, { op: "beq", rs1: 1, rs2: 1, imm: 3 }, { op: "jal", rd: 1, imm: 2 ** 20 },
    { op: "jal", rd: 1, imm: 5 }, { op: "lui", rd: 1, imm: 2 ** 20 }, { op: "lui", rd: 1, imm: -1 }, { op: "mul", rd: 1, rs1: 1, rs2: 1 },
  ];
  for (const ins of wrong) assert.throws(() => encode(ins), /cannot encode|no instruction/, JSON.stringify(ins));
});
