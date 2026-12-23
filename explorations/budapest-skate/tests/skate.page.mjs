// Skates in the running game, by keys, and looks at it: node tests/skate.page.mjs [directory for pictures] [size] [tier]
// Needs a city in web/data, or DATA_DIR with a street made by pipeline/test_street.py; START=x,z,yaw says where he begins.
// SCENES=file.json: [{name, at: [x, z, yaw, y], press: [[from, to, {move, jump, trick, ...}], ...], state, after}], a picture `after` seconds in that state.  SECONDS=0: no robot.
// As long as the hero's model is not there, an upright box stands for him (here, not in the game).
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { open } from '../tools/shot.mjs';
import { goodPlayer } from './skate_robot.mjs';

const [dir, size = '320x180', tier = 'low'] = process.argv.slice(2), seconds = +(process.env.SECONDS ?? 60), start = (process.env.START ?? '1090,-420,1').split(',').map(Number);
const g = await open({ size, tier, quiet: true, timeout: 600000, query: `parts=${process.env.PARTS ?? 'City,Solid,Models,Edges,Probe,Lights,Skate,Chase'}` });      // the parts that skating needs: starts sooner
if (dir) fs.mkdirSync(dir, { recursive: true });

// Lives in the page: the box, one step of the game without drawing, and the robot of the other tests.
function setup(robot) {
  const G = window.game, S = window.stage = { dt: 1 / 60, t: 0, seen: {}, bad: [], ms: 0, frames: 0, near: 0, hidden: 0 };
  const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
  S.keys = (i, { move = [0, 0], look = [0, 0], ...b } = {}) => { i.fingers.move = move; i.fingers.look[0] += look[0]; i.fingers.look[1] += look[1]; for (const n of ['jump', 'grab', 'grind', 'trick', 'brake', 'sprint', 'reset', 'camera']) i.hold(n, !!b[n]); };
  S.player = (seed) => { let s = seed >>> 0; const rng = () => () => { s = s + 0x6d2b79f5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; return new Function('rng', 'keys', 'wrap', `return ${robot}`)(rng, S.keys, wrap)(seed); };
  if (!G.pamacs) {                                                 // 1.15 m high, as tall as he is for the physics
    const P = { color: [0.75, 0.2, 0.06], color2: [0.75, 0.2, 0.06], color3: [0.75, 0.2, 0.06], rough: 0.8, metal: 0, vary: 0, line: 0, strength: 0, size: [1, 1], pattern: 0, kind: 0, texScale: 1, tint: false, lit: 0 };
    const v = new ArrayBuffer(24 * 16), D = new DataView(v), ix = [], half = [22, 57, 14]; let n = 0;
    for (let a = 0; a < 3; a++) for (const s of [-1, 1]) {
      const b = (a + 1) % 3, c = (a + 2) % 3, at = n;
      for (const [p, q] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
        const w = [0, 0, 0]; w[a] = s * half[a]; w[b] = p * half[b]; w[c] = q * half[c]; w[1] += 58;
        for (let k = 0; k < 3; k++) D.setInt16(n * 16 + k * 2, w[k], true);
        const N = [0, 0, 0]; N[a] = s; let ox = N[0], oz = N[2]; if (N[1] < 0) { ox = 1; oz = 1; } D.setInt8(n * 16 + 6, ox * 127); D.setInt8(n * 16 + 7, oz * 127); D.setUint8(n * 16 + 13, 255); n++;
      }
      ix.push(...(s > 0 ? [at, at + 1, at + 2, at, at + 2, at + 3] : [at, at + 2, at + 1, at, at + 3, at + 2]));
    }
    const model = G.models.build('box', { meta: { unit: 0.01, palette: [P], min: [-0.3, 0, -0.3], max: [0.3, 1.15, 0.3] }, arrays: { v0: new Uint8Array(v), i0: new Uint16Array(ix) } });
    S.box = G.models.set(model, { capacity: 1, moving: true }); S.box.count = 1;
    G.features.push({ name: 'box', update() {
      const p = G.player; S.box.hidden = !p; if (!p) return;
      const u = p.up, c = Math.cos(p.facing / 2), s = Math.sin(p.facing / 2), l = Math.hypot(u[2], -u[0], 1 + u[1]) || 1, t = [u[2] / l, 0, -u[0] / l, (1 + u[1]) / l];           // yaw, then tilted from upright to up
      const y = [0, -s, 0, c]; S.box.put(0, p.pos, [t[3] * y[0] + t[0] * y[3] + t[1] * y[2] - t[2] * y[1], t[3] * y[1] - t[0] * y[2] + t[1] * y[3] + t[2] * y[0], t[3] * y[2] + t[0] * y[1] - t[1] * y[0] + t[2] * y[3], t[3] * y[3] - t[0] * y[0] - t[1] * y[1] - t[2] * y[2]]); S.box.commit();
    } });
  }
  for (const m of ['trick', 'land', 'bail', 'splash', 'grindStart', 'wallStart', 'jump']) G.on(m, (e) => { S.seen[m] = (S.seen[m] ?? 0) + 1; if (m === 'trick') (S.tricks ??= new Set()).add(e.name); });
  const hit = { n: [0, 0, 0] };
  S.step = (play) => {                                             // everything but the drawing
    const p = G.player; G.time += S.dt; G.input.script((i) => play(i, S.t, G)); G.updateWorld(S.dt); G.input.update(S.dt); for (const f of G.features) if (f.name !== 'skate' && f.name !== 'chase') f.update?.(G, S.dt);
    const t0 = performance.now(); G.skate.update(G, S.dt); G.chase.update(G, S.dt); S.ms += performance.now() - t0; S.frames++; S.t += S.dt;
    if (!p || G.skate.waiting) return;
    const c = G.cam.pos, d = [c[0] - p.pos[0], c[1] - p.pos[1] - 0.8, c[2] - p.pos[2]], l = Math.hypot(...d); S.seen[p.state] = (S.seen[p.state] ?? 0) + S.dt;
    if (l < 1.5) S.near += S.dt; if (G.solid.world.ray([p.pos[0], p.pos[1] + 0.8, p.pos[2]], d.map((x) => x / l), l - 0.05, hit) && hit.surf < 1024) S.hidden += S.dt;
    if (![...p.pos, ...c, G.cam.yaw, G.cam.fov].every(Number.isFinite)) throw new Error('numbers lost');
  };
}

try {
  await g.page.evaluate(`(${setup})(${JSON.stringify(goodPlayer.toString())})`);
  const shot = async (name) => {
    const r = await g.page.evaluate(async () => { const G = window.game; G.input.script(() => {}); await G.pose({ frames: 1 }); for (let i = 0; i < 10; i++) G.frame(1e-4); return { url: G.picture(), state: G.player.state, pos: G.player.pos.map((x) => +x.toFixed(1)), speed: +G.player.speed.toFixed(1), fov: +(G.cam.fov * 57.3).toFixed(0) }; });
    if (dir) fs.writeFileSync(path.join(dir, name + '.png'), Buffer.from(r.url.split(',')[1], 'base64'));
    console.log(name, r.state, r.pos.join(' '), r.speed + ' m/s', 'view ' + r.fov);
  };
  // the city around the start is loaded, then a robot plays; a picture whenever it comes into a state that has none yet
  await g.page.evaluate(async (at) => { const G = window.game; G.mode = 'play'; G.skate.place(...at); await G.pose({ frames: 1 }); window.stage.play = window.stage.player(3); }, start);
  const want = { ride: 1.5, air: 0.35, wall: 0.4, grind: 0.5, manual: 0.5, bail: 0.4 }, have = {};
  for (let done = 0; done < seconds;) {
    const r = await g.page.evaluate(({ want, have }) => { const S = window.stage, G = window.game; let n = 0; for (; n < 600; n++) { S.step(S.play); const k = G.skate; if (want[k.state] !== undefined && !have[k.state] && k.t > want[k.state]) { n++; break; } } return { n, state: G.skate.state, t: G.skate.t }; }, { want, have });
    done += r.n / 60; if (want[r.state] !== undefined && !have[r.state] && r.t > want[r.state]) { have[r.state] = true; await shot(r.state); }
  }
  for (const c of process.env.SCENES ? JSON.parse(fs.readFileSync(process.env.SCENES, 'utf8')) : []) {
    const r = await g.page.evaluate(async (c) => {
      const G = window.game, S = window.stage; G.skate.place(...c.at); G.input.script(() => {}); await G.pose({ frames: 1 }); G.skate.place(...c.at); G.chase.last[0] = 1e9;
      const play = (i, t) => { const now = c.press.filter(([a, b]) => t >= a && t < b).map((x) => x[2]); S.keys(i, Object.assign({}, ...now)); }; let line = '', was = '';
      for (S.t = 0; S.t < 12;) { S.step(play); const k = G.skate; if (k.state !== was) { was = k.state; line += ` ${S.t.toFixed(2)} ${was}`; } if (k.state === c.state && k.t > c.after && (c.above === undefined || G.player.pos[1] > c.above)) return line; }
      return `never: ${line}`;
    }, c); console.log(c.name, r); await shot(c.name);
  }
  if (!seconds) { assert.deepEqual(g.errors, []); console.log('ok'); await g.close(); process.exit(0); }
  const r = await g.page.evaluate(() => { const S = window.stage; return { seen: S.seen, tricks: [...(S.tricks ?? [])], ms: +(S.ms / S.frames).toFixed(3), near: +(S.near / S.t).toFixed(4), hidden: +(S.hidden / S.t).toFixed(4), seconds: +S.t.toFixed(0) }; });
  console.log(JSON.stringify(r));
  assert(r.seen.ride > seconds * 0.08, 'he skates'); assert(r.seen.jump && r.seen.land, 'he jumps and lands'); assert(r.tricks.length > 3, 'tricks are announced'); assert(r.near < 0.08 && r.hidden < 0.05, 'the camera sees him');
  assert.deepEqual(g.errors, []); console.log('ok');
} finally { await g.close(); }
