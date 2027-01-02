// The rooms behind shop windows: every trade is furnished, with things that exist, and the sheet with their pictures keeps to its budget.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { CLOSED, OUTFITS } from '../web/src/world/facade/outfits.js';
import { plan } from '../web/src/world/facade/furnish.js';
import { OWN, TRADE, TRADES } from '../web/src/world/facade/trades.js';

const ROOT = path.resolve(import.meta.dirname, '..'), SLOTS = ['low', 'top', 'sheet', 'door', 'pull', 'front', 'near', 'lamps', 'far', 'back'];
const source = ['fronts', 'middles', 'backs', 'lamps', 'glass', 'own'].map((m) => fs.readFileSync(`${ROOT}/pipeline/rooms/${m}.py`, 'utf8')).join('\n');
const drawn = [...source.matchAll(/^(?:@thing|@flat|letters|poster)\("(\w+)"/gm)].map((m) => m[1]), people = [...source.matchAll(/^@thing\("(\w+)".*open_only=True/gm)].map((m) => m[1]);
const rooms = Object.entries(OUTFITS).flatMap(([trade, o]) => ['now', 'old'].flatMap((age) => (o[age] ?? []).map((room, i) => ({ name: `${age} ${trade} ${i}`, room }))));
const things = (room) => SLOTS.flatMap((s) => (room[s] ?? []).slice(4)).filter(Boolean);

test('every trade has a room and hours that make sense', () => {
  assert.deepEqual(Object.keys(OUTFITS).sort(), Object.keys(TRADE).sort());
  for (const [trade, { hours: [from, to, spread, shut], now }] of Object.entries(OUTFITS)) {
    assert.ok(now.length, trade); assert.ok(from <= to && from + spread < 24 && (from < 0 || to + spread <= 24 + from), `${trade} is open from ${from} to ${to} and up to ${spread} hours longer`); assert.ok(shut >= 0 && shut < 1, trade);
  }
});

test('the rooms hold only things that are drawn, and nothing is drawn for nothing', () => {
  assert.ok(drawn.length > 100, `only ${drawn.length} things found in pipeline/rooms`);
  const used = new Set([...rooms.flatMap(({ room }) => things(room)), ...Object.values(CLOSED).filter(Boolean)]), own = [...used].filter((n) => !drawn.includes(n) && !/^led_|^card_/.test(n));
  assert.deepEqual(own, [], 'not drawn'); assert.deepEqual(drawn.filter((n) => !used.has(n)), [], 'drawn, but in no room');
});

test('a room of a single place has one trade and one outfit, and its window lies in the opening', () => {
  const own = Object.keys(TRADE).filter((t) => TRADE[t] >= OWN), named = Object.values(JSON.parse(fs.readFileSync(`${ROOT}/pipeline/places_own.json`, 'utf8')).places).flatMap((p) => (p.fronts ?? []).map((f) => f.trade));
  assert.deepEqual([...new Set(named)].sort(), own.sort(), 'the trades from OWN on are those of places_own.json'); assert.ok(own.every((t) => !TRADES[t].length && OUTFITS[t].now.length === 1 && !OUTFITS[t].old), 'each has one room, which chance does not choose');
  for (const { name, room } of rooms) if (room.window) assert.ok(room.window[0] >= 0 && room.window[0] < room.window[1] && room.window[1] <= 1, name);
});

test('nobody sits in a closed shop', () => { assert.ok(people.length > 5); assert.deepEqual(people.filter((n) => !(n in CLOSED)), []); assert.ok(Object.values(CLOSED).every((n) => !people.includes(n))); });

// ---- what pack_rooms.py wrote ----
const dir = [process.env.DATA_DIR, `${ROOT}/web/data`, '/home/user/claude-sandbox/explorations/budapest-skate/web/data'].filter(Boolean).map((d) => `${d}/rooms`).find((d) => fs.existsSync(`${d}/things.json`));
const packed = () => { assert.ok(dir, 'no rooms/things.json: run pipeline/pack_rooms.py'); return JSON.parse(fs.readFileSync(`${dir}/things.json`)); };

test('the table for the shader has a place for every thing and is empty without the sheet', () => {
  const { things: all } = packed(), full = plan(all, 'low', CLOSED), bare = plan(null, 'low', CLOSED); assert.deepEqual(Object.keys(all).sort(), [...drawn].sort(), 'the sheet is older than the models: run pipeline/pack_rooms.py');
  for (const { data } of [full, bare]) assert.ok(data.every(Number.isFinite)); assert.equal(full.data.length, full.w * full.h * 4); assert.ok(bare.h < full.h);
  for (const k of Object.values(TRADE)) { const [first, many, old, more] = full.data.subarray((4 + k) * 4, (4 + k) * 4 + 4); assert.ok(first >= 2 && first + many <= full.h && (more === 0 || (old >= first && old + more <= full.h)), `trade ${k}`); }
});

test('things keep their size: no cell squeezes one to less than three quarters', () => {
  const { things: all } = packed(), small = [];
  for (const { name, room } of rooms) for (const s of SLOTS) { const [cell, , share, off, ...what] = room[s] ?? [1, 0, 0, 0]; if (share && off !== 'fill') for (const n of what.filter(Boolean)) if (all[n].size[0] * 0.75 > cell) small.push(`${name}: ${n} (${all[n].size[0]} m) in ${s} (${cell} m)`); }
  assert.deepEqual(small, []);
});

test('the sheets keep to their budget, and no two things overlap', () => {
  const { sheets, things: all } = packed(), MIPS = 1 + 1 / 4 + 1 / 16, MOST = { high: 4e6, low: 1.5e6 }, FILES = 2e6;
  for (const [name, [w, h]] of Object.entries(sheets)) {
    assert.ok(w * h * MIPS <= MOST[name], `${name}: ${w} x ${h}`); const taken = new Uint8Array(w * h / 16);                                // one byte for each block of 4 x 4 texels
    for (const [n, t] of Object.entries(all)) { const [x, y, a, b] = t[name]; assert.ok([x, y, a, b].every((v) => v % 4 === 0) && x + a <= w && y + b <= h, n); for (let j = y / 4; j < (y + b) / 4; j++) for (let i = x / 4; i < (x + a) / 4; i++) assert.equal(taken[j * w / 4 + i]++, 0, `${n} on ${name}`); }
  }
  assert.ok(['high.webp', 'low.webp', 'things.json'].reduce((s, f) => s + fs.statSync(`${dir}/${f}`).size, 0) < FILES);
});
