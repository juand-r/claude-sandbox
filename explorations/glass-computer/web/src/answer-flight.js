// The way from the key to the pixel on the chip: a flight of the camera along the stations of
// answer-way.js, or one station alone. At every station the machine stands at that moment, and
// the light runs along the wires that carried the press in those clock cycles. What the light
// has passed stays lit, so that at the end the whole way lies on the chip.
import { flightPath, PAPER_SPEED, RHO } from "./camera.js";
import { HAPPENED } from "./marks.js";
import { el } from "./ui.js";

const MOVE = [1.1, 2.4];                         // seconds from one station to the next, at least and at most
const LONGEST = 25, FASTEST = 1.4;               // seconds; a longer flight goes faster, but not so much that nobody can read it. Without its last picture
const READ = 0.13, SETTLE = 0.7;                 // seconds to read a word after the words have appeared, and to look at the thing
const ONCE_MORE = 3, LAST = 6;                   // seconds; at the end the light runs along the whole way once more, and how long this picture stays
const FAINT = 0.45, AGAIN = 0.5;                 // strength of the way in the last picture while the light runs along it, and of this light
const CREEP = 1.07, FADE = 1.6;                  // so much closer the camera comes while it stands, and how this movement dies away
const SET_OUT = 0.3;                             // share of a move after which the light sets out
const ARRIVE = 0.62;                             // share of a move after which the words appear
const PARTS = 14;                                // steps in which the light runs through the wires of one clock cycle, at most
const BRIGHT = 200;                              // wires; more of them at once are shown weaker, or they flood the picture
/** How strongly the wires stay lit that were passed together with at least so many others: many are only a
 *  hint, a single one is a line. The last number holds in the last picture, where many melt into one. */
const TRAIL = [[300, 0.2, 0.09], [100, 0.34, 0.16], [30, 0.5, 0.3], [0, 0.8, 0.8]];
const EDGE = 0.04;                               // share of the wires of a station that may lie outside its view, on each side
const GAP = 26, RIM = 18;                        // pixels between a thing and its words, and between the words and the edge
const RING = 10;                                 // pixels; the radius of the ring around a thing that is smaller than that
const NARROW = 700;                              // pixels; in a narrower window the words always stand at the same place, at the foot of the picture
const FOOT = 170;                                // pixels; what they and the controls of the flight take there

/** Where the words stand, the best place first: not where the light passes. */
const SIDES = { pad: ["under", "over", "left", "right"], sync: ["over", "under", "left", "right"], whole: ["left", "right"], other: ["right", "left", "under", "over"] };

/** Where names are written during the flight, around the thing that is shown; in pixels. */
const NAMES = { pad: { left: 4, over: 4 }, call: { left: 150, isTall: true }, step: { left: 6, over: 12 } };

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const middle = ([x0, y0, x1, y1]) => [(x0 + x1) / 2, (y0 + y1) / 2];
const around = ([x0, y0, x1, y1], w, h = w) => { const [x, y] = middle([x0, y0, x1, y1]); return [Math.min(x0, x - w / 2), Math.min(y0, y - h / 2), Math.max(x1, x + w / 2), Math.max(y1, y + h / 2)]; };
/** Words with names of the program between backticks, which are set in the type of the program. */
export const prose = (text) => text.split("`").map((part, i) => (i % 2 ? el("code", { textContent: part }) : part));

/** A few words beside a thing on the chip, with a line that leads to it. They go with it when the camera moves. */
class Sign {
  constructor(camera) {
    this.camera = camera;
    this.line = el("i", { className: "sign-line", ariaHidden: "true" });
    this.area = { x: 0, y: 0, w: 0, h: 0 };
    this.ring = el("i", { className: "sign-ring", ariaHidden: "true" });
    this.box = el("p", { className: "sign", ariaLive: "polite" });
    document.body.append(this.line, this.ring, this.box);
    this.hide();
  }
  /** rect: the thing; view: where the camera will stand when the words are read; sides: where the
   *  words may stand, the best first; beside: they stand beside this large rectangle and not
   *  close to the thing. */
  show({ text, small }, rect, view, { sides = SIDES.other, beside = null } = {}) {
    const { camera, box } = this, { inset, midX, midY, width, height } = camera;
    box.replaceChildren(el("b", {}, ...prose(text)), ...small.map((line) => el("small", {}, ...prose(line))));
    box.classList.toggle("below", innerWidth < NARROW);
    const w = box.offsetWidth, h = box.offsetHeight, at = (x, y) => [midX + (x - view.x) * view.z, midY - (y - view.y) * view.z];
    const [[x0, y1], [x1, y0]] = [at(rect[0], rect[1]), at(rect[2], rect[3])], right = width - inset.right - RIM, bottom = height - inset.bottom - RIM;
    const room = { right: right - x1 - GAP - w, left: x0 - GAP - w - inset.left - RIM, under: bottom - y1 - GAP - h, over: y0 - GAP - h - inset.top - RIM };
    // The first side with enough room, else the one with the most.
    this.side = sides.find((k) => room[k] >= 0) ?? sides.reduce((a, b) => (room[a] >= room[b] ? a : b));
    Object.assign(this, { rect, beside, w, h, isOn: true });
    this.frame();
    for (const e of [box, this.line, this.ring]) e.classList.add("on");
  }
  hide() { this.isOn = false; for (const e of [this.box, this.line, this.ring]) e.classList.remove("on"); }
  frame() {
    const { camera, rect, beside, w, h, side, box, line, ring } = this;
    if (!rect) return;
    const { inset, width, height } = camera, [x0, y1] = camera.toScreen(rect[0], rect[1]), [x1, y0] = camera.toScreen(rect[2], rect[3]);
    // A thing that is too small to be seen gets a ring; a number in the memory, seen from far away, is only a stroke and gets a long one.
    const isStroke = !!beside && x1 - x0 >= RING && y1 - y0 < RING, isSmall = x1 - x0 < RING || isStroke, long = isStroke ? Math.round(x1 - x0) : 0;
    ring.hidden = !isSmall;
    if (this.stroke !== long) ring.style.width = `${2 * RING + (this.stroke = long)}px`;
    if (isSmall) ring.style.transform = `translate(${(x0 + x1 - long) / 2}px, ${(y0 + y1) / 2}px)`;
    if (box.classList.contains("below")) return;
    const inX = (x) => clamp(x, inset.left + RIM, width - inset.right - RIM - w), inY = (y) => clamp(y, inset.top + RIM, height - inset.bottom - RIM - h), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    const [outer] = camera.toScreen(beside?.[side === "right" ? 2 : 0] ?? 0, 0), l = beside ? outer : x0, r = beside ? outer : x1;
    const [x, y] = { right: [inX(r + GAP), inY(cy - h / 2)], left: [inX(l - GAP - w), inY(cy - h / 2)], under: [inX(cx - w / 2), inY(y1 + GAP)], over: [inX(cx - w / 2), inY(y0 - GAP - h)] }[side];
    Object.assign(this.area, { x, y, w, h });
    box.style.transform = `translate(${x}px, ${y}px)`;
    // From the edge of the words straight to the edge of the thing.
    const flat = side === "right" || side === "left", space = isSmall ? RING : 0, [from, to] = { right: [x1 + space, x], left: [x + w, x0 - space], under: [y1, y], over: [y + h, y0] }[side], length = Math.max(0, to - from);
    line.style.transform = flat ? `translate(${from}px, ${clamp(cy, y, y + h)}px) scale(${length}, 1)` : `translate(${clamp(cx, x, x + w)}px, ${from}px) scale(1, ${length})`;
  }
}

export class Flight {
  /** on: { step(step or null), changed() }: another station has begun; it has been paused, or has ended. */
  constructor(page, on) {
    Object.assign(this, { page, on, stations: [], k: 0, isPlaying: false, run: 0 });
    this.sign = new Sign(page.camera);
  }

  /** Another way. subject: what the story is about; whole: the words under the last picture. */
  set(stations, subject, whole = null) {
    this.stop();
    this.subject = subject;
    this.isFlight = !!whole;
    this.stations = whole ? [...stations, { kind: "whole", links: [], step: null, wait: "", text: whole, small: "" }] : stations;
    const { marks } = this.page;
    const light = (links) => links.flatMap(({ nets }) => {
      const parts = clamp(Math.round(Math.sqrt(nets.length)), 1, PARTS), each = nets.length / parts;
      return Array.from({ length: parts }, (_, i) => marks.numbersOf(nets.slice(Math.round(i * each), Math.round((i + 1) * each))));
    });
    // At the adder only the light of that clock cycle runs, the rest is there when it comes. In the last picture all of it runs.
    for (const s of this.stations) s.steps = light(s.kind === "whole" ? stations.flatMap(({ links }) => links) : s.sum ? [s.sum] : s.links);
  }

  // ---- where the camera stands

  /** The rectangle that holds most of the wires of the last clock cycles of a station. */
  wiresOf({ links }, last = 1) {
    const { chip, marks } = this.page, { rects } = chip, boxes = [];
    for (const n of marks.numbersOf(links.slice(-last).flatMap(({ nets }) => nets)).nets) for (const i of chip.netRects(n)) boxes.push([rects.x0[i], rects.y0[i], rects.x1[i], rects.y1[i]]);
    const at = (k, share) => { const v = boxes.map((b) => b[k]).sort((a, b) => a - b); return v[Math.round(share * (v.length - 1))]; };
    return [at(0, EDGE), at(1, EDGE), at(2, 1 - EDGE), at(3, 1 - EDGE)];
  }
  /** Where the light of a station ends: a memory cell, or a gate. */
  endOf({ links }) {
    const { places } = this.page, { nets, gates } = links.at(-1), bit = /^ram\.q\[(\d+)\]\[(\d+)\]$/.exec(nets.at(-1));
    return bit ? places.arrayCell(places.ram, +bit[2], +bit[1]) : places.resolve({ cell: gates.at(-1) });
  }
  /** What a station shows: { rect, view }, the thing itself and where the camera stands. */
  viewOf(s) {
    const { places, camera, chip } = this.page, { rowHeight } = chip;
    const [rect, room] = {
      pad: () => { const r = places.resolve(s.place); return [r, around(r, 1500, 1100)]; },
      clock: () => { const r = places.resolve(s.place); return [r, around(r, 0, 1600)]; },
      program: () => { const r = places.resolve(s.place); return [r, around(r, 700, 340)]; },
      sync: () => { const gates = s.links[0].gates.concat(this.stations[1]?.links[0]?.gates ?? []).filter((g) => /^k[12]\[/.test(g)).map((g) => places.resolve({ cell: g })), r = join(gates.length ? gates : [this.wiresOf(s)]); return [r, around(r, 900, 420)]; },
      read: () => { const end = this.endOf(s); return [end, join([end, this.wiresOf(s, s.links.length)])]; },
      ask: () => { const end = this.endOf(s); return [end, join([end, this.wiresOf(s)])]; },
      call: () => { const f = places.program.debug.functions.find(({ start }) => start === s.at); return [places.instruction(f.start), around(places.instructions(f.start, f.end)[0].rect, 620, 300)]; },
      sum: () => { const r = places.unit("adder"); return [r, join([r, places.unit("regs")])]; },
      step: () => { const r = places.resolve(s.place); return [r, around(r, 1500, 12 * rowHeight)]; },
      paint: () => { const r = places.resolve(s.place); return [r, around(r, 1100, 900)]; },
      whole: () => [places.resolve(this.stations.at(-2).place), places.whole],
    }[s.kind](), view = s.kind === "whole" ? this.page.home() : camera.viewOf(room, 0.1);
    const covered = innerWidth < NARROW && s.kind !== "whole" ? Math.max(0, FOOT - camera.inset.bottom) : 0;
    return { rect, view: { ...view, y: view.y - covered / 2 / view.z } };
  }

  // ---- one station

  /** Goes to station k and lets the light run. trail: what came before stays lit. Returns when
   *  the light has arrived and the words have been there long enough; false if it was interrupted. */
  async show(k, { pace = 1, trail = true } = {}) {
    if (this.stations[k].kind === "whole") pace = 1;
    const run = ++this.run, isOver = () => run !== this.run, { page, sign } = this, { camera, marks, places, travel, calm } = page, s = this.stations[k];
    this.k = k;
    this.on.step(s.step);
    sign.hide();
    const { rect, view } = this.viewOf(s), move = calm.matches ? 0 : this.moveTo(view) / pace, stay = this.stayAt(s) / pace, isLast = s.kind === "whole";
    this.light(k, trail);
    // The state before the last clock cycle of the station; its wires are those of that cycle.
    // In the last picture the pixel has been painted.
    const cycle = isLast ? cycleOf(this.stations[k - 1]) + 1 : cycleOf(s);
    if (cycle !== undefined) await travel.to(cycle);
    if (isOver()) return false;
    const flight = page.show(() => this.viewOf(s).view, { seconds: move, ease: this.easeInto(view, move, stay) });
    const wait = async (seconds) => { await this.sleep(seconds); return !isOver(); };
    if (!await wait(SET_OUT * move)) return false;
    if (s.steps.length) marks.wave("way", { colour: HAPPENED, steps: s.steps, seconds: isLast ? ONCE_MORE : (1 - SET_OUT) * move, strength: isLast ? AGAIN : strengthOf(s) });
    if (!await wait((ARRIVE - SET_OUT) * move)) return false;
    sign.show(this.wordsOf(s), rect, view, { sides: SIDES[s.kind], beside: isLast ? places.whole : null });
    let there = await flight;
    while (!there && camera.flight && !isOver()) there = await this.sleep(0) ?? !camera.flight;          // the window has changed, and the page has aimed at the same view again
    if (isOver()) return false;
    if (!there) { this.pause(); return false; }  // the visitor has taken the camera
    // Now the clock edge comes: what was stored stands there.
    if (["step", "paint"].includes(s.kind) && s.step.kind !== "test") { if (!await wait(0.25)) return false; await travel.to(cycle + 1); if (isOver()) return false; }
    if (isLast) {
      if (!await wait(ONCE_MORE)) return false;
      marks.clear("way");
      this.trail(passedBefore(k, this.stations), true);
      return wait(stay - ONCE_MORE);
    }
    page.show(() => { const { view } = this.viewOf(s); return { ...view, z: view.z * CREEP }; }, { seconds: stay, ease: (t) => 1 - (1 - t) ** FADE });
    return wait(stay);
  }

  /** The words of a station. At the adder the numbers are read from its wires. How long it took to
   *  get here belongs to the flight only. */
  wordsOf({ kind, wait, text, small, code }) {
    const lines = kind === "sum" ? [`\`${code}\``, `The adder: ${this.page.words.unit("adder")}`] : small ? [small] : [];
    return { text: wait && this.isFlight ? `${wait[0].toUpperCase()}${wait.slice(1)}: ${text[0] === "T" ? `t${text.slice(1)}` : text}` : text, small: lines };
  }

  /** What has been passed is lit weakly, and the wires of this station are dark until the light comes. */
  light(k, trail) {
    const { marks } = this.page, s = this.stations[k], passed = trail ? passedBefore(k, this.stations) : [];
    if (s.sum) passed.push(...s.links.filter((link) => link !== s.sum));
    for (const name of ["way", "bus", "pad"]) marks.clear(name);
    this.trail(passed, s.kind === "whole", s.kind === "whole" ? FAINT : 1);
    if (s.kind === "pad") marks.set("pad", { colour: HAPPENED, pads: [s.place.pad] });
    if (s.kind === "call") marks.set("row", { colour: HAPPENED, rows: [s.at], strength: 0.8 }); else marks.clear("row");
  }

  trail(passed, isWhole, share = 1) {
    const { marks } = this.page;
    TRAIL.forEach(([least, near, far], i) => {
      const nets = passed.filter(({ nets }) => nets.length >= least && nets.length < (TRAIL[i - 1]?.[0] ?? Infinity)).flatMap((link) => link.nets);
      if (nets.length) marks.set(`passed${i}`, { colour: HAPPENED, ...marks.numbersOf([...new Set(nets)]), strength: share * (isWhole ? far : near) }); else marks.clear(`passed${i}`);
    });
  }

  /** Length of the way from here to a view, in the units of flightPath. */
  wayTo(view) {
    const { camera } = this.page, size = Math.sqrt(camera.freeWidth * camera.freeHeight);
    return flightPath({ x: camera.x, y: camera.y, w: size / camera.z }, { x: view.x, y: view.y, w: size / view.z }).length;
  }
  moveTo(view) { return clamp(this.wayTo(view) / (1.5 * PAPER_SPEED), ...MOVE); }
  /** The camera sets out softly and arrives with the speed at which it then goes on creeping closer. */
  easeInto(view, move, stay) {
    const slope = Math.min(1, (FADE * Math.log(CREEP) / RHO / stay) * move / Math.max(0.05, this.wayTo(view)));
    return (t) => t * t * (3 - 2 * t) + t * t * (t - 1) * slope;
  }
  stayAt(s) { const { text, small } = this.wordsOf(s); return s.kind === "whole" ? LAST : SETTLE + READ * [text, ...small].join(" ").split(" ").length; }

  // ---- the flight

  /** Whether it has come to its last picture, which stays until the visitor goes on. */
  get isOver() { return !this.isPlaying && this.stations[this.k]?.kind === "whole"; }
  async play(from = this.isOver ? 0 : this.k) {
    this.isPlaying = true;
    this.on.changed();
    const words = this.stations.reduce((sum, s) => sum + (s.kind === "whole" ? 0 : this.stayAt(s) + (MOVE[0] + MOVE[1]) / 2), 0), pace = clamp(words / LONGEST, 1, FASTEST);
    for (let k = from; k < this.stations.length; k++) if (!await this.show(k, { pace })) return;
    this.isPlaying = false;
    this.on.changed();
  }
  pause() { this.run++; this.isPlaying = false; this.page.camera.stop(); this.on.changed(); }
  stop() {
    this.run++;
    this.isPlaying = false;
    this.sign.hide();
    for (const name of ["way", "pad", "row", "bus", ...TRAIL.map((_, i) => `passed${i}`)]) this.page.marks.clear(name);
  }

  /** Waits in the time of the page, which stands still while the page is hidden. */
  sleep(seconds) { return new Promise((go) => { this.sleeping = { left: seconds, go }; }); }
  frame(dt) {
    const { sleeping } = this;
    if (sleeping && (sleeping.left -= dt) <= 0) { this.sleeping = null; sleeping.go(); }
    this.sign.frame();
    this.quiet();
  }
  /** The names on the chip do not lie under the words. During the flight only those are left that
   *  belong to the station: the name of the pad, the lines of the program, the number in the memory. */
  quiet() {
    const { page: { labels, camera }, sign, stations, k } = this, { width, height } = camera;
    if (!this.isFlight) { if (sign.isOn && !labels.keepOut.includes(sign.area)) labels.keepOut.push(sign.area); return; }
    const own = NAMES[stations[k].kind];
    if (!own) { labels.keepOut = [{ x: 0, y: 0, w: width, h: height }]; return; }
    const { rect } = this.viewOf(stations[k]), [x0, y1] = camera.toScreen(rect[0], rect[1]), [x1, y0] = camera.toScreen(rect[2], rect[3]);
    const [l, t, r, b] = [x0 - own.left, own.isTall ? 0 : y0 - own.over, x1 + 6, own.isTall ? height : y1 + own.over];
    labels.keepOut = [{ x: -1e4, y: -1e4, w: 2e4, h: 1e4 + t }, { x: -1e4, y: b, w: 2e4, h: 1e4 }, { x: -1e4, y: t, w: 1e4 + l, h: b - t }, { x: r, y: t, w: 1e4, h: b - t }];
    if (sign.isOn) labels.keepOut.push(sign.area);
  }
}

const cycleOf = ({ sum, links, step }) => (sum ?? links.at(-1) ?? step)?.cycle;
const passedBefore = (k, stations) => stations.slice(0, k).flatMap(({ links }) => links);
const join = (boxes) => boxes.reduce((a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])]);
const strengthOf = ({ links }) => clamp(Math.sqrt(BRIGHT / Math.max(1, ...links.map(({ nets }) => nets.length))), 0.35, 1);
