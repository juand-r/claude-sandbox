// The Glass computer, written down as plainly as possible: docs/ARCHITECTURE.md,
// section 2, line by line, one clock cycle at a time, no short cuts. The
// emulator in emu/ must always agree with this.
//
// To make the same mistake twice less likely, nothing is shared with emu/. The
// instructions are decoded with the table of the specification, all numbers are
// kept unsigned, and the arithmetic uses ordinary division and remainder.

import { decodeBySpec } from "./spec.mjs";

const WORD = 2 ** 32;
const wrap = v => ((v % WORD) + WORD) % WORD;               // the low 32 bits, as an unsigned number
const signed = v => (v >= WORD / 2 ? v - WORD : v);

const decoded = new Map();                                  // decoding is slow, so each word is done once
function decode(word) {
  if (!decoded.has(word)) decoded.set(word, decodeBySpec(word));
  return decoded.get(word);
}

export class Reference {
  constructor({ rom, tables }) {
    this.rom = Array.from({ length: 4096 }, (_, i) => rom[i] ?? 0);
    this.tables = Array.from({ length: 512 }, (_, i) => tables[i] ?? 0);
    this.regs = new Array(16).fill(0);
    this.ram = new Uint8Array(6144);
    this.reset = false;
    this.keyPads = 0;
    this.powerUp();
  }

  powerUp() {
    let x = 0x9E3779B9n;
    const next = () => {
      x ^= (x << 13n) % 0x100000000n;
      x ^= x >> 17n;
      x ^= (x << 5n) % 0x100000000n;
      return Number(x);
    };
    for (let i = 0; i < 1536; i++) {
      const v = next();
      for (let b = 0; b < 4; b++) this.ram[4 * i + b] = Math.floor(v / 256 ** b) % 256;
    }
    for (let r = 1; r < 16; r++) this.regs[r] = next();
    this.clear();
    this.reset = false;
    this.keyPads = 0;
  }

  clear() {
    this.pc = this.time = this.toneP = this.toneC = this.spk = this.k1 = this.k2 = this.halted = this.fault = 0;
  }

  /** One clock cycle. */
  cycle() {
    const { pc, time, regs } = this;
    const instruction = decode(this.rom[Math.floor(pc / 4) % 4096]);
    const tick = time % 16384 === 16383;
    const isWfi = instruction?.name === "wfi";
    const stall = isWfi && !tick;

    // What the instruction would do, if nothing is wrong with it.
    let bad = instruction === null || pc >= 0x4000;
    let nextPc = wrap(pc + 4);
    let result = null;                                      // value for rd
    let store = null;                                       // { address, size, value }
    if (instruction !== null) {
      const { name, rd, rs1, rs2, imm } = instruction;
      const a = rs1 >= 0 ? regs[rs1] : 0, b = rs2 >= 0 ? regs[rs2] : 0;
      const target = wrap(pc + imm);
      const second = rs2 >= 0 ? b : wrap(imm);              // second operand of an arithmetic instruction
      const distance = second % 32;
      const address = wrap(a + imm);
      const branch = condition => {
        if (!condition) return;
        nextPc = target;
        if (target % 4 !== 0) bad = true;
      };
      const load = (size, isSigned) => {
        const v = this.read(address, size);
        if (v === null) bad = true;
        else result = isSigned && v >= 256 ** size / 2 ? wrap(v - 256 ** size) : v;
      };
      switch (name) {
        case "lui": result = wrap(imm); break;
        case "auipc": result = target; break;
        case "jal":
          result = nextPc;
          nextPc = target;
          if (nextPc % 4 !== 0) bad = true;
          break;
        case "jalr":
          result = nextPc;
          nextPc = address - address % 2;
          if (nextPc % 4 !== 0) bad = true;
          break;
        case "beq": branch(a === b); break;
        case "bne": branch(a !== b); break;
        case "blt": branch(signed(a) < signed(b)); break;
        case "bge": branch(signed(a) >= signed(b)); break;
        case "bltu": branch(a < b); break;
        case "bgeu": branch(a >= b); break;
        case "lb": load(1, true); break;
        case "lh": load(2, true); break;
        case "lw": load(4, true); break;
        case "lbu": load(1, false); break;
        case "lhu": load(2, false); break;
        case "sb": store = { address, size: 1, value: b % 256 }; break;
        case "sh": store = { address, size: 2, value: b % 65536 }; break;
        case "sw": store = { address, size: 4, value: b }; break;
        case "addi": case "add": result = wrap(a + second); break;
        case "sub": result = wrap(a - second); break;
        case "slti": case "slt": result = signed(a) < signed(second) ? 1 : 0; break;
        case "sltiu": case "sltu": result = a < second ? 1 : 0; break;
        case "xori": case "xor": result = bitwise(a, second, (p, q) => p !== q); break;
        case "ori": case "or": result = bitwise(a, second, (p, q) => p || q); break;
        case "andi": case "and": result = bitwise(a, second, (p, q) => p && q); break;
        case "slli": case "sll": result = wrap(a * 2 ** distance); break;
        case "srli": case "srl": result = Math.floor(a / 2 ** distance); break;
        case "srai": case "sra": result = wrap(Math.floor(signed(a) / 2 ** distance)); break;
        case "fence": case "ecall": case "ebreak": case "wfi": break;
        default: throw new Error(`the reference model does not know ${name}`);
      }
      if (store !== null && !this.canStore(store)) bad = true;
    }

    const stop = bad || instruction.name === "ecall" || instruction.name === "ebreak";
    const go = !this.reset && !this.halted && !stall && !stop;

    // What happened, for the statistics of the tests.
    if (this.reset) this.event = "reset";
    else if (this.halted) this.event = "halted";
    else if (bad) this.event = `fault: ${pc >= 0x4000 ? "fetch" : instruction === null ? "illegal" : instruction.name}`;
    else this.event = stall ? "asleep" : instruction.name;

    // Second half of the cycle, clock low.
    if (go && store !== null && store.address < 0x40000) {
      for (let i = 0; i < store.size; i++) this.ram[store.address - 0x20000 + i] = Math.floor(store.value / 256 ** i) % 256;
    }

    // The rising clock edge that ends the cycle.
    if (this.reset) {
      this.clear();
      return;
    }
    const oldToneP = this.toneP;
    this.time = (time + 1) % WORD;
    this.k2 = this.k1;
    this.k1 = this.keyPads;
    if (this.toneC === 0) {
      this.toneC = oldToneP;
      this.spk = this.spk === 0 && oldToneP !== 0 ? 1 : 0;
    } else {
      this.toneC -= 1;
    }
    if (go && store !== null && store.address === 0x40008) this.toneP = store.value % 65536;
    if (go) {
      this.pc = nextPc;
      if (result !== null && instruction.rd !== 0) regs[instruction.rd] = result;
    }
    if (stop) this.halted = 1;
    if (bad) this.fault = 1;
  }

  /** The value a load would give, or null if the load is a fault. */
  read(address, size) {
    if (address % size !== 0) return null;
    if (address >= 0x10000 && address <= 0x107FF) {
      const word = this.tables[Math.floor((address - 0x10000) / 4)];
      return Math.floor(word / 256 ** (address % 4)) % 256 ** size;
    }
    if (address >= 0x20000 && address <= 0x217FF) {
      let v = 0;
      for (let i = 0; i < size; i++) v += this.ram[address - 0x20000 + i] * 256 ** i;
      return v;
    }
    if (size !== 4) return null;
    if (address === 0x40000) return this.k2;
    if (address === 0x40004) return this.time;
    if (address === 0x40008) return this.toneP;
    return null;
  }

  canStore({ address, size }) {
    if (address % size !== 0) return false;
    return (address >= 0x20000 && address <= 0x217FF) || (address === 0x40008 && size === 4);
  }
}

function bitwise(a, b, rule) {
  let v = 0;
  for (let i = 0; i < 32; i++) {
    const p = Math.floor(a / 2 ** i) % 2 === 1, q = Math.floor(b / 2 ** i) % 2 === 1;
    if (rule(p, q)) v += 2 ** i;
  }
  return v;
}

/** Throws unless the emulator is in the same state as the reference model. */
export function assertSame(machine, reference, where) {
  const differences = [];
  for (const field of ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"]) {
    if (machine[field] !== reference[field]) differences.push(`${field}: emulator ${machine[field]}, reference ${reference[field]}`);
  }
  for (let r = 0; r < 16; r++) {
    if (machine.regs[r] >>> 0 !== reference.regs[r]) {
      differences.push(`x${r}: emulator ${(machine.regs[r] >>> 0).toString(16)}, reference ${reference.regs[r].toString(16)}`);
    }
  }
  for (let i = 0; i < 6144; i++) {
    if (machine.ram8[i] !== reference.ram[i]) {
      differences.push(`RAM byte ${i.toString(16)}: emulator ${machine.ram8[i].toString(16)}, reference ${reference.ram[i].toString(16)}`);
      break;                                                // the first one is enough
    }
  }
  if (differences.length > 0) throw new Error(`${where}\n  ${differences.join("\n  ")}`);
}
