// Everything around the chip: readouts, buttons, the card that names things, the
// side panel, errors. The page itself is in index.html; here it gets its life.
import { CLOCK } from "./engine.js";
import { KEY, holdButton } from "./input.js";
import { SPEEDS } from "./time.js";
import { count, duration, length, round } from "./words.js";

const $ = (id) => document.getElementById(id);
export const el = (tag, props = {}, ...children) => { const e = Object.assign(document.createElement(tag), props); e.append(...children); return e; };
const icon = (d) => { const t = document.createElement("template"); t.innerHTML = `<svg viewBox="0 0 24 24"><path d="${d}"/></svg>`; return t.content.firstChild; };
export const ICONS = { close: "M6 6l12 12M18 6L6 18", dive: "M4.5 5h15M7 8.5h10M9.5 12h5M12 12v7.5M9 16.8l3 3 3-3", sound: "M5 10v4h3l4 4V6l-4 4zM15.5 9.5a4 4 0 0 1 0 5M18 7a7.5 7.5 0 0 1 0 10", mute: "M5 10v4h3l4 4V6l-4 4zM16 10l4 4M20 10l-4 4" };

/** Shows what went wrong, in words and with the details. Nothing is hidden. */
export function showError(error) {
  const box = $("error");
  if (!box.hidden) return;                         // the first one is the cause
  box.hidden = false;
  box.replaceChildren(el("h2", { textContent: "The page has stopped because something is wrong." }), el("div", { textContent: error.message ?? String(error) }), el("pre", { textContent: error.stack ?? "" }));
  console.error(error);
}

// Names on the zoom ruler: from this zoom (pixels per lambda) on you can see it.
const LANDMARKS = [[0.35, "functions"], [1.5, "source lines"], [3.2, "gates"], [11, "transistors"]];
const BAR_LONGEST = 150;                           // pixels
const RULER_SIZE = [92, 300];                      // pixels, as in style.css
const NARROW = 700;                                // pixels; the path is shortened below this width
const CARD_GAP = 18;                               // pixels between the pointer and the card

export class Ui {
  /** actions: { pause(), step(), speed(rate or null), zoomBy(f), zoomTo(z), whole(), press(bit, on), go(place), unpin(), mute(), leave(), covered() }.
   *  covered() is called when a panel has opened or closed. */
  constructor(actions, lambdaUm) {
    Object.assign(this, { actions, lambdaUm, panels: new Map() });
    $("pause").onclick = () => actions.pause();
    $("step").onclick = () => actions.step();
    $("auto").onclick = () => actions.speed(null);
    $("closer").onclick = () => actions.zoomBy(2);
    $("further").onclick = () => actions.zoomBy(0.5);
    $("whole").onclick = () => actions.whole();
    $("leave").onclick = () => actions.leave();
    $("gauge").onclick = () => $("gauge").setAttribute("aria-expanded", $("transport").classList.toggle("open"));
    this.speed = $("speed").querySelector("input");
    this.speed.max = SPEEDS.length - 1;
    this.speed.oninput = () => actions.speed(SPEEDS[this.speed.value]);
    for (const b of $("pads").querySelectorAll("button")) holdButton(b, (on) => { b.classList.toggle("down", on); actions.press(KEY[b.dataset.key], on); });
    this.makeRuler();
    this.sound = this.addTool("sound", "Sound", () => this.sound.replaceChildren(icon(actions.mute() ? ICONS.mute : ICONS.sound)));
    this.sound.replaceChildren(icon(ICONS.sound));
  }

  /** A button in the upper right corner. picture: the path of an icon, which stands for
   *  the title on small windows. */
  addTool(id, title, run, picture = null) {
    const button = el("button", { type: "button", id: `tool-${id}`, title, onclick: run }, ...(picture ? [icon(picture)] : []), el("span", { textContent: title }));
    button.setAttribute("aria-label", title);
    button.classList.toggle("pictured", !!picture);
    $("tools").prepend(button);
    return button;
  }

  /** A panel with its button: beside the chip, on small windows a sheet from below. `fill(body)`
   *  is called when it opens and may return a function that is called in every frame while it
   *  is open. */
  addPanel(id, title, fill, picture = null) {
    this.panels.set(id, { title, fill, button: this.addTool(id, title, () => (this.open === id ? this.closePanel() : this.openPanel(id)), picture) });
  }
  openPanel(id) {
    const { title, fill, button } = this.panels.get(id), box = $("panel"), body = el("div", { className: "body" });
    this.closePanel();
    const close = el("button", { type: "button", title: "Close (Esc)", onclick: () => this.closePanel() }, icon(ICONS.close));
    close.setAttribute("aria-label", "Close");
    box.replaceChildren(el("header", {}, el("h2", { textContent: title }), close), body);
    box.hidden = false;
    document.body.classList.add("beside");
    this.open = id;
    button.setAttribute("aria-pressed", "true");
    this.refresh = fill(body) ?? null;
    this.actions.covered();
  }
  closePanel() {
    if (!this.open) return;
    this.panels.get(this.open).button.removeAttribute("aria-pressed");
    this.open = this.refresh = null;
    $("panel").hidden = true;
    document.body.classList.remove("beside");
    this.actions.covered();
  }
  /** How many pixels the open panel covers at the right and at the bottom of the window. */
  get panelSize() {
    const { width, top } = $("panel").getBoundingClientRect();
    return !this.open ? { right: 0, bottom: 0 } : width < innerWidth ? { right: width, bottom: 0 } : { right: 0, bottom: innerHeight - top };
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

  /** state: { z, minZ, maxZ, scale (chip seconds per second), rate, auto, paused, stopped } */
  update(state) {
    const { z } = state;
    // The longest round length that fits: 1, 2 or 5 times a power of ten.
    const most = (BAR_LONGEST / z) * this.lambdaUm, ten = 10 ** Math.floor(Math.log10(most)), um = ten * (most / ten >= 5 ? 5 : most / ten >= 2 ? 2 : 1);
    const [bar, label] = $("bar").children;
    bar.style.width = `${(um / this.lambdaUm) * z}px`;
    setText(label, length(um));
    setText($("clock"), state.stopped ? "The machine has stopped." : state.paused ? "Time stands still." : `1 second here is ${duration(state.scale)} on the chip`);
    $("pause").classList.toggle("stopped", state.paused);
    $("pause").setAttribute("aria-pressed", state.paused);
    $("auto").setAttribute("aria-pressed", state.auto);
    const step = SPEEDS.reduce((best, r, i) => (Math.abs(Math.log(r / state.rate)) < Math.abs(Math.log(SPEEDS[best] / state.rate)) ? i : best), 0);
    if (document.activeElement !== this.speed || state.auto) this.speed.value = step;
    this.speed.setAttribute("aria-valuetext", state.rate >= CLOCK * 0.99 ? "real time" : `${round(state.rate)} instructions per second`);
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
    return ["where", "tools", "scale", "transport", "zoom", "pads", "card", "caption", "intro", "leave", "panel"].map($).filter((e) => !e.hidden && getComputedStyle(e).opacity > 0.3 && e.offsetWidth).map((e) => {
      const r = e.getBoundingClientRect();
      return { x: r.left - 6, y: r.top - 4, w: r.width + 12, h: r.height + 8 };
    });
  }

  showCaption(text) { $("caption").hidden = !text; setText($("caption"), text ?? ""); }
  invite(text) { setText($("invite"), text); }

  // -- the zoom ruler -----------------------------------------------------------------

  makeRuler() {
    const box = this.ruler = $("ruler"), canvas = el("canvas");
    box.append(canvas);
    this.rulerPen = canvas.getContext("2d");
    const set = (event) => { const r = box.getBoundingClientRect(); this.actions.zoomTo(this.zAt((r.bottom - 8 - event.clientY) / (r.height - 16))); };
    box.addEventListener("pointerdown", (event) => { box.setPointerCapture(event.pointerId); this.rulerHeld = true; set(event); });
    box.addEventListener("pointermove", (event) => { if (this.rulerHeld) set(event); });
    for (const t of ["pointerup", "pointercancel"]) box.addEventListener(t, () => { this.rulerHeld = false; box.blur(); });
    box.addEventListener("keydown", (event) => {
      const step = { ArrowUp: 1.3, ArrowDown: 1 / 1.3, PageUp: 3, PageDown: 1 / 3 }[event.key];
      if (!step) return;
      event.preventDefault(); event.stopPropagation();
      this.actions.zoomBy(step);
    });
  }
  zAt(t) { const { minZ, maxZ } = this.zoomRange; return minZ * (maxZ / minZ) ** Math.min(1, Math.max(0, t)); }

  drawRuler({ z, minZ, maxZ }) {
    this.zoomRange = { minZ, maxZ };
    const pen = this.rulerPen, [w, h] = RULER_SIZE, ratio = Math.min(2, devicePixelRatio), key = `${z.toPrecision(4)} ${minZ} ${ratio}`;
    if (key === this.rulerKey || !this.ruler.offsetParent) return;
    this.rulerKey = key;
    pen.canvas.width = w * ratio; pen.canvas.height = h * ratio;
    pen.setTransform(ratio, 0, 0, ratio, 0, 0);
    const place = (v) => h - 8 - (h - 16) * Math.log(v / minZ) / Math.log(maxZ / minZ);
    pen.beginPath();
    const fit = minZ / 0.75;
    for (let k = 0, v = fit; v <= maxZ * 1.001; k++, v = fit * 2 ** (k / 2)) { const y = Math.round(place(v)) + 0.5; pen.moveTo(w - (k % 2 ? 5 : 9), y); pen.lineTo(w - 1, y); }
    // A dark line under every light one keeps the scale readable over a bright chip.
    const stroke = (colour, width) => { pen.strokeStyle = colour; pen.lineWidth = width; pen.stroke(); };
    stroke("rgba(6,6,8,.55)", 3);
    stroke("rgba(239,231,217,.62)", 1);
    pen.font = "400 13px Plate"; pen.textAlign = "right"; pen.textBaseline = "middle"; pen.lineJoin = "round";
    const here = place(z);
    for (const [v, name] of [[fit, "whole chip"], ...LANDMARKS]) {
      const y = place(v);
      pen.strokeStyle = "rgba(6,6,8,.7)"; pen.lineWidth = 3.5; pen.strokeText(name, w - 19, y);
      pen.fillStyle = `rgba(239,231,217,${0.62 + 0.38 * Math.max(0, 1 - Math.abs(y - here) / 26)})`; pen.fillText(name, w - 19, y);
    }
    pen.beginPath(); pen.moveTo(w - 16, here); pen.lineTo(w - 1, here);
    stroke("rgba(6,6,8,.8)", 4.5);
    stroke("#f8b56a", 2);
    this.ruler.setAttribute("aria-valuenow", Math.round(100 * Math.log(z / minZ) / Math.log(maxZ / minZ)));
    this.ruler.setAttribute("aria-valuetext", `${round(z / fit)} times`);
  }
}

const setText = (node, text) => { if (node.textContent !== text) node.textContent = text; };
