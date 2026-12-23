// Engine G against engine E: the whole state after every clock cycle.
//
//     node tests/hw/lockstep.mjs [SEED PROGRAMS FUZZES CYCLES [FOLDER]]
//
// FOLDER has the gates.wasm to test, normally build/. The cases come from
// programs.py. Each one is run twice. First cycle by cycle, comparing all state
// words, registers and RAM after every cycle. Then again with g_run in stretches
// of random length, which uses the short cut for sleep, comparing after every
// stretch. Prints how often each instruction was executed and what else happened,
// so that one can see what the comparison reached.
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { decode, Machine } from "../../emu/machine.mjs";
import { Gates, ROOT, STATE } from "./gates.mjs";

/** The two engines differ. */
export class Difference extends Error {}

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

/** Throws a Difference unless both engines have the same state. */
export function compare(g, e, where) {
  const same = (what, a, b) => { if (a !== b) throw new Difference(`${where}: ${what} is ${a} in engine G and ${b} in engine E`); };
  for (const name of STATE) same(name, g[name], e[name]);
  for (let r = 0; r < 16; r++) same(`x${r}`, g.regs[r], e.regs[r] >>> 0);
  for (let i = 0; i < e.ram.length; i++) if (g.ram[i] !== e.ram[i]) same(`RAM word ${i}`, g.ram[i], e.ram[i]);
}

/** Applies the change of an event (see programs.py) to an engine. */
function apply(change, machine) {
  if (change.reset !== undefined) machine.setReset(change.reset);
  if (change.keys !== undefined) machine.setKeys(change.keys);
  const { regs, tone_p, tone_c, ...rest } = change.state ?? {};
  if (regs) machine.regs.set(regs);
  if (tone_p !== undefined) machine.toneP = tone_p;
  if (tone_c !== undefined) machine.toneC = tone_c;
  for (const [name, value] of Object.entries(rest)) {
    if (!STATE.includes(name)) throw new Error(`unknown state ${name}`);
    machine[name] = value;
  }
}

/** Both engines with the program of a case, just switched on. */
function start(c, g) {
  const e = new Machine(c);
  g.load(c);
  g.powerUp();
  compare(g, e, `${c.name} after power-up`);
  return e;
}

const SIZE = { lb: 1, lbu: 1, sb: 1, lh: 2, lhu: 2, sh: 2, lw: 4, sw: 4 };

/** What the next cycle does: a text if there is no instruction to carry out,
 *  otherwise the decoded instruction. */
function describe(e) {
  if (e.reset) return "in reset";
  if (e.halted) return "halted";
  if (e.pc >= 0x4000) return "fault: fetch above the program memory";
  const d = decode(e.rom[e.pc >>> 2]);
  if (d === null) return "fault: illegal instruction";
  if (d.name === "wfi") return (e.time & 0x3FFF) === 0x3FFF ? "wfi with tick" : "wfi asleep";
  return d;
}

function place(name, address) {
  if (address & SIZE[name] - 1) return "misaligned";
  const inside = (base, size) => address >= base && address < base + size;
  return inside(0x20000, 0x1800) ? "RAM" : inside(0x10000, 0x800) ? "tables" : address === 0x40000 ? "KEYS" : address === 0x40004 ? "TIME" : address === 0x40008 ? "TONE" : inside(0x40000, 16) ? "0x4000C" : "elsewhere";
}

/** Cycle by cycle. Returns the number of cycles; adds to count what happened. */
export function lockstep(cases, g, count = {}) {
  let cycles = 0;
  for (const c of cases) {
    const e = start(c, g);
    let next = 0;
    for (let cycle = 0; cycle < c.cycles; cycle++, cycles++) {
      for (; next < c.events.length && c.events[next][0] === cycle; next++) for (const m of [g, e]) apply(c.events[next][1], m);
      const what = describe(e), pc = e.pc;
      const address = what.rs1 >= 0 ? e.regs[what.rs1] + what.imm >>> 0 : 0;
      g.step();
      e.step();
      const end = e.halted ? e.fault ? ", fault" : ", stops" : "";
      const name = typeof what === "string" ? what
        : SIZE[what.name] ? `${what.name} ${place(what.name, address)}${end}`
        : what.format === "B" ? `${what.name} ${end ? "taken" + end : e.pc === (pc + 4 >>> 0) ? "not taken" : "taken"}`
        : what.name + end;
      count[name] = (count[name] ?? 0) + 1;
      compare(g, e, `${c.name} after cycle ${cycle}, pc was 0x${pc.toString(16)}`);
    }
  }
  return cycles;
}

/** The same cases with g_run in stretches of random length. */
export function stretches(cases, g, random) {
  let runs = 0, cycles = 0;
  for (const c of cases) {
    const e = start(c, g);
    let next = 0;
    for (let cycle = 0; cycle < c.cycles; runs++) {
      for (; next < c.events.length && c.events[next][0] === cycle; next++) for (const m of [g, e]) apply(c.events[next][1], m);
      const until = next < c.events.length ? c.events[next][0] : c.cycles;
      const n = Math.min(until - cycle, 1 + Math.floor(random() * 400));
      const ran = g.run(n), expected = e.run(n);
      if (ran !== expected) throw new Difference(`${c.name}, ${n} cycles from cycle ${cycle}: engine G ran ${ran}, engine E ${expected}`);
      compare(g, e, `${c.name}, ${n} cycles from cycle ${cycle}`);
      cycle += n;                      // a halted machine waits for the next event
      cycles += ran;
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
  const [seed = 1, programs = 200, fuzzes = 4, cycles = 600] = process.argv.slice(2, 6).map(Number);
  const g = await Gates.open(process.argv[6]), begin = Date.now();
  const cases = makeCases(seed, programs, fuzzes, cycles), count = {};
  console.log(`${cases.length} cases, ${lockstep(cases, g, count)} cycles, all state equal after each`);
  const s = stretches(cases, g, randomFrom(seed));
  console.log(`${s.runs} stretches with g_run, ${s.cycles} cycles, all state equal after each`);
  console.log(`${((Date.now() - begin) / 1000).toFixed(1)} s`);
  for (const what of Object.keys(count).sort()) console.log(`${String(count[what]).padStart(9)}  ${what}`);
}
