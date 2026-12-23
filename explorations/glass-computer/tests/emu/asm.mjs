// A small assembler for the test programs. It reads the syntax that
// emu/disasm.mjs writes, plus labels ("name:"), comments after #, and
//   li rd, value     any 32 bit value, one or two instructions
//   nop, j label, .word value

import { INSTRUCTIONS } from "../../emu/machine.mjs";
import { encode, REGISTER_NAMES } from "../../emu/disasm.mjs";

const FORMAT = Object.fromEntries(INSTRUCTIONS.map(({ name, format }) => [name, format]));

function register(text) {
  const n = /^x\d+$/.test(text) ? Number(text.slice(1)) : REGISTER_NAMES.indexOf(text);
  if (n < 0) throw new Error(`no register "${text}"`);
  return n;
}

function number(text) {
  const v = Number(text);
  if (text === "" || !Number.isInteger(v)) throw new Error(`"${text}" is not a number`);
  return v;
}

/** The one or two instructions that load a constant. */
function loadConstant(rd, value) {
  const v = value | 0, low = v << 20 >> 20, high = v - low | 0;
  if (high === 0) return [encode("addi", { rd, rs1: 0, imm: low })];
  const upper = encode("lui", { rd, imm: high });
  return low === 0 ? [upper] : [upper, encode("addi", { rd, rs1: rd, imm: low })];
}

/** Assembles a program that starts at address 0. Returns its words. */
export function assemble(source) {
  const lines = source.split("\n").map(line => line.replace(/#.*/, "").trim()).filter(Boolean);
  const labels = {};
  // First with every label at 0, to find where the labels are, then for good.
  // This works because the length of an instruction never depends on a label.
  const pass = known => {
    const words = [];
    for (const line of lines) {
      const label = line.match(/^(\w+):$/);
      if (label) labels[label[1]] = 4 * words.length;
      else words.push(...instruction(line, 4 * words.length, known));
    }
    return words;
  };
  pass(false);
  return pass(true);

  function instruction(line, address, known) {
    const [, name, rest] = line.match(/^(\S+)\s*(.*)$/);
    const args = rest === "" ? [] : rest.split(",").map(a => a.trim());
    const distance = text => {
      if (/^-?\d/.test(text)) return number(text) - address | 0;
      if (known && !(text in labels)) throw new Error(`no label "${text}"`);
      return known ? labels[text] - address : 0;
    };
    const memory = text => {
      const [, offset, base] = text.match(/^(.*)\((\w+)\)$/);
      return { imm: number(offset), rs1: register(base) };
    };
    switch (name) {
      case ".word": return args.map(a => number(a) >>> 0);
      case "nop": return [encode("addi", { rd: 0, rs1: 0, imm: 0 })];
      case "li": return loadConstant(register(args[0]), number(args[1]));
      case "j": return [encode("jal", { rd: 0, imm: distance(args[0]) })];
    }
    switch (FORMAT[name]) {
      case "R": return [encode(name, { rd: register(args[0]), rs1: register(args[1]), rs2: register(args[2]) })];
      case "I":
        if (args.length === 2) return [encode(name, { rd: register(args[0]), ...memory(args[1]) })];
        return [encode(name, { rd: register(args[0]), rs1: register(args[1]), imm: number(args[2]) })];
      case "shift": return [encode(name, { rd: register(args[0]), rs1: register(args[1]), imm: number(args[2]) })];
      case "S": return [encode(name, { rs2: register(args[0]), ...memory(args[1]) })];
      case "B": return [encode(name, { rs1: register(args[0]), rs2: register(args[1]), imm: distance(args[2]) })];
      case "U": return [encode(name, { rd: register(args[0]), imm: number(args[1]) << 12 })];
      case "J": return [encode(name, { rd: register(args[0]), imm: distance(args[1]) })];
      case "none": return [encode(name)];
      default: throw new Error(`cannot assemble "${line}"`);
    }
  }
}
