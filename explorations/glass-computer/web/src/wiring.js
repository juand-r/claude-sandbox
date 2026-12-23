// What belongs to a wire, as shapes on the die, and the way of a signal through them.
//
// marks.js asks here for everything it lights up: the pieces of a net, the lines by which a
// net goes on inside a memory block, a transistor with its source and drain, and for a wave
// the order in which the pieces of a net are reached from the gate that drives it.
import { LINES_W, NO_NET } from "./data.js";
import { ROLES } from "./renderer.js";

export const PIECE = 8;                  // numbers of 16 bits per piece: x0, y0, x1, y1, net, 0, 0, 0; the format of MARK_VS
const TINY = 6;                          // lambda; contacts and vias, which cannot be seen from far away
const WIRE = /^(poly|m\d)$/;
// Neighbours among the layers of a net: a contact or via joins the layers beside it in this list.
const LEVEL = { ndiff: 0, pdiff: 0, poly: 0, cont: 1, m1: 2, v1: 3, m2: 4, v2: 5, m3: 6, v3: 7, m4: 8, v4: 9, m5: 10 };
const SQUARE = 64;                       // lambda; pieces of a net are sorted into squares of this size to find neighbours
const SIDE = 6;                          // lambda; so much of source and drain is shown beside a gate at most
const LONG = 48;                         // lambda; longer than a memory cell, so a part of a line and not a piece in a cell

export class Wiring {
  constructor(chip) {
    this.chip = chip;
    this.packNets();
    this.boxes = new Map();                      // line of a memory block -> its rectangles
    this.blocks = [];                            // for each memory block the shapes on its lines
    this.linesOf = new Map();                    // net -> lines of memory blocks that are the same wire
    for (const [net, at] of chip.macroPins) this.linesOf.set(net, [...(this.linesOf.get(net) ?? []), at]);
    this.driver = new Int32Array(chip.nets.length).fill(-1);       // net -> the gate that drives it
    this.readers = new Map();                    // net -> the gates that read it
    const { cells } = chip;
    for (let i = 0; i < cells.count; i++) {
      const { inputs, outputs } = chip.cellTypes[cells.types[cells.type[i]]];
      cells.pins[i].forEach((net, k) => {
        if (net === NO_NET || net < 2) return;
        if (k >= inputs.length) { if (k < inputs.length + outputs.length) this.driver[net] = i; return; }
        const list = this.readers.get(net);
        if (list) list.push(i); else this.readers.set(net, [i]);
      });
    }
  }

  /** The rectangles of all nets again, net after net, the large ones of a net before its contacts. So
   *  the shapes of net n are one stretch of memory: start[n] .. large[n] .. start[n + 1]. The supply is
   *  left out: it is everywhere. spot: for each net a point on its longest piece, and how far the net reaches. */
  packNets() {
    const { rects, nets, layerNames, netRects } = this.chip, { x0, y0, x1, y1, layerOf } = rects, useful = layerNames.map((name) => name in LEVEL);
    const start = this.start = new Uint32Array(nets.length + 1), large = this.large = new Uint32Array(nets.length);
    for (let n = 2; n < nets.length; n++) {
      let count = 0;
      for (const i of netRects(n)) if (useful[layerOf[i]]) count++;
      start[n + 1] = start[n] + count;
    }
    const pieces = this.pieces = new Int16Array(PIECE * start[nets.length]), layer = this.layer = new Uint8Array(start[nets.length]), spot = this.spot = new Int16Array(3 * nets.length);
    for (let n = 2; n < nets.length; n++) {
      let head = start[n], tail = start[n + 1], longest = -1, a = 32767, b = 32767, c = -32768, d = -32768;
      for (const i of netRects(n)) if (useful[layerOf[i]]) {
        const size = Math.max(x1[i] - x0[i], y1[i] - y0[i]), k = size > TINY ? head++ : --tail, o = PIECE * k;
        pieces[o] = x0[i]; pieces[o + 1] = y0[i]; pieces[o + 2] = x1[i]; pieces[o + 3] = y1[i]; pieces[o + 4] = n;
        layer[k] = layerOf[i];
        a = Math.min(a, x0[i]); b = Math.min(b, y0[i]); c = Math.max(c, x1[i]); d = Math.max(d, y1[i]);
        if (size > longest) { longest = size; spot[3 * n] = (x0[i] + x1[i]) >> 1; spot[3 * n + 1] = (y0[i] + y1[i]) >> 1; }
      }
      large[n] = head;
      spot[3 * n + 2] = longest < 0 ? -1 : Math.max(c - a, d - b);
    }
  }

  /** The long wires of a line inside a memory block, as rectangles on the die. The small pieces that
   *  repeat in every cell are left out, unless the line has nothing else. */
  lineBoxes(at) {
    const known = this.boxes.get(at);
    if (known) return known;
    const wires = [], pieces = [];
    for (const [n, cell] of this.shapesOn(Math.floor(at / LINES_W)).get(at % LINES_W) ?? []) {
      // The same shape in n cells beside or above each other: one wire, if each touches the next.
      const first = cell(0), next = cell(Math.min(1, n - 1)), third = cell(Math.min(2, n - 1)), k = n > 1 && next[1] === first[1] && next[3] === first[3] ? 0 : 1;
      const meets = (p, q) => p[1 - k] === q[1 - k] && p[3 - k] === q[3 - k] && p[k] <= q[k + 2] && q[k] <= p[k + 2];
      if (meets(first, next) && meets(next, third)) wires.push(around([first, cell(n - 1)])); else pieces.push([n, cell]);
    }
    const long = wires.filter(([a, b, c, d]) => Math.max(c - a, d - b) >= LONG);
    const boxes = joined(joined(long.length ? long : [...wires, ...pieces.flatMap(([n, cell]) => Array.from({ length: n }, (_, k) => cell(k)))], 0), 1);
    this.boxes.set(at, boxes);
    return boxes;
  }
  /** For every line of a memory block the shapes that lie on it: [how many cells, (k) => the shape in cell k]. */
  shapesOn(row) {
    if (this.blocks[row]) return this.blocks[row];
    const lines = this.blocks[row] = new Map(), add = (texel, n, cell) => { const list = lines.get(texel); if (list) list.push([n, cell]); else lines.set(texel, [[n, cell]]); };
    for (const a of this.chip.arrays) if (a.row === row && !a.when && a.template !== "ram_plate") for (const [layer, x0, y0, x1, y1, role] of this.chip.templates[a.template].rects) {
      const [source, base, stepI = 0, stepJ = 0, mod = 0, div = 0] = ROLES[role] ?? [0], shape = [x0, y0, x1, y1];
      if (source < 5 || !WIRE.test(layer)) continue;
      if (stepJ) for (let j = 0; j < a.ny; j++) add(base + j * stepJ, a.nx, (i) => placed(a, shape, i, j));
      else for (let i = 0; i < a.nx; i++) add(base + Math.floor((mod ? i % mod : i) / Math.max(1, div)) * stepI, a.ny, (j) => placed(a, shape, i, j));
    }
    return lines;
  }

  /** Piece i of the list `pieces`, as a rectangle. */
  box(i) { return this.pieces.subarray(PIECE * i, PIECE * i + 4); }

  /** The piece of a net that is nearest to a rectangle, and how far it is from it: [number of the piece, distance]. */
  nearest(net, [a, b, c, d]) {
    const { pieces, start } = this;
    let best = -1, least = Infinity;
    for (let i = start[net], o = PIECE * i; i < start[net + 1]; i++, o += PIECE) {
      const away = Math.max(pieces[o] - c, a - pieces[o + 2], 0) + Math.max(pieces[o + 1] - d, b - pieces[o + 3], 0);
      if (away < least) { least = away; best = i; }
    }
    return [best, least];
  }

  /** Where the signal of a net comes from, as rectangles: the gate that drives it, for a net inside a gate
   *  this gate, for an input of the chip its pad. Empty for the lines that memory blocks share. */
  sourceOf(net) {
    const { cells, nets, cellIndex, pads, rowHeight } = this.chip, name = nets[net];
    let gate = this.driver[net];
    // The name of a gate may contain dots, and so may that of a net inside it: "imm.sign11_n.Y.n1".
    for (let dot = name.indexOf("."); gate < 0 && dot >= 0; dot = name.indexOf(".", dot + 1)) gate = cellIndex.get(name.slice(0, dot)) ?? -1;
    if (gate >= 0) return [[cells.x[gate], cells.y[gate], cells.x[gate] + cells.w[gate], cells.y[gate] + rowHeight]];
    return pads.filter((p) => p.net === net).map((p) => [p.x, p.y, p.x + p.w, p.y + p.h]);
  }

  /** A transistor of chip.transistors as rectangles: the channel, then source and drain as far as they are its own. */
  transistor(i) {
    const { rects, transistors: t, pickGrid, transistorGrid, layerNames } = this.chip, layer = layerNames.indexOf(t.kind[i] ? "pdiff" : "ndiff");
    const box = [t.x0[i], t.y0[i], t.x1[i], t.y1[i]], [x0, y0, x1, y1] = box;
    let left = x0, right = x1;
    pickGrid.near(x0 - SIDE, y0, x1 + SIDE, y1, (r) => {
      if (rects.layerOf[r] !== layer || rects.y0[r] > y0 || rects.y1[r] < y1 || rects.x1[r] < x0 || rects.x0[r] > x1) return;
      left = Math.min(left, Math.max(rects.x0[r], x0 - SIDE)); right = Math.max(right, Math.min(rects.x1[r], x1 + SIDE));
    });
    transistorGrid.near(x0 - SIDE, y0, x1 + SIDE, y1, (o) => {                       // up to the middle between two gates
      if (o === i || t.y0[o] >= y1 || t.y1[o] <= y0) return;
      if (t.x1[o] <= x0) left = Math.max(left, Math.round((t.x1[o] + x0) / 2));
      if (t.x0[o] >= x1) right = Math.min(right, Math.round((t.x0[o] + x1) / 2));
    });
    return [box, [left, y0, x0, y1], [x1, y0, right, y1]].filter(([a, , b]) => b > a);
  }

  /** The way of a signal through a net. from: rectangles where it comes from. to: { rect, any }, where it is
   *  needed: at a transistor in there, first of all at its gate, or with `any` at any piece in there. Returns
   *    far     length of the way to the nearest place in `to`, or, if there is none, to the furthest end
   *    end     that place, as a point
   *    at      for every piece, this.start[net] + k, the length of the way to it. A few pieces hang together with
   *            the others only inside a memory block; they count as reached at the end
   *    entry   where on its long side it is reached
   *    path    the pieces of the way from the start to `end`, cut to what is used: { rect, at, entry, from, to } */
  run(net, from, to) {
    const { layer, chip: { layerNames } } = this, first = this.start[net], count = this.start[net + 1] - first, poly = layerNames.indexOf("poly");
    if (!count) throw new Error(`The wire ${this.chip.nets[net]} is not in the drawing`);
    const at = new Float32Array(count).fill(Infinity), ex = new Int16Array(count), ey = new Int16Array(count), parent = new Int32Array(count).fill(-1), done = new Uint8Array(count);
    const box = (k) => this.box(first + k), level = (k) => LEVEL[layerNames[layer[first + k]]];
    const touch = (p, q) => p[0] <= q[2] && p[2] >= q[0] && p[1] <= q[3] && p[3] >= q[1];
    const squares = new Map(), each = ([a, b, c, d], visit) => { for (let y = Math.floor(b / SQUARE); y <= Math.floor(d / SQUARE); y++) for (let x = Math.floor(a / SQUARE); x <= Math.floor(c / SQUARE); x++) visit(y * 4096 + x); };
    for (let k = 0; k < count; k++) each(box(k), (s) => { const list = squares.get(s); if (list) list.push(k); else squares.set(s, [k]); });

    const queue = [], reach = (k, d, x, y, by) => { if (d < at[k]) { at[k] = d; ex[k] = x; ey[k] = y; parent[k] = by; push(queue, [d, k]); } };
    const middle = ([a, b, c, d]) => [(a + c) / 2, (b + d) / 2];
    for (const region of from) for (let k = 0; k < count; k++) if (level(k) <= LEVEL.m1 && touch(box(k), region)) reach(k, 0, ...middle(box(k)), -1);
    if (!queue.length) {                           // nothing of it lies there, so it starts at the nearest piece
      const [mx, my] = middle(from[0] ?? box(0));
      let best = 0, least = Infinity;
      for (let k = 0; k < count; k++) { const [a, b, c, d] = box(k), away = Math.max(a - mx, mx - c, 0) + Math.max(b - my, my - d, 0); if (away < least) { least = away; best = k; } }
      const [a, b, c, d] = box(best);
      reach(best, 0, clamp(mx, a, c), clamp(my, b, d), -1);
    }
    const low = (k) => level(k) <= LEVEL.m1, gate = (k) => layer[first + k] === poly, some = (test) => { for (let k = 0; k < count; k++) if (test(k)) return true; return false; };
    const wanted = to.map(({ rect, any }) => ({ rect, fits: any ? () => true : some((k) => gate(k) && touch(box(k), rect)) ? gate : low }));
    let last = 0, goal = -1;
    while (queue.length) {
      const [, k] = pop(queue);
      if (done[k]) continue;
      done[k] = 1;
      last = k;
      const own = box(k), up = level(k);
      if (goal < 0 && wanted.some(({ rect, fits }) => fits(k) && touch(own, rect))) goal = k;
      each(own, (s) => { for (const o of squares.get(s) ?? []) {
        if (done[o] || !(layer[first + o] === layer[first + k] || Math.abs(level(o) - up) === 1)) continue;
        const other = box(o);
        if (!touch(own, other)) continue;
        const x = clamp(ex[k], Math.max(own[0], other[0]), Math.min(own[2], other[2])), y = clamp(ey[k], Math.max(own[1], other[1]), Math.min(own[3], other[3]));
        reach(o, at[k] + Math.abs(x - ex[k]) + Math.abs(y - ey[k]), x, y, k);
      } });
    }
    const upright = ([a, b, c, d]) => d - b > c - a, long = (k) => (upright(box(k)) ? ey[k] : ex[k]), path = [], tip = goal >= 0 ? goal : last;
    for (let k = tip, end = [ex[k], ey[k]]; k >= 0; end = [ex[k], ey[k]], k = parent[k]) {
      const [a, b, c, d] = box(k), [x, y] = end, half = Math.min(c - a, d - b) / 2;
      const rect = upright(box(k)) ? [a, Math.max(b, Math.min(ey[k], y) - half), c, Math.min(d, Math.max(ey[k], y) + half)] : [Math.max(a, Math.min(ex[k], x) - half), b, Math.min(c, Math.max(ex[k], x) + half), d];
      path.push({ rect: rect.map(Math.round), at: at[k], entry: long(k), from: [ex[k], ey[k]], to: end });
    }
    for (let k = 0; k < count; k++) if (!done[k]) { const [a, b] = box(k); at[k] = at[last]; ex[k] = a; ey[k] = b; }
    return { far: at[tip], end: [ex[tip], ey[tip]], at, entry: Int16Array.from({ length: count }, (_, k) => long(k)), path: path.reverse() };
  }

  /** The same at a glance, for waves of hundreds of wires, in which nobody can follow a single one: as if every
   *  piece were reached straight from the start. There is no path. */
  glance(net, from, to) {
    const { pieces, start, chip } = this, first = start[net], count = start[net + 1] - first, at = new Float32Array(count), entry = new Int16Array(count);
    if (!count) throw new Error(`The wire ${chip.nets[net]} is not in the drawing`);
    const [sx, sy] = middleOf(from[0] ?? this.box(first));
    let far = 0;
    for (let k = 0, o = PIECE * first; k < count; k++, o += PIECE) {
      const a = pieces[o], b = pieces[o + 1], c = pieces[o + 2], d = pieces[o + 3], x = sx < a ? a : sx > c ? c : sx, y = sy < b ? b : sy > d ? d : sy;
      at[k] = Math.abs(x - sx) + Math.abs(y - sy);
      entry[k] = d - b > c - a ? y : x;
      if (at[k] > far) far = at[k];
    }
    let end = [sx, sy], least = Infinity;
    for (const { rect } of to) { const [x, y] = middleOf(rect), away = Math.abs(x - sx) + Math.abs(y - sy); if (away < least) { least = away; end = [x, y]; } }
    return { far: Math.min(far, least), end, at, entry, path: null, way: [{ at: 0, from: [sx, sy], to: end }] };
  }
}

/** A rectangle of a template in cell (i, j) of its array, on the die. */
function placed(a, [x0, y0, x1, y1], i, j) {
  const turned = (mode, k) => mode === 3 || mode === (k & 1 ? 1 : 2);
  if (turned(a.flips[0], i)) [x0, x1] = [a.w - x1, a.w - x0];
  if (turned(a.flips[1], j)) [y0, y1] = [a.h - y1, a.h - y0];
  const x = a.x + i * a.dx, y = a.y + j * a.dy;
  return [x + x0, y + y0, x + x1, y + y1];
}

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

const middleOf = ([a, b, c, d]) => [(a + c) / 2, (b + d) / 2];
/** The box around some rectangles. */
export const around = (rects) => rects.reduce((p, q) => [Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.max(p[2], q[2]), Math.max(p[3], q[3])]);

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

// A heap of [length of the way, piece], the shortest way on top.
function push(heap, item) {
  let i = heap.push(item) - 1;
  for (let up; i > 0 && heap[up = (i - 1) >> 1][0] > item[0]; i = up) heap[i] = heap[up];
  heap[i] = item;
}
function pop(heap) {
  const top = heap[0], item = heap.pop();
  if (!heap.length) return top;
  let i = 0;
  for (let down; (down = 2 * i + 1) < heap.length; i = down) {
    if (down + 1 < heap.length && heap[down + 1][0] < heap[down][0]) down++;
    if (heap[down][0] >= item[0]) break;
    heap[i] = heap[down];
  }
  heap[i] = item;
  return top;
}
