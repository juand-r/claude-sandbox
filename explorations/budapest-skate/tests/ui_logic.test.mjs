// The parts of the interface that need no page: the day, the search, the mark, names of keys, focus, repeated requests, settings.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { sun, moments, dateOf, firstOf, clockText, inBudapest, weathers, tone, band } from '../web/src/ui/day.js';
import { fold, search, searchIndex } from '../web/src/ui/names.js';
import { aim, distance } from '../web/src/ui/aim.js';
import { nameOf, keyName, moveKeys, inText } from '../web/src/ui/keys.js';
import { SETS, onGlass } from '../web/src/ui/touch.js';
import { nextBox } from '../web/src/ui/focus.js';
import { shape } from '../web/src/ui/dom.js';
import { Said, tally } from '../web/src/ui/hud.js';
import { NAMES } from '../web/src/ui/start.js';
import { getFile, listen, WAITS } from '../web/src/core/net.js';
import { Settings, CHOICES, ResolutionControl, TIERS, kept } from '../web/src/core/settings.js';
import { BUTTONS, KEYS } from '../web/src/core/input.js';
import { DEG } from '../web/src/core/math.js';

const near = (a, b, by, what) => assert.ok(Math.abs(a - b) <= by, `${what}: ${a} is not ${b} +- ${by}`), at = (h, m) => h + m / 60;

test('sunrise and sunset are those of the almanac for Budapest', () => {
  const summer = sun(172), winter = sun(355);                      // 21 June 4:46 and 20:45 (summer time), 21 December 7:28 and 15:55
  near(summer.rise, at(4, 46), 0.05, 'sunrise in June'); near(summer.set, at(20, 45), 0.05, 'sunset in June');
  near(winter.rise, at(7, 28), 0.05, 'sunrise in December'); near(winter.set, at(15, 55), 0.05, 'sunset in December');
});

test('the hours of the buttons exist on every day and follow each other', () => {
  for (let d = 1; d <= 365; d++) { const m = moments(d); assert.ok(m.dawn < m.noon && m.noon < m.golden && m.golden < m.blue && m.blue < m.night && m.night < 24, `day ${d}: ${JSON.stringify(m)}`); }
});

test('dates and clock', () => {
  assert.equal(dateOf(1), '1 January'); assert.equal(dateOf(60), '1 March'); assert.equal(dateOf(365), '31 December'); assert.equal(firstOf(5), 152);
  assert.equal(clockText(15.5), '15:30'); assert.equal(clockText(0), '0:00'); assert.equal(clockText(23.9999), '23:59'); assert.equal(clockText(24), '0:00');
  for (let m = 0; m < 12; m++) assert.match(dateOf(firstOf(m)), /^1 /);
});

test('now in Budapest: summer time, winter time, another day than in Greenwich, leap day', () => {
  assert.deepEqual(inBudapest(new Date('2026-07-01T10:30:00Z')), { day: 182, hour: 12.5 });
  assert.deepEqual(inBudapest(new Date('2026-12-23T23:15:00Z')), { day: 358, hour: 0.25 });
  assert.deepEqual(inBudapest(new Date('2028-02-29T11:00:00Z')), { day: 59, hour: 12 });
  assert.equal(inBudapest(new Date('2028-12-31T12:00:00Z')).day, 365);
});

test('weather: known kinds in the order of the bar, unknown ones last under their own name', () => {
  assert.deepEqual(weathers({ snow: 0, sandstorm: 0, clear: 0, broken: 0, rain: 0 }), [['clear', 'clear'], ['broken', 'cloudy'], ['rain', 'rain'], ['snow', 'snow'], ['sandstorm', 'sandstorm']]);
});

test('colours of the sky: dark at night, red at the horizon', () => {
  const [night, dusk, day] = [-20, -0.8, 50].map(tone); assert.ok(Math.max(...night) < 100 && dusk[0] > dusk[2] + 80 && Math.min(...day) > 190); assert.match(band(172), /^linear-gradient\(90deg, rgb/);
});

test('search: accents, capitals and the kind of road do not matter', () => {
  const list = ['Andrássy út', 'Váci utca', 'Váci út', 'Örs vezér tere', 'Hősök tere', 'Őrház utca', 'Szent István körút', 'Kis-Sváb-hegy', 'Szent Gellért tér', 'Vaci Gate'].map((name) => ({ name })), i = searchIndex([...list, { name: 'Hősök tere', also: ["Heroes' Square"], weight: 0.4 }]);
  const first = (q) => search(i, q)[0]?.name;
  assert.equal(first('andrassy'), 'Andrássy út'); assert.equal(first('ANDRÁSSY'), 'Andrássy út'); assert.equal(first('vaci ut'), 'Váci út'); assert.equal(first('hosok'), 'Hősök tere'); assert.equal(first('heroes'), 'Hősök tere');
  assert.equal(first('ors'), 'Örs vezér tere'); assert.equal(first('istvan korut'), 'Szent István körút'); assert.equal(first('svab hegy'), 'Kis-Sváb-hegy'); assert.equal(first('gellert szent'), 'Szent Gellért tér');
  assert.deepEqual(search(i, '  '), []); assert.deepEqual(search(i, 'zzz'), []); assert.equal(fold('ŐŰőű Éva-köz 6.'), 'ouou eva koz 6');
});

test('the mark: straight ahead in the middle, to the side on the border, behind at the side and never in the middle', () => {
  const cam = { pos: [0, 0, 0], forward: [0, 0, -1], right: [1, 0, 0], up: [0, 1, 0], fov: 60 * DEG }, e = { l: 40, t: 40, r: 40, b: 100 }, see = (...p) => aim(cam, p, 1000, 600, e);
  const a = see(0, 0, -50); assert.deepEqual([a.x, a.y, a.inside, a.away], [500, 300, true, 50]);
  const right = see(100, 0, -5); assert.ok(!right.inside && Math.abs(right.x - 960) < 1e-6 && Math.abs(right.turn - Math.PI / 2) < 0.7);
  const left = see(-100, 0, 1); assert.ok(!left.inside && Math.abs(left.x - 40) < 1e-6 && left.turn < 0);
  const back = see(0, 5, 80); assert.ok(!back.inside && back.x === 960 && back.y > 300 && back.turn > Math.PI / 2, 'behind: turn by the right'); assert.equal(see(-60, 0, 40).x, 40, 'behind on the left');
  const kept = {}; for (const x of [30, 6, -6, 3, -12]) assert.equal(aim(cam, [x, 0, 90], 1000, 600, e, kept).x, 960, 'straight behind it keeps its side'); assert.equal(aim(cam, [-30, 0, 90], 1000, 600, e, kept).x, 40);
  for (let i = 0; i < 400; i++) { const t = i / 400 * 2 * Math.PI, p = see(Math.sin(t) * 90, 30 * Math.sin(5 * t), -Math.cos(t) * 90); assert.ok(p.x >= 40 - 1e-6 && p.x <= 960 + 1e-6 && p.y >= 40 - 1e-6 && p.y <= 500 + 1e-6 && Number.isFinite(p.turn), `angle ${t}`); }
  assert.equal(distance(7.4), '7 m'); assert.equal(distance(347), '350 m'); assert.equal(distance(2345), '2.3 km');
});

test('names of keys come from the tables of the input', () => {
  assert.equal(nameOf('jump', 'keyboard'), 'Space'); assert.equal(nameOf('jump', 'pad'), 'A'); assert.equal(nameOf('jump', 'pad', { pad: 'DualSense Wireless Controller' }), 'Cross'); assert.equal(nameOf('grind', 'touch'), 'Slide');
  const french = new Map([['KeyW', 'z'], ['KeyA', 'q'], ['KeyS', 's'], ['KeyD', 'd']]); assert.deepEqual(moveKeys(french), ['Z', 'Q', 'S', 'D']); assert.deepEqual(moveKeys(), ['W', 'A', 'S', 'D']); assert.equal(keyName('KeyW', french), 'Z');
  for (const b of BUTTONS) if (b !== 'brake') assert.ok(nameOf(b, 'keyboard'), `no key for ${b}`);
});

test('no key of the game is one of those that make a letter a command of the browser: Ctrl and W close the tab', () => {
  assert.deepEqual(Object.keys(KEYS).filter((c) => /^(Control|Alt|Meta)/.test(c)), []); assert.ok(KEYS.KeyQ.includes('down') && KEYS.KeyC.includes('down'));
});

test('texts name keys that are there: in the simple mode the one trick key, also on a phone', () => {
  const words = ['move', 'jump', 'trick', 'grab', 'grind', 'sprint'];
  for (const simple of [true, false]) for (const b of words.slice(1)) assert.ok(SETS[simple ? 'simple' : 'advanced'].some(([n]) => nameOf(n, 'touch') === inText(b, 'touch', { simple })), `no button for ${b}`);
  assert.deepEqual(words.map((b) => inText(b, 'keyboard', { simple: true })), ['W', 'Space', 'K', 'K', 'K', 'Shift']); assert.deepEqual(words.map((b) => inText(b, 'keyboard')), ['W', 'Space', 'K', 'J', 'L', 'Shift']);
  assert.equal(inText('move', 'pad'), 'the left stick forward'); assert.equal(inText('move', 'touch'), 'your left thumb forward'); assert.equal(inText('move', 'keyboard', { map: new Map([['KeyW', 'z']]) }), 'Z'); assert.throws(() => inText('fire', 'pad'), /fire/);
});

test('focus moves to what lies ahead', () => {
  const b = (x, y, w = 100, h = 30) => ({ left: x, top: y, right: x + w, bottom: y + h }), rows = [b(0, 0), b(0, 40), b(0, 80), b(200, 0), b(200, 80, 300)];
  assert.equal(nextBox(rows, 0, [0, 1]), 1); assert.equal(nextBox(rows, 2, [0, -1]), 1); assert.equal(nextBox(rows, 0, [1, 0]), 3); assert.equal(nextBox(rows, 4, [-1, 0]), 2); assert.equal(nextBox(rows, 0, [0, -1]), -1); assert.equal(nextBox(rows, 0, [-1, 0]), -1);
});

test('files: three more tries after 0.5, 1.5 and 4 seconds, and everybody hears of it', async () => {
  const heard = [], waited = []; listen((e) => heard.push(e.what)); const wait = async (s) => { waited.push(s); };
  let n = 0; const flaky = async () => (++n < 3 ? { ok: false, status: 503 } : new Response('abc', { headers: { 'content-length': '3' } }));
  assert.equal(await getFile('a.bin', (r) => r.text(), { get: flaky, wait }), 'abc'); assert.deepEqual(waited, WAITS.slice(0, 2)); assert.deepEqual(heard, ['again', 'again', 'here']);
  heard.length = waited.length = 0; let asked = 0;
  await assert.rejects(getFile('b.bin', undefined, { get: async () => { asked++; throw new TypeError('no connection'); }, wait }), /b\.bin did not arrive: no connection/);
  assert.equal(asked, 4); assert.deepEqual(waited, [0.5, 1.5, 4]); assert.deepEqual(heard, ['again', 'again', 'again', 'lost']);
  let half = 0; const torn = async () => ({ ok: true, headers: new Headers(), arrayBuffer: async () => { if (!half++) throw new Error('cut off'); return new ArrayBuffer(4); } });
  assert.equal((await getFile('c.bin', undefined, { get: torn, wait })).byteLength, 4, 'a file that is cut off is asked for again');
});

test('every part of the game loads its files with getFile', () => {
  const root = new URL('../web/src/', import.meta.url).pathname, bad = [];
  (function walk(dir) { for (const f of fs.readdirSync(dir, { withFileTypes: true })) { const p = path.join(dir, f.name); if (f.isDirectory()) walk(p); else if (f.name.endsWith('.js') && !p.endsWith('core/net.js') && /(^|[^.\w])fetch\(/m.test(fs.readFileSync(p, 'utf8').replace(/^\s*(async )?fetch\([^)]*\)\s*\{/gm, ''))) bad.push(path.relative(root, p)); } })(root);
  assert.deepEqual(bad, [], 'use getFile(url, (r) => r.json()) from core/net.js, it asks again when the connection fails');
});

// A game with only what the settings touch.
function game(storage) {
  const said = [], g = { guess: 'medium', mode: 'play', cam: {}, input: {}, handlers: {}, skate: { simple: true }, renderer: { control: new ResolutionControl('medium'), W: 5, tiers: [], setTier(t) { this.tiers.push(t); } }, on(n, f) { (this.handlers[n] ??= []).push(f); }, emit(n, d) { said.push([n, d]); for (const f of this.handlers[n] ?? []) f(d); }, redraw() {} };
  g.save = { kept: {}, set(k, v) { this.kept[k] = v; } }; globalThis.localStorage = storage; globalThis.matchMedia = () => ({ matches: true }); g.settings = new Settings(g); g.said = said; return g;
}

test('settings: values are checked, kept, told and applied', () => {
  const g = game({ getItem: () => JSON.stringify({ quality: 'best', fov: 70, text: 9, tricks: 'advanced', old: 1 }) }), s = g.settings;
  assert.deepEqual([s.get('quality'), s.get('fov'), s.get('text'), s.get('tricks')], ['auto', 70, 1, 'advanced'], 'values that are not allowed are dropped'); assert.equal(s.tier, 'medium');
  s.apply(); assert.equal(g.skate.simple, false); assert.equal(g.cam.fov, undefined, 'while skating the camera is not touched');
  g.mode = 'explore'; g.emit('mode', { mode: 'explore' }); assert.equal(g.cam.fov, 70 * DEG);
  s.set('quality', 'low'); assert.deepEqual(g.renderer.tiers, ['low']); assert.equal(g.save.kept.settings.quality, 'low'); assert.deepEqual(g.said.at(-1), ['setting', { key: 'quality', value: 'low' }]);
  assert.throws(() => s.set('fov', 200)); assert.throws(() => s.set('colour', 1)); assert.throws(() => s.get('colour')); assert.equal(s.calm, true, 'follows the system');
  s.set('motion', 'full'); assert.equal(s.calm, false);
  g.save.kept = {}; g.emit('save', { what: 'cleared' }); assert.equal(g.save.kept.settings.fov, 70, 'a new game keeps the settings');
});

test('settings: refused or damaged storage gives the first values', () => {
  const first = Object.fromEntries(Object.entries(CHOICES).map(([k, [v]]) => [k, v]));
  globalThis.localStorage = { getItem() { throw new Error('refused'); } }; assert.deepEqual(kept(), first);
  globalThis.localStorage = { getItem: () => '{broken' }; assert.deepEqual(kept(), first); globalThis.localStorage = undefined; assert.deepEqual(kept(), first);
});

test('resolution: the limit of the player holds at every quality level', () => {
  const c = new ResolutionControl('high'); c.limit(0.6); assert.ok(c.scale <= 0.6); c.setTier('ultra'); assert.equal(c.max, 0.6); assert.ok(c.min <= c.max); c.limit(0.4); assert.deepEqual([c.min, c.max, c.scale], [0.4, 0.4, 0.4]); c.limit(1); assert.equal(c.max, TIERS.ultra.scale[0]);
});

test('layout: the room is counted in letters, with the size of letters that the page really uses', () => {
  const css = fs.readFileSync(path.join(import.meta.dirname, '../web/index.html'), 'utf8'), [, least, w, h, most] = /font-size: calc\(clamp\(([\d.]+)em, ([\d.]+)vw \+ ([\d.]+)vh, ([\d.]+)em\)/.exec(css).map(Number);
  const at = (width, height, text = 1) => { const rem = text * Math.min(most * 16, Math.max(least * 16, width / 100 * w + height / 100 * h)); return shape(width / rem, height / rem).join(' '); };
  assert.equal(at(1920, 1080), ''); assert.equal(at(1280, 720), ''); assert.equal(at(3840, 2160), '');
  assert.equal(at(1280, 720, 1.3), 'narrow'); assert.equal(at(1280, 720, 1.6), 'narrow flat');                        // with the largest letters a laptop has as much room as a phone held across
  assert.equal(at(820, 1180), 'narrow upright'); assert.equal(at(1180, 820), 'narrow');
  assert.equal(at(390, 844), 'narrow upright tall'); assert.equal(at(390, 844, 1.3), 'narrow upright tall slim'); assert.equal(at(844, 390), 'narrow flat'); assert.equal(at(844, 390, 1.3), 'narrow flat tight');
});

test('loading line: every part of the game has a word for the player', () => {
  const src = path.join(import.meta.dirname, '../web/src'), list = fs.readFileSync(path.join(src, 'features.js'), 'utf8'), parts = /FEATURES = \[([^\]]+)\]/.exec(list)[1].split(',').map((c) => c.trim());
  for (const part of parts) {
    const file = new RegExp(`import \\{[^}]*\\b${part}\\b[^}]*\\} from '([^']+)'`).exec(list)[1], name = new RegExp(`class ${part}\\b[\\s\\S]*?\\bname = '([^']+)'`).exec(fs.readFileSync(path.join(src, file), 'utf8'))[1];
    assert.ok(NAMES[name], `${part} is called "${name}" and has no word in ui/start.js`);
  }
});

test('the count of a task says what is counted; one single thing is not counted; in a race it is the rival who counts', () => {
  assert.equal(tally({ kind: 'go', count: 0, total: 1 }), ''); assert.equal(tally({ kind: 'collect', count: 3, total: 8, unit: 'blots' }), '3 of 8 blots'); assert.equal(tally({ kind: 'slide', count: 6, total: 12, unit: 'm' }), '6 of 12 m');
  assert.equal(tally({ kind: 'tricks', count: 1480, total: 2500 }), '1\u202f480 of 2\u202f500'); assert.equal(tally({ kind: 'paint', count: 71, total: 100 }), '71 % painted'); assert.equal(tally({ kind: 'enemy', count: 35, total: 100 }), '35 % full of colour');
  assert.equal(tally({ kind: 'race', count: 0, total: 0, rival: { name: 'The tram', rest: 1394 } }), 'The tram: 1.4 km to go');
});

test('spoken lines: a new one shortens the old one, a patient one waits, and a line that is no longer true goes', () => {
  const el = { shown: '', hidden: true, append() {}, setAttribute() {} }; globalThis.document = { createElement: () => el };
  try {
    const said = new Said(), run = (s) => { for (let t = 0; t < s; t += 0.1) said.update(0.1); };
    said.say('one', 6); run(1); said.say('two', 4); run(1); assert.equal(el.shown, 'one'); run(1); assert.equal(el.shown, 'two');
    said.say('three', 4, true); run(2); assert.equal(el.shown, 'two'); run(2); assert.equal(el.shown, 'three');
    said.say('roll', 4); said.drop('roll'); run(3); assert.equal(el.shown, 'three'); said.drop('three'); run(0.2); assert.equal(el.hidden, true);
  } finally { delete globalThis.document; }
});

test('hints and help call the buttons on the glass by the words that stand on them', () => {
  assert.deepEqual(onGlass('sprint', ['walk']), ['Run']); assert.deepEqual(onGlass('sprint', ['walk', 'fly']), ['Run', 'Fast']); assert.deepEqual(onGlass('fly', ['fly']), ['Walk']); assert.deepEqual(onGlass('jump', ['simple', 'walk']), ['Jump']); assert.deepEqual(onGlass('camera', ['walk']), []);
});
