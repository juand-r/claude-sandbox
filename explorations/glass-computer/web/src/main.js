// Puts the parts together and runs the loop: camera, machine, picture, labels, controls.
import { loadAll, loadTransistors } from "./data.js";
import { CLOCK, startGates, WaveEngine } from "./engine.js";
import { Machine } from "./sim.js";
import { Demo } from "./demo.js";
import { Camera } from "./camera.js";
import { Renderer } from "./renderer.js";
import { Places } from "./places.js";
import { Words } from "./words.js";
import { Labels } from "./labels.js";
import { Inspector } from "./inspector.js";
import { Dive } from "./dive.js";
import { Speaker } from "./sound.js";
import { ICONS, Ui, showError } from "./ui.js";
import { KEY, listen } from "./input.js";
import { rateFor } from "./time.js";
import { Past } from "./past.js";
import { Travel } from "./travel.js";
import { Hand } from "./hand.js";
import { Lenses } from "./lens.js";
import { Marks } from "./marks.js";
import { installAnswers } from "./answer.js";
import { installCauses } from "./causes.js";
import { installWorlds } from "./worlds.js";
import { installStrip } from "./strip.js";
import { installReal } from "./real.js";
import { installAlone } from "./alone-switch.js";

const IDLE = 30;                                   // seconds without a key after which the autopilot goes on
const DOUBLE_ZOOM = 4;                             // a double click comes closer by this factor
const MARGIN = 0.2, MARGIN_LARGE = 0.02;           // share of the window left free around a small place, and around half the chip
const STEP_UP = 1.25;                              // Escape goes to the next view that is smaller at least by this factor
const DIM = 0.45;                                  // how far the rest steps back behind a pinned net
const FADE = 0.08;                                 // seconds in which the highlight and this shade come and go
const LAMP = 0.9;                                  // seconds until the lamp of the microscope is fully on
const LONGEST_FRAME = 0.05;                        // seconds; after a pause of the browser the machine does not catch up
const RATIOS = [2, 1.5, 1.25, 1, 0.8];             // device pixels per CSS pixel, less when the graphics card is slow
const SLOW_FRAME = 0.022, FRAMES_WATCHED = 45;     // seconds, frames
const LOOK_ROUND = 9;                               // frames between two looks at where the controls are
const LOAD_TRANSISTORS_AFTER = 1500;               // milliseconds after the first picture
// Keys that step through time: [ticks, instructions]. The names with a capital are places on the
// keyboard, for layouts on which the signs are elsewhere.
const STEPS = { ",": [0, -1], ".": [0, 1], "<": [-1, 0], ">": [1, 0], Comma: [0, -1], Period: [0, 1], ShiftComma: [-1, 0], ShiftPeriod: [1, 0] };

const stage = document.getElementById("stage");
addEventListener("error", (event) => showError(event.error ?? new Error(event.message)));
addEventListener("unhandledrejection", (event) => showError(event.reason));

// The labels are drawn on a canvas, which does not ask for fonts by itself.
const FONTS = ["400 13px Plate", "500 13px Plate", "600 13px Plate", "400 13px Code", "500 13px Code"];
const [data] = await Promise.all([loadAll(), ...FONTS.map((f) => document.fonts.load(f))]);
const { chip, program } = data;
const machine = new Machine(chip, await startGates(data), program);
const past = machine.past = Past.start(data);
const demo = new Demo(machine, data.demo, program);
demo.begin(data.demo.open);

const renderer = new Renderer(document.getElementById("chip"), chip);
renderer.setRom(machine.engine.rom, machine.engine.tables);
const camera = new Camera(chip.die), places = new Places(chip, program), words = new Words(machine, places), speaker = new Speaker();
const labels = new Labels(document.getElementById("text"), { chip, camera, machine, places, words });
const inspector = new Inspector({ chip, camera, machine, places, words });
const marks = new Marks({ chip, renderer, places, labels });
const travel = new Travel(machine, past, () => { idle = 0; if (travel.isNow) keysChanged(); });
const hand = machine.hand = new Hand(machine, () => travel.isNow && !demo.on);
const lenses = new Lenses(() => { idle = 0; dive.end(); });
const taps = [];                                   // the features that want to know what was clicked, see `page` below
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const setCalm = () => { camera.calm = machine.calm = calm.matches; };
calm.addEventListener("change", setCalm);
setCalm();

let aim = home;                                    // the view that was asked for: it stays in the middle of what is left of the window. null: moved by hand
let ownRate = null;                                // cycles per second chosen by the viewer, or null
let pads = 0, keyboard = 0;                        // keys held on the screen and on the keyboard
let idle = 0;                                      // seconds since the last sign of the viewer
let fresh = false;                                 // has the last click opened a lens
let pinned = null, hovered = null, pointer = null;  // things of the inspector, and where the mouse is
let lit = false, dimmed = false;                   // is something highlighted, and does everything else step back
let glow = 0, shade = 0;                           // the same, but coming and going softly

const ui = new Ui({
  pause() { machine.paused = !machine.paused; },
  step(n) { travel.byInstructions(n); },
  tick(n) { travel.byTicks(n); },
  present() { travel.back(); },
  speed(rate) { ownRate = rate; machine.rate = rate ?? rateFor(camera.z); if (rate) machine.paused = false; },
  zoomBy(f) { camera.zoomBy(f); used(); },
  zoomTo(z) { camera.zoomBy(z / (camera.goal?.z ?? camera.z)); used(); },
  whole() { show(home); },
  press(bit, on) { pads = on ? pads | bit : pads & ~bit; keysChanged(); },
  go(place) { go(place); },
  unpin() { pin(null); },
  sound() { return speaker.toggle(); },
  leave() { dive.end(); },
  covered() { aim ??= camera.z < 1.1 * camera.fit ? home : null; layout(); if (aim) camera.flyTo(aim()); },
}, chip);

const dive = new Dive({
  chip, camera, machine, places, inspector,
  speed: ui.actions.speed,
  light(thing) { dimmed = light(thing) > 0; },
  caption(text) { ui.showCaption(text); },
  room(text) { return ui.captionRoom(text); },
  started() { aim = null; pin(null); ui.closePanel(); document.body.classList.add("diving"); },
  ended() { document.body.classList.remove("diving"); },
});
ui.addTool("dive", "Guided dive", () => dive.play(), ICONS.dive);

function keysChanged() {
  const bits = pads | keyboard;
  speaker.wake();
  if (lenses.keys(bits)) return;
  if (bits) {                                      // whatever is open or stands still, the game goes on
    dive.end();
    lenses.close();
    if (travel.isNow) machine.paused = false;
  }
  if (!travel.isNow) {                             // a key in the past: the game goes on from there
    if (!bits) return;
    travel.playOn();
    demo.end();
    past.hand("you");
    hand.begin();
  }
  if (demo.on) {
    if (!bits) return;
    takeOver();
    if (bits === KEY.start) return;                // it would only pause the game that the viewer has just got
  }
  idle = 0;
  hand.hold(bits);
}
/** From now on the viewer plays, not the autopilot. */
function takeOver() {
  if (!demo.on) return;
  demo.end();
  past.hand("you");
  hand.begin();
  ui.player("you");
  if (touch() && innerWidth < innerHeight && camera.z < 1.3 * camera.fit) show(() => camera.viewOf(places.screen, 0.02));     // large enough to play
}
/** The autopilot goes on with the game when nobody has touched anything for a while, the whole
 *  chip is in view and time runs at its own pace. It only knows the program of the page. */
function watchIdle(dt) {
  const away = !demo.on && travel.isNow && !lenses.current && machine.program === program && !(pads | keyboard) && !machine.paused && ownRate === null && camera.z < 1.3 * camera.fit;
  idle = away ? idle + dt : 0;
  if (idle < IDLE) return;
  demo.goOn();
  ui.player("again");
}
const touch = () => document.body.classList.contains("touch");

/** Puts another program into the chip, as `compile` of lang/pane.mjs returns it, and
 *  switches the power on again. This is the place for an editor of the source. */
function loadProgram(image) {
  pin(null);
  travel.back();
  demo.end();
  machine.restart(image);
  renderer.setRom(machine.engine.rom, machine.engine.tables);
  places.setProgram(image);
  labels.prepareProgram();
}

/** The view at the start: the whole chip, or on an upright phone the part with the screen. */
function home() { return camera.viewOf(places.whole, 0.015); }
/** The view of a place: a small thing with its surroundings, a large one as large as possible. */
function viewOf(place, margin = null) {
  const rect = places.resolve(place), share = Math.min(1, 2 * Math.max((rect[2] - rect[0]) / chip.die.w, (rect[3] - rect[1]) / chip.die.h));
  return camera.viewOf(rect, margin ?? MARGIN + (MARGIN_LARGE - MARGIN) * share);
}
function go(place) { return show(() => viewOf(place)); }
/** view: a function that returns where to go. The view stays framed when a panel opens. */
function show(view, options) { used(); aim = view; return camera.flyTo(view(), options); }
/** Double click: fly to the thing under the pointer; if it fills the window already, or
 *  is a wire, which has no one place, just come closer there. */
function flyInto(x, y) {
  used();
  const { place } = inspector.at(x, y, 5) ?? {}, view = place && viewOf(place);
  pin(null);
  if (view && view.z > DOUBLE_ZOOM / 2 * camera.z) camera.flyTo(view); else camera.zoomBy(DOUBLE_ZOOM, x, y);
}
/** Escape: close what is open, else go back up to the next larger place on the path. */
function back() {
  if (lenses.escape()) return;
  if (ui.open) return ui.closePanel();
  if (pinned) return pin(null);
  if (!travel.isNow) return travel.back();
  used();
  camera.flyTo(inspector.path().map(([, place]) => viewOf(place)).reverse().find((v) => v.z < camera.z / STEP_UP) ?? home());
}
/** The viewer has moved the camera. */
function used() { idle = 0; aim = null; dive.end(); }

/** Lights up a thing of the inspector, or nothing. Returns the number of its shapes. With
 *  `live` its shapes have a net as fifth number and show the value of that net. */
function light(thing) {
  const shapes = thing?.shapes() ?? [];
  if (thing) renderer.setHighlight(shapes, thing.live);          // the old shapes stay until they have faded
  labels.outline = thing?.outline ?? [];
  lit = shapes.length > 0;
  return shapes.length;
}
function pin(thing, x, y) {
  pinned = thing;
  hovered = null;
  dimmed = light(thing) > 0;
  ui.showCard(thing && { ...thing, actions: thing.actions.map(([label, to]) => [label, typeof to === "function" ? to : () => go(to)]) }, x, y, true);
}
function hover(x, y) {
  if (pinned || camera.moving || dive.on) return;
  const thing = inspector.at(x, y, 4);
  stage.classList.toggle("pointing", !!thing);
  if (thing?.key === hovered?.key) return;
  hovered = thing;
  light(thing);
  ui.showCard(thing, x, y, false);
}

listen(stage, camera, {
  keys(bits) { keyboard = bits; keysChanged(); },
  key(event) {
    if (dive.on && !["Tab", "Shift"].includes(event.key)) return dive.end();
    const run = { ...ui.shortcuts, Escape: back }[event.key];
    const [ticks, instructions] = STEPS[event.key] ?? STEPS[`${event.shiftKey ? "Shift" : ""}${event.code}`] ?? [];
    if (ticks) travel.byTicks(ticks); else if (instructions) travel.byInstructions(instructions); else if (run) run(); else if (event.key.length === 1) takeOver();         // any key does it
  },
  double(x, y) {
    if (fresh) lenses.close();                     // who wants to come closer does not ask
    flyInto(x, y);
  },
  down() { const { on } = dive; dive.end(); return on; },
  tap(x, y, touch) {
    if (marks.tap(x, y)) return;
    const thing = inspector.at(x, y, touch ? 14 : 5), before = lenses.current;
    if (!taps.some((take) => take(thing, x, y))) pin(thing, x, y);
    fresh = lenses.current !== before;
  },
  hover(x, y) { pointer = [x, y]; idle = 0; },
  leave() { pointer = null; if (hovered) { hovered = null; light(null); ui.showCard(null); } },
  touch() { document.body.classList.add("touch"); speaker.wake(); },
  used,
});
if (matchMedia("(pointer: coarse)").matches) document.body.classList.add("touch");
ui.player("autopilot");

// -- the loop --------------------------------------------------------------------

let ratioStep = Math.max(0, RATIOS.findIndex((r) => r <= devicePixelRatio)), frames = 0, watched = 0;
function layout() {
  camera.resize(innerWidth, innerHeight, ui.insets);
  renderer.resize(innerWidth, innerHeight, RATIOS[ratioStep]);
  labels.resize(innerWidth, innerHeight, Math.min(2, devicePixelRatio));
}
addEventListener("resize", layout);
layout();
Object.assign(camera, home());

let lamp = calm.matches ? 1 : 0;
function frame(dt) {
  frames++;
  dive.update(dt);
  camera.update(dt);
  const { z } = camera;
  machine.rate = ownRate ?? rateFor(z);
  machine.advance(dt);
  past.follow(machine.engine);
  watchIdle(dt);
  if (frames % LOOK_ROUND === 0) labels.keepOut = ui.occupied();                    // before the lens, which may add to it
  lenses.frame(dt);
  marks.frame(dt);
  for (const part of parts) part.frame?.(dt);
  lamp = Math.min(1, lamp + dt / LAMP);
  renderer.setValues(machine.bytes);
  const near = 1 - Math.exp(-dt / FADE);
  glow += ((lit ? 1 : 0) - glow) * near;
  shade += ((dimmed ? DIM : 0) - shade) * near;
  renderer.draw(camera, { hot: glow, dim: shade, brightness: lamp * lamp * (3 - 2 * lamp) });
  labels.draw(dt, lamp);
  if (pointer) hover(...pointer);
  document.body.classList.toggle("inside", z > camera.fit * 1.25);
  document.body.classList.toggle("close", z > 1.3 * camera.viewOf(places.screen, 0).z);      // too close to play
  ui.showWhere(inspector.path(dive.at ?? camera).map(([name, place]) => [name, () => go(place)]));
  ui.update({ z, minZ: camera.minZ, maxZ: camera.maxZ, scale: machine.scale, rate: machine.rate, auto: ownRate === null, paused: machine.paused, stopped: machine.engine.state.halted !== 0, behind: past.now - travel.cycle });
  speaker.follow(machine.engine.state.tone, machine.paused ? 0 : machine.scale * CLOCK);
}

/** Fewer pixels when the graphics card cannot keep up. */
function watchSpeed(dt) {
  watched += dt;
  if (frames < FRAMES_WATCHED) return;
  if (watched / frames > SLOW_FRAME && ratioStep < RATIOS.length - 1 && !document.hidden) { ratioStep++; layout(); }
  frames = watched = 0;
}

let last = 0;
function loop(now) {
  const dt = Math.min(LONGEST_FRAME, (now - last) / 1000);
  watchSpeed((now - last) / 1000);
  last = now;
  frame(dt);                                        // if this throws, the loop ends and the error is shown
  requestAnimationFrame(loop);
}

/** What the features get: everything they can work with. Each `install` function may add a
 *  lens (lens.js), a panel (ui.js) and a function to `taps`, which gets the thing of the
 *  inspector that was clicked and returns true if it has taken care of it. What it returns
 *  is kept as page[name], and its frame(dt), if there is one, is called for every picture. */
const page = { data, chip, program, machine, past, travel, demo, camera, renderer, places, words, labels, inspector, marks, lenses, ui, speaker, dive, taps, go, show, viewOf, pin, home, calm };
const parts = [];
for (const [name, install] of Object.entries({ strip: installStrip, answers: installAnswers, causes: installCauses, worlds: installWorlds, alone: installAlone, real: installReal })) parts.push(page[name] = install(page) ?? {});

// For the tests, and for looking around in the console.
globalThis.glass = { ...page, data, machine, demo, camera, renderer, labels, inspector, places, words, ui, speaker, dive, go, pin, frame, loadProgram, speed: ui.actions.speed, get ownRate() { return ownRate; } };
if (!new URLSearchParams(location.search).has("still")) requestAnimationFrame((now) => { last = now; loop(now); });
frame(0);
document.body.dataset.ready = "1";
setTimeout(async () => {
  machine.waves = await WaveEngine.start(await loadTransistors(), chip);
  machine.waves.setKeys(machine.keys);
  document.body.dataset.slow = "1";
}, LOAD_TRANSISTORS_AFTER);
