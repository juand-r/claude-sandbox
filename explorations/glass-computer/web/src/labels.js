// Writes on the chip, on a canvas above the picture. What is written depends only on
// what fits: a label appears when its thing has become large enough for it, and all
// of them fade, none pops. Text and places come from words.js and places.js.
import { LAYERS, fade } from "./look.js";
import { NO_NET } from "./data.js";
import { strokeSymbol } from "./symbols.js";
import { Thread } from "./thread.js";
import { KEY_NAMES, REGISTER, count, explainInstruction, gateName, number } from "./words.js";
import { RAM_BASE, ROW_BYTES, SCREEN_BYTES } from "./places.js";

const INK = "#f3ebdd", DIM = "#b9b0a1", AMBER = "#ffc07a", TEAL = "#7fe0dd", SHADE = "6,6,8";
const EASE = 0.12;                        // seconds in which a label that lost its room fades
const FN_NAMES = [0.1, 0.16];             // zoom at which the names of the longest functions fit over their rows
const FN_TITLES = [0.7, 1.0];             // zoom at which its source line, "fun name():", takes the place of the name
const FN_ASIDE = [1.0, 1.7];              // zoom at which a function's name appears beside its bits
const SOURCE_ASIDE = [2.3, 3.5];          // the same for source lines; the assembly text comes at this point
const TWO_LINES = [34, 39];               // height of a row, in pixels, at which its explanation comes under the instruction
const DIGITS = [2.8, 3.4];                  // zoom at which the bits of the program show their 0 or 1
const GATE_SYMBOL = [2.0, 2.9], GATE_LEAVES = [8, 13];
const PIN_NAMES = [4.2, 5.5], WIRE_NAMES = [3.5, 4.1], SWITCH_NAMES = [8, 11];
const RAM_BYTES = 6144;
const PARTS = [6.5, 9];                   // zoom at which the parts of a memory cell get their names
const AWAY = [1.08, 1.5];                 // measured in the zoom of the whole chip: where the names of the regions go and those of the units come
const UNIT_NAMES = [0.5, 0.7], UNIT_VALUES = [1, 1.25];      // measured in the zoom at which the processor fills the window
const BESIDE = 200;                       // pixels; with so much room on both sides the names of the regions stand beside the chip
const LEFT = 24;                          // pixels between the left edge and the source lines
const TOP = 52;                           // pixels kept free at the top edge of a wide window, for the names of where one is
const SMALLEST = 13;                      // pixels; no text on the chip is smaller
const BY_THE_EDGE = 40, TALL = 0.25;      // a control that ends nearer to the right edge than so many pixels, and has this share of the height, narrows the window for the instruction texts
const SMALL_MARK = 40, FEW_MARKS = 60;    // pixels; no label covers a marked thing that is smaller, unless there are more than FEW_MARKS in the window
const SYMBOL_RANK = 10;                   // labels of a lower rank give way to gate symbols
const code = (px, weight = 400) => `${weight} ${Math.round(px * 2) / 2}px Code`;
const plate = (px, weight = 500) => `${weight} ${Math.round(px * 2) / 2}px Plate`;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const PAD_WORDS = { spk: "speaker", gnd: "ground", vdd: "power", clk: "clock", ...Object.fromEntries(KEY_NAMES.map((k, i) => [`key[${i}]`, k])) };

export class Labels {
  constructor(canvas, parts) {
    Object.assign(this, { canvas, pen: canvas.getContext("2d") }, parts);
    this.alphas = new Map();               // label -> how visible it is now
    this.widths = new Map();
    this.outline = [];                     // rectangles of the chip with a frame around them
    this.framed = [];                      // those that are drawn now, or still fading
    this.frameAlpha = 0;
    this.keepOut = [];                     // where the controls are: { x, y, w, h } in window pixels
    this.thread = new Thread(this);        // the line through the places of a story, see marks.js
    this.marked = [];                      // rectangles of the chip that are marked, if there are not too many
    this.grey = 0;                         // 1: the chip has no colour, so the writing on it has none either
    this.standing = new Map();              // region -> where its name stands now, see beside() and corner()
    this.prepareProgram();
    this.prepareRows();
  }

  resize(width, height, ratio) {
    if (this.width === width && this.height === height && this.ratio === ratio) return;
    Object.assign(this, { width, height, ratio });
    this.canvas.width = Math.round(width * ratio);
    this.canvas.height = Math.round(height * ratio);
    this.digitImages = null;
  }

  /** Runs of instructions that come from the same source line, inside one function and one bank. */
  prepareProgram() {
    const { debug, rom } = this.places.program, source = debug.source.split("\n");
    this.lines = [];
    this.lineOf = new Map();               // first instruction -> its run
    this.asmWidth = null;                  // measured again for the new texts
    const starts = new Set(debug.functions.map((f) => f.start)), titles = new Set(debug.functions.map((f) => f.line));
    for (let i = 0, first = 0; i < rom.length;) {
      let end = i + 1;
      if (starts.has(i) || !(i & 255)) first = i;            // where the name of the function stands
      while (end < rom.length && debug.line[end] === debug.line[i] && end & 255 && !starts.has(end)) end++;
      const line = debug.line[i], text = line ? source[line - 1].replace(/\s*#.*/, "") : "";
      this.lines.push({ start: i, end, line, first, title: titles.has(line), text: text.replace(/^ +/, (s) => " ".repeat(Math.max(0, s.length - 4) / 2)) });
      this.lineOf.set(i, this.lines.at(-1));
      i = end;
    }
  }

  /** Height of each bit of the datapath. */
  prepareRows() {
    const { cells } = this.chip;
    this.bitRow = [];
    for (let i = 0; i < cells.count; i++) if (cells.unit[i] === "adder" && cells.bit[i] >= 0) this.bitRow[cells.bit[i]] = cells.y[i];
  }

  // -- one frame ------------------------------------------------------------------

  draw(dt, lamp = 1) {
    const { pen, camera, ratio } = this;
    pen.setTransform(ratio, 0, 0, ratio, 0, 0);
    pen.clearRect(0, 0, this.width, this.height);
    this.items = [];
    this.symbols = [];                     // where gate symbols stand, which the names of wires must not cover
    this.asmColumn = [0, 0, 0];            // left and right end of the instruction texts, and how visible they are
    this.z = camera.z;
    this.away = fade(camera.z / camera.fit, ...AWAY);
    this.bounds = camera.bounds();
    this.step = 1 - Math.exp(-dt / EASE);
    const { left, right, top, bottom } = camera.inset;
    this.free = { l: left, t: Math.max(TOP, top + 8), r: this.width - right, b: this.height - bottom };      // the part of the window that no panel covers
    this.thread.arrange(dt, this.keepOut);
    this.taken = [...this.keepOut, ...this.thread.boxes, ...this.smallMarks()];
    this.one = blend(AMBER, INK, this.grey);              // the colours of a one, of a zero, and of what goes on now
    this.zero = blend(TEAL, DIM, this.grey);
    pen.globalAlpha = 1;
    this.frames(dt);                       // first, because it wipes the canvas
    this.regions();
    this.pads();
    this.functions();
    this.sourceLines();
    this.variables();
    this.units();
    this.memoryCells();
    this.gates();
    this.wires();
    this.switches();
    this.thread.drawLines(pen, lamp);
    this.place(lamp);
    this.thread.drawNumbers(pen, lamp);
  }

  /** One line around the thing the viewer points at. It follows the outer edge of all its
   *  rectangles together: they are painted, and their insides are wiped out again. */
  frames(dt) {
    const { pen, outline } = this, now = outline.length > 0;
    if (now) this.framed = outline;
    this.frameAlpha += ((now ? 1 : 0) - this.frameAlpha) * (1 - Math.exp(-dt / EASE));
    if (this.frameAlpha < 0.01) return;
    const boxes = this.framed.map((r) => this.box(r)).filter(Boolean);
    const paint = (grow, width) => { for (const b of boxes) { const g = Math.max(1.5, 3 - b.h / 8) + grow; pen.fillRect(b.l - g - width, b.t - g - width, b.w + 2 * (g + width), b.h + 2 * (g + width)); } };
    pen.globalAlpha = 1;
    pen.fillStyle = `rgb(${SHADE})`; paint(0, 2.8);
    pen.fillStyle = this.one; paint(0, 1.5);
    pen.globalCompositeOperation = "destination-out";
    paint(0, 0);
    pen.globalCompositeOperation = "destination-in";          // fades what is left as a whole
    pen.globalAlpha = this.frameAlpha;
    pen.fillRect(0, 0, this.width, this.height);
    pen.globalCompositeOperation = "source-over";
    pen.globalAlpha = 1;
  }

  /** Rectangle of the chip in window pixels, y down; null when it is outside. */
  box([x0, y0, x1, y1]) {
    const b = this.bounds;
    if (x1 < b[0] || x0 > b[2] || y1 < b[1] || y0 > b[3]) return null;
    const [l, t] = this.camera.toScreen(x0, y1), [r, d] = this.camera.toScreen(x1, y0);
    return { l, t, r, b: d, w: r - l, h: d - t, x: (l + r) / 2, y: (t + d) / 2 };
  }

  measure(text, font) {
    const key = font + text;
    let w = this.widths.get(key);
    if (w === undefined) {
      this.pen.font = font;
      w = this.pen.measureText(text).width;
      if (this.widths.size > 6000) this.widths.clear();
      this.widths.set(key, w);
    }
    return w;
  }

  /** Ask for a label. rows: [[text, font, colour, share], ...], where a share below 1
   *  is a row that is still coming in; (x, y) is its left, middle or right end and its
   *  vertical middle; rank: the higher one wins when two overlap;
   *  strip: opacity of a dark strip behind it, at least `wide` pixels wide; until: where the
   *  window ends for it, for a text that would run into something else; closed: it has gone from here, and fades. */
  add(id, x, y, rows, { align = "center", alpha = 1, rank = 0, strip = 0, turned = false, free = false, halo = true, gap = 1.22, wide = 0, until = Infinity, closed = false } = {}) {
    if (alpha < 0.01) return;
    let w = 0, h = 0;
    const sizes = rows.map(([text, font, , share = 1]) => { const size = parseFloat(font.split(" ")[1]) * share; w = Math.max(w, this.measure(text, font)); h += size * gap; return size; });
    const [bw, bh] = turned ? [h, w] : [w, h], left = align === "left" ? x : align === "right" ? x - bw : x - bw / 2;
    if (left > this.width || left + bw < 0 || y - bh / 2 > this.height || y + bh / 2 < 0) return;
    const cut = left + bw > until;
    this.items.push({ id, x: left, y: y - bh / 2, w: cut ? until - left : Math.max(bw, wide), h: bh, rows, sizes, align, alpha, rank, strip, turned, free, halo, gap, cut, closed });
  }

  /** The marked things that a label would hide. */
  smallMarks() {
    const boxes = this.marked.map((r) => this.box(r)).filter((b) => b && Math.max(b.w, b.h) < SMALL_MARK);
    return boxes.length > FEW_MARKS ? [] : boxes.map(({ l, t, w, h }) => ({ x: l - 4, y: t - 4, w: w + 8, h: h + 8 }));
  }

  /** Drops labels that would cover better ones, and draws the rest. */
  place(lamp) {
    const { pen, alphas, keepOut, step, taken } = this;
    this.items.sort((a, b) => b.rank - a.rank);
    const seen = new Set();
    for (const it of this.items) {
      const hit = meets(it), room = !it.closed && !(it.free ? keepOut : taken).some(hit) && !(it.rank < SYMBOL_RANK && this.symbols.some(hit));
      if (room && !it.free) taken.push(it);
      const was = alphas.get(it.id) ?? (it.free ? 1 : 0), now = room ? was + (1 - was) * step : was * (1 - step);
      seen.add(it.id);
      alphas.set(it.id, now > 0.995 ? 1 : now);
      it.shown = now * it.alpha * lamp;
    }
    for (const id of alphas.keys()) if (!seen.has(id)) alphas.delete(id);
    pen.textBaseline = "middle";
    pen.lineJoin = "round";
    for (let i = this.items.length - 1; i >= 0; i--) if (this.items[i].shown > 0.01) this.write(this.items[i]);
    pen.globalAlpha = 1;
  }

  write(it) {
    const { pen } = this;
    pen.globalAlpha = it.shown;
    if (it.strip) {
      pen.fillStyle = `rgba(${SHADE},${it.strip})`;
      const [px, py] = it.turned ? [2, 5] : [5, 2];
      pen.fillRect(it.x - px, it.y - py, it.w + 2 * px, it.h + 2 * py);
    }
    pen.save();
    if (it.cut) { pen.beginPath(); pen.rect(it.x - 5, it.y - 2, it.w + 10, it.h + 4); pen.clip(); }
    let { x, y } = it;
    if (it.turned) { pen.translate(it.x + it.w / 2, it.y + it.h / 2); pen.rotate(-Math.PI / 2); x = -it.h / 2; y = -it.w / 2; }
    const width = it.turned ? it.h : it.w;
    pen.textAlign = it.align;
    const tx = it.align === "left" ? x : it.align === "right" ? x + width : x + width / 2;
    it.rows.forEach(([text, font, colour, share = 1], k) => {
      const line = it.sizes[k] * it.gap, middle = y + line / share / 2;
      pen.globalAlpha = it.shown * share;
      pen.font = font;
      if (it.halo) { pen.strokeStyle = `rgba(${SHADE},.72)`; pen.lineWidth = 3.5; pen.strokeText(text, tx, middle); }
      pen.fillStyle = colour ?? INK;
      pen.fillText(text, tx, middle);
      y += line;
    });
    pen.restore();
  }

  line(x0, y0, x1, y1, colour, alpha, width = 1) {
    if (alpha < 0.01) return;
    const { pen } = this;
    pen.globalAlpha = alpha;
    pen.strokeStyle = colour;
    pen.lineWidth = width;
    pen.beginPath(); pen.moveTo(x0, y0); pen.lineTo(x1, y1); pen.stroke();
    pen.globalAlpha = 1;
  }

  // -- the whole chip ----------------------------------------------------------------

  regions() {
    const { z, camera, places, free, away: out } = this;
    const program = places.program.rom.length;
    const list = [                                   // the names of the functions take over from that of the program memory
      ["screen", "Screen", ["128 by 144 pixels.", "Each one lies on", "its own memory."], places.screen, "left", 0.42],
      ["working", "Working memory", ["1,536 bytes for", "the numbers of", "the program."], places.working, "left", 0.45],
      ["programMemory", "Program", [`${count(program)} instructions,`, "one to a row."], places.programMemory, "right", 0.3],
      ["processor", "Processor", ["One instruction in", "one clock cycle."], places.processor, "right", 0.5],
      ["tables", "Tables", ["Shapes and colours."], places.tables, "right", 0.6],
    ];
    const die = this.box(places.whole), wide = die && Math.min(die.l - free.l, free.r - die.r) > BESIDE, taken = [...this.taken];
    for (const [id, name, more, rect, side, at] of list) {
      const b = this.box(rect);
      if (!b) continue;
      const own = this.standing.get(id) ?? this.standing.set(id, {}).get(id);
      let beside = false;
      if (wide && out < 1) {
        // A leader from the margin to the edge of the region, as on an annotated photograph.
        const left = side === "left", x = left ? die.l - 26 : die.r + 26, texts = [[name, plate(15, 600)], ...more.map((t) => [t, plate(SMALLEST, 400), DIM])], found = this.beside(b, at, x, left, texts, taken);
        beside = !!found && out < 0.5;
        if (found) { own.rows = found.rows; own.share = own.share === undefined || camera.calm ? found.share : own.share + (found.share - own.share) * this.step; }
        if (own.rows) {
          const y = b.t + b.h * own.share;
          this.line(left ? x + 6 : x - 6, y, left ? b.l + 2 : b.r - 2, y, INK, 0.5 * (1 - out) * (this.alphas.get(`margin ${id}`) ?? 0));
          this.add(`margin ${id}`, x, y + 8 * (own.rows.length - 1) - 1, own.rows, { align: left ? "right" : "left", alpha: 1 - out, rank: 50, halo: false, closed: !found });
        }
      }
      // Else on the chip itself, while the region is still seen as a whole. On the screen it would lie on the picture.
      if (id === "screen") continue;
      const size = clamp(b.w * 0.075, SMALLEST, 17), font = plate(size, 600), w = this.measure(name, font), leaves = 1 - fade(b.h / this.height, 0.75, 1.4);
      const alpha = leaves * fade(b.w / (w + 16), 1, 1.2) * (id === "programMemory" ? 1 - fade(z, ...FN_NAMES) : 1);
      if (alpha < 0.01) continue;
      const l = Math.max(b.l, free.l) + 9, r = Math.min(b.r, free.r) - 9, t = Math.max(b.t, free.t) + size * 0.95, d = Math.min(b.b, free.b) - size * 0.95, corners = [[l, t], [r - w, t], [l, d], [r - w, d]];
      const open = ([x, y]) => !taken.some(meets({ x, y: y - size * 0.61, w, h: size * 1.22 }));
      // It stays in its corner of the region until something else needs the place there.
      if (own.corner === undefined || !open(corners[own.corner])) own.corner = Math.max(0, corners.findIndex(open));
      corners.forEach(([x, y], k) => this.add(`region ${id} ${k}`, x, y, [[name, font]], { align: "left", alpha, rank: 40, closed: beside || k !== own.corner || t > d }));      // t > d: too little of the region is free
    }
  }

  /** Where the name of a region finds room beside the chip: as near as possible to the height it should have, at x,
   *  first with all its texts, then the name alone. Returns { rows, share }, the height as a share of the region, or null. */
  beside(b, at, x, left, texts, taken) {
    const { free } = this, STEP = 8;                 // pixels between two heights that are tried
    for (const rows of [texts, texts.slice(0, 1)]) {
      const w = Math.max(...rows.map(([text, font]) => this.measure(text, font))), h = 18 + 16 * (rows.length - 1), l = left ? x - w : x;
      if (l < free.l + 8 || l + w > free.r - 8) continue;
      for (let i = 0; i * STEP < 2 * b.h; i++) {
        const y = b.t + b.h * at + (i & 1 ? 1 : -1) * Math.ceil(i / 2) * STEP, box = { x: l, y: y - 9, w, h };
        if (y < b.t + 6 || y > b.b - 6 || box.y < free.t || box.y + h > free.b || taken.some(meets(box))) continue;
        taken.push({ ...box, y: box.y - 2 * STEP, h: h + 4 * STEP });      // the next one keeps its distance
        return { rows, share: (y - b.t) / b.h };
      }
    }
    return null;
  }

  pads() {
    const { pads } = this.chip, name = (p) => PAD_WORDS[p.name] ?? p.name;
    const w = pads[0].w * this.z, font = plate(clamp(w * 0.24, SMALLEST, 17), 600);
    const alpha = fade(w / (Math.max(...pads.map((p) => this.measure(name(p), font))) + 4), 0.92, 1.02) * (1 - fade(w, 500, 900));      // all of them or none
    for (const p of pads) {
      const b = this.box([p.x, p.y, p.x + p.w, p.y + p.h]);
      if (b) this.add(`pad ${p.name}`, b.x, b.y, [[name(p), font, "#17130f"]], { alpha, rank: 30, halo: false });
    }
  }

  // -- program ------------------------------------------------------------------------

  functions() {
    const { z, places } = this, side = fade(z, ...FN_ASIDE), names = fade(z, ...FN_NAMES);
    this.named = new Map();                // first instruction -> down to where its name reaches, and how visible it is
    if (!names) return;
    for (const f of places.program.debug.functions) for (const part of places.instructions(f.start, f.end)) {
      const bank = places.banks[part.start >> 8], decoder = bank.x - bank.macro.x, [x0, y0, x1, y1] = part.rect, b = this.box([x0 - decoder, y0, x1, y1]);
      if (!b) continue;
      const bits = b.l + decoder * z, name = f.name.replace(/^_/, "");
      this.line(bits, Math.round(b.t) + 0.5, b.r, Math.round(b.t) + 0.5, INK, 0.4 * fade(z, 0.1, 0.25) * (1 - fade(z, 3, 6)));
      const size = clamp(b.h * 0.6, SMALLEST, 15), font = plate(size, 600), room = Math.min(b.h / (size * 1.1), (b.r - bits + 0.8 * decoder * z) / this.measure(name, font));      // it may run over the row decoder of the next block
      const own = this.lineOf.get(part.start), alpha = names * fade(room, 1, 1.25) * (1 - side) * (1 - (own.title ? this.lineAlpha(own, b.r - bits) : 0));
      this.add(`fn ${part.start}`, bits + 4, b.t + size * 0.72 + 1, [[name, font]], { align: "left", alpha, rank: 20 });
      this.named.set(part.start, { bottom: b.t + size * 1.3, alpha });
      // Close up it stands beside the bits, if there is room.
      const title = f.line ? `${f.name}(${f.params.join(", ")})` : name, margin = bits - 12 - this.measure(title, code(SMALLEST, 500));
      if (side && margin > 4) this.add(`fnside ${part.start}`, bits - 12, clamp(b.t + 9, this.free.t, Math.max(this.free.t, b.b - 9)), [[title, code(SMALLEST, 500)]], { align: "right", alpha: side * (1 - 0.999 * fade(z, ...SOURCE_ASIDE)), rank: 22 });
    }
  }

  /** Size of a source line over its bits, in a box of the window, and how visible it is. The
   *  letters are lower than their line, so a line may be a little higher than its box. */
  lineSize(g, h, w) { return Math.min(14.5, h * 1.1, (w - 10) / (g.text.length * 0.6)); }
  lineAlpha(g, w) { return g.text ? fade(this.lineSize(g, 8 * this.z * (g.end - g.start), w), 10, 12) * (g.title ? fade(this.z, ...FN_TITLES) : 1) : 0; }

  sourceLines() {
    const { z, machine, places, pen } = this, row = 8 * z;
    if (z < 0.4) return;
    const aside = fade(z, ...SOURCE_ASIDE), now = machine.instruction, calm = machine.rate < 40 && !machine.asleep;
    for (const g of this.lines) {
      const [part] = places.instructions(g.start, g.end), b = this.box(part.rect);
      if (!b) continue;
      const active = calm && now >= g.start && now < g.end;
      if (g.text) {
        // First the line stands on its bits, on a dark strip of its own, so that the bits stay
        // visible between the lines. Then it moves out to the left, beside its first row.
        const name = this.named.get(g.first), covered = name && b.t < name.bottom ? name.alpha : 0;
        const size = this.lineSize(g, b.h, b.w), alpha = this.lineAlpha(g, b.w) * (1 - covered), font = code(aside ? Math.max(size, SMALLEST) : size), text = g.text.trim();
        const indent = this.measure(g.text, font) - this.measure(text, font), wide = this.measure(text, font), out = Math.max(LEFT, b.l - 14 - wide), slide = (from, to) => from + (to - from) * aside;
        if (alpha > 0 && aside < 1) {
          pen.globalAlpha = 0.68 * alpha * (1 - aside);
          pen.fillStyle = active ? "#2b1b0a" : `rgb(${SHADE})`;
          pen.fillRect(b.l, b.t + 0.7, b.w, b.h - 1.4);
        }
        this.add(`line ${g.start}`, slide(b.l + 5 + indent, out), slide(b.y, b.t + Math.min(row, 40) / 2), [[text, font, active ? this.one : INK]], { align: "left", alpha: alpha + (1 - alpha) * aside, rank: 21, free: aside < 0.5, halo: aside > 0, strip: 0.6 * aside, until: aside ? slide(2 * this.width, this.asmPlace(b.r, row).x - 16) : Infinity });
        this.line(b.l - 6, b.t + 2, b.l - 6, b.b - 2, INK, 0.5 * aside);
      }
      if (aside > 0) this.assembly(g, b, row, aside, now, calm);
    }
    pen.globalAlpha = 1;
    this.digits();
  }

  /** Width of the longest instruction text, of the longest explanation, and of the longest source line. */
  get asmWidths() {
    const { asm, rom } = this.places.program;
    return this.asmWidth ??= [Math.max(...asm.map((t) => this.measure(t, code(15)))), Math.max(...rom.map((w, i) => this.measure(explainInstruction(w, i), plate(SMALLEST, 400)))),
      Math.max(...this.lines.map((g) => this.measure(g.text.trim(), code(SMALLEST))))];
  }
  /** The column of the instruction texts, beside bits that end at `right`: where it begins, how
   *  wide it is, and how visible the explanations are. They are left out where they would take
   *  the room of the source lines. */
  asmPlace(right, row) {
    const { free } = this, [short, long, source] = this.asmWidths, fits = (edge) => LEFT + source + 20 + long < edge;
    // The ruler of the zoom at the right edge stays free. What a lens closes for the labels is wider than half the window.
    const edge = Math.min(free.r, ...this.keepOut.filter((k) => k.x > (free.l + free.r) / 2 && k.x + k.w > free.r - BY_THE_EDGE && k.w < this.width / 2 && k.h > TALL * (free.b - free.t)).map((k) => k.x)) - 8;
    // First the column moves aside, then the explanations come in.
    const all = fits(edge), wide = short + (Math.max(short, long) - short) * (all ? fade(row, 26, TWO_LINES[0]) : 0);
    return { x: Math.min(right + 14, edge - wide), wide, wordy: all ? fade(row, ...TWO_LINES) : 0 };
  }

  assembly(g, group, row, alpha, now, calm) {
    const { program } = this.places, size = clamp(row * 0.42, SMALLEST, 15), { x, wide, wordy } = this.asmPlace(group.r, row);
    this.asmColumn = [x - 8, x + wide + 5, alpha];
    for (let i = g.start; i < g.end; i++) {
      const y = group.t + (i - g.start + 0.5) * row;
      if (y < -row || y > this.height + row) continue;
      const active = calm && i === now, text = program.asm[i], more = explainInstruction(program.rom[i], i);
      const rows = [[text, code(size, active ? 500 : 400), active ? this.one : INK]];
      if (wordy > 0) rows.push([more, plate(SMALLEST, 400), DIM, wordy]);
      this.add(`asm ${i}`, x, y, rows, { align: "left", alpha, rank: active ? 25 : 18, strip: 0.66, wide });
      if (active) { const t = group.t + (i - g.start) * row; this.line(group.l, t, group.r, t, this.one, 0.9 * alpha, 1.5); this.line(group.l, t + row, group.r, t + row, this.one, 0.9 * alpha, 1.5); }
    }
  }

  /** The 0 or 1 of every program bit, from two small pictures because there are many. */
  digits() {
    const alpha = fade(this.z, ...DIGITS) * (1 - fade(this.z, 11, 14));
    if (alpha <= 0) return;
    const { pen, bounds, places } = this, { rom } = places.program;
    for (const a of places.banks) {
      const i0 = Math.max(0, Math.floor((bounds[0] - a.x) / 8)), i1 = Math.min(31, Math.floor((bounds[2] - a.x) / 8));
      const j0 = Math.max(0, Math.floor((a.y + 8 - bounds[3]) / 8)), j1 = Math.min(255, Math.floor((a.y + 8 - bounds[1]) / 8));
      if (i0 > i1 || j0 > j1) continue;
      const [one, zero] = this.digitPictures(), s = one.width / this.ratio, [left, right, covered] = this.asmColumn;
      for (let j = j0; j <= j1; j++) {
        const word = a.bank < 16 ? rom[a.bank * 256 + j] ?? 0 : places.program.tables[(a.bank - 16) * 256 + j] ?? 0;
        for (let i = i0; i <= i1; i++) {
          const [x, y] = this.camera.toScreen(a.x + 8 * i + 8, a.y - 8 * j);
          pen.globalAlpha = 0.9 * alpha * (x > left && x - s < right ? 1 - covered : 1);        // not under the instruction text
          pen.drawImage((word >>> i) & 1 ? one : zero, x - s, y - s, s, s);
        }
      }
      pen.globalAlpha = 1;
    }
  }
  digitPictures() {
    if (this.digitColour !== this.one) { this.digitColour = this.one; this.digitImages = null; }
    return this.digitImages ??= ["1", "0"].map((t) => {
      const c = document.createElement("canvas"), p = c.getContext("2d");
      c.width = c.height = Math.round(16 * this.ratio);
      p.scale(this.ratio, this.ratio);
      p.font = code(SMALLEST, 500); p.textAlign = "center"; p.textBaseline = "middle";
      p.strokeStyle = `rgba(${SHADE},.7)`; p.lineWidth = 3; p.lineJoin = "round";
      p.strokeText(t, 8, 8.5); p.fillStyle = t === "1" ? this.one : DIM; p.fillText(t, 8, 8.5);
      return c;
    });
  }

  // -- working memory --------------------------------------------------------------------

  variables() {
    const { z, places, machine } = this, { h: tall, dx: wide } = places.ram, cell = tall * z, size = clamp(cell * 0.4, SMALLEST, 15), high = fade(cell, 15, 19);
    if (!high) return;
    const view = machine.engine.ram, bytes = new DataView(view.buffer, view.byteOffset, view.byteLength);
    const read = (g, k) => { const at = g.addr - RAM_BASE + k * g.elem; return g.elem === 4 ? bytes.getInt32(at, true) : g.elem === 2 ? bytes.getUint16(at, true) : bytes.getUint8(at); };
    const { globals, memory } = places.program.debug;
    for (const g of globals) {
      if (g.addr < RAM_BASE + SCREEN_BYTES) continue;            // the screen is a variable too
      if (g.count === 1) { this.variable(g.name, read(g, 0), places.variable(g.name)[0], size, high); continue; }
      const each = 8 * g.elem * wide * z, widest = `${g.name}[${g.count - 1}] = ${"0".repeat(g.elem === 1 ? 3 : 5)}`;
      const singly = fade(each / (this.measure(widest, code(size)) + 8), 1, 1.2);
      if (singly < 1) for (const rect of places.variable(g.name)) {
        const b = this.box(rect);
        if (!b) continue;
        const first = (this.addressAt(rect) - g.addr) / g.elem, last = first + Math.round((rect[2] - rect[0]) / (8 * wide * g.elem)) - 1, text = `${g.name}[${first}] to [${last}]`;
        this.add(`array ${g.name} ${first}`, Math.max(b.l, 0) + 12, b.y, [[text, code(size)]], { align: "left", alpha: (1 - singly) * high * fade(b.w / (this.measure(text, code(size)) + 20), 1, 1.25), rank: 15, strip: 0.6 });
      }
      if (singly > 0) for (let k = 0; k < g.count; k++) this.variable(`${g.name}[${k}]`, read(g, k), places.variable(g.name, k)[0], size, singly * high);
    }
    if (memory?.variables === undefined) return;
    const rects = places.ramRange(RAM_BASE + SCREEN_BYTES + memory.variables, RAM_BYTES - SCREEN_BYTES - memory.variables), b = this.box(rects.at(-1).with(3, rects[1]?.[3] ?? rects[0][3]));
    if (b) this.add("stack", Math.max(b.l, 0) + 12, Math.max(b.t, this.free.t) + 26, [["stack", plate(15, 600)], ["what functions put aside while they call others", plate(SMALLEST, 400), DIM]], { align: "left", alpha: high * (1 - fade(z, 2, 4)), rank: 14, strip: 0.6 });
  }
  addressAt([x0, , , y1]) {
    const a = this.places.ram, column = Math.round((x0 - a.x) / a.dx), row = Math.round((a.y + a.h - y1) / a.h);
    return RAM_BASE + row * ROW_BYTES + column / 8;
  }
  variable(name, value, rect, size, alpha) {
    const b = this.box(rect);
    if (!b) return;
    // In the part of it that can be seen, so that it does not cover its neighbour.
    const text = `${name} = ${number(value)}`, w = this.measure(text, code(size)), l = Math.max(b.l, this.free.l), r = Math.min(b.r, this.free.r);
    // Where a story has its ring in the middle of the variable, the text stands beside it.
    const ring = this.thread.rings.find((s) => s.ax > l && s.ax < r && s.ay > b.t && s.ay < b.b), aside = w / 2 + 18;
    const x = !ring ? b.x : ring.ax + aside + w / 2 < r ? ring.ax + aside : ring.ax - aside;
    this.add(`var ${name}`, clamp(x, l + w / 2 + 5, r - w / 2 - 5), b.y, [[text, code(size), value ? INK : DIM]], { alpha: alpha * fade((r - l) / (w + 10), 1, 1.2) * (1 - fade(this.z, 5, 9)), rank: 16, strip: 0.6 });
  }

  // -- inside a memory cell --------------------------------------------------------------

  /** Middle of the largest piece of one node in a cell of an array, in window pixels. */
  part(a, i, j, layer, role) {
    this.parts ??= new Map();
    const key = `${a.template} ${layer} ${role}`;
    if (!this.parts.has(key)) {
      const area = (r) => (r[3] - r[1]) * (r[4] - r[2]);
      this.parts.set(key, this.chip.templates[a.template].rects.filter((r) => r[0] === layer && r[5] === role).sort((p, q) => area(q) - area(p))[0] ?? null);
    }
    const r = this.parts.get(key);
    if (!r) return null;
    const turned = (mode, k) => mode === 3 || mode === (k & 1 ? 1 : 2), x = (r[1] + r[3]) / 2, y = (r[2] + r[4]) / 2;
    return this.camera.toScreen(a.x + i * a.dx + (turned(a.flips[0], i) ? a.w - x : x), a.y + j * a.dy + (turned(a.flips[1], j) ? a.h - y : y));
  }

  /** Cells of an array in the window: [first column, last column, first row, last row]. */
  cellsInView(a) {
    const [x0, y0, x1, y1] = this.bounds, top = a.y + a.h;
    return [Math.max(0, Math.floor((x0 - a.x) / a.dx)), Math.min(a.nx - 1, Math.floor((x1 - a.x) / a.dx)), Math.max(0, Math.floor((top - y1) / -a.dy)), Math.min(a.ny - 1, Math.floor((top - y0) / -a.dy))];
  }

  memoryCells() {
    const { z, places, machine } = this, alpha = fade(z, ...PARTS);
    if (!alpha) return;
    const { ram } = places, words = machine.engine.ram, bitOf = (i, j) => (words[j * 8 + (i >> 5)] >>> (i & 31)) & 1;
    const [i0, i1, j0, j1] = this.cellsInView(ram), strip = 0.55, name = (text, at, id, more) => at && this.add(id, at[0], at[1], [[text, plate(SMALLEST, 500)]], { alpha, rank: 17, strip, ...more });
    if (i0 <= i1) for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const on = bitOf(i, j);
        for (const [role, v] of [["q", on], ["qb", 1 - on]]) {
          const at = this.part(ram, i, j, "m1", role);
          if (at) this.add(`node ${role} ${i} ${j}`, at[0], at[1], [[String(v), code(15, 500), v ? this.one : this.zero]], { alpha, rank: 19, strip });
        }
      }
      const at = this.part(ram, i0, j, "m3", "wl") ?? this.part(ram, i0, j, "poly", "wl");
      if (at) name(`word line ${j}`, [clamp(at[0], 60, 1e9) + 60, at[1]], `wl ${j}`);
    }
    if (j0 <= j1) for (let i = i0; i <= i1; i++) for (const [role, text] of [["bl", "bit line"], ["blb", "opposite bit line"]]) {
      const at = this.part(ram, i, j0, "m2", role);
      if (at) name(text, [at[0], this.height * 0.5 + (i & 1 ? 90 : -90)], `${role} ${i}`, { turned: true });
    }
    // In the program: a one is a transistor, a zero is a gap.
    const deep = fade(z, 11, 15), { rom, tables } = places.program;
    if (deep) for (const a of places.banks) {
      const [c0, c1, r0, r1] = this.cellsInView(a);
      for (let j = r0; j <= r1; j++) for (let i = c0; i <= c1; i++) {
        const one = ((a.bank < 16 ? rom[a.bank * 256 + j] : tables[(a.bank - 16) * 256 + j]) >>> i) & 1, b = this.box(places.arrayCell(a, i, j));
        if (b) this.add(`one ${a.bank} ${i} ${j}`, b.x, b.y, [[one ? "1" : "0", code(15, 500), one ? this.one : DIM], ...(z > 14 ? [[one ? "transistor" : "gap", plate(SMALLEST, 400), DIM]] : [])], { alpha: deep, rank: 10, align: "center" });
      }
    }
  }

  // -- processor ----------------------------------------------------------------------------

  /** How large a unit is, compared with the largest one: 0..1. */
  shareOf(id) {
    if (!this.shares) {
      const { cells } = this.chip, area = new Map();
      cells.unit.forEach((u, i) => area.set(u, (area.get(u) ?? 0) + cells.w[i]));
      const most = Math.max(...area.values());
      this.shares = new Map([...area].map(([u, a]) => [u, a / most]));
    }
    return this.shares.get(id);
  }

  units() {
    const { z, places, words, chip, free } = this, width = free.r - free.l, height = free.b - free.t, [px0, py0, px1, py1] = places.processor, full = Math.min(width / (px1 - px0), height / (py1 - py0));
    const names = this.away * fade(z / full, ...UNIT_NAMES), values = fade(z / full, ...UNIT_VALUES), leaves = 1 - fade(z, 2.6, 4);
    if (names * leaves <= 0) return;
    const inView = new Map();
    let all = 0;
    if (z > 0.7) chip.cellGrid.near(...this.bounds, (i) => { const u = chip.cells.unit[i]; inView.set(u, (inView.get(u) ?? 0) + 1); all++; });
    chip.units.forEach((u, i) => {
      if (u.id === "romsel" || u.id === "tabsel") return;
      const b = this.box(places.unit(u.id));
      if (!b) return;
      const share = all ? (inView.get(u.id) ?? 0) / all : 1, likely = names * leaves * fade(share + 1e-6, 0.05, 0.12);
      const l = Math.max(b.l, free.l), r = Math.min(b.r, free.r), t = Math.max(b.t, free.t), d = Math.min(b.b, free.b - 10), seen = fade(Math.max(d - t, 1) / Math.min(b.h, 120), 0.4, 0.9);
      const alpha = likely * seen;
      // Neighbours stand side by side, so their labels take turns in height.
      const rows = [[u.title, plate(14.5, 600)]], step = b.h > 260 ? (i % 4) * 46 : 0, now = values && words.unit(u.id);
      if (now) rows.push([now, code(SMALLEST), this.one, values]);
      const w = Math.max(...rows.map(([s, f]) => this.measure(s, f))), x = clamp((l + r) / 2, free.l + w / 2 + 12, free.r - w / 2 - 12), y = b.h > 260 ? Math.min(t + 26 + step, d - 14) : (t + d) / 2;
      if (b.h > 260) this.line(x, y + 20, x, Math.min(d, y + 46), INK, 0.35 * alpha);
      this.add(`unit ${u.id}`, x, y, rows, { alpha, rank: 20 + 4 * this.shareOf(u.id), strip: 0.6 });
    });
    this.registers();
    const bits = fade(z, 0.42, 0.6) * (1 - fade(z, 5, 9)), area = this.box(places.unit("adder"));
    if (bits > 0 && area) this.bitRow.forEach((y, k) => {
      const [, sy] = this.camera.toScreen(0, y + 40);
      if (sy > free.t + 6 && sy < free.b - 30) this.add(`bit ${k}`, free.l + 14, sy, [[`bit ${k}`, plate(SMALLEST, 500), DIM]], { align: "left", alpha: bits, rank: 26, strip: 0.55 });
    });
  }

  /** Name and value over the column of each register. In narrow columns the names stand at two
   *  heights by turns, so that each has the room of two columns. */
  registers() {
    const { z, places, machine, chip } = this, wide = chip.cells.w[places.registers[1][0]] * z, name = plate(clamp(0.6 * wide, SMALLEST, 14.5), 600), font = code(SMALLEST), widest = Math.max(...REGISTER.slice(1, 16).map((r) => this.measure(r, name)));
    const alpha = fade(2 * wide / (widest + 4), 1, 1.15) * (1 - fade(z, 9, 14)), values = wide > 50, stagger = 20 * (1 - fade(wide / (widest + 4), 1, 1.3));
    if (!alpha) return;
    this.registerPlaces ??= places.registers.flatMap((_, n) => [n]).sort((a, b) => places.register(a)[0] - places.register(b)[0]);
    places.registers.forEach((cells, n) => {
      const b = this.box(places.register(n));
      if (!b || b.w > 2 * this.chip.cells.w[cells[0]] * z) return;       // not drawn as one column
      const value = number(machine.engine.regs[n]), rows = [[REGISTER[n], name]];
      if (values && this.measure(value, font) + 6 < b.w) rows.push([value, font, this.one]);
      const y = Math.max(b.t, this.free.t) + 22 + stagger * (this.registerPlaces.indexOf(n) & 1);
      if (y < b.b) this.add(`register ${n}`, b.x, y, rows, { alpha, rank: 27, strip: 0.6 });
    });
  }

  gates() {
    const { z, chip, pen, bounds } = this, { cells } = chip;
    if (z < 1.3) return;
    const symbols = fade(z, ...GATE_SYMBOL) * (1 - fade(z, ...GATE_LEAVES)), seen = new Set();
    chip.cellGrid.near(...bounds, (i) => { seen.add(i); });
    for (const i of seen) {
      const b = this.box(this.places.cellRect(i));
      if (!b || b.r < 0 || b.l > this.width) continue;
      const type = cells.types[cells.type[i]], name = gateName(type), size = clamp(b.h * 0.11, SMALLEST, 15), font = plate(size, 600);
      const fits = fade(b.w / (this.measure(name, font) + 5), 1, 1.2) * (type === "REGBIT" ? fade(z, 2.2, 3) : fade(z, 1.3, 1.9));
      const deep = fade(z, ...GATE_LEAVES), pins = fade(z, ...PIN_NAMES) * (1 - fade(z, 26, 40));
      const middle = b.y - pins * b.h * 0.27, y = middle + symbols * Math.min(46, b.h * 0.19);      // up, out of the way of the values at the pins
      this.add(`gate ${i}`, deep ? Math.max(b.l, 0) + 12 + this.measure(name, font) / 2 : b.x, deep > 0.5 ? Math.max(b.t, this.free.t) + 16 : y, [[name, font]], { alpha: fits * (deep > 0.5 ? deep * 2 - 1 : 1 - deep * 2), rank: 12 });
      if (symbols > 0 && b.w > 24) {
        const s = clamp(Math.min(b.w * 0.36, b.h * 0.15), 9, 40);
        pen.globalAlpha = symbols;
        for (const [colour, width] of [[`rgba(${SHADE},.7)`, 5], [INK, 1.6]]) { pen.strokeStyle = colour; pen.lineWidth = width; strokeSymbol(pen, type, b.x, middle - s * 0.1, s); }
        pen.globalAlpha = 1;
        if (symbols > 0.3) this.symbols.push({ x: b.x - 1.4 * s, y: middle - 1.1 * s, w: 2.8 * s, h: 2 * s });
      }
      if (pins > 0) this.pinLabels(i, type, pins);
    }
  }

  /** Where a pin of a gate is: the largest piece of metal 1 of its net inside the gate. */
  pinPlace(i, k) {
    this.pinPlaces ??= new Map();
    const key = i * 16 + k;
    if (!this.pinPlaces.has(key)) {
      const { rects, cells, layerNames } = this.chip, net = cells.pins[i][k], [x0, y0, x1, y1] = this.places.cellRect(i), m1 = layerNames.indexOf("m1");
      let best = null, area = 0;
      for (const r of this.chip.netRects(net)) if (rects.layerOf[r] === m1 && rects.x0[r] >= x0 && rects.x1[r] <= x1 && rects.y0[r] >= y0 && rects.y1[r] <= y1) {
        const a = (rects.x1[r] - rects.x0[r]) * (rects.y1[r] - rects.y0[r]);
        if (a > area) { area = a; best = [(rects.x0[r] + rects.x1[r]) / 2, (rects.y0[r] + rects.y1[r]) / 2]; }
      }
      this.pinPlaces.set(key, best);
    }
    return this.pinPlaces.get(key);
  }
  pinLabels(i, type, alpha) {
    const t = this.chip.cellTypes[type], names = [...t.inputs, ...t.outputs, ...t.inout], { pins } = this.chip.cells;
    names.forEach((name, k) => {
      if (pins[i][k] === NO_NET) return;
      const at = this.pinPlace(i, k);
      if (!at) return;
      const [x, y] = this.camera.toScreen(...at), v = this.machine.netValue(pins[i][k]);
      this.add(`pin ${i} ${k}`, x, y, [[`${name} = ${v > 0.5 ? 1 : 0}`, code(SMALLEST, 500), v > 0.5 ? this.one : this.zero]], { alpha, rank: 13, strip: 0.55 });
    });
  }

  /** Names along the wires, like street names on a map. */
  wires() {
    const { z, chip, bounds } = this, alpha = fade(z, ...WIRE_NAMES);
    if (alpha <= 0) return;
    const { rects } = chip, [bx0, by0, bx1, by1] = bounds, seen = new Set();
    chip.pickGrid.near(...bounds, (i) => { seen.add(i); });
    for (const i of seen) {
      const net = rects.net[i], layer = chip.layerNames[rects.layerOf[i]];
      if (net < 2 || net === NO_NET || !LAYERS[layer].metal) continue;
      const x0 = Math.max(rects.x0[i], bx0), x1 = Math.min(rects.x1[i], bx1), y0 = Math.max(rects.y0[i], by0), y1 = Math.min(rects.y1[i], by1);
      const w = (x1 - x0) * z, h = (y1 - y0) * z, thick = Math.min(rects.x1[i] - rects.x0[i], rects.y1[i] - rects.y0[i]) * z, upright = h > w, size = SMALLEST;
      if (thick < 13 || w <= 0 || h <= 0) continue;
      const name = chip.nets[net], font = code(size), length = this.measure(name, font);
      if ((upright ? h : w) < length + 24) continue;
      // Labels stand on fixed places along the wire, so they move with the chip.
      const step = 2 ** Math.round(Math.log2(700 / z)), mid = (upright ? (y0 + y1) : (x0 + x1)) / 2, half = (length / 2 + 6) / z;
      const at = clamp(Math.round(mid / step) * step, (upright ? y0 : x0) + half, (upright ? y1 : x1) - half);
      const [sx, sy] = this.camera.toScreen(upright ? (rects.x0[i] + rects.x1[i]) / 2 : at, upright ? at : (rects.y0[i] + rects.y1[i]) / 2);
      this.add(`wire ${i}`, sx, sy, [[name, font, INK]], { alpha, rank: 4 + rects.layerOf[i] / 10, turned: upright, strip: 0.72, halo: false });
    }
  }

  switches() {
    const { z, chip, bounds } = this, alpha = fade(z, ...SWITCH_NAMES);
    if (alpha <= 0) return;
    const t = chip.transistors, seen = new Set();
    chip.transistorGrid.near(...bounds, (i) => { seen.add(i); });
    for (const i of seen) {
      const b = this.box([t.x0[i], t.y0[i], t.x1[i], t.y1[i]]);
      if (!b) continue;
      const p = t.kind[i] === 1, v = this.machine.netValue(t.net[i]), on = p ? v < 0.5 : v > 0.5, upright = b.h > b.w, size = clamp(Math.min(b.w, b.h) * 0.62, SMALLEST, 15);
      this.add(`switch ${i}`, b.x, b.y, [[on ? "on" : "off", plate(size, 600), on ? "#0d1512" : DIM]], { alpha, rank: 11, turned: upright, halo: !on });
    }
  }
}

/** Do two boxes of the window come too near to each other? */
const meets = (p) => (q) => p.x - 3 < q.x + q.w && p.x + p.w + 3 > q.x && p.y - 1.5 < q.y + q.h && p.y + p.h + 1.5 > q.y;

/** A colour between two others: a at 0, b at 1. */
function blend(a, b, t) {
  if (t <= 0 || t >= 1) return t <= 0 ? a : b;
  const [p, q] = [a, b].map((hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)));
  return `rgb(${p.map((v, i) => Math.round(v + (q[i] - v) * t)).join()})`;
}
