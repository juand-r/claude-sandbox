// Engine E: the Glass computer, one instruction at a time.
//
// docs/ARCHITECTURE.md, section 2, says what the machine does in each clock
// cycle, and this file gives exactly that result. It does not walk through
// every cycle: the time asleep, and the parts that run on their own (time, tone
// generator, key synchronisers), are computed in one step. tests/emu/ compares
// it with a plain model that does walk through every cycle.
//
// Runs in node and in the browser. See README.md for the interface.

import { crc32 } from "./crc.mjs";

export const ROM_WORDS = 4096;
export const TABLE_BASE = 0x10000, TABLE_WORDS = 512, TABLE_BYTES = 4 * TABLE_WORDS;
export const RAM_BASE = 0x20000, RAM_WORDS = 1536, RAM_BYTES = 4 * RAM_WORDS;
export const SCREEN_BYTES = 4608;              // the first part of the RAM
export const KEYS = 0x40000, TIME = 0x40004, TONE = 0x40008;
export const TICK_CYCLES = 16384;              // a tick comes in the last cycle of every such stretch of time
const TICK_MASK = TICK_CYCLES - 1;
const KEY_COUNT = 6;
const POWER_UP_SEED = 0x9E3779B9;

// ----------------------------------------------------------- the instructions

// Which bits identify an instruction.
const OPCODE = 0x0000007F, FUNCT3 = 0x0000707F, FUNCT7 = 0xFE00707F, ALL = 0xFFFFFFFF;

/** Every instruction of the machine. A word w is this instruction when
 *  (w & mask) equals bits and every register number it uses is below 16.
 *  From the RISC-V unprivileged specification, version 20250508, chapter
 *  "RV32/64G Instruction Set Listings"; wfi from the privileged one.
 *  The numbers are the case labels in Machine.execute. */
export const INSTRUCTIONS = [
  [0, "lui", "U", 0x00000037, OPCODE],
  [1, "auipc", "U", 0x00000017, OPCODE],
  [2, "jal", "J", 0x0000006F, OPCODE],
  [3, "jalr", "I", 0x00000067, FUNCT3],
  [4, "beq", "B", 0x00000063, FUNCT3],
  [5, "bne", "B", 0x00001063, FUNCT3],
  [6, "blt", "B", 0x00004063, FUNCT3],
  [7, "bge", "B", 0x00005063, FUNCT3],
  [8, "bltu", "B", 0x00006063, FUNCT3],
  [9, "bgeu", "B", 0x00007063, FUNCT3],
  [10, "lb", "I", 0x00000003, FUNCT3],
  [11, "lh", "I", 0x00001003, FUNCT3],
  [12, "lw", "I", 0x00002003, FUNCT3],
  [13, "lbu", "I", 0x00004003, FUNCT3],
  [14, "lhu", "I", 0x00005003, FUNCT3],
  [15, "sb", "S", 0x00000023, FUNCT3],
  [16, "sh", "S", 0x00001023, FUNCT3],
  [17, "sw", "S", 0x00002023, FUNCT3],
  [18, "addi", "I", 0x00000013, FUNCT3],
  [19, "slti", "I", 0x00002013, FUNCT3],
  [20, "sltiu", "I", 0x00003013, FUNCT3],
  [21, "xori", "I", 0x00004013, FUNCT3],
  [22, "ori", "I", 0x00006013, FUNCT3],
  [23, "andi", "I", 0x00007013, FUNCT3],
  [24, "slli", "shift", 0x00001013, FUNCT7],
  [25, "srli", "shift", 0x00005013, FUNCT7],
  [26, "srai", "shift", 0x40005013, FUNCT7],
  [27, "add", "R", 0x00000033, FUNCT7],
  [28, "sub", "R", 0x40000033, FUNCT7],
  [29, "sll", "R", 0x00001033, FUNCT7],
  [30, "slt", "R", 0x00002033, FUNCT7],
  [31, "sltu", "R", 0x00003033, FUNCT7],
  [32, "xor", "R", 0x00004033, FUNCT7],
  [33, "srl", "R", 0x00005033, FUNCT7],
  [34, "sra", "R", 0x40005033, FUNCT7],
  [35, "or", "R", 0x00006033, FUNCT7],
  [36, "and", "R", 0x00007033, FUNCT7],
  [37, "fence", "fence", 0x0000000F, FUNCT3],
  [38, "ecall", "none", 0x00000073, ALL],
  [39, "ebreak", "none", 0x00100073, ALL],
  [40, "wfi", "none", 0x10500073, ALL],
].map(([op, name, format, bits, mask], row) => {
  if (op !== row) throw new Error(`instruction table: ${name} has number ${op} but stands in row ${row}`);
  return { op, name, format, bits, mask };
});
const SB = 15, WFI = 40, ILLEGAL = 41;           // the first store; the last row; no row at all
const SIZES = { lb: 1, lbu: 1, sb: 1, lh: 2, lhu: 2, sh: 2, lw: 4, sw: 4 };       // bytes moved by loads and stores
const ACCESS_SIZE = INSTRUCTIONS.map(({ name }) => SIZES[name] ?? 0);

// The register fields that each format uses, and its immediate.
const FORMATS = {
  R: { rd: true, rs1: true, rs2: true, imm: () => 0 },
  I: { rd: true, rs1: true, rs2: false, imm: w => w >> 20 },
  shift: { rd: true, rs1: true, rs2: false, imm: w => w >>> 20 & 31 },
  S: { rd: false, rs1: true, rs2: true, imm: w => w >> 25 << 5 | w >>> 7 & 31 },
  B: {
    rd: false, rs1: true, rs2: true,
    imm: w => w >> 31 << 12 | (w >>> 7 & 1) << 11 | (w >>> 25 & 63) << 5 | (w >>> 8 & 15) << 1,
  },
  U: { rd: true, rs1: false, rs2: false, imm: w => w & 0xFFFFF000 },
  J: {
    rd: true, rs1: false, rs2: false,
    imm: w => w >> 31 << 20 | w & 0xFF000 | (w >>> 20 & 1) << 11 | (w >>> 21 & 0x3FF) << 1,
  },
  fence: { rd: false, rs1: false, rs2: false, imm: () => 0 },      // the specification says to ignore its fields
  none: { rd: false, rs1: false, rs2: false, imm: () => 0 },
};

/** Decodes an instruction word: its row of INSTRUCTIONS with rd, rs1, rs2 (-1
 *  where the format has no such field) and imm. null for an illegal word. */
export function decode(word) {
  const row = INSTRUCTIONS.find(({ bits, mask }) => ((word ^ bits) & mask) === 0);
  if (!row) return null;
  const format = FORMATS[row.format];
  const rd = format.rd ? word >>> 7 & 31 : -1;
  const rs1 = format.rs1 ? word >>> 15 & 31 : -1;
  const rs2 = format.rs2 ? word >>> 20 & 31 : -1;
  if (rd > 15 || rs1 > 15 || rs2 > 15) return null;
  return { ...row, rd, rs1, rs2, imm: format.imm(word) };
}

// ------------------------------------------------------------------ the trace

// What stands in from1, from2 and fromByte instead of an instruction number.
export const BEFORE = -1;      // written before this trace began
export const NONE = -2;        // nothing wrote it: x0, TONE after a reset, a field that is not used
export const FROM_TABLE = -3;  // constant data in table memory
export const FROM_KEYS = -4;   // the KEYS register
export const FROM_TIME = -5;   // the TIME register

/** A record of executed instructions, filled in by Machine.runTraced. Entry i of
 *  every array belongs to instruction number i since the trace began. */
export class Trace {
  constructor(capacity) {
    this.capacity = capacity;
    this.cycle = new Float64Array(capacity);       // the cycle in which it was executed, as in Machine.cycle
    this.pc = new Uint16Array(capacity);           // its address
    this.result = new Int32Array(capacity);        // the value written to rd, 0 when it writes no register
    this.address = new Uint32Array(capacity);      // memory address of a load or store, 0 for other instructions
    this.value = new Int32Array(capacity);         // loaded value after sign extension, or the stored bits; else 0
    this.from1 = new Int32Array(capacity);         // number of the instruction that last wrote its register rs1
    this.from2 = new Int32Array(capacity);         // the same for rs2
    this.fromByte = new Int32Array(4 * capacity);  // [4 * i + b]: the same for byte b of what it loaded
    // Which instruction, so far, wrote each register, RAM byte and TONE (lastTone) last.
    this.lastReg = new Int32Array(16);
    this.lastByte = new Int32Array(RAM_BYTES);
    this.clear();
  }

  /** Begins a new trace. */
  clear() {
    this.count = 0;                                // entries in use
    this.nextCycle = 0;                            // where runTraced stopped, valid when count > 0
    this.lastReg.fill(BEFORE);
    this.lastReg[0] = NONE;
    this.lastByte.fill(BEFORE);
    this.lastTone = BEFORE;
  }
}

// ---------------------------------------------------------------- the machine

// Writes to x0 go to an extra slot behind the 16 registers.
const X0_WRITES = 16;

// execute() handles at most this many cycles in one go, so that its counter stays a small integer.
const MAX_STRETCH = 2 ** 30;

// Instead of the next address, for an instruction that does not complete. A
// jump to an address with bit 1 set is a fault as well.
const FAULT = 1, STOP = 3;

export class Machine {
  constructor({ rom, tables }) {
    if (new Uint8Array(new Uint32Array([1]).buffer)[0] !== 1) throw new Error("the emulator needs a little-endian host");

    const registers = new ArrayBuffer(4 * (X0_WRITES + 1));
    this.regs = new Int32Array(registers, 0, 16);
    this.slots = new Int32Array(registers);        // the registers and the extra slot

    const memory = new ArrayBuffer(RAM_BYTES);
    this.ram = new Uint32Array(memory);
    this.ram16 = new Uint16Array(memory);
    this.ram8 = new Uint8Array(memory);
    this.ramS32 = new Int32Array(memory);          // the same memory again, as signed numbers
    this.ramS16 = new Int16Array(memory);
    this.ramS8 = new Int8Array(memory);

    this.rom = new Uint32Array(ROM_WORDS);
    this.tables = new Uint32Array(TABLE_WORDS);
    this.tables16 = new Uint16Array(this.tables.buffer);
    this.tables8 = new Uint8Array(this.tables.buffer);

    // The decoded program. rd is X0_WRITES where nothing is written.
    this.op = new Uint8Array(ROM_WORDS);
    this.rd = new Uint8Array(ROM_WORDS);
    this.rs1 = new Uint8Array(ROM_WORDS);
    this.rs2 = new Uint8Array(ROM_WORDS);
    this.imm = new Int32Array(ROM_WORDS);

    this.load({ rom, tables });
    this.powerUp();
  }

  /** Puts a program and its tables into the two read-only memories. Words that
   *  are not given become zero; a zero word is an illegal instruction. The state
   *  of the machine does not change. */
  load({ rom, tables }) {
    fill(this.rom, rom, "program");
    fill(this.tables, tables, "table memory");
    this.op.fill(ILLEGAL);
    for (let k = 0; k < rom.length; k++) {
      const d = decode(this.rom[k]);
      if (d === null) continue;
      this.op[k] = d.op;
      this.rd[k] = d.rd > 0 ? d.rd : X0_WRITES;
      this.rs1[k] = Math.max(d.rs1, 0);
      this.rs2[k] = Math.max(d.rs2, 0);
      this.imm[k] = d.imm;
    }
  }

  /** Switches the power on: the fixed random pattern of section 7.5 in RAM and
   *  registers, zero in all other state, reset off, no key pressed. */
  powerUp() {
    let v = POWER_UP_SEED;
    const next = () => {                           // xorshift32
      v ^= v << 13;
      v ^= v >>> 17;
      v ^= v << 5;
      return v;
    };
    for (let i = 0; i < RAM_WORDS; i++) this.ram[i] = next();
    this.regs[0] = 0;
    for (let r = 1; r < 16; r++) this.regs[r] = next();
    this.clearState();
    this.reset = 0;                                // the reset pad
    this.keys = 0;                                 // the key pads
    this.cycle = 0;                                // number of the next cycle, counted from power-up
  }

  /** What reset does: registers and RAM keep their contents. */
  clearState() {
    this.pc = 0;
    this.time = 0;
    this.toneP = this.toneC = 0;
    this.spk = 0;
    this.k1 = this.k2 = 0;
    this.halted = this.fault = 0;
  }

  setReset(on) {
    this.reset = on ? 1 : 0;
  }

  /** Sets the key pads: bit 0 left, 1 right, 2 down, 3 turn, 4 drop, 5 start. */
  setKeys(bits) {
    if (!Number.isInteger(bits) || bits < 0 || bits >= 2 ** KEY_COUNT) throw new RangeError(`key pads: ${bits} is not a ${KEY_COUNT} bit number`);
    this.keys = bits;
  }

  /** Runs n clock cycles and returns how many it ran. It stops early only when
   *  the machine halts, after the cycle that halts it. */
  run(n) {
    if (!Number.isInteger(n) || n < 0) throw new RangeError(`cannot run ${n} cycles`);
    if (this.reset) {
      if (n > 0) this.clearState();
      this.cycle += n;
      return n;
    }
    let done = 0;
    while (done < n && !this.halted) done += this.execute(Math.min(n - done, MAX_STRETCH));
    return done;
  }

  /** Runs exactly one clock cycle. Unlike run, also when the machine has halted:
   *  time, tone and key synchronisers go on then. The machine still stands on the
   *  instruction that stopped it, so halted and fault stay as they are. */
  step() {
    if (this.halted && !this.reset) {
      this.advance(1);
      this.advanceTone(1);
    } else {
      this.run(1);
    }
  }

  /** Time and key synchronisers, k cycles on. k is at least 1. */
  advance(k) {
    this.time = this.time + k >>> 0;               // the low 32 bits
    this.cycle += k;
    this.k2 = k === 1 ? this.k1 : this.keys;
    this.k1 = this.keys;
  }

  /** Tone generator, k cycles on, with the present toneP. */
  advanceTone(k) {
    if (k <= this.toneC) {
      this.toneC -= k;
      return;
    }
    // The first cycle that finds the counter at zero reloads it and flips the
    // speaker, and after that every (toneP + 1)th cycle does.
    const halfPeriod = this.toneP + 1;
    const later = k - this.toneC - 1;
    const flips = 1 + Math.floor(later / halfPeriod);
    this.toneC = this.toneP - later % halfPeriod;
    this.spk = this.toneP === 0 ? 0 : (this.spk + flips) % 2;
  }

  /** Runs up to n cycles of a machine that is neither halted nor in reset, and
   *  returns how many. Case labels are literal numbers because then the switch
   *  becomes a jump table; with named constants it is three times slower. */
  execute(n) {
    const { op, rd, rs1, rs2, imm, ram8, ram16, ramS8, ramS16, ramS32, slots: x } = this;
    const start = this.time;
    let pc = this.pc | 0;
    let i = 0;                                     // cycles done
    let toneDone = 0;                              // how many of them the tone generator has done
    let next = 0;                                  // address of the next instruction, FAULT or STOP

    while (i < n) {
      const k = pc >>> 2;
      next = pc + 4 | 0;
      switch (k < ROM_WORDS ? op[k] : ILLEGAL) {
        case 0: x[rd[k]] = imm[k]; break;                                                  // lui
        case 1: x[rd[k]] = pc + imm[k]; break;                                             // auipc

        case 2:                                                                            // jal
          next = pc + imm[k] | 0;
          if ((next & 3) === 0) x[rd[k]] = pc + 4;
          break;
        case 3:                                                                            // jalr
          next = x[rs1[k]] + imm[k] & ~1;
          if ((next & 3) === 0) x[rd[k]] = pc + 4;
          break;

        case 4: if (x[rs1[k]] === x[rs2[k]]) next = pc + imm[k] | 0; break;                // beq
        case 5: if (x[rs1[k]] !== x[rs2[k]]) next = pc + imm[k] | 0; break;                // bne
        case 6: if (x[rs1[k]] < x[rs2[k]]) next = pc + imm[k] | 0; break;                  // blt
        case 7: if (x[rs1[k]] >= x[rs2[k]]) next = pc + imm[k] | 0; break;                 // bge
        case 8: if (x[rs1[k]] >>> 0 < x[rs2[k]] >>> 0) next = pc + imm[k] | 0; break;      // bltu
        case 9: if (x[rs1[k]] >>> 0 >= x[rs2[k]] >>> 0) next = pc + imm[k] | 0; break;     // bgeu

        case 10: {                                                                         // lb
          const a = x[rs1[k]] + imm[k] | 0, offset = a - RAM_BASE >>> 0;
          if (offset < RAM_BYTES) { x[rd[k]] = ramS8[offset]; break; }
          const v = this.loadElsewhere(a, 1, i);
          if (v === undefined) next = FAULT; else x[rd[k]] = v << 24 >> 24;
          break;
        }
        case 11: {                                                                         // lh
          const a = x[rs1[k]] + imm[k] | 0, offset = a - RAM_BASE >>> 0;
          if (offset < RAM_BYTES && (a & 1) === 0) { x[rd[k]] = ramS16[offset >>> 1]; break; }
          const v = this.loadElsewhere(a, 2, i);
          if (v === undefined) next = FAULT; else x[rd[k]] = v << 16 >> 16;
          break;
        }
        case 12: {                                                                         // lw
          const a = x[rs1[k]] + imm[k] | 0, offset = a - RAM_BASE >>> 0;
          if (offset < RAM_BYTES && (a & 3) === 0) { x[rd[k]] = ramS32[offset >>> 2]; break; }
          const v = this.loadElsewhere(a, 4, i);
          if (v === undefined) next = FAULT; else x[rd[k]] = v;
          break;
        }
        case 13: {                                                                         // lbu
          const a = x[rs1[k]] + imm[k] | 0, offset = a - RAM_BASE >>> 0;
          if (offset < RAM_BYTES) { x[rd[k]] = ram8[offset]; break; }
          const v = this.loadElsewhere(a, 1, i);
          if (v === undefined) next = FAULT; else x[rd[k]] = v;
          break;
        }
        case 14: {                                                                         // lhu
          const a = x[rs1[k]] + imm[k] | 0, offset = a - RAM_BASE >>> 0;
          if (offset < RAM_BYTES && (a & 1) === 0) { x[rd[k]] = ram16[offset >>> 1]; break; }
          const v = this.loadElsewhere(a, 2, i);
          if (v === undefined) next = FAULT; else x[rd[k]] = v;
          break;
        }

        case 15: {                                                                         // sb
          const offset = x[rs1[k]] + imm[k] - RAM_BASE >>> 0;
          if (offset < RAM_BYTES) ram8[offset] = x[rs2[k]]; else next = FAULT;
          break;
        }
        case 16: {                                                                         // sh
          const offset = x[rs1[k]] + imm[k] - RAM_BASE >>> 0;
          if (offset < RAM_BYTES && (offset & 1) === 0) ram16[offset >>> 1] = x[rs2[k]]; else next = FAULT;
          break;
        }
        case 17: {                                                                         // sw
          const a = x[rs1[k]] + imm[k] | 0, offset = a - RAM_BASE >>> 0;
          if (offset < RAM_BYTES && (a & 3) === 0) {
            ramS32[offset >>> 2] = x[rs2[k]];
          } else if (a === TONE) {
            this.advanceTone(i + 1 - toneDone);    // this cycle still counts with the old value
            toneDone = i + 1;
            this.toneP = x[rs2[k]] & 0xFFFF;
          } else {
            next = FAULT;
          }
          break;
        }

        // Int32Array keeps the low 32 bits of a sum, and a JavaScript shift
        // uses the low five bits of the distance, both as RISC-V wants it.
        case 18: x[rd[k]] = x[rs1[k]] + imm[k]; break;                                     // addi
        case 19: x[rd[k]] = x[rs1[k]] < imm[k] ? 1 : 0; break;                             // slti
        case 20: x[rd[k]] = x[rs1[k]] >>> 0 < imm[k] >>> 0 ? 1 : 0; break;                 // sltiu
        case 21: x[rd[k]] = x[rs1[k]] ^ imm[k]; break;                                     // xori
        case 22: x[rd[k]] = x[rs1[k]] | imm[k]; break;                                     // ori
        case 23: x[rd[k]] = x[rs1[k]] & imm[k]; break;                                     // andi
        case 24: x[rd[k]] = x[rs1[k]] << imm[k]; break;                                    // slli
        case 25: x[rd[k]] = x[rs1[k]] >>> imm[k]; break;                                   // srli
        case 26: x[rd[k]] = x[rs1[k]] >> imm[k]; break;                                    // srai

        case 27: x[rd[k]] = x[rs1[k]] + x[rs2[k]]; break;                                  // add
        case 28: x[rd[k]] = x[rs1[k]] - x[rs2[k]]; break;                                  // sub
        case 29: x[rd[k]] = x[rs1[k]] << x[rs2[k]]; break;                                 // sll
        case 30: x[rd[k]] = x[rs1[k]] < x[rs2[k]] ? 1 : 0; break;                          // slt
        case 31: x[rd[k]] = x[rs1[k]] >>> 0 < x[rs2[k]] >>> 0 ? 1 : 0; break;              // sltu
        case 32: x[rd[k]] = x[rs1[k]] ^ x[rs2[k]]; break;                                  // xor
        case 33: x[rd[k]] = x[rs1[k]] >>> x[rs2[k]]; break;                                // srl
        case 34: x[rd[k]] = x[rs1[k]] >> x[rs2[k]]; break;                                 // sra
        case 35: x[rd[k]] = x[rs1[k]] | x[rs2[k]]; break;                                  // or
        case 36: x[rd[k]] = x[rs1[k]] & x[rs2[k]]; break;                                  // and

        case 37: break;                                                                    // fence
        case 38: case 39: next = STOP; break;                                              // ecall, ebreak
        case 40: {                                                                         // wfi
          const asleep = TICK_MASK - (start + i & TICK_MASK);     // cycles until the one with the tick
          if (asleep < n - i) {
            i += asleep;
          } else {
            i = n - 1;                             // still asleep in the last cycle of this run
            next = pc;
          }
          break;
        }
        default: next = FAULT;                     // illegal instruction, or no program memory at pc
      }
      i++;
      if (next & 3) break;
      pc = next;
    }

    if (next & 3) {
      this.halted = 1;
      this.fault = next === STOP ? 0 : 1;
    }
    this.pc = pc >>> 0;
    this.advance(i);
    this.advanceTone(i - toneDone);
    return i;
  }

  /** A load that is not from RAM, i cycles after this.time. Returns the bytes
   *  without sign extension, or undefined when the load is a fault. */
  loadElsewhere(address, size, i) {
    if (address & size - 1) return undefined;
    const offset = address - TABLE_BASE >>> 0;
    if (offset < TABLE_BYTES) {
      return size === 1 ? this.tables8[offset] : size === 2 ? this.tables16[offset >>> 1] : this.tables[offset >>> 2];
    }
    if (size !== 4) return undefined;
    if (address === KEYS) return i === 0 ? this.k2 : i === 1 ? this.k1 : this.keys;
    if (address === TIME) return this.time + i;
    if (address === TONE) return this.toneP;
    return undefined;
  }

  /** Like run, and also writes down every executed instruction in a Trace. It
   *  stops early when the machine halts or the trace is full. Cycles asleep or
   *  in reset leave no entry, nor does the instruction that stops the machine.
   *  Call it again with the same trace to continue it; that is only right if
   *  nothing else has changed the machine in between. */
  runTraced(n, trace) {
    if (!Number.isInteger(n) || n < 0) throw new RangeError(`cannot run ${n} cycles`);
    if (trace.count > 0 && trace.nextCycle !== this.cycle) throw new Error("the machine has moved since this trace stopped; clear() the trace first");
    let done = 0;
    while (done < n && trace.count < trace.capacity && (this.reset || !this.halted)) {
      const k = this.pc >>> 2;
      const op = k < ROM_WORDS ? this.op[k] : ILLEGAL;
      const asleep = op === WFI ? TICK_MASK - this.time % TICK_CYCLES : 0;
      if (this.reset) {
        trace.lastTone = NONE;
        done += this.run(n - done);
      } else if (asleep > 0) {
        done += this.run(Math.min(asleep, n - done));
      } else {
        this.executeTraced(trace, k, op);
        done++;
      }
    }
    trace.nextCycle = this.cycle;
    return done;
  }

  /** Runs the instruction in program word k and makes the trace entry for it. */
  executeTraced(trace, k, op) {
    const x = this.slots, rs1 = this.rs1[k], rs2 = this.rs2[k], rd = this.rd[k];
    const { count: i, fromByte, lastReg, lastByte } = trace;
    const size = ACCESS_SIZE[op];
    const address = size ? x[rs1] + this.imm[k] >>> 0 : 0;
    const stored = x[rs2];
    trace.cycle[i] = this.cycle;
    trace.pc[i] = this.pc;

    this.execute(1);
    if (this.halted) return;

    trace.count = i + 1;
    trace.from1[i] = lastReg[rs1];
    trace.from2[i] = lastReg[rs2];
    trace.address[i] = address;
    trace.value[i] = 0;
    fromByte[4 * i] = fromByte[4 * i + 1] = fromByte[4 * i + 2] = fromByte[4 * i + 3] = NONE;
    if (size) {
      const offset = address - RAM_BASE >>> 0;
      if (op >= SB) {
        trace.value[i] = stored & 2 ** (8 * size) - 1;
        if (address === TONE) trace.lastTone = i;
        else for (let b = 0; b < size; b++) lastByte[offset + b] = i;
      } else {
        trace.value[i] = x[rd];
        const elsewhere = address === KEYS ? FROM_KEYS : address === TIME ? FROM_TIME : address === TONE ? trace.lastTone : FROM_TABLE;
        for (let b = 0; b < size; b++) fromByte[4 * i + b] = offset < RAM_BYTES ? lastByte[offset + b] : elsewhere;
      }
    }
    if (rd === X0_WRITES) {
      trace.result[i] = 0;
    } else {
      trace.result[i] = x[rd];
      lastReg[rd] = i;
    }
  }

  /** A copy of everything that decides what the machine does next, inputs
   *  included, except the program and its tables. */
  snapshot() {
    const { pc, time, toneP, toneC, spk, k1, k2, halted, fault, reset, keys, cycle } = this;
    return { pc, time, toneP, toneC, spk, k1, k2, halted, fault, reset, keys, cycle, regs: this.regs.slice(), ram: this.ram.slice() };
  }

  restore({ regs, ram, ...rest }) {
    Object.assign(this, rest);
    this.regs.set(regs);
    this.ram.set(ram);
  }

  /** CRC-32 of the state as little-endian words: pc, time, toneP, toneC, spk,
   *  k1, k2, halted, fault, then x0 to x15, then the RAM. In engine G these are
   *  g_state, g_regs and g_ram, one after the other. */
  stateHash() {
    const { pc, time, toneP, toneC, spk, k1, k2, halted, fault } = this;
    const state = new Uint32Array([pc, time, toneP, toneC, spk, k1, k2, halted, fault]);
    return crc32(this.ram, crc32(this.regs, crc32(state)));
  }
}

/** Copies words into a memory and clears the rest of it. */
function fill(memory, words, what) {
  if (words.length > memory.length) throw new RangeError(`${what}: ${words.length} words do not fit into ${memory.length}`);
  for (let i = 0; i < words.length; i++) {
    if (!Number.isInteger(words[i]) || words[i] < 0 || words[i] > 0xFFFFFFFF) {
      throw new RangeError(`${what}: word ${i} is ${words[i]}, not an unsigned 32 bit number`);
    }
    memory[i] = words[i];
  }
  memory.fill(0, words.length);
}
