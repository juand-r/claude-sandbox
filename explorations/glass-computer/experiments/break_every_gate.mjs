// Breaks every gate of the chip, once so that its output is always 0 and once so that it is
// always 1, plays the same recorded game on each broken chip, and compares the picture with
// that of the sound chip after every tick.
//
//   node experiments/break_every_gate.mjs RUN PART PARTS      one part of all faults, for example 0 4
//   node experiments/break_every_gate.mjs RUN --summary       reads all parts and writes the table
//
// RUN is a file of tests/runs/ without .json. SECONDS below says how much of it is played.
// The gate is broken from power-up on. The key presses are those of the recording, at the
// same clock cycles, whatever happens on the screen. Results: build/lesions/RUN.PART.jsonl.
//
// What we call things (after Jonas and Kording 2017, who removed the transistors of a 6502
// one by one and looked which games still started):
//   none      the picture is the same after every tick
//   other     the picture differs, but the program is alive at the end
//   dead      the program has stopped, or the picture stands still for STILL seconds while it
//             changes on the sound chip
//   unknown   the engine cannot go on, because the broken chip does something that depends
//             on currents (two open rows of the RAM, or a bit pulled both ways)

import { appendFileSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { crc32 } from "../emu/crc.mjs";
import { BrokenChip, RESET_CYCLES } from "../hw/forced.mjs";

const TICK = 16384, TICKS_PER_SECOND = 64;
const SECONDS = 20;                              // how much of the recording is played
const STILL = 5;                                 // seconds without a change after which a picture counts as dead
const SCREEN_WORDS = 1152;
const at = path => new URL(`../${path}`, import.meta.url);
const json = path => JSON.parse(readFileSync(at(path), "utf8"));
const FOLDER = "build/lesions";

/** Plays the recording and calls visit(tick) after every tick, just before the next one
 *  begins, when a healthy program sleeps. Stops when visit returns false or the machine does. */
export function playTicks(chip, { keys }, ticks, visit) {
  let cycle = RESET_CYCLES, next = keys.findIndex(([c]) => c > cycle);
  for (const [c, bits] of keys) if (c <= cycle) chip.setKeys(bits);
  if (next < 0) next = keys.length;
  for (let tick = 0; tick < ticks; tick++) {
    const end = RESET_CYCLES + (tick + 1) * TICK - 1;
    while (cycle < end) {
      const until = Math.min(end, keys[next]?.[0] ?? end), n = until - cycle, ran = n > 0 ? chip.run(n) : 0;
      if (ran < n || chip.clash) return tick;
      cycle = until;
      if (keys[next]?.[0] === cycle) chip.setKeys(keys[next++][1]);
    }
    if (visit(tick) === false) return tick;
  }
  return ticks;
}

/** What one chip does during the recording. sound: what the sound chip did, or null. */
function watch(chip, run, ticks, sound) {
  const screen = chip.ram.subarray(0, SCREEN_WORDS), pictures = [], tones = [];
  let firstPicture = -1, firstTone = -1, differing = 0, lastChange = 0, slept = 0, still = false;
  const reached = playTicks(chip, run, ticks, tick => {
    const picture = crc32(screen), tone = chip.get("tone_p") * 2 + chip.get("spk");
    if (picture !== pictures.at(-1)) lastChange = tick;
    pictures.push(picture);
    tones.push(tone);
    slept += chip.bus("stall") & 1;
    if (sound) {
      if (picture !== sound.pictures[tick]) { differing++; if (firstPicture < 0) firstPicture = tick; }
      if (tone !== sound.tones[tick] && firstTone < 0) firstTone = tick;
      still = tick - lastChange >= STILL * TICKS_PER_SECOND;
      return !still;
    }
  });
  const end = chip.clash ? "clash" : chip.get("fault") ? "fault" : chip.get("halted") ? "halt" : still ? "still" : "goes on";
  return { pictures, tones, reached, firstPicture, firstTone, differing, slept, end, rest: crc32(chip.ram, crc32(chip.regs, crc32(chip.state))) };
}

function verdict({ end, firstPicture }) {
  if (end === "clash") return "unknown";
  if (end !== "goes on") return "dead";
  return firstPicture < 0 ? "none" : "other";
}

function setUp(name) {
  const run = json(`tests/runs/${name}.json`), ticks = Math.min(SECONDS * TICKS_PER_SECOND, Math.floor((run.cycles - RESET_CYCLES) / TICK));
  const chip = new BrokenChip(new WebAssembly.Module(readFileSync(at("build/gates_forced.wasm"))), json("build/gates_forced.json"));
  chip.load(json(`build/${run.program}.json`));
  chip.start();
  const sound = watch(chip, run, ticks, null);
  if (sound.end !== "goes on") throw new Error(`the sound chip does not play ${name} to the end: ${sound.end}`);
  let longest = 0, last = 0;
  sound.pictures.forEach((p, t) => { if (t && p !== sound.pictures[t - 1]) { longest = Math.max(longest, t - last); last = t; } });
  if (Math.max(longest, ticks - last) >= STILL * TICKS_PER_SECOND) throw new Error(`on the sound chip the picture of ${name} stands still for ${longest} ticks, so standing still says nothing`);
  return { run, ticks, chip, sound };
}

/** All faults, in an order that spreads slow ones evenly over the parts. */
function faults(chip) {
  const nets = chip.places.flatMap((place, net) => place ? [net] : []);
  return nets.flatMap(net => [[net, 0], [net, 1]]);
}

function runPart(name, part, parts) {
  const { run, ticks, chip, sound } = setUp(name);
  mkdirSync(at(FOLDER), { recursive: true });
  const file = at(`${FOLDER}/${name}.${part}.jsonl`);
  const done = new Set(existsSync(file) ? readFileSync(file, "utf8").trim().split("\n").filter(Boolean).map(l => JSON.parse(l)).map(r => `${r.net}=${r.value}`) : []);
  for (const [net, value] of faults(chip).filter((_, i) => i % parts === part)) {
    if (done.has(`${net}=${value}`)) continue;                    // an earlier attempt has done it
    chip.free();
    chip.hold(net, value);
    chip.start();
    const { pictures, tones, rest, ...found } = watch(chip, run, ticks, sound);
    appendFileSync(file, JSON.stringify({ net, value, verdict: verdict(found), ...found, sameRest: rest === sound.rest }) + "\n");
  }
}

function summary(name) {
  const { nets, cells } = json("build/netlist.json"), results = readdirSync(at(FOLDER)).filter(f => f.startsWith(`${name}.`) && f.endsWith(".jsonl"))
    .flatMap(f => readFileSync(at(`${FOLDER}/${f}`), "utf8").trim().split("\n").map(l => JSON.parse(l)));
  const count = (list, key) => list.reduce((n, r) => (n[key(r)] = (n[key(r)] ?? 0) + 1, n), {});
  const table = { run: name, seconds: SECONDS, faults: results.length, verdicts: count(results, r => r.verdict), ends: count(results, r => r.end) };
  const byNet = new Map();
  for (const r of results) byNet.set(r.net, [...(byNet.get(r.net) ?? []), r.verdict]);
  const RANK = ["none", "other", "unknown", "dead"];
  table.netsByWorst = count([...byNet.values()], v => v.sort((a, b) => RANK.indexOf(b) - RANK.indexOf(a))[0]);
  table.onlySound = results.filter(r => r.verdict === "none" && r.firstTone >= 0).length;
  table.nothingAtAll = results.filter(r => r.verdict === "none" && r.firstTone < 0 && r.sameRest).length;
  const unit = new Map();
  for (const [, , pins, unitName] of cells) for (const n of pins) if (byNet.has(n) && !unit.has(n)) unit.set(n, unitName);
  const driver = new Map();
  for (const [, type, pins, unitName] of cells) for (const n of (type === "DFF" || type === "LAT" ? pins.slice(-2) : pins.slice(-1))) driver.set(n, unitName);
  table.byUnit = {};
  for (const r of results) {
    const u = table.byUnit[driver.get(r.net) ?? "?"] ??= { none: 0, other: 0, dead: 0, unknown: 0 };
    u[r.verdict]++;
  }
  writeFileSync(at(`${FOLDER}/${name}.summary.json`), JSON.stringify(table, null, 1));
  console.log(JSON.stringify(table, null, 1));
  console.log(`nets: ${nets.length - 2}, of which ${byNet.size} were broken`);
}

const [name, part, parts] = process.argv.slice(2);
if (part === "--summary") summary(name);
else if (parts) runPart(name, Number(part), Number(parts));
else throw new Error("usage: break_every_gate.mjs RUN PART PARTS, or RUN --summary");
