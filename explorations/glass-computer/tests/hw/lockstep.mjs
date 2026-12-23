// Engine G against engine E: the whole state after every clock cycle.
//
//     node tests/hw/lockstep.mjs [SEED PROGRAMS FUZZES CYCLES]
//
// The cases come from programs.py. Each one is run twice. First cycle by cycle,
// comparing all state words, registers and RAM after every cycle. Then again with
// g_run and stretches of random length, which uses the short cut for sleep, and
// comparing after every stretch. Prints how often each instruction was executed
// and what else happened, so that one can see what the comparison reached.
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { decode, Machine } from "../../emu/machine.mjs";
import { BUILD, loadGates, STATE } from "./gates.mjs";

const ROOT = join(import.meta.dirname, "..", "..");
// Names of the fuzz state (programs.py) in the order of STATE.
const FORCED = ["pc", "time", "tone_p", "tone_c", "spk", "k1", "k2", "halted", "fault"];

export function makeCases(seed, programs, fuzzes, cycles) {
  const folder = mkdtempSync(join(tmpdir(), "glass-cases-")), file = join(folder, "cases.json");
  try {
    const { status } = spawnSync(join(ROOT, ".venv/bin/python"), [join(import.meta.dirname, "programs.py"), file, seed, programs, fuzzes, cycles].map(String), { stdio: "inherit" });
    if (status !== 0) throw new Error("programs.py failed");
    return JSON.parse(readFileSync(file, "utf8"));
  } finally {
    rmSync(folder, { recursive: true });
  }
}

/** The two engines differ. */
export class Difference extends Error {}

/** Throws a Difference unless both engines have the same state. */
function compare(g, e, where) {
  for (let i = 0; i < STATE.length; i++) {
    if (g.state[i] !== e[STATE[i]]) throw new Difference(`${where}: ${STATE[i]} is ${g.state[i]} in engine G and ${e[STATE[i]]} in engine E`);
  }
  for (let r = 0; r < 16; r++) {
    if (g.regs[r] !== e.regs[r] >>> 0) throw new Difference(`${where}: x${r} is ${g.regs[r]} in engine G and ${e.regs[r] >>> 0} in engine E`);
  }
  for (let i = 0; i < e.ram.length; i++) {
    if (g.ram[i] !== e.ram[i]) throw new Difference(`${where}: RAM word ${i} is ${g.ram[i]} in engine G and ${e.ram[i]} in engine E`);
  }
}

function apply(change, g, e) {
  if (change.reset !== undefined) { g.setReset(change.reset); e.setReset(change.reset); }
  if (change.keys !== undefined) { g.setKeys(change.keys); e.setKeys(change.keys); }
  for (const [name, value] of Object.entries(change.state ?? {})) {
    if (name === "regs") {
      g.regs.set(value);
      for (let r = 0; r < 16; r++) e.regs[r] = value[r];
    } else {
      const i = FORCED.indexOf(name);
      if (i < 0) throw new Error(`unknown state ${name}`);
      g.state[i] = value;
      e[STATE[i]] = value;
    }
  }
}

const SIZE = { lb: 1, lbu: 1, sb: 1, lh: 2, lhu: 2, sh: 2, lw: 4, sw: 4 };

/** What is about to happen in this cycle, in words, for the statistics. */
function describe(e) {
  if (e.reset) return "in reset";
  if (e.halted) return "halted";
  if (e.pc >= 0x4000) return "fault: fetch above the program memory";
  const d = decode(e.rom[e.pc >>> 2]);
  if (d === null) return "fault: illegal instruction";
  if (d.name === "wfi") return (e.time & 0x3FFF) === 0x3FFF ? "wfi with tick" : "wfi asleep";
  return d;
}

function where(name, address) {
  if (address & SIZE[name] - 1) return "misaligned";
  const inside = (base, size) => address >= base && address < base + size;
  return inside(0x20000, 0x1800) ? "RAM" : inside(0x10000, 0x800) ? "tables" : address === 0x40000 ? "KEYS" : address === 0x40004 ? "TIME" : address === 0x40008 ? "TONE" : inside(0x40000, 16) ? "0x4000C" : "elsewhere";
}

export function lockstep(cases, g, count = {}) {
  const note = (what) => { count[what] = (count[what] ?? 0) + 1; };
  let cycles = 0;
  for (const c of cases) {
    const e = new Machine({ rom: c.rom, tables: c.tables });
    g.load(c);
    g.powerUp();
    compare(g, e, `${c.name} after power-up`);
    let next = 0;
    for (let cycle = 0; cycle < c.cycles; cycle++) {
      while (next < c.events.length && c.events[next][0] === cycle) apply(c.events[next++][1], g, e);
      const what = describe(e), pc = e.pc;
      const address = what.rs1 >= 0 ? e.regs[what.rs1] + what.imm >>> 0 : 0;
      g.step(1);
      e.step();
      const end = e.halted ? e.fault ? ", fault" : ", stops" : "";
      if (typeof what === "string") note(what);
      else if (SIZE[what.name]) note(`${what.name} ${where(what.name, address)}${end}`);
      else if (what.format === "B") note(`${what.name} ${end ? "taken" + end : e.pc === (pc + 4 >>> 0) ? "not taken" : "taken"}`);
      else note(what.name + end);
      compare(g, e, `${c.name} after cycle ${cycle}, pc was ${pc.toString(16)}`);
      cycles++;
    }
  }
  return { cycles, count };
}

/** The same cases with g_run in stretches of random length. */
export function stretches(cases, g, random) {
  let runs = 0, cycles = 0;
  for (const c of cases) {
    const e = new Machine({ rom: c.rom, tables: c.tables });
    g.load(c);
    g.powerUp();
    let next = 0, cycle = 0;
    while (cycle < c.cycles) {
      while (next < c.events.length && c.events[next][0] === cycle) apply(c.events[next++][1], g, e);
      const until = next < c.events.length ? c.events[next][0] : c.cycles;
      const n = Math.min(until - cycle, 1 + Math.floor(random() * 400));
      const ran = g.run(n), expected = e.run(n);
      if (ran !== expected) throw new Difference(`${c.name}, ${n} cycles from cycle ${cycle}: engine G ran ${ran}, engine E ${expected}`);
      compare(g, e, `${c.name}, ${n} cycles from cycle ${cycle}`);
      cycle += n;                      // a halted machine waits for the next event
      cycles += ran;
      runs++;
    }
  }
  return { runs, cycles };
}

/** Uniform numbers below one from a fixed start, so that runs can be repeated. */
export function randomFrom(seed) {
  let x = seed * 2654435761 >>> 0 || 1;
  return () => { x ^= x << 13; x ^= x >>> 17; x ^= x << 5; return (x >>> 0) / 2 ** 32; };
}

if (process.argv[1] === import.meta.filename) {
  const [seed = 1, programs = 200, fuzzes = 10, cycles = 600] = process.argv.slice(2).map(Number);
  const g = await loadGates(process.env.GLASS_BUILD ?? BUILD);
  const start = Date.now();
  const cases = makeCases(seed, programs, fuzzes, cycles);
  const { cycles: done, count } = lockstep(cases, g);
  console.log(`${cases.length} cases, ${done} cycles, all state equal after each`);
  const s = stretches(cases, g, randomFrom(seed));
  console.log(`${s.runs} stretches with g_run, ${s.cycles} cycles, all state equal after each`);
  console.log(`${((Date.now() - start) / 1000).toFixed(1)} s`);
  for (const what of Object.keys(count).sort()) console.log(`${String(count[what]).padStart(9)}  ${what}`);
}
