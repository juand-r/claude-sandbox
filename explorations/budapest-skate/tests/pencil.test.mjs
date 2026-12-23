// The numbers that the processor computes for the drawing: node --test tests/pencil.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
globalThis.WebGL2RenderingContext ??= {};                          // gl.js reads its constants, which this test does not need
const { Pencil } = await import('../web/src/render/pencil.js'), { FRAME } = await import('../web/src/core/glsl.js'), { settled } = await import('../web/src/render/air.js'), { Sky } = await import('../web/src/render/sky.js');

const WRAP = 8192;
const apart = (a, b) => { const d = Math.abs(a - b) % WRAP; return Math.min(d, WRAP - d); };

test('a stroke belongs to a place in the world, wherever the camera is', () => {
  const p = new Pencil({}), point = [1652.37, 112.8, -1234.91], yaw = 0.7;
  const places = [[1650, 106.7, -1230], [1650.13, 106.7, -1229.9], [1399, 180, -1023], [1652.4, 113, -1235]].map((pos) => {
    p.directions({ pos, yaw }); const F = p.frames, out = [];
    for (let i = 0; i < F.length; i += 12) out.push([0, 4].map((o) => F[i + o] * (point[0] - pos[0]) + F[i + o + 1] * (point[1] - pos[1]) + F[i + o + 2] * (point[2] - pos[2]) + F[i + o + 3] + F[i + 8 + o / 4]));
    return out;
  });
  for (const other of places.slice(1)) other.forEach((v, i) => v.forEach((x, k) => assert.ok(apart(x, places[0][i][k]) < 2e-4, `direction ${i}: ${x} and ${places[0][i][k]}`)));
});

test('white paper stands for the light of a sunlit place, or of an open one when no sun comes through', () => {
  const SUN = 3, SKY = 0.5, pencil = new Pencil({ cam: { pos: [0, 106.7, 0] } }), A = FRAME.at;
  const full = (weather, share) => {
    const F = new Float32Array(FRAME.floats); F.fill(SUN, A.uSunCol, A.uSunCol + 3); F.fill(SKY, A.uSH, A.uSH + 3); F[A.uSunDir + 1] = 0.7;
    F.set(Sky.prototype.fog(settled(weather), { share })[1], A.uFog2); return pencil.sunlit(F);
  };
  const clear = full('clear', 0.95), broken = full('broken', 0.3), overcast = full('overcast', 0.0), fog = full('fog', 0.95);
  assert.ok(Math.abs(clear - (SUN * 0.8 + SKY)) < 1e-3, `clear ${clear}`);
  assert.equal(broken.toFixed(4), clear.toFixed(4));               // between the clouds the sun is as strong as ever
  assert.ok(Math.abs(overcast - SKY) < 1e-3, `overcast ${overcast}`);
  assert.ok(fog > overcast && fog < clear, `fog ${fog}`);
});
