// The first ten seconds, and what is real here.
//
// The ring sits on one lit pixel of the falling piece, moves with it, and asks "Why is this
// lit?". It is a button, so it can be reached with the keyboard too: arrow keys then choose any
// other pixel. It steps aside while somebody plays, and after the first answer it is gone; the
// key "?" brings it back.
//
// The panel "What is real here" says what computes what, how the chip was checked, and what is
// not real. Every number in it is counted by the page, read from the drawing, or comes from
// results/checks.json.
import { COLOURS } from "../../why/words.mjs";
import { SCREEN_H, SCREEN_W } from "./places.js";
import { ICONS, el } from "./ui.js";
import { count } from "./words.js";

const TABLES = 0x10000;                          // address of the tables, docs/ARCHITECTURE.md
const SQUARE = 8, FIELD = 4;                     // pixels of a square of the game, squares of a piece's field; game/README.md
const BOARD = 10 * SQUARE;                       // pixels, width of the board at the left of the screen
const PLAYING = 1;                               // value of the variable `mode`
const LEAST_RING = 11, AROUND = 0.95;            // radius in pixels of the window, and in pixels of the screen
const LARGEST = 60;                              // a pixel of the screen that is larger than this needs no ring
const LINE = 30;                                 // pixels, length of the hairline from the ring to the words
const WORDS = 26;                                // pixels, height of the words
const FOLLOW = 0.05, SETTLE = 0.12;              // seconds in which the ring follows the piece, and the words the ring
const JUMP = 3 * SQUARE;                         // pixels; for more it disappears here and appears there
const GONE = 0.25;                               // seconds that this takes
const HANDS_OFF = 2.5;                           // seconds without a key after which the ring comes back
const NEAR_EDGE = 12;                            // pixels

/** The falling piece, read from the variables of the game. */
class Piece {
  constructor({ places, inspector }) {
    const { globals, tables } = places.program.debug, names = ["mode", "flash", "kind", "turns", "column", "row"];
    this.at = names.map((name) => globals.find((g) => g.name === name));
    this.shapes = tables.find((t) => t.name === "shapes");
    Object.assign(this, { program: places.program, inspector });
  }
  /** Another program may have no falling pieces. */
  get exists() { return !!this.shapes && this.at.every(Boolean); }
  /** Its squares, [[column, row], ...], the highest first, or null while none is falling. */
  squares() {
    const [mode, flash, kind, turns, column, row] = this.at.map((g) => this.inspector.readVariable(g, 0));
    if (mode !== PLAYING || flash) return null;
    const i = ((this.shapes.addr - TABLES) >> 1) + kind * FIELD + turns, shape = this.program.tables[i >> 1] >>> (16 * (i & 1));
    return Array.from({ length: FIELD * FIELD }, (_, k) => k).filter((k) => (shape >>> k) & 1).map((k) => [column + k % FIELD, row + Math.floor(k / FIELD)]);
  }
}

class Ring {
  constructor(page) {
    Object.assign(this, { page, piece: new Piece(page), pixel: null, done: false, chosen: false, handsOff: HANDS_OFF, wait: 0, x: 0, y: 0, wordsAt: 0 });
    this.words = el("span", {});
    this.button = el("button", { type: "button", id: "ring", className: "comes", title: "Ask (? on the keyboard)", hidden: true, onclick: () => this.ask() }, el("i"), el("b"), this.words);
    document.getElementById("side").before(this.button);
    this.button.addEventListener("keydown", (event) => this.key(event));
    this.button.addEventListener("blur", () => this.letGo());
    // An answer that was asked for with the keyboard has been closed: here is the pixel again.
    this.button.addEventListener("focus", () => { if (this.done && !this.chosen) this.choose(this.pixel, this.ran); });
    page.dive.finished = () => { this.done = false; this.button.classList.add("comes"); };      // the dive ends in the question
    page.ui.shortcuts["?"] = () => this.choose();
    // The wheel zooms here too.
    this.button.addEventListener("wheel", (event) => { event.preventDefault(); document.getElementById("stage").dispatchEvent(new WheelEvent("wheel", event)); }, { passive: false });
  }

  colour([x, y]) { return (this.page.machine.engine.ram[(y * SCREEN_W + x) >> 4] >>> (2 * (x & 15))) & 3; }
  ask() {
    const { machine } = this.page;
    if (!machine.paused) {                         // the answer looks at the finished picture, and in it the piece may have moved on
      machine.paused = true;
      this.pixel = this.onPiece() ?? this.pixel;
      machine.paused = false;
    }
    const [x, y] = this.pixel;
    this.page.lenses.open("answer", { x, y });
  }

  // -- with the keyboard ---------------------------------------------------------

  /** Brings the ring to a pixel and gives it the keyboard. The machine stands, so that the pixel
   *  stays. ran: does it go on afterwards? */
  choose(pixel = null, ran = !this.page.machine.paused) {
    const { machine, lenses, ui } = this.page;
    lenses.close();
    machine.paused = true;                         // first, because the program finishes its picture then
    Object.assign(this, { ran, pixel: pixel ?? this.onPiece() ?? [SCREEN_W >> 1, SCREEN_H >> 1] });
    this.chosen = ui.asking = true;
    this.place(0);
    this.button.focus();
  }
  key(event) {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key], far = event.shiftKey ? SQUARE : 1;
    if (step) {
      const move = (v, d, size) => (v + d * far + size) % size;
      this.choose([move(this.pixel[0], step[0], SCREEN_W), move(this.pixel[1], step[1], SCREEN_H)], this.chosen ? this.ran : undefined);
    } else if (event.key === "Escape" && this.chosen) this.button.blur(); else return;
    event.preventDefault(); event.stopPropagation();       // here the arrows do not play
  }
  /** The keyboard has gone elsewhere: to an answer, or back to the game. */
  letGo() {
    if (!this.chosen) return;
    const { lenses, travel, machine, ui } = this.page;
    this.chosen = ui.asking = false;
    if (this.ran && !lenses.current && travel.isNow) machine.paused = false;
  }

  // -- where it is -----------------------------------------------------------------

  /** The lit pixel closest to the middle of the highest square of the piece. */
  onPiece() {
    const { machine } = this.page;
    if (machine.awake) return this.pixel;                  // the program is at work, and the picture and the variables may not agree
    const squares = this.piece.squares()?.filter(([, row]) => row >= 0);
    if (!squares?.length) return null;
    const [column, row] = squares[0], middle = (SQUARE - 1) / 2, far = ([x, y]) => Math.hypot(x % SQUARE - middle, y % SQUARE - middle);
    const lit = Array.from({ length: SQUARE * SQUARE }, (_, k) => [column * SQUARE + k % SQUARE, row * SQUARE + (k >> 3)]).filter((p) => this.colour(p));
    return lit.sort((a, b) => far(a) - far(b))[0] ?? null;
  }

  frame(dt) {
    const { lenses, dive, machine } = this.page;
    if (lenses.current === "answer") this.done = true;
    this.handsOff = machine.keys && !this.page.demo.on ? 0 : this.handsOff + dt;
    if (this.chosen) return this.place(dt);
    const wanted = !this.done && !lenses.current && !dive.on && this.piece.exists && machine.program === this.page.program && this.handsOff >= HANDS_OFF ? this.onPiece() : null;
    this.wait = Math.max(0, this.wait - dt);
    if (wanted && this.pixel && Math.hypot(wanted[0] - this.pixel[0], wanted[1] - this.pixel[1]) > JUMP) this.wait = GONE;
    this.pixel = wanted;
    if (!wanted || this.wait) return this.show(false);
    this.place(dt);
  }

  /** Puts the ring on its pixel. */
  place(dt) {
    const { camera, places, ui, calm } = this.page, [px, py] = this.pixel, [x0, y0, x1, y1] = places.pixel(px, py), size = (x1 - x0) * camera.z;
    const near = this.shown && !calm.matches ? 1 - Math.exp(-dt / FOLLOW) : 1, x = (x0 + x1) / 2, y = (y0 + y1) / 2;
    this.x += (x - this.x) * near;
    this.y += (y - this.y) * near;
    const [sx, sy] = camera.toScreen(this.x, this.y), { left, top, right, bottom } = ui.insets, inside = sx > left + NEAR_EDGE && sx < innerWidth - right - NEAR_EDGE && sy > top + NEAR_EDGE && sy < innerHeight - bottom - NEAR_EDGE;
    if (!this.chosen && (!inside || size > LARGEST)) return this.show(false);
    const colour = this.colour(this.pixel), question = `Why is this ${colour ? "lit" : "dark"}?`, r = Math.max(LEAST_RING, AROUND * size), { style } = this.button;
    if (this.words.textContent !== question) this.words.textContent = question;
    this.button.setAttribute("aria-label", this.chosen ? `${question} Pixel ${px}, ${py}, ${COLOURS[colour]}.` : `${question} Arrow keys choose another pixel.`);
    // The words stand above the piece, inside the board, where nothing else is. If there is no room, they stand above the chip.
    const half = this.words.offsetWidth / 2, [boardLeft, boardTop] = camera.toScreen(places.pixel(0, 0)[0], places.pixel(0, 0)[3]), [boardRight] = camera.toScreen(places.pixel(px < BOARD ? BOARD : SCREEN_W - 1, 0)[0], 0);
    const within = (a, b) => [a + half + 4, b - half - 4], board = within(Math.max(boardLeft, left), Math.min(boardRight, innerWidth - right)), [from, to] = board[0] < board[1] ? board : within(left, innerWidth - right), wish = sy - r - LINE - WORDS;
    const goal = Math.max(top, wish > boardTop ? wish : Math.min(wish, camera.toScreen(0, places.whole[3])[1] - WORDS));
    this.wordsAt += (goal - this.wordsAt) * (this.shown && !calm.matches ? 1 - Math.exp(-dt / SETTLE) : 1);
    style.transform = `translate(${sx.toFixed(1)}px, ${sy.toFixed(1)}px)`;
    style.setProperty("--r", `${r.toFixed(1)}px`);
    style.setProperty("--line", `${Math.max(0, sy - r - WORDS - this.wordsAt).toFixed(1)}px`);
    style.setProperty("--shift", `${(Math.min(to, Math.max(from, sx)) - sx).toFixed(1)}px`);
    this.show(true);
  }
  show(on) {
    if (on === this.shown) return;
    this.shown = on;
    if (on) this.button.hidden = false;
    this.button.classList.toggle("shown", on);
    if (!on) this.button.classList.remove("comes");
    this.button.tabIndex = on ? 0 : -1;
  }
}

// -- what is real here -----------------------------------------------------------------

/** The closest works. What they do is taken from docs/prior_work.md; a test looks every address up there. */
const WORKS = [
  ["From Gate to Game", 2026, "https://github.com/davisbuilds/oneshots/tree/main/runs/gate-to-game", "Zooms from a brick game to a transistor, and shows the source line, the instruction, the gate and the transistor behind any pixel."],
  ["Nothing but NAND", 2026, "https://github.com/Rektoooooo/nothing-but-nand", "Zooms from a running game into one wired chip, down to a transistor. Time slows on the way."],
  ["Afterimage", 2026, "https://github.com/mertkanibir/afterimage", "Goes back from a pixel through earlier instructions, and runs the program again with a change that you make."],
  ["From Switch to CPU", 2026, "https://github.com/OrelMag/MOSFETtoRISCV", "Leads from the transistor to a processor, and explains why any wire has its value."],
  ["Silicon", 2026, "https://github.com/PauLopNun/silicon", "Zooms from a processor to its gates while a game runs."],
  ["Whyline", 2004, "https://faculty.washington.edu/ajko/papers/Ko2008JavaWhyline.pdf", "Lets programmers ask why something appeared on the screen."],
  ["Cleve and Zeller", 2005, "https://www.st.cs.uni-saarland.de/papers/icse2005/p88-cleve.pdf", "Test every link in a chain of causes by changing it and running the program again."],
];

function fillPanel(body, { machine, past, chip, data, go, alone }) {
  const p = (...parts) => el("p", {}, ...parts), h3 = (textContent) => el("h3", { textContent });
  const see = (place) => el("button", { type: "button", className: "link", textContent: "Show it", onclick: () => go(place) });
  const { checks, final } = data.checks, date = new Date(data.checks.date).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }), cycles = el("b", {}), differences = el("b", {}), note = p();
  const gates = p("At full speed the page works out every gate of the chip in every clock cycle. The picture is read from the bits in the chip's memory. Nothing else draws it.");
  const all = el("span", {}), transistors = p("In slow motion it works out every transistor by itself", all, ", as a switch that needs time to charge the wire behind it.");
  body.classList.add("prose");
  body.append(
    p("This chip was never made. It is a complete drawing, and the page works out what the drawn chip does."),
    h3("What computes what"), el("div", { className: "engines" }, gates, transistors), alone.control(),
    p("Beside it runs a second simulator, written separately. It knows the instructions, but no gates. After every picture the page compares all the bits that both of them hold."),
    el("p", { className: "counts" }, cycles, " clock cycles compared so far", el("br"), differences, " differences"), note,
    p("The autopilot is not part of the chip. It looks at the memory and presses the same six keys as you."),
    h3("Which drawing"),
    p(chip.standin ? "This is a draft of the page. The shapes inside the gates are stand-ins, not the drawing that was checked." : "The page shows the drawing that was checked, shape by shape."),
    p({ drawing: "The transistors that run in slow motion were read out of the drawing.", circuit: "The transistors that run in slow motion come from the circuit, not from the drawing." }[data.transistorsFrom]),
    h3("How the chip was checked"), p(`Numbers of ${date}, each from the output of the program that made the check.${final ? "" : " The chip is still being changed, so these are not the last ones."}`),
    el("ol", { className: "checks" }, ...checks.filter((c) => c.amount !== null).map((c) => el("li", {}, el("b", { textContent: c.title }), p(c.text),
      el("p", { className: "result", textContent: `${count(c.amount)} ${c.unit}${c.differences === null ? "" : c.differences === 0 ? ", no difference" : `, ${count(c.differences)} differences`}` })))),
    h3("What is not real"), el("ul", {},
      el("li", {}, "The plates that show the picture are wired to the memory cells below them. Nothing says how they would give light. ", see({ pixel: [SCREEN_W >> 1, SCREEN_H >> 1] })),
      el("li", {}, "The pads have no protection against static electricity. ", see({ pad: "key[0]" })),
      el("li", {}, "The circuits that choose a row in the memories draw current all the time."),
      // tsim/README.md, "How accurate are the times": from 0.40 to 1.98 of what ngspice says.
      el("li", {}, "The times in slow motion are estimates from the sizes of the transistors and wires. Next to a more exact simulator they were right within a factor of three."),
      el("li", {}, "The colours of the metals and the light of the screen are chosen for the eye.")),
    h3("What was there before"),
    p("Going from a running game down to a transistor has been done before, and so has asking why a pixel looks as it does. These works are the closest."),
    el("ul", { className: "works" }, ...WORKS.map(([name, year, href, text]) => el("li", {}, el("a", { href, target: "_blank", rel: "noopener noreferrer", textContent: name }), `, ${year}. ${text}`))));
  return () => {
    const { compared } = past, first = compared.first;
    cycles.textContent = count(compared.cycles);
    differences.textContent = count(compared.differences);
    note.textContent = first ? `The first one was seen after cycle ${count(first.cycle)}: ${first.what.join(", ")}.` : "";
    all.textContent = machine.waves ? `, ${count(machine.waves.transistors)} in all` : "";      // engine T is loaded after the first picture
    const isAlone = machine.slow || machine.alone.rules;                                       // alone.js
    gates.classList.toggle("now", !isAlone);
    transistors.classList.toggle("now", isAlone);
  };
}

export function installReal(page) {
  const { ui } = page, ring = new Ring(page);
  ui.addPanel("real", "What is real here", (body) => fillPanel(body, page), ICONS.real);
  return { ring, frame(dt) { ring.frame(dt); } };
}
