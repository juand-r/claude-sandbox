// A program that the chip has not finished yet: allReady() asks again later, use() waits for it.
import test from 'node:test'; import assert from 'node:assert/strict';

globalThis.WebGL2RenderingContext ??= {};
const { Gpu } = await import('../web/src/core/gl.js');

const COMPLETION = 0x91B1, LINK = 0x8B82, ACTIVE = 0x8B86;
function chip(done) {                                              // the few calls that ready() and use() make; done(): has the chip finished?
  const gl = { LINK_STATUS: LINK, ACTIVE_UNIFORMS: ACTIVE, INVALID_INDEX: 0xFFFFFFFF, useProgram() {}, deleteShader() {}, getUniformBlockIndex: () => 0xFFFFFFFF, getActiveUniform: () => ({ name: 'tSrc' }), getUniformLocation: () => 7, uniform1i() {},
    getProgramParameter: (p, what) => (what === COMPLETION ? done() : what === LINK ? true : 1) };
  return Object.assign(Object.create(Gpu.prototype), { gl, ext: { parallel: { COMPLETION_STATUS_KHR: COMPLETION } } });
}
const program = () => ({ name: 'x', p: {}, v: {}, f: {}, samplers: {}, u: null });

test('ready() does not wait: the chip is still at work', () => assert.equal(chip(() => false).ready(program()), false));
test('use() waits: the places of the uniforms are there although the chip had not finished', () => assert.deepEqual(chip(() => false).use(program()), { tSrc: 7 }));
