// Assembly text for one instruction word, and an encoder for the other direction.

import { decode, INSTRUCTIONS } from "./machine.mjs";

/** Names of x0 to x15 in the RISC-V calling convention. */
export const REGISTER_NAMES = ["zero", "ra", "sp", "gp", "tp", "t0", "t1", "t2", "s0", "s1", "a0", "a1", "a2", "a3", "a4", "a5"];

const hex = v => "0x" + (v >>> 0).toString(16);

/** Text of the instruction `word` that stands at byte address `address`, in
 *  standard syntax, for example "addi sp, sp, -16" or "lw a0, 12(sp)". Jumps
 *  and branches show the address they lead to. Always the real instruction,
 *  never a short form such as "mv" or "ret", because the page shows the fields
 *  of the word next to the text. An illegal word gives ".word 0x...". */
export function disassemble(word, address) {
  const d = decode(word);
  if (d === null) return `.word 0x${(word >>> 0).toString(16).padStart(8, "0")}`;
  const rd = REGISTER_NAMES[d.rd], rs1 = REGISTER_NAMES[d.rs1], rs2 = REGISTER_NAMES[d.rs2];
  switch (d.format) {
    case "R": return `${d.name} ${rd}, ${rs1}, ${rs2}`;
    case "I":
      if (d.name === "jalr" || d.name.startsWith("l")) return `${d.name} ${rd}, ${d.imm}(${rs1})`;
      return `${d.name} ${rd}, ${rs1}, ${d.imm}`;
    case "shift": return `${d.name} ${rd}, ${rs1}, ${d.imm}`;
    case "S": return `${d.name} ${rs2}, ${d.imm}(${rs1})`;
    case "B": return `${d.name} ${rs1}, ${rs2}, ${hex(address + d.imm)}`;
    case "U": return `${d.name} ${rd}, ${hex(d.imm >>> 12)}`;
    case "J": return `${d.name} ${rd}, ${hex(address + d.imm)}`;
    case "fence": return fenceText(word);
    case "none": return d.name;
    default: throw new Error(`no text for format ${d.format}`);
  }
}

function fenceText(word) {
  const mode = word >>> 28, before = word >>> 24 & 15, after = word >>> 20 & 15;
  const RW = 3, TSO = 8;
  if (mode === TSO && before === RW && after === RW) return "fence.tso";
  const set = bits => [..."iorw"].filter((_, i) => bits & 8 >> i).join("") || "0";
  return `fence ${set(before)}, ${set(after)}`;
}

// Where the bits of the immediate go.
const PLACE_IMMEDIATE = {
  R: () => 0,
  I: v => v << 20,
  shift: v => v << 20,
  S: v => (v >> 5 & 0x7F) << 25 | (v & 0x1F) << 7,
  B: v => (v >> 12 & 1) << 31 | (v >> 5 & 0x3F) << 25 | (v >> 1 & 0xF) << 8 | (v >> 11 & 1) << 7,
  U: v => v,
  J: v => (v >> 20 & 1) << 31 | (v >> 1 & 0x3FF) << 21 | (v >> 11 & 1) << 20 | v & 0xFF000,
  fence: () => 0,
  none: () => 0,
};

/** The word for an instruction, for example encode("addi", { rd: 2, rs1: 2,
 *  imm: -16 }). Operands mean the same as in the result of decode: for lui and
 *  auipc imm is the whole 32 bit value, for jumps and branches the distance in
 *  bytes. Throws if an operand does not fit or does not belong there. */
export function encode(name, operands = {}) {
  const row = INSTRUCTIONS.find(r => r.name === name);
  if (!row) throw new Error(`there is no instruction ${name}`);
  const { rd = 0, rs1 = 0, rs2 = 0, imm = 0 } = operands;
  const word = (row.bits | PLACE_IMMEDIATE[row.format](imm) | rd << 7 | rs1 << 15 | rs2 << 20) >>> 0;
  const back = decode(word);
  for (const field of Object.keys(operands)) {
    if (back?.name !== name || back[field] !== operands[field]) throw new RangeError(`${name}: ${field} = ${operands[field]} is not possible`);
  }
  return word;
}
