// Why is this pixel lit? A click on a pixel, or on a number in the working memory, stops the
// machine and asks the past (past.js). The words stand beside the chip (answer-panel.js). The
// same steps lie on the chip as a line with the same numbers, and each can be visited: the
// machine goes to its moment, and the light runs along the wires that decided it (answer-flight.js).
import { AnswerPanel } from "./answer-panel.js";
import { Flight } from "./answer-flight.js";
import { FROM, stationsOf } from "./answer-way.js";
import { instructionsOf } from "./answer-code.js";
import { NO_NET } from "./data.js";
import { KEY } from "./input.js";
import { HAPPENED } from "./marks.js";
import { unlessCancelled } from "./past.js";
import { RAM_BASE, SCREEN_H, SCREEN_W } from "./places.js";
import { el } from "./ui.js";
import { count, duration } from "./words.js";
import { CLOCK } from "./engine.js";

/** The light of a pixel of each colour, for the one that is asked about: the lamps as they are. */
const OWN = [null, "#41b8bf", "#f0a24c", "#fff1dc"];

const WHOLE = 1.1;                               // so much closer than the view of the whole chip still counts as that view

/** The colours 0 to 3 of all pixels, from the words of the RAM. */
const screenOf = (ram) => Uint8Array.from({ length: SCREEN_W * SCREEN_H }, (_, i) => (ram[i >> 4] >>> 2 * (i & 15)) & 3);

export function installAnswers(page) {
  const { past, travel, camera, lenses, taps, marks, machine, ui, places, program, strip } = page;
  let story = null, branch = null;               // the answer that is shown, and which of its lines: null is the main one
  let ways = new Map();                          // line -> what chain() found: undefined while it is worked out, null if there is no way
  let run = null;                                // the questions that are being asked, one after the other
  let from = null;                               // where the page was when the question was asked
  let visited = null, isFlying = false;

  const lineOf = () => branch ?? story;
  /** The entry of the record for a press of a story, which is a copy. */
  const entryOf = (press) => (press ? past.presses.find(({ index }) => index === press.index) : null);
  const panel = new AnswerPanel(page, {
    visit(step) { visit(step === visited ? null : step); },
    part(next) { branch = next; panel.part(next); show(); work(); },
    follow() { fly(); },
    causes() { lenses.open("causes"); },
    /** The world without the press that is shown beside the answer. */
    world(press) { lenses.open("worlds", { press: entryOf(press), instead: null }); },
  });
  const flight = new Flight(page, {
    step() { bar.show(flight); },
    changed() { bar.show(flight); },
  });
  const bar = makeBar({ toggle() { if (flight.isPlaying) flight.pause(); else flight.play(); }, leave() { land(); }, go(k) { flight.play(k); } });

  // ---- questions, one after the other. A new run ends the one before

  function begin(work) {
    run?.cancel();
    let question = null;
    const mine = run = { isOver: false, cancel() { this.isOver = true; question?.cancel(); } };
    work((promise) => (question = promise)).catch((error) => { if (!mine.isOver) unlessCancelled(error); });
  }
  /** The tests of the line that is shown, then the way of the press through the gates. */
  const work = () => begin(async (ask) => {
    const line = lineOf();
    for (const step of line.steps) {
      const result = await ask(past.check(story, step));
      if (!result) continue;
      panel.test(step, result);
      if (step.kind === "key" && !branch && result.screen) panel.other({ now: from.screen, other: result.screen, differing: result.differing });
    }
    if (!ways.has(line)) ways.set(line, await ask(past.chain(story, story.branches.indexOf(line))));
    panel.count(ways.get(line));
    if (visited) visit(visited);                 // now with its light
  });

  // ---- on the chip

  /** The steps of the line that is shown lie on the chip, and the chip is grey but for the pixel. */
  function show() {
    const { steps } = lineOf();
    visited = null;
    panel.visit(null);
    flight.stop();
    marks.grey = 1;
    thread(null);
    strip.ticks = steps.map(({ cycle }, i) => ({ cycle, label: String(i + 1) }));
    own();
  }
  const thread = (current) => marks.thread(lineOf().steps.map(({ place }, i) => ({ place, label: String(i + 1) })), current);
  function own() {
    const { x, y, colour } = story?.subject ?? from.subject;
    if (x === undefined) return;
    const owner = new Int16Array(SCREEN_W * SCREEN_H).fill(-1), light = OWN[colour ?? from.screen[y * SCREEN_W + x]];
    if (light) { owner[y * SCREEN_W + x] = 0; marks.pixels({ owner, colours: [light], lift: 0 }); }
  }
  /** The stations of the line, with the light if the way is known. */
  function stations() {
    const { steps } = lineOf(), found = ways.get(lineOf());
    return found ? stationsOf({ steps, found, program, subject: story.subject, who: steps.at(-1).press ? past.playerOf(steps.at(-1).press) : null }) : steps.toReversed().map((step) => ({ kind: { paint: "paint", key: "pad", clock: "clock", program: "program" }[step.kind] ?? "step", links: [], step, place: step.place, text: "", small: "" }));
  }
  function visit(step) {
    visited = step;
    panel.visit(step);
    if (!step) { flight.stop(); show(); page.show(page.home); return travel.to(from.cycle); }
    const all = stations(), k = all.findIndex((s) => s.step === step);
    thread(lineOf().steps.indexOf(step));
    flight.set(all, story.subject);
    flight.show(k, { trail: false }).catch(unlessCancelled);
    instructionsOf(page, step).then((list) => { if (visited === step) panel.run(step, list, look); });
  }
  /** Shows one instruction: its cycle, the unit that does the work, and the wires with the number. */
  function look({ cycle, unit, bus, text, asm }) {
    const view = page.viewOf({ unit });
    flight.stop();
    travel.to(cycle);
    page.show(() => page.viewOf({ unit }));
    flight.sign.show({ text, small: [`\`${asm}\``] }, places.unit(unit), view);
    marks.set("bus", { colour: HAPPENED, nets: page.chip.buses.get(bus).nets.filter((n) => n !== NO_NET) });
  }
  marks.thread.on = (index) => visit(lineOf().steps[index]);

  // ---- the flight

  function fly() {
    const { steps } = lineOf(), found = ways.get(lineOf()), { gates, transistors, cycles, instructions } = found, goal = story.subject.name === undefined ? "pixel" : "number";
    isFlying = true;
    visited = null;
    document.body.classList.add("following");
    marks.thread(null);
    ui.closePanel();
    flight.set(stations(), story.subject, `From the ${FROM[steps.at(-1).kind]} to the ${goal}: ${count(instructions)} instructions, ${count(gates)} gates, ${count(transistors)} transistors, ${duration(cycles / CLOCK)}.`);
    flight.play(0);
  }
  /** Back to the words. The way stays on the chip. */
  function land() {
    isFlying = false;
    flight.stop();
    document.body.classList.remove("following");
    panel.open();
    show();
    travel.to(from.cycle);
    page.show(page.home);
  }

  // ---- the lens

  lenses.add("answer", {
    open(subject) {
      const { paused } = machine, { x, y, z } = camera, view = z < WHOLE * page.home().z ? page.home : () => ({ x, y, z });
      machine.paused = true;                     // at speed the program finishes its picture first
      from = { subject, paused, view,  isNow: travel.isNow, cycle: travel.cycle, screen: screenOf(machine.engine.ram) };
      story = branch = visited = null;
      ways = new Map();
      marks.grey = 1;
      own();
      panel.ask({ ...subject, value: subject.name === undefined ? from.screen[subject.y * SCREEN_W + subject.x] : valueOf(places.globalByName.get(subject.name), subject.index) });
      begin(async (ask) => {
        story = await ask(past.story(from.cycle, subject));
        panel.tell(story);
        const { press } = story.steps.at(-1);
        if (press) strip.colours = new Map([[press.index, HAPPENED]]);
        show();
        work();
      });
    },
    close() {
      run?.cancel();
      isFlying = false;
      document.body.classList.remove("following");
      flight.stop();
      marks.grey = 0;
      marks.pixels(null);
      marks.thread(null);
      strip.ticks = [];
      strip.colours = null;
      if (machine.paused) {                      // else the visitor lets the machine go on from the moment that is shown
        if (from.isNow) travel.back(); else if (travel.cycle !== from.cycle) travel.to(from.cycle);
        machine.paused = from.paused;
        page.show(from.view);
      }
      if (ui.open === "why") ui.closePanel();
    },
    frame(dt) {
      flight.frame(dt);
      if (!machine.paused || (!isFlying && ui.open !== "why")) lenses.close();          // the visitor goes on, or has closed the panel
    },
    /** A key of the game ends the answer and goes to the game. During the flight space stops and
     *  goes on, and left and right go from station to station. */
    keys(bits) {
      if (!bits) return false;
      if (!isFlying) { lenses.close(); return false; }
      const k = flight.k + (bits & KEY.right ? 1 : bits & KEY.left ? -1 : 0);
      if (bits & (KEY.left | KEY.right)) { if (flight.stations[k]) flight.play(k); } else if (flight.isPlaying) flight.pause(); else flight.play();
      return true;
    },
    escape() {
      if (isFlying) land(); else if (visited) visit(null); else return false;
      return true;
    },
  });
  taps.push((thing, x, y) => {
    const subject = subjectOf(thing, x, y);
    if (subject) lenses.open("answer", subject);
    return !!subject;
  });
  /** A pixel, or a variable in the working memory. */
  function subjectOf(thing) {
    if (!thing) return null;
    if (thing.pixel) return { x: thing.pixel[0], y: thing.pixel[1] };
    const { variable, index } = thing.place ?? {};
    return variable ? { name: variable, index: places.globalByName.get(variable).array ? index : null } : null;
  }
  /** The number that a variable has at the moment. */
  function valueOf({ addr, elem, signed }, index = null) {
    const at = addr + (index ?? 0) * elem - RAM_BASE, bits = 8 * elem, value = (machine.engine.ram[at >> 2] >>> 8 * (at & 3)) & (bits === 32 ? -1 : 2 ** bits - 1);
    return signed ? value : value >>> 0;
  }
  return { get story() { return story; }, get flight() { return flight; }, get ways() { return ways; } };
}

/** The controls of the flight: stop and go on, one mark for every station, leave. */
function makeBar({ toggle, leave, go }) {
  const icon = (d) => `<svg viewBox="0 0 24 24"><path d="${d}"/></svg>`, button = (title, run) => el("button", { type: "button", title, ariaLabel: title, onclick: run });
  const play = button("Stop here", toggle), marks = el("ol"), out = button("Back to the answer", leave);
  out.textContent = "Back to the answer";
  document.body.append(el("section", { id: "follow", ariaLabel: "The flight from the key to the pixel" }, play, marks, out));
  return {
    show({ stations, k, isPlaying, isOver }) {
      play.innerHTML = icon(isPlaying ? "M8 5v14M16 5v14" : isOver ? "M5 12a7 7 0 1 0 2.4-5.3M5 4v4.2h4.2" : "M8 5l11 7-11 7z");
      play.title = play.ariaLabel = isPlaying ? "Stop here" : isOver ? "Once more" : "Go on";
      marks.replaceChildren(...stations.map((s, i) => { const b = button(`Station ${i + 1}`, () => go(i)); if (i === k) b.ariaCurrent = "step"; if (i < k) b.className = "passed"; return el("li", {}, b); }));
    },
  };
}
