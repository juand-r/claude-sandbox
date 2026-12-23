// Colour on the chip that means something: the wires of an answer, the pixels of a key
// press, the difference between two worlds, a thin line through the places of a story.
//
// In the normal view colour belongs to the picture and to signals that change. As soon as
// anything else wants to speak, the chip goes grey (`grey`), and colour means only that.
//
//   marks.grey = 1                               0 normal, 1 no colour of its own; it changes softly
//   marks.set("answer", { colour: HAPPENED, nets, cells, transistors, lines, bits, rows, pads, strength });
//   marks.clear("answer")                        or marks.clear() for everything, the thread too
//   marks.wave("answer", { colour, steps: [{ nets }, { nets }, ...], seconds: 2 });
//                                                { progress 0 .. 1, starts, step, point, stop() }
//   marks.pixels({ owner, colours, lift })       owner: for every pixel a place in colours, or -1
//   marks.differ({ nets, lines, bits })          two worlds; null to end it
//   marks.thread([{ place }, ...], 0)            a line through places, stops numbered from 1; the second one is
//                                                the number of the current stop, or null; with { joined: false }
//                                                as the third there are only the numbers. marks.thread(null) ends it
//   marks.thread.current = 1                     another stop is the current one
//   marks.thread.on = (index) => ...             what a click on a number does
//   marks.numbersOf(names)                       names of wires -> { nets, lines, bits, unknown }
//
// nets: numbers of chip.nets; cells: numbers of chip.cells; transistors: numbers of
// chip.transistors; lines: places in the table of lines (data.js: block * LINES_W + LINES.x + k);
// bits: numbers of RAM cells, 256 * row + column; rows: instruction numbers, address / 4;
// pads: names of chip.pads; place: as in Places.resolve.
//
// How it works. Every group, every step of a wave and every owner of pixels has an ink: a colour
// with a strength. Textures say which net, line, bit or pixel has which ink. So to mark a wire
// is to write one number, and to let a wave run is to change a few inks. The shapes that are drawn
// on top of the chip, so that a thin wire can be seen from far away, come from wiring.js.
import { LINES, LINES_W } from "./data.js";
import { MARK, linear } from "./look.js";
import { SCREEN_H, SCREEN_W } from "./places.js";
import { INK, INKS_H, INKS_W } from "./renderer.js";
import { CURVE, LAMP_COLOUR } from "./shaders.js";
import { PIECE, Wiring } from "./wiring.js";

export const HAPPENED = "#f8b56a", OTHERWISE = "#63d3d2";      // the two inks of the page, as in style.css
const FADE = 0.2;                        // seconds in which the grey and a group come and go
const NET = 0, LINE = 1, BIT = 2, OWN = 3, BRANCH = 4, SPOT = 8;      // kinds of marked shapes, as in MARK_VS
const RAM_COLUMNS = 256;
const DIMMED = 0.26;                     // light that the other owners keep while one is lifted out
const LEAVING = 0.3, AGES = 6;           // two worlds: seconds in which a wire fades that no longer differs, and in how many steps
const MANY = 2000;                       // with more marked things than that the labels no longer care for them

// A wave. Its time is counted in units, so that it fits into 16 bits; the rest is for branches that go on after the end.
const UNITS = 60000, LATEST = 65535;
const FRONT = 2.5, COOLING = 0.22;       // brightness of the front above that of the wire, and seconds in which it fades
const HOP = 1, REACH = 500;              // share of the time for one gate; a wire of REACH lambda takes as long, one of 4 times the length twice as long
const SIDE_BRANCH = 0.3;                 // strength of the parts of a wire that do not lead to the next gate

/** The light in the scene that comes out of the final pass as this colour: its tone curve backwards. */
function lightFor(hex) {
  const [a, b] = CURVE;
  return linear(hex).map((y, i) => { const k = 1 - b * y; return (Math.sqrt(k * k + 4 * a * y) - k) / (2 * a) / LAMP_COLOUR[i]; });
}

export class Marks {
  constructor({ chip, renderer, places, labels }) {
    Object.assign(this, { chip, renderer, places, labels, grey: 0, shown: 0, clock: 0, changed: false, worlds: null, owners: null, crowd: 0 });
    const size = ({ w, h }) => new Uint16Array(w * h), { nets, lines, bits, owners } = renderer.marks;
    this.numbers = { nets: size(nets), lines: size(lines), bits: size(bits), owners: size(owners) };
    this.inks = new Float32Array(INK * INKS_W * INKS_H);
    this.trail = { nets: new Uint8Array(chip.nets.length), lines: new Uint8Array(this.numbers.lines.length), bits: new Uint8Array(this.numbers.bits.length) };      // see follow
    this.trailing = false;
    this.groups = new Map();             // name -> group: { strength, parts: [{ colour, things, runs }], wave }
    this.leaving = [];                   // groups that have been taken away and still fade
    this.wiring = new Wiring(chip);
    this.rowOf = new Map(chip.macros.map((m, row) => [m.name, row]));
    this.thread = Object.assign((stops, current = null, { joined = true } = {}) => labels.thread.set((stops ?? []).map(({ place }) => places.resolve(place)), current, joined), { on: null });
    Object.defineProperty(this.thread, "current", { get: () => labels.thread.current, set: (index) => { labels.thread.current = index; } });
  }

  get calm() { return this.labels.camera.calm; }

  // -- what others call ----------------------------------------------------------------

  set(name, { colour, strength = 1, ...things }) { this.replace(name, { strength, parts: [{ colour, things, rects: this.rectsOf(things) }], wave: null }); }

  clear(name = null) {
    for (const key of name === null ? [...this.groups.keys()] : [name]) this.replace(key, null);
    if (name === null) { this.differ(null); this.pixels(null); this.thread([]); }
  }

  /** Lights up the steps one after the other: in each step the gates and other things first, then the signal
   *  runs along the nets to the gates of the next step. What it returns: progress, 0 .. 1; starts, when each step
   *  begins, on the same scale; step, the number of the step that runs; point, where the front is on the die;
   *  stop(), which takes the wave away. Afterwards everything stays lit until it is cleared. */
  wave(name, { colour, steps, seconds, strength = 1 }) {
    if (!steps.length) throw new Error("A wave needs at least one step");
    const { parts, starts } = this.plan(steps), marks = this, begin = this.clock;
    const time = () => (marks.calm ? Infinity : ((marks.clock - begin) / seconds) * UNITS), now = () => Math.min(UNITS, time());
    const group = { strength, parts: parts.map((p) => ({ ...p, colour })), wave: { time, cooling: UNITS * COOLING / seconds, over: false } };
    this.replace(name, group);
    group.fade = 1;                                // the steps come one by one, so the group itself is there at once
    return {
      starts: starts.map((t) => t / UNITS),
      get progress() { return now() / UNITS; },
      get step() { return starts.findLastIndex((t) => t <= now()); },
      get point() { return marks.frontOf(parts[this.step], now()); },
      stop() { if (marks.groups.get(name) === group) marks.clear(name); },
    };
  }

  /** owner: for every pixel of the screen the place of its colour in `colours`, or -1.
   *  lift: this one stays as it is and the others step back. null ends it. */
  pixels(owners) {
    if (owners && owners.owner.length !== SCREEN_W * SCREEN_H) throw new Error(`Owners for ${owners.owner.length} pixels, but the screen has ${SCREEN_W * SCREEN_H}`);
    if (!owners && !this.owners) return;
    // The colours come and go softly, and so does the light of all others when one is lifted out.
    if (owners) this.owners = { ...owners, light: this.owners?.light ?? [], shown: this.owners?.shown ?? 0, goal: 1 }; else this.owners.goal = 0;
    this.changed = true;
  }

  /** Two worlds: 0 the same, 1 high only in the first, 2 high only in the second, for every net,
   *  line and bit of the page. null ends it. */
  differ(worlds) {
    const sizes = { nets: this.chip.nets.length, lines: this.numbers.lines.length, bits: this.numbers.bits.length };
    for (const k in worlds) if (worlds[k].length !== sizes[k]) throw new Error(`The two worlds have ${worlds[k].length} ${k}, the page has ${sizes[k]}`);
    this.worlds = worlds;
  }

  /** What the page shows for names of engine T, why/ or build/. `unknown` has the names that it does not draw. */
  numbersOf(names) {
    const out = { nets: [], lines: [], bits: [], unknown: [] };
    for (const name of names) {
      const net = this.chip.netIndex.get(name);
      if (net !== undefined) { out.nets.push(net); continue; }
      const [, block, node, a, b] = /^(\w+)\.(\w+)\[(\d+)\](?:\[(\d+)\])?$/.exec(name) ?? [], row = this.rowOf.get(block);
      const base = row === undefined ? undefined : LINE_NAMES[this.chip.macros[row].bank === undefined ? "ram" : "rom"][node];
      if (base !== undefined) out.lines.push(row * LINES_W + base + Number(a));
      else if (row !== undefined && b !== undefined && (node === "q" || node === "qb")) out.bits.push(RAM_COLUMNS * a + Number(b));
      else out.unknown.push(name);
    }
    return out;
  }

  /** A click: true if it was on a number of the thread. */
  tap(x, y) {
    const stop = this.labels.thread.at(x, y);
    if (stop === null || !this.thread.on) return false;
    this.thread.on(stop);
    return true;
  }

  // -- every frame ---------------------------------------------------------------------

  /** Once per frame, before the chip is drawn. */
  frame(dt) {
    const near = this.calm ? 1 : 1 - Math.exp(-dt / FADE), ease = (v, goal) => (Math.abs(goal - v) < 0.004 ? goal : v + (goal - v) * near);
    this.clock += dt;
    this.renderer.grey = this.labels.grey = this.shown = ease(this.shown, this.grey);
    let moving = false;
    for (const g of [...this.groups.values(), ...this.leaving]) {
      if (g.fade !== g.goal) { g.fade = ease(g.fade, g.goal); moving = true; }
      if (g.wave && !g.wave.over) { moving = true; g.wave.over = g.wave.time() > LATEST + 8 * g.wave.cooling; }
    }
    const { owners } = this;
    if (owners) {
      const light = owners.colours.map((_, k) => ease(owners.light[k] ?? 1, (owners.lift ?? k) === k ? 1 : DIMMED));
      moving ||= owners.shown !== owners.goal || light.some((v, k) => v !== owners.light[k]);
      owners.light = light;
      owners.shown = ease(owners.shown, owners.goal);
      if (owners.shown === 0 && !owners.goal) { this.owners = null; this.changed = true; }
    }
    if (this.leaving.some((g) => g.fade === 0)) { this.leaving = this.leaving.filter((g) => g.fade > 0); this.changed = true; }
    if (this.worlds || this.trailing) this.changed = this.follow(dt) || this.changed;
    const alone = !this.used?.length;
    if (this.changed) this.build(); else if (moving) this.writeInks();
    this.renderer.crowd = alone ? this.crowd : ease(this.renderer.crowd, this.crowd);
  }

  /** What differs between the two worlds, with its age: 0 is the same, else (world - 1) * (AGES + 1) + 1 + age. What
   *  begins to differ is there at once, what ends fades step by step, so that a wire that comes and goes does not flicker. */
  follow(dt) {
    const step = LEAVING / AGES, older = Math.floor(this.clock / step) - Math.floor((this.clock - dt) / step), slots = AGES + 1;
    let changed = false, any = false;
    for (const kind in this.trail) {
      const trail = this.trail[kind], now = this.worlds?.[kind];
      for (let i = 0; i < trail.length; i++) {
        const was = trail[i], world = now ? now[i] : 0;
        if (!world && !was) continue;
        const is = world ? (world - 1) * slots + 1 : (was - 1) % slots + older > AGES ? 0 : was + older;
        any ||= is > 0;
        if (is !== was) { trail[i] = is; changed = true; }
      }
    }
    this.trailing = any;
    return changed;
  }

  /** A group that takes the place of another one of the same name is as visible as that was, so that nothing blinks. */
  replace(name, group) {
    const old = this.groups.get(name);
    if (!old && !group) return;
    if (old) { this.groups.delete(name); old.goal = 0; this.leaving.push(old); }
    if (group) this.groups.set(name, Object.assign(group, { fade: old?.fade ?? 0, goal: 1 }));
    this.changed = true;
  }

  // -- waves -----------------------------------------------------------------------------

  /** When the front of a wave gets where. Each step lasts until the signal has reached the next gate. */
  plan(steps) {
    const { wiring, places, chip } = this, inside = ([a, b, c, d]) => [a + 2, b + 2, c - 2, d - 2];       // a wire that only touches the edge of a gate does not belong to it
    const gatesOf = (step) => [...(step?.cells ?? []), ...(step?.nets ?? []).map((n) => wiring.driver[n]).filter((i) => i >= 0)];
    let here = null;                               // where the signal has got to, as a rectangle
    const legs = steps.map((step, k) => {
      const next = new Set(gatesOf(steps[k + 1])), rects = this.rectsOf(step);
      if (rects.length) here = rects[0];
      const runs = (step.nets ?? []).map((net) => {
        const source = wiring.sourceOf(net).map(inside), to = (wiring.readers.get(net) ?? []).filter((i) => next.has(i)).map((i) => ({ rect: inside(places.cellRect(i)) }));
        return { net, first: wiring.start[net], ...wiring.run(net, source.length ? source : here ? [here] : [], to), leads: to.length > 0 };
      });
      const main = runs.find((r) => r.leads) ?? runs[0];
      if (main) here = [...main.end, ...main.end];
      return { things: step, rects, runs, far: main ? Math.max(...runs.filter((r) => r.leads === main.leads).map((r) => r.far)) : 0, at: rects.length ? centre(rects[0]) : null };
    });
    const weights = legs.map(({ far }) => HOP + Math.sqrt(far / REACH)), all = weights.reduce((s, w) => s + w, 0), starts = [];
    let t = 0;
    const parts = legs.map((leg, k) => {
      const start = t, end = t += (weights[k] / all) * UNITS, wait = ((end - start) * HOP * 0.3) / weights[k];      // the gate first, then its wire
      starts.push(start);
      return { ...leg, start, end, from: start + wait, slope: leg.far > 0 ? (end - start - wait) / leg.far : 0 };
    });
    if (chip.nets.length > LATEST) throw new Error("Too many nets for a wave");
    return { parts, starts };
  }

  /** The point of the die where the front of a wave is during one of its steps. */
  frontOf({ runs, from, slope, at }, time) {
    const main = runs.find((r) => r.leads) ?? runs[0];
    if (!main) return at;
    const gone = slope > 0 ? Math.max(0, (time - from) / slope) : Infinity;
    let point = main.path[0].from;
    for (const p of main.path) {
      const long = Math.abs(p.to[0] - p.from[0]) + Math.abs(p.to[1] - p.from[1]), share = long > 0 ? Math.min(1, Math.max(0, (gone - p.at) / long)) : 1;
      if (gone < p.at) break;
      point = [0, 1].map((v) => p.from[v] + (p.to[v] - p.from[v]) * share);
    }
    return point;
  }

  // -- textures and shapes -------------------------------------------------------------

  /** The rectangles of all things of a group that are not wires. What does not exist is said here, to whoever asked for it. */
  rectsOf({ nets = [], lines = [], bits = [], cells = [], transistors = [], rows = [], pads = [] }) {
    const { places, wiring, chip, numbers } = this;
    for (const [what, list, end] of [["wire", nets, chip.nets.length], ["line", lines, numbers.lines.length], ["bit", bits, numbers.bits.length], ["gate", cells, chip.cells.count], ["transistor", transistors, chip.transistors.count]])
      for (const n of list) if (!(n >= 0 && n < end)) throw new Error(`There is no ${what} number ${n}`);
    for (const n of nets) if (n < 2) throw new Error("The supply wires are everywhere and cannot be marked");
    return [...Array.from(cells, (i) => places.cellRect(i)), ...Array.from(transistors, (i) => wiring.transistor(i)).flat(), ...Array.from(rows, (i) => places.instruction(i)), ...Array.from(pads, (name) => places.resolve({ pad: name }))];
  }

  build() {
    this.changed = false;
    const { numbers, wiring, places, renderer } = this, shapes = this.shapes ??= new Shapes(), { ram } = places;
    for (const k in numbers) numbers[k].fill(0);
    shapes.clear();
    this.used = [];                                // what each ink is made of; number 1 comes first
    const ink = (...parts) => { this.used.push(...parts); if (this.used.length >= INKS_W * INKS_H) throw new Error(`More than ${INKS_W * INKS_H - 1} inks at once`); return this.used.length - parts.length + 1; };
    const line = (at, number) => {
      if (!numbers.lines[at]) for (const [a, b, c, d] of wiring.lineBoxes(at)) shapes.add("lines", a, b, c, d, at, LINE);
      numbers.lines[at] = number;
    };
    const net = (n, number) => {
      for (const at of wiring.linesOf.get(n) ?? []) line(at, number);
      const isNew = !numbers.nets[n];
      numbers.nets[n] = number;
      if (!isNew) return;
      const [a, b, c] = [wiring.start[n], wiring.large[n], wiring.start[n + 1]], o = 3 * n;
      shapes.copy("nets", wiring.pieces, a, b);
      shapes.copy("small", wiring.pieces, b, c);
      if (wiring.spot[o + 2] >= 0) shapes.add("spots", wiring.spot[o], wiring.spot[o + 1], wiring.spot[o + 2], 0, n, NET + SPOT);
    };
    const thing = ([a, b, c, d], number, kind = OWN, time = 0) => {
      shapes.add("things", a, b, c, d, number, kind, time);
      shapes.add("spots", (a + c) >> 1, (b + d) >> 1, Math.max(c - a, d - b), 0, number, kind + SPOT, time);
    };
    const bit = (n, number) => {
      if (!numbers.bits[n]) {
        const row = Math.floor(n / RAM_COLUMNS), [a, b, c, d] = places.arrayCell(ram, n % RAM_COLUMNS, row), [l, t, r, u] = row < SCREEN_H ? renderer.plate : [0, 0, c - a, d - b];      // on the screen only the stripe
        thing([a + l, b + t, a + r, b + u], n, BIT);
      }
      numbers.bits[n] = number;
    };

    for (const group of [...this.leaving, ...this.groups.values()]) for (const part of group.parts) {
      const main = { group, part, strength: 1 }, number = ink(main, { ...main, strength: SIDE_BRANCH }), { nets = [], lines = [], bits = [] } = part.things;
      if (part.runs) for (const run of part.runs) this.addRun(shapes, net, run, part, number); else for (const n of nets) net(n, number);
      for (const at of lines) line(at, number);
      for (const n of bits) bit(n, number);
      for (const rect of part.rects) thing(rect, number, OWN, part.start ?? 0);
    }
    if (this.trailing) {
      const number = [0], { nets, lines, bits } = this.trail;
      for (const colour of [HAPPENED, OTHERWISE]) for (let age = 0; age <= AGES; age++) number.push(ink({ colour, always: 1, strength: 1 - age / (AGES + 1) }));
      nets.forEach((t, n) => { if (t) net(n, number[t]); });
      lines.forEach((t, at) => { if (t) line(at, number[t]); });
      bits.forEach((t, n) => { if (t) bit(n, number[t]); });
    }
    if (this.owners) {
      const { owner, colours } = this.owners, number = colours.map((colour, owned) => ink({ colour, owned }));
      owner.forEach((who, p) => { if (who >= 0) { if (!(who in number)) throw new Error(`Pixel ${p} belongs to number ${who}, which has no colour`); numbers.owners[p] = number[who]; } });
    }
    renderer.owned = !!this.owners;
    renderer.split = numbers.bits.some((n) => n > 0);
    renderer.setMarks(numbers);
    const { data, sections, crowd, few } = shapes.finish(this.chip.die);
    renderer.setMarkShapes(data, sections);
    this.crowd = crowd;
    this.labels.marked = few;
    this.writeInks();
  }

  /** The pieces of a net in a wave: each with the time at which the front gets there. The way to the next
   *  gate is drawn once more, above the rest, which is paler. */
  addRun(shapes, net, { net: n, first, at, entry, path, leads }, { from, slope }, number) {
    net(n, number);                                // near by the wire has the colour as a whole
    const { wiring } = this, time = (way) => Math.min(LATEST, Math.round(from + way * slope));
    const stamp = (section, a, b) => shapes.patch(section, b - a, (data, o, k) => { const i = a - first + k; if (leads) data[o + 5] = NET + BRANCH; data[o + 6] = time(at[i]); data[o + 7] = entry[i]; });
    stamp("nets", first, wiring.large[n]);
    stamp("small", wiring.large[n], wiring.start[n + 1]);
    if (leads) for (const p of path) shapes.add("lines", ...p.rect, n, NET, time(p.at), p.entry);
  }

  writeInks() {
    const { inks } = this;
    this.used.forEach(({ colour, group, part, owned, strength = 1, always = 0 }, k) => {
      const wave = group?.wave, time = wave?.over === false ? wave.time() : Infinity;
      const level = time === Infinity ? 1 : Math.min(1, Math.max(0, (time - part.start) / (part.end - part.start)));
      const light = lightFor(colour ?? part.colour);
      if (owned !== undefined) { strength = this.owners.shown; for (let c = 0; c < 3; c++) light[c] *= this.owners.light[owned]; }
      inks.set([...light, strength * (group ? group.strength * group.fade : 1), level, always, Math.min(time, 1e9), time === Infinity ? 0 : part.slope, wave?.cooling ? 1 / wave.cooling : 1, time === Infinity ? 0 : FRONT, 0, 0], INK * (k + 1));
    });
    this.renderer.setMarks({ inks });
  }
}

const centre = ([a, b, c, d]) => [(a + c) / 2, (b + d) / 2];

/** Where the lines of a memory block begin in the table of lines, by the names of the nets. */
const LINE_NAMES = { rom: { r: LINES.row, bl: LINES.colA }, ram: { r: LINES.row, rn: LINES.row, wl: LINES.row, bl: LINES.colA, blb: LINES.colB, x: LINES.colB } };

/** The marked shapes in the format of MARK_VS, section by section in the order in which they are painted. */
class Shapes {
  constructor() { this.sections = Object.fromEntries(["nets", "lines", "things", "spots", "small"].map((name) => [name, { data: new Int16Array(PIECE * 1024), n: 0 }])); }
  clear() { for (const name in this.sections) this.sections[name].n = 0; }
  room(section, more) {
    if (PIECE * (section.n + more) <= section.data.length) return;
    const data = new Int16Array(Math.max(2 * section.data.length, PIECE * (section.n + more)));
    data.set(section.data);
    section.data = data;
  }
  add(name, a, b, c, d, number, kind, time = 0, entry = 0) {
    const s = this.sections[name];
    this.room(s, 1);
    const { data } = s, o = PIECE * s.n++;
    data[o] = a; data[o + 1] = b; data[o + 2] = c; data[o + 3] = d; data[o + 4] = number; data[o + 5] = kind; data[o + 6] = time; data[o + 7] = entry;
  }
  copy(name, pieces, first, last) {
    const s = this.sections[name];
    this.room(s, last - first);
    s.data.set(pieces.subarray(PIECE * first, PIECE * last), PIECE * s.n);
    s.n += last - first;
  }
  /** Changes the shapes that were added last. */
  patch(name, count, change) { const { data, n } = this.sections[name]; for (let k = 0; k < count; k++) change(data, PIECE * (n - count + k), k); }

  /** Every spot learns how many there are in the square around it. */
  countCompany() {
    const { data, n } = this.sections.spots, counts = new Map(), key = (x, y) => Math.floor(y / NEIGHBOURHOOD) * 1024 + Math.floor(x / NEIGHBOURHOOD);
    for (let o = 0; o < PIECE * n; o += PIECE) { const k = key(data[o], data[o + 1]); counts.set(k, (counts.get(k) ?? 0) + 1); }
    for (let o = 0; o < PIECE * n; o += PIECE) {
      const k = key(data[o], data[o + 1]);
      let sum = 0;
      for (const row of [-1024, 0, 1024]) for (const column of [-1, 0, 1]) sum += counts.get(k + row + column) ?? 0;
      data[o + 3] = Math.min(sum, 1000);
    }
  }

  /** All in one buffer; where each section begins; how full the chip is of marks, 0 .. 1; and, if there are only
   *  a few things, the squares around them. */
  finish(die) {
    this.countCompany();
    const total = Object.values(this.sections).reduce((s, { n }) => s + n, 0), all = new Int16Array(PIECE * Math.max(1, total)), where = {};
    let at = 0, area = 0;
    for (const [name, { data, n }] of Object.entries(this.sections)) {
      all.set(data.subarray(0, PIECE * n), PIECE * at);
      where[name] = [at, n];
      at += n;
      if (name !== "spots" && name !== "small") for (let o = 0; o < PIECE * n; o += PIECE) area += Math.max(THIN, data[o + 2] - data[o]) * Math.max(THIN, data[o + 3] - data[o + 1]);
    }
    const share = area / (die.w * die.h);
    const { data, n } = this.sections.spots, few = n > MANY ? [] : Array.from({ length: n }, (_, k) => { const [x, y, size] = data.subarray(PIECE * k), h = size / 2; return [x - h, y - h, x + h, y + h]; });
    return { data: all, sections: where, crowd: Math.min(1, Math.max(0, Math.log(share / LONELY) / Math.log(CROWDED / LONELY))), few };
  }
}
const THIN = 23;                         // lambda; so wide a marked wire looks from far away, where it is MARK.least pixels wide
const NEIGHBOURHOOD = 100;               // lambda; a spot counts the others in 3 x 3 squares of this size
const LONELY = 0.002, CROWDED = 0.25;    // share of the die: one or two long wires; so many that no one can be followed
