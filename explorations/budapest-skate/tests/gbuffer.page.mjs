// Writes a surface of every shading model, with four values of `bare`, through writeSurface and reads it back through readSurface, on the real targets.
//   node tests/gbuffer.page.mjs
import assert from 'node:assert/strict';
import { open } from '../tools/shot.mjs';

const g = await open({ size: '320x180', tier: 'low', quiet: true });
try {
  const got = await g.page.evaluate(async () => {
    const { COMMON, GBUFFER_OUT, GBUFFER_IN, MODEL } = await import('./src/core/glsl.js'), { FULLSCREEN_VS } = await import('./src/core/gl.js'), { gpu } = window.game, gl = gpu.gl, names = Object.keys(MODEL), n = names.length, h = 4;
    const near = { filter: gl.NEAREST }, t = (format) => gpu.texture({ format, w: n, h, ...near }), G = [t(gl.RGBA8), t(gl.RGB10_A2), t(gl.RGBA8), t(gpu.hdrFormat)], D = t(gl.DEPTH_COMPONENT32F), out = [t(gl.RGBA8), t(gl.RGBA8)];
    const put = gpu.program('testPut', FULLSCREEN_VS, `${COMMON}${GBUFFER_OUT} in vec2 vUv; void main() { Surface s = surface(); s.model = int(gl_FragCoord.x); s.bare = floor(gl_FragCoord.y) / 3.0; s.rough = 0.25; s.sky = 0.5; s.albedo = vec3(0.1, 0.4, 0.9); writeSurface(s); }`);
    const get = gpu.program('testGet', FULLSCREEN_VS, `${COMMON}${GBUFFER_IN} in vec2 vUv; layout(location = 0) out vec4 o; layout(location = 1) out vec4 p; void main() { Surface s = readSurface(ivec2(gl_FragCoord.xy)); o = vec4(float(s.model) / 255.0, s.rough, s.sky, s.albedo.g); p = vec4(s.bare); }`);
    await gpu.allReady();
    gl.disable(gl.BLEND); gpu.depthTest(false, false);
    gpu.bindTarget(gpu.target(G, D), n, h); gpu.use(put); gpu.fullscreen();
    gpu.bindTarget(gpu.target(out), n, h); const u = gpu.use(get); G.forEach((x, i) => { gpu.bind(1 + i, x); if (u['tG' + i]) gl.uniform1i(u['tG' + i], 1 + i); }); gpu.fullscreen();
    const read = (k) => { const px = new Uint8Array(n * h * 4); gl.readBuffer(gl.COLOR_ATTACHMENT0 + k); gl.readPixels(0, 0, n, h, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; }, px = read(0), more = read(1); gl.readBuffer(gl.COLOR_ATTACHMENT0);
    return Array.from({ length: n * h }, (_, i) => ({ name: names[i % n], want: MODEL[names[i % n]], model: px[i * 4], rough: px[i * 4 + 1] / 255, sky: px[i * 4 + 2] / 255, green: px[i * 4 + 3] / 255, bare: more[i * 4] / 255, wantBare: Math.floor(i / n) / 3 }));
  });
  for (const x of got) {
    assert.equal(x.model, x.want, `${x.name} comes back as model ${x.model}`); assert.ok(Math.abs(x.bare - x.wantBare) < 0.02, `bare ${x.wantBare} comes back as ${x.bare}`);
    assert.ok(Math.abs(x.rough - 0.25) < 0.01 && Math.abs(x.sky - 0.5) < 0.01 && Math.abs(x.green - 0.4) < 0.01, JSON.stringify(x));
  }
  assert.deepEqual(g.errors, []);
  console.log(`PASS: ${got.length} surfaces of all shading models come back unchanged`);
} finally { await g.close(); }
