// The guided dive: one camera movement from the whole chip down to one transistor and
// back, with a caption at every stop (docs/DIVE.md). It uses the running machine, so
// what is seen is what the game is doing. Whatever the viewer does ends it.
import { CLOCK } from "./engine.js";
import { RAM_BASE, ROW_BYTES, SCREEN_H, SCREEN_W } from "./places.js";
import { count, decode, round } from "./words.js";

const FLIGHT_SPEED = 1.5;                 // units of the flight path per second; the paper found 0.9 the most pleasant (camera.js)
const LAST_FLIGHT = 10;                   // seconds
const LONG_CARRY = [24, 12, 4];           // how many bits a carry should climb over; the longest that can be found soon
const LOOK_AHEAD = 40000;                 // cycles in which it is searched
const SLOW = 0.18;                        // cycles per second, slow enough to follow a wave
const CARRY_PACE = 0.06;                  // the same for the carry
const BIT = 5;                            // the bit of the adder that is shown
const CAPTION_ROOM = 0.2;                 // share of the window at the bottom that belongs to the caption when a thing is framed,
const CAPTION_HEIGHT = 120;               // but at least so many pixels: two lines of it and the space below them
// Pixels per lambda at which something is seen best (look.js and labels.js):
const STRIPES = 1.25;                     // the stripes of a pixel are still solid
const LINES = 2.2;                        // the source lines stand on their instructions
const LEAST_CELL = 3.2;                   // the places of an instruction can be told apart
const SYMBOLS = 2.9;                      // the gates have their symbols
// The lines of the game that move the piece. Another program shows any line that changes a variable.
const MOVES = [/^column = column - 1$/, /^column -= 1$/, /^column = column\b/];

/** The stops, in order. Every entry is a function, called when its turn comes, that returns
 *  { place, margin, rate, caption, stay }, and maybe more:
 *    margin   free share of the window at each side
 *    rate     clock cycles per second, or null if the zoom decides
 *    stay     seconds
 *    closest, least   bounds for the zoom
 *    below    share of the height that is kept free for the caption (none, or captionRoom
 *             if something is framed)
 *    seconds  how long the flight takes
 *    frame    place that gets a frame
 *    wires    nets that show their values while everything else steps back
 *    hold     the machine stands still during the flight */
export const STOPS = [
  ({ chip }) => ({ place: { whole: true }, margin: 0.015, rate: CLOCK, stay: 5.5, caption: `This is one computer chip, ${round(chip.die.w * chip.lambdaUm / 1000)} millimetres across. The game runs on it, and you see all of it at work.` }),
  (dive) => ({ place: dive.landing(), margin: 0.01, below: dive.captionRoom, rate: CLOCK, stay: 5, caption: "The screen is made of memory. Every pixel lies on top of the two memory cells that hold it." }),
  (dive) => ((dive.lit = { pixel: dive.litPixel() }), { place: dive.lit, frame: dive.lit, margin: 0.1, closest: STRIPES, rate: CLOCK, stay: 5, caption: "One pixel: a teal stripe and an amber stripe. Each stripe is one bit." }),
  ({ lit: { pixel: [x, y] } }) => { const cell = { ram: RAM_BASE + y * ROW_BYTES + (x >> 2), bit: 2 * (x & 3) + 1 }; return { place: cell, frame: cell, margin: 0.18, rate: CLOCK, stay: 6.5, caption: "Under the stripe, six transistors hold the bit. Two pairs lean against each other, and so they remember." }; },
  ({ places }) => ({ place: { area: "programMemory" }, margin: 0.03, rate: CLOCK, stay: 6, caption: `This is the program. Each row is one instruction, ${count(places.program.rom.length)} in all. The row that lights up is the one being carried out.` }),
  (dive) => ({ place: { function: dive.statement().fn }, margin: 0.04, closest: LINES, rate: 8, stay: 5.5, caption: "Close enough to read. The source line is printed over the instructions made from it." }),
  (dive) => { const row = { instruction: dive.instructionOf(dive.statement()) }; return { ...dive.rowView(row), frame: row, rate: 1, stay: 7, caption: `One instruction of the line \u201c${dive.statement().text}\u201d. Thirty\u2011two places. A transistor is a one, a gap is a zero.` }; },
  () => ({ place: { area: "processor" }, margin: 0.03, rate: 1, stay: 6, caption: "The instruction arrives here. Each clock cycle sends one wave through these gates, and that is one instruction." }),
  () => ({ place: { unit: "regs" }, margin: 0.03, rate: SLOW, frame: { unit: "regs" }, stay: 6, caption: "Fifteen numbers of 32 bits, one column each. Two are read and one is written in every cycle." }),
  (dive) => { dive.seekCarry(); return { place: { unit: "adder" }, margin: 0.03, rate: CARRY_PACE, hold: true, frame: { unit: "adder" }, wires: dive.chip.buses.get("adder.carry").nets, stay: 10, caption: "The adder. Watch the carry climb from bit to bit, as when you add on paper." }; },
  () => ({ place: { unit: "adder", bit: BIT }, margin: 0.12, least: SYMBOLS, rate: SLOW, frame: { unit: "adder", bit: BIT }, stay: 6.5, caption: "One bit of the sum: two XOR gates and three NAND gates." }),
  (dive) => ({ place: { cell: dive.nandGate() }, margin: 0.18, rate: SLOW, frame: { cell: dive.nandGate() }, stay: 6.5, caption: "One gate, four transistors. Its output is low only when both inputs are high." }),
  (dive) => { const one = { transistor: [dive.nandGate(), 0] }; return { place: one, frame: one, margin: 0.17, rate: SLOW, stay: 6.5, caption: `One transistor: a switch, ${dive.gateLength()} micrometres long. The chip has ${count(dive.machine.waves.transistors)} of them and nothing else.` }; },
  () => ({ place: { whole: true }, margin: 0.015, seconds: LAST_FLIGHT, stay: 6, caption: "All of it, again, at one million instructions per second." }),
];

export class Dive {
  /** parts: { chip, camera, machine, places, inspector, speed(rate or null),
   *  light(thing or null), caption(text or null), started(), ended() } */
  constructor(parts) { Object.assign(this, parts, { on: false, at: null }); }

  async play(stops = STOPS) {
    this.end();
    const run = this.run = {}, over = () => this.run !== run, { machine } = this;      // a second dive may have begun in the meantime
    this.on = true;
    this.started();
    for (const stop of stops) {
      // Engine T is loaded after the first picture. Nobody gets this deep before it is there, except on a slow line.
      while (!machine.waves) { await this.wait(0.2); if (over()) return; }
      const { place, margin, closest = Infinity, least = 0, rate = null, seconds = null, stay, caption, frame = null, wires = null, hold = false, below = frame ? this.captionRoom : 0 } = stop(this);
      this.speed(rate);
      machine.paused = hold;
      const rect = this.places.resolve(place);
      this.at = null;
      const arrived = await this.camera.flyTo(this.viewOf(rect, margin, below, least, closest), { speed: FLIGHT_SPEED, seconds });
      if (over()) return;
      if (!arrived) return this.end();
      machine.paused = false;
      this.at = { x: (rect[0] + rect[2]) / 2, y: (rect[1] + rect[3]) / 2 };        // what the stop is about; main.js names it at the top
      this.light(frame && { outline: this.outlineOf(frame), shapes: () => (wires ?? []).flatMap((net) => this.inspector.netShapes(net).map((r) => [...r, net])), live: true });
      this.caption(caption);
      await this.wait(stay);
      if (over()) return;
      this.caption(null);
      this.light(null);
    }
    this.end();
  }

  end() {
    if (!this.on) return;
    this.on = false;
    this.run = this.at = null;
    this.waiting?.done();
    this.waiting = null;
    this.machine.paused = false;
    this.caption(null);
    this.light(null);
    this.speed(null);
    this.ended();
  }

  get captionRoom() { return Math.max(CAPTION_ROOM, CAPTION_HEIGHT / this.camera.freeHeight); }

  /** The view of a rectangle in the window without its lowest part (`below`: share of the height). */
  viewOf(rect, margin, below, least, closest) {
    const { camera } = this, view = camera.viewOf(rect, margin), height = camera.freeHeight;
    view.z = Math.max(least, Math.min(view.z, closest, height * (1 - below) * (1 - 2 * margin) / (rect[3] - rect[1])));
    view.y -= below * height / 2 / view.z;
    return view;
  }

  /** Waits in time of the page, so that a hidden page does not run ahead. */
  wait(seconds) { return new Promise((done) => { this.waiting = { left: seconds, done }; }); }

  /** Called in every frame. */
  update(dt) {
    const w = this.waiting;
    if (w && (w.left -= dt) <= 0) { this.waiting = null; w.done(); }
  }

  outlineOf(place) { return place.unit && place.bit === undefined ? this.places.unitRows.get(place.unit) : [this.places.resolve(place)]; }

  // -- finding the places ------------------------------------------------------------------

  /** The lower part of the screen, where the pieces land, as much of it as the window can
   *  show in full width above the caption. */
  landing() {
    const { freeWidth, freeHeight } = this.camera, rows = Math.min(SCREEN_H, Math.round(SCREEN_W * freeHeight * (1 - this.captionRoom) / freeWidth));
    const [x0, , , y1] = this.places.pixel(0, SCREEN_H - rows), [, y0, x1] = this.places.pixel(SCREEN_W - 1, SCREEN_H - 1);
    return { rect: [x0, y0, x1, y1] };
  }

  /** A lit pixel, with both stripes if there is one, close to the middle of the bottom, where
   *  the pieces lie still. If the screen is dark, the pixel at that place. */
  litPixel() {
    const { ram } = this.machine.engine, at = [SCREEN_W / 2, SCREEN_H - 1];
    let best = at, least = Infinity;
    for (let y = 0; y < SCREEN_H; y++) for (let x = 0; x < SCREEN_W; x++) {
      const v = (ram[(y * SCREEN_W + x) >> 4] >>> (2 * (x & 15))) & 3, d = Math.hypot(x - at[0], 3 * (y - at[1])) + (v === 3 ? 0 : SCREEN_W);
      if (v && d < least) { least = d; best = [x, y]; }
    }
    return best;
  }

  /** The line of the program that moves the piece, or else one that changes a variable. */
  statement() {
    const { stmts, globals } = this.places.program.debug, names = new Set(globals.map((g) => g.name));
    const changes = stmts.filter((s) => s.kind === "assign" && names.has(s.target) && this.places.program.debug.stmt.includes(s.id));
    const found = MOVES.map((line) => changes.find((s) => line.test(s.text))).find(Boolean) ?? changes[0];
    if (!found) throw new Error("The program has no line that changes a variable");
    return found;
  }
  /** The instruction of a statement that does the arithmetic, or else its last one. */
  instructionOf({ id }) {
    const { debug, rom } = this.places.program, own = [...rom.keys()].filter((i) => debug.stmt[i] === id);
    return own.find((i) => /^op/.test(decode(rom[i]).kind)) ?? own.at(-1);
  }
  /** One row of the program with its source line at the left and its text at the right. A
   *  window that is too small for all of it shows the middle. */
  rowView(row) {
    const [x0, y0, x1, y1] = this.places.resolve(row), wide = x1 - x0, all = [x0 - 0.3 * wide, y0, x1 + 0.36 * wide, y1], room = this.camera.freeWidth / LEAST_CELL;
    return room > all[2] - all[0] ? { place: { rect: all }, margin: 0 } : { place: { rect: [(x0 + x1 - room) / 2, y0, (x0 + x1 + room) / 2, y1] }, margin: 0 };
  }

  nandGate() {
    const { cells } = this.chip, i = cells.names.findIndex((_, k) => cells.unit[k] === "adder" && cells.bit[k] === BIT && cells.types[cells.type[k]] === "NAND2");
    if (i < 0) throw new Error(`Bit ${BIT} of the adder has no NAND gate`);
    return cells.names[i];
  }
  /** Length of a transistor's gate in micrometres: the short side of the crossing. */
  gateLength() { const { transistors: t, lambdaUm } = this.chip; return round(Math.min(t.x1[0] - t.x0[0], t.y1[0] - t.y0[0]) * lambdaUm); }

  /** Goes to the next cycle in which a carry climbs over many bits that had none before, in
   *  an instruction that asks for the sum. */
  seekCarry() {
    for (const bits of LONG_CARRY) {
      let before = 0;
      const climbs = (word) => {
        const carry = word("adder.carry"), fresh = carry & ~before;
        before = carry;
        if (!(word("regwrite") & 1) || word("result") !== word("sum")) return false;
        for (let k = 0, length = 0; k < 32; k++) if ((length = (fresh >>> k) & 1 ? length + 1 : 0) >= bits) return true;
        return false;
      };
      if (this.machine.seek(climbs, LOOK_AHEAD)) return;
    }
  }
}
