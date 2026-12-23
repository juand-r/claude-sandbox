// What the compiler knows about the Glass computer: the memory map, the
// registers, and how an instruction becomes a word and a line of text.
//
// Memory map: docs/ARCHITECTURE.md, section 2. Encodings: The RISC-V Instruction
// Set Manual, Volume I, chapter "RV32/64G Instruction Set Listings" (wfi: Volume
// II). tests/lang/ compares words and texts with the GNU assembler.

// ------------------------------------------------------------- memory

export const PROGRAM_WORDS = 4096;
export const TABLES = 0x10000, TABLE_BYTES = 2048;
export const SCREEN = 0x20000, SCREEN_HALVES = 2304;
export const VARIABLES = SCREEN + 2 * SCREEN_HALVES;      // the RAM behind the screen
export const RAM_END = 0x21800;
export const VARIABLE_BYTES = RAM_END - VARIABLES;        // shared with the stack
export const KEYS = 0x40000, TIME = 0x40004, TONE = 0x40008;

// ---------------------------------------------------------- registers

export const REGISTER_NAMES = ["zero", "ra", "sp", "gp", "tp", "t0", "t1", "t2", "s0", "s1", "a0", "a1", "a2", "a3", "a4", "a5"];
export const ZERO = 0, RA = 1, SP = 2, GP = 3, TP = 4, T0 = 5, T1 = 6, T2 = 7, S0 = 8, S1 = 9;
export const A0 = 10, A1 = 11, A2 = 12, A3 = 13, A4 = 14, A5 = 15;

// Fixed jobs, set up once in _start: gp points at the variables and tp at the
// screen, so that every variable and every screen element is one short offset
// away. The other registers hold local variables and intermediate results.

// ------------------------------------------------------- instructions
//
// An instruction is { op, rd, rs1, rs2, imm }. For branches and jal, imm is the
// distance in bytes; for lui it is the upper 20 bits as a number from 0 to 0xFFFFF.

const REGISTER_OPS = {       // funct7, funct3
  add: [0x00, 0], sub: [0x20, 0], sll: [0x00, 1], slt: [0x00, 2], sltu: [0x00, 3],
  xor: [0x00, 4], srl: [0x00, 5], sra: [0x20, 5], or: [0x00, 6], and: [0x00, 7],
};
const IMMEDIATE_OPS = { addi: 0, slti: 2, sltiu: 3, xori: 4, ori: 6, andi: 7 };
const SHIFT_OPS = { slli: [0x00, 1], srli: [0x00, 5], srai: [0x20, 5] };
const LOADS = { lb: 0, lh: 1, lw: 2, lbu: 4, lhu: 5 };
const STORES = { sb: 0, sh: 1, sw: 2 };
const BRANCHES = { beq: 0, bne: 1, blt: 4, bge: 5, bltu: 6, bgeu: 7 };
const WHOLE_WORDS = { ecall: 0x00000073, ebreak: 0x00100073, wfi: 0x10500073 };

export const isLoad = op => op in LOADS;
export const isStore = op => op in STORES;
export const isBranch = op => op in BRANCHES;

/** Does v fit into the 12 bit immediate of an instruction? */
export const fits12 = v => v >= -2048 && v <= 2047;

/** Can a branch at the start of this distance (in bytes) reach its end? */
export const branchReaches = distance => distance >= -4096 && distance <= 4094;

/** The instructions that put a constant into register rd: one or two. */
export function loadConstant(rd, value) {
  if (fits12(value)) return [{ op: "addi", rd, rs1: ZERO, imm: value }];
  const low = value << 20 >> 20;                 // addi adds a signed number,
  const high = (value - low) >>> 12;             // so the upper part may have to be one more
  const lui = { op: "lui", rd, imm: high };
  return low === 0 ? [lui] : [lui, { op: "addi", rd, rs1: rd, imm: low }];
}

function field(value, low, high, what) {
  if (!Number.isInteger(value) || value < low || value > high) throw new Error(`cannot encode ${what} ${value}`);
  return value;
}
const register = r => field(r, 0, 15, "register");

/** The 32 bit word of an instruction. */
export function encode(ins) {
  const { op, imm } = ins;
  const rd = () => register(ins.rd) << 7, rs1 = () => register(ins.rs1) << 15, rs2 = () => register(ins.rs2) << 20;
  const small = () => field(imm, -2048, 2047, `immediate of ${op}`);
  let word;
  if (op in REGISTER_OPS) {
    const [funct7, funct3] = REGISTER_OPS[op];
    word = 0x33 | rd() | funct3 << 12 | rs1() | rs2() | funct7 << 25;
  } else if (op in IMMEDIATE_OPS) {
    word = 0x13 | rd() | IMMEDIATE_OPS[op] << 12 | rs1() | small() << 20;
  } else if (op in SHIFT_OPS) {
    const [funct7, funct3] = SHIFT_OPS[op];
    word = 0x13 | rd() | funct3 << 12 | rs1() | field(imm, 0, 31, "shift distance") << 20 | funct7 << 25;
  } else if (op in LOADS) {
    word = 0x03 | rd() | LOADS[op] << 12 | rs1() | small() << 20;
  } else if (op in STORES) {
    word = 0x23 | (small() & 31) << 7 | STORES[op] << 12 | rs1() | rs2() | imm >> 5 << 25;
  } else if (op in BRANCHES) {
    if (!branchReaches(imm) || imm & 1) throw new Error(`cannot encode branch distance ${imm}`);
    word = 0x63 | (imm >> 11 & 1) << 7 | (imm >> 1 & 15) << 8 | BRANCHES[op] << 12 | rs1() | rs2()
      | (imm >> 5 & 63) << 25 | (imm >> 12 & 1) << 31;
  } else if (op === "lui") {
    word = 0x37 | rd() | field(imm, 0, 0xFFFFF, "upper immediate") << 12;
  } else if (op === "jal") {
    if (field(imm, -(2 ** 20), 2 ** 20 - 2, "jump distance") & 1) throw new Error(`cannot encode jump distance ${imm}`);
    word = 0x6F | rd() | imm & 0xFF000 | (imm >> 11 & 1) << 20 | (imm >> 1 & 0x3FF) << 21 | (imm >> 20 & 1) << 31;
  } else if (op === "jalr") {
    word = 0x67 | rd() | rs1() | small() << 20;
  } else if (op in WHOLE_WORDS) {
    word = WHOLE_WORDS[op];
  } else {
    throw new Error(`there is no instruction ${op}`);
  }
  return word >>> 0;
}

const hex = v => "0x" + v.toString(16);

/** The instruction as text, in the short forms people know (li, mv, ret, ...).
 *  destination: where a branch or jump leads, an address or the name of a function. */
export function text(ins, destination) {
  const { op, imm } = ins;
  const rd = REGISTER_NAMES[ins.rd], rs1 = REGISTER_NAMES[ins.rs1], rs2 = REGISTER_NAMES[ins.rs2];
  const to = typeof destination === "number" ? hex(destination) : destination;
  if (op in REGISTER_OPS) {
    if (op === "sub" && ins.rs1 === ZERO) return `neg ${rd}, ${rs2}`;
    if (op === "sltu" && ins.rs1 === ZERO) return `snez ${rd}, ${rs2}`;
    if (op === "slt" && ins.rs1 === ZERO) return `sgtz ${rd}, ${rs2}`;
    return `${op} ${rd}, ${rs1}, ${rs2}`;
  }
  if (op in IMMEDIATE_OPS || op in SHIFT_OPS) {
    if (op === "addi" && ins.rs1 === ZERO) return `li ${rd}, ${imm}`;
    if (op === "addi" && imm === 0) return `mv ${rd}, ${rs1}`;
    if (op === "xori" && imm === -1) return `not ${rd}, ${rs1}`;
    if (op === "sltiu" && imm === 1) return `seqz ${rd}, ${rs1}`;
    return `${op} ${rd}, ${rs1}, ${imm}`;
  }
  if (op in LOADS) return `${op} ${rd}, ${imm}(${rs1})`;
  if (op in STORES) return `${op} ${rs2}, ${imm}(${rs1})`;
  if (op in BRANCHES) {
    if (ins.rs2 === ZERO && op in ZERO_RIGHT) return `${ZERO_RIGHT[op]} ${rs1}, ${to}`;
    if (ins.rs1 === ZERO && op in ZERO_LEFT) return `${ZERO_LEFT[op]} ${rs2}, ${to}`;
    return `${op} ${rs1}, ${rs2}, ${to}`;
  }
  if (op === "lui") return `lui ${rd}, ${hex(imm)}`;
  if (op === "jal") return ins.rd === ZERO ? `j ${to}` : ins.rd === RA ? `jal ${to}` : `jal ${rd}, ${to}`;
  if (op === "jalr") {
    if (ins.rd !== ZERO || imm !== 0) throw new Error("the compiler uses jalr only to return");
    return ins.rs1 === RA ? "ret" : `jr ${rs1}`;
  }
  if (op in WHOLE_WORDS) return op;
  throw new Error(`there is no instruction ${op}`);
}
const ZERO_RIGHT = { beq: "beqz", bne: "bnez", blt: "bltz", bge: "bgez" };
const ZERO_LEFT = { blt: "bgtz", bge: "blez" };
