// Small scenes that let every sound be heard and measured without the city around: used by the listening room (web/sound_room.html),
// by tools/sound.mjs and by the tests.  A scene drives the real Engine with a made-up game object.
import { Engine } from './engine.js';
import { Fleet } from './sources.js';
import { sunPosition } from '../render/atmosphere.js';
import { clamp, smooth, DEG } from '../core/math.js';

const NAMES = ['road', 'sidewalk', 'plaza', 'setts', 'path', 'ballast', 'tram_paved', 'tram_grass', 'parking', 'concrete', 'bridge_deck', 'stairs', 'yard', 'grass', 'forest', 'scrub', 'garden', 'cemetery', 'dirt', 'sand', 'pitch', 'playground', 'court', 'rock', 'water', 'kerb', 'quay', 'bed'];
export const INDEX = { ground: Object.fromEntries(NAMES.map((n, i) => [n, i])), roofMats: ['tile_red', 'tile_brown', 'tile_grey', 'slate', 'metal_green', 'metal_grey', 'metal_red', 'bitumen', 'gravel', 'concrete', 'glass', 'grass'] };
const WEATHER = { clear: { cover: 0.12, wet: 0, snow: 0, wind: 0.25 }, rain: { cover: 1, wet: 1, snow: 0, wind: 0.7 }, snow: { cover: 0.9, wet: 0.2, snow: 1, wind: 0.3 } };      // what the sound reads of render/sky.js
const G = INDEX.ground, PLACES = { square: [1700, 105, -900], park: [3900, 112, -2300], hills: [-4500, 300, -1500], quay: [400, 103, -300], cathedral: [900, 105, -500], nowhere: [-8000, 400, -4000] };

// A street with walls on both sides, so that there is an echo.  walls: distance in metres; roof: height or 0.
const canyon = (walls, roof = 0) => ({ world: { ray: (o, d, far, out) => { const side = Math.abs(d[0]) > 0.05 ? walls / Math.abs(d[0]) : 1e9, up = roof && d[1] > 0.5 ? roof / d[1] : 1e9, t = Math.min(side, up); if (t > far) return false; out.t = t; return true; }, down: (x, z, y, out) => { out.y = y - 1.7; out.surf = 0; return true; } } });

export function stage({ place = 'nowhere', day = 172, hour = 15.5, weather = 'clear', air = {}, mode = 'play', walls = 9, roof = 0, speed = 0, still = false } = {}) {
  const el = sunPosition(day, hour).elevation / DEG;
  return { mode, weather, air: { ...WEATHER[weather], ...air }, clock: { day, hour, speed }, night: smooth(0.5, -5, el), season: [smooth(88, 122, day) * (1 - smooth(300, 332, day)), 0, 0], solid: walls ? canyon(walls, roof) : null, still,
    cam: { pos: [...PLACES[place]], right: [1, 0, 0], forward: [0, 0, -1] }, player: mode === 'play' ? { pos: [0, 0, 0], vel: [0, 0, 0], heading: 0, facing: 0, up: [0, 1, 0], lean: 0, crouch: 0, state: 'ride', stride: { phase: 0, strength: 0 }, spin: 0, flip: 0, surf: 0, grind: null } : null };
}
const roll = (p, v, more = {}) => { p.vel = [0, 0, -v]; p.state = 'ride'; p.grind = null; p.spin = 0; Object.assign(p, more); };
// A jump from t0 lasting T seconds, landing on `surf`.  impact: speed into the ground; a full jump comes down with about 8 m/s.
const hop = (p, t, t0, T, once, say, { power = 0.7, impact = 8, clean = 1, surf = 0, turn = 0, speed = 9 } = {}) => {
  once(t0, () => say('jump', { power })); if (t >= t0 && t < t0 + T) { p.state = 'air'; p.spin = turn * (t - t0) / T; p.airTime = t - t0; } once(t0 + T, () => say('land', { speed, impact, height: impact * impact / 38, clean, surf }));
};
const only = { music: 0, city: 0 };                                // volumes for scenes about one thing

export const SCENES = {
  strides: { about: 'pushing off from standing to full speed on asphalt', seconds: 9, volume: only, frame: (g, t) => roll(g.player, 0.5 + 9.5 * (1 - Math.exp(-t / 2.5)), { stride: { phase: t * 1.1 % 1, strength: clamp(1.5 - t / 7, 0, 1) } }) },
  grounds: { about: 'nine metres a second over road, pavement, slabs, setts, path, grass, concrete, wood, stairs, tiles, metal roof', seconds: 27.5, volume: only,
    frame: (g, t) => roll(g.player, 9, { surf: [G.road, G.sidewalk, G.plaza, G.setts, G.path, G.grass, G.concrete, 1024, G.stairs, 512, 517][Math.min(10, Math.floor(t / 2.5))] }) },
  faster: { about: 'slabs from 1 to 23 metres a second', seconds: 14, volume: only, frame: (g, t) => roll(g.player, 1 + 22 * (t / 14) ** 1.3, { surf: G.plaza }) },
  jumps: { about: 'on asphalt a hop, a full jump, falls of five and ten metres; then full jumps onto wood, metal, grass, path; one that goes wrong', seconds: 20, volume: only, frame: (g, t, say, once) => {
    const list = [[3, 0], [8, 0], [14, 0], [19.5, 0], [8, 1024], [8, 517], [8, G.grass], [8, G.path], [8, 0]], k = Math.min(8, Math.floor(t / 2.2)); roll(g.player, 9, { surf: list[k][1] }); hop(g.player, t, 2.2 * k + 0.6, 0.35 + 0.05 * list[k][0], once, say, { impact: list[k][0], surf: list[k][1], clean: k === 8 ? 0.1 : 1, turn: k * 1.2 });
  } },
  slides: { about: 'a power slide to a stop, then braking', seconds: 9, volume: only, frame: (g, t) => { const u = t < 5 ? t : t - 5, v = Math.max(0, 11 - Math.max(0, u - 1) * (t < 5 ? 4 : 5)); roll(g.player, v, { slide: t < 5 && u > 1 ? Math.min(1, (u - 1) * 8) : 0, brake: t > 6 ? 1 : 0 }); } },
  grinds: { about: 'a steel rail, a stone ledge, a bench, a tram wire, the edge of a roof', seconds: 22.5, volume: only, frame: (g, t, say, once) => {
    const list = [['rail', 1024], ['ledge', G.quay], ['bench', 1024], ['wire', 1024], ['roof', 517]], k = Math.min(4, Math.floor(t / 4.5)), u = t - 4.5 * k, p = g.player, [kind, surf] = list[k], T = 4.5 * k; roll(p, 9 - 0.5 * u);
    if (u > 0.8 && u < 1.1 || u >= 3.2 && u < 3.5) p.state = 'air'; once(T + 0.8, () => say('jump', { power: 0.5 })); once(T + 1.1, () => say('grindStart', { kind, surf })); if (u >= 1.1 && u < 3.2) { p.state = 'grind'; p.grind = { kind: 'soul', along: [0, 0, -1] }; }
    once(T + 3.2, () => say('grindEnd', { along: 16 })); once(T + 3.5, () => say('land', { speed: 8, impact: 5, clean: 1, surf: 0 }));
  } },
  wall_fall: { about: 'up a wall, down, a fall', seconds: 8, volume: only, frame: (g, t, say, once) => { const p = g.player; roll(p, 10); if (t > 1 && t < 2.6) p.state = 'wall'; once(1, () => say('wallStart', { surf: 256 })); once(2.6, () => say('wallEnd', { along: 14 })); if (t >= 2.6 && t < 3.4) p.state = 'air'; if (t >= 3.4) { p.state = 'bail'; p.vel = [0, 0, -8 * clamp(1 - (t - 3.4) / 1.3, 0, 1)]; } once(3.4, () => say('bail', { speed: 9, why: 'slip' })); } },
  wet: { about: 'a wet road', seconds: 6, stage: { weather: 'rain' }, volume: { music: 0, city: 0 }, frame: (g, t) => roll(g.player, 10) },
  dive: { about: 'a long fall; after two seconds he spreads his cords and glides', seconds: 8, volume: only, frame: (g, t, say, once) => { const p = g.player; roll(p, t < 2 ? 6 + 14 * t : 14 + 20 * Math.exp(-(t - 2) * 2)); if (t < 7) { p.state = 'air'; p.glide = clamp((t - 2) * 4, 0, 1); } once(7, () => say('land', { speed: 9, impact: 13, clean: 1, surf: 0 })); } },

  square: { about: 'a big square in the afternoon', seconds: 40, stage: { mode: 'explore', place: 'square' } },
  dawn: { about: 'City Park in May before sunrise', seconds: 60, stage: { mode: 'explore', place: 'park', day: 130, hour: 4.4, walls: 0 } },
  night: { about: 'the hills on an August night', seconds: 40, stage: { mode: 'explore', place: 'hills', day: 215, hour: 22.5, walls: 0 } },
  rain: { about: 'heavy rain in a street in June, thunder', seconds: 50, stage: { mode: 'explore', place: 'square', weather: 'rain' }, frame: (g, t, say, once) => { once(8, () => say('lightning', { distance: 2500 })); } },
  arcade: { about: 'the same rain under a roof', seconds: 20, stage: { mode: 'explore', place: 'square', weather: 'rain', roof: 6, walls: 5 } },
  snow: { about: 'a winter night with snow', seconds: 30, stage: { mode: 'explore', place: 'square', weather: 'snow', day: 15, hour: 2.5 } },
  quay: { about: 'on the quay in the morning, a boat passes', seconds: 40, stage: { mode: 'explore', place: 'quay', hour: 6.5, walls: 0 }, frame: (g, t, say, once, make) => { const s = make('boat'); s.setPosition(300, 97, -300 + (t - 20) * 5); once(26, () => s.signal('horn')); } },
  gale: { about: 'a storm on the hills', seconds: 30, stage: { mode: 'explore', place: 'hills', air: { wind: 0.95 }, walls: 0 } },
  noon: { about: 'noon near the basilica: the clocks strike, the bells ring', seconds: 90, stage: { mode: 'explore', place: 'cathedral', hour: 11.9985, speed: 1 } },
  traffic: { about: 'a tram, a car, a bus, a trolleybus and a motorcycle pass; the tram again through a tight curve, brakes and opens the doors', seconds: 62, stage: { mode: 'explore', place: 'nowhere', walls: 12, hour: 3, day: 20 }, frame: (g, t, say, once, make) => {
    const [x, y, z] = g.cam.pos, line = (kind, t0, v, side = 9) => { if (t > t0 && t < t0 + 10) { const s = make(kind); s.setPosition(x + (t - t0 - 5) * v, y, z - side); s.setSpeed(v); } else if (t >= t0 + 10) make(kind, true); };
    line('tram', 0, 11); line('car', 10, 14); line('bus', 20, 9); line('trolley', 29, 9); line('moto', 37, 15);
    if (t > 44) { const s = make('tram2:tram'), R = 24, u = Math.min((t - 44) * 6 - 30, 55), a = clamp(u / R, 0, Math.PI / 2), rest = Math.max(0, u - R * Math.PI / 2); s.setPosition(x - 12 + Math.min(u, 0) + R * Math.sin(a), y, z - 14 + R * (1 - Math.cos(a)) + rest); once(45, () => s.signal('gong')); once(57, () => s.signal('brake')); once(58, () => s.signal('doors')); }
  } },
  enemy: { about: 'the whitewasher comes, wipes, warns, slaps, is hit three times, changes sides and dances away', seconds: 26, stage: { place: 'nowhere' }, volume: { music: 0, city: 1 }, frame: (g, t, say, once, make) => {
    const [x, y, z] = g.cam.pos, pos = [x - 16 + t * 1.3, y + 6, z - 10], does = (at, what) => once(at, () => say('enemyMove', { pos, what })); once(0.5, () => say('enemy', { pos, what: 'coming' })); if (t > 1.5 && t < 24) make('brush').setPosition(...pos); once(24, () => make('brush', true));
    does(4, 'wipe'); once(4.4, () => say('erase', { pos, radius: 8 })); does(6, 'notice'); does(7.5, 'warn'); does(8.5, 'sweep'); does(10.5, 'angry'); does(12, 'slap'); does(14, 'flood'); for (const k of [15.5, 16.5, 17.5]) once(k, () => say('enemy', { pos, what: 'hit' }));
    does(18.2, 'stagger'); once(20, () => say('enemy', { pos, what: 'turned' })); does(21.8, 'delight'); once(24.2, () => say('enemy', { pos, what: 'gone' }));
  } },
  rewards: { about: 'a combo of ten moves, painting, a lost combo, tasks, the pot, a finished district, the menu', seconds: 56, stage: { place: 'cathedral' }, volume: { music: 0, city: 0.5 }, frame: (g, t, say, once) => {
    const pos = [g.cam.pos[0] + 4, g.cam.pos[1], g.cam.pos[2] - 8], task = (at, what) => once(at, () => say('mission', { id: 1, what })); for (let k = 0; k < 10; k++) once(1 + k * 0.8, () => { say('trick', { name: 'x', group: ['spin', 'grab', 'flip', 'grind', 'wall', 'manual'][k % 6], base: 100 }); say('combo', { points: 100 * k, mult: k + 1, count: k + 1, name: 'x' }); });
    once(9.6, () => { say('comboEnd', { points: 4000, count: 10, size: 0.8, clean: 1, pos }); say('paint', { pos, radius: 45 }); }); once(12, () => say('paint', { pos, radius: 9 })); once(13, () => say('paint', { pos, radius: 21 })); once(15, () => say('comboLost', { points: 100 })); task(17, 'offer'); task(19, 'start'); task(21, 'step'); task(23, 'done'); task(26, 'failed');
    once(28, () => say('pot', { what: 'full' })); once(30, () => { say('pot', { what: 'poured', pos, radius: 75 }); say('paint', { pos, radius: 75 }); }); once(33, () => say('district', { index: 1, what: 'enter' })); once(35, () => say('district', { index: 1, what: 'real' }));
    once(48, () => say('pickup', { pos, what: 'x' })); once(49, () => say('ui', { what: 'click' })); once(49.5, () => say('ui', { what: 'open' })); once(50, () => say('ui', { what: 'close' })); once(51, () => say('splash', { pos })); once(53, () => say('glass', { pos }));
  } },
  music: { about: 'the band alone: calm, rolling, a long combo, calm again', seconds: 120, stage: { place: 'nowhere' }, volume: { effects: 0, city: 0 }, frame: (g, t, say, once) => { roll(g.player, t < 20 ? 0 : 9); for (let k = 0; k < 14; k++) once(50 + 2 * k, () => say('combo', { points: 1, mult: k + 1, count: k + 1 })); } },
  walk: { about: 'on foot: pavement, then a path', seconds: 12, stage: { mode: 'explore', place: 'hills', hour: 14 }, frame: (g, t, say, once) => { g.explore = { flying: false, floor: 1 }; g.cam.pos[0] = -4500 + 1.5 * t; g.solid.world.down = (x, z, y, out) => { out.surf = t < 6 ? 1 : G.path; return true; }; } },
  play: { about: 'half a minute as in the game: everything together', seconds: 45, stage: { place: 'square' }, frame: (g, t, say, once, make) => {
    const p = g.player, k = Math.floor(t / 5), u = t % 5, surf = [G.road, G.plaza, G.setts, G.sidewalk, G.road, G.plaza, G.road, G.setts, G.road][k] ?? 0, pos = [g.cam.pos[0], g.cam.pos[1] - 1, g.cam.pos[2] - 6]; roll(p, 9.5 + 2.5 * Math.sin(t * 0.4), { surf, stride: { phase: t % 1, strength: u < 2 ? 0.8 : 0 } });
    if (k % 2) { hop(p, t, 5 * k + 2, 0.9, once, say, { impact: 7 + k, surf, turn: 6 }); once(5 * k + 2.6, () => { say('trick', { group: 'spin', base: 300 }); say('combo', { points: 300, mult: k, count: k + 1 }); }); once(5 * k + 3.2, () => { say('comboEnd', { points: 900, count: k + 1, size: 0.1 * k, clean: 1, pos }); say('paint', { pos, radius: 18 + 4 * k }); }); } else if (k) { if (u > 2 && u < 4) { p.state = 'grind'; p.grind = { kind: 'soul', along: [0, 0, -1] }; } once(5 * k + 2, () => say('grindStart', { kind: 'rail', surf: 1024 })); once(5 * k + 4, () => { say('grindEnd', { along: 12 }); say('combo', { points: 300, mult: k, count: k + 1 }); }); }
    const s = make('tram'); s.setPosition(g.cam.pos[0] - 90 + t * 8, 105, g.cam.pos[2] - 16);
  } },
};

// Prepares a scene on a context (live or offline).  Returns { engine, step(t, dt) }.  once(time, fn) calls fn a single time; times are its names.
export function perform(scene, ctx, bank, seed = 3) {
  const g = stage(scene.stage), fleet = new Fleet(), engine = new Engine(ctx, bank, fleet, INDEX, seed), sources = new Map(), done = new Set(); for (const [k, v] of Object.entries(scene.volume ?? {})) engine.m.setVolume(k, v); engine.m.open(true, 0.01);
  const make = (name, gone = false) => { let s = sources.get(name); if (gone) { s?.stop(); sources.delete(name); return null; } if (!s) { s = fleet.source(name.split(':').pop()); sources.set(name, s); } return s; };
  return { engine, g, step(t, dt) { g.clock.hour += dt * g.clock.speed / 3600; scene.frame?.(g, t, (n, d) => engine.message(n, d), (at, fn) => { if (t >= at && !done.has(at)) { done.add(at); fn(); } }, make); engine.update(g, dt); } };
}
