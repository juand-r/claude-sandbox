// Colour on the chip that means something: the wires of an answer, the pixels of a key
// press, the difference between two worlds, a thin line through the places of a story.
//
// In the normal view colour belongs to the picture and to signals that change. As soon as
// anything else wants to speak, the chip goes grey (`grey`), and colour means only that.
//
//   marks.grey = 1                                    0 normal, 1 no colour of its own; it changes softly
//   marks.set("answer", { colour: "#f8b56a", nets, cells, transistors, lines, bits, rows, pads, strength });
//   marks.clear("answer")                             or marks.clear() for everything
//   marks.wave("answer", { colour, steps: [{ nets }, { nets }, ...], seconds: 2 });   { progress, stop() }
//   marks.pixels({ owner, colours, lift })            owner: for every pixel a place in colours, or -1
//   marks.differ({ nets, lines, bits })               two worlds; null to end it
//   marks.thread([{ place, label }, ...], 0)          a line through places, stops numbered from 1; with { joined: false } only the numbers
//   marks.thread.on = (index) => ...                  what a click on a number does
//   marks.numbersOf(names)                            names of wires -> { nets, lines, bits, unknown }
//
// nets: numbers of chip.nets; cells: numbers of chip.cells; transistors: numbers of
// chip.transistors; lines: places in the table of lines (data.js: block * LINES_W + LINES.x + k);
// bits: numbers of RAM cells, 256 * row + column; rows: instruction numbers, address / 4;
// pads: names of chip.pads; place: as in Places.resolve.
//
// How it works: every group, every step of a wave, every owner of pixels has an ink, that is a
// colour with a strength. Textures say which net, line, bit or pixel has which ink. So marking
// a wire is writing one number, and letting a wave run is changing the strength of a few inks.
import { LINES, LINES_W } from "./data.js";
import { linear } from "./look.js";
import { INKS_H, INKS_W, MARK_STRIDE, ROLES } from "./renderer.js";
import { CURVE, LAMP_COLOUR } from "./shaders.js";

export const HAPPENED = "#f8b56a", OTHER_WORLD = "#63d3d2";        // the two inks of the page, as in style.css
const FADE = 0.2;                                // seconds in which the grey and a group come and go
const NET = 0, LINE = 1, BIT = 2, INK = 3;       // what the number of a marked shape means, as in MARK_VS
const TINY = 6;                                  // lambda; contacts and vias, not needed from far away
const WIRE = /^(poly|m\d)$/;
const FRONT = 2.2;                               // how much brighter the front of a wave is than its tail
const COOLING = 0.35;                            // seconds in which the front becomes tail
const RAM_COLUMNS = 256, SCREEN_W = 128, SCREEN_H = 144;

/** The light in the scene that comes out of the final pass as this colour: its tone curve backwards. */
function lightFor(hex) {
  const [a, b] = CURVE;
  return linear(hex).map((y, i) => { const k = 1 - b * y; return (Math.sqrt(k * k + 4 * a * y) - k) / (2 * a) / LAMP_COLOUR[i]; });
}

export class Marks {
  constructor({ chip, renderer, places, labels }) {
    Object.assign(this, { chip, renderer, places, labels, grey: 0, shown: 0, clock: 0, changed: false });
    const size = ({ w, h }) => new Uint16Array(w * h), { inks, nets, lines, bits, owners } = renderer.marks;
    this.numbers = { nets: size(nets), lines: size(lines), bits: size(bits), owners: size(owners) };
    this.inks = new Float32Array(inks.w * inks.h * 4);
    this.groups = new Map();                     // name -> group; a wave is a group with several parts
    this.leaving = [];                           // groups that have been taken away and still fade
    this.worlds = null;
    this.owners = null;
    this.boxes = new Map();                      // line of a memory block -> its rectangles
    this.linesOf = new Map();                    // net -> the lines by which it goes on inside memory blocks
    for (const [net, at] of chip.macroPins) this.linesOf.set(net, [...(this.linesOf.get(net) ?? []), at]);
    this.thread = Object.assign((stops, current = null, { joined = true } = {}) => { labels.thread = stops?.length ? { stops: stops.map(({ place, label }) => ({ rect: places.resolve(place), label })), current, joined } : null; }, { on: null });
  }

  get calm() { return this.labels.camera.calm; }

  // -- what others call ----------------------------------------------------------------

  set(name, { colour, strength = 1, ...things }) { this.replace(name, { strength, parts: [{ colour, things, heat: 0, level: 1 }], wave: null }); }

  clear(name = null) {
    for (const key of name === null ? [...this.groups.keys()] : [name]) this.replace(key, null);
    if (name === null) { this.differ(null); this.pixels(null); this.thread(null); }
  }

  /** Lights up the steps one after the other. Returns { progress: 0 .. 1, stop() }. */
  wave(name, { colour, steps, seconds, strength = 1 }) {
    const wave = { start: this.clock, seconds, get progress() { return this.done; }, done: 0 };
    const group = { strength, parts: steps.map((things) => ({ colour, things, heat: 0, level: 0 })), wave };
    this.replace(name, group);
    group.fade = 1;                              // the steps come one by one, so the group is there at once
    wave.stop = () => { if (this.groups.get(name) === group) this.clear(name); };
    return wave;
  }

  /** owner: for every pixel of the screen the place of its colour in `colours`, or -1.
   *  lift: this one is brighter than the others. null ends it. */
  pixels(owners) {
    if (owners && owners.owner.length !== SCREEN_W * SCREEN_H) throw new Error(`Owners for ${owners.owner.length} pixels, but the screen has ${SCREEN_W * SCREEN_H}`);
    this.owners = owners;
    this.changed = true;
  }

  /** Two worlds: 0 the same, 1 high only in the first, 2 high only in the second, for every net,
   *  line and bit of the page. null ends it. */
  differ(worlds) {
    if (worlds) for (const [k, n] of [["nets", this.chip.nets.length], ["lines", this.numbers.lines.length], ["bits", this.numbers.bits.length]])
      if (worlds[k] && worlds[k].length !== n) throw new Error(`The two worlds have ${worlds[k].length} ${k}, the page has ${n}`);
    if (!worlds && !this.worlds) return;
    this.worlds = worlds;
    this.changed = true;
  }

  /** What the page shows for names of engine T, why/ or build/. `unknown` has the names that it does not draw. */
  numbersOf(names) {
    const out = { nets: [], lines: [], bits: [], unknown: [] };
    for (const name of names) {
      const net = this.chip.netIndex.get(name);
      if (net !== undefined) { out.nets.push(net); continue; }
      const [, block, node, a, b] = /^(\w+)\.(\w+)\[(\d+)\](?:\[(\d+)\])?$/.exec(name) ?? [];
      const row = this.chip.macros.findIndex((m) => m.name === block), base = row < 0 ? undefined : LINE_BASE[this.chip.macros[row].kind === "ram" ? "ram" : "rom"][node];
      if (base !== undefined) out.lines.push(row * LINES_W + base + Number(a));
      else if (row >= 0 && b !== undefined && (node === "q" || node === "qb")) out.bits.push(RAM_COLUMNS * a + Number(b));
      else out.unknown.push(name);
    }
    return out;
  }

  /** A click: true if it was on a number of the thread. */
  tap(x, y) {
    const stop = this.labels.stopAt(x, y);
    if (stop === null || !this.thread.on) return false;
    this.thread.on(stop);
    return true;
  }

  // -- every frame ---------------------------------------------------------------------

  /** Once per frame, before the chip is drawn. */
  frame(dt) {
    const near = this.calm ? 1 : 1 - Math.exp(-dt / FADE);
    this.clock += dt;
    this.shown += (this.grey - this.shown) * near;
    if (Math.abs(this.grey - this.shown) < 0.002) this.shown = this.grey;
    this.renderer.grey = this.shown;
    let moving = false;
    for (const g of [...this.groups.values(), ...this.leaving]) {
      if (g.fade !== g.goal) { g.fade += (g.goal - g.fade) * near; if (Math.abs(g.goal - g.fade) < 0.004) g.fade = g.goal; moving = true; }
      if (g.wave && g.wave.done < 2) { this.run(g); moving = true; }
    }
    if (this.leaving.some((g) => g.fade === 0)) { this.leaving = this.leaving.filter((g) => g.fade > 0); this.changed = true; }
    if (this.changed) this.build();
    else if (moving) this.writeInks();
  }

  replace(name, group) {
    const old = this.groups.get(name);
    if (old) { this.groups.delete(name); old.goal = 0; this.leaving.push(old); }
    if (group) this.groups.set(name, Object.assign(group, { fade: old?.fade ?? 0, goal: 1 }));
    if (old || group) this.changed = true;
  }

  /** Where the front of a wave is now. */
  run({ parts, wave }) {
    const { seconds, start } = wave, at = this.calm ? Infinity : this.clock - start, each = seconds / parts.length;
    parts.forEach((part, k) => {
      const since = at - k * each;
      part.level = Math.min(1, Math.max(0, since / Math.min(each, 0.12)));
      part.heat = since > 0 ? FRONT * Math.exp(-since / COOLING) : 0;
    });
    wave.done = Math.min(1, at / seconds);
    if (at > seconds + 6 * COOLING) { for (const part of parts) part.heat = 0; wave.done = 1; wave.ended = true; }
  }

  // -- textures and shapes -------------------------------------------------------------

  build() {
    this.changed = false;
    const { nets, lines, bits, owners } = this.numbers, shapes = new Shapes(), seen = [new Set(), new Set(), new Set()];
    for (const list of [nets, lines, bits, owners]) list.fill(0);
    this.used = [];                              // ink number - 1 -> function that writes it
    const ink = (part) => { this.used.push(part); if (this.used.length >= INKS_W * INKS_H) throw new Error(`More than ${INKS_W * INKS_H - 1} inks at once`); return this.used.length; };
    const once = (kind, n) => !seen[kind].has(n) && seen[kind].add(n);
    const mark = {
      line: (at, number) => { lines[at] = number; if (once(LINE, at)) for (const r of this.lineBoxes(at)) shapes.add(r, at, LINE); },
      net: (n, number) => {
        nets[n] = number;
        for (const at of this.linesOf.get(n) ?? []) mark.line(at, number);
        if (once(NET, n)) this.addNet(shapes, n);
      },
      bit: (n, number) => { bits[n] = number; if (once(BIT, n)) shapes.add(this.places.arrayCell(this.places.ram, n % RAM_COLUMNS, Math.floor(n / RAM_COLUMNS)), n, BIT); },
    };
    for (const group of [...this.leaving, ...this.groups.values()]) for (const part of group.parts) {
      const number = ink({ colour: part.colour, always: 0, get strength() { return group.strength * group.fade * part.level; }, get heat() { return part.heat; } });
      const { nets = [], cells = [], transistors = [], lines = [], bits = [], rows = [], pads = [] } = part.things;
      for (const n of nets) mark.net(n, number);
      for (const at of lines) mark.line(at, number);
      for (const n of bits) mark.bit(n, number);
      for (const i of cells) shapes.add(this.places.cellRect(i), number, INK);
      for (const i of transistors) shapes.add(this.transistorBox(i), number, INK);
      for (const i of rows) shapes.add(this.places.instruction(i), number, INK);
      for (const name of pads) shapes.add(this.places.resolve({ pad: name }), number, INK);
    }
    if (this.worlds) {
      const number = [0, ...[HAPPENED, OTHER_WORLD].map((colour) => ink({ colour, always: 1, strength: 1, heat: 0 }))], { worlds } = this;
      worlds.nets?.forEach((w, n) => { if (w) mark.net(n, number[w]); });
      worlds.lines?.forEach((w, at) => { if (w) mark.line(at, number[w]); });
      worlds.bits?.forEach((w, n) => { if (w) mark.bit(n, number[w]); });
    }
    this.renderer.owned = !!this.owners;
    if (this.owners) {
      const { owner, colours, lift = null } = this.owners, number = colours.map((colour, k) => ink({ colour, always: 0, strength: lift === null || lift === k ? 1 : 0.35, heat: 0 }));
      owner.forEach((who, p) => { if (who >= 0) { if (!(who in number)) throw new Error(`Pixel ${p} belongs to number ${who}, which has no colour`); owners[p] = number[who]; } });
    }
    this.renderer.setMarks({ nets, lines, bits, owners });
    this.renderer.setMarkShapes(...shapes.finish());
    this.writeInks();
  }

  writeInks() {
    this.used.forEach(({ colour, strength, heat, always }, k) => this.inks.set([...lightFor(colour), strength, heat, always, 0, 0], 8 * (k + 1)));
    this.renderer.setMarks({ inks: this.inks });
  }

  addNet(shapes, n) {
    if (n < 2) throw new Error("The supply wires are everywhere and cannot be marked");
    const { rects, layerNames } = this.chip;
    for (const i of this.chip.netRects(n)) if (layerNames[rects.layerOf[i]] !== "nwell") shapes.add([rects.x0[i], rects.y0[i], rects.x1[i], rects.y1[i]], n, NET);
  }

  /** The rectangles of a line inside a memory block; pieces that touch are one. */
  lineBoxes(at) {
    const known = this.boxes.get(at);
    if (known) return known;
    const row = Math.floor(at / LINES_W), texel = at % LINES_W, pieces = [];
    for (const a of this.chip.arrays) if (a.row === row && !a.when && a.template !== "ram_plate") for (const [layer, x0, y0, x1, y1, role] of this.chip.templates[a.template].rects) {
      const [source, base, stepI, stepJ, mod, div] = ROLES[role] ?? [0];
      if (source < 5 || !WIRE.test(layer)) continue;
      const cell = (i, j) => pieces.push(this.placed(a, [x0, y0, x1, y1], i, j));
      for (let i = 0; i < a.nx; i++) {
        const first = base + Math.floor((mod ? i % mod : i) / Math.max(1, div ?? 0)) * (stepI ?? 0);
        if (stepJ) { const j = (texel - first) / stepJ; if (Number.isInteger(j) && j >= 0 && j < a.ny) cell(i, j); }
        else if (first === texel) for (let j = 0; j < a.ny; j++) cell(i, j);
      }
    }
    const boxes = joined(joined(pieces, 0), 1);
    this.boxes.set(at, boxes);
    return boxes;
  }

  /** A rectangle of a template in cell (i, j) of its array, on the die. */
  placed(a, [x0, y0, x1, y1], i, j) {
    const turned = (mode, k) => mode === 3 || mode === (k & 1 ? 1 : 2);
    if (turned(a.flips[0], i)) [x0, x1] = [a.w - x1, a.w - x0];
    if (turned(a.flips[1], j)) [y0, y1] = [a.h - y1, a.h - y0];
    const x = a.x + i * a.dx, y = a.y + j * a.dy;
    return [x + x0, y + y0, x + x1, y + y1];
  }

  transistorBox(i) {
    const { x0, y0, x1, y1 } = this.chip.transistors, r = 5;        // lambda; the contacts of source and drain beside the gate
    return [x0[i] - r, y0[i], x1[i] + r, y1[i]];
  }
}

/** Where the lines of a memory block begin in the table of lines, by the names of the nets. */
const LINE_BASE = { rom: { r: LINES.row, bl: LINES.colA }, ram: { r: LINES.row, rn: LINES.row, wl: LINES.row, bl: LINES.colA, blb: LINES.colB, x: LINES.colB } };

/** Rectangles of the same width in one direction (k = 0: beside each other, 1: above each other) that touch become one. */
function joined(rects, k) {
  const [lo, hi, side, side2] = [k, k + 2, 1 - k, 3 - k];
  const list = rects.slice().sort((a, b) => a[side] - b[side] || a[side2] - b[side2] || a[lo] - b[lo]), out = [];
  for (const r of list) {
    const last = out.at(-1);
    if (last && last[side] === r[side] && last[side2] === r[side2] && r[lo] <= last[hi]) last[hi] = Math.max(last[hi], r[hi]); else out.push(r.slice());
  }
  return out;
}

/** The list of marked shapes for the renderer: large ones first, then contacts and vias. */
class Shapes {
  constructor() { this.large = []; this.small = []; }
  add([x0, y0, x1, y1], number, kind) { (kind !== INK && Math.max(x1 - x0, y1 - y0) <= TINY ? this.small : this.large).push(x0, y0, x1, y1, number, kind); }
  finish() {
    const count = (this.large.length + this.small.length) / 6, data = new ArrayBuffer(Math.max(1, count) * MARK_STRIDE), s = new Int16Array(data), u = new Uint16Array(data);
    let i = 0;
    for (const list of [this.large, this.small]) for (let k = 0; k < list.length; k += 6, i += 8) {
      s[i] = list[k]; s[i + 1] = list[k + 1]; s[i + 2] = list[k + 2]; s[i + 3] = list[k + 3];
      u[i + 4] = list[k + 4]; u[i + 5] = list[k + 5];
    }
    return [data, count, this.large.length / 6];
  }
}
