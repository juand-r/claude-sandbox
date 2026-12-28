// The interface without the game: a stand-in that keeps to the agreement in docs/ENGINE.md, in front of a still of the city.
//   node tools/serve.mjs 8080, then http://localhost:8080/src/ui/demo.html?scene=combo        the names of the scenes are the keys of SCENES
// The title and its styles are taken from index.html.  tests/ui_pages.mjs takes its pictures here; tools/release.mjs leaves this page out.
import { getFile } from '../core/net.js';
import { Gpu, FULLSCREEN_VS } from '../core/gl.js';
import { Input } from '../core/input.js';
import { Settings, ResolutionControl, qualityOf } from '../core/settings.js';
import { DEG, clamp, smooth } from '../core/math.js';
import { Paint } from '../game/paint.js';
import { sunPosition } from '../render/atmosphere.js';
import { Start } from './start.js';
import { note, trouble, watchFiles } from './trouble.js';
import { Ui } from './ui.js';

const STILLS = { play: 'street', explore: 'walk', title: 'title' }, still = (name) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error(`${name}.jpg is missing`)); i.src = `./src/ui/demo/${name}.jpg`; });
const DISTRICTS = [['I', 'Budavár', '#b5523b'], ['II', 'II. kerület', '#7fa650'], ['III', 'Óbuda-Békásmegyer', '#d08a4e'], ['V', 'Belváros-Lipótváros', '#3d6f9e'], ['VI', 'Terézváros', '#d9a441'], ['VII', 'Erzsébetváros', '#8a5a9c'], ['VIII', 'Józsefváros', '#c2476a'], ['IX', 'Ferencváros', '#3f8f5f'], ['X', 'Kőbánya', '#a8784f'], ['XI', 'Újbuda', '#3aa0a0'], ['XII', 'Hegyvidék', '#4f7f4a'], ['XIII', 'XIII. kerület', '#6fa8dc'], ['XIV', 'Zugló', '#e0c05a']];
const DONE = [3, 1, 0, 3, 2, 3, 0, 1, 0, 0, 0, 3, 0], START = [1090, 105, -420];
const SPLATS = [[1090, -420, 130], [1010, -560, 120], [960, -330, 110], [1180, -330, 90], [1240, -470, 60]];          // the painted places: x, z, radius
const STILL_FS = `
uniform sampler2D tStill; uniform vec4 uHalf; uniform vec2 uTurn;  // half of the window and of the still in it, pixels; cosine and sine of the tilt
uniform float uGain;
in vec2 vUv; out vec4 oColor;
void main() { vec2 p = (vUv * 2.0 - 1.0) * uHalf.xy; p = vec2(p.x * uTurn.x - p.y * uTurn.y, p.x * uTurn.y + p.y * uTurn.x) / uHalf.zw; oColor = vec4(texture(tStill, vec2(p.x, -p.y) * 0.5 + 0.5).rgb * uGain, 1.0); }`;
const TASKS = [['vii2', 'Ruin bars by day', [1640, 105, -120]], ['vi1', 'A show in three acts', [1260, 105, -640]], ['iii3', 'The house as long as a village', [240, 105, -6300]], ['v3', 'Váci utca', [1100, 105, 720]], ['xiii1', 'The island of hares', [560, 105, -3000]], ['xiv1', 'The bent roof', [3040, 107, -1590]]];

class Stage {
  constructor(stills) {
    const g = this, gpu = this.gpu = new Gpu(document.getElementById('view')); gpu.ms = 4.2; this.handlers = {};
    this.stills = Object.fromEntries(Object.entries(stills).map(([k, i]) => { const t = gpu.texture({ format: gpu.gl.RGBA8, w: i.width, h: i.height }); gpu.gl.texSubImage2D(gpu.gl.TEXTURE_2D, 0, 0, 0, gpu.gl.RGBA, gpu.gl.UNSIGNED_BYTE, i); return [k, t]; })); this.show = gpu.program('still', FULLSCREEN_VS, STILL_FS);
    Object.assign(this, { tool: false, mode: 'title', paused: false, rest: 0, time: 0, isReady: true, guess: 'medium', weather: 'fair', night: 0, clock: { day: 264, hour: 16.2, speed: 0 }, features: [], whole: true, player: null });
    this.cam = { pos: [START[0] - 4, START[1] + 3, START[2] + 3], yaw: 1, pitch: -0.08, roll: 0, fov: 62 * DEG };
    this.renderer = { tier: 'medium', q: qualityOf('medium'), control: new ResolutionControl('medium'), w: 1536, h: 864, W: 1920, H: 1080, look: { gain: 1 }, setTier() {}, lent: false, given: 5e7, lend(W, H) { this.lent = true; gpu.canvas.width = W; gpu.canvas.height = H; }, takeBack() { this.lent = false; } };
    const kept = {}; this.save = { trouble: null, get: (k) => kept[k], set: (k, v) => { kept[k] = v; }, clear: () => { for (const k in kept) delete kept[k]; this.emit('save', { what: 'cleared' }); } };
    this.settings = new Settings(this); this.input = new Input(this);
    this.city = { index: { regions: [{ rx: 0, rn: 0 }, { rx: 1, rn: 0 }, { rx: 0, rn: 1 }] }, regions: new Map(), distance: () => 0, retry() {} };
    this.body = { pos: [...START], heading: 1, speed: 6, state: 'roll', airTime: 0 };
    this.skate = { waiting: false, simple: true, place(x, z, yaw) { g.body.pos = [x, 105, z]; g.body.heading = yaw; }, hold() {} }; this.chase = { enabled: true };
    this.explore = { flying: false, toggle() { this.flying = !this.flying; }, place(x, z, yaw) { g.cam.pos = [x, 106.7, z]; g.cam.yaw = yaw; }, push() {} }; this.solid = { heightAt: () => 105 };
    this.districts = { here: 3, show: null, list: DISTRICTS.map(([roman, name, color], i) => ({ roman, name, color, tasks: ['a', 'b', 'c'], done: DONE[i], real: DONE[i] === 3 })), get count() { return this.list.filter((d) => d.real).length; }, at: () => 3 };
    this.score = { points: 48250, best: 12840, pot: 0.35, wide: 0, combo: null };
    const tasks = TASKS.map(([id, title, start], i) => ({ id, title, start: [...start, 0], yaw: 0, result: i === 1 ? { grade: 2 } : null }));
    this.missions = { all: tasks, list: tasks, count: 16, active: null, last: null, next: { ...tasks[0], away: 640 }, cancel() { this.active = null; }, travel() {}, get offers() { return tasks.map((t) => Object.assign(t, { away: Math.hypot(t.start[0] - g.body.pos[0], t.start[2] - g.body.pos[2]) })).filter((t) => t.away < 700).sort((a, b) => a.away - b.away); } };
    const paint = this.paint = new Paint(this); paint.init(this); Object.defineProperty(paint, 'share', { value: 0.21 }); paint.outside = 1; paint.map.center(START[0], START[2]); for (const [x, z, r] of SPLATS) paint.map.splat(x, z, r, START[1]); paint.map.settle(); paint.hold(true); paint.upload(1);
    this.enemy = { active: false, pos: [1230, 105, -330] }; this.audio = { state: 'on', volume: { master: 0.8, effects: 1, city: 0.7, music: 0.6 }, setVolume(k, v) { this.volume[k] = v; } };
  }
  on(name, fn) { (this.handlers[name] ??= []).push(fn); }
  emit(name, data = {}) { for (const fn of this.handlers[name] ?? []) fn(data); }
  setMode(mode) { if (mode === this.mode) return; this.mode = mode; this.player = mode === 'play' ? this.body : null; this.emit('mode', { mode }); }
  pause(on) { if (on === this.paused) return; this.paused = on; this.emit('pause', { on }); }
  redraw() {} stop() {} groundHeight() { return 105; } initLate() {}

  frame(dt) {
    const { cam, input } = this; input.update(dt); if (!this.paused) this.time += dt; this.dt = dt; this.night = smooth(0.5, -5, sunPosition(this.clock.day, this.clock.hour).elevation / DEG);
    if (this.mode === 'explore' && !this.paused) { cam.yaw += input.look[0]; cam.pitch = clamp(cam.pitch + input.look[1], -1.4, 1.4); }
    this.ui.update(this, dt);
    if (this.player && !this.paused) { const p = this.player, [x, y] = input.move; p.heading += x * 1.6 * dt; p.speed = y > 0 ? 6 : Math.max(0, p.speed - 3 * dt); p.pos[0] += Math.sin(p.heading) * p.speed * dt * (y > 0); p.pos[2] -= Math.cos(p.heading) * p.speed * dt * (y > 0); cam.yaw = p.heading; cam.pitch = -0.08; cam.pos = [p.pos[0] - Math.sin(cam.yaw) * 4.5, p.pos[1] + 2.4, p.pos[2] + Math.cos(cam.yaw) * 4.5]; }
    const { yaw, pitch, roll } = cam, cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch), u = [-sy * sp, cp, cy * sp], c = Math.cos(roll), s = Math.sin(roll), r = [cy, 0, sy];
    cam.forward = [sy * cp, sp, -cy * cp]; cam.right = r.map((v, i) => v * c + u[i] * s); cam.up = u.map((v, i) => v * c - r[i] * s); this.ui.prepare(); if (!this.renderer.lent) this.draw();
  }
  draw() {                                                         // the still fills the window; field of view, tilt and light are only hinted at
    const { gpu, cam } = this, { gl, canvas: k } = gpu, w = Math.round(k.clientWidth * Math.min(devicePixelRatio, 2)), h = Math.round(k.clientHeight * Math.min(devicePixelRatio, 2)); if (k.width !== w || k.height !== h) { k.width = w; k.height = h; }
    const i = this.stills[STILLS[this.mode]], z = Math.max(w / i.w, h / i.h) * Math.tan(31 * DEG) / Math.tan(Math.min(cam.fov, 62 * DEG) / 2), u = gpu.use(this.show); gpu.bindTarget(null, w, h); gpu.bind(0, i); gl.uniform1i(u.tStill, 0);
    gl.uniform4f(u.uHalf, w / 2, h / 2, i.w * z / 2, i.h * z / 2); gl.uniform2f(u.uTurn, Math.cos(cam.roll), Math.sin(cam.roll)); gl.uniform1f(u.uGain, this.renderer.look.gain); gpu.fullscreen();
    this.numbers ??= gpu.texture({ format: gl.R32UI, w: 1, h: 1, filter: gl.NEAREST }); gpu.bind(0, this.numbers); gpu.bind(1, this.numbers);            // the city leaves textures of whole numbers behind, too: whoever draws next has to bind his own
  }
  run() { let last = performance.now(); const tick = (t) => { this.frame(clamp((t - last) / 1000, 0.001, 0.05)); last = t; requestAnimationFrame(tick); }; requestAnimationFrame(tick); }
}

// ---- scenes ----
// Each puts the interface into one state.  They are independent of each other: a fresh page for each.
const LONG = 'Nuvolari takes the big round, in 2 minutes 36 as he did then. You take the small one. Who is back first?', FACT = 'The seven stone towers stand for the seven chieftains who led the Hungarians here. The bastion never saw a battle: it was built from 1899 for the view.';
const active = (more) => ({ id: 'x1', title: 'Against Nuvolari', place: 'Népliget', steps: 5, step: 1, text: LONG, hint: '', target: [1210, 105, -500], count: 0, total: 0, left: null, kind: 'race', ...more });
const skate = (g, ui) => { ui.begin('play'); }, walk = (g, ui) => { ui.begin('explore'); }, touch = (g) => { g.input.device = 'touch'; };
const stay = (ui) => { for (const p of [ui.hud.plate, ui.hud.said]) { const update = p.update.bind(p); p.update = (dt) => { if (!(p.left > 1)) update(dt); }; } };               // signs and lines that do not go away
const until = (fn) => new Promise((ok) => { const t = setInterval(() => { if (fn()) { clearInterval(t); ok(); } }, 30); });
const page = (name, start = skate) => async (g, ui) => { start(g, ui); await until(() => !ui.travels.busy); ui.open(name); };
export const SCENES = {
  'title-wait': (g, ui, start) => { start.go = null; start.share = 0; start.bytes = 4.2e6; start.progress(0.46, 'landmarks'); }, title: () => {}, 'title-punched': (g, ui, start) => { start.go = null; start.share = 0; start.bytes = 7.9e6; start.choose('play'); start.progress(0.72, 'view'); },
  skate, task: (g, ui) => { stay(ui); skate(g, ui); g.missions.active = active({ left: 8.4, hint: 'Hold the sprint key on the long straights.' }); g.score.pot = 0.8; ui.hud.plate.show('V., VI. ker.', 'Bajcsy-Zsilinszky út'); },
  combo: (g, ui) => { skate(g, ui); g.missions.active = active({ title: 'Seven towers', text: 'Ten blots of paint fell into Váci utca. Bring eight to Vörösmarty tér.', count: 5, total: 8, target: [900, 105, -300] }); g.score.combo = { points: 3480, mult: 6, moves: ['Jump', 'Misty flip', 'Backside royale', 'Drop 4 m', 'Lazy boy', 'Topside soul'], left: 1.5 }; g.score.pot = 1; ui.say(FACT, 60); },
  won: (g, ui) => { stay(ui); skate(g, ui); g.score.pot = 1; g.score.wide = 6.2; g.emit('comboEnd', { points: 12840 }); g.missions.last = { time: 142, grade: 3, best: true, first: false, fact: FACT }; g.emit('mission', { what: 'done' }); }, lost: (g) => { skate(g, g.ui); g.emit('comboLost', { points: 3480 }); },
  real: (g, ui) => { stay(ui); skate(g, ui); const d = g.districts.list[4]; d.done = 3; d.real = true; g.districts.show = { i: 4 }; g.emit('district', { index: 4, what: 'real' }); },
  district: (g, ui) => { stay(ui); skate(g, ui); g.emit('district', { index: 3, what: 'enter' }); }, hidden: (g, ui) => { walk(g, ui); ui.hide(true); }, rate: (g, ui) => { skate(g, ui); g.settings.set('rate', true); g.score.points = 9999999; },
  walk, fly: (g, ui) => { walk(g, ui); g.explore.flying = true; g.clock.hour = 21.4; g.clock.day = 356; }, june: (g, ui) => { walk(g, ui); g.clock.day = 172; g.clock.hour = 20.7; }, bar: page('bar', walk), places: page('places', walk), photo: page('photo', walk), print: async (g, ui) => { await page('photo', walk)(g, ui); ui.photo.take(); await until(() => !ui.photo.print.hidden); },
  map: page('map'), 'map-walk': page('map', walk), search: async (g, ui) => { await page('map')(g, ui); await until(() => ui.map.town.ready); ui.map.field.value = 'andrassy'; ui.map.search(); }, found: async (g, ui) => { await page('map')(g, ui); await until(() => ui.map.town.ready); ui.map.field.value = 'bajcsy'; ui.map.search(); ui.map.pickFound(ui.map.found[0]); },
  pause: page('pause'), 'pause-walk': page('pause', walk), settings: page('settings'), about: async (g, ui) => { await page('settings')(g, ui); const line = document.querySelector('.about'); line.open = true; line.scrollIntoView({ block: 'end' }); }, keys: page('keys'), credits: page('credits'), again: page('again'),
  webgl: () => trouble('webgl', 'WebGL2 is missing'), file: () => trouble('file', './data/city/r_1_3.bin did not arrive: 503'), lost2: (g, ui) => { skate(g, ui); trouble('back'); }, twice: () => trouble('twice'), fault: (g, ui) => { skate(g, ui); trouble('fault', 'x is undefined'); },
  'title-back': (g, ui, start) => { start.go = null; start.share = 0; start.bytes = 4.2e6; start.comeBack('The browser had taken the picture away.'); start.progress(0.46, 'landmarks'); },
  slips: (g, ui) => { skate(g, ui); note('The connection is not good. Asking again for city/r_1_3.bin, 2 tries left.', { key: 'files', time: 0 }); note('A piece of the city did not arrive.', { key: 'region', time: 0, label: 'Ask again', act() {} }); }, cover: (g, ui) => { walk(g, ui); g.city.regions.clear(); ui.travel({ x: 3110, z: -2180, y: 131, look: [37, -8], name: 'Vajdahunyad vára', fly: true }); },
  touch: (g, ui) => { touch(g); skate(g, ui); g.missions.active = active({ text: 'Jump at the railing beside the tram and hold Trick. Slide 12 metres.', left: 42 }); }, 'touch-all': (g, ui) => { touch(g); g.settings.set('tricks', 'advanced'); skate(g, ui); g.score.combo = { points: 3480, mult: 6, moves: ['Jump', 'Misty flip', 'Backside royale'], left: 1.5 }; }, 'touch-walk': (g, ui) => { touch(g); walk(g, ui); }, 'touch-fly': (g, ui) => { touch(g); walk(g, ui); g.explore.flying = true; }, 'touch-bar': (g, ui) => { touch(g); return page('bar', walk)(g, ui); }, 'touch-photo': (g, ui) => { touch(g); return page('photo', walk)(g, ui); },
  pad: (g, ui) => { g.input.device = 'pad'; skate(g, ui); },
};

// ---- start ----
const doc = new DOMParser().parseFromString(await getFile('./index.html', (r) => r.text()), 'text/html');
document.head.append(document.importNode(doc.querySelector('style'), true)); document.getElementById('ui').replaceWith(document.importNode(doc.getElementById('ui'), true));
const sheet = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: './src/ui/ui.css' }); await new Promise((ok, no) => { sheet.onload = ok; sheet.onerror = () => no(new Error('ui.css is missing')); document.head.append(sheet); });
const names = [...new Set(Object.values(STILLS))], stills = Object.fromEntries(await Promise.all(names.map(async (n) => [n, await still(n)])));
const start = new Start(document.getElementById('title')); watchFiles();
const g = new Stage(stills), ui = g.ui = new Ui(g); g.features.push(ui); await ui.init(g); g.settings.apply(); for (const r of g.city.index.regions) g.city.regions.set(r.rx + ',' + r.rn, { state: 'ready' });
ui.start(start, 0.55); g.run(); await document.fonts.ready;
window.demo = { g, ui, scene: (name) => SCENES[name](g, ui, start), scenes: Object.keys(SCENES) };
const wanted = new URLSearchParams(location.search).get('scene'); if (wanted) setTimeout(() => window.demo.scene(wanted), 100);
