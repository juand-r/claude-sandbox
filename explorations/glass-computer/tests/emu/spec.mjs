// Decodes instructions straight from the table in the RISC-V specification.
// Slow, but with no encoding written by hand: everything comes from
// rv32i-listing.txt. Used to check the decoder of the emulator, and by the
// reference model.

import { readFileSync } from "node:fs";

const REGISTER_FIELDS = ["rd", "rs1", "rs2"];
const FIELD_WIDTH = { rd: 5, rs1: 5, rs2: 5, shamt: 5, fm: 4, pred: 4, succ: 4 };

/** Bit numbers named by a field such as "imm[12|10:5]", highest first. */
function immediateBits(field) {
  const bits = [];
  for (const part of field.slice("imm[".length, -1).split("|")) {
    const [high, low = high] = part.split(":").map(Number);
    for (let b = high; b >= low; b--) bits.push(b);
  }
  return bits;
}

/** One line of the listing: the fixed bits, and where each field lies. */
function parseLine(line) {
  // Cells are separated by |, and each is preceded by its asciidoc format, such
  // as "2+^". A | inside a cell is written \|.
  const cells = line.replaceAll("\\|", "\0").split("|").slice(1)
    .map(cell => cell.replace(/\s+(\d+\+)?[\^<]$/, "").trim().replaceAll("\0", "|"));
  const name = cells.pop().toLowerCase();
  const row = { name, bits: 0, mask: 0, registers: {}, shamt: null, immediate: [] };
  let at = 32;                                    // the fields above this bit are done
  for (const cell of cells) {
    if (/^[01]+$/.test(cell)) {
      at -= cell.length;
      row.bits += parseInt(cell, 2) * 2 ** at;
      row.mask += (2 ** cell.length - 1) * 2 ** at;
    } else if (cell.startsWith("imm[")) {
      for (const b of immediateBits(cell)) row.immediate.push({ from: --at, to: b });
    } else if (cell in FIELD_WIDTH) {
      at -= FIELD_WIDTH[cell];
      if (REGISTER_FIELDS.includes(cell)) row.registers[cell] = at;
      if (cell === "shamt") row.shamt = at;
    } else {
      throw new Error(`listing, ${name}: unknown field "${cell}"`);
    }
  }
  if (at !== 0) throw new Error(`listing, ${name}: the fields end at bit ${at}`);
  return row;
}

const rows = readFileSync(new URL("rv32i-listing.txt", import.meta.url), "utf8")
  .split("\n").filter(line => line.includes("|")).map(parseLine);

/** The instructions of the listing. fence.tso and pause are left out: they are
 *  particular settings of fence. */
export const SPEC = rows.filter(row => row.name !== "fence.tso" && row.name !== "pause");

// "The unused fields in the FENCE instructions, rs1 and rd, are reserved [...]
// base implementations shall ignore these fields" (chapter RV32I).
SPEC.find(row => row.name === "fence").registers = {};

const bit = (word, n) => Math.floor(word / 2 ** n) % 2;

/** Which instruction a word is, with its register numbers and immediate, or null
 *  if it is none of RV32E. */
export function decodeBySpec(word) {
  const row = SPEC.find(r => ((word ^ r.bits) & r.mask) === 0);
  if (!row) return null;
  const d = { name: row.name, rd: -1, rs1: -1, rs2: -1, imm: 0 };
  for (const [field, at] of Object.entries(row.registers)) {
    d[field] = Math.floor(word / 2 ** at) % 32;
    if (d[field] >= 16) return null;              // RV32E: only x0 to x15 exist
  }
  if (row.shamt !== null) d.imm = Math.floor(word / 2 ** row.shamt) % 32;
  // "Immediates are always sign-extended", and the sign is the highest bit.
  let highest = -1;
  for (const { from, to } of row.immediate) {
    highest = Math.max(highest, to);
    d.imm += bit(word, from) * 2 ** to;
  }
  if (highest >= 0 && d.imm >= 2 ** highest) d.imm -= 2 ** (highest + 1);
  return d;
}
