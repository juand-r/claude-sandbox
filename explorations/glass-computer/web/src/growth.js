// The strip of two worlds: how much differs, on a logarithmic clock.
//
// The clock begins when the program looks at the key. What lies before that, two flip-flops
// behind the pad and the rest of the program's sleep, has a short piece of its own at the left:
// on a logarithmic axis that begins with the press, a sleep of ten milliseconds would push
// everything that follows it together into nothing. For a broken gate the clock begins when its
// output is wrong for the first time.
//
// Three lanes, one above the other, say how many wires, bits of memory and pixels differ. Their
// height is logarithmic too: the lower edge is none, the upper edge all that the chip has.
// The whole strip is a slider.
import { CLOCK } from "./engine.js";
import { count, round } from "./words.js";

const NS = "http://www.w3.org/2000/svg";
const LANE = 24, GAP = 5, AXIS = 21;                   // pixels: a lane, the space between two, the numbers below
export const HEIGHT = 3 * LANE + 2 * GAP + AXIS;
const WIDE = 700;                                      // pixels; below this the strip leaves out what is not needed
const PADS_SHARE = 0.45;                               // part of the left piece for the two flip-flops; the rest is sleep
const LONG_WAIT = 2;                                   // cycles of sleep that are worth a word
const LETTER = 6.6;                                    // pixels, about the width of a letter below the strip
const DECADE = 62;                                     // pixels that a power of ten needs for a number of its own
const NUDGE = 1 / 60, LEAP = 1 / 8;                    // of the strip: arrow keys, page keys
const CLOSE = 13;                                      // pixels between two marks in a lane that would touch

/** A time in few letters: "8.6 µs", "290 µs", "14.7 ms", "3.2 s". */
export function brief(cycles) {
  const seconds = cycles / CLOCK;
  if (seconds < 0.9995e-3) return `${round(seconds * 1e6, 3)} \u00b5s`;
  if (seconds < 0.9995) return `${round(seconds * 1e3, 3)} ms`;
  return `${round(seconds, 3)} s`;
}

/** Between cycles and places on the strip. */
export class LogClock {
  /** down: the cycle of the press. look: the cycle in which the program read it, or null if it never
   *  did; then the clock begins with the press. until: the last cycle. width: pixels of the strip,
   *  before: of the piece before the look. delay: cycles that the press takes to the program, if it is awake. */
  constructor({ down, look, until, width, before, delay = 0 }) {
    Object.assign(this, { down, until, width, delay, zero: look ?? down, before: look === null ? 0 : before });
    this.span = Math.max(1, until - this.zero);
    this.slept = this.zero - down - delay;             // cycles in which the key was known to the chip but not to the program
    this.pads = this.slept <= 0 ? this.before : delay ? this.before * PADS_SHARE : 0;
  }
  x(cycle) {
    const { down, zero, before, width, span, slept, pads, delay } = this, after = cycle - zero;
    if (cycle <= down) return 0;
    if (after >= 0) return before + (width - before) * Math.log1p(Math.min(after, span)) / Math.log1p(span);
    const since = cycle - down;
    if (slept <= 0) return before * since / (zero - down);
    return since <= delay ? pads * since / delay : pads + (before - pads) * (since - delay) / slept;
  }
  cycleAt(x) {
    const { down, zero, before, width, span, slept, pads, delay } = this;
    if (x >= before) return zero + Math.min(span, Math.round(Math.expm1((x - before) / (width - before) * Math.log1p(span))));
    const at = Math.max(0, x);
    if (slept <= 0) return down + Math.round(at / before * (zero - down));
    return at < pads ? down + Math.round(delay * at / pads) : down + delay + Math.round((at - pads) / (before - pads) * slept);
  }
  /** Powers of ten of a microsecond, and their multiples: [{ x, label }], label only for the powers. */
  ticks() {
    const { zero, until, width, before, span } = this, perDecade = (width - before) / Math.max(1, Math.log10(1 + span)), every = Math.ceil(DECADE / perDecade), out = [];
    for (let k = 0; ; k++) for (let m = 1; m < 10; m++) {
      const cycle = zero + m * 10 ** k * CLOCK / 1e6;
      if (cycle > until) return out;
      const unit = k < 3 ? [10 ** k, "\u00b5s"] : k < 5 ? [10 ** (k - 3), "ms"] : [10 ** (k - 6), "s"];
      out.push({ x: this.x(cycle), label: m === 1 && k % every === 0 ? unit.join("\u202f") : null });
    }
  }
}

const svg = (tag, attributes = {}, ...children) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attributes)) e.setAttribute(k, v);
  e.append(...children);
  return e;
};
const make = (tag, className, ...children) => { const e = document.createElement(tag); e.className = className; e.append(...children); return e; };

export class Growth {
  /** box: the element to fill. totals: { wires, memory, pixels }, how many there are.
   *  on: { seek(cycle), visit(moment) }: the slider was moved, a mark was clicked. */
  constructor(box, totals, on) {
    Object.assign(this, { box, on, data: null, clock: null, cursor: 0, growing: false });
    // The second part of a name is left out where there is no room for it.
    this.lanes = [["wires", ["wires", "at once"], (p) => p.peak], ["memory", ["bits", "of memory"], (p) => p.memory], ["pixels", ["pixels"], (p) => p.pixels]].map(([key, name, of], k) => ({ key, name, of, total: totals[key], y: k * (LANE + GAP) + LANE }));
    this.picture = svg("svg", { "aria-hidden": "true" });
    this.time = make("b", "time");
    this.handle = make("i", "handle", this.time);
    this.track = make("div", "track");
    this.track.tabIndex = 0;
    for (const [k, v] of [["role", "slider"], ["aria-valuemin", 0], ["aria-valuemax", 100]]) this.track.setAttribute(k, v);
    this.marks = make("div", "marks");
    this.plot = make("div", "plot", this.picture, this.handle, this.track, this.marks);
    this.values = this.lanes.map(({ name: [short, rest] }) => { const number = make("b", ""); return { number, row: make("p", "", number, ` ${short}`, ...(rest ? [make("span", "", ` ${rest}`)] : [])) }; });
    this.legend = ["a", "b"].map((name) => make("p", name));
    box.replaceChildren(make("div", "legend", make("h2", "", "What differs"), ...this.legend), this.plot, make("div", "values", ...this.values.map(({ row }) => row)));
    this.listen();
    new ResizeObserver(() => this.draw()).observe(this.plot);
  }

  listen() {
    const { track } = this, set = (event) => { const r = track.getBoundingClientRect(); this.on.seek(this.clock.cycleAt(event.clientX - r.left)); };
    let held = false;
    track.addEventListener("pointerdown", (event) => { if (!this.clock || event.button > 0) return; track.setPointerCapture(event.pointerId); held = true; set(event); });
    track.addEventListener("pointermove", (event) => { if (held) set(event); });
    for (const type of ["pointerup", "pointercancel"]) track.addEventListener(type, () => { held = false; });
    track.addEventListener("keydown", (event) => {
      const by = { ArrowLeft: -NUDGE, ArrowDown: -NUDGE, ArrowRight: NUDGE, ArrowUp: NUDGE, PageDown: -LEAP, PageUp: LEAP, Home: -1, End: 1 }[event.key];
      if (!by || !this.clock) return;
      event.preventDefault();
      event.stopPropagation();
      this.nudge(by);
    });
  }
  /** How far a key moves the slider. */
  get step() { return NUDGE; }
  /** Moves the slider by a part of the strip, at least by one clock cycle. */
  nudge(by) {
    const { clock, cursor } = this, to = clock.cycleAt(clock.x(cursor) + by * clock.width);
    this.on.seek(to === cursor ? Math.min(clock.until, Math.max(clock.down, cursor + Math.sign(by))) : to);
  }

  /** data: { down, look, until, delay, words, points, moments, meet }. points: what differs at some
   *  moments, as Worlds.curve() returns it, with those before the look. moments: [{ id, lane, cycle,
   *  title }], to be marked and visited. meet: the cycle from which on nothing differs, or null.
   *  words: { start, wait, clock }: what happens at `down`, why nothing happens until the look, and
   *  what the slider is called. */
  show(data) { this.data = data; this.draw(); }

  /** Everything that does not follow the slider. */
  draw() {
    const { data, picture } = this, width = this.plot.clientWidth;
    if (!data || !width) return;
    const { down, look, until, delay, words, points, moments, meet } = data, roomy = width >= WIDE, slept = look === null ? 0 : look - down - delay;
    const clock = this.clock = new LogClock({ down, look, until, width, delay, before: slept > LONG_WAIT ? (roomy ? 150 : 56) : roomy ? 44 : 28 });
    this.track.setAttribute("aria-label", words.clock);
    const foot = 3 * LANE + 2 * GAP, layer = [], line = (x0, y0, x1, y1, name) => svg("line", { x1: x0, y1: y0, x2: x1, y2: y1, class: name });
    for (const { y, total, of } of this.lanes) {
      const high = (n) => y - LANE * Math.log1p(n) / Math.log1p(total);
      const path = points.map((p, i) => `${i ? "L" : "M"}${clock.x(p.cycle).toFixed(1)} ${high(of(p)).toFixed(1)}`).join("");
      if (points.length) layer.push(svg("path", { d: `${path}V${y}H${clock.x(points[0].cycle).toFixed(1)}Z`, class: "fill" }), svg("path", { d: path, class: "line" }));
    }
    this.cut = svg("rect", { x: 0, y: -2, width, height: foot + 4 });
    const still = [...this.lanes.map(({ y }) => line(0, y + 0.5, width, y + 0.5, "base"))];
    this.words = [];
    const word = (x, text, anchor = "middle") => { const node = svg("text", { x, y: foot + 17, "text-anchor": anchor }, text), w = LETTER * text.length, x0 = anchor === "start" ? x : x - w / 2; still.push(node); this.words.push({ node, x0, x1: x0 + w }); };
    let free = 0;                                      // from here on there is room for the next number
    const say = (x, text) => { const half = LETTER * text.length / 2; if (x - half < free || x + half > width) return; word(x, text); free = x + half + 10; };
    if (clock.before) {
      still.push(line(Math.round(clock.before) + 0.5, 0, Math.round(clock.before) + 0.5, foot + 5, "look"));
      if (slept > LONG_WAIT && roomy) { word(0, words.start, "start"); word((Math.max(clock.pads, LETTER * words.start.length) + clock.before) / 2 - 2, `${words.wait} ${brief(slept)}`); free = clock.before; }
    }
    for (const { x, label } of clock.ticks()) {
      still.push(line(x, foot, x, foot + (label ? 5 : 3), "tick"));
      if (label) say(x, label);
    }
    if (meet !== null && meet !== undefined) still.push(line(clock.x(meet), 0, clock.x(meet), foot, "meet"));
    picture.setAttribute("width", width);
    picture.setAttribute("height", HEIGHT);
    picture.replaceChildren(svg("clipPath", { id: "grown" }, this.cut), ...still, svg("g", { "clip-path": "url(#grown)" }, ...layer));
    this.placeMarks(moments);
    this.moveTo(this.cursor);
  }

  placeMarks(moments) {
    const last = {};
    this.marks.replaceChildren(...moments.map((m, i) => {
      const button = make("button", "", String(i + 1)), lane = this.lanes.find(({ key }) => key === m.lane);
      const x = Math.max(this.clock.x(m.cycle), (last[m.lane] ?? -Infinity) + CLOSE);
      last[m.lane] = x;
      button.type = "button";
      button.title = `${m.title}, ${this.say(m.cycle)}`;
      button.setAttribute("aria-label", button.title);
      button.style.left = `${x}px`;
      button.style.top = `${lane.y - LANE / 2}px`;
      button.onclick = () => this.on.visit(m);
      button.dataset.id = m.id;
      return button;
    }));
  }
  /** Which mark the page is at, or null. */
  set current(id) { for (const b of this.marks.children) b.toggleAttribute("aria-current", b.dataset.id === id); }

  /** The slider stands at this cycle. While `growing`, what lies to the right of it is not drawn yet. */
  moveTo(cycle) {
    this.cursor = cycle;
    const { clock } = this;
    if (!clock) return;
    const x = clock.x(cycle), text = this.say(cycle);
    this.handle.style.transform = `translateX(${x.toFixed(1)}px)`;
    if (this.time.textContent !== text) this.time.textContent = text;
    // The time stays inside the strip.
    const half = this.time.offsetWidth / 2, shift = Math.min(clock.width - half - x, Math.max(half - x, 0));
    this.time.style.transform = `translateX(calc(-50% + ${shift.toFixed(1)}px))`;
    for (const { node, x0, x1 } of this.words) node.toggleAttribute("hidden", x1 > x + shift - half && x0 < x + shift + half);
    this.cut.setAttribute("width", this.growing ? Math.max(0, x) : clock.width);
    for (const b of this.marks.children) b.hidden = this.growing && parseFloat(b.style.left) > x + 1;
    this.track.setAttribute("aria-valuenow", Math.round(100 * x / clock.width));
    this.track.setAttribute("aria-valuetext", text);
  }
  /** A moment in words, on the clock of this strip. */
  say(cycle) {
    const { clock: { zero, down }, data: { words: { start } } } = this;
    if (cycle <= down) return start;
    return cycle > zero && zero > down ? brief(cycle - zero) : `${start} + ${brief(cycle - down)}`;
  }

  /** What the two inks stand for: "with the press", "without it". */
  name(names) { names.forEach((name, k) => { this.legend[k].textContent = name; }); }

  /** What differs at the slider: { wires, memory, pixels }. */
  tell(now) {
    this.lanes.forEach(({ key }, k) => { const text = count(now[key]); if (this.values[k].number.textContent !== text) this.values[k].number.textContent = text; });
  }
}
