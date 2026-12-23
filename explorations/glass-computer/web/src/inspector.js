// What is this? Finds the thing under a point of the window, names it, says in one
// sentence what it is, and knows its value now and the shapes that belong to it.
//
// A thing is { key, title, text, value(), shapes(), outline, actions, place }. shapes()
// gives the rectangles that light up (a whole net, so it is only asked for when the
// thing is really shown), outline are frames (a gate, a row, a pixel), place is where
// to fly for a closer look. Which kind of thing is found depends on the zoom: what is
// too small to see is not offered.
import { LAYERS } from "./look.js";
import { LINES_W, NO_NET } from "./data.js";
import { ROLES } from "./renderer.js";
import { RAM_BASE, SCREEN_H, SCREEN_W } from "./places.js";
import { GATE, KEY_NAMES, REGISTER, capital, count, decode, explainInstruction, gateName, hex, number } from "./words.js";

const ROW_ZOOM = 0.45;                 // pixels per lambda from which single rows of the program are offered
const GATE_ZOOM = 0.5, WIRE_ZOOM = 0.9; // the same for gates and wires
const CELL_ZOOM = 1.6;                 // for single memory cells
const INSIDE_ZOOM = 4;                 // for the parts of a memory cell
const DEEP = 6;                        // from here on lower layers win over upper ones, which have turned to glass
const inside = ([x0, y0, x1, y1], x, y) => x >= x0 && x <= x1 && y >= y0 && y <= y1;
const sentence = (s) => (s ? capital(s) + (/[.!?]$/.test(s) ? "" : ".") : "");
const plural = (n, word) => `${count(n)} ${word}${n === 1 ? "" : "s"}`;

const PADS = {
  spk: ["Speaker", "The chip makes sound with this pad. It switches between high and low, as often as the tone generator says."],
  gnd: ["Ground", "Where all current flows to. Every low wire is connected with this pad."],
  vdd: ["Power", "Where all current comes from. Every high wire is connected with this pad."],
  clk: ["Clock", "A steady beat from outside, about a million a second. Each beat is one instruction."],
  reset: ["Reset", "While this is high the machine goes back to its first instruction."],
  halted: ["Halted", "High when the machine has stopped."],
  fault: ["Fault", "High when the machine has stopped because something was wrong."],
};
const FIELDS = {                       // names of the bit fields of an instruction, by kind
  op: [[0, 7, "the kind of instruction"], [7, 12, "the register that takes the answer"], [12, 15, "which operation"], [15, 20, "the first register to read"], [20, 25, "the second register to read"], [25, 32, "which operation, more exactly"]],
  opimm: [[0, 7, "the kind of instruction"], [7, 12, "the register that takes the answer"], [12, 15, "which operation"], [15, 20, "the register to read"], [20, 32, "the number to work with"]],
  store: [[0, 7, "the kind of instruction"], [7, 12, "the distance from the address, lower part"], [12, 15, "how many bytes"], [15, 20, "the register with the address"], [20, 25, "the register to store"], [25, 32, "the distance from the address, upper part"]],
  branch: [[0, 7, "the kind of instruction"], [7, 12, "where to jump, lower part"], [12, 15, "which comparison"], [15, 20, "the first register to compare"], [20, 25, "the second register to compare"], [25, 32, "where to jump, upper part"]],
  upper: [[0, 7, "the kind of instruction"], [7, 12, "the register that takes the answer"], [12, 32, "the number in the instruction"]],
};
FIELDS.load = FIELDS.jalr = FIELDS.opimm;
FIELDS.lui = FIELDS.auipc = FIELDS.jal = FIELDS.upper;

// Parts of the memory blocks by role: name, what it is.
const PARTS = {
  q: ["Storage node", "This piece of metal holds the bit. High is one, low is zero."],
  qb: ["Storage node, other side", "This side always has the opposite value. Each side keeps the other one where it is."],
  wl: ["Word line", "When this line goes high, the whole row of memory cells opens to the bit lines."],
  bl: ["Bit line", "A wire along the whole column. The cell that is open pulls it low, or leaves it high."],
  blb: ["Bit line, opposite", "The partner of the bit line. One of the two is pulled low, and that tells the bit."],
  r: ["Row line", "Goes high for one row of the block. Then the transistors of this row pull their columns low."],
  rn: ["Row line, opposite", "The row line turned over, on its way to the strong driver of the word line."],
  x: ["Column output", "The value read from this column."],
  at: ["Address line", "Carries one bit of the address past all rows. A row with another number is pulled low by it."],
  ac: ["Address line, opposite", "Carries the opposite of one bit of the address past all rows."],
  dis: ["Off switch", "High while the block is not used. Then no row is open."], en: ["On switch", "Connects this block with the lines that all blocks share."],
  ws: ["Word select", "Picks one of the eight words in the row."], we: ["Write", "High when bytes are written into these columns."],
  d: ["Data to write", "One bit of the number that is to be stored."], dn: ["Data to write, opposite", "The opposite of one bit of the number that is to be stored."],
  rdl: ["Read line", "One bit of the word that was read. Low means one."], gbl: ["Read line", "One bit of the instruction that was read, shared by all blocks. Low means one."],
  gnd: ["Ground", "The low side of the supply."], vdd: ["Power", "The high side of the supply."],
};

export class Inspector {
  constructor(parts) {
    Object.assign(this, parts);
    const { cells, cellTypes, nets } = this.chip;
    this.driver = new Int32Array(nets.length).fill(-1);
    this.loads = new Uint16Array(nets.length);
    this.innerOf = new Map();                // net inside a cell -> the cell
    for (let i = 0; i < cells.count; i++) {
      const t = cellTypes[cells.types[cells.type[i]]];
      cells.pins[i].forEach((net, k) => {
        if (net === NO_NET) return;
        if (k >= t.inputs.length && k < t.inputs.length + t.outputs.length) this.driver[net] = i; else this.loads[net]++;
      });
    }
    this.macroPin = new Map(this.chip.macroPins);
  }

  // -- finding ----------------------------------------------------------------------

  /** The thing at a point of the window; reach: pixels by which one may miss it. A lens may have
   *  something else to say about it: then it sets `about`, a function from thing to thing. */
  at(sx, sy, reach) { const thing = this.find(sx, sy, reach); return this.about ? this.about(thing) : thing; }
  find(sx, sy, reach) {
    const { camera, chip, places } = this, { z } = camera, [x, y] = camera.toChip(sx, sy);
    if (!inside(places.whole, x, y)) return null;
    const pad = chip.pads.find((p) => inside([p.x, p.y, p.x + p.w, p.y + p.h], x, y));
    if (pad) return this.pad(pad);
    const macro = chip.macros.find((m) => inside([m.x, m.y, m.x + m.w, m.y + m.h], x, y));
    if (macro) return macro.bank === undefined ? this.inRam(macro, x, y) : this.inRom(macro, x, y);
    if (z >= DEEP) { const t = this.transistorAt(x, y); if (t >= 0) return this.transistor(t); }
    if (z >= WIRE_ZOOM) { const r = this.wireAt(x, y, reach / z); if (r >= 0) return this.wire(chip.rects.net[r]); }
    if (z >= GATE_ZOOM) { const c = this.cellAt(x, y); if (c >= 0) return this.gate(c); }
    const unit = places.unitAt(x, y);
    if (unit) return this.unit(unit);
    if (z >= GATE_ZOOM) { const r = this.wireAt(x, y, reach / z); if (r >= 0) return this.wire(chip.rects.net[r]); }
    return null;
  }

  cellAt(x, y) {
    let found = -1;
    this.chip.cellGrid.near(x, y, x, y, (i) => { if (inside(this.places.cellRect(i), x, y)) found = i; });
    return found;
  }
  transistorAt(x, y) {
    const t = this.chip.transistors;
    let found = -1;
    t && this.chip.transistorGrid.near(x, y, x, y, (i) => { if (x >= t.x0[i] - 0.3 && x <= t.x1[i] + 0.3 && y >= t.y0[i] && y <= t.y1[i]) found = i; });
    return found;
  }
  /** The best rectangle of a wire near a point: a hit before a near miss, then by layer. */
  wireAt(x, y, reach) {
    const { rects, pickGrid, layerNames } = this.chip, { z } = this.camera, seen = layerNames.map((n) => /^(poly|m\d)$/.test(n) && LAYERS[n].alpha(z) > 0.1);
    let best = -1, score = -Infinity;
    pickGrid.near(x - reach, y - reach, x + reach, y + reach, (i) => {
      const layer = rects.layerOf[i];
      if (!seen[layer] || rects.net[i] === NO_NET) return;
      const miss = Math.max(rects.x0[i] - x, x - rects.x1[i], rects.y0[i] - y, y - rects.y1[i], 0);
      if (miss > reach) return;
      const supply = rects.net[i] < 2 ? 3 : 0, s = (miss === 0 ? 100 : 50 - (20 * miss) / reach) + (z >= DEEP ? -layer : layer) - supply;
      if (s > score) { score = s; best = i; }
    });
    return best;
  }

  /** The place in the middle of the window, from large to small: [[name, place], ...]. */
  path({ x, y } = this.camera) {
    const { camera, places, chip } = this, { z } = camera, out = [["Chip", { whole: true }]];
    if (z < camera.fit * 1.25) return out;
    // While an area is wholly in view, the name of the part in the middle would only confuse.
    const inView = (area) => { const [x0, y0, x1, y1] = places.resolve({ area }); return (x1 - x0) * z < camera.freeWidth && (y1 - y0) * z < camera.freeHeight; };
    const { ram } = places, a = ram.y + ram.h;
    if (x >= ram.x && x < ram.x + ram.nx * ram.dx && y <= a && y > a - ram.ny * ram.h) {
      const row = Math.floor((a - y) / ram.h), column = Math.floor((x - ram.x) / ram.dx), address = RAM_BASE + row * 32 + (column >> 3);
      if (row < SCREEN_H) {
        out.push(["Screen", { area: "screen" }]);
        if (z > 0.7) out.push([`pixel ${column >> 1}, ${row}`, { pixel: [column >> 1, row] }]);
      } else {
        out.push(["Working memory", { area: "working" }]);
        const v = places.variableAt(address);
        if (z > 0.3 && v) out.push([v.global.count > 1 ? `${v.global.name}[${v.index}]` : v.global.name, { variable: v.global.name, index: v.index }]);
      }
      if (z > CELL_ZOOM * 1.5) out.push([row < SCREEN_H ? (column & 1 ? "amber bit" : "teal bit") : `bit ${column & 7}`, { ram: address, bit: column & 7 }]);
      return out;
    }
    const bank = places.banks.findIndex((b) => x >= b.macro.x && x < b.macro.x + b.macro.w && y <= b.y + b.h && y > b.y - (b.ny - 1) * b.h);
    if (bank >= 0) {
      out.push(bank < 16 ? ["Program", { area: "programMemory" }] : ["Tables", { area: "tables" }]);
      const index = bank * 256 + Math.floor((places.banks[bank].y + places.banks[bank].h - y) / places.banks[bank].h), f = places.program.debug.functions.find((v) => index >= v.start && index < v.end);
      if (bank < 16 && z > 0.2 && f) out.push([f.name, { function: f.name }]);
      if (bank < 16 && z > 1.5 && f) out.push([`instruction ${index}`, { instruction: index }]);
      return out;
    }
    const c = z > 0.6 ? this.cellAt(x, y) : -1, unit = places.unitAt(x, y);
    if (!unit) return out;
    const memory = { romsel: ["Program", { area: "programMemory" }], tabsel: ["Tables", { area: "tables" }] }[unit.id];
    const around = memory ?? (["timer", "tone", "keys"].includes(unit.id) ? null : ["Processor", { area: "processor" }]);
    if (around) out.push(around);
    if (around && inView(around[1].area)) return out;
    out.push([memory ? "Choice of the block" : unit.title, { unit: unit.id }]);
    if (c < 0) return out;
    const { cells } = chip;
    if (cells.bit[c] >= 0) out.push([`bit ${cells.bit[c]}`, { unit: unit.id, bit: cells.bit[c] }]);
    if (z > 1.8) out.push([`${gateName(cells.types[cells.type[c]])} gate`, { cell: cells.names[c] }]);
    return out;
  }

  // -- naming -------------------------------------------------------------------------

  thing(key, title, text, more = {}) { return { key, title, text, shapes: () => [], outline: [], value: () => "", actions: [], place: null, ...more }; }

  pad(p) {
    const key = /^key\[(\d)\]$/.exec(p.name), [title, text] = key ? [`${capital(KEY_NAMES[key[1]])} key`, "This pad is connected with a key. It is high while the key is held down."] : PADS[p.name];
    return this.thing(`pad ${p.name}`, title, text, { shapes: () => this.netShapes(p.net), value: () => this.level(p.net), place: { pad: p.name } });
  }

  unit(u) { return this.thing(`unit ${u.id}`, u.title, u.desc, { outline: this.places.unitRows.get(u.id), value: () => this.words.unit(u.id), place: { unit: u.id } }); }

  /** A net in words: "sum, bit 5" and what the bus is for. */
  netName(net) {
    const { chip } = this;
    if (net < 2) return [net ? "Power" : "Ground", net ? "The high side of the supply. A gate connects its output with it to make a one." : "The low side of the supply. A gate connects its output with it to make a zero."];
    const at = chip.busOfNet.get(net), name = chip.nets[net];
    if (at) return [at[0].width > 1 ? `${at[0].name}, bit ${at[1]}` : at[0].name, sentence(at[0].desc)];
    const owner = name.slice(0, name.lastIndexOf(".")), cell = chip.cellIndex.get(owner);
    if (cell !== undefined) return [`Inside ${owner}`, `A short wire inside this ${gateName(this.typeOf(cell))}.`];
    return [name, "A wire."];
  }
  typeOf(cell) { return this.chip.cells.types[this.chip.cells.type[cell]]; }

  level(net) {
    if (net === NO_NET) return "";
    if (net < 2) return net ? "always high" : "always low";
    const { machine } = this, v = machine.netValue(net);
    if (machine.slow || machine.paused) return v > 0.75 ? "1, high" : v < 0.25 ? "0, low" : "changing";
    return v > 0.99 ? "1, high" : v < 0.01 ? "0, low" : `high ${Math.round(100 * v)} % of the time`;
  }

  wire(net) {
    const [title, text] = this.netName(net), bus = this.chip.busOfNet.get(net), from = this.driver[net], n = this.loads[net];
    const joins = net < 2 ? "" : from >= 0 ? ` It comes from the ${gateName(this.typeOf(from))} ${this.chip.cells.names[from]} and goes to ${plural(n, "gate")}.` : "";
    const actions = net < 2 ? [] : [["Show all of it", { net: this.chip.nets[net] }]];
    if (from >= 0) actions.push(["Where it comes from", { cell: this.chip.cells.names[from] }]);
    const { machine } = this, word = ({ name, nets }) => `; ${name} = ${number(machine.wordNow(name))}${machine.settling(nets) ? ", still settling" : ""}`;
    return this.thing(`net ${net}`, title, text + joins, { shapes: () => this.netShapes(net), actions,
      value: () => this.level(net) + (bus && bus[0].width > 1 && (machine.slow || machine.paused) ? word(bus[0]) : "") });
  }

  registerBit(c) {
    const [, n, bit] = /x(\d+)\[(\d+)\]$/.exec(this.chip.cells.names[c]).map(Number), name = REGISTER[n], { regs } = this.machine.engine;
    return this.thing(`gate ${c}`, `Bit ${bit} of register ${name}`, `${GATE.REGBIT[1]} It has ${plural(this.chip.cellTypes.REGBIT.transistors, "transistor")}. There are ${count(this.places.registers.flat().length)} of these.`, {
      outline: [this.places.cellRect(c)], value: () => `bit = ${(regs[n] >>> bit) & 1}; ${name} = ${number(regs[n])}`, place: { cell: this.chip.cells.names[c] }, actions: [["Go closer", { cell: this.chip.cells.names[c] }], [`All of ${name}`, { register: n }]] });
  }

  gate(c) {
    if (this.typeOf(c) === "REGBIT") return this.registerBit(c);
    const { chip, machine, places } = this, { cells } = chip, type = this.typeOf(c), t = chip.cellTypes[type], [name, what] = GATE[type], unit = chip.unitById.get(cells.unit[c]);
    const pins = [...t.inputs, ...t.outputs, ...t.inout], where = `${unit.title}${cells.bit[c] >= 0 ? `, bit ${cells.bit[c]}` : ""}`;
    const value = () => pins.map((p, k) => (cells.pins[c][k] === NO_NET ? "" : `${p} = ${this.digit(machine.netValue(cells.pins[c][k]))}`)).filter(Boolean).join("  ");
    return this.thing(`gate ${c}`, `${capital(name)} ${cells.names[c]}`, `${what} It has ${plural(t.transistors, "transistor")}. Part of: ${where}.`, { outline: [places.cellRect(c)], value, place: { cell: cells.names[c] }, actions: [["Go closer", { cell: cells.names[c] }]] });
  }
  digit(v) { return v > 0.75 ? "1" : v < 0.25 ? "0" : "~"; }

  transistor(i) {
    const { transistors: t } = this.chip, p = t.kind[i] === 1, net = t.net[i], cell = this.cellAt((t.x0[i] + t.x1[i]) / 2, (t.y0[i] + t.y1[i]) / 2);
    const owner = cell >= 0 ? ` in the ${gateName(this.typeOf(cell))} ${this.chip.cells.names[cell]}` : "";
    return this.thing(`transistor ${i}`, `${p ? "P" : "N"} transistor`, `A switch${owner}. It ${p ? "conducts while its gate is low and lifts wires up to the supply" : "conducts while its gate is high and pulls wires down to ground"}.`, {
      shapes: () => [[t.x0[i], t.y0[i], t.x1[i], t.y1[i]]],
      place: cell < 0 ? null : { transistor: [this.chip.cells.names[cell], this.places.transistorsIn(this.places.cellRect(cell)).indexOf(i)] },
      value: () => { const v = this.machine.netValue(net); return `gate = ${this.digit(v)}, ${v > 0.75 !== p ? "on" : "off"}`; },
      actions: [["The wire on its gate", { net: this.chip.nets[net] }]] });
  }

  inRam(macro, x, y) {
    const { places, camera, machine } = this, { z } = camera, a = places.ram, column = Math.floor((x - a.x) / a.dx), row = Math.floor((a.y + a.h - y) / a.h);
    if (column < 0 || column > 255 || row < 0 || row > 191) {
      if (z >= INSIDE_ZOOM) { const p = this.partAt(macro, x, y); if (p) return p; }
      return row >= 0 && row < 192 ? this.thing("ram rows", "Row decoder", "Picks one of the 192 rows. Every row compares the address with its own number, and only one row stays high.", { outline: [this.beside(macro, a)] })
        : this.thing("ram columns", "Column circuits", "Write numbers into the open row, and read them out of it.", { outline: [[a.x, macro.y, a.x + 256 * a.dx, a.y + a.h - 192 * a.h]] });
    }
    if (z >= INSIDE_ZOOM) { const p = this.partAt(macro, x, y); if (p) return p; }
    const bitOf = (c) => (machine.engine.ram[row * 8 + (c >> 5)] >>> (c & 31)) & 1, address = RAM_BASE + row * 32 + (column >> 3);
    if (row < SCREEN_H) {
      const px = column >> 1, teal = column & ~1;
      if (z >= CELL_ZOOM) return this.thing(`cell ${column} ${row}`, `${column & 1 ? "Amber" : "Teal"} bit of pixel ${px}, ${row}`, "One memory cell. The stripe above it is connected with the storage node and shines while the bit is one.", { outline: [places.arrayCell(a, column, row)], value: () => `bit = ${bitOf(column)}`, place: { pixel: [px, row] }, actions: [["Go closer", { ram: address, bit: column & 7 }]] });
      return this.thing(`pixel ${px} ${row}`, `Pixel ${px}, ${row}`, `One of ${count(SCREEN_W * SCREEN_H)}. It has a teal and an amber stripe, and each stripe is one bit of memory.`, {
        pixel: [px, row], outline: [places.pixel(px, row)], place: { pixel: [px, row] }, actions: [["Go closer", { pixel: [px, row] }]],
        value: () => ["dark", "teal", "amber", "white"][bitOf(teal) + 2 * bitOf(teal + 1)] });
    }
    const v = places.variableAt(address);
    if (z >= CELL_ZOOM) return this.thing(`cell ${column} ${row}`, `Memory cell, bit ${column & 7} of byte ${hex(address)}`, `Six transistors that keep one bit.${v ? ` It belongs to ${v.global.name}.` : ""}`, { outline: [places.arrayCell(a, column, row)], value: () => `bit = ${bitOf(column)}`, place: v ? { variable: v.global.name, index: v.index } : null, actions: [["Go closer", { ram: address, bit: column & 7 }]] });
    if (!v) return this.thing(`stack ${row}`, "Stack", "Room for numbers that a function puts aside while it calls another one.", { outline: [places.ramBits(address & ~3, 0, 32)], value: () => number(machine.engine.ram[(address - RAM_BASE) >> 2]) });
    const { global: g, index } = v, name = g.count > 1 ? `${g.name}[${index}]` : g.name;
    return this.thing(`variable ${name}`, name, g.doc ? sentence(g.doc) : `A variable of the program, declared in line ${g.line}.`, { outline: g.count > 1 ? places.variable(g.name, index) : places.variable(g.name), value: () => `= ${number(this.readVariable(g, index))}`, place: { variable: g.name, index } });
  }
  /** The larger part of a block beside its cells; the row decoder stands there. */
  beside(m, a) {
    const right = a.x + a.nx * a.dx, low = a.y + (a.ny - 1) * a.dy, high = a.y + a.h;
    return a.x - m.x > m.x + m.w - right ? [m.x, low, a.x, high] : [right, low, m.x + m.w, high];
  }
  readVariable(g, k) {
    const { ram } = this.machine.engine, view = new DataView(ram.buffer, ram.byteOffset, ram.byteLength), at = g.addr - RAM_BASE + k * g.elem;
    return g.elem === 4 ? view.getInt32(at, true) : g.elem === 2 ? view.getUint16(at, true) : view.getUint8(at);
  }

  inRom(macro, x, y) {
    const { places, camera } = this, { z } = camera, a = places.banks[macro.bank], row = Math.floor((a.y + 8 - y) / 8), bit = Math.floor((x - a.x) / 8), table = macro.bank >= 16;
    if (row < 0 || row > 255 || bit < 0 || bit > 31) {
      if (z >= INSIDE_ZOOM) { const p = this.partAt(macro, x, y); if (p) return p; }
      return row >= 0 && row < 256 ? this.thing(`rows ${macro.name}`, "Row decoder", "Picks one of the 256 rows. Every row compares the address with its own number, and only one row stays high.", { outline: [this.beside(macro, a)] }) : null;
    }
    if (table) {
      const k = (macro.bank - 16) * 256 + row, address = 0x10000 + 4 * k, t = places.program.debug.tables.find((v) => address >= v.addr && address < v.addr + v.elem * v.count);
      return this.thing(`table ${k}`, t ? `Table ${t.name}` : "Table memory", t ? sentence(t.doc) || `Constant numbers from line ${t.line}.` : "Not used by this program.", { outline: [this.places.arrayBox(a, 0, row, 32, row + 1)], value: () => (t ? hex(places.program.tables[k] ?? 0, 8) : "") });
    }
    const index = macro.bank * 256 + row, { rom, asm, debug } = places.program, f = debug.functions.find((v) => index >= v.start && index < v.end);
    if (!f) return this.thing("empty", "Empty program memory", "This program does not need it. There are no transistors in these rows.", {});
    const n = f.end - f.start;
    if (z < ROW_ZOOM) return this.thing(`function ${f.name}`, `${f.name.replace(/^_/, "")}(${f.params.join(", ")})`, `${sentence(f.doc) || "A function of the program."} It is ${plural(n, "instruction")} long.`, { outline: places.instructions(f.start, f.end).map((p) => p.rect), place: { function: f.name }, actions: [["Read it", { function: f.name }]] });
    if (z >= INSIDE_ZOOM) {
      const part = this.partAt(macro, x, y);
      const one = (rom[index] >>> bit) & 1, field = (FIELDS[decode(rom[index]).kind] ?? []).find(([lo, hi]) => bit >= lo && bit < hi);
      return this.thing(`rom ${index} ${bit}`, `Bit ${bit} of instruction ${index}: ${one ? "a one" : "a zero"}`, `${one ? "A one is a transistor. When its row is picked, it pulls the column low." : "A zero is a gap. Nothing pulls the column low."}${field ? ` This bit belongs to ${field[2]}.` : ""}`, { shapes: () => (part?.role === "r" ? part.shapes() : []), outline: [places.romBit(index, bit)], value: () => asm[index], place: { instruction: index } });
    }
    // The source line, and what its author wrote beside it.
    const line = debug.line[index], text = line && debug.source.split("\n")[line - 1].replace(/\s*#.*/, "").trim(), note = debug.stmts.find((s) => s.id === debug.stmt[index])?.doc;
    return this.thing(`instruction ${index}`, asm[index], [explainInstruction(rom[index], index), line && `Made from line ${line}: \u201c${text}\u201d.`, sentence(note)].filter(Boolean).join(" "), { outline: [places.instruction(index)], value: () => `instruction ${index}, in ${f.name}`, place: { instruction: index }, actions: [["Go closer", { instruction: index }]] });
  }

  // -- shapes of a net --------------------------------------------------------------------

  netShapes(net) {
    const { rects } = this.chip, out = [];
    if (net === NO_NET || net === null) return out;
    for (const i of this.chip.netRects(net)) if (/^(poly|m\d)$/.test(this.chip.layerNames[rects.layerOf[i]])) out.push([rects.x0[i], rects.y0[i], rects.x1[i], rects.y1[i]]);
    for (const [n, at] of this.chip.macroPins) if (n === net) out.push(...this.lineShapes(Math.floor(at / LINES_W), at % LINES_W));
    return out;
  }

  /** Every piece of one line inside a memory block; `at` is its place in the table of lines. */
  lineShapes(row, at) {
    const out = [];
    for (const a of this.chip.arrays) {
      if (a.row !== row || a.template === "ram_plate") continue;
      for (const r of this.chip.templates[a.template].rects) {
        const role = r[5];
        if (!role || ROLES[role][0] < 5 || !/^(poly|m\d)$/.test(r[0])) continue;
        const step = ROLES[role][3];                     // how the place changes from row to row
        for (let i = 0; i < a.nx; i++) {
          const first = lineOf(role, i, 0);
          if (step) { const j = (at - first) / step; if (j >= 0 && j < a.ny && Number.isInteger(j) && present(a, i, j)) out.push(this.placed(a, r, i, j)); }
          else if (first === at) for (let j = 0; j < a.ny; j++) if (present(a, i, j)) out.push(this.placed(a, r, i, j));
        }
      }
    }
    return out;
  }
  /** Rectangle of a template in cell (i, j) of its array, turned over where the array says so. */
  placed(a, [, x0, y0, x1, y1], i, j) {
    const turned = (mode, k) => mode === 3 || mode === (k & 1 ? 1 : 2);
    if (turned(a.flips[0], i)) [x0, x1] = [a.w - x1, a.w - x0];
    if (turned(a.flips[1], j)) [y0, y1] = [a.h - y1, a.h - y0];
    const x = a.x + i * a.dx, y = a.y + j * a.dy;
    return [x + x0, y + y0, x + x1, y + y1];
  }

  /** The wire of a memory block under a point. */
  partAt(macro, x, y) {
    const { chip, machine } = this, row = chip.macros.indexOf(macro);
    let best = null;
    for (const a of chip.arrays) {
      if (a.row !== row || a.template === "ram_plate" || a.when === "bit") continue;      // the ones and zeros are found by inRom
      const i = Math.floor((x - a.x) / a.dx), j = a.dy > 0 ? Math.floor((y - a.y) / a.dy) : Math.floor((a.y + a.h - y) / -a.dy);
      if (i < 0 || j < 0 || i >= a.nx || j >= a.ny) continue;
      if (!present(a, i, j)) continue;
      for (const r of chip.templates[a.template].rects) {
        const layer = chip.layerNames.indexOf(r[0]);
        if (!r[5] || !/^(poly|m\d)$/.test(r[0]) || !inside(this.placed(a, r, i, j), x, y)) continue;
        if (!best || layer < best.layer) best = { layer, role: r[5], i, j };
      }
    }
    if (!best || !PARTS[best.role]) return null;
    const { role, i, j } = best, [title, text] = PARTS[role];
    if (role === "q" || role === "qb") {
      const at = [j, i], value = () => { const v = (machine.engine.ram[at[0] * 8 + (at[1] >> 5)] >>> (at[1] & 31)) & 1; return `${role === "q" ? v : 1 - v}`; };
      const shapes = chip.arrays.filter((a) => a.row === row && a.template === "ram_cell").flatMap((a) => chip.templates.ram_cell.rects.filter((r) => r[5] === role && /^(poly|m\d)$/.test(r[0])).map((r) => this.placed(a, r, i, j)));
      return this.thing(`node ${role} ${i} ${j}`, title, text, { role, shapes: () => shapes, value });
    }
    if (ROLES[role][0] < 5) return this.thing(`${macro.name} ${role}`, title, text, { role });
    const line = lineOf(role, i, j), inverted = ROLES[role][6];
    return this.thing(`${macro.name} line ${line} ${role}`, `${title}${/^(wl|r|rn)$/.test(role) ? ` of row ${j}` : /^(bl|blb|x)$/.test(role) ? ` of column ${i}` : ""}`, text, { role, shapes: () => this.lineShapes(row, line), value: () => { const v = machine.lineLevel[row * LINES_W + line]; return this.digit(inverted ? 1 - v : v); } });
  }
}

/** Some arrays leave out cells: the row decoders follow the bits of the row number. */
function present(a, i, j) { return !a.when || a.when === "bit" || ((j >> i) & 1) === (a.when === "row1" ? 1 : 0); }

/** Place in the table of lines of a template node with this role in cell (i, j). */
function lineOf(role, i, j) {
  const [, base = 0, di = 0, dj = 0, mod = 0, div = 0] = ROLES[role];
  return base + Math.floor((mod ? i % mod : i) / Math.max(1, div)) * di + j * dj;
}
