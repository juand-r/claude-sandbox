// The screen by cause: every pixel in the colour of the key press that it is due to, and the
// same colours in the strip.
//
// A pixel is due to the most recent press without which it would look different now
// (docs/WHY.md, section 8). The worker leaves out one press after the other, the most recent
// first, and compares the screens at the end of the tick that is shown. So the picture fills
// in while it works, and what happened last comes first.
//
// The colour of a press says how long ago it began. There can be sixty presses on one screen,
// more than anybody can tell apart by colour. So the colours only keep the order in time, and
// pointing says which press it is: a pixel lifts its press, a press lifts its pixels.
import { CLOCK, TICK } from "./engine.js";
import { unlessCancelled } from "./past.js";
import { SCREEN_H, SCREEN_W } from "./places.js";
import { ICONS, el, icon } from "./ui.js";
import { KEY_NAMES, ago, capital, count } from "./words.js";

// One colour for every fourfold age, from a quarter of a second to 64 seconds; between them they
// mix. Checked with the validator of the dataviz skill on the ground #060608: even steps of
// lightness, one family of hues, at least 3.1 to 1 against the ground.
const RAMP = ["#fde0df", "#ffaabb", "#f66cb5", "#c14ac6", "#7938ce"], YOUNGEST = 0.25, STEP = 4;
const AGES = ["now", "1 s", "4 s", "16 s", "1 min"];
const NOBODY = "#77736c";                         // lit, but due to no single press
// Light that a colour keeps: for a pixel that is dark now, and for the rest while one press is lifted.
const FAINT = 0.66, OTHERS = 0.26;
const SMALL = 2.5;                                // pixels of the window; if a pixel of the screen is smaller, the view goes closer
const EXACT = "causes-exact";                     // the panel with the exact meaning
const TITLE = "Colour by key press";
const SCREEN = { area: "screen" };

const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const hex = (c) => `#${c.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("")}`;
/** The colour of a press that began so many cycles ago. */
export function colourOf(age) {
  const at = Math.min(RAMP.length - 1, Math.max(0, Math.log(age / CLOCK / YOUNGEST) / Math.log(STEP))), k = Math.min(RAMP.length - 2, Math.floor(at));
  const a = rgb(RAMP[k]), b = rgb(RAMP[k + 1]);
  return hex(a.map((v, i) => v + (b[i] - v) * (at - k)));
}
const dimmed = (colour, share) => hex(rgb(colour).map((v) => v * share));

export function installCauses(page) {
  const { machine, past, travel, strip, marks, lenses, ui, inspector, camera, places } = page;
  let asked = null, tick = null, shown = null;    // the question, the tick that it is about, and the cycle on the chip
  let found = null;                               // { owner, presses, unknown }, as far as it is known
  let done = 0, total = 0, over = false;
  let pointed = null, listed = null, lifted = null; // numbers of presses: under the pointer, chosen in the list or the strip, brighter than the rest
  let from = null;                                // the view before the lens came closer
  let ran = false;                                // did the machine run when the lens was opened
  let refill = () => {};                          // writes the panel again

  // -- the question ------------------------------------------------------------------

  const tickNow = () => travel.cycle - (machine.engine.state.time % TICK);       // the cycle in which the tick began
  function ask() {
    asked?.cancel();
    // Runs are compared at the end of a tick, when the program sleeps. The chip has to show that moment too.
    if (machine.awake) travel.byTicks(0);
    past.follow(machine.engine);
    tick = tickNow();
    [done, total, over, listed] = [0, 0, false, null];
    found = { owner: new Int16Array(SCREEN_W * SCREEN_H).fill(-1), presses: past.presses, unknown: [] };
    show();
    asked = past.causes(travel.cycle, (news) => { ({ done, total } = news); found.owner = news.owner; show(); });
    asked.then((result) => { found = result; over = true; if (result.owner.includes(-1)) done = result.presses.length; show(); }).catch(unlessCancelled);
  }

  // -- what is shown -------------------------------------------------------------------

  const age = (press) => tick + TICK - press.down;
  const lit = (p) => (machine.engine.ram[p >> 4] >>> (2 * (p & 15))) & 3;
  function show() {
    shown = travel.cycle;
    const { owner, presses } = found, owners = [...new Set(owner)].filter((k) => k >= 0), colours = [], inks = new Map();
    strip.colours = new Map(owners.map((k) => [k, colourOf(age(presses[k]))]));
    // One ink for the lit pixels of every press, one for its dark ones, and one for lit pixels that no press owns.
    const ink = (k, faint) => colours.push(dimmed(strip.colours.get(k) ?? NOBODY, k === lifted ? 1 : lifted === null ? (faint ? FAINT : 1) : OTHERS)) - 1;
    for (const k of [-1, ...owners]) inks.set(k, [ink(k, true), ink(k, false)]);
    marks.pixels({ owner: owner.map((k, p) => (k < 0 && !lit(p) ? -1 : inks.get(k)[lit(p) ? 1 : 0])), colours });
    legend.classList.toggle("working", !over);
    state.textContent = !over ? (total ? `${count(done)} of ${count(total)} key presses tested.` : "Looking for the presses.") : owner.includes(-1) ? `${count(done)} key presses tested.` : "Tested until every pixel had its press.";
    refill();
  }
  function lift(k) {
    if (k === lifted) return;
    lifted = k;
    strip.point?.(k === null ? null : found.presses[k]);
    show();
  }

  // -- words ---------------------------------------------------------------------------

  const name = (press) => `${capital(KEY_NAMES[press.key])} key, ${ago(age(press))}`;
  /** What the card says about a pixel while this lens is open. */
  function about(thing) {
    if (!thing?.pixel) return thing;
    const [x, y] = thing.pixel, p = SCREEN_W * y + x, k = found.owner[p], press = found.presses[k], value = () => "";
    if (!press) return over ? { ...thing, value, key: "no press", title: "No single press", text: "Whichever key press is left out, this pixel looks as it does now." } : { ...thing, value, key: "not yet", title: "Not known yet", text: "The key presses are being tested, the most recent first." };
    pointed = k;
    return { ...thing, value, key: `press ${k} ${lit(p) > 0}`, title: name(press), text: `Pressed by ${past.playerOf(press)}. Without this press the pixel would ${lit(p) ? "look different now" : "be lit now"}.` };
  }

  const state = el("p", { className: "state" }), close = el("button", { type: "button", className: "close", title: "Close (Esc)", onclick: () => lenses.close() }, icon(ICONS.close));
  close.setAttribute("aria-label", "Close");
  function scale() {
    const bar = el("i", {}), box = el("div", { className: "scale" }, bar, el("p", {}, ...AGES.map((text) => el("span", { textContent: text }))));
    bar.style.background = `linear-gradient(90deg, ${RAMP.join(", ")})`;
    box.setAttribute("role", "img");
    box.setAttribute("aria-label", "The colours: pale rose for a press just now, violet for a press a minute ago");
    return box;
  }
  const legend = el("section", { id: "legend", hidden: true }, close, el("h2", { textContent: TITLE }),
    el("p", { textContent: "Each pixel has the colour of the last key press without which it would look different now." }), scale(),
    el("p", { className: "grey", textContent: "Grey: no single press." }), state,
    el("button", { type: "button", className: "exact", textContent: "What this means exactly", onclick: () => { ui.openPanel(EXACT); look(); } }));
  legend.setAttribute("aria-label", TITLE);
  document.getElementById("intro").after(legend);

  ui.addPanel(EXACT, TITLE, (body) => {
    const rows = el("ol", { className: "presses" }), numbers = el("p", {});
    body.classList.add("prose");
    body.append(
      el("p", { textContent: "A pixel is due to the most recent key press without which it would look different now." }),
      el("p", { textContent: "The page finds this press by trying. It leaves one key press out of the record, runs the machine again with everything else as it was, and compares the two screens at the moment that is shown. It does this for every press since the power went on, the most recent first. A pixel belongs to the first press that makes a difference to it." }),
      el("p", { textContent: "Earlier presses often make a difference to the same pixel, because what comes later depends on them. That is why the most recent one counts." }),
      el("p", { textContent: "A pixel is grey if it looks the same whichever single press is left out. That is also so when two presses would each have been enough." }),
      el("p", { textContent: "Faint pixels are dark now. Without their press they would be lit." }),
      el("h3", { textContent: "The presses and their pixels" }), numbers, scale(), rows);
    let before = null;
    refill = () => {
      if (before === found.owner) return;
      before = found.owner;
      const shares = new Map();                   // for every press that owns pixels: [lit, dark]
      let none = 0;
      found.owner.forEach((k, p) => { if (k >= 0) (shares.get(k) ?? shares.set(k, [0, 0]).get(k))[lit(p) ? 0 : 1]++; else if (lit(p)) none++; });
      numbers.textContent = `${count(done)} presses tested${over ? "" : " so far"}, ${count(shares.size)} of them have pixels.${over ? ` ${count(none)} lit pixels are grey.` : ""}${found.unknown.length ? ` Without ${count(found.unknown.length)} of them the program did not come to rest, so there is nothing to compare.` : ""}`;
      rows.replaceChildren(...[...shares].sort(([a], [b]) => b - a).map(([k, [lit, dark]]) => {
        const press = found.presses[k], chip = el("i", {}), words = [lit && `${count(lit)} lit`, dark && `${count(dark)} dark`].filter(Boolean).join(", ");
        chip.style.background = strip.colours.get(k);
        const row = el("li", {}, el("button", { type: "button" }, chip, el("span", { textContent: name(press) }), el("small", { textContent: words })),
          el("button", { type: "button", className: "go", textContent: "Without this press", onclick: () => lenses.open("worlds", { press, instead: null }) }));
        for (const t of ["pointerenter", "focusin"]) row.addEventListener(t, () => { listed = k; });
        for (const t of ["pointerleave", "focusout"]) row.addEventListener(t, () => { listed = null; });
        return row;
      }));
    };
    refill();
  }, false);

  // -- the lens ------------------------------------------------------------------------

  /** The screen has to be in view, and its pixels large enough to be pointed at. */
  function look() {
    const [x0, y0, x1, y1] = places.resolve(SCREEN), [left, top] = camera.toScreen(x0, y1), [right, bottom] = camera.toScreen(x1, y0), free = ui.insets;
    const isInView = left >= free.left && top >= free.top && right <= innerWidth - free.right && bottom <= innerHeight - free.bottom;
    if (isInView && (right - left) / SCREEN_W >= SMALL) return;
    from ??= camera.z < 1.1 * camera.fit ? page.home : null;
    page.go(SCREEN);
  }
  /** Back to the whole chip, if the view came from there and nobody has moved it since. */
  function lookBack() {
    const { x, y, z } = page.viewOf(SCREEN), stays = Math.abs(camera.z / z - 1) < 0.01 && Math.hypot(camera.x - x, camera.y - y) * z < 2;
    if (from && (stays || camera.moving)) page.show(from);
    from = null;
  }

  const tool = ui.addTool("causes", TITLE, () => (lenses.current === "causes" ? lenses.close() : lenses.open("causes")), ICONS.causes);
  lenses.add("causes", {
    open() {
      ran = !machine.paused;
      machine.paused = true;
      tool.setAttribute("aria-pressed", "true");
      marks.grey = 1;
      inspector.about = about;
      strip.on = { point: (press) => { listed = press?.index ?? null; }, choose: (press) => lenses.open("worlds", { press, instead: null }) };
      legend.hidden = false;
      ui.settle();
      look();
      ask();
    },
    close() {
      asked?.cancel();
      asked = found = pointed = listed = lifted = null;
      refill = () => {};
      tool.removeAttribute("aria-pressed");
      if (ui.open === EXACT) ui.closePanel();
      marks.grey = 0;
      marks.pixels(null);
      strip.colours = strip.on = null;
      strip.point?.(null);
      inspector.about = null;
      legend.hidden = true;
      ui.settle();
      lookBack();
      if (ran && travel.isNow) machine.paused = false;
    },
    frame() {
      if (!machine.paused) return lenses.close();     // the picture would no longer be the one that was looked at
      if (tickNow() !== tick) ask(); else if (travel.cycle !== shown) show();
      lift(pointed ?? listed);
      pointed = null;                                 // about() says it again in every picture
    },
    escape() {
      if (ui.open !== EXACT) return false;
      ui.closePanel();
      return true;
    },
  });
  return { colourOf };
}
