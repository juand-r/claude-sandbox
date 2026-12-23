// Loads everything the page shows and puts it into typed arrays.
//
// This is the only module that knows the file formats (sections 7.1, 7.3 and 7.7
// of docs/ARCHITECTURE.md, and "Memory blocks" in web/README.md). In the finished
// page the files are inside the HTML, gzipped and in base64; during development
// they come from the development server.

export const TILE = 512;                 // lambda; rectangles are sorted into square tiles of this size
const PICK_TILE = 128;                   // lambda; finer grid used to find what is under the pointer
const TINY = 6;                          // lambda; pads and cuts, not drawn when zoomed out
export const NO_NET = 0xFFFF;

// Values of the lines inside the memory blocks: one row of LINES_W numbers per
// block. Here is where each kind of line begins in the row.
export const LINES_W = 1024;
export const LINES = { row: 0, colA: 256, colB: 512, at: 768, ac: 776, dis: 784, en: 785, ws: 792, gbl: 800, d: 800, dn: 832, rdl: 864, we: 896 };

// What a net of engine T is on the page (chip.map): kind in the upper four bits, index below.
// "opposite" is the other side of a memory cell. It is not shown, but engine T must be told its value.
export const SHOWN = { net: 1, line: 2, bit: 3, opposite: 4 }, SHOWN_SHIFT = 28;

async function bytes(name) {
  const inline = globalThis.GLASS_FILES?.[name];
  if (!inline) {
    const reply = await fetch(`data/${name}`);
    if (!reply.ok) throw new Error(`Cannot load ${name}: ${reply.status} ${reply.statusText}`);
    return reply.arrayBuffer();
  }
  const raw = Uint8Array.from(atob(inline), (c) => c.charCodeAt(0));
  return new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
}
const text = async (name) => new TextDecoder().decode(await bytes(name));
const json = async (name) => JSON.parse(await text(name));

/** Everything needed for the first picture. */
export async function loadAll() {
  const [layout, bin, gates, wasm, netlist, fets, cellTypes, program, demo, checks, { transistorsFrom }] = await Promise.all([
    json("chip.json"), bytes("chip.bin"), json("gates.json"), bytes("gates.wasm"), json("netlist.json"), json("fets.json"), json("cells.json"), json("program.json"), json("demo.json"), json("checks.json"), json("origin.json")]);
  return { chip: new Chip(layout, bin, netlist, cellTypes), gates, wasm, netlist, fets, program, demo, checks, transistorsFrom };
}

/** Engine T and its transistors: large, and needed only in slow motion. */
export async function loadTransistors() {
  const [wasm, netlist, map] = await Promise.all([bytes("tsim.wasm"), bytes("chip.tnet"), bytes("chip.map")]);
  return { wasm, netlist, map: new Uint32Array(map) };
}

/** The variant of engine G in which the output of any gate can be held at 0 or 1 (hw/forced.mjs). */
export async function loadForced() {
  const [wasm, gates] = await Promise.all([bytes("gates_forced.wasm"), json("gates_forced.json")]);
  return { wasm, gates };
}

/** The layout with everything needed to draw it and to find things on it. */
export class Chip {
  constructor(layout, bin, netlist, cellTypes) {
    Object.assign(this, {
      standin: !!layout.standin, die: layout.die, rowHeight: layout.row_h, lambdaUm: layout.lambda_um,
      layerNames: layout.layers, nets: layout.nets, netG: layout.netG, netT: layout.netT, units: layout.units,
      macros: layout.macros, macroKinds: layout.macroKinds, templates: layout.templates, pads: layout.pads, cellTypes,
    });
    if (this.nets.length >= NO_NET) throw new Error(`Too many nets for 16 bits: ${this.nets.length}`);
    if (this.nets[0] !== "gnd" || this.nets[1] !== "vdd") throw new Error("The first two nets of chip.json must be gnd and vdd");
    this.netIndex = new Map(this.nets.map((n, i) => [n, i]));
    this.unitById = new Map(this.units.map((u) => [u.id, u]));
    this.arrays = this.placeArrays();
    this.readRects(layout.rects, bin, this.blockWires(netlist));
    this.readCells(layout.cells, bin, netlist);
    this.readTransistors(layout.transistors, bin);
    this.readBuses(netlist);
    // Pins of the memory blocks: [page net, place in the table of lines].
    this.macroPins = netlist.macros.flatMap(({ name, pins }) => {
      const row = this.macros.findIndex((m) => m.name === name);
      if (row < 0) throw new Error(`Memory block ${name} is not in the layout`);
      return Object.entries(pins).map(([pin, net]) => {
        const [, base, k = 0] = /^(\w+?)(?:\[(\d+)\])?$/.exec(pin);
        if (!(base in LINES)) throw new Error(`Unknown pin ${pin} of memory block ${name}`);
        return [this.netIndex.get(netlist.nets[net]) ?? NO_NET, row * LINES_W + LINES[base] + Number(k)];
      }).filter(([net]) => net !== NO_NET);
    });
  }

  /** Every repeated array of every memory block, in die coordinates. Cell (i, j) has its lower
   *  left corner at (x + i dx, y + j dy). kindSlot: the same for the same array of every block of a kind. flips: mirrored in x, in y; 0 none, 1 odd, 2 even, 3 all. */
  placeArrays() {
    const mode = { none: 0, odd: 1, even: 2, all: 3 };
    return this.macros.flatMap((macro, row) => this.macroKinds[macro.kind].arrays.map((a, k) => {
      const t = this.templates[a.template];
      if (!t) throw new Error(`No template ${a.template}`);
      let y = macro.y + a.y, dy = a.dy, flipY = mode[a.flipy ?? "none"];
      if (macro.flipy) { y = macro.y + macro.h - a.y - t.h; dy = -dy; flipY = 3 - flipY; }
      return { ...a, kindSlot: `${macro.kind} ${k}`, macro, row, bank: macro.bank ?? 0, x: macro.x + a.x, y, dy, w: t.w, h: t.h, flips: [mode[a.flipx ?? "none"], flipY] };
    }));
  }
  arrayOf(macroName, template) {
    const a = this.arrays.find((v) => v.macro.name === macroName && v.template === template);
    if (!a) throw new Error(`Memory block ${macroName} has no array of ${template}`);
    return a;
  }

  /** The wires of the memory blocks that do not repeat, on the die: layer -> [[x0, y0, x1, y1, net], ...]. */
  blockWires(netlist) {
    const out = Object.fromEntries(this.layerNames.map((l) => [l, []]));
    for (const m of this.macros) {
      const { pins } = netlist.macros.find((k) => k.name === m.name);
      const net = (node) => (node === "gnd" ? 0 : node === "vdd" ? 1 : this.netIndex.get(netlist.nets[pins[node]]) ?? NO_NET);
      for (const [layer, x0, y0, x1, y1, node] of this.macroKinds[m.kind].rects) {
        const [low, high] = m.flipy ? [m.h - y1, m.h - y0] : [y0, y1];
        out[layer].push([m.x + x0, m.y + low, m.x + x1, m.y + high, net(node)]);
      }
    }
    return out;
  }

  /** All rectangles in one set of arrays. Inside a layer the order is: long ones,
   *  then tile by tile, then the tiny ones tile by tile. */
  readRects(table, bin, more) {
    const tilesX = Math.ceil(this.die.w / TILE), tilesY = Math.ceil(this.die.h / TILE), tiles = tilesX * tilesY;
    const total = this.layerNames.reduce((n, l) => n + (table[l]?.count ?? 0) + more[l].length, 0);
    const x0 = new Int16Array(total), y0 = new Int16Array(total), x1 = new Int16Array(total), y1 = new Int16Array(total);
    const net = new Uint16Array(total), layerOf = new Uint8Array(total);
    this.rects = { x0, y0, x1, y1, net, layerOf, total };
    this.tiles = { x: tilesX, y: tilesY };
    this.layers = [];
    let base = 0;
    this.layerNames.forEach((name, index) => {
      const { offset, count: inFile } = table[name] ?? { offset: 0, count: 0 }, extra = more[name], count = inFile + extra.length;
      const col = (k, Type = Int16Array) => { const all = new Type(count); all.set(new Type(bin, offset + 2 * inFile * k, inFile)); extra.forEach((r, i) => { all[inFile + i] = r[k]; }); return all; };
      const sx0 = col(0), sy0 = col(1), sx1 = col(2), sy1 = col(3), sn = col(4, Uint16Array);
      // Bucket 0 holds the long ones; then one bucket per tile, twice (ordinary, tiny).
      const bucketOf = (i) => {
        const w = sx1[i] - sx0[i], h = sy1[i] - sy0[i], size = Math.max(w, h);
        if (size > TILE) return 0;
        const tx = Math.min(tilesX - 1, Math.max(0, (sx0[i] + sx1[i]) >> 1) / TILE | 0);
        const ty = Math.min(tilesY - 1, Math.max(0, (sy0[i] + sy1[i]) >> 1) / TILE | 0);
        return 1 + ty * tilesX + tx + (size <= TINY ? tiles : 0);
      };
      const start = new Uint32Array(2 * tiles + 2);
      const bucket = new Uint32Array(count);
      for (let i = 0; i < count; i++) start[(bucket[i] = bucketOf(i)) + 1]++;
      for (let b = 0; b < start.length - 1; b++) start[b + 1] += start[b];
      const next = start.slice();
      for (let i = 0; i < count; i++) {
        const j = base + next[bucket[i]]++;
        x0[j] = sx0[i]; y0[j] = sy0[i]; x1[j] = sx1[i]; y1[j] = sy1[i]; net[j] = sn[i]; layerOf[j] = index;
      }
      this.layers.push({ name, index, base, count, start, tiles });
      base += count;
    });
    // Net -> its rectangles, for highlighting.
    const from = new Uint32Array(this.nets.length + 2);
    for (let i = 0; i < total; i++) if (net[i] !== NO_NET) from[net[i] + 1]++;
    for (let n = 0; n <= this.nets.length; n++) from[n + 1] += from[n];
    const at = from.slice(), list = new Uint32Array(from[this.nets.length]);
    for (let i = 0; i < total; i++) if (net[i] !== NO_NET) list[at[net[i]]++] = i;
    this.netRects = (n) => list.subarray(from[n], from[n + 1]);
    this.pickGrid = grid(total, (i) => [x0[i], y0[i], x1[i], y1[i]], this.die);
  }

  readCells({ types, widths, offset, count, names }, bin, netlist) {
    const x = new Int16Array(bin, offset, count), y = new Int16Array(bin, offset + 2 * count, count);
    const type = new Uint8Array(bin, offset + 4 * count, count), orient = new Uint8Array(bin, offset + 5 * count, count);
    const w = new Uint16Array(count);
    const byName = new Map(netlist.cells.map((c) => [c[0], c]));
    this.cells = { count, x, y, w, type, orient, types, names, pins: new Array(count), unit: new Array(count), bit: new Int8Array(count) };
    for (let i = 0; i < count; i++) {
      const c = byName.get(names[i]);
      if (!c) throw new Error(`Cell ${names[i]} is in the layout but not in the netlist`);
      w[i] = widths[type[i]];
      this.cells.pins[i] = c[2].map((n) => this.netIndex.get(netlist.nets[n]) ?? NO_NET);
      this.cells.unit[i] = c[3];
      this.cells.bit[i] = c[4];
    }
    this.cellIndex = new Map(names.map((n, i) => [n, i]));
    this.cellGrid = grid(count, (i) => [x[i], y[i], x[i] + w[i], y[i] + this.rowHeight], this.die);
  }

  readTransistors({ offset, count }, bin) {
    const col = (k) => new Int16Array(bin, offset + 2 * count * k, count);
    const kinds = new Uint8Array(bin, offset + 8 * count, count);
    let at = offset + 9 * count;
    at += at % 2;
    const src = { x0: col(0), y0: col(1), x1: col(2), y1: col(3), kind: kinds, net: new Uint16Array(bin, at, count) };
    // Sorted by tile like the rectangles, so that only the visible ones are drawn.
    const { x: tx, y: ty } = this.tiles;
    const tileOf = (i) => Math.min(ty - 1, src.y0[i] / TILE | 0) * tx + Math.min(tx - 1, src.x0[i] / TILE | 0);
    const start = new Uint32Array(tx * ty + 1);
    for (let i = 0; i < count; i++) start[tileOf(i) + 1]++;
    for (let t = 0; t < tx * ty; t++) start[t + 1] += start[t];
    const next = start.slice(), out = { count, start };
    for (const k in src) out[k] = new src[k].constructor(count);
    for (let i = 0; i < count; i++) {
      const j = next[tileOf(i)]++;
      for (const k in src) out[k][j] = src[k][i];
    }
    this.transistors = out;
    this.transistorGrid = grid(count, (i) => [out.x0[i], out.y0[i], out.x1[i], out.y1[i]], this.die);
  }

  readBuses(netlist) {
    this.busOfNet = new Map();                 // page net -> [bus, bit]
    this.buses = new Map();
    for (const b of netlist.buses) {
      const nets = b.nets.map((n) => (n > 1 ? this.netIndex.get(netlist.nets[n]) ?? NO_NET : NO_NET));
      const bus = { name: b.name, width: b.width, unit: b.unit, desc: b.desc, nets };
      this.buses.set(b.name, bus);
      nets.forEach((n, k) => { if (n !== NO_NET && !this.busOfNet.has(n)) this.busOfNet.set(n, [bus, k]); });
    }
  }
}

/** Uniform grid over the die: which of `count` boxes touch a square. */
function grid(count, box, die) {
  const nx = Math.ceil(die.w / PICK_TILE), ny = Math.ceil(die.h / PICK_TILE);
  const clampX = (v) => Math.min(nx - 1, Math.max(0, Math.floor(v / PICK_TILE)));
  const clampY = (v) => Math.min(ny - 1, Math.max(0, Math.floor(v / PICK_TILE)));
  const start = new Uint32Array(nx * ny + 1);
  const each = (i, visit) => {
    const [a, b, c, d] = box(i);
    for (let y = clampY(b), y1 = clampY(d); y <= y1; y++) for (let x = clampX(a), x1 = clampX(c); x <= x1; x++) visit(y * nx + x);
  };
  for (let i = 0; i < count; i++) each(i, (t) => start[t + 1]++);
  for (let t = 0; t < nx * ny; t++) start[t + 1] += start[t];
  const next = start.slice(), items = new Uint32Array(start[nx * ny]);
  for (let i = 0; i < count; i++) each(i, (t) => { items[next[t]++] = i; });
  return {
    /** Calls visit(i) for boxes near the square; the same box may come more than once. */
    near(x0, y0, x1, y1, visit) {
      for (let y = clampY(y0), ye = clampY(y1); y <= ye; y++)
        for (let x = clampX(x0), xe = clampX(x1); x <= xe; x++)
          for (let k = start[y * nx + x]; k < start[y * nx + x + 1]; k++) visit(items[k]);
    },
  };
}
