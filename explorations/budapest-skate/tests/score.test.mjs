// Points and paint.  Run: node --test tests/
import test from 'node:test';
import assert from 'node:assert/strict';
import { RULES, circle } from '../web/src/game/score.js';
import { Stage } from './missions_stage.mjs';

const still = () => {};
const jumpThen = (g, tricks, clean = 1) => { g.skate.hop(tricks, clean); g.wait(1); };

test('a landing without a move paints a small circle, with a move a large one, with more different moves a larger one', () => {
  const g = new Stage(); g.skate.speed = 0;
  jumpThen(g, []); const a = g.paint.splats.at(-1)[2];
  jumpThen(g, ['Grab']); const b = g.paint.splats.at(-1)[2];
  jumpThen(g, ['Spin']); const c = g.paint.splats.at(-1)[2];
  assert.ok(a > 5 && a < 9, `plain ${a}`); assert.ok(b > a + 5, `one move ${b}`); assert.equal(Math.round(c - b), RULES.move);
  assert.ok(circle(40, 9) <= RULES.max);
});

test('the paint falls where the player lands', () => {
  const g = new Stage(); g.skate.speed = 9; g.skate.hop(['Grab']); g.wait(0.95, (s, dt) => s.go([1000, 0, 0], dt));
  const [x, z] = g.paint.splats.filter((s) => s[2] > 8).at(-1); assert.ok(Math.hypot(x - g.player.pos[0], z - g.player.pos[2]) < 1.5);
});

test('different moves raise the multiplier, the same move again pays a half, a third', () => {
  const g = new Stage(), at = [];
  g.on('combo', (e) => at.push([e.mult, e.count, e.points]));
  g.skate.move('A'); g.skate.move('B'); g.skate.move('A'); g.skate.move('A');
  assert.deepEqual(at, [[1, 1, 100], [2, 2, 400], [2, 3, 500], [2, 4, Math.round((200 + 50 + 100 / 3) * 2)]]);
});

test('the landing decides how much of the moves in the air is kept', () => {
  const score = (clean) => { const g = new Stage(); jumpThen(g, ['A'], clean); g.run(still, () => !g.score.combo, 4); return g.score.points; };
  assert.equal(score(1), 120); assert.equal(score(0), 40); assert.ok(score(0.5) > 60 && score(0.5) < 100);
});

test('a combo stays open for a while, shorter after a repeated move, and does not run out in the air', () => {
  const open = (moves) => { const g = new Stage(); for (const m of moves) g.skate.move(m); return g.run(still, () => !g.score.combo, 5); };
  assert.ok(Math.abs(open(['A']) - RULES.hold) < 0.05); assert.ok(Math.abs(open(['A', 'A']) - RULES.again + RULES.tire) < 0.05);
  assert.ok(open(['A', 'B', 'C', 'D', 'E']) < open(['A', 'B', 'C'])); assert.ok(Math.abs(open([...'ABCDEFGHIJKLMNOPQRSTUVW']) - RULES.least) < 0.05, 'a long row has to get quicker');
  const g = new Stage(); g.skate.move('A'); g.player.state = 'grind'; g.wait(6); assert.ok(g.score.combo); g.player.state = 'ride'; g.wait(3); assert.equal(g.score.combo, null);
});

test('a combo that never comes back to the ground closes by itself and is paid', () => {
  const g = new Stage(); g.player.state = 'grind'; g.skate.move('A');
  const t = g.run((s) => { if (Math.random() < 0.02) s.move('B'); g.player.state = 'grind'; }, () => !g.score.combo, 60);
  assert.ok(Math.abs(t - RULES.long) < 0.1, `closed after ${t} s`); assert.ok(g.score.points > 0);
});

test('a task may leave more time for a combo', () => {
  const g = new Stage(); g.score.ease = 0.8; g.skate.move('A'); assert.ok(Math.abs(g.run(still, () => !g.score.combo, 5) - RULES.hold - 0.8) < 0.05);
});

test('a bump of the street is no landing: no circle', () => {
  const g = new Stage(), n = g.paint.splats.length; g.emit('land', { speed: 9, impact: 1.4, height: 0.1, clean: 1, surf: 0, hop: true }); g.wait(0.1); assert.ok(g.paint.splats.slice(n).every((s) => s[2] < 3));
});

test('a fall loses the combo and says how much; the points from before stay', () => {
  const g = new Stage(); jumpThen(g, ['A']); g.run(still, () => !g.score.combo, 4); const kept = g.score.points;
  g.skate.move('B'); g.skate.move('C'); g.skate.fall(); g.wait(3);
  assert.equal(g.score.points, kept); assert.equal(g.heard('comboLost')[0].points, 400); assert.equal(g.heard('comboEnd').length, 1);
});

test('comboEnd has everything the other parts need', () => {
  const g = new Stage(); jumpThen(g, ['A', 'B', 'C'], 0.8); g.run(still, () => !g.score.combo, 4);
  const e = g.heard('comboEnd')[0]; assert.equal(e.count, 3); assert.equal(e.mult, 3); assert.ok(e.size > 0.1 && e.size <= 1); assert.equal(e.clean, 0.8); assert.equal(e.pos.length, 3); assert.equal(e.points, g.score.best);
});

test('rolling leaves a trail without gaps, about 2 m wide', () => {
  const g = new Stage(); g.wait(10, (s, dt) => s.go([0, 0, -1000], dt));
  const t = g.paint.splats; assert.ok(t.length > 20);
  for (let i = 1; i < t.length; i++) assert.ok(Math.hypot(t[i][0] - t[i - 1][0], t[i][1] - t[i - 1][1]) < t[i][2] * 1.2, 'gap in the trail');
  assert.ok(t.at(-1)[2] > 1.5 && t.at(-1)[2] < 3);
});

test('no trail between two places when the player is put somewhere else', () => {
  const g = new Stage(); g.wait(1, (s, dt) => s.go([0, 0, -100], dt)); g.skate.place(3000, 3000, 0, 0); g.wait(0.5);
  assert.ok(g.paint.splats.every((s) => Math.hypot(s[0], s[1]) < 100 || Math.hypot(s[0] - 3000, s[1] - 3000) < 5));
});

test('a full pot floods the place of the next landing and leaves a broad brush for a while', () => {
  const g = new Stage(); g.score.fill(RULES.pot); assert.equal(g.score.full, true); assert.equal(g.heard('pot', 'full').length, 1);
  jumpThen(g, []); assert.equal(g.score.full, true, 'a plain jump keeps the pot');
  jumpThen(g, ['A']); assert.equal(g.score.full, false); assert.ok(g.paint.splats.some((s) => s[2] === RULES.flood)); assert.ok(g.score.wide > 0);
  g.wait(1); jumpThen(g, ['B']); assert.ok(g.paint.splats.at(-1)[2] > circle(4.5, 2) * 1.2, 'broad brush');
  g.wait(RULES.wide); assert.equal(g.score.brush, 1);
});

test('at places of respect tricks give nothing, and a note says so once', () => {
  const yard = { name: 'Yard', kind: 'cemetery', rings: [[[-20, -20], [20, -20], [20, 20], [-20, 20]]] }, g = new Stage({ respect: [yard] });
  g.wait(1); jumpThen(g, ['A']); jumpThen(g, ['B']);
  assert.equal(g.score.combo, null); assert.equal(g.score.points, 0); assert.ok(g.paint.splats.every((s) => s[2] < 4), 'no circles'); assert.equal(g.said.filter((t) => t.includes('Yard')).length, 1);
});

test('nothing is counted outside the game', () => {
  const g = new Stage({ mode: 'explore' }); g.skate.move('A'); jumpThen(g, ['B']); g.wait(1, (s, dt) => s.go([0, 0, -100], dt));
  assert.equal(g.score.combo, null); assert.equal(g.paint.splats.length, 0);
});
