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
import { Speaker } from "./sound.js";
import { Ui, showError } from "./ui.js";
import { listen } from "./input.js";
import { rateFor } from "./time.js";

const IDLE = 30;                                   // seconds without a key after which the recorded player goes on
const DEMO_START = 12;                             // seconds into the recorded game at which the page opens
const DOUBLE_ZOOM = 4;                             // a double click comes closer by this factor
const MARGIN = 0.2, MARGIN_LARGE = 0.02;           // share of the window left free around a small place, and around half the chip
const STEP_UP = 1.25;                              // Escape goes to the next view that is smaller at least by this factor
const DIM = 0.45;                                  // how far the rest steps back behind a pinned net
const LAMP = 0.9;                                  // seconds until the lamp of the microscope is fully on
const LONGEST_FRAME = 0.05;                        // seconds; after a pause of the browser the machine does not catch up
const FOOT = 58;                                   // pixels under the chip that belong to the controls
const RATIOS = [2, 1.5, 1.25, 1, 0.8];             // device pixels per CSS pixel, less when the graphics card is slow
const SLOW_FRAME = 0.022, FRAMES_WATCHED = 45;     // seconds, frames
const LOOK_ROUND = 9;                               // frames between two looks at where the controls are
const LOAD_TRANSISTORS_AFTER = 1500;               // milliseconds after the first picture

const stage = document.getElementById("stage");
addEventListener("error", (event) => showError(event.error ?? new Error(event.message)));
addEventListener("unhandledrejection", (event) => showError(event.reason));

// The labels are drawn on a canvas, which does not ask for fonts by itself.
const FONTS = ["400 13px Plate", "500 13px Plate", "600 13px Plate", "400 13px Code", "500 13px Code"];
const [data] = await Promise.all([loadAll(), ...FONTS.map((f) => document.fonts.load(f))]);
const { chip, program } = data;
const machine = new Machine(chip, await startGates(data), program);
const demo = new Demo(machine, data.demo);
machine.recorded = demo;
demo.begin(DEMO_START * CLOCK);

const renderer = new Renderer(document.getElementById("chip"), chip);
renderer.setRom(machine.engine.rom, machine.engine.tables);
const camera = new Camera(chip.die), places = new Places(chip, program), words = new Words(machine, places), speaker = new Speaker();
const labels = new Labels(document.getElementById("text"), { chip, camera, machine, places, words });
const inspector = new Inspector({ chip, camera, machine, places, words });
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const setCalm = () => { camera.calm = calm.matches; };
calm.addEventListener("change", setCalm);
setCalm();

let ownRate = null;                                // cycles per second chosen by the viewer, or null
let pads = 0, keyboard = 0;                        // keys held on the screen and on the keyboard
let idle = 0;                                      // seconds since the last sign of the viewer
let pinned = null, hovered = null, pointer = null;  // things of the inspector, and where the mouse is
let dimmed = false;                                // everything but the pinned net steps back

const ui = new Ui({
  pause() { machine.paused = !machine.paused; },
  step() { machine.step(); },
  speed(rate) { ownRate = rate; if (rate) machine.paused = false; },
  zoomBy(f) { camera.zoomBy(f); used(); },
  zoomTo(z) { camera.zoomBy(z / (camera.goal?.z ?? camera.z)); used(); },
  whole() { camera.flyTo(home()); },
  press(bit, on) { pads = on ? pads | bit : pads & ~bit; keysChanged(); },
  go(place) { go(place); },
  unpin() { pin(null); },
  mute() { speaker.wake(); return (speaker.muted = !speaker.muted); },
}, chip.lambdaUm);

function keysChanged() {
  const bits = pads | keyboard;
  speaker.wake();
  if (demo.on) {
    if (!bits) return;
    demo.end();
    ui.invite(touch() ? "You are playing now." : "You are playing now. Arrows move and turn, space drops.");
    if (touch() && innerWidth < innerHeight && camera.z < 1.3 * camera.fit) camera.flyTo(camera.viewOf(places.screen, 0.02));     // large enough to play
  }
  idle = 0;
  machine.setKeys(bits);
}
/** The recorded player goes on when nobody has touched anything for a while, the whole
 *  chip is in view and time runs at its own pace. */
function watchIdle(dt) {
  const away = !demo.on && !(pads | keyboard) && !machine.paused && ownRate === null && camera.z < 1.3 * camera.fit;
  idle = away ? idle + dt : 0;
  if (idle < IDLE) return;
  demo.begin(DEMO_START * CLOCK);
  ui.invite(`Nobody pressed a key for ${IDLE} seconds, so the recorded player goes on. ${INVITE()}`);
}
const touch = () => document.body.classList.contains("touch");
const INVITE = () => (touch() ? "Press a button to take over." : "Press any key to take over.");

/** The view at the start: the whole chip, or on an upright phone the part with the screen. */
function home() { return camera.viewOf(places.whole, 0.015); }
/** The view of a place: a small thing with its surroundings, a large one as large as possible. */
function viewOf(place) {
  const rect = places.resolve(place), share = Math.min(1, 2 * Math.max((rect[2] - rect[0]) / chip.die.w, (rect[3] - rect[1]) / chip.die.h));
  return camera.viewOf(rect, MARGIN + (MARGIN_LARGE - MARGIN) * share);
}
function go(place) { used(); return camera.flyTo(viewOf(place)); }
/** Double click: fly to the thing under the pointer; if it fills the window already, or
 *  is a wire, which has no one place, just come closer there. */
function dive(x, y) {
  used();
  const { place } = inspector.at(x, y, 5) ?? {}, view = place && viewOf(place);
  pin(null);
  if (view && view.z > DOUBLE_ZOOM / 2 * camera.z) camera.flyTo(view); else camera.zoomBy(DOUBLE_ZOOM, x, y);
}
/** Escape: close what is open, else go back up to the next larger place on the path. */
function back() {
  if (ui.open) return ui.closePanel();
  if (pinned) return pin(null);
  used();
  camera.flyTo(inspector.path().map(([, place]) => viewOf(place)).reverse().find((v) => v.z < camera.z / STEP_UP) ?? home());
}
/** The viewer has moved the camera. */
function used() { idle = 0; ui.showCaption(null); }

/** Lights up a thing on the chip. Returns the number of its shapes. */
function light(thing) {
  const shapes = thing?.shapes() ?? [];
  renderer.setHighlight(shapes);
  labels.outline = thing?.outline ?? [];
  return shapes.length;
}
function pin(thing, x, y) {
  pinned = thing;
  hovered = null;
  dimmed = light(thing) > 0;
  ui.showCard(thing && { ...thing, actions: thing.actions.map(([label, place]) => [label, () => go(place)]) }, x, y, true);
}
function hover(x, y) {
  if (pinned || camera.moving) return;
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
    const run = { p: () => ui.actions.pause(), ".": () => ui.actions.step(), 0: () => ui.actions.whole(), Home: () => ui.actions.whole(), m: () => ui.sound.click(), Escape: back }[event.key];
    if (run) run();
  },
  double: dive,
  tap(x, y, touch) { pin(inspector.at(x, y, touch ? 14 : 5), x, y); },
  hover(x, y) { pointer = [x, y]; idle = 0; },
  leave() { pointer = null; if (hovered) { hovered = null; light(null); ui.showCard(null); } },
  touch() { document.body.classList.add("touch"); speaker.wake(); },
  used,
});
if (matchMedia("(pointer: coarse)").matches) document.body.classList.add("touch");
ui.invite(INVITE());

// -- the loop --------------------------------------------------------------------

let ratioStep = Math.max(0, RATIOS.findIndex((r) => r <= devicePixelRatio)), frames = 0, watched = 0;
function layout() {
  const upright = innerWidth < innerHeight;
  camera.resize(innerWidth, innerHeight, upright ? { left: 0, right: 0, top: 96, bottom: 190 } : { left: 0, right: 0, top: 0, bottom: FOOT });
  renderer.resize(innerWidth, innerHeight, RATIOS[ratioStep]);
  labels.resize(innerWidth, innerHeight, Math.min(2, devicePixelRatio));
}
addEventListener("resize", layout);
layout();
Object.assign(camera, home());

let lamp = calm.matches ? 1 : 0;
function frame(dt) {
  frames++;
  camera.update(dt);
  const { z } = camera;
  machine.rate = ownRate ?? rateFor(z);
  machine.advance(dt);
  watchIdle(dt);
  lamp = Math.min(1, lamp + dt / LAMP);
  renderer.setValues(machine.bytes);
  renderer.draw(camera, { hot: hovered || pinned ? 1 : 0, dim: dimmed ? DIM : 0, brightness: lamp * lamp * (3 - 2 * lamp) });
  if (frames % LOOK_ROUND === 0) labels.keepOut = ui.occupied();
  labels.draw(dt, lamp);
  if (pointer) hover(...pointer);
  document.body.classList.toggle("inside", z > camera.fit * 1.25);
  document.body.classList.toggle("close", z > 1.3 * camera.viewOf(places.screen, 0).z);      // too close to play
  ui.showWhere(inspector.path().map(([name, place]) => [name, () => go(place)]));
  ui.update({ z, minZ: camera.minZ, maxZ: camera.maxZ, scale: machine.scale, rate: machine.rate, auto: ownRate === null, paused: machine.paused, stopped: machine.engine.state.halted !== 0 });
  speaker.follow(machine.engine.state.tone, machine.paused ? 0 : machine.rate);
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

// For the tests, and for looking around in the console.
globalThis.glass = { data, machine, demo, camera, renderer, labels, inspector, places, words, ui, speaker, go, pin, frame, speed: ui.actions.speed, get ownRate() { return ownRate; } };
if (!new URLSearchParams(location.search).has("still")) requestAnimationFrame((now) => { last = now; loop(now); });
frame(0);
document.body.dataset.ready = "1";
setTimeout(async () => {
  machine.waves = await WaveEngine.start(await loadTransistors(), chip);
  machine.waves.setKeys(machine.keys);
  document.body.dataset.slow = "1";
}, LOAD_TRANSISTORS_AFTER);
