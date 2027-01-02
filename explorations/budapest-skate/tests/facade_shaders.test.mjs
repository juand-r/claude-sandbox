// The programs of the walls and of the near mesh go through the reference compiler of GLSL, without a browser.  Needs glslangValidator (package glslang-tools) and a packed city/index.json.
//   node --test tests/facade_shaders.test.mjs        CITY_INDEX=<path of an index.json>, if web/data/city is not packed here
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';

globalThis.WebGL2RenderingContext ??= new Proxy({}, { get: (_, name) => name });     // gl.js reads the names of constants from it
const { Gpu } = await import('../web/src/core/gl.js'), { Materials } = await import('../web/src/core/materials.js'), F = await import('../web/src/world/facade/glsl.js');

const web = new URL('../web/', import.meta.url), read = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const index = read(process.env.CITY_INDEX ?? new URL('data/city/index.json', web)), { layers } = read(new URL('data/tex/materials.json', web));
const materials = { layers, number: Object.fromEntries(layers.map((l, i) => [l.name, i])) }; materials.glsl = Materials.prototype.code.call(materials);

// The text that the browser gets: program() of gl.js with a graphics chip that only takes notes.
function texts(vs, fs_, defines) {
  const gl = { createShader: () => ({}), shaderSource: () => {}, compileShader: () => {}, createProgram: () => ({}), attachShader: () => {}, bindAttribLocation: () => {}, linkProgram: () => {} };
  const p = Gpu.prototype.program.call({ gl, reversed: true, programs: new Map() }, 'test', vs, fs_, { defines }); return { vert: p.vsrc, frag: p.fsrc };
}
function compile(name, vs, fs_, defines) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'glsl-')), files = Object.entries(texts(vs, fs_, defines)).map(([k, t]) => { const f = path.join(dir, `${name}.${k}`); fs.writeFileSync(f, t); return f; });
  const r = spawnSync('glslangValidator', ['-l', ...files], { encoding: 'utf8' }); if (r.error) throw r.error;
  assert.equal(r.status, 0, r.stdout.split('\n').filter((l) => l.includes('ERROR')).slice(0, 12).join('\n') + `\n${dir}`); fs.rmSync(dir, { recursive: true });
}

for (const defines of [{}, { RELIEF_SPLIT: 1 }]) {
  const how = Object.keys(defines).join(' ') || 'plain';
  test(`walls (${how})`, () => compile('walls', F.WALL_VS, F.wallFs(index, materials), { ...defines }));
  test(`walls with holes (${how})`, () => compile('cut', F.WALL_VS, F.wallFs(index, materials), { ...defines, CUT: 1 }));
  test(`near mesh (${how})`, () => compile('near', F.nearVs(index), F.nearFs(index, materials), { ...defines }));
}
test('a mistake is found', () => assert.throws(() => compile('bad', F.WALL_VS, 'out vec4 o; void main() { o = vec4(nothing); }', {}), /nothing/));
