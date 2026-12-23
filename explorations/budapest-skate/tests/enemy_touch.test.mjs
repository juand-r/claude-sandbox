// node --test tests/enemy_touch.test.mjs     What he does to skating and to the camera.  Both are small stand-ins here with the names that enemy_touch.js uses.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Touch } from '../web/src/game/enemy_touch.js';

const stage = () => {
  const on = {}, heard = [], g = { mode: 'play', on: (n, f) => (on[n] ??= []).push(f), emit: (n, d) => { heard.push(n); for (const f of on[n] ?? []) f(d); }, heard };
  g.skate = { state: 'ride', waiting: null, grip: 1, p: [0, 100, 0], v: [0, 0, -9], s: 9, a: 0, leave() { this.state = 'air'; }, fall(why) { this.state = 'bail'; this.why = why; } };
  g.player = { pos: [0, 100, 0], state: 'ride' }; g.cam = { pos: [0, 101.95, 4.8], fov: 62 / 57.3 };
  g.chase = { yaw: 0, pitch: -0.105, dist: 4.8, scene: null, looking: false, update(dt) { this.pitch += (-0.105 - this.pitch) * (1 - Math.exp(-2.6 * dt)); } };
  const enemy = { active: true, pos: [0, 100, -7], top: 9.4, wet: 0, slippery() { return this.wet; } }; return { g, enemy, touch: new Touch(g, enemy) };
};

test('a hard blow throws the player and he falls, a soft one only turns him', () => {
  const { g } = stage(), k = g.skate; g.emit('knock', { push: [6, 3, 0], why: 'sweep', hard: true }); assert.equal(k.state, 'bail'); assert.equal(k.why, 'sweep'); assert.ok(k.v[0] === 6 && k.v[1] === 3 && Math.abs(k.v[2] + 2.7) < 1e-9);
  const b = stage(), q = b.g.skate; q.state = 'grind'; b.g.emit('knock', { push: [0, 0.6, 12], why: 'skirt', hard: false }); assert.equal(q.state, 'air'); assert.ok(b.g.heard.includes('grindEnd')); assert.ok(Math.abs(q.s - 3) < 1e-9 && Math.abs(Math.abs(q.a) - Math.PI) < 1e-9, 'he rides back');
});

test('no blow at somebody who lies on the ground, is carried back or has not arrived; without skating nothing happens', () => {
  for (const set of [{ state: 'bail' }, { state: 'back' }, { waiting: {} }]) { const { g } = stage(), k = Object.assign(g.skate, set), was = k.state; g.emit('knock', { push: [6, 3, 0], why: 'sweep', hard: true }); assert.deepEqual(k.v, [0, 0, -9]); assert.equal(k.state, was); }
  const { g } = stage(); g.skate = undefined; g.emit('knock', { push: [6, 3, 0], why: 'sweep', hard: true });
});

test('his flood takes a part of the grip that skating sets', () => {
  const { g, enemy, touch } = stage(), k = g.skate; touch.update(1 / 60); touch.update(1 / 60); k.grip = 0.8; assert.equal(k.grip, 0.8); enemy.wet = 1; assert.ok(Math.abs(k.grip - 0.28) < 1e-9); enemy.wet = 0; assert.equal(k.grip, 0.8);
});

test('the camera looks up at him when he is near and in front, and only then', () => {
  const look = (change) => { const s = stage(); change?.(s); for (let i = 0; i < 180; i++) { s.g.chase.update(1 / 60); s.touch.update(1 / 60); } return s; }, half = 31 / 57.3;
  const { g, enemy } = look(), top = Math.atan2(100 + enemy.top - 101.95, 7 + 4.8); assert.ok(g.chase.pitch + half > top, 'the hat is in the picture'); assert.ok(g.chase.pitch <= 0.17);
  for (const change of [(s) => { s.enemy.active = false; }, (s) => { s.enemy.pos = [0, 100, 7]; }, (s) => { s.enemy.pos = [0, 100, -60]; }, (s) => { s.g.mode = 'explore'; }, (s) => { s.g.chase.looking = true; }, (s) => { s.g.player.state = 'wall'; }]) assert.ok(Math.abs(look(change).g.chase.pitch + 0.105) < 1e-6);
});

test('one sees through him when he stands between the camera and the player', () => {
  const after = (at) => { const { enemy, touch } = stage(); enemy.pos = at; for (let i = 0; i < 60; i++) touch.update(1 / 60); return touch.veil; };       // the camera stands 4.8 m south of the player
  assert.ok(after([0.4, 100, 2.4]) > 0.75); assert.ok(after([0, 100, 5.5]) > 0.75, 'the camera is inside his skirt'); assert.equal(after([0, 100, -3]), 0); assert.ok(after([4, 100, 2.4]) < 1e-6);
});
