// The past of the machine, in a worker, so that the game never waits for an answer.
//
// The page runs engine G. This worker runs engine E, an independent simulator that
// carries out whole instructions, with the same program and the same keys, and compares
// the complete state of both whenever the page sends it. From its record (why/history.mjs)
// it can go back to any moment and answer everything that looks back: why a pixel is lit,
// what would be without a step, which key press each pixel is due to, two worlds.
//
// Messages: { id, kind, ... } in, and back { id, result }, { id, error } or { id, progress }.
// Kinds are the names of the functions in `answer` below; page side: past.js. Work that
// takes long is done in pieces. Between them the worker reads its messages, and a question
// can be taken back with { kind: "cancel", id }.

import { TICK_CYCLES, Trace } from "../../emu/machine.mjs";
import { causeSteps } from "../../why/causemap.mjs";
import { chain, COUNTED } from "../../why/chain.mjs";
import { History, presses } from "../../why/history.mjs";
import { momentOf } from "../../why/moment.mjs";
import { checkStep, explainPixel, explainVariable, screenOf } from "../../why/why.mjs";
import { Circuit } from "../../why/wires.mjs";
import { Worlds } from "../../why/worlds.mjs";
import { BrokenWorlds } from "./broken.js";

const FLIPFLOPS = ["pc", "time", "toneP", "toneC", "spk", "k1", "k2", "halted", "fault"];      // the words of g_state in engine G
const STORIES_KEPT = 40;
const WORK = 40;                                 // milliseconds of work before the worker looks at its messages again

let image = null, chipParts = null, chip = null; // the program; what the circuit is made of; the circuit, when it was first needed
let forced = null;                               // engine G for a broken chip: { module, table }, when it was first needed
let history = null;                              // the record of the present run
let players = [];                                // [[cycle, name], ...]: who has the keys from this cycle on
const compared = { cycles: 0, times: 0, differences: 0, first: null };
const stories = new Map();                       // number of the question -> { history, story }
const splits = new Map();                        // the same for two worlds: { worlds, both }
const cancelled = new Set();

const instructions = new Trace(TICK_CYCLES);     // the last ones before some cycle, see `before`

const gate = new MessageChannel(), waiting = [];
gate.port1.onmessage = () => waiting.shift()();
/** Lets messages in that have come meanwhile. */
const breathe = () => new Promise((go) => { waiting.push(go); gate.port2.postMessage(0); });
/** Goes through the steps of a generator and lets messages in between. Returns what the generator returns, or null
 *  when the answer is no longer wanted. */
async function inPieces(steps, isWanted, onStep = () => {}) {
  let step, last = performance.now();
  while (!(step = steps.next()).done) {
    if (performance.now() - last < WORK) continue;
    onStep(step.value);
    await breathe();
    if (!isWanted()) return null;
    last = performance.now();
  }
  return step.value;
}

const who = (press) => players.findLast(([cycle]) => cycle <= press.down)?.[1] ?? "you";
/** A machine as plain data, with everything that engine G needs to go on from there. */
const plain = (machine) => machine.snapshot();
const theChip = () => (chip ??= { circuit: new Circuit(chipParts, image), module: new WebAssembly.Module(chipParts.wasm) });

function find(kept, id, what) {
  const found = kept.get(id);
  if (!found) throw new Error(`The worker no longer has the ${what} number ${id}`);
  return found;
}

/** Compares the state of engine G with that of engine E in the same cycle. */
function compare(state, from) {
  const { machine } = history, differs = [];
  FLIPFLOPS.forEach((name, i) => { if (machine[name] >>> 0 !== state[i]) differs.push(name); });
  for (let r = 1; r < 16; r++) if (machine.regs[r] >>> 0 !== state[9 + r]) differs.push(`x${r}`);
  for (let w = 0; w < machine.ram.length; w++) if (machine.ram[w] !== state[25 + w]) differs.push(`RAM word ${w}`);
  compared.cycles += history.cycle - from;
  compared.times++;
  if (!differs.length) return;
  compared.differences++;
  compared.first ??= { cycle: history.cycle, what: differs.slice(0, 5) };
}

const answer = {
  /** Everything that does not change. parts: { netlist, gates, fets, wasm }, see past.js. */
  begin({ program, parts }) {
    image = program;
    chipParts = parts;
    chip = null;
    answer.powerUp({});
  },

  /** The power goes on: a new run, maybe with another program. */
  powerUp({ player = "you", program = null }) {
    if (program) { image = program; chip = null; }
    history = new History(image);
    players = [[0, player]];
    stories.clear();
    splits.clear();
  },

  /** The page has gone on. keys: the changes since the last message, [[cycle, bits], ...];
   *  cycle: the cycle that runs next; state: the words of engine G then, or null; players:
   *  the whole list if it has changed. Returns the count of comparisons since the page began:
   *  cycles that both engines have run, times that their states were compared, differences,
   *  and what the first one was. */
  follow({ keys, cycle, state, players: list }) {
    const from = history.cycle;
    if (list) players = list;
    for (const [at, bits] of keys) {
      history.advance(at - history.cycle);
      history.setKeys(bits);
    }
    history.advance(cycle - history.cycle);
    if (state) compare(state, from);
    return compared;
  },

  /** What came later than this cycle is forgotten: the visitor plays on from there. */
  cut({ cycle }) {
    const { machine: present } = history, next = new History(image, { snapshotEvery: history.snapshotEvery });
    if (cycle > present.cycle) throw new RangeError(`cannot go back to cycle ${cycle}, it is only ${present.cycle}`);
    next.machine = history.stateAt(cycle);
    next.snapshots = history.snapshots.filter((s) => s.cycle <= cycle);
    next.keyEvents = history.keyEvents.filter(([at]) => at < cycle);
    history = next;
    players = players.filter(([at], i) => i === 0 || at < cycle);
  },

  state({ cycle }) { return plain(history.stateAt(cycle)); },
  /** The last cycle before this one in which an instruction was carried out, or null. Every tick
   *  wakes the program, so there is one among the last cycles of a tick, unless it has just begun. */
  before({ cycle }) {
    const machine = history.stateAt(Math.max(history.first, cycle - TICK_CYCLES));
    instructions.clear();
    history.follow(machine, cycle, undefined, (n) => machine.runTraced(n, instructions));
    if (!instructions.count) return null;
    const found = instructions.cycle[instructions.count - 1];
    return { cycle: found, state: plain(history.stateAt(found)) };
  },

  /** The moment at which a question about this cycle is answered: the end of its tick. */
  moment({ cycle }) { const { cycle: at, isRest, machine } = momentOf(history, cycle); return { cycle: at, isRest, state: plain(machine) }; },

  // ---- why

  story({ id, cycle, subject }) {
    const { x, y, name, index = null } = subject, options = { who };
    const story = name === undefined ? explainPixel(history, cycle, x, y, options) : explainVariable(history, cycle, name, index, options);
    stories.set(id, { history, story });
    if (stories.size > STORIES_KEPT) stories.delete(stories.keys().next().value);
    return { ...story, id };
  },
  /** at: [branch, step]; branch -1 is the main line. */
  check({ story: number, at: [branch, step] }) {
    const { history: then, story } = find(stories, number, "story");
    return checkStep(then, story, (branch < 0 ? story.steps : story.branches[branch].steps)[step], { who });
  },
  /** The way of the key press through the gates, with names in place of numbers: nets as in
   *  chip.nets, or like ram.q[3][17] and rom2.bl[5] inside a memory block; gates as in
   *  chip.cells.names; transistors { cell, n, gate } or { block, part, row, col, n, gate }, where
   *  gate is the net that switches it. */
  chain({ story: number, branch }) {
    const { history: then, story } = find(stories, number, "story"), found = chain(then, branch < 0 ? story : { ...story, steps: story.branches[branch].steps }, theChip());
    if (!found) return null;
    const { circuit } = chip, { cells } = circuit.netlist, name = (net) => circuit.name(net);
    const where = (fet) => {
      const { cell, block, ...rest } = circuit.whereIs(fet), gate = name(circuit.gate[fet]);
      return cell === undefined ? { block: circuit.blocks[block].name, ...rest, gate } : { cell: cells[cell][0], ...rest, gate };
    };
    const links = found.links.map((link) => ({ ...link, nets: link.nets.map(name), gates: link.gates.map((c) => cells[c][0]), transistors: link.transistors.map(where) }));
    return { ...found, links, counted: COUNTED };
  },

  // ---- the screen by cause

  /** progress: { done, total, owner }. The most recent presses come first. */
  causes({ id, cycle }, progress) {
    return inPieces(causeSteps(history, cycle), () => !cancelled.has(id), ({ done, total, owner }) => progress({ done, total, owner: owner.slice() }));
  },

  // ---- two worlds

  /** Engine G for a broken chip: the bytes of gates_forced.wasm, and gates_forced.json. Comes before the first split that needs it. */
  forced({ wasm, table }) { forced = { module: new WebAssembly.Module(wasm), table }; },
  /** change: { press, instead } with an entry of presses, or null for instead. Or { net, value, from },
   *  see broken.js. Returns what can be said at once; the rest comes with `firsts`, `curve` and `reunion`. */
  split({ id, change }) {
    const worlds = change.press ? new Worlds(history, change, theChip()) : new BrokenWorlds(history, change, forced);
    splits.set(id, { worlds, both: null });
    return { id, from: worlds.from, until: history.cycle, change };
  },
  // A broken chip has to go through all of the record, which can take seconds.
  async firsts({ id, split }) {
    const { worlds } = find(splits, split, "split"), isWanted = () => splits.has(split) && !cancelled.has(id);
    if (worlds.steps) await inPieces(worlds.steps(), isWanted);
    return isWanted() ? worlds.firsts() : null;
  },
  curve({ id, split, origin }) {
    const { worlds } = find(splits, split, "split");
    return worlds.curveSteps ? inPieces(worlds.curveSteps(origin), () => splits.has(split) && !cancelled.has(id)) : worlds.curve(origin);
  },
  reunion({ split }) { return find(splits, split, "split").worlds.reunion(); },
  tick({ split, cycle }) { return find(splits, split, "split").worlds.tick(cycle); },
  /** Both worlds in the state before a cycle, for two engines G on the page, with the key
   *  changes of world b from there on. */
  both({ split, cycle }) {
    const { worlds } = find(splits, split, "split"), both = worlds.at(cycle);
    const later = history.keyEvents.filter(([at]) => at > cycle).map(([at]) => [at, worlds.keys("a", at), worlds.keys("b", at)]);
    return { a: plain(both.a), b: plain(both.b), keys: later, screens: [screenOf(both.a), screenOf(both.b)] };
  },
  /** The other world becomes the real one, up to this cycle. */
  adopt({ split, cycle }) {
    history = find(splits, split, "split").worlds.historyOfB(cycle);
    return { state: plain(history.machine), keyEvents: history.keyEvents };
  },
  forget({ split }) { splits.delete(split); },
};

onmessage = async ({ data }) => {
  const { id, kind } = data;
  if (kind === "cancel") { cancelled.add(id); return; }
  try {
    await breathe();                             // a question may be taken back before it is begun
    if (cancelled.has(id)) return postMessage({ id, cancelled: true });
    const result = await answer[kind](data, (progress) => postMessage({ id, progress }));
    postMessage(cancelled.has(id) ? { id, cancelled: true } : { id, result });
  } catch (error) {
    postMessage({ id, error: { message: error.message, stack: error.stack } });
  } finally {
    cancelled.delete(id);
  }
};
