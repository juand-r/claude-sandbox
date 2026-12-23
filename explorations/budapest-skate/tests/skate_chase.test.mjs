// node --test tests/skate_chase.test.mjs   The camera behind the skater: distance, view, curves, landings, walls, posts, arches, courts, short scenes.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Mesh, stage, keys, CLASSES, WALL, Game, cityIndex } from './skate_world.mjs';
import { goodPlayer, randomPlayer, places } from './skate_robot.mjs';
import { Edges } from '../web/src/world/edges.js';
import { Skate } from '../web/src/game/skate.js';
import { Chase } from '../web/src/game/chase.js';

const DEG = Math.PI / 180, features = [Edges, Skate, Chase], ROAD = CLASSES.road, PROP = 1024, wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const plain = () => new Mesh().level(-400, -400, 400, 400, 100, ROAD), away = (g) => Math.hypot(...g.cam.pos.map((v, i) => v - g.player.pos[i] - (i === 1 ? 1.2 : 0)));
const touches = (g, r = 0.12) => { let n = 0; g.solid.world.sphere(g.cam.pos, r, () => n++); return n > 0; };
const go = (more = {}) => (i) => keys(i, { move: [0, 1], ...more });

test('on open ground: 4.8 m behind, 1.9 m above, looking where he goes, level', async () => {
  const g = await stage(plain(), { features }); g.play(2); assert.ok(Math.abs(away(g) - 4.8) < 0.1, `distance at rest ${away(g)}`); g.play(5, go());
  const p = g.player, c = g.cam; assert.ok(away(g) > 4.8 && away(g) < 5.5, `distance ${away(g)}`); assert.ok(Math.abs(c.pos[1] - p.pos[1] - 1.9) < 0.15, `height ${c.pos[1] - p.pos[1]}`);
  assert.ok(Math.abs(wrap(c.yaw - p.heading)) < 0.02 && c.roll === 0); assert.ok(c.pitch < -0.02 && c.pitch > -0.2);
});

test('the view widens with speed, by 12 degrees at most', async () => {
  const slope = new Mesh().slope(-20, -900, 20, 0, (x, z) => 300 + z * 0.14, ROAD).slope(-20, 0, 20, 40, () => 300, ROAD), g = await stage(slope, { features, z: -2 }), seen = [];
  g.play(22, go({ sprint: true }), (p) => seen.push([p.speed, g.cam.fov / DEG - 62]));
  const top = Math.max(...seen.map((s) => s[0])); assert.ok(top > 22, `only ${top} m/s`); assert.ok(seen.every(([, w]) => w >= -1e-6 && w <= 12.01)); assert.ok(Math.max(...seen.map((s) => s[1])) > 9); assert.ok(seen.filter(([v]) => v < 9).every(([, w]) => w < 0.6));
});

test('in curves it follows with delay, smoothly, and is behind him soon after', async () => {
  const g = await stage(plain(), { features }); g.play(3, go()); let last = g.cam.yaw, most = 0, back = 0;
  g.play(1.2, (i) => keys(i, { move: [1, 0.4] }), () => { most = Math.max(most, Math.abs(wrap(g.cam.yaw - last)) * 60); last = g.cam.yaw; back = Math.max(back, Math.abs(wrap(g.player.heading - g.cam.yaw))); });
  assert.ok(most < 3.4, `${most} rad/s`); assert.ok(back > 0.25 && back < 1.3, `${back} rad behind`);
  g.play(1.4, go()); assert.ok(Math.abs(wrap(g.player.heading - g.cam.yaw)) < 0.06, 'not behind him again');
});

test('the player turns the view, it stays while he looks and goes back gently', async () => {
  const g = await stage(plain(), { features }); g.play(2, go()); g.play(0.5, (i) => keys(i, { look: [0.05, 0] })); const turned = wrap(g.cam.yaw - g.player.heading); assert.ok(g.chase.looking && Math.abs(turned) > 0.5);
  let most = 0, last = g.cam.yaw; g.play(5, undefined, () => { most = Math.max(most, Math.abs(wrap(g.cam.yaw - last)) * 60); last = g.cam.yaw; }); assert.ok(Math.abs(wrap(g.cam.yaw - g.player.heading)) < 0.1 && most < 2.9, `${most}`);
});

test('a landing presses the camera down, more after a higher fall, less when less motion is wanted', async () => {
  const dip = async (h, calm) => {
    const g = await stage(new Mesh().level(-20, -400, 20, 0, 100, ROAD).box(-5, 0, 5, 30, 100, 100 + h, { top: ROAD }), { features, z: 8, y: 100 + h + 1 }); if (calm) g.settings = { calm: true, fov: 62 * DEG };
    let least = 0, at = null; g.on('land', () => { at ??= g.time; }); g.play(4, go(), () => { if (at !== null && g.time - at < 0.5) least = Math.min(least, g.chase.bob); }); assert.ok(at !== null); return -least;
  };
  const low = await dip(2), high = await dip(12), calm = await dip(12, true); assert.ok(low > 0.01 && high > low * 2 && high < 0.6 && calm < high * 0.4, `${low} ${high} ${calm}`);
});

test('it never enters a wall: along a facade, into a corner, in a court of 5 m, with his back to a wall', async () => {
  const court = plain(); for (const [a, b, c, d] of [[-8, -8, -2.5, 8], [2.5, -8, 8, 8], [-8, -8, 8, -2.5], [-8, 2.5, 8, 8]]) court.box(a, b, c, d, 100, 118);
  for (const [mesh, at, input] of [
    [plain().box(1, -300, 20, 300, 100, 120), { z: 200 }, (i, t) => keys(i, { move: [Math.sin(t) * 0.6, 1] })],
    [court, {}, (i, t) => keys(i, { move: [Math.sin(t * 1.3), Math.cos(t * 0.7)], jump: t % 2 < 0.2 })],
    [plain().box(-20, 0.7, 20, 20, 100, 120), {}, (i, t) => keys(i, { move: [0, t > 2 ? 1 : 0] })],
  ]) {
    const g = await stage(mesh, { features, ...at }); let inside = 0, near = 0, n = 0; g.play(12, input, () => { inside += touches(g); near += away(g) < 1.2; n++; });
    assert.equal(inside, 0); assert.ok(near / n < (mesh === court ? 0.16 : 0.03), `too near in ${(near / n * 100).toFixed(1)} % of the time`);
  }
});

test('what is thin may pass between: no jump at posts', async () => {
  const m = plain(); for (let z = -10; z > -300; z -= 6) m.box(-0.08, z - 0.08, 0.08, z + 0.08, 100, 104, { side: PROP, top: PROP });
  const g = await stage(m, { features, x: 0.9, z: 5 }); let last = null, most = 0; g.play(6, go(), (p) => { const r = g.cam.pos.map((v, i) => v - p.pos[i]); if (last) most = Math.max(most, Math.hypot(...r.map((v, i) => v - last[i]))); last = r; });
  assert.ok(most < 0.12, `it jumped by ${most} m`);
});

test('under an arch it goes along, below the ceiling', async () => {
  const m = plain().box(-9, -60, -2, -40, 100, 112).box(2, -60, 9, -40, 100, 112).quad([-2, 102.6, -60], [2, 102.6, -60], [2, 102.6, -40], [-2, 102.6, -40], WALL).quad([-2, 102.6, -40], [2, 102.6, -40], [2, 112, -40], [-2, 112, -40], WALL);
  const g = await stage(m, { features }); let inside = 0, high = 0, most = 0, last = null;
  g.play(9, go(), (p) => { inside += touches(g); const z = g.cam.pos[2]; if (z < -41 && z > -59) high = Math.max(high, g.cam.pos[1]); const r = g.cam.pos.map((v, i) => v - p.pos[i]); if (last) most = Math.max(most, Math.hypot(...r.map((v, i) => v - last[i]))); last = r; });
  assert.ok(g.player.pos[2] < -62 && !inside && high > 100 && high < 102.5, `${high}`); assert.ok(most < 0.45, `it jumped by ${most} m`);
});

test('the same way at 30 and at 144 pictures a second', async () => {
  const end = []; for (const fps of [30, 144]) { const g = await stage(plain(), { features }); g.play(3, (i, t) => keys(i, { move: [t > 1.5 ? 0.7 : 0, 1] }), () => {}, fps); end.push([...g.cam.pos, g.cam.yaw * 4]); }
  assert.ok(Math.hypot(...end[0].map((v, i) => v - end[1][i])) < 0.6, end.join(' | '));
});

test('shot() shows a place and gives the camera back; a key ends it; kick() shakes and calms down', async () => {
  const g = await stage(plain(), { features }); g.play(1, go()); let over = 0; g.chase.shot({ from: [30, 120, 30], look: [30, 110, -30], time: 2 }).then(() => over++);
  g.play(1.5); assert.ok(Math.hypot(g.cam.pos[0] - 30, g.cam.pos[1] - 120, g.cam.pos[2] - 30) < 1e-6 && Math.abs(g.cam.yaw) < 1e-6 && g.cam.pitch < -0.1); assert.equal(over, 0);
  g.play(1); await null; assert.equal(over, 1); assert.ok(away(g) < 5.5);
  g.chase.shot({ from: [30, 120, 30], look: [30, 110, -30], time: 9 }).then(() => over++); g.play(0.6); g.play(0.1, (i) => keys(i, { jump: true })); await null; assert.equal(over, 2);
  g.skate.place(0, 0, 0); g.play(3); const still = [...g.cam.pos]; g.play(0.2); assert.ok(Math.hypot(...still.map((v, i) => v - g.cam.pos[i])) < 1e-3); g.chase.kick(1); let most = 0; g.play(0.3, undefined, () => { most = Math.max(most, Math.hypot(...still.map((v, i) => v - g.cam.pos[i]))); }); assert.ok(most > 0.03 && most < 0.4, `${most}`);
  g.play(3); assert.ok(Math.hypot(...still.map((v, i) => v - g.cam.pos[i])) < 0.02);
});

test('in the city, behind robots: never inside, hardly ever hidden or too near, no jumps', async () => {
  const have = cityIndex().regions, g = new Game(features); await g.load([[1, 0], [0, 1], [-1, 0]].filter(([x, n]) => have.some((r) => r.rx === x && r.rn === n))); await g.init(); const hit = { n: [0, 0, 0], p: [0, 0, 0] };
  let n = 0, inside = 0, near = 0, hidden = 0, jumps = 0, k = 0; const calm = 1 / 60 * 45;                                 // m in one frame
  for (const [x, z, yaw] of places(g, 6, 11)) {
    g.skate.place(x, z, yaw); for (let i = 0; i < 400 && (g.skate.waiting || !g.solid.done); i++) g.frame(0); let last = null;
    g.play(30, (k++ % 2 ? randomPlayer : goodPlayer)(k), (p) => {
      n++; inside += touches(g); near += away(g) < 1.2; const o = [p.pos[0], p.pos[1] + 1, p.pos[2]], d = g.cam.pos.map((v, i) => v - o[i]), l = Math.hypot(...d); hidden += g.solid.world.ray(o, d.map((v) => v / l), l - 0.05, hit) && hit.surf < 768 ? 1 : 0;
      const r = g.cam.pos.map((v, i) => v - p.pos[i]), home = g.skate.state === 'back'; if (last && !home && !last.home) jumps += Math.hypot(...r.map((v, i) => v - last.r[i])) > calm; last = { r, home };
    });
  }
  console.log(`${n} pictures: inside ${inside}, nearer than 1.2 m ${(near / n * 100).toFixed(2)} %, hidden ${(hidden / n * 100).toFixed(2)} %, jumps of more than ${calm.toFixed(2)} m ${jumps}`);
  assert.equal(inside, 0); assert.ok(near / n < 0.05 && hidden / n < 0.02 && jumps <= 6);
});
