// How much the packed textures of the running game differ from the plain ones, for each way of packing (core/compress.js) and each kind of picture; and whether the browser reports an error.
//   node tests/packing.page.mjs [--only etc] [--tier low] [--webkit]
// Every texture that the game packs is read back as the shaders see it and compared with its source.  Errors in steps of 255: the mean one (root of the mean square) of the colours and of the fourth channel, and the one that a number in a thousand exceeds.
import { args, open } from '../tools/shot.mjs';
import { openWebkit } from '../tools/webkit.mjs';

const a = args(process.argv.slice(2)), LIMIT = { bc7: 3.5, bc7raw: 17, bc7shore: 4, bc5: 3.5, bc5ba: 3 };        // largest mean error that passes; bc7shore: 3.7 in WebKit, whose decoder of WebP gives other pictures; bc7raw: where three surfaces meet in one block, a line through them is a poor guess
const DRAWN = { 'world/facade/room_sheet.js': 6.5 };                  // small drawn things with hard edges: 5.4 and 5.6 are no fault, a shop window with either packing has no blocks and no fringes beside the plain one

function spy() {
  window.packed = []; window.glErrors = []; window.packSpy = import(new URL('src/core/compress.js', location.href)).then(({ Compressor }) => {
    const { layer } = Compressor.prototype, LOOK = 'uniform highp sampler2D tFlat; uniform highp sampler2DArray tMany; uniform int uLayer, uLevel, uRaw; layout(location = 0) out vec4 o; void main() { ivec2 p = ivec2(gl_FragCoord.xy); vec4 c = uLayer < 0 ? texelFetch(tFlat, p, uLevel) : texelFetch(tMany, ivec3(p, uLayer), uLevel); if (uRaw == 0) c.rgb = mix(12.92 * c.rgb, 1.055 * pow(max(c.rgb, 0.0031), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c.rgb)); o = c; }';
    const VS = 'void main() { gl_Position = vec4(vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)) * 2.0 - 1.0, 0.5, 1.0); }'; let prog = null;
    Compressor.prototype.layer = function (kind, src, dst, k, skip = 0) {
      const { gpu } = this, gl = gpu.gl, t0 = performance.now(); let e; while ((e = gl.getError())) window.glErrors.push('before ' + kind + ' 0x' + e.toString(16));
      layer.call(this, kind, src, dst, k, skip); gl.finish(); const ms = performance.now() - t0; while ((e = gl.getError())) window.glErrors.push(kind + ' 0x' + e.toString(16));
      const where = new Error().stack.split('\n').map((s) => /src\/(\S+?):\d+/.exec(s)?.[1]).find((s) => s && s !== 'core/compress.js'); if (window.packed.filter((p) => p.kind === kind && p.where === where).length > 11) return;
      prog ??= gpu.program('packLook', VS, LOOK); const w = Math.min(dst.w, src.w >> skip), h = Math.min(dst.h, src.h >> skip), t = gpu.texture({ format: gl.RGBA8, w, h }), fb = gpu.target([t]), shore = kind === 'bc7shore';
      const read = (tex, layer, level) => { const u = gpu.use(prog); gpu.bindTarget(fb, w, h); gpu.bind(layer < 0 ? 0 : 1, tex); gl.uniform1i(u.tFlat, 0); gl.uniform1i(u.tMany, 1); gl.uniform1i(u.uLayer, layer); gl.uniform1i(u.uLevel, level); gl.uniform1i(u.uRaw, kind === 'bc7' ? 0 : 1); gpu.fullscreen(); const p = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, p); return p; };
      const x = read(src, -1, skip), y = read(dst, k ?? -1, 0), from = kind === 'bc5ba' ? 2 : 0, n = kind.startsWith('bc5') ? 2 : 4, many = new Uint32Array(256); let sum = 0, fourth = 0;
      for (let i = 0; i < x.length; i += 4) for (let c = 0; c < n; c++) { let v = x[i + from + c]; if (shore && c === 3 && v > 0) v = 0.25 * 255 + 0.75 * v; const d = Math.abs(v - y[i + c]); if (c < 3) sum += d * d; else fourth += d * d; many[Math.round(d)]++; }
      let rest = w * h * n / 1000, top = 255; while (top > 0 && (rest -= many[top]) > 0) top--;
      window.packed.push({ kind, where, side: `${w}x${h}`, square: sum / (w * h * Math.min(n, 3)), fourth: fourth / (w * h), top, ms }); gl.deleteFramebuffer(fb); gpu.free(t); gl.activeTexture(gl.TEXTURE0); while (gl.getError());
    };
  });
}

let bad = 0; const rows = new Map(), names = a.only ? [a.only] : ['bc', 'etc'];
for (const name of names) {
  const g = await (a.webkit ? openWebkit : open)({ size: '640x480', tier: a.tier ?? 'low', query: 'compress=' + name, quiet: true, before: spy });
  try {
    await g.page.evaluate(() => window.game.pose({ at: [1560.4, 106.4, -1002.6], look: '136,3', hour: 22, frames: 2 }));
    const { list, errors, chosen } = await g.page.evaluate(() => ({ list: window.packed, errors: window.glErrors, chosen: window.game.gpu.packing }));
    console.log(`${name}: the game says "${chosen}"; ${errors.length ? 'errors: ' + [...new Set(errors)].join(', ') : 'no error of WebGL'}`); if (chosen !== name || errors.length) bad++;
    for (const p of list) { const k = `${p.kind.padEnd(9)} ${p.where.padEnd(24)} ${p.side}`, r = rows.get(k) ?? {}, o = (r[name] ??= { n: 0, square: 0, fourth: 0, top: 0, ms: 0 }); o.n++; o.square += p.square; o.fourth += p.fourth; o.top = Math.max(o.top, p.top); o.ms += p.ms; rows.set(k, r); }
  } finally { await g.close(); }
}
console.log(' '.repeat(52) + names.map((n) => n.padStart(8) + '  fourth  1 in 1000    ms').join(''));
for (const [k, r] of rows) {
  console.log(k.padEnd(52) + names.map((n) => { const o = r[n]; if (!o) return ' '.repeat(33); const e = Math.sqrt(o.square / o.n); const [kind, where] = k.split(/ +/); if (e > (DRAWN[where] ?? LIMIT[kind])) bad++; return `${e.toFixed(2).padStart(8)}${(k.startsWith('bc7') ? Math.sqrt(o.fourth / o.n).toFixed(2) : '').padStart(8)}${String(o.top).padStart(11)}${(o.ms / o.n).toFixed(0).padStart(6)}`; }).join(' '));
}
if (bad) { console.error(`${bad} things are wrong`); process.exitCode = 1; }
