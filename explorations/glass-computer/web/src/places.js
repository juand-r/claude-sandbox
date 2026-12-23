// Where things are on the die: pixels, memory bits, variables, instructions,
// registers, units, gates. All rectangles are [x0, y0, x1, y1] in lambda.
//
// resolve() takes the place names of docs/DIVE.md, which the guided dive and the
// why answers use too.

export const RAM_BASE = 0x20000, SCREEN_W = 128, SCREEN_H = 144, SCREEN_BYTES = 4608, ROW_BYTES = 32;

const union = (rects) => {
  if (!rects.length) throw new Error("No rectangles to join");
  return rects.reduce((a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])]);
};

export class Places {
  constructor(chip, program) {
    this.chip = chip;
    this.ram = chip.arrayOf("ram", "ram_cell");
    this.banks = [];
    for (const m of chip.macros) if (m.bank !== undefined) this.banks[m.bank] = chip.arrayOf(m.name, "rom_cell");
    this.unitRect = new Map(chip.units.map((u) => [u.id, [u.x, u.y, u.x + u.w, u.y + u.h]]));
    this.registers = [];                   // [number][bit] -> cell index
    chip.cells.type.forEach((t, i) => {
      if (chip.cells.types[t] !== "REGBIT") return;
      const m = /x(\d+)\[(\d+)\]$/.exec(chip.cells.names[i]);
      if (!m) throw new Error(`Cannot read the register number from ${chip.cells.names[i]}`);
      (this.registers[+m[1]] ??= [])[+m[2]] = i;
    });
    this.setProgram(program);
  }

  setProgram(program) {
    this.program = program;
    this.functionByName = new Map(program.debug.functions.map((f) => [f.name, f]));
    this.globalByName = new Map(program.debug.globals.map((g) => [g.name, g]));
  }

  arrayCell(a, i, j) { const x = a.x + i * a.dx, y = a.y + j * a.dy; return [x, y, x + a.w, y + a.h]; }
  /** Cells i0..i1-1, j0..j1-1 of an array. */
  arrayBox(a, i0, j0, i1, j1) { return union([this.arrayCell(a, i0, j0), this.arrayCell(a, i1 - 1, j1 - 1)]); }

  get whole() { return [0, 0, this.chip.die.w, this.chip.die.h]; }
  get screen() { return this.arrayBox(this.ram, 0, 0, 256, SCREEN_H); }
  get working() { return this.arrayBox(this.ram, 0, SCREEN_H, 256, 192); }
  get programMemory() { return union(this.banks.slice(0, 16).map((a) => this.arrayBox(a, 0, 0, 32, 256))); }
  get tables() { return union(this.banks.slice(16).map((a) => this.arrayBox(a, 0, 0, 32, 256))); }
  /** The 32 rows of the datapath and the control rows above them. */
  get processor() { return union(["pc", "adder", "regs", "shifter", "result", "decode", "memctl"].map((u) => this.unit(u))); }

  pixel(x, y) { return this.arrayBox(this.ram, 2 * x, y, 2 * x + 2, y + 1); }
  /** Place of bits [bit, bit + bits) of the byte at `address`; they lie side by side. */
  ramBits(address, bit = 0, bits = 8) {
    const at = address - RAM_BASE, column = (at % ROW_BYTES) * 8 + bit;
    return this.arrayBox(this.ram, column, Math.floor(at / ROW_BYTES), column + bits, Math.floor(at / ROW_BYTES) + 1);
  }
  /** One rectangle per memory row that the bytes touch. */
  ramRange(address, bytes) {
    const out = [];
    for (let a = address; a < address + bytes;) {
      const n = Math.min(address + bytes - a, ROW_BYTES - ((a - RAM_BASE) % ROW_BYTES));
      out.push(this.ramBits(a, 0, 8 * n));
      a += n;
    }
    return out;
  }
  variable(name, index = null) {
    const g = this.globalByName.get(name);
    if (!g) throw new Error(`The program has no variable "${name}"`);
    return index === null ? this.ramRange(g.addr, g.elem * g.count) : this.ramRange(g.addr + index * g.elem, g.elem);
  }
  /** The variable that owns a RAM address: { global, index }, or null. */
  variableAt(address) {
    const g = this.program.debug.globals.find((v) => address >= v.addr && address < v.addr + v.elem * v.count);
    return g ? { global: g, index: Math.floor((address - g.addr) / g.elem) } : null;
  }

  instruction(index) { return this.arrayBox(this.banks[index >> 8], 0, index & 255, 32, (index & 255) + 1); }
  romBit(index, bit) { return this.arrayCell(this.banks[index >> 8], bit, index & 255); }
  /** One rectangle per bank for instructions start..end-1. */
  instructions(start, end) {
    const out = [];
    for (let i = start; i < end;) {
      const stop = Math.min(end, (i | 255) + 1);
      out.push({ start: i, end: stop, rect: this.arrayBox(this.banks[i >> 8], 0, i & 255, 32, ((stop - 1) & 255) + 1) });
      i = stop;
    }
    return out;
  }

  unit(id) {
    const r = this.unitRect.get(id);
    if (!r) throw new Error(`There is no unit "${id}"`);
    return r;
  }
  cellRect(i) { const { x, y, w } = this.chip.cells; return [x[i], y[i], x[i] + w[i], y[i] + this.chip.rowHeight]; }
  cellIndex(name) {
    const i = this.chip.cellIndex.get(name);
    if (i === undefined) throw new Error(`There is no gate "${name}"`);
    return i;
  }
  register(n, bit = null) {
    const cells = this.registers[n];
    if (!cells) throw new Error(`There is no register ${n}`);
    return bit === null ? union(cells.map((i) => this.cellRect(i))) : this.cellRect(cells[bit]);
  }
  netRect(name) {
    const { rects, netIndex } = this.chip, net = netIndex.get(name);
    if (net === undefined) throw new Error(`There is no wire "${name}"`);
    return union(Array.from(this.chip.netRects(net), (i) => [rects.x0[i], rects.y0[i], rects.x1[i], rects.y1[i]]));
  }
  transistorsIn(rect) {
    const { transistors: t, transistorGrid } = this.chip, found = new Set();
    transistorGrid.near(...rect, (i) => { if (t.x0[i] >= rect[0] && t.x1[i] <= rect[2] && t.y0[i] >= rect[1] && t.y1[i] <= rect[3]) found.add(i); });
    return [...found].sort((a, b) => t.x0[a] - t.x0[b] || t.y0[a] - t.y0[b]);
  }

  /** Rectangle for a place name of docs/DIVE.md. */
  resolve(place) {
    if (place.whole) return this.whole;
    if (place.pixel) return this.pixel(...place.pixel);
    if (place.ram !== undefined) return place.bit === undefined ? this.ramBits(place.ram, 0, 8) : this.ramBits(place.ram + (place.bit >> 3), place.bit & 7, 1);
    if (place.variable) return union(this.variable(place.variable, place.index ?? null));
    if (place.instruction !== undefined) return this.instruction(place.instruction);
    if (place.function) {
      const f = this.functionByName.get(place.function);
      if (!f) throw new Error(`The program has no function "${place.function}"`);
      return this.instructions(f.start, f.end)[0].rect;
    }
    if (place.register !== undefined) return this.register(place.register, place.bit ?? null);
    if (place.unit) {
      if (place.bit === undefined) return this.unit(place.unit);
      const { cells } = this.chip, own = [];
      for (let i = 0; i < cells.count; i++) if (cells.unit[i] === place.unit && cells.bit[i] === place.bit) own.push(this.cellRect(i));
      return union(own);
    }
    if (place.cell) return this.cellRect(this.cellIndex(place.cell));
    if (place.transistor) {
      const [cell, n] = place.transistor, t = this.chip.transistors, list = this.transistorsIn(this.cellRect(this.cellIndex(cell)));
      if (!(n in list)) throw new Error(`Gate ${cell} has only ${list.length} transistors`);
      const i = list[n], r = 6;                          // with its source and drain around it
      return [t.x0[i] - r, t.y0[i] - r, t.x1[i] + r, t.y1[i] + r];
    }
    if (place.net) return this.netRect(place.net);
    if (place.pad) {
      const p = this.chip.pads.find((v) => v.name === place.pad);
      if (!p) throw new Error(`There is no pad "${place.pad}"`);
      return [p.x, p.y, p.x + p.w, p.y + p.h];
    }
    for (const name of ["screen", "working", "programMemory", "tables", "processor"]) if (place.area === name) return this[name];
    throw new Error(`Unknown place ${JSON.stringify(place)}`);
  }
}
