// Walks and flies in the running game, driven by scripted input: node tests/walk.page.mjs   (needs a city in web/data or the stand-in)
import assert from 'node:assert/strict';
import { open } from '../tools/shot.mjs';

const g = await open({ size: '160x90', tier: 'low', quiet: true });
try {
  const r = await g.page.evaluate(async () => {
    const G = window.game, out = {};
    await G.pose({ at: [1090, '+1.7', -420], look: [60, 0], frames: 1 });
    G.explore.place(1090, -420, 1.0); const a = [...G.cam.pos];
    G.input.script((i) => { i.fingers.move = [0, 1]; });
    for (let i = 0; i < 120; i++) { G.updateWorld(0); G.input.update(1 / 30); for (const f of G.features) f.update?.(G, 1 / 30); G.time += 1 / 30; }
    const b = [...G.cam.pos], floor = G.solid.heightAt(b[0], b[2], b[1]);
    out.walked = Math.hypot(b[0] - a[0], b[2] - a[2]); out.eye = b[1] - floor;
    // straight at the nearest wall: must not pass.  A wall is at least 2 m wide: round posts, boxes and people one walks
    const wide = (d, t) => [-1, 1].every((s) => { const o = { n: [0, 0, 0] }, p = G.cam.pos; return G.solid.world.ray([p[0] - d[2] * s, p[1], p[2] + d[0] * s], d, 62, o) && Math.abs(o.t - t) < 1.2; });
    const h = { n: [0, 0, 0] }; let dir = null, best = 1e9; for (let k = 0; k < 64; k++) { const t = k / 64 * 2 * Math.PI, d = [Math.sin(t), 0, -Math.cos(t)]; if (G.solid.world.ray(G.cam.pos, d, 60, h) && Math.abs(h.n[1]) < 0.1 && h.t < best && wide(d, h.t)) { best = h.t; dir = t; } }
    G.cam.yaw = dir; const c = [...G.cam.pos];
    G.input.script((i) => { i.fingers.move = [0, 1]; i.hold('sprint', true); });
    for (let i = 0; i < 400; i++) { G.input.update(1 / 30); for (const f of G.features) f.update?.(G, 1 / 30); G.time += 1 / 30; }
    out.wall = best; out.toWall = (G.cam.pos[0] - c[0]) * Math.sin(dir) - (G.cam.pos[2] - c[2]) * Math.cos(dir);
    G.input.script((i) => { i.fingers.move = [0, 1]; i.hold('sprint', false); i.hold('fly', !out.f); out.f = true; });
    const e = [...G.cam.pos]; G.cam.pitch = 0.6; for (let i = 0; i < 90; i++) { G.input.update(1 / 30); for (const f of G.features) f.update?.(G, 1 / 30); }
    out.climbed = G.cam.pos[1] - e[1]; out.flying = G.explore.flying;
    return out;
  });
  console.log(r);
  assert(r.walked > 4 && r.walked < 8, 'walks at about 1.7 m/s'); assert(Math.abs(r.eye - 1.68) < 0.1, 'eye level'); assert(r.toWall < r.wall && r.toWall > r.wall - 1.2, 'stops at the wall'); assert(r.flying && r.climbed > 5, 'flies up');
  assert.deepEqual(g.errors, []); console.log('ok');
} finally { await g.close(); }
