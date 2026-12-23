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
// A jump from t0 lasting T seconds, landing on `surf`.
const hop = (p, t, t0, T, once, say, { power = 0.7, impact = 5, clean = 1, surf = 0, turn = 0, speed = 6 } = {}) => {
  once(t0, () => say('jump', { power })); if (t >= t0 && t < t0 + T) { p.state = 'air'; p.spin = turn * (t - t0) / T; p.airTime = t - t0; } once(t0 + T, () => say('land', { speed, impact, height: impact * impact / 19.6, clean, surf }));
};
const only = { music: 0, city: 0 };                                // volumes for scenes about one thing

export const SCENES = {
  strides: { about: 'pushing off from standing to full speed on asphalt', seconds: 9, volume: only, frame: (g, t) => roll(g.player, 0.5 + 9 * (1 - Math.exp(-t / 3.5)), { stride: { phase: t * 0.95 % 1, strength: clamp(1.4 - t / 9, 0, 1) } }) },
  grounds: { about: 'the same speed over road, pavement, slabs, setts, path, grass, concrete, wood, stairs, tiles, metal roof', seconds: 27.5, volume: only,
    frame: (g, t) => roll(g.player, 6, { surf: [G.road, G.sidewalk, G.plaza, G.setts, G.path, G.grass, G.concrete, 1024, G.stairs, 512, 517][Math.min(10, Math.floor(t / 2.5))] }) },
  faster: { about: 'slabs from 1 to 12 metres a second', seconds: 10, volume: only, frame: (g, t) => roll(g.player, 1 + 1.1 * t, { surf: G.plaza }) },
  jumps: { about: 'jumps with harder and harder landings on asphalt, then wood, metal, grass, path, and one that goes wrong', seconds: 16, volume: only, frame: (g, t, say, once) => {
    const list = [[2, 0], [5, 0], [9, 0], [14, 0], [5, 1024], [5, 517], [5, G.grass], [5, G.path]], k = Math.min(7, Math.floor(t / 2)); roll(g.player, 6, { surf: list[k][1] }); hop(g.player, t, 2 * k + 0.7, 0.35 + 0.04 * list[k][0], once, say, { impact: list[k][0], surf: list[k][1], clean: k === 2 ? 0.1 : 1, turn: k * 1.6 });
  } },
  slides: { about: 'a power slide to a stop, then braking', seconds: 9, volume: only, frame: (g, t) => { const u = t < 5 ? t : t - 5, v = Math.max(0, 9 - Math.max(0, u - 1) * (t < 5 ? 3 : 4)); roll(g.player, v, { facing: t < 5 && u > 1 ? Math.min(1.5, (u - 1) * 8) : 0 }); g.input = { brake: { down: t > 6 } }; } },
  grinds: { about: 'a steel rail, a stone ledge, a bench, a tram wire', seconds: 18, volume: only, frame: (g, t, say, once) => {
    const list = [['rail', 1024], ['ledge', G.quay], ['bench', 1024], ['wire', 1024]], k = Math.min(3, Math.floor(t / 4.5)), u = t - 4.5 * k, p = g.player, [kind, surf] = list[k]; roll(p, 7 - 0.4 * u);
    if (u > 0.8 && u < 1.1 || u >= 3.2 && u < 3.5) p.state = 'air'; if (u >= 1.1 && u < 3.2) { p.state = 'grind'; p.grind = { kind, along: [0, 0, -1], surf }; }
    const T = 4.5 * k; once(T + 0.8, () => say('jump', { power: 0.5 })); once(T + 1.1, () => say('grindStart', { kind, surf })); once(T + 3.2, () => say('grindEnd', { along: 13 })); once(T + 3.5, () => say('land', { speed: 6, impact: 3, clean: 1, surf: 0 }));
  } },
  wall_fall: { about: 'up a wall, down, a fall', seconds: 8, volume: only, frame: (g, t, say, once) => { const p = g.player; roll(p, 8); if (t > 1 && t < 2.6) { p.state = 'wall'; p.surf = 256; } once(1, () => say('wallStart', { surf: 256 })); if (t >= 2.6 && t < 3.4) p.state = 'air'; if (t >= 3.4) { p.state = 'bail'; p.vel = [0, 0, -8 * clamp(1 - (t - 3.4) / 1.3, 0, 1)]; } once(3.4, () => say('bail', { speed: 8, why: 'slip' })); } },
  wet: { about: 'a wet road', seconds: 6, stage: { weather: 'rain' }, volume: { music: 0, city: 0 }, frame: (g, t) => roll(g.player, 7) },
  dive: { about: 'a long fall at rising speed', seconds: 6, volume: only, frame: (g, t) => { roll(g.player, 4 + 5 * t); g.player.state = 'air'; } },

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
  enemy: { about: 'the whitewasher comes, is hit three times and changes sides', seconds: 20, stage: { place: 'nowhere' }, volume: { music: 0, city: 1 }, frame: (g, t, say, once, make) => { const [x, y, z] = g.cam.pos, pos = [x - 14 + t * 1.6, y + 6, z - 9]; once(0.5, () => say('enemy', { pos, what: 'coming' })); if (t > 1.5 && t < 17) make('brush').setPosition(...pos); once(17, () => make('brush', true)); for (const k of [6, 9, 12]) once(k, () => say('enemy', { pos, what: 'hit' })); once(4, () => say('erase', { pos, radius: 8 })); once(12.4, () => say('enemy', { pos, what: 'turned' })); once(17.01, () => say('enemy', { pos, what: 'gone' })); } },
  rewards: { about: 'a combo of ten moves, painting, a lost combo, tasks, a finished district, the menu', seconds: 42, stage: { place: 'nowhere' }, volume: { music: 0, city: 0 }, frame: (g, t, say, once) => {
    const pos = [g.cam.pos[0] + 4, g.cam.pos[1], g.cam.pos[2] - 8]; for (let k = 0; k < 10; k++) once(1 + k * 0.8, () => { say('trick', { name: 'x', group: ['spin', 'grab', 'flip', 'grind'][k % 4], base: 100 + 60 * k }); say('combo', { points: 100 * k, mult: k + 1, count: k + 1, name: 'x' }); });
    once(9.6, () => { say('comboEnd', { points: 4000, count: 10, size: 0.8, clean: 1, pos }); say('paint', { pos, radius: 40 }); }); once(13, () => say('paint', { pos, radius: 9 })); once(14, () => say('comboLost', { points: 100 })); once(16, () => say('mission', { id: 1, what: 'offer' })); once(18, () => say('mission', { id: 1, what: 'start' })); once(20, () => say('mission', { id: 1, what: 'step' }));
    once(22, () => say('mission', { id: 1, what: 'done' })); once(25, () => say('mission', { id: 1, what: 'failed' })); once(27, () => say('district', { index: 1, what: 'enter' })); once(29, () => say('district', { index: 1, what: 'real' })); once(35, () => say('pickup', { pos, what: 'x' })); once(36, () => say('ui', { what: 'click' })); once(36.5, () => say('ui', { what: 'open' })); once(37, () => say('ui', { what: 'close' })); once(38, () => say('splash', { pos })); once(40, () => say('glass', { pos }));
  } },
  music: { about: 'the band alone: calm, rolling, a long combo, calm again', seconds: 120, stage: { place: 'nowhere' }, volume: { effects: 0, city: 0 }, frame: (g, t, say, once) => { roll(g.player, t < 20 ? 0 : 6); for (let k = 0; k < 14; k++) once(50 + 2 * k, () => say('combo', { points: 1, mult: k + 1, count: k + 1 })); } },
  walk: { about: 'on foot: pavement, then a path', seconds: 12, stage: { mode: 'explore', place: 'hills', hour: 14 }, frame: (g, t, say, once) => { g.explore = { flying: false, floor: 1 }; g.cam.pos[0] = -4500 + 1.5 * t; g.solid.world.down = (x, z, y, out) => { out.surf = t < 6 ? 1 : G.path; return true; }; } },
  play: { about: 'half a minute as in the game: everything together', seconds: 45, stage: { place: 'square' }, frame: (g, t, say, once, make) => {
    const p = g.player, k = Math.floor(t / 5), u = t % 5, surf = [G.road, G.plaza, G.setts, G.sidewalk, G.road, G.plaza, G.road, G.setts, G.road][k] ?? 0, pos = [g.cam.pos[0], g.cam.pos[1] - 1, g.cam.pos[2] - 6]; roll(p, 6 + 2 * Math.sin(t * 0.4), { surf, stride: { phase: t % 1, strength: u < 2 ? 0.8 : 0 } });
    if (k % 2) { hop(p, t, 5 * k + 2, 0.9, once, say, { impact: 5 + k, surf, turn: 6 }); once(5 * k + 2.6, () => { say('trick', { group: 'spin', base: 300 }); say('combo', { points: 300, mult: k, count: k + 1 }); }); once(5 * k + 3.2, () => { say('comboEnd', { points: 900, count: k + 1, size: 0.1 * k, clean: 1, pos }); say('paint', { pos, radius: 14 + 4 * k }); }); } else if (k) { if (u > 2 && u < 4) { p.state = 'grind'; p.grind = { kind: 'rail', surf: 1024 }; } once(5 * k + 2, () => say('grindStart', { kind: 'rail', surf: 1024 })); once(5 * k + 4, () => { say('grindEnd', { along: 12 }); say('combo', { points: 300, mult: k, count: k + 1 }); }); }
    const s = make('tram'); s.setPosition(g.cam.pos[0] - 90 + t * 8, 105, g.cam.pos[2] - 16);
  } },
};

// Prepares a scene on a context (live or offline).  Returns { engine, step(t, dt) }.  once(time, fn) calls fn a single time; times are its names.
export function perform(scene, ctx, bank, seed = 3) {
  const g = stage(scene.stage), fleet = new Fleet(), engine = new Engine(ctx, bank, fleet, INDEX, seed), sources = new Map(), done = new Set(); for (const [k, v] of Object.entries(scene.volume ?? {})) engine.m.setVolume(k, v); engine.m.open(true, 0.01);
  const make = (name, gone = false) => { let s = sources.get(name); if (gone) { s?.stop(); sources.delete(name); return null; } if (!s) { s = fleet.source(name.split(':').pop()); sources.set(name, s); } return s; };
  return { engine, g, step(t, dt) { g.clock.hour += dt * g.clock.speed / 3600; scene.frame?.(g, t, (n, d) => engine.message(n, d), (at, fn) => { if (t >= at && !done.has(at)) { done.add(at); fn(); } }, make); engine.update(g, dt); } };
}
