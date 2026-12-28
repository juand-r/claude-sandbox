// Every kind of place that the pipeline knows has one trade, so that every shop window can be furnished.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { TRADES, TRADE } from '../web/src/world/facade/trades.js';

const WINDOWLESS = ['church', 'bath'];                             // kinds of places without a shop window
const source = fs.readFileSync(new URL('../pipeline/objects_places.py', import.meta.url), 'utf8');
const kinds = [...source.slice(source.indexOf('KINDS = {'), source.indexOf('\n}', source.indexOf('KINDS = {'))).matchAll(/^ {4}"(\w+)": \(/gm)].map((m) => m[1]);

test('every kind of place with a window has exactly one trade', () => {
  assert.ok(kinds.length > 50, `only ${kinds.length} kinds found in objects_places.py`);
  const given = Object.values(TRADES).flat(); assert.equal(new Set(given).size, given.length, 'a kind has two trades');
  assert.deepEqual([...given, ...WINDOWLESS].sort(), [...kinds].sort());
});

test('the number of a trade fits into one byte and "empty" is 0', () => { assert.equal(TRADE.empty, 0); assert.ok(Object.keys(TRADES).length < 256); });
