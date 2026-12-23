// Repeatable random numbers and random programs for the tests.

import { encode } from "../../emu/disasm.mjs";

/** A small generator with 32 bits of state. It only has to spread well enough
 *  for the tests to reach everything, and they count what they reached. */
export class Random {
  constructor(seed) {
    this.state = seed >>> 0;
  }
  word() {
    this.state = (this.state + 0x6D2B79F5) >>> 0;
    let t = this.state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return (t ^ (t >>> 14)) >>> 0;
  }
  /** A whole number from 0 to n - 1. */
  below(n) {
    return Math.floor((this.word() / 2 ** 32) * n);
  }
  between(low, high) {
    return low + this.below(high - low + 1);
  }
  chance(p) {
    return this.word() < p * 2 ** 32;
  }
  pick(list) {
    return list[this.below(list.length)];
  }
  /** A 32 bit number that is often one of those where arithmetic goes wrong. */
  value() {
    const near = this.pick([0, 0, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0x7FFF, 0x8000, 0xFFFF, 0x7F, 0x80, 0xFF]);
    return this.chance(0.5) ? this.word() : (near + this.between(-2, 2)) >>> 0;
  }
  /** A signed 12 bit immediate, often an extreme one. */
  immediate() {
    return this.chance(0.7) ? this.between(-2048, 2047) : this.pick([-2048, -2047, -1, 0, 1, 2, 3, 4, 31, 32, 2046, 2047]);
  }
  words(count) {
    return Array.from({ length: count }, () => this.value());
  }
  shuffled(list) {
    const out = [...list];
    for (let i = out.length - 1; i > 0; i--) {
      const j = this.below(i + 1);
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }
}

export const REGISTER_OPS = ["add", "sub", "sll", "slt", "sltu", "xor", "srl", "sra", "or", "and"];
export const IMMEDIATE_OPS = ["addi", "slti", "sltiu", "xori", "ori", "andi"];
export const SHIFT_OPS = ["slli", "srli", "srai"];
export const BRANCHES = ["beq", "bne", "blt", "bge", "bltu", "bgeu"];
export const LOADS = { lb: 1, lbu: 1, lh: 2, lhu: 2, lw: 4 };
export const STORES = { sb: 1, sh: 2, sw: 4 };

const RAM = 0x20000, RAM_BYTES = 6144, TABLE = 0x10000, TABLE_BYTES = 2048;
const ROM_WORDS = 4096;

/** A random program that makes no fault and ends with ecall. It uses every
 *  RV32E instruction except ebreak, all of x0 to x15, all access sizes, and
 *  branches and jumps over short and long distances in both directions.
 *
 *  The program is a chain of segments, laid out in random order. Within a
 *  segment two registers hold valid addresses, so loads and stores hit memory,
 *  and jumps lead forward to the start of a later item, so it ends. */
export function terminatingProgram(random) {
  const code = [];                                // words, or functions of the address table, filled in at the end
  const labels = [];
  const emit = (name, operands) => code.push(encode(name, operands));
  const newLabel = () => labels.push(-1) - 1;
  const place = label => { labels[label] = 4 * code.length; };
  /** An instruction whose immediate is the distance to a label plus `extra`. */
  const emitTo = (name, operands, label, from = 4 * code.length, extra = 0) => {
    code.push(() => encode(name, { ...operands, imm: labels[label] - from + extra }));
  };
  const loadConstant = (rd, value) => {
    const low = value << 20 >> 20, high = value - low | 0;
    if (high !== 0) emit("lui", { rd, imm: high });
    emit("addi", { rd, rs1: high === 0 ? 0 : rd, imm: low });
  };

  const [sum, ...others] = random.shuffled([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]);
  const segmentCount = random.between(3, 14);
  const segmentLabels = Array.from({ length: segmentCount + 1 }, newLabel);   // the last one is the end
  const itemCount = random.between(10, 90);

  function segment(next) {
    const [ramBase, tableBase, counter, ...free] = random.shuffled(others);
    const any = () => random.below(16);
    const target = () => random.chance(0.05) ? 0 : random.pick(free);          // a register to write
    const ramOffset = 4 * random.below(RAM_BYTES / 4), tableOffset = 4 * random.below(TABLE_BYTES / 4);
    loadConstant(ramBase, RAM + ramOffset);
    loadConstant(tableBase, TABLE + tableOffset);
    /** An immediate that leads from a base register to a valid, aligned address.
     *  Often a near one, so that loads find what stores have written. */
    const reach = (offset, bytes, size) => {
      const far = random.chance(0.6) ? 8 : 2048;
      const low = Math.max(-far, -offset), high = Math.min(far - 1, bytes - size - offset);
      return size * random.between(Math.ceil(low / size), Math.floor(high / size));
    };

    const loops = random.chance(0.4) ? random.between(2, 5) : 0;
    const loopStart = newLabel();
    if (loops > 0) emit("addi", { rd: counter, rs1: 0, imm: loops });
    place(loopStart);

    // A jump may only lead to the start of an item or to the end of the body.
    const starts = Array.from({ length: itemCount + 1 }, newLabel);
    const ahead = i => starts[Math.min(itemCount, i + random.between(1, random.chance(0.1) ? itemCount : 6))];

    const items = [
      [22, () => emit(random.pick(REGISTER_OPS), { rd: target(), rs1: any(), rs2: any() })],
      [16, () => emit(random.pick(IMMEDIATE_OPS), { rd: target(), rs1: any(), imm: random.immediate() })],
      [8, () => emit(random.pick(SHIFT_OPS), { rd: target(), rs1: any(), imm: random.below(32) })],
      [3, () => emit("lui", { rd: target(), imm: random.value() & 0xFFFFF000 })],
      [3, () => emit("auipc", { rd: target(), imm: random.value() & 0xFFFFF000 })],
      [6, () => loadConstant(random.pick(free), random.value())],
      [3, () => {                                 // a comparison with a constant next to the number
        const r = random.pick(free), value = random.between(-2047, 2046);
        emit("addi", { rd: r, rs1: 0, imm: value });
        emit(random.pick(["slti", "sltiu"]), { rd: target(), rs1: r, imm: value + random.between(-1, 1) });
      }],
      [14, () => {
        const name = random.pick(Object.keys(LOADS));
        emit(name, { rd: target(), rs1: ramBase, imm: reach(ramOffset, RAM_BYTES, LOADS[name]) });
      }],
      [6, () => {
        const name = random.pick(Object.keys(LOADS));
        emit(name, { rd: target(), rs1: tableBase, imm: reach(tableOffset, TABLE_BYTES, LOADS[name]) });
      }],
      [14, () => {
        const name = random.pick(Object.keys(STORES));
        emit(name, { rs1: ramBase, rs2: any(), imm: reach(ramOffset, RAM_BYTES, STORES[name]) });
      }],
      [5, () => {                                 // an address computed from data
        const pointer = random.pick(free), size = random.pick([1, 2, 4]);
        emit("andi", { rd: pointer, rs1: any(), imm: 0x7FF & -size });
        const step = random.pick([0, 0x800, 0x1000]);
        if (random.chance(0.5)) {
          const base = random.pick(free.filter(r => r !== pointer));
          loadConstant(base, RAM + step);
          emit("add", { rd: pointer, rs1: pointer, rs2: base });
          const loads = Object.keys(LOADS).filter(n => LOADS[n] === size), stores = Object.keys(STORES).filter(n => STORES[n] === size);
          if (random.chance(0.5)) emit(random.pick(loads), { rd: target(), rs1: pointer, imm: 0 });
          else emit(random.pick(stores), { rs1: pointer, rs2: any(), imm: 0 });
        } else {
          emit("lui", { rd: random.pick(free.filter(r => r !== pointer)), imm: random.value() & 0xFFFFF000 });
          emit("lui", { rd: pointer, imm: RAM });
          emit(size === 4 ? "sw" : size === 2 ? "sh" : "sb", { rs1: pointer, rs2: any(), imm: 2047 & -size });
        }
      }],
      [16, i => {
        const rs1 = any(), rs2 = random.chance(0.15) ? rs1 : any();
        emitTo(random.pick(BRANCHES), { rs1, rs2 }, ahead(i));
      }],
      [4, i => emitTo("jal", { rd: target() }, ahead(i))],
      [4, i => {                                  // jalr drops the lowest bit of the address
        const pointer = random.pick(free), here = 4 * code.length;
        emit("auipc", { rd: pointer, imm: 0 });
        emitTo("jalr", { rd: target(), rs1: pointer }, ahead(i), here, random.below(2));
      }],
      [2, () => {                                 // a small function in front of its call
        const link = random.pick(free), over = newLabel(), start = newLabel();
        emitTo("jal", { rd: 0 }, over);
        place(start);
        emit("addi", { rd: sum, rs1: sum, imm: random.immediate() });
        emit("jalr", { rd: 0, rs1: link, imm: 0 });
        place(over);
        emitTo("jal", { rd: link }, start);
      }],
      [1, () => code.push((0x0000000F | random.word() & 0xFFFF8F80) >>> 0)],    // fence with arbitrary fields
      [12, () => emit(random.pick(["add", "xor", "sub"]), { rd: sum, rs1: sum, rs2: any() })],
    ];
    const total = items.reduce((s, [weight]) => s + weight, 0);
    for (let i = 0; i < itemCount; i++) {
      place(starts[i]);
      let w = random.below(total);
      items.find(([weight]) => (w -= weight) < 0)[1](i);
    }
    place(starts[itemCount]);
    if (loops > 0) {
      emit("addi", { rd: counter, rs1: counter, imm: -1 });
      const [name, operands] = random.pick([["bne", { rs1: counter, rs2: 0 }], ["blt", { rs1: 0, rs2: counter }], ["bltu", { rs1: 0, rs2: counter }]]);
      emitTo(name, operands, loopStart);
    }
    emitTo("jal", { rd: random.chance(0.5) ? 0 : random.pick(free) }, next);
  }

  emitTo("jal", { rd: 0 }, segmentLabels[0]);
  for (const s of random.shuffled(segmentLabels.keys())) {
    place(segmentLabels[s]);
    if (s === segmentCount) emit("ecall");
    else segment(segmentLabels[s + 1]);
  }
  if (code.length > ROM_WORDS) throw new Error(`random program of ${code.length} words`);
  return {
    rom: code.map(w => (typeof w === "function" ? w() : w)),
    tables: random.words(TABLE_BYTES / 4),
  };
}

// Addresses at and around every border in the memory map.
const BORDERS = [0, 0x4000, 0x10000, 0x10800, 0x20000, 0x21200, 0x21800, 0x40000, 0x40004, 0x40008, 0x4000C, 0x40010, 0x80000000];

/** A random program for comparing whole machines, in which anything can happen:
 *  sleep, reads of KEYS and TIME, writes to TONE, endless loops, and now and
 *  then a fault of any kind. Its length is `length` words. */
export function wildProgram(random, length) {
  const rom = [];
  const emit = (name, operands) => rom.push(encode(name, operands));
  // Three registers keep useful addresses, the others are for everything else.
  const [ram, table, io, ...free] = random.shuffled([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]);
  const any = () => random.below(16);
  emit("lui", { rd: ram, imm: RAM });
  emit("lui", { rd: table, imm: TABLE });
  emit("lui", { rd: io, imm: 0x40000 });
  const start = rom.length;
  /** An aligned offset within 2 KB. Mostly in one stretch of 32 bytes, so that
   *  loads find what stores have written. */
  const busy = 4 * random.below(504);
  const offset = size => (random.chance(0.8) ? busy + size * random.below(32 / size) : size * random.below(2048 / size));
  /** Distance to a random instruction after the first three. */
  const somewhere = () => 4 * (random.between(start, length - 1) - rom.length);

  const items = [
    [20, () => emit(random.pick(REGISTER_OPS), { rd: random.pick(free), rs1: any(), rs2: any() })],
    [20, () => emit(random.pick(IMMEDIATE_OPS), { rd: random.pick(free), rs1: any(), imm: random.immediate() })],
    [8, () => emit(random.pick(SHIFT_OPS), { rd: random.pick(free), rs1: any(), imm: random.below(32) })],
    [3, () => {                                   // a comparison with a constant next to the number
      const r = random.pick(free), value = random.between(-2047, 2046);
      emit("addi", { rd: r, rs1: 0, imm: value });
      emit(random.pick(["slti", "sltiu"]), { rd: random.pick(free), rs1: r, imm: value + random.between(-1, 1) });
    }],
    [4, () => emit(random.pick(["lui", "auipc"]), { rd: random.pick(free), imm: random.value() & 0xFFFFF000 })],
    [10, () => {
      const name = random.pick(Object.keys(LOADS));
      emit(name, { rd: random.chance(0.1) ? 0 : random.pick(free), rs1: random.pick([ram, ram, table]), imm: offset(LOADS[name]) });
    }],
    [8, () => {
      const name = random.pick(Object.keys(STORES));
      emit(name, { rs1: ram, rs2: any(), imm: offset(STORES[name]) });
    }],
    [4, () => emit("lw", { rd: random.pick([0, ...free]), rs1: io, imm: random.pick([0, 4, 8]) })],
    [3, () => emit("sw", { rs1: io, rs2: any(), imm: 8 })],
    [3, () => {                                   // a short tone, so that the speaker moves
      const r = random.pick(free);
      emit("addi", { rd: r, rs1: 0, imm: random.below(random.pick([2, 5, 40, 2000])) });
      emit("sw", { rs1: io, rs2: r, imm: 8 });
    }],
    [10, () => emit(random.pick(BRANCHES), { rs1: any(), rs2: any(), imm: Math.max(-4096, Math.min(4092, somewhere())) })],
    [2, () => emit("jal", { rd: random.pick([0, ...free]), imm: somewhere() })],
    [1, () => emit("wfi")],
    [1, () => {                                   // a jump through a register to a place nearby
      const r = random.pick(free);
      emit("auipc", { rd: r, imm: 0 });
      emit("jalr", { rd: random.pick([0, r, ...free]), rs1: r, imm: 4 * random.between(2, 10) + random.below(2) });
    }],
    [0.5, () => rom.push((0x0000000F | random.word() & 0xFFFF8F80) >>> 0)],
    // From here on mostly faults.
    [0.1, () => rom.push(random.word())],
    [0.2, () => emit(random.pick(["ecall", "ebreak"]))],
    [0.4, () => {
      const r = random.pick(free), address = random.pick(BORDERS) + random.between(-5, 5), low = random.between(-2048, 2047);
      emit("lui", { rd: r, imm: address - low + 0x800 & 0xFFFFF000 });
      const rest = address - (address - low + 0x800 & 0xFFFFF000) | 0;
      const name = random.pick([...Object.keys(LOADS), ...Object.keys(STORES), "jalr"]);
      const operands = name in STORES ? { rs2: any() } : { rd: random.pick([0, r]) };
      if (rest >= -2048 && rest <= 2047) emit(name, { rs1: r, imm: rest, ...operands });
    }],
    [1.2, () => {                                 // half of these distances are not a multiple of four
      const rs1 = any(), rs2 = random.chance(0.3) ? rs1 : any();
      emit(random.pick(BRANCHES), { rs1, rs2, imm: 2 * random.between(-2048, 2047) });
    }],
    [0.1, () => emit("jal", { rd: any(), imm: 2 * random.between(-0x80000, 0x7FFFF) })],
    [0.2, () => emit(random.pick([...Object.keys(LOADS), "jalr"]), { rd: any(), rs1: any(), imm: random.immediate() })],
    [0.1, () => emit(random.pick(Object.keys(STORES)), { rs1: any(), rs2: any(), imm: random.immediate() })],
  ];
  const total = items.reduce((s, [weight]) => s + weight, 0);
  while (rom.length < length) {
    let w = random.word() / 2 ** 32 * total;
    items.find(([weight]) => (w -= weight) < 0)[1]();
  }
  return { rom: rom.slice(0, length), tables: random.words(TABLE_BYTES / 4) };
}
