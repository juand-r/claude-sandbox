// How much do the edges of the crowns tremble while one flies past?   node tests/leaves.page.mjs [--at x,+h,z --look yaw,pitch --fov 22.65 --speed 25 --out folder]
// The same short flight is drawn several times; only the random dots differ.  What differs between the flights in a pixel, and is new since the last frame, is trembling.
// It is followed along with the leaves from frame to frame and given in levels (0 to 255, root mean square) for the edges (leaf and something else within one pixel), the inside of crowns, and the rest.
// The flight counts as one that has gone on for long: the rule for the first frames after a jump (uLeast in TAA_FS) is left out.
// The normal field of view of 22.65 degrees shows the middle of a picture with 1080 lines in one with 360.  Light that moves through a crown because the eye moves is the same in all flights and does not count.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { args, open } from '../tools/shot.mjs';

const a = args(process.argv.slice(2)), LIMIT = 0.75;               // the rule for leaves must take away at least a quarter of the trembling at the edges
const C = { at: a.at ?? '3000,+30,-2000', look: a.look ?? '60,-8', fov: +(a.fov ?? 22.65), speed: +(a.speed ?? 25), hour: +(a.hour ?? 14), day: +(a.day ?? 170), weather: a.weather ?? 'fair', runs: 3, warm: 14, side: 0.5 };
const g = await open({ size: a.size ?? '640x360', quiet: true, query: 'parts=City,Sky,Trees,Far' });
try {
  await g.page.evaluate((c) => window.game.pose({ at: c.at, look: c.look, hour: c.hour, day: c.day, weather: c.weather, fov: c.fov, frames: 4 }), C);
  const got = await g.page.evaluate(async (c) => {
    const G = window.game, R = G.renderer, { gpu, cam } = G, gl = gpu.gl, W = gl.drawingBufferWidth, H = gl.drawingBufferHeight, N = W * H;
    const { FULLSCREEN_VS } = await import('./src/core/gl.js'), { COMMON, GBUFFER_IN } = await import('./src/core/glsl.js');
    // what: 0 = way of the leaf in this pixel since the last frame (two numbers of 16 bits), 1 = is there leaf, is there something else within one pixel
    const show = gpu.program('testLeaves', FULLSCREEN_VS, `${COMMON}${GBUFFER_IN}
      in vec2 vUv; layout(location = 0) out vec4 o; uniform sampler2D tVelocity; uniform int uWhat;
      void main() {
        ivec2 c = ivec2(vUv * uRes.xy), lim = ivec2(uRes.xy) - 1, bp = c; float best = SKY_DEPTH; bool leaf = false, other = false;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { ivec2 q = clamp(c + ivec2(x, y), ivec2(0), lim); float d = texelFetch(tDepth, q, 0).r; if (readSurface(q).model != MODEL_FOLIAGE) { other = true; continue; } leaf = true; if (NEARER(d, best)) { best = d; bp = q; } }
        if (uWhat == 1) { o = vec4(leaf, other, 0.0, 1.0); return; }
        vec2 v = texelFetch(tVelocity, bp, 0).rg; if (v.x >= 100.0) { vec4 rel = vec4(relPos((vec2(bp) + 0.5) * uRes.zw, best), 1.0), q = uVPPrev * rel, n = uVPNow * rel; v = (n.xy / n.w - q.xy / q.w) * 0.5; }
        vec2 e = floor(clamp(v * 2.0 + 0.5, 0.0, 1.0) * 65535.0); o = vec4(floor(e.x / 256.0), mod(e.x, 256.0), floor(e.y / 256.0), mod(e.y, 256.0)) / 255.0;
      }`);
    await gpu.allReady();
    const read = () => { const p = new Uint8Array(N * 4); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, p); return p; }, light = (p) => Float32Array.from({ length: N }, (_, i) => 0.2126 * p[i * 4] + 0.7152 * p[i * 4 + 1] + 0.0722 * p[i * 4 + 2]);
    const look = (what) => { R.helpers.full(null, W, H, show, (u) => { R.surfaces(u); R.helpers.tex(u, 'tVelocity', 5, R.t.vel); gl.uniform1i(u.uWhat, what); }); return read(); };
    const picture = (p) => { const e = document.createElement('canvas'); e.width = W; e.height = H; const x = e.getContext('2d'), d = x.createImageData(W, H); for (let y = 0; y < H; y++) d.data.set(p.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4); x.putImageData(d, 0, 0); return e.toDataURL('image/png').split(',')[1]; };
    const start = [...cam.pos], turn = cam.yaw + c.side, exposure = G.sky.exposure, out = {}; G.sky.expose = () => exposure;       // the exposure would change with time
    for (const calm of [false, true]) {
      R.calmLeaves = calm; const runs = []; let kind, way, last;
      for (let run = 0; run < c.runs; run++) {
        cam.pos = [...start]; G.time = 100; R.reset = true; R.index = 448 + run * 21; let before;
        for (let i = 0; i <= c.warm; i++) { if (i) R.age = 1e3; cam.pos[0] += Math.sin(turn) * c.speed / 60; cam.pos[2] -= Math.cos(turn) * c.speed / 60; G.frame(1 / 60); if (i === c.warm - 1) before = light(read()); }
        last = read(); runs.push([before, light(last)]); if (!run) { way = look(0); kind = look(1); }
      }
      const mean = [0, 1].map((t) => runs[0][t].map((_, i) => runs.reduce((s, r) => s + r[t][i], 0) / c.runs)), sum = { edge: [0, 0], inside: [0, 0], rest: [0, 0] }, RIM = 10;
      for (let y = RIM; y < H - RIM; y++) for (let x = RIM; x < W - RIM; x++) {
        const i = y * W + x, leaf = kind[i * 4] > 127, part = !leaf ? 'rest' : kind[i * 4 + 1] > 127 ? 'edge' : 'inside', of = (k, size) => ((way[i * 4 + k] * 256 + way[i * 4 + k + 1]) / 65535 - 0.5) / 2 * size;
        const px = Math.round(x - (leaf ? of(0, W) : 0)), py = Math.round(y - (leaf ? of(2, H) : 0)); if (px < 0 || py < 0 || px >= W || py >= H) continue;
        for (const r of runs) sum[part][0] += (r[1][i] - mean[1][i] - r[0][py * W + px] + mean[0][py * W + px]) ** 2 / (c.runs - 1); sum[part][1]++;
      }
      out[calm ? 'calm' : 'plain'] = { ...Object.fromEntries(Object.entries(sum).map(([k, [s, n]]) => [k, +Math.sqrt(s / n).toFixed(2)])), pixels: sum.edge[1], picture: picture(last) };
    }
    return out;
  }, C);
  for (const [k, { picture, ...v }] of Object.entries(got)) { console.log(k.padEnd(6), JSON.stringify(v)); if (a.out) { fs.mkdirSync(a.out, { recursive: true }); fs.writeFileSync(`${a.out}/${k}.png`, Buffer.from(picture, 'base64')); } }
  assert.ok(got.plain.pixels > 2000, 'hardly any edges of crowns in the picture'); assert.ok(got.calm.edge < got.plain.edge * LIMIT, 'the edges of the crowns tremble'); assert.ok(got.calm.inside <= got.plain.inside, 'the inside of the crowns trembles more than before');
  assert.equal(g.errors.length, 0, g.errors.join('\n')); console.log('PASS');
} finally { await g.close(); }
