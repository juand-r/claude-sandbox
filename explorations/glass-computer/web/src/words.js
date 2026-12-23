// Everything the page says in plain words: values, instructions, units, wires, gates.
import { duration as span } from "../../why/words.mjs";
import { TICK } from "./engine.js";
import { RAM_BASE, SCREEN_BYTES } from "./places.js";

export const REGISTER = "zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5".split(" ");
export const KEY_NAMES = ["left", "right", "down", "turn", "drop", "start"];

const MINUS = "\u2212";
export const signed = (v) => v | 0;
/** A 32-bit word as a signed decimal number with a real minus sign. */
export const number = (v) => { const s = v | 0; return s < 0 ? MINUS + String(-s) : String(s); };
const inBrackets = (v) => ((v | 0) < 0 ? `(${number(v)})` : number(v));
export const hex = (v, digits = 5) => "0x" + (v >>> 0).toString(16).toUpperCase().padStart(digits, "0");
export const count = (n) => Math.round(n).toLocaleString("en-US");
/** Numbers with at most `digits` significant digits, without exponent. */
export const round = (v, digits = 2) => {
  const p = Math.max(0, digits - 1 - Math.floor(Math.log10(Math.abs(v))));
  return p > 0 ? String(Number(v.toFixed(p))) : count(Number(v.toPrecision(digits)));
};

/** What a length on the chip is, in words: "2 mm", "40 µm", "300 nm". */
export function length(um) {
  if (um >= 1000) return `${round(um / 1000)} mm`;
  if (um >= 1) return `${round(um)} \u00b5m`;
  return `${round(um * 1000)} nm`;
}
export function duration(seconds) {
  for (const [limit, unit, name] of [[1, 1, "second"], [1e-3, 1e-3, "millisecond"], [1e-6, 1e-6, "microsecond"], [0, 1e-9, "nanosecond"]])
    if (seconds >= limit * 0.995) { const v = round(seconds / unit); return `${v} ${name}${v === "1" ? "" : "s"}`; }
}

/** How long ago, as the answers say it: "just now", "4.1 seconds ago". */
export const ago = (cycles) => (cycles < TICK ? "just now" : `${span(cycles)} ago`);
export const capital = (s) => s[0].toUpperCase() + s.slice(1);

/** Who has the keys of the game, and what one can do about it. touch: there are buttons on the screen. */
export const PLAYING = {
  autopilot: (touch) => `The autopilot is playing. ${takeOver(touch)}`,
  you: (touch) => (touch ? "You are playing." : "You are playing. Arrows move and turn, space drops, Enter starts and pauses."),
  again: (touch) => `The autopilot plays on. ${takeOver(touch)}`,
  asking: () => "Arrow keys choose a pixel, Enter asks. Escape leads back to the game.",
  standing: (touch) => `Press ${touch ? "a button" : "an arrow key"} to play on${touch ? "" : " from here"}.`,
};
const takeOver = (touch) => `Press ${touch ? "a button" : "an arrow key"} to take over.`;

/** Splits an RV32E instruction word into its parts. */
export function decode(ir) {
  const op = ir & 0x7F, rd = (ir >>> 7) & 31, f3 = (ir >>> 12) & 7, rs1 = (ir >>> 15) & 31, rs2 = (ir >>> 20) & 31, f7 = ir >>> 25;
  const immI = ir >> 20, immS = ((ir >> 25) << 5) | rd, immU = ir & 0xFFFFF000;
  const immB = ((ir >> 31) << 12) | ((ir << 4) & 0x800) | ((ir >>> 20) & 0x7E0) | ((ir >>> 7) & 0x1E);
  const immJ = ((ir >> 31) << 20) | (ir & 0xFF000) | ((ir >>> 9) & 0x800) | ((ir >>> 20) & 0x7FE);
  const kind = { 0x37: "lui", 0x17: "auipc", 0x6F: "jal", 0x67: "jalr", 0x63: "branch", 0x03: "load", 0x23: "store", 0x13: "opimm", 0x33: "op", 0x0F: "fence", 0x73: "system" }[op] ?? "illegal";
  const imm = { lui: immU, auipc: immU, jal: immJ, jalr: immI, branch: immB, load: immI, store: immS, opimm: immI }[kind] ?? 0;
  return { kind, rd, rs1, rs2, f3, f7, imm, sleep: ir >>> 0 === 0x10500073, alt: !!(ir & 0x40000000) };
}

const LOAD_SIZE = { 0: "a byte", 1: "a halfword", 2: "a word", 4: "a byte", 5: "a halfword" };
const BRANCH = { 0: "are equal", 1: "differ", 4: "first is smaller", 5: "first is not smaller", 6: "first is smaller", 7: "first is not smaller" };

/** One sentence about what an instruction does. */
export function explainInstruction(ir, index = 0) {
  const d = decode(ir), r = (n) => REGISTER[n] ?? `x${n}`, a = r(d.rs1), b = r(d.rs2), to = r(d.rd), at = d.imm ? `address ${a} ${d.imm < 0 ? MINUS : "+"} ${Math.abs(d.imm)}` : `the address in ${a}`;
  switch (d.kind) {
    case "opimm": {
      if (d.f3 === 0 && d.rs1 === 0) return `Puts the number ${number(d.imm)} into ${to}.`;
      if (d.f3 === 0 && d.imm === 0) return `Copies ${a} into ${to}.`;
      const n = number(d.imm), s = d.rs2;
      return [`Adds ${n} to ${a} and puts the sum into ${to}.`, `Shifts ${a} left by ${s} places into ${to}.`, `${to} becomes 1 if ${a} is less than ${n}, else 0.`, `${to} becomes 1 if ${a} is less than ${n} (without sign), else 0.`,
        `Combines ${a} and ${n} with exclusive or into ${to}.`, `Shifts ${a} right by ${s} places into ${to}.`, `Combines ${a} and ${n} with or into ${to}.`, `Keeps only the bits of ${a} that are also in ${n}, in ${to}.`][d.f3];
    }
    case "op":
      return [d.alt ? `Subtracts ${b} from ${a}, result in ${to}.` : `Adds ${a} and ${b}, sum in ${to}.`, `Shifts ${a} left by ${b} places into ${to}.`, `${to} becomes 1 if ${a} is less than ${b}, else 0.`, `${to} becomes 1 if ${a} is less than ${b} (without sign), else 0.`,
        `Exclusive or of ${a} and ${b} into ${to}.`, `Shifts ${a} right by ${b} places into ${to}.`, `Or of ${a} and ${b} into ${to}.`, `And of ${a} and ${b} into ${to}.`][d.f3];
    case "load": return `Reads ${LOAD_SIZE[d.f3] ?? "data"} from memory at ${at} into ${to}.`;
    case "store": return `Writes ${LOAD_SIZE[d.f3] ?? "data"} from ${b} to memory at ${at}.`;
    case "branch": return `Jumps to instruction ${index + d.imm / 4} if ${a} and ${b} ${d.f3 < 2 ? BRANCH[d.f3] : `compare so: ${BRANCH[d.f3]}`}.`;
    case "jal": return d.rd ? `Calls the function at instruction ${index + d.imm / 4} and remembers where to come back.` : `Goes to instruction ${index + d.imm / 4}.`;
    case "jalr": return d.rd === 0 && d.rs1 === 1 ? "Goes back to where this function was called." : `Goes to ${at}.`;
    case "lui": return `Puts ${hex(d.imm, 8)} into ${to}.`;
    case "auipc": return `Puts the address ${number(d.imm)} further on into ${to}.`;
    case "system": return d.sleep ? "Sleeps until the next tick of the clock." : "Stops the machine.";
    case "fence": return "Does nothing on this machine.";
    default: return "Not an instruction of this machine.";
  }
}

export class Words {
  constructor(machine, places) { Object.assign(this, { machine, places, chip: places.chip }); }

  /** What lies at a data address, in the program's own names. */
  address(a) {
    a >>>= 0;
    if (a >= RAM_BASE && a < RAM_BASE + SCREEN_BYTES) return `screen, line ${(a - RAM_BASE) >> 5}`;
    const v = this.places.variableAt(a);
    if (v) return v.global.count > 1 ? `${v.global.name}[${v.index}]` : v.global.name;
    if (a >>> 16 === 1) {
      const t = this.places.program.debug.tables.find((k) => a >= k.addr && a < k.addr + k.elem * k.count);
      return t ? `${t.name}[${Math.floor((a - t.addr) / t.elem)}]` : `table ${hex(a)}`;
    }
    if (a >>> 16 === 4) return ["the keys", "the clock", "the tone"][(a >> 2) & 3] ?? hex(a);
    return a >= RAM_BASE && a < RAM_BASE + 6144 ? `stack ${hex(a)}` : hex(a);
  }

  /** Live value of a unit in plain words, or "" when it has nothing to say. */
  unit(id) {
    const m = this.machine, w = (n) => m.word(n), d = decode(w("ir")), pc = w("pc") >>> 2;
    const reg = (n) => REGISTER[n] ?? `x${n}`;
    if (m.asleep && !["timer", "tone", "keys"].includes(id)) return id === "decode" ? "asleep until the next tick" : "";
    switch (id) {
      case "pc": return `instruction ${pc}`;
      case "pcinc": return `instruction ${pc + 1}`;
      case "target": return d.kind === "branch" || d.kind === "jal" ? `${pc} ${d.imm < 0 ? MINUS : "+"} ${Math.abs(d.imm) / 4} = ${w("target") >>> 2}` : "not needed now";
      case "imm": return ["op", "system", "illegal", "fence"].includes(d.kind) ? "no number in this one" : number(w("imm"));
      case "regs": return d.kind === "lui" || d.kind === "jal" || d.kind === "auipc" ? `writes ${reg(d.rd)}` : [d.rs1, ["op", "branch", "store"].includes(d.kind) && d.rs2].filter(Boolean).map((n, i) => `${reg(n)} = ${number(w(n === d.rs1 && !i ? "rs1" : "rs2"))}`).join(", ") || "none is read";
      case "opsel": return number(w("opb"));
      case "adder": {
        const subtract = (d.kind === "op" && (d.alt && d.f3 === 0 || d.f3 === 2 || d.f3 === 3)) || d.kind === "branch" || (d.kind === "opimm" && (d.f3 === 2 || d.f3 === 3));
        return `${number(w("rs1"))} ${subtract ? MINUS : "+"} ${inBrackets(w("opb"))} = ${number(w("sum"))}`;
      }
      case "compare": return d.kind === "branch" ? (w("taken") & 1 ? "yes: jump" : "no: go on") : d.kind === "jal" || d.kind === "jalr" ? "jump" : "not asked";
      case "logic": return d.f3 >= 4 && d.f3 !== 5 && (d.kind === "op" || d.kind === "opimm") ? `${number(w("rs1"))} ${{ 4: "xor", 6: "or", 7: "and" }[d.f3]} ${number(w("opb"))} = ${number(w("result"))}` : "not needed now";
      case "shifter": return (d.f3 & 3) === 1 && (d.kind === "op" || d.kind === "opimm") ? `${number(w("rs1"))} ${d.f3 === 1 ? "left" : "right"} by ${w("opb") & 31} = ${number(w("result"))}` : "not needed now";
      case "result": return w("regwrite") & 1 && d.rd ? `${reg(d.rd)} becomes ${number(w("result"))}` : "nothing to keep";
      case "loadalign": return d.kind === "load" ? number(w("loaded")) : "nothing to load";
      case "storealign": return d.kind === "store" ? number(w("storedata")) : "nothing to store";
      case "decode": return this.places.program.asm[pc] ?? hex(w("ir"), 8);
      case "memctl": return d.kind === "load" ? `reads ${this.address(w("sum"))}` : d.kind === "store" ? `writes ${this.address(w("sum"))}` : "no memory needed";
      case "timer": return `cycle ${count(w("time"))}`;
      case "tone": { const p = m.engine.state.tone; return p ? `${round(1048576 / 2 / (p + 1), 3)} Hz` : "silent"; }
      case "keys": { const k = m.engine.state.keys, on = KEY_NAMES.filter((_, i) => (k >> i) & 1); return on.length ? `${on.join(", ")} pressed` : "no key pressed"; }
      case "romsel": return `bank ${pc >> 8}, row ${pc & 255}`;
      case "tabsel": return d.kind === "load" && w("sum") >>> 16 === 1 ? `reads ${this.address(w("sum"))}` : "no table needed";
      default: return "";
    }
  }
}

// -- gates --------------------------------------------------------------------

// Name, and what it does. Sentences start with "Its output" where there is one.
export const GATE = {
  INV: ["NOT gate", "Its output is the opposite of its input."],
  INV4: ["strong NOT gate", "Its output is the opposite of its input. Four transistors side by side give it the strength to drive many others."],
  BUF4: ["buffer", "It repeats its input with four times the strength."],
  NAND2: ["NAND gate", "Its output is low only when both inputs are high."],
  NAND3: ["NAND gate", "Its output is low only when all three inputs are high."],
  NAND4: ["NAND gate", "Its output is low only when all four inputs are high."],
  NOR2: ["NOR gate", "Its output is high only when both inputs are low."],
  NOR3: ["NOR gate", "Its output is high only when all three inputs are low."],
  AND2: ["AND gate", "Its output is high only when both inputs are high."],
  OR2: ["OR gate", "Its output is high when at least one input is high."],
  AOI21: ["AND-OR-NOT gate", "Its output is low when A and B are both high, or when C is high."],
  AOI22: ["AND-OR-NOT gate", "Its output is low when A and B are both high, or when C and D are both high."],
  OAI21: ["OR-AND-NOT gate", "Its output is low when C is high together with A or B."],
  XOR2: ["XOR gate", "Its output is high when the two inputs differ."],
  XNOR2: ["XNOR gate", "Its output is high when the two inputs are equal."],
  MUX2: ["chooser", "It passes on A while S is low, and B while S is high."],
  DFF: ["flip-flop", "It takes its input when the clock signal rises, and holds it until the next time."],
  LAT: ["latch", "It follows its input while G is high and holds it while G is low."],
  REGBIT: ["register bit", "It keeps one bit of a register. Two pairs of transistors lean against each other and so remember."],
  LOAD: ["pull-up", "It gently holds a shared line high until something pulls it low."],
};
export const gateName = (type) => (GATE[type]?.[0] ?? type).replace(" gate", "");
