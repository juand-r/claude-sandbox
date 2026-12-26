// Stand-ins for the tests of the skating: small worlds made of a few triangles, the region files of the city, and a game object without a browser.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { parse } from '../web/src/core/container.js';
import { Input } from '../web/src/core/input.js';
import { Chunk } from '../web/src/world/collide.js';
import { Solid } from '../web/src/world/solid.js';

export const CLASSES = Object.fromEntries(['road', 'sidewalk', 'plaza', 'setts', 'path', 'ballast', 'tram_paved', 'tram_grass', 'parking', 'concrete', 'bridge_deck', 'stairs', 'yard', 'grass', 'forest', 'scrub', 'garden', 'cemetery', 'dirt', 'sand', 'pitch',
  'playground', 'court', 'rock', 'water', 'kerb', 'quay', 'bed'].map((k, i) => [k, i]));
export const WALL = 256, ROOF = 512 + 7;

// ---- meshes ----------------------------------------------------------------------------------------------------------
// Corners counter-clockwise seen from outside.
export class Mesh {
  constructor() { this.tri = []; this.surf = []; }
  quad(a, b, c, d, surf) { for (const p of [a, b, c, a, c, d]) this.tri.push(...p); this.surf.push(surf, surf); return this; }
  level(x0, z0, x1, z1, y, surf) { return this.slope(x0, z0, x1, z1, () => y, surf); }
  slope(x0, z0, x1, z1, f, surf) { return this.quad([x0, f(x0, z1), z1], [x1, f(x1, z1), z1], [x1, f(x1, z0), z0], [x0, f(x0, z0), z0], surf); }
  box(x0, z0, x1, z1, y0, y1, { side = WALL, top = ROOF } = {}) {
    this.quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], side).quad([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], side);
    this.quad([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], side).quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], side);
    return this.level(x0, z0, x1, z1, y1, top);
  }
  // A surface from a height function on a grid.
  field(x0, z0, x1, z1, step, f, surf) {
    for (let z = z0; z < z1 - 1e-9; z += step) for (let x = x0; x < x1 - 1e-9; x += step) this.quad([x, f(x, z + step), z + step], [x + step, f(x + step, z + step), z + step], [x + step, f(x + step, z), z], [x, f(x, z), z], surf);
    return this;
  }
  chunk(twoSided = false) { return new Chunk(Float32Array.from(this.tri), Uint16Array.from(this.surf), twoSided); }
}

// ---- the city --------------------------------------------------------------------------------------------------------
const HERE = path.dirname(new URL(import.meta.url).pathname);
const PLACES = [process.env.DATA_DIR, path.join(HERE, '../web/data'), '/home/user/claude-sandbox/explorations/budapest-skate/web/data', '/home/user/budapest-build/standin'].filter(Boolean);
export const cityDir = () => { const d = PLACES.map((p) => path.join(p, 'city')).find((p) => fs.existsSync(path.join(p, 'index.json'))); if (!d) throw new Error('No city data found in ' + PLACES); return d; };
export const cityIndex = () => JSON.parse(fs.readFileSync(path.join(cityDir(), 'index.json'), 'utf8'));

// The walls of the region file as rectangles, 8 bytes for each corner: x, z, height, house.  world/facade/layout.js makes the same rectangles with more to them.
function wallQuads(wl, tiles) {
  const n = wl.length / 9, U = new Uint16Array(wl.buffer, wl.byteOffset, wl.length), vb = new ArrayBuffer(n * 32), S = new Int16Array(vb), W = new Uint16Array(vb), ib = new Uint32Array(n * 6);
  for (let i = 0; i < n; i++) {
    for (let c = 0; c < 4; c++) { const o = (i * 4 + c) * 4, e = i * 9 + (c === 1 || c === 2 ? 2 : 0); S[o] = wl[e]; S[o + 1] = wl[e + 1]; W[o + 2] = U[i * 9 + (c > 1 ? 5 : 4)]; W[o + 3] = U[i * 9 + 6]; }
    ib.set([0, 1, 2, 0, 2, 3].map((k) => i * 4 + k), i * 6);
  }
  return { stride: 8, vb, ib, tiles: tiles.map((t) => [t[0] * 6, t[1] * 6]) };
}

const absolute = (ib, tiles, first, count, base) => { const out = new Uint32Array(ib.length); for (const t of tiles) for (let i = t[first], e = i + t[count]; i < e; i++) out[i] = ib[i] + t[base]; return out; };
export function region(rx, rn) {                                   // what world/city.js keeps in region.solid
  const raw = zlib.gunzipSync(fs.readFileSync(path.join(cityDir(), `r_${rx}_${rn}.bin`))), { meta, arrays: a } = parse(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length)), G = meta.ground, B = meta.buildings;
  return { state: 'ready', center: [(rx + 0.5) * 1024, -(rn + 0.5) * 1024], solid: {
    ground: G && { stride: 12, vb: a.gv.slice().buffer, ib: absolute(a.gi, G, 2, 3, 0), tiles: G.map((t) => [t[2], t[3]]) },
    walls: B && wallQuads(a.wl, B), roofs: B && { stride: 12, vb: a.rv.slice().buffer, ib: absolute(a.ri, B, 4, 5, 2), tiles: B.map((t) => [t[4], t[5]]) } } };
}

// ---- the landmarks ---------------------------------------------------------------------------------------------------
// Their solid shapes stand in own files beside the city.  -> [{name, x, z, reach, meta, chunk(), seen()}]; empty when there are none.
// seen() is the same for what is drawn from near by (level 0).
export async function landmarks() {
  const dir = PLACES.map((p) => path.join(p, 'landmarks')).find((p) => fs.existsSync(p) && fs.readdirSync(p).some((f) => f.endsWith('.json') && f !== 'index.json')); if (!dir) return [];
  globalThis.WebGL2RenderingContext ??= {};                        // world/models.js reads names of formats from it when it is loaded
  const { solidTriangles, yawQuat } = await import('../web/src/world/models.js');
  return fs.readdirSync(dir).filter((f) => f.endsWith('.json') && f !== 'index.json').map((f) => {
    const m = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')), { x, y, z, yaw } = m.place, reach = Math.hypot(Math.max(-m.min[0], m.max[0]), Math.max(-m.min[2], m.max[2])); let made;
    const make = (corners) => {
      const raw = zlib.gunzipSync(fs.readFileSync(path.join(dir, m.name + '.bin'))), { arrays: a } = parse(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length)), solid = corners(a); if (!solid.v) return null;
      const t = solidTriangles({ unit: m.unit, solid }, [x, y, z], yawQuat(yaw ?? 0)); return new Chunk(t, new Uint16Array(t.length / 9).fill(768), true);
    };
    const seen = () => make((a) => ({ v: a.v0.filter((_, k) => k % 8 < 3), i: a.i0 }));                      // 8 numbers for each corner, the place first
    return { name: m.name, x, z, reach, meta: m, seen, chunk: () => (made === undefined ? made = make((a) => ({ v: a.cv, i: a.ci })) : made) };
  });
}

// ---- a game without a browser ----------------------------------------------------------------------------------------
export class Game {
  // features: classes in the order of features.js.  City tiles are loaded when `regions` names some: [[rx, rn], ...]
  constructor(features, { meshes = [], twoSided = false } = {}) {
    this.tool = true; this.time = 0; this.mode = 'play'; this.cam = { pos: [0, 2, 5], yaw: 0, pitch: 0, roll: 0, fov: 1.08 }; this.air = { wet: 0, snow: 0, cover: 0, wind: 0.25 };
    this.handlers = {}; this.log = []; this.city = { index: { ground: CLASSES }, regions: new Map(), done: true };
    this.input = new Input(this); this.features = [Solid, ...features].map((F) => new F(this));                                // as in core/loop.js: no part can see another one in its constructor
    for (const f of this.features) this[f.name] = f;
    meshes.forEach((m, i) => this.solid.world.add('test' + i, m.chunk(twoSided)));
  }
  on(name, fn) { (this.handlers[name] ??= []).push(fn); }
  emit(name, data = {}) { this.log.push({ msg: name, at: this.time, ...data }); for (const fn of this.handlers[name] ?? []) fn(data); }
  async load(list) { for (const [rx, rn] of list) this.city.regions.set(rx + ',' + rn, region(rx, rn)); this.city.index = cityIndex(); }

  // As in core/loop.js: the parts load at the same time, so the index of the city is not there yet in init(), only in ready().
  async init() {
    const { index } = this.city; this.city.index = undefined; const all = this.features.map(async (f) => f.init?.(this)); this.city.index = index;
    await Promise.all(all); for (const f of this.features) f.ready?.(this);
  }
  frame(dt = 1 / 60) { this.time += dt; this.input.update(dt); for (const f of this.features) f.update?.(this, dt); }
  settle() { for (let i = 0; i < 400; i++) { for (const f of this.features) f.update?.(this, 0); if (this.features.every((f) => f.done !== false)) return; } throw new Error('The test world does not finish loading'); }

  // Plays `seconds` with input from fn(input, t, game); each frame calls look(player, t) afterwards.
  play(seconds, fn = () => {}, look = () => {}, fps = 60) {
    const t0 = this.time; this.input.script((i) => fn(i, this.time - t0, this));
    for (let k = 0; k < Math.round(seconds * fps); k++) { this.frame(1 / fps); look(this.player, this.time - t0); }
    return this.player;
  }
  heard(name) { return this.log.filter((e) => e.msg === name); }
}

// Input for scripts: keys(input, {move: [x, y], look: [dx, dy], jump: true, ...}); buttons that are not named are let go.
export function keys(input, { move = [0, 0], look = [0, 0], ...buttons } = {}) {
  input.fingers.move = move; input.fingers.look[0] += look[0]; input.fingers.look[1] += look[1];
  for (const b of ['jump', 'grab', 'grind', 'trick', 'brake', 'sprint', 'reset', 'camera']) input.hold(b, !!buttons[b]);
}

// A skater in a world of meshes, standing at x, z (y: below this height), looking to yaw.  The camera turns after him unless follow is false.
export async function stage(meshes, { x = 0, z = 0, yaw = 0, y, speed = 0, simple = true, follow = true, features } = {}) {
  const [{ Edges }, { Skate }] = await Promise.all([import('../web/src/world/edges.js'), import('../web/src/game/skate.js')]);
  const g = new Game(features ?? [Edges, Skate], { meshes: [].concat(meshes) }); await g.init();
  g.cam.yaw = yaw; g.skate.simple = simple; g.skate.place(x, z, yaw, y); g.frame(1 / 60); if (speed) g.skate.rideOn(speed); g.log.length = 0;
  if (follow && !g.chase) { const frame = g.frame.bind(g); g.frame = (dt) => { const d = (g.player?.heading ?? g.cam.yaw) - g.cam.yaw; g.cam.yaw += Math.atan2(Math.sin(d), Math.cos(d)) * (1 - Math.exp(-2.5 * dt)) + g.input.look[0]; frame(dt); }; }
  return g;
}
