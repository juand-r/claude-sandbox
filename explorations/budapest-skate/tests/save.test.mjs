// The saved game: kept between visits, never overwritten when it is foreign or damaged, and not fought over by two tabs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Storage } from './missions_stage.mjs';
import { Save } from '../web/src/core/save.js';

console.warn = () => {};
// One tab.  Its listeners stand in for those of the window.
function tab(storage) {
  const said = [], heard = {}, g = { mode: 'play', ui: { say: (t) => said.push(t) }, emit() {} }; globalThis.addEventListener = (n, fn) => { heard[n] = fn; };
  const save = new Save(g, () => storage); delete globalThis.addEventListener; return { save, said, heard, wait: (s) => { for (let t = 0; t < s; t += 0.1) save.update(g, 0.1); } };
}

test('what was set is there at the next visit', () => {
  const s = new Storage(), a = tab(s); a.save.set('score', { points: 7 }); a.wait(3); assert.deepEqual(tab(s).save.get('score'), { points: 7 });
});

test('a game of another version and a damaged one stay as they are', () => {
  for (const [k, v] of [['pamacs.version', '99'], ['pamacs.score', '{oops']]) {
    const s = new Storage(); s.setItem(k, v); const a = tab(s); a.save.set('score', 1); a.wait(3); assert.equal(s.getItem(k), v); assert.equal(a.said.length, 1);
    a.save.clear(); a.save.set('score', 2); a.wait(3); assert.equal(s.getItem('pamacs.score'), '2');
  }
});

test('without storage the game goes on and says so once', () => { const a = tab(null); a.save.set('score', 1); a.wait(9); assert.equal(a.save.get('score'), 1); assert.equal(a.said.length, 1); });

test('the paint is stored when a page is opened in the middle of a ride, and only when there is new paint', () => {
  const heard = {}, paint = { area: 0, stored: 0, load() {}, save() { this.stored++; return true; } }, g = { mode: 'play', paint, player: { vel: [6, 0, 0] }, on: (n, fn) => { heard[n] = fn; }, emit() {} }, save = new Save(g, () => new Storage()); save.init(g);
  paint.area = 5000; for (let t = 0; t < 9; t += 0.1) save.update(g, 0.1); assert.equal(paint.stored, 0, 'not while he rides');
  heard.pause({ on: true }); assert.equal(paint.stored, 1); heard.pause({ on: false }); heard.pause({ on: true }); assert.equal(paint.stored, 1);
});

test('two tabs: the one that wrote last goes on, the other one stops saving and says so', () => {
  const s = new Storage(), a = tab(s), b = tab(s); b.save.set('missions', { v1: 1 }); b.wait(3); a.heard.storage({ key: 'pamacs.missions', newValue: '{}' });
  a.save.set('missions', {}); a.wait(3); assert.equal(s.getItem('pamacs.missions'), '{"v1":1}'); assert.match(a.said[0], /another tab/); assert.equal(b.said.length, 0);
  const c = tab(s); c.heard.storage({ key: 'somebody else', newValue: 'x' }); c.heard.storage({ key: null, newValue: null }); assert.equal(c.save.trouble, null);
});
