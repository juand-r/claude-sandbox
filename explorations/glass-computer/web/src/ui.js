// Everything around the chip: readouts, buttons, the card that names things, the
// side panel, errors. The page itself is in index.html; here it gets its life.
//
// Where things stand is decided by style.css alone. `insets` reads from the page which part of
// the window is left for the chip.
import { CLOCK, TICK } from "./engine.js";
import { KEY, holdButton } from "./input.js";
import { SPEEDS } from "./time.js";
import { PLAYING, ago, capital, count, duration, length, round } from "./words.js";

const $ = (id) => document.getElementById(id);
export const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
export const icon = (d) => { const t = document.createElement("template"); t.innerHTML = `<svg viewBox="0 0 24 24"><path d="${d}"/></svg>`; return t.content.firstChild; };
export const ICONS = {
  close: "M6 6l12 12M18 6L6 18", dive: "M4.5 5h15M7 8.5h10M9.5 12h5M12 12v7.5M9 16.8l3 3 3-3",
  causes: "M4.5 4.5h6v6h-6zM13.5 4.5h6v6h-6zM4.5 13.5h6v6h-6zM13.5 13.5h6v6h-6z", real: "M12 21a9 9 0 1 1 0-18 9 9 0 0 1 0 18zM12 11v5.5M12 7.6v.1",
  sound: "M5 10v4h3l4 4V6l-4 4zM15.5 9.5a4 4 0 0 1 0 5M18 7a7.5 7.5 0 0 1 0 10", mute: "M5 10v4h3l4 4V6l-4 4zM16 10l4 4M20 10l-4 4",
};

/** Shows what went wrong, in words and with the details. Nothing is hidden. */
export function showError(error) {
  const box = $("error");
  if (!box.hidden) return;                         // the first one is the cause
  box.hidden = false;
  box.replaceChildren(el("h2", { textContent: "The page has stopped because something is wrong." }), el("div", { textContent: error.message ?? String(error) }), el("pre", { textContent: error.stack ?? "" }));
  console.error(error);
}

const TOOLS = ["causes", "dive", "real", "sound"];   // their order; tools that are not named here stand before "sound"
// Names on the zoom ruler: from this zoom (pixels per lambda) on you can see it.
const LANDMARKS = [[0.35, "functions"], [1.5, "source lines"], [3.2, "gates"], [11, "transistors"]];
const LEVEL_GAP = 19;                              // pixels, least distance between two names on the ruler
const RULER_END = 9;                               // pixels between the ends of the scale and of the ruler
const WHOLE = 0.94;                                // share of the free height that the whole chip takes (home() in main.js)
const SMALL = matchMedia("(max-width: 860px), (max-height: 520px)");       // a small window, as in style.css
const COLUMN = 130;                                // pixels; words beside the chip need so much room at least
const BAR_LONGEST = 150;                           // pixels
const NARROW = 700;                                // pixels; the path is shortened below this width
const CARD_GAP = 18;                               // pixels between the pointer and the card
const CAPTION_GAP = 10;                            // pixels between a thing with a frame and the caption under it

export class Ui {
  /** actions: { pause(), step(n), tick(n), present(), speed(rate or null), zoomBy(f), zoomTo(z), whole(), press(bit, on), go(place), unpin(), sound(), leave(), covered() }.
   *  covered() is called when another part of the window is left for the chip. */
  constructor(actions, { lambdaUm, die }) {
    Object.assign(this, { actions, lambdaUm, die, panels: new Map(), asking: false });       // asking: the arrow keys choose a pixel (real.js)
    const click = { pause: () => actions.pause(), step: () => actions.step(1), "step-back": () => actions.step(-1), tick: () => actions.tick(1), "tick-back": () => actions.tick(-1),
      present: () => actions.present(), auto: () => actions.speed(null), closer: () => actions.zoomBy(2), further: () => actions.zoomBy(0.5), whole: () => actions.whole(), leave: () => actions.leave(),
      gauge: () => $("gauge").setAttribute("aria-expanded", $("transport").classList.toggle("open")) };
    for (const [id, run] of Object.entries(click)) $(id).onclick = run;
    /** Keys that do the same as a button: event.key -> function. */
    this.shortcuts = { p: click.pause, 0: click.whole, Home: click.whole, m: () => this.sound.click() };
    this.speed = $("speed").querySelector("input");
    this.speed.max = SPEEDS.length - 1;
    this.speed.oninput = () => actions.speed(SPEEDS[this.speed.value]);
    for (const b of $("pads").querySelectorAll("button")) holdButton(b, (on) => { b.classList.toggle("down", on); actions.press(KEY[b.dataset.key], on); });
    this.makeRuler();
    this.sound = this.addTool("sound", "Sound", () => this.showSound(actions.sound()), ICONS.mute);
    this.showSound(false);
    new ResizeObserver(() => requestAnimationFrame(() => this.settle())).observe($("free"));
  }
  /** The free part of the window may have changed: a panel, the strip, the size of the window. Words
   *  beside the chip get the room that the whole chip leaves them, or give way. */
  settle() {
    const { die } = this, { width, height } = $("free").getBoundingClientRect(), wide = Math.min(width, height * WHOLE * die.w / die.h), margin = Math.round((width - wide) / 2);
    document.body.style.setProperty("--margin", `${margin}px`);
    document.body.classList.toggle("tight", margin < COLUMN);
    document.body.classList.toggle("icons", margin < COLUMN || SMALL.matches);
    const key = [innerWidth, innerHeight, ...Object.values(this.insets)].join();
    if (key === this.settled) return;
    this.settled = key;
    this.actions.covered();
  }
  showSound(on) {
    this.sound.setAttribute("aria-pressed", on);
    this.sound.title = on ? "Sound is on (M)" : "Sound is off (M)";
    this.sound.querySelector("svg").replaceWith(icon(on ? ICONS.sound : ICONS.mute));
  }

  /** A tool at the right edge. picture: the path of an icon, which stands for the title on small windows. */
  addTool(id, title, run, picture = null) {
    const button = el("button", { type: "button", id: `tool-${id}`, title, onclick: run }, ...(picture ? [icon(picture)] : []), el("span", { textContent: title }));
    button.setAttribute("aria-label", title);
    button.classList.toggle("pictured", !!picture);
    const rank = (tool) => { const at = TOOLS.indexOf(tool.id.slice("tool-".length)); return at < 0 ? TOOLS.length - 1.5 : at; };
    $("tools").insertBefore(button, [...$("tools").children].find((other) => rank(other) > rank(button)) ?? null);
    return button;
  }

  /** A panel: beside the chip, in an upright window a sheet from below. `fill(body)` is called when it
   *  opens and may return a function that is called in every frame while it is open. picture: the icon
   *  of its tool; false: it has no tool, only openPanel() opens it. */
  addPanel(id, title, fill, picture = null) {
    const button = picture === false ? null : this.addTool(id, title, () => (this.open === id ? this.closePanel() : this.openPanel(id)), picture);
    this.panels.set(id, { title, fill, button });
  }
  openPanel(id) {
    const { title, fill, button } = this.panels.get(id), box = $("panel"), body = el("div", { className: "body" });
    this.closePanel();
    // Somebody who uses the keyboard goes on reading in the panel, and comes back when it closes.
    this.opener = document.activeElement?.matches(":focus-visible") ? document.activeElement : null;
    const close = el("button", { type: "button", title: "Close (Esc)", onclick: () => this.closePanel() }, icon(ICONS.close));
    close.setAttribute("aria-label", "Close");
    box.replaceChildren(el("header", {}, el("h2", { textContent: title, tabIndex: -1 }), close), body);
    box.setAttribute("aria-label", title);
    box.dataset.id = id;
    box.hidden = false;
    document.body.classList.add("beside");
    this.open = id;
    button?.setAttribute("aria-pressed", "true");
    this.refresh = fill(body) ?? null;
    if (this.opener) box.querySelector("h2").focus();
    this.settle();
  }
  closePanel() {
    if (!this.open) return;
    this.panels.get(this.open).button?.removeAttribute("aria-pressed");
    this.open = this.refresh = null;
    $("panel").hidden = true;
    document.body.classList.remove("beside");
    this.opener?.focus();
    this.opener = null;
    this.settle();
  }

  /** How much of the window is covered at each edge, in pixels. The rest is for the chip. */
  get insets() {
    const { left, top, right, bottom } = $("free").getBoundingClientRect(), panel = $("panel").getBoundingClientRect();
    const sheet = this.open && panel.left < right - 1;          // it lies on the lower part, not beside it
    return { left, top, right: innerWidth - right, bottom: innerHeight - (sheet ? Math.min(bottom, panel.top) : bottom) };
  }

  // -- the card -------------------------------------------------------------------

  /** thing: { title, text, value(), actions: [[label, run], ...] } or null. (x, y): where it is on the window. */
  showCard(thing, x, y, pinned) {
    const card = $("card");
    this.thing = thing;
    card.hidden = !thing;
    if (!thing) return;
    this.value = el("p", { className: "value" });
    card.classList.toggle("pinned", pinned);
    card.replaceChildren(el("h2", { textContent: thing.title }), this.value, el("p", { textContent: thing.text }));
    if (pinned) {
      if (thing.actions?.length) card.append(el("div", { className: "actions" }, ...thing.actions.map(([label, run]) => el("button", { type: "button", textContent: label, onclick: run }))));
      const close = el("button", { type: "button", className: "close", title: "Close (Esc)", onclick: () => this.actions.unpin() }, icon(ICONS.close));
      close.setAttribute("aria-label", "Close");
      card.append(close);
    }
    this.updateCard();
    const w = card.offsetWidth, h = card.offsetHeight;
    const left = x + CARD_GAP + w < innerWidth - 8 ? x + CARD_GAP : Math.max(8, x - CARD_GAP - w);
    card.style.left = `${left}px`;
    card.style.top = `${Math.min(innerHeight - h - 12, Math.max(56, y - 24))}px`;
  }
  updateCard() {
    if (!this.thing) return;
    const text = this.thing.value?.() ?? "";
    if (this.value.textContent !== text) this.value.textContent = text;
    this.value.hidden = !text;
  }

  // -- readouts, once per frame -----------------------------------------------------

  /** state: { z, minZ, maxZ, scale (chip seconds per second), rate, auto, paused, stopped, behind (cycles between the moment that is shown and now) } */
  update(state) {
    const { z } = state;
    // The longest round length that fits: 1, 2 or 5 times a power of ten.
    const most = (BAR_LONGEST / z) * this.lambdaUm, ten = 10 ** Math.floor(Math.log10(most)), um = ten * (most / ten >= 5 ? 5 : most / ten >= 2 ? 2 : 1);
    const [bar, label] = $("bar").children;
    bar.style.width = `${(um / this.lambdaUm) * z}px`;
    setText(label, length(um));
    const past = state.behind > 0;
    setText($("clock").firstElementChild, state.stopped ? "The machine has stopped." : past ? `${capital(state.behind < TICK ? cycles(state.behind) : ago(state.behind))}.` : state.paused ? "Time stands still." : `1 second here is ${duration(state.scale)} on the chip`);
    $("present").hidden = !past;
    setText($("player"), PLAYING[this.asking ? "asking" : past || state.paused ? "standing" : this.who](document.body.classList.contains("touch")));
    $("pause").classList.toggle("stopped", state.paused);
    $("pause").setAttribute("aria-label", state.paused ? "Go on" : "Pause");
    $("auto").setAttribute("aria-pressed", state.auto);
    const step = SPEEDS.reduce((best, r, i) => (Math.abs(Math.log(r / state.rate)) < Math.abs(Math.log(SPEEDS[best] / state.rate)) ? i : best), 0);
    if (document.activeElement !== this.speed || state.auto) this.speed.value = step;
    this.speed.setAttribute("aria-valuetext", state.rate >= CLOCK * 0.99 ? "real time" : `${round(state.rate)} clock cycles per second`);
    this.speed.title = `${state.rate >= 1000 ? count(Number(state.rate.toPrecision(2))) : round(state.rate)} clock cycles per second`;
    this.drawRuler(state);
    this.updateCard();
    this.refresh?.();
  }

  /** Where the middle of the window is: [[name, run], ...] from large to small. */
  showWhere(path) {
    if (innerWidth < NARROW && path.length > 3) path = [path[0], ...path.slice(-2)];
    const key = path.map((p) => p[0]).join("|");
    if (key === this.whereKey) return;
    this.whereKey = key;
    $("where").replaceChildren(...path.flatMap(([name, run], i) => [...(i ? [el("i", { textContent: "\u203a" })] : []), el("button", { type: "button", textContent: name, onclick: run })]));
  }

  /** Rectangles of the window that are covered by controls. */
  occupied() {
    const parts = ["where", "scale", "transport", "zoom", "card", "caption", "intro", "legend", "player", "leave", "panel", "strip"].map($);
    return [...parts, ...$("tools").children, ...$("pads").children].filter((e) => e && !e.hidden && e.checkVisibility({ opacityProperty: true, visibilityProperty: true })).map((e) => {
      const r = e.getBoundingClientRect();
      return { x: r.left - 6, y: r.top - 4, w: r.width + 12, h: r.height + 8 };
    });
  }

  showCaption(text) { $("caption").hidden = !text; setText($("caption"), text ?? ""); }
  /** How many pixels at the foot of the free part of the window a caption with this text takes. */
  captionRoom(text) {
    const box = $("caption"), { hidden, textContent } = box;
    Object.assign(box, { hidden: false, textContent: text });
    const room = $("free").getBoundingClientRect().bottom - box.getBoundingClientRect().top;
    Object.assign(box, { hidden, textContent });
    return room + CAPTION_GAP;
  }
  /** Who has the keys of the game: "autopilot", "you", or "again" when the autopilot goes on because nobody pressed a key. */
  player(who) { this.who = who; }

  // -- the zoom ruler -----------------------------------------------------------------

  makeRuler() {
    const track = this.track = $("track"), canvas = track.querySelector("canvas");
    this.rulerPen = canvas.getContext("2d");
    this.levels = [null, ...LANDMARKS].map((mark) => {
      const button = el("button", { type: "button", textContent: mark ? mark[1] : "whole chip", onclick: () => (mark ? this.actions.zoomTo(mark[0] * 1.15) : this.actions.whole()) });
      return { mark, button };
    });
    $("levels").append(...this.levels.map((l) => l.button));
    const set = (event) => { const r = track.getBoundingClientRect(); this.actions.zoomTo(this.zAt((r.bottom - RULER_END - event.clientY) / (r.height - 2 * RULER_END))); };
    track.addEventListener("pointerdown", (event) => { track.setPointerCapture(event.pointerId); this.rulerHeld = true; set(event); });
    track.addEventListener("pointermove", (event) => { if (this.rulerHeld) set(event); });
    for (const t of ["pointerup", "pointercancel"]) track.addEventListener(t, () => { this.rulerHeld = false; });
    track.addEventListener("keydown", (event) => {
      const step = { ArrowUp: 1.3, ArrowDown: 1 / 1.3, PageUp: 3, PageDown: 1 / 3 }[event.key];
      if (!step) return;
      event.preventDefault(); event.stopPropagation();
      this.actions.zoomBy(step);
    });
  }
  zAt(t) { const { minZ, maxZ } = this.zoomRange; return minZ * (maxZ / minZ) ** Math.min(1, Math.max(0, t)); }

  drawRuler({ z, minZ, maxZ }) {
    this.zoomRange = { minZ, maxZ };
    const { track, rulerPen: pen } = this, w = track.offsetWidth, h = track.offsetHeight, ratio = Math.min(2, devicePixelRatio), key = `${z.toPrecision(4)} ${minZ} ${w} ${h} ${ratio}`;
    if (key === this.rulerKey || !h) return;
    this.rulerKey = key;
    const place = (v) => h - RULER_END - (h - 2 * RULER_END) * Math.log(v / minZ) / Math.log(maxZ / minZ), fit = minZ / 0.75, here = place(z);
    // From below: every name at its place, or as close to it as the name under it allows.
    let last = Infinity;
    for (const { mark, button } of this.levels) {
      last = Math.min(place(mark?.[0] ?? fit), last - LEVEL_GAP);
      button.style.top = `${last}px`;
      button.classList.toggle("near", Math.abs(last - here) < LEVEL_GAP / 2);
    }
    track.setAttribute("aria-valuenow", Math.round(100 * Math.log(z / minZ) / Math.log(maxZ / minZ)));
    track.setAttribute("aria-valuetext", LANDMARKS.findLast(([from]) => z >= from)?.[1] ?? "whole chip");
    pen.canvas.width = w * ratio; pen.canvas.height = h * ratio;
    pen.setTransform(ratio, 0, 0, ratio, 0, 0);
    const line = (from, y) => { pen.moveTo(w - from, Math.round(y) + 0.5); pen.lineTo(w - 2, Math.round(y) + 0.5); };
    pen.beginPath();
    for (let k = 0, v = fit; v <= maxZ * 1.001; k++, v = fit * 2 ** (k / 2)) line(k % 2 ? 6 : 10, place(v));
    // A dark line under every light one keeps the scale readable over a bright chip.
    const stroke = (colour, width) => { pen.strokeStyle = colour; pen.lineWidth = width; pen.stroke(); };
    stroke("rgba(6,6,8,.55)", 3);
    stroke("rgba(239,231,217,.62)", 1);
    pen.beginPath(); line(30, here);
    stroke("rgba(6,6,8,.8)", 4.5);
    stroke("#f8b56a", 2);
    track.setAttribute("aria-valuenow", Math.round(100 * Math.log(z / minZ) / Math.log(maxZ / minZ)));
    track.setAttribute("aria-valuetext", `${round(z / fit)} times`);
  }
}

const cycles = (n) => `${count(n)} clock cycle${n === 1 ? "" : "s"} ago`;
const setText = (node, text) => { if (node.textContent !== text) node.textContent = text; };
