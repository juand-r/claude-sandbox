// Two worlds whose only difference is a broken gate: from a cycle of the record on its output is
// held at 0 or 1. The worker of the page asks here what it asks why/worlds.mjs about a key press.
//
//   const worlds = new BrokenWorlds(history, { net, value, from }, { module, table });
//   worlds.firsts()       what differs first, as in why/worlds.mjs, and how it ended
//   worlds.curve(origin)  how much differs, at moments that are evenly spaced on a logarithmic clock
//   worlds.at(cycle)      both worlds in the state before a cycle
//   worlds.steps()        the work behind firsts(), which can take seconds, and
//   worlds.curveSteps(origin)   that behind curve(), both in small pieces, as generators
//
//   net             a number of build/netlist.json
//   module, table   build/gates_forced.wasm, compiled, and build/gates_forced.json
//
// World a is the record, on engine E. World b is engine G in the variant of hw/forced.mjs, with the
// same keys. The two are compared at the end of every tick, in its last cycle, when a healthy
// program sleeps. Where something differs there for the first time, two chips of the same kind go
// through this tick once more side by side, one of them sound, to see when and where it began.
import { decode, Machine, RAM_BASE, SCREEN_BYTES, TICK_CYCLES } from "../../emu/machine.mjs";
import { BrokenChip } from "../../hw/forced.mjs";
import { FIRST_CYCLE } from "../../why/history.mjs";
import { programOf } from "../../why/program.mjs";
import { FLIPFLOPS, amounts, ones } from "./bits.js";
import { onlyTimeMoved, standOn } from "./stopped.js";

const SNAPSHOT_EVERY = 8;                              // ticks of world b
const POINTS = 80;                                     // of the curve
const SEARCHED = 2 ** 20;                              // cycles asleep in which a counter is watched. See findWire
const PIECE = 4096;                                    // cycles that are stepped through before a generator yields
const WATCHED = 40;                                    // ticks after the first wrong result in which one looks whether the ways part
const WORD = 4, PIXELS_PER_WORD = 16, WORDS_PER_LINE = 8;

const startOfTick = (cycle) => cycle - (cycle - FIRST_CYCLE) % TICK_CYCLES;
/** The last cycle of a tick. In it a sleeping program wakes up. */
const endOfTick = (cycle) => startOfTick(cycle) + TICK_CYCLES - 1;

/** A chip of hw/forced.mjs that goes through a record and gets its keys. */
class Player {
  constructor(history, { module, table }) {
    const chip = new BrokenChip(module, table);
    chip.load(history.image);
    Object.assign(this, { history, chip, cycle: 0, clashed: false, byGates: false });
  }
  /** Holds the output of a gate at a value from now on. */
  hold(net, value) {
    this.chip.hold(net, value);
    this.byGates = this.chip.counting.has(net);        // then only the gates know how time goes on while the program stands
  }
  get exports() { return this.chip.exports; }
  put(state) { this.chip.take(state); this.cycle = state.cycle; this.clashed = false; }
  snapshot() {
    const { chip: { state, regs, ram }, cycle, history } = this;
    return { ...Object.fromEntries(FLIPFLOPS.map((name, i) => [name, state[i]])), regs: regs.slice(), ram: ram.slice(), cycle, keys: history.keysAt(cycle) };
  }
  /** Goes on to the state before a cycle. If the gates get into a clash, it ends in the cycle in which that happens. */
  to(goal) {
    const { chip, history } = this;
    chip.exports.g_no_clash();                         // settling may have seen the clash of a cycle that is not over
    while (this.cycle < goal && !this.clashed) {
      const next = Math.min(goal, history.nextEvent(this.cycle)), n = next - this.cycle, did = chip.run(n);
      if (chip.clash) { this.clashed = true; this.cycle += did - 1; return; }
      this.cycle += did;
      if (did < n) standOn(this, n - did, this.byGates);         // the program has stopped
      this.clashed = chip.clash;                       // never seen on a chip that had stopped before
      chip.setKeys(history.keysAt(next));
    }
  }
  /** One cycle. Afterwards the wires have the values of this cycle. */
  step() {
    this.chip.exports.g_step(1);
    this.cycle++;
    this.chip.setKeys(this.history.keysAt(this.cycle));
  }
  /** Has the program slept in the last cycle, or stopped? On a broken chip something may move all the same. */
  get idles() { const { chip } = this; return (chip.bus("stall") & 1) === 1 || chip.get("halted") === 1; }
  /** The instruction of the last cycle. */
  get at() { return this.chip.bus("pc") >>> 2; }
}

export class BrokenWorlds {
  constructor(history, change, files) {
    const { net, value, from } = change, { table } = files;
    Object.assign(this, { history, change, from, table, sound: new Player(history, files), broken: new Player(history, files), visitor: new Player(history, files), program: programOf(history.image) });
    // `sound` and `broken` go through the record. `visitor` is a second broken one for single moments, which may be asked for meanwhile.
    for (const player of [this.broken, this.visitor]) player.hold(net, value);
    this.isNet = new Uint32Array(table.words);         // some buses are wider than the wires that they have
    for (let n = 2; n < table.netWord.length; n++) this.isNet[table.netWord[n]] |= 1 << table.netBit[n];        // the first two are the supply
    this.a = history.stateAt(from);                    // world a, in the cycle up to which the worlds have been compared
    this.now = { ...this.a.snapshot() };               // world b there
    this.states = [this.now];                          // world b every few ticks
    this.found = { read: null, instruction: null, variable: null, variables: [], pixel: null, stop: null, clash: null, tone: null, moved: { a: null, b: null } };
    this.wire = undefined;                             // not searched yet
    this.watched = 0;                                  // see WATCHED
  }

  /** The last cycle that is known in both worlds: the present, or the one in which world b came to a clash. */
  get until() { return this.found.clash?.cycle ?? this.history.cycle; }
  keys(world, cycle) { return this.history.keysAt(cycle); }

  /** Both worlds in the state before a cycle, as machines of engine E. That of world b only holds the state. */
  at(cycle) {
    const { visitor, history } = this, b = new Machine(history.image);
    visitor.put(this.states.findLast((s) => s.cycle <= cycle));
    visitor.to(cycle);
    if (visitor.clashed) throw new RangeError(`World b ends in cycle ${visitor.cycle}, before cycle ${cycle}`);
    b.restore({ ...visitor.snapshot(), reset: 0 });
    return { a: history.stateAt(cycle), b };
  }

  // ---- what differs first

  /** { wire, read, instruction, variable, variables, pixel } as in why/worlds.mjs. wire is { cycle, wires, nets, always }:
   *  the first cycle in which the output should have the other value, and the wires that differ then. cycle is null if
   *  there is none up to now; always says whether every cycle was looked at. And
   *    stop    { cycle, at, fault, why, value }: the broken chip has stopped in this cycle, at instruction `at`. See reasonOf
   *    clash   { cycle }: the gates do something in this cycle that depends on currents. World b ends there
   *    tone    { cycle }: the end of the first tick after which the tone generator has another tone, or the speaker another level
   *    moved   { a, b }: the end of the last tick in which each picture has changed, or null
   *    until   see above */
  firsts() {
    for (const _ of this.steps());
    const { found, until } = this;
    return { ...found, wire: this.wire, until };
  }

  /** Goes on to the present, tick by tick. Only what is new since the last call has to be worked out. */
  *steps() {
    const { history, broken, found, a } = this, end = history.cycle;
    if (!this.wire?.cycle) this.wire = yield* this.findWire(this.wire?.until ?? this.from, end);
    broken.put(this.now);
    while (a.cycle < end && !found.clash) {
      const from = a.cycle, last = endOfTick(from), next = Math.min(end, last > from ? last : last + TICK_CYCLES), before = [a, broken.chip].map(({ ram }) => ram.slice(0, SCREEN_BYTES / WORD));
      broken.to(next);
      if (broken.clashed) { found.clash = { cycle: broken.cycle }; this.lookInto(from, broken.cycle); return; }
      history.follow(a, next);
      [a, broken.chip].forEach(({ ram }, k) => { if (before[k].some((v, w) => v !== ram[w])) found.moved["ab"[k]] = next; });
      if (this.isNews()) {
        this.now = broken.snapshot();
        this.lookInto(from, next);
        broken.put(this.now);
      }
      if ((next - this.states.at(-1).cycle) >= SNAPSHOT_EVERY * TICK_CYCLES) this.states.push(broken.snapshot());
      yield;
    }
    this.now = broken.snapshot();
  }

  /** Does something differ now that did not differ at the end of any earlier tick? */
  isNews() {
    const { a, broken: { chip }, found } = this, { registers, memory, pixels } = amounts(a, chip);
    const state = registers + memory > 0 || FLIPFLOPS.some((name, i) => a[name] >>> 0 !== chip.state[i]);
    if (a.toneP !== chip.get("tone_p") || a.spk !== chip.get("spk")) found.tone ??= { cycle: a.cycle };
    const mayPart = found.read && !found.instruction && this.watched++ < WATCHED;
    return mayPart || (state && !found.read) || (pixels > 0 && !found.pixel) || (chip.get("halted") !== a.halted && !found.stop) || (memory > 0 && !found.variable && this.variablesOf(a.ram, chip.ram).length > 0);
  }

  /** The first cycle, from a cycle on, in which the output would have the other value. Until then both worlds are the
   *  same, so the sound chip alone tells it. Asleep nothing moves but the counters. If the gate belongs to them, all
   *  cycles would have to be looked at, sixteen thousand in every tick. After a second of sleep that is given up. */
  *findWire(from, to) {
    const { sound, broken: { byGates }, history, change: { net, value } } = this;
    let asleep = 0;
    sound.put(history.stateAt(from));
    for (let steps = 1; sound.cycle < to; steps++) {
      if (steps % PIECE === 0) yield;
      sound.step();
      if (sound.chip.value(net) !== value) { const cycle = sound.cycle - 1, nets = this.netsAt(cycle); return { cycle, wires: nets.length, nets, always: true, until: to }; }
      if (sound.idles && (!byGates || ++asleep > SEARCHED)) sound.to(Math.min(to, Math.max(sound.cycle, endOfTick(sound.cycle))));
    }
    return { cycle: null, wires: 0, nets: [], always: asleep <= SEARCHED, until: to };
  }

  /** The two chips go through a stretch side by side. visit(cycle) hears of every cycle in which one of them works, or
   *  of really every one. */
  walk(from, to, visit, everyCycle = false) {
    const { sound, broken, history } = this;
    if (sound.cycle !== from || broken.cycle !== from) {
      broken.put(this.states.findLast((s) => s.cycle <= from));
      broken.to(from);
      sound.put(history.stateAt(from));
    }
    const step = () => { const { cycle } = sound; sound.step(); broken.step(); visit(cycle); }, both = [sound, broken];
    while (sound.cycle < to) {
      step();
      if (everyCycle || sound.cycle >= to || !both.every(({ idles }) => idles)) continue;
      // If one more cycle changes nothing, the next ones will not either, until there is a tick or a key.
      const before = both.map((player) => player.snapshot());
      step();
      if (!both.every((player, k) => onlyTimeMoved(before[k], player.snapshot()))) continue;
      const next = Math.min(to, Math.max(sound.cycle, endOfTick(sound.cycle)));
      for (const player of both) player.to(next);
    }
  }

  /** Something has begun to differ in this stretch: when, where, and by which instruction? */
  lookInto(from, to) {
    const { sound, broken, found, history } = this, [x, y] = [sound.chip, broken.chip], end = [history.stateAt(to).ram, this.at(to).b.ram];
    const places = [...(found.variable ? [] : this.variablesOf(...end)), ...(found.pixel ? [] : this.pixelsOf(...end))].map((place) => ({ ...place, cycle: null, was: null }));
    const look = ({ ram }, { word, shift, mask }) => (ram[word] >>> shift) & mask;
    let last = null;
    sound.cycle = null;                                // walk() must put both to the beginning
    const start = history.stateAt(from);
    for (const place of places) place.was = look(start, place);
    this.walk(from, to, (cycle) => {
      const [atA, atB] = [sound.at, broken.at], stopped = y.get("halted") === 1;
      found.read ??= this.isSame() ? null : { cycle, at: atA };
      if (atA !== atB && !found.instruction) found.instruction = { cycle: cycle - 1, at: last, a: x.get("halted") ? null : atA, b: stopped ? null : atB };
      if (stopped && !found.stop) found.stop = { cycle, at: atB, fault: y.get("fault") === 1, ...this.reasonOf() };
      for (const place of places) {
        const a = look(x, place), b = look(y, place), { was } = place;
        if (a === b) place.cycle = null; else if (place.cycle === null) Object.assign(place, { cycle, a, b, by: { a: a === was ? null : atA, b: b === was ? null : atB } });
        place.was = a === b ? a : was;
      }
      last = atA;
    }, broken.byGates);
    const began = places.filter(({ cycle }) => cycle !== null).sort((p, q) => p.cycle - q.cycle).map(({ word, shift, mask, was, ...place }) => place);
    if (!found.variable) { found.variables = began.filter(({ name }) => name); found.variable = found.variables[0] ?? null; }
    found.pixel ??= began.find(({ name }) => !name) ?? null;
  }
  /** Are both chips in the same state? */
  isSame() {
    const [x, y] = [this.sound.chip, this.broken.chip], same = (own, other) => own.every((word, i) => word === other[i]);
    return same(x.state, y.state) && same(x.regs, y.regs) && same(x.ram, y.ram);
  }

  /** Why has the broken chip stopped, in the cycle that is on the wires? { why, value }
   *    program       it went to an address where there is no program; value: the address
   *    instruction   it has read an instruction that does not exist; value: the word
   *    address       it wanted to use memory where there is none; value: the address
   *    jump          it wanted to go on between two instructions; value: the address
   *    end           the instruction ends a program
   *    nothing       by the rules of docs/ARCHITECTURE.md, section 2, nothing was wrong with it */
  reasonOf() {
    const { broken: { chip }, history: { image } } = this, pc = chip.bus("pc"), word = chip.bus("ir"), known = decode(word), sum = chip.bus("sum");
    if (pc >>> 2 >= image.rom.length) return { why: "program", value: pc };
    if (!known) return { why: "instruction", value: word };
    if (/^e(call|break)$/.test(known.name)) return { why: "end", value: 0 };
    const moves = /^(l|s)([bhw])u?$/.exec(known.name);
    if (moves && !this.isMemory(sum, { b: 1, h: 2, w: 4 }[moves[2]], moves[1] === "s")) return { why: "address", value: sum };
    const goal = known.name === "jalr" ? sum & ~1 : chip.bus("target");
    if ((/^jalr?$/.test(known.name) || (known.format === "B" && chip.bus("taken") & 1)) && goal & 3) return { why: "jump", value: goal >>> 0 };
    return { why: "nothing", value: 0 };
  }
  /** May a load or a store use this address? See docs/ARCHITECTURE.md, section 2. */
  isMemory(address, size, isStore) {
    if (address % size) return false;
    const area = address >>> 16, inArea = address & 0xFFFF;
    if (area === 2) return inArea < 0x1800;
    if (area === 1) return !isStore && inArea < 0x800;
    return area === 4 && size === WORD && (isStore ? inArea === 8 : inArea < 0xC);
  }

  // ---- how much differs

  /** How many wires between the gates differ in the cycle that is on them. */
  get wires() {
    const { isNet, sound: { chip: { words: a } }, broken: { chip: { words: b } } } = this;
    let n = 0;
    for (let w = 0; w < isNet.length; w++) { const x = (a[w] ^ b[w]) & isNet[w]; if (x) n += ones(x); }
    return n;
  }
  /** Which ones they are, in a cycle before which both worlds are equal. */
  netsAt(cycle) {
    const { sound, broken, table: { netWord } } = this, state = this.history.stateAt(cycle), nets = [];
    for (const player of [sound, broken]) { player.put(state); player.chip.settle(); }
    for (let n = 2; n < netWord.length; n++) if (sound.chip.value(n) !== broken.chip.value(n)) nets.push(n);
    return nets;
  }

  /** As in why/worlds.mjs: [{ cycle, after, wires, peak, registers, memory, pixels }]. */
  curve(origin) {
    const steps = this.curveSteps(origin);
    let step;
    while (!(step = steps.next()).done);
    return step.value;
  }
  *curveSteps(origin) {
    yield* this.steps();
    const { sound, broken, until } = this, span = until - origin, points = [];
    const moments = new Set(Array.from({ length: POINTS }, (_, k) => Math.round(span ** (k / (POINTS - 1)))));
    let from = origin, peak = 0;
    sound.cycle = null;
    for (const after of span > 0 ? moments : []) {
      const cycle = origin + after, start = startOfTick(cycle);
      if (start > from) { from = start; peak = 0; sound.cycle = null; }
      this.walk(sound.cycle ?? from, cycle, () => { peak = Math.max(peak, this.wires); });
      for (const { chip } of [sound, broken]) chip.settle();
      const { wires } = this;
      peak = Math.max(peak, wires);
      points.push({ cycle, after, wires, peak, ...amounts(sound.chip, broken.chip) });
      yield;
    }
    return points;
  }

  /** While the gate stays broken nothing is over, even if both worlds are equal at some moment. */
  reunion() { return null; }

  // ---- places in the memory

  /** The elements of global variables that differ, without the screen: { name, index, address, word, shift, mask }. */
  variablesOf(ramA, ramB) {
    const out = [];
    for (const { name, addr, elem, count, array } of this.program.globals) {
      if (addr < RAM_BASE + SCREEN_BYTES) continue;
      for (let index = 0; index < count; index++) {
        const address = addr + index * elem, at = address - RAM_BASE, word = at >>> 2, shift = 8 * (at & 3), mask = elem === WORD ? -1 : 2 ** (8 * elem) - 1;
        if (((ramA[word] ^ ramB[word]) >>> shift) & mask) out.push({ name, index: array ? index : null, address, word, shift, mask });
      }
    }
    return out;
  }
  /** The pixels that differ: { x, y, address, word, shift, mask }. */
  pixelsOf(ramA, ramB) {
    const out = [];
    for (let word = 0; word < SCREEN_BYTES / WORD; word++) {
      const differs = ramA[word] ^ ramB[word];
      for (let k = 0; differs && k < PIXELS_PER_WORD; k++) if ((differs >>> 2 * k) & 3) out.push({ x: word % WORDS_PER_LINE * PIXELS_PER_WORD + k, y: Math.floor(word / WORDS_PER_LINE), address: RAM_BASE + WORD * word + (k >> 2), word, shift: 2 * k, mask: 3 });
    }
    return out;
  }
}
