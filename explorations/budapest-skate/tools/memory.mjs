// Lists what the running game holds in memory, by the part that asked for it: textures, buffers, canvases, pictures and sounds in the browser, arrays of the game, heaps of the page and of its workers.
//   node tools/memory.mjs [--at x,y,z --look yaw,pitch --hour 15] [--tier low] [--size 1366x1024] [--query compress=etc] [--least 0.5] [--webkit]
// The size of the window counts, because the pictures that are drawn into have its size.  The software renderer takes textures unpacked; ?compress= says what a graphics chip would do (core/compress.js):
// bc a desktop computer, etc an iPad or a phone, none nothing.  --least: megabytes below which a line is left out.  --webkit: in WebKit, without the heaps.
import fs from 'node:fs';
import { args, open } from './shot.mjs';
import { openWebkit } from './webkit.mjs';

// ---- in the page, before the game ----
// Keeps a list of everything that is made: window.made, a map from the thing to { kind, what, size, where }.
export function record() {
  const made = window.made = new Map(), P = WebGL2RenderingContext.prototype, bound = new Map(), BINDING = { 0x8892: 0x8894, 0x8893: 0x8895, 0x8A11: 0x8A28, 0x88EB: 0x88ED, 0x88EC: 0x88EF, 0x8F36: 0x8F36, 0x8F37: 0x8F37 };
  const BITS = {                                                   // of a texel, by the number of the format
    0x8229: 8, 0x8232: 8, 0x8F94: 8, 0x822B: 16, 0x8238: 16, 0x8F95: 16, 0x8D62: 16, 0x8056: 16, 0x8057: 16, 0x822D: 16, 0x8234: 16, 0x81A5: 16, 0x8058: 32, 0x8C43: 32, 0x8059: 32, 0x8C3A: 32, 0x822F: 32, 0x822E: 32, 0x8230: 64, 0x8236: 32, 0x823A: 32, 0x81A6: 32, 0x8CAC: 32, 0x8D7C: 32, 0x8F97: 32, 0x8051: 32,
    0x823C: 64, 0x881A: 64, 0x8D76: 64, 0x8814: 128, 0x8D70: 128,
    0x8E8C: 8, 0x8E8D: 8, 0x8DBD: 8, 0x8DBB: 4, 0x93B0: 8, 0x93D0: 8, 0x9270: 4, 0x9272: 8, 0x9274: 4, 0x9275: 4, 0x9278: 8, 0x9279: 8,      // BC7, BC5, BC4, ASTC 4x4, EAC, ETC2
  };
  const NAMES = { 0x8E8C: 'BC7', 0x8E8D: 'BC7 sRGB', 0x8DBD: 'BC5', 0x8DBB: 'BC4', 0x93B0: 'ASTC', 0x93D0: 'ASTC sRGB', 0x9270: 'EAC R11', 0x9272: 'EAC RG11', 0x9274: 'ETC2', 0x9275: 'ETC2 sRGB', 0x9278: 'ETC2 RGBA', 0x9279: 'ETC2 sRGBA' };
  const name = (f) => NAMES[f] ?? Object.getOwnPropertyNames(WebGL2RenderingContext).find((k) => WebGL2RenderingContext[k] === f && /^(R|RG|RGB|RGBA|SRGB|DEPTH)\d/.test(k) || WebGL2RenderingContext[k] === f && /^DEPTH_COMPONENT\d/.test(k)) ?? '0x' + f.toString(16);
  const where = () => { const l = new Error().stack.split('\n').map((s) => /\/src\/(\S+?):(\d+):\d+/.exec(s)).filter((m) => m && m[1] !== 'core/gl.js'); return l.length ? `${l[0][1]}:${l[0][2]}` : '?'; };
  const wrap = (o, key, after) => { const old = o[key]; o[key] = function (...a) { const r = old.apply(this, a); after.call(this, a, r); return r; }; };
  wrap(P, 'bindTexture', (a) => bound.set(a[0], a[1]));
  for (const [key, flat] of [['texStorage2D', true], ['texStorage3D', false]]) wrap(P, key, function ([target, levels, format, w, h, d = 1]) {
    if (!BITS[format]) throw new Error('tools/memory.mjs does not know the format 0x' + format.toString(16));
    let texels = 0; const block = NAMES[format] ? 4 : 1, up = (v) => Math.ceil(v / block) * block; for (let l = 0; l < levels; l++) texels += up(Math.max(1, w >> l)) * up(Math.max(1, h >> l)) * (target === 0x806F ? Math.max(1, d >> l) : d);
    const sides = target === 0x8513 ? 6 : 1; made.set(bound.get(target), { kind: 'texture', what: `${name(format)} ${w}x${h}${flat ? '' : 'x' + d}${sides > 1 ? ' cube' : ''}${levels > 1 ? ', smaller ones' : ''}`, size: texels * sides * BITS[format] / 8, where: where() });
  });
  wrap(P, 'bufferData', function ([target, v]) { const b = this.getParameter(BINDING[target]), old = made.get(b); made.set(b, { kind: 'buffer', what: target === 0x8893 ? 'corner numbers' : target === 0x8A11 ? 'uniforms' : 'data', size: typeof v === 'number' ? v : v?.byteLength ?? 0, where: old?.where ?? where() }); });
  for (const key of ['deleteTexture', 'deleteBuffer']) wrap(P, key, (a) => made.delete(a[0]));
  const old = globalThis.createImageBitmap; globalThis.createImageBitmap = async (...a) => { const at = where(), b = await old(...a); made.set(b, { kind: 'picture', what: `${b.width}x${b.height}`, size: b.width * b.height * 4, where: at }); const { close } = b; b.close = function () { made.delete(b); return close.call(b); }; return b; };
  const sound = (b, at) => made.set(b, { kind: 'sound', what: `${b.numberOfChannels} x ${b.duration.toFixed(1)} s`, size: b.length * b.numberOfChannels * 4, where: at }), A = globalThis.BaseAudioContext?.prototype;
  if (A) { wrap(A, 'createBuffer', (a, b) => sound(b, where())); const { decodeAudioData } = A; A.decodeAudioData = async function (...a) { const at = where(), b = await decodeAudioData.apply(this, a); sound(b, at); return b; }; }
  const canvas = (c, at) => made.set(c, { kind: 'canvas', where: at, get what() { return `${c.width}x${c.height}`; }, get size() { return c.width * c.height * 4; } });       // the size of a canvas may change later
  wrap(Document.prototype, 'createElement', (a, e) => { if (e instanceof HTMLCanvasElement) canvas(e, where()); });
  const Off = globalThis.OffscreenCanvas; if (Off) globalThis.OffscreenCanvas = class extends Off { constructor(...a) { super(...a); canvas(this, where()); } };
  addEventListener('DOMContentLoaded', () => { const c = document.getElementById('view'); made.set(c, { kind: 'canvas', where: 'the picture, two times', get what() { return `${c.width}x${c.height}`; }, get size() { return c.width * c.height * 8; } }); });       // one is drawn, one is shown
}

// ---- in the page, when the game runs ----
// -> [{ kind, what, size, where }], equal ones added up as `n`
export function table() {
  const rows = new Map(), put = (r) => { const k = `${r.kind} ${r.where} ${r.what}`, o = rows.get(k); if (o) { o.n++; o.size += r.size; } else rows.set(k, { kind: r.kind, what: r.what, where: r.where, size: r.size, n: 1 }); };
  for (const r of window.made.values()) put(r);
  // arrays that can be reached from the game: each belongs to the shortest way to it
  const seen = new Set(), queue = [[window.game, []]], arrays = new Map();
  for (const [o, way] of queue) {
    const next = (v, key) => { if (v === null || typeof v !== 'object' && typeof v !== 'function' || seen.has(v) || v instanceof Node || v === window) return; seen.add(v); queue.push([v, way.length < 2 ? [...way, key] : way]); };
    if (o instanceof ArrayBuffer) { const k = way.join('.'); arrays.set(k, (arrays.get(k) ?? 0) + o.byteLength); continue; }
    if (ArrayBuffer.isView(o)) { next(o.buffer, way.at(-1)); continue; }
    if (o instanceof Map) { for (const [k, v] of o) { next(k, 'keys'); next(v, 'values'); } } else if (o instanceof Set) for (const v of o) next(v, 'values');
    for (const k of Reflect.ownKeys(o)) { const d = Object.getOwnPropertyDescriptor(o, k); if (d && 'value' in d) next(d.value, String(k)); }
  }
  for (const [where, size] of arrays) put({ kind: 'array', what: '', size, where: 'game.' + where });
  return [...rows.values()].sort((a, b) => b.size - a.size);
}

// ---- Chromium: heaps of the page and of its workers after a collection, megabytes ----
export async function heaps(page) {
  const cdp = await page.context().newCDPSession(page), out = [], mb = (v) => +(v / 1e6).toFixed(1), show = (name, u) => ({ name, objects: mb(u.usedSize), arrays: mb(u.backingStorageSize ?? 0), taken: mb(u.totalSize) });
  await cdp.send('HeapProfiler.enable'); await cdp.send('HeapProfiler.collectGarbage'); out.push(show('page', await cdp.send('Runtime.getHeapUsage')));
  const workers = [], answers = new Map(); let id = 0;
  cdp.on('Target.attachedToTarget', (e) => { if (e.targetInfo.type === 'worker') workers.push(e); }); cdp.on('Target.receivedMessageFromTarget', (e) => { const m = JSON.parse(e.message); answers.get(m.id)?.(m); answers.delete(m.id); });
  const ask = (sessionId, method) => new Promise((ok, no) => { answers.set(++id, (m) => (m.error ? no(new Error(`${method}: ${m.error.message}`)) : ok(m.result))); cdp.send('Target.sendMessageToTarget', { sessionId, message: JSON.stringify({ id, method }) }).catch(no); });
  await cdp.send('Target.setAutoAttach', { autoAttach: true, waitForDebuggerOnStart: false, flatten: false }); await new Promise((r) => setTimeout(r, 300));
  for (const w of workers) { await ask(w.sessionId, 'HeapProfiler.collectGarbage'); out.push(show(w.targetInfo.url.split('/').pop(), await ask(w.sessionId, 'Runtime.getHeapUsage'))); }
  await cdp.detach(); return out;
}

// Several tables one after the other: the sums of one, and the lines that became more from the first to the last.
const KINDS = ['texture', 'buffer', 'canvas', 'picture', 'sound', 'array'], sum = (rows, kind) => rows.filter((r) => r.kind === kind).reduce((s, r) => s + r.size, 0) / 1e6;
export const growth = {
  sums: (rows) => KINDS.map((k) => `${k} ${sum(rows, k).toFixed(1)}`).join(', '),
  print(tables, { least = 0.05 } = {}) {
    const key = (r) => `${r.kind.padEnd(7)} ${r.where} ${/canvas|picture/.test(r.kind) ? r.what : ''}`, of = (rows) => { const m = new Map(); for (const r of rows) m.set(key(r), (m.get(key(r)) ?? 0) + r.size / 1e6); return m; }, all = tables.map(of);
    const names = new Set(all.flatMap((m) => [...m.keys()])), more = [...names].map((n) => [n, all.map((m) => m.get(n) ?? 0)]).filter(([, v]) => v.at(-1) - v[0] > least).sort((a, b) => b[1].at(-1) - b[1][0] - a[1].at(-1) + a[1][0]);
    console.log('what became more, megabytes after each scene:'); for (const [n, v] of more) console.log('  ', n.padEnd(48), v.map((x) => x.toFixed(1)).join(' '));
  },
};

export function report(rows, { least = 0.5 } = {}) {
  console.log(`textures and buffers ${(sum(rows, 'texture') + sum(rows, 'buffer')).toFixed(1)} MB; ${growth.sums(rows)}`);
  for (const r of rows) if (r.size > least * 1e6) console.log((r.size / 1e6).toFixed(2).padStart(7), 'MB', String(r.n).padStart(4), 'x', r.kind.padEnd(7), r.where.padEnd(34), r.what);
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === new URL(import.meta.url).pathname) {
  const a = args(process.argv.slice(2)), o = { size: a.size ?? '1366x1024', tier: a.tier ?? 'low', query: a.query, quiet: true, before: record }, g = await (a.webkit ? openWebkit : open)(o);
  try {
    const stats = await g.page.evaluate((v) => window.game.pose({ ...v, frames: 2 }), { at: a.at ?? '900,140,-300', look: a.look ?? '200,-8', hour: +(a.hour ?? 15) }); console.log(JSON.stringify(stats));
    report(await g.page.evaluate(table), { least: +(a.least ?? 0.5) });
    if (a.webkit) console.log(g.memory()); else for (const h of await heaps(g.page)) console.log(`heap of ${h.name.padEnd(22)} objects ${h.objects} MB, arrays ${h.arrays} MB, taken ${h.taken} MB`);
  } finally { await g.close(); }
}
