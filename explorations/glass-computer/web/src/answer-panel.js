// The words of an answer, beside the chip: the question, the answer, the steps with their tests,
// and the screen as it would be without the key press. It only shows what it is given. Who asks
// the questions, and what happens on the chip, is in answer.js.
//
//   panel.ask({ x, y, colour })        at once after the click
//   panel.tell(story)                  the answer is there, its tests are not
//   panel.test(step, result)           one test has come in
//   panel.other(screens)               what the screen would be without the key press
//   panel.count(chain)                 what lies between the key and the pixel
//   panel.visit(step or null)          this step is shown on the chip
import { COLOURS, duration } from "../../why/words.mjs";
import { SCREEN_H, SCREEN_W } from "./places.js";
import { el } from "./ui.js";
import { count, duration as time, number } from "./words.js";
import { CLOCK, TICK } from "./engine.js";
import { FROM, nameOf } from "./answer-way.js";
import { prose } from "./answer-flight.js";

const LONG_ANSWER = 72;                          // letters; a longer answer is set smaller
/** The two stripes of a pixel, for every colour. */
const STRIPES = [["off", "off"], ["on", "off"], ["off", "on"], ["on", "on"]];
/** What stands where a test will stand. */
const RUNNING = "From the record, being tested.";
const NO_TEST = { program: "From the record. It cannot be tested, because the program itself is like this.", clock: "From the record. It cannot be tested, because the clock goes on in any case." };

const ROUTE = () => { const t = document.createElement("template"); t.innerHTML = '<svg viewBox="0 0 24 24"><circle cx="5" cy="18" r="2.2"/><circle cx="19" cy="6" r="2.2"/><path d="M7.5 18H15a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h7.5"/></svg>'; return t.content.firstChild; };

const capital = (text) => text[0].toUpperCase() + text.slice(1);
/** The name in front of an index or of arguments: "fits(4, 14, 1)" -> "fits". */
const stem = (name) => /^\w+/.exec(name)[0];
/** How long ago, for the narrow column beside the steps. */
const short = (cycles) => (cycles < TICK ? "now" : duration(cycles).replace(/ seconds?$/, " s").replace(/ minutes$/, " min"));

export class AnswerPanel {
  /** on: { visit(step), part(branch or null), follow(), world(press), causes() } */
  constructor(page, on) {
    Object.assign(this, { page, on, steps: new Map() });
    page.ui.addPanel("why", "Why?", (body) => {
      body.classList.add("answer");
      body.append(...(this.body?.childNodes ?? []));      // it was closed during the flight, and comes back as it was
      this.body = body;
    }, false);
  }

  get origin() { return (this.branch ?? this.story).steps.at(-1).kind; }
  get goal() { return this.story.subject.name === undefined ? "pixel" : "number"; }
  get heading() { return this.body.previousElementSibling.querySelector("h2"); }

  // ---- what comes in, in this order

  open() {
    const { ui } = this.page;
    if (ui.open !== "why") ui.openPanel("why");
    this.heading.replaceChildren(...this.title);
  }

  /** value: the colour of the pixel, or the number in the variable. */
  ask({ name, index, value }) {
    this.steps.clear();
    const isPixel = name === undefined, stripes = isPixel ? [el("i", { className: "pixel" }, ...STRIPES[value].map((s) => el("b", { className: s })))] : [];
    this.title = [...stripes, ...prose(isPixel ? `Why is this pixel ${COLOURS[value]}?` : `Why is ${nameOf({ name, index })} ${number(value)}?`)];
    this.open();
    this.said = el("p", { className: "said waiting", textContent: "Looking for the reason in the record." });
    const doc = isPixel ? "" : this.page.program.debug.globals.find((g) => g.name === name).doc;
    const meaning = el("p", { className: "meaning", hidden: !doc }, ...prose(`\`${name}\`: ${doc}`));
    this.also = el("p", { className: "also", hidden: true });
    this.follow = el("button", { type: "button", className: "follow", hidden: true, onclick: () => this.on.follow() });
    this.figure = el("figure", { hidden: true });
    this.list = el("ol", {});
    this.head = el("h3");
    this.back = el("button", { type: "button", className: "back", textContent: "Back to the answer", hidden: true, onclick: () => this.on.part(null) });
    this.more = el("nav");
    this.between = el("div", { className: "between", hidden: true });
    this.body.replaceChildren(el("div", { className: "reply" }, el("div", {}, meaning, this.said, this.also, this.follow), this.figure), el("div", { className: "title" }, this.head, this.back), this.list, this.between, this.more);
    this.body.scrollTop = 0;
  }

  tell(story) {
    this.story = story;
    this.press = story.steps.at(-1).press ?? null;
    this.said.className = "said";
    this.said.classList.toggle("long", story.answer.length > LONG_ANSWER);
    this.said.replaceChildren(...prose(story.answer));
    this.also.hidden = !story.also;
    if (story.also) this.also.replaceChildren(...prose(story.also.text));
    this.follow.hidden = story.steps.length < 2;
    if (this.press) this.prepareOther();
    this.part(null);
  }

  /** Shows the steps of the answer, or those of one of its branches. */
  part(branch) {
    const { story } = this, { steps, title } = branch ?? story;
    this.branch = branch;
    this.head.textContent = title ?? (steps.length > 1 ? "How it came to this, the latest step first" : "");
    this.back.hidden = !branch;
    this.steps = new Map(steps.map((step, i) => [step, this.step(step, i)]));
    this.list.replaceChildren(...[...this.steps.values()].map(({ item }) => item));
    const others = story.branches.filter((b) => b !== branch), what = this.goal === "pixel" ? "this pixel" : "this number";
    this.more.replaceChildren(
      ...(others.length ? [el("h3", { textContent: `${branch ? "Other" : "More"} questions about ${what}` }), ...others.map((b) => el("button", { type: "button", textContent: b.title, onclick: () => this.on.part(b) }))] : []),
      el("button", { type: "button", textContent: "Colour the whole screen by key press", onclick: () => this.on.causes() }));
    this.between.hidden = steps.length < 2;
    this.between.replaceChildren(el("p", { className: "waiting", textContent: "Counting what lies in between." }));
    this.follow.disabled = true;
    this.follow.replaceChildren(ROUTE(), "Finding the way through the gates");
  }

  // ---- the steps

  step(step, i) {
    const { cycle } = this.story, back = cycle - step.cycle, go = () => this.on.visit(step);
    const button = el("button", { type: "button", className: "go", onclick: (event) => { event.stopPropagation(); go(); } }, el("i", { textContent: i + 1 }), el("span", {}, ...prose(step.text)));
    const ago = el("time", { textContent: short(back), title: back < TICK ? "just now" : `${duration(back)} ago` });
    const test = el("p", { className: "test waiting", textContent: step.change ? RUNNING : NO_TEST[step.kind] ?? "" });
    test.hidden = step.change === null && step.isInitial === undefined && step.pc === null;
    const more = el("div", { className: "more", hidden: true });
    const item = el("li", { onclick: go }, button, ago, ...(step.code ? [source(step, this.page.program.debug)] : []), ...(step.note ? [el("p", { className: "note" }, ...prose(step.note))] : []), test, more);
    return { item, test, more };
  }

  test(step, result) {
    const { test } = this.steps.get(step) ?? {};
    if (!test) return;                           // the visitor looks at other steps meanwhile
    test.classList.remove("waiting");
    test.classList.add(result.outcome.replace(/ /g, "-"));
    test.replaceChildren(...prose(result.text.replace(/\d+(?= (?:other )?pixels)/, (n) => count(+n))));
  }

  /** The instructions of the step that is visited. show(instruction): one of them has been chosen. */
  run(step, instructions, show) {
    const { more } = this.steps.get(step) ?? {};
    if (!more || !instructions.length) return;
    const rows = instructions.map((one) => el("button", { type: "button", onclick: (event) => { event.stopPropagation(); mark(one); show(one); } }, el("code", { textContent: one.asm }), el("span", { textContent: one.text })));
    const mark = (one) => rows.forEach((row, i) => row.toggleAttribute("aria-current", instructions[i] === one));
    mark(instructions.at(-1));
    more.replaceChildren(el("p", { textContent: `Line ${step.line} of the program, as the processor carried it out${instructions.length > 1 ? ", one instruction in every clock cycle" : ""}:` }), ...rows);
  }

  visit(step) {
    const { body } = this, item = this.steps.get(step)?.item, before = item?.getBoundingClientRect().top;
    for (const [other, { item: li, more }] of this.steps) {
      const isIt = other === step;
      li.toggleAttribute("aria-current", isIt);
      more.hidden = !isIt;
      if (isIt) more.replaceChildren(el("p", { className: "waiting", textContent: "The machine goes back to this moment." }));
    }
    // Something above it may have closed. The step stays where it was pressed.
    if (item) { body.scrollTop += item.getBoundingClientRect().top - before; item.scrollIntoView({ block: "nearest" }); }
  }

  // ---- the screen without the key press

  prepareOther() {
    const canvas = el("canvas", { width: SCREEN_W, height: SCREEN_H }), caption = el("figcaption", { className: "waiting", textContent: "The machine runs again without this press." });
    this.figure.replaceChildren(el("button", { type: "button", title: "Compare the two worlds", onclick: () => this.on.world(this.press) }, canvas, el("i", { hidden: true })), caption);
    this.figure.hidden = false;
  }

  /** now, other: the colours of all pixels, as it is and as it would be. differing: how many are different. */
  other({ now, other, differing }) {
    const { x, y } = this.story.subject, [{ firstChild: canvas, lastChild: ring }, caption] = this.figure.children, pen = canvas.getContext("2d"), image = pen.createImageData(SCREEN_W, SCREEN_H);
    other.forEach((colour, i) => { image.data.set(shade(now[i], colour), 4 * i); });
    pen.putImageData(image, 0, 0);
    ring.hidden = x === undefined;
    Object.assign(ring.style, { left: `${(100 * (x + 0.5)) / SCREEN_W}%`, top: `${(100 * (y + 0.5)) / SCREEN_H}%` });
    caption.className = "";
    caption.replaceChildren(el("b", { textContent: "Without this press" }), differing === 0 ? " the screen would be the same now." : ` ${count(differing)} ${differing === 1 ? "pixel" : "pixels"} would be different now.`);
  }

  // ---- what lies in between

  count(found) {
    this.follow.hidden = !found;
    if (!found) { this.between.replaceChildren(el("p", { textContent: "On this way lies a number that made no difference in the end, so there is no way through the gates to count." })); return; }
    this.follow.disabled = false;
    this.follow.replaceChildren(ROUTE(), `Follow it from the ${FROM[this.origin]} to the ${this.goal}`);
    const { instructions, gates, transistors, cycles, counted } = found;
    this.between.replaceChildren(
      el("p", { textContent: `Between the ${FROM[this.origin]} and the ${this.goal} lie ${count(instructions)} instructions, ${count(gates)} gates and ${time(cycles / CLOCK)}.` }),
      el("p", { className: "also", textContent: `${count(transistors)} transistors on this way held a wire at its value. ${count(cycles)} clock cycles went by.` }),
      el("details", {}, el("summary", { textContent: "What is counted" }), ...Object.entries(counted).map(([what, words]) => el("p", {}, el("b", { textContent: `${what === "cycles" ? "Time" : capital(what)}. ` }), words))),
    );
  }
}

/** The light of a pixel on the small screen: grey where both are the same, teal where they differ. */
const SAME = [10, 92, 100, 150], OTHER = [[14, 40, 42], [70, 168, 168], [84, 186, 186], [150, 232, 230]];
const shade = (now, other) => (now === other ? [SAME[now], SAME[now], SAME[now], 255] : [...OTHER[other], 255]);

/** A line of the program with the numbers that were in play under their names. */
function source({ kind, code, values, result }, { functions }) {
  const isQuestion = (name) => functions.find((f) => f.name === name)?.doc.trim().endsWith("?");
  const under = new Map(values.map(({ name, value }) => [stem(name), name.endsWith(")") && isQuestion(stem(name)) ? (value ? "yes" : "no") : number(value)]));
  // The first name of an assignment gets the new number. `row += 1` has the old one too.
  const names = [...code.matchAll(/[A-Za-z_]\w*/g)].map(({ 0: name, index }, i) => {
    const isTarget = i === 0 && (kind === "assign" || kind === "store"), old = isTarget && code[name.length] !== "[" ? under.get(name) : undefined;
    return { name, index, text: isTarget ? `${old === undefined ? "" : `${old} \u2192 `}${number(result.value)}` : under.get(name) };
  }).filter(({ text }) => text !== undefined);
  const parts = names.flatMap(({ name, index, text }, i) => {
    const end = index + name.length, next = names[i + 1]?.index ?? Infinity, value = el("b", { textContent: text }), span = el("span", {}, name, value);
    if (index + text.length + 1 > next) span.style.minWidth = `${text.length + 1 - (next - end)}ch`;          // else two numbers would touch
    return [span, code.slice(end, names[i + 1]?.index)];
  });
  return el("p", { className: "source" }, el("code", {}, code.slice(0, names[0]?.index), ...parts));
}
