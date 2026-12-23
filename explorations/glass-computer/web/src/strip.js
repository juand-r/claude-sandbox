// The time strip along the foot of the window. It has one lane for each key and one bar for each
// press, from press to release, like the notes on the roll of a player piano. The present is at the
// right end. The handle stands at the moment that the chip shows.
//
// The strip is a canvas. For the keyboard and for screen readers it is a slider. It takes the
// presses from the record (past.js) and lets travel.js go to other moments. What other features
// can do with it: colours, point(), ticks and on, see docs/PAGE_MODULES.md, section 3.
import { CLOCK, TICK } from "./engine.js";
import { el } from "./ui.js";
import { KEY_NAMES, ago, capital } from "./words.js";

const TOP = 15, PITCH = 9, FOOT = 20;              // pixels: the row of numbers, one lane, the row of times
const LANES = PITCH * KEY_NAMES.length, HEIGHT = TOP + LANES + FOOT;
const LEFT = 36, RIGHT = 20;                       // pixels left free beside the lanes. At the left stand the signs of the keys
const OWN_BAR = 6, OTHER_BAR = 3, POINTED_BAR = 8; // pixels: height of a bar of the visitor, of the autopilot, and of one that is lifted out
const SHORTEST_BAR = [1, 3];                       // pixels: when much time is shown, and when little
const PER_SECOND = 48, FIRST_SPAN = 15;            // so many pixels are a second, but the strip shows so many seconds at least, until the visitor wants more or less
const LEAST_SPAN = 10;                             // seconds
const WHEEL = 0.0016, KEY_SPAN = 1.5;              // how much a pixel of the wheel, and a key, change this
const SLOP = 4;                                    // pixels: a pointer that has moved further drags
const NEAR = [6, 4], NEAR_FINGER = [16, 12];       // pixels beside and above a bar at which it still counts as meant
const SOFT = 0.09;                                 // seconds in which the strip gets used to another span
const LABEL_ROOM = 110, SECOND_ROOM = 5, MARK_ROOM = 20;          // pixels that a time, a second and a number need at least
const STEPS = [1, 2, 5, 10, 30, 60, 120, 300, 600, 1800, 3600];    // seconds between two times on the axis
const SECOND = 64 * TICK;                          // clock cycles. The arrow keys move by this much

const INK = "#efe7d9", INK2 = "#b3aa9b", INK3 = "#857d71", AMBER = "#f8b56a", GROUND = "#060608";
const WORDS = "400 13px Plate", STRONG = "500 13px Plate", NUMBERS = "500 13px Code";
const LATER = 0.4, BESIDE = 0.35;                  // how strong bars are that come after the moment shown, and those beside one that is lifted out
// The signs of the keys, 7 pixels large, around 0,0.
const SIGNS = ["M2.5 -3.5V3.5L-3 0Z", "M-2.5 -3.5V3.5L3 0Z", "M-3.5 -2.5H3.5L0 3Z", "M2.6 0.9A2.7 2.7 0 1 1 1.2 -2.4", "M-3.5 -3.5H3.5L0 1ZM-3.5 2.2H3.5V3.5H-3.5Z", "M-2.5 -2.5H2.5V2.5H-2.5Z"];
const TURN = 3, ARROW = "M0.2 -4.6L3.6 -2.2L0.4 -0.2Z";     // the sign for turning is a line with this tip, the others are filled

/** How long ago, in few letters. */
function brief(cycles) {
  const seconds = cycles / CLOCK;
  if (cycles < 1000) return cycles === 0 ? "now" : `${cycles} clock cycle${cycles === 1 ? "" : "s"} ago`;
  if (seconds < 0.995) return `${Math.round(seconds * 1000)} ms ago`;
  if (seconds < 99.95) return `${seconds.toFixed(1)} s ago`;
  const whole = Math.round(seconds);
  return `${Math.floor(whole / 60)} min ${whole % 60} s ago`;
}
const span = (seconds) => (seconds < 60 ? `${seconds} s` : seconds % 60 ? `${Math.floor(seconds / 60)} min ${seconds % 60} s` : `${seconds / 60} min`);
const clamp = (v, low, high) => Math.min(high, Math.max(low, v));

export class Strip {
  constructor(page) {
    const { machine, past, travel, lenses, calm } = page;
    Object.assign(this, { machine, past, travel, lenses, calm, marks: [], pointed: null, under: null, hover: null, dragging: false, drawn: "", width: 0 });
    this.colours = null;                           // Map(press.index -> colour): the bars take these colours
    this.on = null;                                // { point(press or null), choose(press) }: set by a lens while it is open
    this.chosen = null;                            // seconds that the visitor wants to see, or null
    this.pixels = 0;                               // pixels per second now; it follows the wish softly
    this.fingers = new Map();
    this.box = document.getElementById("strip");
    this.canvas = el("canvas", { tabIndex: 0 });
    this.context = this.canvas.getContext("2d");
    for (const [name, value] of Object.entries({ role: "slider", "aria-label": "Time strip", "aria-valuemin": 0 })) this.canvas.setAttribute(name, value);
    this.tip = el("div", { className: "tip", hidden: true });
    this.box.replaceChildren(this.canvas, this.tip, el("p", { className: "keys", textContent: "Arrows: one second. With Shift: from press to press, Enter opens one. Comma and full stop: one instruction. Plus and minus: more or less time." }));
    this.listen();
    addEventListener("resize", () => { this.width = 0; });
  }

  // -- what others can set --------------------------------------------------------------

  /** Small numbered marks, for the steps of a story: [{ cycle, label }, ...]. */
  get ticks() { return this.marks; }
  set ticks(list) { this.marks = list ?? []; }
  /** Lifts one press out, or none. */
  point(press) { this.pointed = press ?? null; }

  // -- from time to place, and back -----------------------------------------------------

  get right() { return this.width - RIGHT; }
  x(cycle) { return this.right - ((this.past.now - cycle) / CLOCK) * this.pixels; }
  /** The end of the tick at a place: there the program sleeps and the picture is finished. */
  cycleAt(x) {
    const { past } = this, wish = past.now - ((this.right - x) / this.pixels) * CLOCK;
    if (x >= this.right - 1) return past.now;
    return this.rest(clamp(wish, past.first, past.now));
  }
  rest(cycle) {
    const { first, now } = this.past, end = first + Math.max(0, Math.round((cycle - first - TICK + 2) / TICK)) * TICK + TICK - 2;
    return Math.min(now, end);
  }
  /** Seconds of machine time since power-up, and since the moment that is shown. */
  get whole() { return (this.past.now - this.past.first) / CLOCK; }
  get away() { return (this.past.now - this.travel.cycle) / CLOCK; }
  get span() {
    const wish = this.chosen ?? this.usual;
    return this.dragging ? wish : Math.max(wish, 1.04 * this.reach);
  }
  get usual() { return Math.max(FIRST_SPAN, (this.right - LEFT) / PER_SECOND); }
  /** Seconds back to the oldest thing that must be seen: the moment shown, numbers, coloured presses. */
  get reach() {
    const { travel, marks, pointed, colours, past } = this, coloured = colours && past.presses.find(({ index }) => colours.has(index));
    return (past.now - Math.min(travel.cycle, pointed?.down ?? Infinity, coloured?.down ?? Infinity, ...marks.map(({ cycle }) => cycle))) / CLOCK;
  }
  /** Shows more or less time, at most the whole run. */
  stretch(factor) { this.chosen = clamp((this.chosen ?? this.usual) * factor, LEAST_SPAN, Math.max(this.usual, 1.02 * this.whole)); }

  /** The press that is meant with a place, or null. */
  near(x, y, [across, along] = NEAR) {
    let best = null, least = Infinity;
    for (const press of this.visible()) {
      const [x0, x1] = this.bar(press), middle = TOP + PITCH * (press.key + 0.5);
      const dx = Math.max(x0 - x, 0, x - x1), dy = Math.max(0, Math.abs(y - middle) - PITCH / 2), far = dx + dy;
      if (dx <= across && dy <= along && far < least) { least = far; best = press; }
    }
    return best;
  }
  bar({ down, up }) {
    const x0 = this.x(down), shortest = clamp(this.pixels / 10, ...SHORTEST_BAR);
    return [x0, Math.min(Math.max(x0 + shortest, this.x(Math.min(up, this.past.now))), this.right + 1)];
  }
  /** The presses that are not wholly beyond the left end. */
  visible() {
    const { presses, now } = this.past, first = now - ((this.right - LEFT) / this.pixels) * CLOCK;
    return presses.filter(({ up }) => up > first);
  }

  // -- pointer and keys --------------------------------------------------------------------

  listen() {
    const { canvas, travel, fingers } = this, at = (event) => { const r = canvas.getBoundingClientRect(); return [event.clientX - r.left, event.clientY - r.top]; };
    let start = null, pinch = null;
    const apart = () => { const [a, b] = [...fingers.values()]; return Math.max(20, Math.hypot(a[0] - b[0], a[1] - b[1])); };
    canvas.addEventListener("pointerdown", (event) => {
      if (event.button > 0) return;
      canvas.setPointerCapture(event.pointerId);
      const [x, y] = at(event), touch = event.pointerType === "touch";
      fingers.set(event.pointerId, [x, y]);
      if (fingers.size === 2) { pinch = apart(); start = null; this.letGo(); return; }
      start = { x, press: this.near(x, y, touch ? NEAR_FINGER : NEAR) };
      this.hover = null;
      if (!start.press) this.drag(x);
    });
    canvas.addEventListener("pointermove", (event) => {
      const [x, y] = at(event);
      if (!fingers.has(event.pointerId)) { if (event.pointerType !== "touch") this.look(x, y); return; }
      fingers.set(event.pointerId, [x, y]);
      if (pinch) { const now = apart(); this.stretch(pinch / now); pinch = now; return; }
      if (start && (this.dragging || Math.abs(x - start.x) > SLOP)) this.drag(x);
    });
    const up = (event) => {
      if (!fingers.delete(event.pointerId)) return;
      if (fingers.size < 2) pinch = null;
      if (this.dragging) this.letGo(); else if (start?.press && event.type === "pointerup") this.choose(start.press);
      if (event.pointerType === "touch") this.look(null);
      start = null;
    };
    canvas.addEventListener("pointerup", up);
    canvas.addEventListener("pointercancel", up);
    canvas.addEventListener("pointerleave", () => { if (!fingers.size) this.look(null); });
    canvas.addEventListener("contextmenu", (event) => event.preventDefault());
    canvas.addEventListener("wheel", (event) => {
      event.preventDefault();
      this.stretch(Math.exp((event.deltaMode === 1 ? 18 : 1) * event.deltaY * (event.ctrlKey ? 6 : 1) * WHEEL));
    }, { passive: false });
    canvas.addEventListener("keydown", (event) => {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const { past, pointed } = this, { cycle } = travel, move = (n) => { this.point(null); travel.to(this.rest(cycle + n * SECOND)); };
      const run = {
        ArrowLeft: () => (event.shiftKey ? this.next(-1) : move(-1)), ArrowRight: () => (event.shiftKey ? this.next(1) : move(1)),
        ArrowDown: () => move(-1), ArrowUp: () => move(1), PageDown: () => move(-10), PageUp: () => move(10),
        Home: () => travel.to(this.rest(past.first)), End: () => { this.point(null); travel.back(); }, Enter: () => pointed && this.choose(pointed),
        "+": () => this.stretch(1 / KEY_SPAN), "=": () => this.stretch(1 / KEY_SPAN), "-": () => this.stretch(KEY_SPAN), " ": () => { this.machine.paused = !this.machine.paused; },
      }[event.key];
      if (!run) return;
      run();
      event.preventDefault();
      event.stopPropagation();                     // on the strip the arrows are not the keys of the game
    });
    canvas.addEventListener("blur", () => { if (!this.on) this.point(null); });
  }
  drag(x) {
    if (!this.dragging) { this.dragging = true; this.travel.hold(); this.point(null); }
    this.travel.to(this.cycleAt(x));
  }
  letGo() {
    if (!this.dragging) return;
    this.dragging = false;
    this.travel.letGo();
  }
  /** The mouse is over a place, or has gone. */
  look(x, y) {
    const press = x === null ? null : this.near(x, y);
    this.hover = x === null || press ? null : clamp(x, LEFT, this.right);
    this.canvas.classList.toggle("press", !!press);
    if (press !== this.under) { this.under = press; this.on?.point?.(press); }
  }
  /** To the press before the moment that is shown, or after it. */
  next(step) {
    const { past: { presses }, travel } = this, from = this.pointed ? this.pointed.index : null;
    const index = from !== null ? from + step : step < 0 ? presses.findLastIndex(({ down }) => down < travel.cycle) : presses.findIndex(({ down }) => down > travel.cycle);
    const press = presses[index];
    if (!press) return;
    this.point(press);
    this.on?.point?.(press);
    travel.to(press.down);
  }
  choose(press) {
    if (this.on?.choose) this.on.choose(press);
    else if (this.lenses.all.has("worlds")) this.lenses.open("worlds", { press, instead: null });
  }

  // -- the picture ----------------------------------------------------------------------------

  frame(dt) {
    const { travel, past } = this;
    if (!this.width) {                             // only now, because reading it makes the browser lay out the page
      Object.assign(this, { width: this.box.clientWidth, ratio: Math.min(3, devicePixelRatio), pixels: 0, drawn: "" });
      Object.assign(this.canvas, { width: Math.round(this.width * this.ratio), height: HEIGHT * this.ratio });
    }
    const wish = (this.right - LEFT) / this.span, soft = this.pixels && !this.calm.matches ? 1 - Math.exp(-dt / SOFT) : 1;
    if (!this.dragging) this.pixels = Math.abs(wish / this.pixels - 1) < 0.002 ? wish : this.pixels * (wish / this.pixels) ** soft || wish;
    this.describe();
    // Draw only if something has moved by a pixel at least.
    const { pixels, ratio, colours, marks, pointed, under, hover } = this, held = past.presses.at(-1);
    const look = [Math.round((past.now / CLOCK) * pixels * ratio), Math.round(this.x(travel.cycle) * ratio), travel.isNow ? "" : travel.cycle, pixels, past.presses.length, held?.up, pointed?.index, under?.index, hover, this.dragging, past.players.length, marks.map(({ cycle, label }) => `${cycle} ${label}`)].join();
    if (look === this.drawn && colours === this.drawnColours) return;
    this.drawn = look;
    this.drawnColours = colours;
    this.draw();
  }

  /** What a screen reader says, and what stands above a press that is meant. */
  describe() {
    const { canvas, travel, past, tip } = this, chosen = this.pointed ?? (this.dragging ? null : this.under);
    const say = (name, now) => { if (canvas.getAttribute(name) !== now) canvas.setAttribute(name, now); };
    const name = (press) => `${capital(KEY_NAMES[press.key])} key`, behind = past.now - travel.cycle;
    say("aria-valuetext", `${travel.isNow ? "now" : behind < TICK ? brief(behind) : ago(behind)}${this.pointed ? `, ${name(this.pointed)}, pressed by ${past.playerOf(this.pointed)}` : ""}`);
    if (!travel.isNow || !canvas.hasAttribute("aria-valuenow")) {
      say("aria-valuemax", this.whole.toFixed(1));
      say("aria-valuenow", (this.whole - this.away).toFixed(1));
    }
    if (tip.hidden !== !chosen) tip.hidden = !chosen;
    if (!chosen) return;
    const { down, up } = chosen, who = past.playerOf(chosen), hand = chosen === this.under ? "Click" : document.activeElement === canvas ? "Enter" : null;
    const lines = [`${name(chosen)}, ${ago(past.now - down)}`, up === Infinity ? `${capital(who)} ${who === "you" ? "hold" : "holds"} it down` : `${capital(who)} held it for ${((up - down) / CLOCK).toFixed(2)} s`];
    if (hand && (this.on?.choose || this.lenses.all.has("worlds"))) lines.push(`${hand}: without this press`);
    if (tip.dataset.text !== lines.join("\n")) {
      tip.dataset.text = lines.join("\n");
      tip.replaceChildren(...lines.map((line) => el("span", { textContent: line })));
      this.tipWidth = tip.offsetWidth;
    }
    const [x0, x1] = this.bar(chosen);
    tip.style.left = `${clamp((x0 + x1 - this.tipWidth) / 2, 8, this.width - this.tipWidth - 8)}px`;
  }

  draw() {
    const { context: c, ratio, width, past, travel, right, colours, pointed } = this, shown = this.x(travel.cycle), start = Math.max(LEFT, this.x(past.first));
    c.setTransform(ratio, 0, 0, ratio, 0, 0);
    c.clearRect(0, 0, width, HEIGHT);
    const line = (x, y0, y1, colour, thick = 1) => { c.fillStyle = colour; c.fillRect(Math.round((x - thick / 2) * ratio) / ratio, y0, thick, y1 - y0); };
    // The lanes begin with the record, at the right end is now.
    c.globalAlpha = 0.09;
    c.fillStyle = INK;
    for (let key = 0; key < KEY_NAMES.length; key++) c.fillRect(start, TOP + PITCH * (key + 0.5) - 0.5, right - start, 1);
    c.globalAlpha = 1;
    this.signs(c, start - 14);
    this.times(c, line, start);
    // The presses. Bars that look the same are painted together, because there can be thousands.
    const looks = new Map(), lifted = [];
    for (const press of this.visible()) {
      if (press === pointed || (press === this.under && !this.dragging)) { lifted.push(press); continue; }
      const colour = (colours ? colours.get(press.index) : past.playerOf(press) === "you" && AMBER) || INK3, isLater = press.down >= travel.cycle && !travel.isNow;
      const key = `${colour} ${isLater}`;
      if (!looks.has(key)) looks.set(key, { colour, alpha: (isLater ? LATER : 1) * (pointed ? BESIDE : 1), size: colour === INK3 ? OTHER_BAR : OWN_BAR, path: new Path2D() });
      const { path, size } = looks.get(key), [x0, x1] = this.bar(press), left = Math.max(x0, LEFT), wide = Math.max(1, x1 - left), y = TOP + PITCH * (press.key + 0.5) - size / 2;
      if (wide < 2) path.rect(left, y, wide, size); else path.roundRect(left, y, wide, size, Math.min(size, wide) / 2.5);
    }
    for (const { colour, alpha, path } of [...looks.values()].sort((a, b) => a.size - b.size)) {
      c.globalAlpha = alpha;
      c.fillStyle = colour;
      c.fill(path);
    }
    c.globalAlpha = 1;
    for (const press of lifted) {
      const [x0, x1] = this.bar(press), y = TOP + PITCH * (press.key + 0.5) - POINTED_BAR / 2, wide = Math.max(x1 - x0, SHORTEST_BAR[1]);
      c.fillStyle = (colours ? colours.get(press.index) : past.playerOf(press) === "you" && AMBER) || INK2;
      c.strokeStyle = INK;
      c.lineWidth = 1;
      c.beginPath();
      c.roundRect(x0, y, wide, POINTED_BAR, Math.min(POINTED_BAR, wide) / 2.5);
      c.fill();
      c.beginPath();
      c.roundRect(x0 - 2.5, y - 2.5, wide + 5, POINTED_BAR + 5, 4);
      c.stroke();
    }
    c.globalAlpha = 1;
    this.handle(c, line, shown);
  }

  signs(c, x) {
    c.fillStyle = c.strokeStyle = INK2;
    c.lineWidth = 1.2;
    this.signPaths ??= [...SIGNS, ARROW].map((d) => new Path2D(d));
    KEY_NAMES.forEach((_, key) => {
      c.save();
      c.translate(Math.round(x), TOP + PITCH * (key + 0.5));
      if (key === TURN) { c.stroke(this.signPaths[key]); c.fill(this.signPaths.at(-1)); } else c.fill(this.signPaths[key]);
      c.restore();
    });
  }

  /** The row below the lanes: the seconds counted back from now, where the run begins, where somebody else took the keys. */
  times(c, line, start) {
    const { right, pixels, travel, past } = this, y = TOP + LANES, row = y + 12, taken = [];
    const step = STEPS.find((s) => s * pixels >= LABEL_ROOM) ?? STEPS.at(-1), small = [1, 5, 10, 60, 300].find((s) => s * pixels >= SECOND_ROOM) ?? step;
    /** Writes a word if there is room for it. */
    const write = (text, x, colour, { font = WORDS, align = "center", gap = 8, ground = false } = {}) => {
      c.font = font;
      const w = c.measureText(text).width, x0 = clamp(align === "right" ? x - w : align === "left" ? x : x - w / 2, 8, right + 4 - w), x1 = x0 + w;
      if (taken.some(([a, b]) => a < x1 + gap && b > x0 - gap)) return;
      taken.push([x0, x1]);
      this.words(c, text, x0, row, colour, "left", font);
    };
    c.globalAlpha = 0.28;
    for (let s = small; right - s * pixels > start; s += small) line(right - s * pixels, y + 1, y + (s % step ? 3 : 5), INK);
    c.globalAlpha = 1;
    const mark = (x) => { c.globalAlpha = 0.35; line(x, TOP - 3, y + 5, INK); c.globalAlpha = 1; };
    // What is said first gets the room.
    const shown = this.x(travel.cycle), { hover } = this;
    if (!travel.isNow) write(brief(past.now - travel.cycle), Math.max(shown, LEFT), AMBER, { font: STRONG });
    if (hover !== null && !this.dragging) write(brief(past.now - this.cycleAt(hover)), hover, INK, { font: STRONG });
    write("now", right + 4, INK2, { font: STRONG, align: "right" });
    for (const [cycle, name] of past.players.slice(1).reverse()) {
      const x = this.x(cycle);
      if (x > start) { mark(x); write(name, x + 1, name === "you" ? AMBER : INK2, { align: "left", gap: 6 }); }
    }
    if (this.x(past.first) > LEFT - 1) { mark(start); write("power on", start - 1, INK3, { align: "left" }); }
    for (let s = step; right - s * pixels > start + 6; s += step) write(span(s), right - s * pixels, INK3);
  }

  /** The numbered marks. Those that would stand on each other become one. The mark at the moment that is
   *  shown stands on the handle. Returns whether there is such a mark. */
  numbers(c, line, shown) {
    const groups = [];
    for (const { cycle, label } of this.marks) {
      const x = this.x(cycle), near = groups.find((group) => Math.abs(group.x - x) < MARK_ROOM);
      if (x < LEFT || x > this.right + 1) continue;
      if (near) near.labels.push(label); else groups.push({ x, labels: [label] });
    }
    let onHandle = false;
    for (const { x, labels } of groups) {
      const text = labels.length > 1 ? `${labels[0]}\u2013${labels.at(-1)}` : `${labels[0]}`;
      const isHere = Math.abs(x - shown) < MARK_ROOM / 2 && !this.travel.isNow;
      if (isHere) {
        c.font = NUMBERS;
        const w = Math.max(15, c.measureText(text).width + 7);
        c.fillStyle = AMBER;
        c.beginPath();
        c.roundRect(shown - w / 2, 0, w, 15, 7.5);
        c.fill();
        c.fillStyle = GROUND;
        c.textAlign = "center";
        c.textBaseline = "middle";
        c.fillText(text, shown, 8);
        onHandle = true;
      } else {
        c.globalAlpha = 0.45;
        line(x, TOP - 1, TOP + LANES, AMBER);
        c.globalAlpha = 1;
        this.words(c, text, x, 7, AMBER, "center", NUMBERS);
      }
    }
    return onHandle;
  }

  /** Where the chip is in time, and where the pointer is. */
  handle(c, line, shown) {
    const { hover } = this, y = TOP + LANES + 5, x = Math.max(LEFT - 3, shown);
    if (hover !== null && !this.dragging) {
      c.globalAlpha = 0.5;
      line(hover, TOP - 3, y, INK);
      c.globalAlpha = 1;
    }
    line(x, 4, y, AMBER, 1.5);
    if (this.numbers(c, line, x)) return;
    c.fillStyle = AMBER;
    c.beginPath();
    c.arc(x, 4.5, 3.5, 0, 7);
    c.fill();
  }

  /** Text on the middle line y, with a dark edge. */
  words(c, text, x, y, colour, align = "left", font = STRONG) {
    c.font = font;
    c.textAlign = align;
    c.textBaseline = "middle";
    c.lineWidth = 3;
    c.lineJoin = "round";
    c.strokeStyle = "rgba(6, 6, 8, .8)";
    c.strokeText(text, x, y);
    c.fillStyle = colour;
    c.fillText(text, x, y);
  }
}

export function installStrip(page) { return new Strip(page); }
